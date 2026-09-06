---
name: SpeakUp
description: A MUET Speaking exam trainer that reads as a kept practice notebook — warm cream stock, deep plum ink, one committed berry accent.
colors:
  paper: "#FBF3EC"
  paper-deep: "#F6E9DE"
  surface: "#FFFFFF"
  ink: "#33202F"
  ink-soft: "#6B5361"
  ink-faint: "#7D5C68"
  hairline: "rgba(51,32,47,0.13)"
  hairline-strong: "rgba(51,32,47,0.22)"
  berry: "#A8264B"
  berry-deep: "#7E1638"
  berry-soft: "rgba(168,38,75,0.09)"
  blush: "#F3D9DE"
  blush-deep: "#EABFC8"
  gold: "#C08A34"
  warn: "#A46A1F"
  warn-soft: "rgba(164,106,31,0.11)"
  good: "#3F7A56"
  good-soft: "rgba(63,122,86,0.12)"
typography:
  display:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "clamp(2.2rem, 4.6vw, 3.6rem)"
    fontWeight: 500
    lineHeight: 1.08
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "1.55rem"
    fontWeight: 500
  title:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "1.05rem"
    fontWeight: 500
  value:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "2rem"
    fontWeight: 500
    lineHeight: 1
  body:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 400
    lineHeight: 1.62
  label:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "0.72rem"
    fontWeight: 800
    letterSpacing: "0.1em"
rounded:
  sm: "9px"
  md: "12px"
  lg: "14px"
  xl: "20px"
  pill: "999px"
spacing:
  sm: "8px"
  md: "14px"
  lg: "18px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.berry}"
    textColor: "{colors.paper}"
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
    backgroundColor: "{colors.paper-deep}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
    padding: "4px"
  chip:
    backgroundColor: "{colors.paper-deep}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.pill}"
    padding: "6px 12px"
  badge:
    backgroundColor: "{colors.berry-soft}"
    textColor: "{colors.berry-deep}"
    rounded: "{rounded.pill}"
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

# Design System: SpeakUp

## Overview

**Creative North Star: "The Kept Practice Notebook"**

SpeakUp's app surfaces are Operate surfaces, and they look like a notebook a serious student actually keeps open on their desk: warm cream stock, deep plum ink, hairline rules, and index cards that sit flat on the paper. The serif (Newsreader) is the human voice in the room — it speaks the headlines, the exam questions, the candidate names, and every score. Inter is the machinery underneath — body copy, buttons, controls, and data labels. Nothing glows neon, nothing floats on glass, and no card grid repeats the same icon-heading-text triple.

Exactly one saturated accent exists: a committed berry that carries real weight — the primary button, the active control state, the band ring, the speaking segments on the timeline. Green and gold are not a second and third accent; they are verdict colors that only ever attach to measured data (a good pace, a warning fill, a live session). The paper itself is material, not a flat color: a soft ink-wash of blush and gold radiates from the corners and two organic, irregular ink blots sit behind everything, drawn with asymmetric border-radii so they never read as geometric shapes.

The world spans two modes with one skin. The practice app and the live exam room are Operate: dense where data lives, calm and still everywhere else — the exam room rests until the session is live, and motion appears only as state feedback. The pitch deck (`deck/deck.html`) is the Persuade expression of the same world: same palette, same pairing, fixed 1280×720 slides, where the tracked-uppercase kicker above each headline is a legitimate slide device. The kicker is banned in the app UI (see Typography).

**Key Characteristics:**
- Cream paper ground (#FBF3EC) with deeper cream (#F6E9DE) reserved for recessed wells; white (#FFFFFF) only inside cards
- Deep plum ink (#33202F) for all text and rules — never neutral gray, never black
- One committed berry accent (#A8264B) used sparingly and with weight; green/gold/gold-dark are data verdicts only
- Newsreader serif for voice and numbers, Inter for interface; italic serif marks exactly one emphasis phrase
- Flat hairline index cards; shadows appear only as state response, never at rest
- Hand-drawn single-stroke line icons (stroke 1.6) — no emoji, no icon fonts
- One authored motion moment (the band-ring ink fill); all other movement is live state feedback, guarded by `prefers-reduced-motion`

## Colors

A warm-editorial palette: cream stock, plum ink, one committed berry accent, and two low-saturation verdict hues that only ever mark measured outcomes.

### Primary
- **Committed Berry** (#A8264B): The only saturated accent. Primary buttons, the active segmented state's text, the band ring fill, speaking segments on the timeline, focus rings, the text caret, and the microphone orb's ink ring. It is spent on weight, not decoration.
- **Deep Berry** (#7E1638): Berry's press-down state (primary button hover) and berry-toned text on tinted grounds — italic emphasis, coach callouts, badge text, the active nav state's background is its tint.
- **Berry Wash** (rgba(168,38,75,0.09)): the soft tint ground for badges, low-severity chips, and coach callouts.

### Secondary
- **Blush** (#F3D9DE) / **Blush Deep** (#EABFC8): the warm rose tints of the paper world — text selection, the active navlink background, the featured mode card's corner wash, the featured card's border. Background material, never text.

### Tertiary
- **Verdict Green** (#3F7A56, wash rgba(63,122,86,0.12)): "good" — a healthy pace, a clean filler count, the live-session pill, and always the human user ("You") in any roster.
- **Gold** (#C08A34): the warm-metal hue of the paper's corner wash; a decorative-adjacent tone kept out of text.
- **Verdict Amber** (#A46A1F, wash rgba(164,106,31,0.11)): "warn" — the darkened, text-safe gold used for warn values, focus callouts, filler words (with text #7A4F17 on the wash), and the mid band ring.

### Neutral
- **Cream Paper** (#FBF3EC): the ground of every app page; also the text color on berry buttons.
- **Deep Cream** (#F6E9DE): recessed wells — the segmented control track, the timeline bed, transcript word chips, plain chips, the scrollbar track.
- **Card White** (#FFFFFF): the interior of cards, metrics, and roster rows; the only true white.
- **Plum Ink** (#33202F): all primary text and the source of every rule and shadow color.
- **Soft Ink** (#6B5361): secondary text — sub-copy, card body, captions.
- **Faint Ink** (#7D5C68): tertiary text — muted notes, data labels, axis captions.
- **Hairline** (rgba(51,32,47,0.13)) / **Hairline Strong** (rgba(51,32,47,0.22)): card borders, table rules, the nav's bottom edge; the stronger weight for button borders and the avatar ring.

### Named Rules
**The One Accent Rule.** Berry is the only hue allowed to carry interface weight. If a new surface wants a second branded accent color, the answer is no — use berry, a tint, or ink.

**The Ink Rule.** Every neutral derives from plum ink #33202F: text tones are plum lifted, rules and shadows are plum at low alpha. Never introduce a pure gray, slate, or black.

**The Verdict Rule.** Green and amber appear only attached to a measured value or a live state (good/warn metric values and chips, the live pill, the band ring at ≥68 / ≥44). They are never used decoratively or as a secondary accent.

**The Berry-Is-Also-Bad Rule.** There is no separate error red: `--bad` is berry. Errors, low-severity chips and the "answered in the wrong language" mark all use the berry family (a distinct brick #8A3B2E exists only as the End-session danger button's ground).

## Typography

**Display Font:** Newsreader (Georgia, serif fallback) — optical sizing on, letter-spacing -0.01em
**Body Font:** Inter (system-ui, -apple-system, sans-serif fallback), with font-feature-settings 'cv02','cv03','cv04','ss01'
**Label Font:** Inter at weight 800, tracked and uppercased — reserved for data

**Character:** A kept-notebook pairing: the serif is the examiner's and the student's own voice — calm, editorial, slightly old-fashioned in the best way — while Inter does the quiet interface work underneath. Italic serif in deep berry marks exactly one emphasis phrase per headline ("Practice speaking *out loud*"), never a whole line.

### Hierarchy
- **Display** (Newsreader 500, clamp(2.2rem–3.6rem), line-height 1.08): the home hero, once per page.
- **Headline** (Newsreader 500, 1.55rem; 1.7–1.85rem for page titles and the featured mode card): page and section openings; the exam brief question.
- **Title** (Newsreader 500, 1.05rem, soft ink): the card header (.section-title) — every card is titled in the serif, sitting on a baseline row with a muted meta note.
- **Value** (Newsreader 500, 2rem–2.3rem, line-height 1): every number a student is meant to feel — metric values, the band score, the progress average. Serif numerals are the notebook's handwriting for scores.
- **Question** (Newsreader italic 400, clamp(1.4rem–1.95rem), line-height 1.35): exam questions render as quoted speech in the serif italic — a distinct device from headings.
- **Body** (Inter 400, 1.05rem, line-height 1.62, max 62ch): sub-copy and explanatory prose; card body text runs 0.9rem at 1.55.
- **Label** (Inter 800, 0.72rem, letter-spacing 0.09–0.1em, uppercase): data labels only — .metric-label, .field-label, .badge, .tl-gap-label, .band-cap, table headers, the "current band" caption.

### Named Rules
**The Data-Label Rule.** Tracked uppercase micro-labels belong to data, never to headings. Card headers are the serif .section-title; there are no kickers, eyebrows, or overline micro-labels anywhere in the app UI. (The pitch deck is the one exception — its .kicker slide device is legitimate there and only there.)

**The Serif Speaks Rule.** If it talks, scores, or is a person's name, it is Newsreader; if it is a control, body copy, or a data label, it is Inter. Buttons never set in the serif.

## Layout

A single centered column of cards on paper. The top nav is sticky cream with a hairline bottom rule, brand in Newsreader with a berry mic mark and a small tracked "by Revolab" tag. Content pages cap at 1080px (820px for focused flows: session, report) with 34px/28px outer padding, tightening to 24px/18px under 640px.

- **Mode grid:** three equal note-cards per row, one featured card spanning all columns above them; collapses to a single column at 820px.
- **Live room:** two-column 1.15fr/0.85fr (stage left, roster right), collapsing at 900px.
- **Metrics:** auto-fit grid with 180px minimum columns, forcing two columns under 640px.
- **Rhythm:** 18px between sibling cards and mode cards, 14px between metrics, 24px card padding (18px tight, 32px featured). Prose maxes at 62ch; room context at 56ch.
- **Print:** the report exports to PDF via a print stylesheet that flattens the paper world to white ground and near-black ink while keeping callout tints legible.

Breakpoints in play: 640px (density), 820px (grid collapse), 900px (room columns).

## Elevation & Depth

The system is flat paper by default. A card at rest is a hairline rule plus a barely-there contact shadow; depth is conveyed by the cream-to-white ground relationship (recessed wells are deep cream, raised surfaces are white). Shadows are a state response — they arrive on hover, on the primary action, and on the featured card — never as resting decoration, and nothing uses backdrop blur or glass.

### Shadow Vocabulary
- **Resting contact** (`0 1px 2px rgba(51,32,47,0.04)`): every card, metric, and mode card at rest.
- **Hover lift** (`0 14px 30px rgba(51,32,47,0.10)` with translateY(-3px)): mode cards reaching for the cursor.
- **Featured presence** (`0 18px 40px rgba(51,32,47,0.08)`): the flagship MUET card at rest — wider, not darker.
- **Berry glow** (`0 10px 24px rgba(168,38,75,0.28)`, hover `0 12px 28px rgba(168,38,75,0.34)`): reserved for the primary button and the mic orb; the only colored shadow in the system.

### Named Rules
**The Flat Paper Rule.** Surfaces rest flat on hairlines. A shadow that exists without a state change (hover, featured, primary action) is a defect.

**The One Glow Rule.** Only berry casts colored light, and only from the primary action. Ink shadows are always plum-toned and low.

## Shapes

Index cards with generous but not pillowy corners: 20px on cards and mode cards, 14px on metrics/tight cards/large buttons, 12px on standard buttons and segmented controls, 9px on navlinks and segmented options, 11px on roster/cast rows and the timeline bed, 7px on transcript word chips, 5px on timeline segments. Full pills (999px) are reserved for chips, badges, and the status pill.

Two deliberate non-rectangular geometries define the world: **circles are people** (candidate avatars, the mic orb, the band ring, the "You" dot on the trajectory sparkline), and **organic blobs are the paper's material** — the body's two ink blots use asymmetric multi-value border-radii (e.g. `42% 58% 63% 37% / 41% 39% 61% 59%`) with a 2px blur so they stain rather than shape. The timeline's diagonal hatch (`repeating-linear-gradient(45deg, ...)` at berry 0.14 alpha, dashed edges) is the one patterned fill in the system, and it is functional: it encodes a measured hesitation pause, which is why it survives a world that otherwise bans decorative gradients.

## Components

### Buttons
- **Shape:** generous rounded rect (12px; 14px on `.btn-lg`), padding 13px 22px (16px 30px large), Inter 650 weight, 0.95rem.
- **Primary:** berry ground, cream text, transparent border, berry glow shadow; hover deepens to deep berry and brightens the glow; press scales to 0.975.
- **Secondary:** white ground, ink text, hairline-strong border; hover washes to deep cream and darkens the border.
- **Ghost:** transparent ground, hairline border — the "back" and quiet actions.
- **Danger:** brick #8A3B2E ground (hover #732F24), used only for End session.
- **Focus:** the global focus ring is 2px berry at 2px offset.
- Buttons may carry an icon from icons.js at 16px inside a 9px gap.

### Chips
- **Style:** full pill, 6px 12px, Inter 700 0.76rem; plain chips are deep-cream ground with soft-ink text and a hairline.
- **State:** severity is tonal and mirrors the verdict colors — `.high` green wash/green text, `.medium` amber wash (text #7A4F17), `.low` berry wash/berry text; each tint border is the same hue at ~0.26 alpha.

### Cards / Containers
- **Corner Style:** 20px radius (14px tight).
- **Background:** white on the cream page; the featured mode card adds a blush corner wash via a soft radial gradient anchored top-right.
- **Shadow Strategy:** resting contact only (see Elevation).
- **Border:** hairline 0.13 plum; the featured card's border is blush-deep.
- **Internal Padding:** 24px (18px tight, 32px featured); header row is a serif .section-title baseline-paired with a muted 0.85rem meta note.

### Inputs / Fields
There are no free-text inputs in the shipped app; selection happens through the segmented control.
- **Segmented control:** deep-cream tracked ground, 12px outer radius, 4px inset, 3px gap; options are 8px 16px, Inter 650 0.86rem, 9px radius. The active option lifts to white with deep-berry text and a 1px contact shadow; hover darkens text only; disabled options fade to 0.35.
- **Field label:** the data label style (Inter 800 0.72rem tracked uppercase, faint ink) sits to the left of its control.

### Navigation
Sticky cream topnav, 16px 30px, hairline bottom edge. Brand in Newsreader 600 with a 28px berry icon mark; links are Inter 600 0.87rem pills (9px) — hover washes deep cream, active sits on blush. The nav never scrolls away and never gains a shadow.

### Icons
A hand-drawn line set in `app/static/icons.js` (mic, cap, clipboard, shuffle, target, volume, download, refresh, check, cross, users), injected via `hydrateIcons()` on `data-icon` elements: 24px viewBox, single stroke, `stroke-width: 1.6`, round caps, currentColor. The strokes are deliberately imperfect — arcs that don't close, vertices that wobble. This set is the only icon source in the product.

### Band Ring (signature)
The session report's gauge: a 132px circle whose berry ink fills clockwise to the score — a `conic-gradient` driven by a registered custom property (`@property --pct`) animated once over 1.1s with `cubic-bezier(.16,1,.3,1)`, around a 108px white inner disc with an inset hairline. The value sits in Newsreader 2.1rem with a tracked "EST. BAND" caption beneath; ring hue follows the verdict (green ≥68, amber ≥44, berry below). **This is the one authored motion moment in the app**, and it is fully suppressed under `prefers-reduced-motion`.

### Speech Timeline (signature)
A 56px deep-cream bed where solid berry segments mark speech (from Revolab STT diarization timestamps) and hatched berry gaps mark silences ≥1.2s, each gap labeled with its duration. A hairline axis beneath, and a swatch legend using 10px/3px rounded squares.

### Mic Orb (signature)
The examiner/candidate presence: a 184–200px berry ink ring (opacity 0.72 at rest, 1 when live) around a radial-gradient face with plum eyes, blush cheeks, and a mouth whose rx/ry morph with state (idle, listening, thinking, happy, concerned, talking). Recording/live adds a single expanding ripple — berry in the practice app, green in the live room. The orb is still at rest; movement means the session is alive.

### Roster / Cast
People are circles: 34–36px round avatars in Newsreader 600 initials on a flat identity hue (Aiman berry #A8264B, Wei Ling bronze #8A5A1F, Ravi plum #5B3A52, always You green #3F7A56), ringed in paper with a 1px ink halo, inside 12px-radius white rows; the user's row tints green. The featured mode card renders the same cast as an inked list, not chips.

### Callouts
Full-width soft-tinted notes, 16px 18px, Inter 600 0.95rem: coach feedback is berry wash/deep berry; focus areas are amber wash (text #7A4F17); the exam-room "you are Candidate D" brief is green wash/green.

## Do's and Don'ts

### Do:
- **Do** title every card with the serif .section-title (Newsreader 500, 1.05rem, soft ink), paired with a muted meta note on the same baseline row.
- **Do** reserve tracked uppercase micro-labels for data (.metric-label, .field-label, .badge, table headers, axis captions).
- **Do** show any measured pace against the healthy band — the benchmark bar's green zone with an ink marker, never a naked number.
- **Do** use deep cream for recessed wells (segmented track, timeline bed, word chips) and white only inside cards.
- **Do** mark emphasis with one italic serif phrase in deep berry per headline — one, not two, not the whole line.
- **Do** guard every animation with `prefers-reduced-motion: reduce` (fall back to a static, still-legible state).
- **Do** flatten to white ground and near-black ink in the print/report export.
- **Do** render hesitation pauses as hatched gaps on the timeline — the hatch is data, and its duration label is part of the mark.

### Don't:
- **Don't** add kickers, eyebrows, or overline micro-labels above headings in the app UI; that device belongs to the deck only.
- **Don't** use emoji as icons, icon fonts, or packaged icon sets — icons come only from `icons.js`, stroke 1.6.
- **Don't** introduce a second accent hue, a decorative gradient on a component, or a colored shadow that isn't the primary action's berry glow.
- **Don't** put a resting drop shadow, glass blur, or floating layer on a card; hairline + contact shadow is the resting state.
- **Don't** add motion beyond the band-ring fill and functional state feedback (recording ripple, listening pulse, talking mouth, live blip).
- **Don't** use the legacy token aliases (`--violet`, `--violet-2`, `--violet-soft`, `--cyan`, `--pink`, `--ink-2`) in new code — they exist only so old references don't break; the berry/gold/blush names above are the system.
- **Don't** invent a separate error red — berry is the bad/error color everywhere except the End-session brick button.
- **Don't** replace the notebook paper with a flat solid background or a dark theme; the ink-wash ground and the two organic blots are the page's material.
