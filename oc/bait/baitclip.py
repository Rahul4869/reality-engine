"""Bait clips: one short upright clip cut from each finished long film and posted once to Instagram and Facebook. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import math
import os
import subprocess

from whatifs.core import FAKE, S, SMALL, WORK, channel_text, iso, log, now_utc, parse_iso, scrub, store
from whatifs import setfilm as SF
from whatifs import setplan as SPL
from whatifs import storyshort as ST

KIND = "baitclip"
SETTING = "BAIT_CLIP_ON"
MIN_S, MAX_S, WANT_S, BREATH_S = 14.0, 22.0, 18.0, 0.35
SIZE = (1080, 1920)
FPS_FALLBACK = 30.0
RIGHT = 120
FILM_LINE = "Watch the whole film on YouTube"
QUIET = {"", "none", "idle", "talk", "listen", "hold", "sit", "stand", "freeze", "queue", "look"}
STRONG = ("jump", "run", "hit", "strike", "fall", "fight", "grab", "throw", "push", "pull", "break", "smash", "open", "close", "turn", "lift", "drop", "explode", "shout", "scream", "cry", "fly", "climb", "swing", "kick", "shoot", "chase", "kiss", "hug", "save", "catch", "draw", "write", "cut", "pour", "move", "slide", "float", "slam", "knock", "wake", "escape", "hide")


def on():
    """Is the bait clip road switched on (Setting BAIT_CLIP_ON, default FALSE)?"""
    try: return bool(S("BAIT_CLIP_ON", bool))
    except Exception: return False


def _num(v):
    if isinstance(v, bool): return None
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None


def _norm(s): return " ".join(str(s or "").split()).strip()
def _key(s): return _norm(s).casefold().strip(" .!?")


def _words(clock, voice=None):
    ws = []
    sources = [clock or {}, voice or {}]
    for src in sources:
        for w in (src.get("words") or []):
            if not isinstance(w, dict): continue
            a = _num(w.get("t0", w.get("s", w.get("start")))); b = _num(w.get("t1", w.get("e", w.get("end"))))
            if a is not None and b is not None and b >= a:
                ws.append({"w": str(w.get("w") or w.get("text") or w.get("say") or ""), "t0": a, "t1": b})
        if ws: break
    if not ws:
        for u in ((voice or {}).get("units") or []):
            if not isinstance(u, dict): continue
            for w in (u.get("words") or []):
                if not isinstance(w, dict): continue
                a = _num(w.get("s", w.get("t0", w.get("start")))); b = _num(w.get("e", w.get("t1", w.get("end"))))
                if a is not None and b is not None and b >= a:
                    ws.append({"w": str(w.get("w") or w.get("text") or ""), "t0": a, "t1": b})
            if ws: break
    return sorted(ws, key=lambda x: (x["t0"], x["t1"]))


def _timeline(script, voice=None):
    """Lines, rows, words with their times, taken from the voice clock or the paper's own times."""
    script = script if isinstance(script, dict) else {}
    voice = voice if isinstance(voice, dict) else {}
    clock = voice.get("clock") if isinstance(voice.get("clock"), dict) else script.get("clock") if isinstance(script.get("clock"), dict) else {}
    words = _words(clock, voice)
    raw = [l if isinstance(l, dict) else {"say": str(l or "")} for l in (script.get("lines") or [])]
    clines = clock.get("lines") or []
    units = {}
    for u in (voice.get("units") or []):
        if isinstance(u, dict) and isinstance(u.get("line"), int):
            a = _num(u.get("start", u.get("t0"))); b = _num(u.get("end", u.get("t1")))
            if a is not None and b is not None: units[u["line"]] = (a, b)
    lines = []
    for i, l in enumerate(raw):
        a = b = None
        if i < len(clines) and isinstance(clines[i], dict):
            c = clines[i]; first, last = c.get("first"), c.get("last")
            if isinstance(first, int) and isinstance(last, int) and 0 <= first <= last < len(words):
                a, b = words[first]["t0"], words[last]["t1"]
        if (a is None or b is None) and i in units: a, b = units[i]
        if a is None:
            a = _num(l.get("t0", l.get("start", l.get("s", l.get("at")))))
        if b is None:
            b = _num(l.get("t1", l.get("end", l.get("e"))))
        lines.append({"i": i, "line": l, "say": str(l.get("say") or l.get("text") or ""), "t0": a, "t1": b})
    if any(x["t0"] is None or x["t1"] is None for x in lines):
        t = 0.0
        for x in lines:
            if x["t0"] is None:
                x["t0"] = t; n = max(1, len(x["say"].split())); x["t1"] = t + max(1.2, n / 2.7)
            elif x["t1"] is None:
                x["t1"] = x["t0"] + 1.0
            t = max(t, x["t1"]) + 0.25
    for x in lines:
        if x["t1"] <= x["t0"]: x["t1"] = x["t0"] + 1.0
        x["words"] = [w for w in words if x["t0"] - 1e-6 <= w["t0"] < x["t1"] - 1e-6]
    rows = [r for r in (script.get("rows") or []) if isinstance(r, dict)]
    byrow = {}
    for k, r in enumerate(rows):
        j = r.get("line")
        idx = j if isinstance(j, int) and not isinstance(j, bool) else k
        byrow.setdefault(idx, []).append(r)
    return lines, rows, words, byrow


def _shade(script, paper):
    out = []
    for x in (script, paper):
        if isinstance(x, dict):
            out.append(x)
            for k in ("paper", "dare", "bait", "bait_clip", "meta"):
                if isinstance(x.get(k), dict): out.append(x[k])
    return out


def _quiet():
    try:
        from whatifs import stagerows as SR
        q = set(SR.MOVE_QUIET)
    except Exception: q = set()
    return QUIET | {str(x).strip().lower() for x in q}


def _action_ok(a):
    a = str(a or "").strip().lower()
    return bool(a) and a not in _quiet()


def _strength(a):
    a = str(a or "").lower()
    return 3.0 if any(s in a for s in STRONG) else 0.0


def _row_deed(r, x=None):
    try:
        from whatifs import moves as MV
        name = MV.deed_of(r)
    except Exception: name = ""
    act = str(name or r.get("deed") or r.get("action") or r.get("pose") or "").strip().lower()
    if r.get("deed") is True: return True, act or "deed", 2.0
    if isinstance(r.get("deed"), str) and _action_ok(r.get("deed")): return True, act, 2.0 + _strength(act)
    for p in list(r.get("who") or []) + list(r.get("beats") or []) + list(r.get("crowd") or []) + list(r.get("animals") or []):
        if not isinstance(p, dict): continue
        a = str(p.get("action") or p.get("pose") or p.get("deed") or "").strip().lower()
        if _action_ok(a): return True, a, 1.0 + _strength(a)
    if r.get("own"): return True, "own", 2.0
    if _action_ok(act): return True, act, 1.0 + _strength(act)
    try:
        from whatifs import moves as MV
        if MV.row_moves(r): return True, act or "deed", 1.5
    except Exception: pass
    return False, act, 0.0


def _hits(script, paper, voice):
    raw = []
    def add_list(xs, base=0.0):
        for h in xs or []:
            if isinstance(h, dict):
                t = _num(h.get("t", h.get("at", h.get("time", h.get("t0", h.get("s", h.get("second")))))))
                p = _num(h.get("peak", h.get("level", h.get("loud", h.get("gain", h.get("amp", h.get("strength", h.get("db", h.get("power", 1.0)))))))))
                if t is not None: raw.append((base + t, p if p is not None else 1.0))
            elif isinstance(h, (list, tuple)) and h:
                t = _num(h[0]); p = _num(h[1]) if len(h) > 1 else 1.0
                if t is not None: raw.append((base + t, p if p is not None else 1.0))
    for x in _shade(script, paper) + [voice]:
        if not isinstance(x, dict): continue
        add_list(x.get("hits") if isinstance(x.get("hits"), list) else [])
        for k in ("sound", "sounds"):
            s = x.get(k)
            if isinstance(s, dict): add_list(s.get("hits") if isinstance(s.get("hits"), list) else [])
            elif isinstance(s, list): add_list(s)
    ck = (voice or {}).get("clock") if isinstance((voice or {}).get("clock"), dict) else script.get("clock") if isinstance(script.get("clock"), dict) else {}
    starts = {}
    for c in (ck.get("beats") or []):
        if isinstance(c, dict) and isinstance(c.get("beat"), int) and c.get("beat") not in starts:
            starts[c["beat"]] = _num(c.get("start")) or 0.0
    for src in (script, paper):
        if not isinstance(src, dict): continue
        for k, b in enumerate(src.get("beats") or [], 1):
            if not isinstance(b, dict): continue
            s = b.get("sound") if isinstance(b.get("sound"), dict) else {}
            base = _num(b.get("start", b.get("at")))
            if base is None: base = starts.get(b.get("beat", k), 0.0)
            if isinstance(s.get("hits"), list): add_list(s["hits"], base)
    raw.sort(key=lambda z: (z[0], -z[1]))
    return raw


def _peak_hit(span, hits):
    got = [p for t, p in hits if span["t0"] - 0.3 <= t <= span["t1"] + 0.3]
    return max(got) if got else 0.0


def _deeds(script, paper, lines, byrow, hits):
    deed = {}; peak = {}
    lines_by_ix = {x["i"]: x for x in lines}
    def mark(i, why="deed", w=1.0, is_peak=False, at=None):
        if i not in lines_by_ix: return
        x = lines_by_ix[i]; s = x["t0"] if at is None else max(x["t0"], min(x["t1"] - 0.01, at))
        cur = deed.get(i)
        if cur is None or w > cur[0]: deed[i] = (w, why, s)
        elif s < cur[2]: deed[i] = (cur[0], cur[1], s)
        if is_peak: peak[i] = max(peak.get(i, 0.0), w)
    for x in lines:
        i = x["i"]; l = x["line"]
        d = l.get("deed")
        if d is True or (isinstance(d, str) and _action_ok(d)) or (isinstance(d, dict) and d):
            why = d if isinstance(d, str) else str(l.get("action") or l.get("pose") or "deed")
            mark(i, why, (3.0 if isinstance(d, str) else 2.0) + _strength(why))
        for k in ("action", "pose"):
            if _action_ok(l.get(k)): mark(i, str(l.get(k)), 2.0 + _strength(l.get(k)))
        if l.get("peak") not in (None, False, "", 0): mark(i, "peak", 100.0, True)
        if l.get("climax") not in (None, False, "", 0): mark(i, "climax", 20.0 + _strength("climax"), True)
        if l.get("moment") not in (None, False, "", 0): mark(i, "moment", 15.0, True)
        if l.get("strike") not in (None, False, "", 0): mark(i, "strike", 10.0 + _strength("strike"), True)
        for r in byrow.get(i, []):
            ok, name, w = _row_deed(r, x)
            if not ok: continue
            at = x["t0"]
            off = r.get("word")
            if isinstance(off, int) and not isinstance(off, bool) and 0 < off < len(x.get("words") or []):
                at = x["words"][off]["t0"]
            mark(i, name or "deed", w, at=at)
            if r.get("peak") not in (None, False, "", 0): mark(i, "peak", 100.0, True, at)
            if isinstance(r.get("deed"), str) and _action_ok(r.get("deed")): mark(i, r["deed"], 3.0 + _strength(r["deed"]), at=at)
    for p in _shade(script, paper):
        if not isinstance(p, dict): continue
        for key in ("deeds", "deed"):
            v = p.get(key)
            if isinstance(v, (int, str)) and not isinstance(v, bool):
                try: v = [int(v)]
                except (TypeError, ValueError): v = [v] if isinstance(v, str) else []
            if isinstance(v, (list, tuple)):
                for z in v:
                    if isinstance(z, dict):
                        ix = z.get("line", z.get("i", z.get("index")))
                        if isinstance(ix, int) and not isinstance(ix, bool):
                            why = str(z.get("what") or z.get("deed") or "deed")
                            mark(ix, why, _num(z.get("weight")) or 3.0 + _strength(why))
                    elif isinstance(z, int) and not isinstance(z, bool): mark(z, "deed", 3.0)
        for key, weight, is_peak in (("peak", 100.0, True), ("climax", 30.0, True), ("moment", 15.0, False)):
            v = p.get(key)
            if isinstance(v, (int, str)) and not isinstance(v, bool):
                try: v = [int(v)]
                except (TypeError, ValueError): v = []
            if isinstance(v, dict): v = [v]
            if isinstance(v, (list, tuple)):
                for z in v:
                    ix = z.get("line", z.get("where_line", z.get("i", z.get("index")))) if isinstance(z, dict) else z
                    if isinstance(ix, int) and not isinstance(ix, bool): mark(ix, key, weight, is_peak)
        for m in p.get("moments") or []:
            if not isinstance(m, dict): continue
            ix = m.get("line", m.get("where_line"))
            if isinstance(ix, int) and not isinstance(ix, bool):
                hit = _num(m.get("hit_sound")); w = 15.0 + (5.0 if m.get("build") else 0.0)
                mark(ix, "moment", w, False)
    touched_peak = bool(peak)
    for i, x in enumerate(lines):
        if i in deed:
            hp = _peak_hit(x, hits)
            w, name, s = deed[i]
            if hp: deed[i] = (w + (0.001 if touched_peak else 60.0) * hp, name, s)
    return deed, peak


def _places(lines, byrow):
    out = []
    for x in lines:
        p = x["line"].get("place") or x["line"].get("set") or x["line"].get("scene") or x["line"].get("act") or ""
        if not p and byrow.get(x["i"]):
            r = byrow[x["i"]][0]; p = r.get("place") or r.get("set") or r.get("scene") or r.get("act") or ""
        out.append(str(p or ""))
    return out


def _index_list(v, len_lines):
    out = set()
    def one(z):
        if isinstance(z, dict): z = z.get("line", z.get("where_line", z.get("i", z.get("index"))))
        if isinstance(z, str) and z.strip().isdigit(): z = int(z.strip())
        if isinstance(z, int) and not isinstance(z, bool) and 0 <= z < len_lines: out.add(z)
    if isinstance(v, (list, tuple)): [one(z) for z in v]
    elif v is not None: one(v)
    return out


def _forbidden(lines, byrow, script, paper, places):
    bad = {len(lines) - 1} if lines else set()
    for x in lines:
        l = x["line"]; i = x["i"]
        if any(l.get(k) for k in ("answer", "story_end", "hidden", "reveal", "secret")): bad.add(i)
        if l.get("find") not in (None, False, "", 0): bad.add(i)
        if str(l.get("opening") or "").lower() in ("answer", "end", "hidden", "find", "reveal", "secret"): bad.add(i)
    for p in _shade(script, paper):
        if not isinstance(p, dict): continue
        bad |= _index_list(p.get("answer"), len(lines))
        for k in ("find", "hidden", "reveal", "secret"):
            f = p.get(k)
            if isinstance(f, dict): bad |= _index_list([f], len(lines))
            elif isinstance(f, list): bad |= _index_list(f, len(lines))
            elif isinstance(f, (int, str)) and not isinstance(f, bool): bad |= _index_list([f], len(lines))
        bad |= _index_list(p.get("story_end"), len(lines))
    groups = []
    for i, p in enumerate(places):
        if not groups or groups[-1][0] != p: groups.append([p, i, i])
        else: groups[-1][2] = i
    if len(groups) > 1:
        for i in range(groups[-1][1], len(lines)): bad.add(i)
    return bad


def _titles(lines, script, paper, byrow):
    title = _key((script or {}).get("title") or (paper or {}).get("title") or "")
    out = []
    for x in lines:
        l = x["line"]; i = x["i"]
        mark = any(l.get(k) not in (None, False, "", 0) for k in ("title", "fade", "fade_in", "fade_out", "black", "intro"))
        if str(l.get("opening") or "").lower() in ("title", "fade", "intro"): mark = True
        if l.get("kind") in ("title", "fade", "intro"): mark = True
        if title and _key(x["say"]) == title: mark = True
        for r in byrow.get(i, []):
            if r.get("kind") in ("title", "fade", "intro") or any(r.get(k) not in (None, False, "", 0) for k in ("title", "fade", "fade_in", "fade_out", "black")): mark = True
        if mark: out.append((x["t0"], x["t1"]))
    return out


def _overlap(a, b, x, y): return max(a, x) < min(b, y) - 1e-9


def _cuts_word(t, words):
    for w in words:
        if w["t0"] + 1e-6 < t < w["t1"] - 1e-6: return w
    return None


def _safe_end(t, words):
    e = float(t); guard = 0
    while guard < 10000:
        w = _cuts_word(e, words)
        if not w: return e
        e = w["t0"] - 0.02; guard += 1
    return e


def _safe_start(t, words):
    s = float(t); guard = 0
    while guard < 10000:
        w = _cuts_word(s, words)
        if not w: return s
        s = w["t0"]; guard += 1
    return s


def _focus_value(v):
    if isinstance(v, (list, tuple)):
        return _focus_value(v[0]) if v else None
    if isinstance(v, dict):
        for k in ("x", "focus", "at", "cx", "center", "position"):
            if k in v:
                z = _focus_value(v.get(k))
                if z is not None: return z
        return None
    if isinstance(v, bool): return 0.5 if v else None
    n = _num(v)
    if n is not None:
        if 1.0 < n <= 1080.0: n /= 1080.0
        elif 1080.0 < n <= 1920.0: n /= 1920.0
        return max(0.0, min(1.0, n))
    s = str(v or "").strip().lower()
    if s in ("left", "a", "l", "start"): return 0.34
    if s in ("right", "b", "r", "end"): return 0.66
    if s in ("center", "centre", "middle", "c", "m"): return 0.5
    if s.endswith("%"):
        p = _num(s[:-1]); return None if p is None else max(0.0, min(1.0, p / 100.0))
    return None


def _focus(c, script, lines, byrow, paper=None):
    if c:
        z = _focus_value(c.get("focus"))
        if z is not None: return z
    for src in (script, paper, (script or {}).get("paper") if isinstance(script, dict) else None):
        if not isinstance(src, dict): continue
        for k in ("focus_x", "focus", "subject_x"):
            if k in src:
                z = _focus_value(src.get(k))
                if z is not None: return z
    a = c.get("t0", 0.0) if c else 0.0; b = c.get("t1", a) if c else a
    for idx, rs in byrow.items():
        l = next((z for z in lines if z["i"] == idx), None)
        if not l or l["t1"] <= a or l["t0"] >= b: continue
        who = str(l["line"].get("who") or "").strip().lower()
        for r in rs:
            for k in ("focus_x", "focus", "subject_x"):
                z = _focus_value(r.get(k))
                if z is not None: return z
            for p in r.get("who") or []:
                if not isinstance(p, dict): continue
                if who and str(p.get("person") or "").strip().lower() == who:
                    for k in ("x", "focus_x", "focus", "at", "spot", "to_spot", "position"):
                        if k in p:
                            z = _focus_value(p.get(k))
                            if z is not None: return z
            for p in r.get("who") or []:
                if not isinstance(p, dict): continue
                if not _action_ok(p.get("action") or p.get("pose")): continue
                for k in ("x", "focus_x", "focus", "at", "spot", "to_spot", "position"):
                    if k in p:
                        z = _focus_value(p.get(k))
                        if z is not None: return z
    return 0.5


def pick(script, voice=None, paper=None):
    """The one deterministic bait piece of a film: 14 to 22 s, starts inside a deed, holds the strongest deed before its last fifth, ends a breath before the answer or hidden thing, never cuts a word; None when no such piece exists."""
    script = script if isinstance(script, dict) else {}
    paper = paper if isinstance(paper, dict) else (script.get("paper") if isinstance(script.get("paper"), dict) else {})
    lines, rows, words, byrow = _timeline(script, voice)
    if not lines: return None
    hits = _hits(script, paper, voice)
    deed, peak = _deeds(script, paper, lines, byrow, hits)
    if not deed: return None
    places = _places(lines, byrow)
    bad = _forbidden(lines, byrow, script, paper, places)
    titles = _titles(lines, script, paper, byrow)
    limit = min(lines[i]["t0"] for i in bad) - BREATH_S if bad else lines[-1]["t0"] - BREATH_S
    if limit <= 0: return None
    valid = {}
    for i, z in deed.items():
        x = lines[i]
        if i in bad or x["t0"] >= limit: continue
        if any(a <= x["t0"] < b for a, b in titles): continue
        valid[i] = z
    if not valid: return None
    if peak:
        cand = [i for i in peak if i in valid]
        strong_i = max(cand, key=lambda i: (peak.get(i, 0.0), valid[i][0], -lines[i]["t0"])) if cand else max(valid, key=lambda i: (valid[i][0], -lines[i]["t0"]))
    else:
        strong_i = max(valid, key=lambda i: (valid[i][0], -lines[i]["t0"]))
    strong_t = valid[strong_i][2]
    ends = {limit}
    for x in lines: ends.add(min(x["t1"], limit))
    for w in words: ends.add(min(w["t1"], limit))
    ends = sorted({_safe_end(e, words) for e in ends if 0 < _safe_end(e, words) <= limit + 1e-6})
    best = None
    for i, z in valid.items():
        start = _safe_start(z[2], words)
        if start >= limit - MIN_S + 1e-6: continue
        if any(_overlap(start, start + 0.5, a, b) for a, b in titles): continue
        if any(a <= start < b for a, b in titles): continue
        sw = z[0]
        for e in ends:
            d = e - start
            if d < MIN_S - 1e-6 or d > MAX_S + 1e-6: continue
            if not (strong_t < e - 1e-9 and strong_t >= start - 1e-9): continue
            if strong_t > e - 0.2 * d + 1e-6: continue
            if any(_overlap(start, e, a, b) for a, b in titles): continue
            pos = (strong_t - start) / max(0.1, d)
            score = (-abs(d - WANT_S), abs(pos - 0.45), -sw, -strong_i, start, e)
            if best is None or score < best[0]: best = (score, start, e, i, pos)
    if best is None: return None
    _, start, end, si, pos = best
    js = [x["i"] for x in lines if x["t0"] < end - 1e-5]
    j = max(js) if js else si
    c = {"t0": round(start, 3), "t1": round(end, 3), "start": round(start, 3), "end": round(end, 3),
         "seconds": round(end - start, 3), "i": si, "j": j, "row": si, "deed": si, "deed_name": valid[si][1],
         "deed_line": si, "peak": strong_i, "peak_line": strong_i, "peak_at": round(strong_t, 3),
         "peak_pos": round(pos, 3), "strongest": strong_i, "line": si}
    c["focus"] = _focus(c, script, lines, byrow, paper)
    c["focus_x"] = c["focus"]
    return c


choose = pick
select = pick
choose_clip = pick
choose_bait = pick


def _dare(row, script=None, paper=None):
    vals = {"claim": "", "ask": "", "title": ""}
    srcs = []
    for x in (paper, script, row):
        if not isinstance(x, dict): continue
        srcs.append(x)
        for k in ("paper", "dare", "bait", "bait_clip"):
            if isinstance(x.get(k), dict): srcs.append(x[k])
    def get(keys):
        for s in srcs:
            for k in keys:
                v = s.get(k)
                if isinstance(v, str) and _norm(v): return _norm(v)
                if isinstance(v, (int, float)) and not isinstance(v, bool): return str(v)
        return ""
    for s in srcs:
        for k in ("dare", "bait", "bait_clip"):
            d = s.get(k)
            if isinstance(d, dict):
                if not vals["claim"]: vals["claim"] = _norm(d.get("claim") or d.get("text") or d.get("line"))
                if not vals["ask"]: vals["ask"] = _norm(d.get("ask") or d.get("question"))
    if not vals["claim"]: vals["claim"] = get(("dare_claim", "bait_claim", "claim"))
    if not vals["ask"]: vals["ask"] = get(("dare_ask", "bait_ask", "ask"))
    if not vals["claim"]:
        for s in srcs:
            d = s.get("dare")
            if isinstance(d, str) and _norm(d): vals["claim"] = _norm(d); break
    vals["title"] = get(("title", "film_title", "name"))
    return vals


def text_for(row=None, script=None, paper=None):
    """The one large line burnt on the clip: the film's claim when it has one, else its title."""
    v = _dare(row or {}, script or {}, paper or {})
    return v["claim"] or v["title"]


burn_text = text_for


def caption(row=None, script=None, paper=None, **kw):
    """The caption: ask, then the film's title when it differs, then the exact line naming where the whole film is; no link."""
    if isinstance(row, dict) and "lines" in row and "title" not in row and "dare" not in row and isinstance(script, dict) and "lines" not in script:
        row, script = script, row
    if not isinstance(row, dict): row = {}
    if not isinstance(script, dict): script = {}
    if not isinstance(paper, dict): paper = {}
    v = _dare(row, script, paper)
    parts = []
    def add(s):
        s = _norm(s)
        if s and all(_key(s) != _key(p) for p in parts): parts.append(s)
    add(v.get("ask")); add(v.get("title")); add(FILM_LINE)
    return "\n".join(parts)


def _overlay(text, path, size=SIZE):
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR, clickrules as CK
    W, H = size; clean = _norm(text)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if clean:
        dr = ImageDraw.Draw(im)
        max_w = W - 2 * RIGHT - 24
        lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
        fs = 108
        while fs > 16:
            f = DR.font(fs); sw = max(3, fs // 14)
            bb = dr.textbbox((0, 0), clean, font=f, stroke_width=sw)
            if bb[2] - bb[0] <= max_w: break
            fs -= 4
        f = DR.font(fs); sw = max(3, fs // 14)
        bb = dr.textbbox((0, 0), clean, font=f, stroke_width=sw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad = 18
        if tw > max_w:
            layer = Image.new("RGBA", (tw + 2 * sw, th + 2 * sw), (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((sw - bb[0], sw - bb[1]), clean, font=f, fill=(255, 210, 63, 255), stroke_width=sw, stroke_fill=(23, 15, 28, 255))
            nh = max(1, int(round(layer.height * max_w / layer.width)))
            layer = layer.resize((max_w, nh), Image.LANCZOS)
            tw, th = layer.size
            x = int(round((W - tw) / 2)); y = int(min(hi - th - 24, 1140))
            y = max(int(lo) + 4, min(y, int(hi) - th - 4))
            bg = [max(RIGHT, x - pad), max(int(lo), y - pad), min(W - RIGHT - 1, x + tw + pad), min(int(hi) - 1, y + th + pad)]
            dr.rounded_rectangle(bg, radius=18, fill=(20, 14, 26, 175))
            im.alpha_composite(layer, (x, y))
        else:
            x = (W - tw) / 2 - bb[0]; y = int(min(hi - th - 24, 1140)) - bb[1]
            nb = dr.textbbox((x, y), clean, font=f, stroke_width=sw)
            if nb[3] + pad > hi: y -= int(math.ceil(nb[3] + pad - hi))
            if nb[1] - pad < lo: y += int(math.ceil(lo - (nb[1] - pad)))
            nb = dr.textbbox((x, y), clean, font=f, stroke_width=sw)
            bg = [max(RIGHT, int(nb[0]) - pad), max(int(lo), int(nb[1]) - pad), min(W - RIGHT - 1, int(nb[2]) + pad), min(int(hi) - 1, int(nb[3]) + pad)]
            dr.rounded_rectangle(bg, radius=18, fill=(20, 14, 26, 175))
            dr.text((x, y), clean, font=f, fill=(255, 210, 63, 255), stroke_width=sw, stroke_fill=(23, 15, 28, 255))
    im.save(path)
    return path


def _probe_fps(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        num, den = (int(x) for x in r.stdout.strip().split("/"))
        return num / den if den and num > 0 else FPS_FALLBACK
    except Exception: return FPS_FALLBACK


def _probe_sec(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        return _num(r.stdout.strip())
    except Exception: return None


def render(src, out, c, script=None, voice=None, row=None, text=None, focus=None, paper=None):
    """Burn the claim (or title) and upright reframe into one upright clip, with the film's own fps and sound. Returns out."""
    c = dict(c or {})
    script = script if isinstance(script, dict) else {}
    paper = paper if isinstance(paper, dict) else (script.get("paper") if isinstance(script.get("paper"), dict) else {})
    title = text if text is not None else text_for(row or {}, script, paper)
    t0 = float(c.get("t0", c.get("start", 0.0))); t1 = float(c.get("t1", c.get("end", 0.0)))
    dur = max(0.1, t1 - t0)
    fx = _focus_value(focus if focus is not None else c.get("focus"))
    if fx is None: fx = 0.5
    W, H = SIZE
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    ov = os.path.splitext(out)[0] + "_text.png"
    _overlay(title, ov, SIZE)
    fps = _probe_fps(src)
    src_sec = _probe_sec(src)
    if src_sec is not None and (t0 >= src_sec - 1e-3 or t1 > src_sec + 0.08):
        raise ValueError(f"the film has {src_sec:.1f} s, not the {t1:.1f} s the bait needs")
    pan = f"max(0,min(in_w-out_w,{fx:.6f}*in_w-out_w/2))"
    fc = (f"[0:v]split=2[bg][fg];"
          f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:x='{pan}':y=0,eq=brightness=-0.30:saturation=0.82[bg2];"
          f"[fg]scale={W}:-2:flags=lanczos[fgs];"
          f"[bg2][fgs]overlay=(W-w)/2:(H-h)/2[base];"
          f"[base][1:v]overlay=0:0[v]")
    has_audio = False
    try:
        p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=index", "-of", "csv=p=0", str(src)], capture_output=True, text=True, timeout=60)
        has_audio = bool(p.stdout.strip())
    except Exception: pass
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", str(src), "-loop", "1", "-framerate", f"{fps:g}", "-i", ov,
           "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-r", f"{fps:g}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    if has_audio: cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, timeout=900)
    try: os.remove(ov)
    except OSError: pass
    return out


make_video = render
render_clip = render
clip = render


def _state(fid):
    row = next((r for r in ST.rows(KIND) if str(r.get("id")) == str(fid)), None)
    try: d = json.loads((row or {}).get("json") or "{}")
    except Exception: d = {}
    return d if isinstance(d, dict) else {}


def _keep(fid, st, now=None):
    SPL._row(KIND, str(fid), now, json=SPL._js(st))


def state(fid): return _state(fid)


def _spec(fid):
    return next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)


def films(now=None):
    """Public comic long films, newest first."""
    from whatifs import scenecut as SC
    return SC.films(now or now_utc())


def _ny():
    from zoneinfo import ZoneInfo
    return ZoneInfo("America/New_York")


def _ist():
    try:
        from whatifs.notify import IST
        return IST
    except Exception:
        from zoneinfo import ZoneInfo
        return ZoneInfo("Asia/Kolkata")


def slots():
    try: return sorted({int(x) % 24 for x in str(S("STORY_SLOTS_ET") or "").split(",") if x.strip()})
    except Exception: return [9, 13, 18, 21]


def at_slot(now=None):
    """Is now an ET hour of STORY_SLOTS_ET?"""
    now = now or now_utc(); return now.astimezone(_ny()).hour in slots()


def next_slot(now=None):
    """The next ET hour of STORY_SLOTS_ET at or after now."""
    now = now or now_utc(); ny = _ny(); here = now.astimezone(ny)
    for k in (0, 1, 2):
        d = here.date() + dt.timedelta(days=k)
        for h in slots():
            t = dt.datetime(d.year, d.month, d.day, h, tzinfo=ny)
            if t >= now: return t.astimezone(dt.timezone.utc)
    return None


def _day(now): return now.astimezone(_ist()).date()


def _at_of(v):
    if isinstance(v, dict):
        return parse_iso(v.get("at") or v.get("posted") or v.get("date"))
    return parse_iso(v)


def day_reels(now=None, exclude=""):
    """The ids of other films with a reel on now's India day (Release_Sheet and Specials' own id fields)."""
    now = now or now_utc(); day = _day(now); out = set()
    try: rows = store().rows("Release_Sheet")
    except Exception: rows = []
    for r in rows:
        if str(r.get("platform") or "") not in ("instagram", "facebook"): continue
        rid = str(r.get("id") or "")
        if not rid or rid == str(exclude): continue
        if not str(r.get("native_id") or "").strip(): continue
        try: sent = json.loads(r.get("sent") or "{}") if isinstance(r.get("sent"), str) else (r.get("sent") or {})
        except Exception: sent = {}
        at = _at_of(sent) or parse_iso(r.get("ts"))
        if at and at.astimezone(_ist()).date() == day: out.add(rid)
    try:
        for r in store().rows("Specials"):
            rid = str(r.get("id") or "")
            if not rid or rid == str(exclude) or not (str(r.get("ig") or "").strip() or str(r.get("fb") or "").strip()): continue
            at = parse_iso(r.get("made") or r.get("ts"))
            if at and at.astimezone(_ist()).date() == day: out.add(rid)
    except Exception: pass
    try:
        for r in ST.rows(KIND):
            rid = str(r.get("id") or "")
            if not rid or rid == str(exclude): continue
            try: d = json.loads(r.get("json") or "{}")
            except Exception: d = {}
            if not isinstance(d, dict): continue
            at = parse_iso(d.get("posted") or d.get("at")) or (parse_iso(str(d.get("date")) + "T12:00:00Z") if d.get("date") else None)
            if at and at.astimezone(_ist()).date() == day: out.add(rid)
    except Exception: pass
    return out


def day_taken(now=None, exclude=""):
    """Is there already a reel (other than exclude) on this India day?"""
    return bool(day_reels(now, exclude))


def _back(fid, wd, what):
    if what not in SF._rows({"id": str(fid)}): return False
    try: SF._back({"id": str(fid)}, wd, what); return True
    except Exception as e:
        log(f"bait of {fid}: its kept {what} was not read ({scrub(e)[:120]})", "WARN", str(fid)); return False


def _load_paper(fid, row=None, src_dir=None):
    from whatifs import comicfilm as CF
    try: p = CF.paper_of(str(fid))
    except Exception: p = None
    if isinstance(p, dict) and p.get("lines"): return p
    if src_dir:
        for n in ("script.json", "comic.json"):
            fp = os.path.join(src_dir, n)
            if os.path.exists(fp):
                try:
                    with open(fp, encoding="utf-8") as f: d = json.load(f)
                    if isinstance(d, dict) and d.get("lines"): return d
                except Exception: pass
    return None


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def _ensure_clip(fid, row, now, wd):
    """(clip path, clip data, paper, caption) from the kept bait or a fresh render."""
    os.makedirs(wd, exist_ok=True)
    baked = os.path.join(wd, "bait.mp4"); mj = os.path.join(wd, "bait.json")
    if not os.path.exists(baked): _back(fid, wd, "bait")
    meta = {}
    if os.path.exists(mj):
        try:
            with open(mj, encoding="utf-8") as f: meta = json.load(f)
        except Exception: meta = {}
    paper = _load_paper(fid, row, wd)
    script = paper or {}
    c = (meta.get("chosen") if isinstance(meta, dict) else None) or None
    if not isinstance(c, dict) or "t0" not in c or "t1" not in c: c = None
    if not os.path.exists(baked):
        if not paper: return None, None, None, None
        if c is None:
            pp = paper.get("paper") if isinstance(paper.get("paper"), dict) else {}
            c = pick(paper, {"clock": paper.get("clock") or {}}, pp)
        if not c: return None, None, paper, None
        src = os.path.join(wd, "film.mp4")
        if not os.path.exists(src): _back(fid, wd, "film")
        if not os.path.exists(src):
            fidrive = str((row or {}).get("file") or "")
            if fidrive:
                from whatifs import publish as PUB
                try: PUB.drive_download(fidrive.removeprefix("drive:"), src)
                except Exception: pass
        if not os.path.exists(src): return None, c, paper, None
        pp = paper.get("paper") if isinstance(paper.get("paper"), dict) else {}
        txt = text_for(row or _spec(fid) or {}, paper, pp)
        render(src, baked, c, script=paper, row=row or _spec(fid), text=txt)
        meta = {"chosen": c, "t0": c["t0"], "t1": c["t1"], "seconds": c["seconds"], "focus": c.get("focus", 0.5),
                "text": txt, "caption": caption(row or _spec(fid) or {}, paper, pp)}
        with open(mj, "w", encoding="utf-8", newline="\n") as f: json.dump(meta, f)
        SF._store({"id": str(fid)}, "bait", wd, ["bait.mp4", "bait.json"], meta)
    if not c and isinstance(meta, dict): c = meta.get("chosen") or {}
    return baked, c, paper, (meta or {}).get("caption") or None


def _reel_call(fn):
    from whatifs import publish as PUB
    if not (FAKE and SMALL):
        return fn()
    orig = PUB._meta_refusal
    def fixed(platform, params=None, video_path=None):
        why = orig(platform, params, video_path)
        if not why or not str(why).startswith("the video is") or not video_path or not os.path.isfile(str(video_path)):
            return why
        try:
            from whatifs.release import probe
            p = probe(str(video_path)); w, h = int(p.get("w") or 0), int(p.get("h") or 0)
            sec, fps = float(p.get("sec") or 0), float(p.get("fps") or 0)
            lim = PUB.META_FILE[platform]
            ok = lim["sec"][0] <= sec <= lim["sec"][1] and lim["fps"][0] <= fps <= lim["fps"][1]
            ok = ok and (not lim.get("upright") or h > w)
            ok = ok and (not lim.get("min") or (w >= lim["min"][0] and h >= lim["min"][1]))
            ok = ok and (not lim.get("max_w") or w <= lim["max_w"])
            return "" if ok else why
        except Exception: return why
    PUB._meta_refusal = fixed
    try: return fn()
    finally: PUB._meta_refusal = orig


def _post(fid, baked, c, paper, meta, row, now):
    from whatifs import release as REL
    pp = paper.get("paper") if isinstance(paper, dict) and isinstance(paper.get("paper"), dict) else {}
    cap = caption(row or _spec(fid) or {}, paper or {}, pp)
    return _reel_call(lambda: REL.post_bait(fid, baked, cap, now))


def _public_now(row, now):
    if not isinstance(row, dict): return False
    if row.get("kind") != SF.KIND or row.get("format") != "comic" or not str(row.get("yt_id") or "").strip() or str(row.get("status") or "").upper() != "POSTED": return False
    try:
        from whatifs import shown as SHOWN
        t = SHOWN.public_hour(row, now)
        return bool(t is not None and t <= now)
    except Exception: return False


def post(fid, now=None, force=False):
    """Post one film's bait clip once: at an ET slot of STORY_SLOTS_ET, only when no other reel is on that India day."""
    now = now or now_utc(); fid = str(fid)
    if not on(): return {"ok": False, "skipped": "off", "id": fid}
    row = _spec(fid)
    if not row: return {"ok": False, "why": f"{fid} is not on Specials", "id": fid}
    st = _state(fid)
    if st.get("posted") or (st.get("native") or {}).get("instagram") and (st.get("native") or {}).get("facebook"):
        return {"ok": True, "skipped": "already posted", "id": fid, "ig": st.get("ig") or (st.get("native") or {}).get("instagram"), "fb": st.get("fb") or (st.get("native") or {}).get("facebook")}
    if not _public_now(row, now):
        return {"ok": False, "waiting": "the long film is not public on YouTube yet", "id": fid}
    if not force and not at_slot(now):
        return {"ok": False, "waiting": "waiting for an ET slot of STORY_SLOTS_ET", "id": fid}
    if not force and day_taken(now, fid):
        return {"ok": False, "waiting": "a reel is already on this day", "id": fid}
    wd = os.path.join(WORK, f"{fid}_bait")
    baked, c, paper, cap = _ensure_clip(fid, row, now, wd)
    if not baked or not os.path.exists(baked):
        return {"ok": False, "why": "no bait piece can be cut from this film", "id": fid}
    try:
        got = _post(fid, baked, c, paper, {}, row, now)
    except Exception as e:
        log(f"bait of {fid}: posting failed ({scrub(e)[:160]})", "WARN", fid)
        return {"ok": False, "why": scrub(e)[:200], "id": fid}
    st = _state(fid)
    st.update({"posted": iso(now), "date": str(_day(now)), "at": iso(now), "ig": got.get("instagram"), "fb": got.get("facebook"), "native": got, "chosen": c})
    _keep(fid, st, now)
    try: store().update("Specials", "id", fid, {"ig": got.get("instagram") or "", "fb": got.get("facebook") or ""})
    except Exception: pass
    pp = paper.get("paper") if isinstance(paper, dict) and isinstance(paper.get("paper"), dict) else {}
    return {"ok": True, "id": fid, "ig": got.get("instagram"), "fb": got.get("facebook"), "clip": c, "caption": caption(row, paper or {}, pp)}


def _film_id(row):
    if isinstance(row, dict):
        for k in ("id", "film", "lid", "fid"):
            if row.get(k): return str(row[k])
    return str(row or "")


def run(fid, now=None, by_hand=False, force=False):
    """One film's bait clip as far as this job carries it; never raises."""
    now = now or now_utc()
    if not on(): return {"ok": False, "skipped": "off", "id": _film_id(fid)}
    if isinstance(fid, (list, tuple)): fid = fid[0] if fid else ""
    fid = _film_id(fid)
    try: return post(fid, now, force=force)
    except Exception as e:
        log(f"bait of {fid}: the job broke ({type(e).__name__}: {scrub(e)[:160]})", "WARN", fid)
        return {"ok": False, "why": scrub(e)[:200], "id": fid}


def due(now=None):
    """The first public long film whose bait clip is due now, or ''."""
    now = now or now_utc()
    if not on() or not at_slot(now) or day_taken(now): return ""
    for row in films(now):
        fid = str(row.get("id") or "")
        if not fid: continue
        st = _state(fid)
        if st.get("posted"): continue
        if (st.get("native") or {}).get("instagram") and (st.get("native") or {}).get("facebook"): continue
        return fid
    return ""


def tick(now=None):
    """The tick's one bait run: the first due film, if any."""
    now = now or now_utc()
    if not on(): return {"ok": False, "skipped": "off"}
    fid = due(now)
    if not fid: return {"ok": False, "skipped": "nothing due"}
    return run(fid, now)


slot = next_slot
make_clip = render
cut = render
post_bait = post
