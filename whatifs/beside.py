"""THE CHANGED PICTURE BESIDE ITS SOURCE: what enlarging and the painting away of letters did to a painting is measured at full size, the places that differ most are shown next to what was painted there, and a no lays the source back. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027: a mended picture had another material in it than the painting (drawn tiles where a wet skin was painted), and every check saw the new picture alone. Sizing both down hides it: the places are cut out at
# the size in which the film shows them. Code only finds the places; whoever looks at the paintings anyway says whether left and right are the same thing.
from __future__ import annotations
import base64, os

from whatifs.core import log, scrub

FLOOR = 28.0         # so much of 255 a place must differ, evened over its surroundings, before anybody is asked. Measured 1 Jan 2027: clean enlargements of three paintings reach 16, a smeared line of letters 238, drawn tiles 197 to 261, airbrushed knees 84 and 140
SEEN = 1920          # the film is so wide (a phone picture so high): the size in which a place is judged
PIECE = 480          # a place is cut out so many dots wide and high at that size
MOST = 8             # places a film, the worst first
WHOLE = 0.25         # more than so much of the painting changed: the whole source comes back, not a piece of it
FACE, FACE_NEAR = 1.5, 0.15      # a place at a face counts so much more
ASK = ("\nCHANGED PLACES. The last {k} picture(s), c1 to c{k}, each show one place twice at full size: LEFT as it was painted, RIGHT after our own cleaning. For each: is the right still the same thing of the "
       "same material, as well painted as the left? It may be sharper. Not the same: another surface, blocks or tiles, a smear, streaks, a pale airbrushed spot, a dark disc or stripe, a piece that repeats. Letters that are gone are right where their place looks like what is around it. "
       'Add to your answer "changed": [{{"c": 1, "same": true}}], one entry for each.')


def source_name(path): return os.path.splitext(str(path))[0] + ".src.jpg"


def keep(raw, final):
    """The cut field as it was painted, before anything writes over it, beside the file it becomes. Never raises."""
    import cv2
    try:
        im = cv2.imread(str(raw)); return im is not None and cv2.imwrite(source_name(final), im, [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    except Exception as e: log(f"the source of a painting was not kept ({scrub(e)[:100]})", "WARN"); return False


def four(paths, size=(640, 360)):
    """Up to four paintings as one picture, two above and two below, in the places of a wide sheet's fields; a missing one stays grey."""
    import cv2, numpy as np
    w, h = size; out = np.full((2 * h, 2 * w, 3), 200, np.uint8)
    for k, path in enumerate(list(paths)[:4]):
        im = cv2.imread(str(path)) if path else None
        if im is not None: out[(k // 2) * h:(k // 2 + 1) * h, (k % 2) * w:(k % 2 + 1) * w] = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    return picture(out)


def _pair(final, src):
    import cv2
    a, b = cv2.imread(str(src)), cv2.imread(str(final))
    if a is None or b is None: return None, None
    return a, b


def _map(a, b):
    """How far the changed picture b is from its source a, place by place, in the source's own dots: another colour, or another grain in the same colour."""
    import cv2, numpy as np
    h, w = a.shape[:2]; b = b if b.shape[:2] == (h, w) else cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA); s = max(3.0, w / 220)
    A, B = a.astype(np.float32), b.astype(np.float32); soft = lambda x, k=s: cv2.GaussianBlur(x, (0, 0), k)
    colour = np.abs(soft(A, 1.5) - soft(B, 1.5)).max(axis=2)
    ga, gb = A.mean(axis=2), B.mean(axis=2); grain = np.abs(np.sqrt(np.maximum(0, soft(ga * ga) - soft(ga) ** 2)) - np.sqrt(np.maximum(0, soft(gb * gb) - soft(gb) ** 2)))
    return soft(colour) + grain


def spots(final, src, faces=(), most=3):
    """[[x, y, how much]] in parts of 1: the places of a painting that differ most from its source, the worst first; [] = it is what was painted. Never raises."""
    import numpy as np
    try:
        a, b = _pair(final, src)
        if a is None: return []
        m = _map(a, b); h, w = m.shape; up = h > w; half = max(8, round(PIECE / (SEEN / (h if up else w)) / 2)); out = []
        rank = m.copy()
        for q in faces or ():
            x0, x1, y0, y1 = [int(v) for v in ((q[0] - FACE_NEAR) * w, (q[0] + FACE_NEAR) * w, (q[1] - FACE_NEAR * w / h) * h, (q[1] + FACE_NEAR * w / h) * h)]
            rank[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] *= FACE
        rank[m < FLOOR] = 0
        for _ in range(most):
            y, x = np.unravel_index(int(np.argmax(rank)), rank.shape)
            if rank[y, x] <= 0: break
            out.append([round(float(x + .5) / w, 4), round(float(y + .5) / h, 4), round(float(rank[y, x]), 1)]); rank[max(0, y - half):y + half, max(0, x - half):x + half] = 0
        return out
    except Exception as e: log(f"a painting was not held beside its source ({scrub(e)[:100]})", "WARN"); return []


def piece(final, src, at, n=1):
    """One place twice at the size in which the film shows it: left the source, sized plainly, right what it became."""
    import cv2, numpy as np
    a, b = _pair(final, src)
    if a is None: return None
    h, w = b.shape[:2]; k = SEEN / max(h, w); size = (round(w * k), round(h * k)); fit = lambda im: cv2.resize(im, size, interpolation=cv2.INTER_AREA if im.shape[1] > size[0] else cv2.INTER_CUBIC); W, H = size
    x = min(max(0, round(at[0] * W) - PIECE // 2), max(0, W - PIECE)); y = min(max(0, round(at[1] * H) - PIECE // 2), max(0, H - PIECE)); A, B = (fit(im)[y:y + PIECE, x:x + PIECE] for im in (a, b))
    out = np.full((A.shape[0] + 36, A.shape[1] * 2 + 16, 3), 255, np.uint8); out[:A.shape[0], :A.shape[1]] = A; out[:A.shape[0], A.shape[1] + 16:] = B
    cv2.putText(out, f"c{n}:  LEFT painted  |  RIGHT cleaned", (8, A.shape[0] + 27), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA); return out


def picture(im):
    import cv2
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok: raise RuntimeError("a place could not be written")
    return ("image/jpeg", base64.b64encode(buf.tobytes()).decode())


def said_no(answer, k):
    """{number of the place: its "same" is a plain false}, or None where the answer says nothing of the places (then nobody has judged them)."""
    got = answer.get("changed") if isinstance(answer, dict) else None
    if not isinstance(got, list): return None
    out = set(); heard = set()
    for x in got:
        try: n = int(str(x.get("c")).lower().lstrip("c"))
        except (AttributeError, TypeError, ValueError): continue
        if not 1 <= n <= k or not isinstance(x.get("same"), bool): continue
        heard.add(n)
        if x["same"] is False: out.add(n)
    return out if heard else None


def back(final, src, at):
    """The source is laid back where the changed place is; more than WHOLE of the painting changed = all of it. True = the file is the painter's again there."""
    import cv2, numpy as np
    b = cv2.imread(str(final), cv2.IMREAD_UNCHANGED); a = cv2.imread(str(src))
    if a is None or b is None: return False
    m = _map(a, b[..., :3]) > FLOOR / 2; h, w = m.shape; H, W = b.shape[:2]; plain = a if (h, w) == (H, W) else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
    if m.mean() <= WHOLE:
        _n, lab = cv2.connectedComponents(np.uint8(m)); mine = lab[min(h - 1, int(at[1] * h)), min(w - 1, int(at[0] * w))]; k = max(5, w // 100) | 1
        m = cv2.dilate(np.uint8((lab == mine) & m), np.ones((k, k), np.uint8)) if mine else np.ones((h, w), np.uint8)
        soft = np.clip(cv2.GaussianBlur(cv2.resize(m.astype(np.float32), (W, H)), (0, 0), max(1.0, W / 400)), 0, 1)[..., None]; new = np.uint8(b[..., :3] * (1 - soft) + plain * soft + .5)
    else: new = plain
    b = b.copy(); b[..., :3] = new; part = str(final) + ".back.png"
    if not cv2.imwrite(part, b): return False
    os.replace(part, str(final)); return True
