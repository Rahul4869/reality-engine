"""1 Jan 2027: THE LONG FILM FIRST. A film is counted, begun and paid by its own price alone; its Short, the first one too, comes from what no long film can use. Questions of JOB K63 (31 Dec 2026) asked of today's code. See docs/CURRENT/SYSTEM.md."""
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, flowplan as FP, governor as G, movers as MV, notify as NT, paintalive as PA, samplekinds as SK, scenecut as SC, sellers as SL, shorts2 as SH
from tests.test_k23_month_money import FEB1, JAN1, jan, january_cells, pay      # jan is a fixture
from tests.test_longmoney_26dec import film

CHEAP = ("clip_mischief480_wide_5s", "clip_longcat480_wide_5s")


@pytest.fixture
def month(jan, setting, monkeypatch):
    """The start day's cells: two bought scenes a film, a stop of Rs 1,500, 42.5 dollars of the machine, 28 of them free, three films a week."""
    january_cells(setting); setting("COMIC_KEEP_INR", ""); setting("COMIC_FILM_MAX_INR", "1500"); setting("PAINT_GREAT_CLIPS", "2"); setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "2"); setting("MOVERS", "modal")
    monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); return jan


def ours(monkeypatch, yes=True):
    """Our own movement carries the phone's upright paintings (or it is there and does not)."""
    monkeypatch.setattr(PA, "free_up", lambda lid, shots=None: yes, raising=False); monkeypatch.setattr(MV, "own_up", lambda: yes, raising=False)


def plan(jan, when):
    jan[0] = when; return CG.month_counted(now=when)


def left(inr): pay("", G.production_room_inr() - core.S("MONTH_RESERVE_INR", float) - inr, JAN1)


@pytest.mark.parametrize("when", [JAN1, FEB1])
def test_both_months_carry_nine_films_and_with_our_own_movement_a_short_for_each(month, monkeypatch, when):
    m = plan(month, when); films = m["n_long"]; print(when.month, films, m["n_short"], m["left_inr"], m["held"])
    assert films >= 9 and 0 < m["n_short"] and m["left_inr"] >= 0 and [h[0] for h in m["held"]] == [films + 1, films + 2, films + 3] and (m["held"][0][1] > 0 or not m["held"][0][3])
    ours(monkeypatch); m = plan(month, when); assert m["n_long"] == films and m["n_short"] >= films and m["left_inr"] >= 0


def test_no_short_ever_lowers_the_number_of_films(month, setting, monkeypatch):
    def films(): return G.films_carried(JAN1, 14)
    bare = {}
    for spent in (0.0, 3000.0, 6000.0):
        pay("", 3000.0, JAN1) if spent else None; setting("SHORTS_TRACK_ON", "FALSE"); n = films(); setting("SHORTS_TRACK_ON", "TRUE"); bare[spent] = n
        for k in ("0", "1", "2"): setting("SCENE_SHORTS", k); assert films() == n, (spent, k)
        ours(monkeypatch); assert films() == n; ours(monkeypatch, False)
    assert bare[0.0] > bare[3000.0] > bare[6000.0] > 0


def test_a_film_that_fits_to_the_rupee_is_counted_though_its_short_has_nothing(month, monkeypatch):
    monkeypatch.setattr(PA, "month_inr", lambda n, shorts=0: 0.0); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True); left(5 * G.long_price() + 1.0)
    assert G.long_kept(JAN1) == 5 and G.shorts_carried(JAN1, 5, 1.0)[0] == 0


def test_a_cheap_second_maker_gives_more_films_not_more_money_left(month, setting):
    alone = G.long_kept(JAN1)
    for name in CHEAP: setting("MOVERS", f"modal,{name}"); assert G.long_kept(JAN1) > alone, name


def test_the_shorts_move_only_by_what_no_film_needs(month, monkeypatch):
    usd = lambda over: monkeypatch.setattr(PA, "month_usd_left", lambda: (28.0, 9 * PA.FILM_USD + over)); rate = core.S("USD_INR", float); monkeypatch.setattr(G, "long_kept", lambda now=None, **k: 9)
    for over, shorts in ((0.0, 0), (0.5, 0), (2.0, 2), (9 * PA.SHORT_USD, 9)):
        usd(over); k, own, machine = G.shorts_carried(JAN1, 9, 1e5); assert (k, own) == (shorts, pytest.approx(shorts * G.film_short_inr())) and machine == pytest.approx(shorts * PA.SHORT_USD * rate, abs=.02) and PA.spare_usd() == pytest.approx(over)
    usd(2.0); ours(monkeypatch); k, own, machine = G.shorts_carried(JAN1, 9, 1e5); assert k == 9 and own == pytest.approx(9 * G.film_short_inr()) and machine == pytest.approx(2 * PA.SHORT_USD * rate, abs=.02)      # the first ones all; no second one while a first one does not move by the machine
    assert G.shorts_carried(JAN1, 9, 9 * G.film_short_inr())[::2] == (9, 0.0)      # no rupee for the machine: each Short still has its own few
    ours(monkeypatch, False); assert G.unit_shorts(9, JAN1) == 0 and G.shorts_carried(JAN1, 9, 1e5)[0] == 2


@pytest.mark.parametrize("which", ["a film's first Short", "its second"])
def test_a_short_is_refused_where_a_film_still_to_come_would_lose_its_money_by_one_rupee(month, monkeypatch, which):
    monkeypatch.setattr(G, "begun_next", lambda now=None: None); monkeypatch.setattr(G, "short_held", lambda now=None: ""); monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: 3)
    need = G.long_keep_inr(3); asks = G.film_short_inr() + (FP.short_inr() if which == "its second" else 0.0); monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: need + asks)
    assert SH._budget_ok(asks, JAN1)[0] and not SH._budget_ok(asks + 1.0, JAN1)[0]


def test_a_month_day_by_day_no_film_is_refused_for_a_short(month, monkeypatch):
    """Every Short, first or second, that its own door lets through is paid at once; the films still come, each at its whole price."""
    price = G.long_price(); monkeypatch.setattr(G, "long_price", lambda margin=False: price); monkeypatch.setattr(PA, "month_inr", lambda n, shorts=0: 0.0); monkeypatch.setattr(PA, "stop_holds", lambda n, p: True); planned = G.long_kept(JAN1); made = shorts = 0
    for d in range(31):
        now = month[0] = JAN1.replace(day=d + 1)
        if made < planned and d % 3 == 0:
            ok, why = G.extras_allowed(price, kind="film", ref=f"SCF{made}"); assert ok, (d, made, why); film(f"SCF{made}", price, now); made += 1
        for inr in (G.film_short_inr(), G.film_short_inr() + FP.short_inr()):
            if SH._budget_ok(inr, now)[0]: pay(f"SH{d}", inr, now); shorts += 1
    assert made == planned >= 9 and shorts


def test_a_short_that_waits_says_so_once_and_is_not_given_up(month, monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append((kind, text, k))); SC._waits("SCF1", "SH1", {"title": "A film"})
    assert sent[0][0] == "slot_skipped" and "waits" in sent[0][1] and "A film" in sent[0][1] and sent[0][2]["dedupe_key"] == "shortwaits|SH1"


def test_a_shorts_paintings_are_counted_once_until_the_first_one_tells_its_own_price(month, setting, monkeypatch):
    setting("SHORT_KEEP_INR", "60"); assert G.film_short_inr() == G.SHORT_ASKS_INR < 10      # its paintings stand in the film's price
    monkeypatch.setattr(G, "redrawn_shorts", lambda: [{"id": "S1"}]); assert G.film_short_inr() == 60


def test_the_plan_counts_a_look_at_clips_as_it_is_billed_and_the_money_doors_at_its_most(month):
    """30 Dec 2026, the first painted film: five such looks wrote 4,956 tokens in the mean; the plan counted 10,000 for each."""
    from whatifs import models as M, realprice as RP
    out = float(M._gem_prices(M.VISION_ROLES[0], M.model(M.VISION_ROLES[0]))[1]) / 1e6 * core.S("USD_INR", float); most, plan = PA.looks_inr(3, True), PA.looks_inr(3, True, True)
    assert plan == pytest.approx(most - 6 * (10000 - PA.LOOK_OUT_TOK) * out) and plan >= 6 * 4956 * out and FP.short_inr() - FP.short_inr(True) == pytest.approx((most - plan) / 3)
    usual = FP.usual_inr(); lot = plan / 3
    def bill(film, *inr):
        for x in inr: core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": film, "item": "gemini_flash", "provider": "google", "inr": x, "role": "alive:vision", "basis": "measured"}])
        RP.CACHE.clear()
    bill("F1", 4.0, 5.0); bill("F2", 6.0, 90.0); assert PA.looks_inr(3, True, True) == plan      # two films tell nothing yet
    bill("F3", 5.5); assert PA.looks_inr(3, True, True) == pytest.approx(3 * 2 * 5.5) and PA.looks_inr(3, True) == most      # the middle of 4, 5, 5.5, 6, 90
    assert usual - FP.usual_inr() == pytest.approx(4 * (lot - 11.0), abs=0.03); bill("F4", 99.0, 99.0, 99.0, 99.0, 99.0); assert PA.looks_inr(3, True, True) == most      # never more than its door keeps


def test_a_proven_google_credit_is_room_for_films_from_that_day_on_and_only_in_its_month(month, setting):
    bare = [G.film_lacks(JAN1, 14)(n)[0] for n in range(1, 15)]; films = G.films_carried(JAN1, 14); setting("GOOGLE_CREDIT_MONTH_INR", "924")
    for proven in ("", core.iso(FEB1)): setting("GOOGLE_CREDIT_PROVEN_AT", proven); assert [G.film_lacks(JAN1, 14)(n)[0] for n in range(1, 15)] == bare and G.google_room_inr(JAN1, 9) == 0      # asked for, or proven in another month: nothing
    setting("GOOGLE_CREDIT_PROVEN_AT", core.iso(JAN1)); one = G._long_google(); assert 40 < one < G.long_price() / 2
    for n in range(1, 15): assert G.film_lacks(JAN1, 14)(n)[0] == pytest.approx(bare[n - 1] - min(924.0, n * one), abs=.05)      # never more than Google's own bill for these films
    assert G.films_carried(JAN1, 14) >= films; m = plan(month, JAN1); line = next(x for x in m["lines"] if x["key"] == "google_credit")
    assert line["usual_inr"] == pytest.approx(-G.google_room_inr(JAN1, m["n_long"])) and m["left_inr"] >= 0
    lacks = G.film_lacks(JAN1, 14)(films + 1); setting("GOOGLE_CREDIT_PAUSED", core.iso(JAN1)); assert G.film_lacks(JAN1, 14)(films + 1)[0] > lacks[0] and G.google_room_inr(JAN1, 9) == 0      # Google holds it back: gone at once


def test_what_the_google_credit_has_paid_already_is_not_counted_twice(month, setting, monkeypatch):
    from whatifs.org import finance as FIN
    setting("GOOGLE_CREDIT_MONTH_INR", "924"); setting("GOOGLE_CREDIT_PROVEN_AT", core.iso(JAN1)); whole = G.google_room_inr(JAN1, 14)
    monkeypatch.setattr(FIN, "google_cover", lambda now=None: 800.0); assert G.google_room_inr(JAN1, 14) == pytest.approx(min(124.0, whole)) and G.google_room_inr(JAN1, 0) == 0


def test_a_great_scene_google_does_not_make_is_none_of_its_bill(month, setting):
    setting("GREAT_MOVERS", "google"); ours = G._long_google(); setting("GREAT_MOVERS", "clip_mischief2_wide_5s"); assert 0 < G._long_google() < ours - 50
