"""JOB 89: the long film's maker held against today's plan. Offline, WI_FAKE=1."""
import datetime as dt, json, os
import pytest
from whatifs import core, comicfilm as CF
from tests.test_comicfilm import NOW, road, script, row, paper      # noqa: F401  (road is a fixture)


# ------------------------------------------------------------------ A: the stage buys no picture
def test_a_film_of_the_stage_reckons_and_buys_no_picture():
    assert core.DEFAULTS["COMIC_DRAWER"][0] == "stage"
    p = {"id": "SC-A", "flags": {}}
    assert CF.pictures_most(p) == 0 and CF._left(p, "")[2] == 0 and CF.plan_inr()["pictures"] == 0 and CF.price_inr(p) == CF.price_inr(dict(p, pictures_all=0))


# ------------------------------------------------------------------ B: one length
def test_b_a_long_film_runs_eight_to_eleven_minutes():
    assert CF.SECONDS == (480.0, 660.0) and "8 to 11 minutes" in CF.__doc__ and "8 to 11 minutes" in core.DEFAULTS["COMIC_ON"][1] and "9 to 14" not in CF.__doc__


# ------------------------------------------------------------------ C: nothing while YouTube refuses the channel
def test_c_nothing_is_begun_gone_on_with_or_sent_while_youtube_refuses(road, monkeypatch):
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "sign-in refused")
    assert CF.due(NOW) == "" and CF.run(NOW)["skipped"] == "nothing is due" and road.calls == [] and paper() == []
    monkeypatch.setattr(CF, "current", lambda: {"id": "SC1"}); assert CF.due(NOW) == ""
    monkeypatch.setattr(CF, "unsent", lambda *a: {"id": "SC1"}); assert CF.due(NOW) == ""
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: ""); assert CF.due(NOW) == "send"
