"""The finishing look of a painted scene: one light for the whole scene, colour, depth, glow and crisp lines, in the pass that encodes it. See docs/CURRENT/SYSTEM.md."""
import os
import subprocess

from whatifs import truecolour as TC

TO, MOST, PICTURES, CUBE = .51, .64, 8, 33      # the mean light a scene is brought to, the strongest gamma, the pictures it is measured from, the points of its cube
FIRST_S, LEAST, LEAST_DARK, DEEPEST, INK, BLACK = 15.0, 85, 65, .36, .05, 12      # 1 Jan 2027: in the film's first seconds a scene's mean light (of 255) is this at least, in a kind that lives in the dark (DARK) a little less; the gamma that may do it, and where its ink begins; its black stays under this
DARK = ("UNCANNY", "MYSTERY")
MARK = "finished"
WORK_S = .20              # seconds of one processor a finished picture of 1080p costs beside its drawing (measured 30 Dec 2026 on the online machines: 0.16)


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


def look(a, g, ink=.10):
    """Colours (n x 3, red green blue, 0 to 1) as they leave: the light lifted while ink and night stay black, pale colours gain most, skin keeps its tone, cool shadows and warm light. ink = darker than this a colour is lifted less and less."""
    import numpy as np
    K = _luma(); y = np.clip(a @ K, 1e-4, 1); w = np.clip(y / ink, 0, 1); y2 = y * (1 - w) + np.power(y, g) * w
    y2 = np.clip(y2 + .16 * (y2 - .5) * (1 - np.abs(2 * y2 - 1)), 0, 1); b = np.clip(a * (y2 / y)[..., None], 0, 1.4)
    mx, mn = b.max(-1), b.min(-1); s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0); l = (b @ K)[..., None]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (b[..., 1] - b[..., 2]), 2 * b[..., 0] - b[..., 1] - b[..., 2])); skin = np.clip(1 - np.abs(hue - 28) / 22, 0, 1) * (s < .62)
    k = 1 + (.34 * (1 - s) + .10) * (1 - .75 * skin); b = l + (b - l) * k[..., None]; t = y2[..., None]
    b = b + (1 - t) ** 2 * np.array([-.016, .000, .030], np.float32) * np.clip(t / .12, 0, 1) + t ** 2 * np.array([.022, .008, -.022], np.float32) * (1 - np.clip((t - .93) / .07, 0, 1))
    return np.clip(b, 0, 1)


def lit(a, least):
    """(gamma, black) that bring these colours to a mean of `least` parts of 1 through look(): a stronger gamma than MOST, and what is then taken off so that the picture's own black stays black."""
    import numpy as np
    def out(g):
        y = look(a, g, INK) @ _luma(); low = float(np.percentile(y, 1)); d = max(0.0, low - .8 * BLACK / 255) if low > BLACK / 255 else 0.0
        return float(np.clip((y - d) / (1 - d), 0, 1).mean()), d
    lo, hi = DEEPEST, 1.0
    for _ in range(14):
        g = (lo + hi) / 2; lo, hi = (g, hi) if out(g)[0] > least else (lo, g)
    return lo, out(lo)[1]


def first_light(plans, starts, script):
    """The plans of the scenes that begin (starts: their seconds) in a film's or a Short's first FIRST_S seconds, each with the light it must have at least ("light"): it stands in the finished piece's name, and the finish reads it there."""
    if not on(): return list(plans)
    from whatifs import tellkind as TK
    least = LEAST_DARK if TK.of((script or {}).get("paper")) in DARK else LEAST
    return [{**P, "light": least} if isinstance(P, dict) and P.get("layers") and t < FIRST_S else P for P, t in zip(plans, starts)]


def cube(pictures, least=0):
    """The scene's cube as text, from some of its pictures (blue green red, 0 to 255): (text, gamma). The same pictures, the same cube. least = the mean light (of 255) it must reach."""
    import numpy as np
    F = np.concatenate([np.asarray(p).reshape(-1, 3)[:, ::-1] for p in pictures]).astype(np.float32) / 255; g, d, ink = gamma(np.clip(F @ _luma(), 1e-4, 1)), 0.0, .10
    if least and float((look(F, g) @ _luma()).mean()) < least / 255: (g, d), ink = lit(F, least / 255), INK
    v = np.linspace(0, 1, CUBE, dtype=np.float32); B, G, R = np.meshgrid(v, v, v, indexing="ij"); C = look(np.stack([R, G, B], -1).reshape(-1, 3), g, ink)
    if d: C = np.clip((C - d) / (1 - d), 0, 1)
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
    scene.why = ""
    try:
        clips = [str((L.get("film") or {}).get("pic") or "") for L in plan.get("layers") or () if isinstance(L, dict) and isinstance(L.get("film"), dict)]
        if any(c and finished(os.path.join(folder, c)) for c in clips): _say("a scene is finished already: no second pass", None, "INFO", ep); return ""
        text, _g = cube([picture(int((k + .5) * frames / PICTURES))[::6, ::6].copy() for k in range(PICTURES)], plan.get("light") or 0)
        with open(to, "w", encoding="ascii", newline="\n") as f: f.write(text)
        return to
    except Exception as e:
        scene.why = type(e).__name__; _say("a scene goes in without its finish", e, "WARN", ep); return ""
scene.why = ""      # why the last one has no cube; "" = it has one, or needs none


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
        own = getattr(e, "stderr", None)      # what ffmpeg itself said, not our long command
        _say("a scene of the Short goes in without its finish", RuntimeError(own.decode("utf-8", "replace").strip()[-110:]) if own else e, "WARN", ep); return False
