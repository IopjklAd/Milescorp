"""Offline M046.1 tests. All network responses and identities are synthetic."""
import asyncio
import json
import sqlite3

import httpx
import pytest
from fastapi import FastAPI

from app.models.esp32_sensors import MOD, ProtocolError, decode_actuators
from app.providers.esp32 import ESP32Provider
from app.routes import sensors
from app.services.esp_store import persist
from app.services.schema import initialize_schema
from test_m046 import UTC, db, decode, packet, reply, settings


def frame(seq=1, stamp=61000, value=0, changed=None, **kwargs):
    d = packet(seq, stamp, **kwargs)
    d.update(schema_version="1.1", firmware="MILES_FIRMWARE 0.1.0-dev.2")
    d["sensors"].append(dict(d["sensors"][1], id="motion_01",
                             reading=value, changed_at_ms=changed))
    return d


def outputs(**updates):
    ir = dict(armed=False, busy=False, fault=False, submitted=12,
              completed_local=12, received=None)
    ir.update(updates)
    return dict(led=dict(commanded_on=False), ir=ir)


@pytest.mark.parametrize("change", [
    {"reading": True}, {"reading": 2}, {"type": "motion"}, {"unit": "mm"},
    {"id": "button_01"}, {"online": 1}, {"changed_at_ms": True},
    {"changed_at_ms": 61001}, {"changed_at_ms": MOD}, {"changed_at_ms": -1},
    {"age_ms": 4}, {"range_status": None}, {"sequence": None}, {"reading": None},
])
def test_bad_motion(change):
    d = frame()
    d["sensors"][2].update(change)
    with pytest.raises(ProtocolError):
        decode(d)


@pytest.mark.parametrize("key", ["changed_at_ms", "age_ms", "error", "sampled_at_ms"])
def test_missing_motion_field(key):
    d = frame()
    del d["sensors"][2][key]
    with pytest.raises(ProtocolError):
        decode(d)


def test_profile_pairs():
    for d in (dict(frame(), firmware=packet()["firmware"]),
              dict(packet(), firmware=frame()["firmware"]),
              dict(frame(), schema_version=[]), dict(frame(), sensors=packet()["sensors"]),
              dict(packet(), sensors=frame()["sensors"])):
        with pytest.raises(ProtocolError):
            decode(d)
    d = frame()
    d["sensors"].reverse()
    assert decode(d).sensors[0].id == "motion_01"
    d["sensors"][1]["changed_at_ms"] = None
    with pytest.raises(ProtocolError):
        decode(d)


@pytest.mark.parametrize("reason", ["warming_up", "not_configured"])
def test_motion_initialization(reason):
    d = frame()
    row = d["sensors"][2]
    row.update(validity="unavailable", online=False, reading=None, error=reason,
               sequence=None, sampled_at_ms=None, age_ms=None)
    assert decode(d).sensors[2].changed_at_ms is None
    row["changed_at_ms"] = 0
    with pytest.raises(ProtocolError):
        decode(d)


@pytest.mark.parametrize("state", ["stale", "invalid"])
def test_masked_motion(state):
    d = frame(changed=60900)
    x = d["sensors"][2]
    x.update(validity=state, reading=None)
    if state == "stale":
        x.update(sampled_at_ms=56050, age_ms=5000, changed_at_ms=54000)
    assert decode(d).sensors[2].reading is None
    x["reading"] = 0
    with pytest.raises(ProtocolError):
        decode(d)


@pytest.mark.parametrize("change", [
    {"received": True}, {"received": False}, {"submitted": True}, {"completed_local": -1},
    {"busy": 1}, {"armed": "false"}, {"unknown": 1}, {"submitted": 14},
    {"busy": True}, {"completed_local": 13}, {"fault": True, "busy": True},
])
def test_bad_ir(change):
    with pytest.raises(ProtocolError):
        decode_actuators(json.dumps(outputs(**change)).encode())


def test_actuator_contract():
    for fields in ({"busy": True, "submitted": 0, "completed_local": MOD-1},
                   {"fault": True, "completed_local": 11}, {"armed": True}):
        d = outputs(**fields)
        assert decode_actuators(json.dumps(d).encode()) == d
    for raw in (b'{"ir":{},"ir":{}}', b'[]', b'{"a":1.2}',
                json.dumps(dict(outputs(), led={"commanded_on": 0})).encode()):
        with pytest.raises(ProtocolError):
            decode_actuators(raw)


def test_upgrade_v3_and_rollbacks(db):
    c = db._get_connection()
    assert persist(db, decode(packet()), UTC) == 2
    c.execute("DROP TABLE esp_motion")
    for _ in range(2):
        initialize_schema(c, connector=True)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 3
    with pytest.raises(ProtocolError, match="boot_profile"):
        persist(db, decode(frame()), UTC)
    c.execute("""CREATE TRIGGER stop_motion BEFORE INSERT ON esp_motion
                 BEGIN SELECT RAISE(ABORT,'rollback'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        persist(db, decode(frame(boot=2)), UTC)
    assert c.execute("SELECT COUNT(*) FROM esp_publication").fetchone()[0] == 2
    assert c.execute("SELECT COUNT(*) FROM esp_boot").fetchone()[0] == 1
    assert not c.execute("PRAGMA foreign_key_check").fetchall()


def test_motion_progress_and_wrap(db):
    def save(*args, **kw):
        return persist(db, decode(frame(*args, **kw)), UTC)
    assert save(MOD-1, MOD-120, 0) == 3
    assert save(0, 30, 1, MOD-10) == 3
    assert save(0, 30, 1, MOD-10) == 0
    assert save(1, 2030, 1, MOD-10) == 3
    with pytest.raises(ProtocolError, match="publication_conflict"):
        save(1, 2030, 1, 2010)
    with pytest.raises(ProtocolError, match="motion_transition"):
        save(2, 4030, 0, MOD-10)
    with pytest.raises(ProtocolError):
        save(2, 4030, 0, None)
    assert save(2, 4030, 0, 4020) == 3
    c = db._get_connection()
    assert c.execute("SELECT COUNT(*) FROM esp_motion").fetchone()[0] == 4


@pytest.mark.asyncio
async def test_routes(db):
    tick = [0]
    requests = []
    def answer(req):
        requests.append(req.url.path)
        assert req.method == "GET"
        return reply(outputs() if req.url.path.endswith("actuators") else frame(2, 62000, 1, 61600))
    p = ESP32Provider(settings(), db, clock=lambda: tick[0], utc=lambda: UTC,
                      transport=httpx.MockTransport(answer))
    app = FastAPI()
    app.include_router(sensors.router)
    app.dependency_overrides[sensors.get_database] = lambda: db
    base = "http://localhost/api/v1/sensors"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client:
        async def get(path=""):
            r = await client.get(base+path)
            assert r.status_code == 200
            return r.json()
        assert (await get("/connector/actuators"))["error"] == "disabled"
        app.state.sensor_provider = p
        assert await p.poll() and await p.poll()
        assert requests == ["/api/sensors", "/api/actuators"]*2
        assert p.inserted == 3
        assert (await get())["total"] == 3
        assert (await get("/availability"))["online_sensors"] == 3
        assert (await get("/connector/status"))["schema_version"] == "1.1"
        assert (await get("/connector/actuators"))["ir"]["received"] is None
        assert (await client.post(base+"/connector/actuators")).status_code == 405
        assert (await get("/motion_01"))["sensor"]["schema_version"] == "1.1"
        assert (await get("/motion_01/last"))["metadata"]["changed_at_ms"] == 61600
        assert (await get("/motion_01/history"))["measurements"][0]["changed_at_ms"] == 61600
        stats = await get("/telemetry")
        assert stats["measurements_by_unit"] == {"1": 2, "mm": 1}
        assert len(stats["statistics"]) == 3 and stats["total_measurements"] == 3
        tick[0] = 6
        assert (await get("/connector/actuators"))["error"] == "stale"
        assert (await get("/motion_01/last"))["value"] is None
        assert (await get("/availability"))["stale_sensors"] == 3
    await p.close()


@pytest.mark.asyncio
async def test_network_and_profile_switch(db):
    items = [reply(packet()), reply(frame(boot=2)), reply(outputs()),
             httpx.ReadTimeout("offline"), reply(frame(boot=2)), reply(outputs(received=True)),
             reply(frame(2, 63000, boot=2)), reply(outputs()), reply(packet(boot=3)),
             reply(frame(boot=2))]
    def answer(req):
        item = items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(answer))
    assert await p.poll() and p.actuator_status()["error"] == "unsupported"
    assert await p.poll() and p.actuator_status()["available"]
    assert not await p.poll() and p.delay > p.interval
    assert p.get_measurement("motion_01")["value"] is None
    assert p.actuator_status()["ir"] is None
    assert await p.poll() and p.inserted == 5 and p.delay == p.interval
    assert p.actuator_status()["error"] == "ir"
    assert p.get_measurement("motion_01")["value"] == 0
    assert await p.poll() and p.actuator_status()["available"]
    assert await p.poll() and len(p.get_all_sensors()) == 2
    assert p.actuator_status()["ir"] is None
    assert not await p.poll() and p.last_error == "retired_boot"
    assert not items
    await p.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("err", ["timeout", "communication", "content_type", "http_status"])
async def test_diagnostics_isolated(db, err):
    async def answer(req):
        if req.url.path.endswith("sensors"):
            return reply(frame())
        if err == "timeout":
            await asyncio.sleep(.5)
        if err == "communication":
            raise httpx.ConnectError("offline")
        if err == "content_type":
            return reply(outputs(), headers=[("content-type", "application/json")]*2)
        return reply(status=404)
    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(answer))
    assert await p.poll() and p.output_failures == 1
    assert p.actuator_status()["error"] == err
    assert p.inserted == 3 and p.successes == 1 and not p.failures
    await p.close()


@pytest.mark.asyncio
async def test_two_real_loopback_requests(db):
    seen = []
    async def server(reader, writer):
        request = await reader.readuntil(b"\r\n\r\n")
        path = request.split()[1]
        seen.append((path, b"cookie:" in request.lower()))
        body = json.dumps(frame() if path == b"/api/sensors" else outputs()).encode()
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                     b"Set-Cookie: synthetic=one\r\nConnection: close\r\n"
                     + b"Content-Length: %d\r\n\r\n" % len(body) + body)
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    async with await asyncio.start_server(server, "127.0.0.1", 0) as srv:
        cfg = settings(ESP32_PORT=srv.sockets[0].getsockname()[1], MILES_SENSOR_TIMEOUT=2)
        p = ESP32Provider(cfg, db)
        try:
            assert await p.poll() and p.inserted == 3
            assert p.actuator_status()["ir"]["completed_local"] == 12
            assert seen == [(b"/api/sensors", False), (b"/api/actuators", False)]
        finally:
            await p.close()


def test_reopen_and_replay_native_sketch(tmp_path):
    from pathlib import Path
    from app.services.database import Database
    from test_m046 import DEVICE

    samples = json.loads(Path(__file__).with_name("m046_1_replay.json").read_text())
    assert len(samples["frames"]) == 19
    assert decode_actuators(json.dumps(samples["outputs"]).encode())["ir"]["received"] is None
    path = str(tmp_path / "replay.db")
    for start, stop in ((0, 15), (15, 19)):
        database = Database(path, connector=True)
        try:
            for d in samples["frames"][start:stop]:
                parsed = decode(dict(d, device_id=DEVICE, boot_id="boot-e-d-c-b"))
                persist(database, parsed, UTC)
                assert persist(database, parsed, UTC) == 0
            c = database._get_connection()
            assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            if stop == 19:
                assert c.execute("SELECT COUNT(*) FROM esp_publication").fetchone()[0] == 16
                times = c.execute("SELECT changed_at_ms FROM esp_motion ORDER BY publication")
                assert [row[0] for row in times] == [None, 60080, 60080, 62111]
        finally:
            database.close()


def test_mixed_virtual_endurance(db):
    # Four boots, duplicate frames and sparse movement over 2 000 virtual seconds.
    for i in range(1000):
        boot, seq = divmod(i, 250)
        stamp = 61000 + 2000 * seq
        value = (seq // 10) % 2
        changed = 61000 + (seq // 10) * 20000 if seq >= 10 else None
        parsed = decode(frame(seq + 1, stamp, value, changed, boot=boot+1))
        assert persist(db, parsed, UTC) == 3
        assert persist(db, parsed, UTC) == 0
    c = db._get_connection()
    assert c.execute("SELECT COUNT(*) FROM esp_publication").fetchone()[0] == 3000
    assert c.execute("SELECT COUNT(*) FROM esp_motion").fetchone()[0] == 1000
    assert not c.execute("PRAGMA foreign_key_check").fetchall()


def test_invalid_extension_schema_is_rejected(db):
    c = db._get_connection()
    c.execute("DROP TABLE esp_motion")
    c.execute("CREATE TABLE esp_motion(publication INTEGER,changed_at_ms INTEGER)")
    with pytest.raises(RuntimeError, match="esp_motion"):
        initialize_schema(c, connector=True)
