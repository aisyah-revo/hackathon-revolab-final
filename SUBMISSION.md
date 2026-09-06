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
| **Screen recording** | ❌ **TODO — needs your voice** |
| **Team name** | ❌ **TODO — deck/email say "Team Residuals"** |
| Email to all 4 recipients | ❌ TODO |

## Recording script (~3 min) — lead with the flagship

1. **Onboarding → home** (15s) — say the one-liner: *"Residuals is a Toastmasters-style speaking club, in BM and English — drill your delivery, then stand up at The Podium in front of three AI Malaysians. Every pass is measured, not guessed."* Clear localStorage (or use a private window) so onboarding shows fresh: pick a language, pick a goal (e.g. "Cut down filler words") — it lands on home with that drill highlighted "Recommended for you."
2. **The Podium** (~2:15) — open the club room (Bahasa Malaysia is already the default). Show the **pre-meeting brief** — tonight's agenda and your Table Topic — then start the meeting. Let **Ahmad open in Malay** and read out your Table Topic, then take the floor and speak in BM. This is a **discussion, not a solo**: after your second pass **Wei Ling argues against your point** and after your third **Ravi presses your weakest link** — answer them, defend your case (two clearly different Revolab voices, both reacting to your actual words). Finish your last pass (or hit **End meeting & get report**) and the **meeting report** lands instantly: a CEFR-style level split into **Pengucapan vs Kandungan** (delivery vs content), every pass you spoke in a measured table — your own Malay words — and **"Before the next meeting"** notes naming exactly what to fix, with a one-tap drill button.
3. **Supporting drills** (~40s) — back on the practice page: answer one question out loud, deliberately including an "umm" and a long pause. Show the analysis: the **speech timeline** with the hesitation gap drawn, and the **pace bar** against the 110–160 wpm band — and the **Replay** button playing your own recording back. Then run the **signposting drill**: a Malay opinion question, answered live, checked against whether you used "pada pendapat saya", "sebagai contoh" and the like.
4. **Learn from a world leader** (~40s) — click **Barack Obama** (pre-warmed, so it's instant) and show his measured pace/pauses/fillers plus the **structure card** naming real techniques ("rule of three", "concession-then-rebuttal") each with the actual quote. Answer the random topic it gives you, then show the **them-vs-you** table and the structural takeaway ("Obama used X that you didn't reach for"). Then the home **progress card** (sits right under The Podium) — your level trajectory, day streak, daily goal, and the **focus-area line** that names your weakest skill with a one-tap drill.
5. **Close** (10s) — mention BM and English are equal citizens: same club, same voices, same metrics, and the language you speak is auto-detected. Every surface is your own spoken voice, never a tap or a click.

Recording tips: use a headset (avoids echo cancelling your own voice), quiet room, and start **all three** processes (vLLM on 8850, server on 8123, `python -m app.live_agent dev`) before recording so there's no dead air. Do one full test run first — Revolab calls now retry transient upstream failures automatically, but verify the room connects and the report renders before you hit record. If the GPU is under contention from other tenants, the spoken role reports may lag a few seconds — that's fine, the on-screen meeting report appears the instant you end the meeting regardless. Before recording, click **both** world-leader presets once each so their analysis is cached — the first fetch per leader takes ~30-45s (a real download + STT + LLM call), the second is instant. Also clear the browser's localStorage (or record in a private/incognito window) right before hitting record — onboarding only shows once per browser, so if you've clicked through it during testing it won't appear again unless you clear that flag.

## Run instructions (paste into the email)

```bash
cd hackathon-revolab-final
uv sync
cp .env.example .env      # fill in REVOLAB_API_KEY + LIVEKIT_* creds

# terminal 1 — local vLLM (the club's brain)
CUDA_VISIBLE_DEVICES=1 HF_HOME=/mnt/data/shared/hf vllm serve Qwen/Qwen3-8B \
  --served-model-name Qwen/Qwen3-8B --port 8850 \
  --gpu-memory-utilization 0.6 --max-model-len 8192 --reasoning-parser qwen3

# terminal 2 — API + web app
uv run uvicorn app.main:app --host 0.0.0.0 --port 8123

# terminal 3 — club-meeting voice agent worker
uv run python -m app.live_agent dev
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

The hardest part of improving your speaking isn't more content to read — it's having a room to actually stand up and speak in. Toastmasters proved people will pay dues and give up a Tuesday evening to practise speaking; in Malaysia those clubs are English-only, and for BM — the language everyone is examined in — nothing exists. Residuals is the club you can open at 2am, in either language. Ahmad opens the meeting as Toastmaster of the Evening, reads your Table Topic, and hands you the floor — you speak in passes, with him bridging in between, over a continuous voice call, not push-to-talk. And it's a discussion, not a solo: Wei Ling argues against your point and Ravi presses the weakest link in your case — each reacting to what you actually said, in their own Revolab voice — pulling more speech out of you the way a real club room does. End the meeting and the report lands instantly: a CEFR-style level split into Pengucapan (delivery) and Kandungan (content), every count (filler words, pauses, pace against the 110–160 band, clarity), every pass you spoke in a measured table, and specific "before the next meeting" notes with a one-tap drill for your weakest skill.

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
