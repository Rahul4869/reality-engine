"""1 Jan 2027: a long film and the Shorts cut from it are counted as ONE: a film stands in the month's plan only where its own Shorts fit with it, and what a Short costs is counted once. See docs/CURRENT/SYSTEM.md."""
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, flowplan as FP, governor as G, paintalive as PA
from tests.test_k23_month_money import JAN1, jan, january_cells, pay      # jan is a fixture


@pytest.fixture
def month(jan, setting, monkeypatch):
    """January at the code's own price of a painted, moving film and a stop that holds a second Short; the machine's dollars are many, so the count follows the rupees alone."""
    january_cells(setting); setting("COMIC_KEEP_INR", ""); setting("COMIC_FILM_MAX_INR", "1900"); setting("SCENE_SHORTS", "2"); monkeypatch.setattr(CF, "week_most", lambda now: 7)
    monkeypatch.setattr(PA, "month_usd_left", lambda: (500.0, 500.0)); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True)
    return jan


def left(inr): pay("", G.production_room_inr() - core.S("MONTH_RESERVE_INR", float) - inr, JAN1)


def test_a_film_counts_only_with_its_two_shorts(month):
    one = G.long_price() + 2 * G.film_short_inr() + FP.short_inr(True); assert G.unit_shorts(5, JAN1) == 2
    left(5 * one - 5.0); assert G.films_carried(JAN1, 9) == 4      # five would fit without the second Shorts
    assert 5 * G.long_price() < 5 * one - 5.0


def test_the_films_own_shorts_stand_in_the_count_of_shorts(month):
    k, own, machine = G.shorts_carried(JAN1, 4, 100000.0); assert k >= 8 and machine == 0.0
    k, own, _m = G.shorts_carried(JAN1, 4, G.units_inr(4, JAN1)); assert k == 8 and own == pytest.approx(G.units_inr(4, JAN1), abs=0.05)


def test_where_the_stop_holds_no_second_short_the_film_brings_one(month, setting):
    setting("COMIC_FILM_MAX_INR", str(round(G.long_price() + 5))); assert G.unit_shorts(3, JAN1) == 1 and G.units_inr(3, JAN1) == pytest.approx(3 * G.film_short_inr(), abs=0.05)
    setting("SCENE_SHORTS", "0"); assert G.unit_shorts(3, JAN1) == 0


def test_the_months_shorts_are_never_more_than_their_own_top(month, setting):
    setting("SHORTS_BESIDE_LONG", "10"); assert G.unit_shorts(5, JAN1) == 2 and G.unit_shorts(6, JAN1) == 1 and G.unit_shorts(11, JAN1) == 0


def test_their_machine_is_counted_past_the_free_dollars(month, monkeypatch):
    film, short = PA._n("FILM_USD"), PA._n("SHORT_USD"); monkeypatch.setattr(PA, "month_usd_left", lambda: (4 * film, 500.0)); rate = core.S("USD_INR", float)
    assert PA.month_inr(4) == 0.0 and PA.month_inr(4, 8) == pytest.approx(8 * short * rate, abs=0.01)
    assert G.shorts_carried(JAN1, 4, 100000.0)[2] >= 8 * short * rate - 0.01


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


def test_the_months_page_never_shows_films_without_their_shorts(month):
    plan = CG.month_counted(now=JAN1); u = G.unit_shorts(plan["n_long"], JAN1)
    assert plan["n_long"] > 0 and plan["n_short"] >= plan["n_long"] * u and u >= 1 and plan["left_inr"] >= 0


def test_a_films_shorts_keep_their_part_of_the_machine_while_films_are_still_to_come(month, monkeypatch):
    film, short = PA._n("FILM_USD"), PA._n("SHORT_USD"); monkeypatch.setattr(G, "long_kept", lambda now=None, **k: 8)
    for left_ in (40.0, 20.0, 8.0):
        monkeypatch.setattr(PA, "month_usd_left", lambda: (left_, left_)); assert PA.spare_usd() == pytest.approx(left_ * 2 * short / (film + 2 * short)) and PA.spare_usd() >= short
