"""Load and validate the two hand-curated inputs: programs and project profiles.

Validation fails loudly, naming the program or profile. A watchlist that silently drops a
malformed entry is worse than no watchlist.

Fields this module does not know about are kept as they are, so a user can carry their own
columns (an owner, an internal reference) through to the reports.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

STATUSES = {"open", "rolling", "pending", "unknown", "closed"}
VERIFIED = {"yes", "partly", "no"}
ROLES = {"lead", "partner", "either"}
SCOPES = {"national", "state", "counties"}

PROGRAM_REQUIRED = ["id", "name", "sponsor", "status", "verified", "sources", "geography",
                    "lead_types", "partner_types", "project_types"]
PROFILE_REQUIRED = ["id", "owner", "name", "applicant_types", "role_wanted", "project_types",
                    "state", "counties"]


class DataError(ValueError):
    """An input file breaks the schema."""


def _load(path: Path, key: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    if not isinstance(doc, dict) or not isinstance(doc.get(key), list) or not doc[key]:
        raise DataError(f"{path}: expected a non-empty top-level list '{key}'")
    return doc[key]


def _date(value, where: str) -> dt.date | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise DataError(f"{where}: not an ISO date: {value!r}") from e


def _list_or_none(value, where: str) -> list[str] | None:
    if value is None:
        return None
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise DataError(f"{where}: must be a list of strings or null")
    return value


def _money(value, where: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise DataError(f"{where}: must be a non-negative number or null, got {value!r}")
    return float(value)


def _require(entry: dict, keys: list[str], kind: str) -> str:
    if not isinstance(entry, dict):
        raise DataError(f"{kind} entry is not a mapping: {entry!r}")
    ident = entry.get("id", "<no id>")
    missing = [k for k in keys if k not in entry]
    if missing:
        raise DataError(f"{kind} {ident}: missing {', '.join(missing)}")
    return ident


def _geography(geo, w: str) -> dict:
    if not isinstance(geo, dict) or geo.get("scope") not in SCOPES:
        raise DataError(f"{w}: geography.scope must be one of {sorted(SCOPES)}")
    if geo.get("rural_only") not in (None, True, False):
        raise DataError(f"{w}: geography.rural_only must be true, false or omitted")
    if geo["scope"] == "state":
        states = geo.get("states")
        if not isinstance(states, list) or not states or not all(isinstance(s, str) for s in states):
            raise DataError(f"{w}: state scope needs a non-empty list 'states', e.g. states: [TX]")
    if geo["scope"] == "counties":
        tiers = geo.get("counties")
        if not isinstance(tiers, dict) or not tiers or not all(isinstance(v, list) and v for v in tiers.values()):
            raise DataError(f"{w}: county scope needs a non-empty {{tier: [counties]}} mapping")
        if geo.get("state") is not None and not isinstance(geo["state"], str):
            raise DataError(f"{w}: geography.state must be a state code or omitted")
        seen: dict[str, str] = {}
        for tier, names in tiers.items():
            for n in names:
                if n in seen:
                    raise DataError(f"{w}: county {n} listed in both {seen[n]} and {tier}")
                seen[n] = tier
    return geo


def validate_program(p: dict) -> dict:
    pid = _require(p, PROGRAM_REQUIRED, "program")
    w = f"program {pid}"
    if p["status"] not in STATUSES:
        raise DataError(f"{w}: status {p['status']!r} not in {sorted(STATUSES)}")
    if isinstance(p["verified"], bool):
        raise DataError(f"{w}: verified parsed as a boolean; YAML reads bare yes/no as true/false, so quote it")
    if str(p["verified"]) not in VERIFIED:
        raise DataError(f"{w}: verified {p['verified']!r} not in {sorted(VERIFIED)}")
    out = dict(p)
    out["verified"] = str(p["verified"])
    out["deadline"] = _date(p.get("deadline"), f"{w} deadline")
    out["close_date"] = _date(p.get("close_date"), f"{w} close_date")
    for k in ("award_min", "award_max", "pool"):
        out[k] = _money(p.get(k), f"{w} {k}")
    if out["award_min"] is not None and out["award_max"] is not None and out["award_min"] > out["award_max"]:
        raise DataError(f"{w}: award_min {out['award_min']} exceeds award_max {out['award_max']}")
    for k in ("lead_types", "partner_types", "project_types"):
        out[k] = _list_or_none(p.get(k), f"{w} {k}")
    out["excluded_project_types"] = _list_or_none(p.get("excluded_project_types") or [], f"{w} excluded_project_types")
    out["topics"] = _list_or_none(p.get("topics") or [], f"{w} topics")
    out["geography"] = _geography(p["geography"], w)

    sources = p["sources"]
    if not isinstance(sources, list) or not sources:
        raise DataError(f"{w}: needs at least one source")
    for i, s in enumerate(sources):
        if not isinstance(s, dict) or not s.get("what") or not s.get("date"):
            raise DataError(f"{w}: source {i} needs both 'what' and 'date'")
        _date(s["date"], f"{w} source {i} date")
        if s.get("relay") not in (None, True, False):
            raise DataError(f"{w}: source {i} relay must be true, false or omitted")
        if s.get("cite") is not None and not (isinstance(s["cite"], str) and s["cite"].strip()):
            raise DataError(f"{w}: source {i} cite must be non-empty text or omitted")
        if s.get("url") is not None and not (isinstance(s["url"], str) and s["url"].startswith(("http://", "https://"))):
            raise DataError(f"{w}: source {i} url must start with http:// or https://")
    if p.get("pending") is not None and not isinstance(p["pending"], str):
        raise DataError(f"{w}: pending must be text saying which facts are not yet confirmed")
    if out["verified"] == "partly" and not (p.get("pending") or "").strip():
        raise DataError(f"{w}: verified is 'partly', so 'pending' must say which facts are not yet confirmed")
    if out["verified"] == "yes" and all(s.get("relay") for s in sources):
        raise DataError(f"{w}: marked verified but every source is a relay; cite the sponsor's own document")
    return out


def validate_profile(p: dict) -> dict:
    pid = _require(p, PROFILE_REQUIRED, "profile")
    w = f"profile {pid}"
    if p["role_wanted"] not in ROLES:
        raise DataError(f"{w}: role_wanted {p['role_wanted']!r} not in {sorted(ROLES)}")
    out = dict(p)
    for k in ("applicant_types", "project_types"):
        v = _list_or_none(p[k], f"{w} {k}")
        if not v:
            raise DataError(f"{w}: {k} must be a non-empty list")
        out[k] = v
    if p["state"] is not None and not isinstance(p["state"], str):
        raise DataError(f"{w}: state must be a state code or null")
    out["counties"] = _list_or_none(p["counties"] or [], f"{w} counties")
    out["topics"] = _list_or_none(p.get("topics") or [], f"{w} topics")
    out["ask"] = _money(p.get("ask"), f"{w} ask")
    if p.get("rural_sites") not in (None, True, False):
        raise DataError(f"{w}: rural_sites must be true, false or omitted")
    return out


def unique(entries: list[dict], kind: str) -> None:
    ids = [e["id"] for e in entries]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise DataError(f"duplicate {kind} ids: {', '.join(dupes)}")


def load_programs(*paths: Path) -> list[dict]:
    """Load one or more program files; ids must be unique across all of them."""
    progs = [validate_program(p) for path in paths for p in _load(Path(path), "programs")]
    unique(progs, "program")
    return progs


def load_profiles(*paths: Path) -> list[dict]:
    """Load one or more profile files; ids must be unique across all of them."""
    profs = [validate_profile(p) for path in paths for p in _load(Path(path), "profiles")]
    unique(profs, "profile")
    return profs


def check_vocabulary(programs: list[dict], profiles: list[dict]) -> None:
    """Every applicant type a profile uses must appear somewhere in the programs, so a typo
    ('education_institution') cannot silently make a profile ineligible everywhere."""
    known: set[str] = set()
    for p in programs:
        known |= set(p["lead_types"] or []) | set(p["partner_types"] or [])
    for prof in profiles:
        unknown = set(prof["applicant_types"]) - known
        if unknown:
            raise DataError(f"profile {prof['id']}: applicant types not used by any program: {sorted(unknown)}")
