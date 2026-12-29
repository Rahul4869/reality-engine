import json, os, subprocess, sys, glob
k = int(sys.argv[1]); os.makedirs("out", exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
st = json.load(open("oc/rd7pos.json"))
files = sorted(glob.glob("tests/test_*.py"))        # as `ls` gave them in the first run
files = sh("ls tests/test_*.py").stdout.split()
bad, rest = [], []
for i in range(5):
    fs = [f for n, f in enumerate(files, 1) if n % 5 == i]
    ids = [l for l in subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *fs], capture_output=True, text=True).stdout.splitlines() if "::" in l]
    s = st[str(i)]
    bad += [ids[n] for n, c in enumerate(s) if c in "FE" and n < len(ids)]; rest += ids[len(s):]
    print("shard", i, "collected", len(ids), "ran", len(s), flush=True)
open(f"out/bad{k}.txt", "w").write("\n".join(bad))
sh("tar -xzf oc/rd7b.tgz")
def byfile(ids):
    d = {}
    for x in ids: d.setdefault(x.split("::")[0], []).append(x)
    return d
def share(ids):
    m = [[] for _ in range(5)]
    for f, v in sorted(byfile(ids).items(), key=lambda t: -len(t[1])): min(m, key=len).extend(v)
    return m[k]
TOUCHED = sorted(set(glob.glob("tests/test_*paint*.py") + glob.glob("tests/test_*29dec.py")))      # after rd7b is laid: run these whole
def run(ids, name, cwd="."):
    with open(os.path.abspath(f"out/{name}{k}.txt"), "w") as o:
        for f, v in byfile(ids).items():
            if not os.path.exists(os.path.join(cwd, f)): o.write(f"NOFILE {f}\n"); continue
            cmd = [sys.executable, "-u", "-m", "pytest", "-v", "--tb=short", "-rf", "-p", "no:cacheprovider"]
            o.flush(); r = subprocess.run(cmd + v, cwd=cwd, stdout=o, stderr=subprocess.STDOUT)
            if r.returncode == 4: o.flush(); subprocess.run(cmd + [f], cwd=cwd, stdout=o, stderr=subprocess.STDOUT)      # an id that is not there: the whole file
bad = [x for x in bad if x.split("::")[0] not in TOUCHED]; rest = [x for x in rest if x.split("::")[0] not in TOUCHED]
mine = share(bad)
run(mine + TOUCHED[k::5], "again")
os.makedirs("base", exist_ok=True)
sh("git archive 1f006da4d173a6e9a6d95c6148d1459ca8b2791e | tar -x -C base && git -C base init -q && tar -xzf oc/rd7base.tgz -C base")
def fails(): return [l.split()[0] for l in open(f"out/again{k}.txt", errors="replace") if " FAILED" in l and "::" in l.split()[0]]
run(fails(), "base", "base")
run(share(rest), "rest")
print("done", len(bad), len(rest))
