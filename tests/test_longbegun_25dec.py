"""WHAT IS BEGUN KEEPS ITS MONEY (25 Dec 2026): long films come first in the month's money, yet a new one never takes what a half-made Short or film still needs, and January carries twelve comic films and ten Shorts. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import core, governor as G, notify as NT, outbook as OB, setfilm as SF, setplan as SPL, shorts2 as SH, storyrun as STR, storyshort as ST

UTC = dt.timezone.utc
JAN5 = dt.datetime(2027, 1, 5, 6, tzinfo=UTC)

@pytest.fixture(autouse=True)
def tops(setting):
    """26 Dec 2026: the month's tops are now 20 and 20 (COMIC_FILMS_MONTH, SHORTS_BESIDE_LONG). These tests read how a top holds, so they plant the 12 and 10 they were written with."""
    setting("COMIC_FILMS_MONTH", "12"); setting("SHORTS_BESIDE_LONG", "10")

def at(monkeypatch, now):
    import sys
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]: monkeypatch.setattr(m, "now_utc", lambda: now[0])

def pay(ep, inr, now=JAN5):
    core.store().append("Cost_Log", [{"ts": core.iso(now), "episode_id": ep, "item": "image", "provider": "google", "inr": inr, "basis": "logged"}]); core._base["v"] = None

def out(cid, item, ep, inr, now=JAN5):
    core.store().append(OB.TAB, [{"cid": cid, "ts": core.iso(now), "episode_id": ep, "item": item, "provider": "", "inr": inr, "number": "", "state": "out", "job": "x"}])

@pytest.fixture
def road(setting, monkeypatch):
    """The story road with the long films on; production's room and a Short's price are planted, the month is far from its end."""
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("MONTH_RESERVE_INR", "0"), ("SHORT_MOTION_ON", "FALSE"), ("SET_ON", "FALSE")): setting(k, v)
    room = [1000.0]; spent = [0.0]
    monkeypatch.setattr(G, "production_room_inr", lambda: room[0] - G.month_spend()); monkeypatch.setattr(SH, "est_inr", lambda fmt, pl=None: 426.0)
    monkeypatch.setattr(OB, "NEAR_INR", 0.0); at(monkeypatch, [JAN5]); OB.forget()
    return room

def half(name="", paid=200.0, ep="SHhalf"):
    """A Short of the first list whose first try was stopped with its pictures paid."""
    st = next(x for x in ST.first_list() if not name or x["id"] == name)
    core.store().append(ST.TAB, [{"ts": core.iso(JAN5), "kind": "story", "id": st["id"], "short_id": ep, "title": st["title"], "json": "{}"}, {"ts": core.iso(JAN5), "kind": "paid", "id": f"{st['id']}|paid", "short_id": "drive:zip", "json": "{}"}])
    core.store().append("Specials", [{"id": ep, "kind": "short", "ts": core.iso(JAN5), "slate": ST.MARK + st["id"], "status": "FAILED (its makers were away)"}]); pay(ep, paid); return st


# ------------------------------------------------------------------ a film that begins
def test_a_film_needs_only_what_production_has_left(road):
    assert G.extras_allowed(1000.0, kind="film", ref="SC1") == (True, "ok")
    ok, why = G.extras_allowed(1001.0, kind="film", ref="SC1"); assert not ok and "1,001" in why, why

def test_a_short_not_begun_keeps_nothing_and_a_half_paid_one_keeps_its_rest(road):
    """426 a Short, 200 of it paid: 226 stay for it. The room is 1000 - 200 = 800, so a new film may take 574."""
    half(); assert G.extras_allowed(574.0, kind="film", ref="SC1")[0]
    ok, why = G.extras_allowed(575.0, kind="film", ref="SC1"); assert not ok and "begun" in why, why

def test_pictures_that_cost_nothing_are_no_begun_film(road):
    st = ST.first_list()[0]; core.store().append(ST.TAB, [{"ts": core.iso(JAN5), "kind": "paid", "id": f"{st['id']}|paid", "short_id": "drive:zip", "json": "{}"}])
    assert G.extras_allowed(1000.0, kind="film", ref="SC1")[0]

def test_a_made_short_keeps_nothing_more(road):
    half(); core.store().update("Specials", "id", "SHhalf", {"made": core.iso(JAN5), "status": "POSTED"}); assert G.extras_allowed(800.0, kind="film", ref="SC1")[0]

def test_what_other_jobs_hold_is_taken_off_once(road):
    """A Short in work holds its film (426) and has paid 200 of it: 226 are held, by its hold, and not a second time by its papers."""
    half(paid=0.01); out("c1", OB.FILM, "SHhalf", 426.0); pay("SHhalf", 199.99); assert G.extras_allowed(574.0, kind="film", ref="SC1")[0] and not G.extras_allowed(575.0, kind="film", ref="SC1")[0]
    out("c2", "clip", "SHother", 50.0); assert G.extras_allowed(524.0, kind="film", ref="SC1")[0] and not G.extras_allowed(525.0, kind="film", ref="SC1")[0]

@pytest.mark.parametrize("near", [0.0, 5000.0])
def test_near_the_months_end_the_same_money_is_not_taken_off_twice(road, monkeypatch, near):
    """Near its end remaining_inr takes the others' orders off by itself: the answer is the same on both sides of that line."""
    monkeypatch.setattr(OB, "NEAR_INR", near); left = [1000.0]
    monkeypatch.setattr(G, "cap_inr", lambda: 1000.0); monkeypatch.setattr(G, "own_spend_inr", lambda: 0.0); monkeypatch.setattr(G, "lowered_inr", lambda: 0.0); monkeypatch.setattr(G, "production_room_inr", lambda: G.remaining_inr())
    monkeypatch.setattr(G, "S", lambda k, t=str: 100.0 if k == "BUDGET_GUARD_PCT" else core.S(k, t)); out("c1", OB.FILM, "SHx", 300.0); OB.others_inr(again=True)
    assert G.extras_allowed(700.0, kind="film", ref="SF1")[0] and not G.extras_allowed(701.0, kind="film", ref="SF1")[0]

def test_the_film_that_asks_is_not_held_up_by_its_own_dead_job(road):
    """Its earlier job died: that job's hold is nobody's any more, an order it left out may still be billed."""
    out("c1", OB.FILM, "SF1", 450.0); out("c2", "image", "SF1", 40.0)
    assert G.extras_allowed(960.0, kind="film", ref="SF1")[0] and not G.extras_allowed(961.0, kind="film", ref="SF1")[0]
    assert not G.extras_allowed(960.0, kind="film", ref="SF2")[0]

def test_a_begun_long_film_keeps_its_rest_against_another(road, monkeypatch):
    p = {"id": "s1", "film": {"ep": "SFold", "most": 600}}; monkeypatch.setattr(SPL, "alone", lambda: p); pay("SFold", 250.0)
    assert G.extras_allowed(400.0, kind="film", ref="SFnew")[0] and not G.extras_allowed(401.0, kind="film", ref="SFnew")[0]      # 1000 - 250 paid - 350 to come
    assert G.extras_allowed(750.0, kind="film", ref="SFold")[0], "its own rest is not held against itself"

def test_what_cannot_be_read_lets_no_new_film_begin(road, monkeypatch):
    monkeypatch.setattr(G, "begun_shorts", lambda now=None: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer"))); ok, why = G.extras_allowed(10.0, kind="film", ref="SC1"); assert not ok and "not read" in why, why

def test_with_the_long_films_off_the_door_is_as_it_was(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); monkeypatch.setattr(G, "_production_kept", lambda inr: (False, "as before")); assert G.extras_allowed(1.0, kind="film", ref="SC1") == (False, "as before")

def test_the_guard_stands_above_it(road, monkeypatch):
    monkeypatch.setattr(G, "own_spend_inr", lambda: 1e9); ok, why = G.extras_allowed(1.0, kind="film", ref="SC1"); assert not ok and "guard" in why, why


# ------------------------------------------------------------------ both finish
def test_a_half_paid_short_and_a_film_both_finish(road, monkeypatch):
    """The order's own case. 700 are left, 200 of a Short are paid; twelve films are owed at 450, so a new Short is refused - the begun one goes on, and the film takes what it leaves."""
    road[0] = 900.0; st = half()
    ok, why = G.extras_allowed(450.0, kind="film", ref="SF1"); assert ok, why
    pay("SF1", 450.0); core.store().append("Specials", [{"id": "SF1", "kind": "setfilm", "format": "comic", "ts": core.iso(JAN5), "status": "POSTED"}])
    monkeypatch.setattr(ST, "goes_on", lambda now=None: st); ok, why = SH._budget_ok(426.0, JAN5); assert ok, why      # 250 left, 226 to come

def test_a_new_short_waits_for_the_owed_films_and_for_what_is_begun(road, monkeypatch):
    monkeypatch.setattr(G, "long_kept", lambda now=None, left=None: 1); road[0] = 1300.0; half()      # 1300 - 200 = 1100; 450 kept, 226 begun: 424 are free
    monkeypatch.setattr(ST, "goes_on", lambda now=None: None); assert SH._budget_ok(424.0, JAN5)[0] and not SH._budget_ok(425.0, JAN5)[0]

def test_the_story_that_goes_on_is_the_one_the_road_takes_up_next(road, setting, monkeypatch):
    assert ST.goes_on(JAN5) is None
    st = half(name=ST.first_list()[0]["id"]); assert ST.goes_on(JAN5)["id"] == st["id"]
    monkeypatch.setattr(ST, "wish", lambda now=None: {"id": "owner|1", "wish": "x", "premise": "x"}); assert ST.goes_on(JAN5) is None      # his topic goes before it

def test_the_begun_short_asks_the_month_for_its_rest_alone(road, monkeypatch):
    half(); assert STR.price_now("", False, JAN5) == pytest.approx(226.0) and STR.price_now("x", False, JAN5) == 426.0 and STR.price_now("", True, JAN5) == 426.0


# ------------------------------------------------------------------ the counts follow the make
def test_twelve_belongs_to_the_comic_films_and_two_to_the_sets(road, setting, monkeypatch):
    core.store().append("Specials", [{"id": f"SC{i}", "kind": "setfilm", "format": "comic", "ts": "2027-01-02T10:00:00Z", "status": "POSTED"} for i in range(3)] + [{"id": "SF1", "kind": "setfilm", "format": "alone", "ts": "2027-01-02T10:00:00Z", "status": "POSTED"}])
    assert G.long_videos_this_month(JAN5) == 3 and G.long_kept(JAN5) == 9
    setting("SET_FILMS_MONTH", "2"); monkeypatch.setattr(SPL, "filmed", lambda month="": 1); assert SPL.month_room(JAN5) == 1


# ------------------------------------------------------------------ January, day by day, through the real doors
def january(setting, monkeypatch, comic, most, sets=0):
    """Twelve comic films, ten Shorts and `sets` 3D films are asked for over January; every one goes through its own door before it is paid. (films, 3D films, Shorts, refusals, rupees left of the cap)"""
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("COMIC_FILM_MAX_INR", str(most)), ("BUDGET_FLOOR_INR", "13000"), ("BUDGET_CEILING_INR", "13000"), ("USD_INR", "117.9"), ("SET_ON", "FALSE")): setting(k, v)
    cards = []; monkeypatch.setattr(NT, "send", lambda kind, text="", *a, **k: cards.append(kind) or "id"); now = [dt.datetime(2027, 1, 1, 6, tzinfo=UTC)]; at(monkeypatch, now); OB.forget(); no = []; nl = n3 = ns = 0
    for d in range(1, 32):
        now[0] = dt.datetime(2027, 1, d, 6, tzinfo=UTC); pay("", 1000.0 / 31, now[0]); mk = core.iso(now[0])
        if n3 < sets and d >= 10:
            ok, why = G.extras_allowed(976.0, kind="film", ref=f"SF{d}")
            if ok: pay(f"SF{d}", 945.0, now[0]); n3 += 1; core.store().append("Specials", [{"id": f"SF{d}", "ts": mk, "kind": "setfilm", "format": "alone", "status": "POSTED"}])
            else: no.append((d, "3D", why))
        if nl < 12 and nl < d * 12 / 28:
            ok, why = G.extras_allowed(float(most), kind="film", ref=f"SC{d}")
            if ok: pay(f"SC{d}", comic, now[0]); nl += 1; core.store().append("Specials", [{"id": f"SC{d}", "ts": mk, "kind": "setfilm", "format": "comic", "status": "POSTED"}])
            else: no.append((d, "comic", why))
        if ns < G.shorts_plan(now[0]) and ns < d * 10 / 30:
            ok, why = SH._budget_ok(426.0, now[0])
            if ok: pay(f"SH{d}", 426.0, now[0]); ns += 1; core.store().append("Specials", [{"id": f"SH{d}", "ts": mk, "kind": "short", "status": "POSTED", "made": mk}])
            else: no.append((d, "short", why))
    return nl, n3, ns, no, round(G.cap_inr() - G.own_spend_inr()), cards

@pytest.mark.parametrize("comic,most,sets", [(413.0, 450, 0), (413.0, 450, 1), (450.0, 450, 0)])
def test_january_carries_twelve_films_and_ten_shorts(setting, monkeypatch, comic, most, sets):
    nl, n3, ns, no, rest, cards = january(setting, monkeypatch, comic, most, sets); print("JANUARY", comic, sets, nl, n3, ns, rest, no[:3])
    assert (nl, n3, ns) == (12, sets, 10) and not no and not cards, (no[:3], cards)
    assert rest == round(13000 - 1000 - 12 * comic - 945 * sets - 4260)
