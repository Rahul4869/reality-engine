"""STAGE 1B (19 Dec 2026; F11_F12_AUDIT_19DEC v2 and DUET/F12_JUDGE_SIDE_19DEC.md gaps J1-J9): a Short the code can mend is mended, never thrown away.
J3: frame 1's picture is measured against the FILM JUDGE's own floor (filmjudge.GATES["frame0_light"], 75) + the margin before any clip is bought -
before, 70 + 3 = 73 passed a picture the judge then failed after every clip was paid. F11 change 5: a frame 1 still under it after its one remake is
lifted by code to the floor (Rs 0) before it is failed. J8: every made or held Short carries its steps (first try / after a mend / held) and the
dashboard says the month's pass rate per step. Fake mode, no keys, no network."""
import cv2

from tests.test_third_margin import _make, _striped
from tests.test_pr14_short_pictures import on
from whatifs import filmjudge as FJ, shorts2 as SH
from whatifs.org import shortseat as SEAT


def test_j3_the_floor_before_clips_is_the_film_judges_own_plus_the_margin():
    assert FJ.GATES["frame0_light"][0] == 75.0
    assert SH.first_floor({"luma_min": 70.0}) == 75.0 + SEAT.FIRST_MARGIN       # the judge's floor, not the Short's 70
    assert SH.first_floor({"luma_min": 80.0}) == 80.0 + SEAT.FIRST_MARGIN       # a higher cell of his still wins

def test_j3_a_first_picture_the_judge_would_fail_is_made_again_before_its_clip(tmp_path, monkeypatch, setting):
    on(setting); at = 74                                                       # over 70 + 3 (kept before), under the judge's 75
    made, pl, m = _make(tmp_path, monkeypatch, "SHJ3A", at)
    assert "SHJ3A|0|light" in made and m["first"]["remade"], (made[:3], m["first"])
    assert m["first"]["luma"] >= SH.first_floor(m["first"]) - 0.05, m["first"]

def test_change5_a_frame_one_still_dark_after_its_remake_is_lifted_by_code_and_nothing_more_is_bought(tmp_path, monkeypatch, setting):
    on(setting); from whatifs import media as MD
    made = []; real = MD.still
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        made.append(seed); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed in ("SHJ3B|0", "SHJ3B|0|light"): cv2.imwrite(path, _striped(h, w, 72))      # the remake in clear light is still at 72: ok for 70, under 78
        return path, None
    monkeypatch.setattr(MD, "still", still)
    import os
    from tests.test_pr14_short_pictures import film
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, "SHJ3B", wd); pl = SH.plan(sc, v["timeline"], "S1")
    m = SH.make(sc, v, pl, "SHJ3B", wd)
    new = len([s for s in pl["shots"] if s["src"] != "loop"])
    assert made.count("SHJ3B|0|light") == 1 and m["pictures"] == new + 1, (made[:4], m["pictures"])      # one remake, no third picture bought
    assert m["first"].get("lifted") and m["first"]["luma"] >= SH.first_floor(m["first"]) - 0.05, m["first"]
    f1 = SEAT.light_of(m["path"]); assert f1["luma"] >= FJ.GATES["frame0_light"][0], (m["first"], f1)       # the finished file's frame 1 clears the judge's gate


# ---- J8: the pass rate per step -------------------------------------------------------------------------------------------------------------------
import datetime as dt, json
from whatifs import core, dash as DS, publicdoor as PD

DEC = dt.datetime(2026, 12, 19, 6, 0, tzinfo=dt.timezone.utc)


def test_j8_a_made_short_carries_on_its_row_how_it_passed_each_step(setting, monkeypatch):
    from tests.test_v12_short import _quiet, _bench
    _quiet(monkeypatch); _bench("What if the Moon left tonight?"); setting("SHORTS_REVIEW_FIRST_N", "0"); setting("SHORT_FORMAT_FORCE", "A")
    ep = "SH209912199101"; monkeypatch.setattr(PD, "may_start", lambda *a, **k: (True, ""))      # a calibrated judge (its own tests: tests/test_m_judge_ready.py)
    r = SH.run(force=True, publish=True, now=dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc), episode_id=ep)      # as tests/test_joinb.py (before the judge door)
    row = next(x for x in core.store().rows("Specials") if x["id"] == ep)
    st = json.loads(row.get("steps") or "{}")
    assert r.get("ok") and row.get("made"), (r, row.get("status"))
    assert set(st) >= {"text", "gate", "stills", "file"} and set(st.values()) <= set(SH.STEP_CODES), st

def test_j8_step_and_put_write_the_steps_column():
    assert "steps" in core.TABS["Specials"]
    SH.step("SHJ8B", "text", "m"); SH.step("SHJ8B", "gate", "1"); SH.step("SHJ8B", "gate", "h"); SH.step("SHJ8B", "nonsense", "1"); SH.step("SHJ8B", "file", "x")
    SH._put({"ts": "2026-12-19T06:00:00Z", "id": "SHJ8B", "kind": "short", "status": "HELD (short_open)"})
    row = next(x for x in core.store().rows("Specials") if x["id"] == "SHJ8B")
    assert json.loads(row["steps"]) == {"text": "m", "gate": "h"}, row["steps"]      # the later mark of a step replaces the earlier; unknown names and codes are dropped

def test_j8_the_dashboard_says_the_months_pass_rate_per_step_from_the_rows(monkeypatch):
    st = core.store(); mk = lambda i, steps, ts="2026-12-1{}T06:00:00Z": {"ts": ts.format(i), "id": f"SHJ8P{i}", "kind": "short", "status": "MADE", "steps": json.dumps(steps)}
    st.append("Specials", [mk(1, {"text": "1", "gate": "1", "stills": "1", "file": "1"}), mk(2, {"text": "m", "gate": "1", "stills": "m", "file": "h"}),
                           mk(3, {"text": "h"}), mk(4, {"text": "1"}, ts="2026-11-1{}T06:00:00Z")])      # the fourth is last month's: not counted
    PD.record("SHJ8P1", "pass", digest="a"); PD.record("SHJ8P2", "fail", digest="b"); PD.record("SHJ8P2", "pass", digest="c")
    line = DS._pass_line(DEC)
    assert line == ("Shorts passed this month: script checks 1 of 3 first time, 1 after a mend, 1 held; short gate 2 of 2 first time; "
                    "pictures 1 of 2 first time, 1 after a mend; finished file 1 of 2 first time, 1 held; film judge 1 of 2 first time, 1 after a mend."), line

def test_j8_no_short_with_a_step_this_month_says_nothing():
    assert DS._pass_line(dt.datetime(2031, 1, 5, tzinfo=dt.timezone.utc)) == ""


# ---- J7: the file mend buys again only the shots short_moving found frozen ----------------------------------------------------------------------
PLAN = {"shots": [{"i": 0, "src": "picture", "start": 0, "end": 2.5}, {"i": 1, "src": "picture", "start": 2.5, "end": 5.0},
                  {"i": 2, "src": "same", "of": 1, "start": 5.0, "end": 6.0}, {"i": 3, "src": "picture", "start": 6.0, "end": 9.0},
                  {"i": 4, "src": "picture", "type": "still", "start": 9.0, "end": 11.0}, {"i": 5, "src": "loop", "start": 11.0, "end": 12.0}]}
FROZEN = "6 of 24 half seconds of the Short do not move (75% moves; a Short moves in every second): nothing changes at {} s"

def test_j7_the_frozen_seconds_name_the_shots_made_again_and_nothing_else():
    gf = {"failed": [("short_moving", FROZEN.format("3, 3.5, 5.5"))]}
    assert SH._file_redo(gf, None, PLAN) == {1: SH.PICTURE_MOVES}, SH._file_redo(gf, None, PLAN)      # 5.5 s is a later view of shot 2's scene: its own shot

def test_j7_a_frozen_second_a_new_clip_cannot_mend_keeps_the_hold_as_before():
    for at in ("9.5", "11.2"):                                                   # a code-moved still, the free loop
        assert SH._file_redo({"failed": [("short_moving", FROZEN.format(at))]}, None, PLAN) == {}, at
    assert SH._file_redo({"failed": [("short_moving", FROZEN.format("3")), ("short_sound", "late")]}, None, PLAN) == {}      # another fault: held, nothing bought (as before)
