"""SIAIOS settings. Everything is read from siaios/.env (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent.parent  # siaios/
AIOS_ROOT = APP_DIR.parent  # the AIOS repo SIAIOS runs inside
load_dotenv(APP_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _aios_env(name: str) -> str:
    """Read one key from the AIOS root .env without loading the rest into SIAIOS."""
    from dotenv import dotenv_values
    return (dotenv_values(AIOS_ROOT / ".env").get(name) or "").strip()


def _flag(name: str, default: bool = False) -> bool:
    return _env(name, "1" if default else "0").lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    # Server
    host: str = field(default_factory=lambda: _env("SIAIOS_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(_env("SIAIOS_PORT", "8443")))
    token: str = field(default_factory=lambda: _env("SIAIOS_TOKEN"))
    state_dir: Path = field(default_factory=lambda: APP_DIR / "state")
    # Files uploaded in the HUD for review. Outside the public repo; the brain can only read them.
    upload_dir: Path = field(default_factory=lambda: Path.home() / ".serlink" / "uploads")
    cert_file: Path =field(default_factory=lambda: APP_DIR / "certs" / "siaios.crt")
    key_file: Path = field(default_factory=lambda: APP_DIR / "certs" / "siaios.key")

    # Brain (Claude Agent SDK running inside the AIOS repo)
    aios_root: Path = field(default_factory=lambda: Path(_env("SIAIOS_AIOS_ROOT", str(AIOS_ROOT))))
    model: str = field(default_factory=lambda: _env("SIAIOS_MODEL", "claude-opus-5-5"))
    effort: str = field(default_factory=lambda: _env("SIAIOS_EFFORT", "medium"))
    user_name: str =field(default_factory=lambda: _env("SIAIOS_USER_NAME", "Kaleb"))
    spoken_name: str = field(default_factory=lambda: _env("SIAIOS_SPOKEN_NAME", "Sia OS"))
    allow_scripts: bool = field(default_factory=lambda: _flag("SIAIOS_ALLOW_SCRIPTS", True))
    notion_key: str = field(default_factory=lambda: _env("NOTION_API_KEY") or _aios_env("NOTION_API_KEY"))
    allow_writes: bool =field(default_factory=lambda: _flag("SIAIOS_ALLOW_WRITES", False))

    # Speech to text (faster-whisper)
    whisper_model: str = field(default_factory=lambda: _env("SIAIOS_WHISPER_MODEL", "base.en"))
    whisper_device: str = field(default_factory=lambda: _env("SIAIOS_WHISPER_DEVICE", "cpu"))
    whisper_compute: str = field(default_factory=lambda: _env("SIAIOS_WHISPER_COMPUTE", "int8"))

    # Text to speech (Piper). Two voice profiles: arc (male) and ember (female).
    voices_dir: Path = field(default_factory=lambda: APP_DIR / "voices")
    voice_arc: str = field(default_factory=lambda: _env("SIAIOS_VOICE_ARC", "en_GB-alan-medium"))
    voice_ember: str = field(default_factory=lambda: _env("SIAIOS_VOICE_EMBER", "en_GB-cori-medium"))
    voice_fx: float = field(default_factory=lambda: float(_env("SIAIOS_VOICE_FX", "0.35")))
    voice_speed: float = field(default_factory=lambda: float(_env("SIAIOS_VOICE_SPEED", "1.0")))

    # Wake word (openWakeWord). Built-in name or a path to a custom .onnx model.
    wake_model: str = field(default_factory=lambda: _env("SIAIOS_WAKE_MODEL", "hey_jarvis"))
    wake_threshold: float = field(default_factory=lambda: float(_env("SIAIOS_WAKE_THRESHOLD", "0.5")))

    def voice_for(self, profile: str) -> str:
        return self.voice_ember if profile == "ember" else self.voice_arc


settings = Settings()
