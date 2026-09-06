"""Learn from a real speech: two fixed world-leader presets (never an
arbitrary link — a live demo shouldn't depend on whatever a stranger pastes),
each pointing at a specific real clip. We fetch just that clip's audio,
transcribe it with Revolab STT, and run it through the exact same
deterministic delivery analytics used everywhere else in the product — pace,
filler words, hesitation pauses, clarity — plus an LLM structural/rhetorical
read (app/rhetoric_analysis.py). No new delivery-scoring logic here; a real
speaker's numbers are measured the same way a learner's answer is.

Never stores or serves the original audio/video — the clip is downloaded to
a temp directory, transcribed, and discarded before the request returns.
Only the derived transcript and numbers survive, the same fair-use posture a
written speech review takes. Each preset is analyzed once per server process
and cached — the download/STT/LLM round trip only happens on the first
request for a given leader.
"""
from __future__ import annotations

import os
import tempfile
import threading

import yt_dlp

from . import revolab_client
from .analytics import analyze_delivery
from .rhetoric_analysis import analyze_structure

MIN_CLIP_SECONDS = 15
MAX_CLIP_SECONDS = 120

# Fixed, hand-picked clips — a specific well-known speech, a start offset
# that skips the introduction/applause and lands on real substantive
# rhetoric, verified by ear when this was built. Never user-supplied.
PRESET_SPEAKERS = {
    "obama": {
        "id": "obama",
        "name": "Barack Obama",
        "title": "44th President of the United States",
        "clip_label": "Farewell Address · Chicago, 2017",
        "url": "https://www.youtube.com/watch?v=QDyjUIsD-wQ",
        "start_seconds": 95,
        "clip_seconds": 60,
        "language": "en",
    },
    "mahathir": {
        "id": "mahathir",
        "name": "Tun Dr Mahathir Mohamad",
        "title": "4th & 7th Prime Minister of Malaysia",
        "clip_label": "UN General Assembly · New York, 2019",
        "url": "https://www.youtube.com/watch?v=DbZ-RQHcc8g",
        "start_seconds": 420,
        "clip_seconds": 60,
        "language": "en",
    },
}


class SpeechAnalysisError(Exception):
    """A user-facing reason the clip couldn't be analyzed."""


def _download_clip(url: str, start_seconds: int, clip_seconds: int, out_dir: str) -> tuple[str, dict]:
    """Downloads only that one window of audio (yt-dlp's ranged download —
    never the whole video) and converts it to a plain wav. Returns
    (wav_path, video_info)."""

    def _range(info, ydl):
        return [{"start_time": start_seconds, "end_time": start_seconds + clip_seconds}]

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestaudio/best",
        "outtmpl": os.path.join(out_dir, "clip.%(ext)s"),
        "download_ranges": _range,
        "force_keyframes_at_cuts": True,
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
        "socket_timeout": 20,
        "noplaylist": True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as e:
        raise SpeechAnalysisError(
            "Couldn't fetch that clip right now — try again in a moment."
        ) from e

    wav_path = os.path.join(out_dir, "clip.wav")
    if not os.path.exists(wav_path):
        candidates = [f for f in os.listdir(out_dir) if f.endswith(".wav")]
        if not candidates:
            raise SpeechAnalysisError("Downloaded the clip but couldn't extract audio from it.")
        wav_path = os.path.join(out_dir, candidates[0])
    return wav_path, info


def _analyze_clip(url: str, start_seconds: int, clip_seconds: int, language: str | None, speaker_label: str) -> dict:
    clip_seconds = max(MIN_CLIP_SECONDS, min(clip_seconds, MAX_CLIP_SECONDS))

    with tempfile.TemporaryDirectory(prefix="speech-clip-") as tmp:
        wav_path, info = _download_clip(url, start_seconds, clip_seconds, tmp)
        with open(wav_path, "rb") as f:
            audio_bytes = f.read()
        # audio_bytes now lives only in memory; the tempdir (and the file on
        # disk) is removed the moment this `with` block exits below
        stt_result = revolab_client.transcribe(
            audio_bytes=audio_bytes,
            filename="clip.wav",
            content_type="audio/wav",
            language=language,
        )

    transcript = stt_result.get("text", "")
    duration_s = stt_result.get("duration_s") or 0.0
    confidence = stt_result.get("confidence") or 0.0
    segments = stt_result.get("segments") or []
    detected_language = "ms" if (stt_result.get("language") or "").lower().startswith("malay") else "en"

    result = analyze_delivery(transcript, duration_s, confidence, detected_language, segments=segments)
    structure = analyze_structure(transcript, speaker_label=speaker_label)

    return {
        "title": info.get("title") or "Untitled speech",
        "source_duration_s": info.get("duration"),
        "clip_seconds": clip_seconds,
        "transcript": transcript,
        "detected_language": detected_language,
        "tokens": result["tokens"],
        "duration_s": result["duration_s"],
        "wpm": result["wpm"],
        "pace_label": result["pace_label"],
        "filler_count": result["filler_count"],
        "clarity_pct": result["clarity_pct"],
        "pause_count": result["pause_count"],
        "longest_pause_s": result["longest_pause_s"],
        "segments": [
            {"start": round(s.get("start", 0), 2), "end": round(s.get("end", 0), 2), "text": s.get("text", "")}
            for s in segments
        ],
        "structure": structure,
    }


_preset_cache: dict[str, dict] = {}
_preset_locks: dict[str, threading.Lock] = {p: threading.Lock() for p in PRESET_SPEAKERS}


def analyze_preset(preset_id: str) -> dict:
    """The leader's delivery + structure report, computed once per server
    process and cached — a live demo shouldn't re-download and re-transcribe
    the same clip on every click."""
    preset = PRESET_SPEAKERS.get(preset_id)
    if not preset:
        raise SpeechAnalysisError("Unknown speaker.")

    if preset_id in _preset_cache:
        return _preset_cache[preset_id]

    with _preset_locks[preset_id]:
        if preset_id in _preset_cache:  # another request filled it while we waited
            return _preset_cache[preset_id]
        result = _analyze_clip(
            preset["url"], preset["start_seconds"], preset["clip_seconds"],
            preset["language"], speaker_label=f"{preset['name']}, {preset['title']}",
        )
        result["preset_id"] = preset_id
        result["name"] = preset["name"]
        result["leader_title"] = preset["title"]
        result["clip_label"] = preset["clip_label"]
        _preset_cache[preset_id] = result
        return result
