"""K46 (3): the hidden thing is painted into the scene of its line, one look at the finished view confirms it, and only then is anybody asked to find it. See docs/CURRENT/SYSTEM.md."""
import copy

import cv2, numpy as np, pytest

from whatifs import comicfilm as CF, flowplan as FP, models as M, paintfilm as PF
from tests.test_flowplan_30dec import answer, film

THING = "a tiny red kite caught on a chimney"
FIND = {"what": THING, "where_line": 3, "first_comment": "Did you find the red kite?"}


def _painted(tmp_path, monkeypatch, setting, find=FIND):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt))
    script["paper"]["find"] = dict(find); got = PF.prepare(p, script, v, wd)
    return p, got, v, wd, bought


def test_the_painter_is_told_to_put_it_small_into_the_scene_of_its_line_and_nowhere_else(tmp_path, monkeypatch, setting):
    p, got, v, wd, bought = _painted(tmp_path, monkeypatch, setting); painted = got["painted"]
    n = painted["find_in"]; assert 4 in next(s for s in painted["flow"]["scenes"] if s["n"] == n)["lines"]      # line 3 counted from 0
    orders = [b["text"] for b in bought if THING in b["text"]]
    assert len(orders) == 1 and orders[0].count(THING) == 1 and "easy to miss" in orders[0]
    field = next(line for line in orders[0].splitlines() if THING in line); assert field.startswith("field ") and f"Scene {n}." in field


def test_a_long_order_never_cuts_it_off():
    people = FP.people_of([{"name": f"P{k}", "called": f"the figure number {k}", "look": "tall and thin " * 20, "clothes": "a long closed coat of many colours " * 8} for k in range(8)])
    scenes = [{"n": n, "lines": [n], "place": "hill", "view": "v", "who": [f"P{k}" for k in range(4 * (n % 2), 4 * (n % 2) + 4)], "first": "they lean far back with all their weight. " * 21} for n in (1, 2, 3, 4)]
    sheets = FP.scene_sheets(scenes, people); plain = FP.order(sheets[0])
    assert FP.hide({"find": {"what": THING, "where_line": 2}}, scenes, sheets) == 3
    text = FP.order(sheets[0]); assert THING in text and text.endswith(FP.NONE) and len(text) <= 1.12 * len(plain)
    for bad in ({}, {"what": THING}, {"what": "", "where_line": 2}, {"what": THING, "where_line": 40}):
        assert FP.hide({"find": bad}, scenes, FP.scene_sheets(scenes, people)) is None


def test_a_scene_that_borrows_its_painting_carries_it_there():
    people = FP.people_of([{"name": "Nora", "called": "the tall woman", "look": "tall", "clothes": "a red coat"}])
    scenes = [{"n": n, "lines": [n], "place": "hill" if n != 3 else "mill", "view": "v", "who": ["Nora"], "first": f"Picture {n}."} for n in (1, 2, 3)]
    sheets = FP.scene_sheets([scenes[0], scenes[2]], people)      # scene 2 has no painting of its own
    assert FP.hide({"find": {"what": THING, "where_line": 1}}, scenes, sheets) == 2
    assert [f["name"] for sh in sheets for f in sh["fields"] if f.get("hidden")] == [FP.field(1)]      # the one of its place, the one its view shows


def _film_file(tmp_path):
    out = str(tmp_path / "film.mp4"); v = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 180))
    for k in range(400): v.write(np.full((180, 320, 3), k % 200, np.uint8))
    v.release(); return out


@pytest.mark.parametrize("said,there", [({"there": True}, True), ({"there": False}, False), (None, False), ({"there": "maybe"}, False)])
def test_one_look_at_the_finished_view_says_whether_it_is_there(tmp_path, monkeypatch, setting, said, there):
    p, got, v, wd, _bought = _painted(tmp_path, monkeypatch, setting); asked = []
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: asked.append((prompt, len(images))) or said)
    path = _film_file(tmp_path)
    assert FP.find_seen(p, got, v, path) is there
    assert len(asked) == 1 and THING in asked[0][0] and asked[0][1] == 1
    assert FP.find_seen(p, got, v, path) is there and len(asked) == 1      # these very bytes are never looked at twice


def test_with_nothing_painted_nobody_is_asked(tmp_path, monkeypatch, setting):
    p, got, v, wd, _bought = _painted(tmp_path, monkeypatch, setting, find={})
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: 1 / 0)
    assert "find_in" not in got["painted"] and FP.find_seen(p, got, v, _film_file(tmp_path)) is False


@pytest.mark.parametrize("seen", [True, False])
def test_the_first_comment_promises_it_only_when_it_was_seen(monkeypatch, seen):
    rec = {"engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}
    script = {"paper": {"find": dict(FIND)}, "lines": [{"say": "What would you have done?"}], "plan": {}}
    got = CF.short_rec({"id": "F", "title": "The Mill", "plan": {}, **({"find_seen": True} if seen else {})}, copy.deepcopy(rec), script)
    assert got.get("hidden") == ("Did you find the red kite?" if seen else None)
