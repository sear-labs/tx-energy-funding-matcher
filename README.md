# tx-energy-funding-matcher

A screening tool for **Texas energy organizations** looking for funding: cities and counties,
co-ops, nonprofits, universities, facility owners. You describe your projects in a short file;
the tool checks each one against a watchlist of Texas energy funding programs and tells you, for
every pair, whether you **can lead**, **can partner**, the sponsor has not said (**eligibility
unknown**), you are **ineligible**, or the program is **closed**, and why.

It ships with a cited watchlist of Texas energy programs. The rules are general, so you can add
programs of your own (any field, any state) in the same format.

**It is a screening aid.** Confirm eligibility and dates with the sponsor before you act.

## Use it

```bash
pip install -e ".[dev]"                     # Python 3.12 or 3.13
tx-energy-funding-matcher --profiles examples/profiles.yaml --out output/
```

Open `output/index.html`: the page uses plain words; the CSVs keep the codes for sorting and filtering. Then copy `examples/profiles.yaml`, replace the example projects with
your own, and run it on your copy.

| Option | What it does |
|---|---|
| `--profiles FILE [FILE ...]` | your projects (required) |
| `--programs FILE [FILE ...]` | extra programs to screen alongside the watchlist |
| `--no-watchlist` | screen only your `--programs` files |
| `--out DIR` | where to write `matches.csv`, `programs.csv` and `index.html` (required) |
| `--today YYYY-MM-DD` | screen as of a date, to reproduce an old run |
| `--title TEXT` | heading of the web page (default "Texas energy funding matcher") |
| `--extra-columns a,b` | copy fields of your own (an owner, an internal reference) into the CSVs |

From Python: `load_watchlist()`, `load_programs(...)`, `load_profiles(...)`, `match_all(...)`, and
`write_csv` / `write_html` (see `src/tx_energy_funding_matcher/__init__.py`).

## The watchlist

`src/tx_energy_funding_matcher/data/texas_energy_programs.yaml`, as of 2026-12-07:

| Program | Sponsor | Verified |
|---|---|---|
| Texas Energy Innovation Fund, 2026 cycle | TEPRI | yes |
| Texas Backup Power Package Program (TBPP) | PUCT, Texas Energy Fund | partly |
| HOMES / HEAR home energy rebates | Texas Comptroller (SECO) | partly |
| Utility energy-efficiency programs (16 TAC 25.181) | Oncor and other TDUs | partly |
| USDA REAP Energy Audit and REDA grants | USDA Rural Development | partly |

Every entry cites dated sources. **verified** is checked against the sponsor's own documents:
"partly" means the eligibility rules were checked but some facts (often the opening date or program
size) are still pending; each such entry says which in `pending`, and the page lists them at the top.
Corrections are welcome; cite the sponsor's document.

## How a match is decided

Applied in this order (`src/tx_energy_funding_matcher/match.py`):

1. **Timing.** A closed status, a passed deadline, or a passed rolling close date makes it **closed**.
2. **Project type.** A project made up only of work the program excludes (e.g. research-only), or
   with no overlap with a restricted list, is **ineligible**. A mixed project survives, with a
   warning that the excluded part must be paid for elsewhere.
3. **Geography.** National; listed states; or named counties in tiers, optionally tied to one
   state (so Washington County, Texas is not Washington County, Ohio). Rural-only programs check
   the project's `rural_sites`.
4. **Role.** If the sponsor has not published who may apply (`null`), the answer is **eligibility
   unknown**, never a yes.

Warnings never change the verdict: unverified facts, a conflict-of-interest note, an ask outside
the award range, rural sites not stated.

A match counts as a lead only if you can apply **and** it shares at least one topic with the
project. The rest are folded away under "off-topic, ineligible or closed". Leads sort by verdict,
then topic fit, then county tier (in the order the program lists its tiers), then deadline.

## Writing your files

The field meanings are at the top of `examples/profiles.yaml` (projects) and of the watchlist
file (programs). The tool stops with a message naming the entry if anything is malformed. Two
checks worth knowing:

- An applicant type in a profile that no program uses is refused, so a typo
  (`education_institution`) cannot quietly make a project ineligible everywhere.
- A program marked `verified: "yes"` must cite at least one source that is not `relay: true`;
  one marked `partly` must say in `pending` which facts are not yet confirmed.
  Quote `"yes"` and `"no"`: YAML reads them bare as true and false, and the tool says so.

Fields the tool does not know are kept, so your own columns survive (`--extra-columns`).

## The worked example

`examples/output/` is committed: the example projects screened against the watchlist, as of the
date pinned in `scripts/run_all.py`. Regenerate it with `python scripts/run_all.py`; a test fails
if it is out of date.

## Licence

MIT (see `LICENSE`). Built by the SEAR Lab at the University of Texas at Arlington.

## Develop

```bash
pytest -q                                     # rules, guards, reports, CLI, example output
coverage run -m pytest -q && coverage report  # real coverage: the API is a contract
ruff check .
```

Layout: `src/tx_energy_funding_matcher/` (schema, match, report, cli, watchlist, `data/`),
`examples/`, `scripts/run_all.py`, `tests/`, `CHANGELOG.md`.
