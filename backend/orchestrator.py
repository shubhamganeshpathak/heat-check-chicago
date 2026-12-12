"""Root orchestrator. OWNER: Person A.

route -> (evidence, help, building in parallel) -> rules -> specialist -> citations -> Report
Yields Step objects as it goes and one Report at the end.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime
from zoneinfo import ZoneInfo

from . import city_data, evidence, llm, rules
from .models import CheckRequest, Report, Step

CHICAGO = ZoneInfo("America/Chicago")


async def _optional(coro, default):
    """Help and building history are extras: if one fails, the report still ships."""
    try:
        return await coro, None
    except Exception as exc:
        return default, exc


async def run(req: CheckRequest) -> AsyncIterator[Step | Report]:
    now = datetime.now(CHICAGO)

    yield Step(agent="orchestrator", status="start", message="Reading your problem")
    plan = await llm.route(req, now)
    yield Step(agent="orchestrator", status="done", message=f"Issue: {plan.issue}", detail=[plan.reason])

    yield Step(agent="evidence", status="start", message="Searching for the current Chicago ordinance")
    sources, (help_list, help_err), (building, building_err) = await asyncio.gather(
        evidence.gather_sources(plan),
        _optional(evidence.find_help(plan, req.zip), []),
        _optional(city_data.building_record(req.address), None),
    )
    yield Step(agent="evidence", status="done", message=f"Read {len(sources)} sources",
               detail=[s.url for s in sources])
    yield Step(agent="help", status="error" if help_err else "done",
               message="Help lookup failed" if help_err else f"Found {len(help_list)} places to get help")
    if req.address:
        yield Step(agent="building", status="error" if building_err else "done",
                   message="Building record lookup failed" if building_err
                   else f"{building.total if building else 0} violations on record at this address")

    rule = rules.evaluate(plan, now)
    if rule:
        yield Step(agent="rules", status="done", message=f"{rule.actual} vs required {rule.required}")

    yield Step(agent="specialist", status="start", message="Writing your verdict and letter")
    draft = await llm.write_verdict(req, plan, rule, sources, building, now)
    yield Step(agent="specialist", status="done", message="Draft ready")

    citations = evidence.verify_citations(draft.citations, sources)
    ok = sum(c.verified for c in citations)
    yield Step(agent="citations", status="done", message=f"{ok} of {len(citations)} quotes matched to their source")

    yield Report(
        mode="live", issue=plan.issue,
        verdict=rule.verdict if rule else draft.verdict,   # Python outranks the model
        headline=draft.headline, summary=draft.summary, rule=rule, citations=citations,
        letter=draft.letter, script_311=draft.script_311, next_steps=draft.next_steps,
        missing=plan.missing, help=help_list, building=building, generated_at=now.isoformat(),
    )
