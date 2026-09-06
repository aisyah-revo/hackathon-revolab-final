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
    SPEECH_WINDOW_S,
    TABLE_TOPICS,
    estimate_band,
    get_cached_opener,
    meeting_instructions,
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
        content = score_content(question, transcript, persona_tone=self.persona["tone"])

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

    The meeting is an agenda, not a free-for-all: the host opens and presents
    the Table Topic, the learner gives an impromptu speech in several passes
    (short host bridges between passes), then the role reports run — an
    Ah-Counter report and an Evaluator's commend–recommend–challenge, both
    grounded in the real numbers Revolab STT measured during the speech."""

    # bridges after these segment counts; role reports after the third
    BRIDGE_UNTIL = 3

    def __init__(self, *, topic: dict, topic_index: int, language: str):
        self.topic = topic
        self.topic_index = topic_index
        self.language = language
        self.user_segments = 0
        self.opener_played_ratio = 0.0
        self.turn_scores: list[dict] = []
        self._spoken: list[str] = []   # every pass so far — content is judged cumulatively
        self._finale_started = False
        # set by the entrypoint: called once the spoken role reports finish, so
        # the on-screen meeting report lands right as the host closes the meeting
        self._on_meeting_done = None
        super().__init__(instructions=meeting_instructions(topic, language) + "\n/no_think")

    # ---- voice / role plumbing -------------------------------------------
    def _set_voice(self, role: dict, why: str = "") -> None:
        tts = self.session.tts
        if isinstance(tts, RevolabTTS):
            tts.voice_id = role["voice"]
            logger.info("voice -> %s (%s)%s", role["name"], role["role"]["en"], f" {why}" if why else "")
        self._publish_active_role(role)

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

    # ---- the measured facts the role reports quote ------------------------
    def _facts(self) -> str:
        n = len(self.turn_scores)
        if not n:
            return "The speaker did not take the floor — no speech was measured."
        avg = lambda k: round(sum(t[k] for t in self.turn_scores) / n)  # noqa: E731
        seconds = round(sum(t.get("duration_s", 0) for t in self.turn_scores))
        snippets = " | ".join(f'"{t["text"][:120]}"' for t in self.turn_scores[:3])
        return (
            f"segments spoken: {n}; total speech time: {seconds}s "
            f"(target window {SPEECH_WINDOW_S[0]}-{SPEECH_WINDOW_S[1]}s); "
            f"average pace: {avg('wpm')} wpm; "
            f"filler words total: {sum(t['filler_count'] for t in self.turn_scores)} "
            f"(per segment: {[t['filler_count'] for t in self.turn_scores]}); "
            f"long pauses: {sum(t['pause_count'] for t in self.turn_scores)} total, "
            f"longest {max((t['longest_pause_s'] for t in self.turn_scores), default=0):.1f}s; "
            f"clarity: {avg('clarity_pct')}%; content score: {avg('content_score')}/100. "
            f"What the speaker actually said (excerpts): {snippets}"
        )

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
        # once the role reports have begun the meeting is over — a late utterance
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
        content = score_content(self.topic["question"], " ".join(self._spoken))
        # "text" rides along for the end-of-meeting report — the speaker
        # should see what they actually said in each segment, not just numbers
        self.turn_scores.append(
            {**result, "content_score": content["content_score"], "text": transcript[:180]}
        )

        if seg < self.BRIDGE_UNTIL:
            # after the second pass the Ah-Counter jumps in with her live count
            # mid-meeting — her actual job in a real club, and it means the
            # learner hears a second voice (and sees a second face light up)
            # before the formal reports, not only Ahmad throughout
            if seg == 2:
                try:
                    self._set_voice(AH_COUNTER, "mid-meeting count")
                    lang_name = "Bahasa Malaysia" if self.language == "ms" else "English"
                    counts = [t["filler_count"] for t in self.turn_scores]
                    pauses = sum(t["pause_count"] for t in self.turn_scores)
                    await self.session.generate_reply(
                        instructions=(
                            f"You are {AH_COUNTER['name']}, tonight's Ah-Counter, speaking {lang_name}. "
                            f"The speaker is mid-speech after {seg} passes. Jump in between passes like "
                            "a real club Ah-Counter: state the exact running count from these measured "
                            f"facts (filler words per pass so far: {counts}; long pauses: {pauses}), add one "
                            "playful tease or one quick tip, then hand straight back to the host. Two or "
                            "three sentences, warm and precise — never mocking. /no_think"
                        )
                    )
                except Exception:
                    logger.exception("mid-meeting Ah-Counter count failed — continuing with the bridge")
                self._set_voice(HOST, "bridging mid-speech")
            wrap_cue = (
                "Remind them gently that time is nearly up and invite one strong closing line."
                if seg == self.BRIDGE_UNTIL - 1
                else "Invite them to keep going."
            )
            new_message.content = [
                *new_message.content,
                f"[stage direction — do not read aloud: reply as {HOST['name']} the host, "
                f"two short sentences maximum. React briefly to one specific thing the speaker "
                f"just said, then {wrap_cue} Do not evaluate them yet — the role reports come "
                "after they finish. /no_think]",
            ]
            return

        # final segment: the host thanks the speaker, then the role reports run
        self._set_voice(HOST, "closing the speech")
        new_message.content = [
            *new_message.content,
            f"[stage direction — do not read aloud: reply as {HOST['name']} the host: thank the "
            "speaker warmly for their Table Topic in one or two sentences and announce that the "
            "role reports are next. Do not give the reports yourself. /no_think]",
        ]
        self._finale_started = True
        asyncio.create_task(self._finish_meeting())

    async def _finish_meeting(self) -> None:
        """Natural end of the meeting: role reports, then the on-screen report."""
        await self._run_role_reports()
        if self._on_meeting_done:
            try:
                await self._on_meeting_done()
            except Exception:
                logger.exception("meeting-done callback failed")

    async def _run_role_reports(self) -> None:
        """The Toastmasters part: Ah-Counter counts, Evaluator evaluates,
        host closes — every number quoted comes from Revolab STT's own
        measurements, never the LLM's imagination."""
        if self._finale_started:
            return
        self._finale_started = True
        lang_name = "Bahasa Malaysia" if self.language == "ms" else "English"
        facts = self._facts()

        try:
            self._set_voice(AH_COUNTER, "Ah-Counter report")
            await self.session.generate_reply(
                instructions=(
                    f"You are {AH_COUNTER['name']}, tonight's Ah-Counter, speaking {lang_name}. "
                    f"Deliver your report using ONLY these counted facts (never invent or round "
                    f"differently): {facts} — format like a real Ah-Counter report: state the "
                    "counts precisely and warmly, then give one tip (replace each 'um' with a "
                    "silent pause — silence reads as thinking). Three or four sentences. "
                    "/no_think"
                )
            )

            self._set_voice(EVALUATOR, "evaluation")
            await self.session.generate_reply(
                instructions=(
                    f"You are {EVALUATOR['name']}, tonight's Evaluator, speaking {lang_name}. "
                    "Deliver a proper Toastmasters evaluation: commend two specific things the "
                    "speaker did (quote their actual words from the excerpts), then recommend one "
                    "or two concrete improvements (ground any numbers in these measured facts "
                    f"only: {facts}), and end with a challenge for their next speech. Use only "
                    "firsthand language — 'I heard you say…', 'I noticed…' — never a blanket "
                    "judgment like 'you failed to'; every recommendation must be paired with a "
                    "commendation first, never given alone. Four to six sentences, encouraging, "
                    "specific — never generic praise. /no_think"
                )
            )

            self._set_voice(HOST, "closing the meeting")
            await self.session.generate_reply(
                instructions=(
                    f"You are {HOST['name']}, closing the meeting {('in Bahasa Malaysia' if self.language == 'ms' else 'in English')}. "
                    "Thank the speaker and the role players in two or three warm sentences, "
                    "invite the speaker back for next meeting, and sign off like an emcee. "
                    "/no_think"
                )
            )
        except Exception:
            logger.exception("role reports failed")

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

        # when the meeting runs its natural course (third pass done, roles
        # reporting), the report publishes itself — no End button needed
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
            # the on-screen report lands immediately — the learner reads it
            # while the Ah-Counter and the Evaluator deliver their spoken
            # versions. Nothing user-visible depends on LLM latency.
            await _publish_report()
            if agent.turn_scores:
                try:
                    await agent._run_role_reports()  # no-op if already running/ran
                except Exception:
                    logger.exception("role reports failed")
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
        ),
        tts=RevolabTTS(voice_id=voice_id, language=language),
        vad=silero.VAD.load(),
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
