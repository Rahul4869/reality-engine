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


# ------------------------------------------------------------------ 3 and 4: a job cut off
def _cut_off(monkeypatch, setting, sid, mod, name, after=False):
    """One whole Short made in fake mode with the cells he ships, its job gone at mod.name (after = when that call is done). Returns its row."""
    from tests.test_m_keep_after_make import _bench, _shipped_cells
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    _shipped_cells(setting); setting("SHORTS_REVIEW_FIRST_N", "0"); setting("TWO_SCREENS_ON", "TRUE"); setting("SHORT_EYE_ON", "TRUE"); setting("SHORT_FORMAT_FORCE", "S1"); LT.calibrated("S1"); _bench("What if the Moon left tonight?"); real = getattr(mod, name)
    def gone(*a, **k):
        if after: real(*a, **k)
        raise Killed()
    monkeypatch.setattr(mod, name, gone)
    with pytest.raises(Killed): SH.run(force=True, now=NOW, episode_id=sid)
    monkeypatch.setattr(mod, name, real); return _row(sid)


def _nothing_twice(monkeypatch):
    for mod, name in ((CON, "run"), (SH, "make"), (SH, "write"), (PUB, "drive_upload")):
        monkeypatch.setattr(mod, name, lambda *a, _n=name, **k: pytest.fail(f"{_n}: judged, bought or stored twice"))


@pytest.mark.parametrize("n, mod, name, after", [(1, LAD, "enter", False), (2, SH, "_hand_over", False), (3, SP, "_await_review", True)])
def test_a_made_short_whose_job_was_cut_off_is_handed_over_an_hour_later(monkeypatch, setting, n, mod, name, after):
    sid = f"SH209912160{n}00"; row = _cut_off(monkeypatch, setting, sid, mod, name, after)
    assert row["status"] == "MADE" and SH._made(row) and str(row["file"]).startswith("drive:"), row
    _nothing_twice(monkeypatch)
    assert SH.hand_again(now=NOW + CUT - dt.timedelta(minutes=2)) == [] and _row(sid)["status"] == "MADE"      # its job may still be at it
    assert SH.hand_again(now=NOW + CUT) == [sid], _row(sid)                                          # RED: nobody ever picked it up
    assert _row(sid)["status"] == "AWAITING_APPROVAL" and _cards(sid) == [("special_ready", "OPEN")], (_row(sid), _cards(sid))      # his eye's card, once; the judge's door stands before the public as for every Short
    assert SH.hand_again(now=NOW + 2 * CUT) == [] and not _row(sid)["yt_id"] and MU.short_made("2026-12") == 1


def test_one_whose_checks_are_not_on_record_as_passed_is_kept_and_its_place_is_owed(monkeypatch, setting):
    real = SH._not_checked; monkeypatch.setattr(SH, "_not_checked", lambda gates: "not every check ran and passed (short_sound)")
    sid = "SH209912160400"; row = _cut_off(monkeypatch, setting, sid, SH, "_hand_over"); monkeypatch.setattr(SH, "_not_checked", real)
    assert row["status"] == "MADE" and row["checks"] != "pass" and MU.short_lost("2026-12") == 0, row
    _nothing_twice(monkeypatch); assert SH.hand_again(now=NOW + CUT) == []
    assert _row(sid)["status"] == SH.HANDOVER_OLD and SH._kept(_row(sid)) and (MU.short_lost("2026-12"), MU.short_made("2026-12")) == (1, 0), _row(sid)      # RED: counted as made, its place never owed
    told = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "special_held"]; assert len(told) == 1 and "1 Short is kept, not posted" in told[0]["text"] and "days ago" not in told[0]["text"], told
    SH.hand_again(now=NOW + 2 * CUT); assert len([r for r in core.store().rows("Owner_Actions") if r["kind"] == "special_held"]) == 1 and _cards(sid) == []


def test_a_made_short_publishing_has_and_other_kinds_with_the_word_are_left_alone(monkeypatch):
    t = core.iso(NOW); core.store().append("Specials", [{"ts": t, "id": "SHPUB", "kind": "short", "status": "MADE", "made": t, "checks": "pass", "file": "drive:f1"},
                                                        {"ts": t, "id": "SPX", "kind": "special", "status": "MADE", "made": t, "checks": "pass", "file": "drive:f2"}])
    REL.queue("SHPUB", NOW); assert SH.hand_again(now=NOW + CUT) == []
    assert [_row(i)["status"] for i in ("SHPUB", "SPX")] == ["MADE", "MADE"] and _cards("SHPUB") == []      # Publishing's own pass sees the first one through


def test_a_follow_up_cut_off_after_it_was_made_closes_its_order(monkeypatch):
    """Else the same order buys a second one: the end of run() closes it, and that job never came there."""
    t = core.iso(NOW); core.store().append("Specials", [{"ts": t, "id": "BRK2099", "kind": "short", "status": "MADE", "made": t, "checks": "pass", "file": "drive:f1", "follow_of": "SHH", "script": "You wake up."}])
    core.store().append("Breakout_Queue", [{"ts": core.iso(NOW - dt.timedelta(hours=9)), "video_key": "SHH", "status": "ORDERED", "plan": "1 follow-up Short", "left": 1}]); monkeypatch.setattr(SH, "_route", lambda r, *a: r)
    assert SH.hand_again(now=NOW + CUT) == ["BRK2099"]; q = core.store().rows("Breakout_Queue")[0]; assert (q["status"], q["done"]) == ("DONE", "BRK2099") and SH.order_due(NOW + dt.timedelta(hours=30)) is None, q


def test_a_short_cut_off_while_making_owes_its_place(monkeypatch, setting):
    """Proved, nothing changed: the word MAKING stays on its row, its place is owed from the start and it is a failed try once its job's hour is over."""
    row = _cut_off(monkeypatch, setting, "SH209912160500", SH, "make")
    assert row["status"] == SH.MAKING and not SH._made(row) and SH._failed(dict(row)) is SH._cut(row)
    assert (MU.short_lost("2026-12"), MU.short_made("2026-12")) == (1, 0) and not SH._cut(row, NOW + dt.timedelta(minutes=59)) and SH._cut(row, NOW + CUT)
    assert SH.hand_again(now=NOW + CUT) == [] and _row("SH209912160500")["status"] == SH.MAKING
