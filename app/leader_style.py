"""Speak like a leader: named rhetorical techniques you can actually practise.

This replaces a runtime YouTube fetch that measured a clip and showed you the
numbers. That design had two problems: it broke the moment YouTube decided the
server looked like a bot (it does now, on any datacenter IP), and watching
someone else's numbers teaches you very little — you cannot practise a
statistic.

So the module inverts: instead of measuring them, it hands you one technique
they are known for, shows you what it sounds like, and asks you to use it.
Whether you actually pulled it off is judged by rhetoric_analysis.py, the same
verbatim-quote-checked detector used everywhere else — so the claim "you used
anaphora" is always backed by words you really said.

What is asserted here, and what is not
--------------------------------------
Technique attributions are documented characteristics of these speakers'
public rhetoric. Delivery targets are the well-established range for prepared
oratory in general (deliberately slower than conversation, near-zero fillers,
pauses used for emphasis) — they are NOT measurements of a particular speech,
and are never presented as such. No number here is dressed up as something a
microphone measured. The only measured numbers in this feature are yours.

`example` lines are labelled by kind:
  quote       — a widely documented verbatim line from that speaker
  illustration — written here to demonstrate the shape, attributed to nobody
"""
from __future__ import annotations

# Delivery targets for prepared oratory. General public-speaking guidance, not
# a measurement of any one speech — worded that way everywhere it surfaces.
ORATORY_TARGETS = {
    "wpm": (100, 140),
    "wpm_note": "Prepared oratory runs deliberately slower than conversation — "
                "room for a point to land.",
    "filler_ceiling": 2,
    "filler_note": "Rehearsed speech carries almost no 'um' — a pause does that work instead.",
    "pause_note": "Silence is a tool here: a beat before the key phrase, not a stumble.",
}

# Technique keys must match names rhetoric_analysis.TECHNIQUE_GLOSSARY detects,
# so "did they use it?" is answered by the existing verbatim-checked detector.
LEADER_STYLES = {
    "obama": {
        "id": "obama",
        "name": "Barack Obama",
        "title": "44th President of the United States",
        "known_for": "Cadence and structure — short parallel clauses, a deliberate pause "
                     "before the line that matters, and personal stories that open into a "
                     "shared principle.",
        "techniques": [
            {
                "key": "anaphora",
                "name": "Anaphora",
                "what": "Open several sentences in a row with the same words.",
                "why": "The repetition builds rhythm, and the audience feels the ending "
                       "coming before it arrives.",
                "example": "Yes, we can.",
                "example_kind": "quote",
                "example_note": "The refrain he returned to across the 2008 campaign.",
                "drill": "Start three sentences in a row with the same two or three words.",
            },
            {
                "key": "rule of three",
                "name": "Rule of three",
                "what": "Group your point into three parallel parts.",
                "why": "Two feels incomplete, four loses the shape — three is the smallest "
                       "group that sounds deliberate.",
                "example": "Show up. Dive in. Stay at it.",
                "example_kind": "quote",
                "example_note": "From the 2017 farewell address in Chicago.",
                "drill": "Give your reason as exactly three short parallel phrases.",
            },
            {
                "key": "personal anecdote",
                "name": "Story into principle",
                "what": "Start with one specific person or moment, then widen it into the "
                        "general point.",
                "why": "The concrete detail earns attention that an abstract claim cannot.",
                "example": "I met a nurse in Kuala Lumpur who works two shifts and still walks "
                           "her mother to the clinic every Sunday. That is what care actually "
                           "costs — and who pays it.",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: one concrete person, then the wider claim.",
                "drill": "Open with one specific person or moment, then say what it proves.",
            },
            {
                "key": "concession-then-rebuttal",
                "name": "Concede, then turn",
                "what": "Grant the other side's strongest point honestly — then explain why "
                        "yours still stands.",
                "why": "Conceding first makes you sound fair, so the rebuttal lands harder.",
                "example": "It is true that this will cost money, and I will not pretend "
                           "otherwise. But the price of doing nothing is paid every single day, "
                           "quietly, by the people who can least afford it.",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: real concession, then the turn.",
                "drill": "Say 'It is true that…' then turn it with 'But…'.",
            },
        ],
    },
    "mahathir": {
        "id": "mahathir",
        "name": "Tun Dr Mahathir Mohamad",
        "title": "4th & 7th Prime Minister of Malaysia",
        "known_for": "Plain, declarative sentences and blunt framing — questions put "
                     "straight to the audience, and an argument built on stated principle "
                     "rather than ornament.",
        "techniques": [
            {
                "key": "rhetorical question",
                "name": "Rhetorical question",
                "what": "Put the question to the room instead of stating the claim.",
                "why": "It makes the listener reach the conclusion themselves, so they own it.",
                "example": "If we know the cost, and we know the cure, then what exactly are "
                           "we waiting for?",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: a question that answers itself.",
                "drill": "Ask the room one question you do not then answer directly.",
            },
            {
                "key": "direct address",
                "name": "Direct address",
                "what": "Speak straight to the listener — 'you', or name who you mean.",
                "why": "It removes the distance a formal speech creates and makes the point "
                       "personal.",
                "example": "You already know what needs to change. The question is whether "
                           "you will say it out loud.",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: second person, no hedging.",
                "drill": "Address the listener as 'you' at least twice.",
            },
            {
                "key": "signposting",
                "name": "Signposting",
                "what": "Mark the structure out loud — first, second, finally.",
                "why": "A listener cannot re-read you. Naming the parts is how they follow.",
                "example": "There are three problems here. First, the cost. Second, the delay. "
                           "And finally, the one nobody wants to name: who benefits.",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: the map stated before the journey.",
                "drill": "Say 'first', 'second' and 'finally' as you move through your points.",
            },
            {
                "key": "callback",
                "name": "Callback",
                "what": "Return at the end to an image or phrase you used at the start.",
                "why": "It makes a speech feel finished rather than merely stopped.",
                "example": "I began by asking what we are waiting for. We are waiting for "
                           "ourselves — and we have waited long enough.",
                "example_kind": "illustration",
                "example_note": "Written to show the shape: the opening line, returned to.",
                "drill": "End by returning to the exact words you opened with.",
            },
        ],
    },
}


def leader_list() -> list[dict]:
    """The pickable speakers, without the full technique payload."""
    return [
        {"id": s["id"], "name": s["name"], "title": s["title"], "known_for": s["known_for"],
         "technique_count": len(s["techniques"])}
        for s in LEADER_STYLES.values()
    ]


def leader(leader_id: str) -> dict | None:
    return LEADER_STYLES.get(leader_id)


def technique(leader_id: str, key: str) -> dict | None:
    spk = LEADER_STYLES.get(leader_id)
    if not spk:
        return None
    return next((t for t in spk["techniques"] if t["key"] == key), None)


def score_attempt(technique_key: str, structure: dict, delivery: dict) -> dict:
    """Did the learner actually land the technique, and how did their delivery
    sit against the oratory targets?

    `structure` is rhetoric_analysis.analyze_structure output for THEIR words —
    every technique in it is already backed by a verbatim quote from their own
    transcript, so "you used it" is never a guess. Delivery numbers are their
    real measured ones; only the target band comes from this module.
    """
    found = next(
        (t for t in (structure or {}).get("techniques", [])
         if technique_key.lower() in (t.get("name", "") or "").lower()
         or (t.get("name", "") or "").lower() in technique_key.lower()),
        None,
    )
    lo, hi = ORATORY_TARGETS["wpm"]
    wpm = delivery.get("wpm", 0) or 0
    fillers = delivery.get("filler_count", 0) or 0
    return {
        "landed": bool(found),
        "evidence": (found or {}).get("quote", ""),
        "evidence_note": (found or {}).get("note", ""),
        "other_techniques": [t for t in (structure or {}).get("techniques", []) if t is not found],
        "pace": {
            "value": wpm,
            "target": [lo, hi],
            "verdict": "in range" if lo <= wpm <= hi else ("fast" if wpm > hi else "slow"),
            "note": ORATORY_TARGETS["wpm_note"],
        },
        "fillers": {
            "value": fillers,
            "target": ORATORY_TARGETS["filler_ceiling"],
            "verdict": "in range" if fillers <= ORATORY_TARGETS["filler_ceiling"] else "over",
            "note": ORATORY_TARGETS["filler_note"],
        },
    }
