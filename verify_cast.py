"""Does the whole cast actually speak?

verify_live.py only ever feeds ONE pass, so it only exercises Ahmad's
bridge (segment 1) — it can't catch "Wei Ling and Ravi never spoke".
This drives a full multi-pass meeting through the real fake-mic path and
then reads the agent's TTS tap to see which voices actually spoke.

Pass timings leave a wide gap after each pass so the room finishes its
reply before the next pass starts — this tests the happy path, not
interruption handling.

Usage: uv run python verify_cast.py <path-to-agent-worker-log>
  (the worker must be started with its output redirected to that file:
   CUDA_VISIBLE_DEVICES= uv run python -m app.live_agent dev > agent.log 2>&1)
"""
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
S = os.path.join(tempfile.gettempdir(), "residuals-verify-cast")
os.makedirs(S, exist_ok=True)
AGENT_LOG = sys.argv[1] if len(sys.argv) > 1 else "agent.log"
if not os.path.exists(AGENT_LOG):
    sys.exit(f"agent worker log not found: {AGENT_LOG}\n{__doc__.strip().splitlines()[-3]}")

# four passes of real Malay on the Kesihatan topic (topic=3)
PASSES = [
    "Pada pendapat saya, rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa, "
    "kerana banyak cara percuma ada di sekeliling kita setiap hari.",
    "Sebagai contoh, setiap pagi kita boleh berjalan kaki di taman berhampiran rumah, "
    "minum air kosong yang cukup, dan tidur awal supaya badan berehat dengan baik.",
    "Saya faham ada yang kata masa menjadi masalah, tetapi sepuluh minit sehari pun sudah memadai "
    "untuk mula, dan itu tidak memerlukan wang langsung.",
    "Kesimpulannya, kesihatan bermula dengan disiplin harian, bukan dengan wang yang banyak. "
    "Itu sahaja pendirian saya, terima kasih.",
]

LEAD_S = 30.0      # Ahmad's cached opener is ~25s
GAP_S = 20.0       # room replies (up to ~15s) must finish before the next pass


def tts(text, path):
    url = f"{BASE}/api/speak?text={urllib.parse.quote(text)}&language=ms&persona=coach"
    for _ in range(3):
        try:
            urllib.request.urlretrieve(url, path)
            if os.path.getsize(path) > 2000:
                return True
        except Exception:
            time.sleep(1)
    return False


def dur(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(out.stdout.strip())


print("building the multi-pass mic track…")
parts, starts, t = [], [], LEAD_S
for i, text in enumerate(PASSES):
    mp3, wav = f"{S}/cast_p{i}.mp3", f"{S}/cast_p{i}.wav"
    if not os.path.exists(wav):
        if not tts(text, mp3):
            sys.exit("SKIP: Revolab TTS returned no audio (quota?) — cannot build the mic track")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3,
                        "-ar", "48000", "-ac", "1", "-sample_fmt", "s16", wav], check=True)
    starts.append(t)
    parts.append(wav)
    t += dur(wav) + GAP_S

total = t + 25.0
mic = f"{S}/cast-mic.wav"
inputs, filters = [], []
for i, wav in enumerate(parts):
    inputs += ["-i", wav]
    filters.append(f"[{i}:a]adelay={int(starts[i] * 1000)}|{int(starts[i] * 1000)}[p{i}]")
mixn = "".join(f"[p{i}]" for i in range(len(parts)))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
                ";".join(filters) + f";{mixn}amix=inputs={len(parts)}:duration=longest,"
                f"apad=whole_dur={total},aresample=48000", "-ac", "1", "-sample_fmt", "s16",
                mic], check=True)
print(f"  mic track {dur(mic):.0f}s, passes at {[round(s) for s in starts]}")

mark = os.path.getsize(AGENT_LOG) if os.path.exists(AGENT_LOG) else 0

with sync_playwright() as p:
    b = p.chromium.launch(args=[
        "--autoplay-policy=no-user-gesture-required",
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        f"--use-file-for-fake-audio-capture={mic}",
    ])
    page = b.new_page(viewport={"width": 1440, "height": 1000})
    page.goto(f"{BASE}/live.html?topic=3", wait_until="networkidle")
    page.click("#startBtn")
    page.wait_for_function(
        "document.getElementById('statusText').textContent.startsWith('Live')", timeout=45000)
    print("  live — running the meeting…")
    ticks, closed_itself = [], False
    deadline = time.time() + total
    while time.time() < deadline:
        state = page.evaluate("""() => ({
          done: [...document.querySelectorAll('#speechCheckList li')]
                  .filter(li => li.classList.contains('done'))
                  .map(li => li.textContent.trim()),
          shown: !document.getElementById('speechCheck').classList.contains('hidden'),
          report: !document.getElementById('meetingReport').classList.contains('hidden'),
        })""")
        if state["shown"] and state["done"] != ticks:
            ticks = state["done"]
            print(f"    checklist ✓ {ticks}")
        if state["report"]:
            closed_itself = True
            print("  report appeared (meeting closed on its own)")
            break
        time.sleep(1.0)
    else:
        page.click("#stopBtn")
        try:
            page.wait_for_selector("#meetingReport:not(.hidden)", timeout=30000)
            print("  report appeared after End meeting")
        except Exception:
            print("  WARNING: no report rendered")
    report_checklist = page.evaluate(
        "() => (window.__lastReport && window.__lastReport.checklist) || []")
    b.close()

# ---- who actually spoke? -------------------------------------------------
with open(AGENT_LOG, errors="ignore") as f:
    f.seek(mark)
    tail = f.read()

spoken = re.findall(r"TTS_TEXT voice=(\S+) lang=\S+ text='(.{0,70})", tail)
voices = {"ahmad": "Ahmad", "angel": "Wei Ling", "peter": "Ravi"}
seen = {}
print("\nlines spoken in the room:")
for v, txt in spoken:
    who = next((n for k, n in voices.items() if v.startswith(k)), v)
    seen.setdefault(who, 0)
    seen[who] += 1
    print(f"  [{who:8}] {txt}…")

print("\n--- result ---")
fails = []
for who in ("Ahmad", "Wei Ling", "Ravi"):
    n = seen.get(who, 0)
    print(f"{'PASS' if n else 'FAIL'}: {who} spoke {n} time(s)")
    if not n:
        fails.append(who)

done = [c["label"] for c in report_checklist if c["done"]]
missing = [c["label"] for c in report_checklist if not c["done"]]
if not report_checklist:
    print("FAIL: the report carried no checklist")
    fails.append("checklist")
else:
    print(f"{'PASS' if len(done) >= 3 else 'FAIL'}: checklist ticked {len(done)}/"
          f"{len(report_checklist)} — {done}")
    if missing:
        print(f"      still missing: {missing}")
    if len(done) < 3:
        fails.append("checklist")

print(f"{'PASS' if closed_itself else 'INFO'}: meeting "
      f"{'closed itself once the speech was complete' if closed_itself else 'was ended by the button'}")
sys.exit(1 if fails else 0)
