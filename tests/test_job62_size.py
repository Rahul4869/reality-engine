"""JOB 62 part 7, SIZE: every paid job writes its highest memory at its end; one whole story film with stand-ins on a machine held to 7 GB and 2 processors gives the number and the
minutes by step (tools/filmsize.py, measured 24 Dec 2026, below); the time limits of the film job and of a repair from it are held against twice what was measured. No key, no network."""
import os, sys
import pytest
import yaml
from whatifs import cli, shorts2 as SH, storyrun as STR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEASURED = {"minutes": 5.2, "peak_mb": 1202, "by_step": {"voice": 0.0, "plan": 0.0, "pictures and clips": 4.05, "film": 0.74, "its checks": 0.41}}      # see DUET/REPORT_JOB_62.md: 2 processors, 7 GB
def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))

def test_every_paid_job_writes_its_highest_memory_at_its_end(monkeypatch, capsys, tmp_path):
    said = []; summary = tmp_path / "summary.md"; monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    from whatifs import core
    monkeypatch.setattr(sys, "argv", ["cli", "remix", "not-a-film"]); cli.main(); said = [r["message"] for r in core._logbuf] + [r.get("message", "") for r in core.store().rows("Run_Log")]
    line = next(m for m in said if m.startswith("highest memory of this remix job")); assert " MB in Python" in line and line in summary.read_text() and "highest memory" not in capsys.readouterr().out      # stdout stays the job's
    assert set(cli.PAID_JOBS) >= {"produce", "special", "preprod", "fixheld"}

def test_a_job_that_pays_nothing_writes_none(monkeypatch):
    said = []; monkeypatch.setattr(cli, "log", lambda m, *a, **k: said.append(m)); monkeypatch.setattr(sys, "argv", ["cli", "models", "--x"])
    try: cli.main()
    except BaseException: pass
    assert not any(str(m).startswith("highest memory") for m in said)

def test_the_film_jobs_limit_holds_twice_the_measured_film_and_the_live_waits_it_needs():
    job = _wf("special.yml")["jobs"]["special"]; assert job["timeout-minutes"] == SH.SHORT_JOB_MIN
    assert SH.SHORT_JOB_MIN >= 2 * MEASURED["minutes"] and SH.SHORT_JOB_MIN >= STR.MAKE_MIN + 2 * MEASURED["minutes"]      # a limit of twice the stand-in film alone would stop every real film before its pictures (MAKE_MIN)

def test_a_repair_from_it_has_room_for_twice_the_measured_film():
    assert _wf("repair.yml")["jobs"]["repair"]["timeout-minutes"] >= 2 * MEASURED["minutes"]

def test_one_whole_film_with_stand_ins_fits_in_7_gb():
    if os.environ.get("FILMSIZE") != "1": pytest.skip("the whole film takes minutes: FILMSIZE=1 runs it (taskset -c 0,1)")
    from tools import filmsize as FS
    got = FS.main([]); assert max(got["peak_mb"].values()) < 7 * 1024 and got["minutes"] < SH.SHORT_JOB_MIN / 2
