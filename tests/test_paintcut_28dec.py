"""Upright Shorts cut from a painted film (whatifs/paintcut.py): the wide painted shots recomposed at
1080 x 1920 by code, never cropped. Offline, WI_FAKE=1: every picture painted by PIL here, no net, no key."""
import tempfile
import copy, datetime as dt, json, os, subprocess

import pytest
from PIL import Image, ImageDraw
from whatifs import core, paintcut as PC, paintlive as PL, paintplan as PP, paintshot as PS

NOW = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone.utc)
LID = "PC20261227090000"
SKIN = (255, 214, 170)        # keeper's head, RGB as painted (cv2 reads it back BGR)
LANTERN = (255, 150, 40)


# ------------------------------------------------------------------ the PIL set
def _place(path, w, h, sun):
    im = Image.new("RGB", (w, h), (70, 110, 190)); d = ImageDraw.Draw(im)
    for y in range(h):                                   # a sky shading down to the ground
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(70 + 90 * t), int(110 + 55 * t), int(190 - 90 * t)))
    d.polygon([(0, int(h * .72)), (int(w * .3), int(h * .48)), (int(w * .55), int(h * .72))], fill=(52, 66, 92))
    d.polygon([(int(w * .45), int(h * .72)), (int(w * .78), int(h * .52)), (w, int(h * .72))], fill=(66, 80, 108))
    d.rectangle([0, int(h * .72), w, h], fill=(92, 128, 84))
    d.rectangle([0, int(h * .72), w, int(h * .76)], fill=(120, 160, 104))
    r = int(w * .085)
    d.ellipse([sun[0] - r, sun[1] - r, sun[0] + r, sun[1] + r], fill=(255, 196, 64), outline=(255, 240, 180), width=6)
    d.polygon([(int(w * .08), int(h * .72)), (int(w * .2), int(h * .72)), (int(w * .14), int(h * .58))], fill=(240, 120, 60))
    im.save(path); return path


def _being(path, coat, skin, head=125, arms_up=False):
    # a sheet field's shape: a wide picture with the whole figure standing in its middle
    im = Image.new("RGBA", (1000, 620), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if arms_up:
        d.polygon([(420, 330), (330, 90), (390, 65), (480, 260)], fill=coat + (255,))
        d.polygon([(580, 330), (670, 90), (610, 65), (520, 260)], fill=coat + (255,))
    d.polygon([(380, 590), (415, 300), (585, 300), (620, 590)], fill=coat + (255,), outline=(20, 16, 24, 255), width=5)
    d.rectangle([485, 300, 515, 590], fill=(245, 222, 120, 255))
    d.ellipse([500 - head, 175 - head, 500 + head, 175 + head], fill=skin + (255,), outline=(20, 16, 24, 255), width=5)
    d.pieslice([500 - head, 175 - head, 500 + head, 175 + head], start=180, end=360, fill=(74, 48, 30, 255))
    for ex in (455, 545):
        d.ellipse([ex - 13, 152, ex + 13, 178], fill=(18, 14, 20, 255))
    d.ellipse([490, 190, 510, 212], fill=(190, 110, 80, 255))
    d.arc([465, 212, 535, 262], start=15, end=165, fill=(120, 40, 30, 255), width=7)
    im.save(path); return path


def _face(path, skin, coat):
    im = Image.new("RGBA", (1000, 1100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(310, 1100), (360, 430), (640, 430), (690, 1100)], fill=coat + (255,), outline=(20, 16, 24, 255), width=5)
    d.rectangle([490, 430, 510, 1100], fill=(245, 222, 120, 255))
    d.ellipse([290, 120, 710, 540], fill=skin + (255,), outline=(20, 16, 24, 255), width=5)
    d.pieslice([290, 120, 710, 540], start=180, end=360, fill=(74, 48, 30, 255))
    for ex in (425, 575):
        d.ellipse([ex - 19, 261, ex + 19, 299], fill=(18, 14, 20, 255))
    d.ellipse([465, 400, 535, 460], fill=(90, 26, 22, 255))
    im.save(path); return path


def _lantern(path):
    im = Image.new("RGBA", (640, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([270, 92, 370, 122], fill=(42, 34, 30, 255))
    d.rounded_rectangle([258, 122, 382, 302], radius=26, fill=LANTERN + (255,), outline=(42, 34, 30, 255), width=6)
    d.ellipse([298, 182, 342, 226], fill=(255, 236, 150, 255))
    d.rectangle([270, 302, 370, 332], fill=(42, 34, 30, 255))
    d.line([(320, 92), (320, 58)], fill=(42, 34, 30, 255), width=6)
    im.save(path); return path


def _lids(ex, ey):
    return {"up": [[ex - .045, ey - .018], [ex, ey - .022], [ex + .045, ey - .018]],
            "low": [[ex - .045, ey + .018], [ex, ey + .022], [ex + .045, ey + .018]], "skin": [ex, ey]}


def paint_set(folder):
    """One place in two sizes (wide, close, small), two beings each with a figure and a face, one lantern:
    returns (fields, pp_files) in the two point shapes the pipeline writes."""
    os.makedirs(folder, exist_ok=True)
    _place(os.path.join(folder, "place_wide.png"), 1920, 1080, (1500, 330))
    _place(os.path.join(folder, "place_close.png"), 1600, 1200, (1040, 420))
    _place(os.path.join(folder, "place_small.png"), 1080, 1200, (760, 380))
    _being(os.path.join(folder, "keeper.png"), (22, 110, 128), SKIN)
    _being(os.path.join(folder, "keeper_move.png"), (22, 110, 128), SKIN, arms_up=True)
    _being(os.path.join(folder, "storm.png"), (112, 78, 168), (196, 196, 220), head=118)
    _being(os.path.join(folder, "storm_move.png"), (112, 78, 168), (196, 196, 220), head=118, arms_up=True)
    _face(os.path.join(folder, "keeper_face.png"), SKIN, (22, 110, 128))
    _face(os.path.join(folder, "storm_face.png"), (196, 196, 220), (112, 78, 168))
    _lantern(os.path.join(folder, "lantern.png"))
    eye_keeper = {"left": {"upper": [.455, .254], "lower": [.455, .276]}, "right": {"upper": [.545, .254], "lower": [.545, .276]}}
    eye_storm = {"left": {"upper": [.458, .258], "lower": [.458, .279]}, "right": {"upper": [.542, .258], "lower": [.542, .279]}}
    eye_kface = {"left": {"upper": [.425, .246], "lower": [.425, .264]}, "right": {"upper": [.575, .246], "lower": [.575, .264]}}
    eye_sface = dict(eye_kface)
    fields = {
        "place_wide": {"pic": "place_wide.png"}, "place_close": {"pic": "place_close.png"}, "place_small": {"pic": "place_small.png"},
        "keeper_stand": {"pic": "keeper.png", "points": {"eyes": eye_keeper, "mouth": {"x0": .465, "y0": .36, "x1": .535, "y1": .41}, "chest": [.5, .62]}},
        "keeper_move": {"pic": "keeper_move.png", "points": {"eyes": eye_keeper, "mouth": {"x0": .465, "y0": .36, "x1": .535, "y1": .41}, "chest": [.5, .62]}},
        "storm_stand": {"pic": "storm.png", "points": {"eyes": eye_storm, "mouth": {"x0": .47, "y0": .36, "x1": .53, "y1": .41}, "chest": [.5, .62]}},
        "storm_move": {"pic": "storm_move.png", "points": {"eyes": eye_storm, "mouth": {"x0": .47, "y0": .36, "x1": .53, "y1": .41}, "chest": [.5, .62]}},
        "keeper_speaking": {"pic": "keeper_face.png", "points": {"eyes": eye_kface, "mouth": {"x0": .465, "y0": .372, "x1": .535, "y1": .41}, "chest": [.5, .68]}},
        "storm_speaking": {"pic": "storm_face.png", "points": {"eyes": eye_sface, "mouth": {"x0": .465, "y0": .372, "x1": .535, "y1": .41}, "chest": [.5, .68]}},
        "lantern": {"pic": "lantern.png", "points": {"chest": [.5, .53]}},
    }
    def pp(pic, eyes=None, mouth=None, chest=None):
        out = {"pic": pic, "ground": "none"}
        if eyes: out["eyes"] = eyes
        if mouth: out["mouth"] = mouth
        if chest: out["chest"] = chest
        return out
    ppfiles = {
        "place_wide": pp("place_wide.png"), "place_close": pp("place_close.png"), "place_small": pp("place_small.png"),
        "keeper_stand": pp("keeper.png", [_lids(.455, .265), _lids(.545, .265)], [.5, .385], [.5, .62]),
        "keeper_move": pp("keeper_move.png", [_lids(.455, .265), _lids(.545, .265)], [.5, .385], [.5, .62]),
        "storm_stand": pp("storm.png", [_lids(.458, .268), _lids(.542, .268)], [.5, .385], [.5, .62]),
        "storm_move": pp("storm_move.png", [_lids(.458, .268), _lids(.542, .268)], [.5, .385], [.5, .62]),
        "keeper_speaking": pp("keeper_face.png", [_lids(.425, .255), _lids(.575, .255)], [.5, .391], [.5, .68]),
        "storm_speaking": pp("storm_face.png", [_lids(.425, .255), _lids(.575, .255)], [.5, .391], [.5, .68]),
        "lantern": pp("lantern.png"),
    }
    return fields, ppfiles


def six_shots(ppfiles):
    """Six wide painted shots, 20 s in all, as paintfilm keeps them: each with its lines, start, seconds, layers, size, camera."""
    raw = [
        (3.5, "keeper", [{"place": "place_wide"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}], "push"),
        (3.5, "storm", [{"place": "place_wide"}, {"poses": ["storm_stand", "storm_move"], "when": [0, 1.8], "at": "left"}], "still"),
        (3.0, "keeper", [{"place": "place_wide"}, {"face": "keeper_speaking", "speaks": True}], "still"),
        (3.5, "keeper", [{"place": "place_wide"}, {"alive": "keeper_stand", "size": "whole", "at": "left"},
                         {"alive": "storm_stand", "size": "whole", "at": "right"}], "push"),
        (3.5, "keeper", [{"place": "place_wide"}, {"poses": ["keeper_stand", "keeper_move"], "when": [0, 1.8], "at": "centre"},
                         {"thing": "lantern", "path": "across"},
                         {"piece": "hit", "t0": 2.0, "at": [.78, .3]}], "slide"),
        (3.0, "storm", [{"place": "place_wide"}, {"face": "storm_speaking", "speaks": True}], "still"),
    ]
    shots, plans, start = [], [], 0.0
    for i, (secs, who, layers, camera) in enumerate(raw):
        shot = {"n": i + 1, "lines": [i], "start": round(start, 3), "seconds": secs, "secs": secs,
                "layers": copy.deepcopy(layers), "camera": camera, "words": who, "size": "whole"}
        start += secs
        plan = PP.plan(shot, ppfiles)
        if i == 1:      # the storm crosses the wide picture in its poses
            plan = copy.deepcopy(plan); plan["layers"][1]["poses"][1]["to"] = [.68, .92]
        shots.append(shot); plans.append(plan)
    return shots, plans


@pytest.fixture(scope="module")
def painted():
    folder = tempfile.mkdtemp(prefix="paintset")
    fields, ppfiles = paint_set(folder)
    shots, plans = six_shots(ppfiles)
    return folder, fields, shots, plans


# ------------------------------------------------------------------ the slice, times kept
def test_painted_cell_default_off_and_no_road_while_off(painted, setting):
    assert core.DEFAULTS["PAINTED_ON"][0] == "TRUE"      # the painted cells ship TRUE (K50)
    setting("PAINTED_ON", "FALSE"); assert PC.on() is False
    folder, fields, shots, plans = painted
    assert PC.slice_for_window(shots, 0, 20) == (0, 6) and PC.slice_for_window(shots, 3.4, 7.1) == (0, 3)
    assert PC.slice_for_window(shots, 100, 120) == (5, 6) and PC.slice_for_window([], 0, 9) == (0, 0)
    setting("PAINTED_ON", "TRUE"); assert PC.on() is True


def test_slice_times_and_originals(painted):
    folder, fields, shots, plans = painted
    before = copy.deepcopy(plans)
    got = PC.upright(plans, shots, fields, 1, 4, folder=folder)
    assert len(got) == 3 and [p["secs"] for p in got] == [3.5, 3.0, 3.5]
    assert all((p["w"], p["h"], p["fps"]) == (1080, 1920, 30) for p in got)
    assert all(PS.check(p) is True for p in got)
    assert plans == before                       # the wide plans are never written over
    assert [p["layers"][1]["poses"][1]["t"] for p in got[:1] if "poses" in p["layers"][1]] == [1.8]
    assert got[0]["shut"] == before[1]["shut"]   # blinks keep their times


def test_plan_may_be_a_list_of_cuts_and_missing_plans_are_built(painted):
    folder, fields, shots, plans = painted
    plans2 = copy.deepcopy(plans)
    plans2[0] = [plans[0], plans[0]]             # cuts inside shot 0
    got = PC.upright(plans2, shots, fields, 0, 1, folder=folder)
    assert len(got) == 2 and all(PS.check(p) is True for p in got)
    built = PC.upright(None, shots[:1], fields, 0, 1, folder=folder)
    assert len(built) == 1 and PS.check(built[0]) is True and (built[0]["w"], built[0]["h"]) == (1080, 1920)


# ------------------------------------------------------------------ law 1
def test_law1_a_whole_speaking_being(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 0, 1, folder=folder)
    box = PC.boxes(got[0], shots[0], fields, folder)
    assert len(box) == 1
    b = box[0]
    assert 360 <= b["eyes"][0] <= 720                                     # the middle third
    assert 0.22 * 1920 <= b["eyes"][1] <= 0.45 * 1920                     # its face, 22 to 45 of 100
    assert b["head_w"] >= 0.40 * 1080                                     # at least 40 of 100 of the width, speaking
    assert 0.60 * 1920 <= b["bbox"][3] - b["bbox"][1] <= 0.80 * 1920       # a whole figure, 60 to 80 of 100
    assert PC.report(got, shots[:1], fields, folder) == []


def test_law1_a_speaking_face_and_a_poses_actor(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 1, 3, folder=folder)
    assert PC.report(got, shots[1:3], fields, folder) == []
    face = PC.boxes(got[1], shots[2], fields, folder)[0]
    assert face["kind"] == "face" and face["head_w"] >= 0.40 * 1080
    assert 0.22 * 1920 <= face["eyes"][1] <= 0.45 * 1920 and 360 <= face["eyes"][0] <= 720


def test_law1_two_beings_near_and_far_never_cut_in_half(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 3, 4, folder=folder)
    bs = PC.boxes(got[0], shots[3], fields, folder)
    assert len(bs) == 2
    for b in bs:      # nobody is cut in half by the frame edge
        assert b["bbox"][0] >= 0 and b["bbox"][2] <= 1080, b
    big, small = sorted(bs, key=lambda b: -(b["bbox"][3] - b["bbox"][1]))
    assert small["bbox"][3] - small["bbox"][1] < 0.75 * (big["bbox"][3] - big["bbox"][1])     # near and far, not two equals side by side
    assert abs(big["eyes"][0] - small["eyes"][0]) < 0.30 * 1080
    assert 360 <= big["eyes"][0] <= 720 and 0.22 * 1920 <= big["eyes"][1] <= 0.45 * 1920
    assert PC.report(got, shots[3:4], fields, folder) == []


# ------------------------------------------------------------------ law 2
def _pic_size(path):
    with Image.open(path) as im: return im.size


def test_law2_the_closer_place_and_no_stretch(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 0, 1, folder=folder)
    place = next(L for L in got[0]["layers"] if "pic" in L and L.get("near", 1) == 0)
    used = place["pic"] if os.path.isabs(place["pic"]) else os.path.join(folder, place["pic"])
    assert os.path.exists(used)
    w, h = _pic_size(used)
    assert h >= 1920 or max(1080 / w, 1920 / h) <= 1.6 + 1e-6        # never enlarged past 1.6 to reach the height
    assert abs(w / h - 1600 / 1200) < 0.02 or abs(w / h - 1920 / 1080) < 0.02   # its own shape, never stretched
    assert "place_close" in os.path.basename(used)                    # the wide place needed 1.78x: its closer field is taken
    # its strongest part (the painted sun) stands behind the being, and the place still covers the frame
    peak = PC.strongest(used)
    f = max(1080 / w, 1920 / h); ax, ay = .5, .5
    sh = place.get("shift", [0, 0])
    px = ax * 1080 + sh[0] * 1080 + (peak[0] * w - ax * w) * f
    py = ay * 1920 + sh[1] * 1080 + (peak[1] * h - ay * h) * f
    eyes = PC.boxes(got[0], shots[0], fields, folder)[0]["eyes"]
    assert abs(px - eyes[0]) < 340 and py < eyes[1] + 200, (peak, px, py, eyes)
    left = ax * 1080 + sh[0] * 1080 - ax * w * f
    assert left <= 1 and left + w * f >= 1079                          # no black bar at either side


def test_law2_a_small_place_is_enlarged_at_most_1p6_never_stretched(painted, tmp_path):
    folder, fields, shots, plans = painted
    tiny = os.path.join(folder, "place_tiny.png"); _place(tiny, 800, 600, (560, 200))
    fields2 = {"place_tiny": {"pic": "place_tiny.png"},
               "keeper_stand": fields["keeper_stand"]}
    shot = {"n": 1, "seconds": 3, "secs": 3, "layers": [{"place": "place_tiny"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}],
            "camera": "push", "words": "keeper"}
    plan = PP.plan(shot, {"place_tiny": {"pic": "place_tiny.png", "ground": "none"},
                          "keeper_stand": {"pic": "keeper.png", "ground": "none", "eyes": [_lids(.455, .265), _lids(.545, .265)]}})
    got = PC.upright([plan], [shot], fields2, 0, 1, folder=folder)
    place = next(L for L in got[0]["layers"] if "pic" in L and L.get("near", 1) == 0)
    used = place["pic"] if os.path.isabs(place["pic"]) else os.path.join(folder, place["pic"])
    w, h = _pic_size(used)
    assert max(1080 / w, 1920 / h) <= 1.6 + 0.01 or h <= 960 + 2      # enlarged at most 1.6 times from the 600-high place
    assert abs(w / h - 800 / 600) < 0.02                              # never stretched
    assert PS.check(got[0]) is True


# ------------------------------------------------------------------ laws 3 and 4
def test_law3_and_law4_things_hits_and_sideways_moves(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 1, 2, folder=folder) + PC.upright(plans, shots, fields, 4, 5, folder=folder)
    assert PC.report(got, shots[1:2] + shots[4:5], fields, folder) == []
    # sideways camera slide becomes a vertical slide of the same share
    assert got[1]["cam"].get("slide", [0, 0])[0] == 0 and abs(got[1]["cam"]["slide"][1] - plans[4]["cam"]["slide"][0]) < 1e-9
    # the lantern really flies through the tall picture, from one side out of the other (28 Dec: it moved by a tenth before)
    thing = next(L for L in got[1]["layers"] if "pic" in L and L.get("near") == .65)
    assert thing["path"][0][1] < 0 and thing["path"][-1][1] > 1 and .1 < thing["path"][0][3] < .5
    box = PC.boxes(got[1], shots[4], fields, folder)
    fly = next(b for b in box if b["kind"] == "thing")
    assert fly["path"] == [] and fly["bbox"][2] > fly["bbox"][0]
    hit = next(L for L in got[1]["layers"] if L.get("piece") == "hit")
    assert hit["t0"] == 2.0 and 220 <= hit["at"][1] * 1080 <= 1540                  # hits keep their time, in the middle
    # the storm's sideways pose travel becomes a move down by the same share; pose times are kept
    poses = next(L for L in got[0]["layers"] if "poses" in L)["poses"]
    assert [p["t"] for p in poses] == [0, 1.8]
    assert poses[1]["to"][1] > poses[0]["to"][1] and abs(poses[1]["to"][0] - poses[0]["to"][0]) < 1e-9


def test_a_shot_that_cannot_be_composed_falls_back_alone_on_its_place(painted):
    folder, fields, shots, plans = painted
    shot = {"n": 9, "seconds": 3, "secs": 3, "layers": [{"place": "place_wide"}, {"alive": "ghost_missing", "size": "whole", "at": "centre"}],
            "camera": "spin", "words": "keeper"}
    bad = {"w": 1920, "h": 1080, "fps": 60, "secs": 3, "cam": {"push": [1, 1]}, "shut": [[0, 0]],
           "layers": [{"pic": "place_wide.png", "near": 0, "fields": []}, {"pic": "no_such_figure.png", "near": .6, "size": 1, "shift": [0, 0], "fields": [], "lids": []}]}
    got = PC.upright([bad], [shot], fields, 0, 1, folder=folder)
    assert len(got) == 1 and PS.check(got[0]) is True
    assert any("pic" in L for L in got[0]["layers"])                       # its place (or being) stands, never a black bar
    assert got[0]["cam"]["push"] == [1.02, 1.08]                          # the being alone, slow push
    junk = PC.upright([{"nope": 1}], [{}], {}, 0, 1, folder=folder)
    assert PS.check(junk[0]) is True and junk[0]["layers"]                 # even nothing at all draws something


# ------------------------------------------------------------------ drawn frames, measured by pixels
def _frame(plan, folder, at=0.5):
    layers = [PL.layer(x, folder, plan["w"], plan["h"]) for x in plan["layers"]]
    return PL.draw(plan, layers, int(plan["secs"] * plan["fps"] * at))


def _blob(frame, rgb, tol=70):
    import numpy as np
    want = np.array(rgb[::-1], float)                                   # cv2 keeps the painted RGB as BGR
    d = np.sqrt(((frame.astype(float) - want) ** 2).sum(axis=2))
    ys, xs = np.where(d < tol)
    assert len(xs) > 200, f"the painted colour is not in the frame ({len(xs)} dots)"
    return xs, ys


def test_drawn_frames_hold_the_laws_by_pixels(painted):
    folder, fields, shots, plans = painted
    got = PC.upright(plans, shots, fields, 0, 6, folder=folder)
    for idx, rgb in ((0, SKIN), (2, SKIN)):
        xs, ys = _blob(_frame(got[idx], folder), rgb, tol=45)
        assert 360 <= xs.mean() <= 720 and 0.22 * 1920 <= ys.mean() <= 0.45 * 1920, (idx, xs.mean(), ys.mean())
        per_row = {}
        for x, y in zip(xs, ys): per_row[y] = max(per_row.get(y, 0), x) - min(per_row.get(y, 1 << 30), x)
    assert max(per_row.values()) >= 0.40 * 1080                          # the head itself is wide when it speaks
    xs, ys = _blob(_frame(got[4], folder, at=0.85), LANTERN)
    assert 90 <= xs.mean() <= 990 and 220 <= ys.mean() <= 1540           # what flies stays in the middle


# ------------------------------------------------------------------ scenecut chooses who draws
def _row_film(n=24):
    say = [f"Then the kettle moves a little on the table {i}." for i in range(n)]
    say[0] = "What if your kettle could fly?"
    say[14], say[15] = "So who will pour the tea now?", "The cat will, and it does it well."
    lines = [{"say": s, "who": "", "place": "kitchen" if i < 8 else "garden" if i < 20 else "roof", "answer": i == 22} for i, s in enumerate(say)]
    words, ls, us = [], [], []
    for i, s in enumerate(say):
        a = i * 4.0; w = s.split(); d = 3.6 / len(w); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(w)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        ls.append({"first": first, "last": len(words) - 1, "who": "NAR"}); us.append({"line": i, "who": "NAR", "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "scene", "place": lines[i]["place"], "set": lines[i]["place"],
             "camera": {"size": "waist", "on": "all", "move": "still"},
             "who": [{"person": "TOM", "action": "jump" if i >= 11 else "talk", "face": "calm"}, {"person": "ANN", "action": "listen", "face": "surprised"}]} for i in range(n)]
    return {"lines": lines, "rows": rows, "paper": {}, "plan": {}, "drawer": "painted"}, {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}


def _scene_road(tmp_path, painted, setting, monkeypatch):
    from whatifs import publicdoor as DOOR, publish as PUB, scenecut as SC, setfilm as SF, shorts2 as SH
    folder, fields, shots, plans = painted
    script, voice = _row_film()
    painted_shots = []
    for i, s in enumerate(shots):
        painted_shots.append(dict(s, start=i * 16.0, seconds=16.0, secs=16.0))
    plans16 = []
    for p in plans:
        q = copy.deepcopy(p); q["secs"] = 16.0; plans16.append(q)
    script["painted"] = {"sheets": [], "fields": fields, "shots": painted_shots, "plans": plans16}
    wd = str(tmp_path / "long"); os.makedirs(wd); rate = 16000; n = int(voice["seconds"] * rate) + rate
    import numpy as np, soundfile as sf
    a = np.zeros(n)
    for u in voice["units"]:
        x, y = int(u["start"] * rate), int(u["end"] * rate); a[x:y] = 0.2 * np.sin(2 * np.pi * 220 * np.arange(y - x) / rate)
    sf.write(os.path.join(wd, "voice.wav"), a, rate)
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(wd, name), "w", encoding="utf-8", newline="\n") as f: json.dump(val, f)
    pics = sorted(n for n in os.listdir(folder) if n.endswith(".png") and ".up" not in n)      # every painting the shots name: a missing one is no longer drawn over in silence (job U1)
    for pic in pics:
        import shutil as _sh; _sh.copy(os.path.join(folder, pic), os.path.join(wd, pic))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=5:d=4",
                    "-i", os.path.join(wd, "voice.wav"), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", os.path.join(wd, "film.mp4")],
                   check=True, timeout=300)
    p = {"id": LID}
    SF._store(p, "script", wd, ["script.json"]); SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    SF._store(p, "film", wd, ["film.mp4", *pics])
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "id": LID, "kind": "setfilm", "format": "comic",
                                     "title": "What if your kettle could fly?", "yt_id": "vidPC12345678", "status": "POSTED"}])
    setting("SCENE_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE")
    monkeypatch.setattr(SC, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    return SC, DOOR, SH


def _testsrc(sheet_frames, fps, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size=1080x1920:rate={fps}",
                    "-frames:v", str(sheet_frames), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", out], check=True, timeout=300)
    return out


def test_scenecut_takes_the_painted_road_only_while_the_cell_stands(painted, setting, monkeypatch, tmp_path):
    from whatifs import scenecut as SC
    folder, fields, shots, plans = painted
    assert SC._painted({"painted": {"plans": []}}) is False                      # PAINTED_ON FALSE: nothing changes
    setting("PAINTED_ON", "TRUE")
    assert SC._painted({"painted": {"plans": []}}) is True and SC._painted({}) is False and SC._painted({"painted": None}) is False

    SC, DOOR, SH = _scene_road(tmp_path / "on", painted, setting, monkeypatch)
    stage_calls, paint_calls = [], []
    monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: stage_calls.append(sheet) or _testsrc(sheet["frames"], sheet["fps"], out))
    def fake_paint(plans_up, folder_, wd, out):
        paint_calls.append((plans_up, folder_, wd, os.path.exists(os.path.join(folder_, "keeper.png"))))
        secs = sum(p["secs"] for p in plans_up)
        _testsrc(int(secs * 30), 30, out); return out
    monkeypatch.setattr(PC, "draw", fake_paint)
    got = SC.run(LID, NOW)
    assert got["ok"], got
    assert stage_calls == [] and len(paint_calls) == 1
    ups, folder_, _wd, had_keeper = paint_calls[0]
    assert ups and all((p["w"], p["h"], p["fps"]) == (1080, 1920, 30) for p in ups)
    assert had_keeper                                                              # the painted pictures were fetched with the film
    row = next(r for r in core.store().rows("Specials") if r.get("id") == got["id"])
    assert row["hook"] == "story" and row["title"] and len(row["title"]) <= 60   # its words and hook stay scenecut's own


def test_scenecut_with_the_cell_off_draws_the_stage_way(painted, setting, monkeypatch, tmp_path):
    from whatifs import scenecut as SC
    setting("PAINTED_ON", "FALSE")
    script, _voice = _row_film(); script["drawer"] = "stage"
    SC, DOOR, SH = _scene_road(tmp_path / "off", painted, setting, monkeypatch)
    # _scene_road stored a painted script; store the stage one again over it
    import json as _json
    from whatifs import setfilm as SF
    kept = str(tmp_path / "off" / "long")
    with open(os.path.join(kept, "script.json"), "w", encoding="utf-8") as f: _json.dump(script, f)
    SF._store({"id": LID}, "script", kept, ["script.json"])
    stage_calls = []
    monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: stage_calls.append(sheet) or _testsrc(sheet["frames"], sheet["fps"], out))
    monkeypatch.setattr(PC, "draw", lambda *a, **k: pytest.fail("the painted road was taken while PAINTED_ON is FALSE"))
    got = SC.run(LID, NOW)
    assert got["ok"] and len(stage_calls) == 1


def test_a_falling_thing_lands_in_the_middle_and_off_the_face():
    from whatifs import paintplan as PP
    L = {"path": PP.flight({"thing": "x", "path": "fall", "at": "centre", "size": .5}, 2.0)}
    PC._flight_set(L, 1080, actor_x=540)
    end = L["path"][-1]; assert abs(end[1] * PC.W - 540) >= 260 and PC.SAFE_Y[0] <= end[2] * PC.H <= PC.SAFE_Y[1] and L["path"][0][2] < 0
    ys = [k[2] for k in L["path"]]; assert ys == sorted(ys)
