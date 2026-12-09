import os
import re
import sys
import subprocess

from pathlib import Path
from time import perf_counter

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parent.parent

CAMPAIGNS = {
    "simulator": 45,
    "write": 30,
    "api": 34,
    "robustness": 20,
    "pytest": 52,
    "communication": 24,
    "integrity": 22,
    "temporal": 22,
    "extended": 46,
    "endurance": 30,
}

def main():
    started = perf_counter()
    results = []

    for name, expected in CAMPAIGNS.items():
        path = DIRECTORY / f"campaign_{name}.py"

        print(f"\n=== RUNNING: {name.upper()} ===", flush=True)

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["ESP32_HOST"] = "127.0.0.1"
        env["ESP32_PORT"] = "1"

        try:
            process = subprocess.run(
                [sys.executable, "-"],
                input=path.read_text(encoding="utf-8"),
                cwd=ROOT,
                env=env,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=300
            )

            output = process.stdout
            print(output)

            if name == "pytest":
                match = re.search(
                    r"(\d+) passed", output
                )
                failure = re.search(
                    r"\b[1-9]\d* (?:failed|errors?|skipped|xfailed|xpassed)\b",
                    output
                )
                failed = bool(failure)
                total_ok = True
            else:
                match = re.search(
                    r"^PASS:\s*(\d+)", output, re.M
                )

                failures = re.search(
                    r"^FAIL:\s*(\d+)", output, re.M
                )

                total = re.search(
                    r"^TOTAL(?: EXECUTED)?:\s*(\d+)",
                    output, re.M
                )

                failed = (
                    failures is None
                    or int(failures.group(1)) != 0
                )

                total_ok = (
                    total is not None
                    and int(total.group(1)) == expected
                )

            passed = int(match.group(1)) if match else 0

            valid = (
                process.returncode == 0
                and passed == expected
                and not failed
                and total_ok
                and f"FINAL {name.upper()} REPORT" in output
            )

            results.append((name, expected, passed, valid))

        except Exception as exc:
            print("CAMPAIGN ERROR:", exc)
            results.append((name, expected, 0, False))

    print("\n=== FINAL QUALIFICATION REPORT ===")

    for name, expected, passed, valid in results:
        status = "PASS" if valid else "FAIL"
        print(
            f"{status:4} | {name:15} | "
            f"{passed}/{expected}"
        )

    expected = sum(x[1] for x in results)
    passed = sum(x[2] for x in results)
    failed = sum(not x[3] for x in results)

    print("\nTOTAL:", expected)
    print("PASS:", passed)
    print("FAILED CAMPAIGNS:", failed)
    print("DURATION:", round(perf_counter()-started, 3))

    return 0 if failed == 0 and passed == expected else 1

if __name__ == "__main__":
    sys.exit(main())