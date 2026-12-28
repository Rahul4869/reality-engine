"""The six new painted camera words: their moves, rules, plan, mending and upright cut."""
import copy
import cv2, numpy as np, pytest

from whatifs import paintlive as PL, paintplan as PP, paintshot as PS, paintcut as PC


def _cam(word, **v):
    s = {"camera": word, "secs": 3, "layers": [{"alive": "a", "at": "centre"}], **v}
    return s, PP._make_cam(s, word, s["secs"], 0, s.get("hits"))


def test_punch_hit_and_rest():
    s, c = _cam("punch", hits=[{"t": 1.0, "what": "thud"}])
    z = lambda t: PL.cam_at(c, t)[2]
    assert z(.5) == pytest.approx(1.0) and z(1.0 + 2 / 60) == pytest.approx(1.08)
    assert z(1.18) == pytest.approx(.995) and z(1.35) == pytest.approx(1.0)
    assert z(2) == pytest.approx(1.0)
    with pytest.raises(ValueError): _cam("punch")


def test_follow_keeps_being_still_and_settles():
    s, c = _cam("follow", layers=[{"poses": ["a", "b"], "when": [0, 2], "at": ["left", "right"]}])
    pts = PP._follow_path(s, 3)
    for t in (.5, .75, 1.0, 1.4, 2.0):
        cx, cy, z, _ = PL.cam_at(c, t)
        sx, sy = PP._path_at(pts, t)
        assert abs((.5 + (sx - cx) * z) - .5) < .06
    assert any(abs(k[0] - 2.2) < 1e-6 for k in c["keys"])
    with pytest.raises(ValueError): _cam("follow")


def test_reveal_dive_rise_lean_moves():
    s, c = _cam("reveal", look_at=[.6, .4])
    assert PL.cam_at(c, 0)[:3] == pytest.approx((.6, .4, 1.5))
    assert PL.cam_at(c, .4)[2] == pytest.approx(1.5)
    assert PL.cam_at(c, 1.6)[2] == pytest.approx(1.0)
    with pytest.raises(ValueError): _cam("reveal")

    s, c = _cam("dive", look_at=[.6, .4])
    z = lambda t: PL.cam_at(c, t)[2]
    assert z(0) == pytest.approx(1.0) and z(1) - 1 < .45 * (z(2) - 1) and z(3) == pytest.approx(1.45)
    assert PL.cam_at(c, 3)[:2] == pytest.approx((.6, .4))
    with pytest.raises(ValueError): _cam("dive")

    s, c = _cam("rise")
    assert PL.cam_at(c, 0)[2] == pytest.approx(1.4) and PL.cam_at(c, 3)[1] < PL.cam_at(c, 0)[1]
    s, c = _cam("lean")
    assert PL.cam_at(c, 3)[3] == pytest.approx(3.0) and PL.cam_at(c, 3)[2] > PL.cam_at(c, 0)[2]


def test_view_faults_need_hit_traveller_look_and_face_rule():
    base = {"secs": 3, "layers": [{"alive": "a"}]}
    F = lambda v, words="": PP._view_faults(v, 1, {}, {}, {}, {}, {}, words=words)
    assert any("punch needs a hit" in f for f in F({**base, "camera": "punch"}))
    assert any("follow needs" in f for f in F({**base, "camera": "follow"}))
    assert any("reveal needs look_at" in f for f in F({**base, "camera": "reveal"}))
    assert any("dive needs look_at" in f for f in F({**base, "camera": "dive"}))
    face = {**base, "camera": "punch", "hits": [{"t": 1, "what": "x"}], "layers": [{"face": "f", "speaks": True}]}
    assert any("face speaking more than three words" in f for f in F(face, "one two three four"))
    assert not any("face speaking more than three words" in f for f in F(face, "one two"))


def test_film_faults_and_mending():
    shots = [{"n": i + 1, "secs": 5, "t0": i * 5, "t1": i * 5 + 5, "camera": "push", "hits": [], "layers": [{"alive": "a"}]} for i in range(10)]
    F = PP._camera_film_faults(PP._camera_views(shots, True))
    assert any("three camera words" in f for f in F) and any("no new camera word" in f for f in F)
    got, msgs = PP._mend_cameras(shots, by_time=True, say_by_n={})
    assert PP._camera_film_faults(PP._camera_views(got, True)) == []
    assert any("three alike" in m for m in msgs) and any("new word due" in m for m in msgs)
    bad = [{"n": 1, "secs": 3, "camera": "punch", "hits": [], "layers": [{"alive": "a"}]},
           {"n": 2, "secs": 3, "camera": "follow", "hits": [], "layers": [{"alive": "a"}]},
           {"n": 3, "secs": 3, "camera": "reveal", "hits": [], "layers": [{"alive": "a"}]}]
    got, msgs = PP._mend_cameras(bad, say_by_n={})
    assert [s["camera"] for s in got] == ["push", "slide", "pull"] and len(msgs) == 3
    spaced = [{"n": 1, "secs": 2, "camera": "punch", "hits": [{"t": .5, "what": "x"}], "layers": [{"alive": "a"}]},
              {"n": 2, "secs": 2, "camera": "punch", "hits": [{"t": .5, "what": "x"}], "layers": [{"alive": "a"}]}]
    got, msgs = PP._mend_cameras(spaced, say_by_n={})
    assert got[0]["camera"] == "punch" and got[1]["camera"] == "push"


def test_plans_and_paintshot_check_accept_new_cameras():
    cases = [("punch", {"hits": [{"t": .5, "what": "x"}]}), ("follow", {"layers": [{"thing": "a", "path": "across", "at": "centre"}]}),
             ("reveal", {"look_at": [.6, .4]}), ("dive", {"look_at": [.6, .4]}), ("rise", {}), ("lean", {})]
    for word, extra in cases:
        layers = extra.pop("layers", [{"piece": "sky"}])
        s = {"n": 1, "secs": 3, "camera": word, "layers": layers, **extra}
        files = {"a": {"pic": "a.png"}} if word == "follow" else {}
        p = PP.plan(s, files)
        assert PS.check(p, words="") is True and p["cam"]["word"] == word
    for bad in ({"keys": []}, {"keys": [[1, .5, .5, 1, 0, "lin"], [.5, .5, .5, 1, 0, "lin"]]}, {"look_at": [2, .5]}):
        with pytest.raises(ValueError): PS.check(PS.film([PS.piece("sky")], 3, camera=bad))


def test_upright_keeps_punch_lean_and_converts_others_to_push():
    for word in PP.NEW_CAMERAS:
        extra = ({"hits": [{"t": 1, "what": "x"}]} if word == "punch" else
                 {"look_at": [.4, .5]} if word in ("reveal", "dive", "rise", "lean") else
                 {"layers": [{"thing": "a", "path": "across", "at": "centre"}]})
        s, c = _cam(word, **extra)
        got = PC._cam({"cam": c}, s)
        if word in ("punch", "lean"):
            assert got.get("word") == word and got.get("keys")
            assert all(0 <= k[3] for k in got["keys"])
        else:
            assert "keys" not in got and "word" not in got and got["push"][0] >= .95 and got["push"][1] <= 1.12
            if "look_at" in extra: assert got.get("at") == [.4, .5]


def test_planner_has_rules_and_when_text():
    text = PP.shots_system([])
    for name in PP.NEW_CAMERAS: assert name in text
    for phrase in ("when something lands", "somebody runs, flies or falls across", "believe it is small", "go in with him", "how tall it is", "something is wrong", "every 40 s", "6 s"):
        assert phrase in text


def _lines_pic(path, w, h):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), (238, 238, 234)); d = ImageDraw.Draw(im); g = np.random.RandomState(4)
    for _ in range(220):
        x0, y0 = int(g.rand() * w), int(g.rand() * h); ln = int(12 + g.rand() * 70); a = g.rand() * 6.2832
        d.line([x0, y0, int(x0 + ln * np.cos(a)), int(y0 + ln * np.sin(a))], fill=(18, 18, 18), width=2)
    for _ in range(180):
        x, y = int(g.rand() * w), int(g.rand() * h)
        d.line([x, y, x + 1, y + 5], fill=(8, 8, 8), width=1); d.line([x + 3, y, x + 4, y + 5], fill=(8, 8, 8), width=1)
    im.save(path)


def test_reveal_zoom_is_drawn_finer(tmp_path):
    W, H = 640, 360
    _lines_pic(str(tmp_path / "thin.png"), W * 2, H * 2)
    cam = PP._make_cam({"look_at": [.5, .5]}, "reveal", 1.0)
    P = PS.film([PS.place("thin.png")], secs=1, w=W, h=H, fps=30, camera=cam)
    new = PL.draw(P, PL.stage(P, str(tmp_path)), 0)
    S = PS.film([PS.place("thin.png")], secs=1, w=W, h=H, fps=30, camera={"push": [1, 1]})
    base = PL.draw(S, PL.stage(S, str(tmp_path)), 0).astype(np.float32)
    cx, cy, cz, roll = PL.cam_at(cam, 0); cx, cy, cz = PL.cam_clamp(cx, cy, cz, roll, W, H)
    r = np.radians(roll); co, si = np.cos(r), np.sin(r); a, b, c, d = co / cz, si / cz, -si / cz, co / cz
    M = np.float32([[a, b, cx * W - (a * W / 2 + b * H / 2)], [c, d, cy * H - (c * W / 2 + d * H / 2)]])
    old = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)   # the old way: enlarge the finished frame
    lap = lambda im: cv2.Laplacian(cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    assert lap(new) >= 1.4 * lap(old), (lap(new), lap(old))


def _soft_pic(path, w, h):
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (w, h), (120, 100, 80)); d = ImageDraw.Draw(im)
    for i in range(36):
        x, y = (i * 137) % w, (i * 79) % h
        d.ellipse([x, y, x + w // 5, y + h // 3], fill=(70 + i * 5 % 120, 80 + i * 3 % 100, 90 + i * 7 % 100))
    im.filter(ImageFilter.GaussianBlur(4)).save(path)


def test_keyed_camera_at_rest_matches_the_still_camera(tmp_path):
    W, H = 320, 180
    _soft_pic(str(tmp_path / "soft.png"), W * 2, H * 2)
    cam = PP._make_cam({"look_at": [.4, .4]}, "reveal", 1.0)
    assert PL.cam_zf(cam) == pytest.approx(1.5)
    P = PS.film([PS.place("soft.png")], secs=1, w=W, h=H, fps=30, camera=cam)
    S = PS.film([PS.place("soft.png")], secs=1, w=W, h=H, fps=30, camera={"push": [1, 1]})
    a = PL.draw(P, PL.stage(P, str(tmp_path)), 30).astype(np.float32)
    b = PL.draw(S, PL.stage(S, str(tmp_path)), 30).astype(np.float32)
    assert np.abs(a - b).mean() < 1.0, np.abs(a - b).mean()


def test_no_edge_shows_at_the_max_zoom_of_each_word(tmp_path, monkeypatch):
    W, H = 160, 90
    _lines_pic(str(tmp_path / "thin.png"), W * 2, H * 2)
    cases = {"punch": {"hits": [{"t": .5, "what": "x"}]},
             "follow": {"layers": [{"poses": ["a", "b"], "when": [0, 2], "at": ["left", "right"]}]},
             "reveal": {"look_at": [.4, .5]}, "dive": {"look_at": [.4, .5]}, "rise": {}, "lean": {}}
    real = cv2.warpAffine; seen = []
    def spy(src, M, dsize, *a, **k):
        if tuple(dsize) == (W, H) and (k.get("flags", 0) & cv2.WARP_INVERSE_MAP): seen.append((src.shape[:2], np.asarray(M, float)))
        return real(src, M, dsize, *a, **k)
    monkeypatch.setattr(cv2, "warpAffine", spy)
    for word, extra in cases.items():
        s, c = _cam(word, **extra)
        P = PS.film([PS.place("thin.png")], secs=3, w=W, h=H, fps=6, camera=c)
        layers = PL.stage(P, str(tmp_path)); k = max(c["keys"], key=lambda q: q[3]); seen.clear()
        PL.draw(P, layers, int(round(k[0] * 6)))
        (sh, sw), M = seen[-1]
        assert sw >= int(round(W * PL.cam_zf(c))) and sh >= int(round(H * PL.cam_zf(c))), (word, sw, sh)
        pts = np.array([[0, 0, 1], [W - 1, 0, 1], [0, H - 1, 1], [W - 1, H - 1, 1]], float) @ M.T
        assert (pts[:, 0] >= -.01).all() and (pts[:, 0] <= sw - 1 + .01).all(), (word, pts[:, 0])
        assert (pts[:, 1] >= -.01).all() and (pts[:, 1] <= sh - 1 + .01).all(), (word, pts[:, 1])


def test_cameras_without_keys_are_unchanged(tmp_path):
    assert PL.cam_zf({"push": [1.02, 1.1], "slide": [.02, 0]}) == 1.0
    W, H = 160, 90
    im = np.zeros((H, W, 3), np.uint8)
    for y in range(H): im[y, :, :] = (y * 255 // max(1, H - 1), 80, 255 - y * 255 // max(1, H - 1))
    for x in range(0, W, 7): im[:, x, 1] = 255
    assert cv2.imwrite(str(tmp_path / "g.png"), im)
    P = PS.film([PS.place("g.png")], secs=1, w=W, h=H, fps=10, camera={"push": [1.02, 1.06], "slide": [.02, -.01]})
    got = PL.draw(P, PL.stage(P, str(tmp_path)), 5)
    import hashlib
    assert hashlib.sha256(got.tobytes()).hexdigest() == "8274b1a5f6a5ed1a5183327e622628fd65d6b7be121065e83397391b54b278b9"
