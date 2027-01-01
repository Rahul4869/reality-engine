"""Mend 2 of 5 before the Resume (desk, 22 Dec 2026; point 2 of the read of pull request 56): the look over all the pictures of a Short gave NO answer, every
clip was bought, and the Short waited at the film judge until it was lost - that judge never passes a film without the answer and never asks for it again.
Now the look is asked ONCE more before the clips, inside a money door of its own; still no answer = the Short stops there, as on a no. Offline, answers stubbed."""
import datetime as dt
import pytest
from whatifs import core, judgejob as JJ, makeup as MU, models as MDL, publicdoor as PD, shorts2 as SH
from tests.test_b1b_second_look import NO, OK, _again, _kinds, _run, _turns
from tests.test_stage1b import _kling, _own, _stills

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
MUTE = {"answers": {"figure": "perhaps"}}


def _looks(ev): return _kinds(ev).count("look")
def _clips(ev): return [e[1] for e in ev if e[0] == "clip"]
def _one_look(pl):
    """At the price of the day, as the code counts it: Google's doubled from 1 January 2027 (models._flash_cells)."""
    per_in, per_out = MDL._flash_cells(); return (len(_own(pl)) * per_in + per_out) * 4000 / 1e6 * SH.S("USD_INR", float)

def _eye(monkeypatch, how, void):
    """The k-th look (from 1) is void when k is in `void`: no answer, an unreadable one, an error, or one slower than PICTURE_LOOK_S."""
    real, n = SH._stills_eye, []
    def eye(paths, e, roles=None):
        n.append(e); r = real(paths, e, roles); return SH.PICTURE_SLOW if how == "slow" and len(n) in void else r
    monkeypatch.setattr(SH, "_stills_eye", eye)
    def answer(k, good):
        if k not in void: return good
        if how == "raises": raise RuntimeError("timed out")
        return None if how == "none" else MUTE if how == "unreadable" else good
    return n, answer

HOW = ["none", "unreadable", "raises", "slow"]


@pytest.mark.parametrize("how", HOW)
def test_a_first_look_without_an_answer_is_asked_once_more_and_its_yes_buys_the_clips(tmp_path, monkeypatch, setting, how):
    n, answer = _eye(monkeypatch, how, {1}); ep = "SFM2A" + how.upper()
    ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: answer(k, OK))
    assert len(n) == 2 and _clips(ev) == _kling(pl) and PD.stills_answer(ep)[0] == "pass", (n, PD.stills_answer(ep))      # RED: one look, void on record, every clip bought
    assert max(i for i, k in enumerate(_kinds(ev)) if k == "look") < _kinds(ev).index("clip")
    assert len(asked) == 2 and abs(asked[1] - _one_look(pl)) < 1e-6, (asked, _one_look(pl))             # its own question to the money door: one look


@pytest.mark.parametrize("how", HOW)
def test_still_no_answer_stops_the_short_before_any_clip_is_bought(tmp_path, monkeypatch, setting, how):
    n, answer = _eye(monkeypatch, how, {1, 2, 3}); ep = "SFM2B" + how.upper()
    ev, _pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: answer(k, OK), ends=SH.StillsHeld)
    a, e = PD.stills_answer(ep); assert len(n) == 2 and _clips(ev) == [] and len(asked) == 2 and a == "void" and e["why"], (n, ev, a, e)      # never a third
    assert SH._STEPS_SEEN[ep]["stills"] == "h"


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("then", ["a yes", "nothing"])
def test_the_second_look_after_new_pictures_has_the_same_rule(tmp_path, monkeypatch, setting, how, then):
    n, answer = _eye(monkeypatch, how, {2} if then == "a yes" else {2, 3, 4}); ep = "SFM2C" + how.upper() + then[-1].upper()
    ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: answer(k, NO if k == 1 else OK), ends=None if then == "a yes" else SH.StillsHeld)
    a, e = PD.stills_answer(ep); assert len(n) == 3 and len(_again(ev, ep)) == 1 and len(asked) == 2 and e["remade"] == [_own(pl)[1]], (n, e)
    assert (a, _clips(ev)) == (("pass", _kling(pl)) if then == "a yes" else ("void", [])), (a, ev)


def test_each_look_is_asked_once_more_at_most(tmp_path, monkeypatch, setting):
    _n, answer = _eye(monkeypatch, "none", {1, 3}); ep = "SFM2D"
    ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: answer(k, NO if k == 2 else OK))
    assert _looks(ev) == 4 and len(asked) == 3 and PD.stills_answer(ep)[0] == "pass" and _clips(ev) == _kling(pl), (ev, asked)


def test_a_no_at_the_second_asking_is_a_no(tmp_path, monkeypatch, setting):
    ep = "SFM2E"; ev, _pl, _l, _a = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(None, NO, NO, OK), ends=SH.StillsHeld)
    assert _looks(ev) == 3 and PD.stills_answer(ep)[0] == "fail" and _clips(ev) == [], ev                # asked, asked once more: a no; new pictures; still a no


# ------------------------------------------------------------------ the money and the clock of the second asking
def test_the_months_money_that_refuses_the_second_asking_stops_the_short(tmp_path, monkeypatch, setting):
    ep = "SFM2F"; n = []
    monkeypatch.setattr(SH, "_stills_once_more", (lambda real: lambda *a: (n.append(1), monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 0 left")), real(*a))[2])(SH._stills_once_more))
    ev, _pl, lines, _a = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: None, ends=SH.StillsHeld)
    assert n == [1] and _looks(ev) == 1 and _clips(ev) == [] and "month's money refused" in PD.stills_answer(ep)[1]["why"], (ev, PD.stills_answer(ep))
    assert [l for lv, l in lines if lv == "WARN" and "is not asked: the month's money refused" in l], lines


def test_too_little_of_the_jobs_time_asks_nothing_more_and_stops(tmp_path, monkeypatch, setting):
    ep = "SFM2G"; late = []; monkeypatch.setattr(SH, "time_left_min", lambda: 10 if late else 50)
    ev, _pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: late.append(k), ends=SH.StillsHeld)
    assert _looks(ev) == 1 and len(asked) == 1 and _clips(ev) == [] and PD.stills_answer(ep)[1]["why"].startswith("the job's clock"), (ev, asked)


@pytest.mark.parametrize("answer, clips", [(OK, True), (None, False)])
def test_a_closed_picture_eye_still_gets_the_one_look_the_judge_asks_for(tmp_path, monkeypatch, setting, answer, clips):
    """The picture eye's money door is shut (its worst case is every look and every re-make): the ONE look alone has its own door. Before: never asked, void, lost."""
    ep = "SFM2H" + str(clips)[0]
    monkeypatch.setattr(SH, "_picture_door", (lambda real: lambda *a, **k: dict(real(*a, **k), open=False))(SH._picture_door))
    ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: answer, ends=None if clips else SH.StillsHeld)
    assert "eye" not in _kinds(ev) and _looks(ev) == 1 and not _again(ev, ep) and abs(asked[-1] - _one_look(pl)) < 1e-6, (ev, asked)
    assert (PD.stills_answer(ep)[0], _clips(ev)) == (("pass", _kling(pl)) if clips else ("void", [])), ev


def test_with_the_look_switched_off_by_its_cell_nothing_changes(tmp_path, monkeypatch, setting):
    ep = "SFM2I"; ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, cell="FALSE")
    assert _looks(ev) == 0 and len(asked) == 1 and _clips(ev) == _kling(pl) and "switched off" in PD.stills_answer(ep)[1]["why"]


# ------------------------------------------------------------------ the whole run: owed, nothing posted, said once, and no later asking adds to it
def test_the_stopped_short_is_owed_said_once_in_plain_words_and_never_asked_about_again(monkeypatch, tmp_path, setting):
    sid = "SH202612230901"; r, row, n, sent, clips, again = _run(monkeypatch, tmp_path, setting, sid, None)
    assert r["ok"] is False and clips == [] and again == [] and len(n) == 2, (r, clips, again, n)         # RED: its clips bought, its row MADE
    assert str(row["status"]).startswith("FAILED (") and not str(row.get("made") or "").strip(), row
    assert MU.short_lost("2026-12") == 1 and SH.made_this_month(NOW) == 0                                  # its place in the month is owed
    assert not [x for x in core.store().rows("Release_Sheet") if x.get("id") == sid] and sid not in JJ.open_films()      # nothing posted, nothing waits for the judge
    mine = [x for x in sent if x[0] == "slot_skipped"]; assert len(mine) == 1, sent
    say = mine[0][1]; assert "before its clips were bought" in say and "gave no answer, even when it was asked once more" in say and "Nothing is posted" in say and "owed" in say, say
    assert not any(w in say for w in ("stills", "_", "void", "fail", sid)), say
