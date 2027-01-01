"""A SHORT TAKES FROM ITS FILM WHAT STANDS WHOLE IN A PHONE PICTURE (cell OWN_SCENES_ON): a scene of the finished film whose people, deed and result all stand in one upright window for its whole length is shown again, everything else is painted and moved anew. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. What is not known is a no: a face that was not found, a deed nobody placed, a clip that is not there. Then the picture is made anew, as before.
from __future__ import annotations
import hashlib, math, os, re, subprocess, types

from whatifs.core import S, log, scrub

W, H = 1080, 1920
MOMENTS = 10      # so many pictures of the clip are looked at, its first and its last among them
CROWN, SIDE, CHIN, AIR = 1.7, 1.3, 1.1, .04      # a head with its crown and hair, in halves of its height above, beside and below its middle; and the air beside it, a part of the window
GLIDE_MOST = .3      # so much of the film's width the window may go along with one person
LEFT_MIN = 20      # minutes a job must still have before it cuts and sharpens an own view
LAND = .25      # two heads are one when their middles lie nearer than this part of a head, or a head's own size


def on():
    try:
        from whatifs import flowplan as FP
        return bool(S("OWN_SCENES_ON", bool)) and FP.on()
    except Exception: return False


def shown(script, voice, p):
    """[(shot, seconds of it that are heard)] in the order in which the Short shows them, as scenecut.painted_cut cuts it: under "What if ..." the shot that stands there comes first."""
    from whatifs import paintfilm as PF, scenecut as SC
    shots = (script.get("painted") or {}).get("shots") or []; ts = PF.shot_times(script, voice)[:len(shots)]; a, b, _n = SC.pieces(voice, p)[-1]
    got = [(k, min(y, b) - max(x, a)) for k, (x, y) in enumerate(ts) if y > a and x < b]
    if len(got) > 1 and got[0][1] < 1 / 3: del got[0]
    if len(got) > 1 and got[-1][1] < 1 / 3: del got[-1]
    if p.get("pre") and got:
        rows = script.get("rows") or []; sp = SC._spans(script, voice) if rows else []; s = p.get("s"); t = max(a, sp[s][0] / SC.FPS) + .05 if isinstance(s, int) and 0 <= s < len(sp) else a
        got.insert(0, (next((k for k, (x, y) in enumerate(ts) if x <= t < y), got[0][0]), float(SC.pieces(voice, p)[0][2])))
    return got


def deed(script, ks):
    """The shot of its greatest deed: where the power is at its greatest, the story has its climax or something strikes; of equals the later one."""
    from whatifs import paintfilm as PF
    shots, rows = script["painted"]["shots"], PF.paper_shots(script)
    def worth(k):
        s = shots[k]; L = [rows[n - 1] for n in s.get("lines") or () if 0 < n <= len(rows)]
        return 4 * any(r.get("climax") for r in L) + 3 * any(r.get("strike") for r in L) + 2 * ((s.get("flow") or {}).get("power") == "great") + .1 * len(s.get("hits") or [])
    return max(ks, key=lambda k: (worth(k), k))


def clip_of(script, k):
    """The film's own finished clip of shot k, None = it stands still there, or plays another picture's."""
    from whatifs import paintalive as PA
    painted = script.get("painted") or {}; ones = (painted.get("alive") or {}).get("views") or {}; plans = painted.get("plans") or []; V = [x for _i, _j, x in PA.views([plans[k]] if k < len(plans) else [])]
    c = (ones.get(PA.name_of(V[0])) or ones.get(V[0].get("flow_was"))) if len(V) == 1 else None
    return c if c and c.get("pic") and c.get("still") and not c.get("instead") and not V[0].get("grave") and c.get("deed") != "no" else None


def faces(script, shot):
    """Where the painting's look saw everybody's face, [(x, y, half a head)], or None: somebody of the scene was not placed."""
    fields = (script.get("painted") or {}).get("fields") or {}; f = fields.get(str(((shot.get("layers") or [{}])[0] or {}).get("place"))) or {}
    got = [tuple(float(v) for v in q[:3]) for q in f.get("eyes") or f.get("faces") or [f.get("face"), f.get("face2")] if isinstance(q, (list, tuple)) and len(q) >= 2]
    return got if len(got) >= len((shot.get("flow") or {}).get("who") or ()) else None


def staged(shot):
    """The middle the director gave the deed and its result: (from, to) in parts of the width; None = nobody said it, or the scene is greater wide."""
    got = (shot.get("flow") or {}).get("upright"); m = got.get("mid") if isinstance(got, dict) else None
    if not isinstance(m, (list, tuple)) or len(m) != 2 or got.get("wide") is True: return None
    try: a, b = float(m[0]), float(m[1])
    except (TypeError, ValueError): return None
    return (a, b) if 0 <= a < b <= 1 else None


def moments(path, n=MOMENTS):
    """n pictures of a clip, evenly from its first to its last; [] = it cannot be read."""
    import cv2
    cap = cv2.VideoCapture(path); count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); want = sorted({round(k * (count - 1) / (n - 1)) for k in range(n)}) if count >= n else []; out, at = [], 0
    while want:
        ok, f = cap.read()
        if not ok: break
        if at == want[len(out)]: out.append(f)
        at += 1
        if len(out) == len(want): break
    cap.release(); return out if len(out) == n else []


def window(pics, known, who, mid):
    """([the window's left edge at the clip's first picture, at its last], "") in parts of the width, or (None, why not). Every head of the scene is found in all pictures and stands whole in the window with its crown and hair, the deed's
    middle with them; and nobody else's face is cut by its edge. The window rests where it can; with one person alone it may go along."""
    import numpy as np
    from whatifs import facewhole as FW
    h, w = pics[0].shape[:2]; n = len(pics); part = h * W / H / w; air = AIR * part
    if part > 1: return None, "the film is narrower than a phone"
    L = types.SimpleNamespace(h=h, w=w, rgb=pics[0], film={"v": pics, "t0": 0.0, "skip": 0.0, "rate": 1.0}); T = FW._tracks(L, known, list(range(n))); own = []
    for q in known:
        r = (q[2] if len(q) > 2 else .13) * h / w
        t = min((t for t in T if t[0] and not any(t is o for o in own)), key=lambda t: math.hypot(t[0][0] - q[0], (t[0][1] - q[1]) * h / w), default=None)
        if t is None or math.hypot(t[0][0] - q[0], (t[0][1] - q[1]) * h / w) >= max(r, t[0][2], LAND * r): return None, "a face was not found again in the clip"
        if any(z is None for z in t): return None, "somebody is lost from sight"
        own.append(t)
    if len(own) < who: return None, "not everybody has a face"
    lo, hi = np.full(n, 1.0), np.full(n, 0.0)
    for t in own:
        x, y, r = np.array(t, float).T; up = r * w / h
        if (y - CROWN * up).min() < 0 or (y + CHIN * up).max() > 1: return None, "a head is cut by the film's own edge"
        lo, hi = np.minimum(lo, x - SIDE * r), np.maximum(hi, x + SIDE * r)
    if mid: lo, hi = np.minimum(lo, mid[0] + air), np.maximum(hi, mid[1] - air)
    if not own and not mid: return None, "nobody said where it happens"
    low, high = np.maximum(0.0, hi + air - part), np.minimum(1.0 - part, lo - air)      # the left edge may stand between these two
    if (low > high + 1e-9).any(): return None, "not everybody and everything stands in one upright window"
    others = [t for t in T if not any(t is o for o in own)]
    def whole(a, b):
        e = np.linspace(a, b, n)
        if (e < low - 1e-9).any() or (e > high + 1e-9).any(): return False
        for t in others:
            for k, q in enumerate(t):
                if q and q[2] >= FW.LEAST_R and bool(FW._state(np.float64((q[0] - e[k]) / part), np.float64(q[1]), np.float64(q[2] / part), W / H)[0]): return False
        return True
    best = float(np.mean((lo + hi) / 2) - part / 2)
    for x in sorted(np.linspace(low.max(), high.min(), 9) if low.max() <= high.min() else (), key=lambda x: abs(x - best)):
        if whole(x, x): return [round(float(x), 4)] * 2, ""
    if who == 1:
        A, B = np.linspace(low[0], high[0], 13), np.linspace(low[-1], high[-1], 13)
        for a, b in sorted(((a, b) for a in A for b in B if abs(a - b) <= GLIDE_MOST), key=lambda q: (abs(q[0] - q[1]), abs(q[0] + q[1]))):
            if whole(a, b): return [round(float(a), 4), round(float(b), 4)], ""
    return None, "somebody would be cut by the window's edge"


def own_view(shot, script, clip, src):
    """(the window in which this scene of the film is a whole phone picture, "") or (None, why it is made anew)."""
    flow = shot.get("flow") or {}; mid = staged(shot)
    if not clip: return None, "the film's own view does not move"
    if mid is None: return None, "nobody said where its deed stands, or it is greater wide"
    at = faces(script, shot)
    if at is None: return None, "one of its faces is not known"
    pics = moments(os.path.join(src, clip["pic"]))
    if not pics: return None, "its clip cannot be read"
    return window(pics, at, len(flow.get("who") or ()), mid)


def choose(lid, script, voice, p, src, used=()):
    """Decided once for a Short, before a dollar or a rupee is asked for: p["own"] = {shot: its window}, p["new"] = the shots that are painted and moved anew, p["new_s"] = their seconds. used = the shots the film's other Shorts show again."""
    if not on() or isinstance(p.get("own"), dict) or p.get("alive_asked") or (p.get("flow_up") or {}).get("tried") or not isinstance((script.get("painted") or {}).get("flow"), dict): return
    from whatifs import setfilm as SF
    shots = script["painted"]["shots"]; secs = {}
    for k, s in (see := shown(script, voice, p)): secs[k] = max(secs.get(k, 0.0), s)
    if not secs: return
    must = {see[0][0], deed(script, list(secs))}; own, fetched = {}, False
    for k in secs:
        if k in must or k in used: continue
        c = clip_of(script, k); why = ""
        if c and staged(shots[k]) and faces(script, shots[k]) is not None and not fetched and not all(os.path.isfile(os.path.join(src, c[z])) for z in ("pic", "still")):
            fetched = True; SF._back({"id": lid}, src, "alive")
        try: at, why = own_view(shots[k], script, c, src)
        except Exception as e: at, why = None, f"{type(e).__name__}: {scrub(e)[:80]}"
        if at: own[str(k)] = at
        else: log(f"scene of {lid}: shot {k + 1} is made anew for the phone: {why}", "INFO", p.get("ep"))
    p["own"] = own; _rest(p, secs); log(f"scene of {lid}: {len(own)} of its {len(secs)} pictures come from the film itself", "INFO", p.get("ep"))


def no_time(p):
    """Has this job too few minutes to cut and sharpen the views that come from the film? Then the next one does it: they are not painted for that."""
    from whatifs import shorts2 as SH
    return bool(on() and p.get("own") and SH.time_left_min() is not None and SH.time_left_min() < LEFT_MIN + 25)


def _rest(p, secs): p["new"] = sorted(k for k in secs if str(k) not in p["own"]); p["new_s"] = {str(k): round(float(s), 2) for k, s in secs.items()}


def price(p):
    """What the pictures of this Short that are made anew ask: flowplan.short_price. Nothing chosen yet = a whole new Short."""
    from whatifs import flowplan as FP, onestart as ONE
    if not on() or not isinstance(p.get("new"), list): return FP.short_price()
    return FP.short_price({"secs": [(p.get("new_s") or {}).get(str(k), FP.MOST_S) for k in p["new"]], "scenes": len(p["new"]), "rides": ONE.waiting(p)})


# ------------------------------------------------------------------ the film's clip as a phone picture
def _net():
    """The clips' own sharpener (cloud_motion) on this machine's processor."""
    import torch, urllib.request
    from torch import nn
    from whatifs import cloud_motion as CM
    at = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", CM.SHARP_AT)
    if not os.path.isfile(at) or hashlib.sha256(open(at, "rb").read()).hexdigest() != CM.SHARP_SHA:
        b = urllib.request.urlopen(CM.SHARP_URL, timeout=120).read()
        if hashlib.sha256(b).hexdigest() != CM.SHARP_SHA: raise RuntimeError("the sharpener is not the one that was tried")
        os.makedirs(os.path.dirname(at), exist_ok=True)
        with open(at, "wb") as f: f.write(b)
    body = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
    for _ in range(16): body += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
    net = nn.Module(); net.body = nn.ModuleList(body + [nn.Conv2d(64, 48, 3, 1, 1)]); d = torch.load(at, map_location="cpu", weights_only=True); net.load_state_dict(d.get("params", d)); net.eval(); torch.set_num_threads(os.cpu_count() or 2); return net


def _sharper(net):
    from whatifs import cloud_motion as CM
    return lambda im: CM.sharpen(net, [im], W, H)[0]


def cut(source, at, dest, still):
    """The window `at` of the film's clip as a clip of 1080 x 1920 and its first picture: drawn lines made crisp again, never merely enlarged. Raises where that cannot be done."""
    import cv2, numpy as np
    from whatifs import truecolour as TC
    sharp = _sharper(_net()); cap = cv2.VideoCapture(source); rate = cap.get(cv2.CAP_PROP_FPS) or 24.0; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); every = 2 if rate > 45 else 1      # the phone version is drawn at 30 pictures a second
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); small = (480, 854) if h >= 1600 else (408, 720); z = small[1] / h; part = h * W / H      # back to about the size in which its lines were made
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{rate / every:g}", "-i", "-", "-an", "-vf", TC.CODED, "-c:v", "libx264", "-crf", "18", "-preset", "medium", *TC.TAGS, dest], stdin=subprocess.PIPE); k = made = 0
    try:
        while True:
            ok, f = cap.read()
            if not ok: break
            if k % every == 0:
                x = (at[0] + (at[1] - at[0]) * k / max(1, n - 1)) * w; zx = small[0] / part
                f = cv2.warpAffine(cv2.GaussianBlur(f, (0, 0), .55) if z < 1 else f, np.float32([[zx, 0, -x * zx], [0, z, 0]]), small, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                big = sharp(f[:, :, ::-1])[:, :, ::-1]; enc.stdin.write(np.ascontiguousarray(big, np.uint8).tobytes())
                if not made: cv2.imwrite(still, big)
                made += 1
            k += 1
    finally: cap.release(); enc.stdin.close(); enc.wait(timeout=300)
    if enc.returncode or made < 12: raise RuntimeError("the window was not cut out of the film's clip")


def lay_in(lid, script, p, ups, src, keep):
    """The views of this Short that are its film's own, in their places: {view}. Each is a picture of 1080 x 1920 with its finished clip (clips()); one that cannot be cut is made anew with the others."""
    own = p.get("own")
    if not on() or not own: return set()
    from whatifs import paintshot as PS
    import copy
    done, bad = set(), {}
    for i, P in enumerate(ups):
        k = P.get("at") if isinstance(P, dict) else None; at = own.get(str(k)) if isinstance(k, int) else None
        if not at or k in bad: continue
        rel = f"fields/own_{re.sub(r'[^A-Za-z0-9]', '', str(p['ep']))}_{k}"; c = clip_of(script, k)
        try:
            if not c: raise RuntimeError("the film's clip is gone")
            if not all(os.path.isfile(os.path.join(src, rel + z)) for z in (".mp4", ".png")):
                if not os.path.isfile(os.path.join(src, c["pic"])):
                    from whatifs import setfilm as SF
                    SF._back({"id": lid}, src, "alive")
                cut(os.path.join(src, c["pic"]), at, os.path.join(src, rel + ".part.mp4"), os.path.join(src, rel + ".png")); os.replace(os.path.join(src, rel + ".part.mp4"), os.path.join(src, rel + ".mp4"))
        except Exception as e: bad[k] = f"{type(e).__name__}: {scrub(e)[:80]}"; continue
        Q = PS.film([PS.place(rel + ".png")], secs=P["secs"], camera={"push": [1, 1]}, w=W, h=H, fps=P.get("fps") or 30); Q["layers"][0]["flow"] = hashlib.sha256(f"{rel}|{at}".encode()).hexdigest()[:12]; Q.update(at=k, own_view=rel)
        if P.get("trim"): Q["trim"] = copy.deepcopy(P["trim"])
        ups[i] = Q; done.add(i)
    for k, why in bad.items(): own.pop(str(k), None); log(f"scene of {lid}: shot {k + 1} is made anew after all: {why}", "WARN", p.get("ep"))
    if bad: p["new"] = sorted({*p.get("new", []), *bad}); keep()
    return done


def clips(ups, script):
    """{an own view's name: the clip that lies for it}: what the film knows of it (where its blow lands, where it settles) stays true, its length and seconds are the same."""
    from whatifs import paintalive as PA
    out = {}
    for _i, _j, x in PA.views(ups):
        if not x.get("own_view"): continue
        c = clip_of(script, x["at"])
        if c: out[PA.name_of(x)] = {**{k: v for k, v in c.items() if k not in ("part", "soft", "smooth", "by")}, "pic": x["own_view"] + ".mp4", "still": x["own_view"] + ".png", "lent": True}
    return out
