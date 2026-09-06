"""Assemble the demo video: normalize segments to one codec, lay the meeting's
room audio under its video, generate per-segment narration with edge-tts,
delay+mix everything against the concatenated timeline, and render the final
H.264/AAC MP4."""
import asyncio
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
S = Path("/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad")
V = S / "video"
FINAL = Path("/mnt/data/users/jupyter/hackathon-revolab-final/Residuals-Demo.mp4")

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"FFMPEG FAILED: {' '.join(cmd[:8])}...\n{r.stderr[-2000:]}")


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(out.stdout.strip())


def ev(segment, event, manifest):
    for e in manifest["events"]:
        if e["segment"] == segment and e["event"] == event:
            return e["t"]
    raise KeyError(f"{segment}/{event}")


manifest = json.loads((V / "manifest.json").read_text())

# ---- 1. cards -> stills -> short clips ----------------------------------
for card, out, secs, fade in [("card_title.html", "card_title", 4.0, 0.5),
                              ("card_outro.html", "card_outro", 7.5, 0.8)]:
    png = V / f"{out}.png"
    if not png.exists():
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 900})
            pg.goto(f"file://{S / card}")
            pg.wait_for_timeout(900)  # fonts
            pg.screenshot(path=str(png))
            b.close()
    mp4 = V / f"{out}.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
         "-t", str(secs), "-vf", f"fade=t=in:st=0:d={fade},fade=t=out:st={secs - fade}:d={fade},format=yuv420p",
         *ENC, "-shortest", str(mp4)])
    print(f"{out}: {dur(mp4):.1f}s")

# ---- 2. normalize the four segments -------------------------------------
sil = "anullsrc=r=48000:cl=stereo"
for name in ("onboarding", "practice", "leader"):
    out = V / f"seg_{name}.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", manifest["paths"][name],
         "-f", "lavfi", "-i", sil,
         "-vf", "scale=1600:900:force_original_aspect_ratio=decrease,pad=1600:900:(ow-iw)/2:(oh-ih)/2,format=yuv420p,fps=30",
         *ENC, "-shortest", str(out)])
    print(f"seg_{name}: {dur(out):.1f}s")

# meeting: room audio recorded from t=audio_capture (3.42s) into the video
m_off = next(e["t"] for e in manifest["events"]
             if e["segment"] == "meeting" and "audio_capture:ok" in e["event"])
ms = int(m_off * 1000)
run(["ffmpeg", "-y", "-loglevel", "error",
     "-i", manifest["paths"]["meeting"], "-i", str(V / "meeting-audio.webm"),
     "-f", "lavfi", "-i", sil,
     "-vf", "scale=1600:900:force_original_aspect_ratio=decrease,pad=1600:900:(ow-iw)/2:(oh-ih)/2,format=yuv420p,fps=30",
     "-filter_complex",
     f"[1:a]adelay={ms}|{ms},apad,aresample=48000[a0];[2:a]atrim=0:{dur(manifest['paths']['meeting']):.3f}[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=0,volume=1.9[aout]",
     "-map", "0:v", "-map", "[aout]", *ENC, "-shortest", str(V / "seg_meeting.mp4")])
print(f"seg_meeting: {dur(V / 'seg_meeting.mp4'):.1f}s")

# ---- 3. concatenated silent-except-meeting master ------------------------
concat = V / "master.mp4"
lst = V / "concat.txt"
order = ["card_title", "seg_onboarding", "seg_meeting", "seg_practice", "seg_leader", "card_outro"]
lst.write_text("".join(f"file '{V / o}.mp4'\n" for o in order))
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
     "-c", "copy", str(concat)])
master_dur = dur(concat)
offsets = {}
t = 0.0
for o in order:
    offsets[o] = t
    t += dur(V / f"{o}.mp4")
print(f"master: {master_dur:.1f}s", {k: round(v, 1) for k, v in offsets.items()})

# ---- 4. narration ---------------------------------------------------------
NARRATIONS = [
    ("onboarding", 1.2, "This is Residuals — a speaking club like Toastmasters, in both Malay and English. Two questions, and it already knows where you should start."),
    ("meeting", 0.2, "A live club meeting. Ahmad hosts — and the room argues back."),
    ("meeting", "report_visible", "The report appears instantly. Every number comes from Revolab speech recognition — pace, pauses, filler words."),
    ("practice", 1.4, "Every drill measures your own voice."),
    ("practice", "analysis_visible", "The timeline shows exactly where I hesitated — and a model answer is one tap away."),
    ("leader", "leader_card_clicked", "The same ruler measures world leaders — real techniques, with their actual words."),
    ("leader", "home_progress", "Toastmasters charges fees and runs on a schedule. This room opens at two a.m., in Malay — the language every Malaysian student is examined in. That is the business."),
]

import edge_tts
clips = []
for i, (seg, anchor, text) in enumerate(NARRATIONS):
    at = anchor if isinstance(anchor, str) else None
    t_in_seg = ev(seg, at, manifest) if at else anchor
    seg_key = "seg_" + seg
    abs_t = offsets[seg_key] + t_in_seg + 0.6
    mp3 = V / f"narr_{i}.mp3"
    asyncio.run(edge_tts.Communicate(text, "en-US-JennyNeural", rate="+8%").save(str(mp3)))
    clips.append((mp3, abs_t))
    print(f"narr_{i}: @ {abs_t:.1f}s  ({dur(mp3):.1f}s)  {text[:48]}...")

# ---- 5. mix narration over the master ------------------------------------
inputs = ["-i", str(concat)]
for mp3, _ in clips:
    inputs += ["-i", str(mp3)]
f = []
for i, (_, t) in enumerate(clips):
    ms = int(t * 1000)
    f.append(f"[{i + 1}:a]aresample=48000,volume=1.7,adelay={ms}|{ms}[n{i}]")
base = f"[0:a]volume=1.0[base]"
mix = "".join(f"[n{i}]" for i in range(len(clips)))
run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
     ";".join(f + [base, f"[base]{mix}amix=inputs={len(clips) + 1}:duration=first:dropout_transition=0,alimiter=limit=0.97[aout]"]),
     "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", str(FINAL)])
print(f"\nFINAL: {FINAL}  {dur(FINAL):.1f}s  ({FINAL.stat().st_size / 1e6:.1f} MB)")
