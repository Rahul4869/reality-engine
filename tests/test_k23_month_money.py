"""JOB K23: the month's money. His named month counts up to 15,000; a pocket holds what it really used; the count of films is what the money and the machine carry."""
import datetime as dt, json, os
import pytest
from whatifs import allin as AI, comicfilm as CF, core, digests as DG, freemotion as FM, governor as G, notify as NT, outbook as OB, paintalive as PA, samplekinds as SK, sellers as SL, shorts2 as SH
from tests.test_longmoney_26dec import T, at, film, pay

JAN1, FEB1 = T("2027-01-01 06:00"), T("2027-02-01 06:00")
ON = (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SET_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("PAUSED", "FALSE"), ("USD_INR", "117.9"), ("BUDGET_ALL_IN_INR", "13500"),
      ("GITHUB_MONTH_MOST_INR", "250"), ("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("BUDGET_ALL_TAP_AT", "2026-12-20T00:00:00Z 20000"), ("SCENE_ON", "TRUE"), ("STORY_3D_ON", "FALSE"))


@pytest.fixture
def jan(setting, monkeypatch):
    for k, v in ON: setting(k, v)
    now = [JAN1]; at(monkeypatch, now); monkeypatch.setattr(NT, "send", lambda *a, **k: "id"); monkeypatch.setattr(CF, "week_most", lambda n: 3); OB.forget()
    return now

def december(inr, **row):
    core.store().append("Cost_Log", [dict({"ts": "2026-12-15T06:00:00Z", "provider": "google", "inr": inr, "basis": "logged"}, **row)]); core._base["v"] = None

def machine(usd, when=JAN1, ep="X"):
    core.store().append(FM.TAB, [{"run": f"{ep} {usd} {core.iso(when)}", "month": when.strftime("%Y-%m"), "ts": core.iso(when), "ep": ep, "state": "closed", "usd": usd}])


# ------------------------------------------------------------------ 1. his own higher month counts
@pytest.mark.parametrize("typed, cap", [("2027-01=14750", 14750), ("2027-01=14,000", 14000), ("2027-01=20000", 14750), ("2027-01=999999", 14750), ("2027-01=9260", 9260),
                                        ("", 13250), ("2027-02=14750", 13250), ("2027-01=abc", 13250)])
def test_his_named_month_counts_up_to_15000_less_github_and_not_a_rupee_more(jan, setting, typed, cap):
    setting("MONTH_CAP_OVERRIDES", typed); held = core.S("MONTH_CAP_OVERRIDES")
    assert G.cap_inr() == cap and core.S("MONTH_CAP_OVERRIDES") == held      # the program writes nothing

def test_a_private_months_github_most_comes_out_of_the_15000(jan, setting):
    setting("GITHUB_MONTH_MOST_INR", "2000"); setting("MONTH_CAP_OVERRIDES", "2027-01=14750")
    assert G.cap_inr() == 13000

def test_nothing_is_carried_into_the_next_month(jan, setting):
    setting("MONTH_CAP_OVERRIDES", "2027-01=14750"); jan[0] = FEB1
    assert G.cap_inr() == 13250 and AI.part("2027-02") == 13500

def test_every_screen_says_the_months_real_part(jan, setting):
    setting("MONTH_CAP_OVERRIDES", "2027-01=14750")
    parts = {p["id"]: p for p in AI.month_parts(JAN1)["parts"]}
    assert parts["ai"]["most"] == 14750 and parts["yours"]["most"] == 5000 and "rest" not in parts and "Rs 15,000 of your Rs 20,000" in parts["yours"]["note"]
    assert "AI and services Rs 14,750" in AI.month_sum(JAN1) and "Rs 15,000 of your" in AI.month_sum(JAN1) and "13,500" not in AI.month_sum(JAN1)
    assert "you named for January" in AI.most_line()
    from whatifs import costguard as CG
    assert CG.month_top(JAN1) == 14750 and CG.month_top(FEB1) == 13250

def test_the_tap_keeps_a_month_he_named_higher_and_still_drops_the_pushs_figure(jan):
    assert AI._overrides_after("2027-01=14750") == "2027-01=14750,2026-12=15203"
    assert AI._overrides_after("2027-01=9000") == "2026-12=15203"


# ------------------------------------------------------------------ 2. no money lies asleep
def test_a_pocket_that_bought_nothing_last_month_is_the_films(jan):
    assert (G.maint_inr(), G.earmark_left_inr(), G.org_left_inr(), G.pilot_held_inr()) == (100, 0, 0, 0)      # K38d: the overhead pocket never falls under Rs 100
    assert G.production_room_inr() == G.month_room_inr() == 13150

def test_a_pocket_keeps_what_it_really_used_last_month_and_no_more_than_its_cell(jan):
    december(35.0, role="owner_chat"); december(60.0, item="build_claude"); december(90.0, role="strategy")
    assert G.earmark_inr() == 35 and G.maint_inr() == 100 and G.production_room_inr() == 13250 - 135
    pay("", 20.0, JAN1, item="x"); core.store().append("Cost_Log", [{"ts": core.iso(JAN1), "role": "owner_chat", "inr": 30.0, "basis": "logged"}]); core._base["v"] = None
    assert G.earmark_left_inr() == 5

def test_with_the_long_films_off_the_pockets_stand_as_before(setting):
    setting("COMIC_ON", "FALSE")
    assert G.maint_inr() == 100 and G.earmark_inr() == 200

def test_january_holds_no_winners_part(jan, setting):
    from whatifs import push as PU
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31")
    assert PU.winner_left(JAN1) == 0 and G._push_winner_left() == 0

def test_the_guard_of_extras_does_not_hold_a_film_back(jan, setting):
    pay("", 0.95 * 13250, JAN1)
    ok, why = G.extras_allowed(400.0, kind="film", ref="SC1"); assert ok, why
    ok, why = G.extras_allowed(10.0, kind="extra"); assert not ok and "guard" in why
    ok, why = G.extras_allowed(700.0, kind="film", ref="SC1"); assert not ok      # the month's cap itself still holds


# ------------------------------------------------------------------ 3. the count of films is what the money and the machine carry
def january_cells(setting):
    for k, v in (("MONTH_CAP_OVERRIDES", "2027-01=14750"), ("PAINTED_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("PAINT_GREAT_CLIPS", "4"), ("FREE_MOTION_PAID_ON", "TRUE"), ("FREE_MOTION_USD_MONTH", "28"), ("FREE_MOTION_LIMIT_USD", "44"),
                 ("COMIC_FILM_MAX_INR", "1900"), ("COMIC_KEEP_INR", "760"), ("SHORT_KEEP_INR", "60")): setting(k, v)

def test_the_films_kept_for_are_the_films_the_money_carries(jan, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE"); setting("COMIC_KEEP_INR", "760"); setting("COMIC_FILM_MAX_INR", "900"); monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_inr", lambda n, shorts=0: 0.0); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True)      # 1 Jan 2027: the money bounds the count of every painted film, rented machine or not (paintalive.planned)
    # the rupees alone here
    assert G.long_kept(JAN1) == 14      # 3 a week: the money carries every one of them
    pay("", 13250 - 2300, JAN1)      # K38e: the month's reserve of Rs 300 stays free
    assert G.long_kept(JAN1) == 2 and G.long_kept(JAN1, pace=False) == 20      # 2 x 760 fit in what is left of 2300

def test_the_machines_ceiling_is_known_from_the_first_day(jan, setting):
    january_cells(setting)
    assert FM.stop_usd() == 42.5
    setting("FREE_MOTION_LIMIT_USD", "1000"); assert FM.stop_usd() > 100
    setting("FREE_MOTION_PAID_ON", "FALSE"); assert FM.stop_usd() == 28

def test_the_machines_dollars_are_spread_over_the_films_the_money_carries(jan, setting):
    january_cells(setting); n = G.long_kept(JAN1)
    assert n == 10 and PA.month_inr(n) == pytest.approx((min(42.5, n * 4.3) - 28) * 117.9 + PA.bought_inr(max(0.0, n * 4.3 - 42.5)))      # K38d: the films have the machine; the Shorts take what is left
    assert PA.share_usd(10) == pytest.approx(42.5 / 10)      # each film the same share
    machine(12.0); assert PA.month_usd_left() == (16.0, pytest.approx(30.5)) and PA.share_usd(8) == pytest.approx(30.5 / 8)

def test_a_films_stop_is_read_and_never_raised(jan, setting):
    january_cells(setting); setting("COMIC_FILM_MAX_INR", "900"); assert PA.film_stop() == 900
    setting("COMIC_FILM_MAX_INR", "5000"); assert 1400 < PA.film_stop() < 1560      # the film's own price holds it, whatever the cell says (K38: with its scene director at most and its own music)

def test_scenes_the_machine_cannot_reach_are_bought_and_none_stays_a_still(jan, setting, monkeypatch, tmp_path):
    from whatifs import setfilm as SF
    from tests.test_paintalive_30dec import _eye, _film, _took
    setting("PAINTED_ON", "TRUE"); setting("PAINT_ALIVE_ON", "TRUE"); setting("PAINT_GREAT_CLIPS", "1"); machine(27.95); bought = []
    monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    from tests.test_paintalive_30dec import _clip
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, start=None, **k: bought.append(kind) or _clip(path))
    p = {"id": "F"}; got = PA.order(p, _film(tmp_path), str(tmp_path), take=_took(tmp_path), ask=_eye())
    assert len(bought) == 5 and len(got["pics"]) + len(got["views"]) == 5 and got["great"] == 1 and p["beside_inr"] == pytest.approx(4 * PA.great_inr())

def test_what_is_left_over_buys_more_great_moments(jan, setting):
    setting("PAINT_ALIVE_ON", "TRUE"); setting("PAINT_GREAT_CLIPS", "4"); setting("COMIC_KEEP_INR", "760"); setting("COMIC_FILM_MAX_INR", "900")
    assert PA.extra_great(14) == 2 and PA.extra_great(17) == 0      # never out of a film still owed
    setting("COMIC_FILMS_MONTH", "2"); assert PA.extra_great(2) == 8      # never past the maker's own most

def test_what_is_left_over_waits_for_a_film_the_month_still_wants(jan, setting):
    """1 Jan 2027: where the month asks for more films than its money carries, what each film leaves over is the next film's; in a walked January it had bought 33 more scenes, the price of a film and a half."""
    setting("PAINT_ALIVE_ON", "TRUE"); setting("PAINT_GREAT_CLIPS", "2"); setting("COMIC_KEEP_INR", "760"); setting("COMIC_FILM_MAX_INR", "900"); setting("COMIC_FILMS_MONTH", "14")
    assert PA.extra_great(6) == 0 and PA.extra_great(14) > 0      # six are carried, fourteen wanted; all fourteen carried
    jan[0] = T("2027-01-30 06:00"); assert PA.extra_great(1) > 0      # two days are left: the week's pace makes no second film of it

def test_a_keep_holds_neither_the_machine_nor_what_was_bought_beside(jan, setting):
    for i in range(3): film(f"SC{i}", 600.0, JAN1); pay(f"SC{i}", 500.0, JAN1, provider="modal", item="rented_machine"); pay(f"SC{i}", 100.0, JAN1)
    setting("COMIC_FILM_MAX_INR", "900"); core.store().append(CF.ST.TAB, [{"ts": core.iso(JAN1), "kind": CF.PAPER, "id": "SC2", "short_id": "made", "json": json.dumps({"id": "SC2", "beside_inr": 100.0})}])
    G.keeps_write(); assert float(core.S("COMIC_KEEP_INR")) == 770      # 700 and a tenth


def test_no_film_is_begun_that_the_money_and_the_machine_cannot_carry_whole(jan, setting, monkeypatch):
    january_cells(setting); setting("COMIC_FILM_MAX_INR", "900"); monkeypatch.setattr(PA, "ready", lambda: True)
    assert CF.room(JAN1)
    machine(28.0)      # the free dollars are gone and a paid film's machine does not fit its stop of 900: it would end as stills
    assert PA.affordable() and G.long_kept(JAN1) == 0 and not CF.room(JAN1)


# ------------------------------------------------------------------ 5. one line of the weekly card
def test_the_weekly_card_says_films_made_still_to_come_and_money_left(jan, setting):
    setting("MONTH_CAP_OVERRIDES", "2027-01=14750"); setting("COMIC_KEEP_INR", "760"); setting("COMIC_FILM_MAX_INR", "900")
    for i in range(2): film(f"SC{i}", 760.0, JAN1)
    line = "Long films this month: 2 made, 14 still to come; Rs 13,230 of Rs 14,750 left for AI and services."
    assert G.month_line(JAN1) == line and line in DG.head("weekly", JAN1) and line not in DG.head("daily", JAN1)
