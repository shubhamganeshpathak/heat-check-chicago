import email
import json
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app import app
from backend.models import Details, RuleResult
from backend.rules import letter, wrap

REPORT = json.loads((Path(__file__).resolve().parent.parent / "fixtures" / "report_heat.json").read_text())
BODY = {"letter": REPORT["letter"], "issue": "heat", "filing": REPORT["filing"], "script_311": REPORT["script_311"], "reading": "62°F at 9:00pm", "citations": REPORT["citations"]}
client = TestClient(app)


def text(data: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(BytesIO(data)).pages)


@pytest.mark.parametrize("kind,pages", [("notice", 1), ("complaint", 2), ("packet", 3)])
def test_pdfs_hold_the_tenants_details(kind, pages):
    res = client.post(f"/api/files/{kind}.pdf", json=BODY)
    assert res.status_code == 200 and len(PdfReader(BytesIO(res.content)).pages) == pages
    assert "Sam Rivera" in text(res.content) and "62°F" in text(res.content)


def test_markup_in_a_letter_stays_text():
    res = client.post("/api/files/notice.pdf", json={**BODY, "letter": "Dear <b>Pat</b> & Co,\n\n<img src='file:///etc/passwd'/>"})
    assert res.status_code == 200 and "<b>Pat</b> & Co" in text(res.content)


def test_polish_and_chinese_render():
    words = "Zażółć gęślą jaźń. Se quedó sin calefacción, ¿mañana?"
    assert words in text(client.post("/api/files/notice.pdf", json={**BODY, "letter": words}).content)
    assert client.post("/api/files/notice.pdf", json={**BODY, "letter": "书面通知：没有暖气"}).status_code == 200


def test_email_draft_has_the_pdf_and_no_injected_headers():
    draft = {**REPORT["filing"]["emails"][0], "to": "pat@example.com\nBcc: evil@example.com", "subject": "Notice\r\nBcc: evil@example.com"}
    res = client.post("/api/files/email.eml", json={**BODY, "email": draft})
    msg = email.message_from_bytes(res.content)
    assert msg["Bcc"] is None and msg["X-Unsent"] == "1"
    assert [p.get_filename() for p in msg.walk() if p.get_filename()] == ["notice-to-landlord.pdf"]


def test_missing_details_stay_blank():
    out = wrap("Body.", "", Details(), None, "en")
    assert "Dear Landlord," in out and "[Your name]" in out
