"""FELTK 4 (23 Dec 2026): several takes of every picture and clip from the free machines, sifted by code, the chosen one cut to what the shot shows; what the free road does not bring is bought as before,
shot by shot; and the money stops, asked before a machine is. The machines and the pick are stand-ins (tests/feltk_standins.py): nothing is bought and nothing is run."""
import json, os
import cv2, numpy as np
import pytest
from whatifs import core, felt as FELT, governor as G, kinds as KIN, looks as LK, ordeal as ORD, shorts2 as SH, takes as TK
from tests.feltk_standins import Road, frames, moving, stand_in
from tests.test_feltk_plan import _films, _tl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _the_form(monkeypatch, setting):
    setting("FELT_FORM_ON", "TRUE"); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_WPS", core.DEFAULTS["SHORT_WPS"][0]); setting("SHORT_CLIP_KIND", core.DEFAULTS["SHORT_CLIP_KIND"][0])
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s())


@pytest.fixture
def wd(tmp_path):
    d = tmp_path / "wd"; d.mkdir(); cv2.imwrite(str(d / "sheet.png"), np.full((640, 480, 3), 150, np.uint8)); return str(d)


def _plan(film=0): sc = FELT.carry(_films()[film]); return sc, SH.plan(sc, _tl(sc), "D")
def _own(pl, wd):
    for s in pl["shots"]:
        if s["src"] == "picture": cv2.imwrite(os.path.join(wd, f"f{s['i']}.png"), cv2.resize(np.random.default_rng(s["i"]).integers(40, 230, (16, 9, 3)).astype(np.uint8), (180, 320)))


# ------------------------------------------------------------------ the cells, the stops
def test_every_cell_ships_off_and_off_asks_nothing(wd, monkeypatch):
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON", "FELT_LONG_ON", "FELT_LENGTH_HOLDS", "FELT_FORM_ON"): assert core.DEFAULTS[c][0] == "FALSE", c
    assert float(core.DEFAULTS["FELT_FILM_USD"][0]) == 3.6
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m")); core.set_setting("FELT_FREE_PICTURES_ON", "FALSE"); core.set_setting("FELT_TRIES_ON", "FALSE"); sc, pl = _plan()
    st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); assert road.asked == [] and st["raw"] == {} and st["pics"] == {} and "FELT_FREE_PICTURES_ON" in st["why"]


def test_the_two_other_parts_missing_is_the_old_road_and_is_said(wd, monkeypatch):
    import sys, whatifs
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON"): core.set_setting(c, "TRUE")
    for m in ("freemotion", "takepick"): monkeypatch.setitem(sys.modules, "whatifs." + m, None); monkeypatch.delattr(whatifs, m, raising=False)
    sc, pl = _plan(); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); assert "not in this tree" in st["why"] and st["pics"] == {}


def test_what_a_film_costs_on_the_free_machines_is_counted_before_and_is_under_its_stop():
    for film in (0, 1):
        _sc, pl = _plan(film); u = TK.usd(pl); assert u["sum"] == pytest.approx(u["pictures"] + u["clips"], abs=0.01) and 1.5 < u["sum"] <= 3.6, u
    assert TK.usd(_plan()[1])["takes"] == {"scene": 3 * 12 + 18, "edit": 4 * 3 + 2 * 2, "clip": 8 * 2 + 4}      # the tries stand where the eye is good: the pictures, the turn's first one most; two takes a clip, four remakes (the desk, 23 Dec)


@pytest.mark.parametrize("name, k, cell, said", [("the film's stop", {}, "1.0", "the film's stop"), ("the month's stop", {"used": 24.0}, None, "the month's stop"), ("the month cannot be counted", {}, None, "could not be counted")])
def test_a_money_stop_holds_before_a_machine_is_asked(wd, monkeypatch, name, k, cell, said):
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m"), **k)
    if cell: core.set_setting("FELT_FILM_USD", cell)
    if "counted" in said: monkeypatch.setattr(road, "used_usd", lambda rows=None: (_ for _ in ()).throw(RuntimeError("no sheet")), raising=False)
    sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); assert road.asked == [] and said in st["why"], (name, st["why"])


def test_what_this_film_used_already_counts_toward_its_stop(wd, monkeypatch):
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m")); monkeypatch.setattr(TK, "used", lambda ep: 1.5); sc, pl = _plan(); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); assert road.asked == [] and "the film's stop" in st["why"], st["why"]


# ------------------------------------------------------------------ the orders
def test_the_pictures_are_two_orders_a_film_and_no_order_holds_a_refused_word(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png"))
    assert [(w, {j["make"] for j in js}, len(js)) for w, js in road.asked] == [("pictures", {"scene"}, 4), ("pictures", {"edit"}, 4)]
    scenes, edits = road.asked[0][1], road.asked[1][1]; assert [j["seeds"] for j in scenes] == [12, 18, 12, 12] and all( (j["w"], j["h"]) == (1152, 2048) and j["refs"] == [] for j in scenes) and all(j["seeds"] == 3 and (j["w"], j["h"]) == (928, 1664) and len(j["refs"]) == 2 for j in edits)
    assert all(j["refs"][1].endswith("man.png") for j in edits)      # the one reference crop of the man, never an edit of an edit
    for j in scenes: assert KIN.refused(j["words"], "picture") == [] and "[" not in j["words"], j["words"]
    for j in edits: assert KIN.refused(j["words"], "edit") == [], j["words"]
    late = scenes[-1]["words"]; assert all(m in late for m in pl["shots"][3]["marks"]) and pl["shots"][3]["marks"] and sc["light"].rstrip(".").lower() in late.lower(), late      # the marks so far are in the picture
    assert set(st["pics"]) == {"0", "1", "3", "4"} and all(len(v) == 3 for v in st["pics"].values()) and all(os.path.dirname(p).endswith("takes") for v in st["pics"].values() for p in v)      # kept in the film's own folder
    assert [r for r in st["table"] if r["what"] == "scene" and r["shot"] == 1 and r["used"]] and len([r for r in st["table"] if r["what"] == "scene"]) == 54


def test_a_free_picture_is_handed_out_take_by_take_before_the_paid_maker(wd, monkeypatch):
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); got = []; s = pl["shots"][0]; img = os.path.join(wd, "f0.png")
    def paid(prompt, path, ep, seed=None, w=None, h=None, tail="", first=""): got.append((prompt, first)); cv2.imwrite(path, np.zeros((32, 18, 3), np.uint8))
    paid.takes_first = True; paid.anew = lambda picture: paid; still = TK.buyer(st, s, paid); assert still.takes_first and callable(still.anew)
    still("w", img, "SHK", seed="a"); a = open(img, "rb").read(); still("w", img, "SHK", seed="b", first="show it"); b = open(img, "rb").read(); assert got == [] and a != b and st["taken"] == 2; still("w", img, "SHK", seed="b2"); assert got == [] and st["taken"] == 3
    still("w", img, "SHK", seed="c", first="show it"); assert got == [("w", "show it")] and st["taken"] == 3


def test_the_changed_pictures_are_one_order_drawn_from_the_pictures_that_passed(wd, monkeypatch):
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(1); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); _own(pl, wd); n = len(road.asked); TK.changes(st, sc, pl, "SHK", wd)
    assert len(road.asked) == n + 1 and {j["key"]: [os.path.basename(r) for r in j["refs"]] for j in road.asked[-1][1]} == {"2:flash": ["f2.png"], "7:inside": ["f2.png"]}
    assert st["changed"]["2:flash"] and len(st["pics"]["7"]) == 2      # the look inside waits for its own eye (felt.insides), as a paid one does
    sc, pl = _plan(0); wd2 = os.path.join(wd, "b"); os.makedirs(wd2); st = TK.begin(sc, pl, "SHK", wd2, os.path.join(wd, "sheet.png")); _own(pl, wd2); TK.changes(st, sc, pl, "SHK", wd2); js = road.asked[-1][1]
    assert {j["key"] for j in js} == {"3:last", "4:last"} and all(pl["shots"][int(j["key"][0])]["last"].rstrip(".").lower() in j["words"].lower() for j in js)


def test_the_clips_are_one_order_with_the_chain_the_way_and_the_seconds(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd)
    ks = [w for w, _j in road.asked]; assert ks.count("clips") == 1 and ks[-1] == "clips"; js = road.asked[-1][1]; by = {j["key"]: j for j in js}
    assert [j["tries"] for j in js] == [2] * 8 and {k: j["after"] for k, j in by.items() if j["after"]} == {"2": "1", "5": "4", "6": "5", "7": "6"}
    assert by["0"]["kind"]["way"] == sc["flip"]["from"] and by["1"]["kind"]["way"] == sc["flip"]["to"] and not by["2"]["kind"].get("way") and by["3"]["last"] and by["4"]["last"] and not by["0"]["last"]
    for j in js:
        s = pl["shots"][int(j["key"])]; need = s["end"] - s["start"]; assert j["kind"]["cut_s"] == pytest.approx(need, abs=0.01) and j["secs"] * 24 >= need * 24 and (j["w"], j["h"]) == (720, 1280) and KIN.refused(j["words"], "move") == [] and "physics" in j["words"], j
    assert len({j["seed"] for j in js}) == 8 and set(st["raw"]) == {str(i) for i in range(8)} and all(os.path.isfile(p) for p in st["raw"].values())


def test_a_broken_take_is_thrown_out_and_the_next_one_is_used_with_the_reason_kept(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m"), bad={"clip_0_0", *(f"clip_3_{n}" for n in range(4))}); sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd)
    rows = [r for r in st["table"] if r["what"] == "clip"]; one = [r for r in rows if r["shot"] == 1]; assert [r["used"] for r in one] == [False, True] and one[0]["why"] == ["still"] and one[0]["ok"] is False
    assert "3" not in st["raw"] and "0" in st["raw"] and not any(r["used"] for r in st["table"] if r["shot"] == 4 and r["what"] in ("clip", "again"))      # shot 4 has no take that is ok, asked again too: bought as before
    saved = json.load(open(os.path.join(wd, "takes.json"))); assert len(saved["table"]) == len(st["table"]) and all(os.path.isfile(os.path.join(wd, "takes", r["file"])) for r in saved["table"])
    said = TK.says(st); assert "7 of 8 clips" in said and "shot 4" in said, said


def test_a_clip_that_does_not_go_on_from_the_chosen_one_is_not_used_and_asked_again_from_its_last_frame(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); clips = road.clips
    def off(jobs, ep):
        out = clips(jobs, ep)
        if len(jobs) == 8:
            for k, p in enumerate(out["6"]): moving(p, seed=5000 + k)      # the machine went on from another take
        return out
    monkeypatch.setattr(road, "clips", off, raising=False); sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd)
    first = [r for r in st["table"] if r["shot"] in (7, 8) and r["what"] == "clip"]; assert first and not any(r["used"] for r in first) and all("does not go on" in " ".join(r["why"]) for r in first), first
    again = road.asked[-1][1]; assert [(j["key"], j["after"]) for j in again] == [("6", None), ("7", "6")] and again[0]["first"].endswith("from_7.png") and float(np.abs(cv2.imread(again[0]["first"]).astype(int) - frames(st["raw"]["5"])[-1]).mean()) < 3
    assert st["alone"] == [6] and "_again_" in st["raw"]["6"] and "_again_" in st["raw"]["7"]


def test_a_parents_take_is_the_one_its_children_go_on_from(wd, monkeypatch):
    """The machine picks the parent without the man's reference; at home the pick may be another take. Then the one the next clips go on from is used, when it is ok too."""
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); clips = road.clips
    def second(jobs, ep):
        out = clips(jobs, ep); lead = frames(out["4"][1])[-5:]
        for k, p in enumerate(out["5"]): moving(p, seed=7000 + k, first=lead)
        return {k: v for k, v in out.items() if k not in ("6", "7")}
    monkeypatch.setattr(road, "clips", second, raising=False); sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd)
    assert st["raw"]["4"].endswith("1.mp4") and "5" in st["raw"]


def test_a_film_starts_the_machines_once_and_a_second_make_reads_what_came(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); n = len(road.asked)
    again = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png"), redo={}); TK.changes(again, sc, pl, "SHK", wd); TK.clips(again, sc, pl, "SHK", wd); assert len(road.asked) == n and again["raw"] == st["raw"]


def test_a_machine_that_breaks_costs_the_film_nothing_but_the_free_road(wd, monkeypatch):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); monkeypatch.setattr(road, "pictures", lambda *a: (_ for _ in ()).throw(RuntimeError("boom")), raising=False); sc, pl = _plan(); _own(pl, wd)
    st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); assert st["pics"] == {} and "RuntimeError" in st["why"]; TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); assert len(st["raw"]) >= 6      # its clips are asked all the same


# ------------------------------------------------------------------ the cut of a take
def _cut(tmp_path, pl, i, n=97, followed=False, **k):
    raw = moving(tmp_path / f"r{i}.mp4", seed=i, n=n); out = str(tmp_path / f"c{i}.mp4"); r = TK.cut(raw, out, pl["shots"][i], 180, 320, followed=followed, **k); return raw, frames(out), r


def test_a_take_is_cut_to_its_shot_from_its_middle(tmp_path):
    _sc, pl = _plan(); s = pl["shots"][0]; raw, v, r = _cut(tmp_path, pl, 0); assert len(v) == SH._frames(s) and v[0].shape[:2] == (320, 180)
    assert r["from"] == 19 and r["speed"] == 1.15 and r["to"] <= 97 - 20, r


def test_a_clip_that_is_gone_on_from_is_shown_to_its_last_frame_and_the_next_begins_there(tmp_path):
    _sc, pl = _plan(); a, b = pl["shots"][4], pl["shots"][5]; raw, v, r = _cut(tmp_path, pl, 4, followed=True); assert r["to"] == 97
    raw2 = moving(tmp_path / "r5.mp4", seed=55, n=125, first=frames(raw)[-5:]); out = str(tmp_path / "c5.mp4"); r2 = TK.cut(raw2, out, b, 180, 320, followed=True, chained=True); w = frames(out); assert r2["from"] == 5 and r2["to"] == 125
    assert float(np.abs(v[-1].astype(int) - w[0].astype(int)).mean()) < 60      # the picture and the camera are where they were


def test_a_short_take_is_slowed_a_little_and_never_too_much(tmp_path):
    _sc, pl = _plan(); r = _cut(tmp_path, pl, 3, n=125)[2]; assert 1 / TK.SLOW_MOST <= r["speed"] <= 1.0
    with pytest.raises(ValueError, match="too short"): _cut(tmp_path, pl, 3, n=49)


def test_the_first_frame_of_the_film_is_never_blurred_and_a_cut_into_a_shot_is(tmp_path):
    def lines(im): return float(np.abs(np.diff(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(int), axis=0)).mean())
    _sc, pl = _plan(); _r, v, _x = _cut(tmp_path, pl, 0); assert lines(v[0]) > 0.7 * lines(v[8]); pl["shots"][1]["camera"]["blur"] = 160; _r, v, _x = _cut(tmp_path, pl, 1); assert lines(v[0]) < 0.6 * lines(v[8])


def test_thrown_at_the_lens_is_the_other_clip_backwards_then_on(tmp_path):
    _sc, pl = _plan(1); s = pl["shots"][1]; start = np.full((320, 180, 3), 0, np.uint8); start[100:200, 40:140] = 255; lead = moving(tmp_path / "lead.mp4", seed=9, first=[start]); raw, v, r = _cut(tmp_path, pl, 1, lead=lead)
    assert 0.3 <= r["lead_s"] <= 0.6 * (s["end"] - s["start"]) + 0.05 and len(v) == SH._frames(s); f = v[int(round(r["lead_s"] * 30)) - 1]; assert f[150, 90].mean() > 180      # the backwards clip ends on the picture both share


def test_the_skeleton_flashes_in_the_first_half_second_only(tmp_path):
    _sc, pl = _plan(1); fl = str(tmp_path / "flash.png"); cv2.imwrite(fl, np.full((320, 180, 3), 255, np.uint8)); _r, v, _x = _cut(tmp_path, pl, 2, flash=fl); assert v[1].mean() > 245 and v[5].mean() > 245 and v[20].mean() < 200


def test_the_paid_fall_back_goes_on_from_the_last_frame_shown(tmp_path):
    raw = moving(tmp_path / "r.mp4", seed=3); out = str(tmp_path / "f.png"); TK.last_frame(raw, out); assert float(np.abs(cv2.imread(out).astype(int) - frames(raw)[-1].astype(int)).mean()) < 3
