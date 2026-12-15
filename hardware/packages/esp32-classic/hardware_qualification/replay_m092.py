"""Verify native HTTP and integration outputs without opening sockets."""
import json
import sys
from email.message import Message
from pathlib import Path
from unittest.mock import patch

import check_http as collector


class Response:
    def __init__(self, status, content_type, raw):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.headers["Content-Length"] = str(len(raw))
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def getheader(self, key):
        return self.headers.get(key)

    def getheaders(self):
        return self.headers.items()

    def read(self, size):
        return self.raw[:size]


def replay(directory):
    rows = {}
    frames = []
    for line in (directory / "http/tests.txt").read_text(encoding="utf-8-sig").splitlines():
        name, status, mime, count, header, body = line.split("\t")
        collector.check(count == "1" and mime == header and name not in rows, "headers-or-duplicate")
        rows[name] = int(status), header, bytes.fromhex(body)

    for line in (directory / "integration/tests.txt").read_text(encoding="utf-8-sig").splitlines():
        name, status, _, _, body = line.split("\t")
        collector.check(status == "200", "integration-status")
        data = collector.decode_json(body.encode())
        if name == "outputs":
            collector.validate_route("/api/actuators", data)
        elif name == "diagnostics":
            collector.validate_route("/api/telemetry", data)
            collector.check("button_diag" in data, "missing-button-diag")
        else:
            frames.append(data)

    class Connection:
        def __init__(self, *args, **kwargs):
            self.response = None

        def request(self, method, route, payload, headers):
            if route == "/api/echo":
                # Only this body is synthesized, using the collector's own probe.
                collector.check(method == "POST", "echo-method")
                reply = dict(echo=json.loads(payload), received_ms=10)
                self.response = (200, "application/json", json.dumps(reply).encode())
            elif route == "/api/sensors":
                self.response = (200, "application/json", json.dumps(frames[0]).encode())
            else:
                aliases = {"/": "root", "/api/health": "health_on", "/api/telemetry": "telemetry1"}
                self.response = rows[aliases.get(route, route.split("/")[-1])]

        def getresponse(self):
            return Response(*self.response)

        def close(self):
            pass

    with patch.object(collector, "HTTPConnection", Connection):
        result = collector.run(None, 0, 1, 1, False, collector.ROUTES, None)
        if result:
            raise SystemExit(result)

    previous = {}
    for frame in frames:
        _, _, _, records = collector.check_sensors(frame, False)
        for name, row in records.items():
            if row["online"]:
                if name in previous:
                    collector.check_progress(previous[name], row)
                previous[name] = row
    collector.check(len(frames) == 19 and len(previous) == 3, "integration-inventory")
    print("Validated integration frames", len(frames))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Use python -B replay_m092.py <native output directory>")
    replay(Path(sys.argv[1]))
