"""Rule-based structure and content checks, used when no LLM is configured.

Every technique found comes with a quote cut straight out of the transcript
(by character span), so a claim like "you used a rule of three" is always
backed by words the learner really said. English and Bahasa Malaysia.
"""
from __future__ import annotations

import re

_SENT_RE = re.compile(r"[^.!?]+[.!?]?")
_WORD_RE = re.compile(r"[\w']+", re.UNICODE)

SIGNPOSTS = [
    # English
    "first of all", "firstly", "first,", "secondly", "second,", "thirdly", "finally",
    "in conclusion", "to conclude", "to sum up", "for example", "for instance",
    "in addition", "moreover", "on the other hand", "in my opinion", "that is why",
    # Bahasa Malaysia
    "pertama", "kedua", "ketiga", "akhir sekali", "kesimpulannya", "tuntasnya",
    "sebagai contoh", "contohnya", "selain itu", "tambahan pula", "pada pendapat saya",
    "oleh itu", "oleh yang demikian", "di samping itu",
]
EXAMPLE_MARKERS = ["for example", "for instance", "such as", "sebagai contoh", "contohnya", "misalnya"]
ANECDOTE_RE = re.compile(
    r"\b(when i was|i remember|i still remember|last (?:year|month|week)|once i|my (?:mother|father|friend|teacher)"
    r"|semasa saya|ketika saya|saya masih ingat|pengalaman saya|tahun lepas|minggu lepas)\b",
    re.IGNORECASE,
)
CONCESSION_RE = re.compile(
    r"\b(some (?:people )?(?:say|think|argue|believe)|admittedly|of course|it is true that|although|even though"
    r"|memang|walaupun|meskipun|ada yang (?:berkata|berpendapat|mengatakan))\b"
    r"[^.!?]{0,160}?\b(but|however|yet|tetapi|namun|akan tetapi)\b",
    re.IGNORECASE,
)
TRIPLE_RE = re.compile(
    r"\b([\w']+(?: [\w']+){0,3}), ([\w']+(?: [\w']+){0,3}),? (?:and|or|dan|atau) ([\w']+(?: [\w']+){0,3})",
    re.IGNORECASE,
)
ADDRESS_RE = re.compile(r"\b(you|your|anda|kamu|tuan-tuan|puan-puan|rakan-rakan)\b", re.IGNORECASE)
STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "is", "it", "that", "this", "i", "we", "you",
    "yang", "dan", "di", "ke", "itu", "ini", "saya", "kita", "untuk", "dengan", "adalah", "ada",
    "um", "uh", "erm", "eh", "ah",
}

GAP_SIGNPOST = "Never signposted a clear opening or close — try \"first… finally…\" (or \"pertama… akhir sekali…\")."
GAP_EXAMPLE = "No concrete example grounds the point — add one with \"for example…\" (or \"sebagai contoh…\")."
GAP_SHORT = "Too short to show any structure — aim for at least four or five sentences."


def _sentences(text: str) -> list[tuple[int, int]]:
    """(start, end) character spans of sentences that contain words."""
    return [(m.start(), m.end()) for m in _SENT_RE.finditer(text) if _WORD_RE.search(m.group(0))]


def _clip(text: str, start: int, end: int, limit: int = 140) -> str:
    quote = text[start:end].strip()
    if len(quote) > limit:
        quote = quote[:limit].rsplit(" ", 1)[0]
    return quote


def _first_words(text: str, span: tuple[int, int], n: int = 2) -> tuple[str, ...]:
    return tuple(w.lower() for w in _WORD_RE.findall(text[span[0]:span[1]])[:n])


def find_techniques(text: str) -> list[dict]:
    found: list[dict] = []
    lower = text.lower()
    sents = _sentences(text)

    # signposting: explicit verbal markers that structure the argument
    hits = [(lower.find(p), p) for p in SIGNPOSTS if lower.find(p) >= 0]
    if hits:
        pos, phrase = min(hits)
        sent = next((s for s in sents if s[0] <= pos < s[1]), (pos, pos + len(phrase)))
        found.append({"name": "signposting", "quote": _clip(text, *sent),
                      "note": f"\"{text[pos:pos + len(phrase)].strip(' ,')}\" tells the listener where you are in the argument."})

    # rule of three: "X, Y and Z"
    m = TRIPLE_RE.search(text)
    if m:
        found.append({"name": "rule of three", "quote": _clip(text, m.start(), m.end()),
                      "note": "Three parallel items give the line rhythm and make it memorable."})

    # anaphora: two neighbouring sentences opening with the same two words
    for a, b in zip(sents, sents[1:]):
        fa = _first_words(text, a)
        if len(fa) == 2 and fa == _first_words(text, b) and not set(fa) <= STOP:
            found.append({"name": "anaphora", "quote": _clip(text, a[0], b[1], 200),
                          "note": f"Repeating \"{' '.join(fa)}\" at the start of each line builds momentum."})
            break

    # rhetorical question
    q = next((s for s in sents if text[s[0]:s[1]].strip().endswith("?")), None)
    if q:
        found.append({"name": "rhetorical question", "quote": _clip(text, *q),
                      "note": "A question pulls the listener into thinking along with you."})

    # concession-then-rebuttal
    m = CONCESSION_RE.search(text)
    if m:
        found.append({"name": "concession-then-rebuttal", "quote": _clip(text, m.start(), m.end(), 200),
                      "note": "Granting the other side first makes your turn against it more convincing."})

    # personal anecdote
    m = ANECDOTE_RE.search(text)
    if m:
        sent = next((s for s in sents if s[0] <= m.start() < s[1]), (m.start(), m.end()))
        found.append({"name": "personal anecdote", "quote": _clip(text, *sent),
                      "note": "A real moment from your own life makes the abstract point concrete."})

    # direct address: speaking straight to the audience, at least twice
    addr = list(ADDRESS_RE.finditer(text))
    if len(addr) >= 2:
        sent = next((s for s in sents if s[0] <= addr[0].start() < s[1]), (addr[0].start(), addr[0].end()))
        found.append({"name": "direct address", "quote": _clip(text, *sent),
                      "note": "Talking to \"you\" makes the listener feel spoken to, not lectured."})

    # callback: a phrase from the opening returns in the closing sentence
    if len(sents) >= 3:
        open_words = [w.lower() for w in _WORD_RE.findall(text[sents[0][0]:sents[0][1]])]
        last = text[sents[-1][0]:sents[-1][1]].lower()
        for i in range(len(open_words) - 2):
            tri = open_words[i:i + 3]
            if set(tri) <= STOP:
                continue
            if re.search(r"\b" + r"\W+".join(map(re.escape, tri)) + r"\b", last):
                found.append({"name": "callback", "quote": _clip(text, *sents[-1]),
                              "note": f"Coming back to \"{' '.join(tri)}\" from your opening closes the loop."})
                break

    # every quote must be verbatim (it is, by construction — keep the guard anyway)
    return [t for t in found if t["quote"] and t["quote"].lower() in lower]


def analyze_structure(transcript: str) -> dict:
    text = (transcript or "").strip()
    if not text:
        return {"techniques": [], "gaps": ["No speech was recognized to analyze."], "summary": ""}
    techniques = find_techniques(text)
    names = {t["name"] for t in techniques}
    lower = text.lower()
    gaps = []
    if len(_WORD_RE.findall(text)) < 25:
        gaps.append(GAP_SHORT)
    if "signposting" not in names:
        gaps.append(GAP_SIGNPOST)
    if not any(m in lower for m in EXAMPLE_MARKERS) and "personal anecdote" not in names:
        gaps.append(GAP_EXAMPLE)
    n = len(techniques)
    summary = (f"{n} named technique{'s' if n != 1 else ''} found in your own words." if n
               else "No named technique found yet.")
    return {"techniques": techniques, "gaps": gaps[:2], "summary": summary}


def _level(points: float) -> str:
    return "high" if points >= 0.67 else ("medium" if points >= 0.34 else "low")


def score_content(question: str, transcript: str) -> dict:
    """Content score from three things that can be checked without an LLM:
    did you say enough, did you stay on the question's words, did you
    structure it. Deliberately simple and explainable."""
    words = [w.lower() for w in _WORD_RE.findall(transcript or "")]
    if not words:
        return {"structure": "low", "specificity": "low", "relevance": "low", "content_score": 0,
                "tip": "No answer was recognized to evaluate."}

    q_words = {w.lower() for w in _WORD_RE.findall(question or "") if len(w) > 3 and w.lower() not in STOP}
    overlap = len(q_words & set(words)) / len(q_words) if q_words else 0.5
    relevance = min(1.0, overlap * 2)                      # half the question's key words is plenty

    lower = (transcript or "").lower()
    specificity = 0.0
    if any(m in lower for m in EXAMPLE_MARKERS) or ANECDOTE_RE.search(lower):
        specificity += 0.6
    if re.search(r"\d", lower):
        specificity += 0.4
    specificity = min(1.0, specificity + min(0.4, len(words) / 200))

    n_signposts = sum(1 for p in SIGNPOSTS if p in lower)
    structure = min(1.0, n_signposts / 3)

    length = min(1.0, len(words) / 80)                     # ~40 s of speech
    score = round(100 * (0.25 * length + 0.25 * relevance + 0.25 * specificity + 0.25 * structure))

    weakest = min(
        [("structure", structure, "Signpost your answer: say your point, \"for example…\", then close with \"so…\"."),
         ("specificity", specificity, "Add one concrete example — a name, a number, a moment you remember."),
         ("relevance", relevance, "Tie your answer back to the question's own words so it clearly answers it."),
         ("length", length, "Say more: aim for 40 seconds to a minute — point, reason, example, close.")],
        key=lambda x: x[1],
    )
    return {
        "structure": _level(structure),
        "specificity": _level(specificity),
        "relevance": _level(relevance),
        "content_score": score,
        "tip": weakest[2],
    }
