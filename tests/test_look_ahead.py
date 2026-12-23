"""THE CALENDAR (the desk, 22 Dec 2026): the monthly look at a day still to come (.github/workflows/lookahead.yml) holds no key, asks what Checks ask, and a red
one reaches him by the repair bot's own road - told once, nothing bought. No keys, no network."""
import json, os, types
import pytest, yaml
from whatifs import core, builds as BLD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _text(*p): return open(os.path.join(ROOT, *p), encoding="utf-8").read()
def _wf(name): return yaml.safe_load(_text(".github", "workflows", name))
RED = "LOOK AHEAD 2027-03-01\nFAILED tests/test_docs_current.py::test_a_sheets_quota_paper\nFAILED the free rehearsal\n"

@pytest.fixture(autouse=True)
def _his_screens(setting): setting("TWO_SCREENS_ON", "TRUE")
def _told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "repair_waiting"]

def _bot(monkeypatch, tmp_path, err, before="[]", job="Look Ahead"):
    from tools import repair as REP
    (tmp_path / "last_error.txt").write_text(err, encoding="utf-8"); monkeypatch.chdir(tmp_path)
    for k, v in {"WF_NAME": job, "RUN_ID": "77", "GH_REPO": "o/r", "REPO": "o/r", "RUN_EVENT": "schedule"}.items(): monkeypatch.setenv(k, v)
    asked = []; monkeypatch.setattr(BLD, "request_build", lambda *a, **k: asked.append(a))
    monkeypatch.setattr(REP.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=before, stderr=""))
    return REP.main(), asked

def test_a_day_that_will_break_is_told_once_and_nothing_is_bought(monkeypatch, tmp_path):
    for _ in range(2): assert _bot(monkeypatch, tmp_path, RED) == (0, [])
    rows = _told(); assert len(rows) == 1, rows
    said = json.dumps(rows[0]); assert "1 March 2027" in said and "test_a_sheets_quota_paper" in said and "https://github.com/o/r/actions/runs/77" in said, said

@pytest.mark.parametrize("before, told", [('[{"conclusion": "failure"}, {"conclusion": "success"}]', 0), ('[{"conclusion": "failure"}, {"conclusion": "failure"}]', 1)])
def test_a_look_that_could_not_be_made_is_told_the_second_time(monkeypatch, tmp_path, before, told):
    assert _bot(monkeypatch, tmp_path, "no Ubuntu package mirror answered\n", before) == (0, []) and len(_told()) == told

@pytest.mark.parametrize("job, asked", [("Look Ahead", 0), ("Pipeline", 1)])
def test_a_day_still_to_come_never_offers_to_take_a_change_out_again(monkeypatch, tmp_path, job, asked):
    """The join with SAFECHANGE 5 (23 Dec 2026): two red months in a row are the calendar's, not a merge's - no "Go back" card for a change that broke nothing."""
    seen = []; monkeypatch.setattr(BLD, "went_bad", lambda *a: seen.append(a))
    runs = json.dumps([{"conclusion": c, "createdAt": f"2027-0{m}-03T03:00:00Z"} for c, m in (("failure", 3), ("failure", 2), ("success", 1))])
    _bot(monkeypatch, tmp_path, "no Ubuntu package mirror answered\n", runs, job); assert len(seen) == asked

def test_the_bot_hears_the_look_and_no_word_in_a_tests_name_silences_it():
    y = _wf("repair.yml"); assert _wf("lookahead.yml")["name"] == "Look Ahead" and "Look Ahead" in y[True]["workflow_run"]["workflows"]
    st = next(s for s in y["jobs"]["repair"]["steps"] if s.get("name") == "Repair with Claude")
    assert st["if"] == "steps.k.outputs.skip != '1' || github.event.workflow_run.name == 'Look Ahead'"      # the skip step reads "quota" in RED

def test_the_look_holds_no_key_and_asks_what_checks_ask():
    t = _text(".github", "workflows", "lookahead.yml"); y = _wf("lookahead.yml"); j = y["jobs"]["ahead"]
    assert "secrets." not in t and y["permissions"] == {"contents": "read"} and list(y["jobs"]) == ["ahead"] and "GH_TOKEN" not in t and "github.token" not in t
    assert y[True]["schedule"] == [{"cron": "40 2 3 * *"}] and set(y[True]) == {"schedule", "workflow_dispatch"}      # never on a push: no change waits for it
    pip = lambda n: next(l.split("          #")[0].strip() for l in _text(".github", "workflows", n).splitlines() if "pip install" in l and "python-docx" in l)
    assert pip("lookahead.yml") == pip("checks.yml")
    files = j["env"]["BITTEN"].split(); assert "tests/test_docs_current.py" in files and all(os.path.isfile(os.path.join(ROOT, f.split("::")[0])) for f in files), files
    for f in files: assert "::" not in f or "\ndef " + f.split("::")[1] + "(" in _text(*f.split("::")[0].split("/")), f      # a test that was renamed is not silently left out
    clock = next(i for i, s in enumerate(j["steps"]) if s.get("uses") == "./.github/actions/clock"); runs = [i for i, s in enumerate(j["steps"]) if "python -m" in str(s.get("run"))]
    assert len(runs) == 2 and min(runs) > clock and not any("curl" in str(s.get("run")) for s in j["steps"][clock:])      # downloads on the true clock, tests on the set one
    act = yaml.safe_load(_text(".github", "actions", "clock", "action.yml")); assert act["runs"]["steps"][0] == {"uses": "./.github/actions/ffmpeg", "with": {"extra": "faketime"}}
