"""YEARS: 425 planted days (1 January 2027 to 29 February 2028) lived through the pipeline's own daily decisions, once with his money as it stands and once after his
Rs 20,000 tap, the owner silent throughout. The cadence, the split of the month, the money doors, the income reader, the lead between the kinds, the story orders and his monthly line are the real
ones; a film is a row with its bill, and YouTube and the model are planted: long videos shut until day 121; the running story order stops being tested on day 100 and again on day 260; long videos
bring five times as much per rupee from day 240; the first income is June's, corrected in July, after a week without an answer; the rate more than halves in September; November pays nothing."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, models as M, orders as ORD, publicdoor as PD, shorts2 as SH, years as Y, ypp as YPP
from whatifs.org import levers as LV, strategy as STR
from tests.test_years_k4 import HOUR, TELL, order
from tests.years_kit import make, z

WAYS = ("Follow one thing on the viewer's kitchen table through the whole change. The label is what is left of it, in parts out of ten. Begin with ten of ten, lose a part in every scene and say what "
        "took it. The last scene holds what nobody can take from the table, and why that matters to the person who sits there.")
D0 = dt.date(2027, 1, 1); DAYS = 425; OPEN = 121
def no(day): return (day.date() - D0).days
def mon(d): return (D0 + dt.timedelta(days=d)).strftime("%Y-%m")


class World:
    """YouTube as it answers on a day: what each kind brought in 90 days, and the income of a closed month."""
    def __init__(self, mp): self.now = None; self.refused = []; mp.setattr(YPP, "_query", self.q)
    def spent(self, since, till):
        out = {"short": 0.0, "long": 0.0}
        for r in core.store().rows("Cost_Log"):
            if since <= str(r["ts"])[:10] <= till: out["long" if str(r["episode_id"]).startswith("EP") else "short"] += float(r["inr"])
        return out
    def per(self, late): return {"short": 1.0, "long": 5.0 if late else 1.0}
    def income(self, m):
        """{kind: (rupees, views)} of a month: June is the first paid one, its figure is corrected on the 20th of July, the rate more than halves in September, November pays nothing."""
        n = (int(m[:4]) - 2027) * 12 + int(m[5:]); rate = 0.0 if n < 6 or n == 11 else 12.0 if n < 9 else 5.0
        got = {k: int(v * self.per(n >= 8)[k] * 100) for k, v in self.spent(m + "-01", m + "-31").items() if v}
        return {k: (v * rate / 1000 * (0.9 if n == 6 and self.now.day >= 20 else 1.0), v) for k, v in got.items() if n >= 6}
    def q(self, start, end, metrics, dims="creatorContentType", currency=None):
        d = no(self.now); K = {"short": "SHORTS", "long": "VIDEO_ON_DEMAND"}
        if 185 <= d < 192: self.refused.append(d); return None                                              # a week in July without an answer, over the day the income is first due
        if metrics == "estimatedRevenue,views": return {"rows": [[start[:7], K[k], round(inr, 2), v] for k, (inr, v) in self.income(start[:7]).items()]}
        if metrics == "estimatedRevenue":
            days = [self.now - dt.timedelta(days=k) for k in range(3, 24)]; m = {mk: sum(x[0] for x in self.income(mk).values()) for mk in {f"{t:%Y-%m}" for t in days}}
            return {"rows": [[f"{t:%Y-%m-%d}", m[f"{t:%Y-%m}"] / 30] for t in days]}
        got = {k: int(v * self.per(d >= 240)[k] / 20) for k, v in self.spent(start, end).items()}
        return {"rows": [[K[k]] + [{"subscribersGained": got[k], "estimatedMinutesWatched": got[k] * 60, "engagedViews": got[k] * 100}.get(m, 0) for m in metrics.split(",")] for k in got if got[k]]}


class Lived:
    """A year of days. Each day: the money check, the learning job's own calls in their order, one decision of the CEO, and whatever film is due."""
    def __init__(self, year, mp, tapped):
        self.y, self.w = year, World(mp); self.leads, self.said, self.moves, self.clips, self.turns, self.lines, self.modes, self.asks = {}, {}, [], [], [], {}, set(), []; self.tests = {}; self.refused = []
        year.at("2027-01-01")
        if tapped: year.tapped()
        self.first = year.plan(); mp.setattr(M, "ask", self.ask); self.cards = len(year.cards())
        mp.setattr(PD, "JUDGED_KINDS", ("short",)); self.mp = mp
    def ask(self, role, *a, **k):
        d = no(self.w.now); self.asks.append((d, role)); return {"orders": [order(WAYS, look="anime"), order(TELL if d < 200 else HOUR)]}
    def tested(self, tid, d):
        """The planted taste of YouTube: how many of ten Shorts of an order it tests."""
        if tid == "": return 5 if d < 100 or 170 <= d < 260 else 1
        return 0 if d < 230 else 8
    def film(self, now, eid, kind, inr, **kw):
        st = core.store(); self.y.cost(eid, round(inr, 2), now); up = z(now)
        if kind == "short":
            st.append("Specials", [dict({"ts": up, "id": eid, "kind": "short", "format": "D", "status": "POSTED", "made": "YES", "yt_id": f"y{eid}"}, **kw)])
            tid = kw.get("telling", ""); n = self.tests[tid] = self.tests.get(tid, 0) + 1; k = self.tested(tid, no(now)); hit = n * k // 10 > (n - 1) * k // 10
            st.append("Ladder", [{"id": eid, "format": "D", "posted": up, "state": "POSTED", "evidence": "measured", "first": json.dumps({"engaged": 900, "views": 1200})}])
            st.append("Lifetime", [{"yt_id": f"y{eid}", "video_key": eid, "kind": "short", "published": up, "marks": json.dumps({"2": [2.0, 2400 if hit else 300]}), "days": "[]", "covered": 5}])
        else:
            st.append("Episodes", [{"episode_id": eid, "slot_et": up, "status": "LIVE", "yt_id": f"y{eid}", "draw_json": json.dumps({"format": "F1"})}])
            st.append("Analytics", [{"episode_id": eid, "ripe_at": z(now + dt.timedelta(days=28)), "ripe_views": "2500", "ripe_sec": "240"}])
    def day(self, d):
        now = self.w.now = self.y.at((D0 + dt.timedelta(days=d)).isoformat()); st = core.store()
        if d == OPEN: self.mp.setattr(PD, "JUDGED_KINDS", ("short", "long"))
        if d % 7 == 0: st.append("Scoreboard", [{"date": f"{now:%Y-%m-%d}", "subs": 100 + 2 * d, "hours": d, "shorts_90": 4000 * d}])
        Y.income_keep(now); ORD.daily(now); g = Y.lead_keep(now)
        if g: self.leads[d] = (g["phase"], g["unit"], g["kind"])
        for w in Y.watch(now): self.said.setdefault(w, d)
        if now.day in (1, 12): self.lines[f"{now:%m-%d}"] = Y.line_keep(now)
        c = STR.next_move(now)[0] if now.weekday() in (0, 3) else None      # it is asked every day in life; twice a week keeps the test short and only slows a climb by days
        if c:
            assert LV.check(LV.owner_of(c["key"]), c["key"], c["new"])["why"] == "", c
            row, _m = STR.decide(c, now); STR._save(st, row, state="verified"); core.set_setting(c["key"], c["new"]); self.moves.append((d, c["key"], c["new"])); self.y.fresh()
        mk = f"{now:%Y-%m}"; longs = [e for e in st.rows("Episodes") if str(e["slot_et"]).startswith(mk)]; n = G.plan_parts()["n_long"] if not G._long_shut() else 0
        if len(longs) < n and now.day >= 2 + 7 * len(longs) and self.door(d, "long", G.can_start_episode()): self.film(now, f"EP{now:%Y%m%d}", "long", G.full_episode_inr())
        if SH.cadence(now)[0] and self.door(d, "short", SH._budget_ok(G.short_inr(), now)):
            self.clips.append((d, G.motion_clips())); tid = ORD.turn("D"); self.turns.append((d, tid)); self.film(now, f"SH{now:%Y%m%d}1200", "short", G.short_inr(), telling=tid)
        spent = sum(float(r["inr"]) for r in st.rows("Cost_Log") if str(r["ts"]).startswith(mk)); assert spent <= G.cap_inr(), (d, spent, G.cap_inr())
        self.modes.add(G.budget_mode())
    def door(self, d, kind, said):
        """The real money doors, asked before every film; what they refuse is kept."""
        if not said[0]: self.refused.append((d, kind))
        return said[0]
    def shorts(self, m): return sum(1 for d, _t in self.turns if mon(d) == m)
    def longs(self, m): return sum(1 for e in core.store().rows("Episodes") if str(e["slot_et"]).startswith(m))
    def cell(self, key): return [(d, v) for d, k, v in self.moves if k == key]


@pytest.fixture
def lived(setting, monkeypatch, request):
    y = make(setting, monkeypatch); x = Lived(y, monkeypatch, request.param)
    for d in range(DAYS): x.day(d)
    yield x
    y.stop()


@pytest.mark.parametrize("lived", [True, False], indirect=True, ids=["tapped", "untapped"])
def test_a_year_without_a_hand(lived):
    x = lived; tapped = x.first["cap"] > 10000; st = core.store(); months = [mon(d) for d in range(0, DAYS) if (D0 + dt.timedelta(days=d)).day == 1]
    # the income: read by itself, one row a kind and month, June corrected, November's nothing written down as nothing - and the mode, so the plan, never followed it
    rows = {(r["month"], r["source"]): float(r["inr_received"]) for r in st.rows("Revenue_Log")}; months_ = {m for m, _s in rows}; assert len(rows) == len(st.rows("Revenue_Log")) == 2 * 8 and min(months_) == "2027-06" and x.modes == {"standard"}
    assert len(x.w.refused) >= 7 and all(v == 0 for (m, _s), v in rows.items() if m == "2027-11"); x.w.now = dt.datetime(2027, 7, 21, tzinfo=dt.timezone.utc)
    assert sum(v for (m, _s), v in rows.items() if m == "2027-06") == pytest.approx(sum(a for a, _v in x.w.income("2027-06").values()), abs=0.05)
    assert "read as earned" in x.lines["06-12"] and " was earned (YouTube's estimate)" in x.lines["07-12"] and "Shorts paid Rs 5.00 per 1,000 views in September 2027, against Rs 11.60 in the three months before" in x.lines["10-12"] and "Nothing was earned for 14 days" in " ".join(x.said)
    # the goal: the bars until two months running earned, then the income, and back to the bars when it stopped
    assert {v[0] for d, v in x.leads.items() if d < 210} == {"BARS"} and x.leads[230][:2] == ("EARNING", "income") and x.leads[320] == ("EARNING", "income", "long") and x.leads[345][0] == "BARS"
    assert all(t.isascii() and "?" not in t for t in x.lines.values())
    assert [x.longs(m) for m in months[:4]] == [0] * 4 and all(x.longs(m) >= 4 for m in months[4:13])
    if tapped:
        assert [x.shorts(m) for m in months[1:4]] == [20, 20, 20] and {c for d, c in x.clips if 31 <= d < OPEN} == {12}, x.moves      # the shut door's money: eight more Shorts a month, and not one moving clip less
        assert all(x.shorts(m) >= 8 for m in months[4:13]) and {c for d, c in x.clips if 260 <= d < 365} >= {12} and min(c for d, c in x.clips if d >= 170) >= 8 and not x.refused      # the long videos take theirs back, two Shorts at a time
        # the story orders: tired on day 121 and again after day 260; the first other order was no better, the second leads; a look the model added was refused
        f = {r["id"]: r for r in st.rows("Forms")}; assert [d >= 100 for d, _r in x.asks] == [True, True] and 100 < x.asks[0][0] < 170 and x.asks[1][0] > 260
        assert f["T1"]["telling"] == TELL and f["T1"]["lead"] == "" and f["T1"]["state"] == "alive" and f["T2"]["telling"] == HOUR and (f["T2"]["state"], f["T2"]["lead"]) == ("alive", "YES"), f
        assert {t for _d, t in x.turns} == {"", "T1", "T2"}
    else:
        assert not x.cell("SHORTS_PER_MONTH") and all(x.shorts(m) == 12 for m in months[2:4]) and not x.asks                                # nothing climbs, nothing is asked of a model
        assert all(x.shorts(m) <= 4 for m in months[5:13]) and "(its money pays " in x.lines["07-01"]                                   # NOT mended here, it is main's own: the open long door starves his untapped month, and his line says so


def test_the_tired_order_stands_as_data_for_the_live_simulator():
    from tools import livesim_years as LY
    v = LY.LIVES["y"]["views"]; got = lambda day: [v(None, None, {"sha": f"{i:064x}"}, LY.START + day * 86400) for i in range(60)]
    assert 20 <= sum(x >= 3000 for x in got(34.9)) <= 40 and set(got(34.9)) == {500, 4000} and set(got(35)) == {300}      # half its views come in two days: 4,000 is tested, 500 is not
