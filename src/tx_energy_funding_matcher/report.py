"""Write the match table (CSV), the program table (CSV) and a static HTML page.

The page is precomputed: it runs nothing in the browser and needs no network.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import re
from pathlib import Path

from tx_energy_funding_matcher.match import Match, geography

MATCH_COLUMNS = ["profile", "program", "verdict", "relevant", "timing", "days_left", "geography", "fit",
                 "reasons", "warnings", "verified", "next_action"]
PROGRAM_COLUMNS = ["id", "name", "sponsor", "status", "deadline", "close_date", "award_min", "award_max",
                   "pool", "lead_types", "partner_types", "project_types", "excluded_project_types",
                   "geography", "constraints", "conflicts", "verified", "pending", "sources", "next_action", "notes"]


def _money(x: float | None) -> str:
    return "" if x is None else f"${x:,.0f}"


def _join(x) -> str:
    if x is None:
        return "not published"
    return ", ".join(str(i) for i in x)


def _extra(p: dict, extra: tuple[str, ...]) -> dict:
    """User-defined fields carried through as extra columns; absent ones are blank."""
    return {k: "" if p.get(k) is None else p[k] for k in extra}


def geography_text(p: dict) -> str:
    g = p["geography"]
    rural = " (rural only)" if g.get("rural_only") else ""
    if g["scope"] == "national":
        return "national" + rural
    if g["scope"] == "state":
        return ", ".join(g["states"]) + rural
    where = f"{g['state']} " if g.get("state") else ""
    return where + "; ".join(f"{t}: {', '.join(n)}" for t, n in g["counties"].items()) + rural


def program_row(p: dict, extra: tuple[str, ...] = ()) -> dict:
    return {
        "id": p["id"], "name": p["name"], "sponsor": p["sponsor"], "status": p["status"],
        "deadline": p["deadline"] or "", "close_date": p["close_date"] or "",
        "award_min": _money(p["award_min"]), "award_max": _money(p["award_max"]), "pool": _money(p["pool"]),
        "lead_types": _join(p["lead_types"]), "partner_types": _join(p["partner_types"]),
        "project_types": "any" if p["project_types"] is None else _join(p["project_types"]),
        "excluded_project_types": _join(p["excluded_project_types"]),
        "geography": geography_text(p), "constraints": p.get("constraints") or "",
        "conflicts": p.get("conflicts") or "", "verified": p["verified"], "pending": p.get("pending") or "",
        "sources": " | ".join(f"{s['what']} ({s['date']})" for s in p["sources"]),
        "next_action": p.get("next_action") or "", "notes": p.get("notes") or "",
    } | _extra(p, extra)


def match_row(m: Match, programs: dict[str, dict], extra: tuple[str, ...] = ()) -> dict:
    p = programs[m.program_id]
    return {
        "profile": m.profile_id, "program": m.program_id, "verdict": m.verdict, "relevant": m.relevant, "timing": m.timing,
        "days_left": "" if m.days_left is None else m.days_left, "geography": m.geography, "fit": m.fit,
        "reasons": "; ".join(m.reasons), "warnings": "; ".join(m.warnings), "verified": p["verified"],
        "next_action": p.get("next_action") or "",
    } | _extra(p, extra)


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


CSS = """
body{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#1b1b1b;max-width:1200px}
h1{font-size:22px;margin-bottom:4px} h2{font-size:17px;margin-top:28px;border-bottom:1px solid #ccc}
.note{color:#555;font-size:13px} table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
th,td{border:1px solid #ddd;padding:5px 7px;text-align:left;vertical-align:top} th{background:#f2f4f7}
.v{font-weight:600;white-space:nowrap;padding:2px 6px;border-radius:4px}
.lead{background:#d7f0dd}.partner{background:#dde9f7}.unknown{background:#fff1c9}
.ineligible{background:#eee;color:#666}.closed{background:#eee;color:#999}
.warn{color:#8a4b00} details{margin-top:6px} ul.pending{font-size:13px;color:#333}
"""
VCLASS = {"can lead": "lead", "can partner": "partner", "eligibility unknown": "unknown",
          "ineligible": "ineligible", "closed": "closed"}
DEFAULT_TITLE = "Texas energy funding matcher"

# Codes whose plain form is not just the code with spaces. Everything else: underscores become spaces.
PLAIN = {"lmi": "low- and moderate-income", "hard_to_reach": "hard-to-reach"}
ROLE_PLAIN = {"lead": "wants to lead", "partner": "wants to partner", "either": "would lead or partner"}
VERIFIED_PLAIN = {"yes": "confirmed", "partly": "some facts pending", "no": "not yet confirmed"}


STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
    "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico",
}


def state_name(code: str | None) -> str:
    return STATE_NAMES.get(code or "", code or "")


def plain(code: str) -> str:
    """A vocabulary code in plain words: 'energy_audit' -> 'energy audit', 'lmi' -> 'low- and moderate-income'."""
    return PLAIN.get(code, code.replace("_", " "))


def plain_list(codes) -> str:
    if codes is None:
        return "not published"
    return ", ".join(plain(c) for c in codes) or "none"


def plain_text(text: str) -> str:
    """Reasons and warnings are built from codes; show them in plain words."""
    return re.sub(r"\b[a-z]+(?:_[a-z]+)+\b", lambda mt: plain(mt.group(0)), text)


def _tier_words(name: str) -> str:
    return re.sub(r"(?<=[A-Za-z])(?=\d)", " ", name).replace("_", " ")


def geography_plain(profile: dict, program: dict) -> str:
    """Where the match stands, in words: which counties, and which of the program's tiers they fall in."""
    ok, label, rank = geography(profile, program)
    geo = program["geography"]
    rural = " (rural sites only)" if geo.get("rural_only") else ""
    if geo["scope"] == "national":
        return "anywhere in the US" + rural
    if geo["scope"] == "state":
        where = ", ".join(state_name(c) for c in geo["states"])
        return (f"anywhere in {where}" if ok else f"outside {where}, the only state(s) it covers") + rural
    if not ok:
        return {"project has no counties": "the project lists no counties, and this program covers named counties only",
                "no eligible county": "none of the project's counties is covered"}.get(
            label, f"outside {state_name(geo.get('state'))}, the only state this program covers") + rural
    tiers = list(geo["counties"].items())
    tier, names = tiers[rank]
    hit = sorted(set(profile["counties"]) & set(names))
    counties = f"{', '.join(hit)} {'County' if len(hit) == 1 else 'Counties'}"
    if len(tiers) == 1:
        return counties + rural
    return f"{counties}: the program's {_tier_words(tier)} ({rank + 1} of {len(tiers)} groups it lists){rural}"


def page_sources(p: dict) -> list[tuple[str, str | None]]:
    """The citations shown on the page: (text, url). A source's `cite` if it has one, else its `what`;
    relayed sources are left off (they are second-hand, and what they support is listed as pending)."""
    return [(s.get("cite") or s["what"], s.get("url")) for s in p["sources"] if not s.get("relay")]


def _sources_html(p: dict) -> str:
    e = html.escape
    return "<br>".join(f"{e(t)} <a href='{e(u, quote=True)}'>link</a>" if u else e(t) for t, u in page_sources(p))


def _shared(profile: dict, program: dict) -> str:
    return ", ".join(plain(t) for t in sorted(set(profile["topics"]) & set(program["topics"]))) or "none"


def _table(rows: list[Match], programs: dict[str, dict], profile: dict) -> str:
    e = html.escape
    show_next = any(programs[m.program_id].get("next_action") for m in rows)
    head = ("<table><tr><th>Verdict</th><th>Program</th><th>Timing</th><th>Award</th><th>Where</th>"
            "<th>Topics in common</th><th>Why / warnings</th><th>Facts</th>"
            + ("<th>Next action</th>" if show_next else "") + "</tr>")
    out = [head]
    for m in rows:
        p = programs[m.program_id]
        award = " - ".join(x for x in (_money(p["award_min"]), _money(p["award_max"])) if x) or "not set"
        why = "<br>".join(e(plain_text(r)) for r in m.reasons)
        warn = "<br>".join(f"<span class='warn'>{e(plain_text(w))}</span>" for w in m.warnings)
        out.append(
            f"<tr><td><span class='v {VCLASS[m.verdict]}'>{e(m.verdict)}</span></td>"
            f"<td>{e(p['name'])}<br><span class='note'>{e(p['sponsor'])}</span></td>"
            f"<td>{e(m.timing)}</td><td>{e(award)}</td><td>{e(geography_plain(profile, p))}</td>"
            f"<td>{e(_shared(profile, p))}</td>"
            f"<td>{why}{'<br>' if why and warn else ''}{warn}</td><td>{e(VERIFIED_PLAIN[p['verified']])}</td>"
            + (f"<td>{e(p.get('next_action') or '')}</td>" if show_next else "") + "</tr>")
    out.append("</table>")
    return "".join(out)


def write_html(path: Path, matches: list[Match], profiles: list[dict], programs: list[dict],
               today: dt.date, title: str = DEFAULT_TITLE) -> None:
    e = html.escape
    by_id = {p["id"]: p for p in programs}
    parts = [(f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{e(title)}</title>"
              f"<style>{CSS}</style></head><body><h1>{e(title)}</h1>"
              f"<p class='note'>Facts as of {today.strftime('%d %B %Y').lstrip('0')}. {len(programs)} programs, "
              f"{len(profiles)} projects. A screening aid: confirm eligibility and dates with the sponsor "
              "before acting.</p>"
              "<p class='note'><b>Verdicts.</b> <i>can lead</i>: the project's organization may apply as lead. "
              "<i>can partner</i>: it may join another applicant. <i>eligibility unknown</i>: the sponsor has "
              "not said who may apply. <i>ineligible</i> and <i>closed</i> are folded away under each project. "
              "A program counts as a lead only if it shares a topic with the project.</p>"
              "<p class='note'><b>Facts.</b> <i>confirmed</i>: checked against the sponsor's own documents. "
              "<i>some facts pending</i>: the eligibility rules were checked against the sponsor's documents; "
              "the facts listed below are not yet confirmed. <i>not yet confirmed</i>: second-hand only.</p>")]
    pending = [p for p in programs if p["verified"] != "yes"]
    if pending:
        parts.append("<ul class='pending'>" + "".join(
            f"<li><b>{e(p['name'])}</b>: {e(p.get('pending') or 'all facts are second-hand')}</li>"
            for p in pending) + "</ul>")
    for prof in profiles:
        rows = [m for m in matches if m.profile_id == prof["id"]]
        live = [m for m in rows if m.relevant]
        dead = [m for m in rows if not m.relevant]
        where = (f"{', '.join(prof['counties'])} {'County' if len(prof['counties']) == 1 else 'Counties'}"
                 if prof["counties"] else (state_name(prof["state"]) or "no fixed location"))
        parts.append(f"<h2>{e(prof['name'])}</h2><p class='note'>{e(prof['owner'])} &middot; "
                     f"{e(ROLE_PLAIN[prof['role_wanted']])} &middot; {e(plain_list(prof['project_types']))} "
                     f"&middot; {e(where)}</p>")
        parts.append(_table(live, by_id, prof) if live else "<p class='note'>No eligible or possible programs.</p>")
        if dead:
            parts.append(f"<details><summary>{len(dead)} off-topic, ineligible or closed</summary>"
                         f"{_table(dead, by_id, prof)}</details>")
    show_conflicts = any(p.get("conflicts") for p in programs)
    parts.append("<h2>All programs</h2><table><tr><th>Program</th><th>Status</th><th>Who can lead</th>"
                 "<th>Who can partner</th><th>Total funds</th><th>Constraints</th>"
                 + ("<th>Conflicts</th>" if show_conflicts else "") + "<th>Facts</th><th>Sources</th></tr>")
    for p in programs:
        r = program_row(p)
        parts.append(f"<tr><td>{e(r['name'])}</td><td>{e(r['status'])}</td><td>{e(plain_list(p['lead_types']))}</td>"
                     f"<td>{e(plain_list(p['partner_types']))}</td><td>{e(r['pool'])}</td>"
                     f"<td>{e(r['constraints'])}</td>"
                     + (f"<td>{e(r['conflicts'])}</td>" if show_conflicts else "")
                     + f"<td>{e(VERIFIED_PLAIN[p['verified']])}</td><td>{_sources_html(p)}</td></tr>")
    parts.append("</table></body></html>\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8")
