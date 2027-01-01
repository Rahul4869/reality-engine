"""coverquiet.py - a crowded cover made quieter by our own code, Rs 0, by LIGHT and never by blur: everybody with a face, what he holds, the impossible thing and the word stay as they are; the light behind and round them comes down, every line stays. See docs/CURRENT/SYSTEM.md."""
# Decided on film one's two covers, 1 Jan 2027, looked at 168 points wide beside the originals. Softening the ground was tried first and thrown away: an army became brown fog, a lit town was gone, and the number for small things praised it.
# So the unrest only says WHERE this is tried; what it must do is measured otherwise: the ground keeps LINES of its detail at phone size, and the faces stand out more than before. Colour stays whole: with less of it gold turned grey.
from __future__ import annotations

import os

from whatifs.core import log, scrub

PHONE = 168                    # the longer side of a thumbnail on a phone
DARK_L = 20.0                  # lightness (0 to 100) under which a dot counts as black
DOWN, FULL = .34, .30          # the broad light behind and round what is kept comes down by so much near it, and by this share of that far away
NEAR, BROAD, FINE = .23, .023, 1.06      # how far "near" goes and how wide the broad light is (shares of the longer side); the lines are laid back so strong
LINES = .90                    # so much of the ground's detail is still there at phone size
MORE = 4.0                     # so many steps of lightness the faces stand out more from what is round them, else nothing was won: 5.7 on the cover where the eye saw a gain, 3.0 on the one where it saw none
BLACK = 40.0                   # of a hundred dots so many may be black after it
SHARP = .97                    # so much of its sharpness a face keeps at least
OTHERS, FACES = 4, 8           # so many of each are read from the look
ASK = ('Say also "at" for each: where things stand in that picture alone, every box as [left, top, right, bottom] from 0 to 100 of its width and height: hero (our hero, all of him that is seen and what he holds), '
       'others (a list: each other being who is near enough that one reads his face, all of him and what he holds, never a crowd behind), faces (a list: each of these faces, the hero\'s too), '
       'thing (the one impossible thing, or null), word (all the big letters together, or null).\n')
SHARE = (.06, .80)             # of a Short's frame the figures take so much, else the cut is not the figures


def numbers(im):
    """(unrest, dark) of a PIL picture as a phone shows it: light steps from dot to dot, across and down; and how many of a hundred dots are black."""
    import cv2, numpy as np
    from PIL import Image
    W, H = im.size; size = (PHONE, 94) if W >= H else (94, PHONE)
    L = cv2.cvtColor(np.asarray(im.convert("RGB").resize(size, Image.LANCZOS), np.float32) / 255.0, cv2.COLOR_RGB2LAB)[..., 0]
    return round(float(np.abs(np.diff(L, axis=1)).mean() + np.abs(np.diff(L, axis=0)).mean()), 1), round(float((L < DARK_L).mean() * 100), 1)


def places(said):
    """{hero, thing, word: box; others, faces: [boxes]} out of the look's answer, as shares; what cannot be read is left out."""
    def box(v):
        try: a, b, c, d = (min(1.0, max(0.0, float(x) / 100.0)) for x in v)
        except (TypeError, ValueError): return None
        return (round(a, 4), round(b, 4), round(c, 4), round(d, 4)) if c - a > .02 and d - b > .02 else None
    if not isinstance(said, dict): return {}
    out = {k: b for k in ("hero", "thing", "word") if (b := box(said.get(k)))}
    for k, most in (("others", OTHERS), ("faces", FACES)):
        if got := [b for v in (said.get(k) if isinstance(said.get(k), list) else ()) if (b := box(v))][:most]: out[k] = got
    return out


# ------------------------------------------------------------------ what stays as it is
def _cut(pic, shape, box, out):
    """Where the thing in `box` (None = what the picture shows) stands, by the cutter, over the whole picture: 0 or 1; None = no clean cut."""
    import cv2, numpy as np
    from whatifs import storymask as MASK
    got = MASK.cut(pic, box, out)
    if not got.get("file"): return None
    a = np.uint8(cv2.imread(got["file"], cv2.IMREAD_UNCHANGED)[:, :, 3] > 60); os.remove(got["file"]); H, W = shape[:2]; m = np.zeros((H, W), np.uint8)
    x, y = int(round(got["at"][0] * W)), int(round(got["at"][1] * H)); a = a[:H - y, :W - x]; m[y:y + a.shape[0], x:x + a.shape[1]] = a
    return m


def _oval(shape, box, more=1.0):
    import cv2, numpy as np
    H, W = shape[:2]; m = np.zeros((H, W), np.uint8); l, t, r, b = box
    cv2.ellipse(m, (int((l + r) * W / 2), int((t + b) * H / 2)), (max(1, int((r - l) * W / 2 * more)), max(1, int((b - t) * H / 2 * more))), 0, 0, 360, 1, -1); return m


def _plain(shape, box):
    import numpy as np
    H, W = shape[:2]; m = np.zeros((H, W), np.uint8); m[int(box[1] * H):int(box[3] * H) + 1, int(box[0] * W):int(box[2] * W) + 1] = 1; return m


def _melt(m, wide):
    """A box or an oval kept whole, its edge melted outwards over `wide` of the longer side: no straight line of light round a figure or a word (seen on a cover of ours, 1 Jan 2027)."""
    import cv2, numpy as np
    s = max(1.0, wide * max(m.shape[:2])); k = 2 * int(2 * s) + 1
    return np.where(m > 0, 1.0, cv2.GaussianBlur(cv2.dilate(m, np.ones((k, k), np.uint8)).astype(np.float32), (0, 0), s))


# ------------------------------------------------------------------ the light
def _lower(g, kept):
    """The picture with the broad light outside `kept` lower, most of all near it; its lines are laid back whole. What is kept lends the ground no light."""
    import cv2, numpy as np
    side = max(g.shape[:2]); m = cv2.GaussianBlur(kept.astype(np.float32), (0, 0), max(.6, .0009 * side)); lab = cv2.cvtColor(g.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); L = lab[..., 0]; w = 1 - m + 1e-3
    broad = cv2.GaussianBlur(L * w, (0, 0), BROAD * side) / cv2.GaussianBlur(w, (0, 0), BROAD * side); far = cv2.distanceTransform(np.uint8(kept == 0), cv2.DIST_L2, 5) / side
    lab[..., 0] = np.clip(broad * (1 - DOWN * (FULL + (1 - FULL) * np.exp(-(far / NEAR) ** 2))) + (L - broad) * FINE, 0, 100); new = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR), 0, 1) * 255
    return np.clip(new * (1 - m[..., None]) + g * m[..., None] + .5, 0, 255).astype(np.uint8)


def _phone(x):
    import cv2
    H, W = x.shape[:2]; return cv2.resize(x, (PHONE, round(PHONE * H / W)) if W >= H else (round(PHONE * W / H), PHONE), interpolation=cv2.INTER_AREA)


def _lines(a, b, kept):
    """How much of the ground's detail picture b still has at phone size, as a share of picture a's."""
    import cv2, numpy as np
    fine = lambda g: (lambda x: np.abs(np.diff(x, axis=1))[:-1] + np.abs(np.diff(x, axis=0))[:, :-1])(cv2.cvtColor(_phone(g), cv2.COLOR_BGR2GRAY).astype(np.float32))
    ground = _phone(1 - kept.astype(np.float32))[:-1, :-1] > .9; return float(fine(b)[ground].mean() / max(1e-3, fine(a)[ground].mean())) if ground.any() else 0.0


def _stand_out(g, kept, rounds):
    """How much lighter the faces are than the ground round them, at phone size: the mean over the faces. Where the melted edge of a whole box (_melt) covers all that is near a face, the nearest ground beyond it is read: else nothing was ever read there and the cover always stayed."""
    import cv2, numpy as np
    L = cv2.cvtColor(_phone(g).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0]; free = _phone(1 - kept.astype(np.float32)) > .9; out = []
    for m in rounds:
        face = _phone(m.astype(np.float32)) > .5; ring = next((r for k in (25, 41, 57) if (r := (cv2.dilate(np.uint8(face), np.ones((k, k), np.uint8)) > 0) & free).any()), free & False)
        if face.any() and ring.any(): out.append(abs(float(L[face].mean()) - float(L[ring].mean())))
    return sum(out) / len(out) if out else 0.0


def _lost(a, b, rounds):
    """Did one of the faces (masks) lose sharpness from picture a to picture b?"""
    import cv2, numpy as np
    fine = lambda g: np.abs(cv2.Laplacian(cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F))
    x, y = fine(a), fine(b); return any(m.any() and y[m > 0].mean() < SHARP * x[m > 0].mean() for m in rounds)


def _made(g, kept, rounds, out):
    """The quieter picture as the file `out`, or "": a face or the ground lost its lines, the faces do not stand out more, or it became black."""
    import cv2
    from PIL import Image
    new = _lower(g, kept)
    if _lost(g, new, rounds) or _lines(g, new, kept) < LINES or _stand_out(new, kept, rounds) - _stand_out(g, kept, rounds) < MORE: return ""
    dark = lambda x: numbers(Image.fromarray(cv2.cvtColor(x, cv2.COLOR_BGR2RGB)))[1]
    if dark(new) > max(BLACK, dark(g)): return ""
    cv2.imwrite(out, new, [cv2.IMWRITE_JPEG_QUALITY, 95]); return out


def _heads(g):
    """The faces of our round-headed people that code finds, as boxes."""
    from whatifs import headseen as HS
    H, W = g.shape[:2]; return [(x - r * H / W, y - r, x + r * H / W, y + r) for x, y, r, seen in HS.heads(g) if seen]


# ------------------------------------------------------------------ the two doors
def cover(path, at, out, word=True):
    """A long film's cover made quieter into `out`; "" = the cover stays (its people or its word are not known by place, or _made says no). at = places(). Never raises."""
    import cv2, numpy as np
    try:
        at = at or {}
        if not at.get("hero") or not at.get("faces") or word and not at.get("word"): return ""
        g = cv2.imread(path); tmp = out + ".cut.png"; kept = []
        for box in [at["hero"], *at.get("others", ()), *([at["thing"]] if at.get("thing") else ())]:
            m = _cut(path, g.shape, box, tmp); kept.append(_melt(_plain(g.shape, box), .03) if m is None else m)      # no clean cut: the whole box stays as it is, without an edge
        faces = [*at["faces"], *_heads(g)]; rounds = [_oval(g.shape, b) for b in faces]; kept += [_melt(_oval(g.shape, b, 1.1), .015) for b in faces] + ([_melt(_plain(g.shape, at["word"]), .015)] if at.get("word") else [])
        return _made(g, np.maximum.reduce(kept), rounds, out)
    except Exception as e: log(f"a cover could not be made quieter ({scrub(e)[:160]}): it stays as it is", "WARN"); return ""


def frame(path, most):
    """A Short's cover picture before its words: made quieter where it is above `most`, round the figures the cutter finds alone and every face of ours; else the same path. Where no face of ours is found nothing is done. Never raises."""
    import cv2, numpy as np
    from PIL import Image
    try:
        with Image.open(path) as im: before = numbers(im)[0]
        if before <= most: return path
        g = cv2.imread(path); out = os.path.splitext(path)[0] + "_quiet.jpg"; who = _cut(path, g.shape, None, out + ".cut.png")
        faces = _heads(g)
        if who is None or not faces or not SHARE[0] <= float(who.mean()) <= SHARE[1]: return path
        return _made(g, np.maximum.reduce([who] + [_melt(_oval(g.shape, b, 1.1), .015) for b in faces]), [_oval(g.shape, b) for b in faces], out) or path
    except Exception as e: log(f"a Short's cover could not be made quieter ({scrub(e)[:160]}): it stays as it is", "WARN"); return path
