"""LiveKit Agents worker: a real-time, continuous-conversation version of the
Residuals coach, over Revolab STT/TTS (via app/revolab_livekit.py) and a local
vLLM as the conversational brain. Unlike the REST app (record -> analyze ->
reply), this is a live voice call: VAD (Silero) detects when you've stopped
talking, Revolab STT transcribes just that utterance, the LLM decides what to
say next (calling get_delivery_feedback to ground its coaching in real
numbers), and Revolab TTS speaks the reply back — while you can keep talking
naturally, turn after turn, without tapping anything.

Two agents live here:
- CoachAgent — one coach, one continuing voice conversation (practice mode).
- ClubAgent — the Toastmasters-style room simulation (The Podium): a host, a Table Topic the
  learner speaks to, and role reports (Ah-Counter, Evaluator) grounded in
  what Revolab STT actually measured during the speech.

Run with: uv run python -m app.live_agent dev
"""

from __future__ import annotations

import asyncio
import json
import logging
import os

# This process never runs local GPU work (STT/TTS/LLM are all remote HTTP
# calls; Silero VAD runs on onnxruntime's CPU provider) — but PyAV probes for
# an NVDEC hardware decoder on import, and on this shared, heavily-loaded box
# that probe hard-crashes the process (no traceback, no catchable signal) a
# few seconds after the room connects. Hiding the GPUs from this process
# entirely is what fixed it; set before any livekit/av import.
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

from dotenv import load_dotenv

load_dotenv()

from livekit import rtc
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.agents.llm import ChatMessage
from livekit.plugins import openai as lk_openai
from livekit.plugins import silero

from .analytics import analyze_delivery, build_feedback_text
from .content_scoring import VLLM_BASE_URL, VLLM_MODEL, score_content
from .discussion import (
    CLUB_ROLES,
    SPEECH_CHECKLIST,
    SPEECH_WINDOW_S,
    TABLE_TOPICS,
    checklist_items,
    estimate_band,
    evaluate_checklist,
    get_cached_opener,
    meeting_instructions,
    missing_item,
    topic_for,
)
from .history import record_attempt
from .prompts import PERSONAS
from .revolab_livekit import RevolabSTT, RevolabTTS

logger = logging.getLogger("speakup-live-coach")

server = AgentServer()

# Club-night roles by name, for voice swapping
HOST, AH_COUNTER, EVALUATOR = CLUB_ROLES


class CoachAgent(Agent):
    """One coach, one continuing voice conversation — no fixed question bank,
    no manual record/stop. The LLM asks, listens, and replies live; a tool
    call grounds every reply in real STT-derived delivery metrics."""

    def __init__(self, *, persona_key: str, language: str):
        persona = PERSONAS.get(persona_key) or next(iter(PERSONAS.values()))
        self.persona_key = persona_key
        self.persona = persona
        self.language = language
        self.turn_scores: list[dict] = []
        self._pending_feedback: dict | None = None

        lang_name = "Bahasa Malaysia" if language == "ms" else "English"
        instructions = (
            f"You are {persona['name']}, a {persona['tone']} speaking coach running a live "
            f"mock interview / public-speaking practice session, speaking in {lang_name}. "
            "Ask one open interview, public-speaking, or everyday-roleplay question at a time. "
            "Wait for the person to answer out loud. "
            "After each answer, the user's message will have a bracketed block appended, "
            "like '[coach notes: ...]', containing real measured pace, filler-word count, "
            "clarity, and content-quality numbers for what they just said. Never invent or "
            "guess these numbers yourself, and never read the bracketed block aloud verbatim — "
            "weave what it says into a short, warm, natural spoken reply (one or two sentences) "
            "as if you noticed it yourself, then ask a natural follow-up question that "
            "references something specific they said, the way a real interviewer would — don't "
            "jump to an unrelated topic. Keep every reply short and conversational; this is a "
            "live voice call, not a report.\n/no_think"
        )
        super().__init__(instructions=instructions)

    async def on_enter(self) -> None:
        greeting = self.persona["intro"].get(self.language, self.persona["intro"]["en"])
        await self.session.generate_reply(
            instructions=(
                f'Say exactly this to open the session, word for word: "{greeting}" '
                "Then ask one open interview question. /no_think"
            )
        )

    async def on_user_turn_completed(self, turn_ctx, new_message: ChatMessage) -> None:
        stt_engine: RevolabSTT = self.session.stt  # type: ignore[assignment]
        meta = stt_engine.last_metadata or {}
        transcript = new_message.text_content or ""

        question = ""
        for item in reversed(turn_ctx.items):
            if isinstance(item, ChatMessage) and item.role == "assistant":
                question = item.text_content or ""
                break

        result = analyze_delivery(
            transcript,
            meta.get("duration_s", 0.0),
            meta.get("confidence", 0.0),
            self.language,
            segments=meta.get("segments") or [],
        )
        delivery_text = build_feedback_text(result, self.persona["tone"])
        # score_content is a blocking `requests` call — off the event loop, or
        # it freezes the whole agent (audio, VAD, data channel) until it returns
        content = await asyncio.to_thread(
            score_content, question, transcript, persona_tone=self.persona["tone"]
        )

        feedback = {
            "wpm": result["wpm"],
            "pace_label": result["pace_label"],
            "filler_count": result["filler_count"],
            "clarity_pct": result["clarity_pct"],
            "pause_count": result["pause_count"],
            "longest_pause_s": result["longest_pause_s"],
            "content_score": content["content_score"],
            "content_tip": content["tip"],
            "delivery_text": delivery_text,
        }
        self.turn_scores.append(feedback)

        # No tool-calling here: this vLLM isn't started with --enable-auto-tool-choice, so
        # a function-tool round trip would just 400. Appending the real, already-computed
        # metrics straight onto the user's own message is simpler and just as grounded.
        pause_note = (
            f" {feedback['pause_count']} notable pause(s), longest {feedback['longest_pause_s']}s."
            if feedback["pause_count"]
            else ""
        )
        note = (
            f"[coach notes — do not read aloud: pace {feedback['wpm']} wpm "
            f"({feedback['pace_label']}), {feedback['filler_count']} filler words, "
            f"clarity {feedback['clarity_pct']}%, content quality {feedback['content_score']}/100."
            f"{pause_note} {feedback['content_tip']} {feedback['delivery_text']}]"
        )
        new_message.content = [*new_message.content, note]


class ClubAgent(Agent):
    """Runs a Toastmasters-style club meeting — The Podium — playing the
    three club roles, each in their own Revolab voice.

    The meeting is a discussion, not a report reading: the host opens and
    presents the Table Topic, the learner speaks in passes, and the two role
    players CONTRA them mid-meeting — Wei Ling argues the other side, Ravi
    presses the weakest link — each reaction grounded in what the speaker
    actually said. The analysis (every count, the full evaluation) is the
    on-screen meeting report, published the moment the discussion ends."""

    # The discussion ends when the speech is actually COMPLETE — every item
    # on the PREP checklist delivered and both panellists having challenged —
    # not after a fixed number of passes. Two backstops keep a meeting that
    # never converges from running forever: a speech-seconds threshold and a
    # hard pass cap.
    MAX_PASSES = 7      # hard cap — a metronome of very short passes still ends
    CLOSE_SPEECH_S = 110  # backstop: close on length alone past this much speech

    def __init__(self, *, topic: dict, topic_index: int, language: str):
        self.topic = topic
        self.topic_index = topic_index
        self.language = language
        self.user_segments = 0
        self.opener_played_ratio = 0.0
        self.turn_scores: list[dict] = []
        self._spoken: list[str] = []   # every pass so far — content is judged cumulatively
        self._finale_started = False
        # what the speech still needs, and who has actually challenged for it
        self.checklist: dict[str, bool] = {c["key"]: False for c in SPEECH_CHECKLIST}
        self._challenged: dict[str, bool] = {AH_COUNTER["name"]: False, EVALUATOR["name"]: False}
        self._opened = False           # has the host bridged into the discussion yet
        # A queued reply is not a spoken reply: if the speaker starts a new
        # pass before the room gets its line out, the framework drops that
        # reply on the floor. We remember whose line was queued and how many
        # utterances the TTS had synthesized at the time — if that count
        # hasn't moved by the next pass, the line was never heard and the
        # same role goes again instead of being skipped.
        self._pending: str | None = None
        self._tts_mark = 0
        # set by the entrypoint: called once the host's close finishes, so
        # the on-screen meeting report lands right as the meeting ends
        self._on_meeting_done = None
        super().__init__(instructions=meeting_instructions(topic, language) + "\n/no_think")

    # ---- voice / role plumbing -------------------------------------------
    def _set_voice(self, role: dict, why: str = "") -> None:
        tts = self.session.tts
        if isinstance(tts, RevolabTTS):
            tts.voice_id = role["voice"]
            logger.info("voice -> %s (%s)%s", role["name"], role["role"]["en"], f" {why}" if why else "")
        self._publish_active_role(role)

    def _publish_checklist(self) -> None:
        """Ticks the on-screen checklist as the speech fills in — the speaker
        can see what the room is still waiting to hear. Fail-soft: a stale
        checklist must never stop the meeting."""
        try:
            room = self.session.room_io.room
            payload = json.dumps({"items": checklist_items(self.checklist, self.language)}).encode()
            asyncio.create_task(room.local_participant.publish_data(payload, topic="checklist"))
        except Exception:
            pass

    def _publish_active_role(self, role: dict) -> None:
        """Tells the room which of the three cast members currently has the
        voice, so the stage can show three distinct people (not one orb that
        changes color) — the browser matches role_index against the same
        CLUB_ROLES order it already renders the roster in. Fail-soft by
        design: during on_enter the room isn't connected yet (the RTC SDK
        raises before connect), and a stage highlight must never break the
        meeting itself — the entrypoint re-publishes the opener's role right
        after connect."""
        try:
            room = self.session.room_io.room
            idx = next((i for i, r in enumerate(CLUB_ROLES) if r["name"] == role["name"]), 0)
            payload = json.dumps({"role_index": idx}).encode()
            asyncio.create_task(room.local_participant.publish_data(payload, topic="active_role"))
        except Exception:
            pass

    # ---- agenda ------------------------------------------------------------
    async def _play_cached_opener(self, wav_path) -> None:
        """Publish the pre-generated opener directly as an audio track — no
        live LLM, no live TTS, nothing to hang. The stage lights come from our
        own stage_state messages since the framework's speaking state only
        covers generate_reply output. Fail-soft tail: even if the connection
        blips mid-playback, the "your turn" cue still goes out — otherwise the
        stage would ignore every listening signal for the rest of the meeting
        — and opener_played_ratio tells the entrypoint whether a live
        re-opener would just repeat a welcome the room already heard."""
        import wave

        room = self.session.room_io.room
        await room.local_participant.publish_data(b'{"state":"speaking"}', topic="stage_state")
        pushed, total = 0, 1
        track = None
        duration_s = 0.0
        try:
            with wave.open(str(wav_path), "rb") as w:
                rate, channels = w.getframerate(), w.getnchannels()
                duration_s = w.getnframes() / rate
                total = w.getnframes()
                source = rtc.AudioSource(sample_rate=rate, num_channels=channels)
                track = rtc.LocalAudioTrack.create_audio_track("opener", source)
                await room.local_participant.publish_track(
                    track, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
                )
                chunk_frames = rate // 50  # 20ms per capture
                bytes_per_frame = 2 * channels
                while True:
                    raw = w.readframes(chunk_frames)
                    if not raw:
                        break
                    # the final read can be a partial frame — AudioFrame's FFI
                    # rejects byte counts that don't divide into whole samples
                    usable = (len(raw) // bytes_per_frame) * bytes_per_frame
                    if usable == 0:
                        break
                    frame = rtc.AudioFrame(
                        data=raw[:usable], sample_rate=rate, num_channels=channels,
                        samples_per_channel=usable // bytes_per_frame,
                    )
                    await source.capture_frame(frame)
                    pushed += usable // bytes_per_frame
                await source.wait_for_playout()
        finally:
            self.opener_played_ratio = pushed / total
            if track:
                try:
                    await room.local_participant.unpublish_track(track)
                except Exception:
                    pass
            try:
                await room.local_participant.publish_data(
                    b'{"state":"listening"}', topic="stage_state"
                )
            except Exception:
                pass
        logger.info(
            "cached opener played %.0f%% (%.1fs of audio)",
            100 * self.opener_played_ratio, duration_s,
        )

    async def _live_opener(self) -> None:
        self._set_voice(HOST, "opening the meeting")
        lang_note = "in Bahasa Malaysia" if self.language == "ms" else "in English"
        await self.session.generate_reply(
            instructions=(
                f"You are {HOST['name']}, the Toastmaster of the Evening, running the meeting "
                f"{lang_note}. Open the meeting like a real emcee: welcome everyone warmly, "
                "announce tonight's agenda in one breath (a Table Topic, then role reports), "
                f"then present tonight's Table Topic — read this question out exactly: "
                f"\"{self.topic['question']}\" — and hand the floor to the speaker with "
                "encouragement. Four or five sentences total, no name prefix. /no_think"
            )
        )

    async def on_enter(self) -> None:
        # on_enter runs before the room connects, so the cached opener can't
        # publish its track from here — the entrypoint plays it right after
        # connect. This hook only owns the fallback path.
        if get_cached_opener(self.topic_index, self.language):
            logger.info("cached opener present — playback starts once the room connects")
            return
        await self._live_opener()

    async def on_user_turn_completed(self, turn_ctx, new_message: ChatMessage) -> None:
        # once the discussion has closed the meeting is over — a late utterance
        # (the learner thanking the host, ambient noise) must not re-open the floor,
        # trigger a bridge, or pollute the measurements already reported
        if self._finale_started:
            return
        self.user_segments += 1
        seg = self.user_segments

        stt_engine: RevolabSTT = self.session.stt  # type: ignore[assignment]
        meta = stt_engine.last_metadata or {}
        transcript = new_message.text_content or ""

        result = analyze_delivery(
            transcript,
            meta.get("duration_s", 0.0),
            meta.get("confidence", 0.0),
            self.language,
            segments=meta.get("segments") or [],
        )
        # Content is judged on the speech so far, not the fragment: a Table
        # Topic is delivered in passes, and the opening pass legitimately has
        # no examples or close yet. Scoring pass-fragments against the whole
        # question would under-credit a structured speech, so each pass is
        # scored cumulatively — the way an Evaluator listens.
        self._spoken.append(transcript)
        # same fix as CoachAgent above: these blocking calls must never sit
        # directly in the async turn handler — every pass would stall the
        # whole club room (STT, VAD, the other roles) until vLLM replies
        all_spoken = " ".join(self._spoken)
        content, checklist = await asyncio.gather(
            asyncio.to_thread(score_content, self.topic["question"], all_spoken),
            asyncio.to_thread(
                evaluate_checklist, self.topic["question"], all_spoken, self.language
            ),
        )
        # ticks only ever go on: a beat the speaker already delivered can't be
        # un-delivered by a later pass the model reads more strictly
        self.checklist = {k: self.checklist.get(k) or checklist.get(k, False)
                          for k in self.checklist}
        self._publish_checklist()
        # "text" rides along for the end-of-meeting report — the speaker
        # should see what they actually said in each segment, not just numbers
        self.turn_scores.append(
            {**result, "content_score": content["content_score"], "text": transcript[:180]}
        )

        # This is a discussion, not a report reading: the two panellists CONTRA
        # the speaker to pull more speech out of them — counting and evaluation
        # live in the on-screen report, later.
        #
        # Who speaks next is decided by what the speech still NEEDS, not by
        # counting passes. Counting passes meant a reply the framework dropped
        # (a fast second pass, an interruption) silently burned that role's
        # slot — Wei Ling's turn would go by unheard and Ravi would answer in
        # her place. Here a role that never actually reached the microphone
        # simply goes again.
        speech_s = sum(t.get("duration_s", 0.0) for t in self.turn_scores)
        lang_name = "Bahasa Malaysia" if self.language == "ms" else "English"
        excerpt = (self._spoken[-1] or "")[:250]

        tts = self.session.tts
        delivered = not self._pending or (
            isinstance(tts, RevolabTTS) and tts.utterances > self._tts_mark
        )
        if delivered and self._pending:
            if self._pending == HOST["name"]:
                self._opened = True
            elif self._pending in self._challenged:
                self._challenged[self._pending] = True
        elif self._pending:
            logger.info("%s's line never reached the room — retrying it", self._pending)

        need = missing_item(self.checklist, self.language)
        both_challenged = all(self._challenged.values())

        def queue(role: dict, why: str, direction: str) -> None:
            self._set_voice(role, why)
            new_message.content = [*new_message.content, direction]
            self._pending = role["name"]
            self._tts_mark = tts.utterances if isinstance(tts, RevolabTTS) else 0

        # 1. the host bridges into the discussion, once
        if not self._opened:
            queue(
                HOST, "bridging mid-speech",
                f"[stage direction — do not read aloud: reply as {HOST['name']} the host, "
                "two short sentences maximum. React briefly to one specific thing the speaker "
                "just said, then invite them to keep going — a challenge is coming. Do not "
                "evaluate them. /no_think]",
            )
            return

        # 2. each panellist challenges at least once, pressing for whatever
        #    the speech is still missing
        press = (f" Above all, push them to {need['ask']} — that is what their case is still "
                 "missing.") if need else ""

        if not self._challenged[AH_COUNTER["name"]]:
            queue(
                AH_COUNTER, "counter-argument",
                f"[stage direction — do not read aloud: reply as {AH_COUNTER['name']}, speaking "
                f"{lang_name}. You are not counting anything now — you are a discussion partner "
                "with the floor. Take the opposite side of the speaker's main point, reacting to "
                f"what they actually said: \"{excerpt}\". Make ONE concrete counter-argument or a "
                "sharp 'what about...' question, then dare them BY NAME to answer you right now "
                f"(energy like: 'saya masih tak puas hati — buat saya percaya').{press} Two or "
                "three sentences total, playful but pointed. Never mention counts, pace, fillers, "
                "delivery, or Ravi. /no_think]",
            )
            return

        if not self._challenged[EVALUATOR["name"]]:
            queue(
                EVALUATOR, "devil's advocate",
                f"[stage direction — do not read aloud: reply as {EVALUATOR['name']}, speaking "
                f"{lang_name}. The formal evaluation comes later, on screen — right now you play "
                f"devil's advocate. From the speaker's latest words: \"{excerpt}\", find the "
                "weakest link in their argument and press it with one pointed challenge."
                f"{press} Push them BY NAME to answer you right now ('buat saya tak dapat "
                "sanggah'). Three or four sentences total, warm but relentless. Never evaluate "
                "delivery, never mention counts, never mention Wei Ling. /no_think]",
            )
            return

        # 3. both have challenged — the room now works the checklist until the
        #    speech is complete, alternating who does the pushing so it stays a
        #    room and not an interrogation by one person
        if need and seg < self.MAX_PASSES and speech_s < self.CLOSE_SPEECH_S:
            asker = EVALUATOR if seg % 2 else AH_COUNTER
            queue(
                asker, f"pressing for the {need['key']}",
                f"[stage direction — do not read aloud: reply as {asker['name']}, speaking "
                f"{lang_name}, in the discussion. React in one sentence to what they just said: "
                f"\"{excerpt}\". Then ask them directly to {need['ask']} — you want that "
                "specific thing from them before the discussion closes. Two or three sentences, "
                "warm and encouraging, never a lecture. Never mention counts, pace, fillers, "
                "delivery, or any checklist. /no_think]",
            )
            return

        # 4. the speech still isn't complete but the room is out of runway —
        #    ask for the close explicitly rather than trailing off
        if need and seg < self.MAX_PASSES:
            queue(
                HOST, "calling for the close",
                f"[stage direction — do not read aloud: reply as {HOST['name']} the host, "
                "two short sentences: react briefly to one specific thing they just said, "
                f"then tell them they've held the floor well and ask them to {need['ask']} "
                "as their final word. Do not evaluate them. /no_think]",
            )
            return

        # the discussion is over — the speech is complete (or the room ran out
        # of runway): the host thanks the speaker and points at the report
        logger.info(
            "closing: checklist %s, %d passes, %.0fs spoken",
            "complete" if not need else f"missing {need['key']}", seg, speech_s,
        )
        self._set_voice(HOST, "closing the discussion")
        complete_note = (
            " Note that they landed the whole case — position, reason, example, an answer to "
            "the challenge, and a close — and say so in a few warm words."
        ) if not need else ""
        new_message.content = [
            *new_message.content,
            f"[stage direction — do not read aloud: reply as {HOST['name']} the host: thank the "
            "speaker warmly for the spirited discussion in one or two sentences (no numbers, "
            f"no evaluation).{complete_note} Then announce that their meeting report — every "
            "count and the full evaluation — is on screen now. /no_think]",
        ]
        self._finale_started = True
        asyncio.create_task(self._finish_meeting())

    async def _finish_meeting(self) -> None:
        """Natural end: wait out the host's close, then publish the report.
        The analysis itself (counts, evaluation) lives in the on-screen report,
        not in spoken role reports."""
        try:
            # let the host's closing reply finish before the report replaces
            # the stage and the room disconnects
            await asyncio.sleep(1.5)
            await self.session.wait_for_idle()
            await asyncio.sleep(0.5)
        except Exception:
            logger.exception("wait for close failed — publishing report anyway")
        if self._on_meeting_done:
            try:
                await self._on_meeting_done()
            except Exception:
                logger.exception("meeting-done callback failed")

    # ---- the meeting report ------------------------------------------------
    def meeting_report(self) -> dict:
        """Everything the browser needs to render the end-of-meeting report:
        the level estimate with its delivery/content split, session averages,
        and one row per segment of the speech."""
        n = len(self.turn_scores)
        avg = lambda k: round(sum(t[k] for t in self.turn_scores) / n) if n else 0  # noqa: E731
        band = estimate_band(
            wpm=avg("wpm"),
            filler_count=avg("filler_count"),
            pause_count=avg("pause_count"),
            clarity_pct=avg("clarity_pct"),
            content_score=avg("content_score"),
            segments=self.user_segments,
        )
        return {
            **band,
            "segments": self.user_segments,
            "language": self.language,
            "topic": {"theme": self.topic["theme"], "question": self.topic["question"]},
            "speech_seconds": round(sum(t.get("duration_s", 0) for t in self.turn_scores)),
            "checklist": checklist_items(self.checklist, self.language),
            "window": SPEECH_WINDOW_S,
            "avg": {
                "wpm": avg("wpm"),
                "filler_count": avg("filler_count"),
                "pause_count": avg("pause_count"),
                "clarity_pct": avg("clarity_pct"),
                "content_score": avg("content_score"),
            },
            "turn_detail": [
                {
                    "text": t.get("text", ""),
                    "wpm": t["wpm"],
                    "filler_count": t["filler_count"],
                    "pause_count": t["pause_count"],
                    "clarity_pct": t["clarity_pct"],
                    "content_score": t["content_score"],
                }
                for t in self.turn_scores
            ],
        }


@server.rtc_session(agent_name="speakup-coach")
async def entrypoint(ctx: JobContext) -> None:
    ctx.log_context_fields = {"room": ctx.room.name}

    metadata: dict = {}
    try:
        metadata = json.loads(ctx.job.metadata or "{}")
    except Exception:
        logger.warning("could not parse job metadata, using defaults")

    session_mode = metadata.get("mode", "coach")
    persona_key = metadata.get("persona", "coach")
    language = metadata.get("language", "en")
    persona = PERSONAS.get(persona_key) or next(iter(PERSONAS.values()))
    voice_id = persona["voice"].get(language) or next(iter(persona["voice"].values()))

    if session_mode in ("club", "discussion"):
        topic = topic_for(int(metadata.get("topic_index", 0)), language)
        # the host opens; ClubAgent swaps voices per role from here
        voice_id = HOST["voice"]
        agent: Agent = ClubAgent(topic=topic, topic_index=int(metadata.get("topic_index", 0)), language=language)

        # --- the meeting ends the way a meeting ends -------------------------
        # When the learner ends the session, the browser sends an "end" data
        # message. We compute the report from every measured segment, publish
        # it back over the data channel (so the report appears instantly, in
        # the room), and persist each segment to history so the meeting feeds
        # the same trajectory as the drills. A shutdown callback covers the
        # case where the browser vanished without saying goodbye.
        report_filed = False
        published = False

        async def _file_meeting_history(ag: ClubAgent) -> None:
            # same composite formula as POST /api/practice, so a persisted
            # meeting segment is scored exactly like a persisted drill answer
            for t in ag.turn_scores:
                pace_component = 100 if t["pace_label"] == "good" else 72
                filler_component = max(0, 100 - t["filler_count"] * 15)
                delivery = (pace_component + filler_component + t["clarity_pct"]) / 3
                record_attempt(
                    mode="club",
                    language=ag.language,
                    question=ag.topic["question"],
                    wpm=t["wpm"],
                    filler_count=t["filler_count"],
                    clarity_pct=t["clarity_pct"],
                    pause_count=t["pause_count"],
                    content_score=t["content_score"],
                    score=round((delivery + t["content_score"]) / 2),
                    detected_language=ag.language,
                )

        async def _publish_report() -> None:
            # idempotent: the natural flow publishes after the role reports,
            # and a late End click must not publish a second time
            nonlocal published
            if published:
                return
            published = True
            await ctx.room.local_participant.publish_data(
                json.dumps(agent.meeting_report()), topic="meeting_report"
            )

        async def _announce_close() -> None:
            # tells the browser the meeting is truly over — the host has closed
            # — so it can drop the connection after the last word
            await ctx.room.local_participant.publish_data("{}", topic="meeting_closed")

        # when the meeting runs its natural course (discussion done, host
        # closed), the report publishes itself — no End button needed
        async def _close_naturally() -> None:
            await _publish_report()
            await _announce_close()

        agent._on_meeting_done = _close_naturally

        async def _handle_end() -> None:
            nonlocal report_filed
            if report_filed:
                return
            report_filed = True
            try:
                await _file_meeting_history(agent)
            except Exception:
                logger.exception("could not persist meeting segments to history")
            # the report carries the analysis (every count, the evaluation) —
            # it lands immediately; nothing user-visible depends on LLM latency
            await _publish_report()
            await _announce_close()

        def _on_data(packet) -> None:
            # the rtc emitter rejects async callbacks — filter synchronously,
            # then schedule the real work on the running loop
            if report_filed:
                return
            if packet.topic != "end" and packet.data.decode("utf-8", "ignore").strip() != "end":
                return
            asyncio.create_task(_handle_end())

        ctx.room.on("data_received", _on_data)

        async def _file_on_shutdown() -> None:
            nonlocal report_filed
            if report_filed or not agent.turn_scores:
                return
            report_filed = True
            try:
                await _file_meeting_history(agent)
            except Exception:
                logger.exception("could not persist meeting segments on shutdown")

        ctx.add_shutdown_callback(_file_on_shutdown)
    else:
        agent = CoachAgent(persona_key=persona_key, language=language)

    session = AgentSession(
        stt=RevolabSTT(language=language),
        llm=lk_openai.LLM(
            model=os.environ.get("VLLM_MODEL", VLLM_MODEL),
            base_url=f"{os.environ.get('VLLM_BASE_URL', VLLM_BASE_URL)}/v1",
            api_key="not-needed",
            temperature=0.6,
            parallel_tool_calls=False,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        ),
        tts=RevolabTTS(voice_id=voice_id, language=language),
        # Malay isn't in the framework's semantic turn-detector's calibrated
        # language list (it falls back to an uncalibrated default threshold),
        # so it can decide a Malay sentence is "done" mid-thought. VAD-only
        # turn detection is language-agnostic — pure measured silence — and,
        # combined with more silence patience below, means a normal breath or
        # "erm..." pause no longer ends the speaker's turn early.
        turn_detection="vad",
        vad=silero.VAD.load(min_silence_duration=0.9),
        min_endpointing_delay=0.8,
    )

    await session.start(agent=agent, room=ctx.room)
    await ctx.connect()
    if isinstance(agent, ClubAgent):
        # on_enter publishes before the room connects (no-op there); the
        # opener's stage highlight lands now, once the data channel is up
        agent._publish_active_role(HOST)
        # the cached opener, if pre-generated, plays now — no live LLM/TTS in
        # the learner's first impression of the room
        cached = get_cached_opener(agent.topic_index, agent.language)
        if cached:
            try:
                await agent._play_cached_opener(cached[0])
            except Exception:
                logger.exception(
                    "cached opener playback failed (%.0f%% played)",
                    100 * agent.opener_played_ratio,
                )
                # if nearly all of the opener already reached the room, a full
                # live re-opener would repeat the welcome word-for-word —
                # the meeting just carries on instead
                if agent.opener_played_ratio < 0.8:
                    try:
                        await agent._live_opener()
                    except Exception:
                        logger.exception("live opener fallback failed too")


if __name__ == "__main__":
    cli.run_app(server)
