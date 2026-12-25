"""Help desk 3 ruling 8.3 (19 Dec 2026; his item 892: the code is PUBLIC through January 2027): ONE read of the code's visibility on GitHub feeds
both the machine count (F1: GitHub's standard machines cost nothing for a public repository - docs.github.com, GitHub-hosted runners reference:
"free and unlimited on public repositories") and the GitHub cell of his one tap (Rs 250 public, Rs 2,000 private; the cap cells Rs 13,250 / 11,500:
Rs 13,500 less it). Unread counts as private, the careful side. After his tap the cells follow a flip by themselves, never a figure typed by hand.
Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, notify as NT, machine_time as MT, allin as AI

SINCE = core.parse_iso("2026-12-01T00:00:00Z")
HIS = (("PAUSED", "TRUE"), ("BUDGET_FLOOR_INR", "6375"), ("BUDGET_CEILING_INR", "6375"), ("MONTH_CAP_OVERRIDES", "2026-12=7775,2027-01=9260"),
       ("CLAUDE_CREDIT_LINES", "24.68 2026-12-05 2026-12-09; 200.0 2026-12-13 2027-01-10"))
PUBLIC = {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250", "ELEVEN_MONTH_USD": "20"}
PRIVATE = {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "2000", "BUDGET_FLOOR_INR": "11500", "BUDGET_CEILING_INR": "11500", "ELEVEN_MONTH_USD": "20"}


def _job(mins, slim=False):
    return {"started_at": "2026-12-05T04:00:00Z", "completed_at": f"2026-12-05T{4 + mins // 60:02d}:{mins % 60:02d}:00Z",
            "runner_group_name": "GitHub Actions", "labels": ["ubuntu-slim"] if slim else ["ubuntu-latest"]}

@pytest.fixture
def sheet(monkeypatch):
    box = {"now": dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)}
    for mod in (G, NT): monkeypatch.setattr(mod, "now_utc", lambda: box["now"])
    monkeypatch.setattr(G, "breakout_fund_inr", lambda: 0.0); monkeypatch.setattr(G, "last_month_revenue", lambda: 0.0)
    core.store().replace("Settings", [{"key": k, "value": v, "note": ""} for k, v in HIS]); core._settings_cache = None
    MT._VIS.clear()
    yield box
    MT._VIS.clear()

def _vis(v): core.set_setting("REPO_VISIBILITY", v); MT._VIS.clear()
def _cells(): return {r["key"]: r["value"] for r in core.store().rows("Settings")}
def _tap():
    AI.card(); row = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all" and r.get("status") in ("OPEN", "QUEUED"))
    return NT.answer(row["id"], json.loads(row["buttons"])[0][1], who="dash")


def test_the_fake_read_is_the_cell_and_unread_is_none(sheet):
    assert MT.repo_public() is None
    _vis("public"); assert MT.repo_public() is True
    _vis("private"); assert MT.repo_public() is False


def test_the_live_read_is_one_read_a_run_and_is_written_down(sheet, monkeypatch):
    calls = []
    monkeypatch.setattr(MT, "FAKE", False)
    monkeypatch.setattr(MT, "_get", lambda path, **p: calls.append(path) or {"visibility": "public", "private": False})
    assert MT.repo_public() is True and MT.repo_public() is True and calls == [""]                     # ONE read for the run
    assert core.S("REPO_VISIBILITY") == "public"                                                       # written for the dashboard and the next run
    MT._VIS.clear()
    def boom(path, **p): raise RuntimeError("GitHub answered 502 for ")
    monkeypatch.setattr(MT, "_get", boom)
    assert MT.repo_public() is True                                                                    # a failed read keeps the last read written
    core.set_setting("REPO_VISIBILITY", ""); MT._VIS.clear()
    assert MT.repo_public() is None                                                                    # nothing read ever: None (counted as private)
    monkeypatch.setattr(MT, "_get", lambda path, **p: {"name": "x"}); MT._VIS.clear()
    assert MT.repo_public() is None                                                                    # an answer without the field is not a read


def test_f1_a_public_repo_counts_its_standard_machines_at_nothing(sheet):
    std, slim = _job(100), _job(100, slim=True)
    for v in ("", "private"):
        _vis(v); assert MT.billed(std, SINCE) == pytest.approx(100 * 0.006) and MT.billed(slim, SINCE) == pytest.approx(100 * 0.002)
    _vis("public")
    assert MT.billed(std, SINCE) == 0.0                                                                # free and unlimited (GitHub's page)
    assert MT.billed(slim, SINCE) == pytest.approx(100 * 0.002)                                        # the 1-core slim machine is not proven free: still counted


def test_the_tap_writes_the_cells_of_the_read(sheet):
    assert dict(AI.cells(True)) == PUBLIC and dict(AI.cells(False)) == PRIVATE and dict(AI.cells(None)) == PRIVATE
    _vis("public"); out = _tap(); c = _cells()
    assert all(c[k] == v for k, v in PUBLIC.items()), c
    assert G.cells_most_inr() == 13250 and int(c["BUDGET_ALL_IN_INR"]) + 6500 == 20000                # Rs 13,250 + GitHub 250 + Ultra 6,500 = his Rs 20,000
    assert out == ("Rs 20,000 a month for everything is set. December: AI and services Rs 15,203, GitHub's machines at most Rs 4,797. "
                   "From January: AI and services Rs 13,250, GitHub's machines at most Rs 250. Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours."), out      # MONEY SCREEN (his item 1014): every part is named
    sheet["now"] = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc); assert G.cap_inr() == 13250


@pytest.mark.parametrize("vis", ["private", ""])
def test_private_or_unread_the_tap_writes_2000_and_11500(sheet, vis):
    _vis(vis); out = _tap(); c = _cells()
    assert all(c[k] == v for k, v in PRIVATE.items()), c
    assert "From January: AI and services Rs 11,500, GitHub's machines at most Rs 2,000," in out and "13,250" not in out


def test_the_card_says_the_cells_of_the_read(sheet):
    _vis("public"); assert "From January: AI and services Rs 13,250, GitHub's machines at most Rs 250," in AI.card_text() and "11,500" not in AI.card_text()
    _vis("private"); assert "From January: AI and services Rs 11,500, GitHub's machines at most Rs 2,000," in AI.card_text() and "13,250" not in AI.card_text()


def test_after_the_tap_the_cells_follow_a_flip_by_themselves_never_a_typed_figure(sheet):
    assert AI.follow() == ()                                                                          # before his tap nothing moves
    _vis("private"); _tap(); assert _cells()["BUDGET_CEILING_INR"] == "11500"
    _vis("public"); AI.card(); c = _cells()
    assert all(c[k] == v for k, v in PUBLIC.items()), c                                               # the daily job: the cells follow the read
    _vis("private"); assert set(AI.follow()) == {"GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"}
    assert _cells()["BUDGET_CEILING_INR"] == "11500"
    core.set_setting("BUDGET_CEILING_INR", "9000"); _vis("public")
    assert AI.follow() == () and _cells()["BUDGET_CEILING_INR"] == "9000"                             # a figure typed by hand is never moved
    _vis(""); core.set_setting("BUDGET_CEILING_INR", "13250"); core.set_setting("BUDGET_FLOOR_INR", "13250"); core.set_setting("GITHUB_MONTH_MOST_INR", "250")
    assert set(AI.follow()) == {"GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"} and _cells()["BUDGET_CEILING_INR"] == "11500"   # unread: the careful side


def test_the_dashboard_line_names_the_read(sheet):
    from whatifs import dash as D
    _vis("public"); _tap()
    sheet["now"] = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)                       # MONEY SCREEN (his item 1014): the line is the running month's, and December's most is its own
    part = lambda: next(p for p in D._money()["parts"] if p["id"] == "github")
    assert "GitHub's machines at most Rs 250," in D._money()["all_in_line"] and "The code is public, so its standard machines cost nothing now." in part()["note"], part()
    _vis("private"); AI.follow()
    assert "GitHub's machines at most Rs 2,000," in D._money()["all_in_line"] and "public" not in part()["note"], part()


def test_the_cells_that_follow_the_read_are_named_in_public_without_their_figures(sheet, capsys):
    from whatifs import allin as AI1
    _vis("private"); _tap(); capsys.readouterr(); _vis("public"); assert AI1.follow(); out = capsys.readouterr().out
    assert "BUDGET_CEILING_INR" in out and "13250" not in out and "20,000" not in out and "250" not in out, out
    core.set_setting("BUDGET_CEILING_INR", "9000"); _vis("private"); assert AI1.follow() == (); out = capsys.readouterr().out
    assert "the visibility read moves nothing" in out and "9000" not in out and "13250" not in out, out
    core.flush_log(); assert "13250" in " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))
