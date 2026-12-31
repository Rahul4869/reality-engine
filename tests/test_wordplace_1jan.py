"""1 Jan 2027: a loud word stands where the picture is empty, never on a face, never in the colour behind it. Offline, made pictures."""
import copy
import cv2, numpy as np, pytest
from whatifs import paintcut as PC, paintfilm as PF, paintlive as PL, wordplace as WP

W, H = 960, 540


def _sky(colour=(120, 60, 20)): return np.full((H, W, 3), colour, np.uint8)
def _head(im, x, y, r=.13, fill=(150, 200, 250)):
    c = (int(x * W), int(y * H)); q = int(r * H); cv2.circle(im, c, q, fill, -1); cv2.circle(im, c, q, (10, 10, 10), 4)
    for s in (-1, 1): cv2.ellipse(im, (c[0] + int(s * .35 * q), c[1]), (q // 8, q // 4), 0, 0, 360, (10, 10, 10), -1)
    return im
def _crowd(im, y0, y1, seed=1):
    g = np.random.default_rng(seed)
    for _ in range(500): p = (int(g.uniform(0, W)), int(g.uniform(y0, y1) * H)); cv2.circle(im, p, 9, tuple(int(v) for v in g.integers(0, 255, 3)), -1)
    return im
def _on(q, x, y, r):
    """Does the word's box touch the round face?"""
    a = W / H; return np.hypot((np.clip(x, q[0][0], q[1][0]) - x) * a, np.clip(y, q[0][1], q[2][1]) - y) < r


@pytest.mark.parametrize("x, y, r", [(.5, .3, .2), (.5, .5, .3), (.3, .35, .25), (.75, .3, .25)])
@pytest.mark.parametrize("word", ["NO", "SURRENDER"])
def test_it_never_lies_on_a_face(x, y, r, word):
    q, empty = WP.find([_head(_sky(), x, y, r)], word); assert not _on(q, x, y, r) and (empty or (r == .3 and len(word) > 4))      # seen by its colour; nine letters beside a face that fills the picture have only a rim left
    blue = _head(_sky(), x, y, r, fill=(170, 110, 40)); q, _e = WP.find([blue], word, faces=[[x, y, r]]); assert not _on(q, x, y, r)      # a sea god's face, named by the look


def test_large_in_an_empty_sky_smaller_in_a_strip_and_there_it_stands():
    size = lambda im: (lambda q: q[2][1] - q[0][1])(WP.find([im], "STOP")[0]); full = size(_sky()); strip = _crowd(_sky(), .30, 1.0); q, empty = WP.find([strip], "STOP"); assert full == pytest.approx(WP.SIZES[0]) and size(strip) < full and q[2][1] <= .36 and empty


def test_with_no_room_above_it_goes_low():
    im = _head(_crowd(_sky(), 0, .62), .5, .3, .3); q, _e = WP.find([im], "HOLD", faces=[[.5, .3, .3]]); assert q[0][1] >= .55 and q[2][1] <= .93 and not _on(q, .5, .3, .3)


def test_what_moves_into_the_place_later_counts_too():
    a, b = _head(_sky(), .15, .3), _head(_sky(), .8, .3); q, _e = WP.find([a, b], "SIT"); assert not _on(q, .15, .3, .13) and not _on(q, .8, .3, .13)


def test_never_the_colour_behind_it():
    blue, gold = [220, 110, 60], [63, 210, 255]; assert WP.ink(blue, _sky((150, 80, 30))) in ([255, 255, 255], gold) and WP.ink(gold, _sky((60, 200, 250))) == [255, 255, 255] and WP.ink(gold, _sky((70, 30, 20))) != [255, 255, 255]


def _plan(): return {"w": W, "h": H, "fps": 24, "secs": 2.0, "layers": [], "letters": [{"text": "NO", "quad": [[.22, .07], [.78, .07], [.78, .42], [.22, .42]], "free": True, "faces": [], "ink": [63, 210, 255], "by": "code", "t0": .5, "t1": 1.5}, {"text": "SHOP", "quad": [[.1, .8], [.2, .8], [.2, .9], [.1, .9]]}]}


def test_every_machine_finds_the_same_place_and_the_words_themselves_are_not_seen():
    im = _head(_sky(), .5, .25, .22); seen = []
    def draw(P): return lambda n: (seen.append((n, list(P["letters"]))), im)[1]
    a, b = _plan(), _plan(); WP.settle(a, draw(a)); WP.settle(b, draw(b)); assert a == b and "free" not in a["letters"][0] and a["letters"][1] == _plan()["letters"][1] and not _on(a["letters"][0]["quad"], .5, .25, .22) and all(12 <= n <= 36 and not l for n, l in seen)
    c = _plan(); c["letters"] = c["letters"][1:]; k = len(seen); WP.settle(c, draw(c)); assert len(seen) == k      # a plan without such a word draws nothing more


def test_a_drawn_scene_shows_it_beside_the_face(tmp_path, monkeypatch):
    """The whole road: a kept scene of an older film, its plan with the word at the old place, is drawn with the word in the free one."""
    cv2.imwrite(str(tmp_path / "g.png"), cv2.resize(_head(_sky(), .5, .25, .22), (1920, 1080))); plan = {"w": 1920, "h": 1080, "fps": 24, "secs": .5, "layers": [{"pic": "g.png", "at": [.5, .5], "w": 1.0}], "letters": [dict(_plan()["letters"][0], t0=0.0, t1=.5)]}
    from whatifs import finish as FIN
    monkeypatch.setattr(FIN, "on", lambda: False); out = str(tmp_path / "s.mp4"); PF._draw_segment({"plan": plan, "fps": 24, "frames": 12, "from": 0, "shot_from": 0, "to": 12}, out, str(tmp_path)); im = PL.Clip(out)[6]
    gold = (np.abs(im.astype(int) - [63, 210, 255]).sum(2) < 60); ys, xs = np.nonzero(gold); assert len(xs) > 5000 and not _on([[xs.min() / 1920, ys.min() / 1080], [xs.max() / 1920, 0], [0, ys.max() / 1080]], .5, .25, .2)


# ------------------------------------------------------------------ every face, and what is done where one is not known
def test_the_look_is_asked_for_every_face_with_eyes_and_the_film_keeps_them(tmp_path, monkeypatch):
    from whatifs import paintbuy as PB
    asked = []; files = [str(tmp_path / f"{i}.png") for i in range(2)]; [cv2.imwrite(f, _sky()) for f in files]
    monkeypatch.setattr(PB, "_ask", lambda look, system, prompt, images, ep: asked.append(prompt) or '{"ok": true, "fault": "", "faces": [[[0.2, 0.5]], [[0.5, 0.4]]], "eyes": [[[0.2, 0.5, 0.1], [0.7, 0.3, 0.35], ["x"]], []], "wrong": [false, false]}')
    sheet = {"id": "s", "kind": "move", "flow": "wide", "beings": ["Hero"], "fields": [{"name": "a", "pic": files[0]}, {"name": "b", "pic": files[1]}]}; ok, _f = PB._check_moment(files, sheet, None, "E"); assert ok
    assert "EVERY face" in asked[0] and "giants, gods, monsters and animals" in asked[0] and "eight at most" in asked[0] and sheet["fields"][0]["eyes"] == [[.2, .5, .1], [.7, .3, .35]] and "eyes" not in sheet["fields"][1]


def test_a_giant_the_look_did_not_name_sends_the_word_low_and_small(monkeypatch):
    from tests.test_powerword_1jan import _flow_film
    from whatifs import stagesound as SO
    s, v = _flow_film(); shots = s["painted"]["shots"]; shots[0]["flow"]["who"] = ["Hero", "Giant"]; s["painted"]["fields"].update({"f2": {"pic": "f2.png", "eyes": [[.2, .5, .1], [.7, .3, .35]]}}); shots[2]["flow"]["who"] = ["Hero", "Giant"]
    orders = [{"line": i, "t": 0, "t0": v["clock"]["words"][c["first"]]["t0"], "t1": v["clock"]["words"][c["last"]]["t1"], "word": (0, 0)} for i, c in enumerate(v["clock"]["lines"]) if i % 2]; monkeypatch.setattr(SO, "_power_orders", lambda script, clock: orders)
    free = {g["shot"]: q["free"] for g in PF.segments(s, v) for q in g["plan"].get("letters") or [] if q.get("by") == "code"}; assert free[0] == "low" and all(x is True for k, x in free.items() if k)      # one face known of two; where both are, or nobody is named, it is free
    q, _e = WP.find([_sky()], "STOP", [[.3, .3]], low=True); assert q[0][1] >= .64 and q[2][1] - q[0][1] <= .22 < WP.SIZES[0]
    P = _plan(); P["letters"][0]["free"] = "low"; WP.settle(P, lambda n: _sky()); assert P["letters"][0]["quad"][0][1] >= .64
