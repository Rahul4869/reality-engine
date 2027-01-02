"""THE FACTS OF A FILM (2 Jan 2027, his 2001 and 2002). See docs/CURRENT/SYSTEM.md."""
# THE FACTS OF A FILM (2 Jan 2027, his 2001 and 2002): nothing in a film may contradict itself. The director writes each place once, before its first shot, and in every shot where each one is; code compares
# neighbours, and the words with the pictures, before a picture is paid. What it finds goes into the ONE reading of all scenes that is paid anyway (supervisor); what is still wrong then is taken near, where the spot
# does not show, and the painter gets the facts in the same words in every picture of the place. Pure but for its marks on the scenes: no network, no money.
from __future__ import annotations
import re

CAMS = ("from the front", "from the left side", "from the right side", "from above", "near")
SPOTS = ("far left", "far middle", "far right", "left", "middle", "right", "near left", "near middle", "near right")
BODIES = {"standing": r"stand(?:s|ing)?|stood|upright|on (?:his|her|their) feet", "sitting": r"sit(?:s|ting)?|sat|seated", "kneeling": r"kneel(?:s|ing)?|knelt|on (?:his|her) knees|crouch\w*|squat\w*", "lying": r"l(?:ies|ying|ay)\b|flat on|on (?:his|her) back",
          "leaning": r"leaning|leans|slumped", "hanging": r"hang(?:s|ing)?|dangl\w+", "running": r"run(?:s|ning)?|sprint\w*", "walking": r"walk(?:s|ing)?|strid\w+", "crawling": r"crawl\w*", "riding": r"rid(?:es|ing)|driv(?:es|ing)", "swimming": r"swim\w*|float\w*", "flying": r"fl(?:ies|ying)|falling"}
MOVING = ("running", "walking", "crawling", "riding", "swimming", "flying")      # a body on its way: the next picture may show it further on, or arrived
HOURS = {"dawn": r"dawn|sunrise|daybreak|first light", "morning": r"(?:early )?mornings?", "noon": r"noon|midday", "afternoon": r"afternoon", "dusk": r"dusk|sunset|evenings?|twilight|nightfall", "night": r"night(?:time)?|midnight|moonlight|moonlit"}
LIT = {"dawn": "pale early light, a low cold sun, no lit windows", "morning": "pale clear morning light, a low sun, no evening glow and no lit windows", "noon": "full daylight from high above, short shadows", "afternoon": "warm full daylight, long shadows, no lit windows", "dusk": "low orange evening light, the first lit windows", "night": "dark, lit only by what the place itself has"}
NEXT = {"dawn": ("morning",), "morning": ("dawn", "noon"), "noon": ("morning", "afternoon"), "afternoon": ("noon",), "dusk": ("night",), "night": ("dusk",)}      # seen alike: no fault of a picture
SAID_HOUR = re.compile(r"\b(?:(?:that|this|one|the next|next|the same|the following|early|late in the|in the|on \w+day) (morning|afternoon|evening|night)|at (dawn|sunrise|noon|midday|dusk|sunset|night|midnight|nightfall))\b", re.I)
WEATHER = {"snow": r"snow\w*|blizzard", "rain": r"rain\w*|downpour|storm", "fog": r"fog\w*|mist\w*", "sun": r"sunny|blue sky|sunlight|clear sky"}
NUM = {w: k for k, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
NUM.update({"thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000, "dozen": 12})
ORD = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth twentieth thirtieth top last".split()
LENGTH = re.compile(r"\b((?:(?:a|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|\d[\d,]*)[ -])*(?:hundred|thousand|\w+|\d[\d,]*)) (yards?|metres?|meters?|feet|miles?|kilometres?|kilometers?|storeys?|stories)\b", re.I)
METRES = {"yard": .91, "metre": 1, "meter": 1, "feet": .3, "mile": 1609, "kilometre": 1000, "kilometer": 1000, "storey": 3, "storie": 3}
TIGHT = re.compile(r"\b(narrow|tight|small|little|tiny|cramped|alley\w*|lane|a few steps (?:wide|across))\b", re.I)
FOLK = r"men|women|people|guards|soldiers|strangers|boys|girls|children|kids|friends|brothers|sisters|others|workers|officers|cops|policemen|hunters|players|prisoners|guests|riders|masked men|snipers|agents"
HEADS = re.compile(rf"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+) ((?:\w+ )?(?:{FOLK}))\b", re.I)
FLOOR = re.compile(rf"\b({'|'.join(ORD)}) (floor|storey|window|door|row|seat|house|step|room|balcony|car)\b(?: (?:from|on) the (left|right|top|bottom))?", re.I)
COLOURS = "black white red blue green yellow orange purple brown grey gray golden gold silver pink".split(); COLOUR = re.compile(rf"\b({'|'.join(COLOURS)})\b[ -](\w+)", re.I)
HAIR = re.compile(r"\b(black|dark|brown|blond|blonde|fair|red|ginger|grey|gray|white|silver|golden|bald)\b(?:[ ,-]+\w+){0,2}?[ -]?(?:hair\w*|haired|head\b)|\bbald\b", re.I); DARK = {"black": "dark", "brown": "dark", "blonde": "fair", "blond": "fair", "golden": "fair", "gray": "white", "grey": "white", "silver": "white", "ginger": "red"}
SIDE = re.compile(r"\b(?:on|to|from|at|into) (?:the|his|her|your|my|its|their) (?:far )?(left|right)\b(?! (?:man|woman|one|thing|time|moment|answer|word|place|to)\b)|\b(?:his|her|your|my|the) (left|right) (hand|arm|leg|foot|eye|knee|shoulder|side|door|window|pocket)\b|\bturn(?:s|ed)? (left|right)\b", re.I)
FALLS = re.compile(r"\b(thrown (?:forward|down|off|aside|sideways|against|through)|(?:is|are) (?:flung|hurled|jerked)|jerks (?:back|away|forward)|fall(?:s|ing)?|fell|drops? (?:dead|down|to)|collaps\w+|thrown back|goes down|is hit|struck)\b", re.I)
PARTS = ("cause", "moment", "effect", "reaction"); WONDER = {"happens": "it happens", "empty": "the empty place", "impossible": "the impossible thing, with the face of who cannot believe it"}
VIOLENT = re.compile(r"\b(shot(?! (?:of|glass))|shoots|stabs|stabbed|struck|strikes|hits|is hit|was hit|killed|kills|dies|died|explod\w+|blew up|crash(?:es|ed)|brought (?:\w+ )?down|knocked (?:out|down)|slap(?:s|ped)|punch(?:es|ed)|run over|ran over|bites|bitten)\b", re.I)
GUN = re.compile(r"\b(shot|shoots|bullet|rifle|gun\w*|sniper|stab\w*|knife|brought (?:\w+ )?down)\b", re.I); LIGHT = re.compile(r"\b(slap\w*|push\w*|shov\w*|stumbl\w*|trip\w*)\b", re.I)
MARK = re.compile(r"\b(blood\w*|red patch|dark patch|red stain|stain\w*|wound\w*|torn|hole|burn\w*|scorch\w*)\b", re.I); PAIN = re.compile(r"\b(pain\w*|agony|gasp\w*|scream\w*|teeth|jerk\w*|thrown|flung|eyes wide|mouth open\w*|crumpl\w*|grimac\w*|doubled up)\b", re.I)
DOWN = re.compile(r"\b(lies|lying|flat on|lie still|still on|dead|lifeless|down on)\b", re.I); GONE = re.compile(r"\b(dead|lifeless|unconscious|does not move|motionless|lies still|lying still|eyes closed|eyes empty)\b", re.I); WHOLE = re.compile(r"\b(unhurt|unharmed|no wound|no blood|without a (?:mark|scratch|wound)|unmarked|clean coat|not a scratch|whole again)\b", re.I)
BACK = re.compile(r"\b((?:got|get|gets|stood|stand|rose|rise|woke|wake) (?:back )?up again|(?:came|come|comes|brought \w+|bring \w+) back (?:to life|from the dead)|alive again|rose from the dead)\b", re.I)
BLOOD = "Blood is a dark red patch on the cloth and a few drops on the ground, seen at once: no open wound, no spray"
NEAR_VIEW = "near, the head and shoulders alone, the place behind soft"
MOST = 40      # findings in one list

_t = lambda x, n=160: " ".join(str(x or "").encode("ascii", "ignore").decode().split())[:n].strip(" .;,")
_has = lambda rx, text: re.search(rf"\b(?:{rx})\b", str(text or ""), re.I)
here = lambda s: str(s.get("place") or "").partition(" Now: ")[0].strip().casefold()


def on():
    """With our acting alone: a film made the former way is asked for what it was asked before."""
    from whatifs import acting as AC
    return AC.on()


def say():
    """What the director is asked for beside each scene."""
    return ("""FACTS. Nothing in the film may contradict itself. Each thing is written ONCE and holds until you write that it changes: code carries it on. Repeat nothing.
The FIRST scene in each place, and only that one, has "facts": {"is": what the place is, "size": how wide, long or high in the story's OWN words (a hundred yards is a very wide square, never a narrow street), "left", "right", "far", "near": what stands at each edge as seen from the front, "floor": which floor, window or door matters, in the story's words, "ground", "weather", "hour": dawn, morning, noon, afternoon, dusk or night, as the voice says it, "light": where it comes from}, a few words each. A later scene there has "hour" or "weather" only where the voice says it is another one.
"at": {name: [spot, body, hands, to]} only for whoever is seen in that place for the FIRST time; later only for whoever begins otherwise because the voice says so. Everybody else stands, holds and looks as the picture before left him, and is in it ("who") as long as he is there and the place is seen wide. spot = one of """ + ", ".join(SPOTS) + """, in the place as seen from the front, whatever the camera does; body = standing, sitting, lying, kneeling, leaning, hanging, running ...; hands = what they hold and in which hand, or ""; to = whom or what they face.
"moves": {name: [spot, body]} only for whoever the picture SHOWS changing, where he ends. Nobody changes place or posture between two pictures.
"cam": one of """ + ", ".join(f'"{c}"' for c in CAMS) + """, only where it is another one than in the last scene there.
"from": [who, whom] where somebody shoots, throws, strikes, calls or looks across the place: the two face each other, and whoever is hit falls AWAY from there.
What somebody sits, leans or lies on belongs to the place and is named in its facts. Counted people are counted: "six men and you" are seven, each another person. A floor, a number, a colour, a distance, left and right stand in "first" as the voice says them. Who is far and small stands in "who" too and has the same hair and clothes as near.
EVENTS. Whatever happens to somebody or something, told or shown, is SEEN whole: "event" in each scene that shows a part of it: {"name": the same few words in all its scenes, "shows": [out of "cause", "moment", "effect", "reaction"]}, and once, in its first scene, "cause": who or what and from which side, and "stays": what is seen on the body or thing from then on. Cause: before it strikes, the rifle fires, the hand swings. Moment: the very instant, never skipped. Effect: the jerk away from the cause, the knees give way, a dark red patch spreads on the cloth, the fall, he lies still; the glass breaks; the door stands open. Reaction: pain or horror in his own face, then in somebody else's. One scene may show two or three of them. The force fits the cause: a rifle shot is no stumble, a slap no knock-out; whoever is shot is thrown AWAY from the shot, goes down and lies still, and as an act that is "to": struck and thrown down. What happens again and again is seen to have happened before: its old traces in the same spots.
THE WONDER of the film is the event named "wonder": its "shows" are "happens" (it happens; he lies there), "empty" (the SAME framing without him, or the body lying dead) and "impossible" (the same framing once more: he is there again, caught half way up, rising into view, whole and unhurt, with the face of who cannot believe it; never suddenly standing): three pictures, all within the first thirty seconds.""")


def spot(x):
    w = _t(x, 40).lower().replace("-", " ").replace("centre", "middle").replace("center", "middle"); side = next((k for k in ("left", "right") if k in w.split()), "middle"); deep = "far " if re.search(r"\b(far|back|behind|end)\b", w) else "near " if re.search(r"\b(near|front|close)\b", w) else ""
    return deep + side if re.search(r"left|right|middle|far|near|back|front|end|close|behind", w) else ""


def body(x): return next((k for k, rx in BODIES.items() if _has(rx, x)), "")


def read(x, who, names):
    """The facts of one scene of the director's answer, {} where none are written."""
    out = {}; whom = lambda w: next((n for n in names.get(_t(w, 120).casefold(), []) if n in who), None)
    f = x.get("facts") if isinstance(x.get("facts"), dict) else {}
    if got := {k: v for k in ("is", "size", "left", "right", "far", "near", "floor", "ground", "weather", "light") if (v := _t(f.get(k), 110))}: out["facts"] = got
    for d in (f, x):
        h = next((k for k, rx in HOURS.items() if _has(rx, d.get("hour"))), "")
        if h: out.setdefault("facts", {})["hour"] = h; out["hour"] = h
    if w := _t(x.get("weather"), 60): out["weather"] = w
    if (c := _t(x.get("cam"), 40).lower()) and (c := next((k for k in CAMS if k.replace("from the ", "").replace("from ", "") in c), "")): out["cam"] = c
    at, moves = {}, {}
    for key, into in (("at", at), ("moves", moves)):
        for w, v in (x.get(key) if isinstance(x.get(key), dict) else {}).items():
            v = v if isinstance(v, (list, tuple)) else str(v).split(","); v = [_t(q, 80) for q in v] + [""] * 4; n = whom(w)
            if n and (spot(v[0]) or body(v[1])): into[n] = {"spot": spot(v[0]), "body": body(v[1]) or body(v[0]), **({"hands": v[2], "to": v[3]} if key == "at" else {})}
    if at: out["at"] = at
    if moves: out["moves"] = moves
    if isinstance(x.get("from"), (list, tuple)) and len(x["from"]) == 2 and whom(x["from"][1]): out["from"] = [whom(x["from"][0]) or _t(x["from"][0], 60), whom(x["from"][1])]
    e = x.get("event") if isinstance(x.get("event"), dict) else {}; shows = [q for q in (e.get("shows") if isinstance(e.get("shows"), list) else [e.get("shows")]) if q in PARTS or q in WONDER]
    if _t(e.get("name"), 50) and shows: out["event"] = {"name": _t(e["name"], 50).lower(), "shows": shows, **{k: v for k in ("cause", "stays") if (v := _t(e.get(k), 110))}, **({"who": w} if (w := [n for n in who if re.search(rf"\b{re.escape(n)}\b", _t(e.get("name"), 50) + " " + _t(e.get("stays"), 110), re.I)]) else {})}
    if isinstance(x.get("ends"), list) and (g := [_t(q, 50).lower() for q in x["ends"] if _t(q, 50)]): out["ends"] = g
    return out


KEYS = ("facts", "hour", "weather", "cam", "at", "moves", "from", "event", "ends")


def take(scene, change, people):
    """A scene with the facts of a mend put in."""
    names = {k: [p["name"]] for p in people for k in (p["name"].casefold(), str(p.get("called")).casefold())}; got = read(change, scene["who"], names)
    for k in KEYS:
        if k in change and k in got: scene[k] = {**(scene.get(k) or {}), **got[k]} if isinstance(got[k], dict) and k not in ("moves", "event") else got[k]
    if isinstance(change.get("moves"), dict) and not change["moves"]: scene.pop("moves", None)
    return scene


def plans(scenes):
    """{place: its facts}, as first written."""
    out = {}
    for s in scenes:
        if s.get("facts") and here(s): out[here(s)] = {**s["facts"], **{k: v for k, v in out.get(here(s), {}).items()}}
    return out


def told_of(done):
    """For the next part of the same film: the places that stand, as its director reads them."""
    return [{"place": s["place"].partition(" Now: ")[0], "facts": plans(done)[here(s)]} for s in {here(q): q for q in done[::-1] if q.get("facts")}.values()]


def number(words):
    w = [q for q in re.split(r"[\s-]+", str(words).lower().replace(",", "")) if q not in ("a", "and")]; total, now = 0, 0
    for q in w or ["one"]:
        v = int(q) if q.isdigit() else NUM.get(q)
        if v is None: continue
        if v in (100, 1000): now = (now or 1) * v; total += now if v == 1000 else 0; now = 0 if v == 1000 else now
        else: now += v
    return total + now


def metres(text):
    """[(as said, metres)]"""
    return [(m[0], n * next(v for k, v in METRES.items() if m[2].lower().startswith(k))) for m in LENGTH.finditer(str(text or "")) if (n := number(m[1]))]


def screen(cam, where):
    """Where in the PICTURE a spot of the plan is seen: left, middle or right. From a side, near and far become the sides."""
    if not where: return ""
    side, deep = where.split()[-1], where.split()[0] if " " in where else ""
    if cam == "from the left side": return {"near": "right", "far": "left"}.get(deep, "middle")
    if cam == "from the right side": return {"near": "left", "far": "right"}.get(deep, "middle")
    return side


_DEEP = {"far": 2, "": 1, "near": 0}
def _xy(where): w = where.split(); return ({"left": -1, "middle": 0, "right": 1}[w[-1]], _DEEP[w[0] if len(w) > 1 else ""])
def _end(s, n):
    """Where somebody is when this picture is over, as shown."""
    a = dict((s.get("at") or {}).get(n) or {}); m = (s.get("moves") or {}).get(n) or {}
    for act in s.get("acts") or []:      # an act that crosses the picture moves him too
        if act.get("who") == n and not m and act.get("goes") in ("left", "right") and a.get("spot") and act.get("how") != "near": a["spot"] = " ".join([*a["spot"].split()[:-1], act["goes"]])
    return {**a, **{k: v for k, v in m.items() if v}}


def followed(scenes):
    """What the director did not write is taken from the picture before, in that place; the acts stand where the plan says."""
    last, hour, cams = {}, {}, {}
    for s in scenes:
        k = here(s); at = s.setdefault("at", {}) if s.get("who") else {}; was = last.setdefault(k, {})
        for n in s.get("who") or []:
            old = was.get(n) or {}; now = at.get(n) or {}
            if old or now: at[n] = {**{q: old.get(q, "") for q in ("spot", "body", "hands", "to")}, **{q: v for q, v in now.items() if v}}
        if not s.get("cam") and cams.get(k): s["cam"] = cams[k]
        if s.get("cam") and s["cam"] != "near": cams[k] = s["cam"]
        if not s.get("hour"): s["hour"] = hour.get(k) or (s.get("facts") or {}).get("hour") or ""
        if s["hour"]: hour[k] = s["hour"]
        else: s.pop("hour")
        for a in s.get("acts") or []:
            if side := screen(s.get("cam"), (at.get(a["who"]) or {}).get("spot")): a["at"] = side
        for n in at: was[n] = _end(s, n)
        if not at: s.pop("at", None)
    return scenes


AGAIN = re.compile(r"\b(again and again|over and over|(?:every|each) (?:single )?(?:night|day|morning|time)|for the \w+(?:[- ]\w+)? time|(?:\w+[- ])?(?:dozen|hundred|thousand|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ]\w+)? times)\b", re.I)
TRACES = re.compile(r"\b(traces?|marks?|prints?|holes?|scratch\w*|scars?|worn|rows? of|stains?|dents?|piles?|tall(?:y|ies)|notches|old|earlier|others? like|many)\b", re.I)


def missing(a, b):
    """Whoever the picture before left in this place and this wide picture of it does not have: [name]. Near, or where it says that he goes, nobody is missing."""
    if here(a) != here(b) or not here(a) or b.get("cam") == "near" or re.search(r"\b(near|close|face|head|hands?|alone|empty)\b", f"{b.get('view')}", re.I) or "empty" in (b.get("event") or {}).get("shows", []): return []
    went = lambda n: re.search(rf"\b{re.escape(n)}\b[^.]*\b(leaves?|gone|goes (?:out|away|off)|runs? (?:out|away|off)|vanish\w*|disappears?|is taken|carried (?:out|away|off))\b", f"{_shown(a)} {_shown(b)}", re.I)
    return [n for n in a.get("at") or {} if n not in (b.get("who") or []) and not went(n)]


def _shown(s): return " ".join([str(s.get("first") or ""), *(str(g.get("does") or "") for g in s.get("goes") or [])])


def neighbours(scenes, people, words):
    """[(scene, kind, sentence)]: two pictures in a row in one place that do not fit together. words = {scene: what is spoken over it}."""
    out = []; called = {p["name"]: p.get("called") or p["name"] for p in people}
    for a, b in zip(scenes, scenes[1:]):
        if here(a) != here(b) or not here(a): continue
        if gone := missing(a, b): out.append((b["n"], "who", f"{' and '.join(gone)} {'was' if len(gone) == 1 else 'were'} there in scene {a['n']} and {'is' if len(gone) == 1 else 'are'} not in this wide picture of the same place: have them in it, show them leave, or take it near"))
        n_, said = b["n"], f"{words.get(a['n'], '')} {words.get(b['n'], '')}"
        for n in b.get("at") or {}:
            if n not in (a.get("at") or {}): continue
            was, now = _end(a, n), b["at"][n]
            if was.get("spot") and now.get("spot") and was["spot"] != now["spot"]: out.append((n_, "spot", f"{n} is {was['spot']} when scene {a['n']} ends and {now['spot']} here, and no picture shows the way: begin {was['spot']}, or show the going in \"moves\""))
            if was.get("body") and now.get("body") and was["body"] != now["body"] and was["body"] not in MOVING and not (now["body"] in MOVING and was["body"] == "standing"): out.append((n_, "body", f"{n} is {was['body']} when scene {a['n']} ends and {now['body']} here, and no picture shows the change"))
            if was.get("hands") and now.get("hands") and not (set(_w(was["hands"])) & set(_w(now["hands"]))) and not any(re.search(rf"\b{re.escape(w)}", f"{_shown(a)} {said}", re.I) for w in _w(now["hands"])): out.append((n_, "hands", f"{n} holds {was['hands']} in scene {a['n']} and {now['hands']} here, and nobody saw it change"))
        if a.get("hour") and b.get("hour") and a["hour"] != b["hour"] and not SAID_HOUR.search(said): out.append((n_, "hour", f"it is {a['hour']} in scene {a['n']} and {b['hour']} here, and no word says that time has passed"))
        wa, wb = (next((k for k, rx in WEATHER.items() if _has(rx, x.get("weather"))), "") for x in (a, b))
        if wa and wb and wa != wb: out.append((n_, "weather", f"the weather is {a['weather']} in scene {a['n']} and {b['weather']} here"))
        if {a.get("cam"), b.get("cam")} == {"from the left side", "from the right side"}: out.append((n_, "cam", f"scene {a['n']} is seen {a['cam']} and this one {b['cam']}: everybody would jump to the other side of the picture; stay on one side or go over the front"))
        sides = {act["who"]: act["goes"] for act in a.get("acts") or [] if act.get("goes") in ("left", "right")}
        for act in b.get("acts") or []:
            if act.get("goes") in ("left", "right") and sides.get(act["who"], act["goes"]) != act["goes"] and not re.search(r"\b(turn|back|round|around)", f"{_shown(a)} {_shown(b)}", re.I): out.append((n_, "way", f"{act['who']} goes to the {sides[act['who']]} in scene {a['n']} and to the {act['goes']} here without turning"))
    return out


_SMALL = set("a an the in on of his her its their both one each with and right left hand hands arm arms nothing empty holds holding".split())
def _w(text): return [w for w in re.findall(r"[a-z]+", str(text).lower()) if w not in _SMALL and len(w) > 2]


RESTS = ("lying", "sitting", "kneeling", "hanging")
def posed(s, people):
    """[(scene, kind, sentence)]: the words of the picture and its facts give one and the same body two postures."""
    out = []
    for p in people:
        is_ = ((s.get("at") or {}).get(p["name"]) or {}).get("body"); who = "|".join(re.escape(x) for x in (p["name"], p.get("called")) if x)
        for m in re.finditer(rf"\b(?:{who})(?: (?:still|now|slowly|also|is|just))* (\w+(?: \w+)?)", str(s.get("first") or ""), re.I) if is_ else ():
            now = next((k for k, rx in BODIES.items() if re.match(rf"(?:{rx})\b", m[1], re.I)), "")
            if now and now != is_ and (is_ in RESTS or now in RESTS): out.append((s["n"], "body", f"{p['name']} is {is_} by the facts and {now} in \"first\": one of them is wrong, or no picture shows the change")); break
    return out


def aimed(s, people):
    """[(scene, kind, sentence)]: whoever is hit falls away from where it came."""
    if not s.get("from"): return []
    a, b = s["from"]; A, B = (s.get("at") or {}).get(a) or {}, (s.get("at") or {}).get(b) or {}
    if not A.get("spot"): A = {"spot": spot(a)}
    if not A["spot"] or not B.get("spot"): return []
    if A["spot"] == B["spot"]: return [(s["n"], "aim", f"{a} and {b} stand on the same spot ({A['spot']}), and one acts at the other across the place: give them two")]
    end = _end(s, b).get("spot") or B["spot"]; (ax, ay), (bx, by), (ex, ey) = _xy(A["spot"]), _xy(B["spot"]), _xy(end); act = next((q for q in s.get("acts") or [] if q.get("who") == b), {}); dx, dy = ex - bx, ey - by
    if not (dx or dy): dx, dy = {"us": (0, -1), "left": (-1, 0), "right": (1, 0)}.get(act.get("goes"), (0, 0))
    if (dx or dy) and FALLS.search(f"{_shown(s)} {act.get('like') or ''}") and dx * (bx - ax) + dy * (by - ay) < 0: return [(s["n"], "aim", f"it comes from {a} at the {A['spot']} and {b} falls TOWARDS there: whoever is hit falls away from it")]
    return []


def away_from(s):
    """Which way whoever is hit falls, as the painter is told; "" = nobody, or no spots."""
    if not s.get("from") or not FALLS.search(_shown(s)): return ""
    a, b = s["from"]; A = ((s.get("at") or {}).get(a) or {}).get("spot") or spot(a); B = ((s.get("at") or {}).get(b) or {}).get("spot")
    if not A or not B or A == B: return ""
    (ax, ay), (bx, by) = _xy(A), _xy(B); return "towards us" if by < ay else "away from us, to the far end" if by > ay else "to the right" if bx > ax else "to the left"


def against(s, place, said, hour, people, kept=""):
    """[(scene, kind, sentence)]: what the voice says over this picture and the picture does not hold, or holds otherwise. place = the facts, hour = what the voice last said of the time there, kept = the numbers of floor and window said before."""
    n = s["n"]; out = []; pic = f"{s.get('place')} {s.get('now') or ''} {_shown(s)} {' '.join(str(v) for v in place.values())}"; own = f"{s.get('place')} {_shown(s)}"; low = own.lower()
    if hour:
        drawn = s.get("hour") or place.get("hour") or ""; other = next((m[0] for k, rx in HOURS.items() if k != hour and k not in NEXT[hour] and (m := _has(rx, own))), "") or (next((m[0] for m in [re.search(r"\b(lit|glowing|lighted|warm-lit) windows?\b|\bwindows? (?:is|are )?(?:lit|glow\w*)\b", own, re.I)] if m), "") if hour in ("dawn", "morning", "noon", "afternoon") else "")
        if drawn and drawn != hour and drawn not in NEXT[hour]: out.append((n, "hour", f"the voice says {hour}, the facts say {drawn}"))
        elif other: out.append((n, "hour", f"the voice says {hour}, and the picture has \"{other}\": its light is {LIT[hour]}"))
    for text, m in metres(said):
        size = metres(f"{place.get('size') or ''} {own}")
        if m >= 25 and (t := TIGHT.search(f"{place.get('is') or ''} {place.get('size') or ''} {own}")): out.append((n, "size", f"the voice says {text}, and the place is called {t[0]}: make it that wide, and say so in \"facts\" and in \"first\""))
        elif not any(abs(m - q) < .1 * m for _x, q in size): out.append((n, "size", f"the voice says {text}: the place or the picture must say and show that very measure"))
    for m in HEADS.finditer(said):
        k = number(m[1]); noun = m[2].split()[-1].lower(); drawn = [number(x[1]) for x in HEADS.finditer(own) if x[2].split()[-1].lower() == noun]; there = len(s.get("who") or []) + len(s.get("also") or [])
        if drawn and k not in drawn: out.append((n, "count", f"the voice says {m[0]}, the picture has {drawn[0]}"))
        elif not drawn and there != k: out.append((n, "count", f"the voice says {m[0]}: \"first\" must have them, {m[0]}, each another person" + (f", and say whether {s['who'][0]} is one of them" if s.get("who") else "")))
    marks = {(m[2].lower(), (m[3] or "").lower()): m[1].lower() for m in FLOOR.finditer(f"{kept} {said}")}; drawn = [(m[2].lower(), m[1].lower()) for m in FLOOR.finditer(own)]
    for (thing, side), nth in marks.items():
        now = re.search(rf"\b{nth} {thing}\b", said, re.I); have = [o for t, o in drawn if t == thing]
        if have and nth not in have: out.append((n, "floor", f"the voice says the {nth} {thing}{f' from the {side}' if side else ''}, the picture has the {have[0]} {thing}"))
        elif now and not have: out.append((n, "floor", f"the voice says the {nth} {thing}{f' from the {side}' if side else ''}: \"first\" must say that very {thing}"))
    for m in COLOUR.finditer(said):
        other = [c for c, w in ((x[1].lower(), x[2].lower()) for x in COLOUR.finditer(own)) if w == m[2].lower()]
        if other and m[1].lower() not in other: out.append((n, "colour", f"the voice says {m[0]}, the picture has a {other[0]} {m[2].lower()}"))
    for m in SIDE.finditer(said):
        side = next(x for x in (m[1], m[2], m[4]) if x).lower()
        if not re.search(rf"\b{side}\b", low): out.append((n, "side", f"the voice says \"{m[0]}\" and the picture does not say {side}"))
    for p in people:
        if p["name"] not in (s.get("who") or []) or not (mine := HAIR.search(str(p.get("look") or ""))): continue
        tone = lambda m: (lambda c: DARK.get(c, c))((m[1] or "bald").lower()); others = [x for x in people if x["name"] in s["who"] and x is not p]
        for m in HAIR.finditer(_shown(s)):
            if tone(m) != tone(mine) and not any((q := HAIR.search(str(x.get("look") or ""))) and tone(q) == tone(m) for x in others) and len(s["who"]) + len(s.get("also") or []) <= 1 + len(others): out.append((n, "hair", f"{p['name']} has {mine[0]}, the picture says {m[0]}")); break
    return out


def events(scenes, words):
    """[(scene, kind, sentence)]: what happens and is not seen whole: moment, effect with its mark and its pain, reaction; the wonder in its three pictures, within the first thirty seconds."""
    out, all_ = [], {}; at = {s["n"]: k for k, s in enumerate(scenes)}
    for s in scenes:
        if s.get("event"): all_.setdefault(s["event"]["name"], []).append(s)
    for name, ss in all_.items():
        shows = {q for s in ss for q in s["event"]["shows"]}
        if "wonder" in name:
            if lack := [t for q, t in WONDER.items() if q not in shows]: out.append((ss[0]["n"], "wonder", f"the wonder of the film is not seen whole: {' and '.join(lack)} {'is' if len(lack) == 1 else 'are'} missing"))
            elif any(all(q not in s["event"]["shows"] or float(s.get("t0") or 0) >= 30 for s in ss) for q in WONDER): out.append((ss[0]["n"], "wonder", "the opening does not show the wonder whole: its three pictures belong into the first thirty seconds"))
            continue
        if lack := [q for q in PARTS[1:] if q not in shows]: out.append((ss[0]["n"], "event", f"\"{name}\" is not seen whole: no picture shows its {' and no picture its '.join(lack)}"))
        cause = f"{name} {' '.join(s['event'].get('cause', '') for s in ss)}"; hit = [s for s in ss if "effect" in s["event"]["shows"]]; text = " ".join(" ".join([_shown(s), s["event"].get("stays", ""), *(v["body"] for v in (s.get("moves") or {}).values())]) for s in hit)
        if hit and (GUN.search(cause) or any(s.get("from") for s in ss)) and "cause" not in shows: out.append((hit[0]["n"], "cause", f"\"{name}\": what strikes is never seen: before it lands, show who or what it comes from (the rifle fires, the hand swings)"))
        if hit and GUN.search(cause) and (lack := [w for rx, w in ((MARK, "no mark on the cloth"), (PAIN, "no jerk and no pain"), (DOWN, "nobody goes down and lies still")) if not rx.search(text)]): out.append((hit[0]["n"], "force", f"\"{name}\": {', '.join(lack)}: the force must fit its cause"))
        if hit and LIGHT.search(cause) and not GUN.search(cause) and GONE.search(text): out.append((hit[0]["n"], "force", f"\"{name}\" is too small a cause for somebody who lies still: the force must fit it"))
    if len(scenes) > 7 and not any("wonder" in n for n in all_): out.append((scenes[0]["n"], "wonder", "no scene is marked as the wonder of the film: it happens, the empty place, the impossible, within the first thirty seconds"))
    for s in scenes:
        said, k = words.get(s["n"], ""), at[s["n"]]; beside = scenes[max(0, k - 1):k + 2]
        if BACK.search(said):
            pic = " ".join(_shown(q) for q in beside)
            if lack := [w for rx, w in ((GONE, "nobody lies there dead"), (re.compile(BODIES["standing"], re.I), "nobody stands there again"), (WHOLE, "nobody is seen unhurt")) if not rx.search(pic)]: out.append((s["n"], "wonder", f"the voice says \"{BACK.search(said)[0]}\" and {', '.join(lack)}"))
        if (m := AGAIN.search(said)) and s.get("who") and not TRACES.search(" ".join(_shown(q) for q in beside)): out.append((s["n"], "again", f"the voice says \"{m[0]}\" and nothing in the picture shows that it happened before: its old traces in the same spots"))
        if not BACK.search(said) and (m := VIOLENT.search(said)) and not any(q.get("event") for q in beside): out.append((s["n"], "event", f"the voice says \"{m[0]}\" and no scene has it as an event: its moment, its effect on the body and the reaction must be seen"))
    return out


def marks(scenes):
    """What an event left on somebody is in every later picture of that one, until a scene ends it: s["marks"] = {name: what is seen on them}."""
    on_ = {}
    for s in scenes:
        for g in s.get("ends") or []: on_.pop(g, None)
        s.pop("marks", None); e = s.get("event") or {}
        if "wonder" in e.get("name", "") and "impossible" in e.get("shows", []): on_ = {k: v for k, v in on_.items() if not set(v[0]) & set(s.get("who") or [])}      # whoever stands there again is whole
        if e.get("stays") and "wonder" not in e["name"]: on_[e["name"]] = (e.get("who") or ([s["from"][1]] if s.get("from") else list(s.get("who") or [])[:1]), e["stays"])
        if m := {n: "; ".join(t for w, t in on_.values() if n in w) for n in s.get("who") or [] if any(n in w for w, _x in on_.values())}: s["marks"] = m
    return scenes


COVERS = ("kerb", "wall", "fence", "hedge", "barricade", "railing", "sandbags", "ditch", "trench", "counter", "parapet"); OF_PLACE = (*COVERS, "bridge", "ladder", "staircase", "balcony", "pier", "well", "gate", "altar", "tower", "cliff", "chimney", "fountain", "lighthouse", "crane", "scaffold", "elevator", "platform")
NAMES = re.compile(r"\b(?:" + "|".join(OF_PLACE) + r"|curb|curbstone|kerbstone|stairs|lift)s?\b", re.I); ONE_NAME = {"curb": "kerb", "curbstone": "kerb", "kerbstone": "kerb", "stair": "staircase", "lift": "elevator", "sandbag": "sandbags"}


def _names(text):
    """The things of a place that a text names, each by one name."""
    out = []
    for m in NAMES.finditer(str(text or "")): w = m[0].lower(); w = w if w in OF_PLACE else ONE_NAME.get(w, ONE_NAME.get(w.rstrip("s"), w.rstrip("s"))); out.append(w)
    return out


def things(scenes, words, P):
    """A thing of the place that the story lives by is painted as that thing, never as another one that does the same job: [(scene, "thing", sentence)], and {place: its things}."""
    said, out = {}, []; first = {}
    for s in scenes:
        first.setdefault(here(s), s)
        for w in _names(words[s["n"]]): said.setdefault(here(s), []).append(w)
    need = {k: [w for w in dict.fromkeys(q) if q.count(w) > 1 or w in COVERS] for k, q in said.items()}
    for k, ws in need.items():
        have = _names(" ".join(str(v) for v in (P.get(k) or {}).values())); own = [w for s in scenes if here(s) == k for w in _names(_shown(s))]
        for w in ws:
            if w in have: continue
            other = next((x for x in [*have, *own] if w in COVERS and x in COVERS and x not in said[k]), ""); out.append((first[k]["n"], "thing", f"the story has a {w} in this place ({said[k].count(w)} times), and " + (f"the picture makes a {other} of it: no {other} in its place, the {w} itself, as high and as near as the story needs it" if other else "the facts of the place do not name it") + f"; write where the {w} is"))
    for s in scenes:
        mine = [w for w in _names(words[s["n"]]) if w in need.get(here(s), [])]; seen = _names(_shown(s))
        for w in dict.fromkeys(mine):
            if w not in seen and s.get("cam") != "near" and (other := next((x for x in seen if x in COVERS and x not in said[here(s)]), "")) and not any(q[0] == s["n"] for q in out): out.append((s["n"], "thing", f"the voice says {w}, the picture makes a {other} of it: paint the {w}, no {other}"))
    return out, need


def angles(scenes):
    """The same place from the same side with everybody in the same pose a third time in the film, however far apart: it is come back to by a nearer picture of the one new thing."""
    seen, out = {}, []
    for s in scenes:
        if not here(s) or not s.get("at") or s.get("like") or s.get("cam") in (None, "", "near") or s.get("acts") or "wonder" in (s.get("event") or {}).get("name", "") or re.search(r"\b(near|close|face|knees up)\b", f"{s.get('view')}", re.I): continue
        k = (here(s), s["cam"], tuple(sorted((n, v.get("spot"), v.get("body")) for n, v in s["at"].items()))); seen.setdefault(k, []).append(s["n"])
        if len(seen[k]) > 2: out.append((s["n"], "angle", f"this place is seen {s['cam']} with everybody in the same pose for the {len(seen[k])}th time (scenes {', '.join(map(str, seen[k][:-1]))}): come back by a nearer picture of the one new thing, a hand, a wound, a face"))
    return out


def findings(made, rows, clock):
    """All that does not fit together in the whole film, in one list: [(scene, kind, sentence)]."""
    from whatifs import flowplan as FP
    scenes, people = followed(made["scenes"]), made["people"]; words = {s["n"]: " ".join(w for w, _x in FP.said(s, rows, clock)) for s in scenes}; P = plans(scenes); out = neighbours(scenes, people, words); hour, floor = {}, {}; before = ("", "")
    for s in scenes:
        k = here(s)
        if m := SAID_HOUR.search(words[s["n"]]): h = next(q for q, rx in HOURS.items() if _has(rx, m[1] or m[2])); hour[k] = h
        elif k not in hour and before[0] == k: hour[k] = before[1]
        out += against(s, P.get(k) or {}, words[s["n"]], hour.get(k, ""), people, floor.get(k, "")) + posed(s, people) + aimed(s, people)
        if f := [m[0] for m in FLOOR.finditer(words[s["n"]])]: floor[k] = " ".join([floor.get(k, ""), *f])
        before = (k, hour.get(k, ""))
    out += events(scenes, words); marks(scenes); out += things(scenes, words, P)[0] + angles(scenes)
    seen = set(); return [x for x in sorted(out, key=lambda x: x[0]) if not (x in seen or seen.add(x))][:MOST]


def doubts(made, rows, clock): return [(n, t) for n, _k, t in findings(made, rows, clock)]


MEND = ("\nFACTS of each scene: \"cam\" the camera, \"at\" where everybody begins [spot, body, hands, to], \"moves\" where a shown movement ends. For what does not fit together you may also give \"cam\", \"at\", \"moves\", \"hour\", \"weather\", \"from\", \"event\", \"ends\" and, for the place, \"facts\" {\"size\", \"left\", \"right\", \"far\", \"near\", \"floor\", \"hour\", \"light\"}; "
        "change \"first\" with them, so that words and facts say the same.")


def rows_of(s): return {k: s[k] if k != "at" else {n: [v.get(q) or "" for q in ("spot", "body", "hands", "to")] for n, v in s["at"].items()} for k in ("facts", "cam", "at", "moves", "hour", "from", "event", "ends") if s.get(k)}


def _put_right(scenes, left):
    """What code can set right without losing the picture: whoever stands on another spot, or holds something else, than the picture before left him is put where he was; a camera that crossed over comes to the front; who runs on runs on the same way.
    Only where the picture's own words do not say the other thing. True = something was set right."""
    by = {s["n"]: k for k, s in enumerate(scenes)}; done = False
    for n, kind, _text in left:
        k = by[n]; s = scenes[k]; was = scenes[k - 1] if k else {}; first = str(s.get("first") or "")
        if s.get("cam") == "near" and kind != "way" or kind == "cam" and not s.get("cam"): continue
        if kind in ("spot", "hands"):
            for who, v in (s.get("at") or {}).items():
                old = (_end(was, who) if who in (was.get("at") or {}) else {}).get(kind) or ""
                if not old or not v.get(kind) or old == v[kind] or (kind == "hands" and set(_w(old)) & set(_w(v[kind]))): continue
                if re.search(r"\b(left|right|far|near|behind|middle)\b", first, re.I) if kind == "spot" else any(re.search(rf"\b{re.escape(w)}", first, re.I) for w in _w(v[kind])): continue
                v[kind] = old; done = True
        elif kind == "who" and len(s.get("who") or []) + len(gone := missing(was, s)) <= 4 and gone:      # he stands where he was left; the order counts him
            s["who"] = [*(s.get("who") or []), *gone]; s.setdefault("at", {}).update({q: dict(_end(was, q)) for q in gone}); done = True
        elif kind == "cam": s["cam"] = "from the front"; done = True
        elif kind == "way":
            ways = {a["who"]: a["goes"] for a in was.get("acts") or [] if a.get("goes") in ("left", "right")}
            for a in s.get("acts") or []:
                if a.get("goes") in ("left", "right") and ways.get(a["who"], a["goes"]) != a["goes"]: a["goes"] = ways[a["who"]]; done = True
    return done


def settled(made, rows, clock, log=None):
    """After the one reading. What is still wrong with a spot, a body, a hand or a side is taken near, where it does not show; what is wrong with hour, size, number or colour is settled by the voice's own words in the order's facts."""
    from whatifs import flowplan as FP
    told_ = findings(made, rows, clock); left = told_
    for _again in range(len(made["scenes"]) + 2):      # setting one picture right can leave the next one wrong
        if not _put_right(made["scenes"], left): break
        left = findings(made, rows, clock)
    by = {s["n"]: s for s in made["scenes"]}; near, P = [], plans(made["scenes"])
    for n, kind, _text in left:
        s = by[n]
        if kind in ("spot", "body", "hands", "cam", "way", "aim", "who", "angle") and s.get("who") and n not in near:
            near.append(n); s["cam"] = "near"; s["view"] = NEAR_VIEW; s["taken_near"] = True
            if any(a.get("how") != "near" for a in s.get("acts") or []): s.pop("acts", None); s.pop("empty", None)
            k = made["scenes"].index(s); was = made["scenes"][k - 1]
            if kind in ("spot", "body", "hands"):
                for who in s.get("at") or {}:
                    if who in (was.get("at") or {}): s["at"][who] = {**s["at"][who], **{q: v for q, v in _end(was, who).items() if v}}
    lacks = {}
    for n, kind, text in left:
        if kind == "force": lacks.setdefault(n, []).append("whoever is hit is thrown away from it, pain in the face, a dark red patch on the cloth where it struck")
        if kind == "thing" and (w := re.search(r"\b(?:has a|says) (\w+)", text)) and (f := next((q for q in made["scenes"] if here(q) == here(s) and q.get("facts")), None)):      # every picture of the place has it, whatever the words call it
            no = re.search(r"makes a (\w+) of it", text); f["facts"]["named"] = ". ".join(dict.fromkeys(x for x in (f["facts"].get("named"), f"In this place there is a {w[1]}, painted as a {w[1]}" + (f"; there is no {no[1]} where the {w[1]} is" if no else "")) if x)); lacks.setdefault(n, []).append(f"the {w[1]} itself is painted" + (f", wherever these words say {no[1]}" if no else ""))
        if kind == "cause": lacks.setdefault(n, []).append("what strikes is in the picture too: who or what it comes from, at the edge, this very moment")
        if kind == "again": lacks.setdefault(n, []).append("it has happened here many times before: its old traces lie in the same spots")
        if kind == "event" and "reaction" in text: lacks.setdefault(n, []).append("everybody in the picture reacts to it: eyes wide, drawn back, mouth open")
    wonder = {q: s for s in made["scenes"] if "wonder" in (s.get("event") or {}).get("name", "") for q in s["event"]["shows"]}; first_ = wonder.get("happens")
    for q in ("empty", "impossible") if first_ else ():      # the same framing three times: that is what makes it impossible
        s = wonder.get(q)
        if not s or s is first_ or here(s) != here(first_) or s["n"] in near: continue
        for key in ("cam", "view"):
            if first_.get(key): s[key] = first_[key]
        lacks.setdefault(s["n"], []).append("the very same framing as when it happened, the same things at the same spots of the picture")
        if q == "impossible" and any(_end(first_, w).get("body") == "lying" for w in first_.get("at") or {}): lacks[s["n"]].append("caught half way up, rising into view from where the body lay, one hand still on the ground")
    hour, before = {}, ("", "")
    for s in made["scenes"]:
        k = here(s); said = " ".join(w for w, _x in FP.said(s, rows, clock)); m = SAID_HOUR.search(said)
        if m: hour[k] = next(q for q, rx in HOURS.items() if _has(rx, m[1] or m[2]))
        elif k not in hour and before[0] == k: hour[k] = before[1]
        before = (k, hour.get(k, "")); tell = [*lacks.get(s["n"], []), *(f"as wide or long as told: {t}" for t, m_ in metres(said) if m_ >= 25), *(f"{m_[0]} are exactly {m_[0]}, each another person, nobody painted twice" for m_ in HEADS.finditer(said)), *(f"it is the {m_[0]}, counted" for m_ in FLOOR.finditer(said)), *(f"{m_[0]}" for m_ in COLOUR.finditer(said) if re.search(rf"\b{re.escape(m_[2])}\b", _shown(s), re.I))]
        if tell: s["as_told"] = list(dict.fromkeys(tell))[:5]
        if hour.get(k): s["hour"] = hour[k]
    marks(followed(made["scenes"]))
    for s in made["scenes"]:
        if s.get("cam") and s["cam"] != "near" and s.get("view"):      # one word for where the camera is: the side in the free words gives way to the plan's
            s["view"] = ", ".join([*(q.strip() for q in s["view"].split(",") if q.strip() and not re.search(r"\bfrom (?:the (?:front|left|right|side|other|back)|his|her|their|above|high|behind)\b|\bside\b", q, re.I)), s["cam"]])
        if f := P.get(here(s)): s["place_said"] = place_words({**f, **({"weather": s["weather"]} if s.get("weather") else {})}, s.get("hour") or "")
    if left and log: log(f"{len(left)} things still do not fit together after the reading: " + "; ".join(f"scene {n}: {t}" for n, _k, t in left)[:400] + (f"; scenes {', '.join(map(str, near))} are taken near" if near else ""), "WARN")
    return made


# ------------------------------------------------------------------ what the painter gets
def place_words(f, hour=""):
    """The facts of a place in the same words in every order."""
    hour = hour or f.get("hour") or ""; edge = "; ".join(f"{n}: {f[k]}" for k, n in (("left", "left edge"), ("right", "right edge"), ("far", "far end"), ("near", "nearest to us")) if f.get(k))
    return ". ".join(x for x in (f.get("is"), f.get("named"), f"Size: {f['size']}" if f.get("size") else "", f"As seen from the front: {edge}" if edge else "", f.get("floor"), f"Ground: {f['ground']}" if f.get("ground") else "", f"Weather: {f['weather']}" if f.get("weather") else "", f"Time: {hour}, {LIT[hour]}" if hour else "", f"Light from {f['light']}" if f.get("light") else "") if x) + "."


def bloodless(made, paper=None):
    """A film of a kind whose painter is told "no blood, no wound" (tellkind.HARD) has none in its facts either: what struck is seen in the cloth and in the face."""
    from whatifs import tellkind as TK
    if paper is not None and TK.of(paper) != "UNCANNY": return made
    red = re.compile(r"(?:a |an )?(?:dark )?(?:red|blood\w*)[- ](?:patch|stain|spot)(?: spreads)?|\bblood\w*\b", re.I)
    for s in made["scenes"]:
        s["bloodless"] = True
        for k in ("marks", "event"):
            if isinstance(s.get(k), dict): s[k] = {q: red.sub("a tear in the cloth", v) if isinstance(v, str) else v for q, v in s[k].items()}
        if s.get("as_told"): s["as_told"] = [red.sub("a tear in the cloth", x) for x in s["as_told"]]
        if s.get("first"): s["first"] = red.sub("a tear in the cloth", s["first"])
    return made


def shot_words(s, people, away=()):
    """Where the camera is and where everybody is, for one field. away = whoever is laid in by us and not painted."""
    called = {p["name"]: p for p in people}; cam = s.get("cam") or ""; parts = [f"Seen {cam}" if cam and cam != "near" else ""]; at = s.get("at") or {}; seen = {"left": "in the left third of the picture", "middle": "in the middle of the picture", "right": "in the right third of the picture"}
    for n, v in at.items():
        if n in away or n not in called: continue
        where = "" if cam == "near" else seen.get(screen(cam, v.get("spot")), ""); deep = "far off" if v.get("spot", "").startswith("far") and cam in ("", "from the front", "from above") else ""
        hit = n == (s.get("from") or ["", ""])[1] and FALLS.search(_shown(s)); body_ = "" if s.get("taken_near") or hit and v.get("body") not in RESTS else v.get("body")      # near, neither body nor hands are in the picture; whoever is struck this moment has the body the words give
        parts.append(f"{called[n]['called']}: " + ", ".join(x for x in (where, deep, body_, f"with {v['hands']}" if v.get("hands") and not s.get("taken_near") else "", f"facing {called[v['to']]['called'] if v.get('to') in called else v['to']}" if v.get("to") else "") if x))
        if deep and (h := HAIR.search(str(called[n].get("look") or ""))): parts[-1] += f", also so small with the same {h[0]} and clothes"
    for n in away:
        v = at.get(n) or {}
        if where := seen.get(screen(cam, v.get("spot")), "") if cam != "near" else "": parts.append(f"Free {where}: there {called[n]['called'] if n in called else n} will be laid in later" + (f", {v['body']}: what carries that body there belongs to the place and is painted, empty" if v.get("body") in ("sitting", "leaning", "lying", "kneeling", "hanging") else ""))
    if (w := away_from(s)) and s["from"][1] not in away: parts.append(f"{called[s['from'][1]]['called'] if s['from'][1] in called else s['from'][1]} is hit and falls {w}")
    parts += [f"{called[n]['called']} still has: {t}" for n, t in (s.get("marks") or {}).items() if n in called and n not in away] + list(s.get("as_told") or [])
    if MARK.search(f"{_shown(s)} {' '.join((s.get('marks') or {}).values())} {' '.join(s.get('as_told') or [])}") and not s.get("bloodless"): parts.append(BLOOD)
    return "; ".join(x for x in parts if x)


def anchors(scenes):
    """The scenes whose painting shows a place whole and is ordered first: the first painted one of every place that is painted again."""
    seen = {}
    for s in scenes: seen.setdefault(here(s), []).append(s)
    return [v[0]["n"] for k, v in seen.items() if k and len(v) > 1]


def first_whole(scenes):
    """The scenes in the order their pages are painted: the first picture of every place that is painted again before all others, which carry its name ("anchor")."""
    if not on(): return scenes
    first = {}; lead = set(anchors(scenes))
    for s in scenes:
        s.pop("anchor", None); k = here(s)
        if s["n"] in lead: first[k] = s["n"]; s["anchor"] = s["n"]
        elif k in first: s["anchor"] = first[k]
    return [s for s in scenes if s["n"] in lead] + [s for s in scenes if s["n"] not in lead]


def ended(s):
    """The scene as it stands when its deed is done: everybody where he was shown to go."""
    return {**s, "at": {n: {**v, **{k: x for k, x in _end(s, n).items() if x}} for n, v in s["at"].items()}} if s.get("at") else s


def sheet_of(four, tall=False):
    """What one page is told of its places: {"places": [[its fields, the facts]], "whole": [the fields that show a place for the first time], "seen_whole": [[the painting of the whole place, its fields]]}."""
    from whatifs import flowplan as FP
    said, seen, whole = {}, {}, []
    for k, s in enumerate(four, 1):
        if s.get("place_said"): said.setdefault(s["place_said"], []).append(k)
        if s.get("anchor") == s["n"] and not tall: whole += [k] if s["n"] not in {q["n"] for q in four[:k - 1]} else []
        elif s.get("anchor") and (tall or s["anchor"] not in {q["n"] for q in four}): seen.setdefault(FP.field(s["anchor"]), []).append(k)
    return {k: v for k, v in (("places", [[a, t] for t, a in said.items()]), ("whole", whole), ("seen_whole", [[n, a] for n, a in seen.items()])) if v}


# ------------------------------------------------------------------ the finished film: the one viewer's one question more
UNFIT_Q = "Does anything not fit together: places, sides, light, clothes, hands, numbers, what the voice says and what is seen? Name the second and the fault in the list \"unfit\", at most six, only what you are sure of; an empty list when all fits."
UNFIT_MOST = 6


def read_unfit(a, seconds):
    from whatifs.core import scrub
    out = []
    for x in a if isinstance(a, list) else []:
        try: t = float(x["second"])
        except (KeyError, TypeError, ValueError): continue
        if 0 <= t <= seconds and (what := " ".join(scrub(str(x.get("what") or "")).split())[:160]): out.append({"second": t, "what": what})
    return out[:UNFIT_MOST]


def near_in(p, script, at):
    """What he named, in one go and with nothing bought: each of these scenes is shown near from now on, a new clip of the same painting. Once a scene. -> the scenes changed."""
    from whatifs import flowplan as FP, paintalive as PA
    painted, done = script["painted"], []
    for k in dict.fromkeys(at):
        shot = painted["shots"][k] if 0 <= k < len(painted.get("shots") or []) else None
        if not isinstance(shot, dict) or not isinstance(shot.get("flow"), dict) or shot["flow"].get("nearer"): continue
        shot["flow"]["nearer"] = True; plan = painted["plans"][k]; had = PA.name_of(plan) if PA.name_of(plan) in ((painted.get("alive") or {}).get("views") or {}) else plan.get("flow_was")
        painted["plans"][k] = {**FP.marked(PA.bare(plan), shot), **({"flow_was": had} if had else {})}; done.append(k)
    return done
