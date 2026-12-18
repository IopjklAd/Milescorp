import json
import sys
from pathlib import Path


def reject_constant(token):
    raise ValueError(f"non-standard JSON constant: {token}")


runs = {}
for row in Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines():
    name, status, resets, measurements, body = row.split("\t", 4)
    if name in runs:
        raise ValueError(f"duplicate response: {name}")
    runs[name] = (int(status), int(resets), int(measurements),
                  json.loads(body, parse_constant=reject_constant) if name in ("outputs", "diagnostics") else
                  json.loads(body, parse_constant=reject_constant)["sensors"])

passed = failed = 0


def check(ok, name):
    global passed, failed
    print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed += bool(ok)
    failed += not ok


def distance(name):
    return runs[name][3][0]


def button(name):
    return runs[name][3][1]


check(len(runs) == 21 and all(row[0] == 200 for row in runs.values()), "all sketch requests served")
check(all(sensor["validity"] == "unavailable" for sensor in runs["startup"][3]), "startup cache")
check(button("button_first")["reading"] == 0 and button("button_first")["sequence"] == 1, "first released publication")
check(distance("distance_first")["reading"] == 315 and distance("distance_first")["range_status"] == 0
      and runs["distance_first"][1:3] == (1, 1), "real sketch valid distance path")
check(distance("lost")["validity"] == "unavailable" and distance("lost")["reading"] is None
      and distance("lost")["sequence"] is None and distance("lost")["error"] is not None, "I2C loss reaches HTTP cache")
check(button("button_cached")["sequence"] == 1 and button("button_cached")["sampled_at_ms"] == 50, "button cache held before period")
check(button("button_periodic")["sequence"] == 2 and button("button_periodic")["sampled_at_ms"] == 2050, "periodic button update")
check(button("button_debouncing")["reading"] == 0 and button("button_debouncing")["sequence"] == 2, "button stays stable before debounce")
check(button("button_pressed")["reading"] == 1 and button("button_pressed")["sequence"] == 3, "button changes at debounce")
check(distance("before_retry")["validity"] == "unavailable" and runs["before_retry"][1:3] == (1, 1), "restored bus still respects retry interval")
check(distance("retry_reset")["validity"] == "unavailable" and runs["retry_reset"][1:3] == (1, 1), "retry has a separate reset state")
check(distance("recovered")["reading"] == 486 and distance("recovered")["validity"] == "valid"
      and distance("recovered")["sequence"] > distance("distance_first")["sequence"]
      and runs["recovered"][1:3] == (2, 2), "fresh distance after recovery")
def motion(name):
    return runs[name][3][2]


check(motion("warming")["error"] == "warming_up" and motion("warming")["reading"] is None, "PIR warmup")
check(motion("rest")["reading"] == 0 and motion("rest")["changed_at_ms"] is None, "first level is not an edge")
check(motion("glitch")["sequence"] == 1 and motion("glitch")["reading"] == 0, "PIR glitch suppressed")
check(motion("movement")["reading"] == 1 and motion("movement")["changed_at_ms"] == 60080, "PIR event")
check(button("during_tx")["reading"] == 0 and motion("during_tx")["reading"] == 1 and
      distance("during_tx")["validity"] == "valid", "all sensors while IR active")
check(motion("tx_complete")["sequence"] == 2, "no publication from HTTP request")
check(motion("periodic")["sequence"] == 3 and motion("periodic")["changed_at_ms"] == 60080, "resample without edge")
check(motion("quiet")["reading"] == 0 and motion("quiet")["changed_at_ms"] == 62111, "PIR return to rest")
diag = runs["diagnostics"][3]["button_diag"]
single = "--single" in sys.argv
portable = "--portable" in sys.argv
pin = int(sys.argv[sys.argv.index("--xshut")+1]) if "--xshut" in sys.argv else 16
button_pin = int(sys.argv[sys.argv.index("--button")+1]) if "--button" in sys.argv else 5
check(diag["gpio"] == button_pin and diag["xshut_gpio"] == pin and diag["volume_test"] is portable,
      "actual compiled button profile")
check(diag["stable_pressed"] == 0 and diag["raw_level"] == 1, "released and raw high")
check(diag["presses"] == diag["releases"] == (2 if single else 3 if portable else 1)
      and diag["raw_edges"] == diag["presses"] * 2, "filtered and raw event counts")
check(diag["samples"] > diag["raw_edges"] and diag["sampled_at_ms"] == 62121 == runs["diagnostics"][3]["uptime_ms"]
      and diag["max_gap_ms"] >= 8000, "sampling clock and gap")
out = runs["outputs"][3]
check(out["ir"]["completed_local"] == (2 if single else 1) and out["ir"]["received"] is None and
      not out["led"]["commanded_on"], "local completion only")
if "--combined" in sys.argv:
    combined = Path(sys.argv[sys.argv.index("--combined")+1]).read_text(encoding="utf-8-sig").splitlines()
    check(len(combined) == 6, "three combined press/release cycles")
    for line, (label, level, pir, online) in zip(combined, (
        ("down1", 1, 0, True), ("up1", 0, 0, True),
        ("down2", 1, 1, True), ("up2", 0, 1, True),
        ("down3", 1, 0, False), ("up3", 0, 0, False),
    )):
        name, status, _, _, body = line.split("\t", 4)
        tof, btn, motion_row = json.loads(body, parse_constant=reject_constant)["sensors"]
        check(name == label and status == "200" and btn["validity"] == "valid"
              and btn["reading"] == level and motion_row["reading"] == pir
              and tof["validity"] == ("valid" if online else "unavailable"),
              f"combined sensors {label}")
print(f"PASSED: {passed}\nFAILED: {failed}")
sys.exit(bool(failed))
