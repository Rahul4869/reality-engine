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
