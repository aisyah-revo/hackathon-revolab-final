# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Malaysians who need to speak well in **either or both of the country's languages** — SPM and MUET candidates (BM oral work; MUET's speaking paper), graduates facing civil-service interviews conducted in BM, and professionals who present in BM or English. Primary named persona: a solo learner practising alone at home, most often in the evening, on a laptop.

The specific job the flagship surface solves: **a live group discussion is structurally impossible to rehearse alone** — you need three other people, in character, arguing different positions. Toastmasters proved people will pay dues and give up a Tuesday evening for exactly this; SpeakUp makes it a room you can open at 2am, in BM or English.

## Product Purpose

SpeakUp is a **Toastmasters-style speaking club on demand, in both of Malaysia's languages**. It has the club's ingredients — impromptu topics (Latihan), a live discussion (Bualan), and an evaluation after every turn (Laporan: pace, fillers, hesitation pauses, clarity, content) — without the scheduling. The flagship mode is a live group discussion with three AI Malaysians who each defend their own option, react to what the learner says, and can be argued with in real time.

Success = a learner walks away from a session with a specific, evidenced thing to fix next time (not a vague "good job"), and comes back for the next meeting.

## Positioning

Existing speaking-practice tools (ELSA, Speak, Pingo-style apps) are 1-on-1 tutor bots; Toastmasters clubs are English-only in Malaysia and scheduled. SpeakUp's mechanism a neighboring product can't casually copy: **one live voice session hosting three distinct simulated candidates**, each with a separate Revolab voice, a separate assigned stance, and their own turn in the conversation — built by wrapping Revolab STT/TTS as custom LiveKit plugins and rotating the TTS voice per turn. Delivery feedback is grounded in real signal, not vibes: hesitation pauses are recovered from Revolab STT's diarization timestamps and drawn on an actual timeline, not asserted from a prompt. And it is genuinely bilingual — BM and English are first-class in the same room, not a settings flag bolted on.

## Operating Context

- Built and submitted for the internal **Revolites Hackathon 2026** (Revolab Sdn Bhd) — solo entry, deadline 6 Sep 2026 11:59pm MYT. Judged on business impact, technical feasibility, user experience, and alignment to objective.
- Four surfaces, one loop: Belajar BM lessons (`/bm.html`), solo practice (`/?mode=practice`), the live discussion room (`/live.html`), and the report/trajectory that closes the loop.
- Sessions run live with no login, but every scored turn persists to SQLite (`app/history.py`) and draws the trajectory on the home page — there is no account system yet, history is per-browser-installation.
- Runs locally for the demo: FastAPI app + a separate LiveKit agent worker process, both must be running.
- Must be demoed as a **working product**, not a mockup, and requires a mandatory screen recording of a real session.

## Capabilities and Constraints

- **Revolab STT** (`aisyah-1.0-pro`, diarization on) and **Revolab TTS** (`nada-1.0-pro`, 4 distinct voices) are the only STT/TTS in the product — required by the hackathon brief, RevoCall is explicitly forbidden.
- Real-time transport is **LiveKit** with hand-written STT/TTS plugin wrappers (Revolab has no native LiveKit integration).
- Content/argument scoring and follow-up question generation call a **local, optional LLM** (OpenAI-compatible vLLM endpoint); everything fails soft to deterministic scoring if that endpoint is unreachable, so the app must never hard-fail without it.
- Delivery analytics are fully deterministic and evidence-based: words-per-minute against a 110–160 wpm reference band, filler-word count, STT confidence as a clarity percentage, and pause count/duration from segment gaps ≥1.2s.
- Auto-detects spoken language (English / Bahasa Malaysia) from STT output; used to verify the code-switch drill and to keep feedback text in the right language.
- Language and persona selection lock once a session starts, to avoid corrupting an in-progress transcript/analysis.
- CEFR-style level estimates (A1–C1, split **Bahasa** / **Penyertaan** — language quality vs participation) are explicitly labeled as an estimate, not an official exam-board mark — this distinction must never be blurred in copy.

## Brand Commitments

- Product name: **SpeakUp**.
- Two coaching personas with fixed, deliberately opposite tones: **Coach Maya** (warm, patient, genuinely helpful) and **Mr. Rahman** (condescending, sarcastic, hard to impress) — the contrast is an intentional product feature, not a bug to soften.
- The discussion's simulated candidates have fixed characters that must be preserved across any redesign: **Aiman** (Option A, confident/structured), **Wei Ling** (Option B, collaborative), **Ravi** (Option C, devil's advocate). The human user is always Candidate D.
- **Bilingual by design**: BM and English are equal citizens — same rooms, same voices, same metrics. Positioning copy must never frame English (or BM) as an afterthought.
- Entrant: Aisyah Razak (aisyah.razak@revolab.ai), solo.

## Evidence on Hand

- Working local demo (FastAPI app on port 8123 + LiveKit agent worker), verified end-to-end via Playwright: home → mock interview → analysis report, and the live MUET Task 2 room with real 3-voice candidate rotation.
- Real captured API payloads (transcript + diarized segments) used to verify the hesitation-timeline visualization, not synthetic mock data.
- Slide deck: `deck/Revolites-Hackathon-SpeakUp-Deck.pdf`.
- No user testimonials, case studies, or usage data exist yet — do not fabricate any.

## Product Principles

1. **Evidence over vibes.** Every metric shown (pace, pauses, clarity, filler count) must trace to a real signal from Revolab STT, never an invented or purely LLM-asserted number.
2. **The club is the hero, not the chrome.** The live discussion is the one thing a learner cannot get anywhere else, at 2am, in either language; every surface should make that the obvious first thing to try.
3. **Honest about estimates.** Level scores and AI feedback are framed as estimates/practice aids, never as official exam results.
4. **Personas stay sharp.** Coach Maya and Mr. Rahman, and the three MUET candidates, keep their distinct, opposite characters — do not homogenize them for politeness.
5. **Never hard-fail on the optional LLM.** Content scoring and follow-ups must degrade gracefully to deterministic behavior.

## Accessibility & Inclusion

Bilingual by requirement (English / Bahasa Malaysia), including UI copy and TTS feedback in the correct language. No other accessibility standard has been explicitly required yet.
