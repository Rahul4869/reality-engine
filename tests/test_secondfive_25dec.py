"""SECOND 5 (25 Dec 2026): a finished film lost its blind viewer at second 7, where two judges had named that very second from the paper: beat 2 only explained what beat 1 had shown. The writer is told, and a judge who names such a second pays the one rewrite."""
import re

import pytest

from whatifs import storyshort as ST
from tests.test_story_write import asked      # noqa: F401 - fixture


def roles(a): return [x[0] for x in a.log]


def law(): said = ST.FORM.splitlines(); k = next(i for i, line in enumerate(said) if line.startswith("SECOND 5 IS WHERE THEY LEAVE")); return said[k:k + 2]


def test_the_writer_is_told_the_law_in_two_short_parts():
    first, after = law(); assert after.startswith("AFTER THAT each part is a new try for the same goal") and all(len(re.findall(r"[.!?](?=\s|$)", x)) <= 4 and x.isascii() for x in (first, after))
    assert all(w in first for w in ("by second 5", "what he wants", "something NEW happens to somebody", "THE WISH ITSELF COMES BEFORE THE TROUBLE", "by second 10", "would send to a person he knows", '"send_to"'))
    assert all(w in after for w in ("goes wrong or costs in a new way", "A hole in the rule", "never out of the picture for longer than one shot", "close-up", "for the ear", "The last line lands on something nobody expected"))


def test_the_law_reaches_the_writer(asked):
    ST.write("S1"); role, system, prompt = asked.log[0][:3]; assert role == "story_writer" and all(x in system + prompt for x in law())


@pytest.mark.parametrize("second", [4, 7, 12, "9"])
def test_a_swipe_right_after_the_opening_pays_the_one_rewrite(asked, second):
    asked.say["jury"] = [{"swipe_at": {"second": second, "why": "the rule is explained once more"}}]; ST.write("S1")
    assert roles(asked).count("story_writer") == 2 and f"at second {second} the first viewers swipe away: the rule is explained once more" in asked.log[2][2]


@pytest.mark.parametrize("second", [0, 3, 13, 21])
def test_a_swipe_elsewhere_stays_a_wish(asked, second):
    asked.say["jury"] = [{"swipe_at": {"second": second, "why": "slow"}}]; ST.write("S1"); assert roles(asked) == ["story_writer", "jury"]


def test_a_second_without_a_reason_pays_nothing(asked):
    asked.say["jury"] = [{"swipe_at": {"second": 7, "why": ""}}]; ST.write("S1"); assert roles(asked) == ["story_writer", "jury"]
