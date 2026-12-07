"""tx-energy-funding-matcher: screen funding programs against project profiles.

Built for Texas energy organizations, and ships with a cited Texas energy funding watchlist.
The rules themselves are general: any program file in the same format works.

Public API (stable within a major version, see CHANGELOG.md):
    load_programs, load_profiles, check_vocabulary, DataError   (schema)
    watchlist_path, load_watchlist                               (the bundled Texas watchlist)
    match, match_all, Match, VERDICTS                            (rules)
    write_csv, write_html, match_row, program_row                (reports)
"""
from tx_energy_funding_matcher.match import VERDICTS, Match, match, match_all
from tx_energy_funding_matcher.report import match_row, program_row, write_csv, write_html
from tx_energy_funding_matcher.schema import DataError, check_vocabulary, load_profiles, load_programs
from tx_energy_funding_matcher.watchlist import load_watchlist, watchlist_path

__version__ = "0.1.0"

__all__ = [
           "VERDICTS",
           "DataError",
           "Match",
           "__version__",
           "check_vocabulary",
           "load_profiles",
           "load_programs",
           "load_watchlist",
           "match",
           "match_all",
           "match_row",
           "program_row",
           "watchlist_path",
           "write_csv",
           "write_html",
]
