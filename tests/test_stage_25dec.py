"""The stage (whatifs/storystage.py): closed words read, every move obeys its law, a move and its sound fall on one frame, what numbers can mend is mended, garbage still gives a film. Rs 0, no network."""
import json, math, os, random
import cv2, numpy as np, pytest
from whatifs import storystage as G

W, H = 1080, 1920

@pytest.fixture(scope="module")
def cuts(tmp_path_factory):
    d = tmp_path_factory.mktemp("cuts"); out = {}
    def save(i, a): cv2.imwrite(str(d / f"{i}.png"), a); out[i] = str(d / f"{i}.png")
    man = np.zeros((400, 200, 4), np.uint8); cv2.ellipse(man, (100, 70), (60, 65), 0, 0, 360, (90, 150, 230, 255), -1); cv2.rectangle(man, (60, 130), (140, 395), (60, 120, 40, 255), -1); save("MAN", man)
    two = man.copy(); cv2.circle(two, (100, 95), 20, (0, 0, 0, 255), -1); save("MAN2", two)
    coin = np.zeros((120, 120, 4), np.uint8); cv2.circle(coin, (60, 60), 56, (30, 190, 250, 255), -1, cv2.LINE_AA); save("COIN", coin)
    box = np.zeros((200, 200, 4), np.uint8); box[5:195, 5:195] = (40, 60, 160, 255); save("BOX", box)
    cloth = np.zeros((200, 320, 4), np.uint8); cloth[5:195, 5:315] = (30, 10, 170, 255); save("QUILT", cloth)
    return out

BLUE = np.full((H, W, 3), (200, 120, 60), np.uint8)
MAN = {"id": "MAN", "who": "HIM", "what": "a man", "on": "floor", "x": .5, "y": .9, "tall": .6}
COIN = {"id": "COIN", "what": "one coin", "on": "air", "x": .2, "y": .6, "tall": .08}
BOX = {"id": "BOX", "what": "a crate", "on": "floor", "x": .3, "y": .9, "tall": .2}
QUILT = {"id": "QUILT", "what": "a red blanket", "on": "air", "x": .5, "y": .7, "tall": .3}
WORD = {"id": "WORD", "letters": "HELLO", "x": .5, "y": .2, "tall": .08}
BOXES = {"MAN": {"nose": [.45, .2, .1, .05], "right_hand": [.6, .5, .1, .05]}}

def shot(cuts, pieces, do, planned=3.0, secs=3.0, twins=(), boxes=BOXES):
    st, notes = G.read({"pieces": list(pieces), "twins": list(twins), "do": do}); assert not notes, notes
    return G._Shot(st, cuts, boxes, planned, secs)
def hit(sh, i=0): return [m for x in sh.order for m in x.moves][i].hit
def pose(sh, i, t): return sh.pose(sh.ps[i], t)
def near(a, b, by=2.0): return abs(a - b) <= by


# ---- the words
def test_the_words_are_printed_from_the_table(monkeypatch):
    text = G.words()
    assert all(f"- {n}: {m.say}." in text and m.starts in text and m.passes in text and m.ends in text for n, m in G.MOVES.items())
    monkeypatch.setitem(G.MOVES, "melts", G._law("ZZ", "a", "b", "c", 1.0, 1.0, {})); assert "- melts: ZZ. Starts: a. Then: b. Ends: c. It takes 1 s." in G.words()

def test_every_word_has_its_drawing_and_a_sound_of_the_list():
    from whatifs import storysound
    assert all(callable(m.how) for m in G.MOVES.values())
    names = set(storysound.placed()); assert not {s for m in G.MOVES.values() for s in m.sound.values()} - names

def test_read_drops_what_it_does_not_know_and_says_so():
    st, notes = G.read({"pieces": [MAN, dict(COIN, on="the moon"), {"what": "no name"}, MAN], "twins": [{"id": "X", "of": "NOBODY"}],
                        "do": [{"who": "MAN", "do": "teleports", "at": 1}, {"who": "GHOST", "do": "hops"}, {"who": "man", "do": "Enters from left", "at": "0.5"}, "hop", None]}, "shot 4")
    assert [p["id"] for p in st["pieces"]] == ["MAN", "COIN"] and st["twins"] == []
    assert st["do"] == [{"who": "MAN", "do": "comes", "at": .5, "from": "left"}]
    assert len(notes) == 6 and all(n.startswith("shot 4: ") for n in notes)

def test_read_twice_is_the_same_and_keeps_what_the_drawer_needs():
    raw = {"pieces": [dict(MAN, who="YOU+DAD", eyes="shut", mouth="open", hands="in his lap", feet="bare"), {"id": "COIN", "what": "one coin", "on": "MAN right hand"}, dict(WORD, keys=[{"t": 1, "x": .4}, {"t": 0, "show": False}, {"z": 1}])],
           "twins": [{"id": "MAN2", "of": "MAN", "only": "awake", "eyes": "wide open"}], "do": [{"who": "MAN", "do": "becomes", "to": "MAN2", "at": 1}, {"who": "COIN", "do": "flies", "to": "MAN nose"}]}
    st, _n = G.read(raw); again, notes = G.read(json.loads(json.dumps(st))); assert again == st and not notes
    m = st["pieces"][0]; assert (m["who"], m["eyes"], m["mouth"], m["hands"], m["feet"]) == ("YOU+DAD", "shut", "open", "in his lap", "bare") and st["twins"][0]["eyes"] == "wide open"
    assert st["pieces"][2]["keys"] == [{"t": 0.0, "show": False}, {"t": 1.0, "x": .4}]

def test_the_limits():
    st, notes = G.read({"pieces": [dict(BOX, id=f"B{i}") for i in range(6)] + [dict(WORD, letters="ABCDEFGHIJKLMNOP"), dict(WORD, id="W2", letters="HI")], "do": []})
    assert [p["id"] for p in st["pieces"]] == ["B0", "B1", "B2", "B3", "WORD", "W2"] and len(st["pieces"][4]["letters"]) == G.LETTERS and len(notes) == 3
    st, notes = G.read({"pieces": [dict(MAN, keys=[{"t": i / 10, "x": .5} for i in range(20)])]}); assert len(st["pieces"][0]["keys"]) == G.KEYS and notes
    st, notes = G.read({"pieces": [dict(BOX, id="A", on="B"), dict(BOX, id="B", on="A")]}); assert notes and "air" in [p["on"] for p in st["pieces"]]


# ---- each move starts, passes and ends where its law says
def test_comes(cuts):
    for side, sign in (("left", 1), ("right", -1)):
        sh = shot(cuts, [MAN], [{"who": "MAN", "do": "comes", "from": side, "at": .5}]); h = hit(sh)
        assert not pose(sh, "MAN", .45).show; s = pose(sh, "MAN", .5001); assert s.x < 0 if sign > 0 else s.x > W
        assert max(sign * (pose(sh, "MAN", h + i / 60).x - W / 2) for i in range(-10, 20)) > 12 and near(pose(sh, "MAN", 2.8).x, W / 2)
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "comes", "from": "far", "at": .2}]); assert pose(sh, "MAN", .2001).h < .2 * .6 * H and near(pose(sh, "MAN", 2.5).h, .6 * H, 6)

def test_comes_up_from_behind_what_it_stands_on(cuts):
    sh = shot(cuts, [dict(BOX, y=.8), dict(MAN, on="BOX", x=.3, y=.69, tall=.2)], [{"who": "MAN", "do": "comes", "from": "below", "at": .2}]); s = pose(sh, "MAN", .22); assert near(s.clip, .69 * H, 12) and s.y > s.clip + .1 * H
    low = G.stills({"pieces": [dict(BOX, y=.8), dict(MAN, on="BOX", x=.3, y=.69, tall=.2)], "do": [{"who": "MAN", "do": "comes", "from": "below", "at": .2}]}, {**cuts, "BOX": ""}, {}, BLUE, 3, 3, [.27])[0]; assert np.abs(low[int(.74 * H):].astype(int) - BLUE[int(.74 * H):]).max() < 6

def test_goes(cuts):
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "goes", "to": "right", "at": 1}]); assert near(pose(sh, "MAN", .9).x, W / 2); assert min(pose(sh, "MAN", 1 + i / 60).x for i in range(20)) < W / 2 - 15; assert not pose(sh, "MAN", 1.6).show
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "goes", "to": [.2, .9], "at": 1}]); s = pose(sh, "MAN", 2.8); assert s.show and near(s.x, .2 * W, 3)

def test_flies_in_an_arc_sits_and_is_carried(cuts):
    sh = shot(cuts, [dict(MAN, x=.6), COIN], [{"who": "COIN", "do": "flies", "to": "MAN nose", "at": .5}, {"who": "MAN", "do": "goes", "to": "right", "at": 1.6}]); h = hit(sh, 1); a = pose(sh, "COIN", .5)
    goal = sh._to(("piece", sh.ps["MAN"], "nose"), sh.ps["COIN"], h); s = pose(sh, "COIN", h); assert near(a.x, .2 * W, 1) and near(s.x, goal[0], 4) and s.y < goal[1] and s.stuck is sh.ps["MAN"]
    mid = pose(sh, "COIN", (.5 + h) / 2); assert mid.y < (a.y + s.y) / 2 - 20
    s = pose(sh, "COIN", 2.1); assert s.show and s.x > .85 * W and not pose(sh, "COIN", 2.3).show and sh.ps["MAN"].kicks

def test_flies_to_the_lens(cuts):
    sh = shot(cuts, [COIN], [{"who": "COIN", "do": "flies", "to": "lens", "at": .5}]); h = hit(sh); assert pose(sh, "COIN", h - .02).h > 4 * .08 * H and not pose(sh, "COIN", h + .01).show

def test_drops(cuts):
    sh = shot(cuts, [BOX], [{"who": "BOX", "do": "drops", "at": .5}]); h = hit(sh); assert not pose(sh, "BOX", .4).show and pose(sh, "BOX", .51).y < 0
    s = pose(sh, "BOX", h); assert near(s.y, .9 * H, 1) and s.sy < .92 and s.sx > 1.05; assert .9 * H - pose(sh, "BOX", h + .1).y > 8 and near(pose(sh, "BOX", 2.9).y, .9 * H, 1); assert any(k[0] == "dust" and k[1] == h for k in sh.fx)

def test_many_drop_and_lie(cuts):
    st = {"pieces": [dict(COIN, on="floor", x=.5, y=.9)], "do": [{"who": "COIN", "do": "drops", "n": 20, "at": .1}]}; a, b = G.stills(st, cuts, {}, BLUE, 3, 3, [0, 2.9]); gold = lambda im: (im[..., 2] > im[..., 0].astype(int) + 60); assert not gold(a).any()
    x = np.nonzero(gold(b).any(0))[0]; y = np.nonzero(gold(b).any(1))[0]; assert x.max() - x.min() > .7 * W and y.min() > .8 * H

def test_leans_and_nods(cuts):
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "leans", "to": "right", "by": 12, "at": .5}]); v = [pose(sh, "MAN", .5 + i / 60).bend for i in range(140)]; assert min(v[:15]) < -2.5 and max(v) > 14 and near(v[-1], 12, 1.2)
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "nods", "at": .5}]); v = [pose(sh, "MAN", .5 + i / 60).nod for i in range(60)]; top = [i for i in range(1, 59) if v[i] > max(v[i - 1], v[i + 1]) and v[i] > .5]; assert len(top) == 2 and v[top[0]] > v[top[1]] and abs(v[-1]) < .05

def test_hops(cuts):
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "hops", "n": 3, "at": .5}]); y = [.9 * H - pose(sh, "MAN", .5 + i / 120).y for i in range(180)]; ups = [i for i in range(1, 179) if y[i] >= y[i - 1] and y[i] > y[i + 1] and y[i] > 30]; assert len(ups) == 3 and near(y[-1], 0, 1); assert min(pose(sh, "MAN", .5 + i / 120).sy for i in range(12)) < .92

def test_shakes(cuts):
    sh = shot(cuts, [BOX], [{"who": "BOX", "do": "shakes", "secs": 1.0, "at": .5}]); d = lambda a, b: max(abs(pose(sh, "BOX", a + i / 60).x - .3 * W) for i in range(int((b - a) * 60))); assert d(.5, .8) > 3 and d(1.2, 1.45) < d(.5, .8) and d(1.55, 2) < 1e-6 and d(0, .45) < 1e-6

def test_becomes_on_one_frame_without_moving(cuts):
    sh = shot(cuts, [MAN], [{"who": "MAN", "do": "becomes", "to": "MAN2", "at": 1.01}], 3.0, 2.6, [{"id": "MAN2", "of": "MAN"}]); h = hit(sh); k = round(h * 30); assert pose(sh, "MAN", (k - 1) / 30 + 1e-5).img == "MAN" and pose(sh, "MAN", k / 30 + 1e-5).img == "MAN2"
    a, b = sh.ps["MAN"].imgs["MAN"], sh.ps["MAN"].imgs["MAN2"]; assert (a.cx, a.by, a.hs) == (b.cx, b.by, b.hs)

def test_blows(cuts):
    sh = shot(cuts, [MAN, COIN], [{"who": "MAN", "do": "blows", "from": "nose", "holds": "COIN", "at": .2, "secs": 1.0, "tall": .2}, {"who": "COIN", "do": "flies", "to": [.8, .3], "at": 1.2}]); sh.picture(BLUE.copy(), 0); m = sh.bub[0]; r = [sh.blow(m, .2 + i / 10)[2] for i in range(10)]
    assert r[0] < 25 and r[-1] > .08 * H and r[3] < r[6] < r[9]; assert not pose(sh, "COIN", 1.1).show; s, b = pose(sh, "COIN", m.hit + .001), sh.blow(m, m.hit - 1e-4); assert s.show and near(s.x, b[0], 20) and near(s.y, b[1], 25); s = pose(sh, "COIN", 2.5); assert near(s.x, .8 * W, 8)

def test_bursts_leaves_nothing_or_the_first_one(cuts):
    sh = shot(cuts, [BOX, COIN], [{"who": "BOX", "do": "bursts", "n": 12, "at": .5}]); assert pose(sh, "BOX", .52).show and not pose(sh, "BOX", .6).show
    sh = shot(cuts, [BOX, COIN], [{"who": "BOX", "do": "bursts", "with": "COIN", "n": 12, "at": .5}]); assert pose(sh, "BOX", 2).show
    a, b = G.stills({"pieces": [BOX], "do": [{"who": "BOX", "do": "bursts", "n": 12, "at": .5}]}, cuts, {}, BLUE, 3.5, 3.5, [.7, 3.4]); assert (a != BLUE).any() and np.abs(b.astype(int) - BLUE).max() < 3

def test_drains_until_nothing_is_left(cuts):
    st = {"pieces": [COIN], "do": [{"who": "COIN", "do": "drains", "to": [.5, .5], "n": 60, "at": .2, "secs": 1.6}]}; a, b, c = G.stills(st, cuts, {}, BLUE, 2.5, 2.5, [0, 1.1, 2.4]); far = lambda im: (np.abs(im.astype(int) - BLUE).max(2) > 30).mean(); assert far(a) > .2 and .02 < far(b) < far(a) + .1 and far(c) == 0

def test_letters_are_sucked_in_one_after_the_other(cuts):
    st = {"pieces": [MAN, WORD], "do": [{"who": "WORD", "do": "drains", "to": "MAN nose", "at": .5, "secs": 1.0}]}; P = G.stills(st, cuts, BOXES, BLUE, 2.5, 2.5, [.3, 1.0, 2.0]); top = [np.abs(p[int(.12 * H):int(.27 * H)].astype(int) - BLUE[0, 0]).max(2) > 60 for p in P]; side = lambda m: (m[:, :W // 2].sum(), m[:, W // 2:].sum())
    assert min(side(top[0])) > 5000 and side(top[1])[0] < .5 * side(top[1])[1] and top[2].sum() < .1 * top[0].sum()

def test_covers_the_whole_picture_and_opens_covered(cuts):
    for p in (QUILT, COIN):
        st = {"pieces": [p], "do": [{"who": p["id"], "do": "covers", "at": 1.0, "secs": .5}]}; a, b = G.stills(st, cuts, {}, BLUE, 1.5, 1.5, [.5, 1.49]); free = lambda im: (np.abs(im.astype(int) - BLUE).max(2) < 12).mean(); assert free(a) > .5 and free(b) < .001
        st["do"][0].update({"from": "lens", "at": 0}); a, b = G.stills(st, cuts, {}, BLUE, 2.5, 2.5, [0, 2.4]); assert free(a) < .001 and free(b) > .95


def test_two_that_fly_to_one_another(cuts):
    sh = shot(cuts, [BOX, COIN], [{"who": "COIN", "do": "flies", "to": "BOX", "at": .5}, {"who": "BOX", "do": "flies", "to": "COIN", "at": .5}]); assert near(pose(sh, "COIN", 2.5).y, .7 * H, 60) and pose(sh, "BOX", 2.5).show


# ---- where things are
def test_a_held_thing_sits_in_the_box_of_the_hand_in_both_spellings(cuts):
    for name in ("right_hand", "right hand"):
        sh = shot(cuts, [MAN, {"id": "COIN", "what": "one coin", "on": "MAN right hand", "x": .1, "y": .1, "tall": .05}], [], boxes={"MAN": {name: [.6, .5, .1, .05]}}); s = pose(sh, "COIN", 0.0); im = cv2.imread(cuts["MAN"], -1); y, x = np.where(im[..., 3] > 128); k = .6 * H / (y.max() + 1 - y.min())
        assert near(s.x, W / 2 + (.65 * 200 - (x.min() + x.max() + 1) / 2) * k, 12) and near(s.y, .9 * H - (y.max() + 1 - .525 * 400) * k, 12)

def test_what_stands_on_another_goes_with_it(cuts):
    sh = shot(cuts, [BOX, dict(COIN, on="BOX", x=.3, y=.7)], [{"who": "BOX", "do": "goes", "to": [.8, .9], "at": .5}]); assert near(pose(sh, "COIN", 2.8).x, .8 * W, 6)

def test_keys(cuts):
    sh = shot(cuts, [dict(BOX, keys=[{"t": 1, "x": .3}, {"t": 2, "x": .7, "tall": .4, "turn": 90}, {"t": 2.5, "show": False}])], [], 3, 6); assert near(pose(sh, "BOX", 1.9).x, .3 * W) and .35 * W < pose(sh, "BOX", 3).x < .65 * W
    s = pose(sh, "BOX", 4.1); assert near(s.x, .7 * W) and near(s.h, .4 * H) and near(s.turn, 90) and s.show and not pose(sh, "BOX", 5.1).show

def test_letters_stand_apart_and_inside_the_picture(cuts):
    sh = shot(cuts, [dict(WORD, letters="ABCDEFGHIJKL", tall=.3)], []); x = [sh.pose(sh.ps["WORD"], 0, k).x for k in range(12)]; assert x == sorted(x) and x[0] > 0 and x[-1] < W and min(b - a for a, b in zip(x, x[1:])) > 15
    sh = shot(cuts, [WORD], [{"who": "WORD", "do": "drops", "at": .2}]); assert len({round(sh.pose(sh.ps["WORD"], .5, k).y) for k in range(5)}) == 5


# ---- a move and its sound on one frame, whatever the voice did to the shot
@pytest.mark.parametrize("planned,secs", [(3.0, 3.0), (3.0, 2.37), (2.4, 4.1), (1.2, .9)])
def test_a_move_and_its_sound_fall_on_one_frame(cuts, planned, secs):
    do = [{"who": "MAN", "do": "comes", "from": "left", "at": 0}, {"who": "COIN", "do": "flies", "to": "MAN nose", "at": .5}, {"who": "MAN", "do": "becomes", "to": "MAN2", "at": 1.31, "sound": "stop_bell"}, {"who": "BOX", "do": "drops", "at": 2.9}]
    st, _n = G.read({"pieces": [MAN, COIN, BOX], "twins": [{"id": "MAN2", "of": "MAN"}], "do": do}); sh = G._Shot(st, cuts, BOXES, planned, secs); hits = sorted(m.hit for x in sh.order for m in x.moves); snd = G.sounds(st, planned)
    assert all(abs(h * 30 - round(h * 30)) < 1e-6 and 0 <= h < secs for h in hits); assert {"at", "sound"} == set(snd[0]) and all(any(round(s["at"] * secs / planned * 30) == round(h * 30) for h in hits) for s in snd)

def test_the_paper_s_own_sound_is_not_doubled():
    st, _n = G.read({"pieces": [BOX], "do": [{"who": "BOX", "do": "drops", "at": 1.0}]}); h = G.sounds(st, 3)[0]["at"]; assert abs(h - 1.34) < 1e-6 and G.sounds(st, 3, [h + .14]) == [] and len(G.sounds(st, 3, [h + .2])) == 1


# ---- what numbers can mend
BASE = {"pieces": [MAN, BOX, COIN], "twins": [{"id": "MAN2", "of": "MAN"}], "do": [{"who": "BOX", "do": "shakes", "at": .5, "secs": 2.0}, {"who": "COIN", "do": "flies", "to": "MAN nose", "at": 2.6}]}
def mended(kind, piece="BOX", base=None, **f):
    raw = json.loads(json.dumps(base or BASE)); was = json.dumps(raw); st, notes = G.mend(raw, [dict({"shot": 3, "piece": piece, "kind": kind, "second": 1.0, "say": ""}, **f)]); assert json.dumps(raw) == was and notes; return {p["id"]: p for p in st["pieces"]}, st, notes[0]

def test_mend_each_kind():
    p, _s, _n = mended("floats", base=dict(BASE, pieces=[MAN, dict(BOX, y=.7)])); assert p["BOX"]["y"] == MAN["y"] and p["BOX"]["on"] == "floor"
    p, _s, _n = mended("out_of_picture", base=dict(BASE, pieces=[MAN, dict(BOX, x=1.1, y=1.3)])); assert p["BOX"]["x"] + .1 * H / W <= 1.001 and p["BOX"]["y"] <= .97
    p, _s, _n = mended("too_small"); assert p["BOX"]["tall"] > 1.3 * BOX["tall"]
    p, _s, _n = mended("covers_face", base=dict(BASE, pieces=[MAN, dict(BOX, x=.5)])); assert abs(p["BOX"]["x"] - .5) > .2
    _p, s, _n = mended("covers_face", "COIN"); assert s["do"][-1]["to"] == "MAN right hand"
    p, _s, _n = mended("covers_words", base=dict(BASE, pieces=[MAN, dict(BOX, on="air", y=.56)])); a, b = p["BOX"]["y"] - .1, p["BOX"]["y"] + .1; assert b <= G.WORDS_AT[0] or a >= G.WORDS_AT[1]
    _p, s, _n = mended("too_long"); assert s["do"][0]["secs"] < 1.5 and s["do"][1]["at"] < 2.0
    _p, s, _n = mended("sound_off", second=.8); d = s["do"][0]; assert abs(d["at"] + G._hit(d) - .8) < 1e-6
    p, s, _n = mended("missing", base=dict(BASE, pieces=[dict(BOX, x=-.4, tall=.03, keys=[{"t": 0, "show": False}]), MAN])); assert s["pieces"][-1]["id"] == "BOX" and p["BOX"]["x"] >= .1 and p["BOX"]["tall"] >= .08 and not any("show" in k for k in p["BOX"].get("keys", []))
    p, _s, _n = mended("cut_off", "MAN"); assert p["MAN"]["on"] == "lower edge" and p["MAN"]["y"] > 1
    p, s, _n = mended("doubled", "B2", dict(BASE, pieces=[MAN, BOX, dict(BOX, id="B2", x=.8)])); assert list(p) == ["MAN", "BOX"]
    p, _s, _n = mended("wrong_owner", base=dict(BASE, pieces=[dict(MAN, id="A", x=.2), dict(MAN, id="B", x=.8), dict(BOX, x=.25)]), say="the crate belongs to B"); assert abs(p["BOX"]["x"] - .8) < .12

def test_mend_says_what_no_number_mends():
    for kind in ("ground_seen", "not_understood", "nonsense"): p, s, n = mended(kind); assert "not mended" in n and s == G.read(BASE)[0]

def test_mend_takes_all_in_one_pass_and_never_raises():
    st, notes = G.mend(BASE, [{"piece": "BOX", "kind": "too_small"}, {"piece": "COIN", "kind": "covers_face"}, {"piece": "MAN2", "kind": "cut_off"}]); assert len(notes) == 3 and not any("not mended" in n for n in notes)
    kinds = ["floats", "wrong_owner", "covers_face", "covers_words", "out_of_picture", "too_small", "too_long", "sound_off", "missing", "cut_off", "doubled", "ground_seen", "not_understood", None, 4]; r = random.Random(5)
    for _ in range(150):
        ps = [dict(r.choice([MAN, BOX, COIN, QUILT, WORD]), id=i, on=r.choice(["floor", "air", "lower edge", "A", "B", "A left hand"])) for i in "ABCD"[:r.randint(0, 4)]]; do = [{"who": r.choice("ABCDE"), "do": r.choice(list(G.MOVES)), "at": r.random() * 3, "to": r.choice(["A", "B nose", "lens", "left"])} for _ in range(4)]
        out, _n = G.mend({"pieces": ps, "do": do}, [{"piece": r.choice(["A", "B", "Z", None]), "kind": r.choice(kinds), "second": r.choice([None, "x", 1.0]), "say": r.choice([None, "A and B"])} for _ in range(6)] + [None, 3]); assert G.read(out)[0] == out
    for bad in (None, [], "x", 5, {"pieces": 3}): assert G.mend(bad, bad)[0]["pieces"] == []


# ---- garbage in, a film out
def test_garbage_gives_a_film(cuts, tmp_path):
    raw = {"pieces": [dict(MAN, x="left", y=float("nan"), tall=-3, keys="no"), {"id": "BROKEN", "on": "MAN left ear"}, dict(BOX, id="GONE", keys=[{"t": "x", "x": None}]), dict(COIN, tall=99)], "twins": "none", "do": [{"who": "MAN", "do": "becomes"}, {"who": "COIN", "do": "blows", "holds": "COIN", "n": -4}, {"who": "COIN", "do": "flies", "to": "COIN"}, {"who": "GONE", "do": "hops"}, {"who": "MAN", "do": "drains", "secs": 1e9}, 7]}
    bad = tmp_path / "broken.png"; bad.write_bytes(b"no picture"); st, notes = G.read(raw); assert notes
    p = G.lay(st, dict(cuts, BROKEN=str(bad)), {"MAN": {"nose": "x"}, "COIN": None}, str(bad), 0.4, 0.27, str(tmp_path / "a.mp4")); v = cv2.VideoCapture(p); assert int(v.get(7)) == 8 and (v.get(3), v.get(4)) == (W, H)

def test_random_papers_never_raise(cuts):
    r = random.Random(11); ids = ["MAN", "COIN", "BOX", "QUILT", "WORD"]; say = lambda: r.choice(ids + ["MAN nose", "left", "lens", "", None, 3, [.2, .3], [None], {"a": 1}, "far", "MAN2"])
    for k in range(14):
        raw = {"pieces": [dict(p, on=r.choice(["floor", "air", "lower edge", *ids, "MAN right hand", None, 7]), x=r.choice([.5, None, "x", 9]), y=r.choice([.5, None, -4])) for p in r.sample([MAN, COIN, BOX, QUILT, WORD], r.randint(0, 5))], "twins": [{"id": "MAN2", "of": say()}],
               "do": [{"who": say(), "do": r.choice([*G.MOVES, *G.SAME, None, 3]), "at": r.choice([0, 1.5, None, "a", 50]), "to": say(), "from": say(), "with": say(), "holds": say(), "n": r.choice([None, 1, 30, "q"]), "secs": r.choice([None, .5, -1, "s"])} for _ in range(8)]}
        P = G.stills(raw, cuts, r.choice([None, {}, BOXES, []]), BLUE, 2.0, r.choice([.8, 2.0]), [0, .7]); assert all(p.shape == (H, W, 3) for p in P); st = G.read(raw)[0]; assert all(math.isfinite(s["at"]) for s in G.sounds(st, 2.0))


# ---- time and memory, measured on GitHub's free machine
@pytest.mark.skipif("1" not in (os.environ.get("FILMSIZE"), os.environ.get("WI_NO_SKIPS")), reason="long: online only")
def test_a_long_shot_with_four_pieces_takes_under_a_minute(cuts, tmp_path):
    import time, warnings
    big = {i: str(tmp_path / f"{i}.png") for i in cuts}
    for i in cuts: a = cv2.imread(cuts[i], -1); k = (400 if i == "COIN" else 2200) / a.shape[0]; b = cv2.resize(a, None, fx=k, fy=k); b[..., :3] = np.clip(b[..., :3].astype(int) + np.random.default_rng(1).integers(-20, 20, b.shape[:2] + (3,)), 0, 255); cv2.imwrite(big[i], b)
    quiet = {"pieces": [BOX, MAN, dict(COIN, on="MAN right hand"), QUILT], "twins": [{"id": "MAN2", "of": "MAN"}], "do": [{"who": "MAN", "do": "comes", "from": "left", "at": .1}, {"who": "MAN", "do": "leans", "to": "right", "at": .8}, {"who": "BOX", "do": "drops", "at": 1.4}, {"who": "MAN", "do": "becomes", "to": "MAN2", "at": 1.8}, {"who": "MAN", "do": "hops", "n": 2, "at": 2.0}, {"who": "COIN", "do": "flies", "to": "BOX", "at": 2.8}, {"who": "QUILT", "do": "covers", "at": 3.5}]}
    crowd = {"pieces": [COIN, dict(MAN, on="air", y=.5)], "do": [{"who": "COIN", "do": "drains", "to": "MAN", "n": 150, "at": .5, "secs": 3.0}]}
    for name, st in (("four pieces", quiet), ("150 coins drain", crowd)):
        t = time.time(); G.lay(G.read(st)[0], big, BOXES, BLUE, 4.0, 4.0, str(tmp_path / "a.mp4")); t = time.time() - t
        try: import resource; mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        except ImportError: mb = 0
        warnings.warn(f"MEASURED {name}: {t:.1f} s for 4 s of film, {os.cpu_count()} processors, {mb} MB at most"); assert t < 60 or os.cpu_count() < 2, (name, t); assert mb < 3000
