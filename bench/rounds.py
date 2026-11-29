#!/usr/bin/env python3
"""Take the checker of one slot: build it if needed and run it on every test of this machine."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def field(path, key):
    for line in Path(path).read_text().splitlines():
        if line.startswith(key):
            return line.split(":", 1)[1].strip()
    return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", required=True)
    parser.add_argument("--checkers", required=True, help="space-separated checker names")
    parser.add_argument("--tests", required=True, help="space-separated test names or patterns")
    parser.add_argument("--slot", type=int, required=True, help="position in this round, from 0")
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--rounds", type=int, required=True)
    args = parser.parse_args()

    dest = ROOT / "_slot"
    shutil.rmtree(dest, ignore_errors=True)
    checkers = args.checkers.split()
    if args.slot >= len(checkers):
        return 0
    # The order rotates from round to round
    checker = checkers[(args.slot + args.round - 1) % len(checkers)]
    dest.mkdir()

    state = ROOT / "_build" / "bench-state"
    state.mkdir(parents=True, exist_ok=True)
    built, broken = state / f"{checker}.built", state / f"{checker}.failed"
    if not built.exists() and not broken.exists():
        ok = subprocess.run([str(ROOT / "lka.py"), "build-checker", checker], cwd=ROOT).returncode == 0
        (built if ok else broken).touch()
        if not ok:
            print(f"::warning::build of {checker} failed")
    failed = [checker] if broken.exists() else []
    # Let the writes of the build reach the disk before measuring
    os.sync()
    tests_dir = ROOT / "_build" / "tests"
    results_dir = ROOT / "_results"
    # The expected outcome of each test, to score declines and errors
    sys.path.insert(0, str(ROOT))
    import lka
    expected = {t["name"]: t.get("outcome") for t in lka.load_tests()}
    for test in [] if failed else args.tests.split():
        # Same page-cache state for every checker
        for file in tests_dir.rglob("*.ndjson"):
            if fnmatch(str(file.relative_to(tests_dir).with_suffix("")), test):
                with open(file, "rb") as f:
                    while f.read(1 << 24):
                        pass
        shutil.rmtree(results_dir, ignore_errors=True)
        if subprocess.run([str(ROOT / "lka.py"), "run", "--checker", checker, "--test", test], cwd=ROOT).returncode:
            print(f"::warning::run of {checker} on {test} failed")
        for result in results_dir.glob("*.json"):
            data = json.loads(result.read_text())
            data.pop("stdout", None)
            data.pop("stderr", None)
            data["expected"] = expected.get(data["test"])
            (dest / result.name).write_text(json.dumps(data))

    meta = {
        "group": args.group, "round": args.round, "rounds": args.rounds, "failed_builds": failed,
        "cpu_model": field("/proc/cpuinfo", "model name"),
        "logical_cpus": os.cpu_count(),
        "mem_total": field("/proc/meminfo", "MemTotal"),
        "kernel": platform.release(),
        "runner_image": f"{os.environ.get('ImageOS', '?')} {os.environ.get('ImageVersion', '?')}",
        "commit": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
    }
    (dest / "meta.json").write_text(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
