"""Reports, the command line, the bundled watchlist and the committed example output."""
from __future__ import annotations

import csv
import hashlib
import html
import importlib.util
import re
from pathlib import Path

import pytest
from helpers import TODAY, profile, program

from tx_energy_funding_matcher import load_watchlist, match_all, program_row, watchlist_path, write_html
from tx_energy_funding_matcher.cli import main
from tx_energy_funding_matcher.report import (
    DEFAULT_TITLE,
    geography_plain,
    geography_text,
    page_sources,
    plain,
    plain_text,
)

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- the bundled watchlist
def test_watchlist_ships_with_the_package_and_validates():
    progs = load_watchlist()
    assert watchlist_path().exists() and progs
    for p in progs:
        assert p["sources"] and all(s["date"] for s in p["sources"]), p["id"]


def test_watchlist_holds_facts_only():
    """Users' plans and private notes belong in their own files, never in the shipped list."""
    for p in load_watchlist():
        assert not {"next_action", "owner_chat", "tracker_row", "conflicts"} & set(p), p["id"]
    text = watchlist_path().read_text(encoding="utf-8")
    # Internal phrases, kept as (length, sha256 prefix) so the public test does not spell them out.
    for n, digest in ((3, "8fb9737adc49e515"), (7, "352c00e4c6860a34"), (22, "5e56139857063a12"), (5, "84d28ab6103f8b6a")):
        hits = [i for i in range(len(text) - n + 1)
                if hashlib.sha256(text[i:i + n].encode()).hexdigest()[:16] == digest]
        assert not hits, (n, digest, text[hits[0]:hits[0] + n] if hits else "")


def test_every_source_describes_the_document_not_how_it_was_reached():
    """Relayed sources are off the page but public in the CSV and the YAML."""
    for p in load_watchlist():
        for s in p["sources"]:
            low = " ".join(str(s.get(k) or "") for k in ("what", "cite")).lower()
            for word in ("snippet", "returned 403", "secondary source", "mirror", "timed out", "not opened"):
                assert word not in low, (p["id"], word)


def test_pending_notes_state_what_is_pending_not_how_it_was_researched():
    """Visitors read these notes on the public page: process belongs in sources, not here."""
    for p in load_watchlist():
        text = (p.get("pending") or "").lower()
        for word in ("snippet", "search", "mirror", "did not load", "reportedly", "secondary source"):
            assert word not in text, (p["id"], word)


def test_page_sources_are_citations_not_access_notes():
    """The page cites documents; how we reached them stays in the data and the CSV."""
    for p in load_watchlist():
        shown = page_sources(p)
        assert shown, f"{p['id']}: no source the page can cite"
        for text, url in shown:
            low = text.lower()
            for word in ("snippet", "search result", "mirror", "timed out", "403", "secondary source", "not opened",
                         "no application window"):
                assert word not in low, (p["id"], word, text)
            assert url is None or url.startswith("https://"), (p["id"], url)


def test_relayed_sources_stay_off_the_page_but_in_the_csv():
    prog = program(verified="partly", pending="dates",
                   sources=[{"what": "RFP", "date": "2026-01-01", "cite": "Sponsor, RFP, 2026",
                             "url": "https://example.org/rfp"},
                            {"what": "heard at a conference", "date": "2026-01-02", "relay": True}])
    assert page_sources(prog) == [("Sponsor, RFP, 2026", "https://example.org/rfp")]
    assert "heard at a conference" in program_row(prog)["sources"]


@pytest.mark.parametrize("src, msg", [
    ({"what": "RFP", "date": "2026-01-01", "cite": ""}, "cite must be"),
    ({"what": "RFP", "date": "2026-01-01", "url": "example.org"}, "url must start"),
])
def test_source_cite_and_url_guards(src, msg):
    from tx_energy_funding_matcher import DataError
    with pytest.raises(DataError, match=msg):
        program(sources=[src])


ACCESS_NOTES = re.compile(
    r"\bsnippets?\b|\bsearch(?:ed|es)?\b|\bsearch results?\b|\bmirror\b|\btimed out\b|\b403\b|\breportedly\b"
    r"|\bsecondary sources?\b|\bnot opened\b|\bdid not load\b|\bfound\b|\brelay(?:ed)?\b|\bcolleague",
    re.IGNORECASE)


def _visible_text(page: str) -> str:
    page = re.sub(r"<style>.*?</style>", " ", page, flags=re.DOTALL)
    return html.unescape(re.sub(r"<[^>]+>", " ", page))


def test_no_access_notes_anywhere_visible_on_the_page():
    """Every visible cell, not only pending notes and citations: how facts were researched stays in
    the data and the CSV, never on the page."""
    visible = _visible_text((ROOT / "examples/output/index.html").read_text(encoding="utf-8"))
    hits = sorted({m.group(0) for m in ACCESS_NOTES.finditer(visible)})
    assert not hits, hits


def test_no_access_notes_in_any_watchlist_field_the_page_can_show():
    """The example page shows only some match rows; check every field any page could render."""
    for p in load_watchlist():
        fields = [p["name"], p["sponsor"], p.get("constraints") or "", p.get("pending") or ""]
        fields += [t for t, _ in page_sources(p)]
        for text in fields:
            m = ACCESS_NOTES.search(text)
            assert not m, (p["id"], m and m.group(0), text[:80])


def test_known_domain_case_tepri_tier_and_research_exclusion():
    """A Texas university leading a Tarrant County pilot can lead TEPRI (tier 2); research-only cannot."""
    tepri = next(p for p in load_watchlist() if p["id"] == "tepri-eif-2026")
    pilot = profile(applicant_types=["educational_institution"], project_types=["pilot"], counties=["Tarrant"])
    m = match_all([pilot], [tepri], TODAY)[0]
    assert m.verdict == "can lead" and m.geography.startswith("tier2")
    research = profile(project_types=["research"], counties=["Tarrant"])
    assert match_all([research], [tepri], TODAY)[0].verdict == "ineligible"


# ---------------------------------------------------------------- reports
@pytest.mark.parametrize("geo, text", [
    ({"scope": "national"}, "national"),
    ({"scope": "national", "rural_only": True}, "national (rural only)"),
    ({"scope": "state", "states": ["TX", "OK"]}, "TX, OK"),
    ({"scope": "counties", "state": "TX", "counties": {"a": ["Ellis", "Hill"], "b": ["Wise"]}},
     "TX a: Ellis, Hill; b: Wise"),
])
def test_geography_text(geo, text):
    assert geography_text(program(geography=geo)) == text


def test_program_row_marks_unknown_lists_and_carries_extra_columns():
    r = program_row(program(lead_types=None, award_max=100000, my_ref="R-1"), extra=("my_ref", "absent"))
    assert r["lead_types"] == "not published" and r["project_types"] == "any"
    assert r["award_max"] == "$100,000" and r["my_ref"] == "R-1" and r["absent"] == ""


def test_html_escapes_input_text(tmp_path):
    prog = program(name="<script>alert(1)</script>")
    prof = profile(name="A & B")
    write_html(tmp_path / "i.html", match_all([prof], [prog], TODAY), [prof], [prog], TODAY)
    page = (tmp_path / "i.html").read_text(encoding="utf-8")
    assert "<script>" not in page and "&lt;script&gt;" in page and "A &amp; B" in page


# ---------------------------------------------------------------- command line
def test_cli_on_the_example(tmp_path, capsys):
    assert main(["--profiles", str(ROOT / "examples/profiles.yaml"), "--out", str(tmp_path),
                 "--today", TODAY.isoformat()]) == 0
    rows = read_csv(tmp_path / "matches.csv")
    assert len(rows) == 3 * len(load_watchlist())
    assert {r["verdict"] for r in rows} <= {"can lead", "can partner", "eligibility unknown", "ineligible", "closed"}
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    for p in load_watchlist():
        assert p["name"].split(" (")[0] in page, p["id"]
    assert "city-library-backup: tx-tbpp [can lead]" in capsys.readouterr().out


def test_cli_adds_programs_and_extra_columns(tmp_path):
    extra = tmp_path / "mine.yaml"
    extra.write_text(
        "programs:\n  - id: mine\n    name: Mine\n    sponsor: S\n    status: open\n    verified: 'no'\n"
        "    sources: [{what: notes, date: 2026-12-01, relay: true}]\n    geography: {scope: national}\n"
        "    lead_types: [nonprofit]\n    partner_types: []\n    project_types: null\n    my_ref: R-9\n",
        encoding="utf-8")
    out = tmp_path / "out"
    assert main(["--profiles", str(ROOT / "examples/profiles.yaml"), "--programs", str(extra), "--out", str(out),
                 "--today", TODAY.isoformat(), "--extra-columns", "my_ref"]) == 0
    progs = read_csv(out / "programs.csv")
    assert progs[-1]["id"] == "mine" and progs[-1]["my_ref"] == "R-9"
    assert len(progs) == len(load_watchlist()) + 1

    mine = tmp_path / "p.yaml"
    mine.write_text("profiles:\n  - id: n\n    owner: o\n    name: N\n    applicant_types: [nonprofit]\n"
                    "    role_wanted: lead\n    project_types: [pilot]\n    state: TX\n    counties: []\n",
                    encoding="utf-8")
    only = tmp_path / "only"
    assert main(["--profiles", str(mine), "--programs", str(extra), "--no-watchlist", "--out", str(only)]) == 0
    assert [r["id"] for r in read_csv(only / "programs.csv")] == ["mine"]


def test_cli_reports_bad_input_without_a_traceback(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("profiles:\n  - id: b\n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        main(["--profiles", str(bad), "--out", str(tmp_path)])
    assert e.value.code == 2 and "input error: profile b: missing" in capsys.readouterr().err


def test_cli_refuses_no_programs_at_all(tmp_path):
    with pytest.raises(SystemExit) as e:
        main(["--profiles", str(ROOT / "examples/profiles.yaml"), "--no-watchlist", "--out", str(tmp_path)])
    assert e.value.code == 2


# ---------------------------------------------------------------- the committed example
def test_committed_example_output_is_current(tmp_path):
    """examples/output/ must be exactly what scripts/run_all.py produces (line endings aside)."""
    spec = importlib.util.spec_from_file_location("run_all", ROOT / "scripts/run_all.py")
    run_all = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_all)
    assert main(run_all.args(tmp_path)) == 0
    for name in ("matches.csv", "programs.csv", "index.html"):
        committed = (ROOT / "examples/output" / name).read_text(encoding="utf-8").splitlines()
        fresh = (tmp_path / name).read_text(encoding="utf-8").splitlines()
        assert committed == fresh, f"examples/output/{name} is stale: run python scripts/run_all.py"


# ---------------------------------------------------------------- plain words on the page


def test_plain_words():
    assert plain("energy_audit") == "energy audit" and plain("lmi") == "low- and moderate-income"
    assert plain_text("funds only backup_power, energy_audit") == "funds only backup power, energy audit"


@pytest.mark.parametrize("geo, prof_kw, text", [
    ({"scope": "national"}, {}, "anywhere in the US"),
    ({"scope": "national", "rural_only": True}, {}, "anywhere in the US (rural sites only)"),
    ({"scope": "state", "states": ["TX"]}, {}, "anywhere in Texas"),
    ({"scope": "state", "states": ["TX"]}, {"state": "OK"}, "outside Texas, the only state(s) it covers"),
    ({"scope": "counties", "counties": {"tier1": ["Ellis"], "tier2": ["Tarrant"], "tier3": ["Wise"]}},
     {"counties": ["Tarrant"]}, "Tarrant County: the program's tier 2 (2 of 3 groups it lists)"),
    ({"scope": "counties", "counties": {"all": ["Ellis", "Hill"]}}, {"counties": ["Hill", "Ellis"]},
     "Ellis, Hill Counties"),
    ({"scope": "counties", "counties": {"all": ["Ellis"]}}, {"counties": ["Harris"]},
     "none of the project's counties is covered"),
    ({"scope": "counties", "counties": {"all": ["Ellis"]}}, {"counties": []},
     "the project lists no counties, and this program covers named counties only"),
    ({"scope": "counties", "state": "TX", "counties": {"all": ["Ellis"]}}, {"state": "OH", "counties": ["Ellis"]},
     "outside Texas, the only state this program covers"),
])
def test_geography_plain(geo, prof_kw, text):
    assert geography_plain(profile(**prof_kw), program(geography=geo)) == text


def test_partly_verified_must_say_what_is_pending():
    from tx_energy_funding_matcher import DataError
    with pytest.raises(DataError, match="'pending' must say"):
        program(verified="partly")
    with pytest.raises(DataError, match="pending must be text"):
        program(pending=["dates"])
    assert program(verified="partly", pending="the opening date")["pending"] == "the opening date"


def test_example_page_speaks_plain_words():
    page = (ROOT / "examples/output/index.html").read_text(encoding="utf-8")
    assert f"<title>{DEFAULT_TITLE}</title>" in page and f"<h1>{DEFAULT_TITLE}</h1>" in page
    assert "tx-energy-funding-matcher" not in page  # the site never names a repository that is not public
    visible = re.sub(r"<[^>]+>", " ", page)
    assert not re.search(r"\b[a-z]+_[a-z_]+\b", visible), re.search(r"\b[a-z]+_[a-z_]+\b", visible)
    for code in ("tier1 (", "wants to either", "partly verified", ">Fit<", "Next action"):
        assert code not in page, code
    for p in load_watchlist():
        if p["verified"] == "partly":
            assert html.escape(p["pending"].split(" (")[0][:30]) in page, p["id"]


def test_custom_title_and_next_action_column_when_present(tmp_path):
    prog = program(next_action="call the sponsor")
    prof = profile()
    write_html(tmp_path / "i.html", match_all([prof], [prog], TODAY), [prof], [prog], TODAY, title="Our pipeline")
    page = (tmp_path / "i.html").read_text(encoding="utf-8")
    assert "<h1>Our pipeline</h1>" in page and "<th>Next action</th>" in page and "call the sponsor" in page
