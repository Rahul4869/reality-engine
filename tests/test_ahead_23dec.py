"""Films made ahead (23 Dec 2026, whatifs/ahead.py): a finished Short waits for its day, 3 a week go out, a hit still gets its seven follow-ups. The months are walked hour by hour through the real
shorts2.run and the real hand-over; planted are only the making itself and what happens on YouTube."""
import datetime as dt, json
import pytest
from tests.test_hitjoin_22dec import world, hit, T, rows, SH, PU, MU, LAD, core, days_after      # noqa: F401  (world: the fixture)
from whatifs import ahead as AH, publicdoor as DOOR

JAN = T("2027-01-03 01:00")

def short(i, at, status="READY (waits for its day)", **k):
    row = dict({"ts": core.iso(at), "id": f"SH{i}", "kind": "short", "format": "D", "status": status, "made": core.iso(at), "premise": f"p{i}", "title": f"T{i}", "script": "One.\nTwo.", "file": "drive:x", "checks": "pass"}, **k)
    core.store().append("Specials", [row]); return row

def out(i, at): r = short(i, at, "POSTED", yt_id=f"yt{i}"); core.store().append(LAD.TAB, [{"ts": core.iso(at), "id": r["id"], "yt_id": r["yt_id"], "posted": core.iso(at), "state": "POSTED"}]); return r
def status(i): return next(r["status"] for r in rows() if r["id"] == f"SH{i}")
def cards(): return [r for r in rows("Owner_Actions") if r["kind"] == "special_ready"]

@pytest.fixture
def line(world, setting, monkeypatch):
    """The shipped cells; his silence of 24 hours stands before every Short."""
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: ("x", ""))
    setting("AHEAD_ON", core.DEFAULTS["AHEAD_ON"][0]); setting("SHORTS_REVIEW_FIRST_N", "0"); setting("CLAUDE_CREDIT_LINES", "")
    for i in range(3): out(f"OLD{i}", T("2026-12-05 06:00") + dt.timedelta(days=i))      # the first three in the new form (one an India day) are behind us
    return world

# ------------------------------------------------------------------ the line
def test_off_nothing_waits_and_the_pace_is_as_before(line, setting):
    setting("AHEAD_ON", "FALSE"); line.now = JAN; out("A", JAN - dt.timedelta(hours=5))
    assert AH.keep(short("B", JAN, "MADE"), JAN) == {} and status("B") == "MADE" and AH.room(JAN) is None and "hours apart" in SH.cadence(JAN)[1]

def test_a_finished_short_waits_while_its_place_is_not_open(line):
    line.now = JAN; assert AH.keep(short("A", JAN, "MADE"), JAN) == {}                                   # nothing went out lately: its place is open, it takes the usual road
    core.store().update("Specials", "id", "SHA", {"status": "POSTED", "yt_id": "ytA"}); later = JAN + dt.timedelta(hours=20)
    assert AH.keep(short("B", later, "MADE"), later)["status"] == AH.READY == status("B") and not cards() and AH.place(later) >= JAN + dt.timedelta(hours=48)

def test_a_hits_follow_up_never_waits(line):
    out("A", JAN); now = JAN + dt.timedelta(hours=3); line.now = now
    assert AH.keep(short("B", now, "MADE", follow_of="SHA"), now) == {} and AH.keep(dict(short("C", now, "MADE"), id="PSH1"), now) == {} and AH.keep(short("D", now, "MADE"), now)

def test_the_oldest_gets_its_card_a_day_before_its_place_and_only_that_one(line):
    out("A", JAN); short("B", JAN + dt.timedelta(hours=5)); short("C", JAN + dt.timedelta(hours=29))
    line.now = JAN + dt.timedelta(hours=20); assert AH.sweep(line.now) == [] and not cards()
    line.now = JAN + dt.timedelta(hours=36); assert AH.sweep(line.now) == ["SHB"] and status("B") == "AWAITING_APPROVAL" and status("C") == AH.READY
    assert [c["episode_id"] for c in cards()] == ["SHB"] and AH.sweep(line.now + dt.timedelta(hours=1)) == []      # the next place is counted from the end of this card

def test_in_his_pause_nothing_is_handed_over(line, setting):
    short("B", JAN); line.now = JAN + dt.timedelta(days=5); setting("PAUSED", "TRUE"); assert AH.sweep(line.now) == [] and status("B") == AH.READY
    setting("PAUSED", "FALSE"); assert AH.sweep(line.now) == ["SHB"]

def test_a_short_that_waited_three_weeks_is_not_too_old_on_its_day(line):
    from whatifs import notify as NT
    r = short("B", JAN); line.now = JAN + dt.timedelta(days=21); assert NT.too_old(AH.aged(r), line.now, keys=("made", "ts"))
    assert AH.sweep(line.now) == ["SHB"] and not NT.too_old(AH.aged(r), line.now, keys=("made", "ts"))

def test_the_judge_looks_at_it_while_it_waits_and_a_no_opens_its_place_again(line, monkeypatch):
    out("A", JAN); short("B", JAN + dt.timedelta(hours=5)); line.now = JAN + dt.timedelta(hours=6); n = SH.made_this_month(line.now)
    assert ("SHB", "short", None) in DOOR.waiting(line.now); DOOR._not_passed("SHB", line.now)
    assert status("B").startswith("FILE_HELD") and SH.made_this_month(line.now) == n - 1 and AH.stock() == []

def test_one_that_cannot_go_never_holds_the_line(line):
    out("A", JAN); short("B", JAN + dt.timedelta(hours=1), "UPLOAD_WAITING (YouTube)"); short("C", JAN + dt.timedelta(hours=2))
    line.now = JAN + dt.timedelta(days=6); assert AH.sweep(line.now) == ["SHC"]

def test_the_making_job_itself_puts_it_in_line_and_the_tick_takes_it_out(line, monkeypatch):
    from tests.test_job4_face import _GATES8, _SC8
    from whatifs import specials as SP
    out("A", JAN); line.now = now = JAN + dt.timedelta(hours=5); rec = short("B", now, "MADE", checks="")
    assert SH._hand_over(rec, _SC8, "x.mp4", None, 5, now, gates=_GATES8) == {"status": AH.READY, "checks": "pass"} and status("B") == AH.READY and not cards()
    line.now = now + dt.timedelta(days=2); SP.ready_sweep(); assert status("B") == "AWAITING_APPROVAL" and len(cards()) == 1

# ------------------------------------------------------------------ making ahead
def test_how_many_may_wait_six_while_the_claude_credit_runs_one_after(line, setting):
    line.now = T("2027-01-05 06:00"); assert AH.limit(line.now) == 1
    setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-11", "until": "2027-01-10"}])); assert AH.limit(line.now) == 6 and AH.limit(T("2027-01-11 06:00")) == 1

def test_one_a_day_is_made_until_the_line_is_full(line, setting):
    setting("AHEAD_SHORTS", "2"); out("A", JAN); line.now = JAN + dt.timedelta(hours=5); assert "one a day" in SH.cadence(line.now)[1]
    line.now = JAN + dt.timedelta(days=1); assert SH.cadence(line.now)[0]
    short("B", JAN + dt.timedelta(hours=24)); short("C", JAN + dt.timedelta(hours=48)); line.now = JAN + dt.timedelta(hours=72); assert "2 finished Shorts wait for their day" in SH.cadence(line.now)[1]

# ------------------------------------------------------------------ whole months
def month(w, start, days, at=None):
    """Every hour: the hand-over, his silence (24 h), YouTube, then shorts2.run. Returns the going-out times of every Short."""
    st = core.store(); gone = {}; made = w.end; w.now = start; PU.start(start)      # his push runs, as it does live
    def end(row):
        made(row); r = next(x for x in rows() if x["id"] == row["id"])
        if r["status"] != "POSTED": return
        st.update("Specials", "id", r["id"], {"status": "MADE", "checks": "pass", "file": "drive:x"}); r = next(x for x in rows() if x["id"] == row["id"])
        if not AH.keep(r, w.now): st.update("Specials", "id", r["id"], {"status": "AWAITING_APPROVAL"}); gone[r["id"]] = w.now + dt.timedelta(hours=24)
    w.end = end; at = dict(at or {}); hours = {}
    def tick():
        for sid in AH.sweep(w.now): gone[sid] = w.now + dt.timedelta(hours=24)
        for sid, t in list(gone.items()):
            r = next(x for x in rows() if x["id"] == sid)
            if t <= w.now and r["status"] == "AWAITING_APPROVAL":
                st.update("Specials", "id", sid, {"status": "POSTED", "yt_id": "yt" + sid}); st.append(LAD.TAB, [{"ts": core.iso(w.now), "id": sid, "yt_id": "yt" + sid, "posted": core.iso(w.now), "state": "POSTED"}])
    for h in range(int(days * 24)): hours[h] = (lambda f=at.get(h): (tick(), f() if f else None))
    w.walk(start, days, hours); return {r["id"]: core.parse_iso(p) for r in rows() for p in [LAD.posted_at().get(r["id"])] if p and core.parse_iso(p) >= start}

def planned(mk): return [r for r in rows() if not SH._followup(r) and SH._made(r) and not SH._kept(r) and str(r["ts"]).startswith(mk)]
def widest(ts, end): t = sorted(ts); return max((b - a).total_seconds() / 86400 for a, b in zip(t, t[1:] + [end]))

@pytest.fixture
def fast(line, setting, monkeypatch):
    """The walk of a month: his card's row is planted (its text and its send have their own tests above)."""
    from whatifs import specials as SP
    monkeypatch.setattr(SP, "_await_review", lambda *a, **k: {"status": "AWAITING_APPROVAL", "file": "drive:x"})
    setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-11", "until": "2027-01-10"}])); return line

def test_january_twelve_go_out_evenly_and_the_first_five_are_made_in_the_first_week(fast):
    end = T("2027-02-01 00:00"); outs = [t for t in month(fast, JAN, 29).values() if t < end]
    assert len(planned("2027-01")) == 12 and len(outs) == 12 and widest(outs, end) <= 3, sorted(map(str, outs))
    assert sum(core.parse_iso(r["made"]) < T("2027-01-11 00:00") for r in planned("2027-01")) == 5      # seven places stay free for a hit (one a day)
    for t in outs: assert sum(0 <= (t - x).total_seconds() < 7 * 86400 for x in outs) <= 3

def test_more_posts_than_the_money_pays_are_spread_never_nine_silent_days(fast, setting):
    """27 a month at one a day: the money of January ends after 19 of them, on the 18th; before place() asked what the money still pays, nothing went out from the 19th to the 28th."""
    setting("PUSH_WEEK_SHORTS", '{"2027-01": 7}'); setting("PUSH_MONTH_SHORTS", '{"2027-01": 27}'); end = T("2027-02-01 00:00"); outs = [t for t in month(fast, JAN, 29).values() if t < end]
    assert len(outs) >= 18 and widest(outs, end) <= 3, sorted(map(str, outs))

def test_a_late_start_puts_out_no_fewer_than_without_it(fast, setting):
    """The month needs more than one a day: one film with him never stops the next, and the last one goes out before the month ends (without films made ahead: 12 from the 19th, 11 from the 22nd)."""
    end = T("2027-02-01 00:00"); outs = [t for t in month(fast, T("2027-01-19 02:00"), 12.9).values() if t < end]; assert AH.limit(fast.now) == 1 and len(outs) == 12, sorted(map(str, outs))

@pytest.mark.parametrize("day", ["08", "15"])
def test_a_hits_seven_follow_ups_go_out_at_once_and_the_line_waits_behind_them(fast, day):
    """A hit on the 15th got six while making ahead could take the month's last places."""
    at = T(f"2027-01-{day} 06:00"); h = int((at - JAN).total_seconds() // 3600); got = month(fast, JAN, 29, {h: hit(fast)})
    fol = [r for r in rows() if (SH._followup(r) or r.get("follow_of")) and SH._made(r)]; assert len(fol) == 7 and max(days_after(at, fol)) < 9, days_after(at, fol)
    assert all(got[r["id"]] - core.parse_iso(r["made"]) <= dt.timedelta(hours=26) for r in fol) and widest(got.values(), T("2027-02-01 00:00")) <= 5.5

# ------------------------------------------------------------------ what he sees
def test_the_dashboard_says_how_many_wait_and_when_the_next_goes_out(line):
    from whatifs import dash
    assert AH.words(JAN) == ""; out("A", JAN); short("B", JAN + dt.timedelta(hours=5)); short("C", JAN + dt.timedelta(hours=29)); line.now = JAN + dt.timedelta(hours=30)
    assert AH.words(line.now) == "2 finished Shorts wait for their day; the next goes out about Tue 5 January." and AH.words(line.now) in dash._plain_plan(line.now)
