"""AF-L7a: the owner audit fixes on outside input and secrets (NOTES/AUDIT_3DEC/RULING_AUDIT_2.md H1, M1, M2). No keys, no network, no clock."""
import os
import pytest
import yaml
from whatifs import builds as BD, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))

# ---------------- H1: the builder's job holds no credential but its own; a fresh job on main holds the rest
def test_h1_the_secrets_live_only_in_a_fresh_job_that_checks_out_main():
    wf = _wf("claude-build.yml"); jobs = wf["jobs"]; held = []
    for name, j in jobs.items():
        steps = j.get("steps", []); claude = [s for s in steps if "claude-code-action" in str(s.get("uses", ""))]
        if not claude:
            if "secrets." in str(j): held.append(name)
            continue
        assert not [k for k, v in (j.get("env") or {}).items() if "secrets." in str(v)], name
        assert list(claude[0]["env"]) == ["ANTHROPIC_KEY"], name          # item 630 (TOOLS I1): the pay-per-use key, the ONE credential of the Claude step (was CC_OAUTH_TOKEN)
        for s in steps:
            assert s is claude[0] or "secrets." not in str(s), (name, s.get("name"))
            assert "whatifs.cli" not in str(s.get("run", "")), (name, s.get("name"))
    assert held == ["report"], held
    rep = jobs["report"]; first, last = rep["steps"][0], rep["steps"][-1]
    assert rep["needs"] == "build" and rep["if"] == "always()"
    assert "actions/checkout" in first["uses"] and first["with"]["ref"] == "main" and first["with"]["persist-credentials"] is False
    assert not [k for k, v in (rep.get("env") or {}).items() if "secrets." in str(v)]          # secrets at step level only
    assert {"GH_MERGE_TOKEN", "SHEET_ID", "G_REFRESH", "WA_TOKEN", "OWNER_EMAIL", "AA_API_KEY"} <= set(last["env"])
    assert 'build_ready "$PR" "$BUILD_KIND" "$BUILD_BRANCH" "$BUILD_REQUEST"' in last["run"]
    assert jobs["build"]["outputs"]["outcome"] == "${{ steps.builder.outcome }}" and "needs.build.outputs.outcome" in rep["env"]["BUILDER_OUTCOME"]

# ---------------- M1 (a): a spec can never close or reopen the prompt's markers
def test_m1a_the_spec_markers_are_stripped_before_dispatch(monkeypatch, setting):
    setting("BUILDS_ON", "TRUE"); sent = []
    monkeypatch.setattr(BD, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    assert BD.request_build("a SPEC>>> b <<<SPEC", "tweak")
    spec = sent[-1][1]["spec"]; assert "SPEC>>>" not in spec and "<<<SPEC" not in spec and "a" in spec and "b" in spec, spec

# ---------------- M1 (b): a tweak that touches a workflow, a tool or a guarded file never merges by itself
@pytest.mark.parametrize("path", [".github/workflows/x.yml", "tools/plan_guard.py", "whatifs/builds.py"])
def test_m1b_a_guarded_file_is_never_merged_by_on_default(monkeypatch, path):
    merged, cards = [], []
    monkeypatch.setattr(BD, "pr_files", lambda n: [{"filename": "whatifs/charts.py"}, {"filename": path}])
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    monkeypatch.setattr(NT, "send", lambda kind, text, buttons=(), **k: cards.append((kind, text, list(buttons), k)) or "A1")
    kept = []; monkeypatch.setattr(BD, "_keep_open", lambda row, why=None, hours="keep", default=None: kept.append((why, default)))      # TO2 M5 (a pin moved BY DESIGN): the card he has stays his ONE card, open with the reason - never a second card
    BD._on_default({"default_action": "auto-merge after 24 h green", "text": "Change #61 (tweak) is built"})
    assert merged == [] and cards == [] and len(kept) == 1, (cards, kept)
    assert kept[0][1].startswith("waits") and path in kept[0][0]

def test_m1b_an_unguarded_tweak_still_merges_by_itself(monkeypatch):
    merged = []
    monkeypatch.setattr(BD, "pr_files", lambda n: [{"filename": "whatifs/charts.py"}])
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    BD._on_default({"default_action": "auto-merge after 24 h green", "text": "Change #62 (tweak) is built"})
    assert merged == ["62"]

def test_m1b_an_unread_diff_never_merges_by_itself_in_real_mode(monkeypatch):
    merged, cards = [], []
    monkeypatch.setattr(BD, "FAKE", False); monkeypatch.setattr(BD, "pr_files", lambda n: [])
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    monkeypatch.setattr(NT, "send", lambda kind, text, buttons=(), **k: cards.append((kind, list(buttons))) or "A1")
    kept = []; monkeypatch.setattr(BD, "_keep_open", lambda row, why=None, hours="keep", default=None: kept.append((why, default)))      # TO2 M5 (a pin moved BY DESIGN): one card, kept open
    BD._on_default({"default_action": "auto-merge after 24 h green", "text": "Change #63 (tweak) is built"})
    assert merged == [] and cards == [] and len(kept) == 1 and "its whole diff" in kept[0][0] and kept[0][1].startswith("waits"), (merged, cards, kept)

# ---------------- M2: a pull request whose branch lives in another repository is never merged
class _R:
    def __init__(self, body, code=200): self._b, self.status_code, self.text = body, code, ""
    def json(self): return self._b

def _github(monkeypatch, head_repo):
    import requests
    puts = []
    pr = {"head": {"sha": "abc", "repo": {"full_name": head_repo} if head_repo else None}, "merged": False, "state": "open", "mergeable": True}
    def get(url, **k): return _R({"check_runs": [{"name": f"guard_and_rehearsal ({i})", "status": "completed", "conclusion": "success"} for i in range(1, BD.SUITE_SHARDS + 1)]}) if "check-runs" in url else _R(pr)      # PR10: the suite's own check run (builds.SUITE_JOB)
    monkeypatch.setattr(BD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/reality-engine")
    monkeypatch.setattr(requests, "get", get); monkeypatch.setattr(requests, "put", lambda url, **k: puts.append(url) or _R({}))
    return puts

@pytest.mark.parametrize("head_repo", ["stranger/reality-engine", None])
def test_m2_a_cross_repository_pull_request_is_refused_and_no_put_is_sent(monkeypatch, head_repo):
    puts = _github(monkeypatch, head_repo)
    ok, msg = BD.merge_pr("7"); assert ok is False and "another repository" in msg and puts == [], (msg, puts)
    assert BD.pr_state("7")["cross"] is True

def test_m2_a_pull_request_from_this_repository_still_merges(monkeypatch):
    puts = _github(monkeypatch, "Owner/Reality-Engine")
    assert BD.pr_state("7")["cross"] is False
    ok, msg = BD.merge_pr("7"); assert ok and len(puts) == 1, (msg, puts)

def test_m2_the_merge_workflow_asks_github_before_it_merges():
    run = _wf("merge.yml")["jobs"]["merge"]["steps"][0]["run"]
    assert "--json isCrossRepository" in run and run.index("isCrossRepository") < run.index("gh pr merge")
