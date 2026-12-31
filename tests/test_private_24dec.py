"""24 Dec 2026, A10 (help desk 4): the money kept out for GitHub's machines while the code is private is Rs 2,000 (a full month of work was measured at about Rs 980, at worst 1,930), and only for the days it IS private: in the
month of the flip the rest of it makes films. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import allin as AI, core, governor as G, machine_time as MT
from tests.test_s1f_visibility import _cells, _tap, _vis, sheet      # noqa: F401 - fixture

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

def _live(monkeypatch, v): monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_get", lambda path, **p: {"visibility": v}); MT._VIS.clear(); return MT.repo_public()

def test_a_whole_private_month_keeps_two_thousand_out(sheet): c = dict(AI.cells(False)); assert (c["GITHUB_MONTH_MOST_INR"], c["BUDGET_CEILING_INR"], c["BUDGET_FLOOR_INR"]) == ("2000", "11500", "11500")

def test_in_the_month_of_the_flip_only_the_private_days_are_kept_out_and_the_next_month_is_whole(sheet, monkeypatch):
    _vis("public"); _tap(); sheet["now"] = T("2027-01-10 06:00"); monkeypatch.setattr(MT, "now_utc", lambda: sheet["now"]); assert _live(monkeypatch, "private") is False and core.S("REPO_PRIVATE_FROM") == "2027-01-10"
    assert set(AI.follow()) == {"GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"}; c = _cells(); most = int(c["GITHUB_MONTH_MOST_INR"]); assert 1420 <= most <= 1510 and int(c["BUDGET_CEILING_INR"]) == int(c["BUDGET_FLOOR_INR"]) == 13500 - most == G.cells_most_inr()      # 22 of 31 days of Rs 2,000, and Rs 250 as for a public month
    sheet["now"] = T("2027-01-28 06:00"); MT._VIS.clear(); assert AI.follow() == ()
    sheet["now"] = T("2027-02-01 06:00"); assert AI.follow() and _cells()["GITHUB_MONTH_MOST_INR"] == "2000" and _cells()["BUDGET_CEILING_INR"] == "11500"

def test_made_public_again_and_private_again_counts_from_the_last_flip(sheet, monkeypatch):
    _vis("public"); monkeypatch.setattr(MT, "now_utc", lambda: sheet["now"]); sheet["now"] = T("2027-01-10 06:00"); _live(monkeypatch, "private"); _live(monkeypatch, "public"); sheet["now"] = T("2027-01-20 06:00"); _live(monkeypatch, "private"); assert core.S("REPO_PRIVATE_FROM") == "2027-01-20"

def test_a_code_that_was_private_from_the_start_or_never_read_has_no_first_day(sheet, monkeypatch): _live(monkeypatch, "private"); assert core.S("REPO_PRIVATE_FROM") == "" and dict(AI.cells(None))["GITHUB_MONTH_MOST_INR"] == "2000"

@pytest.mark.parametrize("gh, moved", [("2790", True), ("2000", False), ("250", True), ("1234", False)])
def test_the_set_his_tap_wrote_before_is_known_and_a_figure_typed_by_hand_is_never_moved(sheet, gh, moved):
    _vis("private"); _tap(); core.set_setting("GITHUB_MONTH_MOST_INR", gh)
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): core.set_setting(k, str(13500 - int(gh)))
    assert bool(AI.follow()) == moved and _cells()["GITHUB_MONTH_MOST_INR"] == ("2000" if moved else gh)

def test_his_thirteen_thousand_five_hundred_are_never_passed(sheet, monkeypatch):
    for d in range(1, 32):
        core.set_setting("REPO_PRIVATE_FROM", f"2027-01-{d:02d}"); c = dict(AI.cells(False, T("2027-01-31 06:00"))); assert int(c["BUDGET_CEILING_INR"]) + int(c["GITHUB_MONTH_MOST_INR"]) == 13500 and 250 <= int(c["GITHUB_MONTH_MOST_INR"]) <= 2000
