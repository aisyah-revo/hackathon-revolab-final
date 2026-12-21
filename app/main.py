import logging
import random

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import revolab_client
from .analytics import analyze_delivery, build_feedback_text
from .content_scoring import LLM_ENABLED, score_content, suggest_reply
from .conversation import generate_followup, generate_session_summary
from .history import get_history, record_attempt
from .topics import TABLE_TOPICS, topic_for
from .prompts import LANGUAGE_NAMES, PERSONAS, PROMPTS
from .rhetoric_analysis import analyze_structure
from .leader_style import ORATORY_TARGETS, leader, leader_list, score_attempt

app = FastAPI(title="Residuals — speaking coach (hackathon project)")

logger = logging.getLogger("speakup")

_voices_cache: list[dict] | None = None

MAX_SPEAK_CHARS = 1200          # longest line the app itself speaks is ~600
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # ~10 min of webm/opus; answers are 1-2 min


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


@app.get("/api/config")
def api_config():
    """What this deployment can do — the page hides model answers without an LLM."""
    return {"llm": LLM_ENABLED}


@app.get("/api/health")
def api_health():
    return {"ok": True}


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
    # Public deployment: every call spends Revolab credits, so this must not
    # double as an open TTS proxy for arbitrary long text.
    if len(text) > MAX_SPEAK_CHARS:
        raise HTTPException(413, f"Text too long (max {MAX_SPEAK_CHARS} characters).")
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
    client_id: str = Form(""),
):
    """language is used as an STT hint when given. Either way, every
    downstream step — filler-word list, content-scoring language, TTS voice —
    uses the language Revolab STT actually detected, never the hint, so a
    hint mismatch degrades transcription accuracy at worst, never correctness
    of the feedback."""
    audio_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Recording too long.")
    if not audio_bytes:
        raise HTTPException(400, "Empty recording.")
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
        client_id=client_id,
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


@app.get("/api/leaders")
def api_leaders():
    """The speakers you can practise after, and what each is known for."""
    return leader_list()


@app.get("/api/leader/{leader_id}")
def api_leader(leader_id: str):
    """One speaker's full technique set — what each technique is, why it
    works, what it sounds like, and the drill instruction for practising it."""
    spk = leader(leader_id)
    if not spk:
        raise HTTPException(404, "No such speaker.")
    return {**spk, "targets": ORATORY_TARGETS}


@app.post("/api/score-technique")
async def api_score_technique(
    technique_key: str = Form(...),
    transcript: str = Form(""),
    wpm: int = Form(0),
    filler_count: int = Form(0),
):
    """Did this attempt actually land the technique? Judged by the same
    verbatim-quote-checked detector used everywhere else, so the verdict is
    always backed by words the learner really said."""
    structure = analyze_structure(transcript, speaker_label="you")
    result = score_attempt(technique_key, structure,
                           {"wpm": wpm, "filler_count": filler_count})
    return {**result, "structure": structure}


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


@app.post("/api/analyze-structure")
async def api_analyze_structure(
    transcript: str = Form(""),
    speaker_label: str = Form("you"),
):
    """Named rhetorical techniques in the learner's own transcript, each backed
    by a verbatim quote, plus the biggest structural gap. Called by the
    'critique + model answer' button on every report."""
    return analyze_structure(transcript, speaker_label=speaker_label or "you")


@app.get("/api/history")
def api_history(client_id: str = ""):
    """Every scored answer this student has given, plus the band-trajectory
    aggregate the home screen draws. Empty list on first run — the progress
    card simply stays hidden."""
    return get_history(client_id)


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
