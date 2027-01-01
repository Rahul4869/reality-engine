"""NO SHOT JUMPS OUT OF ITS ROW (cell SHOT_JUMPS_ON): every cut of a joined painted film or Short is measured; a flash back at a join is cut away, a clip that left its painting's colours is pulled back to them, once and for Rs 0. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027, from film one: a viewer saw a flash back to an earlier shot at a join (second 213.25) and a face that changes colour for one shot. Two faults are looked for:
#   FLASH BACK: the first or last pictures of a shot (FLASH_S at most) are another picture: it jumps at the join and once more beside it. Never wanted, but for a bridge, a strike at that very second, or the same picture in another light.
#   STRANGER: a shot that differs from both neighbours in the same direction while they agree. Wanted, unless ALL of this is so: the same place and "now" as both neighbours, no great power, no strike, no height of the
#   story (climax, strike, moment, big), no light in its own deeds, AND its clip stands away from its own painting in that very direction from its first picture to its last. In doubt: no hit.
# Film one's list (40 lines of 29 shots, measured with guessed cuts, 12 pictures a second), as far as its numbers alone tell:
#   the gap between two of its shots, 213.33 to 213.67, is the fault he saw: a flash back. Four more "shots" last half a second or less (224.58, 321.25, 355.33, 409.67): a view of the plan, and then planned so, or a flash back too;
#   77.67 to 83.58 (three in a row that change by the same 35 to 38 and back) is a cut to and fro between two places: wanted. So are, most likely, 126.25/127.75, 223.83/224.58, 225.08/226.58, 318.0/321.25 and 355.33/355.58, where two in a row differ in opposite ways;
#   258.5 (light -108, the strongest), 412.75 and 118.0 look like a night, a blow or a dark picture seen near: the paper or the painting says so, and then they are no hits. Twelve are left for the painting to decide (149.58, 153.25, 212.42, 213.67, 312.33, 369.58, 378.0, 392.92, 417.67, 428.08, 474.5, 480.42).
import hashlib
import json
import os
import subprocess
import tempfile
import time

from whatifs.core import S, log, scrub

W, H, BLOCK = 320, 180, 20                       # the small picture that is measured, and its coarse blocks: a cut moves them by 15 to 40, a camera move or a splash by 6 at most
CUT = 9.0                                        # so far (of 255) two pictures in a row stand apart where the picture jumps
FLASH_S, MEND_S, SAME_S = 0.5, 0.34, 0.45                      # the longest run of strange pictures that is a flash back; the longest that is cut away; and where the paper has the shots on both sides of the cut in one place (the fault of film one lasted up to 0.42 s)
ALIKE = 0.8                                      # two pictures whose light and dark stand alike so far are one picture in another light
LIMITS = (26, 16, 20, 38)                        # how far light, red against green, blue and the light on skin must differ from both neighbours
NAMES = ("light", "red-green", "blue", "skin light")
AGREE, LEFT = 0.6, 0.5                           # the neighbours differ by less than this part of it; the clip stands so much of it away from its painting
GAMMA = (0.5, 2.0)                               # the strongest pull of one colour that is still a correction
LOOKED_MOST, NAMED_MOST = 12, 2                  # so many strangers, the worst first, are held against their paintings; so many scenes are named to the viewer's one mend
LIGHT = r"light|lamp|lantern|torch|glow|shin|flash|fire|flame|burn|explo|blast|spark|beam|burst|blaz|dark|shadow|night|dawn|dusk|sun|moon|smoke|storm|fog|neon|candle|bright|dim"
WRONG = "its light and colours leave its own painting and jump away from the scenes before and after it"


def on():
    """The cell SHOT_JUMPS_ON."""
    return S("SHOT_JUMPS_ON", bool)


# ------------------------------------------------------------------ the measure
def _pictures(path, tall=False, rate=None, fast=False):
    """The pictures of a file, small, one after the other. fast = the pictures no other one is made from are left out and no edge is smoothed: half the work, the same mean colours."""
    import numpy as np
    w, h = (H, W) if tall else (W, H); err = tempfile.TemporaryFile()
    vf = (f"fps={rate:g}," if rate else "") + f"scale={w}:{h}:flags=fast_bilinear:in_color_matrix=bt709"
    c = subprocess.Popen(["ffmpeg", "-v", "error", *(["-skip_loop_filter", "all", "-skip_frame", "noref"] if fast else []), "-i", str(path), "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err)
    try:
        while True:
            b = c.stdout.read(w * h * 3)
            if len(b) < w * h * 3: break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
        if c.wait(): err.seek(0); raise RuntimeError(err.read().decode("utf-8", "replace").strip()[-160:] or "the file could not be read")
    finally:
        if c.poll() is None: c.kill(); c.wait()
        c.stdout.close(); err.close()


def grid(a):
    """A small picture as its coarse blocks."""
    import numpy as np
    h, w = a.shape[0] // BLOCK, a.shape[1] // BLOCK
    return a.reshape(h, BLOCK, w, BLOCK, 3).mean((1, 3), dtype=np.float32)


def look(a):
    """(light, red against green, blue against both, the light on our people's skin or nan) of a small picture."""
    import numpy as np
    a = a.astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]; y = .2126 * r + .7152 * g + .0722 * b
    warm = (r > g * 1.08) & (g > b * 1.05) & (r - b > 18) & (r - b < 120) & (g > r * .62) & (y > 45)      # skin in light or shade, never gold, never the lamps
    return [float(y.mean()), float((r - g).mean()), float((b - (r + g) / 2).mean()), float(np.percentile(y[warm], 60)) if warm.mean() > .006 else float("nan")]


def measure(path, borders, fps, tall=False):
    """One record a shot, its borders (film pictures, the last one the end) given: how it looks after its first cut and before its last ("first", "last"), and its coarse pictures from each cut inward ("head", "tail")."""
    import warnings
    import numpy as np
    step = 2 if fps > 30 else 1; near = int(round((FLASH_S + .25) * fps)); out = [{"a": a, "b": b, "head": [], "tail": [], "x": [], "y": []} for a, b in zip(borders, borders[1:])]; j = n = 0
    for k, a in enumerate(_pictures(path, tall, fps / step if step > 1 else None, step > 1)):
        n = k * step
        while j + 1 < len(out) and n >= out[j]["b"]: j += 1
        s = out[j]; i, e = (n - s["a"]) // step, (s["b"] - 1 - n) // step; short = s["b"] - s["a"] < 8 * step
        if n - s["a"] < near or s["b"] - n <= near:
            g = grid(a)
            if n - s["a"] < near: s["head"].append(g)
            if s["b"] - n <= near: s["tail"].insert(0, g)
        half = int(fps / step / 2)
        if short or (0 < i <= half and i % 3 == 1): s["x"].append(look(a))
        if short or (0 < e <= half and e % 3 == 1): s["y"].append(look(a))
    if abs(n + step - borders[-1]) > 2 * step: raise ValueError(f"{n + step} pictures where the plan has {borders[-1]}")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)      # a shot without skin has no light on it
        for s in out:
            for to, of in (("first", "x"), ("last", "y")): v = s.pop(of); s[to] = np.nanmedian(np.array(v or [[np.nan] * 4]), 0)
    return out


def strangers(shots):
    """{shot: [(how many times over the limit, which measure, against the one before, against the one after)]}, the worst measure first."""
    import numpy as np
    out = {}
    for i in range(1, len(shots) - 1):
        p, s, n = shots[i - 1]["last"], shots[i], shots[i + 1]["first"]
        for k in range(4):
            x, y, z = s["first"][k] - p[k], s["last"][k] - n[k], abs(p[k] - n[k]); least = min(abs(x), abs(y))
            if not np.isnan(x + y + z) and x * y > 0 and least > LIMITS[k] and z < AGREE * least: out.setdefault(i, []).append((round(float(least / LIMITS[k]), 2), k, round(float(x), 1), round(float(y), 1)))
    return {i: sorted(v, reverse=True) for i, v in out.items()}


def _another(a, b):
    """Are these two coarse pictures two pictures, and not one in another light or a flash of plain light?"""
    import numpy as np
    a, b = (x @ np.array([.2126, .7152, .0722], np.float32) for x in (a, b))
    if a.std() < 8 or b.std() < 8: return False
    return float(np.corrcoef(a.ravel(), b.ravel())[0, 1]) < ALIKE


def flash(before, pics, most):
    """How many of the first pictures (from the cut inward) belong to another shot, 0 = none. before = the last picture beyond the cut."""
    import numpy as np
    if before is None or len(pics) < 3: return 0
    far = lambda a, b: float(np.abs(a - b).mean()); d = [far(a, b) for a, b in zip(pics, pics[1:])]; usual = float(np.median(d))
    for k in range(1, min(most, len(pics) - 2) + 1):
        jump = d[k - 1]
        if jump <= CUT or jump <= 3 * usual + 3: continue
        if far(pics[0], before) <= CUT or far(pics[k - 1], before) <= CUT: return 0      # it goes on from the shot before: one jump, a late cut, nobody sees a flash
        if max(d[:k - 1] + d[k:k + 2]) < .6 * jump and _another(pics[k - 1], pics[k]): return k
        return 0
    return 0


def _flashes(shots, i, fps):
    """Where shot i may have strange pictures: of "head" and "tail"."""
    step = 2 if fps > 30 else 1; most = int(FLASH_S * fps / step); s = shots[i]; out = []
    if s["b"] - s["a"] <= 2 * FLASH_S * fps: return out      # so short a view is planned so
    for side, o, back in (("head", i - 1, "tail"), ("tail", i + 1, "head")):
        if not 0 <= o < len(shots) or not shots[o][back]: continue
        beyond = shots[o][back]; before = beyond[min(step - 1, len(beyond) - 1)]
        if flash(before, s[side], most) or (step > 1 and flash(before, s[side][1:], most)): out.append((side, before))      # at 30 of 60 pictures a second the first one may still be the neighbour's
    return out


def _exact(path, a, b, side, before, fps, tall):
    """The strange pictures at one end of the pictures a to b of a file, counted on every picture."""
    near = int(round((FLASH_S + .25) * fps)); first, last = (a, a + near) if side == "head" else (b - near, b); got = []
    for n, x in enumerate(_pictures(path, tall)):
        if n >= last: break
        if n >= first: got.append(grid(x))
    return flash(before, got if side == "head" else got[::-1], int(FLASH_S * fps))


# ------------------------------------------------------------------ what the paper and the painting say
def _place(script, k):
    """Where a shot plays and what is different there now, in the paper's words; "" = it is not said."""
    from whatifs import paintfilm as PF
    shots = ((script or {}).get("painted") or {}).get("shots") or []; s = shots[k] if isinstance(k, int) and 0 <= k < len(shots) and isinstance(shots[k], dict) else {}
    if (s.get("flow") or {}).get("place"): return str(s["flow"]["place"]).casefold()
    lines = (script or {}).get("lines") or []
    return " ".join(str((lines[i] if isinstance(lines[i], dict) else {}).get("place") or "") for i in PF._shot_line_idxs(s, k, len(lines))[:1] if 0 <= i < len(lines)).casefold() if s else ""


def wanted(script, segs, i, struck=()):
    """Why the paper wants shot i to look another way than its neighbours; "" = it says nothing of it."""
    import re
    from whatifs import paintfilm as PF
    k = segs[i]["shot"]; shots = ((script or {}).get("painted") or {}).get("shots") or []; lines = (script or {}).get("lines") or []
    s = shots[k] if isinstance(k, int) and 0 <= k < len(shots) and isinstance(shots[k], dict) else {}; f = s.get("flow") or {}
    here = _place(script, k)
    if not here or any(_place(script, segs[o]["shot"]) != here for o in (i - 1, i + 1)): return "another place or hour"
    if f.get("power") == "great": return "the power at its greatest"
    if k in struck: return "a strike"
    marks = [x for j in PF._shot_line_idxs(s, k, len(lines)) if 0 <= j < len(lines) for x in (lines[j], PF._row_for_line(script, j)) if isinstance(x, dict)]
    if any(x.get(m) for x in marks for m in ("climax", "strike", "moment", "big")): return "a height of the story"
    if re.search(rf"\b(?:{LIGHT})", " ".join(str(g.get("does") or "") for g in f.get("goes") or () if isinstance(g, dict)), re.I): return "its deed brings light"
    return ""


def drift(seg, folder, fetch=None):
    """What a shot's clip did to its painting: {"off": how far each measure stands away, at three moments, "paint", "clip": the mean colours}; None = there is no clip, no painting or another picture, so nothing is known."""
    import cv2
    import numpy as np
    from whatifs import paintalive as PA, paintlive as PL
    plan = seg["plan"] if isinstance(seg["plan"], dict) else {}; q = next((g for g, at in PA.grounds(plan) if not at and (g.get("film") or {}).get("pic")), None)
    if not q: return None
    film = q["film"]; files = [os.path.join(folder, str(x)) for x in (q["pic"], film["pic"])]
    if fetch and not all(map(os.path.isfile, files)): fetch()
    if not all(map(os.path.isfile, files)): return None
    small = lambda im: cv2.resize(im[:, :, :3], (W, H), interpolation=cv2.INTER_AREA)[:, :, ::-1]
    paint = cv2.imread(files[0]); clip = PL.Clip(files[1])
    if paint is None or len(clip) < 2: return None
    paint = small(paint); secs = (seg["to"] - seg["from"]) / seg["fps"]; begin = (seg["from"] - seg.get("shot_from", seg["from"])) / seg["fps"] + float((plan.get("trim") or {}).get("skip") or 0); rate = clip.rate * float(film.get("speed") or 1)
    got = [small(clip[min(len(clip) - 1, int((max(0.0, begin + u * secs - float(film.get("t0") or 0)) + float(film.get("skip") or 0)) * rate + 1e-6))]) for u in (.1, .5, .9)]
    dark = [grid(x) @ np.array([.2126, .7152, .0722], np.float32) for x in (paint, got[0])]
    if min(x.std() for x in dark) >= 4 and np.corrcoef(dark[0].ravel(), dark[1].ravel())[0, 1] < .5: return None      # somebody else stands there by now: nothing to compare
    own = np.array(look(paint)); return {"off": [np.array(look(x)) - own for x in got], "paint": paint, "clip": np.concatenate(got)}


def left(d, found):
    """Did the clip leave its painting the way the shot leaves its neighbours, from its first picture to its last? found = a stranger's measures."""
    return any(all(off[k] * x > 0 and abs(off[k]) >= LEFT * min(abs(x), abs(y)) for off in d["off"]) for _t, k, x, y in found)


def pull(d):
    """The three powers (red, green, blue) that bring a clip's mean colours back to its painting's: black and white stay. None = more than a correction."""
    import numpy as np
    out = []
    for c in range(3):
        v = np.clip(d["clip"][..., c].astype(np.float32).ravel()[::7] / 255, 1e-4, 1); to = float(d["paint"][..., c].mean()) / 255; lo, hi = .2, 5.0
        for _ in range(20):
            g = (lo * hi) ** .5; lo, hi = (g, hi) if np.power(v, g).mean() > to else (lo, g)
        out.append(round((lo * hi) ** .5, 3))
    return out if all(GAMMA[0] <= g <= GAMMA[1] for g in out) else None


# ------------------------------------------------------------------ the mend
def order(count, parts):
    """Which picture stands at each place of a mended file. The strange ones are gone: the shot's own next pictures play a quarter slower for a moment, so nothing stands still and nothing behind them moves."""
    o = list(range(count))
    for q in parts:
        for side in ("head", "tail"):
            k = int(q.get(side) or 0)
            if not k: continue
            w = min(4 * k, (q["b"] - q["a"]) // (2 if q.get("head") and q.get("tail") else 1))
            for i in range(w): o[(q["a"] if side == "head" else q["b"] - w) + i] = (q["a"] + k if side == "head" else q["b"] - w) + i * (w - k) // w
    return o


def recut(src, dest, fps, parts):
    """The file once more with its parts mended ({"a", "b": its pictures, "head", "tail": the strange ones there, "pull": its three powers}), to the picture as long as before."""
    import cv2
    from whatifs import comicstage as CG, truecolour as TC
    cap = cv2.VideoCapture(str(src)); w, h, count = (int(cap.get(x)) for x in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FRAME_COUNT)); cap.release()
    pulls = ["lutrgb=" + ":".join(f"{c}='pow(val/255,{g})*255'" for c, g in zip("rgb", q["pull"])) + f":enable='between(n,{q['a']},{q['b'] - 1})'" for q in parts if q.get("pull")]
    vf = ",".join(["scale=in_color_matrix=bt709:in_range=tv:out_range=pc", "format=rgb24", *pulls, TC.CODED]) if pulls else "format=yuv420p"
    code = list(CG.code_words(fps)); code[code.index("-vf") + 1] = TC.SAYS + ",format=yuv420p"; size = w * h * 3 // 2; part = str(dest) + ".part.mp4"; said = tempfile.TemporaryFile(); todo = order(count, parts)
    a = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=said)
    b = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "-", *code, part], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=said)
    try:
        at, pic = -1, b""
        for n in todo:
            while at < n:
                pic = a.stdout.read(size); at += 1
                if len(pic) < size: raise RuntimeError(f"picture {at} of {count} did not come")
            b.stdin.write(pic)
        b.stdin.close()
        if b.wait(): raise RuntimeError("the mended file could not be written")
        os.replace(part, dest)
    except (OSError, RuntimeError) as e:
        said.seek(0); raise RuntimeError(f"{scrub(e)[:80]} {said.read().decode('utf-8', 'replace').strip()[-160:]}") from e
    finally:
        for c in (a, b):
            if c.poll() is None: c.kill(); c.wait()
        a.stdout.close(); said.close()
        try: b.stdin.close()
        except OSError: pass
        if os.path.exists(part): os.remove(part)
    return dest


def _made(src, fps, parts):
    """The mended file beside its first one, which stays as it is: the same mend has the same name, so it is made once."""
    dest = os.path.splitext(str(src))[0] + ".j" + hashlib.md5(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:8] + ".mp4"
    return dest if os.path.isfile(dest) else recut(src, dest, fps, parts)


def _parts(hits, segs, base):
    out = {}
    for h in hits:
        g = segs[h["i"]]; q = out.setdefault(h["i"], {"a": g["from"] - base, "b": g["to"] - base}); q.update({"pull": h["pull"]} if h.get("pull") else {h["side"]: h["count"]})
    return [out[i] for i in sorted(out)]


def _mend(src, idx, hits, shots, segs, fps, tall):
    """The hits of one file (it holds the shots idx) mended together and measured again: what did not help is taken out and only noted. Returns its parts, [] = it stays as it is."""
    base = segs[idx[0]]["from"]; borders = [segs[i]["from"] - base for i in idx] + [segs[idx[-1]]["to"] - base]
    for _ in range(2):
        do = [h for h in hits if h["did"] in ("cut", "colour")]
        if not do: return []
        parts = _parts(do, segs, base); new = list(shots)
        for i, s in zip(idx, measure(_made(src, fps, parts), borders, fps, tall)): new[i] = s
        there = strangers(new); bad = [h for h in do if (h["i"] in there if h["did"] == "colour" else any(side == h["side"] for side, _b in _flashes(new, h["i"], fps)))]
        if not bad: return parts
        for h in bad: h.update(did="noted", why="the mend did not help")
    return []


def _find(shots, segs, script, v, source, folder, tall, fetch=None):
    """(every hit, how many jumps were wanted). source(i) = (the file shot i stands in, its first picture there)."""
    from whatifs import paintfilm as PF
    fps = segs[0]["fps"]; hits, meant = [], 0; strikes = PF.strikes(script, v); times = PF.shot_times(script, v); struck = {k for k, (a, b) in enumerate(times) if any(a <= t < b for t in strikes)}
    for i, g in enumerate(segs):
        plan = g["plan"] if isinstance(g["plan"], dict) else {}; t0 = g.get("t0", g["from"] / fps)      # its first second in the film
        for side, before in _flashes(shots, i, fps):
            a, b = (t0, t0 + FLASH_S) if side == "head" else (t0 + (g["to"] - g["from"]) / fps - FLASH_S, t0 + (g["to"] - g["from"]) / fps)
            if plan.get("bridge" if side == "head" else "bridge_out") or any(a - .1 <= t <= b + .1 for t in strikes): meant += 1; continue
            path, base = source(i); k = _exact(path, g["from"] - base, g["to"] - base, side, before, fps, tall)
            if not k: continue
            o = i - 1 if side == "head" else i + 1; here = _place(script, g["shot"]); most = SAME_S if here and here == _place(script, segs[o]["shot"]) else MEND_S
            room = k / fps <= most and g["to"] - g["from"] >= 4 * k
            hits.append({"i": i, "what": "flash back", "side": side, "count": k, "did": "cut" if room else "noted", **({} if room else {"why": "too long to cut away"})})
    found = strangers(shots); looked = 0
    for i, m in sorted(found.items(), key=lambda x: x[1][0], reverse=True):
        if wanted(script, segs, i, struck) or looked >= LOOKED_MOST: meant += 1; continue
        looked += 1; d = drift(segs[i], folder, fetch)
        if d is None or not left(d, m): meant += 1; continue      # it looks as it was painted, or nobody can say
        p = pull(d); hits.append({"i": i, "what": NAMES[m[0][1]], "times": m[0][0], "did": "colour" if p else "noted", **({"pull": p} if p else {"why": "too far from its painting for a pull"})})
    return hits, meant


def _record(hits, segs, shots, meant):
    """The short record: what was found, where, and what was done."""
    fps = segs[0]["fps"]
    return {"shots": len(shots), "wanted": meant, "hits": [{"shot": (segs[h["i"]]["shot"] + 1) if isinstance(segs[h["i"]]["shot"], int) else None, "at": round((segs[h["i"]]["to"] if h.get("side") == "tail" else segs[h["i"]]["from"]) / fps, 2), **{k: h[k] for k in ("what", "side", "count", "times", "pull", "did", "why") if k in h}} for h in hits][:40]}


def _told(rec, name, ep, began):
    did = [h["did"] for h in rec["hits"]]; spent = sum(os.times()[:4]) - began
    log(f"{name}: {rec['shots']} shots measured at their cuts ({spent:.0f} s of a processor): {rec['wanted']} jump(s) are meant, {len(did)} not: {did.count('cut')} cut away, {did.count('colour')} pulled back to the painting, {did.count('named')} named to the viewer's mend, {did.count('noted')} only noted", "INFO", ep)


# ------------------------------------------------------------------ the long film
def joined(p, script, v, wd, out, segs, paths):
    """After paintfilm.film has joined a film: measured and mended once in its life; joined again later, the same mends are laid into the pieces that are still the same. It stops no film."""
    if not isinstance(p, dict) or not segs or not on(): return
    had = p.get("shot_jumps")
    if had is None and p.get("filmed") is not None: return      # it had its sound before this measure came: it stays as it is
    try:
        if had is None:
            had = _first(p, script, v, wd, out, segs, paths); p["shot_jumps"] = had      # the first pieces stay whole, so a job killed before this is kept begins again and nothing is mended twice
            _keep(p)
        _laid(had, out, paths, segs[0]["fps"])
    except Exception as e:
        log(f"painted film {p.get('id')}: its cuts were not measured or mended ({type(e).__name__}: {scrub(e)[:140]}): it goes on as it is", "WARN", p.get("id"))
        if had is None: p["shot_jumps"] = {"hits": [], "failed": type(e).__name__}


def _keep(p):
    from whatifs import comicfilm as CF
    CF._keep(p)


def _first(p, script, v, wd, out, segs, paths):
    from whatifs import paintalive as PA, worse as WS
    began = sum(os.times()[:4]); fps = segs[0]["fps"]; shots = measure(out, [g["from"] for g in segs] + [segs[-1]["to"]], fps)
    hits, meant = _find(shots, segs, script, v, lambda i: (paths[i], segs[i]["from"]), wd, False, lambda: PA.fetch(script, wd, p)); mends = []
    for i in sorted({h["i"] for h in hits}):
        mine = [h for h in hits if h["i"] == i]
        try: parts = _mend(paths[i], [i], mine, shots, segs, fps, False)
        except Exception as e:      # this piece stays; the others get their mend
            parts = []; why = f"{type(e).__name__}: {scrub(e)[:80]}"
            for h in mine: h.update(did="noted", why=why)
        if parts: mends.append({"piece": os.path.basename(paths[i]), "parts": parts})
    _name(p, v, hits, segs); rec = _record(hits, segs, shots, meant)
    if mends: rec["mends"] = mends
    for h in rec["hits"]:
        if h["did"] == "noted": WS.note(p, "jump", f"second {h['at']:g}")
    _told(rec, f"painted film {p.get('id')}", p.get("id"), began); return rec


def _laid(rec, out, paths, fps):
    """The mended pieces in the places of their first ones, and the film joined from them."""
    from whatifs import comicstage as CG
    mends = {m["piece"]: m["parts"] for m in rec.get("mends") or ()}; new = [_made(x, fps, mends[os.path.basename(x)]) if os.path.basename(x) in mends else x for x in paths]
    if new == list(paths): return
    lst, part = out + ".jump.txt", out + ".jump.mp4"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write(CG.joined_list(new))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", "-movflags", "+faststart", part], check=True, timeout=900)
    os.replace(part, out)


def _name(p, v, hits, segs):
    """The scenes no pull could help go to the one mend the viewer's eye has anyway (eyemend), where it is still free and the film's money holds it. Nothing is asked or bought here."""
    from whatifs import comiccheck as CC, comicfilm as CF, eyemend as EYE, paintalive as PA, paintfilm as PF, paintplan as PP
    todo = sorted((h for h in hits if h["did"] == "noted" and h["what"] != "flash back"), key=lambda h: -h["times"])[:NAMED_MOST]; e = p.get("eye") or {}
    if not todo or not EYE.on() or e.get("done") or e.get("state"): return
    sec = float(v["seconds"]); need = PF._ask_most(PP.SHOTS_STEP, ()) + PA.looks_inr(1, True) + CC.viewer_inr(sec)      # the scenes told again, the look at their clips, the second look: what eyemend.lay_aside reckons
    if not CF._fits(p, need + EYE._reserve(p, sec), "check"):
        for h in todo: h["why"] = "no room in the film's money for its repaint"
        return
    for h in todo: h["did"] = "named"; h.pop("why", None)


def named(p, faults):
    """eyemend's faults, and behind them the scenes named here; only for its first round."""
    if (p.get("eye") or {}).get("grave_days") or not on(): return faults
    return list(faults) + [{"second": round(h["at"] + .05, 2), "kind": "picture", "wrong": WRONG, "instead": ""} for h in (p.get("shot_jumps") or {}).get("hits") or () if h.get("did") == "named"]


# ------------------------------------------------------------------ the Short
def short(lid, p, ups, script, voice, src, out):
    """The same for a Short's silent film as it was just drawn, before it is kept: one file, mended in one pass. It has no viewer's mend to be named to: what no pull helps is noted."""
    if not ups or not on(): return
    ep = str(p.get("ep") or lid)
    try:
        from whatifs import paintfilm as PF
        began = sum(os.times()[:4]); segs, at = [], 0; times = PF.shot_times(script, voice)
        for P in ups:
            n = max(1, int(round(P["secs"] * P["fps"]))); segs.append({"shot": P.get("at"), "from": at, "to": at + n, "shot_from": at, "fps": P["fps"], "plan": P, "t0": (times[P["at"]][0] if isinstance(P.get("at"), int) and P["at"] < len(times) else -9.0) + float((P.get("trim") or {}).get("skip") or 0)}); at += n      # as paintcut.draw counts them
        fps = segs[0]["fps"]; tall = int(ups[0].get("h") or 0) > int(ups[0].get("w") or 1); shots = measure(out, [g["from"] for g in segs] + [at], fps, tall)
        hits, meant = _find(shots, segs, script, voice, lambda i: (out, 0), src, tall); parts = _mend(out, list(range(len(segs))), hits, shots, segs, fps, tall) if hits else []
        if parts: os.replace(_made(out, fps, parts), out)
        p["shot_jumps"] = rec = _record(hits, segs, shots, meant); _told(rec, f"phone version {ep}", ep, began)
        if noted := [h for h in rec["hits"] if h["did"] == "noted"]:
            from whatifs import worse as WS
            WS.add_to_film(lid, "short", f"{len(noted)} jump(s) of light or picture were found and not mended")
    except Exception as e: log(f"phone version {ep}: its cuts were not measured or mended ({type(e).__name__}: {scrub(e)[:140]}): it goes on as it is", "WARN", ep)


# ------------------------------------------------------------------ a file without a plan
def guess(path, fps=12):
    """The cuts of a file whose plan is not known, in pictures at fps a second: only for a look by hand."""
    import numpy as np
    cuts, was, steps, n = [0], None, [], 0
    for n, a in enumerate(_pictures(path, rate=fps), 1):
        g = grid(a)
        if was is not None:
            d = float(np.abs(g - was).mean())
            if d > CUT and d > 3 * (float(np.median(steps[-12:])) if steps else 0) + 3 and n - 1 - cuts[-1] >= 3: cuts.append(n - 1)
            steps.append(d)
        was = g
    return cuts + [n]


def found(path, fps=12):
    """[(from, to, which measure, how many times over the limit)] of the strangers in a file without a plan."""
    import numpy as np
    cuts = guess(path, fps); shots = [{"x": [], "first": None, "last": None} for _ in cuts[1:]]; j = 0
    for n, a in enumerate(_pictures(path, rate=fps)):
        while j + 1 < len(shots) and n >= cuts[j + 1]: j += 1
        shots[j]["x"].append(look(a))
    for s in shots: s["first"], s["last"] = np.array(s["x"][:6][-1]), np.array(s["x"][-6:][0])
    return [(round(cuts[i] / fps, 2), round(cuts[i + 1] / fps, 2), NAMES[m[0][1]], m[0][0]) for i, m in strangers(shots).items()]


if __name__ == "__main__":
    import sys
    for row in found(sys.argv[1]): print(*row)
