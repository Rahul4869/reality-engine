"""NOTHING A SHOT HANGS ON LIES UNDER THE APP'S OWN TEXT (25 Dec 2026, board L110): the order of a picture says where its thing stands, the camera keeps it clear, what still lies there is lifted for nothing, then told; no film is held for it.
Two of our own films stand here as they were seen: the thing of each shot, read off three of its pictures by eye. Fake mode, no keys, no money."""
import copy, inspect, json, math, os
import numpy as np
import pytest
from whatifs import core, models as M, storycam as CAM, storyclear as CLEAR, storylayer as LAY, storylife as LIFE, storypics as SP, storyplace as WORDS, storyready as R, storyrun as STR, storyshort as ST
from tests.test_story_pics import first
from tests.test_motion_25dec import FPS, _plan, scene, write

# shot: (what it is about, its seconds, [top, left, bottom, right] in thousandths at its first, middle and last look; None = not seen, the crown of whoever stands whole in it or None)
SHOES = {1: ("the orange sock", 4.0, [(470, 610, 620, 1000), (480, 500, 650, 900), (480, 550, 670, 980)], None), 2: ("the orange sock", 2.0, [(430, 0, 810, 680)] * 3, 0.22), 3: ("the boss's shoes", 1.8, [(630, 0, 820, 1000), (630, 0, 820, 1000), (630, 0, 890, 1000)], None),
         4: ("the boss's shoes", 2.4, [(580, 90, 760, 920), (700, 290, 880, 720), (830, 310, 1000, 720)], 0.05), 5: ("the coffee", 3.2, [(380, 90, 430, 230), (470, 180, 960, 480), (570, 50, 980, 430)], 0.10), 6: ("the orange sock in the bin", 2.6, [(620, 370, 860, 680), (540, 420, 860, 700), (530, 420, 860, 830)], 0.09),
         7: ("his face", 1.3, [(60, 0, 730, 1000)] * 3, 0.0), 8: ("the black boots", 1.1, [(370, 180, 620, 850)], None), 12: ("the orange sock", 1.2, [(860, 330, 970, 820)], 0.06), 13: ("the black boots", 3.2, [(640, 270, 840, 700)] * 3, None),
         14: ("the black boots", 2.8, [(780, 480, 870, 780), (770, 40, 930, 290), (930, 300, 1000, 700)], 0.15), 15: ("the two black boots", 1.6, [(780, 220, 940, 680)] * 3, 0.125), 17: ("the black boots", 2.1, [(850, 110, 1000, 780), (530, 210, 940, 780), (450, 30, 900, 750)], None)}
FLOAT = {1: ("the young man", 3.0, [(40, 20, 610, 550), (40, 20, 640, 560), (40, 20, 660, 560)], 0.04), 2: ("the spoon", 2.4, [(420, 450, 520, 900), (430, 450, 540, 900), (430, 450, 570, 900)], None), 3: ("the hem of his cardigan", 3.9, [(690, 0, 830, 1000), (720, 0, 860, 1000), (740, 0, 900, 1000)], 0.07),
         7: ("the white dog", 2.4, [(290, 540, 450, 950), (300, 540, 460, 970), (300, 540, 470, 1000)], None), 10: ("the father's slippers", 1.5, [None, None, (900, 590, 960, 850)], None), 12: ("the white cloth in his hand", 2.4, [(530, 100, 860, 850), (550, 80, 890, 870), (560, 60, 920, 900)], 0.105),
         14: ("the slippers", 1.6, [(450, 60, 560, 480), (450, 50, 570, 480), (450, 40, 590, 480)], None), 17: ("the grandmother", 2.2, [(0, 440, 130, 740), (80, 300, 430, 800), (90, 300, 430, 800)], None)}
BARE = [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}]

def on_sheet(i, b): x, y, w, h = CLEAR._cell(i); return [round(1000 * v, 1) for v in (y + b[0] / 1000 * h, x + b[1] / 1000 * w, y + b[2] / 1000 * h, x + b[3] / 1000 * w)]
def box(b): return b and [b[1] / 1000, b[0] / 1000, b[3] / 1000, b[2] / 1000]
def marks(film, k): _w, secs, bs, _c = film[k]; return [[round(secs * (u if len(bs) == 3 else 0.5), 3), box(b)] for u, b in zip((1 / 6, 1 / 2, 5 / 6), bs)]
def film(shots):
    """A plan of a film out of those shots, one after the other: what the lifts are read from."""
    t, rows = 0.0, []
    for k in shots: rows.append({"start": t, "end": t + shots[k][1], "thing": {"of": k, "what": shots[k][0], "at": marks(shots, k)}}); t += shots[k][1]
    return {"shots": rows}


# ------------------------------------------------------------------ what lies there
def test_the_covered_parts_of_a_short_and_of_a_wide_film():
    low, side, top, mid = [0.4, 0.82, 0.6, 0.95], [0.9, 0.55, 1.0, 0.7], [0.4, 0.0, 0.6, 0.09], [0.1, 0.2, 0.85, 0.79]
    assert [round(CLEAR.hidden(b, False), 2) for b in (low, side, top, mid)] == [1.0, 1.0, 1.0, 0.0] and [round(CLEAR.hidden(b, True), 2) for b in (low, side, top, mid)] == [pytest.approx(0.04, abs=0.01), 0.0, 0.0, 0.0]
    assert CLEAR.hidden([0.9, 0.2, 1.0, 0.45], False) == pytest.approx(0) and CLEAR.hidden([0.5, 0.3, 1.5, 0.4], True) == pytest.approx(0.5) and CLEAR.hidden([0.0, 0.95, 1.0, 1.0], True) == 1.0      # beside the upper half stands no button; what is outside the picture is not seen either
    assert (CLEAR.FREE[1] * 1920, CLEAR.FREE[3] * 1920, CLEAR.FREE[0] * 1080, CLEAR.FREE[2] * 1080) == (180, 1530, 60, 960)

@pytest.mark.parametrize("shots, covered, stays", [(SHOES, [4, 5, 12, 14, 15, 17], [4, 12]), (FLOAT, [3], [])])
def test_two_of_our_own_films_name_what_was_covered_and_what_no_lift_brings_out(shots, covered, stays, monkeypatch):
    pl = film(shots); ks = list(shots); clips = [str(k) for k in ks]; asked = []; monkeypatch.setattr(CLEAR, "_on_and_on", lambda *a: False)
    heads = lambda i: asked.append(ks[i - 1]) or [(0.4, c, 0.6, c + 0.05) for c in [shots[ks[i - 1]][3]] if c is not None]
    assert [ks[q["shot"] - 1] for q in CLEAR.lies(pl)] == covered and all(q["was"] == q["now"] > 33 for q in CLEAR.lies(pl))      # as they were made
    up = CLEAR.lifts(None, pl, clips, {}, heads); assert asked == covered and set(covered) - set(stays) <= {ks[i - 1] for i in up} <= set(covered)      # nobody's head is looked for in a shot whose thing is seen
    for i, u in up.items(): pl["shots"][i - 1]["cam"] = {"keys": [], "jolts": [], "up": u}; c = shots[ks[i - 1]][3]; assert 0 < u <= CLEAR.LIFT and (c is None or c - u >= CLEAR.TOP - 1e-6)
    now = CLEAR.lies(pl); assert [ks[q["shot"] - 1] for q in now if q["now"] > 33] == stays and [ks[q["shot"] - 1] for q in now] == covered and "in shot" in CLEAR.told(pl, now) and "NOT CHECKED" not in CLEAR.told(pl, now)

def test_nobody_is_lifted_out_of_the_picture():
    m = marks(SHOES, 15); assert CLEAR.lift(m, 1.6) > 0.1 and CLEAR.lift(m, 1.6, heads=[(0.4, 0.08, 0.6, 0.2)]) <= 0.06 and CLEAR.lift(m, 1.6, heads=[(0.0, 0.0, 1.0, 1.0)]) == 0.0      # the last: somebody is in it, and nobody knows where his head is
    assert CLEAR.lift(marks(SHOES, 2), 2.0) == 0.0 and CLEAR.lift([], 2.0) == 0.0 and CLEAR.at([], 1.0) is None and CLEAR.at(marks(FLOAT, 10), 0.1) is None and CLEAR.at(marks(FLOAT, 10), 1.4) == box((900, 590, 960, 850))

def test_a_lifted_picture_goes_up_and_its_floor_is_long_enough_and_soft():
    r = np.random.default_rng(1); f = np.repeat(np.repeat(r.integers(60, 200, (64, 36, 3)).astype(np.uint8), 10, 0), 10, 1); g = CLEAR.lifted(f, 0.1); h = f.shape[0]; d = round(0.1 * h); e = h - d - round(CLEAR.STRIP * h)
    assert CLEAR.lifted(f, 0.0) is f and g.shape == f.shape and np.abs(g[:e - 2].astype(int) - f[d:d + e - 2]).max() <= 1 and g[-d:].min() > 40 and np.abs(np.diff(g[-20:].astype(int), axis=1)).mean() < 0.3 * np.abs(np.diff(f[-20:].astype(int), axis=1)).mean()


# ------------------------------------------------------------------ the camera
def test_a_push_keeps_the_thing_clear_and_a_push_that_cannot_is_not_made():
    sock, face, to = box((430, 0, 810, 680)), (0.33, 0.22, 0.65, 0.48), (0.49, 0.40); was = CAM.aimed(to, [face], None, 1.24); got = CAM.aimed(to, [face], None, 1.24, sock)
    assert CLEAR.hidden(CLEAR.shown(sock, was)) > CLEAR.hidden(CLEAR.shown(sock, got)) and CLEAR.shown(sock, got)[3] <= CLEAR.FREE[3] + 0.001 and got["at"][1] > was["at"][1]
    low = [0.3, 0.70, 0.7, 0.86]; assert CAM.aimed((0.5, 0.3), [(0.4, 0.03, 0.6, 0.2)], None, 1.24, low) is None and CAM.aimed((0.5, 0.3), [(0.4, 0.03, 0.6, 0.2)], None, 1.24)      # his head holds the camera up there, and the thing would sink under the text
    big = [0.0, 0.06, 1.0, 0.70]; assert CAM.aimed((0.5, 0.4), [], None, 1.24, big)["zoom"] == CAM.aimed((0.5, 0.4), [], None, 1.24)["zoom"]      # a face that fills the picture never stands clear: the push stays
    way = lambda m: CAM.way([(1.0, "deed")], [(1.0, 5.0, (0.45, 0.2, 0.55, 0.3))], lambda a, b: [], 2.5, marks=m)[0][-1]; low = [[1.2, [0.4, 0.60, 0.6, 0.79]]]; assert CLEAR.hidden(CLEAR.shown(low[0][1], way([]))) > CLEAR.PART >= CLEAR.hidden(CLEAR.shown(low[0][1], way(low)))

def test_a_way_its_paper_gave_is_moved_only_where_the_thing_would_be_covered():
    keys = [{"t": 0.0, "at": [0.5, 0.36], "zoom": 1.4}, {"t": 2.0, "at": [0.5, 0.5], "zoom": 1.4}]; m = [[1.0, [0.4, 0.55, 0.6, 0.70]]]; new = CLEAR.steered(keys, m); assert new[1] == keys[1] and new[0]["at"][1] > 0.4 and CLEAR.under(m, 2.0, new) == 0.0 < CLEAR.under(m, 2.0, keys)
    assert CLEAR.steered(BARE, [[1.0, [0.4, 0.9, 0.6, 1.0]]]) == BARE and CLEAR.steered(keys, []) == keys


# ------------------------------------------------------------------ a whole film
@pytest.fixture
def desk(monkeypatch, tmp_path):
    """Three shots whose thing lies low: one a camera answers, one nothing calls a camera to, one that goes on in the picture of the second."""
    monkeypatch.setattr(LAY, "W", 180); monkeypatch.setattr(LAY, "H", 320); st = copy.deepcopy(first()); xs = ST.shots(st)
    for x in xs: x.update(figures=[], move=""); x.pop("layers", None); x.pop("stage", None)
    pl = _plan(st); n = len(xs); a, b = scene(3), scene(8); clips = [write(tmp_path / f"c{k}.mp4", [a if k == 1 else b if k in (2, 3) else scene(20 + k)] * (2 * FPS)) for k in range(1, n + 1)]; clips = [str(tmp_path / f"c{k}.mp4") for k in range(1, n + 1)]
    for s in pl["shots"]: s.update(end=s["start"] + 1.5, src="picture", type="still")
    seen = []; monkeypatch.setattr(CAM, "_faces", lambda *a: []); monkeypatch.setattr(CAM, "_crowns", lambda *a: seen.append(a[0]) or []); monkeypatch.setattr(CAM, "causes", lambda *a: {1: []}); monkeypatch.setattr(CAM, "moves", lambda c: [])
    def eye(_s, prompt, pics, episode=None):
        import re
        eye.asked.append((prompt, len(pics))); return {"shots": [{"shot": int(k), "thing": "the sock", "boxes": [on_sheet(i, eye.where.get(int(k), [300, 300, 600, 600])) for i in range(int(a) - 1, int(b or a))]} for a, b, k in re.findall(r"^Pictures? (\d+)(?: to (\d+))?: shot (\d+)", prompt, re.M)]}
    eye.asked, eye.where = [], {1: [800, 300, 900, 600], 2: [820, 300, 920, 600]}; monkeypatch.setattr(M, "ask_vision", eye); return st, pl, clips, eye, seen, tmp_path

def test_the_things_are_asked_for_once_named_in_the_storys_own_words_and_a_silent_look_is_said(desk, capsys):
    st, pl, clips, eye, _seen, wd = desk; n = len(clips); ST.shots(st)[1]["near"] = "his ORANGE sock"; CLEAR.where(st, pl, clips, str(wd), "S1"); said = "\n".join(p for p, _n in eye.asked)
    assert len(eye.asked) == math.ceil(n / CLEAR.AT_ONCE) and sum(k for _p, k in eye.asked) == math.ceil(n / 6) and "shot 2. Its thing: his ORANGE sock. The scene: " in said and all(f"shot {k}" in said for k in range(1, n + 1))      # a picture that stands is looked at once
    assert pl["shots"][0]["thing"]["at"] == [[0.75, pytest.approx([0.3, 0.8, 0.6, 0.9], abs=0.002)]] and pl["shots"][0]["thing"]["what"] == "the sock"; json.dumps(pl); k = len(eye.asked); CLEAR.where(st, pl, clips, str(wd), "S1"); assert len(eye.asked) == k
    for s in pl["shots"]: s.pop("thing")
    M.ask_vision = lambda *a, **q: None; capsys.readouterr(); CLEAR.where(st, pl, clips, str(wd), "S1"); assert "NOT CHECKED" in capsys.readouterr().out and not any("thing" in s for s in pl["shots"]) and "NOT CHECKED" in CLEAR.told(pl, []) and CLEAR.lies(pl) == []

def test_the_small_pictures_lie_on_sheets_and_a_box_is_read_back_into_its_own():
    r = np.random.default_rng(2); ims = [np.full((640, 360, 3), int(v), np.uint8) for v in r.integers(20, 200, 8)]; sheets = CLEAR._sheets(ims); assert len(sheets) == 2 and sheets[0].shape == sheets[1].shape
    for i, im in enumerate(ims):
        x, y, w, h = CLEAR._cell(i); s = sheets[i // 6]; a, b = s.shape[:2]; assert (s[round(y * a):round((y + h) * a), round(x * b):round((x + w) * b)] == im[0, 0, 0]).all() and s[round(y * a) - 20:round(y * a) - 4, round(x * b):round((x + w) * b)].min() < 60      # its number stands over it
        assert CLEAR._mine(i, on_sheet(i, [300, 200, 600, 700])) == pytest.approx([0.2, 0.3, 0.7, 0.6], abs=0.002) and CLEAR._mine(i, []) is None
    with pytest.raises(AssertionError): CLEAR._mine(4, on_sheet(1, [300, 200, 600, 700]))
    assert CLEAR._mine(1, [0, 300, 400, 700]) == pytest.approx([0.0, 0.0, 1.0, (0.4 - 28 / 1336) / (640 / 1336)], abs=0.002)      # what sticks out into the next picture is cut off

def test_a_box_that_lies_in_another_shots_picture_is_no_answer(desk, capsys):
    st, pl, clips, _eye, _seen, wd = desk; right = M.ask_vision
    M.ask_vision = lambda *a, **q: (r := right(*a, **q), r["shots"][1].update(boxes=r["shots"][0]["boxes"]))[0]; capsys.readouterr(); CLEAR.where(st, pl, clips, str(wd), "S1"); assert "the thing of the shots 2, " in capsys.readouterr().out and "thing" not in pl["shots"][1] and pl["shots"][0]["thing"]["at"]

def test_a_covered_thing_is_lifted_with_the_shot_that_goes_on_and_nobody_is_asked_twice(desk):
    st, pl, clips, eye, seen, wd = desk; CLEAR.where(st, pl, clips, str(wd), "S1"); shown = CAM.over(st, pl, clips, [], str(wd), "S1"); up = {k: s["cam"]["up"] for k, s in enumerate(pl["shots"], 1) if (s.get("cam") or {}).get("up")}
    assert set(up) == {1, 2, 3} and up[2] == up[3] > up[1] > 0 and [k for k, (a, b) in enumerate(zip(shown, clips), 1) if a != b] == [1, 2, 3] and {q["shot"] for q in CLEAR.lies(pl)} == {1, 2} and all(q["now"] == 0 for q in CLEAR.lies(pl))
    pic = lambda p: WORDS._frames(p, 0.5, 0.5, 1)[0].astype(int); a, b = pic(clips[1]), pic(shown[1]); d = round(up[2] * 640); assert np.abs(b[:400] - a[d:400 + d]).mean() < 0.4 * np.abs(b[:400] - a[:400]).mean()
    k = len(seen); assert CAM.over(st, pl, clips, [], str(wd), "S1") == shown and len(seen) == k and {i: s["cam"]["up"] for i, s in enumerate(pl["shots"], 1) if (s.get("cam") or {}).get("up")} == up      # only the film's sound was made anew

def test_a_lift_that_was_not_written_is_not_told_as_made(desk, monkeypatch):
    st, pl, clips, _eye, _seen, wd = desk; CLEAR.where(st, pl, clips, str(wd), "S1"); monkeypatch.setattr(CAM, "_write", lambda *a: 1 / 0); assert CAM.over(st, pl, clips, [], str(wd), "S1") == clips and [q["now"] > 33 for q in CLEAR.lies(pl)] == [True, True]

def test_where_nobody_knows_the_heads_nothing_is_lifted(desk, monkeypatch):
    st, pl, clips, _eye, _seen, wd = desk; CLEAR.where(st, pl, clips, str(wd), "S1"); monkeypatch.setattr(CAM, "_crowns", lambda *a: None); ST.shots(st)[0]["figures"] = ["YOU"]; CAM.over(st, pl, clips, [], str(wd), "S1"); assert not pl["shots"][0].get("cam", {}).get("up") and pl["shots"][1]["cam"]["up"]

def test_a_shot_with_life_in_it_is_lifted_too(desk):
    _st, _pl, clips, _eye, _seen, wd = desk; pic = lambda p: WORDS._frames(p, 0.5, 0.5, 1)[0].astype(int); a, b = pic(LIFE.made(clips[0], str(wd / "a.mp4"), 1.0, 1.0)), pic(LIFE.made(clips[0], str(wd / "b.mp4"), 1.0, 1.0, up=0.1)); assert np.abs(b[:400] - a[64:464]).mean() < 0.4 * np.abs(b[:400] - a[:400]).mean()
    assert 'hold[k], cam.get("up") or 0.0)' in inspect.getsource(LIFE.mended) and '.get("up") or 0.0)' in inspect.getsource(LIFE.mended).split("CAM.way(")[1].split("\n")[0]


# ------------------------------------------------------------------ the orders, the film's row, the money
def test_every_order_of_a_picture_says_where_its_thing_stands():
    st = copy.deepcopy(first()); k = ST.pictures(st)[1]; x = ST.shots(st)[k - 1]; x.pop("near", None); x.pop("part", None); plain = " ".join(R.said(st, k)[1]); x["near"] = "his ORANGE sock"; named = " ".join(R.said(st, k)[1])
    assert "What this scene is about lies whole between a tenth and four fifths of the height" in plain and "about, his ORANGE sock, lies whole between" in named and "the lowest fifth or at the right edge" in plain and "his ORANGE sock" not in SP.picture_words(st, k)      # a paid picture is known by picture_words

def test_the_film_looks_first_and_tells_last_and_is_never_held_for_it(monkeypatch):
    s = inspect.getsource(STR.film); assert s.index("CLEAR.where(") < s.index("CAM.over(") < s.index("CLEAR.lies(") < s.index("_assemble(") and '"covered": covered' in s
    rows = {}; monkeypatch.setattr(STR, "gate", lambda ep, stage, said: rows.update({r[0]: r[1:] for r in said}) or {"ok": False, "failed": [], "rows": []}); monkeypatch.setattr(STR, "seen", lambda *a: ("x", "")); monkeypatch.setattr(STR, "heard", lambda *a: ("x", ""))
    STR.judged({"covered": [{"shot": 4, "thing": "the shoes", "was": 60, "now": 57, "up": 0.0}]}, first(), {"timeline": {"units": []}}, {"shots": []}, {"script": ""}, "S1", ""); assert rows["story_clear"][0] == "" and "the shoes in shot 4 (57 per cent of it)" in rows["story_clear"][1]

def test_the_look_is_paid_out_of_what_the_films_own_looks_leave(desk, capsys):
    """A look on top of the plan would have taken a clip out of every story: test_price_24dec holds the plan where it was."""
    st, pl, clips, eye, _seen, wd = desk; plan = next(x["inr"] for x in STR.lines([], shots=pl["shots"]) if x["key"] == "story_looks"); n = len(clips); need = sum(CLEAR._price(k, k) for k in (CLEAR.AT_ONCE, n - CLEAR.AT_ONCE)); assert 0 < need < plan and CLEAR._left(pl, "S1") == pytest.approx(plan)
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": e, "item": "gemini", "provider": "gemini", "inr": v, "role": r} for e, v, r in (("S1", round(plan - need + 0.5, 2), SP.MARK + ":gem_flash"), ("S1", 900, "story_writer:x"), ("S2", 900, SP.MARK + ":gem_flash"))]); assert CLEAR._left(pl, "S1") == pytest.approx(need - 0.5, abs=0.02)
    CLEAR.where(st, pl, clips, str(wd), "S1"); assert "NOT CHECKED" in (out := capsys.readouterr().out) and "is used up" in out and len(eye.asked) == 1 and not any("thing" in s for s in pl["shots"][CLEAR.AT_ONCE:]) and all("thing" in s for s in pl["shots"][:CLEAR.AT_ONCE])
    for s in pl["shots"]: s.pop("thing", None)
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "S1", "item": "gemini", "provider": "gemini", "inr": need, "role": SP.MARK + ":gem_flash"}]); eye.asked.clear(); CLEAR.where(st, pl, clips, str(wd), "S1"); assert not eye.asked and CAM.over(st, pl, clips, [], str(wd), "S1") == clips      # nobody looked, nothing is lifted, the film goes on

def test_what_it_really_cost_is_written_beside_the_other_looks(desk):
    st, pl, clips, _eye, _seen, wd = desk; seen = []; right = M.ask_vision; M.ask_vision = lambda *a, **q: (seen.append(getattr(core.COST_MARK, "name", "")), right(*a, **q))[1]; CLEAR.where(st, pl, clips, str(wd), "S1"); assert set(seen) == {SP.MARK}
