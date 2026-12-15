"""MILES LAN smoke and stability checks. Output omits IPs, serials and HTTP bodies."""
import argparse
from collections import Counter, defaultdict
from http.client import HTTPConnection, HTTPException
from ipaddress import IPv4Address, IPv4Network
import json
import math
import re
import statistics
import time
from pathlib import Path

ROUTES = (
    "/", "/api/health", "/api/status", "/api/ping",
    "/api/echo", "/api/telemetry", "/api/capabilities", "/api/sensors", "/api/actuators",
)
LAN = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16")))
MAX_BODY = 16384
MODULUS = 2 ** 32


class ProbeError(ValueError):
    """Fixed diagnostic label without response values."""


def check(ok, label):
    if not ok:
        raise ProbeError(label)


def uint32(value):
    return type(value) is int and 0 <= value < MODULUS


def unique_object(items):
    result = dict(items)
    check(len(result) == len(items), "duplicate-key")
    return result


def decode_json(body):
    def invalid_constant(_):
        raise ProbeError("nonfinite-json")

    value = json.loads(body.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=invalid_constant)
    check(isinstance(value, dict), "json-object")
    return value


def check_sensors(data, distance_absent):
    check(set(data) == {"schema_version", "firmware", "uptime_ms", "device_id", "boot_id", "sensors"}
          and data["schema_version"] == "1.1", "schema-version")
    check(data["firmware"] == "MILES_FIRMWARE 0.1.0-dev.2", "firmware")
    check(isinstance(data["boot_id"], str) and
          re.fullmatch(r"boot-[a-f0-9]{1,8}(?:-[a-f0-9]{1,8}){3}", data["boot_id"]), "boot")
    check(isinstance(data["device_id"], str) and
          re.fullmatch(r"(?:[a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}", data["device_id"]), "identity")
    now = data.get("uptime_ms")
    check(uint32(now), "sensor-uptime")
    rows = data.get("sensors")
    check(isinstance(rows, list) and len(rows) == 3 and all(isinstance(row, dict) for row in rows), "sensor-list")
    check(all(isinstance(row.get("id"), str) for row in rows), "sensor-id")
    records = {row.get("id"): row for row in rows}
    check(set(records) == {"distance_01", "button_01", "motion_01"}, "sensor-ids")
    for key, row in records.items():
        distance = key == "distance_01"
        check(row.get("unit") == ("mm" if distance else "1"), "sensor-unit")
        check(row.get("type") == ("distance" if distance else "binary"), "sensor-type")
        check(("range_status" in row) == distance, "range-status-contract")
        status = row.get("range_status")
        check(status is None or type(status) is int and 0 <= status < 255, "native-range-status")
        check(row.get("error") is None or isinstance(row.get("error"), str), "sensor-error-type")
        check({"sequence", "sampled_at_ms", "age_ms", "reading", "online", "validity", "error"} <= row.keys(),
              "sensor-fields")
        fields = {"id", "type", "unit", "sequence", "sampled_at_ms", "age_ms",
                  "reading", "online", "validity", "error"}
        if distance:
            fields.add("range_status")
        if key == "motion_01":
            fields.add("changed_at_ms")
            changed = row.get("changed_at_ms")
            check(changed is None or (uint32(changed) and row["online"]), "motion-change")
        check(set(row) == fields, "fields")
        validity = row["validity"]
        check(validity in ("unavailable", "stale", "invalid", "valid"), "validity")
        check(row["online"] is (validity != "unavailable"), "online")
        reading = row["reading"]
        if validity == "unavailable":
            check(all(row[field] is None for field in ("sequence", "sampled_at_ms", "age_ms", "reading")) and status is None,
                  "unavailable-fields")
        else:
            sequence, stamp, age = (row[field] for field in ("sequence", "sampled_at_ms", "age_ms"))
            check(all(map(uint32, (sequence, stamp, age))) and (now - stamp) % MODULUS == age, "sensor-age")
            check((age >= 5000) == (validity == "stale"), "freshness")
            if validity == "valid":
                check(row["error"] is None, "valid-error")
                check(type(reading) is int and (1 <= reading <= 4000 if distance else reading in (0, 1)), "reading")
                check(not distance or status == 0, "valid-distance-status")
            else:
                check(reading is None, "nonvalid-reading")
    if distance_absent:
        check(records["distance_01"]["validity"] == "unavailable", "distance-absent")
    return data["device_id"], data["boot_id"], now, records


def check_content_type(headers, expected):
    values = [value for name, value in headers if name.lower() == "content-type"]
    check(len(values) == 1, "content-type-count")
    value = values[0]
    check(re.fullmatch(re.escape(expected) + r'(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?',
                       value.strip(), re.I), "content-type")


def read_route(address, route, timeout):
    connection = HTTPConnection(str(address), timeout=timeout)
    payload = b'{"probe":"M091"}' if route == "/api/echo" else None
    headers = {"Content-Type": "application/json"} if payload else {}
    started = time.monotonic()
    try:
        connection.request("POST" if payload else "GET", route, payload, headers)
        with connection.getresponse() as response:
            check(response.status == 200, "http-status")
            lengths = response.headers.get_all("Content-Length", [])
            check(not lengths or (len(lengths) == 1 and not response.getheader("Transfer-Encoding")
                                  and re.fullmatch("[0-9]{1,6}", lengths[0])
                                  and int(lengths[0]) <= MAX_BODY), "length")
            body = response.read(MAX_BODY + 1)
            check(not lengths or len(body) == int(lengths[0]), "truncated")
            check(len(body) <= MAX_BODY, "body-limit")
            check_content_type(response.getheaders(), "text/html" if route == "/" else "application/json")
        if route == "/":
            check(b"MILES_FIRMWARE" in body, "root-page")
            value = None
        else:
            value = decode_json(body)
        return value, 1000 * (time.monotonic() - started)
    finally:
        connection.close()


def validate_route(route, data):
    if route in ("/api/status", "/api/health", "/api/capabilities"):
        check(data.get("firmware") == "MILES_FIRMWARE 0.1.0-dev.2", "capabilities-or-firmware")
    if route in ("/api/health", "/api/status", "/api/telemetry"):
        check(data.get("wifi_status") == "connected" and uint32(data.get("uptime_ms")), "wifi-or-uptime")
        if route != "/api/health":
            check(uint32(data.get("free_heap")), "heap")
        if route == "/api/telemetry" and "button_diag" in data:
            diag = data["button_diag"]
            counts = ("samples", "raw_edges", "presses", "releases", "sampled_at_ms", "max_gap_ms")
            check(isinstance(diag, dict) and type(diag.get("gpio")) is int and diag["gpio"] in (5, 26)
                  and diag.get("xshut_gpio") in (16, 25) and type(diag.get("volume_test")) is bool
                  and type(diag.get("raw_level")) is int and diag["raw_level"] in (0, 1)
                  and "stable_pressed" in diag and (diag["stable_pressed"] is None or
                      (type(diag["stable_pressed"]) is int and diag["stable_pressed"] in (0, 1)))
                  and all(uint32(diag.get(k)) for k in counts), "button-diag")
    elif route == "/api/actuators":
        led, ir = data.get("led"), data.get("ir")
        check(isinstance(led, dict) and type(led.get("commanded_on")) is bool, "led")
        check(isinstance(ir, dict) and all(type(ir.get(k)) is bool for k in ("armed", "busy", "fault"))
              and uint32(ir.get("submitted")) and uint32(ir.get("completed_local"))
              and "received" in ir and ir["received"] is None
              and not (ir["armed"] and (ir["busy"] or ir["fault"])), "ir")
    elif route == "/api/ping":
        check(data.get("ping") == "ok" and uint32(data.get("timestamp_ms")), "ping")
    elif route == "/api/capabilities":
        check(set(data.get("routes", ())) == set(ROUTES) and len(data["routes"]) == len(ROUTES)
              and data.get("sensors") == ["distance_01", "button_01", "motion_01"], "capabilities-routes")
    elif route == "/api/echo":
        check(data.get("echo") == {"probe": "M091"} and uint32(data.get("received_ms")), "echo")


def check_progress(old, new):
    step = (new["sequence"] - old["sequence"]) % MODULUS
    ticks = (new["sampled_at_ms"] - old["sampled_at_ms"]) % MODULUS
    if step:
        if "changed_at_ms" in new and old["validity"] == new["validity"] == "valid":
            if old["reading"] != new["reading"]:
                check(new["changed_at_ms"] is not None, "missing-change")
            if step == 1:
                expected = new["sampled_at_ms"] if old["reading"] != new["reading"] else old["changed_at_ms"]
                check(new["changed_at_ms"] == expected, "motion-event")
        check(step < MODULUS // 2 and 0 < ticks < MODULUS // 2, "order")
    else:
        check(not ticks and new["age_ms"] >= old["age_ms"]
              and all(old.get(k) == new.get(k) for k in ("changed_at_ms", "error", "range_status"))
              and (new["validity"] == "stale" or
                   (old["validity"], old["reading"]) == (new["validity"], new["reading"])), "collision")


def run(address, duration, interval, timeout, distance_absent, selected_routes, trace):
    failed = Counter()
    passed = Counter()
    times = defaultdict(list)
    measurements = defaultdict(list)
    errors = defaultdict(Counter)
    baseline = None
    previous = {}
    distinct = Counter()
    repeats = Counter()
    heap = []
    actuator_faults = 0
    restarts = 0
    uptime_advanced = False
    started = time.monotonic()
    deadline = started + duration
    cycles = 0
    while cycles == 0 or time.monotonic() < deadline:
        cycle_start = time.monotonic()
        cycles += 1
        for route in selected_routes:
            try:
                data, delay = read_route(address, route, timeout)
                validate_route(route, data)
                if route in ("/api/status", "/api/telemetry"):
                    heap.append(data["free_heap"])
                if route == "/api/actuators":
                    actuator_faults += int(data["ir"]["fault"])
                if route == "/api/sensors":
                    device, boot, uptime, records = check_sensors(data, distance_absent)
                    if baseline:
                        old_device, old_boot, old_uptime = baseline
                        check(device == old_device, "device-changed")
                        delta = (uptime - old_uptime) % MODULUS
                        if boot != old_boot or delta >= MODULUS // 2:
                            restarts += 1
                            previous.clear()
                        elif delta > 0:
                            uptime_advanced = True
                    for key, record in records.items():
                        if record["online"] and key in previous:
                            check_progress(previous[key], record)
                    for key, record in records.items():
                        if record["online"]:
                            if key in previous and previous[key]["sequence"] == record["sequence"]:
                                repeats[key] += 1
                            else:
                                distinct[key] += 1
                            previous[key] = record
                    baseline = device, boot, uptime
                    if trace:
                        snapshot = {
                            key: {field: record[field] for field in ("validity", "sequence", "sampled_at_ms", "age_ms", "reading")}
                            for key, record in records.items()
                        }
                        snapshot["motion_01"]["changed_at_ms"] = records["motion_01"]["changed_at_ms"]
                        snapshot["distance_01"]["range_status"] = records["distance_01"]["range_status"]
                        trace.write(json.dumps({"uptime_ms": uptime, "restart_count": restarts,
                                                "elapsed_ms": round(1000 * (time.monotonic() - started)),
                                                "sensors": snapshot}) + "\n")
                        trace.flush()
                    for key, record in records.items():
                        measurements[key].append((record["validity"], record["sequence"], record["reading"], record.get("range_status")))
                if trace and route == "/api/actuators":
                    trace.write(json.dumps({"elapsed_ms": round(1000 * (time.monotonic() - started)),
                                            "led": data["led"]["commanded_on"],
                                            "ir": {k: data["ir"][k] for k in
                                                   ("armed", "busy", "fault", "submitted", "completed_local")}}) + "\n")
                    trace.flush()
                passed[route] += 1
                times[route].append(delay)
            except (OSError, HTTPException, TypeError, UnicodeError, ValueError) as error:
                failed[route] += 1
                errors[route][str(error) if isinstance(error, ProbeError) else type(error).__name__] += 1
        if time.monotonic() < deadline:
            time.sleep(max(0, min(interval - (time.monotonic() - cycle_start), deadline - time.monotonic())))
    summary = {}
    for route in selected_routes:
        timing = sorted(times[route])
        latency = ({
            "p50": round(statistics.median(timing), 2),
            "p95": round(timing[math.ceil(0.95 * len(timing)) - 1], 2),
            "p99": round(timing[math.ceil(0.99 * len(timing)) - 1], 2),
            "max": round(timing[-1], 2),
        } if timing else None)
        summary[route] = {"passed": passed[route], "failed": failed[route], "errors": dict(errors[route]), "latency_ms": latency}
    sensor_summary = {}
    for name, rows in measurements.items():
        numeric = [r[2] for r in rows if type(r[2]) is int]
        sensor_summary[name] = {
            "validities": dict(Counter(r[0] for r in rows)),
            "distinct_publications": distinct[name], "repeated_responses": repeats[name],
            "native_statuses": dict(Counter(r[3] for r in rows if r[3] is not None)),
            "reading_min": min(numeric, default=None), "reading_max": max(numeric, default=None),
        }
    print(json.dumps({"cycles": cycles, "elapsed_s": round(time.monotonic() - started, 2),
                      "unexpected_restarts": restarts, "uptime_advanced": uptime_advanced,
                      "heap_min": min(heap, default=None), "heap_last": heap[-1] if heap else None,
                      "ir_fault_responses": actuator_faults,
                      "routes": summary, "sensors": sensor_summary}, indent=2))
    return int(bool(failed or restarts or actuator_faults or (cycles > 1 and not uptime_advanced)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("address", type=IPv4Address, help="Known project ESP32 address on the LAN")
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--timeout", type=float, default=2)
    parser.add_argument("--distance-absent", action="store_true")
    parser.add_argument("--sensor-only", action="store_true", help="Only poll the sensor endpoint")
    parser.add_argument("--trace", type=Path, help="Local output file for sanitized sensor observations (must not exist)")
    args = parser.parse_args()
    if not any(args.address in subnet for subnet in LAN):
        parser.error("Use a private or link-local IPv4 for the project ESP32")
    if args.seconds < 0 or not all(math.isfinite(x) and x > 0 for x in (args.interval, args.timeout)):
        parser.error("Require a nonnegative duration, positive interval and positive timeout")
    routes = ("/api/sensors",) if args.sensor_only else ROUTES
    if args.trace:
        with args.trace.open("x", encoding="utf-8") as trace:
            return run(args.address, args.seconds, args.interval, args.timeout, args.distance_absent, routes, trace)
    return run(args.address, args.seconds, args.interval, args.timeout, args.distance_absent, routes, None)


if __name__ == "__main__":
    raise SystemExit(main())
