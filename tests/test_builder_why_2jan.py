"""The repair says why it stopped (2 Jan 2027): run 53189576066's builder came back after 357 ms with an error whose words the action hides. No keys, no network."""
import json, os, re, subprocess, sys

import yaml

from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "claude-build.yml"), encoding="utf-8"))
STEPS = WF["jobs"]["build"]["steps"]; WHY = next(s for s in STEPS if s.get("id") == "why")


def _say(tmp_path, rows):
    src = tmp_path / "said.json"; out = tmp_path / "out"; out.write_text("")
    if rows is not None: src.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    code = re.search(r"<<'PY'\n(.*?)\nPY\b", WHY["run"], re.S)[1]
    r = subprocess.run([sys.executable, "-I", "-c", code], env={**os.environ, "SAID_IN": str(src), "GITHUB_OUTPUT": str(out)}, cwd=str(tmp_path), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return out.read_text(), r.stdout


def test_the_last_results_words_come_out_short_and_nothing_else_of_the_file(tmp_path):
    key = "sk-" + "ant-api03-" + "x" * 40
    rows = [{"type": "system", "text": "PROMPT"}, {"type": "assistant", "message": "SECRET TALK"}, {"type": "result", "subtype": "success", "is_error": True, "result": f"API Error: 400 thinking.type is refused\nwhy=x ::error:: {key} someone@example.com " + "word " * 200}]
    out, log = _say(tmp_path, rows)
    assert out.startswith("why=API Error: 400 thinking.type is refused") and out.count("\n") == 1 and len(out) <= len("why=") + 300 + 1
    assert not any(x in out + log for x in ("PROMPT", "SECRET", "api03", "someone@", "\n::")) and "::error" not in log


def test_a_missing_or_broken_file_is_said_and_stops_nothing(tmp_path):
    assert "could not be read" in _say(tmp_path, None)[0] and "could not be read" in _say(tmp_path, "{")[0] and "could not be read" in _say(tmp_path, [])[0]
    assert _say(tmp_path, [{"type": "result", "subtype": "error_max_turns", "is_error": True}])[0] == "why=no words, only: error_max_turns\n"


def test_the_step_runs_only_after_a_failure_and_none_of_the_builders_code():
    at = [s.get("id") for s in STEPS]; assert at.index("why") == at.index("builder") + 1
    assert "steps.builder.outcome == 'failure'" in WHY["if"] and WHY["continue-on-error"] is True and WHY["working-directory"] == "/" and "/usr/bin/python3 -I" in WHY["run"]
    assert "secrets." not in str(WHY) and "whatifs" not in WHY["run"] and "${{" not in WHY["run"]
    rep = WF["jobs"]["report"]; assert WF["jobs"]["build"]["outputs"]["why"] == "${{ steps.why.outputs.why }}" and rep["env"]["BUILDER_WHY"] == "${{ needs.build.outputs.why }}"
    assert '${BUILDER_WHY:+. It said: $BUILDER_WHY}" ||' in rep["steps"][-1]["run"]


def test_his_line_carries_it_scrubbed(monkeypatch):
    from tools import repair as RP
    from whatifs import notify as NT
    monkeypatch.setenv("ANTHROPIC_KEY", "a-long-secret-value"); monkeypatch.setenv("RUN_ID", "77"); said = []; monkeypatch.setattr(NT, "mail", lambda kind, title, body, **k: said.append(body))
    RP.main_failed("the builder ended without a change to offer. It said: <b>API Error: 400</b> a-long-secret-value")
    assert len(said) == 1 and "API Error: 400" in said[0] and "<b>" not in said[0] and "a-long-secret" not in said[0]
    assert core.scrub("a-long-secret-value") == "***"
