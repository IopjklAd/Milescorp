# MILES_FIRMWARE - Sensor JSON contract 1.0

Development contract - not hardware qualified.

Endpoint: GET /api/sensors

## Root fields

| Field | Type | Meaning |
|---|---|---|
| schema_version | string | Contract version 1.0 |
| firmware | string | Firmware name and version |
| device_id | string | Device MAC identifier |
| boot_id | string | Random identifier stable within boot |
| uptime_ms | integer | Device milliseconds modulo 2^32 |
| sensors | array | Sensor records |

## Sensor fields

| Field | Type | Meaning |
|---|---|---|
| id | string | distance_01 or button_01 |
| type | string | distance or binary |
| online | boolean | Cache availability |
| reading | number or null | Fresh valid reading |
| unit | string | mm or 1 |
| validity | string | valid, invalid, stale, unavailable |
| sequence | integer or null | Published acquisition identifier |
| sampled_at_ms | integer or null | Device acquisition time |
| age_ms | integer or null | Age at serialization |
| range_status | integer or null | Native ST status, distance only |
| error | string or null | Local diagnostic |

## Validity precedence

1. unavailable: no available acquisition.
2. stale: acquisition age >= 5000 ms.
3. invalid: fresh but invalid acquisition.
4. valid: fresh and valid acquisition.

## Rules

- Invalid, stale and unavailable readings are null.
- Unavailable records have null sequence and timestamps.
- Invalid acquisitions retain their acquisition identity.
- HTTP requests do not refresh acquisition timestamps.
- No UTC timestamps are fabricated.
- Device times use unsigned 32-bit modular arithmetic.
- Device times wrap after approximately 49.7 days.
- Sequence counters are unsigned 32-bit values.
- Published distance sequence gaps are normal.
- Distance uses the first returned target.
- Only ST RangeStatus 0 is accepted as valid.
- RangeStatus 255 is serialized as null.
- Nominal publication interval: 2000 ms.
- Button requires 50 ms of stable input.
- Button publishes initially, on stable transitions and periodically.
- A released button cannot be distinguished from an unplugged button.
- Online does not establish physical presence.
- Boot identifiers are probabilistically unique.
- NaN and Infinity are not accepted.
- Physical provenance is not yet qualified.
