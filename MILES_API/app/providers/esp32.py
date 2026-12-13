"""Read-only ESP32 provider. No simulated fallback and no implicit proxy."""
import asyncio
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone

import httpx

from app.models.esp32_sensors import Frame, MAX_BYTES, ProtocolError, SPECS, STALE_MS, require
from app.models.sensor import DataOrigin, Sensor, SensorType
from app.providers.base import BaseProvider
from app.services.esp_store import outage, persist


async def fetch(client, url, device):
    async with client.stream("GET", url, headers={"Accept-Encoding": "identity"},
                             follow_redirects=False) as response:
        require(response.status_code == 200, "http_status")
        h = response.headers
        types = h.get_list("content-type")
        require(len(types) == 1 and re.fullmatch(
            r'application/json(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?',
            types[0].strip(), re.I), "content_type")
        require(h.get("content-encoding", "identity").lower() == "identity", "encoding")
        sizes = h.get_list("content-length")
        if sizes:
            require("transfer-encoding" not in h and len(sizes) == 1 and
                    re.fullmatch(r"[0-9]{1,6}", sizes[0]) and
                    int(sizes[0]) <= MAX_BYTES, "length")
        elif "transfer-encoding" in h:
            require(h["transfer-encoding"].lower() == "chunked", "transfer")
        body = bytearray()
        async for part in response.aiter_raw():
            require(len(body) + len(part) <= MAX_BYTES, "size")
            body.extend(part)
        require(not sizes or int(sizes[0]) == len(body), "truncated")
        return Frame.decode(body, device)


class ESP32Provider(BaseProvider):
    supported_sensor_types = (SensorType.DISTANCE, SensorType.BINARY)
    data_origin = DataOrigin.REAL

    def __init__(self, config, database, *, transport=None,
                 clock=time.monotonic, utc=lambda: datetime.now(timezone.utc)):
        super().__init__()
        self.db = database
        self.device = config.MILES_ESP32_DEVICE_ID.upper()
        self.url = httpx.URL(scheme="http", host=config.ESP32_HOST,
                             port=config.ESP32_PORT, path="/api/sensors")
        self.interval = config.MILES_SENSOR_INTERVAL
        self.timeout = config.MILES_SENSOR_TIMEOUT
        self.maximum = config.MILES_SENSOR_BACKOFF_MAX
        self.clock, self.utc = clock, utc
        self.client = httpx.AsyncClient(transport=transport, timeout=self.timeout,
                                        trust_env=False, limits=httpx.Limits(max_connections=1))
        self._lock = asyncio.Lock()
        self._stop = asyncio.Event()
        self._task = None
        self._frame = None
        self._received = None
        self._samples = {}
        self.inserted = self.successes = self.failures = 0
        self.delay = self.interval

    async def poll(self):
        if self._lock.locked() or self._stop.is_set():
            return False
        async with self._lock:
            try:
                self.client.cookies.clear()
                frame = await asyncio.wait_for(
                    fetch(self.client, self.url, self.device), self.timeout)
                received, at = self.utc(), self.clock()
                n = await asyncio.to_thread(persist, self.db, frame, received)
            except (TimeoutError, httpx.TimeoutException):
                code = "timeout"
            except ProtocolError as exc:
                code = str(exc)
            except (sqlite3.Error, RuntimeError):
                code = "storage"
            except (httpx.HTTPError, httpx.InvalidURL, OSError):
                code = "communication"
            else:
                # A frozen reply cannot renew freshness. Retain at most one
                # acquisition estimate and monotonic deadline per sensor.
                for sample in frame.sensors:
                    if not sample.online:
                        continue
                    key = (frame.boot_id, sample.sequence, sample.sampled_at_ms)
                    deadline = at + (STALE_MS - sample.age_ms) / 1000
                    estimate = received - timedelta(milliseconds=sample.age_ms)
                    old = self._samples.get(sample.id)
                    if old and old[0] == key:
                        deadline, estimate = min(deadline, old[1]), old[2]
                    self._samples[sample.id] = (key, deadline, estimate)
                self._frame, self._received = frame, received
                self.inserted += n
                self.successes += 1
                self.last_error = None
                self.consecutive_failures = 0
                self.delay = self.interval
                return True

            self.last_error = code
            self.failures += 1
            self.consecutive_failures += 1
            self.delay = min(self.maximum, self.interval * 2 ** min(16, self.consecutive_failures))
            if code != "storage":
                try:
                    await asyncio.to_thread(outage, self.db, self.device, code, self.utc())
                except (sqlite3.Error, RuntimeError):
                    self.last_error = "storage"
            return False

    async def _run(self):
        while not self._stop.is_set():
            await self.poll()
            try:
                await asyncio.wait_for(self._stop.wait(), self.delay)
            except TimeoutError:
                pass

    def start(self):
        if self._task is None and not self._stop.is_set():
            self._task = asyncio.create_task(self._run())

    async def close(self):
        self._stop.set()
        try:
            if self._task:
                await self._task
        finally:
            async with self._lock:
                await self.client.aclose()
                self.is_active = False

    def health_check(self):
        return dict(super().health_check(), enabled=True, successes=self.successes,
                    failures=self.failures, publications=self.inserted, delay_s=self.delay,
                    metrology_qualified=False, authenticated=False)

    def get_measurement(self, sensor_id):
        if sensor_id not in SPECS:
            return None
        kind, unit = SPECS[sensor_id]
        result = dict(sensor_id=sensor_id, type=kind, unit=unit, data_origin="real",
                      timestamp_utc=None, value=None, online=False, data_validity="unavailable",
                      error=self.last_error or "waiting", metadata={})
        if self.last_error or self._frame is None or not self.is_active:
            return result
        x = next(s for s in self._frame.sensors if s.id == sensor_id)
        validity = x.validity
        estimate = None
        if x.online:
            _, deadline, estimate = self._samples[sensor_id]
            if self.clock() >= deadline:
                validity = "stale"
        result.update(online=x.online, data_validity=validity, error=x.error,
                      value=x.reading if validity == "valid" else None,
                      timestamp_utc=estimate.isoformat() if estimate else None,
                      metadata=dict(sequence=x.sequence, sampled_at_ms=x.sampled_at_ms,
                                    age_ms=x.age_ms, range_status=x.range_status,
                                    received_utc=self._received.isoformat(),
                                    uptime_ms=self._frame.uptime_ms))
        return result

    def get_sensor(self, sensor_id):
        m = self.get_measurement(sensor_id)
        if not m:
            return None
        # The embedded clock and monotonic elapsed time govern freshness.
        now = datetime.now(timezone.utc)
        seen = self._received if self._received and self._received <= now else None
        acquired = datetime.fromisoformat(m["timestamp_utc"]) if seen and m["timestamp_utc"] else None
        return Sensor(id=sensor_id, type=m["type"], online=m["online"], last_seen=seen,
                      last_error=m["error"], last_reading=m["value"], last_reading_at=acquired,
                      last_reading_validity=m["data_validity"], last_reading_origin=self.data_origin,
                      metadata=m["metadata"], consecutive_failures=self.consecutive_failures,
                      schema_version="1.0", created_at=now, updated_at=now)

    def get_all_sensors(self):
        return {key: self.get_sensor(key) for key in SPECS}

    def update_sensor_state(self, sensor_id, online, error=None):
        raise RuntimeError("Read-only provider")
