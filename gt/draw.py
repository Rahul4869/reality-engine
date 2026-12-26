import json, os, sys
sys.path.insert(0, os.getcwd()); from whatifs import comicstage as CG
n = sys.argv[1]; d = json.load(open(f"gt/{n}_film.json")); os.makedirs("out", exist_ok=True)
notes = []; CG.film(d["rows"], [], dict(d["clock"], said=d["lines"]), f"out/{n}.mp4", notes=notes); print(notes)
json.dump(d["clock"], open(f"out/{n}_clock.json", "w"))
