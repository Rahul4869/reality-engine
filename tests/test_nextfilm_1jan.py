"""Before every further Short of a film one question: is the month's next long film paid for, its movement with it (scenecut.carried)? Whoever watches, by whichever way the Short is asked for. Everybody here is invented; no key, no network."""
import pytest
from whatifs import core, governor as G, paintalive as PA, scenecut as SC
from tests.test_k23_month_money import jan      # noqa: F401 (jan is a fixture)
from tests.test_secondshort_1jan import D, LID, late, public      # noqa: F401 (late is a fixture)


def paid(monkeypatch, yes):
    """The month wants five films more; its money carries all of them, or three."""
    monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: 5 if yes or not pace else 3); monkeypatch.setattr(G, "_pace_left", lambda now, left: 9)


@pytest.mark.parametrize("film,first", [("40", "30"), ("9000", "30"), ("40", "9000")], ids=["a second maker stands ready", "strangers watch the film", "its first Short runs"])
def test_no_way_to_a_second_short_goes_round_the_next_film(late, monkeypatch, film, first):      # noqa: F811
    """With a second maker ready the older way opened after three days for every film and asked nobody about the next one."""
    now = late.now[0]; monkeypatch.setattr(SC, "room", lambda now, lid="": 2); monkeypatch.setattr(SC, "_shared_machine", lambda: False, raising=False)
    core.store().update("Specials", "id", LID, {"views_7d": film}); core.store().update("Specials", "id", "SHa", {"views_7d": first})
    paid(monkeypatch, False); assert SC.due(now) == ""
    paid(monkeypatch, True); assert SC.due(now) == LID


def test_a_film_s_movement_counts_as_its_price(late, monkeypatch):      # noqa: F811
    """The same rupees: with the films' movement at a hundred each the month carries them all, with their movement at thirteen hundred it does not (nine hundred until a film became cheaper, 1 Jan 2027: eight at nine hundred are carried now), and then no film gets a second Short."""
    now = late.now[0]; n = G.long_kept(now); assert SC.carried(LID, now) and SC.due(now) == LID
    monkeypatch.setattr(PA, "month_inr", lambda n: 1300.0 * n); assert 0 < G.long_kept(now) < n and not SC.carried(LID, now) and SC.due(now) == ""


def test_a_film_s_first_short_is_never_asked(late, monkeypatch):      # noqa: F811
    now = late.now[0]; other = "SC20270108000001"; public(other, now - 2 * D, shorts=()); paid(monkeypatch, False); assert not SC.carried(other, now) and SC.due(now) == other


def test_a_first_short_that_runs_brings_the_second_before_the_third_day_where_the_next_film_is_paid_for(late):      # noqa: F811
    now = late.now[0] - 1.1 * D; assert SC.due(now) == ""; core.store().update("Specials", "id", "SHa", {"views_7d": "1600"}); assert SC.due(now) == LID


def test_every_other_way_to_a_further_short_asks_the_same(late, monkeypatch):      # noqa: F811
    """A hit's next scene, a Reel's place in the month, the one Short more of a film that runs, and the film nobody was shown."""
    from whatifs import breakout as BO, follow7 as F7, longcold as LC
    now = late.now[0]; monkeypatch.setattr(SC, "_special", lambda key: {"id": key}); monkeypatch.setattr(SC, "scene_of", lambda row: LID)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(SC, "follow_order", lambda now=None, lid="": {"video_key": "SHa"})
        paid(m, False); assert SC.follow_due(now) == "" and not BO._has_place("SHa", now)
        paid(m, True); assert SC.follow_due(now) == LID and BO._has_place("SHa", now)
    early = now - 1.1 * D      # the third day has not come: only the way that is looked at can open
    with pytest.MonkeyPatch.context() as m:
        m.setattr(SC, "room", lambda now, lid="": 1); m.setattr(F7, "extra", lambda lid: 1); m.setattr(F7, "public", lambda vid: True)
        paid(m, False); assert SC.due(early) == ""
        paid(m, True); assert SC.due(early) == LID
    monkeypatch.setattr(SC, "room", lambda now, lid="": 2); monkeypatch.setattr(LC, "scene_for", lambda: LID)
    paid(monkeypatch, False); assert SC.due(early) == ""
    paid(monkeypatch, True); assert SC.due(early) == LID


def test_a_second_short_that_waited_twenty_days_for_the_next_film_is_still_made(late, monkeypatch):      # noqa: F811
    """Waiting days count for nobody: while the next film is not paid for nothing of the Short is begun, so nothing of it can grow old. (One that is begun and finds no room: test_secondshort_1jan, a_short_that_finds_no_room_steps_back_and_is_not_lost.)"""
    for d in range(0, 21, 4):
        late.now[0] += (4 if d else 0) * D; now = late.now[0]; paid(monkeypatch, False); assert SC.due(now) == "" and not SC._state(LID)["now"] and len(SC._state(LID)["made"]) == 1, d
    paid(monkeypatch, True); assert now.month == 1 and SC.due(now) == LID


def test_a_further_short_that_is_chosen_is_asked_once_more_before_it_begins_and_waits_unharmed(late, monkeypatch):      # noqa: F811
    """Chosen while the next film was paid for, and its money went meanwhile. A begun one (a try of it is paid) is not asked again, nor a film's first."""
    from whatifs import publicdoor as DOOR, publish as PUB, shorts2 as SH
    now = late.now[0]; monkeypatch.setattr(PUB, "yt_status", lambda v: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {"script": 1, "voice": 1}); monkeypatch.setattr(SC, "_load", lambda p: {})
    def begins(*a): raise RuntimeError("its pictures begin")
    monkeypatch.setattr(SC, "_painted", begins); first = SC._state(LID)["made"]
    def run(made, tries=0): SC._keep(LID, {"made": made, "now": {"ep": "SHx", "scene": 5, "scenes": [5], "tries": tries, "since": core.iso(now), "about": {}, "alive_asked": True}, "no": ""}, now); return SC.run(LID, now)
    paid(monkeypatch, False); out = run(first); st = SC._state(LID); assert out["skipped"] == "no room" and "not paid" in out["why"] and st["now"]["ep"] == "SHx" and not st["now"]["tries"] and SC._rests(st, now) and len(st["made"]) == 1
    for made, tries in ((first, 1), ([], 0)): assert "pictures begin" in run(made, tries)["why"]
    paid(monkeypatch, True); assert "pictures begin" in run(first)["why"]
