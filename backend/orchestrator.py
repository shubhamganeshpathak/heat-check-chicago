"""Root orchestrator.

route -> (ask what's missing) -> evidence, help and building in parallel -> rules -> specialist -> citation check
Yields Step objects as it goes, then one Questions or one Report.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime

from . import city_data, evidence, llm, rules
from .models import CheckRequest, Questions, Report, RoutePlan, Step
from .rules import CHICAGO

ISSUE_NAMES = {"heat": "Not enough heat", "bed_bugs": "Bed bugs", "hot_water": "No hot water", "repairs": "Repairs", "deposit": "Security deposit",
               "rent_increase": "Rent increase", "late_fee": "Late fees", "foreclosure": "Foreclosure", "other": "Something else"}


async def _optional(coro, default):
    """Help and building history are extras: if one fails, the report still ships."""
    try:
        return await coro, None
    except Exception as exc:
        return default, exc


async def _not_covered(plan: RoutePlan, now: datetime) -> Report:
    return Report(
        mode="live", issue=plan.issue, verdict="unclear",
        headline="We can't check that one yet." if plan.issue == "other" else f"{ISSUE_NAMES[plan.issue]} isn't covered yet.",
        summary="Heat Check handles heat and bed bugs today. We'd rather send you to someone who knows than guess at the law.",
        citations=[], letter="", script_311="", missing=[], help=evidence.HOTLINES,
        next_steps=["Call the tenant hotline below.", "Write down dates and keep every message with your landlord."], generated_at=now.isoformat())


async def run(req: CheckRequest) -> AsyncIterator[Step | Questions | Report]:
    now = datetime.now(CHICAGO)

    yield Step(agent="orchestrator", status="start", message="Reading your problem")
    plan = await llm.route(req, now)
    yield Step(agent="orchestrator", status="done", message=f"Issue: {ISSUE_NAMES[plan.issue]}", detail=[plan.reason])
    if plan.issue not in evidence.PLANS:
        yield await _not_covered(plan, now)
        return

    questions = rules.questions(plan, {a.key for a in req.answers})
    if questions:
        yield Questions(questions=questions)
        return

    yield Step(agent="evidence", status="start", message="Tavily is searching for the current Chicago rules", detail=evidence.queries_for(plan.issue))
    (sources, read_at), (help_list, help_err), (building, building_err) = await asyncio.gather(
        evidence.gather_sources(plan),
        _optional(evidence.find_help(plan, req.zip), evidence.HOTLINES),
        _optional(city_data.building_record(req.address), None),
    )
    yield Step(agent="evidence", status="done", message=f"Tavily isn't answering. Using {len(sources)} pages it read earlier" if read_at else f"Tavily read {len(sources)} pages", detail=[s.url for s in sources])
    if not help_err:
        yield Step(agent="help", status="done", message=f"Found {len(help_list)} places to get help")
    if req.address:
        yield Step(agent="building", status="error" if building_err else "done",
                   message="City violation records are unavailable right now" if building_err
                   else "Couldn't match that address. Try it like 500 E 33rd St" if building is None
                   else f"{building.total} violations on record at {building.address}")

    rule = rules.evaluate(plan, now)
    yield Step(agent="rules", status="done", message=f"{rule.actual}. Required: {rule.required}")

    yield Step(agent="specialist", status="start", message="Claude is writing your verdict and letter")
    draft = await llm.write_verdict(req, plan, rule, sources, building, now)
    yield Step(agent="specialist", status="done", message="Verdict and letter ready")

    citations = evidence.verify_citations(draft.citations, sources)
    ok = sum(c.verified for c in citations)
    yield Step(agent="citations", status="done", message=f"{ok} of {len(citations)} quotes found word for word in their source")

    yield Report(
        mode="live", issue=plan.issue, verdict=rule.verdict,   # Python outranks the model
        headline=draft.headline, summary=draft.summary, rule=rule, citations=citations,
        letter=draft.letter, script_311=draft.script_311, next_steps=draft.next_steps, missing=[],
        filing=rules.filing(plan, rule, req.address), help=help_list, building=building, generated_at=now.isoformat(),
        sources_read_at=read_at,
    )
