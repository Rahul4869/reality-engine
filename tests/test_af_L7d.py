"""AF-L7d (N/AUDIT_3DEC/RULING_AUDIT_2.md M4, the H1 pattern): GitHub's Checks run a pull request's own code (pytest, the rehearsal). That job
must hold no secret: the change-ready mail, which needs the Sheet, Google, WhatsApp and merge keys, runs in a second job that waits for the checks,
keeps their `if`, and checks out main's code (not the pull request's) without leaving the workflow token on disk. The workflow token reads only.
A workflow cannot run here; its parsed text is what GitHub runs, so the parsed file is asserted (yaml.safe_load, as tests/test_v89.py does)."""
import copy, os
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIL_IF = "${{ !cancelled() && !failure() && github.event_name == 'pull_request' && (needs.guard_and_rehearsal.result == 'success' || needs.bitten.result == 'success') }}"      # M11: after the road that ran


def _load():
    return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8"))


def _holds_secrets(env): return "secrets." in str(env or {})


def _problems(wf):
    """Every way the file lets a pull request's code run beside a secret, or lets the mail run from the pull request's tree; [] = safe."""
    bad = []
    if wf.get("permissions") != {"contents": "read"}: bad.append(f"top-level permissions {wf.get('permissions')!r}, not contents: read")
    jobs = wf["jobs"]
    for name, job in jobs.items():
        steps = job.get("steps", [])
        runs_tests = any("pytest" in str(s.get("run", "")) for s in steps)
        secret = _holds_secrets(job.get("env")) or any(_holds_secrets(s.get("env")) for s in steps)
        if runs_tests and secret: bad.append(f"job {name} runs pytest and holds secrets.")
        for s in steps:
            if str(s.get("uses", "")).startswith("actions/checkout") and (s.get("with") or {}).get("persist-credentials") is not False:
                bad.append(f"job {name}: a checkout keeps the workflow token on disk")
        if not secret: continue
        needs = job.get("needs"); needs = [needs] if isinstance(needs, str) else list(needs or [])
        if "guard_and_rehearsal" not in needs: bad.append(f"job {name} holds secrets but does not wait for guard_and_rehearsal")
        if job.get("if") != MAIL_IF: bad.append(f"job {name} holds secrets under if {job.get('if')!r}")
        first = steps[0] if steps else {}
        if not str(first.get("uses", "")).startswith("actions/checkout") or (first.get("with") or {}).get("ref") != "main":
            bad.append(f"job {name} holds secrets but its first step is not a checkout of ref: main")
    return bad


def test_no_job_that_runs_the_pull_requests_tests_holds_a_secret_and_the_mail_runs_from_main():
    wf = _load()
    assert _problems(wf) == []
    mail = [n for n, j in wf["jobs"].items() if any("prready" in str(s.get("run", "")) for s in j.get("steps", []))]
    assert len(mail) == 1 and mail[0] != "guard_and_rehearsal", mail
    job = wf["jobs"][mail[0]]; last = job["steps"][-1]
    assert last["run"] == "python -m whatifs.cli prready || true" and last["env"]["GH_MERGE_TOKEN"] == "${{ secrets.GH_MERGE_TOKEN }}"
    assert last["env"]["PR_NUMBER"] == "${{ github.event.pull_request.number }}" and not any("pytest" in str(s.get("run", "")) for s in job["steps"])
    guard = wf["jobs"]["guard_and_rehearsal"]["steps"]
    assert any("pytest tests" in str(s.get("run", "")) for s in guard) and any("cli rehearsal" in str(s.get("run", "")) for s in guard)


def test_the_check_catches_a_secret_back_on_the_test_job_and_a_mail_from_the_pull_requests_tree():
    """The other way round, on copies of the real file: each fault the ruling names is seen."""
    wf = _load()
    a = copy.deepcopy(wf); step = next(s for s in a["jobs"]["guard_and_rehearsal"]["steps"] if "pytest tests" in str(s.get("run", "")))
    step.setdefault("env", {})["GH_MERGE_TOKEN"] = "${{ secrets.GH_MERGE_TOKEN }}"
    assert any("runs pytest and holds secrets." in p for p in _problems(a))
    mail = next(n for n, j in wf["jobs"].items() if n != "guard_and_rehearsal" and any("prready" in str(s.get("run", "")) for s in j["steps"]))
    b = copy.deepcopy(wf); b["jobs"][mail]["steps"][0]["with"].pop("ref")
    assert any("not a checkout of ref: main" in p for p in _problems(b))
    c = copy.deepcopy(wf); c["jobs"][mail].pop("needs")
    assert any("does not wait for guard_and_rehearsal" in p for p in _problems(c))
    d = copy.deepcopy(wf); d.pop("permissions")
    assert any("top-level permissions" in p for p in _problems(d))
