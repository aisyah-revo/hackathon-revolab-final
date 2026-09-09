# Submission checklist — Revolites Hackathon 2026

**Deadline: Sunday 6 Sep 2026, 11:59pm MYT**

## Status

| Item | Status |
|---|---|
| Working demo (not a mockup) | ✅ Done — runs locally, verified end-to-end |
| Uses Revolab STT | ✅ `aisyah-1.0-pro`, BM + English |
| Uses Revolab TTS | ✅ `nada-1.0-pro`, 4 distinct voices |
| No RevoCall | ✅ LiveKit + custom Revolab plugins |
| No forked internal codebase | ✅ Written from scratch |
| ~10-slide PDF deck | ✅ `deck/Revolites-Hackathon-Residuals-Deck.pdf` — 10 slides, bilingual Toastmasters-club story, real product screenshots |
| **Screen recording** | ✅ **Draft rendered: `Residuals-Demo.mp4`** (3:27, AI-produced — see `tools/video/`). The "learner" voice in the meeting is real Malay TTS fed through the mic (a genuine STT session); re-record with your own voice via the same pipeline if preferred |
| **Team name** | ❌ **TODO — deck/email say "Team Residuals"** |
| Email to all 4 recipients | ❌ TODO |

## Demo script (~3 min recording) — plain-English version

**Before you record — checklist**
1. Make sure all three programs are running (vLLM on 8850, the web app on 8123, and the meeting agent: `uv run python -m app.live_agent dev`).
2. Wear a headset and record in a quiet room.
3. Open a **private/incognito browser window** — this makes the welcome screen appear fresh.
4. Click **both** world-leader buttons (Obama and Mahathir) once before recording. The first click takes ~40 seconds; after that they load instantly.
5. Use `/live.html?topic=3` for the club room — it locks the topic to Health, so you can prepare your Malay answer in advance.
6. Do one full practice run before recording.

**Part 1 — Onboarding (0:00–0:15)**
DO: The app opens on a welcome screen with two questions. Choose "Bahasa Malaysia", then "Cut down filler words". You land on the home page with that drill highlighted as "Recommended for you".
SAY: *"This is Residuals — a speaking club like Toastmasters, in both Malay and English. It asks two questions, and it already knows where you should start."*

**Part 2 — Enter the club room (0:15–0:40)**
DO: Point at the big card called "The Podium" — it shows Ahmad, Wei Ling, Ravi, and You. Click "Join the meeting". A short briefing card appears with tonight's agenda and your Table Topic.
SAY: *"This is the main feature — a live club meeting inside your browser. Ahmad is the host, and the room argues back at you. Every word I say is measured by Revolab's speech recognition."*

**Part 3 — The live meeting (0:40–2:20) — the most important part**
DO:
1. Ahmad opens the meeting immediately (his opening line is pre-generated, so it never fails) and reads the topic in Malay.
2. Speak in Malay for ~15 seconds (first pass), then stop. Ahmad bridges and invites you to continue.
3. Speak again in Malay (second pass). When you stop, **Wei Ling speaks in a different female voice** — she disagrees with your point and dares you to defend it.
4. Answer her in Malay (third pass). Then **Ravi speaks in a third voice** — he attacks the weakest part of your argument.
5. Give a short closing line in Malay. Ahmad thanks you and the **meeting report appears instantly**.
6. Scroll the report slowly: level estimate, Delivery/Content bars, pace vs the 110–160 healthy range, filler words, pauses, a table of every pass (your own words), and "Before the next meeting" notes.

SAY while they speak: *"Notice three completely different voices. Wei Ling just argued against MY point — she reacted to what I actually said. Ravi is pressing the weakest part of my argument."*
SAY on the report: *"This report never waits for the AI. Every number comes from Revolab speech recognition. The shaded gaps on the timeline are my real hesitations."*

**Part 4 — Solo practice drill (2:20–2:40)**
DO: Go back to Practice. Answer one question out loud with a deliberate "umm" and a two-second pause. Show the timeline gap, the pace bar, and Replay (your own voice). Click "Critique my answer" for feedback plus a model answer.
SAY: *"Every drill works the same way — my own voice, measured, with a model answer to compare against."*

**Part 5 — World leader + close (2:40–3:00)**
DO: Open "Learn from a world leader", click Obama (pre-warmed). Show his measured delivery and technique cards with real quotes. Then show the home progress card.
SAY: *"The same ruler measures Obama and me. Toastmasters charges fees and meets on a fixed schedule; this room opens at 2 a.m., in Malay — the language every Malaysian student is examined in. That is the business opportunity."*
FINAL LINE: *"Malay and English are equal here — same room, same voices, same measurements. Everything you saw was my real spoken voice. That is Residuals."*

**If you present live instead:** same steps, but let the judges pick the onboarding answers, the language, and the topic — and take one audience question as a live speaking pass. Short Q&A answers:
- Feasibility: *"It runs on one machine. If the AI part fails, the meeting still runs and every number still comes from Revolab speech recognition."*
- Revolab usage: *"Revolab is the whole product — speech recognition measures every pass and finds the pauses; text-to-speech gives each club member their own voice."*
- Impact: *"Anyone who must speak well in Malay or English — students, graduates facing interviews, working adults. Malay-speaking practice rooms basically do not exist."*
- UX: *"It tells you where to start, the room talks with you, and the report appears instantly and names exactly what to fix next."*

Gotchas: never show a world leader cold (always pre-warm); if you make a mistake in Malay just keep talking — the meeting ends based on how much you have spoken, not a fixed number of turns; always use a private window.

## Run instructions (paste into the email)

```bash
cd hackathon-revolab-final
uv sync
cp .env.example .env      # fill in REVOLAB_API_KEY + LIVEKIT_* creds

# terminal 1 — local vLLM (the club's brain)
CUDA_VISIBLE_DEVICES=1 HF_HOME=/mnt/data/shared/hf vllm serve Qwen/Qwen3-8B \
  --served-model-name Qwen/Qwen3-8B --port 8850 \
  --gpu-memory-utilization 0.14 --max-model-len 8192 --reasoning-parser qwen3
# 0.14 × H200 141GB ≈ 20GB (weights 16.4G + KV cache 2.7G); bump to 0.6 if serving on a quiet GPU

# terminal 2 — API + web app
uv run uvicorn app.main:app --host 0.0.0.0 --port 8123

# terminal 3 — club-meeting voice agent worker
# CUDA_VISIBLE_DEVICES= : this process never does local GPU work (STT/TTS/LLM
# are all remote HTTP calls); on a shared multi-GPU box, letting it see the
# GPUs makes PyAV probe for an NVDEC hardware decoder on import, which can
# hard-crash the process a few seconds after a room connects. Harmless on any
# machine, required on a contended one.
CUDA_VISIBLE_DEVICES= uv run python -m app.live_agent dev
```

Open http://localhost:8123 — allow microphone access.

## Email draft

**To:** the hackathon judges
**Subject:** `Revolites Hackathon - [TEAM NAME]`

---

Hi all,

Submitting my entry for the Revolites Hackathon 2026.

**Team name:** [TEAM NAME]
**Members:** Aisyah Razak (solo) — aisyah.razak@revolab.ai
**One-line description:** Residuals is a Toastmasters-style speaking club in BM and English — a live club-night meeting with three AI Malaysians, every pass measured by Revolab STT + TTS.

**What it does**

The hardest part of improving your speaking isn't more content to read — it's having a room to actually stand up and speak in. Toastmasters proved people will pay dues and give up a Tuesday evening to practise speaking; in Malaysia those clubs are English-only, and for BM — the language everyone is examined in — nothing exists. Residuals is the club you can open at 2am, in either language. Ahmad opens the meeting as Toastmaster of the Evening, reads your Table Topic, and hands you the floor — you speak in passes, with him bridging in between, over a continuous voice call, not push-to-talk. And it's a discussion, not a solo: Wei Ling argues against your point and Ravi presses the weakest link in your case — each reacting to what you actually said, in their own Revolab voice — pulling more speech out of you the way a real club room does. The room is working a checklist while you speak: the five beats of a complete Table Topics answer (position, reason, example, an answer to the challenge, a close), ticking off on screen as you land them, with whichever panellist has the floor pushing for whatever is still missing. The meeting ends when your speech is actually complete, not after a fixed number of turns. End it and the report lands instantly: a CEFR-style level split into Pengucapan (delivery) and Kandungan (content), every count (filler words, pauses, pace against the 110–160 band, clarity), every pass you spoke in a measured table, and specific "before the next meeting" notes with a one-tap drill for your weakest skill.

Every pass is transcribed with Revolab STT and measured, not guessed at: words per minute against the 110–160 comfortable band, filler-word count, transcription clarity, and hesitation pauses recovered from diarization timestamps and drawn on a timeline so you can see exactly where you froze. Content is judged cumulatively across the whole speech, the way a real Evaluator listens, and the on-screen report appears the instant the meeting ends — never blocked on the LLM. It all rolls into one trajectory on the home page.

Every surface is built the same way — your own spoken voice, put through Revolab STT: a Mock Interview drill, a Malay signposting drill that checks whether you actually used discourse phrases like "pada pendapat saya" or "sebagai contoh" while answering an impromptu opinion question, and "Learn from a world leader" — pick Barack Obama or Tun Dr Mahathir Mohamad, hear their pace/pauses/fillers measured on the exact same ruler as yours, plus a local-LLM read naming the real rhetorical techniques they used (rule of three, anaphora, concession-then-rebuttal), each backed by a verbatim quote — then answer a random topic yourself and get a them-vs-you comparison on both delivery and structure. No vocabulary flashcards, no click-through quizzes — if it doesn't put a voice through Revolab STT, it isn't in the product.

**Revolab usage**

- STT: `aisyah-1.0-pro` in Bahasa Malaysia and English, diarization on for pause detection, language auto-detected
- TTS: `nada-1.0-pro`, four distinct voices, streaming (~0.49s TTFB vs ~1.24s buffered)
- Real-time transport is LiveKit with custom Revolab STT/TTS plugins — no RevoCall, nothing forked from an internal repo.
- The club's brain (hosting, bridges, role reports) and content scoring run on a locally hosted vLLM (`Qwen/Qwen3-8B`, own GPU) — everything fails soft to deterministic scoring if it's down, so every measured number is always real regardless of the LLM.

**Attached / links**

- Deck: `Revolites-Hackathon-Residuals-Deck.pdf`
- Screen recording: [LINK]
- Source + run instructions: [LINK]

Thanks,
Aisyah

---
