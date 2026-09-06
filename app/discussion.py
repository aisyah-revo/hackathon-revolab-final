"""Group-discussion content and simulated conversation partners.

The centrepiece of SpeakUp is the bualan kumpulan — a live group discussion
you practise in Bahasa Malaysia (or English) with three simulated Malaysians,
Aiman, Wei Ling and Ravi. Each defends a different option on a Malaysian
theme, so the learner has to do the thing no solo drill can train: hold a
real conversation — come in, respond by name, defend a position, and work
toward a consensus.

Topics mirror the Belajar BM lesson themes (Alam Sekitar, Teknologi,
Pendidikan, Kesihatan) so the journey is coherent: learn the vocabulary in
the lesson, then discuss that same theme live. Each topic carries both
language variants; the token endpoint picks the one matching the room's
language.

Scoring note: the reported level is an estimate on a CEFR-style ladder
(A1–C1), derived from measured delivery (fluency, clarity, content) plus
participation — it is labelled an estimate everywhere it is shown.
"""

# One discussion topic per Belajar BM theme, each in both languages. Same
# shape in either language: a situation, a question, four options — one per
# speaker — and the group works toward a consensus.
DISCUSSION_TOPICS = [
    {
        "theme": "Alam Sekitar",
        "ms": {
            "situation": "Sekolah anda menganjurkan kempen 'Sayangi Alam Sekitar'.",
            "question": "Antara cadangan berikut, yang manakah paling berkesan untuk menjayakan kempen ini?",
            "options": {
                "A": "Kotak kitar semula di setiap kelas",
                "B": "Program menanam pokok di kawasan sekolah",
                "C": "Kuiz kesedaran alam sekitar untuk semua pelajar",
                "D": "Gotong-royong membersihkan kawasan sekolah",
            },
        },
        "en": {
            "situation": "Your school is running a 'Love Our Environment' campaign.",
            "question": "Which of these suggestions would make the campaign most successful?",
            "options": {
                "A": "Recycling boxes in every classroom",
                "B": "A tree-planting programme around the school",
                "C": "An environmental awareness quiz for all students",
                "D": "A gotong-royong clean-up of the school grounds",
            },
        },
    },
    {
        "theme": "Teknologi",
        "ms": {
            "situation": "Penggunaan telefon pintar di kalangan pelajar semakin meluas.",
            "question": "Apakah cara paling berkesan untuk memastikan telefon pintar memberi manfaat kepada pelajar?",
            "options": {
                "A": "Menggunakannya sebagai alat pembelajaran dalam kelas",
                "B": "Menghadkan masa penggunaan setiap hari",
                "C": "Aplikasi kawalan penggunaan oleh ibu bapa",
                "D": "Melarangnya sepenuhnya di sekolah",
            },
        },
        "en": {
            "situation": "Smartphone use among students is growing rapidly.",
            "question": "What is the most effective way to ensure smartphones benefit students?",
            "options": {
                "A": "Using them as a learning tool in class",
                "B": "Limiting daily screen time",
                "C": "Parental-control apps on student phones",
                "D": "Banning them completely in school",
            },
        },
    },
    {
        "theme": "Pendidikan",
        "ms": {
            "situation": "Kementerian Pendidikan ingin meningkatkan penguasaan bahasa Inggeris di sekolah.",
            "question": "Antara langkah berikut, yang manakah paling berkesan?",
            "options": {
                "A": "Kelas tambahan selepas waktu sekolah",
                "B": "Program bahasa bersama penutur jati",
                "C": "Aktiviti bahasa seperti drama dan debat",
                "D": "Menonton rancangan bahasa Inggeris di rumah",
            },
        },
        "en": {
            "situation": "The Ministry of Education wants to raise English proficiency in schools.",
            "question": "Which of these steps would be most effective?",
            "options": {
                "A": "Extra classes after school hours",
                "B": "A language programme with native speakers",
                "C": "Language activities like drama and debate",
                "D": "Watching English programmes at home",
            },
        },
    },
    {
        "theme": "Kesihatan",
        "ms": {
            "situation": "Masalah obesiti di kalangan rakyat Malaysia semakin membimbangkan.",
            "question": "Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
            "options": {
                "A": "Kempen senaman di taman awam",
                "B": "Pendidikan pemakanan di sekolah",
                "C": "Cukai ke atas minuman bergula",
                "D": "Program sukan untuk seluruh komuniti",
            },
        },
        "en": {
            "situation": "Obesity among Malaysians is increasingly worrying.",
            "question": "Which of these measures would best encourage a healthy lifestyle?",
            "options": {
                "A": "Exercise campaigns in public parks",
                "B": "Nutrition education in schools",
                "C": "A tax on sugary drinks",
                "D": "Community-wide sports programmes",
            },
        },
    },
]

# The three simulated discussion partners. Distinct voices matter more than
# distinct names here — a group discussion only feels real if the other
# speakers are audibly different people.
SIM_CANDIDATES = [
    {
        "name": "Aiman",
        "option": "A",
        "voice": "ahmad-642668a6",
        "style": (
            "confident and well-structured; opens strongly, signposts points clearly "
            "('Pertama... Kedua...' / 'Firstly... Secondly...'), and tends to speak "
            "a little longer than needed"
        ),
    },
    {
        "name": "Wei Ling",
        "option": "B",
        "voice": "angel-e67ca253",
        "style": (
            "collaborative and polite; builds on what others said, often agreeing partly "
            "before adding her own point, and invites quieter members to speak"
        ),
    },
    {
        "name": "Ravi",
        "option": "C",
        "voice": "peter-aa4355f2",
        "style": (
            "challenging and direct; plays devil's advocate, questions weak reasoning, "
            "and pushes others to justify their claims with examples"
        ),
    },
]

# The user always argues option D, so all four positions are covered exactly
# once — everyone at the table has something to defend.
USER_OPTION = "D"


def topic_for(topic_index: int, language: str = "ms") -> dict:
    """The topic fields in the room's language ('ms' gives the Bahasa Malaysia
    variant; anything else English) — same index the agent receives, so the
    on-screen topic card and the discussion always agree."""
    entry = DISCUSSION_TOPICS[topic_index % len(DISCUSSION_TOPICS)]
    return entry["ms"] if language == "ms" else entry["en"]


def format_topic_brief(topic: dict) -> str:
    """The written topic card the learner reads before the discussion starts."""
    lines = [topic["situation"], topic["question"], ""]
    for key, value in topic["options"].items():
        lines.append(f"{key}. {value}")
    return "\n".join(lines)


def discussion_instructions(topic: dict, language: str = "ms") -> str:
    """System instructions for the live agent running the group discussion,
    playing all three simulated partners."""
    lang_name = "Bahasa Malaysia" if language == "ms" else "English"
    roster = "\n".join(
        f"- {c['name']} (argues option {c['option']}: {topic['options'][c['option']]}) — {c['style']}"
        for c in SIM_CANDIDATES
    )
    return (
        f"You are running a group discussion practice session in {lang_name}, for someone "
        "learning to speak the language. Four people are at the table: each defends a "
        "different option, then the group works toward a shared decision over 8 to 12 minutes.\n\n"
        f"TOPIC\n{format_topic_brief(topic)}\n\n"
        f"You play THREE of the participants:\n{roster}\n\n"
        f"The human user is the fourth participant and argues option {USER_OPTION}: "
        f"{topic['options'][USER_OPTION]}.\n\n"
        "RULES:\n"
        "1. Speak as EXACTLY ONE participant per turn. Always begin your reply with that "
        "person's name followed by a colon, e.g. 'Aiman: ...'. Never write more than one "
        "person's lines in a single reply.\n"
        "2. Keep each turn short and natural — two or three sentences, like real speech.\n"
        "3. Stay in character: defend your assigned option, react to what the user actually "
        "said, and reference other participants by name when you agree or disagree.\n"
        "4. Draw the user in when they've been quiet — a discussion only works if everyone "
        "takes part, and the user is being assessed on participation.\n"
        "5. Near the end, work toward a group consensus.\n"
        "6. Never mention that you are an AI or that the other participants are simulated.\n"
        f"7. The user is a learner: keep the {lang_name} natural but clear and unhurried — "
        "match their level, and never switch to another language unless they ask."
    )


def estimate_band(*, wpm: int, filler_count: int, clarity_pct: int, content_score: int, turns: int) -> dict:
    """CEFR-style level estimate (A1–C1) from measured delivery plus
    LLM-judged content. Deliberately conservative and clearly labelled an
    estimate — real proficiency is judged by trained human assessors."""
    # Language quality: fluent, clear, well-structured speech?
    fluency = 100.0
    if wpm < 90 or wpm > 175:
        fluency -= 25
    elif wpm < 110 or wpm > 160:
        fluency -= 10
    fluency -= min(filler_count * 6, 30)
    fluency = max(fluency, 0)

    language = (fluency * 0.4) + (clarity_pct * 0.2) + (content_score * 0.4)

    # Participation: someone who barely speaks cannot score well in a group
    # discussion, however good their individual turns were.
    if turns >= 5:
        participation = 100.0
    elif turns >= 3:
        participation = 75.0
    elif turns >= 1:
        participation = 45.0
    else:
        participation = 0.0

    overall = (language * 0.7) + (participation * 0.3)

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
        # kept under the production/interaction keys the report renders, now
        # labelled Bahasa (language) and Penyertaan (participation) in the UI
        "production": round(language),
        "interaction": round(participation),
        "overall": round(overall),
    }
