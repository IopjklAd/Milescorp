"""M046 offline bench: synthetic frames, production client, services and SQLite."""
import asyncio
import json
import math
import os
import sqlite3
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.models.esp32_sensors import Frame, MAX_BYTES, MOD, ProtocolError
from app.providers.esp32 import ESP32Provider, fetch
from app.services.database import Database
from app.services.esp_store import outage, persist
from app.services.schema import initialize_schema

DEVICE = ":".join(["02", "00", "00", "00", "00", "01"])
UTC = datetime(2026, 1, 1, tzinfo=timezone.utc)
URL = "http://127.0.0.1/api/sensors"


def packet(seq=1, stamp=1000, age=50, boot=1, distance=187, button=0):
    def row(sid, kind, value, unit):
        return dict(id=sid, type=kind, reading=value, unit=unit, online=True,
                    validity="valid", sequence=seq, sampled_at_ms=stamp, age_ms=age,
                    error=None)

    return dict(schema_version="1.0", firmware="MILES_FIRMWARE 0.1.0-dev.1",
                boot_id=f"boot-{boot:x}-2-3-4", device_id=DEVICE, uptime_ms=(stamp+age) % MOD,
                sensors=[dict(row("distance_01", "distance", distance, "mm"), range_status=0),
                         row("button_01", "binary", button, "1")])


def decode(d):
    return Frame.decode(json.dumps(d).encode(), DEVICE)


def unavailable(row):
    row.update(online=False, validity="unavailable", sequence=None, sampled_at_ms=None,
               age_ms=None, reading=None, error="sensor_absent", range_status=None)


def reply(d=None, *, status=200, raw=None, headers=None):
    if raw is None:
        raw = json.dumps(d or packet()).encode()
    if headers is None:
        headers = {"Content-Type": "application/json", "Content-Length": str(len(raw))}
    return httpx.Response(status, headers=headers, stream=httpx.ByteStream(raw))


def settings(**overrides):
    args = dict(MILES_ESP32_SENSORS_ENABLED=True, ESP32_HOST="127.0.0.1", ESP32_PORT=80,
                MILES_ESP32_DEVICE_ID=DEVICE, MILES_SENSOR_INTERVAL=0.25,
                MILES_SENSOR_TIMEOUT=0.1, MILES_SENSOR_BACKOFF_MAX=2)
    return Settings(_env_file=None, **{**args, **overrides})


@pytest.fixture
def db(tmp_path):
    store = Database(str(tmp_path / "test.db"), connector=True)
    yield store
    store.close()


@pytest.mark.parametrize("key,value", [
    ("schema_version", "v1.1"), ("firmware", ""), ("device_id", "esp32_unknown"),
    ("device_id", DEVICE[:-1]+"2"), ("uptime_ms", True), ("uptime_ms", -1),
    ("uptime_ms", MOD), ("boot_id", "fake"), ("sensors", []), ("sensors", [0, 1])
])
def test_envelope(key, value):
    with pytest.raises(ProtocolError):
        decode({**packet(), key: value})


@pytest.mark.parametrize("key", list(packet()) + list(packet()["sensors"][0]))
def test_required(key):
    d = packet()
    del (d if key in d else d["sensors"][0])[key]
    with pytest.raises(ProtocolError):
        decode(d)


@pytest.mark.parametrize("change", [
    dict(unit="cm"), dict(id="other"), dict(type="binary"), dict(sequence=False),
    dict(sequence=-1), dict(sequence=MOD), dict(sampled_at_ms=0), dict(age_ms="50"),
    dict(online=1), dict(validity="invalid"), dict(validity="stale", reading=None),
    dict(validity="unavailable", online=False, reading=None), dict(online=False),
    dict(reading=True), dict(reading=0), dict(reading=4001), dict(reading=1.0),
    dict(reading="187"), dict(range_status=1), dict(range_status=False),
    dict(range_status=255), dict(error=42), dict(error="not_ready"),
    dict(validity="other"), dict(unknown=1)
])
def test_sensor_contract(change):
    d = packet()
    d["sensors"][0].update(change)
    with pytest.raises(ProtocolError):
        decode(d)


def test_inventory():
    d = packet()
    d["sensors"][1] = d["sensors"][0]
    with pytest.raises(ProtocolError):
        decode(d)
    with pytest.raises(ProtocolError):
        decode(packet(button=2))
    d = packet()
    d["sensors"].reverse()
    assert decode(d).sensors[0].id == "button_01"


@pytest.mark.parametrize("body", [
    b'{"a":1,"a":2}', b'<html>', b'{', b'\xff', b'', b'['*2000,
    *[json.dumps(packet()).encode().replace(b'187', value)
      for value in (b'NaN', b'Infinity', b'-Infinity', b'1e500',
                    b'187,"reading":187', b'9'*5000)]
])
def test_bad_json(body):
    with pytest.raises(ProtocolError):
        Frame.decode(body, DEVICE)


@pytest.mark.parametrize("args", [
    dict(status=302), dict(status=503), dict(status=204), dict(headers={}),
    dict(headers=[("Content-Type","application/json"),("content-type","application/json")]),
    dict(headers={"Content-Type":"application/json,text/html"}),
    dict(headers={"Content-Type":"text/html"}),
    dict(headers={"Content-Type":"application/json","Content-Length":"10000"}),
    dict(headers={"Content-Type":"application/json","Content-Length":"-1"}),
    dict(headers={"Content-Type":"application/json","Content-Encoding":"gzip"}),
    dict(headers={"Content-Type":"application/json","Transfer-Encoding":"unknown"}),
    dict(headers={"Content-Type":"application/json","Transfer-Encoding":"chunked","Content-Length":"10"}),
    dict(raw=b'a'*(MAX_BYTES+1)), dict(raw=b'a'*(MAX_BYTES+1),headers={"Content-Type":"application/json"})
])
@pytest.mark.asyncio
async def test_http_rejection(args):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req: reply(**args))) as client:
        with pytest.raises(ProtocolError):
            await fetch(client, URL, DEVICE)


@pytest.mark.parametrize("args", [
    dict(ESP32_HOST="8.8.8.8"),dict(ESP32_PORT=0),dict(MILES_ESP32_DEVICE_ID=""),
    dict(MILES_SENSOR_TIMEOUT=math.inf),dict(MILES_SENSOR_INTERVAL=0),
    dict(MILES_SENSOR_INTERVAL=5,MILES_SENSOR_BACKOFF_MAX=2)])
def test_bad_config(args):
    with pytest.raises(ValueError):
        settings(**args)


def test_atomic_migration(tmp_path):
    d = Database(str(tmp_path/"v2.db"))
    c = d._get_connection()
    assert c.execute("PRAGMA user_version").fetchone()[0] == 2
    with c:
        c.execute("INSERT INTO sensor_config(sensor_id,unit) VALUES('distance_01','mm')")
        c.execute("""INSERT INTO sensor_readings(timestamp,sensor_id,value,unit,data_origin,data_validity)
                     VALUES('2026-01-01','distance_01',999,'mm','simulated','valid')""")
    # Deny the second table creation after the first DDL has run.
    def interrupt(op, name, *_):
        if op == sqlite3.SQLITE_CREATE_TABLE and name == "esp_publication":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    c.set_authorizer(interrupt)
    with pytest.raises(sqlite3.DatabaseError):
        initialize_schema(c, connector=True)
    c.set_authorizer(None)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 2
    assert not c.execute("SELECT name FROM sqlite_master WHERE name='esp_boot'").fetchall()
    for flag in (True,True,False):
        initialize_schema(c, connector=flag)
        assert c.execute("PRAGMA user_version").fetchone()[0] == 3
        assert tuple(c.execute("SELECT value,data_origin FROM sensor_readings").fetchone()) == (999,"simulated")
    assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert not c.execute("PRAGMA foreign_key_check").fetchall()
    d.close()


def test_serialization_and_rollback(db):
    c = db._get_connection()
    c.execute("""CREATE TRIGGER broken BEFORE INSERT ON esp_publication
                 WHEN NEW.sensor_id='button_01' BEGIN SELECT RAISE(ABORT,'write'); END""")
    f = decode(packet())
    with pytest.raises(sqlite3.IntegrityError):
        persist(db, f, UTC)
    for table in ("esp_event", "esp_boot", "esp_publication"):
        assert not c.execute("SELECT * FROM "+table).fetchall()
    c.execute("DROP TRIGGER broken")
    with ThreadPoolExecutor(max_workers=5) as pool:
        assert sum(pool.map(lambda _:persist(db,f,UTC),range(20))) == 2
    db.close()
    assert persist(db, f, UTC) == 0


def test_clock_wrap_replay_and_boot(db):
    first = decode(packet(MOD-2,MOD-100,50))
    assert persist(db,first,UTC)==2
    second = decode(packet(3,150,20))
    assert persist(db,second,UTC-timedelta(hours=2))==2
    assert persist(db,second,UTC)==0
    c = db._get_connection()
    latest = c.execute("SELECT * FROM esp_publication ORDER BY id DESC LIMIT 1").fetchone()
    assert latest["epoch"]==1 and latest["sequence"]==3
    assert latest["received_utc"]==(UTC-timedelta(hours=2)).isoformat()
    assert latest["acquired_estimate_utc"]==(UTC-timedelta(hours=2,milliseconds=20)).isoformat()
    for bad in (first,decode(packet(2,155)),decode(packet(3,150,40,button=1)),
                decode(packet(3,151)),decode(packet(4,149)),decode(packet(3+MOD//2,180))):
        with pytest.raises(ProtocolError):
            persist(db,bad,UTC)
    assert persist(db,decode(packet(boot=2)),UTC)==2
    with pytest.raises(ProtocolError,match="retired_boot"):
        persist(db,second,UTC)
    assert c.execute("SELECT COUNT(*) FROM esp_publication").fetchone()[0]==6


def test_state_transitions(db):
    persist(db,decode(packet()),UTC)
    d = packet(age=5000)
    for x in d["sensors"]:
        x.update(validity="stale", reading=None)
    assert persist(db,decode(d),UTC)==0
    d = packet(2,8000)
    d["sensors"][0].update(validity="invalid",reading=None,range_status=7,error="invalid_range_status_7")
    assert persist(db,decode(d),UTC)==2
    unavailable(d["sensors"][0])
    assert persist(db,decode(d),UTC)==0
    assert persist(db,decode(d),UTC)==0
    c=db._get_connection()
    assert [x[0] for x in c.execute("SELECT state FROM esp_event WHERE sensor_id='distance_01' ORDER BY id")]==["valid","stale","invalid","unavailable"]
    assert c.execute("SELECT value FROM esp_publication WHERE validity='invalid'").fetchone()[0] is None


@pytest.mark.asyncio
async def test_backoff_clock_and_recovery(db):
    t = [0.0]
    actions = [reply(), httpx.ConnectError("refused"), httpx.ReadError("offline"),
               httpx.ReadTimeout("late"), reply(raw=b"{")] + [httpx.ConnectError("offline")] * 40
    actions += [reply(packet(7, 91000, button=1)), reply(packet(1, 200, boot=2))]

    def respond(request):
        assert request.method == "GET" and request.url.path == "/api/sensors"
        action = actions.pop(0)
        if isinstance(action, Exception):
            raise action
        return action

    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(respond),
                      clock=lambda: t[0], utc=lambda: UTC-timedelta(seconds=t[0]))
    assert p.get_sensor("missing") is None
    assert p.get_measurement("button_01")["value"] is None
    with pytest.raises(RuntimeError):
        p.update_sensor_state("button_01", True)
    assert await p.poll()
    assert p.get_measurement("button_01")["value"] == 0
    t[0] = 4.95
    stale = p.get_measurement("button_01")
    assert stale["data_validity"] == "stale" and stale["value"] is None
    for i in range(44):
        assert not await p.poll()
        expected = ["communication", "communication", "timeout", "json"]
        assert p.last_error == (expected[i] if i < 4 else "communication")
        assert p.delay == min(2, 0.5 * 2**i)
        t[0] += p.delay
        m = p.get_measurement("distance_01")
        assert m["data_validity"] == "unavailable" and m["value"] is None
    assert t[0] > 80 and await p.poll()
    assert p.delay == 0.25 and not p.last_error and p.consecutive_failures == 0
    assert p.get_measurement("button_01")["value"] == 1
    assert await p.poll()
    await p.close()
    assert not await p.poll()
    assert p.inserted == 6 and p.successes == 3 and p.failures == 44
    assert db._get_connection().execute("SELECT COUNT(*) FROM esp_event WHERE sensor_id='*'").fetchone()[0] == 5


@pytest.mark.asyncio
async def test_deadline_and_single_flight(db):
    entered = asyncio.Event()

    async def hang(request):
        entered.set()
        await asyncio.sleep(10)

    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(hang))
    first = asyncio.create_task(p.poll())
    await asyncio.wait_for(entered.wait(), 1)
    assert not await p.poll()
    assert not await asyncio.wait_for(first, 2)
    assert p.last_error == "timeout" and p.failures == 1
    await p.close()


@pytest.mark.asyncio
async def test_write_fault_and_recovery(db):
    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(lambda req: reply()))
    c = db._get_connection()
    c.execute("BEGIN IMMEDIATE")
    task = asyncio.create_task(p.poll())
    await asyncio.sleep(0.03)
    assert not task.done()
    assert not await task and p.last_error == "storage"
    c.rollback()
    assert await p.poll()
    assert p.inserted == 2
    await p.close()


@pytest.mark.asyncio
async def test_real_http_loopback(db):
    async def server(reader, writer):
        request = await reader.readuntil(b"\r\n\r\n")
        if request.startswith(b"GET /api/sensors HTTP/1.1"):
            body = json.dumps(packet()).encode()
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json; charset=utf-8\r\n"
                         b"Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
                         + b"%X\r\n" % len(body) + body + b"\r\n0\r\n\r\n")
            await writer.drain()
        writer.close()
        await writer.wait_closed()

    async with await asyncio.start_server(server, "127.0.0.1", 0) as srv:
        port = srv.sockets[0].getsockname()[1]
        p = ESP32Provider(settings(ESP32_PORT=port, MILES_SENSOR_TIMEOUT=2), db)
        assert await p.poll() and p.inserted == 2
        await p.close()


def test_api_lifecycle_and_restart(db, monkeypatch):
    from app import main
    from app.routes import sensors

    cfg = settings(MILES_DATABASE_PATH=db.db_path)
    monkeypatch.setattr(main, "settings", cfg)
    monkeypatch.setattr(main, "db", db)
    monkeypatch.setattr(sensors, "global_db", db)
    root = "/api/v1/sensors"
    c = db._get_connection()
    with c:
        c.execute("INSERT INTO sensor_config(sensor_id,unit) VALUES('distance_01','mm')")
        c.execute("""INSERT INTO sensor_readings(timestamp,sensor_id,value,unit,data_origin,data_validity)
                     VALUES('2026-01-01','distance_01',999,'mm','simulated','valid')""")
    current = [packet()]
    tick = [0]
    def create(config, database):
        return ESP32Provider(config, database, clock=lambda: tick[0], utc=lambda: UTC,
                             transport=httpx.MockTransport(lambda req: reply(current[0])))
    monkeypatch.setattr(main, "ESP32Provider", create)

    def wait_for_poll(n):
        for _ in range(250):
            if provider.successes >= n:
                return
            time.sleep(.01)
        pytest.fail(provider.last_error or "poll missing")

    for restart in range(2):
        with TestClient(main.app) as client:
            provider = main.app.state.sensor_provider
            wait_for_poll(1)
            assert provider.inserted == (0 if restart else 2)
            def get(path="", **params):
                res = client.get(root+path, params=params)
                assert res.status_code == 200
                return res.json()
            assert get("/connector/status")["authenticated"] is False
            assert get(origin="simulated")["total"] == 0
            assert get()["total"] == 2
            assert get("/availability")["online_sensors"] == 2
            assert get("/distance_01")["last_measurement"]["value"] == 187
            assert get("/button_01/last")["value"] == 0
            assert get("/telemetry")["total_measurements"] == 2
            assert get("/distance_01/history", end=UTC.isoformat())["total"] == 1
            assert get("/distance_01/history", start=UTC.isoformat())["total"] == 0
            assert client.get(root+"/missing/last").status_code == 404
            assert client.get(root+"/missing").status_code == 404
            assert client.get(root+"/button_01/history?start=2026-01-01T00:00:00").status_code == 422
            if restart:
                tick[0] = 6
                assert get("/availability")["stale_sensors"] == 2
                assert get("/distance_01/last")["value"] is None
                second = packet(2, 2000, button=1)
                unavailable(second["sensors"][0])
                current[0] = second
                wait_for_poll(provider.successes+2)
                assert get("/distance_01/last")["data_validity"] == "unavailable"
                assert get("/distance_01/last")["value"] is None
                assert get("/availability")["online_sensors"] == 1
                assert get("/button_01/last")["value"] == 1
                assert get("/button_01/history", limit=1)["has_more"]
                assert get("/telemetry")["total_measurements"] == 3
        assert provider.client.is_closed and not provider.is_active
        assert main.app.state.sensor_provider is None and not db._connections


def test_disabled_and_startup_failure(db, monkeypatch):
    from app import main
    from app.routes import sensors

    monkeypatch.setattr(main, "db", db)
    monkeypatch.setattr(sensors, "global_db", db)
    monkeypatch.setattr(main, "settings", settings(MILES_ESP32_SENSORS_ENABLED=False))
    with patch.object(main.esp32_monitor, "start") as start, patch.object(main.esp32_monitor, "stop"):
        with TestClient(main.app) as client:
            assert client.get("/api/v1/sensors/connector/status").json() == {"enabled": False}
        start.assert_awaited_once()
    monkeypatch.setattr(main, "settings", settings())
    db.connector = False
    with pytest.raises(RuntimeError, match="database unavailable"):
        with TestClient(main.app):
            pytest.fail("unexpected startup")



@pytest.mark.parametrize("status,error", [
    (None, "no_target"), (None, "invalid_range_status_255"), (0, "distance_out_of_range"),
    (4, "invalid_range_status_4"),
])
def test_native_invalid(status, error):
    d = packet()
    row = d["sensors"][0]
    row.update(validity="invalid", reading=None, range_status=status, error=error)
    assert decode(d).sensors[0].error == error
    row.update(error="invalid_range_status_3")
    with pytest.raises(ProtocolError):
        decode(d)


def test_schema_identity_and_nested_write(db):
    c = db._get_connection()
    c.execute("BEGIN")
    with pytest.raises(RuntimeError):
        persist(db, decode(packet()), UTC)
    with pytest.raises(RuntimeError):
        outage(db, DEVICE, "timeout", UTC)
    c.rollback()
    with pytest.raises(ProtocolError):
        persist(db, decode(packet()), UTC.replace(tzinfo=None))
    c.execute("ALTER TABLE esp_boot RENAME TO old_boot")
    c.execute("CREATE TABLE esp_boot AS SELECT * FROM old_boot")
    with pytest.raises(RuntimeError, match="identity"):
        initialize_schema(c, connector=True)


@pytest.mark.asyncio
async def test_bad_frame_atomic_and_unavailable(db):
    d = packet()
    d["sensors"][1].update(online=False, validity="unavailable", reading=None, sequence=None,
                           age_ms=None, sampled_at_ms=None, error="initializing")
    items = [reply(d), reply(packet(2, 2000, button=2)), reply(packet(2, 2000))]
    p = ESP32Provider(settings(), db, transport=httpx.MockTransport(lambda req: items.pop(0)))
    assert await p.poll() and p.inserted == 1
    assert not p.get_sensor("button_01").online
    assert not await p.poll() and p.last_error == "reading"
    assert p.get_measurement("distance_01")["value"] is None
    assert await p.poll() and p.inserted == 3
    await p.close()


def test_virtual_endurance(db):
    """Accelerated dual-sensor traffic. Keep only aggregate timing data."""
    import gc
    from array import array

    n = 3000
    decode_us = array("d", [0]) * n
    write_us = array("d", [0]) * n
    c = db._get_connection()

    def size():
        return c.execute("PRAGMA page_size").fetchone()[0] * c.execute("PRAGMA page_count").fetchone()[0]

    def quantiles(values):
        ordered = sorted(values)
        return {f"p{q}": round(ordered[math.ceil(q*n/100)-1], 2) for q in (50, 95, 99, 100)}

    sizes = [size()]
    memory = []
    tracemalloc.start()
    start = time.perf_counter()
    cpu = time.process_time()
    try:
        for i in range(n):
            boot, j = divmod(i, 500)
            now = UTC + timedelta(seconds=i*2)
            if j % 100 == 50:
                for _ in range(3):
                    outage(db, DEVICE, "timeout", now)
            raw = json.dumps(packet(j*4+1, 1000+j*2000, boot=boot+1, button=i%2)).encode()
            t = time.perf_counter_ns()
            frame = Frame.decode(raw, DEVICE)
            u = time.perf_counter_ns()
            assert persist(db, frame, now) == 2
            v = time.perf_counter_ns()
            decode_us[i] = (u-t)/1000
            write_us[i] = (v-u)/1000
            if i % 10 == 0:
                assert persist(db, frame, now) == 0
            if (i+1) % 500 == 0:
                gc.collect()
                memory.append(tracemalloc.get_traced_memory()[0])
                sizes.append(size())
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    elapsed = time.perf_counter()-start
    cpu = time.process_time()-cpu
    assert memory[-1]-memory[0] < 2**20
    assert 0 < sizes[-1]-sizes[0] < 8*2**20
    assert c.execute("SELECT COUNT(*) FROM esp_publication").fetchone()[0] == 2*n
    assert not c.execute("""SELECT 1 FROM esp_publication GROUP BY boot,sensor_id,epoch,sequence
                            HAVING COUNT(*) > 1""").fetchall()
    assert c.execute("SELECT COUNT(*) FROM esp_boot").fetchone()[0] == 6
    assert c.execute("SELECT COUNT(*) FROM esp_event WHERE sensor_id='*'").fetchone()[0] == 60
    assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert not c.execute("PRAGMA foreign_key_check").fetchall()
    metrics = dict(frames=n, elapsed_s=round(elapsed, 3), cpu_s=round(cpu, 3),
                   publications_s=round(2*n/elapsed, 2), peak_bytes=peak,
                   live_bytes=memory, database_bytes=sizes, decode_us=quantiles(decode_us),
                   write_us=quantiles(write_us), sqlite=sqlite3.sqlite_version)
    if os.getenv("M046_METRICS"):
        Path(os.environ["M046_METRICS"]).write_text(json.dumps(metrics), encoding="utf-8")


@pytest.mark.asyncio
async def test_frozen_frame_cannot_renew_freshness(db):
    t = [0]
    p = ESP32Provider(settings(), db, clock=lambda: t[0],
                      utc=lambda: UTC+timedelta(seconds=t[0]),
                      transport=httpx.MockTransport(lambda req: reply()))
    assert await p.poll()
    before = p.get_measurement("button_01")
    t[0] = 60
    assert await p.poll() and p.inserted == 2
    after = p.get_measurement("button_01")
    assert before["timestamp_utc"] == after["timestamp_utc"]
    assert after["data_validity"] == "stale" and after["value"] is None
    await p.close()
