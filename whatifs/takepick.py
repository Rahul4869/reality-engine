"""The sorter of machine-made clips: it looks at a finished take by code alone and says no only to what is surely broken, so that the machine makes it again while it is still up. See docs/CURRENT/SYSTEM.md."""
# It runs alone on the clip machine (whatifs/cloud_motion.py `_sift`; laid beside it by whatifs/freemotion.py): numpy and OpenCV, nothing of the pipeline, no model, no network. cloud_motion.fault has looked before
# it (short, flat, frozen, dark), the look of the desk (whatifs/paintalive.py) comes after it and decides. Doubt is a yes with a word in "why".
from __future__ import annotations
import re
import cv2, numpy as np

STILL, CUT = 0.6, 38.0            # paintalive's own two lines, by its own way of counting: what it would refuse at home is refused here, where another try costs seconds and no second start
EVERY, AREA = 3, 102_000          # eight pictures a second are read, each of so many points (427 x 240)
RISE, SAME = 0.5, (0.8, 1.25)     # somebody stands up: the head ends so many of its own heights higher and has kept its size (who comes nearer grows)
LETTERS_S, MARKS, FIELD = 0.5, 3, (0.001, 0.05)      # letters: so long the field stands, so many dark marks in it, its share of the picture
SKIN = ((8, 60, 186), (18, 170, 255))                 # the faces our painter paints (hue, colour, light); a grey scene and a dark face have none: nothing is said of them
UP = re.compile(r"\b(?:st[ao]nds? up|standing up|(?:gets?|getting|comes?|jumps?|leaps?|back) (?:up|(?:on|to) (?:his|her|their|its) feet)|ris(?:es?|ing)|climbs?|straightens?|straightening|(?:him|her|it|them)sel(?:f|ves) up|"
                r"floats?|flies|fly|flying|soars?|(?:lifts?|lifted|raises?|raised|pulls?|pulled|carr(?:y|ies)) (?:him|her|them|the (?:girl|boy|child|man|woman))|taller)\b", re.I)      # the order itself sends somebody up


def _round(n): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))

def _read(path, every=EVERY):
    """(its pictures, small, every so many; pictures a second of the file; how many the file has)."""
    cap = cv2.VideoCapture(str(path)); fps = float(cap.get(cv2.CAP_PROP_FPS) or 0) or 24.0; every = max(1, round(every * fps / 24)); out, n = [], 0      # a clip of sixty pictures a second is read no denser
    while cap.grab():
        if n % every == 0:
            ok, f = cap.retrieve()
            if not ok: break
            k = (AREA / (f.shape[0] * f.shape[1])) ** 0.5; out.append(cv2.resize(f, (round(f.shape[1] * k), round(f.shape[0] * k)), interpolation=cv2.INTER_AREA) if k < 1 else f)
        n += 1
    cap.release(); return out, fps / every, n / fps

def _steps(v): s = [cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32) for f in v]; return max(float(np.abs(x - s[0]).mean()) for x in s), [float(np.abs(b - a).mean()) for a, b in zip(s, s[1:])]


def _heads(f):
    """(x, y, size) of every round, skin-coloured thing."""
    m = cv2.inRange(cv2.cvtColor(f, cv2.COLOR_BGR2HSV), *SKIN); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, _round(5)), cv2.MORPH_OPEN, _round(7)); _n, _l, s, c = cv2.connectedComponentsWithStats(m)
    return [(float(c[i][0]), float(c[i][1]), float(w * h) ** 0.5) for i, (_x, _y, w, h, a) in enumerate(s) if i and a >= 0.0018 * m.size and 0.65 < w / h < 1.5 and a > 0.6 * w * h]

def _rises(v, rate):
    """The second in which somebody who was there from the start, and is seen nearly all the time, goes up for good; None = nobody does."""
    tracks = []
    for i, f in enumerate(v):
        for h in _heads(f):
            far = lambda t: float(np.hypot(h[0] - t[-1][1], h[1] - t[-1][2])); t = min((t for t in tracks if i - 4 <= t[-1][0] < i and far(t) < 0.7 * h[2] and 0.65 < h[2] / t[-1][3] < 1.5), key=far, default=None)
            if t: t.append((i, *h))
            else: tracks.append([(i, *h)])
    for t in (np.array(t) for t in tracks if t[0][0] <= 2 and len(t) >= max(9, 0.6 * len(v))):
        y, size = np.median(t[:3, 2]), np.median(t[:3, 3]); up = (y - t[:, 2]) / size; end = float(np.median(up[-max(4, len(up) // 4):]))
        if end < RISE or not SAME[0] < np.median(t[-4:, 3]) / size < SAME[1]: continue
        a, b = (cv2.cvtColor(v[k], cv2.COLOR_BGR2GRAY).astype(np.float32) for k in (0, -1)); (_x, down), sure = cv2.phaseCorrelate(a, b, cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))
        if sure > 0.1 and -down > 0.3 * end * size: continue                          # the whole picture went up with the head: the camera
        return float(t[int(np.argmax(up > 0.25 * end))][0]) / rate
    return None


def _letters(v, rate):
    """The second from which a white field with a dark line round it and marks in it stands where nothing white was (a speech bubble, a sign: no order wants letters); None = there is none."""
    hs = [cv2.cvtColor(f, cv2.COLOR_BGR2HSV) for f in v]; white = [cv2.inRange(h, (0, 0, 216), (180, 44, 255)) for h in hs]; was = cv2.dilate(white[0], _round(9)) if v else None; n = max(2, round(LETTERS_S * rate))
    for i in range(n, len(v)):
        q = cv2.bitwise_and(cv2.bitwise_and(white[i], white[i - n // 2]), cv2.bitwise_and(white[i - n], cv2.bitwise_not(was))); _n, lab, s, _c = cv2.connectedComponentsWithStats(q)
        for k in range(1, len(s)):
            x, y, w, h, a = s[k]
            if not FIELD[0] * q.size <= a <= FIELD[1] * q.size or not 0.5 < w / h < 4: continue
            X, Y = max(0, x - 6), max(0, y - 6); m = (lab[Y:y + h + 6, X:x + w + 6] == k).astype(np.uint8); c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
            if cv2.contourArea(c) < 0.8 * cv2.contourArea(cv2.convexHull(c)): continue
            full = cv2.drawContours(np.zeros_like(m), [c], -1, 1, -1); light = hs[i][Y:y + h + 6, X:x + w + 6, 2]; ring = (cv2.dilate(full, _round(9)) > 0) & (cv2.dilate(full, _round(3)) == 0)
            marks = ((light < 150) & (cv2.erode(full, _round(3)) > 0)).astype(np.uint8)
            if float((light[ring] < 110).mean()) >= 0.35 and sum(z[4] >= 3 for z in cv2.connectedComponentsWithStats(marks)[2][1:]) >= MARKS: return (i - n) / rate
    return None


def code(path, kind):
    """{"ok", "why": [short words], "good_s": the second up to which it is good} of one take. kind = the order's small dict, read of it: "words" (what was ordered), "stays" (true = nobody in it may stand up)."""
    kind = kind or {}; v, rate, secs = _read(path)
    if len(v) < 2: return {"ok": True, "why": ["not read"], "good_s": 0.0}                # what cannot be read here says nothing about the clip
    off, step = _steps(v)
    if off < STILL * 4 or max(step) > CUT:                                               # only now every picture is read, as the desk does
        every, r, _s = _read(path, 1); off, step = _steps(every)
        if off < STILL * 4: return {"ok": False, "why": ["still"], "good_s": 0.0}
        if max(step) > CUT: return {"ok": False, "why": ["cut"], "good_s": round((int(np.argmax(step)) + 1) / r, 2)}
    no, doubt, at = [], [], [secs]; words = str(kind.get("words") or "")
    if (s := _letters(v, rate)) is not None: no.append("letters"); at.append(s)
    if (s := _rises(v, rate)) is not None:
        if kind.get("stays") or (words and not UP.search(words)): no.append("somebody stands up"); at.append(s)
        elif not words: doubt.append("a head goes up, no order to hold it against"); at.append(s)
    return {"ok": not no, "why": no + doubt, "good_s": round(min(at), 2)}
