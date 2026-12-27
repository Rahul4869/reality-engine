"""A DEED IN PAINTED POSES: one being goes from pose to pose as drawn figures do: wind-up, stretch, an ink smear, a landing with weight, loose parts later. See docs/CURRENT/SYSTEM.md."""
# a layer of a plan (whatifs/paintlive.py): {"near", "poses": [{"pic", "green" | "mask", "foot": [x, y] in the painting, "to": [x, y] on the screen, "size": its height in screens, "t": second it lands, "take", "wind", "sink", "hop", "dir", "lean", "flip", "shadow", "fields", "lids", "late": [{"at", "r", "lag"}]}, ...]}
# the feet stay where they stand: wind-up and too-far are a lean and a squash, never a slide; the change from pose to pose is one picture, never a cross fade
import math
from types import SimpleNamespace as NS
import cv2, numpy as np
from whatifs import paintlive as PL

STEP = 1 / 240


class Acts:
    def __init__(self, L, folder, h=1080, w=None):
        self.L = L; self.w, self.h = w or h * 16 / 9, h; self.P = []; last = None
        for q in L["poses"]:
            q = {"t": 0, "take": .14, "wind": .14, "hop": 0, "lean": 1, "size": .7, "foot": [.5, .97], **(last and {"to": last["to"], "size": last["size"]} or {}), **q}; q["layer"] = PL.Layer({**q, "fit": q["size"] * h * 1.2, "fields": q.get("fields", []) + [{"kind": "late", **f} for f in q.get("late", [])]}, folder); self.P.append(q); last = q
        for a, b in zip(self.P, self.P[1:]):
            d = np.array([(b["to"][0] - a["to"][0]) * self.w, (b["to"][1] - a["to"][1]) * h]); D = float(np.hypot(*d)); v = np.array(b.get("dir") or (d if D > 1 else [0, 1]), float); b["D"], b["v"] = D, v / np.hypot(*v); b["go"] = D > .02 * self.w
        self.tracks = {}
        for q in self.P: q["layer"].drag = lambda lag, r, t, q=q: self.drag(lag, r, t, q)

    def where(self, t):
        """Pose, feet, lean of the head in pixels, stretch along the way and squash at second t."""
        i = 0
        for n in range(1, len(self.P)):
            if t >= self.P[n]["t"] - self.P[n]["take"] * .5: i = n
        q = self.P[i]; W, H = self.w, self.h; at = lambda p: np.array([p["to"][0] * W, p["to"][1] * H]); s = NS(pose=i, pos=at(q), lean=0.0, stretch=1.0, squash=1.0, lift=0.0, v=np.array([1.0, 0]), u=None)
        def far(b): return (min(.035 * W, .12 * b["D"] + .008 * W) * b["lean"]) if b["go"] else .010 * W * b["lean"]
        def rest(b, t):
            x = t - b["t"]
            return (0, 1) if x < 0 or "v" not in b else (2 * .85 * far(b) * b["v"][0] * math.exp(-7 * x) * math.cos(2 * math.pi * 2.6 * x), 1 - (.12 if b["go"] or b["hop"] else .06) * math.exp(-7.5 * x) * math.sin(2 * math.pi * 2.9 * x))
        for a, b in zip(self.P, self.P[1:]):
            go = b["t"] - b["take"]
            if b.get("sink") and go - b["wind"] <= t < b["t"]:                                                     # the body gives way: it sinks until it is as low as the next pose, and only then is it that pose
                k = float(PL.smooth((t - go + b["wind"]) / b["wind"])); u = (t - go) / b["take"]; s.squash = 1 - b["sink"] * k if u < .5 else 1; s.u = u if u >= 0 else None; s.v = b["v"]; return s
            if go - b["wind"] <= t < go: k = float(PL.smooth((t - go + b["wind"]) / b["wind"])); r = rest(a, t); s.lean = r[0] - 2 * far(b) * b["v"][0] * k; s.squash = r[1] * (1 - (.10 if b["go"] or b["hop"] else .05) * k); return s
            if go <= t < b["t"]:
                u = (t - go) / b["take"]; r = rest(a, go); s.u = u; s.v = b["v"]; s.pos = at(a) + (at(b) - at(a)) * u; s.lift = 4 * u * (1 - u) * b["hop"] * W; s.lean = (r[0] - 2 * far(b) * b["v"][0]) * (1 - u) + 2 * .85 * far(b) * b["v"][0] * u; s.stretch = 1 + (.34 if b["go"] or b["hop"] else .14) * math.sin(math.pi * u); s.squash = 1 - .10 * (1 - u) ** 2 * (1 if b["go"] or b["hop"] else .5); return s
        s.lean, s.squash = rest(q, t); return s

    def body(self, t):
        """Where the weight of the body is, for the parts that hang on it: feet, lean, height and the push of a change on the spot."""
        s = self.where(t); p = s.pos + [s.lean * .5, -s.lift + (1 - s.squash) * .5 * self.h * self.P[s.pose]["size"]]
        for b in self.P[1:]:
            if not b["go"]: p = p + b["v"] * .05 * self.w * float(PL.smooth((t - b["t"] + b["take"]) / b["take"]))
        return p

    def drag(self, lag, r, t, q):
        """How far a loose part (ear, tail, fur, scarf) hangs behind the body, in pixels of its painting: a soft spring that follows it."""
        if lag not in self.tracks:
            N = int((self.P[-1]["t"] + 2.5) / STEP); w0, z = 1.4 / lag, .5; y = self.body(0); v = np.zeros(2); O = np.zeros((N, 2))
            for n in range(N): p = self.body(n * STEP); v = v + STEP * (w0 * w0 * (p - y) - 2 * z * w0 * v); y = y + STEP * v; O[n] = y - p
            self.tracks[lag] = O
        O = self.tracks[lag]; d = O[min(len(O) - 1, max(0, int(round(t / STEP))))] * q["layer"].h / (q["size"] * self.h); m = r * .5 * q["layer"].w; n = float(np.hypot(*d)); return d * (m * math.tanh(n / m) / n) if n > 1e-6 else d

    def now(self, t, fps=60):
        s = self.where(t); q = self.P[s.pose]; L = q["layer"]; k = q["size"] * self.h / L.h; v = s.v.reshape(2, 1); e = s.stretch; S = np.eye(2) / math.sqrt(e) + (e - 1 / math.sqrt(e)) * (v @ v.T); s.M = np.array([[1, -s.lean / (q["size"] * self.h)], [0, 1]]) @ S @ np.diag([1 / math.sqrt(s.squash), s.squash]) * k
        if q.get("flip"): s.M = s.M @ np.diag([-1, 1])
        s.layer, s.foot, s.shadow = L, np.array(q["foot"]) * [L.w, L.h], q.get("shadow", 0); s.smear = 0.0; s.pos = s.pos - [0, s.lift]
        for b in self.P[1:]:
            if abs(t - (b["t"] - b["take"] * .5)) < .999 / fps: s.smear = min(.16 * self.w, max(.05 * self.w, .4 * b["D"])) if b["go"] or b["hop"] else .018 * self.w; s.ahead = self.P.index(b) != s.pose
        return s


def smeared(a, rgb, s, w):
    """The figure drawn out along its way in strokes of its own flat colours, as with a dry brush: whole colour or nothing, never half."""
    h, W = a.shape; K = 40; v = s.v * (1 if s.ahead else -1); X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(h, dtype=np.float32)); g = np.random.RandomState(7); cut = np.cumsum(g.rand(600) ** 1.5 * .022 * w + .005 * w); p = (-Y * v[0] + X * v[1]) % cut[-1]
    n = np.searchsorted(cut, p); lo = np.r_[0, cut][n]; c = 2 * (p - lo) / (cut[n] - lo) - 1; far = (.12 + .88 * g.rand(601) ** 1.3)[n] * np.sqrt(np.clip(1 - c * c, 0, 1))      # one stroke: its middle reaches farthest, its end is a tip
    core = cv2.erode((a > .5).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=max(1, int(.004 * w))); done = a > .5; m = np.zeros((h, W), bool); C = rgb.copy()
    for k in range(1, K + 1):
        M = np.float32([[1, 0, v[0] * s.smear * k / K], [0, 1, v[1] * s.smear * k / K]]); q = (cv2.warpAffine(core, M, (W, h), flags=cv2.INTER_NEAREST) > 0) & ~done & (far > k / K); C[q] = cv2.warpAffine(rgb, M, (W, h), borderMode=cv2.BORDER_REPLICATE)[q]; m |= q; done |= q
    R = max(2, int(.018 * w)); line = np.zeros((2 * R + 1, 2 * R + 1), np.float32); cv2.line(line, (int(round(R - v[0] * R)), int(round(R - v[1] * R))), (int(round(R + v[0] * R)), int(round(R + v[1] * R))), 1.0); line /= line.sum()
    return np.maximum(a, cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7) * m), np.where(m[..., None], cv2.filter2D(C, -1, line, borderType=cv2.BORDER_REPLICATE), rgb)
