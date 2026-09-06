import datetime
import json
import logging
import os
import random
import uuid

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from livekit import api as lk_api
from pydantic import BaseModel

from . import revolab_client
from .analytics import analyze_delivery, build_feedback_text
from .content_scoring import score_content, suggest_reply
from .conversation import generate_followup, generate_session_summary
from .history import get_history, record_attempt
from .discussion import TABLE_TOPICS, generate_opener, meeting_brief, topic_for
from .prompts import LANGUAGE_NAMES, PERSONAS, PROMPTS
from .rhetoric_analysis import analyze_structure
from .speech_analysis import PRESET_SPEAKERS, SpeechAnalysisError, analyze_preset

app = FastAPI(title="Residuals — Revolab Speaking Coach")

logger = logging.getLogger("speakup")

_voices_cache: list[dict] | None = None


@app.on_event("startup")
def _prewarm_openers() -> None:
    """Pre-generate the Toastmaster's opener for every topic x language so a
    meeting can always start with the host's voice, even if vLLM is hung on
    a shared GPU or Revolab TTS blips at that exact moment. Background
    thread: startup must not block on 8 LLM+TTS round trips."""
    import threading

    def _warm() -> None:
        for idx in range(len(TABLE_TOPICS)):
            for lang in ("ms", "en"):
                try:
                    done = generate_opener(idx, lang)
                    logger.info("opener cache %s/%s: %s", lang, idx, "ready" if done else "FAILED")
                except Exception:
                    logger.exception("opener prewarm failed for %s/%s", lang, idx)

    threading.Thread(target=_warm, name="opener-prewarm", daemon=True).start()



def _get_voices() -> list[dict]:
    global _voices_cache
    if _voices_cache is None:
        _voices_cache = revolab_client.list_voices()
    return _voices_cache


_LANGUAGE_NAME_TO_CODE = {"english": "en", "malay": "ms", "bahasa malaysia": "ms"}


def _normalize_detected_language(name: str | None, fallback: str = "en") -> str:
    """Revolab STT returns a full language name ("English"/"Malay"), not the
    BCP-47 code our app uses internally — map it back."""
    if not name:
        return fallback
    return _LANGUAGE_NAME_TO_CODE.get(name.strip().lower(), fallback)


def _voice_id(persona: str, language: str) -> str:
    persona_cfg = PERSONAS.get(persona) or next(iter(PERSONAS.values()))
    voice_id = persona_cfg["voice"].get(language)
    if voice_id:
        return voice_id
    voices = _get_voices()
    for v in voices:
        if v.get("language", "").lower().startswith(language.lower()):
            return v["voice_id"]
    if voices:
        return voices[0]["voice_id"]
    raise HTTPException(500, "No voices available on this account")


@app.post("/api/livekit-token")
def api_livekit_token(persona: str = "coach", language: str = "en", mode: str = "coach", topic: int | None = None):
    """Mints a LiveKit token that also dispatches our real-time voice agent
    (app/live_agent.py, worker name "speakup-coach") into a fresh room, so the
    browser can join and immediately start a live, continuous conversation —
    no push-to-talk. persona/language ride along as room-agent-dispatch
    metadata so the agent picks the right voice and instructions."""
    lk_url = os.environ["LIVEKIT_URL"]
    api_key = os.environ["LIVEKIT_API_KEY"]
    api_secret = os.environ["LIVEKIT_API_SECRET"]

    room_name = f"speakup-{uuid.uuid4().hex[:10]}"
    identity = f"user-{uuid.uuid4().hex[:8]}"

    # For the club meeting the Table Topic is chosen here, not in the agent,
    # so the agenda card the learner reads on screen is guaranteed to be the
    # same topic the club speaks to — in the room's language. An explicit
    # ?topic= pins it (teacher deep links: /live.html?topic=2&language=ms).
    is_club = mode in ("club", "discussion")
    if is_club:
        topic_index = topic if topic is not None else random.randrange(len(TABLE_TOPICS))
    else:
        topic_index = 0
    dispatch_metadata = {"persona": persona, "language": language, "mode": "club" if is_club else mode}
    if is_club:
        dispatch_metadata["topic_index"] = topic_index

    token = (
        lk_api.AccessToken(api_key, api_secret)
        .with_identity(identity)
        .with_name("You")
        .with_ttl(datetime.timedelta(minutes=30))
        .with_grants(
            lk_api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=True,
            )
        )
        .with_room_config(
            lk_api.RoomConfiguration(
                agents=[
                    lk_api.RoomAgentDispatch(
                        agent_name="speakup-coach",
                        metadata=json.dumps(dispatch_metadata),
                    )
                ]
            )
        )
    )

    payload = {
        "server_url": lk_url,
        "room_name": room_name,
        "participant_token": token.to_jwt(),
        "mode": mode,
    }

    if is_club:
        topic = topic_for(topic_index, language)
        payload["meeting"] = meeting_brief(topic, language)

    return payload


@app.get("/api/languages")
def api_languages():
    return [{"code": c, "name": LANGUAGE_NAMES.get(c, c)} for c in PROMPTS]


@app.get("/api/personas")
def api_personas():
    return [
        {"code": c, "name": p["name"], "label": p["label"], "tone": p["tone"]}
        for c, p in PERSONAS.items()
    ]


@app.get("/api/persona-intro")
def api_persona_intro(persona: str = "coach", language: str = "en"):
    persona_cfg = PERSONAS.get(persona) or next(iter(PERSONAS.values()))
    text = persona_cfg["intro"].get(language, persona_cfg["intro"]["en"])
    return {"text": text}


@app.get("/api/prompt")
def api_prompt(language: str = "en"):
    pool = PROMPTS.get(language, PROMPTS["en"])
    item = random.choice(pool)
    return {"language": language, "category": item["category"], "text": item["text"]}


@app.post("/api/next-question")
def api_next_question(
    language: str = Form("en"),
    persona: str = Form("coach"),
    category: str = Form("Interview"),
    previous_question: str = Form(""),
    previous_transcript: str = Form(""),
):
    persona_cfg = PERSONAS.get(persona) or next(iter(PERSONAS.values()))
    item = generate_followup(
        language=language,
        category=category,
        previous_question=previous_question,
        previous_transcript=previous_transcript,
        persona_tone=persona_cfg["tone"],
    )
    return {"language": language, "category": item["category"], "text": item["text"]}


@app.get("/api/speak")
def api_speak(text: str, language: str = "en", persona: str = "coach", output_format: str = "mp3"):
    """Streams synthesized speech for arbitrary text — used for the question
    prompt, per-answer coaching, and the session closing remark alike. Audio
    starts playing as Revolab produces it (stream=True upstream) instead of
    waiting for the whole clip, so this is a real endpoint, not a demo trick.
    """
    voice_id = _voice_id(persona, language)
    media_type = "audio/wav" if output_format == "wav" else "audio/mpeg"

    def _stream():
        try:
            yield from revolab_client.synthesize_stream(
                text=text, voice_id=voice_id, language=language, output_format=output_format
            )
        except Exception:
            # Without this the browser just silently gets no audio — during a
            # demo the log line is the only clue (quota, key, model name).
            logger.exception(f"/api/speak: Revolab TTS failed (voice={voice_id}, language={language})")

    return StreamingResponse(_stream(), media_type=media_type)


@app.post("/api/practice")
async def api_practice(
    audio: UploadFile = File(...),
    question: str = Form(""),
    category: str = Form(""),
    language: str = Form("en"),
    persona: str = Form("coach"),
    mode: str = Form("practice"),
):
    """language is used as an STT hint when given. Either way, every
    downstream step — filler-word list, content-scoring language, TTS voice —
    uses the language Revolab STT actually detected, never the hint, so a
    hint mismatch degrades transcription accuracy at worst, never correctness
    of the feedback."""
    audio_bytes = await audio.read()
    stt_result = revolab_client.transcribe(
        audio_bytes=audio_bytes,
        filename=audio.filename or "attempt.webm",
        content_type=audio.content_type or "audio/webm",
        language=language or None,
    )
    transcript = stt_result.get("text", "")
    duration_s = stt_result.get("duration_s") or 0.0
    confidence = stt_result.get("confidence") or 0.0
    segments = stt_result.get("segments") or []
    detected_language = _normalize_detected_language(stt_result.get("language"), fallback=language or "en")

    result = analyze_delivery(transcript, duration_s, confidence, detected_language, segments=segments)
    persona_cfg = PERSONAS.get(persona) or next(iter(PERSONAS.values()))
    delivery_feedback = build_feedback_text(result, persona_cfg["tone"])

    content = score_content(question, transcript, category=category, persona_tone=persona_cfg["tone"])
    feedback_text = f"{delivery_feedback} On content: {content['tip']}"

    # Composite score — same formula the report view uses (scoreAttempt in
    # index.html), so a persisted answer always matches what the student saw.
    pace_component = 100 if result["pace_label"] == "good" else 72
    filler_component = max(0, 100 - result["filler_count"] * 15)
    delivery = (pace_component + filler_component + result["clarity_pct"]) / 3
    overall_score = round((delivery + content["content_score"]) / 2)

    record_attempt(
        mode=mode,
        language=detected_language,
        question=question,
        wpm=result["wpm"],
        filler_count=result["filler_count"],
        clarity_pct=result["clarity_pct"],
        pause_count=result["pause_count"],
        content_score=content["content_score"],
        score=overall_score,
        detected_language=detected_language,
    )

    return {
        "transcript": transcript,
        "tokens": result["tokens"],
        "wpm": result["wpm"],
        "pace_label": result["pace_label"],
        "filler_count": result["filler_count"],
        "clarity_pct": result["clarity_pct"],
        "duration_s": result["duration_s"],
        "pause_count": result["pause_count"],
        "longest_pause_s": result["longest_pause_s"],
        # raw segment timings so the UI can draw the actual speech timeline —
        # where you spoke, and where you went silent
        "segments": [
            {"start": round(s.get("start", 0), 2), "end": round(s.get("end", 0), 2), "text": s.get("text", "")}
            for s in segments
        ],
        "content_score": content["content_score"],
        "content_structure": content["structure"],
        "content_specificity": content["specificity"],
        "content_relevance": content["relevance"],
        "content_tip": content["tip"],
        "feedback_text": feedback_text,
        "detected_language": detected_language,
    }


@app.get("/api/speech-presets")
def api_speech_presets():
    """The two world-leader presets learners can pick from — never an
    arbitrary link, so the demo doesn't depend on whatever gets pasted in."""
    return [
        {"id": p["id"], "name": p["name"], "title": p["title"], "clip_label": p["clip_label"]}
        for p in PRESET_SPEAKERS.values()
    ]


@app.post("/api/analyze-speech")
async def api_analyze_speech(preset: str = Form(...)):
    """Learn from a real speech: fetch the fixed clip for this preset leader,
    transcribe it with Revolab STT, and measure it with the same delivery
    analytics used everywhere else, plus an LLM structural/rhetorical read —
    never the original audio/video, only the derived transcript and numbers
    leave this call. Cached after the first request per leader."""
    try:
        return analyze_preset(preset)
    except SpeechAnalysisError as e:
        raise HTTPException(400, str(e))
    except Exception:
        logger.exception("/api/analyze-speech failed for preset=%s", preset)
        raise HTTPException(502, "Could not analyze that speech right now. Try again in a moment.")


@app.post("/api/analyze-structure")
async def api_analyze_structure(transcript: str = Form(""), speaker_label: str = Form("you")):
    """The same LLM structural/rhetorical read used for the preset leaders,
    run on the learner's own transcript so the two are directly comparable."""
    return analyze_structure(transcript, speaker_label=speaker_label)


@app.post("/api/suggest-reply")
async def api_suggest_reply(
    question: str = Form(""),
    transcript: str = Form(""),
    language: str = Form("en"),
    category: str = Form(""),
):
    """A model answer to this exact question, on request — shown only when
    the learner asks to see one, never computed eagerly on every submission
    (that would slow down the one thing that must stay instant: seeing your
    own delivery numbers)."""
    return suggest_reply(question, transcript, language=language, category=category)


@app.get("/api/random-topic")
def api_random_topic(language: str = "en"):
    """One random Table Topic (the same bank The Podium draws from) for the
    learner to answer while trying to match a preset leader's structure."""
    idx = random.randrange(len(TABLE_TOPICS))
    return topic_for(idx, language)


@app.get("/api/history")
def api_history():
    """Every scored answer this student has given, plus the band-trajectory
    aggregate the home screen draws. Empty list on first run — the progress
    card simply stays hidden."""
    return get_history()


class SessionResultItem(BaseModel):
    question: str
    transcript: str = ""
    wpm: int
    filler_count: int
    clarity_pct: int
    content_score: int


class SessionSummaryRequest(BaseModel):
    language: str = "en"
    persona: str = "coach"
    results: list[SessionResultItem]


@app.post("/api/session-summary")
def api_session_summary(body: SessionSummaryRequest):
    persona_cfg = PERSONAS.get(body.persona) or next(iter(PERSONAS.values()))
    summary_text = generate_session_summary(
        persona_name=persona_cfg["name"],
        persona_tone=persona_cfg["tone"],
        language=body.language,
        results=[r.model_dump() for r in body.results],
    )
    return {"summary_text": summary_text}


app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
