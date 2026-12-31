"""UPDATE2 E1: the five beats, as WORDS in each Short format's writers' instruction (no new gate: a gate would pay for rewrites). (1) the stake at
once and (5) the loop or the finished end were demanded already; now (2) a consequence at YOUR scale (your body, room or street) inside the first 12
seconds - A, B and C; (3) one twist the viewer did not expect before the peak - A (B and C: their wrong / right pair, named as the twist); (4) the
biggest picture as the peak - B (A and C: the verdict). Fake mode."""
import pytest
from whatifs import formats as FMT

SCALE = "inside the first 12 seconds (by the third scene) one scene shows what"
YOURS = "at YOUR scale - your body, your room or your street"


@pytest.mark.parametrize("fmt", ["A", "B", "C"])
def test_each_format_is_told_the_five_beats(fmt):
    br = FMT.short_brief(fmt)
    assert SCALE in br and YOURS in br, fmt                                                       # (2)
    assert "twist the viewer did not expect" in br, fmt                                          # (3)
    assert "the biggest picture of the Short, its peak" in br, fmt                               # (4)
    assert "The FIRST sentence is the hook" in br and "a word of the first sentence returns in it" in br, fmt      # (1) and (5), as before


def test_the_twist_and_the_peak_where_they_were_missing():
    a, b = FMT.SHORT_BRIEF["A"], FMT.SHORT_BRIEF["B"]
    assert "ONE twist the viewer did not expect - what everyone would guess turns out wrong" in a
    assert "the last scene of the hours, before the evening, is the biggest picture of the Short, its peak" in b
    assert "the wrong / right pair is the twist" in b and "the wrong / right pair is the twist" in FMT.SHORT_BRIEF["C"]
