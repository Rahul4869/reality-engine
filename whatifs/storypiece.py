"""THE STORY ROAD, the loose pieces a shot is laid together from: which pictures are ordered and in which words, how they are cut from their flat ground, what is looked at, and where each piece stands. See docs/CURRENT/SYSTEM.md."""
# 25 Dec 2026. By hand such films were made from few drawings on a flat ground and moved by code (storystage). This file buys nothing: orders() says what is to be drawn, the road pays for it, cut() takes the pieces out, check() and look() say what
# is wrong with them, place() gives them their numbers. A shot's field "stage" = {"pieces": [{"id", "who": a figure's id or several with "+", "what", "on", "x", "y", "tall"}], "twins": [{"id", "of", "only"}], "do": [..]}; a piece may say its own
# "eyes", "mouth", "hands", "feet" (else the words here say them: a drawing whose eyes nobody ordered came back asleep). A piece that is "letters" is drawn by code and is no order.
# AN ORDER'S refs: "sheet:YOU" = that figure's kept sheet, "piece:BOSS" = the picture exactly as its maker brought it for the order that holds BOSS (whole, not cut). Its "cells" = where each of its ids was ordered to lie (left, top, right, bottom as
# shares of the picture), its "open" = {id: "bottom"} for a figure that the lower edge cuts off, its "said" = {id: its words}.
# KNOWN LIMIT: Google draws at half the price where it may take up to a day (its batch); the road has no second waiting state for that, so it is not used (25 Dec 2026).
# ONE DRAWING FOR ONE THING: the same words in two shots, or under two ids (two coins), are one drawing. names(st, k) says which drawing each id of shot k is; for_shot() hands a shot its files or boxes under its own ids.
from __future__ import annotations
import json, os, re

AIM, MOST, PLACES = 10, 13, 7      # the orders a film is meant to need, the most it may have, and the most empty places beside them (help desk 4, 25 Dec 2026: SNORE needs 13 and 7: a shot without a place buys a clip, Rs 350 with five places, Rs 292 with seven)
STRETCH = 1.6                   # so many times a drawing may be enlarged: past it a face goes soft, and the shot is one step wider (place)
SHEET_MOST = 4                  # the most pieces on one picture
ROOM = {4: 0.25, 3: 0.32, 2: 0.50}      # how tall (a share of the film's picture) a piece may be shown that shares its picture with so many: past it one would see it was drawn small (a drawing is 1376 dots high, the film 1920)
GROUNDS = {"green": "#00FF00", "blue": "#0000FF", "magenta": "#FF00FF"}
STYLE = ("Warm stylised cartoon 3D look of our own. Rounded faces, big expressive eyes, thick clear eyebrows, slightly large heads and hands, matte skin, chunky soft hair and fur. Nothing in the picture is written: no text, no letters, no numbers.")
STYLE_PLAIN = "A soft rounded 3D cartoon, matte surfaces like clay and wool. Nothing in the picture is written: no text, no letters, no numbers."      # for a second order: the maker declined the first one ("interests of third-party content providers")
STYLE_THING = "Warm stylised cartoon 3D look, soft rounded shapes, matte surfaces. Nothing in the picture is written: no text, no letters, no numbers."

# WHICH COLOURS A GROUND SPOILS: (what stands in the figure, how badly). 3 = it is cut away with the ground, or the maker mixes the two (a red man on magenta came back purple); 1 = dark or pale enough that a careful cut keeps it.
_PALE = "".join(rf"(?<!{w}[- ])" for w in ("pale", "light", "navy", "sky", "baby", "powder"))
_SPOILS = {
    "green": ((3, r"\b(?:green|lime|emerald|mint|jade|olive|khaki)\b(?! eyes)"), (3, r"\b(?:frogs?|crocodiles?|leaf|leaves|grass|cactus|cacti|cabbage|lettuce|cucumbers?|broccoli|ivy|plants?|bush(?:es)?|trees?|turtles?|dragons?|avocados?|peas?|clovers?)\b"), (1, r"\b(?:teal|turquoise)\b"), (1, r"\b(?:gold\w*|coins?|brass|mirrors?|chrome|silver\w*|yellow|orange)\b")),
    "blue": ((3, rf"{_PALE}\b(?:blue|cobalt|azure|indigo|ultramarine)\b(?! eyes)"), (1, r"\b(?:pale|light|navy|sky|baby|powder)[- ]blue\b|\b(?:navy|jeans|denim|teal|turquoise|sky|violet)\b"), (1, r"\b(?:mirrors?|chrome|silver\w*)\b")),
    "magenta": ((3, r"\b(?:red|pink|purple|magenta|fuchsia|violet|crimson|scarlet|lilac|plum|rosy?|roses|burgundy|maroon|ruby|raspberr\w*|cherr\w+|strawberr\w+|lipstick|blush\w*|hearts?|lips|tongue|roar\w*|rage|raging|furious)\b"), (1, r"\b(?:black curls|(?:grey|white|silver) (?:hair|curls)|fur|glasses)\b")),
}

def _aloud(t):
    from whatifs import core
    core.log(t, "WARN")
def _text(v, n=600): return _own_design(" ".join(str(v or "").replace('"', "'").split())[:n])

# NOBODY ELSE'S FIGURE. 25 Dec 2026: the boss in a white shirt and tie, his whole face bright red with rage, was declined by Google's maker ("interests of third-party content providers"): as drawn by those words he is a studio's well-known figure
# of anger. A feeling colours the cheeks here, never a whole head: said so from the first order on.
_HUE = r"(?:(?:bright|deep|dark|all|completely|fiery|glowing|beet|tomato)[- ])*(?:red|purple|crimson|scarlet|blue|green|yellow)(?:[- ]?faced)?"
_COLOURED = ((re.compile(rf"\b(his|her|its|their|the|a|whole)\s+(?:whole |entire )?(?:face|head|skin)\s+(?:is |turns |goes |turned |gone |glows )?{_HUE}\b(?: with (?:rage|anger|fury))?", re.I), r"\1 cheeks flushed warm pink"), (re.compile(rf"\b(?:a |an )?{_HUE}[- ](?:face|head|skin)\b", re.I), "flushed cheeks"), (re.compile(rf"\b(?:red|purple|crimson)[- ]faced\b", re.I), "with flushed cheeks"))
def _own_design(t):
    for rx, say in _COLOURED: t = rx.sub(say, t)
    return t
def _stop(t): t = str(t or "").strip(); return t if not t or t[-1] in ".!?" else t + "."
def _shots(st): return [x for b in st["beats"] for x in b["shots"]]
def _whos(p): return [w for w in re.split(r"[+,&\s]+", str(p.get("who") or "").upper()) if w]
def _fig(st, i): return next((f for f in st["figures"] if f["id"] == i), None)

def ground(words):
    """The colour of the flat ground for a drawing of these words: the one that spoils least of it. Red, pink and purple never stand on magenta, green never on green, blue never on blue, as long as one ground is left that is free of it."""
    cost = _spoilt(words); return min(GROUNDS, key=lambda g: (cost[g], list(GROUNDS).index(g)))
def _spoilt(words): w = _text(words, 6000).lower(); return {g: sum(n for n, rx in rules if re.search(rx, w)) for g, rules in _SPOILS.items()}
def _other(order):
    """The next best ground, for a picture whose ground lay in the figure; the same one when every other would spoil it for certain (3)."""
    cost = _spoilt(" ".join((order.get("said") or {}).values())); free = [g for g in GROUNDS if g != order["ground"] and cost[g] < 3]; return min(free, key=lambda g: (cost[g], list(GROUNDS).index(g))) if free else order["ground"]


# ------------------------------------------------------------------ the words of a body
_HAS = {"eyes": r"\b(?:eyes?|eyelids?|looks?|looking|gaz\w+|star(?:es|ing)|wink\w*|glar\w+)\b", "mouth": r"\b(?:mouth|smil\w+|grin\w*|lips?|teeth|tongue|pout\w*|frown\w*)\b", "hands": r"\b(?:hands?|arms?|fists?|fingers?|hold\w*|grip\w*|carr(?:y|ies|ying)|point\w*|wav(?:es|ing)|hug\w*|clap\w*)\b", "feet": r"\b(?:foot|feet|legs?|kneel\w*|sit\w*|walk\w*|run\w*|jump\w*|tiptoe\w*|heels?|danc\w+|fall\w*|fl(?:y|ies|ying)|lies|lying)\b"}
_FACE = ((r"\b(?:roar\w*|shout\w*|yell\w*|scream\w*|furious|angry|rage|raging)\b", "wide open, glaring straight at us under low, drawn eyebrows", "wide open in a shout, both rows of teeth seen"),
         (r"\b(?:asleep|sleep\w*|snor\w*|doz\w*|dream\w*|unconscious)\b", "both softly closed", "a finger wide open, relaxed"),
         (r"\b(?:laugh\w*|giggl\w*)\b", "open, bright, narrowed by the laugh", "wide open, laughing"),
         (r"\b(?:startl\w*|surpris\w*|shock\w*|gasp\w*|terrif\w*|scared|afraid|fright\w*|panic\w*|amaz\w*|astonish\w*)\b", "both very wide open, white all round the irises", "a small round O"),
         (r"\b(?:sad\w*|cr(?:y|ies|ying)|weep\w*|lonely|sorry|ashamed)\b", "open and wet, looking down", "closed, its corners turned down"),
         (r"\b(?:proud\w*|happy|happily|delight\w*|pleased|content|glad)\b", "both wide open and shining, looking at us", "a broad smile, lips closed"),
         (r"\b(?:tired|bored|weary)\b", "open, the lids half down", "closed, straight"))
_AWAY = {"bust": r"\b(?:head and shoulders|bust|(?:only|just) (?:his|her|its|the) (?:face|head)|from the (?:chest|shoulders|neck) up|portrait)\b", "half": r"\b(?:from the (?:belt|waist|hips?) up|to the (?:belt|waist)|half figure|upper body|behind (?:a|the|his|her) (?:desk|table|counter|wall))\b"}
_HELD = re.compile(r"\b(?:hold\w*|grip\w*|carr(?:y|ies|ying)|clutch\w*|lift\w*|pull\w*|push\w*|tuck\w*|grab\w*|squeez\w*|wring\w*|catch\w*)\b", re.I)
_SEEN_THROUGH = re.compile(r"\b(?:glass(?!es)|water|ice(?! cream)|bottle|jar|crystal|see-through|transparent)\b", re.I)

def _cutoff(p):
    """bust, half or "": how much of the body is drawn."""
    what = p.get("what") or ""
    if p.get("cut") is not None: return p["cut"]      # another pose of a body that is known
    if not _whos(p): return ""
    return next((k for k, rx in _AWAY.items() if re.search(rx, what, re.I)), "") or ("half" if (p.get("on") == "lower edge" or _tall(p) > 1.0) and not re.search(r"\b(?:whole|head to (?:foot|toe|shoes?))\b", what, re.I) else "")

def _limbs(p, beast=False):
    """What eyes, mouth, each hand and the feet do, always all four: from the piece's own fields, else from its words, else the usual for what it feels. What its words say already is not said a second time."""
    what = _text(p.get("what") or p.get("only")); own = lambda k: _text(p.get(k), 200); n = len(_whos(p)) > 1; face = next(((e, m) for rx, e, m in _FACE if re.search(rx, what, re.I)), ("both open, alive, looking at us", "closed, relaxed, the hint of a smile")); cut = _cutoff(p); out = []
    said = lambda k: re.search(_HAS[k], what, re.I)
    for k, name, usual in (("eyes", "Eyes", face[0]), ("mouth", "Mouth", face[1])):
        if own(k) or not said(k): out.append(f"{name}{' of each' if n and not own(k) else ''}: {_stop(own(k) or usual)}")
    if not beast:
        if own("hands"): out.append(f"Left hand and right hand: {_stop(own('hands'))}")
        elif cut == "bust": out.append("Hands: both outside the picture.")
        elif not said("hands") and p.get("cut") is None: out.append("Left hand and right hand: both seen, open and empty, the arms hanging a little away from the body.")
        elif re.search(r"\bbehind (?:his|her|their|its|the) back\b|\b(?:hands?|arms?)\b[^.;,]{0,30}\b(?:hidden|unseen|pockets?|sleeves?|under)\b", what, re.I): out.append("No hand is seen.")
        elif p.get("cut") is None: out.append("Both hands are seen and do just this; a hand that has nothing to do hangs open beside the body.")
        if _HELD.search(what + " " + own("hands")): out.append("THE GRIP: the fingers close round what is held, the thumb on the near side; hand and thing touch, nothing hangs in the air beside the hand, and no finger is seen through it.")
    if own("feet"): out.append(f"Feet: {_stop(own('feet'))}")
    elif cut: out.append("Legs and feet: outside the picture.")
    elif not said("feet"): out.append(("All four paws" if beast else "Feet") + ": flat on one level, seen whole, the weight on them.")
    if n and not cut: out.append("Each one's legs and feet come straight down from his or her own body, in his or her own shoes: no foot lies under the other one.")
    return " ".join(out)

def _ground_words(g):
    return (f"THE GROUND: one single perfectly even pure {g}, {GROUNDS[g]}, from edge to edge, like a studio's {g} screen: no floor, no shadow on it, no gradient, no pattern, no second colour, nothing else. No {g} light falls on what stands before it, no white outline, no glow round it.")

_LEGS = re.compile(r"\b(?:foot|feet|legs?|shoes?|boots?|socks?|slippers?|trousers|jeans|tights|ankles?|knees?|knee-length)\b", re.I)

def _people(st, ids, cut=""):
    """The figures of a piece as their maker is told of them: by name, their own words and the sign of the film. cut = the lower part is not in the picture: then no word of it goes out, else it is drawn all the same."""
    out = []
    for i in ids:
        f = _fig(st, i)
        if f: out.append(_stop(f.get("words") or f["who"]) + (f" The sign of this film: {_stop(f['sign'])}" if f.get("sign") and f["sign"] not in (f.get("words") or "") else ""))
    if not cut: return " ".join(out)
    return " ".join(_stop(", ".join(c)) for t in re.split(r"(?<=[.;])\s+", " ".join(out)) if (c := [c.rstrip(" .;") for c in re.split(r",\s+", t) if not _LEGS.search(c)]))

def _name(st, ids): return " and ".join(f["who"].split(",")[0].strip() for i in ids if (f := _fig(st, i))) or "the figure"
def _beast(st, ids):
    from whatifs import storypics as SP
    return bool(ids) and len(SP.animals(st, ids)) == len(ids)

def _one(st, p, many=False):
    """The words of one piece: who, what it does, and every limb."""
    ids = _whos(p); what = _stop(_text(p.get("what"))); glass = " Its glass is thick, milky and frosted, nothing is seen through it." if _SEEN_THROUGH.search(what) else ""
    if not ids: return what[:1].upper() + what[1:] + glass
    beast = _beast(st, ids); body = "one head, four legs, one tail" if beast else "one head and two arms" + ("" if _cutoff(p) else ", two legs, two feet") + "; a hand that is seen has four fingers and a thumb"
    return f"{_name(st, ids)}: {what}{glass} {_limbs(p, beast)}" + ("" if many else f" {'Each has' if len(ids) > 1 else 'It has'} {body}.")

def _figure(st, p, g):
    ids = _whos(p); cut = _cutoff(p); n = len(ids); who = "ONE single thing" if not ids else "ONE single figure" if n == 1 else f"ONE group of {n} figures who belong together"
    ref = "" if not ids else f"Exactly {'as' if n == 1 else 'as they stand'} in the reference picture{'' if n == 1 else 's'}: same face, same hair, same clothes, same colours. {_people(st, ids, cut)} "
    stand = ("It FILLS the picture from just under the upper edge down to the lower edge. It is cut off straight by the LOWER edge of the picture and by no other: hair, elbows and everything it wears keep a clear gap to the left, right and upper edge." if cut
             else "It is WHOLE, from its top to its lowest point, and fills most of the height; a clear gap of the ground all round, it touches no edge.")
    return " ".join(t for t in (f"A picture for animation: {who}, alone, large, in the middle of an upright 9:16 picture on a flat ground.", f"WHAT IS SEEN: {_one(st, p)}", ref.strip(), stand, _ground_words(g), "Soft even light from the front.", STYLE if ids else STYLE_THING) if t)

def _twin(st, t, base, g):
    only = _text(t.get("only")); own = [f"{n}: {_stop(_text(t[k], 200))}" for k, n in (("eyes", "Eyes"), ("mouth", "Mouth"), ("hands", "Left hand and right hand"), ("feet", "Feet")) if t.get(k)]; face = not re.search(_HAS["hands"] + "|" + _HAS["feet"], only, re.I) and not t.get("hands") and not t.get("feet")
    if not own and _whos(base) and face and not (re.search(_HAS["eyes"], only, re.I) and re.search(_HAS["mouth"], only, re.I)):
        e, m = next(((e, m) for rx, e, m in _FACE if re.search(rx, only, re.I)), ("", "")); own = [f"Eyes: {e}." for _ in (0,) if e and not re.search(_HAS["eyes"], only, re.I)] + [f"Mouth: {m}." for _ in (0,) if m and not re.search(_HAS["mouth"], only, re.I)]
    keep = ("The head does not turn and does not move. " if face else "Whoever stands keeps the feet on the same spot. ") + "Whatever these words do not name stays dot for dot where it is: hair, hands, clothes, things."
    return " ".join(x for x in ("Change the reference picture. Draw exactly this picture again: the same figure, the same size, the same place in the picture, the same outline, the same clothes and colours, the same light.", f"ONLY THIS IS NEW: {_stop(only)}", " ".join(own), keep,
                                "A face that was red or pale with a feeling has its own usual skin colour again, unless the new words say otherwise." if face and re.search(r"\b(?:red|purple|pale|crimson|scarlet)\b", _text(base.get("what")), re.I) else "", _ground_words(g)) if x)

MOST_TEXT = 2380                # the maker takes 2400 signs (samplekinds)
_SPARE = ("Soft even light from the front, the same on all.", "Soft even light from the front.", " thick clear eyebrows, slightly large heads and hands, matte skin, chunky soft hair and fur.")
def _fit(words):
    """An order as long as the maker takes it: the general words of the look give way, then the last sentences of who it is (the reference picture shows it), never the ground."""
    for t in _SPARE: words = words if len(words) <= MOST_TEXT else words.replace(t, "")
    if len(words) <= MOST_TEXT: return words
    a, g, b = words.partition("THE GROUND:"); return a[:MOST_TEXT - len(g + b) - 2].rsplit(". ", 1)[0] + ". " + g + b

def cells(n):
    """Where n pieces lie on one picture: two or three one above the other, four in two rows of two."""
    if n == 1: return [[0.0, 0.0, 1.0, 1.0]]
    if n == 4: return [[0.0, 0.0, 0.5, 0.5], [0.5, 0.0, 1.0, 0.5], [0.0, 0.5, 0.5, 1.0], [0.5, 0.5, 1.0, 1.0]]
    return [[0.0, i / n, 1.0, (i + 1) / n] for i in range(n)]

_WHERE = {2: ("TOP HALF", "BOTTOM HALF"), 3: ("TOP", "MIDDLE", "BOTTOM"), 4: ("TOP LEFT", "TOP RIGHT", "BOTTOM LEFT", "BOTTOM RIGHT")}

def _sheet(st, ps, g):
    """Several pieces on one picture. ps = [(film id, its words' piece, the piece it is a twin of or None)]."""
    n = len(ps); ids = list(dict.fromkeys(i for _i, p, b in ps for i in _whos(b or p))); kin = all(b is not None for _i, _p, b in ps[1:]) or bool(ids) and len({tuple(_whos(b or p)) for _i, p, b in ps}) == 1; num = {2: "TWO", 3: "THREE", 4: "FOUR"}[n]
    head = f"{num} {'views of the SAME ' + ('figure' if ids else 'thing') if kin else 'separate things'}, {'two rows of two' if n == 4 else 'one above the other'}, each large in its own part of an upright 9:16 picture, on one flat ground. There are exactly {num} in the picture and nothing else; a wide empty gap of the ground between them and to every edge, nothing touches, nothing overlaps."
    say = [f"{w}: {_one(st, dict(p, what=p['only'], who=b.get('who'), on=b.get('on'), cut=_cutoff(b)) if b is not None else p, True)}" for w, (_i, p, b) in zip(_WHERE[n], ps)]; cut = any(_cutoff(b or p) for _i, p, b in ps)
    same = f"All {num} are the same one: same size, same shape, same colours, same clothes, seen from the same side; only what is said of each is different." if kin else ""
    ref = f"Exactly as in the reference picture{'s' if len(ids) > 1 else ''}: same face, same hair, same clothes, same colours. {_people(st, ids, cut)}" if ids else ""
    ends = "Each is cut off straight at its lower end, with the ground below it." if cut else "Each is whole."
    return " ".join(t for t in (f"A picture for animation: {head}", " ".join(say), same, ref, ends, _ground_words(g), "Soft even light from the front, the same on all.", STYLE if ids else STYLE_THING) if t)


# ------------------------------------------------------------------ the empty places
def _nouns(text): return {w for w in re.findall(r"[a-z]{3,}", _text(text).lower()) if w not in _SMALL}
_SMALL = set("the and with from his her its one two three four single small large big same whole gold golden red blue green grey brown black white yellow orange pink purple open closed high low very this that for into onto over under upon left right half wide soft old new empty alone lying lies hanging hangs standing stands sitting sits all each both more some full made seen side front back top bottom".split())

def _place(st, ks):
    """The words of the place behind the pieces of the shots ks, EMPTY: who and what moves there is laid on it later, and stands in none of its words (a bubble and coins that were drawn into the picture could never move)."""
    xs = _shots(st); x = xs[ks[0] - 1]; words = next(p["words"] for p in st["places"] if p["id"] == x["place"]); ps = [p for k in ks for p in (xs[k - 1]["stage"].get("pieces") or []) if not p.get("letters")]
    gone = {n[:-1] if n.endswith("s") and len(n) > 4 else n for p in ps if not _whos(p) for n in _nouns(re.split(r",| on | in | with | of ", p.get("what") or "")[0])}; people = [f["who"].split(",")[0].strip() for f in st["figures"]] + [f["id"] for f in st["figures"]]
    keep = [t for t in re.split(r"(?<=[,;.])\s+", words) if not any(re.search(rf"\b{re.escape(n)}(?:s|es)?\b", t, re.I) for n in gone) and not any(re.search(rf"\b{re.escape(w)}\b", t, re.I) for w in people)]
    on = {p.get("on") for p in ps}; room = ["The middle of the picture is one calm, plain, open space from side to side."]
    if "floor" in on: room.append("The lower third is open floor, bare and level, seen a little from above, with nothing standing on it.")
    if "lower edge" in on: room.append("The lower half is plain, nothing stands in it.")
    if "air" in on: room.append("The air in the upper half is free, the wall or sky behind it even.")
    from whatifs import storypics as SP
    frame = x["camera"].split(",")[0]
    return " ".join(t for t in ("An EMPTY place, upright 9:16, as a stage before anybody has come.", f"The place: {_stop(' '.join(keep).rstrip(' ,;.') or words)}", " ".join(room), f"Seen: {_stop(frame)}" if SP.FRAMED.search(frame) and not re.search(r"\b(?:face|him|her|close|near)\b", frame, re.I) else "Seen from the front, at the height of a standing person's chest, the lines level.",
                                "Nobody is in it: no person, no animal, no figure, no hand, no face, also none on a wall or a screen. Nothing flies or falls.", "Every thing in it stands whole and still, with its own soft shadow.", STYLE_THING, SP.light(st, ks[0])) if t)


# ------------------------------------------------------------------ what is ordered
def _key(p): return ("+".join(_whos(p)), _text(p.get("what")).lower(), *(_text(p.get(k)).lower() for k in ("eyes", "mouth", "hands", "feet")))
def _tall(p): return max([float(p.get("tall") or 0.25)] + [float(k["tall"]) for k in p.get("keys") or [] if k.get("tall")])

def _all(st):
    """Every drawing of the film: ({film id: {"p", "of", "shots", "tall"}}, {(shot, id there): film id})."""
    got, at, known = {}, {}, {}
    for k, x in enumerate(_shots(st), 1):
        stage = x.get("stage") or {}
        for p in stage.get("pieces") or []:
            if p.get("letters") or not p.get("what"): continue
            i = known.get(_key(p))
            if i is None: i = known[_key(p)] = p["id"] if p["id"] not in got else f"{p['id']}_{k}"; got[i] = {"p": p, "of": None, "shots": [], "tall": 0.0}
            at[k, p["id"]] = i; got[i]["shots"] += [k] if k not in got[i]["shots"] else []; got[i]["tall"] = max(got[i]["tall"], _tall(p))
        for t in stage.get("twins") or []:
            of = at.get((k, t.get("of")))
            if of is None or not t.get("only"): continue
            if got[of]["of"]: of = got[of]["of"]      # a twin of a twin is a twin of the first
            key = ("twin", of, _key(dict(t, what=t["only"], who=""))); i = known.get(key)
            if i is None: i = known[key] = t["id"] if t["id"] not in got else f"{t['id']}_{k}"; got[i] = {"p": t, "of": of, "shots": [], "tall": 0.0}
            at[k, t["id"]] = i; got[i]["shots"] += [k] if k not in got[i]["shots"] else []; got[i]["tall"] = max(got[i]["tall"], got[of]["tall"])
    for d in got.values(): d["tall"] = max(d["tall"], got[d["of"]]["tall"]) if d["of"] else d["tall"]
    return got, at

def names(st, k): return {i: n for (j, i), n in _all(st)[1].items() if j == k}
def for_shot(st, k, of): return {i: of[n] for i, n in names(st, k).items() if n in of}

def _worn(st, p):
    """The figure whose own thing this is (the orange sock of the young man), so that its sheet is the reference: by two words of it that stand together in his."""
    from whatifs import storyshort as ST
    mine = ST._marks(p.get("what") or ""); return next((f["id"] for f in st["figures"] if mine & ST._marks(f"{f['words']} {f.get('sign') or ''}")), None) if mine else None

def _mood(p): return next((n for n, (rx, _e, _m) in enumerate(_FACE) if re.search(rx, _text(p.get("what") or p.get("only")), re.I)), None)

def _room(st, out, got):
    """At most MOST of the orders, in their order. What falls out first: a second face of a mood that is drawn already, then other second faces, then what stands in the middle of the film. What the last shot needs, the end of the joke, falls last; what
    the first shot shows goes just before it."""
    last = len(_shots(st)); base = lambda o: o.get("of")
    def rank(o):
        if last in o["shots"]: return 0
        if not base(o): return 1 if 1 in o["shots"] else 2
        i = o["ids"][0]; kin = [got[base(o)]["p"]] + [d["p"] for j, d in got.items() if d["of"] == base(o) and list(got).index(j) < list(got).index(i)]; m = _mood(got[i]["p"]); return 5 if m is not None and m in [_mood(p) for p in kin] else 3 if 1 in o["shots"] else 4
    keep = sorted(range(len(out)), key=lambda n: (rank(out[n]), n))[:MOST]; out = [o for n, o in enumerate(out) if n in keep]; there = {i for o in out for i in o["ids"]}; return [o for o in out if not base(o) or base(o) in there]

def paper(st):
    """What the film needs, said before its first order: {"orders", "places", "left_out": [pieces no order brings], "say": "" or one line when it is more than AIM}. The number comes from the paper alone: it does not grow while the film is made."""
    os_ = orders(st); d = [o for o in os_ if o["kind"] != "place"]; there = {i for o in d for i in o["ids"]}; out = [i for i in _all(st)[0] if i not in there]; n = len(d)
    return {"orders": n, "places": len(os_) - n, "left_out": out, "say": "" if n <= AIM and not out else f"this film needs {n} drawings and {len(os_) - n} places, more than the {AIM} aimed at" + (f"; no room for {', '.join(out)}" if out else "")}

_TOLD = set()
def orders(st):
    """What is to be drawn for the shots that carry a stage: at most MOST orders and the empty places. The figures first, then their twins, the small things together on as few pictures as their size allows. An order that found no room is left out,
    a twin before a figure: then the first drawing stays."""
    got, _at = _all(st); out, done = [], set(); sheets_ = []
    say = lambda i: " ".join(_text(v) for v in (*(got[i]["p"].get(k) for k in ("what", "only", "eyes", "mouth", "hands", "feet")), _people(st, _whos(got[got[i]["of"] or i]["p"]))))
    colour = lambda ids: ground(" ".join(say(i) for i in ids)); twins = lambda i: [j for j, d in got.items() if d["of"] == i]
    small = lambda i: not got[i]["of"] and (not _whos(got[i]["p"]) or _cutoff(got[i]["p"]) == "bust" or _beast(st, _whos(got[i]["p"]))) and got[i]["tall"] <= ROOM[2]
    shots = lambda ids: sorted({k for i in ids for k in got[i]["shots"]}); fits = lambda ids: len(ids) <= SHEET_MOST and max(got[i]["tall"] for i in ids) <= ROOM[max(2, len(ids))]
    def make(kind, ids, words, refs, g, **m): return {"id": ids[0] if kind != "sheet" else "SHEET_" + ids[0], "shots": shots(ids), "kind": kind, "ids": ids, "words": _fit(words), "refs": refs, "ground": g, "cells": cells(len(ids)), "open": {i: "bottom" for i in ids if _cutoff(got[got[i]["of"] or i]["p"])}, "said": {i: say(i) for i in ids}, **m}
    groups = []
    for i in [i for i in got if small(i)]:      # one thing and its other poses stay on one picture; so do the faces of one figure
        fam = [i]
        for j in twins(i): fam += [j] if fits(fam + [j]) else []
        mate = next((g for g in groups if _whos(got[i]["p"]) and _whos(got[g[0]]["p"]) == _whos(got[i]["p"]) and fits(g + fam)), None)
        mate.extend(fam) if mate else groups.append(fam)
    clean = lambda ids: (lambda g: all(not re.search(rx, _text(say(i), 6000), re.I) for i in ids for n, rx in _SPOILS[g] if n == 3))(colour(ids))
    for g in sorted(groups, key=lambda g: (-len(g), max(got[i]["tall"] for i in g))):      # ... and what is left over fills them up, where one ground serves all of them
        box = next((s for s in sheets_ if not _whos(got[g[0]]["p"]) and not _whos(got[s[0]]["p"]) and fits(s + g) and clean(s + g)), None)
        box.extend(g) if box else sheets_.append(list(g))
    for i in got:
        if got[i]["of"] or any(i in s for s in sheets_): continue
        p = got[i]["p"]; g = colour([i] + [j for j in twins(i) if not any(j in s for s in sheets_)]); w = _worn(st, p); out.append(make("figure", [i], _figure(st, p, g), [f"sheet:{w}" for w in _whos(p) or ([w] if w else [])], g))
    for s in sheets_:
        g = colour(s + [j for i in s for j in twins(i)]); refs = list(dict.fromkeys(f"sheet:{w}" for i in s for w in (_whos(got[got[i]["of"] or i]["p"]) or [_worn(st, got[got[i]["of"] or i]["p"])]) if w))
        if len(s) == 1: out.append(make("figure", s, _figure(st, got[s[0]]["p"], g), refs, g))
        else: out.append(make("sheet", s, _sheet(st, [(i, got[i]["p"], got[got[i]["of"]]["p"] if got[i]["of"] else None) for i in s], g), refs, g, kin={i: got[i]["of"] for i in s if got[i]["of"]}))
    had = {i: o for o in out for i in o["ids"]}
    for i in (i for i in got if got[i]["of"]):
        if i in had or got[i]["of"] not in had or len(had[got[i]["of"]]["ids"]) > 1: continue      # a twin of what lies on a full sheet: that drawing is no picture of its own to draw again
        o = had[got[i]["of"]]; out.append(make("twin", [i], _twin(st, got[i]["p"], got[got[i]["of"]]["p"], o["ground"]), [f"piece:{got[i]['of']}"], o["ground"], of=got[i]["of"]))
    out = _room(st, out, got); places = {}
    for k, x in enumerate(_shots(st), 1):
        if x.get("stage"): places.setdefault((x["place"], x.get("light") or "", bool(re.search(r"\b(?:from (?:straight )?above|overhead|bird)", x["camera"] + " " + x["start"], re.I))), []).append(k)
    lost = [i for i in got if i not in {j for o in out for j in o["ids"]}]; far = [k for ks in list(places.values())[PLACES:] for k in ks]
    if (lost or far) and (key := (str(st.get("id")), *lost, *far)) not in _TOLD:      # once, and aloud: nobody would miss them before the film is seen
        _TOLD.add(key); _aloud(f"the loose pieces of {st.get('id')} need more than {MOST} drawings or {PLACES} places: " + "; ".join(t for t in (f"never drawn: {', '.join(lost)}" if lost else "", f"no place for the shots {', '.join(map(str, far))}" if far else "") if t))
    return out + [{"id": f"PLACE_{ks[0]}", "shots": ks, "kind": "place", "ids": [f"PLACE_{ks[0]}"], "words": _place(st, ks), "refs": [], "ground": "", "cells": cells(1), "open": {}, "said": {}} for ks in list(places.values())[:PLACES]]


# ------------------------------------------------------------------ the second order, and never a third
_LIKE = ((re.compile(r"\b(?:completely |all )?bald(?: on top| head)?\b", re.I), re.compile(r"\bmoustache\b", re.I), "short thin grey hair combed to one side"),)      # two marks that together make a man somebody else's figure: the first one gives way

_BY_REF = re.compile(r"Exactly as(?: they stand)? in the reference pictures?: same face, same hair, same clothes, same colours\. ?")

def _who(st, o): return {w for p in _pieces(st, o["ids"]) for w in _whos(p)}
def _no(why):
    from whatifs import samplekinds as SK
    return not isinstance(why, (list, tuple)) and (type(why).__name__ == "Declined" or SK.declined(str(why)))

def refused(st, order, why, had=()):
    """The maker drew this figure once and declined its second picture: then it is the figure that is refused, and no words mend that. {"figure", "say", "skip": the ids of the orders of this figure alone that are not to be bought any more}, or None: it
    is the picture (the first of this figure, or two are there already), or no refusal at all. had = as in again(), which gives no second order in this case."""
    who = _who(st, order); here = lambda o: bool({o["id"], *o["ids"]} & set(had))
    if not _no(why) or len(who) != 1: return None
    mine = [o for o in orders(st) if o["kind"] != "place" and _who(st, o) == who]; there = [o for o in mine if o["id"] != order["id"] and here(o)]
    if len(there) != 1: return None
    i = next(iter(who)); return {"figure": i, "say": f"this figure is refused, not this picture: {i} was drawn once ({there[0]['id']}) and declined at the second picture ({order['id']}); nothing more is ordered of {i}, the film needs another figure in this part or does with what is there",
                                 "skip": [o["id"] for o in mine if o["id"] == order["id"] or not here(o)]}

def again(st, order, why, had=()):
    """The one second order for a picture that failed, or None: then the road goes on without it (a twin: the first drawing stays; a figure: cut from its own kept sheet by storymask; a small thing: the shot does without it). why = the maker's own
    refusal (sellers.Declined, samplekinds.declined) or the faults that check and look found. had = the ids of the orders, or of their pieces, whose pictures are there already. A figure
    of the kept cast (data/story/cast) stays recognisable in it; only one who was made up for this film may get another head, and not when another picture of him stands in the film."""
    if order.get("second"): return None
    there_ = lambda o: bool({o["id"], *o["ids"]} & set(had))
    faults = why if isinstance(why, (list, tuple)) else None; words, _g0 = order["words"], order["ground"]
    if faults is not None:
        say = " ".join(dict.fromkeys(_stop(_text(f.get("say"), 160)) for f in faults if f.get("say")))
        if not say: return None
        if order["ground"] and any(f.get("kind") == "ground_seen" for f in faults) and (g := _other(order)) != order["ground"]:      # the same ground would lie in the figure once more
            order = dict(order, ground=g); words = words.replace(_ground_words(_g0), _ground_words(g)); say = " ".join(dict.fromkeys([_stop(_text(f.get("say"), 160)) for f in faults if f.get("say") and f.get("kind") != "ground_seen"] + [f"the colour of the ground lay in the figure; the ground is pure {g} now."]))
        return dict(order, second=True, words=_fit(f"MIND THIS ABOVE ALL, the last try had this fault: {say} {words}"))
    if not _no(why): return dict(order, second=True)      # the seller was out, not unwilling: the same order once more
    if order["kind"] == "twin" or refused(st, order, why, had): return None      # it would be declined with its first drawing beside it once more
    from whatifs import storyshort as ST
    kept = {c["id"] for c in ST.cast()}; who = _who(st, order); ours = who & kept; there = next((o["id"] for o in orders(st) if who and there_(o) and o["id"] != order["id"] and o["kind"] != "twin" and _who(st, o) == who), None)
    words = words.replace(STYLE, STYLE_PLAIN); refs = [f"piece:{there}"] if there else [r for r in order["refs"] if not r.startswith("sheet:")]
    if not refs: words = _BY_REF.sub("", words)
    stands = there or any(set(o["refs"]) & set(order["refs"]) for o in orders(st) if o["id"] != order["id"] and there_(o))
    if ours or not who or stands: return dict(order, second=True, refs=refs, words=words)      # a figure of the kept cast, and one of whom another picture stands in the film, stays himself: his own words in full, and beside them a picture our maker drew of him already, if there is one
    for rx, with_, new in _LIKE: words = rx.sub(new, words) if with_.search(words) else words
    return dict(order, second=True, refs=refs, words="A new figure of our own invention who looks like nobody known from any film, book or game. " + words)

def _pieces(st, ids):
    got, _at = _all(st); return [got[got[i]["of"] or i]["p"] for i in ids if i in got]


# ------------------------------------------------------------------ cutting
def _file(outdir, i, ext="png"): return os.path.join(outdir, re.sub(r"[^A-Za-z0-9_-]", "_", i) + "." + ext)
def told(path):
    """What the cut wrote down beside a piece: its place in the picture it was drawn in and on its canvas, what was found of the ground, how many parts; {} = nothing."""
    try:
        with open(path[:-4] + ".json", encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}

def _keep(path, rgba, note):
    import cv2, numpy as np
    cv2.imwrite(path, np.uint8(np.clip(rgba, 0, 255).round()))
    with open(path[:-4] + ".json", "w", encoding="utf-8", newline="\n") as f: json.dump(note, f)
    return path

def _gray(rgba):
    import cv2, numpy as np
    a = rgba[:, :, 3:].astype(np.float32) / 255; return cv2.cvtColor(np.uint8(rgba[:, :, :3] * a + 128 * (1 - a)), cv2.COLOR_BGR2GRAY)

def _shift(a, b):
    """How the picture b lies on the picture a (the same figure, drawn a second time): (2 x 3 matrix that lays b on a, how far a dot moves by it as a share of the picture's height), or None when too little of the two is the same."""
    import cv2, numpy as np
    orb = cv2.ORB_create(3000, fastThreshold=8); (ka, da), (kb, db) = (orb.detectAndCompute(_gray(v), cv2.erode(np.uint8(v[:, :, 3] > 200), np.ones((5, 5), np.uint8))) for v in (a, b))
    if da is None or db is None or len(ka) < 30 or len(kb) < 30: return None
    near = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(db, da)
    if len(near) < 30: return None
    p, q = np.float32([kb[m.queryIdx].pt for m in near]), np.float32([ka[m.trainIdx].pt for m in near]); M, ok = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=2.5 * a.shape[0] / 1376, maxIters=5000)
    if M is None or ok.sum() < 30 or ok.mean() < 0.2: return None
    s = float(np.hypot(M[0, 0], M[0, 1])); turn = abs(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
    if not 0.8 < s < 1.25 or turn > 6: return None
    on = p[ok.ravel() > 0]; moved = np.linalg.norm(on @ M[:, :2].T + M[:, 2] - on, axis=1); return M, float(np.percentile(moved, 90)) / a.shape[0]

def _same_canvas(outdir, base, ids):
    """A figure and its twins on one canvas, each as it lies on the first drawing, so that one jumps to the other in place. The files are written anew under their names. "own" = where the first drawing itself lies on the canvas (shares)."""
    import cv2, numpy as np
    have = [(i, _file(outdir, i)) for i in [base, *ids] if os.path.exists(_file(outdir, i))]; notes = {i: told(p) for i, p in have}
    if base not in notes or len(have) < 2: return
    L, T, R, B = (f(notes[i]["at"][n] for i in notes) for n, f in enumerate((min, min, max, max))); bx = notes[base]["at"]
    for i, p in have:
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED); n = notes[i]; x, y = n["on"]; w, h = n["at"][2] - n["at"][0], n["at"][3] - n["at"][1]; page = np.zeros((B - T, R - L, 4), np.uint8); page[n["at"][1] - T:n["at"][1] - T + h, n["at"][0] - L:n["at"][0] - L + w] = im[y:y + h, x:x + w]
        _keep(p, page, {**n, "on": [n["at"][0] - L, n["at"][1] - T], "own": [(bx[0] - L) / (R - L), (bx[1] - T) / (B - T), (bx[2] - L) / (R - L), (bx[3] - T) / (B - T)]})

def _one_scale(outdir, ids):
    """The poses of one thing from one picture on canvases of one size, their feet on one spot: so a crouching sheep stays smaller than a leaping one, and the thing does not jump when the pose changes."""
    import cv2, numpy as np
    have = [(_file(outdir, i), told(_file(outdir, i))) for i in ids]
    if len(have) < 2: return
    size = [(n["at"][2] - n["at"][0], n["at"][3] - n["at"][1]) for _p, n in have]; W, H = max(w for w, _h in size), max(h for _w, h in size)
    for (p, n), (w, h) in zip(have, size):
        x, y = n["on"]; im = cv2.imread(p, cv2.IMREAD_UNCHANGED)[y:y + h, x:x + w]; page = np.zeros((H, W, 4), np.uint8); x, y = (W - w) // 2, H - h; page[y:y + h, x:x + w] = im; w0, h0 = size[0]
        _keep(p, page, {**n, "on": [x, y], "own": [(W - w0) // 2 / W, (H - h0) / H, ((W - w0) // 2 + w0) / W, 1.0]})

def _print(path):
    """The sum of a picture's bytes: the same drawing is not cut a second time; "" = it cannot be read."""
    import hashlib
    try:
        with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError: return ""

def kept(who, outdir):
    """A figure of the kept cast cut from its own sheet, standing calm: {id: file} or {}, for one whose picture the maker will not draw. By the trained cutter (storymask): his shirt and the white of his eyes have the color of the sheet's ground, by color
    they would go with it."""
    from whatifs import storymask as MASK, storyshort as ST
    c = next((c for c in ST.cast() if c["id"] == who), None)
    if not c: return {}
    os.makedirs(outdir, exist_ok=True); p = _file(outdir, "KEPT_" + who); return {who: p} if MASK.cut(os.path.join(os.path.dirname(os.path.abspath(ST.__file__)), "data", "story", "cast", c["file"]), None, p)["file"] else {}

def cut(path, order, outdir):
    """The pieces of one picture: {id: file}, each a cut PNG with a see-through ground, and beside it what the cut found (told). A piece that is not there is missing in the answer. The empty places are no pieces: {}. A twin is laid on its first
    drawing, which must have been cut into the same folder before; both then share one canvas and the first one's file is written anew."""
    import cv2, itertools, numpy as np
    from whatifs import cutout as CUT
    if order["kind"] == "place": return {}
    mark = _print(path); before = {i: told(_file(outdir, i)) for i in order["ids"]}; of = order.get("of"); first = told(_file(outdir, of)) if of else {}; base = first.get("mark")
    if mark and all(t.get("mark") == mark and t.get("base") == base and t.get("alone") == (len(order["ids"]) == 1) and os.path.exists(_file(outdir, i)) for i, t in before.items()): return {i: _file(outdir, i) for i in order["ids"]}
    im = cv2.imread(path)
    if im is None: return {}
    os.makedirs(outdir, exist_ok=True); H, W = im.shape[:2]; ids = order["ids"]; n = len(ids); g, even, right = CUT.ground_of(im, order["ground"]); rgba = CUT.matte(im, order["ground"], g); lab, found = CUT.parts(rgba[:, :, 3], n); rgba[:, :, 3][lab == 0] = 0; size = {k: int(((lab == k) & (rgba[:, :, 3] > 128)).sum()) for k in range(1, found + 1)}
    note = {"raw": os.path.abspath(path), "size": [W, H], "ground": [round(float(v)) for v in g], "even": round(even, 3), "right": right, "found": found, "wanted": n, "mark": mark, "base": base, "alone": n == 1}; out = {}; home = {}; lay = None
    if n == 1:      # whatever is on the picture belongs to it; a second one nearly as large is a fault, said by check
        note["second"] = round(sorted(size.values())[-2] / max(size.values()), 3) if found > 1 else 0.0; lab = np.uint8(lab > 0); who = {ids[0]: 1} if found else {}
        if of and first and found:
            whole = np.zeros_like(rgba); src = cv2.imread(_file(outdir, of), cv2.IMREAD_UNCHANGED); x0, y0, x1, y1 = first["at"]; ox, oy = first["on"]; whole = np.zeros((first["size"][1], first["size"][0], 4), np.float32); whole[y0:y1, x0:x1] = src[oy:oy + y1 - y0, ox:ox + x1 - x0]
            if whole.shape != rgba.shape: rgba = cv2.resize(rgba, (whole.shape[1], whole.shape[0]), interpolation=cv2.INTER_AREA); H, W = whole.shape[:2]
            lay = _shift(whole, rgba); note["moved"] = round(lay[1], 4) if lay else None
            if lay and lay[1] > 0.0012: a = rgba[:, :, 3:] / 255; two = cv2.warpAffine(np.dstack([rgba[:, :, :3] * a, rgba[:, :, 3]]), lay[0], (W, H), flags=cv2.INTER_CUBIC); rgba = np.dstack([two[:, :, :3] / np.maximum(two[:, :, 3:] / 255, 0.02), np.clip(two[:, :, 3], 0, 255)])
            both = (rgba[:, :, 3] > 200) & (whole[:, :, 3] > 200); note["new"] = round(float((np.abs(rgba[:, :, :3] - whole[:, :, :3]).mean(2)[both] > 22).mean()) if both.any() else 1.0, 4); note["alike"] = round(float(both.sum() / max(1, ((rgba[:, :, 3] > 200) | (whole[:, :, 3] > 200)).sum())), 3); lab = np.uint8(rgba[:, :, 3] > 2)
    else:
        big = sorted(size, key=lambda k: -size[k])[:n]; mid = {k: (lambda ys, xs: (float(xs.mean()) / W, float(ys.mean()) / H))(*np.where((lab == k) & (rgba[:, :, 3] > 128))) for k in big}; c = [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for q in order["cells"]]
        best = min(itertools.permutations(range(n), len(big)), key=lambda per: sum((mid[k][0] - c[j][0]) ** 2 * (H > W and n == 4) + (mid[k][1] - c[j][1]) ** 2 for k, j in zip(big, per))) if big else (); who = {ids[j]: k for k, j in zip(big, best)}; home = {ids[j]: bool(q[0] - ASTRAY <= mid[k][0] <= q[2] + ASTRAY and q[1] - ASTRAY <= mid[k][1] <= q[3] + ASTRAY) for k, j in zip(big, best) for q in [order["cells"][j]]}
    for i in ids:
        if i not in who: continue
        on = (lab == who[i]) & (rgba[:, :, 3] > 2); ys, xs = np.where(on)
        if not len(ys): continue
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1; one = rgba[y0:y1, x0:x1].copy(); one[:, :, 3] *= on[y0:y1, x0:x1]; hard = (one[:, :, 3] > 128); e = max(2, W // 400); run = lambda v: float(v.any(axis=0).sum() if v.shape[0] <= e else v.any(axis=1).sum())
        full = np.zeros((H, W), bool); full[y0:y1, x0:x1] = hard; edges = [s for s, v, most in (("top", full[:e], W), ("bottom", full[-e:], W), ("left", full[:, :e], H), ("right", full[:, -e:], H)) if run(v) > 0.012 * most]
        out[i] = _keep(_file(outdir, i), one, {**note, "at": [x0, y0, x1, y1], "on": [0, 0], "own": [0.0, 0.0, 1.0, 1.0], "share": round(float(hard.sum()) / (H * W), 4), "edges": edges, "shine": round(CUT.shine(one, order["ground"]), 5), **({"of": of} if of else {}), **({"home": home[i]} if i in home else {})})
    if of and of not in out and out:
        kin = [f[:-5] for f in sorted(os.listdir(outdir)) if f.endswith(".json") and told(os.path.join(outdir, f[:-5] + ".png")).get("of") == of]; _same_canvas(outdir, of, kin)
    for b in dict.fromkeys((order.get("kin") or {}).values()): _one_scale(outdir, [i for i in [b] + [j for j, o in order["kin"].items() if o == b] if i in out])
    return out


# ------------------------------------------------------------------ what code sees of a cut, for nothing
LEAST = {1: 0.06, 2: 0.02, 3: 0.012, 4: 0.008}      # the least share of the picture for a piece that shares it with so many: under it, it was drawn as a speck
RIVAL = 0.22                    # a second thing on a picture of one, at least so large beside the first: it was drawn twice, or a stranger stands there
SHINE, EVEN = 0.004, 0.80       # so much of the piece still has the ground's color; so little of the edge has it: no flat ground
ASTRAY = 0.06                   # so far outside its own part of the picture (shares) a piece's middle may lie; past it, it is a bit of its neighbour or bears another's name. The nine sheets drawn on 25 Dec 2026: every middle inside its part
LAID = 0.99                     # a twin that could not be laid on its first drawing must cover it so well: measured on five figures, less means that it lies off by a five-hundredth of the picture's height, and jumps
SAME, NEW = 0.62, 0.0015        # a twin that covers less of its first drawing is another picture; one in which less is new says nothing new

def _fault(order, i, kind, say): return {"shot": (order.get("shots") or [0])[0], "piece": i, "kind": kind, "second": 0.0, "say": say}

def check(order, files):
    """[fault] of the pieces of one order: how many there are, whether the picture's edge cut one, its size, its ground, and for a twin whether it is the same figure with something new. files = what cut() gave back. Costs nothing."""
    out = []; n = len(order["ids"]); say = lambda i, kind, t: out.append(_fault(order, i, kind, t))
    if order["kind"] == "place": return out
    for i in order["ids"]:
        t = told(files[i]) if files.get(i) else {}
        if not files.get(i): say(i, "missing", f"{i} is not on the picture: {'draw all ' + str(n) + ', each in its own part, with a wide gap' if n > 1 else 'nothing stands on the flat ground'}"); continue
        if not t: continue
        off = [e for e in t.get("edges", []) if e != order.get("open", {}).get(i)]
        if off: say(i, "cut_off", f"{i} was cut off by the {' and the '.join(off)} edge of the picture: draw it smaller, whole, with a clear gap to that edge")
        if t.get("second", 0) >= RIVAL: say(i, "doubled", f"a second thing stood beside {i}: only ONE thing alone in the picture")
        if t.get("share", 1) < LEAST[min(4, n)]: say(i, "too_small", f"{i} was drawn far too small: it fills its part of the picture")
        if not t.get("right", True) or t.get("even", 1) < EVEN: say(i, "ground_seen", f"the ground was not one flat pure {order['ground']} up to every edge")
        elif t.get("shine", 0) > SHINE: say(i, "ground_seen", f"the {order['ground']} of the ground lay on {i} itself: no {order['ground']} light and no {order['ground']} part on it")
        if t.get("home") is False: say(i, "not_understood", f"{i} was not in its own part of the picture: each thing whole, alone and in its own part, with a wide gap to the next")
        if t.get("of") and "alike" in t:
            if t["alike"] < SAME: say(i, "not_understood", f"{i} was drawn as another picture: the same figure in the same place and the same size, only what is named is new")
            elif "moved" in t and t["moved"] is None and t["alike"] < LAID: say(i, "not_understood", f"{i} could not be laid on its first drawing: the same figure in the same place, of the same size, dot for dot, only what is named is new")
            elif t.get("new", 1) < NEW: say(i, "not_understood", f"nothing was new in {i}: {(order.get('said') or {}).get(i, '')[:120]}")
    if n > 1 and out == [] and files and (t := told(next(iter(files.values())))).get("found", n) > n: say(order["ids"][0], "doubled", f"there were {t['found']} things on the picture, not {n}: exactly {n} and nothing else")
    return out


# ------------------------------------------------------------------ one look at up to eight pieces
A_LOOK = 8
PARTS = ("nose", "mouth", "left_hand", "right_hand", "foot", "face")
OWNER = "does every foot, every hand and every held thing belong to the body it hangs from or stands under? Follow each leg from the hip down to its foot and each arm from the shoulder to its hand; look at two people side by side twice, their feet are easily swapped"
EYE = "You are the last eye on the drawings of an animated film. You are fair: you neither excuse a fault nor invent one. Answer with JSON only."
LOOK = """The picture shows {n} loose drawings on grey, each in its own box with its number. What was ordered:
{said}
For EACH number answer:
"belongs": {owner}? true or false.
"one_body": has each body one head, two arms with one hand each, two legs with one foot each (an animal four legs), as far as it is in the drawing, and is nothing there twice? true or false.
"whole": is nothing missing that was ordered and nothing cut away or eaten out inside it? A body whose lower end was ordered outside the picture ends in a straight cut: that is no fault. true or false.
"shows": would a viewer who sees it for one second see what was ordered: the deed, the eyes, the mouth, what the hands hold? true or false.
"say": for every false one short line: what is wrong and where; else "".
"boxes": where in the WHOLE picture these are, as [top, left, bottom, right] in thousandths of the whole picture's height and width: "nose", "mouth", "left_hand" and "right_hand" (the hand on the LEFT and the hand on the RIGHT side as you see the drawing), "foot" (the lowest foot, or the lowest point it stands on), "face" (from the hairline to the chin). Leave out what is not seen or what a thing does not have.
Answer: {{"pieces": [{{"n": 1, "belongs": true, "one_body": true, "whole": true, "shows": true, "say": "", "boxes": {{"nose": [0, 0, 0, 0]}}}}]}}"""

ASKED = (("belongs", "wrong_owner"), ("one_body", "doubled"), ("whole", "cut_off"), ("shows", "not_understood"))
def _list_of(r, key): v = r.get(key) if isinstance(r, dict) else None; return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else None      # None = that was no answer
def _unseen(what): _aloud(f"NOT LOOKED AT: {what}: the eye was asked twice and gave no answer; only code has checked it")

def _b64(im, q=90):
    import base64, cv2
    return base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()).decode("ascii")

def _spread(paths, w=512, h=900):
    """The pieces on one grey page, four in a row, each with its number: (the page, [where on it each piece's own picture lies: left, top, width, height in dots])."""
    import cv2, numpy as np
    n = len(paths); cols = min(4, n) if n != 4 else 2; rows = -(-n // cols); page = np.full((rows * h, cols * w, 3), 150, np.uint8); at = []
    for k, p in enumerate(paths):
        x, y = k % cols * w, k // cols * h; cv2.rectangle(page, (x, y), (x + w - 1, y + h - 1), (90, 90, 90), 3); cv2.putText(page, str(k + 1), (x + 14, y + 52), cv2.FONT_HERSHEY_SIMPLEX, 1.7, (255, 255, 255), 9); cv2.putText(page, str(k + 1), (x + 14, y + 52), cv2.FONT_HERSHEY_SIMPLEX, 1.7, (0, 0, 0), 4)
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED); ih, iw = im.shape[:2]; z = min((w - 40) / iw, (h - 90) / ih); tw, th = max(2, int(iw * z)), max(2, int(ih * z)); a = im.astype(np.float32); a[:, :, :3] *= a[:, :, 3:] / 255; a = cv2.resize(a, (tw, th), interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_LINEAR)
        ox, oy = x + (w - tw) // 2, y + 70 + (h - 90 - th) // 2; at.append((ox, oy, tw, th)); here = page[oy:oy + th, ox:ox + tw]; here[:] = np.clip(a[:, :, :3] + here * (1 - a[:, :, 3:] / 255), 0, 255)
    return page, at

def _box(b, at, size):
    """A box of the page as [left, top, width, height] in shares of the piece's own picture; None when it is no box or lies outside the piece."""
    try: t, l, b_, r = (float(v) / 1000 for v in b)
    except (TypeError, ValueError): return None
    W, H = size; x, y, w, h = at; l, r, t, b_ = (l * W - x) / w, (r * W - x) / w, (t * H - y) / h, (b_ * H - y) / h; cx, cy = (l + r) / 2, (t + b_) / 2
    if not (r > l and b_ > t and -0.02 <= cx <= 1.02 and -0.02 <= cy <= 1.02 and r - l <= 1.1 and b_ - t <= 1.1): return None
    l, t, r, b_ = max(0, l), max(0, t), min(1, r), min(1, b_); return [round(v, 4) for v in (l, t, r - l, b_ - t)]

def _sense(got):
    """The boxes that can be true: a face holds its nose and mouth, the nose lies above the mouth, a foot under the face. What contradicts the face is left out."""
    f = got.get("face"); mid = lambda k: (got[k][0] + got[k][2] / 2, got[k][1] + got[k][3] / 2)
    if f:
        for k in ("nose", "mouth"):
            if k in got and not (f[0] - 0.05 <= mid(k)[0] <= f[0] + f[2] + 0.05 and f[1] - 0.03 <= mid(k)[1] <= f[1] + f[3] + 0.03): got.pop(k)
        if "foot" in got and mid("foot")[1] < f[1] + f[3]: got.pop("foot")
    if "nose" in got and "mouth" in got and mid("nose")[1] > mid("mouth")[1] + 0.02: got.pop("nose"); got.pop("mouth")
    if "left_hand" in got and "right_hand" in got and mid("left_hand")[0] > mid("right_hand")[0]: got["left_hand"], got["right_hand"] = got["right_hand"], got["left_hand"]
    return got

def look(files, orders, ask):
    """(boxes, [fault]) of up to eight cut pieces from ONE question (more pieces: one question for every eight). files = {piece: its cut file}. A fault counts only when the eye says what it is. An empty answer is no yes:
    what had none is asked about once more, and then it counts as not looked at (no box, no fault) and is said aloud. The eye never holds a film."""
    boxes, faults = {}, []; of = {i: o for o in orders for i in o["ids"] if o["kind"] != "place"}; ids = [i for i in of if files.get(i) and os.path.exists(files[i])]
    def once(some):
        """One question about these; those that had no answer."""
        page, at = _spread([files[i] for i in some]); size = page.shape[1], page.shape[0]; open_ = list(some)
        def said(i):
            o = of[i]; w = _text((o.get("said") or {}).get(i) or i, 420); twin = o.get("of") or (o.get("kin") or {}).get(i); return (f"the same as number {some.index(twin) + 1}, only this is new: " if twin in some else "") + w + (" Its lower end was ordered outside the picture." if i in (o.get("open") or {}) else "")
        r = ask(EYE, LOOK.format(n=len(some), owner=OWNER, said="\n".join(f"{k}: {said(i)}" for k, i in enumerate(some, 1))), [("image/jpeg", _b64(page))])
        for x in _list_of(r, "pieces") or []:
            try: k = int(x["n"]) - 1; i = some[k]
            except (KeyError, TypeError, ValueError, IndexError): continue
            why = _text(x.get("say"), 200); bad = next((kind for key, kind in ASKED if x.get(key) is False), "")
            if k < 0 or i not in open_ or not (bad and why or all(x.get(key) is True for key, _kind in ASKED)): continue      # a no without a word, or a question left out, is no answer
            open_.remove(i); got = _sense({p: b for p in PARTS if (b := _box((x.get("boxes") or {}).get(p) if isinstance(x.get("boxes"), dict) else None, at[k], size))}); boxes[i] = {**got, **{p.replace("_", " "): b for p, b in got.items() if "_" in p}}
            if bad: faults.append(_fault(of[i], i, bad, why))
        return open_
    for a in range(0, len(ids), A_LOOK):
        if (none := once(ids[a:a + A_LOOK])) and (none := once(none)): _unseen(", ".join(none))
    return boxes, faults


# ------------------------------------------------------------------ where each piece stands
WORDS_AT = (0.52, 0.63)         # the rows in which the captions stand (REEL_CAPTION_MARGIN_PCT)
FLOOR = 0.88                    # the line on which they stand when the floor of the place was not found
UNDER = 1.02                    # a body that is cut off at its lower end reaches so far below the picture's edge
FACE = (0.22, 0.02, 0.56, 0.30)      # where a figure's face lies in its own picture when nobody found it

def _wide(path):
    """Width by height of what is solid in a piece's file, and the solid box itself as shares of the file: (ratio, its height in dots, [left, top, width, height])."""
    import cv2, numpy as np
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED); a = im[:, :, 3] > 40; x, y = np.nonzero(a.any(0))[0], np.nonzero(a.any(1))[0]; h, w = a.shape
    if not len(x): return 1.0, h, [0.0, 0.0, 1.0, 1.0]
    return float((x[-1] + 1 - x[0]) / (y[-1] + 1 - y[0])), int(y[-1] + 1 - y[0]), [x[0] / w, y[0] / h, (x[-1] + 1 - x[0]) / w, (y[-1] + 1 - y[0]) / h]

def _flat(path):
    """How much of its width ends on one straight line at the bottom: a body that was cut at the belt nearly all of it, two shoes a third."""
    import cv2, numpy as np
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)[:, :, 3] > 40; y, x = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]; return float(a[max(0, y[-1] - max(1, len(y) // 90)):y[-1] + 1].any(0).sum() / (x[-1] + 1 - x[0])) if len(y) else 0.0

def place(stage, files, boxes, ground_picture, found):
    """The stage with its numbers: whoever stands on the floor has the foot on the floor that is seen, whoever is cut off at the lower end stands at the lower edge, a held thing hangs where the hand is, nothing lies over a face, and faces keep out of the
    captions' rows where there is room. found(picture, what) = a box as shares, or None. The stage that came in stays as it was; what was changed stands in "placed"."""
    import copy
    st = copy.deepcopy(stage); ps = st.get("pieces") or []; notes = []; R = 1920 / 1080; by = {p["id"]: p for p in ps}; real = [p for p in ps if not p.get("letters") and files.get(p["id"])]; size = {p["id"]: _wide(files[p["id"]]) for p in real}; do = st.get("do") or []
    held = lambda p: bool(re.search(r"\b(?:hand|nose|mouth|face|foot)\b", str(p.get("on") or "").replace("_", " "))) and str(p["on"]).split(" ")[0] in by; on = lambda p: str(p.get("on") or "").replace("_", " ")
    def shift(p, dx=0.0, dy=0.0):
        for q in [p] + (p.get("keys") or []):
            if q.get("x") is not None: q["x"] = round(float(q["x"] + dx), 4)
            if q.get("y") is not None: q["y"] = round(float(q["y"] + dy), 4)
    for p in real:      # nobody floats
        for q in [p] + (p.get("keys") or []):
            if q.get("tall") is not None: q["tall"] = max(0.02, q["tall"])
        g = STRETCH * size[p["id"]][1] / 1920 / max(q["tall"] for q in [dict(p, tall=p.get("tall") or 0.25)] + (p.get("keys") or []) if q.get("tall"))
        if g < 1: [q.update(tall=round(float(q["tall"] * g), 4)) for q in [p] + (p.get("keys") or []) if q.get("tall")]; notes.append(f"{p['id']} is shown one step wider, {g:.2f} of its size: it was drawn too small for more")
        p["tall"] = p.get("tall") or (0.55 if _whos(p) else 0.25); p["x"] = 0.5 if p.get("x") is None else p["x"]
        if _whos(p) and on(p) == "floor" and ("bottom" in told(files[p["id"]]).get("edges", []) or _cutoff(p) or _flat(files[p["id"]]) > 0.6): p["on"] = "lower edge"; notes.append(f"{p['id']} has no feet in its picture: it stands at the lower edge")
    stand = [p for p in real if on(p) == "floor"]
    if stand:
        def seen(what):
            try: b = found(ground_picture, what); return (b[1], b[3]) if b and 0.4 < b[3] <= 1.001 and b[3] - b[1] > 0.04 else None
            except Exception: return None
        top, low = seen("the free floor or ground on which somebody could stand") or seen("the ground in the lower part of the picture: floor, carpet, road, grass or sand") or (None, None)
        if top is None: notes.append(f"NOT MEASURED: no floor was found in the place, {', '.join(p['id'] for p in stand)} may float"); _aloud(notes[-1])
        line = min(0.95, max(0.80, top + 0.6 * (low - top))) if top is not None else FLOOR
        for p in stand:
            y = p.get("y"); good = y is not None and (top + 0.12 * (low - top) <= y <= min(0.97, low) if top is not None else 0.70 <= y <= 0.97)
            if not good: notes.append(f"{p['id']} has its foot on the floor at {line:.2f}"); shift(p, 0, line - y) if y is not None else p.update(y=round(float(line), 4))
    for p in real:
        if on(p) == "lower edge":
            if p.get("y") is None: p["y"] = UNDER
            elif p["y"] < UNDER: shift(p, 0, UNDER - p["y"])
        elif on(p) == "air" and p.get("y") is None: p["y"] = 0.35
        elif held(p):
            if p.pop("y", None) is not None: notes.append(f"{p['id']} hangs at {on(p)}")
            p.pop("x", None); p.pop("free", None)
    foot = lambda p: on(p) in ("floor", "lower edge")
    def body(p):      # left, top, right, bottom in the film's picture
        r = size[p["id"]][0]; h = p["tall"]; w = h * R * r; top = p["y"] - h if foot(p) else p["y"] - h / 2; return p["x"] - w / 2, top, p["x"] + w / 2, top + h
    def face(p):
        b = (boxes.get(p["id"]) or {}).get("face"); sx, sy, sw, sh = size[p["id"]][2]; l, t, r, d = body(p); f = [(b[0] - sx) / sw, (b[1] - sy) / sh, b[2] / sw, b[3] / sh] if b else FACE; return l + f[0] * (r - l), t + f[1] * (d - t), l + (f[0] + f[2]) * (r - l), t + (f[1] + f[3]) * (d - t)
    fixed = [p for p in real if p.get("x") is not None and p.get("y") is not None and on(p) in ("floor", "lower edge", "air")]; comes = {d.get("who") for d in do if d.get("do") in ("covers",)}
    for p in fixed:      # inside the picture, and a face above the captions where it can be
        l, t, r, b = body(p)
        if _whos(p) and on(p) == "lower edge":
            f = face(p); up = (b - f[3]) / p["tall"]
            if f[3] > WORDS_AT[0] and f[1] < WORDS_AT[1] and up > 0:
                need = (p["y"] - WORDS_AT[0] + 0.005) / up; most = min(1.12 / (R * size[p["id"]][0]), STRETCH * size[p["id"]][1] / 1920 * p["tall"] / max(p["tall"], _tall(p))); g = min(need, most) / p["tall"]
                if g > 1.01: p["tall"] = round(float(p["tall"] * g), 4); [q.update(tall=round(float(q["tall"] * g), 4)) for q in p.get("keys") or [] if q.get("tall")]; notes.append(f"{p['id']} is {g:.2f} times as large: its face stands above the captions")
        if t < 0.03 and foot(p) and on(p) == "floor": g = (p["y"] - 0.04) / p["tall"]; p["tall"] = round(float(p["tall"] * g), 4); notes.append(f"{p['id']} is lower: its head was outside the picture")
        l, t, r, b = body(p); w = r - l
        if w >= 0.96: dx = 0.5 - p["x"]
        else: dx = max(0, 0.02 - l) - max(0, r - 0.98)
        if abs(dx) > 0.005 and not any(k.get("x") is not None for k in p.get("keys") or []): shift(p, dx); notes.append(f"{p['id']} is moved into the picture")
    for p in fixed:      # nothing over a face that stands behind it, but what is meant to cover it
        if p["id"] in comes: continue
        for q in fixed[:fixed.index(p)]:
            if not _whos(q): continue
            f, b = face(q), body(p); ox, oy = min(f[2], b[2]) - max(f[0], b[0]), min(f[3], b[3]) - max(f[1], b[1])
            if ox <= 0.1 * (f[2] - f[0]) or oy <= 0.1 * (f[3] - f[1]): continue
            half = (b[2] - b[0]) / 2; ways = [(abs(x - p["x"]), x - p["x"], 0.0) for x in (f[2] + half + 0.01, f[0] - half - 0.01) if 0.02 <= x - half and x + half <= 0.98]
            if on(p) == "air": h = b[3] - b[1]; ways += [(abs(y - p["y"]), 0.0, y - p["y"]) for y in (f[3] + h / 2 + 0.01, f[1] - h / 2 - 0.01) if 0.02 <= y - h / 2 and y + h / 2 <= 0.98]
            if ways: _d, dx, dy = min(ways); shift(p, dx, dy); notes.append(f"{p['id']} is moved off the face of {q['id']}")
            elif not _whos(p) and f[3] < b[3]: g = max(0.4, (b[3] - f[3]) / (b[3] - b[1])); p["tall"] = round(float(p["tall"] * g), 4); notes.append(f"{p['id']} is smaller: it stood before the face of {q['id']}")
            else: notes.append(f"{p['id']} still stands before the face of {q['id']}")
    st["placed"] = notes; return st


# ------------------------------------------------------------------ one page of stills
A_PAGE = 4
PAGE = """The page shows {n} shots of one short animated film, one shot a row, three pictures of each: how it begins, its middle, how it ends. What stands in each shot:
{said}
Loose drawings were laid on an empty place. Look at EVERY picture and name only what a viewer would see at once:
"floats": somebody or something that should stand, lie or be held hangs in the air. What flies, falls, leaps or pops there is no fault.
"wrong_owner": {owner}?
"covers_face": something lies over a face that should be seen. A thing named as covering it is no fault.
"out_of_picture": a face or the thing the shot is about is cut away by the picture's edge.
"too_small": the thing the shot is about cannot be made out on a phone.
"missing": something named above is in none of the three pictures.
"doubled": the same figure or thing stands there twice though it is named once.
"ground_seen": a green, blue or pink rim or patch round a drawing.
"not_understood": without a word of explanation nobody could say what happens.
Answer: {{"faults": [{{"shot": 1, "piece": "the name written above", "kind": "one of the words in quotes", "picture": 1, "say": "one line: what and where"}}]}}. No fault: {{"faults": []}}."""
KINDS = ("floats", "wrong_owner", "covers_face", "out_of_picture", "too_small", "missing", "doubled", "ground_seen", "not_understood")

def look_page(stills, stage, ask):
    """[fault] of up to four laid shots from one question (more shots: one for every four). stills = {shot: [(second, picture: a file or its dots), first, middle, last]}, stage = {shot: its stage}. A fault that names no piece of its shot, or says
    nothing, is none; an answer without the list is asked for once more, then said aloud."""
    import cv2, numpy as np
    out = []; ks = sorted(k for k in stills if stills[k])
    for a in range(0, len(ks), A_PAGE):
        some = ks[a:a + A_PAGE]; rows, w, h = [], 360, 640
        for k in some:
            row = [cv2.resize(p if not isinstance(p, str) else cv2.imread(p), (w, h), interpolation=cv2.INTER_AREA)[:, :, :3] for _t, p in list(stills[k])[:3]]; row += [np.full((h, w, 3), 128, np.uint8)] * (3 - len(row)); band = np.full((h, 110, 3), 235, np.uint8); cv2.putText(band, str(k), (12, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 0), 5); rows.append(np.vstack([np.hstack([band, *row]), np.full((8, 110 + 3 * w, 3), 235, np.uint8)]))
        page = np.vstack(rows) if len(rows) < 3 else np.vstack([np.hstack(rows[i:i + 2] + [np.full_like(rows[0], 235)] * (2 - len(rows[i:i + 2]))) for i in range(0, len(rows), 2)])      # three or four shots: two and two side by side, so that none is shrunk to nothing
        line = lambda p, s: f"{p['id']} = {_text(p.get('what') or p.get('letters'), 150)}, on: {p.get('on')}" + "".join(f"; it {d['do']}" for d in s.get("do") or [] if d.get("who") == p["id"])
        look_ = lambda: _list_of(ask(EYE, PAGE.format(n=len(some), owner=OWNER, said="\n".join(f"Shot {k}: " + " | ".join(line(p, stage[k]) for p in stage[k].get("pieces") or []) for k in some)), [("image/jpeg", _b64(page))]), "faults"); r = look_()
        if r is None and (r := look_()) is None: _unseen(f"the laid shots {', '.join(map(str, some))}")
        for f in r or []:
            try: k = int(f["shot"]); t = float(list(stills[k])[max(0, min(2, int(f.get("picture") or 1) - 1))][0])
            except (KeyError, TypeError, ValueError, IndexError): continue
            say, name = _text(f.get("say"), 200), str(f.get("piece") or "").upper(); ids = [p["id"] for p in stage[k].get("pieces") or []] + [x["id"] for x in stage[k].get("twins") or []] if k in some else []; i = next((i for i in sorted(ids, key=len, reverse=True) if re.search(rf"(?<![A-Z0-9_]){re.escape(i.upper())}(?![A-Z0-9_])", name)), "")
            if k in some and f.get("kind") in KINDS and say and (i or f["kind"] == "not_understood") and not any((o["shot"], o["piece"], o["kind"]) == (k, i, f["kind"]) for o in out): out.append({"shot": k, "piece": i, "kind": f["kind"], "second": round(t, 2), "say": say})
    return out
