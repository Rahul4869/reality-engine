"""One scene of our own movement out of its plan (ownmove.one): the program itself is wholedraw.py. See docs/CURRENT/SYSTEM.md."""
import os


def draw(plan, folder, out, w=1920, h=1080, fps=24, weights=None):
    """The plan (recipes.plan) drawn from its painting in `folder` into the film `out`, w x h, fps pictures a second. weights = the folder with the two nets' files (ownmove.weights); without them the scene is softer and flatter, and still acts."""
    import cv2
    from whatifs import ownmove as OM, wholedraw as WD
    cv2.setNumThreads(1 if os.environ.get("OMP_NUM_THREADS") == "1" else 4)
    shots = [{k: v for k, v in s.items() if k in ("at", "cam") or v or k in ("par", "drift", "hand")} for s in plan["shots"]]      # an empty list says nothing; a zero of these three is meant
    WD.Drawing(os.path.abspath(folder), plan["pic"], [(*q["at"], q["r"]) for q in plan.get("heads") or []], w, h, fps, weights or os.environ.get("OWN_WEIGHTS") or OM._home()).scene(shots, round(plan["secs"] * fps), os.path.abspath(out))
    return {"marks": plan.get("marks") or [], "left_out": [], "smaller": [], "without": sorted(WD._SAID)}
