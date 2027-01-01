"""JOB M16, NO FILM WAITS FOR EVER (29 Dec 2026): a painted film whose job is killed in each of its paid calls still ends finished. The first is the sheet list: its order is read for free. Offline, WI_FAKE=1."""
import collections, datetime, re

import pytest
import time_machine

from whatifs import core
from tests import test_realwalk_28dec as RW
from tests.test_paintfilm_28dec import road      # noqa: F401 (a fixture)

POINTS = [("order paint_sheets", 1), ("picture fig_ana", 1), ("picture place_yard", 1), ("sheet points look", 1), ("order master_sound", 1), ("voice", 3), ("check", 1), ("door", 1), ("picture loud", 1)]


@pytest.fixture(autouse=True)
def _december():
    """These walks count December's prices under the code's own stop of Rs 450; since 1 January 2027 the code counts Google's doubled ones (googleprices.STEP), which some of these films do not fit. January under the live stop: tests/test_january_1jan.py."""
    with time_machine.travel(datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc), tick=True): yield


@pytest.mark.parametrize("name,nth", POINTS, ids=[f"{n}-{k}".replace(" ", "_") for n, k in POINTS])
def test_a_painted_film_killed_at_this_call_is_still_finished(road, setting, monkeypatch, name, nth):
    monkeypatch.setattr(core, "WORK", road.wd + "_books")
    paid = []
    shipped = lambda k, v: setting(k, "FALSE" if k == "REPEAT_JUDGES_ON" else "500" if k == "COMIC_FILM_MAX_INR" else v)      # RULES 15 (V1): the judges that only repeat are silent, as the cell ships (the walk of 28 Dec switches them on). 1 Jan 2027: the look beside a hit came in, and a look whose job was killed before it left is counted again when it is asked anew (never paid twice): Rs 5 over the old stop of Rs 450. Under our own movement a film stops at comicfilm.OWN_STOP_INR, Rs 1,050, where the cell allows it
    ended = RW._film_walk(road, shipped, monkeypatch, 500.0, paid=paid, die_at=(name, nth))
    got = collections.Counter(re.sub(r"paint_screal500r?_", "", x) for x in paid)
    assert ended == "film done", (ended, got)
    assert got["order paint_sheets"] <= 1 and not got["paint_sheets"], got      # the order that is out (the harness's kill leaves it at the seller) is read for free, never sent again or bought direct
