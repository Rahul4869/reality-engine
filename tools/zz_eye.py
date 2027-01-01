import sys, json, collections; sys.path.insert(0, "tools"); sys.path.insert(0, ".")
import livesim_sheet as L
w = L.load(sys.argv[1]); by = collections.defaultdict(collections.Counter)
for r in L.rows(w, "Cost_Log"):
    k = str(r.get("episode_id") or r.get("episode") or r.get("ref") or ""); by[k.split("|")[0]][str(r.get("item") or r.get("what") or "")[:60]] += round(float(r.get("inr") or 0), 2)
for r in L.rows(w, "Stories"):
    try: d = json.loads(r.get("json") or "{}")
    except Exception: continue
    if not isinstance(d, dict) or "eye" not in d or not str(d.get("id") or "").startswith("SC"): continue
    e = d["eye"]; print("EYE", d["id"], "step", d.get("step"), "asked", e.get("asked"), "done", e.get("done"), "kept", e.get("kept"), "first", str(e.get("first"))[:80], "| watch", {k: v for k, v in by[d["id"]].items() if any(x in k for x in ("watch", "stranger", "eye", "viewer", "video"))})
print("COLS", list((L.rows(w, "Cost_Log") or [{}])[0])); k = next((k for k in by if k.startswith("SC")), ""); print("ITEMS", k, dict(by[k]))
