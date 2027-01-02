"""PR10 - machine time. The month's GitHub machine minutes are counted from job times (whatifs/machine_time.py): a long video, a Short, a change and
a repair start only when the month carries them and keeps the clock's share - a missing, old or half-made count holds nothing; each warning once a
month; his two taps move only the pipeline's own figure. Around it: the owner_inbox job is skipped only on a counted zero; the Pre-production and
Special reel looks run on the 1-core machine; Checks tests a branch once, never a tested tree twice on main (tools/tree_seen.py), with one rehearsal
a run; a repair is verified by Checks' six parts on its branch. No network: every GitHub and Cloudflare answer is planted."""
import datetime as dt, json, os, sys, types
import pytest
import yaml
from whatifs import core, machine_time as MT, notify as NT
from tools import tree_seen as TS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINCE = dt.datetime(2026, 12, 5, 3, 39, 36, tzinfo=dt.timezone.utc)          # the shipped MACHINE_COUNT_FROM: the repo went private
NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
T20 = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)                # 12 days left (20 to 31 December): the clock keeps 12 x 0.25 + 0.30 = 3.30
T25 = dt.datetime(2026, 12, 25, 12, 0, tzinfo=dt.timezone.utc)                # 7 days left: the clock keeps 7 x 0.25 + 0.30 = 2.05


def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))

def _job(seconds, slim=False, start="2026-12-05T04:00:00Z", group="GitHub Actions", name="j"):
    s = core.parse_iso(start)
    return {"name": name, "started_at": start, "completed_at": core.iso(s + dt.timedelta(seconds=seconds)), "labels": ["ubuntu-slim" if slim else "ubuntu-latest"],
            "runner_group_name": group, "status": "completed", "conclusion": "success"}

def _plant(setting, now, used, at_h=1.0, behind=False):
    """A count as the tick leaves it: `used` USD this month, written `at_h` hours before `now`."""
    setting("MACHINE_TIME_STATE", json.dumps({"m": now.strftime("%Y-%m"), "day": now.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0},
                                              "days": {}, "live": 0.0, "avg": {"produce": [], "short": [], "checks": []}, "at": core.iso(now - dt.timedelta(hours=at_h)),
                                              "behind": behind, "err": "", "last": {}}))

def _shut(setting): _plant(setting, core.now_utc(), 11.5)                              # USD 0.50 left of 12: nothing big fits, whatever today's date
def _open(setting): setting("MACHINE_LIMIT_USD", "40"); _plant(setting, core.now_utc(), 0.0)
def _rows(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind is None or r["kind"] == kind]
def _screens(monkeypatch, setting):
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)


# ------------------------------------------------------------------ T1: the bill of one job (A0 of the design: 13 real jobs, USD 1.882, his billing page read USD 1.88)
A0 = [8, 88, 14, 14, 27, 3310, 31, 18, 6, 32, 14775]          # seconds, 2-core; and 44, 43 on 1-core

def test_t1_billed_matches_githubs_bill_to_the_cent():
    jobs = [_job(s) for s in A0] + [_job(44, slim=True), _job(43, slim=True)]
    assert sum(MT._minutes(j, SINCE) for j in jobs) == 315 and round(sum(MT.billed(j, SINCE) for j in jobs), 6) == 1.882
    assert MT.billed(_job(600, group="Default"), SINCE) == 0.0                                     # a self-hosted machine is not billed
    assert MT.billed(_job(600, start="2026-12-05T03:00:00Z"), SINCE) == 0.0                        # started before the repo went private
    running = dict(_job(0), completed_at=None)
    assert MT.billed(running, SINCE, core.parse_iso("2026-12-05T04:02:30Z")) == pytest.approx(3 * 0.006)      # still running: up to now, rounded up


# ------------------------------------------------------------------ T2: the count
RUNS = {"2026-12-10": [{"id": 101, "name": "Pipeline", "status": "completed", "conclusion": "success", "created_at": "2026-12-10T08:00:00Z"},
                       {"id": 102, "name": "Repair Bot", "status": "completed", "conclusion": "skipped", "created_at": "2026-12-10T08:01:00Z"},
                       {"id": 103, "name": "Checks", "status": "in_progress", "conclusion": None, "created_at": "2026-12-10T11:50:00Z"}]}
JOBS = {"101": [_job(50, slim=True, start="2026-12-10T08:00:10Z", name="tick"), _job(6000, start="2026-12-10T08:01:30Z", name="produce")],
        "103": [dict(_job(0, start="2026-12-10T11:50:00Z", name="guard_and_rehearsal (1)"), completed_at=None, status="in_progress", conclusion=None)]}

def _github(monkeypatch, setting):
    """GitHub's two answers, planted; the calls made are returned."""
    calls = []
    def get(path, **params):
        calls.append(path)
        return {"workflow_runs": RUNS.get(params.get("created"), [])} if path == "/actions/runs" else {"jobs": JOBS[path.split("/")[3]]}
    setting("MACHINE_COUNT_FROM", "2026-12-10T00:00:00Z")
    monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_get", get)
    monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "planted-not-a-token")
    return calls

def test_t2_a_finished_run_is_counted_once_and_a_running_one_is_kept_apart(monkeypatch, setting):
    calls = _github(monkeypatch, setting); jobs_calls = lambda: [p for p in calls if p.endswith("/jobs")]
    st = MT.count(NOW)
    assert jobs_calls() == ["/actions/runs/101/jobs", "/actions/runs/103/jobs"]                     # the skipped run made no job call
    assert st["usd"] == {"base": 0.002, "prod": 0.6, "test": 0.0, "stage": 0.0} and st["live"] == pytest.approx(1.59) and st["avg"]["produce"] == [0.6]      # a running Checks run: its expected 1.59, not in usd
    del calls[:]; st2 = MT.count(NOW + dt.timedelta(minutes=30))
    assert jobs_calls() == ["/actions/runs/103/jobs"] and st2["usd"] == st["usd"], st2                # counted once over two passes; the running one is asked again
    assert st2["day"] == "2026-12-10" and set(st2["done"]) == {"101:1", "102:1"} and st2["behind"] is False
    r = MT.reading(NOW + dt.timedelta(minutes=30))
    assert r["fresh"] and r["used"] == pytest.approx(0.602) and r["live"] == pytest.approx(1.59) and r["left"] == pytest.approx(12 - 0.602 - 1.59)

def test_t2_the_cap_stops_a_pass_and_a_new_month_starts_again(monkeypatch, setting):
    calls = _github(monkeypatch, setting); monkeypatch.setattr(MT, "CAP", 1)
    st = MT.count(NOW)
    assert st["behind"] is True and st["day"] == "2026-12-10" and len([p for p in calls if p.endswith("/jobs")]) == 1
    assert MT.reading(NOW)["fresh"] is False and MT.room("produce", NOW) == (True, "")             # a count still catching up holds nothing
    setting("MACHINE_TIME_STATE", json.dumps({"m": "2026-11", "day": "2026-11-30", "done": {"9": "2026-11-30"}, "usd": {"base": 4.0, "prod": 6.0, "test": 1.0},
                                              "days": {"2026-11-29": {"base": 0.2, "prod": 0.0, "test": 0.0}}, "live": 0.0, "at": "2026-11-30T23:50:00Z",
                                              "avg": {"produce": [1.3], "short": [], "checks": [1.6]}, "behind": False, "err": "", "last": {}}))
    s = MT._state(NOW)
    assert s["m"] == "2026-12" and s["usd"] == {"base": 0.0, "prod": 0.0, "test": 0.0, "stage": 0.0} and s["done"] == {} and s["last"]["prod"] == 6.0 and s["at"] == ""
    assert s["avg"]["produce"] == [1.3] and "2026-11-29" in s["days"] and s["day"] == "2026-12-10"
    monkeypatch.delenv("GH_ACTIONS_TOKEN"); monkeypatch.delenv("GH_TOKEN", raising=False); monkeypatch.delenv("GH_MERGE_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="no GitHub token"): MT.count(NOW)                       # a count that cannot run says so (each_tick records it)


# ------------------------------------------------------------------ T3: the room check
def test_t3_room_is_open_unless_a_fresh_whole_count_says_the_month_cannot_carry_it(setting):
    assert MT.room("produce", T20) == (True, "")                                                    # no count at all
    _plant(setting, T20, 8.0, at_h=4); assert MT.room("produce", T20) == (True, "")                # a count older than 3 hours
    _plant(setting, T20, 8.0, behind=True); assert MT.room("produce", T20) == (True, "")           # a count still catching up
    _plant(setting, T20, 12.6); assert MT.room("produce", T20) == (True, "")                       # past the limit + 0.5: GitHub does not block, nothing is held
    _plant(setting, T20, 8.0)                                                                      # 4.00 left; 1.44 for a long video; the clock keeps 12 x 0.25 + 0.30
    ok, why = MT.room("produce", T20)
    assert ok is False and why == "USD 4.00 of machine time is left this month; this needs about USD 1.44 and the clock needs USD 3.30 until 1 Jan", why
    assert MT.room("short", T20) == (True, "")                                                      # a Short (USD 0.12) still fits
    assert MT.reading(T20)["line"] == "Machine time (GitHub): USD 8.00 of 12.00 used this month. The clock and your taps need about USD 3.30 more until 1 Jan."
    _plant(setting, T20, 6.0)
    assert MT.room("produce", T20)[0] is True and MT.room("repair", T20)[0] is True                # 6.00 - (0.54 + 1.59) = 3.87 >= 3.30
    ok, why = MT.room("build", T20)
    assert ok is False and "the clock and this month's videos need USD 6.47" in why, why           # a change also leaves the month's videos their share: 12/31 x 8.2


# ------------------------------------------------------------------ T4: the gates
def test_t4_a_long_video_is_held_with_one_alarm_a_month(monkeypatch, setting):
    from whatifs import manage as MG
    _screens(monkeypatch, setting); _shut(setting); m = core.now_utc().strftime("%Y-%m")
    assert MG._produce_slot([]) is None and MG._produce_slot([]) is None                           # two ticks
    alarm = [r for r in _rows() if r["dedupe_key"] == f"pipeline_stop|machine|{m}"]
    assert len(alarm) == 1 and alarm[0]["kind"] == "pipeline_stop" and "The next long video is held for machine time" in alarm[0]["text"], alarm
    told = _rows("machine_time"); assert len(told) == 1 and "Budget +5 USD" in told[0]["buttons"] and "on 1 " in told[0]["text"]
    _open(setting)
    def reached(n): raise RuntimeError("the slots were read")
    monkeypatch.setattr(MG, "next_slots", reached)
    with pytest.raises(RuntimeError, match="the slots were read"): MG._produce_slot([])            # with room the gate lets it through

def test_t4_no_short_is_started_while_the_month_is_shut(monkeypatch, setting):
    from whatifs import manage as MG, shorts2 as SH2, builds as BLD
    _screens(monkeypatch, setting); went = []
    monkeypatch.setattr(SH2, "due", lambda *a, **k: True); monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append((wf, inputs)) or True)
    _shut(setting); MG.tick()
    assert ("special.yml", {"kind": "short"}) not in went and [r for r in _rows("machine_time") if "|held|short" in r["dedupe_key"]], went
    _open(setting); MG.tick()
    assert ("special.yml", {"kind": "short"}) in went

def test_t4_an_order_of_his_waits_and_starts_when_room_is_back(monkeypatch, setting):
    from whatifs import builds as BLD
    _screens(monkeypatch, setting); went = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append((wf, inputs)) or True)
    _shut(setting)
    assert BLD.request_build("make the title bigger", "tweak") is False
    assert BLD.request_build("REPAIR. boom", "repair") is False and BLD.request_build("the ticket's change", "feature", request="BR-1") is False
    kept = json.loads(core.S("MACHINE_HELD_BUILDS"))
    assert went == [] and [k["spec"] for k in kept] == ["make the title bigger"], kept               # a repair is asked again by the next failure, a ticket build by its ticket
    _open(setting); MT.each_tick()
    assert went == [("claude-build.yml", kept[0])] and json.loads(core.S("MACHINE_HELD_BUILDS")) == []
    MT.each_tick(); assert len(went) == 1                                                           # started once


# ------------------------------------------------------------------ T5: the warnings and his two taps
def test_t5_each_message_once_a_month_and_his_two_taps(monkeypatch, setting):
    _screens(monkeypatch, setting)
    _plant(setting, T25, 9.5)                                                                      # 79% of 12; 2.50 left, the clock needs 2.05
    assert MT.watch(T25) == ["2026-12:50", "2026-12:75"] and MT.watch(T25) == []
    assert [r["dedupe_key"] for r in _rows("machine_time")] == ["machine_time|2026-12|50", "machine_time|2026-12|75"]
    _plant(setting, T25, 11.0)                                                                     # 92%; 1.00 left while the clock needs 2.05
    assert MT.watch(T25) == ["2026-12:90", "2026-12:base"] and MT.watch(T25) == []
    base = [r for r in _rows("pipeline_stop") if r["dedupe_key"] == "pipeline_stop|machine_base|2026-12"]
    assert len(base) == 1 and "every job stops on about 29 Dec" in base[0]["text"], base           # 1.00 / 0.25 = 4 days from the 25th
    assert all(r["kind"] in NT.KINDS for r in _rows()) and NT.klass("machine_time") == NT.INFORM and NT.group("machine_time") == "money"
    row = _rows("machine_time")[0]
    assert NT.answer(row["id"], "RAISE5") == "The pipeline now counts with USD 17 a month." and core.S("MACHINE_LIMIT_USD") == "17"
    again = [r for r in _rows("machine_time") if r["dedupe_key"].startswith("machine_time|limit|17|") and r["status"] == "OPEN"]
    assert len(again) == 1 and "Budget -5 USD" in again[0]["buttons"] and "Tap again" in again[0]["text"], again   # R1: a fresh row at once
    assert NT.answer(again[0]["id"], "LOWER5") == "The pipeline now counts with USD 12 a month." and core.S("MACHINE_LIMIT_USD") == "12"
    assert len([r for r in _rows("machine_time") if r["dedupe_key"].startswith("machine_time|limit|12|") and r["status"] == "OPEN"]) == 1
    assert MT._answer(row, "LOWER5") == "The pipeline now counts with USD 12 a month." and core.S("MACHINE_LIMIT_USD") == "12"      # never under the included 12

def test_t5_a_count_that_fails_for_a_day_is_told_and_holds_nothing(monkeypatch, setting):
    _screens(monkeypatch, setting); monkeypatch.setattr(MT, "FAKE", False)
    for k in ("GH_REPO", "GH_ACTIONS_TOKEN", "GH_TOKEN", "GH_MERGE_TOKEN"): monkeypatch.delenv(k, raising=False)
    MT.each_tick(T20)
    assert MT._state(T20)["err"] == core.iso(T20) and MT.watch(T20 + dt.timedelta(hours=23)) == [] and _rows("machine_time") == []
    MT.each_tick(T20 + dt.timedelta(hours=25))
    assert MT._state(T20)["err"] == core.iso(T20)                                                  # the first failure's time stays
    assert [r["dedupe_key"] for r in _rows("machine_time")] == ["machine_time|blind|2026-12-21"] and MT.room("produce", T20 + dt.timedelta(hours=25)) == (True, "")


# ------------------------------------------------------------------ T6: the workflows, as GitHub reads them
MAIN_ONLY = "github.ref == 'refs/heads/main' && github.event_name != 'pull_request' && (github.event_name != 'workflow_dispatch' || inputs.repeat_suite == '1')"
HEAVY_IF = "${{ !cancelled() && (needs.due.result != 'success' || needs.due.outputs.due == 'yes') }}"

def test_t6_the_workflows():
    ck = _wf("checks.yml"); on = ck[True]                                                           # yaml reads the key `on` as True
    assert on["push"] == {"branches": ["main"]} and "pull_request" in on and "workflow_dispatch" in on
    ag = ck["jobs"]["already_green"]
    assert ag["runs-on"] == "ubuntu-slim" and ag["continue-on-error"] is True and ag["permissions"] == {"contents": "read", "actions": "read", "pull-requests": "read"} and ck["permissions"] == {"contents": "read"}      # PR12 (a test changed BY DESIGN): the closed pull request's lookup
    assert len(ag["steps"]) == 3 and all(s.get("if") == MAIN_ONLY for s in ag["steps"]) and "secrets." not in json.dumps(ag)
    assert ag["outputs"] == {"seen": "${{ steps.seen.outputs.seen }}"} and ag["steps"][-1]["run"] == "python tools/tree_seen.py || true"
    g = ck["jobs"]["guard_and_rehearsal"]
    assert g["needs"] == ["already_green", "bitten"] and g["if"] == "${{ !cancelled() && (inputs.road == 'full' || (needs.already_green.outputs.seen != 'yes' && !github.event.repository.private)) }}"      # M11: a private repository takes the bitten road
    reh = [s for s in g["steps"] if s.get("name") == "Free rehearsal (fake AI, fake images, full pipeline)"]
    assert len(reh) == 1 and reh[0].get("if") == "matrix.shard == 1"                                 # one rehearsal a run, in part 1
    for f, heavy, look in (("preprod.yml", "preprod", "python -m whatifs.cli preprod --check | tail -n 1"),):
        w = _wf(f); d, h = w["jobs"]["due"], w["jobs"][heavy]
        assert d["runs-on"] == "ubuntu-slim" and d["timeout-minutes"] == 10 and d["env"] == h["env"] and d["outputs"] == {"due": "${{ steps.check.outputs.due }}"}, f
        assert h["needs"] == "due" and h["if"] == HEAVY_IF and h["runs-on"] == "ubuntu-latest", f
        st = next(s for s in d["steps"] if s.get("id") == "check"); assert look in st["run"] and "${{" not in st["run"], f
    assert "if" not in _wf("preprod.yml")["jobs"]["due"] and list(_wf("special.yml")["jobs"]) == ["special"]      # K32_2: the reels' daily start left with the reels
    pl = _wf("pipeline.yml"); tick = pl["jobs"]["tick"]
    assert tick["outputs"]["inbox"] == "${{ steps.t.outputs.inbox }}" and {"CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN", "GH_ACTIONS_TOKEN", "GH_REPO"} <= set(tick["env"])
    assert pl["jobs"]["owner_inbox"]["if"] == "always() && needs.tick.outputs.inbox != '0'"
    assert _wf("repair.yml")["permissions"]["actions"] == "write"                                   # the Repair Bot can start claude-build.yml and Checks
    run = _wf("merge.yml")["jobs"]["merge"]["steps"][0]["run"]
    assert 'grep -q "guard_and_rehearsal"' in run and run.index("guard_and_rehearsal") < run.index("gh pr merge")
    files = sorted(f for f in os.listdir(os.path.join(ROOT, ".github", "workflows")) if f.endswith(".yml"))
    machines = {(f, n): j.get("runs-on") for f in files for n, j in _wf(f)["jobs"].items()}
    assert len(files) == 33 and set(machines.values()) <= {"ubuntu-latest", "ubuntu-slim"}, machines      # the two rates of MACHINE_RATES cover every job; 33 = + kit3d.yml (OUR OWN 3D KIT, 2 Jan 2027, a pin moved BY DESIGN); 32 = + ownmove.yml (OUR OWN MOVEMENT, 1 Jan 2027, a pin moved BY DESIGN); 31 = + art_in.yml (THE PAINTED HAND-IN, 27 Dec 2026, a pin moved BY DESIGN); 30 = + stage.yml (THE STAGE, 26 Dec 2026, a pin moved BY DESIGN); 29 = + free_motion.yml (THE STORY ROAD, 23 Dec 2026, a pin moved BY DESIGN); 28 = + lookahead.yml (THE CALENDAR, a pin moved BY DESIGN); 27 = + calibrate.yml (JOB 28, a pin moved BY DESIGN); 26 = + sample.yml (M0, a pin moved BY DESIGN)


# ------------------------------------------------------------------ T7: a tree tested once
NOW7 = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.timezone.utc)

def _gh7(runs, behind=0):
    asked = []
    def get(path):
        asked.append(path)
        if "/git/commits/" in path: return {"tree": {"sha": "T1"}, "parents": [{"sha": "P1"}]}
        if "/actions/workflows/checks.yml/runs" in path: return {"workflow_runs": runs}
        if "/compare/" in path: return {"behind_by": behind}
        raise RuntimeError(path)
    return get, asked

def _run7(i, ev, tree="T1", age_h=2, head="H1", base="main"):
    return {"id": i, "event": ev, "head_commit": {"tree_id": tree}, "head_sha": head, "created_at": core.iso(NOW7 - dt.timedelta(hours=age_h)),
            "pull_requests": [{"number": 5, "base": {"ref": base}}] if ev == "pull_request" and base else []}

def test_t7_a_tree_is_seen_only_when_a_successful_run_tested_exactly_it(monkeypatch, tmp_path, capsys):
    seen = lambda runs, behind=0: TS.seen("o/r", "S1", "99", _gh7(runs, behind)[0], NOW7)
    assert seen([_run7(7, "push")]) == (True, "7") and seen([_run7(8, "workflow_dispatch")]) == (True, "8")
    assert seen([_run7(9, "pull_request")], 0) == (True, "9")                                       # the branch held all of main: the tested merge was its own tree
    assert seen([_run7(9, "pull_request")], 1) == (False, "")                                       # it lacked a commit of main: another tree was tested
    assert seen([_run7(9, "pull_request", base="v12-organisation")], 0) == (False, "")              # R4 (M2): a pull request into another branch tested its commits too
    assert seen([_run7(9, "pull_request", base="")], 0) == (False, "")                              # no pull request named (a fork's run): no proof
    assert seen([_run7(99, "push")]) == (False, "") and seen([_run7(7, "push", tree="T2")]) == (False, "") and seen([_run7(7, "push", age_h=24 * 8)]) == (False, "")
    get, asked = _gh7([_run7(9, "pull_request", head="H9")]); TS.seen("o/r", "S1", "99", get, NOW7)
    assert "/repos/o/r/compare/P1...H9" in asked
    out = tmp_path / "out.txt"
    for k, v in (("GITHUB_REPOSITORY", "o/r"), ("GITHUB_SHA", "S1"), ("GITHUB_RUN_ID", "99"), ("GITHUB_OUTPUT", str(out))): monkeypatch.setenv(k, v)
    monkeypatch.setattr(TS, "_get", lambda path: (_ for _ in ()).throw(OSError("GitHub does not answer")))
    assert TS.main() == 0 and out.read_text(encoding="utf-8") == "seen=no\n" and "the suite runs" in capsys.readouterr().out
    fresh = dict(_run7(7, "push"), created_at=core.iso(core.now_utc() - dt.timedelta(hours=1)))      # main reads the real clock
    monkeypatch.setattr(TS, "_get", _gh7([fresh])[0])
    assert TS.main() == 0 and out.read_text(encoding="utf-8").splitlines()[-1] == "seen=yes" and "run 7" in capsys.readouterr().out

def _gh7b(runs, pulls, behind=0):
    """_gh7 that also answers GET /repos/{repo}/commits/{sha}/pulls with `pulls` (an exception: the lookup raises it)."""
    get0, asked = _gh7(runs, behind)
    def get(path):
        if not path.endswith("/pulls"): return get0(path)
        asked.append(path)
        if isinstance(pulls, Exception): raise pulls
        return pulls
    return get, asked

def _pr7(base="main", merged=True, merge_sha="S1"):
    return {"number": 11, "base": {"ref": base}, "merged_at": core.iso(NOW7 - dt.timedelta(hours=1)) if merged else None, "merge_commit_sha": merge_sha}

def test_t7_a_closed_pull_request_is_found_by_its_head_commit():
    """PR12: GitHub empties a pull request run's pull_requests once the pull request is closed (PR 11's run 47706357220, read for the push run
    47713447154 on main after the Merge): the pull request is found by the run's head commit and counts only when merged into main AS this commit."""
    closed = _run7(9, "pull_request", base="", head="H9")                                          # base "" = the list GitHub emptied
    seen = lambda pulls, behind=0: TS.seen("o/r", "S1", "99", _gh7b([closed], pulls, behind)[0], NOW7)
    assert seen([_pr7()]) == (True, "9")                                                            # merged into main as S1: the push run on main is its twin
    assert seen([_pr7(base="v12-organisation")]) == (False, "")                                     # a pull request into another branch
    assert seen([_pr7(merge_sha="S0")]) == (False, "")                                              # merged into main, but as another merge commit
    assert seen([_pr7(merged=False)]) == (False, "") and seen([]) == (False, "")                    # not merged; no pull request found
    assert seen(OSError("GitHub does not answer")) == (False, "") and seen({"message": "Not Found"}) == (False, "")      # the lookup raising; a reply that is no list
    assert seen([_pr7()], behind=1) == (False, "")                                                  # the branch lacked a commit of main: the compare still decides
    get, asked = _gh7b([closed], [_pr7(base="v12-organisation"), _pr7()]); assert TS.seen("o/r", "S1", "99", get, NOW7) == (True, "9")
    assert asked[-2:] == ["/repos/o/r/commits/H9/pulls", "/repos/o/r/compare/P1...H9"], asked
    get, asked = _gh7b([_run7(9, "pull_request", head="H9")], OSError("not asked")); assert TS.seen("o/r", "S1", "99", get, NOW7) == (True, "9")
    assert not any(p.endswith("/pulls") for p in asked), asked                                      # a list GitHub kept is read as before: no lookup


def _gh7c(runs, pulls, parent_date, behind=19):
    """_gh7b whose commits carry a committer date: S1's first parent P1 committed at `parent_date` (None: GitHub gives no date; an exception: the read raises)."""
    get0, asked = _gh7b(runs, pulls, behind)
    def get(path):
        if path.endswith("/git/commits/P1"):
            asked.append(path)
            if isinstance(parent_date, Exception): raise parent_date
            return {"tree": {"sha": "TP"}, "committer": {"date": core.iso(parent_date) if isinstance(parent_date, dt.datetime) else parent_date}}
        return get0(path)
    return get, asked

def test_t7_a_branch_behind_main_is_seen_when_merged_as_this_commit_on_a_parent_older_than_its_run():
    """JOB 23 Part 5 (14 Dec 2026: compare gave behind_by 19 after a Merge, and the whole suite ran twice): a green pull-request run whose head tree is this
    commit's tree also counts when the pull request is merged into main AS this commit and this commit's first parent was committed before the run was
    created - the run's merge with main was made on that same parent. Any doubt answers no."""
    run = _run7(9, "pull_request", head="H9", age_h=2)                                              # created two hours before NOW7
    before, after = NOW7 - dt.timedelta(hours=3), NOW7 - dt.timedelta(hours=1)
    seen = lambda pulls, date, runs=None: TS.seen("o/r", "S1", "99", _gh7c(runs or [run], pulls, date)[0], NOW7)
    assert seen([_pr7()], before) == (True, "9")                                                    # merged as S1 on a parent older than the run: the tested merge is this tree
    assert seen([_pr7()], after) == (False, "")                                                     # main moved after the run started: another merge was tested
    assert seen([_pr7()], NOW7 - dt.timedelta(hours=2)) == (False, "")                              # committed the same second the run was made: doubt
    assert seen([_pr7(merge_sha="S0")], before) == (False, "") and seen([_pr7(merged=False)], before) == (False, "")     # merged as another commit; not merged
    assert seen([_pr7(base="v12-organisation")], before) == (False, "") and seen([], before) == (False, "")             # into another branch; no pull request found
    assert seen(OSError("GitHub does not answer"), before) == (False, "")                          # the pull request lookup fails
    assert seen([_pr7()], None) == (False, "") and seen([_pr7()], "yesterday") == (False, "") and seen([_pr7()], OSError("no")) == (False, "")  # no date, an unreadable one, a read that fails
    assert seen([_pr7()], before, [_run7(9, "pull_request", head="H9", tree="T2")]) == (False, "")  # the run tested another tree
    assert seen([_pr7()], before, [_run7(9, "pull_request", head="H9", base="v12-organisation")]) == (False, "")   # a run of a pull request into another branch
    closed = _run7(9, "pull_request", base="", head="H9")                                          # the list GitHub empties once the pull request is closed
    assert seen([_pr7()], before, [closed]) == (True, "9") and seen([_pr7()], after, [closed]) == (False, "")
    get, asked = _gh7c([run], [_pr7()], before, behind=0); assert TS.seen("o/r", "S1", "99", get, NOW7) == (True, "9")
    assert not any(p.endswith("/git/commits/P1") for p in asked), asked                             # a branch that held all of main is read as before


# ------------------------------------------------------------------ T8: green only once the suite's own check ran
class _R:
    def __init__(self, body): self._b, self.status_code, self.text = body, 200, ""
    def json(self): return self._b

def test_t8_a_commit_is_green_only_once_the_suites_own_check_ran(monkeypatch):
    import requests
    from whatifs import builds as BD
    monkeypatch.setattr(BD, "FAKE", False); monkeypatch.setenv("GH_REPO", "o/r"); box = {}
    monkeypatch.setattr(requests, "get", lambda url, **k: _R({"check_runs": box["runs"]}))
    cr = lambda name, c="success": {"name": name, "status": "completed", "conclusion": c}
    parts = [cr(f"guard_and_rehearsal ({i})") for i in range(1, BD.SUITE_SHARDS + 1)]
    for runs, want in (([cr("already_green")], "pending"), ([cr("already_green")] + parts, "green"), ([cr("already_green"), cr("guard_and_rehearsal", "skipped")], "green"),
                       ([cr("already_green")] + parts[:-1] + [cr(f"guard_and_rehearsal ({BD.SUITE_SHARDS})", "failure")], "red")):
        box["runs"] = runs; assert BD.commit_state("abc") == want, (runs, want)


# ------------------------------------------------------------------ T9: the tick's count of kept inputs; the reel's look
class _KV:
    def __init__(self, keys=(), boom=False): self._k, self._boom = list(keys), boom
    def keys(self, prefix):
        if self._boom: raise OSError("KV does not answer")
        return [k for k in self._k if k.startswith(prefix)]

def test_t9_the_tick_writes_how_many_inputs_are_kept(monkeypatch, tmp_path):
    from whatifs import cli, manage, dash as DS
    out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setenv("WI_CRASH_FILE", str(tmp_path / "crash.txt"))
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "tick"]); monkeypatch.setattr(manage, "tick", lambda: {"action": "idle"})
    core.set_setting("TICK_LIGHT_ON", "FALSE")      # at some hours of the day nothing is due, and the second pass is a light one (24 Dec 2026: green by day, red in the evening)
    for kv, want in ((_KV(), "0"), (_KV(["inbox:a1", "inbox:wa:m2", "other"]), "2"), (_KV(boom=True), "?"), (None, "?")):
        monkeypatch.setattr(DS, "_kv", lambda kv=kv: kv); out.write_text("", encoding="utf-8"); cli.main()
        assert out.read_text(encoding="utf-8").splitlines() == ["action=idle", "slot=", "episode=", f"inbox={want}"], (want, out.read_text(encoding="utf-8"))

def test_t9_the_reels_look_says_yes_or_no_and_makes_nothing(monkeypatch, capsys):
    from whatifs import cli, specials as SP
    made = []; monkeypatch.setattr(SP, "run", lambda *a, **k: made.append(1) or {})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "special", "--if-due", "--check"])
    for due, want in ((True, "yes"), (False, "no")):
        monkeypatch.setattr(SP, "due", lambda now=None, d=due: d); cli.main()
        assert capsys.readouterr().out.strip().splitlines()[-1] == want
    assert made == []


# ------------------------------------------------------------------ T10: a repair verified by Checks' six parts on its branch
SRC = "def answer():\n    return 42\n\n\ndef other():\n    return 'plain'\n"

def _repair_bench(monkeypatch, tmp_path, verdict, plan_guard_rc=0):
    """A tmp repo with whatifs/plainmod.py; the API route; every gh/git/test call recorded; `verdict` is what `gh run list` answers; a clock that moves."""
    import tools.repair as RP
    from whatifs import models
    repo = tmp_path / "repo"; (repo / "whatifs").mkdir(parents=True); (repo / "whatifs" / "plainmod.py").write_text(SRC, encoding="utf-8")
    monkeypatch.chdir(repo)
    for k in ("AUTO_MERGE", "MAX_REPAIRS"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(RP, "_setting", lambda key, default: {"REPAIR_ENGINE": "api"}.get(key, default)); monkeypatch.setattr(RP, "POLL_S", 0)
    clock = [1.7e9]
    def later(): clock[0] += 61; return clock[0]
    monkeypatch.setattr(RP, "time", types.SimpleNamespace(time=later, sleep=lambda s: None))
    calls, asked = [], []
    def run(cmd, *a, **k):
        cmd = list(cmd); calls.append(cmd)
        if cmd[:3] == ["gh", "pr", "list"]: return types.SimpleNamespace(returncode=0, stdout="[]")
        if cmd[:3] == ["gh", "pr", "create"]: return types.SimpleNamespace(returncode=0, stdout="https://github.com/me/re/pull/9\n")
        if cmd[:3] == ["gh", "run", "list"]: return types.SimpleNamespace(returncode=0, stdout=verdict)
        if len(cmd) > 1 and cmd[0] == sys.executable and cmd[1] == "tools/plan_guard.py": return types.SimpleNamespace(returncode=plan_guard_rc, stdout="")
        return types.SimpleNamespace(returncode=0, stdout="")
    monkeypatch.setattr(RP.subprocess, "run", run)
    monkeypatch.setattr(models, "ask", lambda role, prompt, *a, **k: asked.append(prompt) or SRC + "# repaired\n")
    monkeypatch.setattr(RP, "_tell_owner", lambda *a, **k: None)
    open("last_error.txt", "w", encoding="utf-8").write('Traceback (most recent call last):\n  File "/x/whatifs/plainmod.py", line 2, in answer\nValueError: boom\n')
    return RP, calls, asked

def _starts(calls, head): return [c for c in calls if c[:len(head)] == head]

@pytest.mark.parametrize("verdict", ['[{"status": "completed", "conclusion": "failure"}]', "not an answer gh gives"])
def test_t10_a_repair_whose_six_parts_are_red_or_unread_is_discarded(monkeypatch, tmp_path, verdict):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, verdict)
    assert RP.main() == 1 and len(asked) == 1
    br = _starts(calls, ["git", "checkout", "-b"])[0][3]
    assert ["gh", "workflow", "run", "checks.yml", "--ref", br] in calls and ["git", "push", "origin", "--delete", br] in calls
    assert _starts(calls, ["gh", "pr", "create"]) == [] and RP._recent_attempts() == 1                # no pull request; the paid try still counts toward the week's cap
    assert not [c for c in calls if "pytest" in c or "rehearsal" in c]                                # the model-written file is never run in the job that holds the keys

def test_t10_a_green_repair_opens_its_pull_request_after_the_run(monkeypatch, tmp_path):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, '[{"status": "completed", "conclusion": "success"}]')
    assert RP.main() == 0 and not _starts(calls, ["git", "push", "origin", "--delete"])
    pr = _starts(calls, ["gh", "pr", "create"]); assert len(pr) == 1
    assert calls.index(_starts(calls, ["gh", "workflow", "run"])[0]) < calls.index(pr[0])

def test_t10_plan_guard_red_pushes_nothing_and_starts_no_run(monkeypatch, tmp_path):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, "[]", plan_guard_rc=1)
    assert RP.main() == 1 and _starts(calls, ["git", "push"]) == [] and _starts(calls, ["gh", "workflow", "run"]) == []

def test_t10_no_repair_is_paid_while_the_month_has_no_room(monkeypatch, tmp_path, setting):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, "[]"); _shut(setting)
    assert RP.main() == 0 and asked == [] and _starts(calls, ["git", "checkout"]) == []


# ------------------------------------------------------------------ T11: the Money tab
def test_t11_the_money_tab_carries_the_machine_line(monkeypatch, setting):
    from whatifs import dash as DS
    _plant(setting, core.now_utc(), 4.12)
    m = DS._owner_money(True)["machine"]
    assert set(m) == {"line", "tag", "src"} and m["line"].startswith("Machine time (GitHub): USD 4.12 of 12.00 used this month.") and m["src"] == MT.reading()["src"], m
    monkeypatch.setattr(MT, "reading", lambda now=None: (_ for _ in ()).throw(RuntimeError("the cell is unreadable")))
    snap = DS.build_snapshot()
    assert snap["money"]["machine"]["line"] == "machine time could not be read" and "savings" in snap["money"] and "alarms" in snap
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert "m.machine && m.machine.line" in page and "DEMO.money.machine = " in open(os.path.join(ROOT, "mission_control", "sample.js"), encoding="utf-8").read()


# ------------------------------------------------------------------ ROUND 2 (NOTES/PR10_MACHINE_TIME/RULINGS_FOR_TYPIST.md)
@pytest.mark.parametrize("rel", ["whatifs/machine_time.py", "tools/tree_seen.py"])
def test_r2_a_repair_of_the_count_or_the_tree_proof_is_never_merged_alone(monkeypatch, tmp_path, rel):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, '[{"status": "completed", "conclusion": "success"}]')
    monkeypatch.setattr(RP, "_setting", lambda key, default: {"REPAIR_ENGINE": "api", "AUTO_MERGE_REPAIRS": "TRUE"}.get(key, default))
    os.makedirs(os.path.dirname(rel), exist_ok=True); open(rel, "w", encoding="utf-8").write(SRC)
    open("last_error.txt", "w", encoding="utf-8").write(f'Traceback (most recent call last):\n  File "/x/{rel}", line 2, in answer\nValueError: boom\n')
    assert RP.main() == 0 and len(asked) == 1 and _starts(calls, ["gh", "pr", "create"])
    assert _starts(calls, ["gh", "pr", "merge"]) == [] and "guards money" in _starts(calls, ["gh", "pr", "comment"])[0][-1], calls

@pytest.mark.parametrize("screens", ["TRUE", "FALSE"])
def test_r3_a_count_that_cannot_be_made_is_mailed_once_a_day_not_each_tick(monkeypatch, setting, screens):
    setting("MESSAGES_FEW_ON", "FALSE")      # the older mail, before the law of few messages (1 Jan 2027)
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): machine time is the pipeline's own matter now, no mail of its own (notify.OWN_BY); this pins the once-a-day rule of the older mail
    from whatifs import publish as PUB
    mails = []; setting("TWO_SCREENS_ON", screens); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": mails.append(subj) or True)
    monkeypatch.setattr(MT, "FAKE", False)
    for k in ("GH_REPO", "GH_ACTIONS_TOKEN", "GH_TOKEN", "GH_MERGE_TOKEN"): monkeypatch.delenv(k, raising=False)
    setting("MACHINE_WARN_SENT", "2026-12:50,2026-12:75,2026-11:blind:2026-11-30")
    MT.each_tick(T20)
    for i in range(6): MT.each_tick(T20 + dt.timedelta(hours=25, minutes=50 * i))                # six ticks of 21 Dec, the count failing since the 20th
    assert mails == ["Machine time could not be counted"], mails
    assert core.S("MACHINE_WARN_SENT") == "2026-12:50,2026-12:75,2026-12:blind:2026-12-21"          # the month's own tags stay; an old day's blind tag is let go
    MT.each_tick(T20 + dt.timedelta(hours=49))
    assert mails.count("Machine time could not be counted") == 2                                    # the next UTC day: told once more

def _room_raises(monkeypatch):
    def room(*a, **k): raise RuntimeError("the count's cell is unreadable")
    monkeypatch.setattr(MT, "room", room)

def test_r5_manage_a_room_check_that_raises_leaves_the_long_video_gate_open(monkeypatch, setting):
    from whatifs import manage as MG
    _screens(monkeypatch, setting); _shut(setting); _room_raises(monkeypatch)
    assert MG.MT is MT                                                                              # R5 (M3): imported at the module's top, outside every try
    def reached(n): raise RuntimeError("the slots were read")
    monkeypatch.setattr(MG, "next_slots", reached)
    with pytest.raises(RuntimeError, match="the slots were read"): MG._produce_slot([])            # no NameError, nothing held: the slots are read
    assert _rows("machine_time") == [] and _rows("pipeline_stop") == []

def test_r5_builds_a_room_check_that_raises_starts_the_change(monkeypatch, setting):
    from whatifs import builds as BLD
    _screens(monkeypatch, setting); _shut(setting); _room_raises(monkeypatch); went = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append((wf, inputs)) or True)
    assert BLD.MT is MT and BLD.request_build("make the title bigger", "tweak") is True
    assert [w[0] for w in went] == ["claude-build.yml"] and json.loads(core.S("MACHINE_HELD_BUILDS") or "[]") == [] and _rows("machine_time") == []

def test_r5_repair_a_room_check_that_raises_lets_the_repair_run(monkeypatch, tmp_path, setting):
    RP, calls, asked = _repair_bench(monkeypatch, tmp_path, '[{"status": "completed", "conclusion": "success"}]'); _shut(setting); _room_raises(monkeypatch)
    assert RP.MT is MT and RP.main() == 0 and len(asked) == 1 and _starts(calls, ["gh", "pr", "create"]) and _rows("machine_time") == []

def _gh6(monkeypatch, setting):
    """GitHub's two answers from two dicts the test changes between passes: runs by creation day, jobs by run id."""
    runs, jobs = {}, {}
    def get(path, **params): return {"workflow_runs": runs.get(params.get("created"), [])} if path == "/actions/runs" else {"jobs": jobs[path.split("/")[3]]}
    setting("MACHINE_COUNT_FROM", "2026-12-05T03:39:36Z")
    monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_get", get)
    monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "planted-not-a-token")
    return runs, jobs

def _run6(i, created, status="completed", attempt=1):
    return {"id": i, "name": "Pipeline", "status": status, "conclusion": "success" if status == "completed" else None, "created_at": created, "run_attempt": attempt}

def _job6(start, end, attempt=1):
    j = dict(_job(0, start=start, name="produce"), run_attempt=attempt)
    return dict(j, completed_at=end) if end else dict(j, completed_at=None, status="in_progress", conclusion=None)

def _never_down(seq): return all(b >= a for a, b in zip(seq, seq[1:]))

def test_r6_a_run_that_crosses_the_1st_is_counted_in_the_month_it_ended(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); t = lambda s: core.parse_iso(s)
    runs["2026-12-31"] = [_run6(201, "2026-12-31T23:45:00Z", "in_progress")]; jobs["201"] = [_job6("2026-12-31T23:46:00Z", None)]
    MT.count(t("2026-12-31T23:50:00Z")); used = [round(sum(MT.count(t("2027-01-01T00:20:00Z"))["usd"].values()), 4)]      # still running at the month's first pass
    runs["2026-12-31"] = [_run6(201, "2026-12-31T23:45:00Z")]; jobs["201"] = [_job6("2026-12-31T23:46:00Z", "2027-01-01T03:46:00Z")]      # 240 min on 2-core
    used += [round(sum(MT.count(t(f"2027-01-01T{h}:00Z"))["usd"].values()), 4) for h in ("04:00", "04:30")]
    assert used == [0.0, 1.44, 1.44] and _never_down(used), used                                   # (a): in January's count, once

def test_r6_a_re_run_attempt_adds_its_own_minutes_once(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); t = lambda s: core.parse_iso(s)
    first = _job6("2026-12-10T08:01:00Z", "2026-12-10T09:41:00Z")                                    # attempt 1: 100 min = 0.60
    runs["2026-12-10"] = [_run6(301, "2026-12-10T08:00:00Z")]; jobs["301"] = [first]
    used = [MT.count(t("2026-12-10T12:00:00Z"))["usd"]["prod"]]
    runs["2026-12-10"] = [_run6(301, "2026-12-10T08:00:00Z", "in_progress", attempt=2)]; jobs["301"] = [first, _job6("2026-12-10T12:30:00Z", None, attempt=2)]
    st = MT.count(t("2026-12-10T13:00:00Z")); used.append(st["usd"]["prod"])
    runs["2026-12-10"] = [_run6(301, "2026-12-10T08:00:00Z", attempt=2)]; jobs["301"] = [first, _job6("2026-12-10T12:30:00Z", "2026-12-10T13:20:00Z", attempt=2)]
    used += [MT.count(t(f"2026-12-10T{h}:00:00Z"))["usd"]["prod"] for h in ("14", "15")]
    assert used == [0.6, 0.6, 0.9, 0.9] and _never_down(used), used                                # (b): +50 min for attempt 2, once
    assert st["live"] == pytest.approx(0.6)                                                           # the new attempt alone runs now: the expected long video (0.60), not 0.60 + 0.18 with attempt 1 again

def test_r6_a_run_github_lists_late_is_still_counted(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); t = lambda s: core.parse_iso(s)
    used = [sum(MT.count(t("2026-12-11T00:20:00Z"))["usd"].values())]                               # the day's first pass: the run of 23:59:58 is not listed yet
    runs["2026-12-10"] = [_run6(401, "2026-12-10T23:59:58Z")]; jobs["401"] = [_job6("2026-12-11T00:00:10Z", "2026-12-11T00:30:10Z")]
    used += [round(sum(MT.count(t(f"2026-12-11T{h}Z"))["usd"].values()), 4) for h in ("00:50:00", "01:20:00")]
    assert used == [0.0, 0.18, 0.18] and _never_down(used), used                                   # (c): 30 min = 0.18, once

def _month(runs, jobs, days, a_day, first=7):
    """`a_day` finished runs of one minute on each day from `first` December on, as GitHub lists them."""
    for d in range(first, first + days):
        day = f"2026-12-{d:02d}"; runs.setdefault(day, [])
        for k in range(a_day):
            i = 47000000000 + d * 1000 + k; runs[day].append(_run6(i, f"{day}T{k % 5:02d}:10:00Z")); jobs[str(i)] = [_job6(f"{day}T{k % 5:02d}:11:00Z", f"{day}T{k % 5:02d}:12:00Z")]

def test_r6_a_run_stuck_for_days_no_longer_holds_the_count_open(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); now = core.parse_iso("2026-12-22T05:30:00Z"); monkeypatch.setattr(MT, "CAP", 9999)
    runs["2026-12-07"] = [dict(_run6(900, "2026-12-07T19:21:00Z", "queued"))]; jobs["900"] = [dict(_job6("2026-12-07T19:21:00Z", None), status="queued")]
    _month(runs, jobs, 16, 90); st = MT.count(now); cell = core.S("MACHINE_TIME_STATE")
    assert (st["day"], st["behind"], st["live"]) == ("2026-12-22", False, 0.0), (st["day"], st["behind"], st["live"])
    assert set(st["done"].values()) == {"2026-12-21", "2026-12-22"} and len(st["done"]) == 180 and len(cell) < 10000, len(cell)
    used = sum(st["usd"].values()); assert used == pytest.approx(16 * 90 * 0.006) and sum(MT.count(now)["usd"].values()) == pytest.approx(used)      # every finished run once, none again at the next pass

def test_r6_a_stuck_runs_finished_jobs_are_counted_once(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); t = core.parse_iso
    runs["2026-12-10"] = [_run6(901, "2026-12-10T08:00:00Z", "in_progress")]
    jobs["901"] = [_job6("2026-12-10T08:01:00Z", "2026-12-10T08:51:00Z"), dict(_job6("2026-12-10T08:51:00Z", None), status="queued")]              # 50 min = 0.30, then a job that never got a machine
    assert MT.count(t("2026-12-14T09:00:00Z"))["usd"]["prod"] == pytest.approx(0.30) == MT.count(t("2026-12-14T10:00:00Z"))["usd"]["prod"]

def test_r6_a_run_two_days_old_and_still_running_holds_the_day_open_as_before(monkeypatch, setting):
    runs, jobs = _gh6(monkeypatch, setting); now = core.parse_iso("2026-12-22T05:30:00Z")
    runs["2026-12-20"] = [_run6(902, "2026-12-20T05:40:00Z", "in_progress")]; jobs["902"] = [_job6("2026-12-22T05:00:00Z", None)]
    st = MT.count(now); assert st["day"] == "2026-12-20" and "902:1" not in st["done"] and st["live"] == pytest.approx(MT._need(st)["produce"]) and st["live"] > 0, st      # the expected long video, as today

def _masked(wf):
    """Each step of a workflow whose look's exit code is lost: a $( ... | ... ) inside an echo, or a pipe in $( ) with no `set -o pipefail` before it."""
    out = []
    for n, j in wf["jobs"].items():
        for s in j.get("steps", []):
            lines = str(s.get("run") or "").splitlines()
            for i, l in enumerate(lines):
                if "$(" not in l or "|" not in l.split("$(", 1)[1]: continue
                if l.strip().startswith("echo") or not any(x.strip().startswith("set -o pipefail") for x in lines[:i]): out.append(f"{n}: {l.strip()}")
    return out

def test_r7_a_look_that_crashes_fails_its_step():
    for f, looks in (("preprod.yml", 2),):
        w = _wf(f); assert _masked(w) == [], (f, _masked(w))
        runs = [s["run"] for j in w["jobs"].values() for s in j.get("steps", []) if "--check | tail -n 1" in str(s.get("run"))]
        assert len(runs) == looks and all('echo "due=$d" >> "$GITHUB_OUTPUT"' in r for r in runs), f
    old = {"jobs": {"due": {"steps": [{"run": 'pip install -q "requests>=2.31,<3"\necho "due=$(python -m whatifs.cli preprod --check | tail -n 1)" >> "$GITHUB_OUTPUT"'}]}}}
    assert _masked(old) == ['due: echo "due=$(python -m whatifs.cli preprod --check | tail -n 1)" >> "$GITHUB_OUTPUT"']
    assert _masked({"jobs": {"due": {"steps": [{"run": "d=$(python -m whatifs.cli preprod --check | tail -n 1)"}]}}})       # no pipefail before it: refused

def _run_by_the_job():
    """R8: the repo files tools/repair.py's API route runs after the model's file is written, COMPUTED: Plan Guard, each file it loads by path
    (os.path.join(ROOT, "...", "x.py")), and every repo file those import, at any depth (a package's __init__.py with it)."""
    import ast
    def mod_file(dotted):
        parts = dotted.split("."); out = []
        for i in range(1, len(parts) + 1):
            base = os.path.join(ROOT, *parts[:i])
            if os.path.isfile(base + ".py"): out.append("/".join(parts[:i]) + ".py")
            elif os.path.isfile(os.path.join(base, "__init__.py")): out.append("/".join(parts[:i]) + "/__init__.py")
        return out
    todo, seen = ["tools/plan_guard.py"], set()
    while todo:
        f = todo.pop()
        if f in seen: continue
        seen.add(f); pkg = f.rsplit("/", 1)[0].replace("/", ".")
        for n in ast.walk(ast.parse(open(os.path.join(ROOT, f), encoding="utf-8").read())):
            names = []
            if isinstance(n, ast.Import): names = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                base = (".".join(pkg.split(".")[:len(pkg.split(".")) - n.level + 1]) + ("." + n.module if n.module else "")) if n.level else (n.module or "")
                names = [base] + [base + "." + a.name for a in n.names]
            elif isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "join" and n.args and getattr(n.args[0], "id", "") == "ROOT":
                parts = [a.value for a in n.args[1:] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                if len(parts) == len(n.args) - 1 and parts and parts[-1].endswith(".py"): todo.append("/".join(parts))
            for d in names: todo += mod_file(d)
    return seen

def test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs(monkeypatch, tmp_path, capsys):
    import tools.repair as RP
    run = _run_by_the_job()
    assert {"tools/plan_guard.py", "whatifs/truth.py", "whatifs/__init__.py"} <= run and set(RP.RUN_BY_THE_JOB) == run, sorted(run)      # a new import is caught here
    for rel in sorted(run):
        RP_, calls, asked = _repair_bench(monkeypatch, tmp_path / rel.replace("/", "_"), "[]")
        os.makedirs(os.path.dirname(rel), exist_ok=True); open(rel, "w", encoding="utf-8").write(SRC)
        open("last_error.txt", "w", encoding="utf-8").write(f'Traceback (most recent call last):\n  File "/x/{rel}", line 2, in answer\nValueError: boom\n')
        assert RP_.main() == 0 and asked == [] and _starts(calls, ["git", "checkout"]) == [], rel     # refused before any paid call, nothing written
        assert "refused on the API route: " + rel in capsys.readouterr().out, rel

def _skip_step_reads(log):
    """repair.yml's step "Skip non-code failures" read in Python, exactly in the shape it has (another shape fails here, never misread):
    the lines `grep -vF` takes away, then grep -qiE's pattern, case ignored. "skipped" or "repaired"."""
    import re
    run = next(s for s in _wf("repair.yml")["jobs"]["repair"]["steps"] if s.get("name") == "Skip non-code failures")["run"]
    line = next(x for x in run.splitlines() if "grep -qiE" in x)
    m = re.fullmatch(r'\s*if (?:grep -vF \'([^\']+)\' last_error\.txt \| )?grep -qiE "(.+)"( last_error\.txt)?; then echo "skip=1" >> \$GITHUB_OUTPUT; fi\s*', line)
    assert m, line
    drop, pat, own_file = m.groups()
    lines = [x for x in log.splitlines() if not (drop and not own_file and drop in x)]          # a file named after the pattern is read whole: the filter is lost
    return "skipped" if any(re.search(pat, x, re.I) for x in lines) else "repaired"

def test_r9_a_ticks_code_crash_is_repaired_and_a_sheets_quota_error_is_skipped():
    real = open(os.path.join(ROOT, "tests", "golden", "r9_tick_failed_47639055902.txt"), encoding="utf-8").read()      # run 47639055902 (6 Dec 10:30 UTC), as gh gave it
    assert '[INFO] tick : sheet calls: {"n": 191, "quota": 0, "busiest_minute": 72}' in real and "ModuleNotFoundError: No module named 'cv2'" in real
    busy = (real.replace("tick crashed: No module named 'cv2'", "tick crashed: Sheets busy after retries")       # the store's own words after its retries (firstrun.QUOTA_WORDS)
            .replace("ModuleNotFoundError: No module named 'cv2'", "RuntimeError: Sheets busy after retries").replace('"quota": 0', '"quota": 5'))
    google = real.replace("ModuleNotFoundError: No module named 'cv2'", "RuntimeError: Sheets 403: Quota exceeded for quota metric 'Read requests' and limit 'Read requests per minute per user'")
    assert (_skip_step_reads(real), _skip_step_reads(busy), _skip_step_reads(google)) == ("repaired", "skipped", "skipped")


# ------------------------------------------------------------------ LIVE_AUDIT M3 (A2/A3): a no-op tick does not download Python and its packages again
def test_m3_the_tick_restores_its_python_and_packages_and_installs_only_on_a_miss():
    """LIVE_AUDIT M3 (A2/A3; run 48602839556 'ACTION {"action": "idle"}', 160 s = 3 billed minutes). MEASURED from the 81 saved idle ticks of 8-10 Dec
    (medians): set up 1.5 s, checkout 4.0 s, setup-python 21.0 s (it downloads Python 3.11 on ubuntu-slim every tick), pip 18.6 s (the same four
    packages every tick), the app 87.6 s; total 137.3 s = 3 billed minutes. MENDED: the tick restores the runner's Python folder - Python and the
    four packages already installed - from GitHub's cache, keyed by the workflow's own text, BEFORE setup-python (which then finds it); pip runs only
    on a miss. A due tick runs the same Python 3.11, the same pip line and the same command; the produce and release jobs are untouched."""
    tick = _wf("pipeline.yml")["jobs"]["tick"]; steps = tick["steps"]
    uses = [s.get("uses", "") for s in steps]
    i_cache = next(i for i, s in enumerate(steps) if s.get("uses", "").startswith("actions/cache@"))
    i_py = uses.index("actions/setup-python@v6")
    i_pip = next(i for i, s in enumerate(steps) if str(s.get("run", "")).startswith("pip install"))
    assert uses[0] == "actions/checkout@v6" and 0 < i_cache < i_py < i_pip, uses
    c = steps[i_cache]; assert c["uses"] == "actions/cache@v5" and c["with"]["path"] == "${{ runner.tool_cache }}/Python" and c.get("id") == "pycache"
    assert c["with"]["key"] == "tick-python-${{ runner.os }}-${{ hashFiles('.github/workflows/pipeline.yml') }}" and "restore-keys" not in c["with"]      # an exact hit only: the pip line is in the key
    assert steps[i_py]["with"] == {"python-version": "3.11"}
    assert "if" not in steps[i_pip]      # REVIEW1 B14: was `if: steps.pycache.outputs.cache-hit != 'true'` - on a hit a newer Python patch had no packages and every tick failed on import; pip now runs on every tick (a hit finds them installed)
    assert steps[i_pip]["run"].startswith('pip install -q "requests>=2.31,<3" "numpy>=1.26,<2.1" "opencv-python-headless>=4.13.0.92,<=4.13.0.92" "pillow>=10,<13"')
    assert steps[i_pip + 1] == {"id": "t", "run": "python -m whatifs.cli tick"}          # the tick right after the install (M9 item 9 adds only its failure upload after it)
    pl = _wf("pipeline.yml")["jobs"]
    for j in ("owner_inbox", "produce", "release"): assert not any(str(s.get("with", {}).get("path", "")).endswith("/Python") for s in pl[j]["steps"]), j      # nothing else changed


# ------------------------------------------------------------------ LIVE_AUDIT M9 item 10 (G10): firstrun's quota line reads only the last 24 hours
def test_m9_10_firstrun_counts_only_the_quota_errors_of_the_last_24_hours():
    """LIVE_AUDIT M9 item 10 (G10): one Sheets quota error days old kept firstrun's 'no quota error in the log' red on every later run. MENDED:
    only a quota error of the last 24 hours makes it red; an older one is not counted (the line says so); a fresh one still is."""
    from whatifs import firstrun as FR
    now = core.now_utc(); st = core.store()
    def line(): out = []; FR._g3(st, out); return next(r for r in out if r["what"] == "no quota error in the log")
    st.append("Run_Log", [{"ts": core.iso(now - dt.timedelta(hours=30)), "job": "tick", "level": "ERROR", "message": "tick crashed: Sheets busy after retries"}])
    r = line(); assert r["ok"] is True and r["line"] == "Run_Log: no Sheets quota error in the last 24 hours", r
    st.append("Run_Log", [{"ts": core.iso(now - dt.timedelta(hours=2)), "job": "tick", "level": "ERROR", "message": "Sheets 429: busy"}])
    r = line(); assert r["ok"] is False and r["line"].startswith("Run_Log: a Sheets quota error at ") and "the tick sent too many calls" in r["line"], r


# ------------------------------------------------------------------ LIVE_AUDIT M9 item 9 (G9): a failing tick leaves its error for the Repair Bot
def test_m9_9_a_failing_tick_uploads_its_last_error_before_it_exits():
    """LIVE_AUDIT M9 item 9 (G9; repair runs 47639055902, 47647969208 after the tick's cv2 crash: 'no valid artifacts found to download'). The tick
    wrote its crash nowhere and uploaded nothing. MENDED: the tick writes its crash to last_error.txt (WI_CRASH_FILE, as produce and release) and a
    failed tick uploads it as error-<run id> - the artifact repair.yml downloads - before the job ends; a tick that passed uploads nothing."""
    wf = _wf("pipeline.yml")["jobs"]; tick = wf["tick"]
    assert tick["env"]["WI_CRASH_FILE"] == "last_error.txt"
    last = tick["steps"][-1]; prod = wf["produce"]["steps"][-1]
    assert last == prod and last["if"] == "failure()" and last["uses"] == "actions/upload-artifact@v6", (last, prod)
    assert last["with"] == {"name": "error-${{ github.run_id }}", "path": "last_error.txt", "retention-days": 3}
