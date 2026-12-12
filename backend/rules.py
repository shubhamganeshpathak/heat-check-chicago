"""Deterministic Chicago rules: thresholds, deadlines, money. Facts and sources: docs/LAW_FACTS.md

The model never does this arithmetic. Anything the facts don't settle is "unclear".
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .models import ClockItem, Details, EmailDraft, Facts, FormRef, FilingPacket, FormField, MoneyItem, Question, RoutePlan, RuleResult, VerdictDraft

CHICAGO = ZoneInfo("America/Chicago")
RLTO_F = "RLTO 5-12-110(f)"
URL_311 = "https://311.chicago.gov/s/service-request?language=en_US"
DAY_START, NIGHT_START = time(8, 30), time(22, 30)


# ---------- parsing ----------

def parse_date(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value[:10]) if value else None
    except ValueError:
        return None


def parse_time(value: str | None) -> time | None:
    try:
        return time.fromisoformat(value) if value else None
    except ValueError:
        return None


def parse_datetime(value: str | None) -> datetime | None:
    """When notice was given. If only the day is known, assume the end of that day:
    telling a tenant their 24 hours are up too early could cost them their home."""
    try:
        moment = datetime.fromisoformat(value) if value else None
    except ValueError:
        return None
    if moment and (len(value) == 10 or moment.time() == time(0)):
        moment = moment.replace(hour=23, minute=59)
    if moment and moment.tzinfo is None:
        moment = moment.replace(tzinfo=CHICAGO)
    return moment


def clock_text(t: time) -> str:
    return f"{t.hour % 12 or 12}:{t.minute:02d}{'am' if t.hour < 12 else 'pm'}"


def degrees(value: float) -> str:
    return f"{value:g}°F"


# ---------- follow-up questions ----------

def questions(plan: RoutePlan, answered: set[str]) -> list[Question]:
    """What the chat still needs to ask. Never repeats a question, so it can't loop."""
    f, ask = plan.facts, []
    notice = Question(key="notice", text="Have you told your landlord in writing? A phone call doesn't count.",
                      options=["No, not yet", "Yes, today", "Yes, yesterday"])
    if plan.issue == "heat":
        if f.indoor_temp_f is None:
            ask.append(Question(key="indoor_temp_f", text="What's the temperature inside? Just the number is fine.", options=["58°F", "62°F", "65°F"]))
        if f.heating == "unknown":
            ask.append(Question(key="heating", text="Who controls the heat?",
                                options=["The building does", "One building system for heat and AC", "I have my own furnace", "Not sure"]))
        if f.notice_given is None and f.notice_sent_at is None:
            ask.append(notice)
    elif plan.issue == "bed_bugs":
        if f.first_noticed_date is None:
            ask.append(Question(key="first_noticed", text="When did you first notice them?", options=["Today", "Yesterday", "About a week ago"]))
        if f.notice_given is None and f.notice_sent_at is None:
            ask.append(notice)
    elif plan.issue == "repairs":
        if not f.repair_needed:
            ask.append(Question(key="repair_needed", text="What needs fixing?", options=["Leak or water damage", "Broken appliance", "Window or door", "Electrical problem"]))
        if f.notice_given is None and f.notice_sent_at is None:
            ask.append(notice.model_copy(update={"options": ["No, not yet", "Yes, this week", "Yes, over two weeks ago"]}))
    elif plan.issue == "deposit":
        if f.move_out_date is None:
            ask.append(Question(key="move_out_date", text="When did you move out?", options=["About a month ago", "Over 45 days ago", "I haven't moved out yet"]))
        if f.deposit is None:
            ask.append(Question(key="deposit", text="How much was your deposit? Type the amount."))
    if plan.issue in RULES:
        ask.append(Question(key="details", fields=["forwarding"] if plan.issue == "deposit" else [], text="Last thing. I'll fill in the forms and write the emails for you. Who are they from, and who do they go to?"))
    return [q for q in ask if q.key not in answered]


# ---------- heat ----------

SEASON = "September 15 to June 1"
FULL_RULE = (f"From {SEASON}, homes where tenants don't control the heat must be at least 68°F from 8:30am to 10:30pm "
             "and 66°F from 10:30pm to 8:30am.")


def in_heat_season(d: date) -> bool:
    return (d.month, d.day) >= (9, 15) or (d.month, d.day) <= (6, 1)


def in_two_pipe_transition(d: date) -> bool:
    return (9, 15) <= (d.month, d.day) <= (10, 15) or (5, 1) <= (d.month, d.day) <= (6, 1)


def essential_service_clock(f: Facts) -> list[ClockItem]:
    sent = parse_datetime(f.notice_sent_at)
    return [
        ClockItem(label="Withhold part of your rent", after="24 hours after written notice",
                  due_at=sent + timedelta(hours=24) if sent else None, law=RLTO_F,
                  right="If the heat is still out, you may withhold an amount that reasonably reflects the reduced value of your home. Never the full rent."),
        ClockItem(label="End your lease", after="72 hours after written notice",
                  due_at=sent + timedelta(hours=72) if sent else None, law=RLTO_F,
                  right="If the heat is still out, you may end the lease with a second written notice. You then have 30 days to move out."),
    ]


def heat_money(f: Facts, excluded: bool, now: datetime) -> list[MoneyItem]:
    """Only days after written notice count, so days the heat was out before that are never priced."""
    items = []
    if f.monthly_rent and not excluded:
        daily = f.monthly_rent / 30
        sent = parse_datetime(f.notice_sent_at)
        days = max(0, (now - sent).days) if sent else 0
        if days:
            labels = "Rent you don't owe if you stayed somewhere else", "Cost of that other place you can recover, at most"
            amount, basis = daily * days, f"{days} {'day' if days == 1 else 'days'} since your notice, at ${daily:,.2f} a day"
        else:
            labels = "Rent you don't owe, each day you have to stay somewhere else", "Cost of that other place you can recover, each day, at most"
            amount, basis = daily, f"${f.monthly_rent:,.0f} rent / 30. For example, 10 days would be ${daily * 10:,.0f}"
        items = [MoneyItem(label=x, amount=round(amount, 2), basis=basis, law="RLTO 5-12-110(f)(3)", paid_to="tenant") for x in labels]
    items.append(MoneyItem(label="Lowest city fine the landlord could face, per day", amount=500, basis="$500 to $1,000 per day, per violation",
                           law="Chicago Heat Ordinance", paid_to="city"))
    return items


def heat(f: Facts, now: datetime) -> RuleResult:
    day = parse_date(f.local_date) or now.date()
    at = parse_time(f.local_time) or now.time().replace(second=0, microsecond=0, tzinfo=None)
    daytime = DAY_START <= at < NIGHT_START
    minimum = 68 if daytime else 66
    window = "8:30am to 10:30pm" if daytime else "10:30pm to 8:30am"
    required = f"{minimum}°F ({window}, {SEASON})"
    excluded = f.owner_occupied_six_or_fewer is True
    temp = f.indoor_temp_f

    caveats = []
    if excluded:
        caveats.append("You said your landlord lives in the building and it has six or fewer units. The heat minimum still applies, but the RLTO deadlines and rent remedies mostly don't. Ask a tenant hotline first.")
    elif f.owner_occupied_six_or_fewer is None:
        caveats.append("If your landlord lives in the building and it has six or fewer units, most RLTO remedies don't apply.")
    if f.heating == "unknown":
        caveats.append("This assumes the building controls the heat. If you run your own furnace, the rule is different.")

    def result(verdict, explanation, *, need=required, clock=False, money=False):
        remedies = clock and not excluded
        return RuleResult(
            verdict=verdict, required=need,
            actual=f"{degrees(temp)} at {clock_text(at)}" if temp is not None else "No reading yet",
            explanation=explanation, clock=essential_service_clock(f) if remedies else [],
            caveats=caveats + (["These remedies are off the table if the utility company couldn't provide service, or if you or a guest caused the problem."] if remedies else []),
            money=heat_money(f, excluded, now) if money else [],
        )

    if not in_heat_season(day):
        return result("no_violation", "The heat rule runs from September 15 to June 1, so no minimum applies on this date.", need="No minimum on this date")
    if temp is None:
        return result("unclear", "A reading from a thermometer in the room settles this.")
    gap = minimum - temp

    if f.heating == "individual":
        if gap <= 0:
            return result("no_violation", f"{degrees(temp)} is at or above {minimum}°F.", need="Equipment able to reach 68°F")
        return result("unclear", "With your own furnace, the test is whether the equipment can reach 68°F. If it's on, working hard, and still can't, the landlord has to fix it.",
                      need="Equipment able to reach 68°F", clock=True)
    if gap <= 0:
        return result("no_violation", f"{degrees(temp)} meets the {minimum}°F minimum for this time of day. {FULL_RULE}")
    if f.heating == "two_pipe" and in_two_pipe_transition(day) and temp >= 64:
        return result("unclear", "In a two-pipe building the minimum can drop to 64°F in early fall and late spring, depending on outdoor temperatures. We can't confirm those.",
                      need=f"64°F or {minimum}°F, depending on outdoor temperatures")
    if f.heating == "two_pipe":
        if in_two_pipe_transition(day):
            return result("violation", f"{degrees(temp)} is below even the 64°F seasonal minimum for two-pipe buildings.", need="64°F (seasonal minimum, all hours)", clock=True, money=True)
        caveats.append("Two-pipe buildings get a 64°F allowance only in early fall and late spring. It doesn't apply on this date.")
    return result("violation", f"{degrees(temp)} is {gap:g}°F below the {minimum}°F minimum for this time of day. {FULL_RULE}", clock=True, money=True)


# ---------- bed bugs ----------

def bed_bugs(f: Facts, now: datetime) -> RuleResult:
    noticed, sent = parse_date(f.first_noticed_date), parse_datetime(f.notice_sent_at)
    midnight = lambda d: datetime.combine(d, time(23, 59), CHICAGO)
    inspect_by = sent + timedelta(days=10) if sent else None
    clock = [
        ClockItem(label="Tell your landlord in writing", after="Within 5 days of finding or suspecting them",
                  due_at=midnight(noticed + timedelta(days=5)) if noticed else None, law="Municipal Code ch. 7-28",
                  right="This is your deadline. Send the letter even if you're not certain it's bed bugs."),
        ClockItem(label="Professional inspection", after="Within 10 days of your notice", due_at=inspect_by, law="Municipal Code ch. 7-28",
                  right="This is your landlord's deadline to have a pest management professional inspect. Treatment follows if bed bugs are found."),
    ]
    caveats = ["You have to cooperate with the inspection and treatment, and you shouldn't treat it yourself first.",
               "The units beside, above and below yours should be inspected too."]
    base = dict(required="Professional inspection within 10 days of written notice", clock=clock, caveats=caveats)
    if inspect_by and now > inspect_by and f.landlord_acted is not True:
        if f.landlord_acted is False:
            return RuleResult(verdict="violation", actual="More than 10 days, no inspection",
                              explanation="The 10 days from your written notice have passed without an inspection.", **base)
        return RuleResult(verdict="unclear", actual="More than 10 days since notice",
                          explanation="If no professional has inspected yet, your landlord has missed the deadline.", **base)
    if f.landlord_acted is True:
        return RuleResult(verdict="no_violation", actual="Inspection done",
                          explanation="Your landlord has had it inspected. Treatment must continue until no evidence of bed bugs is left.", **base)
    if sent:
        return RuleResult(verdict="no_violation", actual="Still within the 10 days",
                          explanation="Your landlord still has time to bring in a professional.", **base)
    return RuleResult(verdict="unclear", label="Notice needed", actual="No written notice yet",
                      explanation="Your landlord's 10 days start when you tell them in writing.", **base)


# ---------- repairs: RLTO 5-12-110(c) and (d) ----------

EXCLUDED = "Your landlord lives in the building and it has six or fewer units, so the RLTO mostly doesn't apply. Ask a tenant hotline what does."
MAYBE_EXCLUDED = "If your landlord lives in the building and it has six or fewer units, most RLTO remedies don't apply."


def repairs(f: Facts, now: datetime) -> RuleResult:
    sent = parse_datetime(f.notice_sent_at)
    due = sent + timedelta(days=14) if sent else None
    excluded = f.owner_occupied_six_or_fewer is True
    clock = [] if excluded else [
        ClockItem(label="Fix it yourself and deduct the cost", after="14 days after written notice", due_at=due, law="RLTO 5-12-110(c)",
                  right="If it still isn't fixed, you may have the work done properly, give your landlord the paid bill, and take the cost out of your rent, up to the limit."),
        ClockItem(label="Withhold part of your rent", after="14 days after written notice", due_at=due, law="RLTO 5-12-110(d)",
                  right="Your notice has to state the amount first, and it has to be reasonable. Talk to a tenant hotline before you pick a number. Never the full rent."),
    ]
    money = []
    if not excluded:
        rent = f.monthly_rent
        limit = min(max(500, rent / 2), rent) if rent else 500
        money = [MoneyItem(label="Most you can deduct for this repair" if rent else "You can deduct at least this much for a repair", amount=round(limit, 2), law="RLTO 5-12-110(c)", paid_to="tenant",
                           basis=f"The greater of $500 or half your ${rent:,.0f} rent" if rent else "The limit is $500 or half your monthly rent, whichever is more")]
    caveats = [EXCLUDED if excluded else MAYBE_EXCLUDED,
               "You can deduct only if your written notice said you would. The notice we wrote says so.",
               "This doesn't apply if you, your family or a guest caused the damage.",
               "If it's dangerous, like a gas smell or sparking wires, call 911 now. Emergencies don't have to wait 14 days."]
    base = dict(required="Fixed within 14 days of written notice", clock=clock, money=money, caveats=caveats)
    if f.landlord_acted is True:
        return RuleResult(verdict="no_violation", label="Fixed", actual="Repair done", explanation="The repair has been made.", **base)
    if excluded:
        return RuleResult(verdict="unclear", label="Ask a hotline", actual="RLTO may not apply", explanation=EXCLUDED, **base)
    if due and now > due:
        return RuleResult(verdict="violation", label="Deadline passed", actual="Over 14 days, not fixed",
                          explanation="More than 14 days have passed since your written notice. You can fix it and deduct the cost only if that notice said you would. If it didn't, send this one, and a new 14 days starts.", **base)
    if due:
        return RuleResult(verdict="unclear", label="Clock is running", actual="Notice sent, under 14 days",
                          explanation="Your landlord still has time. If it isn't fixed when the 14 days are up, your remedies open.", **base)
    return RuleResult(verdict="unclear", label="Notice needed", actual="No written notice yet",
                      explanation="Your landlord's 14 days start when you tell them in writing.", **base)


# ---------- deposit: RLTO 5-12-080 ----------

def deposit(f: Facts, now: datetime) -> RuleResult:
    moved = parse_date(f.move_out_date)
    excluded = f.owner_occupied_six_or_fewer is True
    by = lambda days: datetime.combine(moved + timedelta(days=days), time(23, 59), CHICAGO) if moved else None
    clock = [] if excluded else [
        ClockItem(label="Itemized list of any damage", after="Within 30 days of moving out", due_at=by(30), law="RLTO 5-12-080(d)",
                  right="If your landlord keeps money for damage, they owe you a list of each item and its cost, with receipts."),
        ClockItem(label="Your deposit back, with interest", after="Within 45 days of moving out", due_at=by(45), law="RLTO 5-12-080(d)",
                  right="All of it, minus unpaid rent and real damage beyond normal wear."),
    ]
    caveats = [EXCLUDED if excluded else MAYBE_EXCLUDED,
               "Your landlord can keep money for unpaid rent and for damage beyond normal wear and tear.",
               "A court decides the two times penalty. Most people start with a written demand."]
    base = dict(required="Returned within 45 days of moving out", clock=clock, caveats=caveats)
    if f.landlord_acted is True:
        return RuleResult(verdict="no_violation", label="Returned", actual="Deposit returned", explanation="You have your deposit back.", **base)
    if excluded:
        return RuleResult(verdict="unclear", label="Ask a hotline", actual="RLTO may not apply", explanation=EXCLUDED, **base)
    if not moved or moved > now.date():
        return RuleResult(verdict="unclear", label="Not due yet", actual="You haven't moved out" if not moved else "Move-out is still ahead",
                          explanation="The 45 days start the day you move out.", **base)
    days = (now.date() - moved).days
    actual = f"{days} days since you moved out"
    if now <= by(45):
        return RuleResult(verdict="no_violation", label="Not due yet", actual=actual,
                          explanation=f"Your landlord has until {by(45):%B} {by(45).day} to return it.", **base)
    if f.landlord_acted is None:
        return RuleResult(verdict="unclear", actual=actual, explanation="The 45 days are up. If you haven't had it back, your landlord is late.", **base)
    money = [MoneyItem(label="Deposit owed back, less unpaid rent or real damage", amount=f.deposit, basis="Your full deposit, plus interest", law="RLTO 5-12-080(d)", paid_to="tenant"),
             MoneyItem(label="Penalty a court can award you", amount=f.deposit * 2, basis=f"Two times your ${f.deposit:,.0f} deposit, plus interest", law="RLTO 5-12-080(f)", paid_to="tenant")] if f.deposit else []
    return RuleResult(verdict="violation", label="Overdue", actual=actual, money=money,
                      explanation=f"It was due back by {by(45):%B} {by(45).day}. That's {days - 45} {'day' if days == 46 else 'days'} late.", **base)


RULES = {"heat": heat, "bed_bugs": bed_bugs, "repairs": repairs, "deposit": deposit}


def evaluate(plan: RoutePlan, now: datetime) -> RuleResult | None:
    rule = RULES.get(plan.issue)
    return rule(plan.facts, now) if rule else None


# ---------- filing packet ----------

COMPLAINTS = {   # 311 request type, email subject. Deposits are a private dispute, so there is no city complaint.
    "heat": ("No heat", "No heat"), "bed_bugs": ("Bed bugs in a rental unit", "Bed bugs"), "repairs": ("Building violation", "Repairs not made")}
EVIDENCE = {
    "heat": ["Photo of a thermometer in the room, with the time showing", "A log: date, time and temperature, morning and night",
             "A dated copy of the letter you sent, and how you sent it", "Your 311 service request number", "Receipts for a space heater or somewhere else to stay"],
    "bed_bugs": ["Photos of the bugs, bites or marks on bedding", "The date you first noticed them",
                 "A dated copy of the letter you sent, and how you sent it", "Your 311 service request number"],
    "repairs": ["Photos or video of the problem, with the date", "Dates you told your landlord, and what they said", "An estimate from a licensed tradesperson",
                "A dated copy of the letter you sent, and how you sent it", "Your 311 service request number"],
    "deposit": ["Your lease and proof you paid the deposit", "Photos of the apartment from the day you moved out", "Proof of your move-out date, like the key return",
                "Any list of deductions your landlord sent", "A dated copy of the letter you sent, and how you sent it"],
}


WORDS = {   # greeting, unknown landlord, subject line word, closing
    "en": ("Dear", "Landlord", "Re", "Sincerely"),
    "es": ("Estimado/a", "propietario/a", "Asunto", "Atentamente"),
    "pl": ("Szanowni Państwo", "", "Dotyczy", "Z poważaniem"),
    "zh": ("尊敬的", "房东", "事由", "此致"),
}
SUBJECTS = {
    "heat": {"en": "Written notice: no heat", "es": "Aviso por escrito: falta de calefacción", "pl": "Pisemne zawiadomienie: brak ogrzewania", "zh": "书面通知：没有暖气"},
    "bed_bugs": {"en": "Written notice: bed bugs", "es": "Aviso por escrito: chinches", "pl": "Pisemne zawiadomienie: pluskwy", "zh": "书面通知：臭虫"},
    "repairs": {"en": "Written notice: repairs needed", "es": "Aviso por escrito: reparaciones", "pl": "Pisemne zawiadomienie: naprawy", "zh": "书面通知：需要维修"},
    "deposit": {"en": "Demand for return of security deposit", "es": "Solicitud de devolución del depósito", "pl": "Wezwanie do zwrotu kaucji", "zh": "要求退还押金"},
}
SEND_TO = {"en": "Please send the payment to", "es": "Envíe el pago a", "pl": "Proszę przesłać płatność na adres", "zh": "请将款项寄至"}
REQUESTS = {   # subject when there is nothing to enforce
    "en": "A question about my apartment", "es": "Una pregunta sobre mi apartamento", "pl": "Pytanie w sprawie mieszkania", "zh": "关于我的公寓"}


def one_line(text: str) -> str:
    return " ".join(text.split())


def subject_for(issue: str, language: str, rule: RuleResult, address: str | None) -> str:
    base = REQUESTS[language] if rule.verdict == "no_violation" else SUBJECTS[issue][language]
    return f"{base}, {one_line(address)}" if address else base


def wrap(body: str, name: str, d: Details, address: str | None, language: str) -> str:
    """Greeting, body, signature. Personal details are added here, not by the model."""
    hello, unknown, _, bye = WORDS[language]
    greeting = f"{hello} {name or unknown}".strip()
    contact = [x for x in (d.tenant_name or "[Your name]", address or "[Your address and unit]", d.tenant_phone, d.tenant_email) if x]
    return f"{greeting},\n\n{body.strip()}\n\n{bye},\n" + "\n".join(contact)


def letter(body: str, issue: str, rule: RuleResult, d: Details, address: str | None, language: str, now: datetime) -> str:
    day = f"{now:%Y-%m-%d}" if language != "en" else f"{now:%B} {now.day}, {now.year}"
    if issue == "deposit":
        body = f"{body.strip()}\n\n{SEND_TO[language]}: {d.forwarding_address or '[your current mailing address]'}"
    to = [x for x in (d.landlord_name or "[Landlord's name]", d.landlord_address) if x]
    return "\n".join([day, "", *to, "", f"{WORDS[language][2]}: {subject_for(issue, language, rule, address)}", "",
                      wrap(body, d.landlord_name, d, address, language)])


def emails(plan: RoutePlan, rule: RuleResult, draft: VerdictDraft, d: Details, address: str | None, language: str,
           city: tuple[str, str] | None) -> list[EmailDraft]:
    """Two drafts with the forms attached. The city address is offered only if it was found on a city page just now."""
    out = [EmailDraft(kind="landlord", to=d.landlord_email, subject=subject_for(plan.issue, language, rule, address), attach="notice",
                      body=wrap(draft.email_landlord, d.landlord_name, d, address, language),
                      note="Also mail or hand-deliver a printed copy to the address in your lease. The ordinance describes notice that way.")]
    if city and plan.issue in COMPLAINTS and rule.verdict != "no_violation":   # the city doesn't handle deposits
        what = COMPLAINTS[plan.issue][1]
        out.append(EmailDraft(kind="city", to=city[0], source_url=city[1], attach="complaint",
                              subject=f"{what} in an occupied apartment" + (f", {one_line(address)}" if address else ""),
                              body=wrap(draft.email_city, "Department of Buildings", d, address, "en"),
                              note="The city opens inspections through 311, not email. File with 311 too. This email puts your paperwork on record."))
    return out


def filing(plan: RoutePlan, rule: RuleResult, address: str | None, d: Details, drafts: list[EmailDraft], forms: list[FormRef]) -> FilingPacket:
    what = {"heat": f"Inside temperature: {rule.actual}. Legal minimum: {rule.required}.",
            "bed_bugs": "Bed bugs found or suspected in my apartment. " + rule.explanation,
            "repairs": f"Needs repair: {one_line(plan.facts.repair_needed or 'see my notice')}. My landlord has not fixed it."}.get(plan.issue, "")
    evidence = EVIDENCE[plan.issue]
    form = [FormField(label="Request type", value=COMPLAINTS[plan.issue][0]),
            FormField(label="Address", value=address or "[your address and unit]"),
            FormField(label="What is happening", value=what),
            FormField(label="Name", value=d.tenant_name or "[your name]"),
            FormField(label="Phone, so the inspector can get in", value=d.tenant_phone or "[your phone number]"),
            FormField(label="Landlord or manager", value=", ".join(x for x in (d.landlord_name, d.landlord_email, d.landlord_address) if x) or "[if you know]"),
            ] if plan.issue in COMPLAINTS else []
    return FilingPacket(
        deliver_notice="Mail or hand-deliver the letter to the address your landlord gave you for notices, usually in your lease. If they never gave one, mail it to their last known address. Email a copy too, and keep one yourself.",
        form_311=form,
        url_311=URL_311, evidence=evidence, emails=drafts, forms=forms,
    )
