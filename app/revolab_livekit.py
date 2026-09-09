"""LiveKit Agents plugin adapters wrapping Revolab's STT and TTS REST endpoints.

Revolab's STT/TTS are request/response (a file upload; a text-in-audio-out
call, optionally streamed) rather than a native bidirectional streaming API.
These adapters bridge that into LiveKit Agents' plugin interfaces:

- RevolabSTT implements the *offline* recognize() path (STTCapabilities.streaming=False).
  LiveKit's own VAD (Silero) segments the conversation into utterances and
  calls recognize() once per utterance — we don't reimplement VAD ourselves.
- RevolabTTS implements ChunkedStream, pushing PCM chunks into the
  AudioEmitter as Revolab's stream=True response delivers them, so playback
  starts before the whole clip is synthesized.
"""

from __future__ import annotations

import asyncio
import logging
import threading

from livekit import rtc
from livekit.agents import stt, tts, utils
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS, NOT_GIVEN, APIConnectOptions, NotGivenOr
from livekit.agents.utils import is_given

from . import revolab_client

logger = logging.getLogger("speakup.revolab_tts")


class RevolabSTT(stt.STT):
    def __init__(self, language: str = "en"):
        super().__init__(
            capabilities=stt.STTCapabilities(streaming=False, interim_results=False, offline_recognize=True)
        )
        self._language = language
        self.last_metadata: dict | None = None

    @property
    def model(self) -> str:
        return "aisyah-1.0-pro"

    @property
    def provider(self) -> str:
        return "revolab"

    async def _recognize_impl(
        self,
        buffer: utils.AudioBuffer,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions,
    ) -> stt.SpeechEvent:
        frame = rtc.combine_audio_frames(buffer) if isinstance(buffer, list) else buffer
        wav_bytes = frame.to_wav_bytes()
        lang = language if is_given(language) else self._language

        result = await asyncio.to_thread(
            revolab_client.transcribe,
            audio_bytes=wav_bytes,
            filename="utterance.wav",
            content_type="audio/wav",
            language=lang,
        )
        text = result.get("text", "") or ""
        self.last_metadata = {
            "duration_s": result.get("duration_s") or 0.0,
            "confidence": result.get("confidence") or 0.0,
            "language": lang,
            "segments": result.get("segments") or [],
        }

        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            alternatives=[
                stt.SpeechData(
                    language=lang or "en",
                    text=text,
                    confidence=self.last_metadata["confidence"],
                    metadata=dict(self.last_metadata),
                )
            ],
        )


class RevolabTTS(tts.TTS):
    def __init__(self, voice_id: str, language: str = "en"):
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=24000,
            num_channels=1,
        )
        self.voice_id = voice_id
        self.language = language
        # bumped every time a line actually reaches synthesis — the club room
        # reads it to tell "this role spoke" from "this role's reply was
        # queued but dropped before it was ever heard"
        self.utterances = 0

    @property
    def model(self) -> str:
        return "nada-1.0-pro"

    @property
    def provider(self) -> str:
        return "revolab"

    def synthesize(
        self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> tts.ChunkedStream:
        return _RevolabChunkedStream(tts=self, input_text=text, conn_options=conn_options)


class _RevolabChunkedStream(tts.ChunkedStream):
    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        revolab_tts: RevolabTTS = self._tts  # type: ignore[assignment]
        # full text + wallclock for everything the room speaks — the demo
        # video pipeline re-synthesizes these lines server-side to build a
        # clean audio track (in-page capture can miss the session's track)
        logger.info("TTS_TEXT voice=%s lang=%s text=%r",
                    revolab_tts.voice_id, revolab_tts.language, self._input_text)
        revolab_tts.utterances += 1
        output_emitter.initialize(
            request_id=utils.shortuuid(),
            sample_rate=revolab_tts.sample_rate,
            num_channels=revolab_tts.num_channels,
            mime_type="audio/pcm",
        )

        loop = asyncio.get_event_loop()
        queue: asyncio.Queue[bytes | None] = asyncio.Queue()

        def _produce() -> None:
            try:
                for chunk in revolab_client.synthesize_stream(
                    text=self._input_text,
                    voice_id=revolab_tts.voice_id,
                    language=revolab_tts.language,
                    output_format="pcm",
                ):
                    loop.call_soon_threadsafe(queue.put_nowait, chunk)
            except Exception as e:
                # Surface Revolab failures (e.g. quota/auth) on the async side
                # instead of dying silently — otherwise the agent just says
                # nothing and the only clue is a missing sentence.
                logger.exception(f"Revolab TTS stream failed for voice {revolab_tts.voice_id}")
                loop.call_soon_threadsafe(queue.put_nowait, e)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        threading.Thread(target=_produce, daemon=True).start()

        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            if isinstance(chunk, Exception):
                raise chunk
            output_emitter.push(chunk)

        output_emitter.end_input()
