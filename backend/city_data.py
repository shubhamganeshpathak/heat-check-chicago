"""City of Chicago building violations, by address. OWNER: Person B. Spec: docs/PERSON_B_EVIDENCE.md"""

from __future__ import annotations

import asyncio
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx

from .models import BuildingRecord, Impact

VIOLATIONS = "https://data.cityofchicago.org/resource/22u3-xenr.json"
HEARINGS = "https://data.cityofchicago.org/resource/awqx-tuwv.json"
SINCE = "2019-01-01"


def season_start(today: date) -> str:
    """Most recent September 15."""
    year = today.year if (today.month, today.day) >= (9, 15) else today.year - 1
    return f"{year}-09-15"


async def city_totals() -> Impact:
    """Live citywide heat totals. Tested. The two datasets write the same code differently."""
    now = datetime.now(ZoneInfo("America/Chicago"))
    start = season_start(now.date())
    count = "count(*) as n, count(distinct address) as b"
    async with httpx.AsyncClient(timeout=30) as http:
        async def first(url: str, select: str, where: str) -> dict:
            res = await http.get(url, params={"$select": select, "$where": where})
            res.raise_for_status()
            return res.json()[0]

        total, season, fines = await asyncio.gather(
            first(VIOLATIONS, count, f"violation_code='CN132016' and violation_date>='{SINCE}'"),
            first(VIOLATIONS, count, f"violation_code='CN132016' and violation_date>='{start}'"),
            first(HEARINGS, "sum(imposed_fine) as f", f"violation_code='132016' and violation_date>='{SINCE}'"),
        )
    return Impact(
        since=SINCE, heat_violations=int(total["n"]), buildings=int(total["b"]),
        fines_imposed=float(fines["f"]), season_start=start,
        season_violations=int(season["n"]), season_buildings=int(season["b"]),
        queried_at=now.isoformat(),
        urls=["https://data.cityofchicago.org/d/22u3-xenr", "https://data.cityofchicago.org/d/awqx-tuwv"],
    )


async def building_record(address: str | None) -> BuildingRecord | None:
    if not address:
        return None
    raise NotImplementedError("Person B: query data.cityofchicago.org dataset 22u3-xenr")
