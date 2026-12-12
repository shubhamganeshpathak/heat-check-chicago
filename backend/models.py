"""THE CONTRACT. Shared by all three workstreams. Do not change a field without telling the team.

If you must change something: add an optional field, never rename or remove one,
and update fixtures/report_heat.json in the same commit.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

IssueId = Literal[
    "heat", "bed_bugs", "repairs", "deposit",           # build these, in this order
    "hot_water", "rent_increase", "late_fee", "foreclosure", "other",  # only if time allows
]
Heating = Literal["shared", "two_pipe", "individual", "unknown"]
Verdict = Literal["violation", "no_violation", "unclear"]


class Answer(BaseModel):
    """The tenant's reply to one follow-up question. An empty answer means they skipped it."""
    key: str = Field(max_length=40)
    question: str = Field(max_length=300)
    answer: str = Field(max_length=500)


class Details(BaseModel):
    """Who the forms are from and to. Filled into documents by our own code. Never sent to Claude or Tavily."""
    tenant_name: str = Field(default="", max_length=120)
    tenant_phone: str = Field(default="", max_length=40)
    tenant_email: str = Field(default="", max_length=200)
    landlord_name: str = Field(default="", max_length=120)
    landlord_email: str = Field(default="", max_length=200)
    landlord_address: str = Field(default="", max_length=300)
    forwarding_address: str = Field(default="", max_length=300)   # deposit: where to send the money


class CheckRequest(BaseModel):
    """What the browser POSTs to /api/check. Only `problem` is required."""
    problem: str = Field(min_length=3, max_length=2000)
    address: str | None = Field(default=None, max_length=200)   # goes ONLY to the city data portal and the forms
    details: Details | None = None
    zip: str | None = None
    monthly_rent: float | None = Field(default=None, gt=0, le=100_000)
    answers: list[Answer] = Field(default=[], max_length=6)   # sent back after a Question event
    language: Literal["en", "es", "pl", "zh"] = "en"   # language of the summary and letter


class Facts(BaseModel):
    """What the router pulled out of the tenant's words. None means the tenant did not say."""
    indoor_temp_f: float | None = None
    local_time: str | None = None       # "21:00", 24-hour, Chicago time
    local_date: str | None = None       # "2026-12-12"
    heating: Heating = "unknown"
    owner_occupied_six_or_fewer: bool | None = None    # True => most of the RLTO does not apply
    notice_given: bool | None = None    # WRITTEN notice to the landlord. None = not said
    notice_sent_at: str | None = None   # ISO datetime of that written notice
    first_noticed_date: str | None = None   # bed bugs: when they were found
    landlord_acted: bool | None = None  # bed bugs: inspected? repairs: fixed? deposit: returned?
    repair_needed: str | None = None    # repairs: what is broken, in a few words
    monthly_rent: float | None = None
    deposit: float | None = None
    days_without_service: int | None = None
    move_out_date: str | None = None


class RoutePlan(BaseModel):
    """Output of the root orchestrator's first Claude call."""
    issue: IssueId
    reason: str
    facts: Facts
    missing: list[str]                  # plain questions worth asking the tenant, max 3


class Source(BaseModel):
    """One page Tavily returned. `text` is what citations are checked against."""
    id: str                             # "S1", "S2", ...
    url: str
    title: str
    text: str
    tier: Literal["official", "nonprofit", "other"]


class ClockItem(BaseModel):
    label: str                          # "Withhold rent"
    after: str                          # "24 hours after written notice"
    due_at: datetime | None = None      # only when the tenant gave a notice date
    right: str                          # one sentence: what the tenant may do
    law: str                            # "RLTO 5-12-110(f)"


class MoneyItem(BaseModel):
    """An amount the law points to. Computed in Python from the tenant's own numbers."""
    label: str                          # "Deposit penalty"
    amount: float
    basis: str                          # "2 x your $1,644 deposit"
    law: str                            # "RLTO 5-12-080"
    paid_to: Literal["tenant", "city"]  # city fines never go to the tenant: keep them apart in the UI


class RuleResult(BaseModel):
    """Computed in Python, never by the model."""
    verdict: Verdict
    required: str                       # "68°F (8:30am to 10:30pm)"
    actual: str                         # "62°F at 9:00pm"
    explanation: str
    label: str | None = None            # short status for the UI, when the verdict alone would mislead
    clock: list[ClockItem]
    caveats: list[str]
    money: list[MoneyItem] = []         # empty when the tenant gave no rent or deposit


class DraftCitation(BaseModel):
    claim: str
    quote: str                          # copied word for word from the source text
    source_id: str


class VerdictDraft(BaseModel):
    """Output of the specialist's Claude call."""
    verdict: Verdict
    headline: str
    summary: str
    citations: list[DraftCitation]
    letter_body: str                    # paragraphs only; our code adds names, addresses, greeting, signature
    email_landlord: str                 # same: body only
    email_city: str                     # same: body only, in English
    script_311: str
    next_steps: list[str]


class Citation(BaseModel):
    claim: str
    quote: str
    url: str
    title: str
    tier: Literal["official", "nonprofit", "other"]
    verified: bool                      # True only if the quote was found in the fetched text


class HelpResource(BaseModel):
    name: str
    what: str
    phone: str | None = None
    hours: str | None = None
    url: str


class BuildingViolation(BaseModel):
    date: str
    status: str
    description: str
    comments: str | None = None
    heat_related: bool = False


class BuildingRecord(BaseModel):
    address: str
    total: int
    open: int
    heat_related: int
    recent: list[BuildingViolation]     # one per type, heat first, then newest; max 5
    url: str


class Impact(BaseModel):
    """Citywide totals for the before/after panel, queried live. See docs/IMPACT.md for definitions."""
    since: str
    heat_violations: int
    buildings: int
    fines_imposed: float                # paid to the city, not tenants
    season_start: str
    season_violations: int
    season_buildings: int
    queried_at: str
    urls: list[str]


class FormField(BaseModel):
    label: str
    value: str


class EmailDraft(BaseModel):
    kind: Literal["landlord", "city"]
    to: str                             # empty when the tenant gave no address
    subject: str
    body: str
    attach: Literal["notice", "complaint"]
    note: str
    source_url: str | None = None       # the page where we found a government address


class FormRef(BaseModel):
    """A published form or instruction page the agent found and read."""
    name: str
    publisher: str
    url: str


class FilingPacket(BaseModel):
    """Everything needed to file. The tenant sends it; the app never does."""
    deliver_notice: str                 # how the code says written notice must reach the landlord
    form_311: list[FormField]           # answers to copy into the 311 request
    url_311: str
    evidence: list[str]                 # checklist
    emails: list[EmailDraft] = []
    forms: list[FormRef] = []


class Report(BaseModel):
    """The final payload. The UI renders this and nothing else."""
    mode: Literal["live", "saved", "mock"]   # the UI must show this when it is not "live"
    issue: IssueId
    verdict: Verdict
    headline: str
    summary: str
    rule: RuleResult | None = None
    citations: list[Citation]
    letter: str
    script_311: str
    next_steps: list[str]
    missing: list[str]
    filing: FilingPacket | None = None
    help: list[HelpResource]
    building: BuildingRecord | None = None
    disclaimer: str = "Information and a draft, not legal advice."
    generated_at: str
    sources_read_at: str | None = None  # set only when Tavily was down and earlier copies were used


class Question(BaseModel):
    key: str                            # "indoor_temp_f", "heating", "notice", ...
    text: str
    options: list[str] = []             # quick replies; the tenant can always type instead
    fields: list[str] = []              # extra inputs to show in the details form


class Questions(BaseModel):
    """Sent instead of a report when key facts are missing. The stream then ends.
    The UI asks these in the chat and POSTs again with `answers` filled in."""
    type: Literal["questions"] = "questions"
    questions: list[Question]


class FileRequest(BaseModel):
    """What the browser sends to get a PDF or an email file. Nothing is stored."""
    letter: str = Field(max_length=12_000)
    issue: IssueId
    filing: FilingPacket
    script_311: str = Field(default="", max_length=4000)
    reading: str = Field(default="", max_length=200)
    citations: list[Citation] = Field(default=[], max_length=10)
    email: EmailDraft | None = None


class Step(BaseModel):
    """Progress event. The UI shows these as the live agent trace."""
    type: Literal["step"] = "step"
    agent: Literal["orchestrator", "evidence", "rules", "building", "help", "specialist", "citations", "forms"]
    status: Literal["start", "done", "error"]
    message: str                        # "Searching chicago.gov for the heat ordinance"
    detail: list[str] = []              # e.g. the queries run or the URLs read
