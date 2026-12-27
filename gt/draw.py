import json, os, sys
sys.path.insert(0, os.getcwd()); from whatifs import comicstage as CG
n = sys.argv[1]; d = json.load(open(f"gt/{n}_film.json")); os.makedirs("out", exist_ok=True)
L, C = d["lines"], d["clock"]["lines"]
for l, c in zip(L, C): c["who"] = l.get("who") or ""      # 27 Dec 2026: a test film never runs without its speakers again
if len(sys.argv) > 2:
    from whatifs import talk; d["rows"] = talk.stage(d["rows"], d["lines"]); n += "_talk"; print(json.dumps([(r["line"], r["camera"], r.get("near"), [(p["person"], p["spot"], p["to_spot"], p["action"], p["faces"]) for p in r["who"]]) for r in d["rows"] if r.get("camera")]))
notes = []; CG.film(d["rows"], [], dict(d["clock"], said=d["lines"]), f"out/{n}.mp4", notes=notes); print(notes)
json.dump(d["clock"], open(f"out/{n}_clock.json", "w"))
