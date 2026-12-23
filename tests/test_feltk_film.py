"""FELTK (23 Dec 2026): ONE WHOLE FILM OF ONE ORDEAL (lake ice, about 30 seconds, 8 clips), made offline by the real run (shorts2.run) with no hand in it: the writer's film, the facts, the voice, the gate, the
pictures and clips of the free machines (stand-ins: tests/feltk_standins.py), the takes sifted by code, the cut, the words, the sound - and the same film when a machine brings nothing. Rs 0."""
import json, os, shutil
import cv2, numpy as np
import pytest
from whatifs import core, felt as FELT, filmjudge as FJ, governor as G, looks as LK, ordeal as ORD, sellers as SL, shortab as AB, shortfacts as SF, shorts2 as SH, takes as TK
from tests.feltk_standins import grow, stand_in
from tests.test_cuts_22dec import PICS
from tests.test_s1d_clips import _d_run


def _cells(setting, monkeypatch):
    for k in ("SHORT_WPS", "SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB", "SHORT_BED_PAD_ON", "SHORT_TITLE_KEPT_ON", "SHORT_NAME_MARK_ON", "SHORT_CLIP_KIND"): setting(k, core.DEFAULTS[k][0])
    setting("FELT_FORM_ON", "TRUE"); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_FACTS_ON", "TRUE")
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 8 * LK.clip_s())      # the month pays eight clips
    monkeypatch.setattr(SH, "_sight_still", lambda *a, **k: pytest.fail("a man was shown as a still moved by code"))


@pytest.fixture(autouse=True)
def _as_it_ships(setting, monkeypatch): _cells(setting, monkeypatch)


def _makers(monkeypatch):
    """A bought picture is one of the bank, a bought clip starts on the picture it was given (as the seller's does)."""
    door = SL.buy; n = [0]
    def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None):
        door(kind, text, ep_, path, start=start, refs=refs, voice=voice, seed=seed); n[0] += 1
        if path.endswith(".mp4"): grow(path, start, seed=n[0], w=360, h=640)
        else: shutil.copyfile(PICS[n[0] % len(PICS)], path)
        return path
    monkeypatch.setattr(SL, "buy", buy)


def _as_it_runs(monkeypatch, tmp_path, setting):
    """For the proof (tests/test_feltk_proof.py): the same world, the free machines in it; the call puts them in and gives them back."""
    def ready(): _cells(setting, monkeypatch); _d_run(monkeypatch, tmp_path, setting); _makers(monkeypatch); [setting(c, "FALSE") for c in ("FELT_FORM_ON", "SHORT_FACTS_ON")]; return stand_in(monkeypatch, str(tmp_path / "machine"), bank=PICS)[0]
    return ready


def _run(monkeypatch, tmp_path, setting, ep):
    """The real run; what it made, measured."""
    _d_run(monkeypatch, tmp_path, setting); make = SH.make; got = {}; _makers(monkeypatch)
    def made(sc, v, pl, *a, **k):
        x = make(sc, v, pl, *a, **k); f = str(tmp_path / f"{ep}.mp4"); shutil.copyfile(x["path"], f); got.update(pl=pl, path=f, m=x); return x
    monkeypatch.setattr(SH, "make", made); r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id=ep); assert got, r
    if os.environ.get("FELT_KEEP"): shutil.copyfile(got["path"], os.path.join(os.environ["FELT_KEEP"], f"{ep}.mp4"))      # by hand: to look at it
    pl = got["pl"]; m = FJ.measures(got["path"]); wd = os.path.join(core.WORK, ep); row = [r for r in core.store().rows("Specials") if r.get("id") == ep][-1]; return pl, m, got, wd, row


def test_lake_ice_is_made_from_one_order_of_takes(monkeypatch, tmp_path, setting):
    road, pick = stand_in(monkeypatch, str(tmp_path / "machine"), bad={"clip_0_0", "edit_3_0"}, bank=PICS); paid = []; clip = LK.clip
    monkeypatch.setattr(LK, "clip", lambda *a, **k: (paid.append(a[2]), clip(*a, **k))[1]); real = LK.buyer
    monkeypatch.setattr(LK, "buyer", lambda s, sheet: _counted(real(s, sheet), paid))
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHORDEAL"); print("MEASURED", m); print("ROW", {k: str(row.get(k))[:200] for k in ("title", "status", "made", "why", "note", "steps")})
    assert pl["felt"]["ordeal"] == "cold" and "Ice" in row["title"] and 26 <= m["length_s"] <= 34, m["length_s"]
    assert [w for w, _j in road.asked] == ["pictures", "pictures", "pictures", "clips"] and paid == []      # two orders of pictures, the changed ones, one order of clips; nothing bought
    assert len(road.asked[-1][1]) == 8 == len({s["i"] for s in pl["shots"] if s["src"] in ("picture", "chain")}); t = json.load(open(os.path.join(wd, "takes.json"))); assert len(t["raw"]) == 8 and [r["file"] for r in t["table"] if r["shot"] == 1 and r["what"] == "clip" and r["used"]] == [os.path.basename(t["raw"]["0"])] and "clip_0_1" in t["raw"]["0"]
    assert FELT.held(FJ.code_gates(m), pl) in ([], ["words_per_s"], ["frame0_light"], ["frame0_light", "words_per_s"]), m      # the words are the stand-in voice's, the light is the stand-in pictures'
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [] and r["planned"] == 4, r      # four takes on the screen: a clip that goes on is no cut on the finished file
    w = pl["shots"][pl["felt"]["worst"] - 1]; assert w["end"] / m["length_s"] >= 1 - ORD.PEAK and "free takes" in json.loads(row["steps"])["takes"] and json.loads(row["steps"])["form"] == "ordeal"
    assert row["status"].startswith("FILE_HELD (") and "take_look" in row["status"], row["status"]      # the look that chooses is not proven: made, kept, never handed on
    assert row["made"] and got["m"]["clips"] == 0 and got["m"]["pictures"] == 0 and got["m"]["free"] == 8, got["m"]


def test_with_a_picture_for_every_state_the_film_is_made_the_same_way_and_only_the_eye_holds_it(monkeypatch, tmp_path, setting):
    """FELTK 9: as the proof runs it - the states are edits of the base picture, the rise is turned round, the fall is the code's; the finished file is judged by every gate a Short has."""
    road, pick = stand_in(monkeypatch, str(tmp_path / "machine"), bank=PICS); setting("FELT_STATES_ON", "TRUE"); clip = LK.clip; monkeypatch.setattr(LK, "clip", lambda *a, **k: pytest.fail("a clip was bought"))
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHSTATE"); print("MEASURED", m); print("ROW", row["status"], str(row.get("why"))[:300]); t = json.load(open(os.path.join(wd, "takes.json")))
    assert [s["src"] for s in pl["shots"]] == ["picture"] * 8 + ["loop"] and t["back"] == [1] and pl["shots"][0]["fall"] and m["cuts"] >= 5 and got["m"]["clips"] == 0 and got["m"]["pictures"] == 0, (m, got["m"], t["why"])
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [], r
    assert row["made"] and set(row["status"].removeprefix("FILE_HELD (").rstrip(")").split(", ")) <= {"film_pace", "take_look"} and "take_look" in row["status"], row["status"]      # the pace: the stand-in voice is a slow one


def _counted(still, paid):
    def s(*a, **k): paid.append(a[1]); return still(*a, **k)
    s.takes_first = still.takes_first; s.anew = still.anew; return s


def test_what_the_machines_do_not_bring_is_bought_shot_by_shot(monkeypatch, tmp_path, setting):
    road, pick = stand_in(monkeypatch, str(tmp_path / "machine"), bad={"clip_4_0", "clip_4_1"}, bank=PICS); starts = []; clip = LK.clip
    monkeypatch.setattr(LK, "clip", lambda img, *a, **k: (starts.append((os.path.basename(img), os.path.basename(a[1]))), clip(img, *a, **k))[1])
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHMIX"); assert starts == [("f4.png", "raw4.mp4"), ("f5.png", "raw5.mp4"), ("f6.png", "raw6.mp4"), ("f7.png", "raw7.mp4")] and got["m"]["clips"] == 4 and got["m"]["free"] == 4      # its children go on from ITS last frame
    assert row["made"] and "bought instead: shot 5 (still)" in json.loads(row["steps"])["takes"], row["steps"]


def test_without_the_machines_the_film_is_made_as_before(monkeypatch, tmp_path, setting):
    """The two parts in the tree or not, a cell off: every clip bought. It is an ordeal all the same, so it is held for the desk's eye."""
    pl, m, got, wd, row = _run(monkeypatch, tmp_path, setting, "SHPAID"); assert got["m"]["clips"] == 8 and got["m"]["pictures"] == 4 and 26 <= m["length_s"] <= 34 and row["made"] and "take_look" in row["status"], (got["m"], m, row["status"])
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [], r
