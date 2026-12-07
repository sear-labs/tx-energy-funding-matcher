# Changelog

Semantic versioning: the public API listed in `src/tx_energy_funding_matcher/__init__.py`, the
command-line options and the input file format do not break within a major version. Watchlist
updates (new programs, corrected facts) are patch releases.

## 0.1.0 (unreleased)

- First version: program and profile validation, the matching rules (timing, project type,
  geography by nation, state or county tier, lead vs partner), CSV and static HTML reports,
  and the `tx-energy-funding-matcher` command.
- Ships the Texas energy watchlist: TEPRI Energy Innovation Fund, Texas Backup Power Package
  Program, HOMES/HEAR rebates, utility efficiency programs under 16 TAC 25.181, USDA REAP EA/REDA.
