"""FELTK 9 (23 Dec 2026): what the ice film made by hand taught (BRIEFS/ICE_LESSONS.md), done by the machine: ONE base picture and every state an edit of it, with one picture to read; no mark is asked of a clip
maker; he shoots up = a clip of him sinking, played backwards; he falls = a zoom into the dark by code; clothes and boots named in every order, dark and plain; a second round asks with new words."""
import copy, os, re
import cv2, numpy as np, pytest
from whatifs import core, felt as FELT, feltproof as FP, kinds as KIN, ordeal as ORD, takes as TK
from tests.feltk_standins import frames, moving, stand_in
from tests.test_feltk_plan import _films
from tests.test_feltk_takes import _own, _plan, _the_form, wd      # noqa: F401 (the form's cells, the film's folder)


@pytest.fixture
def states(setting):
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON", "FELT_STATES_ON"): setting(c, "TRUE")
def _run(monkeypatch, wd, film=0, **k): road, _p = stand_in(monkeypatch, os.path.join(wd, "m"), **k); sc, pl = _plan(film); _own(pl, wd); st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); return road, sc, pl, st


# ------------------------------------------------------------------ one base picture, every state an edit of it
def test_every_state_is_an_edit_of_the_base_picture_and_no_clip_hangs_on_another(states, wd, monkeypatch):
    road, sc, pl, st = _run(monkeypatch, wd); js = {j["key"]: j for w, o in road.asked for j in o if j["key"].endswith(":state")}; assert set(js) == {"2:state", "5:state", "6:state", "7:state"}
    root = {"2": 1, "5": 4, "6": 4, "7": 4}
    for key, j in js.items():
        i = int(key[0]); assert [os.path.basename(p) for p in j["refs"]] == [f"f{root[key[0]]}.png"] and j["make"] == "edit" and "very same man" in j["words"], j      # ONE picture to read: 44 s against 68, and the man stays
        assert sc["shots"][i]["mark"] in j["words"] and sc["shots"][3]["mark"] in j["words"] or i == 2, j["words"]                                      # every mark so far, not the newest alone
    assert all(s["src"] == "picture" and "after" not in s and s["state"] == root[str(s["i"])] and os.path.isfile(os.path.join(wd, f"f{s['i']}.png")) for s in pl["shots"] if str(s["i"]) in root)
    TK.clips(st, sc, pl, "SHK", wd); o = road.asked[-1][1]; assert len(o) == 8 and all(j["after"] is None and os.path.basename(j["first"]) == f"f{j['key']}.png" for j in o) and len(st["raw"]) == 8
    raws = {int(i): p for i, p in st["raw"].items()}; s = pl["shots"][5]; assert TK.shot(st, raws, pl["shots"], s, os.path.join(wd, "c5.mp4"), wd, "SHK", None, {}, 180, 320) == 0 and os.path.isfile(os.path.join(wd, "c5.mp4"))


def test_a_state_that_does_not_come_home_goes_on_from_the_clip_before_as_until_now(states, wd, monkeypatch):
    road, sc, pl, st = _run(monkeypatch, wd, none={"6:state"}); assert [s["src"] for s in pl["shots"][5:8]] == ["picture", "chain", "picture"]
    TK.clips(st, sc, pl, "SHK", wd); by = {j["key"]: j for j in road.asked[-1][1]}; assert by["6"]["after"] == "5" and by["7"]["after"] is None and len(st["raw"]) == 8 and TK.joins(st["raw"]["5"], st["raw"]["6"])


def test_with_its_cell_off_the_clips_run_on_as_before_and_the_proof_turns_it_on(setting, wd, monkeypatch):
    assert core.DEFAULTS["FELT_STATES_ON"][0] == "FALSE" and FP.CELLS["FELT_STATES_ON"] == "TRUE"
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON"): setting(c, "TRUE")
    road, sc, pl, st = _run(monkeypatch, wd); assert not [j for w, o in road.asked for j in o if ":state" in j["key"]] and [s["src"] for s in pl["shots"]].count("chain") == 4 and st.get("state", {}) == {}


def test_the_states_and_the_dearer_edits_are_in_the_films_money_and_it_still_fits(states, setting):
    for film in (0, 1):
        _sc, pl = _plan(film); u = TK.usd(pl); n = sum(s["src"] == "chain" for s in pl["shots"]); setting("FELT_STATES_ON", "FALSE"); v = TK.usd(pl); setting("FELT_STATES_ON", "TRUE")
        assert u["takes"]["edit"] == v["takes"]["edit"] + n * KIN.lib()["picture_tries"]["change"] - sum(s["i"] >= 3 and not s.get("inside") for s in TK._shots(pl, ("picture",))) and u["pictures"] > v["pictures"], (u, v)
        m = KIN.lib()["meter"]["clip"]; assert u["pictures"] + u["order"] + (m["load_s"] + 2 * 125 * m["frame_s"]) * m["usd_s"] <= core.S("FELT_FILM_USD", float), u      # every first order and a second round of two clips; what the machines did not use is there for more
        assert all(s["src"] == "chain" for s in pl["shots"] if s.get("after") is not None), "counting changed the plan"
    m = KIN.lib()["meter"]["edit"]; assert m["ref_s"] == 24.5 and m["take_s"] == 44.0      # MEASURED by part M's proof: an edit that reads two pictures takes 68.4 s


def test_the_looks_at_the_states_are_in_the_rupees_counted_before(states, setting):
    setting("FELT_EYE_ON", "TRUE"); n = TK.looks_most("D"); setting("FELT_STATES_ON", "FALSE"); assert n == TK.looks_most("D") + ORD.SHOTS // 2 > 0      # one look a state


def test_a_shot_made_again_after_the_file_was_looked_at_keeps_its_own_picture(states, wd, monkeypatch):
    road, sc, pl, st = _run(monkeypatch, wd); TK.clips(st, sc, pl, "SHK", wd); sc2, pl2 = _plan(); st2 = TK.begin(sc2, pl2, "SHK", wd, os.path.join(wd, "sheet.png"), {5: "a hand too many"})
    assert pl2["shots"][5]["src"] == "picture" and TK.follow({4: ""}, pl2["shots"]) == {4: ""} and "5" not in st2["raw"] and st2["pics"].get("5"), "the next try of the same state is offered first"


def test_the_cut_to_a_state_is_no_unplanned_jump_and_a_soft_one_is_no_missing_scene(states, wd, monkeypatch):
    from whatifs import shortab as AB
    _road, _sc, pl, st = _run(monkeypatch, wd); own = [float(x["start"]) for x in pl["scenes"][1:]]; at = [float(s["start"]) for s in pl["shots"] if s.get("state") is not None]; assert len(at) == 4
    for cuts in (own + at, own + at[:1], own): monkeypatch.setattr(AB, "cuts_of", lambda *a, _c=sorted(cuts), **k: [(c, 90.0) for c in _c]); r = AB.scenes_report("x.mp4", pl, "D"); assert r["problems"] == [] and r["found"] == r["planned"] == 4, r
    monkeypatch.setattr(AB, "cuts_of", lambda *a, **k: [(c, 90.0) for c in sorted(own + [at[0] + 1.5])]); assert "unplanned jump" in " ".join(AB.scenes_report("x.mp4", pl, "D")["problems"])      # a jump inside a clip still is one


# ------------------------------------------------------------------ marks are never asked of a clip maker
def test_a_move_that_asks_a_clip_maker_for_blood_frost_or_red_skin_is_refused():
    for f in _films(): assert ORD.misses(FELT.carry(copy.deepcopy(f))) == []
    for words, bad in (("His chest heaves, frost whitens his brows", "frost"), ("Blood runs down his arm, his arm jerks", "blood"), ("His hands jerk and turn red", "turn red"), ("His fingers go white and claw", "go white")):
        f = copy.deepcopy(_films()[0]); f["shots"][5]["move"] = words; m = [x for x in ORD.misses(FELT.carry(f)) if "a mark" in x]; assert len(m) == 1 and "shot 6" in m[0] and bad in m[0].lower(), (words, ORD.misses(FELT.carry(f)))
    f = copy.deepcopy(_films()[1]); f["shots"][4]["move"] = "The fern marks climb over his jaw, his head jerks"; assert any("a mark" in x and "fern" in x for x in ORD.misses(FELT.carry(f)))
    assert "never in a move" in ORD.ORDER and not [k["id"] for k in KIN.lib()["kinds"] if re.search(r"what is on him spreads|frost|blood", k["words"].get("move") or "")]


# ------------------------------------------------------------------ what he wears
def test_clothes_and_boots_are_dark_and_plain_and_named_in_every_order(states, wd, monkeypatch):
    for gear, why in (("orange sweater with one broad white band, dark trousers, black boots", "band"), ("dark striped jumper, dark trousers, black boots", "striped"), ("plain dark jumper, dark trousers, white sneakers", "white"), ("plain dark jumper, dark trousers", "feet")):
        f = copy.deepcopy(_films()[0]); f["gear"] = gear; m = [x for x in ORD.misses(FELT.carry(f)) if "gear" in x]; assert m and why in " ".join(m), (gear, m)
    line = re.search(r"ONE GEAR:.*", ORD.ORDER).group(0); assert not re.search(r"\borange\b|white", line.split("it is:")[1]) and "boots" in line
    road, sc, pl, st = _run(monkeypatch, wd); TK.clips(st, sc, pl, "SHK", wd)
    for w, o in road.asked:
        for j in o:
            i = int(j["key"].split(":")[0].split("+")[0]); s = pl["shots"][i]
            if not j["key"].endswith((":inside", ":flash")): assert FELT.worn_here(s).rstrip(".") in j["words"], (j["key"], j["words"])


# ------------------------------------------------------------------ a rise and a fall
def test_he_shoots_up_is_a_clip_of_him_sinking_played_backwards(states, wd, monkeypatch, tmp_path):
    road, sc, pl, st = _run(monkeypatch, wd); TK.clips(st, sc, pl, "SHK", wd); j = {x["key"]: x for x in road.asked[-1][1]}["1"]; assert "sinks straight down" in j["words"] and "ursts upward" not in j["words"] and j["kind"]["way"] == "down" and st["back"] == [1]
    raws = {int(i): p for i, p in st["raw"].items()}; c = os.path.join(wd, "c1.mp4"); assert TK.shot(st, raws, pl["shots"], pl["shots"][1], c, wd, "SHK", None, {}, 180, 320) == 0
    raw = moving(tmp_path / "r.mp4", seed=3, n=125); v = frames(raw); s = dict(pl["shots"][1], camera={"zoom": [1.0, 1.0], "look": [[.5, .5], [.5, .5]], "roll": [0, 0], "shake": 0, "blur": 0}); out = str(tmp_path / "o.mp4"); r = TK.cut(raw, out, s, 180, 320, back=True); w = frames(out)
    d = lambda a, b: float(np.abs(a.astype(int) - b.astype(int)).mean()); assert d(w[-1], v[1]) < 12 < d(w[0], v[1]) and r["back"] is True      # it ends on the picture it was started from: his face out of the water


def test_a_clip_that_another_goes_on_from_and_a_throw_are_never_turned_round(states, wd, monkeypatch):
    road, sc, pl, st = _run(monkeypatch, wd, none={"2:state"}); TK.clips(st, sc, pl, "SHK", wd); assert st.get("back") == [] and "sinks straight down" not in {x["key"]: x for x in road.asked[-1][1]}["1"]["words"]
    w2 = os.path.join(wd, "two"); os.makedirs(w2); cv2.imwrite(os.path.join(w2, "sheet.png"), np.full((640, 480, 3), 150, np.uint8)); road, sc, pl, st = _run(monkeypatch, w2, film=1); TK.clips(st, sc, pl, "SHK", w2); assert st.get("back") == []


def test_a_fall_ends_in_a_zoom_into_the_dark_by_code(states, tmp_path, setting):
    sc, pl = _plan(); a, b = pl["shots"][0], pl["shots"][1]; assert a["fall"] is True and not b.get("fall")
    im = np.full((320, 180, 3), 200, np.uint8); cv2.circle(im, (60, 230), 26, (6, 6, 6), -1); w = cv2.VideoWriter(str(tmp_path / "r.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (180, 320)); [w.write(im) for _ in range(125)]; w.release()
    out = str(tmp_path / "o.mp4"); TK.cut(str(tmp_path / "r.mp4"), out, a, 180, 320); v = frames(out); n = len(v); mid = v[n - 1 - int(TK.FALL_S * 30) - 2]; assert mid.mean() > 120 and v[-1].mean() < 25, (mid.mean(), v[-1].mean())
    q = v[n - 6]; dark = lambda f: float((cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) < 60).mean()); assert dark(q) > 2 * dark(mid)      # it goes INTO the dark, it is no plain fade
    setting("FELT_STATES_ON", "FALSE"); assert not _plan()[1]["shots"][0].get("fall")


# ------------------------------------------------------------------ the second round asks in other words
def test_the_one_more_round_asks_with_new_words_not_with_new_seeds_alone(states, wd, monkeypatch):
    road, sc, pl, st = _run(monkeypatch, wd, bad={"clip_3_0", "clip_3_1"}); TK.clips(st, sc, pl, "SHK", wd); a, b = [[j for j in o if j["key"] == "3"][0] for w, o in road.asked if w == "clips"]
    assert a["words"] != b["words"] and a["seed"] != b["seed"] and "Nothing and nobody else comes into the picture" in b["words"] and "hands" in b["words"].split(".")[0] and KIN.refused(b["words"], "move") == [] and FELT.worn_here(pl["shots"][3]).rstrip(".") in b["words"], b["words"]
