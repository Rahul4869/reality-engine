"""SET ONE (24 Dec 2026): the first long film in its file, whatifs/data/story/sets/set-one.json. It is read, nothing holds it once the free machine draws, and it fits its people, its six Shorts and our sounds. Offline only, nothing is paid."""
import json, os, re
import pytest
from whatifs import freemotion as FM, setplan as SPL, storyshort as ST, storysound as SS

FILMS = ["invisible", "hundred-feet-tall", "read-minds", "boss", "stop-time", "take-back"]
WAIT = {"button_click", "child_laugh", "dog_paws", "flag", "gulls", "gulp", "hug_cloth", "mosquito", "phone_down", "tiles_slide", "wind_gust", "window_rattle", "yell_far"}      # asked for in the library's list of 24 Dec 2026, not in it yet: left out until they are
AIMS = ("story_aim",)      # what a hand-written Short may do otherwise: said, never a stop

@pytest.fixture(scope="module")
def raw():
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: return json.load(f)
@pytest.fixture(scope="module")
def p(raw): return SPL.read(raw)
@pytest.fixture(scope="module")
def cast():
    with open(os.path.join(os.path.dirname(os.path.normpath(SPL.DOOR)), "cast", "cast.json"), encoding="utf-8") as f: return {x["id"]: x for x in json.load(f)["figures"]}
def film(name): return json.loads(ST._file(os.path.join("first", name + ".json")))
def shots(p): return ST.shots(p["film"]["script"])
def proven(monkeypatch): monkeypatch.setattr(FM, "on", lambda: True); monkeypatch.setattr(FM, "free_usd", lambda: 30.0); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 0.0)


def test_the_file_is_read_and_only_the_money_holds_it_until_the_machine_is_proven(p, monkeypatch):
    clock = SPL.planned(p["film"]["script"]); assert p["id"] == "set-one" and p["hero"] == SPL.HERO == "YOU" and SPL.AIM_S[0] <= clock[-1]["end"] <= SPL.AIM_S[1]
    assert {c for c, _s in SPL.faults(p) if c not in AIMS} == {"money"}
    proven(monkeypatch); assert [(c, s) for c, s in SPL.faults(p) if c not in AIMS] == []

def test_it_is_taken_from_its_file_and_comes_back_whole_from_its_rows(p, setting, monkeypatch):
    for k, v in (("SET_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE")): setting(k, v)
    assert SPL.from_file() is None                                              # what it costs without the machine is over the most a film may cost
    proven(monkeypatch); q = SPL.from_file(); assert q["id"] == "set-one"
    SPL.keep(q); r = SPL.current(); assert (SPL.from_file() or {}).get("id") != "set-one" and r["film"]["script"]["beats"] == p["film"]["script"]["beats"] and [s["film"] for s in r["shorts"]] == FILMS

def test_its_six_films_are_those_of_the_first_list(raw, p):
    assert [(s["turn"], s["film"]) for s in raw["shorts"]] == list(enumerate(FILMS, 1)) and [s["title"] for s in p["shorts"]] == [film(n)["title"] for n in FILMS]
    assert all(set(s) == {"wave", "turn", "leaves", "film"} and s["leaves"] for s in raw["shorts"])

def test_its_people_are_letter_for_letter_those_of_the_cast(raw, cast):
    mine = {x["id"]: x for x in raw["figures"]}; assert set(mine) == {"YOU", "MAYA", "BISCUIT", "LILY", "GRUBB", "MUM", "PAINTER", "DRIVER"}
    for i in ("YOU", "MAYA", "BISCUIT", "LILY", "GRUBB"): assert all(mine[i].get(k) == cast[i].get(k) for k in ("id", "who", "voice", "words", "animal")), i
    for i, n in (("MUM", "take-back"), ("PAINTER", "stop-time"), ("DRIVER", "stop-time")): x = next(y for y in film(n)["figures"] if y["id"] == i); assert [mine[i][k] for k in ("who", "voice", "words")] == [x[k] for k in ("who", "voice", "words")], i

def test_a_moment_of_a_short_is_a_beat_that_shows_the_same_people(p):
    """"from" says which beat of which Short is seen here from the long film's side."""
    n = 0
    for k, x in enumerate(shots(p), 1):
        if not x["from"]: continue
        i, b = map(int, x["from"].split(".")); beat = film(FILMS[i - 1])["beats"][b - 1]; n += 1
        assert any(set(x["figures"]) & set(y["figures"]) or not x["figures"] and not y["figures"] for y in beat["shots"]), f"shot {k} is not beat {b} of {FILMS[i - 1]}"
    assert n >= 35

def test_it_draws_and_films_no_more_than_it_may(raw, p):
    fs = p["film"]["script"]; every = [x for q in raw["film"]["parts"] for b in q["beats"] for x in b["shots"]]
    assert len(SPL.drawn(fs)) == 77 and len(SPL.clips(fs)) == 20 and all(len(x["figures"]) <= 3 for x in every)
    for x, y in zip(every, shots(p), strict=True):      # nothing of a picture is cut off when the file is read
        assert all((x.get(c) or "") == (y.get(c) or "") for c in ("start", "end", "act", "camera", "part", "crowd", "bubble", "wears", "same", "back")), x["start"][:60]
        assert "reverse" not in x and "like" not in x                           # the wide film knows "back" alone

def test_the_answer_waits_for_the_last_two_minutes(p):
    """Until then nobody says it, and no picture shows more than a thin edge of orange over one of her boots."""
    fs = p["film"]["script"]; clock = SPL.planned(fs); sec = clock[-1]["end"]; words = p["question"]["words"]; k = 0
    for b in fs["beats"]:
        n = len(b["shots"]); at = clock[k + n - 1]["end"]; k += n
        if at < sec - SPL.ANSWER_S:
            said = " ".join(l["say"] for l in b["lines"]).lower(); assert not SPL.holds(words, said) and not re.search(r"\b(her|maya's) (foot|boot|ankle)\b", said), said
            for x in b["shots"]:
                for s in re.split(r"(?<=[.;]) ", x["start"]):
                    if re.search(r"her (left )?(foot|boot)", s) and "orange" in s.lower(): assert "a thin edge of orange knit" in s, s
    assert any(SPL.holds(words, " ".join(l["say"] for l in b["lines"])) for b in fs["beats"][-12:])

def test_every_sound_and_room_is_one_we_know(p):
    fs = p["film"]["script"]; have = set(SS.placed()); used = {h["what"] for b in fs["beats"] for h in b["sound"]["hits"]}; assert used <= have | WAIT, used - have - WAIT
    dead = False
    for b in fs["beats"]:
        r = b["sound"]["room"]; assert (not r or SS.place(r) in SS.library()) and len(b["sound"]["hits"]) <= 6
        for h in b["sound"]["hits"]:
            assert h["at"] < b["shots"][h["shot"] - 1]["seconds"], h
            if h["what"] in ("stop", "go"): assert dead is (h["what"] == "go"), "a place that stops goes on again, and once"; dead = not dead
    assert not dead
    door = next(k for k, b in enumerate(fs["beats"]) if b["lines"][0]["say"].startswith("The door opens")); assert [b["sound"]["music"] for b in fs["beats"]] == ["out"] * door + ["bed"] * (len(fs["beats"]) - door)
