# Residuals — pitch content brief

Reference material for building the pitch deck slides. Pulled directly from
the running code, not recycled marketing copy — every number below traces to
a specific file/function so it can be checked.

## 1. The one-liner

**Residuals is a Toastmasters-style speaking club in Bahasa Malaysia and
English — every turn measured by Revolab STT + TTS, hosted by three AI
Malaysians.**

## 2. The problem

- BM is graded on paper from Year 1 through SPM, but the *speaking* — SPM
  oral, MUET's speaking paper, civil-service interviews conducted in BM —
  happens in live rooms nobody can rehearse alone.
- Toastmasters proved people will pay dues and give up an evening for
  structured speaking practice — 280,000+ members worldwide — but Malaysian
  clubs run in English only, on a fixed weeknight schedule.
- Language apps (ELSA, Duolingo-style) grade taps, not voice. Nothing calls
  you to hold the floor out loud with a clock running.

## 3. The product — The Podium (`/live.html`)

A live, continuous voice-call meeting (not push-to-talk), run by three
fixed-character AI roles, each with a distinct Revolab voice:

| Role | Name | Voice ID | Job |
|---|---|---|---|
| Toastmaster of the Evening | Ahmad | `ahmad-642668a6` | Opens the meeting, reads the Table Topic, bridges between passes, closes |
| Ah-Counter | Wei Ling | `angel-e67ca253` | Counts filler words/pauses, reports exact numbers |
| Evaluator | Ravi | `peter-aa4355f2` | Commend → recommend → challenge, quoting the speaker's own words |

Flow: Ahmad opens → reads an impromptu **Table Topic** (one of 4 themes,
bilingual, mirroring the solo-drill themes) → learner speaks 1–2 min
in several passes, host bridges between them → after the 3rd pass (or on
End), Wei Ling and Ravi deliver spoken reports while the **on-screen report
publishes instantly** (not blocked on LLM latency) → host closes.

Authenticity details modeled on real Toastmasters mechanics:

- Learners are taught **PREP** (Point–Reason–Example–Point) — the actual
  technique real clubs teach for impromptu answers.
- The Evaluator is constrained to firsthand language ("I heard you say…",
  "I noticed…"), never blanket judgments, and always commends before
  recommending.
- A strong answer gets a genuine recognition beat: *"If tonight's meeting
  voted for Best Table Topics Speaker, that answer wins it"* — the missing
  "why come back" reward real clubs supply via a vote.

## 4. The report — evidence, not vibes

Every number traces to a real Revolab STT signal, never an LLM guess:

- **Pace**: words/min against a **110–160 wpm** comfortable band
  (`app/analytics.py`)
- **Fillers**: counted against a per-language filler-word list
- **Hesitation pauses**: gaps between diarized STT segments **≥ 1.2s**
  (`PAUSE_THRESHOLD_S`)
- **Clarity**: STT confidence score, as a percentage
- **Content**: LLM-graded structure/specificity/relevance, scored
  **cumulatively** across the whole speech (not per fragment — an opening
  pass legitimately has no example yet)

Report splits into **Pengucapan** (delivery) / **Kandungan** (content),
rolls up to a CEFR-style band:

| Score | Band |
|---|---|
| ≥ 85 | C1 — fluent user |
| ≥ 72 | B2 — proficient user |
| ≥ 58 | B1 — independent user |
| ≥ 44 | A2 — basic user |
| else | A1 — beginner |

**Real captured example** (from an actual end-to-end run, not synthetic): a
2-pass, 32-second Malay Table Topic answer scored **delivery 100 / content
58 / overall 81 → B2**, at 143 wpm, 0 fillers, 100% clarity — the content
score (58) is what's honest and low here, exactly because a short 2-pass
answer hadn't fully developed the argument. Good "the numbers don't flatter
you" evidence.

**Critique + model answer** — Latihan and The Podium's meeting report both
have a button that pairs two things: the same structural critique the
world-leader feature runs (named techniques used, plus the biggest gap —
`analyze_structure()`), and a concrete model answer to the exact question
just asked, in the same language, structured with PREP or STAR
(`suggest_reply()` in `app/content_scoring.py`). On request only, never
eager, so it can't slow down seeing your own numbers.

## 5. The loop — three surfaces, one trajectory

Every surface is the user's own spoken voice, put through Revolab STT — no
vocabulary flashcards, no click-through quizzes. The old Belajar BM lesson
page (vocab flashcards + matching quiz) was cut entirely: it used TTS to
pronounce words but never touched STT, so it didn't fit an app whose
identity is speech practice.

1. **Latihan** (`/?mode=practice`) — solo drill: record → instant scored
   breakdown → adaptive follow-up. Includes Mock Interview (3 adaptive
   questions), a Malay signposting drill (answer an
   impromptu opinion question, checked against whether you said "pada
   pendapat saya", "sebagai contoh" — the one part of the old BM lesson
   that survived, because it's real STT-scored speech), and **Learn from a
   world leader** — pick one of two fixed presets, Barack Obama (2017
   Farewell Address) or Tun Dr Mahathir Mohamad (2019 UN General Assembly);
   a hand-picked clip is fetched (ranged download, never the whole video,
   cached after the first request), transcribed by Revolab STT, measured
   on the same pace/filler/pause/clarity ruler, and read for structure by
   the local vLLM — named techniques (rule of three, anaphora, concession-
   then-rebuttal…) each backed by a quote checked verbatim against the real
   transcript before it's shown, plus the biggest structural gap even a
   great speaker left. Then answer a random Table Topic yourself and get a
   them-vs-you comparison on both delivery and structure
   (`app/speech_analysis.py` + `app/rhetoric_analysis.py` — the original
   audio is discarded the moment the request returns, only the transcript
   and numbers persist)
2. **The Podium** (`/live.html`) — the flagship live meeting described above
3. **Laporan** — every scored pass (drill or meeting) persists to SQLite
   and draws one trajectory on the home page (level over time, streak,
   daily goal, weakest-skill callout with a one-tap drill)

## 6. Architecture / how it works

- **FastAPI app** (port 8123) + a separate **LiveKit Agents worker** process
  (`speakup-coach`) — two processes, real-time transport is LiveKit
- Revolab has no native LiveKit integration, so `app/revolab_livekit.py`
  hand-wraps the REST API as `RevolabSTT`/`RevolabTTS` plugins (STT: one
  `recognize()` call per VAD-segmented utterance; TTS: streams Revolab's
  chunks straight into LiveKit's `AudioEmitter`)
- **Local vLLM** (own GPU): `Qwen/Qwen3-8B`, OpenAI-compatible endpoint at
  `localhost:8850`, launched with `--reasoning-parser qwen3` so `<think>`
  reasoning never leaks into spoken replies or scores
- The LLM only ever hosts/bridges/evaluates and grades content quality —
  **every delivery metric is deterministic and Revolab-STT-derived**, so if
  the LLM is slow (shared-GPU contention observed: up to 38s vs 1.3s idle)
  or down entirely, the meeting still runs and the report is still real
- `ClubAgent` (in `app/live_agent.py`) is the state machine: tracks passes,
  swaps the TTS voice per role, scores content cumulatively, and publishes
  the meeting report over a LiveKit data channel the instant the meeting
  ends — independent of the spoken role-report latency

## 7. Built on Revolab (the required, load-bearing part)

- **STT**: `aisyah-1.0-pro`, diarization on → segment timestamps drive pace
  + pause detection directly from real gaps, not smoothed estimates
- **TTS**: `nada-1.0-pro`, streaming (`stream: true`) — measured **~0.5s to
  first audible byte vs ~1.2s buffered**, against the real API
- A generic global TTS vendor can't stand up 3 distinct, authentically
  Malaysian voices in one room; without real STT segment/confidence
  metadata there is nothing to score — this is the mechanism a competitor
  can't casually copy
- No RevoCall anywhere; nothing forked from an internal repo

## 8. Positioning / business impact

- Existing speaking apps are 1-on-1 tutor bots; Toastmasters is
  English-only in Malaysia and scheduled
- Residuals' differentiator: **one live voice session runs a real club
  meeting's agenda** — a host plus two role players, each a separate
  Revolab voice, each with a defined job, driven by one state machine
- Genuinely bilingual: BM and English are equal citizens — same room, same
  roles, same metrics, not a settings flag
- One lead coach, one clear front door: Coach Maya runs every solo drill
  (no persona picker to choose from), and onboarding — a 2-step wizard,
  language then goal (cut fillers / structure sentences / handle
  interviews) — is the first thing a new visitor sees, before home. It
  lands on home with the matching drill highlighted and the right language
  pre-set, rather than launching straight into a recording; cached per
  browser (`localStorage`) so it only ever shows once

## 9. Status / evidence on hand

- Working local demo, verified end-to-end via Playwright automation:
  home → practice drill → report, and a real Podium meeting with real
  Malay TTS speech fed in as the fake microphone → transcribed by Revolab
  STT → scored → reported on by all three roles
- 5 automated verification suites (`verify_live.py`, `verify_home.py`,
  `verify_bm.py`, `verify_history.py`, `verify_finish.py`) — all passing
- No fabricated testimonials/usage data — the product principles
  explicitly forbid it; what's shown is real captured product state

## 10. Team / ask

- Solo entrant: Aisyah Razak (aisyah.razak@revolab.ai), Team Residuals
- Revolites Hackathon 2026, deadline Sun 6 Sep 2026 23:59 MYT
