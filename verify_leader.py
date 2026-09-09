"""Speak like a leader: does the technique drill actually work end to end?

Drives the real flow — pick a speaker, pick a technique, speak an attempt
through a fake microphone — twice: once with speech that genuinely uses the
technique, once with speech that doesn't. A drill that says "well done" no
matter what you say teaches nothing, so both verdicts have to be right.

Usage: uv run python verify_leader.py
"""
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
S = os.path.join(tempfile.gettempdir(), "residuals-verify-leader")
os.makedirs(S, exist_ok=True)

# Anaphora: three sentences opening on the same words. The near-miss says
# much the same thing WITHOUT the repeated opening, so a detector that just
# rewards on-topic speech would wrongly pass it.
ATTEMPTS = {
    "lands": ("We must act now because the cost keeps rising. "
              "We must act now because our children are watching. "
              "We must act now because nobody else is coming to do it for us."),
    "misses": ("I think the cost is rising and that matters quite a lot. "
               "Children are watching what we do about it. "
               "Honestly nobody else is really going to come and fix this for us."),
}

FAILS = []


def ok(cond, msg):
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond:
        FAILS.append(msg)


def make_mic(name, text):
    wav = f"{S}/{name}.wav"
    if os.path.exists(wav):
        return wav
    mp3 = f"{S}/{name}.mp3"
    url = f"{BASE}/api/speak?text={urllib.parse.quote(text)}&language=en&persona=coach"
    urllib.request.urlretrieve(url, mp3)
    if os.path.getsize(mp3) < 2000:
        sys.exit("SKIP: Revolab TTS returned no audio (quota?)")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000",
                    "-ac", "1", "-sample_fmt", "s16", f"{S}/{name}_raw.wav"], check=True)
    # a beat of lead-in, then silence after so the recorder isn't cut mid-word
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{S}/{name}_raw.wav",
                    "-af", "adelay=700,apad=pad_dur=25", wav], check=True)
    return wav


def run_attempt(kind, text):
    mic = make_mic(kind, text)
    with sync_playwright() as p:
        b = p.chromium.launch(args=[
            "--autoplay-policy=no-user-gesture-required",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-audio-capture={mic}",
        ])
        page = b.new_page(viewport={"width": 1280, "height": 1000})
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.add_init_script("try{localStorage.setItem('residuals_onboarded','1')}catch(e){}")
        page.goto(f"{BASE}/", wait_until="networkidle")
        page.click('#drillsGrid .mode-card[data-mode="speech_analysis"]')
        page.wait_for_selector('#presetGrid .mode-card[data-preset="obama"]:visible', timeout=15000)
        page.click('#presetGrid .mode-card[data-preset="obama"]')
        page.wait_for_selector('#techniqueGrid .mode-card[data-tech="anaphora"]', timeout=10000)

        if kind == "lands":   # only need these structural checks once
            ok(page.locator("#mimicTopicCard.hidden").count() == 1,
               "the topic stays hidden until a technique is picked")

        page.click('#techniqueGrid .mode-card[data-tech="anaphora"]')
        page.wait_for_selector("#techniqueCard:not(.hidden)", timeout=10000)

        if kind == "lands":
            info = page.evaluate("""() => ({
              tag: (document.querySelector('.ex-tag')||{}).textContent||'',
              example: (document.querySelector('.ex-line')||{}).textContent||'',
              hint: document.getElementById('mimicHint').textContent,
              topicShown: !document.getElementById('mimicTopicCard').classList.contains('hidden'),
            })""")
            ok("His words" in info["tag"], f"the example is labelled as a real quote ({info['tag']!r})")
            ok("Yes, we can" in info["example"], f"the quote is shown ({info['example'][:40]!r})")
            ok("three sentences in a row" in info["hint"],
               f"the drill instruction is the hint, not generic advice ({info['hint'][:50]!r})")
            ok(info["topicShown"], "the topic appears once a technique is picked")

        page.wait_for_function(
            "document.getElementById('mimicTopicText').textContent.length > 12", timeout=20000)
        page.click("#mimicMicBtn")
        page.wait_for_function("() => mimicRecorder && mimicRecorder.state === 'recording'",
                               timeout=15000)
        page.wait_for_timeout(13000)
        page.click("#mimicMicBtn")
        page.wait_for_selector("#techniqueVerdict:not(.hidden)", timeout=90000)
        page.wait_for_timeout(800)

        v = page.evaluate("""() => ({
          landed: !!document.querySelector('.v-head.landed'),
          headline: (document.querySelector('.v-head')||{}).textContent.trim(),
          evidence: (document.querySelector('.v-evidence')||{}).textContent||'',
          chips: [...document.querySelectorAll('.v-chip')].map(c => c.textContent.trim()),
        })""")
        page.screenshot(path=f"{S}/verdict-{kind}.png", full_page=True)
        b.close()
        return v, errs


print("=== attempt that DOES use anaphora ===")
v, errs = run_attempt("lands", ATTEMPTS["lands"])
print(f"  {v['headline']}")
print(f"  evidence: {v['evidence'][:70]}")
print(f"  chips: {v['chips']}")
ok(v["landed"], "an attempt that uses anaphora is credited")
ok(len(v["evidence"]) > 4, "the verdict quotes the speaker's own words as proof")
ok(not errs, f"no console errors ({errs or 'none'})")

print("\n=== attempt that does NOT use it ===")
v2, errs2 = run_attempt("misses", ATTEMPTS["misses"])
print(f"  {v2['headline']}")
print(f"  chips: {v2['chips']}")
ok(not v2["landed"], "an attempt without anaphora is NOT credited")
ok(not errs2, f"no console errors ({errs2 or 'none'})")

print()
if FAILS:
    print(f"{len(FAILS)} FAILURES:")
    [print(" -", f) for f in FAILS]
    sys.exit(1)
print("ALL PASS")
