"""The three deeds film one had by hand-made code, as rules any film can order (1 January 2027): the thing the voice names is seen changing, a great thing leaves or comes, a force runs round somebody."""

import math

import numpy as np

from whatifs import greatdeeds as GD, ownfilm as OF, recipes as R, wholedraw as WD

A = 9 / 16
WORDS = [{"w": w, "t": t, "e": t + .3, "who": ""} for w, t in (("then", .4), ("it", 1.0), ("lifts", 2.0), ("around", 2.4), ("phone", 2.8), ("charged", 3.2), ("hundred", 4.2))]


def eye(**k):
    return {"id": "s1", "ok": True, "fault": "", "heads": [{"who": "A", "at": [.3, .5], "r": .06, "mouth": None}], "hands": [], "does": [], "hangs": [], "floats": [], "water": [], "lights": [], "recipe": "stare", "second": "towering", "land": "", "speaks": [], **k}


def plan(**k): return R.plan({"scene": "s1", "secs": 5.5, "tall": False, "words": WORDS}, eye(**k))


def view(z=1.0, x=.5, y=.5): return {"cx": x, "cy": y * A, "z": z, "r": 0, "gx": 0, "gy": 0, "gz": 0}


def seen(v, x, y): return (x - v["cx"]) * v["z"] * 640 + 320, (y * A - v["cy"]) * v["z"] * 640 + 180


def test_the_reader_is_asked_for_all_three_and_odd_answers_are_left_out():
    for k in ("great", "shows", "runs"): assert f"- {k}: " in R.ORDER and k in R.SCHEMA["properties"]["items"]["items"]["properties"]
    get = lambda **k: R._clean_item(eye(**k), {"scene": "s1"})
    assert "shows" not in get(shows={"what": "clock", "at": None, "how": "turn", "word": "then"}) and get(shows={"what": "his phone", "at": None, "how": "count", "word": "then"})["shows"]["at"] is None      # only a phone is drawn by ourselves
    assert "runs" not in get(runs={"who": "A", "of": "smoke", "how": "round", "word": "around"}) and "runs" not in get(runs={"who": "A", "of": "fire", "how": "along", "path": [[.1, .1]], "word": "around"})
    assert not {"shows", "runs", "great"} & set(get())


def test_a_great_thing_leaves_at_its_word_and_stays_gone():
    for goes in ("lifts", "falls", "sinks", "rises"):
        p = plan(great={"at": [.6, .15, .3, .2], "goes": goes, "word": "lifts"}); S = p["shots"]; assert all(s["leaves"]["goes"] == goes for s in S) and len({round(s["leaves"]["t0"] + s["at"], 2) for s in S}) == 1      # one clock for the whole scene
        f = S[0]["leaves"]; home = lambda t: abs(GD.where(f, t)[1]) < .01; before, after = home(0), home(f["t1"] + .1); assert (before, after) == ((True, False) if goes in ("lifts", "sinks") else (False, True))
    assert not any(s.get("leaves") for s in plan(great={"at": [.6, .15, .3, .2], "goes": "lifts", "word": "nowhere"})["shots"])


def picture():
    im = np.zeros((360, 640, 3), np.uint8); im[:] = (120, 60, 30); im[:, :, 0] = np.linspace(90, 150, 360)[:, None]
    import cv2
    cv2.ellipse(im, (400, 60), (130, 70), 0, 0, 360, (30, 160, 220), -1); cv2.circle(im, (190, 200), 38, (170, 200, 240), -1); return im


def test_the_ground_behind_it_is_filled_and_nobody_is_taken_along():
    im = picture(); great = {"at": [400 / 640, 60 / 360, 130 / 640, 70 / 360]}; P = GD.parted(im, great, [(190 / 640, 200 / 360, 38 / 640)]); assert P is not None
    ground, whose = P; assert whose[60, 400] > .95 and whose[200, 190] == 0 and abs(ground[60, 400].astype(int) - [100, 60, 30]).max() < 30 and (ground[170:230, 160:220] == im[170:230, 160:220]).all()
    rough = im.copy(); rough[:] = np.random.default_rng(3).integers(0, 255, im.shape, np.uint8); rough[20:100, 300:500] = (30, 160, 220); assert GD.parted(rough, great, []) is None      # a market behind it cannot be guessed


def test_a_force_runs_round_him_behind_and_before():
    p = plan(runs={"who": "A", "of": "lightning", "how": "round", "path": [], "word": "around"}); F = [(s["at"], f) for s in p["shots"] for f in s["fx"] if f["k"] == "run"]; assert F and len({round(a + f["t0"], 2) for a, f in F}) == 1
    at, f = F[0]; f = {**f, "t0": 0.0, "t1": 2.0}; P = GD.ways(f, 1.0); assert any(q[2] for q in P) and any(not q[2] for q in P) and GD.ways(f, 2.1) == [] and min(q[1] for q in GD.ways(f, 1.9)) < min(q[1] for q in GD.ways(f, .3))      # it climbs
    o = np.full((360, 640, 3), 40, np.uint8); got, light = GD.run(o.copy(), {**f, "at": [.5, .5, .06], "from": math.pi * 0}, view(), 1.0, seen, 640, A); assert (got > 120).any() and light.shape[:2] == (90, 160)
    path = GD.ways({"t0": 0, "t1": 1, "path": [[.1, .5], [.5, .3], [.9, .5]]}, .6); assert max(q[0] for q in path) > .6 and not any(q[2] for q in path)


def test_the_named_thing_changes_on_its_word():
    s = {"what": "phone", "at": None, "how": "count", "from": 0, "to": 100, "unit": "%", "word": "charged", "till": "hundred"}
    for at in (None, [.5, .6, .1, .2, 5]):
        p = plan(shows={**s, "at": at}); F = [(q["at"], f) for q in p["shots"] for f in q["fx"] if f["k"] == "gauge"]; assert F
        t, f = F[-1]; assert GD.value(f, 3.1 - t)[1] <= 3 and GD.value(f, 5.4 - t)[1] == 100 and 20 < GD.value(f, 3.7 - t)[1] < 95
    o = np.full((360, 640, 3), 40, np.uint8); f = {"how": "count", "from": 0, "to": 100, "unit": "%", "t0": 0, "t1": 1, "at": [.5, .5, .2, .5, 0], "col": [120, 255, 140]}
    a, b = (GD.gauge(o.copy(), f, view(), t, seen, A)[0].astype(int) for t in (0, 2)); assert abs(a - b).mean() > 4 and (b[:, :200] == 40).all() and b[180:300, 300:340, 1].mean() > 1.6 * a[180:300, 300:340, 1].mean()      # full and green, and only where the thing is
    turn = {**f, "how": "turn", "to": 1}; assert abs(GD.gauge(o.copy(), turn, view(), .3, seen, A)[0].astype(int) - GD.gauge(o.copy(), turn, view(), .6, seen, A)[0]).max() > 0


def test_where_it_happens_the_picture_shows_it():
    p = plan(shows={"what": "screen", "at": [.62, .55, .06, .12, 0], "how": "count", "from": 1, "to": 9, "unit": "", "word": "charged", "till": "hundred"}); s = [s for s in p["shots"] if s["at"] <= 3.6][-1]
    for k in (s["cam"][0], s["cam"][-1]): assert abs(.62 - k[1]) < .5 / k[3] and .06 * k[3] >= .09


def test_the_engine_draws_all_three_in_one_scene(tmp_path):
    import cv2
    cv2.imwrite(str(tmp_path / "a.png"), picture()); D = WD.Drawing(str(tmp_path), "a.png", [(190 / 640, 200 / 360, 38 / 640)], 320, 180, 12, str(tmp_path))
    p = R.plan({"scene": "s1", "secs": 5.5, "tall": False, "words": WORDS}, eye(heads=[{"who": "A", "at": [190 / 640, 200 / 360], "r": 38 / 640, "mouth": None}], great={"at": [400 / 640, 60 / 360, 130 / 640, 70 / 360], "goes": "lifts", "word": "then"}, runs={"who": "A", "of": "water", "how": "round", "path": [], "word": "around"}, shows={"what": "phone", "at": None, "how": "count", "word": "charged", "till": "hundred"}))
    S = p["shots"]
    for i, s in enumerate(S):
        n = round(((S[i + 1]["at"] if i + 1 < len(S) else 5.5) - s["at"]) * 12); assert D.frame(s, 0, n).shape == D.frame(s, n - 1, n).shape == (180, 320, 3)


def test_the_thing_a_sentence_turns_on_is_ordered_into_its_painting():
    from whatifs import flowplan as FP
    said = lambda t: [(w, i * .3) for i, w in enumerate(t.split())]
    got = FP.named_thing(said("It found your phone, and charged it to a hundred percent."), "He stands on the pier."); assert got[0] == "phone" and not got[2] and "screen" in got[1]
    assert FP.named_thing(said("The clock stopped at midnight."), "A tall clock over the square.")[2]
    for t in ("He took his phone.", "They watch ten birds.", "Nine men stood there."): assert FP.named_thing(said(t), "") is None, t      # named, but nothing on it changes; a watch that is no thing
    from pathlib import Path
    text = Path(FP.__file__).read_text(encoding="utf-8"); assert "named_thing(spoken, first)" in text
    for _said, how in FP.THINGS.values(): assert not any(w in how.split() for w in ("no", "not", "without", "number", "letters"))      # the painter paints whatever is named
