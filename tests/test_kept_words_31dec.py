"""31 Dec 2026: the month's machine is told what is done, not what the picture shows: whole outfits, "smooth round head" and the power's whole story broke 94 of 116 scenes of the first film whose people have hair."""
import re

import pytest

from whatifs import flowplan as FP

ANN = {"name": "Ann", "called": "the round-headed tall woman in the red jersey and long blue coat", "look": "about 30, tall, long black hair, calm face", "clothes": "red wool jersey, long blue coat buttoned shut, black trousers, brown boots"}
GUARD = {"name": "Guard", "called": "the round-headed bull-necked guard in the grey uniform", "look": "about 50, very broad, shaved head, grey beard", "clothes": "grey uniform buttoned shut, white shirt, black boots"}
KID = {"name": "Kid", "called": "the round-headed small boy in the green hat and the red coat", "look": "seven years old, thin", "clothes": "a green knitted hat, a dark red coat buttoned up, long grey trousers, boots", "child": True}
BEN = {"name": "Ben", "called": "the round-headed fair man", "look": "about 30, short fair hair", "clothes": "white shirt, grey trousers; over the shirt a cork belt until he gives it away"}
BALD = {"name": "Tom", "called": "the round-headed young man in the green jacket", "look": "about 25, slim, no hair", "clothes": "green jacket zipped shut, blue jeans, white shoes"}


def shot(who, *does, **more): return {"secs": 4.5, "flow": {"who": list(who), "goes": [{"at": 2.4 * k, "does": d} for k, d in enumerate(does)], **more}}


def test_1_nothing_the_picture_may_not_show_is_named():
    t = FP.words(shot([ANN, GUARD], "Ann grabs the guard and shakes him.", "The guard falls back."))
    for word in ("round", "boots", "trousers", "jersey", "shirt", "neck"): assert not re.search(rf"\b{word}", t, re.I), word
    assert "long black hair" in t and "long blue coat" in t and "grey beard" in t and "framing never changes" in t
    assert "The tall woman grabs the man and shakes him." in t and "The man falls back." in t


def test_2_a_childs_hat_and_coat_keep_their_own_colours():
    t = FP.words(shot([KID], "The kid ducks.")); assert "in the green knitted hat and the dark red coat buttoned up" in t and "The small boy ducks." in t


def test_3_an_outfit_that_changes_in_the_film_is_left_to_the_picture():
    t = FP.words(shot([BEN, KID], "Ben lifts the kid.")); assert "the fair man with short fair hair;" in t and "cork" not in t and "white" not in t


def test_4_people_without_hair_keep_the_words_that_kept_them():
    t = FP.words(shot([BALD], "Tom jumps.")); assert "each with the same face" in t and "framing never changes" not in t


@pytest.mark.parametrize("power,seen", [("great", True), ("small", False), ("", False)])
def test_5_the_powers_light_is_named_only_where_it_strikes(power, seen):
    look = {"what": "Ann throws a ring out of her pocket and it grows", "colour": "mint green"}
    t = FP.words(shot([ANN], "Ann lifts one hand.", power_look=look, power=power)); assert ("mint green light" in t) is seen and "out of her pocket" not in t


def test_6_a_short_name_is_never_taken_out_of_a_long_one():
    a = dict(ANN, name="Harbour kid", called="the round-headed slim girl"); t = FP.words(shot([KID, a], "The harbour kid pulls the kid along.")); assert "The slim girl pulls the small boy along." in t


def test_7_a_bought_scene_is_ordered_as_before():
    t = FP.words(shot([ANN], "Ann runs."), clip=5.0); assert "camera moves with them" in t and "framing never changes" not in t
