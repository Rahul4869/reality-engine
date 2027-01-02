"""FLOW: one painting with everybody in it becomes one unbroken scene of whole-body action, for the film and for its Short. See docs/CURRENT/SYSTEM.md."""
# A film of cut-out figures over grounds, a new small clip every two or three seconds, looks like stitched pieces (seen and dropped, 30 Dec 2026). Here code cuts the voice into scenes of 3 to 5 seconds (what is bought for the opening: 6 to 7.6) at the
# ends of its lines, one director says what the first picture of each shows and what happens in it, word by word; every first picture is one field of a painted sheet, and the month's machine plays it on in one go.
# The painted road carries it as it is: a scene is one shot with one whole painting in it (paintplan), its sheet a place sheet with moment true (paintbuy), its clip a view's clip (paintalive).
# What can pass (an answer lost, a store or a writer away, money) makes the film wait with what is paid kept; only a voice without lines or times takes the older road, and that film stays private.
import copy, datetime as dt, hashlib, json, math, os, re

from whatifs.core import OUR_FAULTS, GoogleSignInDead, S, iso, log, now_utc, our_fault, parse_iso, scrub, store

LEAST_S, BEST_S, MOST_S = 3.0, 4.7, 5.0      # a scene of the month's machine: past four seconds, and at a second event, its people vanish or change (forty clips looked at, 30 Dec 2026)
LONG_LEAST, LONG_BEST, LONG_MOST, OPEN_S, OPEN_MOST = 6.0, 6.9, 7.6, 15.0, 2      # ... and one that opens the film and is bought (paintalive.GREAT_SCENE); two of them, so that each surely has its bought clip and none is stretched from the month's machine (order 9, 1 Jan 2027)
WHOLE_S = 6.0             # words without a stop are one scene up to here: five seconds of the machine, played a little slower, and never a cut in the middle of what is said
PART = 30                 # scenes a question: a longer answer is cut off
OWN_BEST, OWN_PART = (5.6, 3.5, 6.5), 32      # our own movement alone (paintalive.own_only): the seconds one painting carries (cell PAINT_SECONDS: the number tried, its bounds), for code makes two to four quick shots out of it; and 32 scenes a question, so that 94 scenes are three questions and not four
PAINTED_LEAST = 0.4       # so many of the scenes have a painting of their own, or the film does not flow
STEPS_MOST, STEPS_LONG, HITS_MOST = 2, 3, 4
ORDER_MOST = 7800         # letters of one order to the painter
CAST, CASTS_MOST = "flow_cast_", 2      # the people of the film whole, four a sheet: the reference of every other sheet
TOLD_DAYS = 2             # a film that waits this long for its flowing scenes is told him, once
from whatifs.tellkind import LOOK, LOOK_LOVE      # the one look of every kind; lovers' lids for a love film alone
NONE = "No text, no letters, no frame, no logo, no drawn movement lines."      # white shake lines painted round a tray moved on as lines in the air (1 Jan 2027)
SIGNED = "No lettering but the words in quotes, on their own thing; no frame, no logo, no drawn movement lines."      # 2 Jan 2027: a rule of the story stands on a thing of its world
SIGN = re.compile(r"(?<![A-Za-z])'[A-Z0-9]+[!?]?(?: [A-Z0-9]+[!?]?){0,2}'(?![A-Za-z])")      # ... one to three words in capitals, as the director writes them
NONE_KEY = "No text, no letters, no frame, no logo."      # job 120: NONE as a sheet's order key counts it (paintbuy.order_key): a sheet painted or ordered before its last words is still the same sheet
DEED = ("THE DEED COMES FIRST: what the field says somebody does, hangs from, falls to, throws or holds is seen at one look, whole and unmistakable, even without a word; if somebody hangs, his feet are over nothing "
        "and what carries him is seen holding him. Then the danger: how high, how deep, how close it is.")      # part N, every scene sheet
SPOTS = {"grid": ("top left", "top right", "bottom left", "bottom right"), "row": ("far left", "second from the left", "third from the left", "far right"),
         "row6": ("first from the left", "second from the left", "third from the left", "fourth from the left", "fifth from the left", "sixth from the left")}
WIDE = re.compile(r"\b(wide|whole|far)\b", re.I)      # a view that says so itself is left
SIZES = ("from very far, the whole place over them", "whole bodies, filling the height", "from the knees up, close")
AFAR = re.compile(r"\b(very far|very wide|from far|far away|distant|wide shot|long shot|bird'?s[- ]eye)\b", re.I)
SIDES = ("from the front", "from the left side", "from the right side", "from low down, looking up", "from high up, looking down", "half from the side")
CHILD = re.compile(r"\b(child|children|kid|boy|girl|baby|toddler|schoolboy|schoolgirl|little (?:brother|sister|son|daughter)|(?:[1-9]|1[0-7])[- ]years?[- ]old|teenager)\b", re.I)
EYES = ("drawer", "acting", "motion", "camera", "light")      # the lessons that are about what is seen: the film's own eyes (drawer) and the crafts
CLOSED = "all of it thick, closed and long, with long sleeves and long trousers"

DIRECTOR = "You are the director of the most watched animated films. You see a story as a few great unbroken pictures in which every body tells it. Answer with JSON only."
ORDER = """THE SCENES OF A FLOWING FILM. Each scene of the story is ONE painting that comes alive as ONE unbroken shot.
PEOPLE. "people": all who are seen: {"name": as the lines call them, "called": how a stranger points them out (the tall woman in the blue coat), "look": age, build, skin tone, head, hair if any, what they carry, "clothes": of their first scene, neck to shoes, each with its colour, closed, "child": true or false, "creature": true for a non-human}. A stranger tells any two of them apart at a glance by colour and shape. Whoever does the same work in another place is another person: the captain of a second ship, the guard of the next gate has his own name, face and clothes. A god, king, monster, legend or machine of wonder is made of and dressed in what its name promises, at its greatest. Grown-ups look grown up, attractive, well dressed. A child is warmly dressed, long sleeves, long trousers.
Each scene:
"place": where, hour, weather, its one light and colour (warm while all is well, cold in danger); a place seen again keeps its words; each scene there puts in "now" its new light, what broke or was left. The greatest place these words can happen in, never a bare room where the story has a world.
"who": all in it by name, at most four.
"wears": only where somebody first looks different: {"name": all they wear and carry from now on}, same words later. What the story takes, gives or breaks stays changed.
"changes": only where a thing is gone or changed for good: {"the moon": "gone from the sky"}.
"under": what their feet stand on; "" only where all swim.
Whatever falls or flies through a picture is a thing known at one look.
"view": how near, which side; nearer or farther than the scene before; in one place, a new side too. Faces are seen: nobody from behind; before a turn, half turned. Close when an eye or a hand decides; wide when the size is the news, with a person or a door beside it; the mighty from below. Told distances never change.
"first": the painting, in 3 or 4 sentences: where each stands, how large and which way turned, what each face shows and looks at, and each body just BEFORE the deed: arm drawn back, foot lifted, rock already tilting. But in Scene 1, where a stranger stays or leaves, and in a great moment (marked "height"), the first picture stands IN the deed as it breaks loose; a great moment's quiet run-up is the scene before. Nothing is held over a head, or painted stopped in mid-air, thrown or hanging. An ending where it began repaints the first picture, visibly changed. Paint its first line: no later gift or turn. Who sat or lay still does. A posture holds till words move it.
"goes": ONE deed: one step, or a second: what the first does to others (a scene marked "long": up to three). Each step {"on": the word it falls on, as spoken, "does": 1 or 2 sentences}; the first has "on": "" and starts from "first". It tells the words with the sound off, the named seen on their word, that very thing painted: a whole body does something large and clear, with weight: who moves which part which way, how a face changes when the feeling does, and that feeling by its name, how whoever it happens to takes it in his own way, others keep standing, and what hair and cloth (a moment late), things and the ground do in answer. First a short pull the other way, the deed, a little too far, settled; what is heavy starts slowly and cannot stop; what is struck gives way at once. Yet the strongest is the quietest: one finger, a set jaw, the fear is in the others; a mighty foe, losing, loses that face step by step: smile, doubt, rage, fear, begging. And many never move as one: one sees it first, it runs through the rest; eyes lead, head follows, hands last. Light changes on the deed. Name only what is seen: what you name is painted, even after "no", "not" or "like". Name people here as in "called", never by name.
"close": true where two touch, hand or take something.
An ordinary scene counts as much: in it too a body fights, struggles or gives in.
"hits": 1 to 3 loudest sounds, each {"on": the word it is heard on, "what": one of SOUNDS}.
Show thought, feeling, rule in deeds; where words hide one, the body betrays it. A wonder: it happens, the empty place, the impossible. Each line that lays out a place or plan has its own picture, as "seen" plans it: a new angle, a deed; never one face. Scenes join mid-movement, same way and speed till something seen turns it, each on his own side. A seen hand, door or fall opens new places. No lettering but one rule of the story, once, on a sign, note or clock: three words at most, 'IN CAPITALS'.
%sAnswer: {"people": [...], "scenes": [{"n": 1, "place": "...", "now": "", "who": ["..."], "wears": {}, "changes": {}, "under": "", "view": "...", "first": "...", "goes": [{"on": "", "does": "..."}], "close": false, "hits": [{"on": "...", "what": "..."}]}]}, every scene below, in order."""

OPENING = "the film's first picture: who sees it stays or swipes away"      # marked "height": painted inside its deed, not before it

POWER = """THE POWER IS SEEN. In this film somebody has a power. Beside "people" and "scenes" the answer has "power_look": {"what": the one form in which the eye sees it every time (what comes out of whom, how it travels, what it leaves on whoever it hits), "colour": one colour that nothing else in the film has}. Every scene in which the power works also has "power": "great", "small" or "fails", and shows it in its first picture and in its steps: where it comes from, its way, the moment it hits, and what it does to the body of whoever is hit. It is huge in a great moment, small and quiet on an ordinary day, and when it fails it is seen to break, miss or go out. A moment before it breaks loose, cloth, hair and dust are drawn toward it.
"""


VIEW = '"view": how near, which side; nearer or farther than the scene before; in one place, a new side too.'
FAVOURED = '"view": distance, side (often %s); nearer or farther than the last scene.'      # another favoured side each film, in no more words


FIGHT = "An ordinary scene counts as much: in it too a body fights, struggles or gives in."


OWN_WAY = {"UNCANNY": (("The greatest place these words can happen in, never a bare room where the story has a world.", "It is where these words happen, still and ordinary, as this kind shows it."),
                                          ("something large and clear, with weight", "something small and clear, slowly"))}
WINS = " Where they differ, the kind's way wins."
NOW, NOW_MOST = " Now: ", 160      # a place seen again: its first words, then what is different there this time (K57)
PLACE_AGAIN = 'a place seen again keeps its words; each scene there puts in "now" its new light, what broke or was left.'
OWN_WAY["TIME"] = ((PLACE_AGAIN, 'a place seen again keeps its words, but for the light.'), ('"now": "", ', ""))      # a time film's then and now differ: every scene says its place whole, as before


def of_order(order, notes):
    """The director's order for a quiet kind (tellkind.MOVES) asks for its movement, not for a fight; every other film's stays word for word."""
    from whatifs import tellkind as TK
    m = re.search(r"THIS FILM'S KIND: ([A-Z]+)", notes or ""); kind = m[1] if m else ""; k = TK.MOVES.get(kind)
    if not k: return order
    for old, new in OWN_WAY.get(kind, ()): order = order.replace(old, new)
    return order.replace(FIGHT, f"An ordinary scene counts as much: bodies move {k[1]}.{WINS}")


def of_kind(sheets, paper):
    """tellkind.on_sheets, and a quiet kind's series is named for what it is."""
    from whatifs import tellkind as TK
    TK.on_sheets(sheets, paper); k = TK.MOVES.get(TK.of(paper))
    for s in sheets if k else []: s["series"] = re.sub(r"^an animated | (?:film|drama)$", "", k[0])
    return sheets


OWN_ASKS = (      # what the director's order says otherwise where code makes the film's shots out of its paintings: a deed that no machine plays on must stand in the painting itself, and the painting must bear being looked at from near
    ("Each scene of the story is ONE painting that comes alive as ONE unbroken shot.",
     "Each scene of the story is ONE painting, shown in two to four quick shots: the whole, near who acts, then a face, a hand or what the deed does to the others."),
    ('each body just BEFORE the deed: arm drawn back, foot lifted, rock already tilting. But in Scene 1, where a stranger stays or leaves, and in a great moment (marked "height"), the first picture stands IN the deed as it breaks loose; a great moment\'s quiet run-up is the scene before.',
     'each body IN the deed at its greatest second, arm at full swing; what it does to the others shows too; who matters clear of the rest, face and hands whole. A great moment\'s quiet run-up is the scene before.'),
)


def asked(power=False):
    from whatifs import paintalive as PA
    order = ORDER
    for old, new in OWN_ASKS if PA.own_only() else (): order = order.replace(old, new)
    return order % (POWER if power else "")


def power_seen(look):
    """The power's one look, the same words in every order; "" = a film without one."""
    return f"THE POWER, in this one form and colour wherever it is at work: {look['what']}, {look['colour']}." if isinstance(look, dict) and look.get("what") else ""


def on():
    """The cell, and that paintings may come alive at all: a scene that stands still for seven seconds is no scene."""
    try:
        from whatifs import paintalive as PA
        return bool(S("PAINT_FLOW_ON", bool)) and PA.on()
    except Exception: return False


def of(script): return ((script or {}).get("painted") or {}).get("flow") if isinstance(script, dict) and isinstance((script.get("painted") or {}), dict) else None


def _t(x, most=0):
    t = " ".join(str(x or "").split()); return t if not most or len(t) <= most else t[:most].rsplit(" ", 1)[0]


def as_first(place):
    """A place without what is different there this time: two visits are one place (sides, borrowed paintings)."""
    return str(place or "").partition(NOW)[0]


def _now(x):
    t = _t(x, NOW_MOST) if isinstance(x, str) else ""; return "" if t.casefold().rstrip(".") in ("none", "no change", "nothing", "unchanged", "as before", "same") else t


# ------------------------------------------------------------------ the scenes, cut by code
GLUED = frozenset("a an the this that these those my your his her its our their of to by in on at from with into onto over under through for as is are was were be been has have had will would can could must not no very great big small more most every each one two three and or but so if when while who which".split())      # words after which nothing may be cut: the next one belongs to them
JOINS = {"and", "but", "or", "so", "then", "until", "while", "when", "because", "before", "after", "as", "where", "which"}      # words before which a voice may be parted


NATURAL, EACH = .15, 2.0      # 2 Jan 2027, where code makes the shots: so much of the pull to the one best length is left for a scene that ends with its sentence, and so much one scene more costs: eight stories get as many paintings as before, or up to three fewer


def lengths():
    """still_lengths(), or the longer ones of a film whose people act (acting.longer): an action and its sentence need time."""
    from whatifs import acting as AC
    return AC.longer(still_lengths()) if AC.on() else still_lengths()


def still_lengths():
    """(least, best, most, the most of words without a stop): the seconds of one scene, which is one painting. A bought or machine's clip sets them; where code makes the shots out of the paintings (paintalive.own_only), the cell PAINT_SECONDS does."""
    from whatifs import paintalive as PA
    if not PA.own_only(): return LEAST_S, BEST_S, MOST_S, WHOLE_S
    tried, least, most = OWN_BEST
    try: best = S("PAINT_SECONDS", float)
    except Exception: best = tried
    best = best if isinstance(best, (int, float)) and least <= best <= most else tried
    return max(LEAST_S, round(best - 1.6, 2)), best, round(best + .9, 2), round(best + 1.4, 2)


def best_s(): return lengths()[1]


def part_n():
    from whatifs import paintalive as PA
    return max(PART, OWN_PART) if PA.own_only() else PART


def asks_n(scenes): return math.ceil(scenes / part_n())


def scenes_n(sec=None):
    """So many scenes, each with a painting of its own, a film of so many seconds is reckoned with."""
    from whatifs import comicfilm as CF
    return math.ceil(float(sec or CF.ORDER_S[1]) / best_s())


def _pieces(a, b, words):
    """A stretch longer than one clip in parts of about the same length: at a sentence's end where there is one, else at a comma, else before a joining word, else between two words."""
    LEAST_S, _best, MOST_S, WHOLE_S = lengths(); out, left = [], a; n = max(1, math.ceil((b - a) / MOST_S - 1e-6)) if b - a > WHOLE_S else 1
    for k in range(n, 1, -1):
        want = left + (b - left) / k; lo, hi = max(left + .5, b - (k - 1) * MOST_S), min(left + MOST_S, b - .5); best = None
        for w, z in zip(words, words[1:]):
            t = float(z["t0"]); said = str(w.get("w") or "").rstrip("\"')")
            if not lo - 1e-6 <= t <= hi + 1e-6: continue
            cost = abs(t - want) + 3 * max(0, LEAST_S - .5 - (t - left), LEAST_S - .5 - (b - t) / (k - 1)) + (0 if said.endswith((".", "!", "?")) else 1.2 if said.endswith((",", ";", ":")) else 1.6 if str(z.get("w") or "").casefold() in JOINS else 3)
            if best is None or cost < best[0]: best = (cost, t)
        t = best[1] if best else None
        if t is None:      # no word begins within one clip's reach: the word start nearest the wanted second; where a word stands there and none begins, no cut
            starts = [float(z["t0"]) for z in words if left + .5 <= float(z["t0"]) <= b - .5]; t = min(starts, key=lambda s: abs(s - want)) if starts else min(hi, max(lo, want))
            if not starts and any(float(w["t0"]) < t < float(w.get("t1") or w["t0"]) for w in words): continue
        t = round(t, 3); out.append((left, t)); left = t
    return out + [(left, b)]


def cut(rows, times, clock=None, long=0):
    """The film in scenes: [{"n", "lines": [1-based], "t0", "t1", "secs"}], without a gap. A scene ends at a line's end; inside a line (at a sentence, else a comma, else a joining word) only where
    the line is too long for one clip, or a scene under three seconds would be left. long = so many scenes at the
    beginning may be long ones (they are bought). A great moment begins its own scene: its run-up belongs to the one before.
    A scene that ends where a sentence ends keeps its natural length: between the least and the most of one painting its length costs next to nothing (NATURAL), so that no two scenes need be alike."""
    from whatifs import paintalive as PA
    ours = PA.own_only()
    LEAST_S, BEST_S, MOST_S, WHOLE_S = lengths(); W = (clock or {}).get("words") or [] if isinstance(clock, dict) else []; L = (clock or {}).get("lines") or [] if isinstance(clock, dict) else []; atoms = []
    early = []      # lines too short to be heard, before the first that is: they go with it
    for i, (a, b) in enumerate(times):
        a, b = float(a), float(b)
        if b - a < .05:
            if atoms: atoms[-1]["also"] = atoms[-1].get("also", []) + [i]
            else: early.append(i)
            continue
        mine = []
        if i < len(L):
            try: f, z = int(L[i].get("first")), int(L[i].get("last")); mine = [w for w in W[f:z + 1] if isinstance(w.get("t0"), (int, float))] if 0 <= f <= z else []
            except (TypeError, ValueError): mine = []
        line_txt = str(mine[-1].get("w") or "") if mine else (str(rows[i].get("say") or "") if i < len(rows) and isinstance(rows[i], dict) else "")
        line_sent = line_txt.rstrip(" \"')").endswith((".", "!", "?")) or not line_txt.strip()
        glued = {float(z["t0"]) for w, z in zip(mine, mine[1:]) if str(w.get("w") or "").casefold() in GLUED}; stops = {float(z["t0"]): str(w.get("w") or "").rstrip("\"')")[-1:] for w, z in zip(mine, mine[1:]) if a + .5 < float(z["t0"]) < b - .5}; joins = {float(z["t0"]) for z in mine if str(z.get("w") or "").casefold() in JOINS}; points = [a] + sorted(stops) + [b]
        parts = [p for x, y in zip(points, points[1:]) for p in _pieces(x, y, [w for w in mine if x - 1e-6 <= float(w["t0"]) < y])]
        atoms += [{"line": i, "t0": round(x, 3), "t1": round(y, 3), "sent": line_sent if k == len(parts) - 1 else stops.get(y, "x") in ".!?", "cost": 0 if k == len(parts) - 1 else (0 if stops.get(y, "?") in ".!?" else .3 if stops.get(y, "?") in ",;:" else 9 if y in glued else .6 if y in joins else 2)} for k, (x, y) in enumerate(parts)]
    if not atoms: return []
    if early: atoms[0]["also"] = early + atoms[0].get("also", [])
    place = lambda i: _t(rows[i].get("place") if i < len(rows) and isinstance(rows[i], dict) else "").casefold()
    great = lambda i: i < len(rows) and isinstance(rows[i], dict) and bool(rows[i].get("climax") or rows[i].get("strike"))
    best = [(0.0, 0)]; opens = min(OPEN_S, (long - 1) * LONG_BEST + .1) if long > 0 else -1.0; kind = lambda t0: (LONG_LEAST, LONG_BEST, LONG_MOST, .12) if t0 < opens else (LEAST_S, BEST_S, MOST_S, .6)
    for k in range(1, len(atoms) + 1):
        got = None
        for j in range(k - 1, -1, -1):
            secs = atoms[k - 1]["t1"] - atoms[j]["t0"]
            if secs > max(LONG_MOST, MOST_S) + 1e-6 and j < k - 1: break
            least, good, most, dear = kind(atoms[j]["t0"])
            if secs > most + 1e-6 and j < k - 1: continue
            part = atoms[j:k]
            cost = best[j][0] + (EACH if ours else .4) + (NATURAL if ours and part[-1]["sent"] and least - 1e-6 <= secs <= most + 1e-6 else 1) * dear * (secs - good) ** 2 + (10 + 6 * (least - secs) if secs < least - 1e-6 else 0) + part[-1]["cost"]
            cost += 4 * any(great(y["line"]) and not great(x["line"]) for x, y in zip(part, part[1:])) + 3 * sum(place(x["line"]) != place(y["line"]) for x, y in zip(part, part[1:]))
            if got is None or cost < got[0]: got = (cost, j)
        best.append(got)
    ends, k = [], len(atoms)
    while k: ends.append((best[k][1], k)); k = best[k][1]
    out = []
    for n, (j, k) in enumerate(reversed(ends)):
        part = atoms[j:k]; t0 = out[-1]["t1"] if out else 0.0; t1 = max(t0, part[-1]["t1"])      # without a gap: every word has one scene
        out.append({"n": n + 1, "lines": sorted({x["line"] + 1 for x in part} | {i + 1 for x in part for i in x.get("also", [])}), "t0": t0, "t1": t1, "secs": round(t1 - t0, 3), **({"long": True} if t1 - t0 > WHOLE_S + 1e-6 else {})})
    return out


def said(scene, rows, clock):
    """The words of a scene with the film second each begins: [(word, second)]."""
    W = (clock or {}).get("words") or [] if isinstance(clock, dict) else []
    got = [(str(w.get("w") or ""), float(w["t0"])) for w in W if isinstance(w.get("t0"), (int, float)) and scene["t0"] <= round(float(w["t0"]), 3) < scene["t1"]]
    if got or W: return got
    text = " ".join(str(rows[i - 1].get("say") or "") for i in scene["lines"] if i <= len(rows)).split(); n = max(1, len(text)); return [(w, scene["t0"] + scene["secs"] * k / n) for k, w in enumerate(text)]


# The thing a sentence turns on stands in its painting, with an empty screen or dial: our own movement writes the number and turns the hands (whatifs/greatdeeds.py). {what: (how it is said, how it is painted)}
THINGS = {"phone": (r"phones?|smartphones?|cellphones?", "the phone, held up large and turned to us, its screen one plain bright green"), "clock": (r"clocks?|clockface", "the clock, large and facing us, its round face plain and white"),
          "watch": (r"(?<=his )watch|(?<=her )watch|(?<=your )watch|(?<=my )watch|(?<=their )watch|wristwatch|stopwatch", "the watch, held close and turned to us, its round face plain and white"),
          "screen": (r"screens?|displays?|monitors?", "the screen, large and facing us, one plain bright blue"), "gauge": (r"gauges?|meters?|thermometers?|speedometers?|dials?|scoreboards?|countdowns?|timers?", "the dial, large and facing us, its face plain and bright"), "battery": (r"batter(?:y|ies)", "the battery, large and facing us, its window one plain bright green")}
CHANGES = re.compile(r"\b(?:percent|per cent|\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|hundred|thousand|million|charg\w+|full|empty|minutes?|seconds?|hours?|midnight|noon|o'clock|tick\w*|stop(?:s|ped)?|count\w*|needle|reads?|read|show(?:s|ed)|drop(?:s|ped)|climb(?:s|ed)|r[ao]n out|runs out|backwards?)\b", re.I)


def named_thing(spoken, seen):
    """("phone", how it is painted, was it in the picture already) where the words of a scene turn on a thing that changes, else None. Asked before a painting is ordered, so that it costs nothing."""
    text = " ".join(str(w[0]) for w in spoken)
    if not CHANGES.search(text): return None
    for what, (said_as, how) in THINGS.items():
        if re.search(rf"\b(?:{said_as})\b", text, re.I): return what, how, bool(re.search(rf"\b(?:{said_as}|{what})\b", seen, re.I))
    return None


LANDS_AHEAD_S = .5      # a deed of its own begins so long before it comes down
def landing(scene, rows, clock):
    """{"word", "at"}: the last word of the scene's line of a strike or the climax, and the scene's second at which the voice has said it; None = no such line ends in this scene, or there is no voice yet."""
    L, W = ((clock or {}).get(k) or [] for k in ("lines", "words")) if isinstance(clock, dict) else ([], [])
    for i in sorted(scene["lines"], reverse=True):
        row = rows[i - 1] if 0 < i <= len(rows) and isinstance(rows[i - 1], dict) else {}
        if not (row.get("strike") or row.get("climax")) or not 0 < i <= len(L): continue
        try: w = W[int(L[i - 1]["last"])]; at = float(w["t1"]) - scene["t0"]
        except (KeyError, IndexError, TypeError, ValueError): continue
        if str(w.get("w") or "").strip() and .5 <= at <= scene["secs"] - .1 and int(L[i - 1]["last"]) >= int(L[i - 1].get("first") or 0): return {"word": str(w["w"]).strip(" .,!?;:\"'"), "at": round(at, 2)}
    return None


def _bare(w): return re.sub(r"[^a-z0-9]", "", str(w or "").casefold())


def _second(word, spoken, after, scene):
    """The second within the scene on which this word begins, never before the step before it; None = it is not spoken here."""
    want = [_bare(w) for w in str(word or "").split() if _bare(w)]
    if not want: return None
    at = [t - scene["t0"] for (w, t) in spoken if _bare(w) == want[0]] or [t - scene["t0"] for (w, t) in spoken if _bare(w) in want]
    late = [t for t in at if t >= after - .05]; return max(0.0, round((late or at)[0], 2)) if at else None


# ------------------------------------------------------------------ the director's answer
def _long(clothes):
    """A child's clothes without a bare arm or leg in them."""
    t = clothes
    for a, b in ((r"\bshorts\b", "long trousers"), (r"\bshort[- ]sleeved\b|\bsleeveless\b", "long-sleeved"), (r"\b(?:t-?shirt|vest|tank top|singlet)\b", "long-sleeved shirt"), (r"\b(?:swim\w*|bathing suit|bikini|pyjamas?|pajamas?|nightgown|nightshirt)\b", "long closed coat"), (r"\b(skirt|dress)\b", r"long \1 over thick leggings"), (r"\b(open|short|bare\w*)\s+", "")): t = re.sub(a, b, t, flags=re.I)
    return re.sub(r"\blong long\b", "long", t)


CREATURE = re.compile(r"(?:creature|animal|beast|monster|dragon|dog|hound|puppy|cat|kitten|horse|donkey|mule|bird|owl|crow|raven|eagle|hawk|gull|parrot|swan|goose|duck|hen|rooster|fish|shark|dolphin|seal|whale|octopus|crab|bear|wolf|fox|lion|tiger|leopard|panther|goat|sheep|cow|bull|ox|pig|deer|stag|moose|camel|elephant|monkey|ape|mouse|rat|rabbit|hare|squirrel|badger|otter|hedgehog|snake|serpent|lizard|frog|toad|turtle|spider|bee|moth|robot|ghost)s?", re.I)


_POINTED = re.compile(r",|\b(?:in|with|who|whose|that|which|wearing|of|on|at|from|by|near|under|beside|behind|and|holding|carrying|lying|sitting|standing|running|flying)\b", re.I)


def creature(called):
    """The word that is pointed at decides: "the man in the bear coat" is a man, "the lean grey hound" a hound."""
    head = _POINTED.split(called)[0].split()
    return bool(head) and bool(CREATURE.fullmatch(head[-1].split("-")[-1].strip(".!'\"")))
HAIR = re.compile(r"\b(hair\w*|beard\w*|braids?|curls?|ponytail|pigtails?|moustache|mane|fringe)\b", re.I)


def plainly(called): return re.sub(r"\bround-headed ", "", called)


def hairless(text, who):
    """An order draws what it names: where nobody in the scene has hair, no word of it stands in what they do (it grew on bald heads in 7 of 10 clips, 30 Dec 2026)."""
    if any(HAIR.search(re.sub(r"\b(?:no|without|hair only)\b[^,;.]*", "", str(x.get("look")))) for x in who): return text
    return re.sub(r"\bhair\b", "clothes", re.sub(r",\s*hair\b(?=\s*(?:,|and\b))|\bhair\s*(?:,|and\b)\s*|\s*(?:,|\band)\s+hair\b", "", text, flags=re.I), flags=re.I)


def _closed_up(clothes):
    """A child's outfit, long and closed whatever was answered."""
    c = _long(clothes)
    if re.search(r"\blong", c, re.I) and re.search(r"\bclosed\b", c, re.I) and re.search(r"trousers|leggings|jeans", c, re.I): return c
    return f"{c}, {CLOSED}".lstrip(", ")


def _wears(raw, who, names, people):
    """{name: the outfit from this scene on}, for people of this scene only; anything wrong or empty is left out."""
    out, by = {}, {x["name"]: x for x in people}
    for w, c in raw.items() if isinstance(raw, dict) else []:
        got = names.get(_t(w).casefold()) or []; name = got[0] if len(got) == 1 else None; c = _t(c, 320).rstrip(". ") if isinstance(c, str) else ""
        if name in who and name in by and len(c) > 3: out[name] = _closed_up(c) if by[name].get("child") else c
    return out


def dress(scenes, people):
    """What is worn is carried on from the scene that says so, in story order: each scene's "worn" holds those of its people who no longer wear the first outfit."""
    first, now = {x["name"]: x["clothes"].casefold() for x in people}, {}
    for s in scenes:
        now.update(s.get("wears") or {})
        w = {n: now[n] for n in s.get("who") or [] if n in now and now[n].casefold() != first.get(n)}
        if w: s["worn"] = w
        else: s.pop("worn", None)
    return follow(scenes)


STATE_MOST = 420      # letters of what has changed that one picture's order carries


def things(scenes):
    """K86: the small table of what has changed for good: [(thing, from scene, state)], in story order."""
    return [(k, s.get("n"), v) for s in scenes for k, v in (s.get("changes") or {}).items()]


def follow(scenes):
    """Each scene's "state": how the things changed in EARLIER scenes stand as its first picture is painted."""
    now = {}
    for s in scenes:
        said = [f"{k}: {v}" for k, v in now.values()]
        while len(said) > 1 and len("; ".join(said)) > STATE_MOST: said.pop(0)      # the order has a length: the newest changes are said, the deed is never cut for old ones
        if said: s["state"] = "; ".join(said)
        else: s.pop("state", None)
        for k, v in (s.get("changes") or {}).items(): now.pop(k.casefold(), None); now[k.casefold()] = (k, v)
    return scenes


def _changes(raw):
    return {_t(k, 40): _t(v, 80).rstrip(". ") for k, v in list(raw.items())[:4] if _t(k) and isinstance(v, str) and _t(v)} if isinstance(raw, dict) else {}


_WATERY = re.compile(r"\b(water\w*|sea|lake|river|pond|flood\w*|puddles?|waves?|harbou?r|pool)\b", re.I)
_CARRIED = re.compile(r"\b(boats?|ships?|rafts?|canoes?|decks?|bridges?|piers?|jetty|dock|roofs?|ladders?)\b", re.I)      # whoever is near water there stands on that, not on ground
_LIGHT_POOL = re.compile(r"\bpools? of (?:\w+ )?(?:light|shadow)\b|\bwaves? of (?:heat|light|sound)\b", re.I)
_SWIMS = re.compile(r"\b(swim\w*|sink\w*|drown\w*|wad\w+|float\w*|div(?:es|ing)|underwater|in(?:to)? the (?:water|sea|lake|river|pond))\b", re.I)


def underfoot(s):
    """K86: what stands under the feet of whoever stands in this scene's picture; "" = nothing needs saying. Where water is near and nothing was said, firm ground is."""
    if not s.get("who"): return ""
    on_ = _t(s.get("under"), 60).rstrip(". "); text = f"{s.get('place')} {s.get('first')}"
    if not on_:
        if not _WATERY.search(_LIGHT_POOL.sub("", text)) or _SWIMS.search(text) or _CARRIED.search(text): return ""
        on_ = "dry firm ground, the water lower than that ground"
    return f"Underfoot: whoever stands, stands on {on_}; the feet are seen on it."


_MANY = re.compile(r"\b(hundreds?|thousands?|dozens|army|packed with)\b", re.I)


def how_many(s, people):
    """K86: the exact number of people (and animals) in this picture, said first; "" = only a crowd."""
    by = {x["name"]: x for x in people}; all_ = list(s.get("who") or []); more = list(s.get("also") or []); also = sum(1 for a in more if not CROWD.search(a))
    beasts = sum(bool((by.get(w) or {}).get("creature")) for w in all_); folk = len(all_) - beasts + also
    text = re.sub(r"\b(?:one|two|three|four|five|\d+) (?:\w+ )?people\b", "", f"{s.get('place')} {s.get('first')} {' '.join(more)}", flags=re.I)      # "the two people" are counted, no crowd
    crowd = bool(CROWD.search(text) or _MANY.search(text))
    if not folk and not beasts: return "" if crowd else "Nobody is in this picture."
    said = " and ".join(x for x in (f"{folk} {'person' if folk == 1 else 'people'}" if folk else "", f"{beasts} {'animal' if beasts == 1 else 'animals'}" if beasts else "") if x)
    return f"Exactly {said} in this picture" + (", besides the crowd." if crowd else ".")


def only_here(text, away, keep_first=False):
    """K86: a general line without its parts that name somebody who is not in the picture. away = their names and how they are pointed out."""
    if not away or not text: return text
    names = re.compile(r"(?<![-\w])(?:" + "|".join(re.escape(a) for a in away if a) + r")(?![-\w])")
    parts = re.split(r"(?<=[.!?;,])\s+", str(text))
    kept = [p for i, p in enumerate(parts) if (keep_first and not i) or not names.search(p)]
    return text if len(kept) == len(parts) else " ".join(kept).rstrip(",; ")


def _away(here, people):
    here = set(here); labels = lambda x: [a for a in (x["name"], x.get("called"), plainly(str(x.get("called") or ""))) if a]
    in_ = lambda x: bool(here & set(labels(x))); mine = " | ".join(a for x in people if in_(x) for a in labels(x))      # "also" holds how a fifth one is pointed out, not the name
    return [a for x in people if not in_(x) for a in labels(x) if not re.search(rf"(?<![-\w]){re.escape(a)}(?![-\w])", mine)]


def worn(scene, name):
    """The words every order and look uses for somebody who no longer wears the first outfit; "" = the first outfit."""
    w = ((scene or {}).get("worn") or {}).get(name)
    return f"{name} now wears {w}, no longer what the people's picture shows." if w else ""


def worn_at(flow, line):
    """One picture of line `line` (1-based), as worn() reads it: the last scene that tells the line, its "who" and everybody's outfit by then (in that scene or not); {} = no scene tells it."""
    scenes = (flow or {}).get("scenes") or []; last = max((k for k, s in enumerate(scenes) if line in (s.get("lines") or [])), default=None)
    if last is None: return {}
    now = {}
    for s in scenes[:last + 1]: now.update(s.get("wears") or {})
    return {"who": list(scenes[last].get("who") or []), "worn": dress([{"who": list(now), "wears": now}], flow.get("people") or [])[0].get("worn") or {}}


_GARMENT = re.compile(r"\b(coat|jacket|life ?jacket|vest|hat|cap|helmet|scarf|sweater|jumper|hoodie|shirt|blouse|dress|skirt|apron|cape|cloak|uniform|suit|robe|shawl|poncho|parka|overalls|gown|boots|gloves|mask|glasses|backpack|bag|crown|turban)s?\b", re.I)


def called_now(called, outfit):
    """How somebody is pointed out once a thing their "called" names is gone: by the first thing they wear now."""
    has = lambda g: any(not re.search(r"\b(no|without|lost)\b", part, re.I) for part in re.split(r",|\band\b", outfit) if re.search(r"\b" + re.escape(g), part, re.I))
    base = re.split(r"\s+(?:in|with|wearing)\s+", called, maxsplit=1)[0]
    if all(has(m[1]) for m in _GARMENT.finditer(called[len(base):])): return called      # only what he wears is judged: a "coat seller" stays one
    item = next((x.strip() for x in re.split(r",|\band\b", outfit) if _GARMENT.search(x) and not re.search(r"\b(no|without|lost)\b", x, re.I)), "")
    return f"{base} in the {re.sub(r'^(?:a|an|the)[ ]+', '', item)}" if item else base


# ------------------------------------------------------------------ K83: clothes are settled before the first brush
_KINDS = (("outer", "life ?jacket|coat|jacket|cloak|cape|robe|shawl|poncho|parka|vest|hoodie|sweater|jumper|overalls|apron|uniform|suit|gown"), ("body", "shirt|blouse|dress|skirt|trousers|jeans|leggings"),
          ("head", "hat|cap|helmet|crown|turban"), ("neck", "scarf|tie"), ("feet", "boots|shoes|sandals"), ("hands", "gloves"), ("face", "mask|glasses"),
          ("thing", "backpack|bag|satchel|suitcase|umbrella|lantern|lamp|book|letter|key|staff|stick|rope|basket|ball|camera|map|sword|shield|bucket|violin|drum|broom|axe|hammer|net|torch|doll|crutch|cane"))
_NOUN = "|".join(x for _k, x in _KINDS)
_ITEM = re.compile(rf"\b({_NOUN})(?:es|s)?\b", re.I)
_ADJ = r"(?:(?!(?:and|or|but|while|as|to|of|at|on|in|with|from|near|beside|over|under)\b)[\w-]+ ){0,3}?"
_COLOUR = frozenset("red blue green yellow black white grey gray brown orange purple pink gold golden silver teal navy crimson scarlet olive tan beige cream maroon violet turquoise".split())


def _item(text):
    """(kind, noun, colours) of the first garment or thing a few words name, or None."""
    m = _ITEM.search(text)
    if not m: return None
    noun = m[1].lower().replace("life jacket", "lifejacket"); kind = next(k for k, x in _KINDS if re.fullmatch(x, m[1], re.I))
    return kind, noun, frozenset(w for w in re.findall(r"[a-z]+", text[:m.start()].lower()) if w in _COLOUR)


def _owned(outfit):
    """[(kind, noun, colours, the words)] of what an outfit names as worn or carried."""
    out = []
    for part in re.split(r",|\band\b|\bwith\b", str(outfit or "")):
        if re.search(r"\b(no|without|lost)\b", part, re.I): continue
        if got := _item(part): out.append((*got, re.sub(r"^\s*(?:(?:holding|carrying|carries|holds|wearing)\s+)?(?:a|an|the|his|her|its)\s+", "", part).strip()))
    return out


def _same(a, b): return a[1] == b[1] and (not a[2] or not b[2] or bool(a[2] & b[2]))


def _base(called): return re.split(r"\s+(?:in|with|wearing)\s+", called, maxsplit=1)[0]


def _labels(person):
    """The words a scene's order may point at somebody with, the longest first. Words that two people share (person["shared"]) point at neither."""
    called = person["called"]; base = _base(called)
    return sorted({called, plainly(called), *(() if person.get("shared") else (base, plainly(base))), person["name"]}, key=len, reverse=True)


def _put_right(text, person, mine, others, lost, doubts):
    """One text of one scene: a garment or a thing in the hand named for `person` who does not own it. Where the cast list says plainly what they have, it is put in; else the doubt is noted."""
    label = "(?:" + "|".join(re.escape(x) for x in _labels(person)) + ")"
    rx = re.compile(rf"\b{label}(?P<link>(?:'s|\u2019s)\s+|,?\s+(?:now\s+)?(?:in|wearing|wears|holds|holding|carries|carrying|grips|gripping|clutches|clutching)\s+(?:a|an|the|his|her|its)\s+)(?P<what>{_ADJ}(?:{_NOUN})(?:es|s)?)\b", re.I)
    def one(m):
        got = _item(m["what"]); verb = m["link"].split()[-2] if len(m["link"].split()) > 1 else ""
        if not got or any(_same(got, x) for x in mine): return m[0]
        theirs = next((n for n, have in others.items() if any(_same(got, x) and x[2] == got[2] for x in have)), "")
        if got[0] == "thing":
            if theirs or any(_same(got, x) for x in lost): doubts.append(f"{person['name']} is named with the {got[1]}" + (f" that {theirs} has" if theirs else " they gave away"))
            return m[0]
        if re.match(r"\s*(?:holds|holding|carries|carrying|grips|gripping|clutches|clutching)\b", m["link"].lstrip(", "), re.I): return m[0]      # a garment held out in the hand is not worn
        like = [x for x in mine if x[0] == got[0]]
        if len(like) == 1: return m[0][:m.start("what") - m.start()] + like[0][3]
        if not like and any(_same(got, x) for x in lost) and m["link"].strip(", ").lower().startswith(("in ", "now in ", "wearing ", "wears ", "now wearing ", "now wears ")):
            return m[0][:m.start("link") - m.start()]      # given away: the words that put it on are left out
        doubts.append(f"{person['name']} is named with a {m['what'].lower()} that is not theirs" + (f" ({theirs} has it)" if theirs else ""))
        return m[0]
    return rx.sub(one, text)


def clothed(made):
    """Free, over the whole film's scene orders in their order: (made with every garment and thing at its owner, [doubts for the supervisor as (scene, words)]). Who owns what: the cast list, then each scene's "wears"."""
    made = copy.deepcopy(made); people = {x["name"]: x for x in made["people"]}; doubts = []
    bases = [_base(x["called"]).casefold() for x in made["people"]]; shared = {x["name"] for x, b in zip(made["people"], bases) if bases.count(b) > 1}
    have = {n: _owned(f"{x.get('clothes')}, " + (x.get("look", "")[m.start():] if (m := _CARRIES.search(x.get("look", ""))) else "")) for n, x in people.items()}
    lost, given = {n: [] for n in people}, []      # given: (from, to, item)
    for s in made["scenes"]:
        wears = s.get("wears") or {}; was = dict(have)
        for n, outfit in wears.items():
            if n in have: have[n] = _owned(outfit)
        for n in wears:
            if n not in have: continue
            gone = [x for x in was[n] if not any(_same(x, y) for y in have[n])]; lost[n] += gone
            lost[n] = [x for x in lost[n] if not any(_same(x, y) for y in have[n]) or any(g[0] == n and _same(g[2], x) for g in given)]
            given += [(n, m, x) for x in gone for m in have if m != n and any(x[1:3] == y[1:3] for y in have[m]) and not any(x[1:3] == y[1:3] for y in was[m])]
        for n, outfit in list(wears.items()):      # what was given away and is still with the other is not painted a second time
            back = [g for g in given if g[0] == n and any(g[2][1:3] == y[1:3] for y in have[n]) and any(g[2][1:3] == y[1:3] for y in have.get(g[1], ()))]
            if not back: continue
            parts = [p.strip() for p in outfit.split(",") if not any((i := _item(p)) and i[1:3] == g[2][1:3] for g in back)]
            s["wears"][n] = ", ".join(parts); have[n] = _owned(s["wears"][n])
        for n in s.get("who") or []:
            if n not in people or people[n].get("creature"): continue
            x = people[n]; outfit = ", ".join(i[3] for i in have[n]); now = called_now(x["called"], outfit) if have[n] != _owned(x.get("clothes")) else x["called"]
            def fix(t):
                if now != x["called"]:      # how they are pointed out names what they have no longer
                    for old, new in ((x["called"], now), (plainly(x["called"]), plainly(now))): t = re.sub(re.escape(old) + r"(?![\w-])", lambda m, c=new: c[0].upper() + c[1:] if m[0][0].isupper() else c, t, flags=re.I)
                found = []
                t = _put_right(t, dict(x, called=now, shared=n in shared), have[n], {m: v for m, v in have.items() if m != n}, lost[n], found)
                doubts.extend((s["n"], d) for d in found)
                return t
            s["first"] = fix(s["first"]); s["goes"] = [dict(g, does=fix(g["does"])) for g in s["goes"]]
    return {**made, "scenes": dress(made["scenes"], made["people"])}, list(dict.fromkeys(doubts))


CALLS = re.compile(r"\b(shout|yell|scream|roar|call|cry|cries|cried|bellow|howl|speak|spoke|whisper|answer)(?:s|ed|ing)?\b", re.I)
OTHERS_VOICE = re.compile(r"(?:^|_)(?:dog|puppy|yap|cat|kitten|wolf|horse|bird|crow|crowd|group|kids|baby|child|panic)(?:_|$)")      # library sounds of a beast, a child or many
def own_voice(name, said, seen):
    """2 Jan 2027: may this sound be laid here? Where somebody calls or speaks and no beast, child or crowd is named, a beast's or a crowd's sound is no voice of theirs: the library's own man or woman, or the narrator's words alone."""
    text = f"{said} {seen}"
    return not (OTHERS_VOICE.search(str(name)) and CALLS.search(str(said))) or bool(CROWD.search(text) or re.search(rf"\b{CREATURE.pattern}\b", text, re.I) or re.search(r"\b(child|children|kids?|boys?|girls?|baby|babies)\b", text, re.I))
CROWD = re.compile(r"\b(crowds?|everybody|everyone|people|villagers|passengers|onlookers)\b", re.I)      # it belongs to the place: nobody to ask about


def _full(x): return str(x.get("full") or x.get("name") or "").casefold()


def people_of(raw, had=()):
    """The people as the film keeps them, whoever was there before them first: each under a name of its own (the key the scenes use; two of one name in one answer get a number), everybody dressed, a child closed and long."""
    out = [copy.deepcopy(x) for x in had]; stood = {_full(x) for x in out} | {x["name"].casefold() for x in out}; taken = {x["name"].casefold() for x in out}
    for x in raw if isinstance(raw, list) else []:
        if not isinstance(x, dict) or not _t(x.get("name")) or _t(x["name"]).casefold() in stood: continue
        full = _t(x["name"]); q = {"name": _t(full, 60), "called": _t(x.get("called") or x["name"], 120), "look": _t(x.get("look"), 320), "clothes": _t(x.get("clothes"), 320).rstrip(". ")}
        if full != q["name"]: q["full"] = full
        if x.get("creature") is True or creature(q["called"]): q["creature"] = True; q["called"] = plainly(q["called"])
        else: q["called"] = "the " + re.sub(r"^(?:the|an?)\s+", "", plainly(q["called"]), flags=re.I)      # nobody is round-headed any more: said, it was painted
        if x.get("child") is True or CHILD.search(f"{q['called']} {q['look']}"):
            q["child"] = True; q["clothes"] = _closed_up(q["clothes"])
        if any(_full(y) == _full(q) and all(y.get(k) == q.get(k) for k in ("called", "look", "clothes")) for y in out): continue      # the very same entry twice
        n = 2
        while q["name"].casefold() in taken: q["name"], q["full"] = f"{_t(full, 56)} {n}", full; n += 1
        out.append(q); taken.add(q["name"].casefold())
    return out


class Doubt(ValueError):
    """An answer that can be read and leaves open who somebody is."""


def _elsewise(x, y):
    """Is x, listed again under the name of y who stands, plainly somebody else: another look, hardly a word of how y is pointed out, and mostly other clothes? (The same one said in other words wears the same.)"""
    said_ = lambda t: set(re.findall(r"[a-z]+", plainly(_t(t)).casefold())) - {"the", "a", "an", "in", "with", "and", "of"}
    other = lambda k, share: bool((a := said_(x.get(k))) and (b := said_(y[k])) and len(a & b) < share * len(a | b))
    look = _t(x.get("look"), 320)
    return bool(look and look.casefold() != y["look"].casefold()) and other("called", 1 / 3) and other("clothes", 1 / 2)


def _whom(people, had):
    """(what the director may call somebody -> the names meant, the names two new people share). A name stands before a "called"."""
    names = {x["name"].casefold(): [x["name"]] for x in people}; new, calls = {}, {}
    for x in people[len(had):]: new.setdefault(_full(x), []).append(x["name"])
    twice = {k: v for k, v in new.items() if len(v) > 1}; names.update(twice)      # in the answer that brought both, the shared name means both: nobody vanishes
    for x in people:
        if x.get("full"): names.setdefault(x["full"].casefold(), [x["name"]])
        for c in {x["called"].casefold(), plainly(x["called"]).casefold()}: calls.setdefault(c, []).append(x["name"])
    return {**calls, **names}, [v[0] for v in twice.values()]


def look_of(d):
    """The power's look in an answer, or None: its form and its colour, both said."""
    q = d.get("power_look") if isinstance(d, dict) else None; return {"what": _t(q["what"], 300).rstrip(". "), "colour": _t(q["colour"], 80).rstrip(". ")} if isinstance(q, dict) and len(_t(q.get("what"))) > 5 and _t(q.get("colour")) else None


_WHICH = re.compile(r"\b(boy|man|gentleman|girl|woman|lady|he|him|his|she|her|hers)\b", re.I)
_OTHER = {"boy": "girl", "man": "woman", "gentleman": "lady", "girl": "boy", "woman": "man", "lady": "gentleman", "he": "she", "him": "her", "his": "her", "she": "he", "her": "his", "hers": "his"}
_SHE_WORDS = frozenset(("girl", "woman", "lady", "she", "her", "hers"))


_CARRIES = re.compile(r"\b(?:carr(?:ies|y|ying)|holds?|holding)\b", re.I)      # what follows is what somebody has with them, not who they are


class _OtherSex(ValueError): """Nothing is wrong with an answer but the he or she of somebody in it."""


def cast_head(cast):
    """The paper's people at the head of the director's order, one short line each."""
    if not cast: return ""
    return "THE PAPER'S PEOPLE (each keeps this he or she)\n" + "".join(f"- {q['name']}: {q['sex'] or 'he or she as the story says'}, {'a child' if q['child'] else 'grown'}{', the I who tells' if q['i'] else ''}\n" for q in cast)


def _named(cast):
    by = {q["name"].casefold(): q for q in cast}
    if cast: by.setdefault("hero", cast[0])
    return by


def _swap(text, want):
    def one(m):
        w = m.group(1)
        if (w.lower() in _SHE_WORDS) == (want == "she"): return w
        return _OTHER[w.lower()].capitalize() if w[0].isupper() else _OTHER[w.lower()]
    return _WHICH.sub(one, text)


def as_told(people, cast, again):
    """K30: whoever the director newly described is held to the paper's he or she. ([what the one second ask is told], {name: (old "called", new)}); again = that ask is used up: code mends. Who shows neither is given it."""
    by = _named(cast); wrong, mended = [], {}
    for q in people:
        want = by.get(q["name"].casefold(), {}).get("sex")
        if not want or q.get("creature"): continue
        head = _POINTED.split(q["called"])[0]      # who is pointed at, not who stands beside
        had = _CARRIES.search(q["look"]); own = q["look"][:had.start()] if had else q["look"]      # "carries a photo of the girl he lost" draws nobody female
        said = _WHICH.search(head) or _WHICH.search(own)
        if not said:
            noun = ("girl" if want == "she" else "boy") if q.get("child") else ("woman" if want == "she" else "man"); q["look"] = f"a {noun}, {q['look']}".rstrip(", ")
        elif (said.group(1).lower() in _SHE_WORDS) != (want == "she"):
            if not again: wrong.append(f"{q['name']} is {want}: \"called\" and \"look\" draw the other, write them anew as {'a woman or a girl' if want == 'she' else 'a man or a boy'}"); continue
            mended[q["name"]] = (q["called"], _swap(head, want) + q["called"][len(head):]); q["called"] = mended[q["name"]][1]; q["look"] = _swap(own, want) + q["look"][len(own):]
            log(f"a flowing film: the director drew {q['name']} as the other sex: mended to the paper's {want}", "WARN")
    return wrong, mended


def _mended_words(scenes, mended, cast):
    """The scenes point at a mended one by the old words: they get the new, and where one is alone in a scene every he or she of it is put right."""
    by = _named(cast)
    for s in scenes:
        alone = by.get(s["who"][0].casefold(), {}).get("sex") if len(s["who"]) == 1 and s["who"][0] in mended else ""
        def put(t):
            for old, new in mended.values():
                for a, b in ((old, new), (plainly(old), plainly(new))): t = re.sub(re.escape(a), lambda m, b=b: b[:1].upper() + b[1:] if m.group(0)[:1].isupper() else b, t, flags=re.I)
            return _swap(t, alone) if alone else t
        s["first"] = put(s["first"]); s["goes"] = [dict(g, does=put(g["does"])) for g in s["goes"]]
    return scenes


def read(d, part, rows, clock, had=(), ask_again=False, spare=None, cast=()):
    """The director's answer for these scenes: ([people], [scene]). A scene without a painting or a deed is no answer: it is said by its number and asked once more. ask_again (the first answer to a
    question): a name two people share, or one in "who" that "people" does not know, is asked once more; else it is settled here, and whoever does not fit stands in the scene's words."""
    from whatifs import acting as AC, filmfacts as FA, paintplan as PP
    if not isinstance(d, dict) or not isinstance(d.get("scenes"), list): raise ValueError('the answer has no "scenes"')
    paper_by = _named(cast); raw_ = [dict(x, child=True) if paper_by.get(_t(x.get("name")).casefold(), {}).get("child") else x for x in d.get("people") or [] if isinstance(x, dict)] if isinstance(d.get("people"), list) else []; stands = {_full(x): x for x in had}
    other = [x for x in raw_ if (y := stands.get(_t(x.get("name")).casefold())) and _elsewise(x, y)]; theirs = {}      # {the shared name: the new one's own}
    if other and not ask_again:      # settled: somebody else under a name that stands gets a number, and in this part the name means the new one
        taken = {x["name"].casefold() for x in had} | {_t(x.get("name")).casefold() for x in raw_}
        for x in other:
            base, n = _t(x["name"]), 2
            while f"{base} {n}".casefold() in taken: n += 1
            theirs[base.casefold()] = f"{base} {n}"; taken.add(theirs[base.casefold()].casefold()); raw_[raw_.index(x)] = dict(x, name=f"{base} {n}")
    people = people_of(raw_, had); wrong, mended = as_told(people[len(had):], cast, spare is not None); names, twice = _whom(people, had); by = {x["name"]: x for x in people}; sounds = set(PP.hit_names())
    names.update({k: [v] for k, v in theirs.items()}); names.update({w.casefold(): [n] for n, (old, _new) in mended.items() for w in (old, plainly(old))})
    got, strange = {}, []
    for x in d["scenes"]:
        if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit(): got.setdefault(int(x["n"]), x)
    out, bad = [], []
    for s in part:
        x = got.get(s["n"]) or {}; first = _t(x.get("first"), 900); base, _mark, tail = str(x.get("place") or "").partition(NOW); place = _t(base, 260); steps, last = [], 0.0; spoken = said(s, rows, clock); raw = [g for g in x.get("goes") or [] if isinstance(g, dict) and len(_t(g.get("does"))) > 12] if isinstance(x.get("goes"), list) else []
        if len(first) < 20 or not place or not raw: bad.append(str(s["n"])); continue
        raw = raw[:STEPS_LONG if s.get("long") else STEPS_MOST]
        for k, g in enumerate(raw):
            at = 0.0 if not k else _second(g.get("on"), spoken, last + .4, s)
            if at is None or (k and at < last + .4): at = last + (s["secs"] - last) / (len(raw) - k + 1)      # a word that is not spoken here, or comes too soon: its share of what is left
            if k and at > s["secs"] - .8:      # no room for a deed of its own: it ends the step before it
                steps[-1]["does"] += " " + _t(g["does"], 420); continue
            last = round(at, 2); steps.append({"at": last, "does": _t(g["does"], 420)})
        lands = landing(s, rows, clock)
        if lands:      # 1 Jan 2027: the voice pauses after the last word of a great line: there the deed comes down, so that its blow is heard alone
            if len(steps) > 1 and (at := max(steps[-2]["at"] + .4, lands["at"] - LANDS_AHEAD_S)) <= s["secs"] - .8: steps[-1]["at"] = round(at, 2)
            steps[-1]["lands"] = lands["at"]
        hits = []
        for h in x.get("hits") or [] if isinstance(x.get("hits"), list) else []:
            at = _second(h.get("on"), spoken, 0, s) if isinstance(h, dict) and h.get("what") in sounds else None
            if at is not None and own_voice(h["what"], " ".join(w for w, _t0 in spoken), " ".join([place, first, *(str(g.get("does")) for g in steps)])): hits.append({"t": round(s["t0"] + min(at, s["secs"] - .1), 2), "what": h["what"]})
        if lands and hits:
            from whatifs import stagesound as SO
            h = min(hits, key=lambda h: (not re.search(SO.BLOWS, h["what"]), bool(re.search(SO.MOUTHS, h["what"])), abs(h["t"] - s["t0"] - lands["at"]))); h["t"] = round(s["t0"] + lands["at"], 2)
        said_ = [_t(w, 120) for w in x.get("who") or [] if _t(w)] if isinstance(x.get("who"), list) else []
        who = list(dict.fromkeys(n for w in said_ for n in names.get(w.casefold(), []))); unknown = [w for w in said_ if w.casefold() not in names]; strange += [w for w in unknown if not CROWD.search(w)]
        also = list(dict.fromkeys([by[n]["called"] for n in who[4:]] + unknown))      # a clip holds four: whoever more is there stands in the scene's words
        if thing := named_thing(spoken, first):      # 1 Jan 2027: the voice said the phone was charged to a hundred percent, and no painting held a phone
            if thing[1] not in first: first = f"{first.rstrip('. ')}. In plain sight: {thing[1]}."
            if not thing[2]: log(f"a flowing film: scene {s['n']} turns on a {thing[0]} its picture did not hold: it is ordered with it", "INFO")
        if place and tail: place += NOW + _t(tail, NOW_MOST)      # whoever hands back a scene that stands keeps what is different there
        out.append({**s, "place": place, "who": who[:4], **({"also": also} if also else {}),
                    "view": _t(x.get("view"), 120), "first": first, "goes": steps, "hits": sorted(hits, key=lambda h: h["t"])[:HITS_MOST]})
        if x.get("close") is True: out[-1]["close"] = True
        if now := _now(x.get("now")) or _now(tail): out[-1]["now"] = now
        if w := _wears(x.get("wears"), out[-1]["who"], names, people): out[-1]["wears"] = w
        if c := _changes(x.get("changes")): out[-1]["changes"] = c
        if u := _t(x.get("under"), 60): out[-1]["under"] = u
        if _t(x.get("power")).casefold() in ("great", "small", "fails"): out[-1]["power"] = _t(x["power"]).casefold()
        if x.get("acts") and AC.on(): out[-1].update(AC.read(x, s, spoken, who[:4], names, _second))      # 2 Jan 2027: what each one does with the body
        if AC.on(): out[-1].update(FA.read(x, who[:4], names))      # and the facts that no other picture may contradict
    if bad and spare is not None and len(bad) <= max(1, len(part) // 10): out, bad = filled(out, [s for s in part if str(s["n"]) in bad], rows, people, spare)
    if bad: wrong.insert(0, f"scenes {', '.join(bad)} have no place, no first picture or no deed: every scene needs all three")
    if wrong: raise (ValueError if bad else _OtherSex)("; ".join(wrong))
    if any(s["who"] == [] and isinstance((got.get(s["n"]) or {}).get("who"), list) and got[s["n"]]["who"] for s in out) and not people: raise ValueError('nobody in "people" is dressed and described')
    doubts = [f'two people are called {n}: give each a name of their own' for n in twice] + [f'{_t(x["name"])} stands already with another look: somebody else needs another name' for x in other if not theirs] + ([f'"who" names {", ".join(dict.fromkeys(strange))}, not in "people": add them'] if strange else [])
    if doubts and ask_again: raise Doubt("; ".join(doubts)[:300])
    return people, _mended_words(out, mended, cast) if mended else out


def _where(s, rows): return _t(rows[s["lines"][0] - 1].get("place")).casefold() if s["lines"][0] <= len(rows) else ""      # the paper's own word for where


def filled(out, lost, rows, people, before):
    """A few scenes were asked twice and still not told: each is made from its neighbour and from what the paper wanted seen, for one of them must not cost the film its flow. (the scenes, those still lost)"""
    still = []
    for s in lost:
        near = next((q for q in reversed([*before, *out]) if q["n"] < s["n"]), None) or next((q for q in out if q["n"] > s["n"]), None)
        if not near: still.append(str(s["n"])); continue
        seen = " ".join(_t(rows[i - 1].get("seen"), 200) for i in s["lines"] if i <= len(rows))
        here = [x["name"] for x in people if re.search(r"(?<![-\w])" + re.escape(x["name"]) + r"(?![-\w])", seen)]; who = [*(w for w in near["who"] if w not in here), *here][-4:] if set(here) - set(near["who"]) else list(near["who"])      # whoever the paper names here stands in it too, not the neighbour's people alone
        for x in people: seen = re.sub(r"\b" + re.escape(x["name"]) + r"\b", lambda _m, c=x["called"]: c, seen)
        does = _t(seen, 420) or near["goes"][-1]["does"]
        out.append({**s, "place": near["place"] if _where(s, rows) in ("", _where(near, rows)) else _where(s, rows), "who": who, **({"now": near["now"]} if near.get("now") and _where(s, rows) in ("", _where(near, rows)) else {}), "view": "", "first": _t(f"{near['first']} A moment later: {does}", 900), "goes": [{"at": 0.0, "does": does}], "hits": []})
        log(f"a flowing film: scene {s['n']} was not told: it goes on from its neighbour", "WARN")
    return sorted(out, key=lambda q: q["n"]), still


def turn_of(pid): return int(hashlib.md5(str(pid).encode()).hexdigest()[:4], 16) % 6      # views rotate from film to film


def sides(scenes, turn=0):
    """Two scenes in a row in one place are never seen alike: the second takes another distance and another side. A place is first seen wide, never near, so that where each stands, sits or lies is known."""
    from whatifs import scenerules as SR
    there = set()
    for k, s in enumerate(scenes):
        was = scenes[k - 1] if k else None
        if not s.get("view") or (was and as_first(was["place"]).casefold() == as_first(s["place"]).casefold() and was["view"].casefold() == s["view"].casefold()):
            s["view"] = next(v for v in (f"{SIZES[(k + a) % 3]}, {SIDES[(k + a) % 6]}" for a in (b + turn for b in range(6))) if not was or v.casefold() != was["view"].casefold())
        here = as_first(s["place"]).casefold()
        if here not in there and SR.NEAR.search(s["view"]) and not WIDE.search(s["view"]):
            side = next((x.strip() for x in s["view"].split(",")[1:] if x.strip() and not SR.NEAR.search(x)), "")
            s["view"] = SIZES[1] + (f", {side}" if side else "")
        there.add(here)
    return scenes


def with_power(d, part, rows, clock, had, look, ask_again=False, spare=None, cast=()):
    """read() of a film with a power: its look is said once, and an answer without it is no answer."""
    look = look or look_of(d)
    if not look: raise ValueError('this film has a power and nobody would see it: "power_look" with its "what" and its "colour" is missing')
    return (*read(d, part, rows, clock, had, ask_again, spare, cast), look)


def _answered(keep):
    """The answers this film has been paid for, under whatever key: [[people, scenes, look]]."""
    return [v["shots"] for k, v in keep.store.items() if k.startswith(keep.tag) and "shots" in v] if keep is not None else []


def _cut_of(scenes): return [(s["n"], s["t0"], s["t1"]) for s in scenes]


def direct(rows, times, clock, money, ask, notes="", keep=None, power=False, long=0, turn=0, cast=(), scenes=None, had=(), order=None):
    """Every scene of the film: {"people", "scenes"}, asked in parts, each told who and what came before. What cannot be read twice raises (comicwrite.Held): the film waits (begin). scenes = the cut kept
    with the film: each part's answer is kept under it, so nothing that changes between two jobs asks a paid part again. had = the people of part 1, who stand from the first scene on.
    order = a film directed ahead of its turn: Claude's answers are ordered at half price and read at a later visit (comicfilm.flow_order; models.BatchLater passes up)."""
    from whatifs import acting as AC, comicwrite as CW, filmfacts as FA, models as M, paintplan as PP, scenedirector as SD, calls as CALL
    scenes = copy.deepcopy(scenes) if scenes else cut(rows, times, clock, long); people, done, look = [copy.deepcopy(x) for x in had], [], None; they = lambda: f"PEOPLE (they stand; name only somebody new)\n{json.dumps([{k: x[k] for k in x if k != 'full'} for x in people])}\n"
    if not scenes: raise ValueError("the voice has no seconds")
    system = DIRECTOR + "\n\n" + of_order(asked(power).replace(VIEW, FAVOURED % SIDES[turn % 6]), notes) + (f"\n{notes}" if notes else "") + (f"\n{FA.say()}\n{AC.say()}" if AC.on() else "") + "\nSOUNDS: " + ", ".join(PP.hit_names())
    PART = part_n(); strong = SD.strong_asks(len(scenes), PART) if money is not None else 0      # so many of the first asks are the strong director's
    shared = cast_head(cast) + f"{CW.STORY_HEAD}{_story(rows)}\n"; who_ = lambda i: SD.STRONG if i < strong else PP.PAINT_ROLE; paid = [_cut_of(v[1]) for v in _answered(keep)]
    still = [] if order or money is None else [who_(i) for i, a in enumerate(range(0, len(scenes), PART)) if _cut_of(scenes[a:a + PART]) not in paid]
    near = [w for w in set(still) if still.count(w) >= CW.SHARED_LEAST and CW.answers(w)[0] == "c"]      # 2 Jan 2027: whose asks follow each other so often that what all say alike (the rules, the people of the paper, the story) stands in one opening, read at Claude's repeated-text price (comicwrite.cached_law); the same words, and what differs from part to part comes after it
    for i, a in enumerate(range(0, len(scenes), PART)):
        part = scenes[a:a + PART]; told = [{"n": s["n"], "secs": s["secs"], "words": " ".join(w for w, _t0 in said(s, rows, clock)), **({"long": True} if s.get("long") else {}), **_facts(s, rows), **({"lands": f"the deed comes down ON the word {q['word']}, the last of its line, and its loudest sound with it"} if (q := landing(s, rows, clock)) else {}), **({"height": OPENING} if s["n"] == 1 else {}), **CALL.ordered(s, {"clock": clock})} for s in part]
        seen = {_where(s, rows): as_first(s["place"]) for s in done[::-1]}; last_ = {_where(s, rows): NOW + s["now"] if s.get("now") else "" for k, s in enumerate(done) if any(_where(q, rows) == _where(s, rows) for q in done[:k])}; back = list(dict.fromkeys(seen[w] + last_.get(w, "") for w in (_where(s, rows) for s in part) if w and w in seen and seen[w] != as_first(done[-1]["place"])))[:8]      # as first seen (the last picture returns to the first), with how it looked the last time
        again = "the light as the story now stands" if "KIND: TIME." in notes else 'a new look in "now"'
        prompt = ("\n" if who_(i) in near else shared) + (they() + (f"WORN NOW (since a change)\n{json.dumps(worn_now)}\n" if (worn_now := {n: c for q in done for n, c in (q.get("wears") or {}).items()}) else "") + (f"{power_seen(look)} It stands.\n" if look else "") + (f"THE FILM'S FIRST PICTURE\n{json.dumps({k: done[0][k] for k in ('place', 'view', 'first')})}\n" if a + PART >= len(scenes) else "") + (f"PLACES SO FAR (back in one of them, keep its words; {again})\n{json.dumps(back)}\n" if back else "") + (f"THE FACTS OF THE PLACES SO FAR (they stand)\n{json.dumps(known)}\n" if (known := FA.told_of(done)) else "") + f"THE LAST SCENE BEFORE\n{json.dumps({**{k: done[-1][k] for k in ('place', 'now', 'who', 'view', 'first', 'goes') if k in done[-1]}, **{k: v for k, v in FA.rows_of(done[-1]).items() if k != 'facts'}})}\n" if done else they() if people else "") + "SCENES\n" + "\n".join(json.dumps(x) for x in told)
        if hasattr(money, "keep_for"): money.keep_for(max(0, math.ceil((len(scenes) - a) / PART) - 1))
        first_of = f"{keep.tag}first|{part[0]['n']}" if keep is not None else ""      # the first answer as it would be settled: it is paid, and it stands when nobody brings better
        nothing = f"{keep.tag}strong|{part[0]['n']}" if keep is not None else ""      # the strong director was paid for this part and brought nothing readable: it is not paid for it again
        mine = {**order, "slot": f"{order['slot']}|{part[0]['n']}-{part[-1]['n']}"} if order else None
        out = lambda who, asks=(0, 1): bool(mine) and any(M.later_state(f"{mine['slot']}|{who}|{k}") in M.LATER_LIVE for k in asks)      # is an order of this part out or answered?
        near_ = who_(i) in near
        def attempt(who):      # one director's two asks
            purse = PP._PaintPurse(money, mine) if mine else PP._PaintPurse(money); asks = []; door = purse.door(ask) if mine else ask; asker = SD.counting(money, len(part), door) if who else door
            counted = lambda *a, **k: (asks.append(1), asker(*a, **k))[1]
            def take(d):
                later = len(asks) >= 2      # the second answer: a he or she is mended by code, a scene or two may be told from the neighbour
                def one(again, mend):
                    kw = dict(spare=done if mend else None, cast=cast)
                    return with_power(d, part, rows, clock, people, look, again, **kw) if power else (*read(d, part, rows, clock, people, again, **kw), None)
                try: return one(not later, later)
                except (Doubt, _OtherSex): return one(False, True)      # K83: code settles who is meant and the he or she: no second ask for it
            try: return list(CW.ask_read(purse, counted, PP.SHOTS_STEP, f"{system}\n\n{shared}" if near_ else system, prompt, take, **({"role": who} if who else {})))
            except CW.Held:
                if len(asks) >= 2: purse.spoiled(who or PP.PAINT_ROLE)
                raise
        def gave_up():
            if nothing: keep.store[nothing] = {"cut": _cut_of(part)}; keep.save()
        def go():
            was = keep.store.get(first_of) if keep is not None else None
            strong_out = out(SD.STRONG); reader_out = not strong_out and out(PP.PAINT_ROLE)
            if was and [tuple(x) for x in was.get("cut") or []] == _cut_of(part) and not out(SD.STRONG if strong_out else PP.PAINT_ROLE, (1,)): return was["first"]      # a second answer that is ordered is waited for and read
            no = keep.store.get(nothing) if keep is not None else None
            strong_here = i < strong and not (no and [tuple(x) for x in no.get("cut") or []] == _cut_of(part))
            return SD.directed(money, len(part), attempt, gave_up, lambda: False, strong_out) if strong_out or strong_here and not reader_out else attempt(None)
        had_ = next((v for v in _answered(keep) if _cut_of(v[1]) == _cut_of(part)), None)      # paid already, under an older key too
        people, got, look = had_ or (keep.ask(f"flow{part[0]['n']}-{part[-1]['n']}", part, go, out(SD.STRONG) or out(PP.PAINT_ROLE)) if keep is not None else go()); done += got
        if "KIND: TIME." in notes:
            for s in got: s.pop("now", None)
    if power and not any(s.get("power") for s in done): log("a film with a power shows it in no scene: its look goes into the orders all the same", "WARN")
    if "KIND: TIME." not in notes:      # a place seen again looks the same: its first words stand (a time film's then and now may differ)
        first = {}
        for s in done:
            at = _t(rows[s["lines"][0] - 1].get("place")).casefold() if s["lines"] and s["lines"][0] <= len(rows) else ""
            again = not at or at in first      # the first visit has no "now"; a scene the paper gives no place keeps its own words
            s["place"] = first.setdefault(at, as_first(s["place"])) if at else as_first(s["place"])
            if again and s.get("now"): s["place"] += NOW + s["now"]
            else: s.pop("now", None)
    return {"people": people, "scenes": dress(sides(done, turn), people), **({"power_look": look} if look else {})}


def _facts(s, rows):
    """What the paper knows of a scene: who speaks or acts in its lines, where, what it wanted to be seen, and whether it is one of the film's heights."""
    R = [rows[i - 1] for i in s["lines"] if i <= len(rows) and isinstance(rows[i - 1], dict)]; out = {}
    for k in ("who", "place", "seen", "face"):
        v = list(dict.fromkeys(_t(r.get(k), 200) for r in R if _t(r.get(k)) and _t(r.get(k)) != _t(r.get("say"))))
        if v: out[k] = v if len(v) > 1 else v[0]
    if any(r.get(k) for r in R for k in ("climax", "strike", "big", "send", "moment")): out["height"] = "one of the greatest moments of the film: its greatest picture"
    return out


def _story(rows): return _t(" ".join(str(r.get("say") or "") for r in rows if isinstance(r, dict)), 9000)


# ------------------------------------------------------------------ a feeling and a skin of one's own
FEELS = {"angry": "hot anger", "scared": "fear, eyes wide", "sad": "grief held back", "surprised": "open astonishment", "happy": "bright joy", "laugh": "laughing out loud", "sly": "a sly, knowing grin"}      # the paper's faces, said strongly
OTHER_FEELINGS = ("eager, on the edge", "worried and watchful", "proud and defiant", "hopeful, holding their breath")      # only where the paper says nothing of somebody
SKIN = "warm peach skin"


def felt(people, rows, cast, paper):
    """Each person gets one strong feeling of their own for the cast sheet, from the paper (the face of their own lines, a height's first, else what they want), and one skin tone that stays in their look, so every sheet says it."""
    from whatifs import packaging as PKG
    wants = {_t(q.get("name")).casefold(): _t(q.get("want"), 60).rstrip(". ") for q in (paper or {}).get("people") or [] if isinstance(q, dict)}
    hero = cast[0]["name"].casefold() if cast else ""; teller = {q["name"].casefold() for q in cast or () if q.get("i")}
    for k, q in enumerate(people):
        name = q["name"].casefold(); me = {name} | ({"hero"} if name == hero else set()) | ({"", "narrator"} if name in teller else set())
        mine = sorted((r for r in rows if _t(r.get("who")).casefold() in me), key=lambda r: not any(r.get(x) for x in ("climax", "strike", "big", "send", "moment")))
        face = next((r["face"] for r in mine if r.get("face") in FEELS), None); want = wants.get(name) or (wants.get("hero", "") if name == hero else "")
        q["feels"] = FEELS[face] if face else f"burning with one wish: {want}" if want and not PKG.ad_risk(want) else OTHER_FEELINGS[k % len(OTHER_FEELINGS)]
        if not q.get("creature") and not re.search(r"\b(skin\w*|complexion|tanned)\b", q["look"], re.I): q["look"] = f"{q['look']}, {SKIN}".lstrip(", ")
    return people


# ------------------------------------------------------------------ the painter's sheets
def part1_pages(p, script, wd):
    """The people of part 1 and the painted sheets of them that still exist, for a film that goes on with it (its plan's "goes_on"): {"people", "sheets", "fields"}, kept with the film the first time, so a later job reads the same.
    {} = no Part 2, or nothing of part 1 can be read: its people are painted as in any film. A sheet the store no longer holds is left out: whoever was on it is painted again."""
    fid = str((p.get("plan") or {}).get("goes_on") or ""); painted = script["painted"]
    if not fid: return {}
    if isinstance(painted.get("part1"), dict): return painted["part1"]
    import tempfile
    from whatifs import paintbuy as PB, paintfilm as PF, setfilm as SF, skins as SK
    try:
        have = SF._rows({"id": fid}); old = {}
        with tempfile.TemporaryDirectory() as d:
            for what in ("script", "rec"):      # the record holds a second copy
                if what in have and not of(old): SF._back({"id": fid}, d, what); f = os.path.join(d, "script.json"); old = json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else old
        if not of(old): return {}
        took = {"people": copy.deepcopy(of(old)["people"]), "sheets": [], "fields": {}}
        for sh in [s for s in old["painted"].get("sheets") or [] if s.get("flow") == "cast" and s.get("ready")]:
            sid = str(sh["id"]); dest = os.path.join(wd, PB.sheet_name(p["id"], sid)); kept = next((n for n in (sh.get("kept"), PB.sheet_name(fid, sid)) if n and SK._fetch(n, dest)), "")
            if not kept: log(f"comic film {p['id']}: the picture of the people {sid} of part 1 is gone: they are painted again", "WARN", p["id"]); continue
            took["sheets"].append(dict(copy.deepcopy(sh), kept=kept, part1=True))
            mine = {f["name"]: old["painted"]["fields"][f["name"]] for f in sh.get("fields") or [] if f.get("name") in (old["painted"].get("fields") or {})}; took["fields"].update(copy.deepcopy(mine))
            if mine and (have.get(f"paint-{sid}") or {}).get("short_id"): SF._back({"id": fid}, wd, f"paint-{sid}")      # their cut pictures; later out of the store by name (setfilm.sweep_old)
            PF.fetch_fields({"painted": {"fields": mine}}, wd); names = [f["pic"] for f in mine.values() if os.path.isfile(os.path.join(wd, str(f["pic"])))]
            if names: SF._store(p, f"paint-{sid}", wd, names, {"part1": fid})      # a later machine finds them as this film's own
        painted["part1"] = took; PF._dump(p, script, wd)
        log(f"comic film {p['id']}: it goes on with {fid}: {len(took['people'])} people known, {len(took['sheets'])} painted sheets of them used again", "INFO", p["id"]); return took
    except Exception as e: log(f"comic film {p['id']}: the people of part 1 could not be read ({type(e).__name__}: {scrub(e)[:100]}): they are painted as in any film", "WARN", p["id"]); return {}


def cast_with(people, scenes, part1):
    """(all sheets of the people, how many of them are to be bought): part 1's that hold somebody of this film, then new ones for whoever stands on none; one of part 1 who is not in this film gets none."""
    if not part1: got = cast_sheets(people); return got, len(got)
    here = {w for s in scenes for w in s.get("who") or []}; old = [copy.deepcopy(s) for s in part1["sheets"] if set(s.get("beings") or []) & here]; on_ = {w for s in old for w in s["beings"]}; was = {x["name"] for x in part1["people"]}
    new = cast_sheets([x for x in people if x["name"] not in on_ and (x["name"] in here or x["name"] not in was)], after=max([int(m[1]) for s in part1["sheets"] if (m := re.search(r"(\d+)$", str(s.get("id"))))], default=0))
    return old + new, len(new)


def cast_sheets(people, after=0):
    """Everybody whole, four a sheet; a place that is left over shows one of them half from the side. after = so many sheets of part 1 stand before them: their names go on from there."""
    out = []; b = 4 * after
    for a in range(0, min(len(people), 4 * CASTS_MOST), 4):
        four = people[a:a + 4]; fields = [{"name": f"cast_{b + a + k + 1}", "of": x["name"], "corner": k, "text": f"{x['called']}, alone"} for k, x in enumerate(four)]      # "corner": its place in the picture, for good
        fields += [{"name": f"cast_{b + a + k + 1}_back", "of": four[k % len(four)]["name"], "corner": len(four) + k, "text": f"{four[k % len(four)]['called']}, alone, seen half from the side"} for k in range(4 - len(four))]
        out.append({"id": f"{CAST}{after + a // 4 + 1}", "kind": "place", "moment": True, "flow": "cast", "of": "the people", "layout": "grid", "ground": "none", "look": LOOK, "beings": [x["name"] for x in four], "looks": {x["name"]: f"{x['called']}; {x['look']}; wears at first {x['clothes']}" for x in four}, "people": four, "fields": fields})
    return out


THEN = "_t"      # a field's name with this behind it: the same scene one beat later, its deed done


def strongest(scenes):
    """The scenes whose deed is worth a second pose, the dearest first: the one that opens the film, the great ones, a fall, the Short's own, then those with a blow in them, then the longer ones."""
    deeds = [s for s in scenes if any(str(g.get("does") or "").strip() for g in s.get("goes") or () if isinstance(g, dict)) and float(s.get("secs") or 9) >= 2.0]
    rest = deeds[1:] if deeds and deeds[0] is scenes[0] else deeds; rank = lambda s: (s.get("power") != "great", not falls(" ".join(str(g.get("does") or "") for g in s["goes"] if isinstance(g, dict))), not (s.get("short") or s.get("upright")), not s.get("hits"), -float(s.get("secs") or 0), s["n"])
    return deeds[:len(deeds) - len(rest)] + sorted(rest, key=rank)


# 2 Jan 2027: our own movement cuts hard from one painted pose to the next on a sound, and that reads as drawn animation: some second poses are painted on purpose
EARLY_S = 30.0      # two of them lie in the film's first so many seconds, where its scenes can take one
MINUTE_S, MINUTE_POSES, LONGER_S = 60.0, 4, 540.0      # four in the first minute; a film over nine minutes has 12 where another has 8 (2 Jan 2027)
ELSEWHERE = re.compile(r"\b(?:runs?|running|sprints?|dashes|races|rushes|charges|flees|marches|walks|strides|leaps|jumps|dives|flies|soars|swoops|climbs|crawls|tumbles|stumbles|falls|collapses|staggers|vanishes|disappears|"
                       r"backs? away|steps? (?:back|away|aside|out)|turns? (?:away|around|round)|leaves (?:the|them|him|her)|goes (?:off|away|out)|(?:is|are|gets) (?:thrown|flung|hurled|knocked|carried))\b", re.I)      # a deed that carries somebody elsewhere

FALL = re.compile(r"\b(?:falls?|collapses|tumbles|topples|(?:is|are|gets) (?:thrown|flung|hurled|knocked))\b(?! (?:silent|quiet|asleep|back and))", re.I)      # M6: shown as it begins and where it lands, though the body moves


def falls(does): return bool(FALL.search(str(does))) and not ELSEWHERE.search(FALL.sub("", str(does)))


def second_poses(sec=0.0, acting=None):
    """How many second poses a long film of sec seconds reserves (cell SECOND_POSES_FILM, half as many again over LONGER_S: 8 and 12); 0 where our own movement does not move the films: nothing else shows a second pose."""
    from whatifs import paintalive as PA
    try: n = int(S("SECOND_POSES_FILM", int))
    except Exception: return 0
    from whatifs import acting as AC
    if AC.on() if acting is None else acting: n //= 2      # where people act, the body moves by itself: half as many scenes need its second pose
    return max(0, n * 3 // 2 if sec > LONGER_S else n) if PA.own_only() else 0


def second_fields(n):
    """The fields they add to the pages of a film of n scenes, as its money is counted: never two scenes side by side, so half of them at most."""
    return min(second_poses((n - 1) * best_s()), (n + 1) // 2)      # n scenes are a film of about so many seconds (scenes_n)


def holds(s):
    """Will our mover take a second pose of this scene (ownfilm._fits, ownmove._same_view: the heads stay about where they are, about the same size)? Judged from its words before anything is painted: somebody is in it,
    it is long enough for two poses, and no deed of it carries anybody elsewhere; a fall may."""
    from whatifs import ownfilm as OF
    does = " ".join(str(g.get("does") or "") for g in s.get("goes") or () if isinstance(g, dict)).strip()
    return bool(s.get("who") and does and not s.get("plays") and float(s.get("secs") or 0) >= 2 * OF.POSE_S and (falls(does) or not ELSEWHERE.search(does)))


def _apart(n, taken): return not {n - 1, n, n + 1} & taken


def reserved(scenes, most):
    """The numbers of the scenes that get a second pose on purpose, `most` at most and never two side by side: two in the first 30 seconds and four in the first minute where scenes there can take one, then the
    strongest deed (strongest) of each stretch of the rest of the film, then the strongest that are left."""
    can = [s for s in strongest(scenes) if holds(s)]
    if most <= 0 or not can: return set()
    at = lambda s: float(s.get("t0") or 0); early = [s for s in can if at(s) < EARLY_S]
    pair = next(([a, b] for j, b in enumerate(early) for a in early[:j] if _apart(a["n"], {b["n"]})), None)      # the two best that are not neighbours
    got = {s["n"] for s in (pair or early[:1])[:most]}
    for s in can:
        if len(got) < min(MINUTE_POSES, most) and at(s) < MINUTE_S and _apart(s["n"], got): got.add(s["n"])
    left = most - len(got); step = (max(map(at, scenes)) + 1e-6 - MINUTE_S) / left if left > 0 else 0.0
    for k in range(left if step > 0 else 0):
        a = MINUTE_S + k * step; s = next((s for s in can if a <= at(s) < a + step and _apart(s["n"], got)), None)
        if s: got.add(s["n"])
    for s in can:
        if len(got) < most and _apart(s["n"], got): got.add(s["n"])
    return got


def laid(scenes, pages, second=()):
    """(the scenes of each page, those no page had room for), in the film's order. A scene with a second pose takes two fields of ONE page: where one field is left, the next scene that takes one goes first."""
    todo = list(scenes); out = []
    for room in pages:
        page = []
        while room:
            k = next((k for k, s in enumerate(todo) if 1 + (s["n"] in second) <= room), None)
            if k is None: break
            page.append(todo.pop(k)); room -= 1 + (page[-1]["n"] in second)
        out.append(page)
    return out, todo


def scene_sheets(scenes, people, pre="flow_", tall=False, power=None, pages=None, after=0, field_pre=None, second=None):
    """Every scene's first picture is one field, four scenes in a row a sheet; a field left over on a wide film page shows the strongest deeds one beat later (strongest, THEN), elsewhere a second choice of the last ones. pages = how many each sheet holds (paintpage), after = so many
    sheets stand before them, field_pre = the fields' own beginning where it is not the sheets'.
    second = (wide film pages alone) a SET of the scenes that have a second pose on purpose, both on one page; a left-over field then goes only to a scene our mover takes that stands beside none of them, and it is added to the set. None = as before."""
    from whatifs import paintpage as PG
    from whatifs import filmfacts as FA
    by = {x["name"]: x for x in people}; out = []; todo = list(scenes); pages = pages or [4] * math.ceil(len(todo) / 4); short = sum(pages) - len(todo); sheet_pre, pre = pre, field_pre or pre
    seen_from = lambda s: SIZES[1] if tall and AFAR.search(s["view"]) else s["view"]      # from far away people are dots on a phone
    again = lambda k: [(s, field(s["n"], pre) + "_" + "bcd"[i // len(scenes)]) for i, s in enumerate((list(scenes)[::-1] * 4)[:k])]      # second choices of the last scenes
    if second is None or tall or sheet_pre != "flow_":
        todo = [(s, field(s["n"], pre)) for s in todo] + again(short); spare = [s["n"] for s in strongest(scenes)[:short]] if short and sheet_pre == "flow_" and not tall else []
        if spare: todo = [q for s, f in todo[:len(todo) - len(spare)] for q in ([(s, f), (s, f + THEN)] if s["n"] in spare and f == field(s["n"], pre) else [(s, f)])]      # one scene alone fills a sheet with four names, never one name twice
        fours = [todo[sum(pages[:at]):sum(pages[:at]) + n] for at, n in enumerate(pages)]
    else:
        extra = sum(pages) - len(scenes) - sum(s["n"] in second for s in scenes)
        for s in strongest(scenes):
            if extra > 0 and holds(s) and _apart(s["n"], second): second.add(s["n"]); extra -= 1
        rows, left = laid(scenes, pages, second)
        while left:      # only pages of an odd size can leave one over
            more, left = laid(left, [4], second); rows += more; pages = [*pages, 4]
        fours = [[q for s in row for q in [(s, field(s["n"], pre))] + ([(s, field(s["n"], pre) + THEN)] if s["n"] in second else [])] for row in rows]
        spare = again(sum(pages) - sum(map(len, fours)))
        for four, n in zip(fours, pages):
            k = n - len(four); four += spare[:k]; del spare[:k]
    for at, (n, four) in enumerate(zip(pages, fours)):
        who = list(dict.fromkeys(w for s, _f in four for w in s["who"] if w in by))
        names = [f for _s, f in four]
        told = lambda s: {"count": how_many(s, people), **({"state": st} if (st := "; ".join(e for e in (s.get("state") or "").split("; ") if e and only_here(e, _away([*s["who"], *(s.get("also") or [])], people)) == e)) else {}), **({"under": u} if (u := underfoot(s)) else {}), **({"facts": f} if (f := FA.shot_words(s, people)) else {})}
        out.append({"id": f"{sheet_pre}{after + at + 1:02d}", "kind": "place", "moment": True, "flow": "tall" if tall else "wide", "of": as_first(four[0][0]["place"])[:60], "layout": "row" if tall else PG.SIZES[n], "ground": "none", "look": LOOK, "beings": who,
                    "looks": {w: f"{by[w]['called']}; {by[w]['look']}; wears at first {by[w]['clothes']}" for w in who}, "people": [by[w] for w in who], **({"power_seen": power_seen(power)} if power and any(s.get("power") for s, _f in four) else {}), "away": _away([*who, *(a for s, _f in four for a in s.get("also") or [])], people),
                    **FA.sheet_of([s for s, _f in four], tall), "fields": [{**({"worn": " ".join(worn(s, w) for w in s["worn"])} if s.get("worn") else {}), "name": name, **told(s), "deed": s["first"], "in": " ".join(x for x in (f"In it: {', '.join(s['who'])}." if s["who"] else "", f"Also in it: {', '.join(s['also'])}." if s.get("also") else "") if x), "text": f"{only_here(s['place'], _away([*s['who'], *(s.get('also') or [])], people), True)}. Seen {seen_from(s)}. {s['first']}" + ({"great": " THE POWER is at work here, huge, filling the picture.", "small": " THE POWER is at work here, small and quiet.", "fails": " THE POWER fails here and is seen to fail."}.get(s.get("power") if power else "", ""))} if not name.endswith(THEN) else {**_after({**s, "place": only_here(s["place"], _away([*s["who"], *(s.get("also") or [])], people), True)}, name, names, seen_from(s)), **told(s), **({"facts": f} if (f := FA.shot_words(FA.ended(s), people)) else {})} for s, name in four]})
    return out


def _after(s, name, names, view):
    """The field of a scene's second pose: nothing differs from its first picture but the bodies, whose deed is done."""
    was = name[:-len(THEN)]; does = " ".join(str(g.get("does") or "").strip().rstrip(".") + "." for g in s["goes"] if str(g.get("does") or "").strip())
    like = f"THE SAME PICTURE AS FIELD {names.index(was) + 1}, one beat later" if was in names else "One beat later"
    return {**({"worn": " ".join(worn(s, w) for w in s["worn"])} if s.get("worn") else {}), "name": name, "then": was, "deed": does, "text": f"{does} {s['place']}. Seen {view}",
            "in": " ".join(x for x in (f"{like}: the same place, the same people with the same faces and clothes{', as large, seen from the very same side; whoever falls has LANDED and lies or kneels there, all others' if falls(does) else ''} in {'their' if falls(does) else 'the same'} spots{'' if falls(does) else ', as large, seen from the very same side'}; only the bodies have moved on, and the deed is DONE: this field shows its end, not its start.", f"In it: {', '.join(s['who'])}." if s["who"] else "", f"Also in it: {', '.join(s['also'])}." if s.get("also") else "") if x)}


def field(n, pre="flow_"): return f"{pre}s{int(n):03d}"


# ------------------------------------------------------------------ K46: the hidden thing the first comment asks the viewers to find
HIDE = " Small at the very edge of this picture, easy to miss: {}."
FIND_Q = 'Is this anywhere in this picture, even small or at an edge: {}? Answer ONLY with this JSON: {{"there": true or false}}.'


def hide(paper, scenes, sheets):
    """The paper's hidden thing goes into the painting the scene of its line shows (its own, else the one it borrows: shots), and into no other. -> that scene's n; None = nothing to hide."""
    from whatifs import packaging as PKG
    x = (paper or {}).get("find"); x = x if isinstance(x, dict) else {}
    what = _t(x.get("figure") or x.get("what"), 120).rstrip("."); line = x.get("where_line", x.get("told"))      # Job 116: a figure of an earlier film that comes back is painted as its sentence says      # the line counted from 0, a scene's lines from 1
    if not what or not isinstance(line, int) or PKG.ad_risk(what): return None
    at = next((s for s in scenes if line + 1 in (s.get("lines") or [])), None)
    named = {f.get("name"): f for sh in sheets for f in sh.get("fields") or []}; have = [s for s in scenes if field(s["n"]) in named]
    if at is None or not have: return None
    lender = next((s for s in have if s["n"] == at.get("like")), None) or min(have, key=lambda s: (as_first(s.get("place")).casefold() != as_first(at.get("place")).casefold(), str(s.get("place")).casefold() != str(at.get("place")).casefold(), abs(s["n"] - at["n"]), s["n"]))      # itself where it has a painting; else as shots() borrows
    named[field(lender["n"])]["hidden"] = what; return at["n"]


def find_seen(p, script, v, film):
    """One cheap look at the finished view, one question: is the hidden thing really there? Nothing painted, no room, no answer or anything but yes = False, and then nobody is asked to find it."""
    import base64, subprocess
    from whatifs import comicfilm as CF, paintalive as PA, paintfilm as PF, release as REL, viewer as VW
    painted = (script or {}).get("painted") or {}; n = painted.get("find_in")
    k = next((k for k, s in enumerate(painted.get("shots") or []) if isinstance(s, dict) and s.get("n") == n), None)
    what = next((f["hidden"] for sh in painted.get("sheets") or [] for f in sh.get("fields") or [] if f.get("hidden")), "")
    if n is None or k is None or not what: return False
    try:
        digest = REL.sha(film); was = p.get("find_look") or ["", False]
        if was[0] == digest: return was[1]
        need = VW.look_inr(1, len(FIND_Q) + len(what))
        if not CF._fits(p, need, "check"): return False
        CF._pays(p, "the look for its hidden thing", need, "check")
        a, b = PF.shot_times(script, v)[k]
        frame = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{(a + b) / 2:.3f}", "-i", film, "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True, check=True, timeout=120).stdout
        got = PA._ask_one("You answer one question about one picture.", FIND_Q.format(what), [("image/jpeg", base64.b64encode(frame).decode())], p["id"])
        yes = isinstance(got, dict) and got.get("there") is True
        p["find_look"] = [digest, yes]; CF._keep(p); return yes
    except Exception as e: log(f"comic film {p['id']}: its hidden thing was not looked for ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); return False


def great_sheets(sheets, scenes, rows):
    """The ids of the sheets that hold a great scene: the power at its greatest, or where the paper (rows = paintfilm.paper_shots) strikes or has its climax."""
    big = {s.get("n") for s in scenes if s.get("power") == "great" or any(rows[i - 1].get(k) for i in s.get("lines") or () if 0 < i <= len(rows) for k in ("climax", "strike"))}
    return [str(sh.get("id")) for sh in sheets if any((m := re.search(r"_s(\d+)$", str(f.get("name")))) and int(m[1]) in big for f in sh.get("fields") or ())]


SHOWS = "EACH FIELD SHOWS ITS DEED AT ONE LOOK, in the middle of the movement:"      # 2 Jan 2027: the first order ends as the second one did, which got right what the first missed; paintbuy.order_key leaves this line out
DEED_MOST = 110           # letters of one deed in it


def deeds_line(fields, spots, most=DEED_MOST):
    """What must be seen in each field, by its place: the first sentence of its deed, whole words."""
    said = [(s, ("already done: " if f.get("then") else "") + _t(re.split(r"(?<=[.!?])\s", _t(f.get("deed")), maxsplit=1)[0], most).rstrip(".,;: ")) for s, f in zip(spots, fields) if isinstance(f, dict) and _t(f.get("deed"))]
    return f"{SHOWS} " + "; ".join(f"{s}: {d}" for s, d in said) + "." if said else ""


def _spots(sheet):
    from whatifs import paintpage as PG
    return (SPOTS["row6"] if sheet.get("layout") == "row6" else SPOTS["row"]) if sheet.get("flow") == "tall" else PG.SPOTS.get(sheet.get("layout"), SPOTS["grid"])


def _room(head, n):
    """Letters for each of n fields behind a beginning of `head` letters: a long order shortens every picture alike, none of them is ever cut away."""
    return max(300, (ORDER_MOST * max(4, n) // 4 - head) // max(1, n) - 40)


PLACE_LEAST = 70      # so many letters of its place a field always keeps


def _deed_first(f):
    """(a field's words with its deed first, then its place, then from where it is seen; how many of them are its deed, and its deed with the beginning of its place). Its words as they are, and 0, where they do not end with the deed."""
    text, deed = _t(f["text"]), _t(f.get("deed")); i = text.find(deed) if deed else -1
    if i <= 0: n = len(deed) if i == 0 else 0; return text, n, n
    place, at, view = text[:i].strip().rpartition(". Seen "); does = text[i:].strip()
    return (f"{does} {place}. Seen {view}" if at else f"{does} {text[:i].strip()}"), len(does), len(does) + 1 + min(PLACE_LEAST, len(place if at else text[:i]))


def _rows(fields, spots, room, was=False, keep=2):
    """The fields of an order, one line each, none longer than `room` unless its deed is: what is done is never shortened, its place is (2 Jan 2027: of a real film's 96 fields 85 had lost the end of their deed). keep = what is never cut: 2 the deed and the beginning of the place, 1 the deed, 0 nothing. was = the words in the order they had before, place first: a sheet's key is made from those."""
    hidden = lambda f: HIDE.format(f["hidden"]) if f.get("hidden") else ""
    first = lambda f: f"{f['count']} " if f.get("count") else ""
    after = lambda f: (f" Changed earlier and still so: {f['state']}." if f.get("state") else "") + (f" {f['under']}" if f.get("under") else "") + (f" FACTS: {f['facts']}." if f.get("facts") else "")
    return [f"field {k + 1} ({spots[k]}): {first(f)}{_t(f['text'] if was else _deed_first(f)[0], max(120 if was or not keep else _deed_first(f)[keep] + 1, room - len(first(f)) - len(after(f)) - len(f.get('in') or '') - len(f.get('worn') or '') - len(hidden(f)) - len(f.get('again') or '') - 2))} {f.get('in') or ''}".rstrip() + after(f) + (f" {f['worn']}" if f.get("worn") else "") + hidden(f) + (f.get("again") or "") for k, f in enumerate(fields)]      # the names and what has changed are never what is shortened


CHANGED = "CLOTHES THAT CHANGED, in every field where that one is:"      # said once a page (2 Jan 2027: 300 letters a person in each of four fields ate the place and the deed); paintbuy.order_key leaves this line out


def _once(fields):
    """(the fields of an order with each outfit that two or more of them repeat taken out, the one line that says it for all)."""
    parts = lambda f: re.split(r"(?<=picture shows\.) ", f.get("worn") or "") if f.get("worn") else []; seen = [w for f in fields for w in dict.fromkeys(parts(f))]; same = [w for w in dict.fromkeys(seen) if seen.count(w) > 1]
    if not same: return fields, ""
    brief = lambda w: f"{w.split(' now wears ')[0]} in the changed clothes."
    return [{**f, "worn": " ".join(brief(w) if w in same else w for w in parts(f))} if f.get("worn") else f for f in fields], f"{CHANGED} {' '.join(same)}"


def unshortened(sheet, said):
    """An order (without its closing line) as it stood before its fields gave that line room, made again from the sheet itself: a later job, or an order read back from a paper, comes to the same key (paintbuy.order_key)."""
    spots = _spots(sheet); fields = [f for f in sheet.get("fields") or [] if isinstance(f, dict) and f.get("text")][:len(spots)]; head, at, _rest = said.partition(f"\nfield 1 ({spots[0]}): ")
    end = next((e for e in (NONE, SIGNED) if said.endswith("\n" + e)), "")
    if not at or not end or len(re.findall(r"\nfield \d+ \(", at + _rest)) != len(fields): return said
    full, now = (_rows(fields, spots, _room(len(head), len(fields)), was) for was in (True, False))
    return "\n".join([head, *full, end]) if any(all("\n" + x[:60] in said for x in rows) for rows in (full, now)) else said      # only where these are the fields it was made from


def order(sheet, cast=()):
    """The whole order for one sheet in plain words: how it is drawn, who is in it and how they are dressed, and its four pictures. cast = the sheets of the people that go with it as pictures."""
    from whatifs import acting as AC, firsttry as FT, paintbuy as PB, paintpage as PG, scenerules as SR, tellkind as TK
    if sheet.get("flow") == "act": return AC.order(sheet)
    how = PB.style_picture(sheet); nth = ("first", "second", "third", "fourth")[1 if how else 0:]      # flow.jpg is always the first attached picture
    look = LOOK_LOVE if isinstance(sheet.get("grown"), list) else LOOK      # one kind of eyes in an order: a love sheet asks for the lovers' own
    more = [TK.GROWN] if isinstance(sheet.get("grown"), list) else []      # one cast for all kinds, its lovers said by tellkind
    beasts = bool(sheet.get("people")) and all(x.get("creature") for x in sheet["people"])      # no film star of an animal
    more = [x for x in (TK.grown("pictures"), "" if beasts else TK.people(sheet)) if x] + more
    if lit := only_here(sheet.get("film_light"), sheet.get("away")): more.append(f"THE LIGHT of this film: {lit}")
    six = sheet.get("layout") == "row6"      # K97: the own Short's upright page of six
    spots = _spots(sheet); people = sheet.get("people") or []; face = sheet.get("flow") == "cast"      # the cast sheet says what each face shows; a scene's words say it for itself
    who = "\n".join(f"{x['name']}: {x['called']}. {x['look']}. Wears at first {x['clothes']}." + (f" Face: {x['feels']}." if face and x.get("feels") else "") for x in people)
    four = f"one picture of {'six' if six else 'four'} equal tall fields side by side" if sheet.get("flow") == "tall" else PG.SAYS.get(sheet.get("layout"), PG.SAYS["grid"])
    kin = sheet.get("series") or "animated action"
    if sheet.get("flow") == "cast":
        again = [str(k + 1) for k, f in enumerate((sheet.get("fields") or [])[:4]) if str(f.get("name")).endswith("_back")]      # fewer than four people: these show one of them a second time
        but = f" in each person's first picture; the exception is field {' and '.join(again)}, somebody a second time, half from the side" if again else ""
        L = [f"Create {four}, with nothing drawn between them: the people of one 2D {kin} series. {look}",
             f"In every field ONE of them alone before a plain light grey wall: on the left the whole body from the head to the shoes, standing upright and seen from the front{but}, nine tenths of the field high; on the right the same head and shoulders once more, large. Clothes complete and closed, each colour clear. Each face shows that one's own strong feeling; nobody looks bored or empty; one skin tone per person, the same in every sheet.", "THE PEOPLE\n" + who] + [x for x in more if not x.startswith("THE LIGHT")]
    else:
        L = [f"Create {four}, with nothing drawn between them. Each field is a single frame of the same 2D {kin} series, made to be animated. {DEED} {look}"]
        places = [c for c in cast if c.get("flow") == "places"]; cast = [c for c in cast if c.get("flow") != "places"]
        for k, c in enumerate(cast): L.append(f"The {nth[k]} attached picture shows people of this film: " + ", ".join(f"{SPOTS['grid'][f.get('corner', i)]} {f['of']}" + (" half from the side" if f["name"].endswith("_back") else "") for i, f in enumerate(c.get("fields") or [])) + ". In every field they have exactly this head, this hair, these clothes and colours; take nothing else from it, not its wall and not its poses.")
        for k, c in enumerate(places, len(cast)): L.append(f"The {(['second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth'] if how else ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh'])[k]} attached picture shows THE WHOLE PLACE of field {' and '.join(map(str, c['at']))}: the very same place, now seen as the field says: the same walls, windows, doors, ground, weather and light, each thing where it stands there; take no person from it.")
        for at_, text in sheet.get("places") or []: L.append(f"THE PLACE of field {' and '.join(map(str, at_))}, its facts win over every other word: {text}" + (" This picture shows it WHOLE for the first time, with every edge and every spot in it." if set(at_) & set(sheet.get("whole") or []) else ""))
        if who: L.append("THE PEOPLE, the same in every field they are in; only those who are named in a field are in it.\n" + who)
        L.append("Every field is staged anew for a tall phone picture: where its words say left and right, set them near and far instead; the people large, the heads in the upper half and well inside the sides, the place rising over them." if sheet.get("flow") == "tall" else "Every field is a wide film picture, full to its own edges, with something near, something in the middle and something far away; every head and hand that acts lies well inside its field.")
        if sheet.get("apart"): L[-1] += SR.APART
        L.append("Every body is caught in the pose from which its movement starts, leaning, drawn back, about to spring: nobody stands like a doll. Every face is seen, from the front or half from the side, and shows what that one feels right then; nobody from behind, nothing over or before a head." + (" Whoever looks at what is behind them: the face is seen from the side, brow and eye both clear." if any(LOOKS_BACK.search(t) and not HIDES.search(t) for t in (f"{f.get('text') or ''} {f.get('deed') or ''}" for f in sheet.get("fields") or [] if isinstance(f, dict))) else "") + (" One accent colour a field, only on the thing that matters." if TK.one() else ""))
        L += more
        if sheet.get("power_seen"): L.append(sheet["power_seen"] + " It is seen only in the fields that name it.")
    if how: L.insert(0, PB.FLOW_SENTENCE)
    fields, changed = _once([f for f in sheet.get("fields") or []][:len(spots)])
    if changed: L.append(changed)
    room = _room(len("\n".join(L)), len(fields)); rows = lambda room, keep=2: _rows(fields, spots, room, keep=keep)
    end = SIGNED if sheet.get("flow") != "cast" and any(SIGN.search(f"{f.get('text') or ''} {f.get('deed') or ''}") for f in fields) else NONE
    head, most = L, ORDER_MOST * max(4, len(fields)) // 4; L = head + rows(room); shows = "" if face else deeds_line(fields, spots); over = lambda: len("\n".join([*L, shows, end])) > most
    if over():      # a full order: the deeds are said shorter in the last line, then the places end earlier; no field's own deed is ever cut
        shows = shows and deeds_line(fields, spots, 80)
        while over() and room > 300: room = min(room, max(map(len, L[len(head):]))) - 20; L = head + rows(room)
        short_, shows = shows, shows if not over() else ""
        if over(): L = head + rows(room, 1); room = max(map(len, L[len(head):]))      # a page whose people alone fill the order: the places go
        if over(): shows = short_      # deeds that no order holds: the last line says each in short, and the longest lose their last words
        while over() and room > 300: room -= 10; L = head + rows(room, 0)
    if said := FT.taught("sheets"):      # K83: what came back to the painter before; after the fields, so that no field's words are shortened for it
        see = f"{FT.SEE} {said}"
        while len("\n".join(L)) + len(see) + len(end) + 2 + len(shows) > ORDER_MOST and ". " in see: see = see.rsplit(". ", 1)[0] + "."      # a long order takes fewer sentences, or none: the painter cuts what is over off the longest field
        if len("\n".join(L)) + len(see) + len(end) + 2 + len(shows) <= ORDER_MOST: L.append(see)
    if shows: L.append(shows)
    return "\n".join(L) + "\n" + end


def refs(ep, wd, sheet, sheets, get=None, fields=None):
    """The painted sheets of the people that are in this sheet: [(sheet, its file)]. One that is not on this machine is brought from the store. K30 M6: at most CASTS_MOST, those with the most of its people."""
    from whatifs import paintbuy as PB, skins as SK
    out = []; here = set(sheet.get("beings") or [])
    have = [c for c in sheets or [] if isinstance(c, dict) and c.get("flow") == "cast" and c.get("ready") and set(c.get("beings") or []) & here]
    most = sorted(have, key=lambda c: -len(set(c.get("beings") or []) & here))[:CASTS_MOST]      # a painter takes three pictures: flow.jpg and these
    for c in [c for c in have if c in most]:
        name = PB.sheet_name(ep, c["id"]); path = os.path.join(wd, name)
        try:
            if os.path.isfile(path) or (get or SK._fetch)(c.get("kept") or name, path): out.append((c, path)); PB.STILL[path] = next((str(f["still"]) for f in c.get("fields") or () if isinstance(f, dict) and f.get("still")), "")      # K30 M3: the store knows it by its order; what is still wrong in it goes along to the eye that checks the scene
        except Exception as e: log(f"the picture of the people did not come down ({scrub(e)[:80]})", "WARN", ep)
    for name, at in sheet.get("seen_whole") or []:      # 2 Jan 2027: the place as its first picture showed it
        pic = str(((fields or {}).get(name) or {}).get("pic") or ""); path = os.path.join(wd, pic)
        if pic and len(out) < CASTS_MOST + 4:
            try:
                if os.path.isfile(path) or (get or SK._fetch)(os.path.basename(pic), path): out.append(({"flow": "places", "at": at}, path))
            except Exception as e: log(f"the picture of a place did not come down ({scrub(e)[:80]})", "WARN", ep)
    return out


# ------------------------------------------------------------------ into the painted road
def usual_inr(sec=None, ahead=False):
    """The usual rupees of one flowing film with its Short (ahead = written and directed ahead of its turn, Claude's answers at half price): its writing, voice, director, paintings (pages_inr), looks, covers and bought scenes at what they are held at. The machine's dollars are counted apart."""
    from whatifs import comicfilm as CF, costguard as CG, eyemend as EYE, paintalive as PA, paintfilm as PF, paintplan as PP, scenedirector as SD, supervisor as SUP
    sec = float(sec or CF.ORDER_S[1]); half = bool(CF.half_picture_on({"ahead": True, "step": "ready"})); by = {x["key"]: float(x["ahead_usual_inr" if ahead else "usual_inr"]) for x in CG.paid_steps("long", seconds=sec, half=half)}; n = scenes_n(sec)
    k = PA.great_most(); long = min(3, k); own = ("writing_shots", "writing_moments", "painted_sheets", "paint_sheets", "paint_shots", "pictures", "shelf_shorts")
    from whatifs import storyrun as STR; shelf = float(STR.look_usual()) if S("SHELF_ON", bool) else 0.0      # 2 Jan 2027: the look at its OWN Short's pictures alone; a further Short's stands in what that one asks (governor.SHORT_ASKS_INR), so that no number of Shorts moves the number of films
    return round(sum(v for x, v in by.items() if x not in own) + shelf + asks_n(n) * PF.ask_usual(PP.SHOTS_STEP) * (SD.ahead_share() if ahead else 1.0) + SUP.usual_inr() + pages_inr(n, CF.sheet_half({"ahead": True, "step": "ready"}), True) + PA.looks_inr(math.ceil(n / PA.LOT), True, True)
                 + short_inr(True) + greats_inr(k, long) + EYE.usual_inr({}, sec), 2)      # K38e: and the stranger who watches the finished film


def greats_inr(k, long):
    """The rupees of k great scenes, `long` of them long ones, at the price of the maker the cell GREAT_MOVERS names; one that makes no long clip gets none (long_most)."""
    from whatifs import movers as MV, paintalive as PA
    if k <= 0: return 0.0
    price = lambda secs: PA.great_inr(MV.great_kind(secs) or PA.sold(secs)); long = 0 if MV.great_kind(BEST_S) and not MV.great_kind(LONG_BEST) else long
    return long * price(LONG_BEST) + (k - long) * price(BEST_S)


def pages_inr(n, half=1.0, usual=False):
    """The usual rupees of the paintings of a film of n scenes, looks included: the people's page and the scenes' (paintpage.inr), with the second poses it reserves, never more pages than its cell allows."""
    from whatifs import falbill as FB, paintbuy as PB, paintpage as PG, paintplan as PP, storyrun as STR
    return PG.inr(min(n + second_fields(n), PG.per() * max(0, max(1, int(1.5 * PP._max())) - 1)), half, usual) + (1.0 if S("PAINT_MEND_PAGE", bool) else 1.2) * (PB.sheet_inr() * half * (FB.share() if usual else 1.0) + STR.page_look_inr(None, usual))


def usual_usd(sec=None):
    """The usual dollars of the film machine for one flowing film: its scenes less the bought ones, a quarter of them made once more, in two starts."""
    from whatifs import cloud_motion as CM, comicfilm as CF, paintalive as PA
    if PA.own_only(): return 0.0
    n = max(0, math.ceil(float(sec or CF.ORDER_S[1]) / BEST_S) - PA.great_most()); one = CM.take_s({"n": CM.grid(BEST_S), "w": PA.CLIP_W, "h": PA.CLIP_H, "tries": 1, "sharp": True})
    return round((n * one * (1 + PA.AGAIN_SHARE) + 2 * CM.takes_s([], False)) * CM.RATE, 2)


def long_most(p):
    """So many of the first scenes are cut long, for the maker of the approved clip: only as many as the film's own stop will still carry when everything else is paid; the month's machine makes no good long one."""
    from whatifs import comicfilm as CF, eyemend as EYE, movers as MV, paintalive as PA
    if MV.great_kind(BEST_S) and not MV.great_kind(LONG_BEST): return 0      # the maker of the great scenes makes no clip so long: the opening is cut for him
    kind = MV.great_kind(LONG_BEST) or PA.sold(LONG_BEST); fits = lambda inr: CF._fits(p, inr + short_inr() + EYE.aside_inr(p), "script"); k = 0
    while k < min(OPEN_MOST, PA.great_most() - 1) and PA.great_room(p, 0, kind, fits, k * PA.great_inr(kind)): k += 1
    return k


def carries(p, n, asks_inr):
    """Does the film's stop hold this flowing film whole: its director's asks, every painting (one in five made again), its Short, its bought scenes, its paid machine, what the viewer's no may cost and its own music?"""
    from whatifs import comicfilm as CF, eyemend as EYE, musicmade as MM, paintalive as PA
    k = PA.great_most(); long = min(OPEN_MOST, k)
    great = greats_inr(k, long)
    return CF._fits(p, asks_inr + pages_inr(n, CF.sheet_half(p)) + short_inr() + great + PA.moving_inr() + EYE.aside_inr(p) + MM.left_inr(p), "pictures")


def sheets_room(p, want, first=0.0):
    """How many painter sheets the film's own stop still carries, its Short's two or three kept free, and what is asked before them (first); never more than are wanted."""
    from whatifs import comicfilm as CF, paintbuy as PB, paintpage as PG, storyrun as STR
    one = PB.sheet_inr({"layout": PG.SIZES[PG.per()]}) * CF.sheet_half(p, {"layout": PG.SIZES[PG.per()]}) + STR.page_look_inr({"layout": PG.SIZES[PG.per()]})
    while want > 0 and not CF._fits(p, first + want * one + short_inr(), "pictures"): want -= 1
    return want



def counted(scenes, own):
    """M1 (2 Jan 2027), before a picture is bought: of the film's lines, how many have a painting of their own ("own"), share one with another line of their scene ("shared") or stand on a neighbour's ("lent"); how many scenes go "back" to a
    painting seen less than scenerules.BACK_S ago, and how many "empty" places come within a minute of the last one. Numbers for the log: nothing is held or bought for them."""
    from whatifs import scenerules as SR
    has = {s["n"] for s in own}; out = {"lines": 0, "own": 0, "shared": 0, "lent": 0, "back": 0, "empty": 0}; seen, bare, was = {}, None, None
    for k, s in enumerate(scenes):
        n = len(s.get("lines") or ()); out["lines"] += n; out["own" if s["n"] in has and n == 1 else "shared" if s["n"] in has else "lent"] += n; pic = s["n"]
        if s["n"] not in has and has: pic = s["like"] if s.get("like") in has else min(has, key=lambda m: (as_first(next(x for x in scenes if x["n"] == m)["place"]).casefold() != as_first(s["place"]).casefold(), abs(m - s["n"]), m))      # as shots() lends
        out["back"] += pic != was and pic in seen and s["t0"] - seen[pic] < SR.BACK_S; seen[pic] = s["t1"]; was = pic
        if s["n"] in has and not s.get("who"): out["empty"] += bare is not None and s["t0"] - bare < MINUTE_S; bare = s["t0"]
    return out


def painted_ones(scenes, most, rows=()):
    """The scenes that get a painting of their own when not all can: first a scene that goes on in the place of the one before it does without, every other one, from the film's end; never what opens the film, a great or a close one. A scene that is told by an earlier
    one's painting needs none; one whose words name a deed gives its own up only after those that name none. The scene after a strike (rows = the paper) keeps its own: after a blow the picture changes."""
    from whatifs import scenerules as SR
    struck = {k + 1 for k, s in enumerate(scenes) if any(0 < i <= len(rows) and isinstance(rows[i - 1], dict) and rows[i - 1].get("strike") for i in s.get("lines") or ())}
    keep = [k for k, s in enumerate(scenes) if not s.get("like")]; same = lambda k: k and as_first(scenes[k - 1]["place"]).casefold() == as_first(scenes[k]["place"]).casefold(); changed = lambda k: same(k) and scenes[k - 1]["place"].casefold() != scenes[k]["place"].casefold(); dear = lambda k: changed(k) or scenes[k]["t0"] < OPEN_S or scenes[k].get("close") or scenes[k].get("power") == "great" or scenes[k].get("own") == "great" or k in struck; told = lambda k: bool(scenes[k].get("own"))      # own, like: scenerules
    def back(k):      # without its own it shows the nearest painting of its place (shots): one seen a moment ago and left again, or one of another place
        near = min((j for j in keep if j != k and as_first(scenes[j]["place"]).casefold() == as_first(scenes[k]["place"]).casefold()), key=lambda j: (abs(j - k), j), default=None); return near is None or abs(near - k) > 1 and (near > k or scenes[k]["t0"] - scenes[near]["t1"] < SR.BACK_S)
    for may in (lambda k: same(k) and not dear(k) and not told(k), lambda k: not dear(k) and not told(k) and not back(k), lambda k: not dear(k) and not told(k), lambda k: not dear(k), lambda k: scenes[k].get("own") != "great" and k not in struck, lambda k: scenes[k].get("own") != "great", lambda k: True):
        for k in range(len(scenes) - 1, 0, -1):
            if len(keep) <= max(0, most): break
            if k in keep and k - 1 in keep and (k + 1 in keep or k + 1 == len(scenes)) and may(k): keep.remove(k)
    return [scenes[k] for k in keep][:max(0, most)]


def told(script, trials=None):
    """What the director hears beside his order: this film's kind, and the three newest things our own films got wrong in picture or movement."""
    from whatifs import tellkind as TK
    try: rows = [str(r.get("lesson") or "") for r in reversed(store().rows("Lessons")) if str(r.get("applies_to") or "").casefold() in EYES]
    except Exception as e: rows = []; log(f"the lessons of our own films were not read ({type(e).__name__})", "WARN")
    try:      # RULINGS K20: what our viewers' curves taught comes first: the lessons that hold, and where they left our films, the newest first
        from whatifs import longlearn as LL
        curve = [_t(re.sub(r"^OUR LONG FILM .*? lost most of its viewers at", "viewers left at", x).split(". A line of this story")[0], 110) for k, x in LL.lessons() if not k.startswith(("turn:", "longcold:"))]
    except Exception as e: curve = []; log(f"the lessons of our viewers' curves were not read ({type(e).__name__})", "WARN")
    try:      # 1 Jan 2027: the lesson book's own lines on picture and sound, measured at the seconds viewers left and stayed: what holds, and what this film tries
        from whatifs import lessons as LS
        curve = [_t(x.split("): ", 1)[-1], 130) for x in LS.writer_lines(trials, 2, picture=True)] + curve
    except Exception as e: log(f"the lesson book's lines on pictures were not read ({type(e).__name__})", "WARN")
    lines = list(dict.fromkeys(curve + [_t(re.sub(r"^(misfit|lame):\s*|, row \S+,.*$", "", x, flags=re.I), 80) for x in rows if x]))[:3]
    return "\n".join(x for x in (TK.note(script.get("paper")) or TK.one(script.get("paper")), "LEARNED FROM OUR OWN FILMS\n" + "\n".join(f"- {x}" for x in lines) if lines else "") if x)


def begin(p, script, v, wd, paper, ask=None):
    """The scenes and their sheets into script["painted"]; True = this film flows. False = the painted road as before: the cell off, already painted, or a voice without lines or times (it can never flow:
    comicfilm keeps such a film private). Everything else that stops it WAITS (comicfilm.Waits), with what is paid kept."""
    painted = script["painted"]
    if not on() or painted.get("sheets") or painted.get("flow_no"): return False
    from whatifs import acting as AC, filmfacts as FA, comicfilm as CF, comicwrite as CW, models as M, paintalive as PA, paintfilm as PF, paintpage as PG, paintplan as PP, scenedirector as SD, scenerules as SR, supervisor as SUP, tellkind as TK
    try:
        clock = PF._clock_of(v); T = PF.line_times(script, v); kept = painted.get("flow_cut") if isinstance(painted.get("flow_cut"), dict) else None
        scenes = kept["scenes"] if kept else cut(paper, T, clock)
        if clock is None or not scenes:      # what can never come right
            painted["flow_no"] = "its voice has no lines or no times"; p.pop("aside", None); PF._dump(p, script, wd)
            log(f"comic film {p['id']}: it cannot flow: {painted['flow_no']}", "WARN", p["id"]); return False
        order, paid = CF.flow_order(p), PF.shots_ordered_inr(p["id"])
        n = len(scenes); each = PG.per(); room = lambda k, c, first=0.0: min(max(1, int(1.5 * PP._max())), sheets_room(p, c + math.ceil(k / each), first)); ahead = lambda: max(0.0, asks_n(n) * PF.ask_usual(PP.SHOTS_STEP) * (SD.ahead_share() if PA.own_only() and order and order.get("may") else 1.0) - SD.back_inr(p) - paid) + SUP.usual_inr()
        if SD.usual_more_inr(p) > 0 and not carries(p, n, ahead()):      # before any wait for money: the stronger director gives way first, then the made music (bought last, out of what is left), never a moving scene
            p["director_back"] = True; CF._keep(p)
            log(f"comic film {p['id']}: its stop does not carry the whole film with the stronger director: the second reader directs", "INFO", p["id"])
        has = room(n, 1, ahead())
        if each * (has - 1) < PAINTED_LEAST * n: raise CF.Held(f"money: its stop carries {has} painter sheets for {n} scenes")      # known before anybody is asked
        p["flowing"] = True
        if not kept:      # the number of long scenes and the cut are kept before the first part is asked: they are never asked or cut again for this film
            long = long_most(p); old = [s for v in _answered(PF._answers(p, script, wd, "flow|")) for s in v[1]]
            if old: long = next((x for x in (long, 3, 2, 1, 0) if set(_cut_of(old)) <= set(_cut_of(cut(paper, T, clock, x)))), long)      # a film half asked before its cut was kept: the cut its paid parts were made of
            scenes = cut(paper, T, clock, long); painted["flow_cut"] = {"long": long, "scenes": scenes}; PF._dump(p, script, wd)
        if p.pop("flow_again", None):      # two jobs died over one part and the film has rested: that part is sent once more, and never a fourth time
            for k, was in (painted.get("asked") or {}).items():
                if k.startswith("flow|") and "shots" not in was and int(was.get("sent") or 0) >= 2 and k not in p.setdefault("flow_more", []): painted["asked"][k] = {"sent": 1}; p["flow_more"].append(k)
            PF._dump(p, script, wd)
        CF._sent(p, "paint-ask-shots")
        feel = {i: CW.felt_face(dict(l, face="" if l.get("face") == "calm" else l.get("face"))) for i, l in enumerate(script.get("lines") or [])}      # "calm" is the line form's filler, no feeling
        paper = [dict(r, face=feel[r.get("line")]) if feel.get(r.get("line")) else r for r in paper]
        from whatifs import eleven as EL
        cast_of = CF.paper_people(script.get("paper"), script.get("lines"), CF.narrator(p, script.get("paper")))
        part1 = part1_pages(p, script, wd)
        try:
            with PP.carried(PF.sheets_carried(p)): purse = PF._sheet_purse(p)      # gated on the sheets its money carries, not on all the cell allows: has and most below fit them
            with PF._booked_as(PP.SHOTS_STEP): made = direct(paper, T, clock, purse, ask or CW._door, told(script, p.get("trial_lessons") or []), PF._answers(p, script, wd, "flow|"), CW.is_power(script.get("paper")) is True, turn=turn_of(p["id"]), cast=cast_of, scenes=scenes, order=order, **({"had": part1["people"]} if part1 else {}))
        finally: CF._back_in(p)
        made, doubts = (made, []) if (read_ := (painted.get("supervisor") or {}).get("told") == SUP._sign(made)) else clothed(made)      # K83: free, before the one reading and before the first brush; what code cannot settle goes into that reading. Job 120: a reading paid on the version before mends what it read; the check below follows it
        if AC.on() and not read_: doubts = [*doubts, *FA.doubts(made, paper, clock)]      # 2 Jan 2027: all that does not fit together in the whole film, in the one list of the one reading
        made = SUP.supervise(p, script, wd, made, paper, clock, ask or CW._door, turn_of(p["id"]), doubts)      # K52: all scenes read one after the other, before any sheet is ordered
        made = SR.checked(p, made, (painted.get("supervisor") or {}).get("facts"), paper, clock)      # the viewers' rules, by code, before a picture is ordered
        made, doubts = clothed(made)      # his mends read by the same check
        if AC.on(): made = FA.settled(made, paper, clock, lambda text, level: log(f"comic film {p['id']}: {text}", level, p["id"])); made = FA.bloodless(made, paper)      # what is still wrong is taken near, or settled by the voice's own words
        if doubts: log(f"comic film {p['id']}: clothes or things that nobody could settle: " + "; ".join(f"scene {n}: {d}" for n, d in doubts)[:300], "WARN", p["id"])
        cast, buys = cast_with(felt(made["people"], paper, cast_of, script.get("paper")), made["scenes"], part1); most = room(len(made["scenes"]) + second_fields(len(made["scenes"])), buys); own = painted_ones(made["scenes"], each * (most - buys), paper)
        if part1: painted.setdefault("fields", {}).update({f["name"]: part1["fields"][f["name"]] for s in cast if s.get("part1") for f in s["fields"] if f["name"] in part1["fields"]})
        if len(own) < PAINTED_LEAST * len(made["scenes"]): raise CF.Held(f"money: {most} painter sheets, room for the first pictures of {len(own)} of its {len(made['scenes'])} scenes")
        if len(own) < len(made["scenes"]): log(f"comic film {p['id']}: {most} painter sheets at most: {len(made['scenes']) - len(own)} of its {len(made['scenes'])} scenes begin from the painting of a neighbour", "WARN", p["id"])
        if len(made["people"]) > 4 * CASTS_MOST: log(f"comic film {p['id']}: {len(made['people'])} people: {4 * CASTS_MOST} have a picture of their own, the others are painted from their words", "INFO", p["id"])
        c = counted(made["scenes"], own); log(f"comic film {p['id']}: of its {c['lines']} lines {c['own']} have a picture of their own, {c['shared']} share one with the line beside them, {c['lent']} stand on a neighbour's; {c['back']} scenes go back to a picture just seen, {c['empty']} empty places come within a minute of another", "INFO", p["id"])
        acts, laid = [], own
        if AC.on():      # 2 Jan 2027: the pages of the people who act, before the scenes' own: no more of them than the longer scenes save
            AC.followed(made["scenes"]); AC.callers(made["scenes"], clock); far = max((float(s.get("t1") or 0) for s in made["scenes"]), default=0.0)
            want = buys + math.ceil(len(own) / each) + AC.ROOM; carried = min(int(1.5 * PP._max()) + AC.MORE, sheets_room(p, want)) - buys      # what the film's own stop carries, the action pages counted too
            acts = AC.sheets(p["id"], made, own, cast, AC.most(len(own), far, second_poses(far), carried - math.ceil(len(own) / each)))
            laid = FA.first_whole(AC.shared(own)); saved = math.ceil(len(own) / each) - math.ceil(len(laid) / each)
            if saved: log(f"comic film {p['id']}: {len(own) - len(laid)} played scenes share the empty place of another: {saved} orders less", "INFO", p["id"])
        poses = second_poses(max((float(s.get("t0") or 0) + float(s.get("secs") or 0) for s in made["scenes"]), default=0.0))
        two = reserved([s for s in laid if not s.get("plays")], min(poses, each * (most - buys - len(acts)) - len(own)) if not acts else min(poses, max(0, each * (carried - len(acts)) - len(laid)))) if poses else None      # never in place of a scene's own first picture
        painted.pop("second", None)
        if two is not None:
            painted["second"] = sorted(two); early = sum(1 for s in own if s["n"] in two and float(s.get("t0") or 0) < EARLY_S)
            log(f"comic film {p['id']}: {len(two)} second poses are reserved on purpose, {early} of them in its first 30 seconds (cell SECOND_POSES_FILM: {poses} for this film's length)", "INFO", p["id"])
        sheets = cast + acts + AC.emptied(PG.lay(laid, made["people"], made.get("power_look"), two), own, made["people"])
        SR.apart(sheets, made); of_kind(sheets, script.get("paper"))
        painted.pop("find_in", None)
        if (at := hide(script.get("paper"), made["scenes"], sheets)) is not None: painted["find_in"] = at
        painted["flow"], painted["sheets"] = made, sheets; painted.pop("asked", None); PF._dump(p, script, wd)
        log(f"comic film {p['id']}: it flows: {len(made['scenes'])} unbroken scenes of {min(s['secs'] for s in made['scenes']):.1f} to {max(s['secs'] for s in made['scenes']):.1f} s, {len(made['people'])} people, {len(sheets)} painter sheets", "INFO", p["id"])
        return True
    except (CF.Waits, M.BatchLater, GoogleSignInDead): raise
    except Exception as e:
        if type(e).__name__ in OUR_FAULTS and our_fault(e): raise      # a fault of our own code goes the road of every such fault (comicfilm._ours)
        if isinstance(e, CW.Declined): raise CF.WriterNo(f"its scenes: {scrub(e)[:200]}") from e      # refused for good: no wait ends it
        _wait(p, e, painted)


def tell_held(p, now=None, held=False):
    """The one plain card of a held film, one a film: after TOLD_DAYS of waiting for its moving scenes, or at once when comicfilm would else have given it up (held)."""
    from whatifs import comicfilm as CF, notify as NT
    now = now or now_utc(); a = p.setdefault("away", {})
    if any(v for k, v in a.items() if k.endswith("_told")): return      # he has its line already
    if not held and now - (parse_iso(a.get("painted")) or now) < dt.timedelta(days=TOLD_DAYS): return
    a["flow_told"] = True; CF._keep(p, now)
    try: NT.send("slot_skipped", f"The film '{p.get('title') or p['id']}' is held: it cannot go on yet. What is paid is kept. It is finished first, by itself, when money or the service is back.", episode=p["id"], dedupe_key=f"comic_away|{p['id']}|flow")
    except Exception as x: log(f"the line about the held film was not sent: {scrub(x)[:120]}", "WARN")


def _wait(p, e, painted):
    """The film waits for its flowing scenes, as for its paintings: the day it began waiting is kept, he is told once after TOLD_DAYS, and the next job after its rest goes on from what is kept."""
    from whatifs import comicfilm as CF, comicwrite as CW, paintfilm as PF
    why = scrub(e)[:200]; why = why if why.startswith("money") or "money:" not in why else f"money: {why}"; now = now_utc()
    PF._waited(p, why, now); tell_held(p, now)
    p["flow_parts"] = sum(1 for k, v in (painted.get("asked") or {}).items() if k.startswith("flow|") and "shots" in v)      # a part that came home is something new (comicfilm._dry)
    if "two jobs died" in why: p["flow_again"] = True
    p["after"] = iso(now + dt.timedelta(hours=CF.REST_H if why.startswith("money") or isinstance(e, CW.Held) else CF.ORDER_REST_H)); CF._keep(p)      # a reply that cannot be read, or no money: the next day
    log(f"comic film {p['id']}: its flowing scenes wait ({type(e).__name__}: {why[:160]})", "WARN", p["id"])
    raise (CF.Dear if isinstance(e, (CF.Held, CW.Held)) and why.startswith("money") else CF.Waits)(why)      # "money:" held by this film or its purse = its own stop


CLOSER = 1.3      # so much nearer a borrowed painting is looked at: never the very picture of the scene before from the very same distance


def _closer(field):
    """[x, y, how much]: on the face that matters in the painting, between the two where there are two, and no nearer than keeps both."""
    a = field.get("face") or [.5, .4]; b = field.get("face2") or a
    return [round((a[0] + b[0]) / 2, 3), round((a[1] + b[1]) / 2, 3), round(max(1.15, min(CLOSER, .5 / (abs(a[0] - b[0]) / 2 + .08))), 3)]


def closer(x):
    """The closer look a view or its plan carries, or None."""
    L = x.get("was") or x.get("layers") or []; return L[0].get("closer") if L and isinstance(L[0], dict) else None


def shots(flow, fields):
    """One shot a scene: its own painting alone, the camera at rest (the clip carries it). A scene whose painting was not made begins from the nearest one of its place."""
    from whatifs import acting as AC
    have = {}; scenes = flow["scenes"]; by = {x["name"]: x for x in flow["people"]}; bare = {s["n"] for s in scenes if s.get("stage")}
    for s in scenes:
        f = next((f for f in (field(s["n"]), field(s["n"]) + "_b") if (fields.get(f) or {}).get("pic")), None)
        if f: have[s["n"]] = f
    if not have: return []
    out = []
    for s in scenes:
        near = min([n for n in have if n not in bare] or have, key=lambda n: (lambda q: (as_first(q).casefold() != as_first(s["place"]).casefold(), q.casefold() != s["place"].casefold(), abs(n - s["n"]), n))(next(x for x in scenes if x["n"] == n)["place"])); own = s["n"] in have
        floor = s["floor"] if s.get("stage") and s.get("floor") in have else None; own = own or floor is not None      # 2 Jan 2027: it is played on the empty place of another scene
        pic = have[floor] if floor is not None else have.get(s["n"]) or have[near]; was = out[-1] if out else None
        if not own and s.get("like") in have: near, pic = s["like"], have[s["like"]]      # the voice explains: where it happened is seen again (scenerules)
        close = None if own or (was and was["layers"][0]["place"] == pic and was["flow"].get("closer")) else _closer(fields.get(pic) or {})      # two borrowers in a row: near, then whole
        src = s if own else next(x for x in scenes if x["n"] == near); play = AC.borrowed(src["stage"], src, s) if src.get("stage") else None      # its place was painted empty: whoever acts is played over it
        if play: close = None
        out.append({"n": s["n"], "lines": list(s["lines"]), "t0": s["t0"], "t1": s["t1"], "secs": s["secs"], "layers": [{"place": pic}], "camera": "still", "size": "whole", "words": (s["who"] or [""])[0], "hits": copy.deepcopy(s["hits"]),
                    "flow": {**{k: copy.deepcopy(s[k]) for k in ("place", "view", "first", "goes", "worn", "also", "book", "state", "under", "changes", "event") if k in s}, "who": [by[w] for w in s["who"] if w in by], **({"away": [w for w in by if w not in s["who"]]} if s.get("book") else {}), **({"close": True} if s.get("close") else {}), **({"power": s["power"], "power_look": flow["power_look"]} if s.get("power") and flow.get("power_look") else {}), **({} if own else {"lent": near}), **({"closer": close} if close else {}), **({"stage": play} if play else {})}})
    return out


def marked(plan, shot):
    """The plan of a scene carries the name of its order: a scene told anew is a new clip, its painting stays."""
    if isinstance(plan, dict) and isinstance((shot or {}).get("flow"), dict) and plan.get("layers"):
        plan.pop("letters", None); plan["layers"][0]["flow"] = hashlib.sha256(json.dumps([shot["flow"].get("goes"), shot["flow"].get("who"), shot.get("n"), *([shot["flow"]["worn"]] if shot["flow"].get("worn") else []), *([shot["flow"]["stage"]] if shot["flow"].get("stage") else []), *(["near"] if shot["flow"].get("nearer") else [])], sort_keys=True).encode()).hexdigest()[:12]
        if shot["flow"].get("closer"): plan["layers"][0]["closer"] = shot["flow"]["closer"]
    return plan


def flows(x):
    """Is this view one painting that is played on as a whole scene?"""
    L = x.get("layers") or [] if isinstance(x, dict) else []
    if isinstance((x or {}).get("was"), list): L = x["was"]
    return bool(L) and isinstance(L[0], dict) and bool(L[0].get("flow"))


# ------------------------------------------------------------------ the order for the machine
NUMBER = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def _n(s): return NUMBER[max(0, min(10, int(round(s))))]


def steps(shot, skip=0.0, secs=None):
    """The deeds of a scene that fall into this stretch of it, on its own clock; the one that is under way when it begins comes first."""
    goes = [g for g in (shot.get("flow") or {}).get("goes") or [] if isinstance(g, dict)]; end = skip + float(secs or shot.get("secs") or MOST_S); out = []
    for k, g in enumerate(goes):
        till = goes[k + 1]["at"] if k + 1 < len(goes) else end
        if till > skip + (.6 if skip else 0) and g["at"] < end - .6: out.append({"at": max(0.0, round(g["at"] - skip, 2)), "does": g["does"], **({"lands": round(g["lands"] - skip, 2)} if skip + .3 < (g.get("lands") or 0) < end else {})})
    return out or [{"at": 0.0, "does": g["does"]} for g in goes[-1:]]


FIXED = (" One fixed shot from one place: what fills the picture at the start still fills it at the end. Bodies, faces and cloth move fast, with weight and force, from the first frame to the last. "
         "Only the people drawn here are ever in the picture, each with the same face, the same ink lines, colours and light as drawn, and every coat, sweater and shirt stays on and closed as drawn. No cut, no text.")      # word for word what kept heads, people and clothes in the ten clips of 30 Dec 2026


BEAST = re.compile(r"\b(?:bull|ox|bear|lion|wolf|hawk|eagle|bird|pig|rat|fox|horse|goose|swan|dog|cat|fish|frog|snake)-\w+ ", re.I)      # "bull-necked" grew horns (31 Dec 2026)
TRADE = re.compile(r"\b(?:sailor|seaman|officer|captain|steward|soldier|guard|policeman|fireman|doctor|nurse|waiter|knight|judge|priest|pilot|butcher|baker|cook|worker)$", re.I)      # a trade brings its uniform along: a sailor in an oilskin got a collar and a cap
KEEPS = (" The camera is locked and the framing never changes: a close-up stays a close-up, and everybody is seen exactly as far as in the first picture, to the last frame. Everybody keeps the very same face, hair and closed clothes. "
         "Bodies, faces and cloth move fast, with weight and force. Nobody else comes in. No cut, no text.")      # 31 Dec 2026: of 116 scenes ordered with whole outfits, "smooth round head" and the power's whole story 94 broke (bald heads, open coats, boots under a close-up, a second man to do the deed); these words keep them


HAT = re.compile(r"\b(?:hat|cap|helmet|crown|turban|bonnet|hood\w*)\b", re.I)


def haired(who): return any(HAT.search(str(x.get("clothes"))) or HAIR.search(re.sub(r"\b(?:no|without|hair only)\b[^,;.]*", "", str(x.get("look")))) for x in who)


OUTER = [re.compile(r"\b(?:" + w + r")\b", re.I) for w in ("\\w*coat|jacket|oilskin|uniform|cloak|cape|gown|dress|robe|armou?r|suit|kimono|sari", "sweater|hoodie|jersey|jumper|cardigan|pullover", "\\w*-?shirt|blouse|tunic")]


def shown(x, all_=True):
    """How the month's machine is told of somebody: body, hair, hat and the one thing worn on top. A word for what the picture does not show (a shirt under a coat, boots under a close-up) brings it in."""
    called = plainly(x["called"])
    if x.get("creature"): return called
    head = TRADE.sub("woman" if re.search(r"\b(?:she|her|woman)\b", f"{called} {x.get('look')}", re.I) else "man", BEAST.sub("", re.split(r",|\s(?:in|with|wearing)\s", called, maxsplit=1)[0]).strip())
    if not all_: return head
    has = [b.strip() for b in str(x.get("look")).split(",") if HAIR.search(b) or re.search(r"\b(?:bald|shaved)\b", b, re.I)]; c = str(x.get("clothes")); wears = [re.sub(r"^(?:an?|the) ", "", b.strip(" .")) for b in re.split(r"[,;]", c)]
    on = [] if re.search(r"\b(?:until|over (?:the|it|his|her)|later|then|underneath|under)\b", c, re.I) else [b for b in wears if HAT.search(b)][:1]
    top = next((b for o in OUTER for b in wears if o.search(b)), "") if not re.search(r"\b(?:until|over (?:the|it|his|her)|later|then|underneath|under)\b", c, re.I) else ""      # an outfit that changes in the film is left to the picture
    on += [top] if top and top not in on else []
    return head + (f" with {' and '.join(has)}" if has else "") + (f" in the {' and the '.join(on)}" if on else "")


def _lands(g): return f" It comes down with its whole force at second {_n(g['lands'])}, not before." if (g.get("lands") or 0) - g["at"] >= 1.5 else ""


LOOKS_BACK = re.compile(r"\b(?:(?:look|glance|stare|peer|turn|spin|whirl|twist)s?|(?:look|glanc|star|peer|turn|spinn|whirl|twist)ing)\b[^.;]{0,30}\b(?:back|behind|round|around|away|over (?:his|her|their|one|the) shoulder)\b", re.I)
HIDES = re.compile(r"\b(?:hid(?:e|es|ing|den)|cover(?:s|ed|ing)?|bur(?:y|ies|ied))\b[^.;]{0,30}\b(?:face|eyes)\b|\bfaceless\b|\bfrom behind\b", re.I)      # the story hides this face on purpose


def _looks_back(S_):
    """1 Jan 2027: a hero's head was an empty ball for four seconds: who looks back is seen from the side, and not for long. [] = nobody does, or the story hides this face."""
    t = " ".join(str(g["does"]) for g in S_); return ["Whoever looks back shows the face from the side, brow and eye both clear, and turns it to us again within a second."] if LOOKS_BACK.search(t) and not HIDES.search(t) else []


def _told(S_, secs, who, names, label, bought=False):
    """The deeds at their seconds, everybody said by what the picture shows of them: names(x) = what stands for x in a deed, label(x) = what is said in its place."""
    from whatifs import packaging as PKG, paintalive as PA
    said_ = []
    for k, g in enumerate(S_):
        does = " ".join(x for x in re.split(r"(?<=[.!?])\s+", PA.plain([g["does"]])) if not PKG.ad_risk(x)); left = secs - g["at"]
        does = plainly(BEAST.sub("", does))
        for n, w in sorted(((n, w) for n, x in enumerate(who) if not x.get("creature") for w in names(x) if w), key=lambda q: -len(q[1])):      # the longest first, and each through a mark of its own: nobody's look is taken for another one's name
            does = re.sub(r"(?:\bthe\s+)?(?<![-\w])" + re.escape(PA.plain([re.sub(r"^the ", "", w, flags=re.I)]).rstrip(".")) + r"(?![-\w])", lambda m, n=n: f"\x01{n}\x02" if m[0][0].isupper() else f"\x03{n}\x02", does, flags=re.I)
        does = re.sub("([\x01\x03])(\\d+)\x02", lambda m: (lambda c: c[0].upper() + c[1:] if m[1] == "\x01" and (not m.start() or does[:m.start()].rstrip()[-1:] in ".!?") else c)(PA.plain([label(who[int(m[2])])]).rstrip(".")), does)
        if does: said_.append((f"For the first {_n(S_[1]['at'])} seconds: " if not k and len(S_) > 1 and S_[1]["at"] >= 1.5 else "At once: " if not k else f"For the last {_n(left)} seconds: " if k == len(S_) - 1 and 1.5 <= left <= 3.4 and not bought else "Then: " if g["at"] < 1 else f"At second {_n(g['at'])}: ") + does + _lands(g))
    return said_ + _looks_back(S_)


def kept(shot, S_, secs, who, film="a big animated action film", how="fast, with weight and force"):
    """The order of a scene whose people have hair, for the month's machine: the picture says what is there, the words only what is done."""
    from whatifs import paintalive as PA
    f = shot.get("flow") or {}
    said_ = _told(S_, secs, who, lambda x: [x["name"]], lambda x: shown(x, False))
    act = " ".join(said_) or "Everybody in the picture goes on from this very moment."; look = f.get("power_look") if f.get("power") == "great" else None      # a small one stands in the picture: named, it lit glasses that were none of it
    light = f" The {look['colour']} light drawn in the picture flares up as it works." if look else "" if PA.WET.search(act) else PA.CLEAR
    return ("The picture is the first frame of a hand-drawn 2D adventure drama for grown-ups with clean ink lines. In it: " + "; ".join(PA.plain([shown(x)]) for x in who) + f". ONE unbroken {_n(secs)}-second shot of {film}. " + act + light + KEEPS.replace("fast, with weight and force", how))


def _mentioned(x, text): return any(re.search(r"(?<![-\w])" + re.escape(w) + r"(?![-\w])", text, re.I) for f in _forms(x) for w in (f, re.sub(r"^the ", "", f, flags=re.I)))


COPIED = re.compile(r"\b(?:cop(?:y|ies|ied)|doubles|doubled|twins?|clones?|multipl\w+|splits? in two|a second (?!blow|later|time|ago)\w+|two of (?:him|her|them))\b", re.I)      # a scene whose deed is to make more of somebody is told no count


def bought(shot, S_, secs, who, clip, film, how, kind):
    """The order of a bought scene whose people have hair. Every bought scene starts from the painting (paintalive.great), so who is in it is said short (shown) and no garment is listed again.
    Who the painting's words do not name and a deed does may not be in it: how he looks is told whole."""
    from whatifs import paintalive as PA, tellkind as TK
    f = shot.get("flow") or {}; first = str(f.get("first") or ""); goes = " ".join(str(g.get("does")) for g in f.get("goes") or [])
    later = [x for x in who if first and not _mentioned(x, first) and _mentioned(x, goes)]
    here = [x for x in who if x not in later and not (first and not _mentioned(x, first) and _mentioned(x, str(f.get("left_out") or "")))]      # a second try leaves deeds out, and with them who came in by one
    act = " ".join(_told(S_, secs, who, lambda x: [x["called"], plainly(x["called"]), x["name"], x.get("was"), plainly(str(x.get("was") or ""))], lambda x: _label(x, who)[:1].lower() + _label(x, who)[1:], True)) or "Everybody in the picture goes on from this very moment."
    if clip > secs + .7: act += f" All of this is done by second {_n(secs)}; then everybody goes on moving in the same way to the end."
    look = f.get("power_look") if f.get("power") == "great" else None      # a small one stands in the picture: named, it grew a glowing sign (31 Dec 2026)
    light = f" The {PA.plain([look['colour']]).rstrip('.')} light drawn in the picture flares up as it works." if look else "" if PA.WET.search(act) else PA.CLEAR
    one = actor(str(S_[0]["does"]), who) if S_ else None; lead = PA.plain([_label(one, who)]).rstrip(".") if one else "The one whose moment it is"; quick = "clearly and fast enough" if kind not in TK.MOVES else "clearly"
    acts = f"{lead} acts with the whole body, {quick}" + (", the others answer with their bodies, smaller, each a moment later, and everybody stays in motion" if len(who) > 1 else ", and stays in motion")
    once = f", and each of these {NUMBER[len(here)]} is there exactly once" if len(here) > 1 and not COPIED.search(goes) else ""
    return ("Make a video from this picture. The picture is the first frame of a hand-drawn 2D adventure drama for grown-ups with clean ink lines. "
            + (f"In it: {'; '.join(PA.plain([shown(x)]).rstrip('.') for x in here)}. " if here else "") + f"Everybody keeps the very same face, hair and closed clothes{once}. "
            + "".join(PA.plain([f"{_label(x, who)} looks so: {x.get('look')}; wears {x.get('clothes')}"]).rstrip(".") + ". " for x in later)
            + f"Make ONE unbroken {_n(clip)}-second scene of {film}: no cut. " + acts + ". The camera moves with them like a film camera. " + act
            + (" Heavy, fast and full of life," if kind not in TK.MOVES else f" Bodies move {how},") + " clear poses, every movement goes on into the next. Whatever changes stays changed." + light
            + (" Only what is in the picture or told here is ever seen" if later else " Only what is in the picture is ever seen") + ", no text, no music, no speech.")


def _forms(x): return [f for f in dict.fromkeys((str(x.get("called") or ""), plainly(str(x.get("called") or "")), shown(x, False), str(x.get("name") or ""), str(x.get("was") or ""), plainly(str(x.get("was") or "")))) if f]


def actor(does, who):
    """Whose moment a deed is: the first person it names, or None."""
    found = [(m.start(), k, x) for k, x in enumerate(who) for f in _forms(x) if (m := re.search(r"(?<![-\w])" + re.escape(f) + r"(?![-\w])", does, re.I))]
    return min(found, key=lambda q: q[:2])[2] if found else None


def _label(x, who):
    """The shortest words that point at x and at nobody else here."""
    head = shown(x, False) if sum(shown(y, False).casefold() == shown(x, False).casefold() for y in who) == 1 else plainly(x["called"])
    return head[:1].upper() + head[1:]


_UNSEEN = re.compile(r"\b(?:no|not|nobody|nothing|none|never|without|lost|gone|missing)\b|n't\b", re.I)


def as_it_is(book, who, away=()):
    """What the script supervisor's line of a scene says is in the picture, people by how they are pointed out; what is not there, and whoever is not (away), is left out, for a word for it brings it in."""
    gone = [re.compile(r"(?<![-\w])" + re.escape(n) + r"(?![-\w])") for n in away]
    said_ = "; ".join(c.strip(" .") for c in str(book or "").split(";") if c.strip(" .") and not _UNSEEN.search(c) and not any(n.search(c) for n in gone))
    for x in sorted(who, key=lambda q: -len(q["name"])): said_ = re.sub(r"(?<![-\w])" + re.escape(x["name"]) + r"(?![-\w])", lambda _m, c=plainly(x["called"]): c, said_)
    return f"Kept as it is: {said_}." if said_ else ""


def other_way(shot, why):
    """The same scene for a second try after `why` it was refused: its first deed only, of one person; of the thing that failed only what is seen; the others smaller (paintalive.order)."""
    from whatifs import paintalive as PA
    f = shot.get("flow") or {}; who = f.get("who") or []; goes = f.get("goes") or []
    if not goes: return shot
    does = re.split(r"(?<=[.!?])\s+", str(goes[0].get("does") or "").strip())[0]
    heads = "|".join(re.escape(h) for h in sorted({h for x in who for h in _forms(x)}, key=len, reverse=True)) or r"(?!)"
    both = re.match(rf"({heads}) and (?:{heads})(?: both)? (.+)$", does, re.I)
    if both: does = f"{both[1]}, alone, moves to {both[2]}"
    does = re.split(rf";|,? (?:while|until|as) |, and | and their | and (?=(?:{heads})(?![-\w]))", does, flags=re.I)[0].rstrip(" .,!?")
    seen = PA.seen_of(why, len(who))
    flow = dict(f, left_out=" ".join(str(g.get("does")) for g in goes), goes=[{"at": 0.0, "does": " ".join([does + "."] + ["The others answer smaller."] * (len(who) > 1) + ["Every movement runs one way, on to the last picture."] + seen + [k for k in [as_it_is(f.get("book"), who, f.get("away") or ())] if k])}])      # one short deed ends early, and the model played it backwards to fill the clip
    if PA.THING.search(why or ""): flow.pop("power_look", None)      # the power's light is what may have grown into the thing that was not there
    return dict(shot, flow=flow)


def words(shot, skip=0.0, secs=None, clip=0.0, kind=""):
    """The order for a scene: what is drawn stays, who does what, everybody's clothes by name. For the month's machine: one deed and its tail (FIXED). clip = the seconds of a bought clip, which carries more:
    the deeds in their order and at their seconds, a camera that goes along; what comes after the scene is never seen."""
    from whatifs import packaging as PKG, paintalive as PA, tellkind as TK
    film, how = TK.MOVES.get(kind, ("a big animated action film", "fast, with weight and force"))
    secs = float(secs or shot.get("secs") or MOST_S); S_ = steps(shot, skip, secs); now = (shot.get("flow") or {}).get("worn") or {}; who = [dict(x, clothes=now[x["name"]], was=x["called"], called=called_now(x["called"], now[x["name"]])) if x["name"] in now else x for x in (shot.get("flow") or {}).get("who") or []]; power = (shot.get("flow") or {}).get("power_look"); said_ = []
    made = float(clip or MOST_S)
    if secs > made: S_ = [dict(g, at=round(g["at"] * made / secs, 2), **({"lands": round(g["lands"] * made / secs, 2)} if g.get("lands") else {})) for g in S_]; secs = made      # a long scene that was not bought: the machine's five seconds, played slower (paintalive._speed)
    if haired(who): return bought(shot, S_, secs, who, clip, film, how, kind) if clip else kept(shot, S_, secs, who, film, how)
    for k, g in enumerate(S_):
        does = " ".join(x for x in re.split(r"(?<=[.!?])\s+", hairless(PA.plain([g["does"]]), who)) if not PKG.ad_risk(x)); left = secs - g["at"]
        bares = {x["name"]: PA.plain([plainly(x["called"])]).casefold() for x in who}; names_ = {x["name"].casefold() for x in who}
        swap = lambda word, x, t: re.sub(r"(?<!round-headed )\b" + re.escape(word) + r"\b", lambda m, c=PA.plain([x["called"]]): c[0].upper() + c[1:] if m[0][0].isupper() else c, t, flags=re.I)
        for x in who:      # first whoever's name is how another one is pointed out: said by his own look
            if x["name"].casefold() in {b for n, b in bares.items() if n != x["name"]}: does = swap(PA.plain([x["name"]]), x, does)
        for x in who:
            if x.get("was") and x["was"] != x["called"]: does = re.sub(r"(?:\bthe\s+)?\b" + re.escape(PA.plain([plainly(x["was"])]).removeprefix("the ")) + r"\b|" + re.escape(PA.plain([x["was"]])), lambda m, c=PA.plain([x["called"]]): c[0].upper() + c[1:] if m[0][0].isupper() else c, does, flags=re.I)      # K30 O: what he is called by is gone
            bare = PA.plain([plainly(x["called"])])
            if bare != x["called"] and (bare.casefold() not in names_ or bare.casefold() == x["name"].casefold()): does = swap(bare, x, does)
        if does: said_.append((f"For the first {_n(S_[1]['at'])} seconds: " if not k and len(S_) > 1 and S_[1]["at"] >= 1.5 else "At once: " if not k else f"For the last {_n(left)} seconds: " if k == len(S_) - 1 and 1.5 <= left <= 3.4 and not clip else "Then: " if g["at"] < 1 else f"At second {_n(g['at'])}: ") + does + _lands(g))
    if who: said_ += _looks_back(S_)
    if clip and clip > secs + .7: said_.append(f"All of this is done by second {_n(secs)}; then everybody goes on moving in the same way to the end.")
    act = " ".join(said_) or "Everybody and everything in the picture goes on from this very moment."; dressed = "; ".join(PA.plain([f"{x['called']}: {x['clothes']}"]) for x in who if x.get("clothes"))
    struck = power if not clip or (shot.get("flow") or {}).get("power") == "great" else None      # a bought scene where the power is not at work hears nothing of it: named, it grew a glowing sign (31 Dec 2026)
    clear = "" if struck or PA.WET.search(act) else PA.CLEAR
    head = "Make a video from this picture. The picture is the first frame. Keep its drawn style, ink lines and colours and everybody in it exactly as drawn" + (f", in the same clothes from the first to the last frame, all of them on and closed: {dressed}. " if dressed else ". ")
    if struck: act += " " + (f"The {PA.plain([struck['colour']]).rstrip('.')} light drawn in the picture flares up as it works." if clip else PA.plain([power_seen(struck)]))
    fixed = FIXED if who else PA.PLACE
    if any(x.get("creature") for x in who): fixed = fixed.replace("Only the people drawn here are ever in the picture, each with the same face,", "Only those drawn here are ever in the picture, each with the same head,")      # an animal is no person
    if not clip: return head + f"ONE unbroken {_n(secs)}-second scene of {film}. " + act + clear + fixed.replace("fast, with weight and force", how)
    one = actor(str(S_[0]["does"]), who) if S_ else None; lead = PA.plain([_label(one, who)]).rstrip(".") if one else "The one whose moment it is"; quick = "clearly and fast enough" if kind not in TK.MOVES else "clearly"
    drag = ("hair and " if any(HAIR.search(re.sub(r"\b(?:no|without|hair only)\b[^,;.]*", "", str(x.get("look")))) for x in who) else "") + "cloth a moment behind, " if who else ""      # no hair is named where nobody has any: the model paints what it is told of
    acts = f"{lead} acts with the whole body, {quick}" + (", the others answer with their bodies, smaller, each a moment later, and everybody stays in motion" if len(who) > 1 else ", and stays in motion")
    return (head + f"Make ONE unbroken {_n(clip)}-second scene of {film}: no cut. " + (acts if who else "Everything in it moves the whole time") + ". The camera moves with them like a film camera. " + act +
            (" Heavy, fast and full of life," if kind not in TK.MOVES else f" Bodies move {how},") + " clear poses, " + drag + "every movement goes on into the next." + clear + " Only what is in the picture is ever seen, no text, no music, no speech.")


def again_part(s):
    """What read() is told of a scene that is told again: a scene that had a third deed keeps the room for it."""
    return {**{k: s[k] for k in ("n", "lines", "t0", "t1", "secs")}, **({"long": True} if len((s.get("flow") or {}).get("goes") or []) > STEPS_MOST else {})}


def again(p, script, idxs, extra, v, wd, ask=None, keep=0.0, only=None):
    """What the viewer or the check named: those scenes alone are told anew over the paintings they have (nothing is painted again), and get new clips. The changed lines come back; none = the scenes stand."""
    from whatifs import comicwrite as CW, paintalive as PA, paintfilm as PF, paintplan as PP, scenedirector as SD
    painted = script["painted"]; flow = painted["flow"]; todo = [k for k, s in enumerate(painted.get("shots") or []) if (only is None or k in only) and isinstance(s, dict) and isinstance(s.get("flow"), dict) and {n - 1 for n in s.get("lines") or []} & set(idxs)]
    if not todo: return []
    try:
        rows = PF.paper_shots(script, v); clock = PF._clock_of(v); old = [painted["shots"][k] for k in todo]; part = [again_part(s) for s in old]
        prompt = (f"PEOPLE (they stand)\n{json.dumps(flow['people'])}\n{power_seen(flow.get('power_look'))}\nA viewer has seen the finished film and says: {_t(extra, 1200)}\nThe paintings stand as they are. Answer for each scene with its n, goes, close and hits alone: not the old deed reworded but a bigger, simpler one from the painted pose, that mends what was said and tells the words." + (' Each scene\'s "book" says what is true in it (who holds whom, what is torn or lost): the new deed keeps it.' if any(s["flow"].get("book") for s in old) else "") + "\nSCENES\n"
                  + "\n".join(json.dumps({"n": s["n"], "secs": s["secs"], "words": " ".join(w for w, _a in said(s, rows, clock)), **({"long": True} if again_part(s).get("long") else {}), **{k: s["flow"][k] for k in ("place", "view", "first", "goes", "power", "worn", "book") if k in s["flow"]}, "who": [x["name"] for x in s["flow"]["who"]]}) for s in old))
        brief = re.sub(r"\nPEOPLE\. .*?(?=\nEach scene:)", "", asked(), flags=re.S)      # the people stand: nobody is described anew, and the power's one look stands above
        brief = re.sub(r'\n"(?:place|who|wears|view|first)":[^\n]*', "", brief)      # only what is read back is asked for
        brief = re.sub(r"Answer: \{.*\Z", lambda _m: 'Answer: {"scenes": [{"n": 1, "goes": [{"on": "", "does": "..."}], "close": false, "hits": [{"on": "...", "what": "..."}]}]}, every scene below, in order.', brief, flags=re.S)
        stands = {s["n"]: {"place": s["flow"]["place"], "view": s["flow"].get("view", ""), "first": s["flow"]["first"], "who": [x["name"] for x in s["flow"]["who"]]} for s in old}      # the paintings stand: read() takes these from the scene itself
        def whole(d):
            if not isinstance(d, dict) or not isinstance(d.get("scenes"), list): return d
            return dict(d, scenes=[dict(x, **stands[int(x["n"])]) if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit() and int(x["n"]) in stands else x for x in d["scenes"]])
        hears = told(script); system = DIRECTOR + "\n\n" + of_order(brief, hears) + f"\n{hears}\nSOUNDS: " + ", ".join(PP.hit_names())
        money = PF._purse(p, "check", keep)
        go = lambda who: CW.ask_read(PP._PaintPurse(money), SD.counting(money, len(part), ask or CW._door) if who else ask or CW._door, PP.SHOTS_STEP, system, prompt, lambda d: read(whole(d), part, rows, clock, flow["people"]), **({"role": who} if who else {}))      # who is who stands: only the deeds are taken
        with PF._booked_as(PP.SHOTS_STEP): _people, new = SD.directed(money, len(part), go)      # the mend is the scene director's too
    except Exception as e: log(f"comic film {p['id']}: its scenes were not told again ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p["id"]); return []
    told_ = {s["n"]: s["goes"] for s in new}; right = {s["n"]: s["goes"] for s in clothed(dict(flow, scenes=[dict(y, goes=told_.get(y["n"], y["goes"])) for y in flow["scenes"]]))[0]["scenes"]}      # K83: the new deeds read by the same check of who has what
    new = [dict(s, goes=right.get(s["n"], s["goes"])) for s in new]
    changed = set()
    for k, s in zip(todo, new):
        shot = painted["shots"][k]
        if s["goes"] == shot["flow"]["goes"]: continue
        shot["flow"]["goes"], shot["hits"] = s["goes"], s["hits"] or shot["hits"]; plan = painted["plans"][k]
        shot["flow"].pop("close", None); shot["flow"].update({"close": True} if s.get("close") else {})      # the new telling's own word: paintalive.dearest ranks by it
        had = PA.name_of(plan) if PA.name_of(plan) in ((painted.get("alive") or {}).get("views") or {}) else plan.get("flow_was"); painted["plans"][k] = {**marked(PA.bare(plan), shot), **({"flow_was": had} if had else {})}; changed |= {n - 1 for n in shot["lines"]} & set(idxs)
        scene = next((x for x in flow["scenes"] if x["n"] == shot["n"]), None)
        if scene:
            scene["goes"], scene["hits"] = copy.deepcopy(shot["flow"]["goes"]), copy.deepcopy(shot["hits"])
            scene.pop("close", None); scene.update({"close": True} if s.get("close") else {})
    if changed and wd: PF._dump(p, script, wd)
    return sorted(changed)


# ------------------------------------------------------------------ the Short: every scene painted anew, upright
def short(lid, script, p, ups, src, lost, keep, fits, buy=None, look=None):
    """The phone version's flowing views, each from an upright painting of its own with the same people: (the views, who would still be lost). A painting that is not made leaves its view as the wide film's painting gives it."""
    try: return _short(lid, script, p, ups, src, lost, keep, fits, buy, look)
    except Exception as e: log(f"the upright scenes of {p.get('ep')} were not painted ({type(e).__name__}: {scrub(e)[:120]}): the wide film's paintings serve", "WARN", p.get("ep")); return ups, lost


def _lower(path, w=1080, h=1920):
    """How far (in frame widths) an upright painting is set down: it is narrower than the phone, and of the height that must go, most goes at the bottom, where captions and the apps' rows cover the picture."""
    from PIL import Image
    with Image.open(path) as im: W, H = im.size
    return round(max(0.0, H * max(w / W, h / H) - h) * .3 / w, 4)


SHORT_OWN_S = 40.0        # the seconds of pictures of a usual Short (scenecut.RUN_S: a scene of 20 to 45 s, with what leads to it)
def short_inr(usual=False):
    """What a film's Short still needs under its film's stop: three upright sheets, one in five made again, and the look at its clips. usual = with that look as it is billed, for the plan."""
    from whatifs import paintalive as PA, paintbuy as PB, storyrun as STR
    if PA.own_only(): return math.ceil(SHORT_OWN_S / best_s() / 4) * (1.0 if usual else 1.5) * (PB.sheet_inr() + STR.page_look_inr(None, usual))      # one painting carries 5 to 6.5 of its seconds: two sheets; at most one of them is painted once more
    return 3 * 1.2 * (PB.sheet_inr() + float(STR.look_usual() if usual else STR.look_inr())) + PA.looks_inr(1, True, usual)


def _tall_views(ups, shots_):
    """[(place, view, its shot)] of the views that show a flowing scene."""
    return [(i, P, shots_[P["at"]]) for i, P in enumerate(ups) if isinstance(P, dict) and isinstance(P.get("at"), int) and 0 <= P["at"] < len(shots_) and isinstance(shots_[P["at"]].get("flow"), dict) and not shots_[P["at"]]["flow"].get("stage")]


def _played(ups, shots_):
    """The places of the views whose people act: the film's own pages are staged upright (acting), nothing is painted for them and nobody in them is lost."""
    return {i for i, P in enumerate(ups) if isinstance(P, dict) and isinstance(P.get("at"), int) and 0 <= P["at"] < len(shots_) and (shots_[P["at"]].get("flow") or {}).get("stage")}


def _tall_scenes(views):
    """(the scenes to paint upright, {number: (seconds skipped, shot)}): one painting a scene, in the pose from which the part that is shown begins."""
    begin_ = {}
    for _i, P, s in views:
        skip = float((P.get("trim") or {}).get("skip") or 0); begin_[s["n"]] = min(begin_.get(s["n"], (skip, s))[0], skip), s
    scenes = []
    for n, (skip, s) in begin_.items():
        f = s["flow"]; now = steps(s, skip, max(1.0, s["secs"] - skip))[0]["does"]
        scenes.append({"n": n, "place": f["place"], "view": f["view"], "who": [x["name"] for x in f["who"]], **({"worn": f["worn"]} if f.get("worn") else {}), **{k: f[k] for k in ("state", "under", "changes") if f.get(k)}, **({"power": f["power"]} if f.get("power") else {}), **({"also": f["also"]} if f.get("also") else {}), "first": f["first"] if skip < 1.0 else f"{f['first']} It is painted a moment later, as this begins: {now}"})
    return scenes, begin_


def _tall_paint(lid, script, ep, up, sheets, begin_, src, keep, fits, buy, look):
    """The painter of upright sheets for the Shorts of film `lid` (booked on the film: its stop is the one that is asked); its answer: paint(sheet), False = no room for it."""
    from whatifs import paintbuy as PB, paintfilm as PF, sellers as SL, skins as SK, storyrun as STR
    one = PB.sheet_inr() + float(STR.look_inr())
    pay = buy or (lambda kind, text, _ep, path, refs=(): SL.buy(kind, text, lid, path, refs=refs, model=PB.film_painter(lid, kind)))      # K89D: its own painter
    PB.deed_share(up, sheets, great_sheets([sh for sh in sheets if not up["tried"].get(sh["id"])], of(script)["scenes"], PF.paper_shots(script)))      # K33 e: the Short's own third
    fields_ = (script.get("painted") or {}).get("fields") or {}
    def wide(f):
        """The wide film's own painting of this field's scene, None where it borrows another's: the upright one is held beside it."""
        s = begin_[int(re.search(r"_s(\d+)", f["name"])[1])][1]; pic = str((fields_.get(s["layers"][0]["place"]) or {}).get("pic") or "")
        if s["flow"].get("lent") or not pic: return None
        path = os.path.join(src, pic)
        try:
            if not os.path.isfile(path): os.makedirs(os.path.dirname(path), exist_ok=True); SK._fetch(os.path.basename(pic), path)
        except Exception: pass
        return path if os.path.isfile(path) else None
    def paint(sh):
        """One upright sheet: False = no room for it under the film's stop."""
        if all(f["name"] in up["fields"] for f in sh["fields"]) or up["tried"].get(sh["id"], 0) >= 2: return True
        price = PB.sheet_inr(sh) + float(STR.look_inr()) if sh.get("layout") == "row6" else one
        if not fits(price): log(f"the upright scenes of {ep}: no room for the sheet {sh['id']} under the film's stop", "WARN", ep); return False
        up["tried"][sh["id"]] = up["tried"].get(sh["id"], 0) + 1; keep(); cast = refs(lid, src, sh, (script.get("painted") or {}).get("sheets"), fields=(script.get("painted") or {}).get("fields"))
        rec = PB.sheet_ready(ep, dict(sh, text=order(sh, [c for c, _f in cast]), refs=[("", f) for _c, f in cast], beside=[wide(f) for f in sh["fields"]]), src, buy=pay, pays=lambda need: fits(need), look=look, tally=(up, keep))
        if rec.get("ready"): up["fields"].update({f["name"]: os.path.relpath(f["file"], src).replace(os.sep, "/") for f in rec["fields"] if f.get("ok")}); up.setdefault("cut", []).extend(rec.get("cut") or ()); up["tried"][sh["id"]] = 2; keep()      # taken, also with a field left out: never looked at or paid again
        else: log(f"the upright sheet {sh['id']} of {ep} is not usable: {rec.get('fault')}", "WARN", ep)
        return True
    return paint


def _tall_lay(ups, views, up, src):
    """Each view whose scene has an upright painting shows it: the places in `ups` that were changed."""
    from whatifs import paintshot as PS, skins as SK
    done = set()
    for i, P, s in views:
        pic = next((up["fields"][f] for f in (field(s["n"], "up_"), field(s["n"], "up_") + "_b") if f in up["fields"]), None)
        if not pic: continue
        path = os.path.join(src, pic)
        if not os.path.isfile(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            try: SK._fetch(os.path.basename(pic), path)
            except Exception: pass
        if not os.path.isfile(path): continue
        skip = float((P.get("trim") or {}).get("skip") or 0); Q = PS.film([PS.place(pic)], secs=P["secs"], camera={"push": [1, 1]}, w=1080, h=1920, fps=P.get("fps") or 30)
        Q["layers"][0]["shift"] = [0, _lower(path)]
        Q["layers"][0]["flow"] = hashlib.sha256(json.dumps([s["n"], round(skip, 2), s["flow"]["goes"]], sort_keys=True).encode()).hexdigest()[:12]; Q["at"] = P["at"]
        if P.get("trim"): Q["trim"] = copy.deepcopy(P["trim"])
        ups[i] = Q; done.add(i)
    return done


def _found(lost, done): return [x for x in lost if not (re.match(r"shot (\d+):", x) and int(re.match(r"shot (\d+):", x)[1]) - 1 in done)]


def _short(lid, script, p, ups, src, lost, keep, fits, buy, look):
    from whatifs import scenerules as SR
    flow, shots_ = of(script), (script.get("painted") or {}).get("shots") or []
    if not on() or not flow: return ups, lost
    views = _tall_views(ups, shots_); scenes, begin_ = _tall_scenes(views)
    acted = _played(ups, shots_)
    if not scenes: return ups, _found(lost, acted)
    ep, up = p["ep"], p.setdefault("flow_up", {"fields": {}, "tried": {}}); sheets = scene_sheets(scenes, flow["people"], pre="up_", tall=True, power=flow.get("power_look"))
    SR.apart(sheets, flow); of_kind(sheets, script.get("paper"))
    paint = _tall_paint(lid, script, ep, up, sheets, begin_, src, keep, fits, buy, look); has = lambda n: any(f in up["fields"] for f in (field(n, "up_"), field(n, "up_") + "_b"))
    for sh in sheets:
        if not paint(sh): break
    gone = [s for s in scenes if not has(s["n"]) and any(up["tried"].get(sh["id"], 0) >= 2 and any(f["name"] in up["fields"] for f in sh["fields"]) for sh in sheets if any(f["name"] == field(s["n"], "up_") for f in sh["fields"]))]
    # K96 2: one only cut off by its field is not painted again for that: the wide film's painting of its scene serves. One whose wide view is borrowed joins the page ordered anyway; the Short's first picture alone may be bought by itself.
    cut = [s for s in gone if field(s["n"], "up_") in up.get("cut", ())]; bare = [s for s in cut if begin_[s["n"]][1]["flow"].get("lent")]; gone = [s for s in gone if s not in cut]
    gone = (gone + bare)[:4] if gone else [s for s in bare if s is scenes[0]]
    if gone:      # left out as wrong while its neighbours were right: painted once more, one sheet a Short; wrong again = the wide painting serves
        more = dict(scene_sheets(gone, flow["people"], pre="up_", tall=True, power=flow.get("power_look"))[0], id="up_again"); of_kind([more], script.get("paper"))
        if paint(more): up["tried"]["up_again"] = 2; keep()      # no room today is no try
    done = _tall_lay(ups, views, up, src) | acted
    log(f"phone version {ep}: {len(done)} of its {len(ups)} views have an upright painting of their own", "INFO" if len(done) == len(views) else "WARN", ep)
    return ups, _found(lost, done)


# ------------------------------------------------------------------ the further Shorts: their first picture and their deed, upright
def opening_views(views, k):
    """Of a Short's views [(place, view, shot)], one a scene, those whose pictures are painted upright, k at most: the scene it begins with, then its deeds, the strongest first (strongest)."""
    if not views or k < 1: return []
    by = {}
    for v in views: by.setdefault(v[2]["n"], v)
    first = views[0][2]["n"]
    told = [{"n": n, "secs": s["secs"], "goes": s["flow"].get("goes"), "hits": s.get("hits"), "power": s["flow"].get("power")} for n, (_i, _P, s) in by.items()]
    deeds = [s["n"] for s in strongest(told) if s["n"] != first]
    return [by[n] for n in [first, *deeds, *(n for n in by if n != first and n not in deeds)][:k]]


def openings(lid, script, p, up, shorts, src, lost, k, keep, fits, buy=None, look=None):
    """A further Short of a film is staged from the wide paintings; this paints its first picture and the picture of its deed upright (k pictures a Short). All such pictures of the further Shorts still to be made go together on as few upright pages as possible.
    shorts = the views of each of those Shorts, this one (p) first. up = the film's record of these pages. fits(rupees) is asked for ALL the pages before one is bought: no = nothing is bought and the Short is made as before.
    -> (this Short's views, who would still be lost). A painting that is not made leaves its view as it was."""
    ups = shorts[0]
    try: return _openings(lid, script, p, up, shorts, src, lost, k, keep, fits, buy, look)
    except Exception as e: log(f"the upright openings of {p.get('ep')} were not painted ({type(e).__name__}: {scrub(e)[:120]}): it is staged from the wide paintings", "WARN", p.get("ep")); return ups, lost


def _openings(lid, script, p, up, shorts, src, lost, k, keep, fits, buy, look):
    from whatifs import paintbuy as PB, scenerules as SR, storyrun as STR
    flow, shots_, ups = of(script), (script.get("painted") or {}).get("shots") or [], shorts[0]
    if not on() or not flow or k < 1: return ups, lost
    for key, empty in (("fields", {}), ("tried", {}), ("asked", {})): up.setdefault(key, empty)
    has = lambda n: any(f in up["fields"] for f in (field(n, "up_"), field(n, "up_") + "_b"))
    want, begin_ = {}, {}
    for views_ in shorts:
        mine = _tall_views(views_, shots_); scenes, starts = _tall_scenes(mine); by = {s["n"]: s for s in scenes}
        for _i, _P, shot in opening_views(mine, k):
            n = shot["n"]
            if n not in want and not has(n) and up["asked"].get(str(n), 0) < 2: want[n], begin_[n] = by[n], starts[n]
    if want:
        scenes = [want[n] for n in sorted(want)]; m = len(scenes)
        pages = [6] * (m // 6) + ([4] if 0 < m % 6 <= 4 else [6] if m % 6 else [])      # as few as there can be: a page of four, or of six
        sheets = scene_sheets(scenes, flow["people"], pre="open_", tall=True, power=flow.get("power_look"), pages=pages, field_pre="up_")
        for sh, n in zip(sheets, pages):      # named by its scenes: a job that broke off over a page finds it again, paid once
            sh["id"] = "open_" + "_".join(str(q) for q in sorted({int(re.search(r"_s(\d+)", f["name"])[1]) for f in sh["fields"]}))
            if n == 6: sh["layout"] = "row6"
        SR.apart(sheets, flow); of_kind(sheets, script.get("paper"))
        cost = sum(PB.sheet_inr(sh if sh["layout"] == "row6" else None) + float(STR.look_inr()) for sh in sheets)
        if fits(cost):
            paint = _tall_paint(lid, script, f"{lid}_open", up, sheets, begin_, src, keep, fits, buy, look)
            for sh in sheets:
                before = up["tried"].get(sh["id"], 0)
                if not paint(sh): break
                if up["tried"].get(sh["id"], 0) > before:      # it was ordered; a page that was taken is never ordered again for a picture left out of it
                    taken = up["tried"][sh["id"]] >= 2
                    for n in want:
                        if any(f["name"].startswith(field(n, "up_")) for f in sh["fields"]): up["asked"][str(n)] = 2 if taken else up["asked"].get(str(n), 0) + 1
            keep()
        else: log(f"scene of {lid}: no money for the upright openings of its further Shorts (Rs {cost:.0f}, {len(sheets)} page(s)): the Short is made as before", "INFO", p.get("ep"))
    views = _tall_views(ups, shots_); done = _tall_lay(ups, views, up, src); acted = _played(ups, shots_)
    if done:      # what this Short shows is on its own record too: a mend of it finds them (scenemend)
        names = [f for i, _P, s in views if i in done for f in (field(s["n"], "up_"), field(s["n"], "up_") + "_b") if f in up["fields"]]
        p["flow_up"] = {"fields": {f: up["fields"][f] for f in names}, "tried": {}}; keep()
    log(f"phone version {p.get('ep')}: {len(done)} of its {len(ups)} views have an upright painting of their own (its first picture and its deed)", "INFO", p.get("ep"))
    return ups, _found(lost, done | acted)
