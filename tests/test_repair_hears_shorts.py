"""Desk I1 (22 Dec 2026): from January no session helps the pipeline, so the Repair Bot must hear the job that makes the Shorts, and its own road must
work from end to end. BEFORE: repair.yml did not name "Special reel"; a crash inside a Short ended the job green (shorts2.run keeps it on the row) and
left no traceback; the builder's workflow had never run once and refuses a start made by the bot's own token; the same error could be built again at
every failed run; and a repair that failed, or a repair job that broke, told nobody. No keys, no network."""
import json, os, types
import pytest, yaml
from whatifs import core, builds as BLD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACE = 'Traceback (most recent call last):\n  File "/x/whatifs/plainmod.py", line 2, in answer\nValueError: %s\n'

def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))
@pytest.fixture(autouse=True)
def _his_screens(setting): setting("TWO_SCREENS_ON", "TRUE")                                           # as his Sheet has it (the suite's older tests run without)
def _told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "repair_waiting"]

# ------------------------------------------------------------------ 1: which jobs the bot hears
def test_the_repair_bot_hears_the_shorts_job_and_every_name_it_listens_to_exists():
    heard = _wf("repair.yml")[True]["workflow_run"]["workflows"]
    names = {_wf(f)["name"] for f in os.listdir(os.path.join(ROOT, ".github", "workflows")) if f.endswith(".yml")}
    assert {"Pipeline", "Setup", "Learning Loop", "Trend Scout", "Monthly Brief", "Special reel", "Pre-production", "Fix held video", "Keep Alive"} == set(heard), heard
    assert set(heard) <= names, set(heard) - names                                                    # a renamed workflow is never unheard in silence
    assert not {"Repair Bot", "Claude build", "Checks", "Calibrate the film judge"} & set(heard)      # never itself (a loop), never a verdict that ends red

# ------------------------------------------------------------------ 2: a crash that ends green leaves its record and makes the job red
def _crashing_short(monkeypatch, setting, boom):
    from tests.test_review1_s import _short_road
    SH, _made = _short_road(monkeypatch, setting); setting("SHORTS_START_HOUR_IST", "0")
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))                                # the judge's own door has its own tests
    monkeypatch.setattr(SH, "make", boom)
    return SH.run(force=True, now=core.now_utc())

def test_a_crash_inside_a_short_leaves_its_traceback_for_the_bot(monkeypatch, setting, tmp_path):
    rec = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(rec))
    def boom(*a, **k): return {}["the shot that is not there"]
    r = _crashing_short(monkeypatch, setting, boom)
    assert r["ok"] is False and "skipped" not in r and "held" not in r, r                             # the job itself still ends green
    text = rec.read_text(encoding="utf-8")
    assert "KeyError" in text and "whatifs/shorts2.py" in text.replace("\\", "/") and "Traceback (most recent call last)" in text, text[-600:]

def test_a_stop_of_the_codes_own_is_no_crash_and_nothing_is_written(monkeypatch, setting, tmp_path):
    """A check's answer or a seller's refusal ends in our own `raise`: no build is paid for it, the job stays green and the row says why, as before."""
    from whatifs import render as RND
    rec = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(rec))
    r = _crashing_short(monkeypatch, setting, lambda *a, **k: RND._load(str(tmp_path / "no_picture.png"), 10, 10))
    assert r["ok"] is False and "cannot read" in r["why"] and not rec.exists(), r

@pytest.mark.parametrize("cause, kept", [(KeyError("a fault of the code"), True), (None, False)])
def test_a_stop_raised_over_a_fault_of_the_code_is_a_crash(monkeypatch, tmp_path, cause, kept):
    """`raise OwnStop(...) from e`: what decides is the first cause - a KeyError under it is a fault of the code; a network failure or our own raise is not."""
    import requests
    rec = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(rec))
    def go():
        try: raise cause or requests.exceptions.ConnectionError("reset by peer")
        except Exception as e: raise RuntimeError("the figure's sheet could not be read") from e
    try: go()
    except Exception as e: core.log(f"Short failed (nothing posted): {e}", "WARN")
    assert rec.exists() is kept

def test_a_job_that_asks_for_no_record_gets_none(monkeypatch, tmp_path):
    monkeypatch.delenv("WI_CRASH_FILE", raising=False); monkeypatch.setattr(core, "crash_file", lambda: str(tmp_path / "x.txt"))
    try: {}["x"]
    except KeyError as e: core.log(f"Short failed (nothing posted): {e}", "WARN")
    monkeypatch.setenv("WI_CRASH_FILE", str(tmp_path / "x.txt")); core.log("Short failed (nothing posted): no exception in flight", "WARN")
    try: {}["x"]
    except KeyError as e: core.log(f"a step was skipped: {e}", "WARN")                                # every other caught error stays what it was: a WARN line
    assert not (tmp_path / "x.txt").exists()

def test_the_shorts_job_turns_red_on_that_record_and_uploads_it():
    job = _wf("special.yml")["jobs"]["special"]; steps = job["steps"]
    assert job["env"]["WI_CRASH_FILE"] == "last_error.txt"
    red, up = steps[-2], steps[-1]
    assert "whatifs.cli special" in steps[-3]["run"] and red["if"] == "hashFiles('last_error.txt') != ''" and "exit 1" in red["run"]
    assert up["if"] == "failure()" and "actions/upload-artifact" in up["uses"]
    assert up["with"] == {"name": "error-${{ github.run_id }}", "path": "last_error.txt", "retention-days": 3}

# ------------------------------------------------------------------ 3: the builder's road can be walked
def test_the_builder_takes_a_start_by_the_bots_own_token_and_may_work():
    """claude-code-action v1 (src/modes/agent/index.ts -> checkHumanActor) refuses a start by github-actions[bot] unless it is named; with a bot named it
    leaves auto mode, so a tool no rule allows is denied; without github_token it needs the Claude app installed on the repository."""
    job = _wf("claude-build.yml")["jobs"]["build"]; steps = job["steps"]
    i = next(i for i, s in enumerate(steps) if "claude-code-action" in str(s.get("uses", ""))); w = steps[i]["with"]
    assert w["allowed_bots"] == "github-actions" and w["github_token"] == "${{ github.token }}"
    tools = w["claude_args"].split("--allowedTools ", 1)[1].split()[0].split(",")
    assert {"Bash", "Edit", "Write", "Read"} <= set(tools), tools
    assert "git push" in w["prompt"]                                                                  # `gh pr create` without a terminal needs the branch on GitHub
    pip = [k for k, s in enumerate(steps) if "pip install" in str(s.get("run", ""))]
    assert pip and pip[0] < i and "pytest" in steps[pip[0]]["run"] and any("setup-python" in str(s.get("uses", "")) for s in steps[:i])

# ------------------------------------------------------------------ 4: never a loop, always told once
def _bench(monkeypatch, tmp_path, settings=None, prs="[]", runs="[]", plan_guard_rc=0):
    import tools.repair as RP
    from whatifs import models
    repo = tmp_path / "repo"; (repo / "whatifs").mkdir(parents=True); (repo / "whatifs" / "plainmod.py").write_text("def answer():\n    return 42\n", encoding="utf-8")
    monkeypatch.chdir(repo); monkeypatch.setenv("RUN_ID", "777"); monkeypatch.setenv("WF_NAME", "Special reel"); monkeypatch.setenv("GH_REPO", "me/re")
    cells = dict(settings or {}); monkeypatch.setattr(RP, "_setting", lambda key, default: cells.get(key, default)); monkeypatch.setattr(RP, "POLL_S", 0)
    calls, sent = [], []
    def run(cmd, *a, **k):
        cmd = list(cmd); calls.append(cmd)
        out = prs if cmd[:3] == ["gh", "pr", "list"] and "in:title" in " ".join(cmd) else runs if cmd[:3] == ["gh", "run", "list"] else "[]"
        return types.SimpleNamespace(returncode=plan_guard_rc if "tools/plan_guard.py" in cmd else 0, stdout=out)
    monkeypatch.setattr(RP.subprocess, "run", run)
    monkeypatch.setattr(models, "ask", lambda *a, **k: "def answer():\n    return 42\n# repaired\n")
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **k: sent.append(spec) or True)
    return RP, calls, sent

def _fail(words): open("last_error.txt", "w", encoding="utf-8").write(TRACE % words)

def test_the_same_error_is_built_once_and_a_week_holds_three(monkeypatch, tmp_path):
    """The builder's run opens no pull request for an hour, or none at all: its start is on the Run_Log, so the next failed run never starts it again."""
    RP, _calls, sent = _bench(monkeypatch, tmp_path)
    for words in ("one", "one", "two", "two", "three", "four", "five"): _fail(words); assert RP.main() == 0
    assert len(sent) == 3 and ["ValueError: one" in sent[0], "ValueError: two" in sent[1], "ValueError: three" in sent[2]] == [True] * 3, len(sent)
    told = _told(); assert len(told) == 1 and "3 repairs" in told[0]["text"], [r["text"] for r in told]      # "four" and "five" are not heard in silence: one message

def test_a_fault_that_comes_back_after_its_repair_is_told_once_a_week_and_never_built_twice(monkeypatch, tmp_path):
    import datetime as dt
    RP, _calls, sent = _bench(monkeypatch, tmp_path); _fail("one"); assert RP.main() == 0 and RP.main() == 0
    assert len(sent) == 1 and _told() == []                                                           # its change is being built or waits on its own card: nothing to add
    real = core.now_utc; monkeypatch.setattr(core, "now_utc", lambda: real() + dt.timedelta(days=8))  # a Merge card lives 7 days: merged or closed by now
    assert RP.main() == 0 and RP.main() == 0
    assert len(sent) == 1 and len(_told()) == 1 and "is back" in _told()[0]["text"], [r["text"] for r in _told()]

def test_a_change_of_the_desk_with_repair_in_its_title_takes_no_place_of_the_weeks(monkeypatch, tmp_path):
    now = core.iso()
    titles = ["The repair bot hears the job that makes the Shorts", "Fixes of 15 Dec: a Short is repaired before it is held", "Repairs of the week"]
    RP, _calls, _sent = _bench(monkeypatch, tmp_path, prs=json.dumps([{"createdAt": now, "title": t} for t in titles]))
    assert RP._recent_prs() == 0
    RP2, _calls, _sent = _bench(monkeypatch, tmp_path / "b", prs=json.dumps([{"createdAt": now, "title": t} for t in ("Repair whatifs/voice.py", "[repair] the caption line", "Repairs")]))
    assert RP2._recent_prs() == 2

def test_a_repair_that_fails_its_tests_is_told_once(monkeypatch, tmp_path):
    RP, _calls, _sent = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "api"}, plan_guard_rc=1)
    _fail("boom"); assert RP.main() == 1
    assert len(_told()) == 1 and "actions/runs/777" in _told()[0]["text"] and "Special reel" in _told()[0]["text"], _told()
    RP.main_failed("the repair job itself stopped")                                                   # the job's last step, after the red main(): the same run, already told
    assert len(_told()) == 1

def test_a_repair_job_that_breaks_itself_is_told_once(monkeypatch, tmp_path):
    RP, _calls, _sent = _bench(monkeypatch, tmp_path)
    RP.main_failed("the repair job itself stopped"); RP.main_failed("the repair job itself stopped")
    assert len(_told()) == 1 and "The repair job itself stopped. Nothing was changed." in _told()[0]["text"], _told()
    last = _wf("repair.yml")["jobs"]["repair"]["steps"][-1]
    assert last["if"] == "failure()" and "tools/repair.py --failed" in last["run"] and "pip install" in last["run"]      # it also speaks when the install before it broke

@pytest.mark.parametrize("before, said", [("success", 0), ("failure", 1)])
def test_a_job_that_stops_before_our_code_is_told_when_it_happens_twice(monkeypatch, tmp_path, before, said):
    """A mirror that does not answer once mends itself; the same job red twice in a row outside our code needs a person - and nobody heard it."""
    RP, _calls, sent = _bench(monkeypatch, tmp_path, runs=json.dumps([{"conclusion": "failure"}, {"conclusion": before}]))
    open("last_error.txt", "w", encoding="utf-8").write("curl: (22) The requested URL returned error: 404\n")
    assert RP.main() == 0 and sent == [] and len(_told()) == said
    monkeypatch.setenv("RUN_ID", "778"); assert RP.main() == 0 and len(_told()) == said               # once a week, not once a run

def test_a_builder_that_ends_without_a_change_tells_him():
    rep = _wf("claude-build.yml")["jobs"]["report"]["steps"][-1]; run = rep["run"]
    part = run.split("no pull request was opened", 1)[1].split("exit 1; fi", 1)[0]
    assert '[ "$BUILD_KIND" = "repair" ]' in part and "tools/repair.py --failed" in part and "RUN_ID=" in part

def test_a_repair_whose_tests_are_red_says_so_on_its_card(monkeypatch):
    BLD.build_ready("50", "repair", "claude/repair-1")
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"mergeable": True, "checks": "red", "merged": False, "state": "open", "cross": False})
    assert BLD.sweep() == 0 and BLD.sweep() == 0
    c = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "build_ready"]
    assert len(c) == 1 and c[0]["status"] == "OPEN" and c[0]["text"].count("Not merged yet: a check failed.") == 1, c

# ------------------------------------------------------------------ 5: what the bot may never merge by itself
def test_the_files_that_judge_buy_and_publish_a_short_never_merge_by_themselves():
    from tools.repair import PROTECTED
    asked = {"publicdoor", "filmjudge", "stillsproof", "topicgate", "stranger", "shortab", "shorthook", "slop", "similarity", "launch", "specials", "spinoff", "push", "makeup", "settle",
             "allin", "sellers", "samples", "samplekinds", "eleven", "drift"}
    assert not [f for f in asked if f"whatifs/{f}.py" not in PROTECTED]
    assert all(os.path.exists(os.path.join(ROOT, p)) for p in PROTECTED)
    assert BLD._guarded([{"filename": "whatifs/filmjudge.py"}]) == ["whatifs/filmjudge.py"]           # an ordered tweak that merges after 24 h asks the same list
