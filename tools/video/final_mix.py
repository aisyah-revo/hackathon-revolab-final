"""Final demo-video audio: take-6's real captured room audio (all three
voices + opener) with the learner's pass wavs layered at their exact mic
timings, a soft chord-pad bed, and edge-tts narration — mixed against the
concatenated timeline and loudness-normalized."""
import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts

S = Path("/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad")
V = S / "video"
FINAL = Path("/mnt/data/users/jupyter/hackathon-revolab-final/Residuals-Demo.mp4")

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"FAILED: {cmd[:6]}...\n{r.stderr[-1500:]}")


def dur(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(o.stdout.strip())


manifest = json.loads((V / "manifest.json").read_text())
mt = [e for e in manifest["events"] if e["segment"] == "meeting"]
cap_t = next(e["t"] for e in mt if "audio_capture:ok" in e["event"])
live_t = next(e["t"] for e in mt if e["event"] == "live")
meet_dur = next(e["t"] for e in mt if e["event"] == "audio_stopped")

# ---- meeting audio: captured room voices + the learner's passes ----------
inputs = ["-i", str(V / "meeting-audio.webm")]
for i in range(1, 6):
    inputs += ["-i", str(S / f"pass{i}.wav")]
f = [f"[0:a]aresample=48000,adelay={int(cap_t*1000)}|{int(cap_t*1000)},volume=2.0[room]"]
for i, start in enumerate([26.0, 46.5, 64.4, 82.3, 102.4], 1):
    ms = int((live_t + start) * 1000)
    f.append(f"[{i}:a]aresample=48000,volume=2.1,adelay={ms}|{ms}[p{i}]")
mixn = "[room]" + "".join(f"[p{i}]" for i in range(1, 6))
run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
     ";".join(f) + f";{mixn}amix=inputs=6:duration=longest,apad=whole_dur={meet_dur},alimiter=limit=0.95[aout]",
     "-map", "[aout]", "-t", meet_dur, str(V / "meeting-final.wav")])
print(f"meeting-final.wav: {dur(V / 'meeting-final.wav'):.1f}s")

# ---- rebuild seg_meeting + master ----------------------------------------
run(["ffmpeg", "-y", "-loglevel", "error", "-i", manifest["paths"]["meeting"],
     "-i", str(V / "meeting-final.wav"),
     "-vf", "scale=1600:900:force_original_aspect_ratio=decrease,pad=1600:900:(ow-iw)/2:(oh-ih)/2,format=yuv420p,fps=30",
     "-map", "0:v", "-map", "1:a", *ENC, "-shortest", str(V / "seg_meeting.mp4")])
order = ["card_title", "seg_onboarding", "seg_meeting", "seg_practice", "seg_leader", "card_outro"]
(V / "concat.txt").write_text("".join(f"file '{V / o}.mp4'\n" for o in order))
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
     "-i", str(V / "concat.txt"), "-c", "copy", str(V / "master.mp4")])
master_dur = dur(V / "master.mp4")
offsets, t = {}, 0.0
for o in order:
    offsets[o] = t
    t += dur(V / f"{o}.mp4")
print(f"master: {master_dur:.1f}s", {k: round(v, 1) for k, v in offsets.items()})

# ---- music bed (Am F C G pad) + narration + final mix ---------------------
if not (V / "music.wav").exists():
    CHORDS = [(110.0, 164.8, 220.0, 261.6), (87.3, 130.8, 174.6, 220.0),
              (130.8, 196.0, 261.6, 329.6), (98.0, 146.8, 196.0, 246.9)]
    for ci, ch in enumerate(CHORDS):
        parts = "".join([f"-f lavfi -i sine=frequency={fq}:duration=3.4 " for fq in ch]).split()
        fc = "".join(f"[{i}:a]" for i in range(4))
        run(["ffmpeg", "-y", "-loglevel", "error", *parts,
             "-filter_complex",
             f"{fc}amix=inputs=4:duration=first,volume=0.22,afade=t=in:st=0:d=0.5,afade=t=out:st=2.9:d=0.5,lowpass=f=1100,aecho=0.7:0.5:120|0.25:0.3|0.2,aresample=48000[a]",
             "-map", "[a]", str(V / f"chord_{ci}.wav")])
    (V / "chordloop.txt").write_text("".join(f"file '{V / f'chord_{c}.wav'}'\n" for c in range(4)))
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-stream_loop", "-1", "-i", str(V / "chordloop.txt"),
         "-t", f"{master_dur + 1:.1f}", "-c", "copy", str(V / "music.wav")])
print(f"music.wav: {dur(V / 'music.wav'):.1f}s")

NARRATIONS = [
    ("onboarding", 1.2, "This is Residuals — a speaking club like Toastmasters, in both Malay and English. Two questions, and it already knows where you should start."),
    ("meeting", 0.2, "A live club meeting. Ahmad hosts — and the room argues back."),
    ("meeting", "report_visible", "The report appears instantly. Every number comes from Revolab speech recognition — pace, pauses, filler words."),
    ("practice", 1.4, "Every drill measures your own voice."),
    ("practice", "analysis_visible", "The timeline shows exactly where I hesitated — and a model answer is one tap away."),
    ("leader", "leader_card_clicked", "The same ruler measures world leaders — real techniques, with their actual words."),
    ("leader", "home_progress", "Toastmasters charges fees and runs on a schedule. This room opens at two a.m., in Malay — the language every Malaysian student is examined in. That is the business."),
]


def ev(segment, event):
    return next(e["t"] for e in manifest["events"]
                if e["segment"] == segment and e["event"] == event)


clips = []
for i, (seg, anchor, text) in enumerate(NARRATIONS):
    t_in = ev(seg, anchor) if isinstance(anchor, str) else anchor
    abs_t = offsets["seg_" + seg] + t_in + 0.6
    mp3 = V / f"narr_{i}.mp3"
    if not mp3.exists():
        asyncio.run(edge_tts.Communicate(text, "en-US-JennyNeural", rate="+8%").save(str(mp3)))
    clips.append((mp3, abs_t))
    print(f"narr_{i}: @ {abs_t:.1f}s ({dur(mp3):.1f}s)")

inputs = ["-i", str(V / "master.mp4"), "-i", str(V / "music.wav")]
for mp3, _ in clips:
    inputs += ["-i", str(mp3)]
f = [f"[1:a]volume=0.32,afade=t=in:st=0:d=1.5,afade=t=out:st={master_dur-2:.1f}:d=2[mus]"]
for i, (_, t) in enumerate(clips):
    ms = int(t * 1000)
    f.append(f"[{i+2}:a]aresample=48000,volume=2.6,adelay={ms}|{ms}[n{i}]")
mixn = "".join(f"[n{i}]" for i in range(len(clips)))
run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
     ";".join(f + [f"[0:a][mus]amix=inputs=2:duration=first:dropout_transition=0[base]",
                  f"[base]{mixn}amix=inputs={len(clips)+1}:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]"]),
     "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", str(FINAL)])
print(f"\nFINAL: {FINAL}  {dur(FINAL):.1f}s  ({FINAL.stat().st_size/1e6:.1f} MB)")
