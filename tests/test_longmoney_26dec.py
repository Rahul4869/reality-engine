"""LONG FILMS GOT CHEAPER (26 Dec 2026): what is kept for a film still owed follows what the last films really cost, and the other money sums of the old prices are mended. No money stop is raised."""
import datetime as dt, json
import pytest
import sys, types
from whatifs import allin as AI, core, costguard as CG, governor as G, machine_time as MT, models as MDL, notify as NT, outbook as OB, preprod as PRE, push as PU, shorts2 as SH, storyrun as STR, storyshort as ST, unwatched as UNW
from whatifs.org import finance as FIN

UTC = dt.timezone.utc
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
JAN1, JAN5, DEC28 = T("2027-01-01 06:00"), T("2027-01-05 06:00"), T("2026-12-28 06:00")

def at(monkeypatch, now):
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]: monkeypatch.setattr(m, "now_utc", lambda: now[0])

def pay(ep, inr, when, provider="google", item="image"):
    core.store().append("Cost_Log", [{"ts": core.iso(when), "episode_id": ep, "item": item, "provider": provider, "inr": inr, "basis": "logged"}]); core._base["v"] = None

def film(fid, bill, when):
    """A finished long film of the film road, its real bill on the books."""
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(when), "status": "POSTED"}]); pay(fid, bill, when)


# ------------------------------------------------------------------ the whole month with the long films off: every sum as before
def off_sums(setting, monkeypatch):
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("SET_ON", "FALSE"), ("SHORTS_BESIDE_LONG", "10"), ("PAUSED", "FALSE"),
                 ("BUDGET_FLOOR_INR", "13000"), ("BUDGET_CEILING_INR", "13000"), ("USD_INR", "117.9")): setting(k, v)
    now = [JAN5]; at(monkeypatch, now)
    for i in range(3): film(f"SC{i}", 290.0, T("2026-12-28 06:00"))
    core.store().append(ST.TAB, [{"ts": core.iso(JAN1), "kind": "story", "id": "s1", "short_id": "SH1", "json": json.dumps({"story_scene_of": "SC0"})}])
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "ts": core.iso(JAN1), "status": "POSTED", "made": core.iso(JAN1)}]); pay("SH1", 30.0, JAN1); pay("", 2000.0, JAN1)
    sp, fit, pp, mt = G.split(JAN5), G.month_fit(4, 10, now=JAN5), G.plan_parts(), MT.reading(JAN5)
    return {"films": G.max_long_videos(), "kept": G.long_kept(JAN5), "long_inr": round(G.long_price(), 2), "short_inr": round(G.short_inr(), 2), "shorts": G.shorts_plan(JAN5),
            "split": [sp[k] for k in ("plan", "fit", "need_long_inr", "short_inr", "room_inr", "free_inr")], "fit": [fit[k] for k in ("long_inr", "need_inr", "free_inr")],
            "parts": [round(pp[k], 2) for k in ("n_long", "n_short", "room", "long_other", "short_other")], "own": round(G.own_spend_inr(), 2), "cap": G.cap_inr(),
            "room": round(G.production_room_inr(), 2), "begun": G.begun_films(), "machine": [round(mt["reserve"], 2), round(mt["base_day"], 2)],
            "cells": dict(AI.cells(False, now=JAN5)), "films_month": UNW.month_films(), "claude_usd": UNW.month_need_usd()}

def test_with_the_long_films_off_every_sum_is_what_it_was(setting, monkeypatch):
    """The figures were read from the code as it was before this change (SHORTS_BESIDE_LONG planted at 10, the top a Sheet of that code holds): no keep, no redrawn price, no film road."""
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (COMIC_ON FALSE: no long film, every Short a bought one): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    # RULES 15 (V1): a Short is Rs 2.93 cheaper than before (400.93): the judges that only repeat another are silent, and the one direction now heads every ask
    assert off_sums(setting, monkeypatch) == {"films": 4, "kept": 0, "long_inr": 976.0, "short_inr": 398.0, "shorts": 10, "split": [10, 10, 0.0, 398.0, 10670.0, 6827.0],
        "fit": [976.0, 3843.0, 6827.0], "parts": [4, 10, 12400.0, 423.95, 212.31], "own": 2030.0, "cap": 13000.0, "room": 10670.0, "begun": [], "machine": [7.05, 0.25],
        "cells": {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "2000", "BUDGET_FLOOR_INR": "11500", "BUDGET_CEILING_INR": "11500", "ELEVEN_MONTH_USD": "20"}, "films_month": 10, "claude_usd": 10}


# ------------------------------------------------------------------ the roads on
def on(setting, monkeypatch, now=JAN1, cap=13250):
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SET_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_BESIDE_LONG", "20"), ("PAUSED", "FALSE"), ("BUDGET_FLOOR_INR", str(cap)), ("BUDGET_CEILING_INR", str(cap)), ("USD_INR", "117.9")): setting(k, v)
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "week_most", lambda now: 7)      # one a day: the top alone holds here; the week's pace has its own test at the end
    clock = [now]; at(monkeypatch, clock); monkeypatch.setattr(NT, "send", lambda *a, **k: "id"); OB.forget(); return clock

def redrawn(n, bills, when=JAN1, mark=True):
    for i, bill in enumerate(bills):
        sid = f"SH{n + i}"; core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(when + dt.timedelta(minutes=n + i)), "status": "POSTED", "made": core.iso(when), "turns": f"story_scene_of=SC1;story_scene={n + i}" if mark else ""}])
        core.store().append(ST.TAB, [{"ts": core.iso(when), "kind": "story", "id": "s" + sid, "short_id": sid, "json": "{}"}]); pay(sid, bill, when)

def road(monkeypatch, **mods):
    for name, fake in mods.items(): monkeypatch.setitem(sys.modules, "whatifs." + name, None if fake is None else types.SimpleNamespace(**fake))


# rulings 4: what is kept for a long film still owed
def test_the_keep_is_the_dearest_of_the_last_three_films_and_a_tenth(setting, monkeypatch):
    on(setting, monkeypatch)
    for i, bill in enumerate((500.0, 280.0, 300.0)): film(f"SC{i}", bill, DEC28 + dt.timedelta(hours=i))
    film("SC3", 250.0, DEC28 + dt.timedelta(hours=3)); pay("SC3|short", 40.0, DEC28)      # its cost: every row of its id
    assert G.long_price() == 450
    assert G.keeps_write() == {"COMIC_KEEP_INR": "330.0"} and G.long_price() == 330 and G.long_price(True) == 330 and core.S("COMIC_FILM_MAX_INR", float) == 450
    assert G.keeps_write() == {}

def test_the_keep_is_never_above_the_stop_and_two_films_are_not_enough(setting, monkeypatch):
    on(setting, monkeypatch); film("SC0", 280.0, DEC28); film("SC1", 290.0, DEC28)
    setting("COMIC_KEEP_INR", "330"); G.keeps_write(); assert core.S("COMIC_KEEP_INR") == "" and G.long_price() == 450
    film("SC2", 440.0, DEC28); G.keeps_write(); assert core.S("COMIC_KEEP_INR") == "450" or core.S("COMIC_KEEP_INR") == "450.0"
    setting("COMIC_KEEP_INR", "900"); assert G.long_price() == 450

def test_nothing_is_kept_cheaper_while_a_cost_cannot_be_read(setting, monkeypatch):
    on(setting, monkeypatch)
    for i in range(3): film(f"SC{i}", 280.0, DEC28)
    pay("EP1", "12 rupees", JAN1)
    assert G.keeps_write() == {} and G.long_price() == 450


def test_the_daily_money_step_writes_the_keeps(setting, monkeypatch):
    on(setting, monkeypatch); monkeypatch.setattr(NT, "send", lambda *a, **k: "id")
    for i in range(3): film(f"SC{i}", 280.0, DEC28)
    CG.spend_monitor(); assert G.long_price() == 308


# rulings 5 and 6: the tops
def test_the_tops_are_twenty_long_films_and_twenty_shorts(setting, monkeypatch):
    on(setting, monkeypatch); assert G.max_long_videos() == 20 and G.shorts_plan(JAN1) == 20 and core.DEFAULTS["SHORTS_BESIDE_LONG"][0] == "75"      # 20 was the cell of that day (on() sets it); since 1 Jan 2027 it ships as 75, the Shorts out of the films


# rulings 7 and 28: the push ends with December
def test_a_months_entry_counts_only_while_the_push_runs(setting, monkeypatch):
    on(setting, monkeypatch, DEC28); setting("PUSH_MONTH_SHORTS", '{"2026-12": 2}'); setting("PUSH_UNTIL", "2027-01-31")
    assert G.shorts_plan(DEC28) == 20
    setting("PUSH_ON", "TRUE"); assert G.shorts_plan(DEC28) == 2

def test_january_has_no_push_money_and_no_push_counts_and_december_keeps_its_own(setting, monkeypatch):
    clock = on(setting, monkeypatch, DEC28)
    for k, v in (("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("PUSH_WROTE", "2027-01=9000"), ("MONTH_CAP_OVERRIDES", "2027-01=9000"), ("PUSH_MONTH_SHORTS", '{"2027-01": 3}'), ("STORY_ON", "FALSE")): setting(k, v)
    assert PU.winner_part(DEC28) == 550 and "2026-12" in PU.money()
    clock[0] = JAN1
    assert list(PU.money()) == ["2026-12"] and PU.winner_part(JAN1) == 0 and PU.winner_left(JAN1) == 0 and PU.limit_all_in(JAN1) is None
    assert PU.month_shorts() == {} and PU.terms(JAN1, 3, 12) == (3, 12, None) and PU.order_due(JAN1) is None
    assert core.S("MONTH_CAP_OVERRIDES") == "2027-01=9000"      # a cap that stands in his cell is not lifted by code
    setting("PUSH_UNTIL", PU.NO_END); assert PU.winner_part(JAN1) == 0


# ruling 8: the price line of a redrawn Short
def test_a_redrawn_short_is_counted_at_its_own_price_once_one_is_there(setting, monkeypatch):
    on(setting, monkeypatch); before = G.short_inr(); assert before > 300
    redrawn(0, [426.0], mark=False); assert G.short_inr() == before
    redrawn(10, [20.0]); assert G.short_inr() == 60 and CG.total(CG.lines("redrawn")) == 60
    setting("COMIC_ON", "FALSE"); assert G.short_inr() == before

def test_the_redrawn_keep_follows_the_last_five_and_never_passes_the_shorts_stop(setting, monkeypatch):
    on(setting, monkeypatch); redrawn(0, [100.0, 20.0, 25.0, 30.0, 22.0, 21.0])
    G.keeps_write(); assert float(core.S("SHORT_KEEP_INR")) == 33 and G.short_inr() == 33
    setting("STORY_FILM_MAX_INR", "450"); redrawn(20, [500.0]); G.keeps_write(); assert G.short_inr() == 450 == core.S("STORY_FILM_MAX_INR", float)
    setting("STORY_FILM_MAX_INR", "0"); setting("SHORT_KEEP_INR", "900"); assert G.short_inr() == 450      # no stop set: a keep still never passes the figure the cell came with

def test_the_redrawn_price_lets_the_plan_fit_twenty_and_the_bought_shorts_own_door_asks_its_own_price(setting, monkeypatch):
    on(setting, monkeypatch); setting("COMIC_KEEP_INR", "310"); old = G.split(JAN1)
    redrawn(0, [30.0], DEC28)
    sp = G.split(JAN1); assert sp["plan"] == 20 and old["fit"] < 20 and sp["fit"] == 20
    assert STR.price_now("x", False, JAN1) == SH.est_inr(STR.FORM) > 300


# ruling 2: the drawing is a class of its own
def test_the_drawing_has_its_own_class_average_and_share(setting, monkeypatch):
    on(setting, monkeypatch, JAN5); setting("REPO_VISIBILITY", "private"); setting("STAGE_ROAD", "machines")
    assert MT.klass("Stage", "draw") == "stage" and MT.klass("Stage", "done") == "stage" and MT.klass("Own movement", "move (1)") == "stage"
    monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "env", lambda k, d="": "x/y" if k == "GH_REPO" else "t"); monkeypatch.setattr(MT, "repo_public", lambda: False)
    job = lambda h: {"name": "draw", "conclusion": "success", "status": "completed", "runner_group_name": "GitHub Actions", "labels": ["ubuntu-latest"], "started_at": f"2027-01-04T{h:02d}:00:00Z", "completed_at": f"2027-01-04T{h:02d}:50:00Z"}
    runs = [{"id": i, "name": "Stage", "status": "completed", "conclusion": "success", "created_at": f"2027-01-04T0{i}:00:00Z"} for i in range(1, 5)]
    monkeypatch.setattr(MT, "_get", lambda path, **kw: {"workflow_runs": runs if kw.get("created") == "2027-01-04" else []} if path == "/actions/runs" else {"jobs": [job(int(path.split("/")[3]))] * int(path.split("/")[3])})
    setting("MACHINE_COUNT_FROM", "2027-01-01"); st = MT.count(JAN5)
    assert st["usd"]["base"] == 0 and st["usd"]["stage"] == pytest.approx(10 * 50 * 0.006) and st["avg"]["stage"] == [0.6, 0.9, 1.2]
    r = MT.reading(JAN5); assert r["need"]["stage"] == pytest.approx(0.9) and st["days"]["2027-01-04"]["base"] == 0 and r["stage_left"] == pytest.approx(20 * 0.9)

def test_the_drawings_share_is_held_from_a_short_and_never_from_the_clock(setting, monkeypatch):
    on(setting, monkeypatch, JAN5); setting("REPO_VISIBILITY", "private"); setting("MACHINE_LIMIT_USD", "40"); setting("STAGE_ROAD", "machines")
    state = {"m": "2027-01", "day": "2027-01-05", "usd": {"base": 0.0, "stage": 3.0}, "at": core.iso(JAN5), "days": {}}; setting("MACHINE_TIME_STATE", json.dumps(state))
    r = MT.reading(JAN5); assert r["stage_left"] == pytest.approx(26.0)
    assert MT.room("stage", JAN5)[0] and MT.room("short", JAN5)[0]
    setting("MACHINE_LIMIT_USD", "20"); assert MT.room("stage", JAN5)[0]; ok, why = MT.room("short", JAN5); assert not ok and "drawing" in why
    for k, v in (("STAGE_ROAD", "modal"), ("STAGE_ROAD", "auto"), ("REPO_VISIBILITY", "public")):
        setting(k, v); assert MT.reading(JAN5)["stage_left"] == 0 and MT.room("short", JAN5)[0]; setting("STAGE_ROAD", "machines")


# ruling 10: GitHub's most in a private month
def test_github_is_250_in_a_private_month_only_while_the_drawing_is_not_on_its_minutes(setting, monkeypatch):
    assert dict(AI.cells(False, now=JAN5))["GITHUB_MONTH_MOST_INR"] == "2000"      # no long films: as before
    on(setting, monkeypatch, JAN5); assert dict(AI.cells(False, now=JAN5))["GITHUB_MONTH_MOST_INR"] == "250"      # as the cell ships: auto, and the code is private
    setting("STAGE_ROAD", "machines"); private = dict(AI.cells(False, now=JAN5)); assert (private["GITHUB_MONTH_MOST_INR"], private["BUDGET_CEILING_INR"]) == ("2000", "11500")
    setting("STAGE_ROAD", "modal"); got = dict(AI.cells(False, now=JAN5))
    assert (got["GITHUB_MONTH_MOST_INR"], got["BUDGET_CEILING_INR"], got["BUDGET_FLOOR_INR"]) == ("250", "13250", "13250") and got == dict(AI.cells(True, now=JAN5))
    assert int(got["GITHUB_MONTH_MOST_INR"]) + int(got["BUDGET_CEILING_INR"]) == int(AI.ALL_IN)


# ruling 13: the begun long film keeps its rest
def test_the_rest_of_a_begun_long_film_is_kept_like_other_begun_films(setting, monkeypatch):
    on(setting, monkeypatch, JAN5); road(monkeypatch, comicfilm=None); pay("SC9", 200.0, JAN5); free = G.film_room_inr(ref="EPx", now=JAN5); assert G.begun_films() == []
    road(monkeypatch, comicfilm={"current": lambda: {"id": "SC9"}, "open_films": lambda: [{"id": "SC9"}], "_had": lambda fid: 200.0, "stop": lambda p: 330.0})
    assert G.begun_films() == [("SC9", 130.0)] and G.film_room_inr(ref="EPx", now=JAN5) == pytest.approx(free - 130)
    assert G.film_room_inr(ref="SC9", now=JAN5) == pytest.approx(free)
    assert G.film_room_inr(but={"SHx"}, now=JAN5) == pytest.approx(free - 130)      # a begun Short takes nothing of it
    assert G.film_room_inr(now=JAN5) == pytest.approx(free) and G.long_kept(JAN5) == 20      # a new ask takes `kept` off too, and the begun film is one of them: not twice


# ruling 23: the free credit fills the long papers first
def test_the_shelf_of_short_stories_is_empty_while_long_films_are_made(setting, monkeypatch):
    on(setting, monkeypatch); setting("STORY_AHEAD_N", "30"); setting("COMIC_ON", "FALSE"); assert ST.shelf_most() == 30 and ST._room() == 30
    setting("COMIC_ON", "TRUE"); assert ST.shelf_most() == 0 and ST._room() <= 0
    monkeypatch.setattr(ST, "rejudge_due", lambda now=None: True); monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("ran", 0)); asked = []; monkeypatch.setattr(ST, "rejudge", lambda now=None: asked.append(1) or {})
    assert not ST.ahead_due(JAN1) and ST.write_ahead(JAN1)["written"] == 0 and not asked
    setting("COMIC_ON", "FALSE"); setting("STORY_AHEAD_N", "0"); assert not ST.ahead_due(JAN1) and not ST.write_ahead(JAN1) .get("rejudged") and not asked

def test_the_last_days_of_the_credit_raise_no_short_shelf_while_long_films_are_made(setting, monkeypatch):
    on(setting, monkeypatch); setting("STORY_AHEAD_N", "30"); monkeypatch.setattr(FIN, "line_state", lambda now=None: [{"until": "2027-01-02", "open": True}]); UNW.shelf_rises(JAN1)
    assert core.S("STORY_AHEAD_N", int) == 30

def test_the_hourly_job_writes_the_long_papers_and_nothing_of_the_older_kinds(setting, monkeypatch):
    """26 Dec 2026, the join: with the older kinds closed the hourly job still writes the long films' papers, in a pause too; its --check says yes only when one is due."""
    from whatifs import comicfilm as CF, manage as MG
    on(setting, monkeypatch); monkeypatch.setattr(PRE, "OLD_SHELF", False); got = []; core.JOB["name"] = "preprod"
    monkeypatch.setattr(ST, "write_ahead", lambda now=None: got.append("short") or {}); monkeypatch.setattr(CF, "write_ahead", lambda now=None: got.append("long") or {"written": 1, "id": "SC9"})
    for paused in (False, True):
        got.clear(); monkeypatch.setattr(MG, "paused", lambda: paused)
        r = PRE.run(); assert r["due"] and r["paper"]["id"] == "SC9" and got == ["long"]
    monkeypatch.setattr(CF, "ahead_due", lambda now=None: True); assert PRE.run(check_only=True) == "yes" and got == ["long"]
    monkeypatch.setattr(CF, "ahead_due", lambda now=None: False); assert PRE.run(check_only=True) == "no"
    core.JOB["name"] = "learn"; got.clear(); assert PRE.run()["due"] is False and got == []


def test_the_pocket_for_follow_ups_closes_once_and_his_later_word_stays(setting):
    from whatifs import governor as GV, manage as MG
    assert core.DEFAULTS["BREAKOUT_FUND_ON"][0] == "FALSE"
    core.set_setting("BREAKOUT_FUND_ON", "TRUE"); assert MG.fundoff_move(core.store()) == ["BREAKOUT_FUND_ON"] and not core.S("BREAKOUT_FUND_ON", bool)
    core.set_setting("BREAKOUT_FUND_ON", "TRUE"); assert MG.fundoff_move(core.store()) == [] and core.S("BREAKOUT_FUND_ON", bool)


# ruling 25: the card for Claude's balance
def test_the_card_for_claude_reckons_the_long_films(setting, monkeypatch):
    on(setting, monkeypatch); road(monkeypatch, comicwrite=None); before = UNW.month_need_usd()
    road(monkeypatch, comicwrite={"inr": float, "STEP_INR": {"words": 200, "readers": 10}, "usual": {"words": 200, "readers": 10}.get, "ROLE": {"words": ("story_writer",), "readers": ("gem_pro",)}, "answers": lambda r: ("g" if r == "gem_pro" else "c", r)})
    assert UNW.long_planned() == 20 and UNW.paper_claude_inr() == 200
    full = UNW.month_need_usd(); assert full >= before + 30


# ruling 35: the running credit's own rest covers what it pays
def test_what_the_running_credit_pays_is_not_the_months_money(setting, monkeypatch):
    clock = on(setting, monkeypatch, JAN5)
    for k, v in (("STRATEGY_ON", "TRUE"), ("CLAUDE_CREDIT_LINES", ""), ("CLAUDE_CREDIT_USD_MONTH", "100"), ("CLAUDE_CREDIT_FROM", "2026-12-01"), ("CLAUDE_CREDIT_UNTIL", "2027-01-10"), ("CREDIT_FLOOR_INR", "990"),
                 ("CREDIT_COVER_MONTH_MAX_INR", "3300")): setting(k, v)
    pay("SC1", 4000.0, JAN5, provider="anthropic", item="llm"); pay("SC1", 70.0, JAN5); FIN.forget()
    assert G.own_spend_inr(JAN5) == pytest.approx(70)
    told = []; monkeypatch.setattr(NT, "send", lambda k, t, *a, **kw: told.append(t)); CG.spend_monitor(); assert not told
    setting("CLAUDE_CREDIT_COVERED", json.dumps({"2027-01": 4000.0})); setting("CLAUDE_CREDIT_UNTIL", ""); FIN.forget(); clock[0] = T("2027-01-20 06:00")
    assert G.own_spend_inr(clock[0]) == pytest.approx(70)      # the line is over: what it paid stays paid


# ------------------------------------------------------------------ the whole month with the long films on
def month(setting, monkeypatch, bill, cap=8600):
    clock = on(setting, monkeypatch, DEC28, cap)
    for i in range(3): film(f"SCd{i}", bill, DEC28)
    G.keeps_write(); clock[0] = JAN1; planned = 0
    for n in range(1, 21):
        setting("COMIC_FILMS_MONTH", str(n))
        if G.month_fit(n, 0, now=JAN1)["fits"]: planned = n
    setting("COMIC_FILMS_MONTH", "20"); nl = ns = 0
    for d in range(1, 32):
        clock[0] = T(f"2027-01-{d:02d} 06:00")
        if nl < 20 and nl < d * 20 / 28 and G.extras_allowed(G.long_price(), kind="film", ref=f"SC{d}")[0]: film(f"SC{d}", bill, clock[0]); nl += 1
        if ns < G.shorts_plan(clock[0]) and ns < d * 20 / 30 and SH._budget_ok(426.0, clock[0])[0]:
            pay(f"SHm{d}", 426.0, clock[0]); ns += 1; core.store().append("Specials", [{"id": f"SHm{d}", "kind": "short", "ts": core.iso(clock[0]), "status": "POSTED", "made": core.iso(clock[0])}])
    return planned, nl, ns, G.own_spend_inr(clock[0]), G.cap_inr()

@pytest.mark.parametrize("bill", [280.0, 300.0])
def test_cheaper_films_plan_more_films_with_the_same_money_and_the_cap_holds(setting, monkeypatch, bill):
    planned, films, shorts, spent, cap = month(setting, monkeypatch, bill)
    core._store.ensure_tabs(); core._store = core.LocalStore(core._store.path + "2"); core._store.ensure_tabs(); core._settings_cache = None; core._base["v"] = None; FIN.forget()
    setting("CREATIVE_REVIEW_FIRST_N", "0"); setting("GEMINI_FUNDED_USD", "1000")
    d_planned, d_films, d_shorts, d_spent, d_cap = month(setting, monkeypatch, 440.0)
    print("MONTH", bill, (planned, films, shorts, spent, cap), "440", (d_planned, d_films, d_shorts, d_spent, d_cap))
    assert planned == 20 > d_planned and films > d_films      # the last films of this month are held by the 90% guard of extras, which is not changed here
    assert spent <= cap == 8600 and d_spent <= d_cap == 8600


# the seam between the money and the makers (building desk, 26 Dec): one cell says where a film is drawn, one reader finds a scene Short
def test_the_price_finds_a_scene_short_as_its_maker_marks_it(setting, monkeypatch):
    from whatifs import shorts2 as SH, scenecut as SC
    on(setting, monkeypatch, JAN5); core.store().append("Specials", [{"ts": core.iso(JAN5), "id": "SHX1", "kind": "short", "format": "D", "slate": "story:SF1.2", "turns": "story_scene_of=SF1;story_scene=2", "status": "MADE", "title": "t"}])
    assert SC.mark(next(r for r in SH._rows() if r.get("id") == "SHX1")) == ("SF1", "2") and [r["id"] for r in G.redrawn_shorts()] == ["SHX1"] and G.short_redrawn()

def test_the_money_and_the_drawing_read_one_cell_for_the_road(setting, monkeypatch):
    from whatifs import stagejob as SJ
    on(setting, monkeypatch, JAN5); monkeypatch.setattr(MT, "repo_public", lambda *a, **k: False); setting("REPO_VISIBILITY", "private"); setting("MOVERS", "modal,own")
    for cell, way, most in (("auto", "modal", "250"), ("modal", "modal", "250"), ("machines", "machines", "2000")):
        setting("STAGE_ROAD", cell); assert SJ.road({"id": "x"}) == way and dict(AI.cells(False, now=JAN5))["GITHUB_MONTH_MOST_INR"] == most and MT._stage_free() == (way == "modal"), cell
    setting("STAGE_ROAD", "auto"); setting("REPO_VISIBILITY", ""); assert not MT._stage_free()      # never read: counted, the careful side

def test_our_own_movement_is_the_drawing_and_costs_minutes_as_soon_as_the_code_is_private(setting, monkeypatch):
    """1 Jan 2027: its six machines fell into "base", and the month thought the films' drawing free because Modal once drew."""
    on(setting, monkeypatch, JAN5); setting("MOVERS", "own"); setting("OWN_MOVE_ON", "TRUE"); setting("STAGE_ROAD", "auto")
    setting("REPO_VISIBILITY", "private"); assert not MT._stage_free() and MT._need(MT._state(JAN5))["stage"] > 0
    setting("STAGE_ROAD", "modal"); assert not MT._stage_free()
    setting("REPO_VISIBILITY", "public"); assert MT._stage_free() and MT._need(MT._state(JAN5))["stage"] == 0


# no money lies idle (board L211): what the week's pace can no longer make is not kept to the month's end
def test_money_is_kept_only_for_the_long_films_the_pace_can_still_make(setting, monkeypatch):
    from whatifs import comicfilm as CF
    on(setting, monkeypatch, JAN1); setting("COMIC_FILMS_MONTH", "20"); pace = [3]; monkeypatch.setattr(CF, "week_most", lambda now: pace[0])
    assert (G.long_kept(JAN1), G.long_kept(T("2027-01-25 06:00")), G.long_kept(T("2027-01-31 06:00"))) == (14, 3, 1)
    slow = G.month_fit(20, 0, now=JAN1)["long_left"]; pace[0] = 5; assert G.long_kept(JAN1) == 20 and G.month_fit(20, 0, now=JAN1)["long_left"] == slow == 20      # what a count would cost is asked without the pace
    monkeypatch.setattr(CF, "week_most", lambda now: 1 / 0); assert G.long_kept(JAN1) == 20      # a pace nobody could read keeps the money of every film owed
