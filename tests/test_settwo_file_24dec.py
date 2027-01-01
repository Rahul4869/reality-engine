"""SET TWO (24 Dec 2026): the second long film in its file, whatifs/data/story/sets/set-two.json. It is read, it comes after set one, nothing holds it once the free machine draws, and it fits its people, its seven Shorts and our sounds. Offline only, nothing is paid."""
import json, os, re
import pytest
from whatifs import core, freemotion as FM, setplan as SPL, storyshort as ST, storysound as SS
from whatifs.storyshort import cast, first_list      # as they ship: its Shorts are those of the first list, not the five older stories tests/conftest.py gives the older tests

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

FILMS = ["dreams", "she-feels-it", "deleted", "double", "one-day-back", "photo-of-tomorrow", "the-powers"]
WAIT = {"balloon_squeak", "camera", "dog_paws", "duck", "goose", "horse_gallop", "message_ping", "ring_box", "rope_creak", "window_open"}      # asked for in the library's list, not in it yet: left out until they are
AIMS = ("story_aim", "voice")      # what a hand-written Short may do otherwise: said, never a stop

@pytest.fixture(scope="module")
def raw():
    with open(os.path.join(SPL.DOOR, "set-two.json"), encoding="utf-8") as f: return json.load(f)
@pytest.fixture(scope="module")
def p(raw): return SPL.read(raw)
@pytest.fixture(scope="module")
def one():
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: return json.load(f)
def film(name): return json.loads(ST._file(os.path.join("first", name + ".json")))
def shots(p): return ST.shots(p["film"]["script"])
def proven(monkeypatch): monkeypatch.setattr(FM, "on", lambda: True); monkeypatch.setattr(FM, "free_usd", lambda: 30.0); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 0.0)


def test_the_file_is_read_and_only_the_money_holds_it_until_the_machine_is_proven(p, one, monkeypatch):
    """And it is not set one told again: neither its question nor its opening nor its people's tie."""
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (SET_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    clock = SPL.planned(p["film"]["script"]); first = [SPL.read(one)]; assert p["id"] == "set-two" and p["hero"] == SPL.HERO == "YOU" and SPL.AIM_S[0] <= clock[-1]["end"] <= SPL.AIM_S[1]
    assert {c for c, _s in SPL.faults(p, before=first) if c not in AIMS} == {"money"}
    proven(monkeypatch); assert [(c, s) for c, s in SPL.faults(p, before=first) if c not in AIMS] == []

def test_the_files_give_set_one_first_and_set_two_after_it(p, setting, monkeypatch):
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (SET_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    for k, v in (("SET_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE")): setting(k, v)
    q = SPL.from_file(); assert q["id"] == "set-one"; SPL.keep(q); assert SPL.from_file() is None      # set one is the recipe (Job 61) and needs no machine; set two costs more than the most a film may without it
    proven(monkeypatch)
    q = SPL.from_file(); assert q["id"] == "set-two"; SPL.keep(q); r = SPL.current(); assert SPL.from_file() is None
    assert r["id"] in ("set-one", "set-two") and (r["id"] != "set-two" or r["film"]["script"]["beats"] == p["film"]["script"]["beats"])

def test_its_seven_films_are_those_of_the_first_list(raw, p):
    assert [(s["turn"], s["film"]) for s in raw["shorts"]] == list(enumerate(FILMS, 1)) and [s["title"] for s in p["shorts"]] == [film(n)["title"] for n in FILMS]
    assert all(set(s) == {"wave", "turn", "leaves", "film"} and s["leaves"] for s in raw["shorts"])

def test_its_people_are_letter_for_letter_those_of_set_one_and_of_the_shorts(raw, one):
    mine = {x["id"]: x for x in raw["figures"]}; old = {x["id"]: x for x in one["figures"]}; assert set(mine) == {"YOU", "MAYA", "BISCUIT", "LILY", "GRUBB", "MUM", "GRANDPA", "HAT"}
    for i in ("YOU", "MAYA", "BISCUIT", "LILY", "GRUBB", "MUM"): assert mine[i] == old[i], i
    for i, n in (("GRANDPA", "one-day-back"), ("HAT", "dreams")): x = next(y for y in film(n)["figures"] if y["id"] == i); assert [mine[i][k] for k in ("who", "voice", "words")] == [x[k] for k in ("who", "voice", "words")], i

OFF = [(10, "1.5")]      # (its shot, the beat of the Short): 25 Dec 2026, that Short was written anew after this paper. The paper needs the writer before SET_ON is ever TRUE; until then no set is made
def test_a_moment_of_a_short_is_a_beat_that_shows_the_same_people(p):
    """"from" says which beat of which Short is seen here from the long film's side."""
    n = 0; bad = []
    for k, x in enumerate(shots(p), 1):
        if not x["from"]: continue
        i, b = map(int, x["from"].split(".")); beat = film(FILMS[i - 1])["beats"][b - 1]; n += 1
        if not any(set(x["figures"]) & set(y["figures"]) or not x["figures"] and not y["figures"] for y in beat["shots"]): bad.append((k, x["from"]))
    assert bad == OFF and core.DEFAULTS["SET_ON"][0] == "FALSE" and n >= 35 and {x["from"].split(".")[0] for x in shots(p) if x["from"]} == set("1234567")

def test_it_draws_and_films_no_more_than_it_may_and_never_stands_long(raw, p):
    fs = p["film"]["script"]; every = [x for q in raw["film"]["parts"] for b in q["beats"] for x in b["shots"]]; clock = SPL.planned(fs)
    assert len(SPL.drawn(fs)) == 80 and len(SPL.clips(fs)) == 20 and all(len(x["figures"]) <= 3 for x in every)
    for x, y in zip(every, shots(p), strict=True):      # nothing of a picture is cut off when the file is read
        assert all((x.get(c) or "") == (y.get(c) or "") for c in ("start", "end", "act", "camera", "part", "crowd", "bubble", "wears", "same", "back")), x["start"][:60]
        assert "reverse" not in x and "like" not in x                           # the wide film knows "back" alone
    new = [c["start"] for x, c in zip(every, clock, strict=True) if not x.get("same")] + [clock[-1]["end"]]; assert max(b - a for a, b in zip(new, new[1:])) <= 12.05, "a picture that was not there before, every twelve seconds"

def test_the_answer_waits_for_the_last_two_minutes_and_is_planted_before(p):
    """Until then nobody says why he takes it and no picture shows what lies under him; but his word at the door, the dog's face and the rising basket are in plain sight, and one planted thing leads astray."""
    fs = p["film"]["script"]; clock = SPL.planned(fs); sec = clock[-1]["end"]; words = p["question"]["words"]; k = 0; early, late = [], []
    for b in fs["beats"]: at = clock[k]["start"]; k += len(b["shots"]); (early if at < sec - SPL.ANSWER_S else late).append(b)
    say = lambda bs: [" ".join(l["say"] for l in b["lines"]) for b in bs]; seen = [x["start"] for b in early for x in b["shots"]]
    assert not any(SPL.holds(words, t) for t in say(early)) and sum(SPL.holds(words, t) for t in say(late)) == 1
    assert not any("basket" in t and re.search(r"\bshoes\b|\bslipper\b", t) for t in seen), "the hoard is seen too early"
    assert "Stay." in [l["say"] for b in early for l in b["lines"]] and any("shoelace" in t and "palm" in t for t in seen)
    assert sum("lump" in t and "basket" in t for t in seen) >= 4 and any("holds ONE brown leather shoe behind her back" in t for t in seen) and any("ONE old black slipper in his mouth" in t for t in seen)

def test_every_sound_and_room_is_one_we_know(p):
    fs = p["film"]["script"]; have = set(SS.placed()); used = {h["what"] for b in fs["beats"] for h in b["sound"]["hits"]}; assert used <= have | WAIT, used - have - WAIT
    for b in fs["beats"]:
        r = b["sound"]["room"]; assert (not r or SS.place(r) in SS.library()) and len(b["sound"]["hits"]) <= 6
        for h in b["sound"]["hits"]: assert h["at"] < b["shots"][h["shot"] - 1]["seconds"] and h["what"] not in ("stop", "go"), h
    word = [k for k, b in enumerate(fs["beats"]) if [l["say"] for l in b["lines"]] == ["Stay."]]; assert len(word) == 1      # the music comes with the one word he could not say
    assert [b["sound"]["music"] for b in fs["beats"]] == ["out"] * word[0] + ["bed"] * (len(fs["beats"]) - word[0])
