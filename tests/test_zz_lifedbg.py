import glob, os, pickle, subprocess, sys, tempfile, pathlib
def test_dbg():
    d = pathlib.Path(tempfile.mkdtemp()); env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, os.path.join("tools", "livesim.py"), "--life", "s", "--keep", str(d), "--out", str(d / "life.md")], env=env, capture_output=True, text=True, timeout=900)
    print("RC", r.returncode); print((d / "life.md").read_text()[:9000])
    w = pickle.load(open(d / "world.pkl", "rb"))
    for b in w["breaks"].values(): print("BREAK", b["kind"], b["own"], b["day"], b.get("what"), str(b.get("why"))[:300], b.get("log"))
    for f in sorted(glob.glob(str(d / "**" / "*special*.log"), recursive=True)):
        s = open(f, encoding="utf-8", errors="replace").read()
        if "2027-01-02" in os.path.basename(f) or "Traceback" in s: print("LOG", os.path.basename(f)); print(s[-3500:])
    assert False
