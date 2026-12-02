"""Download the open models SIAIOS uses. Safe to re-run.

    python scripts/setup_models.py

- Piper voices (rhasspy/piper-voices on Hugging Face) into voices/
- openWakeWord feature models + the configured wake word
- Whisper weights download on first server start (cached by faster-whisper)
"""
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import settings  # noqa: E402

HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def piper_voice(name: str) -> None:
    lang_region, speaker, quality = name.split("-")
    lang = lang_region.split("_")[0]
    settings.voices_dir.mkdir(parents=True, exist_ok=True)
    for ext in (".onnx", ".onnx.json"):
        dest = settings.voices_dir / f"{name}{ext}"
        if dest.exists():
            print(f"  have {dest.name}")
            continue
        url = f"{HF}/{lang}/{lang_region}/{speaker}/{quality}/{name}{ext}"
        print(f"  get  {url}")
        urllib.request.urlretrieve(url, dest)


print("Piper voices")
for voice in {settings.voice_arc, settings.voice_ember}:
    piper_voice(voice)

print("openWakeWord models")
from openwakeword.utils import download_models  # noqa: E402

if Path(settings.wake_model).suffix == ".onnx":
    download_models(model_names=["__none__"])  # feature extractors only
    print(f"  using custom model {settings.wake_model}")
else:
    download_models(model_names=[settings.wake_model])
print("Done.")
