"""Turns the fixed question bank into one continuing conversation.

Instead of jumping to a random unrelated question every turn, the persona
follows up on what the candidate actually said — the same "one agent, one
conversation, remembers what it heard" idea as a real interviewer, just
implemented as turn-based request/response since Revolab's STT/TTS are
synchronous, not a live duplex stream.
"""

import json
import random
import re

import requests

from .content_scoring import LLM_ENABLED, VLLM_BASE_URL, VLLM_MODEL, strip_thinking
from .prompts import PROMPTS

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def _fallback_question(language: str, category: str | None) -> dict:
    pool = PROMPTS.get(language, PROMPTS["en"])
    candidates = [p for p in pool if p["category"] == category] or pool
    return dict(random.choice(candidates))


def generate_followup(
    language: str,
    category: str,
    previous_question: str,
    previous_transcript: str,
    persona_tone: str,
) -> dict:
    if not LLM_ENABLED or not previous_transcript.strip():
        return _fallback_question(language, category)

    lang_name = "Bahasa Malaysia" if language == "ms" else "English"
    prompt = (
        f"You are an interviewer with a {persona_tone} tone, conducting a {category.lower()} "
        f"practice session in {lang_name}.\n\n"
        f'You just asked: "{previous_question}"\n'
        f'The candidate answered: "{previous_transcript}"\n\n'
        "Ask ONE natural follow-up question that references something specific the "
        "candidate said — probe deeper into it, the way a real interviewer would, "
        "rather than changing topic. Keep it to one sentence, in "
        f"{lang_name}, matching the {persona_tone} tone.\n\n"
        'Return ONLY a JSON object: {"question": "..."}'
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
                "max_tokens": 150,
                "temperature": 0.6,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=12,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = _JSON_RE.search(raw)
        if not match:
            return _fallback_question(language, category)
        parsed = json.loads(match.group(0))
        question = (parsed.get("question") or "").strip()
        if not question:
            return _fallback_question(language, category)
        return {"category": category, "text": question}
    except Exception:
        return _fallback_question(language, category)


def generate_session_summary(
    persona_name: str,
    persona_tone: str,
    language: str,
    results: list[dict],
) -> str:
    lang_name = "Bahasa Malaysia" if language == "ms" else "English"
    transcript_lines = "\n".join(
        f'{i+1}. Q: "{r["question"]}" -> A: "{r.get("transcript", "")}" '
        f'(WPM {r["wpm"]}, fillers {r["filler_count"]}, clarity {r["clarity_pct"]}%, content {r["content_score"]}/100)'
        for i, r in enumerate(results)
    )
    prompt = (
        f"You are {persona_name}, an interviewer with a {persona_tone} tone, wrapping up "
        f"a practice session in {lang_name}. Here is the full session:\n\n{transcript_lines}\n\n"
        "Give a short closing remark (2-3 sentences, spoken aloud) in "
        f"{lang_name}, in a {persona_tone} tone: mention one genuine strength across "
        "the session and the single biggest thing to work on, referencing specifics "
        "from the answers where possible. Speak directly to the candidate.\n\n"
        'Return ONLY a JSON object: {"summary": "..."}'
    )

    try:
        if not LLM_ENABLED:
            raise RuntimeError("no LLM configured")
        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a strict JSON API. Reply with ONLY a JSON object, no markdown, no explanation. /no_think"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 250,
                "temperature": 0.5,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=15,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = _JSON_RE.search(raw)
        if not match:
            raise ValueError("no json in response")
        parsed = json.loads(match.group(0))
        summary = (parsed.get("summary") or "").strip()
        if not summary:
            raise ValueError("empty summary")
        return summary
    except Exception:
        avg_score = round(sum(r["content_score"] for r in results) / len(results))
        return (
            f"That's the end of the session. You averaged {avg_score} out of 100 on content "
            "across your answers — keep practicing and review the report card for specifics."
        )
