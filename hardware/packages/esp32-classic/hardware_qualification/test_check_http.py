from copy import deepcopy
import unittest

from check_http import check_progress, MODULUS, ROUTES, check_content_type, check_sensors, decode_json, validate_route


def sample():
    return {
        "schema_version": "1.1", "firmware": "MILES_FIRMWARE 0.1.0-dev.2",
        "device_id": ":".join(["02"] + ["00"] * 4 + ["01"]), "boot_id": "boot-a-2-b-4", "uptime_ms": 100,
        "sensors": [
            {"id": "distance_01", "type": "distance", "unit": "mm", "validity": "unavailable",
             "online": False, "sequence": None, "sampled_at_ms": None, "age_ms": None,
             "reading": None, "range_status": None, "error": "sensor_absent"},
            {"id": "button_01", "type": "binary", "unit": "1", "validity": "valid",
             "online": True, "sequence": 1, "sampled_at_ms": 90, "age_ms": 10,
             "reading": 0, "error": None},
            {"id": "motion_01", "type": "binary", "unit": "1", "validity": "unavailable",
             "online": False, "sequence": None, "sampled_at_ms": None, "age_ms": None,
             "reading": None, "changed_at_ms": None, "error": "warming_up"},
        ],
    }


class ContractTests(unittest.TestCase):
    def test_button_telemetry(self):
        data = dict(wifi_status="connected", uptime_ms=100, free_heap=100000)
        validate_route("/api/telemetry", data)  # Previous dev.2 build
        diag = dict(gpio=5, xshut_gpio=25, volume_test=True, raw_level=0, stable_pressed=0,
                    samples=9, raw_edges=1, presses=0, releases=0, sampled_at_ms=99, max_gap_ms=17)
        validate_route("/api/telemetry", dict(data, button_diag=dict(diag, gpio=26)))
        data["button_diag"] = diag
        validate_route("/api/telemetry", data)
        for key, value in (("raw_level", True), ("gpio", 4), ("gpio", 26.0), ("gpio", 25), ("stable_pressed", 2),
                           ("volume_test", 1), ("presses", -1), ("releases", MODULUS)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "button-diag"):
                validate_route("/api/telemetry", dict(data, button_diag=dict(diag, **{key: value})))

    def test_json(self):
        self.assertEqual(decode_json(b'{"x":{"y":2}}'), {"x": {"y": 2}})

    def test_invalid_json(self):
        for text in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b'[]'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_json(text)

    def test_single_content_type(self):
        check_content_type([("content-type", "Text/HTML; charset=utf-8")], "text/html")
        check_content_type([("Content-Type", "application/json")], "application/json")

    def test_missing_content_type(self):
        with self.assertRaisesRegex(ValueError, "content-type-count"):
            check_content_type([], "application/json")

    def test_duplicate_content_type(self):
        for other in ("text/html; charset=utf-8", "application/json"):
            with self.subTest(other=other), self.assertRaisesRegex(ValueError, "content-type-count"):
                check_content_type([("Content-Type", "text/html; charset=utf-8"), ("content-type", other)],
                                   "text/html")

    def test_joined_content_type(self):
        with self.assertRaisesRegex(ValueError, "content-type"):
            check_content_type([("Content-Type", "text/html; charset=utf-8, text/html; charset=utf-8")], "text/html")

    def test_absence(self):
        self.assertEqual(check_sensors(sample(), True)[:3], (":".join(["02"] + ["00"] * 4 + ["01"]), "boot-a-2-b-4", 100))

    def test_button_is_numeric(self):
        data = sample()
        data["sensors"][1]["reading"] = False
        with self.assertRaisesRegex(ValueError, "reading"):
            check_sensors(data, True)

    def test_unavailable_fields(self):
        data = sample()
        data["sensors"][0]["sequence"] = 0
        with self.assertRaisesRegex(ValueError, "unavailable-fields"):
            check_sensors(data, True)

    def test_wrap_and_freshness(self):
        data = sample()
        button = data["sensors"][1]
        button.update(sampled_at_ms=MODULUS - 1, age_ms=101)
        check_sensors(data, True)
        button.update(sampled_at_ms=MODULUS - 4900, age_ms=5000, reading=None, validity="stale")
        check_sensors(data, True)
        button.update(validity="valid")
        with self.assertRaisesRegex(ValueError, "freshness"):
            check_sensors(data, True)

    def test_capabilities(self):
        validate_route("/api/capabilities", {"firmware": sample()["firmware"], "routes": list(ROUTES), "sensors": ["distance_01", "button_01", "motion_01"]})
        with self.assertRaisesRegex(ValueError, "capabilities"):
            validate_route("/api/capabilities", {"firmware": sample()["firmware"], "sensors": ["distance_01", "button_01", "motion_01"], "routes": list(ROUTES[1:])})

    def test_event_clock(self):
        before = dict(sample()["sensors"][1], changed_at_ms=None)
        next_row = dict(before, reading=1, sequence=2, sampled_at_ms=110)
        with self.assertRaisesRegex(ValueError, "missing-change"):
            check_progress(before, next_row)
        check_progress(before, dict(next_row, changed_at_ms=110))
        with self.assertRaisesRegex(ValueError, "motion-event"):
            check_progress(before, dict(next_row, changed_at_ms=105))

    def test_failed_probe_preserved(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        from io import StringIO
        import json
        from check_http import run
        output = StringIO()
        with patch("check_http.read_route", side_effect=[TimeoutError(), (sample(), 8)]), redirect_stdout(output):
            self.assertEqual(run(None, 0, 1, 1, True, ["/api/status", "/api/sensors"], None), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["routes"]["/api/status"]["failed"], 1)
        self.assertEqual(result["routes"]["/api/sensors"]["latency_ms"]["p99"], 8)
        self.assertEqual(result["sensors"]["button_01"]["distinct_publications"], 1)

    def test_motion(self):
        data = sample()
        row = data["sensors"][2]
        row.update(online=True, validity="valid", sequence=3, sampled_at_ms=90, age_ms=10,
                   reading=1, changed_at_ms=85, error=None)
        check_sensors(data, False)
        for key, value in (("reading", 2), ("changed_at_ms", True), ("error", "offline"), ("id", "button_01")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                bad = deepcopy(data)
                bad["sensors"][2][key] = value
                check_sensors(bad, False)

    def test_version(self):
        with self.assertRaises(ValueError):
            check_sensors(dict(sample(), schema_version="1.0"), False)

    def test_actuators(self):
        ir = dict(busy=False, armed=False, fault=False, submitted=1, completed_local=1, received=None)
        data = dict(ir=ir, led=dict(commanded_on=True))
        validate_route("/api/actuators", data)
        ir["received"] = True
        with self.assertRaises(ValueError):
            validate_route("/api/actuators", data)

    def test_progress(self):
        row = sample()["sensors"][1]
        check_progress(row, row)
        check_progress(dict(row, sequence=MODULUS-1, sampled_at_ms=MODULUS-10), row)
        for change in (dict(sequence=0), dict(reading=1), dict(sampled_at_ms=80), dict(sequence=2)):
            with self.assertRaises(ValueError):
                check_progress(row, dict(row, **change))

    def test_valid_distance(self):
        data = sample()
        distance = data["sensors"][0]
        distance.update(validity="valid", online=True, reading=200, range_status=0,
                        sequence=1, sampled_at_ms=90, age_ms=10, error=None)
        check_sensors(data, False)
        with self.assertRaisesRegex(ValueError, "distance-absent"):
            check_sensors(data, True)
        bad = deepcopy(data)
        bad["sensors"][0]["range_status"] = 5
        with self.assertRaisesRegex(ValueError, "valid-distance-status"):
            check_sensors(bad, False)


if __name__ == "__main__":
    unittest.main()
