"""NO FILM IS HELD FOR A WORD IN OUR OWN PAPERS (1 Jan 2027; contract.HOUSE_ROWS): a stale line in a paper, a table or a department's record is a warning in the log and a line in the weekly paper.
What a viewer gets, money, rights, safety and a promise still hold a film. No key, no network."""
import datetime as dt

import pytest

from whatifs import contract as CON, core

STALE = "docs/CURRENT/SOME_PAPER.md:7: retired 'old number' (12 films) -> 9 films"


@pytest.fixture(autouse=True)
def as_it_ships(setting): setting("GATE_RECORD_ROWS", core.DEFAULTS["GATE_RECORD_ROWS"][0])


def gate(monkeypatch, *extra, ep="EPH1"):
    from whatifs import truth as TRU
    monkeypatch.setattr(TRU, "issues", lambda root=None, runtime=False: [STALE]); real = next(f for f in CON.FEATURES if f[0] == "docs_current")
    monkeypatch.setattr(CON, "FEATURES", [real, *((i, "script", p, "a promise") for i, p in extra)]); return CON.run("script", {}, ep)


def test_a_stale_line_in_a_paper_holds_no_film_and_is_a_warning(monkeypatch, capsys):
    g = gate(monkeypatch); out = capsys.readouterr().out
    assert g["ok"] and g["failed"] == [] and g["rows"][0]["status"] == CON.NA and g["rows"][0]["evidence"].startswith(CON.RECORD_NOTE) and "retired 'old number'" in out and "docs_current" in out and "no film is held" in out


def test_what_a_viewer_gets_still_holds_beside_it(monkeypatch):
    g = gate(monkeypatch, ("exhibits", lambda ctx: (CON.FAIL, "no source"))); assert not g["ok"] and [f for f, _e in g["failed"]] == ["exhibits"]


def test_the_list_holds_only_papers_and_records():
    ids = {f[0] for f in CON.FEATURES}; assert set(CON.HOUSE_ROWS) <= ids
    assert not [f for f in CON.HOUSE_ROWS if f.startswith(("viewer_", "look_", "short_", "opening_", "compilation_", "release_"))]
    assert not {"exhibits", "evidence_first", "stock_share", "promise_paid", "viewer_promise", "originality", "audience_asks", "slop_guard", "makers_line", "palace_injected", "canon_in_brief", "breakout_bar", "topic_ladder"} & CON.record_rows()


def test_a_film_that_was_held_for_it_before_is_free_again(setting):
    old = [{"feature": "docs_current", "status": CON.FAIL, "evidence": STALE}, {"feature": "exhibits", "status": CON.FAIL, "evidence": "no source"}]
    assert [f for f, _e in CON.failed(old)] == ["exhibits"]; setting("GATE_RECORD_ROWS", ""); assert len(CON.failed(old)) == 2      # the empty cell: every row holds, as before


def test_the_weekly_paper_says_it_in_one_line_until_it_is_in_order(monkeypatch):
    gate(monkeypatch); line = CON.paper_line(); assert "docs_current" in line and "retired 'old number'" in line and line.endswith("No film waited for it.") and "\n" not in line
    assert CON.paper_line(core.now_utc() + dt.timedelta(days=8)) == ""
    from whatifs import truth as TRU
    monkeypatch.setattr(TRU, "issues", lambda root=None, runtime=False: []); CON.run("script", {}, "EPH2"); assert CON.paper_line() == ""
