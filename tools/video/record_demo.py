"""Record the demo-video segments: real app, real meeting, real practice —
Playwright drives, Chromium's video recorder films (1600x900), and the
meeting's room audio (opener + all voices + my synthetic passes) is captured
in-page from the LiveKit audio element + mic track via MediaRecorder.

Outputs into scratchdir/video/: seg_*.webm, meeting-audio.webm,
events.json (absolute-time event log for narration sync).
"""
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
OUT = Path("/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad/video")
OUT.mkdir(exist_ok=True)
MEETING_MIC = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad/meeting-mic.wav"
PRACTICE_MIC = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad/practice-mic.wav"

EVENTS = []  # {segment, event, t} — t in seconds from each segment's video start


def log(segment, event, t):
    EVENTS.append({"segment": segment, "event": event, "t": round(t, 2)})
    print(f"  [{segment:>8}] {t:7.2f}s  {event}")


def launch(p, mic_file=None):
    args = ["--autoplay-policy=no-user-gesture-required",
            "--use-fake-ui-for-media-stream"]
    if mic_file:
        args += ["--use-fake-device-for-media-stream",
                 f"--use-file-for-fake-audio-capture={mic_file}"]
    return p.chromium.launch(args=args)


def new_recording_context(b, segment):
    ctx = b.new_context(viewport={"width": 1600, "height": 900},
                        record_video_dir=str(OUT),
                        record_video_size={"width": 1600, "height": 900})
    page = ctx.new_page()
    page.on("console", lambda m: print("  [console]", m.text[:160]) if m.type == "error" else None)
    return ctx, page


# ---------------------------------------------------------------- onboarding
def record_onboarding(p):
    print("== onboarding ==")
    b = launch(p)
    ctx, page = new_recording_context(b, "onboarding")
    t0 = time.time()
    page.goto(f"{BASE}/", wait_until="networkidle")
    log("onboarding", "onboard_visible", time.time() - t0)
    page.wait_for_timeout(2600)
    page.click("#onboardLangMs")
    log("onboarding", "picked_ms", time.time() - t0)
    page.wait_for_timeout(1800)
    page.click('#onboardGoals .mode-card[data-goal="fillers"]')
    log("onboarding", "picked_goal", time.time() - t0)
    page.wait_for_selector('#drillsGrid .mode-card.recommended', timeout=10000)
    log("onboarding", "home_recommended", time.time() - t0)
    page.wait_for_timeout(3200)
    page.evaluate("document.querySelector('#drillsGrid .mode-card.recommended').scrollIntoView({behavior:'smooth', block:'center'})")
    page.wait_for_timeout(2800)
    # up to The Podium card, end on it — the hand-off to segment 2
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
    page.wait_for_timeout(1600)
    log("onboarding", "end", time.time() - t0)
    ctx.close()
    vid = page.video.path()
    b.close()
    return vid


# ------------------------------------------------------------------ meeting
START_CAP_JS = """
async () => {
  try {
    const acap = new (window.AudioContext || window.webkitAudioContext)();
    await acap.resume();   // contexts start suspended without a user gesture
    const dest = acap.createMediaStreamDestination();
    const seen = new WeakSet();
    let hooked = 0;
    const addTrack = (t) => {
      if (!t || t.kind !== 'audio' || seen.has(t)) return;
      try {
        seen.add(t);
        acap.createMediaStreamSource(new MediaStream([t])).connect(dest);
        hooked++;
      } catch (e) {}
    };
    const scan = () => {
      // remote voices (the session's main track subscribes around connect —
      // events alone can miss it, so rescan continuously)
      window.__room.remoteParticipants.forEach(part => {
        part.trackPublications.forEach(pub => addTrack(pub.track && pub.track.mediaStreamTrack));
      });
      // my own passes through the (fake) mic
      try {
        window.__room.localParticipant.audioTracks?.forEach(pub => {
          addTrack(pub.track && pub.track.mediaStreamTrack);
        });
      } catch (e) {}
    };
    scan();
    window.__room.on('trackSubscribed', (track) => addTrack(track && track.mediaStreamTrack));
    window.__capScan = setInterval(scan, 500);
    const rec = new MediaRecorder(dest.stream, {mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 160000});
    window.__capChunks = [];
    rec.ondataavailable = e => { if (e.data.size) window.__capChunks.push(e.data); };
    rec.start(500);
    window.__cap = rec;
    return 'ok state=' + acap.state + ' hooked=' + hooked;
  } catch (e) { return 'ERR: ' + e.message; }
}
"""

STOP_CAP_JS = """
async () => {
  if (!window.__cap) return null;
  clearInterval(window.__capScan);
  const rec = window.__cap;
  await new Promise(res => { rec.onstop = res; rec.stop(); });
  const blob = new Blob(window.__capChunks, {type: 'audio/webm'});
  const buf = new Uint8Array(await blob.arrayBuffer());
  let bin = '';
  const CH = 32768;
  for (let i = 0; i < buf.length; i += CH) bin += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
  return btoa(bin);
}
"""


def record_meeting(p):
    print("== meeting ==")
    b = launch(p, mic_file=MEETING_MIC)
    ctx, page = new_recording_context(b, "meeting")
    t0 = time.time()
    page.goto(f"{BASE}/live.html?topic=3", wait_until="networkidle")
    page.wait_for_timeout(1500)
    page.click("#startBtn")
    log("meeting", "join_clicked", time.time() - t0)
    page.wait_for_function("document.getElementById('statusText').textContent.startsWith('Live')", timeout=60000)
    log("meeting", "live", time.time() - t0)
    cap = page.evaluate(START_CAP_JS)
    log("meeting", f"audio_capture:{cap}", time.time() - t0)
    if not cap.startswith("ok"):
        page.wait_for_timeout(800)
        cap = page.evaluate(START_CAP_JS)
        log("meeting", f"audio_capture_retry:{cap}", time.time() - t0)
    # wait for the opener to actually start
    page.wait_for_function("document.getElementById('clubStage').dataset.state === 'speaking'", timeout=30000)
    log("meeting", "opener_speaking", time.time() - t0)
    # poll stage transitions while the discussion runs — these markers let
    # assembly jump-cut the dead air between speaking turns
    last = None
    deadline = time.time() + 260
    while time.time() < deadline:
        st = page.evaluate("document.getElementById('clubStage').dataset.active + '/' + document.getElementById('clubStage').dataset.state")
        if st != last:
            log("meeting", f"stage:{st}", time.time() - t0)
            last = st
        if not page.evaluate("document.getElementById('meetingReport').classList.contains('hidden')"):
            break
        time.sleep(0.4)
    log("meeting", "report_visible", time.time() - t0)
    if last is None and time.time() > deadline:
        raise SystemExit("meeting never produced a report")
    page.wait_for_timeout(1500)
    # scroll the report slowly — this is the narration window
    for i in range(1, 6):
        page.evaluate(f"window.scrollTo({{top: document.body.scrollHeight * {i * 0.2}, behavior: 'smooth'}})")
        page.wait_for_timeout(2300)
    log("meeting", "report_scrolled", time.time() - t0)
    audio_b64 = page.evaluate(STOP_CAP_JS)
    log("meeting", "audio_stopped", time.time() - t0)
    if not audio_b64:
        raise SystemExit("meeting audio capture failed (empty)")
    (OUT / "meeting-audio.webm").write_bytes(__import__("base64").b64decode(audio_b64))
    ctx.close()
    vid = page.video.path()
    b.close()
    return vid


# ----------------------------------------------------------------- practice
def record_practice(p):
    print("== practice ==")
    b = launch(p, mic_file=PRACTICE_MIC)
    ctx, page = new_recording_context(b, "practice")
    t0 = time.time()
    page.goto(f"{BASE}/?mode=practice", wait_until="networkidle")
    page.wait_for_function("!document.getElementById('sessionView').classList.contains('hidden') && document.getElementById('questionText').textContent.length > 10", timeout=20000)
    log("practice", "question_visible", time.time() - t0)
    page.wait_for_timeout(3000)
    page.click("#micBtn")
    page.wait_for_function("() => mediaRecorder && mediaRecorder.state === 'recording'", timeout=15000)
    log("practice", "recording", time.time() - t0)
    page.wait_for_timeout(14000)  # the fake-mic answer: um, uh, and a hard pause
    page.click("#micBtn")
    page.wait_for_selector("#analysis:not(.hidden)", timeout=90000)
    log("practice", "analysis_visible", time.time() - t0)
    page.wait_for_timeout(2500)
    # model answer + critique (shared analysis view) — skip silently if absent
    has_btn = page.evaluate("!document.getElementById('modelAnswerBtn').classList.contains('hidden')")
    if has_btn:
        page.evaluate("document.getElementById('modelAnswerBtn').scrollIntoView({behavior:'smooth', block:'center'})")
        page.wait_for_timeout(900)
        page.click("#modelAnswerBtn")
        log("practice", "critique_clicked", time.time() - t0)
        page.wait_for_selector("#modelAnswerBox:not(.hidden)", timeout=60000)
        log("practice", "critique_visible", time.time() - t0)
        page.wait_for_timeout(3500)
    else:
        page.wait_for_timeout(3500)
    log("practice", "end", time.time() - t0)
    ctx.close()
    vid = page.video.path()
    b.close()
    return vid


# ------------------------------------------------------------ leader + home
def record_leader_home(p):
    print("== leader+home ==")
    b = launch(p)
    ctx, page = new_recording_context(b, "leader")
    page.add_init_script("try{localStorage.setItem('residuals_onboarded','1')}catch(e){}")
    t0 = time.time()
    page.goto(f"{BASE}/", wait_until="networkidle")
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('#drillsGrid .mode-card[data-mode=\"speech_analysis\"]').scrollIntoView({behavior:'smooth', block:'center'})")
    page.wait_for_timeout(1400)
    page.click('#drillsGrid .mode-card[data-mode="speech_analysis"]')
    log("leader", "leader_card_clicked", time.time() - t0)
    page.wait_for_selector('#presetGrid .mode-card[data-preset="obama"]', timeout=15000)
    log("leader", "presets_visible", time.time() - t0)
    page.wait_for_timeout(2200)
    page.click('#presetGrid .mode-card[data-preset="obama"]')
    log("leader", "obama_clicked", time.time() - t0)
    # cached analysis should render quickly
    page.wait_for_selector("#speechReport:not(.hidden)", timeout=60000)
    log("leader", "obama_analysis", time.time() - t0)
    for i in range(1, 5):
        page.evaluate(f"window.scrollTo({{top: document.body.scrollHeight * {i * 0.25}, behavior: 'smooth'}})")
        page.wait_for_timeout(1900)
    page.goto(f"{BASE}/", wait_until="networkidle")
    page.wait_for_timeout(1200)
    page.wait_for_selector("#progressCard:not(.hidden)", timeout=20000)
    log("leader", "home_progress", time.time() - t0)
    page.evaluate("document.getElementById('progressCard').scrollIntoView({behavior:'smooth', block:'center'})")
    page.wait_for_timeout(5200)
    log("leader", "end", time.time() - t0)
    ctx.close()
    vid = page.video.path()
    b.close()
    return vid


if __name__ == "__main__":
    import sys as _sys
    only = _sys.argv[1] if len(_sys.argv) > 1 else None
    fns = {"onboarding": record_onboarding, "meeting": record_meeting,
           "practice": record_practice, "leader": record_leader_home}
    with sync_playwright() as p:
        paths = {}
        for name, fn in fns.items():
            if only and name != only:
                continue
            paths[name] = fn(p)
            print("  ->", paths[name])
    # merge into the existing manifest if one is present (partial re-records)
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"paths": {}, "events": []}
    manifest["paths"].update(paths)
    if only:
        manifest["events"] = [e for e in manifest["events"] if e["segment"] != only] + EVENTS
    else:
        manifest["events"] = EVENTS
    manifest_path.write_text(json.dumps(manifest, indent=1))
    print("SEGMENTS DONE:", ", ".join(paths))
    print(json.dumps(manifest["events"], indent=1))
