---
title: Residuals
emoji: 🎤
colorFrom: pink
colorTo: red
sdk: docker
app_port: 7860
pinned: false
short_description: Practise speaking out loud in BM or English, see what to fix
---

# Residuals — speaking practice in BM and English, on Revolab STT + TTS

Record an answer out loud and get an instant breakdown: pace, filler words,
hesitation pauses, clarity, content and structure. Every answer is
transcribed and measured by Revolab STT; every voice is Revolab TTS.

Drills:

- **Free practice**: one question at a time, scored.
- **Mock interview**: three questions, then a report card.
- **Signpost your answer** (Bahasa Malaysia): did you say "pada pendapat
  saya", "sebagai contoh"…?
- **Learn from a world leader**: pick a technique Obama or Mahathir is known
  for (anaphora, rule of three…), use it out loud, and see whether you landed
  it, quoted back from your own words.

History stays per browser, so each visitor only sees their own progress.

A personal hackathon project by Aisyah Razak (Revolites Hackathon 2026). It
uses the Revolab speech API but is not an official Revolab product.

This is the simple, single-process version of the hackathon entry. The
live LiveKit "Podium" meeting and the GPU-hosted LLM were removed so it can
run free on one small container. Content and structure are scored by plain
rules (`app/rules.py`), and every technique it reports quotes your own
transcript. Set `VLLM_BASE_URL` to any OpenAI-compatible endpoint to switch
LLM grading and model answers back on.

## What it uses Revolab for

- **STT** (`aisyah-1.0-pro`) transcribes every learner pass and returns
  `duration_s`, `confidence` and — with `diarize=true` — **segment
  timestamps**, which drive the delivery metrics directly:
  - pace vs the 110–160 wpm band, from `duration_s`
  - hesitation pauses from gaps between diarized segments (a 3.5s silence gets
    called out by exact duration, not smoothed into the WPM; the analysis view
    draws the actual speech timeline from the same segments)
  - clarity from `confidence` — no LLM judgment involved in that half
- **TTS** (`nada-1.0-pro`) is every voice in the product: the coach and the
  question prompts. Uses `stream: true`
  end to end — the browser's `<audio>` element hits `/api/speak` and starts
  playing as Revolab produces audio (measured ~0.5s to first byte vs ~1.2s
  buffered, against the real API).
- Recording auto-stops on silence (client-side RMS detection over the mic
  stream) instead of requiring a manual tap.

## Run it locally

```bash
cp .env.example .env        # put your REVOLAB_API_KEY in it
uv sync
uv run uvicorn app.main:app --port 8123
```

Open http://localhost:8123 and allow microphone access.

Or with Docker:

```bash
docker build -t residuals .
docker run -p 7860:7860 -e REVOLAB_API_KEY=rvl_live_... residuals
```

## Host it free (Render)

1. Sign in to https://render.com with GitHub (free plan, no card).
2. **New → Blueprint**, pick this repo and the `simple-web-app` branch. It
   reads `render.yaml` and asks for `REVOLAB_API_KEY`; paste it there.
3. Wait for the first build (~3 min). Your URL is `https://residuals-xxxx.onrender.com`.

A free Render service sleeps after 15 minutes with no visits and takes about
a minute to wake. To keep it always up, add a free uptime monitor (for
example UptimeRobot) that requests `/api/health` every 5 minutes. One
always-on service fits in Render's 750 free hours a month.

The same `Dockerfile` also runs as a Hugging Face Docker Space (the YAML
header at the top of this README is its config), but those now need HF PRO.

## Environment

| Variable | Needed | What |
|---|---|---|
| `REVOLAB_API_KEY` | yes | Revolab STT + TTS |
| `VLLM_BASE_URL` | no | OpenAI-compatible LLM (no `/v1`). Unset = rule-based scoring, no model answers |
| `VLLM_MODEL` | no | Model name for that endpoint (default `Qwen/Qwen3-8B`) |
| `HISTORY_DB` | no | SQLite path for history (default `data/speakup.db`) |

## Project layout

- `app/main.py`: FastAPI routes and the static page
- `app/revolab_client.py`: Revolab `/v1/stt`, `/v1/tts` (streaming), `/v1/voices`
- `app/analytics.py`: pace, fillers, pauses, clarity
- `app/rules.py`: rule-based content score and named-technique detection (EN + BM)
- `app/content_scoring.py`, `app/rhetoric_analysis.py`, `app/conversation.py`: optional LLM versions, falling back to the rules
- `app/leader_style.py`: the world-leader techniques
- `app/topics.py`, `app/prompts.py`: question banks
- `app/history.py`: per-browser SQLite history
- `app/static/`: the page (`index.html`, `app.css`, `bm-content.js`)

Submission for the Revolites Hackathon 2026, Team Residuals.
