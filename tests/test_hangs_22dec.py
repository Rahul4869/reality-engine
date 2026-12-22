"""FOUR HANGS (the desk, 22 Dec 2026; breaks 11 and 14 of the living simulation, read at file and line): a tick that ran while a Short's card was being
sent closed the card and kept the Short; a form-D Short with a look's cell off bought its clips and was then never judged; a job cut off between "made"
and the end of the hand-over left a paid film nobody picked up. A job cut off while MAKING owes its place already: proved here, nothing changed.
Fake mode, no keys, no network."""
import datetime as dt
import json
import pytest
from whatifs import core, contract as CON, fakes as FK, ladder as LAD, makeup as MU, notify as NT, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH, specials as SP
from tests import test_s1d_look as LT

NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=dt.timezone.utc)          # a Wednesday (as tests/test_m_keep_after_make.py)
CUT = dt.timedelta(minutes=SH.MAKING_STALE_MIN + 1)


class Killed(BaseException):
    """The job's machine is gone: no `except Exception` of the run sees it."""


def _row(sid): return next(r for r in core.store().rows("Specials") if r.get("id") == sid)
def _cards(sid): return [(r["kind"], r["status"]) for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid]


# ------------------------------------------------------------------ 1: a tick beside the sending of the card
def test_a_tick_while_the_card_is_being_sent_leaves_card_and_short_alone(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _SC8, _GATES8
    setting("SHORT_EYE_ON", "TRUE"); _sh, _sp, sid, posted = _short8(monkeypatch, setting, sid="SH209912140601"); real, ticks = NT.send, []
    def send(kind, *a, **k):
        aid = real(kind, *a, **k)
        if kind == "special_ready": ticks.append(SP.ready_sweep())      # the card is out, its Short's row is not written yet
        return aid
    monkeypatch.setattr(NT, "send", send)
    SH._hand_over({"id": sid, "file": "drive:fT1"}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_GATES8)
    assert ticks == [0] and _cards(sid) == [("special_ready", "OPEN")] and posted == [], _cards(sid)      # RED: the card closed "not every check ran", a second line "kept"
    assert (_row(sid)["status"], _row(sid)["checks"]) == ("AWAITING_APPROVAL", "pass"), _row(sid)
