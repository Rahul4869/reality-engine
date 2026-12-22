"""YEARS K2 (22 Dec 2026): the month's split follows our own numbers - as many Shorts as the money pays with their motion in full (never over SHORTS_MONTH_TOP, one a day at most),
and the kind of video that brings 3 times or more per rupee leads by one small step a month. Offline, his Sheet on planted days."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, publicdoor as PD, ypp as YPP, years as Y
from whatifs.org import strategy as STR, levers as LV
from tests.years_kit import DAYS, make, z, T


@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()

def walk(year, day, n):
    """n days of the CEO's round: each move is written as the Execution Engine writes it (the cell, the row verified). [(key, new)]."""
    out = []; t = T(day)
    for i in range(n):
        now = year.at((t + dt.timedelta(days=i)).strftime("%Y-%m-%d")); c, _no = STR.next_move(now)
        if c is None: continue
        assert LV.check(LV.owner_of(c["key"]), c["key"], c["new"])["why"] == ""
        row, _m = STR.decide(c, now); STR._save(core.store(), row, state="verified"); core.set_setting(c["key"], c["new"]); year.fresh(); out.append((c["key"], c["new"]))
    return out

def of(moves, key): return [v for k, v in moves if k == key]


# ------------------------------------------------------------------ (a) the top: 27, and a week of at most one a day
def test_the_shorts_climb_while_the_money_pays_and_never_over_the_top(year, monkeypatch, setting):
    year.at("2027-02-01"); year.tapped(); setting("SHORT_MOTION_ON", "FALSE"); monkeypatch.setattr(G, "short_inr", lambda *a, **k: 314.0)
    m = walk(year, "2027-02-01", 45); assert of(m, "SHORTS_PER_MONTH") == ["14", "16", "18", "20", "22", "24", "26"] and of(m, "SHORTS_PER_WEEK") == ["4", "5", "6", "7"], m
    assert walk(year, "2027-03-25", 30) == [] and core.S("SHORTS_PER_MONTH") == "26"                    # 28 is over the top of 27, for ever


def test_the_top_is_a_cell(year, monkeypatch, setting):
    year.at("2027-02-01"); year.tapped(); monkeypatch.setattr(G, "short_inr", lambda *a, **k: 314.0); setting("SHORTS_MONTH_TOP", "18")
    assert of(walk(year, "2027-02-01", 45), "SHORTS_PER_MONTH") == ["14", "16", "18"]


@pytest.mark.parametrize("day", DAYS)
def test_more_shorts_never_cost_a_short_its_motion_nor_the_month_its_cap(year, day):
    """His tapped money at today's price of a Short (12 moving clips): the count stops where the next two would take clips from the others."""
    year.at(day); year.tapped(); clips = year.plan()["clips"]; walk(year, day[:8] + "01", 28); n = core.S("SHORTS_PER_MONTH", int)
    now = year.at("2029-08-01"); f = G.month_fit(G.max_long_videos(), n, now=now); assert 16 < n <= 20 and f["fits"] and year.plan()["clips"] == clips and year.plan()["cap"] == 13250, (n, f)


def test_without_his_tap_nothing_climbs(year):
    year.at("2027-02-01"); assert of(walk(year, "2027-02-01", 28), "SHORTS_PER_MONTH") == []


def test_while_his_push_runs_the_old_sixteen_holds(year, monkeypatch, setting):
    """January's count is the desk's one decision (push.jan_decide): a cell above it would overrule it."""
    year.at("2027-01-02"); year.tapped(); monkeypatch.setattr(G, "short_inr", lambda *a, **k: 100.0); setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31")
    assert of(walk(year, "2027-01-02", 28), "SHORTS_PER_MONTH") == ["14", "16"] and of(walk(year, "2027-02-01", 4), "SHORTS_PER_MONTH")[0] == "18"


def test_the_long_door_opens_and_the_shorts_give_back_what_would_thin_them(year, monkeypatch):
    """Twenty Shorts were right while one long video's money was kept; with four kept each Short would move for its opening alone."""
    year.at("2027-05-01"); year.tapped(); core.set_setting("SHORTS_PER_MONTH", "20"); core.set_setting("SHORTS_PER_WEEK", "5"); monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))
    year.at("2027-06-01"); assert year.plan()["clips"] < 5; m = walk(year, "2027-06-01", 40); assert of(m, "SHORTS_PER_MONTH") == ["18"], m
    year.at("2027-08-01"); assert year.plan()["clips"] >= 5


# ------------------------------------------------------------------ (b) which kind leads: the daily reading
class Tube:
    """YouTube's own 90 days by kind: minutes, subscribers gained and lost, counted views."""
    def __init__(self, mp): self.k = {}; self.refuse = False; mp.setattr(YPP, "_query", self.q)
    def q(self, start, end, metrics, dims="creatorContentType", currency=None):
        if self.refuse: return None
        if "estimatedRevenue" in metrics: return {"rows": []}
        col = {"estimatedMinutesWatched": "min", "subscribersGained": "subs", "subscribersLost": "lost", "engagedViews": "views"}
        return {"rows": [[{"short": "SHORTS", "long": "VIDEO_ON_DEMAND"}[k]] + [v.get(col[m], 0) for m in metrics.split(",")] for k, v in self.k.items()]}

@pytest.fixture
def tube(monkeypatch): return Tube(monkeypatch)

def films(year, now, shorts=10, longs=4, short_inr=300, long_inr=1200):
    """Ripe films of the last 90 days with their bills: Ladder and Analytics as the learning job leaves them."""
    st = core.store()
    for i in range(shorts):
        t = now - dt.timedelta(days=5 + 7 * i); sid = f"SH{t:%Y%m%d}{i}"
        st.append("Specials", [{"ts": z(t), "id": sid, "kind": "short", "format": "D", "yt_id": f"s{i}", "status": "LIVE"}])
        st.append("Ladder", [{"id": sid, "format": "D", "posted": z(t), "state": "POSTED", "evidence": "measured", "first": json.dumps({"engaged": 900, "views": 1200})}]); year.cost(sid, short_inr, t)
    for i in range(longs):
        t = now - dt.timedelta(days=30 + 7 * i); eid = f"EP{t:%Y%m%d}{i}"
        st.append("Episodes", [{"episode_id": eid, "slot_et": z(t), "status": "LIVE", "yt_id": f"l{i}", "draw_json": json.dumps({"format": "F1"})}])
        st.append("Analytics", [{"episode_id": eid, "ripe_at": z(t + dt.timedelta(days=28)), "ripe_views": "2500", "ripe_sec": "240"}]); year.cost(eid, long_inr, t)

def board(now, subs, hours, shorts, was=(0, 0, 0)):
    """Two rows of the Scoreboard, 28 days apart: the pace gate_days reads."""
    for t, v in ((now - dt.timedelta(days=28), was), (now, (subs, hours, shorts))):
        core.store().append("Scoreboard", [{"date": f"{t:%Y-%m-%d}", "subs": v[0], "hours": v[1], "shorts_90": v[2]}])


def test_the_kind_that_brings_three_times_per_rupee_leads_and_a_smaller_gap_is_chance(year, tube):
    now = year.at("2027-06-10"); films(year, now); board(now, 300, 100, 2900000, was=(250, 50, 1000000))      # subscribers are the furthest bar of the first tier: 200 to go at 50 in 28 days; the views are two days away
    tube.k = {"short": {"subs": 40, "views": 9000}, "long": {"subs": 40 * 1.6 * 3.1, "min": 60000}}      # rupees: 3,000 for Shorts, 4,800 for long videos
    r = Y.lead_keep(now); assert (r["phase"], r["unit"], r["kind"]) == ("BARS", "subs", "long") and 3.0 < r["x"] < 3.2, r
    tube.k["long"]["subs"] = 40 * 1.6 * 2.9; assert Y.lead_keep(now)["kind"] == ""
    tube.k["long"]["subs"] = 40 * 1.6 / 3.1; assert Y.lead_keep(now)["kind"] == "short"
    assert Y.lead(now) == "short" and Y.lead(now + dt.timedelta(days=9)) == ""                             # an old reading leads nothing


def test_too_few_ripe_films_or_too_few_subscribers_compare_nothing(year, tube):
    now = year.at("2027-06-10"); films(year, now, longs=2); board(now, 300, 100, 2900000, was=(250, 50, 1000000)); tube.k = {"short": {"subs": 40}, "long": {"subs": 900}}
    r = Y.lead_keep(now); assert r["kind"] == "" and "2 long" in r["why"], r
    films(year, now - dt.timedelta(days=1), shorts=0, longs=2); tube.k = {"short": {"subs": 1}, "long": {"subs": 9}}; assert Y.lead_keep(now)["kind"] == ""      # 9 against 1 is chance
    tube.refuse = True; before = core.S("LEAD_READ"); assert Y.lead_keep(now) is None and core.S("LEAD_READ") == before                                       # a refused day changes nothing


def test_on_the_road_of_views_or_hours_each_kind_counts_by_its_share_of_its_own_bar(year, tube):
    """Subscribers are there; the nearer of the two roads is the bar. Hours come from long videos, counted views from Shorts, each over its own bar."""
    now = year.at("2027-06-10"); films(year, now); board(now, 1500, 3100, 200000, was=(1400, 3000, 100000))      # the first tier is met, the full gate is not
    tube.k = {"short": {"views": 800000}, "long": {"min": 60 * 600}}                                       # 4% of 20M for Rs 3,000; 600 h of the 1,973 h that 90 days need (30%) for Rs 4,800
    r = Y.lead_keep(now); assert r["unit"] == "road" and r["kind"] == "long" and r["x"] == round((600 / (8000 * 90 / 365) / 4800) / (0.04 / 3000), 1), r


def test_once_income_is_read_two_months_running_the_rupee_decides(year, tube):
    now = year.at("2027-11-10"); films(year, now, shorts=20, longs=8); board(now, 1500, 9000, 200000); tube.k = {"short": {"views": 5}, "long": {"min": 5}}
    core.store().append("Revenue_Log", [{"month": m, "source": Y.SOURCE[k], "inr_received": v, "views": "1000"} for m in ("2027-09", "2027-10") for k, v in (("short", "100"), ("long", "900"))])
    r = Y.lead_keep(now); assert (r["phase"], r["unit"], r["kind"]) == ("EARNING", "income", "long"), r
    assert Y.phase(T("2027-11-02")) == "EARNING" and Y.phase(T("2028-03-10")) == "BARS"                     # October is asked for from the 5th; income gone = the bars again


# ------------------------------------------------------------------ the lead's one step a month
def leads(now, kind): core.set_setting("LEAD_READ", json.dumps({"day": f"{now:%Y-%m-%d}", "phase": "BARS", "unit": "subs", "kind": kind, "x": 3.4, "why": f"{kind} brings 3.4 times the new subscribers per rupee"}))

def led(year, day, n, kind):
    out = []
    for i in range(n):
        d = (T(day) + dt.timedelta(days=i)).strftime("%Y-%m-%d"); leads(year.at(d), kind); out += walk(year, d, 1)
    return out


def test_long_videos_lead_and_a_slot_waits_for_money_two_shorts_a_month_are_given_back(year, monkeypatch):
    """Three long videos where the calendar has four Saturdays, and a fourth would take clips from the Shorts: two Shorts make room, once in thirty days."""
    year.at("2027-06-01"); year.tapped(); monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long")); core.set_setting("STANDARD_MAX_LONG_PER_MONTH", "3"); monkeypatch.setattr(STR, "_slots_target", lambda now: {})
    core.set_setting("SHORTS_PER_MONTH", "16"); core.set_setting("SHORTS_PER_WEEK", "4"); year.fresh()
    assert of(led(year, "2027-06-01", 28, "long"), "SHORTS_PER_MONTH") == ["14"]                            # one step in thirty days, however long they lead
    r = next(r for r in core.store().rows("Decisions") if r["key"] == "SHORTS_PER_MONTH"); assert json.loads(r["numbers"])["lead"] == "long" and "3.4 times" in r["why"], r
    core.set_setting("SHORTS_PER_MONTH", "8"); core.set_setting("STANDARD_MAX_LONG_PER_MONTH", "1")
    monkeypatch.setattr(G, "month_whole", lambda *a, **k: {"fits": False, "clips": 3, "free_inr": 0}); assert of(led(year, "2027-09-01", 3, "long"), "SHORTS_PER_MONTH") == []      # never under 8, however little there is


def test_nobody_leads_nothing_is_given_back(year, monkeypatch):
    year.at("2027-06-01"); year.tapped(); monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long")); core.set_setting("SHORTS_PER_MONTH", "16"); core.set_setting("SHORTS_PER_WEEK", "4")
    assert of(led(year, "2027-06-01", 20, ""), "SHORTS_PER_MONTH") == []


def test_shorts_lead_and_stand_under_their_top_for_money_one_long_video_a_month_is_given_back(year, monkeypatch):
    year.at("2027-06-01"); year.tapped(); monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))
    m = led(year, "2027-06-01", 28, "short"); assert of(m, "STANDARD_MAX_LONG_PER_MONTH") == ["3"] and of(m, "SHORTS_PER_MONTH")[:1] == ["14"], m      # its money becomes Shorts by the rule that stands
    core.set_setting("STANDARD_MAX_LONG_PER_MONTH", "1"); assert of(led(year, "2027-08-01", 10, "short"), "STANDARD_MAX_LONG_PER_MONTH") == []              # never the last one


def test_a_shut_long_door_gives_no_long_video_back(year):
    year.at("2027-06-10"); year.tapped(); assert of(led(year, "2027-06-10", 10, "short"), "STANDARD_MAX_LONG_PER_MONTH") == []


def test_the_lever_table_holds_the_new_range():
    assert (LV.LEVERS["SHORTS_PER_WEEK"]["hi"], LV.LEVERS["SHORTS_PER_MONTH"]["hi"], LV.LEVERS["STANDARD_MAX_LONG_PER_MONTH"]["lo"]) == (7, 27, 1)


def test_the_daily_learning_job_reads_the_lead_and_writes_the_phase_on_the_scoreboard(year, tube):
    from whatifs import scoreboard as SB
    now = year.at("2027-06-10"); films(year, now); board(now - dt.timedelta(days=1), 300, 100, 2900000, was=(250, 50, 1000000)); tube.k = {"short": {"subs": 40}, "long": {"subs": 900}}
    SB.keep(); r = core.store().rows("Scoreboard")[-1]; assert r["date"] == "2027-06-10" and r["phase"] == "BARS"
    import inspect; from whatifs import manage as MG
    src = inspect.getsource(MG.learn); assert src.index("SB.keep()") < src.index("YR.lead_keep()")


# ------------------------------------------------------------------ (d) the long slot's subject: the thing viewers passed on, first
def ladder(i, v48, engaged, watched, subs, now, **kw):
    core.store().append("Ladder", [dict({"id": i, "topic": f"t{i}", "premise": f"what if {i}", "title": i, "format": "D", "posted": z(now - dt.timedelta(days=9)), "state": "READ", "evidence": "measured",
                                         "days": 3, "views": engaged * 2, "engaged": engaged, "watched": watched, "subs": subs, "shares": subs, "v48": v48}, **kw)])

def test_a_long_slot_takes_first_the_subject_whose_short_passed_the_first_test(year):
    from whatifs import ladder as LAD
    now = year.at("2027-06-10"); ladder("SHa", 950, 700, 96.0, 9, now); ladder("SHb", 1620, 650, 70.0, 1, now); ladder("SHc", 1510, 900, 80.0, 4, now)
    k, order = LAD.rank(LAD.candidates()); assert k == "measured" and [r["id"] for r, _w in order] == ["SHc", "SHb", "SHa"], order      # the two over 1,500 first, by the rule that stands; the third had the better rates
    assert "1,510 views at 48 hours" in order[0][1] and "at 48 hours" not in order[2][1]
    ladder("SHw", 9000, 10, 10.0, 0, now, multiple="6"); assert LAD.rank(LAD.candidates())[0] == "winner"                                  # a hit still comes first


# ------------------------------------------------------------------ the ladder's two lines: the niche's own numbers when they stand, else 900 and 1,500
def niche(views, day=10): return [{"id": f"n{i}", "kind": "short", f"v{day}": str(v)} for i, v in enumerate(views)]

def test_the_two_lines_follow_where_the_niches_shorts_really_stop(year, monkeypatch, setting):
    from whatifs import lifetime as LIFE
    year.at("2027-06-10"); rows = []; monkeypatch.setitem(core.TABS, "Niche_Shorts", ["id", "kind", "v1", "v2", "v10", "v14", "v20"]); st = core.store(); real = st.rows
    monkeypatch.setattr(st, "rows", lambda t: [dict(r) for r in rows] if t == "Niche_Shorts" else real(t))
    def lines(vs, **k): rows[:] = niche(vs, **k); LIFE._LINES.clear(); return LIFE.lines()
    assert lines([]) == (900, 1500)
    pile = [1200 + 30 * i for i in range(24)]; thin = [300, 420, 610, 800, 2300, 3100, 5000, 9000, 40000]                                      # 24 stop between 1,200 and 1,890
    a, b = lines(pile + thin); assert 1150 <= a <= 1200 and b == round(a * 1500 / 900 / 50) * 50, (a, b)
    assert LIFE.step({"2": [2.01, 1000]}, [], 3, 2.5)["step"] == 1                                                                            # the verdict on our own Shorts reads the same lines
    assert lines(pile[:19] + thin) == (900, 1500)                                                                                             # 19 Shorts are too few
    assert lines(pile + thin, day=2) == (900, 1500)                                                                                           # a Short two days old has not stopped yet
    assert lines([int(200 * 1.05 ** i) for i in range(80)] * 2) == (900, 1500)                                                                # evenly spread: no pile-up, nothing learned
    assert lines([20000 + i for i in range(60)]) == (900, 1500)                                                                               # outside half to double of the typed line: a fault, not a fact
    setting("NICHE_LINES_ON", "FALSE"); assert lines(pile + thin) == (900, 1500)


def test_the_learning_job_writes_the_shorts_measured_numbers_while_no_long_video_may_start(year):
    """Found by the live simulator (70 days, 66 Shorts, not one measured on the Ladder): only the long videos' gate wrote them, so with that door shut every rule about Shorts read nothing."""
    from whatifs import manage as MG
    now = year.at("2027-02-20"); st = core.store(); up = z(now - dt.timedelta(days=9)); assert G._long_shut()
    st.append("Specials", [{"ts": up, "id": "SH1", "kind": "short", "format": "D", "yt_id": "s1", "status": "POSTED", "made": up}])
    st.append("Ladder", [{"id": "SH1", "yt_id": "s1", "format": "D", "posted": up, "state": "POSTED"}])
    st.append("Analytics", [{"episode_id": "SH1", "yt_id": "s1", "pulled": z(now), "views": "1200", "engaged_views": "900", "days": "6", "first_json": json.dumps({"days": 3, "views": 700, "engaged": 500})}])
    assert STR.short_items() == []; MG.learn(); assert [(a, v) for a, _t, v in STR.short_items()] == [("D", 500.0)]
    assert next(r for r in core.store().rows("Ladder") if r["id"] == "SH1")["state"] == "READ"
    import inspect; src = inspect.getsource(MG.learn); assert src.index("BRN.daily()") < src.index("LAD.read()") < src.index("SB.keep()")                         # after the day's reading of YouTube, before all that judges it
