# Changelog

Semantic versioning: the public API listed in `src/tx_energy_funding_matcher/__init__.py`, the
command-line options and the input file format do not break within a major version. Watchlist
updates (new programs, corrected facts) are patch releases.

## 0.1.0 (unreleased)

- MIT licence.
- Every source, relayed ones included, describes the document rather than how it was reached; a test
  now checks this across the whole watchlist (2026-12-13).
- Watchlist checked against issuers' own sources (2026-12-08): utility energy-efficiency entry
  confirmed against the current 16 TAC 25.181 (effective 2026-01-01) and Oncor's 2026 manuals, with
  the new hard-to-reach definition; TBPP link fixed (www.txenergyfund.texas.gov); HOMES/HEAR amounts
  in SECO's own words; REAP cites USDA's program page.
- First version: program and profile validation, the matching rules (timing, project type,
  geography by nation, state or county tier, lead vs partner), CSV and static HTML reports,
  and the `tx-energy-funding-matcher` command.
- The web page speaks plain words: no vocabulary codes, counties and tiers spelled out, state names,
  a "Topics in common" column, a key to the verdicts and to what "some facts pending" means, and the
  pending facts listed at the top. Title "Texas energy funding matcher" (`--title` to change it).
  The CSVs keep the codes.
- Sources on the page are citations: each source may carry `cite` (document, issuer, date) and `url`;
  relayed sources stay off the page. The CSV keeps what was read and when in full.
- A program marked `verified: partly` must say in `pending` which facts are not yet confirmed
  (what is pending, in plain words; how it was researched belongs in `sources`).
- Ships the Texas energy watchlist: TEPRI Energy Innovation Fund, Texas Backup Power Package
  Program, HOMES/HEAR rebates, utility efficiency programs under 16 TAC 25.181, USDA REAP EA/REDA.
