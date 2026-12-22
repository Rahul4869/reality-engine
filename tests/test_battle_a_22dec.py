"""BATTLE A (22 Dec 2026): the code private at no cost - a quiet day of machine time at USD 0.15 or less, a repair's Checks in its cheapest honest form, a wait that costs
more than it saves is not waited, GitHub's room beside the free 12, the order of what is held at 10 of the 12, and nothing of ours that needs public code."""
import datetime as dt, json, os, re
import pytest
from whatifs import core
from tests.test_pr11_growth import _LiveSheet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ 1a. the learning run's first step: the Sheet's tabs in 3 reads, not two for every tab
class _Counted(_LiveSheet):
    """The Sheet in memory that also answers values:batchGet as Google does: one valueRange a range, no 'values' on an empty one."""
    def __init__(self, ladder, width=32, short=0, empty=()):
        super().__init__(ladder, width); self.gets = []; self.short = short; self.empty = set(empty)
    def _req(self, method, url, **kw):
        if method == "GET": self.gets.append(url)
        if url.endswith("/values:batchGet"):
            tabs = [r.split("!")[0].strip("'") for r in kw["params"]["ranges"]]
            vr = [({} if t in self.empty or not self.v[t] else {"values": [list(self.v[t][0])]}) for t in tabs]
            return {"valueRanges": vr[self.short:]}
        return super()._req(method, url, **kw)

def test_the_tabs_are_checked_in_three_reads(monkeypatch):
    # measured on 21 Dec: two reads for each of 122 tabs at Google's 50 a minute = 5 minutes of a paid machine every day, waiting
    sh = _Counted(core.TABS["Ladder"]); sh.ensure_tabs()
    assert len(sh.gets) <= 3 and sh.puts == [], (len(sh.gets), sh.puts)

def test_a_missing_column_is_still_added_once_and_the_tab_grows_first():
    old = core.TABS["Ladder"][:-1]; sh = _Counted(old, width=len(old)); sh.ensure_tabs()
    assert sh.v["Ladder"][0] == core.TABS["Ladder"] and sh.puts == [("Ladder", 1)] and sh.w["Ladder"] >= len(core.TABS["Ladder"])
    n = len(sh.gets); sh.ensure_tabs(); assert sh.puts == [("Ladder", 1)] and len(sh.gets) - n <= 3

def test_a_batch_that_came_back_short_is_never_read_as_empty_tabs():
    # one answer too few: every tab would be read as its neighbour. The tabs are then asked one by one, as before, and no header is written over
    sh = _Counted(core.TABS["Ladder"], short=1); before = {t: [list(r) for r in v] for t, v in sh.v.items()}; sh.ensure_tabs()
    assert sh.v == before and sh.puts == [] and len(sh.gets) > len(core.TABS)

def test_a_tab_the_batch_calls_empty_is_asked_once_more_before_its_header_is_written():
    sh = _Counted(core.TABS["Ladder"], empty={"Ladder"}); sh.ensure_tabs()
    assert sh.puts == [], "row 1 was there: a batch that lost it must not have it written again"
    sh.v["Ladder"] = []; sh.ensure_tabs(); assert sh.v["Ladder"][0] == core.TABS["Ladder"] and sh.puts == [("Ladder", 1)]

# ------------------------------------------------------------------ 1b. a pass of the clock with nothing due is a light one
from whatifs import quietday as QD
T0 = dt.datetime(2027, 1, 12, 6, 0, tzinfo=dt.timezone.utc)          # 11:30 in India, a day after the switch to private
M = lambda n: T0 + dt.timedelta(minutes=n)

@pytest.fixture
def quiet(setting, monkeypatch):
    for k, v in (("TICK_LIGHT_ON", "TRUE"), ("TICK_QUIET_MIN", "105"), ("TICK_QUIET_UNTIL", ""), ("SHORTS_TRACK_ON", "FALSE"), ("DIGEST_WA_ON", "FALSE"), ("NEEDS_HOUR_IST", "6")): setting(k, v)
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "may_start", lambda kind="short", *a, **k: (False, "test"))
    return setting

def test_nothing_due_the_next_passes_are_light_and_never_longer_than_the_limit(quiet):
    assert QD.light(T0) is False                                                                  # no full pass has said so yet
    QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == core.iso(M(105))
    assert QD.light(M(50)) is True and QD.light(M(104)) is True and QD.light(M(105)) is False      # GitHub's clock comes about every 50 minutes: two light passes, then a full one
    core.set_setting("TICK_QUIET_UNTIL", core.iso(M(9000))); assert QD.light(M(50)) is False       # a time further away than the limit is never obeyed (a cell written wrong, a clock that ran wild)
    core.set_setting("TICK_QUIET_UNTIL", "nonsense"); assert QD.light(M(50)) is False
    QD.after("idle", T0, M(1)); core.set_setting("TICK_LIGHT_ON", "FALSE"); assert QD.light(M(50)) is False

@pytest.mark.parametrize("action", ["produce", "release1", "busy", "waiting_for_voice_pick", ""])
def test_a_pass_that_did_or_found_something_is_followed_by_a_full_one(quiet, action):
    core.set_setting("TICK_QUIET_UNTIL", core.iso(M(100))); QD.after(action, T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == ""

def _row(tab, **k): core.store().append(tab, [k])

ALIVE = [("a video being made", lambda: _row("Episodes", episode_id="E1", status="VISUALS", slot_et=core.iso(M(9000)))),
         ("a video before or after its hour", lambda: _row("Episodes", episode_id="E1", status="LIVE", yt_id="Y", slot_et=core.iso(M(-40 * 60)))),
         ("a Short on its way out", lambda: (_row("Specials", id="S1", kind="short", ts=core.iso(M(-90)), made=core.iso(M(-60))), _row("Release_Sheet", id="S1", platform="youtube", kind="short", state="SENDING", ts=core.iso(M(-60))))),
         ("a Short waiting for its sharp picture", lambda: _row("HD_Wait", vid="V", kind="short", uploaded=core.iso(M(-30)), state="WAITING")),
         ("a Short in its first hours", lambda: _row("Specials", id="S1", kind="short", yt_id="Y1", ts=core.iso(M(-200)), made=core.iso(M(-180)))),
         ("a Short is due", lambda: None)]

@pytest.mark.parametrize("what,put", ALIVE, ids=[a[0] for a in ALIVE])
def test_while_something_lives_every_pass_is_a_full_one(quiet, monkeypatch, what, put):
    from whatifs import shorts2 as SH2
    if what == "a Short is due": monkeypatch.setattr(SH2, "due", lambda *a, **k: True)
    put(); QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == "", what

def test_the_quiet_ends_at_the_first_thing_with_a_time(quiet):
    _row("Specials", id="S1", kind="short", yt_id="Y1", ts=core.iso(M(-24 * 60 + 40)), made=core.iso(M(-24 * 60 + 40)))      # its 24-hour mark is in 40 minutes: breakout.monitor reads it then
    QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == core.iso(M(40))
    _row("Owner_Actions", id="A1", kind="creative_review", status="OPEN", created=core.iso(M(-60)), expires_at=core.iso(M(25)))      # his silence decides in 25 minutes
    QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == core.iso(M(25))
    quiet("DIGEST_WA_ON", "TRUE"); quiet("DIGEST_DAILY_HOUR_IST", "12")                             # his morning message, at 12:00 in India here
    core.store().update("Owner_Actions", "id", "A1", {"status": "ANSWERED"}); core.store().update("Specials", "id", "S1", {"ts": core.iso(M(-60 * 100)), "made": core.iso(M(-60 * 100))})
    QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == core.iso(M(30))

def test_what_cannot_be_read_is_never_called_quiet(quiet, monkeypatch):
    monkeypatch.setattr(QD, "_ends", lambda *a: 1 / 0)
    QD.after("idle", T0, M(1)); assert core.S("TICK_QUIET_UNTIL") == ""

def _tick(monkeypatch, tmp_path, argv=("tick",)):
    import runpy, sys
    out = tmp_path / "gh"; out.write_text(""); monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setattr(sys, "argv", ["whatifs.cli", *argv])
    try: runpy.run_module("whatifs.cli", run_name="__main__")
    except SystemExit as e: assert e.code in (None, 0), e.code
    return dict(l.split("=", 1) for l in out.read_text().splitlines() if "=" in l)

def test_the_live_clock_takes_the_light_pass_and_his_tap_ends_it(quiet, monkeypatch, tmp_path):
    from whatifs import manage as MG, dash as DS
    went = []; monkeypatch.setattr(MG, "tick", lambda: went.append("full") or {"action": "idle"}); monkeypatch.setattr(MG, "kill_check", lambda: went.append("kill")); monkeypatch.setattr(DS, "kept", lambda: "2")
    a = _tick(monkeypatch, tmp_path); assert went == ["full"] and a["action"] == "idle" and core.S("TICK_QUIET_UNTIL")
    a = _tick(monkeypatch, tmp_path); assert went == ["full", "kill"] and a["action"] == "quiet" and a["inbox"] == "2"      # his KILL and what he gave are looked at in every pass
    monkeypatch.setattr(MG, "money_check", lambda: None, raising=False)
    _tick(monkeypatch, tmp_path, ("sheets",)); assert core.S("TICK_QUIET_UNTIL") == ""                                       # any other job of the pipeline (his tap, a Short's, a release) ends the quiet
    a = _tick(monkeypatch, tmp_path); assert went[-1] == "full"

def test_a_look_never_ends_the_quiet(quiet, monkeypatch, tmp_path):
    core.set_setting("TICK_QUIET_UNTIL", core.iso(core.now_utc() + dt.timedelta(minutes=60))); before = core.S("TICK_QUIET_UNTIL")
    _tick(monkeypatch, tmp_path, ("preprod", "--check")); assert core.S("TICK_QUIET_UNTIL") == before

# ------------------------------------------------------------------ 1c. the hourly look of pre-production is part of the clock's full pass
def test_the_clock_starts_pre_production_and_no_schedule_looks_beside_it(quiet, monkeypatch):
    import yaml
    from whatifs import builds as BLD, preprod as PP, manage as MG
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "preprod.yml"), encoding="utf-8")); on = wf.get("on", wf.get(True))
    assert "schedule" not in on and "workflow_dispatch" in on, "one paid look an hour beside the clock's own"
    sent = []; monkeypatch.setattr(BLD, "dispatch", lambda w, i=None: sent.append((w, i)) or True); ans = ["yes"]
    monkeypatch.setattr(PP, "run", lambda force=False, check_only=False: ans[0] if check_only else 1 / 0); monkeypatch.setattr(MG, "paused", lambda: False)
    QD.after("idle", T0, M(1)); assert sent == [("preprod.yml", {})]
    QD.after("idle", M(20), M(21)); assert len(sent) == 1                                             # its job runs or was just asked for: once an hour at most
    QD.after("idle", M(70), M(71)); assert len(sent) == 2
    ans[0] = "no"; QD.after("idle", M(140), M(141)); assert len(sent) == 2
    ans[0] = "yes"; monkeypatch.setattr(MG, "paused", lambda: True); QD.after("paused", M(300), M(301)); assert len(sent) == 2      # never in a pause

# ------------------------------------------------------------------ 1d. the learning run: a tab read once is kept a minute, and nothing is installed it never asks for
def test_the_learning_run_keeps_its_reads_as_the_clock_does(monkeypatch, tmp_path, setting):
    from whatifs import cli
    seen = []
    class St:
        def __init__(s, real): s.r = real
        def hold(s, tabs, keep): seen.append(("hold", tuple(tabs), keep)); return 0
        def __getattr__(s, k): return getattr(s.r, k)
    st = St(core.store()); monkeypatch.setattr(core, "_store", st)
    for f in ("research_round", "council_round", "strategy_round", "librarian_round", "parts_round"): monkeypatch.setattr(cli, f, lambda f=f: seen.append(f))
    from whatifs import manage as MG; from whatifs.org import runner as ORG
    monkeypatch.setattr(ORG, "work", lambda *a, **k: seen.append("learn")); monkeypatch.setattr(ORG, "daily_check", lambda: None); monkeypatch.setattr(MG, "money_check", lambda: None)
    import sys; monkeypatch.setattr(sys, "argv", ["whatifs.cli", "learn"]); cli.main()
    assert seen[0] == ("hold", (), core.TICK_READ_KEEP_S) and seen[1] == "research_round" and "learn" in seen, seen[:4]

def test_the_learning_run_installs_no_speech_or_depth_model():
    import yaml
    steps = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "learn.yml"), encoding="utf-8"))["jobs"]["run"]["steps"]; run = "\n".join(str(s.get("run") or "") for s in steps)
    assert "torch" not in run and "requirements.txt" not in run and not any("huggingface" in json.dumps(s) for s in steps)      # measured 17 and 21 Dec: 36 to 44 s of every run for models it never loads

# ------------------------------------------------------------------ 2. a repair's Checks: what it touches first, then the whole suite once, two halves a machine
import subprocess, sys, yaml
from tests import _shard as SH
def _wf(f): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8"))

def test_two_halves_of_a_part_are_the_part_and_no_test_is_run_twice_or_never():
    ids = [f"tests/test_x_{k % 41}.py::test_{k}" for k in range(900)]
    for i in range(1, 7):
        whole = [x for x in ids if SH.in_shard(x, i, 6)]; halves = [[x for x in ids if SH.in_shard(x, *SH.from_env({"RE_SHARD": f"{i}/6", "RE_HALF": h}))] for h in "12"]
        assert sorted(halves[0] + halves[1]) == sorted(whole) and not set(halves[0]) & set(halves[1]) and all(halves), i
    assert SH.from_env({"RE_HALF": "2"}) == (2, 2) and SH.from_env({"RE_SHARD": "3/6", "RE_HALF": ""}) == (3, 6)
    for bad in ("0", "3", "x", "1/2"):
        with pytest.raises(SH.UsageError, match="RE_HALF"): SH.from_env({"RE_SHARD": "1/6", "RE_HALF": bad})

def _unit(): return next(s for s in _wf("checks.yml")["jobs"]["guard_and_rehearsal"]["steps"] if str(s.get("name", "")).startswith("Unit tests"))

@pytest.mark.parametrize("fail", ["", "1", "2"])
def test_the_unit_step_runs_both_halves_and_a_red_half_is_red(tmp_path, fail):
    # the step's own script over a stand-in python: each half has its own work folder, both logs are told, either red half ends the step red
    b = tmp_path / "bin"; b.mkdir(); said = tmp_path / "said"
    (b / "python").write_text(f'#!/bin/bash\nif [ "$2" = "pytest" ]; then echo "half=$RE_HALF work=$WI_WORK $*" >> "{said}"; echo "3 passed"; [ "$RE_HALF" = "{fail}" ] && exit 1; exit 0; fi\necho "report $*" >> "{said}"\n'); (b / "python").chmod(0o755)
    p = subprocess.run(["bash", "-e", "-c", _unit()["run"]], env={"PATH": f"{b}:/usr/bin:/bin", "RUNNER_TEMP": str(tmp_path), "RE_SHARD": "1/6"}, capture_output=True, text=True)
    lines = said.read_text().splitlines(); runs = sorted(l for l in lines if l.startswith("half")); works = {l.split("work=")[1].split(" ")[0] for l in runs}
    assert [r[:6] for r in runs] == ["half=1", "half=2"] and len(works) == 2 and all("pytest tests -q" in r for r in runs), lines
    assert len([l for l in lines if l.startswith("report")]) == 2 and (p.returncode != 0) == bool(fail), (lines, p.returncode)

from tools import touched as TC
def test_what_a_change_touches_is_picked_by_what_the_tests_say_of_it():
    got = TC.picks(["whatifs/quietday.py"]); assert got[0] == "tests/test_battle_a_22dec.py" and "tests/test_docs_current.py" in got and len(got) <= TC.MOST
    got = TC.picks(["tests/test_split_suite.py", "docs/CURRENT/CONCEPT.md"]); assert got[0] == "tests/test_split_suite.py"
    got = TC.picks([".github/workflows/learn.yml"]); assert "tests/test_pr11_growth.py" in got or "tests/test_battle_a_22dec.py" in got
    assert TC.picks([]) == [] and TC.picks(["tests/gone.py"]) == ["tests/test_docs_current.py"]
    assert len(TC.picks(["whatifs/core.py"])) == TC.MOST                                               # a file every test names: the ones that say most of it, never all of them

@pytest.mark.parametrize("rc,ended", [(0, 0), (1, 1), (2, 2), (5, 0), (124, 0)])
def test_a_red_first_look_stops_the_suite_and_one_out_of_time_does_not(monkeypatch, rc, ended):
    monkeypatch.setattr(TC, "changed", lambda: ["whatifs/quietday.py"]); ran = []
    monkeypatch.setattr(TC.subprocess, "call", lambda c, **k: ran.append(c) or rc); assert TC.main() == ended and ran[0][:2] == ["timeout", str(TC.MINUTES * 60)]

def test_the_suite_starts_only_behind_a_green_first_look_and_only_once():
    ck = _wf("checks.yml"); f, g = ck["jobs"]["touched_first"], ck["jobs"]["guard_and_rehearsal"]
    assert g["needs"] == ["already_green", "touched_first"] and "needs.touched_first.result != 'failure'" in g["if"] and "needs.already_green.outputs.seen != 'yes'" in g["if"]
    assert f["if"] == "github.ref != 'refs/heads/main'" and "secrets." not in json.dumps(f) and any(s.get("run") == "python tools/touched.py" for s in f["steps"])
    assert ck["permissions"] == {"contents": "read"}
    from whatifs import builds as BLD                                                                    # a change whose first look was red is red for his Merge: its skipped suite is no pass
    import requests
    runs = lambda first: [{"name": "touched_first", "status": "completed", "conclusion": first}, {"name": "guard_and_rehearsal", "status": "completed", "conclusion": "skipped" if first != "success" else "success"}]
    class R:
        status_code = 200
        def __init__(s, x): s.x = x
        def json(s): return {"check_runs": s.x}
    mp = pytest.MonkeyPatch()
    try:
        mp.setattr(BLD, "FAKE", False); mp.setattr(BLD, "_h", lambda: {})
        for first, want in (("failure", "red"), ("success", "green")):
            mp.setattr(requests, "get", lambda *a, first=first, **k: R(runs(first))); assert BLD.commit_state("s") == want
    finally: mp.undo()

# ------------------------------------------------------------------ 3. a wait for a half-price answer is paid by the minute while the code is private
from whatifs import machine_time as MT, models as MDL, allin as AI, notify as NT

@pytest.fixture
def github(monkeypatch, setting):
    monkeypatch.setenv("GITHUB_ACTIONS", "true"); monkeypatch.setattr(MT.os, "cpu_count", lambda: 2); monkeypatch.setattr(MT, "_VIS", [])      # a test before this one may have read the visibility for its run
    return lambda vis: setting("REPO_VISIBILITY", vis)

def test_a_wait_is_as_long_as_it_pays_and_free_code_waits_as_before(github, monkeypatch):
    github("private"); assert MT.wait_most_min(0.12) == pytest.approx(10.0)                          # half of what it saves, at USD 0.006 a minute: the other half stays saved
    monkeypatch.setattr(MT.os, "cpu_count", lambda: 1); assert MT.wait_most_min(0.12) == pytest.approx(30.0)      # the slim machine
    github("public"); assert MT.wait_most_min(0.01) is None
    github("private"); monkeypatch.delenv("GITHUB_ACTIONS"); assert MT.wait_most_min(0.01) is None   # not on GitHub's machine: nobody bills the minutes

def _batch(monkeypatch, setting, ends_after):
    import types
    clk = [1000.0]; seen = []
    monkeypatch.setattr(MDL, "FAKE", False); monkeypatch.setattr(MDL.time, "time", lambda: clk[0]); monkeypatch.setattr(MDL.time, "sleep", lambda s: clk.__setitem__(0, clk[0] + s))
    monkeypatch.setattr(MDL, "_claude_body", lambda *a, **k: ({}, {}, {}, 0, "m", "low")); monkeypatch.setattr(MDL, "ask", lambda *a, **k: "DIRECT")
    from whatifs import governor as G
    monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: True)
    msg = {"content": [{"type": "text", "text": "HALF"}], "usage": {"input_tokens": 10, "output_tokens": 10}}
    def post(u, **k): seen.append("cancel" if u.endswith("/cancel") else "batch"); return types.SimpleNamespace(status_code=200, json=lambda: {"id": "b1"}, text="")
    def get(u, **k):
        if u.endswith("results"): return types.SimpleNamespace(text=json.dumps({"result": {"type": "succeeded", "message": msg}}))
        return types.SimpleNamespace(json=lambda: {"processing_status": "ended" if clk[0] - 1000 >= ends_after or "cancel" in seen else "in_progress", "results_url": "results"})
    monkeypatch.setattr(MDL.requests, "post", post); monkeypatch.setattr(MDL.requests, "get", get)
    return lambda big: (MDL.ask_batch("brief", "s", "p" * (400000 if big else 40), want_json=False, max_tokens=8000 if big else 100, force=True, episode="EPWAIT"), seen, clk[0] - 1000)

def test_a_small_answer_is_asked_at_once_a_big_one_waits_bounded(github, monkeypatch, setting):
    github("private"); run = _batch(monkeypatch, setting, 90)
    assert run(False) == ("DIRECT", [], 0.0)                                                        # it saves a tenth of a cent: no paid minute is waited for it
    out, seen, took = run(True); assert out == "HALF" and seen == ["batch"] and took >= 90           # it saves many minutes' worth

def test_a_big_answer_that_does_not_come_is_left_when_the_wait_is_used_up(github, monkeypatch, setting):
    github("private"); out, seen, took = _batch(monkeypatch, setting, 10 ** 6)(True)
    assert "cancel" in seen and took < 25 * 60, (seen, took)                                         # before: 40 minutes of a paid machine

def test_on_free_machines_the_small_answer_still_takes_half_price(github, monkeypatch, setting):
    github("public"); assert _batch(monkeypatch, setting, 90)(False)[0] == "HALF"

# ------------------------------------------------------------------ 5. at 10 of the 12 used: learning, trends and research first, then repairs that stop nothing; never a Short
from tests.test_pr10_machine_time import _plant, _rows, _screens, T20

def test_the_order_of_what_is_held(github, setting, monkeypatch):
    _screens(monkeypatch, setting); github("private"); quiet_, loud = ("learn", "trends", "research", "repair_small"), ("short", "produce", "repair", "build")
    setting("MACHINE_EST_USD", "base_day=0.05,produce=0.1,short=0.1,build=0.05,checks=0.05,prod_month=0.1")      # a month that still carries every big job
    _plant(setting, T20, 9.9); assert all(MT.room(k, T20)[0] for k in quiet_ + loud)
    _plant(setting, T20, 10.1); assert not any(MT.room(k, T20)[0] for k in quiet_) and all(MT.room(k, T20)[0] for k in loud), [MT.room(k, T20) for k in quiet_ + loud]
    assert "USD 10.10 of the 12" in MT.room("learn", T20)[1]
    setting("MACHINE_LIMIT_USD", "22"); assert not MT.room("learn", T20)[0]; setting("MACHINE_LIMIT_USD", "12")      # a budget of his past the 12 is his money, not more room for these
    _plant(setting, T20, 13.0); assert not MT.room("learn", T20)[0]                                  # past the free 12 the minutes are his money: still held
    _plant(setting, T20, 10.1, at_h=4); assert MT.room("learn", T20) == (True, "")                  # an old count holds nothing
    _plant(setting, T20, 10.1); github("public"); assert MT.room("learn", T20) == (True, "")        # free machines: nothing is held
    github("private"); setting("MACHINE_HOLD_LEFT_USD", "0"); assert MT.room("learn", T20) == (True, "")      # his switch

def test_a_short_is_never_held_however_little_is_left(github, setting):
    github("private"); _plant(setting, T20, 11.99); assert MT.room("short", T20) == (True, "") and not MT.room("produce", T20)[0]

def _shut_now(setting): _plant(setting, core.now_utc(), 10.5)

def test_the_learning_run_is_held_at_most_two_days_in_a_row_and_never_by_hand(github, setting, monkeypatch, tmp_path):
    from whatifs import cli
    ran = []; monkeypatch.setattr(cli, "research_round", lambda: ran.append(1)); github("private"); _shut_now(setting)
    for f in ("council_round", "strategy_round", "librarian_round", "parts_round"): monkeypatch.setattr(cli, f, lambda: None)
    from whatifs import manage as MG; from whatifs.org import runner as ORG
    monkeypatch.setattr(ORG, "work", lambda *a, **k: None); monkeypatch.setattr(ORG, "daily_check", lambda: None); monkeypatch.setattr(MG, "money_check", lambda: None)
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "learn"]); monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule"); got = []
    for _ in range(6): n = len(ran); cli.main(); got.append(len(ran) - n)
    assert got == [0, 0, 1, 0, 0, 1], got                                                            # its keys, backups and rules never wait longer
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch"); cli.main(); assert len(ran) == 3
    assert _rows() == []                                                                             # no card: he has nothing to do

def test_the_trend_scout_is_held_one_week_and_the_deep_research_rides_with_the_same_rule(github, setting, monkeypatch):
    from whatifs import cli; from whatifs.org import runner as ORG, rnd as RND
    ran = []; github("private"); _shut_now(setting); monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setattr(ORG, "work", lambda d, t, *a, **k: ran.append(t)); monkeypatch.setattr(ORG, "run", lambda d, t, *a, **k: ran.append(t)); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "trends"])
    cli.main(); cli.main(); assert ran == ["trends"]
    del ran[:]; monkeypatch.setattr(RND, "deep_due", lambda *a, **k: True); monkeypatch.setattr(RND, "round_overdue", lambda *a, **k: False)
    cli.research_round(); assert "weekly" not in ran
    monkeypatch.setattr(RND, "round_overdue", lambda *a, **k: True); cli.research_round(); assert "weekly" in ran      # a video would be held for it: then it runs

@pytest.mark.parametrize("wf,kind", [("Learning Loop", "repair_small"), ("Trend Scout", "repair_small"), ("Monthly Brief", "repair_small"), ("Keep Alive", "repair_small"),
                                     ("Pipeline", "repair"), ("Special reel", "repair"), ("Pre-production", "repair"), ("", "repair")])
def test_the_repair_bot_says_whether_the_fault_stops_anything(monkeypatch, wf, kind):
    from tools import repair as RB
    monkeypatch.setenv("WF_NAME", wf); assert RB._what() == kind

def test_a_small_repair_that_is_held_asks_for_nothing(github, setting, monkeypatch, capsys):
    from tools import repair as RB
    _screens(monkeypatch, setting); github("private"); _shut_now(setting); monkeypatch.setenv("WF_NAME", "Learning Loop"); monkeypatch.setattr(RB, "_paused", lambda: "")
    monkeypatch.setattr(RB, "_red_before", lambda: False); monkeypatch.setattr(RB.os.path, "exists", lambda p, r=os.path.exists: False if p == "last_error.txt" else r(p))
    import io; monkeypatch.setattr(sys, "stdin", io.StringIO('Traceback (most recent call last):\n  File "/repo/whatifs/insights.py", line 3, in f\n    x()\nNameError: x\n'))
    monkeypatch.chdir(ROOT); assert RB.main() == 0
    assert "no machine time for a repair" in capsys.readouterr().out and _rows() == []

def test_a_share_of_the_month_is_a_card_only_when_he_must_act(github, setting, monkeypatch):
    _screens(monkeypatch, setting); github("private"); now = dt.datetime(2026, 12, 28, 12, 0, tzinfo=dt.timezone.utc)
    _plant(setting, now, 9.5); assert MT.watch(now) == [] and _rows() == []                          # 79 % used, 4 days left, all of it carried: nothing for him to do
    _plant(setting, now, 11.8); assert [t.split(":")[1] for t in MT.watch(now)][-1] == "base" and _rows("pipeline_stop")

# ------------------------------------------------------------------ 4. GitHub's room beside the free 12, and the month in one table
def test_the_private_month_is_counted_part_by_part():
    p = MT.plan(12, 1, 2); assert set(p["parts"]) == {"clock", "learning", "looks", "taps", "shorts", "long", "repairs"} and p["usd"] == pytest.approx(sum(p["parts"].values()), abs=0.01)
    q = MT.plan(27, 1, 2); assert q["usd"] > p["usd"] and q["parts"]["repairs"] == p["parts"]["repairs"]
    assert (p["parts"]["clock"] - 14 * 0.042 + p["parts"]["learning"] + p["parts"]["looks"]) / 31 <= 0.151      # a quiet day, without a tap of his

def test_githubs_room_follows_the_measured_month():
    over = MT.plan(27, 1, 2 + 2)["usd"] - MT.INCLUDED; want = max(0, over) * 117                     # the busiest month less the free 12, with two repairs more as the margin
    assert AI.GH_MOST[True] == "250" and int(AI.GH_MOST[False]) <= 1400 and 0 <= int(AI.GH_MOST[False]) - want < 30, (over, want)

def test_a_sheet_that_holds_the_old_private_set_moves_by_itself(setting):
    setting("BUDGET_ALL_TAP_AT", "x 20000"); setting("REPO_VISIBILITY", "private")
    for k, v in (("GITHUB_MONTH_MOST_INR", "2790"), ("BUDGET_FLOOR_INR", "10710"), ("BUDGET_CEILING_INR", "10710")): setting(k, v)
    assert set(AI.follow()) == {"GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"}
    assert core.S("GITHUB_MONTH_MOST_INR") == AI.GH_MOST[False] and int(core.S("BUDGET_CEILING_INR")) == 13500 - int(AI.GH_MOST[False])
    setting("BUDGET_CEILING_INR", "9000"); setting("BUDGET_FLOOR_INR", "9000"); assert AI.follow() == ()      # a figure typed by hand is never moved

def test_his_sheet_gets_the_new_estimates_once_and_a_figure_of_his_own_stays(setting):
    from whatifs import manage as MG
    setting("MACHINE_EST_USD", MG.BATTLE_FLIPS[0][1][0]); assert "MACHINE_EST_USD" in MG.battle_move(core.store()) and core.S("MACHINE_EST_USD") == core.DEFAULTS["MACHINE_EST_USD"][0]
    setting("MACHINE_EST_USD", "base_day=1"); assert MG.battle_move(core.store()) == [] and core.S("MACHINE_EST_USD") == "base_day=1"
    setting("BATTLE_MOVE_DONE", ""); assert MG.battle_move(core.store()) == [] and core.S("MACHINE_EST_USD") == "base_day=1"

# ------------------------------------------------------------------ 6. the day the code turns private: nothing of ours reads it as a stranger would
import glob
def _jobs():
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        w = yaml.safe_load(open(f, encoding="utf-8")); top = w.get("permissions") or {}
        for n, j in (w.get("jobs") or {}).items(): yield os.path.basename(f), n, j, j.get("permissions", top) or {}, {**(w.get("env") or {}), **(j.get("env") or {})}

def test_no_step_reads_the_repository_without_a_key():
    bad = []
    for f, n, j, _p, _e in _jobs():
        bare = any("checkout" in str(s.get("uses")) and (s.get("with") or {}).get("persist-credentials") is False for s in j.get("steps") or [])
        for s in j.get("steps") or []:
            if bare and re.search(r"\bgit (?:fetch|pull|ls-remote|clone)\b", str(s.get("run") or "")) and "extraheader" not in s["run"]: bad.append((f, n, s["run"][:60]))
    assert bad == [], bad                                                                            # it works on public code only: the first look would be red on every change

def test_every_job_that_reads_our_runs_says_so_in_its_rights():
    bad = [(f, n) for f, n, j, p, e in _jobs() if ("GH_ACTIONS_TOKEN" in e or any(re.search(r"\bgh run\b|tree_seen", str(s.get("run") or "")) for s in j.get("steps") or [])) and p.get("actions") not in ("read", "write")]
    assert bad == [], bad                                                                            # on public code anyone may read the runs; on private code the right must be named

def test_what_is_kept_stays_far_under_the_500_mb_a_private_account_has():
    kept = [(f, n, s["with"]["name"], int(s["with"].get("retention-days") or 90)) for f, n, j, _p, _e in _jobs() for s in j.get("steps") or [] if "upload-artifact" in str(s.get("uses"))]
    assert [k for k in kept if k[3] > 5 and not re.match(r"sample-(?:gate|ledger)", k[2])] == [], kept      # the gate's and the ledger's figures are text, under a kilobyte

def test_no_file_of_ours_is_fetched_by_its_public_address():
    bad = []
    for d in ("whatifs", "tools", "mission_control", ".github"):
        for f in glob.glob(os.path.join(ROOT, d, "**", "*"), recursive=True):
            if f.endswith((".py", ".js", ".html", ".yml")): bad += [(f, l.strip()[:80]) for l in open(f, encoding="utf-8") if re.search(r"raw\.githubusercontent\.com|codeload\.github\.com|\.github\.io|/archive/refs/", l)]
    assert bad == [], bad
