"""THE BESIDE HIT (28 Dec 2026): one known long hit beside our opening and our highest moment, one look a film, its mends through the viewer's own rows, a note and a lesson; and our two covers on a shelf of real ones. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, math, os, re, statistics

from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, scrub, store
from whatifs import direction as DIR
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

OPEN_S, PEAK_S, HIT_PEAK_S = 40, 8, 8
MAX_TOKENS, THINK, TOK_IN = 500, 0, 36000
ROLE = "gem_flash"
SYSTEM = ("You compare two films only in their TECHNIQUE: size on screen, contrast, speed of change, who acts, face, sound. "
          "Never take over a figure, name, place, line, music or picture of the other film. Answer ONLY with JSON, using row numbers of our film.")
QUESTION = ("OUR film is the attached small file (its first 40 seconds and its highest moment). THE HIT is the public link (its first 40 seconds and the end). "
            "At which second does our opening lose against it, in what, and what ONE mend in our own story fixes that second? "
            "The same for our highest moment against the hit's highest. Techniques only; never name or copy anything of the hit. "
            "Answer ONLY as JSON: {\"opening\": {\"second\": <second>, \"row\": <our row number>, \"loses_in\": \"<size on screen|contrast|speed of change|who acts|face|sound>\", \"mend\": \"<one mend in our own story>\"}, "
            "\"highest\": {\"second\": <second>, \"row\": <our row number>, \"loses_in\": \"<...>\", \"mend\": \"<one mend in our own story>\"}, "
            "\"first_frame\": {\"asks\": \"<the question you ask yourself, or nothing>\", \"strange\": <true or false>, \"better_s\": <number or null>}} "
            "THE ONE-SECOND TEST: look at our very first frame ALONE, for one second, as somebody who knows nothing: what is he doing, and which question do you ask yourself? If you ask nothing (one figure standing or talking, a place, a title): "
            "strange = false, and name in better_s the second inside our first 15 seconds whose picture should stand there instead.")
LINE = "beside_hit"
_STOP = frozenset("a an the and or of to in on at for from by with is are was were be as it its this that what if your you my our his her their new why how when where who "
                  "will can could would should not no yes one two many most more less long short film video".split())


def on():
    """The switch BESIDE_HIT_ON: TRUE = the opening and the highest moment stand beside a known long hit once a film. V1: it repeats the one viewer's question and is silent unless REPEAT_JUDGES_ON."""
    return S("BESIDE_HIT_ON", bool) and S("REPEAT_JUDGES_ON", bool)


def inr(seconds=None):
    """The most one beside-hit look can cost, from the Flashes' price cells and USD_INR (the dearest case is under 4 rupees)."""
    from whatifs import models as M
    i, o = M._flash_cells()
    tok = TOK_IN if seconds is None else min(TOK_IN, int(max(0.0, float(seconds)) * S("STRANGER_VIDEO_TOK_S", float)) + 800 + DIR.tokens())
    return round(((tok * float(i) + MAX_TOKENS * float(o)) / 1e6) * S("USD_INR", float), 2)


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


def _rank(cands, now):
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
    if not ranked: return None
    ranked.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    best = ranked[0][3]
    return dict(best, link=_url(best["video_id"]), age_d=round(-ranked[0][1], 1))


def hit(now=None):
    """The one known long hit: the freshest with the most views inside its own channel's usual, never across channels."""
    now = now or now_utc()
    cands = _candidates(now)
    known = [c for c in cands if c.get("channel_id") or c.get("channel")]
    chosen = _rank(known, now) if known else None
    return chosen or _rank(cands, now)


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


def _row_for(item, rows, second, v):
    has_row = any(item.get(k) is not None for k in ("row", "row_number", "our_row", "scene", "i", "n"))
    val = next((item.get(k) for k in ("row", "row_number", "our_row", "scene", "i", "n") if item.get(k) is not None), None)
    if isinstance(val, bool): val = None
    if has_row:
        try: r = int(float(val))
        except (TypeError, ValueError): return None
        return r if 0 <= r < len(rows) else None
    if second is not None and rows:
        try:
            from whatifs import viewer as VW
            from whatifs import wholelook as WL
            intervals = WL._intervals(rows, ((v or {}).get("clock") or {}))
            for a, b, i in intervals:
                if float(a) <= float(second) < float(b): return int(i)
        except Exception: pass
        total = max(1.0, float((v or {}).get("seconds") or 0.0) or max(1, len(rows)))
        return max(0, min(len(rows) - 1, int(float(second) / total * len(rows))))
    return None


def _viewer_why(item, text):
    from whatifs import viewer as VW
    raw = " ".join(str(item.get(k) or "") for k in ("why", "loses_in", "in", "what", "dimension")).strip().lower()
    for w in VW.MEND_WHYS:
        if w in raw: return w
    blob = raw + " " + str(text or "").lower()
    if any(w in blob for w in ("dark", "bright", "contrast", "light")): return "dark"
    if any(w in blob for w in ("face", "eyes", "who acts")): return "face missing"
    if any(w in blob for w in ("empty", "full", "crowd", "two people")): return "empty"
    return "cannot read it"


def _raw_items(ans):
    out = []
    if isinstance(ans, list):
        return [x for x in ans if isinstance(x, dict)]
    if not isinstance(ans, dict): return out
    for key in ("opening", "open", "start", "highest", "peak", "strongest", "highest_moment", "peak_moment", "moment"):
        if key in ans:
            val = ans[key]
            if isinstance(val, dict): out.append(dict(val, _part=key))
            elif isinstance(val, list): out += [dict(x, _part=key) for x in val if isinstance(x, dict)]
    for key in ("mends", "items", "rows", "answers", "result"):
        val = ans.get(key)
        if isinstance(val, list): out += [dict(x) for x in val if isinstance(x, dict)]
        elif isinstance(val, dict): out.append(dict(val))
    if not out and any(k in ans for k in ("row", "row_number", "our_row", "second", "mend", "fix")):
        out.append(dict(ans))
    return out


def mends_of(ans, script, v, h):
    """The usable answer: [{rows, row, why, mend, loses_in, second, part}], every mend naming anything of the hit thrown out."""
    rows = (script or {}).get("rows") or []
    out = []
    for item in _raw_items(ans):
        r = _row_for(item, rows, next((item.get(k) for k in ("second", "at", "t", "our_s", "time", "at_second", "our_second") if item.get(k) is not None), None), v)
        if r is None: continue
        why_raw = " ".join(str(item.get(k) or "") for k in ("loses_in", "loses", "why", "reason", "in", "what", "dimension")).strip()
        mend_raw = next((item.get(k) for k in ("mend", "fix", "repair", "do", "line") if item.get(k) is not None), "")
        if isinstance(mend_raw, dict):
            mend_raw = mend_raw.get("what") or mend_raw.get("mend") or mend_raw.get("text") or ""
        mend = _clean(mend_raw, h)
        why = _clean(why_raw, h)
        if not mend and not why: continue
        if str(mend_raw or "").strip() and not mend: continue
        if str(why_raw or "").strip() and not why: continue
        text = mend or why
        sec = next((item.get(k) for k in ("second", "at", "t", "our_s", "time", "at_second", "our_second") if item.get(k) is not None), None)
        if isinstance(sec, bool): sec = None
        try: sec = round(max(0.0, float(sec)), 1) if sec is not None else None
        except (TypeError, ValueError): sec = None
        out.append({"rows": [r], "row": r, "why": _viewer_why(item, text), "mend": text,
                    "loses_in": " ".join(why_raw.split())[:80], "second": sec, "part": str(item.get("_part") or "")})
    return out


FIRST_ASKS_NOTHING = "the first picture asks nothing"


def first_frame(ans, script):
    """The one-second test's mend on the first row, or None: only an answer that says the first frame asks nothing AND names a second inside the first 15."""
    from whatifs import paintform as PF
    f = PF.bools(ans.get("first_frame")) if isinstance(ans, dict) else None
    if not isinstance(f, dict) or f.get("strange") is not False or not ((script or {}).get("rows") or []): return None
    s = PF.num(f.get("better_s"))
    if isinstance(s, bool) or not isinstance(s, (int, float)) or not 0 <= s <= 15: return None
    from whatifs import paintfilm as PF
    sec = round(float(s), 1)
    return {"rows": [0], "row": 0, "why": FIRST_ASKS_NOTHING if PF.is_painted(script) else "empty", "loses_in": FIRST_ASKS_NOTHING, "second": sec, "part": "first_frame",
            "mend": f"{FIRST_ASKS_NOTHING}: let the picture that now stands at second {sec:g} be the first one"}


def _ask_one(script, v, h, clip, wd, episode=None, ask=None):
    from whatifs import models as M
    our = _our_parts(clip, _peak(script, v), float((v or {}).get("seconds") or OPEN_S))
    looked = round(sum(b - a for _f, a, b in our), 1)
    hit_len = int(_num((h or {}).get("length_s")))
    tail = (max(0, hit_len - HIT_PEAK_S), hit_len) if hit_len > OPEN_S + HIT_PEAK_S else None
    prompt = (f"{QUESTION}\nOUR film rows: 0 to {max(0, len((script or {}).get('rows') or []) - 1)}. "
              f"Our opening: 0 to {min(OPEN_S, int(float((v or {}).get('seconds') or OPEN_S)))} seconds; our highest moment: {_peak(script, v):g} seconds.")
    parts = [{"inlineData": {"mimeType": "video/mp4", "data": M._b64(str(clip))}},
             {"text": prompt}, {"fileData": {"fileUri": h["link"]}, "videoMetadata": {"startOffset": "0s", "endOffset": f"{OPEN_S}s"}}]
    if tail:
        parts += [{"text": "The hit's strongest end:"},
                  {"fileData": {"fileUri": h["link"]}, "videoMetadata": {"startOffset": f"{tail[0]}s", "endOffset": f"{tail[1]}s"}}]
    video = (h["link"], OPEN_S, "low", tail) if tail else (h["link"], OPEN_S, "low")
    from whatifs import tellkind as TK
    system = DIR.head(TK.eyes(SYSTEM, "", script))      # he who compares is the film's own viewer; what is made for children is a loss like any other
    if ask is not None:
        raw = ask(system, prompt, parts, video, episode)
    else:
        raw = M._gemini(ROLE, system, prompt, MAX_TOKENS, 0.2, False, True, episode=episode, parts=parts, video=video, think=THINK)
    if isinstance(raw, str):
        try: ans = json.loads(raw)
        except (TypeError, ValueError):
            try: ans = M.parse_json(raw)
            except Exception: ans = None
    else:
        ans = raw
    return ans, looked


def _lesson(p, script, h, words, now=None):
    fid = str((p or {}).get("id") or "")
    text = "BESIDE HIT: " + " ".join(str(w) for w in words if str(w).strip())
    try:
        store().append("Lessons", [{"ts": iso(now or now_utc()), "lesson": text[:400], "evidence": fid[:80], "applies_to": "writer"}])
    except Exception:
        pass


def run(p, script, v, wd, film=None, ask=None, pay=None, keep=False):
    """One beside-hit look at a finished long film: its hit, its one call, its mends and its record/lesson. None with one log line when no hit, no room or no answer; never raises."""
    if not on(): return None
    pid = (p or {}).get("id") or ""
    try: h = hit()
    except Exception as x:
        log(f"beside hit: the known long hit could not be chosen ({scrub(x)[:100]}) - the film goes on", "WARN", pid); return None
    if not h or not h.get("video_id"):
        log("beside hit: no known long hit - no look; the film goes on", "INFO", pid); return None
    film = str(film or os.path.join(str(wd), "film.mp4"))
    if not os.path.isfile(film):
        log("beside hit: the film's small file is not there - no look; the film goes on", "INFO", pid); return None
    try:
        parts = _our_parts(film, _peak(script, v), float((v or {}).get("seconds") or OPEN_S))
        clip = _clip(film, parts, os.path.join(str(wd), "beside_hit.mp4"))
        if _too_large(clip):      # the small copy is measured, never the whole film
            clip = _smaller(clip, os.path.join(str(wd), "beside_hit_small.mp4"))
            if _too_large(clip):
                log("beside hit: the small copy is too large to send inline - no look; the film goes on", "WARN", pid); return None
    except Exception as x:
        log(f"beside hit: its small file was not made ({scrub(x)[:100]}) - the film goes on", "WARN", pid); return None
    from whatifs import comicfilm as CF
    key = f"{pid}|beside|{h['video_id']}"
    had = CF.look_kept(key) if keep and pid else None      # keep (the film's own run): a job that was killed after its look finds the answer
    if had:
        ans, looked = had
    else:
        need = inr()
        try:
            if pay is not None: pay(need)
            else: CF._pays(p, "the beside-hit look", need, "check")
        except Exception as x:
            log(f"beside hit: no room for its look ({scrub(x)[:100]}); the film goes on", "WARN", pid); return None
        try:
            ans, looked = _ask_one(script, v, h, clip, wd, episode=pid, ask=ask)
        except Exception as x:
            log(f"beside hit: its one look gave no answer ({scrub(x)[:100]}) - the film goes on", "WARN", pid); return None
        if keep and pid and ans is not None: CF.keep_look(key, [ans, looked])
    try: ms = mends_of(ans, script, v, h)
    except Exception: ms = []
    one = first_frame(ans, script)
    if one: ms = [one] + [m for m in ms if m.get("row") != 0]
    if not ms:
        log("beside hit: the answer had no usable mend - nothing kept; the film goes on", "INFO", pid); return None
    words = [str(m.get("mend") or "")[:240] for m in ms if str(m.get("mend") or "").strip()]
    rec = {"link": h["link"], "seconds": looked, "words": words}
    if one: rec["first_frame"] = {"why": FIRST_ASKS_NOTHING, "better_s": one["second"]}
    script["beside_hit"] = rec
    _lesson(p, script, h, words)
    return {"hit": h, "mend": ms, "record": rec}


# ------------------------------------------------------------------ the shelf (1 Jan 2027): our cover among eight real ones, as a phone shows them
SHELF_N, SHELF_FIRST = 8, 3      # so many covers of others beside ours; ours wins its place when it is among the first so many he taps
SHELF_TILE, SHELF_BAR, SHELF_GAP = (352, 198), 30, 12      # three tiles and the white between them are a phone's width (1080); the number stands under its picture, never on it
SHELF_SYSTEM = "You look at your phone and tap what you cannot leave alone. You say only what you see. Answer with JSON only."
SHELF_ASK = ("THE SHELF. This is your phone now: nine thumbnails, each with its number under it. "
             "FIRST, before you study anything: which three do you tap first, the strongest pull first? "
             "THEN say of each of the nine what you see at this size: happens (what happens in it, one short phrase, or empty when you cannot tell), strong (who is strong or calm in it, or empty), shocked (who is shocked or afraid in it, or empty). "
             "Answer ONLY with this JSON: {\"tap\": [<number>, <number>, <number>], \"seen\": [{\"n\": 1, \"happens\": \"\", \"strong\": \"\", \"shocked\": \"\"}, ...]}, in number order.")
WAVE_FILMS, WAVE_CHANNELS, WAVE_D = 3, 3, 8      # a wave: so many films of so many channels on one wish, public in the last so many days


def shelf_on():
    """The switch SHELF_ON: TRUE = a finished long film's two covers are looked at among eight real ones before the upload, and its title is searched once more on the day it goes up."""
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


def shelf_ids(now=None):
    """The films whose covers may stand beside ours, best first: the wave's freshest, then the freshest long hits on record. Never one of ours."""
    from whatifs import smallwatch as SW
    now = now or now_utc(); ours = {str(r.get("yt_id") or "") for r in safe_rows("Specials")} - {""}
    fresh = lambda rows: sorted(rows, key=lambda r: _when(r.get("published")), reverse=True)
    def long_hit(c):
        age = _age(c.get("published"), now)
        return c.get("length_s", 0) > 180 and _num(c.get("views")) >= SW.LONG_VIEWS and age is not None and 0 <= age <= SW.LONG_DAYS and not 0 < _num(c.get("multiple")) < SW.LONG_TIMES
    out = [str(r["video_id"]) for r in fresh(wave_rows(now))] + [str(c["video_id"]) for c in fresh([c for c in _candidates(now) if long_hit(c)])]
    return [v for v in dict.fromkeys(out) if v not in ours]


def _shelf_thumb(vid):
    """One public thumbnail as a tile, looked at in memory and never kept; None = it could not be had."""
    import base64, io
    from PIL import Image
    from whatifs import core, marketeye as ME
    if core.FAKE: return None
    got = ME._fetch(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg")
    if not got: return None
    try: return Image.open(io.BytesIO(base64.b64decode(got[1]))).convert("RGB").resize(SHELF_TILE)
    except Exception: return None


def shelf_others(now=None):
    """SHELF_N tiles of real films, or [] when so many cannot be had: a shelf with empty places judges nothing."""
    out = []
    for vid in shelf_ids(now)[:2 * SHELF_N]:
        if (tile := _shelf_thumb(vid)) is not None: out.append(tile)
        if len(out) == SHELF_N: return out
    return []


def shelf_place(fid):
    """The place of our cover on the board, 0 to 8: another for each film, the same for the covers of one film."""
    return int(hashlib.sha256(str(fid).encode()).hexdigest(), 16) % (SHELF_N + 1)


def _shelf_board(cover, others, place):
    """The board as a small picture in memory: (mime, base64)."""
    import base64, io
    from PIL import Image, ImageDraw, ImageFont
    with Image.open(cover) as im: ours = im.convert("RGB").resize(SHELF_TILE)
    tiles = list(others[:place]) + [ours] + list(others[place:]); w, h = SHELF_TILE[0] + SHELF_GAP, SHELF_TILE[1] + SHELF_BAR
    board = Image.new("RGB", (3 * w - SHELF_GAP, 3 * h), (255, 255, 255)); dr = ImageDraw.Draw(board); font = ImageFont.load_default(size=24)
    for k, tile in enumerate(tiles):
        x, y = k % 3 * w, k // 3 * h; board.paste(tile, (x, y)); dr.text((x + SHELF_TILE[0] // 2 - 7, y + SHELF_TILE[1]), str(k + 1), fill=(0, 0, 0), font=font)
    buf = io.BytesIO(); board.save(buf, "JPEG", quality=88); return "image/jpeg", base64.b64encode(buf.getvalue()).decode()


def _shelf_read(ans, place):
    """What the look says of our cover: {place: 0 to 2 among his taps or None, happens, strong, shocked}; None = the answer cannot be read."""
    if not isinstance(ans, dict) or not isinstance(ans.get("tap"), list): return None
    try: taps = [int(x) for x in ans["tap"][:SHELF_FIRST]]
    except (TypeError, ValueError): return None
    if len(set(taps)) != SHELF_FIRST or not all(1 <= t <= SHELF_N + 1 for t in taps): return None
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


def shelf_look(p, cover, others, ask=None):
    """One cheap look at one cover on the board, kept by the cover's own bytes: a later job never pays it again, also when this one is killed in it. None = no answer."""
    from whatifs import comicfilm as CF, models as M, tellkind as TK
    fid = str(p.get("id") or ""); place = shelf_place(fid)
    with open(cover, "rb") as f: key = f"{fid}|shelf|{hashlib.sha256(f.read()).hexdigest()[:16]}"
    ans = CF.look_kept(key)
    if ans is None:
        if key in (p.get("shelf_asked") or ()): return None
        p.setdefault("shelf_asked", []).append(key); CF._keep(p)
        ans = (ask or M.ask_vision)(DIR.head(SHELF_SYSTEM), (TK.one(p, be=True) or "You are the film's viewer.") + " " + SHELF_ASK, [_shelf_board(cover, others, place)], episode=fid)
        CF.keep_look(key, ans)
    return _shelf_read(ans, place)


def shelf(p, covers, ask=None, now=None, others=None):
    """Both covers of a finished film among eight real ones, one look each, blind: he is never told which is ours. {best: the index of the better one, said: [what he saw of each], others}; None = there is no
    shelf, no money or no answer that can be read, and the first cover stays the first."""
    from whatifs import comicfilm as CF, governor as G, storyrun as STR
    if not shelf_on() or len(covers) != 2 or not all(os.path.isfile(str(c)) for c in covers): return None
    others = shelf_others(now) if others is None else others
    if len(others) != SHELF_N: log(f"the shelf: fewer than {SHELF_N} real covers can be had - {p.get('id')} keeps its first cover", "INFO", p.get("id")); return None
    need = 2 * STR.look_inr()
    if not CF._optional(p, "its covers beside real ones", need, "check") or not G.extras_allowed(need, kind="film", ref=p.get("id"))[0]: return None
    said = [shelf_look(p, c, others, ask) for c in covers]
    if None in said: log(f"the shelf: no answer that can be read - {p.get('id')} keeps its first cover", "WARN", p.get("id")); return None
    return {"best": 1 if shelf_score(said[1]) > shelf_score(said[0]) else 0, "said": said, "others": others}


# short aliases for callers that name the same two verbs differently
price_inr = inr
dearest_inr = inr
pick = hit
choose_hit = hit
