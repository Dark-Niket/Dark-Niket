# PHASELOCK — Design System v1.0

> *An instrument panel for one worldline.*

PhaseLock is the visual and motion system for the `Dark-Niket` GitHub profile. It fuses a **phosphor oscilloscope** with a **nixie-tube divergence meter**: two attractor fields (analog `α` and digital `β`) converge at phase lock `1.000000`. Every visual in the README is generated from one token file so colour, stroke, type and motion stay consistent across all assets and across automated refreshes.

## Source of truth

| File | Role |
| --- | --- |
| [`design/tokens.json`](design/tokens.json) | Three-layer token definitions (primitive → semantic → component), typography and motion specs |
| [`design/tokens.css`](design/tokens.css) | Generated CSS custom properties for anyone embedding the theme outside GitHub |
| [`scripts/design_tokens.py`](scripts/design_tokens.py) | Token loader and transitive resolver |
| [`scripts/build_design.py`](scripts/build_design.py) | Generates every static SVG asset from `tokens.json`; `--check` verifies committed assets |
| [`scripts/signal_bench.py`](scripts/signal_bench.py) | Generates the live `bench-trace.svg` and `divergence.svg` using the same tokens |

Regenerate and verify with:

```bash
python3 scripts/build_design.py
python3 scripts/build_design.py --check
```

Generated SVGs contain **resolved literal values**, not `var()` references: GitHub serves SVGs in sandboxed `<img>` elements where external stylesheets and custom properties are not guaranteed. CSS animations and SMIL `<animateMotion>` both work in that context.

## Token architecture

```
primitive (raw palette, spacing, radii, strokes, typefaces, durations)
    ↓ referenced by
semantic  (surface, border, text, accent, state — purpose, not colour)
    ↓ referenced by
component (hero, meter, nav, button, trace, divider, panel, footer)
```

Never hard-code a hex value in a component token or asset generator. Add a primitive if a new hue is needed, alias it semantically, then bind it at the component layer.

### Primitive colours

| Group | Tokens | Values |
| --- | --- | --- |
| Ink | `950 / 900 / 850 / 800` | `#05080F` `#080D17` `#0B1220` `#101A2C` |
| Phosphor | `300 / 400 / 500 / 700 / 900` | `#7CFFB2` `#39FF88` `#1CD66E` `#0F5C38` `#092B1C` |
| Nixie | `100 / 200 / 400 / 600 / 900` | `#FFF1D6` `#FFE0B0` `#FF9B42` `#D95B1E` `#3A1D0F` |
| Ice | `200 / 400 / 700` | `#D2F8FF` `#63D9F2` `#1B5A70` |
| Violet | `300 / 400 / 700` | `#C4B2FF` `#A68CFF` `#4B3A8C` |
| Slate | `100 / 300 / 500 / 700` | `#EAF6F0` `#CBD8E8` `#8BA0B8` `#4E647C` |

### Semantic roles

| Role | Meaning | Resolution |
| --- | --- | --- |
| `surface.canvas` | Page / SVG ground | `ink.950` |
| `surface.panel` | Card wells | `ink.900` |
| `surface.well` | Recessed screens | `ink.850` |
| `border.frame` | Instrument frames | `phosphor.700` |
| `border.active` | Live control outline | `phosphor.400` |
| `text.primary` / `secondary` / `muted` | Readout hierarchy | `slate.100` / `500` / `700` |
| `text.signal` / `amber` | Accent typography | `phosphor.300` / `nixie.200` |
| `accent.signal` | Oscilloscope beam, online state | `phosphor.400` |
| `accent.nixie` | Divergence meter, headers | `nixie.400` |
| `accent.analog` (`α`) | Circuits, physics, signal chains | `violet.400` |
| `accent.digital` (`β`) | Code, systems, products | `ice.400` |
| `state.online` / `warn` / `idle` | Status LEDs | `phosphor.400` / `nixie.400` / `slate.700` |

Contrast on `surface.canvas` (`#05080F`): `text.primary` ≈ 17.6:1, `text.secondary` ≈ 7.0:1, `accent.signal` ≈ 13.9:1, `accent.nixie` ≈ 9.9:1. Decorative dim text (`text.muted`) is never used for essential information.

### Typography

All SVG readout uses the mono scale: `'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` (no external font download required on GitHub). Markdown prose uses GitHub's native UI font.

| Scale | Size | Weight | Tracking | Use |
| --- | --- | --- | --- | --- |
| `display` | 44 | 800 | 10 | Hero name |
| `section` | 20 | 700 | 3 | Panel headings, dossier value |
| `label` | 12 | 700 | 1.5 | Nav chips, button titles, field labels |
| `body` | 13 | 400 | 0 | Dossier rows, item lists |
| `micro` | 10.5 | 700 | 2.5 | Footers, timestamps, corner equations |

## Motion language

Motion is **instrument motion**, not decoration: beams sweep, LEDs blink, signals travel, tubes flicker. Every CSS animation respects `@media (prefers-reduced-motion: reduce)` by settling to a static final state.

| Motion | Duration | Timing | Applies to |
| --- | --- | --- | --- |
| `blink` | 1.4s | `steps(2,end)` | Status LEDs, active pins |
| `sweep` | 1.4s / 5s | `ease-out` / `linear` | New trace draw, hero beam |
| `flow` | 2.4s | `linear` | Schematic links, worldline dashes |
| `pulse` | 3.2s | `ease-in-out` | Node halos, button outlines |
| `flicker` | 18s | `steps(1,end)` | Nixie digit banks |
| `drift` / `orbit` | 60–90s | `linear` | Background schematic gears, radar sweep |
| `travel` | 6s | `linear` | Divider pulse, worldline `<animateMotion>` dots |

Motion budget: at most two continuously animating elements per viewport section; large panels keep a single focal animation (hero: nixie + beam; status: radar; worldlines: two travelling dots; schematic: flowing links).

## Component specifications

### Hero (`assets/hero.svg`, 1000 × 440)

Seven animated nixie tubes cycling `1.000000 → 0.618034 → 1.414213`, toothed rotating schematic rings under a vertical fade mask, dot grid, scanlines, radial ember glow, sweeping composite waveform, animated-gradient `NIKET BASU` wordmark and corner equations (`V = IR`, `e^{iπ} + 1 = 0`).

| Slot | Token |
| --- | --- |
| Ground | `component.hero.bg` (`surface.canvas`) |
| Grid / scanline | `component.hero.grid` @ .045 / `component.hero.scanline` @ .018 |
| Waveform | `component.hero.wave` (`accent.signal`), 10px glow @ .07 + 2px sweep |
| Tube shell | `component.meter.tube.bg` `#0A0812`, stroke `nixie.200` @ .22 |
| Filament | `component.meter.filament` (`accent.nixie`) + `filament.core` (`nixie.100`) |
| Wordmark | `name.grad.start → mid → end` (`slate.100 → nixie.200 → slate.100`) |

### Navigation chips (`assets/nav_01.svg` … `nav_06.svg`, 200 × 46)

| State | Background | Border | Rail | LED | Sweep |
| --- | --- | --- | --- | --- | --- |
| Default | `surface.canvas` | `border.frame` | `accent.signal` | blinking `.blink` | staggered 6s highlight |

Variants share one geometry; only the numeric index (`accent.nixie`), label and animation delay change.

### Probe buttons (`assets/btn_*.svg`, 220 × 64)

| Slot | Token | Notes |
| --- | --- | --- |
| Body | `component.button.bg` / `bg.well` | 1px `border.frame`, radius 7 |
| Icon | 72 × 46 mini scope well with waveform | `component.button.trace` |
| Outline | `.bt` breathing pulse, staggered delay | `accent.signal`; `lock` uses `accent.nixie` |
| Text | `label` (`text.primary`) + `caption` (`text.secondary`) | 12.5px / 10.5px |

5 variants: `sine` (linearity, divergence ↑), `square` (bandwidth, divergence ↓), `pulse` (timing, ↑), `glitch` (noise, seeded ±), `lock` (phase restore, halves distance to `1.000000`).

### Divergence meter (`assets/divergence.svg`, 900 × 150) — live

Generated by `scripts/signal_bench.py` on every probe issue. Seven static nixie tubes with per-digit flicker, left `DIVERGENCE METER` beacon, right field badge (`PHASE LOCK` / `α · ANALOG` / `β · DIGITAL`) + probe count, bottom rule legend. The digit zero (other than the leading digit) dims to `text.muted` to mimic an unlit filament.

### Oscilloscope trace (`assets/bench-trace.svg`, 900 × 210) — live

Grid `component.trace.grid`, centre dashed axis, 7px beam glow @ .14 + 2.4px animated sweep (`stroke-dasharray: 2200`, `pathLength="2200"`), CH1 status LED, probe counter and UTC stamp. Deterministic waveform from probe count and kind.

### Panels and diagrams

| Asset | Dimensions | Contents |
| --- | --- | --- |
| `status.svg` | 900 × 300 | Radar reticle with sweeping wedge, dossier fields, animated integrity bars, `ONLINE` beacon |
| `worldlines.svg` | 900 × 300 | `α` violet and `β` ice Bézier tracks with `<animateMotion>` pulses converging at `PHASE LOCK` (2026) |
| `schematic.svg` | 900 × 280 | Build loop with flowing links, staggered pulsing nodes and feedback arc |
| `inventory.svg` | 900 × 320 | Four item-box slots (Analog, Digital, Runtime, Field) with staggered LEDs |
| `pinout.svg` | 900 × 240 | DIP-8 chip with staggered pin beacons |
| `divider.svg` | 900 × 36 | Waveform rule with a travelling amber pulse |
| `footer.svg` | 900 × 120 | Terminal line with blinking cursor and sweeping top bar |

### Reduced-motion and accessibility

- Every generated SVG declares `role="img"` plus `<title>` and `<desc>`; README `<img>` tags carry descriptive `alt` text.
- Every CSS animation includes a `prefers-reduced-motion` override.
- Colour conveys state redundantly through text (`α · ANALOG`, `β · DIGITAL`, `PHASE LOCK`, `ONLINE`), never by hue alone.
- Body text on dark surfaces stays above WCAG AA contrast.

## Interactive state model

Divergence is a pure function of the probe log — no hidden state file:

| Probe | Effect on divergence |
| --- | --- |
| `sine` | `+ uniform(0.01, 0.10)` seeded by issue number |
| `square` | `- uniform(0.01, 0.10)` seeded by issue number |
| `pulse` | `+ 0.025` |
| `glitch` | `± uniform(0.01, 0.10)` seeded by issue number |
| `lock` | `d += (1.000000 - d) / 2`, snaps to `1.000000` within `0.0005` |
| `calibrate` | Owner-only reset to `1.000000` and empty log |

Below `1.000000` is the `α` analog field; above is `β` digital. Log rows are capped at 8 in the README while the counter continues to increment.

## Audit notes

- Removed duplicate root `update_readme.py` and root `scope.svg`; the workflows and README use `scripts/update_readme.py` and `assets/hero.svg`.
- Superseded the previous green-only scope assets with token-generated PhaseLock assets; legacy unreferenced header PNGs are retained untouched as historical uploads.
- Added `.gitignore` for local editor/tool state (`.serena/`).
- Added `scripts/verify.py` to validate the README markers, all SVG XML, token freshness and Python syntax in one command.
