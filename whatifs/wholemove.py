"""STAND-IN of wholemove.py for the trial of the recipes (never committed): film one's own engine, from the folder OWN_ENGINE. See docs/CURRENT/SYSTEM.md."""
import importlib.util as U, os, shutil, sys
def draw(plan, folder, out, w=1920, h=1080, fps=24):
    import cv2
    E = os.environ["OWN_ENGINE"]; sys.path[:0] = [E, os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    cv2.setNumThreads(1 if os.environ.get("OMP_NUM_THREADS") == "1" else 4); src = open(os.path.join(E, "engine_free.py"), encoding="utf-8").read().replace("W,H,FP=1920,1080,24; A=9/16; BIG=3344;", f"W,H,FP={w},{h},{fps}; A={h}/{w}; BIG={3344 if w > h else 1882};" if max(w, h) > 400 else f"W,H,FP={w},{h},{fps}; A={h}/{w}; BIG=0;")
    os.makedirs(os.path.join(folder, "pic"), exist_ok=True); k = plan["pic"][:-4]; shutil.copyfile(os.path.join(folder, plan["pic"]), os.path.join(folder, "pic", plan["pic"])); was = os.getcwd(); out = os.path.abspath(out); os.chdir(folder)
    try:
        s = U.spec_from_file_location("blink", os.path.join(E, "engine_blink.py")); b = U.module_from_spec(s); s.loader.exec_module(b); sys.modules["blink"] = b
        g = {"__name__": "engine"}; exec(compile(src, "engine_free", "exec"), g); g["HEADS"][k] = [(*q["at"], q["r"]) for q in plan.get("heads") or []]
        g["scene"]("x", [(q["at"], k, [tuple(c) for c in q["cam"]], {z: v for z, v in q.items() if z not in ("at", "cam") and (v or z in ("par", "drift", "hand"))}) for q in plan["shots"]], round(plan["secs"] * fps), out)
    finally: os.chdir(was)
    return {"marks": plan.get("marks") or [], "left_out": [], "smaller": []}
