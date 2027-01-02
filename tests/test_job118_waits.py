"""JOB 118 point 2: a judge without an answer is asked again after 2 h, then 6 h, then 24 h. Fake mode, the judges stood in. (The grave fault: test_job118_grave.py.)"""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, core
from tests.test_comicfilm import NOW, road      # noqa: F401 - fixture


def hours(p, now): return (core.parse_iso(p["after"]) - now).total_seconds() / 3600


def test_the_checks_judge_without_an_answer_is_asked_again_after_2_then_6_hours_and_the_tries_are_counted(road, setting):
    setting("COMIC_FILMS_MONTH", "1"); road.verdicts = [("void", {"why": "no answer"})] * 2
    CF.run(NOW); p = CF.current(); assert p["void_looks"] == 1 and hours(p, NOW) == 2
    later = NOW + dt.timedelta(hours=2); CF.run(later); p = CF.current(); assert p["void_looks"] == 2 and hours(p, later) == 6


def test_the_doors_judge_without_an_answer_is_asked_again_after_2_then_6_hours(road, setting):
    setting("COMIC_FILMS_MONTH", "1"); road.door = [("void", {"why": "no answer"})] * 2
    CF.run(NOW); p = CF.current(); assert p["void_doors"] == 1 and hours(p, NOW) == 2
    later = NOW + dt.timedelta(hours=2); CF.run(later); p = CF.current(); assert p["void_doors"] == 2 and hours(p, later) == 6


def test_the_third_and_every_later_rest_is_a_day():
    assert [CF._void_rest({"void_looks": n}, "void_looks") for n in (1, 2, 3, 4)] == [2, 6, 24, 24]
