"""The mover of painted pictures (27 Dec 2026): the camera stays inside the picture, only great blows flash and never twice in a second, a missing picture is named, parts drawn side by side are the whole. See docs/CURRENT/SYSTEM.md."""
import random
import cv2, numpy as np, pytest
from whatifs import paintmove as M

def pics(d, *names, w=640, h=360):
    for i, n in enumerate(names):
        g = np.zeros((h, w, 3), np.uint8); g[:] = (60 + 30 * i, 120, 200 - 30 * i); g[:h // 3] = (30, 20, 10); cv2.circle(g, (w // 2, h // 2), h // 4, (250, 250, 250), -1); cv2.imwrite(str(d / f"{n}.png"), g); cv2.imwrite(str(d / f"{n}_depth.png"), np.tile(np.linspace(0, 255, w).astype(np.uint8), (h, 1)))
def film(d, shots, **k): return M.Film(str(d), {"w": 320, "h": 180, "fps": 25, "end": shots[-1]["t1"], "shots": shots, **k})
CAM = [[0, .5, .5, 1.2, 0], [1, .5, .5, 1.4, 0]]

def test_the_camera_never_leaves_the_picture():
    rs = random.Random(3)
    for _ in range(400):
        s = {"cam": [[0, rs.random(), rs.random(), 1 + rs.random() * 1.6, rs.uniform(-9, 9)], [1, rs.random(), rs.random(), 1 + rs.random() * 1.6, rs.uniform(-9, 9), rs.choice(["snap", "back", "io"])]], "par": rs.choice([0, .05, .12]), "drift": .05, "hits": [[0, 1.0]], "rumble": [[0, 1, .9]]}
        v = M.view(s, rs.random(), rs.random(), 7, 16 / 9)
        for X, Y in ((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)):
            for d in (0.0, 1.0):
                x, y = M.where(v, X, Y * 9 / 16, d - .45); assert -1e-6 <= x <= 1 + 1e-6 and -1e-6 <= y <= 9 / 16 + 1e-6, (s, x, y)

def test_a_calm_camera_is_where_the_plan_says():
    v = M.view({"cam": [[0, .5, .5, 1.5, 0], [1, .6, .5, 1.5, 0, "lin"]], "par": 0}, 1.0, 1.0, 3, 16 / 9); assert abs(v["cx"] - .6) < 1e-6 and abs(v["z"] - 1.5) < 1e-6

def test_only_great_blows_flash_and_never_twice_in_a_second(tmp_path):
    pics(tmp_path, "a"); f = film(tmp_path, [{"pic": "a", "t0": 0, "t1": 4, "cam": CAM, "hits": [[.4, .2], [1.0, 1.0], [1.5, 1.0], [2.0, .9], [3.0, .5]]}]); assert sorted(f.flash) == [25, 50]
    a = [f.frame(n) for n in range(22, 30)]; assert a[3].min() == 0 and len(np.unique(a[3].reshape(-1, 3), axis=0)) == 2 and len(np.unique(a[2].reshape(-1, 3), axis=0)) > 3
    assert len(np.unique(f.frame(10).reshape(-1, 3), axis=0)) > 3, "a small blow shakes, it does not flash"

def test_the_first_frame_of_the_film_is_a_clean_picture(tmp_path):
    pics(tmp_path, "a"); f = film(tmp_path, [{"pic": "a", "t0": 0, "t1": 1, "cam": CAM, "hits": [[0, 1.0]], "flash": .9}]); g = film(tmp_path, [{"pic": "a", "t0": 0, "t1": 1, "cam": CAM}]); assert abs(f.frame(0).mean() - g.frame(0).mean()) < 6

def test_a_missing_picture_is_named_and_a_stage_clip_stands_in(tmp_path):
    pics(tmp_path, "a"); v = cv2.VideoWriter(str(tmp_path / "s.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 25, (320, 180)); [v.write(np.full((180, 320, 3), (0, 0, 250), np.uint8)) for _ in range(5)]; v.release()
    f = film(tmp_path, [{"pic": "a", "t0": 0, "t1": 1, "cam": CAM}, {"pic": "gone", "stage": "s.avi", "t0": 1, "t1": 2, "cam": CAM}, {"pic": "gone2", "t0": 2, "t1": 3, "cam": CAM}])
    assert f.frame(30)[90, 160, 2] > 200 and f.frame(49)[90, 160, 2] > 200; f.frame(60); assert f.lacks == {"gone2": 2.0}

def test_only_two_pictures_stay_in_memory(tmp_path):
    n = [f"p{i}" for i in range(6)]; pics(tmp_path, *n); f = film(tmp_path, [{"pic": x, "t0": i, "t1": i + 1, "cam": CAM} for i, x in enumerate(n)]); [f.frame(25 * i + 3) for i in range(6)]; assert len(f.C) == 2

def test_parts_drawn_side_by_side_are_the_whole_film(tmp_path):
    pics(tmp_path, "a", "b", "c"); sh = [{"pic": "a", "t0": 0, "t1": .99, "cam": CAM}, {"pic": "b", "t0": .99, "t1": 2.51, "cam": CAM, "hits": [[1.2, 1.0]]}, {"pic": "c", "t0": 2.51, "t1": 3.33, "cam": CAM}]; f = film(tmp_path, sh)
    p = [f.part(i, 4) for i in range(4)]; assert p[0][0] == 0 and p[-1][1] == round(3.33 * 25) and all(a[1] == b[0] for a, b in zip(p, p[1:])); assert np.array_equal(film(tmp_path, sh).frame(31), f.frame(31))

def test_words_lie_on_the_paper_and_fill_it(tmp_path):
    pics(tmp_path, "a"); q = [[.2, .2], [.6, .25], [.58, .7], [.22, .65]]; cam = [[0, .5, .5, 1, 0], [1, .5, .5, 1, 0]]
    f, g = [film(tmp_path, [{"pic": "a", "t0": 0, "t1": 1, "cam": cam, "par": 0}], font=M.any_font(), words=w).frame(3) for w in ({"a": [{"text": "NOBODY MOVES", "quad": q}]}, {})]
    d = np.abs(f.astype(int) - g).sum(2) > 60; ys, xs = np.where(d); assert .2 * 320 - 2 <= xs.min() and xs.max() <= .6 * 320 + 2 and .2 * 180 - 2 <= ys.min() and ys.max() <= .7 * 180 + 2; assert (xs.max() - xs.min() > .28 * 320 or ys.max() - ys.min() > .3 * 180) and d.mean() > .01      # a narrow letter face fills the height, a wide one the width

def test_effects_grow_with_the_picture(tmp_path):
    pics(tmp_path, "a", w=1280, h=720); r = []
    for w, h in ((320, 180), (640, 360)):
        s = [{"pic": "a", "t0": 0, "t1": 2, "cam": [[0, .5, .5, 1, 0], [1, .5, .5, 1, 0]], "par": 0, "at": [.5, .5]}]; k = dict(w=w, h=h); a = film(tmp_path, [dict(s[0], hits=[[.4, .1]])], **k).frame(13); b = film(tmp_path, s, **k).frame(13); r.append((np.abs(a.astype(int) - b).sum(2) > 40).mean())
    assert r[0] > .01 and abs(r[0] - r[1]) < .3 * r[0]


def test_a_view_without_a_picture_shows_its_ready_clip_and_the_film_says_what_it_did(tmp_path):
    pics(tmp_path, "a"); v = cv2.VideoWriter(str(tmp_path / "s.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 25, (320, 180)); [v.write(np.full((180, 320, 3), (0, 0, 250), np.uint8)) for _ in range(25)]; v.release()
    plan = {"w": 320, "h": 180, "fps": 25, "end": 3, "shots": [{"pic": "a", "t0": 0, "t1": 1, "cam": CAM}, {"pic": None, "stage": str(tmp_path / "s.avi"), "t0": 1, "t1": 2, "cam": CAM}, {"pic": None, "t0": 2, "t1": 3, "cam": CAM}]}; out = str(tmp_path / "o.mp4")
    r = M.film(str(tmp_path), plan, out); assert r["frames"] == [0, 75] and r["lacks"] == {"no picture at 2.0 s": 2.0} and r["code"] == 0
    c = cv2.VideoCapture(out); f = []
    while (g := c.read())[0]: f.append(g[1])
    assert len(f) == 75 and f[30][90, 160, 2] > 180 > 60 > f[30][90, 160, 0]; assert M.film(str(tmp_path), plan, out, (1, 3))["frames"] == [25, 50]


def test_the_depth_never_tears_a_thing_apart(tmp_path):
    """A hard edge in the depth under the strongest camera: from one screen pixel to the next the shift changes by 0.15 of a pixel at most, and there is still some shift."""
    pics(tmp_path, "a", w=1280, h=720); e = np.zeros((720, 1280), np.uint8); e[200:500, 500:800] = 255; cv2.imwrite(str(tmp_path / "a_depth.png"), e)
    f = M.Film(str(tmp_path), {"w": 1280, "h": 720, "fps": 25, "end": 2, "shots": [{"pic": "a", "t0": 0, "t1": 2, "par": .12, "drift": .05, "cam": [[0, .3, .4, 1.0, 0], [1, .7, .6, 1.9, 4, "lin"]]}]}); img, dep = f.pic("a"); most = 0
    for n in (0, 10, 25, 40, 49):
        v = M.view(f.shots[0], n / 50, n / 25, n, 16 / 9); a, b = f.maps(v, dep, 1280), M.where(v, f.X, f.Y, 0); k = 1280 * v["z"]
        for i in (0, 1):
            m = (a[i] - b[i]) * k; most = max(most, float(np.abs(m).max())); assert max(np.abs(np.diff(m, axis=0)).max(), np.abs(np.diff(m, axis=1)).max()) <= .1501, n
    assert most > 2
