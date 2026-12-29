"""A DEED IN PAINTED POSES: one being goes from pose to pose as drawn figures do: wind-up, stretch, an ink smear, a landing with weight, loose parts later. See docs/CURRENT/SYSTEM.md."""
# a layer of a plan (whatifs/paintlive.py): {"near", "poses": [{"pic", "green" | "mask", "foot": [x, y] in the painting, "to": [x, y] on the screen, "size": its height in screens, "t": second it lands, "take", "wind", "sink", "hop", "dir", "lean", "flip", "shadow", "flow", "land", "mass": [x, y], "fields", "lids", "late": [{"at", "r", "lag"}]}, ...]}
# flow: this painting is the next one of ONE movement (five or six of them, each with its own second): no wind-up, no bounce; the weight of the body runs on one curve through all of them, each painting is bent a little towards its neighbour; take = how long the way to it lasts; land: it strikes the ground there
# the feet stay where they stand: wind-up and too-far are a lean and a squash, never a slide; the change from pose to pose is one picture, never a cross fade
import math
from types import SimpleNamespace as NS
import cv2, numpy as np
from whatifs import paintlive as PL

STEP = 1 / 240
SETTLE_S, WIND_S = 0.25, 5 / 60


def centre(a): m = a / max(1e-6, a.sum()); return [float((m.sum(0) * np.arange(a.shape[1])).sum() / a.shape[1]), float((m.sum(1) * np.arange(a.shape[0])).sum() / a.shape[0])]


def through(a, b):
    """How fast the body passes a painting that stands between two ways, so that it never swings past it; it rests where there is no further way."""
    return np.zeros(2) if a is None or b is None else np.where(a * b > 0, np.sign(a) * np.minimum(np.abs(a + b) / 2, 2.5 * np.minimum(np.abs(a), np.abs(b))), 0)


def feet_and_body(a):
    """Of one stride picture: [x of the body, y of its lowest point] as shares, how far apart its two feet stand and how tall the figure is, in its own pixels."""
    solid = a > .5
    rows = np.flatnonzero(solid.any(axis=1))
    if not len(rows): return [.5, .97], 0.0, 1.0
    top, low = int(rows[0]), int(rows[-1]) + 1
    tall = max(1, low - top)
    upper = solid[top:top + int(.55 * tall) + 1].sum(axis=0)
    x = float((upper * np.arange(a.shape[1])).sum() / max(1, upper.sum()))
    cols = np.flatnonzero(solid[max(top, low - int(.08 * tall)):low].any(axis=0))      # the shoes, not the legs above them
    runs = np.split(cols, np.flatnonzero(np.diff(cols) > max(1, int(.02 * tall))) + 1)
    mids = [.5 * (r[0] + r[-1]) for r in runs if len(r)]
    return [x / a.shape[1], low / a.shape[0]], float(mids[-1] - mids[0]) if len(mids) > 1 else 0.0, float(tall)


class Acts:
    def __init__(self, L, folder, h=1080, w=None):
        self.L = L; self.w, self.h = w or h * 16 / 9, h; self.P = []; last = None
        self.stride = L.get("stride") if isinstance(L.get("stride"), dict) else ({} if L.get("stride") is True or any(isinstance(q, dict) and q.get("stride") for q in L.get("poses") or []) else None)
        for q in L["poses"]:
            q = {"t": 0, "take": .14, "wind": WIND_S, "hop": 0, "lean": 1, "size": .7, "foot": [.5, .97], **(last and {"to": last["to"], "size": last["size"]} or {}), **q}; q["layer"] = PL.Layer({**q, "fit": q["size"] * h * 1.2, "fields": q.get("fields", []) + [{"kind": "late", **f} for f in q.get("late", [])]}, folder); self.P.append(q); last = q
        self.planted = self._plant() if self.stride is not None and self.stride.get("planted") else None
        for a, b in zip(self.P, self.P[1:]):
            d = np.array([(b["to"][0] - a["to"][0]) * self.w, (b["to"][1] - a["to"][1]) * h]); D = float(np.hypot(*d)); v = np.array(b.get("dir") or (d if D > 1 else [0, 1]), float); b["D"], b["v"] = D, v / np.hypot(*v); b["go"] = D > .02 * self.w
        for q in self.P: L2 = q["layer"]; k = q["size"] * h / L2.h; m = np.array(q.get("mass") or centre(L2.a)); L2.mass = m; q["off"] = (m * [L2.w, L2.h] - np.array(q["foot"]) * [L2.w, L2.h]) * k * [-1 if q.get("flip") else 1, 1]; q["sum"] = q["off"] + [q["to"][0] * self.w, q["to"][1] * h]
        self.flow = any(q.get("flow") for q in self.P); V = [(b["sum"] - a["sum"]) / b["take"] for a, b in zip(self.P, self.P[1:])]
        for i, b in enumerate(self.P[1:]):
            c0 = V[i - 1] if i and b.get("flow") and self.P[i].get("flow") and abs(b["t"] - b["take"] - self.P[i]["t"]) < .004 else None; n = self.P[i + 2] if i + 2 < len(self.P) else None; c1 = V[i + 1] if n and n.get("flow") and abs(n["t"] - n["take"] - b["t"]) < .004 else None; b["s0"] = through(c0, V[i]); b["s1"] = V[i] * 1.6 if b.get("land") else through(V[i], c1)
            if b.get("flow"): d = b["sum"] - self.P[i]["sum"]; b["D"] = float(np.hypot(*d)); b["v"] = d / max(1e-6, b["D"])
        self.tracks = {}
        for q in self.P: q["layer"].drag = lambda lag, r, t, q=q: self.drag(lag, r, t, q)

    def _plant(self):
        """A stride that cannot slide (D1): every picture's lowest point stands on one line, and at each change of picture the body goes on by exactly one step of the drawn feet. Gives (the step in frame pixels, pictures a second, how many steps)."""
        meta = self.stride
        run = [q for q in self.P if not q.get("rest")]
        spread = tall = high_run = 0.0
        for q in self.P:
            q["foot"], apart, high = feet_and_body(q["layer"].a)
            if apart > .08 * high: spread = max(spread, apart * q["size"] * self.h / q["layer"].h)
            tall = max(tall, high * q["size"] * self.h / q["layer"].h)
            if not q.get("rest"): high_run = max(high_run, high * q["size"] * self.h / q["layer"].h)
            elif high_run: q["size"] *= 1.05 * high_run / (high * q["size"] * self.h / q["layer"].h)      # standing a touch taller than running: sheets are not cut alike
        way = np.array([meta["step"][0] * self.w, meta["step"][1] * self.h], float)
        plain = max(1e-6, float(np.hypot(*way)))      # the step the plan counted
        step = float(np.clip(spread * 2.0 / len(run), .5 * plain, max(.5, float(meta.get("travel") or 1) / 1.5) * plain)) if spread else plain      # the drawn stride rules, whatever the plan counted
        fps = float(meta.get("fps") or 11)
        if meta.get("treadmill") and spread: step = spread * 2.0 / len(run)      # on the spot nothing has to be crossed: the drawn stride alone
        steps = max(1, int(plain * float(meta.get("travel") or 1) / step + .5))
        slow = meta.get("pace") == "walk"      # a walker takes two or three steps a second, a runner three to seven
        if len(run) == 2 and not meta.get("follow") and meta.get("secs"):      # two pictures are two whole steps: a runner takes three to seven a second and runs the shot out
            cadence = float(np.clip(steps / (.9 * float(meta["secs"])), 1.6, 3.0) if slow else np.clip(steps / (.9 * float(meta["secs"])), 3.0, 7.0))
        else:      # the plan's own speed, which its following camera keeps
            cadence = float(np.clip(plain * fps / step, 3.0, 8.0) if slow else np.clip(plain * fps / step, 3.0 if fps < 8 else 5.0, 14.0))
        return way / plain * step, cadence, steps

    def where(self, t):
        """Pose, feet, lean of the head in pixels, stretch along the way and squash at second t."""
        if getattr(self, "planted", None):
            step, cadence, steps = self.planted
            on_spot = self.stride.get("treadmill")      # upright: he runs on the spot and the ground goes by, to the end of the shot
            j = max(0, int(t * cadence + 1e-6)) if on_spot else min(steps, max(0, int(t * cadence + 1e-6)))      # the body goes on only when the picture changes
            start = self.stride.get("start") or self.P[0]["to"]
            pos = np.array([start[0] * self.w, start[1] * self.h], float) + (0 if on_spot else step * j)
            rest = not on_spot and len(self.P) > 1 and self.P[-1].get("rest") and t * cadence >= steps + 1
            n = len(self.P) - (1 if self.P[-1].get("rest") else 0)
            return NS(pose=len(self.P) - 1 if rest else j % n, pos=pos, lean=0.0, stretch=1.0, squash=1.0, lift=0.0, v=step / max(1e-6, float(np.hypot(*step))), u=None)
        if getattr(self, "stride", None) is not None and self.P:
            meta = self.stride if isinstance(self.stride, dict) else {}; W, H = self.w, self.h
            fps = float(meta.get("fps") or 11); s = max(0, int(t * fps)) if t > 0 else 0
            if meta.get("hold") is not None: s = min(s, int(meta["hold"]))
            step = meta.get("step") or ([(self.P[-1]["to"][0] - self.P[0]["to"][0]) / max(1, len(self.P) - 1), (self.P[-1]["to"][1] - self.P[0]["to"][1]) / max(1, len(self.P) - 1)] if len(self.P) > 1 else [0, 0])
            start = meta.get("start") or self.P[0]["to"]; j = s % len(self.P)
            k = max(0.0, float(t) * fps)      # the legs change at fps, the body glides on every drawn frame: ended by travel, and by hold when it is set
            for end in ("travel", "hold"):
                if meta.get(end) is not None: k = min(k, float(meta[end]))
            bob = (meta.get("bob") or [0] * len(self.P))[j] if j < len(meta.get("bob") or []) else 0
            spx = np.array([step[0] * W, step[1] * H], float); pos = np.array([start[0] * W, start[1] * H], float) + spx * k; pos[1] += float(bob) * H
            v = spx / max(1e-6, float(np.hypot(*spx))) if np.hypot(*spx) > 1e-6 else np.array([1.0, 0])
            return NS(pose=j, pos=pos, lean=0.0, stretch=1.0, squash=1.0, lift=0.0, v=v, u=None)
        i = 0
        for n in range(1, len(self.P)):
            if t >= self.P[n]["t"] - self.P[n]["take"] * .5: i = n
        q = self.P[i]; W, H = self.w, self.h; at = lambda p: np.array([p["to"][0] * W, p["to"][1] * H]); s = NS(pose=i, pos=at(q), lean=0.0, stretch=1.0, squash=1.0, lift=0.0, v=np.array([1.0, 0]), u=None)
        def far(b): return (min(.035 * W, .12 * b["D"] + .008 * W) * b["lean"]) if b["go"] else .010 * W * b["lean"]
        def rest(b, t):
            x = t - b["t"]
            if x < 0 or x >= SETTLE_S or "v" not in b or b.get("flow") and not b.get("land"): return (0, 1)
            env = 1 - (x / SETTLE_S) ** 4
            return (2 * .85 * far(b) * b["v"][0] * math.exp(-7 * x) * math.cos(2 * math.pi * 2.6 * x) * env,
                    1 - (.12 if b["go"] or b["hop"] else .06) * math.exp(-7.5 * x) * math.sin(2 * math.pi * 2.9 * x) * env)
        for a, b in zip(self.P, self.P[1:]):
            go = b["t"] - b["take"]
            if b.get("flow"):
                if go <= t < b["t"]:
                    u = (t - go) / b["take"]; k = b["take"]; B = (1 + 2 * u) * (1 - u) ** 2 * a["sum"] + u * (1 - u) ** 2 * k * b["s0"] + u * u * (3 - 2 * u) * b["sum"] + u * u * (u - 1) * k * b["s1"]; s.pos = at(a) + (at(b) - at(a)) * u; o = q["off"]; g = B - s.pos; s.squash = float(np.clip(g[1] / o[1], .74, 1.32)) if abs(o[1]) > 1 else 1.0; y = o[1] * s.squash; s.lean = float(np.clip((g[0] - o[0] / math.sqrt(s.squash)) / -y, -.3, .3)) * q["size"] * H if abs(y) > 1 else 0.0; s.u = u; s.v = b["v"]; return s
                continue
            if b.get("sink") and go - b["wind"] <= t < b["t"]:                                                     # the body gives way: it sinks until it is as low as the next pose, and only then is it that pose
                k = float(PL.smooth((t - go + b["wind"]) / b["wind"])); u = (t - go) / b["take"]; s.squash = 1 - b["sink"] * k if u < .5 else 1; s.u = u if u >= 0 else None; s.v = b["v"]; return s
            if go - b["wind"] <= t < go: k = float(PL.smooth((t - go + b["wind"]) / b["wind"])); r = rest(a, t); s.lean = r[0] - 2 * far(b) * b["v"][0] * k; s.squash = r[1] * (1 - (.10 if b["go"] or b["hop"] else .05) * k); return s
            if go <= t < b["t"]:
                u = (t - go) / b["take"]; r = rest(a, go); s.u = u; s.v = b["v"]; s.pos = at(a) + (at(b) - at(a)) * u; s.lift = 4 * u * (1 - u) * b["hop"] * W; s.lean = (r[0] - 2 * far(b) * b["v"][0]) * (1 - u) + 2 * .85 * far(b) * b["v"][0] * u; s.stretch = 1 + (.34 if b["go"] or b["hop"] else .14) * math.sin(math.pi * u); s.squash = 1 - .10 * (1 - u) ** 2 * (1 if b["go"] or b["hop"] else .5); return s
        s.lean, s.squash = rest(q, t); return s

    def body(self, t):
        """Where the weight of the body is, for the parts that hang on it: feet, lean, height and the push of a change on the spot."""
        s = self.where(t)
        if self.flow or getattr(self, "stride", None) is not None: q = self.P[s.pose]; y = q["off"][1] * s.squash; return s.pos + [q["off"][0] / math.sqrt(s.squash) - s.lean * y / (q["size"] * self.h), y - s.lift]
        p = s.pos + [s.lean * .5, -s.lift + (1 - s.squash) * .5 * self.h * self.P[s.pose]["size"]]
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
        if getattr(self, "stride", None) is not None: return s
        for b in self.P[1:]:
            if b.get("flow"):
                if abs(t - (b["t"] - b["take"] * .5)) < .5 / fps: s.smear = min(.05 * self.w, .45 * b["D"]); s.ahead = self.P.index(b) != s.pose
                continue
            if abs(t - (b["t"] - b["take"] * .5)) < .999 / fps: s.smear = min(.16 * self.w, max(.05 * self.w, .4 * b["D"])) if b["go"] or b["hop"] else .018 * self.w; s.ahead = self.P.index(b) != s.pose
        return s


def smeared(a, rgb, s, w, off=(0, 0)):
    """The figure drawn out along its way in strokes of its own flat colours, as with a dry brush: whole colour or nothing, never half. off is where this crop stands in the full picture (the strokes stand at the same places)."""
    h, W = a.shape; K = 40; v = s.v * (1 if s.ahead else -1); X, Y = np.meshgrid(np.arange(off[0], off[0] + W, dtype=np.float32), np.arange(off[1], off[1] + h, dtype=np.float32)); g = np.random.RandomState(7); cut = np.cumsum(g.rand(600) ** 1.5 * .022 * w + .005 * w); p = (-Y * v[0] + X * v[1]) % cut[-1]
    n = np.searchsorted(cut, p); lo = np.r_[0, cut][n]; c = 2 * (p - lo) / (cut[n] - lo) - 1; far = (.12 + .88 * g.rand(601) ** 1.3)[n] * np.sqrt(np.clip(1 - c * c, 0, 1))      # one stroke: its middle reaches farthest, its end is a tip
    core = cv2.erode((a > .5).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=max(1, int(.004 * w))); done = a > .5; m = np.zeros((h, W), bool); C = rgb.copy()
    for k in range(1, K + 1):
        M = np.float32([[1, 0, v[0] * s.smear * k / K], [0, 1, v[1] * s.smear * k / K]]); q = (cv2.warpAffine(core, M, (W, h), flags=cv2.INTER_NEAREST) > 0) & ~done & (far > k / K); C[q] = cv2.warpAffine(rgb, M, (W, h), borderMode=cv2.BORDER_REPLICATE)[q]; m |= q; done |= q
    R = max(2, int(.018 * w)); line = np.zeros((2 * R + 1, 2 * R + 1), np.float32); cv2.line(line, (int(round(R - v[0] * R)), int(round(R - v[1] * R))), (int(round(R + v[0] * R)), int(round(R + v[1] * R))), 1.0); line /= line.sum()
    return np.maximum(a, cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7) * m), np.where(m[..., None], cv2.filter2D(C, -1, line, borderType=cv2.BORDER_REPLICATE), rgb)
