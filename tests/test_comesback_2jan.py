"""1 January 2027: a film that waited because a killed job used its machine money, or because the brake fell, comes back with its own count and not with one nobody made; a look and an archive that came home are never paid
twice because a job was killed behind them. Made-up films, no key, no network. After the fault injections of an outside reader (C1, findings 3 and 4)."""
import datetime as dt
import shutil

import pytest

from tests.test_mend92_1jan import Kill, Moved, T0, _job, flowing, machine, moving, put, quiet, tab, visits  # noqa: F401
from whatifs import comicfilm as CF, core, freemotion as FM, paintalive as PA, setfilm as SF, setplan as SPL, storymask as MASK

KEEP, STORE, ROWS, BACK = CF._keep, SF._store, SF._rows, SF._back


def kill(*a, **kw): raise Kill


def held_film(moving, monkeypatch, setting):
    monkeypatch.setattr(CF, "_keep", KEEP)
    p, s, wd = moving()
    p.update(step="pictures", idea="I", title="F")
    setting("PAINT_ALIVE_USD", "2")
    put("r", 2)
    core.store().update(FM.TAB, "run", "r", {"why": FM.KILLED})
    monkeypatch.setattr(core, "now_utc", lambda: T0)
    monkeypatch.setattr(CF, "_voice_paid", lambda p: True)
    d = Moved(wd, s["painted"], lambda n, k: n in (2, 4) and k <= 2)
    with pytest.raises(CF.Waits) as e:
        PA.step(p, s, {}, wd, take=d.take, ask=d.ask)
    assert not d.made and p["alive_killed"]
    return p, s, wd, d, str(e.value)


def test_no_invented_asks(moving, monkeypatch, setting):
    p, *_ = held_film(moving, monkeypatch, setting)
    assert (p["alive_asks"], bool(p.get("other_asked"))) == (0, False)


def test_revive(moving, monkeypatch, setting):
    p, s, wd, d, why = held_film(moving, monkeypatch, setting)
    assert CF._waited_out(p, why, T0 + dt.timedelta(days=1))
    now = T0 + dt.timedelta(days=32)
    assert not CF._again_due(now)
    setting("PAINT_ALIVE_USD", "5")
    monkeypatch.setattr(core, "now_utc", lambda: now)
    p = CF.begin(now)
    assert p["id"] == "LOOKT"
    try:
        PA.step(p, s, {}, wd, take=d.take, ask=d.ask)
    except CF.Waits:
        pass
    assert not p.get("still") and p["alive_asks"] == 1, (p, d.made)
    monkeypatch.setattr(core, "now_utc", lambda: now + dt.timedelta(hours=2))
    PA.step(p, s, {}, wd, take=d.take, ask=d.ask)
    assert PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1


def restart(moving, setting, monkeypatch, tmp_path, edge):
    setting("LOOK_FIRST_ON", "TRUE")
    p, s, wd = moving()
    monkeypatch.setattr(CF, "_keep", KEEP)
    for k, v in (("_store", STORE), ("_rows", ROWS), ("_back", BACK)):
        monkeypatch.setattr(SF, k, v)
    desk = Moved(wd, s["painted"], lambda *a: False)
    orders = []
    take = machine(desk, orders)

    def done(what, jobs, ep, film=None):
        return take(what, jobs, ep, film=film)

    row = SPL._row
    def crash(kind, key, *a, **kw):
        if kind == SF.MADE and key == "LOOKT|alive" and kw.get("short_id"):
            assert MASK._in_store(kw["short_id"])
            if edge == "indexed":
                row(kind, key, *a, **kw)
            raise Kill
        return row(kind, key, *a, **kw)

    def ask(*args):
        answer = desk.ask(*args)
        if edge == "answer":
            raise Kill
        return answer

    with pytest.MonkeyPatch.context() as m:
        m.setattr(SPL, "_row", crash)
        with pytest.raises(Kill):
            PA.step(p, s, {}, wd, take=kill if edge == "disk" else done, ask=ask)
    p = next(d for r, d in CF.papers() if r["id"] == p["id"])
    assert p["alive_asked"] and len(desk.asked) == 1
    if edge in ("upload", "indexed"):
        assert len(orders) == len(tab()) == 1
    fresh = tmp_path / "new"
    shutil.copytree(tmp_path / "fields", fresh / "fields",
                    ignore=shutil.ignore_patterns("alive*", "looked.json"))
    desk.wd = str(fresh)
    visits(monkeypatch, p, s, desk.wd, done, desk.ask, 5)
    assert PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1
    PA.fetch(s, desk.wd, p)
    assert all((fresh / x["pic"]).exists() for x in s["painted"]["alive"]["views"].values())
    return len(desk.asked), len(orders), FM.spent_usd(p["id"])


@pytest.mark.parametrize("edge", ["disk", "upload", "indexed"])
def test_archive(moving, setting, monkeypatch, tmp_path, edge):
    result = restart(moving, setting, monkeypatch, tmp_path, edge)
    assert result[:2] == (1, 1), result


def test_changed_orders_get_their_own_brake_count(monkeypatch, setting):
    setting("WAY_OUT_ON", "FALSE")      # with the way out on (1 Jan 2027, _its_turn_again) the film comes back once more all the same and takes it: tests/test_wayout_1jan.py
    from tests.test_dead_ends_1jan import braked
    from whatifs import lookfirst as LF
    p = dict(id="F", idea="I", title="F", step="pictures",
             alive_brake=braked(), brake_again=CF.BRAKE_AGAIN_MOST)
    CF._lay_aside(p, "brake", T0)
    now = T0 + dt.timedelta(days=32)
    assert not CF._again_due(now)
    monkeypatch.setattr(LF, "sign", lambda: "revised")
    p = CF.begin(now)
    assert p["id"] == "F"
    p["alive_brake"] = braked()
    CF._lay_aside(p, "brake", now)
    assert CF._again_due(now + dt.timedelta(days=32))


@pytest.mark.parametrize("cell,stands,told", [("modal", False, True), ("modal,own", True, False), ("own", False, False)])
def test_the_film_machines_key_is_no_word_to_him_where_our_own_movement_moves_the_films(monkeypatch, setting, cell, stands, told):
    from whatifs import movers as MV, notify as NT
    setting("MOVERS", cell); setting("COMIC_ON", "TRUE"); setting("PAINTED_ON", "TRUE"); sent = []
    monkeypatch.setattr(MV, "_own", lambda: object() if stands else None); monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append(text))
    for name in ("on", "ready", "_closed"): monkeypatch.setattr(PA, name, lambda *a, **k: True)
    CF._shut_card()
    assert bool(sent) == told and all(("modal.com" in PA.shut_line(w)) == told for w in ("key", "refused"))
