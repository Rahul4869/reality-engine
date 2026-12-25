"""THE STORY ROAD, the stage: cut-out pieces, twins and letters moved by twelve words over an empty place, with wind-up, overshoot, squash, breath and shadow, at no cost. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026): by hand a story Short is made from few pictures and loose pieces moved by our own code; the pipeline could not do it. The director writes a shot's field "stage" in closed words, no Python; this module moves the pieces.
# Pure: no money, no model, no network. A wrong word is dropped with a note and a gap is filled: a stage never holds a film. The laws were taken over from the hand film's engine (its 8th cut).
# TIMES: "at" and "t" are the paper's seconds. The moment a move is about (it lands, it leaves, it pops) is its HIT: it is stretched with the shot exactly as storysound stretches a sound and lies on a whole frame, so the two fall together.
# How long a fall takes is not stretched: a shot that became longer has more rest, not slow motion. What lasts (a whirl, a bubble that grows) is stretched with it. No camera here: storycam lays it over.
from __future__ import annotations
import copy, math, os, re, zlib
from types import SimpleNamespace as NS

import numpy as np

from whatifs.storylayer import W, H      # the picture of a Short; every function that draws takes another as size = frame(kind)
PIECES, LETTERS, TWINS, DOS, KEYS, MOST = 4, 12, 6, 14, 12, 640      # the most drawn pieces of a shot, letters of a word, twins, moves, keys of a piece, things of a crowd
SHUTTER = 0.5                   # how long the picture is open, as a share of a frame: what is fast in it is smeared
NEAR_S = 0.15                   # a sound of the paper so near a move is that move's own
SIDES = ("left", "right", "above", "below", "far", "near")
ONS = ("floor", "lower edge", "air")
PARTS = ("nose", "mouth", "left hand", "right hand", "foot", "face")
WHERE = {"nose": (0.0, 0.76), "mouth": (0.0, 0.70), "face": (0.0, 0.78), "left hand": (-0.22, 0.42), "right hand": (0.22, 0.42), "foot": (0.0, 0.02)}      # a part nobody found, in heights of the piece from its foot
COIN = re.compile(r"\b(?:coins?|medals?|discs?|tokens?|buttons?|badges?|pennies|penny|dimes?)\b", re.I)      # flat and round: turns about itself in the air and lies flat
CLOTH = re.compile(r"\b(?:blankets?|quilts?|cloths?|curtains?|bed ?sheets?|flags?|towels?|capes?|scarf|scarves|duvets?|tablecloths?|coats?|veils?|sails?)\b", re.I)
ALIVE = re.compile(r"\b(?:man|woman|men|women|boy|girl|kid|child|baby|dad|mum|mother|father|son|daughter|boss|lady|person|somebody|he|she|sheep|dog|puppy|cat|kitten|bird|pigeon|duck|horse|cow|fish|animal|hands?|face|head)\b", re.I)


def frame(kind="short"):
    """(width, height) of the pictures of a film of this kind: the long road's own for a long one, else a Short's."""
    if str(kind).strip().lower() != "long": return W, H
    from whatifs import render
    return render.work_size()

def _size(size):
    try: w, h = (int(v) for v in size); return (w, h) if w > 63 and h > 63 else (W, H)
    except (TypeError, ValueError): return W, H


# ------------------------------------------------------------------ the twelve words, each with its law: the ONE table. words() prints the director's text from it, read() knows no other word, _pose and the crowds obey its numbers
def _law(say, starts, passes, ends, secs, hit, sound, needs=(), lasts=False): return NS(say=say, starts=starts, passes=passes, ends=ends, secs=secs, hit=hit, sound=sound, needs=needs, lasts=lasts)
# secs = how long it takes when the paper says nothing; hit = the share of it at which it happens (its sound falls there); lasts = it is stretched with the shot; sound = by kind of piece: coin, cloth, alive, heavy, light
MOVES = {
    "comes": _law('"from": left | right | above | below | far | near', "outside the picture, unseen", "its place, a little beyond it, leaning back from its own speed", "on its place", 0.5, 0.4, {"alive": "hug_cloth", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "thud_soft", "light": "thud_soft"}, ("from",)),
    "goes": _law('"to": left | right | above | below | far, or a piece or [x, y]', "on its place, winding up the other way", "quicker and quicker", "outside the picture, or on the new place", 0.55, 0.35, {"alive": "hug_cloth", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "boots_drag", "light": "hug_cloth"}, ("to",)),
    "flies": _law('"to": a piece or its part ("BOSS nose"), [x, y], lens, or a side', "where it is", "a high arc, turning", "sitting on its goal and carried by it; at the lens or a side: gone", 0.4, 1.0, {"alive": "thud_soft", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "thud", "light": "plop"}, ("to",)),
    "drops": _law('may say "to": a piece; "n": 2 to 40 of them, all over the ground', "above the picture; with \"to\": where it is", "quicker and quicker, drawn long", "on its place: pressed flat, dust, a small bounce; what is heavy shakes the others", 0.34, 1.0, {"alive": "thud", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "thud", "light": "thud_soft"}),
    "leans": _law('"to": left | right | back; may say "by": degrees', "upright, a little the other way", "a third beyond", "leaning, until it leans back", 0.6, 0.45, {"alive": "hug_cloth", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "chair_creak", "light": "chair_creak"}, ("to",)),
    "nods": _law("the head says yes", "upright", "two dips of the head, the second smaller", "upright", 0.7, 0.3, {"alive": "hug_cloth", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "chair_creak", "light": "chair_creak"}),
    "hops": _law('may say "n": 1 to 5 times', "pressed down", "off the ground, its shadow stays", "on its place, pressed flat once more", 0.44, 1.0, {"alive": "thud_soft", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "thud_soft", "light": "thud_soft"}),
    "shakes": _law('may say "secs"', "still", "trembling, strongest at once", "still", 0.8, 0.0, {"alive": "hug_cloth", "cloth": "cloth_flap", "coin": "coin_drop", "heavy": "cup_rattle", "light": "cup_rattle"}, lasts=True),
    "becomes": _law('"to": one of its twins', "the first drawing", "a small squash", "the twin, on one frame", 0.5, 0.0, {"any": "stop_bell"}, ("to",)),
    "blows": _law('a bubble at its mouth or nose ("from"); may say "holds": a piece, "n": how many, "secs", "tall": how large', "a bead at the mouth", "larger in three pushes, what it holds turns in it", "it pops; what it held flies on by its own next move, or bursts", 1.2, 1.0, {"any": "plop"}, lasts=True),
    "bursts": _law('"n": 8 to 120, "to": lens | up | around; with "with": a piece, that flies out and the first one stays', "whole", "swells for two frames; each small one its own way, turn and size", "the small ones are gone", 1.0, 0.0, {"coin": "coin_drop", "any": "plop"}),
    "drains": _law('"to": a piece or its part; "n": 40 to 300; "secs"', "many of it lie all over the picture (letters: the word)", "whirling round the goal; at a nose or a mouth sucked in one after the other", "all gone into the goal", 1.9, 0.0, {"coin": "keys_jingle", "any": "leaves_wind"}, ("to",), True),
    "covers": _law('a cloth or a hand comes at the lens; a small thing: "n" of it fill the picture; "from": lens = the shot opens covered and it falls away', "where it is, or below the picture", "waving, larger and larger", "the whole picture is covered: the cut lies there", 0.5, 0.0, {"coin": "coin_drop", "any": "cloth_flap"}),
}
SAME = {"enters": "comes", "arrives": "comes", "appears": "comes", "enter": "comes", "slides": "comes", "leaves": "goes", "exits": "goes", "leave": "goes", "exit": "goes", "walks": "goes", "moves": "goes", "runs": "goes", "jumps": "hops", "bounces": "hops", "bounce": "hops",
        "falls": "drops", "fall": "drops", "lands": "drops", "trembles": "shakes", "shivers": "shakes", "vibrates": "shakes", "turns into": "becomes", "changes": "becomes", "explodes": "bursts", "pops": "bursts", "bends": "leans", "tilts": "leans", "tips": "leans", "throws": "flies", "whirls": "drains", "swirls": "drains", "wraps": "covers", "blow": "blows"}      # what a writer says instead
AROUND = {"up": "above", "top": "above", "down": "below", "bottom": "below", "away": "far", "behind": "far", "camera": "lens", "the lens": "lens", "viewer": "lens", "out": "far", "front": "near", "upright": "back"}

def words():
    """The lines for the director: the field and the twelve words, printed from MOVES (leans and nods are one word of two)."""
    out = ['"stage" (a shot of loose pieces our code moves for nothing; this shot buys no clip): {"pieces": [...], "twins": [...], "do": [...]}',
           f'pieces, at most {PIECES}, listed from the back to the front: {{"id", "who": a figure or "", "what": how it is drawn, "on": {" | ".join(ONS)} | another piece | "BOSS left hand", "x", "y", "tall"}}. x, y = its middle (its foot when it stands), tall = its height, all as shares of the picture.',
           f'A word made of letters needs no drawing: {{"id": "WORD", "letters": "HELLO" (at most {LETTERS}), "x", "y", "tall"}}; each letter moves by itself.',
           'twins: {"id": "BOSS2", "of": "BOSS", "only": the one thing that is new}. The same drawing with another face; wandering eyes are a twin too.',
           'do: {"who": a piece, "do": one of the words below, "at": its first second in this shot, and what the word asks for; "sound": falls on the frame it happens}. THE WORDS:']
    out += [f"- {n}: {m.say}. Starts: {m.starts}. Then: {m.passes}. Ends: {m.ends}. It takes {m.secs:g} s." for n, m in MOVES.items()]
    out.append(f'What no word holds: a piece\'s "keys", at most {KEYS}: [{{"t", "x", "y", "tall", "turn", "show"}}], what a key does not say stays. Unasked, always: breath, shadow, dust, glint, blur, and whoever is hit gives way.')
    return "\n".join(out)


# ------------------------------------------------------------------ reading: every gap filled, every wrong word dropped with a note
def _num(v, lo, hi, or_):
    try: x = float(str(v).strip().rstrip("%s")) if not isinstance(v, bool) else float("nan")
    except (TypeError, ValueError): return or_
    if isinstance(v, str) and v.strip().endswith("%"): x /= 100
    return round(min(hi, max(lo, x)), 4) if math.isfinite(x) else or_

def _txt(v, most=200): return " ".join(str(v).split())[:most].encode("ascii", "ignore").decode() if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""
def _name(v): return re.sub(r"[^A-Z0-9_]", "", _txt(v, 40).upper().replace(" ", "_"))
def _whose(v): return "+".join(x for x in (_name(q) for q in re.split(r"[+&,/]| and ", _txt(v, 80))) if x)      # "YOU+DAD": two figures drawn as one piece
def _looks(r): return {k: _txt(r[k], 80) for k in ("eyes", "mouth", "hands", "feet") if _txt(r.get(k))}      # how it is drawn, in short plain words: for who orders the piece
def _rows(v): return [x for x in v if isinstance(x, dict)] if isinstance(v, (list, tuple)) else [v] if isinstance(v, dict) else []

def _who(v, ids):
    """The id a text names: itself, or the longest one that stands in it ('the boss' = BOSS)."""
    n = _name(v)
    if n in ids: return n
    w = set(re.findall(r"[A-Z0-9]+", _txt(v).upper())); return max((i for i in ids if i in w or set(i.split("_")) <= w), key=len, default="")

def _goal(v, ids, sides=SIDES):
    """A place in closed words: "BOSS nose", a side, [x, y]; "" = none of them."""
    if isinstance(v, (list, tuple)): p = [_num(x, -0.5, 1.5, None) for x in v[:2]]; return p if len(p) == 2 and None not in p else ""
    if isinstance(v, dict): return _goal([v.get("x"), v.get("y")], ids) if "x" in v else _goal(v.get("id") or v.get("to"), ids, sides)
    s = _txt(v).lower().replace("_", " ").replace("'s", ""); s = s if _name(v) not in ids else ""
    i = _who(v, ids)
    if i:
        part = next((p for p in PARTS if p in s), "") or ("left hand" if "hand" in s or "palm" in s else "face" if "head" in s or "forehead" in s else ""); return f"{i} {part}".strip()
    s = re.sub(r"^(?:the|to|from|at) ", "", s); s = AROUND.get(s, s) if s not in sides else s
    return s if s in sides else next((w for w in sides if re.search(rf"\b{w}\b", s)), "")

def split(goal, ids=None):
    """("BOSS", "nose") of "BOSS nose"."""
    i, _, part = str(goal).partition(" "); return i, part

def _letters(p): return bool(p.get("letters"))
def _stands(p): return p["on"] in ONS[:2] or p["on"] not in ONS and " " not in p["on"]      # its y is its foot; what is held in a hand or lies in the air hangs by its middle

def read(raw, at=""):
    """(the stage, its notes): closed words only. Nothing in it raises: what is no piece, no move and no number falls out and is said."""
    notes, out = [], {"pieces": [], "twins": [], "do": []}; say = lambda s: notes.append(f"{at}: {s}" if at else s)
    if not isinstance(raw, dict):
        if raw is not None: say("the stage is no object: left out")
        return out, notes
    rows = _rows(raw.get("pieces")); drawn = 0
    for p in rows:
        i = _name(p.get("id") or p.get("who") or p.get("letters"))
        if not i: say("a piece without a name: left out"); continue
        if any(i == q["id"] for q in out["pieces"]): say(f"{i} is there twice: the second one left out"); continue
        word = re.sub(r"[^A-Za-z0-9 !?=.,$%+'-]", "", _txt(p.get("letters"), 60)).upper().strip()
        if word and len(word.replace(" ", "")) > LETTERS: say(f"{i}: '{word}' has more than {LETTERS} letters: cut"); word = word[:LETTERS]
        if not word:
            if drawn >= PIECES: say(f"{i}: more than {PIECES} pieces: left out"); continue
            drawn += 1
        out["pieces"].append({"id": i, "who": _whose(p.get("who")), "what": _txt(p.get("what"), 300), **_looks(p), **({"letters": word} if word else {}), "raw": p})
    ids = [p["id"] for p in out["pieces"]]; n = len(ids)
    for k, p in enumerate(out["pieces"]):
        r = p.pop("raw"); s = _txt(r.get("on")).lower().replace("_", " "); goal = _goal(r.get("on"), [i for i in ids if i != p["id"]], ())
        s = "floor" if re.search(r"\b(?:floor|ground|street|grass|table top)\b", s) else "lower edge" if re.search(r"\bedge|bottom|below\b", s) else "air" if re.search(r"\b(?:air|sky|middle)\b", s) else goal
        if not s:
            s = "air" if _letters(p) or _coin(p) or CLOTH.search(p["what"]) and not p["who"] else "floor"
            if r.get("on"): say(f"{p['id']}: '{_txt(r['on'], 40)}' is no place to stand on: {s}")
        p["on"] = s; big = bool(p["who"]) or bool(ALIVE.search(p["what"])); up = next((q for q in out["pieces"] if q["id"] == split(s)[0]), None) if s not in ONS else None
        p["x"] = _num(r.get("x"), -0.5, 1.5, None); p["y"] = _num(r.get("y"), -0.5, 1.6, None)
        held = up and " " in s; kept = r.get("free") if isinstance(r.get("free"), list) else []; p["free"] = [c for c in "xy" if p[c] is None or held or c in kept] if up else []      # not said: where the piece it stands on is; in a hand: in that hand, whatever was written
        if p["x"] is None: p["x"] = 0.5 if up or _letters(p) or n == 1 else round((k + 1) / (n + 1), 3)
        if p["y"] is None: p["y"] = 0.12 if _letters(p) else {"floor": 0.88, "lower edge": 1.0, "air": 0.4}.get(s, 0.5)
        p["tall"] = _num(r.get("tall"), 0.02, 1.6, None) or (0.09 if _letters(p) else 0.08 if _coin(p) else 0.55 if big else 0.25)
        if r.get("turn") is not None: p["turn"] = _num(r["turn"], -360, 360, 0.0)
        if not p["free"]: p.pop("free")
        keys = []
        for q in _rows(r.get("keys"))[:KEYS]:
            y = {"t": _num(q.get("t", q.get("at")), 0, 30, 0.0)}
            for c, lo, hi in (("x", -1, 2), ("y", -1, 2), ("tall", 0.01, 4), ("turn", -1440, 1440)):
                if q.get(c) is not None and (v := _num(q[c], lo, hi, None)) is not None: y[c] = v
            if q.get("show") is not None: y["show"] = str(q["show"]).lower() not in ("false", "0", "no", "off", "hide")
            if len(y) > 1: keys.append(y)
        if len(_rows(r.get("keys"))) > KEYS: say(f"{p['id']}: more than {KEYS} keys: the rest left out")
        if keys: p["keys"] = sorted(keys, key=lambda q: q["t"])
    seen = set()      # nobody stands on somebody who stands on him
    for p in out["pieces"]:
        q, way = p, {p["id"]}
        while q and q["on"] not in ONS:
            i = split(q["on"])[0]
            if i in way: say(f"{q['id']} stands on {i}, which stands on it: in the air"); q["on"] = "air"; break
            way.add(i); q = next((x for x in out["pieces"] if x["id"] == i), None)
    for t in _rows(raw.get("twins")):
        i, of = _name(t.get("id")), _who(t.get("of"), ids)
        if not i or not of or i in ids or i in seen or len(seen) >= TWINS: say(f"the twin {i or '?'} of '{_txt(t.get('of'), 40)}' cannot be used: left out"); continue
        seen.add(i); out["twins"].append({"id": i, "of": of, "only": _txt(t.get("only"), 200), **_looks(t)})
    for d in _rows(raw.get("do"))[:DOS]:
        if (m := _move(d, out, ids, say)): out["do"].append(m)
    if len(_rows(raw.get("do"))) > DOS: say(f"more than {DOS} moves: the rest left out")
    out["do"].sort(key=lambda d: d["at"]); return out, notes

def _move(d, st, ids, say):
    """One line of "do" in closed words, or None with its note."""
    text = _txt(d.get("do"), 80).lower(); two = " ".join(text.split()[:2]); w = text.split()[0] if text else ""; w = w if w in MOVES else SAME.get(two) or SAME.get(w) or next((m for m in MOVES if w and m[:-1] == w), "")
    who = _who(d.get("who"), ids) or next((t["of"] for t in st["twins"] if t["id"] == _name(d.get("who"))), "")
    if not w: say(f"'{text[:40]}' is no word our code can move: left out"); return None
    if not who: say(f"{w}: nobody here is called '{_txt(d.get('who'), 40)}': left out"); return None
    rest = text.split(" ", 1)[1] if " " in text else ""; p = next(q for q in st["pieces"] if q["id"] == who); others = [i for i in ids if i != who]
    m = {"who": who, "do": w, "at": _num(d.get("at", d.get("t")), 0, 30, None)}
    if m["at"] is None: m["at"] = round(st["do"][-1]["at"] + 0.4, 3) if st["do"] else 0.2
    if (s := _num(d.get("secs"), 0.1, 12, None)) is not None: m["secs"] = max(s, 0.18)
    to = d.get("to") if d.get("to") not in (None, "") else rest
    if w == "comes":
        got = _goal(d.get("from") or rest, [], SIDES)
        if not got: got = "above" if p["on"] == "air" and not p["who"] else "left" if p["x"] < 0.5 else "right"; say(f"{who} comes, not said from where: from the {got}")
        m["from"] = got
    elif w == "goes":
        m["to"] = _goal(to, others) or ("left" if p["x"] < 0.5 else "right")
    elif w == "flies":
        m["to"] = _goal(to, others, SIDES + ("lens",))
        if not m["to"]:
            big = next((q["id"] for q in st["pieces"] if q["id"] != who and q["who"]), ""); m["to"] = f"{big} face" if big else "lens"; say(f"{who} flies, not said where: to {m['to']}")
    elif w == "drops":
        if (g := _goal(to, others, ())): m["to"] = g
    elif w == "leans":
        g = _goal(to or d.get("by"), [], ("left", "right", "back")); m["to"] = g or ("right" if p["x"] < 0.5 else "left"); m["by"] = abs(_num(d.get("by"), -45, 45, 12.0)) or 12.0
    elif w == "becomes":
        mine = [t["id"] for t in st["twins"] if t["of"] == who]; g = _name(to); g = g if g in mine or g == who else _who(to, mine)
        if not g and len(mine) == 1: g = mine[0]
        if not g: say(f"{who} becomes '{_txt(to, 40)}', which is no twin of it: left out"); return None
        m["to"] = g
    elif w == "blows":
        s = _txt(d.get("from") or rest).lower(); m["from"] = "nose" if "nose" in s else "mouth"
        if (h := _who(d.get("holds") or d.get("with"), others)): m["holds"] = h
        m["n"] = int(_num(d.get("n"), 1, 40, 1)); m["tall"] = _num(d.get("tall"), 0.03, 0.6, 0.2); g = _goal(d.get("to"), [], ("lens", "up", "around"))
        if g: m["to"] = g
    elif w == "bursts":
        m["n"] = int(_num(d.get("n"), 1, 120, 24)); s = _txt(to).lower(); m["to"] = "lens" if re.search("lens|camera|viewer|us", s) else "up" if re.search(r"\bup|above|fountain", s) else "around"
        if (h := _who(d.get("with") or d.get("holds"), others)): m["with"] = h
    elif w == "drains":
        m["to"] = _goal(to, others, ("left", "right", "above", "below"))
        if not m["to"] or m["to"] in SIDES: big = next((q["id"] for q in reversed(st["pieces"]) if q["id"] != who and not _letters(q)), ""); say(f"{who} drains, not said into what: into {big or 'the middle'}"); m["to"] = big or [0.5, 0.5]
        if not _letters(p): m["n"] = int(_num(d.get("n"), 2, 300, 150))
    elif w == "covers":
        if re.search("lens|camera", _txt(d.get("from")).lower()): m["from"] = "lens"
        if d.get("n") is not None: m["n"] = int(_num(d["n"], 1, 120, 54))
    if w == "drops" and d.get("n") is not None and (n := int(_num(d["n"], 1, 40, 1))) > 1: m["n"] = n
    if w == "hops": m["n"] = int(_num(d.get("n"), 1, 5, 1))
    if (s := _txt(d.get("sound"), 40)): m["sound"] = s
    return m


# ------------------------------------------------------------------ when: the paper's seconds, the real ones, the frame of the hit
def _secs(d): return d.get("secs") or MOVES[d["do"]].secs
def _hit(d): return _secs(d) * MOVES[d["do"]].hit

def _when(stage, planned):
    """[(move, its first second, its hit)] in the paper's seconds; one that would happen after the shot is over begins earlier, one that lasts too long for it is shorter."""
    out = []; planned = max(0.3, planned)
    for d in stage["do"]:
        need = _hit(d); full = _secs(d)
        if MOVES[d["do"]].lasts or d["do"] == "covers":
            if d["at"] + full > planned: d = dict(d, at=max(0.0, min(d["at"], planned - min(full, 0.8 * planned)))); d["secs"] = min(full, planned - d["at"]); need = _hit(d)
        elif d["at"] + need > planned - 0.1: d = dict(d, at=max(0.0, planned - 0.1 - need))
        out.append((d, d["at"], d["at"] + need))
    return out

MANY = re.compile(r"\b(?:of|with|hill|heap|pile|stack|bag|sack|chest|jar|many|full|two|three|some)\b", re.I)      # "a hill of gold coins" is no coin

def _coin(p): s = f"{p['id']} {p['what']}".replace("_", " "); return bool(COIN.search(s)) and not MANY.search(s) and not p["who"]
def _kind(p):
    s = f"{p['id']} {p['what']}".replace("_", " ")
    return "coin" if _coin(p) else "cloth" if CLOTH.search(s) and not p["who"] else "alive" if p["who"] or ALIVE.search(s) else "heavy" if p["tall"] >= 0.3 else "light"

def sounds(stage, planned, given=()):
    """[{"at": the paper's second, "sound"}]: the sound of each move on its hit: the one its line names, else its usual one, but none within NEAR_S of a sound that is there already. given = the seconds of the sounds the paper placed itself."""
    out, had = [], [float(t) for t in given]; ps = {p["id"]: p for p in stage["pieces"]}; when = _when(stage, planned)
    for d, _a, h in when:
        if d.get("sound"): out.append({"at": round(h, 4), "sound": d["sound"]}); had.append(h)
    for d, _a, h in when:
        if d.get("sound") or any(abs(h - t) <= NEAR_S + 1e-9 for t in had): continue
        if d["do"] in ("comes", "goes", "leans", "nods", "shakes") and _letters(ps[d["who"]]): continue      # a word that slides in is seen, not heard
        s = MOVES[d["do"]].sound; k = _kind(ps[d["who"]]); k = _kind(ps[d["with"]]) if d.get("with") else k; out.append({"at": round(h, 4), "sound": s.get(k) or s.get("any") or s["light"]}); had.append(h)
    return sorted(out, key=lambda x: x["at"])


# ------------------------------------------------------------------ curves (v = 0..1 through a move, k = seconds since a hit)
def _cl(v, a=0.0, b=1.0): return a if v < a else b if v > b else v
def _ph(t, a, b): return _cl((t - a) / max(1e-6, b - a))
def _ss(v): v = _cl(v); return v * v * (3 - 2 * v)
def _eo(v, p=3.0): return 1 - (1 - _cl(v)) ** p
def _back(v, s=1.7): v = _cl(v) - 1; return v * v * ((s + 1) * v + s) + 1
def _lerp(a, b, v): return a + (b - a) * v
def _ring(k, f=5.0, d=7.0): return 0.0 if k <= 0 else math.exp(-d * k) * math.sin(2 * math.pi * f * k)
def _press(k, d=9.0, f=4.2): return 0.0 if k < 0 else math.exp(-d * k) * math.cos(2 * math.pi * f * k)      # full at once, rings out
def _bump(t, a, p, b): return 0.0 if t <= a or t >= b else _ss((t - a) / (p - a)) if t < p else 1 - _ss((t - p) / (b - p))
def _smooth(a, b, x): v = np.clip((x - a) / (b - a), 0, 1); return v * v * (3 - 2 * v)
def _shk(t, amp, seed=0.0, f=17.0):
    s = math.sin; c = math.cos; q = 2 * math.pi * f * t
    return amp * (s(q + seed) * .6 + s(q * 1.63 + seed * 2.1 + 1) * .4), amp * (c(q * .91 + seed * 1.7) * .6 + s(q * 1.37 + seed + 2) * .4)
def _rng(*key): return np.random.default_rng(zlib.crc32("|".join(map(str, key)).encode()))
def _arc(v, p0, p1, over):
    """A throw under one weight: `over` above the higher of the two places, then down on the goal."""
    h = p0[1] - min(p0[1], p1[1]) + over; q = h - (p0[1] - p1[1]); a, b = math.sqrt(max(h, 1)), math.sqrt(max(q, 1)); tu = a / (a + b); g = 2 * h / tu / tu
    return _lerp(p0[0], p1[0], v), p0[1] - g * tu * v + g * v * v / 2


# ------------------------------------------------------------------ the drawing: premultiplied layers, one resampling each
def _T(x, y): return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], np.float64)
def _S(x, y=None): return np.diag([x, x if y is None else y, 1.0])
def _R(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float64)
def _pm(a): a = a.astype(np.float32); a[..., :3] *= a[..., 3:] / 255; return np.clip(a + .5, 0, 255).astype(np.uint8)

def _pyr(a):
    """A premultiplied layer with an empty edge of two dots, and its half, quarter and eighth."""
    import cv2
    m = [cv2.copyMakeBorder(a, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))]
    while len(m) < 5 and min(m[-1].shape[:2]) >= 16: m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    return m

def _over(C, x0, y0, src, a=1.0):
    import cv2
    h, w = src.shape[:2]; d = C[y0:y0 + h, x0:x0 + w]
    if a < 1: src = cv2.convertScaleAbs(src, alpha=a)
    inv = cv2.bitwise_not(cv2.extractChannel(src, 3)); d[:] = cv2.add(cv2.multiply(d, cv2.merge([inv, inv, inv]), scale=1 / 255.), cv2.cvtColor(src, cv2.COLOR_BGRA2BGR))      # (a slice of three of four channels is copied dot by dot: six times as slow)

def _patch(P, Ms, size, a=1.0, gain=1.0):
    """(x0, y0, what is drawn there) of a layer P (pyramid) under the mean of the moves Ms (layer px -> canvas): several = its smear."""
    import cv2
    s0 = math.sqrt(abs(np.linalg.det(Ms[0][:2, :2]))); i = 0
    while i + 1 < len(P) and s0 < .6: i += 1; s0 *= 2
    s = P[i]; fx, fy = P[0].shape[1] / s.shape[1], P[0].shape[0] / s.shape[0]; h, w = s.shape[:2]
    N = [M @ _T(-2, -2) @ np.array([[fx, 0, (fx - 1) / 2], [0, fy, (fy - 1) / 2], [0, 0, 1]]) for M in Ms]; q = np.hstack([n @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1.]]) for n in N])
    x0, y0 = max(0, int(math.floor(q[0].min())) - 1), max(0, int(math.floor(q[1].min())) - 1); x1, y1 = min(size[0], int(math.ceil(q[0].max())) + 2), min(size[1], int(math.ceil(q[1].max())) + 2)
    if x1 <= x0 or y1 <= y0: return None
    acc = None; half = len(N) > 2 and (x1 - x0) * (y1 - y0) > 20000; w, h = ((x1 - x0) // 2, (y1 - y0) // 2) if half else (x1 - x0, y1 - y0)      # what is smeared far needs half the dots
    if len(N) > 2 and all(np.array_equal(M[:2, :2], Ms[0][:2, :2]) for M in Ms):      # it only slides: drawn once, laid down several times
        z = .5 if half else 1.0; c = q[:, :4]; ax, ay = int(math.floor(c[0].min())) - 1, int(math.floor(c[1].min())) - 1; bw, bh = int((c[0].max() - ax) * z) + 3, int((c[1].max() - ay) * z) + 3; one = cv2.warpAffine(s, (np.array([[z, 0, (z - 1) / 2], [0, z, (z - 1) / 2], [0, 0, 1]]) @ _T(-ax, -ay) @ N[0])[:2], (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); acc = np.zeros((h, w, 4), np.uint16)
        for n in N:
            X, Y = int(round((ax - x0 + n[0, 2] - N[0][0, 2]) * z)), int(round((ay - y0 + n[1, 2] - N[0][1, 2]) * z)); a0, b0, a1, b1 = max(0, X), max(0, Y), min(w, X + bw), min(h, Y + bh)
            if a1 > a0 and b1 > b0: acc[b0:b1, a0:a1] += one[b0 - Y:b1 - Y, a0 - X:a1 - X]
        acc = cv2.convertScaleAbs(acc, alpha=1.0 / len(N)); N = []
    for j, n in enumerate(N):
        r = cv2.warpAffine(s, ((np.array([[.5, 0, -.25], [0, .5, -.25], [0, 0, 1]]) if half else np.eye(3)) @ _T(-x0, -y0) @ n)[:2], (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        acc = _mean(acc, r, j)
    if half: acc = cv2.resize(acc, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    if gain != 1.0: v = cv2.extractChannel(acc, 3); acc = cv2.merge([*(cv2.min(c, v) for c in cv2.split(cv2.convertScaleAbs(acc, alpha=gain))[:3]), v])
    return x0, y0, acc

def _mean(acc, r, j):
    """The mean of j + 1 layers, one after the other."""
    import cv2
    return r if j == 0 else cv2.addWeighted(acc, j / (j + 1.0), r, 1 / (j + 1.0), 0)

def _put(C, P, Ms, a=1.0, gain=1.0):
    if a <= .004: return
    got = _patch(P, Ms if isinstance(Ms, list) else [Ms], (C.shape[1], C.shape[0]), a, gain)
    if got: _over(C, *got, min(1.0, a))

_C = {}      # what is drawn once: light, dust, drops, bubble, stars (small, for the whole process)
def _once(k, make):
    if k not in _C: _C[k] = make()
    return _C[k]

def _disc(p, c): y, x = np.mgrid[:128, :128].astype(np.float32); a = np.clip(1 - np.hypot(x - 63.5, y - 63.5) / 64, 0, 1) ** p; return _pyr(_pm(np.dstack([np.full_like(a, v) for v in c] + [a * 255])))
def _blob(C, x, y, rx, ry, a, p=1.3, c=(10, 18, 40), rot=0.0): _put(C, _once(("blob", p, c), lambda: _disc(p, c)), _T(x, y) @ _R(rot) @ _S(rx / 64., ry / 64.) @ _T(-64, -64), a)

def _glint(C, x, y, r, a, rot=0.0):
    def make():
        y_, x_ = np.mgrid[:128, :128].astype(np.float32); u, v = np.abs(x_ - 63.5) / 63.5, np.abs(y_ - 63.5) / 63.5
        q = np.clip(np.clip(1 - (u ** .5 + v ** .5), 0, 1) ** .8 * 1.6 + np.clip(1 - np.hypot(u, v) * 3.2, 0, 1) ** 1.5, 0, 1); return _pyr(_pm(np.dstack([np.full_like(q, 225), np.full_like(q, 252), np.full_like(q, 255), q * 255])))
    if r > 2: _put(C, _once("star", make), _T(x, y) @ _R(rot) @ _S(r / 64.) @ _T(-64, -64), a)

def _drop():
    y, x = np.mgrid[:64, :64].astype(np.float32); d = np.hypot((x - 32) / 26, (y - 32) / 20); hl = np.clip(1.3 - np.hypot(x - 24, y - 25) / 5, 0, 1)
    a = np.maximum(np.clip((1 - d) * 20, 0, 1) * (.30 + .6 * np.clip((d - .5) * 2, 0, 1)), hl); return _pyr(_pm(np.dstack([np.full_like(d, 255), 240 - 30 * (1 - hl), 215 + 40 * hl, a * 255])))

def _skin(torn=0):
    """A soap bubble drawn by code (no cutter takes glass out of a picture): the bright rim, its colors, two windows of light; torn = the same in rags, for the two frames of its bursting."""
    n = 512; y, x = np.mgrid[:n, :n].astype(np.float32); x, y = (x - n / 2 + .5) / (n * .49), (y - n / 2 + .5) / (n * .49); d = np.hypot(x, y); p = np.arctan2(y, x); ins = np.clip((1 - d) * n * .49, 0, 1)
    film = 1.0 * d ** 5 + .34 * np.sin(p * 2 + .6 + d * 2) + .20 * np.sin(p * 3 - 1.2) + .10 * np.sin(p * 5 + d * 9); col = [.60 + .40 * np.cos(2 * np.pi * (film + s)) for s in (.0, .44, .80)]; col[1] = col[1] * .88      # blue, green, red: rose, blue, green and gold by turns
    rim = np.exp(-((d - .905) / .095) ** 2) * .95 * (.75 + .25 * np.sin(p * 2 + 2.1)) + np.exp(-((d - .972) / .016) ** 2) * .6 + .10 * np.clip(d, 0, 1) ** 5; a = np.clip(rim + .02, 0, .95)
    white = np.zeros_like(d)
    for cx, cy, l, w, r, g in ((-.50, -.60, .24, .075, -.70, 1.), (.62, -.50, .11, .045, .75, .8), (-.80, -.34, .10, .035, -1.15, .7), (.70, .52, .13, .04, -.70, .75), (-.38, .76, .12, .04, .45, .6)):
        u, v = (x - cx) * math.cos(r) + (y - cy) * math.sin(r), -(x - cx) * math.sin(r) + (y - cy) * math.cos(r); v = v - .9 * u * u * (1 if cy < 0 else -1); white = np.maximum(white, g * np.clip((1.15 - np.hypot(u / l, v / w)) * 5, 0, 1))
    col = [c * (1 - white) + white for c in col]; edge = np.exp(-((d - .978) / .012) ** 2) * .75 + .8 * np.clip(1 - d / .75, 0, 1) ** .5; edge = np.minimum(edge, 1); col = [c + (1 - c) * edge for c in col]; a = np.maximum(a, white * .92) * ins
    if torn: a = a * (1 - .75 * white)
    if torn: g = np.random.default_rng(torn); a = a * np.clip(sum(np.cos(f * p + g.uniform(0, 6)) / f ** .5 for f in (3, 5, 8, 13)) * 2.2, 0, 1)
    return _pyr(_pm(np.dstack([c * 255 for c in col] + [a * 255])))

def _bubble(C, x, y, r, t, wob=.02, rot=0.0):
    """The skin swims: its outline is a slow wave (worked on a coarse net)."""
    import cv2
    if r < 3: return
    P = _once("skin", _skin); i = 0
    while i + 1 < len(P) and r / 251. * 2 ** i < .6: i += 1
    s = P[i]; k = s.shape[0] / 2.; m = r * 1.12 + 4; x0, y0, x1, y1 = max(0, int(x - m)), max(0, int(y - m)), min(C.shape[1], int(x + m)), min(C.shape[0], int(y + m))
    if x1 <= x0 or y1 <= y0: return
    g = 12; gx, gy = np.meshgrid(x0 + np.arange((x1 - x0) // g + 3, dtype=np.float32) * g, y0 + np.arange((y1 - y0) // g + 3, dtype=np.float32) * g); dx, dy = gx - x, gy - y; p = np.arctan2(dy, dx)
    d = np.hypot(dx, dy) / (1 + wob * (np.cos(2 * p + t * 23) * .6 + np.cos(3 * p - t * 31 + 1) * .4 + np.cos(4 * p + t * 41) * .25)) / r * (k * 251 / 258.); a = math.radians(rot)
    _over(C, x0, y0, _bent(s, k + d * np.cos(p - a), k + d * np.sin(p - a), x1 - x0, y1 - y0, g))

def _bent(s, u, v, w, h, g=12):
    """The layer s read at the places u, v, which are given on a net of g dots."""
    import cv2
    grid = _once(("net", w, h, g), lambda: cv2.convertMaps(*np.meshgrid(np.arange(w, dtype=np.float32) / g, np.arange(h, dtype=np.float32) / g), cv2.CV_16SC2)) if len(_C) < 60 else cv2.convertMaps(*np.meshgrid(np.arange(w, dtype=np.float32) / g, np.arange(h, dtype=np.float32) / g), cv2.CV_16SC2)
    u, v = (cv2.remap(q.astype(np.float32), grid[0], grid[1], cv2.INTER_LINEAR) for q in (u, v)); return cv2.remap(s, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

def _pop(C, x, y, r, k, seed=0, dot=1.0):
    """k seconds after a bubble burst: a torn skin for two frames, a ring of fine spray, drops that fall."""
    if not 0 <= k <= .55: return
    if k < .067: v = k / .067; _put(C, _once(("torn", seed % 3), lambda: _skin(1 + seed % 3)), _T(x, y) @ _S(r * (1.05 + .35 * v) / 251.) @ _T(-258, -258), 1 - .55 * v); _blob(C, x, y, r * 1.25, r * 1.25, .5 * (1 - v), 2.0, (255, 255, 255))
    g = _rng("pop", seed); P = _once("drop", _drop); n = 8 + int(10 * min(2., r / (200. * dot))); e = (1 - math.exp(-5 * k)) / 5
    for i in range(n):
        an = (i + g.uniform(-.3, .3)) * 2 * math.pi / n; sp = g.uniform(1.5, 3.2) * r * 2; z = g.uniform(.5, 1) if i % 3 else 1.5; q = r * .98 + sp * e
        _put(C, P, _T(x + math.cos(an) * q, y + math.sin(an) * q + 1500 * dot * k * k) @ _R(math.degrees(an)) @ _S(z * .26 * dot * (r / (220. * dot)) ** .5) @ _T(-34, -34), _cl(1.2 - k / .42))

def _dust(C, x, y, w, k, seed, col):
    """Little clouds that run out along the ground from under what landed."""
    if not 0 <= k < .5: return
    g = _rng("dust", seed); v = k / .5
    for i in range(10):
        s = -1 if i % 2 else 1; q = g.uniform(.4, 1.); r = w * g.uniform(.10, .20) * (.5 + 1.1 * _eo(v)); _blob(C, x + s * w * (.42 + q * .55 * _eo(v, 2.5)), y - r * .35 - w * .10 * q * v, r, r * .72, .55 * (1 - v) ** 1.6, 1.1, col)


# ------------------------------------------------------------------ a piece as it is laid
def _solid(a):
    """Left, top, right, bottom of what is not see-through."""
    m = a[..., 3] > 40; x, y = np.nonzero(m.any(0))[0], np.nonzero(m.any(1))[0]; return (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1) if len(x) and len(y) else None

def _cut(path):
    """A cut-out, or None: not there, no picture, nothing solid in it, or no see-through ground."""
    import cv2
    try: a = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    except Exception: return None
    if a is None or a.ndim != 3 or a.shape[2] != 4 or min(a.shape[:2]) < 4: return None
    if a.dtype != np.uint8: a = (a / 257).astype(np.uint8)
    return a if a[..., 3].min() < 128 and _solid(a) else None

def _glyphs(word):
    """[(a letter's picture, its middle and its width in heights of the word)]: our caption letters, white with a thick black line and a soft shadow; gold when the word is GOLD or money."""
    import cv2
    from PIL import Image, ImageDraw
    try: from whatifs.media import font; f = font(300)
    except Exception: from PIL import ImageFont; f = ImageFont.load_default(300)
    st, out, x = 28, [], 0.0; gold = bool(re.search(r"GOLD|MONEY|RICH|[$]", word)); top, low = f.getbbox("HE")[1], f.getbbox("HE")[3]; tall = max(1, low - top)
    for c in word:
        w = f.getlength(c)
        if c != " ":
            b = f.getbbox(c, stroke_width=st); im = Image.new("RGBA", (int(b[2] - b[0]) + 40, tall + 2 * st + 90)); at = (20 - b[0], 30 + st - top); d = ImageDraw.Draw(im); d.text(at, c, font=f, fill=(0, 0, 0, 255), stroke_width=st, stroke_fill=(0, 0, 0, 255)); a = np.array(im).astype(np.float32)
            up = Image.new("L", im.size); ImageDraw.Draw(up).text(at, c, font=f, fill=255); q = np.array(up).astype(np.float32)[..., None] / 255; v = np.clip((np.arange(im.size[1]) - 30 - st) / tall, 0, 1)[:, None, None]
            ink = np.array([90, 238, 255]) * (1 - v) + np.array([0, 172, 248]) * v if gold else np.array([255, 255, 255.]) * np.ones_like(v); sh = np.roll(cv2.GaussianBlur(a[..., 3], (0, 0), 12), 12, 0) * .45
            al = np.maximum(a[..., 3], sh * (1 - a[..., 3] / 255) + a[..., 3]); out.append((np.dstack([(q * ink), al]).clip(0, 255).astype(np.uint8), (x + w / 2) / tall, (30 + st, tall)))
        x += w + 10
    return out, x / tall

def _deep(c): return 255 * (np.asarray(c, np.float64) / 255.) ** np.array([1.4, 1.42, 1.1]) * .93      # the same color in its own shade: gold goes brown, never green

def _spun(a, box):
    """24 pictures of a flat round thing through half a turn about its own middle: its face narrows, its milled edge comes."""
    import cv2
    x0, y0, x1, y1 = box; D = 300; f = cv2.resize(_pm(a[y0:y1, x0:x1]), (D, D), interpolation=cv2.INTER_AREA); body = f[f[..., 3] > 200][:, :3]; mean = body.mean(0) if len(body) else np.array([60, 180, 240.]); out = []; yy = np.arange(D + 40, dtype=np.float32) - (D + 40) / 2; mill = np.arcsin(np.clip(yy / (D / 2), -1, 1)) * 34
    for i in range(24):
        th = math.pi * i / 24; c, s = math.cos(th), math.sin(th); w = max(4, int(D * abs(c))); C = np.zeros((D + 40, D + 40, 4), np.uint8); mid = (D + 40) / 2.; e = .15 * D * s; col = (.86 + .14 * np.cos(mill))[:, None] * _deep(mean)[None]; el = np.zeros(C.shape[:2], np.uint8)
        for q in np.linspace(-.5, .5, max(2, int(e / 2) + 1)): cv2.ellipse(el, (int((mid + q * e) * 16), int(mid * 16)), (int(w / 2. * 16), int(D / 2. * 16)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        C[..., :3] = np.clip(col[:, None] * (el[..., None] / 255.), 0, 255); C[..., 3] = el; side = -1 if c >= 0 else 1
        if abs(c) > .02: _over4(C, cv2.convertScaleAbs(cv2.resize(f, (w, D), interpolation=cv2.INTER_AREA), alpha=1.0), mid + side * e / 2 - w / 2., 20, .93 + .07 * abs(c))
        out.append(_pyr(C))
    return out

def _over4(C, src, x, y, light):
    x, y = int(round(x)), int(round(y)); h, w = src.shape[:2]; d = C[y:y + h, x:x + w].astype(np.float32); s = src.astype(np.float32); s[..., :3] *= light; d[:] = d * (1 - s[..., 3:] / 255) + s; C[y:y + h, x:x + w] = np.clip(d, 0, 255).astype(np.uint8)

def _shadowed(a):
    """(a layer with a soft dark ring of shadow round it, how much wider it became on each side)."""
    import cv2
    m = max(a.shape[:2]) // 7; a = cv2.copyMakeBorder(a[2:-2, 2:-2], m, m, m, m, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); s = cv2.GaussianBlur(a[..., 3], (0, 0), m * .42).astype(np.float32) * .72; f = 1 - a[..., 3:].astype(np.float32) / 255
    b = a.astype(np.float32) + np.dstack([s * .14, s * .06, s * .03, s]) * f; return _pyr(np.clip(b, 0, 255).astype(np.uint8)), m

class _Piece:
    """One piece: its drawings, where its foot, its middle and its parts are, and its moves."""
    def __init__(self, p, files, boxes, twins, most, size=(W, H)):
        import cv2
        W, H = self.size = size; self.p, self.id, self.kind, self.z = p, p["id"], _kind(p), 0.0; self.soft = self.kind == "alive"; self.stand = _stands(p) and not _letters(p); self.imgs, self.ok = {}, True; self.big = p["tall"] * max([1.0] + [q["tall"] / max(.01, p["tall"]) for q in p.get("keys", []) if "tall" in q]); self.spun = None; self.dim = {}; self.parts = [(0.0, 0.0)]; self.moves = []; self.kicks = []; self.wide = 1.0; self.many = False
        if _letters(p):
            g, wide = _glyphs(p["letters"]); fit = min(1.0, .94 * W / max(1., wide * self.big * H)); self.fit = fit; self.parts = []; self.ok = bool(g); self.wide = wide * fit
            for i, (a, x, (top, tall)) in enumerate(g): self.imgs[str(i)] = NS(P=_pyr(_pm(a)), cx=a.shape[1] / 2., by=top + tall, hs=tall, box=None, a=a.shape); self.parts.append(((x - wide / 2) * fit, 0.0))
            return
        self.fit = 1.0; first = None
        for i in [self.id] + twins:
            a = _cut(files[i]) if isinstance(files, dict) and files.get(i) else None
            if a is None:
                if i == self.id: self.ok = False; return
                continue      # a twin that is not there: the first drawing stays
            sol = _solid(a); s = min(1.0, max(64., most * self.big * H * 1.1) / (sol[3] - sol[1]), 2400. / max(a.shape[:2]))
            if i == self.id and self.kind == "coin" and abs((sol[2] - sol[0]) / (sol[3] - sol[1]) - 1) < .16 and abs((a[sol[1]:sol[3], sol[0]:sol[2], 3] > 128).mean() - math.pi / 4) < .05: self.spun = _spun(a, sol)
            b = cv2.resize(_pm(a), None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else _pm(a); fx, fy = b.shape[1] / a.shape[1], b.shape[0] / a.shape[0]
            q = NS(P=_pyr(b), cx=(sol[0] + sol[2]) / 2. * fx, by=sol[3] * fy, hs=(sol[3] - sol[1]) * fy, a=b.shape, raw=a.shape)
            if first is None: first = q; self.wide = (sol[2] - sol[0]) / (sol[3] - sol[1]); low = np.nonzero(a[max(0, sol[3] - max(3, (sol[3] - sol[1]) // 20)):sol[3], :, 3].max(0) > 120)[0]; self.span = ((low[0] * fx - q.cx) / q.hs, (low[-1] * fx - q.cx) / q.hs) if len(low) else (-.3, .3); self.top = self._top(a, sol); self.clear = self._clear(a, sol)
            elif a.shape == first.raw: r = b.shape[0] / first.a[0]; q.cx, q.by, q.hs = first.cx * r, first.by * r, first.hs * r      # the same picture with another face: it lies exactly where the first one lay
            self.imgs[i] = q
        self.boxes = {i: {str(k).replace("_", " "): v for k, v in boxes[i].items()} for i in self.imgs if isinstance(boxes, dict) and isinstance(boxes.get(i), dict)}

    def _top(self, a, sol):
        """How high it is in its middle: what is set down on it stands there."""
        c = a[:, max(0, (sol[0] + sol[2]) // 2 - 3):(sol[0] + sol[2]) // 2 + 4, 3].max(1); y = np.nonzero(c > 120)[0]; return (sol[3] - y[0]) / (sol[3] - sol[1]) if len(y) else 1.0

    def _clear(self, a, sol):
        """(u, v, height) of the largest upright picture of our format that lies wholly inside the piece: it is what fills the lens when it covers."""
        import cv2
        m = cv2.resize(((a[sol[1]:sol[3], sol[0]:sol[2], 3] > 200) * 255).astype(np.uint8), (max(2, int(160 * self.wide)), 160), interpolation=cv2.INTER_AREA) > 250; I = np.pad(np.cumsum(np.cumsum(m.astype(np.int32), 0), 1), ((1, 0), (1, 0))); hh, ww = m.shape
        for h in range(158, 8, -2):
            w = max(1, int(math.ceil(h * self.size[0] / self.size[1])))
            if w > ww: continue
            S = I[h:, w:] - I[:-h, w:] - I[h:, :-w] + I[:-h, :-w]; k = np.argwhere(S == h * w)
            if len(k): y, x = k[np.argmin(np.hypot(k[:, 0] + h / 2 - hh / 2, k[:, 1] + w / 2 - ww / 2))]; return ((x + w / 2) - ww / 2) / 160., 1 - (y + h / 2) / 160., h / 160.
        return 0.0, .5, .25

    def at(self, part, img=None):
        """(u, v) of one of its parts, in heights from the middle of its foot."""
        if _letters(self.p): return 0.0, .5
        b = next((q[part] for q in (self.boxes.get(img or self.id, {}), self.boxes.get(self.id, {})) if part in q), None); g = self.imgs[self.id]
        try: x, y, w, h = (float(v) for v in b); u = ((x + w / 2) * g.a[1] - g.cx) / g.hs; v = (g.by - (y + h / 2) * g.a[0]) / g.hs; return (u, v) if math.isfinite(u + v) else WHERE[part]
        except (TypeError, ValueError): return WHERE.get(part, (0.0, self.top if part == "" and not self.soft else .5))


# ------------------------------------------------------------------ the shot as it is laid: every time is a real second from here on
class _Shot:
    def __init__(self, stage, files, boxes, planned, secs, fps=30, size=(W, H)):
        self.W, self.H = size; self.k = self.H / 1920; self.U = 1080 * self.k; self.much = self.W / self.H / .5625      # k = what a dot of a Short is here; U = the width a Short of this height has: sizes and ways go by the height, only places go by the width; much = so many Shorts lie side by side in it
        self.secs, self.fps = max(0.1, secs), fps; planned = max(0.1, planned); self.r = r = self.secs / planned; q = min(1.0, r); twins = {}
        for t in stage["twins"]: twins.setdefault(t["of"], []).append(t["id"])
        far = {d["who"]: 1.3 for d in stage["do"] if d["do"] in ("comes", "covers")}; self.ps, self.order = {}, []
        for k, p in enumerate(stage["pieces"]):
            x = _Piece(p, files, boxes, twins.get(p["id"], []), far.get(p["id"], 1.0), size)
            if x.ok: x.z = float(k); self.ps[x.id] = x; self.order.append(x)
        for x in self.order: x.keys = [dict(k, t=k["t"] * r) for k in x.p.get("keys", [])]; x.seed = zlib.crc32(x.id.encode()) % 997
        self.bub, self.crowd, self.fx, self.blown = [], [], [], {}
        for d, a, h in _when(stage, planned):
            x = self.ps.get(d["who"])
            if x is None: continue
            law = MOVES[d["do"]]; c = r if law.lasts else q; hit = round(h * r * fps) / fps; m = NS(do=d["do"], d=d, c=c, hit=hit, t0=hit - c * (h - a), secs=_secs(d), who=x, goal=self._goal(d.get("to")), new=not x.moves and d.get("from") != "lens" and x.p["on"] in ONS[1:]); x.moves.append(m)      # new = a cloth that hangs nowhere comes up from below
            if m.do in ("flies", "leans", "nods", "becomes", "hops") and m.goal and m.goal[0] == "piece" and m.goal[1] is x: m.goal = None
            if m.do == "blows": self.bub.append(m); m.held = self.ps.get(d.get("holds", ""))
            if m.do == "drains" and not _letters(x.p): x.many = True
            if m.do in ("drains", "bursts") or m.do == "drops" and d.get("n", 1) > 1 or m.do == "covers" and self._small(x): self.crowd.append(m)
        for m in self.bub:      # what a bubble holds is unseen until it is blown, and goes on from the place where it popped
            if m.held and m.held is not m.who and not self._under(m.held, m.who) and m.held.id not in self.blown: self.blown[m.held.id] = m; m.free = any(q.t0 >= m.hit - .1 and q.do in ("flies", "drops", "goes") for q in m.held.moves)
            else: m.held = m.held if m.held and not self._under(m.held, m.who) else None; m.free = False
        self._untangle(); self._answers()

    def _untangle(self):
        """Nobody's place hangs on a place that hangs on his own (two that fly to one another): such a goal is where the other stood at first."""
        on = {i: {split(x.p["on"])[0]} & set(self.ps) for i, x in self.ps.items()}
        for i, m in self.blown.items(): on[i].add(m.who.id)
        def leads(a, b, seen): return a == b or any(leads(c, b, seen | {a}) for c in on[a] - seen)
        for i in list(self.blown):
            if leads(self.blown[i].who.id, i, frozenset()): on[i].discard(self.blown[i].who.id); self.blown[i].held = None; self.blown.pop(i)
        for x in self.order:
            for m in x.moves:
                if m.do not in ("flies", "drops", "goes") or not m.goal or m.goal[0] != "piece": continue
                y = m.goal[1]
                if leads(y.id, x.id, frozenset()): a = self.point(y, self.rest(y), *y.at(m.goal[2])); m.goal = ("place", a[0], a[1])
                else: on[x.id].add(y.id)

    def _small(self, x): return x.p["tall"] < .3 and x.kind != "cloth" and x.kind != "alive" and not _letters(x.p)
    def _under(self, a, b):
        """Does b stand on a?"""
        for _ in range(8):
            if b is None or b.p["on"] in ONS: return False
            b = self.ps.get(split(b.p["on"])[0])
            if b is a: return True
        return False
    def _goal(self, g):
        if isinstance(g, (list, tuple)): return "place", g[0] * self.W, g[1] * self.H
        if not g or g in SIDES + ("lens", "up", "around", "back"): return ("side", g) if g else None
        i, part = split(g); return ("piece", self.ps[i], part) if i in self.ps else None

    def _answers(self):
        """Whoever is hit gives way; dust and light lie where something lands."""
        for x in self.order:
            for m in x.moves:
                k = m.hit; size = _cl(x.p["tall"] / .35, .25, 1.4); g = m.goal
                if m.do in ("flies", "drops") and g and g[0] == "piece" and len(x.parts):
                    u, v = g[1].at(g[2]); g[1].kicks.append((k, .55 * size * _cl(.45 / max(.1, g[1].p["tall"]), .5, 1.6), u, v)); self.fx.append(("glint", k, m, .9 if x.kind == "coin" else .6))
                elif m.do == "drops":
                    self.fx.append(("dust", k, m, size)); self.fx += [("glint", k, m, .8)] if x.kind == "coin" else []
                    if x.p["tall"] >= .3 and x.kind != "cloth": [q.kicks.append((k + .02, .5 * size, 0.0, None)) for q in self.order if q is not x and q.stand]
                elif m.do == "hops" and x.stand: self.fx.append(("dust", k, m, .5 * size))
                elif m.do == "becomes": self.fx.append(("glint", k + .04, m, 1.3))
                elif m.do == "comes" and x.kind == "coin": self.fx.append(("glint", k, m, .7))

    # ---- where a piece is
    def _keyed(self, x, t):
        """Its place as its file says it, its keys on the way: (x, y, height, turn, seen)."""
        p = x.p; b = {"x": p["x"], "y": p["y"], "tall": p["tall"] * x.fit, "turn": p.get("turn", 0.0), "show": True}
        for n in b:
            said = [k for k in x.keys if n in k]
            if not said: continue
            was = [k for k in said if k["t"] <= t + 1e-6]
            if n == "show": b[n] = was[-1][n] if was else not said[0][n] if said[0]["t"] > 0 else said[0][n]; continue
            f = x.fit if n == "tall" else 1.0
            if not was: a, z = {"t": 0.0, n: b[n] / f}, said[0]      # from where it stands to its first key
            else: a = was[-1]; z = next((k for k in said if k["t"] > t + 1e-6), None)
            b[n] = f * (a[n] if z is None else _lerp(a[n], z[n], (_ss if z["t"] - a["t"] > .3 else lambda v: _back(v, 1.5))((t - a["t"]) / max(1e-6, z["t"] - a["t"]))))      # a quick key goes a little beyond itself and back
        return b["x"] * self.W, b["y"] * self.H, b["tall"] * self.H, b["turn"], b["show"]

    def pose(self, x, t, part=0, deep=0):
        """Everything that is true of one piece at the real second t."""
        px, py, h, turn, show = self._keyed(x, t); s = NS(x=px, y=py, h=h, turn=turn, show=show, sx=1.0, sy=1.0, bend=0.0, nod=0.0, br=0.0, wave=0.0, lag=0.0, spin=0.0, flat=0.0, lift=0.0, img=x.id if not _letters(x.p) else str(part), top=False, stuck=None, dent=0.0, du=(0.0, 0.0), full=0.0, alpha=1.0, a=0.0, clip=None)
        up = self.ps.get(split(x.p["on"])[0]) if x.p["on"] not in ONS else None
        if up is not None and deep < 6:      # it is carried by what it stands on or hangs from
            u, v = up.at(split(x.p["on"])[1]); q0 = self.rest(up); q1 = self.pose(up, t, 0, deep + 1); a0, a1 = self.point(up, q0, u, v), self.point(up, q1, u, v); free = x.p.get("free", [])
            if "x" in free: s.x = a0[0]
            if "y" in free: s.y = a0[1]
            r = math.radians(a1[2] - a0[2]); dx, dy = s.x - a0[0], s.y - a0[1]; g = q1.h / max(1.0, q0.h); s.x, s.y = a1[0] + g * (dx * math.cos(r) - dy * math.sin(r)), a1[1] + g * (dx * math.sin(r) + dy * math.cos(r)); s.h *= g; s.turn += a1[2] - a0[2]; s.show = s.show and q1.show; s.stuck = up
        b = self.blown.get(x.id)
        if b is not None:
            if t < b.hit: s.show = False      # the bubble draws it
            elif b.free: s.x, s.y, _r = self.blow(b, b.hit - 1e-4); s.turn = 0.0
            else: s.show = False
        if x.many: s.show = False      # it is there only as the many that drain
        word = _letters(x.p); ox = x.parts[part][0] if part < len(x.parts) else 0.0; late = .035 * part if word else 0.0
        if word: s.x += ox * h / max(.01, x.fit)
        n = x.seed * .37 + part * 1.7
        if x.soft: s.br = math.sin(t * 5.0 + n); s.bend += .55 * math.sin(t * 2.3 + n)
        elif not s.stuck and x.p["on"] == "air" and not x.keys and not any(m.do == "drains" for m in x.moves): s.y += (.0012 if word else .0035) * self.H * math.sin(t * 2.6 + n); s.turn += (.8 if word else 1.6) * math.sin(t * 1.9 + n)
        if x.kind == "cloth": s.wave = .35
        if x.kind == "coin": s.spin = .035 + .03 * math.sin(t * 2.1 + n) if x.p["on"] == "air" else 0.0; s.flat = 0.0 if x.p["on"] == "air" and s.stuck is None or s.stuck is not None and " " in x.p["on"] else 1.0
        first = next((m for m in x.moves if m.do not in ("leans", "nods", "shakes", "becomes")), None)
        if first is not None and t < first.t0 + late and (first.do == "comes" or first.do == "drops" and first.goal is None or first.do == "covers" and first.new): s.show = False
        for m in x.moves:
            k = (t - m.t0 - late) / m.c
            if k >= -1e-6 or m.do == "covers" and m.d.get("from") == "lens": MOVES[m.do].how(self, s, x, m, max(0.0, k), part)
        for a, amp, u, v in x.kicks:
            k = t - a
            if 0 <= k < 1.2:
                e = amp * _press(k); s.sy *= 1 - .055 * e; s.sx *= 1 + .035 * e
                if v is not None: s.dent += e; s.du = (u, v); s.bend += 3.2 * amp * _ring(k, 2.8, 5) * (1 if u <= 0 else -1)
                else: s.lift += 9 * self.k * amp * abs(math.sin(k * 14)) * math.exp(-7 * k)
        return s

    def rest(self, x):
        """How it stands before anything happens."""
        px, py, h, turn, _show = self._keyed(x, 0.0); return NS(x=px, y=py, h=h, turn=turn, sx=1.0, sy=1.0, bend=0.0, nod=0.0, br=0.0, wave=0.0, lag=0.0, lift=0.0, dent=0.0, du=(0.0, 0.0), show=True, img=x.id, a=0.0)

    # ---- the twelve words: s = what is true now, k = seconds since the move began (its own, unstretched)
    def _out(self, s, x, side):
        """How far it is from here to where nobody sees it."""
        w, hh = .5 * x.wide * s.h + 60 * self.k, s.h + 80 * self.k; mid = .5 if x.stand else 0.0
        return {"left": (-s.x - w, 0), "right": (self.W - s.x + w, 0), "above": (0, -s.y - (60 * self.k if x.stand else hh / 2)), "below": (0, self.H - s.y + (hh if x.stand else hh / 2)), "far": (0, 0), "near": (0, 0)}.get(side, (0, 0)) + (mid,)

    def _comes(self, s, x, m, k, part):
        side = m.d["from"]; dx, dy, _m = self._out(s, x, side); a = m.secs * .4; u = _cl(k / a); e = 1 - _back(u, 2.1); q = k - a
        if side == "below" and s.stuck is not None and x.stand: s.clip = s.y; dy = 1.02 * s.h; e = 1 - _back(u, .9)      # up from behind the edge of what it stands on, not from under the picture
        if side in ("far", "near"): z = _lerp(.06 if side == "far" else 4.0, 1.0, _back(u, 1.6) if side == "far" else _eo(u)); h0 = s.h; s.h *= max(.03, z * (1 + .05 * _ring(q, 4, 8))); self._faces(s, x, h0, _cl((z - 1) / 3)) if side == "near" else None; s.alpha = _cl(u * 4) if side == "near" else 1.0; return
        g = .035 * min(s.h, 1100 * self.k) * (1 if x.stand or part else .8); r = _ring(q, 4.6, 8.5); s.x += dx * e - (g * r * np.sign(dx) if dx else 0); s.y += dy * e - (g * r * np.sign(dy) if dy else 0)
        w = np.sign(dx) * _cl(5.0 / max(.1, x.p["tall"]), 6.5, 13) * (1.0 if q <= 0 else math.exp(-6.5 * q) * math.cos(q * 17)); s.bend += w * (1.0 if x.soft else 0.0); s.turn += 0.0 if x.soft else w * (.45 if x.stand else .9); s.lag += w * .0008
        if dy: s.sy *= 1 + (.10 * (1 - u) if q <= 0 else -.07 * _press(q)); s.sx *= 1 - (.05 * (1 - u) if q <= 0 else -.045 * _press(q))
        if x.kind == "coin": s.spin += 2.0 * (1 - _eo(u, 1.5)); s.flat *= u

    def _goes(self, s, x, m, k, part):
        w = m.secs * MOVES["goes"].hit; g = m.goal; wind = _ss(k / w)
        if g and g[0] != "side":      # to another place of the picture: it stays there
            tx, ty, _t = self._to(g, x, k * m.c + m.t0); dx, dy = tx - s.x, ty - s.y; u = _ph(k, w * .6, m.secs); e = _back(u, 1.25) - .06 * wind * (1 - _cl(u * 5)); s.x += dx * e; s.y += dy * e; q = k - m.secs; v = np.sign(dx) * (-1 if u > 0 else .5) * 9 * (wind if u <= 0 else (1 - u) if q <= 0 else 0) + (7 * np.sign(dx) * _ring(q, 3, 6) if q > 0 else 0)
        else:
            side = g[1] if g else "right"; dx, dy, _m = self._out(s, x, side); u = _cl((k - w) / (m.secs - w)); e = u ** 2.1
            if side in ("far", "near", "lens"): h0 = s.h; s.h *= (1 + .06 * wind) * (_lerp(1, .04, e) if side == "far" else _lerp(1, 7, e)); v = 0.0; self._faces(s, x, h0, _cl(3 * e)) if side != "far" else None
            else: b = .07 * min(s.h, 900 * self.k) * wind * (1 - u); s.x += dx * e - np.sign(dx) * b; s.y += dy * e - np.sign(dy) * b; v = -np.sign(dx) * (10 * wind * (1 - _cl(u * 3)) * -.6 + 15 * _cl(u * 2.5)); s.sy *= 1 - .07 * wind * (1 - _cl(u * 4)); s.sx *= 1 + .045 * wind * (1 - _cl(u * 4))
            if u >= 1: s.show = False
        s.bend += v if x.soft else 0.0; s.turn += 0.0 if x.soft else v * .5

    def _faces(self, s, x, h0, e):
        """It grows at the lens round its face (a thing: its middle), not round its foot, and comes to the middle: e = how far."""
        u, v = x.at("face") if x.soft else (0.0, .5); v -= 0.0 if x.stand else .5; fx, fy = s.x + u * h0, s.y - v * h0; s.top = s.top or e > .03; s.x, s.y = _lerp(fx, self.W / 2, e) - u * s.h, _lerp(fy, .44 * self.H, e) + v * s.h

    def _to(self, g, x, t, s=None):
        """The goal as a place of the picture now, and how it is turned there; s = the state of who sits there already: it is seen as long as its goal is."""
        if g[0] == "place": return g[1], g[2], 0.0
        u, v = g[1].at(g[2]); q = self.pose(g[1], t, 0, 1)
        if s is not None: s.show = s.show and q.show
        return self.point(g[1], q, u, v)

    def _flies(self, s, x, m, k, part):
        g = m.goal or ("side", "lens"); u = _cl(k / m.secs); s.top = True; flip = 1 if x.kind == "coin" else 0
        if g[0] == "side":
            if g[1] == "lens": z = 1 / (1 - .90 * u ** 1.1); s.x = _lerp(s.x, self.W / 2, .5 * u); s.y = _lerp(s.y, self.H * .46, .6 * u) - .05 * self.H * 4 * u * (1 - u); s.h *= min(z, 9)
            else: dx, dy, _m = self._out(s, x, g[1]); x1, y1 = s.x + dx, s.y + dy; s.x, s.y = _arc(u, (s.x, s.y), (x1, y1), .10 * self.H) if g[1] in ("left", "right", "below") else (s.x + 60 * self.k * math.sin(3 * u), s.y + dy * u ** 1.3)
            s.spin += flip * 2.4 * u; s.turn += (0 if flip else 200 * u if not x.soft else -14 * u); s.flat *= 1 - _cl(u * 4)
            if u >= 1: s.show = False
            return
        tx, ty, ta = self._to(g, x, k * m.c + m.t0, s if u >= 1 else None); far = math.hypot(tx - s.x, ty - s.y); on = g[0] == "piece"; h = s.h; rest = .5 * h * (.42 if flip and on else 1.0)
        ty -= (0 if x.stand else rest * .75) if on else 0      # it sits on its goal, it is not sunk into it
        x0 = s.x; s.x, s.y = _arc(u, (s.x, s.y), (tx, ty), _cl(.35 * far, .03 * self.H, .12 * self.H)) if u < 1 else (tx, ty); q = k - m.secs; dirn = 1 if tx >= x0 else -1
        s.flat = _lerp(s.flat * (1 - _cl(u * 5)), 1.0 if on else s.flat, _ss((u - .72) / .28)); end = .355 if on else 2 * s.spin; s.spin = (end - (1 - u) * (round(2 + m.secs * 2) + end - 2 * s.spin)) / 2 if flip else 0.0      # it comes down with its face to us, never on its edge
        if not flip: s.turn += dirn * (-10 * math.sin(math.pi * u) if x.soft else 360 * round(max(1, far / (900 * self.k))) * _ss(u) if u < 1 and x.p["tall"] < .3 and not _letters(x.p) else -14 * math.sin(math.pi * u))
        s.lag -= dirn * .02 * math.sin(math.pi * u)
        if on and u >= 1: s.stuck = g[1]; s.turn += ta
        if q >= 0: s.y -= .10 * h * abs(math.sin(q * 15)) * math.exp(-9 * q); s.turn += 9 * _ring(q, 5, 7); s.sy *= 1 - .16 * _press(q) * (0 if flip else 1); s.sx *= 1 + .10 * _press(q) * (0 if flip else 1); s.wob = _ring(q, 7, 9)

    def _drops(self, s, x, m, k, part):
        u = _cl(k / m.secs); q = k - m.secs; g = m.goal; heavy = x.p["tall"] >= .3 or x.soft; s.a = 0.0
        if g is not None: x0, y0 = s.x, s.y; tx, ty, ta = self._to(g, x, k * m.c + m.t0, s if u >= 1 else None); on = g[0] == "piece"; ty -= (0 if x.stand else .5 * s.h * (.32 if x.kind == "coin" else .75)) if on else 0; s.x = _lerp(x0, tx, _ss(u)); s.y = _lerp(y0, ty, u * u); s.turn += ta if u >= 1 and on else 0; s.stuck = g[1] if u >= 1 and on else s.stuck; s.top = True
        else: _dx, dy, _m = self._out(s, x, "above"); s.y += dy * (1 - u * u); s.lift = -dy * (1 - u * u)
        if x.kind == "coin": s.spin = .1775 - 1.5 * (1 - u); s.flat = _ss((u - .8) / .2)
        if x.kind == "cloth": s.wave += 1.2 * (1 - _cl(q / .5)); s.sx *= 1 - .12 * (1 - u)
        if q < 0: s.sy *= 1 + .12 * u; s.sx *= 1 - .06 * u; s.turn += 0 if heavy else 10 * (1 - u); return
        b = .015 * self.H if heavy else .034 * self.H * _cl(1.3 - x.p["tall"] * 2, .4, 1); T1 = .13 if heavy else .20
        for j, (a, z, f) in enumerate(((0, T1, 1.0), (T1, T1 + .6 * T1, .3))):
            if a < q < z: v = (q - a) / (z - a); up = 4 * b * f * v * (1 - v); s.y -= up; s.lift += up
        e = (.13 if heavy else .20) * _press(q, 8.5, 3.8); s.sy *= 1 - e; s.sx *= 1 + .7 * e; s.nod += 1.6 * _press(q, 7, 2.6) if x.soft else 0; s.turn += 0 if heavy else 6 * _ring(q, 4, 8)

    def _leans(self, s, x, m, k, part):
        w = m.secs * .28; a = {"left": -1, "right": 1, "back": 0}[m.d.get("to", "back")] * m.d.get("by", 12.0); was = s.a; q = k - w
        g = was - .30 * (a - was) * _ss(k / w) if q <= 0 else _lerp(was - .30 * (a - was), a, 1 - math.exp(-7.5 * q) * math.cos(2 * math.pi * 1.9 * q)); s.a = g; s.lag += .0025 * (a - g)

        if x.soft: s.bend += g - was
        else: s.turn += (g - was) * .8

    def _nods(self, s, x, m, k, part):
        e = 1.0 * _bump(k, .02, .30 * m.secs, .55 * m.secs) + .6 * _bump(k, .52 * m.secs, .72 * m.secs, m.secs) - .35 * _bump(k, 0, .06, .14)
        if x.soft: s.nod += 2.4 * e; s.bend += 2.0 * e
        else: s.turn += 6 * e

    def _hops(self, s, x, m, k, part):
        n = int(m.d.get("n", 1)); one = m.secs; j = min(n - 1, int(k / one)); v = k - j * one; c = one * .24; hgt = _cl(.22 * s.h, .02 * self.H, .09 * self.H)
        if j or v > c: q = v if j and v < c else 9; s.sy *= 1 - .12 * _press(q, 9, 4)
        if v < c: e = _ss(v / c); s.sy *= 1 - .13 * e; s.sx *= 1 + .08 * e; return
        u = (v - c) / (one - c)
        if u < 1: up = 4 * hgt * u * (1 - u); s.y -= up; s.lift += up; s.sy *= 1 + .08 * (1 - 2 * u) ** 2; s.sx *= 1 - .05 * (1 - 2 * u) ** 2; s.bend += 3 * math.sin(6.28 * u) * x.soft; return
        q = v - one; e = .16 * _press(q, 9, 4); s.sy *= 1 - e; s.sx *= 1 + .7 * e

    def _shakes(self, s, x, m, k, part):
        if k >= m.secs: return
        k = (math.floor((k * m.c + m.t0) * self.fps + .01) / self.fps - m.t0) / m.c      # one place in each picture: a tremble that smears is only unsharp
        dx, dy = _shk(k, .0052 * self.U * (1 - k / m.secs) ** .7 * _cl(x.p["tall"] / .3, .6, 1.4), x.seed); s.x += dx; s.y += dy * .5; s.turn += dx * .16; s.lag += dx * .0006

    def _becomes(self, s, x, m, k, part):
        if m.d["to"] in x.imgs: s.img = m.d["to"]
        if k < 1.4: e = .075 * _press(k, 6.5, 3.2); s.sy *= 1 - e; s.sx *= 1 + .8 * e; s.bend += 1.6 * _ring(k, 2.6, 4) * x.soft

    def _blows(self, s, x, m, k, part):
        v = k / m.secs; q = k - m.secs
        if q < 0: n = self._pushes(v)[1]; s.br += 1.5 * n; s.bend -= m.dir * 2.2 * v if hasattr(m, "dir") else 0; s.nod -= .8 * v
        else: s.nod += 2.6 * _press(q, 5, 2.4) * _cl(m.d["tall"] / .2, .5, 1.6); s.bend += 4.5 * _ring(q, 2.4, 4.5) * getattr(m, "dir", -1); s.lag += .012 * _ring(q, 4, 4)

    def _bursts(self, s, x, m, k, part):
        if m.d.get("with"): s.sy *= 1 - .07 * _press(k, 6, 4); s.sx *= 1 + .05 * _press(k, 6, 4); return
        if k >= .066: s.show = False
        else: s.sx *= 1 + 2.4 * k; s.sy *= 1 + 2.4 * k; s.top = True

    def _drains(self, s, x, m, k, part): s.show = False      # the crowd draws it (_whirl)

    def _covers(self, s, x, m, k, part):
        if self._small(x): s.show = False; return
        u = _cl(k / m.secs); s.top = True; back = m.d.get("from") == "lens"; e = _ss(1 - _cl((k - .04) / (m.secs - .04))) if back else _ss((u - .22) / .78); cu, cv, ch = getattr(x, "clear", (0, .5, .5)); full = 1.10 * self.H / max(.05, ch) / 1.0
        if back and u >= 1: s.show = False; return
        if back: s.y += (1 - e) ** 1.3 * 1.4 * self.H
        elif m.new: s.y += 1.05 * self.H * (1 - _eo(u / .30, 2.2))
        else: e = max(0.0, e - .04 * _bump(u, 0, .12, .3))
        h1 = _lerp(s.h, full, e * e if not back else e); pv = 0.0 if x.stand else .5; gx, gy = self.W / 2 - cu * h1, self.H / 2 + (cv - pv) * h1; s.x, s.y = _lerp(s.x, gx, e), _lerp(s.y, gy, e) if not back else s.y + (gy - s.y) * e; s.h = h1; s.turn *= 1 - e; s.bend *= 1 - e; s.br *= 1 - e; s.wave = (1.6 if x.kind == "cloth" else 0) * (1 - .8 * e) + s.wave * (1 - e); s.full = e

    # ---- a place on a piece, and the piece drawn: soft bodies bend, breathe and give way; a net carries it
    def _give(self, x, s, u, v):
        """How far the place (u, v) of a soft body lies from where its drawing has it, in heights: bent (the head goes farthest), breathing, nodding, dented."""
        a = math.radians(s.bend); v1 = np.clip(v, 0, 1.2); w = v1 * v1 if x.stand else (v - .5) * np.abs(v - .5) * 2; du = math.sin(a) * w * .72 + s.lag * np.clip(v - .7, 0, .5) * 8; dv = -abs(math.sin(a)) * .18 * w
        if x.soft:
            b = np.exp(-((v - .42) / .20) ** 2); du = du + u * .030 * s.br * b; dv = dv + .0055 * s.br * _smooth(.12, .55, v)
            if s.nod: head = _smooth(.50, .85, v); dv = dv - .016 * s.nod * head; du = du + u * .03 * s.nod * head
        if s.dent: q = np.exp(-((u - s.du[0]) / .10) ** 2 - ((v - s.du[1]) / .07) ** 2); dv = dv - .020 * s.dent * q
        if s.wave: k = .011 * s.wave; du = du + k * np.sin(v * 9 + s.t * 13) * .7; dv = dv + k * 1.6 * np.sin(u * 8 - s.t * 11) + k * .8 * np.sin(u * 15 + s.t * 7)
        return du, dv

    def _mat(self, x, s):
        """(u, v, 1) -> dots of the picture: v runs up from the foot."""
        pv = 0.0 if x.stand else .5; return _T(s.x, s.y) @ _R(s.turn) @ _S(s.h * s.sx, -s.h * s.sy) @ _T(0, -pv)

    def point(self, x, s, u, v):
        """(x, y, degrees) of a place of the piece as it stands now."""
        s.t = getattr(s, "t", 0.0); du, dv = self._give(x, s, u, v); q = self._mat(x, s) @ np.array([u + float(du), v + float(dv), 1.0]); return float(q[0]), float(q[1]), s.turn + s.bend * _cl(v) * .9

    def _draw(self, C, x, ts, part=0):
        S = [self.pose(x, t, part) for t in ts]
        for s, t in zip(S, ts): s.t = t
        s = S[0]
        if not s.show or s.alpha <= 0 or s.h < 3: return
        if s.clip is not None and s.clip < self.H:
            y = int(max(0, s.clip)); low = C[y:].copy(); s.clip = None; self._piece(C, x, S, part); C[y:] = low; return
        self._piece(C, x, S, part)

    def _piece(self, C, x, S, part):
        """One piece drawn as it stands in each of S, the states of it while the picture is open."""
        import cv2
        s = S[0]; S = [q for q in S if q.show]
        if not x.soft and x.kind != "cloth": run = math.hypot(S[-1].x - s.x, S[-1].y - s.y); S = S[:max(1, int(len(S) * min(1.0, .8 * s.h / max(1.0, run))))]      # a small quick thing is smeared, never thinned away to a veil
        im = x.imgs.get(s.img) or x.imgs[x.id]; Ms = [self._mat(x, q) for q in S]; half = .5 * x.wide if not _letters(x.p) else im.cx / im.hs; box = np.array([[-half, half, -half, half], [0, 0, 1, 1], [1, 1, 1, 1.]]); A, B = Ms[0] @ box, Ms[-1] @ box; far = float(np.hypot(*(B - A)[:2]).max())
        k = 1 if far < _cl(.007 * s.h, 4, 13) or len(S) == 1 else min(len(S), 2 + int(far / 14)); pick = [round(i * (len(S) - 1) / max(1, k - 1)) for i in range(k)]; S, Ms = [S[i] for i in pick], [Ms[i] for i in pick]
        self._shade(C, x, s)
        if x.spun and s.full == 0:
            P = [(x.spun[int(round((q.spin * 2 % 1) * 24)) % 24] if q.flat < .02 else x.spun[int(round(_lerp(q.spin * 2, .355, q.flat) * 24)) % 24]) for q in S]; f = s.flat
            D = [_T(q.x, q.y) @ _R(q.turn * (1 - f) + (90 + q.turn + 9 * getattr(q, "wob", 0)) * f) @ _S(q.h * q.sx / 300., q.h * q.sy / 300.) @ _T(-170, -170) for q in S]; sit = -.5 * s.h + .235 * s.h if x.stand else 0.0; D = [_T(0, sit * (1 if x.stand else 0)) @ m for m in D]
            _put(C, P[len(P) // 2], D, s.alpha); return
        px = _T(im.cx, im.by) @ _S(im.hs, -im.hs)      # (u, v) -> dots of the drawing
        if not (x.soft or s.wave or s.dent or s.lag) or s.full > .97 and not s.wave: _put(C, im.P, [M @ np.linalg.inv(px) for M in Ms], s.alpha); return
        sc = s.h / im.hs; i = 0
        while i + 1 < len(im.P) and sc * 2 ** i < .6: i += 1
        L = im.P[i]; fx, fy = L.shape[1] / im.P[0].shape[1], L.shape[0] / im.P[0].shape[0]; pad = .06; c = [M @ np.array([[-im.cx / im.hs - pad, (im.a[1] - im.cx) / im.hs + pad] * 2, [(im.by - im.a[0]) / im.hs - .05] * 2 + [im.by / im.hs + pad] * 2, [1, 1, 1, 1.]]) for M in Ms]; lean = max(abs(q.bend) for q in S) / 57 * s.h; q = np.hstack(c)
        x0, y0, x1, y1 = max(0, int(q[0].min() - lean - 4)), max(0, int(q[1].min() - 8)), min(self.W, int(q[0].max() + lean + 5)), min(self.H, int(q[1].max() + 9))
        if x1 <= x0 or y1 <= y0: return
        n = 2 if len(S) > 2 and (x1 - x0) * (y1 - y0) > 100000 else 1; g = 16; w, h = (x1 - x0) // n, (y1 - y0) // n; acc = None      # what is smeared far needs half the dots
        if w < 2 or h < 2: return
        gx, gy = np.meshgrid(np.arange(w // g + 3, dtype=np.float32) * g * n + x0 + (n - 1) / 2, np.arange(h // g + 3, dtype=np.float32) * g * n + y0 + (n - 1) / 2)
        for j, (M, q) in enumerate(zip(Ms, S)):
            I = np.linalg.inv(M); u, v = I[0, 0] * gx + I[0, 1] * gy + I[0, 2], I[1, 0] * gx + I[1, 1] * gy + I[1, 2]; du, dv = self._give(x, q, u, v); du, dv = self._give(x, q, u - du, v - dv)
            r = _bent(L, (im.cx + (u - du) * im.hs + 2 + .5) * fx - .5, (im.by - (v - dv) * im.hs + 2 + .5) * fy - .5, w, h, g)
            acc = _mean(acc, r, j)
        if n > 1: acc = cv2.resize(acc, (w * n, h * n), interpolation=cv2.INTER_LINEAR)
        _over(C, x0, y0, acc, s.alpha)

    def _shade(self, C, x, s):
        """The shadow where it stands: narrow and dark on the ground, wide and pale when it is off it. What is cut by the lower edge has a soft one behind it."""
        if s.full or s.alpha < .5: return
        if x.p["on"] == "floor" and x.stand and s.stuck is None or s.stuck is not None and x.stand and not x.soft and x.kind != "coin":
            a, b = x.span; up = max(0.0, s.lift) / self.H; w = max(.10 * s.h, .5 * (b - a) * s.h * 1.25); g = s.y + s.lift; mid = s.x + (a + b) / 2 * s.h
            if up < .45: _blob(C, mid + .03 * w, g - .02 * w, w * (1 + 1.2 * up), min(.20 * w, .035 * self.H) * (1 + up), .66 * max(.0, 1 - 2.2 * up), 1.0)
            if up < .02: _blob(C, mid + .02 * w, g, w * .86, min(.09 * w, .016 * self.H), .55, .8)
        elif x.p["on"] == "lower edge" and x.soft: _blob(C, s.x + .02 * s.h, s.y - .42 * s.h, .62 * x.wide * s.h + 60 * self.k, .66 * s.h, .24)
        elif x.kind == "coin" and s.stuck is not None and s.flat > .5: _blob(C, s.x, s.y + .16 * s.h, .56 * s.h, .20 * s.h, .45)
        elif x.p["on"] == "air" and any(m.do == "drains" and m.goal and m.goal[0] == "piece" and m.goal[1] is x for m in self.crowd):      # seen from above: it lies over the gold
            im = x.imgs.get(s.img) or x.imgs[x.id]
            def make():
                import cv2
                a = cv2.resize(im.P[0][..., 3], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(cv2.copyMakeBorder(a, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=0), (0, 0), 6); o = np.zeros(a.shape + (4,), np.uint8); o[..., 3] = a; o[..., 0] = a // 10; return [o]
            if not hasattr(x, "dark"): x.dark = make()
            _over_far(C, x.dark, _T(.018 * s.h + 4 * self.k, .022 * s.h + 6 * self.k) @ self._mat(x, s) @ np.linalg.inv(_T(im.cx, im.by) @ _S(im.hs, -im.hs)) @ _S(4) @ _T(-24, -24), .6)

    # ---- bubbles
    def _pushes(self, v):
        """(how large 0..1, how hard it is blown now): three pushes of breath, each a little farther."""
        g = 0.0; e = 0.0
        for a, b, w in ((.0, .20, .38), (.32, .56, .26), (.64, .92, .36)): g += w * _ss(_ph(v, a, b)); e = max(e, _bump(v, a, (a + b) / 2, b + .04))
        return g, e

    def blow(self, m, t):
        """(x, y, radius) of the bubble at second t: it hangs at the mouth on the side with more room; a large one comes to the middle."""
        x = m.who; s = self.pose(x, t, 0, 1); u, v = x.at(m.d["from"], s.img); px, py, _a = self.point(x, s, u, v); k = (t - m.t0) / m.c; g, _e = self._pushes(k / m.secs); full = m.d["tall"] * self.H / 2; r = full * (.05 + .95 * g) + .012 * full * math.sin(t * 33) + .05 * full * sum(_ring(k - q * m.secs, 7, 9) for q in (.16, .50, .86))
        d = m.dir; big = _cl((r - .10 * self.U) / (.32 * self.U)); mid = self.W / 2 if self.much <= 1 else _cl(px + d * r * .9, 1.05 * r, max(1.05 * r, self.W - 1.05 * r)); return _lerp(px + d * r * .90, mid, big ** .8), _lerp(py + r * .24, _cl(py + .12 * self.H, .3 * self.H, .5 * self.H), big), r

    def _held(self, m, t, x, y, r):
        """The things in a bubble: one turns in its middle; many go round one another, each its own way."""
        n = m.d["n"]; n = max(1, math.ceil(n * (.3 + .7 * _cl(r / (m.d["tall"] * self.H / 2))))); out = []
        for i in range(n):
            if n == 1: out.append((0, x + .02 * r * math.sin(t * 9), y + .06 * r + .02 * r * math.sin(t * 13), 1.16 * r, t * .8, -12 + 8 * math.sin(t * 5), 1.0)); continue
            an = i * 2.39996 + t * (2.6 + .5 * (i % 3)) * (1 if i % 2 else .7); q = math.sqrt((i + .6) / n) * .70 * r; z = math.sin(i * 1.7 + t * 4); d = _lerp(1.0, .42, _cl((n - 1) / 9.)) * r * (1 + .16 * z)
            out.append((z, x + q * math.cos(an) + .04 * r * math.sin(t * 21 + i), y + q * math.sin(an) * .92 + .04 * r * math.cos(t * 17 + i * 2), d, i * .137 + t * (1.3 + .2 * (i % 4)), i * 47 + t * 90 * (1 if i % 2 else -1), .92 + .1 * z))
        return sorted(out)

    def _thing(self, C, x, px, py, d, spin, turn, gain=1.0, a=1.0, smear=None, lies=False):
        """One of a crowd: d = its height; a coin turns about itself, anything else only turns; smear = how far it goes while the picture is open; lies = with the shadow round it, drawn once and for all."""
        if d < 2 or px < -d or px > self.W + d or py < -d or py > self.H + d: return
        if x.spun: i = int(round((spin * 2 % 1) * 24)) % 24; P, base = x.spun[i], _R(turn) @ _S(d / 300.) @ _T(-170, -170)
        else: i = 0; im = x.imgs[x.id] if not _letters(x.p) else x.imgs["0"]; P, base = im.P, _R(turn) @ _S(d / im.hs) @ _T(-im.cx, -im.by + im.hs / 2)
        if lies:
            if i not in x.dim: x.dim[i] = _shadowed(P[0])
            P, m = x.dim[i]; base = base @ _T(-m, -m)
        n = 1; dx = dy = 0.0
        if smear: dx, dy = smear; z = min(1.0, .8 * d / max(1.0, math.hypot(dx, dy))); dx, dy = dx * z, dy * z; n = min(5 if lies else 9, 1 + int(math.hypot(dx, dy) / max(15 if lies else 9, d / 22)))
        _put(C, P, [_T(px + dx * i / n, py + dy * i / n) @ base for i in range(n)], a, gain)

    def _bubbles(self, C, t):
        for m in self.bub:
            k = (t - m.t0) / m.c; q = t - m.hit
            if not hasattr(m, "dir"): s = self.rest(m.who); u, v = m.who.at(m.d["from"]); px = self.point(m.who, s, u, v)[0]; m.dir = -1 if px >= .42 * self.W else 1
            if k >= 0 and q < 0:
                x, y, r = self.blow(m, t)
                if m.held is not None:
                    for _z, px, py, d, sp, tu, ga in self._held(m, t, x, y, r): self._thing(C, m.held, px, py, d, sp, tu, ga)
                _bubble(C, x, y, r, t, .02 + .016 * self._pushes(k / m.secs)[1], 6 * math.sin(t * 6) + t * 30)
                if r > 50 * self.k: _glint(C, x - r * .52, y - r * .62, r * .32, .5 + .35 * math.sin(t * 19), t * 40)
            elif 0 <= q < .6:
                x, y, r = self.blow(m, m.hit - 1e-4); _pop(C, x, y, r, q, m.who.seed, self.k)
            if q >= 0 and m.held is not None and (not m.free or m.d["n"] > 1): self._burst(C, m, m.held, q, t, m.d.get("to", "around"), m.d["n"], self.blow(m, m.hit - 1e-4), skip=1 if m.free else 0)

    # ---- crowds: every one its own start, way, turn and size
    def _burst(self, C, m, x, k, t, to, n, src, skip=0, size=None):
        """k = seconds since it burst; src = (x, y, radius) of the place it comes from."""
        sx, sy, r = src; c = .5 * SHUTTER / self.fps * 2; full = m.d["do"] == "blows"; d0 = size or (_lerp(1.0, .42, _cl((n - 1) / 9.)) * r if full else _cl(x.p["tall"] * self.H, .03 * self.H, .10 * self.H)); L = []
        for i in range(skip, n):
            g = _rng(m.who.id, "burst", i); an = i * 2.39996 + 1.1; q = math.sqrt((i + .6) / n) * .70 * r; a = [g.random() for _ in range(8)]; w0, w1 = i * .137 + t * (1.3 + .2 * (i % 4)), i * 47 + (t + 2 * k) * 90 * (1 if i % 2 else -1)
            def way(k):
                if to == "lens":
                    late = 0.0 if i < 22 else .02 + .34 * a[0]; T_ = .22 + .16 * a[1]; v = (k - late) / T_
                    if v < 0 or v >= 1: return None
                    z = 1 - .86 * v ** .95; f = 1 / z; return sx + q * math.cos(an) * (1 + .9 * (f - 1)) + (a[2] - .5) * 160 * self.k * (f - 1), sy + q * math.sin(an) * .92 * (1 + 1.2 * (f - 1)) + (a[3] - .5) * 160 * self.k * (f - 1) + 900 * self.k * v * v * T_ * T_, d0 * min(f, 4.2) * (.8 + .4 * a[4])
                late = .55 * a[0] * (n > 6) if to == "up" else .03 * a[0]; v = k - late
                if v < 0: return None
                if to == "up": vx, vy, gr = (a[1] - .5) * 1100 * self.k, (1500 + 1100 * a[2]) * self.k, 3000 * self.k
                else: b = 2 * math.pi * (i + a[1] * .8) / n; sp = (500 + 1300 * a[2]) * self.k; vx, vy, gr = math.cos(b) * sp, -math.sin(b) * sp * .8 + 500 * self.k * (a[3] + .2), 3600 * self.k
                e = (1 - math.exp(-1.6 * v)) / 1.6; return sx + q * math.cos(an) * (to != "up") + vx * e, sy + q * math.sin(an) * (to != "up") - vy * e + .5 * gr * v * v, d0 * (.75 + .5 * a[4])
            p = way(k)
            if p is None: continue
            p2 = way(k + c) or p; L.append((p[2] if to == "lens" else a[5], p, (p2[0] - p[0], p2[1] - p[1]), w0 + 2.2 * k * (.6 + a[6]), w1 + 400 * k * (a[7] - .5), i))
        for _z, p, sm, sp, tu, i in sorted(L, key=lambda l: l[0]): self._thing(C, x, p[0], p[1], p[2], sp, tu, .95 + .1 * (i % 3) / 2, 1.0, sm)

    def _source(self, m):
        """Where a burst comes from: the middle of the piece; of a figure that stays, its mouth, and of a thing that stays, its top."""
        x = m.who; s = self.pose(x, max(0.0, m.hit - 1e-3)); s.t = m.hit
        if not m.d.get("with"): u, v, r = 0.0, .5, .5 * min(1.0, x.wide) * s.h
        else: (u, v), r = x.at("mouth") if x.soft else (0.0, x.top * .9 if not _letters(x.p) else 1.0), .05 * self.U
        a = self.point(x, s, u, v); return a[0], a[1], r

    def _whirl(self, C, m, t):
        """All of it drains: over the whole picture first, then round the goal, the nearer the quicker; each its own turn, size and start. Sucked in at a nose, a mouth or a hand."""
        x = m.who; T_ = m.secs; k = _ph(t, m.t0, m.t0 + T_ * m.c); g = m.goal or ("place", self.W / 2, self.H / 2); c = SHUTTER / self.fps
        if g[0] == "piece": s = self.pose(g[1], t, 0, 1); s.t = t; u, v = g[1].at(g[2]) if g[2] else (0.0, .5); cx, cy, _a = self.point(g[1], s, u, v)
        else: cx, cy = g[1], g[2]
        if t >= m.t0 + T_ * m.c: return
        if _letters(x.p) or g[0] == "piece" and g[2] in ("nose", "mouth", "left hand", "right hand"): self._sucked(C, m, t, cx, cy); return
        n = int(m.d.get("n", 150)); rm = 1.12 * math.hypot(max(cx, self.W - cx), max(cy, self.H - cy)); total = int(min(MOST * self.much, n * self.much * math.pi * rm * rm / (self.W * self.H) if n >= 50 else n)); d0 = _cl(x.p["tall"] * self.H, .02 * self.H, .12 * self.H); hole = .5 * g[1].p["tall"] * self.H * min(.42, .5 * g[1].wide) if g[0] == "piece" else .02 * self.H
        if not hasattr(m, "own"):
            r = _rng(x.id, "whirl"); own = []; ga = math.pi * (3 - math.sqrt(5))
            for i in range(total): rr = rm * math.sqrt((i + .5) / total); own.append((max(8. * self.k, rr + r.uniform(-.03, .03) * rm), i * ga + r.uniform(-.1, .1), d0 * r.uniform(.78, 1.27), r.uniform(0, 360), r.uniform(-700, 700), r.uniform(0, .075), r.uniform(.93, 1.15)))
            r.shuffle(own); m.last = [(r.uniform(.80, .90) + .05 * j, r.uniform(0, 6.28), r.uniform(.9, 1.1)) for j in range(3)]; m.own = own
        if k > 0: _blob(C, cx, cy, max(1.5 * hole, .3 * self.U) * 1.6, max(1.5 * hole, .3 * self.U) * 2, .55 * _bump(k, 0, .5, 1.0), 1.2, (26, 14, 8))      # the hole under it
        def way(q, k):
            r0, a0, d, ro, sp, le, j = q; Q = (rm * 1.02) ** 2 * k ** 1.4; q2 = r0 * r0 - Q * j
            if q2 < (.55 * hole) ** 2 and k > 0 or q2 <= 1: return None
            rr = math.sqrt(q2); a = a0 - 2.5 * k ** 1.4 - 1.15 * math.log(max(1., r0 / rr)); return cx + rr * math.cos(a), cy + rr * math.sin(a), rr
        sh = 2.0 * self.k * (t > m.t0 - .03) * (1 - _ph(k, .1, .3)) + 1.2 * self.k * _bump(t, m.t0 - .25, m.t0 - .02, m.t0 + .05); run = min(1., 2.2 * k) if k > 0 else 0.0
        for q in m.own:
            p = way(q, k)
            if p is None: continue
            X, Y, rr = p; dn = float(_smooth(2.2 * hole, .7 * hole, rr)) * run; d = q[2] * (1 - .42 * dn)
            if not (-d < X < self.W + d and -d < Y < self.H + d): continue
            X += sh * math.sin(t * 70 + q[3]); Y += sh * math.cos(t * 63 + q[3]); p2 = way(q, min(1., k + c / (T_ * m.c))) or p
            self._thing(C, x, X, Y, d, q[5] + .055 * run * (1 + math.sin(t * (15 + q[4] * .008) + q[3])), q[3] + q[4] * .9 * k * k, 1.0, 1.0, (p2[0] - p[0], p2[1] - p[1]), True)
        for te, fr, tu in m.last:      # the last ones run after the others in big hops
            u = (k - (te - .42)) / .42
            if 0 < u < 1: rr = _lerp(.75 * rm, .6 * hole, u ** .8); a = fr - 2 * math.pi * tu * u ** 1.3; b = (u * 4) % 1; h = 4 * b * (1 - b) * (1 - .35 * u); X, Y = cx + rr * math.cos(a), cy + rr * math.sin(a); _blob(C, X + (16 + 60 * h) * self.k, Y + (20 + 80 * h) * self.k, d0 * .6, d0 * .5, .6 - .25 * h); self._thing(C, x, X, Y - 46 * self.k * h, d0 * (1 + .42 * h), .05 + u * 3.1, u * 620)

    def _rain(self, C, m, t):
        """The others of many that fall: each its own place, start, size and turn; they lie where they fell. (The first of them is the piece itself.)"""
        x = m.who; g = m.goal; n = m.d["n"]; n = round(n * self.much) if g is None and n > 12 else n; px, py, h, _t, _s = self._keyed(x, t); c = .5 / self.fps; L = []; coin = bool(x.spun); fall = m.secs * m.c; long = min(1.1, .25 + .03 * n) * m.c
        if g is not None: px, py, _a = self._to(g, x, t); wide = .30 * g[1].wide * g[1].p["tall"] * self.H if g[0] == "piece" else .1 * self.U
        for i in range(1, n):
            r = _rng(x.id, "rain", i); k = t - m.t0 - .05 - long * r.random(); d = h * r.uniform(.78, 1.15); X = px + r.uniform(-1, 1) * wide if g is not None else (.04 + .92 * (i - .5 + r.uniform(-.4, .4)) / (n - 1)) * self.W; Y = py + (r.uniform(-.035, .03) * self.H if g is None else r.uniform(-.2, .3) * d); ro, sp = r.uniform(-14, 14), r.uniform(1, 2.4)
            if k < 0: continue
            v = k / fall; low = (.24 if coin else .5) * d; y = lambda w: _lerp(-d, Y - low, min(1.0, w) ** 2)
            b = 0.0 if not 1 < v < 1.6 else .35 * d * 4 * ((v - 1) / .6) * (1 - (v - 1) / .6); L.append((Y, X, y(v) - b, d, sp * (1 - v) + .1775 if coin and v < 1 else .1775, (90 + ro if v > .85 else ro * 8 * (1 - v) + 90) if coin else ro + (0 if v > 1 else (1 - v) * sp * 200), (0, y(v + c / fall) - y(v)) if v < 1 else None, v))
        for Y, X, y, d, sp, tu, sm, v in sorted(L, key=lambda q: q[0]):
            if v >= 1: _blob(C, X + .04 * d, Y, .60 * d, .17 * d, .5)
            self._thing(C, x, X, y, d, sp, tu, 1.0, 1.0, sm)

    def _sucked(self, C, m, t, cx, cy):
        """One after the other into a small goal: held back first, then drawn long and quick."""
        x = m.who; word = _letters(x.p); n = len(x.parts) if word else int(m.d.get("n", 150)); n = 0 if word and t < m.t0 else n if word or n <= 12 else min(MOST, round(n * self.much)); T_ = m.secs * m.c; one = min(.42 * T_, .24) if word or n > 12 else .5 * T_; px, py, h, _t, _s = self._keyed(x, t); gap = (T_ - one) / max(1, n - 1); d0 = h if word else _cl(h, .02 * self.H, .12 * self.H)
        for i in range(n - 1, -1, -1):
            v = (t - m.t0 - i * gap) / one
            if v >= 1: continue
            g = _rng(x.id, "suck", i)
            if word: X, Y = px + x.parts[i][0] * h / max(.01, x.fit), py
            else: X, Y = g.uniform(.04, .96) * self.W, g.uniform(.04, .96) * self.H
            pull = _ss((t - m.t0) / max(.05, i * gap)) * (1 - _cl(v * 5)) if t > m.t0 and i else 0.0; v = _cl(v); e = v ** 1.7; a = math.atan2(cy - Y, cx - X); qx = _lerp(X, cx, e) - 90 * self.k * math.sin(v * math.pi) * math.cos(a + 1.2) * .6 + 5 * self.k * pull * math.sin(t * 75 + i * 2); qy = _lerp(Y, cy, e) + (.10 * d0) * pull + 3 * self.k * pull * math.cos(t * 67 + i)
            z = _lerp(1, .22, v ** 1.3); st = 1 + .75 * math.sin(_cl(v * 1.15) * math.pi) + .10 * pull
            if word: im = x.imgs[str(i)]; dg = math.degrees(a) - 90; dg = (dg + 180) % 360 - 180; _put(C, im.P, _T(qx, qy) @ _R(dg * (.10 * pull + .9 * _ss(v * 1.6))) @ _S(h / im.hs * z / st ** .5, h / im.hs * z * st) @ _T(-im.cx, -im.by + im.hs / 2), 1 - _ph(v, .94, 1))
            else: d = d0 * g.uniform(.8, 1.25) * z; self._thing(C, x, qx, qy, d, .05 + 2.2 * e, g.uniform(0, 360) + 500 * e * g.uniform(-1, 1), 1.0, 1 - _ph(v, .94, 1), None, True)

    def _wall(self, C, m, t):
        """Small things fill the whole picture, each on its own second; from the lens: they fall away from it."""
        x = m.who; k = (t - m.t0) / m.c; back = m.d.get("from") == "lens"; n = int(m.d.get("n", 54))
        if k < 0 and not back: return
        cell = math.sqrt(1.32 * self.W * self.H / max(12, n)); d = cell * 1.95; cols, rows = int(self.W / cell) + 2, int(self.H / (cell * 1.06)) + 2; r = _rng(x.id, "wall"); L = []
        for j in range(rows):
            for i in range(cols): L.append(((i + (j % 2) * .5 - .3) * cell + r.uniform(-.14, .14) * cell, j * cell * 1.06 + r.uniform(-.14, .14) * cell, r.uniform(0, .105) * (1 if r.random() < .5 else -1), r.uniform(0, 360), r.uniform(0, 1), r.uniform(.94, 1.1) * d, r.uniform(-1, 1), r.random()))
        body = (x.spun[0][0] if x.spun else x.imgs[x.id].P[0]); body = body[body[..., 3] > 200][:, :3]; dark = tuple(int(v) for v in (_deep(body.mean(0)) * .72 if len(body) else (20, 90, 140))); full = m.secs
        if not back and k >= full - .06 or back and k <= .02: C[:] = tuple(int(v) for v in (_deep(body.mean(0)) if len(body) else (20, 120, 196)))
        for X, Y, th, ro, dl, dd, vr, g in sorted(L, key=lambda l: l[7]):
            if not back:
                v = _eo((k - dl * (full - .26)) / .2, 2)
                if v <= 0: continue
                px, py, q, sp = _lerp(self.W / 2, X, v), _lerp(.5 * self.H, Y, v), _lerp(.25, 1, v), th + (1 - v) * .8; ro += (1 - v) * 120
            else: v = max(0., k - .04 - .07 * dl - .05 * (1 - Y / self.H)); px, py, q, sp = X + vr * 260 * self.k * v, Y + (700 * v + 7000 * v * v) * self.k, 1.0, th + v * vr * 2.2; ro += vr * 300 * v
            if py - dd > self.H: continue
            _blob(C, px + 16 * self.k, py + 30 * self.k, dd * .62 * q, dd * .62 * q, .8, .6, dark); self._thing(C, x, px, py, dd * q, sp, ro, .93 + .09 * g, 1.0, (0, (700 + 14000 * v) * self.k * SHUTTER / self.fps) if back and v > 0 else None)

    # ---- one picture
    def picture(self, base, i):
        """The shot's picture number i."""
        t = i / self.fps + 1e-5; C = base.copy(); ts = [t + SHUTTER / self.fps * j / 13 for j in range(14)] if i else [t]; front = []
        for m in self.bub:
            if not hasattr(m, "dir"): self._bubbles(np.zeros((1, 1, 3), np.uint8), -9.0)
        for x in self.order:
            for m in self.crowd:
                if m.do == "drains" and (m.goal[1] is x if m.goal and m.goal[0] == "piece" and not (_letters(m.who.p) or m.goal[2]) else m.who is x): self._whirl(C, m, t)
            for m in self.crowd:
                if m.do == "drops" and m.who is x and t >= m.t0: self._rain(C, m, t)
            s = self.pose(x, t)
            if s.top or s.stuck is not None and s.stuck.z > x.z: front.append(x); continue
            for part in range(len(x.parts)): self._draw(C, x, ts, part)
        for x in front:
            for part in range(len(x.parts)): self._draw(C, x, ts, part)
        for kind, at, m, size in self.fx:
            k = t - at
            if not 0 <= k < .5: continue
            x = m.who; s = self.pose(x, t); s.t = t; w = _cl(x.wide * s.h, .05 * self.U, .8 * self.U)
            if kind == "dust": _dust(C, s.x, s.y + (0 if x.stand else .5 * s.h), .62 * w, k, x.seed, self._ground(base, s.x, s.y))
            elif k < .24 and s.show:
                u, v = x.at("face") if x.soft else (.10, .5); b = _cl(.24 * x.wide, .05, .2) if x.soft else 0.0; a = self.point(x, s, u + b, v + .6 * b) if not x.kind == "coin" else (s.x + .2 * s.h, s.y - .15 * s.h); _glint(C, a[0], a[1], size * _cl(.9 * s.h, .05 * self.U, .16 * self.U) * _eo(k / .06), 1 - k / .24, 20 + k * 200)
        self._bubbles(C, t)
        for m in self.crowd:
            k = t - m.hit
            if m.do == "bursts" and 0 <= k <= 2.5: y = self.ps.get(m.d.get("with", "")) or m.who; self._burst(C, m, y, k, t, m.d["to"], m.d["n"], self._source(m))
            if m.do == "covers": self._wall(C, m, t)
        return C

    def _ground(self, base, x, y): y, x = int(_cl(y, 4, self.H - 5)), int(_cl(x, 4, self.W - 5)); c = base[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3).mean(0); return tuple(int(v) for v in np.clip(c * .45 + 140, 0, 255) // 8 * 8)

for _word, _how in {"comes": _Shot._comes, "goes": _Shot._goes, "flies": _Shot._flies, "drops": _Shot._drops, "leans": _Shot._leans, "nods": _Shot._nods, "hops": _Shot._hops, "shakes": _Shot._shakes, "becomes": _Shot._becomes, "blows": _Shot._blows, "bursts": _Shot._bursts, "drains": _Shot._drains, "covers": _Shot._covers}.items(): MOVES[_word].how = _how      # the hand that obeys each law

def _over_far(C, P, M, a): _put(C, P, M @ _T(2, 2), a)      # a layer without the empty edge


# ------------------------------------------------------------------ what the others call
def _base(ground, size=(W, H)):
    """The empty place, filled to the picture from its middle; a plain warm wall when it cannot be read."""
    import cv2
    W, H = size; im = ground if isinstance(ground, np.ndarray) else None
    if im is None and ground:
        try: im = cv2.imdecode(np.fromfile(str(ground), np.uint8), cv2.IMREAD_COLOR)
        except Exception: im = None
    if im is None or im.ndim != 3 or min(im.shape[:2]) < 2: v = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; return np.broadcast_to(np.array([206, 226, 240]) * (1 - v) + np.array([150, 186, 214]) * v, (H, W, 3)).astype(np.uint8).copy()
    im = im[..., :3]; h, w = im.shape[:2]; s = max(W / w, H / h); im = cv2.resize(im, (max(W, round(w * s)), max(H, round(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); h, w = im.shape[:2]; return im[(h - H) // 2:(h - H) // 2 + H, (w - W) // 2:(w - W) // 2 + W].copy()

def _shot(stage, files, boxes, planned, secs, fps, size):
    stage, _n = read(stage); return _Shot(stage, files or {}, boxes or {}, float(planned), float(secs), fps, size)

def lay(stage, files, boxes, ground, planned, secs, out, fps=30, size=None):
    """The silent film of the shot, `secs` long, without a camera: its path. planned = the paper's seconds of it; size = frame(the kind of the film), a Short's when it is not said."""
    from concurrent.futures import ThreadPoolExecutor
    from whatifs import storylayer as LAY
    sh, base, n = _shot(stage, files, boxes, planned, secs, fps, _size(size)), _base(ground, _size(size)), max(2, round(float(secs) * fps)); p = LAY.pipe(out, fps, _size(size))
    try:
        with ThreadPoolExecutor(2) as two:      # two pictures at a time: most of it is small, and small work is not shared between processors inside OpenCV
            for i in range(0, n, 8):
                for C in two.map(lambda j: sh.picture(base, j), range(i, min(n, i + 8))): p.stdin.write(C.tobytes())
    finally: p.stdin.close(); bad = p.wait()
    if bad: raise RuntimeError("the stage could not be written")
    return out

def stills(stage, files, boxes, ground, planned, secs, ts, fps=30, size=None):
    """The pictures at the seconds ts (real ones, of the shot as it is seen)."""
    sh, base = _shot(stage, files, boxes, planned, secs, fps, _size(size)), _base(ground, _size(size)); return [sh.picture(base, int(_cl(round(_num(t, 0, 60, 0.0) * fps), 0, max(1, round(float(secs) * fps) - 1)))) for t in ts]


# ------------------------------------------------------------------ what numbers can mend, all in one pass
WORDS_AT, WORDS_WIDE = (0.52, 0.63), (0.80, 0.94)      # the rows in which the captions stand: a Short's own (REEL_CAPTION_MARGIN_PCT); in a wide film those the player lays over its lower edge (an estimate: a long film burns none in)
UNMENDED = {"ground_seen": "the cut must be made anew", "cut_off": "it must be drawn anew", "not_understood": "it is the story's, not a number's", "wrong_owner": "nobody else here has one like it", "sound_off": "no move of it lies near"}

def mend(stage, faults, size=None):
    """(the stage, its notes): every fault that a number can mend, all together; what none can is said. The stage that came in stays as it was. size as in lay."""
    W, H = _size(size); a_w = .5625 * H / W; words_at = WORDS_AT if W < H else WORDS_WIDE      # a_w: how much of the width the same figure takes, against a Short
    st, notes = read(copy.deepcopy(stage)); ps = {p["id"]: p for p in st["pieces"]}; done = set()
    def shift(p, dx=0.0, dy=0.0):
        for q in [p] + p.get("keys", []):
            if "x" in q: q["x"] = round(q["x"] + dx, 4)
            if "y" in q: q["y"] = round(q["y"] + dy, 4)
        p.pop("free", None)
    def spans(p): t = p["tall"]; return (p["y"] - t, p["y"]) if _stands(p) else (p["y"] - t / 2, p["y"] + t / 2)
    def other(p, f, same=False):      # whoever else its line names; else, for what is mixed up, one like it
        said = [i for i in ps if i != p["id"] and re.search(rf"\b{re.escape(i)}\b", _txt(f.get("say"), 400).upper())]
        if said or not same: return ps[said[0]] if said else None
        return min((q for q in ps.values() if q is not p and _kind(q) == _kind(p) and (_kind(p) != "alive" or bool(q["who"]) == bool(p["who"]))), key=lambda q: abs(q["tall"] - p["tall"]), default=None)
    for f in faults if isinstance(faults, (list, tuple)) else []:
        if not isinstance(f, dict): continue
        kind = _txt(f.get("kind")).lower().replace(" ", "_"); i = _who(f.get("piece"), list(ps)) or next((t["of"] for t in st["twins"] if t["id"] == _name(f.get("piece"))), ""); p = ps.get(i); sec = _num(f.get("second"), 0, 60, None)
        if (kind, i) in done: continue
        done.add((kind, i)); mine = [d for d in st["do"] if d["who"] == i]; no = lambda why="": notes.append(f"{kind} {i or '?'}: not mended by a number: {why or UNMENDED.get(kind, 'no such fault')}")
        if p is None: no("no such piece"); continue
        a, b = spans(p)
        if kind == "floats":
            near = other(p, f)
            if p["on"] not in ONS or near and near["on"] != "air" and _stands(p) and p["on"] == "air": p["on"] = split(p["on"])[0] if p["on"] not in ONS and "hand" not in p["on"] else p["on"]; p["free"] = ["y"]; say = f"set down on {p['on']}"
            elif p["on"] == "lower edge": shift(p, 0, max(.02, 1.02 - p["y"])); say = "its foot under the lower edge"
            else:
                line = [q["y"] for q in ps.values() if q is not p and q["on"] == "floor" and q["y"] > p["y"] - .02]; foot = min(line) if line else min(.97, b + .04); foot = max(foot, b + .015); was = p["on"]; p["on"] = "floor"; shift(p, 0, round(foot - (p["y"] if was != "air" else p["y"]), 4)); say = f"its foot on {p['y']:g}"
        elif kind == "wrong_owner":
            q = other(p, f, True)
            if not q: no(); continue
            if _kind(q) == _kind(p) or not _stands(p): 
                for c in ("x", "y", "on"): p[c], q[c] = q[c], p[c]
                say = f"has changed places with {q['id']}"
                if split(p["on"])[0] == p["id"]: p["on"], q["on"] = q["on"].replace(q["id"], p["id"]), "air"
            else: shift(p, q["x"] - p["x"], 0); say = f"goes to {q['id']}"
        elif kind == "covers_face":
            q = other(p, f) or max((q for q in ps.values() if q is not p and _kind(q) == "alive"), key=lambda q: q["tall"], default=None); hit = [d for d in mine if d["do"] in ("flies", "drops") and re.search("face|nose|mouth", str(d.get("to")))]
            if hit and q: hit[0]["to"] = f"{q['id']} right hand"; say = f"goes to the hand of {q['id']} instead"
            elif q:
                qa, _qb = spans(q); face = qa + .42 * q["tall"]; away = 1 if p["x"] > q["x"] or p["x"] == q["x"] and p["x"] <= .5 else -1; room = abs((.92 if away > 0 else .08) - q["x"])
                if _stands(p) and p["on"] in ONS: d = min(.30 * a_w, max(.12 * a_w, room)); shift(p, away * round(max(0.0, d - abs(p["x"] - q["x"])) + .04 * a_w, 4), 0); say = f"stands beside {q['id']}, not before it"
                else: shift(p, 0, round(max(.03, face - a), 4)); say = f"hangs below the face of {q['id']}"
            else: shift(p, round(.15 * a_w, 4) if p["x"] < .5 else -round(.15 * a_w, 4)); say = "moved aside"
        elif kind == "covers_words":
            if _stands(p) and (p["tall"] > .3 or W > H): no("a figure stands behind the words: they are moved"); continue
            up = (a + b) / 2 < sum(words_at) / 2 and p["tall"] < words_at[0]; shift(p, 0, round(words_at[0] - .01 - b if up else words_at[1] + .01 - a, 4)); say = f"moved {'above' if up else 'below'} the words"
        elif kind in ("out_of_picture", "cut_off"):
            if kind == "cut_off" and _kind(p) == "alive" and p["on"] == "floor": p["on"] = "lower edge"; shift(p, 0, round(1.03 - p["y"], 4)); say = "stands at the edge that cuts it"
            elif kind == "cut_off" and .06 < p["x"] < .94 and a > 0 and b < 1: no(); continue
            else:
                if p["tall"] > .92 and p["on"] != "lower edge": p["tall"] = .92; a, b = spans(p)
                for q in p.get("keys", []): q.update({c: min(hi, max(lo, q[c])) for c, lo, hi in (("x", .08, .92), ("y", .05, .97)) if c in q})
                half = min(.42, .5 * p["tall"] * H / W * (.6 if _kind(p) == "alive" else 1.0)); p["x"] = round(min(1 - half, max(half, p["x"])), 4); up, low = max(0, .03 - a), max(0, b - .97) if p["on"] != "lower edge" else 0; p["y"] = round(p["y"] + up - low, 4); p.pop("free", None); say = "moved into the picture"
        elif kind == "too_small": g = min(1.4, .95 / p["tall"]); p["tall"] = round(p["tall"] * g, 4); [q.update(tall=round(q["tall"] * g, 4)) for q in p.get("keys", []) if "tall" in q]; say = f"{g:.2f} times as large"
        elif kind == "too_long":
            long = [d for d in mine if MOVES[d["do"]].lasts or d.get("secs")]; d = min(long or mine, key=lambda d: abs(d["at"] - (sec if sec is not None else d["at"]) + _secs(d) / 2), default=None)
            if d is None: no("nothing of it lasts"); continue
            cut = .4 * _secs(d) if d in long else min(.4, .5 * d["at"]); d.update({"secs": round(_secs(d) - cut, 3)} if d in long else {"at": round(d["at"] - cut, 3)}); begun = d["at"]
            for e in st["do"]:
                if e is not d and e["at"] > begun + 1e-6: e["at"] = round(max(begun, e["at"] - cut), 3)
            say = f"{d['do']} is {cut:.2f} s shorter and what follows comes earlier"
        elif kind == "sound_off":
            d = min(mine, key=lambda d: abs(d["at"] + _hit(d) - (sec or 0)), default=None)
            if d is None or sec is None or abs(d["at"] + _hit(d) - sec) > 1.5: no(); continue
            d["at"] = round(max(0.0, sec - _hit(d)), 3); say = f"{d['do']} happens at {d['at'] + _hit(d):g}"
        elif kind == "missing":
            for q in p.get("keys", []): q.pop("show", None)
            p["x"], p["y"] = min(.9, max(.1, p["x"])), min(1.0, max(.12, p["y"])); p["tall"] = max(p["tall"], .08); st["pieces"].remove(p); st["pieces"].append(p); say = "seen from the first, before the others"
            for d in [d for d in mine if d["do"] in ("comes", "drops") and "to" not in d and d["at"] > .6]: d["at"] = .1
        elif kind == "doubled":
            twin = next((q for q in ps.values() if q is not p and (q["what"] == p["what"] and q["what"] or q["who"] and q["who"] == p["who"])), None)
            if not twin: no("it is doubled in its drawing"); continue
            st["pieces"].remove(p); ps.pop(i); st["do"] = [d for d in st["do"] if i not in (d["who"], d.get("holds"), d.get("with")) and split(d.get("to", ""))[0] != i]; st["twins"] = [t for t in st["twins"] if t["of"] != i]; [q.update(on="air") for q in ps.values() if split(q["on"])[0] == i]; say = f"left out: {twin['id']} is the same"
        else: no(); continue
        notes.append(f"{kind} {i}: {say}")
    st["do"].sort(key=lambda d: d["at"]); out, more = read(st); return out, notes + more
