#!/usr/bin/env python3
"""Run checkers on tests in several rounds on one machine and summarise the timings."""
import argparse
import datetime
import html
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_rounds"


def machine_info():
    def field(path, key):
        for line in Path(path).read_text().splitlines():
            if line.startswith(key):
                return line.split(":", 1)[1].strip()
        return "unknown"

    return {
        "cpu_model": field("/proc/cpuinfo", "model name"),
        "logical_cpus": os.cpu_count(),
        "mem_total": field("/proc/meminfo", "MemTotal"),
        "kernel": platform.release(),
        "runner_image": f"{os.environ.get('ImageOS', '?')} {os.environ.get('ImageVersion', '?')}",
        "commit": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
    }


def test_files(test):
    return list((ROOT / "_build" / "tests").glob(f"{test}.ndjson"))


def run(checkers, tests, rounds):
    shutil.rmtree(OUT, ignore_errors=True)
    for number in range(rounds):
        shift = number % len(checkers)
        order = checkers[shift:] + checkers[:shift]
        dest = OUT / f"round{number + 1}"
        dest.mkdir(parents=True)
        for test in tests:
            for checker in order:
                # Same page-cache state for every checker
                for file in test_files(test):
                    with open(file, "rb") as f:
                        while f.read(1 << 24):
                            pass
                result = ROOT / "_results" / f"{checker}_{test}.json"
                result.unlink(missing_ok=True)
                subprocess.run([str(ROOT / "lka.py"), "run", "--checker", checker, "--test", test],
                               cwd=ROOT, check=True)
                shutil.copy2(result, dest / result.name)


def summarise(checkers, tests, info):
    rows = []
    for test in tests:
        measured = []
        for checker in checkers:
            data = [json.loads(p.read_text()) for p in sorted(OUT.glob(f"round*/{checker}_{test}.json"))]
            walls = [d["wall_time"] for d in data]
            median = statistics.median(walls)
            measured.append({
                "test": test,
                "checker": checker,
                "status": ",".join(sorted({d["status"] for d in data})),
                "correctness": ",".join(sorted({d["correctness"] for d in data})),
                "rounds": len(data),
                "wall_median": median,
                "wall_min": min(walls),
                "wall_max": max(walls),
                "spread_pct": 100 * (max(walls) - min(walls)) / median if median else 0,
                "cpu_median": statistics.median(d["cpu_time"] for d in data),
                "max_rss": max(d["max_rss"] for d in data),
            })
        rows.extend(sorted(measured, key=lambda r: (r["correctness"] != "correct", r["wall_median"])))

    (OUT / "summary.json").write_text(json.dumps({"machine": info, "rows": rows}, indent=2))
    lines = [
        f"CPU: **{info['cpu_model']}**, {info['logical_cpus']} logical CPUs, {info['mem_total']}", "",
        "| test | checker | result | wall median (s) | min–max (s) | spread | CPU median (s) | peak RSS (GB) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['test']} | {r['checker']} | {r['status']} ({r['correctness']}) | {r['wall_median']:.2f} "
            f"| {r['wall_min']:.2f}–{r['wall_max']:.2f} | {r['spread_pct']:.1f}% | {r['cpu_median']:.2f} "
            f"| {r['max_rss'] / 1e9:.2f} |")
    page(rows, info)
    text = "\n".join(lines) + "\n"
    (OUT / "summary.md").write_text(text)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text)


def page(rows, info):
    esc = lambda v: html.escape(str(v))
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    log = f"https://github.com/{repo}/actions/runs/{info['run_id']}" if info["run_id"] else ""
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="robots" content="noindex,nofollow,noarchive">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>kbench-runs</title><style>body{font-family:system-ui,sans-serif;margin:2em auto;max-width:60em;'
        'padding:0 1em}table{border-collapse:collapse;width:100%;margin-bottom:2em}td,th{border-bottom:1px solid #ccc;'
        'padding:.4em .6em;text-align:right}td:nth-child(2),th:nth-child(2){text-align:left}.wrap{overflow-x:auto}</style></head><body>',
        '<h1>Lean proof checker timings</h1>',
        '<p>Independent same-machine measurement. <b>Not</b> the official Lean Kernel Arena; numbers are not '
        'comparable with it. Derived from <a href="https://github.com/leanprover/lean-kernel-arena">'
        'leanprover/lean-kernel-arena</a>.</p>',
        f'<p>CPU: <b>{esc(info["cpu_model"])}</b>, {esc(info["logical_cpus"])} logical CPUs, {esc(info["mem_total"])}'
        f'<br>Measured: {now}' + (f' · <a href="{esc(log)}">run log</a>' if log else '') +
        ' · <a href="summary.json">raw data</a></p>',
        '<p>Ranked by correctness, then median wall time. Differences smaller than the spread are ties.</p>',
    ]
    for test in dict.fromkeys(r["test"] for r in rows):
        parts.append(f'<h2>{esc(test)}</h2><div class="wrap"><table><tr><th>#</th><th>checker</th><th>result</th>'
                     '<th>rounds</th><th>wall median (s)</th><th>min–max (s)</th><th>spread</th>'
                     '<th>CPU (s)</th><th>peak RSS (GB)</th></tr>')
        for rank, r in enumerate((r for r in rows if r["test"] == test), 1):
            cells = [rank, r["checker"], r["correctness"], r["rounds"], f'{r["wall_median"]:.2f}',
                     f'{r["wall_min"]:.2f}–{r["wall_max"]:.2f}', f'{r["spread_pct"]:.1f}%',
                     f'{r["cpu_median"]:.2f}', f'{r["max_rss"] / 1e9:.2f}']
            parts.append("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in cells) + "</tr>")
        parts.append("</table></div>")
    parts.append("</body></html>")
    (OUT / "index.html").write_text("\n".join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkers", required=True, help="space-separated checker names")
    parser.add_argument("--tests", required=True, help="space-separated test names")
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    checkers, tests = args.checkers.split(), args.tests.split()
    info = machine_info()
    print(json.dumps(info, indent=2), flush=True)
    run(checkers, tests, args.rounds)
    summarise(checkers, tests, info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
