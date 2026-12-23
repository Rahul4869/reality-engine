"""FELTK (23 Dec 2026, "what the first exam changed"): longer clips and their seconds counted before a machine is asked, the middle of a take, the look that chooses, one more round, the dropped shot, and no
publishing while the look is not proven. Every machine, maker and look is a stand-in, Rs 0."""
import json, os, re
import cv2, numpy as np
import pytest
from whatifs import core, kinds as KIN, looks as LK, takes as TK
from tests.feltk_standins import frames, moving, stand_in
from tests.test_feltk_takes import _own, _plan, _the_form, wd      # noqa: F401 (the form's cells, the film's folder)


# ------------------------------------------------------------------ the length
def test_a_clip_is_asked_long_enough_and_the_film_stays_under_its_stop():
    for film in (0, 1):
        _sc, pl = _plan(film); u = TK.usd(pl); assert u["sum"] <= 3.6 and u["takes"]["clip"] >= 8 * 2 + 4, u
        for s in TK._shots(pl):
            k = TK._kind(s); n = TK._frames(pl, s, k); kid = TK._child(pl, s); assert (n - 1) % 4 == 0 and n <= TK.FRAMES_MOST == 169, (s["i"], n)
            if kid is None and k["id"] not in ("breaks",): assert n >= (169 if s["src"] == "chain" else 125), (s["i"], k["id"], n)      # nobody goes on from it: room to choose the piece in
            assert TK.holds(pl, s, k) >= s["end"] - s["start"] - 0.02, (s["i"], TK.holds(pl, s, k), s["end"] - s["start"])


def test_a_second_round_starts_the_clip_machine_once_more_and_is_counted():
    _sc, pl = _plan(); L = KIN.lib(); m = L["meter"]["clip"]; u = TK.usd(pl); clips = sum(TK._frames(pl, s, TK._kind(s)) * TK._tries(s, TK._kind(s)) for s in TK._shots(pl))
    assert u["clips"] == pytest.approx((2 * m["load_s"] + (clips + L["remakes"] * TK.FRAMES_MOST) * m["frame_s"]) * m["usd_s"], abs=0.02)


def test_pictures_that_cost_more_than_forecast_take_the_second_round_and_not_the_clips(wd, monkeypatch, setting):
    """The meter is a forecast: what the pictures cost over it comes out of the one more round, never out of the order of the clips (they would all be bought)."""
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m"), bad={"clip_2_0", "clip_2_1"}); sc, pl = _plan(); _own(pl, wd); u = TK.usd(pl); now = [0.0]; monkeypatch.setattr(TK, "used", lambda ep: now[0] + u["order"] * sum(1 for w, _j in road.asked if w == "clips"))
    st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); now[0] = 3.6 - u["order"] - 0.01; TK.changes(st, sc, pl, "SHK", wd); now[0] = 3.6 - u["order"] - 0.01; assert now[0] > u["pictures"]
    TK.clips(st, sc, pl, "SHK", wd); assert [w for w, _j in road.asked].count("clips") == 1 and len(st["raw"]) >= 5 and "no second round: the film's stop" in st["why"], st["why"]
    road.asked.clear(); now[0] = 3.6 - u["order"] + 0.02; st = {**st, "done": []}; TK.clips(st, sc, pl, "SHK", wd); assert road.asked == []      # not a cent over the stop


def test_a_cent_over_the_stop_gives_up_the_second_round_and_not_the_free_road(wd, monkeypatch, setting):
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); _own(pl, wd); u = TK.usd(pl); setting("FELT_FILM_USD", str(round(u["pictures"] + u["order"] + 0.02, 2))); assert u["sum"] > core.S("FELT_FILM_USD", float)
    st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); assert [w for w, _j in road.asked] == ["pictures", "pictures"] and st["why"] == ""
    setting("FELT_FILM_USD", str(round(u["pictures"] + u["order"] - 0.02, 2))); wd2 = os.path.join(wd, "b"); os.makedirs(wd2); st = TK.begin(sc, pl, "SHK", wd2, os.path.join(wd, "sheet.png")); assert len(road.asked) == 2 and "the film's stop" in st["why"]


def test_a_film_too_short_for_its_words_is_not_begun(wd, monkeypatch):
    """A shot longer than the longest clip of the machines, at the slowest a take is ever played: no machine is asked and nothing is bought."""
    road, _p = stand_in(monkeypatch, os.path.join(wd, "m")); sc, pl = _plan(); _own(pl, wd); assert TK.too_short(pl) == ""
    late = pl["shots"][3]["i"]
    for s in pl["shots"][4:]: s["start"] += 9; s["end"] += 9
    pl["shots"][3]["end"] += 9; why = TK.too_short(pl); assert f"shot {late + 1}" in why and "169 frames" in why, why
    with pytest.raises(RuntimeError, match="too short for its words"): TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png"))
    assert road.asked == []


def test_the_piece_is_the_middle_of_the_take_and_not_the_second_of_most_change():
    k = KIN.get("cut-open"); lo, hi = k["cut"]["head"], 125 - k["cut"]["tail"]; a, b, sp = TK._window(125, 24, 2.0, k, False, False); assert abs((a + b) / 2 - (lo + hi) / 2) <= 1, (a, b)
    a, b, sp = TK._window(125, 24, 2.0, k, False, False, start=True); assert a == lo      # him thrown at the lens: on from where the other clip ends, never into the frames that are never shown


def test_a_jump_code_found_is_cut_around():
    k = KIN.get("cut-open"); mid = TK._window(125, 24, 2.0, k, False, False); j = (mid[0] + mid[1]) // 2 - 12; a, b, _s = TK._window(125, 24, 2.0, k, False, False, jumps=[j]); assert not a <= j < b - 1, (a, b, j)


def test_one_slow_line_is_no_reason_and_the_films_seconds_are():
    """One shot a little over its clip is slowed a little (as any take); clips that together show less than the words last are a film not begun."""
    _sc, pl = _plan(); s = pl["shots"][3]; h = TK.holds(pl, s, TK._kind(s)); s["end"] = s["start"] + 1.15 * max(h, 5.7); assert TK.too_short(pl) == ""
    for s in TK._shots(pl): s["end"] = s["start"] + 9; s["end"] = s["start"] + 1.2 * TK.holds(pl, s, TK._kind(s))
    assert "the clips show" in TK.too_short(pl) and "the words last" in TK.too_short(pl), TK.too_short(pl)


# ------------------------------------------------------------------ the look that ranks (BRIEFS/EYE_EXAM.md)
class Eye:
    """The look's stand-in in models.ask_watch's shape: puts the take whose FILE it is told first (it is shown letters only, in an order of the code's own), keeps what it was asked."""
    def __init__(self, best=None, answer=None): self.best, self.answer, self.asked = best or {}, answer, []
    def __call__(self, role, system, prompt, views, **k):
        from whatifs import models as M
        assert role == "take_look" and M.CHAINS[M.ROUTES[role][0]][0] == ("c", "sonnet"); n = re.findall(r"[A-Z]", prompt.split("takes named ")[1].split(".")[0]); self.asked.append({"q": prompt, "names": n, "views": [v["label"] for v in views], "files": [f for v in views for f in v["frames"]], "system": system})
        if self.answer is not None: return self.answer
        name = os.path.basename(views[-1]["frames"][0]); order = self.best.get("_".join(name[:-4].split("_")[1:3])); at = json.load(open(views[-1]["frames"][0] + ".json"))
        rank = sorted(n, key=lambda x: order.index(at[x]) if order else at[x]); return {"sheet": "s", "faults": {rank[0]: ["ugly_colour"]}, "rank": rank, "none_usable": True}


def _none(*shots): return {f"clip_{n - 1}_{q}" for n in shots for q in range(6)}      # every free take of these shots is broken, the second round's too
def _look(monkeypatch, wd, setting, on=True, bad=(), **k):
    from whatifs import models as M
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m"), bad=bad); setting("FELT_EYE_ON", "TRUE" if on else "FALSE"); eye = Eye(**k); monkeypatch.setattr(M, "ask_watch", eye); sc, pl = _plan(); _own(pl, wd); return road, pick, eye, sc, pl


def _through(sc, pl, wd): st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); return st


def test_the_look_is_not_asked_while_its_cell_is_off(wd, monkeypatch, setting):
    assert core.DEFAULTS["FELT_EYE_ON"][0] == "FALSE"; road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, on=False); st = _through(sc, pl, wd); assert eye.asked == [] and len(st["raw"]) == 8


def test_the_question_is_the_exams_own_with_this_films_words_in_it(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting); _through(sc, pl, wd); q = next(a["q"] for a in eye.asked if "_1_clip" in a["files"][-1]); s = pl["shots"][0]
    for w in ("You choose between takes made by an AI for one shot of a short vertical film.", "Answer only from what you see on it.", "A clip sheet has one row a take: 9 frames in time order from left to right, the second written small under each.",
              "- other_man: is it clearly another man or another face than the man named above, or does his face turn into another one?", "- posed: does he pose like a model for a photo instead of being in it?", "STEP 2. Rank ALL takes, best first",
              "Of a clip only its best 1 to 3 seconds are used: a fault outside them does not count.", "set none_usable to true, and rank them all the same.", "THE MAN: as in the reference picture."): assert w in q, w
    assert s["picture"].rstrip(".") in q and all(m.rstrip(".") in q for m in s["moves"]) and sc["gear"].split(",")[0] in q and sc["ordeal"]["what"] in q and "parachute" not in q and "thundercloud" not in q      # this film's man, clothes and event, not the exam's
    assert KIN.get(s["kind"])["eye"] in q and "Wrong:" in KIN.get(s["kind"])["eye"]                                                        # the traps stand in the shot's own words
    for w in ("score", "out of 10", "engag", "exciting", "emotion", "rate "): assert w not in q.lower(), w                                  # an order, no mark


def test_every_picture_and_clip_order_is_ranked_and_the_first_one_is_used(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, best={"1_clip": [1, 0], "1_edit": [2, 0, 1]}); st = _through(sc, pl, wd); kinds = {f.split("_", 1)[1].split("_", 1)[1].split("_")[0].split(".")[0] for a in eye.asked for f in [os.path.basename(a["files"][-1])]}
    assert {"scene", "edit", "clip"} <= kinds and all(a["views"] == ["THE MAN", "THE SHEET"] for a in eye.asked if "_clip" in a["files"][-1])
    assert st["raw"]["0"].endswith("_1.mp4") and [r["take"] for r in st["table"] if r["shot"] == 1 and r["what"] == "edit" and r["used"]] == [3] and st["pics"]["0"][0] == os.path.join(wd, "takes", next(r["file"] for r in st["table"] if r["shot"] == 1 and r["what"] == "edit" and r["used"]))
    row = next(r for r in st["table"] if r["what"] == "clip" and r["shot"] == 1 and r["used"]); assert row["take"] == 2 and "look" in row["chosen"] and "none" in row["chosen"] and row["seen"] == ["ugly_colour"]      # what it would not cut is written, and used all the same: it cannot refuse
    assert all(r["ok"] for r in st["table"])                                                                                                # its fault marks throw nothing out


def test_a_sheet_holds_at_most_six_in_an_order_of_its_own_and_more_go_to_a_final(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting); _through(sc, pl, wd); mine = [a for a in eye.asked if os.path.basename(a["files"][-1]).startswith("sheet_1_scene")]
    assert [len(a["names"]) for a in mine] == [6, 6, 4] and all(len(a["names"]) <= 6 for a in eye.asked)                                      # 12 scenes: two sheets, then the two best of each
    from PIL import Image
    for a in eye.asked: assert max(Image.open(a["files"][-1]).size) <= 1990
    order = [list(json.load(open(a["files"][-1] + ".json")).values()) for a in eye.asked]; assert any(o != sorted(o) for o in order) and "Row" not in mine[0]["q"]


def test_the_pictures_get_the_tries_and_the_turns_first_picture_the_most():
    for film in (0, 1):
        _sc, pl = _plan(film); u = TK.usd(pl); own = [s for s in TK._shots(pl, ("picture",)) if not s.get("inside")]; n = {s["i"]: TK._seeds(pl, s) for s in own}; t = TK._turn(pl); assert n[t] == max(n.values()) > sorted(n.values())[-2] >= 12 and u["sum"] <= 3.6, (n, u)
        assert all(TK._tries(s, TK._kind(s)) == 2 for s in TK._shots(pl)) and KIN.lib()["picture_tries"]["edit"] == 3


def test_a_shot_without_a_take_is_one_more_round_then_the_paid_maker(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, bad=_none(4)); st = _through(sc, pl, wd); orders = [j for w, j in road.asked if w == "clips"]; assert len(orders) == 2, [len(o) for o in orders]
    kid = [s["i"] for s in pl["shots"] if s.get("after") == 3 and s["src"] == "chain"]; assert {j["key"] for j in orders[1]} == {"3", *map(str, kid)} and sum(j["tries"] for j in orders[1]) <= KIN.lib()["remakes"]
    assert {j["seed"] for j in orders[1]}.isdisjoint({j["seed"] for j in orders[0]}) and "3" not in st["raw"] and "2" in st["raw"]
    assert "shot 4 (still)" in TK.says(st) and "again" in {r["what"] for r in st["table"]}, TK.says(st)
    _through(sc, pl, wd); assert len([1 for w, _j in road.asked if w == "clips"]) == 2                                                       # a third one never


def test_a_faulty_take_is_asked_once_more_without_a_look_too(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, on=False, bad={"clip_2_0", "clip_2_1"}); again = road.clips
    def clips(jobs, ep):
        out = again(jobs, ep)
        if len([1 for w, _j in road.asked if w == "clips"]) == 2: road.bad.clear()
        return out
    monkeypatch.setattr(road, "clips", clips); st = _through(sc, pl, wd); assert "2" in st["raw"] and len(st["raw"]) == 8, TK.says(st)


def test_a_look_that_cannot_answer_leaves_codes_choice(wd, monkeypatch, setting):
    from whatifs import models as M
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting); s = pl["shots"][0]; p = [moving(os.path.join(wd, f"t{i}.mp4"), seed=i) for i in range(2)]; k = TK._kind(s)
    for a in ({}, {"rank": "A"}, {"rank": ["A"]}, {"rank": ["A", "Z"]}, {"rank": ["A", "A"]}, []):
        monkeypatch.setattr(M, "ask_watch", lambda *x, _a=a, **q: _a); r = TK._pick(p, k, None, TK.Look(sc, s, k, "SHK", wd, "clip")); assert r["i"] == 0 and "look" not in r["why"], a
    def gone(*a, **q): raise RuntimeError("no model could look")
    monkeypatch.setattr(M, "ask_watch", gone); assert TK._pick(p, k, None, TK.Look(sc, s, k, "SHK", wd, "clip"))["i"] == 0


def test_the_ways_and_the_man_are_written_and_throw_nothing_out(wd, monkeypatch, setting):
    """takepick.code rejects dead files alone; what it says of the way, the man and the gear stands on the row."""
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, on=False)
    def all_wrong(paths, kind, ref=None, look=None): return {"i": None, "why": "no take passes", "each": [{"ok": False, "why": ["wrong_way", "wrong_gear"], "second": (0, 1), "m": {}} for _ in paths]}
    monkeypatch.setattr(pick, "choose", all_wrong); st = _through(sc, pl, wd); assert len(st["raw"]) == 8 and all(r["ok"] for r in st["table"]) and st["table"][-1]["why"] == ["wrong_way", "wrong_gear"]


# ------------------------------------------------------------------ the paid maker's clip, the dropped shot
def _shot(monkeypatch, wd, setting, none=(), broken=(), pace=1.0):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, bad=_none(*none) | {f"raw{n - 1}" for n in none})      # what is bought for these shots is a dead clip too
    for s in pl["shots"]: s["start"], s["end"] = round(s["start"] * pace, 3), round(s["end"] * pace, 3)
    st = _through(sc, pl, wd); raws = {int(i): p for i, p in st["raw"].items()}; bought = []
    def clip(img, text, path, ep, sheet, seed=None):
        i = int(os.path.basename(path)[3:-4]); bought.append(i)
        if i in broken: raise RuntimeError("clip: the seller refused - nothing billed")
        moving(path, seed=i, n=121)
    monkeypatch.setattr(LK, "clip", clip)
    def run():
        return [TK.shot(st, raws, pl["shots"], s, os.path.join(wd, f"c{s['i']}.mp4"), wd, "SHK", "sheet.png", {}, 180, 320) for s in TK._shots(pl)]
    return st, pl, run, bought


def test_a_shot_no_maker_can_make_is_dropped_and_the_one_before_it_goes_on(wd, monkeypatch, setting):
    st, pl, run, bought = _shot(monkeypatch, wd, setting, none={4}, pace=0.75); run(); assert bought == [3]      # bought once, looked at, not usable either
    assert st["dropped"] == [3] and "shot 4 dropped" in TK.says(st)
    a, b = frames(os.path.join(wd, "c2.mp4")), frames(os.path.join(wd, "c3.mp4")); s = pl["shots"][3]; from whatifs import shorts2 as SH
    assert len(b) == SH._frames(s) and float(np.abs(a[-1].astype(int) - b[0].astype(int)).mean()) < 25                                      # the same take runs on over it


def test_a_clip_nobody_sold_is_dropped_too_but_never_two_and_never_the_worst(wd, monkeypatch, setting):
    st, pl, run, bought = _shot(monkeypatch, wd, setting, none={4, 7}, broken={3, 6})
    with pytest.raises(RuntimeError, match="nothing billed"): run()
    st["dropped"] = []; worst = pl["felt"]["worst"] - 1; s = pl["shots"][worst]
    with pytest.raises(RuntimeError, match="boom"): TK.drop(st, pl["shots"], s, os.path.join(wd, "x.mp4"), wd, "SHK", 180, 320, RuntimeError("boom"), worst=True)


# ------------------------------------------------------------------ never published while the look is not proven
def test_an_ordeal_is_for_the_desks_eye_only_until_the_look_is_proven(wd, monkeypatch, setting):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting); assert "look" in TK.eye_only(pl) and TK.eye_only({"felt": {}}) == "" and TK.eye_only({}) == ""
    pick.proven = True; assert TK.eye_only(pl) == ""


def test_the_looks_are_a_line_of_the_one_cost_model_only_when_they_are_asked(wd, monkeypatch, setting):
    from whatifs import costguard as CG
    road, pick, eye, sc, pl = _look(monkeypatch, wd, setting, on=False); key = lambda: [x for x in CG.lines("short", fmt="D") if x["key"] == "take_looks"]
    assert key() == []; setting("FELT_EYE_ON", "TRUE"); q = key(); assert len(q) == 1 and q[0]["calls"] == {"watch:take_look": q[0]["n"]} and "take_look" in CG.PRODUCTION; st = _through(sc, pl, wd); assert 25 <= len(eye.asked) <= q[0]["n"], len(eye.asked)
    assert 0.3 <= q[0]["inr"] / (core.S("USD_INR", float) or 117) <= 0.8, q[0]                                                              # the exam's price: about USD 0.39 a film
    setting("FELT_TRIES_ON", "FALSE"); setting("FELT_FREE_PICTURES_ON", "FALSE"); assert key() == []                                         # bought once, nothing to choose between
    setting("FELT_TRIES_ON", "TRUE"); assert key(); setting("FELT_LONG_ON", "TRUE"); assert key() == []                                      # the 50-second form: no line
