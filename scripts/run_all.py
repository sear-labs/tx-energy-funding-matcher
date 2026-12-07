"""One command regenerates the worked example's committed output (examples/output/).

    python scripts/run_all.py

It screens examples/profiles.yaml against the bundled watchlist. The date is pinned so the
committed output changes only when the watchlist or the code does; a test fails if
examples/output/ is not what this command produces. Move EXAMPLE_DATE forward when the
watchlist is updated, then rerun.
"""
from __future__ import annotations

from pathlib import Path

from tx_energy_funding_matcher.cli import main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_DATE = "2026-12-07"


def args(out: Path) -> list[str]:
    return ["--profiles", str(ROOT / "examples/profiles.yaml"), "--out", str(out), "--today", EXAMPLE_DATE]


if __name__ == "__main__":
    raise SystemExit(main(args(ROOT / "examples/output")))
