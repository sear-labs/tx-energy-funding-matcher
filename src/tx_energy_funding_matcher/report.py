"""Write the match table (CSV), the program table (CSV) and a static HTML page.

The page is precomputed: it runs nothing in the browser and needs no network.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
from pathlib import Path

from tx_energy_funding_matcher.match import Match

MATCH_COLUMNS = ["profile", "program", "verdict", "relevant", "timing", "days_left", "geography", "fit",
                 "reasons", "warnings", "verified", "next_action"]
PROGRAM_COLUMNS = ["id", "name", "sponsor", "status", "deadline", "close_date", "award_min", "award_max",
                   "pool", "lead_types", "partner_types", "project_types", "excluded_project_types",
                   "geography", "constraints", "conflicts", "verified", "sources", "next_action", "notes"]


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
        "conflicts": p.get("conflicts") or "", "verified": p["verified"],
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
.warn{color:#8a4b00} details{margin-top:6px}
"""
VCLASS = {"can lead": "lead", "can partner": "partner", "eligibility unknown": "unknown",
          "ineligible": "ineligible", "closed": "closed"}


def _table(rows: list[Match], programs: dict[str, dict]) -> str:
    e = html.escape
    out = [("<table><tr><th>Verdict</th><th>Program</th><th>Timing</th><th>Award</th><th>Geography</th>"
           "<th>Fit</th><th>Why / warnings</th><th>Verified</th><th>Next action</th></tr>")]
    for m in rows:
        p = programs[m.program_id]
        award = " - ".join(x for x in (_money(p["award_min"]), _money(p["award_max"])) if x) or "not set"
        why = "<br>".join(e(r) for r in m.reasons)
        warn = "<br>".join(f"<span class='warn'>{e(w)}</span>" for w in m.warnings)
        out.append(
            f"<tr><td><span class='v {VCLASS[m.verdict]}'>{e(m.verdict)}</span></td>"
            f"<td>{e(p['name'])}<br><span class='note'>{e(p['sponsor'])}</span></td>"
            f"<td>{e(m.timing)}</td><td>{e(award)}</td><td>{e(m.geography)}</td><td>{m.fit}</td>"
            f"<td>{why}{'<br>' if why and warn else ''}{warn}</td><td>{e(p['verified'])}</td>"
            f"<td>{e(p.get('next_action') or '')}</td></tr>")
    out.append("</table>")
    return "".join(out)


def write_html(path: Path, matches: list[Match], profiles: list[dict], programs: list[dict],
               today: dt.date) -> None:
    e = html.escape
    by_id = {p["id"]: p for p in programs}
    parts = [(f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>tx-energy-funding-matcher</title>"
             f"<style>{CSS}</style></head><body><h1>tx-energy-funding-matcher</h1>"
             f"<p class='note'>Run date {today.isoformat()}. {len(programs)} programs, {len(profiles)} project "
             "profiles. A screening aid: confirm eligibility and dates with the sponsor before acting. "
             "Rows whose facts are not marked verified come from relayed notes, not the sponsor's documents.</p>")]
    for prof in profiles:
        rows = [m for m in matches if m.profile_id == prof["id"]]
        live = [m for m in rows if m.relevant]
        dead = [m for m in rows if not m.relevant]
        parts.append(f"<h2>{e(prof['name'])}</h2><p class='note'>{e(prof['owner'])} &middot; wants to "
                     f"{e(prof['role_wanted'])} &middot; {e(', '.join(prof['project_types']))} &middot; "
                     f"{e(', '.join(prof['counties']) or 'no county limit')}</p>")
        parts.append(_table(live, by_id) if live else "<p class='note'>No eligible or possible programs.</p>")
        if dead:
            parts.append(f"<details><summary>{len(dead)} off-topic, ineligible or closed</summary>{_table(dead, by_id)}</details>")
    parts.append("<h2>All programs</h2><table><tr><th>Program</th><th>Status</th><th>Who can lead</th>"
                 "<th>Who can partner</th><th>Pool</th><th>Constraints</th><th>Conflicts</th><th>Sources</th></tr>")
    for p in programs:
        r = program_row(p)
        parts.append(f"<tr><td>{e(r['name'])}</td><td>{e(r['status'])}</td><td>{e(r['lead_types'])}</td>"
                     f"<td>{e(r['partner_types'])}</td><td>{e(r['pool'])}</td><td>{e(r['constraints'])}</td>"
                     f"<td>{e(r['conflicts'])}</td><td>{e(r['sources'])}</td></tr>")
    parts.append("</table></body></html>\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8")
