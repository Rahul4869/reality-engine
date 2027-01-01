"""A story refused for its price is never thrown away (help desk 4, 25 Dec 2026): in a practice life on the live settings 79 of 92 written stories were lost to a number. The code thins it, or it waits on the shelf for a month with room."""
import collections, copy, json, os
import pytest
import time_machine
from whatifs import core, storyrun as RUN, storyshort as ST, storytake as TK
from whatifs.storyshort import first_list as shipped, cast as shipped_cast      # the conftest swaps both for the older ones
from tests.test_story_write import asked, raw      # noqa: F401 (a fixture)

@pytest.fixture(autouse=True)
def money(setting, monkeypatch):
    monkeypatch.setattr(RUN, "LOOK_TOK", (6000, 300))      # a road that rests, counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, a third dearer, and fewer stories fit the two lowest ceilings
    setting("STORY_FILM_MAX_INR", less(core.DEFAULTS["STORY_FILM_MAX_INR"][0]))      # the ceiling as it ships; the older tests know none

def paper(name):
    """THE BOSS as it was on 24 Dec 2026: the story is written anew since, and what is tested here is the thinning, not the story."""
    with open(os.path.join(os.path.dirname(__file__), "data", f"{name}_24dec.json"), encoding="utf-8") as f: return ST.read(json.load(f))
def size(st): return len(ST.pictures(st)), len(ST.filmed(st))
def over(st): return RUN.dear(*size(st), bool(st.get("id")))
def less(most): return str(round(float(most) - sum(x["inr"] for x in RUN.lines([]) if x["key"] in RUN.WRITTEN), 2))      # a written story is not charged for its writing (test_written_25dec.py): the same squeeze is a ceiling lower by that
def nine_and_eight():
    """THE BOSS with one more picture of its own and one more clip: 9 and 8."""
    st = copy.deepcopy(paper("boss")); xs = ST.shots(st)
    for k, x in enumerate(xs, 1):
        if x.get("take") and x["figures"] and not x.get("layers") and 1 < x["seconds"] <= ST.FROZEN_S and size(st) != (9, 8):
            for c in ("take", "same", "near", "flip", "light", "reverse"): x.pop(c, None)
    assert size(st) == (9, 8), size(st); return st
def codes(st): return collections.Counter(c for c, _s in ST.faults(st) if c not in ("price", "pictures", "clips"))

def test_nine_pictures_and_eight_clips_come_out_inside_the_price_with_the_first_the_turn_and_the_end_untouched():
    st = nine_and_eight(); was = copy.deepcopy(st); assert over(st) > 0; two, did = TK.thinned(st)
    assert over(two) == 0 and did and st == was, "the story it was given stays as it is"
    a, b = ST.shots(st), ST.shots(two); assert len(a) == len(b) and a[0] == b[0] and a[-1] == b[-1]
    turn = {st["mood"]["turn_beat"], st["one_question"]["answered"]}
    for k, beat in enumerate(st["beats"], 1):
        if k in turn: assert beat["shots"] == two["beats"][k - 1]["shots"], k
    assert [x for x in a if x["hero"]] == [x for x in b if x["hero"]] and not codes(two) - codes(st), "nothing new is wrong with it"
    assert [l["say"] for l in ST.spoken(st)] == [l["say"] for l in ST.spoken(two)] and ST.seconds(st) == ST.seconds(two)

def test_a_story_that_fits_is_not_changed_by_a_letter():
    for st in shipped():
        if not over(st): two, did = TK.thinned(st); assert two == st and did == [], st["id"]

@pytest.mark.parametrize("most", ["430", "410", "395"])
def test_every_shipped_story_that_can_be_thinned_keeps_what_its_ending_needs(setting, most):
    setting("STORY_FILM_MAX_INR", less(most)); n = 0
    for st in shipped():
        if not over(st): continue
        two, did = TK.thinned(st)
        if two is None: continue
        n += 1; assert over(two) == 0 and not codes(two) - codes(st), st["id"]
        ln = ST.shots(st); last = ln[-1]; kept = {1, len(ln), ST.base(st, len(ln))} | {next(k for k, x in enumerate(ln, 1) if f in x["figures"]) for f in last["figures"]}; assert all(ST.shots(two)[k - 1] == ln[k - 1] for k in kept), st["id"]
    assert n >= 4, n      # 5 until the stories were mended on 25 Dec 2026: fewer are too dear now

def test_the_cheapest_way_comes_first_and_it_stops_as_soon_as_the_price_fits():
    st = nine_and_eight(); two, did = TK.thinned(st); p, c = size(st); q, d = size(two)
    assert c - d >= 1 and RUN.dear(q, d + 1, True) > 0 or RUN.dear(q + 1, d, True) > 0      # one step less would not have been enough
    moved = [b for a, b in zip(ST.shots(st), ST.shots(two)) if a != b]; assert moved and all(x["take"] == "picture" for x in moved)
    for x in moved: ways = TK.moves(x["camera"], {"at": [0.5, 0.5], "zoom": 1.0}, x["seconds"]); assert ways[0]["zoom"] != ways[-1]["zoom"] or ways[0]["at"] != ways[-1]["at"] or len(ways) > 2, "a picture nobody moves is no shot"

def test_a_closer_cut_names_whom_it_goes_to_and_says_so_in_its_own_words(setting):
    setting("STORY_FILM_MAX_INR", less("340")); near = []
    for st in shipped():
        two, _did = TK.thinned(st)
        for a, b in zip(ST.shots(st), ST.shots(two) if two else []):
            if b.get("near") and not a.get("near"): near.append((st["id"], b)); assert b["same"] and b["near"] in b["start"] and b["near"] in b["end"] and a["place"] == ST.shots(two)[b["same"] - 1]["place"] and set(a["figures"]) <= set(ST.shots(two)[b["same"] - 1]["figures"])
    assert near

# ------------------------------------------------------------------ on the road
@pytest.fixture
def wide(asked, setting, monkeypatch):
    """A writer whose every story is 9 pictures and 8 clips, and stays so after its rewrite."""
    setting("STORY_ON", "TRUE"); setting("STORY_SECOND_READER_ON", "TRUE"); setting("STORY_FILM_MAX_INR", "410"); monkeypatch.setattr(ST, "first_list", lambda: []); st = nine_and_eight(); st.pop("id"); asked.say["story_writer"] = [st]; asked.say.update({r: [{}] for r in ("story_reader", "story_words", "story_draw", "story_retell")}); asked.say["story_retell"] = ["a man at his desk"]; return asked

def test_a_story_too_dear_is_thinned_and_written_not_refused(wide):
    assert RUN.dear(9, 8) > 0; st, notes = ST.write("SHX1"); assert over(st) == 0 and ST.rows("refused") == [] and any("thinned" in n for n in notes)
    assert "story_reader" in [r for r, _s, _p in wide.log], "it is read once more as it will be filmed"

def test_one_that_cannot_be_thinned_lies_on_the_shelf_until_a_month_has_room(wide, setting, monkeypatch):
    setting("STORY_FILM_MAX_INR", "300")
    with pytest.raises(ST.Held, match="shelf"): ST.write("SHX2")
    assert ST.rows("refused") == [] and len(ST.rows("ahead")) == 1 and ST.first() is None
    assert ST._room() == core.S("STORY_AHEAD_N", int) and ST.ready_n() == 0, "it takes no place on the shelf and is no story that lies ready"
    setting("STORY_FILM_MAX_INR", "600"); got = ST.first(); assert got and size(got) == (9, 8)      # whole, as it was written

def test_a_thinned_story_whose_reader_finds_a_hole_waits_whole(wide):
    wide.say["story_reader"] = [{"nowhere": [{"beat": 4, "what": "the bell comes from nowhere"}]}]
    with pytest.raises(ST.Dear, match="shelf"): ST.write("SHX3")
    assert ST.rows("refused") == [] and [size(json.loads(r["json"])) for r in ST.rows("ahead")] == [(9, 8)]

def test_a_story_told_already_is_refused_and_the_next_order_names_it(wide):
    ST.keep(dict(paper("boss"), id="boss"), "SH1")
    with pytest.raises(ST.Held, match="again"): ST.write("SHX4")
    assert len(ST.rows("refused")) == 1 and ST.rows("ahead") == [] and paper("boss")["title"] in ST.ask_words().split("REFUSED LATELY")[1]

@pytest.mark.parametrize("day, clips_less", [("2026-12-31T08:00:00Z", 0), ("2027-01-01T08:00:00Z", 1)])      # Google's prices step on 1 January 2027: the same ceiling then carries one clip less
def test_a_story_of_the_shelf_is_moved_by_the_camera_when_the_month_carries_a_clip_less(setting, monkeypatch, day, clips_less):
    with time_machine.travel(day, tick=True): _moved_by_the_camera(setting, monkeypatch, clips_less)

def _moved_by_the_camera(setting, monkeypatch, clips_less):
    monkeypatch.setattr(ST, "first_list", lambda: []); st = dict(paper("boss"), title="What If Your Aunt Could Weigh Lies?"); st.pop("id"); ST.keep(st, "SHA1", (), None, "ahead"); setting("STORY_FILM_MAX_INR", less("470")); assert size(ST.first()) == (size(st)[0], size(st)[1] - clips_less)
    setting("STORY_FILM_MAX_INR", less("435")); got = ST.first(); assert over(dict(st, id="x")) > 0 and got and over(got) == 0 and size(got)[0] == size(st)[0] and size(got)[1] < size(st)[1]
    core.store().append(ST.TAB, [{"ts": "2026-12-25T00:00:00Z", "kind": "paid", "id": f"{got['id']}|paid", "short_id": "SH1", "json": "{}"}]); assert ST.shots(ST.first()) == ST.shots(got), "begun with a clip fewer, it goes on with a clip fewer"
    assert [x["start"] for x in ST.shots(got)] == [x["start"] for x in ST.shots(st)]      # no word of it is new: nobody has to read it again
