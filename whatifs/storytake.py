"""THE STORY ROAD, a shot that buys nothing: an earlier picture or clip of the film taken again by code, from where it stopped, from its start, held, mirrored, nearer or at night. See docs/CURRENT/SYSTEM.md."""
# THE SIZE RULE (24 Dec 2026): a film is 8 new pictures and 7 clips; its other shots stand on them. A shot says so in its fields: "same" = the earlier shot, "take" = on (its clip goes on where it stopped), again (from its start), held (its last
# frame that was seen, the camera alone moves), picture (its picture, the camera alone moves; without "same": this shot's own new picture), "reverse" = its clip runs back (storypics._replay). "near" = one thing or one face in it to go close to:
# a look finds where it is; "flip" = its mirror; "light" = night or pale.
from __future__ import annotations
import os, re, subprocess

SLOWEST = 1.3                   # a clip is never played slower than this: one of which too little is left goes a step back instead
NEAR_Z, NEAR_NONE = (1.25, 2.2), {"at": [0.5, 0.42], "zoom": 1.5}      # how near a "near" goes; and where, when no look finds it
LIGHTS = {"night": "eq=brightness=-0.09:saturation=0.85,colorbalance=rs=-.10:bs=.12:bm=.08", "pale": "eq=saturation=0.45:brightness=0.05:contrast=0.92"}
WHERE = ('Find this in the picture: "{what}". Answer ONLY with this JSON: {{"box": [top, left, bottom, right]}}, each a whole number from 0 to 1000 of the picture\'s height or width, tight around it; {{"box": []}} when it is not there.')

SOLID = ' Put "see_through" into the same JSON: true when the thing itself is made of glass, water, rain, smoke or light, so that one sees through it, else false.'

def _run(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=300)

def length(path):
    import cv2
    c = cv2.VideoCapture(path); s = c.get(cv2.CAP_PROP_FRAME_COUNT) / (c.get(cv2.CAP_PROP_FPS) or 24.0); c.release(); return s

def begins(take, secs, had, end):
    """The second at which the earlier clip (had seconds long, seen up to `end`) begins in this shot of `secs` seconds."""
    return 0.0 if take == "again" else max(0.0, min(end, had - secs / SLOWEST))

def _frame(clip, at, out): _run("-ss", f"{max(0.0, min(at, length(clip)) - 0.09):.3f}", "-i", clip, "-frames:v", "1", out); return out

class SeeThrough(ValueError): pass

def found(img, what, ep=None, solid=False):
    """Where `what` lies in the picture: left, top, right, bottom as shares of it. One cheap look. Raises when it is not there; with solid (it is to be cut out) also when the ground is seen through it."""
    from PIL import Image
    from whatifs import storypics as SP
    from whatifs.core import cost_mark
    from whatifs.models import ask_vision
    with cost_mark(SP.MARK), Image.open(img) as im: r = ask_vision("You find things in pictures. Answer with JSON only.", WHERE.format(what=what.replace('"', "'")) + (SOLID if solid else ""), [SP._b64(im)], episode=ep)
    if solid and r.get("see_through") is True: raise SeeThrough("one sees through it")
    t, l, b, r_ = (min(1.0, max(0.0, float(v) / 1000)) for v in r["box"])
    if r_ - l < 0.02 or b - t < 0.01: raise ValueError("an empty box")
    return l, t, r_, b

MANY = ('Find each of these in the picture:\n{names}\nAnswer ONLY with this JSON: {{"boxes": {{"1": [top, left, bottom, right], "2": ...}}}}, one box for each number, each value a whole number from 0 to 1000 of the picture\'s height or width, tight around the thing; [] for one that is not there.')

def _stand(box):
    l, t, r_, b = box; w, h = r_ - l, b - t
    return {"at": [round((l + r_) / 2, 4), round((t + b) / 2, 4)], "zoom": round(min(NEAR_Z[1], max(NEAR_Z[0], min(0.7 / w, 0.5 / h))), 3)}

def views(img, whats, ep=None):
    """view() for everything the shots of one picture go near to, by ONE look: {what: {"at", "zoom"}}; what is not there is not in it. Raises when nobody answered."""
    from PIL import Image
    from whatifs import storypics as SP
    from whatifs.core import cost_mark
    from whatifs.models import ask_vision
    names = "\n".join(f"{i}. " + w.replace('"', "'").replace("\n", " ") for i, w in enumerate(whats, 1)); out = {}
    with cost_mark(SP.MARK), Image.open(img) as im: r = ask_vision("You find things in pictures. Answer with JSON only.", MANY.format(names=names), [SP._b64(im)], episode=ep)
    boxes = r["boxes"]
    for i, w in enumerate(whats, 1):
        try: t, l, b, r_ = (min(1.0, max(0.0, float(v) / 1000)) for v in boxes[str(i)])
        except (KeyError, TypeError, ValueError): continue
        if r_ - l >= 0.02 and b - t >= 0.01: out[w] = _stand((l, t, r_, b))
    return out

def view(img, what, ep=None):
    """Where the camera stands to see `what` large: {"at", "zoom"}; the whole picture when nothing is asked for."""
    if not what: return {"at": [0.5, 0.5], "zoom": 1.0}
    from whatifs.core import log, scrub
    try:
        return _stand(found(img, what, ep))
    except Exception as e: log(f"the near shot of '{what[:40]}' was not found ({type(e).__name__}: {scrub(e)[:80]}): it goes to the middle", "WARN", ep); return dict(NEAR_NONE)

def moves(camera, v, secs):
    """The camera's way over a still picture, from its words: a slow push in when they name none. The keys storylayer reads."""
    says = lambda rx: re.search(rx, camera or "", re.I); (x, y), z = v["at"], v["zoom"]; last = max(0.2, secs); high = lambda z1: y + 0.38 * (1 / z1 - 1 / z); k = lambda t, x, y, z: {"t": round(t, 3), "at": [min(1.0, max(0.0, x)), min(1.0, max(0.0, y))], "zoom": round(z, 4)}
    if says(r"\b(?:locked|holds|does not move)\b") and not says(r"\bthen\b"): return [k(0, x, y, z), k(last, x, y, z)]      # no way at all: what moves is in the picture
    if says(r"\b(?:shak|jolt|judder|trembl)"):
        return [k(0.05 * i, x + (0.012 if i % 2 else -0.012) * (i < 12), y + (0.008 if i % 4 < 2 else -0.008) * (i < 12), max(1.06, z)) for i in range(13)]
    if says(r"\b(?:slid|pan|along|sideways|aside)"): d = 0.16 * (-1 if says(r"\bleft\b") else 1); z = max(1.4, z); return [k(0, x - d, y, z), k(last, x + d, y, z)]
    if says(r"\b(?:sink|down)"): z = max(1.4, z); return [k(0, x, y - 0.16, z), k(last, x, y + 0.16, z)]
    if says(r"\b(?:ris|up)\w*\b"): z = max(1.4, z); return [k(0, x, y + 0.16, z), k(last, x, y - 0.16, z)]
    if says(r"\b(?:pull|back|out)\b"): return [k(0, x, high(z * 1.14), z * 1.14), k(last, x, y, z)]
    z1 = z * (1.05 if says(r"\bstill\b") else 1.13); return [k(0, x, y, z), k(last, x, high(z1), z1)]      # it goes nearer to the upper part, where the heads are: to the middle it cut off who stands high (25 Dec 2026)

def taken(x, clip, pic, out, secs, end=0.0, k=1, ep=None):
    """Shot k as a file of `secs` seconds (the film slows a shorter one): x = its fields, clip = the earlier shot's clip as the film has it, seen up to second `end`, pic = the picture it stands on. Nothing is bought."""
    from whatifs import storylayer as LAY
    take = x.get("take") or "again"; flat = [f for f in ("hflip" if x.get("flip") else "", LIGHTS.get(x.get("light") or "", "")) if f]; tmp = out[:-4] + "_from.png"
    if take in ("held", "picture"):
        if take == "held": _frame(clip, end, tmp)
        else: _run("-i", pic, "-frames:v", "1", tmp)
        if flat: two = out[:-4] + "_flat.png"; _run("-i", tmp, "-vf", ",".join(flat), "-frames:v", "1", two); os.replace(two, tmp)
        v = x.get("seen")      # it was found already, in the picture as it was drawn (views)
        if v and x.get("flip"): v = {"at": [1 - v["at"][0], v["at"][1]], "zoom": v["zoom"]}
        return LAY.film({"view": moves(x.get("move") or x.get("camera"), v or view(tmp, x.get("near"), ep), secs), "pieces": []}, tmp, secs + 0.1, secs + 0.1, out)
    had = length(clip); t0 = begins(take, secs, had, end); part = out[:-4] + "_part.mp4"
    if x.get("near"):
        v = view(_frame(clip, t0 + 0.1, tmp), x["near"], ep); z = v["zoom"]; cx, cy = (min(max(c, 0.5 / z), 1 - 0.5 / z) - 0.5 / z for c in v["at"]); flat = [f"crop=2*trunc(iw/{z}/2):2*trunc(ih/{z}/2):iw*{cx:.4f}:ih*{cy:.4f}", f"scale={LAY.W}:{LAY.H}:flags=lanczos", *flat]
    _run("-ss", f"{t0:.3f}", "-t", f"{min(secs + 0.1, had - t0):.3f}", "-i", clip, "-vf", ",".join([*flat, "fps=30"]), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", part); os.replace(part, out)
    return out


# ------------------------------------------------------------------ A STORY THAT COSTS MORE THAN ONE FILM MAY IS THINNED, NEVER THROWN AWAY (help desk 4, 25 Dec 2026: in a practice life 79 of 92 written stories were lost to a number)
CARRIED = re.compile(r"\b(?:shak|jolt|judder|trembl|push|pop|slid|glid|sink|ris|star|look|stand|sit|wait|listen|smil|hold|read|see|notic|frown|blink)\w*", re.I)      # a deed that a picture can carry when the camera moves: nobody has to be seen walking, falling or throwing
SHAKES, SLIDES = re.compile(r"\b(?:shak|jolt|judder|trembl|bang|slam|crash)\w*", re.I), re.compile(r"\b(?:slid|glid|walk|run|roll|driv|pass)\w*", re.I)

def _kept(st):
    """The shots nobody touches: the first, the last, those of the turn and of the answer, those marked hero, the first one that shows whom the last beat needs, and what all of these stand on."""
    from whatifs import storyshort as ST
    xs = ST.shots(st); turn = {st["mood"].get("turn_beat") or 0, st["one_question"]["answered"]}; at = [k for k, b in enumerate(st["beats"], 1) for _x in b["shots"]]
    keep = {1, len(xs)} | {k for k, x in enumerate(xs, 1) if x["hero"] or at[k - 1] in turn} | {next(k for k, x in enumerate(xs, 1) if f in x["figures"]) for x in st["beats"][-1]["shots"] for f in x["figures"]}
    return keep | {ST.base(st, k) for k in keep} | {ST.owner(st, k) for k in keep}

def _copy(st):
    import json
    return json.loads(json.dumps(st))

def _still(st, k):
    """Shot k as a picture that the camera moves, no clip: (the story, what was done)."""
    from whatifs import storyshort as ST
    two = _copy(st); x = ST.shots(two)[k - 1]; x["take"] = "picture"; way = moves(x["camera"], NEAR_NONE, x["seconds"])
    if way[0]["at"] == way[-1]["at"] and way[0]["zoom"] == way[-1]["zoom"] and len(way) < 3: x["camera"] = "the picture shakes" if SHAKES.search(x["act"]) else "slides along" if SLIDES.search(x["act"]) else "a quick push in"      # it names no way of its own: a picture nobody moves is no shot
    return two, f"shot {k} is a picture the camera moves"

def _nearer(st, k):
    """Shot k as a closer cut of an earlier picture of the same room that shows the same people: (the story, what was done), or None when there is none."""
    from whatifs import storyshort as ST
    two = _copy(st); xs = ST.shots(two); x = xs[k - 1]
    j = next((j for j in range(k - 1, 0, -1) if xs[j - 1]["place"] == x["place"] and x["figures"] and set(x["figures"]) <= set(xs[j - 1]["figures"]) and not xs[j - 1].get("layers") and not xs[j - 1].get("near")), 0)
    if not j or x.get("layers") or x.get("lifted"): return None
    who = "the face of " + next(f["who"] for f in two["figures"] if f["id"] == x["figures"][0])
    for c in ("like", "part", "crowd", "bubble", "move", "effect"): x.pop(c, None)
    x.update(same=j, take="picture", near=who[:80], camera="a quick push in", start=f"Nearer in the picture of shot {j}: {who[:80]}, large", act=f"We come closer: {who[:80]}", end=f"{who[:80]} fills all of the frame"); return two, f"shot {k} is a closer cut of shot {j}"

def _leant_on(st, k):
    """Does another shot stand on the picture of shot k, or take something out of it?"""
    from whatifs import storyshort as ST
    return any(k in (x.get("same"), x.get("like"), *(v["of"] for v in x.get("lifted") or [])) for x in ST.shots(st))

def thinned(st, words=True):
    """(the story inside what one film may cost, [what was done]): itself and [] when it fits, (None, [..]) when it cannot be brought there. First a clip becomes a picture that the camera moves, those first whose deed that carries; then, with words, a picture
    becomes a closer cut of its neighbour, and its words say so. _kept is never touched, no line is changed, and nothing new may be wrong with the story (storyshort.faults). It stops as soon as the price fits. No model is asked."""
    from collections import Counter
    from whatifs import storyrun as RUN, storyshort as ST
    cost = lambda s: RUN.dear(len(ST.pictures(s)), len(ST.filmed(s)), bool(s.get("id")) or ST._AHEAD[0]); wrong = lambda s: Counter(c for c, _say in ST.faults(s) if c not in ("price", "pictures", "clips"))
    if not cost(st): return st, []
    keep, was, did = _kept(st), wrong(st), []
    def rank(s, k):
        xs = ST.shots(s); x = xs[k - 1]; return (not CARRIED.search(x["act"]), any(0 < j <= len(xs) and xs[j - 1].get("take") in ("picture", "held") for j in (k - 1, k + 1)), x["seconds"])      # never two moved pictures side by side while another may be taken
    for of, way in ((ST.filmed, _still), *(((ST.pictures, _nearer),) if words else ())):
        while cost(st):
            for k in sorted((k for k in of(st) if k not in keep and not (way is _nearer and _leant_on(st, k))), key=lambda k: rank(st, k)):
                got = way(st, k)
                if got and cost(got[0]) < cost(st) and not wrong(got[0]) - was: st = got[0]; did.append(got[1]); break
            else: break
    return (None if cost(st) else st), did
