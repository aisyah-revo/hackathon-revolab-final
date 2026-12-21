"""Table Topics: one open, opinion-shaped question per speaking theme, in
Bahasa Malaysia and English. Used by the world-leader drill (/api/random-topic).
"""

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


def topic_for(topic_index: int, language: str = "ms") -> dict:
    """The Table Topic in the room's language ('ms' gives the Bahasa Malaysia
    variant; anything else English) — same index the agent receives, so the
    on-screen brief and the meeting always agree."""
    entry = TABLE_TOPICS[topic_index % len(TABLE_TOPICS)]
    topic = entry["ms"] if language == "ms" else entry["en"]
    return {"theme": entry["theme"], "question": topic["question"]}

