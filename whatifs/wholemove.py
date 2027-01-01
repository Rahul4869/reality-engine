"""The engine that draws one scene of our own movement from its plan (ownmove.one). See docs/CURRENT/SYSTEM.md."""
# STAND-IN until the clean engine is home: film one's own engine, from the folder OWN_ENGINE.
import importlib.util as U, os, shutil, sys
def birds(o, fx, seen, v, t, W, A):
    """A few birds fly across a light: dark, small, each with its own beat."""
    import cv2, math, numpy as np
    for f in fx:
        for j in range(f["n"]):
            u = (t + f["from"]) / f["dur"]; x = f["at"][0] + f["r"] * (-1.25 + 2.5 * u - .2 * (j % 3) - .09 * j); y = f["at"][1] + (f["r"] * (-.25 + .13 * ((j * 7) % 5) - .25 * u) + .004 * math.sin(3 * t + j)) / A
            X, Y = seen(v, x, y); s = W * v["z"] * f["r"] * (.085 + .012 * (j % 3)); b = math.sin(2 * math.pi * (1.9 + .13 * j) * t + j * 1.7)
            for d in (-1, 1):
                P = [(0, -.10), (d * .5, -.22 - .30 * b), (d, .02 - .62 * b), (d * .48, .02 - .22 * b), (0, .12)]
                cv2.fillPoly(o, [np.int32([((X + p * s) * 16, (Y + q * s) * 16) for p, q in P])], (58, 34, 20), cv2.LINE_AA, 4)
            cv2.ellipse(o, (int(X), int(Y)), (max(1, int(s * .26)), max(1, int(s * .1))), -8, 0, 360, (58, 34, 20), -1, cv2.LINE_AA)
    return o


def draw(plan, folder, out, w=1920, h=1080, fps=24):
    import cv2
    E = os.environ["OWN_ENGINE"]; sys.path[:0] = [E, os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    cv2.setNumThreads(1 if os.environ.get("OMP_NUM_THREADS") == "1" else 4); src = open(os.path.join(E, "engine_free.py"), encoding="utf-8").read().replace("W,H,FP=1920,1080,24; A=9/16; BIG=3344;", f"W,H,FP={w},{h},{fps}; A={h}/{w}; BIG={3344 if w > h else 1882};" if max(w, h) > 400 else f"W,H,FP={w},{h},{fps}; A={h}/{w}; BIG=0;").replace("""m=1-f.get("a",.6)*sm((e-(xx*q+yy*q*.5))/(.22*W))*sm((( xx*q+yy*q*.5)-(e-f.get("wide",1.0)*W))/(.22*W)); o=(o*cv2.resize(m,(W,H))[...,None]).astype(np.uint8)""", """o=(o*(1-min(.42,f.get("a",.6))*math.sin(math.pi*min(1,max(0,u)))**2)).astype(np.uint8)""").replace('a["k"] in("pull","turn","size")', 'a["k"] in("pull","turn","size","wave")')      # water and hair do not run through a face either
    os.makedirs(os.path.join(folder, "pic"), exist_ok=True); k = plan["pic"][:-4]; shutil.copyfile(os.path.join(folder, plan["pic"]), os.path.join(folder, "pic", plan["pic"])); was = os.getcwd(); out = os.path.abspath(out); os.chdir(folder)
    try:
        s = U.spec_from_file_location("blink", os.path.join(E, "engine_blink.py")); b = U.module_from_spec(s); s.loader.exec_module(b); sys.modules["blink"] = b
        g = {"__name__": "engine"}; exec(compile(src, "engine_free", "exec"), g); g["HEADS"][k] = [(*q["at"], q["r"]) for q in plan.get("heads") or []]
        plain = g["draw"]; g["draw"] = lambda o, fx, v, t, n: birds(plain(o, [f for f in fx if f["k"] != "birds"], v, t, n), [f for f in fx if f["k"] == "birds"], g["seen"], v, t, g["W"], g["A"])
        g["scene"]("x", [(q["at"], k, [tuple(c) for c in q["cam"]], {z: v for z, v in q.items() if z not in ("at", "cam") and (v or z in ("par", "drift", "hand"))}) for q in plan["shots"]], round(plan["secs"] * fps), out)
    finally: os.chdir(was)
    return {"marks": plan.get("marks") or [], "left_out": [], "smaller": []}
