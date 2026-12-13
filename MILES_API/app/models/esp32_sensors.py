"""M091.3 wire format. Do not coerce JSON strings or booleans to numbers."""
import json
import re
from dataclasses import dataclass

MOD = 1 << 32
SPECS = {"distance_01": ("distance", "mm"), "button_01": ("binary", "1")}
STALE_MS = 5000
MAX_BYTES = 16384
DEVICE = re.compile(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}")


class ProtocolError(ValueError):
    """Fixed diagnostic codes only, never raw payloads."""


def require(ok, code):
    if not ok:
        raise ProtocolError(code)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate_key")
    return obj


def reject(_):
    raise ProtocolError("numeric_format")


def uint(n):
    return type(n) is int and 0 <= n < MOD


@dataclass(frozen=True)
class Sample:
    id: str
    type: str
    unit: str
    online: bool
    validity: str
    reading: int | None
    sequence: int | None
    sampled_at_ms: int | None
    age_ms: int | None
    error: str | None
    range_status: int | None = None

    @classmethod
    def parse(cls, row, uptime):
        require(type(row) is dict and type(row.get("id")) is str
                and row["id"] in SPECS, "sensor")
        distance = row["id"] == "distance_01"
        keys = set(cls.__annotations__)
        if not distance:
            keys.remove("range_status")
        require(set(row) == keys, "sensor_fields")
        x = cls(**row)
        require((x.type, x.unit) == SPECS[x.id], "type_unit")
        require(x.validity in ("valid", "stale", "invalid", "unavailable")
                and x.online is (x.validity != "unavailable"), "state")
        require(x.error is None or (type(x.error) is str and
                re.fullmatch(r"[a-zA-Z0-9_ .:-]{1,128}", x.error)), "error")
        require(x.range_status is None or (uint(x.range_status)
                and x.range_status < 255), "status")
        times = (x.sequence, x.sampled_at_ms, x.age_ms)
        if not x.online:
            require(all(t is None for t in times) and x.range_status is None,
                    "absent_metadata")
        else:
            require(all(map(uint, times)) and
                    (uptime - x.sampled_at_ms) % MOD == x.age_ms, "time")
            require((x.age_ms >= STALE_MS) == (x.validity == "stale"), "age")
        if x.validity == "valid":
            require(x.error is None and uint(x.reading) and
                    (1 <= x.reading <= 4000 and x.range_status == 0
                     if distance else x.reading in (0, 1)), "reading")
        else:
            require(x.reading is None, "masked_reading")
            if distance and x.online:
                # The driver maps the sentinel status 255 to null on the wire.
                if x.range_status is None:
                    errors = ("no_target", "invalid_range_status_255")
                elif x.range_status == 0:
                    errors = ("distance_out_of_range",)
                    if x.validity == "stale":
                        errors += (None,)
                else:
                    errors = (f"invalid_range_status_{x.range_status}",)
                require(x.error in errors, "range_error")
        return x


@dataclass(frozen=True)
class Frame:
    schema_version: str
    firmware: str
    device_id: str
    boot_id: str
    uptime_ms: int
    sensors: tuple[Sample, ...]

    @classmethod
    def decode(cls, raw, expected_device):
        require(0 < len(raw) <= MAX_BYTES, "size")
        try:
            d = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                           parse_constant=reject, parse_float=reject)
        except ProtocolError:
            raise
        except (ValueError, RecursionError):
            raise ProtocolError("json") from None
        require(type(d) is dict and set(d) == set(cls.__annotations__), "frame")
        require(d["schema_version"] == "1.0" and
                d["firmware"] == "MILES_FIRMWARE 0.1.0-dev.1", "version")
        device = d["device_id"]
        require(type(device) is str and DEVICE.fullmatch(device)
                and device.upper() == expected_device.upper(), "identity")
        d["device_id"] = device.upper()
        require(type(d["boot_id"]) is str and
                re.fullmatch(r"boot-[a-f0-9]{1,8}(?:-[a-f0-9]{1,8}){3}", d["boot_id"]),
                "boot")
        require(uint(d["uptime_ms"]), "uptime")
        require(type(d["sensors"]) is list and len(d["sensors"]) == 2, "inventory")
        d["sensors"] = tuple(Sample.parse(x, d["uptime_ms"]) for x in d["sensors"])
        require({x.id for x in d["sensors"]} == SPECS.keys(), "inventory")
        return cls(**d)
