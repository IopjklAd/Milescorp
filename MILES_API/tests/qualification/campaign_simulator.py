from app.providers.base import SimulatedProvider
from app.models.sensor import SensorType
from datetime import datetime, timezone, timedelta
from time import perf_counter

results = []
started = perf_counter()

SID = "esp32_default"

def measurement(**changes):
    data = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "reading": 25.8,
        "unit": "\u00b0C",
        "data_origin": "simulated",
        "data_validity": "valid"
    }
    data.update(changes)
    return data

def count(p, sid=SID):
    return p.health_check()["measurement_counts"].get(sid, 0)

def snapshot(p, sid=SID):
    return (
        count(p, sid),
        p.get_sensor(sid).model_dump_json(),
        p.get_measurement(sid)
    )

def check(name, test):
    start = perf_counter()
    try:
        test()
        results.append((name, True, ""))
        print(f"PASS | {name} | {perf_counter()-start:.3f}s")
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        results.append((name, False, error))
        print(f"FAIL | {name} | {error}")

def require(condition, message):
    assert condition, message

def reject(p, data, sid=SID):
    before = snapshot(p, sid)
    try:
        p.add_measurement(sid, data)
    except (ValueError, TypeError):
        require(snapshot(p, sid) == before,
                "State modified after rejection")
        return
    raise AssertionError("Invalid measurement accepted")

def nominal():
    p = SimulatedProvider()
    p.add_measurement(SID, measurement())
    m = p.get_measurement(SID)
    s = p.get_sensor(SID)
    assert m["reading"] == 25.8
    assert s.last_reading == 25.8
    assert m["data_origin"] == "simulated"
    assert m["data_validity"] == "valid"
    assert count(p) == 2

def reconnect():
    p = SimulatedProvider()
    s = p.update_sensor_state(SID, False, "timeout")
    assert not s.online
    assert s.consecutive_failures == 1
    assert s.last_error == "timeout"
    s = p.update_sensor_state(SID, False, "timeout")
    assert s.consecutive_failures == 2
    s = p.update_sensor_state(SID, True)
    assert s.online
    assert s.consecutive_failures == 0
    assert s.last_error is None

def duplicate():
    p = SimulatedProvider()
    m = measurement()
    p.add_measurement(SID, m)
    p.add_measurement(SID, m.copy())
    assert count(p) == 2

def chronology():
    p = SimulatedProvider()
    now = datetime.now(timezone.utc)
    p.add_measurement(SID, measurement(
        timestamp_utc=now.isoformat(),
        reading=30.0
    ))
    p.add_measurement(SID, measurement(
        timestamp_utc=(now-timedelta(minutes=5)).isoformat(),
        reading=15.0
    ))
    assert p.get_sensor(SID).last_reading == 30.0
    assert p.get_measurement(SID)["reading"] == 30.0
    assert count(p) == 3

def conflict():
    p = SimulatedProvider()
    m = measurement()
    p.add_measurement(SID, m)
    reject(p, {**m, "reading": 99.0})

print("\n=== CAMPAIGN 1 - REGRESSION ===")

check("R01 Initialization", lambda: require(
    SimulatedProvider().is_simulated, "Not simulated"))

check("R02 Nominal measurement", nominal)
check("R03 Reconnection", reconnect)
check("R04 Duplicate", duplicate)
check("R05 Chronology", chronology)
check("R06 Conflict", conflict)

invalid_cases = [
    ("NaN", {"reading": float("nan")}),
    ("Infinity", {"reading": float("inf")}),
    ("Negative infinity", {"reading": float("-inf")}),
    ("Invalid numeric type", {"reading": "invalid"}),
    ("Boolean", {"reading": True}),
    ("Null reading", {"reading": None}),
    ("Invalid timestamp", {"timestamp_utc": "invalid"}),
    ("Naive timestamp", {"timestamp_utc": "2026-12-08T20:00:00"}),
    ("Invalid validity", {"data_validity": "invalid_state"}),
    ("Empty unit", {"unit": ""}),
    ("Null unit", {"unit": None}),
    ("Numeric unit", {"unit": 123}),
    ("Unknown unit", {"unit": "invalid_unit"})
]

print("\n=== CAMPAIGN 2 - INVALID DATA ===")

for i, (name, changes) in enumerate(invalid_cases, 1):
    check(
        f"D{i:02d} {name}",
        lambda c=changes: reject(
            SimulatedProvider(), measurement(**c)
        )
    )

def missing_unit():
    p = SimulatedProvider()
    m = measurement()
    del m["unit"]
    reject(p, m)

check("D14 Missing unit", missing_unit)

print("\n=== CAMPAIGN 3 - SENSOR TYPES ===")

unit_cases = [
    (SensorType.TEMPERATURE, "\u00b0C", True),
    (SensorType.TEMPERATURE, "V", False),
    (SensorType.HUMIDITY, "%RH", True),
    (SensorType.HUMIDITY, "hPa", False),
    (SensorType.PRESSURE, "hPa", True),
    (SensorType.PRESSURE, "\u00b0C", False),
    (SensorType.GENERIC, "dBm", True),
    (SensorType.TEMPERATURE, "K", True),
    (SensorType.TEMPERATURE, "\u00b0F", True),
    (SensorType.PRESSURE, "Pa", True),
    (SensorType.PRESSURE, "kPa", True),
    (SensorType.HUMIDITY, "%", True)
]

def test_unit(sensor_type, unit, expected):
    p = SimulatedProvider()
    sid = "test_sensor"
    p.set_sensor_config(sid, type=sensor_type)
    m = measurement(unit=unit)
    if expected:
        p.add_measurement(sid, m)
        assert count(p, sid) == 1
    else:
        reject(p, m, sid)

for i, (kind, unit, expected) in enumerate(unit_cases, 1):
    check(
        f"U{i:02d} {kind.value} {unit}",
        lambda k=kind, u=unit, e=expected:
            test_unit(k, u, e)
    )

print("\n=== CAMPAIGN 4 - ADVANCED BEHAVIOUR ===")

def multi_sensor():
    p = SimulatedProvider()
    p.set_sensor_config("sensor_a", type=SensorType.TEMPERATURE)
    p.set_sensor_config("sensor_b", type=SensorType.HUMIDITY)

    p.add_measurement("sensor_a", measurement(reading=21.5))
    p.add_measurement("sensor_b", measurement(
        reading=55.0, unit="%RH"))

    assert p.get_sensor("sensor_a").last_reading == 21.5
    assert p.get_sensor("sensor_b").last_reading == 55.0
    assert count(p, "sensor_a") == 1
    assert count(p, "sensor_b") == 1
    assert count(p) == 1

def retention():
    p = SimulatedProvider()
    from unittest.mock import patch

    start = datetime.now(timezone.utc) - timedelta(seconds=2)

    with patch.object(p, "get_sensor", wraps=p.get_sensor):
        p.set_sensor_config("retention_sensor", type=SensorType.TEMPERATURE)

    for i in range(1200):
        p.add_measurement("retention_sensor", measurement(
            timestamp_utc=(
                start + timedelta(milliseconds=i)
            ).isoformat(),
            reading=float(i)
        ))

    assert count(p, "retention_sensor") == 1000
    assert p.get_measurement("retention_sensor")["reading"] == 1199.0
    assert p.get_sensor("retention_sensor").last_reading == 1199.0

def unknown_sensor():
    p = SimulatedProvider()
    try:
        p.add_measurement("unknown_sensor", measurement())
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown sensor accepted")

    assert "unknown_sensor" not in p.get_all_sensors()
    assert count(p, "unknown_sensor") == 0

def independent_instances():
    a = SimulatedProvider()
    b = SimulatedProvider()
    a.add_measurement(SID, measurement(reading=40.0))
    assert b.get_sensor(SID).last_reading == 22.5
    assert count(b) == 1

def provenance():
    p = SimulatedProvider()
    p.add_measurement(SID, measurement(data_origin="real"))
    assert p.get_measurement(SID)["data_origin"] == "simulated"
    assert p.get_sensor(SID).last_reading_origin.value == "simulated"

def utc_conversion():
    p = SimulatedProvider()

    sid = "utc_sensor"
    p.set_sensor_config(sid, type=SensorType.TEMPERATURE)

    expected = datetime.now(timezone.utc) - timedelta(seconds=1)

    local_time = expected.astimezone(
        timezone(timedelta(hours=2))
    )

    p.add_measurement(sid, measurement(
        timestamp_utc=local_time.isoformat()
    ))

    stamp = p.get_sensor(sid).last_reading_at

    assert stamp == expected
    assert stamp.utcoffset().total_seconds() == 0
    assert stamp.hour == expected.hour

def input_isolation():
    p = SimulatedProvider()
    m = measurement()
    p.add_measurement(SID, m)
    m["reading"] = 999.0
    assert p.get_measurement(SID)["reading"] == 25.8

def output_isolation():
    p = SimulatedProvider()
    m = p.get_measurement(SID)
    m["reading"] = 999.0
    assert p.get_measurement(SID)["reading"] == 22.5

def model_timestamps():
    p = SimulatedProvider()
    s = p.get_sensor(SID)
    assert s.created_at.utcoffset() is not None, "created_at has no timezone"
    assert s.updated_at.utcoffset() is not None, "updated_at has no timezone"

def new_sensor_error():
    p = SimulatedProvider()
    s = p.update_sensor_state("new_sensor", False, "timeout")
    assert not s.online
    assert s.consecutive_failures == 1
    assert s.last_error == "timeout"

def equivalent_timestamp():
    p = SimulatedProvider()
    t = datetime.now(timezone.utc)
    m = measurement(timestamp_utc=t.isoformat())
    p.add_measurement(SID, m)
    equivalent = t.astimezone(
        timezone(timedelta(hours=2))
    )
    p.add_measurement(SID, {
        **m, "timestamp_utc": equivalent.isoformat()
    })
    assert count(p) == 2

def config_atomicity():
    p = SimulatedProvider()
    before = snapshot(p)
    try:
        p.set_sensor_config(
            SID, location="changed", type="invalid"
        )
    except ValueError:
        assert snapshot(p) == before, "Partial configuration update"
    else:
        raise AssertionError("Invalid configuration accepted")

def offline_measurement():
    p = SimulatedProvider()
    p.update_sensor_state(SID, False, "timeout")
    p.add_measurement(SID, measurement())
    assert p.get_sensor(SID).online is False

advanced = [
    ("A01 Multiple sensors", multi_sensor),
    ("A02 Retention 1200 measurements", retention),
    ("A03 Unknown sensor", unknown_sensor),
    ("A04 Independent instances", independent_instances),
    ("A05 Provenance protection", provenance),
    ("A06 UTC conversion", utc_conversion),
    ("A07 Input isolation", input_isolation),
    ("A08 Output isolation", output_isolation),
    ("A09 Model timestamps", model_timestamps),
    ("A10 New sensor error", new_sensor_error),
    ("A11 Equivalent timestamps", equivalent_timestamp),
    ("A12 Configuration atomicity", config_atomicity),
    ("A13 Offline measurement state", offline_measurement)
]

for name, test in advanced:
    check(name, test)

passed = sum(ok for _, ok, _ in results)
failed = len(results) - passed

print("\n" + "=" * 60)
print("FINAL SIMULATOR REPORT")
print("=" * 60)
print("TOTAL:", len(results))
print("PASS:", passed)
print("FAIL:", failed)
print("SUCCESS RATE:", round(100 * passed / len(results), 2), "%")
print("DURATION:", round(perf_counter() - started, 3), "seconds")

print("\n=== FAILURES TO CORRECT ===")

for name, ok, error in results:
    if not ok:
        print(name, ":", error)

print("\nCAMPAIGN COMPLETE")
