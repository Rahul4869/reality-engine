"""THE LOOK BEFORE THE MOVEMENT (cell LOOK_FIRST_ON): what is really in a finished painting is read off first, and the machine's order is written from that. See docs/CURRENT/SYSTEM.md."""
# 31 Dec 2026. Of the first film's moving scenes 94 of 116 were refused: people came in, vanished, changed clothes. Their orders were written before the paintings existed. By hand 10 of 14 came good on the
# same machine, ordered by who had looked: who is there, what each one wears and where, one deed, the others still. One cheap question over numbered sheets does that here, LOT scenes a question, inside
# the film's stop. A painting that shows other people than its scene is told as wrong and not moved. Whatever fails here leaves the scene its order of before: nothing waits and nothing dies for this look.
# The order is written as the model's maker publishes it (NVIDIA cosmos-framework, prompting_templates/external_api/posttrained_i2v_prompt.txt, read 31 Dec 2026): what is there first, five to eight
# flowing sentences, the cause before what it does, he or she for one person, no seconds, nothing about what must not be there.
# 1 Jan 2027, from 21 real takes: what an order names stays and what it leaves out vanishes (a vest, a ring of light), so everything worn, held, burning or glowing is read off and named. A hidden limb told to
# move grew a second one, so the part that moves is named as it is seen. A word that is a drawn sign (shaking) was drawn. Iron told to bend did not. Who sat and was told to bounce stood up. A crown named without its wearer came down on the man in front: each thing is named with who has it, and the one in front is told bare.
from __future__ import annotations
import hashlib, json, os, re

from whatifs.core import S, log, scrub

CELL = "LOOK_FIRST_ON"
LOT = 12                      # scenes a question: the answer of so many fits the room of a look with a third to spare (models.ask_vision, 4,000 tokens; an entry is about 220 since it names what is worn and held: 24 would be cut off)
PER_SHEET, TILE = 6, (640, 360)
FILE = "fields/looked.json"   # what was seen, beside the clips in the film's archive: the same painting is not looked at, and not paid, twice
NEAR_MOST, SENTENCES_MOST, HAS_MOST, THINGS_MOST = 3, 8, 3, 5
DOUBT = 0.4                   # more than so many of a film's paintings called wrong (of at least DOUBT_LEAST): then the look is not believed, never the film
DOUBT_LEAST = 5

SYSTEM = "You are the animation director of a hand-drawn film. You look at each finished painting and write down who is really in it and the one thing that happens next. Answer with JSON only."
ASK = """Each numbered picture is a finished painting: the start of one shot of up to five seconds. PEOPLE says who is in this film. SCENES says for each number who should be in the painting and what was planned.
For each number write down, from the painting alone:
"light": the place and its light, at most twelve words.
"people": one entry for each person or animal that can be told apart, from left to right, at most six. "who": the name from PEOPLE this is, by body, hair, face and clothes; "told" for one without a name of whom the plan speaks; "stranger" for anybody else. "looks": body first, then the hair or the bald head or the hat, then the clothes that can be seen, with their colours, as in "broad man with a short grey beard, in a closed dark green coat"; a grown-up is a man or a woman, a child is a boy or a girl. "at": the place in the picture and the pose, as in "on the right, kneeling at the well", and "seen from behind" where it is so. "near": false for one who is small and far off. "has": all that this one wears over the clothes, holds, carries or has tied on, as it is painted and not as SCENES tells it, as in "a white apron over the coat" or "a silver tray in both hands"; at most three, [] for nothing.
"things": what burns, glows, floats, hangs or stands out beside them and is nobody, at most five, each with its look and its place, as in "a brass lamp with a green ring of light, on the wall above them"; drawn movement lines are no things; [] for nothing.
"empty": the largest place beside the people or at the edges where nobody is, as in "the planks at both edges", or "".
"crowd": the small people far behind and where they are, or "".
"missing": the names of those who should be there and of whom nothing at all can be seen.
"acts": which entry of your list acts, counted from 1; 0 when the plan's strongest deed is a thing's (a door, the sea) and the people only stand.
"part": the part of this one that moves, which one and where, as it is seen, as in "the right arm, stretched out over the table", or "the whole body"; "" with "acts" 0. It is wholly in the painting: what is under water, hidden or cut off by the edge does not move, and the deed is then another one.
"deed": the one thing this one does next, beginning with the verb and going on from the painted pose, as in "swings the left arm back and throws the rope over the wall". Of what was planned take the strongest thing this one can do from this pose within five seconds; first the cause, then what it does to a thing or a person that is in the painting. One movement of the whole body, with weight, clear from far. It uses only bodies, things and lights that are painted; whoever falls or sinks is still seen at its end; nobody speaks and no clothes change hands: where the plan wants that, take the grip or the pull just before it. It says from where to where the part goes. Whoever sits, kneels or lies stays so, with no bounce and no jump. Iron, stone and wood keep their shape: where the plan bends or breaks them, take what the nearest one does there. Left and right are the person's own. With "acts" 0 a whole sentence of that thing, as in "the iron door bends outward and its hinges tear open".
Speak only of what is in the painting. Say what is there, not what is not. One person is he, she or it. No seconds, no camera, and no names in "looks", "at" and "deed".
Answer: {"rows": [{"n": 1, "light": "...", "people": [{"who": "...", "looks": "...", "at": "...", "near": true, "has": ["..."]}], "things": ["..."], "empty": "", "crowd": "", "missing": [], "acts": 1, "part": "...", "deed": "..."}]}, one entry for every number."""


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


def question(rows, people, how="", again=None):
    return (ASK + (f"\nBodies in this film move {how}." if how else "") + "\n\nPEOPLE\n" + "\n".join(f"{x['name']}: {_cut(x.get('called'), 90)}; {_cut(x.get('look'), 90)}; wears at first {_cut(x.get('clothes'), 120)}" for x in people)
            + ("\n\nANSWERED ONCE ALREADY, and it cannot be moved so. Give another deed for each, with a part that is wholly seen:\n" + "\n".join(f"{k + 1}: {w}" for k, w in enumerate(again)) if again else "")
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


_SIGN = r"(?:shak|trembl|quiver|shiver|vibrat|rattl|wobbl|judder|shudder|twitch|flicker|flash|blink|puls|throb)"      # the machine draws these as signs in the air: white lines round a tray (1 Jan 2027)
_MEANT = ((re.compile(r"\bshak(?:es?|ing) (?:the|his|her|its) head\b", re.I), "turns the head from side to side"), (re.compile(rf",? (?:and |with |while )?(?:the |his |her |its |both |all )?(?:[\w-]+ ){{0,2}}{_SIGN}(?:ing|ling)\b(?=\s*(?:[,.;]|$))", re.I), ""),
          (re.compile(rf"\b{_SIGN}(?:ing|ling|y)\s+(?=[a-z])", re.I), ""), (re.compile(r"\b(?:flashes|flickers|blinks|pulses|throbs)\b", re.I), "grows brighter and dims again"),
          (re.compile(r"\b(?:shakes|rattles) (?=(?:the|his|her|its|a|an|both|one)\b)", re.I), "moves slowly up and down "), (re.compile(rf"\b{_SIGN}(?:es|s|les)\b", re.I), "moves a little from side to side"))
def meant(t):
    """A deed without the words that are drawn as signs: the movement that is meant by them."""
    for rx, to in _MEANT: t = rx.sub(to, t)
    return " ".join(t.split()).strip(" ,")


_AND = re.compile(r"(?:, (?:and )?| and )(?=\w+s\b)")      # where a second deed of the same one begins
_PATH = re.compile(r"\b(?:up|upward|down|downward|out|outward|away|forward|back|backward|over|across|towards?|into|onto|through|left|right|higher|lower|closer|open|against|around|aside|off)\b", re.I)
_STATIC = re.compile(r"^(?:holds?|keeps?|stands?|stays?|remains?|braces?|waits?|clings?|hangs?)\b", re.I); _JUMP = re.compile(r"^(?:bounces?|jumps?|hops?|leaps?|startles?|jolts?|starts up)\b", re.I)
_LIFTS, _BREATH, _WITH = "lifts the shoulders once and lets them sink", "breathes in deep, and the chest and the shoulders rise slowly and sink", ", and the shoulders go slowly with it"
def _going(deed, stays):
    """The deed with a path: what only holds firm moves nobody, so it gives way to the small movement of it; who stays in place (stays = sits, kneels or lies) is never told to jump: the machine stood such a one up."""
    parts = [x for x in _AND.split(deed) if x]; jump = lambda x: _JUMP.search(x) and (stays or not _PATH.search(x)); still = lambda x: _STATIC.search(x) and not _PATH.search(x)
    left = [x for x in parts if not jump(x) and not still(x)]
    if len(left) == len(parts): return deed
    if not left: return _LIFTS if any(jump(x) for x in parts) else _BREATH
    return " and ".join(left) + (_WITH if any(still(x) for x in parts) else "")


_SITS, _KNEELS, _LIES, _HANGS = (re.compile(rf"\b(?:{x})\b", re.I) for x in ("sits?|sitting|seated", r"kneels?|kneeling|on (?:(?:his|her|the|both|hands and) )*knees", "lies|lying", "hangs?|hanging"))
def _pose(at): return next((w for rx, w in ((_SITS, "stays seated"), (_KNEELS, "stays on the knees"), (_LIES, "stays lying"), (_HANGS, "keeps hanging")) if rx.search(at)), "")
_OF = re.compile(r",|(?<!\ba)(?<!\ban)(?<!\bthe)\s(?:in|on|over|with|at|around|round|under|of|near|above|beside|behind|from|tied|across)\s", re.I)      # where the thing ends and its place begins; "a round basket" is one thing
def _noun(t):
    """The thing itself in "a silver tray with five glasses, in both hands": tray."""
    w = re.split(_OF, str(t or "").strip(), maxsplit=1)[0].split(); return w[-1].lower() if w else ""
def _short(t): return " ".join(re.split(_OF, re.sub(r"^(?:an?|the) ", "", t, flags=re.I), maxsplit=1)[0].split())
def _in(noun, text): return bool(noun) and bool(re.search(rf"\b{re.escape(noun)}", text, re.I))
def _list(x, most, n, names): return [t for t in (_say(y, most, names) for y in (x if isinstance(x, list) else []) if isinstance(y, str)) if len(t) > 2][:n]


_LIMBS = {"arm": r"arms?|hands?|fists?|fingers?|elbows?|palms?|thumbs?", "leg": r"legs?|foot|feet|knees?", "head": r"head|face|chin|hair", "shoulder": r"shoulders?|back|chest|body"}
_HIDDEN = re.compile(r"under ?water|(?:under|below|beneath) the (?:water|surface|waves?)|\bhidden\b|\bnot (?:seen|visible|painted)\b|\bcut off\b|\b(?:out of|outside) the (?:frame|picture|painting)\b|\bcovered\b", re.I)
_RIGID = re.compile(r"\b(?:bends?|buckles?|tears?|rips?|breaks?|bursts?|splits?|cracks?|snaps?|shatters?|collapses?|crumbles?|explodes?|caves? in|falls? apart|gives? way|comes? off)\b", re.I); _SOFT = re.compile(r"\b(?:water|waves?|sea|rain|snow|clouds?|smoke|steam|mist|fog|fire|flames?|light|lightning|sand|dust|ice)\b", re.I)
def away(seen):
    """Is the deed one of a thing that keeps its shape (an iron door bends, a wall tears)? The machine cannot make it: it is our own movement's, and until that carries it the people of the scene move."""
    return bool(seen.get("acts") is None and _RIGID.search(seen["deed"]) and not _SOFT.search(re.split(_RIGID, seen["deed"], maxsplit=1)[0]))


def fault(seen):
    """Why this answer cannot be moved ("" = it can): a thing's deed that is not the machine's, or a part that is not seen wholly or not named. An answer that says nothing of the part is none (the answers of before)."""
    if away(seen): return "the deed is a thing's that keeps its shape"
    part = seen.get("part")
    if part is None or seen.get("acts") is None: return ""
    if _HIDDEN.search(part): return f"the part that should move cannot be seen: {part}"
    if re.search(r"\bbody\b", part, re.I): return ""
    for x in _AND.split(seen["deed"]):      # the limb that is moved stands right behind its deed: "lifts one great finger"; "closer to the chest" moves none
        m = re.match(r"\w+ (?:(?:up|down|out|back) )?(?:the|his|her|its|an?|one|both|two|all) (?:(?!(?:to|at|on|in|into|onto|over|under|by|from|with|against|towards?|around|of)\b)[\w-]+ ){0,3}?(" + "|".join(_LIMBS.values()) + r")\b", x, re.I)
        kin = next((k for k, rx in _LIMBS.items() if m and re.fullmatch(rx, m[1], re.I)), "")
        if kin and m[1].lower() != "body" and not re.search(rf"\b(?:{_LIMBS[kin]})\b", part, re.I): return f"the {m[1]} should move, and where it is seen is not said (arm, hand or other part)" if kin == "arm" else f"the {m[1]} should move, and where it is seen is not said"
    return ""


MILD = "leans slowly forward, breathes in deep and lets the shoulders sink"
def _mild(seen):
    """An answer that was faulty twice, as it can be moved: whoever is near only leans into it; where nobody is, the light alone lives. The deed that was wanted stays on record."""
    near = next((k for k, x in enumerate(seen["people"]) if x["near"]), None); acts = seen["acts"] if seen["acts"] is not None else near
    return {**seen, "wanted": seen["deed"], "acts": acts, "deed": MILD if acts is not None else "the light on it grows slowly a little brighter, and the shadows move with it"}


def differs(seen, row):
    """What the plan and the painting say differently about what the people wear and hold: the painting rules for the order, and this stands on record beside it."""
    f = row["shot"]["flow"]; worn = f.get("worn") or {}; plan = " ".join([str(f.get("first") or ""), *(str(g.get("does")) for g in f.get("goes") or [])]); out = []
    for x in seen["people"]:
        own = str(worn.get(x["who"]) or next((w.get("clothes") for w in f.get("who") or [] if w["name"] == x["who"]), "") or ""); there = " ".join([x["looks"], x["at"], *x["has"]])
        if not own: continue
        out += [f"{x['who']}: {t} is painted and not told" for t in x["has"] if not _in(_noun(t), own + " " + plan)]
        if x["who"] in worn: out += [f"{x['who']}: {t.strip()} is told and not painted where it can be seen" for t in re.split(r",| and ", own) if _noun(t) and not _in(_noun(t), there)]
    return out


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
                seen.append({"who": str(x.get("who") or "").strip(), "looks": looks[0].lower() + looks[1:], "at": meant(_say(x.get("at"), 90, names)), "near": x.get("near") is not False, "has": _list(x.get("has"), 70, HAS_MOST, names)})
            deed = str(r.get("deed") or "")
            for x in seen:      # a name that slipped in stands for how its owner looks
                if x["who"] in names: deed = re.sub(rf"(?:\bthe )?(?<![-\w]){re.escape(x['who'])}(?![-\w])", lambda _m, h=_head(x["looks"]): "the " + h, deed)
            deed = meant(_say(deed, 240, names))
            if actor is not None: deed = re.sub(rf"^(?:the {re.escape(_head(seen[actor]['looks']))}|he|she|it) ", "", deed, flags=re.I)      # who does it is said by the order itself
            if actor is not None: deed = _going(deed[:1].lower() + deed[1:], bool(_pose(seen[actor]["at"])) and not _HANGS.search(seen[actor]["at"]))
            if row and (len(deed.split()) < 3 or seen and actor is None and acts >= 0): raise ValueError("nobody acts")
        except (TypeError, ValueError, KeyError, IndexError, AttributeError): continue
        if row: out[row["key"]] = {"light": _say(r.get("light"), 110, names), "people": seen, "crowd": _say(r.get("crowd"), 90, names), "missing": [str(m) for m in r.get("missing") or [] if isinstance(m, str)], "acts": actor, "deed": deed[:1].lower() + deed[1:],
                                   "things": _list(r.get("things"), 110, THINGS_MOST, names), "empty": re.sub(r"^(?:an?|the) ", "", _say(r.get("empty"), 50, names), flags=re.I), "part": None if r.get("part") is None else _say(r["part"], 90, names), **({"wanted": r["wanted"]} if isinstance(r.get("wanted"), str) else {})}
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


_LINES = re.compile(r"\b(?:motion|movement|speed|shake|shaking|action|impact|vibration) (?:lines?|marks?|strokes?)\b", re.I)      # painted beside a thing they are drawn on and on once they are named
_BEHIND = re.compile(r"\b(?:seen )?from (?:behind|the back)\b|\bback (?:turned )?to us\b", re.I); _ON_HEAD = re.compile(r"\b(?:crowns?|hats?|caps?|helmets?|headbands?|turbans?|veils?|hoods?|halos?|wreaths?|tiaras?|masks?|horns?|scarf|scarves)\b", re.I)
_HOLDS = re.compile(r"\bin (?:one|both|the|his|her|its)(?: (?:left|right|other|raised|stretched))? hands?\b|\b(?:holds|holding|carries|carrying|gripping|clutching|swinging)\b", re.I); _HANDS = re.compile(r"\b(?:hands?|arms?|fists?)\b", re.I)
def _bare(front, all_, part=""):
    """How the one in front is told when another in the picture wears or holds something and that one does not: a bare head; empty hands only where hands are seen."""
    if not front: return []
    tell = lambda x: " ".join([x["looks"], x["at"], *(x.get("has") or [])]); own, others = tell(front), [tell(x) for x in all_ if x is not front]; out = []
    if not _ON_HEAD.search(own) and any(_ON_HEAD.search(t) for t in others): out.append("the hair uncovered" if re.search(r"\b(?:hair|curls?|braids?|pigtails?|ponytail|locks)\b", own, re.I) else "a bare head")
    hands = own + ", " + str(part or "")
    if not _HOLDS.search(own) and _HANDS.search(hands) and not re.search(r"\bon (?:\w+ )?hands?\b|\b(?:hands?|arms?)\b,? (?:\w+ )?(?:on|in|at|against|around|over|to|drawn)\b|\bat the\b", hands, re.I) and any(_HOLDS.search(t) for x in all_ if x is not front for t in x.get("has") or []): out.append("empty hands")
    return out


def words(seen, shot, why="", little=False):
    """The order for the machine, from what was seen: the painting first, each one with looks and place, who stands still, then the one deed. why = what a first try was refused for: the deed is then its
    first movement alone, and of what failed only what is seen is said; little = that was refused too: the one who acts only leans into it."""
    from whatifs import paintalive as PA
    all_ = [dict(x, looks=_body(x["looks"])) for x in seen["people"]]; one = all_[seen["acts"]] if all_ and seen["acts"] is not None else None; rest = [x for x in all_ if x is not one]
    near = sorted((x for x in rest if x["near"]), key=lambda x: x["who"] in ("told", "stranger", "")); far = [x for x in rest if not x["near"]]
    a = lambda t: t if re.match(r"(?:an?|the|one|two|three|four|five|some|many|both|his|her|its)\s", t, re.I) or re.search(r"[^s]s$", _noun(t)) else ("an " if t[:1] in "aeiou" else "a ") + t
    for x in all_: x["has"] = [t for t in x.get("has") or [] if not _in(_noun(t), x["looks"] + " " + x["at"])]      # what its look or its pose names already is not said twice
    for k, x in enumerate(all_): x["has"] = [t for t in x["has"] if not (re.search(r"\b(?:both|all|each other)\b", t, re.I) and any(_in(_noun(t), " ".join(y["has"])) for y in all_[:k]))]      # one thing round two of them is one thing
    bare = _bare(one or (near or [None])[0], all_, seen.get("part"))      # what another wears or holds comes down on the one in front, unless that one is told without it
    with_ = lambda x: f", with {' and '.join([a(t) for t in x['has']] + (bare if x is (one or (near or [None])[0]) else []))}" if x["has"] or bare and x is (one or (near or [None])[0]) else ""; at = lambda x: with_(x) + ("," if "," in x["looks"] or with_(x) else "") + f" is {x['at'] or 'there'}"; calm = lambda x: (_pose(x["at"]) or "stands still") + (" and seen from behind" if _BEHIND.search(x["at"] + " " + x["looks"]) else "")
    label = lambda x: "the " + (_head(x["looks"]) if sum(_head(y["looks"]) == _head(x["looks"]) for y in all_) == 1 else x["looks"]); up = lambda t: t[:1].upper() + t[1:]
    deed = seen["deed"]
    if why: deed = LEAST if little and one else re.split(r",| and (?=\w+s\b)", deed)[0]
    air = "" if PA.WET.search(" ".join([seen["light"], deed, *(x["looks"] + " " + x["at"] for x in all_)])) else ", in clear air"
    out = [f"A hand-drawn comic painting with bold ink outlines and rich painted colours is alive as full feature animation: {seen['light'] or 'one place'}{air}."]
    if one: out.append(f"{up(a(one['looks']))}{at(one)}.")
    out += [f"{up(a(x['looks']))}{at(x)}, and {calm(x)} there, breathing." for x in near[:NEAR_MOST - bool(one)]]
    back = [f"{a(x['looks'])}{with_(x)}{' ' + x['at'] if x['at'] else ''}" for x in near[NEAR_MOST - bool(one):]] + [f"{a(x['looks'])}{with_(x)}, small and far off{', ' + x['at'] if x['at'] else ''}" for x in far] + ([f"{seen['crowd']}, small and far behind"] if seen["crowd"] else [])
    if back: out.append(up("; ".join(back)) + ": all of them stand still.")
    said = re.sub(r"\b[\w-]+ ?light\b", "", " ".join(out)); things = [t for t in seen.get("things") or [] if not _LINES.search(t) and not _in(_noun(t), said) and not _in(_noun(t), deed)]; seated = _pose(one["at"]) if one and not _HANGS.search(one["at"]) and not re.search(r"\b(?:rises|stands|gets|climbs|stays)\b", deed, re.I) else ""
    if things: out.append(up("; ".join(a(t) for t in things)) + (": all of them stay as they are." if len(things) > 1 else ("," if "," in things[0] else "") + (" stay as they are." if re.search(r"[^s]s$", _noun(things[0])) else " stays as it is.")))      # what is not named vanishes
    out.append(f"{up(label(one))} {deed}{', and ' + seated if seated else ''}{', still seen from behind' if one and _BEHIND.search(one['at'] + ' ' + one['looks']) and not re.search(chr(92) + 'b(?:turns?|faces|looks back)' + chr(92) + 'b', deed) else ''}." if one else up(deed) + ".")
    look = shot["flow"].get("power_look") if shot["flow"].get("power") == "great" else None
    if look and len(out) < SENTENCES_MOST - 1 and not (why and PA.THING.search(why)): out.append(f"The {PA.plain([look['colour']]).rstrip('.')} light painted there flares up with it.")
    bald = [bool(re.search(r"\b(?:bald|shaved)\b", x["looks"])) for x in all_ if re.search(r"\b(?:wo)?man\b|\b(?:boy|girl|child)\b", x["looks"])]
    worn = "clothes" if any(re.search(r"\bopen\b", x["looks"], re.I) for x in all_) else "closed clothes"
    same = "the same shape" if not bald else f"the same face with {EYES}, {'bald head' if all(bald) else 'hair or bald head' if any(bald) else 'hair'} and {worn}"
    held = list(dict.fromkeys(f"the {_short(t)} of {label(x)}" for x in [one] * bool(one) + near[:NEAR_MOST - bool(one)] for t in x["has"] if not _in(_noun(t), deed)))      # each with its owner
    same += "".join(f", {t}" for t in held); empty = seen.get("empty") or ""
    out.append(f"{'Each one keeps' if len(all_) > 1 else 'All that is drawn keeps'} {same}, ink lines, colours and light from start to end,{' the ' + empty + ' stay' + ('' if _noun(empty).endswith('s') else 's') + ' empty,' if empty else ''} and the camera stands still in one single shot.")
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
    out, todo, marks, known, before = {}, [], {}, _known(wd), {}
    try:
        for r in rows:
            marks[r["key"]] = _sign(r); k = known.get(r["key"])
            if isinstance(k, dict) and k.get("sign") == marks[r["key"]]: (out if "things" in k["seen"] else before)[r["key"]] = k["seen"]      # an answer of before the things were read off is asked for anew, and stands where that brings nothing
            if r["key"] not in out: todo.append(r)
    except Exception as e:
        log(f"the paintings of {p['id']} were not looked at before they move ({type(e).__name__}): their orders stand as they were written", "WARN", p["id"]); return out
    for a in range(0, len(todo), LOT):
        lot = todo[a:a + LOT]
        try:
            if not fits(most_inr(len(lot))):
                log(f"the look at {len(todo) - a} paintings of {p['id']} before they move has no room under the film's stop: their orders stand as they were written", "WARN", p["id"]); break
            from whatifs import comicfilm as CF
            kept = f"{p['id']}|paint|" + hashlib.sha256(json.dumps([(r["key"], marks[r["key"]]) for r in lot]).encode()).hexdigest()[:24]; answer = CF.look_kept(kept)      # the same paintings are looked at once, whatever job asks
            if not answer: answer = (ask or PA._ask_one)(TK.at_head(SYSTEM, craft="movement"), question(lot, people, how), PA.pages([r["pic"] for r in lot], TILE[::-1] if up else TILE, PER_SHEET), p["id"]); parse(answer, lot, people) and CF.keep_look(kept, answer)      # an answer without one scene in it is not kept: it would stand for good
            got = parse(answer, lot, people); bad = [r for r in lot if r["key"] in got and fault(got[r["key"]])]
            if bad:      # K83: not asked a second time: what is wrong only leans into it (code, free)
                for r in bad:
                    if why := fault(got[r["key"]]): got[r["key"]] = _mild(got[r["key"]]); log(f"scene {r['shot'].get('n')} of {p['id']} keeps a small movement: {'its deed is not the machine' + chr(39) + 's' if why.startswith('the deed') else 'its moving part is not seen'}", "INFO", p["id"])
            for r in lot:
                if r["key"] in got: got[r["key"]]["differs"] = differs(got[r["key"]], r); known[r["key"]] = {"sign": marks[r["key"]], "seen": got[r["key"]]}
            if apart := sum(bool(x["differs"]) for x in got.values()): log(f"{apart} of {len(got)} paintings of {p['id']} differ from their plan in what is worn or held: the painting rules for their orders", "INFO", p["id"])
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
    return {**before, **out}


# ------------------------------------------------------------------ the same look where our own movement makes the film (movers.whole): no order is written, only where everything is and which telling fits
OWN_LOT, OWN_TILE = 5, (1024, 576)      # paintings a question, each a picture of its own, so that a place is read exactly; an answer is at most 260 tokens
OWN_SYSTEM = "You are the director of a hand-drawn film and you measure its finished paintings for the camera. Answer with exact numbers, as JSON only."


def own_most_inr(n):
    """The most this look can cost for so many paintings."""
    from whatifs import recipes as R, viewer as VW
    return sum(VW.look_inr(min(OWN_LOT, n - a), len(OWN_SYSTEM) + len(R.ORDER) + 1200 * min(OWN_LOT, n - a)) for a in range(0, max(0, n), OWN_LOT))


def _shown(path):
    """One painting whole, as a picture of its own."""
    import base64, cv2
    im = cv2.imread(path); h, w = im.shape[:2]; k = min(1.0, max(OWN_TILE) / max(h, w)); im = cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else im
    return "image/jpeg", base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()).decode()


def _told(s, n):
    """One scene as the reader of its painting hears it: which picture it is, the words with their seconds, who does what."""
    return {"id": s["scene"], "picture": n, "seconds": s.get("secs"), "said": [[w["w"], w["t"], *([w["who"]] if w.get("who") else [])] for w in s.get("words") or []] or s.get("said") or "", "happens": s.get("does") or s.get("painted") or "", "who": s.get("who") or [], **({"after": "the same scene as the picture before this one, one beat later"} if s.get("after") else {})}


def page_sign(painted):
    """A scene by the words of its painting, as both sides have them (the page's look and the movement)."""
    return hashlib.sha256(str(painted or "")[:300].encode("utf-8")).hexdigest()[:16]


def _own(j):
    """Where the answer of one scene's look is kept: a scene asked about again (its "again") under its own key, so the first answer stays beside it."""
    return "own|" + j["key"] + (f"|again{j['again']}" if j.get("again") else "")


def _write(wd, known):
    try:
        os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
        with open(os.path.join(wd, FILE), "w", encoding="utf-8", newline="\n") as f: json.dump(known, f)
    except OSError: pass


def places(p, jobs, wd, fits=None, ask=None, up=False):
    """{scene key: the reader's answer, mended by recipes.read} for our own movement: one question for OWN_LOT paintings (recipes.ORDER), nothing asked twice. A scene without an answer is told plainly (recipes.plain): an
    unreadable answer, a shut eye or no room in the film's money never fails a painting, never stops a film. Never raises."""
    from whatifs import ownmove as OM, paintalive as PA, recipes as R
    out, todo, known, mark = {}, [], _known(wd), {}
    for j in jobs:
        try: mark[j["key"]] = OM.sign({**j, "plainly": False})
        except OSError: continue
        k = known.get(_own(j))
        if isinstance(k, dict) and k.get("sign") == mark[j["key"]]: out[j["key"]] = k["eye"]
        else: todo.append(j)
    for j in list(todo):      # K97: an own Short's page was looked at when it was painted: what was said of a scene is read against it here, and it is not asked about again
        seen_, sign_ = known.get("page") or {}, page_sign(j["scene"].get("painted"))
        if sign_ not in seen_: continue
        if seen_[sign_]:
            got = R.read({"items": [dict(seen_[sign_], id=j["key"])]}, [{**j["scene"], "scene": j["key"], "secs": round(j["secs"], 2), "tall": bool(up)}]) or {}
            if got.get(j["key"]): out[j["key"]] = got[j["key"]]
        todo.remove(j)
    if not on(): return out
    for a in range(0, len(todo), OWN_LOT):
        lot = todo[a:a + OWN_LOT]; scenes = [{**j["scene"], "scene": j["key"], "secs": round(j["secs"], 2), "tall": bool(up)} for j in lot]
        try:
            if fits and not fits(own_most_inr(len(lot))): log(f"{len(todo) - a} paintings of {p['id']} are not looked at before they move, the film's stop has no room: they are told plainly", "WARN", p["id"]); break
            got = R.read((ask or PA._ask_one)(OWN_SYSTEM, R.ORDER + "\n\nSCENES\n" + "\n".join(json.dumps(_told(s, k + 1)) for k, s in enumerate(scenes)), [_shown(j["first"]) for j in lot], p["id"]), scenes) or {}
            for j in lot:
                if got.get(j["key"]): out[j["key"]] = got[j["key"]]; known[_own(j)] = {"sign": mark[j["key"]], "eye": got[j["key"]]}
            if any(got.get(j["key"]) for j in lot): _write(wd, known)      # each paid lot is written down the moment it comes: a killed job pays it no second time
            if bad := [j["key"] for j in lot if not got.get(j["key"])]: log(f"{len(bad)} of {len(lot)} paintings of {p['id']} could not be read: they are told plainly", "INFO", p["id"])
        except Exception as e: log(f"the look at {len(lot)} paintings of {p['id']} brought nothing ({type(e).__name__}: {scrub(e)[:80]}): they are told plainly", "WARN", p["id"])
    if todo and out:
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
