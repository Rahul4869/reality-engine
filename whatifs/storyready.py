"""The story road: a picture that is about to move, lit so that its people stand out from their room; the words that join each order, and a free look by code. See docs/CURRENT/SYSTEM.md."""
# PICTURES THAT ARE ABOUT TO MOVE (24 Dec 2026, board S6), and a light that sets people off from their room (the same day: laid blind among frames of six cartoon channels' best Shorts, our people in a pale, evenly lit
# office were among the worst five; our picture of feet on a plain floor among the best five).
# with_(): what every order of a picture hears on top of the story's own words, added when the order goes out (as storytries.with_ does). storypics.picture_words stays as it is: what an earlier try paid for is known by those
# words (storypics.paid), and film 1's archive hangs on them.
# noted(): a free look by code at a picture that came home: does the large thing in it stand out, does it lie where the app covers nothing, are the eyes of a close-up large enough. It buys nothing and holds nothing: its words
# only join a second try that is made anyway.
from __future__ import annotations
import re, threading, zlib
from whatifs.core import log, scrub
from whatifs import storyclear as CLEAR, storyshort as ST

FREE = (0.10, 0.12, 0.82, 0.78)      # left, top, right, bottom: the part of the picture the app lays nothing over, in parts of it
STANDS_OUT, OF_EDGE = 20, 0.6        # so many of 255 between the thing and what is right behind it, along so much of its edge (24 Dec 2026: all 23 of our own pictures that were measured pass, the lowest 0.78, so it names only a picture in which nothing stands out)
SMALL = 0.02                         # a thing smaller than this part of the picture was not found at all
EYES = 38                            # so many dots of 180 lie between the two eyes of a close-up, on a phone's small picture

BEFORE = "It is the instant just before it happens"
STANDS = ": the body already leans into it, all the weight on one leg, the eyes already there."
RESTS = ": the body already leans into it, the eyes already there."
TILTS = ", the thing already tilting."
ON_LEGS = re.compile(r"\b(?:stands?|standing|walk\w*|tiptoe\w*|step\w*|run\w*|whole)\b", re.I)
REST = re.compile(r"\b(?:sits?|sitting|seated|lies|lying|asleep|sleep\w*|kneel\w*|bed|hang\w*|float\w*|fl(?:y|ies|ying)|curled|crouch\w*|swim\w*|waist|face of)\b", re.I)      # nobody here stands on a leg, or no leg is seen
STILL = re.compile(r"\b(?:nothing moves|stands? (?:quite |very |perfectly )?(?:still|frozen)|holds? (?:quite )?still|motionless)\b", re.I)      # the shot wants it still
TIPS = re.compile(r"\b(?:fall|tip|tilt|roll|slid|swing|lean|toppl|jump|hop|snap|drop|spin)\w*\b", re.I)
GOES = re.compile(r"\b(?:walk|run|step|jump|leap|fall|fl(?:y|ies)|roll|slid|rush|march|storm|climb|glid|chas|swim|ride|drive)\w*\b", re.I)
NEAR = re.compile(r"\b(?:close|near)\b", re.I)
WHOLE = re.compile(r"\b(?:whole|wide|far|high|from head to)\b", re.I)      # the story needs the whole body, or the place
DOWN = re.compile(r"\b(?:steeply|straight|right) (?:from )?(?:above|down)\b|\bvery high\b", re.I)      # only a floor lies behind
PLAIN = re.compile(r"\bplain\b(?! (?:[\w-]+ ){0,3}walls?)", re.I)
LAMP = re.compile(r"\b(?:lamps?|lamplight|lit (?:only )?by|candles?|moon|screen|cone of light|glow\w*|fire)\b", re.I)      # the scene has a light of its own
PLACE = re.compile(r"\b(?:(?P<air>high (?:above|over)|very high|sky|sea|clouds?)|(?P<out>bus stop|street|road|path|park|garden|river|(?:foot)?bridge|town|balcony|pond|lawn|hill|roofs?|fair|fountain|trees?|bench|step|gate|house)"
                   r"|(?P<room>rooms?|bedroom|bathroom|kitchen|office|hall(?:way)?|store|shop|bus|train|lift|classroom|library|gym|cafe|restaurant|meeting|desk))\b", re.I)      # what a place is: its first such word says it
STRONG = re.compile(r"(?<!pale )(?<!light )(?<!soft )\b(?:deep-)?(?:red|orange|yellow|blue|green|teal|turquoise|purple|violet|pink)\b(?! (?:\w+ )?(?:sky|trees?|grass|plants?|leaves))", re.I)
DARK = re.compile(r"\bdark (?!wood|blue|green|red)|\bwalls? of\b|\bglass\b", re.I)      # nobody sees a wall's colour there, or it has none
PALE = re.compile(r"\b(?:plain )?(?:warm )?(?:cream|white|beige|grey|pale(?: [\w-]+)?) walls?\b", re.I)
WALLS = {"RED": "brick-red", "YELLOW": "mustard-yellow", "BLUE": "deep-blue", "PURPLE": "plum-purple", "GREEN": "deep-green"}
WORN = re.compile(r"\b(?:RED|ORANGE|YELLOW|GOLD|BLUE|TEAL|PURPLE|VIOLET|GREEN)\b")      # our stories write the colour that matters in capitals
KIN = {"ORANGE": ("RED", "YELLOW"), "GOLD": ("YELLOW",), "TEAL": ("GREEN", "BLUE"), "VIOLET": ("PURPLE",)}
EVEN = "What is behind the people is a clear step darker or lighter than they are, never the same pale tone."
OUT_OF = "What acts stands out: light on dark, or dark on light."
SHADOW = "all shadows fall one way, a thin dark one where anything touches the floor."
ONE = "One thing alone has the strongest colour: the one this scene is about."


def _place(st, x): return next((p["words"] for p in st["places"] if p["id"] == x["place"]), "")
def _kind(place): m = PLACE.search(place); return m.lastgroup if m else ""

def behind(st, k):
    """Is there a room or a street behind the people of picture k? "room", "out", or "" = a plain floor, a plain ground, the sky, a thing alone, a part of a body."""
    x = ST.shots(st)[k - 1]; place = _place(st, x)
    if not x["figures"] or x.get("part") or PLAIN.search(place) or DOWN.search(x["camera"]): return ""
    kind = _kind(place); return kind if kind in ("room", "out") else ""

def wall(st, place):
    """The one strong colour of a room that has none: nobody of the story wears it, and it is the same in every room of the film: one room often stands in it under two names. "" = it has its own, or it is no room, or every colour is worn."""
    if _kind(place) != "room" or STRONG.search(PALE.sub("", place)) or DARK.search(place) or PLAIN.search(place): return ""
    words = " ".join([f.get("words", "") for f in st["figures"]] + [f"{x['start']} {x.get('wears') or ''}" for x in ST.shots(st)]); worn = set(WORN.findall(words)); worn |= {c for w in worn for c in KIN.get(w, ())}
    free = [c for c in WALLS if c not in worn]; return WALLS[free[zlib.crc32(str(st.get("id") or st["title"]).encode()) % len(free)]] if free else ""

def said(st, k, old=False):
    """(what stands right after the scene, the sentences that follow the order) for picture k. old: pictures of this film were paid for before there were such words, and their walls are seen beside this one."""
    x = ST.shots(st)[k - 1]; place, act, start = _place(st, x), x.get("act") or "", x["start"]; room, cover = behind(st, k), x["place"] == "COVER"
    if STILL.search(act): first = ""
    elif not x["figures"] or x.get("part"): first = BEFORE + (TILTS if TIPS.search(act) and not x["figures"] else ".")
    else: first = BEFORE + (STANDS if ON_LEGS.search(start) and not REST.search(start) and not NEAR.search(x["camera"]) else RESTS)
    own = LAMP.search(f"{start} {place}"); side = "" if own else ", the upper left"; more = []
    more.append(f"The light comes from ONE side{side}, with real shadow on the other side of faces and bodies; {SHADOW} {EVEN}" if room else f"One main light{' from the upper left' if side else ''}; {SHADOW} {OUT_OF}")
    if room and not cover and not x.get("bubble") and len(x["figures"]) < 3 and not WHOLE.search(f"{x['camera']} {start}"): more.append("Whoever acts fills two thirds of the height or more.")
    if room == "room" and not old and (c := wall(st, place)) and not PALE.search(place): more.append(f"The walls are {c}.")
    more.append(ONE)
    if not cover:
        if GOES.search(act) and not NEAR.search(x["camera"]): more.append("A quarter of the picture lies open on the side the movement goes to.")
        more.append(f"What this scene is about{f', {thing},' if (thing := CLEAR.word(x)) else ''} lies whole between a tenth and four fifths of the height; nothing that matters lies in the lowest fifth or at the right edge.")
        if room and not NEAR.search(x["camera"]): more.append("Three depths, the nearest one soft.")
    return first, more

def with_(words, st, k, most, old=False):
    """The words of picture k's order with all of that in it; a sentence for which there is no room is left out."""
    first, more = said(st, k, old); x = ST.shots(st)[k - 1]; place = _place(st, x); scene = str(x["start"]).strip(); c = "" if old else wall(st, place)
    if behind(st, k) == "room" and c and place in words: words = words.replace(place, PALE.sub(f"{c} walls", place))
    if first and scene in words and len(words) + 2 + len(first) <= most:
        a, b = words.split(scene, 1); dot = "" if scene[-1:] in ".!?" else "."; words = f"{a}{scene}{dot} {first}{b[1:] if dot and b[:1] == '.' else b}"
    for t in more:
        if len(words) + 1 + len(t) <= most: words = f"{words} {t}"
    return words


# ------------------------------------------------------------------ the free look
_ONE = threading.Lock(); _FACES = {}      # the face finder is one object, and pictures are looked at several at once
W, H = 90, 160

def _thing(im):
    """(the picture small, the mask of the large thing in it), found by its colours alone."""
    import cv2, numpy as np
    s = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); m = np.zeros((H, W), np.uint8); a, b = np.zeros((1, 65)), np.zeros((1, 65))
    if s.std() < 1: return s, m      # one flat colour
    cv2.grabCut(s, m, (3, 4, W - 6, H - 8), a, b, 4, cv2.GC_INIT_WITH_RECT)
    return s, cv2.morphologyEx(((m == 1) | (m == 3)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

def _edge(s, m):
    """The part of the thing's edge along which it is STANDS_OUT lighter or darker than what lies right behind it."""
    import cv2, numpy as np
    g = cv2.cvtColor(s, cv2.COLOR_BGR2LAB)[:, :, 0].astype(float); k = np.ones((3, 3), np.uint8); in_, out = m - cv2.erode(m, k, iterations=2), cv2.dilate(m, k, iterations=2) - m; d = []
    for y, x in zip(*np.nonzero(cv2.dilate(m, k) - m)):
        at = (slice(max(0, y - 3), y + 4), slice(max(0, x - 3), x + 4)); a, b = in_[at] > 0, out[at] > 0
        if a.any() and b.any(): d.append(abs(g[at][a].mean() - g[at][b].mean()))
    return float(np.mean(np.array(d) >= STANDS_OUT)) if d else 0.0

def _face(im):
    """How wide the largest face that looks at us is, in dots of 180; 0 = none was found (a turned one is not)."""
    import cv2, os
    g = cv2.cvtColor(cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    with _ONE:
        f = _FACES.get("f") or _FACES.setdefault("f", cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml")))
        return max((int(w) for _x, _y, w, _h in f.detectMultiScale(g, 1.08, 4, minSize=(60, 60))), default=0) / 2

def wrong(path, close=False):
    """{what does not hold: the sentence for the next try} of one picture. close: a face near us is the picture."""
    import cv2, numpy as np
    im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR); out = {}
    if im is None: return out
    s, m = _thing(im); area = float(m.mean())
    if area < SMALL or _edge(s, m) < OF_EDGE: out["light"] = "What acts is clearly lighter or clearly darker than all that is right behind it"
    if area >= SMALL:
        ys, xs = np.nonzero(m); x, y = xs.mean() / W, ys.mean() / H
        if not (FREE[0] <= x <= FREE[2] and FREE[1] <= y <= FREE[3]): out["place"] = "What acts lies in the middle of the picture, higher than the lowest fifth"
    if close and 0 < (w := _face(im)) * 0.45 < EYES: out["eyes"] = "The face is much nearer, both eyes large and clear"      # the eyes of such a face lie 0.45 of its width apart
    return out

def noted(look, path, st, k):
    """The look's answer with what code saw on top: "ready" names it, "draw" asks for it, and both are read only where a second try is made anyway. A look that found no fault buys no second picture."""
    if path.endswith(".mp4"): return look
    x = ST.shots(st)[k - 1]
    try: bad = wrong(path, close=bool(x["figures"]) and not x.get("part") and bool(re.search(r"\bclose\b", x["camera"].split(",")[0], re.I)))
    except Exception as e: log(f"the free look at a picture did not work ({scrub(e)[:100]}): nothing is said of it", "WARN"); return look
    return dict(look, ready=sorted(bad), draw=" ".join(t for t in (_stop(look.get("draw")), *(f"{w}." for w in bad.values())) if t)) if bad else look

def _stop(t): t = str(t or "").strip(); return t if not t or t[-1] in ".!?" else t + "."
