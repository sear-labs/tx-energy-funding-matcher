# tx-energy-funding-matcher

**Read the standard first and last:** https://github.com/sear-labs/code-standard (local clone on
IE-132612: `C:\Users\jonesec\dev\repo\ops\code-standard\CLAUDE.md`; check its branch, then pull).
It is pointed at, never copied. Only this project's Part 11 lives here.

## Part 11: this project

**What it is.** The public tool: a funding screener built for Texas energy organizations, shipping
a cited Texas energy watchlist. The rules are general (any program file works). Archetype **C**
(library, plus a command): real coverage, SemVer, `CHANGELOG.md`, a Python version matrix in CI.
Split from its user per the standard's rule "a library published for strangers: SPLIT".

**Its user is a separate, private repository**, `funding-pipeline` (local:
`C:\Users\jonesec\dev\repo\projects\funding-pipeline`). That repo holds our own use: the North
Texas center's project profiles, Jones's proposal calls, conflict notes, next actions, and the
sync into his master proposal tracker. **None of that ever comes into this repository.**

**Owner.** Built and kept current by the "Proposal Tracker" chat, at Jones's direction
(2026-12-07). The TES and USEF chat supplies and checks the watchlist facts.

**The four questions (standard Part 2c), answered 2026-12-07:**
1. *Sensitivity:* public by design. Code, sponsor facts with sources, made-up examples.
2. *Actively developed?* Yes, so git.
3. *In a syncing folder?* No: `C:\Users\jonesec\dev\repo\projects\`, outside OneDrive.
4. *Devices that edit it:* one (IE-132612).

**Name.** `tx-energy-funding-matcher`, Jones's choice (2026-12-07): Texas energy is who it is built
for, even though it works for anything. GitHub topics: `texas, energy, funding, grants, eligibility`.

**History.** Fresh: first commit `.gitignore` on 2026-12-07. The earlier repository of the same
name (now `funding-pipeline`) has private data in its history; nothing was copied from its git
history, only its current code and the public watchlist facts, which were stripped of internal
notes (`tests/test_reports_and_cli.py::test_watchlist_holds_facts_only` guards this).

**Decided by Jones, 2026-12-07:** MIT licence (copyright line "Erick C. Jones Jr.", as in the lab's
public repos), remote on the **sear-labs** org, and TEPRI on the demo.
The repo was created private, then made **public** on Jones's word the same day ("make the
texas one public"): https://github.com/sear-labs/tx-energy-funding-matcher. Its user,
`funding-pipeline`, stays private and is for our own use.

**Rules specific to this project:**
- The watchlist holds sponsor facts only, each with a dated source. Plans, owners, next actions,
  conflict notes and internal references belong in the user's own files.
- Second-hand facts start at `verified: "no"` with `relay: true` sources. Only the sponsor's own
  document makes a "yes"; the schema enforces it.
- No route that runs through a company (a vendor applying as agent) is tracked in the watchlist.
- Updating the watchlist: edit the YAML, move `EXAMPLE_DATE` in `scripts/run_all.py`, rerun it,
  add a CHANGELOG line, run the tests.
- **The live demo** is https://www.erickjonesphd.com/demos/funding-matcher/ (first live 2026-12-07; since
  2026-12-08 from commit 10c17d0). It embeds `examples/output/index.html` unedited, checked by sha256 of the LF file.
  After any regeneration that changes the page, send the "Website erickjonesphd.com" chat the commit
  and `git show HEAD:examples/output/index.html | sha256sum` (the LF hash, not the CRLF working copy).
  The website chat updates the site; nothing outward without Jones's own word.
