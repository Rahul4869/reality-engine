"""THE STORY ROAD, one soft effect laid over a finished shot by code: a flash, a light that changes, rain, snow, sparks, a shiver, a pulse. See docs/CURRENT/SYSTEM.md."""
# A shot's field "effect" names one of EFFECTS. Each is drawn for its own second of the shot, small and soft, in the warm look of the film: a light has a side it comes from and leaves the shadows deep, rain and snow have
# a near and a far layer. Nobody is painted on: an effect lies over the whole picture. "slow" is no drawing: the clip plays at half its speed (slowed).
from __future__ import annotations
import functools, math, random, re, subprocess
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

EFFECTS = ("white flash", "into white", "goes dark", "warm", "warm from below", "pink", "grey", "flicker", "pulse", "shiver", "squeeze", "rain", "snow", "sparks", "slow", "dawn", "dusk", "rush then still")
FPS = 30
WRITTEN, WRITTEN_MOST = ("stands", "typed", "deleted", "typed then deleted"), 32      # how words of our own stand over a shot (written), and the most letters they have
RUSH_S = 0.7                    # so long the street rushes before it stands still
BEAT = 72                       # a pulse without a heart of its own beats so often a minute


# ------------------------------------------------------------------ small tools
def _ease(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

@functools.lru_cache(maxsize=4)
def _place(h, w):
    """Each dot's place, 0 to 1 across and down, as two arrays."""
    import numpy as np
    return np.meshgrid(np.linspace(0, 1, w, dtype=np.float32), np.linspace(0, 1, h, dtype=np.float32))

def _soft(m, h, w):
    """A small map drawn large, without an edge."""
    import cv2
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC)[:, :, None]

def _small(h, w): return _place(max(8, h // 24), max(8, w // 24))

def _light(f, gain, lift=0.0, less=0.0):
    """The picture in another light: gain = what each color (blue, green, red) is multiplied by; the darkest places keep their depth. less = how much of its own color it loses."""
    import numpy as np
    g = f @ np.float32([0.114, 0.587, 0.299]); f = f + (g[:, :, None] - f) * less if less else f
    return f * np.float32(gain) + lift * (g[:, :, None] / 255) ** 2 * 255

def _side(h, w, u, wide=0.7, up=0.35):
    """How far a light that comes from the right and a little from above has reached each place at u (0 = nothing, 1 = everywhere)."""
    import numpy as np
    x, y = _small(h, w); far = ((1 - x) + up * y) / (1 + up); t = np.clip((u * (1 + wide) - far) / wide, 0, 1); return _soft(t * t * (3 - 2 * t), h, w)

def _lamp(h, w, at, r):
    import numpy as np
    x, y = _small(h, w); return _soft(np.exp(-(((x - at[0]) / r) ** 2 + ((y - at[1]) * h / w / r) ** 2)), h, w)


# ------------------------------------------------------------------ the lights
def _flash(f, u, t, secs): w = 1.0 if t < 0.05 else math.exp(-(t - 0.05) / 0.17); return f + (255 - f) * w
def _into(f, u, t, secs): w = _ease(secs - 0.45, secs - 0.05, t); return f * (1 + 0.6 * w) + (255 - f) * w * w
def _warm(f, u, t, secs): h, w = f.shape[:2]; k = _ease(0, 0.5, t); return f + (_light(f, (0.80, 0.97, 1.07), 0.05) + _lamp(h, w, (0.85, 0.2), 0.75) * (14, 34, 52) - f) * k
def _rises(f, u, t, secs):
    """A warm light wakes at the lower edge and climbs over the whole picture."""
    import numpy as np
    h, w = f.shape[:2]; _x, y = _small(h, w); up = np.clip((_ease(0, 0.8, u) * 1.6 - (1 - y)) / 0.6, 0, 1); m = _soft(up * up * (3 - 2 * up), h, w); return f + (_light(f, (0.76, 0.95, 1.07), 0.05) + _lamp(h, w, (0.5, 1.0), 0.95) * (12, 38, 62) - f) * m
def _pink(f, u, t, secs): h, w = f.shape[:2]; k = _ease(0, 0.5, t); return f + (_light(f, (0.98, 0.84, 1.08), 0.05) + _lamp(h, w, (0.5, 0.3), 0.9) * (30, 12, 40) - f) * k
def _grey(f, u, t, secs): k = _ease(0.1, 0.75, u); return f + (_light(f, (1.05, 1.0, 0.94), 0.02, less=0.62) * 0.95 + 5 - f) * k

def _dark(f, u, t, secs):
    """The light draws together to one spot in the middle and goes out."""
    import numpy as np
    h, w = f.shape[:2]; k = _ease(0.15, 0.9, u); x, y = _small(h, w); r = np.sqrt((x - 0.5) ** 2 + ((y - 0.45) * h / w) ** 2); open_ = 1.25 * (1 - k) + 0.02; m = np.clip((open_ - r) / 0.4 + 0.5, 0, 1); m = m * m * (3 - 2 * m)
    return f * (0.05 + 0.95 * _soft(np.float32(m), h, w) * (1 - 0.6 * k))

def _night(f): return _light(f, (0.62, 0.45, 0.36), 0.0, less=0.25)

def _dawn(f, u, t, secs):
    """Night; then a warm morning comes in from the right and goes over the whole picture."""
    h, w = f.shape[:2]; m = _side(h, w, _ease(0.0, 0.95, u) * 1.02); day = _light(f, (0.86, 0.99, 1.06), 0.03) + _lamp(h, w, (1.0, 0.15), 0.7) * (10, 34, 56) * _ease(0.2, 0.8, u); return _night(f) * (1 - m) + day * m

def _dusk(f, u, t, secs):
    """The day grows golden from the right, and the far side already turns blue."""
    h, w = f.shape[:2]; k = _ease(0.0, 0.9, u); m = _side(h, w, 1.0 - 0.45 * _ease(0.35, 1.0, u)); gold = _light(f, (0.62, 0.86, 1.04), 0.04) + _lamp(h, w, (1.0, 0.3), 0.8) * (6, 38, 72); blue = _light(f, (0.88, 0.66, 0.62), 0.0, less=0.1); return f * (1 - k) + (gold * m + blue * (1 - m)) * k

def _flicker(f, u, t, secs):
    """Candle light from below: it breathes and never jumps."""
    h, w = f.shape[:2]; n = 0.5 * math.sin(2 * math.pi * 2.3 * t) + 0.3 * math.sin(2 * math.pi * 5.1 * t + 1.7) + 0.2 * math.sin(2 * math.pi * 8.7 * t + 0.6); k = _ease(0, 0.4, t)
    return f + (_light(f, (0.74, 0.92, 1.05)) * (0.93 + 0.09 * n) + _lamp(h, w, (0.5 + 0.02 * n, 0.85), 0.8) * (8, 34, 62) * (0.8 + 0.35 * n) - f) * k


# ------------------------------------------------------------------ what moves the picture itself
def _zoomed(f, z, at=(0.5, 0.5), sx=None):
    import cv2, numpy as np
    h, w = f.shape[:2]; sx = z if sx is None else sx; return cv2.warpAffine(f, np.float32([[sx, 0, at[0] * w * (1 - sx)], [0, z, at[1] * h * (1 - z)]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def _pulse(f, u, t, secs):
    """The picture swells with each beat, two knocks as a heart has, and its edges draw in."""
    h, w = f.shape[:2]; e = sum(math.exp(-((t - b) / 0.07) ** 2) + 0.55 * math.exp(-((t - b - 0.24) / 0.08) ** 2) for b in (0.12 + i * 60.0 / BEAT for i in range(int(secs * BEAT / 60) + 1))); return _zoomed(f, 1.0 + 0.04 * e) * (1 - (0.30 * min(1.2, e) + 0.10) * (1 - _lamp(h, w, (0.5, 0.48), 0.72)) * (1, 1, 0.75))

def _rush(f, u, t, secs):
    """Everything streaks past whoever stands in the middle; at RUSH_S it stands dead still, sharp, in one frame."""
    import cv2, numpy as np
    if t >= RUSH_S: return f
    h, w = f.shape[:2]; side = cv2.resize(np.hstack([f[:, :w * 27 // 100], f[:, w * 82 // 100:]]), (w, h), interpolation=cv2.INTER_LINEAR)      # only what stands at the two sides, or he himself would fly past
    go = np.float32([[1, 0, -(t * 2.6 % 1) * w], [0, 1, 0.006 * h * math.sin(2 * math.pi * 9 * t)]]); by = cv2.blur(cv2.warpAffine(np.hstack([side, side]), go, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101), (max(3, w // 7) | 1, 1))
    x, y = _small(h, w); near = np.sqrt(((x - 0.5) / 0.34) ** 2 + ((y - 0.5) / 0.52) ** 2); m = np.clip((1.15 - near) / 0.35, 0, 1); m = _soft(np.float32(m * m * (3 - 2 * m)), h, w); return by * (1 - m) + f * m

def _shiver(f, u, t, secs):
    """Everything in it trembles in small waves, as cloth does; it comes and goes."""
    import cv2, numpy as np
    h, w = f.shape[:2]; a = w * 0.0052 * (0.45 + 0.55 * math.sin(2 * math.pi * 1.4 * t) ** 2); y = np.arange(h, dtype=np.float32)[:, None]; x = np.arange(w, dtype=np.float32)[None]; s = w / 1080
    return cv2.remap(f, np.float32(x + a * np.sin(y / (46 * s) + 2 * math.pi * 7.5 * t) + 0.5 * a * np.sin(x / (70 * s) - 2 * math.pi * 5 * t)), np.float32(y + 0.6 * a * np.sin(x / (58 * s) + 2 * math.pi * 6.5 * t)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def _squeeze(f, u, t, secs):
    """The whole picture is pressed flat and springs back as rubber does; behind it stands its own blur."""
    import cv2, numpy as np
    h, w = f.shape[:2]; t0 = min(0.45, 0.2 * secs); d = t - t0
    if d <= 0: return f
    y = 1 - 0.5 * _ease(0, 0.16, d) if d < 0.26 else 1 - 0.5 * math.exp(-(d - 0.26) / 0.26) * math.cos(2 * math.pi * (d - 0.26) / 0.42); y = min(1.12, y)
    if abs(y - 1) < 0.004: return f
    x = 1 + (1 - y) * 0.35; new = _zoomed(f, max(y, 0.3), (0.5, 1.0), sx=max(1.0, x)); top = h * (1 - y)
    if top <= 0: return new
    back = _zoomed(cv2.resize(cv2.GaussianBlur(cv2.resize(f, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), w / 190), (w, h), interpolation=cv2.INTER_CUBIC), 1.25) * 0.8; m = np.clip((np.arange(h, dtype=np.float32) - top) / (0.05 * h) + 0.5, 0, 1)[:, None, None]; return back * (1 - m) + new * m


# ------------------------------------------------------------------ what falls and glows: drawn small, laid on as light
def _drops(n, seed): r = random.Random(seed); return [(r.random(), r.random(), r.random(), r.random()) for _ in range(n)]

def _rain(f, u, t, secs):
    import cv2, numpy as np
    h, w = f.shape[:2]; H, W, s = h // 2, w // 2, w / 1080; f = _light(f, (0.99, 0.90, 0.84), 0.0, less=0.12); k = _ease(0, 0.4, t)
    for n, long, fast, thick, bright, blur, seed in ((170, 0.045, 1.5, 1, 105, 0.6, 5), (46, 0.11, 2.3, 2, 95, 1.4, 6)):
        c = np.zeros((H, W), np.uint8)
        for a, b, d, e in _drops(n, seed):
            L = long * (0.7 + 0.6 * d); y = (b + t * fast * (0.85 + 0.3 * e)) % (1 + L) - L; x = (a * 1.2 - 0.1) - 0.10 * y; cv2.line(c, (round(x * W * 16), round(y * H * 16)), (round((x - 0.10 * L * H / W) * W * 16), round((y + L) * H * 16)), int(bright * (0.5 + 0.5 * d)), max(1, round(thick * s)), cv2.LINE_AA, 4)
        f = f + cv2.resize(cv2.GaussianBlur(c, (0, 0), max(0.3, blur * s)), (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None] * np.float32([1.0, 0.96, 0.90]) * 0.85 * k
    return f

def _snow(f, u, t, secs):
    import cv2, numpy as np
    h, w = f.shape[:2]; H, W, s = h // 2, w // 2, w / 1080; f = _light(f, (1.03, 0.97, 0.93), 0.02, less=0.06)
    for n, r, fast, sway, bright, blur, seed in ((130, 1.6, 0.10, 0.010, 200, 0.9, 7), (60, 3.4, 0.17, 0.020, 225, 1.5, 8), (13, 10.0, 0.30, 0.035, 170, 6.0, 9)):
        c = np.zeros((H, W), np.uint8)
        for a, b, d, e in _drops(n, seed): y = (b + t * fast * (0.8 + 0.4 * e)) % 1.1 - 0.05; x = a + sway * math.sin(2 * math.pi * (0.35 + 0.3 * d) * t + 6.3 * e); cv2.circle(c, (round(x * W * 16), round(y * H * 16)), round(r * s * (0.7 + 0.6 * d) * 16), int(bright * (0.7 + 0.3 * e)), -1, cv2.LINE_AA, 4)
        m = cv2.resize(cv2.GaussianBlur(c, (0, 0), max(0.3, blur * s)), (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None].astype(np.float32) / 255; f = f + (255 - f) * m
    return f

def _dust(f, u, t, secs):
    """Dust in the light: warm motes that drift up, glint when they turn and show most where the picture is bright. No writer orders it: it is laid by code over a picture that stands (storylife)."""
    import cv2, numpy as np
    h, w = f.shape[:2]; H, W, s = h // 2, w // 2, w / 1080; near = cv2.GaussianBlur(cv2.resize(f, (max(8, w // 24), max(8, h // 24)), interpolation=cv2.INTER_AREA).mean(2), (0, 0), 2.0) / 255; near = cv2.resize(near.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None]
    for n, r, fast, sway, bright, blur, seed in ((165, 1.6, 0.045, 0.012, 210, 0.6, 21), (69, 3.2, 0.075, 0.022, 200, 1.3, 22), (15, 8.5, 0.12, 0.040, 120, 4.5, 23)):
        c = np.zeros((H, W), np.uint8)
        for (a, b, d, e), (g, _b, _d, _e) in zip(_drops(n, seed), _drops(n, seed + 10)):
            y = (b - t * fast * (0.5 + e)) % 1.1 - 0.05; x = (a + sway * math.sin(2 * math.pi * (0.22 + 0.25 * d) * t + 6.3 * e) + 0.02 * t * (g - 0.3)) % 1.0; on = 0.35 + 0.65 * max(0.0, math.sin(2 * math.pi * (0.55 + 0.8 * g) * t + 6.3 * d)) ** 1.5
            cv2.circle(c, (round(x * W * 16), round(y * H * 16)), max(6, round(r * s * (0.6 + 0.8 * d) * 16)), int(bright * on * (0.6 + 0.4 * e)), -1, cv2.LINE_AA, 4)
        m = cv2.resize(cv2.GaussianBlur(c, (0, 0), max(0.3, blur * s)), (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None].astype(np.float32) / 255 * (0.45 + 0.75 * near); f = f + (np.float32([190, 225, 255]) - 0.6 * f) * m
    return f

def _sparks(f, u, t, secs):
    """Small lights that wake and go out, first at the back (higher in the picture), then nearer and larger."""
    import cv2, numpy as np
    h, w = f.shape[:2]; H, W = h // 2, w // 2; core, glow = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
    for a, b, d, e in _drops(90, 11):
        near = b; at = near * max(0.3, secs - 0.5) + 0.12 * d; life = 0.30 + 0.35 * e; s = (t - at) / life
        if not 0 < s < 1: continue
        on = math.sin(math.pi * s) * (0.75 + 0.25 * math.sin(40 * t + 9 * d)); p = (round(a * W * 16), round((0.48 + 0.48 * near) * H * 16)); r = (1.2 + 2.6 * near) * w / 1080
        cv2.circle(core, p, round(r * 16), int(255 * on), -1, cv2.LINE_AA, 4); cv2.circle(glow, p, round(r * 4.5 * 16), int(190 * on), -1, cv2.LINE_AA, 4)
    big = lambda c, s: cv2.resize(cv2.GaussianBlur(c, (0, 0), max(0.3, s * w / 1080)), (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None].astype(np.float32) / 255
    f = f + big(glow, 7) * np.float32([110, 180, 235]) * 0.8; m = big(core, 0.8); return f + (255 - f) * m


DRAW = {"white flash": _flash, "into white": _into, "goes dark": _dark, "warm": _warm, "warm from below": _rises, "pink": _pink, "grey": _grey, "flicker": _flicker, "pulse": _pulse, "shiver": _shiver, "squeeze": _squeeze, "rain": _rain, "snow": _snow, "sparks": _sparks, "dust": _dust, "dawn": _dawn, "dusk": _dusk, "rush then still": _rush}


# ------------------------------------------------------------------ over a whole shot
def frame(f, what, t, secs):
    """One picture of the shot (an array of 0 to 255) with the effect of its second t."""
    import numpy as np
    return np.clip(DRAW[what](f.astype(np.float32), min(1.0, t / max(0.1, secs)), t, secs), 0, 255).astype(np.uint8)

def letters(n, how, u):
    """How many of n letters stand at u, 0 to 1 of the shot: they come and go one by one, as on a phone."""
    come = min(1.0, max(0.0, (u - 0.05) / (0.30 if how == "typed then deleted" else 0.60))); go = min(1.0, max(0.0, (u - 0.60) / 0.30))
    return n if how == "stands" else round(n * come) if how == "typed" else round(n * (1 - go)) if how == "deleted" else min(round(n * come), round(n * (1 - go)))

@functools.lru_cache(maxsize=64)
def _plate(h, w, words, n, under=""):
    """The first n letters of the words, at the top of the picture, under the app's own bar and far over the captions and the buttons: (their color, how much of it, the shadow under it), each letter where it stands in the whole text, and under it, smaller and in red, the word `under` as long as one letter stands (UNSENT: whose words these still are). A shot that carries words keeps that strip free of faces."""
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    from whatifs.media import font
    from whatifs.specials import _wrap
    ink = Image.new("L", (w, h), 0); d = ImageDraw.Draw(ink); f = font(max(12, w // (10 if len(words) <= 14 else 15)), bold=False); y = int(h * 0.11); left = n
    for line in [x for said in re.split(r"(?<=[.?!]) ", words) for x in _wrap(d, said, f, int(w * 0.84))]:      # a new sentence begins on a line of its own
        d.text(((w - d.textlength(line, font=f)) / 2, y), line[:max(0, left)], font=f, fill=255); left -= len(line) + 1; y += int(f.size * 1.25)
    red = Image.new("L", (w, h), 0); g = font(max(10, w // (20 if words else 9)), bold=True); r = ImageDraw.Draw(red); r.text(((w - r.textlength(under, font=g)) / 2, y), under if n else "", font=g, fill=255); ink = ImageChops.lighter(ink, red); part = np.asarray(red, dtype=np.float32)[:, :, None] / 255
    a = np.asarray(ink, dtype=np.float32)[:, :, None] / 255; soft = np.asarray(ink.filter(ImageFilter.GaussianBlur(max(2, w // 90))), dtype=np.float32)[:, :, None] / 255
    return a * (1 - part) * np.float32([232, 246, 255]) + part * np.float32([54, 54, 240]), a, np.minimum(1.0, soft * 1.6) * 0.75

def written(clip, say, out, secs):
    """The finished clip of a shot with the words `say` = {"words", "how", and "under" where a red word stands below them, or alone when there are no words: it comes in the first half of a shot that says typed} over it; every maker of pictures is told to write nothing, so what is to be read is ours."""
    import numpy as np
    def each(f, t):
        ink, a, dark = _plate(*f.shape[:2], say["words"], letters(len(say["words"]) or 1, say["how"], min(1.0, t / max(0.1, secs))), say.get("under", "")); return np.clip(f.astype(np.float32) * (1 - dark) * (1 - a) + ink, 0, 255).astype(np.uint8)
    return over(clip, "words", out, secs, each)

def over(clip, what, out, secs, each=None):
    """The finished clip of a shot once more, with its effect (or what `each` makes of a picture and its second), as long as the film shows it (`secs`; a clip that goes on in the next shot is longer)."""
    import cv2, os
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or FPS; secs = min(secs, max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))) / fps); w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); tmp = out[:-4] + "_fx.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE); i = 0
    while i / fps < secs + 0.1 and (r := cap.read())[0]: p.stdin.write((each(r[1], i / fps) if each else frame(r[1], what, i / fps, secs)).tobytes()); i += 1
    cap.release(); p.stdin.close()
    if p.wait() or not i: raise RuntimeError(f"the effect '{what}' could not be written")
    os.replace(tmp, out); return out

def slowed(clip, secs, out):
    """The first half of `secs` seconds of a clip in all of them: half its speed, each new picture grown out of the two beside it."""
    import os
    tmp = out[:-4] + "_slow.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-t", f"{secs / 2 + 0.1:.3f}", "-i", clip, "-vf", TC.lead(clip) + "," + f"setpts=2*PTS,minterpolate=fps={FPS}:mi_mode=blend", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", tmp], check=True, timeout=300); os.replace(tmp, out); return out
