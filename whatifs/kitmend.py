"""THE 3D PAPER'S MECHANICAL FAULTS, MENDED BY CODE (cell none: part of the kit's road): what the kit's checker names and needs no writer to put right. See docs/CURRENT/SYSTEM.md."""
# The rehearsal of the writer (2 Jan 2027, QUEEN): 60 faults in three minutes, nearly all of a handful of kinds. A kind has one small hand here; `hard` = the same fault came back: the thing at fault is left out.
# Nothing here asks a model or costs a rupee. Every change is said (the returned list), and a film never dies of a 2 second gap.
from __future__ import annotations
import difflib, math, re

_HEAD = re.compile(r'^shot (\d+)(?:.*?"\))?(?:, ([^:"]+?))?: (.*)$', re.S)
STANCE_WORDS = {"lying": "lie", "standing": "stand", "sitting": "sit", "kneeling": "kneel", "half lying": "propped", "lying behind the rifle": "aim"}
SHOT_KEYS = ("n", "from", "to", "who", "cam", "leap", "things", "light", "in")
SIZES = ("full", "waist", "bust", "wide", "group", "face")


def _groups(paper): return {str(k): [str(x) for x in v] for k, v in (paper.get("groups") or {}).items() if isinstance(v, (list, tuple))}

def _mem(paper, k): return _groups(paper).get(str(k), [str(k)])

def _entry(paper, s, m):
    """The "who" entry of a shot that carries person m (himself, else his group), made his own and safe to change; None = he is not in it."""
    who = s.get("who") if isinstance(s.get("who"), dict) else {}
    for k in ([m] if m in who else []) + [k for k in who if m in _mem(paper, k)]:
        who[k] = dict(who[k]) if isinstance(who[k], dict) else {}; return who[k]
    return None

def _deeds(w): return [list(d) if isinstance(d, (list, tuple)) else [d] for d in (w or {}).get("do") or []]

def _drop_deed(paper, s, m, deed, last=True):
    w = _entry(paper, s, m)
    if w is None: return False
    D = _deeds(w); at = [i for i, d in enumerate(D) if d and d[0] == deed]
    if not at: return False
    D.pop(at[-1] if last else at[0]); w["do"] = D
    if not D: w.pop("do")
    return True

def _spots(paper, s, L): return ((L.get("places") or {}).get(s.get("in") or paper.get("place")) or {}).get("spots") or {}

def _where(paper, i, L):
    """{who or thing: spot} as shot i (0-based) finds them: the last "at" or walk of each."""
    out = {}
    for s in paper["shots"][:i + 1]:
        for k, w in (s.get("who") or {}).items() if isinstance(s.get("who"), dict) else ():
            for m in _mem(paper, k):
                if isinstance(w, dict) and w.get("at"): out[m] = str(w["at"])
                for d in _deeds(w if isinstance(w, dict) else {}):
                    if len(d) > 2 and (L["deeds"].get(d[0]) or {}).get("target") == "spot": out[m] = str(d[2])
    for n, t in (paper.get("things") or {}).items():
        if isinstance(t, dict) and t.get("at"): out.setdefault(n, str(t["at"]))
    return out

def _free_spot(paper, i, m, L, stance="stand", near="", within=None):
    """A spot of the shot's place that allows the stance, nobody else on it, the nearest to `near` (or to the others of the picture)."""
    s = paper["shots"][i]; spots = _spots(paper, s, L); where = _where(paper, i, L)
    seen = [x for k in (s.get("who") or {}) for x in _mem(paper, k) if x != m]
    taken = [spots[where[x]]["at"] for x in seen if where.get(x) in spots]
    goal = spots.get(near, spots.get(where.get(near, "")))
    goal = goal["at"] if goal else (taken[0] if taken else None)
    flat = lambda a, b: math.hypot(a[0] - b[0], a[2] - b[2])
    good = [n for n, x in spots.items() if stance in x["fits"] and all(flat(x["at"], t) >= .45 for t in taken) and (within is None or goal is not None and flat(x["at"], goal) <= within)]
    return min(good, key=lambda n: flat(spots[n]["at"], goal) if goal else 0) if good else None

def _put(paper, i, m, L, spot):
    """Stand him on that spot in shot i; where he was seen before elsewhere, with a leap (the cut hides the way)."""
    s = paper["shots"][i]; who = s["who"] = dict(s.get("who") or {}); w = _entry(paper, s, m)
    if w is None: w = who[m] = {}
    before = _where(paper, i - 1, L).get(m) if i else None; w["at"] = spot
    if (fits := _spots(paper, s, L)[spot]["fits"]) and w.get("as") not in fits: w.pop("as", None)
    if before and before != spot: s["leap"] = {**(s.get("leap") or {}), m: "later"}

def _partners(paper, L):
    """A deed of two is written once, at the giver (the player gives the other his half): the written second half goes."""
    halves = {f["partner"] for n, f in L["deeds"].items() if f.get("partner") and f["partner"] != n}; done = []
    for i, s in enumerate(paper["shots"]):
        let = set()
        for k in list(s.get("who") or {}) if isinstance(s.get("who"), dict) else []:
            for d in _deeds(s["who"][k] if isinstance(s["who"][k], dict) else {}):
                second = d[0] == "let_go" and len(d) > 2 and k in let
                if d[0] == "let_go" and len(d) > 2: let.add(str(d[2]))
                if (d[0] in halves or second) and _drop_deed(paper, s, k, d[0]): done.append(f"shot {i + 1}: {k}: {d[0]} is the other's half")
    return done

def _idle(paper, i, gap_from, length):
    """Nobody does anything: somebody looks about, every 1.6 s of the gap."""
    s = paper["shots"][i]; who = s.get("who") if isinstance(s.get("who"), dict) else {}
    if not who: return False
    k = next(iter(who)); w = _entry(paper, s, _mem(paper, k)[0]); old = w.get("look")
    looks = [[old, "+0.15"]] if isinstance(old, str) else [list(x) for x in old or []]
    others = [x for x in who if x != k] or ["camera"]; targets = (others[0], "ahead", "camera"); t = gap_from + .9; n = 0
    while n < 4 and t < gap_from + length - .2:
        looks.append([targets[n % 3], f"+{t:.1f}"]); t += 1.6; n += 1
    w["look"] = looks or [["camera", f"+{gap_from:.1f}"]]
    return True

def _split(paper, i, q, words):
    """A shot too long becomes two: the same people go on, seen in another size; what begins in the second half moves there."""
    from whatifs import kit3d as KT
    a, b = q["a"], q["b"]; half = round((b - a) / 2, 2); old = paper["shots"][i]
    first = dict(old); second = {"from": f"+{half}", "who": {k: {} for k in (old.get("who") or {})}}
    for key in ("in",):
        if key in old: second[key] = old[key]
    if "to" in first: second["to"] = first.pop("to")
    who = first["who"] = {k: dict(w) if isinstance(w, dict) else {} for k, w in (old.get("who") or {}).items()}
    for k, w in who.items():
        keep, late = [], []
        for d in _deeds(w):
            text = d[1] if len(d) > 1 and d[1] != "" else "+0"; t, _ = KT._at(text, a, words, q["i"])
            if t is not None and t >= a + half:
                if re.match(r"^\s*[+-]", str(text)): d[1] = f"+{max(0, t - a - half):.2f}"
                late.append(d)
            else: keep.append(d)
        if late: second["who"][k]["do"] = late
        if keep: w["do"] = keep
        else: w.pop("do", None)
    cam = dict(old.get("cam") or {}); size = cam.get("size", "waist"); size = size[0] if isinstance(size, list) else size
    cam["size"] = "full" if size not in ("full", "wide") else "bust"; cam.pop("move", None)
    if second["who"]: second["cam"] = cam
    elif old.get("cam"): second["cam"] = dict(old["cam"])
    nxt = paper["shots"][i + 1] if i + 1 < len(paper["shots"]) else None
    if nxt and (m := re.match(r"^\s*\+\s*(\d+(?:\.\d+)?)\s*$", str(nxt.get("from", "")))):
        paper["shots"][i + 1] = dict(nxt, **{"from": f"+{max(.3, float(m[1]) - half):.2f}"})      # its time was counted from the shot before it
    paper["shots"][i:i + 1] = [first, second]

def _one(paper, i, name, msg, L, words, end, hard, drop):
    """One fault of shot i (0-based): True = something was changed."""
    s = paper["shots"][i] = dict(paper["shots"][i]); D = L["deeds"]
    if isinstance(s.get("who"), dict): s["who"] = dict(s["who"])
    m = (name or "").strip(); w = _entry(paper, s, m) if m and m != "cam" else None
    q = lambda r: (x := re.search(r, msg)) and x.group(1)
    if "not a key here" in msg or "is not a key" in msg:
        key = q(r'^"([^"]+)"'); box = s.get("cam") if m == "cam" else w if w is not None else s
        if isinstance(box, dict) and key in box: box = dict(box); box.pop(key);
        else: return False
        if m == "cam": s["cam"] = box
        elif w is not None: s["who"][next(k for k in s["who"] if m in _mem(paper, k))] = box
        else: paper["shots"][i] = box
        return True
    if "its beginning" in msg or "begins before or with" in msg or re.search(r"not spoken after.*$", msg) and not m and "beginning" in msg:
        s["from"] = "+2.0" if i else "+0"; return True
    if "not spoken after" in msg and not m and w is None:      # the shot's own first words (the checker names them only so)
        words_said = q(r'the words "([^"]*)"')
        if words_said and str(s.get("from", "")).startswith(words_said): s["from"] = "+2.0" if i else "+0"; return True
    if "not in the text" in msg and (t := re.match(r"(?:([^:]+): )?the words '(.*)' of (\S+) are not", msg)):
        who, said, deed = t.group(1), t.group(2), t.group(3); w = _entry(paper, s, who) if who else None
        if w is None: return False
        w["do"] = [[d[0], "+0.3", *d[2:]] if d[0] == deed and len(d) > 1 and str(d[1]) == said else d for d in _deeds(w)]; return True
    if "longer than" in msg: return False      # split at the end, once all else stands
    if x := re.search(r'"([^"]+)" needs [\d.]+ s, but "([^"]+)" begins after', msg): return drop(paper, s, m, x[2])
    if x := re.search(r'"([^"]+)" needs [\d.]+ s, the shot ends after', msg):
        if not hard and i + 1 < len(paper["shots"]):
            nxt = paper["shots"][i + 1]
            if _entry(paper, dict(nxt, who=dict(nxt.get("who") or {})), m) is None and m not in (nxt.get("leap") or {}):
                paper["shots"][i + 1] = dict(nxt, who={**(nxt.get("who") or {}), m: {}}); return True
        return drop(paper, s, m, x[1])
    if x := re.search(r'he is (?:in the stance )?(.+?) and cannot "([^"]+)" from there, only from: (.+?)\.$', msg):
        now, deed, need = STANCE_WORDS.get(x[1], x[1]), x[2], [n.strip() for n in x[3].split(",")]
        if w is not None and w.get("at") and not hard:      # he comes into the picture here: he may as well come in as the deed needs him
            fits = (_spots(paper, s, L).get(w["at"]) or {}).get("fits") or []
            if ok := [n for n in need if n in fits]:
                if w.get("as") != ok[0]: w["as"] = ok[0]; return True
        bridge = next((n for n, f in D.items() if now in f["from"] and f["to"] in need and not f.get("target") and not f.get("partner")), None)
        if bridge and not hard and w is not None:
            todo = _deeds(w); k = next((k for k, d in enumerate(todo) if d[0] == deed), None)
            if k is not None and not any(d[0] == bridge for d in todo):
                todo[k] = [deed, f"+{D[bridge]['takes'] + .1:.1f}", *todo[k][2:]]; todo.insert(k, [bridge, "+0", ""]); w["do"] = todo; return True
        return drop(paper, s, m, deed, last=False)
    if x := re.search(r'cannot "([^"]+)" from there, only while he runs', msg): return drop(paper, s, m, x[1])
    if x := re.search(r'"([^"]+)" to "([^"]+)" is [\d.]+ m away, out of reach \(([\d.]+) m\)', msg):
        deed, to, reach = x[1], x[2], float(x[3]); stance = next((n for n in D.get(deed, {}).get("from") or ["stand"]), "stand")
        if not hard and w is not None and (spot := _free_spot(paper, i, m, L, stance, near=to, within=reach)): _put(paper, i, m, L, spot); return True
        return drop(paper, s, m, deed)
    if "you never said where" in msg:
        if w is None: return False
        first = next((d[0] for d in _deeds(w)), None); stance = (D.get(first, {}).get("from") or ["stand"])[0]
        spot = _free_spot(paper, i, m, L, stance) or _free_spot(paper, i, m, L, "stand") or next(iter(_spots(paper, s, L)), None)
        if not spot: return False
        _put(paper, i, m, L, spot); return True
    if x := re.search(r'the spot "[^"]+" does not allow "[^"]+", only: ([\w, ]+)\.', msg):
        if w is None: return False
        w["as"] = x[1].split(",")[0].strip(); return True
    if "on the same spot" in msg and (x := re.search(r"^(\S+) and (\S+) are on", msg)):
        other = x[2]
        if spot := _free_spot(paper, i, other, L, (_entry(paper, s, other) or {}).get("as") or "stand"): _put(paper, i, other, L, spot); return True
        who = dict(s.get("who") or {}); had = who.pop(other, None); s["who"] = who; return had is not None
    if "without a leap" in msg or 'Write "leap" and "at"' in msg:
        s["leap"] = {**(s.get("leap") or {}), m: "later"}
        if w is not None and not w.get("at") and (spot := _free_spot(paper, i, m, L)): w["at"] = spot
        return True
    if x := re.search(r'^"([^"]+)" goes to "[^"]*"|^"([^"]+)" (?:needs a (?:spot|person|thing))', msg):
        deed = x[1] or x[2]
        if w is not None and (D.get(deed) or {}).get("target") == "any": w["do"] = [[d[0], d[1] if len(d) > 1 else "+0", ""] if d[0] == deed else d for d in _deeds(w)]; return True
        return drop(paper, s, m, deed)
    if x := re.search(r'^looks at "([^"]+)"', msg):
        if w is None: return False
        old = w.get("look"); w["look"] = [y for y in (old if isinstance(old, list) else []) if y[0] != x[1]]
        if not w["look"]: w.pop("look")
        return True
    if x := re.search(r'the camera looks at ([^,"]+), (?:who is not in the picture|but (\S+), who has it)', msg):
        who = x[2] or x[1]; s["who"] = {**(s.get("who") or {}), **{n: {} for n in _mem(paper, who)}}
        return True
    if "the camera looks at" in msg or "needs two to go between" in msg:
        c = dict(s.get("cam") or {}); had = c.pop("on" if "looks at" in msg else "move", None)
        if "looks at" in msg and not any(s.get("who") or {}):      # a picture of nobody: the camera looks at a view of the place
            P = (L.get("places") or {}).get(s.get("in") or paper.get("place")) or {}; view = next(iter(P.get("views") or P.get("spots") or ()), None)
            if view and had != view: c["on"] = view
        s["cam"] = c; return True
    if "never a list of" in msg and (key := q(r'camera "(\w+)"')):
        c = dict(s.get("cam") or {}); c[key] = c[key][0]; s["cam"] = c; return True
    if x := re.search(r"nobody does anything for ([\d.]+) s \(from second ([\d.]+) of the shot\)", msg): return _idle(paper, i, float(x[2]), float(x[1]))
    if "the same picture" in msg:
        c = dict(s.get("cam") or {}); size = c.get("size", "waist"); size = size[0] if isinstance(size, list) else size
        c["size"] = next(n for n in SIZES[(SIZES.index(size) + 1 if size in SIZES else 0):] + SIZES if n != size); s["cam"] = c; return True
    if x := re.search(r'the look at "([^"]+)" begins after this shot', msg):
        if w is None or not isinstance(w.get("look"), list): return False
        w["look"] = [[y[0], "+0.2"] if y[0] == x[1] else y for y in w["look"]]; return True
    if x := re.search(r'^"([^"]+)" begins after this shot has ended', msg):
        if w is None or hard: return drop(paper, s, m, x[1])
        w["do"] = [[d[0], "+0.2", *d[2:]] if d[0] == x[1] else d for d in _deeds(w)]; return True
    if x := re.search(r'^has no rifle', msg):
        return any(drop(paper, s, m, n) for n in ("fire", "work_bolt", "load"))
    if x := re.search(r'there is no ([a-z ]+?) "([^"]*)"', msg):
        kind, what = x[1], x[2]
        if kind == "deed": return drop(paper, s, m, what)
        if kind.startswith("deed of the thing"):
            thing = kind.split()[-1]; s["things"] = {k: x for k, x in (s.get("things") or {}).items() if k != thing}
            if not s["things"]: s.pop("things")
            return True
        if kind == "face" and w is not None: w.pop("face", None); return True
        if kind == "speed" and w is not None: w["do"] = [d[:3] if len(d) > 3 and d[3] == what else d for d in _deeds(w)]; return True
        if kind == "spot" and w is not None and w.get("at") == what:
            w.pop("at"); spot = _free_spot(paper, i, m, L)
            if spot: _put(paper, i, m, L, spot)
            return True
        if kind == "place" and s.get("in") == what: s.pop("in"); return True
        c = dict(s.get("cam") or {})
        for key in ("move", "size", "side", "high"):
            if key in c and what in (c[key] if isinstance(c[key], list) else [c[key]]): c.pop(key); s["cam"] = c; return True
        if kind == "leap": s.pop("leap", None); return True
        if kind == "light": s.pop("light", None); return True
    if "there is no thing" in msg: s.pop("light" if "the light is on" in msg else "things", None); return True
    if msg.startswith("deed of the thing") or "must have arrived" in msg: s.pop("things", None); return True
    if msg.startswith("leap of"):
        who = q(r'leap of "([^"]+)"'); s["leap"] = {k: x for k, x in (s.get("leap") or {}).items() if k != who}; return True
    return False

def _head(paper, msg, L):
    """A fault of the paper's head (cast, things, place): what is not known goes."""
    if x := re.match(r'^cast ([^:]+): "([^"]+)" is not a look', msg):
        return (((paper.get("cast") or {}).get(x[1]) or {}).get("look") or {}).pop(x[2], None) is not None
    if x := re.match(r'^the head: "([^"]+)" is not a key here', msg): return paper.pop(x[1], None) is not None
    if x := re.match(r'^thing ([^:]+): "([^"]+)" is not a key here', msg): return ((paper.get("things") or {}).get(x[1]) or {}).pop(x[2], None) is not None
    if re.match(r'^the head: there is no place "', msg):
        have = list(L.get("places") or ()); paper["place"] = (difflib.get_close_matches(str(paper.get("place")), have, 1, .3) or have)[0]; return True
    if x := re.match(r'^thing ([^:]+): there is no thing "([^"]*)"', msg):
        t = (paper.get("things") or {}).get(x[1]); near = difflib.get_close_matches(x[2], list(L.get("things") or ()), 1, .6)
        if t is None: return False
        if near: t["is"] = near[0]
        else: paper["things"].pop(x[1])
        return True
    if x := re.match(r'^thing ([^:]+): the words "([^"]*)"', msg):
        t = (paper.get("things") or {}).get(x[1]) or {}
        return any([t.pop(k) for k in ("since", "until") if str(t.get(k, "")).startswith(x[2])])
    return False

def by_code(paper, words, end, bad, L, hard=False, gentle=False):
    """[what was changed in the paper] for the faults `bad` of kit3d.check; the paper is changed in place. `gentle` = the writer has not seen them yet: nothing is left out. `hard` = they came back: what is at fault goes, last the shot's own deeds."""
    from whatifs import kit3d as KT
    if not isinstance(paper.get("shots"), list) or not paper["shots"]: return []
    paper["shots"] = [dict(s) if isinstance(s, dict) else {"from": "+2.0", "who": {}} for s in paper["shots"]]
    for k in ("cast", "things"):
        if isinstance(paper.get(k), dict): paper[k] = {n: dict(x, **({"look": dict(x["look"])} if isinstance(x.get("look"), dict) else {})) if isinstance(x, dict) else x for n, x in paper[k].items()}
    drop = (lambda *a, **k: False) if gentle else _drop_deed
    done = _partners(paper, L); long = set(); stuck = set()
    if done: return done      # their times and stances are reckoned anew first
    for fault in bad:
        if not (x := _HEAD.match(fault)):
            if _head(paper, fault, L): done.append(fault[:120])
            continue
        if not 1 <= int(x[1]) <= len(paper["shots"]): continue
        i, name, msg = int(x[1]) - 1, x[2], x[3]
        if "longer than" in msg: long.add(i); continue
        try:
            if _one(paper, i, name, msg, L, words, end, hard, drop): done.append(fault[:120])
            elif hard: stuck.add(i)
        except (KeyError, IndexError, TypeError, ValueError, StopIteration, AttributeError): stuck.add(i) if hard else None
    for i in stuck:      # the last hand: this shot's people stand as they are, no deed, the kit's own camera
        s = paper["shots"][i] = {k: x for k, x in paper["shots"][i].items() if k in SHOT_KEYS and k not in ("cam", "things", "light")}
        if isinstance(s.get("who"), dict): s["who"] = {k: {n: x for n, x in (w or {}).items() if n in ("at", "as", "look")} if isinstance(w, dict) else {} for k, w in s["who"].items()}
        done.append(f"shot {i + 1}: left without its deeds")
    if long:
        T = {q["n"]: q for q in KT.timed(paper, words, end)[0]}
        for i in sorted(long, reverse=True):
            if i in T and T[i]["b"] - T[i]["a"] > 4.6: _split(paper, i, T[i], words); done.append(f"shot {i + 1}: too long, made two")
    return done
