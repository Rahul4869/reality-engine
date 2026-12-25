"""FIT AND WORDS (25 Dec 2026): of all traits blind readers marked on makers, two told the winners from the rest: every spoken phrase has its own exact picture, and the words are concrete, surprising and spoken as a person speaks.
The story's judge is asked for both by name; what it finds goes along with the one rewrite and holds nothing. Fake mode, no keys, no money."""
import pytest
from whatifs import storyshort as ST
from tests.test_story_write import asked, raw      # noqa: F401 - fixture

SAID = {"no_picture": [{"beat": 2, "phrase": "The neighbors will talk", "show": "two neighbors lean over the fence"}], "stiff": [{"beat": 3, "line": "You take full responsibility.", "say": "You did it. You clean it up."}]}


def roles(a): return [x[0] for x in a.log]


@pytest.mark.parametrize("key, side, asks", [("no_picture", "pictures", ("is nowhere in the picture that is seen while it is said", "what one would see instead, in one picture")), ("stiff", "pace", ("no person would say aloud", "in the words of a friend who tells it"))])
def test_each_is_asked_once_in_its_own_side(key, side, asks):
    assert key in ST.SIDES[side][1] and ST.JUDGE.count(f'"{key}": ') == 1 and all(a in ST.side(side) for a in asks) and [s for s in ST.SIDES if f'"{key}": ' in ST.side(s)] == [side]


def test_both_go_along_with_the_one_rewrite_and_hold_nothing(asked):
    asked.say["jury"] = [SAID]; ST.write("S1"); assert roles(asked).count("story_writer") == 2
    assert "beat 2: these words have no picture of their own at that moment, 'The neighbors will talk': show two neighbors lean over the fence" in asked.log[2][2]
    assert "beat 3: nobody would say this aloud, 'You take full responsibility.': a friend says it like 'You did it. You clean it up.'" in asked.log[2][2]
    assert not {"no_picture", "stiff"} & (set(ST.HEAVY) | set(ST.HOLD_HEAVY) | set(ST.BROKEN))


def test_three_of_each_at_the_most_and_none_without_its_words():
    from whatifs import models as M
    got = {k: [dict(v[0]) for _ in range(5)] + [{"beat": 2}] for k, v in SAID.items()}; keep = M.ask
    try: M.ask = lambda *a, **k: got; notes, _k, _why = ST.judge(ST.read(raw()), "S1")
    finally: M.ask = keep
    assert [c for c, _s in notes] == ["no_picture"] * 3 + ["stiff"] * 3


def test_the_judge_reads_which_picture_each_line_stands_on():
    """Else nobody can say whether a phrase has its own picture."""
    r = raw(); b = next(b for b in r["beats"] if b["lines"]); x = b["shots"][0]; b["shots"] = [x, dict(x, start="A door stands open.", end="The door has closed.")]; b["lines"] = [dict(b["lines"][0], say="Look at the door.", shot=2)]
    said = ST._plain(ST.read(r)); assert '"Look at the door." (at picture 2)' in said and "picture 2: A door stands open. -> The door has closed." in said


def test_a_line_that_says_what_the_picture_has_just_shown_goes_along_too(asked):
    """25 Dec 2026: two strangers read our eighteen tables: in six of them the narrator said what had just been seen."""
    assert '"twice": [{"beat": <number>, "line": "the words that say once more what was said before, or what the picture has just shown"}]' in ST.side("pace")
    asked.say["jury"] = [{"twice": [{"beat": 2, "line": "His slippers stay down."}]}]; ST.write("S1"); assert "said before or just seen, say it once: 'His slippers stay down.'" in asked.log[2][2]
