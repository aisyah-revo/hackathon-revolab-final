"""Capture the deck's screenshots from the running app (port 8123).

All states are driven through the real frontend render functions, and the
practice-analysis capture goes through the real pipeline end to end:
Revolab TTS -> wav -> Revolab STT -> analytics -> renderAnalysis().

Outputs to deck/assets/. Run with:  uv run python capture_screens.py
"""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck", "assets")
os.makedirs(OUT, exist_ok=True)

# A believable mid-level BM discussion report (same shape the agent publishes
# over the LiveKit data channel at end of session).
REPORT = {
    "band": "B1", "band_label": "Pengguna bebas · independent user",
    "production": 62, "interaction": 55, "overall": 56, "turns": 3, "language": "ms",
    "topic": {
        "situation": "Masalah obesiti di kalangan rakyat Malaysia semakin membimbangkan.",
        "question": "Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
        "your_stance": "Program sukan untuk seluruh komuniti",
    },
    "avg": {"wpm": 104, "filler_count": 4, "pause_count": 1, "clarity_pct": 82, "content_score": 66},
    "turn_detail": [
        {"text": "Pada pendapat saya, program sukan komuniti paling berkesan kerana semua orang boleh menyertai.",
         "wpm": 118, "filler_count": 2, "pause_count": 0, "clarity_pct": 84, "content_score": 68},
        {"text": "Selain itu, kosnya rendah — setiap keluarga boleh bersenam bersama di taman.",
         "wpm": 96, "filler_count": 5, "pause_count": 1, "clarity_pct": 80, "content_score": 64},
        {"text": "Saya bersetuju dengan Ravi tentang kempen kesedaran, tetapi ia mengambil masa yang lama.",
         "wpm": 101, "filler_count": 4, "pause_count": 1, "clarity_pct": 81, "content_score": 67},
    ],
}

# Real Malay answer for the practice-analysis capture (spoken by Revolab TTS,
# then transcribed back by Revolab STT — the same path a student's mic takes).
ANSWER = ("Pada pendapat saya, program sukan untuk seluruh komuniti paling berkesan kerana "
          "semua orang boleh menyertai sama ada tua atau muda, dan kosnya rendah. Sebagai contoh, "
          "setiap hujung minggu ahli keluarga boleh bersenam bersama di taman berhampiran rumah.")


def shot(pg, name):
    pg.screenshot(path=os.path.join(OUT, name), full_page=True)
    print("shot", name)


def real_practice_result(tmp):
    """Run one real answer through /api/practice: TTS says it, STT hears it."""
    import requests
    q = urllib.parse.quote(ANSWER)
    mp3 = os.path.join(tmp, "answer.mp3")
    urllib.request.urlretrieve(f"{BASE}/api/speak?text={q}&language=ms&persona=coach", mp3)
    if os.path.getsize(mp3) < 2000:
        raise RuntimeError("TTS returned no audio (quota?) — analysis capture needs the real pipeline")
    wav = os.path.join(tmp, "answer.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "16000", "-ac", "1",
                    "-sample_fmt", "s16", wav], check=True)
    with open(wav, "rb") as f:
        resp = requests.post(
            f"{BASE}/api/practice",
            files={"audio": ("attempt.wav", f, "audio/wav")},
            data={
                "question": "Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
                "category": "Discussion", "language": "ms", "persona": "coach", "mode": "practice",
            },
            timeout=90,
        )
    resp.raise_for_status()
    return resp.json()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    errs = []

    # -- home (desktop + mobile) --
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{BASE}/", wait_until="networkidle")
    pg.wait_for_timeout(800)
    shot(pg, "home-desktop.png")

    m = b.new_page(viewport={"width": 390, "height": 844})
    m.goto(f"{BASE}/", wait_until="networkidle")
    m.wait_for_timeout(600)
    shot(m, "home-mobile.png")

    # -- speaking room: pre-start, brief, report --
    pg.goto(f"{BASE}/live.html", wait_until="networkidle")
    pg.wait_for_timeout(500)
    shot(pg, "room-ready.png")

    req = urllib.request.Request(f"{BASE}/api/livekit-token?persona=coach&language=ms&mode=discussion", method="POST")
    topic = json.loads(urllib.request.urlopen(req).read())["topic"]
    pg.evaluate("t => renderMuetBrief(t)", topic)
    pg.wait_for_timeout(400)
    shot(pg, "room-brief.png")

    pg.evaluate("r => renderExamReport(r)", REPORT)
    pg.wait_for_timeout(400)
    shot(pg, "room-report.png")

    # -- practice analysis: a real turn through STT -> analytics -> timeline --
    try:
        result = real_practice_result(OUT)
        pg2 = b.new_page(viewport={"width": 1440, "height": 1000})
        pg2.goto(f"{BASE}/?mode=practice", wait_until="networkidle")
        pg2.wait_for_timeout(600)
        pg2.evaluate("d => { renderAnalysis(d); }", result)
        pg2.wait_for_timeout(400)
        shot(pg2, "analysis.png")
        print("transcript:", result["transcript"][:90])
        print("wpm/filler/pauses:", result["wpm"], result["filler_count"], result["pause_count"])
    except Exception as e:
        print("SKIP analysis capture:", e)

    # -- BM lesson --
    pg3 = b.new_page(viewport={"width": 1440, "height": 1000})
    pg3.goto(f"{BASE}/bm.html", wait_until="networkidle")
    pg3.wait_for_timeout(600)
    shot(pg3, "bm-lesson.png")

    for e in errs:
        print("PAGEERR:", e)
    b.close()

print("done ->", OUT)
