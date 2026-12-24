"""Scratch only, never merged: one life of the story road, 30 days, read for the films that went public. It "fails" on purpose, so that its table stands in the log."""
import collections, os, pickle, subprocess, sys, tempfile
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

@pytest.mark.parametrize("seed", os.environ.get("LIFE_SEEDS", "1").split(","))
def test_life(seed):
    d = tempfile.mkdtemp(prefix="life_"); env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, "tools/livesim.py", "--life", "g", "--days", os.environ.get("LIFE_DAYS", "22"), "--seed", seed, "--keep", d, "--out", os.path.join(d, "life.md")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=4200)
    if r.returncode: pytest.fail("LIFE BROKE " + (r.stdout[-1500:] + r.stderr[-2500:]).replace("\n", "\nL4 "), pytrace=False)
    w = pickle.load(open(os.path.join(d, "world.pkl"), "rb"))
    from tools import livesim_sheet as O
    F = O.films(O.load(d)); pub = sorted(f["public"] for f in F if f["public"]); ends = [w["resume"], *pub, w["end"]]
    out = [f"seed {seed}: films {len(F)}, made {sum(1 for f in F if f['ready'])}, PUBLIC {len(pub)}, longest time without one {max(b - a for a, b in zip(ends, ends[1:])) / 3600:.0f} h"]
    for f in F: out.append(f"{f['film']} {f['kind']} made {O.clock(f['ready'])} public {O.clock(f['public'])} | {f['status'][:110]}")
    tab = w["tabs"].get("Specials") or [[]]; i = tab[0].index("steps") if "steps" in tab[0] else -1; j = tab[0].index("id")
    for x in tab[1:]:
        if i >= 0 and len(x) > i and "remake" in str(x[i]): s = str(x[i]); k = s.index("remake"); out.append(f"MENDED {x[j]}: {s[k:k + 200]}")
    out += [ln for ln in open(os.path.join(d, "life.md"), encoding="ascii").read().splitlines()[:7]]
    out += [f"BREAK {b['at']} x{b['n']} {b['kind']}: {b['what'][:120]} | {str(b['why'])[:90]}" for b in w["breaks"].values() if not b["own"]][:30]
    from tools import livesim_checks as LC
    import re
    for m in list(w["mails"]) + list(w["wa"]):
        x = re.sub(r"<[^>]+>", " ", " ".join(str(y) for y in m)); x = re.sub(r"\s+", " ", x)
        if LC.SILENCE.search(x): k = LC.SILENCE.search(x).start(); out.append("ALARM " + O.clock(m[0]) + " " + x[max(0, k - 120):k + 700]) if len([o for o in out if o.startswith("ALARM")]) < 4 else None
    said = [str(m)[:260] for m in list(w["mails"]) + list(w["wa"]) if "next try is on" in str(m)]; out += [f"SAID {len(said)}: {said[0]}"] if said else ["SAID nothing of a next try"]
    pytest.fail("\n".join("L4 " + str(x).encode("ascii", "replace").decode()[:900] for x in out), pytrace=False)
