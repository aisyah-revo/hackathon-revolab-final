"""LiveKit Agents worker: a real-time, continuous-conversation version of the
SpeakUp coach, over Revolab STT/TTS (via app/revolab_livekit.py) and a local
vLLM as the conversational brain. Unlike the REST app (record -> analyze ->
reply), this is a live voice call: VAD (Silero) detects when you've stopped
talking, Revolab STT transcribes just that utterance, the LLM decides what to
say next (calling get_delivery_feedback to ground its coaching in real
numbers), and Revolab TTS speaks the reply back — while you can keep talking
naturally, turn after turn, without tapping anything.

Run with: uv run python -m app.live_agent dev
"""

from __future__ import annotations

import asyncio
import json
import logging
import os

from dotenv import load_dotenv

load_dotenv()

from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.agents.llm import ChatMessage
from livekit.plugins import openai as lk_openai
from livekit.plugins import silero

from .analytics import analyze_delivery, build_feedback_text
from .content_scoring import VLLM_BASE_URL, VLLM_MODEL, score_content
from .history import record_attempt
from .discussion import (
    DISCUSSION_TOPICS,
    SIM_CANDIDATES,
    USER_OPTION,
    discussion_instructions,
    estimate_band,
    topic_for,
)
from .prompts import PERSONAS
from .revolab_livekit import RevolabSTT, RevolabTTS

logger = logging.getLogger("speakup-live-coach")

server = AgentServer()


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
            "live voice call, not a report."
        )
        super().__init__(instructions=instructions)

    async def on_enter(self) -> None:
        greeting = self.persona["intro"].get(self.language, self.persona["intro"]["en"])
        await self.session.generate_reply(
            instructions=(
                f'Say exactly this to open the session, word for word: "{greeting}" '
                "Then ask one open interview question."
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


class DiscussionAgent(Agent):
    """Simulates the three *other* participants in a group discussion — the
    part of speaking practice a learner cannot do alone, because it needs
    three people each defending a different assigned option.

    One participant speaks per turn, and the TTS voice is swapped to that
    person's voice before the reply is generated, so the user hears three
    audibly distinct people rather than one narrator doing impressions."""

    def __init__(self, *, topic: dict, language: str):
        self.topic = topic
        self.language = language
        self.user_turns = 0
        self.turn_scores: list[dict] = []
        self._speaker_index = 0
        super().__init__(instructions=discussion_instructions(topic, language))

    def _next_speaker(self) -> dict:
        candidate = SIM_CANDIDATES[self._speaker_index % len(SIM_CANDIDATES)]
        self._speaker_index += 1
        return candidate

    def _set_voice(self, candidate: dict) -> None:
        tts = self.session.tts
        if isinstance(tts, RevolabTTS):
            tts.voice_id = candidate["voice"]
            logger.info(
                "next candidate: %s (option %s) voice=%s",
                candidate["name"], candidate["option"], candidate["voice"],
            )

    async def on_enter(self) -> None:
        opener = self._next_speaker()
        self._set_voice(opener)
        await self.session.generate_reply(
            instructions=(
                f"You are {opener['name']}. Open the group discussion: greet the group briefly, "
                f"state that you support option {opener['option']} "
                f"({self.topic['options'][opener['option']]}), give one reason, then invite the "
                "others to share their views. Two or three sentences, no name prefix."
            )
        )

    async def on_user_turn_completed(self, turn_ctx, new_message: ChatMessage) -> None:
        self.user_turns += 1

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
        content = score_content(
            f"{self.topic['situation']} {self.topic['question']} "
            f"(the user is defending option {USER_OPTION}: {self.topic['options'][USER_OPTION]})",
            transcript,
        )
        # "text" rides along for the end-of-session report — the student should
        # see what they actually said in each turn, not just its numbers
        self.turn_scores.append({**result, "content_score": content["content_score"], "text": transcript[:180]})

        speaker = self._next_speaker()
        self._set_voice(speaker)
        new_message.content = [
            *new_message.content,
            f"[stage direction — do not read aloud: reply as {speaker['name']}, who argues "
            f"option {speaker['option']}. Respond directly to what the candidate just said. "
            "No name prefix, two or three sentences.]",
        ]

    def band_estimate(self) -> dict:
        if not self.turn_scores:
            return estimate_band(wpm=0, filler_count=0, clarity_pct=0, content_score=0, turns=0)
        n = len(self.turn_scores)
        return estimate_band(
            wpm=round(sum(t["wpm"] for t in self.turn_scores) / n),
            filler_count=round(sum(t["filler_count"] for t in self.turn_scores) / n),
            clarity_pct=round(sum(t["clarity_pct"] for t in self.turn_scores) / n),
            content_score=round(sum(t["content_score"] for t in self.turn_scores) / n),
            turns=self.user_turns,
        )

    def exam_report(self) -> dict:
        """Everything the browser needs to render the end-of-exam report: the
        band estimate with its Production/Interaction split, session averages,
        and one row per turn the student actually spoke."""
        n = len(self.turn_scores)
        avg = lambda k: round(sum(t[k] for t in self.turn_scores) / n) if n else 0  # noqa: E731
        return {
            **self.band_estimate(),
            "turns": self.user_turns,
            "language": self.language,
            "topic": {
                "situation": self.topic["situation"],
                "question": self.topic["question"],
                "your_stance": self.topic["options"][USER_OPTION],
            },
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

    if session_mode == "discussion":
        topic = topic_for(int(metadata.get("topic_index", 0)), language)
        # first speaker's voice; DiscussionAgent swaps it per turn from here
        voice_id = SIM_CANDIDATES[0]["voice"]
        agent: Agent = DiscussionAgent(topic=topic, language=language)

        # --- the exam ends like an exam ---------------------------------------
        # When the student ends the session, the browser sends an "end" data
        # message. We compute the report from every measured turn, publish it
        # back over the data channel (so the report appears instantly, in the
        # room), and persist each turn to history so the exam feeds the same
        # band trajectory as the drills. A shutdown callback covers the case
        # where the browser vanished without saying goodbye.
        report_filed = False

        async def _file_exam_history(ag: DiscussionAgent) -> None:
            # same composite formula as POST /api/practice, so a persisted
            # discussion turn is scored exactly like a persisted drill answer
            topic_q = f"{ag.topic['situation']} {ag.topic['question']}"
            for t in ag.turn_scores:
                pace_component = 100 if t["pace_label"] == "good" else 72
                filler_component = max(0, 100 - t["filler_count"] * 15)
                delivery = (pace_component + filler_component + t["clarity_pct"]) / 3
                record_attempt(
                    mode="discussion",
                    language=ag.language,
                    question=topic_q,
                    wpm=t["wpm"],
                    filler_count=t["filler_count"],
                    clarity_pct=t["clarity_pct"],
                    pause_count=t["pause_count"],
                    content_score=t["content_score"],
                    score=round((delivery + t["content_score"]) / 2),
                    detected_language=ag.language,
                )

        async def _handle_end() -> None:
            nonlocal report_filed
            report_filed = True
            try:
                await _file_exam_history(agent)
            except Exception:
                logger.exception("could not persist exam turns to history")
            await ctx.room.local_participant.publish_data(
                json.dumps(agent.exam_report()), topic="exam_report"
            )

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
                await _file_exam_history(agent)
            except Exception:
                logger.exception("could not persist exam turns on shutdown")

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


if __name__ == "__main__":
    cli.run_app(server)
