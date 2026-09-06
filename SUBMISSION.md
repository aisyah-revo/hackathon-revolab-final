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

## Demo script (~3 min recording) — lead with the flagship

**Before you hit record (checklist)**
- All three processes up: vLLM (:8850), app (:8123), agent worker (`uv run python -m app.live_agent dev`)
- Headset on, quiet room (headset avoids echo-cancel eating your voice)
- **Private/incognito window** — onboarding only shows once per browser
- Pre-warm **both** world-leader presets once each (first fetch ~30–45s, then instant)
- Use **`/live.html?topic=3`** (Kesihatan) so you can prepare your BM answer — no surprise topic
- Demo DB is empty → home shows the fresh "New here?" baseline hint
- One full silent test run first: room connects, opener plays, report renders

**The script** — SAY lines are verbatim; feel free to deliver in BM/English mix.

| # | Time | DO | SAY |
|---|------|----|-----|
| 1 | 0:00–0:15 | Incognito window → app opens on **onboarding**. Pick *Bahasa Malaysia* → pick *"Cut down filler words."* Lands on home, drill highlighted "Recommended for you". | *"This is Residuals — a Toastmasters-style speaking club, in BM and English. Two questions and it already knows where to start you."* |
| 2 | 0:15–0:40 | Point at the featured card: **The Podium** — Ahmad, Wei Ling, Ravi, You. Click **Join the meeting**. The **pre-meeting brief** shows tonight's agenda + your Table Topic (Kesihatan). | *"The flagship: a live club meeting that fits in your browser. Ahmad hosts — and the room argues back. Every word I say is measured by Revolab STT."* |
| 3 | 0:40–2:20 | **The meeting** (BM): Ahmad opens instantly (pre-generated, never hangs) and reads the topic. **Speak pass 1 in BM** (~15s). Ahmad bridges. **Speak pass 2** — then **Wei Ling counters your actual point** (new voice). Answer her. **Ravi presses your weakest link** (third voice). Close. Ahmad wraps; the **meeting report lands instantly**. Scroll it: band + **Pengucapan/Kandungan**, pace vs the 110–160 band, filler + pause counts, every pass in a table — your own words — "Before the next meeting" notes. | While it plays: *"Three different Revolab voices. Wei Ling just argued the other side of MY point — she's reacting to what I actually said. Ravi presses the weakest part."* On the report: *"This never waits on the AI — pace, pauses, fillers: all measured from Revolab STT's own timestamps. The hatched gaps are real hesitations."* |
| 4 | 2:20–2:40 | Back to **Practice** (free drill). Answer out loud with a deliberate *"umm…"* and a 2-second pause. Show: **timeline with the hatched hesitation gap**, **pace bar**, **Replay** (your own voice). Tap **Critique my answer** → named techniques + a **model answer**. | *"Every drill is the same deal — my own voice through STT, measured, with a model answer to compare against."* |
| 5 | 2:40–3:00 | **Learn from a world leader** → Obama (pre-warmed, instant). Show measured delivery + technique cards with verbatim quotes. Home **progress card**: trajectory, focus line. | *"And the same ruler measures Obama — techniques with his actual words — versus me. Toastmasters charges dues and runs on a schedule; this room opens at 2am, in BM — the language every Malaysian is examined in. That's the business."* |

**Close (last 5s, over the home page):** *"BM and English, equal citizens — same room, same voices, same metrics. Every surface is your spoken voice. That's Residuals."*

### Live-walkthrough variant (if presenting in person)

Same beats, but interactively — invite the judge to pick:
- Let them choose the **onboarding answers** → show the recommendation follows
- Let them pick the **language pill** and the **topic** (bookmark `?topic=` for all four)
- Take **one question from the floor** and answer it as a live pass — the room handles it
- Q&A ammo, one line each:
  - *Feasibility:* "It runs on one machine — FastAPI, a local vLLM for the brains, LiveKit with hand-written Revolab STT/TTS plugins. No RevoCall. Everything fails soft: if the LLM dies, the meeting still runs and every number still comes from Revolab STT."
  - *Alignment:* "Revolab is the whole product: STT measures every pass — diarization timestamps give the pauses — and TTS gives each club member their own voice, streamed."
  - *Impact:* "Toastmasters proved people pay for rooms to practise in; in Malaysia those clubs are English-only. BM — the language everyone is examined in — has nothing. This is that room, on demand."
  - *UX:* "Onboarding tells you where to start; the room talks with you, not at you; the report lands instantly and names the one thing to fix, with a drill one tap away."

Recording gotchas: the opener is pre-generated so it always plays; if the GPU is busy the reply lag is ~1s — natural, not broken. Never show the world-leader preset cold (always pre-warm both). If you flub a pass in BM, just keep going — short passes mean the host invites a closing line instead of ending (the discussion ends on how much you've said, not a fixed count).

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
