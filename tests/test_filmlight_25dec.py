"""THE LIGHT AND THE LOOK OF A LONG FILM'S PICTURES (25 Dec 2026): a picture whose own words, or whose place, name a light keeps that light alone - the light of the music's mood is not said on top of it - and the far background is clear in every mood. Fake mode, no keys, no network."""
import copy
import pytest
from whatifs import setfilm as SF, storypics as PICS, storyshort as ST

GREY_BEACH, STEPS, BAKERY, SEA, HALL = "a wide empty beach at low tide under an even grey sky", "wide wet stone steps going up from a small harbour in bright sun", "a small old bakery on a grey morning, no sun", "the shallow edge of the sea in low golden sun", "a long hall with a wooden table and three chairs"

def paper(start, place, mood, thing=False):
    """A story of the first list whose one picture (not its first) has these words, this place and this mood: (the story, the picture's number)."""
    st = copy.deepcopy(ST.first_list()[0]); st["mood"] = {"main": mood, "second": "", "turn_beat": 0, "back_beat": 0}
    for b in st["beats"]: b.pop("mood", None)
    k = next(i for i in ST.pictures(st) if i > 1 and bool(ST.shots(st)[i - 1]["figures"]) != thing); x = [y for b in st["beats"] for y in b["shots"]][k - 1]; x["start"] = start; next(p for p in st["places"] if p["id"] == x["place"])["words"] = place
    return st, k

@pytest.mark.parametrize("short", [True, False])
@pytest.mark.parametrize("start,place,mood", [("An old photograph with a white border fills the frame.", GREY_BEACH, "MYSTERY"), ("He runs up the middle toward us, a ticket high on the right.", STEPS, "PLAYFUL"), ("Grey morning, no flour in the air. The door stands open.", BAKERY, "TENDER"),
                                              ("They stand knee deep in the water and laugh.", SEA, "TENDER"), ("Early light on the table.", HALL, "EPIC"), ("Night. He sits on the floor.", HALL, "PLAYFUL")])
def test_a_picture_that_names_its_light_hears_no_second_one(start, place, mood, short):
    st, k = paper(start, place, mood); w = SF.words(st, k, short); assert PICS.light(st, k) in PICS.picture_words(st, k, short) and PICS.light(st, k) not in w
    assert start in w and place in w and "wide 16:9" in w and "  " not in w and w.endswith("no letters." if short else "."), w

@pytest.mark.parametrize("mood", list(PICS.LIGHT))
@pytest.mark.parametrize("start", ["He puts the cup on the table.", "In a nightshirt and dark Sunday clothes he leans at a lamp post; lightly he lifts the daylily."])
def test_a_picture_that_names_none_keeps_the_moods(start, mood):
    st, k = paper(start, HALL, mood); assert PICS.light(st, k) in SF.words(st, k, True)

@pytest.mark.parametrize("start", ["He runs up a flight of stairs.", "A slight smile.", "She laughs with delight.", "A girl with light blue eyes.", "A man in a light-brown jacket.", "Her hair is light brown, her coat red.", "A boy with light skin."])
def test_a_word_that_only_holds_the_word_light_names_none(start):
    st, k = paper(start, HALL, "TENDER"); assert PICS.light(st, k) in SF.words(st, k, True)

@pytest.mark.parametrize("start", ["By candlelight he reads.", "A grey light on the wall.", "He sits under a lamp.", "At night he sits on the floor.", "Two streetlights behind him.", "Green water, the only light grey and weak.", "The light from the door falls on him."])
def test_every_light_that_is_named_counts(start):
    st, k = paper(start, HALL, "TENDER"); assert PICS.light(st, k) not in SF.words(st, k, True)

@pytest.mark.parametrize("mood", list(PICS.LIGHT))
@pytest.mark.parametrize("short", [True, False])
def test_the_far_background_is_clear_in_every_mood(mood, short):
    st, k = paper("He puts the cup on the table.", HALL, mood); w = SF.words(st, k, short); assert "blurred" not in w and next(iter(PICS.WIDE.values())) in w

def test_the_first_picture_names_its_own_light_too():
    st, _k = paper("x.", HALL, "MYSTERY"); y = st["beats"][0]["shots"][0]; y["start"] = "Under water. The little grey light comes from below."; assert PICS.FIRST_LIGHT["MYSTERY"] in PICS.picture_words(st, 1, True) and PICS.FIRST_LIGHT["MYSTERY"] not in SF.words(st, 1, True)

def test_a_shorts_own_words_are_as_they_were():
    st, k = paper("Early light on the table.", HALL, "TENDER"); w = PICS.picture_words(st, k, True); assert PICS.light(st, k) in w and "softly blurred" in w and "vertical 9:16" in w
