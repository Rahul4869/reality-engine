"""THE STORY ROAD, its people, pictures and clips: every person a real clip, every picture and clip asked for hands, ears, arms and faces, made again or held. See docs/CURRENT/SYSTEM.md."""
# Called by shorts2.make for a story only. THE MAKERS, in this order: the free machines (freemotion.Film: Ming-Image draws the sheets of new people and the shots without a person, Qwen-Image-Edit the
# shots with people from their sheets, Cosmos3 every clip), then the stand-ins (Google's picture maker, HeyGen's clip) for what the machines did not bring home whole. A shot has two tries with each of them; one or
# two whose fault stays go on from the shot before them (SPARED), more hold the film. The code moves only a picture without a person: a little camera and light, nobody is ever bent, painted on or pasted.
from __future__ import annotations
import base64, hashlib, io, json, math, os, re, shutil, threading, zlib
from concurrent.futures import ThreadPoolExecutor
from whatifs.core import DISK_FULL, S, cost, cost_mark, disk_full, iso, log, scrub
from whatifs import storycover as COVER, storyshort as ST
from whatifs import stagefilm as SF, storyready as READY
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

W, H = 768, 1360                # a picture with people, as the edit model makes it (the hand-made film's size)
SW, SH = 1152, 2048             # a sheet, and a picture without a person
CW, CH = 720, 1280              # a clip
CLIP_MOST_S = 125 / 24          # the longest clip that was ever measured on the machine; a longer shot plays it a little slower
ROUNDS = 2                      # tries with one maker: a make, and one more when a fault is found
SPARED = 2                      # A MEND for a film that is paid already, never a way to make one: so many shots, never two in a row, may stay without a whole picture or clip of their own. No picture: the last frame of the clip before, closer, moved by code - never for the last shot or a hero shot. No clip: their own picture, moved by code
MARK = "story_look"             # Cost_Log: the looks at a story's pictures and clips
STYLE = ("Warm stylised cartoon 3D look of our own, vertical 9:16. Rounded faces, big expressive eyes, thick clear eyebrows, slightly large heads and hands, matte skin, chunky soft hair and fur. One clear action, "
         "the people large and central. Simple softly blurred background, few props, 35 mm lens. Nothing in the picture is written: no text, no letters.")
WIDE = {"Simple softly blurred background, few props, 35 mm lens.": "The far background is clear to the horizon, few props."}      # a great or a strange story shows its world; a blurred background made it small (24 Dec 2026). It speaks of what is far alone: the nearest of three depths is soft (storyready)
NOBODY = " Nobody else is in the picture."
THING = ("Warm stylised cartoon 3D look of our own, vertical 9:16, soft rounded shapes, matte surfaces. ONE thing, very large, near the camera, in the middle third of the picture; behind it the whole place, simple and clear, few things in it."
         + NOBODY + " Nothing in it is written: no text, no letters.")      # the pictures made by hand on 23 Dec 2026: a thing small before a blurred place loses both
MOVES = re.compile(r"\b(?:push|pull|tilt|pan|track|follow|mov|glid|ris|sink|orbit|dolly|zoom|drift|circl)\w*\b", re.I)      # a camera's words that say how it moves
FRAMED = re.compile(r"\b(?:close|near|wide|low|high|above|below|front|side|behind|whole|half)\b", re.I)      # a camera's words that say how a picture is framed; the others only say how it moves
UNWRITTEN = re.compile(r"Nothing in (?:the picture|it) is written: no text, no letters\.")      # ... but for a word that stands on a thing in the cover's picture (storycover.word)
LIGHT = {"PLAYFUL": "Honey-coloured light, bright clear colours, one warm and one cool colour.", "EPIC": "Huge sky, gold light against deep teal, wind in hair and cloth.",
         "TENDER": "Blue dusk against one warm lamp, soft edges, floating dust in the light.", "MYSTERY": "Violet and deep blue evening, never black, one strange coloured light, long soft shadows."}
FIRST_LIGHT = {"TENDER": "Golden late sun, bright and clear, one warm lamp, soft edges.", "MYSTERY": "Bright clear evening, violet and gold, one strange coloured light, the whole figure well lit."}      # a phone shows a dark first picture as a black tile: picture 1 is bright in every mood (24 Dec 2026)
SHEET = ("Character reference picture, one single figure, whole body from head to shoes, standing, seen from the front, large in the picture. {words} Arms a little away from the body, both open hands visible. " + STYLE.split(" One clear")[0]
         + " Plain cream studio background, nothing else in the picture, no text.")
STYLE_A = STYLE.replace("slightly large heads and hands", "slightly large heads").replace("the people large", "the animal large")      # an animal has no hands: no word of them goes out for one, else the maker draws them
SHEET_A = ("Character reference picture, one single animal, whole body from nose to tail, standing on its four legs, seen from the front, large in the picture. {words} " + STYLE_A.split(" One clear")[0]
           + " Plain cream studio background, nothing else in the picture, no text.")
NOT_THIS = ("photograph, realistic skin, pores, flat 2D drawing, horror, blood, extra person, the same person twice, third hand, third arm, extra ear, extra leg, extra fingers, fused fingers, deformed hands, melted face, "
            "text, letters, logo, watermark, blurry, low quality")
STILL_CAMERA, WHOLE = "The camera stays still.", "everybody keeps two arms and two hands and each hand stays where it is unless it is told to move"
CLIP_ALWAYS = (f"Character animation of a modern animated feature film, movement from the very first frame. {STILL_CAMERA} One continuous shot, no cut; faces, hair, clothes, hands and the place stay exactly the same, "
               f"{WHOLE}; nobody and nothing comes in from the edges.")
ENTERS = re.compile(r"\b(?:enter|arriv|appear|join)\w*|\b(?:com|walk|run|step|fl(?:y|i)|burst|storm|rush|jump|roll|slid|crash|swing|climb|fall|lean|reach|press|pour)\w* (?:in|into|through|down)\b(?! the air)|\bhands? (?:com|reach)\w* up\b|\bshadows? (?:fall|slid|creep|glid|grow)\w* (?:over|across|on)\b", re.I)      # somebody or something comes in, and the clip is not told that nothing may
CLIP_ANIMAL = CLIP_ALWAYS.replace("faces, hair, clothes, hands and the place", "face, fur and the place").replace(WHOLE, "the animal keeps its four legs, its ears and its tail")
THING_ALWAYS = "A shot of a modern animated feature film, movement from the very first frame. One continuous shot, no cut, nobody comes in, nothing is written."
CLIP_SAYS = ((re.compile(r"\b(?:his|her|their|the|a|own)?\s*heart ?beats?\b", re.I), "a jolt in the chest"),      # words that made a clip draw what nobody asked for (seen on the machine, 23 Dec 2026): white lines and hearts on the chest,
             (re.compile(r"\bflickers?\b", re.I), "glows"), (re.compile(r"\bflicker(?:ing|ed)\b", re.I), "glowing"), (re.compile(r"\bstrikes\b", re.I), "touches"), (re.compile(r"\bstriking\b", re.I), "touching"),      # ... a shoe on fire, an explosion
             (re.compile(r"\bbrakes (?:hard|bite)\b", re.I), "slows down"))                                                                      # ... smoke
# WHAT STAYS ON ITS SIDE and what goes on to the end (25 Dec 2026: in a leap a clip maker put the one orange sock on the other foot and the cup in the other hand; told what stays, it did not). Left and right are never named: the picture may show them the other way
WORN = re.compile(r"(?<!\bno )\b(sock|shoe|boot|slipper|sandal|glove|mitten|watch|bracelet)\b", re.I); ON_HAND = ("glove", "mitten", "watch", "bracelet")
ONE_SIDE = re.compile(r"\b(?:left|right|one|other) (?:foot|ankle|leg|hand|wrist|arm)\b", re.I)
HOLDS = re.compile(r"\bin (?:his|her|the|one|its|their)(?: (?:left|right|other|own|open|raised))? (?:hand|fist)\b|\b(?:holds?|holding|carr(?:ies|y|ying)) (?:up |out )?(?:an?|the|his|her|their) (?!breath|head|face|eyes|balance|nose|own |two |hands?\b)", re.I)
LETS_GO = re.compile(r"\b(?:pass|giv|throw|toss|drop|let(?:s|ting)? go|los|put|lay|set(?:s|ting)? (?:\w+ ){0,3}down|catch|tak(?!\w* (?:one|an?|two|three|small|careful|quick) )|grab|swap|chang\w* hands|fl(?:y|ies|ew)|slip|both hands|two hands|(?:left|right|other|empty) hand|hands? (?:it|him|her|them|over|the)\b)\w*", re.I)
UNDRESSED = re.compile(r"\bbare(?:foot| foot| feet)\b|\b(?:tak|pull|kick|slip|fall|put|los|swap|chang|fl(?:y|ies)|hold|keep|carr|hid)\w*\b[^.;,]{0,30}\b(?:sock|shoe|boot|slipper|sandal|glove|mitten|watch|bracelet)s?\b|\b(?:sock|shoe|boot|slipper|sandal|glove|mitten|watch|bracelet)s?\b[^.;,]{0,20}\b(?:off|fl(?:y|ies))\b", re.I)
TURNS = re.compile(r"\b(?:turn|spin|spun|whirl|twirl|swirl|danc|roll|tumbl|somersault|circl)\w*|\bround\b|\baway\b|\bbehind (?:him|her|them)self|\bback(?:s)? (?:to|towards?) us\b|\b(?:look|glanc)\w* (?:back|over (?:his|her|their) shoulder)\b|\b(?:walk|run|go|leav|storm)\w* (?:out|off)\b", re.I)
ON_PURPOSE = re.compile(r"\b(?:fr[eo]z\w*|freez\w*|motionless|statues?|turned to (?:stone|ice)|nothing moves|nobody moves|(?:holds?|holding|held)(?: \w+)? still|(?:still|quite|stands?|hangs?) stiff|(?:stopped|stops|holds?|holding) (?:his |her |their )?breath\w*|asleep|sleep\w*|unconscious|(?:eyes|eyelids) (?:are )?(?:closed|shut)|(?:closed|shut) eyes)\b", re.I)      # held still by the scene's own words, or eyes that must not blink
MOVING = re.compile(r"\b(?:run|walk|fall|fly|flies|jump|swing|spin|shak|trembl|twitch|laugh|cr(?:y|ies)|wav|danc|nod|chew|sway|rock|hop|climb|pour|blink|breath|march|hurr|rush|slid|glid|float|sing|talk|speak|wiggl|shiver|chas|sink|ris|drift|kick|wag|turn(?=s|ing))(?:e?s|ing|e)?\b", re.I)      # ... what goes on by itself at a scene's end
GOES_ON = "To the end {} breathes, blinks, looks."
BEGINS, DONE_BY = "Character animation of a modern animated feature film, ", 42      # where CLIP_ALWAYS begins; the room that is left for the bought maker's own sentence (StandIn.clips)
SHORTER = ((BEGINS + "movement from the very first frame.", "Animated feature film, movement from the first frame."), ("One continuous shot, no cut; faces, hair, clothes, hands and the place stay exactly the same", "One shot, no cut; faces, hair, clothes and the place stay the same"),
           (" and each hand stays where it is unless it is told to move", ""), ("nobody and nothing comes in from the edges", "nothing comes in"), ("The camera stays still. One shot, no cut; ", "Still camera, no cut; "),
           ("everybody keeps two arms", "all keep two arms"))      # what every clip hears, said shorter, only as far as the order would grow too long for its maker
TILE_W, A_SECOND = 512, 4       # a clip is looked at in this many moments a second, six on one picture: a hand that comes in for a moment is not between two looks

class Held(RuntimeError): pass
class Spoilt(Held): """A picture or clip kept its fault: that lies in this one story, and the next story is not stopped by it (shorts2.story_no)."""


# ------------------------------------------------------------------ the people: one sheet each
def _data(name): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", name)

def _close(im):
    """The upper half of a whole figure, waist to hair: the face large enough to be kept."""
    w, h = im.size; return im.crop((round(w * 0.11), round(h * 0.02), round(w * 0.89), round(h * 0.62)))

def _own_sheet(f): return next((c for c in ST.cast() if c["id"] == f["id"]), {})      # what is kept of this figure for all films, {} = a new one
def animals(st, figs): return [f["id"] for i in figs for f in st["figures"] if f["id"] == i and (f.get("animal") or _own_sheet(f).get("animal"))]
def sheet_words(f): return (SHEET_A if f.get("animal") else SHEET).format(words=f["words"])

def joined(figs, sheets, out, whole=()):
    """ONE picture of everybody in a shot, side by side as the words name them: the model reads one reference in half the time of two. One person alone stands there twice, near and whole. whole: who is shown whole beside
    others too (an animal: its upper half has no legs)."""
    from PIL import Image
    ims = []
    for f in figs:
        with Image.open(sheets[f]) as im: im = im.convert("RGB"); ims += [im] if f in whole and len(figs) > 1 else [_close(im)] + ([im] if len(figs) == 1 else [])
    ims = [im.resize((round(im.width * 1100 / im.height), 1100), Image.LANCZOS) for im in ims]
    page = Image.new("RGB", (sum(im.width for im in ims), 1100)); x = 0
    for im in ims: page.paste(im, (x, 0)); x += im.width
    page.save(out, "JPEG", quality=95); return out


# ------------------------------------------------------------------ the words
def _who(st, figs): return [f["who"].split(",")[0].strip() for i in figs for f in st["figures"] if f["id"] == i]
def _and(names): return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
def _stop(t): t = str(t or "").strip(); return t if not t or t[-1] in ".!?" else t + "."

def _mood(st, k):
    from whatifs import storysound as SS
    n = 0
    for b, beat in enumerate(st["beats"], 1):
        n += len(beat["shots"])
        if k <= n: return SS.mood_at(st, b)
    return st["mood"]["main"]

def _present(text, st, figs):
    """The words without the parts that name somebody who is not in the picture: the clip model puts such a person into it."""
    away = [re.compile(rf"\b{re.escape(w)}\b", re.I) for w in _who(st, [f["id"] for f in st["figures"] if f["id"] not in figs])]
    text = str(text or "")
    for rx in away: text = re.sub(rx.pattern + r"'s (?:own )?(?=(?:\w+ )?voice\b)", "a ", text, flags=re.I)      # "with the young man's light voice" names nobody who has to be seen: the deed that stands with it is not dropped
    parts = [p for p in re.split(r"(?<=[,;:.!?])\s+", text) if not any(rx.search(p) for rx in away)]
    return " ".join(parts).rstrip(" ,;:")

def light(st, k):
    """The light of picture k: its mood's, and the first one's bright in every mood."""
    m = _mood(st, k); return (FIRST_LIGHT.get(m) if k == 1 else None) or LIGHT[m]

def _look(words, mood):
    """The look for this mood: the great and the strange ones wide and sharp, the others near with a soft background."""
    for near, wide in WIDE.items(): words = words.replace(near, wide) if mood in ("EPIC", "MYSTERY") else words
    return words

def picture_words(st, k, short=False):
    """The words of shot k's picture. short = for the bought maker: the same words, the scene first, inside the length of its request."""
    if on := SF.place_words(st, k): return on      # the empty place its loose pieces are laid on
    x = ST.shots(st)[k - 1]; figs = x["figures"]; place = next(p["words"] for p in st["places"] if p["id"] == x["place"]); who = _who(st, figs); beasts = animals(st, figs)
    ref = "" if not figs else (f"The reference picture shows one {'animal' if beasts else 'person'} twice, near and whole: {who[0]}." if len(figs) == 1 else f"The reference picture shows, from left to right: {_and(who)}.")
    if ST.like(st, k): ref = " ".join(t for t in (ref, f"The {'second ' if figs else ''}reference picture is an earlier picture of this film: whatever stands in both looks exactly the same here, the same size, shape and colours; only what these words change is new.") if t)
    once = lambda ids, body: f"{_and(_who(st, ids))[0].upper()}{_and(_who(st, ids))[1:]}, {'' if len(ids) == 1 else 'each '}ONE time in the new picture, exactly as in the reference picture: {body}." if ids else ""
    same = " ".join(t for t in (once([f for f in figs if f not in beasts], f"same face, same hair, two arms, two hands, but in other clothes than there: {x['wears'].rstrip('.')}" if x.get("wears") else "same face, same hair, same clothes, two arms, two hands"), once(beasts, "an animal, same face, same fur, four legs")) if t)
    things = [c["prop"] for c in (_own_sheet(f) for f in st["figures"] if f["id"] in figs) if c.get("prop") and not re.search(rf"\b{re.escape(c['prop'])}", " ".join(y[w] for y in ST.shots(st) for w in ("start", "end", "act")), re.I)]      # it stands on somebody's sheet, and this story has none
    if things: same += f" No {' and no '.join(things)} in this picture."
    if figs and x.get("part"): same = f"Only {x['part']} of {_and(who)} is seen, exactly as in the reference picture: same skin, same clothes; all the rest is outside the picture."
    if x.get("bubble"): same = " ".join(t for t in (same.replace("ONE time in the new picture", "ONE time beside the bubble"), _stop(x["bubble"]) if x["bubble"].startswith("TWO ") else f"Inside ONE large thought bubble: {_stop(x['bubble'])}") if t)
    if x.get("crowd"): same = " ".join(t for t in (same, f"Far behind, small: {_stop(x['crowd'])}") if t)
    never = f"Never in this picture: {st['never']}." if st.get("never") else ""; frame = x["camera"].split(",")[0]; style = _look(STYLE_A if len(beasts) == len(figs) else STYLE, _mood(st, k)) if figs and not x.get("part") else THING.replace(NOBODY, "") if x.get("crowd") else THING
    if on := COVER.word(st, k): style = UNWRITTEN.sub(f"One thing alone is written in it: {on}, spelled exactly so, in large thick clear letters, painted on the thing it belongs to and lit with it. No other letters.", style)
    if short:
        from whatifs import looks as LK, samplekinds as SK
        return LK._cut(LK.plain(" ".join(t for t in (_stop(x["start"]), ref, same, never, f"The place: {place}.", f"Seen: {frame}." if FRAMED.search(frame) else "", style, light(st, k)) if t)), SK.text_most("pic_google"))
    return " ".join(t for t in (ref, "Draw a new picture." if ref else "", _stop(x["start"]), same, f"The place: {place}.", f"Seen: {frame}." if FRAMED.search(frame) else "", style, light(st, k), never) if t)

def clip_words(st, k):
    """The words of shot k's clip: the cause and what the body does, how it ends, and what stays the same. Nobody who is not in the picture is named."""
    x = ST.shots(st)[k - 1]; act = _present(x["act"], st, x["figures"]); end = _present(x["end"], st, x["figures"])
    moves = ", ".join(p for p in re.split(r"\s*[,;]\s*", x["camera"]) if MOVES.search(p)) if x["hero"] or not x["figures"] else ""; cam = f"The camera: {_stop(moves)}" if moves else ""
    beasts = animals(st, x["figures"]); body = CLIP_ANIMAL if beasts and len(beasts) == len(x["figures"]) else CLIP_ALWAYS.replace(WHOLE, WHOLE.replace("everybody", "every person") + "; the animal keeps its four legs") if beasts else CLIP_ALWAYS
    always = body.replace(STILL_CAMERA, cam or STILL_CAMERA) if x["figures"] else " ".join(t for t in (cam, THING_ALWAYS) if t)
    if ENTERS.search(act + " " + end): always = always.replace("; nobody and nothing comes in from the edges", "").replace(", nobody comes in", "")
    if x.get("part"): always = always.replace(WHOLE, f"only {x['part']} is seen, all through the shot")
    if x.get("crowd"): always += f" Far behind, small: {_stop(x['crowd'])}"
    w = " ".join(t for t in (_stop(act[:1].upper() + act[1:]), f"At the end: {_stop(end)}" if end else "", always) if t)
    for rx, say in CLIP_SAYS: w = rx.sub(say, w)
    return w

def _worn_on_one_side(f):
    """What a figure wears on one foot or one hand alone, by its "sign" or else by its own words: ["sock", "shoe"]."""
    return list(dict.fromkeys(m.lower() for part in re.split(r"[;.]", f.get("sign") or f["words"]) if ONE_SIDE.search(part) for m in WORN.findall(part)))

def stays(st, k):
    """What stays on its side in shot k's clip: nobody turns round, the one sock on its foot, a held thing in its hand; each only where it is in the picture and the scene does not want it otherwise. "" = nothing to say."""
    x = ST.shots(st)[k - 1]; does = f"{x['act']} {x['end']}"; seen = " ".join(str(x.get(w) or "") for w in ("start", "act", "end", "camera", "part")); say = []
    if not x["figures"]: return ""
    if not x.get("part") and not TURNS.search(does): say.append("nobody turns round")
    worn = [] if x.get("wears") or UNDRESSED.search(f"{x['start']} {does}") else list(dict.fromkeys(w for f in st["figures"] if f["id"] in x["figures"] for w in _worn_on_one_side(f) if re.search(rf"\b(?:{w}s?|whole)\b", seen, re.I)))
    for limb, some in (("foot", [w for w in worn if w not in ON_HAND]), ("hand", [w for w in worn if w in ON_HAND])):
        if some: say.append(f"the {some[0]} stays on the same {limb}" if len(some) == 1 else f"{_and(some)} each stay on the same {limb}")
    if HOLDS.search(x["start"]) and not LETS_GO.search(does): say.append("each hand keeps what it holds")
    t = "; ".join(say); return _stop(t[:1].upper() + t[1:])

def goes_on(st, k):
    """What the figures of shot k go on doing until its clip ends, where the scene's end names no movement and does not hold them still on purpose; "" = nothing to say."""
    x = ST.shots(st)[k - 1]; return "" if not x["figures"] or x.get("part") or MOVING.search(x["end"]) or ON_PURPOSE.search(f"{x['start']} {x['act']} {x['end']}") else GOES_ON.format(who[0] if len(who := _who(st, x["figures"])) == 1 else "everybody")

def picture_order(st, k, count, short=True, seen=None):
    """What goes out for shot k's picture before the first-try book adds its sentences (_made): the scene's words, and what every order hears on top (storyready.with_), which leaves room for that book: a lesson of earlier films comes before our own last sentences."""
    from whatifs import samplekinds as SK, storytries as TRY
    return READY.with_(picture_words(st, k, short=short), seen or st, k, SK.text_most("pic_google") - TRY.room("picture", count), count.get("old", False))

def follow(st, k):
    """The numbers of the shots that go on with shot k's own clip ("on"), in their order: the one clip that is bought has to show their deeds too (ST.used counts their seconds)."""
    ln = ST.shots(st); return [j for j in range(k + 1, len(ln) + 1) if ln[j - 1].get("take") == "on" and ST.owner(st, j) == k]

def _as_one(st, k, deeds, end):
    """The story with all the deeds of shot k's clip in shot k itself, in their order, and the last one's end as its end: what is said from a shot's words is then said from all of them."""
    ln = ST.shots(st); x = ln[k - 1]; figs = list(dict.fromkeys(i for j in (k, *follow(st, k)) for i in ln[j - 1]["figures"])); one = dict(x, figures=figs, act=" Then: ".join(_stop(d[:1].upper() + d[1:]) for d in deeds), end=end)
    return dict(st, beats=[dict(b, shots=[one if y is x else y for y in b["shots"]]) for b in st["beats"]])

WHY = re.compile(r"(^|[;.] (?:then )?)[^;.]*?, so ")      # a reason inside its own part of the sentence: what is seen before a ";" is never taken with the reason after it (25 Dec 2026: VOICES lost the hand that flies to the mouth)

WHOSE = re.compile(r"(?:his|her|he|she|they|their)\b", re.I)      # what then stays begins with "his" or "she": without the reason nobody hears who that is, so such a reason goes last

def _less(deeds):
    """The deeds one step shorter: first the reason goes ("the bus skids, so it runs into the rail": what is seen stays), then the longest one's last part, never a word in the middle and never a whole deed; [] = nothing more can go."""
    all_ = [i for i, d in enumerate(deeds) if WHY.search(d)]; why = next((i for i in all_ if not WHOSE.match(deeds[i][WHY.search(deeds[i]).end():])), all_[0] if all_ else None)
    if why is not None: return [WHY.sub(r"\1", d, count=1) if i == why else d for i, d in enumerate(deeds)]
    long = max((i for i, d in enumerate(deeds) if re.search(r"[,;] ", d)), key=lambda i: len(deeds[i]), default=None)
    return [] if long is None else [re.split(r"[,;] (?!.*[,;] )", d)[0] if i == long else d for i, d in enumerate(deeds)]

LEFT = re.compile(r"\b(?:out of|leaves|left) (?:the picture|sight)\b|\bis (?:gone|empty)\b", re.I)      # somebody is no longer there at the clip's end, and nobody is told to breathe to the end

def clip_order(st, k):
    """What goes out for shot k's clip: its words (clip_words), and before what every clip hears what stays on its side and what goes on. Never longer than its maker takes: what every clip hears is said shorter first, then a sentence is left out.
    The shots that go on with this clip (follow) are in the order too, deed after deed, with the last one's end alone (25 Dec 2026: the maker was told the first deed only, and the son who rises to his father was never ordered); for them everything else gives way.
    A paid clip is known by clip_words alone (_note_paid, paid): these sentences never make one be bought again."""
    from whatifs import samplekinds as SK
    from whatifs import filmmodels as FMD
    most = SK.text_most(FMD.clip_maker()) - DONE_BY; after = follow(st, k); own, ln = st, ST.shots(st)
    if after: end = ln[after[-1] - 1]["end"]; deeds = [ln[j - 1]["act"] for j in (k, *after)]; st = _as_one(own, k, deeds, end)
    w = clip_words(st, k); side, on = stays(st, k), "" if after and LEFT.search(f"{ST.shots(st)[k - 1]['act']} {end}") else goes_on(st, k)
    for more in dict.fromkeys((" ".join(t for t in (side, on) if t), side, on)):
        t = w.replace(BEGINS, f"{more} {BEGINS}", 1) if more else w
        for long, short in SHORTER: t = t if len(t) <= most else t.replace(long, short)
        if more and len(t) <= most: return t
    while after:
        for long, short in SHORTER: w = w if len(w) <= most else w.replace(long, short)
        if len(w) <= most or not (less := _less(deeds)): break
        deeds = less; w = clip_words(_as_one(own, k, deeds, end), k)
    return w


# ------------------------------------------------------------------ the look at every picture and every clip
HARD = ("hand", "finger", "arm", "leg", "ear", "face", "double", "extra_person", "missing_person", "not_the_same", "known_figure", "unseen")      # a film with one of these is never posted
SOFT = ("sign", "swapped", "scene", "text", "melted", "still")                                                                                            # made again once, then kept
CAMERA = "frame"                                                                                                                               # the scene is right, only the camera stands otherwise: said, and nothing is made again
NO_FAULT = {"part": ("missing_person",), "crowd": ("extra_person",), "bubble": ("double", "extra_person")}      # what is no fault in such a shot: it is not asked, and not counted when it is said all the same
ASIDE = {"part": "Of a person only this is seen, and that is right: {}. Whatever else of the body is missing lies outside the picture.", "crowd": "Small people far behind are a crowd and right: {}. Their number, hands and faces are not looked at.",
         "bubble": "Inside the thought bubble is a thought: {}. Who is seen in it is no second person.", "wears": "The clothes are others than on the sheet, and that is right: {}. Only the face and the hair are held against the sheet."}
LOOK = """You look for faults in one {what} of an animated story before it goes into a film. {shows}
Do not judge by the first impression: go through {count}
In it must be seen: {who}. The scene: "{scene}"
{aside}Answer ONLY with this JSON: {{"count": "one line: {counted}", "faults": [{{"kind": "one of {kinds}", "what": "where and what, short"{moment}}}], "appeal": <0 to 10: would one look at it without the story: a readable face in good light, depth, clean shapes>, "draw": "what to draw instead, in positive words, one short sentence, or empty"{deed}}}
The kinds: {limbs} = one too many, one missing that should be seen, or a broken one. double = the same person twice. extra_person = somebody in front whom the scene does not name. missing_person = somebody named above is not there. not_the_same = a person does not look like in the sheet: face, hair, and skin, clothes and shoes of every person seen, also in part, as on the sheet. known_figure = somebody looks like a known character of a film, a comic or a game{never}. scene = it shows something else than the scene. frame = the scene is right and only the camera stands nearer, higher or more to a side than the words say, or somebody is cut otherwise.{sign} text = letters or nonsense writing. melted = an object runs into another. still = nothing moves. An empty list when nothing is wrong: be fair, never invent a fault."""

SIGN = "THE SIGN of this film: {}: {}. Look for it by name. Where that part is in the picture it must be exactly so; where it is hidden or outside the picture nothing is wrong."
SWAPPED = ("swapped = something worn on one foot or one hand alone (one sock, one shoe, a watch), or a thing held in one hand, is on the other foot or in the other hand than in the first moment, and no moment shows it change over. "
           "No fault: a thing that passes openly from hand to hand; somebody who has turned round, whose left and right then stand the other way in the picture.")      # clips alone
SURE = """{shows} Somebody who looked at it says: "{fault}". What the scene wants: "{scene}"
{aside}Go to that very place. Is it really broken, and would somebody see it at normal speed on a phone? Or is it what the scene wants, or simply right: a part hidden behind a thing or outside the picture, the leg of somebody else or of a chair, eyes that look down or close, a light on glasses, a simple cartoon hand? Answer ONLY with this JSON:
{{"broken": true or false, "seen": true or false, "wanted": true or false, "why": "what is really there, short"}}"""

COUNT = ("every person in front one by one and COUNT the hands, arms, legs, ears and the fingers you can see. An animated look is right: large heads, large eyes and simple rounded hands with four or five fingers are no fault, and neither is a hand that is hidden.",
         "each person in front with the hands, arms and ears you counted", "hand, finger, arm, leg, ear, face")
COUNT_A = ("every animal in front one by one and COUNT its legs, ears and tails. An animated look is right: a large head and large eyes are no fault, and neither is a leg that is hidden.", "each animal in front with the legs and ears you counted", "leg, ear, face")

def _b64(im, w=768):
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)))
    b = io.BytesIO(); im.convert("RGB").save(b, "JPEG", quality=90); return "image/jpeg", base64.b64encode(b.getvalue()).decode()

def frames(path, n=None):
    """n pictures of a clip (else A_SECOND a second), evenly from its first frame to its last."""
    import cv2
    from PIL import Image
    cap = cv2.VideoCapture(path); many = 0
    while cap.grab(): many += 1      # counted first, then only the wanted ones are kept: a clip held whole is up to a gigabyte, and six are looked at at once (24 Dec 2026)
    n = n or max(5, round(A_SECOND * many / (cap.get(cv2.CAP_PROP_FPS) or 24))); cap.release()
    if many < n: return []
    at = [round(i * (many - 1) / (n - 1)) for i in range(n)]; cap = cv2.VideoCapture(path); got = {}
    for i in range(many):
        if not cap.grab(): break
        if i in at: ok, f = cap.retrieve(); got.update({i: Image.fromarray(f[:, :, ::-1])} if ok else {})
    cap.release(); return [got[i] for i in at] if all(i in got for i in at) else []

def side_by_side(ims):
    """A clip's moments as few pictures: three in a row, two rows each, in their order."""
    from PIL import Image
    h = round(TILE_W * ims[0].height / ims[0].width); out = []
    for i in range(0, len(ims), 6):
        some = ims[i:i + 6]; sheet = Image.new("RGB", (3 * TILE_W, h * ((len(some) + 2) // 3)), (128, 128, 128)); out.append(sheet)
        for j, im in enumerate(some): sheet.paste(im.resize((TILE_W, h)), (TILE_W * (j % 3), h * (j // 3)))
    return out

def _sign(st, k):
    """What of the people of shot k has to be the same all through the film (a figure's "sign"), as the look is asked for it; "" = nothing."""
    x = ST.shots(st)[k - 1]; return "" if x.get("wears") else " ".join(SIGN.format(f["who"], _stop(f["sign"])[:-1]) for f in st["figures"] if f.get("sign") and f["id"] in x["figures"])

GOES_WITH = ("The clip does not stop at the end of that scene. After it the same clip shows, in this order and wanted just as much: {} "
             "Whoever leaves the picture by these words is rightly missing from then on, and whatever comes in by them is rightly there. What the clip has to show begins with the scene and is done with the last of these.")      # the shots that go on with it (follow), for both looks

def _goes_with(st, k):
    """What a look at shot k's clip is told of the shots that go on with it, a line of its own; "" = none does."""
    ln = ST.shots(st); return GOES_WITH.format(" Then: ".join(f"{_stop(ln[j - 1]['act'])} {_stop(ln[j - 1]['end'])}" for j in after)).replace('"', "'") + "\n" if (after := follow(st, k)) else ""

def _sure(fault, moment, ims, send, sheet, st, k, ep):
    """(does this grave fault stand, what the second look says). It sees the named moment large, the one before and the one after it (all of them when none was named, or when a side is held against the first moment), and knows what the scene wants. Only a plain no takes the first look back."""
    from whatifs.models import ask_vision
    x = ST.shots(st)[k - 1]; near = ims[max(0, moment - 2):moment + 1] if 1 <= moment <= len(ims) and fault[0] != "swapped" else []; clip = len(ims) > 1; pics = [_b64(im, 1080) for im in near] if near else send
    shows = "You see one picture of an animated story, large." if not clip else f"You see {len(near)} moments of a clip of an animated story, large, a quarter of a second apart." if near else "You see the moments of a clip of an animated story in their order."
    if near and sheet: pics.append(sheet); shows += " The last picture is the sheet of how its people look."
    ask = SURE.format(shows=shows, fault=f"{fault[0]}: {fault[1]}".replace('"', "'"), scene=" ".join(_stop(x[w]) for w in ("start", "act", "end")).replace('"', "'"), aside=(_goes_with(st, k) if clip else "") + (f"{s}\n" if (s := _sign(st, k)) else "") + (f"{SWAPPED} Hold every moment against the first one.\n" if fault[0] == "swapped" else ""))
    try:
        with cost_mark(MARK): r = ask_vision("You are the last eye on an animated film. You are fair: you neither excuse a fault nor invent one. Answer with JSON only.", ask, pics, episode=ep)
    except Exception as e: return True, f"the second look failed ({scrub(e)[:80]})"
    r = r if isinstance(r, dict) else {}; no = r.get("broken") is False or r.get("wanted") is True or r.get("seen") is False
    return not no, f"{'no' if no else 'yes'}: {' '.join(str(r.get('why') or 'no answer').split())[:120]}"

def look(path, st, k, sheet, ep, width=768):
    """What is wrong with shot k's picture or clip: {faults: [(kind, what)], appeal, draw}, and in the same call what the film's cover is like when it is cut from this picture (cover: storycover.answer). A look that gives no answer is asked once more; then it raises Held: nothing is made again, nor bought, for a look that is out."""
    from PIL import Image
    from whatifs.models import ask_vision
    x = ST.shots(st)[k - 1]; clip = path.endswith(".mp4"); ims = frames(path) if clip else [Image.open(path)]
    if not ims: return {"faults": [("unseen", "it could not be read")], "appeal": 0, "draw": ""}
    m = len(ims); every, ims = ims, side_by_side(ims) if clip else ims; n = len(ims); sign = _sign(st, k); beasts = animals(st, x["figures"]); alone = bool(beasts) and len(beasts) == len(x["figures"]); how = COUNT_A if alone else COUNT; held = "" if alone else "a hand, a finger or "
    shows = (f"Pictures 1 to {n} show {m} moments of it, {A_SECOND} a second, in their order from left to right and row by row; go through every moment: {held}a thing that comes in from an edge or out of a hole only for a moment is a fault too." if clip else "It is picture 1.") + (f" Picture {n + 1} is the sheet of how its people look." if sheet else "")
    off = {k for c, ks in NO_FAULT.items() if x.get(c) for k in ks} | ({"hand", "finger", "arm"} if alone else set())
    off |= (set() if sign else {"sign"}) | (set() if clip and x["figures"] else {"swapped"})
    aside = (_goes_with(st, k) if clip else "") + (f"{sign}\n" if sign else "") + (f"{_and(_who(st, beasts))} is an animal: count its legs, its ears and its tail, nothing else.\n" if beasts else "") + "".join(say.format(x[c]) + "\n" for c, say in ASIDE.items() if x.get(c)) + (f"The word {on} stands written in it, and that is right; text = other letters, or this word spelled wrongly.\n" if (on := COVER.word(st, k)) else "")
    ask = LOOK.format(aside=aside, count=how[0], counted=how[1], limbs=how[2], what="clip" if clip else "picture", shows=shows, who=_and(_who(st, x["figures"])) if x["figures"] else "no person in front (a hand or a shoe that the scene names is right)", scene=(ST.seen(x) if clip else x["start"]).replace('"', "'"),
                      moment=', "moment": <the number of the moment where it is seen best>' if clip else "", deed=DEED_ASK if clip else "", sign=(" sign = the sign of the film is missing or otherwise." if sign else "") + ("" if "swapped" in off else f" {SWAPPED}"),
                      kinds=", ".join(i for i in HARD + SOFT + (CAMERA,) if i not in off and i not in ("unseen",) + (() if clip else ("still",))), never=f"; here above all: {st['never']}" if st.get("never") else "")
    send = [_b64(im, 3 * TILE_W if clip else width) for im in ims] + ([_b64(Image.open(sheet), 1200)] if sheet else [])
    if cov := None if clip else COVER.asked(st, k, Image.open(path), len(send) + 1): ask += cov[0]; send.append(_b64(cov[1]))
    for _try in (0, 1):
        try:
            with cost_mark(MARK): r = ask_vision("You are the last eye on an animated film. Answer with JSON only.", ask, send, episode=ep)
        except Exception as e: log(f"Short {ep}: a look at shot {k} failed ({scrub(e)[:100]})", "WARN", ep); r = None
        if isinstance(r, dict) and isinstance(r.get("faults"), list):
            bad, told, when = [], [], []
            for f in r["faults"]:
                if not isinstance(f, dict) or str(f.get("kind")) not in HARD + SOFT + (CAMERA,) or str(f.get("kind")) in off: continue
                f, at = (str(f.get("kind")), " ".join(str(f.get("what") or "").split())[:120]), 1 if not clip else int(f["moment"]) if str(f.get("moment")).isdigit() else 0
                stands, why = _sure(f, at, every, send, send[-1] if sheet else None, st, k, ep) if f[0] in FIRST_AGAIN else (f[0] != CAMERA, "")
                bad += [f] if stands else []; when += [at] if stands else []; told.append(f"{f[0]}: {f[1]}" + (f" (looked at again: {why})" if why else ""))
            log(f"Short {ep}: the look at the {'clip' if clip else 'picture'} of shot {k}: {'; '.join(told) or 'whole'}", "INFO", ep)      # every word of a look is kept: what it was wrong about is learned from here
            try: appeal = min(10.0, max(0.0, float(r.get("appeal") or 0)))
            except (TypeError, ValueError): appeal = 0.0
            if clip: _keep_deed(path, r.get("deed"), m)      # JOB 62 part 5: where the scene's deed begins and ends, from this same look
            return {"faults": bad, **({"when": [(at - 1) / (m - 1) if 1 <= at <= m else None for at in when]} if clip and bad and m > 1 else {}), "appeal": appeal, "draw": " ".join(str(r.get("draw") or "").split())[:160], **({"cover": said} if cov and (said := COVER.answer(r.get("cover"))) else {})}
    from whatifs import drift as DR, models as MO
    raise Held(f"the look at shot {k} gave no answer: nothing is passed unseen, and nothing more is paid for" + (f" ({said[:120]})" if (said := DR.away(MO.vision_down())) else ""))

def whole_run(path, said, need, see, k, ep):
    """What was said of a clip; where its faults lie in one part of it and the rest is as long as its shot shows, that rest is looked at by itself, and when it is whole it takes the clip's place: no second clip is bought for a hand that comes in when the
    deed is done (L24, 25 Dec 2026). The deed the first look named has to be in it, and the first shot keeps its beginning: the film opens on that picture. The bought clip stays beside it (_bought.mp4)."""
    import subprocess
    from whatifs import storyrun as STR
    at = said.get("when") or []
    if not said["faults"] or len(at) != len(said["faults"]) or None in at: return said
    try:
        long = STR._long(path); at = sorted(x * long for x in at); room = 1.5 / A_SECOND; need += 0.15; deed = _DEEDS.get(_print(path)); a, b = max(((x, y) for x, y in ((0.0, at[0] - room), (at[-1] + room, long))[:1 if k == 1 else 2]), key=lambda r: r[1] - r[0])
        if b - a < need or deed and not (a - 0.05 <= deed[0] and deed[1] <= b + 0.05): return said
        part = path[:-4] + "_part.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", path, "-an", "-vf", TC.lead(path), "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", part], check=True, timeout=300); new = see(part)
        if new["faults"]: return said
        os.replace(path, path[:-4] + "_bought.mp4"); os.replace(part, path); log(f"Short {ep}: the clip of shot {k} is whole from {a:.1f} to {b:.1f} s, and its shot needs {need:.1f}: used without its fault ({said['faults'][0][0]}), nothing is bought again", "INFO", ep); return new
    except Exception as e: log(f"Short {ep}: whether a part of the clip of shot {k} is whole was not seen ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep); return said

PETTY = ("sign", "text", "still")      # K83: a sign that is missing, stray letters, a clip that hardly moves: nothing is looked at or made a second time for these, they are a note
FIRST_AGAIN = HARD + ("swapped",)                                                                                                                  # looked at a second time, and made again before every small one

def _off(ep, ext, keys):
    """" (what it said)" when a provider's weather is why the bought maker brought one of these pieces last, else the maker's own code word for its refusal, else "": the film's row says whose fault it was (storyrun._run)."""
    from whatifs import drift as DR
    return next((f" ({said[:120]})" for k in keys if (said := DR.away(_count(ep).get("why", {}).get((ext, k), "")))), "") or next((f" (its maker's reason: {w})" for k in keys if (w := _count(ep).get("said", {}).get((ext, k)))), "")

def hard(said): return [f for f in said["faults"] if f[0] in HARD]
def _early(said): return [f for f in said["faults"] if f[0] in FIRST_AGAIN]

def _best(said): return min(range(len(said)), key=lambda i: (len(hard(said[i])), len(_early(said[i])), len(said[i]["faults"]), -said[i]["appeal"]))      # fewest faults first, then the most appealing


# ------------------------------------------------------------------ the makers
class Machine:
    """The free machines for one film (freemotion.Film): they bring home what they can, inside the film's and the month's dollars. Never raises."""
    name = "machine"
    EDIT = SCENE = CLIP = None      # other sizes than a Short's: a set's long film asks for wide ones (setfilm.Wide)
    def __init__(self, ep, wd):
        from whatifs import freemotion as FM
        self.FM, self.ep = FM, ep; spent = sum(FM._n(r.get("usd"), 1.0) for r in FM._rows() if str(r.get("ep")) == str(ep))      # a film made again has not got its dollars anew
        self.film = FM.Film(ep, os.path.join(wd, "machine"), lambda: self.most() - spent - self.film.told)
    def most(self): return self.FM._film_usd()      # the dollars one film may take

    def _ask(self, what, jobs):
        """{key: [files]} of one order; a job whose words the machine's door refuses is left out alone, never the whole order."""
        good = [j for j in jobs if not self.FM._words(j, what)[1]]
        if not good or not _time(self.FM, what, good): return {}
        r = getattr(self.film, {"scene": "pictures", "edit": "edit", "clip": "clips"}[what])(good); got = {}
        if not r["ok"]: log(f"Short {self.ep}: the free machine made no {what} ({r['note'][:160]}): the stand-in makers do it", "WARN", self.ep)
        for f in r["files"]: got.setdefault(os.path.basename(f).split("__")[1].rsplit("_s", 1)[0], []).append(f)
        return got

    def sheets(self, figs): return self._ask("scene", [{"key": f["id"], "make": "scene", "words": sheet_words(f), "refs": [], "seeds": 3, "w": SW, "h": SH} for f in figs])

    def pictures(self, st, want, refs):
        no = lambda k: NOT_THIS.replace("text, letters", "misspelled letters") if COVER.word(st, 1 if k == COVER.KEY else k) else NOT_THIS
        jobs = [{"key": str(k), "make": "edit" if refs.get(k) else "scene", "words": w, "refs": _many(refs.get(k)), "seeds": n, "seed": _seed(self.ep, k, w), "no": no(k) + (", " + st["never"].split(":")[0] if st.get("never") else ""),
                 "w": (self.EDIT or (W, H) if refs.get(k) else self.SCENE or (SW, SH))[0], "h": (self.EDIT or (W, H) if refs.get(k) else self.SCENE or (SW, SH))[1]} for k, w, n in want]
        got = self._ask("scene", [j for j in jobs if j["make"] == "scene"]); got.update(self._ask("edit", [j for j in jobs if j["make"] == "edit"]))
        return {int(k): v for k, v in got.items()}

    def clips(self, want, pics):
        for k in {k for k, _w, _s in want}:      # its picture was looked at here: the machine's own door does not ask (and pay) a second time
            with open(pics[k], "rb") as f: self.FM.SEEN[(hashlib.sha256(f.read()).hexdigest(), "")] = ""
        got = self._ask("clip", [{"key": str(k), "words": w, "kind": {"id": str(k)}, "tries": 1, "w": (self.CLIP or (CW, CH))[0], "h": (self.CLIP or (CW, CH))[1], "first": pics[k], "after": None, "last": None, "secs": s, "seed": _seed(self.ep, k, w)} for k, w, s in want])
        return {int(k): v for k, v in got.items()}

    def booked(self, item): cost(item, "modal", 1, 0.0, self.ep, model="free machine")
    def close(self): self.film.close()


_FILM = {}      # {film: what is home of it and what was bought for it}: its own money stop (24 Dec 2026)
_LOCK = threading.Lock()

def _count(ep): return _FILM.setdefault(ep, {"st": None, "beside": False, "asked": False, "most": 0.0, "spent": 0.0, "picture": {}, "clip": {}, "tried": set(), "gone": set(), "tries": [], "by": "", "anew": False})      # tries: every file a maker brought, whole or not, with what its looks said, for the film's proof (storyproof) and for a stopped film's archive (save); by: who makes its clips, one for all of them; anew: a second maker has made them all once more

def _counted(by, st, ep, pics=None, clips=None):
    """This film is `st`, and these pictures and clips of it are there: what the bought makers may cost it is counted from here."""
    c = _count(ep); c.update(st=st, beside=len(by) > 1); c["picture"].update(pics or {}); c["clip"].update(clips or {})

def rest_inr(st, home=None, whole=False):
    """What the bought makers take for the pictures and clips that are still missing, counted as the plan of a bought film counts them (storyrun.lines); whole: the film with all that belongs to it."""
    from whatifs import costguard as CG
    home = home or {}; own, film = set(ST.pictures(st)), set(ST.filmed(st))
    shots = [{"src": "picture" if k in own else "same", "type": "kling" if k in film else "still", "free": False, "start": 0.0, "end": x["seconds"], "had": [w for w in ("picture", "clip") if k in home.get(w, ())], **SF.planned(st, k, home.get("piece") or ())} for k, x in enumerate(ST.shots(st), 1)]
    return sum(x["inr"] for x in CG.lines("short", fmt="D", shots=shots) if whole or x["key"] in ("pictures", "hero_clips"))

def unlike(words, st):
    """The second order of a picture its maker declined ("interests of third-party content providers", 25 Dec 2026: "animated-feature look" beside a person was enough): without the reference sheet and without any word of it, the people in their own words
    in full, the look in plainer ones."""
    who = [f for f in (st or {}).get("figures", []) if f["who"].split(",")[0].strip().lower() in words.lower()]; w = re.sub(r"The (?:second )?reference picture (?:shows|is) [^.]*\. ?", "", words); w = re.sub(r"(?:, )?exactly as in the reference picture", "", w)
    return " ".join([w.replace("Warm stylised cartoon 3D look of our own", "Soft rounded 3D cartoon, matte like clay and wool"), *(f["words"] for f in who)])

class StandIn:
    """The bought makers, through the sellers' door (its money stop is asked before each buy). One try each time it is asked. Two stops of the film's own come first: a film that was let in as free asks the month before its first
    bought thing, with the price of all that is missing (_let); and no film buys for more than the plan of a bought film says: every shot gets its first try, what is left goes to second tries (_may)."""
    name = "stand-in"
    CLIPS = ("clip_heygen_768_5s", "clip_h3turbo_768_3s")      # who is asked for a film's clips, and who when the first brings none of them: its 3 seconds play a little slower in a longer shot (storyrun.film)
    home = about = None      # make's: called with each picture and clip the moment it is bought (_keeper); what is written behind the number of a clip's order (_about)
    PICTURE = "pic_google"          # a set's wide film buys wide ones (setfilm)
    def __init__(self, ep, wd):
        from whatifs import filmmodels as FMD
        self.ep, self.wd, self.no, self.bought, self.order = ep, wd, {}, [], FMD.clip_order(self.CLIPS)      # JOB 66 part 3: a maker that answered 'gone' is not asked
        if not self.order and not _FREE.get(ep): FMD.both_gone(); raise Held("no clip maker is there: both answered that their model is gone, so no picture is bought for a film that cannot be finished")      # JOB 66 part 4: nothing paid before its clips can be made; a free machine's film goes on

    def _let(self):
        c = _count(self.ep)
        if c["asked"] or c["st"] is None: return
        c["most"] = rest_inr(c["st"], c)
        if c["beside"]:
            from whatifs import shorts2 as SH2, storyrun as STR
            ok, why = STR.rest(self.ep, c["most"])
            if not ok: raise Held(f"{SH2.WAITS}: the free machine did not bring everything, the bought makers take about Rs {c['most']:.0f} for the rest, and the money says no ({str(why)[:80]})")
            log(f"Short {self.ep}: the free machine did not bring everything: the rest is bought, about Rs {c['most']:.0f}", "WARN", self.ep)
        c["asked"] = True

    def _price(self, kind):
        """The most one piece can be booked at: held until its answer says what it cost (_buy), so the film's own money is never crossed."""
        from whatifs import sellers as SL
        return SL.usd(kind) * S("USD_INR", float)

    def _may(self, kind, key):
        """Its price, taken from the film's own money; None = the film has no more for it. A second try leaves the first try of every shot that has had none."""
        c = _count(self.ep); p = self._price(kind); what = "picture" if kind.startswith("pic_") else "clip"
        if c["st"] is None: return p
        with _LOCK:
            first = (what, key) not in c["tried"]; open_ = lambda w, ks, one: one * sum(1 for k in ks if k not in c[w] and (w, k) not in c["tried"]); owed = 0.0 if first else open_("picture", ST.pictures(c["st"]) + SF.owed(c["st"], c), self._price(self.PICTURE)) + open_("clip", ST.filmed(c["st"]), self._price(c["by"] or self.order[0]))
            if c["spent"] + p + owed > c["most"] + 0.01:
                if first: c.setdefault("dry", set()).add((what, key))      # never ordered: the film's money ended (setfilm._dry)
                return None
            c["spent"] += p; c["tried"].add((what, key)); return p

    def _buy(self, kind, key, words, ext, start=None, refs=(), p=None):
        from whatifs import looks as LK, outbook as OB, samplekinds as SK, sellers as SL
        if (ext, kind, key) in _count(self.ep)["gone"]: return None      # its answer was lost once: it may be billed, so it is not ordered a second time in this run (_all asked no money for it)
        if p is None: log(f"Short {self.ep}: no second {'picture' if ext == 'png' else 'clip'} is bought for {key}: the film has used what a bought film may cost", "WARN", self.ep); return None
        with _LOCK: n = self.no[key] = self.no.get(key, 0) + 1
        path = os.path.join(self.wd, f"bought_{key}_{n}.{ext}"); kept = []
        def home(data=None):
            if data is not None:
                with open(path, "wb") as f: f.write(data)
            kept.append(1); self.home("picture" if ext == "png" else "clip", key, path, kind)
        if not (self.home and isinstance(key, int)): home = None
        OB.about((lambda: self.about(key, kind)) if self.about and ext == "mp4" else None, home)
        go = lambda w, r: SL.buy(kind, LK._cut(LK.plain(w), SK.text_most(kind)), self.ep, path, start=start, refs=r, seed=f"{self.ep}|{key}|{n}")
        try:
            try: go(words, refs)
            except (SL.Declined, SL.Refused) as e:      # not a failure: the same order would be declined again, another one may be drawn. Once; a declined order only where the refusal cost nothing, a seller-marked refusal (paid, booked) likewise once more in plainer words
                if ext != "png" or str(key).startswith("piece_") or (isinstance(e, SL.Declined) and SL.booked_inr() is not None): raise      # a loose piece's second order is storypiece's: it knows who must stay the same man (stagefilm._Buyer)
                log(f"Short {self.ep}: the maker declined the picture of {key} ({scrub(e)[:120]}): ordered once more without the sheet, in plainer words", "WARN", self.ep); go(unlike(words, _count(self.ep)["st"]), ())
        except Exception as e:
            with _LOCK:
                _count(self.ep).setdefault("why", {})[ext, key] = scrub(e)
                if isinstance(e, SL.Unsettled) or SL.booked_inr() is not None: _count(self.ep)["gone"].add((ext, kind, key))
                else: _count(self.ep)["spent"] -= p; _count(self.ep)["tried"].discard(("picture" if ext == "png" else "clip", key))      # nothing billed
                if isinstance(e, SL.Declined): _count(self.ep)["gone"].add((ext, kind, key))      # it says the same a third time
            code = SK.reason(); _count(self.ep).setdefault("said", {})[ext, key] = code; log(f"Short {self.ep}: the stand-in maker gave no {ext} for {key} ({scrub(e)[:140]})" + (f" [{code}]" if code else ""), "WARN", self.ep); return None
        finally: OB.about()
        if SL.booked_inr() is not None:
            with _LOCK: _count(self.ep)["spent"] += SL.booked_inr() - p
        self.bought.append(path)
        if home and not kept: home()
        return path

    def _all(self, kind, one, want):
        """{key: [file]}: several at a time, a clip takes its seller minutes. The money is asked one after the other, in their order: a grave fault comes before a small one."""
        if want: self._let()
        ext = "mp4" if kind in self.CLIPS else "png"; got = _all(lambda w: one(*w), list(zip(want, [None if (ext, kind, w[0]) in _count(self.ep)["gone"] else self._may(kind, w[0]) for w in want]))); return {w[0]: [p] for w, p in zip(want, got) if p}

    def sheets(self, figs): return self._all("pic_google", lambda x, p: self._buy("pic_google", x[0], x[1], "png", p=p), [(f["id"], sheet_words(f)) for f in figs])
    def pictures(self, st, want, refs): return self._all(self.PICTURE, lambda x, p: self._buy(self.PICTURE, x[0], x[1], "png", refs=_many(refs.get(x[0])), p=p), want)
    def clips(self, want, pics):
        """ONE CLIP MAKER A FILM (24 Dec 2026): who brings the first of its clips makes all of them. The second is asked only while the film has none (the first is away), or for every shot of it (anew)."""
        from whatifs import filmmodels as FMD
        c = _count(self.ep)
        if not self.order and not c["by"] and want: FMD.both_gone(); raise Held("no clip maker is there: both answered that their model is gone; the pictures are kept")      # JOB 66 part 3 (e): never a still film in its place
        for kind in [c["by"]] if c["by"] else self.order:
            long = int(kind.rsplit("_", 1)[1][:-1]); by = lambda s: f" The whole action is done by second {QUICK * (s - 0.2):.1f}." if QUICK * (s - 0.2) < long - 0.3 else ""      # of a much longer clip the film can show only so much (_fit)
            got = self._all(kind, lambda x, p: self._buy(kind, x[0], x[1] + by(x[2]), "mp4", start=pics[x[0]], p=p), want)
            if FMD.ended([y for w in want for y in [str(c.get("why", {}).get(("mp4", w[0]), ""))] if y.startswith(kind + ":")]): FMD.clip_ended(kind)      # JOB 66 part 3 (a): kept for the next films; this one goes on as before
            if got: c["by"] = kind; return got
        return {}
    def anew(self):
        """Every clip of this film from one bought maker: the other one when a bought one left it half made, the first when a free machine did. The month is asked for all of them before one is ordered."""
        from whatifs import filmmodels as FMD, shorts2 as SH2, storyrun as STR
        c = _count(self.ep); need = rest_inr(c["st"], dict(c, clip={}, by="", anew=True)); ok, why = STR.rest(self.ep, need)
        if not ok: raise Held(f"{SH2.WAITS}: its clips are made once more by one maker, about Rs {need:.0f}, and the money says no ({str(why)[:80]})")
        self.order = [k for k in FMD.clip_order(self.CLIPS) if k != c["by"]]
        if not self.order: FMD.both_gone(); raise Held(f"{SH2.WAITS}: its clips are made once more by one maker, and none is there: both answered that their model is gone")      # JOB 66 part 3 (e)
        c.update(by="", anew=True); c["clip"].clear(); c["tried"] = {t for t in c["tried"] if t[0] != "clip"}
        c.update(most=c["spent"] + need, asked=True); log(f"Short {self.ep}: a maker left its clips half made: all of them are made by {self.order[0]}, about Rs {need:.0f}", "WARN", self.ep)
    def booked(self, item): pass
    def close(self): pass

def _many(ref): return list(ref) if isinstance(ref, (list, tuple)) else [ref] if ref else []      # a picture's references: its people's page, the earlier picture it is "like", both or none

def _seed(ep, k, words): return zlib.crc32(f"{ep}|{k}|{words}".encode()) % 2 ** 31

def _time(FM, what, jobs):
    """Is there time in the Short's own job for this order, with what comes after it?"""
    from whatifs import shorts2 as SH2
    left = SH2.time_left_min()
    if left is None: return True
    s = [dict(j, tries=int(j.get("seeds") or 1), n=125) for j in jobs]; need = (FM.CM.takes_s(s, False) if what == "clip" else FM.CP.pictures_s(what, s)) / 60
    if left >= need + SH2.MAKE_MIN / 2: return True
    log(f"the free machine is not asked for {len(jobs)} {what}s: {need:.0f} minutes of work, {left:.0f} left in the job", "WARN"); return False

_FREE = {}      # {film: do the free machines make it}: settled before its first picture, for all of it

def makers(ep, wd, kinds=(Machine, StandIn)):
    """Who makes this film: the free machines when the month's credit holds the WHOLE of it (FELT_FILM_USD, less what it has used), so that it never ends in the middle of a film; the bought makers alone otherwise, and he is told
    once a month. Beside a machine they only make what it does not bring home."""
    from whatifs import freemotion as FM
    out = []
    try:
        if FM.on() and FM._py() and all(os.environ.get(k) for k in FM.KEYS):
            m = kinds[0](ep, wd)
            if ep not in _FREE:
                left, need = FM.credit_left(), m.film.left(); _FREE[ep] = left + 1e-9 >= need
                if not _FREE[ep]: FM._tell("credit"); log(f"Short {ep}: USD {max(0.0, left):.2f} of the free machines' month are left and a whole film is counted at {need:.2f}: the bought makers make all of it", "WARN", ep)
            if _FREE[ep]: out.append(m)
    except Exception as e: log(f"Short {ep}: the free machines are not asked ({type(e).__name__}): the stand-in makers do it", "WARN", ep)
    return out + [kinds[1](ep, wd)]

def free(ep, wd):
    """Do the free machines make this film? As it was settled (makers): its price is counted by it."""
    by = makers(ep, wd)
    for m in by: m.close()
    return len(by) > 1


# ------------------------------------------------------------------ the road: sheets, pictures, clips
def _all(fn, items):
    if not items: return []
    with ThreadPoolExecutor(6) as ex: return list(ex.map(fn, items))

def sheets(st, ep, wd, by, have=None):
    """{figure: its sheet}: the kept people's own, those of `have` (drawn for an earlier film), a new one drawn once and the best of its tries taken. Raises Held when somebody has none."""
    from PIL import Image
    from whatifs import samplekinds as SK
    kept = {c["id"]: c for c in ST.cast()}; out, new = dict(have or {}), []
    for f in st["figures"]:
        c = kept.get(f["id"])
        if c and c["file"] and c["words"] == f["words"]: out[f["id"]] = _data(os.path.join("cast", c["file"]))
        elif os.path.exists(p := os.path.join(wd, f"sheet_{f['id']}.png")): out[f["id"]] = p      # drawn for the first picture (frame_zero)
        elif f["id"] not in out and any(f["id"] in x["figures"] for x in ST.shots(st)): new.append(f)
    said = lambda i: _count(ep).get("said", {}).get(("png", i), "")
    for m in [*by, *by[-1:]]:      # one that was refused is asked for once more, for a refusal is not billed; never by words the maker blocks (26 Dec 2026)
        ask = [f for f in new if f["id"] not in out and said(f["id"]) not in SK.BLOCKED]; got = m.sheets(ask) if ask else {}
        for i, files in got.items():
            out[i] = files[0] if len(files) == 1 else files[_pick_sheet(files, next(f for f in new if f["id"] == i), ep)]; m.booked("image")
            with Image.open(out[i]) as im: im.convert("RGB").save(os.path.join(wd, f"sheet_{i}.png")); out[i] = os.path.join(wd, f"sheet_{i}.png")
    lack = [f["who"] for f in new if f["id"] not in out]
    if lack: raise Held(f"nobody could draw {_and(lack)}: held before any picture" + _off(ep, "png", [f["id"] for f in new if f["id"] not in out]))
    return out

def kept(footage, wd):
    """The people of a Short that is made, for another job on an empty disk: ({figure: its sheet}, the whole story) out of the Short's private archive in Drive (ladder.keep). ({}, {}) = none is there: they are drawn anew."""
    import json, zipfile
    from whatifs import publish as PUB
    if not footage: return {}, {}
    os.makedirs(wd, exist_ok=True); z = os.path.join(wd, "kept.zip"); out = {}
    try:
        PUB.drive_download(footage, z)
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if m := re.fullmatch(r"sheet_([A-Z0-9_]+)\.png", n): f.extract(n, wd); out[m[1]] = os.path.join(wd, n)
            return out, (json.loads(f.read("short.json")).get("script") or {}).get("story") or {}
    except Exception as e: log(f"a Short's kept people were not read ({scrub(e)[:120]}): they are drawn anew", "WARN"); return {}, {}
    finally:
        if os.path.exists(z): os.remove(z)

def moments(footage, wd, beats):
    """{beat: the clip of its first shot} of a Short that is made, upright, out of its private archive in Drive; a beat that is not there is left out."""
    import json, zipfile
    from whatifs import publish as PUB
    if not footage: return {}
    os.makedirs(wd, exist_ok=True); z = os.path.join(wd, "moments.zip"); out = {}
    try:
        PUB.drive_download(footage, z)
        with zipfile.ZipFile(z) as f:
            bs = ((json.loads(f.read("short.json")).get("script") or {}).get("story") or {}).get("beats") or []
            for b in beats:
                n = f"c{sum(len(x['shots']) for x in bs[:b - 1])}.mp4"
                if b <= len(bs) and n in f.namelist(): f.extract(n, wd); out[b] = os.path.join(wd, n)
    except Exception as e: log(f"a Short's kept clips were not read ({scrub(e)[:120]})", "WARN")
    finally:
        if os.path.exists(z): os.remove(z)
    return out

def _pick_sheet(files, fig, ep):
    from PIL import Image
    from whatifs.models import ask_vision
    try:
        with cost_mark(MARK): r = ask_vision("You cast an animated film. Answer with JSON only.", f"Pictures 1 to {len(files)} are tries of ONE person of an animated story: \"{fig['words']}\" Which fits these words, has no broken hand, ear or face, looks like no known character, and is the most likeable? "
                                         'Answer ONLY with this JSON: {"best": <its number>}', [_b64(Image.open(f), 512) for f in files], episode=ep)
        return min(len(files), max(1, int(r["best"]))) - 1
    except Exception: return 0

def _again(words, said):
    """The words of the next try: what to draw instead goes first, in positive words."""
    return " ".join(t for t in (_stop(said["draw"]) if said else "", words, "Everybody has two arms, two hands and two ears." if said and hard(said) and "two arms" in words else "") if t)

def _eye(see, kf):
    try: return see(*kf)
    except Exception as e: return e

def _rounds(what, todo, by, bring, words, see, ep, tally, must=True, gone=None):
    """{shot: (its file, what was said of it)}: each shot from the first maker that brings it home without a fault. A maker has ROUNDS tries at it, the second one told what to draw instead; a shot with only soft
    faults stands after its second try. must: a shot without a file, or with a hard fault that stays, raises Held; else it is left out. gone: a dict that takes such shots instead, {shot: why}."""
    from whatifs import filmmodels as FMD, samplekinds as SK, storytries as TRY
    best, note, tried = {}, {k: said for (w, k), said in _count(ep).get("wrong", {}).items() if w == what}, {}; own, most = words, SK.text_most("pic_google" if what == "picture" else FMD.clip_maker()); words = lambda m, k: TRY.with_(what, own(m, k), _count(ep), most)      # and what films before this one taught about its maker
    redone = []; stands = lambda k: k in best and not hard(best[k][1]) and (all(f[0] in PETTY for f in best[k][1]["faults"]) or tried[k] >= ROUNDS)
    for m in by:
        for _r in range(ROUNDS + (what == "clip" and 1 in todo and m is by[-1])):      # L70: the clip of the first shot is made a third time when two of them have a grave fault
            open_ = sorted((k for k in todo if not stands(k) and (_r < ROUNDS or k == 1 and k in best)), key=lambda k: k in best and not _early(best[k][1])); _count(ep)[what].update({k: best[k] for k in todo if stands(k)})
            got = bring(m, [(k, _again(words(m, k), note.get(k))) for k in open_]) if open_ else {}
            if not got and m.name == "machine": break                                                       # nothing to do, or it is full or gone: its second try would hear the same
            flat = [(k, f) for k in open_ for f in got.get(k, [])]; paid_ = [{"what": what, "shot": k, "by": m.name, "path": f, "words": _again(words(m, k), note.get(k)), "faults": None} for k, f in flat]; _count(ep)["tries"] += paid_
            said = dict(zip([f for _k, f in flat], _all(lambda kf: _eye(see, kf), flat))); tally["looked"] += len(flat)
            if out := next((x for x in said.values() if isinstance(x, Exception)), None):      # one look got no answer: what the others found whole is kept for the next try, then the film stops
                _count(ep)[what].update({k: (f, said[f]) for k, f in flat if not isinstance(said[f], Exception) and not said[f]["faults"]}); raise out
            for t in paid_: t["faults"] = said[t["path"]]["faults"]
            for k in open_:
                files = got.get(k)
                if not files: continue
                if k in note: redone.extend(f"{a}: {b}" for a, b in note[k]["faults"][:1])
                i = _best([said[f] for f in files]); s = said[files[i]]; tally["again"] += k in note; tried[k] = tried.get(k, 0) + 1; note[k] = s; m.booked("image" if what == "picture" else "hero_clip")
                if k not in best or _best([best[k][1], s]) == 1: best[k] = (files[i], s)
    _count(ep)[what].update({k: best[k] for k in todo if k in best and not hard(best[k][1])}); lost = [k for k in todo if k not in best]; bad = [k for k in todo if k in best and hard(best[k][1])]
    why = {**{k: f"no maker gave a {what} for shot {k}" + _off(ep, "png" if what == "picture" else "mp4", [k]) for k in lost}, **{k: f"a fault stays in the {what} of shot {k} ({', '.join(f'{a}: {b}' for a, b in hard(best[k][1]))})" for k in bad}}
    if redone or why:
        from whatifs import firsttry as FT
        FT.refused("painter", redone[0] if redone else next(iter(why.values())), ep, "fallback" if why else "second")
    if gone is not None: gone.update(why)
    elif must and why: raise _no(why)
    return {k: best[k] for k in todo if k in best and not hard(best[k][1])}

def _whys(why): return "; ".join(why[k] for k in sorted(why))[:400]
def _no(why): return (Spoilt if all(x.startswith("a fault stays") for x in why.values()) else Held)(_whys(why))      # one piece nobody made = the seller's

def _closer(src, out):
    """The last frame of a clip (or a picture), nearer: what the next shot stands on when its own picture could not be made whole. Nobody jumps back in time."""
    from PIL import Image
    im = (frames(src, 2) if src.endswith(".mp4") else [Image.open(src)])[-1]; w, h = im.size; im.convert("RGB").crop((round(w * 0.12), round(h * 0.06), round(w * 0.88), round(h * 0.82))).save(out)

def _spare(stood, why, never=(), own=()):
    """Held when the shots of SPARED are too many for a film: the first one, one too many, or two in a row; or when one of `never` is among them."""
    if _many_spared(stood, own) or set(stood) & set(never): raise _no(why)

def _many_spared(stood, own=()): return 1 in set(stood) - set(own) or len(stood) > SPARED or any(k + 1 in stood for k in stood)      # own: the shots whose own picture is whole, only the clip stays faulty: the first one may be such a one (L70)

def _pages(st, ep, wd, by, shots):
    """{shot: the page with the sheets of who is seen in it}, of these shots alone."""
    all_ = ST.shots(st); who = {f for k in shots for f in all_[k - 1]["figures"]}; sh = sheets(dict(st, figures=[f for f in st["figures"] if f["id"] in who]), ep, wd, by); page = {}
    for key in {tuple(all_[k - 1]["figures"]) for k in shots} - {()}: page[key] = joined(list(key), sh, os.path.join(wd, f"cast_{'-'.join(key)}.jpg"), whole=animals(st, key))
    return {k: page[tuple(all_[k - 1]["figures"])] for k in shots if all_[k - 1]["figures"]}

def _drawn(st, ks, ep, by, refs, tally, gone, had=None):
    """The pictures of these shots, each looked at (_rounds). One that is "like" an earlier one comes after it, with that picture as a reference beside its people's page; had = the pictures that are there already. One nobody could make is no reference."""
    out, left = dict(had or {}), list(ks)
    while left:
        now = [k for k in left if ST.like(st, k) not in left]; left = [k for k in left if k not in now]; more = {k: _many(refs.get(k)) + [out[m][0]] for k in now if (m := ST.like(st, k)) in out}
        out.update(_draw(st, now, ep, by, {**refs, **more}, tally, gone))
    return {k: v for k, v in out.items() if k in ks}

def _eyed(st, k, f, refs, ep):
    """The look at a picture of shot k. The empty place of a stage: nobody's page goes with it, and nobody is looked for in it."""
    of, page = SF.bare(st, k), None if ST.staged(st, k) else refs.get(k)
    return READY.noted(look(f, of, k, _many(page)[0] if ST.shots(st)[k - 1]["figures"] and page else None, ep), f, of, k)

def _draw(st, ks, ep, by, refs, tally, gone):
    from whatifs import samplekinds as SK
    refs = {k: r for k, r in refs.items() if not ST.staged(st, k)}; of = lambda k: SF.bare(st, k)      # the empty place of a stage: nobody's page goes with it, and nobody is looked for in it
    order = lambda m, k: picture_order(st, k, _count(ep), m.name != "machine", of(k)); see = lambda k, f: _eyed(st, k, f, refs, ep)
    shots = ST.shots(st); more = max(1, min(3, S("STORY_TRIES", int))); tries = {k: min(3, more + 1) if k == 1 or shots[k - 1]["hero"] else more for k in ks}
    return _rounds("picture", ks, by, lambda m, want: m.pictures(st, [(k, w, tries[k]) for k, w in want], refs), order, see, ep, tally, gone=gone)

FIRST = "first"                    # the files of the first picture that waits for make: itself, and what was said of it

def _nearer(said, st):
    """How many telling words of what a stranger said of a first picture belong to that picture or to the story's power: which of two that nobody fully understood is the better one."""
    return len(ST.own(" ".join(str(v) for v in (said.get("answer") or {}).values())) & (ST.own(st["power"] + " " + st["rule"]) | ST.own(ST.shots(st)[0]["start"])))

def frame_zero(st, ep, wd):
    """THE FIRST PICTURE, before a word is spoken or anything else is drawn: looked at for faults, then shown to a stranger who knows nothing (stranger.first). One he does not understand, or that cannot be made whole, is drawn once more
    with what was missed in front (_the_same); a story we wrote on the way gives way to another opening with that one's own words instead, when the first act fits it (_ways), once. (the story as it opens now, the stranger's answer): "missed" = he understood neither, and the film goes on with the better of the two (24 Dec 2026: it holds nothing, its row says it).
    The picture waits in `wd` for make. Raises Held when none could be made whole."""
    from whatifs import stranger as STRG
    ST.marked(st, ep); os.makedirs(wd, exist_ok=True); by = makers(ep, wd); _counted(by, st, ep); tally = {"looked": 0, "again": 0}; brought = lambda t: _waits(t, wd) if os.path.exists(os.path.join(wd, BACK)) else None; o = None if brought(st) else _other(st, ways=_ways(st)); st = o if o and brought(o) else st; tried, same = [], False      # an earlier try of this film (back) had settled how it opens
    try:
        _count(ep)["old"] = _old(wd); SF.pieces(st, ep, wd, by, [1])
        for turn in (0, 1):
            gone = {}; was = None if same else brought(st); got = {1: was[:2]} if was else _whole(st, wd) if 1 not in ST.pictures(st) else _drawn(st, [1], ep, by, _pages(st, ep, wd, by, [1]), tally, gone)
            if SF.settle(st, ep, wd, got, gone, only=[1], by=by): was, got = None, _drawn(st, [1], ep, by, _pages(st, ep, wd, by, [1]), tally, gone)      # its place or its stage failed: the shot's own picture
            if 1 in got:
                with cost_mark(MARK): said = STRG.first(_laid(st, 1, wd, got[1][0]), st, ep)
                p = os.path.join(wd, FIRST + ".png"); None if was else shutil.copyfile(got[1][0], p)
                with open(os.path.join(wd, FIRST + ".json"), "w") as f: json.dump({"start": SF.start(st), "said": got[1][1], "tally": tally}, f)
                if said["status"] != "missed": return st, said
                for x in ("png", "json"): shutil.copyfile(os.path.join(wd, f"{FIRST}.{x}"), os.path.join(wd, f"{FIRST}_{turn}.{x}"))
                tried.append((_nearer(said, st), -turn, st, said))
            other = None if turn else _other(st, ways=_ways(st)); same = not (turn or other or was) and 1 in ST.pictures(st) and _the_same(st, ep, missed=bool(tried))
            if not other and not same: break
            st = other or SF.without(st, 1, "nobody understood it as it was laid", ep)
        if not tried: raise _no(gone)
        _n, turn, st, said = max(tried, key=lambda t: t[:2])
        for x in ("png", "json"): shutil.copyfile(os.path.join(wd, f"{FIRST}_{-turn}.{x}"), os.path.join(wd, f"{FIRST}.{x}"))
        return st, dict(said, why=f"{said['why']}; " + (f"both {'drawings of it' if tried[0][2] is tried[-1][2] else 'openings'} were missed, the better one is used ({st.get('opened') or 'its own first beat'})" if len(tried) > 1 else "it has no other whole opening and goes on with this one"))
    finally:
        _count(ep).pop("wrong", None)
        for m in by: m.close()

# ------------------------------------------------------------------ what was paid for a film that was stopped (row 36, 24 Dec 2026)
PAID = "paid"                      # paid.json beside the film's files, and the kind of the row on tab Stories that knows its archive
BACK = "back.json"                 # the same in the archive: what a job got from the try before it, never its own
SLOWER = 1.15                      # a clip may be shown this much slower where the new voices take longer

def _note_paid(st, wd, pics, done, secs, by=("", False)):
    """Every picture and clip that is there and whole, with the words it was made from: written before anything can stop the film."""
    with open(os.path.join(wd, PAID + ".json"), "w") as f:
        json.dump({"pictures": {k: [os.path.abspath(p), said, picture_words(st, k)] for k, (p, said) in pics.items()}, "clips": {k: [os.path.abspath(p), said, clip_words(st, k), secs[k - 1]] for k, (p, said) in done.items() if not ST.shots(st)[k - 1].get("reverse")}, "by": by[0], "anew": by[1]}, f)

_LOOSE = {}      # {a film's folder: the pieces of it that lie alone in Drive}: gone with the next whole archive (save)
def _keeper(st, ep, wd, secs):
    """What make hands to the bought maker (StandIn.home): each picture and clip goes to Drive the moment it is home, alone and small, before anybody has looked at it (its word is None: _unseen) - a job that was killed at its third clip had
    lost two paid ones (25 Dec 2026). The whole archive (save) takes their place at the end of their round. A Drive that takes nothing is not asked again here."""
    import zipfile
    from whatifs import publish as PUB
    dead, name = [], ST._name(st, ep)
    def home(what, k, path, kind):
        if dead or what == "clip" and ST.shots(st)[k - 1].get("reverse"): return
        clip = what == "clip"; n = f"piece_{what}_{k}{os.path.splitext(path)[1]}"; z = path + ".zip"
        try:
            with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
                f.write(path, n); f.writestr(BACK, json.dumps({"pictures": {} if clip else {k: [n, None, picture_words(st, k)]}, "clips": {k: [n, None, clip_words(st, k), secs[k - 1]]} if clip else {}, "by": kind if clip else "", "anew": _count(ep)["anew"]}))
            fid = PUB.drive_upload(z, f"{_archive(name)[:-4]}_piece_{os.path.basename(path)}.zip")[0]
            with _LOCK: _LOOSE.setdefault(wd, []).append(str(fid))
        except Exception as e: dead.append(1); log(f"Short {ep}: what was just bought was not kept at once ({scrub(e)[:120]}): the next whole archive holds it", "WARN", ep)
        finally:
            if os.path.exists(z): os.remove(z)
    return home

def _short_hash(s): return hashlib.sha256(s.encode()).hexdigest()[:16]

def _about(st, ep, secs):
    """What stands behind the number of a clip's order: its shot, its maker, how long it had to be, and its words by their hash."""
    return lambda k, kind: "" if ST.shots(st)[k - 1].get("reverse") else f"clip|{k}|{kind}|{int(_count(ep)['anew'])}|{secs[k - 1]}|{_short_hash(clip_words(st, k))}"

def _back_list(wd):
    p = os.path.join(wd, BACK)
    if not os.path.exists(p): return {"pictures": {}, "clips": {}, "by": "", "anew": False, "rooms": True}      # when the first whole archive was not reached
    with open(p) as f: return json.load(f)

def _lay(one, box, wd):
    """One piece (`one`: its list as _keeper writes it, its file in `box`) laid into what back() brought."""
    d = _back_list(wd)
    if one["by"] and (one["by"], one["anew"]) != (d.get("by") or "", bool(d.get("anew"))): d.update(clips={}, by=one["by"], anew=one["anew"])
    for what in ("pictures", "clips"):
        for k, x in one[what].items():
            if (was := d[what].get(k)) and was[1] is not None and was[2] == x[2]: continue      # looked at since
            os.replace(os.path.join(box, x[0]), os.path.join(wd, x[0])); d[what][k] = x
    with open(os.path.join(wd, BACK), "w") as f: json.dump(d, f)

def _on_its_way(st, name, wd):
    """The clips a dead job had ordered and not kept: they are paid (in the ledger, or outbook.settle books them) and fal keeps them, so they are fetched by their order's number (Rs 20 each: a life of 25 Dec 2026)."""
    from whatifs import outbook as OB
    from whatifs.core import safe_rows
    films = {str(r.get("short_id")) for r in ST.rows() if str(r.get("id")) == name}
    for r in safe_rows(OB.TAB) if films else ():
        url, _, what = str(r.get("number") or "").partition("#"); x = what.split("|")
        if len(x) != 6 or str(r.get("episode_id")) not in films or r.get("state") not in ("out", "booked", "back") or int(x[1]) > len(ST.shots(st)): continue
        k, kind, anew = x[1], x[2], x[3] == "1"; words = clip_words(st, int(k)); d = _back_list(wd); was = d["clips"].get(k)
        if _short_hash(words) != x[5] or d.get("by") and (d["by"], bool(d.get("anew"))) != (kind, anew) or was and was[2] == words: continue      # told otherwise since, another maker's film, or it had come
        if not (data := OB.brought(url)): continue
        n = f"piece_clip_{k}.mp4"; box = os.path.join(wd, "piece"); os.makedirs(box, exist_ok=True)
        with open(os.path.join(box, n), "wb") as f: f.write(data)
        _lay({"pictures": {}, "clips": {k: [n, None, words, float(x[4])]}, "by": kind, "anew": anew}, box, wd); log(f"the clip of shot {k} that a dead job had paid and not got is here", "INFO")

def _gathered(name, wd):
    """The pieces that lie alone in Drive (_keeper), laid into what back() brought: the oldest first, the clips of the newest maker alone."""
    from whatifs import storymask as MASK
    try: ids = MASK._in_store(f"{_archive(name)[:-4]}_piece_", True)[::-1]
    except Exception as e: log(f"Drive was not asked for the pieces of a film that was cut off ({scrub(e)[:120]})", "WARN"); return
    for fid in ids:
        box = os.path.join(wd, "piece"); os.makedirs(box, exist_ok=True)
        if not _unpacked(fid, box): continue
        with open(os.path.join(box, BACK)) as f: one = json.load(f)
        _lay(one, box, wd); _LOOSE.setdefault(wd, []).append(fid)

def _unseen(st, secs, wd, had, shot, refs, see, ep, tally):
    """The pictures and clips that came home in a job that was killed before they were looked at (_keeper): looked at now; a whole one is the film's own (into had, shot), one with a fault that is made again anyway is ordered anew."""
    for i, (mine, eye) in enumerate(((had, lambda k, f: _eyed(st, k, f, refs, ep)), (shot, see))):
        for k, (p, _none) in sorted(paid(st, secs, wd, had)[i].items()):
            if k in mine or i and ST.base(st, k) not in had: continue
            said = eye(k, p); tally["looked"] += 1
            if not _early(said): mine[k] = (p, said)

def _sheets_new(wd):
    """Was a figure drawn for this film while nothing of an earlier try lies here? (With an earlier try's archive unpacked its sheets are in it already: writing it anew would only risk what it holds.)"""
    return not os.path.exists(os.path.join(wd, BACK)) and any(re.fullmatch(r"sheet_[A-Z0-9_]+\.png", x) for x in os.listdir(wd))

def at_home(st, secs, wd):
    """What back() brought and still fits, looked at or not (paid, _unseen): what is not bought again."""
    pics, clips = paid(st, secs, wd); new_p, new_c = paid(st, secs, wd, pics); return {**new_p, **pics}, {**new_c, **clips}

def _word(wd, name, key):
    try:
        with open(os.path.join(wd, name), encoding="utf-8") as f: return str(json.load(f).get(key) or "")
    except (OSError, ValueError): return ""

def save(st, ep, wd, shelf=True, first=True):
    """A film was stopped after its pictures were paid: they and its clips go into one archive in Drive, and the next try of the same story starts from them (back, paid). What an earlier try had left is in it too, but never clips of two makers. A story
    that stands on no list goes onto the shelf for that. first=False: its first picture was refused, so the next try draws another one."""
    import zipfile
    from whatifs import publish as PUB, storyvoice as SV
    from whatifs.core import store
    name = ST._name(st, ep)
    try:
        d, tries = {"pictures": {}, "clips": {}, "by": "", "anew": False, "voice": _word(wd, SV.KEPT[1], "key"), "rooms": not _old(wd)}, [dict(t) for t in _count(ep)["tries"]]; mine = os.path.join(wd, PAID + ".json"); older = []
        sheets_ = _sheets_new(wd)
        if not tries and not sheets_ and not SF.new(ep) and not os.path.exists(mine) and _word(wd, SV.KEPT[1], "key") == _word(wd, BACK, "voice") and (os.path.exists(os.path.join(wd, BACK)) or not (first and os.path.exists(os.path.join(wd, FIRST + ".json")))): return      # a first picture that was understood is kept alone too, unless what an earlier try brought already holds it
        for p in (os.path.join(wd, BACK), mine):
            if not os.path.exists(p): continue
            with open(p) as f: was = json.load(f)
            who = (was.get("by") or "", bool(was.get("anew")))
            if who[0] and who != (d["by"], d["anew"]): d["clips"] = {}      # one clip maker a film: every clip was made once more by another one
            if who[0]: d["by"], d["anew"] = who
            for what in ("pictures", "clips"): d[what].update({k: [os.path.join(wd, x), *rest] for k, (x, *rest) in was[what].items()})
            older += [dict(t, path=os.path.join(wd, t["file"])) for t in was.get("tries") or []]
        z = os.path.join(wd, f"{ep}_paid.zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
            for what, ext in (("pictures", "png"), ("clips", "mp4")):
                for k, (p, *rest) in list(d[what].items()):
                    p = next((x for x in (p, os.path.join(wd, f"c{int(k) - 1}.mp4") if ext == "mp4" else p) if os.path.exists(x)), "")      # a clip that has its place in the film already lies there
                    if p: d[what][k] = [f"{PAID}_{k}.{ext}", *rest]; f.write(p, d[what][k][0])
                    else: del d[what][k]
            for n in (*((FIRST + ".png", FIRST + ".json") if first else ()), *SV.KEPT, *sorted(x for x in os.listdir(wd) if re.fullmatch(r"sheet_[A-Z0-9_]+\.png", x)), *SF.files(wd)):      # its voice, and who was drawn once for this film (sheets)
                if os.path.exists(os.path.join(wd, n)): f.write(os.path.join(wd, n), n)
            d["tries"] = []
            for n, t in enumerate(older + tries, 1):      # every file that was paid, whole or not, for an eye to look at: what a look was wrong about is not lost
                p = next((x for x in (t["path"], os.path.join(wd, f"c{t['shot'] - 1}.mp4") if t["what"] == "clip" else "") if x and os.path.exists(x)), "")
                if p: d["tries"].append({"what": t["what"], "shot": t["shot"], "faults": t["faults"], "file": f"try_{n}_{t['what']}_{t['shot']}{os.path.splitext(p)[1]}"}); f.write(p, d["tries"][-1]["file"])
            f.writestr(BACK, json.dumps(d))
        fid = str(PUB.drive_upload(z, _archive(name))[0]); _paid_row(name, fid); _all(PUB.drive_delete, _LOOSE.pop(wd, []))      # what lay alone is in it
        if shelf and not any(x["id"] == name for x in ST.first_list() + ST.shelf()) and not ST.is_proof(name): ST.keep(dict(st, id=name), "", kind="ahead"); _count(ep)["shelved"] = True      # a story of the proof stands on no list, ever
        elif not shelf and _count(ep).pop("shelved", None): store().update_where(ST.TAB, {"kind": "ahead", "id": name}, {"kind": "was ahead"})      # it was put there while its film went on, and now it is at fault itself
        log(f"Short {ep}: {len(d['pictures'])} pictures and {len(d['clips'])} clips of the stopped film are kept for its next try, and all {len(d['tries'])} files it paid for", "INFO", ep)
        return True
    except Exception as e: log(f"Short {ep}: what was paid for the stopped film was not kept ({scrub(e)[:120]}): its next try pays for it again", "WARN", ep); return False

def unkept(ep):
    """Why Drive took nothing (keeps), in its own words; "" = not known."""
    return str(_count(ep).get("why", {}).get(("drive", "")) or "")

def keeps(ep, wd):
    """Can anything be kept right now? One tiny file goes into Drive and out again, before a picture is paid for (storyrun): in an hour in which it cannot, everything a film buys is paid twice (24 Dec 2026)."""
    from whatifs import publish as PUB
    p = os.path.join(wd, "keeps.txt")
    try:
        with open(p, "w") as f: f.write(ep)
        PUB.drive_delete(PUB.drive_upload(p, f"keeps_{ep}.txt")[0]); os.remove(p); return True
    except Exception as e: _count(ep).setdefault("why", {})["drive", ""] = why = DISK_FULL if disk_full(e) else scrub(e); log(f"Short {ep}: {why}: nothing can be kept" if why == DISK_FULL else f"Short {ep}: Drive takes nothing right now ({why[:120]})", "WARN", ep); return False

def _archive(name): return f"{PAID}_{re.sub(r'[^A-Za-z0-9_-]', '-', name)}.zip"      # named after its story: found again when the Sheet lost its row (row 19, 24 Dec 2026)

def _paid_row(name, fid):
    from whatifs import publish as PUB
    from whatifs.core import store
    was = next((r for r in ST.rows(PAID) if r["id"] == f"{name}|{PAID}"), None)
    if was:
        store().update(ST.TAB, "id", f"{name}|{PAID}", {"short_id": fid})
        if fid and was.get("short_id") not in ("", None, fid): PUB.drive_delete(was["short_id"])      # the older archive of the same film: the newer one holds all of it
    elif fid: store().append(ST.TAB, [{"ts": iso(), "kind": PAID, "id": f"{name}|{PAID}", "short_id": fid, "note": "the pictures and clips of a film that was stopped, for its next try", "json": "{}"}])

def spent(st):
    """The film is made: a later film of this story, after a judge's no, starts from nothing."""
    try: _paid_row(ST._name(st, ""), "")
    except Exception as e: log(f"the paid pictures' row was not closed ({scrub(e)[:120]})", "WARN")

def back(st, wd):
    """What an earlier try of this story paid for, on this job's disk; nothing when there is none. No row of it, or one whose archive is gone - the Sheet was put back to an older copy of itself: Drive is asked for the archive by its name. False = there is one and it could not be read: then nothing is bought a second time (storyrun._run)."""
    from whatifs import storymask as MASK
    name = ST._name(st, ""); row = next((r for r in ST.rows(PAID) if r["id"] == f"{name}|{PAID}"), None); fid = (row or {}).get("short_id") or ""
    if row and not fid: return      # its film was made
    try: new = next(iter(MASK._in_store(_archive(name))), "")
    except Exception as e: log(f"Drive was not asked for what an earlier try paid for ({scrub(e)[:120]})", "WARN"); new = ""
    if not new and not fid: _gathered(name, wd); _on_its_way(st, name, wd); return
    if new and fid and new != fid and (b := _pieces(fid, wd)) is not None and not b <= (_pieces(new, wd) or set()): new = ""      # a newer one that holds less, or does not open, never wins over the fuller one
    for f in dict.fromkeys(x for x in (new, fid) if x):      # the newest first: when the Sheet did not answer while the clips were kept, its row still names the archive without them
        if not _unpacked(f, wd): continue
        if f != fid: _paid_row(name, f); log("what an earlier try paid for was found in Drive: the Sheet did not know it", "WARN")
        _gathered(name, wd); _on_its_way(st, name, wd); return
    return False

def _pieces(fid, wd):
    """What the archive `fid` holds: its pictures, clips and sheets. None = it is gone or does not open."""
    import zipfile
    from whatifs import publish as PUB
    z = os.path.join(wd, "look.zip")
    try:
        PUB.drive_download(fid, z)
        with zipfile.ZipFile(z) as f: d = json.loads(f.read(BACK)); return {(w, k) for w in ("pictures", "clips") for k in d[w]} | {n for n in f.namelist() if n.startswith(("sheet_", "piece_"))}
    except Exception as e: log(f"an archive of paid pictures was not read ({scrub(e)[:120]})", "WARN"); return None
    finally:
        if os.path.exists(z): os.remove(z)

def _unpacked(fid, wd):
    """The archive `fid` on this job's disk: True when it is."""
    import zipfile
    from whatifs import publish as PUB
    z = os.path.join(wd, "back.zip")
    try:
        PUB.drive_download(fid, z)
        with zipfile.ZipFile(z) as f: json.loads(f.read(BACK)); f.extractall(wd)      # its OWN list: one that lies in the folder from another archive says nothing of this one (25 Dec 2026)
        return True
    except Exception as e: log(f"what an earlier try paid for was not read ({scrub(e)[:120]})", "WARN"); return False
    finally:
        if os.path.exists(z): os.remove(z)

LOOKS, COMES = re.compile(r"Warm stylised (?:3D animated-feature look|cartoon 3D look of our own)\b.*", re.S), ("; nobody and nothing comes in from the edges", ", nobody comes in")
def _drawn_is(words):
    """What an order says of the picture or the clip itself: who, where, what happens, what stands written in it and what must not be seen; without the style, the light and the words every clip gets. What was paid is known by this: a film that was
    stopped before the look was changed does not buy its pictures and clips again (24 Dec 2026)."""
    more = re.findall(r"One thing alone is written in it: [^,]+|Never in this picture: .+", words)
    for w in COMES: words = words.replace(w, "")
    return " ".join([LOOKS.sub("", words).strip(), *more])

def _found(d, shots, words):
    """{shot: what was paid for it}, known by the words of its order: under its own number, else under another one that no shot of that number claims - a shot before it was left out of the story (25 Dec 2026)."""
    want = {k: _drawn_is(words(k)) for k in shots}; have = {int(j): x for j, x in d.items()}; is_ = {j: _drawn_is(x[2]) for j, x in have.items()}; got = {k: have[k] for k in want if k in have and is_[k] == want[k]}; free = sorted(set(have) - set(got))
    for k in sorted(set(want) - set(got)):
        if j := next((j for j in free if is_[j] == want[k]), 0): got[k] = have[j]; free.remove(j)
    return got

def paid(st, secs, wd, whole=None):
    """({shot: (its picture, what was said of it)}, {shot: (its clip, what was said)}) that back() brought and that still fit: the same thing drawn and done (_drawn_is), the picture it is "like" is there too, a clip long enough for the voices of today.
    whole = the pictures that are there and whole: what nobody has looked at yet is given instead (_unseen), its word is None."""
    SF.known(st, wd)
    try:
        with open(os.path.join(wd, BACK)) as f: d = json.load(f)
    except (OSError, ValueError): return {}, {}
    at = lambda n: os.path.join(wd, n); pics = dict(whole or {}); mine = lambda said: (said is None) == (whole is not None); own = set(ST.pictures(st)); film = {k for k in range(1, len(ST.shots(st)) + 1) if not ST.shots(st)[k - 1].get("reverse")}
    for k, (n, said, _words) in sorted(_found(d["pictures"], own, lambda k: picture_words(st, k)).items()):
        if mine(said) and os.path.exists(at(n)) and ST.like(st, k) in {0, *pics}: pics[k] = (at(n), said)
    if whole is None and 1 not in pics and 1 in own and (w_ := _waits(st, wd)): pics[1] = w_[:2]
    return pics, {k: (at(n), said) for k, (n, said, _words, long) in _found(d["clips"], film, lambda k: clip_words(st, k)).items() if mine(said) and ST.base(st, k) in pics and secs[k - 1] <= long * SLOWER and os.path.exists(at(n))}

def brought(st, wd):
    """What the pictures and clips of a MADE film were paid as, on this job's disk: its row is closed (spent), its archive still lies in Drive. False = it is not there any more."""
    from whatifs import storymask as MASK
    try: f = next(iter(MASK._in_store(_archive(ST._name(st, "")))), "")
    except Exception as e: log(f"what a film was made of could not be looked for in Drive ({type(e).__name__}: {scrub(e)[:120]})", "WARN"); return False
    return bool(f) and _unpacked(f, wd)

def _dropped(st, wrong, wd):
    """These pictures and clips of what back() brought are not taken again: they are what is wrong with the film. Each goes under the number it was PAID for (_found), which is another one than today's when a shot before it was left out."""
    p = os.path.join(wd, BACK)
    if not wrong or not os.path.exists(p): return
    with open(p) as f: d = json.load(f)
    n = range(1, len(ST.shots(st)) + 1); has = {w: _found(d[w + "s"], n if w == "clip" else ST.pictures(st), lambda k, f=f: f(st, k)) for w, f in (("picture", picture_words), ("clip", clip_words))}
    for what, k in wrong: d[what + "s"] = {j: x for j, x in d[what + "s"].items() if x is not has[what].get(k)}
    with open(p, "w") as f: json.dump(d, f)

def once_more(st, secs, ep, wd, wrong=None):
    """A finished film of which some pictures are told anew (storyview.anew), or of which some pictures or clips are wrong ({("picture" | "clip", shot): what to draw instead}): all the others come back from what was paid, and only those and what
    stands on them are open again. The month and the film's own ceiling are asked for them first. False = they say no, it would cost more than a third of a new film, or what was paid did not come back."""
    from whatifs import storyrun as STR
    back(st, wd); SF.fallen(st, wrong, wd, ep); _dropped(st, wrong, wd); p, c_ = paid(st, secs, wd)
    if not p: log(f"Short {ep}: what was paid for it did not come back: its weak pictures are not made anew", "WARN", ep); return False
    old = SF.had(st, wd); need = rest_inr(st, {"picture": p, "clip": c_, "piece": old}); new = rest_inr(st, whole=True)
    if need > new / 3: log(f"Short {ep}: to mend it would cost about Rs {need:.0f}, more than a third of a new film (Rs {new:.0f}): it is left", "WARN", ep); return False
    ok, why = STR.rest(ep, need)
    if not ok: log(f"Short {ep}: its weak pictures would cost about Rs {need:.0f}, and the money says no ({str(why)[:80]})", "WARN", ep); return False
    c = _count(ep); c.update(st=st, picture=dict(p), clip=dict(c_), piece=dict(old), most=c["spent"] + need, asked=True, wrong=dict(wrong or {})); c["tried"] = {t for t in c["tried"] if t[1] in c[t[0]]}; return True

def _old(wd):
    """Were this film's first pictures paid for before a room was given a colour of its own (storyready.wall)? Then the pictures that are still to come keep the walls as they are."""
    try:
        with open(os.path.join(wd, BACK)) as f: return not json.load(f).get("rooms")
    except (OSError, ValueError): return False

def ahead_inr(st):
    """The most the pictures of a story cost when all are bought, each looked at (ahead); its clips are left out."""
    from whatifs import looks as LK, storyrun as STR
    return rest_inr(st, {"clip": ST.filmed(st), "piece": [o["id"] for o in SF.needs(st)]}) * (1 + STR.look_inr() / (LK.plan_usd() * S("USD_INR", float)))

def ahead(st, ep, wd):
    """A16 (24 Dec 2026): the pictures of a story that waits for its turn, made now by the bought maker of pictures alone, looked at as in its film and kept where that film looks first (back, paid). Its first picture, and what is
    drawn after it, stays the film's own: it is shown to a stranger (frame_zero). Returns how many are new; whatever stops it, what is whole is kept."""
    os.makedirs(wd, exist_ok=True)
    if back(st, wd) is False: return 0
    secs = [x["seconds"] for x in ST.shots(st)]; by = [StandIn(ep, wd)]; had, clips = paid(st, secs, wd); had.update(_whole(st, wd))
    _counted(by, st, ep, had, dict.fromkeys(ST.filmed(st))); c = _count(ep); c["piece"] = {o["id"]: None for o in SF.needs(st)}      # nor are its loose pieces; its clips are not this job's: their money is no part of what it may spend (rest_inr, StandIn._may)
    after = lambda k: k == 1 or bool(ST.like(st, k)) and after(ST.like(st, k)); ks = [k for k in ST.pictures(st) if k not in had and not after(k)]
    try:
        if ks: _drawn(st, ks, ep, by, _pages(st, ep, wd, by, ks), {"looked": 0, "again": 0}, {}, had)
    finally:
        new = set(c["picture"]) - set(had)
        if new or _sheets_new(wd): _note_paid(st, wd, c["picture"], clips, secs, _paid_by(wd)); save(st, ep, wd)
        for m in by: m.close()
    return len(new)

def _paid_by(wd):
    """(who made the clips that back() brought, were they made a second time already)."""
    try:
        with open(os.path.join(wd, BACK)) as f: d = json.load(f); return str(d.get("by") or ""), bool(d.get("anew"))
    except (OSError, ValueError): return "", False

def _laid(st, k, wd, drawn=""):
    """The picture shot k opens with when code lays it together (storylayer): on the desk's own ground, or on its own picture `drawn`; `drawn` itself when it is no such shot."""
    from whatifs import storylayer as LAY
    if b := SF.shown(st, k): return SF.still(st, b, drawn, os.path.join(wd, f"laid_{b}.png"), wd)
    lay = ST.laid(st, k); return LAY.still(lay, LAY.file(lay["ground"]) if lay["ground"] else drawn, os.path.join(wd, f"laid_{k}.png")) if lay else drawn

def _whole(st, wd):
    """{shot: (its picture, no fault)} of the shots that lie on a ground of the desk's own: nothing of them is drawn or looked at here."""
    return {k: (_laid(st, k, wd), {"faults": [], "appeal": 8.0, "draw": ""}) for k in range(1, len(ST.shots(st)) + 1) if (ST.laid(st, k) or {}).get("ground")}

def _waits(st, wd):
    """What frame_zero left for make: (the first picture, what was said of it, its looks), or None."""
    SF.known(st, wd)
    try:
        with open(os.path.join(wd, FIRST + ".json")) as f: d = json.load(f)
        p = os.path.join(wd, FIRST + ".png"); return (p, d["said"], d["tally"]) if d["start"] == SF.start(st) and os.path.exists(p) else None
    except (OSError, ValueError, KeyError): return None

def _ways(st):
    """The openings that may take the place of the first picture after the story is written. An opening is a line and a picture, no more: the act, the end, the camera and the hits of the first shot stay those of the picture before (24 Dec 2026: feet under
    a table, and the clip was ordered with "One hand slips off the frame"). So a story of the first list and a directed one have none, their first picture is a part of their film; for any other one all that those four take from the old picture has to be in the new one."""
    if st.get("directed") or any(x["id"] == st.get("id") for x in ST.first_list()): return []
    x = ST.shots(st)[0]; takes = ST.own(" ".join([x["act"], x["end"], x["camera"], *(h["what"].replace("_", " ") for h in st["beats"][0]["sound"]["hits"] if h["shot"] == 1)])) & ST.own(x["start"])
    return [o for o in st.get("openings") or [] if takes and takes <= ST.own(o["picture"])]

def _the_same(st, ep, missed=False):
    """The first picture is ordered once more, with what was missed in front of its words (_rounds, _again). One he saw and did not understand: always (24 Dec 2026). False = it could not be made whole and the story has no other opening that could have been taken."""
    if not (missed or st.get("directed") or _other_opening(st)): return False
    _count(ep)["wrong"] = {**_count(ep).get("wrong", {}), ("picture", 1): {"draw": f"Seen at the first look, large and clear: {_stop(st['power'])}", "faults": []}}; return True

def _other(st, why="the first picture before it was not understood", ways=None):
    """The story opened another way: the first of its openings (of `ways` alone, when they are given) with another picture, its own words with it, that does not break the story (storyshort.opened). None = it has none."""
    now = ST.own(ST.shots(st)[0]["start"])
    for k, o in enumerate(st.get("openings") or [], 1):
        new = ST.opened(st, k, why) if ST.own(o["picture"]) != now and (ways is None or o in ways) else st
        if new is not st and new["opened"].startswith("opening "): return new

def _other_opening(st, ways=None):
    """The picture of another opening of the story, for its first shot; "" = it has none."""
    now = ST.own(ST.shots(st)[0]["start"]); return next((o["picture"] for o in (st.get("openings") or [] if ways is None else ways) if ST.own(o["picture"]) != now), "")

QUICK = 2.0                        # a clip that is longer than its shot is shown at most this much faster
def _needs(st, k, secs):
    """The seconds of its clip the film shows of shot k: its own (half of them when it runs slowly), those of the shots that go on with it, and as many as the longest shot that takes it again from its start."""
    ln = ST.shots(st); own = secs[k - 1] / 2 if ln[k - 1].get("effect") == "slow" else 0.0
    return max([ST.used(st, k, secs) - own] + [secs[j - 1] for j, x in enumerate(ln, 1) if x.get("take") == "again" and ST.owner(st, x["same"]) == k])

def _fit(src, out, secs, most=QUICK):
    """The clip as its shot shows it, written to `out`; `src` stays. A bought clip is always about five seconds and spreads its deed over all of them (SHOES, 24 Dec 2026: the film showed the first seconds of each, and the deed was cut off): the
    whole clip is played faster, `most` times at most; what is still too long is left out where the least moves, and with equal movement its last seconds stay. A clip about as long as its shot is not touched.
    JOB 62 part 5: where the look at this clip named its deed, the seconds that are shown hold the deed (_start). What it stands before it begins to move is left out first (_wakes); what it stands
    afterwards is taken out of the film (storycut.tight). The second at which the look heard its deed goes over to the new file (_HEARD)."""
    import subprocess
    from whatifs import shorts2 as SH2, storyrun as STR
    try:
        long, need = STR._long(src), secs + 0.1
        if long > secs + 0.25:
            a = min(_wakes(src), long - need); quick = min(most, (long - a) / need); keep = need * quick; at = max(a, _start(src, keep)) if keep < long - a - 0.1 else a
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.3f}", "-t", f"{keep:.3f}", "-i", src, "-vf", TC.lead(src) + "," + f"setpts=PTS/{quick:.4f},fps={SH2.FPS}", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=300)
            if (h := _HEARD.get(_print(src))) is not None and at <= h <= at + secs * quick: _HEARD[_print(out)] = round((h - at) / quick, 3)
            return out
    except Exception as e: log(f"a clip could not be fitted to its shot, its first {secs:.1f} s are shown ({scrub(e)[:120]})", "WARN")
    shutil.copyfile(src, out); return out

DEED_ASK = ', "deed": {"begins": <the number of the moment at which what the scene says begins>, "ends": <the number of the moment at which it is done>, "heard": <the number of the moment at which its loudest sound is heard: a thing lands, breaks, splashes, a hand claps; 0 when it makes no such sound>}'      # JOB 62 part 5: asked in the clip's own look, never in a look of its own
_DEEDS, _HEARD = {}, {}            # the deed of a clip by the fingerprint of its file: (begins, ends) in its seconds; the second at which it is heard

WAKES_S = 0.6                      # so much of a clip's beginning is left out at most
def _wakes(src):
    """The second at which a clip begins to move, whatever its camera does, a moment before it: a bought clip stands for a while before its deed. No later than WAKES_S (what moves little is not seen here) and than the deed its look named; 0 = it moves at once, or cannot be read."""
    from whatifs import storycam as CAM
    try: return round(max(0.0, min(next(t for t, p, _b in CAM.moves(src) if p >= CAM.NONE) - 0.1, WAKES_S, (_DEEDS.get(_print(src)) or (WAKES_S,))[0])), 3)
    except Exception: return 0.0

def _print(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:16]

def _keep_deed(path, said, m):
    """The deed the look named, in moments 1 to m of frames(), as seconds of the clip, kept by the clip's fingerprint; an answer that cannot be read keeps nothing. Never raises."""
    try:
        import cv2
        b, e = int((said or {})["begins"]), int((said or {})["ends"])
        if not (1 <= b <= e <= m) or m < 2: return
        cap = cv2.VideoCapture(path); long = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 24.0); cap.release()
        at = lambda i: round((i - 1) * long / (m - 1), 3); _DEEDS[_print(path)] = (at(b), at(e)); h = int(said.get("heard") or 0)
        if b <= h <= e:      # L23: the look sees four moments a second; the frame is the one of the strongest movement between its two neighbours
            from whatifs import storycam as CAM
            near = [(p, t) for t, p, _b in CAM.moves(path) if abs(t - at(h)) <= long / (m - 1)]; _HEARD[_print(path)] = round(max(near)[1], 3) if near and max(near)[0] >= CAM.NONE else at(h)
    except (KeyError, TypeError, ValueError, OSError): return

def _start(src, keep):
    """The second at which the `keep` seconds of the clip that the film shows begin: around its deed where the clip's look named one (a deed longer than them from its start), else where it moves most (_moves_at)."""
    try: got = _DEEDS.get(_print(src))
    except OSError: got = None
    if got:
        from whatifs import storyrun as STR
        b, e = got; at = b if e - b >= keep else b - (keep - (e - b)) / 2
        return round(max(0.0, min(at, max(0.0, STR._long(src) - keep))), 3)
    return _moves_at(src, keep)

def _moves_at(src, keep):
    """The second at which the `keep` seconds of this clip begin that hold its movement: the latest ones that have nine tenths of the most."""
    import numpy as np, subprocess
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, "-vf", "fps=12,scale=54:96", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(np.float32); d = np.abs(np.diff(a, axis=0)).mean((1, 2)); n = int(round(keep * 12))
    has = [float(d[i:i + n].sum()) for i in range(max(1, len(d) - n + 1))]; return max(i for i, x in enumerate(has) if x >= 0.9 * max(has)) / 12

def _back(files, secs, ep):
    """The finished clips of a shot that runs backwards, turned by ffmpeg, free: of each what the film can show of it (_fit), so that it ends on its own picture. One that cannot be turned was not brought."""
    from whatifs import shorts2 as SH2
    out = []
    for f in files:
        try: out.append(SH2._reverse(f, f[:-4] + "_back.mp4", QUICK * (secs + 0.1)))
        except Exception as e: log(f"Short {ep}: a clip could not be turned backwards ({scrub(e)[:120]})", "WARN", ep)
    return out

def _replay(src, out, was, secs):
    """The clip of an earlier shot run the other way, free: from the last picture the film showed of it (`was` seconds) back to its first, in `secs` seconds at most (the film slows a shorter one)."""
    import subprocess
    from whatifs import shorts2 as SH2
    SH2._reverse(src, out, was)
    if secs < was - 0.05:
        quick = out[:-4] + "_quick.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-vf", TC.lead(out) + "," + f"setpts=PTS*{secs / was:.4f},fps={SH2.FPS}", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "18", quick], check=True, timeout=300); os.replace(quick, out)
    return out

def moved(img, out, secs, k, fps=30):
    """A picture without a person, moved by code: the camera goes a little closer or aside (never over 1.12), its light breathes. Nothing in it is bent."""
    import subprocess
    import cv2, numpy as np
    im = cv2.imread(img); h, w = im.shape[:2]; n = max(2, round(secs * fps)); s = max(CW * 1.5 / w, CH * 1.5 / h); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); h, w = im.shape[:2]; oW, oH = 1080, 1920
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{oW}x{oH}", "-r", str(fps), "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(n):
        u = i / (n - 1); e = u * u * (3 - 2 * u); z = 1.0 + 0.12 * (e if k % 2 else 1 - e); b = max(oW / w, oH / h) * z; dx = (0.5 - e) * 0.02 * w * (1 if k % 4 < 2 else -1)
        f = cv2.warpAffine(im, np.float32([[b, 0, oW / 2 - b * (w / 2 + dx)], [0, b, oH / 2 - b * h / 2]]), (oW, oH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        p.stdin.write(np.clip(f.astype(np.float32) * (1.0 + 0.03 * math.sin(2 * math.pi * i / fps / 2.7 + k)), 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("the picture could not be moved")
    return out

def _dressed(st, k, clip, files, secs, still, wd, ep, tally, uncut):
    """What the film shows of shot k: its clip with the things that are lifted into it and its one effect, as a file of its own; the clip itself when it has neither. A cut that is not clean is never shown: a shot of one picture is then
    seen closer, with a slow move, one of a clip stays as it was filmed, and uncut says why. Nothing here stops a film."""
    from whatifs import storyfx as FX, storylift as LIFT
    x = ST.shots(st)[k - 1]; what = x.get("effect"); out = os.path.join(wd, f"c{k - 1}_laid.mp4"); now = clip
    if x.get("lifted"):
        try:
            if bad := next((y["what"] for y in x["lifted"] if LIFT.clear(y["what"], LIFT.words_of(st, y["of"]))), ""): raise LIFT.No(f"'{bad}': one sees through it")
            now = LIFT.over(x, clip, files, {y["of"]: next((p for p in (os.path.join(wd, f"sheet_{y['of']}.png"), _data(os.path.join("cast", _own_sheet({"id": y["of"]}).get("file") or "none"))) if os.path.isfile(p)), "") for y in x["lifted"] if isinstance(y["of"], str)}, secs, still, out, ep, tally, k)
        except Exception as e:
            uncut[k] = str(e)[:160] if isinstance(e, LIFT.No) else type(e).__name__; log(f"Short {ep}: shot {k} shows its picture without the thing that was to lie on it: {scrub(uncut[k])}", "WARN", ep)
            if still: now = LIFT.instead(files[k - 1], secs, k, out)
    if what:
        try: now = FX.slowed(now, secs, out) if what == "slow" else FX.over(now, what, out, secs)
        except Exception as e: log(f"Short {ep}: shot {k} goes without its {what} ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)
    if x.get("written"):
        try: now = FX.written(now, x["written"], out, secs)
        except Exception as e: log(f"Short {ep}: shot {k} goes without its written words ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)
    return now

FILM_STYLE = re.compile(r"(?:Character animation of a modern a|A)nimated feature film, movement from the (?:very )?first frame\. ")
def _first_clip(st, had, by, film, words, see, ep, tally):
    """((the first clip, what was said of it), a stranger's answer to it): one he does not understand is filmed once more with the reason in front of its order, when the film's money holds one more try; the new one is taken when it is whole and he
    understands it. It holds nothing: else the first stays, with a note (25 Dec 2026)."""
    from whatifs import stranger as STRG
    with cost_mark(MARK): one = STRG.first_clip(had[0], st, ep)
    if one["status"] != "missed": return had, one
    try:
        told = {"draw": f"Seen at the first look, large and clear, from beginning to end: {_stop(st['power'])}", "faults": []}; order = _again(FILM_STYLE.sub("", words(by[0], 1), 1), told)      # his reason takes the place of what the picture shows already: an order too long loses its end
        new = next(iter(film(by[0], [(1, order)]).get(1) or []), None)
        if new:
            by[0].booked("hero_clip"); said = see(1, new); tally["looked"] += 1; tally["again"] += 1
            with cost_mark(MARK): two = STRG.first_clip(new, st, ep) if not hard(said) else one
            if two["status"] == "named": return (new, said), two
    except Exception as e: log(f"Short {ep}: the first clip was not filmed once more ({scrub(e)[:120]})", "WARN", ep)
    log(f"Short {ep}: {one['why']}; it stays as it is", "WARN", ep); return had, one

def make(st, secs, ep, wd):
    """Every shot of the story as a file: {"clips": [path by shot], "pictures": [path by shot], "by_code": [shots], "bought", "machine_usd", "looked", "again", "soft", "stood_in": [the shots of SPARED], "uncut": {shot: why its lifted thing is not in it}, "find": where the sock lies (storyfind.paste), "heard": {shot: the second of its clip at which its deed is heard}}. secs = the seconds of each shot on the voice's own clock.
    Raises Held when a person has no sheet, when the first shot has no whole picture, when more than SPARED others have no whole picture or clip (a first shot whose clip stays faulty after its third try is moved from its own picture: L70), or when the last shot or a hero shot has no whole picture."""
    from PIL import Image
    from whatifs import shorts2 as SH2, storycut as CUT, storyfind as FIND, storygrade as GRADE, storylayer as LAY, storytake as TK
    if bad := LAY.missing(st): raise Held(bad)
    ST.marked(st, ep); seen_ = None; shots = ST.shots(st); n = len(shots); by = makers(ep, wd); os.makedirs(wd, exist_ok=True); zero = _waits(st, wd); tally = dict(zero[2]) if zero else {"looked": 0, "again": 0}
    try:
        refs = _pages(st, ep, wd, by, range(1, n + 1)); own = ST.pictures(st); see = lambda k, f: whole_run(f, look(f, st, k, refs.get(k), ep), ST.used(st, k, secs), lambda g: look(g, st, k, refs.get(k), ep), k, ep) if f.endswith(".mp4") else look(f, st, k, refs.get(k), ep)
        by[-1].home, by[-1].about = _keeper(st, ep, wd, secs), _about(st, ep, secs); gone, opens = {}, []; had, shot = paid(st, secs, wd); _unseen(st, secs, wd, had, shot, refs, see, ep, tally); had.update({1: zero[:2]} if zero else {}); had.update(_whole(st, wd)); _counted(by, st, ep, had, shot); c = _count(ep); whose, again = _paid_by(wd); c.update(by=whose if shot else "", anew=again, old=_old(wd)); hands = lambda: (c["by"], c["anew"]); draw = lambda ks, out: _drawn(st, ks, ep, by, refs, tally, out, had)
        was = set(own); SF.pieces(st, ep, wd, by); own = ST.pictures(st); pics = draw([k for k in own if k not in had], gone); pics.update({k: x for k, x in had.items() if k in own or k not in was})      # a picture laid from layers (_whole) is nobody's own and stays
        while more := SF.settle(st, ep, wd, pics, gone, secs, by=by): pics.update(draw(more, gone))      # a stage that failed: the shot's own picture
        SF.clips(st, ep); own = ST.pictures(st); _note_paid(st, wd, pics, shot, secs, hands()); other = _other_opening(st, _ways(st)) if 1 in gone else ""
        if other:      # the first shot opens the film the other way: its words stay, and its act and its end follow from every opening
            shots[0]["start"], opens = other, [1]
        if other or 1 in gone and _the_same(st, ep): no = {}; pics.update(draw([1], no)); gone = {k: why for k, why in gone.items() if k > 1} | no; _note_paid(st, wd, pics, shot, secs, hands())
        if ([k for k in pics if k not in had] or SF.new(ep)) and save(st, ep, wd) is False: raise Held(f"{SH2.WAITS}: what was paid for it cannot be kept right now, so no clip is bought")      # paid: kept at once, a job that is cut off before its clips leaves them to the next try (24 Dec 2026)
        stood = [k for k in range(1, n + 1) if ST.base(st, k) in gone]
        _spare(stood, gone, [k for k in range(1, n + 1) if k == n or shots[k - 1]["hero"]]); held = list(stood)      # the film's last picture and its great ones are never the shot before, nearer; without a clip alone they keep their own picture (below)
        files = []
        for k in range(1, n + 1):
            p = os.path.join(wd, f"f{k - 1}.png")
            files.append(p)
            if k in held: continue      # it goes on from the shot before it, below
            with Image.open(_laid(st, k, wd, pics[ST.base(st, k)][0])) as im: im.convert("RGB").save(p)
        must = [k for k in ST.filmed(st) if k not in stood]; rest = [k for k in range(1, n + 1) if k not in must + stood and not ST.turned(st, k) and not ST.laid(st, k) and not ST.staged(st, k) and not shots[k - 1].get("take")]; say = lambda m, k: clip_order(st, k)
        film = lambda m, want: {k: _back(v, ST.used(st, k, secs), ep) if shots[k - 1].get("reverse") else v for k, v in m.clips([(k, w, min(CLIP_MOST_S, ST.used(st, k, secs) + 0.2)) for k, w in want], {k: files[k - 1] for k, _w in want}).items()}
        done = {k: v for k, v in shot.items() if k not in stood}; no = {}; lack = lambda: [k for k in must if k not in done]; none = lambda: [k for k in lack() if "no maker gave" in no.get(k, "")]
        if by[:-1] and c["by"] in ("", by[0].name):      # the machine films everything in one start: a thing that moves by itself is better than one the code moves, and costs it two cents
            done.update(_rounds("clip", [k for k in must + rest if k not in done], by[:-1], film, say, see, ep, tally, must=False)); c["by"] = by[0].name if done else ""
        still = lambda: [k for k in no if no[k].startswith("a fault stays")]      # their clip came and is not whole; their own picture is
        def buy(): no.clear(); done.update(_rounds("clip", lack(), by[-1:], film, say, see, ep, tally, gone=no))
        def over(): done.clear(); by[-1].anew(); buy()
        if c["by"] and by[:-1] and c["by"] == by[0].name or c["by"] == "machine":      # ONE CLIP MAKER A FILM: what the machine left is moved by code when it is little, else every clip is bought
            if _many_spared(stood + lack()): over()
            else: no.update({k: f"the free machine gave no clip for shot {k}" for k in lack()})
        else: buy()
        if _many_spared(stood + list(no), still()) and none() and whose in by[-1].CLIPS and shot and not c["anew"]: over()      # its maker did not bring them yesterday and does not today
        if 1 in done and 1 not in shot and S("STORY_FIRST_CLIP_ON", bool): done[1], seen_ = _first_clip(st, done[1], [m for m in by if m.name == c["by"]] or by[-1:], film, say, see, ep, tally)
        _note_paid(st, wd, pics, done, secs, hands())
        if _many_spared(stood + list(no), still()) and none() and not c["anew"]:
            raise Held(f"{SH2.WAITS}: its clips did not all come: {_whys(no)}")
        if [k for k in done if k not in shot]: save(st, ep, wd)
        stood = sorted(stood + list(no))      # a clip that stays faulty: its own picture is whole, so that one is moved by code
        _spare(stood, {**gone, **no}, own=still())
        out, code, show, uncut, hid, heard = [], [], {}, {}, {}, {}; ends = {}      # ends: up to which second of its clip each shot was seen; show: a shot with something laid over it (_dressed) - the ones after it stand on the bare one
        for k in range(1, n + 1):
            p = os.path.join(wd, f"c{k - 1}.mp4")
            if k in held: _closer(out[-1] if k - 1 in done else files[k - 2], files[k - 1])
            if ST.turned(st, k): _replay(out[ST.turned(st, k) - 1], p, secs[ST.turned(st, k) - 1], secs[k - 1])
            elif shots[k - 1].get("take") and k not in held:
                x = shots[k - 1]; sec = secs[k - 1] / (2 if x.get("effect") == "slow" else 1); m = ST.owner(st, x["same"]) if x["take"] != "picture" else 0; src = out[m - 1] if m else None
                TK.taken(x, src, files[k - 1] if m else FIND.paste(st, k, files[k - 1], wd, ep, hid), p, sec, end=ends.get(x.get("same"), 0.0), k=k, ep=ep); code.append(k)
                ends[k] = ends.get(x["same"], 0.0) if x["take"] == "held" else (TK.begins(x["take"], sec, TK.length(src), ends.get(x["same"], 0.0)) if m else 0.0) + sec
            elif k in done:
                CUT.shown(st, k, done[k][0], secs[k - 1], shots[k - 1]["seconds"], p, _needs(st, k, secs), 1.0 if shots[k - 1].get("effect") == "slow" else QUICK)      # a slow one is not played faster first
                if not shots[k - 1].get("effect") and (h := _HEARD.get(_print(p))) is not None: heard[k] = h
            elif ST.laid(st, k) and k not in held: LAY.film(ST.laid(st, k), LAY.file(ST.laid(st, k)["ground"]) if ST.laid(st, k)["ground"] else pics[ST.base(st, k)][0], secs[k - 1] + 0.1, shots[k - 1]["seconds"] * (secs[k - 1] + 0.1) / secs[k - 1], p); code.append(k)
            elif ST.staged(st, k) and k not in held: SF.film(st, k, pics[ST.base(st, k)][0], secs[k - 1], p, ep, wd, files[k - 1]); code.append(k)
            else: moved(FIND.paste(st, k, files[k - 1], wd, ep, hid) if k not in held else files[k - 1], p, secs[k - 1] + 0.1, k); code.append(k)
            if (k in done or ST.turned(st, k)) and {"near", "flip", "light"} & set(shots[k - 1]): TK.taken(dict(shots[k - 1], take="again"), p, None, p, max(secs[k - 1], ST.used(st, k, secs)), k=k, ep=ep)      # its own clip, seen nearer, mirrored or in another light
            ends.setdefault(k, secs[k - 1]); out.append(p); show[k] = _dressed(st, k, p, files, secs[k - 1], k in code and shots[k - 1].get("take") not in ("on", "again"), wd, ep, tally, uncut) if k not in held else p
        ours = [k for k in range(1, n + 1) if not (ST.laid(st, k) or {}).get("ground")]; SF.graded(st, GRADE.film([show[k] for k in ours], [files[k - 1] for k in ours], wd))      # what lies on a ground of the desk's own has its colours already
        bought = len(by[-1].bought)
        soft = {k: said for k in range(1, n + 1) if (said := [a for got in (pics, done) if k in got for a, _b in got[k][1]["faults"]])}
    except Exception:
        c = _count(ep); _note_paid(st, wd, c["picture"], c["clip"], secs, (c["by"], c["anew"])) if c["picture"] else None      # whatever stops it: what is whole is kept for its next try (save)
        raise
    finally:
        for m in by: m.close()
    SF.noted(st, ep); usd = by[0].film.told if by[0].name == "machine" else 0.0
    log(f"Short {ep}: {len(own)} pictures and {len(done)} clips, {len(code)} shots moved by code; {tally['looked']} looks, {tally['again']} made again, {bought} bought, USD {usd:.2f} of the free machines" + (f"; {len(had) - bool(zero)} pictures and {len(shot)} clips from the try before" if shot or len(had) > bool(zero) else "") + (f"; {len(stood)} not whole after every try, mended from the shot before or its own picture: {_whys({**gone, **no})}" if stood else "") + ("; it opens the other way" if opens else ""), "WARN" if stood or opens else "INFO", ep)
    return {"clips": [show[k] for k in range(1, n + 1)], "pictures": files, "by_code": code, "bought": bought, "machine_usd": round(usd, 4), "soft": soft, "first_clip": seen_, "stood_in": sorted(opens + stood), "uncut": uncut, "find": hid, "heard": heard, **tally}
