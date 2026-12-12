"""Claude calls: the orchestrator's routing step and the specialist's verdict."""

from __future__ import annotations

import os
from datetime import datetime
from functools import lru_cache

import anthropic

from . import prompts
from .models import BuildingRecord, CheckRequest, RoutePlan, RuleResult, Source, VerdictDraft


@lru_cache
def _client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(timeout=90.0, max_retries=1)


async def _ask(system: str, user: str, schema, effort: str):
    options = {"speed": "fast"} if os.getenv("CLAUDE_SPEED") == "fast" else {}
    response = await _client().beta.messages.parse(
        model=os.getenv("CLAUDE_MODEL", "claude-opus-5-5"),
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_format=schema,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],   # if a safety filter declines, retry on another model
        fallbacks="default",
        **options,
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"No structured answer (stop_reason={response.stop_reason})")
    return response.parsed_output


def _tenant(req: CheckRequest) -> str:
    answers = "\n".join(f"Q: {a.question}\nA: {a.answer or '(skipped)'}" for a in req.answers if a.key != "details")
    rent = f"\nMonthly rent: {req.monthly_rent}" if req.monthly_rent else ""
    return f"<tenant>\n{req.problem}{rent}\n{answers}\n</tenant>"


async def route(req: CheckRequest, now: datetime) -> RoutePlan:
    plan = await _ask(prompts.ROUTE, f"Current Chicago time: {now:%A %Y-%m-%d %H:%M}\n\n{_tenant(req)}", RoutePlan, "low")
    if req.monthly_rent:
        plan.facts.monthly_rent = req.monthly_rent
    return plan


async def write_verdict(
    req: CheckRequest, plan: RoutePlan, rule: RuleResult,
    sources: list[Source], building: BuildingRecord | None, now: datetime,
) -> VerdictDraft:
    docs = "\n\n".join(f'<source id="{s.id}" tier="{s.tier}" title="{s.title}">\n{s.text}\n</source>' for s in sources)
    record = (f"{building.total} violations on record, {building.heat_related} about heat" if building else "not looked up")
    user = f"""{docs}

{_tenant(req)}
<facts>{plan.facts.model_dump_json(exclude_none=True)}</facts>
<rule_result>{rule.model_dump_json()}</rule_result>
City record for this building: {record}
Today: {now:%B %-d, %Y}, {now:%-I:%M %p} in Chicago
Language for headline, summary, letter_body, email_landlord and next_steps: {prompts.LANGUAGES[req.language]}. Keep quotes in the original.
Note for this issue: {prompts.NOTES.get(plan.issue, '')}"""
    return await _ask(prompts.VERDICT, user, VerdictDraft, os.getenv("VERDICT_EFFORT", "low"))
