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
    "nanobruijn": "Rust", "nanoda": "Rust", "con-leche": "Lean", "pestka-wasm": "Aver → Wasm", "official-nightly": "C++",
    "eink0rn": "Haskell", "official": "C++", "ind-models": "Lean", "kiota": "Rust", "tenet": "C#",
    "anonymous-kernel-x": "Closed Source",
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
display = lambda name: "Anonymous Kernel X" if name == "anonymous-kernel-x" else title(name)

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
.glance div{gap:6px}.glance b{font-family:'Cormorant Garamond',Georgia,serif;font-weight:500;font-size:56px;line-height:1.1;font-variant-numeric:lining-nums;color:#c3b5ff}
.glance strong{font-weight:600;font-size:16px}.glance span{font-size:12px;color:#9b97b5}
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
body{padding:0 20px 10px}.page{gap:10px}
header{padding:10px 0}.brand b{font-size:20px}
nav{gap:6px;align-items:center}nav a{padding:0 10px}
nav button{min-height:36px;padding:0 14px;border:0;border-radius:999px;background:transparent;color:#b9b6cf;font:14px Inter,sans-serif;cursor:pointer}
nav button[aria-pressed=true]{background:#c3b5ff;color:#0b0a12}
[hidden]{display:none!important}section{gap:12px}h2{font-size:30px}
.glance{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.cards.glance div{flex-direction:row;align-items:center;gap:16px;padding:10px 18px}
.glance b{font-size:40px}.glance p{margin:0;display:flex;flex-direction:column;gap:2px;font-size:12px;color:#9b97b5}
.glance strong{font-size:15px;color:#e9e7f2}
.score th{padding:5px 8px}.score td{padding:0 8px;height:35px}
.score th.group{font-size:15px}.score th.icon{font-size:15px;min-width:100px}.score th small{display:inline;margin-left:6px}
.score th.icon small{display:block;margin-top:0}
.score td.rank{font-size:22px}.score td.name b{display:inline;font-size:14px}.score td.name span{margin-left:10px}
.score td.big{font-size:14px}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:12px;color:#9b97b5}.key b{font-weight:500;color:#e9e7f2}
.brand{flex-wrap:nowrap;white-space:nowrap}.brand b{font-size:clamp(22px,6vw,30px)}
.key{gap:2px 14px}.note{line-height:1.5;font-size:12px}
footer{padding-top:6px;font-size:12px;line-height:1.5}
table:not(.score) th{padding:7px 10px}table:not(.score) td{padding:0 10px;height:35px}
table:not(.score) td.name b{display:inline;font-size:14px}table:not(.score) td.name span{margin-left:10px}
table:not(.score) td.rank{font-size:22px}table:not(.score) td.big{font-size:14px}
table:not(.score) td.track{width:16%;min-width:90px}table:not(.score) td.cpu{white-space:nowrap}
#v-tests .tabs button{min-height:36px}summary{padding:10px 16px;min-height:44px}
.page{max-width:1320px}
.score th,.score td{padding-left:9px;padding-right:9px}.score th{padding-top:9px;padding-bottom:9px;white-space:nowrap}
.score td{height:42px}.score th.l,.score td.l,.score td.meter{text-align:left!important}.score td.name span{margin-left:8px}
.score td.meter{width:17%;min-width:150px}.score td.meter span{display:inline-block;width:calc(100% - 82px);vertical-align:middle}
.score td.meter i{display:block;height:8px;min-width:4px;border-radius:4px;background:#8f7ce8}.score td.meter i.mem{background:#4d4770}
.score td.meter b{display:inline-block;width:76px;text-align:right;vertical-align:middle;color:#f1eff8;font-weight:700}
.score td.meter.mem{width:12%;min-width:140px}.score td.meter.mem b{font-weight:400;width:64px}.score td.meter.mem span{width:calc(100% - 68px)}
.score tr.first td.meter i.time{background:#f2d58a}.score tr.first td.meter.time b{color:#f2d58a}
.score td.rate{font-weight:700;font-size:14px}.score td.rate.good{color:#7fe0b0}.score td.rate.warn{color:#f2b872}
.score span.bad{color:#ff8f8f}.score td.cpu{font-family:Inter,sans-serif;font-size:12px;white-space:nowrap}
.hero{gap:32px;padding:8px 0 12px}.hero>div{flex:1 1 600px;gap:20px}.hero figure{flex:1 1 340px}
.hero h1{white-space:nowrap;font-size:clamp(34px,5.6vw,76px)}.hero svg{max-width:440px}.eyebrow{font-size:12px;letter-spacing:.18em}
.hero>div{flex:1 1 500px}.hero figure{flex:1 1 640px;gap:4px}.hero svg{width:100%;max-width:720px;height:auto}
.hero figcaption{font-family:Inter,sans-serif;font-size:13px}
.hero figure.radar{flex:0 1 590px;position:relative;gap:6px;padding:14px 8px 10px;font-family:'Chakra Petch',sans-serif;
background:repeating-linear-gradient(0deg,rgba(143,107,255,.07) 0 1px,transparent 1px 4px),#05040b;
--c:#2ef2ff;background-origin:border-box}
.radar::before,.radar::after{content:"";position:absolute;width:34px;height:34px;border:2px solid var(--c);opacity:.8}
.radar::before{top:0;left:0;border-right:0;border-bottom:0}.radar::after{bottom:0;right:0;border-left:0;border-top:0}
.radar .hud{display:flex;justify-content:space-between;width:100%;padding:0 18px;font-size:13px;letter-spacing:.16em;color:#2ef2ff}
.radar .hud span+span{color:#b9a8ff}.hero .radar svg{max-width:564px;font-family:'Chakra Petch',sans-serif}
.radar figcaption{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#b9a8ff;text-align:center}
.radar .sweep,.radar .dash{transform-origin:520px 400px}.radar .sweep{animation:spin 5s linear infinite}
.radar .dash{animation:spin 60s linear infinite reverse}.radar .pulse{animation:pulse 2.2s ease-out infinite}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes pulse{0%{transform:scale(.6);opacity:1}100%{transform:scale(2.4);opacity:0}}
@media (prefers-reduced-motion:reduce){.radar .sweep,.radar .dash,.radar .pulse{animation:none}}
"""

JS = """
function group(attr,prefix,hash){
const buttons=[...document.querySelectorAll('['+attr+']')];
function show(id){if(!buttons.some(b=>b.getAttribute(attr)===id))id=buttons[0].getAttribute(attr);
for(const b of buttons){const on=b.getAttribute(attr)===id;b.setAttribute('aria-pressed',on);
document.getElementById(prefix+b.getAttribute(attr)).hidden=!on}}
for(const b of buttons)b.onclick=()=>{if(hash)history.replaceState(null,'','#'+b.getAttribute(attr));show(b.getAttribute(attr))};
show(hash?location.hash.slice(1):'')}
group('data-view','v-',true);group('data-tab','t-',false);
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
            f'<td class="l name"><b>{esc(display(r["checker"]))}</b><span>{esc(CHECKERS[r["checker"]])} · {esc(r["state"])}</span></td>'
            f'<td class="track">{bar}</td><td class="big">{cells[0]}</td>'
            + "".join(f"<td>{c}</td>" for c in cells[1:]) + f'<td class="l cpu">{cpu}</td></tr>')
    return "".join(out) + "</tbody></table></div>"


def orbit(rows):
    """One spoke per checker in rank order. Distance from the core shows the RANK (equal steps), so that
    every checker stays distinguishable; the measured time is written next to each name."""
    # The ten fastest only: more spokes would make the labels collide
    ranked = [r for r in rows if r["ok"] and r.get("instructions")][:10]
    caption = ("Ten Fastest · Distance Shows Rank, Not Time" if ranked
               else "Awaiting the First Mathlib Results")
    cx, cy, first, last, rim, labels_at = 520, 400, 58, 292, 292, 330
    n = max(len(ranked), 3)
    angle = lambda i: math.radians(-90 + 360 * i / n)
    at = lambda r, i: (cx + r * math.cos(angle(i)), cy + r * math.sin(angle(i)))
    radius = lambda i: first + (last - first) * i / (n - 1)
    colors = ["#ffe27a", "#2ef2ff", "#5cc8ff", "#8f8bff", "#a86bff", "#c256f0", "#e243e0", "#ff2fd0"]
    color = lambda i: colors[0] if i == 0 else colors[1 + round(6 * (i - 1) / max(n - 2, 1))]
    out = [
        '<svg viewBox="-76 6 1192 786" role="img" aria-label="Radar chart ranking checkers by mathlib virtual time; '
        'distance from the core shows rank"><defs>'
        '<radialGradient id="core" gradientUnits="userSpaceOnUse" cx="520" cy="400" r="330"><stop offset="0" stop-color="#7b2cff" '
        'stop-opacity="0.45"/><stop offset="0.55" stop-color="#1b1147" stop-opacity="0.35"/><stop offset="1" stop-color="#05040b" '
        'stop-opacity="0"/></radialGradient><linearGradient id="neon" gradientUnits="userSpaceOnUse" x1="640" y1="260" x2="300" y2="590">'
        '<stop offset="0" stop-color="#2ef2ff"/><stop offset="0.5" stop-color="#8f6bff"/><stop offset="1" stop-color="#ff2fd0"/></linearGradient>'
        '<linearGradient id="beam" gradientUnits="userSpaceOnUse" x1="520" y1="170" x2="690" y2="200"><stop offset="0" stop-color="#2ef2ff" '
        'stop-opacity="0"/><stop offset="1" stop-color="#2ef2ff" stop-opacity="0.38"/></linearGradient>'
        '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
        '<circle cx="520" cy="400" r="330" fill="url(#core)"/><g fill="none">',
    ]
    out += [f'<circle cx="{cx}" cy="{cy}" r="{radius(i):.1f}" stroke="#332a6b"/>' for i in range(n)]
    out.append(f'<circle class="dash" cx="{cx}" cy="{cy}" r="{rim + 12}" stroke="#2ef2ff" stroke-opacity="0.45" stroke-width="3" '
               'stroke-dasharray="2 10"/>')
    out.append('<path d="' + "".join("M520 400L{:.1f} {:.1f}".format(*at(rim + 12, i)) for i in range(n)) + '" stroke="#2a2354"/></g>')
    out.append('<g class="sweep"><path d="M520 400L520 96A304 304 0 0 1 715.4 167.1Z" fill="url(#beam)"/>'
               '<path d="M520 400L715.4 167.1" stroke="#2ef2ff" stroke-width="2" filter="url(#glow)"/></g>')
    points = ["{:.1f},{:.1f}".format(*at(radius(i), i)) for i in range(len(ranked))]
    if len(points) > 1:
        # The outline stays open: the last checker is not joined to the first
        out.append(f'<polygon points="520,400 {" ".join(points)}" fill="url(#neon)" fill-opacity="0.2"/>'
                   f'<polyline points="{" ".join(points)}" fill="none" stroke="url(#neon)" stroke-width="3" '
                   'stroke-linejoin="round" stroke-linecap="round" filter="url(#glow)"/>')
    for i, r in enumerate(ranked):
        x, y = at(radius(i), i)
        if i == 0:
            out.append(f'<circle class="pulse" cx="{x:.1f}" cy="{y:.1f}" r="14" fill="none" stroke="#ffe27a" stroke-width="2" '
                       f'style="transform-origin:{x:.1f}px {y:.1f}px"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{18 if i == 0 else 15}" fill="{"#ffe27a" if i == 0 else "#05040b"}" '
                   f'stroke="{color(i)}" stroke-width="2.5" filter="url(#glow)"/><text x="{x:.1f}" y="{y + 7:.1f}" text-anchor="middle" '
                   f'font-size="19" font-weight="700" fill="{"#05040b" if i == 0 else "#ffffff"}">{i + 1}</text>')
    out.append('<circle cx="520" cy="400" r="3" fill="#ffffff"/>')
    for i, r in enumerate(ranked):
        cos, sin = math.cos(angle(i)), math.sin(angle(i))
        x, y = at(labels_at, i)
        anchor = "start" if cos > 0.2 else "end" if cos < -0.2 else "middle"
        y += -24 if sin < -0.9 else 18 if sin > 0.9 else -4
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="29" font-weight="700" '
                   f'fill="{"#ffe27a" if i == 0 else "#f4f1ff"}">{esc(display(r["checker"]))}</text>'
                   f'<text x="{x:.1f}" y="{y + 29:.1f}" text-anchor="{anchor}" font-size="24" font-weight="500" '
                   f'fill="{color(i)}">{duration(r["instructions"] / RATE)}</text>')
    cpus = ", ".join(sorted({short_cpu(r["cpu"]) for r in ranked}))
    return ('<figure class="radar">'
            f'<div class="hud"><span>MATHLIB · VIRTUAL TIME</span><span>{esc(cpus.upper())}</span></div>'
            + "".join(out) + f'</svg><figcaption>{caption}</figcaption></figure>')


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
    # The CPU of the mathlib measurement; until there is one, of whatever has been measured
    used = {(r["group"], r["round"]) for r in (mathlib or data)}
    cpu = ", ".join(sorted({m["cpu_model"] for group, ms in metas.items() for m in ms if (group, m["round"]) in used}))
    # Share of the valid proofs accepted; meaningless before the correctness tests have run
    valid = count["ar"] + count["aw"] + count["ad"]
    rate = 100 * count["ar"] / valid if valid and "small" in done else None
    return {"checker": checker, "count": count, "instructions": instructions, "memory": memory, "total": len(data),
            "cpu": cpu, "rate": rate, "scored": "small" in done,
            "complete": complete, "failed": failed, "key": key}


def short_cpu(name):
    for word in ("Intel(R) ", "INTEL(R) ", "Xeon(R) ", "XEON(R) ", "AMD ", " 80-Core Processor", " 96-Core Processor", " 64-Core Processor"):
        name = name.replace(word, "Xeon " if word.upper() == "XEON(R) " else "")
    return name.strip()


def summary_table(metas, results):
    rows = sorted((score(c, metas, results) for c in CHECKERS), key=lambda r: r["key"])
    longest = max((r["instructions"] for r in rows), default=0)
    largest = max((r["memory"] for r in rows), default=0)
    out = ['<div class="wrap"><table class="score"><thead><tr><th class="l">#</th><th class="l">Checker</th>'
           '<th class="l">⏱️ Mathlib Time</th><th class="l">🧠 Memory</th><th>✋ Rejected</th><th>👍 Accepted</th>'
           '<th>🤷 Either</th><th>Accept Rate</th><th>Instructions</th><th class="l">CPU Model</th></tr></thead><tbody>']
    for index, r in enumerate(rows, 1):
        c, checker = r["count"], r["checker"]
        state = ("Build Failed" if r["failed"] else "Pending" if not r["total"]
                 else "" if r["complete"] else "Running")
        if checker == "anonymous-kernel-x":
            state = f"Closed Source{' · ' + state if state else ''}"
        first = r["complete"] and index == 1

        def counted(good, wrong, declined):
            if not r["scored"]:
                return "<td>–</td>"
            notes = (f' <span class="bad">·{c[wrong]}❌</span>' if wrong and c[wrong] else "")
            notes += f' <span class="muted">·{c[declined]}🚫</span>' if c[declined] else ""
            return f"<td>{c[good]}{notes}</td>"

        def barred(value, largest_value, text, kind):
            bar = f'<i class="{kind}" style="width:{100 * value / largest_value:.1f}%"></i>' if value else ""
            return f'<td class="meter {kind}"><span>{bar}</span><b>{text}</b></td>'

        time = duration(r["instructions"] / RATE) if r["instructions"] else "–"
        memory = f'{r["memory"]:.1f} GB' if r["memory"] else "–"
        rate = "–" if r["rate"] is None else "100%" if r["rate"] == 100 else f'{r["rate"]:.1f}%'
        rate_class = "" if r["rate"] is None else "good" if r["rate"] == 100 else "warn"
        instructions = f'{r["instructions"] / 1e9:,.0f} G' if r["instructions"] else "–"
        out.append(f'<tr{" class=first" if first else ""}><td class="rank">{index if r["complete"] else "–"}</td>'
                   f'<td class="l name"><b>{esc(display(checker))}</b><span>{state}</span></td>'
                   + barred(r["instructions"], longest, time, "time")
                   + barred(r["memory"], largest, memory, "mem")
                   + counted("rr", "rw", "rd") + counted("ar", "aw", "ad") + counted("er", None, "ed")
                   + f'<td class="rate {rate_class}">{rate}</td><td>{instructions}</td>'
                   + f'<td class="l cpu">{esc(short_cpu(r["cpu"])) or "–"}</td></tr>')
    return "".join(out) + "</tbody></table></div>"


MARK = ('<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true" fill="none" stroke="#c3b5ff" stroke-width="1.2">'
        '<circle cx="13" cy="13" r="11.5"/><circle cx="13" cy="13" r="5.5"/><path d="M13 1.5v23"/></svg>')
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 26 26' fill='none' stroke='%23c3b5ff' "
           "stroke-width='1.6'%3E%3Ccircle cx='13' cy='13' r='11.5'/%3E%3Ccircle cx='13' cy='13' r='5.5'/%3E%3Cpath d='M13 1.5v23'/%3E%3C/svg%3E")


LABELS = {test: label for test, _, label in TIMED} | {"std": "Std", "navier-stokes-euler": "Navier–Stokes & Euler"}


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
            rows.append(f'<tr><td class="l">{esc(LABELS.get(r["test"], r["test"]))}</td><td class="l">{esc(display(r["checker"]))}</td>'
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


def collect(source, run_id):
    """The ranked runs kept in history/, results measured elsewhere (external/), then the run just downloaded."""
    ranked = ROOT / "bench" / "ranked-runs.txt"
    kept = [ROOT / "history" / f"{i}.json" for i in (ranked.read_text().split() if ranked.exists() else []) if i != run_id]
    sets = [json.loads(f.read_text()) for f in kept + sorted((ROOT / "external").glob("*.json")) if f.exists()]
    current = {"runs": {}, "results": []}
    for meta_file in sorted(source.rglob("meta.json")):
        meta = json.loads(meta_file.read_text())
        current["runs"].setdefault(meta["group"], []).append(meta)
        for file in sorted(meta_file.parent.glob("*.json")):
            if file.name != "meta.json":
                current["results"].append(dict(json.loads(file.read_text()), group=meta["group"], round=meta["round"]))
    metas, results = {}, {}
    for data in sets + [current]:
        for group, ms in data["runs"].items():
            metas.setdefault(group, []).extend(ms)
        for r in data["results"]:
            results[(r["group"], r["round"], r["checker"], r["test"])] = r
    return metas, list(results.values())


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    metas, results = collect(source, os.environ.get("SOURCE_RUN_ID", ""))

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
        '<title>Lean Kernel Arena</title>'
        f'<link rel="icon" href="{FAVICON}">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400;1,500'
        '&family=Inter:wght@400;500;600&family=Chakra+Petch:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap">'
        f'<style>{CSS}</style></head><body><div class="page">',
        '<header><div class="brand">' + MARK + '<b class="serif">Lean Kernel Arena</b></div><nav>'
        + "".join(f'<button type="button" data-view="{view}" aria-pressed="false">{label}</button>'
                  for view, label in (("ranking", "Ranking"), ("tests", "Per Test"), ("history", "History"), ("method", "Method")))
        + f'{source_link}<a href="https://arena.lean-lang.org/">Official Arena</a></nav></header>',
        '<section id="v-ranking">'
        '<div class="hero"><div><div class="mono muted eyebrow">Same-Machine Rerun · Lean 4 Proof Checkers</div>'
        '<h1 class="serif">Lean Kernel <em>Arena</em></h1>'
        f'<p class="lead">{len(CHECKERS)} proof checkers verify the same theorems, one at a time on the same CPU model. '
        'Correctness is ranked first, then time.</p>'
        f'<div class="stats"><div><b class="serif">{len(CHECKERS)}</b><span>Checkers</span></div>'
        f'<div><b class="serif">{planned}</b><span>Round{"s" if planned > 1 else ""} per Large Test</span></div>'
        '<div><b class="serif">0</b><span>Concurrent Runs</span></div></div></div>',
        orbit(timed["mathlib"]), '</div>',
        summary_table(metas, results),
        '<p class="note">Shorter bar is better · ✋ invalid proofs rejected · 👍 valid proofs accepted · 🤷 either answer fine · 🚫 declined · ❌ wrong · '
        'Accept Rate: valid proofs accepted · Instructions: executed on mathlib; time = instructions ÷ 6 G/s</p>'
        f'<p class="note">Updated {now}{log} · <a href="results.json">Raw Data</a></p></section>',
        '<section id="v-tests" hidden><div class="bar-top"><h2 class="serif">Per Test</h2><div class="tabs">',
    ]
    parts += [f'<button type="button" data-tab="{test}" aria-pressed="false">{esc(label)}</button>'
              for test, _, label in TIMED]
    parts.append("</div></div>")
    parts += [f'<div id="t-{test}">{timed_table(timed[test])}</div>' for test, _, _ in TIMED]
    parts += [
        '<p class="note">Ranked by virtual time. Wall and CPU time are measured on the runner named in the last column.</p></section>',
        '<div id="v-history" hidden>', history(run_id, repo) or '<p class="note">No earlier runs yet.</p>', "</div>",
        '<section id="v-method" hidden><h2 class="serif">The Rite of Measurement</h2><div class="cards">'
        '<div><i class="serif">I.</i><h3>One CPU Model</h3><p>All results come from runners with the same processor. Checkers are never run at the same time on a runner.</p></div>'
        f'<div><i class="serif">II.</i><h3>{planned} Round{"s" if planned > 1 else ""}</h3><p>Checkers are built and measured one at a time. Repeated rounds rotate the order and report the median.</p></div>'
        '<div><i class="serif">III.</i><h3>Virtual Time</h3><p>As in the official arena: instructions at 6.0 G per second. Only runners with a hardware counter are used.</p></div>'
        '<div><i class="serif">IV.</i><h3>Official Scoring</h3><p>Wrongly accepted proofs, then wrongly rejected ones, then mathlib time, then declines. '
        'std and navier-stokes-euler are not run here.</p></div></div>'
        '</section>',
        '<footer>Unofficial rerun, not affiliated with the official Lean Kernel Arena: same scoring rules, different hardware, '
        'fewer tests. Derived from <a href="https://github.com/leanprover/lean-kernel-arena">leanprover/lean-kernel-arena</a> '
        '(Apache 2.0). Anonymous Kernel X is closed source and measured separately on the same CPU model; '
        'others cannot reproduce its result.</footer>',
        f"</div><script>{JS}</script></body></html>",
    ]

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text("".join(parts))
    (out / "results.json").write_text(json.dumps({"runs": metas, "results": results}))


if __name__ == "__main__":
    main()
