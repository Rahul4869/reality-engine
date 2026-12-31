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
COMES_S, PAST = 0.42, 0.035      # a thing is there in so many seconds at most; so far it shoots past its place
OFF = 0.05                      # so far outside the picture lies the side where a thing was cut off
TALL = 9 / 16                   # the film's picture: its width over its height
CLEAR = r"(?:glass|water|rain|ice(?! cream)|smoke|steam|mist|fog)"      # nothing of these is ever cut out: its old ground would stay inside it
ASK = """Left: a part of a picture. Right: {what}, cut out of it, alone on a plain ground. Compare the two closely, all along the edge.
"old_place": true when anything of the old place still hangs on it: a crumb, a strip or a patch of another color, a hand or the clothes of somebody else, or the old ground seen through its body.
"missing": true when anything of it that one sees on the left is gone on the right: half a rim of its glasses, a finger, a leg of a chair.{cut}
Answer ONLY with this JSON: {{"old_place": true or false, "missing": true or false, "wrong": "what is wrong, in at most ten words, else empty"}}"""
SIDE = {"below": "bottom", "above": "top", "left": "left", "right": "right"}      # "hidden", the writer's mark, in the cutter's words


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
        if x.get("hidden"): y["hidden"] = ST._pick(x["hidden"], tuple(SIDE), f"{at}: the side on which it is hidden")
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
            if clear(y["what"], words_of(st, y["of"])): out.append(say + "is something one sees through: it cannot be cut out; show it in a picture of its own")
            if y.get("hidden") and (y["how"] == "spins" or y.get("from") in ACROSS and y.get("to") == ACROSS[y["from"]]): out.append(say + f"is hidden {y['hidden']} in its old picture, so that side must stay outside this one: it can neither spin nor go through the picture")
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

def clear(what, words):
    """True when the thing is made of something one sees through, by its own words or by the words of the picture it stands in ("two legs of clear water")."""
    if re.search(rf"\b(?:{CLEAR}|see-through|transparent|invisible)\b", what, re.I): return True
    return any(re.search(rf"\b{re.escape(w)}\w*\s+(?:is\s+|are\s+)?(?:(?:made\s+|full\s+)?of\s+(?:\w+\s+)?{CLEAR}\b|see-through|transparent)|\b(?:{CLEAR}|see-through|transparent|invisible)\s+{re.escape(w)}", words, re.I) for w in own_words(what))

def own_words(text):
    from whatifs import storyshort as ST
    return ST.own(text)

def words_of(st, of):
    """What the paper says of the picture, or of the figure, a thing is lifted from."""
    from whatifs import storyshort as ST
    return next((f.get("words") or "" for f in st["figures"] if f["id"] == of), "") if isinstance(of, str) else ST.shots(st)[of - 1]["start"]

def looks(x): return sum((not isinstance(y["of"], str)) + sum(1 for c in ("from", "to") if y.get(c) and y[c] not in SPOTS) for y in x.get("lifted") or []) + len(x.get("lifted") or [])      # the cheap looks the lifted things of a shot cost: one for each place, one at each cut (seen)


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

def way(y, wide, high, open_, secs, start=None, end=None):
    """The keys of one thing (storylayer) over a shot of `secs` seconds: wide, high = its dots; open_ = the sides on which it was cut off; start, end = where the places it names in words lie (left, top, right, bottom as shares of the
    picture). Raises No when a side that was cut off would be seen."""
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
    S, k = max(0.4, secs), lambda t, p, **m: {"t": round(min(t, secs), 3), "at": [round(p[0], 4), round(p[1], 4)], "w": round(w, 4), "turn": 0.0, "show": True, **m}; tilt = 0.0 if open_ else 1.0; to_ = lambda p, q, u: [p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u]
    d = math.dist(a, b) or 1.0; past = [(b[0] - a[0]) / d * PAST, (b[1] - a[1]) / d * PAST]; near = [b[0] - past[0] * 0.3, b[1] - past[1] * 0.3]
    if how == "stands": keys = [k(0, b), k(S, b)]
    elif how == "shakes":
        if not (y.get("from") or y.get("to")): b = mid(start); w = w if start is None else (start[2] - start[0]) * 1.05
        n = max(4, round(S / 0.06)); keys = [k(S * i / n, [b[0] + 0.006 * (-1) ** i * (0.5 + 0.5 * math.sin(i * 0.9) ** 2), b[1] + 0.0025 * math.sin(i * 2.3)], turn=0.9 * tilt * (-1) ** i) for i in range(n + 1)][:40]
    elif leaves: keys = [k(0, a, turn=-3 * tilt), k(S * 0.95, b, turn=360.0 if how == "spins" else 4 * tilt)]
    elif how == "sinks": keys = [k(0, to_(a, b, 0.12)), k(S * 0.35, [to_(a, b, 0.42)[0] + 0.018, to_(a, b, 0.42)[1]], turn=3.5 * tilt), k(S * 0.68, [to_(a, b, 0.78)[0] - 0.014, to_(a, b, 0.78)[1]], turn=-2.5 * tilt), k(S * 0.96, b)]
    else:
        come = min(COMES_S, 0.4 * S); keys = [k(0, to_(a, b, 0.04), turn=-300.0 if how == "spins" else -3 * tilt), k(come, [b[0] + past[0], b[1] + past[1]], turn=2.0 * tilt, how="land"), k(min(S, come + 0.14), near), k(min(S, come + 0.26), b), k(S, b)]      # it shoots in, past its place and back: it has weight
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

def seen(y, src, at, png, open_, base, ep=None):
    """One cheap look at the cut thing on a plain ground beside the place it was cut from, before it is used: does anything of the old place hang on it, is anything of it missing? "" when neither, else what is wrong. What could not be asked is
    not shown either. The look is asked once: a no brings the closer picture, never a second one."""
    import cv2, numpy as np
    from PIL import Image
    from whatifs import storypics as SP
    from whatifs.core import cost_mark
    from whatifs.models import ask_vision
    g = cv2.imread(src); H, W = g.shape[:2]; l, t, r, b = at; dx, dy = 0.12 * (r - l), 0.12 * (b - t); left = g[max(0, int((t - dy) * H)):int((b + dy) * H) + 1, max(0, int((l - dx) * W)):int((r + dx) * W) + 1]; im = cv2.imread(png, cv2.IMREAD_UNCHANGED); a = im[:, :, 3:] / 255.0
    lab = lambda v: cv2.cvtColor(np.uint8(v).reshape(1, -1, 3), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32); on = cv2.erode(np.uint8(im[:, :, 3] > 128), np.ones((9, 9), np.uint8)); rim = lab(im[:, :, :3][(im[:, :, 3] > 200) & (on == 0)][::7]); plain = max(((214, 224, 232), (52, 40, 32)), key=lambda c: float(np.percentile(np.linalg.norm(rim - lab(np.array(c)), axis=1), 15)) if len(rim) else 0)      # pale or dark, whichever its edge is seen best on
    right = np.uint8(np.float32(plain) * (1 - a) + im[:, :, :3] * a); fit = lambda v: (lambda s: cv2.copyMakeBorder(q := cv2.resize(v, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC), 0, 1024 - q.shape[0], 0, 768 - q.shape[1], cv2.BORDER_CONSTANT, value=plain))(min(768 / v.shape[1], 1024 / v.shape[0]))
    both = base + "_both.png"; cv2.imwrite(both, np.hstack([fit(left), fit(right)])); names = {v: k for k, v in SIDE.items()}; ask = ASK.format(what=y["what"].replace('"', "'"), cut=f" That it ends {' and '.join(names[o] for o in open_)}, where its old picture cut or hid it, is no fault." if open_ else "")
    try:
        with cost_mark(SP.MARK), Image.open(both) as v: r = ask_vision("You look at pictures for a film maker who minds every fault. Answer with JSON only.", ask, [SP._b64(v)], episode=ep)
        bad = [c for c in ("old_place", "missing") if r[c] is not False]
    except Exception as e: return f"the cut could not be looked at ({type(e).__name__})"
    return (str(r.get("wrong") or "").strip()[:100] or ("something of the old place hangs on it" if "old_place" in bad else "a piece of it is missing")) if bad else ""

def over(x, clip, files, sheet, secs, still, out, ep=None, tally=None, k=0):
    """The finished clip of a shot with its lifted things on it, written as `out`. files = the pictures of the film by shot, sheet = {figure: its sheet}, still = the shot is one picture that only the camera moves: then the camera moves
    over the things too. tally = where the looks are counted. Raises when one of them cannot be shown whole and clean: a shot shows all its lifted things or none. Each box, what the check and the look said of its cut and the picture the look saw are kept for the film's own proof file
    (storyproof.keep): there one counts how often a box was right."""
    import cv2
    from whatifs import storymask as CUT, storylayer as LAY, storypics as SP, storytake as TK
    tally = {} if tally is None else tally; one = lambda: tally.update(looked=tally.get("looked", 0) + 1); base = os.path.abspath(out)[:-4]; first = TK._frame(clip, 0.09, base + "_first.png"); pieces = []
    for i, y in enumerate(x["lifted"], 1):
        of = y["of"]; src = sheet.get(of) if isinstance(of, str) else files[of - 1]
        if not src or not os.path.exists(src): raise No(f"'{y['what']}': there is no picture to cut it from")
        def place(img, what, **k):
            one()
            try: return TK.found(img, what, ep, **k)
            except TK.SeeThrough: raise No(f"'{what[:40]}': one sees through it")
            except Exception as e: raise No(f"'{what[:40]}' was not found in the picture ({type(e).__name__})")
        told = {"shot": k, "what": y["what"], "of": of, "box": None, "check": "", "look": "", "picture": ""}; SP._count(ep).setdefault("cuts", []).append(told)
        try: told["box"] = None if isinstance(of, str) else [round(v, 3) for v in place(src, y["what"], solid=True)]
        except No as e: told["box"] = str(e); raise
        got = CUT.cut(src, told["box"], f"{base}_cut{i}.png"); told["check"] = got["why"] or "clean"; told["numbers"] = {n: round(v, 3) for n, v in got["numbers"].items() if isinstance(v, float)}
        if not got["file"]: raise No(f"'{y['what']}': {got['why']}")
        open_ = sorted({*got["open"], *([SIDE[y["hidden"]]] if y.get("hidden") else [])}); one(); bad = seen(y, src, got["at"], got["file"], open_, f"{base}_cut{i}", ep); told["look"] = bad or "whole and clean"; told["picture"] = f"{base}_cut{i}_both.png"
        if bad: raise No(f"'{y['what']}': {bad}")
        h, w = cv2.imread(got["file"], cv2.IMREAD_UNCHANGED).shape[:2]; own = not (y.get("from") or y.get("to")); spot = {c: place(first, y[c]) for c in ("from", "to") if y.get(c) and y[c] not in SPOTS}
        start, end = (_on_film(got["at"], src),) * 2 if own else (spot.get("from") or spot.get("to"), spot.get("to") or spot.get("from")); keys = way(y, w, h, open_, secs, start, end)
        pieces.append({"file": got["file"] if own else suited(got["file"], first, x.get("light"), f"{base}_lit{i}.png"), "pivot": [0.5, 0.5], "shadow": 0.0 if own else 0.34 if y["how"] == "stands" else 0.22, "keys": keys})
    LAY._piece.cache_clear(); long = max(0.2, secs)
    if still: return LAY.film({"view": [{"t": 0, "at": [0.5, 0.5], "zoom": 1.0}, {"t": long, "at": [0.5, 0.5], "zoom": 1.05}], "pieces": pieces}, first, secs + 0.1, secs + 0.1, out)
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30; p = LAY.pipe(out, fps); i = 0
    while i / fps < secs + 0.1 and (r := cap.read())[0]: p.stdin.write(LAY.frame({"view": [], "pieces": pieces}, cv2.resize(r[1], (LAY.W, LAY.H), interpolation=cv2.INTER_AREA) if r[1].shape[:2] != (LAY.H, LAY.W) else r[1], i / fps).tobytes()); i += 1
    cap.release(); p.stdin.close()
    if p.wait() or not i: raise RuntimeError("the shot could not be written")
    return out

def instead(pic, secs, k, out):
    """What a shot shows when a lifted thing could not be cut clean: the same picture, closer, the camera slowly nearer or away. Free."""
    from whatifs import storylayer as LAY
    a, b = {"at": [0.5, 0.44], "zoom": 1.28}, {"at": [0.5, 0.42], "zoom": 1.5}; a, b = (a, b) if k % 2 else (b, a); return LAY.film({"view": [{"t": 0, **a}, {"t": max(0.2, secs), **b}], "pieces": []}, pic, secs + 0.1, secs + 0.1, out)
