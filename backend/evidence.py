"""Tavily: sources, help list, citation check. OWNER: Person B. Spec: docs/PERSON_B_EVIDENCE.md"""

from __future__ import annotations

from .models import Citation, DraftCitation, HelpResource, RoutePlan, Source


async def gather_sources(plan: RoutePlan) -> list[Source]:
    raise NotImplementedError("Person B: Tavily search + extract")


async def find_help(plan: RoutePlan, zip_code: str | None) -> list[HelpResource]:
    raise NotImplementedError("Person B: Tavily list of help resources")


def verify_citations(drafts: list[DraftCitation], sources: list[Source]) -> list[Citation]:
    raise NotImplementedError("Person B: check each quote really appears in its source")
