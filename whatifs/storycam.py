"""THE STORY ROAD, the camera over every finished shot: a quick push to the deed or the face, a jolt when something heavy lands, each on the second of its cause; and how much of a film moves by itself. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026, the owner: what-ifs are about QUICK motions and actions): a bought clip is ordered with a camera that stands still (a moving one bent faces), so the first finished film was watched through a window. A camera laid over the
# finished clip bends nobody and costs nothing. NO MOVE WITHOUT A CAUSE: the cause is a sound of the story that stands on a deed (storysound.score), the place is where the picture moves by itself in that moment, and what does nothing stays as it is:
# a shot laid together by code and a clip cut by hand have their own camera (storylayer, storycut), a shot that is still on purpose (storycut.STANDS, take held, "locked") has none. No face in the picture is ever cut by it.
# Laid over the shots only when the film is put together (storyrun.film): the archive keeps the bare ones, so the same film made again gets the same camera once.
from __future__ import annotations
import math, os, re, subprocess

from whatifs.core import log, scrub

SEE, STEP = (180, 320), 12         # the small grey pictures that are compared, and how many a second
DOT, NONE = 10.0, 0.5              # a dot moves by itself when it changed by so many of 255 levels after the camera's own way is taken out; under so many per cent of the dots nothing does
HEAVY = re.compile(r"^(?:thud(?!_soft)|table_bang|.*_slam|.*crash|.*_break|(?!icecream).*_fall$|explosion|metal_clang|hammer|gong|thunder$|box_down|boots_heavy|door_knock_hard|steps_giant)")
SHARP = re.compile(r"^(?:splash|splat|plop|.*snap|.*crack|.*squeak|.*rip$|.*tear$|dive|balloon|ball_bounce|.*_drop$|.*roar|.*scream|car_brake|bus_brakes|firework|clap_one|bite|camera_shutter|wing_flap|birds_take_off|cloth_flap|squeak_up|icecream_fall)")
FACE = re.compile(r"^(?:gasp|shriek|gulp|sneeze|.*laugh|.*giggle|grunt|yawn|crowd_gasp)")
JOLTS, APART_S = 3, 2.5            # so many jolts in a film at most, and so far from one another
PUSH, FEW, TRAVEL = (1.08, 1.24), 1.12, 0.17      # how near a push goes, at least and at most, and at most with a figure in it; a clip whose own camera takes the picture so far (of its width) gets none: measured 25 Dec on 32 shots, those that stand 0 to 0.14, those that travel 0.19 to 1.07
CREEP = 0.045                      # ... and so much nearer it creeps in a second before the push, to make room for it, and after it
IN_S, CLOSE = 0.18, 0.38           # the way in; a head that fills so much of the height is near enough
EDGE, HAIR = 0.02, 0.35            # so much room stays round a head; so much of a face its hair stands above it


# ------------------------------------------------------------------ what moves by itself
def small(path, step=STEP):
    import numpy as np
    w, h = SEE; raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-an", "-vf", f"fps={step},scale={w}:{h}:force_original_aspect_ratio=increase:flags=area,crop={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=300).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)

def _step(a, b):
    """The camera's own step from one small picture to the next (nearer, aside, turned), and the share of the picture that agrees on it; (None, 0.0) = none was found."""
    import cv2
    pts = cv2.goodFeaturesToTrack(a, 300, 0.01, 6)
    if pts is None or len(pts) < 12: return None, 0.0
    to, ok, _e = cv2.calcOpticalFlowPyrLK(a, b, pts, None, winSize=(15, 15), maxLevel=3); ok = ok[:, 0] == 1
    if ok.sum() < 12: return None, 0.0
    m, inl = cv2.estimateAffinePartial2D(pts[ok], to[ok], method=cv2.RANSAC, ransacReprojThreshold=0.8); return m, float(inl.mean()) if m is not None else 0.0

def travels(path):
    """How far the clip's own camera takes the picture, as a share of its width, at the farthest: a push on top of such a way fights it."""
    import numpy as np
    f = small(path); w, h = SEE; at = np.array([[w * x, h * y, 1.0] for x in (0.1, 0.5, 0.9) for y in (0.1, 0.5, 0.9)]).T; now, far = at, 0.0
    for a, b in zip(f, f[1:]):
        m, all_ = _step(a, b)
        if all_ > 0.5: now = np.vstack([m @ now, np.ones(9)]); far = max(far, float(np.hypot(*(now - at)[:2]).max()) / w)
    return far

def itself(a, b):
    """What changed from one small picture to the next when the camera's own way is taken out: a map of levels."""
    import cv2, numpy as np
    w, h = SEE; m, all_ = _step(a, b); was = cv2.warpAffine(a, m, (w, h), borderMode=cv2.BORDER_REPLICATE) if all_ > 0.35 else a
    soft = lambda x: cv2.GaussianBlur(x, (0, 0), 1.5).astype(np.float32); r = soft(b) - soft(was); r = np.abs(r - np.median(r)); r[:8] = r[-8:] = 0; r[:, :6] = r[:, -6:] = 0; return r

def moves(path):
    """[(second, per cent of the picture that moves by itself, (left, top, right, bottom) of it or None)] of a clip."""
    import numpy as np
    f = small(path); w, h = SEE; out = []
    for i in range(len(f) - 1):
        m = itself(f[i], f[i + 1]) > DOT; y, x = np.nonzero(m); box = tuple(float(v) for v in (np.percentile(x, 15) / w, np.percentile(y, 15) / h, np.percentile(x, 85) / w, np.percentile(y, 85) / h)) if len(x) >= 20 else None; out.append(((i + 1) / STEP, 100.0 * float(m.mean()), box))
    return out

def stands(path, ordered=()):
    """Per cent of a film in which nothing moves by itself, whatever its camera does: a picture that only comes nearer stands still. ordered = the seconds in which it stands on purpose (still): they do not count."""
    m = [p for t, p, _b in moves(path) if not any(a <= t <= b for a, b in ordered)]; return round(100.0 * sum(p < NONE for p in m) / max(1, len(m)), 1)

def _on_purpose(x):
    from whatifs import storycut as CUT
    return x.get("take") == "held" or bool(CUT.STANDS.search(f"{x.get('act') or ''} {x.get('end') or ''}"))

def still(st, pl):
    """[(from, to)] of a film in which its picture stands because its story says so. A hush in its sound is none: under it the picture goes on."""
    from whatifs import storyshort as ST
    return [(float(s["start"]), float(s["end"])) for x, s in zip(ST.shots(st), pl["shots"]) if _on_purpose(x)]


# ------------------------------------------------------------------ which shot gets which move, and why
STEPS = re.compile(r"steps?$|^steps_|^breath|^sigh|^small_feet|^run_")      # they go on through a shot: no camera answers each of them

def kind(what): return "jolt" if HEAVY.match(what) else "face" if FACE.match(what) else "deed" if SHARP.match(what) else ""

def main(whats):
    """Which of a shot's sounds is that of its deed, by place: something heavy that lands, else something sharp, else a person's own sound; a sound that stands alone is it too. None = nothing says which."""
    return next((i for w in ("jolt", "deed", "face") for i, x in enumerate(whats) if kind(x) == w), 0 if len(whats) == 1 and not STEPS.search(whats[0]) else None)

def _own_camera(st):
    """The shots of a film whose clip was cut by hand, with a camera of its own (storycut)."""
    import json
    from whatifs import storylayer as LAY
    try:
        with open(LAY.cuts(str(st.get("id") or "none")), encoding="utf-8") as f: return {int(k) for k, x in json.load(f).items() if "clip" in x and x.get("view")}
    except (OSError, ValueError): return set()

def causes(st, pl, hits):
    """{shot: [(second in the shot, kind)]}: the sounds of the story in the shots that have no camera of their own and are not still on purpose; kind "" = a sound that answers a deed only when the picture moves with it (way).
    hits = storysound.score's, in the film's seconds. No more than JOLTS jolts in a film, APART_S from one another."""
    from whatifs import storyshort as ST
    own, out, last, n = _own_camera(st), {}, -APART_S, 0
    for k, (x, s) in enumerate(zip(ST.shots(st), pl["shots"]), 1):
        if x.get("layers") or k in own or _on_purpose(x) or re.search(r"\b(?:locked|does not move)\b", x["camera"], re.I): continue
        out[k] = []
        for t, w in sorted(hits):
            if not s["start"] - 1e-6 <= t < s["end"] - 0.15 or STEPS.search(w): continue
            what = kind(w)
            if what == "jolt" and (n >= JOLTS or t - last < APART_S): what = "deed"
            if what == "jolt": last, n = t, n + 1
            out[k].append((round(t - s["start"], 3), what))
    return out

def _faces(clip, a, b, hair=HAIR):
    """The heads that stand in a clip between two of its seconds, each as the one box that holds it wherever it went: found in at least three of the looks at it. The finder's box begins at the brow: the hair is added."""
    from whatifs import storyplace as WORDS
    out = []
    for q in WORDS.faces(WORDS._frames(clip, a, b, max(3, min(12, round(4 * (b - a)))))):
        for g in out:
            m = g[-1]; w, h = min(m[2], q[2]) - max(m[0], q[0]), min(m[3], q[3]) - max(m[1], q[1])
            if w > 0 and h > 0 and w * h > 0.3 * min((m[2] - m[0]) * (m[3] - m[1]), (q[2] - q[0]) * (q[3] - q[1])): g.append(q); break
        else: out.append([q])
    whole = [tuple(float(f(z[i] for z in g)) for i, f in enumerate((min, min, max, max))) for g in out if len(g) >= 3]; return [(x, y - hair * (d - y), z, d) for x, y, z, d in whole]

def _crowns(clip, t, wd):
    """The crown of everybody who stands whole in a clip at second t, each as a small box: the finder of faces misses who looks up or away (a push cut off the grandmother of FLOAT, 25 Dec 2026), our own cutter does not. None = it could not work here."""
    import cv2, numpy as np
    from whatifs import storymask as MASK, storyplace as WORDS
    try:
        pic = os.path.join(wd, "crowns.png"); cv2.imwrite(pic, WORDS._frames(clip, t, t, 1)[0]); a = MASK.whole(cv2.imread(MASK.masked(pic, os.path.join(wd, "crowns_mask.png")), 0).astype(np.float32) / 255); H, W = a.shape; n, lab, st, _ = cv2.connectedComponentsWithStats(np.uint8(a > 0.5)); out = []
        for i in range(1, n):
            y = int(st[i][1]); x = float(np.nonzero(lab[y + 2 if y + 2 < H else y] == i)[0].mean()) / W if st[i][4] >= 0.012 * W * H and y > 2 else None
            if x is not None: out.append((max(0.0, x - 0.03), y / H, min(1.0, x + 0.03), y / H + 0.04))
        return out
    except Exception as e: log(f"NOT CHECKED: whether a push cuts off somebody's head was asked of the finder of faces alone ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return None

def aimed(at, faces, deed, most, thing=None, up=0.0):
    """{"at", "zoom"}: as near to `at` as `most`, with every face that is whole in the picture still whole in it, all of the deed, and all of the thing of the shot, wherever it lies while the view is so near, clear of the app's own text (storyclear) in a picture that is lifted by `up`; None = that
    would be hardly nearer."""
    from whatifs import storyclear as CLEAR
    whole = [((f[0], max(EDGE, f[1]), f[2], f[3]), EDGE) for f in faces if f[0] >= 0 and f[2] <= 1] + ([(deed, 0.0)] if deed else [])
    far = {"at": [0.5, 0.5], "zoom": 1.0}; may = max(CLEAR.PART, CLEAR.hidden(CLEAR.shown(thing, far, up)) + 0.02) if thing else 1.0
    for i in range(int(round((most - PUSH[0]) / 0.02)), -1, -1):
        z = PUSH[0] + 0.02 * i; r = 0.5 / z
        for clear in (CLEAR.room(thing, z, up), ()) if thing else ((),):      # all of the thing clear; where a face forbids that, no more of it covered than without the push
            lo, hi = [r, r], [1 - r, 1 - r]
            for f, e in whole:
                for j in (0, 1): lo[j], hi[j] = max(lo[j], min(1 - r, f[j + 2] + e - r)), min(hi[j], max(r, f[j] - e + r - (up / z if j else 0.0)))
            for j, (a, b) in enumerate(clear): lo[j], hi[j] = max(lo[j], min(1 - r, a)), min(hi[j], max(r, b))
            if lo[0] > hi[0] + 1e-6 or lo[1] > hi[1] + 1e-6: continue
            got = {"at": [round(min(max(c, a), b), 4) for c, a, b in zip(at, lo, hi)], "zoom": round(z, 3)}
            if not thing or CLEAR.hidden(CLEAR.shown(thing, got, up)) <= may: return got
    return None

def way(why, moved, faces, secs, base=None, named=0, calm=False, crowns=None, marks=(), up=0.0):
    """The camera of one shot: (keys as storylayer reads them, [seconds of a jolt]). why = its causes, moved = moves() of it in its own seconds, faces = a function of (from, to), base = the way its paper names, named = how many figures it names,
    crowns = a function of the second: who stands there, by the cutter; their crowns stay in the picture. marks = where the thing of the shot lies, up = how far its picture is lifted (storyclear): a push keeps it clear of the app's own text where it arrives and at the end. calm = only a blow moves it: it opens the film, whose first picture was chosen as it is, the two shots before it were pushed already, or its own camera travels. The deed first: the sharp sound, or the strongest movement of the shot when any sound stands on it; then a person's own sound. A blow only shakes the picture: a push made the fall before it small (the bed, SNORE). Where none of its figures is found by a face, nobody knows what the push would cut: none."""
    from whatifs import storyclear as CLEAR, storylayer as LAY
    jolts = [t for t, w in why if w == "jolt"]; keys = list(base or [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}]); top = max(moved, key=lambda m: m[1], default=(0.0, 0.0, None)); mid = lambda q: [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2]
    what, t = next(((w, a) for w in ("deed", "face") for a, w_ in why if w_ == w), ("", 0.0))
    if not what and top[1] >= 1.0 and any(abs(a - top[0]) <= 0.35 for a, w in why if w != "jolt"): what, t = "deed", top[0]
    if calm or not what or t < 0.12 or secs - t < 0.45: return keys, jolts
    fs = faces(max(0.0, t - 0.1), min(secs, t + 0.3)); big = max(fs, key=lambda f: (f[2] - f[0]) * (f[3] - f[1]), default=None)
    if big and big[3] - big[1] >= CLOSE: return keys, jolts
    if len(fs) < named: fs = fs + [f for f in faces(0.0, secs) if not any(min(f[2], g[2]) > max(f[0], g[0]) and min(f[3], g[3]) > max(f[1], g[1]) for g in fs)]      # who looks away just now is kept whole too
    if named and not fs: return keys, jolts
    near = [b for a, p, b in moved if b and p >= NONE and t - 0.1 <= a <= t + 1.0]; deed = tuple(f(b[i] for b in near) for i, f in enumerate((min, min, max, max))) if near else None; now = max((m for m in moved if m[2] and abs(m[0] - t) <= 0.25), key=lambda m: m[1], default=None)
    ends = [b for b in (CLEAR.at(marks, t + IN_S), CLEAR.at(marks, secs)) if b]; thing = [f(b[i] for b in ends) for i, f in enumerate((min, min, max, max))] if ends else None      # everywhere it goes while the view is near
    to = mid(big) if what == "face" and big else mid(now[2]) if now else mid(big) if big else None; got = aimed(to, fs, deed, FEW if named else PUSH[1], thing, up) if to else None; got = aimed(to, fs + tops, deed, FEW if named else PUSH[1], thing, up) if got and crowns and (tops := crowns(t)) else got
    if not got: return keys, jolts
    was = LAY._now(keys, t); on = was["zoom"] if base else 1 + min(CREEP * t, (got["zoom"] - 1) / 3); u = 0.0 if base else (on - 1) / (got["zoom"] - 1)      # the wind-up: it leans towards the place before it goes there
    keys = [k for k in keys if k["t"] < t - 1e-6] + [{"t": round(t, 3), "at": [round(p + (q - p) * u, 4) for p, q in zip(was["at"], got["at"])], "zoom": round(on, 4), "how": "even"}, {"t": round(t + IN_S, 3), **got, "how": "over"}]
    if secs - t - IN_S > 0.3: keys.append({"t": round(secs, 3), "at": got["at"], "zoom": round(got["zoom"] + min(0.04, CREEP * (secs - t - IN_S)), 3), "how": "even"})
    return keys, jolts

def jolt(t, at):
    """How far the picture is thrown at second t by blows at the seconds `at`: down first, then back and forth, gone in a third of a second. (across, down), as shares of the picture."""
    x = y = 0.0
    for a in at:
        d = t - a
        if 0 <= d < 0.35: g = math.exp(-d / 0.085); y += 0.017 * g * math.cos(2 * math.pi * 11 * d); x += 0.007 * g * math.sin(2 * math.pi * 9 * d)
    return x, y

def seen(keys, jolts, t):
    """The view of this camera at second t of the shot, as storylayer reads it: its way, and the throw of its blows, which brings it a little nearer too."""
    from whatifs import storylayer as LAY
    v = LAY._now(keys, t); x, y = jolt(t, jolts); z = max(v["zoom"], 1 + 0.045 * max((math.exp((a - t) / 0.17) for a in jolts if t >= a), default=0.0))
    return {"view": [{"t": 0.0, "at": [min(max(c, 0.5 / z), 1 - 0.5 / z) + d for c, d in zip(v["at"], (x, y))], "zoom": z}], "pieces": []}

def _write(clip, keys, jolts, slow, out, up=0.0):
    """The clip once more under this camera, as long and with as many pictures as it was; a blow throws it a little nearer too, which is the room it shakes in, and it goes back to its own size at once; up = how far it is lifted out of the app's own text (storyclear); slow = how much slower the film plays it, the keys are the shot's own seconds."""
    import cv2
    from whatifs import storyclear as CLEAR, storylayer as LAY
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; p = LAY.pipe(out, fps); i = 0
    try:
        while (r := cap.read())[0]:
            p.stdin.write(CLEAR.lifted(LAY.frame(seen(keys or [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}], jolts, i / fps * slow), r[1], 0.0), up).tobytes()); i += 1
    finally: cap.release(); p.stdin.close(); bad = p.wait()
    if bad or not i: raise RuntimeError("the shot could not be written")
    return out

def over(st, pl, clips, hits, wd, ep=None):
    """The film's shots under this camera, as files beside the bare ones, in their order; a shot nothing calls the camera to is its bare clip. The way of each stays with
    the plan of the shots ("cam"): the same clip, as long as it was, gets the same camera when only the film's sound is made anew. A shot whose thing lies under the app's own text is lifted out of it (storyclear.where said where it is; "up"). Never a reason to stop a film."""
    from whatifs import stagefilm as SF, storyclear as CLEAR, storypics as PICS, storyshort as ST, storytake as TK
    out, xs, did, near = list(clips), ST.shots(st), [], set(); why, clip_ = causes(st, pl, hits), {*ST.filmed(st), *SF.laid(st)}      # a shot laid from pieces has no camera of its own either; one whose stage fell back to its picture has (storypics.moved)
    rows = pl["shots"]; long, pace = [float(s["end"]) - float(s["start"]) for s in rows], [float(s.get("slow") or 1.0) for s in rows]; marks = [(s.get("thing") or {}).get("at") or [] for s in rows]
    bases = {k: CLEAR.steered(TK.moves(xs[k - 1].get("move") or SF.creep(st, k), {"at": [0.5, 0.5], "zoom": 1.0}, long[k - 1]), marks[k - 1]) for k in why if k in clip_ and (xs[k - 1].get("move") or SF.creep(st, k))}
    def whole(k):      # who stands whole in shot k: his crown by the cutter, else his face; [the whole picture] = somebody is in it and nobody knows where his head is
        n = long[k - 1] / pace[k - 1]; tops = _crowns(clips[k - 1], n / 2, wd); fs = [f for f in _faces(clips[k - 1], 0.0, n, 0.0) if not any(c[0] < f[2] and c[2] > f[0] for c in tops or ())]
        return [*(tops or []), *fs] or ([(0.0, 0.0, 1.0, 1.0)] if tops is None and xs[k - 1]["figures"] and not xs[k - 1].get("part") else [])
    try: ups = {k: (s.get("cam") or {}).get("up") or 0.0 for k, s in enumerate(rows, 1)} if all("up" in s["thing"] for s in rows if s.get("thing")) else CLEAR.lifts(st, pl, clips, bases, whole)
    except Exception as e: ups = {}; log(f"Short {ep}: no shot was lifted out of the app's own text ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
    for k, c in enumerate(clips, 1):
        up = ups.get(k, 0.0)
        if k not in why and not up: continue
        try:
            s, secs, slow, base = rows[k - 1], long[k - 1], pace[k - 1], bases.get(k)
            of, had = [PICS._print(c), round(secs, 2)], s.get("cam") or {}
            if had.get("of") == of: keys, jolts = had["keys"], had["jolts"]
            elif not why.get(k) and not base: keys, jolts = [], []
            else: keys, jolts = way(why[k], [(t * slow, p, b) for t, p, b in moves(c) if t * slow <= secs], lambda a, b: _faces(c, a / slow, b / slow), secs, base, len(xs[k - 1]["figures"]), k == 1 or {k - 1, k - 2} <= near or travels(c) > TRAVEL, lambda t: _crowns(c, t / slow, wd), marks[k - 1], up)
            if any(q.get("how") == "over" for q in keys): near.add(k)
            if len(keys) > 1 or jolts or up: out[k - 1] = _write(c, keys, jolts, slow, os.path.join(wd, f"cam{k - 1}.mp4"), *([up] if up else [])); did += [k] if len(keys) > 1 or jolts else []
            s["cam"] = {"of": of, "keys": keys, "jolts": jolts, **({"up": up} if up else {})}
        except Exception as e: s.pop("cam", None); log(f"shot {k} keeps the camera it was made with ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
    log(f"Short {ep}: the camera answers what happens in the shots {', '.join(map(str, did)) or 'none'}", "INFO", ep); return out
