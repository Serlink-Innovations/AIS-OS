"""Move a client file out of brainstorms/ into the proposals folders.

Usage:
  python scripts/proposal_file.py brainstorms/<file> --client <client>

Destinations (outside this repo, because the AIOS remote is public):
  .json                               -> ~/.serlink/proposals/content/<client>/   (our content files)
  .pdf .docx .xlsx .csv .png .jpg     -> ~/.serlink/proposals/received/<client>/  (documents clients send)
Generated PDFs go to ~/.serlink/proposals/documents/<client>/ via proposal_pdf.py.

Never overwrites: if a different file with that name is already there, it stops.
If an identical copy is already there, the brainstorms copy is removed (nothing is lost).
"""
import argparse
import filecmp
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAINSTORMS = ROOT / "brainstorms"
PROPOSALS = pathlib.Path.home() / ".serlink" / "proposals"
RECEIVED_TYPES = {".pdf", ".docx", ".xlsx", ".csv", ".png", ".jpg", ".jpeg"}
SLUG = r"[a-z0-9][a-z0-9\-]*"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="brainstorms/<file>")
    ap.add_argument("--client", required=True, help="client folder name, like rrinc or syleng")
    a = ap.parse_args()

    if not re.fullmatch(SLUG, a.client):
        sys.exit("--client takes a lowercase name like rrinc or syleng")
    src = (ROOT / a.source).resolve()
    kind = "content" if src.suffix.lower() == ".json" else "received" if src.suffix.lower() in RECEIVED_TYPES else None
    if src.parent != BRAINSTORMS.resolve() or not kind:
        sys.exit("Only .json, .pdf, .docx, .xlsx, .csv or image files directly inside brainstorms/ can be moved.")
    if not src.is_file():
        sys.exit(f"Not found: {a.source}")

    dest_dir = PROPOSALS / kind / a.client
    dest = dest_dir / src.name
    if dest.exists():
        if filecmp.cmp(src, dest, shallow=False):
            src.unlink()
            print(f"Already in {kind}/{a.client}/ (identical). Removed the brainstorms copy.")
            return
        sys.exit(f"{kind}/{a.client}/{src.name} already exists and is different. Not overwriting; compare them first.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))
    print(f"Moved to {dest}")


if __name__ == "__main__":
    main()
