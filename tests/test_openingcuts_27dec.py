"""27 Dec 2026: a stranger decides in the first seconds: there no picture of a film drawn by our stage stands longer than stagerows.OPEN_MOST_S."""
from tests.test_talk_27dec import ROOMS, row
from whatifs import comicwrite as CW
from whatifs import stagerows as SR
from whatifs import stagewrite as ST

SAY = "one two three four five six seven eight nine"


def film(n):
    lines = [CW.read_line({"say": SAY, "who": "hero", "place": "kitchen", "seen": "he stands in the kitchen"}) for _ in range(n)]
    rows = [row(i, "hero", "left", view=("front", "left", "right")[i % 3], size="waist") for i in range(n)]
    return rows, lines


def starts(rows, lines): return [CW._start(r, ST._clock(lines)) for r in rows]


def test_the_first_fifteen_seconds_change_their_picture_and_the_rest_keeps_its_own_limit():
    rows, lines = film(12); before = CW.lengths(rows, lines); assert SR.OPEN_MOST_S < max(before) <= CW.LONGEST_S and starts(rows, lines)[-1] > SR.OPEN_S + 5
    got = ST.fill(rows, lines, ROOMS); d, t = CW.lengths(got, lines), starts(got, lines)
    assert max(x for x, a in zip(d, t) if a < SR.OPEN_S) <= SR.OPEN_MOST_S + 1e-6 and max(d) <= CW.LONGEST_S + 1e-6
    assert ST.hard_faults(got, lines, {"hero"}, ROOMS) == ST.hard_faults(rows, lines, {"hero"}, ROOMS)


def test_a_moment_typed_by_hand_is_never_cut_by_it():
    rows, lines = film(12); rows[0]["own"] = "stop"
    got = ST.fill(rows, lines, ROOMS)
    assert [r for r in got if r.get("own")] == [rows[0]] and got[1]["line"] == 1
