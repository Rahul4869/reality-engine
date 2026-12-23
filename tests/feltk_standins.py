"""FELTK: stand-ins of the two other parts, through the fixed interfaces (FELTM_BRIEF): the free picture and clip machines (freemotion, part M) and the take pick (takepick, part P). Made by code, Rs 0."""
import os, sys, types
import cv2, numpy as np
from whatifs import core


def moving(path, seed, n=97, w=180, h=320, first=None, still=False, light=120):
    """A small clip in which everything moves (a pattern sliding down), begun on `first` = frames it goes on from. Every take has its own pattern."""
    r = np.random.default_rng(seed); tile = cv2.GaussianBlur((r.integers(0, 255, (h * 2, w, 3))).astype(np.uint8), (0, 0), 6); tile = cv2.convertScaleAbs(tile.astype(np.float32) - tile.mean(), alpha=30.0, beta=0).astype(np.float32); tile = np.clip(tile + light, 0, 255).astype(np.uint8)
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (w, h)); lead = list(first or [])
    for i in range(n): out.write(lead[i] if i < len(lead) else np.roll(tile, 0 if still else 5 * i, axis=0)[:h])
    out.release(); return str(path)


def grow(path, picture, seed, n=120, w=180, h=320, first=None):
    """A small clip that starts on `picture` (a file) or goes on from the frames `first`: the view drives into it and drifts, every take its own way - as a clip maker given a start picture does."""
    im = first[-1] if first else cv2.resize(cv2.imread(str(picture)), (w, h)); r = np.random.default_rng(seed); a = r.uniform(0, 6.28); out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (w, h)); lead = list(first or [])
    for i in range(n):
        if i < len(lead): out.write(lead[i]); continue
        u = (i - len(lead)) / max(1, n - 1); m = cv2.getRotationMatrix2D((w / 2, h / 2), 9 * u * np.sin(a), 1 + 0.2 * u); m[:, 2] += (0.1 * u * w * np.cos(a), 0.1 * u * h * np.sin(a)); out.write(cv2.warpAffine(im, m, (w, h), borderMode=cv2.BORDER_REFLECT_101))
    out.release(); return str(path)


def frames(path):
    cap = cv2.VideoCapture(str(path)); v = []
    while True:
        ok, f = cap.read()
        if not ok: break
        v.append(f)
    cap.release(); return v


class Road:
    """freemotion as part M gives it: pictures() and clips(), the month's stop and count, one row a start. `bad` = names of takes ("3:0" = shot 3's first clip take) the pick throws out."""
    TAB = "Free_Motion"
    def __init__(self, folder, bad=(), none=(), stop=25.0, used=0.0, bank=()): self.bank = list(bank); self.d, self.bad, self.none, self.stop, self.spent, self.asked = str(folder), set(bad), set(none), stop, used, []
    def on(self): return True
    def stop_usd(self): return self.stop
    def used_usd(self, rows=None): return self.spent
    def freed_inr(self): return 0.0
    def line(self): return ""
    def pictures(self, jobs, episode):
        self.asked.append(("pictures", jobs)); out = {}
        for j in jobs:
            for r in j["refs"]: assert os.path.isfile(r), r
            if j["key"] in self.none: continue
            for k in range(j["seeds"]):
                p = os.path.join(self.d, f"{j['make']}_{j['key'].replace(':', '_')}_{k}.png"); g = np.random.default_rng(len(self.asked) * 100 + len(out) * 10 + k).integers(60, 220, (16, 9, 3)).astype(np.uint8); g = cv2.imread(self.bank[(3 * len(self.asked) + len(out)) % len(self.bank)]) if self.bank else g; cv2.imwrite(p, cv2.resize(g, (180, 320) if not self.bank else (360, 640))); out.setdefault(j["key"], []).append(p)
        return out
    def clips(self, jobs, episode):
        self.asked.append(("clips", jobs)); out = {}
        for q, j in enumerate(jobs):
            assert (j["first"] is None) != (j["after"] is None) and (j["first"] is None or os.path.isfile(j["first"])) and (j["last"] is None or os.path.isfile(j["last"])), j
            if j["key"] in self.none: continue
            lead = None
            if j["after"] is not None:
                ok = [p for p in out.get(j["after"], []) if not self.is_bad(p)]
                if not ok: continue
                lead = frames(ok[0])[-5:]
            for k in range(j["tries"]): out.setdefault(j["key"], []).append(grow(os.path.join(self.d, f"clip_{j['key']}_{k}.mp4"), j["first"], seed=1000 * q + k, n=max(25, int(round(j["secs"] * 24))), first=lead))
        return out
    def is_bad(self, path):
        b = os.path.basename(path); b = b[:b.rindex(".")]; return b in self.bad


class Pick:
    """takepick as part P gives it: code() and choose(), the first take that is ok."""
    def __init__(self, road): self.road, self.asked = road, []
    proven = False
    def look_proven(self): return self.proven
    def code(self, path, kind, ref=None):
        self.asked.append((path, kind, ref)); bad = self.road.is_bad(path) or os.path.basename(path)[:-4].split("__")[-1] in self.road.bad; return {"ok": not bad, "why": ["still"] if bad else [], "second": (1.0, 1.0 + float(kind.get("cut_s") or 1.0)), "m": {}}
    def choose(self, paths, kind, ref=None, look=None):
        each = [self.code(p, kind, ref) for p in paths]; ok = [n for n, e in enumerate(each) if e["ok"]]
        if ok and look and self.look_proven():
            k = look([paths[n] for n in ok], kind, ref)
            if isinstance(k, int): return {"i": ok[k], "why": "the look's choice", "each": each}
        return {"i": ok[0] if ok else None, "why": "the first take code lets through" if ok else "no take is ok", "each": each}


def stand_in(monkeypatch, folder, **k):
    """Both parts in the tree, both cells on."""
    import whatifs
    os.makedirs(folder, exist_ok=True); road = Road(folder, **k); pick = Pick(road)
    for name, m in (("freemotion", road), ("takepick", pick)): monkeypatch.setitem(sys.modules, "whatifs." + name, m); monkeypatch.setattr(whatifs, name, m, raising=False)
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON"): core.set_setting(c, "TRUE")
    return road, pick
