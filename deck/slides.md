# SpeakUp — pitch deck content (BM-first story)

Grounded in what's actually built and verified in this repo. Per slide: on-slide
copy (keep it sparse), the visual to generate, and speaker notes (what you say).
Sized for the ~10-slide PDF requirement.

Positioning in one line: **SpeakUp — speak better Bahasa Malaysia. Learn the
words, then talk it out with three AI Malaysians. Measured like a coach.**

The wedge (do not lose it anywhere in the deck): *you can't practise a
conversation alone.* Multi-party live conversation in BM with measured feedback
is the thing no other app does — the others are 1-on-1 roleplay at best.

---

## Slide 1 — Title

**On-slide:**
- **SpeakUp** — *Speak better Bahasa Malaysia.*
- One-liner: Three AI Malaysians. One live discussion. Every turn measured.
- Revolites Hackathon 2026 · Aisyah Razak (solo)

**Visual:** The speaking-room roster as hero art — four circular avatars
(Aiman, Wei Ling, Ravi + You) around the berry orb.

**Speaker notes:** "Learning a language stops at vocabulary for most people in
Malaysia. The hard part — speaking it, out loud, to real people — has no
practice partner. So I built three of them."

---

## Slide 2 — The problem

**On-slide:**
- Every Malaysian learns BM for 11+ years. Most still can't *discuss* in it
  confidently — at school, at work, in interviews.
- Apps teach you to read and match words. None of them make you **hold a
  conversation**.
- The skill that's assessed — SPM lisan, presentations, interviews, work — is
  speaking. And you can't rehearse a conversation alone.

**Visual:** A vocabulary flashcard app screenshot fading into an empty chair
arrangement — "no one to talk to".

**Speaker notes:** "Duolingo-style apps optimise the easy 20%: vocabulary,
matching, listening. The assessed skill is holding a live conversation — coming
in at the right moment, responding to what was just said, defending a position.
There is no app for that, because there is no one to talk to."

---

## Slide 3 — The product: a live discussion room

**On-slide:**
- A continuous voice call in Bahasa Malaysia — not push-to-talk.
- **Aiman, Wei Ling and Ravi** each defend their own position, in three
  distinct Revolab voices.
- They respond to what *you* actually said — and push back.

**Visual:** Screenshot of the speaking room — the topik perbincangan card in
Malay, the four-person roster, the "Live" pill.

**Speaker notes:** "You hit start and get a real topic — in Malay: a situation,
a question, four positions. You defend one; Aiman, Wei Ling and Ravi defend the
others. Turn-taking is detected automatically; every turn you speak is
transcribed live with Revolab STT. It's a Malaysian-theme discussion — obesity,
smartphones, the environment — the kind you'd actually have."

**Demo cue:** this is the recording's minute 0:30–2:30.

---

## Slide 4 — The discussion ends like a coach's debrief

**On-slide:**
- **End session → speaking report.**
- CEFR-style level split into **Bahasa vs Penyertaan** — language quality vs
  participation, the two things that carry any discussion.
- Every turn you spoke, measured in a table: pace, fillers, pauses, clarity,
  content — with your own words.
- **"How to improve"** notes naming your exact weakness — with a one-tap drill.

**Visual:** Screenshot of the report — the level ring, Bahasa/Penyertaan bars,
the turn table with the Malay transcript visible.

**Speaker notes:** "The discussion isn't a toy that resets when you hang up.
You get a level estimate split the way a coach would mark it: your language
quality, and your participation. You see every turn with your own Malay words
in the table. And it always ends with the next move — 'you came in twice; a
good discussion means 4–5 entries', '6 filler words per turn — replace um with
a silent pause' — and a button that drops you into the drill for your weakest
skill."

---

## Slide 5 — Measured, not guessed

**On-slide:**
- Words per minute vs the **110–160 comfortable band**
- Filler-word count per turn
- Hesitation pauses **recovered from STT diarization timestamps**, drawn on a
  timeline
- Clarity from transcription confidence · content scored against the topic
- Replay your own recording; see exactly where you froze

**Visual:** The analysis view — timeline with the hesitation gap drawn, pace
bar against the band, replay button.

**Speaker notes:** "Nothing here is vibes. Diarization segment timestamps give
real pause lengths, transcription confidence gives clarity, word count over
duration gives pace. And you can replay your own recording against the
evidence — the audio and the numbers, side by side."

---

## Slide 6 — One engine, one loop

**On-slide — the journey as a cycle:**
1. **Belajar** — Belajar BM: themed vocabulary + phrases, click-to-hear in a
   Malaysian voice, matching quiz
2. **Latihan** — guided speaking that checks which taught phrases you actually
   *used*
3. **Bualan** — the live discussion room, on the **same themes you just
   learned**
4. **Laporan** — level, evidence, next step
5. **Ulang** — every attempt feeds one trajectory (streak, daily goal,
   focus-area drill)

Plus supporting drills: mock interview · free practice · code-switching
(examiner alternates EN/BM, we check you followed).

**Visual:** The home page screenshot — featured discussion room on top, drills
beneath, the progress card.

**Speaker notes:** "The loop is the product. The words you learn in the BM
lesson are the words the discussion uses — learn 'alam sekitar' vocabulary,
then argue about an environmental campaign, live, the same day. Everything
feeds one trajectory, and the home page always answers 'what do I do next?'."

---

## Slide 7 — How it works

**On-slide (architecture strip):**
```
Browser (vanilla JS) ── LiveKit ── Agent worker (livekit-agents)
     │                                  │  VAD → Revolab STT → vLLM → Revolab TTS
     └── REST: FastAPI ── analytics ── SQLite history
```
- Custom Revolab STT/TTS plugins for livekit-agents — written from scratch
- Report delivered over the LiveKit data channel at end-of-session
- No RevoCall. Nothing forked.

**Visual:** The diagram, styled like the app's notebook aesthetic.

**Speaker notes:** "The live path is LiveKit with custom Revolab plugins:
Silero VAD detects your turn, Revolab STT transcribes it, a local vLLM decides
the reply in-character, Revolab TTS speaks it — voice swapped per speaker so
you hear three distinct Malaysians. Ending the session sends a data message;
the worker computes the report from every measured turn, publishes it back
over the data channel so it renders instantly, and persists each turn."

---

## Slide 8 — Built on Revolab

**On-slide:**
- **STT: `aisyah-1.0-pro`** — every spoken turn, BM + English, diarization on
  (powers pause detection), language auto-detected
- **TTS: `nada-1.0-pro`** — 4 distinct voices, **streaming: ~0.49s TTFB vs
  ~1.24s buffered** — the difference between a conversation and a walkie-talkie
- Live transport: LiveKit + custom plugins (no RevoCall)

**Speaker notes:** "Revolab is in the critical path of both directions, and the
product is BM-first on purpose: a Malaysian voice-AI stack speaking,
transcribing and scoring Bahasa Malaysia natively is the differentiator versus
every global STT/TTS provider. The streaming number matters most — half a
second to first audio is what makes the discussion feel like people."

---

## Slide 9 — It's real

**On-slide:**
- Verified end-to-end: live call → spoken turn → transcribed → **report with
  the actual words in the table** → history persisted
- 60+ measured attempts in the local trajectory
- Automated browser verification across home, drills, BM module and the live
  room

**Visual:** The report screenshot again — or a gallery strip: home / speaking
room / report / BM lesson.

**Speaker notes:** "Nothing in the demo is mocked. The report is generated
live from speech through the real pipeline — that's why the transcript in the
table is the actual sentence that was spoken."

---

## Slide 10 — Close

**On-slide:**
- **Every learner deserves someone to rehearse with.**
- Market: SPM BM lisan students · professionals who present in BM · expats ·
  the wider Malay-speaking archipelago
- Next: more room types (SPM lisan, interviews, presentations), classroom mode,
  English track
- Team: Aisyah Razak — aisyah.razak@revolab.ai
- Try it: localhost:8123

**Speaker notes:** "Same engine, more rooms: SPM lisan, job interviews in BM,
presentation practice. But it starts here — the conversation you couldn't
practise, in the language we speak, with a coach that measures. Thank you."
