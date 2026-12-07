"""Command line: screen your projects against the Texas energy watchlist (and any programs you add).

    tx-energy-funding-matcher --profiles my_projects.yaml --out output/
    tx-energy-funding-matcher --profiles p.yaml --programs my_programs.yaml --out output/
    tx-energy-funding-matcher --profiles p.yaml --programs mine.yaml --no-watchlist --out output/
    ... --today 2026-12-07              screen as of a date (reproduce an old run)
    ... --extra-columns owner,my_ref    carry fields of your own into the CSVs

Writes matches.csv, programs.csv and index.html into --out.
"""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

from tx_energy_funding_matcher.match import match_all
from tx_energy_funding_matcher.report import (
    DEFAULT_TITLE,
    MATCH_COLUMNS,
    PROGRAM_COLUMNS,
    match_row,
    program_row,
    write_csv,
    write_html,
)
from tx_energy_funding_matcher.schema import DataError, check_vocabulary, load_profiles, load_programs
from tx_energy_funding_matcher.watchlist import watchlist_path


def run(programs: list[dict], profiles: list[dict], out: Path, today: dt.date,
        extra: tuple[str, ...] = (), title: str = DEFAULT_TITLE) -> list:
    """Match every profile against every program and write the three reports. Returns the matches."""
    check_vocabulary(programs, profiles)
    matches = match_all(profiles, programs, today)
    by_id = {p["id"]: p for p in programs}
    write_csv(out / "matches.csv", MATCH_COLUMNS + list(extra), [match_row(m, by_id, extra) for m in matches])
    write_csv(out / "programs.csv", PROGRAM_COLUMNS + list(extra), [program_row(p, extra) for p in programs])
    write_html(out / "index.html", matches, profiles, programs, today, title)
    return matches


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tx-energy-funding-matcher", description=__doc__.splitlines()[0])
    ap.add_argument("--profiles", nargs="+", required=True, help="one or more profile YAML files")
    ap.add_argument("--programs", nargs="*", default=[], help="program YAML files to add to the watchlist")
    ap.add_argument("--no-watchlist", action="store_true", help="leave out the bundled Texas watchlist")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--today", help="ISO date to screen as of (default: today)")
    ap.add_argument("--title", default=DEFAULT_TITLE, help="heading of the web page")
    ap.add_argument("--extra-columns", default="", help="comma-separated fields of your own to add to the CSVs")
    args = ap.parse_args(argv)

    files = ([] if args.no_watchlist else [watchlist_path()]) + list(args.programs)
    if not files:
        ap.error("no programs: --no-watchlist needs at least one --programs file")
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    extra = tuple(c.strip() for c in args.extra_columns.split(",") if c.strip())
    try:
        programs = load_programs(*files)
        profiles = load_profiles(*args.profiles)
        matches = run(programs, profiles, Path(args.out), today, extra, args.title)
    except DataError as e:
        ap.exit(2, f"tx-energy-funding-matcher: input error: {e}\n")
    print(f"{today}: {len(programs)} programs x {len(profiles)} profiles -> {Path(args.out) / 'index.html'}")
    for prof in profiles:
        live = [m for m in matches if m.profile_id == prof["id"] and m.relevant]
        print(f"  {prof['id']}: " + (", ".join(f"{m.program_id} [{m.verdict}]" for m in live) or "none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
