"""Files Kaleb uploads in the HUD for SIAIOS to review.

Saved outside the public repo (~/.serlink/uploads/<date>/), read-only to the brain.
Nothing here deletes: uploads stay until Kaleb removes them. Only types the brain can read
are accepted, and the file's bytes must match its extension.
"""
from __future__ import annotations

import re
import secrets
import zipfile
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

from .config import settings

MAX_FILES = 5
MAX_BYTES = 15 * 1024 * 1024  # per file
TEXT_TYPES = {".txt", ".md", ".csv", ".json"}
SIGNATURES = {
    ".pdf": b"%PDF",
    ".png": b"\x89PNG",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".docx": b"PK\x03\x04",
}
ALLOWED = sorted(TEXT_TYPES | set(SIGNATURES))
ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}/[0-9a-f]{8}-[\w.\- ]{1,120}$")


class UploadError(ValueError):
    pass


def root() -> Path:
    return settings.upload_dir


def safe_name(name: str) -> str:
    base = re.split(r"[\\/]", name or "")[-1]
    cleaned = re.sub(r"[^\w.\- ]+", "_", base).lstrip(". ")[-100:]
    return cleaned or "file"


def check(name: str, head: bytes) -> str:
    """Return the lower-case extension if the file is acceptable, else raise UploadError."""
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED:
        raise UploadError(f"{name}: type not supported. Use {', '.join(ALLOWED)}. Save Excel files as CSV.")
    if ext in TEXT_TYPES:
        if b"\x00" in head:
            raise UploadError(f"{name}: doesn't look like a text file.")
    elif not head.startswith(SIGNATURES[ext]):
        raise UploadError(f"{name}: contents don't match the file type.")
    return ext


def _docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        info = z.getinfo("word/document.xml")
        if info.file_size > 50 * 1024 * 1024:
            raise UploadError("Word file is too large to read.")
        xml = z.read(info)
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    lines = []
    for p in ElementTree.fromstring(xml).iter(f"{ns}p"):
        lines.append("".join(t.text or "" for t in p.iter(f"{ns}t")))
    return "\n".join(lines)


def new_path(name: str) -> tuple[str, Path]:
    """A fresh id and path for an upload. The id is what the browser sends back."""
    stored = f"{secrets.token_hex(4)}-{safe_name(name)}"
    day = date.today().isoformat()
    folder = root() / day
    folder.mkdir(parents=True, exist_ok=True)
    return f"{day}/{stored}", folder / stored


def finish(path: Path) -> Path:
    """Word files are converted to a text copy next to them; that copy is what gets read."""
    if path.suffix.lower() != ".docx":
        return path
    try:
        text = _docx_text(path)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise UploadError(f"{path.name.split('-', 1)[-1]}: not a readable Word file.") from exc
    out = path.with_name(path.name + ".txt")
    out.write_text(text, encoding="utf-8")
    return out


def resolve(upload_id: str) -> Path | None:
    """Map an id from the browser back to a real file, or None. Never trusts the id's shape."""
    if not isinstance(upload_id, str) or not ID_RE.fullmatch(upload_id):
        return None
    path = (root() / upload_id).resolve()
    if not path.is_relative_to(root().resolve()) or not path.is_file():
        return None
    return finish(path) if path.suffix.lower() == ".docx" else path
