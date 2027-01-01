"""The plan compared with the facts once a day (26 Dec 2026, whatifs/facts.py), and the mix of long films and Shorts by the minutes watched for a rupee. All offline."""
import ast, datetime as dt, json, os, sys
import pytest
from whatifs import comicfilm as CF, comicidea as CI, core, governor as G, lifetime as LIFE, quietday as QD, setfilm as SF, stagejob as SJ, storyshort as ST, unwatched as UNW

UTC = dt.timezone.utc
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
JAN5 = T("2027-01-05 09:41")

def F():
    from whatifs import facts
    return facts

@pytest.fixture
def world(setting, monkeypatch):
    """Long films first, a January with money, a clock the test moves; the doors to paid work only note that they were asked."""
    now, asked = [JAN5], []
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SET_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("PAUSED", "FALSE"), ("BUDGET_FLOOR_INR", "13250"),
                 ("BUDGET_CEILING_INR", "13250"), ("USD_INR", "117.9"), ("REPO_VISIBILITY", "public"),
                 ("COMIC_WEEK_FIRST", "3"), ("COMIC_WEEK_THEN", "5"), ("SHORTS_BESIDE_LONG", "20")): setting(k, v)      # the pace and the top these tests count with; they ship as 6, 7 and 75 since 1 Jan 2027 (20 to 25 films a month, three Shorts a film)
    F()
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]: monkeypatch.setattr(m, "now_utc", lambda: now[0])
    monkeypatch.setattr(SF, "start", lambda *a, **k: asked.append("film") or True)
    monkeypatch.setattr(CI, "weekly", lambda *a, **k: asked.append("ideas"))
    monkeypatch.setattr(QD, "_preprod", lambda *a, **k: asked.append("paper") or True)
    core._base["v"] = None
    return type("W", (), {"now": now, "asked": asked})

def run(w, when=None):
    if when: w.now[0] = when
    core._base["v"] = None
    return {int(r["pair"]): r for r in F().daily(w.now[0])}

def lines(part=""): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("facts|" + part)]

def pay(ep, inr, when):
    core.store().append("Cost_Log", [{"ts": core.iso(when), "episode_id": ep, "item": "image", "provider": "google", "inr": inr, "basis": "logged"}]); core._base["v"] = None

def paper(fid, when, how="made"):
    core.store().append(ST.TAB, [{"ts": core.iso(when), "kind": CF.PAPER, "id": fid, "short_id": f"{how}: {fid}" if how else "",
                                  "json": json.dumps({"id": fid, "title": fid, "step": "check", "begun": core.iso(when), "closed": core.iso(when) if how else ""})}])

def film(fid, inr, when):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(when), "status": "POSTED", "sec": 600}]); pay(fid, inr, when)

def short(sid, inr, when):
    core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(when), "status": "POSTED", "made": core.iso(when), "sec": 30}]); pay(sid, inr, when)


# ------------------------------------------------------------------ 1 to 3: the kept price of a film
def test_1_the_kept_price_follows_three_films_and_never_passes_the_stop(world):
    for i, inr in enumerate((280.0, 300.0, 290.0)): film(f"SC{i}", inr, JAN5 - dt.timedelta(days=3 - i))
    G.keeps_write(); got = run(world)
    assert "Rs 330" in got[1]["plan"] and all(x in got[1]["fact"] for x in ("280", "300", "290"))
    film("SC3", 600.0, JAN5); G.keeps_write(); got = run(world, JAN5 + dt.timedelta(days=1))
    assert "kept Rs 450" in got[1]["plan"] and core.S("COMIC_FILM_MAX_INR", float) == 450 and len(lines("price1|")) == 1      # told: it rose over Rs 350

def test_2_with_no_film_yet_the_stop_is_kept(world):
    got = run(world)
    assert "kept Rs 450" in got[1]["plan"] and got[1]["fact"] == "no long film yet" and not lines("price1|")

def test_3_at_a_cheaper_keep_the_same_money_begins_more_films(world, setting):
    setting("BUDGET_FLOOR_INR", "5000"); setting("BUDGET_CEILING_INR", "5000"); setting("COMIC_KEEP_INR", "330")
    cheap = UNW.long_planned(); assert "kept Rs 330" in run(world)[1]["plan"]
    setting("COMIC_KEEP_INR", "450")
    assert cheap > UNW.long_planned() > 0


# ------------------------------------------------------------------ 4 and 5: the pace, and the machines
def test_4_three_first_try_passes_make_five_a_week_and_one_given_up_three_again(world):
    assert "3 a week" in run(world)[3]["fact"] and not lines("pace|")
    for i in range(3): paper(f"SC{i}", JAN5 - dt.timedelta(days=2, hours=i))
    assert "5 a week" in run(world, JAN5 + dt.timedelta(days=1))[3]["fact"] and len(lines("pace|")) == 1
    paper("SC9", JAN5 + dt.timedelta(days=1), how="none")
    assert "3 a week" in run(world, JAN5 + dt.timedelta(days=2))[3]["fact"] and len(lines("pace|")) == 2

def machines(setting, now, used, stage=5.0):
    setting("MACHINE_TIME_STATE", json.dumps({"m": f"{now:%Y-%m}", "day": f"{now:%Y-%m-%d}", "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0, "stage": 0.0}, "days": {},
                                              "live": 0.0, "avg": {"produce": [], "short": [], "checks": [], "stage": [stage]}, "at": core.iso(now), "behind": False, "err": "", "last": {}}))

def modal(usd, now): core.store().append("Free_Motion", [{"run": "r1", "month": f"{now:%Y-%m}", "ts": core.iso(now), "state": "closed", "usd": usd}])

def test_5_without_room_on_github_the_drawing_goes_to_modal_and_with_neither_films_wait(world, setting):
    setting("REPO_VISIBILITY", "private"); setting("MACHINE_LIMIT_USD", "100"); setting("GITHUB_MONTH_MOST_INR", "2000"); setting("COMIC_FILMS_MONTH", "2")
    machines(setting, JAN5, 18.9)                                    # 12 + 2000/117.9 = 28.96: USD 10 is left, two films at USD 5
    run(world); assert core.S("STAGE_ROAD") == "auto"
    setting("COMIC_FILMS_MONTH", "3"); machines(setting, JAN5 + dt.timedelta(days=1), 18.9)
    got = run(world, JAN5 + dt.timedelta(days=1))
    assert core.S("STAGE_ROAD") == "modal" and SJ.road({"rounds": 0}) == "modal" and "Modal" in got[11]["done"] and not lines("wait|")
    modal(27.0, JAN5); machines(setting, JAN5 + dt.timedelta(days=2), 18.9)
    got = run(world, JAN5 + dt.timedelta(days=2))
    assert "wait" in got[12]["done"] and len(lines("wait|")) == 1
    machines(setting, JAN5 + dt.timedelta(days=3), 18.9); run(world, JAN5 + dt.timedelta(days=3))
    assert len(lines("wait|")) == 1 and core.S("BUDGET_CEILING_INR") == "13250" and core.S("GITHUB_MONTH_MOST_INR") == "2000"

def test_6_only_the_cells_of_the_closed_list_are_written():
    f = F(); tree = ast.parse(open(f.__file__, encoding="utf-8").read())
    def calls(node, name): return [c for c in ast.walk(node) if isinstance(c, ast.Call) and getattr(c.func, "id", getattr(c.func, "attr", "")) == name]
    put = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_put")
    assert len(calls(tree, "set_setting")) == len(calls(put, "set_setting")) == 1
    with pytest.raises(ValueError): f._put("BUDGET_CEILING_INR", "99999")
    assert not set(f.MAY_WRITE) & {"BUDGET_FLOOR_INR", "BUDGET_CEILING_INR", "BUDGET_ALL_IN_INR", "GITHUB_MONTH_MOST_INR", "COMIC_FILM_MAX_INR", "MACHINE_LIMIT_USD", "ELEVEN_MONTH_USD",
                                   "STORY_FILM_MAX_INR", "COMIC_FILMS_MONTH", "SHORTS_BESIDE_LONG", "FREE_MOTION_USD_MONTH", "STAGE_WHERE", "PAUSED"}

def test_7_a_value_he_typed_survives_ten_days(world, setting):
    setting("REPO_VISIBILITY", "private"); setting("MACHINE_LIMIT_USD", "100"); setting("STAGE_ROAD", "machines"); setting("FACTS_OVER", "never")
    for i in range(10):
        day = JAN5 + dt.timedelta(days=i); machines(setting, day, 60.0); got = run(world, day)
    assert core.S("STAGE_ROAD") == "machines" and core.S("FACTS_OVER") == "never" and "his" in got[11]["done"]

def test_8_in_a_pause_nothing_is_read_or_written(world, setting, monkeypatch):
    setting("PAUSED", "TRUE"); st = core.store(); seen = []
    for name in ("rows", "append", "update"):
        real = getattr(type(st), name)
        def spy(self, tab, *a, _real=real, _name=name, **k):
            if tab != "Settings": seen.append((_name, tab))
            return _real(self, tab, *a, **k)
        monkeypatch.setattr(type(st), name, spy)
    assert F().daily(JAN5) == [] and seen == [] and world.asked == []

def test_9_a_tab_that_raises_is_not_read_and_the_other_pairs_run(world, monkeypatch):
    st = core.store(); real = type(st).rows
    def rows(self, tab):
        if tab == LIFE.TAB: raise RuntimeError("the tab is broken")
        return real(self, tab)
    monkeypatch.setattr(type(st), "rows", rows)
    got = run(world)
    assert sorted(got) == list(range(1, 15)) and got[14]["done"] == "not read" and all(got[n]["done"] != "not read" for n in range(1, 14))
    run(world, JAN5 + dt.timedelta(days=1)); assert not lines("unread|")
    run(world, JAN5 + dt.timedelta(days=2)); assert len(lines("unread|")) == 1
    run(world, JAN5 + dt.timedelta(days=3)); assert len(lines("unread|")) == 1


# ------------------------------------------------------------------ 10 and 11: a whole January
def january(world, setting, with_facts):
    setting("MACHINE_LIMIT_USD", "100"); setting("CLAUDE_CREDIT_LINES", '[{"usd":200,"from":"2026-12-10","until":"2027-01-10"}]')
    for i in range(12): core.store().append(ST.TAB, [{"ts": core.iso(T("2026-12-30 06:00")), "kind": CF.IDEA, "id": f"CI{i}", "json": json.dumps({"state": "waiting", "title": f"t{i}"})}])
    made = 0
    for d in range(1, 32):
        now = T(f"2027-01-{d:02d} 09:41"); world.now[0] = now; core._base["v"] = None
        if d == 10: setting("REPO_VISIBILITY", "private")
        machines(setting, now, 2.0 + d / 10, 0.3)
        if CF.room(now) and G.remaining_inr() >= 300: made += 1; fid = f"SC{d:02d}"; paper(fid, now); film(fid, 300.0, now)
        if G.remaining_inr() >= 30: short(f"SH{d:02d}", 30.0, now)
        if with_facts: run(world)
        core._base["v"] = None
        assert G.own_spend_inr(now) <= G.cap_inr(), d
    return made

def test_10_a_january_never_passes_the_cap_holds_no_film_back_and_says_little(world, setting):
    made = january(world, setting, True)
    assert 0 < len(lines()) <= 6, [r["dedupe_key"] for r in lines()]
    assert made == CF.begun(T("2027-01-31 23:00")) and made >= 18      # 3 in the first week, then 5 a week, never over the top of 20
    assert not core.S("MIX_LONG") and not core.S("MIX_SHORT")

def test_11_a_second_run_on_the_same_day_writes_nothing(world):
    assert run(world); n = len(core.store().rows(F().TAB)); asked = list(world.asked)
    assert F().daily(JAN5 + dt.timedelta(hours=5)) == [] and len(core.store().rows(F().TAB)) == n and world.asked == asked

def test_over_the_line_only_begun_films_go_on_until_the_line_is_met(world):
    pay("", 4000.0, JAN5)                                            # the line of 5 January is Rs 2,137
    got = run(world)
    assert "new films go by their date" in got[6]["done"] and CF.room(JAN5)      # job 95 (3): the month's cap has room for a film, so the day line stops none
    later = T("2027-01-11 09:41"); got = run(world, later)           # the line of the 11th is Rs 4,702: met
    assert got[6]["done"] == "nothing" and CF.room(later)


def test_a_short_stock_runs_the_ideas_round_and_the_writing_ahead_early_and_tells_of_an_empty_one(world):
    got = run(world)
    assert world.asked.count("ideas") == 1 and "paper" in world.asked and got[7]["plan"].startswith("6 waiting") and len(lines("stock|")) == 1

def test_a_figure_that_cannot_be_read_is_not_counted_as_nothing(world):
    month(FEB); watched("BAD", 1, "long", 150, FEB); pay("BAD0", "12 rupees", JAN5)          # an older month's row without a number
    fact = run(world, FEB)[15]["fact"]
    assert "long films: 5.00 minutes a rupee (median of 5)" in fact, fact      # BAD0 has a film's row of Rs 300 and one without a number: left out


# ------------------------------------------------------------------ 15: the mix by minutes watched for a rupee
def watched(prefix, n, kind, full, when, views=800, inr=None):
    """n films public 17 days before `when`; `full` whole watches in their first seven days."""
    pub = when - dt.timedelta(days=17)
    for i in range(n):
        fid = f"{prefix}{i}"; (film if kind == "long" else short)(fid, inr or (300.0 if kind == "long" else 30.0), pub)
        core.store().append(LIFE.TAB, [{"yt_id": "y" + fid, "video_key": fid, "kind": kind, "published": core.iso(pub), "covered": 14, "marks": json.dumps({"2": [2.0, views]}),
                                        "days": json.dumps([[0, views, views, full, 0, 0]])}])

def month(when, long_full=150, short_full=100, tag=""):
    watched(f"L{tag}{when:%m}", 5, "long", long_full, when); watched(f"S{tag}{when:%m}", 5, "short", short_full, when)      # long: 5 minutes a rupee at 150; Short: 1.67 at 100

FEB, MAR, APR, MAY, JUN = (T(f"2027-{m:02d}-01 09:41") for m in (2, 3, 4, 5, 6))

def test_15_too_few_films_move_nothing(world):
    watched("L", 4, "long", 150, FEB); watched("S", 5, "short", 100, FEB)
    got = run(world, FEB)
    assert "too few" in got[15]["done"] and "4 long films" in got[15]["fact"] and not core.S("MIX_LONG") and not core.S("MIX_SHORT")

def test_15_one_hit_makes_the_difference_and_nothing_moves(world, setting):
    setting("FACTS_STATE", json.dumps({"mix": {"looks": 9}}))
    month(FEB); watched("HIT", 1, "long", 150, FEB, views=25000)
    got = run(world, FEB)
    assert "hit" in got[15]["done"] and not core.S("MIX_SHORT")
    assert "minutes a rupee" in got[15]["fact"] and "Shorts" in got[15]["fact"] and "passed 1,500" in got[15]["fact"]      # the row says both

def test_15_the_first_three_months_it_only_writes_what_it_would_do(world):
    for when in (FEB, MAR, APR):
        month(when); got = run(world, when)
        assert "would move" in got[15]["done"] and not core.S("MIX_LONG") and not core.S("MIX_SHORT")
        assert G.shorts_plan(when) == 20 and G.max_long_videos() == 20
    month(MAY); got = run(world, MAY)
    assert core.S("MIX_SHORT") == "18" and G.shorts_plan(MAY) == 18 and G.max_long_videos() == 20

def test_15_one_step_and_back(world, setting):
    setting("FACTS_STATE", json.dumps({"mix": {"looks": 3}}))
    month(MAY); run(world, MAY)
    assert core.S("MIX_SHORT") == "18" and not core.S("MIX_LONG") and core.S("SHORTS_BESIDE_LONG") == "20"
    month(JUN, long_full=10, short_full=100); got = run(world, JUN)           # the next month says the opposite: long 0.33, Short 1.67
    assert "given back" in got[15]["done"] and not core.S("MIX_SHORT") and not core.S("MIX_LONG") and G.shorts_plan(JUN) == 20


def test_the_first_days_of_a_month_count_the_films_begun_in_the_week_before_it(world):
    """30 Dec 2026: a practice life with five long films out by 5 January was told "2 behind", because its films were begun in the last week of December."""
    for i, d in enumerate((27, 29, 31)): paper(f"SD{i}", T(f"2026-12-{d} 08:00"))
    run(world); assert not lines("films|"), lines("films|")
    core.store().append(ST.TAB, [{"ts": core.iso(T("2027-01-20 08:00")), "kind": CF.PAPER, "id": "SX", "short_id": "made: SX", "json": json.dumps({"id": "SX", "title": "SX", "step": "check", "begun": core.iso(T("2027-01-20 08:00")), "closed": core.iso(T("2027-01-20 08:00"))})}])
    run(world, T("2027-01-21 09:41")); assert lines("films|")      # later in the month only this month's films count: one of many is told


def test_with_no_film_at_all_the_first_days_still_say_so(world):
    run(world, T("2027-01-05 09:41")); assert lines("films|")
