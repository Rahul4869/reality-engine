"""A film whose machine money went with a killed job, and a bought maker behind the machine (MOVERS): it goes on by that maker and is ended only when that one has nothing left to take. No key, no network; everybody here is invented."""
from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_movers_1jan import BY, NEXT, film, go      # noqa: F401 - film is a fixture
from whatifs import paintalive as PA


def test_a_film_emptied_by_a_killed_job_is_ended_only_when_the_next_maker_has_nothing_left(film, setting, monkeypatch):      # noqa: F811
    monkeypatch.setattr(PA, "_killed", lambda p: True); monkeypatch.setattr(PA, "_used_up", lambda p: True)
    p, s, wd, desk = film(20); assert BY(go(p, s, wd, desk, 0.0)) == [NEXT] * 20 and not desk.made      # the same visit
    for why in ("", "nobody answered in time for its first scenes", "no time"): assert PA._spent_out(p, {"why": why}, False) is False      # a visit without time or judge is no end
    assert PA._spent_out(p, {"why": PA.NO_MONEY[0]}, False) is True
    setting("MOVERS", "modal"); assert PA._spent_out(p, {"why": ""}, False) is True      # named alone: as the killed-job mend has it
