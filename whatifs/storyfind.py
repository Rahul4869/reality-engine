"""THE STORY ROAD, the thing to find: the lost orange sock lies hidden once in a film, and the channel's own first comment asks for it. See docs/CURRENT/SYSTEM.md."""
# Row L98 (25 Dec 2026): a channel of our niche hides a word in its film, and about 40 of 180 comments we could load are guesses at it. A story's field "find" = {"shot": its number, "where": one of WHERE, "size": one of SIZES}. The sock is our own
# cut-out (data/story/pieces/find), laid by storylayer on that shot's picture before the camera moves over it: no model is asked, nothing is paid. A clip is never touched: its maker would move the sock or lose it. Whatever cannot be done leaves the
# film without it, and only what is really SEEN in the finished file (seen) is written down: the comment (ladder.own_text) is made from that, never from this field.
from __future__ import annotations
import os, re
from whatifs.core import log, scrub

SOCK = "find/sock.png"
WHERE = {"floor left": 0.24, "floor middle": 0.48, "floor right": 0.64}      # across: clear of the apps' own buttons on the right. On the FLOOR alone: laid on six paid pictures it hung in the air before every wall, coat and trouser leg (25 Dec 2026, looked at)
FLOOR = (0.72, 0.775)           # down: under the walls of our rooms, over the apps' own lines
SIZES = {"tiny": 0.08, "small": 0.105, "plain": 0.14}      # its longer side as a share of the picture's width
EVEN = 3.0                      # so much at most stands in the picture where it lies (storyplace._full): on those pictures bare floor had 2.1 to 2.8, a shoe or the edge of a trouser leg 4.0 and more
LEAST_S, STEP_S = 1.0, 0.2      # so long it is seen at least; how often the finished film is looked at
NEAR = 0.12                     # so far to the side of its named place it may lie, where the floor is even and no face is
SAME = 0.72                     # how like the laid sock a place of the finished film must be (the same place without it: under 0.5, tests/test_find_25dec.py)
_SOCK, _GROUND = re.compile(r"\bsocks?\b", re.I), re.compile(r"\b(?:floor\w*|carpet|rug|ground|pavement|street|road|grass|lawn|tiles|sand|snow|platform|path|yard|deck)\b", re.I)

def _paper(x): return " ".join(str(x.get(c) or "") for c in ("start", "act", "end"))

def read(raw, st):
    """The field as the road uses it, or None: a story without it, one whose plot has the sock already, a place that cannot be. A no costs nothing: the film goes without."""
    if not raw: return None
    from whatifs import storyshort as ST
    try:
        k, where, size = int(raw["shot"]), str(raw.get("where") or "").strip().lower(), str(raw.get("size") or "small").strip().lower(); xs = ST.shots(st)
        if where not in WHERE or size not in SIZES: raise ValueError("its place or its size is none of ours")
        if bad := wrong(st, k): raise ValueError(bad)
        return {"shot": k, "where": where, "size": size}
    except Exception as e: log(f"the thing to find is left out of '{str(st.get('title') or '')[:60]}': {scrub(e)[:140]}", "WARN"); return None

def wrong(st, k):
    """Why no sock may lie hidden in shot k of this story; empty = it may."""
    from whatifs import storyshort as ST
    xs = ST.shots(st); n = len(xs); told = " ".join([str(st.get(c) or "") for c in ("title", "power", "rule", "first_frame", "other_title")] + [str((st.get("plant") or {}).get("what") or "")] + [str(l.get("say") or "") for b in st["beats"] for l in b["lines"]])
    if not 1 < k < n: return f"shot {k} is the first, the last or none"
    if _SOCK.search(told) or 3 * sum(bool(_SOCK.search(_paper(x))) for x in xs) > n: return "the story itself turns on the sock"
    x = xs[k - 1]
    if _SOCK.search(_paper(x)): return f"a sock is seen in shot {k} already"
    if x.get("take") not in (None, "picture") or ST.laid(st, k) or ST.turned(st, k) or x.get("take") is None and k in ST.filmed(st): return f"shot {k} is no picture of its own that the camera moves"
    if not _GROUND.search(_paper(x)): return f"the words of shot {k} show no floor it could lie on"
    if x.get("near") or x.get("flip"): return f"shot {k} goes near a part of its picture or mirrors it"
    if x["seconds"] < LEAST_S: return f"shot {k} is over in {x['seconds']:g} s"
    if next((j for j, y in enumerate(xs, 1) if j != k and y.get("take") != "picture" and (y.get("same") == k or ST.turned(st, j) == k)), 0): return f"another shot shows the clip of shot {k} again"
    return ""

def paste(st, k, pic, wd, ep, got):
    """The picture of shot k as the camera is to move over it: with the sock in it when the story hides it there (`got` then says where it lies), else the picture itself."""
    f = st.get("find")
    if not f or f["shot"] != k: return pic
    try:
        import cv2, numpy as np
        from whatifs import storylayer as LAY, storylift as LIFT, storyplace as PLACE
        if bad := wrong(st, k): raise ValueError(bad)
        base = os.path.abspath(os.path.join(wd, f"find{k - 1}")); h, w = cv2.imread(LAY.file(SOCK), cv2.IMREAD_UNCHANGED).shape[:2]; long = SIZES[f["size"]]; half = (long * 0.55, long * 0.55 * LAY.W / LAY.H); cx = WHERE[f["where"]]
        im = cv2.resize(LAY.ground(pic), PLACE.LOOK, interpolation=cv2.INTER_AREA); fs = PLACE.faces([im]); box = lambda x, y: (x - half[0], y - half[1], x + half[0], y + half[1]); near = np.linspace(-NEAR, NEAR, 9)
        full, x, y = min([(PLACE._full([im], box(x, y)), x, y) for x in cx + near for y in np.linspace(*FLOOR, 6) if PLACE._on(box(x, y), fs) <= 0] or [(9e9, 0, 0)])
        if full > EVEN: raise ValueError("there is no even piece of floor where it was to lie")      # no other place is tried: even is not floor, and only the writer knows what stands where (tried: it lay on a coat and on a bin)
        lit = LIFT.suited(LAY.file(SOCK), pic, None, base + "_lit.png"); LAY._piece.cache_clear()
        lay = {"view": [], "pieces": [{"file": lit, "pivot": [0.5, 0.5], "shadow": 0.3, "keys": [{"t": 0.0, "at": [round(float(x), 4), round(float(y), 4)], "w": round(long * w / max(w, h), 4), "turn": 74.0 if x < 0.5 else -112.0, "show": True}]}]}
        out = LAY.still(lay, pic, base + ".png"); got.update(shot=k, box=[round(float(v), 4) for v in box(x, y)], picture=out); return out
    except Exception as e: got.clear(); log(f"Short {ep}: nothing to find lies in it ({type(e).__name__}: {scrub(e)[:140]})", "WARN", ep); return pic

def seen(film, got, shots, ep=None):
    """{"shot", "from", "to"}: the seconds of the FINISHED film at which the sock is really there, LEAST_S at least; {} when it is not. shots = the plan's shots with their seconds; got = what paste said."""
    if not (got or {}).get("shot"): return {}
    try:
        import cv2, numpy as np
        from whatifs import storyplace as PLACE
        W, H = PLACE.LOOK; s = shots[got["shot"] - 1]; a, b = float(s["start"]) + 0.05, float(s["end"]) - 0.1; n = max(2, int((b - a) / STEP_S) + 1); at = np.linspace(a, b, n); im = cv2.resize(cv2.imread(got["picture"]), (W, H), interpolation=cv2.INTER_AREA)
        x0, y0, x1, y1 = (int(round(v * m)) for v, m in zip(got["box"], (W, H, W, H))); cut = im[max(0, y0):y1, max(0, x0):x1]; ims = PLACE._frames(film, a, b, n)
        if len(ims) != n: raise RuntimeError("the film could not be read")
        like = lambda g: max(float(cv2.matchTemplate(g, cv2.resize(cut, None, fx=z, fy=z), cv2.TM_CCOEFF_NORMED).max()) for z in np.arange(0.95, 1.61, 0.05)); there = [like(g) >= SAME for g in ims]; best = run = None
        for t, ok in zip(at, there):
            run = (run[0] if run else t, t) if ok else None
            if run and (best is None or run[1] - run[0] > best[1] - best[0]): best = run
        if best is None or best[1] - best[0] < LEAST_S: log(f"Short {ep}: the sock was laid into shot {got['shot']} but is not seen for {LEAST_S:g} s in the finished film: nobody is asked for it", "WARN", ep); return {}
        return {"shot": got["shot"], "from": round(float(best[0]), 1), "to": round(float(best[1]), 1)}
    except Exception as e: log(f"Short {ep}: whether the sock is seen was not read ({type(e).__name__}: {scrub(e)[:120]}): nobody is asked for it", "WARN", ep); return {}

ASK = {False: "And one orange sock is hidden in here. Which second?", True: "And the other orange sock is hidden in here. Which second?"}      # True = the one we follow wears one himself
def ask(sid):
    """The line of the channel's own first comment, from what the cut wrote on the Short's row (column steps, key "find"); "" when nothing was seen."""
    import json
    from whatifs.core import store
    try: f = json.loads(next((r for r in store().rows("Specials") if sid and str(r.get("id")) == str(sid)), {}).get("steps") or "{}").get("find") or {}
    except (ValueError, AttributeError): return ""
    return ASK[bool(f.get("other"))] if f.get("shot") and f.get("to") else ""
