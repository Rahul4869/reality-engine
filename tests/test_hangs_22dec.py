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


# ------------------------------------------------------------------ 2: form D never buys a clip without an answered look over all its pictures
@pytest.mark.parametrize("mend, look", [("FALSE", "TRUE"), ("TRUE", "FALSE"), ("FALSE", "FALSE")])
@pytest.mark.parametrize("answers", [True, False])
def test_a_form_d_short_buys_no_clip_without_an_answered_look_whatever_the_cells_say(tmp_path, monkeypatch, setting, mend, look, answers):
    setting("SHORT_PICTURE_MEND_ON", mend); setting("SHORT_STILLS_LOOK_ON", look); sets = []; ep = f"SHNOLOOK{mend[0]}{look[0]}{int(answers)}"
    def eye(system, prompt, images, episode=None):
        if len(images) == 1: return {"shows": True, "clean": True, "why": ""}
        sets.append(len(images)); return json.loads(FK.fake_reply("vision", prompt)) if answers else None
    bought, shots, _, err = LT._make(tmp_path, monkeypatch, setting, ep, eye=eye); own = [s for s in shots if s.get("src") == "picture"]
    assert sets == [len(own)] and not [b for b in bought if str(b["seed"]).endswith("|look")], (sets, len(own), bought)      # RED: no look at all; one look, nothing made again on it
    if answers: assert err is None and LT.CLIPS and PD.stills_answer(ep)[0] == "pass", (err, PD.stills_answer(ep))
    else: assert isinstance(err, SH.StillsHeld) and not LT.CLIPS and PD.stills_answer(ep)[0] == "void", (err, LT.CLIPS)      # RED: every clip bought, the film never judged
