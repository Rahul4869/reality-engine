"""Job 120 seam 1: the narrator's ear (voiceear) under K83's petty faults: a flat or mis-stressed passage is only a note, so it never takes one of the three places a passage that is spoken again needs. Offline."""
from whatifs import voiceear as VE
from tests.test_voiceear_1jan import LINES, film, paper      # noqa: F401 (the fixture)

T = [{"take": f"0.{k}", "lines": [k], "a": 5.0 * k, "b": 5.0 * k + 4.5, "text": l["say"], "who": l["who"], "asked": [l["tone"]]} for k, l in enumerate(LINES)]
PETTY3 = {"felt": {"3": "delighted"}, "passages": [{"n": 1, "fault": "flat", "words": "The old bridge fell", "heard": "plain", "should": ""},
                                                    {"n": 2, "fault": "stress", "words": "Stop, all of you", "heard": "plain", "should": ""},
                                                    {"n": 4, "fault": "flat", "words": "the water itself stood", "heard": "plain", "should": ""}], "doubts": []}


def test_three_notes_do_not_push_out_a_cheerful_death():
    got = VE.read(PETTY3, T, {})
    assert any(x["n"] == 3 and x["fault"] == "feeling" for x in got) and len(got) <= VE.WORST      # passage 3 asks for dread and is heard delighted


def test_a_note_on_the_same_passage_does_not_hide_its_cheerful_death():
    one = {"felt": {"3": "delighted"}, "passages": [{"n": 3, "fault": "flat", "words": "I called his name", "heard": "plain", "should": ""}], "doubts": []}
    assert [(x["n"], x["fault"]) for x in VE.read(one, T, {})] == [(3, "feeling")]


def test_the_cheerful_death_is_spoken_once_more_though_the_ear_named_three_notes(film):
    p = paper("EAR9"); film(p, PETTY3)      # in the film lines 3 and 4 are one passage: the ear's flat one there is its third
    assert len(film.sent) == 4 and "brother" in film.sent[3][0]      # three pieces, then passage 3 once more
