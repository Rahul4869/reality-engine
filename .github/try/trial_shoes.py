"""Throwaway (branch try/ only): SHOES' second try on the small pull request's code, begun from the filled archive, to the film's end. Prints what became of it. argv: NEW ref, then the days it is started on (each day = other chances)."""
import io, json, os, pathlib, pickle, re, subprocess, sys, zipfile
NEW, DAYS = sys.argv[1], sys.argv[2:]; here = pathlib.Path(__file__).resolve().parent
env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
def live(d, day, *more):
    d = os.path.abspath(d)
    r = subprocess.run([sys.executable, "tools/livesim.py", "--life", "g", "--days", "1", "--start", day, "--keep", d, *more], env=env, capture_output=True, text=True); print(f"===== {d} {day}: code {r.returncode}"); print(r.stdout[-700:], r.stderr[-1500:] if r.returncode else "")
    if r.returncode: sys.exit(1)
    return pickle.load(open(d + "/world.pkl", "rb"))
subprocess.run(["git", "worktree", "add", "-q", "--detach", "wnew", NEW], check=True)
subprocess.run([sys.executable, "-B", str(here / "shoes_words.py"), os.path.abspath("words.json")], cwd="wnew", env=env, check=True, capture_output=True); W = json.load(open("words.json"))
from PIL import Image
LONG = {2: 3.33, 6: 3.42, 7: 1.54, 12: 2.92, 14: 4.25, 15: 3.08}; LONG.update({int(k): float(v) for k, v in (x.split("=") for x in os.environ.get("LONG", "").split() if x)})
said = {"faults": [], "appeal": 8.0, "draw": ""}; d = {"pictures": {}, "clips": {}}; box = io.BytesIO()
with zipfile.ZipFile(box, "w", zipfile.ZIP_STORED) as z:
    for k in (2, 6, 7, 8, 12, 14, 15):
        b = io.BytesIO(); Image.new("RGB", (540, 960), (12 * k, 255 - 12 * k, 90)).save(b, "PNG"); z.writestr(f"paid_{k}.png", b.getvalue()); d["pictures"][str(k)] = [f"paid_{k}.png", said, W["pictures"][str(k)]]
    for k, s in LONG.items():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=540x960:r=30:d={s}", "-pix_fmt", "yuv420p", "-b:v", "300k", "c.mp4"], check=True); z.write("c.mp4", f"paid_{k}.mp4"); d["clips"][str(k)] = [f"paid_{k}.mp4", said, W["clips"][str(k)], s]
    z.writestr("back.json", json.dumps(d))
print("archive", len(box.getvalue()), "bytes; pictures", list(d["pictures"]), "clips", list(d["clips"]))
w = live("L0", "2026-12-24", "--ref", NEW, "--by-hand", "learn"); S = w["tabs"]; print("tabs after Setup:", len(S), "Stories" in S)
def add(tab, r): h = S[tab][0]; S[tab].append([str(r.get(c, "")) for c in h])
for r in json.load(open(here / "trial_specials.json")): add("Specials", r)
OLD = "SH202612240901"
add("Specials", {"ts": "2026-12-24T09:01:07Z", "id": OLD, "kind": "short", "status": "FAILED (a fault stays in the clip of shot 6)", "format": "D", "slate": "story:shoes", "title": "What If Your Shoes Gave Away Your Crush?"})
add("Stories", {"ts": "2026-12-24T09:01:07Z", "kind": "story", "id": "shoes", "short_id": OLD, "title": "What If Your Shoes Gave Away Your Crush?", "json": json.dumps({"topic_words": ["crush", "shoes"]})})
add("Stories", {"ts": "2026-12-24T09:01:07Z", "kind": "set", "id": "set-one", "json": "{}"}); add("Stories", {"ts": "2026-12-24T09:06:26Z", "kind": "paid", "id": "shoes|paid", "short_id": "dpaid", "json": "{}"})
h = S["Cost_Log"][0]; have = sum(float(r[h.index("inr")] or 0) for r in S["Cost_Log"][1:] if "inr" in h)
add("Cost_Log", {h[0]: "2026-12-22T18:00:00Z", h[1]: "SH202612221810", h[2]: "shot", h[3]: "fal", h[4]: "1", "inr": f"{2679 - have:.2f}", h[-1]: "the month before"})
add("Cost_Log", {h[0]: "2026-12-24T09:06:00Z", h[1]: OLD, h[2]: "shot", h[3]: "fal", h[4]: "1", "inr": "281.26", h[-1]: "its first try"})
for r in S["Settings"][1:]:
    if r[0] == "CELLS_AT": r[1] = "the version before|1|tick"
w["drive"] = {**(w.get("drive") or {}), "dpaid": {"name": OLD + "_paid.zip", "data": box.getvalue(), "at": 0, "trashed": False}}; pickle.dump(w, open("L0/world.pkl", "wb")); bad = 0
for n, day in enumerate(DAYS, 1):
    name = f"T{n}"; w = live(name, day, "--ref", NEW, "--after", os.path.abspath("L0"), "--by-hand", "trial", "--cell", "@" + str(here / "trial_cells.json")); T = w["tabs"]; rows = lambda t: [dict(zip(T[t][0], r)) for r in (T.get(t) or [[]])[1:]]
    film = [r for r in rows("Specials") if str(r.get("slate")).startswith("story:shoes") and r.get("id") != OLD]; ids = {r["id"] for r in film}; paid = {}; bad += not any(r.get("file") for r in film)
    for r in film: print("FILM", {k: str(v)[:300] for k, v in r.items() if v and k in ("id", "title", "status", "sec", "file", "cover", "checks", "outcome")})
    for r in rows("Cost_Log"):
        if r[h[1]] in ids: k = f"{r.get('stage') or r.get(h[2])} {r.get('provider') or r.get(h[3])}"; paid[k] = round(paid.get(k, 0) + float(r.get("inr") or 0), 2)
    print("BILL of this try", round(sum(paid.values()), 2), json.dumps(paid)); print("the world billed", round(sum(b["usd"] for b in w["bill"]) * 117.8, 2), "public:", sum(1 for v in w["videos"].values() if v.get("public_at")), "PAUSED", [r["value"] for r in rows("Settings") if r["key"] == "PAUSED"])
    print("paid row:", [r.get("short_id") for r in rows("Stories") if r.get("kind") == "paid"])
    for p in sorted(pathlib.Path(name).rglob("*.log")):
        x = p.read_text(errors="replace")
        for l in x.splitlines():
            if "the look at the" in l or "pictures and" in l or "kept for its next try" in l or "a fault stays" in l or "SH2026" in l and ("WARN" in l or "ERROR" in l): print("  ", l[:330])
        if "Traceback" in x: print("-- RED", p.name, "\n", x[-1800:])
print("films without a file:", bad); sys.exit(1 if bad else 0)
