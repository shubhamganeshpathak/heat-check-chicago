"""City of Chicago building violations, by address."""

from __future__ import annotations

import asyncio
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx

from .models import BuildingRecord, BuildingViolation, Impact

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



# ---------- one building ----------

HEAT_CODES = {"CN132016", "CN132026"}
DIRECTIONS = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "N": "N", "S": "S", "E": "E", "W": "W"}
SUFFIXES = {"STREET", "ST", "AVENUE", "AVE", "BOULEVARD", "BLVD", "ROAD", "RD", "DRIVE", "DR", "PLACE", "PL", "COURT", "CT",
            "PARKWAY", "PKWY", "TERRACE", "TER", "LANE", "LN", "WAY", "PLAZA", "PLZ"}


def parse_address(address: str) -> tuple[str, str, str] | None:
    """'500 East 33rd Street, Apt 4' -> ('500', 'E', '33RD'). None if it doesn't look like a Chicago address."""
    words = re.sub(r"[^A-Z0-9 ]", " ", address.split(",")[0].upper()).split()
    if len(words) < 3 or not words[0].isdigit() or words[1] not in DIRECTIONS:
        return None
    name = []
    for i, word in enumerate(words[2:]):
        if i and word in SUFFIXES | {"APT", "UNIT", "FL", "FLOOR"}:
            break
        name.append(word)
    return words[0], DIRECTIONS[words[1]], " ".join(name)


async def building_record(address: str | None) -> BuildingRecord | None:
    parts = parse_address(address) if address else None
    if not parts:
        return None
    number, direction, street = parts   # letters, digits and spaces only, so safe to quote below
    async with httpx.AsyncClient(timeout=12) as http:
        res = await http.get(VIOLATIONS, params={
            "$where": f"street_number='{number}' AND street_direction='{direction}' AND street_name='{street}'",
            "$order": "violation_date DESC", "$limit": "1000"})
        res.raise_for_status()
    rows = res.json()
    seen, shown = set(), []
    for r in sorted(rows, key=lambda r: r.get("violation_code") not in HEAT_CODES):   # heat first, newest first within each
        if r.get("violation_code") not in seen:
            seen.add(r.get("violation_code"))
            shown.append(r)
    return BuildingRecord(
        address=rows[0]["address"] if rows else f"{number} {direction} {street}",
        total=len(rows), open=sum(r.get("violation_status") == "OPEN" for r in rows),
        heat_related=sum(r.get("violation_code") in HEAT_CODES for r in rows),
        recent=[BuildingViolation(
            date=r["violation_date"][:10], status=r.get("violation_status", ""),
            description=r.get("violation_ordinance") or r.get("violation_description", ""),
            comments=r.get("violation_inspector_comments"), heat_related=r.get("violation_code") in HEAT_CODES) for r in shown[:5]],
        url="https://data.cityofchicago.org/d/22u3-xenr",
    )
