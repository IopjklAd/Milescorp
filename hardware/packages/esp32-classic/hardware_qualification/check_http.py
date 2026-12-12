"""MILES LAN smoke and stability checks. Output omits IPs, serials and HTTP bodies."""
import argparse
from collections import Counter, defaultdict
from http.client import HTTPConnection, HTTPException
from ipaddress import IPv4Address, IPv4Network
import json
import math
import statistics
import time
from pathlib import Path

ROUTES = (
    "/", "/api/health", "/api/status", "/api/ping",
    "/api/echo", "/api/telemetry", "/api/capabilities", "/api/sensors",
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
    check(data.get("schema_version") == "1.0", "schema-version")
    check(all(isinstance(data.get(key), str) and data[key] for key in ("firmware", "device_id", "boot_id")), "sensor-identity")
    now = data.get("uptime_ms")
    check(uint32(now), "sensor-uptime")
    rows = data.get("sensors")
    check(isinstance(rows, list) and len(rows) == 2 and all(isinstance(row, dict) for row in rows), "sensor-list")
    records = {row.get("id"): row for row in rows}
    check(set(records) == {"distance_01", "button_01"}, "sensor-ids")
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
    check("," not in value and value.partition(";")[0].strip().lower() == expected, "content-type")


def read_route(address, route, timeout):
    connection = HTTPConnection(str(address), timeout=timeout)
    payload = b'{"probe":"M091"}' if route == "/api/echo" else None
    headers = {"Content-Type": "application/json"} if payload else {}
    started = time.monotonic()
    try:
        connection.request("POST" if payload else "GET", route, payload, headers)
        with connection.getresponse() as response:
            check(response.status == 200, "http-status")
            body = response.read(MAX_BODY + 1)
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
    if route in ("/api/health", "/api/status", "/api/telemetry"):
        check(data.get("wifi_status") == "connected" and uint32(data.get("uptime_ms")), "wifi-or-uptime")
    elif route == "/api/ping":
        check(data.get("ping") == "ok" and uint32(data.get("timestamp_ms")), "ping")
    elif route == "/api/capabilities":
        check(set(data.get("routes", ())) == set(ROUTES), "capabilities-routes")
    elif route == "/api/echo":
        check(data.get("echo") == {"probe": "M091"} and uint32(data.get("received_ms")), "echo")


def run(address, duration, interval, timeout, distance_absent, selected_routes, trace):
    failed = Counter()
    passed = Counter()
    times = defaultdict(list)
    measurements = defaultdict(list)
    errors = defaultdict(Counter)
    baseline = None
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
                if route == "/api/sensors":
                    device, boot, uptime, records = check_sensors(data, distance_absent)
                    if baseline:
                        old_device, old_boot, old_uptime = baseline
                        check(device == old_device, "device-changed")
                        delta = (uptime - old_uptime) % MODULUS
                        if boot != old_boot or delta >= MODULUS // 2:
                            restarts += 1
                        elif delta > 0:
                            uptime_advanced = True
                    baseline = device, boot, uptime
                    if trace:
                        snapshot = {
                            key: {field: record[field] for field in ("validity", "sequence", "sampled_at_ms", "age_ms", "reading")}
                            for key, record in records.items()
                        }
                        snapshot["distance_01"]["range_status"] = records["distance_01"]["range_status"]
                        trace.write(json.dumps({"elapsed_ms": round(1000 * (time.monotonic() - started)),
                                                "sensors": snapshot}) + "\n")
                        trace.flush()
                    for key, record in records.items():
                        measurements[key].append((record["validity"], record["sequence"], record["reading"], record.get("range_status")))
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
            "max": round(timing[-1], 2),
        } if timing else None)
        summary[route] = {"passed": passed[route], "failed": failed[route], "errors": dict(errors[route]), "latency_ms": latency}
    sensor_summary = {}
    for name, rows in measurements.items():
        numeric = [r[2] for r in rows if type(r[2]) is int]
        sensor_summary[name] = {
            "validities": dict(Counter(r[0] for r in rows)),
            "sequences_observed": len({r[1] for r in rows if r[1] is not None}),
            "native_statuses": dict(Counter(r[3] for r in rows if r[3] is not None)),
            "reading_min": min(numeric, default=None), "reading_max": max(numeric, default=None),
        }
    print(json.dumps({"cycles": cycles, "elapsed_s": round(time.monotonic() - started, 2),
                      "unexpected_restarts": restarts, "uptime_advanced": uptime_advanced,
                      "routes": summary, "sensors": sensor_summary}, indent=2))
    return int(bool(failed or restarts or (cycles > 1 and not uptime_advanced)))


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
