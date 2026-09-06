"""Delivery analytics for an open-ended spoken answer.

No target text to match against — this scores HOW something was said
(pace, filler words, clarity, hesitation), using real STT output
(duration_s, confidence, diarized segments) rather than a plain transcript
diff.
"""

import re

_WORD_RE = re.compile(r"[\w']+", re.UNICODE)

FILLERS = {
    "en": {"um", "umm", "uh", "uhh", "er", "erm", "like", "youknow"},
    "ms": {"eh", "emm", "err", "errr", "ha"},
}

# A gap between two speech segments longer than this reads as a hesitation
# pause, not just a natural breath between sentences.
PAUSE_THRESHOLD_S = 1.2


def _tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def _analyze_pauses(segments: list[dict] | None) -> dict:
    if not segments or len(segments) < 2:
        return {"pause_count": 0, "longest_pause_s": 0.0}

    gaps = []
    for prev, nxt in zip(segments, segments[1:]):
        gap = nxt.get("start", 0) - prev.get("end", 0)
        if gap > 0:
            gaps.append(gap)

    long_pauses = [g for g in gaps if g >= PAUSE_THRESHOLD_S]
    return {
        "pause_count": len(long_pauses),
        "longest_pause_s": round(max(gaps), 1) if gaps else 0.0,
    }


def analyze_delivery(
    transcript: str,
    duration_s: float,
    confidence: float,
    language: str,
    segments: list[dict] | None = None,
) -> dict:
    words = _tokenize(transcript)
    fillers = FILLERS.get(language, FILLERS["en"])

    tokens = [{"word": w, "status": "filler" if w in fillers else "normal"} for w in words]
    filler_count = sum(1 for t in tokens if t["status"] == "filler")

    word_count = len(words)
    minutes = max(duration_s / 60.0, 1 / 60)
    wpm = round(word_count / minutes)

    if wpm < 100:
        pace_label = "slow"
    elif wpm <= 160:
        pace_label = "good"
    else:
        pace_label = "fast"

    clarity_pct = round((confidence or 0) * 100)
    pause_info = _analyze_pauses(segments)

    return {
        "tokens": tokens,
        "word_count": word_count,
        "duration_s": round(duration_s, 1),
        "wpm": wpm,
        "pace_label": pace_label,
        "filler_count": filler_count,
        "clarity_pct": clarity_pct,
        "pause_count": pause_info["pause_count"],
        "longest_pause_s": pause_info["longest_pause_s"],
    }


def build_feedback_text(result: dict, persona_tone: str) -> str:
    condescending = "condescending" in persona_tone.lower()

    if result["word_count"] == 0:
        return (
            "Nothing. You said absolutely nothing. That's certainly a choice — check your microphone and, ideally, use words next time."
            if condescending
            else "Hmm, I didn't catch anything that time — make sure your mic is working and give it another go."
        )

    wpm = result["wpm"]
    pace_label = result["pace_label"]
    fillers = result["filler_count"]
    clarity = result["clarity_pct"]

    parts = []

    if pace_label == "fast":
        parts.append(
            f"{wpm} words a minute — were you racing somewhere, or just hoping I wouldn't notice the content?"
            if condescending
            else f"Nice energy! You spoke at about {wpm} words a minute, a little fast."
        )
        parts.append("Slow down. I can't dock points for something I can't understand." if condescending else "A few deliberate pauses would help listeners keep up.")
    elif pace_label == "slow":
        parts.append(
            f"Only {wpm} words a minute. Did you fall asleep partway through your own answer?"
            if condescending
            else f"You spoke calmly, about {wpm} words a minute."
        )
        parts.append("Find some energy from somewhere." if condescending else "A touch more energy would make it land even better.")
    else:
        parts.append(
            f"{wpm} words a minute. Acceptable. Don't let it go to your head."
            if condescending
            else f"Great pacing, right around {wpm} words a minute."
        )

    if fillers >= 5:
        parts.append(
            f"{fillers} filler words. 'Um' is not a personality, try again." if condescending
            else f"I noticed {fillers} filler words like um or uh, worth trimming those down."
        )
    elif fillers > 0:
        parts.append(
            f"{fillers} filler word{'s' if fillers != 1 else ''}. Marginally tolerable." if condescending
            else f"Just {fillers} filler word{'s' if fillers != 1 else ''}, barely noticeable."
        )
    else:
        parts.append("No filler words. Shocking. Almost impressive." if condescending else "Zero filler words, that was really clean.")

    if clarity < 70:
        parts.append("Enunciate. I shouldn't have to strain to understand you." if condescending else "Try speaking a bit more clearly so it's easy to follow.")

    longest_pause = result.get("longest_pause_s", 0.0)
    pause_count = result.get("pause_count", 0)
    if pause_count >= 2:
        parts.append(
            f"You also went silent {pause_count} times, up to {longest_pause} seconds. Were you waiting for applause?"
            if condescending
            else f"I noticed {pause_count} longer pauses, one around {longest_pause} seconds — a quick 'let me think for a second' fills that gap more confidently than silence."
        )
    elif pause_count == 1:
        parts.append(
            f"There was also a {longest_pause}-second silence in there. Riveting." if condescending
            else f"There was a {longest_pause}-second pause partway through — totally fine once, just notice it."
        )

    return " ".join(parts)
