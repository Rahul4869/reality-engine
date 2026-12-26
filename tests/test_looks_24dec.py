"""PICTURES THAT ARE ABOUT TO MOVE, and a light that sets people off from their room (24 Dec 2026, board S6). Stand-in makers and stand-in eyes only: no key, no network, no money."""
import copy, json, os, re
import numpy as np
from PIL import Image, ImageDraw
from whatifs import samplekinds as SK, storycover as COV, storypics as SP, storyready as R, storyshort as ST
from whatifs.storyshort import first_list      # the sixteen that are made; the tests' own list holds the five old ones
from tests.test_story_pics import Maker, _pic, bad, eye, fine, first, road      # noqa: F401 - fixtures

MOST = SK.text_most("pic_google"); SIXTEEN = first_list()
def tale(n): return copy.deepcopy(next(s for s in SIXTEEN if s["id"] == n))
def order(st, k, **a): return R.with_(SP.picture_words(st, k, short=True), st, k, MOST, **a)
def one(st, k=1, place="a bright modern office in morning sun, cream walls, white desks", **x):
    """The story with shot k changed, in a place of its own words."""
    st = copy.deepcopy(st); s = ST.shots(st)[k - 1]; s.update({"start": "The young man stands beside a metal bin, one hand on its rim.", "act": "He steps to the right.", "camera": "from the front, still", "figures": ["YOU"], "place": "HERE", **x})
    for f in ("part", "crowd", "bubble", "wears"): None if f in x else s.pop(f, None)
    st["places"] = [p for p in st["places"] if p["id"] != "HERE"] + [{"id": "HERE", "words": place}]; return st


# ------------------------------------------------------------------ the words
def test_every_picture_is_the_instant_before_and_no_order_grows_past_its_room():
    n = 0
    for st in SIXTEEN:
        for k in ST.pictures(st):
            plain, w = SP.picture_words(st, k, short=True), order(st, k); act = ST.shots(st)[k - 1]["act"]; n += 1
            assert w.isascii() and len(w) <= MOST and all(t in w for t in R.said(st, k)[1]), (st["id"], k, len(w))
            assert (R.BEFORE in w) is not bool(R.STILL.search(act)) and R.BEFORE not in plain and R.ONE in w and "a thin dark one where anything touches the floor" in w, (st["id"], k)
            assert ("no text, no letters" in w or COV.word(st, k)) and w.index(ST.shots(st)[k - 1]["start"].strip()) < 5      # the scene stays first, and nothing is written in it
    assert n > 100

def test_the_weight_is_on_one_leg_only_where_somebody_stands_on_legs_that_are_seen():
    st = first(); s = lambda **x: R.said(one(st, **x), 1)[0]
    assert "on one leg" in s() and "on one leg" not in s(start="The young man sits on a chair.") and "on one leg" not in s(camera="close, still") and "on one leg" not in s(start="The young man, seen from the waist up, stands at the wall.")
    assert s(act="Nothing moves.") == "" and "tilting" not in s(part="one foot in an orange sock") and "leg" not in s(part="one foot in an orange sock")
    assert "already tilting" in s(figures=[], start="A cup at the edge of a table.", act="The cup tips over.") and "tilting" not in s(figures=[], start="A phone on a table.", act="Its screen goes dark.")

def test_a_room_or_a_street_behind_people_hears_of_light_from_one_side_and_a_plain_floor_does_not():
    st = first(); room, street = order(one(st), 1), order(one(st, place="a friendly old street with cobbles, pale stone houses"), 1)
    for w in (room, street): assert R.EVEN in w and "from ONE side, the upper left" in w and "two thirds of the height" in w and R.ONE in w
    for w in (order(one(st, place="a plain pale blue floor"), 1), order(one(st, camera="steeply from above, still"), 1), order(one(st, part="one foot in an orange sock"), 1), order(one(st, figures=[], start="A cup."), 1), order(one(st, place="the wide blue sky"), 1)):
        assert R.EVEN not in w and "two thirds" not in w and "The walls are" not in w and "brick" not in w and "from the upper left" in w and R.OUT_OF in w
    for w in (room, street): assert not re.search(r"\b(?:glow|vignette|dark edges|grain)\b", w.replace(SP.picture_words(one(st), 1, short=True), ""), re.I)
    assert "the upper left" not in order(one(st, place="a small living room in the evening, one warm lamp"), 1)      # the room's own lamp says where the light comes from

def test_the_words_reach_the_maker_for_a_room_and_not_for_a_plain_floor(road, eye):
    st = one(one(first(), 2), 4, place="a plain pale blue floor", start="The young man stands on a bare floor."); ST.shots(st)[1]["place"] = "ROOM"; st["places"].append({"id": "ROOM", "words": "a bright modern office, cream walls"})
    for k in (2, 4): ST.shots(st)[k - 1].pop("near", None)
    by, go = road(st, machine=False); go(); sent = {k: w for what, want in by[0].asked if what == "pictures" for k, w, _n in want}
    assert R.EVEN in sent[2] and R.EVEN not in sent[4] and R.BEFORE in sent[2] and R.BEFORE in sent[4] and {t["shot"]: t["words"] for t in SP._count("SHST")["tries"] if t["what"] == "picture"}[2] == sent[2]

def test_the_body_is_not_drawn_nearer_where_the_story_needs_it_whole_or_far():
    st = first(); s = lambda **x: "two thirds" in order(one(st, **x), 1)
    assert s() and not s(camera="from the front, whole figure") and not s(camera="wide, from the side") and not s(start="The young man stands whole and large in the middle.") and not s(bubble="a kitten") and not s(figures=["YOU", "YOU", "YOU"])

def test_a_pale_room_gets_one_strong_colour_that_nobody_wears_the_same_in_the_whole_film():
    st = tale("float"); c = R.wall(st, "a small living room, cream walls"); assert c in R.WALLS.values() and c == R.wall(st, "a bright kitchen with a table")
    worn = {"moss-green": "green", "red": "red"}; assert "green" not in c and "red" not in c, worn      # his cardigan, her jumper
    w = order(st, next(k for k in ST.pictures(st) if ST.shots(st)[k - 1]["place"] == "TABLE")); assert f"{c} walls" in w and "cream walls" not in w and "The walls are" not in w
    k = next(k for k in ST.pictures(tale("double")) if ST.shots(tale("double"))[k - 1]["place"] == "BATHROOM"); assert f"The walls are {R.wall(tale('double'), 'a bathroom')}." in order(tale("double"), k)
    for own in ("the inside of a city bus, red seats, yellow poles", "a small dark bedroom at midnight", "a store room with walls of brown boxes", "a quiet street", "a bus stop with a bench", "plain dark behind"): assert R.wall(st, own) == "", own
    st["figures"][0]["words"] = "RED YELLOW BLUE PURPLE GREEN"; assert R.wall(st, "a small living room, cream walls") == ""

def test_what_was_paid_before_keeps_its_words_and_its_walls(tmp_path, road, eye):
    st = tale("shoes"); k = next(k for k in ST.pictures(st) if R.behind(st, k) == "room"); assert R.wall(st, "a bright office, cream walls") and "cream walls" in order(st, k, old=True) and "The walls are" not in order(st, k, old=True) and R.EVEN in order(st, k, old=True)
    st = one(first()); wd = tmp_path / "wd"; wd.mkdir(); k = ST.pictures(st)[1]; _pic(wd / "paid_1.png", 1); d = {"pictures": {"1": ["paid_1.png", fine(), SP.picture_words(st, 1)]}, "clips": {}, "by": "", "anew": False}
    (wd / SP.BACK).write_text(json.dumps(d)); assert 1 in SP.paid(st, [2.0] * len(ST.shots(st)), str(wd))[0] and SP._old(str(wd))      # a picture of yesterday is still known by yesterday's words
    (wd / SP.BACK).write_text(json.dumps(dict(d, rooms=True))); assert not SP._old(str(wd)) and not SP._old(str(tmp_path / "none"))
    (wd / SP.BACK).write_text(json.dumps(d)); by, go = road(st, machine=False); go(); sent = {i: w for what, want in by[0].asked if what == "pictures" for i, w, _n in want}
    assert 1 not in sent and sent and not any("The walls are" in w for w in sent.values()) and SP._count("SHST")["old"] is True

def test_a_lesson_of_earlier_films_still_finds_room():
    """What failed in several films stands in every later order, the longest too: where the room is short our own last sentences give way to it; with no lesson none does (25 Dec 2026: one order had 6 letters left)."""
    from whatifs import storytries as TRY
    three = [(k, TRY.SAYS["picture"][k]) for k in ("scene", "text", "melted")]; taught = {"says": {"picture": three}}; gave = 0
    for st in SIXTEEN:
        for k in ST.pictures(st):
            w = TRY.with_("picture", SP.picture_order(st, k, taught), taught, MOST); plain = SP.picture_order(st, k, {"says": {}})
            assert len(w) <= MOST and all(t in w for _k, t in three) and ST.shots(st)[k - 1]["start"].strip()[:40] in w, (st["id"], k); assert plain == order(st, k); gave += not w.startswith(plain)
    assert 0 < gave < 20

def test_the_covers_own_picture_hears_of_the_light_and_not_of_the_room_it_leaves():
    for st in SIXTEEN:
        t = COV.wanted(st)
        if not t or not t.get("own"): continue
        a = COV._alone(st, t, t["own"]); w = order(a, 1); assert "shadows fall one way" in w and R.ONE in w and "two thirds" not in w and "A quarter of the picture" not in w and "lowest fifth" not in w and len(w) <= MOST, st["id"]


# ------------------------------------------------------------------ the free look
def _drawn(path, back, thing, at=(30, 50, 60, 110)):
    im = Image.new("RGB", (90, 160), back); d = ImageDraw.Draw(im); d.ellipse(at, fill=thing); a = np.asarray(im).astype(int) + np.random.default_rng(1).integers(-3, 4, (160, 90, 3))
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((720, 1280), Image.BICUBIC).save(path); return str(path)

def test_the_free_look_sees_a_thing_that_melts_into_its_room_and_one_that_lies_too_low(tmp_path):
    assert R.wrong(_drawn(tmp_path / "a.png", (225, 222, 215), (60, 70, 50))) == {}
    assert list(R.wrong(_drawn(tmp_path / "b.png", (225, 222, 215), (216, 213, 207)))) == ["light"] and "light" in R.wrong(_drawn(tmp_path / "f.png", (120, 120, 120), (120, 120, 120)))
    assert list(R.wrong(_drawn(tmp_path / "c.png", (225, 222, 215), (60, 70, 50), at=(25, 118, 65, 152)))) == ["place"]

def test_the_eyes_of_a_close_up_are_large_enough_for_a_phone(tmp_path):
    im = Image.open(SP._data(os.path.join("cast", "you.jpg"))).convert("RGB"); near = next(p for p in (im.crop((round(im.width * a), 0, round(im.width * (a + .5)), round(im.width * .5 * 16 / 9))) for a in (0, .25, .5)) if _wide(p, tmp_path))
    big = _wide(near, tmp_path); far = Image.new("RGB", (720, 1280), (150, 160, 170)); s = 300 / big / 4; small = near.resize((round(720 * s * 1.0), round(1280 * s))); far.paste(small, (200, 300)); far.save(tmp_path / "far.png")
    w = _wide(far, tmp_path); assert 0 < w * .45 < R.EYES and "eyes" in R.wrong(str(tmp_path / "far.png"), close=True) and "eyes" not in R.wrong(str(tmp_path / "far.png"))
    huge = far.crop((180, 280, 180 + round(300 * s * 1.4), 280 + round(300 * s * 1.4 * 16 / 9))).resize((720, 1280)); huge.save(tmp_path / "huge.png"); assert "eyes" not in R.wrong(str(tmp_path / "huge.png"), close=True)

def _wide(im, tmp_path):
    import cv2
    return R._face(cv2.cvtColor(np.asarray(im.resize((720, 1280))), cv2.COLOR_RGB2BGR))

def test_what_code_sees_buys_nothing_and_joins_a_second_try_that_is_made_anyway(road, eye, monkeypatch):
    monkeypatch.setattr(R, "wrong", lambda path, close=False: {"light": "What acts is clearly lighter"}); st = first(); by, go = road(st, machine=False); go()
    tries = [t for t in SP._count("SHST")["tries"] if t["what"] == "picture"]; assert tries and len(tries) == len({t["shot"] for t in tries})      # one try each: no second picture for it
    assert all(said["ready"] == ["light"] for _p, said in SP._count("SHST")["picture"].values())

def test_its_words_stand_in_the_second_order(road, eye, monkeypatch):
    monkeypatch.setattr(R, "wrong", lambda path, close=False: {"light": "What acts is clearly lighter"}); st = first(); k = ST.pictures(st)[1]; start = ST.shots(st)[k - 1]["start"].replace('"', "'"); eye.says(start, bad("hand", draw="two whole hands"), fine())
    by, go = road(st, machine=False); go(); sent = [w for what, want in by[0].asked if what == "pictures" for i, w, _n in want if i == k]
    assert len(sent) == 2 and "clearly lighter" not in sent[0] and sent[1].startswith("two whole hands. What acts is clearly lighter. ")

def test_a_free_look_that_breaks_says_so_and_holds_nothing(tmp_path, monkeypatch):
    told = []; monkeypatch.setattr(R, "log", lambda m, *a: told.append(m)); monkeypatch.setattr(R, "wrong", lambda *a, **k: 1 / 0); st = first(); assert R.noted(fine(), str(tmp_path / "x.png"), st, 1) == fine() and len(told) == 1
    assert R.noted(fine(), "x.mp4", st, 1) == fine() and len(told) == 1
