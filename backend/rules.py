"""Deterministic Chicago rules: thresholds and deadlines. OWNER: Person B. Facts: docs/LAW_FACTS.md"""

from __future__ import annotations

from datetime import datetime

from .models import RoutePlan, RuleResult


def evaluate(plan: RoutePlan, now: datetime) -> RuleResult | None:
    """Return None for issues with no rule written yet; the specialist then decides from sources."""
    raise NotImplementedError("Person B: heat first, then bed_bugs, repairs, deposit")
