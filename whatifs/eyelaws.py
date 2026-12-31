"""Seven laws of the eye for the painted films (29 Dec 2026): one move once, a bridge between two places, who acts is seen large, only heard words are lettered, nothing small crosses a face, the look holds, a picture on a wall stays on it. See docs/CURRENT/SYSTEM.md."""
# One place for each law. What the shot list can know is a fault the planner hears once, with the sentence below in its question (marked "(eye)": a note after the one mend, never a safe shot) and is then
# mended here by code (laws 1, 3 as to the size word, 6). What only the pictures and the voice can tell is mended where the plan is built or drawn (laws 2, 3, 4, 5, 7). Nothing here pays or holds.
from __future__ import annotations
import json, re

MARK = "(eye)"
SHOT_WORDS = ("ONE MOVE, ONCE: a being makes the same move (the same poses along the same way) once in a film; the second time take other poses, another side or size, or show the other one's reaction. "
              "WHO DOES THE DEED is at least a quarter of the picture high (size whole or large); only a shot that shows how small he is may show him smaller, and then the next shot shows him near. "
              "WHAT A BEING LOSES in the story it does not wear or use in any later shot.")
SHEET_WORDS = ("EYES, CLOTHES, LOST THINGS: the look sentence names the eye colour and each piece of clothing with its colour; no field gives another eye colour or another colour of clothes; "
               "what a being loses in the story gets fields without it for every picture after that.")
QUARTER, NEAR = .25, .55      # who does the deed: this share of the picture's height at least; and so large after a shot that showed how small he is
_SMALL = re.compile(r"\b(tiny|speck|dwarfed|how small|so small|small as|far (?:away|off|below)|in the distance|miles? (?:away|below))\b", re.I)
_PINNED = re.compile(r"\b(window|screen|mirror|painting|poster|portrait|picture frame|framed (?:picture|photo)|television|tv|monitor)\b", re.I)
_PIN_NAMES = r"(?:window|screen|mirror|painting|poster|portrait|frame|picture|photo|television|tv|monitor)s?"      # the thing itself falls or is torn away; others flying past move nothing
_LOOSE = re.compile(rf"\b{_PIN_NAMES}\s+(?:\w+\s+){{0,2}}?(?:fall\w*|fell|drops?|dropped|breaks?|broke|shatter\w*|swings?|flies|flew|tumbl\w+)\b|\b(?:break\w*|broke|smash\w*|shatter\w*|rips?|ripped|tears?|tore|throws?|threw|drops?|dropped|carr\w+|lift\w*)\s+(?:\w+\s+){{0,2}}?{_PIN_NAMES}\b", re.I)
_SPLINTER_PIECES = ("jag", "slash", "lines", "dust", "saw", "seam", "snow", "roar", "drops", "ripple", "embers")      # drawn bits and bars nobody can name at a glance
_SPLINTER_WORDS = re.compile(r"\b(splinter\w*|shard\w*|chip|sliver|scrap\w*|fragment\w*|debris|stick|bar|rod|beam|shadow|piece of)\b", re.I)
_EYE_COLOURS = "amber|black|blue|brown|golden|gold|green|grey|gray|hazel|red|silver|violet|white|yellow|orange|pink|purple|teal"
_CLOTHES = "coat|cloak|cape|shirt|dress|robe|tunic|jacket|trousers|pants|skirt|boots|shoes|hat|hood|scarf|gloves|belt|armour|armor|crown|apron|vest|sweater|uniform|gown|cap"
_EYES = re.compile(rf"\b({_EYE_COLOURS})\b((?:[- ](?!(?:glow|burn|shin|flash|blaz|turn))[a-z]+){{0,1}} eyes)\b", re.I)
_GARMENT = re.compile(rf"\b({_EYE_COLOURS})\b((?:[- ][a-z]+){{0,2}}? ({_CLOTHES}))\b", re.I)
_POWER = re.compile(r"^(power|powers|magic|glow|light|fire|flame)$", re.I)
_GLOWS = re.compile(r"\b(glow\w*|flam\w+|fire|lightning|aura|magic|power|radian\w+|blaz\w+)\b", re.I)
_LOST = (re.compile(r"\b(?P<who>[A-Za-z]+)?\s*\b(?:loses|lost|gives up|gave up|surrenders|surrendered|hands over|handed over)\s+(?:his|her|its|their|your|my|the|all(?: of)?(?: his| her| its| your| the)?)\s+(?:own\s+)?(?P<what>[a-z]+)", re.I),
         re.compile(r"\b(?P<who>[A-Za-z]+)'s\s+(?P<what>[a-z]+)\s+(?:is|are|was|were)\s+(?:gone|taken(?: away)?|broken off|torn off)\b", re.I),
         re.compile(r"\b(?:takes|took|strips)\s+(?:away\s+)?(?P<who>[A-Za-z]+)'s\s+(?P<what>[a-z]+)", re.I))
_DEED_WORDS = re.compile(r"\b(jump\w*|leap\w*|dive[sd]?|diving|dove|fall\w*|fell|throw\w*|thrown|run\w*|ran|climb\w*|swim\w*|swam|fl(?:y|ies|ew|ying)|step\w*|walk\w*|plung\w+|sink\w*|sank|land\w*|crash\w*)\b", re.I)
_WATER = re.compile(r"\b(sea|ocean|water|river|lake|waves?|underwater|pond|surf|seabed|deep)\b", re.I)
_SKY = re.compile(r"\b(sky|clouds?|stars?|space|heavens?|orbit)\b", re.I)
_INDOOR = re.compile(r"\b(room|hall|house|cave|inside|indoors?|palace|corridor|chamber|kitchen|bedroom|office|school|temple|tunnel|cellar|attic)\b", re.I)


def _PP():
    from whatifs import paintplan as PP
    return PP


def _words(text): return " ".join(re.sub(r"[_]", " ", str(text or "")).split())


def _of(sheets, field):
    """The being or place a field belongs to (its sheet's "of"), lower case; "" = no sheet holds it."""
    return str(_PP()._field_text(sheets, field)[1].get("of") or "").strip().lower()


def _kind(sheets, field): return str(_PP()._field_text(sheets, field)[1].get("kind") or "")


def _being_of_layer(l, sheets):
    """(the being of a shot's layer, its fields) - ("", []) where it is no being."""
    if not isinstance(l, dict): return "", []
    if "stride" in l:
        sh = next((s for s in sheets or [] if str(s.get("id") or "") == str(l.get("stride") or "")), None)
        return (str((sh or {}).get("of") or "").lower(), [f.get("name") for f in (sh or {}).get("fields") or []]) if sh else ("", [])
    got = [x for x in l.get("poses") or [] if isinstance(x, str)] if isinstance(l.get("poses"), list) else [l[k] for k in ("alive", "face") if isinstance(l.get(k), str)]
    got = [x for x in got if _kind(sheets, x) in ("figure", "faces", "move")]
    return (_of(sheets, got[0]), got) if got else ("", [])


def _shot_rows(shot, rows):
    """The script's rows one shot tells: by its lines (the clock's shots), else by its number."""
    idx = [i - 1 for i in shot.get("lines") or [] if isinstance(i, int) and 0 < i <= len(rows)]
    return [rows[i] for i in idx] if idx else [r for r in rows if r.get("n") == shot.get("n")]


def _said(rows): return " ".join(_PP()._texts(r) for r in rows)


# ------------------------------------------------------------------ 1 one move, once
def _way(l):
    PP = _PP(); pts = PP._trajectory(l)
    if pts: return tuple((round(p[0] * 5) / 5, round(p[1] * 5) / 5) for p in pts)
    at = l.get("at")
    return (json.dumps(at) if at not in (None, "") else "centre",)


def _scale(l, view):
    """A layer's size as the plan reads it: poses, strides and ways count in pictures high, a standing figure against its field."""
    PP = _PP(); size = l.get("size", view.get("size", "whole")); size = size[0] if isinstance(size, list) and size else size
    return PP._pose_size(size) if any(k in l for k in ("poses", "stride", "from", "to")) else PP._size_num(size)


def _move_key(l, shot, sheets):
    """What makes two moves the same: the being, its pose pair (or its stride), the way it goes and how large it is; None = the layer is no move."""
    PP = _PP(); being, fields = _being_of_layer(l, sheets)
    if not being: return None
    big = round(_scale(l, shot) * 10) / 10
    if "stride" in l: return (being, "stride", str(l.get("stride")), _way(l), big)
    if isinstance(l.get("poses"), list) and len(set(fields)) >= 2: return (being, "poses", tuple(sorted(set(fields))), _way(l), big)
    pts = PP._trajectory(l)
    if len(pts) >= 2 and pts[0] != pts[-1]: return (being, "goes", tuple(fields[:1]), _way(l), big)
    return None


def _moves(shots, sheets):
    """[(shot index, view index, layer index, the shot it repeats)] of the moves a film shows a second time."""
    seen, out = {}, []
    for si, shot in enumerate(shots or []):
        if not isinstance(shot, dict): continue
        for vi, view in enumerate(_PP().views_of(shot)):
            for li, l in enumerate((view or {}).get("layers") or []):
                key = _move_key(l, view, sheets)
                if key is None: continue
                if key in seen: out.append((si, vi, li, seen[key]))
                else: seen[key] = shot.get("n")
    return out


def _mirrored(l):
    """The same move from the other side of the picture, or None where its places are not given."""
    flip = lambda p: [round(1 - float(p[0]), 4), *p[1:]] if isinstance(p, (list, tuple)) and len(p) >= 2 and all(isinstance(x, (int, float)) for x in p[:2]) else {"left": "right", "right": "left"}.get(p, p) if isinstance(p, str) else p
    out = dict(l); changed = False
    if isinstance(l.get("poses"), list): out["mirror"] = not l.get("mirror")      # the figure turns with its way: never walking backwards
    for k in ("from", "to", "at"):
        if k in l:
            v = l[k]
            new = [flip(x) for x in v] if isinstance(v, list) and v and not all(isinstance(x, (int, float)) for x in v) else flip(v)
            if k == "at" and isinstance(v, list) and v and all(isinstance(x, (int, float)) for x in v): new = [round(-float(v[0]), 4), *v[1:]]      # a standing being's "at" is a shift from the middle
            changed = changed or new != v; out[k] = new
    return out if changed else None


def _other_moves(l, view, sheets):
    """The ways code tells the second time otherwise, the nearest first: the other side, another size, both; then the other one's reaction. (Other poses are the planner's to choose: a picked one might not fit the deed.)
    Where something flies from a doer to a target (the cause is seen), only the size changes: the places are the cause's."""
    n = _scale(l, view); sizes = [round(n * k, 3) for k in (1.35, .7, 1.6) if n * k * .9 >= QUARTER]      # never told smaller than the doer may be
    cause = any(isinstance(x, dict) and "carries" in x for x in view.get("layers") or [])
    sides = []
    if not cause:
        m = _mirrored(l)
        if m: sides = [m]
        elif "stride" not in l and l.get("at") in (None, "", "centre"): sides = [dict(l, at="left"), dict(l, at="right", **({"mirror": True} if "poses" in l else {}))]
    yield from sides
    for size in sizes:
        yield dict(l, size=size)
        for side in sides: yield dict(side, size=size)
    if cause: return
    being = _being_of_layer(l, sheets)[0]
    for s in sheets or []:
        if s.get("kind") == "faces" and str(s.get("of") or "").lower() != being:
            for f in s.get("fields") or []: yield {"face": f.get("name")}


def _like_neighbour(shots, si, vi, new):
    """Would the view, so changed, show the same main field at the same size as the one before or after it (a fault the planner's list already knows)?"""
    PP = _PP(); seq = [(j, k, v) for j, s in enumerate(shots) if isinstance(s, dict) for k, v in enumerate(PP.views_of(s))]
    at = next(n for n, (j, k, _v) in enumerate(seq) if (j, k) == (si, vi))
    return any(PP._main(new) is not None and PP._main(new) == PP._main(v) and PP._size_of(new) is not None and PP._size_of(new) == PP._size_of(v)
               for _j, _k, v in seq[max(0, at - 1):at] + seq[at + 1:at + 2])


def _mend_moves(shots, sheets):
    shots = json.loads(json.dumps(shots))
    for si, vi, li, _first in _moves(shots, sheets):
        view = _PP().views_of(shots[si])[vi]; layers = view["layers"]; used = set()
        for j, s in enumerate(shots):
            for k, v in enumerate(_PP().views_of(s) if isinstance(s, dict) else []):
                used |= {_move_key(x, v, sheets) for i, x in enumerate((v or {}).get("layers") or []) if (j, k, i) != (si, vi, li)}
        for new in _other_moves(layers[li], view, sheets):
            key = _move_key(new, view, sheets)      # None = no move at all: the reaction, taken only where the view does not go quiet by it
            quiet = key is None and float(view.get("secs") or shots[si].get("secs") or 0) > _PP().QUIET_MAX_S and not _PP()._view_deed(dict(view, layers=[*layers[:li], new, *layers[li + 1:]]), shots[si].get("hits"))
            if not quiet and (key is None or key not in used) and not _like_neighbour(shots, si, vi, dict(view, layers=[*layers[:li], new, *layers[li + 1:]])): layers[li] = new; break
        if "cuts" not in shots[si]: shots[si]["layers"] = layers
    return shots


# ------------------------------------------------------------------ 3 who acts is seen large (the size word; the painted box is measured in film())
def _doers(view):
    return [l for l in (view or {}).get("layers") or [] if isinstance(l, dict) and ("stride" in l or (isinstance(l.get("poses"), list) and len(set(map(str, l["poses"]))) >= 2) or ("alive" in l and _PP()._flies(l)))]


def _too_small(l, view):
    PP = _PP(); size = l.get("size", view.get("size", "whole"))
    sizes = [PP._pose_size(x) for x in (size if isinstance(size, list) else [size])]
    if "to_size" in l: sizes.append(PP._pose_size(l["to_size"]))
    return bool(sizes) and max(sizes) * .9 < QUARTER      # a figure fills nine tenths of its field


def _mend_small(shots, rows):
    shots = json.loads(json.dumps(shots))
    for s in shots:
        if not isinstance(s, dict) or _SMALL.search(_said(_shot_rows(s, rows))): continue
        for view in _PP().views_of(s):
            for l in _doers(view):
                if _too_small(l, view):
                    l["size"] = "whole"; l.pop("to_size", None)
    return shots


# ------------------------------------------------------------------ 6 what a being lost it does not wear again
def _losses(shots, sheets, rows):
    """[(the index of the first shot after the loss, being, the lost thing)] from the lines of the script; only a thing a picture of that being shows counts."""
    beings = {str(s.get("of") or "").strip().lower(): s for s in sheets or [] if s.get("kind") in ("figure", "faces", "move")}
    out = []
    for r in rows:
        text = str(r.get("say") or "") + " " + " ".join(str(r.get(k) or "") for k in ("seen", "what", "text"))
        for rx in _LOST:
            for m in rx.finditer(text):
                who, what = str(m.group("who") or "").lower(), m.group("what").lower()
                being = next((b for b in beings if who and (b == who or who in b.split())), None)
                if being is None:      # he, she, you: the one the line belongs to, else the one with the most pictures
                    speaker = str(_PP()._speaker(r) or "").lower()
                    being = speaker if speaker in beings else max(beings, key=lambda b: sum(1 for s in sheets if str(s.get("of") or "").lower() == b), default=None)
                if not being: continue
                if not (_POWER.match(what) or any(_shows(sheets, f.get("name"), what) for s in sheets if str(s.get("of") or "").lower() == being for f in s.get("fields") or [])): continue
                at = next((i for i, s in enumerate(shots) if isinstance(s, dict) and r in _shot_rows(s, rows)), None)
                if at is not None: out.append((at + 1, being, what))
    return out


def _shows(sheets, field, what):
    """Does the field's own name or text show the lost thing? "no crown", "without his wings" do not."""
    text = _words(_PP()._field_text(sheets, field)[0]).lower()
    if _POWER.match(what): return bool(_GLOWS.search(text))
    stem = what[:-1] if what.endswith("s") and len(what) > 3 else what
    text = re.sub(rf"\b(?:no|without|lost|missing)\s+(?:\w+\s+)?{re.escape(stem)}s?\b", " ", text)
    return bool(re.search(rf"\b{re.escape(stem)}s?\b", text))


def _lost_fields(shots, sheets, rows):
    """[(shot index, view index, layer index, being, thing, field)] of the pictures that wear what was lost."""
    out = []
    for first, being, what in _losses(shots, sheets, rows):
        for si in range(first, len(shots)):
            if not isinstance(shots[si], dict): continue
            for vi, view in enumerate(_PP().views_of(shots[si])):
                for li, l in enumerate((view or {}).get("layers") or []):
                    b, fields = _being_of_layer(l, sheets)
                    bad = [f for f in fields if b == being and _shows(sheets, f, what)]
                    if bad and "stride" not in l: out.append((si, vi, li, being, what, bad[0]))
    return out


def _mend_lost(shots, sheets, rows):
    shots = json.loads(json.dumps(shots))
    for si, vi, li, being, what, field in _lost_fields(shots, sheets, rows):
        view = _PP().views_of(shots[si])[vi]; l = view["layers"][li]; kind = _kind(sheets, field)
        clean = [f["name"] for s in sheets if str(s.get("of") or "").lower() == being for f in s.get("fields") or [] if s.get("kind") in (kind, "figure") and not _shows(sheets, f.get("name"), what)]
        if not clean: continue
        if isinstance(l.get("poses"), list):
            new = [x if not _shows(sheets, x, what) else clean[(i) % len(clean)] for i, x in enumerate(l["poses"])]
            if len(set(new)) == 1 and len(set(clean)) > 1: new = [clean[i % len(clean)] for i in range(len(new))]
            l["poses"] = new
        for k in ("alive", "face"):
            if l.get(k) == field: l[k] = clean[0]
        if _POWER.match(what): view["layers"] = [x for x in view["layers"] if not (isinstance(x, dict) and x.get("piece") in ("embers", "bolts"))]
    return shots


# ------------------------------------------------------------------ the planner's list and the mend of it (laws 1, 3, 6)
def shot_faults(shots, sheets, rows, numbers=None):
    """What the shots break, each "shot n: ... (eye)". numbers = only these shots are named (the part just asked); the rest of the film is read all the same."""
    shots = [s for s in shots or [] if isinstance(s, dict)]; F = []
    for si, vi, li, first in _moves(shots, sheets):
        being = _being_of_layer(_PP().views_of(shots[si])[vi]["layers"][li], sheets)[0]
        F.append((shots[si].get("n"), f"'{being}' makes the same move as in shot {first} (the same poses along the same way): take other poses, another side or size, or show the other one's reaction"))
    for s in shots:
        if _SMALL.search(_said(_shot_rows(s, rows))): continue
        for view in _PP().views_of(s):
            for l in _doers(view):
                if _too_small(l, view): F.append((s.get("n"), "the one who does the deed is under a quarter of the picture's height: size whole or large"))
    for si, vi, li, being, what, field in _lost_fields(shots, sheets, rows):
        F.append((shots[si].get("n"), f"'{being}' lost the {what} and does not wear it again: field '{field}' still shows it"))
    return [f"shot {n}: {text} {MARK}" for n, text in F if numbers is None or n in numbers]


def mend_shots(shots, sheets, rows):
    """What the one mend left is mended by code: never a safe shot, never a held film."""
    for step in (lambda s: _mend_lost(s, sheets, rows), lambda s: _mend_small(s, rows), lambda s: _mend_moves(s, sheets)):
        try: shots = step(shots)
        except Exception as e:
            from whatifs.core import log, scrub
            log(f"a law of the eye was not mended by code ({type(e).__name__}: {scrub(e)[:100]}): the shots stand", "WARN")
    return shots


# ------------------------------------------------------------------ 6 the look holds in every sheet
def _colours(look):
    eye = (_EYES.search(look) or [None, ""])[1].lower() if _EYES.search(look) else ""
    return eye, {m.group(3).lower(): m.group(1).lower() for m in _GARMENT.finditer(look)}


def _held_to_look(text, look):
    """A field's words with the look's own eye colour and clothes' colours."""
    eye, worn = _colours(look)
    text = _EYES.sub(lambda m: (eye if eye and m.group(1).lower() != eye else m.group(1)) + m.group(2), text)
    return _GARMENT.sub(lambda m: (worn[m.group(3).lower()] if m.group(3).lower() in worn and m.group(1).lower() != worn[m.group(3).lower()] else m.group(1)) + m.group(2), text)


def sheet_faults(raw):
    """A field that gives a being other eyes or other clothes than its look sentence."""
    F, looks = [], {}
    for sh in raw if isinstance(raw, list) else []:
        if not isinstance(sh, dict) or sh.get("kind") not in ("figure", "faces", "move"): continue
        look = looks.setdefault(str(sh.get("of") or "").strip().lower(), str(sh.get("look") or ""))
        for f in sh.get("fields") or []:
            if isinstance(f, dict) and _held_to_look(str(f.get("text") or ""), look) != str(f.get("text") or ""):
                F.append(f"field '{f.get('name')}': another eye colour or other clothes than the look sentence gives; they are the same in every sheet {MARK}")
    return F


def hold_look(sheets):
    """The sheets as they go to the painter: every field's colours are the look's."""
    for s in sheets:
        if s.get("kind") in ("figure", "faces", "move"):
            for f in s.get("fields") or []: f["text"] = _held_to_look(f.get("text") or "", s.get("look") or "")
    return sheets


# ------------------------------------------------------------------ 5 nothing small crosses a face
def behind_faces(asked, sheets):
    """The layers of a view with what is small or unnameable moved behind its (first) face; a big known thing (a force too) stays in front."""
    face = next((i for i, x in enumerate(asked) if isinstance(x, dict) and "face" in x), None)
    if face is None: return asked
    def crosses(x):
        if not isinstance(x, dict): return False
        if "piece" in x: return x["piece"] in _SPLINTER_PIECES and not x.get("cover")
        if "thing" in x:
            text = _words(_PP()._field_text(sheets, x["thing"])[0])
            return x.get("path") in ("across", "away", "rise") or bool(_SPLINTER_WORDS.search(text)) and _PP()._size_num(x.get("size", "small")) < .9
        return False
    move = [x for x in asked[face + 1:] if crosses(x)]
    if not move: return asked
    rest = [x for x in asked if not any(x is y for y in move)]
    i = next(i for i, x in enumerate(rest) if isinstance(x, dict) and "face" in x)
    return rest[:i] + move + rest[i:]


# ------------------------------------------------------------------ 7 a picture in a picture stays on its wall
def pin(shot, sheets):
    """A window, screen or mirror of a shot: no way of its own, no depth of its own; it moves with its wall (paintlive). One that falls or breaks in this line is left as it is."""
    if _LOOSE.search(_words(_PP()._texts(shot) + " " + str(shot.get("say") or ""))): return shot
    layers = list(shot.get("layers") or []); changed = False
    for i, l in enumerate(layers):
        if not isinstance(l, dict) or not isinstance(l.get("thing"), str) or l.get("path") == "fall" or not _PINNED.search(_words(_PP()._field_text(sheets, l["thing"])[0])): continue
        start = _PP()._point(l.get("from"))
        new = {k: v for k, v in l.items() if k not in ("from", "to", "path", "turn", "to_size", "t0", "t1")}
        if start: new["at"] = [round(start[0] - .5, 4), round((start[1] - .5) * 9 / 16, 4)]
        layers[i] = dict(new, pinned=True); changed = True
    return dict(shot, layers=layers) if changed else shot


# ------------------------------------------------------------------ 2, 3, 4: the whole film, once its plans stand
def _norm_word(w): return re.sub(r"[^a-z0-9']", "", str(w or "").lower())


def _heard(words, text, a, b):
    """(from, to) of the words `text` as the voice says them somewhere in the film's seconds a..b, else None."""
    want = [_norm_word(w) for w in str(text or "").split() if _norm_word(w)]
    for i in range(len(words) - len(want) + 1):
        got = words[i:i + len(want)]
        if want and [w for w, _s, _e in got] == want and got[0][1] < b and got[-1][2] > a: return got[0][1], got[-1][2]
    return None


LOUD_AFTER_S, LOUD_MOST = .8, 3      # 1 Jan 2027: the loud power word stands so long after its deed has landed, and so often in one film at most: oftener it is no event


def loudest(found):
    """Of [(place in the film, is it the climax, anything)] the LOUD_MOST that stay: the climax, the first, then the later ones."""
    first = min((x[0] for x in found), default=0); return sorted(sorted(found, key=lambda x: (not x[1], x[0] != first, -x[0]))[:LOUD_MOST], key=lambda x: x[0])


def _letters(plan, sheets, words, off, secs):
    """Law 4: a drawn word shows only while the voice says it; one not said in this view is not drawn."""
    kept = []
    for q in plan.get("letters") or []:
        h = _heard(words, q.get("text"), off - .3, off + secs + .3)
        if h: kept.append(dict(q, t0=round(max(0.0, h[0] - off), 3), t1=round(max(.3, min(secs, max(h[1] - off, q.get("hit") or 0.0) + LOUD_AFTER_S if q.get("by") == "code" else h[1] - off + .5)), 3)))
    if "letters" in plan: plan["letters"] = kept
    for L in plan.get("layers") or []:
        if not (isinstance(L, dict) and "force" in L and L.get("say")): continue
        word = next((str(s.get("word") or "") for s in sheets or [] if str(s.get("id") or "") == str(L["force"])), "")
        h = _heard(words, word, off - .3, off + secs + .3)
        if h: L["say_t"] = [round(max(0.0, h[0] - off), 3), round(h[1] - off + .5, 3)]
        else: L["say"] = False


def _place_of(view, sheets):
    """(the place a view shows, the place it ends on), each the sheet's "of" or "" - and whether it opens with a change of its own."""
    PP = _PP(); got = []
    for l in (view or {}).get("layers") or []:
        if not isinstance(l, dict): continue
        if isinstance(l.get("change"), dict): got += [l["change"].get("from"), l["change"].get("to")]
        elif isinstance(l.get("place"), str) and l["place"] not in PP._moment_fields(sheets): got.append(l["place"])
    got = [f for f in got if isinstance(f, str)]
    return (got[0], got[-1], len(got) > 1) if got else ("", "", False)


def bridge_kind(a, b):
    """How one place turns into the other, chosen by the two places' own words."""
    if _WATER.search(a) or _WATER.search(b): return "foam"
    if bool(_INDOOR.search(a)) != bool(_INDOOR.search(b)) or (_INDOOR.search(a) and _INDOOR.search(b)): return "door"
    if _SKY.search(a) or _SKY.search(b): return "light"
    return "dust"


BRIDGE_OUT, BRIDGE_IN = .25, .35      # seconds of the old picture covered and of the new one uncovered: 0.6 in all


def film(plans, shots, rows, files, sheets, times=None, words=()):
    """Every plan of a film, in place: the bridges between two places of one deed (law 2), who acts large enough and near after he was shown small (law 3), only heard words lettered (law 4). rows = one script row a shot.
    Asked again on the same plans it gives the same. Never raises, never holds."""
    try: _film(plans, shots, rows, files, sheets, times, [( _norm_word(w.get("w")), float(w["t0"]), float(w["t1"])) for w in words or () if isinstance(w, dict) and _norm_word(w.get("w"))])
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"the laws of the eye were not laid on this film's plans ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    return plans


def _film(plans, shots, rows, files, sheets, times, words):
    PP = _PP(); seq = []
    for i, plan in enumerate(plans or []):
        shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        views = PP.views_of(shot); row = rows[i] if i < len(rows) else {}
        off = float(times[i][0]) if times and i < len(times) else float(shot.get("t0") or 0.0)
        for j, p in enumerate(plan if isinstance(plan, list) else [plan]):
            if not isinstance(p, dict): continue
            view = views[j] if j < len(views) else views[-1]
            secs = float(p.get("secs") or shot.get("secs") or 2.0)
            seq.append((p, view or {}, row, off, secs)); off += secs
    by_pic = {f.get("pic"): (name, f) for name, f in (files or {}).items() if isinstance(f, dict) and f.get("pic")}
    small_one = ""; loud = []
    for p, view, row, off, secs in seq:
        said = PP._texts(row) if row else ""
        p.pop("bridge", None); p.pop("bridge_out", None)
        if words:
            _letters(p, sheets, words, off, secs)
            if any(x.get("by") == "code" for x in p.get("letters") or []): loud.append((off, bool((row or {}).get("climax")), p))
        small_now = bool(_SMALL.search(said))
        here = set()
        for L in p.get("layers") or []:
            if not isinstance(L, dict) or "force" in L or "split" in L or L.get("seat") == "off": continue
            pics = [q.get("pic") for q in L.get("poses") or []] or [L.get("pic")]
            name, f = by_pic.get(pics[0], ("", {}))
            if _kind(sheets, name) not in ("figure", "move"): continue
            being = _of(sheets, name); here.add(being)
            frac = max(((b[3] - b[1]) if b else .9) for b in (by_pic.get(x, ("", {}))[1].get("box") for x in pics))
            acts = "path" in L or len(set(pics)) > 1 or bool(_DEED_WORDS.search(said))
            want = NEAR if small_one == being else 0.0 if small_now or not acts else QUARTER
            if not want: continue
            sizes = [q.get("size", 1.0) for q in L.get("poses") or []] or [e[3] for e in L.get("path") or []] or [L.get("size", 1.0)]
            have = max(float(x) for x in sizes) * frac
            if have >= want - 1e-6 or have <= 0: continue
            k = want / have
            if L.get("poses"):
                for q in L["poses"]:
                    q["size"] = round(float(q.get("size", 1.0)) * k, 4)
                    if isinstance(q.get("to"), list): q["to"] = [q["to"][0], round(q["to"][1] + PP._head_in(q["to"][1], q["size"], 1 - frac, .97), 4)]
            elif L.get("path"): L["path"] = [[*e[:3], round(float(e[3]) * k, 4), *e[4:]] for e in L["path"]]
            else: L["size"] = round(float(L.get("size", 1.0)) * k, 4)
        if small_one in here and not small_now: small_one = ""
        if small_now and here: small_one = sorted(here)[0]
    stay = [x[2] for x in loudest(loud)]
    for _o, _c, p in loud:
        if not any(p is x for x in stay): p["letters"] = [x for x in p["letters"] if x.get("by") != "code"]
    for (p, view, row, _o, secs), (q, after, row2, _o2, secs2) in zip(seq, seq[1:]):
        a, b = _place_of(view, sheets), _place_of(after, sheets)
        if not a[1] or not b[0] or b[2] or _of(sheets, a[1]) == _of(sheets, b[0]) or secs < 1.0 or secs2 < 1.0: continue
        one = {_being_of_layer(l, sheets)[0] for l in view.get("layers") or []} & {_being_of_layer(l, sheets)[0] for l in after.get("layers") or []} - {""}
        deed = bool(_doers(view)) or bool(_DEED_WORDS.search((PP._texts(row) if row else "") + " " + (PP._texts(row2) if row2 else "")))
        if not one or not deed: continue
        kind = bridge_kind(*(_words(PP._field_text(sheets, f)[0] + " " + _of(sheets, f)) for f in (a[1], b[0])))
        p["bridge_out"] = {"kind": kind, "secs": BRIDGE_OUT}; q["bridge"] = {"kind": kind, "secs": BRIDGE_IN}
