"""FELTK (23 Dec 2026): ONE WHOLE FILM OF ONE ORDEAL (lake ice, about 30 seconds, 8 clips), made offline by the real run (shorts2.run) with no hand in it: the writer's film, the facts, the voice, the gate, the
pictures and clips of the free machines (stand-ins: tests/feltk_standins.py), the takes sifted by code, the cut, the words, the sound - and the same film when a machine brings nothing. Rs 0."""
import json, os
import cv2, numpy as np
import pytest
from whatifs import core, felt as FELT, filmjudge as FJ, looks as LK, ordeal as ORD, sellers as SL, shortab as AB, shortfacts as SF, shorts2 as SH, takes as TK
from tests.feltk_standins import stand_in
from tests.test_cuts_22dec import _film


@pytest.fixture(autouse=True)
def _as_it_ships(setting, monkeypatch):
    for k in ("SHORT_WPS", "SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB", "SHORT_BED_PAD_ON", "SHORT_TITLE_KEPT_ON", "SHORT_NAME_MARK_ON", "SHORT_CLIP_KIND"): setting(k, core.DEFAULTS[k][0])
    setting("FELT_FORM_ON", "TRUE"); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_FACTS_ON", "TRUE")
    monkeypatch.setattr(SH, "_sight_still", lambda *a, **k: pytest.fail("a man was shown as a still moved by code"))


def _run(monkeypatch, tmp_path, setting, ep):
    bought = []; door = SL.buy
    pl, m, got = _film(monkeypatch, tmp_path, setting, ep); wd = os.path.join(core.WORK, ep); row = [r for r in core.store().rows("Specials") if r.get("id") == ep][-1]; return pl, m, got, wd, row


def test_lake_ice_is_made_from_one_order_of_takes(monkeypatch, tmp_path, setting):
    road, pick = stand_in(monkeypatch, str(tmp_path / "machine"), bad={"clip_0_0", "edit_3_0"}); paid = []; clip = LK.clip
    monkeypatch.setattr(LK, "clip", lambda *a, **k: (paid.append(a[2]), clip(*a, **k))[1]); real = LK.buyer
    monkeypatch.setattr(LK, "buyer", lambda s, sheet: _counted(real(s, sheet), paid))
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHORDEAL"); print("MEASURED", m); print("ROW", {k: str(row.get(k))[:200] for k in ("title", "status", "made", "why", "note", "steps")})
    assert pl["felt"]["ordeal"] == "cold" and "Ice" in row["title"] and 26 <= m["length_s"] <= 34, m["length_s"]
    assert [w for w, _j in road.asked] == ["pictures", "pictures", "pictures", "clips"] and paid == []      # two orders of pictures, the changed ones, one order of clips; nothing bought
    assert len(road.asked[-1][1]) == 8 == len({s["i"] for s in pl["shots"] if s["src"] in ("picture", "chain")}); t = json.load(open(os.path.join(wd, "takes.json"))); assert len(t["raw"]) == 8 and [r["file"] for r in t["table"] if r["shot"] == 1 and r["what"] == "clip" and r["used"]] == [os.path.basename(t["raw"]["0"])] and "clip_0_1" in t["raw"]["0"]
    assert FELT.held(FJ.code_gates(m), pl) in ([], ["words_per_s"], ["frame0_light"], ["frame0_light", "words_per_s"]), m      # the words are the stand-in voice's, the light is the stand-in pictures'
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [] and r["planned"] == 4, r      # four takes on the screen: a clip that goes on is no cut on the finished file
    w = pl["shots"][pl["felt"]["worst"] - 1]; assert w["end"] / m["length_s"] >= 1 - ORD.PEAK and "free takes" in json.loads(row["steps"])["takes"] and json.loads(row["steps"])["form"] == "ordeal"
    assert row["made"] and got["m"]["clips"] == 0 and got["m"]["pictures"] == 0 and got["m"]["free"] == 8, got["m"]
    keep = os.environ.get("FELT_KEEP")
    if keep: import shutil; shutil.copyfile(got["path"], os.path.join(keep, "ordeal.mp4"))


def _counted(still, paid):
    def s(*a, **k): paid.append(a[1]); return still(*a, **k)
    s.takes_first = still.takes_first; s.anew = still.anew; return s


def test_what_the_machines_do_not_bring_is_bought_shot_by_shot(monkeypatch, tmp_path, setting):
    road, pick = stand_in(monkeypatch, str(tmp_path / "machine"), bad={"clip_4_0", "clip_4_1"}); starts = []; clip = LK.clip
    monkeypatch.setattr(LK, "clip", lambda img, *a, **k: (starts.append((os.path.basename(img), os.path.basename(a[1]))), clip(img, *a, **k))[1])
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHMIX"); assert starts == [("f4.png", "raw4.mp4"), ("f5.png", "raw5.mp4"), ("f6.png", "raw6.mp4"), ("f7.png", "raw7.mp4")] and got["m"]["clips"] == 4 and got["m"]["free"] == 4      # its children go on from ITS last frame
    assert row["made"] and "bought instead: shot 5 (still)" in json.loads(row["steps"])["takes"], row["steps"]


def test_without_the_machines_the_film_is_made_as_before(monkeypatch, tmp_path, setting):
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHPAID"); assert got["m"]["clips"] == 8 and got["m"]["pictures"] == 4 and 26 <= m["length_s"] <= 34 and row["made"], (got["m"], m)
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [], r
