"""Structural/rhetorical analysis via the local vLLM — what actually makes a
speaker's structure work, named and evidenced, not a vague "good job."
Complements the deterministic delivery analytics (pace/fillers/pauses/
clarity) the same way content_scoring.py complements them for practice
answers: an LLM judgment call layered on top of real signal, never a
replacement for it, and it fails soft if the LLM is unreachable.

Every named technique must be backed by a verbatim quote from the transcript
— a quote that doesn't actually appear in what was said is dropped before it
ever reaches the UI, so a hallucinated "structure" claim can't stand in for
real evidence.
"""
from __future__ import annotations

import json
import re

import requests

from . import rules
from .content_scoring import LLM_ENABLED, VLLM_BASE_URL, VLLM_MODEL, strip_thinking

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)

FALLBACK = {
    "techniques": [],
    "gaps": ["Structural analysis is unavailable right now — the delivery numbers above still apply."],
    "summary": "",
}

# Named, teachable techniques — the same kind of named-technique framing PREP
# already gives the signposting drill, extended to the rhetorical devices
# real orators actually use.
TECHNIQUE_GLOSSARY = (
    "rule of three (three parallel items/clauses for rhythm and emphasis), "
    "anaphora (repeating the same opening words across sentences), "
    "direct address (speaking straight to \"you\" or naming the audience), "
    "concession-then-rebuttal (acknowledging a counterpoint, then complicating or rejecting it), "
    "callback (returning to an earlier word/image later for closure), "
    "rhetorical question (a question asked for effect, not answered literally), "
    "personal anecdote (a specific, concrete story grounding an abstract point), "
    "signposting (explicit verbal markers like \"first\", \"in addition\", \"in conclusion\" that structure the argument)"
)


def analyze_structure(transcript: str, speaker_label: str = "the speaker") -> dict:
    """Up to 4 named techniques this transcript actually shows evidence for,
    plus the single biggest structural gap. Never invented — every quote is
    checked against the real transcript before being returned."""
    if not transcript or not transcript.strip():
        return {"techniques": [], "gaps": ["No speech was recognized to analyze."], "summary": ""}
    if not LLM_ENABLED:
        return rules.analyze_structure(transcript)

    prompt = (
        f"Transcript of {speaker_label}:\n\"{transcript}\"\n\n"
        "Analyze the STRUCTURE of this speech excerpt — not delivery (pace/fillers), "
        f"structure and rhetoric only. Look for these named techniques: {TECHNIQUE_GLOSSARY}.\n\n"
        "Return ONLY a JSON object with keys:\n"
        "techniques: a list of up to 4 objects {name, quote, note} for techniques you can "
        "actually find evidence for in the transcript — quote MUST be a short exact excerpt "
        "copied verbatim from the transcript (no paraphrasing), note is one short sentence on "
        "why it works here. Empty list if you can't find real evidence for any.\n"
        "gaps: a list of up to 2 short sentences naming the single biggest missed structural "
        "opportunity in THIS transcript (e.g. 'Never signposted a clear opening or close', "
        "'No concrete example grounds the argument') — specific, not generic advice.\n"
        "summary: one short sentence describing the overall structural shape of the excerpt."
    )

    try:
        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a strict JSON API analyzing speech structure. Reply with "
                            "ONLY a JSON object, no markdown, no explanation. Never invent "
                            "quotes — every quote must be copied verbatim from the given "
                            "transcript. /no_think"
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 500,
                "temperature": 0.3,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=20,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = _JSON_RE.search(raw)
        if not match:
            return rules.analyze_structure(transcript)
        parsed = json.loads(match.group(0))

        transcript_lower = transcript.lower()
        techniques = parsed.get("techniques") or []
        verified = [
            t
            for t in techniques
            if isinstance(t, dict) and t.get("name") and t.get("quote") and t["quote"].lower() in transcript_lower
        ][:4]

        return {
            "techniques": verified,
            "gaps": [g for g in (parsed.get("gaps") or []) if isinstance(g, str)][:2],
            "summary": parsed.get("summary", "") if isinstance(parsed.get("summary", ""), str) else "",
        }
    except Exception:
        return rules.analyze_structure(transcript)
