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
    assert sum("man run" in m for m in CF.MISSING) == 1 and sum("man walk1" in m for m in CF.MISSING) == 1


def test_a_missing_pose_takes_the_nearest_named_one(tmp_path):
    lib = _lib(tmp_path, people={"hero": ["stand", "walk1"]})
    got, _ = CF.draw("hero", "run", "calm", "shut", 1.0, lib=lib); w1, _ = CF.draw("hero", "walk1", "calm", "shut", 1.0, lib=lib)
    assert np.array_equal(got, w1) and any("hero run" in m and "walk1" in m for m in CF.MISSING)
    CF.draw("hero", "run", "calm", "shut", 1.0, lib=lib); assert sum("hero run" in m for m in CF.MISSING) == 1      # said once


def test_missing_face_takes_calm_missing_mouth_shut_unknown_person_the_first(tmp_path):
    lib = _lib(tmp_path); calm, _ = CF.draw("hero", "stand", "calm", "shut", 1.0, lib=lib)
    assert np.array_equal(CF.draw("hero", "stand", "angry", "shut", 1.0, lib=lib)[0], calm)
    assert np.array_equal(CF.draw("hero", "stand", "happy", "half", 1.0, lib=lib)[0], CF.draw("hero", "stand", "happy", "shut", 1.0, lib=lib)[0])
    assert np.array_equal(CF.draw("ghost", "stand", "calm", "shut", 1.0, lib=lib)[0], calm)     # hero is the first person of the library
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
