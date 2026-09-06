"""Capture the club-night deck screenshots from REAL product state.

1. meeting-brief.png  — the pre-meeting brief card, rendered with the real
   meeting_brief() payload (BM), DOM-measured and cropped.
2. report-duo.png     — the meeting report from a REAL end-to-end club meeting
   (fake-mic Malay speech -> Revolab STT -> vLLM host -> End -> role reports
   -> meeting_report over the data channel), captured via window.__lastReport,
   re-rendered in a clean page, band card + role metrics cropped and stitched.

Run: uv run python capture_club.py
"""
import json
import time

from PIL import Image
from playwright.sync_api import sync_playwright

from app.discussion import meeting_brief, topic_for

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad"
ASSETS = "deck/assets"
MIC_WAV = f"{SHOT}/meeting-mic2.wav"   # two distinct TTS speeches: pass 1 at ~35s, pass 2 at ~60s


def box(pg, sel):
    el = pg.query_selector(sel)
    b = el.bounding_box()
    return {"x": b["x"], "y": b["y"] + pg.evaluate("window.scrollY"), "w": b["width"], "h": b["height"]}


def crop_png(src, dst, boxes, pad=14, bg=(251, 243, 236)):
    x = min(b["x"] for b in boxes)
    y = min(b["y"] for b in boxes)
    x2 = max(b["x"] + b["w"] for b in boxes)
    y2 = max(b["y"] + b["h"] for b in boxes)
    im = Image.open(src)
    crop = im.crop((int(x) - pad, int(y) - pad, int(x2) + pad, int(y2) + pad))
    crop.save(dst)
    print(f"{dst}: {crop.size[0]}x{crop.size[1]}")


def stitch_vertical(images, dst, gap=16, bg=(251, 243, 236)):
    ims = [Image.open(p) for p in images]
    w = max(i.size[0] for i in ims)
    h = sum(i.size[1] for i in ims) + gap * (len(ims) - 1)
    canvas = Image.new("RGB", (w, h), bg)
    y = 0
    for i in ims:
        canvas.paste(i, ((w - i.size[0]) // 2, y))
        y += i.size[1] + gap
    canvas.save(dst)
    print(f"{dst}: {canvas.size[0]}x{canvas.size[1]}")


with sync_playwright() as p:
    # ---------- 1. the meeting brief (BM), real payload ----------
    b1 = p.chromium.launch()
    pg = b1.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(f"{BASE}/live.html", wait_until="networkidle")
    brief = meeting_brief(topic_for(3, "ms"), "ms")  # Kesihatan — matches the speech
    pg.evaluate(f"renderClubBrief({json.dumps(brief)})")
    pg.wait_for_timeout(400)
    pg.screenshot(path=f"{SHOT}/brief-full.png", full_page=True)
    crop_png(f"{SHOT}/brief-full.png", f"{ASSETS}/meeting-brief.png", [box(pg, "#clubBrief")])
    b1.close()

    # ---------- 2. a real meeting -> the real report ----------
    b2 = p.chromium.launch(args=[
        "--autoplay-policy=no-user-gesture-required",
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        f"--use-file-for-fake-audio-capture={MIC_WAV}",
    ])
    live = b2.new_page(viewport={"width": 1440, "height": 1000})
    live.goto(f"{BASE}/live.html?topic=3", wait_until="networkidle")  # Kesihatan — matches the speech
    live.click("#startBtn")
    live.wait_for_selector("#statusText", timeout=10000)
    live.wait_for_function("document.getElementById('statusText').textContent.startsWith('Live')", timeout=60000)
    print("meeting live; waiting for the opener + our two passes…")
    live.wait_for_timeout(100000)
    # if the meeting already ran its natural course (3rd pass -> finale ->
    # report), the stage is gone and there is nothing to end
    if live.evaluate("() => document.getElementById('meetingReport').classList.contains('hidden')"):
        live.click("#stopBtn", timeout=10000)
    live.wait_for_selector("#meetingReport:not(.hidden)", timeout=30000)
    report = live.evaluate("() => window.__lastReport")
    live.screenshot(path=f"{SHOT}/meeting-real-full.png", full_page=True)
    b2.close()
    print("report:", json.dumps({k: report[k] for k in ("band", "delivery", "content", "overall", "segments", "speech_seconds")}))
    with open(f"{ASSETS}/meeting-report.json", "w") as f:
        json.dump(report, f, indent=1)

    # ---------- 3. re-render the real report in a clean page, crop, stitch ----------
    b3 = p.chromium.launch()
    pg3 = b3.new_page(viewport={"width": 1440, "height": 2400})
    pg3.goto(f"{BASE}/live.html", wait_until="networkidle")
    pg3.evaluate(f"renderMeetingReport({json.dumps(report)})")
    pg3.wait_for_timeout(500)
    pg3.screenshot(path=f"{SHOT}/report-full.png", full_page=True)
    crop_png(f"{SHOT}/report-full.png", f"{SHOT}/report-band.png", [box(pg3, "#meetingReport .card:nth-child(1)")])
    crop_png(f"{SHOT}/report-full.png", f"{SHOT}/report-metrics.png", [box(pg3, "#meetingReport .card:nth-child(2)")])
    stitch_vertical([f"{SHOT}/report-band.png", f"{SHOT}/report-metrics.png"], f"{ASSETS}/report-duo.png")
    b3.close()

print("done")
