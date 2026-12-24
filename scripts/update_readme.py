"""Refresh the live animated SVG telemetry panels from the GitHub API.

Updates:
  assets/channels.svg - animated 5-channel recent repository readout
  assets/spectrum.svg - animated language distribution spectrum analyser
  README.md           - only image-tag cache-busting markers (zero plain text)

Supports `--seed` to render from default snapshot data without calling the API.
"""
from __future__ import annotations

import collections
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design_tokens import ROOT, load_tokens, resolve, svg_style  # noqa: E402

USER = os.getenv("GITHUB_REPOSITORY", "Dark-Niket/Dark-Niket").split("/")[0] or "Dark-Niket"
README = ROOT / "README.md"
CHANNELS_SVG = ROOT / "assets" / "channels.svg"
SPECTRUM_SVG = ROOT / "assets" / "spectrum.svg"
REPO_LIMIT = 5
EXCLUDE = {USER}
T = load_tokens()


def c(path: str) -> str:
    return resolve(T, path)


LANG_COLORS = {
    "TypeScript": "semantic.accent.digital",
    "JavaScript": "semantic.accent.nixie",
    "Dart": "semantic.accent.digital",
    "C": "semantic.accent.analog",
    "C++": "semantic.accent.analog",
    "Python": "semantic.accent.signal",
    "Rust": "semantic.accent.nixie",
    "Go": "semantic.accent.digital",
    "HTML": "semantic.accent.nixie",
    "CSS": "semantic.accent.analog",
    "Shell": "semantic.accent.signal",
}


def api(url: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 404):
                raise SystemExit(f"GitHub API returned {exc.code}: {exc.reason}") from exc
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_repos():
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += batch
        if len(batch) < 100:
            return [r for r in repos if not r["fork"] and not r["private"] and r["name"] not in EXCLUDE]
        page += 1


def age(pushed_at: str, now: datetime) -> str:
    try:
        then = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    except ValueError:
        return ""
    days = max(0, (now - then).days)
    if days == 0:
        return "TODAY"
    if days == 1:
        return "1D AGO"
    if days < 14:
        return f"{days}D AGO"
    if days < 60:
        return f"{days // 7}W AGO"
    return f"{days // 30}MO AGO"


def clean(text: str | None, limit: int = 44) -> str:
    text = " ".join((text or "").split())
    if not text:
        return "signal active — no log"
    if len(text) > limit:
        text = text[: limit - 3].rsplit(" ", 1)[0] + "..."
    return html.escape(text)


BASE_CSS = """
.blink{animation:blink 1.4s steps(2,end) infinite}
.bar-grow{transform-origin:left center;animation:grow 1.2s ease-out both}
.scan{animation:scan 5.5s linear infinite}
@keyframes blink{50%{opacity:.22}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes scan{0%{transform:translateX(-220px);opacity:0}12%,85%{opacity:.85}100%{transform:translateX(920px);opacity:0}}
@media (prefers-reduced-motion:reduce){.blink,.bar-grow,.scan{animation:none;opacity:1;transform:none}}
"""


def render_channels_svg(repos: list[dict], now: datetime) -> str:
    w, h = 900, 326
    latest = sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:REPO_LIMIT]
    stamp = now.strftime("%Y-%m-%d %H:%M UTC")
    defs = (
        f'<pattern id="chdots" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r=".9" fill="{c("component.hero.grid")}" opacity="{c("component.hero.grid.opacity")}"/></pattern>'
        f'<filter id="chline" x="-20%" y="-80%" width="140%" height="260%">'
        f'<feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )
    rows = []
    for idx in range(REPO_LIMIT):
        y = 74 + idx * 46
        delay = -idx * 0.45
        if idx < len(latest):
            r = latest[idx]
            name = html.escape(str(r.get("name", ""))[:22])
            desc = clean(r.get("description"), 42)
            lang = html.escape(str(r.get("language") or "—"))
            lang_tok = LANG_COLORS.get(str(r.get("language") or ""), "semantic.text.secondary")
            lang_col = c(lang_tok)
            stars = int(r.get("stargazers_count", 0) or 0)
            pushed = str(r.get("pushed_at") or "")
            ago = age(pushed, now)
            fresh = ago in ("TODAY", "1D AGO", "2D AGO", "3D AGO", "4D AGO", "5D AGO", "6D AGO")
            badge = (
                f'<rect x="234" y="{y + 10}" width="38" height="16" rx="4" fill="{c("primitive.color.phosphor.900")}" stroke="{c("semantic.accent.signal")}" stroke-opacity=".8"/>'
                f'<text x="253" y="{y + 21.5}" text-anchor="middle" font-size="8.5" font-weight="700" fill="{c("semantic.accent.signal")}">NEW</text>'
                if fresh else ""
            )
            rows.append(
                f'<rect x="24" y="{y}" width="852" height="36" rx="7" fill="{c("component.panel.well")}" stroke="{c("component.panel.border")}" stroke-opacity=".55"/>'
                f'<circle class="blink" cx="42" cy="{y + 18}" r="3.2" fill="{c("semantic.state.online")}" style="animation-delay:{delay:.2f}s"/>'
                f'<text x="56" y="{y + 22}" font-size="11" font-weight="700" fill="{c("semantic.accent.nixie")}">CH{idx + 1}</text>'
                f'<text x="94" y="{y + 22}" font-size="12.5" font-weight="700" fill="{c("component.panel.title")}">{name}</text>'
                f'{badge}'
                f'<text x="286" y="{y + 22}" font-size="10.5" fill="{c("component.panel.dim")}">{desc}</text>'
                f'<circle cx="678" cy="{y + 18}" r="4" fill="{lang_col}"/>'
                f'<text x="688" y="{y + 22}" font-size="10.5" font-weight="700" fill="{lang_col}">{lang}</text>'
                f'<text x="774" y="{y + 22}" text-anchor="end" font-size="10.5" fill="{c("semantic.accent.nixie")}">★ {stars}</text>'
                f'<text x="860" y="{y + 22}" text-anchor="end" font-size="10" font-weight="700" fill="{c("component.panel.dim")}">{ago}</text>'
            )
        else:
            rows.append(
                f'<rect x="24" y="{y}" width="852" height="36" rx="7" fill="{c("component.panel.well")}" stroke="{c("component.panel.border")}" stroke-opacity=".28" stroke-dasharray="4 4"/>'
                f'<text x="56" y="{y + 22}" font-size="11" font-weight="700" fill="{c("semantic.text.muted")}">CH{idx + 1}</text>'
                f'<text x="94" y="{y + 22}" font-size="11" fill="{c("semantic.text.muted")}">CHANNEL IDLE</text>'
            )
    body = f"""<rect width="{w}" height="{h}" rx="16" fill="{c('component.panel.bg')}"/>
<rect width="{w}" height="{h}" rx="16" fill="url(#chdots)"/>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15.25" fill="none" stroke="{c('component.meter.bezel')}" stroke-width="1.5"/>
<rect class="scan" x="0" y="0" width="220" height="2" fill="{c('semantic.accent.signal')}" filter="url(#chline)"/>
<rect x="24" y="20" width="4" height="26" rx="2" fill="{c('component.nav.rail')}"/>
<circle class="blink" cx="44" cy="33" r="3.5" fill="{c('component.nav.led')}"/>
<text x="60" y="38" font-size="12" font-weight="700" fill="{c('component.nav.index')}">03</text>
<text x="102" y="38" font-size="14" font-weight="700" letter-spacing="2.5" fill="{c('component.panel.title')}">SIGNAL CHANNELS</text>
<text x="{w - 26}" y="38" text-anchor="end" font-size="10.5" font-weight="700" letter-spacing="1.2" fill="{c('component.panel.dim')}">{len(repos)} TRACKED  ·  {stamp}</text>
<line x1="24" y1="56" x2="{w - 24}" y2="56" stroke="{c('component.panel.border')}" opacity=".65"/>
{''.join(rows)}
<text x="26" y="{h - 10}" font-size="9" font-weight="700" letter-spacing="1.5" fill="{c('component.panel.dim')}">AUTO-SYNC // EVERY 30 MIN</text>
<text x="{w - 26}" y="{h - 10}" text-anchor="end" font-size="9" font-weight="700" letter-spacing="1.5" fill="{c('component.panel.dim')}">{html.escape(USER.upper())} / LIVE FEED</text>"""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
        f'<title id="t">Signal Channels</title>'
        f'<desc>Live readout of the 5 most recently pushed repositories for {html.escape(USER)}.</desc>'
        f'{svg_style(T, BASE_CSS)}<defs>{defs}</defs>{body}</svg>\n'
    )


def render_spectrum_svg(repos: list[dict], now: datetime) -> str:
    count = collections.Counter(r["language"] for r in repos if r.get("language"))
    items = count.most_common(6)
    total = sum(count.values()) or 1
    row_h = 34
    h = max(160, 90 + len(items) * row_h)
    w = 900
    defs = (
        f'<pattern id="spdots" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r=".9" fill="{c("component.hero.grid")}" opacity="{c("component.hero.grid.opacity")}"/></pattern>'
    )
    bars = []
    track_x, track_w = 180, 560
    for idx, (lang, n) in enumerate(items):
        y = 74 + idx * row_h
        pct = round(100 * n / total)
        bw = max(14, round(track_w * n / total))
        col = c(LANG_COLORS.get(lang, "semantic.accent.signal"))
        delay = idx * 0.14
        bars.append(
            f'<text x="28" y="{y + 15}" font-size="11.5" font-weight="700" fill="{c("component.panel.title")}">{html.escape(lang)}</text>'
            f'<rect x="{track_x}" y="{y + 3}" width="{track_w}" height="14" rx="4" fill="{c("component.panel.well")}" stroke="{c("component.panel.border")}" stroke-opacity=".5"/>'
            f'<rect class="bar-grow" x="{track_x}" y="{y + 3}" width="{bw}" height="14" rx="4" fill="{col}" opacity=".88" style="animation-delay:{delay:.2f}s"/>'
            f'<text x="{track_x + track_w + 18}" y="{y + 15}" font-size="11" font-weight="700" fill="{col}">{pct:>3}%</text>'
            f'<text x="{w - 28}" y="{y + 15}" text-anchor="end" font-size="10.5" fill="{c("component.panel.dim")}">{n} REPO{"S" if n > 1 else ""}</text>'
        )
    if not bars:
        bars.append(
            f'<text x="450" y="108" text-anchor="middle" font-size="11" letter-spacing="2" fill="{c("component.panel.dim")}">NO LANGUAGE DATA</text>'
        )
    body = f"""<rect width="{w}" height="{h}" rx="16" fill="{c('component.panel.bg')}"/>
<rect width="{w}" height="{h}" rx="16" fill="url(#spdots)"/>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15.25" fill="none" stroke="{c('component.meter.bezel')}" stroke-width="1.5"/>
<rect x="24" y="20" width="4" height="26" rx="2" fill="{c('semantic.accent.nixie')}"/>
<circle class="blink" cx="44" cy="33" r="3.5" fill="{c('semantic.accent.nixie')}"/>
<text x="60" y="38" font-size="12" font-weight="700" fill="{c('component.nav.index')}">FFT</text>
<text x="102" y="38" font-size="14" font-weight="700" letter-spacing="2.5" fill="{c('component.panel.title')}">SPECTRUM ANALYSER</text>
<text x="{w - 26}" y="38" text-anchor="end" font-size="10.5" font-weight="700" letter-spacing="1.2" fill="{c('component.panel.dim')}">{now.strftime('%Y-%m-%d')}</text>
<line x1="24" y1="56" x2="{w - 24}" y2="56" stroke="{c('component.panel.border')}" opacity=".65"/>
{''.join(bars)}"""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
        f'<title id="t">Spectrum Analyser</title>'
        f'<desc>Language distribution across public repositories for {html.escape(USER)}.</desc>'
        f'{svg_style(T, BASE_CSS)}<defs>{defs}</defs>{body}</svg>\n'
    )


def replace(doc: str, tag: str, body: str) -> str:
    pattern = rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)"
    doc, n = re.subn(pattern, lambda m: f"{m[1]}\n{body}\n{m[2]}", doc, flags=re.S)
    if n != 1:
        raise SystemExit(f"Marker {tag} missing or duplicated in README.md")
    return doc


SEED_REPOS = [
    {"name": "hackmate", "description": "Cross-platform hackathon workspace.", "language": "Dart", "stargazers_count": 0, "pushed_at": "2026-12-23T00:00:00Z"},
    {"name": "carevalue", "description": "Unpaid-caregiver protection platform.", "language": "TypeScript", "stargazers_count": 0, "pushed_at": "2026-12-22T00:00:00Z"},
    {"name": "C_programs", "description": "Systems programming in C.", "language": "C", "stargazers_count": 0, "pushed_at": "2026-12-14T00:00:00Z"},
    {"name": "scopely", "description": "AI-assisted project scope platform.", "language": "TypeScript", "stargazers_count": 0, "pushed_at": "2026-12-08T00:00:00Z"},
    {"name": "Python_code", "description": "Python scripts and lab utilities.", "language": "Python", "stargazers_count": 1, "pushed_at": "2026-09-05T00:00:00Z"},
]


def main():
    seed = "--seed" in sys.argv
    repos = SEED_REPOS if seed else fetch_repos()
    now = datetime.now(timezone.utc)
    stamp_key = now.strftime("%Y%m%d%H%M")

    CHANNELS_SVG.write_text(render_channels_svg(repos, now), encoding="utf-8")
    SPECTRUM_SVG.write_text(render_spectrum_svg(repos, now), encoding="utf-8")

    doc = README.read_text(encoding="utf-8")
    updated = doc
    updated = replace(
        updated,
        "CAPTURE",
        f'<p align="center"><a href="https://github.com/{USER}?tab=repositories"><img src="assets/channels.svg?t={stamp_key}" width="100%" alt="Live signal channels" /></a></p>',
    )
    updated = replace(updated, "REPOS", "")
    updated = replace(
        updated,
        "LANGS",
        f'<p align="center"><img src="assets/spectrum.svg?t={stamp_key}" width="100%" alt="Language spectrum analyser" /></p>',
    )
    if updated != doc:
        README.write_text(updated, encoding="utf-8")
        print("README and live SVG telemetry refreshed.")
    else:
        print("Telemetry already current.")
    print(f"Rendered {len(repos)} repos into assets/channels.svg and assets/spectrum.svg")


if __name__ == "__main__":
    main()
