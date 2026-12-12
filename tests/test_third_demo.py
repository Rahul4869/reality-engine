"""THIRD PR (found by the whole-suite proof on the third PR's head): `cli demo` makes one long video and one Short on a Sheet of its own. Setup gives a new
Sheet the Shorts mix A 42 / B 25 / C 33, and its first Short is drawn by its id (SH + the minute; formats.short_pick), so a third of the minutes drew
the whole story C (about 2:20) - longer than the demo's small long video, and red on tests/test_v12_b10.py's one long video and one Short. The demo's
own Sheet now draws no C (tools/demo.py own_sheet); the rehearsal makes the whole story, and the owner's own Sheet keeps its share."""
from tools import demo as DM
from whatifs import core
from whatifs import formats as FMT
from whatifs import manage as MG

DAY = [f"SH20261212{m // 60:02d}{m % 60:02d}" for m in range(24 * 60)]      # the first Short's id at every minute of a day


def test_the_demos_own_sheet_never_draws_a_whole_story_short(monkeypatch):
    monkeypatch.setattr(FMT, "whole_carried", lambda write=False: {"made": 0, "carried": 1})      # a month whose money carries a whole story (December's)
    MG.setup()
    assert "C" in FMT.short_shares() and {FMT.short_pick(e) for e in DAY} == {"A", "B", "C"}      # the cause: a new owner's Sheet draws C at some minutes
    DM.own_sheet()
    assert "C" not in FMT.short_shares() and {FMT.short_pick(e) for e in DAY} == {"A", "B"}, FMT.short_shares()
    assert core.S("VOICE") == "C" and not core.S("LADDER_ON", bool)                              # and the demo's other two cells, as before
