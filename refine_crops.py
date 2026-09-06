"""Crop the deck screenshots by measuring the live DOM, not by eye.

Each hero image is cropped exactly around the cards that matter (with a small
margin), using element bounding boxes from the rendered page. Also saves the
real practice-analysis payload to deck/assets/analysis.json so the analysis
view can be re-rendered later without another Revolab round-trip.

Server must be up on :8123.  Run:  uv run python refine_crops.py
"""
import json
import os
import subprocess
import urllib.parse
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "deck", "assets")

# Same payload the agent publishes over the LiveKit data channel.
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

ANSWER = ("Pada pendapat saya, program sukan untuk seluruh komuniti paling berkesan kerana "
          "semua orang boleh menyertai sama ada tua atau muda, dan kosnya rendah. Sebagai contoh, "
          "setiap hujung minggu ahli keluarga boleh bersenam bersama di taman berhampiran rumah.")


def box(pg, sel):
    """Absolute-page bounding box of an element (CSS px == screenshot px at dpr 1)."""
    return pg.eval_on_selector(
        sel,
        "el => { const r = el.getBoundingClientRect();"
        " return {x: r.x, y: r.y + window.scrollY, w: r.width, h: r.height}; }",
    )


def crop_png(src, b, name, pad=14):
    im = Image.open(os.path.join(OUT, src))
    x0 = max(0, int(b["x"] - pad)); y0 = max(0, int(b["y"] - pad))
    x1 = min(im.width, int(b["x"] + b["w"] + pad)); y1 = min(im.height, int(b["y"] + b["h"] + pad))
    im.crop((x0, y0, x1, y1)).save(os.path.join(OUT, name))
    print(f"{name}: ({x0},{y0})-({x1},{y1})  {x1-x0}x{y1-y0}")


def union(*bs):
    return {"x": min(b["x"] for b in bs), "y": min(b["y"] for b in bs),
            "w": max(b["x"] + b["w"] for b in bs) - min(b["x"] for b in bs),
            "h": max(b["y"] + b["h"] for b in bs) - min(b["y"] for b in bs)}


def real_practice_result():
    """One real answer through /api/practice: TTS says it, STT hears it."""
    import requests
    q = urllib.parse.quote(ANSWER)
    mp3 = os.path.join(OUT, "answer.mp3")
    urllib.request.urlretrieve(f"{BASE}/api/speak?text={q}&language=ms&persona=coach", mp3)
    if os.path.getsize(mp3) < 2000:
        raise RuntimeError("TTS returned no audio (quota?)")
    wav = os.path.join(OUT, "answer.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "16000", "-ac", "1",
                    "-sample_fmt", "s16", wav], check=True)
    with open(wav, "rb") as f:
        resp = requests.post(
            f"{BASE}/api/practice",
            files={"audio": ("attempt.wav", f, "audio/wav")},
            data={"question": "Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
                  "category": "Discussion", "language": "ms", "persona": "coach", "mode": "practice"},
            timeout=90,
        )
    resp.raise_for_status()
    return resp.json()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

    # ---- speaking report: crop each of its cards exactly ----
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(f"{BASE}/live.html", wait_until="networkidle")
    req = urllib.request.Request(f"{BASE}/api/livekit-token?persona=coach&language=ms&mode=discussion", method="POST")
    topic = json.loads(urllib.request.urlopen(req).read())["topic"]
    pg.evaluate("t => renderMuetBrief(t)", topic)
    pg.evaluate("r => renderExamReport(r)", REPORT)
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "room-report.png"), full_page=True)

    cards = pg.eval_on_selector_all(
        "#examReport > .card",
        "els => els.map(el => { const r = el.getBoundingClientRect();"
        " return {y: r.y + window.scrollY, h: r.height}; })")
    print("examReport cards:", cards)
    # card layout: 0 band+level, 1 delivery metrics, 2 turn table, 3 coach notes
    allb = [box(pg, f"#examReport > .card:nth-child({i+1})") for i in range(len(cards))]
    crop_png("room-report.png", allb[0], "report-band.png")
    crop_png("room-report.png", allb[1], "report-metrics.png")
    crop_png("room-report.png", allb[2], "report-turns.png")
    crop_png("room-report.png", union(allb[0], allb[2]), "report-full.png")  # band..table incl. metrics

    # ---- practice analysis: real pipeline, measured crop ----
    if os.path.exists(os.path.join(OUT, "analysis.json")):
        result = json.load(open(os.path.join(OUT, "analysis.json")))
        print("reusing saved analysis.json")
    else:
        result = real_practice_result()
        json.dump(result, open(os.path.join(OUT, "analysis.json"), "w"), ensure_ascii=False, indent=1)
        print("saved analysis.json; transcript:", result["transcript"][:80])

    pg2 = b.new_page(viewport={"width": 1440, "height": 1000})
    pg2.goto(f"{BASE}/?mode=practice", wait_until="networkidle")
    pg2.wait_for_timeout(400)
    pg2.evaluate("d => renderAnalysis(d)", result)
    pg2.wait_for_timeout(300)
    pg2.screenshot(path=os.path.join(OUT, "analysis.png"), full_page=True)

    acards = pg2.eval_on_selector_all(
        "#analysis > *",
        "els => els.map(el => ({tag: el.tagName, cls: el.className,"
        " y: Math.round(el.getBoundingClientRect().y + window.scrollY),"
        " h: Math.round(el.getBoundingClientRect().height)}))")
    print("analysis children:", json.dumps(acards, indent=0))

    # measure by role so the crop survives small markup shifts
    mgrid = box(pg2, "#metricGrid")
    timeline = box(pg2, "#timeline")
    hero = union(mgrid, timeline)
    # include each card's heading: walk up to the card, then span to the
    # timeline's card bottom (feedback sits between them in the same stack)
    mcard = box(pg2, "#metricGrid >> xpath=ancestor::div[contains(@class,'card')][1]")
    tcard = box(pg2, "#timeline >> xpath=ancestor::div[contains(@class,'card')][1]")
    crop_png("analysis.png", union(mcard, tcard), "analysis-hero.png")
    crop_png("analysis.png", tcard, "analysis-timeline.png")

    b.close()
print("done ->", OUT)
