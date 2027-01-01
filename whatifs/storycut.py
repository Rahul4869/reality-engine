"""THE STORY ROAD, a bought clip cut by its deed: which second of the clip is seen on which second of the shot, the camera over it and what crosses it. See docs/CURRENT/SYSTEM.md."""
# A bought clip takes five seconds for a deed that wants one. Played faster as a whole (storypics._fit) its faces run too; here the deed runs and the faces and the pauses keep their own speed. A look has to know the
# clip first, so the cut belongs to that one clip and not to the story: data/story/cuts/<story>.json, {"<shot>": {...}}:
#   "clip": ["45b8d7ade1a33212", ...]      the first 16 letters of the sha256 of the file (or of each copy of it) that was looked at; any other clip is shown as every clip is (_fit), and the log says so
#   "play": [[0, 1.25], [0.6, 2.75], ...]  second in the shot : second in the clip, even between two pairs; a second pair further back = the clip runs backwards there
#   "view", "pieces"                       the camera over it and what crosses it, as in a shot's field "layers" (storylayer), the clip being the ground
# The same file holds the moves of the shots that are laid together by code (a shot's field "layers" says {"moves": "shoes/13"}): it is the whole director's cut of one film.
# The seconds of the shot are the planned ones and stretch with its real length, as its sounds do. Nothing is bought and nothing is drawn here.
from __future__ import annotations
import hashlib, json, os, re

from whatifs.core import log, scrub
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

FPS, PAIRS = 30, 24

def print_of(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:16]

def read(raw, at):
    """One shot's cut, every number asked for. Raises storyshort.Unread with the first thing that is wrong."""
    from whatifs import storylayer as LAY, storyshort as ST
    raw = ST._dict(raw, at); play = []
    for x in ST._list(raw.get("play"), f"{at}: play", 2, PAIRS):
        a, b = ST._list(x, f"{at}: a pair", 2, 2); play.append((ST._f(a, 0.0, 12.0, f"{at}: a second of the shot"), ST._f(b, 0.0, 12.0, f"{at}: a second of the clip")))
        if len(play) > 1 and play[-1][0] <= play[-2][0]: raise ST.Unread(f"{at}: a pair does not come after the one in front of it")
    if play[0][0]: raise ST.Unread(f"{at}: the first pair does not begin the shot")
    lay = LAY.read({"view": raw.get("view") or [{"t": 0, "at": [0.5, 0.5]}], "pieces": raw.get("pieces") or []}, at)
    if lay is None: raise ST.Unread(f"{at}: a piece that crosses it is not there")
    return {"clip": [str(x) for x in ST._list(raw.get("clip"), f"{at}: clip", 1, 4)], "play": play, **lay}

def of(st, k, clip):
    """The cut of shot k when this clip is the one that was looked at; None = it has none, or it is another clip."""
    from whatifs import storylayer as LAY
    p = LAY.cuts(str(st.get("id") or "none"))
    if not os.path.isfile(p): return None
    with open(p, encoding="utf-8") as f: raw = json.load(f).get(str(k))
    if not raw or "clip" not in raw: return None
    cut = read(raw, f"the cut of shot {k}")
    if print_of(clip) in cut["clip"]: return cut
    log(f"shot {k}: its cut was made for another clip, this one is shown whole", "WARN"); return None

def second(play, t):
    """The second of the clip that is seen on second t of the shot's plan."""
    for (a, x), (b, y) in zip(play, play[1:]):
        if t <= b: return x + (y - x) * max(0.0, t - a) / (b - a)
    return play[-1][1]

def film(cut, clip, secs, planned, out, fps=FPS):
    """The shot as a file of `secs` seconds; its seconds were written for `planned`. The clip is read once, from its first frame to its last that is needed; only what is needed later is kept."""
    import cv2
    from whatifs import storylayer as LAY
    cap = cv2.VideoCapture(clip); n, rate = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS) or 24.0
    if n < 2: cap.release(); raise RuntimeError("the clip has no pictures")
    at = [i / fps * planned / max(0.1, secs) for i in range(max(2, round(secs * fps)))]; want = [min(n - 1, max(0, int(second(cut["play"], t) * rate + 0.5))) for t in at]; last = {w: i for i, w in enumerate(want)}; had, kept = -1, {}
    p = LAY.pipe(out, fps)
    try:
        for i, (t, w) in enumerate(zip(at, want)):
            while had < w:
                ok, im = cap.read()
                if not ok: raise RuntimeError(f"the clip ends at its picture {had + 1} of {n}")
                had += 1
                if last.get(had, -1) >= i: kept[had] = _full(im)
            p.stdin.write(LAY.frame(cut, kept[w], t).tobytes())
            if last[w] == i: del kept[w]
    finally: cap.release(); p.stdin.close(); bad = p.wait()
    if bad: raise RuntimeError("the cut shot could not be written")
    return out

def _full(im):
    """The clip's picture in the film's shape, from its middle, in its own fineness."""
    from whatifs import storylayer as LAY
    h, w = im.shape[:2]; ow = min(w, h * LAY.W / LAY.H); oh = ow * LAY.H / LAY.W; x, y = int((w - ow) // 2), int((h - oh) // 2); return im[y:y + round(oh), x:x + round(ow)]

def shown(st, k, clip, secs, planned, out, need=None, most=None):
    """Shot k of the film from its bought clip: cut by its deed when somebody looked at this very clip, else as every clip is shown (storypics._fit). `need`: the seconds of the clip the film shows,
    more than the shot's own when a later shot goes on with it: then it is shown whole too. Never a reason to stop a film."""
    from whatifs import storypics as SP
    try:
        if (need or secs) <= secs and (cut := of(st, k, clip)): return film(cut, clip, secs + 0.1, planned * (secs + 0.1) / secs, out)
    except Exception as e: log(f"shot {k} is not cut by its deed, it is shown whole ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    return SP._fit(clip, out, need or secs, most or SP.QUICK)


# ------------------------------------------------------------------ the rests: what stands still when its deed is done (25 Dec 2026)
# The first finished film stood still at 2.4 to 4.0, 12.6 to 13.6, 22.9 to 23.7 and 33.1 to 33.9 s: a clip had done its deed and its planned length was not over. The film's clock is made before its clips are there, so it is
# laid anew here, for nothing: where nothing moves, nobody speaks and no sound is placed, the shot ends REST_S after the last of them (the first one FIRST_S after it), and the shot after it begins there. A shot that stands still in its
# middle is left alone. Each shot of the plan keeps what was taken off it ("rest": [seconds at its beginning, at its end]): `whole` puts them back, `sounds` moves its sounds with it.
REST_S, FIRST_S = 0.35, 0.2       # how long a picture stands after its last movement or word; ... in the first shot
AFTER_S, WORD_S = 0.05, 0.12      # ... and how long it stands before the next movement or sound, the next word
LEAST_S, SHOT_S = 0.2, 0.2        # a shorter rest is left where it is; no shot becomes shorter than this
STEP, GRID = 10, (27, 48)         # pictures a second that are compared, in so many squares
CHANGED, MOVES = 6.0, 5.0         # a square has changed by so many of 255 levels; under so many per cent of changed squares (the mean of 0.3 s) nothing moves. MEASURED on that film: the faint sway of a clip that is done 0 to 3.5, the softest real movement at the end of a shot 6.6
SHARP, SMALL = 20.0, 1.5          # in a shot laid together by code nothing sways of itself: there one small thing that moves much counts too, so many per cent of the squares by so many levels at once (the boss's boots jolt: 1.8 to 3.0)
VOICE_DB = -50.0
STANDS = re.compile(r"\b(?:(?<!smile )(?<!grin )(?:froz\w*|freez\w*)|motionless|statues?|turn\w* to (?:stone|ice)|(?:nothing|nobody) moves|hold\w* (?:his |her |their |its )?breath|stands? (?:quite )?stiff|(?:stands?|holds?|stays?|keeps?) (?:quite|very) still)\b(?!; then\b)", re.I)      # the scene's own words for a stillness it wants: the pause before the joke. One that ends inside its shot ("...; then") is none

def _squares(clip, slow, secs):
    """The clip as the film shows it, STEP pictures a second in small grey squares."""
    import subprocess
    import numpy as np
    w, h = GRID; raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", clip, "-t", f"{secs / slow:.3f}", "-vf", f"setpts={slow:.4f}*PTS,fps={STEP},scale={w * 4}:{h * 4}:force_original_aspect_ratio=increase:flags=area,crop={w * 4}:{h * 4},scale={w}:{h}:flags=area,format=gray", "-an", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=180).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    if not len(x): raise RuntimeError("a clip has no pictures")
    return x[:max(1, round(secs * STEP))]

def moving(x, laid=False):
    """The seconds of a shot at which something moves, from its pictures (_squares); laid = it was laid together by code."""
    import numpy as np
    if len(x) < 2: return []
    d = np.abs(np.diff(x, axis=0)); n = 100.0 * (d > SHARP).mean((1, 2)); m = np.convolve(np.pad(100.0 * (d > CHANGED).mean((1, 2)), 1, mode="edge"), np.ones(3) / 3, "valid"); return [(i + 1) / STEP for i in range(len(d)) if m[i] >= MOVES and d[i].mean() >= 0.3 or laid and n[i] >= SMALL]

def _spoken(wav, units):
    """[(from, to)] of all that is heard in the voices' file, and of every line: a voice that rings on after its last word counts too."""
    import numpy as np, soundfile as sf
    v, r = sf.read(wav, dtype="float64"); v = v if v.ndim == 1 else v.mean(1); w = max(1, r // 50); n = len(v) // w; on = np.sqrt((v[:n * w].reshape(n, w) ** 2).mean(1)) > 10 ** (VOICE_DB / 20) if n else []
    return [(float(u["start"]), float(u["end"])) for u in units] + [(i * w / r, (i + 1) * w / r) for i, x in enumerate(on) if x]

def rests(shots, moves, joined, busy, least=0.0):
    """[(from, to)] in the film's seconds that are taken out. shots = [(start, end)]; moves = for each the seconds in it at which it moves; joined = the shots that go on in the very picture of the one before; busy = [(from, to, how long it stands before it)] of words and sounds;
    least = the film is not made shorter than this. Pure."""
    grid = lambda t, up: (-int(-(t * FPS - 1e-6) // 1) if up else int((t * FPS + 1e-6) // 1)) / FPS; end = shots[-1][1]; cuts = [a for k, (a, _b) in enumerate(shots) if k and not joined[k]] + [end]
    on = sorted([(0.0, 0.0, 0.0)] + [(c, c, 0.0) for c in cuts] + [(a + t - 1.0 / STEP, a + t, AFTER_S) for (a, _b), ms in zip(shots, moves) for t in ms] + list(busy)); out, last, left = [], 0.0, end - least
    for a, b, before in on:
        if a > last and any(last < e <= a + 1e-6 for _s, e in shots):      # a still place that holds the end of a shot
            x, y = grid(last + (FIRST_S if last < shots[0][1] - 1e-6 else REST_S), True), grid(a - before, False)
            for s, e in shots:
                if x < e and y > s and x - s < SHOT_S: y = min(y, e - SHOT_S + max(0.0, x - s))      # every shot it touches is still seen
            y = min(y, grid(x + left, False))
            if y - x >= LEAST_S - 1e-6: out.append((round(x, 4), round(y, 4))); left -= y - x
        last = max(last, b)
    return out

def _moved(cuts, t): return t - sum(max(0.0, min(t, b) - a) for a, b in cuts)

def _voice(src, out, cuts, back=False):
    """The voices' file without these seconds, or (back) with so much silence put in at each: [(from, to)] of the longer film."""
    import numpy as np, soundfile as sf
    v, r = sf.read(src, dtype="float32"); sub = sf.info(src).subtype; at = lambda t: int(round(t * r))
    for a, b in cuts if back else cuts[::-1]: v = np.concatenate([v[:at(a)], np.zeros((at(b) - at(a), *v.shape[1:]), v.dtype), v[at(a):]] if back else [v[:at(a)], v[at(b):]])
    sf.write(out, v, r, subtype=sub); return out

def _clock(v, pl, new, move, wav):
    """The voices and the plan laid on other seconds, in place: `new` = [(start, end)] of the shots, `move` = where a second goes."""
    r3 = lambda t: round(move(t), 3); tl = dict(v["timeline"], units=[dict(u, start=r3(u["start"]), end=r3(u["end"]), words=[dict(w, s=r3(w["s"]), e=r3(w["e"])) for w in u.get("words") or []]) for u in v["timeline"]["units"]]); tl["duration"] = total = round(new[-1][1], 3)
    v.update(wav=wav, timeline=tl, seconds=total, clock=[dict(c, start=a, end=b) for c, (a, b) in zip(v["clock"], new)], secs=[round(b - a, 3) for a, b in new])
    pl.update(seconds=total, loop_at=total)
    for s, (a, b) in zip(pl["shots"], new): s.update(start=a, end=b)

def tight(st, v, pl, got, ep, wd):
    """The film's clock laid anew without its rests, in place: voices, words, plan and clips (`got`). True = something was taken out. FILM_STILL_MAX 0 = never. A film is never lost for it: what cannot be read stays as it was."""
    import numpy as np
    from whatifs.core import S
    from whatifs import storyrun as STR, storysound as SS, storyshort as ST
    try:
        if S("FILM_STILL_MAX", float) <= 0 or any(s.get("rest") for s in pl["shots"]): return False
        shots = [(float(c["start"]), float(c["end"])) for c in v["clock"]]; paper = ST.shots(st); slow = [max(1.0, (b - a) / max(0.1, STR._long(c))) for (a, b), c in zip(shots, got["clips"])]
        x = [_squares(c, z, b - a) for (a, b), c, z in zip(shots, got["clips"], slow)]; moves = [moving(y, k in (got.get("by_code") or [])) for k, y in enumerate(x, 1)]; joined = [bool(k) and float(np.abs(x[k][0] - x[k - 1][-1]).mean()) < 1.0 for k in range(len(x))]
        sc = SS.score(sounds(st, pl), v["clock"], v["seconds"]); busy = [(a, b, WORD_S) for a, b in _spoken(v["wav"], v["timeline"]["units"])] + [(t, t, AFTER_S) for t, _w in sc["hits"] + sc["backwards"]] + [(a, b, 0.0) for (a, b), s in zip(shots, paper) if s.get("take") == "held" or STANDS.search(f"{s.get('act') or ''} {s.get('end') or ''}")]      # a picture its paper holds on purpose
        busy += [(a, b, 0.0) for a, b in sc["dead"] if b < v["seconds"] - 1e-6] + [(a, b, 0.0) for a, b in sc["silences"]]      # the hush and the silences it orders
        cuts = rests(shots, moves, joined, busy, ST.LEN_S[0])
        if not cuts: return False
        files, off, new = list(got["clips"]), [], [(round(_moved(cuts, a) * FPS) / FPS, round(_moved(cuts, b) * FPS) / FPS) for a, b in shots]
        for k, ((a, b), z) in enumerate(zip(shots, slow)):
            gone = [(max(a, p), min(b, q)) for p, q in cuts if p < b and q > a]; head = sum(q - p for p, q in gone if p <= a + 1e-6); off.append([round(head, 4), round(sum(q - p for p, q in gone) - head, 4)])
            if any(off[-1]): files[k] = _short(files[k], os.path.join(wd, f"c{k}_rest.mp4"), head, new[k][1] - new[k][0], z)
        wav = _voice(v["wav"], os.path.join(wd, "voice_tight.wav"), cuts); os.replace(wav, os.path.join(wd, "voice.wav"))
        for s, o in zip(pl["shots"], off):
            if any(o): s["rest"] = o
        was = v["seconds"]; _clock(v, pl, new, lambda t: _moved(cuts, t), os.path.join(wd, "voice.wav")); got["clips"] = files
        log(f"Short {ep}: it stood still at " + ", ".join(f"{a:.1f} to {b:.1f}" for a, b in cuts) + f" s: taken out, {was:.1f} s became {v['seconds']:.1f} s", "INFO", ep); return True
    except Exception as e: log(f"Short {ep}: whether it stands still between its deeds was not read ({type(e).__name__}: {scrub(e)[:120]}): it keeps its clock", "WARN", ep); return False

def _short(clip, out, head, secs, slow):
    """The clip without its first `head` seconds, `secs` long, as slow as the film showed it."""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-vf", TC.lead(clip) + "," + f"setpts={slow:.4f}*PTS,fps={FPS},tpad=stop_mode=clone:stop_duration=2,trim=start_frame={round(head * FPS)}:end_frame={round((head + secs) * FPS)},setpts=PTS-STARTPTS", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=300); return out

def whole(v, pl, wd):
    """The clock with its rests again, in place: a shot that is made once more is made for its planned length, as its deed and its cut are written for that (storyrun._mended)."""
    off = [s.get("rest") or [0.0, 0.0] for s in pl.get("shots") or []]
    if not any(map(any, off)): return
    new, put, t = [], [], 0.0
    for s, (h, e) in zip(pl["shots"], off):
        n = float(s["end"]) - float(s["start"]); put += [(float(s["start"]), t, t + h)] * bool(h) + [(float(s["end"]), t + h + n, t + h + n + e)] * bool(e); new.append((round(t * FPS) / FPS, round((t + h + n + e) * FPS) / FPS)); t = new[-1][1]
    wav = _voice(v["wav"], os.path.join(wd, "voice_whole.wav"), [(a, b) for _t, a, b in put], back=True); os.replace(wav, os.path.join(wd, "voice.wav"))
    _clock(v, pl, new, lambda x: x + sum(b - a for t0, a, b in put if t0 <= x + 1e-6), os.path.join(wd, "voice.wav"))
    for s in pl["shots"]: s.pop("rest", None)

def sounds(st, pl):
    """The story as its sound reads it: in a shot that lost its rest, every sound stands on the picture it stood on; where the look heard the deed of a bought clip ("deed": its second), the shot's main sound stands on it, and the others keep their
    order round it. A shot with an ordered hush keeps its seconds."""
    import copy
    from whatifs import stagefilm as SF, storycam as CAM, storyshort as ST, storysound as SS
    st = SF.heard(st)      # and in a shot that is laid from pieces the sound of each move stands on it
    if not any(s.get("rest") or s.get("deed") for s in pl.get("shots") or []): return st
    st = copy.deepcopy(st); shots = iter(zip(ST.shots(st), pl["shots"]))
    for b in st["beats"]:
        for i in range(1, len(b["shots"]) + 1):
            x, s = next(shots); n = float(s["end"]) - float(s["start"]); h, e = s.get("rest") or (0.0, 0.0)
            hits, deed = [y for y in b["sound"]["hits"] if y["shot"] == i], s.get("deed"); main = CAM.main([y["what"] for y in hits]) if deed and not any(y["what"] in (SS.STOP, SS.GO) or y.get("backwards") for y in hits) else None
            if not (h or e) and main is None: continue
            long = n + h + e; put = lambda y: min(long - 0.05, y["at"] * long / max(0.1, x["seconds"])); on = put(hits[main]) if main is not None else 0.0
            for y, t in [(y, put(y)) for y in hits]: y["at"] = max(0.0, (t if main is None else t * deed / on if t < on else deed + (t - on) * (long - deed) / max(0.05, long - on)) - h)
            x["seconds"] = n
    return st
