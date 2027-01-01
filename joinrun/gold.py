"""The machine named alone: the same four films on update 2's code and on this one. Which of them get the same orders, and where the papers differ."""
import json, os, re, subprocess, sys
BASE, D, T = "025bed9d8ac7bbe3e3745b6bb59610eafb25fcf4", "/tmp/base", "tests/test_movers_1jan.py"; K = "named_alone"
sh = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, **k)
sh("git", "fetch", "-q", "--depth", "1", "https://github.com/" + os.environ["GITHUB_REPOSITORY"], BASE); r = sh("git", "worktree", "add", "-f", "--detach", D, "FETCH_HEAD"); print("base", r.returncode, r.stderr[-200:])
open(f"{D}/{T}", "w", newline="\n").write(open(T, encoding="utf-8").read())
out = os.path.abspath("out")
for name, d in (("base", D), ("new", ".")): r = sh(sys.executable, "-m", "pytest", T, "-k", K, "-q", "--tb=line", "-p", "no:cacheprovider", cwd=d, env=dict(os.environ, GOLD_OUT=f"{out}/gold_{name}.txt")); print(name, r.stdout[-400:])
a, b = ([json.loads(x) for x in open(f"{out}/gold_{n}.txt", encoding="utf-8").read().split("\n")] for n in ("base", "new")); ha, hb = (json.load(open(f"{out}/gold_{n}.txt.hash")) for n in ("base", "new"))
def walk(x, y, at=""):
    if type(x) is not type(y): yield at, x, y
    elif isinstance(x, dict):
        for k in sorted(set(x) | set(y)):
            if k not in x or k not in y: yield f"{at}/{k}", x.get(k, "-"), y.get(k, "-")
            else: yield from walk(x[k], y[k], f"{at}/{k}")
    elif isinstance(x, list):
        if len(x) != len(y): yield at + " length", len(x), len(y)
        for n, (p, q) in enumerate(zip(x, y)): yield from walk(p, q, f"{at}[{n}]")
    elif x != y: yield at, x, y
for n, (x, y) in enumerate(zip(a, b)):
    print(f"FILM {n + 1}: {'the same letter for letter' if ha[n] == hb[n] else 'NOT the same'}; orders the same: {x[:-4] == y[:-4]}; made the same: {x[-4] == y[-4]}; bought the same: {x[-3] == y[-3]}")
    for z, (at, p, q) in enumerate(walk(x, y)):
        if z < 40 and "deed" not in at: print("   ", at, "|", str(p)[:150], "->", str(q)[:150])
print("BASE", ha); print("NEW ", hb)
t = open(T, encoding="utf-8").read(); open(T, "w", encoding="utf-8", newline="\n").write(re.sub(r"(?m)^BEFORE = \[[^\]]*\]", "BEFORE = " + repr(ha), t))
