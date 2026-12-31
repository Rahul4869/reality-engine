"""A PAINTED FILM DOES NOT STAND STILL BETWEEN ITS ASKS (paintalive._rest_h) AND THE BRAKE ON ITS FIRST LOT (paintalive._braked). No key, no network, no machine; everybody here is invented."""
import datetime as dt, json, os

import pytest

from tests.test_k30_still import _ten, _without, quiet      # noqa: F401 - quiet is a fixture
from tests.test_paintalive_30dec import _eye, _took
from whatifs import comicfilm as CF, core, freemotion as FM, paintalive as PA

T0 = dt.datetime(2027, 1, 1, 3, tzinfo=dt.timezone.utc)


def visits(monkeypatch, p, s, wd, take, ask, most=9):
    """The film's visits by its own clock: each comes when its rest is over. (the hours of every visit, what each wait said)."""
    now, at, said = [T0], [], []; monkeypatch.setattr(core, "now_utc", lambda: now[0])
    for _n in range(most):
        at.append((now[0] - T0).total_seconds() / 3600)
        try: PA.step(p, s, {}, wd, take=take, ask=ask); return at, said
        except CF.Waits as x: said.append(str(x)); now[0] = core.parse_iso(p["after"])
    raise AssertionError(f"it never ended: {said}")


# ------------------------------------------------------------------ the rest between the asks
def test_a_film_with_refused_clips_asks_again_at_the_next_visit_and_ends_the_same_day(tmp_path, quiet, monkeypatch):
    s, p = _ten(tmp_path), {"id": "F"}; eye = _eye(); lots = []
    def judge(system, prompt, images, ep):      # one picture's clip is refused each time it comes
        got = eye(system, prompt, images, ep); return got if system == PA.DIRECT else {"rows": [dict(r, ok=lots[-1][r["row"] - 1] != "q2.png") for r in got["rows"][:len(lots[-1])]]}
    def take(what, jobs, ep, film=None): lots.append([os.path.basename(j["first"]) for j in jobs]); return _took(tmp_path)(what, jobs, ep, film=film)
    at, said = visits(monkeypatch, p, s, str(tmp_path), take, judge)
    assert at == [0, 2, 4, 6] and p["alive_days"] == 4 == PA.DAYS_MOST + 1 and p["other_asked"]      # until 31 Dec 2026: 0, 20, 40, 60
    assert [x.rsplit(", ", 1)[1] for x in said] == ["ask 1 of 3", "ask 2 of 3", "ask 3 of 3"] and all("at the next visit" in x and "tomorrow" not in x for x in said)
    assert not p.get("still") and [os.path.basename(v["still"])[:7] for v in s["painted"]["alive"]["views"].values()] == ["alive_o"] and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0      # at the last another view of the same deed, as before


def test_the_rest_stays_long_where_waiting_has_a_reason(tmp_path, quiet, monkeypatch, setting):
    monkeypatch.setattr(CF, "_away", lambda *a, **k: None)
    shut = [{"ep": "F", "why": "credit", "used": 0}]; monkeypatch.setattr(FM, "_rows", lambda: shut); s, p = _ten(tmp_path), {"id": "F"}
    at, said = visits(monkeypatch, p, s, str(tmp_path), lambda *a, **k: {}, _eye()); assert at == [0, 20, 40, 60] and "in 20 hours, when the machine may be open again" in said[0] and p["still"]      # the month's credit is used up
    for why, left, hours in (("no room in this month's machine money", 0.2, 20), ("no room in this month's machine money", 9.0, 2), ("it had to wait after it had asked", 9.0, 20), ("no room for the one look at them", 9.0, 2), ("too many clips were refused", 0.0, 2)):
        monkeypatch.setattr(FM, "credit_left", lambda: left); assert PA._rest_h({"why": why}, "") == hours, (why, left)      # an empty purse of the film's own is filled by no day
    monkeypatch.setattr(FM, "credit_left", lambda: 1 / 0); assert PA._rest_h({"why": "no room in this month's machine money"}, "") == 20 and PA._rest_h({}, "refused") == 20
