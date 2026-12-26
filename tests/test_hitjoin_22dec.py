"""The hit join (the desk's ruling of 22 Dec 2026, his item 640): a hit gets its 7 follow-ups in 7 to 9 days, one a day. The PLANNED Shorts are
counted: the next planned Short that is due tells the follow-up's subject and is paid as the planned Short it is; only a day with no planned Short due
pays an extra one, through the money door as before. Walked hour by hour through the real shorts2.run - its order, cadence and money questions are the
live ones; only the writing and the making after them are planted, and what a Short costs is the money check's own figure."""
import datetime as dt, json
import pytest
from tests.test_s1d_look import _png, calibrated
from tests.test_v12_ladder import _quiet
from whatifs import core, breakout as BRK, governor as G, ladder as LAD, makeup as MU, push as PU, shorts2 as SH

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def rows(tab="Specials"): return core.store().rows(tab)
SHORT_INR = 515.0        # one Short as the hit report counted it (DUET/REPORT_HIT.md: its papers say Rs 478 to 553), against the money check's own Rs 310 to 371
def dear(monkeypatch):
    """The harder money: every question is asked with SHORT_INR and every planted Short costs it."""
    monkeypatch.setattr(SH, "est_inr", lambda fmt, pl=None: SHORT_INR); monkeypatch.setattr(G, "short_inr", lambda: SHORT_INR)
def spent(mk): return round(sum(float(r["inr"]) for r in rows("Cost_Log") if str(r["ts"]).startswith(mk)))

class Started(BaseException):
    """Raised by the first step after every question a start asks: the Short's row is on record, nothing is paid yet."""

class World:
    """The clock, the walk and the planted ends of the Shorts it starts."""
    def __init__(self): self.now = T("2026-12-01 00:00"); self.ends = {}; self.topics = {}
    def end(self, row):
        """How the live run ends a Short that was made: paid, on record, the order closed, its bench row used."""
        from whatifs import premise as PRM
        st = core.store(); n = len([r for r in rows() if r["id"] == row["id"]]); assert n == 1
        how = self.ends.pop(len(self.topics), "POSTED")                 # ends = {the how-manieth Short started: its status}
        held = how.startswith("HELD (short")
        st.append("Cost_Log", [{"ts": core.iso(self.now), "episode_id": row["id"], "item": "short", "provider": "fal", "units": 1, "inr": 5 if held else SH.est_inr(row["format"])}])
        st.update("Specials", "id", row["id"], {"status": how, "made": "" if held else core.iso(self.now), "title": "T " + row["id"]})
        key = self.topics[row["id"]].get("follow_of")
        if held and key: LAD.order_tried(key, "held at the short gate (short_open)", self.now)
        if not held:
            PRM.bench_mark_used(row["id"], row["premise"])
            if key: LAD.order_done(key, row["id"], self.now)
    def walk(self, start, days, at=None):
        """Every hour from `start`: shorts2.run as the tick calls it. at = {hour: what happens then}. Returns [(hour, kind, id)] of the Shorts started."""
        out = []
        for h in range(int(days * 24)):
            self.now = start + dt.timedelta(hours=h)
            core._base["v"] = None                                      # every tick is a job of its own: the month's spend is read again
            if at and h in at: at[h]()
            if not 1 <= self.now.hour < 19: continue                    # 00:30 to 06:30 India time: shorts2.due says no before SHORTS_START_HOUR_IST
            try: SH.run(publish=False, now=self.now)
            except Started:
                row = rows()[-1]; out.append((h, row["id"][:3] if SH._followup(row) else "SH", row["id"])); self.end(row)
        return out

@pytest.fixture
def world(monkeypatch, tmp_path, setting):
    """The shipped cells, his push's money written by its own Start, form D's judge proven, forty judged premises on the bench, no launch slate."""
    from tests import conftest as CT
    from whatifs.org import runner as ORG
    w = World(); _quiet(monkeypatch)
    for name in dir(CT):
        if name.startswith("OLD_") and isinstance(getattr(CT, name), dict):
            for k in getattr(CT, name):
                if k in core.DEFAULTS and not k.endswith("_DONE"): setting(k, core.DEFAULTS[k][0])
    setting("TOPIC_ROAD_ON", "FALSE")                                   # list 2, row 4: these walks count Shorts and rupees; no live hit of others stands in this world
    setting("LADDER_ON", core.DEFAULTS["LADDER_ON"][0]); setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); calibrated("D")
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "premise": f"What if thing {i} vanished?", "headline": f"thing {i}", "family": "F09_space_visitors" if i % 3 else "F10_food_chain", "status": "READY",
                                           "claude_score": 9, "gemini_score": 9, "combined": 9 - i / 100, "added": core.iso(), "src": "original"} for i in range(60)])
    def work(dept, trigger, ep, fn, **k): w.topics[ep] = w.topic; raise Started(ep)
    monkeypatch.setattr(ORG, "work", work)
    real = SH.pick_topic
    def pick(*a, **k): w.topic = real(*a, **k); return w.topic
    monkeypatch.setattr(SH, "pick_topic", pick)
    import sys
    true_now, clock = core.now_utc, lambda: w.now
    for name, m in list(sys.modules.items()):
        if name.startswith("whatifs") and getattr(m, "now_utc", None) is not None: monkeypatch.setattr(m, "now_utc", clock)
    yield w
    for name, m in list(sys.modules.items()):      # a module first imported inside the test bound this clock, and monkeypatch never set it: it would keep it for every later test of the process
        if name.startswith("whatifs") and getattr(m, "now_utc", None) is clock: m.now_utc = true_now

@pytest.fixture
def push_january(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). The tests that ask for this hold what a hit does while the push runs, in the January they were written with."""
    monkeypatch.setattr(PU, "LAST_MONTH", "2027-01")

def hit(w):
    """The tick finds one of the month's own Shorts at 20,000 views (breakout.monitor's order): the newest one made at least 9 hours ago - with none yet,
    one of ten days ago. Its id is w.hit."""
    def go():
        old = [r for r in rows() if SH._made(r) and not SH._followup(r) and (w.now - core.parse_iso(r["ts"])).total_seconds() >= 9 * 3600]
        if not old:
            t = core.iso(w.now - dt.timedelta(days=10)); core.store().append("Specials", [{"ts": t, "id": "SHOLD", "kind": "short", "format": "D", "status": "POSTED", "made": t, "premise": "an old one"}])
        w.hit = old[-1]["id"] if old else "SHOLD"
        core.store().update("Specials", "id", w.hit, {"premise": "What if the Moon left?", "title": "What if the Moon LEFT?", "script": "One line.\nTwo lines."})
        LAD.order_followup(w.hit, "yt" + w.hit, 20000, None, 9, w.now)
    return go

# ------------------------------------------------------------------ the six cases of the ruling, walked hour by hour
JAN, HIT_JAN, DEC, HIT_DEC = T("2027-01-01 00:00"), T("2027-01-05 06:00"), T("2026-12-24 00:00"), T("2026-12-27 06:00")

def follow(): return [r for r in rows() if (SH._followup(r) or r.get("follow_of")) and SH._made(r)]
def days_after(t0, rs): return [round((core.parse_iso(r["ts"]) - t0).total_seconds() / 86400, 1) for r in rs]
def india(r):
    from whatifs.notify import IST
    return core.parse_iso(r["ts"]).astimezone(IST).date()
def planned(mk): return sum(1 for r in rows() if str(r["ts"]).startswith(mk) and not SH._followup(r) and SH._made(r))

def case(w, start, days, t_hit=None, push=True, more=None):
    """One walk: his push started (or not), the hit found at t_hit, `more` = {hours after the hit: what happens}. The follow-ups made, oldest first."""
    w.now = start
    if push: PU.start(start)
    at = {int((t_hit - start).total_seconds() // 3600) + h: f for h, f in {0: hit(w), **(more or {})}.items()} if t_hit else None
    w.walk(start, days, at); return follow()

def fresh(w):
    """A second month beside the first: the same Sheet cells and bench, none of the rows the walk wrote."""
    st = core.store()
    for tab in ("Specials", "Cost_Log", "Breakout_Queue", "Owner_Actions", "Ladder"): st.replace(tab, [])
    st.replace("Premise_Bench", [dict(b, status="READY") for b in st.rows("Premise_Bench")]); w.topics.clear()

def seven(rs, t0):
    """Its first seven inside 7 to 9 days of the find, never two in one India day (what comes after them: tests/test_ow13_follow.py)."""
    assert len(rs) >= 7, [(r["ts"], r["id"][:3]) for r in rs]
    assert max(days_after(t0, rs[:7])) < 9 and len({india(r) for r in rs}) == len(rs), days_after(t0, rs)

def test_a_hit_on_5_january_gets_its_seven_and_the_month_pays_the_winners_part_at_most(world, setting):
    base = (case(world, JAN, 31), spent("2027-01"), planned("2027-01")); assert base[0] == []
    fresh(world); PU.stop("the walk again", JAN); got = case(world, JAN, 31, HIT_JAN); seven(got, HIT_JAN)
    assert all(r["premise"] != "What if the Moon left?" and r["premise"].startswith("What if thing") for r in got)      # each a judged subject of the bench ...
    assert len({r["premise"] for r in got}) == len(got)                                                                 # ... and a new one each time
    assert planned("2027-01") == base[2] and spent("2027-01") <= base[1] + 900, (base[1], spent("2027-01"))            # no planned Short is lost; past the plan only the winner's part (Rs 900 in January)

def test_a_hit_on_27_december_gets_seven_in_all_over_the_turn_of_the_month(world):
    seven(case(world, DEC, 20, HIT_DEC), HIT_DEC); assert {str(r["ts"])[:7] for r in follow()} == {"2026-12", "2027-01"}

def test_with_the_push_off_the_planned_shorts_of_its_days_are_its_follow_ups(world):
    got = case(world, JAN, 31, HIT_JAN, push=False); n = planned("2027-01"); s = spent("2027-01")
    assert got and all(r["id"].startswith(("SH2", "BRK")) for r in got) and sum(r["id"].startswith("BRK") for r in got) <= 1      # the push's extra ones are off
    assert len(got) >= 3
    fresh(world); case(world, JAN, 31, push=False); assert planned("2027-01") == n and s <= spent("2027-01") + 515              # the plan is the plan, with at most the ladder's one beside it

def test_his_stop_after_the_second_follow_up_ends_them_all(world, push_january):
    got = case(world, JAN, 31, HIT_JAN, more={36: lambda: BRK._answer({}, f"BREAKOUT NO {world.hit}")})
    assert len(got) == 2 and max(days_after(HIT_JAN, got)) < 1.5; after = [r for r in rows() if r["ts"] > got[-1]["ts"]]
    assert len(after) > 10 and not any(r.get("follow_of") or SH._followup(r) for r in after)                             # the planned Shorts go on with their own subjects

def test_an_empty_bench_still_gives_the_hit_its_follow_ups_in_its_own_frame(world):
    core.store().replace("Premise_Bench", []); got = case(world, HIT_JAN, 12, HIT_JAN); seven(got, HIT_JAN)
    assert {r["premise"] for r in got} == {"What if the Moon left?"}                                                     # today's road: the writer finds each new subject in the winner's title frame

SLATE = [{"id": f"row{i}", "premise": f"What if row {i} came true?", "title": f"What if ROW {i} came true?", "first_picture": "a man at a window", "first_sentence": f"Row {i} just came true.", "count_from": "", "count_to": ""} for i in range(1, 5)]

def test_slate_rows_wait_while_a_hit_is_followed_and_keep_their_order_and_their_tries(world, push_january, monkeypatch):
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: SLATE); monkeypatch.setattr(SH, "slate_issues", lambda row: [])
    def low(): core.store().append("Monitor48", [{"video_key": r["id"], "yt_id": "y" + r["id"], "published": r["ts"], "v48": 300} for r in follow()[-2:]])      # two in a row that did not pull: the hit is over (shorts2.hit_over)
    t = T("2027-01-04 00:00"); case(world, t, 16, HIT_JAN, more={24 * 8: low}); got = [(r["slate"], bool(r.get("follow_of"))) for r in rows() if not SH._followup(r) and r["id"] != "SHOLD"]
    first = [i for i, (s, f) in enumerate(got) if f]; assert got[:2] == [("row1", False), ("row2", False)] and first[0] == 2      # two slate rows before the hit was found ...
    assert [s for s, f in got if s] == ["row1", "row2", "row3", "row4"] and not any(s for s, f in got if f)             # ... the others after it, in their order; a follow-up never carries a row
    assert not any(s for s, f in got[first[0]:first[-1] + 1]) and all(str(r["status"]) == "POSTED" for r in rows()); seven(follow(), HIT_JAN)                                  # none is begun while the planned Shorts are the hit's

@pytest.mark.parametrize("t_hit,start,least", [(HIT_JAN, JAN, 5), (HIT_DEC, DEC, 7)])
def test_at_a_dearer_short_the_hit_gets_what_the_plan_makes_and_no_cap_is_passed(world, monkeypatch, t_hit, start, least):
    """Rs 515 a Short: January's money then pays 13 Shorts, not 23, three days apart at first. The hit gets the planned ones of its days and what the
    winner's part pays, never a rupee of the plan."""
    dear(monkeypatch); case(world, start, 31); base = {mk: (spent(mk), planned(mk)) for mk in ("2026-12", "2027-01")}
    fresh(world); PU.stop("the walk again", start); got = case(world, start, 31, t_hit); assert least <= sum(d < 9 for d in days_after(t_hit, got)), days_after(t_hit, got)
    for mk, part in (("2026-12", 550), ("2027-01", 900)): assert spent(mk) <= base[mk][0] + part and planned(mk) >= base[mk][1], (mk, base[mk], spent(mk), planned(mk))

def test_the_winners_part_pays_an_extra_one_before_the_months_general_room(world, push_january):
    """The ruling: the winner's part pays the extra one. The ladder's own order is asked of the breakout pocket and then of the room the planned Shorts
    live on - it goes only when the winner's part cannot pay a whole Short."""
    case(world, JAN, 5, HIT_JAN); extra = [r["id"][:3] for r in follow() if SH._followup(r)]; assert extra == ["PSH"], extra
    q = next(x for x in rows("Breakout_Queue") if x["video_key"] == world.hit); assert q["status"] == "DONE" and q["done"].startswith("PSH")      # one hit, one owner: that one closed the ladder's order

# ------------------------------------------------------------------ the rules under the six cases
def found(w, t=HIT_JAN, push=True):
    """A hit found at t with nothing else on record: its order's row."""
    w.now = t
    if push: PU.start(t)
    hit(w)(); return next(q for q in rows("Breakout_Queue") if q["video_key"] == w.hit)

def put(sid, t, status="POSTED", **k):
    made = status == "POSTED" or status.startswith(("FILE_HELD", "HELD (his"))
    core.store().append("Specials", [dict({"ts": core.iso(t), "id": sid, "kind": "short", "format": "D", "premise": "p " + sid, "status": status, "made": core.iso(t) if made else ""}, **k)])

def H(h): return HIT_JAN + dt.timedelta(hours=h)
def told(): return [r["text"] for r in rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("push|winner_fit|")]
def topic_of(w):
    """What the Short started now is told: its row, None when none is started."""
    try: SH.run(publish=False, now=w.now)
    except Started: return rows()[-1]
    return None

def test_the_planned_short_that_is_due_tells_the_follow_up_and_is_paid_as_a_planned_one(world, monkeypatch):
    found(world); doors = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: doors.append(kind) or (True, "planted")); real = SH._budget_ok
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: doors.append("planned") or real(est, now))
    r = topic_of(world); assert r["id"].startswith("SH2") and r["follow_of"] == world.hit and set(doors) == {"planned"}, (r, doors)
    assert world.topics[r["id"]]["new_subject"] and r["premise"] == "What if thing 0 vanished?" and not SH._followup(r)

def test_a_follow_up_by_a_planned_short_is_really_made_and_leaves_true_records(monkeypatch, setting):
    from tests.test_hit_22dec import SPACE, FOOD, _judged
    from tests.test_v12_ladder import NOW, _short
    _quiet(monkeypatch); calibrated("S1")
    for f in ("S2", "S3"): setting("SHORT_SHARE_" + f, "0")
    _judged(("What if gravity doubled?", SPACE), ("What if salt vanished?", FOOD)); _short("SHH", "What if the Moon left?", 5, now=NOW); LAD.order_followup("SHH", "yt_SHH", 20000, None, 9, NOW)
    r = SH.run(publish=False, now=NOW); assert r["ok"] and r["id"].startswith("SH2") and r["premise"] == "What if gravity doubled?" and r["follow_of"] == "SHH", r
    row = next(x for x in rows() if x["id"] == r["id"]); assert row["follow_of"] == "SHH" and SH._made(row)
    assert {b["premise"]: b["status"] for b in rows("Premise_Bench")} == {"What if gravity doubled?": "USED", "What if salt vanished?": "READY"}
    q = rows("Breakout_Queue")[0]; assert q["status"] == "DONE" and q["done"] == r["id"] and SH.order_due(NOW + dt.timedelta(hours=30)) is None      # the ladder's order is done: no extra one is bought for it
    assert not SH._followup(row) and "follow-up of SHH" in LAD.row(r["id"])["note"]                                                                 # a planned Short of the month, on the ladder as the hit's follow-up

def test_its_follow_ups_are_counted_whoever_paid_them_and_only_what_was_made(world, push_january):
    q = found(world)
    put("BRK1", H(1)); put("PSH1", H(25), follow_of=world.hit); put("SH1", H(49), follow_of=world.hit)
    put("SH2", H(50)); put("SH3", H(51), follow_of="another"); put("SH4", H(-1), follow_of=world.hit)          # a planned Short of its own, another hit's, one from before the order
    assert SH.hit_made(q) == 3
    put("SH5", H(60), "HELD (short_open)", follow_of=world.hit); put("PSH2", H(61), "FAILED (x)", follow_of=world.hit); assert SH.hit_made(q) == 3
    put("SH6", H(62), "FILE_HELD (short_moves)", follow_of=world.hit); assert SH.hit_made(q) == 3              # nobody saw it and its place is made up
    put("PSH3", H(63), "FILE_HELD (short_moves)", follow_of=world.hit); assert SH.hit_made(q) == 4             # an extra one was paid from the winner's part: it counts, as before
    put("SH7", H(64), "VOICE_WAITING (voiced again in 1 h)", follow_of=world.hit); put("SH8", H(65), "MAKING", follow_of=world.hit)
    for r in ("SH7", "SH8"): core.store().update("Specials", "id", r, {"ts": core.iso(H(66))})
    world.now = H(66); assert SH.hit_made(q) == 6 and SH.open_hit(H(90))["video_key"] == world.hit             # in the making counts
    put("SH9", H(89), follow_of=world.hit); assert SH.hit_made(q) == 7 and SH.open_hit(H(114))["video_key"] == world.hit and PU.order_due(H(114))["video_key"] == world.hit      # seven is no end (24 Dec 2026)

def test_one_follow_up_an_india_day_the_other_planned_shorts_of_the_day_keep_their_own_subjects(world):
    found(world); r = topic_of(world); assert r["follow_of"]; world.end(r)
    assert SH.planned_follow(H(6)) is None and SH.planned_follow(H(19))["video_key"] == world.hit                # H(19) = 06:30 the next morning in India
    put("BRK9", H(20)); assert SH.planned_follow(H(26)) is None                                                 # an extra one made that day counts too

def test_a_day_with_a_planned_short_still_to_come_buys_no_extra_one(world, push_january, monkeypatch):
    found(world); monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False: (now.hour >= 12, "planted: due at noon UTC"))
    assert SH.planned_today(H(0)) and SH.extra_due(H(0)) is None and not SH.due(H(0)) and SH.due(H(6))
    monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False: (False, "planted: none today")); assert SH.extra_due(H(0))["push"] and SH.due(H(0))
    monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False: (True, "")); monkeypatch.setattr(SH, "room_for_one", lambda now=None: False)
    assert SH.extra_due(H(0))["push"]                                                                          # a planned Short the month cannot pay is none: the winner's part goes on

def test_the_days_last_minute_never_turns_a_month_early(world, monkeypatch):
    asked = []; monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False: asked.append(core.iso(now)) or (False, ""))
    SH.planned_today(T("2026-12-31 05:00")); SH.planned_today(T("2026-12-31 20:00"))                            # 20:00 UTC is 1 January in India, still December in every count of ours
    assert asked == ["2026-12-31T18:29:00Z", "2026-12-31T20:00:00Z"]

def test_two_held_tries_give_the_hit_up_and_the_planned_shorts_go_on(world):
    found(world, T("2027-01-05 02:00")); world.ends = {1: "HELD (short_open)", 2: "HELD (short_open)"}; world.walk(T("2027-01-05 02:00"), 6)
    got = [(r["status"][:4], r.get("follow_of") or "") for r in rows() if r["id"] != "SHOLD"]
    assert got[:2] == [("HELD", world.hit)] * 2 and len(got) > 3 and all(x == ("POST", "") for x in got[2:]), got

def test_the_newest_hit_is_followed_first(world):
    found(world); one = world.hit; put("SHB", H(-20)); LAD.order_followup("SHB", "ytB", 30000, None, 9, H(2))
    assert SH.planned_follow(H(3))["video_key"] == "SHB" and SH.planned_follow(H(1))["video_key"] == one

def test_a_long_videos_order_goes_as_before(world):
    world.now = HIT_JAN; core.store().append("Episodes", [{"episode_id": "EP1", "premise": "What if the Sun went out?"}])
    LAD.order_followup("EP1", "ytL", 90000, None, 48, HIT_JAN, kind="long video", line=1000.0)
    assert SH.cadence(HIT_JAN)[0] and SH.extra_due(HIT_JAN)["video_key"] == "EP1" and SH.open_hit(HIT_JAN) is None      # its follow-up stays on its topic and is no planned Short's

def test_a_planned_follow_up_whose_voice_waits_keeps_its_mark(world):
    found(world); r = topic_of(world); from whatifs.voice import NewVoiceOnce
    SH._voice_wait(dict(r), {"beats": []}, world.topics[r["id"]], {"level": "you_pov"}, False, NewVoiceOnce("no voice"), world.now)
    row = rows()[-1]; assert row["status"].startswith("VOICE_WAITING") and row["follow_of"] == world.hit and json.loads(row["draft"])["topic"]["follow_of"] == world.hit
    assert "its voice could not be had" in next(q for q in rows("Breakout_Queue"))["plan"] and SH.planned_follow(H(1)) is None      # it is that day's follow-up already

def test_he_reads_how_many_were_really_made_and_what_comes(world, monkeypatch):
    """Point 4: the count went by the winner's own premise and always said 0 once each follow-up tells a new subject."""
    q = found(world); put("BRK1", H(1), premise="a new subject", follow_of=world.hit); put("SH1", H(24), premise="another", follow_of=world.hit)
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "planted")); assert PU.order_due(H(50)) is None
    t = told(); assert len(t) == 1 and "2 follow-up Shorts are made" in t[0] and "planned Shorts" in t[0] and "Nothing to do" in t[0]
    assert PU.order_due(H(51)) is None and len(told()) == 1

@pytest.mark.parametrize("push", [True, False])
def test_his_card_says_who_pays_the_follow_ups(world, push):
    found(world, push=push); c = next(r for r in rows("Owner_Actions") if r["kind"] == "breakout"); t = c["text"]
    assert "ONE follow-up Short in the same format with a new subject" in t and "within 24 hours" in t and "a planned Short due that day tells it and costs nothing extra" in t and ("winner part" in t) is push
    assert ("one a day while they pull" in t) is push and ("the planned Shorts tell new subjects for these viewers too, while they pull" in t) is not push and "Stop it on any day ends them" in t
    hours = (core.parse_iso(c["expires_at"]) - core.parse_iso(c["created"])).total_seconds() / 3600; assert round(hours) == 24 * LAD.HIT_CARD_DAYS      # his Stop stays as long as a planned Short can still tell one
