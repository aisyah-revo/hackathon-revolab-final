"""Content-quality scoring via a locally hosted LLM (OpenAI-compatible).

Complements the deterministic delivery analytics (pace/fillers/clarity) with
a judgment call only an LLM can make: did the answer actually address the
question, was it specific, was it structured. If the LLM call fails or
returns something unparseable, we fail soft — content scoring is a bonus on
top of the delivery loop, never a blocker for it.
"""

import json
import os
import re

import requests

from . import rules

# Optional. Unset (the default) means no LLM: content and structure are scored
# by the rules in app/rules.py and model answers are switched off.
VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "").rstrip("/")
VLLM_MODEL = os.environ.get("VLLM_MODEL", "Qwen/Qwen3-8B")
LLM_ENABLED = bool(VLLM_BASE_URL)

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)
_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)
_THINK_CLOSE_RE = re.compile(r"^.*?</think>\s*", re.DOTALL)


def strip_thinking(text: str) -> str:
    """Qwen3-style models emit reasoning before the real answer, closed with
    </think> — the opening <think> is often a chat-template prefix that never
    shows up in `content`, so match on the close alone as a backstop."""
    text = text or ""
    if "<think>" in text and "</think>" in text:
        return _THINK_RE.sub("", text)
    if "</think>" in text:
        return _THINK_CLOSE_RE.sub("", text)
    return text

FALLBACK = {
    "structure": "medium",
    "specificity": "medium",
    "relevance": "medium",
    "content_score": 70,
    "tip": "Content scoring is unavailable right now — delivery feedback above still applies.",
}


def score_content(question: str, transcript: str, category: str = "", persona_tone: str = "") -> dict:
    if not LLM_ENABLED:
        return rules.score_content(question, transcript)
    if not transcript.strip():
        return {
            "structure": "low",
            "specificity": "low",
            "relevance": "low",
            "content_score": 0,
            "tip": "No answer was recognized to evaluate.",
        }

    is_behavioral = category.strip().lower() == "interview"
    star_instruction = (
        "\n\nThis is a behavioral interview question, so judge 'structure' specifically "
        "against the STAR method: Situation, Task, Action, Result. Your tip MUST name the "
        "single weakest or missing STAR component by name (e.g. 'You never stated the "
        "Result — always end with the outcome') rather than a generic structure comment. "
        "If all four are present, say so and suggest tightening whichever is weakest."
        if is_behavioral
        else ""
    )
    tone_instruction = f"\n\nWrite the tip in a {persona_tone} tone." if persona_tone else ""
    tone_instruction += (
        " Write the tip in English regardless of what language the question or "
        "answer used — it's spoken back through an English voice."
    )

    prompt = (
        f"Question: {question}\n"
        f"Answer transcript: {transcript}\n\n"
        "Evaluate this answer's CONTENT quality only (ignore filler words, pace, "
        "or delivery — that's scored separately). Judge whether it actually "
        "answers the question, whether it's specific and concrete (not vague "
        f"generalities), and whether it's clearly structured.{star_instruction}{tone_instruction}\n\n"
        "Return ONLY a JSON object with keys: "
        'structure ("low"/"medium"/"high"), '
        'specificity ("low"/"medium"/"high"), '
        'relevance ("low"/"medium"/"high"), '
        "content_score (integer 0-100), "
        "tip (one short sentence of coaching advice about the content, not delivery, "
        "written in the requested tone)."
    )

    try:
        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a strict JSON API. Reply with ONLY a JSON object, no markdown, no explanation. /no_think"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.2,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=12,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = _JSON_RE.search(raw)
        if not match:
            return rules.score_content(question, transcript)
        parsed = json.loads(match.group(0))

        return {
            "structure": parsed.get("structure", "medium"),
            "specificity": parsed.get("specificity", "medium"),
            "relevance": parsed.get("relevance", "medium"),
            "content_score": int(parsed.get("content_score", 70)),
            "tip": parsed.get("tip", FALLBACK["tip"]),
        }
    except Exception:
        return rules.score_content(question, transcript)


REPLY_FALLBACK = {
    "suggested_reply": "",
    "note": "A model answer isn't available right now — the delivery and content feedback above still apply.",
}


def suggest_reply(question: str, transcript: str, language: str = "en", category: str = "") -> dict:
    """A short model answer to this exact question, in the question's own
    language — not generic advice, an actual example the learner can compare
    their own answer against. On request only (never blocks a submission);
    fails soft to a neutral note if the LLM is unreachable."""
    if not LLM_ENABLED or not question.strip():
        return dict(REPLY_FALLBACK)

    lang_name = "Bahasa Malaysia" if language == "ms" else "English"
    is_behavioral = category.strip().lower() == "interview"
    structure_hint = (
        "Structure it with STAR: Situation, Task, Action, Result — make sure the Result is concrete."
        if is_behavioral
        else "Structure it with PREP: make the Point, give a Reason, add a concrete Example, then restate the Point to close."
    )

    prompt = (
        f"Question: {question}\n"
        f"(For context only, a learner's own attempt — do not quote or repeat it: "
        f"\"{transcript[:400]}\")\n\n"
        f"Write a strong MODEL answer to this exact question, in {lang_name}, as if spoken "
        f"aloud — conversational, not written. Two to four sentences. {structure_hint} Be "
        "specific and concrete — invent a plausible, realistic detail if needed, never vague "
        "or generic.\n\n"
        "Return ONLY a JSON object with keys: "
        f"suggested_reply (the model answer, in {lang_name}), "
        "note (one short sentence, in English, naming the technique this model answer uses "
        "and why, e.g. 'Uses STAR and names a concrete Result instead of stopping at the Action.')."
    )

    try:
        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a strict JSON API. Reply with ONLY a JSON object, no markdown, no explanation. /no_think"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 300,
                "temperature": 0.4,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=15,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = _JSON_RE.search(raw)
        if not match:
            return dict(REPLY_FALLBACK)
        parsed = json.loads(match.group(0))
        reply = parsed.get("suggested_reply", "")
        if not isinstance(reply, str) or not reply.strip():
            return dict(REPLY_FALLBACK)
        return {
            "suggested_reply": reply.strip(),
            "note": parsed.get("note", "") if isinstance(parsed.get("note", ""), str) else "",
        }
    except Exception:
        return dict(REPLY_FALLBACK)
