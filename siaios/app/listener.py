"""Per-connection microphone pipeline.

The browser streams 16 kHz mono int16 PCM. This class turns that stream into
finished utterances, either from push-to-talk or from the wake word followed by
an energy-based end-of-speech detector.
"""
from __future__ import annotations

import logging
import time
from pathlib import Path

import numpy as np

from .config import settings

log = logging.getLogger("siaios.listener")

FRAME = 1280  # 80 ms at 16 kHz, the frame size openWakeWord expects
RATE = 16000


class WakeWord:
    """Thin wrapper over openWakeWord. One model instance per connection."""

    def __init__(self) -> None:
        from openwakeword.model import Model

        name = settings.wake_model
        if Path(name).suffix == ".onnx":
            models = [str(Path(name).expanduser())]
        else:
            models = [name]
        self.model = Model(wakeword_models=models, inference_framework="onnx")

    def hit(self, frame: np.ndarray) -> bool:
        scores = self.model.predict(frame)
        if max(scores.values(), default=0.0) >= settings.wake_threshold:
            self.model.reset()
            return True
        return False


class Listener:
    """States: idle (ignores audio), armed (waiting for wake word), recording."""

    def __init__(self, wake: WakeWord | None) -> None:
        self.wake = wake
        self.armed = False
        self.recording = False
        self.source = ""  # "ptt" or "wake"
        self._pending = b""
        self._utterance = bytearray()
        self._noise = 300.0
        self._heard_speech = False
        self._last_voice = 0.0
        self._started = 0.0
        self._peak = 0.0  # recent speech level, so the "stopped talking" bar scales with the voice

    # -- control -----------------------------------------------------------
    def set_armed(self, on: bool) -> None:
        self.armed = on and self.wake is not None

    def start_ptt(self) -> None:
        self._begin("ptt")

    def stop_ptt(self) -> bytes | None:
        if self.recording and self.source == "ptt":
            return self._finish()
        return None

    # -- audio ---------------------------------------------------------------
    def feed(self, chunk: bytes) -> tuple[str, bytes | None]:
        """Returns (event, audio). event is '', 'wake', 'utterance' or 'timeout'."""
        self._pending += chunk
        event, audio = "", None
        while len(self._pending) >= FRAME * 2:
            raw, self._pending = self._pending[: FRAME * 2], self._pending[FRAME * 2:]
            frame = np.frombuffer(raw, dtype=np.int16)
            e, a = self._frame(raw, frame)
            if e:
                event, audio = e, a
        return event, audio

    def _frame(self, raw: bytes, frame: np.ndarray) -> tuple[str, bytes | None]:
        rms = float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))
        now = time.monotonic()

        if self.recording:
            self._utterance += raw
            if self.source == "ptt":
                return "", None
            # Start of speech needs a clear step above the room; once talking, a drop to a fraction of
            # the speaker's own level counts as a pause. A fixed bar cut off quiet voices and never
            # ended in noisy rooms.
            floor = max(self._noise * 2.5, 400.0)
            bar = max(self._noise * 2.0, 300.0, 0.18 * self._peak) if self._heard_speech else floor
            if rms > bar:
                self._heard_speech = True
                self._last_voice = now
                self._peak = max(self._peak * 0.97, rms)
            if self._heard_speech and now - self._last_voice > 0.9:
                return "utterance", self._finish()
            if not self._heard_speech and now - self._started > 6.0:
                self._finish()
                return "timeout", None
            if now - self._started > 25.0:
                return "utterance", self._finish()
            return "", None

        # Track the room's noise floor while not recording.
        self._noise = 0.95 * self._noise + 0.05 * min(rms, 3000.0)
        if self.armed and self.wake and self.wake.hit(frame):
            self._begin("wake")
            return "wake", None
        return "", None

    def _begin(self, source: str) -> None:
        self.recording = True
        self.source = source
        self._utterance = bytearray()
        self._heard_speech = False
        self._peak = 0.0
        self._started = self._last_voice = time.monotonic()

    def _finish(self) -> bytes:
        self.recording = False
        audio, self._utterance = bytes(self._utterance), bytearray()
        return audio
