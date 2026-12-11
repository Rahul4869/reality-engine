"""JOB 10 PART 1 (duet/tools-check): faults found by a stranger's review of branch week-10dec-tools-i (head 91e6706). The first two tests target
THAT branch's code (whatifs/builds.py's money door, governor.build_room_inr): run them on its head, e.g. copy this file into a worktree of 91e6706.
The workflow test reads .github/workflows/claude-build.yml and runs on any tree. Each test FAILS on 91e6706; its docstring says when it passes.
No keys, no network: the dispatch goes to a fake GitHub (as tests/test_tools_i_no_plan.py does)."""
import os, re
import pytest, requests, yaml
from whatifs import core, builds as BLD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows", "claude-build.yml")
SPEC = "Show a small countdown clock in the cold open"


class _Ok:
    status_code = 204; text = ""


@pytest.fixture
def posted(monkeypatch):
    out = []
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/repo")
    monkeypatch.setattr(requests, "post", lambda url, headers=None, json=None, timeout=None: out.append((url, json)) or _Ok())
    core.set_setting("BUILDS_ON", "TRUE")
    return out


def test_duet_tools_i_the_books_count_the_most_a_started_build_may_spend(posted):
    """Finding I-1 (f, likely): a started build is booked at BUILD_EST_USD (USD 1.5 = Rs 148.5, basis 'estimate', builds._book) while Claude Code is
    handed a hard cap of BUILD_MAX_USD (USD 2 = Rs 198, builds._priced) - and its own note says Claude Code 'can pass the cap a little'. Nothing
    ever books the real spend (the action reports none). Every reader of the month (governor.own_spend_inr, remaining_inr, production_room_inr,
    build_room_inr) then sees up to Rs 49.5 a build less than the key really paid: production may spend it, and the month can end that much past
    its cap in real money. Passes when the booked rupees are at least the hard cap handed (e.g. BUILD_EST_USD >= BUILD_MAX_USD, or booking the cap)."""
    assert BLD.request_build(SPEC, "tweak") and len(posted) == 1
    cap_inr = float(posted[0][1]["inputs"]["max_usd"]) * core.S("USD_INR", float)
    core.flush_costs(); booked = sum(float(r["inr"]) for r in core.store().rows("Cost_Log") if r.get("item") == "build_claude")
    assert booked + 0.01 >= cap_inr, f"booked Rs {booked:.2f}, but the build may spend up to Rs {cap_inr:.2f} (max_usd {posted[0][1]['inputs']['max_usd']})"


def test_duet_tools_i_no_settings_note_names_a_claude_plan():
    """Finding I-2 (e, likely, small): item 630 removed the plan words from what the owner reads, but the note of the Settings cell
    CLAUDE_CREDIT_USD_MONTH (his Sheet's Settings tab) still says 'monthly Claude API credit from the owner's Max plan'. The branch's own scan
    (test_no_owner_facing_text_names_a_claude_plan_a_subscription_or_setup_token) only matches 'Claude ... plan', so 'the owner's Max plan'
    passes it. Passes when no Settings note names a Max / Pro / Claude plan or a subscription."""
    bad = {k: n for k, (_v, n) in core.DEFAULTS.items() if re.search(r"\b(max|pro|claude)\s+plan\b|subscription|setup-token", str(n), re.I)}
    assert bad == {}, bad


def test_duet_tools_i_the_claude_step_holds_one_credential_counting_the_jobs_env():
    """Finding I-3 (d, sure; also so on 0d1c6f3): the branch's proof of 'ONE credential in the Claude step' reads only the step's own `env`
    (['ANTHROPIC_KEY']). A step also gets its job's `env`: job `build` sets GH_TOKEN = github.token (contents, pull-requests and issues: write), and
    the job's `id-token: write` puts an OIDC request token in every step. So the step in which Claude Code runs model-written code holds the
    pipeline's pay-per-use key AND a write token. Passes when the step's effective env (job env + step env) holds one credential."""
    wf = yaml.safe_load(open(WF, encoding="utf-8")); job = wf["jobs"]["build"]
    claude = next(s for s in job["steps"] if "claude-code-action" in str(s.get("uses", "")))
    eff = dict(job.get("env") or {}); eff.update(claude.get("env") or {})
    creds = sorted(k for k, v in eff.items() if re.search(r"secrets\.|github\.token", str(v)))
    assert len(creds) == 1, f"the Claude step's environment holds {creds}"
