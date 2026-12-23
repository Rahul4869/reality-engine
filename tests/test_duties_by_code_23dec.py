"""His item 1053: a dated duty the pipeline can do itself is never his card (whatifs/org/duties.py BY_CODE); GitHub's two-factor sign-in stays his."""
import datetime as dt

import pytest

from whatifs import core, models as MD
from whatifs.org import duties as DUT

FLASH, WEEKLY = "re-read Google's price page", "read the duration of the first weekly run"

def _d(y, m, d): return dt.datetime(y, m, d, 9, tzinfo=dt.UTC)
def _cards(st, w): return [r for r in st.rows("Owner_Actions") if r["kind"] == "duty" and w in str(r.get("dedupe_key"))]
def _row(st, w): return next(r for r in st.rows("Duties") if r["what"].startswith(w))
def _cells(): return core.S("PRICE_GEM_FLASH_IN", float), core.S("PRICE_GEM_FLASH_OUT", float)

@pytest.fixture
def st(tmp_path):
    s = core.LocalStore(str(tmp_path / "duties.json")); s.ensure_tabs(); core._store = s
    core.set_setting("DUTIES_ON", "TRUE"); core.set_setting("TWO_SCREENS_ON", "TRUE"); DUT.seed(s, _d(2026, 12, 20)); return s


def test_the_code_knows_only_duties_that_are_on_the_list(st):
    assert all(sum(r["what"].startswith(w) for r in st.rows("Duties")) == 1 for w in DUT.BY_CODE)


def test_the_new_price_is_written_on_its_day_and_nobody_is_asked(st):
    old = _cells()
    for day in (_d(2026, 12, 26), _d(2026, 12, 31)): DUT.sweep(day, st)
    assert not _cards(st, FLASH) and not _row(st, FLASH)["done"] and _cells() == old                  # before the day: the old price, no card
    DUT.sweep(_d(2027, 1, 1), st); DUT.sweep(_d(2027, 1, 2), st)
    assert _cells() == MD._flash_cells(_d(2027, 1, 1)) == (1.5, 7.5)                                  # what the estimates read = what is billed
    assert not _cards(st, FLASH) and "by code" in _row(st, FLASH)["done"]


def test_without_a_listed_new_price_he_is_told_as_before(st):
    core.set_setting("PRICE_GEM_FLASH_OUT_2027", "not known"); DUT.sweep(_d(2026, 12, 28), st)
    assert len(_cards(st, FLASH)) == 1


@pytest.mark.parametrize("minutes,warned", [(20, False), (52, True), (None, True)])
def test_the_length_of_the_first_weekly_run_is_read_by_the_code(st, monkeypatch, minutes, warned):
    said = []; monkeypatch.setattr(DUT, "log", lambda m, lv="INFO", *a, **k: said.append((lv, m)))
    st.append("Sessions", [{"id": "S1", "dept": "D2", "trigger": "weekly", "status": "OK", "started": "2026-12-26T05:00:00Z", "ended": "" if minutes is None else f"2026-12-26T05:{minutes}:00Z"}])
    for day in (_d(2026, 12, 27), _d(2027, 1, 1), _d(2027, 1, 2), _d(2027, 1, 3)): DUT.sweep(day, st)
    done = _row(st, WEEKLY)["done"]
    assert _row(st, WEEKLY)["date"] == "2027-01-02" and not _cards(st, WEEKLY) and "by code" in done and (minutes is None or f"{minutes} minutes" in done), done
    assert bool([m for lv, m in said if lv == "WARN" and "for the desk" in m]) == warned, said


def test_a_card_already_open_leaves_and_his_own_duty_stays_his(st):
    from whatifs import notify as NT
    NT.send("duty", "LATE", buttons=[("Done", "DONE")], tier="now", urgent=True, dedupe_key=DUT._key("duty_late", _row(st, FLASH)))
    DUT.sweep(_d(2027, 1, 13), st)
    assert [c["status"] for c in _cards(st, FLASH)] == ["ANSWERED"]
    assert len(_cards(st, "GitHub two-factor")) == 1
