"""v12 B8 step 8: every run names its scoreboard number (the redesign's 565-566, 585) or why none; MISS 204 - a refused request stores no zero.
No clock, no randomness, no network (fake mode; the refused request is a stand-in for `requests.get`)."""
import datetime as dt, json
import pytest
from whatifs import core, ypp, scoreboard as SBD
from whatifs.core import store
from whatifs.org import learning as LRN, registry as REG, runner as RUN, schemas as SC

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
NO = "the takeaway names no scoreboard number and no reason for none"


@pytest.fixture(autouse=True)
def scoreboard_on(fresh_store):
    core.set_setting("TAKEAWAY_SCOREBOARD_ON", "TRUE")      # RUL-MU2fix 2: conftest.OLD_LEARN pins it FALSE for the older tests; this file asserts the rule


def _tk(dept="D2", **meas):
    tk = RUN.build_takeaway(dept, "daily", "", dict({"found": 3}, **meas), [])
    tk.pop("_signatures", None)
    tk["evidence"] = [{"source": "Sessions:S1", "date": "2026-12-01", "type": "own data", "finding": (tk["failed"] or tk["worked"])[0][:500]}]
    return tk


def _p(tk): return SC.check_takeaway(dict(tk, dept="D2"), NOW)[1]


def test_a_run_that_names_no_number_is_a_broken_run(monkeypatch):
    tk = _tk(); assert tk["scoreboard"] == "views" and _p(tk) == []
    assert SC.check_takeaway(dict(tk, dept="D2"), NOW)[0]["scoreboard"] == "views"                 # the clean takeaway carries it to its row
    monkeypatch.setitem(REG.DEPTS["D2"], "scoreboard", "")                                         # a deleted declaration
    tk = _tk(); assert tk["scoreboard"] == "" and NO in _p(tk)                                      # runner LEARN: no valid takeaway -> ContractBreach
    core.set_setting("TAKEAWAY_SCOREBOARD_ON", "FALSE"); assert NO not in _p(tk)


def test_none_needs_a_real_reason(monkeypatch):
    monkeypatch.setitem(REG.DEPTS["D2"], "scoreboard", "none: idle")
    assert NO in _p(_tk())
    monkeypatch.setitem(REG.DEPTS["D2"], "scoreboard", "none: " + "x" * SC.REASON_MIN)
    assert _p(_tk()) == []


def test_every_department_declares_a_number_of_the_four_or_a_reason():
    assert LRN.SCOREBOARD == ("views", "share watched", "watch hours", "subscribers")
    for d, v in REG.DEPTS.items():
        sb = str(v.get("scoreboard") or "")
        assert sb in LRN.SCOREBOARD or (sb.startswith("none: ") and len(sb) >= 6 + SC.REASON_MIN), d
    want = {"views": {"D2", "D5", "D9", "D14"}, "share watched": {"D3", "D4", "D6", "D7", "D8", "D13"}, "watch hours": {"D1", "D10", "C"}}
    for k, ds in want.items(): assert {d for d in REG.DEPTS if REG.DEPTS[d]["scoreboard"] == k} == ds, k
    assert {d for d in REG.DEPTS if REG.DEPTS[d]["scoreboard"].startswith("none: ")} == {"D0", "D11", "D12", "L", "A"}


def test_takeaways_older_than_the_day_are_not_judged():
    tk = _tk()
    row = {"dept": "D2", "did": tk["did"], "worked": json.dumps(tk["worked"]), "failed": json.dumps(tk["failed"]), "next_time": tk["next_time"],
           "measures": json.dumps(tk["measures"]), "evidence": json.dumps(tk["evidence"]), "kind": "takeaway", "scoreboard": ""}
    old, new = dict(row, ts="2026-11-29T23:00:00Z"), dict(row, ts="2026-11-30T09:00:00Z")
    assert NO not in RUN._takeaway_problems(old, NOW)                                              # written before the rule: not judged on it
    assert NO in RUN._takeaway_problems(new, NOW)
    assert RUN._takeaway_problems(dict(new, scoreboard="views"), NOW) == RUN._takeaway_problems(old, NOW) == []


class _Answer:
    def __init__(self, code, body): self.status_code, self._body = code, body
    def json(self): return self._body


def _youtube(monkeypatch, code, body):
    import requests
    from whatifs import publish
    monkeypatch.setattr(ypp, "FAKE", False)
    monkeypatch.setattr(requests, "get", lambda *a, **k: _Answer(code, body))
    monkeypatch.setattr(publish, "gheaders", lambda *a, **k: {})


def test_a_refused_request_stores_no_scoreboard_row(monkeypatch):
    _youtube(monkeypatch, 403, {"error": {"code": 403, "message": "forbidden"}})
    assert ypp._query("2026-01-01", "2026-12-01", "engagedViews") is None
    assert ypp.progress(NOW) is None
    core.set_setting("STRATEGY_ON", "TRUE")
    assert SBD.keep(NOW) is None and store().rows("Scoreboard") == []                              # no row: the line keeps yesterday's number
    core.set_setting("YPP_WATCH_ON", "TRUE"); stored = []
    monkeypatch.setattr(ypp, "set_setting", lambda k, v: stored.append(k))
    assert ypp.check(NOW) is None and stored == []                                                 # "null" is never stored


def test_an_answer_with_no_rows_still_stores_zero(monkeypatch):
    _youtube(monkeypatch, 200, {"rows": []})
    p = ypp.progress(NOW); assert (p["subs"], p["hours"], p["shorts_views_90d"]) == (0, 0.0, 0)
    core.set_setting("STRATEGY_ON", "TRUE"); row = SBD.keep(NOW)
    assert row is not None and float(row["hours"]) == 0 and len(store().rows("Scoreboard")) == 1


def test_a_run_naming_a_fifth_number_falls_back_to_its_department():
    tk = _tk(scoreboard="likes")
    assert tk["scoreboard"] == "views" and "scoreboard" not in tk["measures"] and _p(tk) == []       # never a broken run for a wrong name
    assert _tk(scoreboard="watch hours")["scoreboard"] == "watch hours"                             # a run may name another of the four
