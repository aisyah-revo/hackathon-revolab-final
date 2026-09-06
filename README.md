# SpeakUp — a Toastmasters-style speaking club, in BM and English, built on Revolab STT + TTS

Malaysia runs on two languages, and in both, speaking is the one skill nobody
can rehearse alone — a discussion needs other people arguing other positions.
Toastmasters proved people will pay dues and give up a Tuesday evening for
exactly that; in Malaysia those clubs are English-only and scheduled. Speaking
BM is graded at school, tested again for university, and it's the interview
language for government service.

SpeakUp is the club you can open at 2am, in either language. **Three AI
Malaysians — Aiman, Wei Ling and Ravi** — each with their own stance,
personality and Revolab voice, in a live voice room with you. It's a
continuous call, not push-to-talk: you jump in whenever you're ready, and
every turn you speak is transcribed and measured by Revolab STT. End the
session and you get a speaking report: a CEFR-style level estimate, the two
halves of any discussion split out (**Bahasa** — language quality vs
**Penyertaan** — participation), every turn scored, and the exact drill to
run next.

This is only possible because Revolab ships several distinct, authentically
Malaysian voices — a generic global TTS vendor can't stand up three believable
Malaysian candidates, and without real STT metadata there's nothing to score.

## The loop

One product, four surfaces, one loop — *learn the words, then spend them*:

- **Bualan kumpulan** (`/live.html`) — the headline feature. A live group
  discussion: topic brief on screen (situation, question, four options — you
  defend one), three simulated candidates defending theirs. The simulated
  partners are driven by `DiscussionAgent` in `app/live_agent.py`, which picks
  the next speaker and swaps the `RevolabTTS` voice per turn at synthesis
  time. Topics and candidate stances live in `app/discussion.py`; the report
  gives a CEFR-style estimate (A1–C1) — labelled an estimate everywhere, since
  real exams are marked by trained human examiners.
- **Belajar BM** (`/bm.html`) — the vocabulary half: BM lessons teaching the
  words and phrases the discussion topics draw on.
- **Latihan** (`/?mode=practice`) — solo practice: record an answer, get an
  instant scored breakdown (pace, fillers, pauses, clarity, content), with
  adaptive follow-ups and a spoken coach.
- **Laporan** — every scored turn (practice or discussion) lands in history
  and draws the trajectory on the home page, so progress is visible, not felt.

All modes share the same persona system (Coach Maya / Mr. Rahman, English or
Bahasa Malaysia) and the same analytics.

## What it uses Revolab for

- **STT** (`aisyah-1.0-pro`) transcribes every learner turn and returns
  `duration_s`, `confidence` and — with `diarize=true` — **segment
  timestamps**, which drive the delivery metrics directly:
  - pace vs the 110–160 wpm band, from `duration_s`
  - hesitation pauses from gaps between diarized segments (a 3.5s silence gets
    called out by exact duration, not smoothed into the WPM; the analysis view
    draws the actual speech timeline from the same segments)
  - clarity from `confidence` — no LLM judgment involved in that half
- **TTS** (`nada-1.0-pro`) is every voice in the product: the coach, the
  question prompts, and a distinct candidate voice per discussion partner,
  swapped per turn. Uses `stream: true` end to end — the browser's `<audio>`
  element hits `/api/speak` and starts playing as Revolab produces audio
  (measured ~0.5s to first byte vs ~1.2s buffered, against the real API).
- Recording auto-stops on silence (client-side RMS detection over the mic
  stream) instead of requiring a manual tap.
- Content-quality scoring (structure/specificity/relevance) is graded by a
  locally hosted LLM in `app/content_scoring.py`, called over an
  OpenAI-compatible endpoint, with a neutral fallback if it's unreachable.
  No answer data leaves the stack.

## Run it locally

Two processes: the web app, and the voice agent worker.

```bash
uv sync

# Terminal 1 — the FastAPI app
uv run uvicorn app.main:app --host 0.0.0.0 --port 8123

# Terminal 2 — the live-discussion voice agent (only needed for /live.html)
uv run python -m app.live_agent dev
```

Then open **http://localhost:8123** (home / practice),
**http://localhost:8123/bm.html** (Belajar BM) or
**http://localhost:8123/live.html** (the discussion room). Allow microphone
access when prompted.

Requires a `.env` file in the project root with:

```
REVOLAB_API_KEY=rvl_live_...
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
```

The discussion "brain" (who speaks next, what they say) and content scoring
expect an OpenAI-compatible chat-completions endpoint at `http://localhost:8850`
serving `Qwen/Qwen3-Omni-30B-A3B-Instruct` (override with `VLLM_BASE_URL` /
`VLLM_MODEL`). If that server is down the app fails soft — partners argue from
their stance scripts and content scoring returns a neutral score — while the
Revolab STT/TTS loop stays real.

## Project layout

- `app/main.py` — FastAPI routes: `/api/livekit-token` (mints the room token,
  dispatches the agent, returns the topic payload), `/api/languages`,
  `/api/personas`, `/api/persona-intro`, `/api/prompt`, `/api/next-question`,
  `/api/speak` (streaming TTS for any text), `/api/practice`, `/api/history`,
  `/api/session-summary`
- `app/revolab_client.py` — thin wrapper around `POST /v1/tts` (buffered,
  streaming, with a short retry for transient upstream failures),
  `POST /v1/stt`, `GET /v1/voices`
- `app/analytics.py` — WPM / filler-word / pause / clarity scoring,
  persona-toned feedback text
- `app/content_scoring.py` — LLM-graded content quality, safe fallback
- `app/conversation.py` — adaptive follow-up generation and session summaries
- `app/discussion.py` — discussion topics, the three simulated candidates and
  their stances, topic briefs, and the CEFR-style band estimate
- `app/history.py` — SQLite persistence for every scored attempt + the
  trajectory aggregate
- `app/prompts.py` — question banks and named personas with intro lines and
  persona → voice mapping (English, Bahasa Malaysia)
- `app/static/index.html` — practice frontend (mic recording, delivery stats,
  speech timeline, spoken coaching, report card, trajectory)
- `app/static/bm.html` — Belajar BM lessons
- `app/static/live.html` — discussion-room frontend: topic brief, LiveKit
  connection, roster, end-of-session report
- `app/revolab_livekit.py` — `RevolabSTT` / `RevolabTTS`, LiveKit Agents
  plugin adapters wrapping the Revolab REST client (STT: one `recognize()`
  call per VAD-segmented utterance; TTS: pushes Revolab's streamed chunks
  into the plugin's `AudioEmitter` as they arrive, surfacing upstream errors
  instead of dropping audio silently)
- `app/live_agent.py` — the LiveKit Agents worker (name `speakup-coach`):
  Silero VAD + `RevolabSTT` + local vLLM + `RevolabTTS`. `DiscussionAgent`
  measures every user turn as it happens and, on session end, publishes the
  speaking report back over the data channel and files it to history
- `verify_*.py` — smoke checks (home, BM, history, live discussion,
  end-to-end finish)

## Deck

`deck/Revolites-Hackathon-SpeakUp-Deck.pdf` — 10 slides, rendered from
`deck/deck.html` with `uv run python render_deck.py` (Playwright
`page.pdf()`). Screenshots in `deck/assets/` are captured from the running app
by `capture_screens.py` and cropped by element boxes measured in the live DOM
(`refine_crops.py`).

Submission for the Revolites Hackathon 2026 — Aisyah Razak, Team SpeakUp.
