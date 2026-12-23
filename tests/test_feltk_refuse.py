"""FELTK (23 Dec 2026, "the refuser's exam: it FAILED as a gate; how it is used all the same"): the second question is asked of the winner of a shot alone; a thing that does not belong in it orders one more
round and nothing else does; a refused take is never lost. And what is asked less often because it goes wrong: a mushroom cloud, hail as single balls, an open belly. Every machine and look is a stand-in."""
import json, os
import pytest
from whatifs import core, kinds as KIN, takes as TK
from tests.test_feltk_look import Eye, _look, _through
from tests.test_feltk_takes import _plan, _the_form, wd      # noqa: F401 (the form's cells, the film's folder)


REFUSE = TK.refuse


class Both(Eye):
    """Both questions' stand-in: `yes` = {shot: what the refuser answers yes to}, the first question as Eye."""
    def __init__(self, yes=None, raw=None, **k): super().__init__(**k); self.yes, self.raw, self.second = yes or {}, raw, []
    def __call__(self, role, system, prompt, views, **k):
        from whatifs import models as M
        if role != "take_refuse": return super().__call__(role, system, prompt, views, **k)
        assert M.CHAINS[M.ROUTES[role][0]][0] == ("c", "sonnet"); n = int(os.path.basename(views[1]["frames"][0]).split("_")[1].split(".")[0]); self.second.append({"q": prompt, "shot": n, "files": [f for v in views for f in v["frames"]], "views": [v["label"] for v in views]})
        y = self.yes.get(n, []); return self.raw if self.raw is not None else {"take": "x", "seen": "a man on dark ice", "yes": y, "cut": "yes" if y else "no", "fault": y[0] if y else "none"}


def _both(monkeypatch, wd, setting, on=True, bad=(), **k):
    from whatifs import models as M
    road, pick, _e, sc, pl = _look(monkeypatch, wd, setting, bad=bad); monkeypatch.setattr(TK, "refuse", REFUSE); eye = Both(**k); monkeypatch.setattr(M, "ask_watch", eye); setting("FELT_REFUSE_ON", "TRUE" if on else "FALSE"); return road, eye, sc, pl


def _orders(road): return [j for w, j in road.asked if w == "clips"]
def _alone(pl): return next(s for s in TK._shots(pl) if s["src"] == "picture" and TK._child(pl, s) is None and not TK._kind(s).get("lead"))      # a shot nobody goes on from


def test_it_ships_off_and_off_asks_nothing(wd, monkeypatch, setting):
    from whatifs import costguard as CG
    assert core.DEFAULTS["FELT_REFUSE_ON"][0] == "FALSE"; road, eye, sc, pl = _both(monkeypatch, wd, setting, on=False, yes={n: ["foreign_thing"] for n in range(1, 9)}); st = _through(sc, pl, wd)
    assert eye.second == [] and len(_orders(road)) == 1 and len(st["raw"]) == 8 and not [x for x in CG.lines("short", fmt="D") if x["key"] == "take_refusals"]


def test_only_the_winner_of_each_shot_is_asked_with_the_question_that_was_measured(wd, monkeypatch, setting):
    road, eye, sc, pl = _both(monkeypatch, wd, setting, best={"1_clip": [1, 0]}); st = _through(sc, pl, wd); assert sorted(x["shot"] for x in eye.second) == list(range(1, 9)) and len(_orders(road)) == 1 and len(st["raw"]) == 8
    a = next(x for x in eye.second if x["shot"] == 1); q = a["q"]; assert a["views"] == ["THE MAN", "THE SHEET", "LARGE"] and len(a["files"]) == 4
    for w in ("You check ONE take made by an AI for one shot of a short vertical film:", "Think of a viewer who sees it once, at full speed, on a phone.", 'FIRST write "seen"', "Of a clip only its best 2 seconds in a row are used: yes only if no 2 seconds are free of it.",
              "- foreign_thing: does something stand in it that does not belong and catches the eye: a bar or handle over his head, a second man or parachute, an object out of nowhere, writing?", "NOT asked, never a reason to cut: colour of lips or skin", "LAST: would you have to cut this take out of the film because of a yes above?"): assert w in q, w
    assert sc["ordeal"]["what"] in q and "sucked up into a thundercloud" not in q and TK.wish(pl["shots"][0], TK._kind(pl["shots"][0])) in q
    from PIL import Image
    for f in a["files"]: assert max(Image.open(f).size) <= 1990
    row = next(r for r in st["table"] if r["what"] == "clip" and r["shot"] == 1 and r["used"]); assert row["take"] == 2 and row["refuser"]["seen"] == "a man on dark ice" and all("refuser" not in r or r["refuser"] == {} for r in st["table"] if not r["used"])


def test_a_thing_that_does_not_belong_orders_one_more_round_and_the_old_take_is_ranked_with_the_new(wd, monkeypatch, setting):
    _sc, p0 = _plan(); n = _alone(p0)["i"] + 1
    for best, old in (([0, 1, 2, 3, 4], True), ([4, 3, 2, 1, 0], False)):
        d = os.path.join(wd, str(old)); os.makedirs(d); __import__("shutil").copy(os.path.join(wd, "sheet.png"), d)
        road, eye, sc, pl = _both(monkeypatch, d, setting, yes={n: ["foreign_thing"]}, best={f"{n}_again": best}); st = _through(sc, pl, d); o = _orders(road)
        assert len(o) == 2 and [j["key"] for j in o[1]] == [str(n - 1)] and o[1][0]["tries"] == KIN.lib()["remakes"] and o[1][0]["seed"] not in {j["seed"] for j in o[0]}
        last = eye.asked[-1]; assert len(last["names"]) == 1 + KIN.lib()["remakes"] and "again" in last["files"][-1]                                # the old winner and the new ones on one sheet
        was = next(r for r in st["table"] if r["what"] == "clip" and r["shot"] == n and r.get("refuser")); assert was["refuser"]["yes"] == ["foreign_thing"] and len(st["raw"]) == 8
        assert (was["file"].split("__")[-1] in st["raw"][str(n - 1)]) is old, (best, st["raw"][str(n - 1)])
        assert len(eye.second) == 8 and len(_orders(road)) == 2; _through(sc, pl, d); assert len(_orders(road)) == 2 and len(eye.second) == 8            # one more round, never two; the new one is not asked again


def test_every_other_answer_is_written_and_orders_nothing(wd, monkeypatch, setting):
    yes = {n: y for n, y in enumerate((["main_thing_wrong"], ["man_too_far"], ["broken_body", "other_man"], ["wrong_way"], ["still"], [], ["main_thing_wrong", "still"], ["other_man"]), 1)}
    road, eye, sc, pl = _both(monkeypatch, wd, setting, yes=yes); st = _through(sc, pl, wd); assert len(_orders(road)) == 1 and len(st["raw"]) == 8
    assert {r["shot"]: r["refuser"]["yes"] for r in st["table"] if r["what"] == "clip" and r["used"]} == yes and all(r["ok"] for r in st["table"])


def test_a_refused_take_the_next_shot_goes_on_from_is_kept(wd, monkeypatch, setting):
    road, eye, sc, pl = _both(monkeypatch, wd, setting, yes={s["i"] + 1: ["foreign_thing"] for s in TK._shots(_plan()[1]) if TK._child(_plan()[1], s) is not None}); st = _through(sc, pl, wd)
    assert eye.second and len(_orders(road)) == 1 and len(st["raw"]) == 8, "a new take of it would tear the next shot off"


def test_a_shot_with_no_take_comes_before_a_refused_one(wd, monkeypatch, setting):
    _sc, p0 = _plan(); a = [s["i"] for s in TK._shots(p0) if s["src"] == "picture" and TK._child(p0, s) is None and not TK._kind(s).get("lead")]; assert len(a) >= 2
    road, eye, sc, pl = _both(monkeypatch, wd, setting, bad={f"clip_{a[1]}_0", f"clip_{a[1]}_1"}, yes={a[0] + 1: ["foreign_thing"]}); st = _through(sc, pl, wd); o = _orders(road)
    assert [j["key"] for j in o[1]] == [str(a[1]), str(a[0])] and sum(j["tries"] for j in o[1]) <= KIN.lib()["remakes"] and str(a[0]) in st["raw"]


@pytest.mark.parametrize("raw", [{}, [], {"yes": "foreign_thing"}, {"seen": 3}, "x"])
def test_an_answer_nobody_can_read_orders_nothing(wd, monkeypatch, setting, raw):
    road, eye, sc, pl = _both(monkeypatch, wd, setting, raw=raw); st = _through(sc, pl, wd); assert len(_orders(road)) == 1 and len(st["raw"]) == 8 and len(eye.second) == 8


def test_a_look_that_breaks_orders_nothing(wd, monkeypatch, setting):
    from whatifs import models as M
    road, eye, sc, pl = _both(monkeypatch, wd, setting)
    def gone(role, *a, **k):
        if role == "take_refuse": raise RuntimeError("no model could look")
        return eye(role, *a, **k)
    monkeypatch.setattr(M, "ask_watch", gone); st = _through(sc, pl, wd); assert len(_orders(road)) == 1 and len(st["raw"]) == 8


def test_it_is_a_line_of_the_one_cost_model(wd, monkeypatch, setting):
    from whatifs import costguard as CG
    road, eye, sc, pl = _both(monkeypatch, wd, setting, yes={_alone(_plan()[1])["i"] + 1: ["foreign_thing"]}); L = {x["key"]: x for x in CG.lines("short", fmt="D")}; q = L["take_refusals"]; _through(sc, pl, wd)
    assert q["calls"] == {"watch:take_refuse": q["n"]} and q["n"] == len(eye.second) == 8 and "take_refuse" in CG.PRODUCTION and len(eye.asked) <= L["take_looks"]["n"] and 0.08 <= q["inr"] / (core.S("USD_INR", float) or 117) <= 0.35, q
    setting("FELT_TRIES_ON", "FALSE"); assert "take_refusals" not in {x["key"] for x in CG.lines("short", fmt="D")}


# ------------------------------------------------------------------ fewer faults made
@pytest.mark.parametrize("words, how, bad", [("a mushroom-shaped cloud over the lake", "picture", True), ("hailstones as big as fists hit him", "picture", True), ("balls of ice fall on him", "move", True), ("his belly is split open, the bowels show", "edit", True),
                                              ("his open stomach", "picture", True), ("white hail streaks past him sideways", "picture", False), ("ribs behind open skin, the lungs dark and stiff", "edit", False), ("he lies on his belly on the ice", "picture", False)])
def test_what_went_wrong_by_hand_is_asked_of_no_maker(words, how, bad): assert bool(KIN.refused(words, how)) is bad, KIN.refused(words, how)


# ------------------------------------------------------------------ what the real machines take (part M)
def test_more_tries_than_a_machine_makes_of_one_job_are_two_jobs(wd, monkeypatch, setting):
    from whatifs import freemotion as FM
    most = FM.MOST_TRIES["scene"]; road, eye, sc, pl = _both(monkeypatch, wd, setting, on=False); road.MOST_TRIES = FM.MOST_TRIES; st = _through(sc, pl, wd); jobs = road.asked[0][1]; t = TK._turn(pl)
    assert all(j["seeds"] <= most for j in jobs) and sum(j["seeds"] for j in jobs if j["key"].split("+")[0] == str(t)) == KIN.lib()["picture_tries"]["turn"] > most and len({j["key"] for j in jobs}) == len(jobs)
    assert len([r for r in st["table"] if r["what"] == "scene" and r["shot"] == t + 1]) == KIN.lib()["picture_tries"]["turn"]
    for w, js in road.asked: assert all((j["seeds"] if w == "pictures" else j["tries"]) <= FM.MOST_TRIES[j.get("make", "clip")] for j in js)


def test_no_machine_is_asked_without_a_passed_proof(wd, monkeypatch, setting):
    road, eye, sc, pl = _both(monkeypatch, wd, setting, on=False); monkeypatch.setattr(road, "on", lambda: False); st = _through(sc, pl, wd); assert road.asked == [] and "no passed proof" in st["why"], st["why"]
