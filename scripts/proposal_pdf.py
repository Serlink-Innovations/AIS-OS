"""Render a Serlink client proposal PDF from a content file.

Usage:
  python scripts/proposal_pdf.py <content.json> [--out <file.pdf>]
  python scripts/proposal_pdf.py --client rrinc                                  # list content files
  python scripts/proposal_pdf.py --client rrinc --doc rrinc-erpnext-proposal     # render to documents/

Client files live OUTSIDE this repo because the AIOS remote is public:
  ~/.serlink/proposals/content/<client>/*.json    content files (the input)
  ~/.serlink/proposals/documents/<client>/*.pdf   generated documents (the output)
A content file under content/ renders to the matching documents/ folder unless --out is given.
Never put passwords in the content file: demo passwords are sent separately by email.

Content format (all keys optional except title and client):
{
  "title": "ERPNext Proposal", "client": "RRINC Ltd",
  "prepared_for": "...", "prepared_by": "...", "date": "...", "valid_until": "...", "reference": "...",
  "sections": [
    {"heading": "...", "text": "paragraph", "bullets": ["..."], "numbered": ["..."],
     "table": {"columns": ["A", "B"], "rows": [["..", ".."]], "widths": [0.3, 0.7]},
     "kv": [["Label", "Value"]], "note": "small grey note", "page_break_before": false}
  ],
  "signature": {"client": "RRINC Ltd", "serlink_name": "Kaleb Carrington",
                "acceptance": "what signing this document means"}
}
Text supports ReportLab inline markup: <b>, <i>, <a href="...">.

Branding comes from brand/brand.json and brand/logo/ (white pages, logo in the header).
Every page carries a faint logo watermark. A DRAFT watermark is added when "draft": true, or
when "draft" is absent and the reference contains DRAFT. Set "draft": false to force it off.
"""
import argparse
import json
import pathlib
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, ListFlowable, ListItem, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND = json.loads((ROOT / "brand" / "brand.json").read_text(encoding="utf-8"))
LOGO_PATH = ROOT / BRAND["logo"]["on_white"]
if not LOGO_PATH.exists():
    sys.exit(f"Brand logo missing: {LOGO_PATH}. PDFs must carry the logo, so nothing was built.")
LOGO = ImageReader(str(LOGO_PATH))
LOGO_RATIO = LOGO.getSize()[0] / LOGO.getSize()[1]
_C = {k: colors.HexColor(v) for k, v in BRAND["colors"].items()}
NAVY = _C["navy"]
PRIMARY = _C["blue"]
INK = _C["ink"]
MUTED = _C["muted"]
LINE = _C["line"]
CONTACT = BRAND["contact"]

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=NAVY, spaceAfter=4),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=12, leading=16, textColor=PRIMARY, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13.5, leading=17, textColor=NAVY, spaceBefore=12, spaceAfter=6),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, alignment=TA_LEFT, spaceAfter=5),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=INK),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=PRIMARY),
    "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=8.8, leading=12.5, textColor=MUTED, spaceBefore=3, spaceAfter=5),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK),
}


def P(text, style="body"):
    return Paragraph(str(text), S[style])


def _grid(data, widths, header=True):
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (0, -1), 0)]  # first column lines up with the body text
    if header:
        cmds.append(("LINEBELOW", (0, 0), (-1, 0), 1.2, PRIMARY))
    t.setStyle(TableStyle(cmds))
    return t


def table(spec):
    cols = spec["columns"]
    widths = spec.get("widths") or [1 / len(cols)] * len(cols)
    data = [[P(c, "th") for c in cols]]
    for row in spec["rows"]:
        data.append([P(v, "cellb" if i == 0 and spec.get("bold_first") else "cell") for i, v in enumerate(row)])
    return _grid(data, widths)


def kv(rows, widths=(0.3, 0.7)):
    data = [[P(k, "cellb"), P(v, "cell")] for k, v in rows]
    return _grid(data, widths, header=False)


def bullets(items, numbered=False):
    flow = [ListItem(P(i), leftIndent=12) for i in items]
    kw = {"bulletType": "1", "bulletFormat": "%s."} if numbered else {"bulletType": "bullet", "start": "•"}
    return ListFlowable(flow, leftIndent=14, bulletFontSize=9, bulletColor=PRIMARY, **kw)


def signature_block(sig):
    line = "_" * 34
    left = [P(f"<b>For {sig['client']}</b>", "cell"), Spacer(1, 22), P(line, "cell"), P("Name and signature", "note"),
            Spacer(1, 10), P(line, "cell"), P("Date", "note")]
    right = [P("<b>For Serlink Innovations Ltd</b>", "cell"), Spacer(1, 22), P(line, "cell"),
             P(f"{sig.get('serlink_name', '')}, signature", "note"), Spacer(1, 10), P(line, "cell"), P("Date", "note")]
    t = Table([[left, right]], colWidths=[CONTENT_W / 2] * 2, hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return t


def build(content, out):
    title = content["title"]
    client = content["client"]
    draft = content["draft"] if "draft" in content else "DRAFT" in str(content.get("reference", ""))

    def logo(c, x, y, h):
        c.drawImage(LOGO, x, y, width=h * LOGO_RATIO, height=h, mask="auto")

    def watermark(c):
        # Drawn before the page content, so it sits underneath the text.
        c.saveState()
        c.translate(PAGE_W / 2, PAGE_H / 2)
        c.rotate(35)
        c.setFillAlpha(0.04)
        h = 34 * mm
        logo(c, -h * LOGO_RATIO / 2, -h / 2, h)
        if draft:
            c.setFillColor(PRIMARY)
            c.setFillAlpha(0.09)
            c.setFont("Helvetica-Bold", 64)
            c.drawCentredString(0, -h / 2 - 28 * mm, "DRAFT")
        c.restoreState()

    def first_page(c, doc):
        watermark(c)
        c.saveState()
        logo(c, MARGIN, PAGE_H - 28 * mm, 16 * mm)
        c.setFillColor(INK)
        c.setFont("Helvetica", 9)
        for i, text in enumerate((CONTACT["website"], CONTACT["sales_email"], "WhatsApp " + CONTACT["whatsapp"])):
            c.drawRightString(PAGE_W - MARGIN, PAGE_H - (15.5 + 5 * i) * mm, text)
        c.setStrokeColor(PRIMARY)
        c.setLineWidth(1.2)
        c.line(MARGIN, PAGE_H - 33 * mm, PAGE_W - MARGIN, PAGE_H - 33 * mm)
        c.restoreState()
        footer(c, doc)

    def later_page(c, doc):
        watermark(c)
        c.saveState()
        logo(c, MARGIN, PAGE_H - 15 * mm, 8 * mm)
        c.setFont("Helvetica", 8.5)
        c.setFillColor(MUTED)
        c.drawRightString(PAGE_W - MARGIN, PAGE_H - 12.5 * mm, title)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(MARGIN, PAGE_H - 18 * mm, PAGE_W - MARGIN, PAGE_H - 18 * mm)
        c.restoreState()
        footer(c, doc)

    def footer(c, doc):
        c.saveState()
        c.setFont("Helvetica", 8)
        c.setFillColor(MUTED)
        c.drawString(MARGIN, 10 * mm, ("DRAFT. " if draft else "") + "Confidential. Prepared for " + client + ".")
        c.drawRightString(PAGE_W - MARGIN, 10 * mm, f"Page {doc.page}")
        c.restoreState()

    doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=20 * mm, bottomMargin=18 * mm,
                          title=f"{title}: {client}", author="Serlink Innovations Ltd", subject=title, creator="Serlink AIOS")
    frame_h = PAGE_H - doc.bottomMargin
    doc.addPageTemplates([
        # First page sits under the letterhead line (33 mm); later pages under the running header (18 mm).
        PageTemplate("first", [Frame(MARGIN, doc.bottomMargin, CONTENT_W, frame_h - 37 * mm, leftPadding=0, rightPadding=0, id="f1")], onPage=first_page),
        PageTemplate("later", [Frame(MARGIN, doc.bottomMargin, CONTENT_W, frame_h - 21 * mm, leftPadding=0, rightPadding=0, id="f2")], onPage=later_page),
    ])
    story = [NextPageTemplate("later"), P(title, "title"), P(f"Prepared for {client}", "subtitle")]
    meta = [(k, content[key]) for k, key in (("Prepared for", "prepared_for"), ("Prepared by", "prepared_by"), ("Date", "date"),
                                             ("Valid until", "valid_until"), ("Reference", "reference")) if content.get(key)]
    if meta:
        story += [kv(meta, (0.22, 0.78)), Spacer(1, 6)]

    for sec in content.get("sections", []):
        if sec.get("page_break_before"):
            story.append(PageBreak())
        block = [P(sec["heading"], "h2")] if sec.get("heading") else []
        if sec.get("text"):
            block.append(P(sec["text"]))
        if sec.get("kv"):
            block.append(kv(sec["kv"], tuple(sec.get("kv_widths", (0.3, 0.7)))))
        if sec.get("table"):
            block.append(table(sec["table"]))
        if sec.get("bullets"):
            block.append(bullets(sec["bullets"]))
        if sec.get("numbered"):
            block.append(bullets(sec["numbered"], numbered=True))
        if sec.get("text_after"):
            block += [Spacer(1, 4), P(sec["text_after"])]
        if sec.get("note"):
            block.append(P(sec["note"], "note"))
        # Keep each section on one page; KeepTogether still splits a section taller than a page.
        story.append(KeepTogether(block))
    if content.get("signature"):
        wording = content["signature"].get("acceptance") or "Signing below accepts the terms of this document."
        accept = [Spacer(1, 8), P("Acceptance", "h2"), P(wording),
                  Spacer(1, 6), signature_block(content["signature"])]
        # Keep the final section (usually Next steps) with the signatures, so the last page is never signatures alone.
        last = story.pop()
        story.append(KeepTogether(list(last._content) + accept))
    doc.build(story)


PROPOSALS = pathlib.Path.home() / ".serlink" / "proposals"
CONTENT = PROPOSALS / "content"
DOCUMENTS = PROPOSALS / "documents"
SLUG = r"[a-z0-9][a-z0-9\-]*"


def from_client(client, doc):
    """Resolve --client/--doc to content/<client>/<doc>.json. Without --doc, list what's there."""
    import re
    if not re.fullmatch(SLUG, client) or (doc and not re.fullmatch(SLUG, doc)):
        sys.exit("--client and --doc take lowercase names like rrinc or rrinc-erpnext-proposal")
    folder = CONTENT / client
    if not folder.is_dir():
        known = sorted(p.name for p in CONTENT.iterdir() if p.is_dir()) if CONTENT.is_dir() else []
        sys.exit(f"No proposals folder for '{client}'. Known clients: {', '.join(known) or 'none'}")
    if not doc:
        docs = sorted(p.stem for p in folder.glob("*.json"))
        print(f"{client}: " + (", ".join(docs) if docs else "no content files"))
        sys.exit(0)
    src = folder / f"{doc}.json"
    if not src.exists():
        sys.exit(f"No {doc}.json for {client}. Run with --client {client} to list them.")
    return src


def default_out(src):
    """content/<client>/x.json -> documents/<client>/x.pdf; anything else renders next to the .json."""
    try:
        rel = src.resolve().relative_to(CONTENT.resolve())
    except ValueError:
        return src.with_suffix(".pdf")
    return (DOCUMENTS / rel).with_suffix(".pdf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("content", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--client", help="client folder under ~/.serlink/proposals/content (voice mode uses this)")
    ap.add_argument("--doc", help="content file name without .json; omit to list the client's files")
    a = ap.parse_args()
    if bool(a.content) == bool(a.client):
        ap.error("give a content file path, or --client <name> [--doc <name>]")
    src = from_client(a.client, a.doc) if a.client else pathlib.Path(a.content)
    content = json.loads(src.read_text(encoding="utf-8"))
    # Any row labelled "password" must only say it is sent separately, never carry the value.
    for sec in content.get("sections", []):
        rows = list(sec.get("kv", [])) + list((sec.get("table") or {}).get("rows", []))
        for row in rows:
            if len(row) >= 2 and "password" in str(row[0]).lower() and "separately" not in str(row[1]).lower():
                sys.exit("Refusing: a password row has a value. Write 'Sent separately by email' and email the password.")
    out = pathlib.Path(a.out) if a.out else default_out(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    build(content, out)
    print(out)


if __name__ == "__main__":
    main()
