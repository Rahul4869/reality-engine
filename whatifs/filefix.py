"""Free checks and mends of a finished film or Short by code: edge strips, a flash at a cut, stream headers, the loop's end. See docs/CURRENT/SYSTEM.md."""
# K86 (points 9 to 12). No model is asked and nothing is paid. Nothing here holds a film or a Short: a fault is mended or noted, and a mend that fails leaves the file as it was.
from __future__ import annotations
import collections, json, math, os, subprocess

import numpy as np

from whatifs.core import log, scrub
from whatifs import truecolour as TC

STRIP_MOST = 0.08             # a uniform run wider than this share of the picture is a design (a wall, a card), not a strip
FLAT_STD, SAME_COLOUR = 3.0, 6.0
EDGE_JUMP = 12.0              # a strip ends in a sharp edge; a plain sky runs on softly
HARD, CALM, PLAIN = 25.0, 8.0, 6.0      # mean change of grey level: a cut / the same picture / a picture of one light (a blow's flash: never touched)
LOOP_DB, LOOP_WIN_S, LOOP_RAMP_S, HOLE_DB, LOOP_MOST_DB = 1.0, 0.1, 0.4, 12.0, 12.0
RATE = 48000
# the frame rate is no key: ffprobe guesses it from a piece of one or two pictures; a real difference stands in the headers' hash
KEYS = ("codec_name", "profile", "level", "width", "height", "pix_fmt", "sample_aspect_ratio", "time_base", "color_range", "color_space",
        "color_transfer", "color_primaries", "has_b_frames", "extradata_hash")


def _run(*args, **kw): return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True, timeout=1800, capture_output=True, **kw)


def stream(path):
    """The first picture stream as ffprobe reads it, with the hash of its headers."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_data_hash", "md5", "-of", "json", str(path)], capture_output=True, text=True, timeout=120, check=True)
    return json.loads(r.stdout)["streams"][0]


def _fps(s):
    n, d = (int(x) for x in str(s.get("r_frame_rate") or "30/1").split("/")); return n / d if n and d else 30.0


def _video_words(): return ("-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", *TC.TAGS)


def _frames(path, w, h, pix, vf="", start=0.0, count=0):
    chain = ",".join(x for x in (vf, f"scale={w}:{h}", f"format={pix}") if x)
    r = _run(*(["-ss", f"{start:.4f}"] if start > 0 else []), "-i", str(path), "-vf", chain, *(["-frames:v", str(count)] if count else []), "-f", "rawvideo", "-")
    ch = 3 if pix == "rgb24" else 1
    a = np.frombuffer(r.stdout, np.uint8); n = a.size // (w * h * ch)
    return a[:n * w * h * ch].reshape((n, h, w, ch)).astype(np.float32)


# ------------------------------------------------------------------ 9: a strip at an edge
def strips(path, samples=8):
    """(left, top, right, bottom): the columns and rows of one colour that stand at an edge in every sampled picture and end in a sharp edge."""
    s = stream(path); w, h = int(s["width"]), int(s["height"])
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60, check=True)
    dur = float(r.stdout.strip() or 0)
    got = [_frames(path, w, h, "rgb24", start=dur * (k + 0.5) / samples, count=1) for k in range(samples)]
    pics = np.concatenate([x for x in got if len(x)])
    views = (pics.transpose(0, 2, 1, 3), pics, pics[:, :, ::-1].transpose(0, 2, 1, 3), pics[:, ::-1])      # left, top, right, bottom: lines first
    out = []
    for v in views:
        most = max(1, int(v.shape[1] * STRIP_MOST)); head = v[:, :most + 1]
        flat = head.std(axis=2).max(axis=2) <= FLAT_STD                     # picture x line
        mean = head.mean(axis=2)                                            # picture x line x colour
        same = (np.ptp(mean, axis=0).max(axis=1) <= SAME_COLOUR) & flat.all(axis=0)
        run = int(np.argmin(same)) if not same.all() else len(same)
        k = 0
        for i in range(1, min(run, most) + 1):      # the strip ends at its first sharp edge, also where a plain sky or wall follows it
            if (np.abs(head[:, i] - head[:, i - 1]).mean(axis=(1, 2)) > EDGE_JUMP).sum() * 2 > len(head): k = i; break
        out.append(k)
    return tuple(out)


def mend_strips(path):
    """Strips cut off and the picture scaled back to its size; the sound is copied. Returns the strips found."""
    l, t, r, b = strips(path)
    if not (l or t or r or b): return (0, 0, 0, 0)
    s = stream(path); w, h = int(s["width"]), int(s["height"]); out = str(path) + ".strip.mp4"
    _run("-i", str(path), "-vf", f"format=rgb24,crop={w - l - r}:{h - t - b}:{l}:{t},scale={w}:{h}:flags=lanczos,format=yuv420p", "-map", "0:v", "-map", "0:a?",
         *_video_words(), "-c:a", "copy", "-map_metadata", "-1", "-movflags", "+faststart", out)
    os.replace(out, path)
    return (l, t, r, b)


# ------------------------------------------------------------------ 10: a wrong picture at the head of a piece
def flashes(path, cuts):
    """[(first, pictures)] for each piece start (a picture's number) whose first one or two pictures are neither the piece before nor the piece itself: a hard change before and after them. A cut that merely comes a picture late is seen by nobody: left alone."""
    fps = _fps(stream(path)); out = []
    for c in sorted({int(c) for c in cuts if int(c) >= 0}):
        got = _frames(path, 160, 90, "gray", start=max(0.0, (c - 1.2) / fps), count=5 if c else 4)      # pictures c-1 .. c+3. 1.2, not 1.5: a file with AAC sound begins 0.021 s before its first picture, ffmpeg counts -ss from there, and at 24 a second that is more than half a picture: every real film was read one picture too early and no flash was ever found
        if not c and len(got): got = np.concatenate([np.where(got[:1] < 128, 255.0, 0.0), got])      # before the file's first picture nothing stands: anything else
        if len(got) < 4: continue
        d = [float(np.abs(got[i + 1] - got[i]).mean()) for i in range(len(got) - 1)]        # d[0] = c-1 -> c
        for k in (1, 2):
            if k + 1 < len(d) and d[k] > HARD and d[k + 1] < CALM and d[0] > HARD and all(got[i].std() > PLAIN for i in range(1, k + 1)):
                out.append((c, k)); break
    return out


def mend_flashes(path, cuts):
    """The wrong pictures give way to the piece's own next one: the cut moves by one or two pictures; count and sound stay. Returns what was moved."""
    bad = flashes(path, cuts)
    if not bad: return []
    out = str(path) + ".flash.mp4"; chain, last = [], "[0:v]"
    for i, (c, k) in enumerate(bad):
        chain.append(f"{last}split[a{i}][b{i}];[a{i}][b{i}]freezeframes=first={c}:last={c + k - 1}:replace={c + k}[v{i}]"); last = f"[v{i}]"
    _run("-i", str(path), "-filter_complex", ";".join(chain), "-map", last, "-map", "0:a?", *_video_words(), "-c:a", "copy", "-map_metadata", "-1", "-movflags", "+faststart", out)
    os.replace(out, path)
    return bad


# ------------------------------------------------------------------ 11: joined by copying only with the very same headers
def _shape(s): return tuple(str(s.get(k)) for k in KEYS)


def odd_pieces(paths):
    """The numbers of the pieces whose stream headers are not those of most of them."""
    shapes = [_shape(stream(p)) for p in paths]
    if not shapes: return []
    usual = collections.Counter(shapes).most_common(1)[0][0]
    return [i for i, s in enumerate(shapes) if s != usual]


def join(paths, out, lst, sound=False):
    """The pieces in `lst` (ffmpeg's concat list) as one file. Alike headers: copied. An odd piece is coded again in the others' shape; where its headers
    still differ, the whole stretch is coded again by the filter: never joined by copying."""
    paths = [str(p) for p in paths]
    copy = lambda: _run("-f", "concat", "-safe", "0", "-i", lst, *(("-c", "copy") if sound else ("-c:v", "copy", "-an")), "-movflags", "+faststart", out)
    try: odd = odd_pieces(paths)
    except Exception as e:
        log(f"the headers of {len(paths)} pieces were not read ({type(e).__name__}): joined as before", "WARN"); copy(); return out
    if not odd: copy(); return out
    try: return _again(paths, out, lst, odd, copy, sound)
    except Exception as e:      # nothing here holds a film: joined as it always was
        log(f"{len(odd)} pieces with other headers could not be coded again ({type(e).__name__}: {scrub(e)[:100]}): joined as before", "WARN"); copy(); return out


AT_ONCE = 60      # so many pieces one run of ffmpeg opens


def _again(paths, out, lst, odd, copy, sound):
    first = stream(max((p for i, p in enumerate(paths) if i not in odd), key=os.path.getsize)); w, h, rate = first["width"], first["height"], first["r_frame_rate"]
    log(f"{len(odd)} of {len(paths)} pieces have other stream headers: coded again before they are joined", "WARN")
    from whatifs import comicshots as CS
    words = [x for x in CS._code(_fps(first)) if x != "-an"]      # the shape all film pieces have
    for i in odd:
        again = paths[i] + ".again.mp4"
        _run("-i", paths[i], "-vf", f"scale={w}:{h},setsar=1", *words, *(("-c:a", "copy") if sound else ("-an",)), again)
        os.replace(again, paths[i])
    if not odd_pieces(paths): copy(); return out
    def whole(some, to):
        n = len(some); inp = [x for p in some for x in ("-i", p)]
        chain = "".join(f"[{i}:v]scale={w}:{h},setsar=1,fps={rate},format=yuv420p[v{i}];" for i in range(n))
        chain += "".join(f"[v{i}]" + (f"[{i}:a]" if sound else "") for i in range(n)) + f"concat=n={n}:v=1:a={int(sound)}[v]" + ("[a]" if sound else "")
        _run(*inp, "-filter_complex", chain, "-map", "[v]", *(("-map", "[a]", "-c:a", "aac", "-b:a", "192k") if sound else ("-an",)), *_video_words(), "-movflags", "+faststart", to)
    if len(paths) <= AT_ONCE: whole(paths, out); return out
    parts = [f"{out}.part{k}.mp4" for k in range(0, len(paths), AT_ONCE)]      # too many to open at once (the machine's memory): stretches coded alike, and those copied
    for part, k in zip(parts, range(0, len(paths), AT_ONCE)): whole(paths[k:k + AT_ONCE], part)
    with open(out + ".parts.txt", "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    _run("-f", "concat", "-safe", "0", "-i", out + ".parts.txt", *(("-c", "copy") if sound else ("-c:v", "copy", "-an")), "-movflags", "+faststart", out)
    for x in [*parts, out + ".parts.txt"]: os.remove(x)
    return out


# ------------------------------------------------------------------ 12: the loop's end
def _sound(path):
    r = _run("-i", str(path), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-")
    return np.frombuffer(r.stdout, np.float32).reshape((-1, 2)).copy()


def db(x): return 20 * math.log10(float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) + 1e-9) if len(x) else -180.0


def _put_sound(path, y, out):
    _run("-i", str(path), "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-map_metadata", "-1", "-movflags", "+faststart", str(out), input=np.clip(y, -1.0, 1.0).astype(np.float32).tobytes())


def mend_loop(path):
    """The end of a looping Short is brought towards the loudness of its first moment, by LOOP_MOST_DB at most. An end far softer than its start (HOLE_DB) is a silence the story orders, or a hole that comiccheck.fill_holes
    knows to tell from one: never touched here. True = changed."""
    y = _sound(path); n = int(LOOP_WIN_S * RATE); ramp = int(LOOP_RAMP_S * RATE)
    if len(y) < 2 * ramp: return False
    want = db(y[:n]); off = want - db(y[-n:])
    if want < -60 or abs(off) <= LOOP_DB or off > HOLE_DB: return False      # a start without sound is no measure
    gain = 10 ** (max(-LOOP_MOST_DB, min(LOOP_MOST_DB, off)) / 20); gain = min(gain, max(1.0, 0.89 / (float(np.abs(y[-ramp:]).max()) + 1e-9))); curve = np.ones(len(y)); curve[-ramp:-n] = np.linspace(1.0, gain, ramp - n); curve[-n:] = gain
    out = str(path) + ".loop.mp4"; _put_sound(path, y * curve[:, None], out); os.replace(out, path)
    return True


# ------------------------------------------------------------------ the one call of a finished file
def finish(path, cuts=(), loops=False, what=""):
    """Every free mend of a finished file, in turn: strips, a flash at a cut (cuts = piece starts in seconds), the loop's end. Never raises and never holds."""
    done = []
    def step(name, fn):
        try:
            if got := fn(): done.append(name); log(f"{what or os.path.basename(str(path))}: {name} mended ({got})", "INFO")
        except Exception as e: log(f"{what or os.path.basename(str(path))}: {name} was not checked ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    step("edge strips", lambda: (lambda s: s if any(s) else None)(mend_strips(path)))
    step("a wrong picture at a cut", lambda: mend_flashes(path, [0, *(round(float(c) * _fps(stream(path))) for c in cuts)]))      # 0: the file's own first picture
    if loops: step("the loop's end", lambda: mend_loop(path))
    return done
