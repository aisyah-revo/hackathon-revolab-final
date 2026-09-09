"""Does the room's voice actually reach the listener's speakers?

The agent-side TTS log proves a line was SUBMITTED for synthesis, not that
a single sample reached the browser — a gap that hid a real bug: every
audio track was attached to one shared <audio> element, so the cached
opener replaced the session's TTS track and unpublishing the opener left
the page silent for the rest of the meeting while the stage kept lighting
up.

This measures audio in the page: it taps every subscribed track through
WebAudio and reports peak level per phase — during the opener, and during
a reply that lands after it.

Usage: uv run python verify_audio.py
"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
S = os.path.join(tempfile.gettempdir(), "residuals-verify-audio")
os.makedirs(S, exist_ok=True)

SPEECH = ("Pada pendapat saya, rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa, "
          "kerana banyak cara percuma ada di sekeliling kita setiap hari.")
LEAD_S = 30.0   # the cached opener is ~25s — speak once it's done

# Tap every subscribed audio track into one analyser and keep a running peak.
# Tracks are rescanned, not just hooked on subscribe: the session's track can
# be subscribed before this code runs.
TAP_JS = """
async () => {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  await ctx.resume();
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  const seen = new WeakSet();
  const hook = (mst) => {
    if (!mst || mst.kind !== 'audio' || seen.has(mst)) return;
    seen.add(mst);
    ctx.createMediaStreamSource(new MediaStream([mst])).connect(analyser);
    window.__tapped = (window.__tapped || 0) + 1;
  };
  window.__scan = setInterval(() => {
    window.__room.remoteParticipants.forEach(p =>
      p.trackPublications.forEach(pub => hook(pub.track && pub.track.mediaStreamTrack)));
  }, 300);
  const buf = new Float32Array(analyser.fftSize);
  window.__peak = 0;
  window.__resetPeak = () => { window.__peak = 0; };
  setInterval(() => {
    analyser.getFloatTimeDomainData(buf);
    let m = 0;
    for (let i = 0; i < buf.length; i++) m = Math.max(m, Math.abs(buf[i]));
    if (m > window.__peak) window.__peak = m;
  }, 50);
  return 'ok';
}
"""


def peak(page):
    return page.evaluate("() => window.__peak || 0")


# The decisive check. A track can carry perfect audio and still be silent for
# the listener if no <audio> element is playing it — which is exactly the bug
# this file exists for. So ask the DOM, not the track: for every subscribed
# remote audio track, is there a media element holding it that isn't paused?
PLAYBACK_JS = """
() => {
  const live = [];
  window.__room.remoteParticipants.forEach(p => p.trackPublications.forEach(pub => {
    const mst = pub.track && pub.track.mediaStreamTrack;
    if (mst && mst.kind === 'audio' && mst.readyState === 'live') live.push(mst.id);
  }));
  const playing = [];
  document.querySelectorAll('audio,video').forEach(el => {
    const src = el.srcObject;
    if (!src || !src.getAudioTracks) return;
    src.getAudioTracks().forEach(t => {
      if (t.readyState === 'live' && !el.paused) playing.push(t.id);
    });
  });
  return { live, playing, orphans: live.filter(id => !playing.includes(id)) };
}
"""


def playback(page, label):
    st = page.evaluate(PLAYBACK_JS)
    print(f"    {label}: {len(st['live'])} live track(s), {len(st['playing'])} being played")
    return st


print("preparing the speaker's audio…")
mp3, wav, mic = f"{S}/a.mp3", f"{S}/a.wav", f"{S}/mic.wav"
if not os.path.exists(mic):
    url = f"{BASE}/api/speak?text={urllib.parse.quote(SPEECH)}&language=ms&persona=coach"
    urllib.request.urlretrieve(url, mp3)
    if os.path.getsize(mp3) < 2000:
        sys.exit("SKIP: Revolab TTS returned no audio (quota?)")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000",
                    "-ac", "1", "-sample_fmt", "s16", wav], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af",
                    f"adelay={int(LEAD_S * 1000)},apad=pad_dur=90", mic], check=True)

fails = []
with sync_playwright() as p:
    b = p.chromium.launch(args=[
        "--autoplay-policy=no-user-gesture-required",
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        f"--use-file-for-fake-audio-capture={mic}",
    ])
    page = b.new_page(viewport={"width": 1280, "height": 900})
    page.goto(f"{BASE}/live.html?topic=3", wait_until="networkidle")
    page.click("#startBtn")
    page.wait_for_function(
        "document.getElementById('statusText').textContent.startsWith('Live')", timeout=45000)
    print(" ", page.evaluate(TAP_JS), "— tapping room audio")

    # ---- phase 1: the cached opener -------------------------------------
    page.wait_for_timeout(12000)
    opener_peak = peak(page)
    tapped = page.evaluate("() => window.__tapped || 0")
    print(f"  opener      peak={opener_peak:.4f}  (tracks tapped: {tapped})")
    if opener_peak < 0.01:
        print("FAIL: the opener produced no audible audio in the page")
        fails.append("opener")
    else:
        print("PASS: the opener is audible")

    # ---- phase 2: a reply AFTER the opener's track went away ------------
    # This is the regression that matters: the opener publishes its own
    # track and unpublishes it when done. Everything spoken after that has
    # to still reach the listener.
    page.wait_for_function("document.getElementById('clubStage').dataset.state !== 'speaking'",
                           timeout=60000)
    page.evaluate("() => window.__resetPeak()")
    print("  opener finished — waiting for the room to reply to the speaker…")

    deadline = time.time() + 90
    reply_peak = 0.0
    spoke = False
    while time.time() < deadline:
        if page.evaluate("document.getElementById('clubStage').dataset.state === 'speaking'"):
            spoke = True
            page.wait_for_timeout(4000)
            reply_peak = max(reply_peak, peak(page))
            break
        time.sleep(0.4)

    if not spoke:
        print("FAIL: the room never replied at all (nothing to measure)")
        fails.append("reply")
    else:
        print(f"  reply       peak={reply_peak:.4f}")
        if reply_peak < 0.01:
            print("FAIL: the room is SPEAKING but its track carries no audio")
            fails.append("reply-audio")
        else:
            print("PASS: the reply's track carries audio")

        st = playback(page, "playback")
        if st["orphans"]:
            print(f"FAIL: {len(st['orphans'])} live track(s) are not being played by any "
                  "<audio> element — the room is speaking to a muted page")
            fails.append("playback")
        elif not st["live"]:
            print("FAIL: no live audio track subscribed at all")
            fails.append("playback")
        else:
            print("PASS: every live track is attached to a playing element")

    page.evaluate("() => clearInterval(window.__scan)")
    b.close()

print()
sys.exit(1 if fails else 0)
