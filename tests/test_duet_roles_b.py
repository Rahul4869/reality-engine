"""JOB 17 part B (duet/roles-check): failing tests for the faults found in ROLES B1-B5 (branch week-10dec-roles-b, head 03c7784).
Each test states what a viewer or his money must get; it fails on the head named above. Fake mode only; no real service is called."""
import datetime as dt
import pytest
from whatifs import core, push as PU, governor as G, notify as NT, ladder as LAD, costguard as CG


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
NOW = T("2026-12-12 06:00")


@pytest.fixture
def clock(monkeypatch):
    box = {"now": NOW}
    for mod in (G, PU): monkeypatch.setattr(mod, "now_utc", lambda: box["now"])
    for k, v in (("PUSH_OFFERED", ""), ("MONTH_CAP_OVERRIDES", "2026-11=5226"), ("SPLIT_ON", "FALSE"), ("SHORTS_PER_WEEK", "3"),
                 ("SHORTS_PER_MONTH", "12"), ("SHORTS_WEEKLY_CAP", "10")):
        core.set_setting(k, v)
    return box


def _start(clock):
    aid = PU.daily(clock["now"]); NT.answer(aid, "PUSH START")
    assert core.S("PUSH_ON", bool)


def _winner(st, key="SHW"):
    st.append("Specials", [{"ts": iso(T("2026-12-10 12:00")), "id": key, "kind": "short", "format": "S2", "premise": "a winner",
                            "status": "POSTED", "made": iso(T("2026-12-10 12:10"))}])


def test_b5_a_winner_whose_follow_up_he_stopped_gets_no_daily_push_short(clock):
    """B5: his 'Stop it' on a winner's follow-up (breakout._answer: BREAKOUT NO <key> -> status DECLINED) is his word. The push must not make a
    Short a day on that winner for 7 days anyway, paid from the winner's part. push.order_due reads every Breakout_Queue row whatever its status."""
    st = core.store(); _winner(st)
    st.append(LAD.QUEUE, [{"ts": iso(T("2026-12-11 12:00")), "video_key": "SHW", "status": "DECLINED", "plan": ""}])
    _start(clock)
    assert PU.order_due(NOW) is None, "the push follows a winner whose follow-up he declined"


def test_b5_the_push_winner_short_never_passes_the_weekly_safety_cap(clock):
    """B5: SHORTS_WEEKLY_CAP (10, 'repetitive-content safety') bounds every Short; ladder's own follow-up asks it (shorts2.order_due). The push's
    daily winner Short must not be ordered when the last 7 days already hold that many made Shorts."""
    st = core.store(); _winner(st)
    st.append(LAD.QUEUE, [{"ts": iso(T("2026-12-11 12:00")), "video_key": "SHW", "status": "DONE", "plan": "1 follow-up Short", "left": 0, "done": "BRK1"}])
    st.append("Specials", [{"ts": iso(T("2026-12-0%d 08:00" % d)), "id": f"SHC{d}", "kind": "short", "status": "POSTED",
                            "made": iso(T("2026-12-0%d 08:10" % d))} for d in range(6, 10)]
              + [{"ts": iso(T("2026-12-%d 08:00" % d)), "id": f"SHD{d}", "kind": "short", "status": "POSTED",
                  "made": iso(T("2026-12-%d 08:10" % d))} for d in (10, 10, 11, 11, 11)])
    cap = core.S("SHORTS_WEEKLY_CAP", int)
    week = [r for r in st.rows("Specials") if r.get("kind") == "short" and r.get("made") and (NOW - core.parse_iso(r["made"])).total_seconds() < 7 * 86400]
    assert len(week) >= cap
    _start(clock)
    assert PU.order_due(NOW) is None, f"{len(week)} Shorts in 7 days (cap {cap}) and the push still orders one more"


def test_b5_the_winner_part_never_spends_past_the_month_cap_he_set(clock, monkeypatch):
    """B5: after his Start he may set his own month cap (MONTH_CAP_OVERRIDES; push.stop keeps 'a value he changed since'). With this month's
    own spend already at that cap, a push winner Short must be refused: extras_allowed(kind='push') returns before the cap and the 90% guard
    (governor.py:220) and reads the winner's part from PUSH_MONEY alone."""
    _start(clock)
    d = PU._parse(core.S("MONTH_CAP_OVERRIDES")); d["2026-12"] = "3000"; core.set_setting("MONTH_CAP_OVERRIDES", PU._join(d))
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 3000.0)          # this month's own spend: his whole cap, paid by production
    assert G.own_spend_inr() >= G.cap_inr(), (G.own_spend_inr(), G.cap_inr())
    ok, why = G.extras_allowed(200, kind="push")
    assert ok is False, f"a push Short is paid past his own cap: {why}"


def test_b1_the_writers_second_run_before_the_voice_has_its_line_in_the_cost_model():
    """B1 (CLAUDE.md money rule 2): repairs.before_voice may run the whole writers' room a second time (repairs.py:371, episode.py:146) - a paid
    call. With PRE_VOICE_CHECK_ON TRUE the one cost model (costguard.lines('long')) must carry it; today the estimate is the same with the
    switch on and off, so the month plans money that one long video in each repair spends twice."""
    core.set_setting("PRE_VOICE_CHECK_ON", "FALSE"); off = sum(l["inr"] for l in CG.lines("long"))
    core.set_setting("PRE_VOICE_CHECK_ON", "TRUE"); on = sum(l["inr"] for l in CG.lines("long"))
    assert on > off, f"the second writers' room run has no line: Rs {off:.1f} with the repair off, Rs {on:.1f} with it on"
