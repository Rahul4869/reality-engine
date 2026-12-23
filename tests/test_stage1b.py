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
    assert set(st) >= {"text", "gate", "stills", "file"} and {v for k, v in st.items() if k in SH.STEP_NAMES} <= set(SH.STEP_CODES) and st["scripts"] == 3, st      # beside the steps: how many scripts were written (the open rows, row 6)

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
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1])      # desk A3: the stand-in takes the run's day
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
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); monkeypatch.setattr(SH, "time_left_min", lambda: None); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))      # desk A3: the stand-in takes the run's day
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


# ---- J4/J5: every picture still of a Short is made and judged BEFORE any clip money (the stills pass, ONE look over all of them, the clips pass) ----
import hashlib

import pytest

from whatifs import models as M

FINE = {"shows": True, "clean": True, "why": "fine"}
WHY = "the man in picture 2 wears a blue coat with six buttons"
SHOW = "the same low-poly man in the red coat, seen from the side in warm light"


class _Captions(Exception):
    """Raised where make() draws its captions: every picture and clip is made by then."""


def _yes(**no): return dict({k: "yes" for k in SH.stills_asked()}, **no)

def _stills(tmp_path, monkeypatch, setting, ep, look=None, eye=None, redo=None, cell="TRUE", door=None, ends=None):
    """A fake Short (format S1: one made picture a sight) made to its captions - twice when `redo` is given (the second time with it). Returns
    (events, plan, log lines); the events of the LAST make, in order: ('still', shot, seed, words, sha of the file), ('eye', shot), ('look', pictures
    shown), ('clip', shot). look(k) = the answer of the k-th all-stills look (None: every question yes); eye(shot, n) = the picture eye's n-th answer.
    ends = what the first make must raise instead of reaching its captions (DESK B1b: PictureHeld, a no that stands)."""
    on(setting); setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_STILLS_LOOK_ON", cell)
    from tests.test_pr14_short_pictures import film
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd, exist_ok=True); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    ev, lines, asked = [], [], []; real, anim, real_log = MD.still, MD.animate, SH.log
    idx = lambda p: int(os.path.basename(str(p))[1:-4])
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        cv2.imwrite(path, _striped(h, w, 90 + len(ev) % 40))      # clear light (frame 1 is never made again for it); every picture its own grey
        ev.append(("still", idx(path), seed, prompt, hashlib.sha1(open(path, "rb").read()).hexdigest())); return path, None
    def animate(*a, **k): ev.append(("clip", idx(a[1]))); return anim(*a, **k)
    def vision(system, prompt, images, episode=None):
        if "1. shows - does the picture" in prompt:
            i = [e for e in ev if e[0] == "still"][-1][1]; ev.append(("eye", i))      # a picture is looked at right after it is made
            return eye(i, ev.count(("eye", i))) if eye else FINE
        assert "pictures made for ONE short vertical video" in prompt, prompt[:90]
        ev.append(("look", len(images))); return look(sum(1 for e in ev if e[0] == "look")) if look else {"answers": _yes(), "remake": []}
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate); monkeypatch.setattr(M, "ask_vision", vision)
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append((a[0] if a else k.get("level", "INFO"), str(m))), real_log(m, *a, **k))[1])
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), door or (True, ""))[1])      # desk A3: the stand-in takes the run's day
    stop = lambda *a, **k: (_ for _ in ()).throw(_Captions())
    monkeypatch.setattr(SH, "_ass", stop); monkeypatch.setattr(AB, "ass", stop)
    with pytest.raises(ends or _Captions): SH.make(sc, v, pl, ep, wd)
    if redo is not None:
        del ev[:]
        with pytest.raises(_Captions): SH.make(sc, v, pl, ep, wd, redo=redo)
    return ev, pl, lines, asked

def _own(pl): return [s["i"] for s in pl["shots"] if s["src"] == "picture"]
def _kling(pl): return [s["i"] for s in pl["shots"] if s["src"] == "picture" and s["type"] == "kling"]

def test_j4_a_still_the_all_stills_look_fails_is_made_again_before_any_clip_is_bought(tmp_path, monkeypatch, setting):
    """BROKEN (19 Dec): make() bought still, clip, still, clip - a picture that fell out of the set was seen only on the finished film, every clip paid."""
    ep = "SHJ4A"
    ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=lambda k: {"answers": _yes(figure="no"), "why": WHY, "remake": [{"n": 2, "key": "figure", "show": SHOW, "why": WHY}]} if k == 1 else {"answers": _yes(), "remake": []})
    own = _own(pl); k = own[1]; kinds = [e[0] for e in ev]; at = kinds.index("look"); clip0 = kinds.index("clip")
    again = [n for n, e in enumerate(ev) if e[0] == "still" and e[2] != f"{ep}|{e[1]}"]
    assert [e[2] for e in ev[:at] if e[0] == "still"] == [f"{ep}|{i}" for i in own], ev[:at]      # every picture of the Short is made before the look ...
    assert ev[at] == ("look", len(own)) and kinds.count("look") == 2, ev[at]                      # ... which is ONE look over all of them together | MOVED BY DESK B1b: 2 (it was 1) - and one more after the mend (tests/test_b1b_second_look.py)
    assert len(again) == 1 and ev[again[0]][1:3] == (k, f"{ep}|{k}|look") and at < again[0] < clip0, (again, at, clip0)      # still 2 alone is made again, once, before any clip
    first = next(e for e in ev if e[0] == "still" and e[1] == k)
    assert ev[again[0]][3] == first[3] + f" {SHOW}." and not any("six buttons" in e[3] or "blue coat" in e[3] for e in ev if e[0] == "still"), ev[again[0]][3]      # what to show; never the fault's own words
    assert ("eye", k) in ev[again[0]:clip0], ev[again[0]:clip0]                                   # the new picture passes the picture eye before its clip
    assert [e[1] for e in ev if e[0] == "clip"] == _kling(pl) and not [x for x in kinds[clip0:] if x != "clip"], kinds      # then the clips, nothing else after the first
    assert hashlib.sha1(open(str(tmp_path / "w" / f"f{k}.png"), "rb").read()).hexdigest() == ev[again[0]][4] != first[4]      # its clip was bought from the new picture
    assert ("INFO", f"Short {ep}: its {len(own)} pictures looked at together before any clip - failed on the same figure; made again: picture 2 (used)") in lines, [l for l in lines if "together" in l[1]]

def test_j4_with_the_look_passing_the_paid_clips_are_the_same_in_number_and_order_as_before(tmp_path, monkeypatch, setting):
    ep = "SHJ4B"
    ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep)
    own = _own(pl); kinds = [e[0] for e in ev]
    assert [e[1] for e in ev if e[0] == "clip"] == _kling(pl) and len(_kling(pl)) == SEAT.clip_count(), ev      # what make() bought before the split, shot for shot (proved on 470e747 too)
    assert [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{i}" for i in own] and kinds.count("eye") == len(own) and kinds.count("look") == 1, ev      # the same pictures, each once
    assert kinds.index("clip") > max(n for n, x in enumerate(kinds) if x != "clip"), kinds                       # every still, every look - and only then the first clip
    assert ("INFO", f"Short {ep}: its {len(own)} pictures looked at together before any clip - they pass as one set") in lines, [l for l in lines if "together" in l[1]]

def test_j4_a_remade_still_the_picture_eye_fails_is_set_aside_and_the_one_that_passed_is_kept(tmp_path, monkeypatch, setting):
    ep = "SHJ4C"; k = {}
    def eye(i, n): return {"shows": True, "clean": False, "why": "a hand with six fingers"} if (i == k.get("i") and n == 2) else FINE
    def look(n): return {"answers": _yes(style="no"), "remake": [{"n": 3, "key": "style", "show": SHOW}]}
    monkeypatch.setattr(SH, "plan", (lambda real: lambda *a, **kw: (lambda pl: (k.update(i=_own(pl)[2]), pl)[1])(real(*a, **kw)))(SH.plan))
    ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=look, eye=eye, ends=SH.PictureHeld)
    i = k["i"]; st = [e for e in ev if e[0] == "still" and e[1] == i]
    assert [e[2] for e in st] == [f"{ep}|{i}", f"{ep}|{i}|look"] and st[0][4] != st[1][4], st
    assert hashlib.sha1(open(str(tmp_path / "w" / f"f{i}.png"), "rb").read()).hexdigest() == st[0][4]      # the picture that passed the eye is back in its place
    assert not [e for e in ev if e[0] == "clip"] and [e[0] for e in ev].count("look") == 1, ev            # MOVED BY DESK B1b: the style's no stands on the same pictures - no clip is bought on it (it was: the Short goes on, and the door failed it)
    assert ("INFO", f"Short {ep}: its {len(_own(pl))} pictures looked at together before any clip - failed on one style; made again: picture 3 (set aside: the picture eye did not pass it - the one that passed is kept)") in lines, [l for l in lines if "together" in l[1]]

@pytest.mark.parametrize("bad", ["none", "unreadable", "raises", "no picture named"])
def test_j4_a_look_that_names_no_picture_stops_nothing_and_one_without_an_answer_is_asked_once_more(tmp_path, monkeypatch, setting, bad):
    """MOVED BY MEND 2 (the read of pull request 56): a look without an answer bought every clip of a Short the film judge never passes; now it is asked once
    more and, still without one, the Short stops before its clips. An answer that names no picture stops nothing, as before."""
    ep = "SHJ4D"; void = bad != "no picture named"
    def look(n):
        if bad == "raises": raise RuntimeError("timed out")
        return {"none": None, "unreadable": {"answers": {"figure": "perhaps"}}, "no picture named": {"answers": _yes(light="no", depth="no", alive="no"), "remake": [{"n": 99, "key": "light", "show": SHOW}]}}[bad]      # MOVED BY DESK B1b: the look bar's points (it was the figure: that no now stops the Short)
    ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=look, ends=SH.StillsHeld if void else None)
    assert [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{i}" for i in _own(pl)] and [e[1] for e in ev if e[0] == "clip"] == ([] if void else _kling(pl)), ev      # nothing made again; every clip bought, or none
    assert [e[0] for e in ev].count("look") == (2 if void else 1), ev                                                                            # an answer is never asked for again; none: once more, never a third time

@pytest.mark.parametrize("why", ["on", "cell", "door"])
def test_j4_the_look_stands_behind_its_cell_and_the_picture_money_door(tmp_path, monkeypatch, setting, why):
    ep = "SHJ4E"
    ev, pl, lines, asked = _stills(tmp_path, monkeypatch, setting, ep, cell="FALSE" if why == "cell" else "TRUE", door=(False, "Rs 0 left") if why == "door" else None, ends=SH.StillsHeld if why == "door" else None)
    n = len(_own(pl)); u = SH.S("USD_INR", float); sw, sh = SH._still_size()
    look = (SH.S("PRICE_GEM_FLASH_IN", float) + SH.S("PRICE_GEM_FLASH_OUT", float)) * 4000 / 1e6 * u; pic = MD.still_usd(sw, sh) * u
    eyes = n * ((1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES) * look + (SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES) * pic)      # STAGE 1B item 3: + the last simple try
    whole = SH.STILLS_LOOKS * (n * SH.S("PRICE_GEM_FLASH_IN", float) + SH.S("PRICE_GEM_FLASH_OUT", float)) * 4000 / 1e6 * u + SH.STILLS_LOOK_MOST * (pic + look)
    assert [e[0] for e in ev].count("look") == (why == "on"), ev                                   # the cell FALSE or the door shut: no look
    if why == "door": one = asked.pop(); assert abs(one - (n * SH.S("PRICE_GEM_FLASH_IN", float) + SH.S("PRICE_GEM_FLASH_OUT", float)) * 4000 / 1e6 * u) < 1e-6, one      # MOVED BY MEND 2: a shut door is asked for that ONE look too; refused = the Short stops before its clips
    assert len(asked) == 1 and abs(asked[0] - (eyes + (0 if why == "cell" else whole))) < 1e-6, (asked, eyes, whole)      # the door is asked ONCE, for the worst case with the look and its re-makes | MOVED BY DESK B1b: + the second look after them (STILLS_LOOKS = 2)
    assert [e[1] for e in ev if e[0] == "clip"] == ([] if why == "door" else _kling(pl)), ev

def test_j4_a_file_mend_shows_the_look_every_picture_and_makes_again_only_a_picture_of_its_own(tmp_path, monkeypatch, setting):
    ep = "SHJ4F"; k = {}
    def look(n): return {"answers": _yes(same="no", light="no", depth="no"), "remake": [{"n": 1, "key": "light", "show": SHOW}, {"n": k["n"], "key": "same", "show": SHOW}]}      # MOVED BY DESK B1b: light and depth (it was the style: that no now stops the Short)
    monkeypatch.setattr(SH, "plan", (lambda real: lambda *a, **kw: (lambda pl: (k.update(i=_kling(pl)[1], n=_own(pl).index(_kling(pl)[1]) + 1), pl)[1])(real(*a, **kw)))(SH.plan))
    ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=look, redo={})
    i = k["i"]; del ev[:]; sc_ = __import__("tests.test_pr14_short_pictures", fromlist=["film"]).film(); wd = str(tmp_path / "w")
    with pytest.raises(_Captions): SH.make(sc_, SH.voice(sc_, ep, wd), pl, ep, wd, redo={i: SH.PICTURE_MOVES})
    assert [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{i}|file", f"{ep}|{i}|file|look"], ev      # picture 1's clip is paid and kept: named, never made again
    assert ("look", len(_own(pl))) in ev and [e[1] for e in ev if e[0] == "clip"] == [i], ev           # the look saw every picture of the Short; one clip bought


# ---- item 2: a Short kept ONLY because a look could not run is looked at again at later ticks (at most 3 tries, each through the money door) -------
from whatifs import contract as CON, publish as PUB, specials as SPC, stranger as STRG

VOID = "could not look: the stranger's answer could not be read"
FILE_ROWS = ("short_moving", "short_first", "short_sound", "short_variety", "short_stranger")
SCRIPT_ROWS = ("short_open", "short_plain", "short_shape", "short_kept", "short_contract", "short_psyche")


def _kept_short(monkeypatch, setting, sid, odd=None, status="HELD (short_stranger)"):
    """A made Short kept by the release rule: its film in his Drive (stand-in), both gates on the ledger - every row PASS but `odd` {check: (status,
    evidence)}. The stranger's eye is driven by the test (M.ask_video); returns the list of its calls."""
    from tests.test_v12_owner import _short8
    setting("SHORT_EYE_ON", "TRUE"); _short8(monkeypatch, setting, sid=sid)
    odd = {"short_stranger": (CON.NA, VOID)} if odd is None else odd
    t = core.iso(core.now_utc() - dt.timedelta(days=1))
    core.store().update("Specials", "id", sid, {"status": status, "made": t, "ts": t, "file": f"drive:f{sid}", "premise": "You wake up at noon", "sec": "30", "steps": "{}",
                                                "script": "You wake up at noon."})
    core.store().append("Feature_Ledger", [{"ts": t, "episode_id": sid, "stage": stg, "feature": f, "status": (odd.get(f) or (CON.PASS, "ok"))[0], "evidence": (odd.get(f) or (CON.PASS, "ok"))[1], "promise": ""}
                                           for stg, names in (("short", SCRIPT_ROWS), ("short_file", FILE_ROWS)) for f in names])
    monkeypatch.setattr(PUB, "drive_download", lambda fid, path: (open(path, "wb").write(b"film"), path)[1])
    calls = []; monkeypatch.setattr(M, "ask_video", lambda *a, **k: (calls.append(a[2]), k.get("fake"))[1])      # the stranger's fake answer: it understood the film
    return calls

def _steps(sid): return json.loads(next(r for r in core.store().rows("Specials") if r["id"] == sid).get("steps") or "{}")
def _status(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)["status"]

def test_item2_a_short_kept_only_because_the_stranger_could_not_look_is_looked_at_again_and_handed_over(monkeypatch, setting):
    """BROKEN (19 Dec): the stranger looked again only inside the making job (30 s, 90 s); kept for a look that could not run, a Short was kept for ever."""
    sid = "SH209912190901"; calls = _kept_short(monkeypatch, setting, sid)
    assert SH.relook() == [sid] and len(calls) == 1, calls                                                  # one look, at the next tick
    assert _status(sid) == "AWAITING_APPROVAL" and _steps(sid)["relook"]["tries"] == 1, (_status(sid), _steps(sid))      # handed over on the road of every checked Short
    rows = [r for r in core.store().rows("Feature_Ledger") if r["episode_id"] == sid and r["feature"] == "short_stranger"]
    assert [r["status"] for r in rows] == [CON.NA, CON.PASS], rows                                          # the look's row written again: it passed
    assert SH.relook() == [] and len(calls) == 1                                                            # handed over: never looked at again

def test_item2_after_three_void_tries_it_stays_kept_and_each_try_waits_its_hours(monkeypatch, setting):
    sid = "SH209912190902"; calls = _kept_short(monkeypatch, setting, sid)
    monkeypatch.setattr(M, "ask_video", lambda *a, **k: calls.append(a[2]))                              # the look keeps failing (no answer)
    t0 = core.now_utc()
    for n in range(1, 6):
        SH.relook(now=t0 + dt.timedelta(hours=SH.RELOOK_GAP_H * (n - 1)))
        SH.relook(now=t0 + dt.timedelta(hours=SH.RELOOK_GAP_H * (n - 1) + 1))                              # a tick inside the gap: no look
        assert len(calls) == min(n, SH.RELOOK_TRIES) and _steps(sid)["relook"]["tries"] == min(n, SH.RELOOK_TRIES), (n, calls, _steps(sid))
    assert SH.RELOOK_TRIES == 3 and _status(sid) == "HELD (short_stranger)"                              # then kept, as before

@pytest.mark.parametrize("odd", [{"short_stranger": (CON.NA, VOID), "short_moving": (CON.FAIL, "nothing changes at 3 s")},
                                 {"short_stranger": (CON.NA, VOID), "short_sound": (CON.WAIVED, "waived by the owner (late)")},
                                 {"short_stranger": (CON.NA, VOID), "short_plain": (CON.NA, "the seat is switched off")}])
def test_item2_a_short_kept_for_a_fail_or_anything_but_a_look_is_never_looked_at_again(monkeypatch, setting, odd):
    sid = "SH209912190903"; calls = _kept_short(monkeypatch, setting, sid, odd=odd)
    assert SH.relook() == [] and calls == [] and _steps(sid) == {} and _status(sid) == "HELD (short_stranger)"

def test_item2_a_file_held_short_is_never_looked_at_again(monkeypatch, setting):
    sid = "SH209912190904"; calls = _kept_short(monkeypatch, setting, sid, status="FILE_HELD (short_moving)")
    assert SH.relook() == [] and calls == []

def test_item2_each_try_goes_through_the_money_door_and_a_shut_door_spends_no_try(monkeypatch, setting):
    sid = "SH209912190905"; calls = _kept_short(monkeypatch, setting, sid); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "Rs 0 left"))[1])      # desk A3: the stand-in takes the run's day
    assert SH.relook() == [] and calls == [] and _steps(sid) == {} and asked == [STRG.inr(30.0)], asked      # the stranger's one call on its 30 s, asked first
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1])      # desk A3: the stand-in takes the run's day
    assert SH.relook() == [sid] and len(calls) == 1 and len(asked) == 2

def test_item2_every_tick_asks_for_the_looks_again_unless_the_cell_is_false(monkeypatch, setting):
    import inspect
    assert "SH2.relook()" in inspect.getsource(SPC.ready_sweep)
    sid = "SH209912190906"; calls = _kept_short(monkeypatch, setting, sid); setting("SHORT_RELOOK_ON", "FALSE")
    SPC.ready_sweep(); assert calls == [] and _status(sid) == "HELD (short_stranger)"                     # FALSE: kept, as before
    setting("SHORT_RELOOK_ON", "TRUE"); SPC.ready_sweep(); assert len(calls) == 1 and _status(sid) == "AWAITING_APPROVAL", (calls, _status(sid))

def test_item2_a_look_bar_that_could_not_look_is_asked_again_through_its_own_session(monkeypatch, setting):
    from whatifs.org import look as LOOK
    from whatifs.org.runner import Out
    sid = "SH209912190907"; calls = _kept_short(monkeypatch, setting, sid, odd={"short_stranger": (CON.PASS, "A stranger who saw only the film: ok"), "short_variety": (CON.PASS, "ok")}, status="HELD (short_look)")
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": CON.NA, "evidence": "void by its canary", "promise": ""}])
    seen, asked = [], []
    monkeypatch.setattr(LOOK, "on", lambda: True); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1])      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(LOOK, "run", lambda b, ep, master, out, kind, fixed="", again=False: (seen.append((ep, kind, os.path.isfile(master), again)), Out(output={"status": "pass", "why": "7 of 8 look points"}, memo_actions={}, measures={}))[1])      # JOB 54 item 1: relook asks with again=True (past LOOK_MAX_VOID)
    assert SH.relook() == [sid] and seen == [(sid, "short", True, True)] and calls == [], (seen, calls)          # the look bar alone, on the film from Drive; the stranger had passed
    assert asked == [SH.S("LOOK_EST_INR", float)] and _status(sid) == "AWAITING_APPROVAL", (asked, _status(sid))


# ---- item 4: the Observatory on, its watch list of channel ids read from each channel's own page, its cap Rs 150 ---
def _obs_fresh(setting):
    from whatifs import core
    setting("OBSERVATORY_ON", "FALSE"); setting("OBS_WATCHLIST", ""); setting("OBS_ON_DONE", ""); return core.store()      # a Sheet at the old defaults

def test_item4_the_defaults_say_on_and_a_list_the_observatory_reads_with_no_bad_entry(setting):
    import re
    from whatifs import core, observatory as OBS
    assert core.DEFAULTS["OBSERVATORY_ON"][0] == "TRUE" and core.DEFAULTS["OBS_CAP_INR"][0] == "150"      # on; the cap stays Rs 150
    setting("OBS_WATCHLIST", core.DEFAULTS["OBS_WATCHLIST"][0])
    good, bad, typed = OBS._entries()
    assert bad == [] and typed == len(good) == 16, (bad, typed, len(good))       # the sixteen channels help desk 3 named, every entry read
    assert all(re.fullmatch(r"UC[A-Za-z0-9_-]{22}", c) for _r, c in good), good    # a channel id as YouTube gives it, never a handle
    assert len({c for _r, c in good}) == 16 and {r for r, _c in good} == {"lane", "near", "far"}
    assert len({c for _r, c in good}) >= OBS.MIN_CHANNELS

def test_item4_the_move_sets_the_live_cells_once_and_never_again(setting):
    from whatifs import core, manage as MG
    st = _obs_fresh(setting)
    assert MG.observatory_on_move(st) == ["OBSERVATORY_ON", "OBS_WATCHLIST"]
    assert core.S("OBSERVATORY_ON") == "TRUE" and core.S("OBS_WATCHLIST") == core.DEFAULTS["OBS_WATCHLIST"][0] and core.S("OBS_CAP_INR") == "150"
    assert core.S("OBS_ON_DONE").strip()
    setting("OBSERVATORY_ON", "FALSE"); setting("OBS_WATCHLIST", "lane:UCobs01")      # changed after the move (by hand)
    assert MG.observatory_on_move(st) == [] and core.S("OBSERVATORY_ON") == "FALSE" and core.S("OBS_WATCHLIST") == "lane:UCobs01"      # never again

def test_item4_a_list_he_typed_stays_and_an_empty_default_waits(setting, monkeypatch):
    from whatifs import core, manage as MG
    st = _obs_fresh(setting); setting("OBS_WATCHLIST", "near:UCobs02")
    assert MG.observatory_on_move(st) == ["OBSERVATORY_ON"] and core.S("OBS_WATCHLIST") == "near:UCobs02"
    st = _obs_fresh(setting); monkeypatch.setitem(core.DEFAULTS, "OBS_WATCHLIST", ("", "none read"))
    assert MG.observatory_on_move(st) == [] and core.S("OBSERVATORY_ON") == "FALSE" and not core.S("OBS_ON_DONE")      # nothing to watch: it waits

def test_item4_the_move_runs_in_the_daily_run_and_in_setup():
    import inspect
    from whatifs import manage as MG
    for fn in (MG.learn, MG.setup):
        src = inspect.getsource(fn)
        assert "try: observatory_on_move(st)" in src and src.index("try: stage1_form_d(st)") < src.index("try: observatory_on_move(st)"), fn.__name__


# ---- item 6: art.py kept the picture call a test had faked when it was first imported (5 look tests red in one shared process) ---
def test_item6_art_holds_the_real_picture_call_whatever_a_test_fakes_before_it_is_imported():
    """The test setup imports art before any test: a fake media.still standing when episode (and art with it) is first imported - as in
    tests/test_qc_mend_15dec.py - never becomes art's picture call. Run in a fresh process, the way the Checks workflow's parts run."""
    import os, subprocess, sys
    code = ("import shutil, tests.conftest as C\n"
            "from whatifs import media as M\n"
            "def paid(*a, **k): raise RuntimeError('picture paid')\n"
            "M.still = paid\n"
            "from whatifs import episode, art\n"
            "shutil.rmtree(C._TMP, ignore_errors=True)\n"
            "assert art.still is not paid, 'art kept the fake picture call'\n")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
