---
name: Residuals
description: A speaking coach that reads as a live broadcast console — warm stone ground, deep console-navy ink, one committed broadcast-amber accent.
colors:
  paper: "#F1EEE7"
  paper-2: "#E6E0D3"
  surface: "#FFFFFF"
  ink: "#16232A"
  ink-soft: "#49585F"
  ink-faint: "#5C6D74"
  hairline: "rgba(22,35,42,0.14)"
  hairline-strong: "rgba(22,35,42,0.24)"
  berry: "#D9840F"
  berry-deep: "#A8620A"
  berry-soft: "rgba(217,132,15,0.13)"
  blush: "#F4E3C6"
  blush-deep: "#E8C88E"
  gold: "#0F6B5C"
  panel-dark: "#12222A"
  panel-dark-2: "#1C333D"
  warn: "#A46A1F"
  warn-soft: "rgba(164,106,31,0.11)"
  good: "#2E7D5B"
  good-soft: "rgba(46,125,91,0.12)"
  bad: "#C1442A"
  bad-soft: "rgba(193,68,42,0.11)"
typography:
  display:
    fontFamily: "'Space Grotesk', 'Inter', sans-serif"
    fontSize: "clamp(2.2rem, 4.6vw, 3.6rem)"
    fontWeight: 400
    lineHeight: 1.08
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "'Space Grotesk', 'Inter', sans-serif"
    fontSize: "1.55rem"
    fontWeight: 500
  title:
    fontFamily: "'Space Grotesk', 'Inter', sans-serif"
    fontSize: "1.05rem"
    fontWeight: 500
  value:
    fontFamily: "'Space Mono', monospace"
    fontSize: "2rem"
    fontWeight: 700
    lineHeight: 1
  body:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 400
    lineHeight: 1.62
  label:
    fontFamily: "'Space Mono', monospace"
    fontSize: "0.72rem"
    fontWeight: 700
    letterSpacing: "0.1em"
rounded:
  sm: "7px"
  md: "10px"
  lg: "16px"
  xl: "20px"
  tag: "5px"
spacing:
  sm: "8px"
  md: "14px"
  lg: "18px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.berry}"
    textColor: "{colors.panel-dark}"
    rounded: "{rounded.md}"
    padding: "13px 22px"
  button-primary-hover:
    backgroundColor: "{colors.berry-deep}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "13px 22px"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "13px 22px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: "24px"
  mode-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: "24px"
  segmented:
    backgroundColor: "{colors.paper-2}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
    padding: "4px"
  chip:
    backgroundColor: "{colors.paper-2}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.tag}"
    padding: "6px 12px"
  badge:
    backgroundColor: "{colors.berry-soft}"
    textColor: "{colors.berry-deep}"
    rounded: "{rounded.tag}"
    padding: "5px 11px"
  metric:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "18px"
  callout-coach:
    backgroundColor: "{colors.berry-soft}"
    textColor: "{colors.berry-deep}"
    rounded: "{rounded.lg}"
    padding: "16px 18px"
---

# Design System: Residuals

## Overview

**Creative North Star: "ON AIR"**

Residuals' app surfaces read as a live broadcast console — the room a Toastmasters meeting would build if it had a studio: warm stone ground, deep console-navy ink, hard angular light instead of soft paper glow. Space Grotesk is the voice in the room — it speaks the headlines, the exam questions, the candidate names. Space Mono is the instrument panel underneath — every number, every data label, every badge, set in tabular monospace like a broadcast lower-third or a VU meter readout. Inter carries body copy. Nothing is hand-drawn or notebook-soft; edges are confident and rectangular, not pillowy.

Exactly one saturated accent exists: a committed broadcast amber that carries real weight — the primary button, the active nav state, the band ring, the speaking segments on the timeline, the top border of the flagship card. Green and a deep teal are not a second and third accent; teal is Ravi's identity color and a verdict tone, green is the "good" verdict and always the human user ("You") in any roster. The paper ground itself is warm stone, not cream — and rather than an organic ink-wash, two hard-edged angular `clip-path` diagonals (amber and teal) cut across the page corners, like studio gel light hitting a wall, not a stain soaking into paper.

The world spans two modes with one skin. The practice app and The Podium live room are Operate: dense where data lives, calm and still everywhere else — the room rests until the meeting is live, and motion appears only as state feedback. The nav bar is the one place the console fully commits to its dark surface: a navy panel with an amber bottom rule, sitting above the warm stone page like hardware around a screen.

**Key Characteristics:**
- Warm stone paper ground (#F1EEE7) with a deeper stone (#E6E0D3) reserved for recessed wells; white (#FFFFFF) only inside cards
- Deep console-navy ink (#16232A) for all text and rules — never neutral gray, never black
- One committed broadcast-amber accent (#D9840F) used with weight; green/teal are data verdicts and role identity, not decoration
- Space Grotesk for voice and headlines, Space Mono for every number and label, Inter for body copy — no serif anywhere in this world
- Hard-edged rectangular cards (radius scale 5–20px, never a pill except the legacy chip shape); a dark navy console panel for the nav
- Hand-drawn single-stroke line icons (stroke 1.6) — no emoji, no icon fonts
- One authored motion moment (the band-ring amber fill); all other movement is live state feedback, guarded by `prefers-reduced-motion`

## Colors

A broadcast-console palette: stone ground, navy ink, one committed amber accent, a dark console panel, and low-saturation verdict hues that only ever mark measured outcomes.

### Primary
- **Broadcast Amber** (#D9840F): The only saturated accent. Primary buttons, the active nav state (amber pill on the dark panel), the band ring fill, speaking segments on the timeline, focus rings, the mic orb's ring, the flagship card's top border. It is spent on weight, not decoration.
- **Deep Amber** (#A8620A): Amber's press-down state (primary button hover) and amber-toned text on tinted grounds — emphasis text, coach callouts, badge text.
- **Amber Wash** (rgba(217,132,15,0.13)): the soft tint ground for badges, low-severity chips, and coach callouts.

### Secondary
- **Blush** (#F4E3C6) / **Blush Deep** (#E8C88E): the warm gold tints of the studio-light world — text selection, the flagship mode card's corner wash, the flagship card's border. Background material, never text.

### Tertiary
- **Deep Teal** (#0F6B5C): Ravi's identity color and the world's second hue — used in the cast roster and wherever the palette needs a cool counterweight to amber; kept out of primary interface state.
- **Verdict Green** (#2E7D5B, wash rgba(46,125,91,0.12)): "good" — a healthy pace, a clean filler count, and always the human user ("You") in any roster.
- **Verdict Amber-Warn** (#A46A1F, wash rgba(164,106,31,0.11)): "warn" — the darkened, text-safe gold used for warn values, focus callouts, filler words, and the mid band ring.
- **Verdict Bad** (#C1442A, wash rgba(193,68,42,0.11)): the one error/bad hue — low-severity marks, the "answered in the wrong language" flag.

### Neutral
- **Stone Paper** (#F1EEE7): the ground of every app page; also the text color on amber buttons and on the dark console panel.
- **Deep Stone** (#E6E0D3): recessed wells — the segmented control track, the timeline bed, transcript word chips, plain chips, the scrollbar track.
- **Card White** (#FFFFFF): the interior of cards, metrics, and roster rows; the only true white.
- **Console Navy** (#16232A): all primary text and the source of every rule and shadow color.
- **Soft Ink** (#49585F): secondary text — sub-copy, card body, captions.
- **Faint Ink** (#5C6D74): tertiary text — muted notes, data labels, axis captions.
- **Panel Dark** (#12222A) / **Panel Dark 2** (#1C333D): the nav's console-surface ground and its hover-state depth; text on this surface is stone paper, not ink.
- **Hairline** (rgba(22,35,42,0.14)) / **Hairline Strong** (rgba(22,35,42,0.24)): card borders, table rules; the stronger weight for button borders and the avatar ring.

### Named Rules
**The One Accent Rule.** Amber is the only hue allowed to carry interface weight. If a new surface wants a second branded accent color, the answer is no — use amber, a tint, or ink. Teal is a role/verdict color, not a second accent.

**The Ink Rule.** Every neutral derives from console navy #16232A: text tones are navy lifted, rules and shadows are navy at low alpha. Never introduce a pure gray, slate, or black.

**The Verdict Rule.** Green and warn-amber appear only attached to a measured value or a live state (good/warn metric values and chips, the live pill, the band ring at ≥68 / ≥44). They are never used decoratively or as a secondary accent.

**The Console Panel Rule.** Only the top nav (and any future signature broadcast moment) inverts to the dark panel surface. The rest of the app stays on stone paper — the panel is hardware around the screen, not the screen itself.

## Typography

**Display Font:** Space Grotesk ('Inter', sans-serif fallback) — weight 400, letter-spacing -0.01em, optical sizing on
**Data Font:** Space Mono (monospace fallback) — every metric value, band value, badge, and tracked label; tabular numerals
**Body Font:** Inter (system-ui, -apple-system, sans-serif fallback), with font-feature-settings 'cv02','cv03','cv04','ss01'

**Character:** A broadcast pairing: Space Grotesk is the presenter's voice — confident, geometric, a little technical — while Space Mono reads like an on-air data readout (a lower-third, a VU meter, a timecode), and Inter does the quiet interface work underneath. Emphasis is color and weight, not italics — Space Grotesk has no true italic face, so `em`/`.accent-em` render upright at weight 600 in deep amber instead of faking an oblique.

### Hierarchy
- **Display** (Space Grotesk 400, clamp(2.2rem–3.6rem), line-height 1.08): the home hero, once per page.
- **Headline** (Space Grotesk 500, 1.55rem; 1.7–1.85rem for page titles and the flagship mode card): page and section openings; the exam brief question.
- **Title** (Space Grotesk 500, 1.05rem, soft ink): the card header (.section-title) — every card is titled in the display face, sitting on a baseline row with a muted meta note.
- **Value** (Space Mono 700, 2rem–2.3rem, line-height 1, tabular-nums): every number a student is meant to feel — metric values, the band score, the progress average. Monospace numerals read as an instrument, not handwriting.
- **Question** (Space Grotesk 500, clamp(1.4rem–1.95rem), line-height 1.35, upright not italic): exam questions render as a plain-spoken prompt in the display face — no serif-italic quoting device in this world.
- **Body** (Inter 400, 1.05rem, line-height 1.62, max 62ch): sub-copy and explanatory prose; card body text runs 0.9rem at 1.55.
- **Label** (Space Mono 700, 0.7–0.72rem, letter-spacing 0.08–0.1em, uppercase): data labels only — .metric-label, .field-label, .badge, .tl-gap-label, .band-cap, table headers, the "current band" caption.

### Named Rules
**The Data-Label Rule.** Tracked uppercase micro-labels belong to data, never to headings, and are always Space Mono. Card headers are the display face .section-title; there are no kickers, eyebrows, or overline micro-labels anywhere in the app UI.

**The Two-Face Rule.** If it talks or is a person's name/headline, it is Space Grotesk; if it is a measured number or a data label, it is Space Mono; if it is body prose or a control, it is Inter. Buttons never set in the display face.

## Layout

A single centered column of cards on stone paper, under a dark console-panel nav. The top nav is sticky, `--panel-dark` ground with a 2px amber bottom rule, brand in Space Grotesk with an amber mic mark. Content pages cap at 1080px (820px for focused flows: session, report) with 34px/28px outer padding, tightening to 24px/18px under 640px.

- **Mode grid:** three equal cards per row, one flagship card spanning all columns above them; collapses to a single column at 820px.
- **Live room:** two-column 1.15fr/0.85fr (stage left, roster right), collapsing at 900px.
- **Metrics:** auto-fit grid with 180px minimum columns, forcing two columns under 640px.
- **Rhythm:** 18px between sibling cards and mode cards, 14px between metrics, 24px card padding (18px tight, 32px flagship). Prose maxes at 62ch; room context at 56ch.
- **Print:** the report exports to PDF via a print stylesheet that flattens the world to white ground and near-black ink while keeping callout tints legible.

Breakpoints in play: 640px (density), 820px (grid collapse), 900px (room columns), 480px (nav link density).

## Elevation & Depth

The system is flat stone by default. A card at rest is a hairline rule plus a barely-there contact shadow; depth is conveyed by the stone-to-white ground relationship (recessed wells are deep stone, raised surfaces are white). Shadows are a state response — they arrive on hover, on the primary action, and on the flagship card — never as resting decoration, and nothing uses backdrop blur or glass.

### Shadow Vocabulary
- **Resting contact** (`0 1px 2px rgba(22,35,42,0.04)`): every card, metric, and mode card at rest.
- **Hover lift** (`0 14px 30px rgba(22,35,42,0.10)` with translateY(-3px)): mode cards reaching for the cursor.
- **Flagship presence** (`0 18px 40px rgba(22,35,42,0.10)`): The Podium's card at rest — wider, not darker, topped with a 5px solid amber bar.
- **Amber glow** (`0 10px 24px rgba(217,132,15,0.28)`, hover `0 12px 28px rgba(217,132,15,0.34)`): reserved for the primary button and the mic orb; the only colored shadow in the system.

### Named Rules
**The Flat Console Rule.** Surfaces rest flat on hairlines. A shadow that exists without a state change (hover, flagship, primary action) is a defect.

**The One Glow Rule.** Only amber casts colored light, and only from the primary action. Ink shadows are always navy-toned and low.

## Shapes

Rectangular panels with confident, not pillowy, corners: 20px on cards and mode cards, 16px on metrics/tight cards/large buttons, 10px on standard buttons and segmented controls, 7px on navlinks and segmented options, 11px on roster/cast rows, 5px on badges and timeline segments — a deliberately tighter, more rectangular tag shape than the old full-pill badge. Full pills (999px) survive only on the legacy chip/status-pill shapes, not on data badges.

Two deliberate geometries define the world: **circles are people** (candidate avatars, the mic orb, the band ring, the "You" dot on the trajectory sparkline), and **hard angular diagonals are studio light** — the body's background uses two `clip-path: polygon(...)` triangular washes (amber top-left, teal bottom-right) instead of organic blobs, reading as light hitting a console wall rather than ink soaking into paper. The timeline's diagonal hatch (`repeating-linear-gradient(45deg, ...)` at amber 0.14 alpha, dashed edges) is the one patterned fill in the system, and it is functional: it encodes a measured hesitation pause, which is why it survives a world that otherwise bans decorative gradients.

## Components

### Buttons
- **Shape:** rounded rect (10px; 14px on `.btn-lg`), padding 13px 22px (16px 30px large), Inter 650 weight, 0.95rem.
- **Primary:** amber ground, panel-dark text, transparent border, amber glow shadow; hover deepens to deep amber and brightens the glow; press scales to 0.975.
- **Secondary:** white ground, ink text, hairline-strong border; hover washes to deep stone and darkens the border.
- **Ghost:** transparent ground, hairline border — the "back" and quiet actions.
- **Danger:** brick #8A3B2E ground (hover #732F24), used only for End session.
- **Focus:** the global focus ring is 2px amber at 2px offset.
- Buttons may carry an icon from icons.js at 16px inside a 9px gap.

### Chips / Badges
- **Style:** badges are a rectangular 5px-radius tag, 5px 11px, Space Mono 700 0.7rem tracked uppercase — a data-readout shape, not a pill. Plain chips (word chips, phrase chips) keep a tighter pill-adjacent shape at deep-stone ground with soft-ink text.
- **State:** severity is tonal and mirrors the verdict colors — `.high` green wash/green text, `.medium` warn-amber wash (text #7A4F17), `.low` bad wash/bad text; each tint border is the same hue at ~0.24–0.26 alpha.

### Cards / Containers
- **Corner Style:** 20px radius (16px tight).
- **Background:** white on the stone page; the flagship mode card adds a blush corner wash via a linear gradient and a 5px solid amber top border.
- **Shadow Strategy:** resting contact only (see Elevation).
- **Border:** hairline 0.14 navy; the flagship card's border is blush-deep.
- **Internal Padding:** 24px (18px tight, 32px flagship); header row is a display-face .section-title baseline-paired with a muted 0.85rem meta note.

### Inputs / Fields
There are no free-text inputs in the shipped app; selection happens through the segmented control.
- **Segmented control:** deep-stone tracked ground, 10px outer radius, 4px inset, 3px gap; options are 8px 16px, Inter 650 0.86rem, 7px radius. The active option lifts to white with deep-amber text and a 1px contact shadow; hover darkens text only; disabled options fade to 0.35.
- **Field label:** the data label style (Space Mono 700 0.7rem tracked uppercase, faint ink) sits to the left of its control.

### Navigation
Sticky dark console-panel topnav (`--panel-dark`), 16px 30px, 2px solid amber bottom rule. Brand in Space Grotesk 600 with a 28px amber icon mark and a Space Mono "by Revolab" tag; links are Inter 600 0.87rem tags (7px radius) in on-panel-soft — hover washes panel-dark-2, active sits on solid amber with panel-dark text. The nav never scrolls away and never gains a shadow.

### Icons
A hand-drawn line set in `app/static/icons.js` (mic, cap, clipboard, shuffle, target, volume, download, refresh, check, cross, users), injected via `hydrateIcons()` on `data-icon` elements: 24px viewBox, single stroke, `stroke-width: 1.6`, round caps, currentColor. The strokes are deliberately imperfect — arcs that don't close, vertices that wobble. This set is the only icon source in the product.

### Band Ring (signature)
The session report's gauge: a 132px circle whose amber ink fills clockwise to the score — a `conic-gradient` driven by a registered custom property (`@property --pct`) animated once over 1.1s with `cubic-bezier(.16,1,.3,1)`, around a 108px white inner disc with an inset hairline. The value sits in Space Mono 2.1rem tabular-nums with a tracked "EST. BAND" caption beneath; ring hue follows the verdict (green ≥68, warn-amber ≥44, amber below). **This is the one authored motion moment in the app**, and it is fully suppressed under `prefers-reduced-motion`.

### Speech Timeline (signature)
A 56px deep-stone bed where solid amber segments mark speech (from Revolab STT diarization timestamps) and hatched amber gaps mark silences ≥1.2s, each gap labeled with its duration. A hairline axis beneath, and a swatch legend using 10px/3px rounded squares.

### Mic Orb (signature)
The examiner/candidate presence: a 184–200px amber ink ring (opacity 0.72 at rest, 1 when live) around a radial-gradient face with navy eyes, blush cheeks, and a mouth whose rx/ry morph with state (idle, listening, thinking, happy, concerned, talking). Recording/live adds a single expanding ripple — amber in the practice app, green in the live room. The orb is still at rest; movement means the session is alive.

### Roster / Cast
People are circles: 34–36px round avatars in Space Grotesk 600 initials on a flat identity hue (Ahmad amber #D9840F, Wei Ling bronze #8A5A1F, Ravi teal #0F6B5C, always You green #2E7D5B), ringed in paper with a 1px ink halo, inside 12px-radius white rows; the user's row tints green. The flagship mode card renders the same cast as an inked list, not chips.

### Callouts
Full-width soft-tinted notes, 16px 18px, Inter 600 0.95rem: coach feedback is amber wash/deep amber; focus areas are warn-amber wash (text #7A4F17); the club-night "you're on next" call is green wash/green.

## Do's and Don'ts

### Do:
- **Do** title every card with the display-face .section-title (Space Grotesk 500, 1.05rem, soft ink), paired with a muted meta note on the same baseline row.
- **Do** reserve tracked uppercase micro-labels — always Space Mono — for data (.metric-label, .field-label, .badge, table headers, axis captions).
- **Do** show any measured pace against the healthy band — the benchmark bar's green zone with an ink marker, never a naked number.
- **Do** use deep stone for recessed wells (segmented track, timeline bed, word chips) and white only inside cards.
- **Do** mark emphasis with color and weight (deep amber, weight 600) — never italics; Space Grotesk has no real italic face.
- **Do** guard every animation with `prefers-reduced-motion: reduce` (fall back to a static, still-legible state).
- **Do** flatten to white ground and near-black ink in the print/report export.
- **Do** render hesitation pauses as hatched gaps on the timeline — the hatch is data, and its duration label is part of the mark.

### Don't:
- **Don't** add kickers, eyebrows, or overline micro-labels above headings in the app UI.
- **Don't** use emoji as icons, icon fonts, or packaged icon sets — icons come only from `icons.js`, stroke 1.6.
- **Don't** introduce a second accent hue, a decorative gradient on a component, or a colored shadow that isn't the primary action's amber glow.
- **Don't** put a resting drop shadow, glass blur, or floating layer on a card; hairline + contact shadow is the resting state.
- **Don't** add motion beyond the band-ring fill and functional state feedback (recording ripple, listening pulse, talking mouth, live blip).
- **Don't** use the legacy token aliases (`--violet`, `--violet-2`, `--violet-soft`, `--cyan`, `--pink`, `--ink-2`) in new code — they exist only so old references don't break; the berry/gold/blush names above (mapped to amber/teal/blush) are the system.
- **Don't** invent a separate error red beyond `--bad` — it is the one error/bad hue everywhere except the End-session brick button.
- **Don't** revert to a serif display face, an organic ink-blot background, or a full-pill badge shape — those belong to the retired "kept practice notebook" world, not this one.
