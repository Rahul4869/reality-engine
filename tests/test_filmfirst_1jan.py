"""The month's own order (1 January 2027): the next long film, then its first Short, then the month's last small jobs, and only what is left after them is a second Short (scenecut.carried), by whichever way it is asked for. Everybody here is invented; no key, no network."""
import datetime as dt
import pytest
from whatifs import core, costguard as CG, governor as G, outbook as OB, paintalive as PA, scenecut as SC
from tests.test_k23_month_money import jan, pay      # noqa: F401 (jan is a fixture)
from tests.test_longmoney_26dec import T
from tests.test_secondshort_1jan import D, LID, late, public      # noqa: F401 (late is a fixture)


def wants(monkeypatch, n, all_=5): monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: n if pace else all_); monkeypatch.setattr(G, "_pace_left", lambda now, left: 9)


@pytest.mark.parametrize("film,first", [("40", "30"), ("9000", "30"), ("40", "9000")], ids=["a second maker stands ready", "strangers watch the film", "its first Short runs"])
def test_no_way_to_a_second_short_goes_round_the_next_film(late, monkeypatch, film, first):      # noqa: F811
    """With a second maker ready the older way opened after three days for every film, and asked nobody: a pretend February ended with ten films and ten second Shorts where eleven films were paid for."""
    now = late.now[0]; monkeypatch.setattr(SC, "room", lambda now, lid="": 2); monkeypatch.setattr(SC, "_shared_machine", lambda: False, raising=False)
    core.store().update("Specials", "id", LID, {"views_7d": film}); core.store().update("Specials", "id", "SHa", {"views_7d": first})
    wants(monkeypatch, 3); assert SC.due(now) == ""      # the month wants five films and its money carries three
    wants(monkeypatch, 5); assert SC.due(now) == LID


def test_a_film_that_is_watched_has_its_second_short_before_the_third_day_where_it_is_paid_for(late, monkeypatch):      # noqa: F811
    now = late.now[0] - 1.1 * D; assert SC.due(now) == ""; core.store().update("Specials", "id", "SHa", {"views_7d": "1600"}); assert SC.due(now) == LID


def over(now): return G.film_room_inr(now=now) - G.long_keep_inr(G.long_kept(now))


def edge(now, lid=LID):
    """The rupees at which a second Short is just carried: the month is spent down to it."""
    for _ in range(400):
        if not SC.carried(lid, now): return over(now)
        pay("OTHER", 5.0, now); OB.forget()
    raise AssertionError("it is carried whatever is left")


def test_the_first_shorts_still_to_come_go_before_a_second_one(late, monkeypatch):      # noqa: F811
    from whatifs import flowplan as FP
    now = late.now[0]; wants(monkeypatch, 5); pay("OTHER", over(now) - 900.0, now); OB.forget(); left = edge(now); pay("OTHER", -20.0, now); OB.forget(); assert SC.carried(LID, now)
    public("SC20270108000001", now - 2 * D, shorts=()); assert not SC.carried(LID, now)      # that film is public and has no Short yet
    pay("OTHER", -(FP.short_inr() + G.film_short_inr() + 110.0), now); OB.forget(); assert SC.carried(LID, now) and left > 0
    SC._keep("SC20270108000001", {"made": [], "now": None, "no": "nothing to cut"}, now); pay("OTHER", FP.short_inr() + G.film_short_inr() + 100.0, now); OB.forget(); assert SC.carried(LID, now)      # a film that gives none keeps nothing


def test_the_months_last_small_jobs_are_kept_before_a_second_short(late, monkeypatch):      # noqa: F811
    """A pretend February gave its last rupees to second Shorts and lacked Rs 23 for the small jobs of its last days."""
    now = late.now[0]; wants(monkeypatch, 5); pay("OTHER", over(now) - 900.0, now); OB.forget(); need = CG.small_left_inr(now); assert need > 50
    with_ = edge(now); monkeypatch.setattr(CG, "small_left_inr", lambda now=None: 0.0); assert SC.carried(LID, now) and edge(now) == pytest.approx(with_ - need, abs=5.1)


def test_the_small_jobs_shrink_with_the_days_and_count_nothing_twice(late, monkeypatch):      # noqa: F811
    monkeypatch.setattr(G, "org_left_inr", lambda: 0.0); first, mid, last = (CG.small_left_inr(T(f"2027-01-{d:02d} 06:00")) for d in (1, 16, 31))
    lines = {x["key"]: x["usual_inr"] for x in CG.month_lines(0, 0, late.now[0])}; assert first == pytest.approx(sum(lines.get(k, 0) for k in CG.SMALL), abs=.1) and mid == pytest.approx(first * 16 / 31, abs=.1) and last == pytest.approx(first / 31, abs=.1)
    monkeypatch.setattr(G, "org_left_inr", lambda: 1e6); assert CG.small_left_inr(late.now[0]) == 0.0


def test_while_a_film_is_in_the_making_its_money_back_is_waited_for(late, monkeypatch):      # noqa: F811
    """A film holds its whole price until it is done and gives back what it did not take: that may be the month's next film."""
    from whatifs import comicfilm as CF
    now = late.now[0]; wants(monkeypatch, 0); assert SC.carried(LID, now); monkeypatch.setattr(CF, "current", lambda: {"id": "SC20270109000001"}); assert not SC.carried(LID, now)
    wants(monkeypatch, 0, 0); assert SC.carried(LID, now)      # the month wants no further film


def test_a_hit_s_next_scene_and_a_running_film_s_further_short_ask_the_same(late, monkeypatch):      # noqa: F811
    from whatifs import breakout as BO, follow7 as F7
    now = late.now[0]; monkeypatch.setattr(SC, "_machine_short", lambda now, more=0: False); monkeypatch.setattr(SC, "_special", lambda key: {"id": key}); monkeypatch.setattr(SC, "scene_of", lambda row: LID)
    with monkeypatch.context() as m:
        m.setattr(SC, "follow_order", lambda now=None, lid="": {"video_key": "SHa"})
        wants(m, 3); assert SC.follow_due(now) == "" and not BO._has_place("SHa", now)
        wants(m, 5); assert SC.follow_due(now) == LID and BO._has_place("SHa", now)
    monkeypatch.setattr(SC, "room", lambda now, lid="": 1); monkeypatch.setattr(F7, "extra", lambda lid: 1); monkeypatch.setattr(F7, "public", lambda vid: True)
    wants(monkeypatch, 3); assert SC.due(now) == ""
    wants(monkeypatch, 5); assert SC.due(now) == LID
