"""SECOND 5 (25 Dec 2026): a finished film lost its blind viewer at second 7, where two judges had named that very second from the paper: beat 2 only explained what beat 1 had shown. The writer is told, and a judge who names such a second pays the one rewrite."""
import pytest

from whatifs import storyshort as ST
from tests.test_story_write import asked      # noqa: F401 - fixture


def roles(a): return [x[0] for x in a.log]


LAW = ("AT EVERY SECOND the viewer has to keep only ONE thing in mind; if he must remember who has what, simplify.",
       "BY SECOND 4 he SEES what can be lost or won, in the same picture as the first joke.",
       "THE SAME JOKE never three times, and a joke in a picture stands one full second, until it is read; the voice never says what the picture has just shown.")


def test_the_law_is_these_three_lines_and_the_three_of_l102_and_no_more():
    """Two blind proofs (the same premise written with a long law and without it) went 3 to 1 for the shorter text: the long one made cleverer stories, not easier ones. Board L102 ordered three more on the same day (tests/test_sign_returns_25dec.py); nothing else may slip in between."""
    said = ST.FORM.splitlines(); k = said.index(LAW[0]); assert tuple(said[k:k + 3]) == LAW and said[k + 3].startswith("IN THE FIRST SECOND one SEES") and said[k + 6].startswith("WHAT IS HEARD IS REAL") and "SECOND 5 IS WHERE THEY LEAVE" not in ST.FORM and "HOW A DIRECTOR HOLDS THEM" not in ST.FORM


def test_the_law_reaches_the_writer_and_the_longer_help_does_not(asked):
    ST.write("S1"); role, system, prompt = asked.log[0][:3]; assert role == "story_writer" and all(x in system + prompt for x in LAW) and ST.SWIPE_HELP not in system + prompt


def test_the_longer_help_goes_along_only_when_a_judge_named_the_second(asked):
    asked.say["jury"] = [{"swipe_at": {"second": 7, "why": "the rule is explained once more"}}]; ST.write("S1"); assert ST.SWIPE_HELP in asked.log[2][2]
    assert all(w in ST.SWIPE_HELP for w in ("something NEW happens to somebody", "a second condition is thrown out", "easier to follow, never harder")) and ST.SWIPE_HELP.isascii() and len(ST.SWIPE_HELP) < 1000


def test_another_fault_gets_the_rewrite_without_the_help(asked):
    asked.say["jury"] = [{"no_one_question": "a row of sketches"}]; ST.write("S1"); assert roles(asked).count("story_writer") == 2 and ST.SWIPE_HELP not in asked.log[2][2]


@pytest.mark.parametrize("second", [4, 7, 12, "9"])
def test_a_swipe_right_after_the_opening_pays_the_one_rewrite(asked, second):
    asked.say["jury"] = [{"swipe_at": {"second": second, "why": "the rule is explained once more"}}]; ST.write("S1")
    assert roles(asked).count("story_writer") == 2 and f"at second {second} the first viewers swipe away: the rule is explained once more" in asked.log[2][2]


@pytest.mark.parametrize("second", [0, 3, 13, 21])
def test_a_swipe_elsewhere_stays_a_wish(asked, second):
    asked.say["jury"] = [{"swipe_at": {"second": second, "why": "slow"}}]; ST.write("S1"); assert roles(asked) == ["story_writer", "jury"]


def test_a_second_without_a_reason_pays_nothing(asked):
    asked.say["jury"] = [{"swipe_at": {"second": 7, "why": ""}}]; ST.write("S1"); assert roles(asked) == ["story_writer", "jury"]


def test_a_heart_of_nought_is_no_heart_and_costs_no_rewrite():
    """The writer hands in [0, 0] where no heart is heard (seen on 25 Dec 2026 in a story that was whole otherwise)."""
    import json, os
    with open(os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "the-reply.json"), encoding="utf-8") as f: raw = json.load(f)
    raw["beats"][0]["sound"]["heart"] = [0, 0]; assert ST.read(raw)["beats"][0]["sound"]["heart"] == []
    raw["beats"][0]["sound"]["heart"] = [66, 76]; assert ST.read(raw)["beats"][0]["sound"]["heart"] == [66, 76]
    raw["beats"][0]["sound"]["heart"] = [0, 76]
    with pytest.raises(ST.Unread): ST.read(raw)


def test_after_three_stories_of_loss_in_nine_the_next_one_is_none(monkeypatch):
    from tests.test_lessons_24dec import _told
    monkeypatch.setattr(ST, "first_list", lambda: [])
    _told(2, well="ONE_MORE_TIME"); assert "somebody who is gone or lost" not in ST.ask_words()
    _told(1, well="WHEN_I_AM_GONE"); said = ST.ask_words(); assert "NOT THIS TIME: 3 of our last" in said and "this one is not about a loss, an illness or a parting" in said
