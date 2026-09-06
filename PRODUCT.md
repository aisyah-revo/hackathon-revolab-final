# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Malaysians who need to speak well in **either or both of the country's languages** — SPM and MUET candidates (BM oral work; MUET's speaking paper), graduates facing civil-service interviews conducted in BM, and professionals who present in BM or English. Primary named persona: a solo learner practising alone at home, most often in the evening, on a laptop.

The specific job the flagship surface solves: **a real speaking-club meeting is structurally impossible to rehearse alone** — you need a host to run the agenda, and a room that argues back instead of letting you off the hook. Toastmasters proved people will pay dues and give up a Tuesday evening for exactly this; Residuals makes it a room you can open at 2am, in BM or English.

## Product Purpose

Residuals is a **speaking coach, not a language-lesson app** — a Toastmasters-style speaking club on demand, in both of Malaysia's languages. It has the club's real ingredients — Latihan (solo speech drills), The Podium (a live club meeting: a Toastmaster of the Evening, a Table Topic, a discussion), and Laporan (an evaluation after every pass: pace, fillers, hesitation pauses, clarity, content) — without the scheduling. The flagship mode is a live room discussion: Ahmad opens the meeting and hands you tonight's Table Topic, you speak in passes, and the room argues back — Wei Ling counters your point, Ravi presses your weakest link — each reacting to what you actually said. When you finish, the meeting report publishes instantly with every count and the full evaluation, all grounded in what Revolab STT actually measured.

Success = a learner walks away from a meeting with a specific, evidenced thing to fix next time (not a vague "good job"), and comes back for the next meeting.

## Positioning

Existing speaking-practice tools (ELSA, Speak, Pingo-style apps) are 1-on-1 tutor bots; Toastmasters clubs are English-only in Malaysia and scheduled. Residuals' mechanism a neighboring product can't casually copy: **one live voice session that runs a real club meeting as a discussion** — a host who opens and bridges, and two role players (Ah-Counter, Evaluator) who argue back at you mid-meeting, each grounded in what you actually said — each with a separate Revolab voice, a separate role, and their own turn in the meeting, built by wrapping Revolab STT/TTS as custom LiveKit plugins and rotating the TTS voice per role. Delivery feedback is grounded in real signal, not vibes: hesitation pauses are recovered from Revolab STT's diarization timestamps and drawn on an actual timeline, not asserted from a prompt; content is scored cumulatively across every pass of the same Table Topic, the way a real Evaluator listens. And it is genuinely bilingual — BM and English are first-class in the same room, not a settings flag bolted on.

## Operating Context

- Built and submitted for the internal **Revolites Hackathon 2026** (Revolab Sdn Bhd) — solo entry, deadline 6 Sep 2026 11:59pm MYT. Judged on business impact, technical feasibility, user experience, and alignment to objective.
- One identity, one loop: solo speech drills (`/?mode=practice`, plus Mock Interview, the Malay signposting drill, and "Learn from a world leader" — pick Barack Obama or Tun Dr Mahathir Mohamad, hear their measured delivery and an LLM's named-technique read of their structure, then answer a random Table Topic yourself and get a them-vs-you comparison on both delivery and structure), The Podium (`/live.html`), and the report/trajectory that closes the loop. Every surface is the user's own spoken voice, measured by Revolab STT — no vocabulary flashcards or click-through quizzes.
- **Onboarding is the front door**, not a card embedded in the home page: a 2-step wizard — language first ("Which language do you want to practice in?"), then goal ("What do you want to improve?": cut filler words, structure your sentences, handle interview questions) — is the first thing a new visitor sees. Answering both lands on home with the matching drill highlighted ("Recommended for you") and the right language pre-set, rather than launching straight into a recording. "Structure your sentences" adapts to the chosen language: the Malay signposting drill in BM, "learn from a world leader" in English. Cached per browser via `localStorage` (never by server-side history — that would hide onboarding for every visitor once anyone had used the app) so a returning visitor lands straight on home; a deep link (`?mode=...`) always bypasses it.
- Sessions run live with no login, but every scored pass persists to SQLite (`app/history.py`) and draws the trajectory on the home page — there is no account system yet, history is per-browser-installation.
- Runs locally for the demo: FastAPI app + a local vLLM (own GPU) + a separate LiveKit agent worker process, all three must be running.
- Must be demoed as a **working product**, not a mockup, and requires a mandatory screen recording of a real session.

## Capabilities and Constraints

- **Revolab STT** (`aisyah-1.0-pro`, diarization on) and **Revolab TTS** (`nada-1.0-pro`, 4 distinct voices) are the only STT/TTS in the product — required by the hackathon brief, RevoCall is explicitly forbidden.
- Real-time transport is **LiveKit** with hand-written STT/TTS plugin wrappers (Revolab has no native LiveKit integration).
- The club's brain (hosting, bridges, role reports) and content/argument scoring call a **locally hosted vLLM** (`Qwen/Qwen3-8B`, own GPU, `--reasoning-parser qwen3` keeps `<think>` out of anything spoken or scored); everything fails soft to deterministic scoring if that endpoint is unreachable, so the app must never hard-fail without it — the meeting still runs and every measurement still comes from Revolab STT.
- Delivery analytics are fully deterministic and evidence-based: words-per-minute against a 110–160 wpm reference band, filler-word count, STT confidence as a clarity percentage, and pause count/duration from segment gaps ≥1.2s.
- Content is scored **cumulatively**: each pass of a Table Topic is judged against everything spoken so far, not the fragment alone — an opening pass legitimately has no example or close yet, and shouldn't be under-credited for it.
- Auto-detects spoken language (English / Bahasa Malaysia) from STT output; used to keep feedback text in the right language.
- Language selection locks once a meeting starts, to avoid corrupting an in-progress transcript/analysis.
- CEFR-style level estimates (A1–C1, split **Pengucapan** / **Kandungan** — delivery vs content) are explicitly labeled as an estimate, not an official exam-board mark — this distinction must never be blurred in copy.
- The host's opener is pre-generated and cached (text + audio) for every topic and language at server startup, so a meeting always opens with the host's voice even if the LLM or TTS is down at that moment; live generation remains the fallback. The on-screen meeting report publishes the instant the meeting ends, independent of LLM latency (which is variable under shared-GPU contention) — nothing user-visible on screen ever waits on the LLM.
- "Learn from a world leader" only offers two fixed, hand-picked presets (never an arbitrary link — a live demo shouldn't depend on whatever gets pasted in), caps the analyzed clip at 120s, and never stores or serves the original audio/video — it's downloaded to a temp file, transcribed by Revolab STT, and discarded before the response returns. Only the derived transcript and numbers persist, the same fair-use posture a written speech review takes. Each preset is analyzed once per server process and cached.
- The structural/rhetorical read (named techniques like rule of three, anaphora, concession-then-rebuttal) is an LLM judgment call, same posture as content scoring — every technique's quoted evidence is checked verbatim against the real transcript before it reaches the UI, so a hallucinated quote can never stand in as "evidence."
- Every report (Latihan, the world-leader mimic report, The Podium's meeting report) can show a **model answer** to the exact question just asked — a concrete example, not generic advice, structured with PREP or STAR — on request only (a button, never computed eagerly), so it never adds latency to seeing your own delivery numbers. Latihan and The Podium pair it with a **structural critique** (named techniques you used, plus the single biggest gap) — the same read the world-leader feature runs, now on the learner's own speech, not just a preset leader's.

## Brand Commitments

- Product name: **Residuals**.
- **Coach Maya** (warm, patient, genuinely helpful) is the lead — and only — coaching persona across every solo drill; there is no persona picker. (Mr. Rahman, a deliberately condescending alternate tone, still exists in `app/prompts.py` but isn't offered in the UI.)
- The club's three roles have fixed characters that must be preserved across any redesign: **Ahmad** — Toastmaster of the Evening, a warm, polished emcee who opens the meeting and hands the floor over; **Wei Ling** — Ah-Counter, sharp and playful, argues the other side of your point to pull more speech out of you; **Ravi** — Evaluator, plays devil's advocate on your weakest link. Their counts and evaluation appear in the meeting report, never read aloud. The human user is always tonight's Table Topics speaker.
- **Bilingual by design**: BM and English are equal citizens — same rooms, same voices, same metrics. Positioning copy must never frame English (or BM) as an afterthought.
- Entrant: Aisyah Razak (aisyah.razak@revolab.ai), solo.

## Evidence on Hand

- Working local demo (FastAPI app on port 8123 + local vLLM on 8850 + LiveKit agent worker), verified end-to-end via Playwright: home → practice drill → analysis report, and a real meeting at The Podium with real Malay TTS speech fed in as the fake microphone, transcribed by Revolab STT, scored, and reported on by all three roles.
- Real captured API payloads (transcript + diarized segments, and a genuine two-pass meeting report — band B2, delivery 100, content 58) used to verify the hesitation-timeline visualization and the meeting report, not synthetic mock data.
- Slide deck: `deck/Revolites-Hackathon-Residuals-Deck.pdf`.
- No user testimonials, case studies, or usage data exist yet — do not fabricate any.

## Product Principles

1. **Evidence over vibes.** Every metric shown (pace, pauses, clarity, filler count, content) must trace to a real signal from Revolab STT, never an invented or purely LLM-asserted number.
2. **Speech only.** Every surface is built around the user's own spoken voice, transcribed and scored by Revolab STT. A feature that doesn't put the user's voice through STT — a vocabulary flashcard, a click-based quiz — doesn't belong in the product, no matter how useful it might be as language content; that's a different app.
3. **The club is the hero, not the chrome.** The Podium is the one thing a learner cannot get anywhere else, at 2am, in either language; every surface should make that the obvious first thing to try.
4. **Honest about estimates.** Level scores and AI feedback are framed as estimates/practice aids, never as official exam results.
5. **Roles stay sharp.** Ahmad/Wei Ling/Ravi at The Podium keep their distinct characters — do not homogenize them for politeness. Coach Maya leads every solo drill; her tone should stay warm and specific, not generic.
6. **Never hard-fail on the optional LLM.** Content scoring, hosting, and bridges must degrade gracefully to deterministic behavior — the meeting keeps running and the report keeps being real either way.

## Accessibility & Inclusion

Bilingual by requirement (English / Bahasa Malaysia), including UI copy and TTS feedback in the correct language. No other accessibility standard has been explicitly required yet.
