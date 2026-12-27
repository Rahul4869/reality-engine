"""The sound of a stage film under its voices: the rooms, the music, what each shot does, and its big moments (build, hush, blow). See docs/CURRENT/SYSTEM.md."""
# A MOMENT is a row of the paper's "moments": {"line", "word", "at", "build": [{"from", "to", "sound", "cut"}], "out_from", "out_to", "hit_sound", "face_from", "face_to"}. line + word = the word on which it lands, "at" = seconds after that
# word's start; no word = the END of the line; a line that is itself a silence = its start. from / to / out_from / out_to count from there, minus = before. The voices are never touched.
import re

import numpy as np

HUSH_DB, FALL_S, BACK_S = 24.0, 0.33, 0.045      # the deep hush: everything around drops so far, so fast, and is back so fast; counted on 23 films, 27 Dec 2026
BREATH_DB = 15.0                                 # counted on 23 films, 27 Dec 2026: every other big moment's hush is only this deep
DEEP_OUT_S, BREATH_OUT_S = (1.2, 2.5), (0.5, 0.9)      # counted on 23 films, 27 Dec 2026: the deep hush's seconds, and a breath's
ROOM_UP_DB = 6.0                                 # counted on 23 films, 27 Dec 2026: under a breath the room's own sound stays this many dB up from there
SHORT_DEEP_MAX_S, SHORT_S = 1.2, 120.0           # counted on 23 films, 27 Dec 2026: in a Short no deep hush is longer than this; under this many seconds a film is a Short here
BUILD_PEAK, BUILD_LOW = 0.30, 0.08               # a build's loudest moment on the bed's scale, and what share of it it begins with
TOUCH_DB, WEIGHT, WEIGHT_S, WEIGHT_G = 4.0, "thud_soft", 0.010, 0.55      # a touch is so much softer than a blow; a blow's weight: a low soft thump, so long after it, so loud beside it
BLOWS = r"slap|bang|slam|door|thud|crash|knock|break|brake|stamp|hit|fall|crack|gong|explosion|thunder"
ROOM_G, STEP_S, STEP_DB = 0.45, 0.013, 1.5       # a room beside the music; sounds that repeat never fall alike
OPENING_SAME_S = 1.0            # kept name for the hand-typed opening slap; the one list in bed now holds it within SAME_S like every other sound
SAME_S, HUSH_BLOW_S = 1.2, 0.5  # the same sound within this long is laid once; a deed hit this long before its moment's blow (or inside its deep hush) is the blow
LAST = {"notes": [], "plan": [], "laid": []}      # what the last bed() did: one short note per mend, the one list of the sounds laid, and the laid seconds returned
OPENING = "slap"                                 # counted on 23 films, 27 Dec 2026: no longer laid on every film's first frame; only a film typed by hand whose first moment names it keeps it (see bed)
OPENING_BODY_S, OPENING_BODY_G = 0.015, 0.0875   # the opening slap's body: a low thud this long after it, at this share of HIT_PEAK (measured on the recordings: about +3 dB at 120..300 Hz over the first 80 ms, ringing longer, the peak unchanged)
ROOM = {"airport": "cafe", "bathroom": "kitchen", "bedroom": "living_room", "bus": "bus", "canteen": "cafe", "car": "bus", "classroom": "office", "coffee": "cafe", "field": "garden", "hall": "living_room", "hill": "mountain_wind", "hospital": "office",
        "kitchen": "kitchen", "livingroom": "living_room", "mayor": "office", "office": "office", "park": "park", "restaurant": "cafe", "rooftop": "mountain_wind", "runway": "mountain_wind", "shop": "cafe", "square": "street", "street": "street"}  # the stage's places by our recorded rooms; a hospital room is the quiet office hum, the nearest we have
OUTSIDE = ("field", "hill", "park", "rooftop", "runway", "square", "street")

def _plain(w): return "".join(c for c in str(w or "").lower() if c.isalnum())

def _same_sound(a, b):
    """Are two sound names the same sound heard: the same name, or one family (slap/smack, a door's slam/bang, crash/pots/plates, thud/fall, a small table, knocks)?"""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower()
    if not a or not b: return False
    if a == b: return True
    def any_of(n, ws): return any(w in n for w in ws)
    door = lambda n: n in ("door_slam", "slam", "bang", "door")      # shutting: a creak, a lock or a handle is another sound
    if "drip" in a or "drip" in b: return False                        # a drip on a table is no bang on it
    a, b = (("" if n in ("waterfall", "icecream_fall") else n) for n in (a, b))      # nothing that lands like a thud
    return bool((any_of(a, ("slap", "smack")) and any_of(b, ("slap", "smack"))) or (door(a) and door(b)) or (any_of(a, ("crash", "pots", "plate")) and any_of(b, ("crash", "pots", "plate"))) or (any_of(a, ("thud", "fall")) and any_of(b, ("thud", "fall"))) or ("knock" in a and "knock" in b) or ("table" in a and any_of(b, ("bang", "thud", "fall", "table"))) or ("table" in b and any_of(a, ("bang", "thud", "fall", "table"))))

def _repeat(name):
    """What repeats on purpose and stays: "knock" (up to four close together), "repeat" (steps, a ringing phone or alarm, rain, engines, applause, a crowd), else ""."""
    n = str(name or "").lower()
    if "knock" in n: return "knock"
    return "repeat" if any(w in n for w in ("step", "ring", "alarm", "rain", "applause", "crowd", "motor", "engine", "doorbell")) else ""

def moments(script):
    """The big moments of a film: the writer keeps them in its paper, a script typed by hand may carry them itself."""
    return [m for m in script.get("moments") or (script.get("paper") or {}).get("moments") or [] if isinstance(m, dict)]

def lands(m, clock):
    """The second on which a moment lands, or None: its line or its word is not in the film."""
    try:
        ln, w = clock["lines"][int(m["line"])], m.get("word"); words = clock["words"]; a, b = int(ln["first"]), int(ln["last"])
        if isinstance(w, str) and w.strip() and not w.strip().isdigit():      # the word itself, as the writer names it; one the voice's clock spells otherwise: the line's end (comicwrite.moments_at does the same)
            t = next((words[k]["t0"] for k in range(a, b + 1) if _plain(words[k].get("w")) == _plain(w)), words[b]["t1"])
        elif w not in ("", None):
            if not 0 <= int(w) <= b - a: return None
            t = words[a + int(w)]["t0"]
        else: t = words[a]["t0"] if a == b and not str(words[a].get("w") or "").strip() else words[b]["t1"]
        return round(float(t) + float(m.get("at") or 0), 3)
    except (KeyError, IndexError, TypeError, ValueError): return None

HELD_LEAST = 0.2                # a held picture shorter than this is none

def held(script, clock):
    """[[from, to]] film seconds of the pictures held whole: the face of each big moment (face_from to face_to, counted from its blow), until somebody in the film speaks (the narrator moves no mouth)."""
    who = [(float(clock["words"][k]["t0"]), float(clock["words"][k]["t1"])) for l in clock["lines"] if l.get("who") for k in range(int(l["first"]), int(l["last"]) + 1) if str(clock["words"][k].get("w") or "").strip()]; out = []
    for m in moments(script):
        h = lands(m, clock)
        try: a, b = h + float(m["face_from"]), h + float(m["face_to"])
        except (KeyError, TypeError, ValueError): continue
        a = max([a] + [e for s, e in who if s < a < e]); b = min([b] + [s for s, _e in who if s >= a])
        if b - a >= HELD_LEAST - 1e-9: out.append([round(a, 3), round(b, 3)])
    return out

def _lines_of(script):
    if not isinstance(script, dict): return []
    lines = script.get("lines") or (script.get("paper") or {}).get("lines") or []
    return lines if isinstance(lines, list) else []


def deep_index(ms, lines=()):
    """The index of the one deep moment: the moment on the last climb's \"out\" line, else the last moment (filmlaws.deep_moment); None = none."""
    try:
        from whatifs import filmlaws as FL
        return FL.deep_moment(ms, lines)
    except Exception: return len(ms) - 1 if ms else None


def hush_window(h, m, is_deep, short=False):
    """(from, to) in film seconds code actually plays for a moment at h: a longer written hush is shortened to its range (keeping out_to), never refused."""
    a, b = h + float(m.get("out_from") or 0), h + float(m.get("out_to") or 0)
    hi = (SHORT_DEEP_MAX_S if short else DEEP_OUT_S[1]) if is_deep else BREATH_OUT_S[1]
    return (max(a, b - hi), b) if b - a > hi else (a, b)


def hush(at, n, deep=None, short=False, room=False):
    """The gain of everything around, sample by sample: counted on 23 films, 27 Dec 2026, ONE moment is deep (HUSH_DB, shortened to DEEP_OUT_S; in a Short to SHORT_DEEP_MAX_S) and every other is a breath (BREATH_DB, BREATH_OUT_S), down in FALL_S from its played from, back in BACK_S from its played to. `deep` is the index into `at` (None = the last, <0 = none); `room` = the room's own gain, ROOM_UP_DB up from there."""
    from whatifs.storysound import _SR
    d = np.zeros(n); t = np.arange(n) / _SR
    for k, (h, m) in enumerate(at):
        is_deep = (k == deep) if deep is not None else k == len(at) - 1
        a, b = hush_window(h, m, is_deep, short)
        db = (HUSH_DB if is_deep else BREATH_DB) - (ROOM_UP_DB if room else 0.0)
        if b - a > FALL_S: d = np.maximum(d, np.interp(t, [a, a + FALL_S, b, b + BACK_S], [0.0, db, db, 0.0]))
    return 10 ** (-d / 20)

def build(out, h, m):
    """What grows before a moment: the scene's own sound (a recording we have), from BUILD_LOW to BUILD_PEAK, cut dead at its end when its row says so."""
    from whatifs import storysound as SS
    for b in m.get("build") or []:
        a, e, x = h + float(b.get("from") or 0), h + float(b.get("to") or 0), SS._rec(str(b.get("sound") or "")); n = int((e - a) * SS._SR)
        if x is None or n < SS._SR // 10 or a < 0: continue
        y = np.resize(x, n) * BUILD_PEAK * (BUILD_LOW + (1 - BUILD_LOW) * np.linspace(0, 1, n) ** 1.6); k = min(n, int((0.006 if b.get("cut") else 0.15) * SS._SR)); y[-k:] *= np.linspace(1, 0, k); SS._put(out, a, y)

def blow(out, h, m):
    """The sound on which a moment lands: a blow with its weight, or a touch. Returns its name, "" = none."""
    from whatifs import storysound as SS
    name = str(m.get("hit_sound") or "").strip(); x = SS._rec(name) if name else None
    if x is None: return ""
    hard = re.search(BLOWS, name); SS._put(out, h, x, SS.HIT_PEAK * (1 if hard else 10 ** (-TOUCH_DB / 20))); w = SS._rec(WEIGHT) if hard else None
    if w is not None: SS._put(out, h + WEIGHT_S, w, SS.HIT_PEAK * WEIGHT_G)
    return name

def _body_name():
    """The hand-typed opening slap's body, chosen by the words of our recordings' list: the first whose "what" says thud, else knock, else the blows' weight."""
    from whatifs import storysound as SS
    try: lib = SS.library()
    except Exception: return WEIGHT
    for word in ("thud", "knock"):
        got = sorted(n for n, x in lib.items() if word in str(x.get("what") or "").lower())
        if got: return got[0]
    return WEIGHT

def _hand_slap(script):
    """A film typed by hand (its moments stand on the script itself, not in its paper) whose first moment names \"slap\": True (counted on 23 films, 27 Dec 2026, it alone keeps the first-frame slap)."""
    top = script.get("moments") if isinstance(script, dict) else None
    first = top[0] if isinstance(top, list) and top and isinstance(top[0], dict) else {}
    return str(first.get("hit_sound") or "").strip().lower() == OPENING


def _opening(out):
    """A hand-typed film's opening slap on its first frame, with its body under it (OPENING_BODY_S later); counted on 23 films, 27 Dec 2026, no other film gets it. Returns its name, "" = none."""
    from whatifs import storysound as SS
    x = SS._rec(OPENING)
    if x is None: return ""
    SS._put(out, 0.0, x, SS.HIT_PEAK); w = SS._rec(_body_name())
    if w is not None: SS._put(out, OPENING_BODY_S, w, SS.HIT_PEAK * OPENING_BODY_G)
    return OPENING

def _room(r):
    """The room's words of a shot, "" = a card or a place without one."""
    p = str(r.get("place") or ""); light = r.get("light")
    if r.get("kind") != "scene" or p not in ROOM: return ""
    return "rain" if p in OUTSIDE and light == "rain" else "night_street" if p in ("street", "square") and light == "night" else ROOM[p]

def _room_runs(rows, sp):
    """[[first frame, frame after the last, room word]] the places run in, a card keeping the room it stands in."""
    runs = []
    for r, (a, b) in zip(rows, sp):
        w = _room(r)
        if runs and (not w or runs[-1][2] == w): runs[-1][1] = b
        elif w: runs.append([a, b, w])
    return runs

def rooms(rows, sp, n, rng):
    """The places as one hears them, each from its first shot to the next place; a card between two shots keeps the room it stands in."""
    from whatifs import storysound as SS
    from whatifs.comicfilm import FPS
    out = np.zeros(n); runs = _room_runs(rows, sp)
    for a, b, w in runs:
        i, j = int(a / FPS * SS._SR), min(n, int(b / FPS * SS._SR)); x = SS.room(w, j - i, rng) if j - i > 100 else None
        if x is not None: k = min(len(x) // 2, int(0.03 * SS._SR)); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); out[i:j] += x * ROOM_G
    return out

def bed(script, clock, total, fid, path, rate, music, plain=()):
    """The bed of a stage film, written at `rate`: music(n) = n samples of its music. `plain` = the numbers of the moments that stay plain (the film is mixed twice and heard blind). Returns [[seconds, name]] of the sounds laid; LAST["plan"] is the one list planned before mixing and LAST["notes"] one short note per mend."""
    import soundfile as sf
    from whatifs import comicshots as CS, storysound as SS
    from whatifs.comicfilm import FPS, SOUND_PEAK
    LAST.update(notes=[], plan=[], laid=[])
    n = max(2, int(total * SS._SR)); rows = script["rows"]; sp = CS.spans(rows, clock, FPS); rng = SS._rng(fid, "stage")
    from whatifs import score as SC
    room_wave = rooms(rows, sp, n, rng)
    if SC.on(script, total):      # a long film: scored music part by part in place of the one mood (whatifs/score.py); the rooms stay under it
        y, music_laid = SC.wave(script, clock, total, fid); y = np.asarray(y, dtype=np.float64)[:n]; y = np.pad(y, (0, max(0, n - len(y)))); laid = list(music_laid)
    else:
        y = np.asarray(music(n), np.float64)[:n]; y = np.pad(y, (0, n - len(y))); laid = []
    hand_slap = _hand_slap(script) and 0 not in plain      # a plain mix leaves that moment (and its slap) out whole; counted on 23 films, 27 Dec 2026: no slap is laid on every film's first frame, only this hand-typed one keeps it
    every = moments(script); deep_all = deep_index(every, _lines_of(script))
    at, deep_at = [], -1
    for i, m in enumerate(every):
        if i in plain: continue
        h = lands(m, clock)
        if h is None: continue
        if i == deep_all: deep_at = len(at)
        at.append((h, m))
    short = total < SHORT_S or str(script.get("kind") or "").strip().lower() == "short"
    deeds = []      # the one list, before anything is laid: opening, deeds and moments, then rooms and builds
    for r, (a, b) in zip(rows, sp):
        name = str(r.get("sound") or "").strip(); x = SS._rec(name) if name else None
        if x is None: continue
        t = round((a / FPS + (CS.hit_at(r, (b - a) / FPS) or 0.0)) * FPS) / FPS
        deeds.append({"t": t, "name": name, "whence": "deed", "kept": True, "rescued": False, "x": x, "gain": SOUND_PEAK, "put_t": t})
    hits = []
    for k, (h, m) in enumerate(at):
        name = str(m.get("hit_sound") or "").strip()
        if name and SS._rec(name) is not None: hits.append({"t": h, "name": name, "whence": "moment", "at": k, "kept": True, "gain": SS.HIT_PEAK if re.search(BLOWS, name) else SS.HIT_PEAK * 10 ** (-TOUCH_DB / 20)})
    opening = {"t": 0.0, "name": OPENING, "whence": "opening", "kept": True, "gain": SS.HIT_PEAK} if hand_slap else None
    notes = []; at_adj = list(at); claimed = set()
    for d in sorted(deeds, key=lambda e: e["t"]):
        if _repeat(d["name"]): continue
        if opening is not None and abs(d["t"] - opening["t"]) <= SAME_S + 1e-9 and _same_sound(d["name"], opening["name"]): continue      # the opening already is this deed's sound; the dedup below notes the one mend
        best = None
        for k, (h, m) in enumerate(at):
            if k in claimed or not _same_sound(d["name"], m.get("hit_sound")): continue
            a, b = hush_window(h, m, k == deep_at, short)
            deep_in = k == deep_at and a - 1e-9 <= d["t"] <= b + 1e-9
            if deep_in or -1e-9 <= h - d["t"] <= HUSH_BLOW_S + 1e-9:
                key = (0 if deep_in else 1, h - d["t"])
                if best is None or key < best[0]: best = (key, k, h)
        if best is None: continue
        _key, k, h = best; claimed.add(k); d["rescued"] = True; at_adj[k] = (d["t"], at[k][1])      # the deed is the blow: its moment's hush and build move to it, and the blow is laid there after the hush, never swallowed
        for e in hits:
            if e["at"] == k: e["kept"] = False; e["by"] = d
        notes.append(f"sound once: {d['name']} at {d['t']:g}s is the blow at {h:g}s: hush ends at {d['t']:g}s, laid once")
    kept = []; noted = set()
    for e in ([opening] if opening else []) + sorted(deeds, key=lambda e: e["t"]) + sorted(hits, key=lambda e: e["t"]):
        if not e["kept"]: continue
        rep = _repeat(e["name"])
        if rep == "knock" and sum(1 for q in kept if _repeat(q["name"]) == "knock" and abs(e["t"] - q["t"]) <= SAME_S + 1e-9) >= 4:
            e["kept"] = False
            if "knock" not in noted: noted.add("knock"); notes.append(f"sound once: {e['name']} at {e['t']:g}s is past four knocks: not laid")
            continue
        if rep: kept.append(e); continue
        blocker = next((q for q in kept if abs(e["t"] - q["t"]) <= SAME_S + 1e-9 and _same_sound(e["name"], q["name"])), None)
        if blocker is None: kept.append(e); continue
        if e["whence"] == "deed": e["into"] = blocker
        elif e["whence"] == "moment" and blocker["whence"] == "deed": e.setdefault("by", blocker)
        if id(blocker) not in noted:
            e["kept"] = False; noted.add(id(blocker)); notes.append(f"sound once: {e['name']} at {e['t']:g}s is {blocker['name']} at {blocker['t']:g}s: laid once at {blocker['t']:g}s")      # opening first, then a deed at its seen contact, else a moment's hit: the one laid sound; one note no matter how many copies the cluster held
        else: e["kept"] = False
    for e in hits:      # A MOMENT'S HIT KEEPS ITS FORCE: a deed that is the same sound as it gives it the time only; the moment's blow (its weight too) is laid there once, the deed's own copy not
        d = e.get("by")
        while d is not None and d.get("into") is not None: d = d["into"]
        if d is None or d["whence"] != "deed" or not d["kept"]: continue
        d["kept"] = False; e["kept"] = True; e["t"] = d["t"]
    last = ""
    for d in deeds:
        if not d["kept"]: continue
        g = 10 ** (rng.uniform(-STEP_DB, STEP_DB) / 20) if d["name"] == last else 1.0; d["gain"] = SOUND_PEAK * g; d["put_t"] = max(0.0, d["t"] + (rng.uniform(-STEP_S, STEP_S) if d["name"] == last else 0.0)); last = d["name"]
    plan = ([{"t": opening["t"], "name": opening["name"], "whence": "opening", "gain": opening["gain"]}] if opening is not None and opening["kept"] else []) + [{"t": d["t"], "name": d["name"], "whence": "deed", "gain": d["gain"]} for d in deeds if d["kept"]] + [{"t": e["t"], "name": e["name"], "whence": "moment", "gain": e["gain"]} for e in hits if e["kept"]] + [{"t": round(a / FPS, 3), "name": w, "whence": "room", "gain": ROOM_G} for a, _b, w in _room_runs(rows, sp)]
    for h, m in at_adj:
        for b in m.get("build") or []:
            try: a, e2 = h + float(b.get("from") or 0), h + float(b.get("to") or 0)
            except (TypeError, ValueError, AttributeError): continue
            if SS._rec(str(b.get("sound") or "")) is None or int((e2 - a) * SS._SR) < SS._SR // 10 or a < 0: continue
            plan.append({"t": round(a, 3), "name": str(b.get("sound") or ""), "whence": "effect", "gain": BUILD_PEAK})
    plan.sort(key=lambda e: e["t"]); LAST.update(notes=notes, plan=plan, laid=[])
    if opening is not None: laid.append([0.0, OPENING])
    for d in deeds:
        if d["kept"]: laid.append([round(d["t"], 2), d["name"]])
    for e in hits:
        if e["kept"]: laid.append([round(e["t"], 2), e["name"]])
    for d in deeds:
        if d["kept"] and not d["rescued"]: SS._put(y, d["put_t"], d["x"], d["gain"])
    y = y * hush(at_adj, n, deep_at, short) + room_wave * hush(at_adj, n, deep_at, short, room=True)      # the room's own sound stays ROOM_UP_DB up from the hush
    if opening is not None: _opening(y)
    for d in deeds:
        if d["kept"] and d["rescued"]: SS._put(y, d["put_t"], d["x"], d["gain"])
    blown = {e["at"]: e["t"] for e in hits if e["kept"]}
    for k, (h, m) in enumerate(at_adj):
        build(y, h, m)
        if k in blown: blow(y, blown[k], m)
    if rate != SS._SR: y = np.interp(np.linspace(0, n - 1, int(n * rate / SS._SR)), np.arange(n), y)
    sf.write(path, y.astype(np.float32), rate); out = sorted(laid, key=lambda x: x[0]); LAST.update(notes=notes, plan=plan, laid=out); return out
