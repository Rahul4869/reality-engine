"""FLOW: one painting with everybody in it becomes one unbroken scene of whole-body action, for the film and for its Short. See docs/CURRENT/SYSTEM.md."""
# A film of cut-out figures over grounds, a new small clip every two or three seconds, looks like stitched pieces (seen and dropped, 30 Dec 2026). Here code cuts the voice into scenes of 3 to 5 seconds (what is bought for the opening: 6 to 7.6) at the
# ends of its lines, one director says what the first picture of each shows and what happens in it, word by word; every first picture is one field of a painted sheet, and the month's machine plays it on in one go.
# The painted road carries it as it is: a scene is one shot with one whole painting in it (paintplan), its sheet a place sheet with moment true (paintbuy), its clip a view's clip (paintalive).
# Nothing here raises into a film: whatever cannot be read twice is said in the log and the painted road goes on as before (cell PAINT_FLOW_ON FALSE = always).
import copy, hashlib, json, math, os, re

from whatifs.core import S, log, scrub

LEAST_S, BEST_S, MOST_S = 3.0, 4.7, 5.0      # a scene of the month's machine: past four seconds, and at a second event, its people vanish or change (forty clips looked at, 30 Dec 2026)
LONG_LEAST, LONG_BEST, LONG_MOST, OPEN_S, OPEN_MOST = 6.0, 6.9, 7.6, 15.0, 3      # ... and one that opens the film and is bought (paintalive.GREAT_SCENE)
WHOLE_S = 6.0             # words without a stop are one scene up to here: five seconds of the machine, played a little slower, and never a cut in the middle of what is said
PART = 30                 # scenes a question: a longer answer is cut off
PAINTED_LEAST = 0.4       # so many of the scenes have a painting of their own, or the film does not flow
STEPS_MOST, STEPS_LONG, HITS_MOST = 2, 3, 4
ORDER_MOST = 7800         # letters of one order to the painter
CAST, CASTS_MOST = "flow_cast_", 2      # the people of the film whole, four a sheet: the reference of every other sheet
LOOK = ("Very simple, bold characters: perfectly round, smooth cream-white heads without nose and ears, two big black oval eyes with strong expressive brows, a simple mouth, thick clean ink outlines, slim simple bodies with "
        "real hands; hair only where it is named, and whoever is no human being keeps its own shape in the same line and with the same eyes. Flat colours with one strong rim light, dramatic anime lighting, clean painted "
        "background, lots of depth. Bright, strong light on every face and body, at night too, against the dark behind them. Everything easy to read on a phone.")
LOOK_GROWN = LOOK.replace("two big black oval eyes with strong expressive brows", "simple black eyes under heavy half-closed lids with strong brows").replace("slim simple bodies", "grown bodies").replace(" Flat colours with one strong rim light, dramatic anime lighting, clean painted background, lots of depth. Bright, strong light on every face and body, at night too, against the dark behind them. Everything easy to read on a phone.", " Flat colours, one strong rim light, a clean painted background with depth; bright light on every face and body, at night too; easy to read on a phone.")      # one cast for all kinds: the same type, its lovers with hair, beard and lids (tellkind.GROWN)
NONE = "No text, no letters, no frame, no logo."
SPOTS = {"grid": ("top left", "top right", "bottom left", "bottom right"), "row": ("far left", "second from the left", "third from the left", "far right")}
SIZES = ("from very far, the whole place over them", "whole bodies, filling the height", "from the knees up, close")
SIDES = ("from the front", "from the left side", "from the right side", "from low down, looking up", "from high up, looking down", "half from the side")
CHILD = re.compile(r"\b(child|children|kid|boy|girl|baby|toddler|schoolboy|schoolgirl|little (?:brother|sister|son|daughter)|(?:[1-9]|1[0-7])[- ]years?[- ]old|teenager)\b", re.I)
CLOSED = "all of it thick, closed and long, with long sleeves and long trousers"

DIRECTOR = "You are the director of the most watched animated films. You see a story as a few great unbroken pictures in which everybody acts with the whole body. Answer with JSON only."
ORDER = """THE SCENES OF A FLOWING FILM. A narrator tells the story; the voice is recorded. Each scene below is ONE painting with everybody in it that comes alive and is played as ONE unbroken shot for its seconds: no cut, no second picture. Its words are spoken while it plays. Say for every scene what is painted and what happens.
PEOPLE. "people": whoever is seen in the film, each {"name": as the lines call them, "called": how somebody who has never heard the name would point them out in the picture (the round-headed tall woman in the long blue coat), "look": age, build, head, hair only if they have it, what they carry, "clothes": what they wear from the neck to the shoes, each thing with its colour, one outfit for the whole film, all of it closed, "child": true or false, "creature": true for an animal or a being that is no round-headed person}. A stranger tells any two of them apart at one glance, by colour and shape. Whoever is grown up looks grown up at first glance, attractive and well dressed; in a love story both are people one wants to look at. A child is warmly dressed, long sleeves, long trousers.
Each scene:
"place": where it is, the hour, the weather and what stands near, in the middle and far away; the same place keeps the same words. It is the greatest place in which these words can happen, never a bare room where the story has a world.
"who": the names of everybody in it, at most four; a crowd belongs to the place.
"view": how near, and from which side; two scenes in a row in one place differ in it. Faces are seen: nobody from behind.
"first": the painting, in three or four sentences: where everybody stands and how large, which way each faces, and what each body does at the very moment BEFORE the deed: the arm drawn back, the foot lifted, the rock already tilting. Nothing is held over a head. Everybody and everything the scene will need is already there, for nobody and nothing can come in later.
"goes": ONE deed: one step, or two where the second is only what the first does to the others (a scene marked "long": up to three). A shout is one scene, the fall it causes is the next. Each step {"on": the one word of this scene's words on which it falls, exactly as it is spoken, "does": one or two sentences}; the first has "on": "" and starts with the first picture. It tells this scene's words with the sound off: a whole body does something large and clear, with weight: who moves which part of the body and which way, and what cloth, things and the ground do in answer. Nobody only stands, waits or looks. It ends in something that has visibly changed. Here people are named as in "called", never by name. Clothes stay on and closed.
"close": true where two people are so near that they touch, hand or take something. Such a scene only where the story needs it: else the two act at a distance, or one after the other.
A scene marked "height" is a great moment: its first picture stands IN the deed, in the split second in which it breaks loose (both feet already off the ground, the blow already flying), for its quiet run-up is the scene before.
An ordinary scene counts as much as the greatest: in it too somebody's body fights, struggles or gives in, so that the joke or the trouble is understood with the sound off.
"hits": the one to three loudest sounds, each {"on": the word on which it is heard, "what": one of SOUNDS}.
Where the words tell a thought, a feeling or a rule, show the deed in which it can be seen. What was changed in one scene is still changed in the next. No lettering anywhere.
%sAnswer: {"people": [...], "scenes": [{"n": 1, "place": "...", "who": ["..."], "view": "...", "first": "...", "goes": [{"on": "", "does": "..."}], "close": false, "hits": [{"on": "...", "what": "..."}]}]}, every scene below, in order."""


POWER = """THE POWER IS SEEN. In this film somebody has a power. Beside "people" and "scenes" the answer has "power_look": {"what": the one form in which the eye sees it every time (what comes out of whom, how it travels, what it leaves on whoever it hits), "colour": one colour that nothing else in the film has}. Every scene in which the power works also has "power": "great", "small" or "fails", and shows it in its first picture and in its steps: where it comes from, its way, the moment it hits, and what it does to the body of whoever is hit. It is huge in a great moment, small and quiet on an ordinary day, and when it fails it is seen to break, miss or go out.
"""


def asked(power=False): return ORDER % (POWER if power else "")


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


# ------------------------------------------------------------------ the scenes, cut by code
GLUED = frozenset("a an the this that these those my your his her its our their of to by in on at from with into onto over under through for as is are was were be been has have had will would can could must not no very great big small more most every each one two three and or but so if when while who which".split())      # words after which nothing may be cut: the next one belongs to them
JOINS = {"and", "but", "or", "so", "then", "until", "while", "when", "because", "before", "after", "as", "where", "which"}      # words before which a voice may be parted


def _pieces(a, b, words):
    """A stretch longer than one clip in parts of about the same length: at a sentence's end where there is one, else at a comma, else before a joining word, else between two words."""
    out, left = [], a; n = max(1, math.ceil((b - a) / MOST_S - 1e-6)) if b - a > WHOLE_S else 1
    for k in range(n, 1, -1):
        want = left + (b - left) / k; lo, hi = max(left + .5, b - (k - 1) * MOST_S), min(left + MOST_S, b - .5); best = None
        for w, z in zip(words, words[1:]):
            t = float(z["t0"]); said = str(w.get("w") or "").rstrip("\"')")
            if not lo - 1e-6 <= t <= hi + 1e-6: continue
            cost = abs(t - want) + 3 * max(0, LEAST_S - .5 - (t - left), LEAST_S - .5 - (b - t) / (k - 1)) + (0 if said.endswith((".", "!", "?")) else 1.2 if said.endswith((",", ";", ":")) else 1.6 if str(z.get("w") or "").casefold() in JOINS else 3)
            if best is None or cost < best[0]: best = (cost, t)
        t = round(best[1] if best else min(hi, max(lo, want)), 3); out.append((left, t)); left = t
    return out + [(left, b)]


def cut(rows, times, clock=None, long=0):
    """The film in scenes: [{"n", "lines": [1-based], "t0", "t1", "secs"}], without a gap. A scene ends at a line's end; inside a line (at a sentence, else a comma, else a joining word) only where
    the line is too long for one clip, or a scene under three seconds would be left. long = so many scenes at the
    beginning may be long ones (they are bought). A great moment begins its own scene: its run-up belongs to the one before."""
    W = (clock or {}).get("words") or [] if isinstance(clock, dict) else []; L = (clock or {}).get("lines") or [] if isinstance(clock, dict) else []; atoms = []
    for i, (a, b) in enumerate(times):
        a, b = float(a), float(b)
        if b - a < .05:
            if atoms: atoms[-1]["also"] = atoms[-1].get("also", []) + [i]
            continue
        mine = []
        if i < len(L):
            try: f, z = int(L[i].get("first")), int(L[i].get("last")); mine = [w for w in W[f:z + 1] if isinstance(w.get("t0"), (int, float))] if 0 <= f <= z else []
            except (TypeError, ValueError): mine = []
        glued = {float(z["t0"]) for w, z in zip(mine, mine[1:]) if str(w.get("w") or "").casefold() in GLUED}; stops = {float(z["t0"]): str(w.get("w") or "").rstrip("\"')")[-1:] for w, z in zip(mine, mine[1:]) if a + .5 < float(z["t0"]) < b - .5}; joins = {float(z["t0"]) for z in mine if str(z.get("w") or "").casefold() in JOINS}; points = [a] + sorted(stops) + [b]
        parts = [p for x, y in zip(points, points[1:]) for p in _pieces(x, y, [w for w in mine if x - 1e-6 <= float(w["t0"]) < y])]
        atoms += [{"line": i, "t0": round(x, 3), "t1": round(y, 3), "cost": 0 if k == len(parts) - 1 else (0 if stops.get(y, "?") in ".!?" else .3 if stops.get(y, "?") in ",;:" else 9 if y in glued else .6 if y in joins else 2)} for k, (x, y) in enumerate(parts)]
    if not atoms: return []
    place = lambda i: _t(rows[i].get("place") if i < len(rows) and isinstance(rows[i], dict) else "").casefold()
    great = lambda i: i < len(rows) and isinstance(rows[i], dict) and bool(rows[i].get("climax") or rows[i].get("strike"))
    best = [(0.0, 0)]; opens = min(OPEN_S, (long - 1) * LONG_BEST + .1) if long > 0 else -1.0; kind = lambda t0: (LONG_LEAST, LONG_BEST, LONG_MOST, .12) if t0 < opens else (LEAST_S, BEST_S, MOST_S, .6)
    for k in range(1, len(atoms) + 1):
        got = None
        for j in range(k - 1, -1, -1):
            secs = atoms[k - 1]["t1"] - atoms[j]["t0"]
            if secs > LONG_MOST + 1e-6 and j < k - 1: break
            least, good, most, dear = kind(atoms[j]["t0"])
            if secs > most + 1e-6 and j < k - 1: continue
            part = atoms[j:k]; cost = best[j][0] + .4 + dear * (secs - good) ** 2 + (10 + 6 * (least - secs) if secs < least - 1e-6 else 0) + part[-1]["cost"]
            cost += 4 * any(great(y["line"]) and not great(x["line"]) for x, y in zip(part, part[1:])) + 3 * sum(place(x["line"]) != place(y["line"]) for x, y in zip(part, part[1:]))
            if got is None or cost < got[0]: got = (cost, j)
        best.append(got)
    ends, k = [], len(atoms)
    while k: ends.append((best[k][1], k)); k = best[k][1]
    out = []
    for n, (j, k) in enumerate(reversed(ends)):
        part = atoms[j:k]; t0, t1 = part[0]["t0"] if n else 0.0, part[-1]["t1"]
        out.append({"n": n + 1, "lines": sorted({x["line"] + 1 for x in part} | {i + 1 for x in part for i in x.get("also", [])}), "t0": t0, "t1": t1, "secs": round(t1 - t0, 3), **({"long": True} if t1 - t0 > WHOLE_S + 1e-6 else {})})
    return out


def said(scene, rows, clock):
    """The words of a scene with the film second each begins: [(word, second)]."""
    W = (clock or {}).get("words") or [] if isinstance(clock, dict) else []
    got = [(str(w.get("w") or ""), float(w["t0"])) for w in W if isinstance(w.get("t0"), (int, float)) and scene["t0"] - .05 <= float(w["t0"]) < scene["t1"] - .01]
    if got or W: return got
    text = " ".join(str(rows[i - 1].get("say") or "") for i in scene["lines"] if i <= len(rows)).split(); n = max(1, len(text)); return [(w, scene["t0"] + scene["secs"] * k / n) for k, w in enumerate(text)]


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


CREATURE = re.compile(r"\b(creature|animal|monster|dragon|dog|cat|horse|bird|fish|whale|bear|wolf|lion|robot|ghost)\b", re.I)
HAIR = re.compile(r"\b(hair\w*|beard\w*|braids?|curls?|ponytail|pigtails?|moustache|mane|fringe)\b", re.I)


def plainly(called): return re.sub(r"\bround-headed ", "", called)


def hairless(text, who):
    """An order draws what it names: where nobody in the scene has hair, no word of it stands in what they do (it grew on bald heads in 7 of 10 clips, 30 Dec 2026)."""
    if any(HAIR.search(re.sub(r"\b(?:no|without|hair only)\b[^,;.]*", "", str(x.get("look")))) for x in who): return text
    return re.sub(r"\bhair\b", "clothes", re.sub(r",\s*hair\b(?=\s*(?:,|and\b))|\bhair\s*(?:,|and\b)\s*|\s*(?:,|\band)\s+hair\b", "", text, flags=re.I), flags=re.I)


def people_of(raw, had=()):
    """The people as the film keeps them, whoever was there before them first: names once, everybody dressed, a child closed and long."""
    out = [copy.deepcopy(x) for x in had]; names = {x["name"].casefold() for x in out}
    for x in raw if isinstance(raw, list) else []:
        if not isinstance(x, dict) or not _t(x.get("name")) or _t(x["name"]).casefold() in names: continue
        q = {"name": _t(x["name"], 60), "called": _t(x.get("called") or x["name"], 120), "look": _t(x.get("look"), 320), "clothes": _t(x.get("clothes"), 320).rstrip(". ")}
        if x.get("creature") is True or CREATURE.search(q["called"]): q["creature"] = True
        elif "round-headed" not in q["called"]: q["called"] = "the round-headed " + re.sub(r"^(?:the|an?)\s+", "", q["called"], flags=re.I)      # the machine keeps the heads it is told of
        if x.get("child") is True or CHILD.search(f"{q['called']} {q['look']}"):
            q["child"] = True; q["clothes"] = _long(q["clothes"])
            if not (re.search(r"\blong", q["clothes"], re.I) and re.search(r"\bclosed\b", q["clothes"], re.I) and re.search(r"trousers|leggings|jeans", q["clothes"], re.I)): q["clothes"] = f"{q['clothes']}, {CLOSED}".lstrip(", ")
        out.append(q); names.add(q["name"].casefold())
    return out


def look_of(d):
    """The power's look in an answer, or None: its form and its colour, both said."""
    q = d.get("power_look") if isinstance(d, dict) else None; return {"what": _t(q["what"], 300).rstrip(". "), "colour": _t(q["colour"], 80).rstrip(". ")} if isinstance(q, dict) and len(_t(q.get("what"))) > 5 and _t(q.get("colour")) else None


def read(d, part, rows, clock, had=()):
    """The director's answer for these scenes: ([people], [scene]). A scene without a painting or a deed is no answer: it is said by its number and asked once more."""
    from whatifs import paintplan as PP
    if not isinstance(d, dict) or not isinstance(d.get("scenes"), list): raise ValueError('the answer has no "scenes"')
    people = people_of(d.get("people"), had); names = {x["name"].casefold(): x["name"] for x in people} | {x["called"].casefold(): x["name"] for x in people} | {plainly(x["called"]).casefold(): x["name"] for x in people}; sounds = set(PP.hit_names())
    got = {}
    for x in d["scenes"]:
        if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit(): got.setdefault(int(x["n"]), x)
    out, bad = [], []
    for s in part:
        x = got.get(s["n"]) or {}; first, place = _t(x.get("first"), 900), _t(x.get("place"), 260); steps, last = [], 0.0; spoken = said(s, rows, clock); raw = [g for g in x.get("goes") or [] if isinstance(g, dict) and len(_t(g.get("does"))) > 12] if isinstance(x.get("goes"), list) else []
        if len(first) < 20 or not place or not raw: bad.append(str(s["n"])); continue
        raw = raw[:STEPS_LONG if s.get("long") else STEPS_MOST]
        for k, g in enumerate(raw):
            at = 0.0 if not k else _second(g.get("on"), spoken, last + .4, s)
            if at is None or (k and at < last + .4): at = last + (s["secs"] - last) / (len(raw) - k + 1)      # a word that is not spoken here, or comes too soon: its share of what is left
            if k and at > s["secs"] - .8:      # no room for a deed of its own: it ends the step before it
                steps[-1]["does"] += " " + _t(g["does"], 420); continue
            last = round(at, 2); steps.append({"at": last, "does": _t(g["does"], 420)})
        hits = []
        for h in x.get("hits") or [] if isinstance(x.get("hits"), list) else []:
            at = _second(h.get("on"), spoken, 0, s) if isinstance(h, dict) and h.get("what") in sounds else None
            if at is not None: hits.append({"t": round(s["t0"] + min(at, s["secs"] - .1), 2), "what": h["what"]})
        out.append({**s, "place": place, "who": list(dict.fromkeys(names[_t(w).casefold()] for w in x.get("who") or [] if _t(w).casefold() in names))[:4] if isinstance(x.get("who"), list) else [],
                    "view": _t(x.get("view"), 120), "first": first, "goes": steps, "hits": sorted(hits, key=lambda h: h["t"])[:HITS_MOST]})
        if x.get("close") is True: out[-1]["close"] = True
        if _t(x.get("power")).casefold() in ("great", "small", "fails"): out[-1]["power"] = _t(x["power"]).casefold()
    if bad: raise ValueError(f"scenes {', '.join(bad)} have no place, no first picture or no deed: every scene needs all three")
    if any(s["who"] == [] and isinstance((got.get(s["n"]) or {}).get("who"), list) and got[s["n"]]["who"] for s in out) and not people: raise ValueError('nobody in "people" is dressed and described')
    return people, out


def sides(scenes):
    """Two scenes in a row in one place are never seen alike: the second takes another distance and another side."""
    for k, s in enumerate(scenes):
        was = scenes[k - 1] if k else None
        if not s.get("view") or (was and was["place"].casefold() == s["place"].casefold() and was["view"].casefold() == s["view"].casefold()):
            s["view"] = next(v for v in (f"{SIZES[(k + a) % 3]}, {SIDES[(k + a) % 6]}" for a in range(6)) if not was or v.casefold() != was["view"].casefold())
    return scenes


def with_power(d, part, rows, clock, had, look):
    """read() of a film with a power: its look is said once, and an answer without it is no answer."""
    look = look or look_of(d)
    if not look: raise ValueError('this film has a power and nobody would see it: "power_look" with its "what" and its "colour" is missing')
    return (*read(d, part, rows, clock, had), look)


def direct(rows, times, clock, money, ask, notes="", keep=None, power=False, long=0):
    """Every scene of the film: {"people", "scenes"}, asked in parts, each told who and what came before. What cannot be read twice raises (comicwrite.Held): begin() takes the old road then."""
    from whatifs import comicwrite as CW, paintplan as PP
    scenes = cut(rows, times, clock, long); people, done, look = [], [], None
    if not scenes: raise ValueError("the voice has no seconds")
    system = DIRECTOR + "\n\n" + asked(power) + (f"\n{notes}" if notes else "") + "\nSOUNDS: " + ", ".join(PP.hit_names())
    for a in range(0, len(scenes), PART):
        part = scenes[a:a + PART]; told = [{"n": s["n"], "secs": s["secs"], "words": " ".join(w for w, _t0 in said(s, rows, clock)), **({"long": True} if s.get("long") else {}), **_facts(s, rows)} for s in part]
        prompt = f"THE STORY SO FAR AND TO COME\n{_story(rows)}\n" + (f"PEOPLE (they stand; name only somebody new)\n{json.dumps(people)}\n" + (f"{power_seen(look)} It stands.\n" if look else "") + f"THE LAST SCENE BEFORE\n{json.dumps({k: done[-1][k] for k in ('place', 'who', 'view', 'first', 'goes')})}\n" if done else "") + "SCENES\n" + "\n".join(json.dumps(x) for x in told)
        if hasattr(money, "keep_for"): money.keep_for(max(0, math.ceil((len(scenes) - a) / PART) - 1))
        purse = PP._PaintPurse(money); go = lambda: list(CW.ask_read(purse, ask, PP.SHOTS_STEP, system, prompt, lambda d: with_power(d, part, rows, clock, people, look) if power else (*read(d, part, rows, clock, people), None)))
        people, got, look = keep.ask(f"flow{part[0]['n']}-{part[-1]['n']}", told, go) if keep is not None else go(); done += got
    if power and not any(s.get("power") for s in done): log("a film with a power shows it in no scene: its look goes into the orders all the same", "WARN")
    return {"people": people, "scenes": sides(done), **({"power_look": look} if look else {})}


def _facts(s, rows):
    """What the paper knows of a scene: who speaks or acts in its lines, where, what it wanted to be seen, and whether it is one of the film's heights."""
    R = [rows[i - 1] for i in s["lines"] if i <= len(rows) and isinstance(rows[i - 1], dict)]; out = {}
    for k in ("who", "place", "seen"):
        v = list(dict.fromkeys(_t(r.get(k), 200) for r in R if _t(r.get(k)) and _t(r.get(k)) != _t(r.get("say"))))
        if v: out[k] = v if len(v) > 1 else v[0]
    if any(r.get(k) for r in R for k in ("climax", "strike", "big", "send", "moment")): out["height"] = "one of the greatest moments of the film: its greatest picture"
    return out


def _story(rows): return _t(" ".join(str(r.get("say") or "") for r in rows if isinstance(r, dict)), 9000)


# ------------------------------------------------------------------ the painter's sheets
def cast_sheets(people):
    """Everybody whole, four a sheet; a place that is left over shows one of them half from the side."""
    out = []
    for a in range(0, min(len(people), 4 * CASTS_MOST), 4):
        four = people[a:a + 4]; fields = [{"name": f"cast_{a + k + 1}", "of": x["name"], "text": f"{x['called']}, alone"} for k, x in enumerate(four)]
        fields += [{"name": f"cast_{a + k + 1}_back", "of": four[k % len(four)]["name"], "text": f"{four[k % len(four)]['called']}, alone, seen half from the side"} for k in range(4 - len(four))]
        out.append({"id": f"{CAST}{a // 4 + 1}", "kind": "place", "moment": True, "flow": "cast", "of": "the people", "layout": "grid", "ground": "none", "look": LOOK, "beings": [x["name"] for x in four], "looks": {x["name"]: f"{x['called']}; {x['look']}; wears {x['clothes']}" for x in four}, "people": four, "fields": fields})
    return out


def scene_sheets(scenes, people, pre="flow_", tall=False, power=None):
    """Every scene's first picture is one field, four scenes in a row a sheet; a field left over is painted as a second choice of the last ones."""
    by = {x["name"]: x for x in people}; out = []; todo = list(scenes); short = -len(todo) % 4
    todo = [(s, field(s["n"], pre)) for s in todo] + [(s, field(s["n"], pre) + "_b") for s in (list(scenes)[::-1] * 4)[:short]]
    for a in range(0, len(todo), 4):
        four = todo[a:a + 4]; who = list(dict.fromkeys(w for s, _f in four for w in s["who"] if w in by))
        out.append({"id": f"{pre}{a // 4 + 1:02d}", "kind": "place", "moment": True, "flow": "tall" if tall else "wide", "of": four[0][0]["place"][:60], "layout": "row" if tall else "grid", "ground": "none", "look": LOOK, "beings": who,
                    "looks": {w: f"{by[w]['called']}; {by[w]['look']}; wears {by[w]['clothes']}" for w in who}, "people": [by[w] for w in who], **({"power_seen": power_seen(power)} if power and any(s.get("power") for s, _f in four) else {}),
                    "fields": [{"name": name, "text": f"{s['place']}. Seen {s['view']}. {s['first']}" + (f" In it: {', '.join(s['who'])}." if s["who"] else "") + ({"great": " THE POWER is at work here, huge, filling the picture.", "small": " THE POWER is at work here, small and quiet.", "fails": " THE POWER fails here and is seen to fail."}.get(s.get("power") if power else "", ""))} for s, name in four]})
    return out


def field(n, pre="flow_"): return f"{pre}s{int(n):03d}"


def order(sheet, cast=()):
    """The whole order for one sheet in plain words: how it is drawn, who is in it and how they are dressed, and its four pictures. cast = the sheets of the people that go with it as pictures."""
    from whatifs import tellkind as TK
    LOOK_, more = (LOOK_GROWN if TK.one() else LOOK, [TK.GROWN] if isinstance(sheet.get("grown"), list) else [])      # one cast for all kinds
    more = [x for x in (TK.grown("pictures"), TK.people(sheet)) if x] + more
    if sheet.get("film_light"): more.append(f"THE LIGHT of this film: {sheet['film_light']}")
    spots = SPOTS["row" if sheet.get("flow") == "tall" else "grid"]; people = sheet.get("people") or []; who = "\n".join(f"{x['name']}: {x['called']}. {x['look']}. Wears {x['clothes']}." for x in people)
    four = "one picture of four equal tall fields side by side" if sheet.get("flow") == "tall" else "one picture of four equal fields, two above and two below"
    if sheet.get("flow") == "cast":
        L = [f"Create {four}, with nothing drawn between them: the people of one 2D animated action series, made to be animated. {LOOK_}",
             "In every field ONE of them alone before a plain light grey wall: on the left the whole body from the head to the shoes, standing upright and seen from the front, nine tenths of the field high; on the right the same head and shoulders once more, large. Clothes complete and closed, each colour clear.", "THE PEOPLE\n" + who] + [x for x in more if not x.startswith("THE LIGHT")]
    else:
        L = [f"Create {four}, with nothing drawn between them. Each field is a single frame of the same 2D animated action series, made to be animated. {LOOK_}"]
        for k, c in enumerate(cast): L.append(f"The {('first', 'second', 'third')[k]} attached picture shows people of this film: " + ", ".join(f"{SPOTS['grid'][i]} {f['of']}" + (" half from the side" if f["name"].endswith("_back") else "") for i, f in enumerate(c.get("fields") or [])) + ". In every field they have exactly this head, this hair, these clothes and colours; take nothing else from it, not its wall and not its poses.")
        if who: L.append("THE PEOPLE, the same in every field they are in; only those who are named in a field are in it.\n" + who)
        L.append("Every field is staged anew for a tall phone picture: the people large, one behind or above the other, the heads in the upper half and well inside the sides, the place rising over them." if sheet.get("flow") == "tall" else "Every field is a wide film picture, full to its own edges, with something near, something in the middle and something far away; every head and hand that acts lies well inside its field.")
        L.append("Every body is caught in the pose from which its movement starts, leaning, drawn back, about to spring: nobody stands like a doll. Every face is seen, from the front or half from the side, nobody from behind, and nothing is held over or before a head." + (" One accent colour a field, only on the thing that matters." if TK.one() else ""))
        L += more
        if sheet.get("power_seen"): L.append(sheet["power_seen"] + " It is seen only in the fields that name it.")
    fields = [f for f in sheet.get("fields") or []][:4]; room = max(300, (ORDER_MOST - len("\n".join(L))) // max(1, len(fields)) - 40)      # a long order shortens every picture alike: none of the four is ever cut away
    L += [f"field {k + 1} ({spots[k]}): {_t(f['text'], room)}" for k, f in enumerate(fields)]
    return "\n".join(L) + "\n" + NONE


def refs(ep, wd, sheet, sheets, get=None):
    """The painted sheets of the people that are in this sheet: [(sheet, its file)]. One that is not on this machine is brought from the store."""
    from whatifs import paintbuy as PB, skins as SK
    out = []
    for c in sheets or []:
        if not isinstance(c, dict) or c.get("flow") != "cast" or not c.get("ready") or not set(c.get("beings") or []) & set(sheet.get("beings") or []): continue
        name = PB.sheet_name(ep, c["id"]); path = os.path.join(wd, name)
        try:
            if os.path.isfile(path) or (get or SK._fetch)(name, path): out.append((c, path))
        except Exception as e: log(f"the picture of the people did not come down ({scrub(e)[:80]})", "WARN", ep)
    return out


# ------------------------------------------------------------------ into the painted road
def usual_inr(sec=None):
    """The usual rupees of one flowing film with its Short: its writing, voice, director, paintings (one sheet in five made again), looks, covers and bought scenes at what they are held at. The machine's dollars are counted apart."""
    from whatifs import comicfilm as CF, costguard as CG, paintalive as PA, paintbuy as PB, paintfilm as PF, paintplan as PP, storyrun as STR
    sec = float(sec or CF.ORDER_S[1]); half = bool(CF.half_picture_on({"ahead": True, "step": "ready"})); by = {x["key"]: float(x["usual_inr"]) for x in CG.paid_steps("long", seconds=sec, half=half)}; n = math.ceil(sec / BEST_S)
    sheets = min(int(1.5 * PP._max()), math.ceil(n / 4) + 1); k = PA.great_most(); long = min(3, k); own = ("writing_shots", "writing_moments", "painted_sheets", "paint_sheets", "paint_shots", "pictures")
    return round(sum(v for x, v in by.items() if x not in own) + math.ceil(n / PART) * PF.ask_usual(PP.SHOTS_STEP) + 1.2 * sheets * (PB.sheet_inr() * (.5 if half else 1) + float(STR.look_inr())) + PA.looks_inr(math.ceil(n / PA.LOT), True)
                 + short_inr() + long * PA.great_inr(PA.sold(LONG_BEST)) + (k - long) * PA.great_inr(PA.sold(BEST_S)), 2)


def usual_usd(sec=None):
    """The usual dollars of the film machine for one flowing film: its scenes less the bought ones, a quarter of them made once more, in two starts."""
    from whatifs import cloud_motion as CM, comicfilm as CF, paintalive as PA
    n = max(0, math.ceil(float(sec or CF.ORDER_S[1]) / BEST_S) - PA.great_most()); one = CM.take_s({"n": CM.grid(BEST_S), "w": PA.CLIP_W, "h": PA.CLIP_H, "tries": 1, "sharp": True})
    return round((n * one * (1 + PA.AGAIN_SHARE) + 2 * CM.takes_s([], False)) * CM.RATE, 2)


def long_most(p):
    """So many of the first scenes are cut long, for the maker of the approved clip: only as many as the film's own stop will still carry when everything else is paid; the month's machine makes no good long one."""
    from whatifs import comicfilm as CF, paintalive as PA
    kind = PA.sold(LONG_BEST); fits = lambda inr: CF._fits(p, inr + short_inr(), "script"); k = 0
    while k < min(OPEN_MOST, PA.great_most() - 1) and PA.great_room(p, 0, kind, fits, k * PA.great_inr(kind)): k += 1
    return k


def sheets_room(p, want, first=0.0):
    """How many painter sheets the film's own stop still carries, its Short's two or three kept free, and what is asked before them (first); never more than are wanted."""
    from whatifs import comicfilm as CF, paintbuy as PB, storyrun as STR
    one = PB.sheet_inr() * (0.5 if CF.half_picture_on(p) else 1.0) + float(STR.look_inr())
    while want > 0 and not CF._fits(p, first + want * one + short_inr(), "pictures"): want -= 1
    return want


def painted_ones(scenes, most):
    """The scenes that get a painting of their own when not all can: first a scene that goes on in the place of the one before it does without, every other one, from the film's end; never what opens the film, a great or a close one."""
    keep = list(range(len(scenes))); same = lambda k: k and scenes[k - 1]["place"].casefold() == scenes[k]["place"].casefold(); dear = lambda k: scenes[k]["t0"] < OPEN_S or scenes[k].get("close") or scenes[k].get("power") == "great"
    for may in (lambda k: same(k) and not dear(k), lambda k: not dear(k), lambda k: True):
        for k in range(len(scenes) - 1, 0, -1):
            if len(keep) <= max(0, most): break
            if k in keep and k - 1 in keep and (k + 1 in keep or k + 1 == len(scenes)) and may(k): keep.remove(k)
    return [scenes[k] for k in keep][:max(0, most)]


def begin(p, script, v, wd, paper, ask=None):
    """The scenes and their sheets into script["painted"]; True = this film flows. False = the painted road as before. Only a wait of the purse or of the machine's queue goes on to the caller, as from every step there."""
    painted = script["painted"]
    if not on() or painted.get("sheets") or painted.get("flow_no"): return False
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF, paintplan as PP, tellkind as TK
    try:
        clock = PF._clock_of(v); T = PF.line_times(script, v); n = len(cut(paper, T, clock)); room = lambda k, c, first=0.0: min(max(1, int(1.5 * PP._max())), sheets_room(p, c + math.ceil(k / 4), first)); has = room(n, 1, math.ceil(n / PART) * PF.ask_usual(PP.SHOTS_STEP))
        if 4 * (has - 1) < PAINTED_LEAST * n: raise ValueError(f"money: its stop carries {has} painter sheets for {n} scenes")      # known before anybody is asked
        CF._sent(p, "paint-ask-shots")
        try:
            with PF._booked_as(PP.SHOTS_STEP): made = direct(paper, T, clock, PF._sheet_purse(p), ask or CW._door, TK.note(script.get("paper")) or TK.one(script.get("paper")), PF._answers(p, script, wd, "flow|"), CW.is_power(script.get("paper")) is True, long_most(p))
        finally: CF._back_in(p)
        cast = cast_sheets(made["people"]); most = room(len(made["scenes"]), len(cast)); own = painted_ones(made["scenes"], 4 * (most - len(cast)))
        if len(own) < PAINTED_LEAST * len(made["scenes"]): raise ValueError(f"money: {most} painter sheets, room for the first pictures of {len(own)} of its {len(made['scenes'])} scenes")
        if len(own) < len(made["scenes"]): log(f"comic film {p['id']}: {most} painter sheets at most: {len(made['scenes']) - len(own)} of its {len(made['scenes'])} scenes begin from the painting of a neighbour", "WARN", p["id"])
        sheets = cast + scene_sheets(own, made["people"], power=made.get("power_look"))
        TK.on_sheets(sheets, script.get("paper"))
        painted["flow"], painted["sheets"] = made, sheets; painted.pop("asked", None); PF._dump(p, script, wd)
        log(f"comic film {p['id']}: it flows: {len(made['scenes'])} unbroken scenes of {min(s['secs'] for s in made['scenes']):.1f} to {max(s['secs'] for s in made['scenes']):.1f} s, {len(made['people'])} people, {len(sheets)} painter sheets", "INFO", p["id"])
        return True
    except (CF.Waits, M.BatchLater): raise
    except Exception as e:
        for k in ("flow", "sheets"): painted.pop(k, None)
        painted["sheets"] = []; painted["flow_no"] = scrub(e)[:160]
        log(f"comic film {p['id']}: its flowing scenes could not be made ({type(e).__name__}: {scrub(e)[:160]}): the painted road goes on as before", "WARN", p["id"]); return False


def shots(flow, fields):
    """One shot a scene: its own painting alone, the camera at rest (the clip carries it). A scene whose painting was not made begins from the nearest one of its place."""
    have = {}; scenes = flow["scenes"]; by = {x["name"]: x for x in flow["people"]}
    for s in scenes:
        f = next((f for f in (field(s["n"]), field(s["n"]) + "_b") if (fields.get(f) or {}).get("pic")), None)
        if f: have[s["n"]] = f
    if not have: return []
    out = []
    for s in scenes:
        near = min(have, key=lambda n: (next(x for x in scenes if x["n"] == n)["place"].casefold() != s["place"].casefold(), abs(n - s["n"]), n)); own = s["n"] in have
        out.append({"n": s["n"], "lines": list(s["lines"]), "t0": s["t0"], "t1": s["t1"], "secs": s["secs"], "layers": [{"place": have.get(s["n"]) or have[near]}], "camera": "still", "size": "whole", "words": (s["who"] or [""])[0], "hits": copy.deepcopy(s["hits"]),
                    "flow": {**{k: copy.deepcopy(s[k]) for k in ("place", "view", "first", "goes")}, "who": [by[w] for w in s["who"] if w in by], **({"close": True} if s.get("close") else {}), **({"power": s["power"], "power_look": flow["power_look"]} if s.get("power") and flow.get("power_look") else {}), **({} if own else {"lent": near})}})
    return out


def marked(plan, shot):
    """The plan of a scene carries the name of its order: a scene told anew is a new clip, its painting stays."""
    if isinstance(plan, dict) and isinstance((shot or {}).get("flow"), dict) and plan.get("layers"):
        plan.pop("letters", None); plan["layers"][0]["flow"] = hashlib.sha256(json.dumps([shot["flow"].get("goes"), shot["flow"].get("who"), shot.get("n")], sort_keys=True).encode()).hexdigest()[:12]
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
        if till > skip + .6 and g["at"] < end - .6: out.append({"at": max(0.0, round(g["at"] - skip, 2)), "does": g["does"]})
    return out or [{"at": 0.0, "does": g["does"]} for g in goes[-1:]]


FIXED = (" One fixed shot from one place: what fills the picture at the start still fills it at the end. Bodies, faces and cloth move fast, with weight and force, from the first frame to the last. "
         "Only the round-headed characters drawn here are ever in the picture, each with the same smooth round head, the same ink lines, colours and light as drawn, and every coat, sweater and shirt stays on and closed as drawn. No cut, no text.")      # word for word what kept heads, people and clothes in the ten clips of 30 Dec 2026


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


def kept(shot, S_, secs, who, film="a big animated action film", how="fast, with weight and force"):
    """The order of a scene whose people have hair, for the month's machine: the picture says what is there, the words only what is done."""
    from whatifs import packaging as PKG, paintalive as PA
    f = shot.get("flow") or {}; said_ = []
    for k, g in enumerate(S_):
        does = " ".join(x for x in re.split(r"(?<=[.!?])\s+", PA.plain([g["does"]])) if not PKG.ad_risk(x)); left = secs - g["at"]
        does = plainly(BEAST.sub("", does))
        for n, x in sorted(enumerate(who), key=lambda q: -len(q[1]["name"])):      # the longest name first, and each through a mark of its own: nobody's look is taken for another one's name
            if not x.get("creature"): does = re.sub(r"(?:\bthe\s+)?(?<![-\w])" + re.escape(PA.plain([re.sub(r"^the ", "", x["name"], flags=re.I)]).rstrip(".")) + r"(?![-\w])", lambda m, n=n: f"\x01{n}\x02" if m[0][0].isupper() else f"\x03{n}\x02", does, flags=re.I)
        does = re.sub("([\x01\x03])(\\d+)\x02", lambda m: (lambda c: c[0].upper() + c[1:] if m[1] == "\x01" and (not m.start() or does[:m.start()].rstrip()[-1:] in ".!?") else c)(PA.plain([shown(who[int(m[2])], False)]).rstrip(".")), does)
        if does: said_.append((f"For the first {_n(S_[1]['at'])} seconds: " if not k and len(S_) > 1 and S_[1]["at"] >= 1.5 else "At once: " if not k else f"For the last {_n(left)} seconds: " if k == len(S_) - 1 and 1.5 <= left <= 3.4 else "Then: " if g["at"] < 1 else f"At second {_n(g['at'])}: ") + does)
    act = " ".join(said_) or "Everybody in the picture goes on from this very moment."; look = f.get("power_look") if f.get("power") == "great" else None      # a small one stands in the picture: named, it lit glasses that were none of it
    light = f" The {look['colour']} light drawn in the picture flares up as it works." if look else "" if PA.WET.search(act) else PA.CLEAR
    return ("The picture is the first frame of a hand-drawn anime film with bold ink lines. In it: " + "; ".join(PA.plain([shown(x)]) for x in who) + f". ONE unbroken {_n(secs)}-second shot of {film}. " + act + light + KEEPS.replace("fast, with weight and force", how))


def words(shot, skip=0.0, secs=None, clip=0.0):
    """The order for a scene: what is drawn stays, who does what, everybody's clothes by name. For the month's machine: one deed and its tail (FIXED). clip = the seconds of a bought clip, which carries more:
    the deeds in their order and at their seconds, a camera that goes along; what comes after the scene is never seen."""
    from whatifs import packaging as PKG, paintalive as PA
    secs = float(secs or shot.get("secs") or MOST_S); S_ = steps(shot, skip, secs); who = (shot.get("flow") or {}).get("who") or []; power = (shot.get("flow") or {}).get("power_look"); said_ = []
    made = float(clip or MOST_S)
    if secs > made: S_ = [dict(g, at=round(g["at"] * made / secs, 2)) for g in S_]; secs = made      # a long scene that was not bought: the machine's five seconds, played slower (paintalive._speed)
    if not clip and haired(who): return kept(shot, S_, secs, who)
    for k, g in enumerate(S_):
        does = " ".join(x for x in re.split(r"(?<=[.!?])\s+", hairless(PA.plain([g["does"]]), who)) if not PKG.ad_risk(x)); left = secs - g["at"]
        for x in who:
            bare = PA.plain([plainly(x["called"])])
            if bare != x["called"]: does = re.sub(r"(?<!round-headed )\b" + re.escape(bare) + r"\b", lambda m, c=PA.plain([x["called"]]): c[0].upper() + c[1:] if m[0][0].isupper() else c, does, flags=re.I)
        if does: said_.append((f"For the first {_n(S_[1]['at'])} seconds: " if not k and len(S_) > 1 and S_[1]["at"] >= 1.5 else "At once: " if not k else f"For the last {_n(left)} seconds: " if k == len(S_) - 1 and 1.5 <= left <= 3.4 and not clip else f"At second {_n(g['at'])}: ") + does)
    if clip and clip > secs + .7: said_.append(f"All of this is done by second {_n(secs)}; then everybody goes on moving in the same way to the end.")
    act = " ".join(said_) or "Everybody and everything in the picture goes on from this very moment."; dressed = "; ".join(PA.plain([f"{x['called']}: {x['clothes']}"]) for x in who if x.get("clothes")); clear = "" if power or PA.WET.search(act) else PA.CLEAR
    head = "Make a video from this picture. The picture is the first frame. Keep its drawn anime style, ink lines and colours and everybody in it exactly as drawn" + (f", in the same clothes from the first to the last frame, all of them on and closed: {dressed}. " if dressed else ". ")
    act += " " + PA.plain([power_seen(power)]) if power else ""
    if not clip: return head + f"ONE unbroken {_n(secs)}-second scene of a big animated action film. " + act + clear + (FIXED if who else PA.PLACE)
    return (head + f"Make ONE unbroken {_n(clip)}-second scene of a big animated action film: no cut, " + ("everybody acts with the whole body the whole time" if who else "everything in it moves the whole time") + ", one thing leads to the next, and the camera moves with them like a film camera. " + act +
            " Heavy, fast and full of life, big clear poses, every movement goes on into the next." + clear + " Nobody new and nothing new comes in, no text, no music, no speech.")


def again(p, script, idxs, extra, v, wd, ask=None, keep=0.0):
    """What the viewer or the check named: those scenes alone are told anew over the paintings they have (nothing is painted again), and get new clips. The changed lines come back; none = the scenes stand."""
    from whatifs import comicwrite as CW, paintalive as PA, paintfilm as PF, paintplan as PP
    painted = script["painted"]; flow = painted["flow"]; todo = [k for k, s in enumerate(painted.get("shots") or []) if isinstance(s, dict) and isinstance(s.get("flow"), dict) and {n - 1 for n in s.get("lines") or []} & set(idxs)]
    if not todo: return []
    try:
        rows = PF.paper_shots(script, v); clock = PF._clock_of(v); old = [painted["shots"][k] for k in todo]; part = [{k: s[k] for k in ("n", "lines", "t0", "t1", "secs")} for s in old]
        prompt = (f"PEOPLE (they stand)\n{json.dumps(flow['people'])}\n{power_seen(flow.get('power_look'))}\nA viewer has seen the finished film and says: {_t(extra, 1200)}\nThe paintings stand and are not made again: give back each scene with its place, who, view and first as they are, and write its goes, close and hits anew, so that what was said is mended and the picture tells the words.\nSCENES\n"
                  + "\n".join(json.dumps({"n": s["n"], "secs": s["secs"], "words": " ".join(w for w, _a in said(s, rows, clock)), **{k: s["flow"][k] for k in ("place", "view", "first", "goes", "power") if k in s["flow"]}, "who": [x["name"] for x in s["flow"]["who"]]}) for s in old))
        system = DIRECTOR + "\n\n" + asked(bool(flow.get("power_look"))) + "\nSOUNDS: " + ", ".join(PP.hit_names())
        with PF._booked_as(PP.SHOTS_STEP): _people, new = CW.ask_read(PP._PaintPurse(PF._purse(p, "check", keep)), ask or CW._door, PP.SHOTS_STEP, system, prompt, lambda d: read(d, part, rows, clock, flow["people"]))
    except Exception as e: log(f"comic film {p['id']}: its scenes were not told again ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p["id"]); return []
    changed = set()
    for k, s in zip(todo, new):
        shot = painted["shots"][k]
        if s["goes"] == shot["flow"]["goes"]: continue
        shot["flow"]["goes"], shot["hits"] = s["goes"], s["hits"] or shot["hits"]; plan = painted["plans"][k]
        had = PA.name_of(plan) if PA.name_of(plan) in ((painted.get("alive") or {}).get("views") or {}) else plan.get("flow_was"); painted["plans"][k] = {**marked(PA.bare(plan), shot), **({"flow_was": had} if had else {})}; changed |= {n - 1 for n in shot["lines"]} & set(idxs)
        scene = next((x for x in flow["scenes"] if x["n"] == shot["n"]), None)
        if scene: scene["goes"], scene["hits"] = copy.deepcopy(shot["flow"]["goes"]), copy.deepcopy(shot["hits"])
    if changed and wd: PF._dump(p, script, wd)
    return sorted(changed)


# ------------------------------------------------------------------ the Short: every scene painted anew, upright
def short(lid, script, p, ups, src, lost, keep, fits, buy=None, look=None):
    """The phone version's flowing views, each from an upright painting of its own with the same people: (the views, who would still be lost). A painting that is not made leaves its view as the wide film's painting gives it."""
    try: return _short(lid, script, p, ups, src, lost, keep, fits, buy, look)
    except Exception as e: log(f"the upright scenes of {p.get('ep')} were not painted ({type(e).__name__}: {scrub(e)[:120]}): the wide film's paintings serve", "WARN", p.get("ep")); return ups, lost


def short_inr():
    """What a film's Short still needs under its film's stop: three upright sheets, one in five made again, and the look at its clips."""
    from whatifs import paintalive as PA, paintbuy as PB, storyrun as STR
    return 3 * 1.2 * (PB.sheet_inr() + float(STR.look_inr())) + PA.looks_inr(1, True)


def _short(lid, script, p, ups, src, lost, keep, fits, buy, look):
    from whatifs import paintbuy as PB, paintshot as PS, sellers as SL, skins as SK, storyrun as STR, tellkind as TK
    flow, shots_ = of(script), (script.get("painted") or {}).get("shots") or []
    if not on() or not flow: return ups, lost
    views = [(i, P, shots_[P["at"]]) for i, P in enumerate(ups) if isinstance(P, dict) and isinstance(P.get("at"), int) and 0 <= P["at"] < len(shots_) and isinstance(shots_[P["at"]].get("flow"), dict)]
    begin_ = {}      # one painting a scene, in the pose from which the part that is shown begins
    for _i, P, s in views:
        skip = float((P.get("trim") or {}).get("skip") or 0); begin_[s["n"]] = min(begin_.get(s["n"], (skip, s))[0], skip), s
    scenes = []
    for n, (skip, s) in begin_.items():
        f = s["flow"]; now = steps(s, skip, max(1.0, s["secs"] - skip))[0]["does"]
        scenes.append({"n": n, "place": f["place"], "view": f["view"], "who": [x["name"] for x in f["who"]], **({"power": f["power"]} if f.get("power") else {}), "first": f["first"] if skip < 1.0 else f"{f['first']} It is painted a moment later, as this begins: {now}"})
    if not scenes: return ups, lost
    ep, up = p["ep"], p.setdefault("flow_up", {"fields": {}, "tried": {}}); sheets = scene_sheets(scenes, flow["people"], pre="up_", tall=True, power=flow.get("power_look")); one = PB.sheet_inr() + float(STR.look_inr())
    TK.on_sheets(sheets, script.get("paper"))
    pay = buy or (lambda kind, text, _ep, path, refs=(): SL.buy(kind, text, lid, path, refs=refs))      # booked on the film: its stop is the one that is asked
    for sh in sheets:
        if all(f["name"] in up["fields"] for f in sh["fields"]) or up["tried"].get(sh["id"], 0) >= 2: continue
        if not fits(one): log(f"the upright scenes of {ep}: no room for the sheet {sh['id']} under the film's stop", "WARN", ep); break
        up["tried"][sh["id"]] = up["tried"].get(sh["id"], 0) + 1; keep(); cast = refs(lid, src, sh, (script.get("painted") or {}).get("sheets"))
        rec = PB.sheet_ready(ep, dict(sh, text=order(sh, [c for c, _f in cast]), refs=[("", f) for _c, f in cast]), src, buy=pay, pays=lambda need: fits(need), look=look)
        if rec.get("ready"): up["fields"].update({f["name"]: os.path.relpath(f["file"], src).replace(os.sep, "/") for f in rec["fields"] if f.get("ok")}); keep()
        else: log(f"the upright sheet {sh['id']} of {ep} is not usable: {rec.get('fault')}", "WARN", ep)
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
        Q["layers"][0]["flow"] = hashlib.sha256(json.dumps([s["n"], round(skip, 2), s["flow"]["goes"]], sort_keys=True).encode()).hexdigest()[:12]; Q["at"] = P["at"]
        if P.get("trim"): Q["trim"] = copy.deepcopy(P["trim"])
        ups[i] = Q; done.add(i)
    log(f"phone version {ep}: {len(done)} of its {len(ups)} views have an upright painting of their own", "INFO" if len(done) == len(views) else "WARN", ep)
    return ups, [x for x in lost if not (re.match(r"shot (\d+):", x) and int(re.match(r"shot (\d+):", x)[1]) - 1 in done)]
