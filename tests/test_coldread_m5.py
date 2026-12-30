"""JOB M5, a cold reader of the picture side (29 Dec 2026): ten faults seen in drawn frames, each held by one test. Offline: made-up fields only."""
import os
import cv2, numpy as np

from whatifs import core, paintband as PB, paintfilm as PF, paintlive as PL, paintseat as SE, paintshot as PS
from tests.test_paintfast_28dec import NOW, assets, modalworld      # noqa: F401  (the made-up world of the hired machine)


def _save(path, im):
    cv2.imwrite(str(path), im)
    return str(path)


def _flat(tmp_path, name, bgr, w, h):
    return _save(tmp_path / name, np.full((h, w, 3), bgr, np.uint8))


def _man(tmp_path, name="man.png"):
    """A figure with two legs on clear ground."""
    im = np.zeros((600, 300, 4), np.uint8)
    for a, b in (((130, 380), (110, 570)), ((170, 380), (190, 570))):
        cv2.line(im, a, b, (70, 90, 200, 255), 40)
    cv2.rectangle(im, (80, 200), (220, 390), (70, 90, 200, 255), -1)
    cv2.circle(im, (150, 125), 75, (150, 185, 235, 255), -1)
    return _save(tmp_path / name, im)


def _rgba(bgr, w=60, h=60):
    im = np.zeros((h, w, 4), np.uint8); im[:] = (*bgr, 255)
    return im


def _word():
    """A shouted word three times as wide as high: its first letter green, its last red."""
    im = np.zeros((100, 300, 4), np.uint8)
    im[10:90, 5:60] = (0, 255, 0, 255); im[10:90, 240:295] = (0, 0, 255, 255)
    return im


def _force(end, say=True, size=.3, go=(.2, 1.2), close=(200, 20, 200)):
    pics = {"front": _rgba((90, 90, 90)), "body": _rgba((0, 0, 220)), "close": _rgba(close), "word": _word()}
    return PS.force(pics["front"], [[.1, .6, size], [.5, .5, size], [.6, .5, size]], go=list(go), end=end, say=say, force="x", pics=pics, near=.5)


def _shot(place, force, w, h, secs=2.0, fps=60):
    P = PS.film([{"pic": place, "near": 0}, force], secs=secs, camera={"push": [1, 1]}, w=w, h=h, fps=fps)
    return P, PL.stage(P, "")


# 1
def test_a_picture_that_cannot_be_read_costs_the_shot_not_the_film(tmp_path):
    (tmp_path / "bad.png").write_bytes(b"not a picture")
    _man(tmp_path)
    script = {"painted": {"fields": {"yard": {"pic": "bad.png"}, "ana": {"pic": "man.png"}},
                          "sheets": [{"id": "a", "kind": "place", "ready": True, "fields": [{"name": "yard"}]},
                                     {"id": "b", "kind": "figure", "of": "ana", "ready": True, "fields": [{"name": "ana"}]}],
                          "shots": [{"n": 1, "secs": .2, "layers": [{"place": "yard"}], "camera": "push"}], "plans": []},
              "lines": [{"say": "one line", "who": "Ana"}]}
    plan = PS.film([PS.place("bad.png")], secs=.2, w=320, h=180, fps=10)
    seg = {"shot": 0, "from": 0, "frames": 2, "shot_from": 0, "fps": 10, "plan": plan}
    dest = str(tmp_path / "seg.mp4")
    assert PF._draw_with_fallback(seg, dest, str(tmp_path), script, None, None)      # the note; no exception
    c = cv2.VideoCapture(dest)
    assert (int(c.get(cv2.CAP_PROP_FRAME_WIDTH)), int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)), int(c.get(cv2.CAP_PROP_FRAME_COUNT))) == (320, 180, 2)      # the same shape as its neighbours, so the join holds
    c.release()


# 2
def test_the_shouted_word_is_whole_in_every_picture_shape(tmp_path):
    for end, w, h, size in (("at us", 480, 270, .3), ("at us", 270, 480, .3), ("hit", 270, 480, .6), ("stay", 270, 480, .6)):
        place = _flat(tmp_path, f"p{w}.png", (90, 90, 90), w, h)
        P, L = _shot(place, _force(end, size=size), w, h)
        f = PL.draw(P, L, 66).astype(int)      # 1.1 s: near the hit, the word at its largest
        green = (f[..., 1] > 200) & (f[..., 2] < 120) & (f[..., 0] < 160)
        red = (f[..., 2] > 200) & (f[..., 1] < 120) & (f[..., 0] < 160)
        assert green.sum() > 40 and red.sum() > 40, (end, w, h, int(green.sum()), int(red.sum()))


# 3
def test_the_hired_machine_is_not_asked_for_what_it_cannot_draw_as_we_do(modalworld):
    import json
    from whatifs import stagejob as SJ
    script = modalworld.script
    script["painted"]["plans"][0]["letters"] = [{"text": "RISE", "quad": [[.1, .1], [.9, .1], [.9, .3], [.1, .3]], "t0": 0, "t1": 1}]
    script["painted"]["plans"][1]["layers"].append({"pic": "small_man.png", "force": "x", "path": [[.1, .5, .3], [.9, .5, .3]], "go": [0, .8], "end": "stay", "say": False,
                                                    "pics": {"front": "small_man.png", "body": "small_back.png"}})
    (modalworld.tmp / "script.json").write_text(json.dumps(script))
    from whatifs import setfilm as SF
    SF._store(None, "script", str(modalworld.tmp), ["script.json"])
    r = SJ.cloud("SC1", NOW)
    assert modalworld.starts() == [] and r["failed"] == [0, 1] and not r["ok"]      # both are left to our own machines
    assert SJ.done("SC1", NOW) is False and modalworld.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]      # and they are asked for


def test_the_plain_segments_still_go_to_the_hired_machine(modalworld):
    import json
    from whatifs import setfilm as SF, stagejob as SJ
    modalworld.script["painted"]["plans"][1]["letters"] = [{"text": "RISE", "quad": [[.1, .1], [.9, .1], [.9, .3], [.1, .3]], "t0": 0, "t1": 1}]
    (modalworld.tmp / "script.json").write_text(json.dumps(modalworld.script))
    SF._store(None, "script", str(modalworld.tmp), ["script.json"])
    r = SJ.cloud("SC1", NOW)
    assert r["made"] == 1 and r["failed"] == [1] and modalworld.kept_segs() == ["pscene000"]
    assert SJ.done("SC1", NOW) is False and modalworld.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]


# 4
def test_the_ground_shadow_of_a_runner_stays_on_the_ground(tmp_path):
    man, place = _man(tmp_path), _flat(tmp_path, "yard.png", (200, 200, 200), 480, 270)
    for size in (.6, .85):      # a whole runner and a large one
        poses = [{"pic": man, "t": i / 11, "to": [.3, .85], "size": size, "foot": [.5, .95]} for i in range(4)]
        lay = {"near": .5, "seat": "ground", "poses": poses,
               "stride": {"fps": 11, "step": [.01, 0], "start": [.3, .85], "bob": [round(b * size, 6) for b in (0.0, 0.02, 0.008, -0.035)]}}
        P = PS.film([{"pic": place, "near": 0}, lay], secs=1.0, camera={"push": [1, 1]}, w=480, h=270, fps=30)
        L = PL.stage(P, "")
        assert L[1]._seat and L[1]._seat["kind"] == "ground", size
        ys = []
        for n in range(30):
            out = SE.before(np.full((270, 480, 3), 200, np.float32), L[1], P, n / 30, 480, 270, 1.0, [.5, .5], np.zeros(2))
            dark = 200 - out[..., 0]
            ys.append(float((dark * np.arange(270)[:, None]).sum() / dark.sum()))
        assert max(ys) - min(ys) < 1.5, (size, min(ys), max(ys))


# 5
def test_the_close_painting_opens_and_never_swaps_the_picture_in_one_frame(tmp_path):
    place = _flat(tmp_path, "p.png", (90, 90, 90), 480, 270)
    P, L = _shot(place, _force("at us", say=False), 480, 270)
    frames = [PL.draw(P, L, n).astype(np.int16) for n in range(44, 76)]      # the close painting comes at 0.87 s
    steps = [float((np.abs(b - a).max(2) > 40).mean()) for a, b in zip(frames, frames[1:])]
    assert max(steps) < .30, max(steps)
    last = frames[-1]
    assert float(((last[..., 0] > 100) & (last[..., 2] > 100) & (last[..., 1] < 90)).mean()) > .3      # and it is there at the end


# 6
def test_the_force_does_not_vanish_in_one_frame_when_it_hits(tmp_path):
    place = _flat(tmp_path, "p.png", (90, 90, 90), 480, 270)
    P, L = _shot(place, _force("hit", say=False), 480, 270)
    red = []
    for n in range(66, 96):
        f = PL.draw(P, L, n).astype(int)
        red.append(int(((f[..., 2] > 120) & (f[..., 1] < 70) & (f[..., 0] < 70)).sum()))
    at_hit = red[72 - 66]
    assert at_hit > 2000 and max(a - b for a, b in zip(red, red[1:])) < .4 * at_hit, red
    assert red[-1] < .1 * at_hit      # and it is gone soon after


# 7
def test_a_mirrored_figure_keeps_its_rim_on_the_side_of_the_light(tmp_path):
    man = _man(tmp_path)
    half = np.full((270, 480, 3), (40, 40, 50), np.uint8); half[:, 240:] = (220, 215, 200)
    place = _save(tmp_path / "half.png", half)
    for flip in (0, 1):
        pose = {"pic": man, "t": 0, "to": [.5, .85], "size": .6, **({"flip": 1} if flip else {})}
        P = PS.film([{"pic": place, "near": 0}, {"near": .5, "seat": "ground", "poses": [pose, dict(pose, t=5)]}], secs=1.0, camera={"push": [1, 1]}, w=480, h=270, fps=30)
        L = PL.stage(P, "")
        assert L[1]._seat_light["bright_side"] == "right"
        sub = L[1].P[0]["layer"]
        k = sub.h / 600.0
        rows = slice(int(220 * k), int(370 * k))      # the body, in the painting's own pixels
        lum, body = sub.rgb.mean(2)[rows, :], sub.a[rows, :] > .5
        xs = np.nonzero(body.any(axis=0))[0]
        rim = max(2, int(10 * k))
        left = lum[:, xs[0]:xs[0] + rim][body[:, xs[0]:xs[0] + rim]].mean()
        right = lum[:, xs[-1] - rim + 1:xs[-1] + 1][body[:, xs[-1] - rim + 1:xs[-1] + 1]].mean()
        lit_on_screen = left - right if flip else right - left      # flipped, the painting's left is the screen's right
        assert lit_on_screen > 3, (flip, left, right)


# 8
def test_the_force_pictures_of_a_drawn_shot_are_let_go(tmp_path):
    place = _flat(tmp_path, "p.png", (90, 90, 90), 160, 90)
    held = []
    for _ in range(5):
        P, L = _shot(place, _force("stay"), 160, 90, secs=1.0, fps=10)
        PL.draw(P, L, 8)
        held.append((len(PB.PICS), len(PB.CACHE)))
    assert held[-1] == held[0], held


# 9
def test_the_shouted_word_does_not_tremble(tmp_path):
    word = np.zeros((100, 120, 4), np.uint8); word[5:95, 5:115] = (255, 255, 255, 255)
    q = {"path": [[.3, .5, .12], [.5, .5, .12]], "go": [[0, 0], [.5, 1]], "no": word, "noon": [0, 20]}
    hs = []
    for n in range(60, 660):      # ten seconds after the word has landed
        f = PB.answer(np.zeros((360, 640, 3), np.float32), q, n / 60)
        hs.append(float((f[:, 320, 1] > 128).sum()))      # the word's height in pixels, through its middle
    turns, way, ref = 0, 0, hs[0]
    for h in hs[1:]:
        if way >= 0 and h < ref - 1.5: turns, way, ref = turns + (way > 0), -1, h
        elif way <= 0 and h > ref + 1.5: turns, way, ref = turns + (way < 0), 1, h
        elif (way > 0 and h > ref) or (way < 0 and h < ref): ref = h
    assert turns <= 20, turns      # back and forth at most once a second, over ten seconds


# 10
def test_the_foam_of_a_still_figure_stays_where_the_leg_is(tmp_path):
    man, place = _man(tmp_path), _flat(tmp_path, "sea.png", (130, 90, 40), 480, 270)
    P = PS.film([{"pic": place, "near": 0}, {"pic": man, "near": .5, "size": .2, "seat": "water"}], secs=4.0, camera={"push": [1, 1]}, w=480, h=270, fps=60)
    L = PL.stage(P, "")
    seat = L[1]._seat
    ws = dict(next(iter(seat["water"].values())))
    ws["legs"] = ws["legs"][:1]
    fn, _sub, _s = SE._layer_pt_fn(L[1], P, 0, 480, 270, .2, [.5, .5], np.zeros(2))
    card = np.zeros((60, 60, 4), np.float32); card[10:50, 10:50] = (255, 255, 255, 1)      # one still picture of the collar: only its placing is measured
    xs = []
    for n in range(240):
        t = n / 60
        seat["collars"][(0, id(ws))] = (int(t * 12), card)
        out = np.zeros((270, 480, 3), np.float32)
        SE._foam(out, seat, ws, fn, t, 480, 270, "back"); SE._foam(out, seat, ws, fn, t, 480, 270, "front")
        m = out[..., 0]
        xs.append(float((m * np.arange(480)[None, :]).sum() / m.sum()))
    step = float(np.abs(np.diff(xs)).max())
    assert step < .2 and max(xs) - min(xs) < .25, (step, min(xs), max(xs))      # rounded to whole pixels it jumped half a pixel, back and forth
