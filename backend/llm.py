"""Claude calls. OWNER: Person A. Spec: docs/PERSON_A_ORCHESTRATOR.md"""

from __future__ import annotations

from datetime import datetime

from .models import BuildingRecord, CheckRequest, RoutePlan, RuleResult, Source, VerdictDraft


async def route(req: CheckRequest, now: datetime) -> RoutePlan:
    raise NotImplementedError("Person A: root orchestrator routing call")


async def write_verdict(
    req: CheckRequest, plan: RoutePlan, rule: RuleResult | None,
    sources: list[Source], building: BuildingRecord | None, now: datetime,
) -> VerdictDraft:
    raise NotImplementedError("Person A: specialist verdict call")
