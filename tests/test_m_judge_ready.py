"""Job 26 T12 (F66, F78, F80): every paid start asks ONE function, publicdoor.may_start, before anything is paid; while no calibrated film judge
exists nothing is made, the owner is told once an outage, and a made film with no verdict has an end - judged once when the judge is ready, or lost
and owed after CARD_OLD_DAYS of days a judge could look (B5), never his refusals (B1). Fake mode, no keys, no network."""
import datetime as dt, json, sys
import pytest
from whatifs import core, publicdoor as DOOR, makeup as MU, manage as MG, cli, shorts2 as SH2, spinoff as SPO, episode as EP, launch as LA

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
REFUSED = ("HELD_BY_OWNER", "KILLED", "HELD (his word: Don't publish)")


@pytest.fixture(autouse=True)
def _every_kind_judged(monkeypatch):
    """C2 (22 Dec): these tests are about judge_ready's part of the question (ready or not), so here every kind has its judge; the kinds no judge can pass
    are refused in tests/test_c2_long_stop.py."""
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long", "compilation", "casefiles"))


class Paid(BaseException):
    """Raised by the first step after the question (never swallowed by an `except Exception`): reaching it = the start went on."""


def _ready(version=None):          # E2: the judge is in the code now - a plant carries the judge's CURRENT version, as the judge's own run writes it
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "pass", {"form": "test", "version": DOOR._judge_version() if version is None else version, "mark": 1, "marks": [], "rupees": 0, "run": "t"})
    from tests.test_s1d_look import design_proven; design_proven("D", version)          # JOB 39: the M4 caller patch - the door also needs a passing design row


def _void_lines(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == DOOR.VOID_KEY]


def _paid(monkeypatch, mod, name):
    def boom(*a, **k): raise Paid(name)
    monkeypatch.setattr(mod, name, boom)


# ------------------------------------------------------------------ every paid start asks first
def test_nothing_defaults_to_ready():
    assert DOOR.judge_ready() == (False, "the film judge is not calibrated yet")
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "fail", {"version": "t1"})
    assert DOOR.judge_ready()[0] is False
    _ready(); assert DOOR.judge_ready()[0] is True
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "fail", {"version": "t2"})            # the NEWEST row decides
    assert DOOR.judge_ready()[0] is False


def test_a_pass_counts_for_the_judges_current_version_only(monkeypatch):
    from whatifs import filmjudge as FJ          # E2: the real judge (a stand-in module was read while there was none)
    _ready("v1"); monkeypatch.setattr(FJ, "version", lambda: "v2")
    assert DOOR.judge_ready() == (False, "the film judge changed since its last calibration")
    _ready("v2"); assert DOOR.judge_ready()[0] is True


def _plant_cli(monkeypatch):
    ran = []
    monkeypatch.setattr(EP, "produce", lambda slot: ran.append(("produce", slot)) or {"ok": False})
    for f in ("research_catch_up", "council_catch_up", "strategy_catch_up", "learning_catch_up"):
        monkeypatch.setattr(cli, f, lambda *a, f=f, **k: ran.append((f,)))
    return ran


def test_cli_produce_asks_first_before_any_catch_up(monkeypatch, capsys):
    ran = _plant_cli(monkeypatch); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "produce", "2026-12-19T13:30:00Z"])
    cli.main()
    assert ran == [] and json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": False, "skipped": "judge_void"}
    _ready(); cli.main()                                                         # guard: a ready judge, the job runs as before
    assert [r[0] for r in ran] == ["research_catch_up", "council_catch_up", "strategy_catch_up", "learning_catch_up", "produce"], ran


def test_produce_slot_asks_first(monkeypatch):
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, ""))
    asked = []; monkeypatch.setattr(MG.G, "can_start_episode", lambda: asked.append(1) or (False, "count"))
    assert MG._produce_slot([]) is None and asked == []                          # nothing past the question: no budget gate, no row, no start
    _ready(); MG._produce_slot([]); assert asked == [1]


def test_episode_produce_asks_first(monkeypatch):
    _paid(monkeypatch, LA, "due_check")                                          # the first step after the question (the free upload check, then the paid work)
    slot = (core.now_utc() + dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = EP.produce(slot)
    assert r["ok"] is False and r["skipped"] == "judge_void" and core.store().rows("Episodes") == []
    _ready()
    with pytest.raises(Paid): EP.produce(slot)


def test_shorts2_run_asks_first_for_push_orders_voice_waits_and_force(monkeypatch):
    _paid(monkeypatch, LA, "due_check")
    for kw in ({"force": True}, {"skip_wait": True, "force": True}):
        r = SH2.run(**kw)
        assert r == {"ok": False, "skipped": "judge_void", "why": "the film judge is not calibrated yet"}, kw
    monkeypatch.setattr(SH2, "due", lambda now=None, skip_wait=False: True)      # a push order or a voice that waited makes it due: still asked
    assert SH2.run()["skipped"] == "judge_void"
    assert core.store().rows("Specials") == []
    _ready()
    with pytest.raises(Paid): SH2.run(force=True)


def test_spinoff_paid_entries_ask_first(monkeypatch):
    from whatifs import contract as CON
    _paid(monkeypatch, SPO, "pick_cases"); _paid(monkeypatch, CON, "_channel_lock")
    assert SPO.run(force=True) == {"ok": False, "why": "not made: the film judge is not calibrated yet"}
    assert SPO.compile_month(force=True) == {"ok": False, "why": "not made: the film judge is not calibrated yet"}
    _ready()
    with pytest.raises(Paid): SPO.run(force=True)
    with pytest.raises(Paid): SPO.compile_month(force=True)


def _tick_dispatch(monkeypatch, setting):
    """The tick's three dispatches due at once; returns the list of what was dispatched."""
    from whatifs import builds as BLD, machine_time as MT
    sent = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: sent.append((wf, dict(inputs or {}))) or True)
    monkeypatch.setattr(MT, "room", lambda kind: (True, ""))
    for k, v in (("SHORTS_LAST_DISPATCH", ""), ("CASEFILES_ON", "TRUE"), ("CASEFILES_DAY", "1"), ("CASEFILES_CASES", "1"), ("CASEFILES_LAST_DISPATCH", ""),
                 ("COMPILATION_LAST_DISPATCH", "")): setting(k, v)
    monkeypatch.setattr(SH2, "due", lambda now=None, skip_wait=False: True)
    monkeypatch.setattr(SPO, "eligible", lambda *a, **k: [{"episode_id": "EPC1"}])
    monkeypatch.setattr(SPO, "due", lambda now=None: True)
    from whatifs import contract as CON
    monkeypatch.setattr(CON, "_channel_lock", lambda *a, **k: "")
    return sent


def test_the_short_dispatch_and_the_compilation_and_case_files_dispatches_ask_first(monkeypatch, setting):
    sent = _tick_dispatch(monkeypatch, setting)
    MG.tick()
    kinds = [i.get("kind") for wf, i in sent if wf == "special.yml"]
    assert kinds == [], sent                                                     # not one paid job dispatched
    assert not core.S("SHORTS_LAST_DISPATCH") and not core.S("CASEFILES_LAST_DISPATCH") and not core.S("COMPILATION_LAST_DISPATCH")
    _ready(); MG.tick()                                                          # guard: a ready judge, the tick dispatches as before
    kinds = [i.get("kind") for wf, i in sent if wf == "special.yml"]
    assert {"short", "casefiles", "compilation"} <= set(kinds), sent


def test_the_line_is_said_once_per_outage():
    for _ in range(3): assert DOOR.may_start("short")[0] is False
    rows = _void_lines(); assert len(rows) == 1 and rows[0]["status"] in ("OPEN", "QUEUED")
    assert "No Short or video is made or paid for meanwhile: the film judge cannot pass a film yet (the film judge is not calibrated yet)." in rows[0]["text"]
    _ready(); assert DOOR.may_start("long")[0] is True
    assert _void_lines()[0]["status"] == "ANSWERED"                              # the line is closed when the judge is ready again
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "fail", {"version": "t2"})             # a second outage: told once more
    DOOR.may_start("short"); DOOR.may_start("long")
    assert len(_void_lines()) == 2


# ------------------------------------------------------------------ a film with no verdict has an end
def _short_waiting(sid, status=None):
    core.store().append("Specials", [{"id": sid, "kind": "short", "status": status or DOOR.NO_VERDICT, "ts": core.iso(T0), "made": core.iso(T0)}])      # made: its file is finished


def _long_waiting(ep, status=None, slot="2026-12-05T15:00:00Z"):
    core.store().append("Episodes", [{"episode_id": ep, "title": f"Film {ep}", "status": status or DOOR.NO_VERDICT, "yt_id": "abcDEF12345", "slot_et": slot,
                                      "updated": core.iso(T0), "notes": ""}])


def _status(tab, key, i): return next(r for r in core.store().rows(tab) if r[key] == i)["status"]


def test_a_waiting_film_is_judged_once_when_the_judge_is_ready(monkeypatch):
    calls = []
    monkeypatch.setattr(DOOR, "_judge", lambda: (lambda fid, kind, path: calls.append(fid) or ("pass", {"digest": "d1", "version": "t1"})))
    _short_waiting("SHW1")
    DOOR.sweep(T0); assert calls == []                                           # no calibrated judge: nobody is asked
    _ready(); out = DOOR.sweep(T0 + dt.timedelta(hours=1))
    assert out["judged"] == ["SHW1"] and calls == ["SHW1"] and DOOR.verdict("SHW1") == ("pass", "d1")
    DOOR.sweep(T0 + dt.timedelta(hours=2)); assert calls == ["SHW1"]             # judged ONCE: its verdict stands


def test_a_film_waiting_14_judged_days_is_lost_and_owed_with_one_line():
    _ready(); _short_waiting("SHW2")
    DOOR.sweep(T0)
    for d in range(1, 14): assert DOOR.sweep(T0 + dt.timedelta(days=d))["lost"] == []
    out = DOOR.sweep(T0 + dt.timedelta(days=14))
    assert out["lost"] == ["SHW2"] and _status("Specials", "id", "SHW2") == "FILE_HELD (no film verdict)"
    from whatifs import shorts2 as SH
    assert SH._file_held(next(r for r in core.store().rows("Specials") if r["id"] == "SHW2"))      # the FILE_HELD family: its place is owed
    DOOR.sweep(T0 + dt.timedelta(days=15))
    lines = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("doorlost|")]
    assert len(lines) == 1 and "waited 14 days" in lines[0]["text"]


def test_days_without_a_calibrated_judge_do_not_count_toward_14():
    _short_waiting("SHW3")
    for d in range(0, 18): DOOR.sweep(T0 + dt.timedelta(days=d))                 # 17 days with no judge that could look
    _ready()
    for d in range(18, 21): assert DOOR.sweep(T0 + dt.timedelta(days=d))["lost"] == []
    assert _status("Specials", "id", "SHW3") == DOOR.NO_VERDICT and DOOR.waited_h("SHW3") == 72.0


def test_a_paused_tick_counts_nothing():
    _ready(); _short_waiting("SHW4")
    DOOR.sweep(T0)
    for d in range(1, 20): DOOR.sweep(T0 + dt.timedelta(days=d), paused=True)
    DOOR.sweep(T0 + dt.timedelta(days=20))
    assert DOOR.waited_h("SHW4") == 24.0 and _status("Specials", "id", "SHW4") == DOOR.NO_VERDICT


def test_the_cells_zero_means_nothing_lapses(setting):
    setting(DOOR.LOST_DAYS_CELL, "0"); _ready(); _short_waiting("SHW5")
    for d in range(0, 40): assert DOOR.sweep(T0 + dt.timedelta(days=d))["lost"] == []


def test_the_sweep_never_judges_his_refusals(monkeypatch):
    calls = []
    monkeypatch.setattr(DOOR, "_judge", lambda: (lambda fid, kind, path: calls.append(fid) or ("pass", {})))
    _ready()
    for i, s in enumerate(REFUSED): _short_waiting(f"SHR{i}", s); _long_waiting(f"EPR{i}", s)
    before = json.dumps([core.store().rows("Specials"), core.store().rows("Episodes")], sort_keys=True)
    for d in range(0, 30): out = DOOR.sweep(T0 + dt.timedelta(days=d)); assert out == {"judged": [], "lost": []}
    assert calls == [] and json.dumps([core.store().rows("Specials"), core.store().rows("Episodes")], sort_keys=True) == before


def test_a_lost_long_with_a_yt_id_is_counted_lost():
    _ready(); _long_waiting("EPL1")
    DOOR.sweep(T0); out = DOOR.sweep(T0 + dt.timedelta(days=14))
    e = next(r for r in core.store().rows("Episodes") if r["episode_id"] == "EPL1")
    assert out["lost"] == ["EPL1"] and e["status"] == "SKIPPED" and MU.NO_VERDICT_NOTE in e["notes"] and e["yt_id"] == "abcDEF12345"
    assert MU.long_lost("2026-12", now=T0 + dt.timedelta(days=14)) == 1


def test_an_open_approval_with_no_verdict_is_waiting_too():
    _long_waiting("EPA1", "AWAITING_APPROVAL"); _short_waiting("SHA1", "AWAITING_APPROVAL")
    assert {(f, k) for f, k, _p in DOOR.waiting(T0)} == {("EPA1", "long"), ("SHA1", "short")}
    DOOR.record("SHA1", "fail", {}, "d", "t1")                                   # a film with a verdict no longer waits
    assert {f for f, _k, _p in DOOR.waiting(T0)} == {"EPA1"}
