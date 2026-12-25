"""Row 20 (24 Dec 2026): a hit's next films keep its people, its power, its place and its promise and bring a new event; a well leads from a hit, not from a passed test."""
import copy
import pytest
from whatifs import core, storyshort as ST
from tests.test_story_write import raw, asked, shorts      # noqa: F401 (a fixture)

def hit(v=26000, sid="SH1", **k):
    st = ST.read(raw()) | k; ST.keep(st, sid); shorts(id=sid, yt_id="yt" + sid, title=st["title"]); core.store().append("Ladder", [{"id": sid, "yt_id": "yt" + sid, "v48": str(v)}]); return st

def nxt(**k):
    """The next film of raw(): the same people and power, other words."""
    x = copy.deepcopy(raw()); n = 0; x["core"].update(want="one quiet birthday without a phone", choice="he hides every charger himself", ending="the whole street sings under one candle")
    for b in x["beats"]:
        for l in b["lines"]: n += 1; l["say"] = " ".join(f"{w}{chr(97 + n % 26)}" for w in l["say"].split())
    return x | k

def test_the_next_film_of_a_hit_keeps_its_people_power_place_and_promise_and_brings_a_new_event():
    st = hit(); w = ST.ask_words({"after": "SH1", "title": st["title"]}); told = w.split("ALREADY TOLD")[1].split("\n\n")[0] if "ALREADY TOLD" in w else ""
    assert "KEEP" in w and "a new event" in w and "Another power" not in w and "other people round him" not in w
    assert st["power"] in w and st["rule"] in w and st["title"] in w and ST.spoken(st)[0]["say"] in w and ST.spoken(st)[-1]["say"] in w      # what happened in it is known, so that it does not happen again
    assert all(f["words"] in w and f"{f['id']}, who '{f['who']}'" in w for f in st["figures"])
    assert st["title"] not in told and "SHAPES THAT BROKE OUT" not in w      # not on the list of what is never told again; and it moves as the hit moved

def test_a_film_of_others_that_is_no_story_of_ours_is_followed_by_its_title_alone():
    w = ST.ask_words({"after": "OLD1", "title": "What If Rain Fell Upwards?"}); assert "What If Rain Fell Upwards?" in w and "KEEP" not in w and "SHAPES THAT BROKE OUT" in w

def test_the_same_power_does_not_hold_the_next_film_of_a_hit_but_the_same_words_do(asked):
    st = hit(); order = {"after": "SH1", "title": st["title"]}
    asked.say["story_writer"] = [nxt()]; two, _n = ST.write("SH2", order); assert two["power"] == st["power"]
    prompt = next(p for r, _s, p in asked.log if r == "jury"); assert "the next film of it on purpose" in prompt
    asked.say["story_writer"] = [raw()]
    with pytest.raises(ST.Held, match="again"): ST.write("SH3", order)                 # the hit itself once more
    asked.say["story_writer"] = [nxt()]
    with pytest.raises(ST.Held, match="again"): ST.write("SH4")                        # without the order the same power is a story told before

def test_the_third_film_may_keep_the_power_of_the_first_two(asked):
    st = hit(); order = {"after": "SH1", "title": st["title"]}; asked.say["story_writer"] = [nxt()]; two, _n = ST.write("SH2", order); ST.keep(two, "SH2")
    three = nxt(); three["core"].update(want="a seat beside her on the night train", choice="he gives the window away", ending="both wake up at the sea")
    for b in three["beats"]:
        for l in b["lines"]: l["say"] = " ".join("q" + w for w in l["say"].split())
    asked.say["story_writer"] = [three]; assert ST.write("SH3", order)[0]["power"] == st["power"]

def test_a_well_leads_from_a_hit_and_a_passed_test_is_a_note(setting):
    hit(5200, well="BELONGING"); assert ST.lead() == "" and "(passed)" in ST.came_back()
    hit(20500, "SH2", id="b", well="SAVING"); assert ST.lead() == "SAVING"
    setting("HIT_VIEWS", "30000"); assert ST.lead() == ""
