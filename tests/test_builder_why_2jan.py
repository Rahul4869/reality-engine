"""The repair says why it stopped (2 Jan 2027): run 53189576066's builder came back after 357 ms with an error whose words the action hides. No keys, no network."""
import json, os, re, subprocess, sys

import yaml

from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "claude-build.yml"), encoding="utf-8"))
STEPS = WF["jobs"]["build"]["steps"]; WHY = next(s for s in STEPS if s.get("id") == "why")


def _say(tmp_path, rows, ended="failure"):
    src = tmp_path / "said.json"; out = tmp_path / "out"; out.write_text("")
    if rows is not None: src.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    code = re.search(r"<<'PY'\n(.*?)\nPY\b", WHY["run"], re.S)[1]
    r = subprocess.run([sys.executable, "-I", "-c", code], env={**os.environ, "SAID_IN": str(src), "ENDED": ended, "GITHUB_OUTPUT": str(out)}, cwd=str(tmp_path), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return out.read_text().split("\n", 1)[1], r.stdout      # its first line is the price


def _usd(tmp_path, row, ended="failure"):
    (tmp_path / "a").mkdir(exist_ok=True); _say(tmp_path, [dict({"type": "result", "subtype": "success"}, **row)], ended); return (tmp_path / "out").read_text()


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
    assert "steps.builder.outcome == 'failure'" in WHY["if"] and "steps.builder.outcome == 'success'" in WHY["if"] and WHY["continue-on-error"] is True and WHY["working-directory"] == "/" and "/usr/bin/python3 -I" in WHY["run"]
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


# ------------------------------------------------------------------ what the build cost (Rs 178.05 stood on the books for a build of 0 dollars)
def test_the_step_tells_the_price_of_the_last_result_and_no_words_after_a_success(tmp_path):
    assert _usd(tmp_path, {"total_cost_usd": 0, "result": "x"}) == "usd=0.0\nwhy=x\n"
    assert _usd(tmp_path, {"total_cost_usd": 1.25, "result": "done"}, "success") == "usd=1.25\n"
    for bad in ({}, {"total_cost_usd": -1}, {"total_cost_usd": "1\nwhy=z"}, {"total_cost_usd": True}, {"total_cost_usd": None}): assert _usd(tmp_path, bad, "success") == "usd=\n", bad


def _started(monkeypatch, setting):
    from whatifs import builds as BLD
    setting("BUILDS_ON", "TRUE"); sent = []; real = BLD._priced
    monkeypatch.setattr(BLD, "_priced", lambda inputs: (lambda go: (sent.append(go[0]), go)[1])(real(inputs)))
    assert BLD.request_build("make the title shorter", "tweak"); return BLD, sent[0]["bill"]


def _row(bill):
    rows = [r for r in core.store().rows("Cost_Log") if r.get("item") == "build_claude"]; assert len(rows) == 1 and rows[0]["cid"] == bill      # never a second row
    return rows[0]


def test_a_build_that_cost_nothing_gives_all_of_it_back_once(monkeypatch, setting):
    from whatifs import governor as G
    BLD, bill = _started(monkeypatch, setting); held = float(_row(bill)["inr"]); assert held > 0 and _row(bill)["basis"] == "estimate"; core.refresh_spend(); before = core.month_spend()
    assert "settled at USD 0.00" in BLD.build_paid(bill, "0.0", "1"); r = _row(bill)
    assert float(r["inr"]) == 0 and float(r["usd"]) == 0 and r["basis"] == BLD.PAID and G.builds_spent_inr() == 0 and abs(before - core.month_spend() - held) < 0.01
    core.refresh_spend(); assert abs(before - core.month_spend() - held) < 0.01      # the next job reads the same
    assert "already" in BLD.build_paid(bill, "1.5", "1") and float(_row(bill)["inr"]) == 0      # once a run


def test_a_build_takes_its_true_price_and_a_second_attempt_is_added(monkeypatch, setting):
    BLD, bill = _started(monkeypatch, setting); BLD.build_paid(bill, "0.4", "1"); assert abs(float(_row(bill)["usd"]) - 0.4) < 1e-6
    BLD.build_paid(bill, "0.25", "2"); BLD.build_paid(bill, "0.25", "2"); assert abs(float(_row(bill)["usd"]) - 0.65) < 1e-6


def test_no_number_that_can_be_read_leaves_the_estimate(monkeypatch, setting):
    BLD, bill = _started(monkeypatch, setting); was = dict(_row(bill))
    for usd in ("", "nan", "inf", "-1", "a lot", "5000"): assert "estimate stays" in BLD.build_paid(bill, usd, "1")
    assert "nothing is changed" in BLD.build_paid("0" * 16, "0", "1") and "estimate stays" in BLD.build_paid("", "0", "1")
    assert dict(_row(bill)) == was


def test_the_run_hands_the_bill_to_the_fresh_job_and_no_waiting_build_keeps_an_old_one(monkeypatch, setting):
    from whatifs import builds as BLD
    on = WF[True]["workflow_dispatch"]["inputs"]; rep = WF["jobs"]["report"]; run = rep["steps"][-1]["run"]; out = WF["jobs"]["build"]["outputs"]
    assert on["bill"]["required"] is False and on["bill"]["default"] == "" and rep["env"]["BUILD_BILL"] == "${{ inputs.bill }}"
    assert out["usd"] == "${{ steps.why.outputs.usd }}" and rep["env"]["BUILDER_USD"] == "${{ needs.build.outputs.usd }}" and rep["env"]["BUILDER_ATTEMPT"] == "${{ needs.build.outputs.attempt }}"
    assert run.index('build_paid "$BUILD_BILL" "$BUILDER_USD" "$BUILDER_ATTEMPT"') < run.index("no pull request was opened")      # before every road that ends the step
    BLD.wait({"spec": "x", "kind": "tweak", "request": "", "bill": "a" * 16, "model": "sonnet", "max_usd": "2"}, 100.0)
    assert not {"bill", "model", "max_usd"} & set(BLD.waiting()[-1]["inputs"])
