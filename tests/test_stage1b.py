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


# ---- J7 (rest): the faults of the finished file the CODE can mend are mended with every paid picture and clip kept (Rs 0) -------------------------
import os

import numpy as np

from whatifs import media as MD, shortab as AB

DARK = "frame 1 is too dark or too flat for a phone in daylight: mean grey {} (at least 70), spread 40 (at least {})"
FADES = "the first fifth of a second is only -40 dBFS loud (at least -30): it fades in"

def test_j7_each_fault_the_code_can_mend_names_its_knob_and_the_rest_is_left_whole(setting):
    fix = lambda *f: SH._code_fix({"failed": list(f)}, {})
    assert fix(("short_first", DARK.format(66, 20))) == ({"lift": round(SH.first_floor({"luma_min": 70}) - 66 + 0.6, 1)}, [])      # to the judge's own floor + margin
    assert fix(("short_first", DARK.format(66, 50)))[0] == {} and fix(("short_first", DARK.format(20, 20)))[0] == {}      # flat: a lift cannot mend it; too dark to lift
    assert fix(("short_sound", FADES + "; the first second clips (0.2 dBFS); the Short is -20 LUFS loud, outside -16 to -12 (recorded, no hold)"))[0] == {"head_db": 11.0, "gain_db": -1.7}
    assert fix(("short_sound", FADES + "; the guide's first word starts at 1.8 s (inside 1 s)"))[0] == {}      # a late word: not mended by code
    lo, hi = AB.BED_UNDER; under = SH.S("SHORT_BED_UNDER_DB", float)
    assert fix(("short_bed", f"the bed is 3 dB under the voice (from {lo:g} to {hi:g} dB)"))[0] == {"bed_under": round(under + under - 3, 1)}
    assert fix(("short_bed", "an accent on 3 of 5 scene changes (every one)"))[0] == {}
    k = fix(("short_type", "the captions are 3.5% of the frame height (at least 4%); the font named Anton, as libass drew it here: capitals 0.5 of the font size, a letter 30 wide"))[0]
    assert k == {"type_k": round(4 / 3.5 * 1.08, 3)}, k
    assert fix(("short_type", "its caption font was missing when it was drawn, so its words are in a stand-in font"))[0] == {}
    knobs, left = fix(("short_bed", f"the bed is 30 dB under the voice (from {lo:g} to {hi:g} dB)"), ("short_stranger", "x"))
    assert set(knobs) == {"bed_under"} and left == [("short_stranger", "x")]

def _on_disk(wd, pl):
    os.makedirs(wd, exist_ok=True)
    for s in pl["shots"]:
        if s["src"] not in ("same", "loop"): open(os.path.join(wd, f"c{s['i']}.mp4"), "wb").close()

def test_j7_a_hold_only_for_faults_the_code_mends_is_made_again_from_its_paid_clips_paying_only_its_second_look(tmp_path, monkeypatch, setting):
    pl = {"shots": [dict(s) for s in PLAN["shots"]], "seconds": 12}; wd = str(tmp_path / "w"); _on_disk(wd, pl)
    gf = {"ok": False, "failed": [("short_first", DARK.format(66, 20)), ("short_bed", f"the bed is 3 dB under the voice (from {AB.BED_UNDER[0]:g} to {AB.BED_UNDER[1]:g} dB)")]}
    seen, asked = [], []
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    monkeypatch.setattr(SH, "_budget_ok", lambda est: (asked.append(est), (True, ""))[1])
    monkeypatch.setattr(SH, "make", lambda sc, v, pl_, ep, wd_, brk=False, redo=None: (seen.append((redo, dict(pl_.get("mend") or {}))), {"path": "m.mp4"})[1])
    from whatifs import stranger as STRG
    assert SH._file_mend({}, {}, pl, "SHJ7A", wd, False, gf, None, "A") == {"path": "m.mp4"}
    assert seen == [({}, {"lift": SH._code_fix(gf, {})[0]["lift"], "bed_under": SH._code_fix(gf, {})[0]["bed_under"]})], seen      # nothing made again, the knobs on the plan
    assert asked == [STRG.inr(12.0)], asked                                                            # the money door: its second look alone
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); os.remove(os.path.join(wd, "c3.mp4"))
    assert SH._file_mend({}, {}, pl, "SHJ7B", wd, False, gf, None, "A") is None and len(seen) == 1      # a paid clip not on disk: a make would buy it - held as before

def test_j7_scenes_to_remake_and_a_bed_miss_are_mended_in_one_make(tmp_path, monkeypatch, setting):
    pl = {"shots": [{"i": 0, "src": "picture", "scene": 0, "picture": "a", "start": 0, "end": 4}, {"i": 1, "src": "picture", "scene": 1, "picture": "b", "start": 4, "end": 8}], "seconds": 8}
    gf = {"ok": False, "failed": [("short_stranger", "x"), ("short_bed", f"the bed is 30 dB under the voice (from {AB.BED_UNDER[0]:g} to {AB.BED_UNDER[1]:g} dB)")]}
    seen = []
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); monkeypatch.setattr(SH, "time_left_min", lambda: None); monkeypatch.setattr(SH, "_budget_ok", lambda est: (True, ""))
    monkeypatch.setattr(SH, "make", lambda sc, v, pl_, ep, wd_, brk=False, redo=None: (seen.append((redo, set(pl_.get("mend") or {}))), {"path": "m.mp4"})[1])
    assert SH._file_mend({}, {}, pl, "SHJ7C", str(tmp_path), False, gf, {"answer": {"mismatch": [2], "defects": []}}, "A") == {"path": "m.mp4"}
    assert seen == [({1: SH.PICTURE_NOT_SHOWN.format(picture="b")}, {"bed_under"})], seen
    gf2 = {"ok": False, "failed": [("short_stranger", "x"), ("short_bed", "an accent on 3 of 5 scene changes (every one)")]}
    monkeypatch.setattr(SH, "_FILE_MENDED", set())
    assert SH._file_mend({}, {}, pl, "SHJ7D", str(tmp_path), False, gf2, {"answer": {"mismatch": [2], "defects": []}}, "A") is None and len(seen) == 1      # a fault nobody mends: held as before

def test_j7_the_lift_raises_frame_one_on_the_made_file_and_buys_nothing(tmp_path, monkeypatch, setting):
    on(setting); ep = "SHJ7LIFT"
    made, pl, m = _make(tmp_path, monkeypatch, ep, 100)
    before = SEAT.light_of(m["path"])["luma"]
    monkeypatch.setattr(MD, "still", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a picture bought")))
    monkeypatch.setattr(MD, "animate", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a clip bought")))
    pl["mend"] = {"lift": 20.0}
    from tests.test_pr14_short_pictures import film
    sc = film(); wd = os.path.dirname(m["path"]); v = SH.voice(sc, ep, wd)
    m2 = SH.make(sc, v, pl, ep, wd, redo={})
    after = SEAT.light_of(m2["path"])["luma"]
    assert m2["clips"] == 0 and m2["pictures"] == 0 and m2["parts"]["lift"] == 20.0 and 16 <= after - before <= 24, (before, after, m2["clips"], m2["pictures"])

def test_j7_the_first_second_is_raised_or_lowered_by_code_on_the_mix_and_its_stems_alike(tmp_path):
    import soundfile as sf
    r = 48000; t = np.arange(r * 2) / r; y = 0.3 * np.sin(2 * np.pi * 220 * t); y[: int(r * 0.2)] *= 0.05      # a mix whose first fifth fades in
    mix, stem = str(tmp_path / "mix.wav"), str(tmp_path / "mix_bed.wav")
    sf.write(mix, np.stack([y, y], 1).astype(np.float32), r); sf.write(stem, y.astype(np.float32), r, subtype="FLOAT")
    db = lambda p, a, b: 20 * np.log10(np.sqrt(np.mean(sf.read(p, always_2d=True)[0][int(a * r):int(b * r)] ** 2)) + 1e-12)
    h0, t0 = db(mix, 0, 0.2), db(mix, 1, 2)
    SH._mend_sound(mix, {"head_db": 12.0}, [stem])
    assert 11 <= db(mix, 0, 0.2) - h0 <= 13 and abs(db(mix, 1, 2) - t0) < 0.05 and 11 <= db(stem, 0, 0.2) - h0 <= 13, (db(mix, 0, 0.2), h0)
    assert sf.info(stem).subtype == "FLOAT" and sf.info(mix).subtype == "PCM_16"                     # each file keeps its own kind
    SH._mend_sound(mix, {"gain_db": -2.0}); assert abs(db(mix, 1, 2) - (t0 - 2.0)) < 0.1

def test_j7_words_measured_too_small_are_drawn_larger_by_code(tmp_path):
    pl = {"captions": {"words": 2}, "scenes": [{"start": 0.0, "end": 4.0, "label": "", "role": "arrive"}], "seconds": 4.0, "loop_at": 4.0, "top_s": 2.0}
    size = lambda p: int([ln for ln in open(AB.ass({"units": []}, str(tmp_path / "c.ass"), p, 1080, 1920), encoding="utf-8").read().splitlines() if ln.startswith("Style: Cap,")][0].split(",")[2])
    a = size(dict(pl)); b = size(dict(pl, mend={"type_k": 1.3}))
    assert b >= a * 1.25, (a, b)
