"""THE VIEWERS' RULES ON A FILM'S SCENES, checked by code before a picture is bought, and one question more in the look at every painting. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. Three strangers and a judge saw our first whole film: the picture often did not show the deed the voice told, and the greatest moments were its most ordinary pictures. The script supervisor
# (whatifs/supervisor.py) reads every scene in order anyway; with his book he now gives the facts of the scenes where something is not as it must be (FACTS), and code goes through them (settle): is the deed that is told the deed that is painted; is
# nothing seen before the word that reveals it, and does the cut fall on that word; has each of the three greatest moments a near picture of its own; where the voice only explains, is what it tells of shown; and
# does hour, danger or a held thing never jump back without a word for it. Nothing here stops a film or asks anybody again: each fault is mended in the scene's own words, or left with a line in the log.
from __future__ import annotations
import copy, re

from whatifs.core import S, log, scrub

BACK_S = 30.0      # a painting comes back no sooner after it was last seen (2 Jan 2027: our minute showed one place four times in half a minute)
TELLS_S = 5.0      # the voice explains longer than this: what it tells of is shown
NEAR = re.compile(r"\b(close|near|knees|waist|chest|shoulders?|face|eyes?|hands?|portrait)\b", re.I)
CLOSE_VIEW = "from the knees up, close"      # what a greatest moment without a near picture is given (flowplan.SIZES)
HOURS = {"night": r"night(?:time)?|midnight|moonlight", "dawn": r"dawn|sunrise|daybreak|first light", "day": r"noon|midday|daylight|daytime|morning|afternoon", "dusk": r"dusk|sunset|evening|twilight|nightfall"}
LIGHTS = {"moonlight": {"night": "moonlight", "dawn": "first light", "day": "daylight", "dusk": "twilight"}}
LEAST_LEFT_S, KNOWN = 2.5, 3      # a scene that begins later, on its word, still lasts so long; whoever or whatever stood in more scenes than this before its word was never hidden

FACTS = """
Last, a program checks the scenes as they stand after your mends. It needs a few facts, and only of scenes where one of these is so. They go into that scene's entry in "mends"; a scene you did not mend gets a short entry for them.
Its "first" and "goes" still do not show what its words tell is done or happens, or a mark or thing they name on somebody: "deed": the two to eight words that name it, exactly as spoken; "thing": who or what it is done to or with, in the words of its "first" or its "goes".
Its words explain, remember or foretell while nothing happens, and its picture does not show what they tell of: "tells": the number of the scene in which that is seen, 0 if in none.
The hour, the danger or a thing in a hand is different in this one scene and as before in the next: give these three, for this scene, the one before and the one after. "hour": dawn, day, dusk or night. "danger": 0 none, 1 far or small, 2 near or large, 3 upon them. "holds": {name: the thing in the hand that matters}. Where spoken words give the reason for the change, "why": those words, exactly.
Before "mends" write three short lists. "greatest": the numbers of the story's three greatest moments. "turns": [{"n": 7, "on": the first word of what is said there that surprises, saves or betrays, exactly as spoken, "hides": the person, thing or result nobody may see before it, in the words of the pictures}], three at most. "deeds": the numbers of all scenes whose words tell something that is done or happens."""

MISREAD = {"child": "a child's face is right beside a grown-up's: the child is an arm's length away, its head as high as the grown-up's chest",
           "faces": "two faces nearly touch: a whole head's width of background lies between them",
           "body": "a face is right beside somebody's lap or back: all heads are far from the middle of other bodies",
           "mouth": "a face seems to have two mouths: each face has one single plain mouth",
           "hand": "a hand belongs to nobody: every hand is seen with its arm up to the shoulder",
           "cut": "the edge cuts through a head: every head is whole, with air above it"}
LOOK = (' Also answer "misread": one entry for each picture, in order, after one second\'s look at it as small as on a phone: "" when nobody would misread it, else one of these words: "child" (a child\'s face less than a '
        'head\'s width from a grown-up\'s face), "faces" (two other faces that nearly touch although it is not meant to show a touch), "body" (somebody\'s lap or bottom right beside a face), "mouth" (a second mouth, or a mark '
        'that looks like one), "hand" (a hand or an arm that belongs to nobody), "cut" (the edge cuts a head through the eyes).')
APART = " Between two faces lies at least a head's width of background, unless the field says they touch; a child's head stays an arm's length from every grown-up's face; the edge cuts no head."


def on(): return bool(S("SCENE_RULES_ON", bool))


def apart(sheets, flow):
    """A film whose scenes went through the rules says to its painter that heads stand apart; one begun before keeps the order its paintings were bought by."""
    for s in sheets:
        if (flow or {}).get("rules") and s.get("flow") != "cast": s["apart"] = True


def misread(answer, n):
    """[(which picture, which misreading)] of a look at n pictures; what is not one of the words asked for says nothing."""
    got = answer if isinstance(answer, list) and len(answer) == n else []
    return [(i, k) for i, x in enumerate(got) if isinstance(x, str) and (k := x.strip(" .\"'").lower()) in MISREAD]


# ------------------------------------------------------------------ the facts as they are answered
_bare = lambda w: re.sub(r"[^a-z0-9]", "", str(w or "").casefold())
_words = lambda t: [w for w in map(_bare, str(t or "").split()) if w]
_t = lambda x, most: " ".join(x.encode("ascii", "ignore").decode().split())[:most].strip(" .,;:!?\"'") if isinstance(x, str) else ""


def read(d):
    """The facts as they are kept on the paper: what is not written as asked is left out, never guessed."""
    out = {"facts": {}, "turns": [], "greatest": []}
    if not isinstance(d, dict): return out
    num = lambda x: int(x) if str(x).strip().isdigit() and not isinstance(x, bool) else None
    for k, f in [*(d["facts"].items() if isinstance(d.get("facts"), dict) else []), *((m.get("n"), m) for m in (d["mends"] if isinstance(d.get("mends"), list) else []) if isinstance(m, dict))]:      # since 1 Jan 2027 they stand in the entries of "mends", and only where something is not as it must be
        if num(k) is None or not isinstance(f, dict): continue
        x = {q: v for q, m in (("deed", 90), ("thing", 60), ("why", 60)) if (v := _t(f.get(q), m))}
        if f.get("seen") is True: x["seen"] = True
        if num(f.get("tells")) is not None: x["tells"] = num(f["tells"])
        if _t(f.get("hour"), 9).lower() in HOURS: x["hour"] = _t(f["hour"], 9).lower()
        if num(f.get("danger")) in (0, 1, 2, 3): x["danger"] = num(f["danger"])
        if held := {_t(w, 60): _t(v, 60) for w, v in (f.get("holds") if isinstance(f.get("holds"), dict) else {}).items() if _t(w, 60) and _t(v, 60)}: x["holds"] = held
        if x or "facts" in d: out["facts"][str(num(k))] = {**out["facts"].get(str(num(k)), {}), **x}
    for t in d.get("turns") if isinstance(d.get("turns"), list) else []:
        if isinstance(t, dict) and num(t.get("n")) is not None and _t(t.get("on"), 40) and _t(t.get("hides"), 80): out["turns"].append({"n": num(t["n"]), "on": _t(t["on"], 40), "hides": _t(t["hides"], 80)})
    out["turns"] = out["turns"][:3]; out["greatest"] = list(dict.fromkeys(n for x in (d.get("greatest") if isinstance(d.get("greatest"), list) else []) if (n := num(x)) is not None))[:3]
    if told := sorted({n for x in (d.get("deeds") if isinstance(d.get("deeds"), list) else []) if (n := num(x)) is not None}): out["told"] = told
    return out


# ------------------------------------------------------------------ one scene and its words
def _at(words, spoken):
    """The film second at which these words, one after the other, begin; None = they are not said here."""
    want, have = _words(words), [(_bare(w), t) for w, t in spoken if _bare(w)]
    return next((have[k][1] for k in range(len(have) - len(want) + 1) if [w for w, _t0 in have[k:k + len(want)]] == want), None) if want else None


_SMALL = frozenset("a an the of in on at to with and or his her its their my your our this that is are was were by from into over under who".split())
def _names(what, text):
    """Does the text name this? Each word of it that says something stands in the text, as it is or in another number."""
    want = [w for w in _words(what) if w not in _SMALL]; have = _words(text); root = lambda w: w[:-1] if len(w) > 3 and w.endswith("s") else w
    return bool(want) and all(any(root(h) == root(w) for h in have) for w in want)


def _shown(s): return " ".join([s["first"], *(g["does"] for g in s["goes"])])
def _who(what, s, people): return [x["name"] for x in people if x["name"] in s["who"] and (_bare(what) in (_bare(x["name"]), _bare(x["called"])) or _names(what, x["called"]))]
def _called(text, people):
    """Names of people become the words that point them out: a painter and a machine know no name."""
    for x in people: text = re.sub(r"(?<![-\w])" + re.escape(x["name"]) + r"(?![-\w])", lambda _m, c=x["called"]: c, text)
    return text


# ------------------------------------------------------------------ the rules
def settle(made, got, rows, clock):
    """(the scenes as the rules want them, [(scene, what was found and done)]). got = read(...) of the supervisor's facts; without them the greatest moments of the paper alone are looked after."""
    from whatifs import flowplan as FP
    made = copy.deepcopy(made); S_, people, notes = made["scenes"], made["people"], []; got = got or read(None); facts = got["facts"]; at = {s["n"]: k for k, s in enumerate(S_)}
    say = lambda s, text: notes.append((s["n"], text)); f = lambda s: facts.get(str(s["n"])) or {}; same = lambda a, b: FP.as_first(a["place"]).casefold() == FP.as_first(b["place"]).casefold()
    great = _greatest(S_, rows, got["greatest"])
    _turns(S_, people, got["turns"], rows, clock, at, say)
    run, seen = [], {s["n"]: s["t1"] for s in S_}      # the voice explains over several scenes in a row; when each painting was last seen
    for s in [*S_, None]:
        if s is not None and "tells" in f(s) and s["n"] not in great: run.append(s); continue
        if sum(x["secs"] for x in run) > TELLS_S: _tells(run, S_, f, at, great, say, seen)
        run = []
    for s in S_:
        x = f(s); deed = x.get("deed", ""); spoken = FP.said(s, rows, clock)
        if s["n"] in (got.get("told") or ()) and not s.get("like"): s["own"] = True      # it tells a deed, and its picture shows it: nothing to mend, and it keeps its painting
        if s.get("like") or not deed or _at(deed, spoken) is None: continue      # a deed that is not said here was not told here
        s["own"] = True      # it is told: it has a painting of its own, whoever else must do without
        thing = x.get("thing", "")
        if x.get("seen") and (not thing or _names(thing, _shown(s))): continue
        told = _called(deed, people); s["first"] = f"This picture tells exactly this: {told}" + (f"; {_called(thing, people)} is large and clear in it. " if thing else ". ") + s["first"]      # in front: a long order is shortened from its end
        if not x.get("seen"): s["goes"][-1]["does"] += f" It is seen that this happens: {told}."
        say(s, f"its picture did not show its deed ({told[:60]}): it is asked for")
    for n in great: S_[at[n]]["own"] = "great"
    _near(S_, great, at, same, say); _state(S_, people, f, same, rows, clock, say)
    for s in S_:
        for g in s["goes"]: g["at"] = max(0.0, round(g["at"], 2))
    made["scenes"] = FP.dress(S_, people)
    return made, sorted(notes, key=lambda x: x[0])


def checked(p, made, facts, rows, clock):
    """settle() in a film's own road: each mend is a line of the log (its words, which are the story's, in the private one alone). A fault of ours here leaves the scenes as they were told."""
    if not on(): return made
    try: out, notes = settle(made, facts, rows, clock)
    except Exception as e: log(f"comic film {p['id']}: the viewers' rules were not looked after ({type(e).__name__}: {scrub(e)[:120]}): its scenes stand as they were told", "WARN", p["id"]); return {**made, "rules": True}
    for n, text in notes: log(f"comic film {p['id']}: scene {n}: {text}", "INFO", p["id"], public=f"comic film {p['id']}: scene {n} is told by one of the viewers' rules")
    log(f"comic film {p['id']}: {len({n for n, _t in notes})} of its {len(out['scenes'])} scenes were mended by the viewers' rules", "INFO", p["id"]); return {**out, "rules": True}


def _greatest(S_, rows, told):
    """The numbers of the three greatest moments: where the paper has its climax, then its strikes, then what the reader of all scenes names."""
    has = lambda s, k: any(rows[i - 1].get(k) for i in s["lines"] if 0 < i <= len(rows) and isinstance(rows[i - 1], dict))
    return list(dict.fromkeys([s["n"] for k in ("climax", "strike") for s in S_ if has(s, k)][:3] + [n for n in told if any(s["n"] == n for s in S_)]))[:3]


def _near(S_, great, at, same, say):
    """Each of the greatest moments has a near picture of its own: its scene, or the one beside it in the same place. None has: the one in which somebody is seen comes near."""
    opens = {s["n"] for k, s in enumerate(S_) if not any(same(s, q) for q in S_[:k])}      # a place's first picture stays wide where another can come near
    for n in great:
        k = at[n]; by = [S_[j] for j in (k, k + 1, k - 1) if 0 <= j < len(S_) and (j == k or same(S_[j], S_[k])) and not S_[j].get("like")]
        if hit := next((s for s in by if NEAR.search(s["view"])), None): hit["own"] = hit.get("own") or True; continue
        s = next((q for q in by[1:] + by[:1] if q["who"] and q["n"] not in great and q["n"] not in opens), None) or by[0]      # the great picture may stay wide: its size is the news, and the one beside it shows whom it happens to
        side = next((x.strip() for x in s["view"].split(",")[1:] if x.strip()), ""); s["view"] = CLOSE_VIEW + (f", {side}" if side else ""); s["own"] = s.get("own") or True; say(s, f"a near picture for the great moment of scene {n}")


def _tells(run, S_, f, at, great, say, seen):
    """The voice explains: what it tells of is shown, by the picture in which it happened where there is one, seen nearer, where that is long enough ago (BACK_S). Every other line of it keeps a painting of its own: while a place or a plan is laid out, each line has its picture."""
    used = {s["n"] for s in run} | {run[0]["n"] - 1} if run else set()      # the picture right before them has just been seen
    for s in run:
        n = f(s)["tells"]; k = at.get(n)
        if f(s).get("seen") or k is None or n >= s["n"] or n in used or S_[k].get("like") or n in great or s["t0"] - seen[n] < BACK_S: s["own"] = s.get("own") or True; continue      # a great moment's picture is not worn out
        src = S_[k]; scale = s["secs"] / max(.1, src["secs"]); used.add(n); seen[n] = s["t1"]
        for q in ("place", "view", "first", "who"): s[q] = copy.deepcopy(src[q])
        for q in ("also", "power", "close", "worn", "wears", "now", "book", "acts", "empty"):
            s.pop(q, None)
            if q in src and q not in ("wears", "acts", "empty"): s[q] = copy.deepcopy(src[q])
        s["goes"] = [{**{q: v for q, v in g.items() if q != "lands"}, "at": round(g["at"] * scale, 2)} for g in src["goes"]]; s["hits"] = []; s["like"] = n; say(s, f"the voice explains: the picture of scene {n}, where it happened, is seen again")


def _turns(S_, people, turns, rows, clock, at, say):
    """No picture shows who, what or which end a line reveals before its first word, and the cut falls on that word."""
    from whatifs import flowplan as FP
    for t in turns:
        k = at.get(t["n"])
        if not k: continue
        s = S_[k]; hides = t["hides"]; word = FP._second(t["on"], FP.said(s, rows, clock), 0, s); has = lambda q: bool(_who(hides, q, people)) or _names(hides, _shown(q))
        if word is None: continue
        early = [q for q in S_[:k] if has(q) and (q["t0"] >= FP.OPEN_S or s["t0"] < 2 * FP.OPEN_S)]      # what opens the film may promise its greatest picture
        if len(early) > KNOWN: continue      # seen again and again: it was never hidden
        for q in early:
            who = _who(hides, q, people); first = _without(q["first"], hides, who, people); goes = [g for g in ({**g, "does": _without(g["does"], hides, who, people)} for g in q["goes"]) if g["does"]]
            if not first or not goes: say(q, f"it shows {hides[:40]} before the word that reveals it, and cannot be told without it"); continue
            goes[0]["at"] = 0.0; q["first"], q["goes"], q["who"] = first, goes, [w for w in q["who"] if w not in who]
            if q.get("wears"): q["wears"] = {w: c for w, c in q["wears"].items() if w in q["who"]}
            say(q, f"it showed {hides[:40]} before the word that reveals it: taken out")
        was = S_[k - 1]; most = max(FP.LONG_MOST, FP.lengths()[2]) if was.get("long") else FP.lengths()[3]
        if word < .15 or not (_who(hides, s, people) or _names(hides, s["first"])): continue      # the scene begins on the word, or shows it only in what happens
        if s["secs"] - word < LEAST_LEFT_S or was["secs"] + word > most + 1e-6: say(s, f"the cut cannot fall on the word that reveals {hides[:40]}: its scenes would be too short or too long"); continue
        _later(was, s, word); say(s, f"it begins on the word that reveals {hides[:40]}")


def _without(text, hides, who, people):
    """The text without the sentences that name it."""
    forms = [x["called"] for x in people if x["name"] in who] + list(who)
    return " ".join(q for q in re.split(r"(?<=[.!?;])\s+", text) if not _names(hides, q) and not any(_names(c, q) for c in forms)).strip()


def _later(was, s, by):
    """The cut between two scenes falls so many seconds later: the scene before goes on, its steps and sounds stay on their seconds."""
    s["t0"] = was["t1"] = round(s["t0"] + by, 3); was["secs"], s["secs"] = round(was["t1"] - was["t0"], 3), round(s["t1"] - s["t0"], 3)
    was["lines"] = sorted({*was["lines"], s["lines"][0]})
    for g in s["goes"]: g.update({q: round(max(0.0, g[q] - by), 2) for q in ("at", "lands") if g.get(q) is not None})
    gone = [h for h in s["hits"] if h["t"] < s["t0"]]; s["hits"] = [h for h in s["hits"] if h["t"] >= s["t0"]]; was["hits"] = sorted(was["hits"] + gone, key=lambda h: h["t"])


def _state(S_, people, f, same, rows, clock, say):
    """In one place the hour, the size of the danger and what is held never jump back and forth without a spoken reason: the odd scene is told as the ones round it."""
    from whatifs import flowplan as FP
    by = {x["name"]: x for x in people}
    for a, s, z in zip(S_, S_[1:], S_[2:]):
        if s.get("like") or a.get("like") or z.get("like") or not (same(a, s) and same(s, z)): continue
        x, y, w = f(a), f(s), f(z)
        if y.get("why") and _at(y["why"], FP.said(s, rows, clock)) is not None: continue
        if x.get("hour") and x["hour"] == w.get("hour") and y.get("hour") not in (None, x["hour"]):
            for q in ("place", "first"): s[q] = _hour(s[q], y["hour"], x["hour"])
            if s.get("now"): s["now"] = _hour(s["now"], y["hour"], x["hour"])
            s["first"] = f"The hour and its light are those of the scene before: {x['hour']}. " + s["first"]; y["hour"] = x["hour"]; say(s, f"the hour jumped back: it is {x['hour']} again")
        if None not in (x.get("danger"), y.get("danger"), w.get("danger")) and y["danger"] < x["danger"] <= w["danger"]:
            s["first"] = "The danger is as large and as near as in the scene before. " + s["first"]; y["danger"] = x["danger"]; say(s, "the danger shrank for one scene: it is as near as before")
        for name, what in (x.get("holds") or {}).items():
            if name in by and name in s["who"] and _bare((w.get("holds") or {}).get(name)) == _bare(what) and name not in (y.get("holds") or {}):
                s["first"] = f"{by[name]['called'][:1].upper()}{by[name]['called'][1:]} still holds {what}. " + s["first"]; y.setdefault("holds", {})[name] = what; say(s, f"{what[:40]} was gone from a hand for one scene: it is held")


def _hour(text, was, now):
    """The words of one hour become those of another."""
    def one(m):
        return next((v[now] for k, v in LIGHTS.items() if k == m[0].lower()), now)
    return re.sub(rf"\b(?:{HOURS[was]})\b", one, text, flags=re.I)
