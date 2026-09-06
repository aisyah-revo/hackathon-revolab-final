"""Build the audio assets for the demo video: the meeting's four Malay
passes (as one timed fake-mic file), the English practice answer with
deliberate filler words + a real pause, and warmed world-leader caches."""
import os
import subprocess
import sys
import urllib.parse
import urllib.request

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/02ab0515-c6f7-4782-851c-9c243674db24/scratchpad"


def tts_mp3(text: str, language: str, path: str) -> None:
    url = f"{BASE}/api/speak?text={urllib.parse.quote(text)}&language={language}&persona=coach"
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(url, path)
            if os.path.getsize(path) > 2000:
                return
        except Exception:
            pass
    raise SystemExit(f"TTS failed for: {text[:60]}")


def to_wav(mp3: str, wav: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3,
                    "-ar", "48000", "-ac", "1", "-sample_fmt", "s16", wav], check=True)


def dur(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(out.stdout.strip())


# ---- the meeting: four Malay passes, paced for the discussion ----------
P1 = ("Pada pendapat saya, rakyat Malaysia boleh hidup lebih sihat tanpa membeli "
      "apa-apa kerana banyak cara percuma ada di sekeliling kita. Sebagai contoh, "
      "setiap pagi kita boleh bersenam di taman berhampiran rumah, minum air suam, "
      "dan tidur yang cukup.")
P2 = ("Saya tidak bersetuju sepenuhnya. Walaupun bersenam percuma, kebanyakan orang "
      "masih memilih cara yang mudah. Kita perlukan disiplin dan sokongan kawan-kawan "
      "untuk kekal konsisten setiap hari.")
P3 = ("Sebagai contoh yang konkrit, di kampung saya ramai penduduk berjalan kaki "
      "setiap pagi bersama rakan-rakan. Sokongan kumpulan itu membuatkan mereka "
      "berterusan, dan kesihatan mereka jelas bertambah baik.")
P4 = ("Kesimpulannya, hidup sihat tidak perlu mahal. Jalan kaki, air suam, dan tidur "
      "yang cukup. Yang paling penting ialah disiplin. Terima kasih.")

passes = []
for i, text in enumerate([P1, P2, P3, P4], 1):
    mp3, wav = f"{SHOT}/pass{i}.mp3", f"{SHOT}/pass{i}.wav"
    tts_mp3(text, "ms", mp3)
    to_wav(mp3, wav)
    passes.append((wav, dur(wav)))
    print(f"pass {i}: {dur(wav):.1f}s")

# 26s lead so the first pass lands AFTER Ahmad's ~20s opener; 5s gaps
# between passes (VAD turn ends); 10s tail so the close isn't cut.
inputs, filt = [], []
t = 26.0
for i, (wav, d) in enumerate(passes):
    inputs += ["-i", wav]
    filt.append(f"[{i}:a]adelay={int(t*1000)}|{int(t*1000)}[p{i}]")
    t += d + 5.0
total = t + 6.0
mix = "".join(f"[p{i}]" for i in range(len(passes)))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs,
                "-filter_complex", ";".join(filt) + f";{mix}amix=inputs={len(passes)}:duration=longest,apad=whole_dur={total}[out]",
                "-map", "[out]", "-ar", "48000", "-ac", "1", f"{SHOT}/meeting-mic.wav"], check=True)
print(f"meeting-mic.wav: {dur(f'{SHOT}/meeting-mic.wav'):.1f}s")

# ---- practice: English answer with real filler words + a hard pause -----
PA = "Um, I think the most important skill is, uh, listening carefully."
PB = ("For example, when you listen well, you understand the question better, "
      "and you can give a much stronger answer.")
tts_mp3(PA, "en", f"{SHOT}/pa.mp3"); to_wav(f"{SHOT}/pa.mp3", f"{SHOT}/pa.wav")
tts_mp3(PB, "en", f"{SHOT}/pb.mp3"); to_wav(f"{SHOT}/pb.mp3", f"{SHOT}/pb.wav")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                "-i", f"{SHOT}/pa.wav", "-i", f"{SHOT}/pb.wav",
                "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[cat];[cat]apad=pad_dur=2[out]",
                "-map", "[out]", f"{SHOT}/practice-mic.wav"], check=True)
print(f"practice-mic.wav: {dur(f'{SHOT}/practice-mic.wav'):.1f}s")

# ---- warm the world-leader caches (Obama + Mahathir) -------------------
for preset in ("obama", "mahathir"):
    req = urllib.request.Request(f"{BASE}/api/analyze-speech", method="POST",
                                 data=f"preset={preset}".encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=180) as r:
        body = r.read()
    print(f"preset {preset}: warmed ({len(body)} bytes)")

print("assets done")
