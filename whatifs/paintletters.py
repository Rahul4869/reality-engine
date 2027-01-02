"""FALSE LETTERS OUT: where the paid look at a painted sheet says writing stands in a field, the box is filled from the picture around it, free, before anything uses the field; a box over a face is left alone and told. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import math, os, re, warnings

from whatifs.core import log, scrub

ASK = ' Also "letters": a list per picture of tight boxes [x0,y0,x1,y1] (parts of 1) round painted letters or writing, [] if none; never a fault. Not clear words, three at most, on a sign, note or clock of the story.'
RED_ASK = ' Also "red": a list per picture of [x,y,r] (middle and radius, parts of 1) of each small red spot, drop or smear on bare skin that could be taken for blood (not lips, cloth, hair or a red light), [] if none; never a fault.'
ONE_MOST, MOST = 0.12, 0.25      # one box, and all boxes of a field together, cover at most this much of it: more is no line of letters
BOXES_MOST = 8
RED_MOST = 0.09      # a spot larger than this (radius, parts of the width) is no spot: left and told
NEAR = 0.15          # a face named by its middle point reaches so much of the field's width round it
ONLY = re.compile(r"\b(?:letters?|lettering|writing|written|inscriptions?|captions?|gibberish|text)\b", re.I)
MORE = re.compile(r"\b(?:faces?|heads?|hands?|fingers?|eyes?|arms?|legs?|body|missing|absent|gone|nobody|broken|melted|somebody|someone|person|people|another|different|instead|child|children|childish|kids?|no|not)\b", re.I)      # whole words: "nonsense" is no "no"


def only_letters(fault, names=()):
    """Does the look's fault name writing and nothing else (nobody of `names`, no face, hand or lack)? Such a picture is never thrown away or painted again."""
    text = str(fault or ""); who = [w[-1] for w in (str(n).split() for n in names or ()) if w]
    return bool(ONLY.search(text)) and not MORE.search(text) and not any(re.search(rf"\b{re.escape(w)}\b", text, re.I) for w in who)


RED = re.compile(r"\b(?:red|blood|bloody|bleeding|bloodstain(?:s|ed)?)\b", re.I)
REAL = re.compile(r"\b(?:missing|absent|gone|nobody|broken|melted|melts|six|extra|third|two heads|another|different|instead|deformed|twisted|fused|fingers?|no|not|childish|kids?|child|eyeless|eyes?)\b", re.I)      # a second fault beside the red one


def only_red(fault):
    """Does the look's fault name a red spot that reads as blood and nothing else? It is recoloured, free: such a picture is never thrown away or painted again."""
    text = str(fault or ""); return bool(RED.search(text)) and not REAL.search(text)


def spots(said):
    """One picture's red spots as the look named them, each as (x0, y0, x1, y1, "red") in parts of 1: kept with the letters' boxes, so that they are laid again wherever those are."""
    if isinstance(said, list) and len(said) == 3 and all(isinstance(x, (int, float)) for x in said): said = [said]
    out = []
    for q in said if isinstance(said, list) else []:
        try: x, y, r = (float(v) for v in q[:3])
        except (TypeError, ValueError): continue
        if not all(map(math.isfinite, (x, y, r))) or not (0 <= x <= 1 and 0 <= y <= 1 and 0 < r <= RED_MOST) or len(out) >= BOXES_MOST: continue
        out.append((x - r, y - r, x + r, y + r, "red"))
    return out


def _paler(rgb, solid, q):
    """One red spot made a pale orange-brown smear, its own light and dark kept: only dots clearly redder than the skin round them are changed. False = it cannot be done cleanly (the skin round it is as red, or nothing red is there): nothing is changed."""
    import cv2, numpy as np
    h, w = solid.shape; cx, cy, r = (q[0] + q[2]) / 2 * w, (q[1] + q[3]) / 2 * h, max(4.0, (q[2] - q[0]) / 2 * w)
    x0, y0, x1, y1 = max(0, int(cx - 2.6 * r)), max(0, int(cy - 2.6 * r)), min(w, int(cx + 2.6 * r) + 1), min(h, int(cy + 2.6 * r) + 1)
    here, ok = rgb[y0:y1, x0:x1], solid[y0:y1, x0:x1]; yy, xx = np.mgrid[y0:y1, x0:x1]; far = np.hypot(xx - cx, yy - cy) / r
    lab = cv2.cvtColor(here.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); ring = ok & (far > 1.7) & (lab[..., 0] > 22)
    if ring.sum() < 20: return False
    skin = np.median(lab[ring], axis=0); hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])); red = ok & (far <= 1.6) & (lab[..., 1] > skin[1] + 11) & (lab[..., 1] > 26) & (hue < 48)
    if red.sum() < 6 or (ring & (lab[..., 1] > skin[1] + 11) & (hue < 48)).sum() > .25 * ring.sum(): return False      # red runs on past the spot: cloth, a mouth or a red light, no spot
    m = cv2.dilate(red.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(.8, r * .05)); m[~ok] = 0
    new = lab.copy(); mid = float(np.median(lab[..., 0][red])); new[..., 0] = np.clip(.9 * skin[0] + .35 * (lab[..., 0] - mid), 0, 100); new[..., 1] = min(20.0, skin[1] + 4); new[..., 2] = max(30.0, skin[2] + 6)      # the colour of what is eaten, never of blood
    out = lab * (1 - m[..., None]) + new * m[..., None]; here[ok] = np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)[ok]
    return True


def boxes(said):
    """One picture's boxes as the look named them, in parts of 1: clamped; nonsense and anything too large is left out."""
    if isinstance(said, list) and len(said) == 4 and all(isinstance(x, (int, float)) for x in said): said = [said]
    out, had = [], 0.0
    for b in said if isinstance(said, list) else []:
        if isinstance(b, dict): b = [b.get(k) for k in ("x0", "y0", "x1", "y1")]
        try: q = [float(x) for x in b]
        except (TypeError, ValueError): continue
        if len(q) != 4 or not all(math.isfinite(x) and -0.05 <= x <= 1.05 for x in q): continue
        x0, y0, x1, y1 = (min(1.0, max(0.0, x)) for x in q)
        area = max(0.0, x1 - x0) * max(0.0, y1 - y0)
        if x1 <= x0 or y1 <= y0 or area > ONE_MOST or had + area > MOST or len(out) >= BOXES_MOST: continue
        had += area; out.append((x0, y0, x1, y1))
    return out


def _side(rgb, solid, ys, xs, axis):
    """The colours along one side of a box, from the three lines just outside it (only where the picture is solid), evened; None = nothing there."""
    import cv2, numpy as np
    s = rgb[ys, xs].astype(np.float32)
    if not s.size: return None
    s[~solid[ys, xs]] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning); line = np.nanmedian(s, axis=axis)
    ok = ~np.isnan(line[:, 0])
    if not ok.any(): return None
    at = np.arange(len(line)); line = np.stack([np.interp(at, at[ok], line[ok, c]) for c in range(3)], 1)
    return cv2.medianBlur(line.round().astype(np.uint8)[:, None], 5)[:, 0].astype(np.float32) if len(line) >= 5 else line.astype(np.float32)


def _patch(rgb, solid, box):
    """The box painted over from its four sides (a Coons patch): flat colour and a soft slope come out exactly, a straight line that crosses it runs on. Only solid dots are written."""
    import numpy as np
    x0, y0, x1, y1 = box; h, w = solid.shape; X, Y = slice(x0, x1), slice(y0, y1)
    T = _side(rgb, solid, slice(max(0, y0 - 3), y0), X, 0); B = _side(rgb, solid, slice(y1, min(h, y1 + 3)), X, 0)
    L = _side(rgb, solid, Y, slice(max(0, x0 - 3), x0), 1); R = _side(rgb, solid, Y, slice(x1, min(w, x1 + 3)), 1)
    T, B, L, R = T if T is not None else B, B if B is not None else T, L if L is not None else R, R if R is not None else L
    u = np.linspace(0, 1, x1 - x0 + 2, dtype=np.float32)[1:-1][None, :, None]; v = np.linspace(0, 1, y1 - y0 + 2, dtype=np.float32)[1:-1][:, None, None]
    if T is not None and L is not None:
        c00, c10, c01, c11 = (T[0] + L[0]) / 2, (T[-1] + R[0]) / 2, (B[0] + L[-1]) / 2, (B[-1] + R[-1]) / 2
        new = (1 - v) * T[None] + v * B[None] + (1 - u) * L[:, None] + u * R[:, None] - ((1 - u) * (1 - v) * c00 + u * (1 - v) * c10 + (1 - u) * v * c01 + u * v * c11)
    elif T is not None: new = (1 - v) * T[None] + v * B[None]
    elif L is not None: new = (1 - u) * L[:, None] + u * R[:, None]
    else: return False
    here = rgb[Y, X]; here[solid[Y, X]] = np.clip(new + .5, 0, 255).astype(np.uint8)[solid[Y, X]]
    return True


def fill(path, found, faces=()):
    """Fill the boxes `found` (parts of 1) of one field file; a box that touches a face (a point or a box, parts of 1) is left. Returns (the boxes filled, how many were left)."""
    import cv2, numpy as np
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED) if found else None
    if im is None or im.ndim != 3 or im.shape[2] not in (3, 4): return [], 0
    h, w = im.shape[:2]; rgb = im[..., :3]      # a view: writing it writes the picture, the clear part's alpha stays
    solid = im[..., 3] > 128 if im.shape[2] == 4 else np.ones((h, w), bool)
    near = [(f[0] - NEAR, f[1] - NEAR * w / h, f[0] + NEAR, f[1] + NEAR * w / h) if len(f) == 2 else f for f in faces or ()]
    done, left = [], 0
    for q in found:
        if len(q) > 4:      # a red spot: recoloured where it is, a face is just where it lies
            if _paler(rgb, solid, q): done.append(q)
            else: left += 1
            continue
        x0, y0, x1, y1 = int(q[0] * w), int(q[1] * h), int(math.ceil(q[2] * w)), int(math.ceil(q[3] * h))
        pad = max(6, min(24, round(.3 * min(x1 - x0, y1 - y0))))      # a look's box is rarely tight: a few dots more
        px = (max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad))
        if any(px[0] < f[2] * w and f[0] * w < px[2] and px[1] < f[3] * h and f[1] * h < px[3] for f in near): left += 1
        elif _patch(rgb, solid, px): done.append(q)
    if done and not cv2.imwrite(path, im): return [], left
    return done, left


def clean(files, said, faces=(), sheet="", ep="", red=None):
    """The look's answer "letters" (one list a picture) laid on the field files it saw: {file name: the boxes filled}. An answer that does not fit changes nothing; never raises."""
    done = {}
    for i, path in enumerate(files if isinstance(said, list) and len(said) == len(files) else ()):
        name = os.path.basename(str(path))
        try: filled, left = fill(str(path), boxes(said[i]), faces[i] if i < len(faces) else ())
        except Exception as e:
            log(f"painted sheet {sheet}: the letters in {name} stay ({scrub(e)[:100]})", "WARN", ep); continue
        if filled:
            done[name] = filled; log(f"painted sheet {sheet}: false letters in {name} filled from the picture around them ({len(filled)} place(s))", "INFO", ep)
        if left: log(f"painted sheet {sheet}: letters over a face in {name} are left as painted ({left} place(s))", "INFO", ep)
    for path, one in zip(files, red if isinstance(red, list) and len(red) == len(files) else ()):
        name = os.path.basename(str(path)); there = spots(one)
        try: pale, left = fill(str(path), there)
        except Exception as e:
            log(f"painted sheet {sheet}: a red spot in {name} stays ({scrub(e)[:100]})", "WARN", ep); continue
        if pale: done[name] = [*done.get(name, ()), *pale]; log(f"painted sheet {sheet}: {len(pale)} red spot(s) on skin in {name} made pale by our own program, nothing is painted again", "INFO", ep)
        if left: log(f"painted sheet {sheet}: {left} red spot(s) on skin in {name} could not be made pale cleanly: the painting stays, a note", "WARN", ep)
    return done


def lies(before, after):
    """Where `after`, a cut-away view of `before`, lies in it: (x, y); None when it is no view of it."""
    import numpy as np
    y, rest = divmod(after.__array_interface__["data"][0] - before.__array_interface__["data"][0], before.strides[0]); x = rest // before.strides[1]
    h, w = after.shape[:2]
    return (x, y) if y >= 0 and x >= 0 and np.array_equal(before[y:y + h, x:x + w], after) else None


def clean_sheet(path, fields, done, sheet="", ep=""):
    """The same boxes filled in the sheet picture itself (the sheet of the people goes with every later order): fields = cut's records, each with "at" = [x, y, w, h] in the sheet's dots. True = the file was changed."""
    try:
        from PIL import Image
        with Image.open(path) as im: W, H = im.size
        there = []
        for f in fields:
            at = f.get("at")
            for q in done.get(os.path.basename(str(f.get("file"))), ()) if at else ():
                x, y, w, h = at; there.append(((x + q[0] * w) / W, (y + q[1] * h) / H, (x + q[2] * w) / W, (y + q[3] * h) / H, *q[4:]))
        return bool(there) and bool(fill(path, there)[0])
    except Exception as e:
        log(f"painted sheet {sheet}: its own picture keeps its letters ({scrub(e)[:100]})", "WARN", ep); return False
