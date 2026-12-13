# tx-energy-funding-matcher

**Read the standard first and last:** https://github.com/sear-labs/code-standard (if you have a
local clone, check its branch, then pull). It is pointed at, never copied. Only this project's
Part 11 lives here.

## Part 11: this project

**What it is.** The public tool: a funding screener built for Texas energy organizations, shipping
a cited Texas energy watchlist. The rules are general (any program file works). Archetype **C**
(library, plus a command): real coverage, SemVer, `CHANGELOG.md`, a Python version matrix in CI.
Split from its user per the standard's rule "a library published for strangers: SPLIT".

**Its user is a separate, private repository.** The lab's own use of the tool lives there.
**Nothing from it ever comes into this repository.**

**The four questions (standard Part 2c), answered 2026-12-07:**
1. *Sensitivity:* public by design. Code, sponsor facts with sources, made-up examples.
2. *Actively developed?* Yes, so git.
3. *In a syncing folder?* No; it is kept outside any synced folder.
4. *Devices that edit it:* one.

**Name.** `tx-energy-funding-matcher`, Jones's choice (2026-12-07): Texas energy is who it is built
for, even though it works for anything. GitHub topics: `texas, energy, funding, grants, eligibility`.

**History.** Fresh: first commit `.gitignore` on 2026-12-07. Nothing was copied from another
repository's history, only current code and public watchlist facts
(`tests/test_reports_and_cli.py::test_watchlist_holds_facts_only` guards this).

**Decisions** are in `DECISIONS.md`. The repo was created private, then made **public** on Jones's
word the same day: https://github.com/sear-labs/tx-energy-funding-matcher.

**Rules specific to this project:**
- The watchlist holds sponsor facts only, each with a dated source. Plans, owners, next actions
  and internal references belong in the user's own files.
- Second-hand facts start at `verified: "no"` with `relay: true` sources. Only the sponsor's own
  document makes a "yes"; the schema enforces it.
- Every source, relayed or not, describes the document, not how it was reached. Relays stay off the
  page but are public in the CSV and the YAML.
- No route that runs through a company (a vendor applying as agent) is tracked in the watchlist.
- Updating the watchlist: edit the YAML, move `EXAMPLE_DATE` in `scripts/run_all.py`, rerun it,
  add a CHANGELOG line, run the tests.
- **The live demo** is https://www.erickjonesphd.com/demos/funding-matcher/ (first live 2026-12-07; since
  2026-12-08 from commit 10c17d0). It embeds `examples/output/index.html` unedited, checked by sha256 of the LF file.
  After any regeneration that changes the page, give the site's maintainer the commit and
  `git show HEAD:examples/output/index.html | sha256sum` (the LF hash, not the CRLF working copy).
  Nothing is published without Jones's own word.
