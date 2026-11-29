#!/usr/bin/env python3
"""Build the result page from the round directories downloaded so far (possibly none)."""
import datetime
import html
import json
import os
import statistics
import sys
from pathlib import Path

CHECKERS = ("nano-lean gruszka mathgraph sokonanoda pestka kefir kefir-wasm "
            "con-ron con-ron-stream con-agua").split()
TIMED = [("mathlib", "mathlib"), ("cslib", "cslib"), ("navier-stokes-euler", "navier-stokes-euler"),
         ("init", "medium"), ("std", "medium"), ("cedar", "medium")]
COLUMNS = ["bad: rejected ✔", "bad: accepted ✘", "good: accepted ✔", "good: rejected ✘",
           "no expected outcome", "declined", "error / timeout"]
esc = lambda v: html.escape(str(v))


def column(r):
    status, correctness = r["status"], r["correctness"]
    if correctness == "declined":
        return 5
    if correctness == "error":
        return 6
    if correctness == "either":
        return 4
    if correctness == "correct":
        return 2 if status == "accepted" else 0
    return 1 if status == "accepted" else 3


def table(head, rows):
    out = ['<div class="wrap"><table><tr>' + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr>"]
    out += ["<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows]
    return "".join(out) + "</table></div>"


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    metas, results = {}, []
    for meta_file in sorted(source.rglob("meta.json")):
        meta = json.loads(meta_file.read_text())
        metas.setdefault(meta["group"], []).append(meta)
        for file in sorted(meta_file.parent.glob("*.json")):
            if file.name != "meta.json":
                results.append(dict(json.loads(file.read_text()), group=meta["group"], round=meta["round"]))

    repo = os.environ.get("GITHUB_REPOSITORY", "")
    run_id = os.environ.get("SOURCE_RUN_ID", "")
    log = f' · <a href="https://github.com/{esc(repo)}/actions/runs/{esc(run_id)}">run log</a>' if run_id else ""
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="robots" content="noindex,nofollow,noarchive">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<meta http-equiv="refresh" content="300">',
        '<title>kbench-runs</title><style>body{font-family:system-ui,sans-serif;margin:2em auto;max-width:64em;'
        'padding:0 1em}table{border-collapse:collapse;width:100%;margin-bottom:2em}td,th{border-bottom:1px solid #ccc;'
        'padding:.4em .6em;text-align:right}td:nth-child(2),th:nth-child(2){text-align:left}.wrap{overflow-x:auto}'
        '</style></head><body><h1>Lean proof checker timings</h1>',
        '<p>Independent same-machine measurement on free GitHub runners. <b>Not</b> the official Lean Kernel Arena; '
        'numbers are not comparable with it. Derived from <a href="https://github.com/leanprover/lean-kernel-arena">'
        'leanprover/lean-kernel-arena</a>.</p>',
        f'<p>Page updated {now}{log} · <a href="results.json">raw data</a></p>',
        '<p>For each test all checkers run one after another on one machine, in rotating order. Ranked by correctness, '
        'then median wall time. Differences smaller than the spread are ties. Different tests may run on different '
        'CPUs, so do not compare times across tables. Results with fewer than the planned rounds are preliminary.</p>',
    ]

    for test, group in TIMED:
        info = metas.get(group, [])
        parts.append(f"<h2>{esc(test)}</h2>")
        rows = []
        for checker in CHECKERS:
            data = [r for r in results if r["group"] == group and r["test"] == test and r["checker"] == checker]
            if not data:
                failed = any(checker in m["failed_builds"] for m in info)
                rows.append(((2, 0), [checker, "build failed" if failed else "pending"] + ["–"] * 7))
                continue
            walls = [r["wall_time"] for r in data]
            median = statistics.median(walls)
            verdicts = ", ".join(sorted({r["status"] for r in data}))
            ok = all(r["correctness"] == "correct" for r in data)
            rows.append(((0 if ok else 1, median), [
                checker, verdicts, f'{len(data)}/{info[0]["rounds"]}', f"{median:.2f}",
                f"{min(walls):.2f}–{max(walls):.2f}", f"{100 * (max(walls) - min(walls)) / median if median else 0:.1f}%",
                f'{statistics.median(r["cpu_time"] for r in data):.2f}', f'{max(r["max_rss"] for r in data) / 1e9:.2f}',
                ", ".join(sorted({m["cpu_model"] for m in info if m["round"] in {r["round"] for r in data}}))]))
        if info:
            cpus = ", ".join(sorted({m["cpu_model"] for m in info}))
            parts.append(f'<p>CPU: <b>{esc(cpus)}</b>, {esc(info[0]["logical_cpus"])} logical CPUs</p>')
        rows.sort(key=lambda r: r[0])
        parts.append(table(["#", "checker", "result", "rounds", "wall median (s)", "min–max (s)", "spread",
                            "CPU time (s)", "peak RSS (GB)", "CPU model"],
                           [[i if key[0] < 2 else "–"] + row for i, (key, row) in enumerate(rows, 1)]))

    parts.append("<h2>Correctness on the remaining tests</h2>")
    rows = []
    for checker in CHECKERS:
        data = [r for r in results if r["group"] == "small" and r["checker"] == checker]
        counts = [0] * len(COLUMNS)
        for r in data:
            counts[column(r)] += 1
        key = (0, counts[1], counts[3], counts[6], counts[5]) if data else (1,)
        failed = any(checker in m["failed_builds"] for m in metas.get("small", []))
        rows.append((key, [checker] + ([len(data)] + counts if data else
                                       ["build failed" if failed else "pending"] + ["–"] * len(COLUMNS))))
    rows.sort(key=lambda r: r[0])
    parts.append(table(["#", "checker", "tests"] + COLUMNS,
                       [[i if key[0] == 0 else "–"] + row for i, (key, row) in enumerate(rows, 1)]))
    parts.append("</body></html>")

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text("\n".join(parts))
    (out / "results.json").write_text(json.dumps({"runs": metas, "results": results}))


if __name__ == "__main__":
    main()
