"""A FILM IS NEVER LOST AFTER ITS MONEY IS SPENT (1 Jan 2027): every wait of a paid film has an end that somebody sees. See docs/CURRENT/SYSTEM.md."""
import pytest

from tests.test_alive_asks_1jan import Moved, drive, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import NORA, Desk, flowing, row, shot      # noqa: F401 - flowing is a fixture
from whatifs import freemotion as FM, paintalive as PA


# ------------------------------------------------------------------ a painting that is not its scene's
@pytest.mark.parametrize("n, wrong", [(24, (9, 10)), (20, (4, 5, 11, 12)), (10, (3, 6, 9))])
def test_paintings_that_no_neighbour_can_tell_are_moved_by_what_is_seen_in_them(flowing, quiet, monkeypatch, n, wrong):      # noqa: F811
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); drive(monkeypatch); p, s, wd = flowing([shot(k) for k in range(1, n + 1)])
    desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] in wrong else row(r["n"]) for r in rows])
    at, _said = visits(monkeypatch, p, s, wd, desk.take, desk.ask); assert at == [0, 2] and not p.get("still") and not quiet and "alive_held" not in p      # until 1 Jan 2027 it waited for a mend nobody makes
    assert len(desk.jobs) == n and all("small boy" not in j["words"] for j in desk.jobs[n - len(wrong):]) and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0


def test_the_note_of_a_nearer_ask_keeps_the_paintings_called_wrong(flowing, monkeypatch):      # noqa: F811
    monkeypatch.setattr(PA, "_nearer", lambda *a: None); p, s, wd = flowing(); names = [PA.name_of(x) for x in s["painted"]["plans"]]; had = {"pics": {}, "views": {}, "wrong": {names[0]: "somebody is missing"}}; desk = Desk(wd)
    assert PA.order(p, s, wd, desk.take, desk.ask, had=had, instead={names[1]}, room=9.0)["wrong"] == had["wrong"]
    assert "wrong" not in PA.order({**p, "wrong_moved": True}, s, wd, desk.take, desk.ask, had=had, instead={names[1]}, room=9.0)


def test_one_wrong_upright_painting_does_not_cost_a_short_its_movement(flowing):      # noqa: F811
    p, s, wd = flowing([shot(k) for k in range(1, 7)]); desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] == 3 else row(r["n"]) for r in rows])
    known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0, up=True, film=("LONGT", 0, lambda inr: True)); assert len(desk.jobs) == 6 == len(known["views"]) and "wrong" not in known


# ------------------------------------------------------------------ the film's own machine purse is empty
@pytest.mark.parametrize("refused, still", [((2, 4, 6, 8), True), ((5,), False)])
def test_a_film_whose_own_machine_purse_is_empty_ends_at_that_visit(moving, quiet, monkeypatch, refused, still):      # noqa: F811
    p, s, wd = moving([shot(k) for k in range(1, 11)]); desk = Moved(wd, s["painted"], lambda n, go: n in refused)
    monkeypatch.setattr(FM, "credit_left", lambda: 20.0); monkeypatch.setattr(FM, "spent_usd", lambda ep, rows=None: 5.45 if desk.lots else 0.0)      # its first go took all of PAINT_ALIVE_USD; the month has plenty left
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6); assert at == [0, 2] and len(said) == 1      # no day and no month fills it: until 1 Jan 2027 it asked for a week, was laid aside and came back to the same
    assert bool(p.get("still")) is still and p["alive_asks"] == 3 and len(quiet) == still and (not still or "its own machine money is used up" in quiet[0][1])
