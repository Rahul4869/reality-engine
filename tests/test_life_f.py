"""Scratch only, never merged: the same 30 days of the story road four times in one job - without and with the change of the posting side, with the practice writer as it is and with one that never hands in a refused story again. It "fails" on purpose, so that its tables stand in the log."""
import collections, os, pickle, re, shutil, subprocess, sys, tempfile, time
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _tell(tag, d):
    from tools import livesim_checks as LC, livesim_sheet as O
    w = pickle.load(open(os.path.join(d, "world.pkl"), "rb")); F = O.films(O.load(d)); pub = sorted(f["public"] for f in F if f["public"]); ends = [w["resume"], *pub, w["end"]]
    out = [f"films {len(F)}, made {sum(1 for f in F if f['ready'])}, PUBLIC {len(pub)}, longest time without one {max(b - a for a, b in zip(ends, ends[1:])) / 3600:.0f} h", "JOBS " + O.per(collections.Counter(r["wf"] for r in w["runs"]))]
    out += [f"FILM {f['film']} public {O.clock(f['public'])} | {f['status'][:60]}" for f in F]
    bill, first, month = collections.defaultdict(collections.Counter), {}, collections.Counter()
    for r in O.rows(w, "Cost_Log"):
        if r.get("basis") == "summary": continue
        e = r.get("episode_id") or "-"; x = float(r.get("inr") or 0); bill[e][re.sub(r"\d+", "#", str(r.get("item")))[:26]] += x; first.setdefault(e, r["ts"]); month[(str(r["ts"])[:7], re.sub(r"[\d.].*", "", e) or "-")] += x
    out += ["MONTH " + "; ".join(f"{m} {k} Rs {v:.0f}" for (m, k), v in sorted(month.items()))]
    out += [f"BILL {first[e][5:16]} {e}: Rs {sum(c.values()):.0f} = " + ", ".join(f"{k} {v:.0f}" for k, v in c.most_common(7)) for e, c in sorted(bill.items(), key=lambda x: first[x[0]]) if sum(c.values()) >= 1]
    n = 0
    for m in sorted([*w["mails"], *w["wa"]], key=lambda m: m[0]):
        x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", " ".join(str(y) for y in m[1:]))); k = x.find("Nothing has gone public")
        if k >= 0 and n < 6: n += 1; out.append("ALARM " + O.clock(m[0]) + " " + x[k:k + 600])
    tab = w["tabs"].get("Specials") or [[]]; i = tab[0].index("steps") if "steps" in tab[0] else -1
    out += [f"MENDED {x[1]}: {str(x[i])[str(x[i]).index('remake'):][:160]}" for x in tab[1:] if i >= 0 and len(x) > i and "remake" in str(x[i])]
    out += [f"BREAK {b['at']} x{b['n']} {b['kind']}: {b['what'][:120]} | {str(b['why'])[:90]}" for b in w["breaks"].values() if not b["own"]][:14]
    out += [ln[:150] for ln in open(os.path.join(d, "life.md"), encoding="ascii").read().splitlines() if re.match(r"\| !?2\d{3}-\d\d-\d\d \|", ln)]
    return [f"L4 {tag} | " + str(x).encode("ascii", "replace").decode()[:620] for x in out]

def test_life():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}; d = tempfile.mkdtemp(prefix="life_")
    r = subprocess.run([sys.executable, "tools/livesim.py", "--life", "f", "--days", "30", "--seed", "1", "--keep", d, "--out", os.path.join(d, "life.md")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=4800)
    if r.returncode and not os.path.exists(os.path.join(d, "world.pkl")): pytest.fail("LIFE BROKE " + (r.stdout[-1500:] + r.stderr[-2500:]).replace("\n", "\nL4 "), pytrace=False)
    pytest.fail("\n".join(_tell("f", d)), pytrace=False)
