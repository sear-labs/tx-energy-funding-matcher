"""The Texas energy funding watchlist that ships with the package."""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from tx_energy_funding_matcher.schema import load_programs

FILENAME = "texas_energy_programs.yaml"


def watchlist_path() -> Path:
    """Path of the bundled watchlist file (to read it, copy it, or pass it to load_programs)."""
    return Path(str(files("tx_energy_funding_matcher") / "data" / FILENAME))


def load_watchlist() -> list[dict]:
    """The bundled Texas energy programs, validated."""
    return load_programs(watchlist_path())
