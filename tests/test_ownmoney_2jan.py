"""2 Jan 2027: OUR OWN MOVEMENT MAKES EVERY SCENE (MOVERS = own). No price, plan, reserve or stop carries a rupee or a dollar for movement; one painting carries 5 to 6.5 seconds; three Shorts a film, and no machine dollar stands before one."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, eyemend as EYE, flowplan as FP, governor as G, paintalive as PA, scenecut as SC
from tests.test_filmsfirst_1jan import FEB1, JAN1, jan, month      # jan and month are fixtures
from tests.test_scenecut_26dec import LID, NOW, _long


@pytest.fixture
def own(month, setting):
    setting("MOVERS", "own"); setting("FREE_SHORTS_FILM", "0"); setting("SCENE_SHORTS", "3"); setting("SCENE_SHORTS_MONTH", "75"); setting("SHORTS_BESIDE_LONG", "75"); return month


def test_movement_looks_at_clips_and_bought_scenes_cost_nothing(own):
    assert PA.own_only() and PA.planned() and not PA.by_machine() and PA.great_most() == 0
    assert PA.looks_inr(5, True) == PA.looks_inr(5, True, True) == PA.moving_inr() == PA.month_inr(25, 75) == FP.greats_inr(0, 0) == FP.usual_usd() == 0.0


def test_with_the_film_machine_named_every_sum_stands_as_before(month, setting):
    setting("MOVERS", "modal"); assert not PA.own_only() and PA.by_machine() and PA.looks_inr(5, True) > 0 and FP.usual_usd() > 0
    assert FP.lengths() == (FP.LEAST_S, FP.BEST_S, FP.MOST_S, FP.WHOLE_S) and FP.part_n() == FP.PART and FP.asked() == FP.ORDER % "" and not G.at_half()
    assert SC.free_most() == 0


def test_a_film_is_cheaper_by_all_of_it(month, setting):
    setting("MOVERS", "modal"); was = FP.usual_inr(); setting("MOVERS", "own"); assert FP.usual_inr() < was - 250 and G.long_price() == FP.usual_inr(ahead=True) < FP.usual_inr()


# ------------------------------------------------------------------ one painting longer
def test_one_cell_says_how_long_a_painting_is_looked_at(own, setting):
    assert core.DEFAULTS["PAINT_SECONDS"][0] == "5.6" and FP.lengths() == (4.0, 5.6, 6.5, 7.0) and FP.scenes_n(525) == 94 and FP.asks_n(94) == 3
    setting("PAINT_SECONDS", "4.7"); assert FP.scenes_n(525) == 112
    for bad in ("", "0", "60", "abc"): setting("PAINT_SECONDS", bad); assert FP.best_s() == 5.6


def test_the_director_orders_pictures_that_carry_several_shots(own):
    said = FP.asked(); assert "two to four quick shots" in said and "IN the deed at its greatest second" in said and "ONE unbroken shot" not in said and "just BEFORE the deed" not in said


# ------------------------------------------------------------------ three Shorts a film; gates 4, 6, 8 (GATES_SKIPPED.csv)
def made(n): SC._keep(LID, {"made": [{"ep": f"SH{i}", "scene": i, "at": core.iso(NOW - dt.timedelta(days=9))} for i in range(n)], "now": None, "no": ""}, NOW)


def public(monkeypatch, setting, days):
    setting("SCENE_ON", "TRUE"); _long(); monkeypatch.setattr(SC, "views", lambda *_: 40)
    from whatifs import shown as SH
    monkeypatch.setattr(SH, "public_hour", lambda *a, **k: NOW - dt.timedelta(days=days))


@pytest.mark.parametrize("had, days, due", [(1, 2.9, False), (1, 3.1, True), (2, 4.9, False), (2, 5.1, True), (3, 30, False)])      # days 1, 3 and 5 since 2 Jan 2027
def test_the_second_and_third_short_wait_days_and_never_views(own, setting, monkeypatch, had, days, due):
    public(monkeypatch, setting, days); made(had); assert (SC.due(NOW) == LID) is due


def test_no_dollar_and_no_pace_of_the_week_shuts_a_short(own, setting, monkeypatch):
    monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0)); monkeypatch.setattr(CF, "week_most", lambda now: 7); setting("COMIC_WEEK_FIRST", "6"); setting("COMIC_WEEK_THEN", "7")
    assert SC._room_new(NOW) == 3
    monkeypatch.setattr(SC, "_month_made", lambda now: 75); assert SC._room_new(NOW) == 1      # the month's count stands


@pytest.mark.parametrize("when", [JAN1, FEB1])
def test_the_plan_counts_three_shorts_a_film_inside_the_month(own, when):
    own[0] = when; m = CG.month_counted(now=when); assert m["n_long"] >= 8 and m["n_short"] == 3 * m["n_long"] and m["left_inr"] >= 0


# ------------------------------------------------------------------ gates 10 and 32: the pace is the cells', and no machine dollar is asked at the start
def test_the_pace_is_the_cells(setting):
    assert [core.DEFAULTS[k][0] for k in ("COMIC_WEEK_FIRST", "COMIC_WEEK_THEN", "COMIC_FILMS_MONTH")] == ["6", "7", "25"]
    setting("COMIC_WEEK_FIRST", "7"); setting("COMIC_FILMS_MONTH", "28"); setting("MIX_LONG", ""); assert CF.week_most(NOW) == 7 and G.comic_month() == 28


def test_a_film_begins_with_an_empty_machine(own, monkeypatch):
    from whatifs import movers as MV
    monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0)); monkeypatch.setattr(MV, "own_stands", lambda: True, raising=False); assert PA.affordable()


# ------------------------------------------------------------------ rework
def test_a_viewers_no_is_counted_as_one_small_question(own, monkeypatch):
    monkeypatch.setattr(CF, "_painted_counting", lambda p: True); monkeypatch.setattr(EYE, "on", lambda: True); new = EYE.usual_inr({}, 525.0)
    monkeypatch.setattr(PA, "own_only", lambda: False); assert 0 < new < EYE.usual_inr({}, 525.0) / 2


def test_a_story_paid_in_full_by_the_credit_is_no_film_half_paid_for(own, setting, monkeypatch):
    setting("COMIC_LINE", "2"); from whatifs import comicwrite as CW; from whatifs.org import finance as FIN
    monkeypatch.setattr(CW, "half_on", lambda: True); monkeypatch.setattr(CF, "_had", lambda fid: 300.0); monkeypatch.setattr(FIN, "on_credit_inr", lambda ids, now=None: 200.0)
    assert G.at_half() and G._had_of("x") == 200.0      # 200 on the credit count as the 100 the plan reckons


# ------------------------------------------------------------------ the free Claude credit, which lapses
@pytest.fixture
def credit(setting, monkeypatch):
    from whatifs.org import finance as FIN
    setting("COMIC_PAPERS_ON", "TRUE"); setting("COMIC_FILMS_MONTH", "25"); setting("COMIC_STOCK_CREDIT", "45"); is_open = [True]
    monkeypatch.setattr(FIN, "wide_open", lambda now=None, lane="": is_open[0]); monkeypatch.setattr(CF, "_ordered", lambda: []); monkeypatch.setattr(CF, "_ready", lambda: [{}] * 10); return is_open


def test_while_the_credit_is_open_an_idea_is_kept_for_every_paper_it_can_write(credit):
    from whatifs import comicidea as CI
    assert CI.stock() == 35; credit[0] = False; assert CI.stock() == 12      # afterwards two weeks of films, as before


@pytest.mark.parametrize("is_open, ran, goes", [(True, 1, True), (True, 2, True), (True, 3, False), (False, 0, True), (False, 1, False)])
def test_three_rounds_of_ideas_a_day_on_the_credit_and_one_without_it(credit, monkeypatch, is_open, ran, goes):
    from whatifs import comicidea as CI, ideaproof as IP, manage as MG
    credit[0] = is_open; monkeypatch.setattr(CI, "ideas_on", lambda: True); monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(IP, "prove", lambda *a, **k: None); monkeypatch.setattr(CI, "ideas", lambda state=None: [])
    monkeypatch.setattr(CI, "_today", lambda now: ran); asked = []; monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: asked.append(inr) or (False, "stop here")); CI.weekly([], NOW); assert asked == ([CI.ROUND_INR] if goes else [])      # each round still asks the month's extras


def test_the_line_ahead_never_holds_more_films_than_the_month_carries(credit, setting):
    setting("COMIC_LINE", "2"); setting("COMIC_LINE_CREDIT", "25"); assert CF.line_most(NOW) == 25; credit[0] = False; assert CF.line_most(NOW) == 2


def test_what_the_credit_writes_and_directs_costs_the_month_nothing(own, credit, setting, monkeypatch):
    from whatifs.org import finance as FIN
    setting("COMIC_LINE", "2"); setting("COMIC_LINE_CREDIT", "25"); setting("CREDIT_FLOOR_INR", "0"); monkeypatch.setattr(FIN, "credit", lambda now=None: {"left_inr": 17000.0}); assert G.at_half()
    n = 20; assert G.stories_free(n, JAN1) == G.directed_free(n, JAN1) == n and G.stories_off_inr(n, JAN1) == pytest.approx(n * (G.story_inr() + G.direct_inr()), abs=.05)
    lacks = G.film_lacks(JAN1, n)(n)[0]; monkeypatch.setattr(FIN, "credit", lambda now=None: {"left_inr": 0.0}); credit[0] = False      # it lapsed: ten papers are written, nothing more is free
    assert G.stories_free(n, JAN1) == 10 and G.directed_free(n, JAN1) == 0 and G.film_lacks(JAN1, n)(n)[0] - lacks == pytest.approx(10 * G.story_inr() + n * G.direct_inr(), abs=.1)


def test_a_small_rest_of_the_credit_writes_first_and_directs_with_what_is_over(own, credit, setting, monkeypatch):
    from whatifs.org import finance as FIN
    setting("COMIC_LINE", "2"); setting("COMIC_LINE_CREDIT", "25"); setting("CREDIT_FLOOR_INR", "0"); monkeypatch.setattr(FIN, "credit", lambda now=None: {"left_inr": 10 * 2 * G.story_inr() + 3.5 * 2 * G.direct_inr()})
    assert G.stories_free(25, JAN1) == 21 and G.directed_free(25, JAN1) == 0      # every rupee writes a story first
    monkeypatch.setattr(CF, "_ready", lambda: [{}] * 45); assert G.directed_free(25, JAN1) == min(25, int((10 * 2 * G.story_inr() + 3.5 * 2 * G.direct_inr()) // (2 * G.direct_inr())))


@pytest.mark.parametrize("cell, mover, stop", [("1500", "own", 1050.0), ("700", "own", 700.0), ("1500", "modal", 1500.0)])
def test_a_films_own_stop_only_tightens_the_cell(month, setting, cell, mover, stop):
    setting("COMIC_FILM_MAX_INR", cell); setting("MOVERS", mover); assert CF.cap_inr() == stop and CF.stop({"id": "", "flags": {}, "seconds": 525.0}) <= stop


@pytest.mark.parametrize("is_open, left, parts", [(True, [90, 90, 90], 3), (False, [90], 1), (True, [None], 1)])
def test_a_job_takes_part_after_part_of_the_line_while_the_credit_is_open(credit, monkeypatch, is_open, left, parts):
    from whatifs import shorts2 as SH
    credit[0] = is_open; ran = []; monkeypatch.setattr(SH, "time_left_min", lambda: left[0]); monkeypatch.setattr(CF, "_line_part", lambda now=None: ran.append(now) or {"ok": len(ran) < 3, "id": len(ran)})
    assert CF.line_ahead(NOW)["id"] == 1 and len(ran) == parts


# ------------------------------------------------------------------ 1 Jan 2027, night: what held the second and the third Short
JAN = dt.datetime(2027, 1, 8, 12, tzinfo=dt.timezone.utc)      # a day inside the month whose money is read


def _two_ways(setting, monkeypatch, begun):
    """Rs 400 paid this month: by a film that is ended, or by the one in the making; five films are still to come."""
    from tests.test_facts import paper, pay
    from whatifs import shorts2 as SH
    setting("SCENE_ON", "TRUE"); monkeypatch.setattr(G, "long_kept", lambda *a, **k: 5); paper("FILMX", JAN - dt.timedelta(hours=5), "" if begun else "made"); pay("FILMX", 400.0, JAN - dt.timedelta(hours=4))
    return SC._after_firsts(JAN)[-1], float(SH._budget_ok(6.0, JAN, free=True)[1].split(", Rs ")[1].split()[0])


@pytest.mark.parametrize("begun", [False, True])
def test_what_the_film_in_the_making_has_paid_is_not_asked_of_a_short_again(own, setting, monkeypatch, begun):
    own[0] = JAN
    over, keep = _two_ways(setting, monkeypatch, begun); had = 400.0 * begun
    monkeypatch.setattr(G, "paid_ahead_inr", lambda *a: 0.0); core._base["v"] = None
    from whatifs import shorts2 as SH
    assert over - SC._after_firsts(JAN)[-1] == pytest.approx(had, abs=0.05) and float(SH._budget_ok(6.0, JAN, free=True)[1].split(", Rs ")[1].split()[0]) - keep == pytest.approx(had, abs=1.0)


@pytest.mark.parametrize("credit", ["0", "924"])
def test_a_short_that_is_carried_never_takes_a_film_from_the_month(own, setting, monkeypatch, credit):
    """Also while the Google credit pays: the count of films leans on it, so a Short that did not count it was held the whole month."""
    own[0] = JAN; setting("GOOGLE_CREDIT_MONTH_INR", credit); setting("GOOGLE_CREDIT_PROVEN_AT", "2027-01-05T06:00:00Z" if credit != "0" else "")
    from tests.test_facts import paper, pay
    monkeypatch.setattr(CF, "week_most", lambda n: 7); setting("COMIC_FILMS_MONTH", "25"); setting("SCENE_ON", "TRUE"); paper("FILMX", JAN - dt.timedelta(hours=5), ""); pay("FILMX", 400.0, JAN - dt.timedelta(hours=4)); seen = set()
    for _ in range(110):      # Rs 190 a step, past the end of the month's money
        core._base["v"] = None; n = G.long_kept(JAN); yes = SC.carried(LID, JAN); seen.add(yes)
        if yes and n: pay("TRY", 6.0, JAN); core._base["v"] = None; assert G.long_kept(JAN) == n; pay("TRY", -6.0, JAN)
        pay("", 190.0, JAN)
    assert seen == {True, False}


def test_only_the_eldest_film_in_the_making_counts_and_only_among_films_to_come(own, setting):
    """No film in the making: nothing is taken off. Two: the eldest alone, for long_keep_inr itself takes off what the younger one has paid. No film to come: nothing, whatever stands begun."""
    own[0] = JAN
    from tests.test_facts import paper, pay
    h = lambda n: JAN - dt.timedelta(hours=n); assert G.paid_ahead_inr(5, JAN) == 0.0
    paper("ENDED", h(30), "made"); pay("ENDED", 500.0, h(29)); core._base["v"] = None; assert G.paid_ahead_inr(5, JAN) == 0.0; whole = G.long_keep_inr(5)
    paper("ELDEST", h(20), ""); pay("ELDEST", 300.0, h(19)); paper("YOUNGER", h(10), ""); pay("YOUNGER", 170.0, h(9)); core._base["v"] = None
    assert G._begun_fid() == "ELDEST" and G.paid_ahead_inr(5, JAN) == pytest.approx(300.0) and G.long_keep_inr(5) == pytest.approx(whole - 170.0, abs=0.05) and G.paid_ahead_inr(0, JAN) == 0.0
    pay("ELDEST", 5000.0, h(8)); core._base["v"] = None; assert G.paid_ahead_inr(5, JAN) == pytest.approx(G.long_price(), abs=0.05)      # never more than the one film is kept at


@pytest.mark.parametrize("over, yes", [(206.0, True), (G.SHORT_ASKS_INR + 1.0, True), (G.SHORT_ASKS_INR - 1.0, False)])
def test_what_one_short_asks_over_makes_a_further_short_however_many_first_ones_are_owed(own, setting, monkeypatch, over, yes):
    """The lived week of 1 January: 18 films to come at their whole price, five films without a first Short, Rs 206 over: no second Short was made in three days."""
    own[0] = JAN; setting("SCENE_ON", "TRUE"); monkeypatch.setattr(G, "long_kept", lambda *a, **k: 18); monkeypatch.setattr(SC, "_first_owed", lambda now: 5)
    need = G.long_keep_inr(18) + G.reserve_left_inr(JAN) + 5 * (FP.short_inr() + G.film_short_inr()); monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: need + over); assert SC.carried(LID, JAN) is yes


def test_the_first_shorts_owed_are_inside_the_count_of_films(own, setting, monkeypatch):
    """A first Short always goes: where its money is not over, the month counts one film fewer instead of finding it gone; what is counted so carries every first Short and one more."""
    own[0] = JAN; monkeypatch.setattr(CF, "week_most", lambda n: 7); setting("COMIC_FILMS_MONTH", "25"); setting("SCENE_ON", "TRUE"); owed = [0]; monkeypatch.setattr(SC, "_first_owed", lambda now: owed[0])
    bare = [G.film_lacks(JAN, 20)(n)[0] for n in (3, 9)]; n = G.films_carried(JAN, 20); owed[0] = 5; one = 5 * (FP.short_inr() + G.film_short_inr())
    assert one > 200 and [G.film_lacks(JAN, 20)(n)[0] for n in (3, 9)] == [pytest.approx(x + one, abs=0.05) for x in bare] and n - 1 <= G.films_carried(JAN, 20) <= n
    monkeypatch.setattr(PA, "own_only", lambda: False); assert G.firsts_owed_inr(JAN) == 0.0


def test_a_film_is_counted_only_where_its_three_shorts_are_covered(own, setting, monkeypatch):
    lacks, room, asks = G.film_lacks(JAN, 20)(18)[0], G.production_room_inr(), 18 * 2 * G.SHORT_ASKS_INR
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: room + lacks - asks + 5)      # the money of 18 films and Rs 5 more
    assert G.films_carried(JAN, 20) == 17
    monkeypatch.setattr(G, "furthers_inr", lambda now: (0.0, 0.0)); assert G.films_carried(JAN, 20) == 18      # before: bare, and the third Short of an earlier film found its rupees gone


def test_the_further_shorts_of_films_made_already_stand_in_the_count(own, setting, monkeypatch):
    bare = G.film_lacks(JAN, 20)(9)[0]; states = [{"made": [], "no": ""}, {"made": [{}], "no": ""}, {"made": [{}, {"failed": "x"}, {}], "no": ""}, {"made": [{}, {}, {}], "no": ""}, {"made": [{}], "no": "nothing to cut"}]
    monkeypatch.setattr(SC, "_made_states", lambda now: states); monkeypatch.setattr(SC, "_first_owed", lambda now: 0)
    assert SC._further_owed(JAN) == 5 and G.film_lacks(JAN, 20)(9)[0] - bare == pytest.approx(5 * G.SHORT_ASKS_INR, abs=.05)
    monkeypatch.setattr(PA, "own_only", lambda: False); assert G.furthers_inr(JAN) == (0.0, 0.0)
