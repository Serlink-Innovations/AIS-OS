"""Text to speech with Piper (fast, local, CPU friendly neural TTS).

Two voice profiles:
  arc   - composed British male (Jarvis-style register)
  ember - warm female (Friday-style register)
Both use stock Piper voices. No cloned actor voices.
"""
from __future__ import annotations

import io
import logging
import re
import threading
import wave

import numpy as np

from .config import settings

log = logging.getLogger("siaios.tts")


class TextToSpeech:
    def __init__(self) -> None:
        self._voices: dict[str, object] = {}
        self._lock = threading.Lock()
        for profile in ("arc", "ember"):
            try:
                self._load(profile)
            except FileNotFoundError as exc:
                log.warning("%s voice missing: %s (run scripts/setup_models.py)", profile, exc)

    def _load(self, profile: str):
        if profile in self._voices:
            return self._voices[profile]
        from piper import PiperVoice

        name = settings.voice_for(profile)
        model = settings.voices_dir / f"{name}.onnx"
        if not model.exists():
            raise FileNotFoundError(model)
        log.info("Loading Piper voice %s for %s", name, profile)
        voice = PiperVoice.load(str(model))
        self._voices[profile] = voice
        return voice

    def available(self) -> list[str]:
        return list(self._voices)

    def synthesize(self, text: str, profile: str = "arc") -> bytes | None:
        """Returns a WAV file as bytes, or None when no voice is available."""
        voice = self._voices.get(profile) or next(iter(self._voices.values()), None)
        if voice is None or not text.strip():
            return None
        with self._lock:  # onnxruntime sessions are not re-entrant per voice
            audio, rate = _run_piper(voice, text)
        audio = _ai_fx(audio, rate, settings.voice_fx)
        return _to_wav(audio, rate)


def _run_piper(voice, text: str) -> tuple[np.ndarray, int]:
    from piper import SynthesisConfig

    cfg = SynthesisConfig(length_scale=1.0 / max(settings.voice_speed, 0.1))
    chunks = [c.audio_float_array for c in voice.synthesize(text, syn_config=cfg)]
    audio = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
    return audio.astype(np.float32), voice.config.sample_rate


def _ai_fx(x: np.ndarray, rate: int, amount: float) -> np.ndarray:
    """Subtle 'synthetic assistant' sheen: short doubled delays plus a faint shimmer."""
    if amount <= 0 or x.size == 0:
        return x
    out = x.copy()
    for ms, gain in ((7, 0.45), (13, 0.25)):
        d = int(rate * ms / 1000)
        out[d:] += amount * gain * x[:-d]
    t = np.arange(x.size) / rate
    out += amount * 0.08 * x * np.sin(2 * np.pi * 30 * t)  # light ring-mod shimmer
    peak = float(np.max(np.abs(out))) or 1.0
    return out * (0.95 / peak if peak > 0.95 else 1.0)


def _to_wav(audio: np.ndarray, rate: int) -> bytes:
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


# ---------------------------------------------------------------- text shaping

_CODE_BLOCK = re.compile(r"```.*?```", re.S)
_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_URL = re.compile(r"https?://\S+")
_MD = re.compile(r"[*_`#>|]+")
_BULLET = re.compile(r"^\s*(?:[-+•]|\d+[.)])\s+", re.M)


def speakable(text: str) -> str:
    """Strip markdown so the voice reads naturally."""
    text = _CODE_BLOCK.sub(" I've put the code on screen. ", text)
    text = _LINK.sub(r"\1", text)
    text = _URL.sub("the link on screen", text)
    text = _BULLET.sub("", text)
    text = _MD.sub("", text)
    text = re.sub(r"\bSIAIOS\b", settings.spoken_name, text)
    text = text.replace("—", ", ").replace("–", " to ")
    return re.sub(r"\s+", " ", text).strip()


class SentenceStream:
    """Collects streamed text and releases whole sentences for low-latency speech."""

    _END = re.compile(r"(.+?[.!?:](?=\s)|.+?\n)", re.S)

    def __init__(self) -> None:
        self.buf = ""

    def feed(self, delta: str) -> list[str]:
        self.buf += delta
        out: list[str] = []
        while True:
            fence = self.buf.find("```")
            m = self._END.match(self.buf)
            if fence != -1 and (not m or m.end() > fence):
                # A code block starts before the next sentence ends: keep it whole.
                close = self.buf.find("```", fence + 3)
                if close == -1:
                    if self.buf[:fence].strip():
                        out.append(self.buf[:fence])
                        self.buf = self.buf[fence:]
                    return out
                out.append(self.buf[: close + 3])
                self.buf = self.buf[close + 3:]
                continue
            if not m:
                return out
            sentence = m.group(1)
            self.buf = self.buf[m.end():]
            if sentence.strip():
                out.append(sentence)

    def flush(self) -> list[str]:
        rest, self.buf = self.buf, ""
        return [rest] if rest.strip() else []
