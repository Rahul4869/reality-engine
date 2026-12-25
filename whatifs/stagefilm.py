"""THE STORY ROAD, a film of loose pieces: what the stages of its shots need is counted, ordered, cut, looked at, kept, set on its place and laid by code; what fails falls back to the shot's own picture. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026): by hand a story Short is made of few pictures and loose pieces that our own code moves, no or one bought clip instead of seven. The director writes a shot's field "stage" (storystage reads and moves it, storypiece says
# what has to be drawn for it); this module is the road between them: money, archive, looks, mending by numbers.
# NOTHING HERE HOLDS A FILM. A piece that fails is ordered once more, its fault first; a twin that fails leaves the first drawing; a figure or a thing that fails leaves the shot to the road there was before ("unstaged"): its own
# picture, and a clip where a person acts in it and the money holds it. With the cell STORY_STAGE_ON off, or when one of these files breaks, a shot is what its start, act and end say: the road there was before.
# ON THE SHOT: "stage" = the director's paper, never changed after it is read (the orders' words come from it, so nothing is paid twice); "set" = the same with the numbers it is laid with; "unstaged" = why it is not laid.
from __future__ import annotations
import copy, json, math, os, re, shutil, zlib

from whatifs import storyshort as ST
from whatifs.core import S, cost_mark, log, safe_rows, scrub

MEAN = {"pieces": 10, "clips": 2, "shots": 8, "pictures": 7}      # five empty places at the most (storypiece.PLACES) and the first picture of each clip; what a film of pieces is planned with before it is written (a GUESS from the two films made by hand: 14 and 9 sheets, 1 and 0 clips; the clips a little higher, not every story gives itself to it)
TOK = (14500, 12500)                               # the director's call with the stage in his form (an estimate by the letters, 25 Dec 2026)
EST_INR = 75.0                                     # his allowance then: two calls
SECOND = 4                                         # so many pieces of a film are ordered a second time at the most
A_LOOK, A_PAGE = 8, 4                              # so many pieces on one look, so many shots on one page of stills
PASSES = 2                                         # so often a film is mended by numbers at the most, at the page of stills and again when it is finished
KEPT = "pieces.json"                               # what was ordered for the stages, beside the film's files and in the archive of a stopped film
TIME_MIN = 15                                      # a finished film is laid together once more by code only while its job has so many minutes left (its picture, its sound and its looks take 6 to 10: storyrun.MAKE_MIN)
LINE = "blunt_question"                            # its line in the cost model


def on(): return S("STORY_STAGE_ON", bool)

def words(): return _mods()[1].words()      # the field and its words, for the director

def _mods():
    from whatifs import storypiece, storystage
    return storypiece, storystage

# ------------------------------------------------------------------ the paper
def read(raw, at, y, ids):
    """A shot's stage, read by storystage into the shot `y`: its people are the shot's people too, and what a clip would need (a take, a thing lifted over it, an effect) leaves with it. (its notes)"""
    try: stage, notes = _mods()[1].read(raw, at)
    except Exception as e: log(f"{at}: its stage could not be read ({type(e).__name__}: {scrub(e)[:120]}): it is filmed as its words say", "WARN"); return [f"{at}: the stage could not be read"]
    if not stage.get("pieces"): return [*notes, f"{at}: a stage without a piece: left out"]
    for c in ("take", "reverse", "lifted", "effect", "near", "flip", "light", "like"): y.pop(c, None)
    y["stage"] = stage; y["figures"] += [i for i in dict.fromkeys(w for p in stage["pieces"] for w in str(p.get("who") or "").split("+")) if i in ids and i not in y["figures"]]
    return list(notes)

def stand(st):
    """A stage stands in the empty place of an earlier STAGE ("same"), never in a picture that has people in it already: else it gets a place of its own."""
    ln = ST.shots(st)
    for k, x in enumerate(ln, 1):
        if x.get("stage") and x.get("same") and not (ln[(b := ST.base(st, k)) - 1].get("stage") and ln[b - 1]["place"] == x["place"]): x.pop("same")

def of(st, k):
    """The stage of shot k as it is laid."""
    x = ST.shots(st)[k - 1]; return x.get("set") or x["stage"]

def live(st): return [k for k in range(1, len(ST.shots(st)) + 1) if ST.staged(st, k)] if on() else []      # with the switch off nothing of a story is read here

def bought(st, ks):
    """Of the shots `ks` that would be clips by their people those that are: one with a stage is none, but one whose stage failed and for which there is money (clips). With the switch off a paper full of stages is filmed as its
    words say, with no more clips than any story has."""
    ln = ST.shots(st)
    if on(): return [k for k in ks if not ln[k - 1].get("stage") or (ln[k - 1].get("unstaged") or {}).get("clip")]
    may = [k for k in ks if ln[k - 1].get("stage") and k > 1 and not ln[k - 1]["hero"]]; over = max(0, len(ks) - ST.most_clips()); return [k for k in ks if k not in may[max(0, len(may) - over):]] if over else ks

def _mark(x): return zlib.crc32(json.dumps(x["stage"], sort_keys=True).encode())      # one stage as the director wrote it

def drop(st, k, why, ep="", wd=""):
    """Shot k is not laid: its own picture is drawn, and the camera moves it. A later stage that stood in its empty place has that place for itself. wd: it is remembered beside the film's files, so that the next try of a stopped film falls the
    same way and finds its paid pictures."""
    ln = ST.shots(st); x = ln[k - 1]
    if not x.get("stage") or x.get("unstaged"): return
    stood = [j for j in range(k + 1, len(ln) + 1) if ln[j - 1].get("stage") and not ln[j - 1].get("unstaged") and ST.base(st, j) == k]; x["unstaged"] = {"why": ST._t(why, 160)}; x.pop("same", None)
    for j in stood: ln[j - 1].update(stood=ln[j - 1].get("stood") or k); ln[j - 1].pop("same", None) if j == stood[0] else ln[j - 1].update(same=stood[0])
    if wd: d = _list(wd); d["drops"][str(k)] = {"of": _mark(x), "why": x["unstaged"]["why"]}; _write(wd, d)
    log(f"Short {ep or st.get('id') or ''}: shot {k} is not laid from pieces, its own picture is shown ({scrub(why)[:160]})", "WARN", ep or None)

def known(st, wd):
    """What fell back in an earlier try of this film falls back again, before what was paid for it is looked up."""
    if not on() or not wd or not live(st): return
    for k, x in sorted(_list(wd)["drops"].items(), key=lambda t: int(t[0])):
        if int(k) in live(st) and x.get("of") == _mark(ST.shots(st)[int(k) - 1]): drop(st, int(k), x.get("why") or "an earlier try of it failed")

def without(st, k, why, ep=""):
    """The story with shot k's own picture in place of its stage, a story of its own; the same one when it has none."""
    if not ST.staged(st, k): return st
    two = copy.deepcopy(st); drop(two, k, why, ep); return two

def told_anew(st, two, ep=""):
    """Shots that were told anew after a viewer missed something (storyview.anew): their new words are drawn, a stage would not show them."""
    for k in live(two):
        if ST.shots(st)[k - 1]["start"] != ST.shots(two)[k - 1]["start"]: drop(two, k, "it was told anew", ep)
    return two


# ------------------------------------------------------------------ what it needs, counted
_ORDERS = {}
OURS = ("set", "on", "unstaged", "stood", "flat")      # what this road writes on a shot
def _clean(st):
    """The story as its orders are written from it: without what this road wrote on its shots, and with the stages that fell back since."""
    return dict(st, beats=[dict(b, shots=[{**{c: v for c, v in x.items() if c not in OURS}, **({"same": x["stood"]} if x.get("stood") else {})} for x in b["shots"]]) for b in st["beats"]])

def orders(st):
    """Every order the stages of the story name (storypiece.orders), also for a shot that fell back since: so the words of the others stay what they were paid for. [] = it has none, or the switch is off."""
    if not on() or not any(x.get("stage") for x in ST.shots(st)): return []
    clean = _clean(st); key = zlib.crc32(json.dumps([clean["beats"], st["figures"], st["places"], st.get("mood"), st.get("never")], sort_keys=True).encode())
    if key not in _ORDERS:
        try: got = _mods()[0].orders(clean)
        except Exception as e: got = None; log(f"what the stages of a story need could not be listed ({type(e).__name__}: {scrub(e)[:160]}): it is filmed as its words say", "WARN")
        if len(_ORDERS) > 40: _ORDERS.clear()
        _ORDERS[key] = got
    if _ORDERS[key] is None:
        for k in live(st): drop(st, k, "its orders could not be written")
        return []
    return _ORDERS[key]

def needs(st):
    """The orders for loose pieces that a shot still laid from them asks for; the empty places are pictures of their shots (ST.pictures)."""
    up = set(live(st)); return [o for o in orders(st) if o["kind"] != "place" and up & set(o["shots"])]

def n_pieces(st): return len(needs(st))

def told_of(st):
    """What its stages need, as storypiece counts it from the paper alone, before the first order: {"orders", "places", "left_out", "say"}; {} = no shot has one."""
    return _mods()[0].paper(_clean(st)) if live(st) and orders(st) else {}

def homeless(st):
    """{shot: why} of the stages for which a drawing or the empty place found no room in the list of a film's orders (storypiece.MOST, PLACES): it would be missed only when all the others are paid. A twin that found none is not missed: the first
    drawing stays."""
    os_ = orders(st) if live(st) else []; there = {i for o in os_ if o["kind"] != "place" for i in o["ids"]}; stood = {k for o in os_ if o["kind"] == "place" for k in o["shots"]}; out = {}
    for k in live(st) if os_ else []:
        name = _mods()[0].names(_clean(st), k)
        if lack := [p["id"] for p in of(st, k)["pieces"] if not p.get("letters") and name.get(p["id"]) not in there]: out[k] = f"the film has no room for the drawing of {', '.join(lack)}"
        elif k not in stood: out[k] = "the film has no room for its empty place"
    return out

def crowded(st):
    """What the director is told when his stages need more than a film may have; [] = they do not."""
    P = _mods()[0]; bad = homeless(st)
    return [f"{told_of(st).get('say') or 'its stages need too much'}; in " + "; ".join(f"shot {k} {w}" for k, w in bad.items()) + f": {P.MOST} drawings and {P.PLACES} places are the most, {P.AIM} drawings the aim. The same words in two shots are ONE drawing: let one serve again, let shots share a place in the same light, or give a shot no stage"] if bad else []

def thin(st):
    """The same story without the stages that find no room, the later ones first, in place: (its notes). Each that leaves makes room for the others."""
    out = []
    while bad := homeless(st): k = max(bad); ST.shots(st)[k - 1].pop("stage"); stand(st); out.append(f"shot {k} has no stage: {bad[k]}")
    return out

def laid(st): return [k for k in live(st) if not ST.shots(st)[k - 1].get("flat")]      # the shots whose picture our code really moves from pieces: the camera over the finished film (storycam) treats them like a clip, every other picture has its camera already

def planned(st, k, had=()):
    """What the plan of the film says of a shot that is laid: how many drawn things stand on it, its moves, and how many orders are still to be paid for it (each counted at its first shot)."""
    if not ST.staged(st, k): return {}
    up = live(st); s = of(st, k); n = sum(1 for o in needs(st) if o["id"] not in had and next(j for j in o["shots"] if j in up) == k)
    return {"stage": sum(1 for p in s["pieces"] if not p.get("letters")), "moves": [d["do"] for d in s["do"]], **({"pieces": n} if n else {})}

def counted(st, pl, wd):
    """The plan of the film once more, without the pieces an earlier try had paid for."""
    old = had(st, wd)
    for s in pl["shots"]: [s.pop(c, None) for c in ("stage", "moves", "pieces")]; s.update(planned(st, s["i"] + 1, old))

def mean():
    """What a film of pieces is planned with before it is written; None = none is: the director writes the stages, and he or they are switched off."""
    return MEAN if on() and S("STORY_DIRECT_ON", bool) else None

def looks(pieces, laid):
    """How many cheap looks they are planned with: the pieces, eight at a time, those whose face is drawn a second time before that, and the second tries; where the floor of each place is; two pages of stills for four shots."""
    return 0 if not laid else (math.ceil(pieces / A_LOOK) + 2 if pieces else 0) + laid + 2 * math.ceil(laid / A_PAGE)

def _key(o): return "piece_" + re.sub(r"\W", "_", o["id"])      # under which an order is bought and counted
def owed(st, c): return [_key(o) for o in needs(st) if o["id"] not in (c.get("piece") or {})]      # the pieces that have had no try yet: their money is left for them (storypics.StandIn._may)

def place_words(st, k):
    """The words of the empty place shot k is laid on, when its picture is drawn for that; "" = its picture is one like any other."""
    if not ST.staged(st, k) or ST.base(st, k) != k: return ""
    mine = {k, ST.shots(st)[k - 1].get("stood")}; o = next((o for o in orders(st) if o["kind"] == "place" and mine & set(o["shots"])), None); return o["words"] if o else ""

def bare(st, k):
    """The story as a look at shot k's own picture has to know it: a stage's is an empty place, nobody in it."""
    if not ST.staged(st, k): return st
    x = ST.shots(st)[k - 1]; spot = next((p["words"] for p in st["places"] if p["id"] == x["place"]), "the place"); y = {c: v for c, v in x.items() if c not in ("part", "crowd", "bubble", "wears", "like", "stage", *OURS)}
    y.update(figures=[], start=f"{spot.rstrip('. ')}. The place is empty: nobody is in it", act="nothing moves", end="the empty place"); return dict(st, beats=[dict(b, shots=[y if z is x else z for z in b["shots"]]) for b in st["beats"]])

def start(st):
    """What stands for the first picture that waits for its film: a place is not taken for the whole picture of the same words, nor the other way round."""
    return ST.shots(st)[0]["start"] + (" (its empty place)" if ST.staged(st, 1) else "")


# ------------------------------------------------------------------ what was paid stays: one list beside the film's files, and the raw drawings
def _list(wd):
    try:
        with open(os.path.join(wd, KEPT), encoding="utf-8") as f: d = json.load(f)
    except (OSError, ValueError): d = {}
    return {**{c: d.get(c) or {} for c in ("orders", "boxes", "set", "drops")}, "again": int(d.get("again") or 0), "off": list(d.get("off") or [])}

def _write(wd, d):
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, KEPT), "w", encoding="utf-8") as f: json.dump(d, f)

def files(wd):
    """What of the pieces goes into the archive of a stopped film (storypics.save): the list and every raw drawing. They come back with the archive as they are."""
    return sorted(n for n in (os.listdir(wd) if os.path.isdir(wd) else []) if n == KEPT or re.fullmatch(r"piece_(?!picture_)\w+\.png", n))      # piece_picture_3.png is a whole picture that lay alone (storypics._keeper)

def new(ep):
    """Was a piece bought in this job?"""
    from whatifs import storypics as PICS
    return bool(PICS._count(ep).get("ordered"))

def had(st, wd):
    """{order: its line in the list} of what was ordered for this story already, whole or given up: known by the words of the order. One that is to be drawn once more (fallen) is not among them."""
    d = _list(wd)["orders"]; out = {}
    for o in needs(st):
        e = d.get(o["id"])
        if e and e["words"] == o["words"] and not e.get("redo") and (e.get("lost") or e.get("kept") or os.path.isfile(os.path.join(wd, e["file"]))): out[o["id"]] = e
    return out


# ------------------------------------------------------------------ the pieces: ordered, cut, checked, looked at
def _ask(ep):
    """One cheap look, as storypiece asks it: (system, words, [(mime, base64)])."""
    from whatifs import storypics as PICS
    from whatifs.models import ask_vision
    def ask(system, words, pictures):
        with cost_mark(PICS.MARK): return ask_vision(system, words, pictures, episode=ep)
    return ask

def _cut(todo, d, wd):
    """({piece: its cut file} of all these orders, {order: its faults by code}). All of them are cut together: a twin's cut may lay its figure's file anew on the same canvas."""
    P = _mods()[0]; out, bad = {}, {}; folder = os.path.join(wd, "pieces"); os.makedirs(folder, exist_ok=True); some = [(o, e) for o in todo if ((e := d["orders"].get(o["id"]) or {}).get("file") or e.get("kept")) and not e.get("lost")]
    for o, e in some:
        try: out.update({o["ids"][0]: p for p in (P.kept(e["kept"], folder) or {}).values()} if e.get("kept") else P.cut(os.path.join(wd, e["file"]), e.get("order") or o, folder))
        except Exception as x: bad[o["id"]] = [{"piece": "", "kind": "missing", "say": f"it could not be cut out: {scrub(x)[:120]}"}]
    for o, e in some:
        if o["id"] not in bad: bad[o["id"]] = list(P.check(e.get("order") or o, {i: out[i] for i in o["ids"] if i in out}) or []) + [{"piece": i, "kind": "missing", "say": f"{i} is not in the drawing"} for i in o["ids"] if i not in out]
    return out, bad

class _Buyer:
    """The orders of one film: at most two tries each and SECOND second ones in all, every one counted and paid through the film's own money (storypics.StandIn)."""
    def __init__(self, st, ep, wd, maker, sheets):
        from whatifs import storypics as PICS
        self.st, self.ep, self.wd, self.maker, self.sheets, self.PICS = st, ep, wd, maker, sheets, PICS; self.c = PICS._count(ep); self.d = _list(wd); self.cut, self.bad = {}, {}; self.c["piece"] = {**(self.c.get("piece") or {}), **had(st, wd)}

    def has(self, o): e = self.d["orders"].get(o["id"]) or {}; return bool(e.get("file") or e.get("kept")) and not e.get("lost") and e["words"] == o["words"]
    def words(self, o):
        """What it was really ordered with: the milder order after a refusal, and for a twin the ground on which its figure's drawing really stands (a figure whose ground lay in it is drawn again on another: storypiece.again)."""
        x = (self.d["orders"].get(o["id"]) or {}).get("order") or o
        if o["kind"] != "twin" or not (m := next((q for q in needs(self.st) if q["kind"] != "twin" and any(f"piece:{i}" in (o.get("refs") or ()) for i in q["ids"])), None)): return x
        g = (((self.d["orders"].get(m["id"]) or {}).get("order") or m).get("ground")) or x.get("ground"); say = getattr(_mods()[0], "_ground_words", None)
        return x if g == x.get("ground") or not say else dict(x, ground=g, words=x["words"].replace(say(x["ground"]), say(g)))

    def _refs(self, o):
        out = []
        for r in o.get("refs") or ():
            kind, _, i = str(r).partition(":"); h = next((q for q in orders(self.st) if q["kind"] != "place" and i in q["ids"]), None) if kind == "piece" else None
            p = self.sheets.get(i) if kind == "sheet" else os.path.join(self.wd, self.d["orders"][h["id"]]["file"] or "none") if h and self.has(h) else None
            if p and os.path.exists(p): out.append(p)
        return out

    def _buy(self, want):
        """{key: file} of [(key, words, reference pictures)]."""
        self.c["tried"] |= {("picture", k) for k, *_ in want if k.endswith("~2")}      # a second order is no first try: the money of all that has had none is left for it
        got = self.maker._all("pic_google", lambda x, p: self.maker._buy("pic_google", x[0], x[1], "png", refs=x[2], p=p), want); return {k: v[0] for k, v in got.items() if v and v[0]}

    def _there(self): return sorted(i for q in orders(self.st) if q["kind"] != "place" and self.has(q) for i in q["ids"])

    def _drawn(self, o):
        """The pieces this order draws, as their shots write them; of a twin the one it is a twin of."""
        out = []
        for k in o["shots"]:
            s = ST.shots(self.st)[k - 1].get("stage") or {}; by = {p["id"]: p for p in s.get("pieces") or ()}; mother = {t["id"]: t["of"] for t in s.get("twins") or ()}
            out += [by[m] for i, n in _named(self.st, k).items() if n in o["ids"] and (m := mother.get(i, i)) in by]
        return out

    def _figure(self, o):
        """The one figure this order draws, and nobody beside it; "" = there are two in it, or none."""
        who = {w for p in self._drawn(o) for w in re.split(r"[+,&\s]+", str(p.get("who") or "").upper()) if w}; return who.pop() if len(who) == 1 else ""

    def _turns(self, todo):
        """These orders in at most three turns, one after the other: the first drawing of each figure and all the things; each figure's second; the rest. A maker who does not want a figure says it at its second drawing (storypiece.refused): what else
        is needed of that figure must not be on its way and paid by then."""
        n, out, ids = {}, ([], [], []), {o["id"] for o in todo}
        for q in needs(self.st):
            if q["id"] not in ids and self.has(q): i = self._figure(q); n[i] = n.get(i, 0) + 1
        for o in todo: i = self._figure(o); out[min(2, n.get(i, 0)) if i else 0].append(o); n[i] = n.get(i, 0) + 1
        return [some for some in out if some]

    def _milder(self, o, why):
        """The one second order for o, in the words that hold what was wrong or what the maker refused (storypiece.again); None = there is none."""
        try: return _mods()[0].again(_clean(self.st), self.words(o), why, self._there())
        except Exception as e: log(f"Short {self.ep}: no second order for {o['id']} ({type(e).__name__}: {scrub(e)[:100]})", "WARN", self.ep); return None

    def _refused(self, o, why):
        """Asked at every refusal: is it the figure the maker refuses, not this one picture? Then nothing more is ordered of it in this film, and what is not there is given up. True = so it is."""
        try: no = _mods()[0].refused(_clean(self.st), self.words(o), why, self._there())
        except Exception as e: log(f"Short {self.ep}: NOT CHECKED: whether the figure of {o['id']} is refused ({type(e).__name__}: {scrub(e)[:100]})", "WARN", self.ep); return False
        if not no: return False
        self.d["off"] = sorted({*self.d["off"], *no["skip"], *(q["id"] for q in needs(self.st) if self._figure(q) == no["figure"])}); log(f"Short {self.ep}: {no['say']}", "WARN", self.ep)
        for q in needs(self.st):
            if q["id"] in no["skip"] and not self.has(q): self._lost(q, no["say"])
        return True

    def _lost(self, o, why):
        """This drawing cannot be had: written down and never ordered again. A person who only stands is cut from the sheet we have of him."""
        self.d["orders"][o["id"]] = {"words": o["words"], "file": "", "tries": 2, **({"kept": who} if (who := self._stands(o)) else {"lost": str(why)[:160]})}; self.c["piece"][o["id"]] = True

    def order(self, todo, wrong=None):
        """These orders bought and in the list; one that is faulty, or that the maker refused, once more in other words and under another key (a lost answer bars its first one). A person who stands and whom nobody will draw is cut from the sheet
        we have of him. What cannot be had is written down as lost and never ordered again; what the money did not hold, or a maker who is away, is open for the next try. Those that came."""
        return [o for some in self._turns(todo) for o in self._turn([o for o in some if o["id"] not in self.d["off"]], wrong or {})]

    def _turn(self, todo, wrong):
        from whatifs import drift as DR
        key = _key; two = {o["id"]: x for o in todo if wrong.get(o["id"]) and (x := self._milder(o, wrong[o["id"]]))}
        got = self._buy([(key(o) + "~2" * (o["id"] in two), x["words"], self._refs(x)) for o in todo if not wrong.get(o["id"]) or o["id"] in two for x in [two.get(o["id"]) or self.words(o)]]); got = {o["id"]: f for o in todo if (f := got.get(key(o) + "~2" * (o["id"] in two)))}; done = []
        for o in [o for o in todo if o["id"] not in got and (not wrong.get(o["id"]) or o["id"] in two)]:
            why = (self.c.get("why") or {}).get(("png", key(o) + "~2" * (o["id"] in two)), "")
            if not why or DR.away(why) or self._refused(o, why) or wrong.get(o["id"]): continue      # a faulty one whose second drawing is refused: the first is there and stays
            billed = "booked at" in why; self.d["again"] += billed      # a refusal that cost nothing takes no place among the second orders
            if x := self._milder(o, why) if not billed or self.d["again"] <= SECOND else None:
                if f := self._buy([(key(o) + "~2", x["words"], self._refs(x))]).get(key(o) + "~2"): got[o["id"]], two[o["id"]] = f, x; continue
            self._lost(o, f"the maker refused it: {why}")
        for o in todo:
            if not (f := got.get(o["id"])): continue
            e = self.d["orders"].get(o["id"]) or {}; n = int(e.get("tries") or 0) + 1; name = f"{key(o)}_{n}.png"; shutil.copyfile(f, os.path.join(self.wd, name)); self.maker.booked("image"); done.append(o); self.c["ordered"] = self.c.get("ordered", 0) + 1
            x = two.get(o["id"]) or (w if (w := self.words(o)) is not o else None); self.d["orders"][o["id"]] = {"words": o["words"], "file": name, "tries": n, **({"was": [e["file"], e.get("order")]} if e.get("file") else {}), **({"order": x} if x else {})}; self.c["piece"][o["id"]] = True
        _write(self.wd, self.d)
        if done:      # in Drive before anything else is done with them: a machine that is killed says nothing, and its disk is gone (25 Dec 2026)
            from whatifs import storypics as PICS
            PICS.save(self.st, self.ep, self.wd)
        return done

    def _stands(self, o):
        """The one kept person this order draws, when he only stands there: then his sheet's own drawing does. A sleeper is not shown standing."""
        p = next((p for p in self._drawn(o) if p.get("who")), None)
        return p["who"] if o["kind"] == "figure" and len(o["ids"]) == 1 and p and p["who"] in {c["id"] for c in ST.cast()} and not re.search(r"\b(?:s[ia]t\w*|l[iay]\w*ing|lies|sle[ep]\w*|kneel\w*|curl\w*|run\w*|jump\w*|crawl\w*|bend\w*|hold\w*|asleep)\b", p["what"], re.I) else ""

    def see(self, todo, eye=True):
        """{order: its faults} of these orders, all of the list cut anew first: by code, and with `eye` by one look, eight pieces at a time. A look that is out says nothing."""
        P = _mods()[0]; self.cut, self.bad = _cut([o for o in needs(self.st)], self.d, self.wd); out = {o["id"]: list(self.bad.get(o["id"]) or []) for o in todo}; parts, some = [], []; can = lambda o: self.has(o) and any(i in self.cut for i in o["ids"]); kin = lambda o: [q for q in needs(self.st) if q["kind"] != "twin" and any(f"piece:{i}" in (o.get("refs") or ()) for i in q["ids"])] if o["kind"] == "twin" else [o]      # a twin and its figure are looked at side by side
        for f in [f for f in needs(self.st) if f["kind"] != "twin" and can(f)] if eye else []:
            some_ = [f] + [o for o in todo if o["kind"] == "twin" and f in kin(o) and can(o)]
            if f not in todo and len(some_) == 1: continue
            if some and sum(len(q["ids"]) for q in some + some_) > A_LOOK: parts.append(some); some = []
            some = some + some_
        for part in parts + ([some] if some else []):
            try: boxes, faults = P.look({i: self.cut[i] for o in part for i in o["ids"] if i in self.cut}, [self.words(o) for o in part], _ask(self.ep))
            except Exception as e: log(f"Short {self.ep}: the look at {len(part)} cut drawings gave no answer ({type(e).__name__}: {scrub(e)[:120]}): they are used as code found them", "WARN", self.ep); continue
            self.d["boxes"].update(boxes or {})
            for o in [o for o in part if o in todo]: out[o["id"]] += [f for f in faults or [] if f.get("piece") in (*o["ids"], o["id"])]
        _write(self.wd, self.d); return out

    def second(self, wrong, eye=True):
        """The faulty ones once more while there is a second try left for them; the better of the two drawings stays."""
        may = [o for o in needs(self.st) if wrong.get(o["id"]) and self.has(o) and o["id"] not in self.d["off"] and int(self.d["orders"][o["id"]].get("tries") or 0) < 2][:max(0, SECOND - self.d["again"])]
        if not may: return
        boxes = dict(self.d["boxes"]); self.d["again"] += len(may); done = self.order(may, wrong); now = self.see(done, eye) if done else {}
        for o in done:
            e = self.d["orders"][o["id"]]; better = len(now[o["id"]]) < len(wrong[o["id"]])
            if not better and e.get("was"): e["file"], x = e["was"]; e.pop("order", None); e.update({"order": x} if x else {}); [self.d["boxes"].update({i: boxes[i]}) for i in o["ids"] if i in boxes]
            log(f"Short {self.ep}: {', '.join(o['ids'])} was drawn again ({wrong[o['id']][0]['say'][:80]}): {'the new drawing is taken' if better else 'it is no better, the first one stays'}", "INFO", self.ep)
        _write(self.wd, self.d)

def _made(st, ep, wd, by, todo):
    """These orders: bought, cut, checked, looked at, the faulty ones once more. A figure that is drawn a second time with another face is looked at before that is paid: its fault would be in both."""
    from whatifs import storypics as PICS
    who = {r.split(":", 1)[1] for o in todo for r in o.get("refs") or () if str(r).startswith("sheet:")}; old = had(st, wd); b = _Buyer(st, ep, wd, by[-1], PICS.sheets(dict(st, figures=[f for f in st["figures"] if f["id"] in who]), ep, wd, by) if who else {})
    redo = {o["id"]: [{"say": e["redo"]}] for o in todo if (e := b.d["orders"].get(o["id"]) or {}).get("redo")}; fresh = [o for o in todo if o["id"] not in old]; plain, twins = [o for o in fresh if o["kind"] != "twin"], [o for o in fresh if o["kind"] == "twin"]
    b.order(plain, redo); mothers = [o for o in plain if b.has(o) and any({f"piece:{i}" for i in o["ids"]} & set(t.get("refs") or ()) for t in twins)]
    if plain: b.second({i: f for i, f in b.see([o for o in plain if b.has(o)], eye=False).items() if f}, eye=False)
    if mothers: b.second({i: f for i, f in b.see(mothers).items() if f})
    b.order(twins, redo); blind = [o for o in todo if b.has(o) and (o in fresh or any(i not in b.d["boxes"] for i in o["ids"]))]; said = b.see(blind); b.second({o["id"]: said[o["id"]] for o in blind if o in fresh and o not in mothers and said[o["id"]]})
    b.cut, b.bad = _cut(needs(st), b.d, wd)
    for o in todo:
        e = b.d["orders"].get(o["id"]) or {}; e.pop("redo", None)
        if b.has(o) and (hard := b.bad.get(o["id"])) and all(any(f.get("piece") in (i, "", None, o["id"]) for f in hard) for i in o["ids"]): e["lost"] = hard[0]["say"][:120]      # what code found and a second try did not mend: no piece of it can be used
    _write(wd, b.d); _CUT.pop(wd, None)

_CUT = {}      # {the film's folder: {piece: its cut file}}: cut once a job
def _files(st, wd):
    if wd not in _CUT:
        d = _list(wd); cut, bad = _cut([o for o in needs(st) if o["id"] in had(st, wd)], d, wd)
        _CUT[wd] = {i: p for i, p in cut.items() if not any(f.get("piece") == i for some in bad.values() for f in some)}
    return _CUT[wd]

def _hand(st, k, all_): return _mods()[0].for_shot(st, k, all_)
def _named(st, k): return _hand(st, k, {i: i for o in orders(st) for i in o["ids"]})      # {a piece's own name in shot k: its name among the orders}

def _parts(st, k, wd):
    """({piece: its cut file}, {piece: where its nose, mouth, hands, foot and face are}) of shot k, under its own names."""
    return _hand(st, k, _files(st, wd)), _hand(st, k, _list(wd)["boxes"])

def pieces(st, ep, wd, by, shots=None):
    """Every loose piece of these shots (all of them), before a place is drawn. A shot that misses one afterwards is no stage any more (drop); one that misses a twin keeps the first drawing. Never raises."""
    want = [k for k in live(st) if not shots or k in shots]; todo = [o for o in needs(st) if set(want) & set(o["shots"])]
    if not want: return
    for k, why in homeless(st).items(): drop(st, k, why, ep, wd)      # before the first order
    want = [k for k in want if ST.staged(st, k)]; todo = [o for o in needs(st) if set(want) & set(o["shots"])]
    log(f"Short {ep}: the stages of the shots {', '.join(map(str, want))} need {len(todo)} drawings; the film's all need {n_pieces(st)}", "INFO", ep)
    try:
        if todo: _made(st, ep, wd, by, todo)
    except Exception as e: log(f"Short {ep}: its loose pieces could not be made ({type(e).__name__}: {scrub(e)[:160]})", "WARN", ep)
    for k in want:
        if ST.staged(st, k): _all_there(st, k, ep, wd)
    room(st, ep)

def _all_there(st, k, ep, wd):
    """Has shot k all it is laid from? A twin that is not there leaves with its moves; anything else drops the stage."""
    s = of(st, k)
    try: mine = set(_parts(st, k, wd)[0])
    except Exception as e: drop(st, k, f"its pieces could not be handed out: {scrub(e)[:100]}", ep, wd); return
    if lack := [p["id"] for p in s["pieces"] if not p.get("letters") and p["id"] not in mine]:
        name, d = _named(st, k), _list(wd)["orders"]; why = next((e["lost"] for o in needs(st) if {name.get(i) for i in lack} & set(o["ids"]) and (e := d.get(o["id"]) or {}).get("lost")), "")
        drop(st, k, f"no whole drawing of {', '.join(lack)}{': ' * bool(why)}{why}", ep, wd); return
    if away := [t["id"] for t in s["twins"] if t["id"] not in mine]:
        x = ST.shots(st)[k - 1]; x["set"], _n = _mods()[1].read(dict(s, twins=[t for t in s["twins"] if t["id"] not in away], do=[m for m in s["do"] if m.get("to") not in away])); x.pop("on", None); log(f"Short {ep}: shot {k} goes without {', '.join(away)}: the first drawing stays", "WARN", ep)

def room(st, ep):
    """The film's own money after shots fell back: a picture that was a place, or a clip that was none, is money the plan did not hold. It is let in when the month and the film's own ceiling hold it with all that is still to come. True = it is."""
    from whatifs import storypics as PICS, storyrun as STR
    c = PICS._count(ep)
    if not c["asked"]: return True
    need = PICS.rest_inr(st, c)
    if c["spent"] + need <= c["most"] + 0.01: return True
    try: ok, why = STR.rest(ep, need)
    except Exception as e: ok, why = False, scrub(e)
    if ok: c["most"] = c["spent"] + need
    else: log(f"Short {ep}: Rs {need:.0f} for what is still to come of it are not held by the money ({str(why)[:80]})", "WARN", ep)
    return ok


# ------------------------------------------------------------------ on its place, and the page of stills
def settle(st, ep, wd, pics, gone, secs=None, only=None, by=None):
    """The stages whose place is drawn (`pics`: {shot: (its file, ..)}) set on it: the numbers of what stands, hangs or is held, then one page of stills for four shots, and all that numbers can mend mended together, at most twice. A shot whose
    place could not be drawn (`gone`: {shot: why}, it leaves that list) or that cannot be laid is dropped. What no number mends is a fault, once a second eye sees it too: the drawing is ordered again (`by` = the makers; once), else the shot is
    dropped. The shots whose picture is still to be drawn after that. Never raises."""
    from whatifs import storypics as PICS, storytake as TK
    if not live(st): return []
    P, STG = _mods(); ln = ST.shots(st); d = _list(wd); open_ = {}; real = lambda k: float((secs or [x["seconds"] for x in ln])[k - 1])
    def out(k, why):
        c, own = PICS._count(ep), ST.base(st, k) == k; stood = [j for j in live(st) if j != k and ST.base(st, j) == k]; was = pics.pop(k, None) if own else None; drop(st, k, why, ep, wd)
        if own: c["picture"].pop(k, None); c["tried"].discard(("picture", k)); c["gone"].discard(("png", "pic_google", k))      # its own picture is another order than its place was
        if was and stood: pics[stood[0]] = c["picture"][stood[0]] = was      # they stand in the same place, and it is there
    for b in [k for k in gone if ST.staged(st, k)]:
        for k in [j for j in live(st) if ST.base(st, j) == b][::-1]: out(k, "its empty place could not be drawn")
        gone.pop(b)
    for k in live(st):
        x = ln[k - 1]
        if ST.base(st, k) not in pics: continue
        g = pics[ST.base(st, k)][0]
        try:
            key = f"{_mark(x)}|{PICS._print(g)}"; kept = d["set"].get(str(k)) or {}; f, box = _parts(st, k, wd); shot = lambda s, n=None, f=f, box=box, g=g, x=x, k=k: STG.stills(s, f, box, g, x["seconds"], real(k), n or _ts(real(k)))
            if x.get("set") and x.get("on") == key: continue
            if kept.get("of") == key: shot(kept["set"], [real(k) / 2]); x.update(set=kept["set"], on=key); continue
            try: s = P.place(of(st, k), f, box, g, lambda img, what: TK.found(img, what, ep)) or of(st, k)
            except Exception as e: s = of(st, k); log(f"Short {ep}: shot {k} stands where its paper says, its place was not measured ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
            open_[k] = [s, shot(s), shot, key]
        except Exception as e: out(k, f"it could not be laid: {type(e).__name__}: {scrub(e)[:100]}")
    look, bad = sorted(open_), {}
    for _turn in range(PASSES):
        faults = []
        for some in [look[i:i + A_PAGE] for i in range(0, len(look), A_PAGE)]:
            try: faults += [dict(f, second=round(float(f["second"]) * ln[f["shot"] - 1]["seconds"] / real(f["shot"]), 3)) if f.get("second") is not None else f for f in P.look_page({k: list(zip(_ts(real(k)), open_[k][1])) for k in some}, {k: open_[k][0] for k in some}, _ask(ep)) or [] if f.get("shot") in some]
            except Exception as e: log(f"Short {ep}: the page of stills of the shots {', '.join(map(str, some))} was not looked at ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
        look = [k for k in look if _nudged(open_[k], [f for f in faults if f["shot"] == k], k, ep, bad)]
    for k, (s, _p, _f, key) in open_.items(): ln[k - 1].update(set=s, on=key)
    if open_: _keep(st, wd)
    if bad and _anew(st, ep, wd, by, {k: (some, open_[k][1]) for k, some in bad.items()}, out): return settle(st, ep, wd, pics, gone, secs, only)      # without a maker: nothing is ordered a third time
    room(st, ep); return [k for k in ST.pictures(st) if k not in pics and k not in gone and (only is None or k in only)]

def _anew(st, ep, wd, by, bad, out):
    """What the page of stills named and no number mends (`bad`: {shot: (its faults, its stills)}), where a second eye sees it too: a fault of a drawing has it ordered once more, any other fault, or a second time, has the shot dropped (out). True =
    there are new drawings, to be set and looked at."""
    from PIL import Image
    from whatifs import storypics as PICS
    new_ = set()
    for k, (some, stills_) in sorted(bad.items()):
        if not ST.staged(st, k) or k in new_: continue      # one drawing in two shots is ordered once
        ims = [PICS._b64(Image.fromarray(a[:, :, 2::-1])) for a in stills_[:3]]; f = next((f for f in some if _eye(ep, f"{f.get('piece') or 'the picture'}: {f.get('say') or f['kind']}", ims, "of one shot")), None)
        if f is None: continue
        i = _named(st, k).get(f.get("piece")); o = next((o for o in needs(st) if i in o["ids"]), None); d = _list(wd); e = d["orders"].get(o["id"]) if o else None
        if by and e and f["kind"] in DRAWN and e.get("file") and int(e.get("tries") or 0) < 2 and d["again"] < SECOND and o["id"] not in d["off"]:
            js = {j for j in live(st) if j in o["shots"]}; new_ |= js; e["redo"] = str(f["say"])[:200]; d["again"] += 1; [d["set"].pop(str(j), None) for j in js]; _write(wd, d); [ST.shots(st)[j - 1].pop(c, None) for j in js for c in ("set", "on")]
        else: out(k, f"seen on its stills: {f.get('say') or f['kind']}")
    if new_: pieces(st, ep, wd, by, sorted(new_))
    return bool(new_)

def _keep(st, wd):
    d = _list(wd); d["set"].update({str(k): {"of": x["on"], "set": x["set"]} for k in live(st) for x in [ST.shots(st)[k - 1]] if x.get("set") and x.get("on")}); _write(wd, d)

def _ts(secs): return [round(t, 3) for t in (min(0.1, secs / 4), secs / 2, max(secs / 2, secs - 0.15))]

def _not(faults, notes):
    """Of these faults those of which storystage.mend says that no number mends them."""
    return [f for f in faults if any(re.match(rf"{re.escape(str(f.get('kind')))} {re.escape(str(f.get('piece') or '?'))}: not mended", str(n)) for n in notes or ())]

def _nudged(one, faults, k, ep, bad):
    """All faults of one shot mended by numbers, together: its stage and its stills are new. False = nothing was said, or no number helps. What stays unmended goes into `bad`: {shot: [fault]}."""
    if not faults: return False
    say = "; ".join(f"{f.get('kind')}: {f.get('say')}" for f in faults)[:200]
    try:
        s, notes = _mods()[1].mend(one[0], faults)
        if left := faults if s == one[0] else _not(faults, notes): bad.setdefault(k, []).extend(left)
        if s == one[0]: log(f"Short {ep}: shot {k}: {say}: no number mends it", "WARN", ep); return False
        now = one[2](s)
    except Exception as e: bad.setdefault(k, []).extend(faults); log(f"Short {ep}: shot {k}: {say}: not mended ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); return False
    one[0], one[1] = s, now; log(f"Short {ep}: shot {k}: {say}: mended by numbers ({'; '.join(map(str, notes or []))[:160]})", "INFO", ep); return True

def clips(st, ep):
    """A shot whose stage failed goes the old road, the whole of it: where a person acts in it, it is a clip, the first and the great ones before the others, while the month and the film's own ceiling hold it with all that is still to come. A person who only
    stands in a moved picture is a photograph, and a film of those is held."""
    if not on(): return
    ln = ST.shots(st)
    for k in sorted((k for k, x in enumerate(ln, 1) if x.get("unstaged") and "clip" not in x["unstaged"]), key=lambda k: (k != 1, not ln[k - 1]["hero"], k)):
        u = ln[k - 1]["unstaged"]; u["clip"] = True; u["clip"] = k in ST.filmed(st) and len(ST.filmed(st)) <= ST.most_clips() and room(st, ep)


# ------------------------------------------------------------------ the shot
def noted(st, ep):
    """Which shots were laid from pieces and why the others were not, on the film's row (column steps, key "stage"): a film that fell back to the old road is seen."""
    from whatifs import shorts2 as SH
    ln = ST.shots(st); fell = {str(k): (x.get("unstaged") or {}).get("why") or x["flat"] for k, x in enumerate(ln, 1) if x.get("stage") and (x.get("unstaged") or x.get("flat"))}; up = laid(st)
    if not on() or not any(x.get("stage") for x in ln): return
    SH._STEPS_SEEN.setdefault(str(ep), {})["stage"] = {"laid": up, **({"fell": fell} if fell else {})}
    if fell and not up: log(f"Short {ep}: NOT ONE of its {len(fell)} stages was laid, it is a film of the old road: {'; '.join(f'{k}: {w}' for k, w in fell.items())[:300]}", "WARN", ep)

def shown(st, k):
    """The staged shot whose laid picture shot k begins with: itself, or the one it goes on from; 0 = none."""
    return k if ST.staged(st, k) else b if ST.staged(st, b := ST.base(st, k)) else 0

def still(st, k, ground, out, wd):
    """The picture shot k is known by (its cover, the first picture a stranger sees, what a later shot goes on from): the stage in the middle of its shot, the first one after a second at the latest. The place itself when it cannot be laid."""
    import cv2
    try:
        f, box = _parts(st, k, wd); n = float(ST.shots(st)[k - 1]["seconds"]); im = _mods()[1].stills(of(st, k), f, box, ground, n, n, [min(1.0, n / 2) if k == 1 else n / 2])[0]; ok, raw = cv2.imencode(".png", im)
        if not ok: raise RuntimeError("not written")
        with open(out, "wb") as h: h.write(raw.tobytes())
        return out
    except Exception as e: log(f"the still of shot {k} was not laid ({type(e).__name__}: {scrub(e)[:120]})", "WARN"); return ground

def film(st, k, ground, secs, out, ep, wd, frame=""):
    """Shot k laid and moved by code, `secs` long and a little more, as every clip here (its paper is stretched with it); when that breaks, its laid picture moved by the camera."""
    from whatifs import storypics as PICS
    x = ST.shots(st)[k - 1]; x.pop("flat", None)
    try: f, box = _parts(st, k, wd); return _mods()[1].lay(of(st, k), f, box, ground, x["seconds"] * (secs + 0.1) / secs, secs + 0.1, out)
    except Exception as e: x["flat"] = f"it broke when it was laid: {type(e).__name__}: {scrub(e)[:100]}"; log(f"Short {ep}: shot {k} could not be laid, its picture is moved instead ({type(e).__name__}: {scrub(e)[:160]})", "WARN", ep); PICS.moved(frame or ground, out, secs + 0.1, k); return out

def graded(st, g):
    """How much stronger this film's colours were made (storygrade.film): a shot that is laid once more gets the same."""
    if live(st): st["graded"] = g

def heard(st):
    """The story with the sound of every move on its second: the one its line names, else its usual one where the paper has none near it (storystage.sounds). One that has no recording is left out. The paper's own main sound of a shot, the thud, the
    splash, is that of its deed: it lands on the strongest move, whatever second it was written at, for nothing else moves there. The story itself when nothing is laid."""
    if not on() or not live(st): return st
    from whatifs import storycam as CAM, storysound as SS
    there = SS.placed(); k = 0; two = copy.deepcopy(st)
    for b in two["beats"]:
        for i, x in enumerate(b["shots"], 1):
            k += 1; hits = b["sound"]["hits"]
            if not ST.staged(st, k): continue
            try:
                S_, mine = _mods()[1], [h for h in hits if h["shot"] == i]; ms = S_.sounds(of(st, k), x["seconds"]); n = CAM.main([h["what"] for h in mine]) if mine and ms else None
                if n is not None and CAM.kind(mine[n]["what"]) in ("jolt", "deed") and not mine[n].get("backwards") and not any(h["what"] in (SS.STOP, SS.GO) for h in mine) and all(abs(m["at"] - mine[n]["at"]) > NEAR_S for m in ms): mine[n]["at"] = round(float(ms[_first(ms)]["at"]), 3)
                hits += [{"what": m["sound"], "shot": i, "at": round(float(m["at"]), 3)} for m in S_.sounds(of(st, k), x["seconds"], [h["at"] for h in mine]) if m["sound"] in there]
            except Exception as e: log(f"the moves of shot {k} have no sound of their own ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    return two


NEAR_S = 0.15                      # a sound so near a move is that move's own (storystage.NEAR_S)
def _first(ms):
    """Which of a stage's sounds is that of its deed: something heavy that lands, else something sharp, else the first."""
    from whatifs import storycam as CAM
    n = CAM.main([m["sound"] for m in ms]); return n if n is not None else 0

def creep(st, k):
    """The camera of a laid shot whose paper names none, in the paper's words (storytake.moves); "" = the shot is not laid. By hand no camera ever stood quite still between two deeds; here a place that only breathes was counted as standing still (25 Dec
    2026: 37 per cent of a film, 7 of the one made by hand). Nearer, and away from it, in turn."""
    ks = laid(st); return "" if k not in ks else ("a slow push in", "a slow pull back")[ks.index(k) % 2]

def deed(st, k, secs):
    """The second of shot k, `secs` long in the film, on which its deed is heard; None = it is not laid, or nothing of it is a deed. It stands in the plan of the shots like that of a bought clip, and the shot's main sound is on it."""
    if k not in laid(st): return None
    from whatifs import storycam as CAM
    n = 0
    for b in heard(st)["beats"]:
        n += len(b["shots"])
        if k > n: continue
        i = k - n + len(b["shots"]); mine = [h for h in b["sound"]["hits"] if h["shot"] == i]; m = CAM.main([h["what"] for h in mine]); return None if m is None else round(mine[m]["at"] * secs / max(0.1, b["shots"][i - 1]["seconds"]), 3)

def pictured(shots):
    """The shots of a film's plan for its line map (learning.line_map): one that was laid is named by what it was made of ("3 loose pieces: drops, becomes"), so that the line the viewers left on, or stayed for, is told to the next story's
    writer and director with it (learning.teach_lines, storyshort.came_back)."""
    return [dict(s, type=f"{s['stage']} loose piece{'s' * (s['stage'] != 1)}: {', '.join(dict.fromkeys(s.get('moves') or ())) or 'no move'}") if s.get("stage") else s for s in shots]

LEAST = 3                          # so many marked lines before a move is counted
def told():
    """COUNTED OVER ALL our films of loose pieces: how often each move, and each number of pieces, stood under a line where the viewers left more than usual, and how often under one where they stayed. "" = too few."""
    by = {}
    for r in safe_rows("Line_Marks"):
        if r.get("mark") in ("lost", "held") and (m := re.fullmatch(r"(\d+ loose pieces?): (.*)", str(r.get("shot") or ""))):
            for x in (m[1], *m[2].split(", ")): by.setdefault(x, {"lost": 0, "held": 0})[r["mark"]] += 1
    got = sorted(((x, n) for x, n in by.items() if sum(n.values()) >= LEAST), key=lambda t: t[1]["lost"] - t[1]["held"])
    return "COUNTED OVER ALL our films of loose pieces, by the lines the viewers stayed for and those they left on (a hint, never a rule): " + "; ".join(f"{x}: stayed {n['held']}, left {n['lost']}" for x, n in got) if got else ""


# ------------------------------------------------------------------ the finished film: one blunt question, and what numbers can mend
BLUNT = "Watch it once with sound. What is truly broken or not understood? Give the second. If nothing, say so."      # with this one sentence a viewer found what every careful judge of ours, a list in his hand, had missed (25 Dec 2026): so no list stands before it
ANSWER = ' Answer with this JSON only: {"broken": [{"second": <the second of the film>, "say": "what is wrong there, one short sentence"}]}, an empty list when nothing is.'
SAID = 3                           # so many of the things he names are followed
KINDS = {"floats": "it stands or hangs where nothing holds it", "wrong_owner": "a foot, a hand or a thing belongs to somebody else's body", "covers_face": "it lies over a face", "covers_words": "it lies over the words", "out_of_picture": "it is outside the picture or cut by its edge",
         "too_small": "it is too small to be seen", "too_long": "it lasts too long or repeats", "sound_off": "its sound comes too early or too late", "missing": "something that is spoken of is not there", "cut_off": "its drawing lacks a part", "doubled": "it is there twice, or a part of it is",
         "ground_seen": "a coloured rim or ground is seen round it", "not_understood": "one does not understand what it does or why"}
DRAWN = ("cut_off", "doubled", "ground_seen", "wrong_owner")      # faults of a drawing: where no number mends them, a new drawing does
POINT = """A short animated film is laid together by code from loose drawings. A viewer said what is wrong in it. For each thing he said, name the ONE piece of that shot he means and the ONE kind of fault it is. The kinds:
@@KINDS@@
Answer with JSON only: {"faults": [{"n": <the number of what he said>, "piece": "its id, or empty when he means none of them", "kind": "one of the kinds, or empty when none fits"}]}"""

def asked_inr():
    """What the blunt question costs a film at the most: asked twice, each time one small question whom it means, and one second eye before a paid mend."""
    from whatifs import filmjudge as FJ, models as M, storyrun as STR
    s_ = M.prices("sonnet"); return round(2 * FJ._look_inr() + 2 * (2500 * float(s_["in"]) + 300 * float(s_["out"])) / 1e6 * S("USD_INR", float) + STR.look_inr(), 2)

def blunt(path, ep, wd):
    """[(second, what is wrong)] of the finished film, at most SAID, from one viewer who is given no list. [] = nothing, or nobody answered: it holds nothing."""
    from whatifs import core, models as M, stranger as STRG
    try:
        small = path if core.FAKE else STRG.small_copy(path, os.path.join(wd, f"{ep}_blunt.mp4")); a = M.ask_video(BLUNT + ANSWER, "The video is attached.", small, episode=ep, role="gem_pro", fake={"broken": []}, max_tokens=STRG.ANSWER, think=STRG.THINK)
        if not isinstance(a, dict) or not isinstance(a.get("broken"), list): log(f"Short {ep}: NOT CHECKED: the blunt question got no answer", "WARN", ep); return []
        out = [(float(x["second"]), ST._t(x.get("say"), 200)) for x in a["broken"] if isinstance(x, dict) and re.fullmatch(r"\d+(\.\d+)?", str(x.get("second"))) and ST._t(x.get("say"))][:SAID]
        log(f"Short {ep}: asked bluntly what is broken: {'; '.join(f'{t:g} s: {w}' for t, w in out) or 'nothing'}", "INFO", ep); return out
    except Exception as e: log(f"Short {ep}: NOT CHECKED: the blunt question failed ({scrub(e)[:120]})", "WARN", ep); return []

def _spoken(st, k):
    n = 0
    for b in st["beats"]:
        n += len(b["shots"])
        if k <= n: return " / ".join(l["say"] for l in b["lines"]) or "nobody speaks"

def pointed(st, pl, said, ep):
    """What was said of the film, in the words of its stages: ({shot: [fault]}, [(shot, second in it, what was said)] of the shots that are not laid)."""
    from whatifs.models import ask
    mine, others, out = [], [], {}
    for t, w in said:
        if k := next((k for k, x in enumerate(pl["shots"], 1) if float(x["start"]) - 1e-6 <= t < float(x["end"])), 0): (mine if ST.staged(st, k) else others).append((k, t - float(pl["shots"][k - 1]["start"]), w))
    if not mine: return out, others
    show = "\n\n".join(f"{n}. In shot {k}, second {t:.1f} of it, he said: \"{w}\"\nTHE SHOT: {json.dumps(of(st, k), separators=(',', ':'))}\nWHAT IS SPOKEN: {_spoken(st, k)}" for n, (k, t, w) in enumerate(mine, 1))
    try:
        for a in ask("story_view", POINT.replace("@@KINDS@@", "\n".join(f"- {k}: {v}" for k, v in KINDS.items())), show, max_tokens=800, temperature=0.0, episode=ep)["faults"]:
            k, t, w = mine[int(a["n"]) - 1]; x = pl["shots"][k - 1]; i = str(a.get("piece") or "").upper()
            if a.get("kind") in KINDS: out.setdefault(k, []).append({"shot": k, "piece": i if i in {p["id"] for p in of(st, k)["pieces"] + of(st, k)["twins"]} else "", "kind": a["kind"], "second": round(t * ST.shots(st)[k - 1]["seconds"] / max(0.1, float(x["end"]) - float(x["start"])), 3), "say": w})
    except Exception as e: log(f"Short {ep}: nobody said which piece is meant ({scrub(e)[:120]})", "WARN", ep)
    return out, others

def by_numbers(st, faults, ep):
    """({shot: its stage with other numbers}, {shot: the faults that no number mends}), all these faults together."""
    out, left = {}, {}
    for k, some in faults.items():
        try: s, notes = _mods()[1].mend(of(st, k), some)
        except Exception as e: s, notes = of(st, k), []; log(f"Short {ep}: shot {k} was not mended ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)
        if s != of(st, k): out[k] = s
        if no := some if k not in out else _not(some, notes): left[k] = no
    return out, left

STANDING = re.compile(r"nothing (?:at all )?moves")      # storyrun.seen's words for a film that stands still
GAP_S, STIRS = 0.7, 2              # so long nothing may move by itself in a shot that is laid, before something is given to do; so often in one shot
def stirred(st, made, pl, new_, ep):
    """`new_` and, where the finished film stands still too long, the stages in which nothing moves for a while with something to do there: whoever is in it leans a little, there and back, or the smallest thing trembles. Stillness that is
    ordered stays."""
    from whatifs import filmjudge as FJ, storycam as CAM
    try: ms = [(i / 10, x) for i, x in enumerate(FJ.changes(made["path"]), 1) if x >= 1.0]; by = {round(t, 1) for t, p, _b in CAM.moves(made["path"]) if p >= CAM.NONE}; ms = [t for t, _x in ms if {round(t - 0.1, 1), round(t, 1), round(t + 0.1, 1)} & by]      # it moves where both rulers of the gate say so
    except Exception as e: log(f"Short {ep}: NOT CHECKED: where it stands still was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); return new_
    out = dict(new_)
    for k in laid(st):
        x = pl["shots"][k - 1]; a, b = float(x["start"]), float(x["end"]); ps = [p for p in of(st, k)["pieces"] if not p.get("letters")]
        if not ps or any(min(b, q) - max(a, p) > 0.1 for p, q in made.get("still") or []): continue
        on_ = [a] + [t for t in ms if a < t < b] + [b]; gaps = sorted(((q - p, p) for p, q in zip(on_, on_[1:]) if q - p >= GAP_S), reverse=True)[:STIRS]; r = ST.shots(st)[k - 1]["seconds"] / max(0.1, b - a)
        if not gaps: continue
        who = next((p for p in ps if p.get("who")), None) or min(ps, key=lambda p: p["tall"]); s = copy.deepcopy(out.get(k) or of(st, k)); side = "right" if who["x"] < 0.5 else "left"
        for n, t in gaps:
            at = round((t - a + 0.1) * r, 3); s["do"] += [{"who": who["id"], "do": "leans", "to": side, "by": 7, "at": at}, {"who": who["id"], "do": "leans", "to": "back", "at": round(at + min(0.7, n / 2) * r, 3)}] if who.get("who") else [{"who": who["id"], "do": "shakes", "secs": round(min(0.8, n - 0.1), 2), "at": at}]
        try: s["do"].sort(key=lambda d: d["at"]); s, _n = _mods()[1].read(s)
        except Exception as e: log(f"Short {ep}: shot {k} was not given more to do ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); continue
        out[k] = s; log(f"Short {ep}: shot {k} stood still for {', '.join(f'{n:.1f} s' for n, _t in gaps)}: {who['id']} moves there now", "INFO", ep)
    return out

def laid_again(st, new_, v, pl, got, made, rec, ep, wd):
    """(the film once more with these stages in it, how to put the first one back): its clock has its rests again, only these shots are laid, and it is put together. Nothing is bought. (None, None) = it could not be, and all is as it was."""
    from whatifs import storycut as CUT, storygrade as GRADE, storypics as PICS, storyrun as STR
    ln = ST.shots(st); old = {k: dict(ln[k - 1]) for k in new_}; were = list(got["clips"]); back = STR.first_kept(made, v, pl, rec, ep, wd)
    def undo():
        for k, x in old.items(): ln[k - 1].clear(); ln[k - 1].update(x)
        got["clips"] = were; back()
    try:
        have = PICS._count(ep)["picture"] or PICS.paid(st, v["secs"], wd)[0]; CUT.whole(v, pl, wd); p = lambda k, more="": os.path.join(wd, f"c{k - 1}{more}.mp4"); got["clips"] = [p(k, "_laid") if os.path.exists(p(k, "_laid")) else p(k) for k in range(1, len(ln) + 1)]
        for k, s in new_.items():
            ln[k - 1]["set"] = s; film(st, k, have[ST.base(st, k)][0], v["secs"][k - 1], p(k), ep, wd, got["pictures"][k - 1])
            if (g := float(st.get("graded") or 1)) >= 1.05: os.replace(GRADE.shot(p(k), GRADE.table(g, os.path.join(wd, "grade.cube")), os.path.join(wd, "graded.mp4")), p(k))
        STR._tight(st, v, pl, got, rec, ep, wd); return STR.film(st, v, pl, got, ep, wd), undo
    except Exception as e: log(f"Short {ep}: the film could not be laid again ({type(e).__name__}: {scrub(e)[:160]}): it stays as it was", "WARN", ep); undo(); return None, None

def watched(st, made, gf, v, pl, got, rec, ep, wd):
    """The finished film is asked about bluntly; all that numbers can mend is mended in one pass, and it is asked about again; at most PASSES times, and nothing is bought. (the film, its gate, what only a new drawing or a new clip would mend, for the
    one paid mend: {"wrong", "said", "at"}, or None). It holds nothing."""
    from whatifs import shorts2 as SH, storyrun as STR
    left = None
    if not on(): return made, gf, left
    for _turn in range(PASSES):
        said = blunt(made["path"], ep, wd); faults, others = pointed(st, pl, said, ep) if said else ({}, []); new_, no = by_numbers(st, faults, ep); left = _to_pay(st, pl, no, others) or left; room_ = SH.time_left_min()
        if any(what == "story_film" and STANDING.search(str(why)) for what, why in gf.get("failed") or []): new_ = stirred(st, made, pl, new_, ep)      # a film that stands still is mended in the same pass, and refused only when it still does
        if not new_ or room_ is not None and room_ < TIME_MIN: break
        film2, undo = laid_again(st, new_, v, pl, got, made, rec, ep, wd)
        if not film2: break
        g = STR.file_gate(film2, v, rec, ep) if gf["ok"] else STR.judged(film2, st, v, pl, rec, ep, wd)      # the stranger who understood it is not asked again
        if gf["ok"] and not g["ok"]: log(f"Short {ep}: mended by numbers it no longer passes its checks: the film before it stays", "WARN", ep); undo(); break
        log(f"Short {ep}: the shots {', '.join(map(str, sorted(new_)))} were mended by numbers after the film was seen", "INFO", ep); made, gf = film2, dict(g, **{c: gf[c] for c in ("lost", "eye") if c in gf}) if gf["ok"] else g; _keep(st, wd); noted(st, ep)
    return made, gf, left

def _to_pay(st, pl, faults, others):
    """The ONE thing that is paid for of what no number helps, the earliest in the film: a new drawing of the piece, a new clip, or, where a laid shot is wrong in any other way, its own picture instead (fallen). None = nothing."""
    from whatifs import storyview as VIEW
    for k, some in sorted(faults.items()):
        for f in some:
            if f["kind"] in DRAWN and f["piece"]: return {"wrong": {("piece", k): {"id": f["piece"], "draw": f["say"], "faults": []}}, "said": f"shot {k}: {f['say']}"[:160] + ": that alone was drawn anew", "at": (k, f["second"], f["say"])}
    for k, t, w in sorted([*others, *((k, f["second"] or 0.0, f["say"]) for k, some in faults.items() for f in some)]):
        if x := ("picture", k) if k in faults else VIEW.piece(st, pl, k): return {"wrong": {x: {"draw": f"Seen clearly this time, and not as before ({w.rstrip('. ')[:140]})", "faults": []}}, "said": f"shot {k}: {w}"[:160] + ": that alone was made anew", "at": (k, t, w)}
    return None

SURE = 'A viewer said of an animated film: "{say}" You see three moments {when}, in their order. Is it truly so, and would it make a viewer stop or not understand? Answer with JSON only: {{"true": true or false, "why": "a few words"}}'
def _eye(ep, say, ims, when):
    """A second eye on what one look said: is it so? None = nobody answers."""
    try: a = _ask(ep)("You are the last eye on an animated film. You are fair: you neither excuse a fault nor invent one. Answer with JSON only.", SURE.format(say=say.replace('"', "'"), when=when), ims); yes = isinstance(a, dict) and a.get("true") is True
    except Exception as e: log(f"Short {ep}: NOT CHECKED: nobody looked a second time at '{say[:80]}' ({scrub(e)[:100]})", "WARN", ep); return None
    log(f"Short {ep}: a second eye on '{say[:80]}': {'yes, it is so' if yes else 'no'}", "INFO", ep); return yes

def sure(made, pl, at, ep, wd):
    """Does a second eye see it too? A paid mend is not begun for what one viewer said alone. False when nobody answers."""
    import subprocess
    from PIL import Image
    from whatifs import storypics as PICS
    k, t, say = at; x = pl["shots"][k - 1]; mid = float(x["start"]) + min(max(0.0, t), float(x["end"]) - float(x["start"])); ims = []
    try:
        for i, d in enumerate((-0.3, 0.0, 0.3)):
            p = os.path.join(wd, f"sure_{i}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(max(0.0, mid + d), made['seconds'] - 0.1):.2f}", "-i", made["path"], "-frames:v", "1", p], check=True, timeout=120)
            with Image.open(p) as im: ims.append(PICS._b64(im, 768))
        return bool(_eye(ep, say, ims, "of it round that second"))
    except Exception as e: log(f"Short {ep}: nobody looked a second time at '{say[:80]}' ({scrub(e)[:100]}): nothing is paid for it", "WARN", ep); return False

SECONDS = re.compile(r"\b(\d+(?:\.\d+)?) ?s(?:ec(?:ond)?s?)?\b|\bsecond (\d+(?:\.\d+)?)", re.I)
def judge_said(st, v, pl, got, made, why, rec, ep, wd):
    """The film judge said no (storyrun.again): when he means a shot that is laid and numbers mend it, the film laid again; else None, and the one paid mend is asked."""
    from whatifs import storyrun as STR
    if not on() or not live(st): return None
    try:
        faults, _o = pointed(st, pl, [(float(a or b), str(why)[:200]) for a, b in SECONDS.findall(str(why))][:SAID], ep); new_, _no = by_numbers(st, faults, ep)
        if not new_: return None
        film2, undo = laid_again(st, new_, v, pl, got, made, rec, ep, wd)
        if film2 and STR.file_gate(film2, v, rec, ep)["ok"]: return film2
        if film2: undo()
    except Exception as e: log(f"Short {ep}: what the film judge said was not mended by numbers ({scrub(e)[:120]})", "WARN", ep)
    return None

def fallen(st, wrong, wd, ep):
    """Before the one paid mend (storypics.once_more): a piece that is wrong is ordered again, its fault first; a laid shot that is wrong in any other way shows its own picture."""
    for (what, k), x in list((wrong or {}).items()):
        if what == "piece":
            wrong.pop((what, k)); d = _list(wd); i = _named(st, k).get(x["id"]); o = next((o for o in needs(st) if i in o["ids"]), None)
            if o and o["id"] in d["orders"]: d["orders"][o["id"]]["redo"] = x["draw"]; _write(wd, d)
        elif ST.staged(st, k): drop(st, k, f"seen in the finished film: {x.get('draw') or ''}", ep, wd)


# ------------------------------------------------------------------ the free run: a whole film of pieces with no key and no money
def fake_drawing(path, w, h, words):
    """Offline: what a maker would bring for an order of loose pieces: as many figures as it names, each in its own part, on its flat ground; a twin is the same one with an open mouth."""
    from PIL import Image, ImageDraw
    from whatifs import storypiece as P
    n = next((i for i, t in ((4, "exactly FOUR"), (3, "exactly THREE"), (2, "exactly TWO")) if t in words), 1); im = Image.new("RGB", (w, h), re.search(r"THE GROUND: [^,]*, (#[0-9A-F]{6})", words)[1]); d = ImageDraw.Draw(im); person = bool(re.search(r"\barms?\b|^Change the reference picture", words)); cut_ = "LOWER edge" in words or "cut off straight at its lower end" in words
    for i, (l, t, r, b) in enumerate(P.cells(n)):
        x, y, a, c = (l + r) / 2 * w, t * h, (r - l) * w, (b - t) * h; u = min(a, 0.6 * c); low = h if cut_ and n == 1 else y + 0.90 * c; skin, coat = (224, 172, 140), ((168, 72, 40), (196, 150, 90), (150, 96, 60), (206, 120, 70))[i]
        if not person: d.ellipse((x - 0.36 * u, y + 0.5 * c - 0.36 * u, x + 0.36 * u, y + 0.5 * c + 0.36 * u), fill=coat, outline=(60, 40, 30), width=6); continue
        d.rectangle((x - 0.17 * u, y + 0.42 * c, x + 0.17 * u, low), fill=coat); d.rectangle((x - 0.27 * u, y + 0.44 * c, x + 0.27 * u, y + 0.52 * c), fill=coat); d.ellipse((x - 0.24 * u, y + 0.10 * c, x + 0.24 * u, y + 0.10 * c + 0.56 * u), fill=skin, outline=(70, 45, 35), width=6)
        for e in (-0.1, 0.1): d.ellipse((x + (e - 0.045) * u, y + 0.10 * c + 0.18 * u, x + (e + 0.045) * u, y + 0.10 * c + 0.27 * u), fill=(30, 26, 24))
        m = 0.16 if words.startswith("Change the reference picture") else 0.02; d.ellipse((x - 0.1 * u, y + 0.10 * c + 0.33 * u, x + 0.1 * u, y + 0.10 * c + (0.35 + m) * u), fill=(120, 30, 34))
    im.save(path); return path

def fake_stages(beats, most=6):
    """Offline: the beats as a director hands them in who was asked for pieces: whoever stands in the picture, a ball that falls, a face that changes."""
    n = 0
    for x in [x for b in beats for x in b["shots"]]:
        if n >= most or not x.get("figures") or x.get("take") or x.get("same"): continue
        i, left = x["figures"][0], n % 2 == 0; n += 1; s = {"pieces": [{"id": i, "who": i, "what": "stands and looks at us, both arms hang down", "on": "floor", "x": 0.36 if left else 0.62, "y": 0.9, "tall": 0.62, "eyes": "wide open", "mouth": "closed", "hands": "both empty", "feet": "both on the floor"},
            {"id": "BALL", "what": "one round red ball", "on": "floor", "x": 0.74 if left else 0.24, "y": 0.92, "tall": 0.13}], "twins": [{"id": i + "2", "of": i, "only": "the mouth is wide open"}], "do": [{"who": "BALL", "do": "drops", "at": 0.4}, {"who": i, "do": "becomes", "to": i + "2", "at": 0.8}]}; x["stage"] = s
    return beats
