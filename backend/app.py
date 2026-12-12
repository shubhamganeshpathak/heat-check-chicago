"""HTTP layer. OWNER: Person A.

POST /api/check  -> newline-delimited JSON: Step lines, then {"type":"report","report":{...}}
                    or {"type":"error","message":"..."}
GET  /api/impact -> live citywide heat totals for the before/after panel (works without keys)
POST /api/files/{notice|complaint|packet}.pdf -> the filled forms
POST /api/files/email.eml -> an email draft with its form attached
GET  /api/saved  -> the saved real run used as the demo fallback (404 until one is saved)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import city_data, documents, orchestrator
from .models import CheckRequest, FileRequest, Impact, Report, Step

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
MOCK = ROOT / "fixtures" / "report_heat.json"
SAVED = ROOT / "fixtures" / "saved_run.json"
log = logging.getLogger("heatcheck")

# A public link spends real credits. MAX_LIVE_CHECKS caps Claude and Tavily runs until the next restart. 0 = no cap.
used = 0
slots = asyncio.Semaphore(6)
impact_cache: tuple[float, Impact] | None = None

app = FastAPI(title="Heat Check Chicago")


async def _mock():
    for agent, message in [
        ("orchestrator", "Issue: heat"),
        ("evidence", "Read 3 sources"),
        ("building", "4 violations on record at this address"),
        ("rules", "62°F at 9:00pm vs required 68°F"),
        ("specialist", "Draft ready"),
        ("citations", "2 of 2 quotes matched to their source"),
    ]:
        yield Step(agent=agent, status="done", message=message)
        await asyncio.sleep(0.4)
    yield Report.model_validate_json(MOCK.read_text())


async def _limited(req: CheckRequest):
    async with slots:
        async for event in orchestrator.run(req):
            yield event


@app.post("/api/check")
async def check(req: CheckRequest) -> StreamingResponse:
    global used
    live = os.getenv("APP_MODE", "mock") == "live"
    cap = int(os.getenv("MAX_LIVE_CHECKS") or 0)
    full = live and cap > 0 and used >= cap
    used += live and not full

    async def lines():
        if full:
            yield json.dumps({"type": "error", "message": "This demo has used up its live checks for now."}) + "\n"
            return
        try:
            async for event in (_limited(req) if live else _mock()):
                if isinstance(event, Report):
                    yield json.dumps({"type": "report", "report": event.model_dump(mode="json")}) + "\n"
                else:
                    yield event.model_dump_json() + "\n"
        except Exception:
            log.exception("check failed")   # details stay in the server log
            yield json.dumps({"type": "error", "message": "The live check failed."}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.get("/api/impact")
async def impact() -> Impact:
    global impact_cache
    if impact_cache and time.monotonic() - impact_cache[0] < 300:
        return impact_cache[1]
    try:
        impact_cache = (time.monotonic(), await city_data.city_totals())
        return impact_cache[1]
    except Exception as exc:
        log.exception("impact lookup failed")
        raise HTTPException(502, "City data is unavailable right now") from exc


@app.get("/api/saved")
async def saved() -> Report:
    if not SAVED.exists():
        raise HTTPException(404, "No saved run yet")
    report = Report.model_validate_json(SAVED.read_text())
    report.mode = "saved"
    return report


def _download(data: bytes, media: str, name: str) -> Response:
    return Response(data, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


@app.post("/api/files/email.eml")
def email_file(req: FileRequest) -> Response:
    if not req.email:
        raise HTTPException(422, "No email to build")
    return _download(documents.email_file(req), "message/rfc822", f"email-to-{req.email.kind}.eml")


@app.post("/api/files/{kind}.pdf")
def pdf_file(kind: documents.Kind, req: FileRequest) -> Response:
    return _download(documents.pdf(kind, req), "application/pdf", documents.FILENAMES[kind])


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
