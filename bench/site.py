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
# As in the official arena: virtual time = instructions / 6 G instructions per second
RATE = 6e9
ROOT = Path(__file__).resolve().parent.parent
esc = lambda v: html.escape(str(v))
# Display form of a checker name: nano-lean -> Nano-Lean
title = lambda name: "-".join(part.capitalize() for part in name.split("-"))

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#06060a;color:#e9e7f2;font-family:Inter,system-ui,sans-serif;padding:0 24px 80px}
a{color:#c3b5ff;text-decoration:none}a:hover{color:#ece7ff;text-decoration:underline}
a:focus-visible,button:focus-visible{outline:2px solid #c3b5ff;outline-offset:3px}
.page{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:72px}
.serif{font-family:'Cormorant Garamond',Georgia,serif;font-variant-numeric:lining-nums}.mono{font-family:'JetBrains Mono',ui-monospace,monospace}
.muted{color:#9b97b5}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px;padding:28px 0;border-bottom:1px solid #1d1b2b}
.brand{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.brand b{font-size:22px;font-weight:500}
.legend{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px 24px;margin:0;padding:0;list-style:none;font-size:13px;line-height:1.6;color:#9b97b5}
.legend li{display:flex;gap:10px}.legend span{flex:0 0 22px;text-align:center}.legend b{font-weight:500;color:#e9e7f2}
details{border:1px solid #1d1b2b;border-radius:14px;background:#0b0a12}
summary{cursor:pointer;padding:18px 20px;font-size:14px;min-height:44px}details .wrap{border:0;border-top:1px solid #1d1b2b;border-radius:0}
.glance div b{font-family:'Cormorant Garamond',Georgia,serif;font-weight:500;font-size:30px}
.glance span{font-size:12px;color:#9b97b5}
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
th.group{text-align:center;font-size:20px;border-left:1px solid #1d1b2b}.gl{border-left:1px solid #1d1b2b}
th small{display:block;margin-top:4px;font-size:11px;color:#9b97b5;white-space:nowrap}
.score th{padding:12px 10px}.score td{padding:14px 10px}.score th:not(.l),.score td:not(.l):not(.rank){text-align:center}
.score th.icon{font-size:20px;min-width:110px}
td.zero{color:#55536b}td.bad{color:#ff8f8f;font-weight:700}
.wrap{overflow-x:auto;border:1px solid #1d1b2b;border-radius:14px;background:#0b0a12}
table{width:100%;border-collapse:collapse;font-size:13px}
th{font-weight:500;font-size:12px;color:#9b97b5;text-align:right;padding:16px 14px;border-bottom:1px solid #1d1b2b}
td{text-align:right;padding:16px 14px;border-bottom:1px solid #16141f;color:#b9b6cf;font-family:'JetBrains Mono',monospace;white-space:nowrap}
th.l,td.l{text-align:left}
td.rank{font-family:'Cormorant Garamond',serif;font-style:italic;font-size:30px;font-variant-numeric:lining-nums;color:#9b97b5;text-align:left}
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


def duration(seconds):
    if seconds >= 3600:
        return f"{seconds / 3600:.3g} h"
    return f"{seconds / 60:.3g} min" if seconds >= 60 else f"{seconds:.3g} s"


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
            "cpu_time": statistics.median(r["cpu_time"] for r in data),
            "rss": max(r["max_rss"] for r in data) / 1e9,
            # 0 when the runner exposes no hardware counter
            "instructions": statistics.median(r.get("instructions", 0) for r in data),
            "cpu": ", ".join(sorted({m["cpu_model"] for m in info if m["round"] in done})),
        })
    rows.sort(key=lambda r: (not r["ok"], not r.get("instructions"), r.get("instructions", 0), r.get("wall", 0)))
    return rows


def timed_table(rows):
    counted = [r for r in rows if r["ok"] and r["instructions"]]
    best = min((r["instructions"] for r in counted), default=0)
    worst = max((r["instructions"] for r in counted), default=0)
    head = ["Virtual Time ⏱️", "× Best", "Instructions", "Wall Time",
            "CPU Time", "Peak Memory 🧠"]
    out = ['<div class="wrap"><table><thead><tr><th class="l">Rank</th><th class="l">Checker</th><th class="l"></th>'
           + "".join(f"<th>{h}</th>" for h in head) + '<th class="l">CPU Model</th></tr></thead><tbody>']
    for index, r in enumerate(rows, 1):
        ranked = r["ok"] and bool(r.get("instructions"))
        rank = f"{index:02d}" if ranked else "–"
        bar = f'<span class="fill" style="width:{100 * r["instructions"] / worst:.1f}%"></span>' if ranked else ""
        if "wall" in r:
            n = r["instructions"]
            cells = [duration(n / RATE) if n else "–", f"{n / best:.2f}" if ranked else "–",
                     f"{n / 1e9:.1f} G" if n else "–", duration(r["wall"]),
                     duration(r["cpu_time"]), f'{r["rss"]:.1f} GB']
            cpu = esc(r["cpu"])
        else:
            cells, cpu = ["–"] * len(head), "–"
        out.append(
            f'<tr{" class=first" if ranked and index == 1 else ""}><td class="rank">{rank}</td>'
            f'<td class="l name"><b>{esc(title(r["checker"]))}</b><span>{esc(CHECKERS[r["checker"]])} · {esc(r["state"])}</span></td>'
            f'<td class="track">{bar}</td><td class="big">{cells[0]}</td>'
            + "".join(f"<td>{c}</td>" for c in cells[1:]) + f'<td class="l cpu">{cpu}</td></tr>')
    return "".join(out) + "</tbody></table></div>"


def orbit(rows):
    """Distance from the centre is proportional to the measured mathlib time."""
    ranked = [r for r in rows if r["ok"] and r.get("instructions")]
    out = ['<svg viewBox="-60 0 640 520" role="img" class="mono" aria-label="Orbit chart of mathlib virtual time: '
           'faster checkers sit closer to the centre">',
           '<g fill="none" stroke="#252238">']
    out += [f'<circle cx="260" cy="260" r="{r}"/>' for r in (40, 90, 140, 190)]
    out.append('<circle cx="260" cy="260" r="240" stroke-dasharray="2 6"/><path d="M260 8v504M8 260h504" stroke="#16141f"/></g>'
               '<circle cx="260" cy="260" r="14" fill="#c3b5ff" opacity="0.12"/><circle cx="260" cy="260" r="3" fill="#e9e7f2"/>')
    if ranked:
        low, high = ranked[0]["instructions"], ranked[-1]["instructions"]
        points = []
        for i, r in enumerate(ranked):
            angle = math.radians(-90 + 360 * i / len(CHECKERS))
            radius = 40 + (200 * (r["instructions"] - low) / (high - low) if high > low else 0)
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
    caption = ("Mathlib Virtual Time · Closer to the Centre Is Faster" if ranked
               else "Awaiting the First Mathlib Results")
    return "<figure>" + "".join(out) + f'</svg><figcaption class="note">{caption}</figcaption></figure>'


def score(checker, metas, results):
    """The counts and the sort key of the official arena."""
    data = [r for r in results if r["checker"] == checker]
    count = dict.fromkeys(["rr", "rw", "rd", "ar", "aw", "ad", "er", "ed"], 0)
    for r in data:
        status, correctness = r["status"], r["correctness"]
        # The expected outcome, recovered from status and correctness
        if correctness == "either":
            count["er"] += 1
            continue
        if status in ("declined", "error", "timeout"):
            group = r.get("expected") or "a"
            count[{"reject": "rd", "either": "ed"}.get(group, "ad")] += 1
        elif status == "rejected":
            count["rr" if correctness == "correct" else "aw"] += 1
        else:
            count["ar" if correctness == "correct" else "rw"] += 1
    mathlib = [r for r in data if r["test"] == "mathlib" and r["status"] == "accepted"]
    instructions = statistics.median(r["instructions"] for r in mathlib) if mathlib else 0
    memory = max((r["max_rss"] for r in mathlib), default=0) / 1e9
    failed = any(checker in m["failed_builds"] for ms in metas.values() for m in ms)
    # Final only once every group has reported this checker
    done = {r["group"] for r in data}
    complete = done >= {"mathlib", "cslib", "medium", "small"}
    declined = count["rd"] + count["ad"] + count["ed"]
    key = (not complete, not data, count["rw"], count["aw"], instructions or float("inf"), declined)
    return {"checker": checker, "count": count, "instructions": instructions, "memory": memory, "total": len(data),
            "complete": complete, "failed": failed, "key": key}


def summary_table(metas, results):
    rows = sorted((score(c, metas, results) for c in CHECKERS), key=lambda r: r["key"])
    out = ['<div class="wrap"><table class="score"><thead><tr><th class="l" rowspan="2">Rank</th><th class="l" rowspan="2">Checker</th>'
           '<th class="group" colspan="3" title="Invalid proofs, expected to be rejected">✋<small>Invalid Proofs</small></th>'
           '<th class="group" colspan="3" title="Valid proofs, expected to be accepted">👍<small>Valid Proofs</small></th>'
           '<th class="group" colspan="2" title="No expected outcome">🤷<small>Either</small></th>'
           '<th class="gl icon" rowspan="2" title="Virtual CPU time to process mathlib">⏱️<small>Mathlib Time</small></th>'
           '<th class="icon" rowspan="2" title="Peak memory for mathlib">🧠<small>Peak Memory</small></th></tr><tr>'
           '<th class="gl" title="Correctly rejected">✅</th><th title="Wrongly accepted">❌</th><th title="Declined">🚫</th>'
           '<th class="gl" title="Correctly accepted">✅</th><th title="Wrongly rejected">❌</th><th title="Declined">🚫</th>'
           '<th class="gl" title="Accepted or rejected">✅</th><th title="Declined">🚫</th></tr></thead><tbody>']
    for index, r in enumerate(rows, 1):
        c, checker = r["count"], r["checker"]
        state = ("Build Failed" if r["failed"] else "Pending" if not r["total"]
                 else CHECKERS[checker] if r["complete"] else f'{CHECKERS[checker]} · In Progress')
        cells = []
        for key in ["rr", "rw", "rd", "ar", "aw", "ad", "er", "ed"]:
            classes = ["gl"] if key in ("rr", "ar", "er") else []
            if key in ("rw", "aw") and c[key]:
                classes.append("bad")
            if r["total"] and not c[key]:
                classes.append("zero")
            cells.append(f'<td class="{" ".join(classes)}">{c[key] if r["total"] else "–"}</td>')
        time = duration(r["instructions"] / RATE) if r["instructions"] else "–"
        memory = f'{r["memory"]:.1f} GB' if r["memory"] else "–"
        first = " class=first" if r["complete"] and index == 1 else ""
        out.append(f'<tr{first}><td class="rank">{f"{index:02d}" if r["complete"] else "–"}</td>'
                   f'<td class="l name"><b>{esc(title(checker))}</b><span>{state}</span></td>'
                   "".join(cells)
                   + f'<td class="big gl">{time}</td><td>{memory}</td></tr>')
    return "".join(out) + "</tbody></table></div>"


LEGEND = [
    ("✋", "Invalid Proofs", "tests that a sound checker must reject."),
    ("👍", "Valid Proofs", "tests that a complete checker must accept."),
    ("🤷", "Either", "corner cases where accepting and rejecting are both fine; not scored."),
    ("✅", "Correct", "the expected answer; under 🤷, any answer."),
    ("❌", "Wrong", "under ✋ an invalid proof was accepted; under 👍 a valid proof was rejected."),
    ("🚫", "Declined", "the checker declined, crashed or timed out."),
    ("⏱️", "Mathlib Time", "virtual CPU time on mathlib: instructions at 6.0 G per second. Lower is faster."),
    ("🧠", "Peak Memory", "largest resident memory while checking mathlib. Lower is better."),
]
MARK = ('<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true" fill="none" stroke="#c3b5ff" stroke-width="1.2">'
        '<circle cx="13" cy="13" r="11.5"/><circle cx="13" cy="13" r="5.5"/><path d="M13 1.5v23"/></svg>')
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 26 26' fill='none' stroke='%23c3b5ff' "
           "stroke-width='1.6'%3E%3Ccircle cx='13' cy='13' r='11.5'/%3E%3Ccircle cx='13' cy='13' r='5.5'/%3E%3Cpath d='M13 1.5v23'/%3E%3C/svg%3E")


def legend():
    items = "".join(f"<li><span>{icon}</span><div><b>{name}</b> — {text}</div></li>" for icon, name, text in LEGEND)
    return f'<ul class="legend">{items}</ul>'


def glance(metas, results):
    """The conclusions a reader wants first, from what has been measured so far."""
    rows = [score(c, metas, results) for c in CHECKERS]
    tested = [r for r in rows if r["total"]]
    timed = [r for r in rows if r["instructions"] and not r["count"]["rw"] and not r["count"]["aw"]]
    if not tested:
        return ""
    cards = []
    if timed:
        timed.sort(key=lambda r: r["instructions"])
        first = timed[0]
        lead = (f' {timed[1]["instructions"] / first["instructions"]:.2f}× faster than {title(timed[1]["checker"])}.'
                if len(timed) > 1 else "")
        cards.append(("Fastest on Mathlib", title(first["checker"]),
                      f'{duration(first["instructions"] / RATE)} virtual time.{lead}'))
        light = min(timed, key=lambda r: r["memory"])
        cards.append(("Least Memory on Mathlib", title(light["checker"]), f'{light["memory"]:.1f} GB at peak.'))
    wrong = [title(r["checker"]) for r in tested if r["count"]["rw"] or r["count"]["aw"]]
    cards.append(("Wrong Answers", ", ".join(wrong) if wrong else "None So Far",
                  f"Over the tests finished by {len(tested)} of {len(CHECKERS)} checkers."))
    note = f"Mathlib comparisons cover {len(timed)} of {len(CHECKERS)} checkers so far, among those with no wrong answer."
    return ('<div class="cards glance">' + "".join(
        f'<div><span>{esc(head)}</span><b>{esc(value)}</b><p>{esc(text)}</p></div>' for head, value, text in cards)
        + f'</div><p class="note">{note}</p>')


def history(current, repo):
    """Every earlier run that produced results, newest first; nothing is ever dropped."""
    blocks = []
    for file in sorted((ROOT / "history").glob("*.json"), reverse=True):
        data = json.loads(file.read_text())
        if data["run_id"] == current:
            continue
        cpus = {(g, m["round"]): m["cpu_model"] for g, ms in data["runs"].items() for m in ms}
        timed = [r for r in data["results"] if r["group"] != "small"]
        rows = []
        for r in sorted(timed, key=lambda r: (r["test"], r["wall_time"])):
            n = r.get("instructions", 0)
            cells = [duration(n / RATE) if n else "–", f"{n / 1e9:.1f} G" if n else "–", duration(r["wall_time"]),
                     duration(r["cpu_time"]), f'{r["max_rss"] / 1e9:.1f} GB']
            rows.append(f'<tr><td class="l">{esc(r["test"])}</td><td class="l">{esc(title(r["checker"]))}</td>'
                        f'<td class="l">{esc(r["status"].title())}</td>' + "".join(f"<td>{c}</td>" for c in cells)
                        + f'<td class="l cpu">{esc(cpus.get((r["group"], r["round"]), "–"))}</td></tr>')
        date = min((r.get("date", "") for r in data["results"]), default="")
        link = (f' · <a href="https://github.com/{esc(repo)}/blob/main/history/{esc(file.name)}">Full Data</a>' if repo else "")
        others = len(data["results"]) - len(timed)
        blocks.append(
            f'<details{" open" if not blocks else ""}><summary class="mono">{esc(date)} · Run {esc(data["run_id"])} · '
            f'{len(timed)} timed results' + (f", {others} correctness results" if others else "") + f'{link}</summary>'
            '<div class="wrap"><table><thead><tr><th class="l">Test</th><th class="l">Checker</th><th class="l">Result</th>'
            '<th>Virtual Time ⏱️</th><th>Instructions</th><th>Wall Time</th><th>CPU Time</th><th>Peak Memory 🧠</th>'
            '<th class="l">CPU Model</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div></details>")
    if not blocks:
        return ""
    return ('<section id="history"><h2 class="serif">History</h2><p class="note">Earlier runs, kept as measured. They are not '
            'part of the ranking above: runs may use different machines and settings. A dash means that runner had no '
            'instruction counter.</p>' + "".join(blocks) + "</section>")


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
        f'<link rel="icon" href="{FAVICON}">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400;1,500'
        '&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;700&display=swap">'
        f'<style>{CSS}</style></head><body><div class="page">',
        '<header><div class="brand">' + MARK + '<b class="serif">Lean Kernel Arena</b><span class="badge">Unofficial Rerun</span></div>'
        f'<nav><a href="#ranking">Ranking</a><a href="#board">Per Test</a><a href="#history">History</a><a href="#method">Method</a>{source_link}'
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
        '<section id="ranking"><h2 class="serif">The Leaderboard</h2>',
        glance(metas, results),
        summary_table(metas, results),
        legend(),
        '<p class="note">Scored like the official arena: first by wrongly accepted invalid proofs (✋ ❌), then by wrongly rejected '
        'valid proofs (👍 ❌), then by mathlib virtual time (⏱️), then by declined tests (🚫). Virtual time is the instruction count '
        'at 6.0 G instructions per second. A rank appears once a checker has finished every test group. '
        'std and navier-stokes-euler are not run here.</p></section>',
        '<section id="board"><div class="bar-top"><h2 class="serif">Per Test</h2><div class="tabs">',
    ]
    parts += [f'<button type="button" data-tab="{test}" aria-pressed="false">{esc(label)}</button>'
              for test, _, label in TIMED]
    parts.append("</div></div>")
    parts += [f'<div id="t-{test}">{timed_table(timed[test])}</div>' for test, _, _ in TIMED]
    parts += [
        '<p class="note">Ranked by virtual time. Wall and CPU time are measured on the runner named in the last column. '
        f'Page updated {now}{log} · <a href="results.json">Raw Data</a></p></section>',
        history(run_id, repo),
        '<section id="method"><h2 class="serif">The Rite of Measurement</h2><div class="cards">'
        '<div><i class="serif">I.</i><h3>One Machine</h3><p>For each test, all checkers run on the same runner, never at the same time.</p></div>'
        '<div><i class="serif">II.</i><h3>One Pass First</h3><p>Each checker currently runs once per test. Repeated rounds rotate the order and report the median.</p></div>'
        '<div><i class="serif">III.</i><h3>Virtual Time</h3><p>As in the official arena, time is derived from instruction counts. Only runners with a hardware counter are used.</p></div>'
        '<div><i class="serif">IV.</i><h3>Open Record</h3><p>CPU model, run log and raw data are published with the results.</p></div>'
        "</div></section>",
        '<footer>Independent measurement, not the official Lean Kernel Arena: same scoring rules, different hardware, fewer tests. Derived from '
        '<a href="https://github.com/leanprover/lean-kernel-arena">leanprover/lean-kernel-arena</a> (Apache 2.0).</footer>'
        f"</div><script>{JS}</script></body></html>",
    ]

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text("".join(parts))
    (out / "results.json").write_text(json.dumps({"runs": metas, "results": results}))


if __name__ == "__main__":
    main()
