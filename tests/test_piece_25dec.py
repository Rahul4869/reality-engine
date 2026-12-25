"""THE LOOSE PIECES of a story film (25 Dec 2026): the order words that make the first try right, the ground picked by code, cutting without a coloured rim, the free checks, the one look, and where each piece stands. Each fault that cost a picture
too many in the two films made by hand has its test here. Drawn stand-ins only, nothing is bought. See docs/CURRENT/SYSTEM.md."""
import json, os, re
import cv2, numpy as np, pytest
from whatifs import cutout as CUT, samplekinds as SK, sellers, storypiece as P, storyshort as ST

AS_SHIPPED = ST.cast; CAST = {c["id"]: c for c in ST.cast()}
BOSS = {"id": "BOSS", "who": "GRUBB", "what": "from the belt up, roaring with rage, his face bright red, his necktie flying to the right, both arms behind his back", "on": "lower edge", "tall": 0.7}
SON = {"id": "SON", "who": "YOU", "what": "standing, seen from the front, the right hand holds a dark remote up beside his shoulder", "on": "floor", "tall": 0.6}
COIN = {"id": "COIN", "what": "one thick gold coin, its face plain and smooth", "on": "air", "tall": 0.1}

def shot(place, pieces, twins=(), do=(), **k): return {"start": "", "act": "", "end": "", "camera": "wide, from the front", "figures": [], "place": place, "seconds": 2.5, "hero": False, "stage": {"pieces": [dict(p) for p in pieces], "twins": [dict(t) for t in twins], "do": list(do)}, **k}
def story(*shots): return {"id": "t", "mood": {"main": "PLAYFUL", "second": "", "turn_beat": 0, "back_beat": 0}, "figures": [CAST["GRUBB"], CAST["YOU"]], "beats": [{"shots": list(shots)}],
                           "places": [{"id": "ROOM", "words": "a cosy living room, a cream wall, a soap bubble in the air, a few gold coins on the rug, an old sofa with the young man on it, a round pale rug on a dark wooden floor"}, {"id": "OFFICE", "words": "a bright office, cream walls, a large window"}]}
def words(st, i): return next(o for o in P.orders(st) if i in o["ids"])

HUES = {"green": (0, 255, 0), "blue": (255, 0, 0), "magenta": (255, 0, 255)}
def sheet(tmp, g, things, name="a.png", w=768, h=1376, spill=0.0):
    """A drawing on the flat ground g: things = [(x, y, half width, half height, colour)], soft edged and with grain, as a maker draws them."""
    im = np.full((h, w, 3), HUES[g], np.float32); r = np.random.default_rng(3)
    for x, y, a, b, c in things:
        m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (x, y), (a, b), 0, 0, 360, 255, -1); m = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2)[:, :, None]; body = np.full((h, w, 3), c, np.float32) + cv2.resize(r.normal(0, 26, (h // 6, w // 6, 1)).astype(np.float32), (w, h))[:, :, None]; near = np.exp(-cv2.distanceTransform(np.uint8(m[:, :, 0] > 0.5), cv2.DIST_L2, 5) / 40)[:, :, None]; im = im * (1 - m) + np.minimum(body + spill * near * np.float32(HUES[g]), 255) * m      # spill: the light of the ground on the edge
    p = os.path.join(str(tmp), name); cv2.imwrite(p, np.uint8(np.clip(im, 0, 255))); return p
def order(kind, ids, g, **k): return {"id": ids[0], "kind": kind, "ids": ids, "shots": [3], "words": "", "refs": [], "ground": g, "cells": P.cells(len(ids)), "open": {}, "said": {i: i for i in ids}, **k}
SKIN, HAIR, WOOL = (110, 150, 215), (30, 32, 40), (150, 60, 70)


@pytest.fixture(autouse=True)
def shipped_cast(old_stories, monkeypatch): monkeypatch.setattr(ST, "cast", AS_SHIPPED)      # the people as they ship, not the older tests' two

# ------------------------------------------------------------------ the words
def test_the_ground_never_stands_in_the_figure():
    for t in ("a red man", "a pink pig", "her purple coat", "a man roaring with rage"): assert P.ground(t) != "magenta", t      # the boss on magenta came back purple: bought twice
    assert P.ground("a moss-green cardigan") != "green" and P.ground("a frog on a leaf") != "green" and P.ground("a bright blue coat") != "blue"
    assert P.ground("a green cardigan and a red scarf") == "blue" and P.ground("a blue coat and a red hat") == "green" and P.ground("a green hat and a blue coat") == "magenta"
    st = story(shot("ROOM", [SON]), shot("OFFICE", [BOSS])); assert words(st, "SON")["ground"] == "blue" and words(st, "BOSS")["ground"] != "magenta"      # by what the figure WEARS (cast.json), not only by what the shot says of him

@pytest.mark.parametrize("p", [BOSS, SON, dict(SON, what="standing"), dict(SON, what="only his face, fast asleep", on="air")])
def test_every_order_of_a_figure_names_eyes_mouth_hands_and_feet(p):
    w = words(story(shot("ROOM", [p])), p["id"])["words"]; assert all(re.search(t, w, re.I) for t in (r"\beyes\b", r"\bmouth\b", r"\bhands?\b", r"\bfeet\b")), w      # the sofa came back asleep: nobody had ordered the eyes
    assert w.isascii() and len(w) < 2400

def test_what_the_paper_says_of_the_eyes_and_hands_goes_out_as_it_stands():
    w = words(story(shot("ROOM", [dict(SON, eyes="open, looking at the remote", hands="the right one holds the remote, the left one lies on his knee", feet="the left one in an orange sock")])), "SON")["words"]
    assert "Eyes: open, looking at the remote." in w and "the left one lies on his knee" in w and "Feet: the left one in an orange sock." in w

def test_a_deed_of_hands_has_its_grip_in_words_and_no_foot_lies_under_the_other_one():
    w = words(story(shot("ROOM", [dict(SON, id="TWO", who="YOU+GRUBB", what="sitting side by side, he tucks the blanket round the older man with both hands")])), "TWO")["words"]
    assert "THE GRIP" in w and "thumb" in w and "no finger is seen through it" in w and "no foot lies under the other one" in w      # his fingers shone through the blanket: three pictures; the orange sock lay under the wrong man

def test_the_empty_place_names_nothing_that_moves_and_nobody():
    st = story(shot("ROOM", [SON, COIN, {"id": "BUBBLE", "what": "a soap bubble", "on": "air", "tall": 0.2}])); o = next(o for o in P.orders(st) if o["kind"] == "place"); at = o["words"].split("The place:")[1].split("Seen")[0]
    assert "bubble" not in at and "coin" not in at and "young man" not in at and "rug on a dark wooden floor" in at and "open floor" in at and "no person" in o["words"] and o["refs"] == []

def test_a_whole_head_of_one_colour_is_never_ordered_and_no_film_studio_is_named():
    w = words(story(shot("OFFICE", [BOSS])), "BOSS")["words"]; assert "bright red" not in w and "cheeks flushed" in w and not re.search(r"animated[- ]feature|feature film|studio film", w)      # both refused by the maker, 25 Dec 2026

def test_no_word_of_shoes_for_a_figure_that_is_cut_at_the_belt():
    w = words(story(shot("ROOM", [dict(SON, what="from the belt up, waving", on="lower edge")])), "SON")["words"]; assert "LOWER edge" in w and "trousers" not in w and "shoe" not in w and "outside the picture" in w


# ------------------------------------------------------------------ how many
def test_the_same_words_are_one_drawing_and_small_things_share_one():
    st = story(shot("ROOM", [SON, COIN]), shot("ROOM", [dict(SON), dict(COIN, id="C2"), {"id": "SLIPPER", "what": "one brown slipper", "on": "floor", "tall": 0.12}])); os_ = P.orders(st)
    assert [(o["kind"], o["ids"]) for o in os_] == [("figure", ["SON"]), ("sheet", ["COIN", "SLIPPER"]), ("place", ["PLACE_1"])] and os_[0]["shots"] == [1, 2] and P.names(st, 2) == {"SON": "SON", "C2": "COIN", "SLIPPER": "SLIPPER"} and P.for_shot(st, 2, {"COIN": "c.png"}) == {"C2": "c.png"}

def test_at_most_thirteen_orders_and_seven_places_and_a_twin_goes_before_a_figure():
    st = story(*[shot("ROOM", [dict(SON, id=f"P{k}", what=f"standing, pose number {k}")], [{"id": f"T{k}", "of": f"P{k}", "only": "a broad smile"}], light=f"light {k}") for k in range(8)]); os_ = [o for o in P.orders(st) if o["kind"] != "place"]
    assert len(P.orders(st)) - len(os_) == P.PLACES == 7 and len(os_) == P.MOST == 13 and sum(o["kind"] == "figure" for o in os_) == 8 and all(o["refs"] == [f"piece:{o['of']}"] and "ONLY THIS IS NEW" in o["words"] for o in os_ if o["kind"] == "twin")

def test_the_last_face_of_the_joke_finds_room_first_and_no_order_is_too_long():
    st = story(*[shot("ROOM", [dict(SON, id=f"P{k}", what=f"standing, pose number {k}")], [{"id": f"T{k}", "of": f"P{k}", "only": "a broad smile"}]) for k in range(15)]); os_ = [o for o in P.orders(st) if o["kind"] != "place"]; assert len(os_) == 13 and [o["ids"] for o in os_ if o["kind"] == "twin"] == [["T14"]] and "P14" in [o["id"] for o in os_] and "P0" in [o["id"] for o in os_]
    st = story(*[shot("ROOM", [dict(SON, id=f"P{k}", what=f"smiling, pose number {k}, proud")], [{"id": f"T{k}", "of": f"P{k}", "only": "terrified" if k % 2 else "still proud"}]) for k in range(8)]); assert [o["id"] for o in P.orders(st) if o["kind"] == "twin"] == ["T0", "T1", "T3", "T5", "T7"]      # a second face of the same mood falls out first
    long = "; ".join(f"he holds thing number {k} high above his head" for k in range(40)); st = story(shot("ROOM", [dict(SON, who="YOU+GRUBB", what=long, eyes=long, mouth=long, hands=long, feet=long)])); w = words(st, "SON")["words"]; assert len(w) <= P.MOST_TEXT and "thing number 0" in w and "THE GROUND" in w and "no text" in w

def test_a_film_that_needs_more_than_ten_says_so_before_its_first_order():
    few = P.paper(story(shot("ROOM", [SON, COIN]))); assert few == {"orders": 2, "places": 1, "left_out": [], "say": ""}
    p = P.paper(story(*[shot("ROOM", [dict(SON, id=f"P{k}", what=f"standing, pose number {k}")]) for k in range(15)])); assert p["orders"] == 13 and p["left_out"] == ["P12", "P13"] and "13 drawings and 1 places" in p["say"] and "P12, P13" in p["say"]

def test_who_is_shown_larger_than_life_is_a_bust_alone_and_fills_its_picture():
    big = dict(SON, id="BIG", what="laughing", on="air", tall=1.2); st = story(shot("ROOM", [big, dict(SON, id="BUST", what="his face, head and shoulders, laughing", on="air", tall=0.8), COIN])); os_ = {o["id"]: o for o in P.orders(st)}
    for i in ("BIG", "BUST"): assert os_[i]["ids"] == [i] and os_[i]["open"] == {i: "bottom"} and "FILLS the picture" in os_[i]["words"]

def test_a_second_order_only_for_a_fault_and_never_a_third():
    st = story(shot("OFFICE", [BOSS], [{"id": "BOSS2", "of": "BOSS", "only": "a soft smile, eyes closed"}])); o, t = words(st, "BOSS"), words(st, "BOSS2"); no = sellers.Declined("declined: third-party content providers")
    assert P.again(st, o, []) is None      # lady and birds were bought twice for no fault anybody could name
    a = P.again(st, o, [{"say": "the left hand has six fingers"}]); assert a["words"].startswith("MIND THIS") and "six fingers" in a["words"] and o["words"] in a["words"] and P.again(st, a, [{"say": "again"}]) is None
    b = P.again(st, o, no); assert b["refs"] == [] and "in the reference picture" not in b["words"] and "MUSTARD-YELLOW" in b["words"] and "tiny round GOLD glasses" in b["words"] and "our own invention" not in b["words"] and P.again(st, b, no) is None      # one of the kept cast stays himself
    many = story(*(shot("OFFICE", [x]) for x in (BOSS, dict(BOSS, id="CALM", what="from the belt up, smiling"), dict(BOSS, id="SAD", what="from the belt up, weeping")))); assert P.again(many, words(many, "BOSS"), no, ["CALM", "SAD"])["refs"] == ["piece:CALM"] and P.again(many, words(many, "BOSS"), no, ["OTHER"])["refs"] == []
    assert P.again(st, t, no) is None and P.again(st, o, "the line was busy")["words"] == o["words"]
    st["figures"][0] = dict(CAST["GRUBB"], id="UNCLE", words="The boss: a heavy man of fifty-eight, completely bald, a big black moustache, a blue suit."); st["beats"][0]["shots"][0]["stage"]["pieces"][0]["who"] = "UNCLE"; c = P.again(st, words(st, "BOSS"), no); assert "our own invention" in c["words"] and "bald" not in c["words"]

def test_a_figure_refused_at_its_second_picture_is_refused_itself_and_never_tried_again():
    no = sellers.Declined("declined: third-party content providers"); pose = lambda i, what: dict(BOSS, id=i, what="from the belt up, " + what)
    st = story(shot("OFFICE", [BOSS], [{"id": "BOSS2", "of": "BOSS", "only": "a soft smile, eyes closed"}]), shot("OFFICE", [pose("CALM", "smiling")]), shot("OFFICE", [pose("SAD", "weeping")]), shot("ROOM", [dict(SON, id="SON1", what="waving")]))
    for i, had, left in (("BOSS2", ["BOSS"], {"CALM", "SAD", "BOSS2"}), ("CALM", ["BOSS", "SON1"], {"CALM", "SAD", "BOSS2"})):
        got = P.refused(st, words(st, i), no, had); assert got["figure"] == "GRUBB" and "this figure is refused, not this picture" in got["say"] and set(got["skip"]) == left and P.again(st, words(st, i), no, had) is None
    assert P.refused(st, words(st, "BOSS"), no, []) is None and P.refused(st, words(st, "BOSS"), no, ["SON1"]) is None and P.again(st, words(st, "BOSS"), no, ["SON1"])      # his first picture: once more in milder words
    assert P.refused(st, words(st, "SAD"), no, ["BOSS", "CALM"]) is None and P.again(st, words(st, "SAD"), no, ["BOSS", "CALM"])      # two of him are there: it is the picture
    assert P.refused(st, words(st, "CALM"), "the line was busy", ["BOSS"]) is None and P.refused(st, words(st, "CALM"), [{"say": "six fingers"}], ["BOSS"]) is None

def test_a_colour_of_the_ground_in_the_figure_gets_the_next_best_ground():      # GROK 7
    st = story(shot("ROOM", [SON])); o = words(st, "SON"); f = [{"kind": "ground_seen", "say": "the blue of the ground lay on SON itself"}]; a = P.again(st, o, f); assert o["ground"] == "blue" and a["ground"] == "magenta" and P._ground_words("magenta") in a["words"] and "#0000FF" not in a["words"] and "pure blue" not in a["words"] and len(a["words"]) <= P.MOST_TEXT
    assert P.again(st, o, [{"kind": "doubled", "say": "a second man"}])["ground"] == "blue"; red = dict(o, said={"SON": "a red hat and a green coat"}); assert P.again(st, red, f)["ground"] == "blue"      # no other ground is free of it

def test_a_man_made_up_for_the_film_keeps_his_head_when_a_picture_of_him_is_there():      # GROK 6
    no = sellers.Declined("declined: third-party content providers"); st = story(*(shot("OFFICE", [dict(BOSS, id=i, what="from the belt up, " + w)]) for i, w in (("ONE", "shouting"), ("CALM", "smiling"), ("SAD", "weeping")))); st["figures"][0] = dict(CAST["GRUBB"], id="UNCLE")
    for b in st["beats"][0]["shots"]: b["stage"]["pieces"][0]["who"] = "UNCLE"
    a = P.again(st, words(st, "ONE"), no, ["CALM", "SAD"]); assert a["refs"] == ["piece:CALM"] and "MUSTARD-YELLOW" in a["words"] and "our own invention" not in a["words"]

def test_what_finds_no_room_in_a_film_is_said_once(monkeypatch):      # GROK 10
    from whatifs import core
    told = []; monkeypatch.setattr(core, "log", lambda m, *a, **k: told.append(m)); st = story(*(shot("ROOM", [dict(SON, id=f"P{k}", what=f"standing on step number {k}")], [{"id": f"T{k}", "of": f"P{k}", "only": "a broad smile"}]) for k in range(9))); left = P.paper(st)["left_out"]; P.orders(st)
    assert left and len(told) == 1 and all(i in told[0] for i in left); P.orders(story(shot("ROOM", [SON]))); assert len(told) == 1

def test_a_piece_is_never_ordered_three_times(monkeypatch, tmp_path):      # GROK 1
    from whatifs import storypics as SP
    st = story(shot("ROOM", [SON])); o = words(st, "SON"); ep = "SHTHREE"; SP._count(ep).update(st=st); sent = []
    def buy(kind, w, e, path, **k): sent.append(w); raise sellers.Declined("pic_google: declined: third-party")
    monkeypatch.setattr(sellers, "buy", buy); monkeypatch.setattr(sellers, "booked_inr", lambda: None); shop = SP.StandIn(ep, str(tmp_path))
    assert shop._buy("pic_google", "piece_SON", o["words"], "png", p=5.9) is None and len(sent) == 1; two = P.again(st, o, SP._count(ep)["why"]["png", "piece_SON"]); assert shop._buy("pic_google", "piece_SON~2", two["words"], "png", p=5.9) is None and len(sent) == 2 and P.again(st, two, "declined: x") is None

def test_a_refusal_is_told_apart_from_a_failure():
    for t in ("Unable to generate the image right now, please try again later", "cannot create: the model is overloaded", "quota policy: rate limit reached"): assert not SK._declines(t), t      # GROK 8: a crowd is no refusal
    assert SK._declines("could not be generated due to interests of third-party content providers") and SK._declines("IMAGE_SAFETY") and not SK._declines("the server is busy, try later") and SK.declined("pic_google: declined: x") and not SK.declined("Google answered 500") and issubclass(sellers.Declined, RuntimeError)


@pytest.mark.parametrize("state, why, kind, booked", [("failed", "declined (400): interests of third-party content providers", sellers.Declined, False), ("unsettled", "declined: IMAGE_SAFETY", sellers.Declined, True), ("unsettled", "the answer holds no file that could be fetched", sellers.Unsettled, True)])
def test_the_road_hears_a_refusal_and_books_only_what_may_be_billed(monkeypatch, tmp_path, state, why, kind, booked):
    from tests.test_s1d_sellers import _answer, _paid_road, _rows
    sent = _paid_road(monkeypatch, _answer(state, why=why)); ep = "SHPIECE" + why[-3:].strip()
    with pytest.raises(RuntimeError) as e: sellers.buy("pic_google", "a man", ep, str(tmp_path / "a.png"))
    assert type(e.value) is kind and len(sent) == 1 and bool(_rows(ep)) is booked

def test_googles_own_words_of_a_refusal_are_kept():
    class R:
        def __init__(self, code, j): self.status_code, self.j, self.headers, self.content = code, j, {}, b""
        def json(self): return self.j
    http = lambda r: type("H", (), {"post": lambda self, *a, **k: r})(); go = lambda code, msg: SK._gem({"model": "m"}, http(R(code, {"error": {"code": code, "status": "INVALID_ARGUMENT", "message": msg}})))
    s, _j, why = go(400, "Unable to generate due to interests of third-party content providers"); assert s == "failed" and SK.declined(why) and "third-party" in why
    s, _j, why = go(400, "aspect_ratio is not known"); assert s == "failed" and not SK.declined(why)


def test_no_order_for_a_picture_names_a_film_studios_look_and_what_was_paid_under_the_old_words_is_known():
    from whatifs import storypics as SP
    old = lambda w: w.replace("Warm stylised cartoon 3D look of our own", "Warm stylised 3D animated-feature look")
    for t in (SP.STYLE, SP.STYLE_A, SP.THING, SP.SHEET, SP.SHEET_A): assert "animated-feature" not in t and "cartoon 3D look of our own" in t
    for t in (SP.STYLE, SP.THING): a = "The young man, ONE time in the new picture. " + t; assert old(a) != a and SP._drawn_is(old(a)) == SP._drawn_is(a) == "The young man, ONE time in the new picture."      # else every paid picture would be bought again

@pytest.mark.parametrize("billed, second", [(None, 1), (5.9, 0)])
def test_a_declined_picture_is_ordered_once_more_without_the_sheet_and_never_a_third_time(monkeypatch, tmp_path, billed, second):
    from whatifs import storypics as SP
    st = story(shot("ROOM", [SON])); ep = f"SHDECL{second}"; SP._count(ep).update(st=st); sent = []
    def buy(kind, words, e, path, refs=(), **k): sent.append((words, tuple(refs))); raise sellers.Declined("pic_google: declined: third-party")
    monkeypatch.setattr(sellers, "buy", buy); monkeypatch.setattr(sellers, "booked_inr", lambda: billed)
    w = "The reference picture shows one person twice, near and whole: the young man. The young man, ONE time in the new picture, exactly as in the reference picture: two arms. " + SP.STYLE; assert SP.StandIn(ep, str(tmp_path))._buy("pic_google", 2, w, "png", refs=("a.jpg",), p=5.9) is None
    assert len(sent) == 1 + second and sent[0][1] == ("a.jpg",) and all(r == () and "reference" not in x and "black curls" in x and "our own" not in x and "two arms" in x for x, r in sent[1:])
    n = len(sent); assert SP.StandIn(ep, str(tmp_path))._buy("pic_google", 2, w, "png", p=5.9) is None and len(sent) == n


# ------------------------------------------------------------------ cutting
@pytest.mark.parametrize("g", list(HUES))
def test_dark_hair_and_skin_are_cut_without_a_coloured_rim(tmp_path, g):
    p = sheet(tmp_path, g, [(384, 500, 190, 190, HAIR), (384, 760, 170, 260, SKIN)], spill=0.14); r = P.cut(p, order("figure", ["A"], g), str(tmp_path / "o")); im = cv2.imread(r["A"], -1).astype(np.float32); d = list(CUT.DOMINANT[g]); o = [c for c in (0, 1, 2) if c not in d]
    on = im[:, :, 3] > 40; lead = im[:, :, d].min(2) - im[:, :, o].max(2); assert P.check(order("figure", ["A"], g), r) == [] and lead[on].max() < 32 and abs(on.sum() - np.pi * (190 * 190 + 170 * 260) * 0.79) < 0.12 * on.sum()
    for ground in (20, 235): a = im[:, :, 3:] / 255; laid = im[:, :, :3] * a + ground * (1 - a); assert (laid[:, :, d].min(2) - laid[:, :, o].max(2)).max() < 32      # on a dark and on a light place

def test_what_shows_through_a_gap_in_the_hair_is_no_hair(tmp_path):
    p = sheet(tmp_path, "magenta", [(384, 600, 260, 300, HAIR)]); im = cv2.imread(p); cv2.line(im, (300, 500), (420, 560), HUES["magenta"], 7); cv2.circle(im, (380, 700), 5, (150, 50, 180), -1); cv2.imwrite(p, im); r = P.cut(p, order("figure", ["A"], "magenta"), str(tmp_path / "o")); c = cv2.imread(r["A"], -1).astype(np.int32)
    assert ((np.minimum(c[:, :, 0], c[:, :, 2]) - c[:, :, 1] > 40) & (c[:, :, 3] > 60)).sum() == 0

def test_the_purple_glow_in_dark_hair_takes_the_hairs_own_colour():
    f = np.full((300, 300, 3), HAIR, np.float32); f[:, :40] = (66, 34, 78); d = np.tile(np.arange(300, dtype=np.float32), (300, 1)); z = CUT._plain(f.copy(), np.full_like(f, HUES["magenta"]), d, d > 45, 1.0)[150, 12]; assert min(z[0], z[2]) - z[1] < 8 and z.max() > 45      # the light stays, the hue goes

def test_a_sheet_comes_back_as_its_pieces_each_under_its_own_name(tmp_path):
    five = [(384, 380, 170, 300, WOOL)] + [(x, y, 90, 70, HAIR) for x, y in ((190, 900), (580, 900), (190, 1200), (580, 1200))]; o = order("sheet", ["LADY", "B1", "B2", "B3", "B4"], "green", cells=[[0, 0, 1, .55], [0, .55, .5, .75], [.5, .55, 1, .75], [0, .75, .5, 1], [.5, .75, 1, 1]]); r = P.cut(sheet(tmp_path, "green", five), o, str(tmp_path / "o"))
    assert set(r) == set(o["ids"]) and P.told(r["LADY"])["at"][1] < 100 and P.told(r["B4"])["at"][0] > 384 < P.told(r["B4"])["at"][1] and P.check(o, r) == []

def test_too_few_too_many_and_a_stranger_are_named(tmp_path):
    o = order("sheet", ["A", "B", "C"], "blue"); two = [(384, 230, 150, 150, SKIN), (384, 690, 150, 150, SKIN)]; f = P.check(o, P.cut(sheet(tmp_path, "blue", two), o, str(tmp_path / "1"))); assert [x["kind"] for x in f] == ["missing"] and f[0]["shot"] == 3
    four = two + [(384, 1150, 150, 150, SKIN), (90, 920, 60, 60, SKIN)]; f = P.check(o, P.cut(sheet(tmp_path, "blue", four, "b.png"), o, str(tmp_path / "2"))); assert [x["kind"] for x in f] == ["doubled"]
    one = order("figure", ["A"], "blue"); f = P.check(one, P.cut(sheet(tmp_path, "blue", [(250, 500, 180, 300, SKIN), (620, 1100, 110, 150, SKIN)], "c.png"), one, str(tmp_path / "3"))); assert [x["kind"] for x in f] == ["doubled"]

def test_a_small_mark_far_in_the_corner_is_no_part_of_the_figure(tmp_path):
    o = order("figure", ["A"], "blue"); r = P.cut(sheet(tmp_path, "blue", [(320, 600, 200, 480, SKIN), (720, 1330, 20, 20, (150, 150, 150))]), o, str(tmp_path / "o")); assert P.told(r["A"])["at"][2] < 540 and P.check(o, r) == []

def test_cut_off_too_small_and_no_flat_ground_are_faults_and_the_lower_edge_is_allowed(tmp_path):
    o = order("figure", ["A"], "blue"); go = lambda things, n, **k: P.check({**o, **k}, P.cut(sheet(tmp_path, "blue", things, n + ".png"), {**o, **k}, str(tmp_path / n)))
    assert [f["kind"] for f in go([(384, 1200, 250, 400, SKIN)], "a")] == ["cut_off"] and go([(384, 1200, 250, 400, SKIN)], "b", open={"A": "bottom"}) == [] and "right" in go([(700, 700, 250, 400, SKIN)], "c", open={"A": "bottom"})[0]["say"] and [f["kind"] for f in go([(384, 700, 60, 80, SKIN)], "d")] == ["too_small"]
    p = sheet(tmp_path, "green", [(384, 700, 250, 400, SKIN)], "e.png"); assert "ground_seen" in [f["kind"] for f in P.check(o, P.cut(p, o, str(tmp_path / "e")))]      # another colour came than was ordered

def _face(tmp, name, dx=0, mouth=30, g="green"):
    p = sheet(tmp, g, [(384, 700, 260, 420, SKIN)], name); im = cv2.imread(p); r = np.random.default_rng(5)
    for _ in range(260):
        x, y = int(r.integers(200, 560)), int(r.integers(400, 1000))
        if ((x - 384) / 240) ** 2 + ((y - 700) / 400) ** 2 < 1: cv2.circle(im, (x, y), int(r.integers(3, 9)), tuple(int(v) for v in r.integers(20, 160, 3)), -1)
    cv2.ellipse(im, (384, 820), (90, mouth), 0, 0, 360, (30, 20, 70), -1); cv2.imwrite(p, np.roll(im, dx, axis=1)); return p

def test_a_twin_lies_on_its_first_drawing_and_a_copy_or_a_stranger_is_none(tmp_path):
    a, t = order("figure", ["A"], "green"), order("twin", ["B"], "green", of="A"); d = str(tmp_path / "o"); P.cut(_face(tmp_path, "a.png"), a, d); r = P.cut(_face(tmp_path, "b.png", 12, 80), t, d); n = P.told(r["B"])
    assert P.check(t, r) == [] and 0.004 < n["moved"] < 0.02 and n["alike"] > 0.96; x, y = cv2.imread(os.path.join(d, "A.png"), -1), cv2.imread(r["B"], -1); assert x.shape == y.shape and np.abs(np.nonzero(x[:, :, 3].max(0) > 128)[0][0] - np.nonzero(y[:, :, 3].max(0) > 128)[0][0]) <= 2
    same = P.cut(_face(tmp_path, "c.png"), dict(t, ids=["C"]), d); assert [f["kind"] for f in P.check(dict(t, ids=["C"]), same)] == ["not_understood"]
    other = P.cut(sheet(tmp_path, "green", [(384, 200, 330, 150, WOOL)], "e.png"), dict(t, ids=["D"]), d); assert [f["kind"] for f in P.check(dict(t, ids=["D"]), other)] == ["not_understood"]

def test_a_twin_that_cannot_be_laid_on_its_first_drawing_is_ordered_once_more(tmp_path, monkeypatch):      # GROK 5
    a, t = order("figure", ["A"], "green"), order("twin", ["B"], "green", of="A"); d = str(tmp_path / "o"); P.cut(_face(tmp_path, "a.png"), a, d); monkeypatch.setattr(P, "_shift", lambda *x: None); st = story(shot("ROOM", [SON]))
    f = P.check(t, P.cut(_face(tmp_path, "b.png", 12, 80), t, d)); assert [x["kind"] for x in f] == ["not_understood"] and "same place" in f[0]["say"] and P.again(st, t, f)["second"]      # it would jump when the face changes
    assert P.check(dict(t, ids=["C"]), P.cut(_face(tmp_path, "c.png", 0, 80), dict(t, ids=["C"]), d)) == []      # it lies there already, dot on dot: nothing to lay

def test_a_piece_that_lies_in_the_part_of_another_is_named(tmp_path):      # GROK 11
    o = order("sheet", ["A", "B", "C"], "blue"); r = P.cut(sheet(tmp_path, "blue", [(384, 440, 150, 400, SKIN), (384, 1040, 120, 60, SKIN), (384, 1250, 120, 60, SKIN)]), o, str(tmp_path / "o")); f = P.check(o, r); assert [(x["piece"], x["kind"]) for x in f] == [("B", "not_understood")] and "its own part" in f[0]["say"]      # A and B grew together, C fell in two: three things, and B is a bit of C

def test_the_poses_of_one_thing_keep_their_size_to_each_other_and_nothing_is_cut_twice(tmp_path, monkeypatch):
    o = order("sheet", ["UP", "DOWN"], "blue", kin={"DOWN": "UP"}); p = sheet(tmp_path, "blue", [(384, 340, 120, 300, SKIN), (384, 1030, 200, 120, SKIN)]); d = str(tmp_path / "o"); r = P.cut(p, o, d); a, b = (cv2.imread(r[i], -1) for i in o["ids"]); tall = lambda v: np.nonzero(v[:, :, 3].max(1) > 128)[0]
    assert a.shape == b.shape and 0.33 < len(tall(b)) / len(tall(a)) < 0.47 and abs(tall(a)[-1] - tall(b)[-1]) <= 2
    monkeypatch.setattr(CUT, "matte", lambda *a: 1 / 0); assert P.cut(p, o, d) == r

def test_the_old_tool_still_cuts():
    from tools import cutout
    im = np.full((400, 300, 3), 240, np.uint8); cv2.circle(im, (150, 200), 80, (40, 60, 160), -1); g, share, n = cutout.cut(im); assert n == 1 and g.shape[2] == 4 and 0.14 < share < 0.19


# ------------------------------------------------------------------ the look
def _asks(*answers):
    said = []
    def ask(system, w, pictures): said.append((w, pictures)); return answers[min(len(said), len(answers)) - 1]
    return ask, said

def test_one_look_for_eight_pieces_asks_whose_each_foot_is_and_brings_the_boxes(tmp_path):
    o = order("sheet", ["A", "B"], "blue"); r = P.cut(sheet(tmp_path, "blue", [(384, 340, 120, 300, SKIN), (384, 1030, 200, 120, SKIN)]), o, str(tmp_path / "o")); page, at = P._spread([r["A"], r["B"]]); H, W = page.shape[:2]; x, y, w, h = at[0]
    b = lambda l, t, rr, d: [round(1000 * (y + t * h) / H, 2), round(1000 * (x + l * w) / W, 2), round(1000 * (y + d * h) / H, 2), round(1000 * (x + rr * w) / W, 2)]
    ask, said = _asks({"pieces": [{"n": 1, "belongs": True, "one_body": True, "whole": True, "shows": True, "say": "", "boxes": {"face": b(.2, .0, .8, .3), "nose": b(.4, .1, .6, .2), "mouth": b(.4, .7, .6, .8), "left_hand": b(.8, .5, .9, .6), "right_hand": b(.1, .5, .2, .6)}}, {"n": 2, "belongs": False, "say": "the orange sock is under the other man", "boxes": None}, {"n": 9, "belongs": False, "say": "x"}]})
    boxes, faults = P.look(r, [o], ask); assert len(said) == 1 and P.OWNER in said[0][0] and len(said[0][1]) == 1 and said[0][1][0][0] == "image/jpeg" and [(f["piece"], f["kind"]) for f in faults] == [("B", "wrong_owner")]
    assert boxes["A"]["nose"] == pytest.approx([.4, .1, .2, .1], abs=.01) and "mouth" not in boxes["A"] and boxes["A"]["left_hand"][0] < boxes["A"]["right_hand"][0] and boxes["A"]["left hand"] == boxes["A"]["left_hand"]      # a mouth outside the face is no mouth
    many = {f"X{k}": r["A"] for k in range(8)}; ask, said = _asks(None); assert P.look(many, [order("figure", [i], "blue") for i in many], ask) == ({}, []) and len(said) == 2      # one page for eight; no answer: asked once more, never a third time

def test_an_eye_that_cannot_say_what_is_wrong_or_is_out_holds_nothing(tmp_path):
    o = order("figure", ["A"], "blue"); r = P.cut(sheet(tmp_path, "blue", [(384, 700, 200, 400, SKIN)]), o, str(tmp_path / "o"))
    for a in (None, {}, "x", {"pieces": [{"n": 1, "belongs": False, "say": ""}]}, {"pieces": [{"n": 1, "boxes": {"nose": "?"}}]}): assert P.look(r, [o], _asks(a)[0])[1] == []

def test_an_empty_answer_of_the_eye_is_no_yes(tmp_path, monkeypatch):      # GROK 2
    from whatifs import core
    told = []; monkeypatch.setattr(core, "log", lambda m, *a, **k: told.append(m)); o = order("sheet", ["A", "B"], "blue"); r = P.cut(sheet(tmp_path, "blue", [(384, 340, 120, 300, SKIN), (384, 1030, 200, 120, SKIN)]), o, str(tmp_path / "o")); yes = dict.fromkeys(("belongs", "one_body", "whole", "shows"), True); bad = {"n": 1, "belongs": False, "say": "a foot of the other man"}
    for first in (None, {}, "no JSON", {"pieces": []}, {"pieces": [{"n": 1, **yes}]}, {"pieces": [{"n": 1, **yes}, {"n": 2, "belongs": False, "say": ""}]}, {"pieces": [{"n": 1, **yes}, {"n": 2, "belongs": True}]}):
        half = isinstance(first, dict) and bool(first.get("pieces")); ask, said = _asks(first, {"pieces": [bad] if half else [dict(bad, n=2), {"n": 1, **yes}]}); _b, f = P.look(r, [o], ask); assert len(said) == 2 and [(x["piece"], x["kind"]) for x in f] == [("B", "wrong_owner")] and not told, first      # only what had no answer is asked again
    ask, said = _asks({"pieces": [{"n": 1, **yes}]}, None); boxes, f = P.look(r, [o], ask); assert len(said) == 2 and "B" not in boxes and "A" in boxes and f == [] and len(told) == 1 and "NOT LOOKED AT: B" in told[0]
    ask, said = _asks({"pieces": [{"n": 1, **yes}, {"n": 2, **yes}]}); P.look(r, [o], ask); assert len(said) == 1

def test_the_page_of_stills_names_shot_piece_and_second():
    st = {2: {"pieces": [dict(SON), dict(COIN)], "twins": [], "do": [{"who": "COIN", "do": "flies"}]}, 5: {"pieces": [dict(BOSS)], "twins": []}}; im = np.zeros((1920, 1080, 3), np.uint8); stills = {k: [(0.0, im), (1.2, im), (2.4, im)] for k in st}
    ask, said = _asks({"faults": [{"shot": 2, "piece": "the COIN", "kind": "floats", "picture": 3, "say": "the coin hangs beside the hand"}, {"shot": 2, "piece": "a lamp", "kind": "floats", "say": "x"}, {"shot": 7, "piece": "BOSS", "kind": "floats", "say": "x"}, {"shot": 5, "piece": "BOSS", "kind": "ugly", "say": "x"}, {"shot": 5, "piece": "BOSS", "kind": "missing", "say": ""}]})
    assert P.look_page(stills, st, ask) == [{"shot": 2, "piece": "COIN", "kind": "floats", "second": 2.4, "say": "the coin hangs beside the hand"}] and len(said) == 1 and P.OWNER in said[0][0] and "it flies" in said[0][0] and P.look_page(stills, st, _asks(None)[0]) == []
    f = {"faults": [{"shot": 2, "piece": "COIN", "kind": "floats", "say": "it hangs"}]}
    for empty in (None, {}, "x", {"faults": None}): ask, said = _asks(empty, f); assert [x["piece"] for x in P.look_page(stills, st, ask)] == ["COIN"] and len(said) == 2      # an empty answer is no yes (GROK 2)
    ask, said = _asks({"faults": []}); P.look_page({k: stills[2] for k in range(1, 6)}, {k: st[2] for k in range(1, 6)}, ask); assert len(said) == 2


# ------------------------------------------------------------------ where they stand
def _body(tmp, name, w, h, edge=False, cut=False):
    p = str(tmp / (name + ".png")); w, h = 2 * w, 2 * h; im = np.zeros((h, w, 4), np.uint8); im[:, :] = (90, 120, 200, 255); im[0, :, 3] = 0; im[-h // 8:, w // 5:-w // 5 if not cut else w // 5, 3] = 0; cv2.imwrite(p, im); json.dump({"edges": ["bottom"] if edge else []}, open(p[:-4] + ".json", "w")); return p
FLOOR = lambda img, what: [0.0, 0.7, 1.0, 1.0] if "floor" in what else None

def test_nobody_floats_and_who_has_no_feet_stands_at_the_lower_edge(tmp_path):
    f = {"SON": _body(tmp_path, "SON", 200, 600), "BOSS": _body(tmp_path, "BOSS", 500, 600, True)}; st = {"pieces": [dict(SON, x=.3, y=.5), dict(BOSS, on="floor", x=.7, y=.8, tall=.4)], "twins": [], "do": []}; s = P.place(st, f, {}, "g.png", FLOOR); a, b = s["pieces"]
    assert a["y"] == pytest.approx(.88) and b["on"] == "lower edge" and b["y"] == P.UNDER and st["pieces"][0]["y"] == .5 and s["placed"]
    c = P.place({"pieces": [dict(BOSS, on="floor", what="roaring", x=.7, y=.8)]}, {"BOSS": _body(tmp_path, "CUT", 500, 600, cut=True)}, {}, "g.png", FLOOR); assert c["pieces"][0]["on"] == "lower edge" and json.dumps(c)      # cut straight at the belt, with ground left under it: he hung over the floor
    assert P.place(st, f, {}, "g.png", lambda *a: None)["pieces"][0]["y"] == P.FLOOR and P.place(st, f, {}, "g.png", lambda *a: 1 / 0)["pieces"][0]["y"] == P.FLOOR
    asked = []; late = lambda g, what: asked.append(what) or (FLOOR(g, what) if len(asked) > 1 else None); assert P.place(st, f, {}, "g.png", late)["pieces"][0]["y"] == a["y"] and len(set(asked)) == 2      # GROK 12: asked once more in other words ...
    assert any("NOT MEASURED" in n for n in P.place(st, f, {}, "g.png", lambda *a: None)["placed"]) and not any("NOT MEASURED" in n for n in s["placed"])      # ... then it is said
    assert P.place({"pieces": [dict(SON, x=.3, y=.93)]}, f, {}, "g.png", FLOOR)["pieces"][0]["y"] == .93      # where the paper is right it stays

def test_a_drawing_is_never_stretched_past_its_dots(tmp_path):
    f = {"BOSS": _body(tmp_path, "BOSS", 300, 500, True)}; s = P.place({"pieces": [dict(BOSS, x=.5, tall=.9, keys=[{"t": 1, "tall": 1.8}])]}, f, {}, "g", FLOOR); b = s["pieces"][0]; assert max(b["tall"], b["keys"][0]["tall"]) * 1920 <= 1.6 * 1000 + 2 and b["keys"][0]["tall"] == pytest.approx(2 * b["tall"], abs=.001) and "one step wider" in s["placed"][0]

def test_what_is_held_hangs_on_the_hand(tmp_path):
    f = {"SON": _body(tmp_path, "SON", 200, 600), "R": _body(tmp_path, "R", 60, 120)}; s = P.place({"pieces": [dict(SON, x=.5, y=.9), {"id": "R", "what": "a remote", "on": "SON left hand", "x": .1, "y": .1, "tall": .1}]}, f, {}, "g", FLOOR); assert "x" not in s["pieces"][1] and "y" not in s["pieces"][1]

def test_nothing_covers_a_face_but_what_is_meant_to(tmp_path):
    f = {"SON": _body(tmp_path, "SON", 200, 600), "COIN": _body(tmp_path, "COIN", 100, 100)}; st = {"pieces": [dict(SON, x=.5, y=.9, tall=.7), dict(COIN, x=.5, y=.27, tall=.12)], "do": []}; bx = {"SON": {"face": [.2, .02, .6, .2]}}; c = P.place(st, f, bx, "g", FLOOR)["pieces"][1]
    top, left, right, low = .2 + .7 * .02, .5 - .3 * .7 * 1.7778 / 3, .5 + .3 * .7 * 1.7778 / 3, .2 + .7 * .22; w = .06 * 1.7778; assert c["x"] - w > right or c["x"] + w < left or c["y"] - .06 > low or c["y"] + .06 < top
    st["do"] = [{"who": "COIN", "do": "covers"}]; assert P.place(st, f, bx, "g", FLOOR)["pieces"][1]["y"] == .27

def test_a_face_stands_above_the_captions_and_in_the_picture(tmp_path):
    f = {"BOSS": _body(tmp_path, "BOSS", 400, 600, True)}; b = P.place({"pieces": [dict(BOSS, x=.95, tall=.5)]}, f, {"BOSS": {"face": [.25, .05, .5, .35]}}, "g", FLOOR)["pieces"][0]; low = b["y"] - b["tall"] * .6; assert low <= P.WORDS_AT[0] + .01 and b["x"] < .7
    keyed = P.place({"pieces": [dict(SON, x=.5, y=.5, keys=[{"t": 1, "y": .5}])]}, {"SON": _body(tmp_path, "SON", 200, 600)}, {}, "g", FLOOR)["pieces"][0]; assert keyed["keys"][0]["y"] == keyed["y"]      # its way moves with it
