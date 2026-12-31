"""SIX FAULTS THE READERS PROVED BEFORE UPDATE 92 (1 Jan 2027): a killed machine job, the paid look, the third order, wrong paintings, and the films of the code before. No key, no network, no machine; everybody here is invented."""
import datetime as dt, hashlib, json, os, re

import pytest

from tests.test_alive_asks_1jan import T0, Moved, drive, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_free_takes import _clip as _job, free      # noqa: F401 - free is a fixture
from tests.test_freemotion import cloud      # noqa: F401 - fixture
from tests.test_k30_still import quiet      # noqa: F401 - fixture
from tests.test_lookfirst_31dec import NORA, Desk, flowing, row, shot      # noqa: F401 - flowing is a fixture
from whatifs import cloud_motion as CM, comicfilm as CF, core, freemotion as FM, lookfirst as LF, paintalive as PA, setfilm as SF


class Kill(BaseException): pass


def usd(jobs, n=None): return CM.takes_s([dict(j, n=CM.grid(j["secs"])) for j in jobs][:n], False) * CM.RATE


def tab(ep="LOOKT"): return [r for r in core.store().rows(FM.TAB) if r["ep"] == ep]


def put(run, usd_, state="closed", ep="LOOKT", at=T0): core.store().append(FM.TAB, [{"run": run, "month": FM.month(), "ts": core.iso(at), "ep": ep, "state": state, "asked": 1, "used": 0, "usd_most": usd_, "usd": usd_, "freed_inr": 0}])


def machine(desk, asked):
    """The machine with its own count: an order the film's money cannot carry is refused whole, as freemotion._takes_run does it."""
    def take(what, jobs, ep, film=None, watch=None):
        if film - FM.spent_usd(ep) < usd(jobs) * 1.1: asked.append((len(jobs), "credit")); return {}
        got = desk.take(what, jobs, ep, film=film, watch=watch); n = len(desk.made[-1]); asked.append((len(jobs), n)); put(f"n{len(asked)}", round(usd(jobs, n), 4)); return got
    return take


@pytest.fixture
def clock(monkeypatch):
    """The machine's tab lives by the film's clock."""
    monkeypatch.setattr(FM, "now_utc", lambda: core.now_utc())


# ------------------------------------------------------------------ money-1: a job killed while its machine runs
@pytest.mark.parametrize("used, whole", [(0.20, True), (1.20, False)])
def test_a_film_whose_job_was_killed_at_the_machine_is_never_locked(moving, clock, quiet, setting, monkeypatch, used, whole):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: False); asked = []; setting("PAINT_ALIVE_USD", "2.0"); monkeypatch.setattr(core, "now_utc", lambda: T0); monkeypatch.setattr(FM, "_meter", lambda: used)
    def killed(what, jobs, ep, film=None): put("r1", round(film, 4), "open"); raise Kill
    with pytest.raises(Kill): PA.step(p, s, {}, wd, take=killed, ask=desk.ask)
    at, said = visits(monkeypatch, p, s, wd, machine(desk, asked), desk.ask, 9, ends=False); r = tab()[0]
    assert next(t for t in at if t >= FM.DEAD_H) < FM.DEAD_H + 2, at      # the next visit after its row can be settled, not twenty hours later: one film is made at a time
    assert asked and at[-1] >= 7 and (r["state"], r["why"], float(r["usd"])) == ("closed", FM.KILLED, used) and not p.get("still"), (at, said, asked, r)      # its row stood at its most: the film was locked at its second visit, with no clip made
    if whole: assert PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0 and "alive_held" not in p; return
    assert 0 < asked[-1][1] < 30 and p["alive_killed"] == 2.0 and p["alive_held"]["why"] in said[-1] and "killed job" in said[-1] and not quiet      # what the killed job used is truly gone: held with what it has, he is not told that it stays private
    done = []; monkeypatch.setattr(CF, "_voice_paid", lambda q: True); monkeypatch.setattr(CF, "_lay_aside", lambda q, why, t: done.append(why) or {"ok": False}); late = core.parse_iso(p["alive_held"]["since"]) + dt.timedelta(hours=PA.HELD_MOST_H)
    assert CF._waited_out(p, said[-1], late) and len(done) == 1
    back = {"kept": "LOOKT", "laid": core.iso(T0)}; monkeypatch.setattr(CF, "papers", lambda: [({"id": "LOOKT", "short_id": "none: laid aside"}, p), ({"id": "M", "short_id": "made: M"}, {"id": "M", "closed": core.iso(late)})])
    assert not CF._its_turn_again(back, late); setting("PAINT_ALIVE_USD", "3.0"); assert CF._its_turn_again(back, late); p.pop("alive_killed"); setting("PAINT_ALIVE_USD", "0"); assert CF._its_turn_again(back, late)      # it takes nobody's place for a day while nothing new can come of it


def test_a_killed_jobs_row_is_settled_by_the_meter_and_its_paid_part_is_booked(clock, setting, monkeypatch):
    now, booked = [T0], []; monkeypatch.setattr(core, "now_utc", lambda: now[0]); monkeypatch.setattr(FM, "cost", lambda *a, **k: booked.append((round(a[3], 2), a[4]))); setting("FREE_MOTION_PAID_ON", "TRUE")
    put("old", 27.0, ep="A"); put("dead", 4.3, "open"); meter = [30.0]; monkeypatch.setattr(FM, "_meter", lambda: meter[0]); row_ = lambda: next(r for r in tab() if r["run"] == "dead")
    now[0] = T0 + dt.timedelta(hours=6.9); FM.settle_dead(); assert row_()["state"] == "open"      # its job may still live
    now[0] = T0 + dt.timedelta(hours=7); meter[0] = None; FM.settle_dead(); assert row_()["state"] == "open" and not booked      # nobody could read the meter
    monkeypatch.setattr(FM, "_meter", lambda: 1 / 0); FM.settle_dead(); assert row_()["state"] == "open"
    monkeypatch.setattr(FM, "_meter", lambda: 30.0); FM.settle_dead(); r = row_(); free_ = FM.free_usd(); assert r["state"] == "closed" and float(r["usd"]) == 3.0 and booked == ([(round(30.0 - max(27.0, free_), 2), "LOOKT")] if free_ < 30.0 else [])
    put("dead2", 4.3, "open"); monkeypatch.setattr(FM, "_meter", lambda: 99.0); FM.settle_dead(); assert float(next(r for r in tab() if r["run"] == "dead2")["usd"]) == 4.3      # never more than its order's most


def test_an_order_ended_at_the_look_whose_client_says_nothing_stands_open_until_the_meter_tells(free, tmp_path, monkeypatch):      # noqa: F811
    free.on(meter=1.0); monkeypatch.setattr(FM, "_interrupt", lambda p: None); monkeypatch.setattr(FM, "ENDS_S", 0.3); jobs = [_job(tmp_path, k, "SLOWCLIP " + k, tries=1, looked=True) for k in "abcdefghij"]
    got = FM.takes("clip", jobs, "SHDEAF", film=4.0, watch=lambda made: True); r, = tab("SHDEAF"); assert "a" in got and r["state"] == "open" and float(r["usd"]) == float(r["usd_most"]) > 0, r
    now = FM.now_utc() + dt.timedelta(hours=8); monkeypatch.setattr(FM, "now_utc", lambda: now); monkeypatch.setattr(FM, "month", lambda: r["month"]); monkeypatch.setattr(FM, "_meter", lambda: 0.05); FM.settle_dead(); r, = tab("SHDEAF"); assert r["state"] == "closed" and float(r["usd"]) == 0.05


# ------------------------------------------------------------------ money-2: the look at the paintings is paid once
def test_the_look_at_the_paintings_is_kept_though_the_machine_brings_nothing(flowing, quiet, monkeypatch):      # noqa: F811
    from whatifs import paintfilm as PF
    p, s, wd = flowing([shot(n) for n in range(1, 13)]); desk = Desk(wd); kept, at = {}, os.path.join(wd, LF.FILE); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PA, "_nearer", lambda *a: None)
    def store(q, what, wd_, names, note=None): kept.update(note=note, files={n: open(os.path.join(wd_, n), "rb").read() for n in names})
    def back(q, wd_, what):
        for n, b in kept.get("files", {}).items():
            with open(os.path.join(wd_, n), "wb") as f: f.write(b)
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_rows", lambda q: {"alive": {"json": json.dumps(kept["note"])}} if kept else {}); monkeypatch.setattr(SF, "_back", back); now, n = [T0], []; monkeypatch.setattr(core, "now_utc", lambda: now[0])
    for _visit in range(5):
        if os.path.exists(at): os.remove(at)      # each visit is another runner
        with pytest.raises(CF.Waits): PA.step(p, s, {}, wd, take=lambda *a, **k: {}, ask=desk.ask)
        now[0] = core.parse_iso(p["after"]); n.append(len(desk.asked))
    assert n[0] > 0 and n == [n[0]] * 5, n


# ------------------------------------------------------------------ money-3: the order after the second try fits what is really left
def test_the_order_after_the_second_try_is_as_large_as_the_money_that_is_left(moving, clock, setting, monkeypatch):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 117)]); desk = Moved(wd, s["painted"], lambda n, go: n <= 6 and go == 1); desk.between = 10; asked = []; setting("PAINT_ALIVE_USD", "4.3"); monkeypatch.setattr(core, "now_utc", lambda: T0)
    known = PA.order(p, s, wd, machine(desk, asked), desk.ask, room=4.3)
    assert [n for _j, n in asked[:2]] == [22, 6] and len(asked) >= 3 and not [x for x in asked if x[1] == "credit"] and len(known["views"]) >= 70 and FM.spent_usd("LOOKT") <= 4.3, (asked, len(known["views"]))


# ------------------------------------------------------------------ money-4: a wrong painting takes no good scene's place
def test_paintings_known_as_wrong_take_the_last_places(flowing, quiet, monkeypatch):      # noqa: F811
    p, s, wd = flowing([shot(n) for n in range(1, 41)])
    for k, x in enumerate(s["painted"]["shots"], 1): x["flow"]["first"] = f"Nora stands at the great wheel number {k} , Tim hangs on the lever beside her."
    names = [PA.name_of(x) for _i, _j, x in PA.views(s["painted"]["plans"])]; num = {"v" + hashlib.sha256(n.encode()).hexdigest()[:10]: k + 1 for k, n in enumerate(names)}
    desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if int(re.search(r"number (\d+)", r["painted"])[1]) <= 6 else row(r["n"]) for r in rows])
    known = PA.order(p, s, wd, lambda what, jobs, ep, film=None: {k: v for k, v in desk.take(what, jobs, ep, film).items() if not 7 <= num[k] <= 14}, desk.ask, room=9.0); assert len(known["views"]) == 26 and len(known["wrong"]) == 6
    for want in ([7, 8, 9, 10], [11, 12, 13, 14]):
        desk.lots.clear(); known = PA.order(p, s, wd, desk.take, desk.ask, room=0.7, had=known); assert [num[j["key"]] for j in desk.jobs] == want and len(known["wrong"]) == 6, [num[j["key"]] for j in desk.jobs]
    desk.lots.clear(); known = PA.order(p, s, wd, desk.take, desk.ask, room=0.1, had=known); assert not desk.jobs and known["why"] == PA.NO_MONEY[0] and len(known["wrong"]) == 6      # an empty purse is still called one, or the film would ask without end


# ------------------------------------------------------------------ upgrade-1 and upgrade-2: the films of the code before
@pytest.mark.parametrize("gone, goes_on", [((5, 12, 19, 26, 33), True), (tuple(range(1, 31)), False)])
def test_the_brake_does_not_catch_a_film_that_already_moves_well(moving, monkeypatch, gone, goes_on):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 41)]); desk = Moved(wd, s["painted"], lambda n, go: False); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0); want = [r[1] for r in PA.wanted(s["painted"])]
    bad = [PA.name_of(s["painted"]["plans"][k]) for k in gone]; key = lambda n: "v" + hashlib.sha256(n.encode()).hexdigest()[:10]
    old = {"pics": {}, "views": {k: v for k, v in known["views"].items() if k not in bad}, "asked": 40, "why": "", "refused": {key(b): "an arm too many" for b in bad}}      # as the code before the brake left it: no "lot"
    p = {"id": "LOOKT", "flags": {}, "alive_days": 1}; SF._store(p, "alive", wd, [], {"alive": old}); hard = {k + 1 for k, n in enumerate(want) if n in bad}; desk = Moved(wd, s["painted"], lambda n, go: n in hard or n == 0)
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6, ends=False)
    if goes_on: assert len(at) <= 3 and len(said) == len(at) - 1 and not any("brake" in x for x in said) and "alive_brake" not in p and "alive_held" not in p and not p.get("still") and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 0.875, (at, said)
    else: assert len(said) == 6 and all("the brake" in x for x in said) and p["alive_brake"]      # a film that hardly moves is braked as before


def test_old_private_films_do_not_hold_the_next_ones():
    def rows(*papers): return [({"id": f"SC{n}", "short_id": f"made: SC{n}"}, {"id": f"SC{n}", "closed": core.iso(T0 + dt.timedelta(days=n)), **d}) for n, d in enumerate(papers)]
    old, grave, now_, moved = {"still": True, "alive_days": 4}, {"still": True, "eye": {"grave_days": 3}}, {"still": True, "still_by": "clips", "still_sign": LF.sign()}, {}
    assert not CF._brake_row(rows(old, grave)) and not CF._brake_row(rows(old, now_)) and not CF._brake_row(rows(now_, {**now_, "still_sign": "written otherwise"}))
    assert CF._brake_row(rows(now_, now_)) and CF._brake_row(rows(now_, old, {"no_flow": True})) and not CF._brake_row(rows(now_, now_, moved))
