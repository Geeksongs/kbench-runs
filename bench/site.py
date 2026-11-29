#!/usr/bin/env python3
"""Build the result page from the round directories downloaded so far (possibly none)."""
import datetime
import html
import json
import math
import os
import statistics
import sys
from pathlib import Path

CHECKERS = {
    "nano-lean": "Rust", "gruszka": "Rust", "mathgraph": "Rust", "sokonanoda": "Rust", "pestka": "Aver",
    "kefir": "Rust", "kefir-wasm": "Rust → Wasm", "con-ron": "Rust", "con-ron-stream": "Rust",
    "con-agua": "x86 Assembly",
}
# test, runner group, tab label
TIMED = [("mathlib", "mathlib", "Mathlib"), ("cslib", "cslib", "CSLib"),
         ("init", "medium", "Init"), ("cedar", "medium", "Cedar")]
COLUMNS = ["Bad: Rejected ✔", "Bad: Accepted ✘", "Good: Accepted ✔", "Good: Rejected ✘",
           "No Expected Outcome", "Declined", "Error / Timeout"]
esc = lambda v: html.escape(str(v))
# Display form of a checker name: nano-lean -> Nano-Lean
title = lambda name: "-".join(part.capitalize() for part in name.split("-"))

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#06060a;color:#e9e7f2;font-family:Inter,system-ui,sans-serif;padding:0 24px 80px}
a{color:#c3b5ff;text-decoration:none}a:hover{color:#ece7ff;text-decoration:underline}
a:focus-visible,button:focus-visible{outline:2px solid #c3b5ff;outline-offset:3px}
.page{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:72px}
.serif{font-family:'Cormorant Garamond',Georgia,serif}.mono{font-family:'JetBrains Mono',ui-monospace,monospace}
.muted{color:#9b97b5}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px;padding:28px 0;border-bottom:1px solid #1d1b2b}
.brand{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.brand b{font-size:22px;font-weight:500}
.badge{font-size:11px;border:1px solid #4a4020;color:#f2d58a;border-radius:999px;padding:3px 10px}
nav{display:flex;flex-wrap:wrap;gap:28px;font-size:14px}
.hero{display:flex;flex-wrap:wrap;align-items:center;gap:48px}
.hero>div{flex:1 1 440px;min-width:0;display:flex;flex-direction:column;gap:28px}
.hero figure{flex:1 1 400px;min-width:0;margin:0;display:flex;flex-direction:column;align-items:center;gap:12px}
.hero svg{width:100%;max-width:480px;height:auto;font-size:12px}
h1{margin:0;font-weight:400;font-size:clamp(52px,8vw,80px);line-height:1.02}h1 em{color:#c3b5ff}
h2{margin:0;font-weight:500;font-size:44px}h3{margin:0;font-size:16px}
.lead{margin:0;max-width:520px;font-size:17px;line-height:1.7;color:#a9a6bf}
.stats{display:flex;flex-wrap:wrap;gap:40px}.stats b{display:block;font-weight:400;font-size:44px}
.stats span{font-size:13px;color:#9b97b5}
section{display:flex;flex-direction:column;gap:24px}
.bar-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:20px}
.tabs{display:flex;flex-wrap:wrap;gap:8px}
.tabs button{min-height:44px;padding:0 20px;border-radius:999px;cursor:pointer;font:13px 'JetBrains Mono',monospace;border:1px solid #2b2840;background:transparent;color:#b9b6cf}
.tabs button[aria-pressed=true]{border-color:#c3b5ff;background:#c3b5ff;color:#0b0a12}
.wrap{overflow-x:auto;border:1px solid #1d1b2b;border-radius:14px;background:#0b0a12}
table{width:100%;border-collapse:collapse;font-size:13px}
th{font-weight:500;font-size:12px;color:#9b97b5;text-align:right;padding:16px 14px;border-bottom:1px solid #1d1b2b}
td{text-align:right;padding:16px 14px;border-bottom:1px solid #16141f;color:#b9b6cf;font-family:'JetBrains Mono',monospace;white-space:nowrap}
th.l,td.l{text-align:left}
td.rank{font-family:'Cormorant Garamond',serif;font-style:italic;font-size:30px;color:#9b97b5;text-align:left}
td.name b{display:block;font-size:15px;font-weight:500;color:#e9e7f2}
td.name span{font-family:Inter,sans-serif;font-size:12px;color:#9b97b5}
td.big{font-size:17px;color:#e9e7f2}td.cpu{font-family:Inter,sans-serif;font-size:12px;white-space:normal;min-width:140px}
td.track{width:30%;min-width:140px}
.fill{display:block;height:6px;border-radius:3px;background:#8f7ce8;box-shadow:0 0 12px #8f7ce850}
tr.first{background:#14110a}tr.first td.rank{color:#f2d58a}tr.first .fill{background:#f2d58a;box-shadow:0 0 16px #f2d58a80}
.note{margin:0;font-size:13px;line-height:1.7;color:#9b97b5}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1px;background:#1d1b2b;border:1px solid #1d1b2b;border-radius:14px;overflow:hidden}
.cards div{background:#0b0a12;padding:28px;display:flex;flex-direction:column;gap:12px}
.cards i{font-size:28px;color:#c3b5ff}.cards p{margin:0;font-size:14px;line-height:1.65;color:#a9a6bf}
footer{border-top:1px solid #1d1b2b;padding-top:28px;font-size:13px;line-height:1.7;color:#9b97b5}
"""

JS = """
const buttons=[...document.querySelectorAll('.tabs button')];
function show(id){if(!buttons.some(b=>b.dataset.tab===id))id=buttons[0].dataset.tab;
for(const b of buttons){const on=b.dataset.tab===id;b.setAttribute('aria-pressed',on);
document.getElementById('t-'+b.dataset.tab).hidden=!on}}
for(const b of buttons)b.onclick=()=>{history.replaceState(null,'','#'+b.dataset.tab);show(b.dataset.tab)};
show(location.hash.slice(1));
"""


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


def timed_rows(test, group, metas, results):
    info = metas.get(group, [])
    rows = []
    for checker in CHECKERS:
        data = [r for r in results if r["group"] == group and r["test"] == test and r["checker"] == checker]
        if not data:
            failed = any(checker in m["failed_builds"] for m in info)
            rows.append({"checker": checker, "state": "Build Failed" if failed else "Pending", "ok": False})
            continue
        walls = [r["wall_time"] for r in data]
        median = statistics.median(walls)
        done = {r["round"] for r in data}
        rows.append({
            "checker": checker,
            "state": ", ".join(sorted({r["status"].title() for r in data})),
            "ok": all(r["correctness"] == "correct" for r in data),
            "wall": median,
            "rounds": f'{len(data)}/{info[0]["rounds"]}',
            "spread": f"{100 * (max(walls) - min(walls)) / median:.1f}%" if len(walls) > 1 and median else "–",
            "cpu_time": statistics.median(r["cpu_time"] for r in data),
            "rss": max(r["max_rss"] for r in data) / 1e9,
            # 0 when the runner exposes no hardware counter
            "instructions": statistics.median(r.get("instructions", 0) for r in data),
            "cpu": ", ".join(sorted({m["cpu_model"] for m in info if m["round"] in done})),
        })
    rows.sort(key=lambda r: (not r["ok"], "wall" not in r, r.get("wall", 0)))
    return rows


def timed_table(rows):
    best = min((r["wall"] for r in rows if r["ok"]), default=0)
    worst = max((r["wall"] for r in rows if "wall" in r), default=0)
    out = ['<div class="wrap"><table><thead><tr><th class="l">Rank</th><th class="l">Checker</th>'
           '<th class="l">Wall Time</th><th>Seconds</th><th>× Best</th><th>Spread</th><th>Rounds</th>'
           '<th>Instructions</th><th>CPU Time</th><th>Peak RSS</th><th class="l">CPU Model</th></tr></thead><tbody>']
    for index, r in enumerate(rows, 1):
        measured = "wall" in r
        rank = f"{index:02d}" if r["ok"] else "–"
        ratio = f'{r["wall"] / best:.2f}' if r["ok"] and best else "–"
        instructions = f'{r["instructions"] / 1e9:.1f} G' if measured and r["instructions"] else "–"
        bar = f'<span class="fill" style="width:{100 * r["wall"] / worst:.1f}%"></span>' if measured and worst else ""
        out.append(
            f'<tr{" class=first" if r["ok"] and index == 1 else ""}><td class="rank">{rank}</td>'
            f'<td class="l name"><b>{esc(title(r["checker"]))}</b><span>{esc(CHECKERS[r["checker"]])} · {esc(r["state"])}</span></td>'
            f'<td class="track">{bar}</td>'
            + (f'<td class="big">{r["wall"]:.2f} s</td><td>{ratio}</td>'
               f'<td>{r["spread"]}</td><td>{r["rounds"]}</td><td>{instructions}</td><td>{r["cpu_time"]:.2f} s</td><td>{r["rss"]:.2f} GB</td>'
               f'<td class="l cpu">{esc(r["cpu"])}</td>' if measured else "<td>–</td>" * 7 + '<td class="l">–</td>')
            + "</tr>")
    return "".join(out) + "</tbody></table></div>"


def orbit(rows):
    """Distance from the centre is proportional to the measured mathlib time."""
    ranked = [r for r in rows if r["ok"]]
    out = ['<svg viewBox="-60 0 640 520" role="img" class="mono" aria-label="Orbit chart of mathlib check time: '
           'faster checkers sit closer to the centre">',
           '<g fill="none" stroke="#252238">']
    out += [f'<circle cx="260" cy="260" r="{r}"/>' for r in (40, 90, 140, 190)]
    out.append('<circle cx="260" cy="260" r="240" stroke-dasharray="2 6"/><path d="M260 8v504M8 260h504" stroke="#16141f"/></g>'
               '<circle cx="260" cy="260" r="14" fill="#c3b5ff" opacity="0.12"/><circle cx="260" cy="260" r="3" fill="#e9e7f2"/>')
    if ranked:
        low, high = ranked[0]["wall"], ranked[-1]["wall"]
        points = []
        for i, r in enumerate(ranked):
            angle = math.radians(-90 + 360 * i / len(CHECKERS))
            radius = 40 + (200 * (r["wall"] - low) / (high - low) if high > low else 0)
            points.append((260 + radius * math.cos(angle), 260 + radius * math.sin(angle), math.cos(angle), r["checker"]))
        out.append('<path d="M' + "L".join(f"{x:.0f} {y:.0f}" for x, y, _, _ in points) +
                   '" fill="none" stroke="#c3b5ff" stroke-opacity="0.4"/>')
        for i, (x, y, cos, name) in enumerate(points):
            color = "#f2d58a" if i == 0 else "#c3b5ff"
            anchor = "start" if cos > 0.2 else "end" if cos < -0.2 else "middle"
            dx = 10 if anchor == "start" else -10 if anchor == "end" else 0
            dy = -12 if anchor == "middle" else 4
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{6 if i == 0 else 4.5}" fill="{color}"/>'
                       f'<text x="{x + dx:.0f}" y="{y + dy:.0f}" text-anchor="{anchor}" '
                       f'fill="{color if i == 0 else "#b9b6cf"}">{esc(title(name))}</text>')
    caption = ("Mathlib Check Time · Closer to the Centre Is Faster" if ranked
               else "Awaiting the First Mathlib Results")
    return "<figure>" + "".join(out) + f'</svg><figcaption class="note">{caption}</figcaption></figure>'


def correctness_table(metas, results):
    rows = []
    for checker in CHECKERS:
        data = [r for r in results if r["group"] == "small" and r["checker"] == checker]
        counts = [0] * len(COLUMNS)
        for r in data:
            counts[column(r)] += 1
        failed = any(checker in m["failed_builds"] for m in metas.get("small", []))
        key = (0, counts[1], counts[3], counts[6], counts[5]) if data else (1,)
        rows.append((key, checker, len(data), counts, "Build Failed" if failed else "Pending"))
    rows.sort(key=lambda r: r[0])
    out = ['<div class="wrap"><table><thead><tr><th class="l">Rank</th><th class="l">Checker</th><th>Tests</th>'
           + "".join(f"<th>{esc(c)}</th>" for c in COLUMNS) + "</tr></thead><tbody>"]
    for index, (_, checker, total, counts, state) in enumerate(rows, 1):
        cells = [total, *counts] if total else ["–"] * (len(COLUMNS) + 1)
        out.append(f'<tr><td class="rank">{f"{index:02d}" if total else "–"}</td>'
                   f'<td class="l name"><b>{esc(title(checker))}</b><span>{"" if total else state}</span></td>'
                   + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "".join(out) + "</tbody></table></div>"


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
    log = f' · <a href="https://github.com/{esc(repo)}/actions/runs/{esc(run_id)}">Run Log</a>' if run_id else ""
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    planned = max((m["rounds"] for g, ms in metas.items() if g != "small" for m in ms), default=1)
    timed = {test: timed_rows(test, group, metas, results) for test, group, _ in TIMED}
    source_link = f'<a href="https://github.com/{esc(repo)}">Source</a>' if repo else ""

    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="robots" content="noindex,nofollow,noarchive">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="refresh" content="300">'
        '<title>Lean Kernel Arena — Unofficial Rerun</title>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400;1,500'
        '&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;700&display=swap">'
        f'<style>{CSS}</style></head><body><div class="page">',
        '<header><div class="brand"><b class="serif">Lean Kernel Arena</b><span class="badge">Unofficial Rerun</span></div>'
        f'<nav><a href="#board">Leaderboard</a><a href="#correctness">Correctness</a><a href="#method">Method</a>{source_link}'
        '<a href="https://arena.lean-lang.org/">Official Arena</a></nav></header>',
        '<div class="hero"><div><div class="mono muted" style="font-size:12px;letter-spacing:.18em">'
        'Unofficial Same-Machine Rerun · Lean 4 Proof Checkers</div>'
        '<h1 class="serif">Lean Kernel<br><em>Arena</em></h1>'
        '<p class="lead">Ten proof checkers verify the same theorems, one after another on one machine. '
        'Correctness is ranked first, then time.</p>'
        f'<div class="stats"><div><b class="serif">{len(CHECKERS)}</b><span>Checkers</span></div>'
        f'<div><b class="serif">{planned}</b><span>Round{"s" if planned > 1 else ""} per Large Test</span></div>'
        '<div><b class="serif">0</b><span>Concurrent Runs</span></div></div></div>',
        orbit(timed["mathlib"]), "</div>",
        '<section id="board"><div class="bar-top"><h2 class="serif">The Leaderboard</h2><div class="tabs">',
    ]
    parts += [f'<button type="button" data-tab="{test}" aria-pressed="false">{esc(label)}</button>'
              for test, _, label in TIMED]
    parts.append("</div></div>")
    parts += [f'<div id="t-{test}">{timed_table(timed[test])}</div>' for test, _, _ in TIMED]
    parts += [
        '<p class="note">With a single round there is no spread yet, so treat small differences as ties. Different tests '
        'may run on different CPUs: do not compare times across tabs. '
        f'Page updated {now}{log} · <a href="results.json">Raw Data</a></p></section>',
        '<section id="correctness"><h2 class="serif">Correctness on the Remaining Tests</h2>',
        correctness_table(metas, results), "</section>",
        '<section id="method"><h2 class="serif">The Rite of Measurement</h2><div class="cards">'
        '<div><i class="serif">I.</i><h3>One Machine</h3><p>For each test, all checkers run on the same runner, never at the same time.</p></div>'
        '<div><i class="serif">II.</i><h3>One Pass First</h3><p>Each checker currently runs once per test. Repeated rounds rotate the order and report the median and spread.</p></div>'
        '<div><i class="serif">III.</i><h3>Wall Time</h3><p>Ranking uses measured wall time. User-space instruction counts are shown where the runner provides them.</p></div>'
        '<div><i class="serif">IV.</i><h3>Open Record</h3><p>CPU model, run log and raw data are published with the results.</p></div>'
        "</div></section>",
        '<footer>Independent measurement, not the official Lean Kernel Arena; numbers are not comparable with it. Derived from '
        '<a href="https://github.com/leanprover/lean-kernel-arena">leanprover/lean-kernel-arena</a> (Apache 2.0).</footer>'
        f"</div><script>{JS}</script></body></html>",
    ]

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text("".join(parts))
    (out / "results.json").write_text(json.dumps({"runs": metas, "results": results}))


if __name__ == "__main__":
    main()
