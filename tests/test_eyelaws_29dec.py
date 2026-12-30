"""JOB D2: seven laws of the eye and two left over from D1 (29 Dec 2026). Offline: made-up people and things only."""
import json

import cv2, numpy as np
import pytest

from whatifs import paintlive as PL, paintplan as PP
from tests.test_fiveweak_29dec import H, RUNS, SLIDER, W, _flat, _person, _plan, _sheet, _thing, _world

MARK = "(eye)"


@pytest.fixture(autouse=True)
def painted(setting):
    setting("PAINTED_ON", "TRUE")


def _rows(*says, who="mira", place="yard"):
    return [{"n": i + 1, "who": who, "say": s, "place": place} for i, s in enumerate(says)]


def _shot(n, layers, camera="still", secs=2.0):
    return {"n": n, "secs": secs, "camera": camera, "layers": layers, "hits": []}


def _asked(sheets, rows, shots):
    """The shots as the planner's road gives them back when the writer answers the same twice: the one mend, then code."""
    said = []

    def ask(role, prompt, **kw):
        said.append(prompt)
        return json.dumps({"shots": shots})

    return PP.shots(rows, sheets, ask=ask), said


JUMP = [{"place": "yard"}, {"poses": ["mira_stand", "mira_leap"], "when": [0, 1.0], "at": [[0.3, 0.8], [0.6, 0.8]], "size": "whole"}]


# 1 the same move twice
def test_the_same_move_is_told_to_the_planner_and_mended_by_code(tmp_path):
    files, sheets = _world(tmp_path)
    shots = [_shot(1, JUMP), _shot(2, [{"place": "sea"}, {"thing": "pole", "path": "still", "size": "small"}, dict(JUMP[1])])]      # another thing stands first
    faults = [f for f in PP.shot_faults(shots, _rows("Mira jumps.", "Mira jumps again."), sheets) if MARK in f]
    assert faults and faults[0].startswith("shot 2:") and PP.taste(faults[0])
    got, said = _asked(sheets, _rows("Mira jumps.", "Mira jumps again."), shots)
    assert any("same move" in p for p in said[1:])
    moves = [json.dumps({k: l.get(k) for k in ("poses", "at", "size")}, sort_keys=True) for s in got for l in s["layers"] if "poses" in l]
    assert len(moves) == 2 and moves[0] != moves[1] and not any(s.get("safe") for s in got)
    assert "same move" in PP.shots_system(sheets)


def test_a_law_of_the_eye_alone_buys_a_second_ask_only_from_spare_money(setting):
    from tests import test_paintplan2_28dec as T      # a clock reply whose poses come round again and again
    sheets, _ = T._sheets(setting)
    for spare, asks in ((False, 1), (True, 2)):
        fake = T.FakeAsk(shots=[T.GOOD_CLOCK_SHOTS, T.GOOD_CLOCK_SHOTS]); purse = T._purse(); purse.note_room = lambda: spare
        got = PP.shots(T.LINES, sheets, T.CLOCK, purse, fake)
        from whatifs import eyelaws as EY
        assert fake.n("paint_shots") == asks and EY._moves(T.GOOD_CLOCK_SHOTS["shots"], sheets) and not EY._moves(got, sheets) and all(PP.taste(f) for f in PP.clock_shot_faults(got, T.LINES, T.TIMES, sheets)) and not any(s.get("safe") for s in got)


# 3 who acts is too small
def test_a_doer_named_too_small_is_made_whole_unless_the_line_says_he_is_tiny(tmp_path):
    files, sheets = _world(tmp_path)
    small = [{"place": "yard"}, dict(JUMP[1], size=0.2)]
    got, _said = _asked(sheets, _rows("Mira jumps."), [_shot(1, small)])
    assert [l["size"] for l in got[0]["layers"] if "poses" in l] == ["whole"]
    got, _said = _asked(sheets, _rows("Mira jumps, a tiny speck far away."), [_shot(1, small)])
    assert [l["size"] for l in got[0]["layers"] if "poses" in l] == [0.2]


def _box_frac(files, name):
    b = files[name]["box"]
    return b[3] - b[1]


def test_a_painted_figure_that_comes_out_small_is_drawn_a_quarter_high_and_near_after_tiny(tmp_path):
    from whatifs import eyelaws as EY
    files, sheets = _world(tmp_path)
    shot = _shot(1, [{"place": "yard"}, dict(JUMP[1], size=0.2)])
    plans = [PP.plan(shot, files, sheets)]
    EY.film(plans, [shot], _rows("Mira jumps."), files, sheets)
    lay = next(l for l in plans[0]["layers"] if "poses" in l)
    assert max(q["size"] for q in lay["poses"]) * _box_frac(files, "mira_leap") >= .249
    shots = [_shot(1, [{"place": "yard"}, dict(JUMP[1], size=0.2)]), _shot(2, [{"place": "yard"}, {"alive": "mira_stand", "size": 0.3}])]
    plans = [PP.plan(s, files, sheets) for s in shots]
    EY.film(plans, shots, _rows("Mira jumps, a tiny speck far away.", "Mira waits."), files, sheets)
    assert max(q["size"] for q in plans[0]["layers"][1]["poses"]) == pytest.approx(0.2)
    assert plans[1]["layers"][1]["size"] * _box_frac(files, "mira_stand") >= .549


# 2 a bare change of place inside one deed
def test_a_bridge_covers_the_change_from_land_to_water_inside_one_deed(tmp_path):
    from whatifs import eyelaws as EY
    files, sheets = _world(tmp_path)
    shots = [_shot(1, JUMP), _shot(2, [{"place": "sea"}, {"alive": "mira_fall", "size": "whole"}, {"piece": "hit", "at": [0.5, 0.5]}])]
    plans = [PP.plan(s, files, sheets) for s in shots]
    for p in plans:
        p["w"], p["h"], p["fps"] = W, H, 30
        for l in p["layers"]:
            l.pop("green", None)
            for q in l.get("poses") or []: q.pop("green", None)
    EY.film(plans, shots, _rows("Mira jumps off the yard.", "She is under water."), files, sheets)
    assert plans[0]["bridge_out"] == {"kind": "foam", "secs": .25} and plans[1]["bridge"] == {"kind": "foam", "secs": .35}
    L = PL.stage(plans[1], "")
    first, later = PL.draw(plans[1], L, 0), PL.draw(plans[1], L, 30)
    assert (first.min(axis=2) > 215).mean() > .7 and (later.min(axis=2) > 215).mean() < .05
    assert EY.bridge_kind("the yard", "a small room") == "door" and EY.bridge_kind("the yard", "the night sky") == "light" and EY.bridge_kind("the yard", "a forest") == "dust"
    calm = [_shot(1, [{"place": "yard"}, {"alive": "mira_stand", "size": "whole"}]), _shot(2, [{"place": "sea"}, {"alive": "mira_stand", "size": 0.6}])]
    plans = [PP.plan(s, files, sheets) for s in calm]
    EY.film(plans, calm, _rows("Mira waits.", "Later she thinks of it."), files, sheets)
    assert "bridge" not in plans[1] and "bridge_out" not in plans[0]      # no deed runs over the two places


# 4 a drawn word is the word heard then
def test_only_the_word_the_voice_says_then_is_lettered():
    from whatifs import eyelaws as EY
    sheets = [{"id": "f", "kind": "force", "of": "the shout", "word": "STOP", "fields": []}]
    words = [{"w": "He", "t0": 10.0, "t1": 10.2}, {"w": "shouts", "t0": 10.2, "t1": 10.6}, {"w": "stop!", "t0": 11.0, "t1": 11.4}]
    plan = {"secs": 3.0, "layers": [{"force": "f", "say": True}], "letters": [{"text": "STOP", "t0": 0, "t1": 3, "quad": []}, {"text": "FIRE", "t0": 0, "t1": 3, "quad": []}]}
    EY.film([plan], [_shot(1, [], secs=3.0)], _rows("He shouts stop!"), {}, sheets, times=[(10.0, 13.0)], words=words)
    assert [q["text"] for q in plan["letters"]] == ["STOP"] and plan["letters"][0]["t0"] == pytest.approx(1.0) and plan["letters"][0]["t1"] == pytest.approx(1.9)
    assert plan["layers"][0]["say"] is True and plan["layers"][0]["say_t"] == [1.0, 1.9]
    other = {"secs": 3.0, "layers": [{"force": "f", "say": True}]}
    EY.film([other], [_shot(1, [], secs=3.0)], _rows("He says nothing."), {}, sheets, times=[(0.0, 3.0)], words=words)
    assert other["layers"][0]["say"] is False


# 5 something crosses a face
def test_a_jagged_bar_passes_behind_the_head_and_a_big_known_thing_stays(tmp_path):
    files, sheets = _world(tmp_path)
    files["mira_face"] = {"pic": _person(tmp_path, "mira_face"), "ground": "green"}
    sheets.append(_sheet("fc", "faces", "mira", [("mira_face", "mira's face, close")]))
    files["splinter"] = {"pic": _thing(tmp_path, "splinter", w=200, h=20), "ground": "green"}
    sheets.append(_sheet("sp", "things", "bits", [("splinter", "a long splinter")]))
    P = PP.plan(_shot(1, [{"place": "yard"}, {"face": "mira_face", "size": "face"}, {"piece": "jag", "from": [0, 0.3], "to": [1, 0.5]}, {"thing": "splinter", "path": "still", "size": 0.4},
                          {"thing": "hand", "path": "still", "size": 1.2}]), files, sheets)
    order = [l.get("piece") or l.get("pic", "").rsplit("/", 1)[-1] for l in P["layers"]]
    face = order.index("mira_face.png")
    assert order.index("jag") < face and order.index("splinter.png") < face and order.index("hand.png") > face
    assert P["sweep_under"] == face


# 6 eyes, clothes, lost things
def test_every_field_keeps_the_looks_eyes_and_clothes():
    look = "a young woman with green eyes, a red coat and black boots"
    raw = {"sheets": [{"id": "a", "kind": "figure", "of": "mira", "look": look, "fields": [{"name": "a1", "text": "she stands, her blue eyes wide, in a blue coat, seen from low down"},
                                                                                        {"name": "a2", "text": "she leaps, seen from the side, eyes glowing"}]}]}
    from whatifs import eyelaws as EY
    assert len(EY.sheet_faults(raw["sheets"])) == 1
    got = EY.hold_look(PP._norm_sheets(raw["sheets"]))
    assert got[0]["fields"][0]["text"] == "she stands, her green eyes wide, in a red coat, seen from low down" and got[0]["fields"][1]["text"].endswith("eyes glowing")
    assert "eye colour" in PP.sheets_system()


def test_what_she_lost_she_does_not_wear_again(tmp_path):
    files, sheets = _world(tmp_path)
    files["mira_crown"] = {"pic": _person(tmp_path, "mira_crown"), "ground": "green"}
    sheets[0]["fields"].append({"name": "mira_crown", "text": "mira standing with her golden crown"})
    shots = [_shot(1, [{"place": "yard"}, {"alive": "mira_crown", "size": "whole"}, {"piece": "hit", "at": [0.5, 0.5]}]), _shot(2, [{"place": "yard"}, {"alive": "mira_crown", "size": 0.8}, {"piece": "hit", "at": [0.5, 0.5]}])]
    rows = _rows("Mira loses her crown.", "Mira walks home.")
    got, said = _asked(sheets, rows, shots)
    assert got[0]["layers"][1]["alive"] == "mira_crown" and got[1]["layers"][1]["alive"] != "mira_crown"
    assert any("lost the crown" in p for p in said[1:])


# 7 a picture in a picture
def _edge(frame, colour):
    cols = np.flatnonzero((np.abs(frame.astype(int) - colour).max(axis=2) < 30).any(axis=0))
    return float(cols.mean())


def test_a_window_moves_with_its_wall(tmp_path):
    files, sheets = _world(tmp_path)
    wall = np.full((H, W, 3), (110, 130, 150), np.uint8)
    wall[:, 440:446] = (0, 0, 255)      # a mark on the wall beside the window
    cv2.imwrite(str(tmp_path / "wall.png"), wall)
    files["wall"] = {"pic": str(tmp_path / "wall.png"), "ground": "none"}
    files["window"] = {"pic": _thing(tmp_path, "window", w=60, h=80, colour=(0, 255, 255)), "ground": "green"}
    sheets += [_sheet("wl", "place", "wall", [("wall", "a wall")]), _sheet("wn", "things", "window", [("window", "a window")])]
    P = _plan(files, sheets, [{"place": "wall"}, {"thing": "window", "path": "still", "size": 0.15, "at": [0.3, 0.0]}], camera="push", secs=2.0)
    P["cam"] = {"push": [1.0, 1.25]}
    L = PL.stage(P, "")
    frames = [PL.draw(P, L, n) for n in (0, 59)]
    gaps = [_edge(f, (0, 0, 255)) - _edge(f, (0, 255, 255)) for f in frames]
    zoom = (1 + .25 * .45)      # the wall's own growth
    assert gaps[1] == pytest.approx(gaps[0] * zoom, abs=1.6), gaps


def test_a_window_stays_pinned_while_others_fly_and_is_let_go_when_it_falls(tmp_path):
    from whatifs import eyelaws as EY
    files, sheets = _world(tmp_path)
    sheets.append(_sheet("wn", "things", "window", [("window", "a window")]))
    shot = _shot(1, [{"thing": "window", "from": [0.7, 0.4], "to": [0.7, 0.4]}])
    assert EY.pin(dict(shot, say="Mira flies past the window."), sheets)["layers"][0].get("pinned")
    for say in ("The window falls out of the wall.", "Mira tears the window out."):
        assert not EY.pin(dict(shot, say=say), sheets)["layers"][0].get("pinned"), say


# 8 walking, 9 the upright runner
def test_a_walker_goes_on_only_when_the_picture_changes(tmp_path):
    files, sheets = _world(tmp_path)
    sheets.append(_sheet("mv", "move", "mira", [(n, "mira walking, seen from the side") for n in ("mira_run_a", "mira_run_b", "mira_stand", "mira_sit")]))
    P = _plan(files, sheets, [{"place": "yard"}, {"stride": "mv", "from": [0.2, 0.8], "to": [0.8, 0.8], "size": "whole", "pace": "walk"}], say="Mira walks home.")
    walker = next(x for x in PL.stage(P, "") if getattr(x, "planted", None))
    spots = [float(walker.where(n / 30).pos[0]) for n in range(31)]
    poses = [walker.where(n / 30).pose for n in range(31)]
    assert all(a == b or p != q for a, b, p, q in zip(spots, spots[1:], poses, poses[1:])) and spots[-1] > spots[0]
    files, sheets = _world(tmp_path, run=False)
    P = _plan(files, sheets, [dict(x) for x in SLIDER], say="Mira walks across the yard.")
    lay = next(l for l in P["layers"] if "poses" in l)
    assert {q["pic"] for q in lay["poses"]} == {files["mira_stand"]["pic"]} and len({tuple(q["to"]) for q in lay["poses"]}) == 1 and lay["poses"][0]["size"] == pytest.approx(0.6)      # he stands, as large as asked, and is not slid


def test_upright_the_runner_runs_to_the_end_of_the_shot_over_a_moving_ground(tmp_path):
    from whatifs import paintcut as PC
    files, sheets = _world(tmp_path)
    im = cv2.imread(files["yard"]["pic"])
    for x in range(0, W, 90): im[:, x:x + 12] = (20, 200, 220)      # posts, so that a moving ground shows
    cv2.imwrite(files["yard"]["pic"], im)
    fields = {n: {"pic": f["pic"], "ground": f["ground"], "points": {}} for n, f in files.items()}
    shot = {"n": 1, "secs": 4.0, "camera": "still", "words": "mira", "say": RUNS, "hits": [], "layers": [dict(x) for x in SLIDER]}
    P = PC.upright([PP.plan(dict(shot, layers=[dict(x) for x in SLIDER]), files, sheets)], [shot], fields, 0, 1, str(tmp_path))[0]
    P["w"], P["h"], P["fps"] = 270, 480, 30
    for l in P["layers"]:
        l.pop("green", None)
        for q in l.get("poses") or []: q.pop("green", None)
    L = PL.stage(P, str(tmp_path))
    runner = next(x for x in L if getattr(x, "planted", None))
    late = [runner.where(3.0 + n / 30) for n in range(20)]
    assert {s.pose for s in late} == {0, 1} and len({round(float(s.pos[0]), 3) for s in late}) == 1      # still running, on the spot
    top = [PL.draw(P, L, n)[:40].astype(int) for n in (90, 96, 102, 108)]      # the ground above him goes by
    assert max(np.abs(a - b).max() for a, b in zip(top, top[1:])) > 40
