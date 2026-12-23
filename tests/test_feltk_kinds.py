"""FELTK 1 (23 Dec 2026, FELT_MACHINE ruling 3.6): THE LIBRARY - nine kinds of shots frozen from the ten seconds he felt, as data. The writer picks a kind and invents none; a word the hand
saw fail is refused in every order that goes to a maker. Pure: no model, nothing paid."""
import json, os, re
import pytest
from whatifs import kinds as KIN, samplekinds as SK

NINE = ("own-legs", "face-weather", "cut-open", "twin-flash", "first-last", "goes-on", "breaks", "thrown", "black-gauge")
CODE = {"own-legs", "black-gauge"}


def test_there_are_nine_kinds_each_with_every_field_of_the_ruling():
    assert tuple(KIN.names()) == NINE
    for n in NINE:
        k = KIN.get(n); assert k["id"] == n
        lack = [f for f in ("name", "view", "say", "opener", "by", "start", "frames", "speed", "cut", "zoom", "look", "shake", "roll", "blur", "sound", "tries", "proven", "words", "says", "eye") if f not in k]
        assert not lack, (n, lack)
        assert set(k["cut"]) == {"head", "tail"} and len(k["zoom"]) == 2 and all(1.0 <= z <= 1.6 for z in k["zoom"]) and 0 <= k["shake"] <= 3.5 and 0 <= k["blur"] <= 200, (n, k)
        assert isinstance(k["proven"], bool) and k["sound"].strip() and k["start"] in ("picture", "last_frames", "code"), (n, k["start"])
        if n in CODE: assert k["by"] == "code" and k["tries"] == 0
        else: assert k["by"] == "clip" and k["tries"] == 2 and k["words"]["move"] and 57 <= k["frames"] <= 169 and (k["frames"] - 1) % 4 == 0, (n, k["frames"])
        if k["start"] == "picture": assert k["words"]["picture"] or k["words"]["edit"], n


def test_a_film_opens_on_his_own_legs_or_on_his_face_with_the_hit_and_on_nothing_else():
    assert [n for n in NINE if KIN.get(n)["opener"]] == ["own-legs", "face-weather"]


def test_an_unknown_kind_is_none_and_a_row_given_out_is_a_copy():
    assert KIN.get("explosion") is None and KIN.get("") is None and KIN.get(None) is None
    KIN.get("breaks")["words"]["move"] = "changed"; assert KIN.get("breaks")["words"]["move"] != "changed"


@pytest.mark.parametrize("words, what", [
    ("Hail the size of golf balls hits his face", "golf ball"), ("An egg of ice on his cheek", "egg"), ("Snow falls like a feather", "feather"), ("The ice cracks under his chest", "crack"),
    ("A crack of light over him", "crack"), ("His blue lips tremble", "blue lips"), ("His lips turn blue", "blue lips"), ("Rain on his face", "rain"), ("His hand looks like a claw", "comparison"),
    ("Drops as big as his fist", "comparison")])
def test_a_word_the_hand_saw_fail_is_refused(words, what):
    bad = KIN.refused(words); assert bad and what in " ".join(bad), bad


def test_rain_that_says_its_way_and_plain_words_pass():
    for ok in ("Rain drives sideways into his open eyes", "Rain shoots upward past his chin", "The ice breaks under his chest and his fingers claw at the edge", "Frost climbs over his cheek", "His legs drop into black water"):
        assert KIN.refused(ok) == [], ok


def test_a_collapsed_canopy_is_refused_in_a_new_picture_and_passes_in_an_edit():
    assert KIN.refused("the collapsed canopy above him", "picture") and not KIN.refused("the collapsed canopy above him", "edit")


def test_the_librarys_own_orders_hold_no_refused_word_and_no_calm_man():
    from whatifs.felt import CALM
    for n in NINE:
        for how, w in KIN.get(n)["words"].items():
            assert KIN.refused(w, "edit" if how in ("edit", "last", "flash") else how) == [], (n, how, w); assert not CALM.search(w), (n, how, w); assert w.isascii() and len(w) < SK.TEXT_MOST * 0.6, (n, how, len(w))


def test_the_words_that_worked_by_hand_stand_in_every_move():
    for n in NINE:
        k = KIN.get(n)
        if k["by"] == "clip": assert "One continuous shot, no cut, realistic physics." in k["words"]["move"], n
    assert all("From the very first frame" in KIN.get(n)["words"]["move"] for n in ("face-weather", "goes-on", "twin-flash"))


def test_the_afflictions_are_a_closed_list_and_each_is_found_by_its_own_words():
    a = {x["id"]: x for x in KIN.afflictions()}; assert {"cold", "heat", "current", "blows", "no-air", "weight", "poison", "bites"} <= set(a)
    for words, who in (("frost climbs over his cheek", "cold"), ("his skin blisters", "heat"), ("lightning jumps into his arm", "current"), ("hail hits his shoulders", "blows"), ("water fills his lungs and he drowns", "no-air"), ("the weight crushes his ribs", "weight"), ("water fills your lungs", "no-air"), ("it squeezes your chest", "weight"), ("the sand swallows you", "sinking")):
        assert KIN.found(words) == {who}, (words, KIN.found(words))
    assert KIN.found("he claws at the edge, his fingers slip, he gasps and screams, his eyes squeeze shut, his mouth stretches wide") == set()      # what a body does under any of them is none of them


def test_the_library_is_one_file_of_plain_letters():
    p = os.path.join(os.path.dirname(KIN.__file__), "data", "kinds.json"); raw = open(p, "rb").read(); assert raw.isascii() and b"\r" not in raw; json.loads(raw)
    assert not re.search(rb"(?i)cosmos|qwen|ming-|kling|heygen", raw)      # a maker's name never stands in the library: whoever makes the shot reads the same row
