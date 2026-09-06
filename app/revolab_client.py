"""Thin wrapper around the Revolab STT and TTS endpoints.

Docs: https://docs.revolab.ai/
"""

import os
import time
from collections.abc import Iterator

import requests

BASE_URL = "https://api.revolab.ai"


def _post_with_retry(url: str, **kwargs) -> requests.Response:
    """POST with a short retry for transient upstream failures (we saw
    occasional immediate-402/5xx blips during the hackathon window that
    succeed on an immediate second attempt). Non-retryable statuses (4xx
    other than 429) raise straight through."""
    last: Exception | None = None
    for attempt in range(3):
        resp = requests.post(url, **kwargs)
        if resp.status_code < 400:
            return resp
        if resp.status_code not in (402, 408, 429, 500, 502, 503, 504):
            resp.raise_for_status()
        last = requests.HTTPError(f"{resp.status_code} for {url}", response=resp)
        time.sleep(1.0 + attempt)
    raise last  # type: ignore[misc]


def _headers() -> dict:
    api_key = os.environ["REVOLAB_API_KEY"]
    return {"Authorization": f"Bearer {api_key}"}


def list_voices() -> list[dict]:
    resp = requests.get(f"{BASE_URL}/v1/voices", headers=_headers(), timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data.get("voices", data if isinstance(data, list) else [])


def synthesize(text: str, voice_id: str, language: str = "en", output_format: str = "mp3") -> bytes:
    resp = requests.post(
        f"{BASE_URL}/v1/tts",
        headers=_headers(),
        json={
            "model": "nada-1.0-pro",
            "text": text,
            "voice_id": voice_id,
            "language": language,
            "output_format": output_format,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.content


def synthesize_stream(
    text: str, voice_id: str, language: str = "en", output_format: str = "mp3"
) -> Iterator[bytes]:
    """Same as synthesize(), but yields audio chunks as Revolab produces them
    (stream=True) instead of buffering the whole clip first. Cuts time to
    first audible sound from ~1.2s to ~0.5s (measured against the real API)."""
    resp = _post_with_retry(
        f"{BASE_URL}/v1/tts",
        headers=_headers(),
        json={
            "model": "nada-1.0-pro",
            "text": text,
            "voice_id": voice_id,
            "language": language,
            "output_format": output_format,
            "stream": True,
        },
        timeout=30,
        stream=True,
    )
    yield from resp.iter_content(chunk_size=4096)


def transcribe(
    audio_bytes: bytes,
    filename: str,
    content_type: str,
    language: str | None = None,
    diarize: bool = True,
) -> dict:
    """diarize=True asks for segment-level start/end timestamps (segments[]),
    which we use for pause/hesitation detection — not for actual speaker
    diarization (these are single-speaker recordings)."""
    data = {"model": "aisyah-1.0-pro", "diarize": str(diarize).lower()}
    if language:
        data["language"] = language
    resp = requests.post(
        f"{BASE_URL}/v1/stt",
        headers=_headers(),
        files={"file": (filename, audio_bytes, content_type)},
        data=data,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()
