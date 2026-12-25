"""24 Dec 2026: the first story film after a Merge stopped at once on his real Sheet, for every simulated life had begun with a Setup of the newest code. Here the Merge itself is lived: the Sheet an older version
left, then the new code's first job, his private trial film, while the channel is paused. Linux, in GitHub's strict run or with LIVESIM_SHORT=1."""
import json, os, pathlib, pickle, shutil, subprocess, sys, tempfile
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YOUNG = ("Stories", "Free_Motion", "Search_Terms", "Orders_Out")      # tabs the Sheet of before the story road has not got

def _live(d, *more):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, os.path.join("tools", "livesim.py"), "--life", "g", "--days", "1", "--start", "2026-12-24", "--keep", str(d), *more], cwd=ROOT, env=env, capture_output=True, text=True, timeout=900); assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    with open(d / "world.pkl", "rb") as f: return pickle.load(f)

def test_the_first_job_after_a_merge_is_his_trial_film_and_it_is_made():
    if "1" not in (os.environ.get("LIVESIM_SHORT"), os.environ.get("WI_NO_SKIPS")) or not hasattr(os, "fork") or not shutil.which("ffmpeg"): pytest.skip("a film of the simulated life: Linux, ffmpeg and the strict run")
    a, b = (pathlib.Path(tempfile.mkdtemp(prefix="merge_day_")) for _ in "ab"); w = _live(a, "--by-hand", "learn")
    for t in YOUNG: w["tabs"].pop(t, None); w["cols"].pop(t, None)
    s = w["tabs"]["Specials"]; assert "slate" in s[0]; n = s[0].index("slate"); w["tabs"]["Specials"] = [r[:n] for r in s]
    for r in w["tabs"]["Settings"][1:]:
        if r[0] == "CELLS_AT": r[1] = "the version before|1|tick"
    with open(a / "world.pkl", "wb") as f: pickle.dump(w, f)
    w = _live(b, "--after", str(a), "--by-hand", "trial"); rows = lambda t: [dict(zip(w["tabs"][t][0], r)) for r in w["tabs"][t][1:]]
    film = [r for r in rows("Specials") if r["kind"] == "short"]; assert len(film) == 1 and film[0]["made"] and "the pipeline never posts it" in film[0]["status"] and film[0]["slate"].startswith("story:"), json.dumps(film)
    assert [r["short_id"] for r in rows("Stories") if r["kind"] == "story"] == [film[0]["id"]] and not [v for v in w["videos"].values() if v.get("public_at")]
    assert next(r["value"] for r in rows("Settings") if r["key"] == "PAUSED") == "TRUE" and not [x for x in w["breaks"].values() if x["kind"] in ("job", "money", "judge", "double") and not x["own"]], w["breaks"]
