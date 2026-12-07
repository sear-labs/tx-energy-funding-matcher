"""Match one project profile against one funding program.

The rules, in the order they are applied:
  1. Timing: a closed program (status, deadline or rolling close date passed) is 'closed'.
  2. Project type: a project made up only of excluded types, or with no overlap with a
     restricted list, is 'ineligible'. A mixed project survives with a warning.
  3. Geography: the work must fall inside the program's area (national, listed states, or
     named counties in tiers, optionally tied to one state); the tier is reported.
  4. Applicant role: 'can lead' / 'can partner' / 'eligibility unknown' / 'ineligible',
     where an unknown (null) eligibility list never counts as a yes.
Warnings never change the verdict: unverified facts, a conflict of interest, an ask
outside the award range, rural-only programs.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

VERDICTS = ["can lead", "can partner", "eligibility unknown", "ineligible", "closed"]
VERDICT_RANK = {v: i for i, v in enumerate(VERDICTS)}


@dataclass
class Match:
    profile_id: str
    program_id: str
    verdict: str
    timing: str
    days_left: int | None
    geography: str
    fit: int
    geo_rank: int = 0  # position of the matching tier in the program's list; 0 = first/best
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def relevant(self) -> bool:
        """Possible to apply AND on topic. A program nobody has ruled out but that shares no
        topic with the project is noise, not a lead."""
        return self.verdict not in ("ineligible", "closed") and self.fit > 0

    def sort_key(self) -> tuple:
        days = self.days_left if self.days_left is not None else 10**6
        return (not self.relevant, VERDICT_RANK[self.verdict], -self.fit, self.geo_rank, days)


def timing(program: dict, today: dt.date) -> tuple[str, int | None]:
    end = program["deadline"] or program["close_date"]
    days = (end - today).days if end else None
    if program["status"] == "closed" or (days is not None and days < 0):
        return "closed", days
    if program["status"] == "pending":
        return "not open yet", days
    if program["status"] == "unknown":
        return "window unconfirmed", days
    if program["status"] == "rolling":
        return (f"rolling until {end.isoformat()}" if end else "rolling, no end date"), days
    return (f"open, due {end.isoformat()}" if end else "open, no due date"), days


def geography(profile: dict, program: dict) -> tuple[bool, str, int]:
    """(inside the area?, label, tier rank). Tiers rank in the order the program lists them."""
    geo = program["geography"]
    if geo["scope"] == "national":
        return True, "national", 0
    if geo["scope"] == "state":
        states = geo["states"]
        if profile["state"] in states:
            return True, f"state ({profile['state']})", 0
        return False, f"outside {', '.join(states)}", 0
    if geo.get("state") and profile["state"] != geo["state"]:
        return False, f"outside {geo['state']}", 0
    mine = set(profile["counties"])
    if not mine:
        return False, "project has no counties", 0
    for rank, (tier, names) in enumerate(geo["counties"].items()):
        hit = sorted(mine & set(names))
        if hit:
            return True, f"{tier} ({', '.join(hit)})", rank
    return False, "no eligible county", 0


def role(profile: dict, program: dict) -> tuple[str, str | None]:
    mine = set(profile["applicant_types"])
    want = profile["role_wanted"]
    lead = None if program["lead_types"] is None else bool(mine & set(program["lead_types"]))
    partner = None if program["partner_types"] is None else bool(mine & set(program["partner_types"]))
    unknown = "eligibility unknown", "the sponsor has not said who may apply in this role"
    if want == "lead":
        if lead:
            return "can lead", None
        if lead is None:
            return unknown
        if partner:
            return "can partner", "may partner but not lead"
        if partner is None:
            return "eligibility unknown", "may not lead; partner rules not published"
        return "ineligible", "applicant type may not lead or partner"
    if want == "partner":
        if partner or lead:
            return "can partner", None
        if partner is None:
            return unknown
        return "ineligible", "applicant type may not partner"
    # either
    if lead:
        return "can lead", None
    if partner:
        return "can partner", None
    if lead is None or partner is None:
        return unknown
    return "ineligible", "applicant type may not lead or partner"


def match(profile: dict, program: dict, today: dt.date) -> Match:
    t, days = timing(program, today)
    geo_ok, geo_label, geo_rank = geography(profile, program)
    fit = len(set(profile["topics"]) & set(program["topics"]))
    m = Match(profile["id"], program["id"], "closed", t, days, geo_label, fit, geo_rank=geo_rank)

    if program["verified"] != "yes":
        m.warnings.append("some facts not yet confirmed with the sponsor" if program["verified"] == "partly"
                          else "facts not confirmed with the sponsor")
    if program.get("conflicts"):
        m.warnings.append("conflict of interest to resolve")
    rural_block = False
    if program["geography"].get("rural_only"):
        if profile.get("rural_sites") is False:
            rural_block = True
        elif profile.get("rural_sites") is None:
            m.warnings.append("rural sites only; project's sites not marked rural or not")
    ask, lo, hi = profile["ask"], program["award_min"], program["award_max"]
    if ask is not None and ((lo is not None and ask < lo) or (hi is not None and ask > hi)):
        m.warnings.append(f"ask ${ask:,.0f} outside award range")

    if t == "closed":
        m.reasons.append("program closed")
        return m

    blockers = []
    excluded = sorted(set(profile["project_types"]) & set(program["excluded_project_types"]))
    if excluded and len(excluded) == len(set(profile["project_types"])):
        blockers.append(f"excludes {', '.join(excluded)} work")
    elif excluded:  # a mixed project survives, but the excluded part cannot be charged here
        m.warnings.append(f"does not fund the {', '.join(excluded)} part; budget it elsewhere")
    allowed = program["project_types"]
    if allowed is not None and not set(profile["project_types"]) & set(allowed):
        blockers.append(f"funds only {', '.join(allowed)}")
    if not geo_ok:
        blockers.append(f"geography: {geo_label}")
    if rural_block:
        blockers.append("rural sites only; this project's sites are not rural")
    verdict, why = role(profile, program)
    if why:
        (blockers if verdict == "ineligible" else m.reasons).append(why)

    if blockers:
        m.verdict = "ineligible"
        m.reasons = blockers + m.reasons
    else:
        m.verdict = verdict
    return m


def match_all(profiles: list[dict], programs: list[dict], today: dt.date) -> list[Match]:
    out = []
    for prof in profiles:
        rows = [match(prof, prog, today) for prog in programs]
        out.extend(sorted(rows, key=Match.sort_key))
    return out
