"""LESSONS IN THE PIPELINE (24 Dec 2026; the owner's item 1268): what the desk learned by hand stands here as a rule or a check, so that the pipeline alone repeats no such mistake. Fake mode, no keys."""
import copy, datetime as dt, json, os
import pytest
from whatifs import core, storycold as COLD, storyshort as ST
from tests.test_follow1_cold import NOW, RAW, film, films, life      # noqa: F401
from tests.test_story_write import asked, raw      # noqa: F401 - fixture

@pytest.fixture(autouse=True)
def _on(setting): setting("PAUSED", "FALSE")

def pub(sid, n, **k):
    """A story Short that is public with n views, all of them from the feed."""
    film(sid, n, n, **k); core.store().update("Specials", "id", sid, {"yt_id": "yt" + sid})


# ------------------------------------------------------------------ 1. nobody was shown it: that is not "they left"
@pytest.mark.parametrize("feed, said", [(2, "never"), (15, "never"), (99, "never"), (100, "left"), (899, "left")])
def test_a_film_that_almost_nobody_was_shown_was_not_left(feed, said): life("A", feed, feed + 5); assert COLD.feed(core.store().rows("Lifetime")[0]) == said

def test_three_films_shown_to_almost_nobody_change_no_story():
    for i, n in enumerate((15, 14, 8)): film(f"SH{i}", n, n, i=i)
    assert COLD.plan() == COLD.NONE and "AND THEY LEFT" not in ST.ask_words()

def test_and_he_is_told_so_in_the_same_words(monkeypatch):
    from whatifs import notify as NT
    said = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: said.append(text)); film("SH0", 15, 15); assert COLD.tell(NOW) == 1 and "to almost nobody yet" in said[0] and "(15 views)" in said[0]


# ------------------------------------------------------------------ 2. the second form plays in one place, and that is no fault there
def test_one_place_breaks_a_story_of_form_a_and_none_of_form_b(setting):
    r = raw(); r["places"] = r["places"][:1]; spot = r["places"][0]["id"]
    for b in r["beats"]:
        b["place"] = spot
        for x in b["shots"]: x.pop("place", None)
    st = ST.read(r); codes = lambda: {c for c, _s in ST.faults(st)}; assert "one_room" in codes(); setting("STORY_FORM", "B"); assert not codes() & {"one_room", "places", "situations"}


# ------------------------------------------------------------------ 5, 10, 11, 12. the rule book
def test_the_book_says_what_the_owner_and_the_readers_taught():
    book, crit = ST._file("STORY_BRAIN.md"), ST._file("CRITIQUE.md")
    assert "never built that way again" not in book and "One film is a hint, never a rule. Avoid a way of building a beat only when viewers left at it in two or more of our films with 900 views or more." in book
    assert "- the viewer would have to READ a phone or a slip of paper to understand it: let the message fly as a thing, or be spoken. And first the joy of the power, then its price." in book.split("## 3. BUILD")[0].split("## 2.")[1]
    assert "- THE LOST ORANGE SOCK lies or hangs somewhere once in every film" in book.split("## 4.")[0].split("HIS ONE WEAKNESS")[1]
    assert crit.rstrip().endswith("two comparisons in one line; a sight nobody can picture.") and "facts read over pictures while nothing happens to YOU" in crit


# ------------------------------------------------------------------ 6, 7. a memory that counts, and the first seconds
def test_what_all_our_films_say_is_counted_new_each_time_from_three_films_on(monkeypatch):
    from whatifs import community as COM
    monkeypatch.setattr(COM, "fetch_comments", lambda *a, **k: [])
    for i, n in enumerate((900, 3000, 899)): pub(f"SH{i}", n, i=i, well="LOVE")
    assert "COUNTED OVER ALL" not in ST.came_back()                      # 899 is not fully tried: two are no count
    pub("SH3", 20000, i=3, well="LOVE"); pub("SH4", 5000, i=4, well="SAVING"); w = ST.came_back(); line = next(x for x in w.splitlines() if x.startswith("COUNTED OVER ALL"))
    assert "a hint, never a rule" in line and "well LOVE: 3 films, middle views 3,000" in line and "SAVING" not in line

def test_the_share_that_stayed_past_the_first_seconds_reaches_the_writer(monkeypatch):
    from whatifs import community as COM, lifetime as LIFE
    monkeypatch.setattr(COM, "fetch_comments", lambda *a, **k: []); monkeypatch.setattr(LIFE, "standin", lambda r: {"glance": 71, "at3": 58} if r["video_key"] == "SH1" else {"glance": 99, "at3": 99})
    pub("SH0", 299, i=0); pub("SH1", 300, i=1); w = ST.came_back(); assert "of 100 viewers 71 watched past the first moment, 58 were there at second 3" in w and "99" not in w.split("counted")[0].replace("299", "")


# ------------------------------------------------------------------ 8. the mix the book asks for can be obeyed
def _told(n, **k):
    for i in range(n): ST.keep(dict(ST.read(copy.deepcopy(RAW)), id=f"m{len(ST.rows())}", title=f"m{len(ST.rows())}", **k), f"M{len(ST.rows())}")

def test_a_story_says_how_it_is_built():
    assert ST.read(dict(raw(), built="rule"))["built"] == "rule" and ST.read(dict(raw(), built="chain"))["built"] == "chain" and "built" not in ST.read(dict(raw(), built="x")) and "built" not in ST.read(raw())
    assert '"built": ' in ST.form() and all(x.get("built") in ("rule", "chain") for x in _ready()) and any(x["built"] == "rule" for x in _ready())

def test_four_rule_stories_among_the_last_nine_and_the_next_is_built_otherwise(monkeypatch):
    monkeypatch.setattr(ST, "first_list", lambda: [])      # what lies ready is counted too (GAP A row 2): here nothing does
    _told(3, built="rule"); assert "NOT THIS TIME" not in ST.ask_words(); _told(1, built="rule"); assert "NOT THIS TIME: 4 of our last 4 stories were built on a rule whose catch is the twist" in ST.ask_words()
    _told(6); assert "whose catch is the twist: tell" not in ST.ask_words()      # only three of the last nine are left

def test_four_that_end_with_her_and_somebody_else_finds_him(monkeypatch):
    monkeypatch.setattr(ST, "first_list", lambda: [])
    st = ST.read(copy.deepcopy(RAW)); st["figures"][0]["id"] = "MAYA"; st["beats"][-1]["figures"] = ["MAYA"]
    for i in range(4): ST.keep(dict(st, id=f"y{i}", title=f"y{i}"), f"Y{i}")
    assert "NOT THIS TIME: 4 of our last 4 stories end with him and MAYA" in ST.ask_words()

def _ready():
    here = os.path.join(ST.DATA, "first"); return [json.load(open(os.path.join(here, x), encoding="ascii")) for x in json.loads(ST._file("first.json"))["stories"]]

def test_the_writer_is_told_that_a_trouble_is_felt_in_the_body_and_then_soothed_and_that_the_picture_is_the_answer():
    book = " ".join(ST.book().split()); assert "THE BODY FEELS IT, THEN THE BODY IS SOOTHED" in book and "Never pain without relief, never relief without a new question" in book and "SOUND OFF: is the trouble understood from the picture alone? PICTURE OFF:" in book
