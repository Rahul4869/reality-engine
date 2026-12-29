import importlib.util, os, subprocess, sys, time
sys.path.insert(0, os.getcwd()); os.environ["WI_FAKE"] = "1"
from whatifs import comicstage as CG
spec = importlib.util.spec_from_file_location("sf", "tools/stage_frames.py"); SF = importlib.util.module_from_spec(spec); spec.loader.exec_module(SF)
real = subprocess.run
def run(cmd, *a, **k):
    t = time.time(); r = real(cmd, *a, **k)
    if any("draw.mjs" in str(c) for c in cmd):
        print("DRAW", round(time.time() - t, 1), "s |", " | ".join(x[:170] for x in (r.stdout or "").splitlines()[-16:]), "| ERR", (r.stderr or "")[-200:], flush=True)
    return r
subprocess.run = run
for n in range(3):
    for name in SF.FRAMES:
        try: print(n, name, SF.compare(name, SF.draw(name), *SF.kept(name)) or "as it was", flush=True)
        except Exception as x: print(n, name, "NOT DRAWN", str(x)[:200], flush=True)
