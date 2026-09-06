"""Open-ended interview / public-speaking prompts.

Unlike a fixed-sentence drill, there's no "correct" wording here — the coach
scores delivery (pace, filler words, clarity), not word-for-word accuracy,
so these are genuinely open questions.
"""

PROMPTS = {
    "en": [
        {"category": "Interview", "text": "Tell me about a time you disagreed with your manager."},
        {"category": "Interview", "text": "Why should we hire you for this role?"},
        {"category": "Interview", "text": "Describe a challenge you overcame at work."},
        {"category": "Interview", "text": "What is your biggest weakness, and how do you manage it?"},
        {"category": "Public speaking", "text": "Give a one-minute pitch for a product you love."},
        {"category": "Public speaking", "text": "Explain a complex idea to someone with no background in it."},
        {"category": "Public speaking", "text": "Introduce yourself to a room of new colleagues."},
        {"category": "Roleplay", "text": "You're at a café. Order a drink and ask if they have oat milk."},
        {"category": "Roleplay", "text": "Make small talk with a new coworker on their first day."},
        {"category": "Roleplay", "text": "Ask a stranger for directions to the nearest train station."},
        {"category": "Roleplay", "text": "Negotiate a lower price for a used bicycle at a flea market."},
        {"category": "Roleplay", "text": "Call a restaurant to book a table for four this Friday evening."},
    ],
    "ms": [
        {"category": "Interview", "text": "Cerita tentang satu kali awak tidak bersetuju dengan bos awak."},
        {"category": "Interview", "text": "Kenapa kami patut ambil awak untuk jawatan ini?"},
        {"category": "Interview", "text": "Cerita tentang cabaran yang awak pernah hadapi di tempat kerja."},
        {"category": "Public speaking", "text": "Berikan pitch produk kegemaran awak dalam satu minit."},
        {"category": "Public speaking", "text": "Perkenalkan diri awak kepada rakan sekerja baru."},
        {"category": "Roleplay", "text": "Awak di sebuah kedai kopi. Tempah minuman dan tanya jika ada susu oat."},
        {"category": "Roleplay", "text": "Berbual ringkas dengan rakan sekerja baru pada hari pertama dia bekerja."},
        {"category": "Roleplay", "text": "Tanya orang asing tentang arah ke stesen keretapi terdekat."},
        {"category": "Roleplay", "text": "Tempah meja untuk empat orang di sebuah restoran untuk petang Jumaat ini."},
    ],
}

LANGUAGE_NAMES = {
    "en": "English",
    "ms": "Bahasa Malaysia",
}

PERSONAS = {
    "coach": {
        "name": "Coach Maya",
        "label": "Helpful Coach",
        "tone": "warm, patient, genuinely helpful",
        "voice": {"en": "ahmad-642668a6", "ms": "liyana-fb5824d7"},
        "intro": {
            "en": "Hi, I'm Maya, I'll be coaching you through this session. Take your time, there's no wrong answer here — let's begin.",
            "ms": "Hai, saya Maya, saya akan bimbing sesi ini. Ambil masa awak, tak ada jawapan yang salah — jom kita mula.",
        },
    },
    "panel": {
        "name": "Mr. Rahman",
        "label": "Condescending Panelist",
        "tone": "condescending, sarcastic, hard to impress",
        "voice": {"en": "peter-aa4355f2", "ms": "angel-e67ca253"},
        "intro": {
            "en": "Oh. It's you. I'm Mr. Rahman, and I suppose I'll be judging you today. Do try to impress me — I won't hold my breath, but go on.",
            "ms": "Oh. Awak rupanya. Saya Encik Rahman, dan saya akan menilai awak hari ini. Cubalah buat saya kagum — saya tak berharap sangat, tapi jom mula.",
        },
    },
}
