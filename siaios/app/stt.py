"""Speech to text with faster-whisper (CTranslate2 Whisper, runs well on CPU)."""
from __future__ import annotations

import logging

import numpy as np

from .config import settings

log = logging.getLogger("siaios.stt")

# Biases Whisper toward the words SIAIOS actually hears day to day.
VOCAB_HINT = "Kaleb, SIAIOS, Serlink, ERPNext, Frappe, Notion, Trinidad and Tobago, RRINC, quotation, lead."


class SpeechToText:
    def __init__(self) -> None:
        from faster_whisper import WhisperModel

        log.info("Loading Whisper %s on %s (%s)", settings.whisper_model,
                 settings.whisper_device, settings.whisper_compute)
        self.model = WhisperModel(
            settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute,
        )

    def transcribe(self, pcm16: bytes) -> str:
        """pcm16: mono little-endian int16 at 16 kHz."""
        if len(pcm16) < 16000:  # under 0.5 s of audio is noise
            return ""
        audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if 0.005 < peak < 0.3:  # quiet mic or soft voice: bring it up so Whisper's VAD doesn't drop it
            audio = audio * min(0.6 / peak, 8.0)
        segments, _info = self.model.transcribe(
            audio,
            language="en",
            beam_size=1,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 600, "speech_pad_ms": 400},
            initial_prompt=VOCAB_HINT,
            condition_on_previous_text=False,
        )
        return " ".join(s.text.strip() for s in segments).strip()
