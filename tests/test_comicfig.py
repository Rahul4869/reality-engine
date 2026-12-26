"""Job 69: the comic figure. Drawn pieces put together and moved by code. Offline; the library is made of plain stand-ins in a temporary folder (the real folder holds no art)."""
import json, os

import cv2
import numpy as np
import pytest

from whatifs import comicfig as CF

BODY = {"hero": (40, 90, 200), "dog": (150, 110, 60), "man": (60, 160, 70)}
FACE_RGB = {"calm": (220, 30, 30), "happy": (30, 200, 30), "sad": (30, 30, 220), "blink": (200, 200, 30)}


def _piece(path, rgb, w=200, h=400, head=(0.5, 0.15, 0.1)):
    """A plain coloured round-head figure: a body, two legs, a blank round head; RGBA saved as a PNG."""
    im = np.zeros((h, w, 4), np.uint8); c = tuple(int(v) for v in rgb[::-1]) + (255,)
    hx, hy, hr = int(head[0] * w), int(head[1] * h), int(head[2] * h)
    cv2.circle(im, (hx, hy), hr, (200, 220, 240, 255), -1)
    cv2.rectangle(im, (w // 2 - 40, hy + hr), (w // 2 + 40, int(0.65 * h)), c, -1)
    cv2.rectangle(im, (w // 2 - 35, int(0.65 * h)), (w // 2 - 10, h - 1), c, -1); cv2.rectangle(im, (w // 2 + 10, int(0.65 * h)), (w // 2 + 35, h - 1), c, -1)
    cv2.imwrite(str(path), im)


def _face(path, rgb, n=64):
    """A square face, fully opaque to its corners: only the head circle may keep it."""
    im = np.zeros((n, n, 4), np.uint8); im[:] = tuple(int(v) for v in rgb[::-1]) + (255,)
    cv2.circle(im, (n // 3, n // 3), 4, (0, 0, 0, 255), -1); cv2.circle(im, (2 * n // 3, n // 3), 4, (0, 0, 0, 255), -1); cv2.imwrite(str(path), im)


def _lib(tmp, people=None, faces=None, extra=()):
    """A stand-in library: {person: [poses]} and [(face, mouth)]."""
    people = people or {"hero": ["stand", "walk1", "walk2", "point"], "dog": ["stand"]}; faces = faces if faces is not None else [("calm", "shut"), ("calm", "open"), ("happy", "shut"), ("blink", "shut")]
    pieces, fs = [], []
    for who, poses in people.items():
        for p in poses:
            f = f"{who}_{p}.png"; _piece(tmp / f, BODY.get(who, (90, 90, 90)))
            pieces.append({"person": who, "pose": p, "file": f, "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "facing": "right"})
    for fc, m in faces:
        f = f"face_{fc}_{m}.png"; _face(tmp / f, FACE_RGB.get(fc, (128, 0, 128))); fs.append({"face": fc, "mouth": m, "file": f})
    (tmp / "library.json").write_text(json.dumps({"pieces": pieces + list(extra), "faces": fs}))
    return str(tmp)


@pytest.fixture(autouse=True)
def _clean():
    CF.MISSING.clear(); CF.forget(); yield; CF.MISSING.clear(); CF.forget()


# ------------------------------------------------------------------ part 1: library and draw
def test_draw_gives_rgba_at_648_with_the_anchor_at_the_feet(tmp_path):
    lib = _lib(tmp_path); im, (ax, ay) = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    assert im.dtype == np.uint8 and im.ndim == 3 and im.shape[2] == 4 and im.shape[0] == 648 and abs(im.shape[1] - 324) <= 1
    assert abs(ax - im.shape[1] / 2) <= 1 and abs(ay - 648) <= 1
    assert tuple(im[600, im.shape[1] // 2 - 37][:3]) == BODY["hero"]                            # R,G,B order: the left leg keeps the body colour
    half, (hx, hy) = CF.draw("hero", "stand", "calm", "shut", 0.5, lib=lib); assert half.shape[0] == 324 and abs(hy - 324) <= 1


def test_flip_mirrors_the_figure_and_its_anchor(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand"]}, extra=[{"person": "man", "pose": "stand", "file": "man.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.3, 1.0], "facing": "left"}])
    _piece(tmp_path / "man.png", BODY["man"])
    a, (ax, ay) = CF.draw("man", "stand", "calm", "shut", 1.0, lib=lib); b, (bx, by) = CF.draw("man", "stand", "calm", "shut", 1.0, flip=True, lib=lib)
    assert np.array_equal(a[:, ::-1], b) and abs(bx - (a.shape[1] - ax)) <= 1 and by == ay and abs(ax - 0.3 * a.shape[1]) <= 1


def test_the_face_lies_inside_the_head_circle(tmp_path):
    lib = _lib(tmp_path); im, _ = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    h, w = im.shape[:2]; cx, cy, r = 0.5 * w, 0.15 * h, 0.1 * h
    red = (im[..., 0] > 150) & (im[..., 1] < 90) & (im[..., 2] < 90) & (im[..., 3] > 0)
    ys, xs = np.nonzero(red); assert len(xs) > 0.5 * np.pi * r * r                               # the face is there, laid on 2 r
    assert (np.hypot(xs + .5 - cx, ys + .5 - cy) <= r + 1.5).all()                              # and nothing of its square corners shows


def test_a_second_call_composes_nothing(tmp_path):
    lib = _lib(tmp_path); CF.draw("hero", "point", "happy", "shut", 1.0, lib=lib); n = CF.COMPOSED
    CF.draw("hero", "point", "happy", "shut", 0.7, lib=lib); CF.draw("hero", "point", "happy", "shut", 1.0, flip=True, lib=lib)
    assert CF.COMPOSED == n
    CF.draw("hero", "point", "calm", "shut", 1.0, lib=lib); assert CF.COMPOSED == n + 1


def test_a_faulty_row_is_left_out_with_one_log_line(tmp_path, caplog):
    bad = [{"person": "man", "pose": "stand", "file": "nothere.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "facing": "right"},
           {"person": "man", "pose": "walk1", "file": "hero_stand.png", "head": [0.5, 1.3, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "facing": "right"}]
    with caplog.at_level("WARNING"): lib = _lib(tmp_path, extra=bad); got = CF.people(lib)
    assert "man" not in got["poses"] and got["poses"]["hero"][:2] == ["stand", "walk1"]
    lines = [r for r in caplog.records if r.name == "whatifs.comicfig"]; assert len(lines) == 2 and "nothere.png" in lines[0].getMessage()


@pytest.mark.parametrize("how", ["missing", "empty", "badjson"])
def test_no_library_gives_a_plain_stand_in_and_says_so(tmp_path, how):
    lib = tmp_path / "x"
    if how != "missing": lib.mkdir()
    if how == "badjson": (lib / "library.json").write_text("{not json")
    im, (ax, ay) = CF.draw("hero", "run", "happy", "open", 1.0, lib=str(lib))
    assert im.shape[0] == 648 and (im[..., 3] > 0).sum() > 10000 and abs(ay - 648) <= 2 and CF.MISSING
    assert CF.people(str(lib)) == {"poses": {}, "faces": []}


# ------------------------------------------------------------------ part 2: missing pieces and people()
def test_the_nearest_order_names_every_pose_and_ends_on_stand():
    assert set(CF.NEAR) == set(CF.POSES)
    for p, order in CF.NEAR.items():
        assert order[0] == p and order[-1] == "stand" and set(order) <= set(CF.POSES) and len(set(order)) == len(order), p
    assert CF.NEAR["run"] == ("run", "walk2", "walk1", "stand")


def test_a_person_with_stand_only_answers_every_pose_and_nothing_raises(tmp_path):
    lib = _lib(tmp_path, people={"man": ["stand"]}); ref, _ = CF.draw("man", "stand", "calm", "shut", 1.0, lib=lib); n = CF.COMPOSED
    for p in CF.POSES + ("cartwheel", ""):
        im, (ax, ay) = CF.draw("man", p, "calm", "shut", 1.0, lib=lib); assert np.array_equal(im, ref) and abs(ay - 648) <= 1, p
    assert CF.COMPOSED == n                                                                     # all of them are the one stand, composed once
    assert sum("man run is" in m for m in CF.MISSING) == 1 and sum("man walk1 is" in m for m in CF.MISSING) == 1      # Job 80: "run2" also begins "man run"


def test_a_missing_pose_takes_the_nearest_named_one(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand", "walk1"]})
    got, _ = CF.draw("hero", "run", "calm", "shut", 1.0, lib=lib); w1, _ = CF.draw("hero", "walk1", "calm", "shut", 1.0, lib=lib)
    assert np.array_equal(got, w1) and any("hero run" in m and "walk1" in m for m in CF.MISSING)
    CF.draw("hero", "run", "calm", "shut", 1.0, lib=lib); assert sum("hero run" in m for m in CF.MISSING) == 1      # said once


def test_missing_face_takes_calm_missing_mouth_shut_unknown_person_never_the_hero(tmp_path):
    lib = _lib(tmp_path); calm, _ = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    assert np.array_equal(CF.draw("hero", "stand", "angry", "shut", 1.0, lib=lib)[0], calm)
    assert np.array_equal(CF.draw("hero", "stand", "happy", "half", 1.0, lib=lib)[0], CF.draw("hero", "stand", "happy", "shut", 1.0, lib=lib)[0])
    assert np.array_equal(CF.draw("ghost", "stand", "calm", "shut", 1.0, lib=lib)[0], CF.draw("man", "stand", "calm", "shut", 1.0, lib=lib)[0])      # L134: a stranger never wears the hero's face
    said = " | ".join(CF.MISSING); assert "angry" in said and "half" in said and "ghost" in said and len(CF.MISSING) == len(set(CF.MISSING))


def test_a_person_without_stand_still_gets_a_pose_and_no_faces_leave_a_plain_face(tmp_path):
    lib = _lib(tmp_path, people={"man": ["hug"]}, faces=[]); im, (ax, ay) = CF.draw("man", "run", "sad", "open", 1.0, lib=lib)
    h, w = im.shape[:2]; cx, cy, r = int(0.5 * w), int(0.15 * h), int(0.1 * h)
    assert tuple(im[int(0.9 * h), int(0.39 * w)][:3]) == BODY["man"] and any("man run" in m and "hug" in m for m in CF.MISSING)      # its own piece
    assert abs(ay - 648) <= 1 and (im[cy - r // 2:cy + r // 2, cx - r // 2:cx + r // 2, :3] < 60).all(axis=2).any()      # dark eyes or mouth on the head: never an empty place
    assert CF.people(lib) == {"poses": {"man": ["hug"]}, "faces": []}


def test_people_names_what_exists_in_order(tmp_path):
    lib = _lib(tmp_path, people={"dog": ["walk2", "stand"], "hero": ["jump", "stand"]})
    assert CF.people(lib) == {"poses": {"dog": ["stand", "walk2"], "hero": ["stand", "jump"]}, "faces": ["calm", "happy", "blink"]}


# ------------------------------------------------------------------ part 3: the moves
KEYS = {"dx", "dy", "angle", "lean", "squash"}
REST = {"dx": 0.0, "dy": 0.0, "angle": 0.0, "lean": 0.0, "squash": 1.0}


def _run(kind, dur=2.0, n=241): return [CF.move(kind, dur * i / (n - 1), dur) for i in range(n)]


@pytest.mark.parametrize("kind", CF.WORDS["move"])
def test_each_move_changes_stays_in_bounds_and_comes_to_rest(kind):
    got = _run(kind)
    for m in got:
        assert set(m) == KEYS and all(isinstance(v, float) and np.isfinite(v) for v in m.values())
        assert abs(m["angle"]) <= (100 if kind == "fall" else 45) and abs(m["lean"]) <= 45 and 0.6 <= m["squash"] <= 1.4 and abs(m["dx"]) <= 1 and abs(m["dy"]) <= 1, (kind, m)
    if kind == "freeze": assert all(m == REST for m in got); return                               # still apart from breath
    assert any(len({round(m[k], 4) for m in got}) > 3 for k in KEYS), kind                       # a number changes over time
    assert got[0] == REST, kind                                                                  # it starts from rest
    end = CF.move(kind, 2.0, 2.0); assert CF.move(kind, 9.0, 2.0) == end
    if kind in ("fall", "hide"): assert end != REST and max(abs(got[-3][k] - end[k]) for k in KEYS) < 0.5, kind      # its end pose, settled
    else: assert end == REST, kind


@pytest.mark.parametrize("kind", CF.WORDS["move"])
def test_each_move_winds_up_overshoots_and_settles(kind):
    if kind == "freeze": return
    got = _run(kind); k = max(KEYS - {"squash"}, key=lambda k: max(abs(m[k]) for m in got)); peak = max(got, key=lambda m: abs(m[k]))[k]
    sign = 1 if peak > 0 else -1
    assert any(sign * m[k] < 0 for m in got[:len(got) // 3]) or any(m["squash"] < 0.97 for m in got[:len(got) // 3]), kind      # a wind-up the other way, or a crouch, first
    end = got[-1][k]; later = [m[k] for m in got[got.index(max(got, key=lambda m: abs(m[k]))):]]
    assert any((v - end) * (peak - end) < 0 for v in later) or kind in ("shiver", "walk", "run", "laugh"), kind      # it passes its rest, then settles


def test_squash_keeps_the_area_and_is_wide_when_low():
    m = min(_run("jump"), key=lambda m: m["squash"]); sy, sx = CF.stretch(m["squash"])
    assert m["squash"] < 0.9 and sx > 1.0 and abs(sx * sy - 1.0) < 1e-9


def test_walk_and_run_bob_with_each_step_lean_forward_and_change_feet():
    for kind, two in (("walk", {"walk1", "walk2"}), ("run", {"run", "walk2"})):
        got = _run(kind, 4.0, 481); mid = got[60:420]
        assert max(m["lean"] for m in mid) > 3 and min(m["lean"] for m in mid) > 0, kind          # forward all the way
        ups = sum(1 for a, b, c in zip(mid, mid[1:], mid[2:]) if b["dy"] < a["dy"] and b["dy"] <= c["dy"]); assert ups >= 4, kind      # a bob for each step
        poses = [CF.pose_at(kind, 4.0 * i / 480, 4.0) for i in range(60, 420)]
        assert set(poses) == two and sum(1 for a, b in zip(poses, poses[1:]) if a != b) >= 5, kind
    assert CF.pose_at("walk", 0.0, 4.0) == "stand" and CF.pose_at("walk", 4.0, 4.0) == "stand"


def test_pose_at_names_a_pose_for_every_move_and_unknown_words_stand_still():
    for kind in CF.WORDS["move"]:
        for i in range(21): assert CF.pose_at(kind, i / 10, 2.0) in CF.POSES, kind
    assert CF.pose_at("fall", 2.0, 2.0) == "fall" and CF.pose_at("jump", 0.1, 2.0) == "crouch" and CF.pose_at("point", 1.5, 2.0) == "point"
    assert all(CF.move("moonwalk", t / 10, 2.0) == REST for t in range(21)) and CF.pose_at("moonwalk", 1.0, 2.0) == "stand"
    assert CF.move("walk", 1.0, 0) == REST or set(CF.move("walk", 1.0, 0)) == KEYS             # a zero length raises nothing


# ------------------------------------------------------------------ part 4: alive and crowd
def test_alive_breathes_slowly_about_one_per_cent():
    b = [CF.alive(i / 30, 7)["breath"] for i in range(30 * 12)]
    assert 0.985 <= min(b) < 0.995 and 1.005 < max(b) <= 1.015
    assert max(abs(x - y) for x, y in zip(b, b[1:])) < 0.002                                    # slow: no jump from frame to frame
    assert CF.alive(3.3, 7) == CF.alive(3.3, 7) and isinstance(CF.alive(3.3, 7)["blink"], bool)


def test_alive_blinks_every_three_to_five_seconds_for_about_a_tenth_and_by_seed():
    def blinks(seed):
        on = [CF.alive(i / 100, seed)["blink"] for i in range(100 * 60)]; starts = [i for i in range(1, len(on)) if on[i] and not on[i - 1]]
        lens = []
        for s in starts:
            n = 0
            while s + n < len(on) and on[s + n]: n += 1
            lens.append(n / 100)
        return starts, lens
    a, la = blinks(1); b, _lb = blinks(2)
    gaps = [(y - x) / 100 for x, y in zip(a, a[1:])]; assert 11 <= len(a) <= 21 and all(2.9 <= g <= 5.1 for g in gaps), gaps
    assert all(0.09 <= x <= 0.15 for x in la) and a != b


def test_a_crowd_is_varied_and_the_same_for_the_same_seed(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand", "walk1", "point"], "man": ["stand", "sit"]})
    c = CF.crowd(12, 5, lib); assert len(c) == 12 and all(im.shape[2] == 4 and im.dtype == np.uint8 and len(a) == 2 for im, a in c)
    again = CF.crowd(12, 5, lib); assert all(np.array_equal(x[0], y[0]) and x[1] == y[1] for x, y in zip(c, again))
    other = CF.crowd(12, 6, lib); assert not all(x[0].shape == y[0].shape and np.array_equal(x[0], y[0]) for x, y in zip(c, other))
    assert len({im.shape[0] for im, _ in c}) >= 4                                               # sizes vary
    def coat(im): h, w = im.shape[:2]; return tuple(im[int(.4 * h), w // 2, :3])                # the middle of the body
    assert len({coat(im) for im, _ in c}) >= 5                                                  # a person that repeats wears another colour
    assert all(len(CF.crowd(n, 1, lib)) == n for n in (0, 1, 3)) and CF.crowd(-2, 1, lib) == []


def test_a_crowd_of_an_empty_library_still_stands(tmp_path):
    c = CF.crowd(4, 3, str(tmp_path / "none")); assert len(c) == 4 and all((im[..., 3] > 0).any() for im, _ in c) and CF.MISSING


# ------------------------------------------------------------------ part 5: the sheet and the time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_sheet_shows_every_person_pose_and_face_labelled(tmp_path):
    lib = _lib(tmp_path); out = str(tmp_path / "sheet.png")
    import subprocess, sys
    r = subprocess.run([sys.executable, "-m", "whatifs.comicfig", "sheet", out, lib], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "WI_FAKE": "1"}, timeout=120)
    assert r.returncode == 0, r.stderr; im = cv2.imread(out); assert im is not None and im.shape[0] > 216 and im.shape[1] > 216
    path, labels = CF.sheet(str(tmp_path / "again.png"), lib)
    assert labels == ["hero stand", "hero walk1", "hero walk2", "hero point", "dog stand", "calm shut", "calm open", "happy shut", "blink shut"]
    assert np.array_equal(cv2.imread(path), im)
    assert (im < 100).all(axis=2).sum() > 500                                                   # the labels are written in black


def test_the_sheet_of_an_empty_library_is_made_too(tmp_path):
    path, labels = CF.sheet(str(tmp_path / "s.png"), str(tmp_path / "none")); assert os.path.isfile(path) and labels == ["stand-in"]


def test_the_time_draws_three_figures_15_a_second_on_frames_of_30(tmp_path):
    lib = _lib(tmp_path); got = CF.timing(lib, secs=1.0)
    assert got["frames"] == 30 and got["pictures"] == 45 and got["s_frame"] > 0 and got["size"] == (1920, 1080)
    assert got["changed"] > 0.02                                                                # the figures are on the frame


# ------------------------------------------------------------------ Job 72 part 1: compositions kept are limited (400; Job 81: 40), the oldest go
def test_the_41st_composition_drops_the_oldest(tmp_path):
    faces = [(f"f{i}", "shut") for i in range(41)]; lib = _lib(tmp_path, people={"hero": ["stand"]}, faces=faces)
    for i in range(41): CF.draw("hero", "stand", f"f{i}", "shut", 0.2, lib=lib)
    assert CF.KEEP == 40 and len(CF._MADE) == 40
    keys = [k[2] for k in CF._MADE]; assert "face_f0_shut.png" not in keys and keys[0] == "face_f1_shut.png" and keys[-1] == "face_f40_shut.png"
    n = CF.COMPOSED; CF.draw("hero", "stand", "f0", "shut", 0.2, lib=lib); assert CF.COMPOSED == n + 1      # the oldest is composed again
    CF.draw("hero", "stand", "f40", "shut", 0.2, lib=lib); assert CF.COMPOSED == n + 1                    # a kept one is not


# ------------------------------------------------------------------ Job 72 part 2: whole heads, faces of one person, a body with no head, the head's tilt
def _head(path, rgb, w=64, h=80):
    """A whole head (hair to chin) fully opaque to its corners, a black dot at its top middle."""
    im = np.zeros((h, w, 4), np.uint8); im[:] = tuple(int(v) for v in rgb[::-1]) + (255,); cv2.circle(im, (w // 2, 6), 4, (0, 0, 0, 255), -1); cv2.imwrite(str(path), im)


def _headless(path, rgb, w=200, h=400):
    """A body with no head drawn at all (normal for whole heads)."""
    im = np.zeros((h, w, 4), np.uint8); c = tuple(int(v) for v in rgb[::-1]) + (255,)
    cv2.rectangle(im, (w // 2 - 40, int(0.25 * h)), (w // 2 + 40, h - 1), c, -1); cv2.imwrite(str(path), im)


def _whole_lib(tmp, head=(0.5, 0.15, 0.1), tilt=None, faces=None):
    _headless(tmp / "hero_stand.png", BODY["hero"]); _head(tmp / "hero_head.png", (250, 120, 0)); _face(tmp / "calm.png", FACE_RGB["calm"]); _face(tmp / "happy.png", FACE_RGB["happy"])
    piece = {"person": "hero", "pose": "stand", "file": "hero_stand.png", "head": list(head), "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "facing": "right"}
    if tilt is not None: piece["tilt"] = tilt
    dog = dict(piece, person="dog", tilt=0)
    faces = faces if faces is not None else [{"face": "calm", "mouth": "shut", "file": "hero_head.png", "person": "hero", "whole": True},
                                              {"face": "calm", "mouth": "shut", "file": "calm.png"}, {"face": "happy", "mouth": "shut", "file": "happy.png"}]
    (tmp / "library.json").write_text(json.dumps({"pieces": [piece, dog], "faces": faces}))
    return str(tmp)


def _orange(im): return (im[..., 0] > 200) & (im[..., 1] > 90) & (im[..., 1] < 150) & (im[..., 2] < 40) & (im[..., 3] > 200)


def test_a_whole_head_is_laid_2r_wide_on_the_heads_centre_not_cut_to_the_circle(tmp_path, caplog):
    with caplog.at_level("WARNING"): lib = _whole_lib(tmp_path); im, (ax, ay) = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    assert not [r for r in caplog.records if r.name == "whatifs.comicfig"]                        # a body without a drawn head is normal: no fault
    h, w = im.shape[:2]; k = 648 / 400; cx, cy, r = 0.5 * w, 0.15 * 400 * k, 0.1 * 400 * k
    ys, xs = np.nonzero(_orange(im)); assert len(xs)
    assert abs((xs.max() - xs.min() + 1) - 2 * r) <= 3 and abs((xs.max() + xs.min()) / 2 - cx) <= 2 and abs((ys.max() + ys.min()) / 2 - cy) <= 2      # 2 r wide, its middle on the centre
    assert abs((ys.max() - ys.min() + 1) - 2 * r * 80 / 64) <= 3                                   # its own shape kept: taller than wide
    assert (np.hypot(xs + .5 - cx, ys + .5 - cy) > r + 3).sum() > 200                             # hair and corners outside the circle show: not cut
    assert abs(ay - 648) <= 1 and im.shape[0] == 648


def test_a_whole_head_over_the_top_of_its_piece_is_not_cut_off(tmp_path):
    lib = _whole_lib(tmp_path, head=(0.5, 0.06, 0.1)); im, (ax, ay) = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    ys, xs = np.nonzero(_orange(im)); k = 648 / 400
    assert abs((ys.max() - ys.min() + 1) - 2 * 0.1 * 400 * k * 80 / 64) <= 3                       # the whole head, though it reaches above the piece
    assert abs((ay - ys.min()) - (0.94 * 400 * k + 0.1 * 400 * k * 80 / 64)) <= 3 and im.shape[0] > 648      # the body keeps its size: 648 from its top to the feet


def test_faces_are_looked_for_with_that_person_first_then_those_for_all(tmp_path):
    lib = _whole_lib(tmp_path)
    hero, _ = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib); dog, _ = CF.draw("dog", "stand", "calm", "shut", 1.0, lib=lib)
    assert _orange(hero).sum() > 500 and _orange(dog).sum() == 0                                  # the hero's own head; not the dog's, which takes the face for all
    red = (dog[..., 0] > 150) & (dog[..., 1] < 90) & (dog[..., 2] < 90); assert red.sum() > 500
    happy, _ = CF.draw("hero", "stand", "happy", "shut", 1.0, lib=lib); assert _orange(happy).sum() > 500      # the hero's own heads first, even for a face only the others have
    assert any("happy" in m and "hero" in m for m in CF.MISSING)


def test_the_head_tilts_by_its_bodys_degrees(tmp_path):
    def dot(tilt):
        CF.forget(); lib = _whole_lib(tmp_path, tilt=tilt); im, _ = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
        ys, xs = np.nonzero((im[..., :3].max(axis=2) < 40) & (im[..., 3] > 200)); return float(xs.mean()), float(ys.mean())
    x0, y0 = dot(0); x1, y1 = dot(30); x2, _ = dot(-30)
    assert x1 > x0 + 8 and x2 < x0 - 8 and y1 > y0                                                # its top goes toward where it faces (right) for plus, back for minus


def test_a_tilt_that_is_no_number_leaves_the_row_out(tmp_path, caplog):
    with caplog.at_level("WARNING"): lib = _whole_lib(tmp_path, tilt="much"); got = CF.people(lib)
    assert "hero" not in got["poses"] and any("tilt" in r.getMessage() for r in caplog.records if r.name == "whatifs.comicfig")


# ------------------------------------------------------------------ Job 72 part 3: the drawn view faces right; three more poses and moves
NEW = ("sneak", "panic", "celebrate")


def test_three_more_poses_and_moves_beside_the_fourteen():
    assert CF.POSES[:14] == ("stand", "walk1", "walk2", "run", "sit", "point", "reach", "grab", "lift", "throw", "fall", "jump", "hug", "crouch") and CF.POSES[14:17] == NEW
    assert CF.WORDS["move"][-3:] == NEW and len(CF.WORDS["move"]) == 17
    assert CF.NEAR["sneak"] == ("sneak", "crouch", "walk1", "stand") and CF.NEAR["panic"] == ("panic", "run", "reach", "stand") and CF.NEAR["celebrate"] == ("celebrate", "jump", "lift", "stand")


@pytest.mark.parametrize("mv", NEW)
def test_each_new_move_has_its_pose_in_the_middle_and_stands_at_its_ends(mv):
    assert CF.pose_at(mv, 0.0, 2.0) in ("stand", "crouch") and CF.pose_at(mv, 2.0, 2.0) == "stand" and CF.pose_at(mv, 1.0, 2.0) == mv
    got = _run(mv); assert max(abs(m["lean"]) for m in got) > 3 or min(m["dy"] for m in got) < -0.05, mv          # it really moves its body


def test_sneak_is_low_and_slow_panic_shakes_and_celebrate_goes_up():
    s = _run("sneak", 4.0, 481)[60:420]; assert max(m["squash"] for m in s) < 0.95 and min(m["lean"] for m in s) > 0      # crouched and leaning on, all the way
    p = _run("panic"); assert sum(1 for a, b in zip(p, p[1:]) if (a["angle"] < 0) != (b["angle"] < 0)) >= 8               # a shake that goes both ways many times
    c = _run("celebrate"); assert min(m["dy"] for m in c) < -0.2                                                          # up in the air


@pytest.mark.parametrize("mv,near", [("sneak", "crouch"), ("panic", "run"), ("celebrate", "jump")])
def test_a_missing_new_pose_takes_its_nearest(tmp_path, mv, near):
    lib = _lib(tmp_path, people={"hero": ["stand", "crouch", "run", "jump"]})
    assert np.array_equal(CF.draw("hero", mv, "calm", "shut", 1.0, lib=lib)[0], CF.draw("hero", near, "calm", "shut", 1.0, lib=lib)[0])
    assert any(f"hero {mv}" in m and near in m for m in CF.MISSING)


def test_the_drawn_view_faces_right_and_a_flip_gives_left(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand"]}, extra=[{"person": "man", "pose": "stand", "file": "hero_stand.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0]},
                                                         {"person": "dog", "pose": "stand", "file": "hero_stand.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "facing": "left"}])
    assert "man" in CF.people(lib)["poses"]                                                                     # no "facing": the drawn view, right
    assert CF.way("man", "stand", lib) == 1.0 and CF.way("hero", "stand", lib) == 1.0 and CF.way("dog", "stand", lib) == -1.0


# ------------------------------------------------------------------ Job 80: the in-betweens and the two poses of a hit, and the foot that carries the weight
def test_six_more_poses_with_their_nearest():
    assert CF.POSES[17:23] == ("walk3", "walk4", "sneak2", "run2", "windup", "hit")
    assert CF.NEAR["walk3"][1] == "walk1" and CF.NEAR["walk4"][1] == "walk2" and CF.NEAR["sneak2"][1] == "sneak" and CF.NEAR["run2"][1] == "run"
    assert CF.NEAR["windup"][1] == "throw" and CF.NEAR["hit"][1] == "point"


def test_a_plant_is_read_and_one_outside_the_piece_leaves_the_row_out(tmp_path, caplog):
    lib = _lib(tmp_path, people={"hero": ["stand"]}, extra=[{"person": "man", "pose": "walk1", "file": "hero_stand.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "plant": [0.7, 1.0]},
                                                         {"person": "dog", "pose": "walk1", "file": "hero_stand.png", "head": [0.5, 0.15, 0.1], "hands": [[0.2, 0.5], [0.8, 0.5]], "feet": [0.5, 1.0], "plant": [1.7, 1.0]}])
    assert CF.plant("man", "walk1", lib) == [0.7, 1.0] and CF.plant("hero", "stand", lib) is None
    assert "dog" not in CF.people(lib)["poses"] and any("plant" in m for m in caplog.messages)


# ------------------------------------------------------------------ Job 81: hold and dive; the hands' point and the head; memory: a picture is read when it is drawn
def test_hold_and_dive_with_their_nearest():
    assert CF.POSES[23:] == ("hold", "dive") and CF.NEAR["hold"][1] == "grab" and CF.NEAR["dive"][1] == "throw"


def test_one_point_of_hands_is_where_they_hold_and_two_points_are_none(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand"]}, extra=[{"person": "hero", "pose": "hold", "file": "hero_stand.png", "head": [0.5, 0.15, 0.1], "hands": [0.7, 0.4], "feet": [0.5, 1.0]}])
    assert CF.hand("hero", "hold", lib) == [0.7, 0.4] and CF.hand("hero", "stand", lib) is None and CF.head("hero", "hold", lib) == [0.5, 0.15, 0.1]
    assert len(CF.crowd(4, 2, lib)) == 4                                                       # one point of hands is a row the crowd can colour


def test_find_reads_no_picture_and_at_most_forty_are_kept(tmp_path, monkeypatch):
    poses = [f"p{i}" for i in range(60)]; lib = _lib(tmp_path, people={"hero": ["stand"] + poses}); read = []
    import cv2
    was = cv2.imread; monkeypatch.setattr(cv2, "imread", lambda p, *a: (read.append(p), was(p, *a))[1])
    for p in poses: CF._find(lib, "hero", p, "calm", "shut")
    assert read == []                                                                           # whether a piece is there: the file, never the picture
    for p in poses: CF.draw("hero", p, "calm", "shut", 0.3, lib=lib)
    assert read and len(CF._IMGS) <= CF.IMGS_KEEP == 40 and len(CF._MADE) <= 40


def test_an_empty_file_is_not_there_and_a_broken_one_is_drawn_as_the_stand_in(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand", "point"], "man": ["stand"]}); (tmp_path / "hero_point.png").write_bytes(b""); (tmp_path / "man_stand.png").write_bytes(b"no picture")
    assert CF._find(lib, "hero", "point", "calm", "shut")[0]["pose"] == "stand"
    im, (ax, ay) = CF.draw("man", "stand", "calm", "shut", 1.0, lib=lib); assert im.shape[0] >= 640 and any("stand-in" in m for m in CF.MISSING)
