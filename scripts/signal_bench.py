"""Handle a Signal Bench probe issue and redraw the shared oscilloscope trace.

Invoked by .github/workflows/signal-bench.yml with issue details in env vars.
Only the files README.md and assets/bench-trace.svg are modified.
"""
import html
import math
import os
import random
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
TRACE = ROOT / "assets" / "bench-trace.svg"
START, END = "<!-- BENCH:START -->", "<!-- BENCH:END -->"
OWNER = os.getenv("BENCH_OWNER", "Dark-Niket")
REPO = os.getenv("GITHUB_REPOSITORY", f"{OWNER}/{OWNER}")

PROBES = {
    "sine": "linearity",
    "square": "bandwidth",
    "pulse": "timing",
    "glitch": "noise",
}


def waveform(kind: str, count: int) -> str:
    """Return a deterministic SVG path for the requested test signal."""
    if count == 0 or kind not in PROBES:
        return "M0 110 H900"

    cycles = 3 + (count % 4)
    amp = 44 + (count % 3) * 6
    phase = (count % 7) * 0.35
    pts = []

    if kind == "sine":
        for x in range(0, 901, 6):
            y = 110 - amp * math.sin(2 * math.pi * cycles * x / 900 + phase)
            pts.append(f"{'M' if not pts else 'L'}{x} {y:.1f}")
    elif kind == "square":
        half = 900 / (cycles * 2)
        pts.append("M0 154")
        for i in range(cycles * 2):
            x0 = i * half
            y = 66 if i % 2 == 0 else 154
            pts.append(f"H{x0:.1f} V{y}")
        pts.append("H900")
    elif kind == "pulse":
        period = 900 / cycles
        width = period * 0.16
        pts.append("M0 154")
        for i in range(cycles):
            x0 = i * period + period * 0.25
            pts.append(f"H{x0:.1f} V58 H{x0 + width:.1f} V154")
        pts.append("H900")
    else:  # glitch: seeded noise with occasional spikes
        rng = random.Random(count * 7919 + 13)
        level = 110
        for x in range(0, 901, 9):
            level = max(78, min(142, level + rng.randint(-24, 24)))
            if rng.random() < 0.08:
                level = 44 if rng.random() < 0.5 else 176
            pts.append(f"{'M' if not pts else 'L'}{x} {level}")
    return " ".join(pts)


def trace_svg(count: int, kind: str, stamp: str) -> str:
    path = waveform(kind, count)
    label = kind.upper() if count else "STANDBY"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 210" width="900" height="210" role="img" aria-label="Shared oscilloscope trace: {label}, {count} probes logged">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
.trace{{stroke-dasharray:2200;stroke-dashoffset:2200;animation:sweep 1.4s ease-out forwards}}
.led{{animation:blink 1.4s steps(2) infinite}}
@keyframes sweep{{to{{stroke-dashoffset:0}}}}
@keyframes blink{{50%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{.trace{{animation:none;stroke-dashoffset:0}}.led{{animation:none}}}}
</style>
<defs><pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#163527"/></pattern></defs>
<rect width="900" height="210" rx="12" fill="#07110d"/>
<rect x="10" y="10" width="880" height="190" rx="6" fill="url(#grid)" stroke="#2b5c45"/>
<path d="M10 110 H890" stroke="#2b5c45" stroke-dasharray="4 6" opacity=".7"/>
<path d="{path}" fill="none" stroke="#39ff88" stroke-width="7" opacity=".14" stroke-linejoin="round" stroke-linecap="round"/>
<path class="trace" pathLength="2200" d="{path}" fill="none" stroke="#39ff88" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>
<circle class="led" cx="30" cy="30" r="4" fill="#39ff88"/>
<text x="42" y="34" font-size="12" fill="#8fd9ae">CH1  TRIG'D  ·  {label}</text>
<text x="870" y="34" text-anchor="end" font-size="12" fill="#ffc857">PROBES: {count}</text>
<text x="30" y="186" font-size="11" fill="#5d8a72">DARK-NIKET / SIGNAL BENCH</text>
<text x="870" y="186" text-anchor="end" font-size="11" fill="#5d8a72">UTC {stamp}</text>
</svg>
'''


def parse_block(doc: str):
    m = re.search(re.escape(START) + r"(.*?)" + re.escape(END), doc, re.S)
    if not m:
        raise SystemExit("BENCH markers missing or duplicated in README.md")
    block = m.group(1)
    n = int(re.search(r"bench-trace\.svg\?n=(\d+)", block).group(1))
    rows = []
    for line in block.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[0].isdigit():
            rows.append(cells)
    return m, n, rows


def render_block(count: int, rows: list, kind: str, stamp: str) -> str:
    lines = [f'<p align="center"><img src="assets/bench-trace.svg?n={count}" width="100%" '
             f'alt="Shared oscilloscope trace: {kind.upper() if count else "STANDBY"}, {count} probes logged" /></p>',
             "",
             "| # | Probe | Observer | Issue | Time (UTC) |",
             "|:--:|:--|:--|:--:|:--|"]
    if rows:
        lines += ["| " + " | ".join(r) + " |" for r in rows[:8]]
    else:
        lines.append("| — | *scope is idle — inject the first signal* | | | |")
    return "\n".join(lines)


def main():
    title = os.getenv("BENCH_TITLE", "").strip()
    actor = os.getenv("BENCH_ACTOR", "").strip()
    issue = os.getenv("BENCH_ISSUE", "").strip()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

    if title == "calibrate":
        if actor.lower() != OWNER.lower():
            reply = f"@{actor} calibration is restricted to the bench owner (`{OWNER}`). No changes were made."
            kind, count, rows = None, None, None
        else:
            kind, count, rows = "standby", 0, []
            reply = "Calibration complete: trace reset to baseline and probe log cleared."
    elif title.startswith("probe|"):
        kind = title.split("|", 1)[1].strip().lower()
        if kind not in PROBES:
            reply = (f"@{actor} unknown probe `{kind}`. Available probes: "
                     + ", ".join(f"`{p}`" for p in PROBES) + ".")
            count, rows = None, None
        else:
            doc = README.read_text(encoding="utf-8")
            m, count, rows = parse_block(doc)
            count += 1
            safe_actor = html.escape(actor).replace("|", "\\|")
            rows.insert(0, [str(count), f"`{kind}` (`{PROBES[kind]}`)", f"@{safe_actor}",
                            f"[#{issue}](https://github.com/{REPO}/issues/{issue})", stamp])
            rows = rows[:8]
            reply = (f"@{actor} `{kind}` probe injected as **#{count}** — testing {PROBES[kind]}. "
                     "The shared trace and probe log are updated; closing this issue.")
    else:
        raise SystemExit("Nothing to do: unrecognised issue title")

    if count is not None:
        doc = README.read_text(encoding="utf-8")
        m, _, _ = parse_block(doc)
        block = render_block(count, rows, kind, stamp)
        doc = doc[:m.start(1)] + "\n" + block + "\n" + doc[m.end(1):]
        README.write_text(doc, encoding="utf-8")
        TRACE.write_text(trace_svg(count, kind, stamp), encoding="utf-8")

    out = os.getenv("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("reply<<BENCH_EOF\n" + reply + "\nBENCH_EOF\n")
    print(reply)


if __name__ == "__main__":
    main()
