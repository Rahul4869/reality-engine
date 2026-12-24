"""Board row 6b (24 Dec 2026): a new story whose title is nearly the one of a story that was told or waits its turn is refused, and a story that calls one place by two names is told so. Offline, Rs 0."""
import copy, itertools, json, os
import pytest

from whatifs import core, storysame as SAME, storyshort as ST

def ready():
    """Every story of the first list as its file has it, those no longer named there too."""
    d = os.path.join(ST.DATA, "first"); return [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in sorted(os.listdir(d))]

READY = ready(); SHIPPED = ST.first_list

@pytest.fixture(autouse=True)
def as_it_ships(old_stories, monkeypatch): monkeypatch.setattr(ST, "first_list", SHIPPED)      # the older tests know five other stories (conftest.old_stories)

def st(title, other="", sid="new-one", **k): return {"id": sid, "title": title, "other_title": other, **k}
def told(sid, title, kind="story", **k): core.store().append(ST.TAB, [{"id": sid, "kind": kind, "title": title, "short_id": f"SH{sid}", "json": json.dumps(dict(title=title, **k))}])


# ------------------------------------------------------------------ titles
@pytest.mark.parametrize("a,b", [
    ("What If Every Lie Made You Float?", "What If You Floated Every Time You Lied?"),
    ("What If Your Phone Showed Tomorrow's Photos?", "What If You Could See Tomorrow's Photos?"),
    ("What If You Woke Up 100 Feet Tall?", "What If You Were 100 Feet Tall?"),
    ("What If You Read Minds And Only Your Dog Thought Of You?", "What If You Could Read Minds?"),
    ("What If Your Ex Got Every Message You Deleted?", "What If Your Ex Got Every Message You Ever Deleted?"),
    ("What If You Could Stop Time?", "What if you stopped time for a day"),
    ("What If She Could Feel Everything You Feel?", "What If Your Girlfriend Felt Everything You Feel?")])
def test_nearly_the_same_title_is_seen_whatever_its_order_and_its_small_words(a, b): assert SAME.near(a, b) and SAME.near(b, a)

@pytest.mark.parametrize("a,b", [
    ("What If You Could Stop Time?", "What If You Could Read Minds?"),
    ("What If You Woke Up Invisible?", "What If You Woke Up 100 Feet Tall?"),
    ("What If Your Boss Had To Take Your Orders?", "What If Your Ex Got Every Message You Deleted?"),
    ("What If You Had Three Wishes To Give Away?", "What If You Could Give Away One Memory?"),
    ("What If You Saw The Reply Before You Sent The Text?", "What If Every Text You Deleted Was Sent Tonight?"),
    ("", "What If You Could Stop Time?"), ("What If You?", "What If You Could?")])
def test_another_story_keeps_its_title(a, b): assert not SAME.near(a, b)

def test_no_two_finished_stories_of_ours_are_near_each_other():
    for x, y in itertools.combinations(READY, 2):
        for a, b in itertools.product((x["title"], x.get("other_title")), (y["title"], y.get("other_title"))): assert not SAME.near(a, b), (a, b)

def test_told_waiting_ready_and_public_ones_all_count_and_a_story_is_never_near_itself():
    assert SAME.title(st("What If Every Lie Made You Float?", sid="float")) == ""                                     # its own file in the first list
    assert SAME.title(st("What If You Floated Whenever You Lied?")) == "What If Every Lie Made You Float?"            # ready and not told
    told("snow", "What If It Snowed In Your Bedroom?"); told("moon", "What If The Moon Followed You Home?", "ahead", other_title="What If You Were Friends With The Moon?")
    assert SAME.title(st("What If Your Bedroom Snowed In?")) and SAME.title(st("What If The Moon Was Your Friend?")) == "What If You Were Friends With The Moon?"
    assert SAME.title(st("What If Bread Could Sing?", "What If The Moon Followed You?")) == "What If The Moon Followed You Home?"      # its second title is shown one day too (storycold)
    assert SAME.title(st("What If The Moon Followed You Home?", sid="moon")) == ""
    core.store().append("Specials", [{"id": "SHOLD", "kind": "short", "title": "What If Your Shadow Had A Job?", "yt_id": "v1", "status": "POSTED"}, {"id": "SHNO", "kind": "short", "title": "What If Rain Fell Up?", "yt_id": "", "status": "HELD (x)"},
                                     {"id": "SHME", "kind": "short", "title": "What If Bread Could Sing?", "yt_id": "v2", "status": "POSTED", "slate": ST.MARK + "bread"}])
    assert SAME.title(st("What If Your Shadow Got A Job?")) and SAME.title(st("What If The Rain Fell Up?")) == "" == SAME.title(st("What If Bread Could Sing?", sid="bread"))      # nobody saw the second one

def test_a_title_of_our_earlier_channel_stops_no_story():
    core.set_setting("JUDGE_FROM", "2026-12-26T00:00:00Z"); core.store().append("Specials", [{"id": f"SH{i}", "kind": "short", "title": t, "yt_id": i, "status": "POSTED", "ts": at} for i, t, at in (("o", "What If Bread Could Sing?", "2026-10-01T00:00:00Z"), ("n", "What If Rain Fell Up?", "2026-12-28T00:00:00Z"))])
    assert SAME.title(st("What If Your Bread Could Sing?")) == "" and SAME.title(st("What If The Rain Fell Up?"))

def test_the_next_film_of_a_hit_keeps_its_promise_and_is_told_when_it_bears_the_very_same_title():
    told("snow", "What If It Snowed In Your Bedroom?", other_title="What If Your Bedroom Had A Winter?"); core.store().append("Specials", [{"id": "SHS", "kind": "short", "title": "What If It Snowed In Your Bedroom?", "yt_id": "v1", "slate": ST.MARK + "snow"}])
    kin = [{"id": "snow", "title": "What If It Snowed In Your Bedroom?", "kin": True}]; new = st("What If It Snowed In Your Bedroom Again Tonight?", "What If Your Bedroom Had A Second Winter?"); empty = {"places": [], "beats": []}
    core.store().append("Specials", [{"id": "SHZ", "kind": "short", "title": "What If It Snowed In Your Bedroom?", "yt_id": "v3"}]); assert SAME.faults(new | empty, [dict(kin[0], short="SHZ")]) == []      # its row without the story's name
    core.store().update("Specials", "id", "SHZ", {"yt_id": ""})
    assert SAME.faults(new | empty, kin) == [] and SAME.title(new) != ""      # nobody asked for a next film: then it is told already
    got = SAME.faults(st("What if it snowed in YOUR bedroom") | empty, kin); assert [c for c, _say in got] == ["title"] and "What If It Snowed In Your Bedroom?" in got[0][1] and "title" not in ST.BROKEN      # a hit's next film is never lost to its title

def test_an_idea_row_and_a_row_that_cannot_be_read_are_no_story():
    core.store().append(ST.TAB, [{"id": "q", "kind": "idea", "title": "What If Bread Could Sing?", "json": "{}"}, {"id": "w", "kind": "story", "title": "What If Cats Paid Rent?", "json": "{broken"}])
    assert SAME.title(st("What If Bread Could Sing?")) == "" and SAME.title(st("What If Your Cat Paid The Rent?")) == "What If Cats Paid Rent?"


# ------------------------------------------------------------------ places
def places(*p): return {"places": [{"id": i, "words": w} for i, w in p], "beats": [{"shots": [{"place": i} for i, _w in p]}]}

@pytest.mark.parametrize("a,b", [
    (("HALL", "a narrow hallway with a red carpet and one warm lamp"), ("CORRIDOR", "a narrow corridor, a red carpet, a warm lamp on the wall")),
    (("LOUNGE", "a small cozy lounge with a gray sofa, evening light"), ("LIVING_ROOM", "a cozy living room, a gray sofa, evening light")),
    (("BATHROOM", "a small white bathroom, morning"), ("WASHROOM", "the washroom, white tiles, morning sun")),
    (("HALL", "a hallway"), ("CORRIDOR", "a long dark corridor, blue doors"))])
def test_one_place_by_two_names_is_seen(a, b):
    s = places(a, ("STREET", "a sunny street of small houses"), b); assert [x[:2] for x in SAME.places(s)] == [(a[0], b[0])] and SAME.rooms(s) == {a[0]: a[0], "STREET": "STREET", b[0]: a[0]}

def test_one_room_from_two_sides_counts_once_and_is_no_fault():
    by = {x["id"]: ST.read(copy.deepcopy(x)) for x in READY}; r = SAME.rooms(by["float"]); assert len({r[i] for i in ("TABLE", "CEILING", "ROOM")}) == 1; r = SAME.rooms(by["double"]); assert r["PARK"] == r["TULIPS"]
    r = SAME.rooms(by["stop-time"]); assert r["BRIDGE"] != r["BANK"]; r = SAME.rooms(by["deleted"]); assert r["ROOM"] != r["HERROOM"]
    s = places(("KITCHEN", "a bright kitchen with a wooden table"), ("LATER", "the same kitchen a year later, empty")); assert SAME.rooms(s)["LATER"] == "KITCHEN"
    for x in by.values(): assert SAME.places(x) == [], x["id"]

@pytest.mark.parametrize("a,b", [
    (("ROOM", "a small bedroom at night in warm lamplight, a wide open window"), ("HERROOM", "a cozy bedroom at night in warm lamplight, a bed with a white blanket, a wide open window")),
    (("KITCHEN", "a bright kitchen with a wooden table"), ("BAKERY", "a small bakery with a wooden table, bright")),
    (("HALL", "a small concert hall seen from the stage, rows of dark seats"), ("HALLWAY", "a dark hallway with an open front door")),
    (("OFFICE", "a big dark office with a heavy desk"), ("DESKS", "a light open office, plants, the city behind the glass")),
    (("STREET", "a sunny street of small cream houses"), ("ROOFS", "the red roofs of a sunny town from above"))])
def test_two_places_that_only_share_a_word_stay_two(a, b): assert SAME.rooms(places(a, b)) == {a[0]: a[0], b[0]: b[0]}

def test_a_place_no_shot_uses_is_not_asked(): s = places(("HALL", "a narrow hallway, a red carpet")); s["places"].append({"id": "CORRIDOR", "words": "a narrow corridor, a red carpet"}); assert SAME.places(s) == []


# ------------------------------------------------------------------ what the story check adds
def test_the_writer_reads_both_in_plain_words_and_a_near_title_holds_a_story():
    s = dict(places(("HALL", "a narrow hallway with a red carpet"), ("CORRIDOR", "a narrow corridor with a red carpet")), **st("What If You Floated Whenever You Lied?")); got = dict(SAME.faults(s))
    assert set(got) == {"place", "again"} and "HALL and CORRIDOR" in got["place"] and "one id" in got["place"] and "What If Every Lie Made You Float?" in got["again"] and "other_title" in got["again"]
    assert "again" in ST.BROKEN and "place" not in ST.BROKEN and len(ST.broken(SAME.faults(s))) == 1

def test_a_finished_story_of_ours_is_not_held_by_it_and_a_tab_that_cannot_be_read_holds_nothing(monkeypatch):
    for x in READY: assert not ST.broken(SAME.faults(ST.read(copy.deepcopy(x)) | {"id": x["id"]})), x["id"]
    monkeypatch.setattr(ST, "rows", lambda *a: 1 / 0); assert SAME.faults(st("What If Bread Could Sing?") | {"places": [], "beats": []}) == []
