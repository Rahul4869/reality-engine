"""v12 B7 - code review round 1 (N\\CODEREVIEW_B7_1.md, typist FIX-B7a): each real finding with a test that fails without its fix (or a pin of the
line a test gap left free). No clock, no randomness: every stamp is the test's own."""
import datetime as dt, inspect, json, os
import pytest
from whatifs import core, contract as CON, episode as EPI, publish as PUB, shorts2 as SH
from whatifs.org import floor as FLOOR, memos as MEM, repairs as RP, runner as RUN, wraps as WR
from tests.test_v12_floor import floor_on, media                    # noqa: F401 - the floor's own fixtures (as tests/test_v12_repair_6.py)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0 = dt.datetime(2026, 11, 20, 12, 0, tzinfo=dt.timezone.utc)
SLOT, PAST = "2099-12-01T15:00:00Z", "2020-01-06T15:00:00Z"
SEAT = [("viewer_promise", "the promise is not met in the first 30 seconds")]
FID = "opening_footage"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _src(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f: return f.read()

def _ep(ep, slot=SLOT): core.store().append("Episodes", [{"episode_id": ep, "slot_et": slot, "status": "PLANNING", "notes": "attempts=1", "updated": "2026-11-20T12:00:00Z"}])

def _row(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)

def _runs(ep, dept): return [r for r in core.store().rows(RUN.STAB) if (r.get("dept"), r.get("episode_id")) == (dept, ep)]

def _failed(eps, fid="one_story", stage="script", now=T0):
    st = core.store(); out = []
    for ep in eps:
        m = WR.gate_memo(ep, stage, fid, f"the test's measured words for {ep}"); m["evidence"][0]["date"] = core.iso(now)[:10]
        out.append(MEM.write(m, st, now)["id"])
    return out

def _shorts(*rows):
    core.store().append("Specials", [dict({"kind": "short", "format": "S1", "premise": "x"}, id=f"SH{i}", ts=core.iso(t), **r) for i, (t, r) in enumerate(rows)])

def _held3():
    _shorts(*[(T0 + dt.timedelta(hours=h), {"status": "HELD (short_plain)", "made": ""}) for h in (0, 1, 2)])
    return T0 + dt.timedelta(hours=2)

def _live_stops(): return MEM.find(core.store(), type="problem_memo", error_class="ShortStop")

# ------------------------------------------------------------------ CR-B7 1: the governor is asked with the whole cost
def test_rewrite_is_asked_with_the_whole_cost():
    core.flush_costs()
    for usd in (0.10, 0.20, 0.30): core.cost("script", "claude", 1, usd, episode="EPB7F1")          # still in core's buffer (fewer than 6 rows, under 45 s)
    want = sum(round(u * core.S("USD_INR", float), 2) for u in (0.10, 0.20, 0.30))
    assert want > 0 and abs(EPI._ep_cost("EPB7F1") - want) < 0.01

# ------------------------------------------------------------------ CR-B7 3 and 6: the kept looks are filed once; a refused replay is loud and keeps them
def _lost(tmp_path, sid):
    d = tmp_path / "floor"; d.mkdir(exist_ok=True)
    rows = [{"ts": "2026-11-20T12:00:00Z", "session_id": sid, "episode_id": "EPB7F3", "family": f, "role": "judge", "order": "1", "status": "counted", "view": ""} for f in ("gemini", "claude")]
    (d / "lost.json").write_text(json.dumps(rows), encoding="utf-8")
    return rows

def _on_log(sid): return [r for r in core.store().rows(FLOOR.LOG) if str(r.get("session_id")) == sid]

def test_kept_looks_are_filed_once(tmp_path, monkeypatch):
    rows = _lost(tmp_path, "S-B7F3"); real = os.remove; seen = []
    def once(p):
        if not seen: seen.append(p); raise PermissionError("the file is in use")
        real(p)
    monkeypatch.setattr(FLOOR.os, "remove", once)
    with pytest.raises(PermissionError): FLOOR._replay(str(tmp_path))
    FLOOR._replay(str(tmp_path))
    assert len(_on_log("S-B7F3")) == len(rows) and not os.path.exists(tmp_path / "floor" / "lost.json")

def test_a_refused_replay_stops_loudly_and_keeps_the_file(tmp_path, monkeypatch):
    _lost(tmp_path, "S-B7F6"); cls = type(core.store()); real = cls.append
    def refuse(self, tab, rows, *a, **k):
        if tab == FLOOR.LOG: raise RuntimeError("the Sheet refused the append")
        return real(self, tab, rows, *a, **k)
    monkeypatch.setattr(cls, "append", refuse)
    with pytest.raises(FLOOR.LogLost): FLOOR._replay(str(tmp_path))
    assert os.path.exists(tmp_path / "floor" / "lost.json") and _on_log("S-B7F6") == []

# ------------------------------------------------------------------ CR-B7 4: another video's memo never breaks this video's gate
def _memo_of(ep, slot, fid="viewer_promise"):
    RUN.work("D13", "repair", ep, lambda b: RP._out(b, ep, "script", [(fid, "w")], {"fixed": False, "rewritten": [fid]}, slot), measure=RP.m_repair, key="rewrite")
    return MEM.find(None, live=False, type="repair_memo", episode_id=ep)[0]["id"]

def test_an_escalated_rewrite_memo_never_breaks_a_later_gate():
    old = _memo_of("EPB7F4A", PAST); _ep("EPB7F4B")
    assert RP.proofs("EPB7F4B", "script", {"joke_density": "PASS"}, []) == [(old, "repair_refused", "Episodes:EPB7F4A:DROPPED")]     # D8 may still refuse it
    MEM.escalate(old, "its clock ran out")
    with pytest.raises(MEM.MemoError): MEM.resolve(old, "D8", "repair_refused", "Episodes:EPB7F4A:DROPPED")                         # past D8: the runner's one try would stop here
    assert RP.proofs("EPB7F4B", "script", {"joke_density": "PASS"}, []) == []

# ------------------------------------------------------------------ CR-B7 5: the sweep reads a rewrite as held
def test_a_rewritten_slot_is_held_in_the_sweep_never_odd():
    assert 'elif r.get("held") or r0.get("held") or r.get("skipped") == "rewrite": res["outcome"] = "held"' in _src("tools/sweep.py")

# ------------------------------------------------------------------ CR-B7 8: a class counts videos, by the failure's own date
def test_one_video_twice_is_one_failure():
    st = core.store(); _failed(["EP1", "EP2"])
    m = WR.gate_memo("EP1", "script", "one_story", "the same video held again"); m["evidence"][0]["date"] = core.iso(T0)[:10]; m["dedupe_key"] += "|again"
    MEM.write(m, st, T0)
    c = RP.classes(st, T0)[("one_story", "script")]
    assert len(c["memos"]) == 3 and c["n"] == 2

def test_a_failure_older_than_the_window_is_not_counted():
    st = core.store(); ids = _failed(["EP1"], now=T0 - dt.timedelta(days=40))
    st.update(MEM.TAB, "id", ids[0], {"updated": core.iso(T0)})                                  # acked or resolved lately: the failure itself is 40 days old
    assert ("one_story", "script") not in RP.classes(st, T0)

# ------------------------------------------------------------------ CR-B7 10: a made Short clears the stop at once
def test_a_made_short_clears_the_stop_at_once(setting):
    setting("SPLIT_ON", "FALSE"); last = _held3()
    assert SH.cadence(last + dt.timedelta(hours=30))[0] is False and len(_live_stops()) == 1
    made = last + dt.timedelta(hours=74); _shorts((made, {"status": "posted", "made": core.iso(made)}))
    assert SH.cadence(made + dt.timedelta(hours=1))[0] is False and _live_stops() == []           # the spacing still answers, the stop is gone

# ------------------------------------------------------------------ CR-B7 16, 18: the lines a test gap left free
def test_a_film_below_the_breakout_bar_is_not_paid_a_jury():
    assert 'not CON.run("final", cctx, ep, write=False, only=(CON.p_critique, CON.p_breakout_bar))["failed"]: cctx["floor"]' in _src("whatifs/episode.py")
    assert CON.p_breakout_bar in [f[2] for f in CON.FEATURES] and CON.p_critique in [f[2] for f in CON.FEATURES]

def test_the_held_script_card_is_asked_with_the_rewrite_answer():
    assert 'extra_, rw_ = RP.card(ep, g["failed"], S_.get("opening")); CON.owner_card(ep, "script", g["failed"], extra_, rewrite=rw_)' in inspect.getsource(EPI.produce)

# ------------------------------------------------------------------ CR-B7 17: each switch off, nothing is repaired
@pytest.mark.parametrize("k", ["ORG_ON", "PALACE_ON"])
def test_each_switch_off_refetch_rewrite_card_and_cadence_do_nothing(setting, tmp_path, k):
    setting(k, "FALSE"); setting("SPLIT_ON", "FALSE"); _ep("EPB7F17")
    man = {"none": "broken", "why": "the archive could not be read"}
    assert RP.refetch("EPB7F17", {}, str(tmp_path), man) is man and not _runs("EPB7F17", "D6")
    assert RP.rewrite("EPB7F17", SLOT, SEAT, 0.0) is False and _row("EPB7F17")["status"] == "PLANNING" and not _runs("EPB7F17", "D13")
    assert RP.card("EPB7F17", [(FID, "x")], man) == ("No picture money was spent.", True)
    last = _held3(); SH.cadence(last + dt.timedelta(hours=30))
    assert _live_stops() == [] and MEM.find(None, live=False, episode_id="EPB7F17") == []

# ------------------------------------------------------------------ CR-B7 19, 20: the digest and the refusals
def test_one_check_at_two_gates_is_two_items():
    st = core.store(); _failed(["EP1", "EP2", "EP3"]); _failed(["EP4", "EP5", "EP6"], stage="final")
    refs = [i["ref"] for i in RP.source(st, T0)]
    assert len(refs) == 2 and len(set(refs)) == 2

def test_a_waived_row_refuses_the_repair():
    RUN.work("D6", "repair", "EPB7F20", lambda b: RP._out(b, "EPB7F20", "script", [(FID, "w")], {"fixed": True}), measure=RP.m_repair, key=FID)
    rm = MEM.find(None, type="repair_memo", episode_id="EPB7F20")[0]["id"]
    for s in ("WAIVED", CON.NA):
        assert (rm, "repair_refused", f"Feature_Ledger:EPB7F20:script:{FID}:{s}") in RP.proofs("EPB7F20", "script", {FID: s}, []), s

# ------------------------------------------------------------------ CR-B7 21: protected, wired, shipped on
def test_the_loop_is_protected_wired_and_shipped_on():
    prot = next(l for l in _src("tools/repair.py").splitlines() if l.startswith("PROTECTED = "))
    assert '"whatifs/org/repairs.py"' in prot
    assert '"wraps": ("whatifs/contract.py", "whatifs/enforce.py", "whatifs/qc.py", "whatifs/fixes.py", "whatifs/org/exam.py", "whatifs/org/repairs.py")' in _src("whatifs/org/registry.py")      # CR-MU2fix 3: merged with V4c's exam.py
    assert core.DEFAULTS["REPAIR_LOOP_ON"][0] == "TRUE"

# ------------------------------------------------------------------ CR-B7 7: a void session whose log is lost removes its viewing
def test_a_void_session_whose_log_is_lost_removes_its_viewing(floor_on, monkeypatch, media, tmp_path):
    monkeypatch.setattr(FLOOR, "view", lambda src, base, s: media["film"])
    up, gone = [], []; real = PUB.drive_upload
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, *a, **k: (lambda r: (up.append((name, r[0])), r)[1])(real(path, name, *a, **k)))
    monkeypatch.setattr(PUB, "drive_delete", lambda vid: gone.append(vid))
    def void_and_lost(*a, **k): raise FLOOR.LogLost([{"session_id": "S-B7F7", "episode_id": "EPB7F7", "status": "counted", "view": ""}], RuntimeError("refused twice"))
    monkeypatch.setattr(FLOOR, "session", void_and_lost)                                          # a void session clears its rows' view, then its log is lost
    r = FLOOR.plain(FLOOR.run(None, "EPB7F7", media["src"], str(tmp_path), (), ()))
    vid = [i for n, i in up if n == "EPB7F7_view.mp4"]
    assert r["status"] == "void" and r["why"] == "the floor could not run: LogLost" and len(vid) == 1 and gone == vid

# ------------------------------------------------------------------ CR-B7 11: a drop that raises after its update keeps its repair memo
def test_a_drop_that_raises_after_its_update_keeps_its_repair_memo(monkeypatch):
    _ep("EPB7F11"); real = CON._drop_for_rewrite
    def drops_then_raises(ep, why="contract"): real(ep, why); raise RuntimeError("the checkpoint could not be cleared")
    monkeypatch.setattr(CON, "_drop_for_rewrite", drops_then_raises)
    assert RP.rewrite("EPB7F11", SLOT, SEAT, 0.0) is True and _row("EPB7F11")["status"] == "DROPPED"
    assert len(MEM.find(None, live=False, type="repair_memo", episode_id="EPB7F11")) == 1

# ------------------------------------------------------------------ CR-B7 12: the repair of a video never made is refused with it
def test_a_killed_episodes_repair_is_refused_with_it():
    _ep("EPB7F12")
    RUN.work("D6", "repair", "EPB7F12", lambda b: RP._out(b, "EPB7F12", "script", [(FID, "w")], {"fixed": True}), measure=RP.m_repair, key=FID)
    core.store().update("Episodes", "episode_id", "EPB7F12", {"status": "KILLED"})
    _ep("EPB7F12B"); _memo_of("EPB7F12B", SLOT); CON._drop_for_rewrite("EPB7F12B", "repair loop: viewer_promise")
    MEM.sweep_episodes()
    m = MEM.find(None, live=False, type="repair_memo", episode_id="EPB7F12")
    assert len(m) == 1 and m[0]["status"] == "resolved" and m[0]["resolution"]["kind"] == "repair_refused" and m[0]["resolution"]["ref"] == "Episodes:EPB7F12:KILLED"
    assert MEM.find(None, live=False, type="repair_memo", episode_id="EPB7F12B")[0]["status"] in MEM.LIVE      # a rewrite waits for its slot's fresh episode

# ------------------------------------------------------------------ RULINGS_U3d 5 (code review 1 of B7 finding 13, FIX-B7b): one new episode per minute
def test_a_second_start_in_the_same_minute_is_refused_and_spends_nothing(monkeypatch):
    """A second NEW long-video start in the minute an Episodes row already holds is refused before anything is spent or written; the id format
    ("EP" + %Y%m%d%H%M) is unchanged. The clock is the test's own (episode.py reads `now_utc` by its own name, so both are set)."""
    monkeypatch.setattr(core, "now_utc", lambda: T0); monkeypatch.setattr(EPI, "now_utc", lambda: T0)
    ep = "EP" + T0.strftime("%Y%m%d%H%M"); core.store().append("Episodes", [{"episode_id": ep, "status": "LIVE"}])
    core.flush_costs(); cost0 = core.store().rows("Cost_Log"); paid = []
    monkeypatch.setattr(EPI, "refresh_spend", lambda: paid.append("refresh_spend"))                      # the first step after the guard
    monkeypatch.setattr(EPI, "fal_allowed", lambda: paid.append("fal_allowed") or False)                # a start past the guard stops at its first paid step
    r = EPI.produce(SLOT)
    assert r == {"ok": False, "skipped": "same_minute", "why": f"episode {ep} exists"}, r
    assert [e["episode_id"] for e in core.store().rows("Episodes")] == [ep] and paid == []
    core.flush_costs(); assert not [c for c in core.store().rows("Cost_Log") if c not in cost0]

# ------------------------------------------------------------------ RUL-MU2fix 21: a pair video keeps the salvo's own clock and counted tries
def test_a_pair_video_keeps_the_salvos_clock():
    """The salvo's tries (SALVO_FLAG_TRIES / SALVO_P2_TRIES) are the counted bound on a pair's re-writes; B7's once-a-slot drop is for every other draw."""
    assert 'and not SAL_.hold_card(d) and RP.rewrite(' in inspect.getsource(EPI.produce)

# ------------------------------------------------------------------ RUL-MU2fix 30 (CR-B7 3): the floor line, behaviourally
def test_a_film_below_the_breakout_bar_is_not_paid_a_jury_even_when_the_critique_passes(monkeypatch, tmp_path):
    """The harness is tests/test_v12_repair_6.py's own (the two real lines of _finish): critique 10, the breakout bar failing -> the floor is never asked."""
    from tests.test_v12_repair_6 import _finish_floor
    seen = []
    def bar_fails(stage, ctx, ep, **k): seen.append(k.get("only")); return {"failed": [("breakout_bar", "below the bar")], "rows": []}
    monkeypatch.setattr(CON, "run", bar_fails)
    asked, cctx = _finish_floor(monkeypatch, tmp_path, 10)
    assert asked == [] and "floor" not in cctx and set(cctx["critique"].values()) == {10} and seen == [(CON.p_critique, CON.p_breakout_bar)], (asked, seen)
