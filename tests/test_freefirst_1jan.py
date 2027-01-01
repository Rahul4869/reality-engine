"""THE MONTH'S FREE CREDIT, THEN THE NEXT MAKER, THEN THE MACHINE'S PAID PART (1 Jan 2027, paintalive.paid_last): a cheaper bought maker in the cell MOVERS comes before the paid dollars of the film machine, and a whole film
or Short is one maker's, so that nobody sees the look jump. No key, no network, no paid call: the machine, the next maker and the judge are fakes; everybody here is invented."""
import pytest

from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_movers_1jan import BY, film      # noqa: F401 - film is a fixture
from tests.test_short_movers_1jan import short      # noqa: F401 - a fixture
from whatifs import cloud_motion as CM, freemotion as FM, governor as G, movers as MV, paintalive as PA

CHEAP, UPRIGHT, DEAR = "clip_mischief480_wide_5s", "clip_longcat480_wide_5s", "clip_longcat_wide_5s"      # a scene of the first two costs less than the machine's paid one, one of the third more
ROOM = 9.0


class Till:
    """The month's purse: free = the free dollars it has left. What the machine makes is taken from them first, the rest is paid."""
    def __init__(self, free, monkeypatch, desk):
        self.free, self.used, self.desk = free, 0.0, desk
        monkeypatch.setattr(PA, "month_usd_left", lambda: (max(0.0, self.free - self.used), 40.0 - self.used)); monkeypatch.setattr(FM, "spent_usd", lambda *a, **k: self.used)
    paid = property(lambda self: max(0.0, self.used - self.free))
    def take(self, what, jobs, ep, film=None, watch=None):
        price = CM.takes_s([{**j, "n": CM.grid(j["secs"])} for j in jobs], False) * CM.RATE
        if film is not None and self.used + price > film + 1e-9: return {}      # the machine's own door: never over what the film may use
        self.used += price; return self.desk.take(what, jobs, ep, film=film, watch=watch)


@pytest.fixture
def shop(film, monkeypatch, setting):      # noqa: F811
    """make(free dollars, MOVERS, ...) -> (paper, script, desk, till, go(had)): a film of twenty scenes."""
    def make(free, movers=f"modal,{CHEAP}", on="TRUE", **k):
        setting("FREE_MOTION_PAID_ON", on); p, s, wd, desk = film(20, movers, **k); till = Till(free, monkeypatch, desk)
        return p, s, desk, till, lambda had=None: PA.order(p, s, wd, till.take, desk.ask, room=ROOM, had=had)
    return make


def need(s): return PA._need_usd(PA.wanted(s["painted"]))


def made(desk): return [n for lot in desk.made for n in lot]


def test_a_cheaper_maker_goes_before_the_paid_part_and_a_dearer_one_after_it(setting):
    setting("USD_INR", "117"); setting("FREE_MOTION_PAID_ON", "TRUE"); setting("MOVERS", f"modal,{CHEAP}")
    assert PA.paid_last([CHEAP]) and PA.paid_last([UPRIGHT]) and not PA.paid_last([DEAR]) and not PA.paid_last([DEAR, CHEAP]) and not PA.paid_last([])      # the first of them is the one that is asked first
    setting("FREE_MOTION_PAID_ON", "FALSE"); assert not PA.paid_last([CHEAP])      # nothing is paid at the machine: as before


def test_free_credit_for_half_a_film_the_next_maker_makes_all_of_it_and_nothing_is_paid_at_the_machine(shop):
    p, s, desk, till, go = shop(.7); assert need(s) > .7; known = go()
    assert BY(known) == [CHEAP] * 20 and len(desk.sold) == 20 and not desk.made and till.paid == 0 == till.used      # one look from the first scene to the last; the free dollars stay for its Shorts
    assert p["beside_inr"] == pytest.approx(20 * PA.great_inr(CHEAP)) and known["judged"] == 20


def test_the_same_with_the_next_maker_down_the_machine_makes_it_whole_its_paid_part_with_it(shop):
    p, s, desk, till, go = shop(.7, fail="it is down"); known = go()
    assert BY(known) == ["modal"] * 20 and sorted(made(desk)) == list(range(1, 21)) and len(desk.made) == 1 and 0 < till.paid < till.used <= ROOM and known["judged"] == 20 and known["asked"] == 20      # in the same visit, in one start
    assert not p.get("beside_inr") and "alive_brake" not in p


def test_a_next_maker_whose_door_is_shut_changes_nothing(shop, monkeypatch):
    from whatifs import sellers as SL
    p, s, desk, till, go = shop(.7); monkeypatch.setattr(SL, "door", lambda k: (False, "shut")); known = go(); assert BY(known) == ["modal"] * 20 and not desk.sold and len(desk.made) == 1


def test_free_credit_for_the_whole_film_is_the_machines(shop):
    p, s, desk, till, go = shop(2.5); known = go(); assert BY(known) == ["modal"] * 20 and not desk.sold and len(desk.made) == 1 and till.paid == 0


def test_what_the_machine_was_refused_for_is_made_again_by_the_next_maker_when_only_paid_dollars_are_left(shop):
    p, s, desk, till, go = shop(0.0, no=lambda n, go: n in (2, 5)); till.free = need(s) + .05; known = go()
    assert len(desk.made) == 1 and sorted(n for n, _k, _t in desk.sold) == [2, 5] and BY(known) == [CHEAP] * 2 + ["modal"] * 18 and till.paid == 0


def test_only_what_the_next_maker_was_refused_for_goes_to_the_machine(shop):
    p, s, desk, till, go = shop(.1, bad=lambda n, kind: n in (3, 7, 15)); known = go()
    assert sorted(made(desk)) == [3, 7, 15] and len(desk.made) == 1 and BY(known) == [CHEAP] * 17 + ["modal"] * 3 and till.paid > 0 and known["judged"] >= 20


def test_what_the_next_maker_may_not_have_goes_to_the_machine(shop, monkeypatch):
    real = MV.takes; p, s, desk, till, go = shop(.1); monkeypatch.setattr(MV, "takes", lambda name, j: real(name, j) and not (name == CHEAP and desk.of.get(j["key"]) in (4, 9))); known = go()
    assert sorted(made(desk)) == [4, 9] and BY(known) == [CHEAP] * 18 + ["modal"] * 2


def test_what_one_maker_has_begun_he_ends(shop):
    p, s, desk, till, go = shop(.1); known = go(); had = {**known, "views": dict(list(known["views"].items())[:12])}; till.free = 5.0; desk.sold.clear(); p.pop("great_sold")
    known = go({k: v for k, v in had.items() if k not in ("judged", "asked", "why")}); assert BY(known) == [CHEAP] * 20 and len(desk.sold) == 8 and not desk.made      # the free credit of a new month does not change a film's look in its middle


def test_where_the_films_stop_does_not_carry_it_whole_there_is_one_change_and_it_lies_where_the_place_changes(shop):
    from whatifs import eyemend as EYE, flowplan as FP
    left = 12 * PA.great_inr(CHEAP) + FP.short_inr() + EYE.aside_inr({"id": "LOOKT", "flags": {}}) + PA.looks_inr(1, True) + PA._last_looks_inr(None) + 1.0
    p, s, desk, till, go = shop(.85, left=left)
    for k, x in enumerate(s["painted"]["shots"]): x["flow"]["place"] = f"place {k // 3}"
    known = go(); first = desk.made[0]; assert first == list(range(1, len(first) + 1)) and first and len(first) % 3 == 0 and desk.lowest >= 0      # three scenes a place: never between two of one place
    assert len(known["views"]) == 20 and not set(first) & {n for n, _k, _t in desk.sold} and till.used <= ROOM


def test_a_dearer_maker_and_the_machine_named_alone_change_nothing(shop):
    for movers in (f"modal,{DEAR}", "modal"):
        p, s, desk, till, go = shop(.7, movers); known = go(); assert BY(known) == ["modal"] * 20 and len(desk.made) == 1 and not desk.sold and till.paid > 0
    p, s, desk, till, go = shop(.7, on="FALSE"); go(); assert desk.made and made(desk)[0] == 1      # paid use is off: the machine first, as before


# ------------------------------------------------------------------ a Short, and the month's sum
def test_a_short_takes_free_dollars_only_where_they_carry_no_whole_film(short, monkeypatch, setting):      # noqa: F811
    setting("FREE_MOTION_PAID_ON", "TRUE")
    for free, by_machine in ((PA.FILM_USD - .3, True), (PA.FILM_USD + 1, False), (.1, False)):
        one, desk, go = short(movers=f"modal,{UPRIGHT}", great=0); monkeypatch.setattr(PA, "month_usd_left", lambda: (free, 20.0)); known = go(room=2.0)
        assert len(known["views"]) == 8 and (len(made(desk)), len(desk.sold)) == ((8, 0) if by_machine else (0, 8)), free


def test_the_months_sum_counts_whole_films_by_the_free_credit_and_the_others_at_the_next_makers_price(film, monkeypatch, setting):      # noqa: F811
    setting("FREE_MOTION_PAID_ON", "TRUE"); inr = 117.0
    for m, k, v in ((PA, "by_machine", lambda: True), (PA, "month_usd_left", lambda: (10.0, 21.0)), (G, "long_first", lambda: True), (G, "long_kept", lambda *a, **k: 10), (PA, "spare_usd", lambda: 0.0)): monkeypatch.setattr(m, k, v)
    film(3, "modal"); alone = PA.month_inr(10); assert alone == pytest.approx(11 * inr + PA.bought_inr(43 - 21)) and PA.short_usd() == 0.0
    film(3, f"modal,{DEAR}"); assert PA.month_inr(10) == pytest.approx(11 * inr + PA.bought_inr(43 - 21))      # a dearer maker: counted as before
    film(3, f"modal,{CHEAP}"); F, H = PA.FILM_USD, PA.SHORT_USD; assert PA.month_inr(10) == pytest.approx(PA.bought_inr(8 * F)) < 11 * inr + PA.bought_inr(43 - 21) and PA.month_inr(2) == 0
    left = 10 - 2 * F; assert PA.month_inr(10, 4) == pytest.approx(PA.bought_inr(8 * F) + max(0.0, 4 * H - left) * inr)      # it makes no upright scene: a Short past the free dollars is paid at the machine
    film(3, f"modal,{UPRIGHT}"); assert PA.month_inr(10, 4) == pytest.approx(PA.bought_inr(8 * F + max(0.0, 4 * H - left)))
    monkeypatch.setattr(PA, "month_usd_left", lambda: (2.0, 13.0)); assert PA.short_usd() >= 2.0      # they carry no whole film: the Shorts have them
