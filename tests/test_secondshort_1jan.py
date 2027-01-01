"""A film's second Short is made three days after the film wherever it is paid for without touching a long film still owed (scenecut.carried); where it is not, there is none. Everybody here is invented; no key, no network."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, core, freemotion as FM, governor as G, outbook as OB, paintalive as PA, scenecut as SC
from tests.test_k23_month_money import jan, january_cells, machine, pay      # noqa: F401 (jan is a fixture)
from tests.test_longmoney_26dec import T

LID, D = "SC20270106000001", dt.timedelta(days=1)


def public(lid, at, views="40", shorts=("SHa",)):
    core.store().append("Specials", [{"ts": core.iso(at), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if", "yt_id": "vid" + lid[-8:], "status": "POSTED", "views_7d": views},
                                     *({"ts": core.iso(at + D), "id": ep, "kind": "short", "yt_id": "vs" + ep, "views_7d": "30", "status": "POSTED"} for ep in shorts)])
    SC._keep(lid, {"made": [{"ep": ep, "scene": k + 2, "at": core.iso(at + D)} for k, ep in enumerate(shorts)], "now": None, "no": ""}, at)


@pytest.fixture
def late(jan, setting, monkeypatch):      # noqa: F811
    """10 January: a film four days public with 40 views and its first Short; the month's machine is used up by films, other makers stand ready and the rupees of every film still owed are there."""
    january_cells(setting); setting("SCENE_ON", "TRUE"); setting("COMIC_FILMS_MONTH", "9"); jan[0] = T("2027-01-10 06:00"); public(LID, jan[0] - 4 * D); machine(44.0)
    monkeypatch.setattr(SC, "NEXT_NEAR", 99.0, raising=False)      # the next long film is always within reach here
    monkeypatch.setattr(PA, "month_inr", lambda n: 100.0 * n); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True); monkeypatch.setattr(SC, "phone_inr", lambda: 110.0, raising=False); beside = {"on": True}
    monkeypatch.setattr(PA, "phone_beside", lambda lid: beside["on"], raising=False); return type("W", (), {"now": jan, "beside": beside})()


def test_a_film_nobody_watches_gets_its_second_short_on_the_third_day_where_it_is_paid_for(late):
    now = late.now[0]; assert G.long_kept(now) == 8 and SC.room(now) == 1      # the machine alone carries none
    assert SC.due(now) == LID and SC.room(now, LID) == SC.limit() == 3      # three a film since 1 Jan 2027
    assert SC.due(now - 1.1 * D) == ""      # the third day is waited for


def test_the_month_s_count_and_the_switches_still_hold_it(late, setting, monkeypatch):
    from whatifs import monday as MON
    now = late.now[0]; setting("SCENE_SHORTS_MONTH", "1"); assert SC.due(now) == ""
    setting("SCENE_SHORTS_MONTH", "20"); assert SC.due(now) == LID; monkeypatch.setattr(CF, "week_most", lambda n: 5); setting("COMIC_WEEK_FIRST", "3"); setting("COMIC_WEEK_THEN", "5"); assert SC.due(now) == ""
    monkeypatch.setattr(CF, "week_most", lambda n: 3); monkeypatch.setattr(MON, "second_ok", lambda: False); assert SC.due(now) == ""


def test_with_the_machine_named_alone_there_is_none(late):
    now = late.now[0]; late.beside["on"] = False
    for views in ("40", "1600"): core.store().update("Specials", "id", LID, {"views_7d": views}); assert SC.room(now, LID) == 1 and SC.due(now) == "" and not SC.carried(LID, now)


def test_without_the_money_there_is_none_and_the_next_long_film_is_made(late):
    now = late.now[0]; n = G.long_kept(now); spare = G.film_room_inr(now=now) - G.long_keep_inr(n); pay("OTHER", spare - 200.0, now); OB.forget()
    assert not SC.carried(LID, now) and SC.due(now) == "" and CF.room(now)


def test_its_own_films_stop_holds_it(late):
    now = late.now[0]; pay(LID, SC._film_stop(LID) - 120.0, now); OB.forget(); assert not SC.carried(LID, now)


def test_no_second_short_ever_takes_a_film_from_the_month(late):
    """Whatever the month has left: where one is carried, its rupees can be spent and as many films are still paid for; what is over in a month that wants more films than its money carries waits for a film, until none can be paid."""
    from whatifs import flowplan as FP
    now = late.now[0]; seen = set(); last = set(); cost = FP.short_inr() + 110.0 + G.film_short_inr()
    for k in range(90):      # Rs 200 a step to the month's very end: 60 of them left two films' money of the 14,750, and "none can be paid" was never reached
        n, yes = G.long_kept(now), SC.carried(LID, now); seen.add(yes)
        if yes: pay("TRY", cost, now); OB.forget(); assert G.long_kept(now) == n, k; pay("TRY", -cost, now); OB.forget()
        assert not (yes and 0 < n < 8), (k, n)
        if n == 0: last.add(yes)
        pay("OTHER", 200.0, now); OB.forget()
    assert seen == last == {True, False}


def test_the_first_short_of_every_film_made_keeps_its_room_before_a_second_one(late, monkeypatch):
    """A film that is out and has no Short yet: the machine's dollars for the films to come, their first Shorts and one more are not enough, its own first Short stands in between."""
    now = late.now[0]; late.beside["on"] = False; other = "SC20270107000001"; public(other, now - 2 * D, shorts=()); n = G.long_kept(now); left = [0.0]; monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, left[0]))
    whole = n * PA.FILM_USD + (n + 1) * PA.SHORT_USD; left[0] = whole + .01; assert n and SC._first_owed(now) == 1 and not SC.carried(LID, now) and SC.due(now) == other
    left[0] = whole + PA.SHORT_USD + .01; assert SC.carried(LID, now)
    left[0] = whole + .01; SC._keep(other, {"made": [{"ep": "SHb", "scene": 2, "at": core.iso(now)}], "now": None, "no": ""}, now); assert SC._first_owed(now) == 0 and SC.carried(LID, now)
    left[0] = whole - .01; assert not SC.carried(LID, now)


def test_a_hit_s_next_scene_is_carried_the_same_way(late, monkeypatch):
    now = late.now[0]; monkeypatch.setattr(SC, "follow_order", lambda now=None, lid="": {"video_key": "SHa"}); monkeypatch.setattr(SC, "scene_of", lambda row: LID); assert SC.follow_due(now) == LID
    late.beside["on"] = False; assert SC.follow_due(now) == ""


def test_what_cannot_be_read_is_a_no(late, monkeypatch):
    monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: (_ for _ in ()).throw(OSError("away"))); assert not SC.carried(LID, late.now[0]) and SC.due(late.now[0]) == ""


def test_a_short_that_finds_no_room_steps_back_and_is_not_lost(late, monkeypatch):
    """It was asked first at every job and left out after WAIT_D days, and after two such losses its film got none."""
    from whatifs import publicdoor as DOOR, publish as PUB
    now = late.now[0]; other = "SC20270107000001"; public(other, now - 2 * D, shorts=()); begun = {"ep": "SHx", "scene": 5, "scenes": [5], "tries": 0, "since": core.iso(now - 2.9 * D), "about": {}, "alive_asked": True}
    SC._keep(LID, {"made": [], "now": begun, "no": ""}, now); assert SC.due(now) == LID
    monkeypatch.setattr(PUB, "yt_status", lambda v: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (False, "no money for it")); kept = {"script": 1, "voice": 1}
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: kept); monkeypatch.setattr(SC, "_load", lambda p: {}); assert SC.run(LID, now)["skipped"] == "no room"
    assert SC.due(now) == other and SC.due(now + dt.timedelta(hours=7)) == LID      # the other film's first Short meanwhile, then this one again
    for d in range(1, 9): assert SC.run(LID, now + d * D)["skipped"] == "no room"
    assert SC._state(LID)["now"]["ep"] == "SHx" and not SC._state(LID)["made"]


def test_a_short_is_made_while_the_long_film_waits_for_github_s_minutes(late, setting, monkeypatch):
    from whatifs import builds as BLD, machine_time as MT, manage as MG, setfilm as SF
    now = late.now[0]; sent = []; done = []; setting("COMIC_ON", "TRUE"); setting("SET_LAST_DISPATCH", ""); setting("PAUSED", "FALSE"); monkeypatch.setattr(BLD, "his_key_expired", lambda: False); monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: sent.append(a) or True)
    monkeypatch.setattr(CF, "due", lambda *a, **k: "film"); monkeypatch.setattr(MT, "_private", lambda: True); monkeypatch.setattr(MT, "held", lambda *a: None); room = {"ok": False}; monkeypatch.setattr(MT, "room", lambda kind, now=None: (room["ok"], "few minutes are left"))
    monkeypatch.setattr(CF, "run", lambda *a, **k: done.append("film") or {"ok": True}); monkeypatch.setattr(SC, "run", lambda lid, now=None: done.append(lid) or {"ok": True}); monkeypatch.setattr("whatifs.baitclip.due", lambda now=None: False)
    assert SF.start(now) and len(sent) == 1; SF.run(now); assert done == [LID]
    monkeypatch.setattr(SC, "due", lambda *a, **k: ""); setting("SET_LAST_DISPATCH", ""); assert not SF.start(now) and len(sent) == 1      # no Short is due: nothing starts, as before
    room["ok"] = True; assert SF.start(now); SF.run(now); assert done == [LID, "film"]


def test_what_is_left_over_waits_for_a_film_and_is_second_shorts_once_none_can_be_paid(late, monkeypatch):
    now = late.now[0]; kept = {"n": 3}; monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: kept["n"] if pace else 5); monkeypatch.setattr(G, "_pace_left", lambda now, left: 9)
    assert not SC.carried(LID, now)      # money for three while the month wants five
    kept["n"] = 0; assert SC.carried(LID, now)      # not one more can be paid, and rupees are over
    kept["n"] = 5; assert SC.carried(LID, now)      # every one it wants


def test_our_own_movement_is_asked_with_the_shots_of_the_chosen_scene_and_only_a_plain_yes_counts(monkeypatch):
    """A stand-in for paintalive.free_up(lid, shots). None, a no, another answer or a fault in it: no."""
    from whatifs import paintcut as PC
    script = {"painted": {"shots": [{"n": k} for k in range(6)]}}; p = {"t0": 10.0, "t1": 30.0}; asked = []; monkeypatch.setattr(SC, "times", lambda voice: {}); monkeypatch.setattr(PC, "slice_for_window", lambda shots, a, b: (2, 4) if (a, b) == (10.0, 30.0) else (0, 6))
    monkeypatch.delattr(PA, "free_up", raising=False); assert not SC._free_up(LID, script, {}, p)
    for said in (False, None, "yes", True): monkeypatch.setattr(PA, "free_up", lambda lid, shots, said=said: asked.append((lid, [x["n"] for x in shots])) or said, raising=False); assert SC._free_up(LID, script, {}, p) is (said is True)
    assert asked == [(LID, [2, 3])] * 4; monkeypatch.setattr(PA, "free_up", lambda *a: 1 / 0, raising=False); assert not SC._free_up(LID, script, {}, p) and not SC._free_up(LID, {}, {}, p)


@pytest.mark.parametrize("had", [1, 2], ids=["its second", "its third"])
def test_with_our_own_movement_a_further_short_never_takes_a_film_from_the_month(late, setting, monkeypatch, had):
    """The row of our own movement beside the rented machine's: no dollar and no bought maker is asked, only the few rupees a Short of its film's own paintings books, and they must be over once every film still to come is whole."""
    setting("MOVERS", "own"); setting("SCENE_SHORTS", "3"); late.beside["on"] = False; monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0)); monkeypatch.setattr(PA, "month_inr", lambda n: 0.0)
    now = late.now[0] + 2 * D; late.now[0] = now; SC._keep(LID, {"made": [{"ep": f"SH{k}", "scene": k + 2, "at": core.iso(now)} for k in range(had)], "now": None, "no": ""}, now); seen = set()
    assert PA.own_only() and SC.carried(LID, now) and SC.due(now) == LID
    for k in range(56):      # to the month's very end: 48 steps left Rs 221 of the room, where one Short of its film's own paintings is still paid for
        n, yes = G.long_kept(now), SC.carried(LID, now); seen.add(yes)
        if yes: pay("TRY", G.SHORT_ASKS_INR, now); OB.forget(); assert G.long_kept(now) == n, k; pay("TRY", -G.SHORT_ASKS_INR, now); OB.forget()
        else: assert SC.due(now) == "", k
        pay("OTHER", 307.0, now); OB.forget()
    assert seen == {True, False}
