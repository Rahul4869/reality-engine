"""2 Jan 2027 (M6): a fall is shown in two painted moments, as it begins and where it lands, never as one pose held. No key, no network; every scene is invented."""
import pytest

from whatifs import flowplan as FP, ownfilm as OF


def scene(n, does, **k): return {"n": n, "t0": n * 5.0, "secs": 5.0, "who": ["Rook"], "place": "a dark hall", "view": "whole bodies", "first": "He stands.", "goes": [{"at": 0.0, "does": does}], "hits": [], **k}


@pytest.mark.parametrize("does, takes", [("The old man falls onto the planks.", True), ("He is thrown to the ground.", True), ("The tower collapses beside him.", True), ("He runs to the door.", False), ("He runs, then falls.", False), ("She falls back and flees.", False), ("He lifts the lamp.", True)])
def test_a_fall_takes_a_second_pose_and_a_run_does_not(does, takes): assert FP.holds(scene(1, does)) is takes


def test_falls_are_among_the_first_that_get_one():
    scenes = [scene(n, "He lifts the lamp.", hits=[{"t": 1.0, "what": "thud"}]) for n in range(1, 31)]; scenes[17] = scene(18, "He falls onto the planks."); got = FP.reserved(scenes, 8)
    assert 18 in got and FP.strongest(scenes)[1]["n"] == 18


def test_the_painter_is_told_where_it_lands():
    said = FP._after(scene(3, "He falls onto the planks."), "flow_s003_t", ["flow_s003", "flow_s003_t"], "whole bodies")["in"]; assert "LANDED" in said and "in the same spots" not in said
    assert "in the same spots" in FP._after(scene(3, "He lifts the lamp."), "flow_s003_t", ["flow_s003", "flow_s003_t"], "whole bodies")["in"]


def test_the_mover_lets_him_land_elsewhere_and_nobody_else_jump():
    at = lambda x, r=.1, **k: {"ok": True, "heads": [{"who": "Rook", "at": [x, .3], "r": r}], **k}; a, b = at(.3), at(.65, .08, same=True)
    assert not OF._fits(a, b) and OF._fits(a, b, True) and not OF._fits(a, at(.65, .03, same=True), True) and not OF._fits(a, dict(b, same=False), True)
