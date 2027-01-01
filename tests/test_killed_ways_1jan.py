"""A FILM WHOSE MACHINE JOB WAS KILLED IS NEVER LOST (1 Jan 2027): its three ways on, and the row of a job killed on a month's last day. No limit is raised. No key, no network, no machine; everybody here is invented."""
import datetime as dt, json, types

import pytest

from tests.test_alive_asks_1jan import T0, Moved, moving      # noqa: F401 - moving is a fixture
from tests.test_dead_ends_1jan import books      # noqa: F401 - fixture
from tests.test_k30_still import quiet      # noqa: F401 - fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from tests.test_mend92_1jan import clock, machine, put, tab      # noqa: F401 - clock is a fixture
from tests.test_movers_1jan import NEXT, THIRD
from whatifs import comicfilm as CF, core, freemotion as FM, movers as MV, paintalive as PA

LAID = "2027-01-02T03:00:00Z"; NOW = T0 + dt.timedelta(days=3); FEB = dt.datetime(2027, 2, 2, 3, tzinfo=dt.timezone.utc)


@pytest.fixture
def own(monkeypatch, tmp_path):
    """Our own movement as the list of movers names it (whatifs/movers.py): own.stands, and its file, whose bytes are its mark."""
    f = tmp_path / "ownmove.py"; f.write_text("1"); m = types.SimpleNamespace(stands=False, file=f)
    monkeypatch.setattr(MV, "own_stands", lambda: m.stands); monkeypatch.setattr(MV, "_own", lambda: types.SimpleNamespace(__file__=str(f))); return m


def paper(fid, n=0, **k): return {"id": fid, "short_id": "none: laid aside: x", "json": json.dumps({"id": fid, "title": fid, "closed": LAID, "begun": LAID, **k})}
def idea(fid, laid=LAID): return {"id": "I" + fid, "short_id": "", "ts": LAID, "json": json.dumps({"title": fid, "state": "waiting", "kept": fid, "laid": laid})}
def PA_sign():
    from whatifs import lookfirst as LF
    return LF.sign()
def due(now): got = CF._again_due(now); return got and got[1]["kept"]


# ------------------------------------------------------------------ way 1: the machine, inside the film's own cell and the month's stop
def test_a_killed_film_with_room_in_its_cell_waits_for_the_new_month_in_its_own_place(moving, clock, quiet, setting, monkeypatch):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: False); asked = []; setting("PAINT_ALIVE_USD", "5.5"); start = dt.datetime(2027, 1, 30, 3, tzinfo=dt.timezone.utc); now = [start]
    monkeypatch.setattr(core, "now_utc", lambda: now[0]); monkeypatch.setattr(FM, "_meter", lambda: FM.free_usd() if now[0].month == 1 else 0.0); monkeypatch.setattr(FM, "credit_left", lambda: FM.stop_usd() - max(FM.used_usd(), FM._meter())); setting("FREE_MOTION_PAID_ON", "FALSE"); put("dead", 1.2, at=start); core.store().update(FM.TAB, "run", "dead", {"why": FM.KILLED})
    for _n in range(12):
        try: PA.step(p, s, {}, wd, take=machine(desk, asked), ask=desk.ask); break
        except CF.Waits: assert "alive_killed" not in p and now[0].month == 1 and not asked; now[0] = core.parse_iso(p["after"])
    assert now[0].month == 2 and asked and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0 and not p.get("still") and FM.spent_usd("LOOKT") <= 5.5      # the month's stop was full: nothing was asked; the first visit of the new month made it whole


def test_a_killed_film_comes_back_to_the_machine_only_where_its_cell_has_room(books, own, clock, setting, monkeypatch):      # noqa: F811
    P, I, _c = books; P.append(paper("SC1", alive_killed={"own": ""})); I.append(idea("SC1")); setting("PAINT_ALIVE_USD", "5.5"); used = [5.4]; monkeypatch.setattr(FM, "spent_usd", lambda ep, rows=None: used[0])
    monkeypatch.setattr(PA, "_open_row", lambda p: False); assert due(NOW) is None and due(FEB) is None      # what the killed job used counts: nothing goes past the cell, and a new month brings it nothing
    used[0] = 1.0; assert due(NOW) == "SC1"
    monkeypatch.setattr(FM, "spent_usd", lambda ep, rows=None: 1 / 0); assert due(NOW) is None      # nobody could read it
    P[0] = paper("SC1", alive_killed=5.5); used[0] = 1.0; monkeypatch.setattr(FM, "spent_usd", lambda ep, rows=None: used[0]); assert due(NOW) == "SC1"      # a paper of the code before


@pytest.mark.parametrize("killed, left, brake, end", [(True, False, "", CF.Waits), (False, False, "", CF.Unmoved), (True, True, "", CF.Unmoved), (True, False, "nine of ten were refused", CF.Unmoved)])
def test_the_way_out_gives_up_no_film_whose_money_a_killed_job_took(flowing, quiet, monkeypatch, killed, left, brake, end):      # noqa: F811
    p, s, _wd = flowing([shot(n) for n in range(1, 31)]); way = types.SimpleNamespace(decide=lambda *a: (_ for _ in ()).throw(CF.Unmoved("only 0% of its scenes move")))
    for k, f in {"_used_up": lambda p: not left, "_killed": lambda p: killed, "_stopped": lambda p: brake, "_shut": lambda p, known: "", "_makers_now": lambda p, n: [], "own_mark": lambda: ""}.items(): monkeypatch.setattr(PA, k, f)
    with pytest.raises(end): PA._enough(p, s["painted"], {"pics": {}, "views": {}, "why": PA.NO_MONEY[0]}, (), None, way)
    assert (p.get("alive_killed") or {}).get("lacks") == (26 if end is CF.Waits else None)      # laid aside with all it has, before every other film when there is a way on; not given up, not counted among the films that failed


# ------------------------------------------------------------------ way 2: our own movement
def test_our_own_movement_brings_a_killed_film_back_before_every_other(books, own, monkeypatch):      # noqa: F811
    P, I, _c = books; monkeypatch.setattr(PA, "_cell_left", lambda p: False); monkeypatch.setattr(PA, "_open_row", lambda p: False)
    P += [paper("SC0"), paper("SC1", alive_killed={"own": ""}), paper("SC2", laid_back="2027-01-03T00:00:00Z")]; I += [idea("SC0", "2027-01-01T04:00:00Z"), idea("SC1")]; monkeypatch.setattr(CF, "_ready", lambda: [{"id": "SC9"}])
    assert due(NOW) is None and due(FEB) is None      # it does not stand yet
    own.stands = True; mark = PA.own_mark(); assert mark and due(NOW) == "SC1"      # although another paper is ready and another film was laid aside longer
    P[1] = paper("SC1", alive_killed={"own": mark}); assert due(NOW) is None      # it was not enough as it is written: no second try of the same ...
    assert due(FEB) == "SC1"; own.file.write_text("2"); assert due(NOW) == "SC1"      # ... before a new month, or before it can do more
    p = CF._revive((I[1], json.loads(I[1]["json"])), NOW); assert p["id"] == "SC1" and "alive_killed" not in p


def test_a_maker_newly_named_brings_a_killed_film_back_where_it_can_finish_it(books, own, setting, monkeypatch):      # noqa: F811
    from whatifs import samplekinds as SK, sellers as SL
    P, I, _c = books; monkeypatch.setattr(PA, "_cell_left", lambda p: False); monkeypatch.setattr(PA, "_open_row", lambda p: False); monkeypatch.setattr(SK, "_key", lambda pr: "k"); door = [True]; monkeypatch.setattr(SL, "door", lambda k: (door[0], "")); setting("USD_INR", "117")
    left = [30 * PA.great_inr(NEXT) + 200]; monkeypatch.setattr(CF, "_fits", lambda p, need, after: need <= left[0]); was = {"own": "", "by": [], "lacks": 30}
    P += [paper("SC0"), paper("SC1", alive_killed=was)]; I += [idea("SC0", "2027-01-01T04:00:00Z"), idea("SC1")]; monkeypatch.setattr(CF, "_ready", lambda: [{"id": "SC9"}])
    setting("MOVERS", "modal"); assert due(FEB) != "SC1"      # nobody else is named
    setting("MOVERS", f"modal,{NEXT}"); assert due(NOW) == "SC1"      # before every other film
    door[0] = False; assert due(FEB) != "SC1"; door[0] = True      # its seller takes nothing now
    left[0] = 29 * PA.great_inr(NEXT); assert due(FEB) != "SC1"; left[0] = 1e6      # the film's own stop does not carry the scenes it lacks: none is bought for a film that cannot be finished
    P[1] = paper("SC1", alive_killed={**was, "by": [NEXT]}); assert due(NOW) != "SC1" and due(FEB) == "SC1"      # asked already: once more in a new month
    setting("MOVERS", f"modal,{NEXT},{THIRD}"); assert due(NOW) == "SC1"
    P[1] = paper("SC1", alive_killed={**was, "by": []}, alive_brakes={m: {"by": PA_sign()} for m in (NEXT, THIRD)}); assert due(FEB) != "SC1"      # their own brakes fell in this film
    P[1] = paper("SC1", alive_killed=5.5); assert due(NOW) == "SC1"; left[0] = 3 * PA.great_inr(NEXT); assert due(NOW) != "SC1"      # a paper of the code before says not how many it lacks: as many as a whole film
    monkeypatch.setattr(CF, "_fits", lambda *a: 1 / 0); assert due(FEB) != "SC1"      # nobody could read its money


# ------------------------------------------------------------------ way 3: it waits with everything, in nobody's place
def test_a_killed_film_whose_cell_is_used_up_makes_way_at_once_and_is_told_each_week(books, own, monkeypatch, setting):      # noqa: F811
    from whatifs import facts as FCT, governor as G
    P, I, cards = books; monkeypatch.setattr(CF, "_close", lambda q, why, t: P.append({"id": q["id"], "short_id": why, "json": json.dumps(dict(q, closed=core.iso(t)))})); monkeypatch.setattr(CF, "_voice_paid", lambda q: True)
    setting("PAINTED_ON", "FALSE"); setting("COMIC_WEEK_FIRST", "1"); monkeypatch.setattr(G, "comic_month", lambda *a: 15); monkeypatch.setattr(G, "long_first", lambda *a: False); monkeypatch.setattr(FCT, "held", lambda now: False); monkeypatch.setattr(CF, "_full_by_hand", lambda: False); monkeypatch.setattr(CF, "_voice_rest", lambda now: False)
    why = "its own machine money is used up"
    for n in (1, 2):
        p = {"id": f"SC{n}", "idea": "", "title": f"Film {n}", "begun": core.iso(T0), "alive_killed": {"own": ""}, "alive_held": {"why": why, "since": core.iso(T0)}}
        assert CF._waited_out(p, f"only 10% of its views move ({why}): it waits with all it has", T0) and P[-1]["short_id"].startswith("none: laid aside")      # not a day later: one film is made at a time
    assert CF.room(T0 + dt.timedelta(hours=1)) and CF.begun(T0) == 0      # two such films in a row are no two refused ones: the next film begins
    assert len(cards) == 2 and all("Everything paid for it is kept" in t and "each new month" not in t for _k, t in cards)
    from whatifs import digests as DG
    week = [x for x in DG.own_lines(T0) if "in another way" in x]; assert len(week) == 2 and "Film 1" in week[0] and all(json.loads(r["json"])["kept"] for r in I)
    I.clear(); assert not [x for x in CF.lost_lines(T0)]


def test_a_killed_film_for_which_nothing_more_comes_does_not_keep_its_place(monkeypatch):
    left, killed, p = [False], [True], {"id": "SC1"}; monkeypatch.setattr(PA, "_cell_left", lambda q: left[0]); monkeypatch.setattr(PA, "_killed", lambda q: killed[0]); monkeypatch.setattr(PA, "_open_row", lambda q: False); no = {"why": "too many clips were refused"}
    assert PA._spent_out(p, no, False) and not PA._spent_out(p, no, True) and not any(PA._spent_out(p, {"why": w}, False) for w in (PA.NO_MONEY[1], "no room for the one look at them"))      # a clip that came is an ask; where the look had no room it was not asked yet
    left[0] = True; assert not PA._spent_out(p, no, False); left[0], killed[0] = False, False; assert not PA._spent_out(p, no, False) and PA._spent_out(p, {"why": PA.NO_MONEY[0]}, False)      # every other film as before


def test_a_film_that_waits_for_another_reason_is_held_its_day_as_before(books, monkeypatch):      # noqa: F811
    P, _I, _c = books; monkeypatch.setattr(CF, "_voice_paid", lambda q: True); monkeypatch.setattr(CF, "_dry", lambda q, n: False); p = {"id": "SC1", "title": "A", "alive_held": {"why": "the brake", "since": core.iso(T0)}}
    assert CF._waited_out(p, "the brake", T0 + dt.timedelta(hours=23)) is None and not P


# ------------------------------------------------------------------ a job killed on a month's last day
def test_the_row_of_a_job_killed_on_the_months_last_day_is_closed_in_the_new_month(clock, setting, monkeypatch):      # noqa: F811
    eve = dt.datetime(2027, 1, 31, 22, tzinfo=dt.timezone.utc); now, booked = [eve], []; monkeypatch.setattr(core, "now_utc", lambda: now[0]); setting("FREE_MOTION_PAID_ON", "TRUE"); monkeypatch.setattr(FM, "cost", lambda *a, **k: booked.append((round(a[3], 2), a[4])))
    free = FM.free_usd(); put("old", free - 1.0, ep="A", at=eve); put("dead", 4.3, "open", at=eve); row_ = lambda run="dead": next(r for r in core.store().rows(FM.TAB) if r["run"] == run); monkeypatch.setattr(FM, "_meter", lambda: 0.4)
    now[0] = eve + dt.timedelta(hours=6.9); FM.settle_dead(); assert row_()["state"] == "open"      # its job may still live, in the new month too
    now[0] = eve + dt.timedelta(hours=7); assert FM.month() == "2027-02"; FM.settle_dead(); r = row_()
    assert (r["state"], r["why"], r["month"], float(r["usd"])) == ("closed", FM.KILLED, "2027-01", 4.3) and booked == [(3.3, "LOOKT")]      # at its most: the new month's meter knows nothing of it. Booked is what January's free credit did not carry
    assert FM.used_usd() == 0.0 and FM.spent_usd("LOOKT") == 4.3; FM.settle_dead(); assert len(booked) == 1
    put("feb", 2.0, "open", at=now[0]); now[0] += dt.timedelta(hours=8); monkeypatch.setattr(FM, "_meter", lambda: None); FM.settle_dead(); assert row_("feb")["state"] == "open"
    put("jan2", 1.0, "open", at=eve); core.store().update(FM.TAB, "run", "jan2", {"month": "2027-01"}); FM.settle_dead(); assert row_("jan2")["state"] == "closed" and row_("feb")["state"] == "open"      # a meter nobody can read keeps only the running month's rows
    monkeypatch.setattr(FM, "_meter", lambda: 0.4); FM.settle_dead(); assert float(row_("feb")["usd"]) == 0.4
