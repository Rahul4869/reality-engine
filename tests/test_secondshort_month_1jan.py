"""The month walked day by day through the real doors: how many Shorts the code really makes beside fifteen long films, and that no second Short costs the month a film. Only the sellers, the machine and the eye are fakes."""
import datetime as dt, shutil
import pytest
from whatifs import comicfilm as CF, core, facts as FCT, flowplan as FP, freemotion as FM, governor as G, outbook as OB, paintalive as PA, scenecut as SC, shorts2 as SH
from tests import test_k23_second_pass as K
from tests.test_k23_second_pass import doors, jan      # noqa: F401 (fixtures)
from tests.test_longmoney_26dec import T


def light_film(doors, fid, had, per_film):      # noqa: F811
    """A film booked at what it takes, without its clips being walked one by one: its words, voices and paintings, its dollars of the machine as far as they reach, and the scenes bought in place of the rest."""
    K.book(had, fid, "writing, voices, paintings"); p = {"id": fid, "seconds": 510.0, "flags": {}, "step": "pictures", "ahead": True, "begun": core.iso(doors.now[0]), "machine_share_inr": round(PA.share_inr(max(1, G.long_kept(doors.now[0]))), 2)}; CF._keep(p, doors.now[0])
    usd = min(per_film, PA.month_usd_left()[1]); FM.book(fid, usd); K.book(PA.bought_inr(per_film - usd) + 2 * PA.great_inr() + PA._last_looks_inr(510.0), fid, "clips and looks"); return p


def light_short(doors, lid, ep, now):      # noqa: F811
    dollars = getattr(PA, "short_usd", PA.spare_usd)() >= PA.SHORT_USD - 1e-9; beside = getattr(PA, "phone_beside", None); fits = lambda inr: CF._had(lid) + inr <= SC._film_stop(lid) + 1e-9 and SH._budget_ok(inr, now)[0]
    if not SH._budget_ok(0.0, now)[0] or not dollars and not (beside and beside(lid)) or not fits(FP.short_inr() + (0.0 if dollars else SC.phone_inr())): return None
    K.book(FP.short_inr(), lid, "upright paintings"); K.book(G.film_short_inr(), ep, "its words and its judge")
    if dollars: FM.book(ep, PA.SHORT_USD)
    else: K.book(SC.phone_inr(), lid, "upright clips")
    return True


def short_of(doors, tmp, lid, ep, s, now):      # noqa: F811
    """One Short as scenecut._run asks for it: the month's door, the machine's gate, its paintings and its clips under its film's stop. True = it is made; None = nothing was begun."""
    beside = getattr(PA, "phone_beside", None); dollars = getattr(PA, "short_usd", PA.spare_usd)
    if not SH._budget_ok(0.0, now)[0] or dollars() < PA.SHORT_USD - 1e-9 and not (beside and beside(lid)): return None
    fits = lambda inr: CF._had(lid) + inr <= SC._film_stop(lid) + 1e-9 and SH._budget_ok(inr, now)[0]
    if not fits(FP.short_inr()): return None
    K.book(FP.short_inr(), lid, "upright paintings"); K.book(G.film_short_inr(), ep, "its words and its judge"); up = tmp / ep
    ups = [dict(s["painted"]["plans"][k], w=1080, h=1920, secs=5.0, layers=[{"pic": "fields/a.png", "flow": f"{ep}{k}", "fields": []}], at=k) for k in range(8)]
    shutil.copytree(tmp / "fields", up / "fields")
    return PA.phone({"ep": ep}, ups, s, str(up), lambda: None, fits, take=doors.take, ask=lambda *a, **k: {}, film=lid) >= PA.MOVING_LEAST


def january(doors, monkeypatch, tmp_path, pace=4, per_film=0.0):      # noqa: F811
    """per_film = dollars of machine a film takes when it is booked lightly; 0 = every clip through the real order. -> films public, first Shorts, second Shorts, Shorts begun and lost, rupees left, films kept private because too few of their scenes move."""
    monkeypatch.setattr(CF, "week_most", lambda now: pace); made, n = {}, {"first": 0, "second": 0, "lost": 0, "private": 0}
    for d in range(1, 32):
        now = doors.now[0] = T(f"2027-01-{d:02d} 06:00"); OB.forget(); G.keeps_write(); FCT._money(now); recent = [x for x in made.values() if (now - x[2]).days < 7]
        if len(recent) < pace and CF.room(now):
            fid = f"SC2701{d:02d}"; tmp = tmp_path / fid; s = None
            if per_film: p = light_film(doors, fid, 500.0, per_film)
            else: p, s, moved = K.one_film(doors, tmp, fid, 500.0); assert K.last_looks(p), d
            if not per_film and moved < PA.MOVING_LEAST:      # the month's machine alone cannot move every film (test_k23_second_pass shows the same loss): such a film is paid, stays private and gets no Short
                K.book(80.0, fid, "check, door, covers"); CF._keep(dict(p, step="done"), now); n["private"] += 1; core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(now), "status": "HELD"}]); continue
            K.book(80.0, fid, "check, door, covers"); CF._keep(dict(p, step="done"), now); core.store().update(CF.ST.TAB, "id", fid, {"short_id": "made"}); made[fid] = (tmp, s, now)
            core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(now), "status": "POSTED", "yt_id": f"vid0000{d:04d}", "title": "What if", "views_7d": "40"}])
        for turn in range(3):      # the scene job comes several times a day
            lid = SC.due(now)
            if not lid: break
            st = SC._state(lid); ep = f"SH2701{d:02d}{turn}"; good = sum(1 for x in st["made"] if not x.get("failed")); assert good < SC.room(now, lid)
            ok = light_short(doors, lid, ep, now) if per_film else short_of(doors, made[lid][0], lid, ep, made[lid][1], now)
            if ok is None: SC._no_room(lid, st, {}, now); continue
            n["lost" if not ok else "second" if good else "first"] += 1; st["made"].append({"ep": ep, "scene": len(st["made"]) + 1, "at": core.iso(now), **({} if ok else {"failed": "too still"})}); SC._keep(lid, st, now)
            core.store().append("Specials", [{"id": ep, "kind": "short", "ts": core.iso(now), "status": "POSTED", "yt_id": "s" + ep, "views_7d": "30"}])
    return len(made), n["first"], n["second"], n["lost"], round(G.cap_inr() - G.own_spend_inr(doors.now[0])), n["private"]


@pytest.mark.parametrize("name, movers, count", [("the machine alone", "modal", 20), ("with the next maker", "modal,clip_longcat_wide_5s", 20), ("with the next maker and room for thirty", "modal,clip_longcat_wide_5s", 30)])
def test_a_january_of_fifteen_films_and_the_shorts_the_code_makes(doors, setting, monkeypatch, tmp_path, name, movers, count):      # noqa: F811
    if movers != "modal": pytest.importorskip("whatifs.movers"); setting("MOVERS", movers)
    setting("COMIC_FILMS_MONTH", "15"); setting("SCENE_SHORTS_MONTH", str(count)); setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "2")
    films, first, second, lost, left, private = january(doors, monkeypatch, tmp_path); print(f"JANUARY {name}: films {films}, first Shorts {first}, second Shorts {second}, lost {lost}, films kept private {private}, left Rs {left}, machine USD {FM.used_usd():.1f}")
    assert films and not lost and (not private or movers == "modal" and private <= 1) and left >= 0 and second <= first <= films and first + second <= max(count, films)


@pytest.mark.parametrize("movers", ["modal", "modal,clip_longcat_wide_5s"])
def test_second_shorts_cost_january_no_film(doors, setting, monkeypatch, tmp_path, movers):      # noqa: F811
    if movers != "modal": pytest.importorskip("whatifs.movers"); setting("MOVERS", movers)
    setting("COMIC_FILMS_MONTH", "15"); setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "1"); films, first, second, _lost, left, private = january(doors, monkeypatch, tmp_path)
    print(f"JANUARY one Short a film, {movers}: films {films}, first Shorts {first}, films kept private {private}, left Rs {left}"); assert films and not second and (not private or movers == "modal" and private <= 1)


@pytest.mark.parametrize("movers, per_film", [("own", 4.3), ("modal", 2.5), ("modal,clip_longcat_wide_5s", 4.3)])      # 2 Jan 2027: our own movement, the road the films take, stands where the rented machine at 4.3 dollars stood (discarded for every film by the order of 1 January): films cost less now, money was kept there for films its dollars never moved, and no first Short was left; the fourth pair (a bought maker behind the rented machine at 2.5 dollars a film: 12 films against 13) fell with the owner's order of 1 January 2027: no film is moved by either of them any more
def test_the_month_has_as_many_long_films_with_the_second_shorts_as_without(doors, setting, monkeypatch, tmp_path, movers, per_film):      # noqa: F811
    if movers != "modal": pytest.importorskip("whatifs.movers"); setting("MOVERS", movers)
    setting("COMIC_FILMS_MONTH", "15"); setting("SCENE_SHORTS_MONTH", "30"); setting("SHORTS_BESIDE_LONG", "30"); setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "2"); out = {}; rows = {t: [dict(r) for r in core.store().rows(t)] for t in ("Specials", "Stories", "Cost_Log", FM.TAB)}
    for two in (True, False):
        for t, was in rows.items(): core.store().replace(t, [dict(r) for r in was])
        core._base["v"] = None
        with pytest.MonkeyPatch.context() as m:
            if not two: m.setattr(SC, "limit", lambda: 1)
            out[two] = january(doors, m, tmp_path, per_film=per_film)
        print(f"JANUARY light, {movers}, USD {per_film} a film, {'two Shorts' if two else 'one Short'} a film at most: films {out[two][0]}, first Shorts {out[two][1]}, second Shorts {out[two][2]}, left Rs {out[two][4]}")
    assert out[True][0] >= out[False][0] and (out[True][0] > out[False][0] or out[True][1] >= out[False][1])      # a second Short costs the month no film; where the month carries one film more (1 Jan 2027: 14 against 13), its first Shorts may be fewer


def test_the_film_the_machine_cannot_carry_is_carried_by_the_next_maker(doors, setting, monkeypatch, tmp_path):      # noqa: F811
    """The same January as test_k23_second_pass walks (red there with the machine alone: one film of nine ends with too few moving scenes and stays private), with a bought maker behind the machine."""
    pytest.importorskip("whatifs.movers"); setting("MOVERS", "modal,clip_longcat_wide_5s")
    made, lost, shorts, wasted, left = K.month_of_films(doors, monkeypatch, tmp_path, 1, 31); next_ = sum("longcat" in str(r.get("item")) for r in core.store().rows("Cost_Log"))
    print(f"JANUARY of K23 with the next maker: films {made}, lost {lost}, Shorts {shorts}, left Rs {left}, machine USD {FM.used_usd():.1f}, scenes of the next maker {next_}")
    assert made >= 9 and not lost and left >= 0 and next_
