"""PATCH2 T5 - the product AS IT SHIPS, inside the ordinary suite: one whole fake production under the shipped switch set, run by the sweep's own child
(tools/sweep.py --one) in a fresh process, so none of the older cells tests/conftest.py sets reaches it. Not the shipped value, by the sweep's own
choice: CREATIVE_REVIEW_FIRST_N, V11_FLIPS_DONE, DEEP_TRIAL_ON, SHORT_LOCALIZE_HOLDOUT (sweep.py TEST_SETTINGS) and HD_GATE_ON. Fake mode, no keys."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def one(tmp_path, ep, *flags):
    """(exit code, the RESULT of tools/sweep.py --one for this id)."""
    env = dict(os.environ, WI_FAKE="1", WI_SMALL="1", PYTHONUTF8="1")
    for k in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "WI_WORK"): env.pop(k, None)
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sweep.py"), "--one", ep, "--work", str(tmp_path / "w"), "--repo", ROOT, *flags],
                       cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2400)      # THE ONE PR: was 840 s - a whole fake production; a slow or busy runner took it past 14 min (the shard's own limit is 350 min)
    line = next((x for x in reversed(p.stdout.splitlines()) if x.startswith("RESULT ")), None)
    assert line, (p.returncode, p.stdout[-600:], p.stderr[-600:])
    return p.returncode, json.loads(line[7:])

def test_one_long_video_is_made_whole_with_the_organisation_off(tmp_path):
    rc, res = one(tmp_path, "EP209901010900", "--org", "off")
    assert rc == 0 and res["outcome"] == "ok" and res["mode"] == "produce" and res["org"] is False, res
    assert res.get("ladder") == "climbed", res
