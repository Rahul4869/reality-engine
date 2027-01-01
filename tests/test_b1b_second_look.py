"""DESK B1b (22 Dec): the stills look said no, its named pictures were drawn again - and the OLD no stayed the recorded answer, so the film judge failed the
mended Short at the door with every clip paid. Now the pictures are looked at together ONCE more, at the same bar, and that answer is the one on record; a no
that stands stops the Short before its clips are bought; a look that could not look is void, never a yes. And the judge's own free code gates are read on the
finished file before any paid look at it. Offline (WI_FAKE=1), answers stubbed."""
import datetime as dt

import pytest

from whatifs import core, filmjudge as FJ, formats as FMT, makeup as MU, models as M, notify as NT, publicdoor as PD, shorts2 as SH, specials as SP, stranger as STRG
from whatifs.org import look as LOOK
from tests.s1j_kit import GOOD, make_film
from tests.test_job45_stills_gate import _no_design, _ready
from tests.test_s1d_clips import _d_run
from tests.test_s1d_joins import YES, _looks, _made
from tests.test_stage1b import FINE, SHOW, _kling, _own, _stills, _yes

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
NO = {"answers": _yes(figure="no"), "remake": [{"n": 2, "key": "figure", "show": SHOW}]}
OK = {"answers": _yes(), "remake": []}


def _turns(*answers): return lambda k: answers[min(k, len(answers)) - 1]          # the k-th all-pictures look gets the k-th answer (the last one again after it)
def _kinds(ev): return [e[0] for e in ev]
def _again(ev, ep): return [e for e in ev if e[0] == "still" and e[2].endswith("|look")]


# ---- THE SECOND LOOK'S ANSWER IS THE ONE ON RECORD, AND EVERY READER FOLLOWS IT ----------------------------------------------------------------------
def test_a_mended_and_now_clean_short_reaches_the_judge_as_pass(tmp_path, monkeypatch, setting):
    """BROKEN (main ad9bcee1, shorts2.py:1498, 1568-1569): the no from before the mend was recorded; film_verdict failed the mended Short on it."""
    ep = "SB1BPASS"; ev, pl, _l, _ = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(NO, OK))
    kinds = _kinds(ev); looks = [n for n, k in enumerate(kinds) if k == "look"]; again = ev.index(_again(ev, ep)[0])
    assert len(looks) == 2 and looks[0] < again < looks[1] < kinds.index("clip"), kinds                       # look, draw again, look again - and only then a clip
    assert ev[looks[1]] == ("look", len(_own(pl))) and [e[1] for e in ev if e[0] == "clip"] == _kling(pl)      # every picture of the Short in the second look; every clip bought
    a, e = PD.stills_answer(ep); assert a == "pass" and e["noes"] == [] and e["remade"] == [_own(pl)[1]] and e["first"] == ["figure"], (a, e)
    assert len(PD._rows(ep, PD.STILLS)) == 1                                                                  # one row a make, as before: the old no is never on record as an answer
    monkeypatch.undo(); _ready(monkeypatch); _no_design(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6)
    monkeypatch.setattr(PD, "record_stills", lambda *a, **k: None); _made(ep, film)                           # the made Short's record; its stills answer is the one make() wrote
    _looks(monkeypatch, [YES], ["ours"]); s, jev = FJ.film_verdict(ep, "short")
    assert s == "pass" and jev["stills"] == "pass", (s, jev)


def test_a_no_that_stands_stops_the_short_before_any_clip_is_bought(tmp_path, monkeypatch, setting):
    ep = "SB1BNO"; ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(NO), ends=SH.PictureHeld)
    assert _kinds(ev).count("look") == 2 and len(_again(ev, ep)) == 1 and "clip" not in _kinds(ev), ev         # one mend, one second look, no clip: never a third look
    a, e = PD.stills_answer(ep); assert a == "fail" and e["noes"] == ["figure"] and e["remade"] == [_own(pl)[1]], (a, e)
    assert SH._STEPS_SEEN[ep]["stills"] == "h"                                                                 # the month's pass rate counts it held at its pictures


def test_a_no_nobody_could_mend_stops_too_and_is_never_asked_twice(tmp_path, monkeypatch, setting):
    """The same pictures are never shown again for a better answer (a re-roll): the no stands, the judge would fail the Short on it for certain, no clip is bought."""
    ep = "SB1BNONE"; ev, pl, _l, _ = _stills(tmp_path, monkeypatch, setting, ep, look=_turns({"answers": _yes(style="no"), "remake": []}, OK), ends=SH.PictureHeld)
    assert _kinds(ev).count("look") == 1 and not _again(ev, ep) and "clip" not in _kinds(ev), ev
    assert PD.stills_answer(ep)[0] == "fail"


def test_a_first_yes_never_covers_pictures_drawn_after_it(tmp_path, monkeypatch, setting):
    """The look bar's points (light, depth) have pictures drawn again although the figure and the style were a yes: that yes was said of other pictures."""
    first = {"answers": _yes(light="no", depth="no", alive="no"), "remake": [{"n": 2, "key": "light", "show": SHOW}]}
    ep = "SB1BYES"; ev, pl, _l, _ = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(first, NO), ends=SH.PictureHeld)
    assert len(_again(ev, ep)) == 1 and _kinds(ev).count("look") == 2 and PD.stills_answer(ep)[0] == "fail" and "clip" not in _kinds(ev), ev
    ep = "SB1BYES2"; ev, pl, _l, _ = _stills(tmp_path / "b", monkeypatch, setting, ep, look=_turns(first, first))
    assert PD.stills_answer(ep)[0] == "pass" and [e[1] for e in ev if e[0] == "clip"] == _kling(pl), ev         # the look bar's points mend pictures, they never hold (JOB 45)


# ---- A LOOK THAT COULD NOT LOOK: VOID, NEVER A YES, NEVER THE OLD NO; ASKED ONCE MORE, THEN NO CLIP ---------------------------------------------------------------
@pytest.mark.parametrize("how", ["none", "unreadable", "raises", "slow", "clock"])
def test_a_second_look_that_could_not_look_is_void_and_buys_no_clip(tmp_path, monkeypatch, setting, how):
    """MOVED BY MEND 2 (the read of pull request 56): it bought every clip of a Short the judge below never passes; now the look is asked once more, and
    without an answer the Short stops before its clips (tests/test_fm2_void_look.py)."""
    ep = "SB1BV" + how.upper(); real = SH._stills_eye; n = []
    def second(k):
        if k == 1: return NO
        if how == "raises": raise RuntimeError("timed out")
        return None if how == "none" else {"answers": {"figure": "perhaps"}}
    def eye(paths, e, roles=None):
        n.append(e); return SH.PICTURE_SLOW if how == "slow" and len(n) == 2 else real(paths, e, roles)
    monkeypatch.setattr(SH, "_stills_eye", eye)
    late, one = [], SH._picture_eye
    if how == "clock":                                                                                        # the job's clock runs out while the picture is drawn again
        monkeypatch.setattr(SH, "time_left_min", lambda: 10 if late else 50)
        monkeypatch.setattr(SH, "_picture_eye", lambda *a: (one(*a), late.extend(n))[0])
    ev, pl, _l, _ = _stills(tmp_path, monkeypatch, setting, ep, look=second, ends=SH.StillsHeld)
    a, e = PD.stills_answer(ep)
    assert a == "void" and e["why"] and e["remade"] == [_own(pl)[1]] and len(n) == (1 if how == "clock" else 3), (a, e, n)
    assert "clip" not in _kinds(ev), ev
    monkeypatch.undo(); _ready(monkeypatch); _no_design(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6)
    monkeypatch.setattr(PD, "record_stills", lambda *a, **k: None); _made(ep, film)
    seen = _looks(monkeypatch, [YES], ["ours"]); s, jev = FJ.film_verdict(ep, "short"); assert s == "void" and seen == [] and "stills answer is void" in jev["why"], (s, jev)


@pytest.mark.parametrize("at", ["while a picture is drawn again", "at the second look"])
def test_a_crash_between_the_two_looks_leaves_neither_the_old_no_nor_a_yes(tmp_path, monkeypatch, setting, at):
    """GitHub stops the job between the two looks (KeyboardInterrupt: nothing in make() catches it): no answer is on record, and no answer is void."""
    ep = "SB1BCRASH"; real = SH._stills_eye; n = []
    def eye(paths, e, roles=None):
        n.append(e)
        if len(n) == 2: raise KeyboardInterrupt
        return real(paths, e, roles)
    monkeypatch.setattr(SH, "_stills_eye", eye)
    if at == "while a picture is drawn again":
        real_eye = SH._picture_eye
        def one(*a):
            if n: raise KeyboardInterrupt
            return real_eye(*a)
        monkeypatch.setattr(SH, "_picture_eye", one)
    ev, _pl, _l, _ = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(NO, OK), ends=KeyboardInterrupt)
    assert PD._rows(ep, PD.STILLS) == [] and PD.stills_answer(ep) == ("void", {}) and "clip" not in _kinds(ev), ev


def test_a_file_mend_whose_new_pictures_stay_a_no_buys_no_clip_and_the_short_is_held_as_it_was_made(tmp_path, monkeypatch, setting):
    """make() again for a file mend: a no that stands raises inside it; _file_mend holds the Short as made (its own except) - the clips of the mend are not bought."""
    ep = "SB1BFILE"; turn = {"n": 0}
    def look(_k): turn["n"] += 1; return OK if turn["n"] == 1 else NO                                          # the first make passes; the mend's looks both say no
    with pytest.raises(SH.PictureHeld):
        try: _stills(tmp_path, monkeypatch, setting, ep, look=look, redo={1: SH.PICTURE_MOVES})
        finally: rows = [r["status"] for r in PD._rows(ep, PD.STILLS)]
    assert rows == ["pass", "fail"] and turn["n"] >= 2, (rows, turn)


# ---- THE MONEY: THE SAME DOOR, THE SAME MARK, THE SHORT'S OWN BILL ------------------------------------------------------------------------------------
def test_the_second_look_is_in_the_one_question_the_money_door_is_asked_and_is_booked_on_the_short(tmp_path, monkeypatch, setting):
    marks = []; real = SH._stills_eye
    monkeypatch.setattr(SH, "_stills_eye", lambda paths, ep, roles=None: (marks.append((getattr(core.COST_MARK, "name", ""), ep)), real(paths, ep, roles))[1])
    ep = "SB1BMONEY"; _ev, pl, _l, asked = _stills(tmp_path, monkeypatch, setting, ep, look=_turns(NO, OK))
    assert marks == [(SH.PICTURE_MEND, ep)] * 2 and len(asked) == 1, (marks, asked)                           # both looks marked and booked alike; the door asked ONCE, before the first
    from whatifs import media as MD
    n, u = len(_own(pl)), SH.S("USD_INR", float); per_in, per_out = M._flash_cells()      # the price of the day, as the code counts it (Google's doubled from 1 January 2027)
    one, eye, pic = (n * per_in + per_out) * 4000 / 1e6 * u, (per_in + per_out) * 4000 / 1e6 * u, MD.still_usd(*SH._still_size()) * u
    before = n * ((2 + SH.PICTURE_FIX_TRIES) * eye + (1 + SH.PICTURE_FIX_TRIES) * pic) + one + SH.STILLS_LOOK_MOST * (pic + eye)      # what main asked the door for: every picture's own looks, ONE look over all of them, its re-makes
    assert abs(asked[0] - (before + one)) < 1e-6, (asked, before, one)                                       # and now the second look with them, at the same price


# ---- run(): THE PLACE IS OWED, NOTHING IS POSTED, SAID ONCE --------------------------------------------------------------------------------------------
def _vision(*looks):
    """models.ask_vision for a whole run: every picture fine, the all-pictures looks answered in turn (the last one again after it)."""
    n = []
    def ask(system, prompt, images, episode=None, **k):
        if "pictures made for ONE short vertical video" in prompt: n.append(episode); return looks[min(len(n), len(looks)) - 1]
        return FINE
    return ask, n


def _run(monkeypatch, tmp_path, setting, sid, *looks):
    _d_run(monkeypatch, tmp_path, setting); setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_STILLS_LOOK_ON", "TRUE")
    ask, n = _vision(*looks); monkeypatch.setattr(M, "ask_vision", ask); sent = []; clips = []; again = []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append((kind, text, k.get("dedupe_key"))))
    from whatifs import looks as LK
    real = LK.clip; monkeypatch.setattr(LK, "clip", lambda *a, **k: (clips.append(a[2]), real(*a, **k))[1])
    monkeypatch.setattr(SH, "_make_again", lambda *a, **k: again.append(1))
    r = SH.run(force=True, publish=True, now=NOW, episode_id=sid)
    return r, next(x for x in core.store().rows("Specials") if x.get("id") == sid), n, sent, clips, again


def test_the_stopped_short_is_owed_not_posted_and_said_once_in_plain_words(monkeypatch, tmp_path, setting):
    sid = "SH202612230601"; r, row, n, sent, clips, again = _run(monkeypatch, tmp_path, setting, sid, NO)
    assert r["ok"] is False and clips == [] and again == [] and len(n) == 2, (r, clips, again, n)               # no clip bought, the make never tried again on it
    assert str(row["status"]).startswith("FAILED (") and "one set" in row["status"] and not str(row.get("made") or "").strip(), row
    assert MU.short_lost("2026-12") == 1 and SH.made_this_month(NOW) == 0                                        # a lost place: the month owes it
    assert not [x for x in core.store().rows("Release_Sheet") if x.get("id") == sid]                            # nothing posted
    mine = [x for x in sent if sid in str(x[2]) or "pictures" in x[1]]; assert len(mine) == 1 and mine[0][0] == "slot_skipped", sent
    say = mine[0][1]; assert "before its clips were bought" in say and "Nothing is posted" in say and "owed" in say and "the figure is not drawn the same" in say, say
    assert not any(w in say for w in ("stills", "_", "void", "fail", sid)), say                                  # plain words, never the code's


# ---- run(): THE JUDGE'S FREE CODE GATES ON THE MADE FILE COME BEFORE ANY PAID LOOK AT IT ---------------------------------------------------------------
def _paid(monkeypatch):
    """The two paid looks at a finished film, counted: the look bar's and the stranger's."""
    seen = []; lk, sg = LOOK.run, STRG.look
    monkeypatch.setattr(LOOK, "on", lambda: True)
    monkeypatch.setattr(LOOK, "run", lambda *a, **k: (seen.append("look bar"), lk(*a, **k))[1]); monkeypatch.setattr(STRG, "look", lambda *a, **k: (seen.append("stranger"), sg(*a, **k))[1]); return seen


def test_a_film_the_judge_must_fail_for_free_is_held_before_any_paid_look_at_it(monkeypatch, tmp_path, setting):
    """Before: the look bar (Rs 13 at most) and the stranger (Rs 5.12) were paid on it, his card said his silence posts it, and the judge failed it for free a day later."""
    seen = _paid(monkeypatch); monkeypatch.setattr(FJ, "measures", lambda path, script="": (seen.append("gates"), dict(GOOD, length_s=40.2, last_shot_s=6.0))[1])
    sid = "SH202612230701"; r, row, _n, sent, clips, _again = _run(monkeypatch, tmp_path, setting, sid, OK)
    assert seen == ["gates"] and clips, seen                                                                    # the free gates alone: no paid look
    assert row["status"] == "FILE_HELD (film_pace)" and SH._file_held(row) and MU.short_lost("2026-12") == 1, row
    said = [t for k, t, _d in sent if k == "special_held"]; assert len(said) == 1 and "its length 40.2 s (45 to 75)" in said[0] and "its last shot 6 s (at most 4.1)" in said[0] and SP.SHORT_CHECK_WORDS["film_pace"] in said[0], said
    assert "could not run" not in said[0] and "film_pace" not in said[0] and "length_s" not in said[0], said[0]
    assert not [x for x in core.store().rows("Release_Sheet") if x.get("id") == sid]


def test_a_film_inside_the_gates_goes_on_to_its_paid_looks_after_them(monkeypatch, tmp_path, setting):
    seen = _paid(monkeypatch); monkeypatch.setattr(FJ, "measures", lambda path, script="": (seen.append("gates"), dict(GOOD))[1])
    _r, row, _n, _sent, _c, _a = _run(monkeypatch, tmp_path, setting, "SH202612230801", OK)
    assert seen[0] == "gates" and seen.count("gates") == 1 and "look bar" in seen and "stranger" in seen, seen
    assert "film_pace" not in row["status"], row["status"]


def test_the_gates_are_the_judges_own_and_a_film_that_cannot_be_measured_keeps_todays_road(monkeypatch, tmp_path):
    good, short = make_film(tmp_path / "g.mp4", 60, shot=1.6), make_film(tmp_path / "s.mp4", 30, shot=1.6); script = " ".join(["word"] * 174)
    assert SH._film_pace(good, script, "D", "SB1BG") == []
    bad = SH._film_pace(short, script, "D", "SB1BG"); assert [f for f, _e in bad] == ["film_pace"] and "its length 30 s (45 to 75)" in bad[0][1], bad
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(GOOD, fade=None)); assert SH._film_pace(good, script, "D", "SB1BG") == [("film_pace", "its ending could not be read for a fade")]      # not read is a miss for the judge, and is never told as a fade
    monkeypatch.undo(); assert SH._film_pace(short, script, "A", "SB1BG") == [] and not FMT.pace("A")                               # a form the judge's table was not made for: as before
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no ffmpeg"))); assert SH._film_pace(short, script, "D", "SB1BG") == []


def test_every_gate_of_the_judge_has_plain_words_and_the_missing_number_fails():
    assert set(SH.FILM_PACE_SAYS) == set(FJ.GATES) - {"frame0_light"} | {"fade"}


def test_a_first_picture_only_too_dark_for_the_judge_is_lifted_by_code_and_not_lost(monkeypatch, tmp_path):
    """The judge's floor on frame 1 is 75, the Short's own check 70: a film at 72 passed every check of ours and was failed at the door. The lift of STAGE 1B J7 mends it (Rs 0)."""
    from whatifs.org import shortseat as SEAT
    monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD, frame0_light=72.0))
    monkeypatch.setattr(SEAT, "light_of", lambda p: {"ok": True, "luma": 72.0, "luma_min": 70, "contrast": 40.0, "contrast_min": 18})
    bad = SH._film_pace(str(tmp_path / "x.mp4"), "", "D", "SB1BL"); assert [f for f, _e in bad] == ["short_first"], bad
    knobs, left = SH._code_fix({"failed": bad}, {}); assert left == [] and 72.0 + knobs["lift"] >= SH.first_floor({"luma_min": 70}), (knobs, left)


def test_the_judge_and_the_question_did_not_move(monkeypatch):
    from tests.test_m4_design_look import RUN2_MODEL, RUN2_VERSION
    monkeypatch.setattr(FJ, "_model", lambda: RUN2_MODEL); assert FJ.version() == RUN2_VERSION == "c04ef0628d56"
