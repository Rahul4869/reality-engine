"""The finishing look of a painted scene: one light for the whole scene, colour, depth, glow and crisp lines, in the pass that encodes it. See docs/CURRENT/SYSTEM.md."""
import os
import subprocess

from whatifs import truecolour as TC

TO, MOST, PICTURES, CUBE = .51, .64, 8, 33      # the mean light a scene is brought to, the strongest gamma, the pictures it is measured from, the points of its cube
MARK = "finished"
WORK_S = .20              # seconds of one processor a finished picture of 1080p costs beside its drawing (measured 30 Dec 2026 on the online machines: 0.16)
NEAR_LIGHT, NEAR_SKIN, NEAR_PULL = .08, .07, .5      # job 117 lesson 6: a shot whose mean light (0..1) or skin colour (red green blue, 0..1) stands this far from BOTH its neighbours' is pulled this share of the way back
NEAR_LOOKS = 5           # the pictures of a shot its light and skin are read from
NEAR_WHY = r"night|dark|moon|star|magic|spell|glow|flash|lightning|fire|flame|explosion|blast|dream|storm|torch|candle|neon|sunset|dawn|shadow|cave|blind"      # a story reason for a shot of its own light: never pulled


def on():
    """The cell PAINT_FINISH_ON."""
    from whatifs.core import S
    return bool(S("PAINT_FINISH_ON", bool))


def _say(what, e=None, level="WARN", ep=""):
    try: from whatifs.core import log, scrub      # their machine has no core.py: there it is printed
    except ImportError: print(f"[{level}] {what}" + (f" ({type(e).__name__})" if e else ""), flush=True); return
    log(what + (f" ({scrub(e)[:120]})" if e else ""), level, ep)


def version():
    """The look's own fingerprint: a finished file never stands under an unfinished one's name."""
    import hashlib
    with open(os.path.abspath(__file__), "rb") as f: return hashlib.md5(f.read()).hexdigest()[:8]


def _luma():
    import numpy as np
    return np.array([.2126, .7152, .0722], np.float32)


def gamma(ys, to=TO, most=MOST):
    """The one gamma in [most, 1] that brings the mean light of these values to `to`; a scene that is bright enough keeps its own."""
    import numpy as np
    if ys.mean() >= to: return 1.0
    lo, hi = most, 1.0
    for _ in range(18):
        g = (lo + hi) / 2; lo, hi = (g, hi) if np.power(ys, g).mean() > to else (lo, g)
    return max(most, (lo + hi) / 2)


def look(a, g):
    """Colours (n x 3, red green blue, 0 to 1) as they leave: the light lifted while ink and night stay black, pale colours gain most, skin keeps its tone, cool shadows and warm light."""
    import numpy as np
    K = _luma(); y = np.clip(a @ K, 1e-4, 1); w = np.clip(y / .10, 0, 1); y2 = y * (1 - w) + np.power(y, g) * w
    y2 = np.clip(y2 + .16 * (y2 - .5) * (1 - np.abs(2 * y2 - 1)), 0, 1); b = np.clip(a * (y2 / y)[..., None], 0, 1.4)
    mx, mn = b.max(-1), b.min(-1); s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0); l = (b @ K)[..., None]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (b[..., 1] - b[..., 2]), 2 * b[..., 0] - b[..., 1] - b[..., 2])); skin = np.clip(1 - np.abs(hue - 28) / 22, 0, 1) * (s < .62)
    k = 1 + (.34 * (1 - s) + .10) * (1 - .75 * skin); b = l + (b - l) * k[..., None]; t = y2[..., None]
    b = b + (1 - t) ** 2 * np.array([-.016, .000, .030], np.float32) * np.clip(t / .12, 0, 1) + t ** 2 * np.array([.022, .008, -.022], np.float32) * (1 - np.clip((t - .93) / .07, 0, 1))
    return np.clip(b, 0, 1)


def cube(pictures):
    """The scene's cube as text, from some of its pictures (blue green red, 0 to 255): (text, gamma). The same pictures, the same cube."""
    import numpy as np
    F = np.concatenate([np.asarray(p).reshape(-1, 3)[:, ::-1] for p in pictures]).astype(np.float32) / 255; g = gamma(np.clip(F @ _luma(), 1e-4, 1))
    v = np.linspace(0, 1, CUBE, dtype=np.float32); B, G, R = np.meshgrid(v, v, v, indexing="ij"); C = look(np.stack([R, G, B], -1).reshape(-1, 3), g)
    return f"LUT_3D_SIZE {CUBE}\n" + "\n".join("%.5f %.5f %.5f" % tuple(c) for c in C) + "\n", g


def graph(cubefile, w, h):
    """ffmpeg's filter for a scene of w x h: its cube; depth, so that near and far part from each other; what shines glows; ink is crisp. The two soft pictures are made small, which looks the same and costs a tenth."""
    k = max(w, h) / 1920; f = str(cubefile).replace("\\", "/").replace(":", "\\:"); sw, sh = max(2, w // 8 * 2 // 2), max(2, h // 8 * 2 // 2); up = f"scale={w}:{h}:flags=bilinear"
    return (f"lut3d=file='{f}':interp=tetrahedral,format=gbrp,split=3[a][b][c];[b]scale={sw}:{sh}:flags=area,gblur=sigma={34 * k / 8:.2f},{up}[soft];[a][soft]mix=inputs=2:weights='1.2 -0.2':scale=1[deep];"
            f"[c]scale={w // 2}:{h // 2}:flags=area,curves=all='0/0 0.70/0 0.86/0.35 1/1',scale={sw}:{sh}:flags=area,gblur=sigma={16 * k / 8:.2f},{up}[glow];[deep][glow]blend=all_mode=screen:all_opacity=0.42,scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,{TC.SAYS},unsharp=5:5:0.55:5:5:0,format=yuv420p")


def finished(path):
    """Has this file been through the finish already? It says so itself."""
    try: return MARK in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60).stdout
    except Exception: return False


def words(code, cubefile, w, h):
    """An encoder's own words with the finish before them, and the mark by which a second pass is refused."""
    c = list(code); g = graph(cubefile, w, h)
    if "-vf" in c: i = c.index("-vf") + 1; c[i] = g + "," + c[i]
    else: c = ["-vf", g] + c
    return c + ["-metadata", f"comment={MARK}"]


def scene(plan, picture, frames, folder, to, ep=""):
    """The cube of one scene, written to `to`: from eight pictures over its whole length, whichever part of it is drawn; "" = it goes in as it is (finished before, or a fault, with one line in the log). picture(n) = its picture n."""
    try:
        clips = [str((L.get("film") or {}).get("pic") or "") for L in plan.get("layers") or () if isinstance(L, dict) and isinstance(L.get("film"), dict)]
        if any(c and finished(os.path.join(folder, c)) for c in clips): _say("a scene is finished already: no second pass", None, "INFO", ep); return ""
        text, _g = cube([picture(int((k + .5) * frames / PICTURES))[::6, ::6].copy() for k in range(PICTURES)])
        with open(to, "w", encoding="ascii", newline="\n") as f: f.write(text)
        return to
    except Exception as e:
        _say("a scene goes in without its finish", e, "WARN", ep); return ""


def pictures(plan, folder, frames, first, count, w, h, ep=""):
    """The Short's road: the pictures f<n>.jpg of one scene, `count` from `first`, finished where they lie. A fault leaves them as they are."""
    import tempfile
    import cv2
    to = os.path.join(frames, "scene.cube")
    if not scene(plan, lambda n: cv2.imread(os.path.join(frames, f"f{first + n:05d}.jpg")), count, folder, to, ep): return False
    try:
        with tempfile.TemporaryDirectory(dir=frames) as got:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-start_number", str(first), "-i", os.path.join(frames, "f%05d.jpg"), "-frames:v", str(count), "-vf", graph(to, w, h) + ",scale=in_color_matrix=bt709:in_range=tv:out_color_matrix=bt601:out_range=pc,format=yuvj420p,setparams=range=pc:colorspace=bt470bg", "-start_number", str(first), "-q:v", "2",
                            os.path.join(got, "f%05d.jpg")], check=True, timeout=600, capture_output=True)
            made = sorted(os.listdir(got))
            if len(made) != count: raise RuntimeError(f"{len(made)} of {count} pictures came back")
            for f in made: os.replace(os.path.join(got, f), os.path.join(frames, f))
        return True
    except Exception as e:
        _say("a scene of the Short goes in without its finish", e, "WARN", ep); return False


def _skin(bgr):
    """The mean colour (red green blue, 0..1) of the skin-toned points of a picture (job 117 lesson 6: skin by its colour, the same hue band as look() keeps), None = too little of it."""
    import numpy as np
    a = np.asarray(bgr, np.float32)[..., ::-1].reshape(-1, 3) / 255; mx, mn = a.max(1), a.min(1); s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    hue = np.degrees(np.arctan2(np.sqrt(3) * (a[:, 1] - a[:, 2]), 2 * a[:, 0] - a[:, 1] - a[:, 2])); m = (np.abs(hue - 28) < 14) & (s > .18) & (s < .62) & (mx > .25)
    return [float(x) for x in a[m].mean(0)] if m.mean() > .01 else None


def measure(path, looks=NEAR_LOOKS):
    """A finished shot as a viewer sees it: {"light": its mean light, "skin": its skin's mean colour or None}; None = it could not be read."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(str(path)); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); got = []
    for k in range(looks):
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int((k + .5) * n / looks))); ok, f = cap.read()
        if ok:
            if TC.shifted(str(path)): f = TC.seen(f)
            got.append(f[::4, ::4])
    cap.release()
    if not got: return None
    light = float(np.mean([(np.asarray(f, np.float32)[..., ::-1] / 255) @ _luma() for f in got])); skins = [x for x in (_skin(f) for f in got) if x]
    return {"light": light, "skin": [float(v) for v in np.mean(skins, 0)] if skins else None}


def pulls(stats, why=()):
    """Job 117 lesson 6 (pure): which shot is pulled how far: {index: [gain red, gain green, gain blue]}. A shot is an outlier only where its light or its skin stands more than NEAR_LIGHT / NEAR_SKIN
    from BOTH neighbours on the same side (the first and last shot have one neighbour and are never pulled), and no story reason (why[i] words, NEAR_WHY) explains it; it is pulled NEAR_PULL of the way
    to its neighbours' mean, and nothing else moves: never a whole-film flattening."""
    import re
    import numpy as np
    out = {}
    for i in range(1, len(stats) - 1):
        a, me, b = stats[i - 1], stats[i], stats[i + 1]
        if not (a and me and b) or re.search(NEAR_WHY, str(why[i] if i < len(why) else ""), re.I): continue
        g = np.ones(3)
        side = lambda x, y, z: (x - y > 0) == (x - z > 0)
        if abs(me["light"] - a["light"]) > NEAR_LIGHT and abs(me["light"] - b["light"]) > NEAR_LIGHT and side(me["light"], a["light"], b["light"]):
            to = (a["light"] + b["light"]) / 2; g *= (me["light"] + NEAR_PULL * (to - me["light"])) / max(me["light"], 1e-3)
        if me.get("skin") and a.get("skin") and b.get("skin"):
            m, x, y = (np.array(v) for v in (me["skin"], a["skin"], b["skin"]))
            if np.abs(m - x).max() > NEAR_SKIN and np.abs(m - y).max() > NEAR_SKIN:
                to = (x + y) / 2; now = m * g; g = g * (now + NEAR_PULL * (to - now)) / np.maximum(now, 1e-3)
        if np.abs(g - 1).max() > .01: out[i] = [round(float(v), 4) for v in np.clip(g, .5, 2.0)]
    return out


def neighbours(paths, why=(), fps=30, ep=""):
    """Job 117 lesson 6: the finished shots of a film, read as a viewer sees them and compared with the shot before and after; an outlier that no story reason explains is coded once more, pulled half
    the way (its file stays in its place and its shape). Returns {index: gains}; a fault leaves the shot as it is."""
    from whatifs import comicstage as CG
    try:
        stats = [measure(p) for p in paths]; todo = pulls(stats, why)
    except Exception as e:
        _say("the shots' light was not compared with their neighbours'", e, "WARN", ep); return {}
    for i, (r, g, b) in todo.items():
        tmp = str(paths[i]) + ".near.mp4"
        try:
            c = list(CG.code_words(fps)); k = c.index("-vf") + 1
            c[k] = f"colorchannelmixer=rr={r:.4f}:gg={g:.4f}:bb={b:.4f}," + c[k]
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(paths[i]), "-an", *c, tmp], check=True, timeout=900, capture_output=True); os.replace(tmp, paths[i])
            _say(f"shot {i + 1} stood apart from its neighbours in light or skin: pulled half the way ({r:.2f} {g:.2f} {b:.2f})", None, "INFO", ep)
        except Exception as e:
            _say(f"shot {i + 1} stands apart from its neighbours and stays so", e, "WARN", ep)
            if os.path.exists(tmp): os.remove(tmp)
    return todo
