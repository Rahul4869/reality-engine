"""Throwaway (branch try/ only): his Sheet as an older main left it, then main's trial film on it. Prints what became of it."""
import json, os, pathlib, pickle, re, subprocess, sys
OLD, NEW = sys.argv[1], sys.argv[2]; here = pathlib.Path(__file__).resolve().parent
def live(d, *more):
    d = os.path.abspath(d)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, "tools/livesim.py", "--life", "g", "--days", "1", "--start", "2026-12-24", "--keep", d, *more], env=env, capture_output=True, text=True); print(f"===== {d} {' '.join(more)}: code {r.returncode}"); print((r.stdout[-3500:] + r.stderr[-1500:]))
    if r.returncode: sys.exit(1)
    return pickle.load(open(d + "/world.pkl", "rb"))
def reds(d):
    for p in sorted(pathlib.Path(d).rglob("*.log")):
        x = p.read_text(errors="replace")
        if "Traceback" in x or "Error" in x[-600:]: print("-- RED", p.name, "\n", x[-1800:]); return
w = live("L0", "--ref", NEW, "--by-hand", "learn"); reds("L0"); S = w["tabs"]; print("tabs after Setup:", len(S))
if not S: sys.exit(1)
for t_ in ("Stories", "Free_Motion", "Search_Terms", "Orders_Out"): S.pop(t_, None); w["cols"].pop(t_, None)
def add(tab, d): h = S[tab][0]; S[tab].append([str(d.get(c, "")) for c in h])
for r in json.load(open(here / "trial_specials.json")): add("Specials", r)
h = S["Cost_Log"][0]; print("Cost_Log", h); have = sum(float(r[h.index("inr")] or 0) for r in S["Cost_Log"][1:] if "inr" in h)
add("Cost_Log", {h[0]: "2026-12-22T18:00:00Z", h[1]: "SH202612221810", h[2]: "shot", h[3]: "fal", h[4]: "1", "inr": f"{2679 - have:.2f}", h[-1]: "the month before"})
for r in S["Settings"][1:]:
    if r[0] == "CELLS_AT": r[1] = "the version before|1|tick"
pickle.dump(w, open("L0/world.pkl", "wb"))
for name, ref, jobs in (("L1", NEW, "trial"), ("L2", NEW, "learn,trial")):
    w = live(name, "--ref", ref, "--after", os.path.abspath("L0"), "--by-hand", jobs, "--cell", "@" + str(here / "trial_cells.json")); T = w["tabs"]; rows = lambda t: [dict(zip(T[t][0], r)) for r in (T.get(t) or [[]])[1:]]
    print("breaks:", *[(b["kind"], b["what"][:300], b["n"], b["log"], "own" if b["own"] else "") for b in w["breaks"].values()], sep="\n   ")
    for r in rows("Specials")[5:]: print("FILM", {k: str(v)[:400] for k, v in r.items() if v and k in ("ts", "id", "title", "status", "made", "sec", "slate", "file", "cover", "checks", "outcome", "turns")})
    for r in rows("Stories"): print("STORY", {k: str(v)[:260] for k, v in r.items() if v})
    paid = {}; days = [r for r in rows("Cost_Log") if r[T["Cost_Log"][0][0]] >= "2026-12-24"]
    for r in days: k = f"{r.get('stage')} {r.get('provider')}"; paid[k] = round(paid.get(k, 0) + float(r.get("inr") or 0), 2)
    print("BILL", round(sum(paid.values()), 2), json.dumps(paid)); print("the world billed", round(sum(b["usd"] for b in w["bill"]) * 117.8, 2))
    print("public:", [v for v in w["videos"].values() if v.get("public_at")], "uploads", len(w["videos"])); print("PAUSED", [r["value"] for r in rows("Settings") if r["key"] == "PAUSED"])
    print("mails:", *[str(m)[:200] for m in w["mails"][-8:]], sep="\n   "); print("said on WhatsApp:", *[str(m)[:300] for m in w["wa"][-6:]], sep="\n   ")
    for r in rows("Run_Log"):
        if "special" in str(r.get("job", "")) or r.get("level") in ("WARN", "ERROR"): print("LOG", r.get("ts"), r.get("job"), r.get("level"), str(r.get("msg") or r.get("message"))[:330])
    for p in sorted(pathlib.Path(name).rglob("*special*.log")): print("--", p); print(p.read_text(errors="replace")[-5000:])
