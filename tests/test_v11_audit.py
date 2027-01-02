"""v11 audit guards: things only a live run would reveal (workflow wiring), now checked on every upload."""
import glob, re
import pytest

def _wf(name): return open(f".github/workflows/{name}", encoding="utf-8").read()

def test_every_workflow_parses():
    yaml = pytest.importorskip("yaml")
    for p in glob.glob(".github/workflows/*.yml"):
        assert isinstance(yaml.safe_load(open(p, encoding="utf-8").read()), dict), p

def test_jobs_that_run_the_pipeline_can_message_the_owner_and_start_jobs():
    for p in glob.glob(".github/workflows/*.yml"):
        t = open(p, encoding="utf-8").read()
        if p.replace("\\", "/").endswith(("/stage.yml", "/kit3d.yml")):      # THE STAGE (26 Dec 2026) and OUR OWN 3D KIT (2 Jan 2027, orders 2033 and 2040: the same machines for the kit's pieces), a pin moved BY DESIGN: it draws, writes to nobody, holds no seller's key; only its last job may start the film's job
            assert "WA_TOKEN" not in t and t.count("GH_MERGE_TOKEN: ${{ secrets.GH_MERGE_TOKEN }}") == 1 and t.index("GH_MERGE_TOKEN:") > t.index("\n  done:"), p
        elif p.replace("\\", "/").endswith("/art_in.yml"):      # THE PAINTED HAND-IN (27 Dec 2026, a pin moved BY DESIGN): started by hand, it takes handed-in pictures into Drive and writes to nobody; it holds no message or merge key
            assert "WA_TOKEN" not in t and "GH_MERGE_TOKEN" not in t, p
        elif "GH_REPO: ${{ github.repository }}" in t:
            assert "WA_TOKEN: ${{ secrets.WA_TOKEN }}" in t, p
            if p.replace("\\", "/").endswith("/research.yml"):      # MEND2 M3 (the desk's ruling, 11 Dec): the job that reads web pages through models holds no merge
                assert "GH_MERGE_TOKEN" not in t and "GH_ACTIONS_TOKEN" not in t and "github.token" not in t, p      # token - MEND2 ruling h2 (a pin moved BY DESIGN): it makes no GitHub call, so it holds no token at all (tests/test_mend2_11dec.py)
            elif p.replace("\\", "/").endswith("/repair.yml"):      # TOOLS PART B TO2 (a pin moved BY DESIGN): the repair job names its repository now; it runs a file a model
                assert "GH_MERGE_TOKEN" not in t and "GH_TOKEN: ${{ github.token }}" in t and "actions: write" in t, p      # wrote (the API repair), so it holds no merge token - it starts claude-build.yml with its own token
            elif p.replace("\\", "/").endswith("/calibrate.yml"):      # STAGE 1 (18 Dec), the film judge's proving run: it sends outside films' addresses to a model, so like research.yml it holds
                assert "GH_MERGE_TOKEN" not in t and "GH_ACTIONS_TOKEN" not in t, p      # no merge token (a pin moved BY DESIGN; tests/test_s1j_workflow.py pins the same)
            else: assert "GH_MERGE_TOKEN: ${{ secrets.GH_MERGE_TOKEN }}" in t, p

def test_tick_may_start_workflows_and_special_accepts_new_kinds():
    assert "actions: write" in _wf("pipeline.yml")
    s = _wf("special.yml"); assert re.search(r"kind:\s*\n(?:\s+\w+:.*\n)*?\s+type:\s*string", s)        # free text: short / casefiles are accepted

def test_watchdog_tick_and_concurrency_present():
    y = _wf("pipeline.yml"); assert "types: [tick]" in y and "group: tick" in y
