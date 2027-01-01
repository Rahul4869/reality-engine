"""THE SECOND WAY OF A KILLED FILM, WALKED WHOLE (1 Jan 2027): its machine money is gone, our own movement (whatifs/ownmove.py, asked by paintalive.order through whatifs/movers.py) makes its scenes, they pass the normal look.
No key, no network, no machine; everybody here is invented."""
import pytest

from tests.test_alive_asks_1jan import T0, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - fixture
from tests.test_mend92_1jan import clock, put      # noqa: F401 - clock is a fixture
from tests.test_movers_1jan import BY, NEXT, film, money, ours      # noqa: F401 - fixtures
from whatifs import core, freemotion as FM, paintalive as PA


@pytest.mark.parametrize("bad", [(), (3, 9), (3, 4), "nothing"])
def test_a_killed_film_is_finished_by_our_own_movement(film, ours, clock, setting, monkeypatch, tmp_path, bad):      # noqa: F811
    f = tmp_path / "ownmove.py"; f.write_text("1"); ours.__file__ = str(f); setting("PAINT_ALIVE_USD", "2.0"); monkeypatch.setattr(core, "now_utc", lambda: T0); monkeypatch.setattr(FM, "_meter", lambda: 2.0)
    nothing = bad == "nothing"; bad = () if nothing else bad; p, s, wd, desk = film(20, "modal", no=lambda n, go: n in bad, left=money(0)); desk.now = []; ours.of, ours.desk, ours.can_ = desk.of, desk, set(range(1, 21)); put("dead", 1.9); core.store().update(FM.TAB, "run", "dead", {"why": FM.KILLED})
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 1, ends=False); assert p["alive_killed"] == {"own": "", "by": [], "lacks": 17} and not ours.got and not desk.lots and not p.get("still"), said      # not named in the cell: it is not asked
    setting("MOVERS", "own,modal"); assert PA.way_back(p, False); p.pop("alive_killed"); p.pop("alive_held"); looked = desk.judged
    if nothing:      # it stands and brings nothing: the film makes way at that visit, and is not taken up for the same again before a new month
        ours.make = lambda jobs, p_, wd_: 1 / 0; at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 1, ends=False)
        assert p["alive_killed"]["own"] == PA.own_mark() and "killed job" in said[0] and not p.get("still") and not desk.sold and not PA.way_back(p, False) and PA.way_back(p, True); return
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6, ends=bad != (3, 4))
    if bad == (3, 4): assert p["alive_killed"]["own"] and "killed job" in said[-1] and not p.get("still"); return      # two that stand side by side are told by no neighbour: it waits, and is never locked
    known = s["painted"]["alive"]
    assert sorted(set(ours.got)) == list(range(1, 21)) and not desk.lots and not desk.sold and desk.judged > looked and BY(known) == ["own"] * (20 - len(bad)), (said, BY(known))      # every clip went before the normal look; nothing was paid to a machine or a seller
    assert PA.share(s["painted"]["plans"], known) == 1 - len(bad) / 20 and not p.get("still") and FM.spent_usd("LOOKT") == 1.9


def test_a_killed_film_is_finished_by_a_maker_newly_named_inside_its_own_stop(film, clock, setting, monkeypatch):      # noqa: F811
    setting("PAINT_ALIVE_USD", "2.0"); monkeypatch.setattr(core, "now_utc", lambda: T0); monkeypatch.setattr(FM, "_meter", lambda: 2.0); put("dead", 1.9); core.store().update(FM.TAB, "run", "dead", {"why": FM.KILLED})
    p, s, wd, desk = film(20, "modal", left=money(20)); desk.now = []; visits(monkeypatch, p, s, wd, desk.take, desk.ask, 1, ends=False); assert p["alive_killed"]["by"] == [] and not desk.sold and not PA.way_back(p, True)
    setting("MOVERS", f"modal,{NEXT}"); assert PA.way_back(p, False); desk.left = money(10); assert not PA.way_back(p, False); desk.left = money(20); p.pop("alive_killed"); p.pop("alive_held")
    visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6); known = s["painted"]["alive"]
    assert BY(known) == [NEXT] * 20 and len(desk.sold) == 20 and not desk.lots and desk.lowest >= 0 and not p.get("still") and FM.spent_usd("LOOKT") == 1.9, (BY(known), desk.lowest)
