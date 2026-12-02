"""v12 B6b step 3 - the findings that waited (open issue 17): a finding a department run proposed to the Palace is accepted by ticket once its class
was seen in TAKEAWAY_ACCEPT_RUNS runs, retired when it was seen in fewer and not again for TAKEAWAY_RETIRE_DAYS days, at most COUNCIL_MAX_ITEMS a
session, and waiting findings alone make a session due. No clock: times are passed."""
import datetime as dt
import pytest
from whatifs import core, cli as CLI
from whatifs.org import memos as MEM, palace as PAL, runner as RUN
from whatifs.org import execute as EXE
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); yield

def st(): return core.store()
def round_(): return CLI.council_round()
def ids(rs): return [r["id"] for r in rs]
def age_sessions(days=8):
    for s in st().rows("Sessions"):
        if s.get("dept") == "C": st().update("Sessions", "id", s["id"], {"started": core.iso(core.now_utc() - dt.timedelta(days=days))})
def decisions(): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]
def tickets(): return [m for m in MEM.rows() if m["type"] == "ticket"]
GOOD_TK = {"did": "Wrote the script for EP1 with 900 words and 14 punchlines", "worked": ["punchlines landed every 38 seconds"], "failed": [],       # tests/test_v12_org.py 345
           "next_time": "Keep punchlines under 40 seconds apart and open on the viewer.", "measures": {"words": 900, "punchlines": 14}}

def finding(sig, runs, days_old=0):
    """`runs` native runs of a run that is NOT a prompt run, each filing the same finding class; then the item's `updated` aged by st.update."""
    for i in range(runs):
        tk = dict(GOOD_TK, signature=sig)
        r = RUN.run("D6", "assets", lambda b, tk=tk: (b.take(), RUN.Out({}, takeaways=[tk]))[1], key=f"{sig}|k{i}"); assert r.ok
    it = next(x for x in PAL.rows() if x["kind"] == "takeaway" and x["title"].startswith(f"D6 assets: {sig}"))
    if days_old: st().update(PAL.TAB, "id", it["id"], {"updated": core.iso(core.now_utc() - dt.timedelta(days=days_old))})
    return PAL.get(it["id"])


def test_a_finding_seen_twice_is_accepted_by_ticket_and_once_only():
    it = finding("pace:slow", 2); assert (it["status"], it["version"]) == ("proposed", 2)          # the fact this step stands on (runner._propose: a new version)
    round_()
    d = decisions()[0]; assert d["body"]["lever_class"] == "A" and len(d["body"]["tickets"]) == 1
    t = MEM.get(d["body"]["tickets"][0]); assert t["body"]["value"] == {} and t["body"]["target"] == f"palace:{it['id']}" and t["body"]["decision_ref"] == d["id"]
    EXE.engine_tick(); assert PAL.get(it["id"])["status"] == "accepted" and COUNCIL.findings() == ([], [])      # an accepted finding no longer waits
    age_sessions(); round_(); assert len(tickets()) == 1 and len(decisions()) == 1


def test_a_finding_seen_once_waits_and_is_retired_when_it_is_old():
    it = finding("pace:once", 1); assert it["version"] == 1
    acc, ret = COUNCIL.findings(); assert it["id"] not in ids(acc) + ids(ret) and COUNCIL.due() is False
    st().update(PAL.TAB, "id", it["id"], {"updated": core.iso(core.now_utc() - dt.timedelta(days=31))})
    round_()
    e = PAL.get(it["id"]); assert (e["status"], e["actor"]) == ("retired", "council") and len(e["status_note"]) >= 8 and not tickets()


def test_no_more_findings_than_the_session_may_take():
    its = [finding(f"pace:c{i}", 3 if i == 0 else 2) for i in range(7)]
    round_()
    d = decisions()[0]; ts = [MEM.get(x) for x in d["body"]["tickets"]]
    assert len(ts) == 5 and ts[0]["body"]["target"] == f"palace:{its[0]['id']}"              # the most-seen first
    EXE.engine_tick(); assert len(COUNCIL.findings()[0]) == 2                                   # two wait for the next session


def test_waiting_findings_alone_make_a_session_due():
    finding("pace:due", 2); assert not COUNCIL.waiting() and COUNCIL.due() is True


def test_a_finding_the_engine_refuses_is_retired_with_its_reason():
    """Code review 1 finding 10 (RULINGS_U2l): a finding the engine refuses at its dry run (here one addressed to the Council itself: ORDER has no C) is
    retired with the refusal as its note - never counted for ever."""
    import json
    it = finding("pace:council", int(core.S("TAKEAWAY_ACCEPT_RUNS", int)))
    st().update(PAL.TAB, "id", it["id"], {"departments": json.dumps(["C"])})
    round_()
    r = PAL.get(it["id"]); ev = [e for e in st().rows(PAL.VTAB) if e.get("item_id") == it["id"]]
    assert r["status"] == "retired" and "not addressed to D12" in json.dumps([r] + ev, default=str)
    assert COUNCIL._work(st(), core.now_utc())[1] == 0 and COUNCIL.findings() == ([], [])
