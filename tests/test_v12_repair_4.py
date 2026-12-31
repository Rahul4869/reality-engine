"""v12 B7 step 4 - the viewer's seat: the slot is written once more (DESIGN_B7 step 4 with REVIEW CHANGE 1, 4, 8 and REVIEW_B7_2 E9): a script held
ONLY by checks of the viewer's seat is dropped (no picture was paid) and its slot written afresh, ONCE a slot, before any card, while the month allows the
extra; the fresh episode's script gate proves or refuses the rewrite; a second failure of the slot, a class a rewrite cannot help, a crashed run = the hold of today."""
import inspect
import pytest
from whatifs import core, contract as CON, episode as EPI, governor as GOV, notify as NT
from whatifs.org import memos as MEM, repairs as RP, runner as RUN

SLOT = "2099-12-01T15:00:00Z"
NEXT = "2099-12-03T15:00:00Z"
PAST = "2020-01-06T15:00:00Z"
T0 = "2026-11-20T12:00:00Z"      # CR-B7 15: the test's own stamps, never the machine's clock
SEAT = [("viewer_promise", "the promise is not met in the first 30 seconds")]
K4 = 'if not fix and stage not in ("assets", "hold") and not SAL_.hold_card(d) and RP.rewrite(ep, slot_iso, g["failed"], _ep_cost(ep)):'      # RUL-MU2fix 21: the pin moves with the line (a pair video keeps the salvo's clock)

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _ep(ep, slot=SLOT): core.store().append("Episodes", [{"episode_id": ep, "slot_et": slot, "status": "PLANNING", "notes": "attempts=1", "updated": T0}])

def _row(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)

def _runs(ep): return [r for r in core.store().rows(RUN.STAB) if (r.get("dept"), r.get("trigger"), r.get("episode_id")) == ("D13", "repair", ep)]

def _memos(ep): return MEM.find(None, live=False, type="repair_memo", episode_id=ep)

def _cards(ep): return [r for r in NT.needs() if r["episode_id"] == ep]

def _open(ids): return [m["id"] for m in MEM.find(None, type="repair_memo") if m["id"] in ids]

def _memo_of(ep, slot, fid="viewer_promise"):
    """A rewrite's repair memo as rewrite writes it (a D13 repair run), without the drop."""
    RUN.work("D13", "repair", ep, lambda b: RP._out(b, ep, "script", [(fid, "w")], {"fixed": False, "rewritten": [fid]}, slot), measure=RP.m_repair, key="rewrite")
    return _memos(ep)[0]["id"]

# ------------------------------------------------------------------ 1. once a slot, before any card
def test_a_seat_failure_is_written_once_more_before_any_card():
    _ep("EPB7S4A")
    assert RP.rewrite("EPB7S4A", SLOT, SEAT, 0.0) is True
    r = _row("EPB7S4A"); assert r["status"] == "DROPPED" and r["notes"] == "dropped for a rewrite (repair loop: viewer_promise)" and "(repair loop" in r["notes"]
    runs = _runs("EPB7S4A"); assert len(runs) == 1 and runs[0]["status"] == "ok" and not _cards("EPB7S4A")
    m = _memos("EPB7S4A"); assert len(m) == 1 and m[0]["to_depts"] == ["D8"] and m[0]["session_id"] == runs[0]["id"]
    assert m[0]["links"]["slot"] == SLOT and m[0]["links"]["act"] == "rewrite" and m[0]["links"]["check"] == "viewer_promise" and m[0]["links"]["stage"] == "script"
    assert RP.rewrites(SLOT) == 1 and RP.rewrites() == 1 and RP.rewrites(NEXT) == 0 and RP._slot("EPB7S4A", core.store()) == SLOT
    # REVIEW CHANGE 8 (V2): every pair `proofs` gives for a rewrite is taken by memos.resolve for a repair memo (the runner settles with no try)
    b = _memo_of("EPB7S4C", SLOT); c = _memo_of("EPB7S4D", PAST); ids = (m[0]["id"], b, c)
    MEM.resolve(m[0]["id"], "D8", "repair_verified", "Feature_Ledger:EPB7S4B:script:viewer_promise:PASS")
    MEM.resolve(b, "D8", "repair_refused", "Feature_Ledger:EPB7S4B:script:viewer_promise:FAIL")
    MEM.resolve(c, "D8", "repair_refused", "Episodes:EPB7S4D:DROPPED")
    assert _open(ids) == []

def test_the_second_failure_of_the_slot_is_his():
    _ep("EPB7S4A"); assert RP.rewrite("EPB7S4A", SLOT, SEAT) is True
    _ep("EPB7S4B")                                                                              # the slot's fresh episode is held by the seat again
    assert RP.rewrite("EPB7S4B", SLOT, SEAT) is False and _row("EPB7S4B")["status"] == "PLANNING" and not _runs("EPB7S4B") and not _memos("EPB7S4B")

def test_a_failure_the_rewrite_cannot_help_is_held_at_once(loop):
    _ep("EPB7S4A")
    for failed in (SEAT + [("opening_footage", "the archive could not be read")], [("joke_density", "a gap")], []):
        assert RP.rewrite("EPB7S4A", SLOT, failed) is False
    loop("REPAIR_LOOP_ON", "FALSE"); assert RP.rewrite("EPB7S4A", SLOT, SEAT) is False
    assert _row("EPB7S4A")["status"] == "PLANNING" and not _runs("EPB7S4A") and not _memos("EPB7S4A")

def test_the_bible_line_never_buys_a_rewrite():
    """REVIEW_B7_2 E9: a rewrite cannot change tab Characters - a failed list that holds canon_in_brief is the hold of today."""
    _ep("EPB7S4A"); bible = ("canon_in_brief", "the character bible is unsafe: child characters are not allowed")
    for failed in ([("viewer_promise", "x"), bible], [bible]): assert RP.rewrite("EPB7S4A", SLOT, failed) is False
    assert _row("EPB7S4A")["status"] == "PLANNING" and not _runs("EPB7S4A")
    assert "canon_in_brief" not in RP.REWRITE and RP.row("canon_in_brief").get("act") != "rewrite"

# ------------------------------------------------------------------ 2. the money: the month's extras and the cap
def test_no_rewrite_when_the_month_allows_no_extra(monkeypatch):
    _ep("EPB7S4A")
    core.store().append("Cost_Log", [{"ts": T0, "episode_id": "EPB7S4A", "item": "script", "inr": "12.5"}, {"ts": T0, "episode_id": "EPB7S4Z", "item": "image", "inr": "40"}])
    asked = []
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra": (asked.append(est), (False, "the month is full"))[1])
    assert RP.rewrite("EPB7S4A", SLOT, SEAT, EPI._ep_cost("EPB7S4A")) is False and asked == [12.5]                # asked with the dropped episode's own Cost_Log sum
    assert _row("EPB7S4A")["status"] == "PLANNING" and not _runs("EPB7S4A")
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra": (asked.append(est), (True, "inside the allowance"))[1])
    assert RP.rewrite("EPB7S4A", SLOT, SEAT, EPI._ep_cost("EPB7S4A")) is True and asked == [12.5, 12.5]

def test_the_months_rewrites_are_capped(loop):
    assert core.DEFAULTS["REPAIR_REWRITES_MONTH"][0] == "2"
    loop("REPAIR_REWRITES_MONTH", "1"); _ep("EPB7S4A"); _ep("EPB7S4B", NEXT)
    assert RP.rewrite("EPB7S4A", SLOT, SEAT) is True and RP.rewrite("EPB7S4B", NEXT, SEAT) is False and _row("EPB7S4B")["status"] == "PLANNING"
    loop("REPAIR_REWRITES_MONTH", "0"); _ep("EPB7S4C", PAST)
    assert RP.rewrite("EPB7S4C", PAST, SEAT) is False and not _runs("EPB7S4B") and not _runs("EPB7S4C")

# ------------------------------------------------------------------ 3. never after a picture was paid, never on his fix
def test_a_fix_run_and_a_resume_with_paid_pictures_are_never_rewritten():
    src = inspect.getsource(EPI.produce); assert K4 in src
    i = src.index(K4); pre = [l.strip() for l in src[src.rfind('if not g["ok"]:', 0, i):i].strip().splitlines()]
    assert pre[0] == 'if not g["ok"]:' and len(pre) == 2 and pre[1].startswith("from whatifs.org import salvo as SAL_")      # RUL-MU2fix 21: the one line before it is the salvo import                   # the first line inside the gate's hold ...
    assert i < src.index('CON.owner_card(ep, "script"') and i < src.index('"status": "HOLD_QC"')                         # ... before the hold and its card
    assert '"skipped": "rewrite"' in src[i:i + 400]
    cond = K4[len("if "):-1]; asked = []
    class R: rewrite = staticmethod(lambda *a: asked.append(a) or True)
    for fix, stage, want in ((True, None, 0), (True, "plan", 0), (False, "assets", 0), (False, "hold", 0), (False, None, 1), (False, "plan", 1)):
        asked.clear(); v = eval(cond, {"fix": fix, "stage": stage, "RP": R, "SAL_": type("S", (), {"hold_card": staticmethod(lambda d: None)}), "d": {}, "ep": "E", "slot_iso": SLOT, "g": {"failed": SEAT}, "_ep_cost": lambda e: 7.0})
        assert len(asked) == want and bool(v) is bool(want), (fix, stage)
    assert asked == [("E", SLOT, SEAT, 7.0)]
    pair = type("P", (), {"hold_card": staticmethod(lambda d: ("a card", "x", 24))}); asked.clear()      # RUL-MU2fix 21: a pair video's hold card -> never the base's rewrite
    assert not eval(cond, {"fix": False, "stage": None, "RP": R, "SAL_": pair, "d": {"salvo": 1}, "ep": "E", "slot_iso": SLOT, "g": {"failed": SEAT}, "_ep_cost": lambda e: 7.0}) and asked == []

def test_a_rewrite_run_that_stops_before_the_drop_is_the_hold_of_today(monkeypatch):
    """REVIEW CHANGE 4: a repair run that raises before the drop leaves the hold of today (never FAILED over a held script); after the drop it stands."""
    _ep("EPB7S4A"); _ep("EPB7S4B", NEXT)
    def stops(*a, **k): raise RuntimeError("no servable knowledge for D13 'repair'")
    monkeypatch.setattr(RUN, "work", stops)
    assert RP.rewrite("EPB7S4A", SLOT, SEAT) is False and _row("EPB7S4A")["status"] == "PLANNING"
    def after_the_drop(*a, **k): CON._drop_for_rewrite(a[2], "repair loop: viewer_promise"); raise RuntimeError("the lesson could not be written")
    monkeypatch.setattr(RUN, "work", after_the_drop)
    assert RP.rewrite("EPB7S4B", NEXT, SEAT) is True and _row("EPB7S4B")["status"] == "DROPPED"

# ------------------------------------------------------------------ 4. the proof: the fresh episode's gate; a slot that passed; the problems close
def test_the_fresh_episodes_gate_proves_or_refuses_the_rewrite():
    _ep("EPB7S4A"); assert RP.rewrite("EPB7S4A", SLOT, SEAT) is True; mid = _memos("EPB7S4A")[0]["id"]
    _ep("EPB7S4B")                                                                              # the slot's fresh episode
    ok = RP.proofs("EPB7S4B", "script", {"viewer_promise": "PASS", "joke_density": "PASS"}, [])
    assert ok == [(mid, "repair_verified", "Feature_Ledger:EPB7S4B:script:viewer_promise:PASS")]
    assert RP.proofs("EPB7S4B", "script", {"viewer_promise": "FAIL"}, []) == [(mid, "repair_refused", "Feature_Ledger:EPB7S4B:script:viewer_promise:FAIL")]
    assert RP.proofs("EPB7S4B", "script", {"joke_density": "PASS"}, []) == []                                          # the gate did not check it: nothing is claimed
    assert RP.proofs("EPB7S4B", "final", {"viewer_promise": "PASS"}, []) == []
    MEM.resolve(mid, "D8", *ok[0][1:]); assert _open((mid,)) == []

def test_a_slot_that_passed_refuses_the_waiting_rewrite():
    _ep("EPB7S4A", PAST); assert RP.rewrite("EPB7S4A", PAST, SEAT) is True; old = _memos("EPB7S4A")[0]["id"]
    _ep("EPB7S4C", NEXT); assert RP.rewrite("EPB7S4C", NEXT, SEAT) is True                                             # a rewrite whose slot is still ahead waits
    _ep("EPB7S4B")                                                                              # another slot's episode reaches its script gate
    got = RP.proofs("EPB7S4B", "script", {"joke_density": "PASS"}, [])
    assert got == [(old, "repair_refused", "Episodes:EPB7S4A:DROPPED")]
    MEM.resolve(old, "D8", *got[0][1:]); assert _open((old,)) == []

def test_the_dropped_episodes_problems_close_with_it(loop):
    _ep("EPB7S4A"); assert RP.rewrite("EPB7S4A", SLOT, SEAT) is True
    assert len(MEM.find(None, type="problem_memo", episode_id="EPB7S4A")) == 1
    MEM.sweep_episodes()
    r = MEM.find(None, live=False, type="problem_memo", episode_id="EPB7S4A")
    assert len(r) == 1 and r[0]["status"] == "resolved" and r[0]["resolution"]["kind"] == "episode_closed" and r[0]["resolution"]["ref"] == "Episodes:EPB7S4A:DROPPED"
    _ep("EPB7S4B"); RP.problem("EPB7S4B", "script", "viewer_promise", "w"); CON._drop_for_rewrite("EPB7S4B")             # his Rewrite tap, with the loop off: as before B7
    assert _row("EPB7S4B")["notes"] == "dropped for a rewrite (contract)"
    loop("REPAIR_LOOP_ON", "FALSE"); MEM.sweep_episodes(); assert len(MEM.find(None, type="problem_memo", episode_id="EPB7S4B")) == 1
