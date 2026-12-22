"""JOB 28 J6: calibrate.yml is started by his tap alone, runs while the pipeline is paused, and holds only the keys the run needs."""
import os, yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8"))
ON = WF[True]

def test_calibrate_has_no_schedule():
    assert set(ON) == {"workflow_dispatch"} and "schedule" not in ON and "push" not in ON and "pull_request" not in ON

def test_calibrate_runs_while_paused():
    """The run never asks the tick or the pause switch: its one gate is the money door (extras_allowed), which has no pause test."""
    j = WF["jobs"]["calibrate"]; text = open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8").read()
    assert "cli tick" not in text and "PAUSED" not in text and all(l.strip() in ("if: inputs.mode == 'stills'", "if: inputs.mode != 'stills'", "if: ${{ !startsWith(inputs.mode, 'teacher') }}", "if: ${{ startsWith(inputs.mode, 'teacher') }}", "if: inputs.mode == 'teacher_exam'", "if: inputs.mode == 'teacher_help'") for l in text.splitlines() if "if:" in l)          # MOVED BY JOB 45: the only conditions are the run's own mode (stills runs the stills proof alone); it was no 'if:' at all. MOVED BY TEACHER T6: its two modes are a job of their own (tests/test_teacher_proof_22dec.py)
    src = open(os.path.join(ROOT, "whatifs", "filmjudge.py"), encoding="utf-8").read()
    assert "most = run_bound()" in src and "extras_allowed(most" in src and "PAUSE" not in src.upper().replace("PAUSED", "")
    assert j["timeout-minutes"] == 120 and WF["permissions"] == {"contents": "read"}

def test_calibrate_holds_no_key_it_does_not_need():
    env = WF["jobs"]["calibrate"]["env"]
    for k in ("FAL_KEY", "ANTHROPIC_KEY", "META_PAGE_KEY", "GH_MERGE_TOKEN", "AA_API_KEY"): assert k not in env, k
    assert "GEMINI_KEY" in env and WF["jobs"]["calibrate"]["steps"][-1]["run"].startswith("python -m whatifs.filmjudge calibrate")

def test_calibrate_installs_the_judges_own_list():
    run = " ".join(str(s.get("run", "")) for s in WF["jobs"]["calibrate"]["steps"])
    assert "pip install -q -r tools/judge_requirements.txt" in run

def test_the_runner_gets_the_font_the_text_plant_draws_with():
    """Finding 17: without DejaVu the text plant silently draws a box, not words: the one bounded ffmpeg step installs fonts-dejavu-core (as brief.yml does)."""
    step = [s for s in WF["jobs"]["calibrate"]["steps"] if s.get("uses") == "./.github/actions/ffmpeg"]
    assert len(step) == 1 and "fonts-dejavu-core" in str((step[0].get("with") or {}).get("extra", "")).split(), step

def test_the_jobs_clock_starts_before_anything_else():
    """Finding 14: the job's first step writes its start (JUDGE_T0, seconds) for the judge's clock stop - the ffmpeg step alone may take 30 of the 120 minutes."""
    first = WF["jobs"]["calibrate"]["steps"][0]
    assert first.get("run", "").strip() == 'echo "JUDGE_T0=$(date +%s)" >> "$GITHUB_ENV"', first
