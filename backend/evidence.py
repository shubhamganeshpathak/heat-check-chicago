"""Tavily: live legal sources, local help, and the citation check."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from tavily import AsyncTavilyClient

from .models import Citation, DraftCitation, FormRef, HelpResource, IssueId, RoutePlan, Source

log = logging.getLogger("heatcheck")
CACHE = Path(__file__).resolve().parent.parent / ".cache"
MAX_CHARS = 9000
OFFICIAL = ("chicago.gov", "codelibrary.amlegal.com")
NONPROFIT = ("tenants-rights.org", "illinoislegalaid.org", "lcbh.org", "rentervention.com")

# One entry per specialist: searches to run, words that matter, and official pages to always read fresh.
PLANS: dict[IssueId, dict] = {
    "heat": {
        "queries": ["Chicago Heat Ordinance September 15 to June 1 68 degrees 8:30 am to 10:30 pm 66 degrees overnight landlord fines",
                    "Chicago RLTO no heat tenant remedies written notice 24 hours 72 hours withhold rent"],
        "pages": ["https://www.chicago.gov/city/en/depts/bldgs/supp_info/chicago-heat-ordinance.html",
                  "https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639177"],
        "keywords": ["september 15", "june 1", "68°f", "66°f", "64°f", "$500", "24 hours", "72 hours", "substitute housing", "written notice", "heat"],
        "help": "warming centers and emergency heat help for Chicago renters",
    },
    "bed_bugs": {
        "queries": ["Chicago bed bug ordinance landlord 10 days pest management professional inspect apartment",
                    "Chicago bed bugs tenant must notify landlord in writing within 5 days"],
        "pages": ["https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2641796",
                  "https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2641824"],
        "keywords": ["bed bug", "10 days", "5 days", "pest management professional", "notify"],
        "help": "bed bug help for Chicago renters tenant hotline",
    },
    "repairs": {
        "queries": ["Chicago RLTO repair and deduct 14 days written notice $500 one-half monthly rent",
                    "Chicago landlord won't make repairs tenant rights withhold rent 311 inspection"],
        "pages": ["https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639177",
                  "https://www.chicago.gov/content/dam/city/depts/doh/RLTO/RLTO%20Summary_2023_EN_FINAL.pdf"],
        "keywords": ["minor defects", "14 days", "$500", "one-half", "paid bill", "withhold", "failure to maintain", "repair"],
        "help": "repair help for Chicago renters tenant hotline landlord repairs",
    },
    "deposit": {
        "queries": ["Chicago RLTO security deposit return 45 days itemized 30 days two times deposit",
                    "Chicago landlord did not return security deposit demand letter small claims"],
        "pages": ["https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639124",
                  "https://www.chicago.gov/content/dam/city/depts/doh/RLTO/RLTO%20Summary_2023_EN_FINAL.pdf"],
        "keywords": ["45 days", "30 days", "two times", "itemized", "security deposit", "wear and tear", "interest"],
        "help": "security deposit legal help for Chicago renters",
    },
}


@lru_cache
def _client() -> AsyncTavilyClient:
    return AsyncTavilyClient()


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def _on(url: str, domains: tuple[str, ...]) -> bool:
    return any(_host(url) == d or _host(url).endswith("." + d) for d in domains)


def tier(url: str) -> str:
    return "official" if _on(url, OFFICIAL) else "nonprofit" if _on(url, NONPROFIT) else "other"


def clean_title(title: str) -> str:
    title = re.sub(r"^City of Chicago :: ", "", title).split(" | ")[0]
    return re.sub(r"\s+[–-]\s+Metropolitan Tenants Organization(_\d+)?$", "", title).strip(" .")[:100]


def focus(text: str, keywords: list[str], limit: int = MAX_CHARS) -> str:
    """Keep a long page's most relevant paragraphs, in order. Gaps are marked so quotes can't span them."""
    if len(text) <= limit:
        return text
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    score = lambda p: sum(k in p.lower() for k in keywords) / (1 + len(p) / 2500)
    keep, used = set(), 0
    for i in sorted(range(len(paras)), key=lambda i: -score(paras[i])):
        if used + len(paras[i]) <= limit and score(paras[i]) > 0:
            keep.add(i)
            used += len(paras[i])
    out, last = [], None
    for i in sorted(keep):
        if last is not None and i != last + 1:
            out.append("[...]")
        out.append(paras[i])
        last = i
    return "\n\n".join(out) or text[:limit]


def queries_for(issue: IssueId) -> list[str]:
    return PLANS[issue]["queries"]


async def gather_sources(plan: RoutePlan) -> tuple[list[Source], str | None]:
    """Live sources. If Tavily is down, the last copies we read, plus when we read them."""
    saved = CACHE / f"sources_{plan.issue}.json"
    try:
        sources = await _live_sources(plan)
    except Exception:
        if not saved.exists():
            raise
        log.exception("Tavily failed, using saved copies")
        data = json.loads(saved.read_text())
        return [Source(**s) for s in data["sources"]], data["read_at"]
    if any(s.url in PLANS[plan.issue]["pages"] for s in sources):
        CACHE.mkdir(exist_ok=True)
        saved.write_text(json.dumps({"read_at": datetime.now(timezone.utc).isoformat(), "sources": [s.model_dump() for s in sources]}))
    return sources, None


async def _live_sources(plan: RoutePlan) -> list[Source]:
    """Search, then read the best pages in full. Official pages are always re-read."""
    cfg, tavily = PLANS[plan.issue], _client()
    searches = await asyncio.gather(
        *(tavily.search(query=q, search_depth="advanced", max_results=5, include_domains=[*OFFICIAL, *NONPROFIT], timeout=12)
          for q in cfg["queries"]),
        return_exceptions=True,
    )
    hits: dict[str, dict] = {}
    for found in searches:
        if isinstance(found, BaseException):
            log.warning("Tavily search failed: %s: %s", type(found).__name__, str(found)[:200])
        else:
            for r in found["results"]:
                if r["url"] not in hits or r["score"] > hits[r["url"]]["score"]:
                    hits[r["url"]] = r
    ranked = sorted((u for u in hits if u.split("?")[0] not in cfg["pages"]), key=lambda u: -hits[u]["score"])
    urls = cfg["pages"] + ranked[:3]
    try:
        pages = {r["url"]: r for r in (await tavily.extract(urls=urls, timeout=15))["results"]}
    except Exception as exc:
        log.warning("Tavily extract failed: %s: %s", type(exc).__name__, str(exc)[:200])
        pages = {}   # fall back to the passages Search already returned

    sources = []
    for url in urls:
        page, hit = pages.get(url, {}), hits.get(url, {})
        text = page.get("raw_content") or hit.get("content")
        if text:
            title = page.get("title") or hit.get("title") or _host(url)
            sources.append(Source(id=f"S{len(sources) + 1}", url=url, title=clean_title(title),
                                  text=focus(text, cfg["keywords"]), tier=tier(url)))
    if not sources:
        raise RuntimeError("Tavily returned no usable sources")
    return sources


CITY_CONTACT_PAGE = "https://www.chicago.gov/content/city/en/depts/bldgs/provdrs/permits/alerts/2025/september/DOB-operations-FAQ.html"
FORM_QUERIES = {"heat": "heat essential services 24 hour notice landlord sample letter", "bed_bugs": "bed bug notification sample letter landlord",
                "repairs": "apartment conditions repair 14 day notice repair and deduct sample letter", "deposit": "security deposit demand sample letter landlord"}


async def find_filing(issue: IssueId) -> tuple[tuple[str, str] | None, list[FormRef]]:
    """Look up where to send things, live: the Buildings Department's address, and published notice forms.
    An address is returned only if it is printed on the city's own page right now. Never from memory."""
    tavily = _client()
    page, found = await asyncio.gather(
        tavily.extract(urls=[CITY_CONTACT_PAGE], timeout=15),
        tavily.search(query=FORM_QUERIES[issue], search_depth="advanced", max_results=6, include_domains=list(NONPROFIT), timeout=12),
        return_exceptions=True,
    )
    city = None
    if not isinstance(page, BaseException):
        for result in page["results"]:
            match = re.search(r"general questions[^@]{0,60}?\b([\w.+-]+@cityofchicago\.org)", result["raw_content"], re.I)
            if match and tier(result["url"]) == "official":
                city = (match.group(1), result["url"])
    forms = []
    if not isinstance(found, BaseException):
        for r in found["results"]:
            if re.search(r"sample|letter|notice|notify", r["title"], re.I) and r["score"] >= 0.45 and "/category/" not in r["url"]:
                forms.append(FormRef(name=clean_title(r["title"]), publisher=_host(r["url"]).removeprefix("www."), url=r["url"]))
    return (None if issue == "deposit" else city), forms[:3]


HOTLINES = [
    HelpResource(name="Chicago 311", what="Report it to the city and ask for an inspection", phone="311", hours="Every day", url="https://311.chicago.gov"),
    HelpResource(name="Metropolitan Tenants Organization", what="Free tenant hotline. Call before you withhold rent", phone="773-292-4988",
                 hours="Monday to Friday, 1pm to 5pm", url="https://www.tenants-rights.org"),
]


async def find_help(plan: RoutePlan, zip_code: str | None) -> list[HelpResource]:
    """Hotlines we have checked, plus what Tavily finds now. Only the issue and ZIP leave the app."""
    cfg = PLANS.get(plan.issue)
    base = HOTLINES[1:] if plan.issue == "deposit" else HOTLINES   # the city doesn't handle deposits
    if not cfg:
        return base
    where = f" near {zip_code}" if zip_code and re.fullmatch(r"\d{5}", zip_code) else ""
    try:
        found = await _client().search(query=cfg["help"] + where, search_depth="basic", max_results=6,
                                       include_domains=[*OFFICIAL[:1], *NONPROFIT, "211metrochicago.org"], timeout=15)
    except Exception:
        return base
    extra, seen = [], set()
    for r in found["results"]:
        name = clean_title(r["title"])
        if r["score"] < 0.4 or name.lower() in seen or r["url"].lower().endswith(".pdf"):
            continue
        seen.add(name.lower())
        extra.append(HelpResource(name=name, what=f"Found on {_host(r['url']).removeprefix('www.')}", url=r["url"]))
    return base + extra[:3]


# ---------- citation check ----------

def normalize(text: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)          # markdown links -> their text
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "‑": "-", "\xa0": " ", "­": ""}))
    return re.sub(r"\s+", " ", re.sub(r"[*_#`>\\]", "", text)).strip().lower()


def verify_citations(drafts: list[DraftCitation], sources: list[Source]) -> list[Citation]:
    by_id = {s.id: s for s in sources}
    out = []
    for d in drafts:
        source = by_id.get(d.source_id)
        if not source:
            continue
        quote = normalize(d.quote).strip(" .\"'")
        found = len(quote.split()) >= 4 and quote in normalize(source.text)
        out.append(Citation(claim=d.claim, quote=d.quote, url=source.url, title=source.title, tier=source.tier, verified=found))
    return out
