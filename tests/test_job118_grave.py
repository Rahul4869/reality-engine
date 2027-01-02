"""JOB 118 point 2: a grave fault rests 2 h in place of 20; its count of tries stays. Fake mode."""
import pytest

from whatifs import comicfilm as CF, core
from tests.test_k46_grave import GRAVE, eye, make, said, told      # noqa: F401 - fixtures
from tests.test_paintfilm_28dec import clean_paint, road      # noqa: F401 - fixtures


def test_a_grave_fault_rests_two_hours(eye, told):
    eye.eye.answers = [said([GRAVE]), said([GRAVE])]
    before = core.now_utc()
    with pytest.raises(CF.Waits, match="try 1 of 3"): make(eye)
    assert 1.9 < (core.parse_iso(CF.current()["after"]) - before).total_seconds() / 3600 < 2.1 and CF.current()["eye"]["grave_days"] == 1
