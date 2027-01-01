"""THE TWO RULES FOR A BLOW TOGETHER (1 Jan 2027): the clip is laid so that its blow falls on its sound (paintalive._landed), and what still lies apart the sound follows (paintfilm._on_strike). One never undoes the other.
No key, no network, no machine; everything here is invented."""
import pytest

from tests.test_hitlands_1jan import film, fits, seen      # noqa: F401 - fits is a fixture
from whatifs import paintalive as PA, paintfilm as PF


def heard(hit, *hits, secs=3.0, clip=5.0, **line):
    """One scene with these sounds, its clip's deed striking at the second `hit` by the judge's word -> (its plan, the sounds as the film plays them)."""
    shots, plans, known = film((secs, clip, None, *hits)); next(iter(known["views"].values()))["hit"] = hit; PA._place(plans, known, shots)
    script = {"lines": [{"say": "a", **line}], "painted": {"plans": plans, "shots": shots}}; return plans[0], PF.hits(script)


def test_two_sounds_close_together_keep_their_places_where_one_of_them_is_the_blow():
    plan, got = heard(2.6, (1.3, "wood_thud"), (2.0, "door_slam"), secs=2.4, clip=2.7); at = seen(plan, 2.6)
    assert [w for _t, w in got] == ["wood_thud", "door_slam"] and got[0][0] == pytest.approx(1.3, abs=.02) and got[1][0] == pytest.approx(at, abs=.02)      # before, the first sound was moved onto the second one's blow


def test_a_sound_that_is_no_blow_is_not_pulled_onto_the_blow_after_it():
    plan, got = heard(2.6, (1.5, "bird_song"), (2.0, "wood_thud"), secs=2.4, clip=2.7)
    assert got[0] == (pytest.approx(1.5, abs=.02), "bird_song") and got[1][0] == pytest.approx(seen(plan, 2.6), abs=.02)


def test_what_the_start_of_the_clip_cannot_reach_the_sound_still_follows():
    plan, got = heard(1.0, (1.8, "wood_thud"), secs=4.8); assert got == [(pytest.approx(seen(plan, 1.0), abs=.02), "wood_thud")]      # further than _landed moves a sound, nearer than the strike's own reach


def test_under_the_climax_the_sound_stays_on_its_word():
    _plan, got = heard(1.2, (1.6, "wood_thud"), secs=4.8, climax=True); assert got == [(pytest.approx(1.6, abs=.01), "wood_thud")]
