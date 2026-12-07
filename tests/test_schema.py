"""Every guard in schema.py, each with an input that must be refused."""
from __future__ import annotations

import pytest
import yaml
from helpers import profile, program

from tx_energy_funding_matcher import DataError, check_vocabulary, load_profiles, load_programs


def write(tmp_path, name, doc):
    path = tmp_path / name
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    return path


@pytest.mark.parametrize("kw, msg", [
    ({"status": "maybe"}, "status"),
    ({"verified": True}, "parsed as a boolean"),
    ({"verified": "probably"}, "verified"),
    ({"award_min": 10, "award_max": 5}, "exceeds award_max"),
    ({"award_max": -1}, "non-negative"),
    ({"pool": True}, "non-negative"),
    ({"deadline": "next week"}, "not an ISO date"),
    ({"lead_types": "nonprofit"}, "list of strings"),
    ({"geography": {"scope": "galaxy"}}, "geography.scope"),
    ({"geography": "national"}, "geography.scope"),
    ({"geography": {"scope": "national", "rural_only": "yes"}}, "rural_only"),
    ({"geography": {"scope": "state"}}, "states"),
    ({"geography": {"scope": "state", "states": []}}, "states"),
    ({"geography": {"scope": "counties"}}, "tier"),
    ({"geography": {"scope": "counties", "counties": {"a": []}}}, "tier"),
    ({"geography": {"scope": "counties", "state": 5, "counties": {"a": ["X"]}}}, "geography.state"),
    ({"geography": {"scope": "counties", "counties": {"a": ["Ellis"], "b": ["Ellis"]}}}, "listed in both"),
    ({"sources": []}, "at least one source"),
    ({"sources": [{"what": "RFP"}]}, "both 'what' and 'date'"),
    ({"sources": [{"what": "RFP", "date": "soon"}]}, "not an ISO date"),
    ({"sources": [{"what": "RFP", "date": "2026-01-01", "relay": "y"}]}, "relay must be"),
    ({"sources": [{"what": "chat", "date": "2026-01-01", "relay": True}]}, "every source is a relay"),
])
def test_program_guards(kw, msg):
    with pytest.raises(DataError, match=msg):
        program(**kw)


def test_verified_yes_with_one_sponsor_source_among_relays_is_fine():
    p = program(sources=[{"what": "notes", "date": "2026-01-01", "relay": True},
                         {"what": "RFP", "date": "2026-01-02"}])
    assert p["verified"] == "yes"


def test_unverified_program_may_rest_on_relays_only():
    assert program(verified="no", sources=[{"what": "notes", "date": "2026-01-01", "relay": True}])


def test_missing_required_field_names_it():
    with pytest.raises(DataError, match="missing sponsor"):
        from tx_energy_funding_matcher.schema import validate_program
        validate_program({"id": "a", "name": "A"} | {k: None for k in ("status", "verified", "sources",
                         "geography", "lead_types", "partner_types", "project_types")})


def test_entry_that_is_not_a_mapping_is_refused(tmp_path):
    with pytest.raises(DataError, match="not a mapping"):
        load_programs(write(tmp_path, "p.yaml", {"programs": ["just a string"]}))


def test_dates_are_parsed():
    p = program(deadline="2027-01-31", close_date=None)
    assert p["deadline"].isoformat() == "2027-01-31"


def test_unknown_fields_are_kept():
    assert program(my_ref="R-12")["my_ref"] == "R-12"


@pytest.mark.parametrize("kw, msg", [
    ({"role_wanted": "boss"}, "role_wanted"),
    ({"applicant_types": []}, "non-empty"),
    ({"project_types": None}, "list of strings or null|non-empty"),
    ({"state": 48}, "state must be"),
    ({"ask": "lots"}, "non-negative"),
    ({"rural_sites": "maybe"}, "rural_sites"),
    ({"counties": "Tarrant"}, "list of strings"),
])
def test_profile_guards(kw, msg):
    with pytest.raises(DataError, match=msg):
        profile(**kw)


def test_profile_without_state_or_counties_is_allowed():
    p = profile(state=None, counties=None)
    assert p["state"] is None and p["counties"] == []


def test_file_must_hold_a_nonempty_list(tmp_path):
    with pytest.raises(DataError, match="non-empty top-level list 'programs'"):
        load_programs(write(tmp_path, "p.yaml", {"programs": []}))
    with pytest.raises(DataError, match="non-empty top-level list 'profiles'"):
        load_profiles(write(tmp_path, "q.yaml", {"something": 1}))


def test_ids_must_be_unique_across_files(tmp_path):
    entry = {"id": "dup", "name": "D", "sponsor": "S", "status": "open", "verified": "no",
             "sources": [{"what": "w", "date": "2026-01-01"}], "geography": {"scope": "national"},
             "lead_types": None, "partner_types": None, "project_types": None}
    a = write(tmp_path, "a.yaml", {"programs": [entry]})
    b = write(tmp_path, "b.yaml", {"programs": [entry]})
    assert len(load_programs(a)) == 1
    with pytest.raises(DataError, match="duplicate program ids: dup"):
        load_programs(a, b)


def test_vocabulary_typo_is_caught():
    with pytest.raises(DataError, match="not used by any program"):
        check_vocabulary([program()], [profile(applicant_types=["education_institution"])])
    check_vocabulary([program()], [profile()])
