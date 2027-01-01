"""A season of many worlds (27 Dec 2026): every idea is a WORLD joined with an ENGINE; the cards, the worlds of an idea, which worlds are hungry, the taking and the resting. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json
import os
import re

from whatifs.core import S

FORMS = {
    "power": "power: one impossible thing, ONE rule, a catch told early",
    "survive": "survive: a place that kills, a clock, three last things",
    "plan": "plan: a wall nobody passed, a plan, the one who suspects",
    "rule": "rule: a throne, the enemy who smiles, the order that must not be given",
    "limit": "limit: love or family with a hard limit",
    "known": "known: a real day, you know what comes",
    "only_you": "only_you: you alone know it or are it",
    "rise": "rise: from the weakest to the one nobody faces",
    "free": "free: no form but its own",
}
RULE_FORMS = ("power", "limit", "only_you")       # these say "rule" and "catch"; every other form says "force" and "price"

# the start standings of the worlds: these six stand until the monthly reading says otherwise (both halves, two months in a row)
WORLD_START = {"school": "take", "crime": "take", "nature": "take", "power": "take", "escape": "take", "monster": "take"}
REST_DAYS = 60

# a short word list, by world: of() reads a title and a wish (and a story's power, rule and well) with it when an idea carries no world of ours
_WORDS = {
    "power": ("power", "powers", "god", "goddess", "supernatural", "superpower", "invisible", "flying"),
    "survival": ("survive", "survival", "stranded", "desert", "wilderness", "starving", "thirst"),
    "escape": ("escape", "escaped", "escapes", "prison", "jail", "breakout", "locked"),
    "throne": ("throne", "king", "kingdom", "queen", "crown", "revolution", "empire", "emperor", "royal", "vote"),
    "nature": ("animal", "animals", "wolf", "wolves", "storm", "forest", "wild", "shark", "ocean", "bird", "beast"),
    "crime": ("heist", "steal", "thief", "thieves", "spy", "spies", "mafia", "rob", "robbery", "museum"),
    "love": ("love", "loved", "wedding", "marry", "married", "girlfriend", "boyfriend", "romance", "kiss"),
    "monster": ("monster", "monsters", "ghost", "ghosts", "haunted", "demon", "vampire", "creature"),
    "history": ("history", "historical", "ancient", "century", "viking", "pyramid", "past"),
    "school": ("school", "teacher", "exam", "classroom", "bully", "student", "homework"),
    "body": ("body", "muscles", "giant", "shrink", "shrinking", "growing"),
    "fight": ("fight", "fighter", "boxing", "champion", "strongest", "weakest", "tournament", "battle", "trained", "training", "unbeaten"),
    "family": ("family", "mother", "father", "brother", "sister", "parents", "daughter", "grandmother", "grandfather", "children"),
    "time": ("time", "loop", "yesterday", "tomorrow", "restart", "repeat"),
    "space": ("space", "planet", "alien", "moon", "mars", "astronaut", "orbit", "stars"),
    "mind": ("mind", "hypnosis", "dream", "memory", "memories", "psychology", "telepathy"),
}
_CARDS = None


def on():
    try:
        return S("WORLDS_ON", bool)
    except Exception:
        return False


def _static():
    global _CARDS
    if _CARDS is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "WORLDS.json"), encoding="utf-8") as h:
                d = json.load(h)
            _CARDS = {str(w["name"]): dict(w) for w in d.get("worlds") or [] if isinstance(w, dict) and w.get("name")}
        except Exception:
            _CARDS = {}
    return _CARDS


def _promoted():
    """The cards of worlds the monthly reading promoted (kept in the topickinds row): {name: card}."""
    try:
        from whatifs import topickinds as TK
        cards = TK.load().get("world_cards") or {}
        return {str(k): dict(v) for k, v in cards.items() if isinstance(v, dict)} if isinstance(cards, dict) else {}
    except Exception:
        return {}


def names():
    """The worlds of ours, in their order, with the promoted worlds of the monthly reading after them."""
    out = list(_static())
    for n in _promoted():
        if n not in out:
            out.append(n)
    return out


def card(name):
    """One world's card (its words, promise, force, too_small, nonsense, joins), or None."""
    n = str(name or "")
    got = _promoted().get(n) or _static().get(n)
    return dict(got) if got else None


def card_text(name):
    """The card as at most seven plain lines for a writer; "" for a world we do not have. A new world's one line stands alone."""
    c = card(name)
    if c:
        return "\n".join((
            f"WORLD {c['name']}: {c.get('words') or ''}",
            f"PROMISE: {c.get('promise') or ''}",
            f"FORCE: {c.get('force') or ''}",
            f"TOO SMALL: {c.get('too_small') or ''}",
            f"NONSENSE: {c.get('nonsense') or ''}",
            f"JOINS WITH AN ENGINE: {c.get('joins') or ''}"))
    n = " ".join(str(name or "").split())
    return f"NEW WORLD: {n}" if n and " " in n and len(n.split()) <= 12 else ""


def _dict(x):
    if isinstance(x, dict):
        return x
    if isinstance(x, (list, tuple)) and len(x) > 1 and isinstance(x[1], dict):
        return x[1]
    return {}


def _tokens(text):
    return re.findall(r"[a-z0-9']+", str(text or "").lower())


def of(idea):
    """The world of an idea row: its field "world" if it is one of ours; a new world's line if it named one; else by the short word list on its title and wish; else "free"."""
    d = _dict(idea)
    w = str(d.get("world") or "").strip()
    if w in names():
        return w
    if w == "new":
        line = " ".join(str(d.get("new_world") or "").split())
        if line:
            return line                       # of() keeps its line
    core = d.get("core") if isinstance(d.get("core"), dict) else {}
    text = " ".join(str(x or "") for x in (d.get("title"), d.get("wish"), d.get("premise"), d.get("power") if isinstance(d.get("power"), str) else "",
                                           d.get("rule"), d.get("well"), core.get("want"), core.get("ending")))
    toks = set(_tokens(text))
    best, score = "free", 0
    for n in names():
        got = sum(1 for x in _WORDS.get(n, ()) if x in toks)
        if got > score:
            best, score = n, got
    return best


def card_text_of(idea):
    """The card text of an idea's world, for its writer; a new world's line is its whole card."""
    d = _dict(idea)
    if str(d.get("world") or "").strip() == "new" and str(d.get("new_world") or "").strip():
        return "NEW WORLD: " + " ".join(str(d["new_world"]).split())
    return card_text(of(d))


def required_fields(form):
    """The words an idea of this form must say: "stakes" for all; "rule" and "catch" for power, limit and only_you; "force" and "price" for every other form."""
    return ("rule", "catch", "stakes") if str(form or "") in RULE_FORMS else ("force", "price", "stakes")


def standings():
    """{world: take|try|average|avoid}: the monthly reading's standings of the worlds (the start values until two months in a row say otherwise)."""
    try:
        from whatifs import topickinds as TK
        return TK.world_standings()
    except Exception:
        return dict(WORLD_START)


def _resting_from(films, now):
    """{world: the day its rest ends} of [(world, views, when)] newest last: a world whose three newest films are all among our weakest third rests REST_DAYS days from its newest film."""
    got = [(str(w), float(v or 0), t) for w, v, t in films or [] if w and t]
    if len(got) < 9:
        return {}
    weakest = set(sorted(range(len(got)), key=lambda i: got[i][1])[:len(got) // 3])
    by = {}
    for i, (w, _v, t) in enumerate(got):
        by.setdefault(w, []).append((t, i))
    out = {}
    for w, xs in by.items():
        newest = sorted(xs, reverse=True)[:3]
        if len(newest) == 3 and all(i in weakest for _t, i in newest):
            until = max(t for t, _i in newest) + dt.timedelta(days=REST_DAYS)
            if now < until:
                out[w] = until
    return out


def resting(now=None):
    """The worlds resting now: their three newest long films are our weakest in a row. Read from our own films' figures; never a deletion."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        from whatifs import lifetime as LIFE, longlearn as LL
        from whatifs.core import safe_rows
        films = {k: r for k, r in LL.films().items() if r.get("format") not in ("joined", "alone", "hour")}
        idea_world = {}
        try:
            from whatifs import comicidea as CI
            for d in CI.ideas():
                if str(d.get("title") or "").strip():
                    idea_world[" ".join(str(d["title"]).split())] = of(d)
        except Exception:
            pass
        got = []
        for r in safe_rows(LIFE.TAB):
            key = str(r.get("video_key") or "")
            if key not in films or r.get("kind") != "long" or LIFE._n(r.get("covered")) < 28:
                continue
            views = sum(LIFE._n(d[1]) for d in LIFE._js(r.get("days") or "[]") if d[0] < 28)
            title = " ".join(str(films[key].get("title") or "").split())
            when = None
            try:
                from whatifs.core import parse_iso
                when = parse_iso(r.get("published"))
            except Exception:
                when = None
            if title and when and LIFE.judged(views, r.get("published"), "long") in LIFE.COUNTS:
                got.append((idea_world.get(title) or of({"title": title, "wish": films[key].get("wish") or ""}), views, when))
        return _resting_from(got, now)
    except Exception:
        return {}


def line(taken, waiting, standings=None, resting=None, now=None):
    """Which worlds are hungry, hungriest first: not among the last three films taken, not resting, a world that stands first, then the fewest among those waiting."""
    last = [of(x) for x in (taken or [])][:3]
    waiting_worlds = [of(x) for x in (waiting or [])]
    rest = set(resting) if resting is not None else (set(_resting().keys()) if on() else set())
    stand = standings if standings is not None else (globals().get("standings")() if on() else {})
    rank = lambda w: (0 if stand.get(w) == "take" else 1 if stand.get(w) == "try" else 2, waiting_worlds.count(w))
    cands = [n for n in names() if n not in last and n not in rest]
    for w in waiting_worlds:
        if w not in cands and w not in last and w not in rest:
            cands.append(w)
    order = {n: i for i, n in enumerate(names())}
    return sorted(cands, key=lambda w: rank(w) + (order.get(w, len(order)),))


def _resting(now=None):
    return resting(now)


def take(waiting, taken):
    """The next waiting idea: his own first, whatever its world; then the Part 2 of our best film, then any other put "first" (a hit's sibling, follow7); else the first whose world is not among the last three taken; if every waiting world is among them, the one whose world lies longest back. Items keep their shape (a dict, or a (row, dict) pair)."""
    items = list(waiting or [])
    if not items:
        return None
    for it in items:
        if str(_dict(it).get("source") or "") == "owner":
            return it
    for it in items:
        if _dict(it).get("first") and _dict(it).get("goes_on"):      # 1 Jan 2027: the Part 2 of our best film before every other idea put first: its viewers are here now
            return it
    for it in items:
        if _dict(it).get("first"):      # a hit is answered with its own kind: the rotation of worlds does not pass it over
            return it
    taken_worlds = [of(x) for x in (taken or [])]
    last = taken_worlds[:3]
    mine = [of(x) for x in items]
    for it, w in zip(items, mine):
        if w not in last:
            return it
    back = {}
    for i, w in enumerate(taken_worlds):
        back.setdefault(w, i)
    best = max(range(len(items)), key=lambda i: (back.get(mine[i], -1), -i))
    return items[best]
