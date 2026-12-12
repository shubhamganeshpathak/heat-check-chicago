"""City of Chicago building violations, by address. OWNER: Person B. Spec: docs/PERSON_B_EVIDENCE.md"""

from __future__ import annotations

from .models import BuildingRecord


async def building_record(address: str | None) -> BuildingRecord | None:
    if not address:
        return None
    raise NotImplementedError("Person B: query data.cityofchicago.org dataset 22u3-xenr")
