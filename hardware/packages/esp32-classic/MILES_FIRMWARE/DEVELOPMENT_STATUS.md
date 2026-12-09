# MILES_FIRMWARE - Development checkpoint

Date: 2026-12-09
Version: 0.1.0-dev.1
Target: esp32:esp32:esp32
Status: NOT QUALIFIED - development only

## Verified build

Independent clean compilation, step 79.
Arduino CLI 1.6.0.
ESP32 core 4.0.0.
Compile exit code: 0.

Flash: 1084975 / 1310720 bytes.
Static RAM: 61692 / 327680 bytes.

Reference binary SHA256:
C614E748B3824BD474300E97983EBFD562496DE799E33FD9AE846E64EC4AA12B

The binary is intentionally not tracked.

## Changes

- Startup I2C initialization order corrected.
- Legacy dataIsReady boolean semantics restored.
- HTTP error JSON serialization corrected.
- Freshness threshold harmonized.
- Boot identifier generated once per session.
- Local PWFusion VL53L3C 1.0.0 driver integrated.
- I2C transport checks and ST error propagation improved.
- Original upstream licenses retained.
- Global Arduino library left unchanged.

## Tests

Previous native test reports:
- JSON production helpers: 16/16 passed.
- Independent behavioral specifications: 17/17 passed.

These results precede the latest driver modifications.
They do not qualify the current production modules.

## Remaining work

- Propagate actual ST initialization and readiness errors.
- Expose native per-target RangeStatus.
- Complete non-blocking ranging state machine.
- Improve sensor availability and recovery semantics.
- Correct button freshness.
- Verify uptime and timestamp rollover.
- Update and verify HTTP sensor contract.
- Test actual production modules.
- Generate coverage and qualification runner.
- Perform hardware validation.

No upload or physical validation performed.
Historical OpenCode reports are retained locally but are
not authoritative qualification evidence.

## Pre-publication verification - Step 82

- Firmware files: 103.
- Forbidden files detected: 0.
- Potential secret pattern matches: 0.
- Secret scan is heuristic, not exhaustive.
- JSON production helper tests: 16/16 passed.
- Independent logic tests: 17/17 passed.
- Native compiler warnings: 3.
- ESP32 clean build: exit 0.
- Flash: 1084975 / 1310720 bytes.
- Static RAM: 61692 / 327680 bytes.
- Local driver compilation confirmed.

Step 82 binary SHA256:
E560258BAFB7D7F09698EE020DD92DC04E8C9161E506AF94079C3DCC2918845C

Binary hash differs from step 79.
Identical binary reproducibility is not established.

The current checkpoint remains NOT QUALIFIED.
No physical validation or upload performed.
Production driver and manager tests remain outstanding.
