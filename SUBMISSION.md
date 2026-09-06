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
| ~10-slide PDF deck | ✅ `deck/Revolites-Hackathon-SpeakUp-Deck.pdf` — 10 slides, bilingual Toastmasters-club story, real product screenshots |
| **Screen recording** | ❌ **TODO — needs your voice** |
| **Team name** | ❌ **TODO — deck/email say "Team SpeakUp"** |
| Email to all 4 recipients | ❌ TODO |

## Recording script (~3 min) — lead with the flagship

1. **Home page** (10s) — say the one-liner: *"SpeakUp is a Toastmasters-style speaking club, in BM and English — learn the words, then argue a live topic with three AI Malaysians. Every turn is measured, not guessed."*
2. **Speaking room** (~2:15) — open the discussion room (Bahasa Malaysia is already the default). Show the **topik perbincangan** card and the four-person roster, start the session, let **Aiman open in Malay**, then reply in BM defending your option. Show Wei Ling and Ravi answering **in different voices** and pushing back — all in Malay. Jump in once more, then hit **End session & get report** — the room hands you the **speaking report**: a CEFR-style level split into **Bahasa vs Penyertaan** (language quality vs participation), every turn you spoke in a measured table — your own Malay words — and **"How to improve"** notes naming exactly what to fix, with a one-tap drill button.
3. **Supporting drills** (~45s) — back on the practice page: answer one question out loud, deliberately including an "umm" and a long pause. Show the analysis: the **speech timeline** with the hesitation gap drawn, and the **pace bar** against the 110–160 wpm band — and the **Replay** button playing your own recording back. Then the home **progress card** (sits right under the discussion room) — your level trajectory, day streak, daily goal, and the **focus-area line** that names your weakest skill with a one-tap drill.
4. **Belajar BM** (~20s, optional if tight on time) — open the BM lesson: click two vocabulary rows so the Malaysian voice pronounces them, run one quiz match, then show the Latihan Lisan targets. Mention the discussion topics mirror these same themes — learn the words, then discuss them live.
5. **Close** (10s) — mention BM and English are equal citizens: same rooms, same voices, same metrics, and the language you speak is auto-detected — which powers the code-switching drill.

Recording tips: use a headset (avoids echo cancelling your own voice), quiet room, and start **both** processes (server on 8123 + `python -m app.live_agent dev`) before recording so there's no dead air. Do one full test run first — Revolab calls now retry transient upstream failures automatically, but verify the room connects and the report renders before you hit record.

## Run instructions (paste into the email)

```bash
cd hackathon-revolab-final
uv sync
cp .env.example .env      # fill in REVOLAB_API_KEY + LIVEKIT_* creds

# terminal 1 — API + web app
uv run uvicorn app.main:app --host 0.0.0.0 --port 8123

# terminal 2 — live voice agent worker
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
**One-line description:** SpeakUp is a Toastmasters-style speaking club in BM and English — live group discussions with three AI Malaysians, every turn measured by Revolab STT + TTS.

**What it does**

The hardest part of learning a language isn't vocabulary — it's having someone to actually talk to. Toastmasters proved people will pay dues and give up a Tuesday evening to practise speaking; in Malaysia those clubs are English-only, and for BM — the language everyone is examined in — nothing exists. SpeakUp is the club you can open at 2am, in either language. It puts three people in the room with you: Aiman, Wei Ling and Ravi each defend a different position in their own Revolab voice, react to what you actually said, and push back — a live group discussion that runs as a continuous voice call, not push-to-talk. End the session and you get a speaking report: a CEFR-style level split into Bahasa (language quality) and Penyertaan (participation), every turn you spoke in a measured table, and specific "how to improve" notes with a one-tap drill for your weakest skill.

Every turn is transcribed with Revolab STT and measured, not guessed at: words per minute against the 110–160 comfortable band, filler-word count, transcription clarity, and hesitation pauses recovered from diarization timestamps and drawn on a timeline so you can see exactly where you froze. It all rolls into one trajectory on the home page.

Before the room, there's **Belajar BM** — a full lesson module: themed vocabulary and phrases you can click to hear spoken in a Malaysian Revolab voice, a matching quiz, then Latihan Lisan, speaking practice that transcribes your answer and checks which of the taught phrases you actually used. The discussion topics mirror those same themes, so the journey is one loop: learn the words, then discuss them live. It also runs in English, auto-detects which language you actually answered in — which powers a code-switching drill where the examiner alternates languages and we check whether you followed.

**Revolab usage**

- STT: `aisyah-1.0-pro` in Bahasa Malaysia and English, diarization on for pause detection, language auto-detected
- TTS: `nada-1.0-pro`, four distinct voices, streaming (~0.49s TTFB vs ~1.24s buffered)
- Real-time transport is LiveKit with custom Revolab STT/TTS plugins — no RevoCall, nothing forked from an internal repo.

**Attached / links**

- Deck: `Revolites-Hackathon-SpeakUp-Deck.pdf`
- Screen recording: [LINK]
- Source + run instructions: [LINK]

Thanks,
Aisyah

---
