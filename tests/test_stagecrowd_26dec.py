"""JOB 93 (26 Dec 2026): the people and the animals of a place reach the picture: code fills public places, the writer may ask for a crowd that does something. Made-up rows; no key, no network."""
import pathlib, re

import pytest

from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as ST


def clock():
    words, lines = [], []
    for i in range(4):
        lines.append({"first": len(words), "last": len(words) + 1, "who": "hero"})
        words += [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 1.0}, {"w": "b", "t0": i * 2.0 + 1.0, "t1": (i + 1) * 2.0}]
    return {"words": words, "lines": lines}


def line(place="street"):
    return CW.read_line({"say": "hero waits here for nina and then goes", "who": "hero", "place": place})


def rooms(place="street"):
    return [{"place": place, "set": place}]


def row(place="street", light="day", **kw):
    spot = SR.spots_of(place)[0]
    return dict({"line": 0, "word": 0, "kind": "scene", "place": place, "set": place, "light": light,
                 "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                 "who": [{"person": "hero", "spot": spot, "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
                 "things": [], "insert": None, "beats": [], "wants": "he waits", "sound": ""}, **kw)


def norm(place="street", light="day", **kw):
    return ST.norm(row(place, light, **kw), [line(place)], rooms(place), {"hero", "nina"})


def paper(*rows): return CG.paper(list(rows), clock(), 0)


@pytest.mark.parametrize("place,light,want", [("street", "day", {"walk_by": 12, "hold_phone": 2}), ("street", "night", {"walk_by": 4}), ("bus", "night", {"sit": 5}), ("airport", "day", {"queue": 8, "sit": 4}), ("office", "day", {"stand": 4})])
def test_a_public_place_is_never_empty_although_no_row_asks(place, light, want):
    assert {c["deed"]: c["n"] for c in paper(row(place, light))["crowd"]} == want


@pytest.mark.parametrize("place", ["kitchen", "bedroom", "hall", "hill", "field"])
def test_a_private_place_has_nobody(place):
    p = paper(row(place)); assert "crowd" not in p and "animals" not in p


def test_every_light_of_a_public_room_has_its_number_and_no_more_than_the_drawer_carries():
    for of, by in SR.LIFE.items():
        assert set(SR.catalogue()[of]["lights"]) & set(SR.WORDS["light"]) == set(by), of
        assert all(sum(v.values()) <= SR.CROWD_ALL and set(v) <= set(SR.CROWD_DEEDS) and ("sit" not in v or of in SR.SEATS) for v in by.values()), of


def test_the_parks_pigeons_stand_apart_where_nobody_of_the_scene_stands():
    r = row("park"); got = paper(r)["animals"]; spots = [a["spot"] for a in got]
    assert len(set(spots)) == 2 and r["who"][0]["spot"] not in spots and set(spots) <= set(SR.spots_of("park"))


def test_an_empty_list_keeps_the_place_empty_for_the_whole_scene():
    p = paper(row("park"), row("park", line=1, crowd=[])); assert "crowd" not in p and "animals" not in p


def test_a_shots_own_crowd_stands_in_its_shot_and_the_other_shots_keep_the_passers_by():
    p = paper(row(), row(line=1, crowd=[{"n": 4, "deed": "laugh"}])); js = pathlib.Path(SR.__file__).with_name("stage").joinpath("people_crowd.js").read_text(encoding="utf-8")
    assert p["crowd"] and "crowd" not in p["shots"][0] and p["shots"][1]["crowd"] == [{"n": 4, "deed": "laugh"}]
    assert "life = P.crowd && !s.crowd && !bare;" in js and "if (life) want.add" in js and "if (s.crowd?.length) want.add" in js      # never both in one picture, and nobody in a moment typed by hand


def test_the_words_are_the_drawers():
    js = {n: pathlib.Path(SR.__file__).with_name("stage").joinpath(n).read_text(encoding="utf-8") for n in ("people_crowd.js", "animals.js")}
    said = lambda n, w: re.search(rf"['\" ,|(]{w}['\" ,|):]", js[n])
    assert [w for w in SR.CROWD_DEEDS if not said("people_crowd.js", w)] == [] and [w for k, v in SR.ANIMAL_DEEDS.items() for w in (k, *v) if not said("animals.js", w)] == []


@pytest.mark.parametrize("asked,got", [
    ([{"n": 6, "deed": "look_at"}], [{"n": 6, "deed": "look_at", "target": "hero"}]),
    ([{"n": 6, "deed": "look_at", "target": "ghost"}], [{"n": 6, "deed": "look_at", "target": "hero"}]),
    ([{"n": 2, "deed": "sit"}, {"n": 3, "deed": "moonwalk"}], [{"n": 2, "deed": "stand"}, {"n": 3, "deed": "stand"}]),
    ([{"n": 20, "deed": "duck"}] * 4, [{"n": 20, "deed": "duck"}, {"n": 10, "deed": "duck"}]),
    ([{"n": 25, "deed": "duck"}, {"n": "4", "deed": "duck"}, {"n": True, "deed": "duck"}, "people", {"n": 1, "deed": "queue", "from": "a", "to": "moon"}], [{"n": 1, "deed": "queue", "from": "a"}])])
def test_a_wrong_word_or_number_is_mended_and_never_holds_the_film(asked, got):
    r = norm(crowd=asked); assert r["crowd"] == got and ST.row_faults(r, [line()], {"hero", "nina"}, rooms()) == []


@pytest.mark.parametrize("asked", [[{"n": 99, "deed": "duck"}], "many people", None, {"n": 3}])
def test_a_crowd_that_says_nothing_right_is_no_empty_place(asked):
    assert "crowd" not in norm(crowd=asked)


@pytest.mark.parametrize("asked,got", [
    ({"animal": "dog", "action": "sit", "near": "ghost", "leash": "hero"}, {"animal": "dog", "action": "sit", "leash": "hero", "near": "hero"}),
    ({"animal": "dog", "action": "run"}, {"animal": "dog", "action": "stand", "near": "hero"}),
    ({"animal": "dog", "action": "run", "from": "a", "to": "f"}, {"animal": "dog", "action": "run", "from": "a", "to": "f"}),
    ({"animal": "cat", "action": "bark", "spot": "d", "leash": "hero"}, {"animal": "cat", "action": "sit", "spot": "d"}),
    ({"animal": "pigeon", "action": "peck"}, {"animal": "pigeon", "action": "peck", "spot": "f"}),
    ({"animal": "dragon", "action": "sit"}, None)])
def test_an_animal_is_mended_too(asked, got):
    assert norm(animals=[asked])["animals"] == ([got] if got else [])


def test_a_film_has_the_writers_crowd_in_two_scenes_at_most_and_the_last_ones_stay():
    rows = [row(p, line=i, **({"crowd": [{"n": 5, "deed": "clap"}]} if p != "kitchen" else {})) for i, p in enumerate(("street", "kitchen", "square", "kitchen", "airport"))]
    assert ["crowd" in r for r in ST.few_crowds(rows)] == [False, False, False, False, True]      # counted on 23 films, 27 Dec 2026: at most a quarter of 5 shots (1), the earliest of the fullest scenes go (was: the last two scenes)
    empty = [dict(rows[0], crowd=[])] + rows[1:]; assert ST.few_crowds(empty)[0]["crowd"] == []      # an empty place is no crowd


def test_a_row_of_before_is_the_same_row():
    r = norm(); assert "crowd" not in r and "animals" not in r and SR.clean(r) is r


def test_the_order_says_when_a_crowd_is_worth_it_and_takes_its_words_from_the_code(monkeypatch):
    s = ST.shots_system({"hero", "nina"}); assert "only where many must SEE or DO something" in s and "at most a quarter of the film's shots" in s and all(w in s for w in (*SR.CROWD_DEEDS, *SR.ANIMAL_DEEDS, *SR.ANIMAL_DEEDS["cat"]))      # counted on 23 films, 27 Dec 2026 (was: in one or two scenes)
    monkeypatch.setattr(SR, "CROWD_DEEDS", SR.CROWD_DEEDS + ("moonwalk",)); assert "moonwalk" in ST.shots_system({"hero"})
