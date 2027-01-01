"""THE BESIDE HIT (28 Dec 2026): one known long hit beside our opening and our highest moment, one blind look a film, what it holds less goes into the film's one mend round; and our covers, titles and Shorts on one board among real ones of their kind. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, math, os, re, statistics

from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, scrub, store
from whatifs import direction as DIR
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

OPEN_S, PEAK_S, HIT_PEAK_S = 40, 8, 8
MAX_TOKENS, THINK = 500, 0
ROLE = "gem_flash"
SYSTEM = ("You are shown the opening and the highest moment of two films by two makers you do not know, FILM A and FILM B, and you compare them only in their TECHNIQUE: size on screen, contrast, speed of change, who acts, face, sound. "
          "You take nobody's side; two equal films are even. Never write a name, a place, a line or a title out of either film. Answer ONLY with JSON.")
LOSES = ("size on screen", "contrast", "speed of change", "who acts", "face", "sound")
QUESTION = ("Of each film you have its first %d seconds and, after them, the seconds of its highest moment. Write every second as it runs in that piece of film, from 0. "
            "start: which film's first seconds would hold a stranger better, A, B or even? Of the WEAKER one: from which second to which is it weakest (where nothing happens, where one picture stands), in what does it lose, "
            "and what should be seen there instead, out of its own story, in at most ten words? highest: the same for the two highest moments. "
            "first_frame: look at the very first picture of each film ALONE, for one second, as somebody who knows nothing. strange = true where you ask yourself a question; false where you ask none (one figure standing or talking, a place, a title), and then better_s = the second inside its first 15 whose picture should stand there. "
            'Answer ONLY as JSON: {"start": {"better": "A, B or even", "weak_from": <second or null>, "weak_to": <second or null>, "loses_in": "<%s>", "instead": "<at most ten words>"}, "highest": {the same five}, '
            '"first_frame": {"A": {"strange": <true or false>, "better_s": <second or null>}, "B": {the same two}}}') % (OPEN_S, "|".join(LOSES))
LINE = "beside_hit"
_STOP = frozenset("a an the and or of to in on at for from by with is are was were be as it its this that what if your you my our his her their new why how when where who "
                  "will can could would should not no yes one two many most more less long short film video".split())


def on():
    """The switch BESIDE_HIT_ON: TRUE = once a finished long film its opening and its highest moment stand beside a real hit of its own kind. He sees the hit; the one viewer knows only ours, so neither repeats the other."""
    return S("BESIDE_HIT_ON", bool)


def done(p):
    e = (p or {}).get("eye") or {}; return "beside" in e or bool(e.get("done"))      # once a film, and only before its one mend round


def inr():
    """The most one beside-hit look can cost: the seconds of both films that are looked at, the words, the whole answer, at the Flashes' dearest price."""
    from whatifs import models as M
    i, o = M._flash_cells(); tok = (2 * OPEN_S + PEAK_S + HIT_PEAK_S) * S("STRANGER_VIDEO_TOK_S", float) + (len(SYSTEM) + len(QUESTION)) // 3 + 400 + DIR.tokens()
    return round((tok * float(i) + MAX_TOKENS * float(o)) / 1e6 * S("USD_INR", float), 2)


def still_inr(p):
    """What the look may still take out of this film's money."""
    from whatifs import eyemend as EYE
    return 0.0 if not on() or not EYE.on() or done(p) else inr()


def _num(v):
    try: return float(v or 0)
    except (TypeError, ValueError): return 0.0


def _when(v):
    raw = str(v or "").strip()
    if not raw: return ""
    if parse_iso(raw): return raw
    if len(raw) >= 10: return raw[:10] + "T00:00:00Z"
    return raw


def _age(published, now):
    t = parse_iso(_when(published))
    return (now - t).total_seconds() / 86400.0 if t else None


def _title(t): return " ".join(str(t or "").split())[:200]


def _url(vid): return f"https://www.youtube.com/watch?v={vid}"


def proper_names(title):
    """The proper names of a title (capitalised words not a common starter; a first word only when it is a name or possessive)."""
    out = set()
    words = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", str(title or ""))
    for i, w in enumerate(words):
        low = w.lower().strip("'-")
        if not low or low in _STOP or len(low) < 3:
            continue
        if w[0].isupper() and (i > 0 or w.lower().endswith(("'s", "'")) or (len(words) > 1 and words[1][:1].isupper() and words[0].lower() not in _STOP)):
            out.add(w)
            base = re.sub(r"['\u2019]s?$", "", w)
            if base: out.add(base)
    return out


def _echoes(text, title, run=3):
    a = re.findall(r"[a-z0-9']+", str(text or "").lower())
    b = re.findall(r"[a-z0-9']+", str(title or "").lower())
    if len(b) < run: return False
    joined = " " + " ".join(b) + " "
    return any(" " + " ".join(a[k:k + run]) + " " in joined for k in range(max(0, len(a) - run + 1)))


def _clean(text, h):
    """One answer line kept only when it takes nothing of the hit (no proper name, title echo, id or address)."""
    s = " ".join(str(text or "").split()).strip().strip("\"'")[:240]
    if not s: return ""
    low = s.lower()
    if "http" in low or "www." in low or "youtube" in low: return ""
    vid = str((h or {}).get("video_id") or "").lower()
    if vid and vid in low: return ""
    title = str((h or {}).get("title") or "")
    if title and _echoes(s, title): return ""
    for name in proper_names(title) | proper_names((h or {}).get("channel") or ""):
        if name and re.search(r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?![a-z0-9])", low):
            return ""
    return s


# ------------------------------------------------------------------ the hit: known rows only, judged inside its own channel
def _candidates(now):
    out = []
    watch = safe_rows("Small_Watch")
    short_ids = {str(r.get("video_id") or "") for r in watch if 0 < _num(r.get("length_s")) <= 180}
    for r in watch:
        vid = str(r.get("video_id") or "").strip()
        if not vid or r.get("purged"): continue
        pub = r.get("published") or r.get("ts")
        out.append({"video_id": vid, "title": _title(r.get("title")), "channel": str(r.get("channel") or ""),
                    "channel_id": str(r.get("channel_id") or ""), "views": _num(r.get("views")), "published": _when(pub),
                    "length_s": int(_num(r.get("length_s"))), "usual": _num(r.get("usual")), "multiple": _num(r.get("multiple")),
                    "source": "smallwatch", "at": str(r.get("ts") or pub or "")})
    for r in safe_rows("Demand_Signals"):
        vid = str(r.get("video_id") or "").strip()
        if not vid or vid in short_ids: continue
        pub = r.get("published") or r.get("ts")
        out.append({"video_id": vid, "title": _title(r.get("title")), "channel": str(r.get("channel") or ""),
                    "channel_id": "", "views": _num(r.get("views")), "published": _when(pub), "length_s": 0,
                    "usual": _num(r.get("channel_median")), "multiple": _num(r.get("multiple")),
                    "source": "demand", "at": str(r.get("ts") or pub or "")})
    for r in safe_rows("Outlier_Lab"):
        vid = str(r.get("video_id") or "").strip()
        shape = str(r.get("shape") or "")
        if not vid or not ('"long"' in shape or str(r.get("status") or "") == "hit_teach"): continue
        out.append({"video_id": vid, "title": _title(r.get("title")), "channel": str(r.get("channel") or ""), "channel_id": str(r.get("channel_id") or ""),
                    "views": _num(r.get("views")), "published": _when(r.get("published") or r.get("ts")), "length_s": int(_num(r.get("length_s"))),
                    "usual": _num(r.get("usual") or r.get("channel_median")), "multiple": _num(r.get("multiple")),
                    "source": "outlier_lab", "at": str(r.get("ts") or "")})
    for r in safe_rows("Stories"):
        if str(r.get("kind") or "") != "comicwish": continue
        try: d = json.loads(str(r.get("json") or "{}"))
        except (TypeError, ValueError): d = {}
        vid = str((d or {}).get("hit") or (d or {}).get("video_id") or "").strip() if isinstance(d, dict) else ""
        if not vid: continue
        out.append({"video_id": vid, "title": _title((d or {}).get("title") or r.get("title") or ""), "channel": "", "channel_id": "",
                    "views": _num((d or {}).get("views")), "published": _when((d or {}).get("at") or r.get("ts")), "length_s": 0,
                    "usual": 0.0, "multiple": 0.0, "source": "comicwish", "at": str((d or {}).get("at") or r.get("ts") or "")})
    merged = {}
    for c in out:
        old = merged.get(c["video_id"])
        if old is None:
            merged[c["video_id"]] = dict(c)
            continue
        for k in ("title", "channel", "channel_id", "published", "length_s"):
            if not old.get(k) and c.get(k): old[k] = c[k]
        if c.get("views", 0) > old.get("views", 0): old["views"] = c["views"]
        if c.get("usual", 0) > old.get("usual", 0): old["usual"] = c["usual"]
        if c.get("multiple", 0) > old.get("multiple", 0): old["multiple"] = c["multiple"]
        if c.get("at", "") > old.get("at", ""): old["at"] = c["at"]
    return list(merged.values())


def _ranked(cands, now):
    """The long hits among these films, best first: how far above its own channel's usual, then the fresher, then the more watched."""
    from whatifs import smallwatch as SW
    groups = {}
    for c in cands:
        key = str(c.get("channel_id") or c.get("channel") or "").strip().lstrip("@").lower()
        groups.setdefault(key, []).append(c)
    ranked = []
    for key, rows in groups.items():
        if key:
            longs = [r for r in rows if not r.get("length_s") or r["length_s"] > 180]
            probe = [{"video_id": r["video_id"], "title": r.get("title") or "", "length_s": r.get("length_s") or 999,
                      "views": r.get("views") or 0, "published": r.get("published") or ""} for r in longs]
            hits = {str(h.get("video_id")) for h in SW.long_hits(probe, now)} if len(probe) >= SW.LONG_FEW else set()
            if (longs and len(probe) < SW.LONG_FEW and all(r.get("source") == "smallwatch" for r in rows)
                    and not any(_num(r.get("usual")) or _num(r.get("multiple")) for r in longs)):
                continue
            med = 0.0
            if len(longs) >= 2:
                vals = [r.get("usual") or 0.0 for r in longs if r.get("usual")]
                med = vals[0] if vals else statistics.median(_num(r.get("views")) for r in longs)
            for r in longs:
                pub = r.get("published")
                age = _age(pub, now)
                if pub and (age is None or age < 0 or age > SW.LONG_DAYS): continue
                if r.get("length_s") and 0 < r["length_s"] <= 180: continue
                views = _num(r.get("views"))
                if views < SW.LONG_VIEWS: continue
                known_med = _num(r.get("usual")) or med
                m = _num(r.get("multiple")) or ((views / known_med) if known_med > 0 else 0.0)
                if r.get("video_id") in hits:
                    ratio = max(1.0, m or SW.LONG_TIMES)
                elif len(probe) >= SW.LONG_FEW:
                    continue
                elif m and m < SW.LONG_TIMES:
                    continue
                else:
                    ratio = max(1.0, m or (views / max(1.0, SW.LONG_VIEWS)))
                ranked.append((ratio, -(age if age is not None else 1e6), views, r))
        else:
            for r in rows:
                pub = r.get("published")
                age = _age(pub, now)
                if pub and (age is None or age < 0 or age > SW.LONG_DAYS): continue
                views = _num(r.get("views"))
                if views and views < SW.LONG_VIEWS: continue
                ranked.append((1.0, -(age if age is not None else 1e6), views, r))
    ranked.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [dict(x[3], link=_url(x[3]["video_id"]), age_d=round(-x[1], 1)) for x in ranked]


# the words of a title that say which of our kinds (crafts/KINDS.md) a film of others is of: read, never asked
KIND_RX = {k: re.compile(r"\b(?:" + rx + r")", re.I) for k, rx in {
    "POWER": r"powers?\b|superpower|strongest|overpowered|invincible|unstoppable|immortal|villain|superhero|fights?\b|god\b|gods\b",
    "WISH": r"what if you|what if everyone|what if we|wish|if you could|you could|for a day\b|free forever",
    "DANGER": r"surviv|deadl|dying|trapped|stranded|last (?:man|person|human)|storm|shark|sinking|plane crash|disaster|apocalypse|zombie",
    "LOVE": r"love|girlfriend|boyfriend|wife|husband|bride|marr(?:y|ied)|kiss|crush\b|romance|heart ?break",
    "MYSTERY": r"myster|secret|vanish|disappear|unsolved|nobody knows|no one knows|hidden|lost (?:city|island)|unexplained",
    "NATURE": r"animals?\b|wolf|wolves|lion|tiger|bear\b|whale|ocean|forest|jungle|creature|dinosaur|insect|volcano",
    "ESCAPE": r"escap|prison|heist|rob(?:bed|bing|bery)|steal|stole|break(?:ing)? out|vault|maze",
    "DETECTIVE": r"detective|murder|killer|crime|clue|the case\b|solved|spy\b|spies|poison",
    "TIME": r"time travel|time machine|time loop|back in time|years? (?:ago|in the past|into the)|in the past|future|ancient|century|medieval",
    "MIND": r"mind\b|minds\b|brain|hypno|manipulat|psycholog|memory|memories|read(?:ing)? thoughts|dreams?\b|lies?\b",
    "THRONE": r"king\b|kings\b|queen|emperor|empire|throne|dictator|president|kingdom|ruled?\b|conquer|army\b",
    "RISE": r"rich(?:est)?\b|millionaire|billionaire|million dollars|poor\b|homeless|broke\b|from nothing|from zero|\$\d",
    "UNCANNY": r"horror|scary|scariest|ghost|haunted|creep|demon|nightmare|cursed|at 3 ?am|backrooms|paranormal"}.items()}


def of_kind(title, kind):
    """Does this title speak of a film of this kind? No kind known = no."""
    rx = KIND_RX.get(str(kind or "").upper()); return bool(rx and rx.search(str(title or "")))


def own_kind_first(rows, kind):
    """The same rows, those whose title is of the film's own kind before all others; nothing is left out."""
    return [r for r in rows if of_kind(r.get("title"), kind)] + [r for r in rows if not of_kind(r.get("title"), kind)]


def hit(now=None, kind="", source=""):
    """The one known long hit a film is held beside: the hit its own idea came from, else the best one of its own kind, else the best known one (its own channel's usual, never raw views across channels). Never one of ours."""
    now = now or now_utc(); ours = {str(r.get("yt_id") or "") for r in safe_rows("Specials")} - {""}
    cands = [c for c in _candidates(now) if c["video_id"] not in ours]
    if source and (own := next((c for c in cands if c["video_id"] == str(source) and not 0 < c.get("length_s", 0) <= 180), None)): return dict(own, link=_url(own["video_id"]), same="source")
    known = [c for c in cands if c.get("channel_id") or c.get("channel")]
    rows = (_ranked(known, now) if known else []) or _ranked(cands, now)
    best = next(iter(own_kind_first(rows, kind)), None)
    return best and dict(best, same="kind" if of_kind(best.get("title"), kind) else "")


# ------------------------------------------------------------------ the small file, the one look, its answer
def _clip(film, parts, out):
    """The small copy the look gets (the viewer's own small-copy road); the film itself when a test has only a stand-in file."""
    try:
        from whatifs import setjudge as SJ
        return SJ.copy_of(parts, out)
    except Exception:
        if os.path.isfile(str(film)): return str(film)
        raise


def _too_large(path):
    return os.path.getsize(path) + 4000 > 20 * 1024 * 1024 * 3 // 4      # sent inline: the request stays under 20 MB


def _smaller(clip, out):
    """The small copy made smaller once more: 360 lines high at 300 kbit/s."""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-vf", TC.lead(str(clip)) + "," + "scale=-2:360", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-b:v", "300k", "-maxrate", "300k", "-bufsize", "600k", "-c:a", "aac", "-b:a", "32k", str(out)], check=True, timeout=600, capture_output=True)
    return str(out)


def _peak(script, v):
    vals = (script or {}).get("viewer_strongest") or []
    for x in vals if isinstance(vals, (list, tuple)) else [vals]:
        if isinstance(x, bool): continue
        try: return max(0.0, float(x))
        except (TypeError, ValueError): continue
    total = float((v or {}).get("seconds") or 0.0)
    try:
        from whatifs import paintfilm as PF
        got = PF.strongest(script or {}, v)
        if PF.is_painted(script) and isinstance(got, int):
            times = PF.shot_times(script, v)
            if 0 <= got < len(times):
                start, end = times[got]
                return (start + end) / 2
        if isinstance(got, dict):
            for k in ("seconds", "strongest", "at"):
                if got.get(k) is not None: return max(0.0, float(got[k]))
        if isinstance(got, (list, tuple)) and got: return max(0.0, float(got[0]))
        if isinstance(got, (int, float)) and not isinstance(got, bool):
            times = PF.shot_times(script or {}, v)
            if 0 <= int(got) < len(times): return max(0.0, (float(times[int(got)][0]) + float(times[int(got)][1])) / 2.0)
            lines = (script or {}).get("lines") or []
            if 0 <= int(got) < len(lines):
                lt = PF.line_times(script or {}, v)
                if int(got) < len(lt): return max(0.0, float(lt[int(got)][0]))
    except Exception: pass
    try:
        from whatifs import paintfilm as PF
        lines = (script or {}).get("lines") or []
        marks = []
        for i, l in enumerate(lines):
            if isinstance(l, dict) and (l.get("peak") or l.get("climax") or l.get("moment")):
                marks.append(i)
        if marks:
            lt = PF.line_times(script or {}, v)
            if lt: return max(0.0, float(lt[min(marks)][0]))
        hits = ((script or {}).get("sounds") or {}).get("hits") or (script or {}).get("hits") or []
        best = []
        for h in hits:
            if isinstance(h, dict):
                t = next((h.get(k) for k in ("t", "at", "t0", "s", "second") if h.get(k) is not None), None)
                n = next((h.get(k) for k in ("peak", "level", "loud", "amp", "strength") if h.get(k) is not None), 1.0)
                if t is not None: best.append((float(n or 1.0), float(t)))
        if best: return max(0.0, max(best)[1])
    except Exception: pass
    return min(OPEN_S, total)


def _our_parts(film, peak, seconds):
    total = max(0.0, float(seconds or 0.0))
    end = min(OPEN_S, total) if total else OPEN_S
    parts = [(str(film), 0.0, end)]
    if peak and peak > 0.0:
        a, b = max(0.0, peak - PEAK_S / 2.0), peak + PEAK_S / 2.0
        if total: b = min(total, b)
        if b > a and not (a <= end and b <= end): parts.append((str(film), a, b))
    return parts


def _film_s(t, our):
    """A second of our small piece as a second of the film: after the opening comes the piece of the highest moment."""
    for _f, a, b in our:
        if t <= b - a + 1e-6: return a + t
        t -= b - a
    return our[-1][2]


def _second(v):
    if isinstance(v, bool): return None
    try: t = float(v)
    except (TypeError, ValueError): return None
    return t if t >= 0 and math.isfinite(t) else None


WEAKER, ASKS_NOTHING = "holds less than a film of its kind that won, it loses in", "asks nothing as the first picture"


def read(ans, mine, our, h):
    """The answer in our film's own seconds: {"start": "ours"|"hit"|"even", "highest": ..., "faults": [{second, until, in, instead, part}], "first": better second or None}; None = it cannot be read."""
    if not isinstance(ans, dict): return None
    opening = our[0][2] - our[0][1]; whole = sum(b - a for _f, a, b in our); got = {"faults": [], "first": None}
    for part in ("start", "highest"):
        x = ans.get(part); better = str((x or {}).get("better") or "").strip().strip(".").upper() if isinstance(x, dict) else ""
        if better not in ("A", "B", "EVEN"): return None
        got[part] = "even" if better == "EVEN" else "ours" if better == mine else "hit"
        if got[part] != "hit": continue
        lo, hi = (0.0, opening) if part == "start" or len(our) == 1 else (opening, whole)
        t = _second(x.get("weak_from")); u = _second(x.get("weak_to"))
        if t is None: continue      # it loses, and nobody can say where: written down, nothing to mend
        if part == "highest" and t < lo: t, u = t + lo, None if u is None else u + lo      # he counted that piece from its own 0
        t = min(max(t, lo), hi); u = min(max(t, hi if u is None else u), hi, t + 8.0)
        words = str(x.get("loses_in") or "").lower(); lost = next((w for w in LOSES if w in words), "")
        got["faults"].append({"second": round(_film_s(t, our), 1), "until": round(_film_s(u, our), 1), "in": lost, "instead": _clean(x.get("instead"), h)[:80], "part": part})
    f = ans.get("first_frame"); f = f.get(mine) if isinstance(f, dict) else None
    if isinstance(f, dict) and (f.get("strange") is False or str(f.get("strange")).strip().lower() == "false") and (s := _second(f.get("better_s"))) is not None and 0 < s <= min(15.0, opening): got["first"] = round(s, 1)
    return got


def _scene_at(script, v, t):
    """What the painter knows a second by: the number of its scene on a flowing film, else the second."""
    from whatifs import eyemend as EYE, paintfilm as PF
    if EYE._flows(script):
        for (a, b), shot in zip(PF.shot_times(script, v), script["painted"].get("shots") or []):
            if a <= t < b and shot.get("n") is not None: return f"in scene {shot['n']}"
    return f"at second {t:g}"


def faults(seen, where=lambda t: f"at second {t:g}"):
    """What the one mend round takes up of it, as eyemend reads a moment: the first picture, the weak seconds of the opening, those of the highest moment. What loses in sound alone is no picture's fault: it is written down."""
    out = []
    if seen.get("first"): out.append({"second": 0.0, "kind": "picture", "wrong": ASKS_NOTHING, "instead": f"begin with what is now seen {where(seen['first'])}"})
    for f in seen.get("faults") or []:
        if f["in"] == "sound": continue
        out.append({"second": round((f["second"] + f["until"]) / 2, 1), "kind": "picture", "wrong": f"{WEAKER} {f['in'] or 'everything'}", "instead": f["instead"]})
    return out


def with_others(others, mine):
    """One list for the one mend round: what is grave, where he leaves and what decides his no come first, then the hit's findings, then his smaller moments."""
    from whatifs import eyemend as EYE
    first = [m for m in others if EYE.grave([m]) or m.get("wrong") in (EYE.LEAVES, EYE.NO_SECOND)]
    near = lambda m: any(m["kind"] == x["kind"] == "picture" and abs(m["second"] - x["second"]) < 1.0 for x in first)
    return first + [m for m in mine if not near(m)] + [m for m in others if m not in first]


def places(fid):
    """Which of the two films ours is: A or B, another for each film, so that no place wins by itself."""
    return "AB"[int(hashlib.sha256(("place|" + str(fid)).encode()).hexdigest(), 16) % 2]


def compare(ours, h, mine="A", episode=None, ask=None, head="", other=None):
    """The one question: our small piece and the hit's, as FILM A and FILM B; nobody is told which is ours. other = a second small file in the hit's place (the proof's two equal copies)."""
    from whatifs import models as M
    n = int(_num((h or {}).get("length_s"))); tail = (max(0, n - HIT_PEAK_S), n) if n > OPEN_S + HIT_PEAK_S else None
    inline = lambda path: [{"inlineData": {"mimeType": "video/mp4", "data": M._b64(str(path))}}]
    span = lambda a, b: {"fileData": {"fileUri": h["link"]}, "videoMetadata": {"startOffset": f"{a}s", "endOffset": f"{b}s"}}
    theirs = inline(other) if other else [span(0, OPEN_S)] + ([span(*tail)] if tail else [])
    a, b = (inline(ours), theirs) if mine == "A" else (theirs, inline(ours))
    parts = [{"text": "FILM A:"}] + a + [{"text": "FILM B:"}] + b + [{"text": QUESTION}]
    video = ((h or {}).get("link") or "", OPEN_S, "low") + ((tail,) if tail else ())
    system = head or DIR.head(SYSTEM)
    raw = ask(system, QUESTION, parts, video, episode) if ask is not None else M._gemini(ROLE, system, QUESTION, MAX_TOKENS, 0.2, False, True, episode=episode, parts=parts, video=video, think=THINK)
    if not isinstance(raw, str): return raw
    try: return json.loads(raw)
    except (TypeError, ValueError):
        try: return M.parse_json(raw)
        except Exception: return None


def _lesson(p, script, h, words, now=None):
    fid = str((p or {}).get("id") or "")
    text = "BESIDE HIT: " + " ".join(str(w) for w in words if str(w).strip())
    try:
        store().append("Lessons", [{"ts": iso(now or now_utc()), "lesson": text[:400], "evidence": fid[:80], "applies_to": "writer"}])
    except Exception:
        pass


def _unjudged(p, why, level="INFO"):
    """No answer never counts as good: it stands on the film that nobody held it beside a hit."""
    log(f"beside hit: {why} - not judged beside a hit; the film goes on", level, (p or {}).get("id") or "")
    if isinstance(p, dict): p["unjudged"] = {**(p.get("unjudged") or {}), "beside a hit": why[:120]}
    return []


def look(p, script, v, wd, room=None, ask=None, film=None):
    """Once a finished long film, before its one mend round: its opening and its highest moment beside a real hit of its own kind, the two without names. Returns the faults that round takes up (eyemend._step), [] = none or not judged; never raises.
    room(rupees, what) = may it be paid, and it is booked."""
    if not on() or done(p): return []
    from whatifs import comicfilm as CF, tellkind as TK
    pid = p.get("id") or ""; eye = p.setdefault("eye", {"seen": {}})
    try:
        kind = TK.of(script.get("paper")) or TK.of(p) or ("WISH" if not TK.on() else "")
        h = hit(kind=kind, source=str((p.get("plan") or {}).get("hit") or p.get("hit") or ""))
        if not h: eye["beside"] = []; return _unjudged(p, "no long hit is known")
        film = str(film or os.path.join(str(wd), "film.mp4")); our = _our_parts(film, _peak(script, v), float((v or {}).get("seconds") or OPEN_S)); mine = places(pid); key = f"{pid}|beside|{h['video_id']}"
        ans = CF.look_kept(key) if pid else None      # a job that was killed after its look finds the answer
        if ans is None:
            if not os.path.isfile(film): return _unjudged(p, "the film's file is not there")
            clip = _clip(film, our, os.path.join(str(wd), "beside_hit.mp4"))
            if _too_large(clip): clip = _smaller(clip, os.path.join(str(wd), "beside_hit_small.mp4"))      # the small copy is measured, never the whole film
            if _too_large(clip): eye["beside"] = []; return _unjudged(p, "its small copy is too large to send", "WARN")
            if room is not None and not room(inr(), "the beside-hit look"): eye["beside"] = []; p.setdefault("left_out", []).append("beside-hit look"); return _unjudged(p, "no room in its money")
            eye["beside"] = []; CF._sent(p, "eye-beside")      # said before it is asked: a job killed in it never pays it twice
            ans = compare(clip, h, mine, pid, ask, head=DIR.head(TK.eyes(SYSTEM, "", script)))      # he who compares is the film's own viewer
            if pid and ans is not None: CF.keep_look(key, ans)
            CF._back_in(p)
        seen = read(ans, mine, our, h)
        if seen is None: eye["beside"] = []; return _unjudged(p, "no answer that can be read", "WARN")
        got = faults(seen, lambda t: _scene_at(script, v, t)); words = [f"{f['part']} {f['second']:g} to {f['until']:g} s: {f['in'] or 'it holds less'}" + (f"; instead: {f['instead']}" if f["instead"] else "") for f in seen["faults"]]
        if seen["first"]: words.insert(0, f"the first picture asks nothing; better the one at {seen['first']:g} s")
        script["beside_hit"] = {"link": h["link"], "same": h.get("same") or "", "start": seen["start"], "highest": seen["highest"], "words": words}
        eye["beside"] = got; (p.get("unjudged") or {}).pop("beside a hit", None); CF._keep(p)
        log(f"beside hit: {pid}: opening {seen['start']}, highest moment {seen['highest']} beside a hit of " + ("its own kind" if h.get("same") else "another kind") + ("; " + "; ".join(words) if words else ""), "INFO", pid)
        if words: _lesson(p, script, h, words)
        return got
    except Exception as x:
        if p.get("out") == "eye-beside": CF._back_in(p)
        eye.setdefault("beside", []); return _unjudged(p, f"its look was not finished ({scrub(x)[:80]})", "WARN")


# ------------------------------------------------------------------ the shelf (1 Jan 2027): our covers among real ones of their own kind, each with its title, as a phone shows them
SHELF_N, SHELF_LEAST, SHELF_FIRST = 6, 4, 3      # so many real covers beside ours, never fewer than four; he taps three
SHELF_TILE, SHELF_BAR, SHELF_GAP = (352, 198), 62, 12      # three tiles and the white between them are a phone's width (1080); number and title stand under the picture, never on it
TALL_TILE = (261, 464)      # a Short's: four beside each other
SHELF_SYSTEM = "You look at your phone and tap what you cannot leave alone. You say only what you see. Answer with JSON only."
SHELF_ASK = ("THE SHELF. This is your phone now: %d thumbnails, each with its number and its title under it. Some may be one video in different clothes: take each for itself. "
             "FIRST, before you study anything: which three do you tap first, the strongest pull first? "
             "THEN say of each of them what you see at this size: happens (what happens in it, one short phrase, or empty when you cannot tell), strong (who is strong or calm in it, or empty), shocked (who is shocked or afraid in it, or empty). "
             "Answer ONLY with this JSON: {\"tap\": [<number>, <number>, <number>], \"seen\": [{\"n\": 1, \"happens\": \"\", \"strong\": \"\", \"shocked\": \"\"}, ...]}, in number order.")
PICK_ASK = ("THE SHELF. This is your phone now: %d %s, each with its number%s under it. Numbers %s are ONE video in different clothes; the others are videos of other people. "
            "You will watch only one thing tonight. Tap first what pulls hardest of all, then say which of %s you would tap before its brothers. When you cannot tell them apart, say 0. "
            "Answer ONLY with this JSON: {\"tap\": [<number>, <number>, <number>], \"one\": <number or 0>, \"why\": \"<at most eight words>\"}.")
WAVE_FILMS, WAVE_CHANNELS, WAVE_D = 3, 3, 8      # a wave: so many films of so many channels on one wish, public in the last so many days


def shelf_on():
    """The switch SHELF_ON: TRUE = a finished long film's two covers are looked at on one board among real ones before the upload, then its titles under the one that won, and its title is searched once more on the day it goes up."""
    try: return bool(S("SHELF_ON", bool))
    except Exception: return False


WAVE_SAID = ""      # the day it was last said that the file is missing

def wave_rows(now=None):
    """The films of the wave board (whatifs/wave.py, rows(now)): [{video_id, title, channel, published, wish}]; [] while that file is missing or it gives nothing. The one door to it."""
    try:
        from whatifs import wave as WV
        return [r for r in WV.rows(now or now_utc()) or [] if isinstance(r, dict) and str(r.get("video_id") or "").strip()]
    except ImportError:
        global WAVE_SAID
        if (day := (now or now_utc()).date().isoformat()) != WAVE_SAID: WAVE_SAID = day; log("the wave board (whatifs/wave.py) is not there: covers are looked at beside other hits, and no old film is woken", "WARN")
        return []
    except Exception as x: log(f"the wave board was not read ({scrub(x)[:100]})", "WARN"); return []


def waves(now=None):
    """[(wish, its films)] of this week: WAVE_FILMS different films from WAVE_CHANNELS different channels on one wish."""
    now = now or now_utc(); by = {}
    for r in wave_rows(now):
        wish, age = " ".join(str(r.get("wish") or "").split()), _age(r.get("published"), now)
        if wish and age is not None and 0 <= age <= WAVE_D: by.setdefault(wish.lower(), (wish, {}))[1][str(r["video_id"])] = r
    return [(wish, list(got.values())) for wish, got in by.values()
            if len(got) >= WAVE_FILMS and len({str(r.get("channel_id") or r.get("channel") or r["video_id"]).strip().lower() for r in got.values()}) >= WAVE_CHANNELS]


def _shelf_rows(now=None, kind=""):
    """[(video id, title)] of the long films whose covers may stand beside ours, best first: the wave's freshest, then the freshest long hits on record; those of the film's own kind before all others. Never one of ours."""
    from whatifs import smallwatch as SW
    now = now or now_utc(); ours = {str(r.get("yt_id") or "") for r in safe_rows("Specials")} - {""}
    fresh = lambda rows: sorted(rows, key=lambda r: _when(r.get("published")), reverse=True)
    def long_hit(c):
        age = _age(c.get("published"), now)
        return c.get("length_s", 0) > 180 and _num(c.get("views")) >= SW.LONG_VIEWS and age is not None and 0 <= age <= SW.LONG_DAYS and not 0 < _num(c.get("multiple")) < SW.LONG_TIMES
    rows = own_kind_first(fresh(wave_rows(now)) + fresh([c for c in _candidates(now) if long_hit(c)]), kind)
    return [x for x in _once(rows) if x[0] not in ours]


def _once(rows):
    """[(video id, title)], each film at its first and best place."""
    out = {}
    for r in rows: out.setdefault(str(r["video_id"]), _title(r.get("title")))
    return list(out.items())


def _short_rows(now=None):
    """[(video id, title)] of other people's Shorts that stood out in their own channel, the strongest first."""
    now = now or now_utc(); rows = [r for r in safe_rows("Small_Watch") if str(r.get("video_id") or "") and not r.get("purged") and 0 < _num(r.get("length_s")) <= 180]
    rows = [r for r in rows if (age := _age(r.get("published") or r.get("ts"), now)) is not None and 0 <= age <= 90]
    return _once(sorted(rows, key=lambda r: (_num(r.get("multiple")), _num(r.get("views"))), reverse=True))


def _shelf_thumb(vid, tall=False):
    """One public thumbnail as a tile, looked at in memory and never kept; None = it could not be had. A Short's upright one, else the middle of its wide one."""
    import base64, io
    from PIL import Image
    from whatifs import core, marketeye as ME
    if core.FAKE: return None
    size = TALL_TILE if tall else SHELF_TILE
    for name in ("oar2", "hqdefault") if tall else ("mqdefault",):
        try:
            if not (got := ME._fetch(f"https://i.ytimg.com/vi/{vid}/{name}.jpg")): continue
            im = Image.open(io.BytesIO(base64.b64decode(got[1]))).convert("RGB"); w, h = im.size
            if tall and w > h: n = int(h * 9 / 16); im = im.crop(((w - n) // 2, 0, (w + n) // 2, h))
            return im.resize(size)
        except Exception: continue
    return None


def shelf_others(now=None, kind="", tall=False):
    """Up to SHELF_N (tile, title) of real films, or [] when not even SHELF_LEAST can be had: a shelf with empty places judges nothing."""
    out = []
    for vid, title in (_short_rows(now) if tall else _shelf_rows(now, kind))[:3 * SHELF_N]:
        if (tile := _shelf_thumb(vid, **({"tall": True} if tall else {}))) is not None: out.append((tile, title))
        if len(out) == SHELF_N: break
    return out if len(out) >= SHELF_LEAST else []


def _places(key, n, ours):
    """Where ours stand on a board of n, by this look's own key: a place is never the same by habit. [place of each of ours], from 0."""
    import random
    return random.Random(hashlib.sha256(("shelf|" + str(key)).encode()).hexdigest()).sample(range(n), ours)


def _shelf_board(covers, others, places, tall=False):
    """The board as a picture in memory: (mime, base64). covers and others: [(picture or its path, title)]."""
    import base64, io, textwrap
    from PIL import Image, ImageDraw, ImageFont
    size, across = (TALL_TILE, 4) if tall else (SHELF_TILE, 3); rest = iter(others); mine = dict(zip(places, covers))
    tiles = [mine[k] if k in mine else next(rest) for k in range(len(covers) + len(others))]; w, h = size[0] + SHELF_GAP, size[1] + SHELF_BAR
    board = Image.new("RGB", (across * w - SHELF_GAP, -(-len(tiles) // across) * h), (255, 255, 255)); dr = ImageDraw.Draw(board); font, small = ImageFont.load_default(size=24), ImageFont.load_default(size=18)
    for k, (tile, title) in enumerate(tiles):
        if not hasattr(tile, "resize"):
            with Image.open(tile) as im: tile = im.convert("RGB")
        x, y = k % across * w, k // across * h; board.paste(tile.resize(size), (x, y)); dr.text((x + 2, y + size[1] + 2), str(k + 1), fill=(0, 0, 0), font=font)
        plain = " ".join("".join(c for c in str(title or "") if 32 <= ord(c) < 127).split())
        for n, line in enumerate(textwrap.wrap(plain, int((size[0] - 40) / 9.5))[:2]): dr.text((x + 36, y + size[1] + 6 + 24 * n), line, fill=(20, 20, 20), font=small)
    buf = io.BytesIO(); board.save(buf, "JPEG", quality=88); return "image/jpeg", base64.b64encode(buf.getvalue()).decode()


def _taps(ans, n):
    """His three taps on a board of n, or None where they cannot be read."""
    if not isinstance(ans, dict) or not isinstance(ans.get("tap"), list): return None
    try: taps = [int(x) for x in ans["tap"][:SHELF_FIRST]]
    except (TypeError, ValueError): return None
    return taps if len(set(taps)) == SHELF_FIRST and all(1 <= t <= n for t in taps) else None


def _shelf_read(ans, place, n):
    """What the look says of one of our covers: {place: 0 to 2 among his taps or None, happens, strong, shocked}; None = the answer cannot be read."""
    if (taps := _taps(ans, n)) is None: return None
    mine = {}
    for x in ans.get("seen") if isinstance(ans.get("seen"), list) else ():
        try:
            if isinstance(x, dict) and int(x.get("n")) == place + 1: mine = x
        except (TypeError, ValueError): pass
    said = lambda k: "" if (t := " ".join(str(mine.get(k) or "").split())[:120]).lower().strip(".") in ("empty", "none", "nobody", "no one", "nothing", "n/a", "-") else t
    return {"place": taps.index(place + 1) if place + 1 in taps else None, **{k: said(k) for k in ("happens", "strong", "shocked")}}


def shelf_score(r):
    """How well a cover did: first its place among his three taps, then how much of it is plain at this size."""
    return (SHELF_FIRST - r["place"] if r["place"] is not None else 0, sum(bool(r[k]) for k in ("happens", "strong", "shocked")))


def _kept_ask(p, key, prompt, covers, others, ask, tall=False):
    """One look at one board, kept by what stands on it: a later job never pays it again, also when this one is killed in it. (answer, the places of ours, how many stand on it) or None."""
    from whatifs import comicfilm as CF, models as M, tellkind as TK
    n = len(covers) + len(others); fid = str(p.get("id") or ""); got = CF.look_kept(key)
    if got is None:
        if key in (p.get("shelf_asked") or ()): return None
        p.setdefault("shelf_asked", []).append(key); tall or CF._keep(p); places = _places(key, n, len(covers))
        ans = (ask or M.ask_vision)(DIR.head(SHELF_SYSTEM), (TK.one(p, be=True) or "You are the film's viewer.") + " " + prompt(n, places), [_shelf_board(covers, others, places, tall)], episode=fid)
        got = None if ans is None else {"ans": ans, "places": places, "n": n}; CF.keep_look(key, got)
    return (got["ans"], got["places"], got["n"]) if isinstance(got, dict) and "places" in got else None


def _key(p, what, covers):
    h = hashlib.sha256()
    for c, title in covers:
        with open(c, "rb") as f: h.update(f.read())
        h.update(str(title).encode())
    return f"{p.get('id') or ''}|{what}|{h.hexdigest()[:16]}"


def shelf_look(p, covers, others, ask=None):
    """One cheap look at our covers on ONE board among real ones, blind. [what he says of each]; None = no answer that can be read."""
    ours = [(c, p.get("title") or "") for c in covers]; got = _kept_ask(p, _key(p, "shelf", ours), lambda n, places: SHELF_ASK % n, ours, others, ask)
    said = [_shelf_read(got[0], at, got[2]) for at in got[1]] if got else [None]
    return None if None in said else said


def _nobody(p, what, why):
    """No answer never counts as good: it stands on the film that this was not judged."""
    log(f"the shelf: {why} - {p.get('id')}: {what} is not judged", "INFO", p.get("id")); p["unjudged"] = {**(p.get("unjudged") or {}), what: why[:120]}


def _may_pay(p, what, need):
    from whatifs import comicfilm as CF, governor as G
    return CF._optional(p, what, need, "check") and G.extras_allowed(need, kind="film", ref=p.get("id"))[0]


def shelf(p, covers, ask=None, now=None, others=None, more=()):
    """Both covers of a finished film, and the quieter versions of them (more), on one board among real covers of its own kind: one look, blind, he is never told which are ours. {best: the index of the better of the two, said: [what he saw of
    each of the two], more: [... of each of `more`], others}; None = there is no shelf, no money or no answer that can be read: the first cover stays the first, and the film says it was not judged."""
    from whatifs import storyrun as STR, tellkind as TK
    if not shelf_on() or len(covers) != 2 or not all(os.path.isfile(str(c)) for c in covers): return None
    what = "its cover beside real ones"; others = shelf_others(now, TK.of(p)) if others is None else others
    if len(others) < SHELF_LEAST: _nobody(p, what, f"fewer than {SHELF_LEAST} real covers can be had"); return None
    if not _may_pay(p, "its covers beside real ones", STR.look_inr()): _nobody(p, what, "no room in its money"); return None
    said = shelf_look(p, [*covers, *more], others, ask)
    if said is None: _nobody(p, what, "no answer that can be read"); return None
    return {"best": 1 if shelf_score(said[1]) > shelf_score(said[0]) else 0, "said": said[:2], "more": said[2:], "others": others}


def one_of(p, clothes, others, ask=None, tall=False):
    """Which of two or three clothes of ONE video is tapped before its brothers, among real neighbours: its index, 0 in doubt (the first stays); None = no answer that can be read. clothes: [(cover, title or hook)]."""
    key = _key(p, "one", clothes); names = lambda places: ", ".join(str(k + 1) for k in sorted(places)[:-1]) + f" and {max(places) + 1}"
    got = _kept_ask(p, key, lambda n, places: PICK_ASK % (n, "covers of short videos" if tall else "thumbnails", " and its title" if any(t for _c, t in clothes) else "", names(places), names(places)), clothes, others, ask, tall)
    if not got or _taps(got[0], got[2]) is None: return None
    try: one = int(got[0].get("one"))
    except (TypeError, ValueError): return None
    return got[1].index(one - 1) if one - 1 in got[1] else 0


def title_of(p, cover, titles, ask=None, others=None):
    """The title that goes up with the cover that won: its paid titles each under this cover on one board among real ones. The first of them in doubt, without money or without an answer (then the film says it was not judged)."""
    from whatifs import storyrun as STR, tellkind as TK
    titles = list(dict.fromkeys(t for t in titles if t)); what = "its title beside real ones"
    if not shelf_on() or len(titles) < 2 or not os.path.isfile(str(cover)): return titles[0] if titles else ""
    try:
        others = (shelf_others(None, TK.of(p)) if others is None else others)[:SHELF_LEAST + 1]
        if len(others) < SHELF_LEAST: _nobody(p, what, f"fewer than {SHELF_LEAST} real covers can be had"); return titles[0]
        if not _may_pay(p, "its titles beside real ones", STR.look_inr()): _nobody(p, what, "no room in its money"); return titles[0]
        k = one_of(p, [(cover, t) for t in titles[:3]], others, ask)
        if k is None: _nobody(p, what, "no answer that can be read"); return titles[0]
        return titles[k]
    except Exception as x: _nobody(p, what, f"not finished ({scrub(x)[:80]})"); return titles[0]


def short_of(p, clothes, ask=None, others=None):
    """The same question once for a Short: its best pictures, each in its own hook, among real Shorts' covers. The index of the one that is tapped; 0 = in doubt, or not judged (p["unjudged"] says so)."""
    from whatifs import governor as G, storyrun as STR
    what = "its cover and hook beside real ones"
    if not shelf_on() or len(clothes) < 2: return 0
    try:
        others = (shelf_others(None, tall=True) if others is None else others)[:SHELF_LEAST + 1]
        if len(others) < SHELF_LEAST: _nobody(p, what, f"fewer than {SHELF_LEAST} real Shorts can be had"); return 0
        if not G.extras_allowed(STR.look_inr(), kind="short", ref=p.get("id"))[0]: _nobody(p, what, "no room in its money"); return 0
        k = one_of(p, clothes[:3], others, ask, tall=True)
        if k is None: _nobody(p, what, "no answer that can be read")
        return k or 0
    except Exception as x: _nobody(p, what, f"not finished ({scrub(x)[:80]})"); return 0


BOARD_ASK = ("THE SHELF. This is your phone now: %d covers of short videos, each with its number under it. %s Each of those groups is ONE video in different clothes, and another group is another video; the others are videos of other people. "
             "Tap first what pulls hardest of all. Then answer for EACH group alone: which of its numbers would you tap before its brothers? When you cannot tell them apart, say 0. "
             "Answer ONLY with this JSON: {\"tap\": [<number>, <number>, <number>], \"one\": {%s}}.")


def shorts_boards(p, groups, ask=None, others=None):
    """short_of for several Shorts of one film on ONE board among real Shorts: groups = {name: [(cover, "")]}. {name: the index of the one tapped, 0 in doubt; None = its part cannot be read}; {} = not asked or no answer."""
    from whatifs import governor as G, storyrun as STR
    names = list(groups)
    try:
        if not shelf_on() or not names or any(len(groups[n]) < 2 for n in names): return {}
        others = (shelf_others(None, tall=True) if others is None else others)[:SHELF_LEAST + 1]
        if len(others) < SHELF_LEAST or not G.extras_allowed(STR.look_inr(), kind="short", ref=p.get("id"))[0]: return {}
        clothes = [c for n in names for c in groups[n][:3]]; sizes = [len(groups[n][:3]) for n in names]; tag = [chr(65 + k) for k in range(len(names))]
        def prompt(n, places):
            said, a = [], 0
            for t, k in zip(tag, sizes): said.append(f"Group {t} is the numbers {', '.join(str(x + 1) for x in sorted(places[a:a + k]))}."); a += k
            return BOARD_ASK % (n, " ".join(said), ", ".join(f'"{t}": <number or 0>' for t in tag))
        got = _kept_ask(p, _key(p, "board", clothes), prompt, clothes, others, ask, tall=True)
        if not got or _taps(got[0], got[2]) is None or not isinstance(got[0].get("one"), dict): return {}
        out, a = {}, 0
        for name, t, k in zip(names, tag, sizes):
            mine = got[1][a:a + k]; a += k
            try: one = int(got[0]["one"].get(t))
            except (TypeError, ValueError): out[name] = None; continue
            out[name] = mine.index(one - 1) if one - 1 in mine else 0 if one == 0 else None
        return out
    except Exception as x: log(f"the shelf: the Shorts' one board was not finished ({scrub(x)[:80]})", "WARN", p.get("id")); return {}
