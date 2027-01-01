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
    quiet("DIGEST_WA_ON", "TRUE"); quiet("DIGEST_DAILY_HOUR_IST", "12"); quiet("DAILY_BRIEF_ON", "TRUE")                             # his morning message, at 12:00 in India here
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
    monkeypatch.undo(); assert PP.run(check_only=True) in ("yes", "no")      # in a pause the job's own look answers, and says yes for the free credit's stories alone: tests/test_gap_a1_24dec.py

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
