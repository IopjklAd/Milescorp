import json
import re
import sys
from pathlib import Path


def reject_constant(token):
    raise ValueError(f"non-standard JSON constant: {token}")


def unique_object(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate JSON key")
    return result


responses = {}
for row in Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines():
    name, status, mime, count, header, payload = row.split("\t")
    if name in responses:
        raise ValueError(f"duplicate response: {name}")
    responses[name] = (int(status), mime, int(count), header, bytes.fromhex(payload).decode("utf-8"))

passed = failed = 0


def check(ok, name):
    global passed, failed
    print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed += bool(ok)
    failed += not ok


def reply(name, code=200, mime="application/json"):
    status, content_type, count, header, raw = responses[name]
    check((status, content_type, header) == (code, mime, mime), f"{name} status and MIME")
    check(count == 1, f"{name} exactly one Content-Type")
    if mime == "application/json":
        try:
            return json.loads(raw, parse_constant=reject_constant, object_pairs_hook=unique_object)
        except ValueError as exc:
            check(False, f"{name} invalid JSON ({exc})")
            return {}
    return raw


check("MILES_FIRMWARE" in reply("root", mime="text/html; charset=utf-8"), "root HTML")
check(reply("ping") == {"ping": "ok", "timestamp_ms": 0}, "ping and uptime")
off, on = reply("health_off"), reply("health_on")
check(off["wifi_status"] == "disconnected" and on["wifi_status"] == "connected"
      and on["ip"] == "192.0.2.15" and on["uptime_ms"] > off["uptime_ms"], "health tracks Wi-Fi and clock")
status = reply("status")
check(status["request_count"] == 6 and status["rssi"] == -57 and status["free_heap"] == 123456
      and status["device_id"] == status["mac_address"] == "02:00:00:00:00:01", "status counters and Wi-Fi")
check(reply("telemetry1")["counter"] == 1 and reply("telemetry2")["counter"] == 2, "telemetry counter")
reconnected = reply("reconnected")
check(reconnected["reconnect_count"] == reconnected["reconnect_attempts"] == 1, "reconnection counters")
check(len(set(reply("capabilities")["routes"])) == 9, "nine advertised routes")
check(reply("missing", 404).get("path") == '/missing"\\\t', "not-found path escaped")
reply("wrong_method", 404)
reply("wrong_health_method", 404)
echo = reply("echo_valid")
check(echo.get("echo") == {"x": 'quote"\\\t\x01', "n": -125} and echo.get("received_ms") == 10050, "valid echo value")
for label in ("empty", "large", "escape", "zero", "negative_zeroes", "control", "whitespace", "nonfinite", "trailing"):
    check(isinstance(reply(f"echo_{label}", 413 if label == "large" else 400).get("error"), str), f"echo rejects {label}")
check(reply("echo_limit").get("echo") == {"x": "a" * 1016}, "body at 1024-byte limit")

sensor_runs = {}
for name in ("initial", "wrap", "before_stale", "at_stale", "after_stale", "invalid", "no_target", "transport_error"):
    obj = reply(name)
    sensor_runs[name] = obj
    check(set(obj) == {"schema_version", "firmware", "uptime_ms", "device_id", "boot_id", "sensors"}
          and obj["schema_version"] == "1.1" and obj["firmware"] == "MILES_FIRMWARE 0.1.0-dev.2" and type(obj["uptime_ms"]) is int, f"{name} root schema")
    distance, button, motion = obj["sensors"]
    fields = {"id", "type", "online", "reading", "unit", "validity", "sequence", "sampled_at_ms", "age_ms", "error"}
    check(set(distance) == fields | {"range_status"} and set(button) == fields and
          (distance["id"], distance["type"], distance["unit"]) == ("distance_01", "distance", "mm") and
          (button["id"], button["type"], button["unit"]) == ("button_01", "binary", "1"), f"{name} sensor keys")
    check(set(motion) == fields | {"changed_at_ms"} and motion["id"] == "motion_01" and
          motion["type"] == "binary" and motion["unit"] == "1", f"{name} PIR contract")
    for record in (distance, button, motion):
        check(type(record["online"]) is bool and
              all(record[key] is None or type(record[key]) is int for key in ("reading", "sequence", "sampled_at_ms", "age_ms")),
              f'{name} {record["id"]} field types')

initial = sensor_runs["initial"]
check(initial["device_id"] == "esp32_unknown" and re.fullmatch(r"boot-(?:[0-9a-f]+-){3}[0-9a-f]+", initial["boot_id"]), "initial identity")
check(all(obj["boot_id"] == initial["boot_id"] for obj in sensor_runs.values()), "boot identity stable")
check(all(obj["device_id"] == status["device_id"] for name, obj in sensor_runs.items() if name != "initial"), "MAC identity stable")


def records(label):
    return sensor_runs[label]["sensors"]


for label in ("initial", "transport_error"):
    check(all(record["validity"] == "unavailable" and not record["online"] and
              all(record[key] is None for key in ("reading", "sequence", "sampled_at_ms", "age_ms"))
              for record in records(label)) and records(label)[0]["range_status"] is None, f"{label} nullable metadata")

for label, age in (("wrap", 151), ("before_stale", 4999), ("at_stale", 5000), ("after_stale", 5001)):
    distance, button, motion = records(label)
    check(distance["sequence"] == 18 and button["sequence"] == 7 and
          all(record["sampled_at_ms"] == 2**32 - 101 and record["age_ms"] == age
              for record in (distance, button)), f"{label} cache identity and age")
    expected = ("valid", 310, 0) if age < 5000 else ("stale", None, None)
    check((distance["validity"], distance["reading"], button["reading"]) == expected
          and button["validity"] == expected[0] and distance["range_status"] == 0, f"{label} freshness")

distance, button, motion = records("invalid")
check(distance["validity"] == "invalid" and distance["range_status"] == 5 and distance["reading"] is None
      and distance["age_ms"] == 0 and distance["sequence"] == 19 and distance["error"] == 'range"\\\n',
      "invalid linked sample and escaped diagnostics")
check(button["reading"] == 1 and button["sequence"] == 8 and button["validity"] == "valid", "button transition")
check(records("no_target")[0]["range_status"] is None and records("no_target")[0]["validity"] == "invalid", "no-target range status")
check(records("transport_error")[0]["error"] == "I2C timeout", "transport diagnostic")
act = reply("actuators")
check(act["ir"] == dict(armed=False, busy=False, fault=False, submitted=0, completed_local=0, received=None)
      and act["led"] == {"commanded_on": False}, "safe reset diagnostics")
reply("actuators_post", 404)
moving = reply("moving")["sensors"][2]
expired = reply("expired")["sensors"][2]
check(moving["age_ms"] == 151 and moving["changed_at_ms"] == 2**32-101 and
      moving["reading"] == 1 and moving["sequence"] == 2**32-1, "motion wrap")
check(expired["validity"] == "stale" and expired["age_ms"] == 5000 and
      expired["reading"] is None, "motion stale")
print(f"PASSED: {passed}\nFAILED: {failed}")
sys.exit(bool(failed))
