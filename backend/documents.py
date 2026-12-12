"""The filled forms: PDFs and email files. Built in memory, never stored."""

from __future__ import annotations

import re
from email.message import EmailMessage
from email.utils import parseaddr
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Literal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter as LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import FileRequest

Kind = Literal["notice", "complaint", "packet"]
FILENAMES = {"notice": "notice-to-landlord.pdf", "complaint": "city-complaint.pdf", "packet": "handled-forms.pdf"}
INK, LINE, SOFT = colors.HexColor("#14222b"), colors.HexColor("#9fb4bf"), colors.HexColor("#48606d")


@lru_cache
def _register() -> None:
    fonts = Path(__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("Body", str(fonts / "PublicSans-400.ttf")))
    pdfmetrics.registerFont(TTFont("Bold", str(fonts / "PublicSans-700.ttf")))
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


def _styles(text: str) -> dict[str, ParagraphStyle]:
    cjk = bool(re.search(r"[一-鿿]", text))
    body = "STSong-Light" if cjk else "Body"
    base = dict(textColor=INK, wordWrap="CJK" if cjk else None)
    return {
        "letter": ParagraphStyle("letter", fontName=body, fontSize=11, leading=16, spaceAfter=9, **base),
        "p": ParagraphStyle("p", fontName="Body", fontSize=10.5, leading=15, textColor=INK, spaceAfter=6),
        "h": ParagraphStyle("h", fontName="Bold", fontSize=19, leading=23, textColor=INK, spaceAfter=4),
        "h2": ParagraphStyle("h2", fontName="Bold", fontSize=12, leading=16, textColor=INK, spaceBefore=12, spaceAfter=5),
        "label": ParagraphStyle("label", fontName="Bold", fontSize=9.5, leading=13, textColor=SOFT),
        "small": ParagraphStyle("small", fontName="Body", fontSize=8.5, leading=12, textColor=SOFT, spaceAfter=3),
    }


def _para(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def _notice(req: FileRequest, s: dict) -> list:
    parts = [_para(p, s["letter"]) for p in re.split(r"\n\s*\n", req.letter.strip())]
    return parts + [Spacer(1, 22), Table([["Signature", "", "Date", ""]], colWidths=[0.8 * inch, 3 * inch, 0.5 * inch, 1.7 * inch], hAlign="LEFT",
                    style=TableStyle([("FONT", (0, 0), (-1, -1), "Body", 10), ("TEXTCOLOR", (0, 0), (-1, -1), SOFT),
                                      ("LINEBELOW", (1, 0), (1, 0), 0.8, INK), ("LINEBELOW", (3, 0), (3, 0), 0.8, INK)]))]


def _complaint(req: FileRequest, s: dict) -> list:
    rows = [[_para(f.label, s["label"]), _para(f.value, s["p"])] for f in req.filing.form_311]
    table = Table(rows, colWidths=[1.8 * inch, 4.9 * inch], style=TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    service = Table([["311 service request number", "", "Date filed", ""]], colWidths=[1.9 * inch, 2.4 * inch, 0.8 * inch, 1.6 * inch], style=TableStyle([
        ("FONT", (0, 0), (-1, -1), "Body", 9.5), ("TEXTCOLOR", (0, 0), (-1, -1), SOFT), ("LINEBELOW", (1, 0), (1, 0), 0.8, INK), ("LINEBELOW", (3, 0), (3, 0), 0.8, INK)]))
    return [_para("Complaint to the City of Chicago", s["h"]),
            _para("Prepared by the tenant for a 311 service request and the Department of Buildings. This is not a city-issued form.", s["small"]), Spacer(1, 8), table,
            _para("Statement", s["h2"]), _para(req.script_311, s["p"]), Spacer(1, 10), service]


def _records(req: FileRequest, s: dict) -> list:
    if req.issue == "heat":
        title, head, first = "Temperature log", ["Date", "Time", "Inside °F", "Room", "Notes"], ["", "", "", "", f"First reading: {req.reading}" if req.reading else ""]
        widths = [1.1, 0.9, 0.9, 1.1, 2.7]
    elif req.issue in ("repairs", "deposit"):
        title, head, first = ("Repair log" if req.issue == "repairs" else "Deposit log"), ["Date", "What happened", "Who you spoke to", "Proof"], ["", "", "", ""]
        widths = [1.0, 3.1, 1.6, 1.0]
    else:
        title, head, first = "Bed bug log", ["Date", "Where", "What you saw", "Photo?"], ["", "", "", ""]
        widths = [1.1, 1.6, 3.1, 0.9]
    rows = [head] + [[_para(c, s["small"]) for c in first]] + [[""] * len(head) for _ in range(9)]
    log = Table(rows, colWidths=[w * inch for w in widths], rowHeights=[20] + [25] * 10, style=TableStyle([
        ("FONT", (0, 0), (-1, 0), "Bold", 9.5), ("GRID", (0, 0), (-1, -1), 0.6, LINE), ("TEXTCOLOR", (0, 0), (-1, -1), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    proof = Table([["Delivered on", "", "At", ""], ["How (mail, by hand, email)", "", "To", ""]], colWidths=[1.8 * inch, 2.2 * inch, 0.5 * inch, 2.2 * inch], rowHeights=26,
                  style=TableStyle([("FONT", (0, 0), (-1, -1), "Body", 9.5), ("TEXTCOLOR", (0, 0), (-1, -1), SOFT), ("LINEBELOW", (1, 0), (1, -1), 0.8, INK), ("LINEBELOW", (3, 0), (3, -1), 0.8, INK), ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    out = [_para("Your records", s["h"]), _para("Keep this page. Don't send it.", s["small"]), _para("Proof you gave notice", s["h2"]), proof, _para(title, s["h2"]), log]
    quotes = [c for c in req.citations if c.verified and re.match(r"https?://", c.url)]
    if quotes:
        out.append(_para("Where the rules come from", s["h2"]))
        out += [_para(f"{c.title}: “{c.quote}” {c.url}", s["small"]) for c in quotes]
    return out


def pdf(kind: Kind, req: FileRequest) -> bytes:
    _register()
    s = _styles(req.letter)
    story = {"notice": lambda: _notice(req, s),
             "complaint": lambda: _complaint(req, s) + [PageBreak(), *_notice(req, s)],
             "packet": lambda: _notice(req, s) + ([PageBreak(), *_complaint(req, s)] if req.filing.form_311 else []) + [PageBreak(), *_records(req, s)]}[kind]()

    def footer(canvas, doc):
        canvas.setFont("Body", 8)
        canvas.setFillColor(SOFT)
        canvas.drawString(0.9 * inch, 0.55 * inch, f"Prepared with Handled. Information and a draft, not legal advice. Page {doc.page}")

    out = BytesIO()
    SimpleDocTemplate(out, pagesize=LETTER, leftMargin=0.9 * inch, rightMargin=0.9 * inch, topMargin=0.85 * inch, bottomMargin=0.9 * inch,
                      title="Handled forms", author="").build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()


def email_file(req: FileRequest) -> bytes:
    """An unsent draft with its PDF attached. Opens in Apple Mail or Outlook."""
    draft, msg = req.email, EmailMessage()
    address = parseaddr(draft.to)[1]
    if re.fullmatch(r"[^\s@<>,;:\"]+@[^\s@<>,;:\"]+\.[^\s@<>,;:\"]+", address):
        msg["To"] = address
    msg["Subject"] = " ".join(draft.subject.split())
    msg["X-Unsent"] = "1"
    msg.set_content(draft.body)
    msg.add_attachment(pdf(draft.attach, req), maintype="application", subtype="pdf", filename=FILENAMES[draft.attach])
    return bytes(msg)
