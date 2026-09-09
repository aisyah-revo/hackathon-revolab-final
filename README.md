# Residuals — a Toastmasters-style speaking club, in BM and English, built on Revolab STT + TTS

Malaysia runs on two languages, and in both, speaking is the one skill nobody
can rehearse alone — a real club meeting needs a room, an agenda, and other
people playing their roles. Toastmasters proved people will pay dues and give
up a Tuesday evening for exactly that; in Malaysia those clubs are
English-only and scheduled. Speaking BM is graded at school, tested again for
university, and it's the interview language for government service.

Residuals is the club you can open at 2am, in either language. **Three AI
Malaysians — Ahmad, Wei Ling and Ravi** — run a real club meeting with you:
Ahmad opens the night and hands you tonight's Table Topic, you speak in
passes with his bridges in between, then Wei Ling delivers the Ah-Counter's
count and Ravi delivers a proper commend–recommend–challenge evaluation. It's
a continuous voice call, not push-to-talk: every pass you speak is
transcribed and measured live by Revolab STT. End the meeting (or let it run
its natural course) and you get a meeting report: a CEFR-style level
estimate, the two halves of any speech split out (**Pengucapan** — delivery
vs **Kandungan** — content), every pass scored, and the exact drill to run
next.

This is only possible because Revolab ships several distinct, authentically
Malaysian voices — a generic global TTS vendor can't stand up three
believable Malaysian roles, and without real STT metadata there's nothing to
score.

## The loop

Every surface is speech, transcribed and measured by Revolab STT — no
vocabulary flashcards, no click-through quizzes. *Drill it alone, then prove
it live*:

- **The Podium** (`/live.html`) — the headline feature. A live
  club meeting: Ahmad (Toastmaster of the Evening) opens, reads your Table
  Topic, and hands you the floor for one to two minutes across several
  passes, bridging between them; after your third pass (or when you end the
  meeting) Wei Ling (Ah-Counter) and Ravi (Evaluator) report on what you
  actually said. The meeting is run by `ClubAgent` in `app/live_agent.py`,
  which swaps the `RevolabTTS` voice per role and scores every pass
  cumulatively against the Table Topic. Topics and roles live in
  `app/discussion.py`; the report gives a CEFR-style estimate (A1–C1) —
  labelled an estimate everywhere, since real exams are marked by trained
  human examiners.
- **Latihan** (`/?mode=practice`, plus the Mock Interview drill) — solo
  practice: record an answer, get an instant scored breakdown (pace,
  fillers, pauses, clarity, content), with adaptive follow-ups and a spoken
  coach. The Malay signposting drill (`bm_lisan`)
  lives in this same family: answer an impromptu Malay opinion question and
  see whether you signposted it — "pada pendapat saya", "sebagai contoh" —
  checked against what Revolab STT actually heard. So does **Speak like a
  world leader**: pick Barack Obama or Tun Dr Mahathir Mohamad, take one
  rhetorical technique they're known for (rule of three, anaphora, concede-
  then-turn…), see what it sounds like and why it works — then use it out
  loud on a Table Topic. Whether you actually landed it is judged by
  `app/rhetoric_analysis.py`, which backs every claim with a quote checked
  verbatim against your own transcript, so "you used anaphora" is always
  evidenced by words you really said (`app/leader_style.py`). Your delivery
  sits against the range prepared oratory lives in — deliberately slower
  than conversation, almost no fillers.
- **Laporan** — every scored pass (practice or club meeting) lands in
  history and draws the trajectory on the home page, so progress is visible,
  not felt.

Coach Maya leads every solo drill (no persona picker — one warm, consistent
coach), in either English or Bahasa Malaysia, and all modes share the same
analytics. **Onboarding is the front door** (`#onboardView`): a 2-step
wizard — which language, then what to improve (cut filler words, structure
your sentences, handle interview questions) — is the first thing a new
visitor sees, before the home page. Answering both questions lands on home
with the matching drill visibly highlighted ("Recommended for you") and the
right language already set — never launched straight into a recording, so a
first-time visitor sees the whole product before committing to speak.
Returning visitors skip it entirely: completing the wizard (or tapping
"Skip for now") sets a `localStorage` flag, checked on every load, so
onboarding only ever shows once per browser. A deep link (`?mode=...`, from
a report's drill button) always bypasses it too.

## What it uses Revolab for

- **STT** (`aisyah-1.0-pro`) transcribes every learner pass and returns
  `duration_s`, `confidence` and — with `diarize=true` — **segment
  timestamps**, which drive the delivery metrics directly:
  - pace vs the 110–160 wpm band, from `duration_s`
  - hesitation pauses from gaps between diarized segments (a 3.5s silence gets
    called out by exact duration, not smoothed into the WPM; the analysis view
    draws the actual speech timeline from the same segments)
  - clarity from `confidence` — no LLM judgment involved in that half
- **TTS** (`nada-1.0-pro`) is every voice in the product: the coach, the
  question prompts, and a distinct voice per club role (Ahmad/host, Wei
  Ling/Ah-Counter, Ravi/Evaluator), swapped per turn. Uses `stream: true`
  end to end — the browser's `<audio>` element hits `/api/speak` and starts
  playing as Revolab produces audio (measured ~0.5s to first byte vs ~1.2s
  buffered, against the real API).
- Recording auto-stops on silence (client-side RMS detection over the mic
  stream) instead of requiring a manual tap.
- Content-quality scoring (structure/specificity/relevance) is graded by a
  **locally hosted vLLM** (`Qwen/Qwen3-8B`, own GPU, `--reasoning-parser
  qwen3` so `<think>` never leaks into what's spoken) in
  `app/content_scoring.py`, called over an OpenAI-compatible endpoint, with a
  neutral fallback if it's unreachable. No answer data leaves the stack.
- Every report (Latihan analysis, the world-leader mimic report, The
  Podium's meeting report) has a **critique + model answer** button —
  `suggest_reply()` in `app/content_scoring.py` writes a short, concrete
  example answer to the exact question just asked, in the same language,
  structured with PREP or STAR depending on the question type; the Latihan
  analysis view and The Podium's meeting report pair it with the same
  structural critique the world-leader feature runs
  (`analyze_structure()` in `app/rhetoric_analysis.py`) on the learner's
  own transcript — named techniques used, plus the single biggest gap.
  On request only, never computed eagerly, so it never slows down seeing
  your own delivery numbers.

## Run it locally

Three processes: the vLLM brain, the web app, and the club-meeting voice
agent worker.

```bash
uv sync

# Terminal 1 — local vLLM (the club's brain: hosts, bridges, role reports,
# and content scoring — everything fails soft to deterministic scoring if
# this is down; only the LLM color commentary is lost, never a measurement)
CUDA_VISIBLE_DEVICES=1 HF_HOME=/mnt/data/shared/hf vllm serve Qwen/Qwen3-8B \
  --served-model-name Qwen/Qwen3-8B --port 8850 \
  --gpu-memory-utilization 0.6 --max-model-len 8192 --reasoning-parser qwen3

# Terminal 2 — the FastAPI app
uv run uvicorn app.main:app --host 0.0.0.0 --port 8123

# Terminal 3 — the club-meeting voice agent (only needed for /live.html)
uv run python -m app.live_agent dev
```

Then open **http://localhost:8123** (home / practice) or
**http://localhost:8123/live.html** (The Podium). Allow microphone access
when prompted.

Requires a `.env` file in the project root with:

```
REVOLAB_API_KEY=rvl_live_...
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
```

The club's "brain" (hosting, bridges, role reports) and content scoring
expect an OpenAI-compatible chat-completions endpoint at
`http://localhost:8850` serving `Qwen/Qwen3-8B` (override with
`VLLM_BASE_URL` / `VLLM_MODEL`). If that server is down the app fails soft —
Ahmad still hands the floor over via a stage direction and the meeting still
runs, and content scoring returns a neutral score — while the Revolab STT/TTS
loop and every measured number stay real.

## Project layout

- `app/main.py` — FastAPI routes: `/api/livekit-token` (mints the room token,
  dispatches the agent, returns the topic/meeting-brief payload),
  `/api/languages`, `/api/personas`, `/api/persona-intro`, `/api/prompt`,
  `/api/next-question`, `/api/speak` (streaming TTS for any text),
  `/api/practice`, `/api/history`, `/api/session-summary`
- `app/revolab_client.py` — thin wrapper around `POST /v1/tts` (buffered,
  streaming, with a short retry for transient upstream failures),
  `POST /v1/stt`, `GET /v1/voices`
- `app/analytics.py` — WPM / filler-word / pause / clarity scoring,
  persona-toned feedback text
- `app/content_scoring.py` — LLM-graded content quality (local vLLM,
  Qwen3-8B), safe fallback
- `app/conversation.py` — adaptive follow-up generation and session summaries
- `app/discussion.py` — the club: Table Topics (one per speaking theme,
  bilingual), the three club roles (host, Ah-Counter, Evaluator) and their
  Revolab voices, the meeting brief/agenda, and the CEFR-style band estimate
- `app/history.py` — SQLite persistence for every scored attempt + the
  trajectory aggregate
- `app/prompts.py` — question banks and named personas with intro lines and
  persona → voice mapping (English, Bahasa Malaysia)
- `app/static/index.html` — practice frontend (mic recording, delivery stats,
  speech timeline, spoken coaching, report card, trajectory); also hosts the
  Malay signposting drill (`bm_lisan`)
- `app/static/bm-content.js` — the signposting drill's Malay opinion
  questions and target phrases, per speaking theme
- `app/static/live.html` — club-night frontend: the pre-meeting brief and
  agenda, LiveKit connection, roster of roles, end-of-meeting report
- `app/revolab_livekit.py` — `RevolabSTT` / `RevolabTTS`, LiveKit Agents
  plugin adapters wrapping the Revolab REST client (STT: one `recognize()`
  call per VAD-segmented utterance; TTS: pushes Revolab's streamed chunks
  into the plugin's `AudioEmitter` as they arrive, surfacing upstream errors
  instead of dropping audio silently)
- `app/live_agent.py` — the LiveKit Agents worker (name `speakup-coach`):
  Silero VAD + `RevolabSTT` + local vLLM + `RevolabTTS`. `ClubAgent` runs the
  agenda (open → Table Topic → passes with bridges → role reports → close),
  measures every pass as it happens, publishes the meeting report back over
  the data channel the instant the meeting ends (independent of LLM
  latency), and files every pass to history
- `verify_*.py` — smoke checks (home, signposting drill, history, The
  Podium, end-to-end finish)

## Deck

`deck/Revolites-Hackathon-Residuals-Deck.pdf` — 10 slides, rendered from
`deck/deck.html` with `uv run python render_deck.py` (Playwright
`page.pdf()`). Screenshots in `deck/assets/` are captured from the running
app by `capture_screens.py` / `capture_club.py` and cropped by element boxes
measured in the live DOM.

Submission for the Revolites Hackathon 2026 — Aisyah Razak, Team Residuals.
