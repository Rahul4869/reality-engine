"""Who runs in a painted film must move the legs (28 Dec): a stride sheet of four moments played in a circle, the frozen-legs law, the paper's one line, and the safe shot that never slides a whole figure."""
import hashlib, json

import cv2
import numpy as np
import pytest

from whatifs import paintplan as PP, paintshot as PS
from whatifs import paintlive as PL

MOTHER_LOOK = "A mother in a red coat, tall and plain"
YARD_LOOK = "A yard of planks with a gate"
STRIDE_NAMES = ["mother_stride_land", "mother_stride_low", "mother_stride_push", "mother_stride_air"]


def _sheet(sid, kind, of, look, pairs, layout, **kw):
    d = {"id": sid, "kind": kind, "of": of, "look": look, "layout": layout,
         "fields": [{"name": n, "text": t + (", seen from the side" if kind == "figure" and "behind" not in t else "")} for n, t in pairs]}
    d.update(kw)
    return d


FIG = _sheet("fig_mother", "figure", "mother", MOTHER_LOOK, [
    ("mother_stand", "mother standing tall in three-quarter front view"),
    ("mother_laugh", "mother laughing with mouth wide"),
    ("mother_resist", "mother resisting with both arms raised"),
    ("mother_down", "mother forced down on one knee")], "row", ground="green")
PLACE = _sheet("place_yard", "place", "yard", YARD_LOOK, [
    ("yard_as", "the yard of planks as it is"), ("yard_changed", "the yard shaken"),
    ("yard_below", "the yard seen from below"), ("yard_far", "the yard seen from far")], "grid", ground="none")
STRIDE = _sheet("stride_mother", "move", "mother", MOTHER_LOOK, [
    (STRIDE_NAMES[0], "mother front heel touching the ground, facing right"),
    (STRIDE_NAMES[1], "mother low over the bent front leg, facing right"),
    (STRIDE_NAMES[2], "mother pushing off, other knee high, facing right"),
    (STRIDE_NAMES[3], "mother both feet in the air, facing right")], "grid",
    ground="green", stride=True, facing="right")
SHEETS = [FIG, PLACE, STRIDE]
PAPER = [
    {"n": 1, "who": "mother", "place": "yard", "say": "I run across the planks.", "seen": "mother runs across the yard planks"},
    {"n": 2, "who": "mother", "place": "yard", "say": "I stand here.", "seen": "mother stands by the gate"},
]


def _maps(sheets=SHEETS):
    _by, kind, sheet_of = PP._field_maps(sheets)
    sheet_by, index_of = PP._pose_maps(sheets)
    return kind, sheet_of, sheet_by, index_of


def _frozen(F):
    return [f for f in F if "frozen legs" in f]


# ------------------------------------------------------------------ the sheet and the paper

def test_stride_sheet_four_grid_fields_no_faults_and_order(setting):
    setting("PAINTED_ON", "TRUE")
    assert PP.sheet_faults(SHEETS, PAPER) == []
    norm = PP._norm_sheets([STRIDE])
    assert norm[0]["stride"] is True and norm[0]["layout"] == "grid" and norm[0]["facing"] == "right"
    assert len(norm[0]["fields"]) == 4
    text = PP.order(norm[0])
    assert "four equal fields, two above, two below" in text
    assert "front heel touching the ground" in text and "both feet in the air" in text
    assert "six equal fields" not in text


def test_paper_line_once_and_shots_example_once():
    line = PP.STRIDE_ORDER_LINE
    assert "runs or walks across a view for more than half a second" in line
    assert "at most three such sheets" in line and "most seen beings first" in line
    assert "smaller than a fifth of the height" in line
    assert PP.sheets_system().count(line) == 1
    shots_text = PP.shots_system(SHEETS)
    assert shots_text.count('"stride":') == 1
    assert '"from": [0.1, 0.92]' in shots_text and '"pace": "run"' in shots_text
    assert PP.menu().count('"stride":') == 1


# ------------------------------------------------------------------ the law

def test_law_red_on_frozen_mother_alive_and_poses_same_field():
    kind, sheet_of, sheet_by, index_of = _maps()
    v = {"secs": 1.2, "camera": "still", "words": "mother",
         "layers": [{"place": "yard_as"}, {"alive": "mother_stand", "size": "whole", "from": [0.8, 0.92], "to": [0.1, 0.92]}]}
    F = PP._view_faults(v, 7, kind, sheet_of, sheet_by, index_of, {}, words="mother runs across the planks")
    assert "shot 7: 'mother' runs with frozen legs: give it a stride sheet" in F
    v2 = {"secs": 1.2, "camera": "still", "layers": [{"place": "yard_as"},
          {"poses": ["mother_stand", "mother_stand"], "at": [[0.8, 0.92], [0.1, 0.92]], "size": "whole"}]}
    F2 = PP._view_faults(v2, 7, kind, sheet_of, sheet_by, index_of, {}, words="she runs across the planks")
    assert "shot 7: 'mother' runs with frozen legs: give it a stride sheet" in F2


def test_law_red_through_shot_faults_row_words():
    shot = {"n": 1, "secs": 2.0, "camera": "still", "words": "mother", "hits": [],
            "layers": [{"place": "yard_as"}, {"alive": "mother_stand", "size": "whole", "from": [0.8, 0.92], "to": [0.1, 0.92]}]}
    F = PP.shot_faults([shot], PAPER, SHEETS)
    assert "shot 1: 'mother' runs with frozen legs: give it a stride sheet" in F


@pytest.mark.parametrize("word", ["falls", "flies", "swims", "slides", "rides", "is thrown"])
def test_law_green_on_falling_and_other_free_ways(word):
    kind, sheet_of, sheet_by, index_of = _maps()
    v = {"secs": 1.2, "camera": "still", "layers": [{"place": "yard_as"},
         {"alive": "mother_stand", "size": "whole", "from": [0.8, 0.92], "to": [0.1, 0.92]}]}
    F = PP._view_faults(v, 3, kind, sheet_of, sheet_by, index_of, {}, words=f"mother {word} across the planks")
    assert _frozen(F) == []


def test_law_green_on_small_far_crowd_and_on_stride_layer():
    kind, sheet_of, sheet_by, index_of = _maps()
    for size in ("small", 0.15):
        v = {"secs": 1.2, "camera": "still", "layers": [{"place": "yard_as"},
             {"alive": "mother_stand", "size": size, "from": [0.8, 0.92], "to": [0.1, 0.92]}]}
        F = PP._view_faults(v, 4, kind, sheet_of, sheet_by, index_of, {}, words="a crowd runs across the planks")
        assert _frozen(F) == [], (size, F)
    v = {"secs": 1.2, "camera": "still", "layers": [{"place": "yard_as"},
         {"stride": "stride_mother", "from": [0.1, 0.92], "to": [0.7, 0.92], "size": "whole", "pace": "run"}]}
    F = PP._view_faults(v, 4, kind, sheet_of, sheet_by, index_of, {}, words="mother runs across the planks", sheets_list=SHEETS)
    assert _frozen(F) == [] and not any("stride" in f for f in F), F


# ------------------------------------------------------------------ the drawing: a planted stride, drawn

TORSO_BGR = [(0, 0, 220), (220, 80, 0), (0, 210, 210), (240, 240, 240)]
HEEL_X = [0.70, 0.4938, 0.2876, 0.64]
HEEL_Y = [270, 270, 270, 232]


def _field_pic(path, torso, heel_x, heel_y):
    im = np.zeros((300, 400, 3), np.uint8); im[:] = (0, 220, 0)
    cv2.rectangle(im, (185, 30), (215, 75), (100, 170, 240), -1)
    cv2.rectangle(im, (170, 80), (230, 180), torso, -1)
    cv2.rectangle(im, (238, 95), (258, 115), (255, 255, 0), -1)
    cv2.rectangle(im, (120, 180), (280, 195), (180, 180, 180), -1)
    hx = int(round(heel_x * 400))
    cv2.rectangle(im, (hx - 12, heel_y - 10), (hx + 12, heel_y + 10), (0, 0, 0), -1)
    cv2.imwrite(str(path), im)


def _stride_plan(tmp_path, frm, to):
    place = tmp_path / "place.png"
    cv2.imwrite(str(place), np.full((360, 640, 3), (160, 90, 40), np.uint8))
    files = {"yard_as": {"pic": str(place), "ground": "none"}}
    for i, name in enumerate(STRIDE_NAMES):
        p = tmp_path / f"f{i}.png"; _field_pic(p, TORSO_BGR[i], HEEL_X[i], HEEL_Y[i])
        files[name] = {"pic": str(p), "ground": "green"}
    shot = {"n": 1, "secs": 1.5, "camera": "still", "words": "mother",
            "layers": [{"place": "yard_as"}, {"stride": "stride_mother", "from": frm, "to": to, "size": "small", "pace": "run"}]}
    P = PP.plan(shot, files, SHEETS)
    P["w"], P["h"] = 640, 360
    assert PS.check(P) is True
    return P


def _frames(P, tmp_path, n=90):
    layers = PL.stage(P, str(tmp_path))
    return [PL.draw(P, layers, k) for k in range(n)]


def _field_of(frame):
    return [int(np.all(frame == c, axis=2).sum()) for c in TORSO_BGR]


def _black_x(frame):
    m = np.all(frame < 30, axis=2)
    ys, xs = np.where(m)
    return float(xs.mean()) / frame.shape[1] if len(xs) else -1.0


def test_stride_drawn_all_four_in_order_three_times_and_body_glides(tmp_path):
    from whatifs import core; core.set_setting("PAINT_CONTACT_ON", "FALSE")      # this one knows the four drawings by their exact colours; the place's light (test_paintseat_29dec) changes them
    P = _stride_plan(tmp_path, [0.08, 0.92], [0.73, 0.92])
    lay = next(L for L in P["layers"] if "poses" in L)
    assert lay.get("stride", {}).get("fps") == pytest.approx(8.0, abs=0.05)
    frames = _frames(P, tmp_path)
    fields = [int(np.argmax(_field_of(f))) for f in frames]
    runs = []
    for f in fields:
        if not runs or runs[-1][0] != f: runs.append([f, []])
        runs[-1][1].append(f)
    seq = [r[0] for r in runs]
    assert seq[:12] == [0, 1, 2, 3] * 3, seq
    from whatifs.poses import Acts
    A = Acts(lay, str(tmp_path), 360, 640); meta = lay["stride"]; fps = meta["fps"]
    step = np.array([meta["step"][0] * 640, meta["step"][1] * 360])
    arrive = meta["travel"] / fps
    xs = [float(A.where(n / 60).pos[0]) for n in range(int(arrive * 60) + 12)]
    moving = [b - a for n, (a, b) in enumerate(zip(xs, xs[1:])) if (n + 1) / 60 <= arrive]
    # D1 (29 Dec 2026), "the ground's speed = the length of one step for each change of picture, so nothing slides": the body no longer glides between the pictures
    assert moving and all(m == pytest.approx(0) or m == pytest.approx(step[0]) for m in moving), "the body goes on by one whole step or not at all"
    assert sum(m > 0 for m in moving) == int(arrive * fps + 1e-6) or sum(m > 0 for m in moving) == int(arrive * fps + 1e-6) - 1, "once for each change of picture"
    assert xs[-1] == pytest.approx(xs[-6]) and xs[-1] == pytest.approx((meta["start"][0] + meta["step"][0] * int(meta["travel"] + .5)) * 640), "it stops where it arrives, after whole steps (D1: a part step would slide the foot)"
    assert [A.where((n + .5) / fps).pose for n in range(8)] == [0, 1, 2, 3] * 2
    assert 4 * float(np.hypot(*step)) == pytest.approx(meta["cover"] * 640, abs=.01), "one stride of pictures covers one stride of ground"
    assert float(A.where(4 / fps).pos[0] - A.where(0).pos[0]) == pytest.approx(4 * step[0])


def test_stride_mirrored_when_way_goes_against_facing(tmp_path):
    from whatifs import core; core.set_setting("PAINT_CONTACT_ON", "FALSE")      # this one finds the figure by its exact colours; the place's light (test_paintseat_29dec) changes them
    P = _stride_plan(tmp_path, [0.73, 0.92], [0.08, 0.92])
    frames = _frames(P, tmp_path, n=30)
    seen = 0
    for f in frames:
        nose = np.all(f == (255, 255, 0), axis=2)
        torso = np.zeros(f.shape[:2], bool)
        for c in TORSO_BGR: torso |= np.all(f == c, axis=2)
        if nose.sum() > 20 and torso.sum() > 200:
            assert np.where(nose)[1].mean() < np.where(torso)[1].mean() - 5
            seen += 1
    assert seen >= 20


def test_stride_fps_clamped_between_8_and_14_then_way_shortened():
    files = {"yard_as": {"pic": "yard.png", "ground": "none"}}
    for n in STRIDE_NAMES: files[n] = {"pic": n + ".png", "ground": "green"}
    def meta(secs, frm, to, pace="run", size="whole"):
        shot = {"n": 1, "secs": secs, "camera": "still", "words": "mother",
                "layers": [{"place": "yard_as"}, {"stride": "stride_mother", "from": frm, "to": to, "size": size, "pace": pace}]}
        P = PP.plan(shot, files, SHEETS)
        return next(L["stride"] for L in P["layers"] if "poses" in L)
    fast = meta(0.5, [0.0, 0.92], [1.0, 0.92])
    assert fast["fps"] == pytest.approx(14.0) and fast["end"][0] < 0.9, fast
    slow = meta(3.0, [0.4, 0.92], [0.5, 0.92])
    assert slow["fps"] == pytest.approx(8.0) and slow["end"][0] == pytest.approx(0.5), slow
    walk = meta(3.0, [0.1, 0.92], [0.7, 0.92], pace="walk")
    assert walk["cover"] == pytest.approx(0.55 * 0.7 * 9 / 16, abs=1e-5), walk


# ------------------------------------------------------------------ the safe way

RUN_ROW = {"n": 3, "who": "mother", "place": "yard", "secs": 3,
           "say": "I run home now.", "seen": "mother runs across the yard planks"}


def test_safe_shot_without_stride_moves_no_whole_figure():
    shot = PP._safe_shot(RUN_ROW, [FIG, PLACE])
    main = next(L for L in shot["layers"] if "alive" in L or "poses" in L)      # over 1.8 s it takes a second pose: a deed, still on the spot
    assert main["size"] == "waist" and shot["camera"] == "slide"
    assert "from" not in main and "to" not in main and "path" not in main
    assert not isinstance(main.get("at"), list)
    kind, sheet_of, sheet_by, index_of = _maps([FIG, PLACE])
    F = PP._view_faults(dict(shot, secs=3), shot["n"], kind, sheet_of, sheet_by, index_of, {},
                        words="mother runs across the planks", sheets_list=[FIG, PLACE])
    assert _frozen(F) == [], F


def test_safe_clock_shot_without_stride_moves_no_whole_figure():
    shot = PP._safe_clock_shot({"lines": [0], "t0": 0.0, "t1": 2.0}, [dict(RUN_ROW, n=1)], [(0.0, 2.0)], [FIG, PLACE], act=True)
    views = shot.get("cuts") or [shot]      # RULES 25: the safe shot is views of at most 1.8 s, never one long camera move
    mains = [L for v in views for L in v["layers"] if any(k in L for k in ("alive", "poses"))]
    assert mains and all(L.get("size") == "waist" for L in mains if "alive" in L), shot
    assert shot["camera"] == "slide"
    assert not any(L.get("travel") for L in mains)


def test_safe_shot_with_stride_sheet_uses_it():
    shot = PP._safe_shot(RUN_ROW, SHEETS)
    assert any(str(L.get("stride") or "") == "stride_mother" for L in shot["layers"]), shot


# ------------------------------------------------------------------ old plans, byte for byte

def _old_breath(q):
    """30 Dec 2026: a breath became smaller (a painted figure must not waver). With the old breath put back, an old plan is byte for byte the old one: nothing else changed."""
    n = 0
    for l in q["layers"]:
        for f in [*l.get("fields", []), *[f for p in l.get("poses") or [] for f in p.get("fields", [])]]:
            if f["kind"] == "swell" and f["k"] == .01: f["k"] = .022; n += 1
            if f["kind"] == "pull" and f["d"] == [0, -.002]: f.update(r=[.26, .17], d=[.0008, -.005]); n += 1
    assert n in (2, 4); return q


def test_old_plans_byte_for_byte(setting):
    setting("PAINTED_ON", "FALSE")
    files = {"yard_as": {"pic": "yard.png", "ground": "none"},
             "ana_stand": {"pic": "ana_stand.png", "ground": "green", "chest": [.5, .6], "eyes": []},
             "ana_laugh": {"pic": "ana_laugh.png", "ground": "green", "chest": [.5, .6], "eyes": []}}
    shot = {"n": 1, "secs": 3, "camera": "push", "words": "ana",
            "layers": [{"place": "yard_as"}, {"poses": ["ana_stand", "ana_laugh"], "when": [0, 1.5], "at": [[.3, .92], [.6, .92]], "size": "whole"}]}
    got = hashlib.sha256(json.dumps(_old_breath(PP.plan(shot, files)), sort_keys=True).encode()).hexdigest()
    assert got == "3afbd0c072ea5dcba8ef9e3d347c96ddbf11b8f235448fcaea56602f5ff0a626"
    shot2 = {"n": 1, "secs": 3, "camera": "push", "words": "ana", "light": True, "hits": [],
             "layers": [{"place": "yard_as"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}]}
    got2 = hashlib.sha256(json.dumps(_old_breath(PP.plan(shot2, files)), sort_keys=True).encode()).hexdigest()
    assert got2 == "04f5fbfc5b5a0ade6710b05c25c52a78ff72db2a0caa11ecc9b9316b35e81056"      # 29 Dec 2026: the light of a shot is soft (k .12, no white column over a face)
