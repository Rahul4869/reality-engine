"""The sorter of machine-made clips: it looks at a finished take by code alone and says no only to what is surely broken, so that the machine makes it again while it is still up. See docs/CURRENT/SYSTEM.md."""
# It runs alone on the clip machine (whatifs/cloud_motion.py `_sift`; laid beside it by whatifs/freemotion.py): numpy and OpenCV, nothing of the pipeline, no model, no network. cloud_motion.fault has looked before
# it (short, flat, frozen, dark), the look of the desk (whatifs/paintalive.py) comes after it and decides. Doubt is a yes with a word in "why".
# ITS EXAM (1 Jan 2027, real takes judged by eye first): on the 33 it was not tuned on it refused 0 of 26 sound ones and caught 1 of 7 broken ones; on the 37 it was tuned on 0 of 31 and 2 of 6. So its no can be
# trusted and its yes proves nothing: who sits down, a speech bubble without clear letters, a second head, a hat or hand that grows, a deed not done are not seen here. They are the judge's (paintalive.look).
from __future__ import annotations
import re
import cv2, numpy as np

STILL, CUT = 0.6, 38.0            # paintalive's own two lines, by its own way of counting: what it would refuse at home is refused here, where another try costs seconds and no second start
EVERY, AREA = 3, 102_000          # eight pictures a second are read, each of so many points (427 x 240)
RISE, SAME = 0.5, (0.8, 1.25)     # somebody stands up: the head ends so many of its own heights higher and has kept its size (who comes nearer grows)
LETTERS_S, MARKS, FIELD = 0.5, 3, (0.001, 0.05)      # letters: so long the field stands, so many dark marks in it, its share of the picture
SKIN = ((8, 60, 186), (18, 170, 255))                 # the faces our painter paints (hue, colour, light); a grey scene and a dark face have none: nothing is said of them
GONE, LEFT, PART = 0.012, 0.18, 0.006      # what stood in the painting is gone: parts of one colour (each at least PART of the picture), less than LEFT of them still near their place at the end, GONE of the picture together
MOVED, LIGHT = 0.5, 8.0            # ... and nowhere else one new piece of that colour half as big (then it went there); a picture that is so much lighter or darker as a whole (of 100) is not judged by its colours
AWAY = re.compile(r"\b(?:vanish\w*|disappear\w*|gone|(?:goes|go|going) out|burst\w*|fall\w*|drop\w*|sinks?|sinking|leaves|away|blow\w*|melt\w*|breaks?|broke\w*|shatter\w*|collaps\w*|dives?|slips?|rush\w*|throws?|hurls?|"
                  r"takes? off|puts? (?:down|away)|walks?|runs?|lands?)\b", re.I)      # the order itself takes something away or sends somebody elsewhere
UP = re.compile(r"\b(?:st[ao]nds? up|standing up|(?:gets?|getting|comes?|jumps?|leaps?|back) (?:up|(?:on|to) (?:his|her|their|its) feet)|ris(?:es?|ing)|climbs?|straightens?|straightening|(?:him|her|it|them)sel(?:f|ves) up|"
                r"floats?|flies|fly|flying|soars?|(?:lifts?|lifted|raises?|raised|pulls?|pulled|carr(?:y|ies)) (?:him|her|them|the (?:girl|boy|child|man|woman))|taller|(?:push|pull|lift|rais|heav|draw)\w*[^.]{0,40} up(?:wards?)?)\b", re.I)      # the order itself sends somebody up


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

def _eyes(f, x, y, size):
    """Two dark marks or more in the middle of it, each whole: a face. The gaps between fingers run to its edge."""
    a = int(0.36 * size); q = f[max(0, int(y) - a):int(y) + a + 1, max(0, int(x) - a):int(x) + a + 1]
    return q.size > 0 and sum(z[4] >= 2 and z[0] > 0 and z[1] > 0 and z[0] + z[2] < q.shape[1] and z[1] + z[3] < q.shape[0] for z in cv2.connectedComponentsWithStats((q.max(2) < 110).astype(np.uint8))[2][1:]) >= 2

def _rises(v, rate):
    """The second in which somebody who was there from the start, and is seen nearly all the time, goes up for good; None = nobody does."""
    tracks = []
    for i, f in enumerate(v):
        for h in _heads(f):
            far = lambda t: float(np.hypot(h[0] - t[-1][1], h[1] - t[-1][2])); t = min((t for t in tracks if i - 4 <= t[-1][0] < i and far(t) < 0.7 * h[2] and 0.65 < h[2] / t[-1][3] < 1.5), key=far, default=None)
            if t: t.append((i, *h))
            else: tracks.append([(i, *h)])
    for t in (np.array(t) for t in tracks if t[0][0] <= 2 and len(t) >= max(9, 0.6 * len(v))):
        y, size = np.median(t[:3, 2]), np.median(t[:3, 3]); up = (y - t[:, 2]) / size; last = up[-max(4, len(up) // 4):]; end = float(np.median(last))
        if end < RISE or float(np.ptp(last)) > 0.4 or not SAME[0] < np.median(t[-4:, 3]) / size < SAME[1] or np.mean([_eyes(v[int(i)], x, y_, z) for i, x, y_, z in t]) < 0.25: continue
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


def _gone(v, rate):
    """(the second from which a good part of the painting is missing for good, where it stood); None = all of it is still there. The painting is cut into parts of one colour and each is looked for near its place. Light, foam and glass
    (bright and cold) come and go and are not counted, nor are faces and hands, which move; nor can it tell what is gone from what is only hidden."""
    small = lambda f: cv2.cvtColor(cv2.GaussianBlur(cv2.resize(f, None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA), (0, 0), 1.2).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    a, ends = small(v[0]), [small(f) for f in v[-3:]]; n = a.shape[0] * a.shape[1]; reach = _round(2 * int(0.06 * n ** 0.5) + 1); lost = []; cv2.setRNGSeed(1)
    if abs(float(np.median(ends[-1][..., 0] - a[..., 0]))) > LIGHT: return None
    tones = cv2.kmeans(a[::3, ::3].reshape(-1, 3), 8, None, (3, 20, 0.5), 3, cv2.KMEANS_PP_CENTERS)[2]; lab = np.linalg.norm(a[:, :, None] - tones, axis=3).argmin(2)
    for c in range(len(tones)):
        _n, l, s, _c = cv2.connectedComponentsWithStats(cv2.morphologyEx((lab == c).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
        for k in range(1, len(s)):
            x, y, w, h, size = s[k]
            if size < PART * n or x == 0 or y == 0 or x + w == a.shape[1] or y + h == a.shape[0]: continue      # what stands at the edge may leave by it
            m = l == k; tone = a[m].mean(0)
            if tone[0] > 60 and tone[2] < -3 or 55 < tone[0] and 18 < tone[1] < 36 and tone[2] > 30: continue      # light and foam; faces and hands, which move
            like = lambda x, tone=tone: np.linalg.norm(x - tone, axis=2) < 20; near = cv2.dilate(m.astype(np.uint8), reach) > 0; much = lambda x, like=like, near=near: int((like(x) & near).sum()); was = max(1, much(a))
            if max(map(much, ends)) >= LEFT * was: continue
            old = cv2.dilate(like(a).astype(np.uint8), _round(5)) > 0
            new = lambda x: max((z[4] for z in cv2.connectedComponentsWithStats((like(x) & ~old).astype(np.uint8))[2][1:]), default=0)
            if float(np.median([new(x) for x in ends])) < MOVED * size: lost.append((float(size) / n, much, was, (x + w / 2) / a.shape[1]))      # else it stands in another place now: it went there
    if sum(x[0] for x in lost) < GONE: return None
    seen = [0] * len(lost)
    for i, f in enumerate(v):
        x = small(f); seen = [i if much(x) >= 0.4 * was else k for k, (_part, much, was, _x) in zip(seen, lost)]
    at = max(lost, key=lambda q: q[0])[3]; return (min(seen) + 1) / rate, "left" if at < 1 / 3 else "right" if at > 2 / 3 else "middle"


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
    if words and not AWAY.search(words) and (s := _gone(v, rate)) is not None: doubt.append(f"something painted seems gone from {s[0]:.1f} s ({s[1]})")      # never a no: right 3 of 3 times where it was made, wrong the one time it spoke on the takes it had not seen
    return {"ok": not no, "why": no + doubt, "good_s": round(min(at), 2)}
