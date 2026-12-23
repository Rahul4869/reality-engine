"""FELTK (23 Dec 2026, "what the first exam changed"): longer clips and their seconds counted before a machine is asked, the middle of a take, the look that chooses, one more round, the dropped shot, and no
publishing while the look is not proven. Every machine, maker and look is a stand-in, Rs 0."""
import json, os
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
    a, b, sp = TK._window(125, 24, 2.0, k, False, False, best=1.5); assert a <= 1.5 * 24 <= b and (a, b) != TK._window(125, 24, 2.0, k, False, False)[:2]      # the look names another
    a, b, sp = TK._window(125, 24, 2.0, k, False, False, best=0.0); assert a == lo                                                                                    # never into the frames that are never shown


def test_a_jump_code_found_is_cut_around():
    k = KIN.get("cut-open"); mid = TK._window(125, 24, 2.0, k, False, False); j = (mid[0] + mid[1]) // 2 - 12; a, b, _s = TK._window(125, 24, 2.0, k, False, False, jumps=[j]); assert not a <= j < b - 1, (a, b, j)


def test_one_slow_line_is_no_reason_and_the_films_seconds_are():
    """One shot a little over its clip is slowed a little (as any take); clips that together show less than the words last are a film not begun."""
    _sc, pl = _plan(); s = pl["shots"][3]; h = TK.holds(pl, s, TK._kind(s)); s["end"] = s["start"] + 1.15 * max(h, 5.7); assert TK.too_short(pl) == ""
    for s in TK._shots(pl): s["end"] = s["start"] + 9; s["end"] = s["start"] + 1.2 * TK.holds(pl, s, TK._kind(s))
    assert "the clips show" in TK.too_short(pl) and "the words last" in TK.too_short(pl), TK.too_short(pl)


# ------------------------------------------------------------------ the look
class Eye:
    """The look's stand-in: answers by the file's name, keeps what it was asked."""
    def __init__(self, none=(), best=None): self.none, self.best, self.asked = set(none), best or {}, []
    def __call__(self, system, prompt, images, episode=None, **k):
        self.asked.append((prompt, len(images))); n = prompt.count("Row ") or 1; i = len(self.asked)
        key = prompt.split("SHOT ")[1].split(".")[0]; bad = key in self.none; order = self.best.get(key) or list(range(1, n + 1))
        return {"takes": [{"take": t, "does_it": not bad, "one_whole_body": True, "same_man": True, "best_moment": 2} for t in range(1, n + 1)], "usable_best_first": [] if bad else order}


def _look(monkeypatch, wd, proven=True, bad=(), **k):
    from whatifs import models as M
    road, pick = stand_in(monkeypatch, os.path.join(wd, "m"), bad=bad); pick.proven = proven; eye = Eye(**k); monkeypatch.setattr(M, "ask_vision", eye); sc, pl = _plan(); _own(pl, wd); return road, pick, eye, sc, pl


def _through(sc, pl, wd): st = TK.begin(sc, pl, "SHK", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHK", wd); TK.clips(st, sc, pl, "SHK", wd); return st


def test_the_look_is_not_asked_while_it_is_not_proven(wd, monkeypatch):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, proven=False); st = _through(sc, pl, wd); assert eye.asked == [] and len(st["raw"]) == 8


def test_one_look_a_shot_all_its_takes_on_one_sheet_the_wish_in_plain_words_and_no_score(wd, monkeypatch):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, best={"1": [3, 1, 2]}); st = _through(sc, pl, wd); clips = [q for q in eye.asked if "moving takes" in q[0]]
    assert len(clips) == 8 and all(n == 2 for _q, n in clips)                                                                             # one sheet and the man's reference
    q = clips[0][0]; s = pl["shots"][0]; assert s["picture"].rstrip(".") in q and all(m.rstrip(".") in q for m in s["moves"]) and q.count("Row ") == 3, q
    for w in ("score", "out of 10", "engag", "felt", "exciting", "emotion", "rate "): assert w not in q.lower(), w                         # closed questions and an order, no mark
    assert st["raw"]["0"].endswith("_2.mp4"), st["raw"]["0"]                                                                               # the third take, by its choice
    row = next(r for r in st["table"] if r["what"] == "clip" and r["shot"] == 1 and r["used"]); assert row["take"] == 3 and "look" in row["chosen"]
    assert os.path.isfile(os.path.join(wd, "takes", "sheet_1_clip.jpg"))                                                                    # what it saw is kept for the next try


def test_none_usable_is_one_more_round_then_the_paid_maker(wd, monkeypatch):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, none={"4"}); st = _through(sc, pl, wd); orders = [j for w, j in road.asked if w == "clips"]; assert len(orders) == 2, [len(o) for o in orders]
    kid = [s["i"] for s in pl["shots"] if s.get("after") == 3 and s["src"] == "chain"]; assert {j["key"] for j in orders[1]} == {"3", *map(str, kid)} and sum(j["tries"] for j in orders[1]) <= KIN.lib()["remakes"]
    assert {j["seed"] for j in orders[1]}.isdisjoint({j["seed"] for j in orders[0]}) and "3" not in st["raw"] and "2" in st["raw"]
    assert "shot 4 (not what the shot asks)" in TK.says(st) and "again" in {r["what"] for r in st["table"]}, TK.says(st)
    _through(sc, pl, wd); assert len([1 for w, _j in road.asked if w == "clips"]) == 2                                                       # a third one never


def test_a_faulty_take_is_asked_once_more_without_a_look_too(wd, monkeypatch):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, proven=False, bad={"clip_2_0", "clip_2_1", "clip_2_2"}); again = road.clips
    def clips(jobs, ep):
        out = again(jobs, ep)
        if len([1 for w, _j in road.asked if w == "clips"]) == 2: road.bad.clear()
        return out
    monkeypatch.setattr(road, "clips", clips); st = _through(sc, pl, wd); assert "2" in st["raw"] and len(st["raw"]) == 8, TK.says(st)


def test_a_look_that_cannot_answer_leaves_codes_choice(wd, monkeypatch):
    from whatifs import models as M
    road, pick, eye, sc, pl = _look(monkeypatch, wd)
    for a in (None, {}, {"takes": "x", "usable_best_first": ["best"]}, {"usable_best_first": [9]}):
        monkeypatch.setattr(M, "ask_vision", lambda *x, _a=a, **k: _a); lk = TK.Look(pl["shots"][0], TK._kind(pl["shots"][0]), "SHK", wd, "clip"); p = [moving(os.path.join(wd, f"t{i}.mp4"), seed=i) for i in range(2)]
        assert lk(p, {}, None) is None and not lk.none, a


def test_the_ways_and_the_man_are_written_and_throw_nothing_out(wd, monkeypatch):
    """takepick.code rejects dead files alone; what it says of the way, the man and the gear stands on the row."""
    road, pick, eye, sc, pl = _look(monkeypatch, wd, proven=False); choose = pick.choose
    def all_wrong(paths, kind, ref=None, look=None): return {"i": None, "why": "no take passes", "each": [{"ok": False, "why": ["wrong_way", "wrong_gear"], "second": (0, 1), "m": {}} for _ in paths]}
    monkeypatch.setattr(pick, "choose", all_wrong); st = _through(sc, pl, wd); assert len(st["raw"]) == 8 and all(r["ok"] for r in st["table"]) and st["table"][-1]["why"] == ["wrong_way", "wrong_gear"]


# ------------------------------------------------------------------ the paid maker's clip, the dropped shot
def _shot(monkeypatch, wd, none=(), broken=(), pace=1.0):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, none=none)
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


def test_a_shot_no_maker_can_make_is_dropped_and_the_one_before_it_goes_on(wd, monkeypatch):
    st, pl, run, bought = _shot(monkeypatch, wd, none={"4"}, pace=0.75); run(); assert bought == [3]      # bought once, looked at, not usable either
    assert st["dropped"] == [3] and "shot 4 dropped" in TK.says(st)
    a, b = frames(os.path.join(wd, "c2.mp4")), frames(os.path.join(wd, "c3.mp4")); s = pl["shots"][3]; from whatifs import shorts2 as SH
    assert len(b) == SH._frames(s) and float(np.abs(a[-1].astype(int) - b[0].astype(int)).mean()) < 25                                      # the same take runs on over it


def test_a_refused_clip_is_dropped_too_but_never_two_and_never_the_worst(wd, monkeypatch):
    st, pl, run, bought = _shot(monkeypatch, wd, none={"4", "7"}, broken={3, 6})
    with pytest.raises(RuntimeError, match="nothing billed"): run()
    st["dropped"] = []; worst = pl["felt"]["worst"] - 1; s = pl["shots"][worst]
    with pytest.raises(RuntimeError, match="boom"): TK.drop(st, pl["shots"], s, os.path.join(wd, "x.mp4"), wd, "SHK", 180, 320, RuntimeError("boom"), worst=True)


# ------------------------------------------------------------------ never published while the look is not proven
def test_an_ordeal_is_for_the_desks_eye_only_until_the_look_is_proven(wd, monkeypatch):
    road, pick, eye, sc, pl = _look(monkeypatch, wd, proven=False); assert "look" in TK.eye_only(pl) and TK.eye_only({"felt": {}}) == "" and TK.eye_only({}) == ""
    pick.proven = True; assert TK.eye_only(pl) == ""


def test_the_looks_are_a_line_of_the_one_cost_model_only_when_they_are_asked(wd, monkeypatch, setting):
    from whatifs import costguard as CG
    road, pick, eye, sc, pl = _look(monkeypatch, wd, proven=False); key = lambda: [x for x in CG.lines("short", fmt="D") if x["key"] == "take_looks"]
    assert key() == []; pick.proven = True; q = key(); assert len(q) == 1 and q[0]["inr"] > 0 and q[0]["calls"] == {"vision": q[0]["n"]}; st = _through(sc, pl, wd); assert len(eye.asked) <= q[0]["n"]
    setting("FELT_TRIES_ON", "FALSE"); setting("FELT_FREE_PICTURES_ON", "FALSE"); assert key()[0]["n"] == 8 and setting("FELT_LONG_ON", "TRUE") is None and key() == []      # a bought clip is looked at too; the 50-second form: no line
