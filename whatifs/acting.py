"""Painted people who really ACT (2 Jan 2027). See docs/CURRENT/SYSTEM.md."""
# Painted people who really ACT (2 Jan 2027). The owner of the channel on the sample of 1 January: "such a slideshow (just changing pictures fast)". A scene's person is no longer one still figure: the director says what
# each one does with the body, one painted page holds eight drawings of that person in that action (over the grey guide page of whatifs/actions), and the drawings are played over the painted place, which is painted without
# whoever acts. One page per (person in this outfit, action), bought once and used in every scene, in the phone's upright version too.
#
# Nothing here can stop a film: no library, no money, a page the painter cannot do = the scene is the still painting it is today. ACTING_ON FALSE = no word, no order and no picture differs from before.
import copy, hashlib, json, math, os, re, subprocess

from whatifs.core import S, log, scrub

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "actions")
PAGE_KIND = "pic_google_wide2k"      # the painter of every action page: both trial pages of 2 Jan 2027 followed the guide in 8 of 8 drawings. It takes half-price orders; no second painter stands in, for its drawings would be another person
GOOD_LEAST = 5                       # a page with fewer good drawings is painted once more, then given up
LONGER = (1.6, 1.0, .9)              # a scene in which people act carries so much longer than one still painting: (best, least under it, most over it)
GROUND = .93                         # where the feet stand, in parts of the picture's height
BODY = .80                           # a standing figure's part of its cell (the guide: head at y 60, ground at y 473 of 512)
AT = {"left": .3, "middle": .5, "right": .7}
SIZES = {"small": .38, "whole": .72, "near": .86}      # a whole figure's height in parts of the picture's. Big bodies close to us hold the viewer (the owner, 2 Jan 2027: "the movement was okayish"): under NEAR only where the scene says that the smallness is the story
NEAR = .6
HALF = {False: 1.0, True: .76}       # and a half figure's, wide and upright, cut off by the lower edge
TALL = .86                           # upright a whole figure is so much smaller, or its arms and legs leave the picture
ROUNDS = 2                           # a run or a walk goes round so often in one scene, then something happens to it or it has left the picture
RUN = (3, 2, 2, 3, 3, 2, 2, 3)       # its eight drawings, at 30 pictures a second
BEATS = {"stop_dead": (None, 3), "slip_fall": (None, 7), "throw": (3, 5), "point": (3, 5), "hands_up": (1, 5), "reach_grab": (1, 4), "slap_table": (3, 5), "laugh": (1, 3), "recoil": (1, 4), "turn_look_back": (1, 5), "open_door": (3, 6)}      # which drawing (from 0) winds up and which one is the hit; the slow actions keep the time of their recording
JOLT = {"slip_fall": "fall", "slap_table": "blow", "stop_dead": "", "recoil": "", "throw": ""}      # at these hits the camera jolts for three pictures; the word = the sound the film's own sounds may put there
GUIDE_LINE = 473 / 512               # the ground line of a cell
WIDE_PAGE = (2048, 1152)             # the painter paints 16:9: the guide's 2:1 page lies in its middle, and what comes home is cut back to it


# ------------------------------------------------------------------ the library and the switch
def library():
    """{action: what it is} of whatifs/actions/actions.json, or {}: without it nobody acts."""
    try:
        with open(os.path.join(HERE, "actions.json"), encoding="utf-8") as f: d = json.load(f)
        return {k: v for k, v in d.items() if isinstance(v, dict) and v.get("say") and len(v.get("hold") or []) >= GOOD_LEAST}
    except (OSError, ValueError): return {}


def _pages():
    """The module that knows the guide pages (actpage), or None."""
    try:
        from whatifs import actpage as AP
        return AP
    except ImportError: return None


def on():
    """Do the people of our films act: the cell ACTING_ON, our own movement alone, and the library is here."""
    from whatifs import paintalive as PA
    try: return bool(S("ACTING_ON", bool)) and PA.own_only() and _pages() is not None and bool(library())
    except Exception: return False


def times(action, e):
    """So many pictures each drawing stands, never equal: a rest, a wind-up that is held, the way in two and two, the hit held longest, then past it, settled, and after (at 30 pictures a second). -> ([pictures at 30 a second], the drawing of the hit or None)."""
    hold = [max(1.0, float(h)) * 30 / 24 for h in e["hold"]]; n = len(hold); name = re.sub(r"_(at_us|front)$", "", action)
    if e.get("loop"): return ([float(x) for x in RUN] if name == "run" and n == 8 else hold), None
    beat = BEATS.get(name) or (None, None); wind, hit = (e.get("wind", beat[0]), e.get("hit", beat[1]))      # a guide page may name its own
    if hit is None or not 0 < hit < n: return hold, None
    out = [2.0] * n
    if wind is not None: out[:wind] = [max(2.0, 6.0 / wind)] * wind; out[wind] = 9.0
    for k, v in zip(range(hit, n), (12.0, 4.0, 5.0, 8.0, 8.0, 8.0, 8.0)): out[k] = v
    return out, hit


def longer(t):
    """flowplan.lengths with acting: an action and its sentence need time; the pictures that saves pay for the action pages."""
    _least, best, _most, whole = t; b = round(best + LONGER[0], 2)
    return round(b - 1.6 - LONGER[1] + 1.0, 2), b, round(b + LONGER[2], 2), round(whole + LONGER[0], 2)


# ------------------------------------------------------------------ an act of its own: eight drawings from words
OWN = "own"                          # its name in an act, beside the recorded actions of the library
EVEN = "each drawing only a little further than the one before, so that they play smoothly"      # one page = ONE movement in eight even small steps, or two of four: a page on which every drawing was another moment snapped from pose to pose (a cold viewer, 2 Jan 2027)
STEP = 2.5                           # pictures, at 30 a second, that each step stands: twelve drawings a second
NEARER, FROM_FAR = .66, .5           # whoever comes at us begins so small, a run begins smaller, and the line on which he stands comes down with him, as a street is seen
HORIZON = .42                        # its eye line, in parts of the picture's height
ACROSS, FROM_ASIDE = .56, .62       # whoever runs to a side crosses so much of the picture in the whole scene, slantwise out of the depth (so small at first): his way lies in the depth and his feet do not slide
ASIDE = .7                           # body heights a movement to a side goes
# a page is ONCE (one movement, then it is held) or a LOOP: {name: (its eight even steps, drawings a second, body heights one round goes)}. One such page carries every run of that person in the film
LOOPS = {"run": ("One full running stride in eight even steps, {way}, {even}: left foot lands, the body sinks, it pushes off, both feet in the air, right foot lands, the body sinks, it pushes off, both feet in the air; fists pumping against the legs, coat and hair always a little late", 14, 1.9),
         "walk": ("One full walking stride in eight even steps, {way}, {even}: left heel lands, the weight comes over it, the right foot passes, it swings forward, right heel lands, the weight comes over it, the left foot passes, it swings forward; the arms swing a little against the legs", 12, .85),
         "crawl": ("One full round of crawling on hands and knees in eight even steps, {way}, {even}: left hand forward, the weight on it, right knee drawn up, it sets down, right hand forward, the weight on it, left knee drawn up, it sets down; the head low, the eyes ahead", 8, .5)}
LANDS = (1.0, .5, .17)               # the last drawing of a movement comes a little too large and settles in three pictures: by so much of OVER
OVER = {True: .012, False: .035}     # near, whole
AGAIN_S = 15.0
LEAN = (4.5, 0.0, -4.0, 0.0); LEAN_EVERY = 2.6      # whoever is painted beside the one who acts: the head leans by so many degrees, in three drawings, and stays; each at another moment, never three seconds frozen. Only leant: a painted head is never turned or squeezed
LEAPS = .09                           # drawn by so much of a cell over the ground line somebody is in the air
NEAR_FLOOR = .55                      # the camera goes along with a runner: the ground nearer to us than his feet passes by so much faster, darker and a little soft; nothing is cut out, so nothing is missing behind it
THINGS = ((r"glass|window|pane|mirror|bottle|lamp", (196, 190, 176)), (r"door|wood\w*|plank\w*|table|chair|crate|box|fence|board\w*|shelf|desk", (62, 92, 128)), (r"ice", (214, 204, 186)), (r"brick\w*|wall|plaster|tiles?", (116, 128, 158)), (r"stone|rock|concrete|pillar|statue|pavement|floor", (126, 130, 134)), (r"pot|plates?|vase|cups?|jug", (186, 196, 204)))      # what flies has the one colour of the thing that breaks; where no such thing is named nothing flies
BREAKS = re.compile(r"\b(break\w*|broke\w*|shatter\w*|smash\w*|splinter\w*|crash\w*|bursts?|cracks?|burst\w* through|kicks? (?:in|open|down))\b", re.I); DUSTS = re.compile(r"\b(falls?|fell|fallen|lands?|landing|thrown|knocked|slams?|jumps?|leaps?|drops?|dives?|skids?|slides?|down on|to the ground|on the ground|on the floor)\b", re.I)
BEHIND = (.006, .84)                 # the place behind somebody near: so soft (of the height) and so much darker
TRAVELS = ("run", "walk", "crawl", "back_away", "stop_dead", "slip_fall")      # recorded actions that go across the picture: only the second way, by their own names


def entry(a):
    """What is known of this act: of the library, or of one the director wrote himself."""
    if a["does"] != OWN: return library()[a["does"]]
    return {"say": "", "hold": [6] * 8, "crop": "half" if a.get("how") == "near" else "full", "loop": bool(a.get("loop")), "grid": [4, 2], "own": True}

def _later(a, f, **more):
    """This act with every one of its seconds put through f."""
    return {**a, "t0": round(f(a["t0"]), 2), "t1": round(f(a["t1"]), 2), **({"back": round(f(a["back"]), 2)} if a.get("back") is not None else {}), **({"beats": [{**b, "t": round(f(b["t"]), 2)} for b in a["beats"]]} if a.get("beats") else {}), **more}


# ------------------------------------------------------------------ what the director is told and answers
def say():
    """The director's paragraph: how an act is written."""
    lib = library()
    return ("ACTING. Our painted people really act: a painter makes eight drawings of one person in one moment, and they are played over the painted place. A film carries about sixteen such pages, so about one scene in four: EVERY scene with a person in the film's first thirty seconds, and EVERY turn of the story; late quiet scenes go without. "
            "An act is ONE MOVEMENT of FORCE or of FEELING, told from the words of that moment, never mere walking and never for its own sake; the painter draws it in eight small steps. Add to that scene \"acts\":\n"
            "{\"who\": name, \"how\": \"strong\" or \"near\", \"from\": how the body is before it, \"to\": how it is after it, \"on\": the spoken word, \"goes\": \"to us\", \"left\", \"right\" or \"stays\", \"turn\": true at a turn of the story, \"like\": the nearest of these names, or \"none\": " + ", ".join(k for k in lib if k not in TRAVELS and not re.search(r"_(at_us|front)$", k)) + "}.\n"
            "STRONG: the whole body, close, seen from low down and half from the front; first of all straight at us. He is drawn back, low, and it goes out to its end: the blow, the throw, the jump, the fall, the catch; \"on\" is the word on which it LANDS.\n"
            "NEAR: the chest and the face. The feeling TURNS once: from how he looks at it to what it does to him, in the eyes, the lids, the brow, the mouth, with the head or a hand; \"on\" is the word at which it begins.\n"
            "\"from\" and \"to\" are one short sentence each, of what is SEEN of the body, the hands, the eyes and the mouth, with the thing he holds, never a thought and never the place; from one to the other is one way without a stop. "
            "Where the moment has an answer (he turns to her; then his mouth opens) add \"then\": {\"to\": ..., \"on\": ...}: one more small movement that goes on from there. Where a STRONG one comes back to how he was, add \"back\": the spoken word; the last face of a scene stays. "
            "Somebody who runs, walks or crawls through the WHOLE scene, at us or to a side: only {\"who\": name, \"loop\": \"run\", \"walk\" or \"crawl\", \"goes\": ...}; one page carries every run of that person in the film, so a hunt may run often. Two people may act in one scene, each with an act of his own. Somebody held, carried or touched by another does not act.\n"
            "Where the same person feels the same again in a later scene, a near page may be played again, twice in a film: {\"who\": name, \"again\": the number of that earlier scene}.\n"
            "\"small\": why, in three words, only where being small in a wide place IS the story.\n"
            "\"first\" and \"goes\" are written as always, and short: an act is not told in them a second time.")


def _own(a, s, spoken, name, second):
    """An act written as one movement (or two small ones), on the film's clock, or None. A movement whose word is not spoken here comes early in the scene, the second well after the first."""
    line = lambda x: " ".join(str(x or "").split())[:200].rstrip("."); first, to = line(a.get("from")), line(a.get("to")); more = a.get("then") if isinstance(a.get("then"), dict) else {}; lib = library(); at_ = str(a.get("at")).strip().lower(); goes = str(a.get("goes")).strip().lower(); goes = "us" if "us" in goes.split() else goes if goes in ("left", "right") else "stays"; kind = str(a.get("loop") or "").strip().lower()
    frame = {"t0": round(s["t0"], 2), "t1": round(s["t1"] if "t1" in s else s["t0"] + s["secs"], 2), "at": at_ if at_ in AT else "", "size": "small" if str(a.get("small") or "").strip() else "whole", **({"turn": True} if a.get("turn") is True else {})}
    if kind in LOOPS:      # every run to a side is painted to the right and turned round
        goes = "us" if goes == "stays" else goes; like = f"{kind}_at_us" if goes == "us" and f"{kind}_at_us" in lib else kind; return {"who": name, "does": OWN, "how": "strong", "goes": goes, "from": "", "beats": [{"do": kind, "t": round(s["t0"], 2)}], "loop": True, "looks": "left" if goes == "left" else "right", **frame, **({"like": like} if like in lib else {})}
    if not to or s["secs"] < 1.6: return None
    near = str(a.get("how")).strip().lower() == "near"; on = lambda w, after: second(w, spoken, after, s) if w else None; at = on(a.get("on"), 0.0); at = min(s["secs"] - .5, at if at is not None else .3 * s["secs"]); beats = [{"do": to, "t": at}]
    if line(more.get("to")): late = on(more.get("on"), at + .5); beats.append({"do": line(more["to"]), "t": min(s["secs"] - .4, max(at + .7, late if late is not None else at + .45 * (s["secs"] - at)))})
    back = on(a.get("back"), at + .8) if a.get("back") and len(beats) == 1 and not near else None; like = re.sub(r"[^a-z]+", "_", str(a.get("like") or "").lower()).strip("_"); like = next((x for x in (like + "_at_us", like + "_front") if goes == "us" and x in lib), like)
    return {"who": name, "does": OWN, "how": "near" if near else "strong", "goes": "stays" if near else goes, "from": first, "beats": [{**b, "t": round(s["t0"] + b["t"], 2)} for b in beats], **({"back": round(s["t0"] + back, 2)} if back is not None and back > at + .8 else {}), "looks": "right", **frame, **({"like": like} if like in lib and not lib[like].get("loop") else {})}


def read(x, s, spoken, who, names, second):
    """{"acts": [...], "empty": "..."} of one scene of the director's answer, on the film's clock; {} = nobody acts in it. What is unknown is left out, never asked again. second = flowplan._second."""
    lib = library(); acts = []; last = 0.0
    for a in x.get("acts") or [] if isinstance(x.get("acts"), list) else []:
        if not isinstance(a, dict): continue
        does = re.sub(r"[^a-z]+", "_", str(a.get("does") or "").lower()).strip("_"); name = next((n for n in names.get(str(a.get("who") or "").strip().casefold(), []) if n in who), None)
        if name is not None and str(a.get("again") or "").strip().isdigit() and not any(q["who"] == name for q in acts):
            acts.append({"who": name, "does": OWN, "how": "near", "again": int(a["again"]), "at": str(a.get("at")).strip().lower() if str(a.get("at")).strip().lower() in AT else "", "t0": round(s["t0"], 2), "t1": round(s["t1"] if "t1" in s else s["t0"] + s["secs"], 2), **({"turn": True} if a.get("turn") is True else {})}); continue
        if name is not None and (str(a.get("to") or "").strip() or str(a.get("loop") or "").strip().lower() in LOOPS) and not any(q["who"] == name for q in acts):      # a movement in the director's own words
            if own := _own(a, s, spoken, name, second): acts.append(own)
            continue
        if name is None or does not in lib or any(q["who"] == name and q["does"] == OWN for q in acts): continue
        if any(q["who"] == name and entry(q).get("crop") != lib[does].get("crop") for q in acts): continue      # a body seen whole does not turn into a half one in the same picture
        at = second(a.get("on"), spoken, last, s) if a.get("on") else None; at = last if at is None else max(last if any(q["who"] == name for q in acts) else 0.0, at); loop = lib[does].get("loop"); natural = sum(times(does, lib[does])[0]) / 30 * (ROUNDS if loop else 1)
        till = second(a.get("until"), spoken, at + .2, s) if a.get("until") else None; till = min(s["secs"], max(at + .8 * natural, till if till is not None else at + 1.2 * natural)); till = min(till, at + natural) if loop else till
        if at > s["secs"] - .6: continue      # no time is left for it in this scene
        acts.append({"who": name, "does": does, "t0": round(s["t0"] + at, 2), "t1": round(s["t0"] + till, 2), "looks": "left" if str(a.get("looks")).strip().lower() == "left" else "right", "at": str(a.get("at")).strip().lower() if str(a.get("at")).strip().lower() in AT else "",
                     "size": "small" if str(a.get("small") or "").strip() else "near" if str(a.get("size")).strip().lower() == "near" else "whole", **({"turn": True} if a.get("turn") is True else {})}); last = round(min(till, s["secs"]), 2)
    if not acts or all(entry(a).get("loop") for a in acts) and sum(a["t1"] - a["t0"] for a in acts) < .4 * s["secs"]: return {}      # a run alone is over before its scene is: it stays a painting
    return {"acts": acts[:4], **({"empty": e} if (e := " ".join(str(x.get("empty") or "").split())[:500]) else {})}


def callers(scenes, clock):
    """Whoever calls out in a scene is painted there and moves his mouth on his call (calls.py); eight drawings cannot: in the seconds of a call nobody acts beside or as the caller."""
    for s in scenes:
        if s.get("acts") and any(c["t0"] < (s["t1"] if "t1" in s else s["t0"] + s["secs"]) and c["t1"] > s["t0"] and str(c.get("who")).casefold() in [str(w).casefold() for w in s.get("who") or []] for c in (clock or {}).get("calls") or [] if isinstance(c, dict)): s.pop("acts"); s.pop("empty", None)


def followed(scenes):
    """A scene that goes back to an earlier picture (scenerules: "like") plays that picture's acts on its own seconds; an act of somebody a mend took out of the scene falls away."""
    by = {s["n"]: s for s in scenes}
    for s in scenes:      # a near act that is played again with the same feeling: the same page, on this scene's own seconds
        for q, a in enumerate(s.get("acts") or []):
            if not a.get("again"): continue
            was = by.get(a.pop("again")); b = next((b for b in (was or {}).get("acts") or [] if b["who"] == a["who"] and b.get("beats") and (was.get("worn") or {}).get(a["who"]) == (s.get("worn") or {}).get(a["who"])), None); k = s["secs"] / max(.1, was["secs"]) if was else 1
            s["acts"][q] = {**_later(b, lambda t: s["t0"] + (t - was["t0"]) * k), "at": a["at"] or b["at"], **({"turn": True} if a.get("turn") else {})} if b else None
        if s.get("acts"): s["acts"] = [a for a in s["acts"] if a]
        if "acts" in s and not s["acts"]: s.pop("acts"); s.pop("empty", None)
    for s in scenes:
        src = by.get(s.get("like"))
        if src is not None:
            s.pop("acts", None); s.pop("empty", None)
            if src.get("acts"):
                k = s["secs"] / max(.1, src["secs"]); s["acts"] = [_later(a, lambda t: s["t0"] + (t - src["t0"]) * k) for a in src["acts"]]
                if src.get("empty"): s["empty"] = src["empty"]
        if s.get("acts"):
            s["acts"] = [a for a in s["acts"] if a["who"] in s["who"] and a["t0"] < s["t1"] - .3]
            if not s["acts"]: s.pop("acts"); s.pop("empty", None)
    return scenes


# ------------------------------------------------------------------ which pages are painted
def _wears(s, person): return str((s.get("worn") or {}).get(person["name"]) or person.get("clothes") or "")


def _key(s, a, people): return a["who"], hashlib.sha1(_wears(s, people[a["who"]]).casefold().encode()).hexdigest()[:6], a["does"] + (hashlib.sha1("|".join([("us" if a["goes"] == "us" else "side") if a.get("loop") else "", a.get("from") or "", *(b["do"] for b in a["beats"])]).encode()).hexdigest()[:8] if a.get("beats") else "")


def freed(scenes_now, secs, second_now=0):
    """So many orders a film of `secs` seconds needs less for its scenes than one in which nobody acts: no more action pages are ordered than these."""
    from whatifs import flowplan as FP, paintpage as PG
    still = math.ceil(secs / FP.still_lengths()[1]); before = still + min(FP.second_poses(secs, acting=False), (still + 1) // 2)
    return max(0, math.ceil(before / PG.per()) - math.ceil((scenes_now + second_now) / PG.per()))


ROOM = 24     # so many sheets beyond its scenes are asked of the film's stop: it says how many it carries
MORE = 8      # so many painter orders a film with acting may have more than one without (the desk, 2 Jan 2027: about Rs 42; above that it is asked)


def most(scenes_now, secs, second_now, room):
    """The most action pages of this film: the cell ACT_PAGES_MOST, what its longer scenes and the shared empty places save and MORE, and what its stop still carries; the smallest of the three."""
    try: cell = max(0, int(float(S("ACT_PAGES_MOST") or 0)))
    except (TypeError, ValueError): cell = 0
    return max(0, min(cell, freed(scenes_now, secs, second_now) + MORE, int(room)))


SHORT_PAGES = 2      # of an own Short


def for_short(ep, flow, pages, most=SHORT_PAGES):
    """The action pages of an own Short (it has no page of its people: whoever acts is shown to the painter by another picture of the Short's first page, which is painted before), and its pages with the played places empty. -> the action pages."""
    from whatifs import flowplan as FP
    scenes = flow["scenes"]; followed(scenes); first = {f["name"] for f in pages[0]["fields"]}; play = []; pictured = {}
    try: most = min(most, int(float(S("ACT_PAGES_MOST") or 0)))
    except (TypeError, ValueError): most = 0
    for s in scenes:      # who acts here must be seen in a scene that stays painted
        if not s.get("acts") or s["n"] in pictured.values(): continue
        seen = {w: pictured.get(w) or next((q["n"] for q in sorted(scenes, key=lambda q: len(q["who"])) if q is not s and q not in play and not q.get("like") and w in q["who"] and FP.field(q["n"]) in first), None) for w in {a["who"] for a in s["acts"]}}
        if all(seen.values()): pictured.update(seen); play.append(s)
    cast = [{"fields": [{"of": w, "name": FP.field(n)} for w, n in pictured.items()]}]; out = sheets(ep, flow, play, cast, max(0, most))
    emptied(pages, scenes, flow["people"])
    return out


def choose(scenes, people, most):
    """[(key, action, person, scene)] of the pages worth painting, the dearest first, and {scene number: its keys}. A scene is played only when every act in it has its page; a page that serves several scenes comes before one that serves one, the first thirty seconds and the turns of the story before the rest."""
    by = {x["name"]: x for x in people if not x.get("creature") and not x.get("child")}; need = {}
    for s in scenes:
        if s.get("acts") and all(a["who"] in by for a in s["acts"]): need[s["n"]] = {_key(s, a, by): (a, by[a["who"]], s) for a in s["acts"]}
    def value(s):      # a turn of the story and the first thirty seconds before all else, the late quiet scenes last; mere walking last
        acts = s.get("acts") or []; force = any(a.get("turn") for a in acts) or s.get("power") == "great"; walks = all(re.match(r"walk|back_away|crawl", a["does"]) for a in acts)
        return (6.0 if float(s["t0"]) < 30 else 1.5 if float(s["t0"]) < 60 else 1.0) * (4.0 if force else 1.5 if s.get("hits") or s.get("close") else 1.0) * (.2 if walks else 1.0)
    worth = {s["n"]: value(s) for s in scenes}; got, order = set(), []
    while True:
        best = None
        for n, keys in need.items():
            new = set(keys) - got
            if not new or len(got) + len(new) > most: continue
            gain = sum(worth[m] for m, k in need.items() if set(k) - got and not set(k) - got - new) / len(new)
            if best is None or gain > best[0] + 1e-9: best = (gain, n, new)
        if best is None: break
        for k in need[best[1]]:
            if k in best[2]: order.append((k, *need[best[1]][k]))
        got |= best[2]
    return order, {n: list(k) for n, k in need.items() if set(k) <= got}


def sheets(pid, made, own, cast, most):
    """The action pages of this film as sheets to be bought (they stand between the people's pages and the scenes'), and made["scenes"] marked: "plays" = [the page of each act]. cast = the people's sheets: whoever has no picture there does not act."""
    pictured = {f["of"]: f["name"] for c in cast for f in reversed(c.get("fields") or []) if f.get("of") and not str(f.get("name")).endswith("_back")}
    for s in made["scenes"]: s.pop("plays", None)
    order, plays = choose([s for s in own], [x for x in made["people"] if x["name"] in pictured], most); lib = library(); out, ids = [], {}
    for k, (key, a, person, s) in enumerate(order, 1):
        ids[key] = f"act_{k:02d}"; wears = _wears(s, person)
        out.append({"id": ids[key], "kind": "place", "moment": True, "flow": "act", "of": person["name"], "action": a["does"], **({q: a[q] for q in ("how", "goes", "size", "like", "loop") if q in a} | {"beats": [a.get("from") or "", *(b["do"] for b in a["beats"])], **({"goes": "right"} if a.get("loop") and a["goes"] == "left" else {})} if a.get("beats") else {}), "layout": "act", "ground": "none", "beings": [person["name"]], "picture": pictured[person["name"]],
                    "person": {k: person.get(k) for k in ("name", "called", "look", "sex")}, "wears": wears, "first_wears": str(person.get("clothes") or ""), "fields": [{"name": ids[key]}]})
    by = {x["name"]: x for x in made["people"]}
    for s in own:
        if s["n"] in plays: s["plays"] = [ids[_key(s, a, by)] for a in s["acts"]]
    asked = sorted({a.get("how") or a["does"] for s in own for a in s.get("acts") or []})
    log(f"film {pid}: {sum(1 for s in own if s.get('acts'))} of its {len(own)} scenes were directed with somebody acting, {len(plays)} are played from {len(out)} action pages (at most {most}): {', '.join(asked)[:200]}", "INFO", pid)
    return out


def shared(own, people=()):
    """Scenes that are played in the same place, with nobody else in it, share ONE painting of it empty: each but the first shows another part of it. Marks them "floor" = the scene whose painting it is; -> the scenes that still need a painting of their own."""
    homes, out = {}, []
    for s in own:
        s.pop("floor", None); s.pop("part", None)
        if not s.get("plays") or set(s["who"]) - {a["who"] for a in s["acts"]}: out.append(s); continue
        spots_ = {a.get("at") or "middle" for a in s["acts"]}; key = f"{str(s['place']).casefold()}|{s.get('cam') or ''}|{s.get('hour') or ''}"; home = homes.setdefault(key, [s["n"], 0])
        if home[0] == s["n"] or home[1] >= 3: homes[key] = [s["n"], 0]; out.append(s); continue
        home[1] += 1; s["floor"], s["part"] = home[0], {"left": 1, "right": 2}.get(next(iter(spots_)), 3) if len(spots_) == 1 else 0      # the part of the place in which he really stands; two at two sides need all of it
    return out


FREE = "The ground or floor of the lower third lies open and free from side to side: somebody who is NOT painted here will move over it."
CLOSE_FREE = "Somebody who is NOT painted here will stand close before us: the {} of the picture holds nobody and nothing that matters."


def emptied(pages, scenes, people):
    """The fields of the scenes that are played: the place without whoever acts. What the field said before is kept in it ("whole"), for the day a page cannot be painted."""
    from whatifs import filmfacts as FA, flowplan as FP
    by = {FP.field(s["n"]): s for s in scenes if s.get("plays")}; called = {x["name"]: x["called"] for x in people}; lib = library()
    for sh in pages:
        if not isinstance(sh, dict) or sh.get("flow") not in ("wide", "tall"): continue
        for f in sh.get("fields") or []:
            s = by.get(f.get("name"))
            if not s or f.get("plays"): continue
            away = list(dict.fromkeys(a["who"] for a in s["acts"])); rest = [w for w in s["who"] if w not in away]; near = any(entry(a).get("crop") == "half" for a in s["acts"]); spot = s["acts"][0].get("at") or "middle"
            what = s.get("empty") or "The place itself as the words say, with its light, its free floor and its things."; gone = " and ".join(called.get(w, w) for w in away)
            new = {"text": f"{s['place']}. Seen {s['view']}. {what} {CLOSE_FREE.format(spot) if near else FREE}", "deed": what, "count": FP.how_many({**s, "who": rest, "first": what}, people), "in": " ".join(x for x in (f"In it: {', '.join(rest)}." if rest else "", f"Not in it: {gone}.") if x)}
            new["facts"] = FA.shot_words(s, people, away); f["whole"] = {k: f[k] for k in (*new, "worn") if k in f}; f.pop("worn", None); f.update(new); f["plays"] = list(s["plays"])
        if keep := [p for f in sh.get("fields") or [] for p in f.get("plays") or []]: sh["plays"] = list(dict.fromkeys(keep))
    return pages


def settled(sh, lost=()):
    """Is this action page decided: painted, or given up?"""
    return "ready" in sh or str(sh.get("id") or "") in lost


def may_paint(sh, every, lost=()):
    """Before a page of scenes is ordered: False while an action page its scenes play from is still out. Where one was given up, its scenes are painted with their people in them, as in any film."""
    if not sh.get("plays"): return True
    acts = {str(a.get("id")): a for a in every if isinstance(a, dict) and a.get("flow") == "act"}
    if any(k in acts and not settled(acts[k], lost) for k in sh["plays"]): return False
    good = lambda k: bool((acts.get(k) or {}).get("ready")) and k not in lost
    for f in sh.get("fields") or []:
        if f.get("plays") and not all(good(k) for k in f["plays"]): whole(f)
    sh["plays"] = list(dict.fromkeys(k for f in sh.get("fields") or [] for k in f.get("plays") or []))
    if not sh["plays"]: sh.pop("plays")
    return True


def whole(f):
    """A scene's field is ordered with its people again."""
    for k in ("text", "deed", "count", "in", "facts"): f.pop(k, None)
    f.update(f.pop("whole", {})); f.pop("plays", None)


def staged(painted):
    """Once everything is painted: each scene whose place was painted empty and whose pages are there gets "stage" = its acts with their pages; flowplan.shots hands it on."""
    fields = painted.get("fields") or {}; empty = {str(f.get("name")): f["plays"] for sh in painted.get("sheets") or [] if isinstance(sh, dict) and sh.get("ready") for f in sh.get("fields") or [] if isinstance(f, dict) and f.get("plays")}
    from whatifs import flowplan as FP
    for s in (painted.get("flow") or {}).get("scenes") or []:
        s.pop("stage", None); home = FP.field(s.get("floor") or s["n"]); keys = empty.get(home) and (s.get("plays") if s.get("floor") else empty[home])
        if keys and len(keys) == len(s.get("acts") or []) and (fields.get(home) or {}).get("pic") and all((fields.get(k) or {}).get("pic") for k in keys): s["stage"] = [{**a, "page": fields[k]["pic"], **({"part": s["part"]} if s.get("floor") and s.get("part") else {})} for a, k in zip(s["acts"], keys)]
    was = {}      # the same act of the same person again within AGAIN_S: only its end is played, never the whole a second time
    for s in sorted((s for s in (painted.get("flow") or {}).get("scenes") or [] if s.get("stage")), key=lambda s: float(s.get("t0") or 0)):
        for a in s["stage"]:
            if not a.get("loop") and a["does"] == OWN and a["t0"] - was.get(a["page"], -1e9) < AGAIN_S: a["tail"] = True
            was[a["page"]] = a["t1"]


FIRST_ACT_S, FIRST_BEFORE_S = 1.2, .75      # the strongest act at the head of a reel: so long, and so long before it lands


def strongest_act(shots, seen):
    """P28: which act a reel out of the film begins with: [(from, to, shot)] are its pictures in the film's seconds -> (the picture, the second it is shown from) or None = nobody acts strongly in it, or its first picture already does.
    Only what the reel itself tells later: nothing is promised that does not come, and no word and no sound is added."""
    got = []
    for k, (a, b, n) in enumerate(seen):
        f = (shots[n].get("flow") or {}) if 0 <= n < len(shots) and isinstance(shots[n], dict) else {}
        for x in f.get("stage") or []:
            if x.get("does") != OWN or x.get("loop") or x.get("how") == "near": continue
            t = float(x["beats"][0]["t"]); go = max(a, t - FIRST_BEFORE_S)
            if t < b and go + FIRST_ACT_S <= b: got.append(((bool((f.get("event") or {}).get("name")) + bool(x.get("turn")), x.get("goes") == "us", -k), k, go))
    if not got: return None
    _r, k, go = max(got); return None if not k and go - seen[0][0] < .8 else (k, go)


def told(p, painted):
    """The film's mark for the list of what was decided: somebody acts in it, or its story gave nobody anything to do."""
    if not on(): return
    scenes = painted["flow"]["scenes"]; n = sum(1 for s in scenes if s.get("stage")); lost = [sh for sh in painted.get("sheets") or [] if isinstance(sh, dict) and sh.get("flow") == "act" and not sh.get("ready")]
    log(f"film {p['id']}: in {n} of its {len(scenes)} scenes the people act" + (f"; {len(lost)} action pages were given up, those scenes are paintings" if lost else ""), "INFO", p["id"])
    if n or not any(s.get("acts") for s in scenes):
        try:
            from whatifs import decided as DEC
            DEC.mark("ACTING_ON", p["id"])
        except Exception as e: log(f"the mark of the acting was not kept ({type(e).__name__})", "WARN", p["id"])


def borrowed(stage, src, s):
    """The acts of scene src on the seconds of scene s, which shows src's painting."""
    k = s["secs"] / max(.1, src["secs"])
    return [_later(a, lambda t: s["t0"] + (t - src["t0"]) * k) for a in stage]


# ------------------------------------------------------------------ the order of a page, and the page that comes home
def order(sheet):
    """The painter's words for one action page. The first attached picture is the guide page, the second the person."""
    if sheet.get("beats"): return _own_order(sheet)
    a = library().get(sheet["action"]) or {}; x = sheet["person"]; cols, rows = a.get("grid") or [4, 2]; n = cols * rows; word = {8: "eight", 6: "six", 4: "four"}.get(n, str(n)); half = a.get("crop") == "half"
    outfit = sheet["wears"] if sheet["wears"] != sheet["first_wears"] else ""; _t, hit = times(sheet["action"], a); wind = (a.get("wind") if a.get("wind") is not None else (BEATS.get(re.sub(r"_(at_us|front)$", "", sheet["action"])) or (None,))[0]); far = [k + 1 for k in (wind, hit) if k is not None]
    from whatifs import tellkind as TK
    return (f"Paint {word} drawings of ONE person in one movement: {str(a.get('say') or sheet['action']).rstrip('.')}.\n"
            f"The FIRST attached picture is the guide page: {word} bare grey bodies, {cols} in a row, {rows} rows. The SECOND attached picture shows the person: {x.get('called')}. {x.get('look')}.\n"
            f"Put this person in the place of every grey body: the same pose, the same size, the same spot of the page, turned the same way, hands and feet where the grey ones are{', cut off below at the same line' if half else ', the feet on the same line'}. {word.capitalize()} bodies, nobody else.\n"
            + (f"The pose is strong: in drawing {' and '.join(map(str, far))} arms, legs and back go a little further than the grey body. " if far else "") + "The head leads, the hands come last; coat, hair and whatever hangs loose arrive later than the body and still hang back.\n"
            + (f"The clothes are NOT those of the second picture: in all {word} the person wears {outfit}.\n" if outfit else "")
            + f"The person carries and wears exactly this, in all {word}, nothing else: {sheet['wears']}. The grey bodies are bare: no coat tail, scarf, bag or hair comes from them.\n"
            f"HOW THE PERSON IS DRAWN, the same in all {word}: {TK.PERSON} The face shows what the movement feels like.\n"
            "Pure white everywhere behind and between the bodies, also in the empty bands above and below. No ground, no shadow on the ground, no line of the guide, no frame, no grey, no numbers, no lettering.")


def _own_order(sheet, short=False):
    """The same for a movement in the director's own words: one attached picture, the person; no guide. In few words: the painter refused a long order of this kind twice on 2 Jan 2027 and painted the same one at once from a short one. short = the mend's form, one sentence."""
    from whatifs import tellkind as TK
    x = sheet["person"]; near = sheet["how"] == "near"; outfit = sheet["wears"]; first, *to = sheet["beats"]; ground = "pink-purple" if re.search(r"\b(green|olive|emerald|khaki|teal|mint)\b", f"{sheet['wears']} {x.get('look')} {' '.join(sheet['beats'])}", re.I) else "green"
    size = "from the chest up, half from the front, the shoulders always at the same place of the cell, cut off below at the same line" if near else "the whole body with both feet, seen from low down and half from the front, always the same size and place in the cell"
    way = {"us": ", straight at us", "left": ", to the left", "right": ", to the right"}.get(sheet.get("goes"), "")
    if sheet.get("loop"): move = LOOPS[to[0]][0].format(way="straight at us" if sheet.get("goes") == "us" else "to the right, seen half from the front", even=EVEN); size = "the whole body with both feet, seen from low down, all the same size and at the same place of the cell"
    elif len(to) == 1: move = f"ONE movement{way} in eight even small steps, from this: {first or 'the body at rest'}, to this: {to[0]}, {EVEN}"
    else: move = f"two movements{way} in four even small steps each: drawings 1 to 4 from this: {first or 'the body at rest'}, to this: {to[0]}; drawings 5 to 8 go on from there to this: {to[1]}, {EVEN}"
    if short: return f"The same person as in the attached picture, same face, same hair, same ink line, wearing {outfit}, alone on one flat plain {ground} background, only the person, no ground, no snow, no wall, no furniture under or behind: eight drawings in two rows of four, {size}: {move}."
    return (f"The SAME person as in the attached picture ({x.get('called')}) again, same face, same hair, same ink line, ALONE on ONE flat plain {ground} background, only the person, no ground, no snow, no wall, no furniture under or behind the person: eight drawings in two rows of four, {size}.\n"
            f"{move[0].upper()}{move[1:]}.\n"
            + ("Nothing else changes between them." if near else "" if sheet.get("loop") else "The movement is strong and goes to its very end; coat and hair hang back a little behind it.") + "\n"
            f"In all eight the person wears and carries exactly this: {outfit}. Nothing on the person is {ground}.\n{TK.PERSON}\n"
            f"Wide free {ground} around every drawing: none touches the next one or the edge. No piece of ground, wall, snow or furniture with the person, no shadow, no lines, no numbers, no letters.")


def guide_page(action, folder):
    """The guide page as the painter gets it: its 2:1 page in the middle of a white 16:9 one, so that no cell is stretched."""
    from PIL import Image
    src = _pages().guide(action); to = os.path.join(folder, f"guide_{action}.png")
    if not os.path.isfile(to):
        os.makedirs(folder, exist_ok=True)
        with Image.open(src) as im: im = im.convert("RGB"); w, h = WIDE_PAGE; page = Image.new("RGB", (w, h), (255, 255, 255)); g = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS) if im.size[0] != w else im; page.paste(g, (0, (h - g.size[1]) // 2)); page.save(to)
    return to


def refs(sheet, fields, wd, fetch=None):
    """The pictures that go with the order (the guide page of a recorded action, and the person), or None while the person's own picture is not there."""
    rel = str((fields.get(sheet.get("picture")) or {}).get("pic") or ""); path = os.path.join(wd, rel)
    if not rel: return None
    if not os.path.isfile(path):
        from whatifs import skins as SK
        try: os.makedirs(os.path.dirname(path), exist_ok=True); (fetch or SK._fetch)(os.path.basename(path), path)
        except Exception as e: log(f"the picture of a person who acts did not come down ({scrub(e)[:80]})", "WARN")
    return [*([] if sheet.get("beats") else [("", guide_page(sheet["action"], wd))]), ("", path)] if os.path.isfile(path) else None


def page_of(path, to, whole=False):
    """What the painter sent, cut back to the guide's 2:1 page (whole: as it is, for a page without a guide)."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB"); w, h = im.size; want = round(w / 2)
        if h > want and not whole: top = (h - want) // 2; im = im.crop((0, top, w, top + want))
        os.makedirs(os.path.dirname(to), exist_ok=True); im.save(to)
    return to


def drawings(page, action, how=""):
    """([the cut-out drawings, BGRA, None where one is not usable], [what is wrong with each, "" = nothing]), read through actpage."""
    if action == OWN:
        from whatifs import inkpage as IP
        return IP.drawings(page, how == "near")
    got = _pages().cells(page, action)
    return [d["rgba"] if d.get("ok") else None for d in got], ["" if d.get("ok") else ", ".join(d.get("wrong") or ["nobody is drawn there"]) for d in got]


def sheet_ready(fid, sheet, wd, buy=None, pays=None, paper=None, skip_pays=False, before_full=None, defer_retry=None, second=False, kept=None, tally=None):
    """paintbuy.sheet_ready for an action page: bought, cut, read by code alone. Small things cost nothing: a bad drawing is left out and its neighbour stands longer. Fewer than GOOD_LEAST good ones = ONE mend, then it is given up. Never raises but for an order that is out."""
    from whatifs import paintbuy as PB, sellers as SL
    ep, sid = PB._ep(fid), PB._sid(sheet); folder = PB._wd(fid, wd); key = PB.order_key(sheet); rec, _save = PB._tally(paper, tally)
    no = lambda fault: {"ready": False, "fault": fault, "sheet_file": None, "fields": [], "points": None, "same": None, "used": [], "inr": 0.0, "layout": "act", "ground_line": None}
    half = buy is None and S("PICTURE_HALF_PRICE_ON", bool); again = lambda fault: _own_order(sheet, short=True) if sheet.get("beats") else PB._again(sheet, fault)      # the mend of a page from words is its short form
    fault, best = "", None; known = half and SL.pic_known(f"{ep}|sheet|{sid}|1"); had = rec is not None and f"{sid}|{key}" in (rec.get("painted_twice") or {})
    twice = second or known or had or bool(sheet.get("last"))
    for attempt in ((1,) if twice else (0, 1)):
        trial = {**sheet, "order_key": key, **({"text": again(fault)} if attempt and fault else {})}; have = had and not known or second      # the mend was painted already: what is kept is read, never ordered a third time
        try: path = PB.buy_sheet(fid, trial, wd, buy=buy, pays=pays, force=bool(attempt) and not have, paper=paper, skip_pays=skip_pays and not (attempt and not twice), before_full=before_full, kept=kept, tally=tally, again_for="too few good drawings")
        except (SL.PictureLater, SL.Unsettled): raise
        if not path: return no(f"the action page {sid} was not bought") if best is None else no(fault)
        try: page = page_of(path, os.path.join(folder, "fields", PB.field_name(ep, sid, sid)), bool(sheet.get("beats"))); cut, wrong = drawings(page, sheet["action"], sheet.get("how") or "")
        except Exception as e: log(f"the action page {sid} could not be read ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); cut, wrong = [], ["it could not be read"]; page = path
        good = sum(c is not None for c in cut); fault = "; ".join(f"drawing {k}: {w}" for k, w in enumerate(wrong, 1) if w)[:300]
        log(f"action page {sid} ({sheet.get('how') or sheet['action']}): {good} of {max(len(wrong), 1)} drawings are good" + (f"; {fault[:160]}" if fault else ""), "INFO" if good >= GOOD_LEAST else "WARN", ep)
        if good >= GOOD_LEAST:
            try:
                from whatifs import skins as SK
                SK._keep(os.path.basename(page), page)
            except Exception as e: log(f"the action page {sid} was not kept in the store ({scrub(e)[:80]})", "WARN", ep)
            return {"ready": True, "fault": "", "sheet_file": path, "fields": [{"name": sid, "file": page, "ok": True, "faults": []}], "points": None, "same": None, "used": [os.path.basename(page)], "inr": 0.0, "layout": "act", "ground_line": None, "order": key, "kept": PB.kept_name(ep, sid, key)}
        best = good
        if not attempt and defer_retry is not None: defer_retry.append((sheet, {**sheet, "text": again(fault), "order_key": key}, 1, fault)); return None      # the mend goes at half price too, with the others
    if sheet.get("beats") and sheet.get("like") and sheet.get("refs"):      # the last way: the recorded guide page that comes nearest
        last = {k: v for k, v in sheet.items() if k not in ("beats", "how", "goes", "like", "loop", "text", "order_key", "refs")}; last.update(action=sheet["like"], last=True); last.update(text=order(last), refs=[("", guide_page(sheet["like"], folder)), *sheet["refs"]])
        log(f"action page {sid}: two pages from words were not good enough, it is painted over the recorded {sheet['like']}", "WARN", ep)
        return sheet_ready(fid, last, wd, buy, pays, paper, skip_pays, before_full, None, False, kept, tally)
    return no(f"only {best} of its drawings are good after one mend")


# ------------------------------------------------------------------ a played scene, as it is handed to the machines
def job(shot, x, wd, fields=None, fetch=None):
    """What a view of a played scene carries for the drawing: {"first": the empty place, "act": the acts on the clip's own clock}; None = this view plays nobody, or a file of it is not here."""
    f = (shot or {}).get("flow") or {}
    if not f.get("stage"): return None
    from whatifs import skins as SK
    t0 = float(shot.get("t0") or 0) + float((x.get("trim") or {}).get("skip") or 0); secs = float(x.get("secs") or shot.get("secs") or 0)
    place = str(((fields or {}).get(shot["layers"][0]["place"]) or {}).get("pic") or ""); need = [place, *(a["page"] for a in f["stage"])]
    for rel in need:
        path = os.path.join(wd, rel)
        if rel and not os.path.isfile(path):
            try: os.makedirs(os.path.dirname(path), exist_ok=True); (fetch or SK._fetch)(os.path.basename(rel), path)
            except Exception: pass
        if not rel or not os.path.isfile(path): log("a played scene lacks a painting on this machine: it is not played", "WARN"); return None
    keep = lambda a: {k: a[k] for k in ("who", "does", "looks", "at", "size", "how", "goes", "beats", "like", "part", "from", "back", "loop", "tail") if k in a}; acts = [_later({**keep(a), "t0": a["t0"], "t1": a["t1"]}, lambda t: t - t0, page=os.path.join(wd, a["page"])) for a in f["stage"] if a["t0"] - t0 < secs - .3]
    return {"first": os.path.join(wd, place), "act": acts or [{**keep(a), "page": os.path.join(wd, a["page"]), "t0": 0.0, "t1": secs} for a in f["stage"][-1:]]}


def sign(acts):
    """The acts of a job as they go into its mark: a page painted anew is drawn anew."""
    out = []
    for a in acts:
        with open(a["page"], "rb") as f: out.append([{k: v for k, v in a.items() if k != "page"}, hashlib.sha256(f.read()).hexdigest()[:12]])
    return out


# ------------------------------------------------------------------ the playing
def _own_track(a, good, n, fps):
    """Of an act in the director's own words: ([the drawing in every frame of the clip], [how far the movement is, 0 to 1], the frame in which it lands or None). A strong one ENDS on its word, a near one begins on it; before it the first drawing stands, after it the last."""
    use = lambda k: min((q for q in range(8) if good[q]), key=lambda q: (abs(q - k), q)); u = fps / 30; one = STEP * u
    if a.get("loop"): rate = LOOPS[a["beats"][0]["do"]][1] / fps; return [use(int(f * rate + 1e-6) % 8) for f in range(n)], [f / max(1, n - 1) for f in range(n)], None
    steps = 8 // len(a["beats"]); way = (steps - 1) * one; strong = a.get("how") != "near"; go, last = [], 4 * u
    for k, b in enumerate(a["beats"]): x = min(max(last, b["t"] * fps - (way if strong and not k else 0)), n - way - (8 if k == len(a["beats"]) - 1 else 20) * u); go.append(max(0.0, x)); last = go[-1] + way + 5 * u
    back = max(a["back"] * fps, go[-1] + way + 15 * u) if a.get("back") is not None else n; seen, far = [], []
    for f in range(n):
        k = 0
        for q, x in enumerate(go):
            if f >= x: k = q * steps + min(steps - 1, int((f - x) / one))
        if f >= back: k = max(0, 7 - int((f - back) / one))
        seen.append(use(k)); far.append(min(1.0, max(0.0, (f - go[0]) / way)) if f < back else max(0.0, 1 - (f - back) / way))
    if a.get("tail"): seen, far = [max(k, use(5)) for k in seen], [max(.7, q) for q in far]
    hit = round(go[0] + way) if strong else None; return seen, far, hit if hit is not None and hit < n else None


def _as_painted(a, folder):
    """An act in beats whose page was painted over a recorded guide after all (its page is 2:1): it is played as that action, its blow on the same second."""
    import cv2, numpy as np
    if a["does"] != OWN or not a.get("like"): return a
    im = cv2.imread(os.path.join(folder, a["page"]))
    if im is None or im.shape[1] / im.shape[0] < 1.95 or np.median(im[:12], axis=(0, 1)).min() < 200: return a      # a guide's ground is white, ours never is
    if a.get("loop"): return {**{k: v for k, v in a.items() if k not in ("beats", "how", "goes", "like", "from", "loop")}, "does": a["like"]}
    hold, hit = times(a["like"], library()[a["like"]]); at = a["beats"][0]["t"]
    return {**{k: v for k, v in a.items() if k not in ("beats", "how", "goes", "like", "from", "back", "loop")}, "does": a["like"], "looks": "left" if a.get("goes") == "left" else "right", "t0": round(max(0.0, at - sum(hold[:hit or 0]) / 30), 2)}


def _track(action, e, good, t0, t1, n, fps, until=None):
    """Of one act: (its first frame, [(drawing, body heights moved since it began)] to its end, the frame of its hit or None). A run or walk goes round ROUNDS times and ends where the person's next act begins; every other action ends in its last drawing, which stands."""
    hold, hit = times(action, e); loop = bool(e.get("loop")); travel = [float(v or 0) for v in (e.get("travel") or [0] * len(hold))]; use = lambda k: min((q for q in range(len(hold)) if good[q]), key=lambda q: (abs(q - k), q))
    speed = 1.0 if loop or hit is not None else min(1.4, max(.85, (t1 - t0) * 30 / max(1, sum(hold)))); out, far, at, knock = [], 0.0, 0.0, None
    for r in range(ROUNDS if loop else 1):
        for k, h in enumerate(hold):
            if r or k: far += travel[k]
            if k == hit: knock = len(out)
            at += h * speed * fps / 30; out += [(use(k), far)] * (round(at) - len(out))
    a = max(0, round((until * fps) - len(out)) if loop and until is not None else round(t0 * fps))
    if loop and until is not None and round(until * fps) < len(out): out = out[len(out) - max(1, round(until * fps)):]      # the next act comes early: the run is seen from its middle on
    return a, out, None if knock is None or a + knock >= n else a + knock


def _light(place, x, tall=False):
    """How the light of the place falls on a white drawing: what each colour is multiplied with, from the painting around where the person stands."""
    import numpy as np
    h, w = place.shape[:2]; a, b = max(0, int(x - .25 * w)), min(w, int(x + .25 * w)); m = place[int(.3 * h):int(.95 * h), a:max(b, a + 1)].reshape(-1, 3).mean(0) / 255.0; lum = max(.04, float(m.mean()))
    return np.clip((.66 + .5 * lum) * (m / lum) ** .3, .5, 1.06).astype("float32")


def stage(plan, folder, w, h, fps):
    """Everything about a played scene that is known before its first frame: (the place scaled over the frame, the actors with their drawings and where they are in every frame, the camera in every frame, marks for the sound)."""
    import cv2, numpy as np
    lib = library(); n = max(2, math.ceil(float(plan["secs"]) * fps)); pic = cv2.imread(os.path.join(folder, plan["pic"])); tall = h > w; part = int(plan["act"][0].get("part") or 0)
    whole_ = (pic.shape, (0, 0, *pic.shape[:2]))
    if part: q = round(.76 * pic.shape[1]); x = (0, pic.shape[1] - q, (pic.shape[1] - q) // 2)[(part - 1) % 3]; pic = pic[pic.shape[0] - round(.76 * pic.shape[0]):, x:x + q]; whole_ = (whole_[0], (whole_[0][0] - pic.shape[0], x, *pic.shape[:2]))      # another part of the same place
    k = max(w / pic.shape[1], h / pic.shape[0]); place = cv2.resize(pic, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); W0 = place.shape[1]
    acts = sorted((_as_painted(a, folder) for a in plan["act"]), key=lambda a: a["t0"]); names = list(dict.fromkeys(a["who"] for a in acts)); close = any(entry(a).get("crop") == "half" for a in acts); actors, marks, knocks, flies, plain = [], [], [], [], plan.get("plainly")
    near = plan.get("near") and not close; goes_by = [who for who in names if all(entry(a).get("own") and a.get("loop") and a.get("goes") in ("left", "right") for a in acts if a["who"] == who)] if not (close or near or plain) else []
    along = bool(goes_by) and (len(names) == 1 or not tall); z0 = 1.34 if close and not tall else 1.3 if along and not tall else 1.12      # room for the camera to go along
    for i, who in enumerate(names):
        mine = [a for a in acts if a["who"] == who]; side = mine[0].get("at") or ("middle" if len(names) == 1 else "left" if i == 0 else "right"); spot = W0 / 2 + ((AT[side] if not part else (AT[side] - (0, .24, .12)[(part - 1) % 3]) / .76) - .5) * w * (.7 if tall else 1.0) / z0; rows = []      # in a part of the place he stands on the same spot of it
        main = next((a for a in mine if not entry(a).get("loop")), mine[0]); size = SIZES[main["size"]] * (TALL if tall else 1.0)
        for j, a in enumerate(mine):
            e = entry(a); own = bool(e.get("own")); cut, _wrong = drawings(_crisp(os.path.join(folder, a["page"]), h) if own else os.path.join(folder, a["page"]), a["does"], a.get("how") or ""); good = [c is not None for c in cut]
            if not any(good): raise ValueError("an action page has no drawing")
            cell = next(c for c in cut if c is not None).shape[0]; half = e.get("crop") == "half"; to = -1 if a["looks"] == "left" else 1; light = _light(place, spot); moved = None
            if own:
                from whatifs import inkpage as IP
                T, B = IP.tallest(cut), IP.widest(cut); seen_, far_, hit = _own_track(a, good, n, fps)
                if plain: seen_, far_, hit = [seen_[0]] * n, [0.0] * n, None
                if hit is not None: words = " ".join(str(b["do"]) for b in a["beats"]); flies.append((hit, i, next(c for q, c in THINGS if re.search(rf"\b({q})s?\b", words, re.I)) if BREAKS.search(words) and any(re.search(rf"\b({q})s?\b", words, re.I) for q, _c in THINGS) else "dust" if DUSTS.search(words) and not entry(a).get("crop") == "half" else "", {"left": -1, "right": 1}.get(a.get("goes"), 0)))
                side_ = {"left": -1, "right": 1}.get(a.get("goes"), 0) if not plain else 0; dist = LOOPS[a["beats"][0]["do"]][2] * n * LOOPS[a["beats"][0]["do"]][1] / (8 * fps) if a.get("loop") else ASIDE; dist = min(dist, ACROSS * w / (size * h)) if a.get("loop") else dist; moved = np.array(far_) * dist * side_ * to
            if own and not a.get("loop") and not half: cut = [_touching(c) for c in cut]
            light = .45 + .55 * light if own else light; cut = [None if c is None else _lit(c, light, to < 0) for c in cut]
            begin, track, hit = (0, list(zip(seen_, moved)), hit) if own else (0, [(next(q for q in range(len(good)) if good[q]), 0.0)], None) if plain else _track(a["does"], e, good, a["t0"], a["t1"], n, fps, mine[j + 1]["t0"] if j + 1 < len(mine) else None)
            body = size * h / z0; px = HALF[tall] * h / (GUIDE_LINE * cell) * (1 if half else 0) or size * h / (float(e.get("tall") or BODY * 512) * cell / 512)      # a half figure fills the height up to its head, a whole one by its standing height
            if own: most_w = (1.15 if half else .98) * w; tall_h = min((.90 if not tall else .6) * h if half else min(.9, size * 1.25) * h if a.get("goes") == "us" else size * h, most_w * T / B); px = tall_h / (T * cell); body = size * h / z0
            at_us = a["does"].endswith("_at_us") and e.get("loop"); grow = [1.0] * len(track) if not at_us else [.55 + .6 * (q / max(1, len(track) - 1)) ** 1.6 for q in range(len(track))]      # whoever runs at us grows
            if own and a.get("goes") == "us" and not plain: low_ = FROM_FAR if a.get("loop") else NEARER; grow = [low_ + (1 - low_) * q for q in far_]
            slant = own and a.get("loop") and side_
            if slant: grow = [FROM_ASIDE + (1 - FROM_ASIDE) * q for q in far_]
            rows.append({"from": begin, "track": track, "cut": cut, "scale": px, "half": half, "way": to * body * track[-1][1], "body": to * body, "grow": grow, "deep": bool(own and a.get("goes") == "us" or slant), "over": OVER[half] if own else 0.0, "top": [None if c is None else _top(c) for c in cut], "does": a["does"]})
            if hit is not None and (own or a["does"] in JOLT): knocks.append(hit); marks += [{"t": round(hit / fps, 2), "kind": JOLT[a["does"]]}] if JOLT.get(a["does"]) else []
        from whatifs import inkpage as IP
        wide = max((IP.widest(r["cut"]) * next(c for c in r["cut"] if c is not None).shape[1] * r["scale"] for r in rows if not r["half"]), default=0.0)      # also lying down all of this one is in the picture, and as large as standing
        if wide > .92 * w:
            for r in rows:
                if not r["half"]: f = .92 * w / wide; r["scale"] *= f; r["body"] *= f; r["way"] *= f
        stands = next((k for k, a in enumerate(mine) if not entry(a).get("loop")), None)      # where this one stands still is the place the director named; a run comes from outside to it, and a run alone leaves the picture
        if stands is None:
            stands = len(rows); last = rows[-1]; out_ = W0 / 2 + math.copysign(w / (2 * z0) + .42 * abs(last["body"]), last["way"] or 1) if last["does"].startswith(("run", "walk")) and not last["does"].endswith("_at_us") and not plain else W0 / 2 + last["way"] / 2 if last["deep"] and last["way"] else spot
        else: out_ = spot
        x = out_ - sum(r["way"] for r in rows[:stands])
        for r in rows: r["x0"] = x; x += r["way"]
        seen = []
        for f in range(n):
            r = next((q for q in reversed(rows) if f >= q["from"]), rows[0]); k = min(max(f - r["from"], 0), len(r["track"]) - 1); c, far = r["track"][k]; seen.append((rows.index(r), c, r["x0"] + r["body"] * far, r["grow"][k]))
        actors.append({"rows": rows, "seen": seen, "spots": [spot if stands == len(rows) else q[2] if q[0] >= stands else out_ for q in seen]})      # the camera waits for a run where it ends
    if any(r["half"] for a in actors for r in a["rows"]): place = (cv2.GaussianBlur(place, (0, 0), BEHIND[0] * h) * BEHIND[1]).astype("uint8")
    u = np.linspace(0, 1, n); z = z0 * (1 + .04 * u * u * (3 - 2 * u))
    if knocks: q = np.clip((np.arange(n) - (knocks[0] - .45 * fps)) / (.4 * fps), 0, 1); z = z * (1 + .035 * q * q * (3 - 2 * q))      # the camera eases in while the body winds up
    who = [next((i for i in range(len(names)) if any(a["who"] == names[i] and a["t0"] <= f / fps <= a["t1"] for a in acts)), None) for f in range(n)]; now = next((q for q in who if q is not None), 0); cx = []
    for q in who: now = now if q is None else q; x = actors[now]["spots"][len(cx)]; cx.append(x if tall else W0 / 2 + .35 * (x - W0 / 2))
    if along: a = actors[names.index(goes_by[0])]; late = round(.25 * fps); cx = [W0 / 2 + (.9 if tall else .6) * (a["seen"][max(0, f - late)][2] - W0 / 2) for f in range(n)]      # the camera eases after the one who runs
    cx = _smooth(cx, max(1, int((.5 if along else .2 if tall else .6) * fps))); edge = w / (2 * z); room = (W0 / 2 - edge) / (1 + NEAR_FLOOR if along else 1); cx = np.minimum(W0 / 2 + room, np.maximum(W0 / 2 - room, cx)); dy = np.zeros(n)
    beside = _heads_on(place, plan, *whole_) if not plain else []
    for i, a in enumerate(actors): a["beside"] = beside; a["flies"] = [(f, what, way) for f, who_, what, way in flies if who_ == i]; a["along"] = along
    for hit in knocks:
        for q, v in enumerate((.011, -.007, .003)):
            if hit + q < n: dy[hit + q] += v * h
    cy = np.full(n, np.nan); rest = max(next((f for f in range(n - 1, 0, -1) if a["seen"][f][:2] != a["seen"][f - 1][:2]), 0) for a in actors) + round(1.3 * fps)      # everything has happened and nobody moves any more: a hard cut nearer to the one who acted last, or nothing would be told until the scene ends
    if near:      # the whole scene at his head and shoulders, going with him (facts.near_in)
        a = actors[now]; z = np.full(n, z0 * 1.75); e = w / (2 * z); ys = []
        for i, c, _x, g in a["seen"]: r = a["rows"][i]; ys.append((HORIZON + (GROUND - HORIZON) * g if r["deep"] else GROUND) * place.shape[0] - (GUIDE_LINE * r["cut"][c].shape[0] - r["top"][c][0]) * r["scale"] * g / z0)
        cx = np.minimum(W0 - e, np.maximum(e, _smooth([q[2] for q in a["seen"]], max(1, int(.2 * fps))))); cy = np.array(_smooth(ys, max(1, int(.2 * fps)))) + .28 * h / z
        for q in actors:
            for r in q["rows"]: r["scale"] *= 1.75      # frames() measures the drawings by the zoom of the first picture
    elif n - rest > 1.5 * fps and not any(r["half"] for a in actors for r in a["rows"]) and not plain:
        a = actors[now]; i, c, x, g = a["seen"][rest]; r = a["rows"][i]; z[rest:] *= 1.55; cx[rest:] = np.minimum(W0 - w / (2 * z[rest:]), np.maximum(w / (2 * z[rest:]), x)); head = GROUND * place.shape[0] - (GUIDE_LINE * r["cut"][c].shape[0] - r["top"][c][0]) * r["scale"] * g / z0; cy[rest:] = head + .28 * h / z[rest:]
    return place, actors, cx, cy, z, dy, marks


def _crisp(path, h):
    """A page from words as large as the picture needs it: made sharp by the net that sharpens the paintings, where its file is there."""
    import cv2
    im = cv2.imread(path)
    if im is None or h < 900 or im.shape[1] < 1500: return im
    try:
        from whatifs import ownmove as OM, wholedraw as WD
        return WD.sharpened(im, 2 * im.shape[1], 2 * im.shape[0], os.environ.get("OWN_WEIGHTS") or OM._home())
    except Exception as e: log(f"the drawings were not sharpened ({type(e).__name__}: {scrub(e)[:80]})", "WARN"); return im


def _smooth(v, r):
    import numpy as np
    v = np.asarray(v, float); return np.convolve(np.concatenate([np.full(r, v[0]), v, np.full(r, v[-1])]), np.ones(2 * r + 1) / (2 * r + 1), "valid")


def _top(cut):
    """(the row where a drawing begins, the middle column of its uppermost part): its head, but for a raised hand."""
    import numpy as np
    m = cut[:, :, 3] > 90; rows = np.where(m.sum(1) > .035 * m.shape[1])[0]; t = int(rows[0]) if len(rows) else 0; xs = np.where(m[t:t + max(2, m.shape[0] // 12)].any(0))[0]; return t, float(xs.mean()) if len(xs) else m.shape[1] / 2


def _lit(cut, light, mirror):
    import cv2, numpy as np
    c = cv2.flip(cut, 1) if mirror else cut.copy(); c[:, :, :3] = np.clip(c[:, :, :3].astype("float32") * light, 0, 255).astype("uint8"); return c


def _low(cut):
    """(the lowest row of a drawing that is solid, how far that is over the ground line in parts of the drawing's height)"""
    import numpy as np
    low = np.nonzero((cut[:, :, 3] > 127).sum(1) > 2)[0]; b = int(low[-1]) + 1 if len(low) else round(cut.shape[0] * GUIDE_LINE); return b, (cut.shape[0] * GUIDE_LINE - b) / cut.shape[0]


def _touching(cut):
    """Whoever is drawn a little over the ground line stands on it: he would float. Who is well over it leaps and stays there."""
    import numpy as np
    if cut is None: return None
    b, air = _low(cut); n = round(air * cut.shape[0])
    if not 0 < n or air > LEAPS: return cut
    q = np.roll(cut, n, 0); q[:n, :, 3] = 0; return q


def _lay(frame, cut, x, y, sx, sy, shade=False):
    """One drawing laid on the frame, its ground point at (x, y)."""
    import cv2, numpy as np
    H, W = frame.shape[:2]; c = cut.shape[0]; gx, gy = cut.shape[1] / 2, c * GUIDE_LINE
    if shade:      # as ink is laid: one flat dark shape with a hard edge under the one who stands there
        xs = np.nonzero((cut[:, :, 3] > 127).any(0))[0]
        if len(xs): b, air = _low(cut); up = max(.45, 1 - 2.2 * air) if air > LEAPS / 2 else 1.0; mid = x + ((xs[0] + xs[-1]) / 2 - gx) * sx; r = .4 * (xs[-1] - xs[0]) * sx * up; o = frame.copy(); cv2.ellipse(o, (int(mid), int(y if air > LEAPS / 2 else y + (b - gy) * sy - .05 * r)), (max(2, int(r)), max(2, int(r * .13))), 0, 0, 360, (58, 40, 30), -1, cv2.LINE_AA); q = .42 * up; cv2.addWeighted(o, q, frame, 1 - q, 0, frame)      # its middle lies at the lowest point that touches; of who is in the air it is smaller and paler
        return
    else: M = np.float32([[sx, 0, x - sx * gx], [0, sy, y - sy * gy]])
    P = np.array([[0, 0, 1], [cut.shape[1], 0, 1], [0, c, 1], [cut.shape[1], c, 1]], float) @ M.T; a, b = max(0, int(P[:, 0].min()) - 24), min(W, int(P[:, 0].max()) + 24); t, d = max(0, int(P[:, 1].min()) - 24), min(H, int(P[:, 1].max()) + 24)
    if b <= a or d <= t: return
    M[:, 2] -= [a, t]; part = frame[t:d, a:b]
    q = cv2.warpAffine(cut, M, (b - a, d - t), flags=cv2.INTER_CUBIC if sx > 1 else cv2.INTER_AREA); m = q[:, :, 3].astype("float32") / 255; part[:] = cv2.blendLinear(part, q[:, :, :3], 1 - m, m)


def _heads_on(place, plan, pic_shape, cut_):
    """The heads found in the empty place (ownmove.found_heads), in dots of the place: [(x, y, r)]."""
    H, W = pic_shape[:2]; y0, x0, hh, ww = cut_; k = place.shape[0] / hh; out = [((h["at"][0] * W - x0) * k, (h["at"][1] * H - y0) * k, h["r"] * H * k) for h in plan.get("heads") or []]; return [(x, y, r) for x, y, r in out if 0 < x < place.shape[1] and 0 < y < place.shape[0] and .012 * place.shape[0] < r < .3 * place.shape[0]]


def _leant(place, heads, t):
    """The place at second t with each of these heads leant on its neck."""
    import cv2, numpy as np
    out = None
    for i, (x, y, r) in enumerate(heads):
        q = t - .7 - 1.1 * i % LEAN_EVERY
        if q < 0: continue
        m = int(q / LEAN_EVERY); step = min(1.0, (int((q - m * LEAN_EVERY) * 12) + 1) / 3); way = -1 if i % 2 else 1; was, now = (LEAN[(m - 1) % 4] if m else 0.0), LEAN[m % 4]; turn = math.radians(way * (was + (now - was) * step))
        if abs(turn) < 1e-4: continue
        nx, ny, big = x, y + 1.15 * r, 2.3 * r; a, b, c, d = max(0, int(x - big)), min(place.shape[1], int(x + big)), max(0, int(y - big)), min(place.shape[0], int(y + big)); X, Y = np.meshgrid(np.arange(a, b, dtype="float32"), np.arange(c, d, dtype="float32")); w = np.clip((big - np.hypot(X - x, Y - y)) / (1.15 * r), 0, 1); w = w * w * (3 - 2 * w) * np.clip((ny + .35 * r - Y) / (.7 * r), 0, 1); u = -turn * w; cs, sn = np.cos(u), np.sin(u)
        out = place.copy() if out is None else out; out[c:d, a:b] = cv2.remap(place, (nx + (X - nx) * cs - (Y - ny) * sn).astype("float32"), (ny + (X - nx) * sn + (Y - ny) * cs).astype("float32"), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return place if out is None else out


def _near_floor(place, h):
    """The place with the ground before his feet darker and a little soft: what is nearest to us."""
    import cv2, numpy as np
    H = place.shape[0]; m = np.clip((np.arange(H) / H - GROUND) / (1 - GROUND), 0, 1)[:, None, None]; soft = cv2.GaussianBlur(place, (0, 0), max(.5, .004 * h)).astype("float32") * .62; return np.clip(place * (1 - m) + soft * m, 0, 255).astype("uint8")


def _smeared(cut, way):
    """A drawing drawn out along its way, thin: what is left in the eye."""
    import cv2, numpy as np
    n = max(3, int(.07 * cut.shape[0])); m = cut[:, :, 3:].astype("float32") / 255; two = lambda x: cv2.blur(cv2.blur(x, (n, 1)), (n, 1)); a = two(m)[:, :, None]; c = two(cut[:, :, :3].astype("float32") * m) / np.maximum(a, 1e-3); stripe = cv2.GaussianBlur(np.random.default_rng(3).random((cut.shape[0], 1)).astype("float32"), (1, 9), 2.0); stripe = np.clip((stripe - stripe.mean()) / (stripe.std() + 1e-6) * .6 + .3, 0, 1).reshape(-1, 1, 1); return np.dstack([np.clip(c, 0, 255), a * 255 * .5 * stripe]).astype("uint8")


def _fly(frame, place, what, way, t, at, to, s, seed):
    """What breaks flies on falling arcs and stays lying; where a body comes down, dust goes along the ground. In the place's own colours; no ring, no star, no glow."""
    import cv2, numpy as np
    rnd = np.random.default_rng(seed + 11); x0, ground, body = at; H, W = place.shape[:2]; px = lambda x, y: place[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))].astype(float); g = 2.9 * body
    if t < .9:
        for _ in range(9):
            go, up, r = rnd.uniform(-1, 1) + .5 * way, rnd.uniform(.0, .05), rnd.uniform(.04, .09) * body; q = 1 - (1 - t / .9) ** 2; x, y = to(x0 + go * body * (.2 + .4 * q), ground - up * body * q); r = r * (.5 + .9 * q) * s; c = .7 * px(x0 + go * body, ground) + .3 * np.array([206, 210, 212.]); pad = int(r * 1.3) + 2; x, y = int(x), int(y); a, b, e, d = max(0, x - pad), min(frame.shape[1], x + pad), max(0, y - pad), min(frame.shape[0], y + pad)
            if b > a and d > e: part = frame[e:d, a:b]; m = np.zeros(part.shape[:2], "float32"); cv2.ellipse(m, (x - a, y - e), (max(1, int(r)), max(1, int(r * .55))), 0, 0, 360, 1.0, -1); m = (cv2.GaussianBlur(m, (0, 0), max(.5, .22 * r)) * .42 * min(1.0, 5 * t + .2) * (1 - t / .9))[:, :, None]; part[:] = (part * (1 - m) + c * m).astype("uint8")
    if what == "dust": return
    for _ in range(18):
        vx, vy, high, r = (rnd.uniform(-.7, .7) + .7 * way) * body, rnd.uniform(.2, 1.5) * body, rnd.uniform(.25, .75) * body, rnd.uniform(.012, .04) * body * s; turn, spin = rnd.uniform(0, 6.3), rnd.uniform(-9, 9); floor = ground + rnd.uniform(-.03, .06) * body; from_ = x0 + (.42 * way if way else .42 * math.copysign(1, vx)) * body + rnd.uniform(-.14, .14) * body; c = np.array(what, float) * (.45 + .55 * float(np.clip(px(x0, ground - .5 * body).mean() / 190, .35, 1))) * rnd.uniform(.8, 1.15); form = [(q + rnd.uniform(-.5, .5), rnd.uniform(.6, 1.3)) for q in np.linspace(0, 6.28, int(rnd.integers(3, 6)), endpoint=False)]
        down = (vy + math.sqrt(vy * vy + 2 * g * max(0.0, floor - (ground - high)))) / g; u = min(t, down); x, y = to(from_ + vx * u, ground - high - vy * u + g * u * u / 2); flat = .45 if t >= down else 1.0; pts = np.array([[x + r * l * math.cos(q + turn + spin * u), y + r * l * flat * math.sin(q + turn + spin * u)] for q, l in form]); cv2.fillPoly(frame, [pts.round().astype("int32")], tuple(float(v) for v in np.clip(c * .9, 0, 255)), cv2.LINE_AA); cv2.polylines(frame, [pts.round().astype("int32")], True, (34, 26, 22), max(1, round(.0016 * frame.shape[0])), cv2.LINE_AA)


def frames(plan, folder, w, h, fps, out=None):
    """Every frame of a played scene, in order (out = the dict that gets its marks)."""
    import cv2, numpy as np
    place, actors, cx, near, z, dy, marks = stage(plan, folder, w, h, fps); H0 = place.shape[0]; z0 = z[0]
    if out is not None: out["marks"] = marks; out["faces"] = []
    for f in range(len(z)):
        s = z[f]; low = GROUND * H0 - (GROUND - .5) * h / s; cy = min(H0 - h / (2 * s), max(h / (2 * s), low if near[f] != near[f] else near[f])) + dy[f] / s; M = np.float32([[s, 0, w / 2 - s * cx[f]], [0, s, h / 2 - s * cy]])
        if not f: still = place = _near_floor(place, h) if actors[0]["along"] else place
        place = _leant(still, actors[0]["beside"], f / fps) if actors[0]["beside"] else place
        if actors[0]["along"]:
            rows = (np.arange(h, dtype="float32") - M[1, 2]) / s; deep = np.clip((rows / H0 - GROUND) / (1 - GROUND), 0, 1) * NEAR_FLOOR * (cx[f] - place.shape[1] / 2); frame = cv2.remap(place, ((np.arange(w, dtype="float32") - M[0, 2]) / s + deep[:, None]).astype("float32"), np.repeat(rows[:, None], w, 1).astype("float32"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        else: frame = cv2.warpAffine(place, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        for a in actors:
            i, c, x, g = a["seen"][f]; r = a["rows"][i]; k = r["scale"] * s / z0 * g; new = None if a["seen"][min(f + 4, len(z) - 1)][:2] != a["seen"][f][:2] else next((q for q in range(3) if f > q and a["seen"][f - q][:2] != a["seen"][f - q - 1][:2]), None); k *= 1 + (r["over"] * LANDS[new] if new is not None else 0); foot = HORIZON + (GROUND - HORIZON) * g if r["deep"] else GROUND; sx = (x - cx[f]) * s + w / 2; sy = h * 1.02 - dy[f] if r["half"] else (foot * H0 - cy) * s + h / 2; breath = 1 + .0035 * math.sin(2 * math.pi * f / fps / 3.4)
            if not r["half"]: _lay(frame, r["cut"][c], sx, sy, k, k, True)
            if new == 0 and (way := next((q[2] for q in a["flies"] if 0 <= q[0] - f <= 1), 0)): _lay(frame, _smeared(r["cut"][c], way), sx - way * .03 * h, sy, k, k)      # for one picture, where it lands: thin streaks behind the edge of who came from a side
            _lay(frame, r["cut"][c], sx, sy, k, k * breath)
            for hit, what, way in a["flies"]:
                if what and f >= hit: _fly(frame, place, what, way, (f - hit) / fps, (a["seen"][hit][2], GROUND * H0, abs(r["body"]) or .5 * h), lambda x_, y_: ((x_ - cx[f]) * s + w / 2, (y_ - cy) * s + h / 2), s, hit)
            if out is not None and w > h and not f % max(1, round(fps / 4)):      # where the head stands, so that no letter of ours lies on it
                top, mid = r["top"][c]; r_ = .075 * BODY * 512 * k * (2.1 if r["half"] else 1.0) * r["cut"][c].shape[0] / 512; hx = sx + (mid - r["cut"][c].shape[1] / 2) * k; hy = sy + (top - r["cut"][c].shape[0] * GUIDE_LINE) * k + r_; box = [round(v, 3) for v in ((hx - r_) / w, (hy - r_) / h, (hx + r_) / w, (hy + r_) / h)]
                if box[2] > 0 and box[0] < 1:
                    if not out["faces"] or out["faces"][-1][0] != round(f / fps, 2): out["faces"].append([round(f / fps, 2), []])
                    out["faces"][-1][1].append(box)
        yield frame


def draw(plan, folder, out, w, h, fps):
    """A played scene as a film file: wholemove.draw's place for a plan with "act". -> {"marks": ...}."""
    from whatifs import truecolour as TC
    rep = {}; q = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", *TC.TAGS, out], stdin=subprocess.PIPE)
    try:
        for frame in frames(plan, folder, w, h, fps, rep): q.stdin.write(frame.tobytes())
    finally: q.stdin.close(); code = q.wait()
    if code: raise RuntimeError("the played scene could not be written")
    return {"marks": rep.get("marks") or [], "faces": rep.get("faces") or []}
