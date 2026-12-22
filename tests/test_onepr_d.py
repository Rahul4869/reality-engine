"""THE ONE PR (13 Dec 2026), the review's findings ruled into today (REPORT_JOB_20D): D1 the look bar's free grade never makes frame 1 fail; D4 a
remade frame 1 still under the floor buys no clips; D5 a refused VOICE_WAITING Short steps aside; D8 the verdict stamp always shows; D9 format C's
ear rewrite asks the money door for its real size."""
import os

import cv2
import numpy as np
import pytest

from tests.test_pr14_short_pictures import film, on
from tests.test_third_margin import _striped
from whatifs import media as MD
from whatifs import shorts2 as SH
from whatifs.org import shortseat as SEAT


def _make(tmp_path, monkeypatch, ep, luma, both=False, pic=_striped):
    made, bought = [], []; real, anim = MD.still, MD.animate
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        made.append(seed); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0" or (both and seed == f"{ep}|0|light"): cv2.imwrite(path, pic(h, w, luma))
        return path, None
    def animate(*a, **k):
        bought.append(a[3] if len(a) > 3 else k.get("out")); return anim(*a, **k)
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    return made, bought, pl, (lambda: SH.make(sc, v, pl, ep, wd))


# ------------------------------------------------------------------ D1: the free grade never makes frame 1 fail
def test_d1_a_free_grade_that_would_darken_frame_one_under_the_floor_is_set_aside_and_the_short_keeps_its_file(tmp_path, monkeypatch, setting):
    on(setting); floor = 70; at = SH.first_floor({"luma_min": floor})      # exactly the margin over the film judge's floor (STAGE 1B J3; desk clipstart, 22 Dec: the margin is 6, so 3 more would leave the grade nothing to spoil): no remake, its clips are bought
    made, bought, pl, mk = _make(tmp_path, monkeypatch, "SHD1A", at); m = mk()
    assert "SHD1A|0|light" not in made and SEAT.light_of(m["path"])["ok"]
    size = os.path.getsize(m["path"]); r = SH.regrade(m, pl["shots"])
    assert r.get("grade_aside") and "set aside" in r["grade_aside"] and not r.get("graded"), r      # the grade would take about 14 grey off
    assert SEAT.light_of(m["path"])["ok"] and os.path.getsize(m["path"]) == size and os.path.exists(m["path"] + ".look_aside.mp4")      # kept as made; the graded file renamed, kept


def test_d1_with_the_house_grade_on_the_margin_is_measured_on_the_graded_picture(tmp_path, monkeypatch, setting):
    on(setting); setting("SHORT_GRADE_ON", "TRUE"); floor = 70
    made, bought, pl, mk = _make(tmp_path, monkeypatch, "SHD1B", floor + SEAT.FIRST_MARGIN + 7); m = mk()
    assert made[:2] == ["SHD1B|0", "SHD1B|0|light"] and m["first"]["remade"] and m["first"].get("graded"), (made[:3], m["first"])      # ungraded it would pass; graded it falls under: made again first


# ------------------------------------------------------------------ D4: a remade frame 1 still under the floor buys nothing it cannot use
# STAGE 1B item 6: F11 change 5 lifts a frame 1 still DARK after its remake by code (Rs 0) to the floor, so a dark frame with a spread now buys its
# clips (the rule moved BY DESIGN, never reverted); a FLAT one - a spread a lift cannot give - is still held before any clip is bought.
def test_d4_a_frame_one_still_dark_after_its_remake_is_lifted_by_code_and_buys_no_third_picture(tmp_path, monkeypatch, setting):
    on(setting)
    made, bought, pl, mk = _make(tmp_path, monkeypatch, "SHD4", 40, both=True); m = mk()
    assert made[:2] == ["SHD4|0", "SHD4|0|light"] and sum(1 for x in made if str(x).startswith("SHD4|0")) == 2, made      # one remake, no third picture
    assert m["first"].get("lifted") and m["first"]["ok"] and m["first"]["luma"] >= SH.first_floor(m["first"]) - 0.05 and bought, (m["first"], bought)


def test_d4_a_flat_frame_one_still_under_the_floor_after_its_remake_is_held_before_any_clip_is_bought(tmp_path, monkeypatch, setting):
    on(setting); flat = lambda h, w, luma: np.full((h, w, 3), luma, np.uint8)
    made, bought, pl, mk = _make(tmp_path, monkeypatch, "SHD4F", 40, both=True, pic=flat)
    with pytest.raises(RuntimeError, match="held before its clips were bought"): mk()
    assert made[:2] == ["SHD4F|0", "SHD4F|0|light"] and bought == [], (made, bought)


# ------------------------------------------------------------------ D5: a waiting Short the money door refuses steps aside
def test_d5_a_voice_waiting_short_the_money_door_refuses_steps_aside_with_its_reason_and_blocks_nothing(monkeypatch, setting):
    import datetime as dt
    import json
    from whatifs import core
    core.store().append("Specials", [{"ts": "2026-12-03T06:00:00Z", "id": "SHW1", "kind": "short", "format": "A", "status": SH.VOICE_WAITING + " (voiced again first at the next run)",
                                      "made": "", "voice_tries": 1, "title": "Your bath is boiling", "premise": "What if your bath boiled",
                                      "draft": json.dumps({"brk": False, "fmt": "A", "topic": {"premise": "What if your bath boiled"}, "choice": {"level": "shock", "holdout": False}, "sc": {}})}])
    assert SH.voice_waiting()["id"] == "SHW1"
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "the month's money for Shorts is spent"))      # desk A3: the stand-in takes the run's day
    r = SH.run(force=True, publish=False, now=dt.datetime(2026, 12, 3, 9, 0, tzinfo=dt.timezone.utc))
    row = next(x for x in core.store().rows("Specials") if x["id"] == "SHW1")
    assert r["skipped"] == "budget" and row["status"].startswith("FAILED (set aside: no money") and "spent" in row["status"] and not row.get("made"), (r, row)
    assert SH.voice_waiting() is None and len([x for x in core.store().rows("Specials") if x.get("kind") == "short"]) == 1      # no longer due on every tick; one row


# ------------------------------------------------------------------ D8: the verdict's stamp always shows
def test_d8_a_last_scene_too_short_for_the_verdict_still_shows_it_long_enough_to_read(tmp_path, monkeypatch):
    from tests.test_third_t10 import C_PLAN, C_WORDS, W, H
    from whatifs import shortab as AB
    m = {"font": AB.FONT, "ratio": 0.72, "top": 0.25, "adv": 0.55, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    pl = dict(C_PLAN, scenes=[dict(s) for s in C_PLAN["scenes"][:-1]] + [{"start": 11.5, "end": 12, "label": "40 YEARS"}]); pl["scenes"][-2]["end"] = 11.5
    text = open(AB.ass({"units": C_WORDS}, str(tmp_path / "c.ass"), pl, W, H), encoding="utf-8").read()
    assert [ln for ln in text.splitlines() if ln.startswith("Dialogue:") and ",Stamp," in ln], "the verdict never showed"
    a, e = pl["type"]["stamp_at"]; assert pl["type"].get("stamp_band") and e - a >= AB.STAMP_READ_S - 1e-9 and e == 12, pl["type"].get("stamp_at")
    pl2 = dict(C_PLAN); AB.ass({"units": C_WORDS}, str(tmp_path / "c2.ass"), pl2, W, H); assert pl2["type"]["stamp_at"] == [9.3, 12.0]      # a long last scene: as before


# ------------------------------------------------------------------ D9: C's ear rewrite asks the money door for its real size
def test_d9_the_ear_rewrite_is_priced_at_its_formats_size_and_the_maker_asks_with_it():
    import inspect
    from whatifs import stranger as STRG, formats as FMT, core
    v = core.S("SHORT_VARIANT_EST_INR", float); sc = FMT.short_scale("C")
    assert sc > 1.5 and round(STRG.miss_inr(30.0, False, "C") - STRG.miss_inr(30.0, False), 2) == round(v * (sc - 1), 2), (sc, STRG.miss_inr(30.0, False, "C"))
    assert STRG.miss_inr(30.0, False, "A") == round(STRG.miss_inr(30.0, False) + v * (FMT.short_scale("A") - 1), 2)
    assert "STRG.miss_inr(float(v.get(\"seconds\") or 0), psy, fmt)" in inspect.getsource(SH)
