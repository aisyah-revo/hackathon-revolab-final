"""Analyze a public speech from a YouTube link: fetch just the opening clip
of audio, transcribe it with Revolab STT, and run it through the exact same
deterministic delivery analytics used everywhere else in the product — pace,
filler words, hesitation pauses, clarity. No new scoring logic here; a real
speaker's numbers are measured the same way a learner's answer is.

Never stores or serves the original audio/video — the clip is downloaded to
a temp directory, transcribed, and discarded before the request returns.
Only the derived transcript and numbers survive, the same fair-use posture a
written speech review takes.
"""
from __future__ import annotations

import os
import tempfile
import urllib.parse

import yt_dlp

from . import revolab_client
from .analytics import analyze_delivery

MAX_CLIP_SECONDS = 120
MIN_CLIP_SECONDS = 15
_ALLOWED_HOSTS = {"www.youtube.com", "youtube.com", "youtu.be", "m.youtube.com"}


class SpeechAnalysisError(Exception):
    """A user-facing reason the clip couldn't be analyzed."""


def _validate_youtube_url(url: str) -> None:
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
    except Exception as e:
        raise SpeechAnalysisError("That doesn't look like a valid URL.") from e
    if host not in _ALLOWED_HOSTS:
        raise SpeechAnalysisError("Only youtube.com / youtu.be links are supported.")


def _download_clip(url: str, clip_seconds: int, out_dir: str) -> tuple[str, dict]:
    """Downloads just the leading `clip_seconds` of audio (yt-dlp's ranged
    download — never the whole video, however long the real speech runs) and
    converts it to a plain wav. Returns (wav_path, video_info)."""

    def _range(info, ydl):
        return [{"start_time": 0, "end_time": clip_seconds}]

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
            "Couldn't fetch that video — it may be private, region-locked, "
            "a livestream, or just unavailable. Try a different link."
        ) from e

    wav_path = os.path.join(out_dir, "clip.wav")
    if not os.path.exists(wav_path):
        candidates = [f for f in os.listdir(out_dir) if f.endswith(".wav")]
        if not candidates:
            raise SpeechAnalysisError("Downloaded the video but couldn't extract audio from it.")
        wav_path = os.path.join(out_dir, candidates[0])
    return wav_path, info


def analyze_from_url(url: str, clip_seconds: int = 60, language: str | None = None) -> dict:
    """The speaker's own delivery report: same shape the practice analysis
    view already renders (wpm, filler_count, pause_count, clarity_pct,
    segments, tokens…), plus the video title and how long the source runs."""
    _validate_youtube_url(url)
    clip_seconds = max(MIN_CLIP_SECONDS, min(clip_seconds, MAX_CLIP_SECONDS))

    with tempfile.TemporaryDirectory(prefix="speech-clip-") as tmp:
        wav_path, info = _download_clip(url, clip_seconds, tmp)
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
    }
