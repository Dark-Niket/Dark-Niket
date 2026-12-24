"""Generate the PhaseLock design system: design/tokens.css and every SVG asset.

Run `python3 scripts/build_design.py` to rebuild, or `--check` to verify that
 committed assets match the token source of truth.
"""
from __future__ import annotations

import html
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from design_tokens import ROOT, css_variables, load_tokens, resolve, svg_style, write_css

ASSETS = ROOT / "assets"
T = load_tokens()


def c(path: str) -> str:
    """Resolve a token path to its literal value."""
    return resolve(T, path)


MOTION_CSS = """
/* Initial states are always fully legible for static SVG renderers and reduced-motion users. */
.blink{animation:blink 1.4s steps(2,end) infinite}
.pulse{animation:pulse 3.2s ease-in-out infinite}
.sweep{stroke-dasharray:1400;animation:sweep 5s linear infinite}
.flow{stroke-dasharray:9 11;animation:flow 2.4s linear infinite}
.drift{animation:drift 90s linear infinite}
.drift-rev{animation:drift 60s linear infinite reverse}
.travel{animation:travel 6s linear infinite}
.flicker{animation:flicker 18s steps(1,end) infinite}
.scan-sweep{animation:scan-sweep 7s linear infinite}
@keyframes blink{50%{opacity:.22}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}
@keyframes sweep{0%{stroke-dashoffset:1400}65%,100%{stroke-dashoffset:0}}
@keyframes flow{to{stroke-dashoffset:-40}}
@keyframes drift{to{transform:rotate(360deg)}}
@keyframes travel{0%{transform:translateX(-60px);opacity:0}10%,88%{opacity:1}100%{transform:translateX(960px);opacity:0}}
@keyframes flicker{0%,100%{opacity:1}2%,3%,51%,52%,74%{opacity:.82}2.4%{opacity:.55}}
@keyframes scan-sweep{0%{transform:translateY(-120px)}100%{transform:translateY(480px)}}
@media (prefers-reduced-motion:reduce){.blink,.pulse,.sweep,.flow,.drift,.drift-rev,.travel,.flicker,.scan-sweep{animation:none;stroke-dashoffset:0;opacity:1}}
"""


def svg_open(w: int, h: int, title: str, desc: str, defs: str, body: str, extra_css: str = "") -> str:
    style = svg_style(T, MOTION_CSS + extra_css)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">\n'
        f'<title id="t">{title}</title><desc id="d">{desc}</desc>\n'
        f'{style}\n<defs>{defs}</defs>\n{body}\n</svg>\n'
    )


def common_defs(seed: str = "") -> str:
    """Shared gradients, filters and patterns. `seed` namespaces ids per asset."""
    p = seed
    return f"""
<pattern id="{p}dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="{c('component.hero.grid')}" opacity="{c('component.hero.grid.opacity')}"/></pattern>
<pattern id="{p}scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="{c('component.hero.scanline')}" opacity="{c('component.hero.scanline.opacity')}"/></pattern>
<pattern id="{p}mesh" width="7" height="12.124" patternUnits="userSpaceOnUse"><path d="M0,0 L3.5,2.02 L3.5,6.06 L0,8.08 M3.5,6.06 L7,8.08 M7,0 L3.5,2.02" fill="none" stroke="{c('component.meter.mesh')}" stroke-width=".45" opacity=".55"/></pattern>
<pattern id="{p}grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="{c('component.trace.grid')}"/></pattern>
<radialGradient id="{p}vig" cx="50%" cy="45%" r="75%"><stop offset="55%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity=".45"/></radialGradient>
<radialGradient id="{p}ember" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="{c('component.meter.filament')}" stop-opacity=".16"/><stop offset="100%" stop-color="{c('component.meter.filament')}" stop-opacity="0"/></radialGradient>
<linearGradient id="{p}glass" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="{c('component.meter.glass.opacity')}"/><stop offset=".22" stop-color="#fff" stop-opacity=".025"/><stop offset=".8" stop-color="#fff" stop-opacity=".02"/><stop offset="1" stop-color="#fff" stop-opacity=".07"/></linearGradient>
<filter id="{p}glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="5.5" result="b1"/><feGaussianBlur stdDeviation="1.6" result="b2"/><feMerge><feMergeNode in="b1"/><feMergeNode in="b1"/><feMergeNode in="b2"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="{p}soft" x="-40%" y="-60%" width="180%" height="220%"><feGaussianBlur stdDeviation="3.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="{p}line" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
"""


def gear_paths(outer: float, inner: float, teeth: int) -> str:
    """Generate a toothed schematic ring polygon plus spokes."""
    pts = []
    for i in range(teeth * 4):
        a = 2 * math.pi * i / (teeth * 4)
        r = outer if i % 4 in (0, 1) else inner
        pts.append(f"{r * math.cos(a):.1f},{r * math.sin(a):.1f}")
    d = "M" + " L".join(pts) + " Z"
    spoke = f'<circle r="{outer * .55:.1f}"/><circle r="{outer * .18:.1f}"/><line x1="{outer * .18:.1f}" y1="0" x2="{outer * .55:.1f}" y2="0"/>'
    for k in range(1, 5):
        a = 2 * math.pi * k / 5
        spoke += f'<line x1="{(outer * .18) * math.cos(a):.1f}" y1="{(outer * .18) * math.sin(a):.1f}" x2="{(outer * .55) * math.cos(a):.1f}" y2="{(outer * .55) * math.sin(a):.1f}"/>'
    return f'<path d="{d}"/>{spoke}'


def panel_base(p: str, w: int, h: int, bg: str = "component.panel.bg", border: str = "component.panel.border") -> str:
    return (
        f'<rect width="{w}" height="{h}" rx="{c("primitive.radius.lg")}" fill="{c(bg)}"/>\n'
        f'<rect width="{w}" height="{h}" rx="{c("primitive.radius.lg")}" fill="url(#{p}dots)"/>\n'
        f'<rect width="{w}" height="{h}" rx="{c("primitive.radius.lg")}" fill="url(#{p}scan)"/>\n'
        f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15.25" fill="none" stroke="{c("component.meter.bezel")}" stroke-width="1.5"/>'
    )


def header_bar(p: str, w: int, index: str, title: str, right: str) -> str:
    return (
        f'<rect x="24" y="20" width="4" height="26" rx="2" fill="{c("component.nav.rail")}"/>\n'
        f'<circle class="blink" cx="44" cy="33" r="3.5" fill="{c("component.nav.led")}"/>\n'
        f'<text x="60" y="38" font-size="12" font-weight="700" fill="{c("component.nav.index")}">{index}</text>\n'
        f'<text x="102" y="38" font-size="14" font-weight="700" letter-spacing="2.5" fill="{c("component.panel.title")}">{title}</text>\n'
        f'<text x="{w - 26}" y="38" text-anchor="end" font-size="11" font-weight="700" letter-spacing="1.2" fill="{c("component.panel.dim")}">{right}</text>\n'
        f'<line x1="24" y1="56" x2="{w - 24}" y2="56" stroke="{c("component.panel.border")}" opacity=".65"/>'
    )


def build_hero() -> str:
    p = "h"
    w, h = 1000, 440
    frames = ["1.000000", "0.618034", "1.414213"]
    tubes = nixie_bank(frames, 202, 62, p, step=85)

    # Animated gradient stops for the name
    name_css = """
.ng stop:nth-child(2){animation:shine 9s ease-in-out infinite}
@keyframes shine{0%,100%{stop-color:#EAF6F0}50%{stop-color:#FFE0B0}}
@media (prefers-reduced-motion:reduce){.ng stop:nth-child(2){animation:none;stop-color:#FFE0B0}}
"""
    extra = f"""
<linearGradient id="hname" class="ng"><stop offset="0" stop-color="{c('component.hero.name.grad.start')}"/><stop offset=".5" stop-color="{c('component.hero.name.grad.mid')}"/><stop offset="1" stop-color="{c('component.hero.name.grad.end')}"/></linearGradient>
<linearGradient id="hringfade" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="#fff"/><stop offset=".86" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="hrmask" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="440"><rect x="0" y="-20" width="1000" height="330" fill="url(#hringfade)"/></mask>
"""
    defs = common_defs(p) + extra

    gears = f"""
<g mask="url(#hrmask)" opacity=".11" fill="none" stroke="{c('component.nav.index')}" stroke-width="1.2">
  <g transform="translate(46 398)"><g class="drift">{gear_paths(78, 70, 24)}</g></g>
  <g transform="translate(148 420)"><g class="drift-rev">{gear_paths(40, 34, 16)}</g></g>
  <g transform="translate(968 34)"><g class="drift-rev" stroke="{c('semantic.accent.digital')}">{gear_paths(66, 59, 20)}</g></g>
</g>
"""
    body = f"""
{panel_base(p, w, h)}
<ellipse cx="500" cy="140" rx="430" ry="185" fill="url(#{p}ember)"/>
<rect x="24" y="20" width="4" height="24" rx="2" fill="{c('component.nav.rail')}"/>
<text x="40" y="36" font-size="11.5" font-weight="700" letter-spacing="2" fill="{c('component.panel.header')}">PHASELOCK · DIVERGENCE METER</text>
<circle class="blink" cx="500" cy="32" r="3.5" fill="{c('semantic.state.online')}"/>
<text x="960" y="36" text-anchor="end" font-size="11.5" font-weight="700" letter-spacing="1.6" fill="{c('component.panel.dim')}">NB-ECE / WORLDLINE 01</text>
{gears}
{tubes}
<text x="500" y="298" font-size="44" font-weight="800" fill="url(#hname)" text-anchor="middle" letter-spacing="10" filter="url(#{p}soft)">NIKET BASU</text>
<rect x="290" y="316" width="420" height="1" fill="{c('component.hero.rule')}" opacity=".38"/>
<g transform="translate(500 316.5) rotate(45)"><rect x="-3.5" y="-3.5" width="7" height="7" fill="{c('component.hero.rule')}"/></g>
<text x="500" y="346" font-size="13.5" font-weight="700" fill="{c('component.panel.body')}" text-anchor="middle" letter-spacing="2.5">ELECTRONICS  ·  CODE  ·  PHYSICS</text>
<text x="36" y="410" font-size="13" font-weight="700" fill="{c('component.hero.equation')}" opacity=".85">V = IR</text>
<text x="500" y="410" font-size="10.5" font-weight="700" fill="{c('component.panel.dim')}" text-anchor="middle" letter-spacing="3">TWO ATTRACTOR FIELDS  ·  ONE WORLDLINE</text>
<text x="964" y="410" font-size="13" font-weight="700" fill="{c('component.hero.equation.alt')}" text-anchor="end" opacity=".85">e&#8311;&#960; + 1 = 0</text>
<rect width="1000" height="440" rx="16" fill="url(#{p}vig)"/>
"""
    return svg_open(w, h, "Niket Basu: PhaseLock divergence meter",
                    "Animated nixie-tube divergence meter cycling 1.000000, 0.618034 and 1.414213 above the name Niket Basu: electronics, code and physics.",
                    defs, body, name_css)


def nixie_bank(frames: list[str], x: float, y: float, p: str, step: float = 85) -> str:
    """Render a row of animated nixie tubes, one per digit/dot of the readings.

    Each frame is shown for an equal share of an 18s stepped animation, with
    per-digit flicker offsets so the tubes feel physical rather than digital.
    """
    n = len(frames[0])
    out = [f'<g class="flicker">']
    for i in range(n):
        tx = x + i * step
        out.append(f'<clipPath id="{p}tube{i}"><path d="M{tx + 36:.1f},104 A36,36 0 0 1 {tx + 108:.1f},104 L{tx + 108:.1f},198 Q{tx + 108:.1f},204 {tx + 102:.1f},204 L{tx + 42:.1f},204 Q{tx + 36:.1f},204 {tx + 36:.1f},198 Z"/></clipPath>')
        # Backplate
        out.append(f'<path d="M{tx + 36:.1f},104 A36,36 0 0 1 {tx + 108:.1f},104 L{tx + 108:.1f},198 Q{tx + 108:.1f},204 {tx + 102:.1f},204 L{tx + 42:.1f},204 Q{tx + 36:.1f},204 {tx + 36:.1f},198 Z" fill="#0A0812" opacity=".55"/>')
        # Unlit ghost digit
        out.append(f'<text x="{tx + 72:.1f}" y="184" font-size="84" font-weight="700" text-anchor="middle" fill="{c("component.meter.tube.ghost")}" opacity=".35">8</text>')
        out.append(f'<rect x="{tx + 36:.1f}" y="68" width="72" height="136" fill="url(#{p}mesh)" clip-path="url(#{p}tube{i})" opacity=".22"/>')
        # Lit frame digits with stepped CSS animation
        pct = 100 / len(frames)
        keyframes = ",".join(f"{round(j * pct + (2 if j else 0))}%,{round((j + 1) * pct - 2)}%" for j in range(len(frames)))
        # Simpler robust keyframe: each frame's group visible only in its slice
        for j, frame in enumerate(frames):
            a = round(j * pct)
            b = round((j + 1) * pct)
            css = (f"@keyframes m{i}_{j}{{0%,{a}%,{b}%,100%{{opacity:0}}{a+1}%,{b-1}%{{opacity:1}}}}"
                   f".m{i}_{j}{{animation:m{i}_{j} 18s steps(1,end) infinite;animation-delay:{-i * 0.06:.2f}s}}")
            out.append(f'<style>{css}</style>')
            ch = frame[i]
            static_opacity = ' opacity="1"' if j == 0 else ' opacity="0"'
            out.append(f'<g class="m{i}_{j}"{static_opacity} filter="url(#{p}glow)"><text x="{tx + 72:.1f}" y="184" font-size="84" font-weight="700" text-anchor="middle" fill="{c("component.meter.filament")}">{ch}</text>'
                       f'<text x="{tx + 72:.1f}" y="184" font-size="84" font-weight="700" text-anchor="middle" fill="{c("component.meter.filament.core")}" opacity=".78">{ch}</text></g>')
        out.append(f'<path d="M{tx + 36:.1f},104 A36,36 0 0 1 {tx + 108:.1f},104 L{tx + 108:.1f},198 Q{tx + 108:.1f},204 {tx + 102:.1f},204 L{tx + 42:.1f},204 Q{tx + 36:.1f},204 {tx + 36:.1f},198 Z" fill="url(#{p}glass)" stroke="{c("component.meter.tube.stroke")}" stroke-opacity="{c("component.meter.tube.stroke.opacity")}" stroke-width="1"/>')
        out.append(f'<path d="M{tx + 48:.2f},100.4 L{tx + 48:.2f},188" stroke="#fff" stroke-opacity=".1" stroke-width="3.6" stroke-linecap="round"/>')
        out.append(f'<path d="M{tx + 68:.1f},70 Q{tx + 72:.1f},61 {tx + 76:.1f},70" fill="#0A0812" stroke="{c("component.meter.tube.stroke")}" stroke-opacity=".25" stroke-width="1"/>')
    out.append("</g>")
    return "\n".join(out)


def build_divider() -> str:
    p = "d"
    w, h = 900, 36
    defs = (f'<filter id="{p}l" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    path = "M0 18 H350 L362 6 L374 30 L386 18 H520 L530 12 L540 18 H900"
    body = f"""
<path d="{path}" fill="none" stroke="{c('component.divider.line')}" stroke-width="1.6" opacity=".75"/>
<circle class="blink" cx="362" cy="6" r="2" fill="{c('component.divider.pulse')}"/><circle class="blink" cx="374" cy="30" r="2" fill="{c('component.divider.pulse')}"/>
<circle r="3.5" fill="{c('component.divider.pulse')}" filter="url(#{p}l)"><animateMotion dur="6s" repeatCount="indefinite" path="{path}"/></circle>
"""
    return svg_open(w, h, "PhaseLock waveform divider", "Animated oscilloscope pulse travelling across a divider rule.", defs, body)


def build_status() -> str:
    p = "s"
    w, h = 900, 300
    defs = common_defs(p)
    body = f"""
{panel_base(p, w, h)}
{header_bar(p, w, "01", "OPERATOR DOSSIER", "CLASS: OBSERVER / BUILDER")}
<!-- radar reticle -->
<g transform="translate(150 178)">
  <circle r="88" fill="url(#{p}dots)" stroke="{c('component.panel.border')}" opacity=".7"/>
  <circle r="66" fill="none" stroke="{c('component.panel.border')}" stroke-dasharray="3 6" opacity=".8"/>
  <circle r="42" fill="none" stroke="{c('component.panel.bar.alt')}" opacity=".45"/>
  <line x1="-100" y1="0" x2="100" y2="0" stroke="{c('component.panel.border')}" opacity=".5"/>
  <line x1="0" y1="-100" x2="0" y2="100" stroke="{c('component.panel.border')}" opacity=".5"/>
  <g class="drift"><path d="M0 0 L66 0 A66 66 0 0 0 57 -33 Z" fill="{c('component.panel.bar')}" opacity=".16"/><line x1="0" y1="0" x2="66" y2="0" stroke="{c('component.panel.bar')}" stroke-width="2" filter="url(#{p}line)"/></g>
  <circle r="6" fill="{c('component.panel.bar')}" filter="url(#{p}soft)"/>
  <text x="0" y="118" text-anchor="middle" font-size="10.5" font-weight="700" letter-spacing="2" fill="{c('component.panel.dim')}">NB-ECE · REV 01</text>
</g>
<!-- dossier fields -->
<g font-size="12.5">
  <text x="290" y="92" font-size="10.5" font-weight="700" letter-spacing="2" fill="{c('component.panel.header')}">PART NUMBER</text>
  <text x="290" y="114" font-size="20" font-weight="700" fill="{c('component.panel.title')}">NIKET BASU <tspan fill="{c('component.panel.header')}">// NB-ECE</tspan></text>
</g>
<g font-size="12.5" fill="{c('component.panel.body')}">
  <text x="290" y="148"><tspan font-weight="700" fill="{c('component.panel.dim')}">PACKAGE  </tspan>B.Tech, Electronics &amp; Communication Engineering · SXUK</text>
  <text x="290" y="174"><tspan font-weight="700" fill="{c('component.panel.dim')}">INPUTS   </tspan>Electronics · Physics · Mathematics · Computer Science</text>
  <text x="290" y="200"><tspan font-weight="700" fill="{c('component.panel.dim')}">OUTPUTS  </tspan>Apps, web prototypes, C and Python programs</text>
  <text x="290" y="226"><tspan font-weight="700" fill="{c('component.panel.dim')}">COOLING  </tspan>Football and music</text>
  <text x="290" y="252"><tspan font-weight="700" fill="{c('component.panel.dim')}">CLOCK    </tspan>Curiosity, overclocked by deadlines</text>
</g>
<!-- animated telemetry bars -->
<g transform="translate(290 270)">
  <text x="0" y="0" font-size="10" font-weight="700" letter-spacing="2" fill="{c('component.panel.dim')}">SIGNAL INTEGRITY</text>
  <g transform="translate(180 -10)">
    <rect x="0" y="0" width="14" height="10" rx="2" fill="{c('component.panel.bar')}" opacity=".35"/>
    <rect x="20" y="0" width="14" height="10" rx="2" fill="{c('component.panel.bar')}" opacity=".55"/>
    <rect x="40" y="0" width="14" height="10" rx="2" class="blink" fill="{c('component.panel.bar')}"/>
    <rect x="60" y="0" width="14" height="10" rx="2" class="pulse" fill="{c('component.panel.bar')}"/>
    <rect x="80" y="0" width="14" height="10" rx="2" fill="{c('component.panel.bar')}" opacity=".25"/>
    <rect x="100" y="0" width="14" height="10" rx="2" fill="{c('component.panel.bar')}" opacity=".15"/>
  </g>
  <circle class="blink" cx="428" cy="-5" r="3.5" fill="{c('semantic.state.online')}"/>
  <text x="440" y="0" font-size="10" font-weight="700" letter-spacing="1.5" fill="{c('semantic.state.online')}">ONLINE</text>
</g>
"""
    return svg_open(w, h, "NB-ECE operator dossier", "Operator dossier for Niket Basu: B.Tech ECE at SXUK, inputs, outputs, cooling, clock and animated signal integrity bars.", defs, body)


def build_worldlines() -> str:
    p = "wl"
    w, h = 900, 300
    defs = common_defs(p)
    analog = "M60 228 C220 226 260 92 420 92 S620 150 742 150"
    digital = "M60 72 C220 74 260 208 420 208 S620 150 742 150"
    extra = f"""
<filter id="{p}glow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
"""
    body = f"""
{panel_base(p, w, h)}
{header_bar(p, w, "02", "WORLDLINE MAP", "TWO ATTRACTOR FIELDS")}
<rect x="24" y="66" width="852" height="206" rx="8" fill="url(#{p}grid)" stroke="{c('component.panel.border')}" opacity=".8"/>
<g font-size="10" fill="{c('component.panel.dim')}" letter-spacing="1.5">
  <text x="60" y="260">2022</text><text x="240" y="260">2023</text><text x="420" y="260">2024</text><text x="600" y="260">2025</text><text x="742" y="260">2026</text>
</g>
<path id="analogPath" d="{analog}" fill="none" stroke="{c('semantic.accent.analog')}" stroke-width="2.4" opacity=".85" filter="url(#{p}glow)"/>
<path id="digitalPath" d="{digital}" fill="none" stroke="{c('semantic.accent.digital')}" stroke-width="2.4" opacity=".85" filter="url(#{p}glow)"/>
<path class="flow" d="{analog}" fill="none" stroke="{c('semantic.accent.analog')}" stroke-width="1" opacity=".6"/>
<path class="flow" d="{digital}" fill="none" stroke="{c('semantic.accent.digital')}" stroke-width="1" opacity=".6"/>
<circle r="4.5" fill="{c('semantic.accent.analog')}" filter="url(#{p}glow)"><animateMotion dur="6s" repeatCount="indefinite"><mpath href="#analogPath" xlink:href="#analogPath"/></animateMotion></circle>
<circle r="4.5" fill="{c('semantic.accent.digital')}" filter="url(#{p}glow)"><animateMotion dur="6s" begin="-3s" repeatCount="indefinite"><mpath href="#digitalPath" xlink:href="#digitalPath"/></animateMotion></circle>
<g font-size="11" font-weight="700" letter-spacing="1.2">
  <text x="62" y="214" fill="{c('semantic.accent.analog')}">α · ANALOG</text>
  <text x="62" y="60" fill="{c('semantic.accent.digital')}">β · DIGITAL</text>
  <text x="420" y="78" text-anchor="middle" fill="{c('semantic.accent.analog')}">CIRCUITS · PHYSICS · SIGNAL CHAINS</text>
  <text x="420" y="230" text-anchor="middle" fill="{c('semantic.accent.digital')}">CODE · SYSTEMS · PRODUCTS</text>
</g>
<g transform="translate(742 150)"><path d="M0 -11 L11 0 L0 11 L-11 0 Z" fill="{c('component.panel.header')}" filter="url(#{p}glow)"/><circle class="pulse" r="18" fill="none" stroke="{c('component.panel.header')}" opacity=".6"/></g>
<text x="742" y="126" text-anchor="middle" font-size="11.5" font-weight="700" letter-spacing="1.5" fill="{c('component.panel.title')}">PHASE LOCK</text>
<text x="860" y="154" text-anchor="end" font-size="10" fill="{c('component.panel.dim')}">2026→</text>
"""
    return svg_open(w, h, "Two worldlines converging at phase lock", "Animated map of the analog (alpha, violet) and digital (beta, ice) attractor fields converging at phase lock in 2026.", defs, body)


def build_schematic() -> str:
    p = "sc"
    w, h = 900, 280
    defs = common_defs(p)
    nodes = [
        (90, 145, "CURIOSITY"), (225, 145, "DATASHEET"), (360, 145, "SKETCH"),
        (495, 145, "BUILD"), (630, 145, "MEASURE"), (790, 100, "SHIP"), (790, 200, "DEBUG"),
    ]
    links = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (4, 6), (6, 3), (5, 0)]
    out = [panel_base(p, w, h), header_bar(p, w, "04", "BUILD SCHEMATIC", "MEASURE FIRST · GUESS LATER")]
    # feedback arc from SHIP back to CURIOSITY
    out.append(f'<path class="flow" d="M790 76 C790 24 90 24 90 118" fill="none" stroke="{c("component.panel.bar.alt")}" stroke-width="1.4" opacity=".7"/>')
    out.append(f'<text x="440" y="35" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="2" fill="{c("component.panel.bar.alt")}">FEEDBACK</text>')
    for a, b in links:
        x1, y1, _ = nodes[a]
        x2, y2, _ = nodes[b]
        sx = x1 + 52 if x2 > x1 else x1
        ex = x2 - 52 if x2 > x1 else x2 + 52
        d = f"M{sx} {y1} L{ex} {y2}"
        col = c("component.panel.bar.alt") if (a, b) == (6, 3) else c("component.panel.bar")
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" opacity=".75"/>')
        out.append(f'<path class="flow" d="{d}" fill="none" stroke="{col}" stroke-width="1.4"/>')
    for i, (x, y, label) in enumerate(nodes):
        ring = c("component.panel.header") if label in ("MEASURE", "SHIP") else c("component.panel.bar")
        out.append(f'<g><rect x="{x - 52}" y="{y - 22}" width="104" height="44" rx="8" fill="{c("component.panel.well")}" stroke="{ring}" stroke-width="1.4"/>'
                   f'<rect class="pulse" x="{x - 52}" y="{y - 22}" width="104" height="44" rx="8" fill="none" stroke="{ring}" opacity=".35" style="animation-delay:{-i * .35:.2f}s"/>'
                   f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-size="11" font-weight="700" letter-spacing="1" fill="{c("component.panel.title")}">{label}</text></g>')
    out.append(f'<text x="630" y="188" text-anchor="middle" font-size="10" font-weight="700" fill="{c("component.panel.header")}">matches spec?</text>')
    out.append(f'<text x="860" y="246" text-anchor="end" font-size="10" fill="{c("component.panel.dim")}">LOOP CLOSED · NB-ECE</text>')
    return svg_open(w, h, "Animated build schematic", "Animated build loop: curiosity, datasheet, sketch, build, measure, ship and debug with feedback.", defs, "\n".join(out))


def build_inventory() -> str:
    p = "inv"
    w, h = 900, 320
    defs = common_defs(p)
    cols = [
        ("ANALOG", "semantic.accent.analog", ["Oscilloscopes", "Multimeters", "LDOs & rails", "Soldering", "Signal chains"]),
        ("DIGITAL", "semantic.accent.digital", ["C", "Python", "TypeScript", "Dart / Flutter", "HTML & SQL"]),
        ("RUNTIME", "semantic.accent.signal", ["Linux", "Git & GitHub", "GitHub Actions", "Supabase", "Flutter / Web"]),
        ("FIELD", "semantic.accent.nixie", ["Physics", "Mathematics", "Datasheets", "Lab notes", "Documentation"]),
    ]
    out = [panel_base(p, w, h), header_bar(p, w, "07", "ITEM BOX", "EQUIPMENT MANIFEST")]
    out.append(f'<path class="flow" d="M24 285 H876" stroke="{c("component.panel.border")}" stroke-width="1"/>')
    for i, (title, color_token, items) in enumerate(cols):
        col = c(color_token)
        x = 24 + i * 216
        out.append(f'<rect x="{x}" y="76" width="204" height="190" rx="8" fill="{c("component.panel.well")}" stroke="{c("component.panel.border")}"/>')
        out.append(f'<rect x="{x}" y="76" width="204" height="3" rx="1.5" fill="{col}"/>')
        out.append(f'<circle class="blink" cx="{x + 18}" cy="102" r="3" fill="{col}" style="animation-delay:{-i * .3:.2f}s"/>')
        out.append(f'<text x="{x + 30}" y="106" font-size="12" font-weight="700" letter-spacing="2" fill="{col}">{title}</text>')
        for j, item in enumerate(items):
            y = 134 + j * 25
            safe_item = html.escape(item)
            out.append(f'<text x="{x + 16}" y="{y}" font-size="12" fill="{c("component.panel.body")}"><tspan fill="{col}" opacity=".7">▸ </tspan>{safe_item}</text>')
    out.append(f'<text x="876" y="303" text-anchor="end" font-size="10" letter-spacing="1.5" fill="{c("component.panel.dim")}">FOUR SLOTS · ONE WORKBENCH</text>')
    return svg_open(w, h, "PhaseLock item box", "Four equipment categories: analog, digital, runtime and field skills.", defs, "\n".join(out))


def build_pinout() -> str:
    p = "pin"
    w, h = 900, 240
    defs = common_defs(p)
    left = [("VCC", "curiosity"), ("CLK", "deadlines"), ("DATA", "code"), ("ADC", "music")]
    right = [("GND", "sleep"), ("GPIO", "football"), ("TX", "ideas"), ("RX", "feedback")]
    out = [f'<rect width="{w}" height="{h}" rx="12" fill="{c("component.panel.bg")}"/>',
           f'<rect width="{w}" height="{h}" rx="12" fill="url(#{p}dots)"/>',
           f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="11.25" fill="none" stroke="{c("component.meter.bezel")}" stroke-width="1.5"/>',
           f'<text x="24" y="30" font-size="11" font-weight="700" letter-spacing="2" fill="{c("component.panel.header")}">DIP-8 PINOUT // NB-ECE</text>',
           f'<rect x="310" y="34" width="280" height="168" rx="10" fill="{c("component.panel.well")}" stroke="{c("component.panel.border")}" stroke-width="1.5"/>',
           f'<path d="M430 34 A20 20 0 0 0 470 34" fill="{c("component.panel.bg")}" stroke="{c("component.panel.border")}" stroke-width="1.5"/>',
           f'<circle class="pulse" cx="450" cy="130" r="56" fill="none" stroke="{c("component.panel.bar")}" opacity=".2"/>',
           f'<text x="450" y="122" text-anchor="middle" font-size="26" font-weight="800" letter-spacing="5" fill="{c("component.panel.title")}">NB-ECE</text>',
           f'<text x="450" y="146" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="2" fill="{c("component.panel.dim")}">PHASELOCK REV.1</text>']
    for i, (pin, label) in enumerate(left):
        y = 54 + i * 40
        out.append(f'<rect x="274" y="{y}" width="36" height="10" rx="2" fill="{c("component.panel.bar")}" opacity=".65"/>')
        out.append(f'<circle class="blink" cx="292" cy="{y + 5}" r="2.5" fill="{c("component.panel.bar")}" style="animation-delay:{-i * .35:.2f}s"/>')
        out.append(f'<text x="262" y="{y + 9}" text-anchor="end" font-size="12" font-weight="700" fill="{c("component.panel.bar")}">{pin}</text>')
        out.append(f'<text x="22" y="{y + 9}" font-size="12" fill="{c("component.panel.body")}">{label}</text>')
    for i, (pin, label) in enumerate(right):
        y = 54 + i * 40
        out.append(f'<rect x="590" y="{y}" width="36" height="10" rx="2" fill="{c("component.panel.bar.alt")}" opacity=".65"/>')
        out.append(f'<circle class="blink" cx="608" cy="{y + 5}" r="2.5" fill="{c("component.panel.bar.alt")}" style="animation-delay:{-i * .35 - .17:.2f}s"/>')
        out.append(f'<text x="638" y="{y + 9}" font-size="12" font-weight="700" fill="{c("component.panel.bar.alt")}">{pin}</text>')
        out.append(f'<text x="878" y="{y + 9}" text-anchor="end" font-size="12" fill="{c("component.panel.body")}">{label}</text>')
    return svg_open(w, h, "DIP-8 pinout of NB-ECE", "Animated DIP-8 pinout: VCC curiosity, CLK deadlines, DATA code, ADC music, GND sleep, GPIO football, TX ideas, RX feedback.", defs, "\n".join(out))


def build_nav(index: str, label: str, delay: float) -> str:
    p = f"n{index}"
    w, h = 200, 46
    defs = f'<linearGradient id="{p}sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c("component.nav.sweep")}" stop-opacity="0"/><stop offset=".5" stop-color="{c("component.nav.sweep")}" stop-opacity=".6"/><stop offset="1" stop-color="{c("component.nav.sweep")}" stop-opacity="0"/></linearGradient>'
    extra = f"""
.ns{{animation:ns 6s linear infinite;animation-delay:{-delay:.2f}s}}
@keyframes ns{{0%{{transform:translateX(-200px)}}22%,100%{{transform:translateX(200px)}}}}
@media (prefers-reduced-motion:reduce){{.ns{{animation:none;opacity:0}}}}
"""
    body = f"""
<clipPath id="{p}c"><rect x="1" y="1" width="198" height="44" rx="6"/></clipPath>
<rect x="1" y="1" width="198" height="44" rx="6" fill="{c('component.nav.bg')}" stroke="{c('component.nav.border')}"/>
<rect x="1" y="1" width="4" height="44" rx="2" fill="{c('component.nav.rail')}"/>
<g clip-path="url(#{p}c)"><rect class="ns" x="0" y="0" width="60" height="2" fill="url(#{p}sw)"/></g>
<circle class="blink" cx="22" cy="23" r="3.5" fill="{c('component.nav.led')}" style="animation-delay:{-delay:.2f}s"/>
<text x="36" y="28" font-size="12" font-weight="700" fill="{c('component.nav.index')}">{index}</text>
<text x="62" y="28" font-size="12.5" font-weight="700" letter-spacing="1" fill="{c('component.nav.label')}">{label}</text>
"""
    return svg_open(w, h, f"Section {index}: {label}", f"Animated navigation chip for section {index}, {label}.", defs, body, extra)


def build_button(kind: str, label: str, caption: str, wave_d: str, delay: float, amber: bool = False) -> str:
    p = f"b{kind}"
    w, h = 220, 64
    col = c("component.button.trace.lock") if amber else c("component.button.trace")
    defs = common_defs(p)
    extra = f"""
.bt{{opacity:.8;animation:bt 3.2s ease-in-out infinite;animation-delay:{-delay:.2f}s}}
@keyframes bt{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.bt{{animation:none;opacity:.8}}}}
"""
    body = f"""
<rect x="1" y="1" width="218" height="62" rx="7" fill="{c('component.button.bg')}" stroke="{c('component.button.border')}"/>
<rect class="bt" x="1" y="1" width="218" height="62" rx="7" fill="none" stroke="{col}" stroke-width="1.2"/>
<rect x="8" y="8" width="72" height="46" rx="4" fill="{c('component.button.bg.well')}" stroke="{c('component.button.border')}"/>
<path d="M8 31 H80" stroke="{c('component.trace.grid')}" stroke-width="1"/>
<path d="{wave_d}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" filter="url(#{p}line)"/>
<text x="94" y="28" font-size="12.5" font-weight="700" letter-spacing="1" fill="{c('component.button.label')}">{label}</text>
<text x="94" y="46" font-size="10.5" fill="{c('component.button.caption')}">{caption}</text>
<circle class="blink" cx="204" cy="14" r="2.5" fill="{col}" style="animation-delay:{-delay:.2f}s"/>
"""
    return svg_open(w, h, f"Inject {kind} probe: {caption}", f"Animated button to inject a {kind} probe into the shared signal bench, testing {caption}.", defs, body, extra)


def build_footer() -> str:
    p = "f"
    w, h = 900, 120
    defs = common_defs(p)
    extra = f"""
.cursor{{animation:cur 1s steps(2,end) infinite}}
.bar{{animation:bar 4s linear infinite}}
@keyframes cur{{50%{{opacity:0}}}}
@keyframes bar{{0%{{transform:translateX(-320px)}}100%{{transform:translateX(900px)}}}}
@media (prefers-reduced-motion:reduce){{.cursor,.bar{{animation:none;opacity:1}}}}
"""
    body = f"""
<rect width="{w}" height="{h}" rx="12" fill="{c('component.footer.bg')}"/>
<rect width="{w}" height="{h}" rx="12" fill="url(#{p}dots)"/>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="11.25" fill="none" stroke="{c('component.footer.border')}" stroke-width="1.5"/>
<rect x="0" y="0" width="{w}" height="2" rx="1" fill="{c('component.footer.border')}" opacity=".5"/>
<rect class="bar" x="0" y="0" width="320" height="2" fill="{c('component.footer.cursor')}" filter="url(#{p}line)"/>
<circle class="blink" cx="30" cy="48" r="4" fill="{c('component.footer.cursor')}"/>
<text x="50" y="53" font-size="18" font-weight="700" fill="{c('component.footer.code')}">while (alive) &#123; measure(); build(); debug(); &#125;<tspan class="cursor">_</tspan></text>
<text x="50" y="82" font-size="12" fill="{c('component.footer.caption')}" letter-spacing="1">@Dark-Niket  ·  NB-ECE  ·  SXUK  ·  ONE WORLDLINE</text>
<text x="870" y="102" text-anchor="end" font-size="10.5" font-weight="700" letter-spacing="2" fill="{c('component.panel.dim')}">PHASELOCK // END OF TRANSMISSION</text>
"""
    return svg_open(w, h, "PhaseLock footer", "Animated terminal footer: while (alive) { measure(); build(); debug(); } — @Dark-Niket, NB-ECE.", defs, body, extra)


CHECK_ONLY = "--check" in sys.argv


CHANGED: list[str] = []


def write(name: str, content: str, generated: dict[str, str]) -> None:
    path = ASSETS / name
    rel = str(path.relative_to(ROOT))
    generated[rel] = content
    if not CHECK_ONLY and (not path.exists() or path.read_text(encoding="utf-8") != content):
        path.write_text(content, encoding="utf-8")
        CHANGED.append(rel)


def main() -> None:
    generated: dict[str, str] = {}
    generated["design/tokens.css"] = css_variables(T)
    if not CHECK_ONLY:
        write_css(T)

    write("hero.svg", build_hero(), generated)
    write("divider.svg", build_divider(), generated)
    write("status.svg", build_status(), generated)
    write("worldlines.svg", build_worldlines(), generated)
    write("schematic.svg", build_schematic(), generated)
    write("inventory.svg", build_inventory(), generated)
    write("pinout.svg", build_pinout(), generated)
    write("footer.svg", build_footer(), generated)

    navs = [
        ("01", "DOSSIER", 0.0), ("02", "SIGNAL BENCH", 0.8), ("03", "CHANNELS", 1.6),
        ("04", "SCHEMATIC", 2.4), ("05", "DEBUG LAB", 3.2), ("06", "TELEMETRY", 4.0),
    ]
    for index, label, delay in navs:
        write(f"nav_{index}.svg", build_nav(index, label, delay), generated)

    buttons = [
        ("sine", "SINE", "linearity", "M10 31 C18 31 18 12 26 12 S34 50 42 50 S50 12 58 12 S66 50 74 31", 0.0, False),
        ("square", "SQUARE", "bandwidth", "M10 44 H22 V16 H38 V44 H54 V16 H70", 0.6, False),
        ("pulse", "PULSE", "timing", "M10 44 H24 V18 H30 V44 H50 V18 H56 V44 H70", 1.2, False),
        ("glitch", "GLITCH", "noise", "M10 31 H20 L24 14 L27 48 L31 22 L35 34 H48 L52 48 L56 12 L60 32 H70", 1.8, False),
        ("lock", "PHASE LOCK", "restore 1.000000", "M10 50 C22 50 22 12 40 12 S58 50 70 50", 2.4, True),
    ]
    for kind, label, caption, wave, delay, amber in buttons:
        write(f"btn_{kind}.svg", build_button(kind, label, caption, wave, delay, amber), generated)

    # Validate every generated SVG is well-formed XML
    for rel, content in generated.items():
        if rel.endswith(".svg"):
            ET.fromstring(content)

    stale = []
    for rel, content in generated.items():
        path = ROOT / rel
        if not path.exists():
            stale.append(rel + " (missing)")
        elif path.read_text(encoding="utf-8") != content:
            stale.append(rel + " (modified)")

    if CHECK_ONLY:
        if stale:
            print("Out of date: " + ", ".join(stale))
        else:
            print(f"Design system check passed: {len(generated)} generated files up to date.")
    else:
        print(f"Generated {len(generated)} design-system files; {len(CHANGED)} written.")
    return stale


if __name__ == "__main__":
    stale_files = main()
    if CHECK_ONLY and stale_files:
        raise SystemExit(1)
