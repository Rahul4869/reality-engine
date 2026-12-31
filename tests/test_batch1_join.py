"""The join of batch 1 (22 Dec 2026): what no branch could see alone. The rehearsal's stand-in judge (longstop) stands in front of the public door; the door
then learned to ask about ONE video (losses: vid=), and the stand-in refused that word - every Short of the rehearsal failed at its release. No network."""
import contextlib, inspect


def test_the_stand_in_judge_takes_every_word_the_real_door_takes():
    from tools.rehearsal import stand_in_judge
    from whatifs import publicdoor as DOOR
    real = DOOR.may_go_public
    with contextlib.ExitStack() as st:
        assert stand_in_judge(st) is real and DOOR.may_go_public is not real
        assert str(inspect.signature(DOOR.may_go_public)) == str(inspect.signature(real))
        DOOR.record_sent("SHJOIN1", "aa11", "yt_ONE"); DOOR.record_sent("SHJOIN1", "bb22", "ig_TWO")      # Instagram's own cut went out after YouTube's
        ok, why = DOOR.may_go_public("SHJOIN1", "R4", None, "short", vid="yt_ONE")
        assert ok, why                                                                                     # passed, and judged as the cut that is on YouTube ...
        assert DOOR.verdict("SHJOIN1") == ("pass", "aa11")                                                 # ... never as the newer one of another platform
    assert DOOR.may_go_public is real
