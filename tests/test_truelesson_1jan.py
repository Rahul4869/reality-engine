"""1 Jan 2027: the lesson of a watching curve names the line on which viewers really left, and a new film leads on to one that is already public from its first day."""
import json

import pytest

from whatifs import comicfilm as CF, core, longcold as LC
from whatifs.org import learning as LRN
from tests import test_longcold as T
from tests.test_k56_31dec import REC, film, now_live      # noqa: F401

DUR = 600.0
LINES = [[0.0, 12.0, 0, "still", False, "the door opens"], [12.0, 30.0, 1, "still", False, "the coin is warm"], [30.0, 280.0, 2, "still", False, "he walks to the sea"],
         [280.0, 296.0, 3, "still", False, "the queue at the counter"], [296.0, 330.0, 4, "still", False, "the clerk reads every rule aloud"], [330.0, 600.0, 5, "still", False, "the flood comes"]]


def curve(*falls):
    """100 points of a slow leaving, with falls = [(second, of 100 who began)]."""
    return [(k / 100, 1.0 - .001 * k - sum(n / 100 for s, n in falls if k / 100 * DUR > s)) for k in range(1, 101)]


def test_the_steepest_fall_names_the_line_spoken_there_and_not_the_films_first():
    got = LRN._left(curve((300, 12)), DUR, LINES)
    assert got["line15"] == "the clerk reads every rule aloud" and 285 <= got["s15"] <= 303 and got["drop15"] >= 12, got


def test_a_heavy_loss_in_the_opening_is_kept_apart_and_hides_no_hole_later():
    got = LRN._left(curve((14, 30), (300, 12)), DUR, LINES)
    assert got["line15"] == "the clerk reads every rule aloud" and 12 <= got["drop15"] < 20, got
    assert got["open_line"] == "the coin is warm" and got["open15"] >= 30 and got["open_s"] < 30, got


def test_the_end_screen_is_no_hole():
    got = LRN._left(curve((300, 6), (585, 40)), DUR, LINES)
    assert got["line15"] == "the clerk reads every rule aloud" and got["drop15"] < 10, got


def _measured(**curve_):
    fid = T.film(0, T.NOW - T.dt.timedelta(days=35)); st = core.store()
    st.update("Specials", "id", fid, {"stranger": json.dumps({"curve": {"7": curve_}})}); return T.measured()[fid]


def test_the_opening_is_mended_by_its_own_line_and_the_middle_by_its_own():
    m = _measured(s=290, lost=14, line="the queue at the counter", ret30=40, drop15=12, s15=294, line15="the clerk reads every rule aloud", open15=30, open_s=12, open_line="the coin is warm")
    st, _events = LC._judge([dict(m, door=2)]); assert st["steepest"] == [{"film": m["id"], "line": "the coin is warm", "s": 12}]
    st, _events = LC._judge([dict(m, door=3)]); assert st["middle"] == [{"film": m["id"], "line": "the clerk reads every rule aloud", "s": 294, "lost": 12}]


def test_a_curve_read_before_this_day_is_read_as_it_was():
    m = _measured(s=290, lost=14, line="the queue at the counter", ret30=40, drop15=12, s15=294, line15="the door opens")
    assert LC._judge([dict(m, door=2)])[0]["steepest"][0]["line"] == "the door opens" and LC._judge([dict(m, door=3)])[0]["middle"][0]["line"] == "the queue at the counter"


def _row(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)


def test_a_new_film_leads_to_the_best_film_that_is_public_already(now_live):
    film("ONE", 9, hour=-9); film("TWO", 5, hour=-5, title="What If The Moon Fell"); film("HELD", 4, status="PRIVATE (the desk looks at it and opens it)"); film("A", 0)
    words = lambda **k: CF._words(_row("A"), dict(REC, **k))[0]
    assert words().count("The next film: ") == 1 and "The next film: https://www.youtube.com/watch?v=yt_ONE" in words()      # the one that shares its wish's words
    core.store().replace("Specials", [r for r in core.store().rows("Specials") if r["id"] != "ONE"])
    assert "yt_TWO" in words() and "yt_HELD" not in words()      # else the newest
    core.store().replace("Specials", [dict(r, format="joined") if r["id"] == "TWO" else r for r in core.store().rows("Specials")])
    assert "The next film" not in words()      # a film joined of others is none, nor is it itself


def test_a_second_part_leads_to_its_first_and_does_not_name_it_twice(now_live):
    film("ONE", 5, hour=-5); film("A", 0)
    said = CF._words(_row("A"), dict(REC, goes_on="ONE"))[0]
    assert "Part 1, where this story began: https://www.youtube.com/watch?v=yt_ONE" in said and said.count("yt_ONE") == 1, said
