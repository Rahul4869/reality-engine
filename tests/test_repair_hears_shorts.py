"""Desk I1 (22 Dec 2026): from January no session helps the pipeline, so the Repair Bot must hear the job that makes the Shorts, and its own road must
work from end to end. BEFORE: repair.yml did not name the films' job; a crash inside a Short ended the job green (shorts2.run keeps it on the row) and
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
    assert {"Pipeline", "Setup", "Learning Loop", "Trend Scout", "Monthly Brief", "Films", "Stage", "Own movement", "3D kit", "Pre-production", "Fix held video", "Keep Alive", "Look Ahead"} == set(heard), heard      # K45: + Stage; K88: + Own movement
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
    monkeypatch.chdir(repo); monkeypatch.setenv("RUN_ID", "777"); monkeypatch.setenv("WF_NAME", "Films"); monkeypatch.setenv("GH_REPO", "me/re")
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

def test_a_fault_that_comes_back_is_built_three_times_in_90_days_and_then_told_once_a_week(monkeypatch, tmp_path):
    import datetime as dt
    RP, _calls, sent = _bench(monkeypatch, tmp_path); _fail("one"); assert RP.main() == 0 and RP.main() == 0
    assert len(sent) == 1 and _told() == []                                                           # its change is being built or waits on its own card: nothing to add
    real = core.now_utc                                                                               # a Merge card lives 7 days: merged or closed by then
    for n in (1, 2): monkeypatch.setattr(core, "now_utc", lambda n=n: real() + dt.timedelta(days=8 * n)); assert RP.main() == 0 and RP.main() == 0 and len(sent) == 1 + n and "CAME BACK" in sent[-1] and _told() == []      # L66 (25 Dec 2026)
    monkeypatch.setattr(core, "now_utc", lambda: real() + dt.timedelta(days=24)); assert RP.main() == 0 and RP.main() == 0
    assert len(sent) == 3 and len(_told()) == 1 and "is back" in _told()[0]["text"] and "you are needed" in _told()[0]["text"], [r["text"] for r in _told()]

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
    assert len(_told()) == 1 and "actions/runs/777" in _told()[0]["text"] and "Films" in _told()[0]["text"], _told()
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

# ------------------------------------------------------------------ 4b (the read of 22 Dec, R1): his pause stops a paid repair
def _attempts(): return [r for r in core.store().rows("Run_Log") if str(r.get("message", "")).startswith("repair attempt ")]

@pytest.mark.parametrize("engine", ["claude_code", "api"])
def test_a_crash_while_he_has_it_paused_is_told_once_and_buys_nothing(monkeypatch, tmp_path, setting, engine):
    from whatifs import models
    RP, _calls, sent = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": engine}); setting("PAUSED", "TRUE"); asked = []
    monkeypatch.setattr(models, "ask", lambda *a, **k: asked.append(a) or "")
    _fail("one"); assert RP.main() == 0 and RP.main() == 0
    assert sent == [] and asked == [] and _attempts() == []                                           # no build, no model call, no place of the week used
    assert len(_told()) == 1 and "is paused" in _told()[0]["text"], [r["text"] for r in _told()]
    if engine == "api": return
    setting("PAUSED", "FALSE")                                                                        # his Resume: the fault is still open, so its next failure is repaired
    assert RP.main() == 0 and len(sent) == 1 and "ValueError: one" in sent[0] and len(_attempts()) == 1

def test_a_pause_with_an_end_date_holds_a_repair_until_that_date(monkeypatch, tmp_path, setting):
    import datetime as dt
    RP, _calls, sent = _bench(monkeypatch, tmp_path); _fail("one")
    setting("PAUSED_UNTIL", core.iso(core.now_utc() + dt.timedelta(days=2))); assert RP.main() == 0 and sent == []
    setting("PAUSED_UNTIL", core.iso(core.now_utc() - dt.timedelta(days=2))); assert RP.main() == 0 and len(sent) == 1

@pytest.mark.parametrize("how", ["the Sheet does not answer", "the job has no Sheet"])
def test_a_pause_that_cannot_be_read_counts_as_paused(monkeypatch, tmp_path, how):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); _fail("one"); told = []
    monkeypatch.setattr(RP, "main_failed", lambda why, key="": told.append(why))
    if how == "the job has no Sheet": monkeypatch.setattr(core, "FAKE", False)                        # a lost secret: the store is an empty local one, whose pause would read FALSE
    else:
        def gone(refresh=False): raise RuntimeError("Sheets busy after retries")
        monkeypatch.setattr(core, "settings", gone)
    assert RP.main() == 0 and sent == [] and _attempts() == [] and len(told) == 1 and "could not be read" in told[0], (sent, told)

# ------------------------------------------------------------------ 4c (the read of 22 Dec, R2): the builder never reaches main by itself
def _build_jobs(): return _wf("claude-build.yml")["jobs"]
def _denied():
    import shlex
    args = next(s for s in _build_jobs()["build"]["steps"] if "claude-code-action" in str(s.get("uses", "")))["with"]["claude_args"]
    assert "--disallowedTools" in args, args
    out = []
    for w in shlex.split(args.split("--disallowedTools", 1)[1]):
        if w.startswith("--"): break
        out.append(w)
    return out

def _refused(command):
    """Claude Code's reading of a Bash rule (code.claude.com/docs/en/permissions, 22 Dec 2026): a `*` is any text, the rest is as written; a last ` *`
    that is the rule's only star also takes the bare command. The page's own limit: `git -C . push ...`, `sh -c '...'` and curl are not seen."""
    import re
    for rule in _denied():
        body = re.fullmatch(r"Bash\((.+)\)", rule).group(1)
        if re.fullmatch(".*".join(re.escape(x) for x in body.split("*")), command) or (body.count("*") == 1 and body.endswith(" *") and command == body[:-2]): return True
    return False

@pytest.mark.parametrize("command", ["gh pr merge", "gh pr merge 12 --squash", "gh pr merge --auto --squash", "gh api -X PUT repos/o/r/pulls/12/merge", "git push origin main",
                                     "git push origin HEAD:main", "git push -u origin HEAD:refs/heads/main", "git push --force origin +main", "git push origin claude/repair-1:main --force",
                                     "git push --all", "git push origin --all", "git push --mirror"])
def test_the_builder_is_refused_a_merge_and_a_push_to_main(command): assert _refused(command), _denied()

@pytest.mark.parametrize("command", ["git push -u origin HEAD", "git push", "git push origin claude/repair-17", 'gh pr create --title "[repair] the merge card" --body "main reason"', "gh pr view",
                                     'git commit -m "repair: the push to main"', "git log origin/main..HEAD", "git diff main"])
def test_the_builder_may_still_do_its_own_work(command): assert not _refused(command), _denied()

BEFORE, OTHER, NOW, BOT, HE = "a" * 40, "b" * 40, "c" * 40, "github-actions[bot]", "his-name"
def _fence(tmp_path, head, listed, files, main0):
    """The report job's own step, run by bash as GitHub runs it (`bash -e`), with a gh that answers as GitHub does. `listed` None = GitHub refuses the read."""
    import shutil, subprocess
    bash = shutil.which("bash")
    if not bash: pytest.skip("no bash on this machine")
    run = next((s["run"] for s in _build_jobs()["report"]["steps"] if s.get("id") == "fence"), None); assert run, "no step looks at main after the builder"
    (tmp_path / "listed").write_text("".join("\t".join(x) + "\n" for x in listed or []), encoding="utf-8", newline="\n"); (tmp_path / "out").write_text("")
    fake = (f"gh() {{ case \"$2\" in *activity*) {'return 1' if listed is None else 'cat listed'} ;; *compare*) printf '%s' '{files}' ;; esac; }}\n"
            f"git() {{ echo {head}; }}\nsleep() {{ :; }}\n")
    env = dict(os.environ, GH_REPO="o/r", MAIN0=main0, BUILD_T0="1787000000", GITHUB_OUTPUT="out")
    r = subprocess.run([bash, "-e", "-c", fake + run], cwd=tmp_path, capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    return dict(x.split("=", 1) for x in (tmp_path / "out").read_text().split())

@pytest.mark.parametrize("head, listed, files, main0, said", [
    (BEFORE, [], "", BEFORE, {}),                                                                     # main stands where it stood
    (NOW, [], "", "", {}),                                                                            # the builder never started
    (NOW, [(HE, BEFORE, NOW)], "whatifs/core.py", BEFORE, {}),                                        # his own Merge of another change in that hour
    (NOW, [(BOT, BEFORE, NOW)], ".keepalive", BEFORE, {}),                                            # Keep Alive's own commit (the 1st and the 15th)
    (NOW, [(BOT, BEFORE, NOW)], "whatifs/core.py", BEFORE, {"why": "moved", "at": NOW}),              # the builder's push, or its own merge
    (NOW, [(HE, OTHER, NOW), (BOT, BEFORE, OTHER)], "whatifs/core.py", BEFORE, {"why": "moved", "at": OTHER}),      # ... under a later Merge of his
    (NOW, [(BOT, BEFORE, NOW)], ".keepalive whatifs/core.py", BEFORE, {"why": "moved", "at": NOW}),
    (NOW, [("unread", BEFORE, NOW)], "whatifs/core.py", BEFORE, {"why": "moved", "at": NOW}),         # GitHub names nobody
    (NOW, None, "", BEFORE, {"why": "unread", "at": NOW}),                                            # GitHub did not answer: never taken for "all is well"
    (NOW, [(HE, BEFORE, OTHER)], "", BEFORE, {"why": "unread", "at": NOW})])                          # its list is behind main: the same
def test_a_change_that_reached_main_during_a_build_without_his_merge_is_found(tmp_path, head, listed, files, main0, said):
    assert _fence(tmp_path, head, listed, files, main0) == said

def test_the_report_alarms_him_from_the_code_main_had_before_the_builder_and_ends_red():
    jobs = _build_jobs(); steps = jobs["report"]["steps"]; i = next((i for i, s in enumerate(steps) if s.get("id") == "fence"), None)
    clock = next(s for s in jobs["build"]["steps"] if s.get("id") == "clock")["run"]
    assert "ls-remote" in clock and '[ -n "$MAIN0" ]' in clock and jobs["build"]["outputs"]["main0"] == "${{ steps.clock.outputs.main0 }}"      # unread = the job stops before the paid step
    assert i == 1 and "secrets." not in str(steps[i]) and "python" not in steps[i]["run"] and "pip " not in steps[i]["run"]      # none of main's code runs before main is known to be his
    back, last = steps[i + 1], steps[-1]; assert len(steps) == i + 3
    assert back["if"] == "steps.fence.outputs.why != ''" and "actions/checkout" in back["uses"] and back["with"] == {"ref": "${{ needs.build.outputs.main0 }}", "persist-credentials": False}
    assert last["env"]["MOVED"] == "${{ steps.fence.outputs.why }}" and last["env"]["MOVED_AT"] == "${{ steps.fence.outputs.at }}"
    first = last["run"].splitlines()[0]
    assert first.startswith('if [ -n "$MOVED" ]; then ') and 'tools/repair.py --main-moved "$MOVED" "$MOVED_AT"' in first and first.endswith("exit 1; fi"), first      # before the change is offered to him

@pytest.mark.parametrize("why, words", [("moved", "without your Merge"), ("unread", "did not say who")])
def test_that_alarm_is_an_alarm_with_the_page_of_the_change(monkeypatch, why, words):
    import tools.repair as RP
    from whatifs import notify as NT
    monkeypatch.setenv("GH_REPO", "me/re"); RP.main_moved(why, NOW); RP.main_moved(why, NOW)
    a = [r for r in core.store().rows("Owner_Actions") if NT.klass(r.get("kind")) == NT.ALARM]
    assert len(a) == 1 and words in a[0]["text"] and f"github.com/me/re/commit/{NOW}" in a[0]["text"], a

# ------------------------------------------------------------------ 4d: AUTO_MERGE_REPAIRS FALSE = his tap, on every road
def test_with_the_automatic_merge_off_no_step_merges_a_repair(monkeypatch, tmp_path, setting):
    import re
    setting("AUTO_MERGE_REPAIRS", "FALSE")
    for f in ("claude-build.yml", "repair.yml"):
        for job in _wf(f)["jobs"].values():
            for run in [str(s.get("run", "")) for s in job["steps"]]: assert not re.search(r"gh pr merge|/merge\b|git push|merge_pr|gh pr review", run), (f, run)
    RP, calls, _sent = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "api", "AUTO_MERGE_REPAIRS": "FALSE"}); monkeypatch.setattr(RP, "_suite_green", lambda br: True)      # the API road
    _fail("boom"); assert RP.main() == 0 and [c for c in calls if c[:3] == ["gh", "pr", "create"]] and not [c for c in calls if "merge" in c], calls
    merged = []; monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": merged.append(n) or (True, "merged"))      # Claude Code's road: every check green and his silence
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"mergeable": True, "checks": "green", "merged": False, "state": "open", "cross": False})
    BLD.build_ready("50", "repair", "claude/repair-1"); card = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "build_ready")
    BLD.sweep(); BLD._on_default(card)
    assert merged == [] and "Tap Merge" in card["text"] and "by itself" not in card["text"], card

# ------------------------------------------------------------------ 4e: the repair drill (REPAIR_PROOF, 22 Dec) - it leaves with tools/drill.py. Never a test that the drill crashes: its repair would turn it red
def _drill_bench(monkeypatch, tmp_path, event="workflow_dispatch", job="Keep Alive", trace="tools/drill.py", prs="[]"):
    RP, _calls, sent = _bench(monkeypatch, tmp_path, prs=prs); os.makedirs("tools"); open("tools/drill.py", "w", encoding="utf-8").write("def letters(word): return {}\n")
    monkeypatch.setenv("WF_NAME", job); monkeypatch.setenv("RUN_EVENT", event)
    open("last_error.txt", "w", encoding="utf-8").write(f'Traceback (most recent call last):\n  File "/x/re/{trace}", line 6, in letters\nKeyError: \'p\'\n')
    return RP, sent

def test_the_drill_started_by_hand_buys_its_one_repair_in_his_pause(monkeypatch, tmp_path, setting):
    RP, sent = _drill_bench(monkeypatch, tmp_path); setting("PAUSED", "TRUE")
    assert RP.main() == 0 and len(sent) == 1 and "tools/drill.py" in sent[0] and len(_attempts()) == 1 and _told() == []
    assert RP.main() == 0 and len(sent) == 1                                                          # the same word again: once only, in his pause too

@pytest.mark.parametrize("other", [{"event": "schedule"}, {"job": "Pipeline"}, {"trace": "whatifs/plainmod.py"}, {"event": ""}])
def test_nothing_but_that_drill_buys_a_repair_in_his_pause(monkeypatch, tmp_path, setting, other):
    RP, sent = _drill_bench(monkeypatch, tmp_path, **other); setting("PAUSED", "TRUE")
    assert RP.main() == 0 and sent == [] and _attempts() == [] and len(_told()) == 1 and "is paused" in _told()[0]["text"], (other, sent)

def test_the_drill_keeps_the_weeks_three_and_the_money_door(monkeypatch, tmp_path, setting):
    setting("PAUSED", "TRUE"); real = BLD.request_build
    three = json.dumps([{"createdAt": core.iso(), "title": f"[repair] fault {i}"} for i in range(3)])
    RP, sent = _drill_bench(monkeypatch, tmp_path, prs=three); assert RP.main() == 0 and sent == [] and "3 repairs" in _told()[0]["text"]
    RP, _sent = _drill_bench(monkeypatch, tmp_path / "b"); went = []; monkeypatch.setattr(BLD, "request_build", real)      # the real door, with no build money left in the month
    from whatifs import governor as G
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False: 0.0); monkeypatch.setattr(BLD, "_book", lambda *a: went.append(a))
    assert RP.main() == 0 and went == [] and BLD.LAST["held"] and _attempts() == []

def test_the_drill_runs_only_by_hand_with_a_typed_word_and_reaches_nothing_of_his():
    y = _wf("keepalive.yml"); on, steps = y[True], y["jobs"]["keep"]["steps"]
    box = on["workflow_dispatch"]["inputs"]["drill"]; assert box["default"] == "" and box["required"] is False and on["schedule"] == [{"cron": "0 3 1,15 * *"}]
    usual = next(s for s in steps if "git commit" in str(s.get("run", ""))); assert usual["if"] == "${{ !inputs.drill }}"      # the clock's run gives no word: the usual commit, as before
    ours = [s for s in steps if "drill" in str(s) and s is not usual]
    assert len(ours) == 2 and all("inputs.drill" in s["if"] and "!" not in s["if"] for s in ours), ours
    assert "${{" not in ours[0]["run"] and ours[1]["with"]["name"] == "error-${{ github.run_id }}" and ours[1]["with"]["path"] == "last_error.txt"      # the name repair.yml fetches
    assert "secrets." not in str(y)
    assert _wf("repair.yml")["jobs"]["repair"]["env"]["RUN_EVENT"] == "${{ github.event.workflow_run.event }}"
    named = [f for d, _s, fs in os.walk(os.path.join(ROOT, "whatifs")) for f in fs if f.endswith(".py") and "tools.drill" in open(os.path.join(d, f), encoding="utf-8").read().replace("/", ".")]
    assert named == []                                                                                # no film, Sheet, money or message uses it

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
