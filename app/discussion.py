"""Speaking-club content: the Toastmasters-style room simulation.

The centrepiece of Residuals is The Podium. A live, structured
meeting in Bahasa Malaysia (or English) with the ingredients a Toastmasters
meeting has: a Toastmaster of the Evening to host, a Table Topic the learner
is called on to speak to, and the role reports that follow — an Ah-Counter
who counted every "um", and an Evaluator who commends, recommends and
challenges. Those reports are grounded in what Revolab STT actually measured
during the speech, never invented.

Topics mirror the solo signposting-drill themes (Alam Sekitar, Teknologi,
Pendidikan, Kesihatan) so the journey is coherent: drill a theme alone, then
give an impromptu speech on that same theme live. Each topic carries both
language variants; the token endpoint picks the one matching the room's
language.

Scoring note: the reported level is an estimate on a CEFR-style ladder
(A1–C1), derived from measured delivery plus content — labelled an estimate
everywhere it is shown.
"""

# One Table Topic per speaking theme, each in both languages. Open,
# opinion-shaped questions — the kind you can hold a room with for one to
# two minutes without preparation.
TABLE_TOPICS = [
    {
        "theme": "Alam Sekitar",
        "ms": {
            "question": "Jika anda boleh selesaikan satu masalah alam sekitar di Malaysia dalam semalam, yang mana satu anda pilih — dan kenapa?",
        },
        "en": {
            "question": "If you could fix one environmental problem in Malaysia overnight, which would you pick — and why?",
        },
    },
    {
        "theme": "Teknologi",
        "ms": {
            "question": "Telefon pintar: alat belajar atau punca gangguan? Berikan pendapat anda dengan satu contoh.",
        },
        "en": {
            "question": "Smartphones: learning tool or distraction? Make your case with one example.",
        },
    },
    {
        "theme": "Pendidikan",
        "ms": {
            "question": "Apakah satu kemahiran yang patut diajar di semua sekolah tetapi belum diajar? Mengapa ia penting?",
        },
        "en": {
            "question": "What is one skill every school should teach but doesn't? Why does it matter?",
        },
    },
    {
        "theme": "Kesihatan",
        "ms": {
            "question": "Bagaimana rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa? Kongsikan idea anda.",
        },
        "en": {
            "question": "How can Malaysians live healthier without spending a sen? Share your idea.",
        },
    },
]

# Table Topics run one to two minutes — the on-screen brief tells the
# learner the same window the Timer role reports against.
SPEECH_WINDOW_S = (60, 120)

# The three club roles, one Revolab voice each. Distinct voices carry the
# meeting: you always know whether the host, the Ah-Counter or the Evaluator
# has the floor.
CLUB_ROLES = [
    {
        "name": "Ahmad",
        "role": {"ms": "Toastmaster Malam Ini", "en": "Toastmaster of the Evening"},
        "voice": "ahmad-642668a6",
        "style": (
            "warm, polished emcee; opens the meeting with energy, keeps the "
            "agenda moving, makes the speaker feel like the star of the room"
        ),
    },
    {
        "name": "Wei Ling",
        "role": {"ms": "Ah-Counter", "en": "Ah-Counter"},
        "voice": "angel-e67ca253",
        "style": (
            "a sharp, playful contrarian in the discussion: takes the opposite "
            "side of the speaker's point, asks pointed questions, dares them to "
            "keep talking and defend their case — her counts live in the report, "
            "never spoken aloud in the room"
        ),
    },
    {
        "name": "Ravi",
        "role": {"ms": "Evaluator", "en": "Evaluator"},
        "voice": "peter-aa4355f2",
        "style": (
            "devil's advocate in the discussion: presses the weakest link in "
            "the speaker's argument, demands concrete examples, pushes them to "
            "close stronger — his formal evaluation lives in the report, not "
            "the room"
        ),
    },
]


def topic_for(topic_index: int, language: str = "ms") -> dict:
    """The Table Topic in the room's language ('ms' gives the Bahasa Malaysia
    variant; anything else English) — same index the agent receives, so the
    on-screen brief and the meeting always agree."""
    entry = TABLE_TOPICS[topic_index % len(TABLE_TOPICS)]
    topic = entry["ms"] if language == "ms" else entry["en"]
    return {"theme": entry["theme"], "question": topic["question"]}


# --------------------------------------------------------------------------
# The host's opener, pre-generated and cached
#
# The first thing a learner hears at The Podium cannot depend on the two
# flakiest links in the chain (a shared-GPU vLLM and the TTS API): if the
# room opens in silence, the meeting feels broken no matter what follows.
# So each topic's opener — the host's welcome + agenda + the Table Topic —
# is generated once (LLM text, Revolab TTS audio) and stored on disk under
# data/opener_cache/. The API server pre-warms every topic x language pair
# at startup; the live agent plays the cached WAV directly as an audio
# track on session start. Live generation remains as the fallback.
# --------------------------------------------------------------------------
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
OPENER_CACHE_DIR = _PROJECT_ROOT / "data" / "opener_cache"

# Same instruction the live on_enter path uses, so a cached opener and a
# live opener are indistinguishable in character.
def _opener_prompt(topic: dict, language: str) -> str:
    lang_note = "in Bahasa Malaysia" if language == "ms" else "in English"
    return (
        f"You are {CLUB_ROLES[0]['name']}, the Toastmaster of the Evening, running the meeting "
        f"{lang_note}. Open the meeting like a real emcee: welcome everyone warmly, "
        "announce tonight's agenda in one breath (a Table Topic, then role reports), "
        f"then present tonight's Table Topic — read this question out exactly: "
        f"\"{topic['question']}\" — and hand the floor to the speaker with "
        "encouragement. Four or five sentences total, no name prefix. /no_think"
    )

# A fixed template for the rare case where the LLM is unreachable when the
# cache is being built — a warm, correct opener beats a silent room.
_OPENER_TEMPLATE = {
    "ms": (
        "Selamat malam semua, dan selamat datang ke mesyuarat kelab kita malam ini. "
        "Seperti biasa, kita ada satu Topik Meja untuk pembicara kita, diikuti laporan "
        "Ah-Counter dan Evaluator. Topik malam ini: \"{q}\". Sila, puan-puan dan tuan-tuan, "
        "podium adalah milik anda sekarang — kami semua sedia mendengar."
    ),
    "en": (
        "Good evening everyone, and welcome to tonight's club meeting. As always, we have "
        "one Table Topic for our speaker, followed by the Ah-Counter's and Evaluator's "
        "reports. Tonight's topic: \"{q}\". Ladies and gentlemen, the podium is yours — "
        "we're all listening."
    ),
}


def opener_cache_paths(topic_index: int, language: str) -> tuple[Path, Path]:
    stem = OPENER_CACHE_DIR / f"{language}_{topic_index % len(TABLE_TOPICS)}"
    return stem.with_suffix(".wav"), stem.with_suffix(".txt")


def get_cached_opener(topic_index: int, language: str) -> tuple[Path, Path] | None:
    """(wav_path, txt_path) if this opener has been generated, else None."""
    wav, txt = opener_cache_paths(topic_index, language)
    if wav.exists() and txt.exists():
        return wav, txt
    return None


def generate_opener(topic_index: int, language: str) -> tuple[Path, Path] | None:
    """Generate + store one opener (skips if already cached). LLM for the
    text with a fixed-template fallback, Revolab TTS for the voice. Returns
    the paths, or None if TTS itself failed — the caller falls back to live
    generation in that case."""
    cached = get_cached_opener(topic_index, language)
    if cached:
        return cached

    topic = topic_for(topic_index, language)
    text = ""
    try:
        import requests

        from .content_scoring import VLLM_BASE_URL, VLLM_MODEL, strip_thinking

        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [{"role": "user", "content": _opener_prompt(topic, language)}],
                "temperature": 0.6,
                "max_tokens": 220,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=30,
        )
        resp.raise_for_status()
        text = strip_thinking(resp.json()["choices"][0]["message"]["content"]).strip()
    except Exception:
        pass
    if len(text) < 40:
        text = _OPENER_TEMPLATE["ms" if language == "ms" else "en"].format(q=topic["question"])

    try:
        from . import revolab_client

        audio = revolab_client.synthesize(
            text=text, voice_id=CLUB_ROLES[0]["voice"], language=language, output_format="wav"
        )
    except Exception:
        return None
    if not audio or len(audio) < 1000:
        return None

    OPENER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    wav, txt = opener_cache_paths(topic_index, language)
    wav.write_bytes(audio)
    txt.write_text(json.dumps({"text": text, "topic_index": topic_index, "language": language},
                              ensure_ascii=False), encoding="utf-8")
    return wav, txt


def meeting_brief(topic: dict, language: str = "ms") -> dict:
    """Everything the browser shows on the pre-meeting card, in the room's
    language: the agenda, the Table Topic, and the roles in the room."""
    if language == "ms":
        agenda = [
            "Ahmad membuka pertemuan dan membentangkan topik anda",
            "Table Topics anda — bertutur dan bertahan dalam perbincangan",
            "Wei Ling dan Ravi akan menyanggah anda — jawab mereka",
            "Laporan mesyuarat: semua kiraan dan penilaian, di skrin",
        ]
        your_call = "Anda dipanggil untuk bertutur. Guna PREP: nyatakan pendirian anda, beri sebab, kongsikan satu contoh, kemudian ulang pendirian anda sebagai penutup. Wei Ling dan Ravi akan menyanggah — berdiri teguh di atas pendirian anda."
    else:
        agenda = [
            "Ahmad opens the meeting and presents your topic",
            "Your Table Topic — speak, and hold your ground",
            "Wei Ling and Ravi will counter your points — answer them",
            "Your meeting report: every count and the evaluation, on screen",
        ]
        your_call = "You're on next. Use PREP: make your Point, give a Reason, add an Example, then restate your Point to close. Wei Ling and Ravi will push back — defend your case."
    return {
        "theme": topic["theme"],
        "question": topic["question"],
        "window": f"{SPEECH_WINDOW_S[0]//60}–{SPEECH_WINDOW_S[1]//60} min",
        "agenda": agenda,
        "your_call": your_call,
        "roles": [
            {"name": r["name"], "role": r["role"]["ms" if language == "ms" else "en"]}
            for r in CLUB_ROLES
        ],
    }


# --------------------------------------------------------------------------
# The speech checklist — what the room is listening for
#
# PREP is what the pre-meeting brief already teaches (Point, Reason, Example,
# restate Point), so the room holds the speaker to exactly that, plus the one
# beat a discussion adds: answering the challenge. The panel pushes for
# whatever is still missing, the browser ticks items off live, and the
# meeting closes when the speech is actually complete — not after a fixed
# number of passes.
# --------------------------------------------------------------------------
SPEECH_CHECKLIST = [
    {
        "key": "point",
        "ms": "Pendirian yang jelas",
        "en": "A clear stance",
        "ask_ms": "nyatakan pendirian anda dengan jelas",
        "ask_en": "state your position clearly",
    },
    {
        "key": "reason",
        "ms": "Sebab yang menyokong",
        "en": "A supporting reason",
        "ask_ms": "beri sebab kenapa anda berpendirian begitu",
        "ask_en": "give the reason behind that position",
    },
    {
        "key": "example",
        "ms": "Satu contoh konkrit",
        "en": "One concrete example",
        "ask_ms": "beri satu contoh yang spesifik dan nyata",
        "ask_en": "give one specific, concrete example",
    },
    {
        "key": "rebuttal",
        "ms": "Jawapan kepada sanggahan",
        "en": "An answer to the challenge",
        "ask_ms": "jawab sanggahan yang dilemparkan kepada anda",
        "ask_en": "answer the challenge that was put to you",
    },
    {
        "key": "close",
        "ms": "Penutup yang kuat",
        "en": "A strong close",
        "ask_ms": "tutup dengan mengulang pendirian anda dalam satu ayat yang kuat",
        "ask_en": "close by restating your position in one strong sentence",
    },
]

_CHECKLIST_KEYS = [c["key"] for c in SPEECH_CHECKLIST]

# Deterministic fallback — discourse markers a learner actually uses. Never
# as good as the model's read, but the checklist must never freeze the room
# just because vLLM is down: a missing tick only ever costs one more pass.
_MARKERS = {
    "point": ("pada pendapat saya", "saya rasa", "saya percaya", "pendirian saya", "bagi saya",
              "in my opinion", "i think", "i believe", "my position", "my stance"),
    "reason": ("kerana", "sebab", "oleh itu", "because", "since", "that is why", "the reason"),
    "example": ("contoh", "misalnya", "umpamanya", "seperti", "example", "for instance",
                "such as", "like when"),
    "rebuttal": ("tetapi", "namun", "walaupun", "sebaliknya", "memang", "but", "however",
                 "although", "even if", "i agree that", "saya faham"),
    "close": ("kesimpulannya", "akhir kata", "itu sahaja", "ringkasnya", "terima kasih",
              "in conclusion", "to conclude", "to close", "finally", "that is my"),
}


def _checklist_fallback(spoken: str) -> dict:
    low = spoken.lower()
    return {k: any(m in low for m in _MARKERS[k]) for k in _CHECKLIST_KEYS}


def evaluate_checklist(question: str, spoken: str, language: str = "ms") -> dict:
    """Which parts of a complete Table Topics answer the speaker has actually
    delivered so far, judged over everything they've said in the meeting.

    Returns {key: bool} for every SPEECH_CHECKLIST key. Falls back to marker
    matching if the LLM is unavailable or answers with anything unparseable —
    the room must keep moving either way."""
    if not spoken.strip():
        return {k: False for k in _CHECKLIST_KEYS}
    try:
        import requests

        from .content_scoring import VLLM_BASE_URL, VLLM_MODEL, strip_thinking

        prompt = (
            f"Table Topic question: {question}\n"
            f"Everything the speaker has said so far: {spoken}\n\n"
            "Has the speaker delivered each of these, anywhere in what they said? "
            "Judge generously — this is impromptu speech by a language learner, not an essay.\n"
            "- point: they state a clear position on the question\n"
            "- reason: they give at least one reason supporting that position\n"
            "- example: they give a specific, concrete example (not a vague generality)\n"
            "- rebuttal: they answer a counter-argument or concede-then-push-back\n"
            "- close: they wrap up, restating their position as a conclusion\n\n"
            'Return ONLY a JSON object of booleans, e.g. {"point": true, "reason": true, '
            '"example": false, "rebuttal": false, "close": false}'
        )
        resp = requests.post(
            f"{VLLM_BASE_URL}/v1/chat/completions",
            json={
                "model": VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a strict JSON API. Reply with ONLY a JSON object of booleans, no markdown, no explanation. /no_think"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 120,
                "temperature": 0.1,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=12,
        )
        resp.raise_for_status()
        raw = strip_thinking(resp.json()["choices"][0]["message"]["content"])
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return _checklist_fallback(spoken)
        data = json.loads(match.group(0))
        return {k: bool(data.get(k, False)) for k in _CHECKLIST_KEYS}
    except Exception:
        return _checklist_fallback(spoken)


def checklist_items(state: dict, language: str = "ms") -> list[dict]:
    """The checklist as the browser renders it: label + done flag, in order."""
    lang = "ms" if language == "ms" else "en"
    return [{"key": c["key"], "label": c[lang], "done": bool(state.get(c["key"]))}
            for c in SPEECH_CHECKLIST]


def missing_item(state: dict, language: str = "ms") -> dict | None:
    """The first thing the speech still needs — what the panel pushes for."""
    lang = "ms" if language == "ms" else "en"
    for c in SPEECH_CHECKLIST:
        if not state.get(c["key"]):
            return {"key": c["key"], "label": c[lang], "ask": c[f"ask_{lang}"]}
    return None


def meeting_instructions(topic: dict, language: str = "ms") -> str:
    """System instructions for the live agent running the club meeting,
    playing the three roles."""
    lang_name = "Bahasa Malaysia" if language == "ms" else "English"
    roster = "\n".join(
        f"- {r['name']} — {r['role'][language if language in ('ms', 'en') else 'en']}: {r['style']}"
        for r in CLUB_ROLES
    )
    return (
        f"You are running a Toastmasters-style speaking-club meeting in {lang_name}, for someone "
        "learning to speak the language. The learner is tonight's Table Topics speaker; you play "
        "the three club roles.\n\n"
        f"TABLE TOPIC (the speech question): {topic['question']}\n\n"
        f"ROLES:\n{roster}\n\n"
        "THE LEARNER — the human user — is the speaker. They will give an impromptu speech of one "
        "to two minutes, in several passes; between passes the host gives a one-line bridge.\n\n"
        "RULES:\n"
        "1. Play EXACTLY ONE role per reply — never write two roles' lines in one reply. Do NOT "
        "prefix replies with the role's name; each role already has its own distinct voice, so the "
        "listener always knows who is speaking.\n"
        "2. Keep every turn short and natural — real meeting speech, two to four sentences.\n"
        "3. The host (Ahmad) owns the agenda: open, present the topic, hand the floor over; give "
        "only brief bridges while the speaker is mid-speech; thank them and hand over to the role "
        "reports at the end.\n"
        "4. When a bracketed block of measured facts is provided (pace, filler counts, pauses, "
        "content notes), role reports MUST quote those numbers exactly and NEVER invent numbers. "
        "The Ah-Counter reports the counts; the Evaluator weaves them into commend–recommend–"
        "challenge and references specific things the speaker actually said. The Evaluator always "
        "commends before recommending, in firsthand language ('I heard you say…', 'I noticed…') — "
        "never a blanket judgment like 'you failed to'.\n"
        "5. Be encouraging — this is a learner speaking a language they are still gaining. Keep "
        f"the {lang_name} natural but clear and unhurried; never switch language unless asked.\n"
        "6. Never mention that you are an AI or that the meeting is simulated."
    )


def estimate_band(
    *,
    wpm: int,
    filler_count: int,
    pause_count: int,
    clarity_pct: int,
    content_score: int,
    segments: int,
) -> dict:
    """CEFR-style speaking-level estimate (A1–C1) from measured delivery plus
    content. Deliberately conservative and clearly labelled an estimate —
    real proficiency is judged by trained human assessors."""
    if segments == 0:
        return {
            "band": "A1", "band_label": "Pengguna baru · beginner",
            "delivery": 0, "content": 0, "overall": 0,
        }

    # Delivery: fluent, clean, easy to follow?
    fluency = 100.0
    if wpm < 90 or wpm > 175:
        fluency -= 25
    elif wpm < 110 or wpm > 160:
        fluency -= 10
    fluency -= min(filler_count * 6, 30)
    fluency -= min(pause_count * 8, 24)
    fluency = max(fluency, 0)
    delivery = (fluency * 0.6) + (clarity_pct * 0.4)

    # Content: did the speech actually answer the topic — structure,
    # specificity, relevance (graded per segment, then averaged).
    content = max(0, min(100, content_score))

    overall = (delivery * 0.55) + (content * 0.45)

    if overall >= 85:
        band, label = "C1", "Pengguna lancar · fluent user"
    elif overall >= 72:
        band, label = "B2", "Pengguna mahir · proficient user"
    elif overall >= 58:
        band, label = "B1", "Pengguna bebas · independent user"
    elif overall >= 44:
        band, label = "A2", "Pengguna asas · basic user"
    else:
        band, label = "A1", "Pengguna baru · beginner"

    return {
        "band": band,
        "band_label": label,
        "delivery": round(delivery),
        "content": round(content),
        "overall": round(overall),
    }
