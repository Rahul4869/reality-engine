"""THE WHOLE LOOK: every film counted in all its parts at once, what it never uses, and the floors that hold it. See docs/CURRENT/SYSTEM.md."""
from whatifs import comicshots as CS, stagerows as SR

# THE FLOORS: one table, the desk's first guess of 27 Dec 2026, to be replaced by counts from top films (each value says so beside it).
FLOORS = {
    "EMPTY_SHARE": 18.0,          # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: EMPTY at most this many per cent of the film
    "EMPTY_GAP_S": 4.0,           # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: EMPTY never over this many seconds at a stretch
    "BIG_PER_MIN": 6.0,           # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: BIG at least this many a minute
    "BIG_GAP_S": 25.0,            # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: never this many seconds without a BIG deed
    "TOUCH_GAP_S": 60.0,          # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: never this many seconds without a TOUCH when two or more people live in the film
    "CROWD_GAP_S": 120.0,         # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: never this many seconds without a CROWD in a film with a public place
    "DEED_SOUND_SHARE": 80.0,     # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: at least this many per cent of the deed rows carry a sound
    "CAMERA_SHARE": 45.0,         # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: at least this many per cent of the pictures move the camera
    "PLACE_FIRST_S": 45.0,        # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: one place at most this long at a stretch in the first two minutes
    "PLACE_LATER_S": 60.0,        # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: one place at most this long at a stretch later
    "PLACE_FIRST_END_S": 120.0,   # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: the first two minutes end here, after it the later limit holds
    "MOMENTS_OVER_S": 300.0,      # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: the MOMENTS count holds only in a film over this many seconds
    "MOMENTS_MIN": 5,             # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: at least this many big moments in a film over five minutes
    "MOMENTS_MAX": 9,             # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: at most this many big moments in a film over five minutes
    "MOMENTS_GAP_S": 90.0,        # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: never this many seconds without a big moment
    "TONE_SHARE": 30.0,           # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: no one tone over this many per cent
    "FACE_SHARE": 40.0,           # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: no one face over this many per cent
    "SPEAKER_SHARE": 60.0,        # 27 Dec 2026, told by the desk: who speaks a line stands in the picture, his face to us, for at least this many per cent of its words
    "SHORT_S": 120.0,             # desk's first guess of 27 Dec 2026, to be replaced by counts from top films: under this many seconds a Short is judged by SPEAKER, EMPTY, BIG and DEED_SOUND only
}

QUIET_DEEDS = {"idle", "talk", "listen", "hold", "sit", "stand_up", "stand"}      # a deed that is nobody doing anything (the spec's list, and "stand" for a drawn figure that only stands)
BIG_DEEDS = {"run", "hit", "push", "throw", "jump", "dive", "fall", "panic", "stumble_into", "quarrel", "pull_resist", "celebrate"}
TOUCH_DEEDS = {"comfort", "give", "take", "stick", "hug", "stumble_into", "pull_resist"}
FACE_SIZES = {"face", "eyes"}
PUBLIC_PLACES = set(SR.LIFE) | {"street", "square", "park", "airport", "bus", "office", "canteen", "coffee", "restaurant", "runway", "shop"}
POSE_DEEDS = {"walk1": "walk", "walk2": "walk", "walk3": "walk", "walk4": "walk", "run2": "run", "sneak2": "sneak", "stand": "idle"}
PARTS = ("DOES", "EMPTY", "BIG", "TOUCH", "CROWD", "ANIMAL", "INSERT", "FACE", "ROOM", "CAMERA", "WORDS")


def on():
    """The switch WHOLE_LOOK_ON (beside COMIC_ON): TRUE = the whole look is counted, joined to the writer's mend and held before the voices; FALSE = as before."""
    from whatifs.core import S
    return S("WHOLE_LOOK_ON", bool)


def _t(s):
    s = max(0.0, float(s or 0.0)); n = int(round(s)); return f"{n // 60}:{n % 60:02d}"


def _rows_text(a, b):
    if a is None: return "rows 1 to 1"
    return f"row {a}" if a == b else f"rows {a} to {b}"


def _canon(v):
    v = str(v or "").strip().lower()
    if not v: return ""
    v = POSE_DEEDS.get(v, v); return str(SR.ACTION_ALIASES.get(v, v)).lower()


def _people(row):
    who = row.get("who") if isinstance(row, dict) else []
    return [p for p in who if isinstance(p, dict)] if isinstance(who, list) else []


def _deeds(row):
    """Every deed word of a row: a person's action (a beat's action counts too), and, on the drawn road, a pose or the row's move."""
    out = set()
    for p in _people(row):
        d = _canon(p.get("action") or p.get("pose"))
        if d: out.add(d)
    for b in row.get("beats") or [] if isinstance(row, dict) else []:
        if isinstance(b, dict):
            d = _canon(b.get("action") or b.get("pose"))
            if d: out.add(d)
    mv = row.get("move") if isinstance(row, dict) else None
    if isinstance(mv, str) and mv.strip() and mv.strip().lower() not in ("freeze", "none", "still"):
        d = _canon(mv)
        if d: out.add(d)
    return out


def _camera(row):
    c = row.get("camera") if isinstance(row, dict) else None
    if isinstance(c, dict): return c
    if isinstance(c, str): return {"move": c, "size": "face" if row.get("kind") == "face" else "", "view": "", "on": ""}
    return {}


def _has_words(row):
    """Does the row's picture carry readable words: its "words", an insert's text, a thing's text or a held thing's text?"""
    if str(row.get("words") or "").strip(): return True
    ins = row.get("insert")
    if isinstance(ins, dict) and str(ins.get("text") or "").strip(): return True
    for t in row.get("things") or []:
        if isinstance(t, dict) and str(t.get("text") or "").strip(): return True
    for p in _people(row):
        h = p.get("holds")
        if isinstance(h, dict) and str(h.get("text") or "").strip(): return True
    return False


def _rows_of(script):
    if isinstance(script, list): return [r if isinstance(r, dict) else {} for r in script]
    rows = (script or {}).get("rows") if isinstance(script, dict) else []
    return [r if isinstance(r, dict) else {} for r in rows] if isinstance(rows, list) else []


def _lines_of(script):
    if not isinstance(script, dict): return []
    lines = script.get("lines") or []
    return lines if isinstance(lines, list) else []


def _intervals(rows, clock):
    """[(from, to)] seconds of every row, by comicshots.spans at the stage's rate; a row the spans cannot place stands where the row before ended."""
    if not rows: return []
    total = 0.0
    try: total = float(CS.end(clock)) if clock and clock.get("words") else 0.0
    except Exception: total = 0.0
    try:
        sp = CS.spans(rows, clock, SR.FPS)
        if len(sp) == len(rows) and all(b >= a for a, b in sp):
            return [(a / SR.FPS, b / SR.FPS) for a, b in sp]
    except Exception: pass
    starts, last = [], 0.0
    for r in rows:
        try: t = float(CS._start(r, clock))
        except Exception: t = last
        if t < last: t = last
        starts.append(t); last = t
    if total < last: total = last
    return [(a, starts[i + 1] if i + 1 < len(starts) else total) for i, a in enumerate(starts)]


def _longest_without(intervals, flags, total):
    best, start = (0.0, 0.0), None
    for (a, b), f in zip(intervals, flags):
        if f:
            if start is not None and a - start > best[1] - best[0]: best = (start, a)
            start = None
        elif start is None: start = a
    if start is not None and total - start > best[1] - best[0]: best = (start, total)
    return best


def _entry(intervals, flags, total):
    have = sum(b - a for (a, b), f in zip(intervals, flags) if f); n = sum(1 for f in flags if f)
    a, b = _longest_without(intervals, flags, total)
    return {"share": round(100.0 * have / total, 2) if total else 0.0,
            "rows_share": round(100.0 * n / len(flags), 2) if flags else 0.0,
            "rows": n, "seconds": round(have, 3),
            "longest_without": (round(a, 3), round(b, 3)), "longest_without_s": round(b - a, 3),
            "per_minute": round(n * 60.0 / total, 3) if total else 0.0}


def _runs(flags):
    """[(first row, row after the last)] of each run of True."""
    out, i = [], 0
    while i < len(flags):
        if not flags[i]: i += 1; continue
        j = i
        while j < len(flags) and flags[j]: j += 1
        out.append((i, j)); i = j
    return out


def _rows_between(intervals, a, b):
    idx = [i for i, (x, y) in enumerate(intervals) if y > a + 1e-9 and x < b - 1e-9]
    if idx: return idx[0] + 1, idx[-1] + 1
    for i, (x, y) in enumerate(intervals):
        if x - 1e-9 <= a < y: return i + 1, i + 1
    return (1, len(intervals)) if intervals else (1, 1)


def _line_start(clock, i, total):
    try:
        ln = clock["lines"][i]; return float(clock["words"][int(ln["first"])]["t0"])
    except Exception: return 0.0


def _moment_times(script, lines, clock, total):
    """(the landed seconds of the big moments, how many moments the paper names): a paper's moments by stagesound, else a line's "moment"/"big"."""
    named = []
    if isinstance(script, dict): named = script.get("moments") or (script.get("paper") or {}).get("moments") or []
    named = [m for m in named if isinstance(m, dict)] if isinstance(named, list) else []
    times = []
    lands = None
    try:
        from whatifs import stagesound as SO
        lands = SO.lands
    except Exception: lands = None
    for m in named:
        t = None
        if lands:
            try: t = lands(m, clock)
            except Exception: t = None
        if t is None:
            for k in ("hit", "time", "second", "at_s"):
                v = m.get(k)
                if isinstance(v, (int, float)) and not isinstance(v, bool): t = float(v); break
        if t is None and isinstance(m.get("line"), int):
            t = _line_start(clock, m["line"], total)
            if isinstance(m.get("word"), int):
                try:
                    ln = clock["lines"][m["line"]]; t = float(clock["words"][int(ln["first"]) + int(m["word"])]["t0"])
                except Exception: pass
        if t is not None: times.append(min(max(float(t), 0.0), total if total else float(t)))
    if not named:
        for i, l in enumerate(lines):
            if isinstance(l, dict) and (l.get("moment") or l.get("big")): times.append(_line_start(clock, i, total))
    return sorted(times), (len(named) if named else len(times))


def _detail(script, clock):
    rows, lines = _rows_of(script), _lines_of(script)
    if clock is None:
        try:
            from whatifs import comicwrite as CW
            clock = CW.estimate(lines)
        except Exception: clock = {"words": [], "lines": []}
    intervals = _intervals(rows, clock); total = intervals[-1][1] if intervals else 0.0
    try: total = max(total, float(CS.end(clock)) if clock.get("words") else 0.0) if intervals else total
    except Exception: pass
    if intervals and intervals[-1][1] < total: intervals[-1] = (intervals[-1][0], total)
    deeds = [_deeds(r) for r in rows]
    flags = {k: [] for k in PARTS + ("DEED",)}
    persons = []
    try:
        from whatifs import comicstage as CG
        pushed = set(CG.pushes(rows, clock, SR.FPS)) | set(CG.moves(rows, clock, SR.FPS)) if rows and all(isinstance(r.get("camera"), dict) for r in rows) else set()      # the slow push the code lays by itself is a moving camera too
    except Exception: pushed = set()
    for ri, (r, ds) in enumerate(zip(rows, deeds)):
        who = _people(r); own = bool(r.get("own"))
        for p in who:
            n = str(p.get("person") or "").strip()
            if n and n not in persons: persons.append(n)
        does = own or any(d not in QUIET_DEEDS for d in ds)
        is_insert = r.get("kind") == "insert"
        cam = _camera(r); size = str(cam.get("size") or "").lower(); move = str(cam.get("move") or "").strip().lower()
        flags["DOES"].append(does)
        flags["DEED"].append(does)
        flags["EMPTY"].append(bool(who) and not does and not is_insert and not r.get("insert"))
        flags["BIG"].append(own or bool(ds & BIG_DEEDS))
        flags["TOUCH"].append(bool(ds & TOUCH_DEEDS))
        flags["CROWD"].append(bool(r.get("crowd")) or r.get("kind") == "crowd")
        flags["ANIMAL"].append(bool(r.get("animals")))
        flags["INSERT"].append(is_insert)
        flags["FACE"].append(size in FACE_SIZES or r.get("kind") == "face")
        flags["ROOM"].append(size == "room")
        flags["CAMERA"].append(bool(move and move != "still") or bool(cam.get("join")) or own or ri in pushed)
        flags["WORDS"].append(_has_words(r))
    m = {_k: _entry(intervals, flags[_k], total) for _k in PARTS}
    deed_rows = [i for i, f in enumerate(flags["DEED"]) if f]
    with_sound = [i for i in deed_rows if str(rows[i].get("sound") or "").strip()]
    deed_without = [bool(flags["DEED"][i]) and i not in with_sound for i in range(len(rows))]
    _a = _b = 0.0
    if deed_rows:
        runs = [(intervals[i][0], intervals[j - 1][1]) for i, j in _runs(deed_without) if i < len(intervals)]
        _a, _b = max(runs, key=lambda x: x[1] - x[0]) if runs else (0.0, 0.0)
    m["DEED_SOUND"] = {"share": round(100.0 * len(with_sound) / len(deed_rows), 2) if deed_rows else 0.0,
                       "rows": len(deed_rows), "with_sound": len(with_sound),
                       "longest_without": (round(_a, 3), round(_b, 3)), "longest_without_s": round(_b - _a, 3),
                       "per_minute": round(len(with_sound) * 60.0 / total, 3) if total else 0.0}
    places = []
    for r in rows:
        p = str(r.get("place") or r.get("set") or "").strip()
        if p and p not in places: places.append(p)
    place_runs = []
    for i, r in enumerate(rows):
        p = str(r.get("place") or r.get("set") or "").strip()
        if place_runs and place_runs[-1][0] == p: place_runs[-1][2] = intervals[i][1]; place_runs[-1][4] = i + 1
        else: place_runs.append([p, intervals[i][0], intervals[i][1], i + 1, i + 1])
    longest_place = max(place_runs, key=lambda x: x[2] - x[1]) if place_runs else ["", 0.0, 0.0, 1, 1]
    m["PLACES"] = {"number": len(places), "places": places,
                   "longest": {"place": longest_place[0], "from": round(longest_place[1], 3), "to": round(longest_place[2], 3), "seconds": round(longest_place[2] - longest_place[1], 3)},
                   "longest_s": round(longest_place[2] - longest_place[1], 3)}
    lights_s, lights = {}, {}
    for (a, b), r in zip(intervals, rows):
        k = str(r.get("light") or "").strip().lower() or "day"; lights_s[k] = lights_s.get(k, 0.0) + (b - a)
    lights = {k: round(100.0 * v / total, 2) if total else 0.0 for k, v in lights_s.items()}
    m["LIGHT"] = {"shares": lights, "seconds": {k: round(v, 3) for k, v in lights_s.items()}, "share": lights}
    times, named_n = _moment_times(script, lines, clock, total)
    got = (0.0, 0.0)
    if times:
        marks = [0.0] + times + [total]; got = max(((marks[i], marks[i + 1]) for i in range(len(marks) - 1)), key=lambda x: x[1] - x[0])
    elif total: got = (0.0, total)
    m["MOMENTS"] = {"number": len(times), "named": named_n, "times": [round(t, 3) for t in times],
                    "longest_without": (round(got[0], 3), round(got[1], 3)), "longest_without_s": round(got[1] - got[0], 3),
                    "per_minute": round(len(times) * 60.0 / total, 3) if total else 0.0}
    voices_s, tones_s = {}, {}
    for li, cl in enumerate(clock.get("lines") or []):
        try:
            ws = clock.get("words") or []; f, la = int(cl["first"]), int(cl["last"])
            if not (0 <= f <= la < len(ws)): continue
            dur = float(ws[la]["t1"]) - float(ws[f]["t0"])
        except Exception: continue
        if dur <= 0: continue
        line = lines[li] if li < len(lines) and isinstance(lines[li], dict) else {}
        who = str(cl.get("who") or line.get("who") or "").strip()
        who = "narrator" if not who or who.upper() == "NARRATOR" else who
        voices_s[who] = voices_s.get(who, 0.0) + dur
        tone = str(line.get("tone") or "").strip().lower()
        if tone: tones_s[tone] = tones_s.get(tone, 0.0) + dur
    vtot = sum(voices_s.values()); ttot = sum(tones_s.values())
    m["VOICES"] = {"shares": {k: round(100.0 * v / vtot, 2) if vtot else 0.0 for k, v in voices_s.items()},
                   "seconds": {k: round(v, 3) for k, v in voices_s.items()}}
    m["TONES"] = {"different": len(tones_s), "shares": {k: round(100.0 * v / ttot, 2) if ttot else 0.0 for k, v in tones_s.items()},
                  "most": max(((k, round(100.0 * v / ttot, 2)) for k, v in tones_s.items()), key=lambda x: x[1], default=(None, 0.0))}
    faces_s = {}
    for (a, b), r in zip(intervals, rows):
        for p in _people(r):
            f = str(p.get("face") or "").strip().lower()
            if f: faces_s[f] = faces_s.get(f, 0.0) + (b - a)
    ftot = sum(faces_s.values())
    m["FACES"] = {"different": len(faces_s), "shares": {k: round(100.0 * v / ftot, 2) if ftot else 0.0 for k, v in faces_s.items()},
                  "most": max(((k, round(100.0 * v / ftot, 2)) for k, v in faces_s.items()), key=lambda x: x[1], default=(None, 0.0))}
    m["seconds"], m["rows"] = round(total, 3), len(rows)
    m["people"] = persons
    room_of = {}
    if isinstance(script, dict):
        for rm in script.get("rooms") or []:
            if isinstance(rm, dict) and rm.get("place") and rm.get("set"): room_of[str(rm["place"])] = str(rm["set"])
    public = any(str(r.get("set") or room_of.get(str(r.get("place") or ""), "") or r.get("place") or "").strip().lower() in PUBLIC_PLACES for r in rows)
    inner = {"rows": rows, "lines": lines, "clock": clock, "intervals": intervals, "total": total, "flags": flags, "deeds": deeds,
             "place_runs": place_runs, "persons": persons, "public": public, "moments": times}
    return m, inner


def measure(script, clock):
    """The whole look of one film: {seconds, rows, people, DOES/EMPTY/BIG/TOUCH/CROWD/ANIMAL/INSERT/FACE/ROOM/CAMERA/WORDS as {share (per cent of the time), rows_share, longest_without (from, to), longest_without_s, per_minute, rows, seconds}, DEED_SOUND as its share of the deed rows, PLACES, LIGHT, MOMENTS, VOICES, TONES, FACES}."""
    m, _inner = _detail(script, clock); return m


def unused(script):
    """What the stage offers and this film never uses, as plain lists in the stage's own order."""
    rows = _rows_of(script); used = {"deeds": set(), "faces": set(), "sizes": set(), "views": set(), "moves": set(), "lights": set(), "crowd_deeds": set(), "animals": set()}
    for r in rows:
        used["deeds"] |= {_canon(d) for d in _deeds(r)}
        for p in _people(r):
            if p.get("face"): used["faces"].add(str(p["face"]).strip().lower())
        for b in r.get("beats") or []:
            if isinstance(b, dict) and b.get("face"): used["faces"].add(str(b["face"]).strip().lower())
        c = _camera(r)
        for k, field in (("sizes", "size"), ("views", "view"), ("moves", "move")):
            if c.get(field): used[k].add(str(c[field]).strip().lower())
        if r.get("light"): used["lights"].add(str(r["light"]).strip().lower())
        for x in r.get("crowd") or []:
            if isinstance(x, dict) and x.get("deed"): used["crowd_deeds"].add(str(x["deed"]).strip().lower())
        for x in r.get("animals") or []:
            if isinstance(x, dict) and x.get("animal"): used["animals"].add(str(x["animal"]).strip().lower())
    used["deeds"] = {SR.ACTION_ALIASES.get(d, d) for d in used["deeds"]}
    return {"deeds": [d for d in SR.ACTIONS if SR.ACTION_ALIASES.get(d, d) not in used["deeds"] and d not in used["deeds"]],
            "faces": [f for f in SR.FACES if f not in used["faces"]],
            "sizes": [s for s in SR.WORDS["size"] if s not in used["sizes"]],
            "views": [v for v in SR.WORDS["view"] if v not in used["views"]],
            "moves": [v for v in SR.WORDS["move"] if v not in used["moves"]],
            "lights": [v for v in SR.WORDS["light"] if v not in used["lights"]],
            "crowd_deeds": [v for v in SR.CROWD_DEEDS if v not in used["crowd_deeds"]],
            "animals": [v for v in SR.ANIMAL_DEEDS if v not in used["animals"]]}


def _speakers(x):
    """[(line, from, to, what, mend)]: a line with a speaker whom the clock does not name, or who does not stand in the shots that carry its words with his face to us (27 Dec 2026). Words under a card or a thing alone are nobody's."""
    low = lambda v: SR.CAST_ALSO.get(str(v or "").strip().lower(), str(v or "").strip().lower()); W, L, out = x["clock"].get("words") or [], x["clock"].get("lines") or [], []
    for k, l in enumerate(x["lines"][:len(L)]):
        who = low((l or {}).get("who")); c = L[k]; words = W[c["first"]:c["last"] + 1]
        if not who or not words: continue
        a, b = words[0]["t0"], words[-1]["t1"]
        if low(c.get("who")) != who: out.append((k, a, b, f"line {k} has a speaker ({who}) and the clock names {low(c.get('who')) or 'nobody'}: his mouth stays shut", "give the clock's line the speaker of the line")); continue
        n = {"seen": 0, "back": 0, "gone": 0}
        for w in words:
            t = (w["t0"] + w["t1"]) / 2; r = next((r for r, (y, z) in zip(x["rows"], x["intervals"]) if y <= t < z), None)
            if r is None or r.get("kind") == "insert" or r.get("outside") is True: continue
            n["gone" if who not in [low(p.get("person")) for p in _people(r)] else "back" if low((r["camera"] if isinstance(r.get("camera"), dict) else {}).get("over")) == who else "seen"] += 1
        if n["seen"] < FLOORS["SPEAKER_SHARE"] / 100 * sum(n.values()):
            out.append((k, a, b, f"{who} speaks line {k} and is " + ("not in the picture" if n["gone"] >= n["back"] else "seen from his back") + f" for {100 - 100 * n['seen'] / sum(n.values()):.0f} per cent of its words",
                        "put him into that picture with his face to us, or give the row \"outside\": true when he is only heard (behind a shut door, on the telephone)"))
    return out


def _fault_objs(script, clock):
    m, x = _detail(script, clock); rows, intervals, total = x["rows"], x["intervals"], x["total"]
    if not rows or total <= 0: return m, []
    F = []; F_ = FLOORS; short = total < F_["SHORT_S"]
    cap = lambda v: min(99.0, max(0.0, float(v)))
    def add(part, severity, is_severe, a, b, i0, i1, what, mend):
        F.append((cap(severity), a, part, {"part": part, "severe": bool(is_severe),
                                           "text": f"{_t(a)} to {_t(b)}, {_rows_text(i0, i1)}: {what}; {mend}"}))
    whole = (1, len(rows))
    # SPEAKER
    for _k, a, b, what, mend in _speakers(x): add("SPEAKER", 5.0, True, a, b, *_rows_between(intervals, a, b), what, mend)
    # EMPTY
    e = m["EMPTY"]
    if e["share"] > F_["EMPTY_SHARE"] + 1e-9:
        idx = [i for i, f in enumerate(x["flags"]["EMPTY"]) if f]; a, b = (intervals[idx[0]][0], intervals[idx[-1]][1]) if idx else (0.0, total)
        add("EMPTY", e["share"] / F_["EMPTY_SHARE"], e["share"] > 1.5 * F_["EMPTY_SHARE"], a, b,
            *((idx[0] + 1, idx[-1] + 1) if idx else whole),
            f"nobody does anything in {e['share']:.0f} per cent of the film, over {F_['EMPTY_SHARE']:.0f} per cent",
            "give somebody in those pictures a deed that fits his words")
    for i, j in _runs(x["flags"]["EMPTY"]):
        a, b, d = intervals[i][0], intervals[j - 1][1], intervals[j - 1][1] - intervals[i][0]
        if d > F_["EMPTY_GAP_S"] + 1e-9:
            add("EMPTY", d / F_["EMPTY_GAP_S"], d > 1.5 * F_["EMPTY_GAP_S"], a, b, i + 1, j,
                f"nobody does anything for {d:.0f} s, over {F_['EMPTY_GAP_S']:.0f} s",
                "give one of them a deed that fits his words")
    # BIG
    g = m["BIG"]
    if g["per_minute"] < F_["BIG_PER_MIN"] - 1e-9:
        add("BIG", F_["BIG_PER_MIN"] / max(g["per_minute"], 1e-9), g["per_minute"] < F_["BIG_PER_MIN"] / 2, 0.0, total, *whole,
            f"only {g['per_minute']:.1f} big deeds a minute, under {F_['BIG_PER_MIN']:.0f} a minute",
            "put a big deed in (run, hit, push, throw, jump, dive, fall, panic, quarrel, pull hard or celebrate)")
    a, b = g["longest_without"]
    if b - a > F_["BIG_GAP_S"] + 1e-9:
        add("BIG", (b - a) / F_["BIG_GAP_S"], b - a > 1.5 * F_["BIG_GAP_S"], a, b, *_rows_between(intervals, a, b),
            f"no big deed for {b - a:.0f} s, over {F_['BIG_GAP_S']:.0f} s",
            "put one big deed in here (run, hit, push, throw, jump, dive, fall, panic, quarrel or celebrate)")
    # DEED_SOUND
    ds = m["DEED_SOUND"]
    if ds["rows"] and ds["share"] < F_["DEED_SOUND_SHARE"] - 1e-9:
        nos = [i for i, r in enumerate(rows) if x["flags"]["DEED"][i] and not str(r.get("sound") or "").strip()]
        a, b = (intervals[nos[0]][0], intervals[nos[-1]][1]) if nos else (0.0, total)
        add("DEED_SOUND", F_["DEED_SOUND_SHARE"] / max(ds["share"], 1e-9), ds["share"] < F_["DEED_SOUND_SHARE"] / 2, a, b,
            *((nos[0] + 1, nos[-1] + 1) if nos else whole),
            f"only {ds['share']:.0f} per cent of the {ds['rows']} deed rows have a sound, under {F_['DEED_SOUND_SHARE']:.0f} per cent",
            "lay a sound on the deed rows that have none")
    if short: return m, [o for _s, _a, _p, o in sorted(F, key=lambda z: (-z[0], z[1], z[2]))]
    # TOUCH
    if len(x["persons"]) >= 2:
        a, b = m["TOUCH"]["longest_without"]
        if b - a > F_["TOUCH_GAP_S"] + 1e-9:
            add("TOUCH", (b - a) / F_["TOUCH_GAP_S"], b - a > 1.5 * F_["TOUCH_GAP_S"], a, b, *_rows_between(intervals, a, b),
                f"nobody touches anybody for {b - a:.0f} s, over {F_['TOUCH_GAP_S']:.0f} s",
                "give them a touch here (comfort, a hug, give, take, stick, a stumble into each other or pulling against each other)")
    # CROWD
    if x["public"]:
        a, b = m["CROWD"]["longest_without"]
        if b - a > F_["CROWD_GAP_S"] + 1e-9:
            add("CROWD", (b - a) / F_["CROWD_GAP_S"], b - a > 1.5 * F_["CROWD_GAP_S"], a, b, *_rows_between(intervals, a, b),
                f"no crowd for {b - a:.0f} s in a film with a public place, over {F_['CROWD_GAP_S']:.0f} s",
                "put a crowd in the public place here (stand, walk_by, queue, sit, clap, laugh or point_at)")
    # CAMERA (by pictures, as the floor words it)
    c = m["CAMERA"]
    if c["rows_share"] < F_["CAMERA_SHARE"] - 1e-9:
        add("CAMERA", F_["CAMERA_SHARE"] / max(c["rows_share"], 1e-9), c["rows_share"] < F_["CAMERA_SHARE"] / 2, 0.0, total, *whole,
            f"the camera moves in only {c['rows_share']:.0f} per cent of the {len(rows)} pictures, under {F_['CAMERA_SHARE']:.0f} per cent",
            "move the camera on more pictures (push_in, follow, pull_back or round)")
    # PLACES
    for place, a, b, i0, i1 in x["place_runs"]:
        lim = F_["PLACE_FIRST_S"] if a < F_["PLACE_FIRST_END_S"] else F_["PLACE_LATER_S"]; d = b - a
        if d > lim + 1e-9:
            add("PLACES", d / lim, d > 1.5 * lim, a, b, i0, i1,
                f"one place ({place or 'nowhere'}) for {d:.0f} s, over {lim:.0f} s",
                f"leave {place or 'that place'} sooner, or change the place")
    # MOMENTS
    mo = m["MOMENTS"]
    if total > F_["MOMENTS_OVER_S"]:
        n = mo["number"]
        if n < F_["MOMENTS_MIN"]:
            add("MOMENTS", F_["MOMENTS_MIN"] / max(n, 1), n < F_["MOMENTS_MIN"] / 2, 0.0, total, *whole,
                f"only {n} big moments in a film over 5 minutes, under {F_['MOMENTS_MIN']}",
                f"name {F_['MOMENTS_MIN'] - n} more big moments, where the built silence and the hit can run")
        elif n > F_["MOMENTS_MAX"]:
            add("MOMENTS", n / F_["MOMENTS_MAX"], n > 1.5 * F_["MOMENTS_MAX"], 0.0, total, *whole,
                f"{n} big moments in a film over 5 minutes, over {F_['MOMENTS_MAX']}",
                "keep only the strongest big moments, so each one lands")
        a, b = mo["longest_without"]
        if b - a > F_["MOMENTS_GAP_S"] + 1e-9:
            add("MOMENTS", (b - a) / F_["MOMENTS_GAP_S"], b - a > 1.5 * F_["MOMENTS_GAP_S"], a, b, *_rows_between(intervals, a, b),
                f"no big moment for {b - a:.0f} s, over {F_['MOMENTS_GAP_S']:.0f} s",
                "name a big moment in here, so its built silence and hit run")
    # TONES and FACES
    tone, tsh = m["TONES"]["most"]
    if tone and tsh > F_["TONE_SHARE"] + 1e-9:
        idx = [i for i, r in enumerate(rows) if isinstance(r.get("line"), int) and 0 <= r["line"] < len(x["lines"]) and str((x["lines"][r["line"]] or {}).get("tone") or "").strip().lower() == tone]
        a, b = (intervals[idx[0]][0], intervals[idx[-1]][1]) if idx else (0.0, total)
        add("TONES", tsh / F_["TONE_SHARE"], tsh > 1.5 * F_["TONE_SHARE"], a, b, *((idx[0] + 1, idx[-1] + 1) if idx else whole),
            f"one tone ({tone}) takes {tsh:.0f} per cent of the spoken lines, over {F_['TONE_SHARE']:.0f} per cent",
            "vary the tones, so no one voice colour carries the whole film")
    face, fsh = m["FACES"]["most"]
    if face and fsh > F_["FACE_SHARE"] + 1e-9:
        idx = [i for i, r in enumerate(rows) if any(str(p.get("face") or "").strip().lower() == face for p in _people(r))]
        a, b = (intervals[idx[0]][0], intervals[idx[-1]][1]) if idx else (0.0, total)
        add("FACES", fsh / F_["FACE_SHARE"], fsh > 1.5 * F_["FACE_SHARE"], a, b, *((idx[0] + 1, idx[-1] + 1) if idx else whole),
            f"one face ({face}) takes {fsh:.0f} per cent of the people seen, over {F_['FACE_SHARE']:.0f} per cent",
            "vary the faces, so no one expression carries the whole film")
    return m, [o for _s, _a, _p, o in sorted(F, key=lambda z: (-z[0], z[1], z[2]))]


def faults(script, clock):
    """The floors this film breaks, plain sentences with the time and the row numbers, the worst first, each saying what would mend it."""
    _m, objs = _fault_objs(script, clock); return [o["text"] for o in objs]


def severe(script, clock):
    """The faults where a floor is missed by more than half: an at-least floor at under half its value, an at-most floor or a gap at over one and a half times it."""
    _m, objs = _fault_objs(script, clock); return [o["text"] for o in objs if o["severe"]]


def mend_text(script, clock, limit=12):
    """The faults for the rows writer's mend, at most `limit` of the worst (\"\" = none): the same tries as today, no new call is asked for them."""
    f = faults(script, clock)[:max(0, int(limit))]
    return "THE WHOLE LOOK\n" + "\n".join(f) if f else ""


def page(script, clock):
    """The whole look as a small text table for the film's log, then its faults."""
    m, objs = _fault_objs(script, clock); total = m["seconds"]; out = [f"WHOLE LOOK {total:.0f}s {m['rows']} pictures"]
    for k in PARTS:
        e = m[k]; a, b = e["longest_without"]
        out.append(f"{k} {e['share']:.0f}% without {_t(a)}-{_t(b)} {e['per_minute']:.1f}/min")
    ds = m["DEED_SOUND"]
    out.append(f"DEED_SOUND {ds['share']:.0f}% ({ds['with_sound']}/{ds['rows']} deed rows have a sound)")
    out.append(f"PLACES {m['PLACES']['number']} longest {m['PLACES']['longest']['place']} {_t(m['PLACES']['longest']['from'])}-{_t(m['PLACES']['longest']['to'])}")
    out.append("LIGHT " + " ".join(f"{k} {v:.0f}%" for k, v in sorted(m["LIGHT"]["shares"].items(), key=lambda z: (-z[1], z[0]))))
    mo = m["MOMENTS"]; a, b = mo["longest_without"]
    out.append(f"MOMENTS {mo['number']} longest without {_t(a)}-{_t(b)}")
    out.append("VOICES " + " ".join(f"{k} {v:.0f}%" for k, v in sorted(m["VOICES"]["shares"].items(), key=lambda z: (-z[1], z[0]))))
    out.append(f"TONES {m['TONES']['different']} most {m['TONES']['most'][0]} {m['TONES']['most'][1]:.0f}%")
    out.append(f"FACES {m['FACES']['different']} most {m['FACES']['most'][0]} {m['FACES']['most'][1]:.0f}%")
    u = unused(script)
    out.append("UNUSED " + " ".join(f"{k} {len(v)}" for k, v in u.items()))
    if objs:
        out.append(f"FAULTS {len(objs)}")
        out += [f"- {o['text']}" for o in objs]
    else: out.append("FAULTS none")
    return "\n".join(out)
