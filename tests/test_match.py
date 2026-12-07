"""The matching rules, one behaviour per test."""
from __future__ import annotations

import datetime as dt

import pytest
from helpers import TODAY, profile, program

from tx_energy_funding_matcher import match, match_all
from tx_energy_funding_matcher.match import timing


# ---------------------------------------------------------------- timing
@pytest.mark.parametrize("kw, expected", [
    ({"status": "closed"}, "closed"),
    ({"deadline": dt.date(2026, 12, 6)}, "closed"),
    ({"status": "rolling", "close_date": dt.date(2026, 1, 1)}, "closed"),
    ({"status": "pending"}, "not open yet"),
    ({"status": "unknown"}, "window unconfirmed"),
    ({"status": "rolling"}, "rolling, no end date"),
    ({"status": "rolling", "close_date": dt.date(2027, 3, 1)}, "rolling until 2027-03-01"),
    ({"deadline": dt.date(2027, 1, 31)}, "open, due 2027-01-31"),
    ({}, "open, no due date"),
])
def test_timing(kw, expected):
    assert timing(program(**kw), TODAY)[0] == expected


def test_deadline_today_is_still_open():
    m = match(profile(), program(deadline=TODAY), TODAY)
    assert m.verdict == "can lead" and m.days_left == 0


def test_closed_program_reports_only_closed():
    m = match(profile(), program(status="closed"), TODAY)
    assert m.verdict == "closed" and m.reasons == ["program closed"] and not m.relevant


# ---------------------------------------------------------------- project type
def test_project_made_only_of_excluded_work_is_ineligible():
    m = match(profile(project_types=["research"]), program(excluded_project_types=["research"]), TODAY)
    assert m.verdict == "ineligible" and "excludes research" in m.reasons[0]


def test_mixed_project_survives_exclusion_with_a_warning():
    m = match(profile(project_types=["implementation", "evaluation"]),
              program(excluded_project_types=["evaluation"]), TODAY)
    assert m.verdict == "can lead" and any("evaluation part" in w for w in m.warnings)


def test_restricted_project_types_must_overlap():
    assert match(profile(), program(project_types=["backup_power"]), TODAY).verdict == "ineligible"
    assert match(profile(project_types=["backup_power"]), program(project_types=["backup_power"]),
                 TODAY).verdict == "can lead"


# ---------------------------------------------------------------- geography
def test_state_scope():
    prog = program(geography={"scope": "state", "states": ["TX", "OK"]})
    m = match(profile(state="OK"), prog, TODAY)
    assert m.verdict == "can lead" and m.geography == "state (OK)"
    m = match(profile(state="LA"), prog, TODAY)
    assert m.verdict == "ineligible" and "outside TX, OK" in m.reasons[0]


def test_county_scope_and_tiers():
    prog = program(geography={"scope": "counties", "counties": {"tier1": ["Ellis"], "tier2": ["Tarrant"]}})
    assert match(profile(counties=["Tarrant"]), prog, TODAY).geography == "tier2 (Tarrant)"
    assert match(profile(counties=["Harris"]), prog, TODAY).verdict == "ineligible"
    assert match(profile(counties=[]), prog, TODAY).geography == "project has no counties"


def test_county_scope_tied_to_a_state():
    """Same county name in another state must not match."""
    prog = program(geography={"scope": "counties", "state": "TX", "counties": {"all": ["Washington"]}})
    assert match(profile(state="TX", counties=["Washington"]), prog, TODAY).verdict == "can lead"
    m = match(profile(state="OH", counties=["Washington"]), prog, TODAY)
    assert m.verdict == "ineligible" and m.geography == "outside TX"


def test_best_tier_wins_for_a_multi_county_project():
    prog = program(geography={"scope": "counties", "counties": {"tier1": ["Ellis"], "tier2": ["Tarrant"]}})
    m = match(profile(counties=["Tarrant", "Ellis"]), prog, TODAY)
    assert m.geography == "tier1 (Ellis)" and m.geo_rank == 0


def test_tier_rank_follows_the_programs_own_order_and_names():
    """Tier names are free text; the order they are listed in is the ranking."""
    near = program(id="near", geography={"scope": "counties", "counties": {"priority": ["Ellis"], "other": ["Hill"]}})
    far = program(id="far", geography={"scope": "counties", "counties": {"priority": ["Hill"], "other": ["Ellis"]}})
    rows = match_all([profile(counties=["Ellis"])], [far, near], TODAY)
    assert [m.program_id for m in rows] == ["near", "far"]


def test_rural_only():
    prog = program(geography={"scope": "national", "rural_only": True})
    assert match(profile(rural_sites=False), prog, TODAY).verdict == "ineligible"
    assert match(profile(rural_sites=True), prog, TODAY).warnings == []
    m = match(profile(), prog, TODAY)
    assert m.verdict == "can lead" and any("rural" in w for w in m.warnings)


# ---------------------------------------------------------------- role
LEAD, PARTNER = ["educational_institution"], ["for_profit"]
ME = ["educational_institution"]


@pytest.mark.parametrize("want, lead, partner, verdict", [
    ("lead", ME, [], "can lead"),
    ("lead", None, [], "eligibility unknown"),
    ("lead", [], ME, "can partner"),
    ("lead", [], None, "eligibility unknown"),
    ("lead", [], [], "ineligible"),
    ("partner", [], ME, "can partner"),
    ("partner", ME, [], "can partner"),
    ("partner", [], None, "eligibility unknown"),
    ("partner", [], [], "ineligible"),
    ("either", ME, [], "can lead"),
    ("either", [], ME, "can partner"),
    ("either", None, [], "eligibility unknown"),
    ("either", [], None, "eligibility unknown"),
    ("either", [], [], "ineligible"),
])
def test_role_table(want, lead, partner, verdict):
    m = match(profile(role_wanted=want), program(lead_types=lead, partner_types=partner), TODAY)
    assert m.verdict == verdict


def test_unknown_lead_rules_never_count_as_yes():
    m = match(profile(), program(lead_types=None), TODAY)
    assert m.verdict == "eligibility unknown" and m.verdict != "can lead"


def test_partner_only_explains_why():
    m = match(profile(applicant_types=["for_profit"]), program(lead_types=["nonprofit"]), TODAY)
    assert m.verdict == "can partner" and "may partner but not lead" in m.reasons


# ---------------------------------------------------------------- warnings and relevance
def test_warnings_do_not_change_the_verdict():
    m = match(profile(ask=500000), program(award_min=25000, award_max=250000, verified="partly", pending="dates",
                                           conflicts="board seat"), TODAY)
    assert m.verdict == "can lead"
    assert m.warnings == ["some facts not yet confirmed with the sponsor", "conflict of interest to resolve",
                          "ask $500,000 outside award range"]


def test_unverified_and_low_ask_warnings():
    m = match(profile(ask=1000), program(verified="no", award_min=25000,
                                         sources=[{"what": "n", "date": "2026-01-01", "relay": True}]), TODAY)
    assert "facts not confirmed with the sponsor" in m.warnings and any("outside award range" in w for w in m.warnings)


def test_off_topic_programs_are_not_relevant():
    prog = program(topics=["critical_minerals"])
    assert not match(profile(topics=["efficiency"]), prog, TODAY).relevant
    assert match(profile(topics=["critical_minerals"]), prog, TODAY).relevant


def test_match_all_sorts_relevant_first_then_verdict_then_fit_then_deadline():
    progs = [
        program(id="off_topic", topics=["zzz"]),
        program(id="partner", lead_types=[], partner_types=ME),
        program(id="lead_late", deadline=dt.date(2027, 6, 1)),
        program(id="lead_soon", deadline=dt.date(2027, 1, 1)),
        program(id="lead_better_fit", topics=["t", "u"], deadline=dt.date(2027, 6, 1)),
    ]
    rows = match_all([profile(topics=["t", "u"])], progs, TODAY)
    assert [m.program_id for m in rows] == ["lead_better_fit", "lead_soon", "lead_late", "partner", "off_topic"]
