"""THIRD PR (the desk's ruling, 12 Dec 2026): GitHub's two-factor sign-in is a duty of EVERY owner, so it is a row of the seed (whatifs/org/seed/duties.json),
dated after:setup+30 - never his own date (tests/test_v12_b10.py: the seed is the same for every owner; his date goes in the delivery note). It reaches
him seven days before its day with a Done button, turns urgent once if the day passes undone, and leaves by itself when he taps Done."""
import datetime as dt
import json

from whatifs import core
from whatifs import notify as NT
from whatifs.org import duties as DUT

WHAT = ("GitHub two-factor sign-in: turn it on yourself before the date GitHub gave you (GitHub > Settings > Password and authentication). "
        "Save the recovery codes it shows once")

def _d(y, m, d): return dt.datetime(y, m, d, 9, tzinfo=dt.UTC)
def _cards(st): return [r for r in st.rows("Owner_Actions") if r["kind"] == "duty" and WHAT in str(r.get("dedupe_key") or "")]


def test_github_two_factor_is_a_seed_duty_told_a_week_ahead_that_leaves_on_his_done(tmp_path, monkeypatch):
    st = core.LocalStore(str(tmp_path / "duty2fa.json")); st.ensure_tabs(); core._store = st
    core.set_setting("DUTIES_ON", "TRUE"); core.set_setting("TWO_SCREENS_ON", "TRUE")
    DUT.seed(st, _d(2026, 12, 14))                                                                   # Setup on 14 Dec: the day is setup + 30
    row = next(r for r in st.rows("Duties") if r["what"] == WHAT)
    assert row["date"] == "2027-01-13" and row["cells"] == "" and row["every"] == "" and row["where"] == "", row
    DUT.sweep(_d(2027, 1, 5), st); assert _cards(st) == [], "8 days before: nothing yet"
    DUT.sweep(_d(2027, 1, 6), st); DUT.sweep(_d(2027, 1, 7), st); c = _cards(st)
    assert len(c) == 1 and c[0]["text"] == f"A duty of yours falls due on 2027-01-13: {WHAT}. Tap Done when it is done." and c[0]["status"] == "OPEN", c
    assert [b[0] for b in json.loads(c[0]["buttons"])] == ["Done"] and c[0]["urgent"] != "TRUE"
    monkeypatch.delitem(NT.HANDLERS, "duty", raising=False)                                         # the handler comes from notify's own door
    assert NT.answer(c[0]["id"], "DONE", who="owner") == "Done - noted"
    assert next(r for r in st.rows("Duties") if r["what"] == WHAT)["done"] and len([r for r in st.rows("Duties") if r["what"] == WHAT]) == 1      # closed once, never renewed
    assert all(r["status"] != "OPEN" for r in _cards(st)), _cards(st)                                 # it left his list by itself
    DUT.sweep(_d(2027, 1, 14), st); assert not [r for r in st.rows("Owner_Actions") if r["kind"] == "duty" and r["dedupe_key"].startswith("duty_late|") and WHAT in r["dedupe_key"]]      # done: never late
