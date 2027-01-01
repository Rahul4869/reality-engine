"""THE LOOK BEFORE THE MOVEMENT (cell LOOK_FIRST_ON): what is really in a finished painting is read off first, and the machine's order is written from that. See docs/CURRENT/SYSTEM.md."""
# 31 Dec 2026. Of the first film's moving scenes 94 of 116 were refused: people came in, vanished, changed clothes. Their orders were written before the paintings existed. By hand 10 of 14 came good on the
# same machine, ordered by who had looked: who is there, what each one wears and where, one deed, the others still. One cheap question over numbered sheets does that here, LOT scenes a question, inside
# the film's stop. A painting that shows other people than its scene is told as wrong and not moved. Whatever fails here leaves the scene its order of before: nothing waits and nothing dies for this look.
# The order is written as the model's maker publishes it (NVIDIA cosmos-framework, prompting_templates/external_api/posttrained_i2v_prompt.txt, read 31 Dec 2026): what is there first, five to eight
# flowing sentences, the cause before what it does, he or she for one person, no seconds, nothing about what must not be there.
from __future__ import annotations
import hashlib, json, os, re

from whatifs.core import S, log, scrub

CELL = "LOOK_FIRST_ON"
LOT = 24                      # scenes a question: the answer of so many fits the room of a look (models.ask_vision, 4,000 tokens)
PER_SHEET, TILE = 6, (640, 360)
FILE = "fields/looked.json"   # what was seen, beside the clips in the film's archive: the same painting is not looked at, and not paid, twice
NEAR_MOST, SENTENCES_MOST = 3, 8
DOUBT = 0.4                   # more than so many of a film's paintings called wrong (of at least DOUBT_LEAST): then the look is not believed, never the film
DOUBT_LEAST = 5

SYSTEM = "You are the animation director of a hand-drawn film. You look at each finished painting and write down who is really in it and the one thing that happens next. Answer with JSON only."
ASK = """Each numbered picture is a finished painting: the start of one shot of up to five seconds. PEOPLE says who is in this film. SCENES says for each number who should be in the painting and what was planned.
For each number write down, from the painting alone:
"light": the place and its light, at most twelve words.
"people": one entry for each person or animal that can be told apart, from left to right, at most six. "who": the name from PEOPLE this is, by body, hair, face and clothes; "told" for one without a name of whom the plan speaks; "stranger" for anybody else. "looks": body first, then the hair or the bald head or the hat, then the clothes that can be seen, with their colours, as in "broad man with a short grey beard, in a closed dark green coat"; a grown-up is a man or a woman, a child is a boy or a girl. "at": the place in the picture and the pose, as in "on the right, kneeling at the well". "near": false for one who is small and far off.
"crowd": the small people far behind and where they are, or "".
"missing": the names of those who should be there and of whom nothing at all can be seen.
"acts": which entry of your list acts, counted from 1; 0 when the plan's strongest deed is a thing's (a door, the sea) and the people only stand.
"deed": the one thing this one does next, beginning with the verb and going on from the painted pose, as in "swings the left arm back and throws the rope over the wall". Of what was planned take the strongest thing this one can do from this pose within five seconds; first the cause, then what it does to a thing or a person that is in the painting. One movement of the whole body, with weight, clear from far. It uses only bodies, things and lights that are painted; whoever falls or sinks is still seen at its end; nobody speaks and no clothes change hands: where the plan wants that, take the grip or the pull just before it. Left and right are the person's own. With "acts" 0 a whole sentence of that thing, as in "the iron door bends outward and its hinges tear open".
Speak only of what is in the painting. Say what is there, not what is not. One person is he, she or it. No seconds, no camera, and no names in "looks", "at" and "deed".
Answer: {"rows": [{"n": 1, "light": "...", "people": [{"who": "...", "looks": "...", "at": "...", "near": true}], "crowd": "", "missing": [], "acts": 1, "deed": "..."}]}, one entry for every number."""


def on():
    try: return bool(S("LOOK_FIRST_ON", bool))      # named here by its word: the plan guard looks for a caller
    except Exception: return False


def most_inr(n):
    """The most the look at so many paintings can cost: every question at its whole room, on its first road."""
    from whatifs import viewer as VW
    return sum(VW.look_inr(-(-min(LOT, n - a) // PER_SHEET), len(SYSTEM) + len(ASK) + 2500 + 700 * min(LOT, n - a)) for a in range(0, max(0, n), LOT))


# ------------------------------------------------------------------ the question
def _cut(t, most):
    t = " ".join(str(t or "").split()); return t if len(t) <= most else t[:most].rsplit(" ", 1)[0]


def told(n, row):
    """What the looker hears of one scene: who should be in it, what they wear by now, what was painted and what was planned."""
    from whatifs import flowplan as FP
    f = row["shot"]["flow"]; worn = f.get("worn") or {}
    return json.dumps({"n": n, "who": [x["name"] for x in f.get("who") or []] + list(f.get("also") or []), **({"wears": {k: _cut(v, 120) for k, v in worn.items()}} if worn else {}), "painted": _cut(f.get("first"), 320),
                       "plan": [_cut(g["does"], 200) for g in FP.steps(row["shot"], row["skip"], row["secs"])]})


def question(rows, people, how=""):
    return (ASK + (f"\nBodies in this film move {how}." if how else "") + "\n\nPEOPLE\n" + "\n".join(f"{x['name']}: {_cut(x.get('called'), 90)}; {_cut(x.get('look'), 90)}; wears at first {_cut(x.get('clothes'), 120)}" for x in people)
            + "\n\nSCENES\n" + "\n".join(told(k + 1, r) for k, r in enumerate(rows)))


def _sign(row):
    """The painting and its telling as one mark: painted or told anew, it is looked at anew."""
    with open(row["pic"], "rb") as f: return hashlib.sha256(f.read() + told(0, row).encode()).hexdigest()[:16]


def _known(wd):
    try:
        with open(os.path.join(wd, FILE), encoding="utf-8") as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}


# ------------------------------------------------------------------ the answer
_NAMES_OUT = re.compile(r"\b(?:At second \w+|For the (?:first|last) \w+ seconds?|At once|Then):?\s+", re.I)


def _say(t, most, names=()):
    """A piece of the answer as it may stand in an order: plain letters, one part, no name, nothing of what is not there."""
    from whatifs import flowplan as FP, paintalive as PA
    t = re.split(r"(?<=[.!?])\s+", PA.plain([_NAMES_OUT.sub("", str(t or ""))]))[0].strip(" .,;"); t = re.split(r";|,? (?:and )?then ", t)[0]
    t = ", ".join(c for c in t.split(", ") if not FP._UNSEEN.search(c))
    if any(re.search(rf"(?<![-\w]){re.escape(n)}(?![-\w])", t) for n in names): return ""
    return _cut(re.sub(r"\btheir\b", "the", t), most).strip(" .,;")


def parse(got, rows, people):
    """{the scene's key: what was seen}: only answers from which an order can be written; every other scene keeps its order of before."""
    names = [x["name"] for x in people]; out = {}
    for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
        try:
            n = int(r["n"]); row = rows[n - 1] if n > 0 else None; seen = []; acts = int(1 if r.get("acts") is None else r["acts"]) - 1; actor = None
            for k, x in enumerate(r.get("people") or []):
                looks = re.sub(r"^(?:an?|the) ", "", _say(x.get("looks"), 170, names), flags=re.I)
                if len(looks.split()) < 2: raise ValueError("somebody without a look")
                if k == acts: actor = len(seen)
                seen.append({"who": str(x.get("who") or "").strip(), "looks": looks[0].lower() + looks[1:], "at": _say(x.get("at"), 90, names), "near": x.get("near") is not False})
            deed = str(r.get("deed") or "")
            for x in seen:      # a name that slipped in stands for how its owner looks
                if x["who"] in names: deed = re.sub(rf"(?:\bthe )?(?<![-\w]){re.escape(x['who'])}(?![-\w])", lambda _m, h=_head(x["looks"]): "the " + h, deed)
            deed = _say(deed, 240, names)
            if actor is not None: deed = re.sub(rf"^(?:the {re.escape(_head(seen[actor]['looks']))}|he|she|it) ", "", deed, flags=re.I)      # who does it is said by the order itself
            if row and (len(deed.split()) < 3 or seen and actor is None and acts >= 0): raise ValueError("nobody acts")
        except (TypeError, ValueError, KeyError, IndexError, AttributeError): continue
        if row: out[row["key"]] = {"light": _say(r.get("light"), 110, names), "people": seen, "crowd": _say(r.get("crowd"), 90, names), "missing": [str(m) for m in r.get("missing") or [] if isinstance(m, str)], "acts": actor, "deed": deed[:1].lower() + deed[1:]}
    return out


def wrong(seen, shot):
    """Why this painting is not its scene's ("" = it is): somebody who should stand in it is not there, or somebody stands there who does not belong. On a borrowed painting nobody is wrong, and who only comes in by a deed is not missed."""
    from whatifs import flowplan as FP
    f = shot["flow"]
    if f.get("lent"): return ""
    who, first = f.get("who") or [], str(f.get("first") or ""); text = first + " " + " ".join(str(g.get("does")) for g in f.get("goes") or []); there = [x["who"] for x in seen["people"]]
    for x in who:
        if (not first or FP._mentioned(x, first)) and x["name"] not in there and x["name"] in seen["missing"]: return f"{FP.plainly(x['called'])} is missing"
    for x in seen["people"]:
        if not x["near"]: continue
        if x["who"] == "stranger": return f"somebody who is not in the story stands in it: {x['looks']}"
        if x["who"] not in ("told", "") and x["who"] not in [w["name"] for w in who] + list(f.get("also") or []) and not re.search(rf"(?<![-\w]){re.escape(x['who'])}(?![-\w])", text): return f"somebody who is not in this scene stands in it: {x['looks']}"
        if x["who"] in [w["name"] for w in who] and there.count(x["who"]) > 1 and not FP.COPIED.search(text): return f"somebody is in it twice: {x['looks']}"
    return ""


# ------------------------------------------------------------------ the order
def _head(looks): return re.split(r",|\s(?:in|with|wearing)\s", looks, maxsplit=1)[0]


def _body(looks):
    """A look without the words that bring in what is not painted: a trade its uniform, a bull neck its horns (flowplan.shown)."""
    from whatifs import flowplan as FP
    t = FP.BEAST.sub("", looks); h = _head(t); return FP.TRADE.sub("woman" if re.search(r"\b(?:she|her|woman)\b", t, re.I) else "man", h) + t[len(h):]


LEAST = "leans slowly into it, breathes and turns the eyes to it"      # the least that still lives: what a scene is told after its deed and its first movement were refused
def least(shot):
    """The same for a scene whose painting nobody has looked at (flowplan.other_way's telling of it)."""
    f = shot["flow"]; who, goes = f.get("who") or [], f.get("goes") or []
    if not who or not goes: return shot
    return dict(shot, flow=dict(f, goes=[dict(goes[0], does=re.sub(r"^[^.!?]*[.!?]", lambda _m: f"{who[0]['name']} {LEAST}.", str(goes[0].get("does") or "."), count=1))]))


EYES = "solid black oval eyes that stay solid black"      # as the painter is told to draw our people (flowplan.LOOK): where they are hidden in the painting the model gave a man white eyeballs (1 Jan 2027)


def sign():
    """The mark of how the orders are written now: this file and its switch. Another mark opens again what was refused, and lifts the brake (paintalive)."""
    with open(__file__, "rb") as f: return hashlib.sha256(f.read().replace(b"\r\n", b"\n") + str(on()).encode()).hexdigest()[:10]


def words(seen, shot, why="", little=False):
    """The order for the machine, from what was seen: the painting first, each one with looks and place, who stands still, then the one deed. why = what a first try was refused for: the deed is then its
    first movement alone, and of what failed only what is seen is said; little = that was refused too: the one who acts only leans into it."""
    from whatifs import paintalive as PA
    all_ = [dict(x, looks=_body(x["looks"])) for x in seen["people"]]; one = all_[seen["acts"]] if all_ and seen["acts"] is not None else None; rest = [x for x in all_ if x is not one]
    near = sorted((x for x in rest if x["near"]), key=lambda x: x["who"] in ("told", "stranger", "")); far = [x for x in rest if not x["near"]]
    a = lambda t: ("an " if t[:1] in "aeiou" else "a ") + t; at = lambda x: ("," if "," in x["looks"] else "") + f" is {x['at'] or 'there'}"
    label = lambda x: "the " + (_head(x["looks"]) if sum(_head(y["looks"]) == _head(x["looks"]) for y in all_) == 1 else x["looks"]); up = lambda t: t[:1].upper() + t[1:]
    deed = seen["deed"]
    if why: deed = LEAST if little and one else re.split(r",| and (?=\w+s\b)", deed)[0]
    air = "" if PA.WET.search(" ".join([seen["light"], deed, *(x["looks"] + " " + x["at"] for x in all_)])) else ", in clear air"
    out = [f"A hand-drawn comic painting with bold ink outlines and rich painted colours is alive as full feature animation: {seen['light'] or 'one place'}{air}."]
    if one: out.append(f"{up(a(one['looks']))}{at(one)}.")
    out += [f"{up(a(x['looks']))}{at(x)}, and stands still there, breathing." for x in near[:NEAR_MOST - bool(one)]]
    back = [f"{a(x['looks'])}{' ' + x['at'] if x['at'] else ''}" for x in near[NEAR_MOST - bool(one):]] + [f"{a(x['looks'])}, small and far off{', ' + x['at'] if x['at'] else ''}" for x in far] + ([f"{seen['crowd']}, small and far behind"] if seen["crowd"] else [])
    if back: out.append(up("; ".join(back)) + ": all of them stand still.")
    out.append(f"{up(label(one))} {deed}." if one else up(deed) + ".")
    look = shot["flow"].get("power_look") if shot["flow"].get("power") == "great" else None
    if look and not (why and PA.THING.search(why)): out.append(f"The {PA.plain([look['colour']]).rstrip('.')} light painted there flares up with it.")
    bald = [bool(re.search(r"\b(?:bald|shaved)\b", x["looks"])) for x in all_ if re.search(r"\b(?:wo)?man\b|\b(?:boy|girl|child)\b", x["looks"])]
    worn = "clothes" if any(re.search(r"\bopen\b", x["looks"], re.I) for x in all_) else "closed clothes"
    same = "the same shape" if not bald else f"the same face with {EYES}, {'bald head' if all(bald) else 'hair or bald head' if any(bald) else 'hair'} and {worn}"
    out.append(f"{'Each one keeps' if len(all_) > 1 else 'All that is drawn keeps'} {same}, ink lines, colours and light from start to end, and the camera stands still in one single shot.")
    if why: out[-1:-1] = PA.seen_of(why, len(all_))[:max(0, SENTENCES_MOST - len(out))]
    return " ".join(out)


_FLAT = ((_NAMES_OUT, ""), (re.compile(r"\s*\b(?:Nobody|No cut)\b[^.]*\."), ""), (re.compile(r"\bEverybody\b"), "Each one"), (re.compile(r"\beverybody\b"), "each one"), (re.compile(r"\bnever changes\b"), "stays the same"))
def flat(order):
    """An order that was not written from a look, without the phrases the model's maker warns of: the seconds, everybody, and what must not come in (a thing named is drawn)."""
    for rx, t in _FLAT: order = rx.sub(t, order)
    return order


# ------------------------------------------------------------------ the look itself
def look(p, rows, people, wd, fits, ask=None, how="", up=False):
    """{key: what is really in that painting} for every scene that could be read. rows = [{"key", "pic", "shot", "skip", "secs"}]. fits = may so many rupees more be spent inside the film's stop? Never raises."""
    from whatifs import paintalive as PA, tellkind as TK
    out, todo, marks, known = {}, [], {}, _known(wd)
    try:
        for r in rows:
            marks[r["key"]] = _sign(r); k = known.get(r["key"])
            if isinstance(k, dict) and k.get("sign") == marks[r["key"]]: out[r["key"]] = k["seen"]
            else: todo.append(r)
        if todo and not fits(most_inr(len(todo))):
            log(f"the look at {len(todo)} paintings of {p['id']} before they move has no room under the film's stop: their orders stand as they were written", "WARN", p["id"]); return out
    except Exception as e:
        log(f"the paintings of {p['id']} were not looked at before they move ({type(e).__name__}): their orders stand as they were written", "WARN", p["id"]); return out
    for a in range(0, len(todo), LOT):
        lot = todo[a:a + LOT]
        try:
            from whatifs import comicfilm as CF
            kept = f"{p['id']}|paint|" + hashlib.sha256(json.dumps([(r["key"], marks[r["key"]]) for r in lot]).encode()).hexdigest()[:24]; answer = CF.look_kept(kept)      # the same paintings are looked at once, whatever job asks
            if not answer: answer = (ask or PA._ask_one)(TK.at_head(SYSTEM, craft="movement"), question(lot, people, how), PA.pages([r["pic"] for r in lot], TILE[::-1] if up else TILE, PER_SHEET), p["id"]); CF.keep_look(kept, answer)
            got = parse(answer, lot, people)
            for key, seen in got.items(): known[key] = {"sign": marks[key], "seen": seen}
            out.update(got)
            if len(got) < len(lot): log(f"{len(lot) - len(got)} of {len(lot)} paintings of {p['id']} could not be read before they move: their orders stand as they were written", "WARN", p["id"])
        except Exception as e: log(f"the look at {len(lot)} paintings of {p['id']} before they move brought nothing ({type(e).__name__}: {scrub(e)[:80]}): their orders stand as they were written", "WARN", p["id"])
    if todo and out:
        try:
            with open(os.path.join(wd, FILE), "w", encoding="utf-8", newline="\n") as f: json.dump(known, f)
        except OSError: pass
        if not up:
            try:
                from whatifs import decided as DEC
                DEC.mark(CELL, p["id"])
            except Exception as e: log(f"the mark of the look before the movement was not kept ({type(e).__name__})", "WARN", p["id"])
    return out


def judged(p, rows, seen, old=()):
    """{key: why} of the paintings that are not their scene's, each said once. Too many at once = the look is not believed. old = those called wrong at an earlier visit: what stands then is mostly they, and proves nothing against the look."""
    bad = {r["key"]: w for r in rows if r["key"] in seen and (w := wrong(seen[r["key"]], r["shot"]))}; new = set(seen) - set(old)
    if len(new) >= DOUBT_LEAST and len(new & set(bad)) > DOUBT * len(new):
        log(f"{len(bad)} of {len(seen)} paintings of {p['id']} were called wrong: so many are not believed, each is moved by what is seen in it", "WARN", p["id"]); return {}
    for r in rows:
        if r["key"] in bad: log(f"the painting of scene {r['shot'].get('n')} of {p['id']} is wrong and is not moved: {scrub(bad[r['key']])[:140]}", "WARN", p["id"], public=f"the painting of scene {r['shot'].get('n')} of {p['id']} is wrong and is not moved")
    return bad


def told_wrong(bad):
    n = len(bad); return f"{n} painting{'s show' if n > 1 else ' shows'} other people than {'their scenes' if n > 1 else 'its scene'}"


def first(p, jobs, keep, own, painted, wd, fits, owed, ask, kind, up=False, instead=False, was=()):
    """Before anything of an order is bought or moved (paintalive.order): (the jobs that go on, {a view's name: why its painting is not its scene's}). A job whose painting was read has what was seen under
    "seen" and its order written from that; every other one keeps its own. instead = nearer pictures of standing views: they are cut from the painting, so nobody is missed in them. A Short's own paintings (up), and a long film's that no neighbour can tell (p["wrong_moved"]), are moved by what is seen in them: nobody paints them anew. was = the names of the views called wrong at an earlier visit."""
    from whatifs import comicfilm as CF, packaging as PKG, paintalive as PA, tellkind as TK
    rows = [{"key": j["key"], "pic": j["first"], "shot": painted["shots"][i], "skip": float((x.get("trim") or {}).get("skip") or 0), "secs": float(x.get("secs") or 0)}
            for j in jobs if j.get("flow") and j["key"] not in own for i, _j, x in [keep[j["key"]][3]]]
    stop = fits if up else lambda inr: CF._fits(p, inr, "pictures")      # the film's own stop, before any scene is bought: without this look a bought scene may start from the wrong painting too
    if not rows or not stop: return jobs, {}      # a Short whose film's stop nobody can ask about is not looked at
    folk = (painted.get("flow") or {}).get("people") if isinstance(painted.get("flow"), dict) else None
    people = list({x["name"]: x for x in [*(folk or []), *(x for r in rows for x in r["shot"]["flow"].get("who") or [])]}.values())
    seen = look(p, rows, people, wd, lambda inr: stop(owed + inr), ask, TK.MOVES[kind][1] if kind in TK.MOVES else "with full weight", up)
    bad = {} if instead or up or p.get("wrong_moved") else judged(p, rows, seen, {k for k in seen if keep[k][1] in was}); by = {r["key"]: r["shot"] for r in rows}
    for j in jobs:
        if j["key"] in seen and not PKG.ad_risk(t := words(seen[j["key"]], by[j["key"]])): j["seen"], j["words"] = seen[j["key"]], t
    if seen: log(f"{len(seen)} of {len(rows)} paintings of {p['id']} were looked at before they move: {len(bad)} are not their scene's", "INFO", p["id"])
    return [j for j in jobs if j["key"] not in bad], {keep[k][1]: why for k, why in bad.items()}
