"""THE WAY OUT OF EVERY WAIT (cell WAY_OUT_ON): a painted film whose scenes are refused helps itself, in a fixed number of visits, and nobody has to. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. A film stopped by the brake, or refused in every way, waited until somebody wrote its orders otherwise; this channel is to run for years alone. Now, the cheapest first: (a) the refused scenes get
# their deed written anew, once, by one who sees the painting and hears what the judge said (anew); (b) the next maker on the list MOVERS takes what the machine left (whatifs/movers.py hands it over inside the
# ordering; makers() only says whether one is still to come); (c) a scene that then has no clip, and that no neighbour can tell, is held: its own painting in hard cuts, the program's camera moving over it and
# rain where rain is painted, nothing in it bent (hold). Then the verdict: a film whose first minute, great deeds and share move goes out; another one is given up with its reason, everything paid for it kept
# (comicfilm._given_up), and comes back by itself only when its orders are written otherwise or another maker stands on the list (sign).
from __future__ import annotations
import copy, hashlib, json, os, re

from whatifs.core import S, log, scrub

MARK = "\nREFUSED\n"
MOST = 48                    # so many refused scenes are written anew, what may not stand first
EASY = 0.75                  # the slowest a neighbour's clip may play before its scene is asked for once more; it is let pass down to paintalive.SLOWEST
WHOLE, NEAR, ACROSS = [1.0, 1.07], [1.42, 1.52], [1.26, 1.14]      # the three looks at a held painting: all of it, near to the one it is about, back over the other side

SYSTEM = "You are the animation director of a hand-drawn film. A machine that makes a painting move has failed at some scenes, and you give each of them another deed it can do well. Answer with JSON only."
ASK = """Each numbered picture is a finished painting: the start of one shot of up to five seconds. For each number REFUSED says who is in the painting, what the narrator says over it ("words"), what the machine was told to do ("asked"), and what went wrong in its clips ("failed").
Write for each number another deed: not the old one in other words, but one the machine can do from this pose, that still tells the words.
"acts": who does it, counted from 1 in "people"; 0 when a thing or the weather acts and the people only stand.
"deed": beginning with the verb and going on from the painted pose, as in "leans back and pulls the rope tight with both hands". ONE movement of one body, or of one thing, with weight, clear from far, done within four seconds, inside the picture from start to end.
Learn from what failed. Somebody came in, vanished or changed: the deed stays with one person in the middle, who passes nobody and turns to nobody. Clothes, hair or a face changed: no turn of the head or the body, only arms, a lean, a step forward. A thing appeared: use only what is painted. Too little moved: a larger movement of the arms and the upper body, or cloth, smoke, fire or water that is painted there.
Say what is there, not what is not. One person is he, she or it. No names, no seconds, no camera.
Answer: {"rows": [{"n": 1, "acts": 1, "deed": "..."}]}, one entry for every number."""


def on():
    try: return bool(S("WAY_OUT_ON", bool))      # named here by its word: the plan guard looks for a caller
    except Exception: return False


def of(painted):
    """Does this film take the way out? Every one that is told by flowing scenes; one of the older kinds ends as before."""
    from whatifs import flowplan as FP, paintalive as PA
    return on() and any(FP.flows(x) for _i, _j, x in PA.views((painted or {}).get("plans")))


def _list():
    try:
        from whatifs import movers as MV
        return list(MV.list_())
    except Exception: return []


def makers(p):
    """The makers behind the month's machine that can still be asked for this film (movers.able: listed, its key here, its door open, its own brake not fallen) and that may still have something of it (makers_done, written by
    paintalive.order): while one is there the brake does not stop it. None on the list = none."""
    try:
        from whatifs import movers as MV
        return [n for n in MV.able(p) if n not in (p.get("makers_done") or ())]
    except Exception: return []


def shut(p):
    """The makers on the list that could not be asked when this film was given up (no key, the month's door shut): it comes back once one of them can (comicfilm._its_turn_again)."""
    try:
        from whatifs import movers as MV
        can = MV.able(p); return [n for n in MV.paid(p) if n not in can]
    except Exception: return []


def sign():
    """How a film's movement is made now: how its orders are written, and by whom it can be made. Another mark brings back a film that was given up."""
    from whatifs import lookfirst as LF
    return "|".join([LF.sign(), *_list()])


# ------------------------------------------------------------------ (a) written anew
def most_inr(n):
    """The most that writing so many scenes anew can cost: one look at their paintings, the letter at its longest."""
    from whatifs import lookfirst as LF, viewer as VW
    return VW.look_inr(-(-n // LF.PER_SHEET), len(SYSTEM) + len(ASK) + 1100 * n) if n else 0.0


def _refused(p, script, wd, known):
    """The refused scenes that can be written anew: the machine said no in some way, no clip came, the painting is its scene's and somebody has looked at it."""
    from whatifs import flowplan as FP, lookfirst as LF, paintalive as PA
    painted = script["painted"]; plans = copy.deepcopy(PA.bared(painted.get("plans"))); PA.lay(plans, known); seen = LF._known(wd); no = known.get("refused") or {}; out = {}
    lines = script.get("lines") or []; text = lambda n: str((lines[n - 1].get("say") or lines[n - 1].get("text") or "") if isinstance(lines[n - 1], dict) else "") if isinstance(n, int) and 0 < n <= len(lines) else ""
    must = PA.standing(painted, known, lines)
    for i, _j, x in PA.views(plans):
        name = PA.name_of(x); key = "v" + hashlib.sha256(name.encode()).hexdigest()[:10]; pic = os.path.join(wd, f"fields/alive_{key}.png")
        if key not in no or not FP.flows(x) or PA.moving(x) or name in (known.get("wrong") or {}) or not isinstance(seen.get(key), dict) or not os.path.isfile(pic): continue
        shot = (painted.get("shots") or [])[i]
        out[name] = {"key": key, "pic": pic, "shot": shot, "old": seen[key]["seen"], "why": no[key], "words": " ".join(text(n) for n in shot.get("lines") or []), "first": name in must}
    return sorted(out.values(), key=lambda r: not r["first"])[:MOST]


def question(rows):
    """What the writer hears of each scene. The paintings go with it, numbered in the same order."""
    def told(n, r):
        o = r["old"]; who = [f"{x['looks']}{', ' + x['at'] if x['at'] else ''}" for x in o["people"]]
        return json.dumps({"n": n, "people": who, "words": r["words"][:260], "asked": o["deed"], "failed": " ".join(str(r["why"]).split())[:160]})
    return ASK + "\n" + MARK + "\n".join(told(n + 1, r) for n, r in enumerate(rows))


def anew(p, script, wd, known, ask=None):
    """Once a film: the deeds of its refused scenes are written anew and every way of asking for them is open again. True = there is something new to ask for. Never raises, and never a second time."""
    from whatifs import comicfilm as CF, lookfirst as LF, packaging as PKG, paintalive as PA, setfilm as SF
    if p.get("anew") or not LF.on(): return False
    try:
        rows = _refused(p, script, wd, known)
        if not rows: return False
        if not CF._fits(p, most_inr(len(rows)), "pictures"): log(f"comic film {p['id']}: its {len(rows)} refused scenes are not written anew: no room under the film's stop", "WARN", p["id"]); return False
        p["anew"] = LF.sign(); CF._keep(p)      # before the question goes out: a killed job does not ask twice
        got = (ask or PA._ask_one)(SYSTEM, question(rows), PA.pages([r["pic"] for r in rows], LF.TILE, LF.PER_SHEET), p["id"]); new = {}
        for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
            if not isinstance(r, dict) or not str(r.get("n") or "").strip().isdigit() or not 0 < int(r["n"]) <= len(rows): continue
            q = rows[int(r["n"]) - 1]; one = LF.parse({"rows": [{**q["old"], "n": 1, "acts": r.get("acts"), "deed": r.get("deed")}]}, [q], (script["painted"].get("flow") or {}).get("people") or []).get(q["key"])
            if one and one["deed"] != q["old"]["deed"] and not LF.away(one) and not PKG.ad_risk(LF.words(one, q["shot"])): new[q["key"]] = one
        if not new: log(f"comic film {p['id']}: nothing usable came back for its {len(rows)} refused scenes", "WARN", p["id"]); return False
        seen = LF._known(wd)
        for k, one in new.items(): seen[k] = {**seen[k], "seen": one}
        with open(os.path.join(wd, LF.FILE), "w", encoding="utf-8", newline="\n") as f: json.dump(seen, f)
        w = known.get("ways") or {}; known["ways"] = {**({k: n for k, n in w.items() if k != "by"} if w.get("by") == LF.sign() else {}), **dict.fromkeys(new, 0), "by": LF.sign()}
        p.pop("alive_brake", None); p.pop("alive_brakes", None); p["other_asked"] = False      # the next makers may be asked anew too; no scene is bought a third time (paintalive.buyable)
        names = [c[k] for g in ("pics", "views") for c in (known.get(g) or {}).values() for k in ("pic", "still") if c.get(k)] + [LF.FILE]
        SF._store(p, "alive", wd, [z for z in dict.fromkeys(names) if os.path.isfile(os.path.join(wd, z))], {"alive": known}); CF._keep(p)
        log(f"comic film {p['id']}: {len(new)} of its {len(rows)} refused scenes are told anew, once", "INFO", p["id"]); return True
    except Exception as e:
        log(f"comic film {p['id']}: its refused scenes were not told anew ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); return False


# ------------------------------------------------------------------ (c) held, and the verdict
def _gap(x, have):
    """(the seconds a view's own clip carries, those nothing carries), its clips and its neighbours' laid."""
    from whatifs import paintalive as PA
    secs, c = float(x.get("secs") or 0), PA._clip(x, have)
    if x.get("cover") or x.get("grave"): return secs, 0.0
    gap = secs if c is None else max(0.0, c["end"] - c["len"]) / c["speed"]
    return (secs - gap, gap) if gap > 0.05 else (secs, 0.0)


def _have(known): return {c["pic"]: c for g in ("pics", "views") for c in (known.get(g) or {}).values()}


def verdict(painted, known, lines=(), wd=""):
    """{"why": "" or why this film does not go out, "lack": the scenes of its first minute and its great deeds without a clip of their own, "held": {the views that are held: where to look, and whether it
    rains}}. It goes out when its share of scenes has clips of its own, everything in its first minute and every great deed moves (its climax by its own clip, the others by their neighbour's at least), and no
    scene shows other people than its own."""
    from whatifs import paintalive as PA
    P = copy.deepcopy(painted.get("plans") or []); fields = {str(f["pic"]): f for f in (painted.get("fields") or {}).values() if isinstance(f, dict) and f.get("pic")}
    for _i, _j, x in PA.views(P): x.pop("flow_was", None)
    PA.lay(P, known); PA.cover(P, known); have = _have(known); s = PA.share(painted.get("plans"), known); early, great, wrong, held, lack = 0, 0, 0, {}, []
    for x, marks, early_ in _weighed(painted, P, lines):
        gap, name, own = _gap(x, have)[1], PA.name_of(x), PA.moving(x)
        if (early_ or marks) and not own: lack.append(name)
        if "climax" in marks and not own: great += 1
        elif not gap: continue
        elif early_: early += 1
        elif marks: great += 1
        elif name in (known.get("wrong") or {}): wrong += 1
        else:
            f = fields.get(str(((x.get("was") or x.get("layers") or [{}])[0] or {}).get("pic"))) or {}; a = f.get("face") or [.5, .42]; b = f.get("face2") or a
            held[name] = {"at": [round((float(a[0]) + float(b[0])) / 2, 3), round((float(a[1]) + float(b[1])) / 2, 3)], **({"rain": True} if _rains(wd, name) else {})}
    n = lambda k, one, many: f"{k} {one if k == 1 else many}"
    why = f"only {s:.0%} of its scenes move" if s < PA.MOVING_LEAST else n(early, "scene of its first minute does not move", "scenes of its first minute do not move") if early else \
          n(great, "of its great deeds does not move", "of its great deeds do not move") if great else n(wrong, "painting shows other people than its scene", "paintings show other people than their scenes") if wrong else ""
    return {"why": why, "lack": lack, "held": held}


GREAT = ("climax", "strike", "moment")      # what a line carries where the story is at its height
def _weighed(painted, plans, lines):
    """Every view that can be seen moving: (the view, which great marks its lines carry, does it stand in the first minute)."""
    from whatifs import paintalive as PA
    shots = painted.get("shots") or []; t = 0.0
    for i, _j, x in PA.views(plans):
        secs = float(x.get("secs") or 0); start, t = t, t + secs
        if secs < PA.VIEW_LEAST_S or x.get("grave"): continue
        shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}; L = [lines[n - 1] for n in shot.get("lines") or [] if isinstance(n, int) and 0 < n <= len(lines) and isinstance(lines[n - 1], dict)]
        yield x, {k for k in GREAT for l in L if l.get(k)}, start < PA.OPEN_S


def small(painted, known, lines=()):
    """What the one small order asks for once every scene has had its two tries (paintalive.order, p["alive_small"]): the scenes of the first minute and the great deeds without a clip of their own, then those no
    neighbour can tell at a speed that is still easy to watch (EASY); of a film that is short of its share every scene without a clip. Not a painting that shows other people than its scene. Names, in that order."""
    from whatifs import paintalive as PA
    P = copy.deepcopy(painted.get("plans") or [])
    for _i, _j, x in PA.views(P): x.pop("flow_was", None)
    PA.lay(P, known); short = PA.share(painted.get("plans"), known) < PA.MOVING_LEAST; PA.cover(P, known, EASY); have = _have(known); first, then = [], []
    for x, marks, early in _weighed(painted, P, lines):
        name = PA.name_of(x)
        if PA.moving(x) or name in (known.get("wrong") or {}): continue
        if early or marks: first.append(name)
        elif short or _gap(x, have)[1]: then.append(name)
    return list(dict.fromkeys(first + then))


def _rains(wd, name):
    """Is rain painted in this scene, by what the look before the movement read off it?"""
    from whatifs import lookfirst as LF
    try: return bool(re.search(r"\brain|\bdownpour|\bstorm", str(LF._known(wd)["v" + hashlib.sha256(name.encode()).hexdigest()[:10]]["seen"]["light"]), re.I))
    except (KeyError, TypeError): return False


def _cuts(x, secs, how):
    """So many seconds of a view's own painting: hard cuts between all of it, near to the one it is about and back over the other side, the camera moving in each. Nothing in the painting is bent."""
    base = {k: copy.deepcopy(v) for k, v in x.items() if k not in ("trim", "hits", "letters", "bridge", "bridge_out", "cover", "rain", "span", "early", "lead", "replay", "stands", "was", "layers", "cam", "flow_was")}
    layers = [{k: v for k, v in q.items() if k != "film"} for q in copy.deepcopy(x.get("was") or x.get("layers") or [])]
    at = [min(.8, max(.2, float(q))) for q in how.get("at") or [.5, .42]]; far = [round(1 - at[0], 3), .5] if abs(at[0] - .5) > .08 else [.68, .5]
    looks = ([(WHOLE, [.5, .5]), (NEAR, at), (ACROSS, far)] if secs >= 3.3 else [(WHOLE, [.5, .5]), (NEAR, at)] if secs >= 1.6 else [(NEAR, at)]); n = len(looks); out = []
    for k, (z, to) in enumerate(looks):
        part = round(secs / n, 3) if k < n - 1 else round(secs - sum(q["secs"] for q in out), 3)
        out.append({**copy.deepcopy(base), "layers": copy.deepcopy(layers), "secs": part, "cam": {"push": [round(1 + (q - 1) / .45, 4) for q in z], "at": to}, "sweep": [], "sparks": [], **({"rain": {"n": 170}} if how.get("rain") else {})})      # a painting at the back is moved by 45 of 100 of the push (paintlive)
    return out


def hold(plans, known):
    """The views that nothing carries and that were named by the verdict (known["held"]) are held; how many. Never one whose painting shows other people than its scene. Laid again it says the same."""
    from whatifs import paintalive as PA
    names = known.get("held") or {}; have = _have(known); n = 0
    for _i, _j, x in PA.views(plans) if names else ():
        name = PA.name_of(x)
        if name not in names or name in (known.get("wrong") or {}): continue
        own, gap = _gap(x, have)
        if gap: x["cover"] = {"own": round(own if gap < own + gap - 0.05 else 0.0, 3), "lead": [], "parts": _cuts(x, gap, names[name]), "held": True}; n += 1
    return n


class Way:
    """The way out of one film at one visit (paintalive._enough). Each of its steps is gone once: every scene twice (the first visit), the one small order (small), what is still missing as a nearer picture, its
    deed written anew and asked for two visits more, and the verdict: it goes out, or it is given up with its reason (comicfilm.Unmoved)."""
    def __init__(self, p, script, wd, ask=None):
        self.p, self.script, self.wd, self.ask = p, script, wd, ask
        from whatifs import decided as DEC
        try: DEC.mark("way_out", p.get("id"))
        except Exception as e: log(f"the trace of the way out was not kept ({type(e).__name__})", "WARN", p.get("id"))
    def anew(self, known): return anew(self.p, self.script, self.wd, known, self.ask)
    def verdict(self, known): return verdict(self.script["painted"], known, self.script.get("lines") or [], self.wd)
    def open(self, known, mark="v"):
        """Can one of the scenes the film still needs be asked for in a way it was not asked before?"""
        from whatifs import paintalive as PA
        return PA._left(self.script["painted"], known, mark, small(self.script["painted"], known, self.script.get("lines") or []))

    def go(self, known, v):
        from whatifs import comicfilm as CF, paintalive as PA
        known["cut"] = True; known.pop("held", None)
        if v["held"]: known["held"] = v["held"]
        self.p.pop("alive_held", None); CF._keep(self.p); s = PA.share(self.script["painted"]["plans"], known)
        log(f"comic film {self.p['id']}: {s:.0%} of its views have a clip; the rest is told by the moving view beside it" + (f", and {len(v['held'])} are held, the camera moving over their paintings" if v["held"] else ""), "INFO", self.p["id"])

    def decide(self, known, asks, real, brake, spent, shut, late, wait, again, more):
        """asks = its visits so far in which clips came home and were judged, real = this was one; brake, spent = nothing more can be ordered of the month's machine; late = this job has no hour left for another
        ask. wait, again, more = paintalive's own: rest until the next visit, the same with its count, the ask for nearer pictures."""
        from whatifs import comicfilm as CF, paintalive as PA
        p, v = self.p, self.verdict(known); done = lambda v: not v["why"] and not v["lack"] and len(v["held"]) <= PA.UNTOLD_MOST
        p.pop("alive_held", None); p["alive_small"] = bool(asks)      # from its second judged visit on only what it still needs is asked for
        if done(v) and (not real or asks > 1 or not self.open(known)): return self.go(known, v)      # after two tries the small order still mends what a neighbour could tell only slowly
        if brake or spent:
            if brake and self.anew(known): wait(f"the brake: {brake}; its refused scenes are told anew")
        else:
            most = int(p.get("alive_until") or PA.DAYS_MOST)
            if self.open(known) and (not asks or (asks < most if v["why"] else asks < min(most, 2) and p["alive_days"] <= PA.DAYS_MOST)): again()      # nothing judged yet is no ask: a silent or shut machine is waited for, but not by a film that could go out
            if known.get("wrong") and not p.get("wrong_moved") and v["why"]:      # nobody paints them anew once the movement has begun: they are moved after all, by what is really seen in them
                p["wrong_moved"] = True; n = len(known.pop("wrong")); log(f"comic film {p['id']}: {n} paintings with other people than their scenes are moved as what is seen in them: no neighbour can tell them", "WARN", p["id"]); again()
            if not shut and not p.get("other_asked") and self.open(known, "o"):
                if late: again()
                p["other_asked"] = True; CF._keep(p); got = more(known) or {}
                if got.pop("judged", 0) and not real: asks = p["alive_asks"] = asks + 1; p["alive_silent"] = 0
                known.update(got); v = self.verdict(known)
            if not done(v) and self.anew(known): p["alive_until"] = asks + 2; wait((v["why"] or f"{len(v['lack']) or len(v['held'])} of its scenes have no clip of their own") + ": its refused scenes are told anew")
        if not v["why"]: return self.go(known, v)      # every way was gone: a neighbour's clip in the first minute, or a scene more that is held, loses no film
        p.pop("alive_asked", None); CF._keep(p); raise CF.Unmoved(v["why"])
