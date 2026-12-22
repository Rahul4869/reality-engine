"""The flat 2D look of a long video (cell LONG_LOOK): which film gets it, the closed list of what a picture may hold, and the code that turns the Director's list into pictures that show every line. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, re
from whatifs.core import S, FAKE, log, scrub

FORMATS_2D = ("F1", "F3")          # the courtroom (F2) needs its cast drawn: never in this look (ruling 1.7)
CAMERAS = {"far": "the whole place, the figure small in it", "wide": "the place with the figure and the thing", "mid": "the figure from the waist up beside the thing",
           "close": "the figure's face", "object": "the thing alone, large, nobody in the picture"}
WHO = {"you": "our figure, the viewer", "neighbour": "a neighbour alone", "two": "our figure and a neighbour", "crowd": "our figure among neighbours", "nobody": "nobody"}
VALUES = {"light": "1 = day, 0 = no Sun", "water": "0 = dry, 1 = up to the neck; on the beach 1 = the sea at your feet, 0 = the sea gone", "weight": "0 = usual, 1 = crushed", "cold": "0 = usual, 1 = frozen"}
FIELDS = ("thing", "where", "place", "who", "pose", "face", "prop", "camera", "side", "chip", "big", "values", "was", "at", "band")
PIECE_MIN_S = 1.05         # no picture is shorter: under it a run of tiny lines would flash (and three changes in two seconds are too many: check visual_change)
BIG_WORDS = 5              # large type holds at most this many words
PALETTE = "warm coral, sun yellow, teal, violet and cream on deep indigo"
LOOK_WORDS = f"flat vector illustration, simple bold shapes, clean edges, calm empty foreground, {PALETTE}, no people, no characters, no text, no letters"      # the words a bought back is asked for with, in place of every other look
SHEET = 12                 # finished pictures on one sheet of the eye (ruling 1.5)
_WEAK = {"time", "second", "light", "day", "air", "call", "test", "power", "charge", "cost", "think", "die", "drop", "watch", "ground", "outside", "wall", "floor", "everyone", "nobody", "human", "world", "water", "night", "eat", "grow",
         "burn", "message", "data", "machine", "minute", "hour", "home", "class", "people", "shock", "pole", "wave", "star", "story", "history", "minute", "heat", "cold", "wind", "noon"}      # words a line often says without meaning the thing
_STOP = set("a an and are as at be been but by can did do does for from had has have he her here him his how i if in into is it its just like me more my no not now of off on one only or our out over she so some than that the their them then there "
            "these they this those to too under until up us very was we were what when where which who why will with would you your yours youre dont its thats as".split())
_NUMW = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_NUMW.update({w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}); _NUMW.update(hundred=100, thousand=1000, million=10 ** 6, billion=10 ** 9)
# where a thing is at home when the Director names no place of ours (the first one the film has used least)
NEAR = {"sun": ("sky", "street", "desert", "space"), "moon": ("sky", "space", "city"), "earth": ("space",), "satellite": ("space",), "rocket": ("space", "field", "desert"), "meteor": ("space", "desert", "city"), "telescope": ("sky", "city", "mountain"),
        "cup": ("kitchen", "room", "street"), "food": ("kitchen", "room"), "candle": ("room", "kitchen", "cave"), "bulb": ("room", "city", "street", "lab"), "thermometer": ("street", "ice", "lab", "room"), "clock": ("room", "street", "classroom"),
        "fire": ("cave", "field", "street", "mountain"), "boat": ("sea", "beach"), "fish": ("deep", "sea"), "heart": ("body", "lab"), "brain": ("body", "lab", "classroom"), "bone": ("body", "lab"), "germ": ("body", "lab"), "car": ("road", "street", "city"),
        "bridge": ("sea", "city", "road"), "scale": ("room", "lab"), "tree": ("field", "mountain", "sky"), "cloud": ("sky", "field", "city"), "phone": ("room", "street", "city"), "screen": ("lab", "room", "classroom"), "book": ("classroom", "room"),
        "bird": ("sky", "beach", "field"), "plant": ("field", "room", "kitchen"), "bottle": ("kitchen", "desert", "street"), "battery": ("lab", "room"), "bolt": ("sky", "city", "field"), "magnet": ("lab", "classroom"), "coin": ("city", "street"),
        "calendar": ("room", "classroom", "kitchen"), "door": ("room", "street"), "window": ("room", "kitchen"), "bed": ("room",), "stone": ("mountain", "desert", "cave"), "atom": ("lab", "space", "classroom"), "plane": ("sky", "city"), "train": ("city", "cave", "field"),
        "umbrella": ("beach", "street"), "gear": ("lab", "cave"), "drop": ("kitchen", "sky", "ice"), "egg": ("kitchen", "field"), "house": ("street", "field", "mountain"), "box": ("room", "street"), "skull": ("cave", "desert", "body"), "volcano": ("mountain", "desert"),
        "dinosaur": ("field", "desert", "mountain"), "people": ("street", "city", "field"), "tank": ("road", "desert", "field")}
ROUND = ("street", "room", "kitchen", "city", "field", "sky", "lab", "beach", "mountain", "classroom", "road", "cave", "ice", "desert", "sea", "stage")

def _kit():
    from whatifs import flatkit as K          # skia-python stands behind this one line: a job with a hand-written pip line never reaches it (tests/test_job_imports.py)
    return K

def on(ep=None, fmt=None):
    """Is a NEW film made in the flat look? The cell LONG_LOOK says flat2d, it is not a Short, and its format is not the courtroom."""
    if str(S("LONG_LOOK") or "").strip().lower() != "flat2d": return False
    return not str(ep or "").upper().startswith("SH") and (not fmt or fmt in FORMATS_2D)

def is_flat(d): return bool(isinstance(d, dict) and d.get("look") == "flat2d")          # a film's own mark, set once in its plan: later stages and checks ask this, never the cell

_ASKS = re.compile(r"\?|^(who|whom|whose|what|why|how|when|where|which)\s+(is|are|was|were|do|does|did|can|could|would|will|should|happens|happened|if)\b", re.I)
def asks(name):
    """Is this chapter's name a question? (Its question mark may be cut off: a name holds 40 letters.)"""
    return bool(_ASKS.search(str(name or "").strip()))

def plain_chapters(chs):
    """A chapter named with a question is named by its number: a question on the list gives the answer's place away and reads as a lesson."""
    return [(t, f"Part {k + 1}" if asks(n) else n) for k, (t, n) in enumerate(chs)]

def chapters_of(units, d):
    """The lines that open a chapter (a beat of the script), from the film's beat map: there the place is new."""
    at = [float(b[0]) for b in (d or {}).get("beat_map") or [] if isinstance(b, (list, tuple)) and b]
    return tuple(sorted({next((i for i, u in enumerate(units) if float(u.get("start") or 0) >= t - 0.06), len(units)) for t in at} - {0, len(units)}))

def dress(d, plan, ep=None):
    """A new film takes its look ONCE, with its plan: the mark in its draw, and no clip, no living second, the backs as its whole picture budget."""
    if not on(ep, d.get("format")): return
    d["look"] = "flat2d"; d["stills"] = plan["stills"] = max(0, S("FLAT_PLATES_MAX", int))
    for x in (d, plan): x["kling"] = x["living"] = 0; x.pop("living_s", None)
    d.pop("moving", None); log(f"this film is drawn in the flat 2D look: at most {d['stills']} bought backs, no clip", episode=ep)

def cost_lines(plan_inr, look_inr):
    """What only a drawn film pays, as lines of the one cost model (which reads the two price cells): the Director's longer list and the eye on every sheet of finished pictures."""
    from whatifs.costguard import _line, TEXT
    sec = S("RUNTIME_MAX_SEC", float); n = min(sec, 60) / max(1.2, S("FLAT_PIECE_SEC_FIRST", float)) + max(0.0, sec - 60) / max(1.5, S("FLAT_PIECE_SEC", float))
    return [_line("flat_plan", "the Director's longer list: every picture of a drawn film named from the closed list", 1, plan_inr, "ai_writing", "", None, {t: None for t in TEXT}),
            _line("flat_eye", f"one look at every sheet of {SHEET} finished pictures", -(-n // SHEET), look_inr, "ai_writing", "", None, {"vision": None})]

def ready():
    """'' when this machine can draw the look, else why not in plain words. Asked before the first paid call of a film: a film is never made in the look he
    turned down because a package was missing."""
    try:
        K = _kit(); a = K.still({"place": "stage", "who": "you", "big": "OK", "chip": "1"}, None, 0.5, 1.0, size=(64, 36))
        if a.std() < 1: return "the drawing kit drew an empty picture"
        miss = [f for f in K.FONTS.values() if not os.path.exists(f)]
        if miss and not FAKE: return f"the lettering is not on this machine ({', '.join(os.path.basename(f) for f in miss)})"
        return ""
    except Exception as e: return f"the drawing kit does not run on this machine ({scrub(e)[:140]})"

# ------------------------------------------------------------------ the vocabulary, printed from the kit's own tables
def rules():
    K = _kit(); names = lambda t: "; ".join(f"{n}" + (f" ({', '.join(r['says'][:4])})" if isinstance(r, dict) and r.get("says") else "") for n, r in t.items())
    return ("PLACES: " + names(K.PLACES) + ".\nPROPS (things): " + names(K.PROPS) + ".\nPOSES: " + ", ".join(K.POSES) + ".\nFACES: " + ", ".join(K.FACES)
            + ".\nCAMERA: " + "; ".join(f"{k} = {v}" for k, v in CAMERAS.items()) + ".\nWHO: " + "; ".join(f"{k} = {v}" for k, v in WHO.items()) + ".\nVALUES (numbers from 0 to 1): " + "; ".join(f"{k}: {v}" for k, v in VALUES.items()) + ".")

# ------------------------------------------------------------------ words
def _toks(s): return re.findall(r"[a-z]+|\d[\d,]*(?:\.\d+)?", str(s or "").lower().replace("'", ""))
def _num(w):
    if w[0].isdigit():
        try: return float(w.replace(",", ""))
        except ValueError: return None
    return float(_NUMW[w]) if w in _NUMW else None
def _stems(w): return [w] + ([w[:-1]] if w.endswith("s") else []) + ([w[:-2]] if w.endswith(("es", "ed")) else []) + ([w[:-3] + "y"] if w.endswith("ies") else []) + ([w[:-3], w[:-3] + "e"] if w.endswith("ing") else []) + ([w[:-1]] if w.endswith("ed") else [])
_SAYS = {}
def _says():
    if not _SAYS:
        K = _kit()
        for kind, t in (("place", K.PLACES), ("prop", K.PROPS)):
            for n, r in t.items():
                for w in (*r["says"], n): _SAYS.setdefault(w, (kind, n))
    return _SAYS
_NOT = {("power", "plant"), ("nuclear", "plant"), ("light", "house"), ("coffee", "table"), ("brain", "drain"), ("sea", "level"), ("fire", "station"), ("green", "house")}      # two words that name another thing than the second one alone
def lookup(thing):
    """('place' | 'prop', name) of the kit for a thing named in words ("fishing boat" -> boat), or None: then a picture is bought for it."""
    t = _toks(thing); says = _says()
    if len(t) > 1 and any((t[-2], x) in _NOT for x in _stems(t[-1])): return None
    for w in reversed(t):
        for x in _stems(w):
            if x in says and x != "stage": return says[x]
        if w not in _STOP: return None          # "boat trailer" is not a boat: only the last word names the thing
    return None
def found(line):
    """The kit's words a line says, the sure ones first: [(the word as the line says it, (kind, name))]. A weak word (light, time, ocean FLOOR) counts only
    in a line that has no sure one."""
    out = []; says = _says(); t = _toks(line)
    for j, w in enumerate(t):
        if w in ("times", "fishing") or (j and any((t[j - 1], x) in _NOT for x in _stems(w))): continue                            # "10 times gravity" shows no clock, a fishing boat no fish
        hit = next((x for x in _stems(w) if x in says and x != "stage"), None)
        if hit and not any(o[1] == says[hit] for o in out): out.append((w, says[hit], hit in _WEAK))
    return [(w, k) for w, k, weak in out if not weak] or [(w, k) for w, k, _ in out]
def own_words(line, most=4):
    """The few words of the line that carry it, in its own order: what stands in large type when the line has nothing to show."""
    w = re.findall(r"[A-Za-z0-9][A-Za-z0-9',.%-]*", str(line or "")); w = [x.strip(".,'-") for x in w if x.strip(".,'-")]
    if not w: return ""
    score = lambda x: 0 if x.lower().replace("'", "") in _STOP else 1 + 0.1 * min(8, len(x)); best = max(((sum(score(x) for x in w[a:a + n]) - 0.45 * n, a, n) for n in range(1, min(most, len(w)) + 1) for a in range(len(w) - n + 1)), key=lambda o: (round(o[0], 3), o[1]))
    return " ".join(w[best[1]:best[1] + best[2]]).upper()
def said(text, line):
    """Is every word and number of a label in the line? 8 and 'eight' are the same number (the rule of scenes.py: nothing is drawn that the voice does not say)."""
    lt = _toks(line); nums = {v for v in (_num(w) for w in lt) if v is not None}; have = set(lt) | {x for w in lt for x in _stems(w)}
    for w in _toks(text):
        v = _num(w)
        if v is not None:
            if v not in nums: return False
        elif w not in have and not any(x in have for x in _stems(w)): return False
    return bool(_toks(text))

# ------------------------------------------------------------------ one picture of the Director, made safe
def _pick(v, table, d): v = str(v or "").strip().lower().replace(" ", "_"); return v if v in table else d
_DARK = re.compile(r"\b(?:(?:goes|go|went|turns|turned|is|are|was|pitch|total(?:ly)?|completely) (?:black|dark)|darkness|blackout|in the dark|at night|midnight)\b", re.I)      # a line that says it is dark

def clean(scene, line):
    """{thing, where, place, who, pose, face, prop, camera, side, chip, big, values}: what is not in the vocabulary is dropped, a number or a word the line does
    not say is never lettered, a value is held between 0 and 1. A thing that is not in the line takes its place and prop with it (they show another line)."""
    K = _kit(); s = scene if isinstance(scene, dict) else {}; t = " ".join(_toks(s.get("thing"))); mine = bool(t) and re.search(r"\b" + re.escape(t) + r"\b", " ".join(_toks(line))) is not None
    o = {"thing": t if mine else "", "place": _pick(s.get("place"), K.PLACES, "") if mine else "", "prop": _pick(s.get("prop"), K.PROPS, "") if mine else "", "who": _pick(s.get("who"), WHO, "you"), "pose": _pick(s.get("pose"), K.POSES, "stand"), "face": _pick(s.get("face"), K.FACES, "smile"),
         "camera": _pick(s.get("camera"), CAMERAS, "wide"), "side": _pick(s.get("side"), K.SIDES, ""), "where": " ".join(re.findall(r"[A-Za-z-]+", str(s.get("where") or ""))[:12]) if mine else ""}
    k = lookup(t) if mine else None
    if k: o[k[0]] = k[1]
    big = " ".join(re.findall(r"[A-Za-z0-9][A-Za-z0-9',.:%-]*", str(s.get("big") or ""))); o["big"] = big.upper() if big and len(big.split()) <= BIG_WORDS and len(big) <= 34 and said(big, line) else ""
    chip = re.sub(r"[^A-Za-z0-9 .,:%'-]", "", str(s.get("chip") or "")).strip(); o["chip"] = chip.upper() if chip and len(chip) <= 26 and said(chip, line) else ""
    v = s.get("values") if isinstance(s.get("values"), dict) else {}; o["values"] = {n: round(max(0.0, min(1.0, float(v[n]))), 2) for n in VALUES if isinstance(v.get(n), (int, float)) and not isinstance(v.get(n), bool) and v[n] == v[n]}
    if "light" not in o["values"] and _DARK.search(str(line or "")): o["values"]["light"] = 0.0      # nobody gave a light: the line itself says it
    return o

# ------------------------------------------------------------------ the pictures of a film
def _spans(units, total=None):
    """[(start, end)] of every line on the film's clock, without a hole: a line lasts until the next one starts."""
    st = [float(u.get("start", 0) or 0) for u in units]; end = float(total if total is not None else (units[-1].get("end", st[-1] + 3) if units else 0) or 0)
    if st: st[0] = 0.0
    return [(a, max(a, b)) for a, b in zip(st, st[1:] + [end])]
def counts(units, total=None):
    """How many pictures each line gets: the clock is kept over the whole film (2.4 s a picture in the first minute, 3.3 s after), so short lines do not make it race."""
    first, rest = max(1.2, S("FLAT_PIECE_SEC_FIRST", float)), max(1.5, S("FLAT_PIECE_SEC", float)); want = got = 0.0; out = []
    for a, b in _spans(units, total):
        sec = first if a < 60 else rest; want += (b - a) / sec; n = max(1, int(round(want - got)))
        while (b - a) / n > 1.35 * sec: n += 1
        n = min(n, max(1, int((b - a) / PIECE_MIN_S))); got += n; out.append(n); got = max(got, want - 1.0)
    return out
_WALK = {"wide": "close", "close": "far", "far": "mid", "mid": "wide", "object": "mid"}
_ACT = ("point", "shrug", "think", "look_up", "walk", "stand", "reach", "hands_on_head", "wave", "stagger")
def _next(cam, prop, seen):
    """The next distance the camera takes: the thing itself first, then the face, then the whole place."""
    for c in ("object", "close", "wide", "mid", "far") if prop else (_WALK.get(cam, "wide"), "close", "far", "mid", "wide"):
        if c != cam and c not in seen[-2:]: return c
    return _WALK.get(cam, "wide")
def normalise(shots, units, chapters=()):
    """The Director's list -> one shot of type `flat` a line: {unit, type, scenes, plate, prompt}. Every picture shows a word of ITS line: drawn by the kit,
    or on a bought plate (`plate` = what to buy), or the line's own words in large type. Code alone counts the pictures, changes the distance, and keeps a place
    from running on: at most two pictures running, a new one at every chapter, five in the first minute, none over a quarter of the film - WHATEVER the lines name
    (ruling 1.4, decided here before a rupee is spent: a line whose place is used up shows its next word, else its words in large type)."""
    K = _kit(); by = {}; most = max(0, S("FLAT_PLATES_MAX", int)); bought = []; out = []
    for s in shots or []:
        if not isinstance(s, dict): continue
        try: i = int(s.get("unit"))
        except (TypeError, ValueError): continue
        sc = s.get("scenes"); by.setdefault(i, []).extend([x for x in sc if isinstance(x, dict)] if isinstance(sc, list) else [])
    n = counts(units); total = max(1, sum(n)); used = {}; prev = None; side = ""; run = 0; cams = []; recent = []; opens = set(int(c) for c in chapters or ()); k = 0
    early = {}; n1 = sum(c for c, u in zip(n, units) if float(u.get("start") or 0) < 60); cap1 = max(4, -(-n1 // 4) - 1); cap = max(3, int(0.22 * total))
    for i, u in enumerate(units):
        line = str(u.get("text") or ""); got = [clean(x, line) for x in by.get(i, [])][:max(n[i], 1)]; words = found(line); plate = ""; where = ""
        if not got: got = [clean({}, line)]
        first = float(u.get("start") or 0) < 60; tight = lambda p: first and early.get(p, 0) >= cap1; over = lambda p, new: used.get(p, 0) >= cap or tight(p) or (new and p == prev)      # may this place still be shown?
        for j, sc in enumerate(got):
            if not sc["thing"] and words: w, (kind, name) = words[min(j, len(words) - 1)]; sc["thing"] = w; sc[kind] = name
        spare = [w for w in words if w[0] not in {s["thing"] for s in got}]
        while len(got) < n[i]:                                              # the line lasts longer than the Director's list: its next word, else the same thing from another distance
            b = dict(got[-1], big="", chip="", values=dict(got[-1]["values"]))
            if spare: w, (kind, name) = spare.pop(0); b.update(thing=w, camera="object" if kind == "prop" else "wide"); b["place" if kind == "place" else "prop"] = name; b.update({} if kind == "prop" else {"prop": ""}); b["_free"] = kind == "prop"
            got.append(b)
        for j, sc in enumerate(got):
            kit = lookup(sc["thing"]) if sc["thing"] else None; new_line = j == 0; fresh = new_line and i in opens; named = "" if not sc["thing"] or (kit and kit[0] == "prop") else kit[1] if kit else f"plate {sc['thing']}"
            if named and over(named, fresh):
                alt = next(((w, x) for w, x in words if w != sc["thing"] and (x[0] == "prop" or not over(x[1], fresh))), None); sc.update(place="", prop="", big="", thing=alt[0] if alt else ""); kit = alt[1] if alt else None
                if alt: sc[kit[0]] = kit[1]; sc["camera"] = "object" if kit[0] == "prop" else "wide"
            if sc["thing"] and not kit:                                     # not in the kit: one bought back a line, at most FLAT_PLATES_MAX a film
                if not plate and (sc["thing"] in bought or len(bought) < most): plate, where = sc["thing"], sc["where"]; bought += [plate] if plate not in bought else []
                if plate and not over(f"plate {plate}", fresh): sc.update(thing=plate, place="plate", prop="")
                else: sc["thing"] = ""
            if not sc["thing"]:                                             # nothing to show: the line's own words, large, and the figure's face to them
                sc["big"] = own_words(line) or "..."; sc["thing"] = _toks(sc["big"])[0] if _toks(sc["big"]) else ""; sc.update(prop="", chip="", camera="mid" if k % 2 == 0 else "close")
            free = sc["place"] != "plate" and not (kit and kit[0] == "place")
            if free:
                want = sc.pop("_free", False) and "" or sc["place"]; full = lambda p: used.get(p, 0) >= max(3, 0.2 * total) or tight(p)
                stay = prev and not prev.startswith("plate") and run < 2 and not fresh and not full(prev) and (not want or want == prev) and (not new_line or want == prev)
                if stay: sc["place"] = prev
                elif not want or (want == prev and (run >= 2 or fresh)) or full(want) or (fresh and want in recent[-3:]):
                    pool = [p for p in (*NEAR.get(sc["prop"], ()), *ROUND) if p != prev and not full(p) and not (fresh and p in recent[-3:])]; near = [p for p in pool if p in NEAR.get(sc["prop"], ()) and p not in recent[-4:]]
                    sc["place"] = min(near or pool or [p for p in ROUND if p != prev], key=lambda p: (used.get(p, 0), (near or pool or list(ROUND)).index(p)))
            sc.pop("_free", None); here = sc["place"] if sc["place"] != "plate" else f"plate {sc['thing']}"
            if sc["camera"] == "object" and not sc["prop"]: sc["camera"] = "wide"
            if here == prev and cams and sc["camera"] == cams[-1]: sc["camera"] = _next(cams[-1], sc["prop"], cams)
            if sc["camera"] == "object": sc["who"] = "nobody"
            elif sc["who"] == "nobody" and sc["camera"] in ("close", "mid"): sc["who"] = "you"
            if sc["pose"] == "stand" and sc["who"] != "nobody": sc["pose"] = "look_up" if sc["prop"] in K.PROPS and K.PROPS[sc["prop"]].get("air") and k % 2 == 0 else _ACT[(k * 3 + i) % len(_ACT)]
            sc["side"] = side = sc["side"] or (side if here == prev and side else K.SIDES[(k // 2) % 2])
            last = (out[-1]["scenes"][-1] if j == 0 and out else got[j - 1] if j else None)
            if last and last["place"] == sc["place"] and any(last["values"].get(v, d) != sc["values"].get(v, d) for v, d in (("light", 1.0), ("water", 1.0 if here == "beach" else 0.0), ("weight", 0.0), ("cold", 0.0))): sc["was"] = {v: last["values"].get(v, d) for v, d in (("light", 1.0), ("water", 1.0 if here == "beach" else 0.0), ("weight", 0.0), ("cold", 0.0))}
            run = run + 1 if here == prev else 1; prev = here; used[here] = used.get(here, 0) + 1; early[here] = early.get(here, 0) + first; recent.append(here); cams.append(sc["camera"]); k += 1
        out.append({"unit": i, "type": "flat", "scenes": [{f: s[f] for f in FIELDS if f in s and s[f] not in ("", None)} | {"values": s["values"]} for s in got], "plate": plate_words(plate, where) if plate else "", "plate_thing": plate,
                    "prompt": "; ".join(f"{s['thing']} ({s['place']}, {s['camera']})" for s in got)[:300]})
    return out

def shown(sc, shot):
    """How a picture shows its thing: 'kit' (drawn), 'plate' (bought), 'words' (the line's own words, large) or '' (it does not)."""
    k = lookup(sc.get("thing")) if sc.get("thing") else None
    if k and sc.get(k[0]) == k[1]: return "kit"
    if sc.get("place") == "plate" and sc.get("thing") and sc["thing"] in str((shot or {}).get("plate") or "").lower(): return "plate"
    return "words" if sc.get("big") and sc.get("thing") and sc["thing"] in _toks(sc["big"]) else ""

def pieces(shots, units, total):
    """THE CLOCK of the pictures, the one the render, the eye and the check read: [{i, k, t0, t1, scene}] from 0 to `total` without a hole. A picture is never
    under PIECE_MIN_S: tiny lines share one picture, the one of the longest of them."""
    raw = []; sp = _spans(units, total)
    for i, (a, b) in enumerate(sp):
        sc = (shots[i].get("scenes") if i < len(shots) and isinstance(shots[i], dict) else None) or []; n = max(1, min(len(sc), int((b - a) / PIECE_MIN_S))) if sc else 0
        raw += [[a + (b - a) * j / n, a + (b - a) * (j + 1) / n, i, j] for j in range(n)]
    out = []; grp = []
    def close():
        if grp: g = max(grp, key=lambda r: r[1] - r[0]); out.append({"i": g[2], "k": g[3], "t0": grp[0][0], "t1": grp[-1][1], "scene": shots[g[2]]["scenes"][g[3]]}); grp.clear()
    for r in raw:
        if r[1] - r[0] >= PIECE_MIN_S and grp and grp[-1][1] - grp[0][0] >= PIECE_MIN_S: close()
        grp.append(r)
        if grp[-1][1] - grp[0][0] >= PIECE_MIN_S: close()
    if grp:
        if out: out[-1]["t1"] = grp[-1][1]; grp.clear()
        else: close()
    if out: out[0]["t0"] = 0.0; out[-1]["t1"] = float(total)
    return out

# ------------------------------------------------------------------ a bought back, and where the words stand
def plate_words(thing, where=""):
    """What is asked for a bought plate: the thing and where it is (LOOK_WORDS follow it: media.still's `look`). It is only ever a back, so it holds nobody and no lettering."""
    return f"{thing}{', ' + where if where else ''}"
def settle(sc, img):
    """Ruling 1.5, once a picture: where its large type and its label stand - the calmest of the places that are clear of every head and of the thing; where
    every one is busy the type gets a ribbon of its own. Kept in the picture (`at`, `band`), so the check judges what was drawn."""
    K = _kit(); o = {k: v for k, v in sc.items() if k not in ("at", "band")}
    if not (o.get("big") or o.get("chip")): return o
    at = {}; band = False
    if o.get("big"):
        im = K.still(dict(o, big="", chip=""), img, 1.0, 2.0, finish=False); z = [(K.busy(im, (b[0] - 10, b[1] - 6, b[2] + 20, b[3] + 12)), j, p) for j, p in enumerate(K.type_places(o)) for b in (K.big_box(o, p),)]
        calm = [x for x in z if x[0] <= K.BUSY_MAX * 0.9]
        if calm: at["big"] = min(calm, key=lambda x: (-x[2][2] // 40, x[1]))[2]
        elif z: at["big"] = z[0][2]; band = True
        else: o["big"] = ""
    if o.get("chip"): at["chip"] = K.chip_place(o, at.get("big")); o["chip"] = o["chip"] if at["chip"] else ""; at = {k: v for k, v in at.items() if v}
    o["at"] = at; o["band"] = band; return o

# ------------------------------------------------------------------ drawing: a pool of processes, a file a picture
def segment(job):
    """One picture of the film as its own file, exactly job["nf"] frames long, through the renderer's own encoder (so the parts join without a second encoding)."""
    from whatifs import render as RN
    K = _kit(); f = RN.fps(); nf = int(job["nf"]); ww, wh = RN.work_size(); dur = nf / float(f)
    RN.set_cursor(int(job.get("f0") or 0)); RN._pipe(job["path"], (K.still(job["scene"], job.get("img"), i / float(f), dur, size=(ww, wh), i=i) for i in range(nf)), nf, ww, wh, grade=False); return job["key"], job["path"]
def _start(cells, fmt, units):
    """A worker's first act: the film's own settings and format (it reads no Sheet) and the one chip that lies over a drawn picture."""
    from whatifs import core, render as RN, overlay as OV, formats as FMT
    core._settings_cache = dict(cells); FMT.use(fmt); RN.set_overlay(None)
    if units: c = OV.CtaChip(units, *RN.work_size(), RN.fps()); RN.set_overlay(c if c.active() else None)
def render_all(jobs, workers=None, units=None, wait_s=1200):
    """{key: file} of every picture. The pictures do not depend on each other: they are drawn on every core, in processes STARTED CLEAN (a copy of a process
    that has drawn before hangs for ever: seen on 22 Dec). One that fails is drawn once more; one that fails twice, or a worker that dies or stands still,
    stops the film with the picture's name - never a hole, never another picture in its place."""
    import concurrent.futures as cf, multiprocessing as mp
    from whatifs import formats as FMT
    from whatifs.core import settings
    out = {}; todo = sorted(jobs, key=lambda j: (str(j["scene"].get("place")), str(j.get("img") or ""), str(j["key"]))); why = {}; workers = max(1, int(workers or os.cpu_count() or 2))
    for turn in (1, 2):
        if not todo: break
        pool = cf.ProcessPoolExecutor(min(workers, len(todo)), mp_context=mp.get_context("spawn"), initializer=_start, initargs=(settings(), FMT.current(), units)); bad = []
        try:
            for job, r in [(j, pool.submit(segment, j)) for j in todo]:
                try: key, p = r.result(timeout=wait_s); out[key] = p
                except Exception as e: bad.append(job); why[job["key"]] = f"{type(e).__name__}: {scrub(e)[:160]}"; log(f"picture {job['key']} was not drawn (try {turn}): {why[job['key']]}", "WARN")
        finally:
            kids = list((getattr(pool, "_processes", None) or {}).values()); pool.shutdown(wait=not bad, cancel_futures=True)
            for k in kids if bad else []:
                if k.is_alive(): k.terminate()
        todo = bad
    if todo: raise RuntimeError(f"picture {todo[0]['key']} could not be drawn ({why[todo[0]['key']]})" + (f" and {len(todo) - 1} more" if len(todo) > 1 else ""))
    return out
