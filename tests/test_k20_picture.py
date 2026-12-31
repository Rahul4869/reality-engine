"""PICTURE AND MOVEMENT (job K20): what a viewer of a flowing film would have seen go wrong, one test each."""
import copy, json
import numpy as np, pytest
from whatifs import comicwrite as CW, core, flowplan as FP, paintalive as PA, paintfilm as PF
from tests.test_flowplan_30dec import LINES, Purse, answer, clock_of, film, paper, times_of


def _rows(prompt): return [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]


# 1 ------------------------------------------------------------------ a clip that was refused
def test_a_scene_that_got_no_clip_is_not_a_frozen_picture(tmp_path, setting):
    import cv2
    from whatifs import motion as MO
    cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(np.random.default_rng(1).integers(0, 255, (54, 96, 3), np.uint8), (1376, 768)))
    shot = {"n": 1, "secs": 4.0, "layers": [{"place": "f"}], "camera": "still", "size": "whole", "words": "", "hits": [], "flow": {"goes": [], "who": []}}
    plan = FP.marked(PF._plan_for({"n": 1}, shot, {"f": {"pic": "a.png", "points": {}, "ground": "none"}}, [], 4.0, 30), shot); plans = [plan]
    assert PA.lay(plans, {}) == 0 and PA.share(plans, {}) == 0      # it still counts as a scene that does not really move
    PF._draw_segment({"plan": plan, "from": 0, "shot_from": 0, "frames": 120, "fps": 30, "shot": 0}, str(tmp_path / "s.mp4"), str(tmp_path)); cap = cv2.VideoCapture(str(tmp_path / "s.mp4")); seen = []
    while True:
        ok, f = cap.read()
        if not ok: break
        seen.append(cv2.resize(f, (160, 90)).astype(float))
    assert min(np.abs(seen[k + 22] - seen[k]).mean() for k in range(0, 96, 12)) > float(core.S("MOVING_CHANGE_MIN", float)), "a held picture"
    name = PA.name_of(plan); clip = {"views": {name: {"pic": "c.mp4", "still": "not_here.png", "secs": 6.0, "head": 0}}}
    assert PA.lay(plans, clip) == 1 and plan["cam"] == {"push": [1, 1]}      # a clip that came home carries its own movement
    assert PA.there(plan, str(tmp_path))["cam"] != {"push": [1, 1]}      # ... and on a machine it did not come down to, the painting is not held still


# 2 ------------------------------------------------------------------ a face that does not change
def test_the_director_and_the_painter_are_told_what_the_faces_feel(tmp_path, monkeypatch, setting):
    seen = []
    def ask(role, prompt, step="", system="", **k): seen.append((system, prompt)); return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask)
    for x in script["lines"]: x["face"] = "scared"
    PF.prepare(p, script, v, wd); system, prompt = seen[0]
    assert all(r.get("face") == "scared" for r in _rows(prompt))
    assert "what each face shows" in system and "how a face changes when the feeling does" in system
    assert all("shows what that one feels" in b["text"] for b in bought[1:])


# 3 ------------------------------------------------------------------ one scene nobody answered
def test_one_scene_without_a_deed_does_not_cost_the_film_its_flow():
    clock = clock_of(); rows = paper(); asked = []
    def ask(role, prompt, **k): asked.append(prompt); return answer(prompt.split("\nAGAIN")[0], bad=(2,))
    made = FP.direct(rows, times_of(clock), clock, Purse(), ask); two = made["scenes"][1]
    assert len(asked) == 2 and "scenes 2 have no place" in asked[1]      # asked once more first, as before
    assert two["n"] == 2 and two["place"] and "what is told in line" in two["goes"][0]["does"] and two["first"] and two["who"] == made["scenes"][0]["who"]
    with pytest.raises(CW.Held): FP.direct(rows, times_of(clock), clock, Purse(), lambda role, prompt, **k: answer(prompt.split("\nAGAIN")[0], bad=tuple(range(2, 40))))      # most of them missing is no answer
    moved = paper(place=lambda i: "harbour" if i else "hill"); late = FP.direct(moved, times_of(clock), clock, Purse(), lambda role, prompt, **k: answer(prompt.split("\nAGAIN")[0], bad=(2,)))["scenes"][1]
    assert late["place"] == "harbour"      # the story has moved on: it is not painted where the one before was
    close = FP.scene_sheets([{"n": n, "place": "hill", "view": "close on his tiny hands", "who": [], "first": "A knot comes loose."} for n in (1, 2, 3, 4)], [], "up_", True)[0]
    assert "tiny hands" in close["fields"][0]["text"]


# 4 ------------------------------------------------------------------ a director who is away
def test_a_director_who_is_away_is_waited_for_and_the_film_still_flows(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF
    away = [True]; steps = []
    def ask(role, prompt, step="", **k):
        steps.append(step)
        if away[0]: raise RuntimeError("529 overloaded")
        return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert "flow_no" not in script["painted"] and "paint_sheets" not in steps and not bought and p.get("after")
    away[0] = False; PF.prepare(p, script, v, wd); assert script["painted"]["flow"]["scenes"]


# 5 ------------------------------------------------------------------ a place that comes back
def test_a_place_that_comes_back_is_told_to_the_director_with_its_light(monkeypatch):
    monkeypatch.setattr(FP, "PART", 3); clock = clock_of(); rows = paper(); seen = []
    def ask(role, prompt, **k):
        seen.append(prompt); d = answer(prompt)
        for s in d["scenes"]: s["place"] = "the old mill yard, noon, low gold light" if len(seen) == 1 else f"field number {len(seen)}, night"
        return d
    FP.direct(rows, times_of(clock), clock, Purse(), ask)
    assert len(seen) >= 3 and "PLACES SO FAR" not in seen[0] and "the old mill yard, noon, low gold light" in seen[2].split("\nSCENES\n")[0]
    assert "its one light and colour" in FP.asked()


# 6 ------------------------------------------------------------------ two scenes that do not join
def test_the_director_is_told_to_join_each_scene_to_the_one_before():
    assert "Scenes join mid-movement, same way and speed" in FP.asked() and "breaks stays so" in FP.asked()


# 7 ------------------------------------------------------------------ the phone version
def test_the_upright_painting_is_never_ordered_from_far_away_or_side_by_side():
    people = FP.people_of([{"name": "Bo", "called": "the man with the drum", "clothes": "a long closed coat"}])
    scenes = [{"n": n, "place": "hill", "view": "very wide, from high above", "who": ["Bo"], "first": "Bo leans at the left."} for n in (1, 2, 3, 4)]
    tall = FP.order(FP.scene_sheets(scenes, people, "up_", True)[0]); wide = FP.order(FP.scene_sheets(scenes, people)[0])
    assert "very wide" not in tall and "whole bodies, filling the height" in tall and "near and far instead" in tall
    assert "very wide" in wide and "near and far instead" not in wide


# 8 ------------------------------------------------------------------ what our own films taught
def test_what_our_own_films_taught_reaches_the_director(tmp_path, monkeypatch, setting):
    seen = []
    def ask(role, prompt, step="", system="", **k):
        seen.append(system); d = answer(prompt)
        if "A viewer has seen" in prompt:
            for s in d["scenes"]: s["goes"][0]["does"] = "The tall woman leaps over the rail with a rope in her hand."
        return d
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask)
    core.store().append("Lessons", [{"ts": "2026-12-01T00:00:00", "lesson": "misfit: the wheel is tiny should be as high as a house", "applies_to": "drawer"},
                                    {"ts": "2026-12-02T00:00:00", "lesson": "faces stayed smiling while the tower fell " + "and on " * 60, "applies_to": "acting"},
                                    {"ts": "2026-12-03T00:00:00", "lesson": "lame: nobody stirs, row 4, hill", "applies_to": "drawer"},
                                    {"ts": "2026-12-04T00:00:00", "lesson": "packaging: a title with a still face lifted the pace", "applies_to": "title"}])
    script["paper"]["tell_kind"] = "MYSTERY"; PF.prepare(p, script, v, wd); told = seen[0].split("LEARNED FROM OUR OWN FILMS")
    assert len(told) == 2 and "as high as a house" in told[1] and "faces stayed smiling" in told[1] and len(told[1].split("\nSOUNDS")[0]) <= 340
    assert "nobody stirs" in told[1] and "row 4" not in told[1] and "packaging" not in told[1]      # a title's lesson is no order for a picture
    PF.replan(p, script, [script["painted"]["shots"][1]["lines"][0] - 1], ["nobody does anything"], v, wd, ask)
    assert "LEARNED FROM OUR OWN FILMS" in seen[-1] and "THIS FILM'S KIND: MYSTERY" in seen[-1]      # a scene that is told again hears it too
    assert 'PEOPLE. "people":' not in seen[-1] and len(seen[-1]) <= 1.05 * (len(seen[0]) - 400)      # the people stand: the order to tell again is not the longer for what it learned


def test_a_young_channel_is_told_no_lessons(tmp_path, monkeypatch, setting):
    seen = []
    def ask(role, prompt, step="", system="", **k): seen.append(system); return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    assert "LEARNED FROM OUR OWN FILMS" not in seen[0]
