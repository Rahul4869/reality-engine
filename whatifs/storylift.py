"""THE STORY ROAD, the lifted things of a shot: cut out of an earlier picture, laid on this one, each coming in from its side and moving its own way. See docs/CURRENT/SYSTEM.md."""
# A shot's field "lifted": at most MOST of {"what": the thing in plain words, "of": the number of an earlier shot whose picture holds it, or a figure's id (then it is cut from that figure's kept sheet), "from", "to": one of
# SPOTS or the words of a place in this shot's picture, "size", "how"}. "from" and "to" the same side: it comes in there and stays there; "to" the side across: it goes through the picture and leaves it. Without both it
# stays on its own old place (only "shakes"). THE RULE: a lifted thing lies on another ground than the one it was cut from, or it covers its old place; else one sees it twice.
# A thing that its picture's edge cut off (a head without a body) keeps that side outside the film's picture for the whole shot (_kept): nobody sees where it was cut. One that cannot is not laid at all.
from __future__ import annotations
import math, os, re

SPOTS = ("below", "above", "left", "right", "middle")
ACROSS = {"below": "above", "above": "below", "left": "right", "right": "left"}
SIZES = {"small": 0.30, "half": 0.58, "large": 0.96}      # the longer side of the thing as a share of the picture's width or height
HOW = ("slides", "rises", "sinks", "shakes", "spins", "stands")
MOST, FILM_MOST = 2, 5          # so many in a shot; so many shots of a film
BLOWN = 2.3                     # a thing is never drawn more than this much larger than it was
OFF = 0.05                      # so far outside the picture lies the side where a thing was cut off
TALL = 9 / 16                   # the film's picture: its width over its height


# ------------------------------------------------------------------ on paper
def read(raw, at, n, ids):
    """The field of shot n as the road uses it. Raises storyshort.Unread with the first thing that is wrong."""
    from whatifs import storyshort as ST
    out = []
    for x in ST._list(raw, f"{at}: lifted", 1, MOST):
        x = ST._dict(x, f"{at}: a lifted thing"); of = x.get("of"); y = {"what": ST._need(x.get("what"), f"{at}: what is lifted", 80), "how": ST._pick(x.get("how"), HOW, f"{at}: how it moves", "slides"), "size": ST._pick(x.get("size"), tuple(SIZES), f"{at}: a lifted thing's size", "half")}
        if isinstance(of, str) and not of.strip().isdigit():
            y["of"] = ST._id(of, f"{at}: of what it is lifted")
            if y["of"] not in ids: raise ST.Unread(f"{at}: '{y['what']}' is lifted from {y['of']}, who is no figure")
        else:
            y["of"] = ST._i(of, 1, 99, f"{at}: of what it is lifted")
            if y["of"] >= n: raise ST.Unread(f"{at}: shot {n} lifts '{y['what']}' from shot {y['of']}, which does not come before it")
        for c in ("from", "to"):
            if v := ST._t(x.get(c), 80): y[c] = v.lower() if v.lower() in SPOTS else v
        out.append(y)
    return out

def wrong(st):
    """What of the lifted things and the effects cannot be, in the writer's words."""
    from whatifs import storyshort as ST
    xs = ST.shots(st); out = []; many = [k for k, x in enumerate(xs, 1) if x.get("lifted")]
    if len(many) > FILM_MOST: out.append(f"{len(many)} shots lay a lifted thing over a picture; at most {FILM_MOST}")
    for k, x in enumerate(xs, 1):
        for y in x.get("lifted") or []:
            say = f"shot {k}: '{y['what']}' "
            if isinstance(y["of"], str):
                if y["of"] in x["figures"]: out.append(say + "is laid over a picture in which he, she or it already is: one would see two; leave the figure out of that picture or do not lift it")
                continue
            if xs[y["of"] - 1].get("lifted") and own_words(y["what"]) & {w for z in xs[y["of"] - 1]["lifted"] for w in own_words(z["what"])}: out.append(say + f"is itself only laid over shot {y['of']}: name the shot whose picture was drawn with it")
            if ST.base(st, y["of"]) == ST.base(st, k):
                if not (y.get("from") or y.get("to")): y["how"] == "shakes" or out.append(say + "stays on its old place, where it can only shake")
                elif not x.get("near") or own_words(x["near"]) & own_words(y["what"]): out.append(say + "is lifted from the very picture it is laid on: one would see it twice; lift it from another picture, or go near a part of this one where it is not")
            elif not (y.get("from") or y.get("to")): out.append(say + "does not say from where it comes and where it goes (from, to)")
        if x.get("effect") == "slow" and ST.owner(st, ST.turned(st, k) or k) not in ST.filmed(st): out.append(f"shot {k} plays slow, but it is a picture and no clip")
    return out

def own_words(text):
    from whatifs import storyshort as ST
    return ST.own(text)

def looks(x): return sum((not isinstance(y["of"], str)) + sum(1 for c in ("from", "to") if y.get(c) and y[c] not in SPOTS) for y in x.get("lifted") or [])      # the cheap looks the lifted things of a shot cost


# ------------------------------------------------------------------ where it stands and how it goes
class No(RuntimeError): pass

def _kept(at, w, h, open_):
    """The place nearest to `at` at which every side the thing was cut off on lies outside the picture."""
    x, y = at
    if "bottom" in open_: y = max(y, 1 - h / 2 + OFF)
    if "top" in open_: y = min(y, h / 2 - OFF)
    if "left" in open_: x = min(x, w / 2 - OFF)
    if "right" in open_: x = max(x, 1 - w / 2 + OFF)
    return [x, y]

def way(y, wide, high, open_, secs, start=None, end=None, grow=1.0):
    """The keys of one thing (storylayer) over a shot of `secs` seconds: wide, high = its dots; open_ = the sides on which it was cut off; start, end = where the places it names in words lie (left, top, right, bottom as shares of the
    picture); grow = how much nearer the camera is at the end. Raises No when a side that was cut off would be seen."""
    slim = TALL * high / wide      # its height as a share of the picture's height, for a width of the whole picture
    w = SIZES[y["size"]] / max(1.0, slim); how, fro, to = y["how"], y.get("from") or y.get("to"), y.get("to") or y.get("from")
    if {"left", "right"} <= set(open_): w = max(w, 1 + 2 * OFF)
    if {"top", "bottom"} <= set(open_): w = max(w, (1 + 2 * OFF) / slim)
    most = BLOWN * wide / 1080
    if w > most:
        if {"left", "right"} <= set(open_) or {"top", "bottom"} <= set(open_): raise No("it is too small in its picture to be shown so large")
        w = most
    h = w * slim; mid = lambda b: [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; far = 0.03
    rest = {"below": [0.5, 0.95 - h / 2], "above": [0.5, 0.05 + h / 2], "left": [0.05 + w / 2, 0.52], "right": [0.95 - w / 2, 0.52], "middle": [0.5, 0.5]}
    out = {"below": lambda p: [p[0], 1 + h / 2 + far], "above": lambda p: [p[0], -h / 2 - far], "left": lambda p: [-w / 2 - far, p[1]], "right": lambda p: [1 + w / 2 + far, p[1]]}
    if to in rest: goal = rest[to]
    else: goal = mid(end); goal = [goal[0], end[3] - h / 2] if how == "stands" else goal
    b = _kept(goal, w, h, open_)
    if to not in rest and math.dist(b, goal) > 0.3: raise No("it was cut off by the edge of its picture, and there one would see the cut")
    leaves = fro in ACROSS and to == ACROSS[fro]
    if open_ and (leaves or how == "spins"): raise No("it was cut off by the edge of its picture, and one would see the cut as it moves")
    if fro in out: a = out[fro](b if to in rest or fro in ("left", "right") else b)
    elif fro == "middle": a = _kept([0.5, 0.5], w, h, open_)
    else: a = _kept(mid(start), w, h, open_)
    side = {"above": "bottom", "below": "top", "right": "left", "left": "right"}
    if fro in side and side[fro] in open_: a = out[ACROSS[fro]](b)      # it cannot come from there without showing its cut: it comes from the side that was cut off
    if leaves: b = out[to](b)
    S, k = max(0.4, secs), lambda t, p, **m: {"t": round(min(t, secs), 3), "at": [round(p[0], 4), round(p[1], 4)], "w": round(w, 4), "turn": 0.0, **m}; tilt = 0.0 if open_ else 1.0; to_ = lambda p, q, u: [p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u]
    d = math.dist(a, b) or 1.0; past = [(b[0] - a[0]) / d * 0.02, (b[1] - a[1]) / d * 0.02]; near = [b[0] - past[0] * 0.5, b[1] - past[1] * 0.5]
    if how == "stands": keys = [k(0, b), k(S, b)]
    elif how == "shakes":
        if not (y.get("from") or y.get("to")): b = mid(start); w = w if start is None else (start[2] - start[0]) * 1.05
        n = max(4, round(S / 0.06)); keys = [k(S * i / n, [b[0] + 0.006 * (-1) ** i * (0.5 + 0.5 * math.sin(i * 0.9) ** 2), b[1] + 0.0025 * math.sin(i * 2.3)], turn=0.9 * tilt * (-1) ** i) for i in range(n + 1)][:40]
    elif leaves: keys = [k(0, a, turn=-3 * tilt), k(S * 0.95, b, turn=360.0 if how == "spins" else 4 * tilt)]
    elif how == "sinks": keys = [k(0, to_(a, b, 0.12)), k(S * 0.35, [to_(a, b, 0.42)[0] + 0.018, to_(a, b, 0.42)[1]], turn=3.5 * tilt), k(S * 0.68, [to_(a, b, 0.78)[0] - 0.014, to_(a, b, 0.78)[1]], turn=-2.5 * tilt), k(S * 0.96, b)]
    else:
        come = min(0.8, 0.5 * S); keys = [k(0, to_(a, b, 0.04), turn=-300.0 if how == "spins" else -3 * tilt), k(come, [b[0] + past[0], b[1] + past[1]], turn=1.5 * tilt), k(min(S, come + 0.22), near), k(S, b)]      # a little past its place and back: it has weight
    if grow != 1.0:
        for q in keys: g = 1 + (grow - 1) * (lambda u: u * u * (3 - 2 * u))(q["t"] / S); q["at"] = [round(0.5 + (v - 0.5) * g, 4) for v in q["at"]]; q["w"] = round(q["w"] * g, 4)
    return keys


# ------------------------------------------------------------------ laid on the shot
def suited(png, on, light, out):
    """A cut-out a little in the light of the picture it is laid on: a fifth of the way to its colors, and in the shot's own light (storytake.LIGHTS)."""
    import cv2, numpy as np
    from whatifs import storytake as TK
    im = cv2.imread(png, cv2.IMREAD_UNCHANGED); rgb, a = im[:, :, :3], im[:, :, 3]; flat = out[:-4] + "_rgb.png"
    if light in TK.LIGHTS: cv2.imwrite(flat, rgb); two = out[:-4] + "_lit.png"; TK._run("-i", flat, "-vf", TK.LIGHTS[light], "-frames:v", "1", two); rgb = cv2.imread(two)
    lab = lambda v: cv2.cvtColor(v, cv2.COLOR_BGR2LAB).astype(np.float32); p, q = lab(rgb), lab(cv2.resize(cv2.imread(on), (90, 160), interpolation=cv2.INTER_AREA)); d = (q.reshape(-1, 3).mean(0) - p[a > 128].mean(0)) * 0.2
    p += np.clip(d, (-14, -5, -5), (10, 5, 5)); cv2.imwrite(out, np.dstack([cv2.cvtColor(np.uint8(np.clip(p, 0, 255)), cv2.COLOR_LAB2BGR), a])); return out

def _on_film(box, pic):
    """A place in a picture as a place in the film's picture, which shows it filled from its middle (storylayer.ground)."""
    import cv2
    h, w = cv2.imread(pic).shape[:2]; s = max(1080 / w, 1920 / h); fx, fy = w * s / 1080, h * s / 1920
    return [0.5 + (box[0] - 0.5) * fx, 0.5 + (box[1] - 0.5) * fy, 0.5 + (box[2] - 0.5) * fx, 0.5 + (box[3] - 0.5) * fy]

def over(x, clip, files, sheet, secs, still, out, ep=None):
    """The finished clip of a shot with its lifted things on it, written as `out`. files = the pictures of the film by shot, sheet = {figure: its sheet}, still = the shot is one picture that only the camera moves: then the camera moves
    over the things too. Raises when one of them cannot be shown whole and clean: a shot shows all its lifted things or none."""
    import cv2
    from whatifs import storycut as CUT, storylayer as LAY, storytake as TK
    base = out[:-4]; first = TK._frame(clip, 0.09, base + "_first.png"); pieces = []
    for i, y in enumerate(x["lifted"], 1):
        of = y["of"]; src = sheet.get(of) if isinstance(of, str) else files[of - 1]
        if not src or not os.path.exists(src): raise No(f"'{y['what']}': there is no picture to cut it from")
        def place(img, what):
            try: return TK.found(img, what, ep)
            except Exception as e: raise No(f"'{what[:40]}' was not found in the picture ({type(e).__name__})")
        got = CUT.cut(src, None if isinstance(of, str) else place(src, y["what"]), f"{base}_cut{i}.png")
        if not got["file"]: raise No(f"'{y['what']}': {got['why']}")
        h, w = cv2.imread(got["file"], cv2.IMREAD_UNCHANGED).shape[:2]; own = not (y.get("from") or y.get("to")); spot = {c: place(first, y[c]) for c in ("from", "to") if y.get(c) and y[c] not in SPOTS}
        start, end = (_on_film(got["at"], src),) * 2 if own else (spot.get("from") or spot.get("to"), spot.get("to") or spot.get("from")); keys = way(y, w, h, got["open"], secs, start, end)
        pieces.append({"file": got["file"] if own else suited(got["file"], first, x.get("light"), f"{base}_lit{i}.png"), "pivot": [0.5, 0.5], "shadow": 0.0 if own else 0.34 if y["how"] == "stands" else 0.22, "keys": keys})
    LAY._piece.cache_clear(); long = max(0.2, secs)
    if still: return LAY.film({"view": [{"t": 0, "at": [0.5, 0.5], "zoom": 1.0}, {"t": long, "at": [0.5, 0.5], "zoom": 1.05}], "pieces": pieces}, first, secs + 0.1, secs + 0.1, out)
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30; p = LAY.pipe(out, fps); i = 0
    while (r := cap.read())[0]: p.stdin.write(LAY.frame({"view": [], "pieces": pieces}, cv2.resize(r[1], (LAY.W, LAY.H), interpolation=cv2.INTER_AREA) if r[1].shape[:2] != (LAY.H, LAY.W) else r[1], i / fps).tobytes()); i += 1
    cap.release(); p.stdin.close()
    if p.wait() or not i: raise RuntimeError("the shot could not be written")
    return out

def instead(pic, secs, k, out):
    """What a shot shows when a lifted thing could not be cut clean: the same picture, closer, the camera slowly nearer or away. Free."""
    from whatifs import storylayer as LAY
    a, b = {"at": [0.5, 0.44], "zoom": 1.28}, {"at": [0.5, 0.42], "zoom": 1.5}; a, b = (a, b) if k % 2 else (b, a); return LAY.film({"view": [{"t": 0, **a}, {"t": max(0.2, secs), **b}], "pieces": []}, pic, secs + 0.1, secs + 0.1, out)
