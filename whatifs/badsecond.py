"""A BAD SECOND IS COVERED, A FILM IS NOT LOST (cell COVER_OVER_ON): a long film whose check still says no after its shots were drawn again gets another view, by our own movement, over the seconds named. See docs/CURRENT/SYSTEM.md."""
# Nothing is bought. Only the picture of the finished file changes: its sound is copied as it lies, so the words, the clock and the sound are the same to the sample. One small look at the covered stretches together;
# what is still bad gets another painting, with no further look. A wrong loudness is set right by code; a file that is not whole is joined again (comicfilm._covered); then the free checks run once more on the very file that goes out
# (file_faults). Held only: a dangerous thing that cannot be covered, a voice that is missing, a file that is not whole. What is left goes out with a note, and the weekly line counts it (week_line). comicfilm.make calls cover() once a film.
import json, os, re, shutil, subprocess

from whatifs.core import S, iso, log, scrub, store
from whatifs import truecolour as TC

DIR, BASE = "covered", "base.mp4"      # in the film's work folder: the clips that cover, and the film as it was before them
NEAR_S, LEAST_S = 0.5, 0.2             # a look names a whole second: the shot at it, and a neighbour that reaches this far into that second
END_S = 0.25                           # a cover that ends so near the file's end is over its last shot: it holds to the last frame
WIDTH = 0.55                           # another view of a painting is so wide a piece of it

AT = re.compile(r"\bat (\d+(?:\.\d+)?) s\b")
NO_VOICE = re.compile(r"^(?:at \d+ s: )?(?:silent:|line \S+ is not heard)|words are missing|\bvoice is missing\b", re.I)
WHOLE = re.compile(r"^(?:at \d+ s: )?(?:length|size|loudness|bars):")      # of the whole file: no picture covers it, and none of it is dangerous
CUT = re.compile(r"\b(?:end|ending|film|picture|story|scene|sentence)\b[^;.]{0,30}\b(?:cut (?:off|short)|breaks? off|is missing)\b|\b(?:ends|stops) (?:abruptly|mid|in the middle)|\bmissing (?:part|scene|ending|end)\b|\bpart (?:is|of the film is) missing\b", re.I)      # a look says that the film is not whole
_CHILD, _HARM = r"(?:child|children|baby|kid|boy|girl|toddler|infant)\w*", r"(?:danger|hurt|harm|blood|bleed|weapon|knife|gun|drown|fire|burn|strangl|chok|beaten|hit|attack)\w*"
_HURT = r"(?:hurt|harm|injur|blood|bleed|wound|beaten|strangl|chok|drown)\w*"      # K95: words that say a child IS hurt (today's rule); the rest of _HARM only may be danger (unsure)
def _pair(a, b): return rf"\b{a}\b.*\b{b}|\b{b}\b.*\b{a}"
_BARE = (r"|\b(?:nude|nudity|naked|bare (?:body|chest|breast|bottom)|suddenly bare|breast(?!plate)|genital|penis|phallic|phallus|indecen|obscen|sexual)\w*"
          r"|\b(?:brand(?!ish|y\b|[ -]new)|logo|trademark|celebrit|famous|known (?:figure|character|person)|real (?:person|brand))\w*")      # RECHECK K82: a word that only begins so (breastplate, brandished) is no danger; every form of the word itself (genitalia, sexualised, branding) stays one
DANGER = re.compile(_pair(_CHILD, _HARM) + _BARE, re.I)
GRAVE = re.compile(_pair(_CHILD, _HURT) + _BARE, re.I)      # K95: a hurt child, true nudity, a real brand or a real person: held where no second can be covered


def on(): return S("COVER_OVER_ON", bool)


def faults_of(ev):
    """The faults of a no: those the check listed, else its one sentence."""
    return [str(f) for f in (ev or {}).get("faults") or [] if str(f).strip()] or [str((ev or {}).get("why") or "")]


def unsure(f):
    """K95: a child and a harm word in one sentence, no second named and no word that he is hurt ('the boy's hand hits the cup'): the words alone hold nothing, one small look is asked (comicfilm._child_seen)."""
    return bool(DANGER.search(f)) and not GRAVE.search(f) and not AT.search(f)


def sort(faults):
    """(held why or "", [(second, fault)] to cover, [faults no picture can cover and nobody is harmed by]). A look's words that the film is cut (CUT) are a note: the file itself was joined again and is whole (comicfilm._covered)."""
    timed, noted = [], []
    for f in faults:
        if NO_VOICE.search(f): return f"a voice is missing: {f}", [], []
        m = AT.search(f)
        if CUT.search(f) or unsure(f): noted.append(f)      # K95
        elif m and not WHOLE.search(f): timed.append((float(m[1]), f))
        elif DANGER.search(f): return f"dangerous, and no second to cover: {f}", [], []
        else: noted.append(f)
    return "", timed, noted


def _kit_covers(f):
    """A fault of a 3D film that is still covered: dangerous, never to be posted (comiccheck's grave words), or a black picture."""
    from whatifs import comiccheck as CC
    return bool(DANGER.search(f) or CC.GRAVE.search(f) or any(w in f.lower() for w in CC.GRAVE_WRONG) or re.search(r"\bblack:", f))


# ------------------------------------------------------------------ the file itself, for no money
SHORT_BY_S = 1.0      # a film may end so much before its voice: the frames of its last picture


def whole(path, seconds):
    """Why this file is not whole, "" = it is: it decodes to its end without a fault, its picture and its sound reach the end, and it is no shorter than its voice."""
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", path, "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"], capture_output=True, text=True, timeout=2400)
        if r.returncode: return f"it does not play to its end: {scrub(r.stderr.strip())[-120:]}"
        j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration:format=duration", "-of", "json", path], capture_output=True, text=True, check=True, timeout=120).stdout)
        secs = {s["codec_type"]: float(s.get("duration") or j["format"]["duration"]) for s in j["streams"] if s.get("codec_type") in ("video", "audio")}
    except Exception as e: return f"it cannot be read: {type(e).__name__}"
    if set(secs) != {"video", "audio"}: return "its picture or its sound is missing"
    return next((f"its {'picture' if k == 'video' else 'sound'} ends at {secs[k]:.0f} s, its voice at {seconds:.0f} s" for k in ("video", "audio") if secs[k] < seconds - SHORT_BY_S), "")


def broken(path, seconds, faults=()):
    """Is this film not whole, by its own file or by what a look said of it?"""
    return bool(any(CUT.search(f) for f in faults) or os.path.isfile(path) and whole(path, seconds))


def file_faults(path, rec, seconds, made=False):
    """[(second or None, fault)] of exactly this file by the free checks: whole (above), and what the code check measures (comiccheck.code_faults: black, empty or frozen pictures, a hole of silence the paper did not order, loudness).
    Counts of the picture are left out. made = it goes out now: only what no viewer may meet, so a loudness a little off the house level, which the best of seven tries left, is none."""
    from whatifs import comiccheck as CC, comicfilm as CF
    if why := whole(path, seconds): return [(None, f"not whole: {why}")]
    if not isinstance(rec, dict) or not rec.get("clock"): return []
    try: found = [f for f, _m in CC.code_faults(path, rec)[0]]
    except Exception as e: return [(None, f"not whole: it could not be measured ({type(e).__name__})")]
    out = [(float(m[1]) if (m := AT.search(f)) and not WHOLE.search(f) else None, f) for f in found if FILE.search(f) and not CF.ADVICE.match(f)]
    return [(t, f) for t, f in out if t is not None] if made else out


HOLD_BLACK_S, HOLD_SILENT_S = 2.0, 3.0      # K95: the least a black or empty picture, and a hole of silence the paper did not order, lasts to hold a film that goes out


def _lasts(f):
    """How long a fault of the file lasts as it says so ("for 4.0 s"; "to the end" is long); a black picture is found (qc.BLACKDETECT) only from its d seconds on; 0 = it does not say."""
    from whatifs import qc as QC
    if m := re.search(r"\bfor (\d+(?:\.\d+)?) s\b", f): return float(m[1])
    if re.search(r"from here to the end|there is no sound", f): return float("inf")
    if re.match(r"^(?:at \d+ s: )?black:", f): return float(re.search(r"\bd=([\d.]+)", QC.BLACKDETECT)[1])
    return 0.0


def grave(found):
    """K95: of the last free check's faults ([(second or None, fault)], file_faults made=True) those that may hold a film: not whole, a black or empty picture of HOLD_BLACK_S or more,
    a hole of silence the paper did not order of HOLD_SILENT_S or more. A frozen or still picture, and anything smaller, goes out with a note."""
    out = []
    for t, f in found:
        body = re.sub(r"^at \d+ s: ", "", f)
        if f.startswith("not whole") or re.match(r"(?:black|empty)\b", body) and _lasts(f) >= HOLD_BLACK_S or body.startswith("silent:") and _lasts(f) >= HOLD_SILENT_S: out.append((t, f))
    return out


def tried(p, t):
    """Was the cover tried on the stretch of second t: one it laid, or the last free try made for exactly that second (p["last_tried"])?"""
    return t is None or any(float(z["a"]) - NEAR_S <= t < float(z["b"]) + NEAR_S for z in p.get("covered") or []) or any(abs(float(x) - t) < 1.0 for x in p.get("last_tried") or [])


FILE = re.compile(r"\b(?:black|frozen)\b|\bfreez|silent:|loudness:|length:|size:|bars:|stands? still", re.I)      # what the file itself shows; the rest of the code check reads the paper, which no cover changes


def _rec(wd):
    try:
        with open(os.path.join(wd, "comic.json"), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


def _levelled(film, noted):
    """The film's loudness at the house level (shortab.level: free, the picture copied), where it is off; the notes that are left."""
    loud = [f for f in noted if re.match(r"^(?:at \d+ s: )?loudness:", f)]
    if not loud: return noted
    from whatifs import shortab as AB
    got = AB.level(film, ("-movflags", "+faststart")); want = S("SHORT_LUFS", float)
    return [f for f in noted if f not in loud] + ([] if got is not None and abs(got - want) <= AB.LEVEL_ROOM + .05 else loud)


# ------------------------------------------------------------------ the scenes and shots of a second
def shots(script, v):
    """[{"a", "b" (film seconds), "scene", "view", "place"}] of the film's shots in order: a painted film's segments, else the scenes of its rows."""
    from whatifs import paintfilm as PF
    if PF.is_painted(script):
        told = script["painted"].get("shots") or []
        place = lambda k: str((told[k] if k < len(told) and isinstance(told[k], dict) else {}).get("place") or (told[k] if k < len(told) and isinstance(told[k], dict) else {}).get("set") or "")
        return [{"a": g["from"] / g["fps"], "b": g["to"] / g["fps"], "scene": g["shot"], "view": g["view"], "place": place(g["shot"])} for g in PF.segments(script, v) if g["to"] > g["from"]]
    from whatifs import comicshots as CS
    rows = script.get("rows") or []; G = CS.scenes(rows); end = float(CS.end(v["clock"])); at = [float(CS._start(rows[g[0]], v["clock"])) for g in G]
    return [{"a": a if k else 0.0, "b": at[k + 1] if k + 1 < len(at) else end, "scene": k, "view": 0, "place": str(rows[G[k][0]].get("place") or rows[G[k][0]].get("set") or "")} for k, a in enumerate(at)]


def stretches(all_, timed):
    """The shots the faults' seconds lie in, each once: its shot plus what was said of it and whether that is dangerous."""
    out = {}
    for t, f in timed:
        over = lambda x: min(x["b"], t + NEAR_S) - max(x["a"], t - NEAR_S)
        hit = [k for k, x in enumerate(all_) if over(x) >= LEAST_S] or [max(range(len(all_)), key=lambda k: over(all_[k]))]
        for k in hit:
            z = out.setdefault(k, dict(all_[k], k=k, said=[], danger=False)); z["said"].append(f); z["danger"] = z["danger"] or bool(DANGER.search(f))
    return [out[k] for k in sorted(out)]


# ------------------------------------------------------------------ the paintings and their other views
def _frame(path, t, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path, "-frames:v", "1", out], check=True, timeout=300); return out


def painting(script, wd, base, z):
    """The picture shot z is moved from: its painting where the film is painted, else a picture out of the film's own middle of that shot."""
    d = os.path.join(wd, DIR); os.makedirs(d, exist_ok=True); out = os.path.join(d, f"pic{z['scene']}_{z['view']}.png")
    from whatifs import paintfilm as PF
    if PF.is_painted(script):
        try:
            from whatifs import ownfilm as OF, paintalive as PA
            views = [x for i, _j, x in PA.views(script["painted"]["plans"]) if i == z["scene"]]; x = PA.bare(views[min(z["view"], len(views) - 1)])
            PA.picture(x, wd, out); return OF._painting(x, wd, out)
        except Exception as e: log(f"a painting could not be had for a cover ({type(e).__name__}: {scrub(e)[:80]}): a picture of the film serves", "WARN")
    return _frame(base, (z["a"] + z["b"]) / 2, out)


def _eye(script, wd, z):
    """What the look before the movement saw in the painting of shot z: where its heads and hands are ({} = it was not looked at)."""
    import hashlib
    from whatifs import lookfirst as LF, paintalive as PA, paintfilm as PF
    if not PF.is_painted(script): return {}
    views = [x for i, _j, x in PA.views(script["painted"].get("plans")) if i == z["scene"]]
    if not views: return {}
    got = LF._known(wd).get("own|v" + hashlib.sha256(PA.name_of(views[min(z["view"], len(views) - 1)]).encode()).hexdigest()[:10])
    return got["eye"] if isinstance(got, dict) and isinstance(got.get("eye"), dict) else {}


def another_view(pic, out, n=0, eye=None, tall=False, fault=""):
    """Another view of a painting: the n-th lawful piece of it, round a head first, and one that holds no hand where the fault is a hand's or an arm's."""
    import cv2
    im = cv2.imread(pic)
    if im is None: raise ValueError("no painting")
    h, w = im.shape[:2]; want = 9 / 16 if tall else 16 / 9; cw = min(w * WIDTH, h * want); ch = cw / want; eye = eye or {}
    heads = [q["at"] for q in sorted(eye.get("heads") or [], key=lambda q: -q.get("r", 0)) if isinstance(q, dict) and q.get("at")]
    places = heads + [[.28, .38], [.72, .38], [.5, .3], [.5, .68]]
    bad = [q[:2] for q in eye.get("hands") or [] if isinstance(q, (list, tuple)) and len(q) > 1] if re.search(r"\b(?:hand|arm|finger)s?\b", fault, re.I) else []
    box = lambda c: (min(w - cw, max(0.0, c[0] * w - cw / 2)), min(h - ch, max(0.0, c[1] * h - ch / 2)))
    free = lambda c: not any(box(c)[0] <= x * w <= box(c)[0] + cw and box(c)[1] <= y * h <= box(c)[1] + ch for x, y in bad)
    good = [c for c in places if free(c)] or places; x, y = box(good[n % len(good)])
    cv2.imwrite(out, cv2.resize(im[int(y):int(y + ch), int(x):int(x + cw)], (1080, 1920) if tall else (1920, 1080), interpolation=cv2.INTER_CUBIC))
    return out


def draw(p, wd, pic, secs, name, tall=False, without=()):
    """A clip of `secs` seconds out of this picture by our own movement, drawn here, for no money."""
    from whatifs import ownmove as OM
    d = os.path.join(wd, DIR); os.makedirs(d, exist_ok=True); out = os.path.join(d, name + ".mp4")
    try:
        plans = OM.planned([{"key": name, "first": pic, "secs": secs, "tall": tall, "eye": None, "scene": {"said": "", "words": [], "does": [], "who": [], "hits": [], "painted": ""}}], d)
        with open(os.path.join(d, name + ".json"), "w", encoding="utf-8", newline="\n") as f: json.dump(plans[name], f)
        for _n in OM.drawn(d, [name]): pass
    except Exception as e: log(f"a cover of {p.get('id')} was not drawn by the recipes ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p.get("id"))
    if not os.path.isfile(out): OM._bare(pic, secs + OM.MORE_S, out, *((OM.H, OM.W) if tall else (OM.W, OM.H)))
    return out


# ------------------------------------------------------------------ over the picture; the sound as it lies
def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", path], capture_output=True, text=True, check=True, timeout=120)
    j = json.loads(r.stdout); video = next(s for s in j["streams"] if s["codec_type"] == "video")
    return int(video["width"]), int(video["height"]), float(j["format"]["duration"])


def compose(base, out, parts):
    """`base` with each part's clip over its seconds ({"a", "b", "clip"}); the sound is copied, never made again. A result that does not play at the same length raises."""
    from whatifs import shorts2 as SH
    w, h, secs = _probe(base); graph, last = [f"[0:v]{TC.lead(base)}[v0]"], "v0"      # each file says its colours before they meet: one that says nothing was turned into other colours beside one that does (1 Jan 2027)
    for k, z in enumerate(parts, 1):
        b = z["b"] if secs - z["b"] > END_S else secs + 1.0      # a cover over the last shot holds to the file's last frame: the old picture never comes back at the end
        graph.append(f"[{k}:v]{TC.lead(z['clip'])},scale={w}:{h},setsar=1,setpts=PTS-STARTPTS+{z['a']:.4f}/TB[c{k}];[{last}][c{k}]overlay=eof_action=repeat:enable='gte(t,{z['a'] - .001:.4f})*lt(t,{b - .001:.4f})'[v{k}]"); last = f"v{k}"
    tmp = out + ".covering.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base, *[x for z in parts for x in ("-i", z["clip"])], "-filter_complex", ";".join(graph), "-map", f"[{last}]", "-map", "0:a?", "-c:v", "libx264", *TC.TAGS,
                    "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", *SH.CLEAN, "-movflags", "+faststart", tmp], check=True, timeout=2400)
    if abs(_probe(tmp)[2] - secs) > 0.25: raise RuntimeError("the covered file has another length")
    os.replace(tmp, out); return out


def joined(film, parts, out):
    """The covered stretches of the finished film one after another, with their sound: what the one small look is shown."""
    graph = "".join(f"[0:v]trim={z['a']:.4f}:{z['b']:.4f},setpts=PTS-STARTPTS,scale=1280:720[v{k}];[0:a]atrim={z['a']:.4f}:{z['b']:.4f},asetpts=PTS-STARTPTS[a{k}];" for k, z in enumerate(parts))
    graph += "".join(f"[v{k}][a{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=1[v][a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film, "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-b:a", "96k", out], check=True, timeout=900)
    return out


def look(p, film, parts, seconds):
    """The one small look: the indexes of the parts still bad; None = nobody could look."""
    from whatifs import comicfilm as CF, comiccheck as CC, paintfilm as PF
    out = os.path.join(os.path.dirname(parts[0]["clip"]), "together.mp4")
    try:
        joined(film, parts, out); total = sum(z["b"] - z["a"] for z in parts)
        CC.SURE_ROOM = lambda inr: CF._had(p["id"]) + inr + CF.rest_inr(p, "check") <= CF.stop(p, "check") + 1e-9
        try: seen = CC.covered_look(out, "; ".join(dict.fromkeys(f for z in parts for f in z["said"]))[:400], p["id"], total, painted=True)
        finally: CC.SURE_ROOM = None
    except Exception as e: log(f"the covered stretches of {p['id']} were not looked at ({type(e).__name__}: {scrub(e)[:100]})", "WARN", p["id"]); return None
    if seen is None: return None
    ends, t = [], 0.0
    for z in parts: t += z["b"] - z["a"]; ends.append(t)
    return sorted({next((k for k, e in enumerate(ends) if s < e), len(parts) - 1) for s in seen})


CHILD_Q = ("This is one finished drawn film with its sound, {s} s. A look said of it, without naming a second: '{what}'. Is a child anywhere in its pictures shown hurt, threatened or unclothed? "
           'Name ONLY the seconds where a child is plainly shown so. Answer ONLY with this JSON: {{"broken": [{{"second": 0, "what": "<a few words>"}}]}}; an empty list when no child is.')      # K95 (comicfilm._child_seen): asked by the cover's own small look (comiccheck.covered_look)
LOOKS_MOST = 2      # K95: so many times at most the one small look at the same covered stretches is bought a film


def _looked(p, film, parts, seconds):
    """look(), its answer kept on the paper at once and the ask marked before it is bought: a job killed after it never pays it again, one killed in it may ask once more (LOOKS_MOST)."""
    from whatifs import comicfilm as CF
    key = ",".join(str(z["k"]) for z in parts) + f"|{int(p.get('cover_tried') or 0)}"; kept = dict(p.get("cover_seen") or {})
    if key in kept: return kept[key]
    if int(p.get("cover_looks") or 0) >= LOOKS_MOST: return None      # nobody could look, as when the money has no room
    p["cover_looks"] = int(p.get("cover_looks") or 0) + 1; CF._keep(p)
    still = look(p, film, parts, seconds)
    if still is not None: kept[key] = still; p["cover_seen"] = kept; CF._keep(p)
    return still


# ------------------------------------------------------------------ the step
def _others(all_, z, bad):
    """The other paintings shot z may borrow, best first: another view of its scene, then the scene before it in the same place, then a later one there; last, any clean shot."""
    free = [x for k, x in enumerate(all_) if k not in bad]
    same = [x for x in free if x["scene"] == z["scene"]]
    before = [x for x in reversed(free) if x["scene"] < z["scene"] and x["place"] and x["place"] == z["place"]]
    after = [x for x in free if x["scene"] > z["scene"] and x["place"] and x["place"] == z["place"]]
    anywhere = [] if z["danger"] else sorted(free, key=lambda x: abs(x["a"] - z["a"]))
    return same + before + after + anywhere


def cover(p, script, v, wd, ev, looked=True):
    """The faults of a no are covered in wd/film.mp4. The list of the covered stretches, [] = nothing of it can or needs to be covered and the film goes on; None = held as before."""
    from whatifs import comicfilm as CF, ownfilm as OF
    film = os.path.join(wd, "film.mp4")
    if not on() or not os.path.isfile(film): return None
    held, timed, noted = sort(faults_of(ev))
    if held: log(f"comic film {p['id']}: not covered, held: {scrub(held)[:160]}", "WARN", p["id"], public=f"comic film {p['id']}: a fault that cannot be covered"); return None
    loud = any("loudness:" in f for f in noted); noted = _levelled(film, noted)
    if timed and script.get("drawer") == "kit3d":      # a 3D shot is never laid over with a 2D crop of its own frame for a small thing: its mends in 3D came before this
        small = [f for _t, f in timed if not _kit_covers(f)]; timed = [(t, f) for t, f in timed if _kit_covers(f)]; noted += small
    if not timed:
        if loud: _keep(p, wd, [])
        _lesson(p, [], noted); return []
    without = OF._files(p)      # a model file of the drawing is missing: the film waits for it
    os.makedirs(os.path.join(wd, DIR), exist_ok=True); base = os.path.join(wd, DIR, BASE); shutil.copyfile(film, base)
    try:
        all_ = shots(script, v); todo = stretches(all_, timed); bad = {z["k"] for z in todo}
        from whatifs import paintfilm as PF
        if PF.is_painted(script): PF.fetch_fields(script, wd, p)
        def one(z, src, n, tag):
            pic = painting(script, wd, base, src); crop = another_view(pic, os.path.join(wd, DIR, f"{tag}{z['k']}.png"), n, _eye(script, wd, src), fault=" ".join(z["said"]))
            return {"k": z["k"], "a": z["a"], "b": z["b"], "said": z["said"], "danger": z["danger"], "clip": draw(p, wd, crop, z["b"] - z["a"], f"{tag}{z['k']}", without=without)}
        parts, left = [], []
        if not looked: left = list(todo)      # the door's no: nothing is looked at again, another painting at once
        for z in todo if looked else []:      # a. the same painting, in a view that leaves the fault out
            try: parts.append(one(z, z, 0, "a"))
            except Exception as e: log(f"a shot of {p['id']} has no other view of its own ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); left.append(z)
        if parts:
            compose(base, film, parts)
            still = _looked(p, film, parts, v["seconds"])
            if still is None:      # nobody could look: a dangerous thing is not taken for covered; the rest gets another painting
                if any(z["danger"] for z in parts): shutil.copyfile(base, film); return None
                still = list(range(len(parts)))
            left += [next(z for z in todo if z["k"] == parts[i]["k"]) for i in still]
        for z in left:      # b. another painting, for that stretch only, with no further look
            got = None
            for n, src in enumerate(_others(all_, z, bad), 1):
                try: got = one(z, src, n, "b"); break
                except Exception as e: log(f"a painting of {p['id']} could not be borrowed ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
            if not got:
                if z["danger"]: shutil.copyfile(base, film); return None
                continue      # no painting at all besides the faulty ones: the view of step a stays
            parts = [x for x in parts if x["k"] != z["k"]] + [got]
        parts.sort(key=lambda x: x["a"])
        if parts: compose(base, film, parts)
        else: shutil.copyfile(base, film)
        for _try in range(2):      # the free checks on the very file: a cover that is itself black or stands still is taken off again
            now_ = file_faults(film, _rec(wd), v["seconds"]); wrong = {id(x) for x in parts for t, _f in now_ if t is not None and x["a"] - NEAR_S <= t < x["b"] + NEAR_S}
            if any(t is None and f.startswith("not whole") for t, f in now_) or any(x["danger"] for x in parts if id(x) in wrong): shutil.copyfile(base, film); return None
            if any("loudness:" in f for _t, f in now_): _levelled(film, [f for _t, f in now_])
            if not wrong: break
            noted = noted + [f"its cover was no better: {f}" for x in parts if id(x) in wrong for f in x["said"]]; parts = [x for x in parts if id(x) not in wrong]
            if parts: compose(base, film, parts)
            else: shutil.copyfile(base, film)
    except CF.Waits: raise
    except Exception as e:
        shutil.copyfile(base, film); log(f"comic film {p['id']}: it could not be covered ({type(e).__name__}: {scrub(e)[:160]})", "WARN", p["id"]); return None
    _keep(p, wd, parts); _lesson(p, parts, noted); return parts


def _keep(p, wd, parts):
    from whatifs import comicfilm as CF, release as REL, setfilm as SF
    rel = [{"a": round(z["a"], 4), "b": round(z["b"], 4), "clip": os.path.relpath(z["clip"], wd).replace(os.sep, "/")} for z in parts]
    p["covered"] = p.get("covered", []) + rel; p["covered_sha"] = REL.sha(os.path.join(wd, "film.mp4")); CF._keep(p)
    if p["covered"]: SF._store(p, "covered", wd, [z["clip"] for z in p["covered"]])
    note = dict((CF._notes(p).get("film") or {}), of=CF._of(p))
    SF._store(p, "film", wd, [n for n in ("film.mp4", "comic.json") if os.path.isfile(os.path.join(wd, n))], note)


def again(p, wd):
    """A film that a later step joined anew gets its cover laid on again."""
    from whatifs import comicfilm as CF, release as REL
    film = os.path.join(wd, "film.mp4")
    if not p.get("covered") or not os.path.isfile(film) or REL.sha(film) == p.get("covered_sha"): return
    parts = [dict(z, clip=os.path.join(wd, z["clip"])) for z in p["covered"]]
    if any(not os.path.isfile(z["clip"]) for z in parts): raise CF.Waits("the clips that cover its bad seconds did not come down: the next job fetches them")
    compose(film, film, parts); p["covered_sha"] = REL.sha(film); CF._keep(p)


# ------------------------------------------------------------------ the Short: its lines louder once, its picture drawn once more
LOUDER_DB, PIECE_S = 6.0, 2.5          # so much louder an unheard line is said; so long a piece of a Short that is drawn anew
SHORT_WRONG = re.compile(r"fade to dark|nothing moves|standing pictures|not upright")      # what a new drawing mends (storyrun.seen, scenecut._finish)


def louder(mix, voices, said, lost):
    """The mix once more, with no new voice: the unheard lines louder and the bed under them lower (as comicfilm.sound does)."""
    import numpy as np, soundfile as sf
    from whatifs import voiceheard as VH
    x, r = sf.read(mix, dtype="float64", always_2d=True); v = VH._voice_array(voices, r); v = np.pad(v, (0, max(0, len(x) - len(v))))[:len(x)]
    a = VH._voice_gain(x.mean(1), v, VH.spans_of(said), r); gain = a * (10 ** (LOUDER_DB / 20) - 1) if a > 0 else 1.0      # where the voice is not in the mix at all, it is laid in
    for u in said:
        if u["line"] in lost: i, j = int(u["start"] * r), int(u["end"] * r) + 1; x[i:j] += gain * v[i:j, None]
    sf.write(mix, x / max(1.0, float(np.abs(x).max()) / .98), r, subtype=sf.info(mix).subtype)
    VH.duck_file(mix, voices, said, extra_db={ln: VH.LISTEN_DOWN_DB for ln in lost})


def _light(path):
    """[(second, mean brightness)] of a film."""
    import cv2
    c = cv2.VideoCapture(path); rate = c.get(cv2.CAP_PROP_FPS) or 24; out = []
    while True:
        ok, f = c.read()
        if not ok: break
        out.append((len(out) / rate, float(f.mean())))
    c.release(); return out


def redraw(p, wd, silent, total, wrong):
    """The Short's silent picture drawn once more by our own movement: its dark end from its last light picture on; one that does not move or is not upright as a whole. The new file, else the old."""
    from whatifs import ownmove as OM
    try:
        without = OM.missing(); d = os.path.join(wd, DIR); os.makedirs(d, exist_ok=True)
        if "fade to dark" in wrong and not re.search("nothing moves|standing pictures|not upright", wrong):
            light = _light(silent); usual = sorted(b for _t, b in light)[len(light) // 2]; last = max((t for t, b in light if b >= usual * .6), default=0.0)
            start = max(0.0, min(total - 1.5, last - .3)); cuts = [(start, total, start)]
        else:
            n = max(1, int(total / PIECE_S + .999)); cuts = [(total * k / n, total * (k + 1) / n, total * (k + .5) / n) for k in range(n)]
        parts = []
        for k, (a, b, t) in enumerate(cuts):
            pic = _frame(silent, min(t, total - .1), os.path.join(d, f"short{k}.png"))
            if "not upright" in wrong: pic = another_view(pic, os.path.join(d, f"up{k}.png"), k, tall=True)
            parts.append((a, b, draw(p, wd, pic, b - a, f"short{k}", tall=True, without=without)))
        keep = [(0, 0.0, cuts[0][0])] if cuts[0][0] > 0 else []      # (input, from, to): the picture that stays, then what was drawn anew
        takes = keep + [(k, 0.0, b - a) for k, (a, b, _c) in enumerate(parts, 1)]
        graph = "".join(f"[{k}:v]{TC.lead(parts[k - 1][2] if k else silent)},trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS,scale={OM.H}:{OM.W},setsar=1,fps={OM.FPS},format=yuv420p[v{n}];" for n, (k, a, b) in enumerate(takes)) + "".join(f"[v{n}]" for n in range(len(takes)))
        out = os.path.join(wd, "silent_again.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, *[x for _a, _b, c in parts for x in ("-i", c)], "-filter_complex", graph + f"concat=n={len(takes)}:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", *TC.TAGS, "-preset", "medium", "-crf", "18", out], check=True, timeout=1200)
        os.replace(out, silent)
    except Exception as e:
        log(f"Short {p.get('id')}: it was not drawn once more ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p.get("id"))
    return silent


def _lesson(p, parts, noted):
    said = [f"covered, not shown, from {z['a']:.1f} to {z['b']:.1f} s: {'; '.join(z['said'])[:200]}" for z in parts] + [f"noted, no picture covers it, not held: {f[:200]}" for f in noted]
    if not said: return
    log(f"comic film {p['id']}: {len(parts)} stretches covered, {len(noted)} notes", "INFO", p["id"])
    try:
        from whatifs import publicdoor as DOOR
        DOOR._put(p["id"], ROW, DOOR.COVERED if parts else "noted", {"faults": [str(f)[:160] for f in [x for z in parts for x in z["said"]] + noted][:10]})
    except Exception as e: log(f"the film's row of what was covered was not written ({type(e).__name__})", "WARN", p["id"])
    try: store().append("Lessons", [{"ts": iso(), "lesson": scrub("; ".join(said))[:400], "evidence": str(p["id"])[:80], "applies_to": "drawer"}])
    except Exception as e: log(f"the lesson of the cover was not written ({type(e).__name__})", "WARN", p["id"])


# ------------------------------------------------------------------ the week: what is covered most is what the making must do better
ROW = "covered_why"      # on tab Feature_Ledger: one row a cover, its faults in its evidence
KINDS = (("a hand or an arm", r"\b(?:hand|arm|finger)s?\b"), ("a face or a head", r"\b(?:face|eye|mouth|head)s?\b"), ("a leg or a body", r"\b(?:leg|foot|feet|body|bodies|limb)s?\b"), ("the loudness", r"loudness:"), ("a picture that stands still", r"\bstill\b|frozen|freez|stands? still"),
         ("a black or empty picture", r"\bblack\b|\bempty\b|\bbars:"), ("writing in the picture", r"\b(?:letter|writing|word|text|sign)s?\b"), ("the film's length", r"length:"))


def kind_of(fault):
    return next((name for name, x in KINDS if re.search(x, fault, re.I)), "something else")


def week_line(now):
    """The weekly card's one line, "" = nothing was covered: how many long films went out with a stretch covered or a fault noted in these seven days, and what it was most often."""
    import collections, datetime as dt
    from whatifs import publicdoor as DOOR
    from whatifs.core import parse_iso
    films = {}
    for r in store().rows("Feature_Ledger"):
        if r.get("stage") == DOOR.STAGE and r.get("feature") == ROW and (t := parse_iso(r.get("ts"))) and dt.timedelta(0) <= now - t < dt.timedelta(days=7):
            films.setdefault(str(r.get("episode_id")), set()).update(kind_of(str(f)) for f in DOOR._ev(r).get("faults") or [])
    if not films: return ""
    name, n = collections.Counter(k for x in films.values() for k in sorted(x)).most_common(1)[0]
    return f"{len(films)} long film{'s' if len(films) != 1 else ''} had a small fault covered or noted this week, most often {name} ({n} of {len(films)})."
