"""Small builders for synthetic programs and profiles, so each rule test states only what it varies."""
from __future__ import annotations

import datetime as dt

from tx_energy_funding_matcher.schema import validate_profile, validate_program

TODAY = dt.date(2026, 12, 7)


def program(**kw) -> dict:
    p = {"id": "x", "name": "X", "sponsor": "S", "status": "open", "verified": "yes",
         "sources": [{"what": "sponsor RFP", "date": "2026-12-01"}], "geography": {"scope": "national"},
         "lead_types": ["educational_institution"], "partner_types": ["for_profit"], "project_types": None,
         "deadline": None, "close_date": None, "award_min": None, "award_max": None, "topics": ["t"]}
    p.update(kw)
    return validate_program(p)


def profile(**kw) -> dict:
    p = {"id": "p", "owner": "o", "name": "P", "applicant_types": ["educational_institution"],
         "role_wanted": "lead", "project_types": ["implementation"], "state": "TX",
         "counties": ["Tarrant"], "ask": None, "topics": ["t"]}
    p.update(kw)
    return validate_profile(p)
