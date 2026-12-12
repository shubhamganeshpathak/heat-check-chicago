from datetime import datetime

import pytest

from backend import rules
from backend.city_data import parse_address
from backend.evidence import focus, verify_citations
from backend.models import DraftCitation, Facts, RoutePlan, Source

NOW = datetime(2026, 12, 12, 21, 0, tzinfo=rules.CHICAGO)


def heat(**facts):
    return rules.heat(Facts(**facts), NOW)


@pytest.mark.parametrize("temp,at,day,heating,verdict", [
    (62, "21:00", "2026-12-12", "shared", "violation"),
    (67, "23:00", "2026-12-12", "shared", "no_violation"),
    (67, "22:29", "2026-12-12", "shared", "violation"),
    (67, "22:30", "2026-12-12", "shared", "no_violation"),
    (67, "08:29", "2026-12-12", "shared", "no_violation"),
    (67, "08:30", "2026-12-12", "shared", "violation"),
    (68, "21:00", "2026-12-12", "shared", "no_violation"),
    (65, "14:00", "2026-09-20", "two_pipe", "unclear"),
    (63, "14:00", "2026-09-20", "two_pipe", "violation"),
    (65, "14:00", "2026-12-12", "two_pipe", "violation"),
    (60, "14:00", "2026-12-12", "individual", "unclear"),
    (62, "21:00", "2026-12-12", "unknown", "violation"),
    (60, "14:00", "2026-07-04", "shared", "no_violation"),
    (None, "21:00", "2026-12-12", "shared", "unclear"),
])
def test_heat_verdicts(temp, at, day, heating, verdict):
    assert heat(indoor_temp_f=temp, local_time=at, local_date=day, heating=heating).verdict == verdict


def test_clock_runs_from_written_notice():
    base = dict(indoor_temp_f=62, local_time="21:00", heating="shared")
    assert all(c.due_at is None for c in heat(**base).clock)
    due = [c.due_at.isoformat() for c in heat(**base, notice_sent_at="2026-12-12T18:00").clock]
    assert due == ["2026-12-13T18:00:00-06:00", "2026-12-15T18:00:00-06:00"]


def test_small_owner_occupied_building_gets_no_rlto_remedies():
    r = heat(indoor_temp_f=62, local_time="21:00", heating="shared", owner_occupied_six_or_fewer=True, monthly_rent=1500)
    assert r.verdict == "violation" and r.clock == []
    assert {m.paid_to for m in r.money} == {"city"}


def test_money_uses_the_tenants_rent():
    base = dict(indoor_temp_f=62, local_time="21:00", heating="shared", monthly_rent=1644)
    amounts = lambda r: [m.amount for m in r.money if m.paid_to == "tenant"]
    assert amounts(heat(**base, days_without_service=10)) == [54.8, 54.8]   # no written notice: earlier days don't count
    assert amounts(heat(**base, notice_sent_at="2026-12-02T09:00")) == [548.0, 548.0]


@pytest.mark.parametrize("facts,verdict", [
    ({}, "unclear"),
    ({"notice_sent_at": "2026-12-10T09:00"}, "no_violation"),
    ({"notice_sent_at": "2026-11-20T09:00"}, "unclear"),
    ({"notice_sent_at": "2026-11-20T09:00", "landlord_acted": False}, "violation"),
])
def test_bed_bugs(facts, verdict):
    assert rules.bed_bugs(Facts(**facts), NOW).verdict == verdict


def test_questions_are_never_repeated():
    plan = RoutePlan(issue="heat", reason="", facts=Facts(), missing=[])
    keys = [q.key for q in rules.questions(plan, set())]
    assert keys == ["indoor_temp_f", "heating", "notice", "details"]
    assert rules.questions(plan, set(keys)) == []


def test_only_real_quotes_are_verified():
    s = Source(id="S1", url="https://chicago.gov", title="t", tier="official",
               text="at least **68°F** from 8:30 a.m. to\n10:30 p.m. under [Section](https://x.y/z) rules")
    quotes = ["At least 68°F from 8:30 a.m. to 10:30 p.m. under Section rules.", "at least 70°F from 8:30 a.m. to 10:30 p.m.", "at least 68°F"]
    got = verify_citations([DraftCitation(claim="", quote=q, source_id="S1") for q in quotes], [s])
    assert [c.verified for c in got] == [True, False, False]
    assert verify_citations([DraftCitation(claim="", quote=quotes[0], source_id="S9")], [s]) == []


def test_focus_marks_gaps():
    text = "heat one\n\n" + "x" * 50 + "\n\nheat two"
    assert focus(text, ["heat"], 40) == "heat one\n\n[...]\n\nheat two"


@pytest.mark.parametrize("raw,parsed", [
    ("500 East 33rd Street, Apt 4", ("500", "E", "33RD")),
    ("5110 S Dr Martin L King Jr Dr", ("5110", "S", "DR MARTIN L KING JR")),
    ("1 W x' OR 1=1", ("1", "W", "X OR 1 1")),
    ("my place", None),
])
def test_address(raw, parsed):
    assert parse_address(raw) == parsed


@pytest.mark.parametrize("sent", ["2026-12-11", "2026-12-11T00:00:00"])
def test_unknown_notice_time_never_starts_the_clock_early(sent):
    r = heat(indoor_temp_f=62, local_time="21:00", heating="shared", notice_sent_at=sent)
    assert r.clock[0].due_at.isoformat() == "2026-12-12T23:59:00-06:00"


@pytest.mark.parametrize("facts,verdict,label", [
    ({}, "unclear", "Notice needed"),
    ({"notice_sent_at": "2026-12-08"}, "unclear", "Clock is running"),
    ({"notice_sent_at": "2026-11-27", "landlord_acted": False}, "violation", "Deadline passed"),
    ({"notice_sent_at": "2026-11-28"}, "unclear", "Clock is running"),      # 14 full days end tonight at 11:59pm
    ({"landlord_acted": True}, "no_violation", "Fixed"),
    ({"owner_occupied_six_or_fewer": True}, "unclear", "Ask a hotline"),
])
def test_repairs(facts, verdict, label):
    r = rules.repairs(Facts(**facts), NOW)
    assert (r.verdict, r.label) == (verdict, label)


@pytest.mark.parametrize("rent,limit", [(None, 500), (800, 500), (1644, 822), (400, 400)])
def test_repair_limit_is_the_greater_of_500_or_half_rent(rent, limit):
    assert rules.repairs(Facts(monthly_rent=rent), NOW).money[0].amount == limit


@pytest.mark.parametrize("facts,verdict,label", [
    ({"move_out_date": "2026-10-28", "landlord_acted": False}, "no_violation", "Not due yet"),   # day 45
    ({"move_out_date": "2026-10-27", "landlord_acted": False}, "violation", "Overdue"),          # day 46
    ({"landlord_acted": False}, "unclear", "Not due yet"),
    ({"move_out_date": "2026-10-01", "landlord_acted": True}, "no_violation", "Returned"),
    ({"move_out_date": "2026-10-01", "owner_occupied_six_or_fewer": True}, "unclear", "Ask a hotline"),
])
def test_deposit(facts, verdict, label):
    r = rules.deposit(Facts(**facts), NOW)
    assert (r.verdict, r.label) == (verdict, label)


def test_deposit_penalty_is_two_times():
    r = rules.deposit(Facts(move_out_date="2026-10-01", deposit=1500, landlord_acted=False), NOW)
    assert [m.amount for m in r.money] == [1500, 3000]


def test_required_temperature_always_carries_the_season_dates():
    day, night = (heat(indoor_temp_f=60, local_time=at, heating="shared") for at in ("21:00", "23:00"))
    assert day.required == "68°F (8:30am to 10:30pm, September 15 to June 1)"
    assert night.required == "66°F (10:30pm to 8:30am, September 15 to June 1)"
