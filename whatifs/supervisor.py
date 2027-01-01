"""THE SCRIPT SUPERVISOR OF A FLOWING FILM: one reading of all its scenes before any is painted, and the mends of what does not hold together. See docs/CURRENT/SYSTEM.md."""
# K52 (31 Dec 2026): every scene the director told was good alone, and nobody read them one after the other: a child was there, gone and there again, a torn coat was whole, the rescue stood in the
# picture forty seconds before the words told it, and a viewer left at second 26. One call reads them all in order after flowplan.direct and before any sheet is ordered.
from __future__ import annotations
import copy, hashlib, json, math

from whatifs.core import GoogleSignInDead, S, log, scrub

CELL, STEP, ROLE = "SCRIPT_SUPERVISOR_ON", "paint_continuity", "flow_supervisor"
MOST_INR = 14.0      # the most one film pays for it: one request, its answer and its thought bounded by this sum (comicidea.BOUNDS)
LETTERS = 3      # letters a token, for that highest price: English in JSON runs at about four
FACTS_USUAL = 4500      # and the facts of its scenes
IN_USUAL, OUT_USUAL = 30000, 8000      # the usual film's tokens, about 110 scenes, its thought in them (reckoned, not yet measured)
FIELDS = ("who", "wears", "place", "first", "goes")

ORDER = """You are the script supervisor of an animated film. You stand beside the camera and keep the book. Each scene below is painted and filmed on its own, so only you see them as one story. Read them all in order, with the words the narrator speaks over each.
First keep the book: for every scene one short line of what is true in it. Say who is there and who holds whom, what carries or stands under each of them, what is torn, lost, hurt, lit or open, and where the big thing is and how far gone. Write only what the words and the scenes before make true. Part the facts with semicolons.
Then find these five faults and no others. Somebody is missing who must be there, or is in two places at once. A thing that is broken, lost or worn is whole again, or the other way round. The answer is shown before its words: what saves, betrays or surprises them already stands in an earlier picture. The place or the big thing jumps with no way there. The picture shows another deed than the words of its own scene tell. What the words call a memory or an imagined picture is no fault.
Mend each fault in its scene. Give only the fields you change, each one whole, in the director's way. "who" is a list of names. "wears" is {name: all they wear and carry from that scene on}, and {} takes a change out. "place" says where it is, its light, and what stands near and far. "first" is the painting, caught at the same moment of the deed as before. "goes" is [{"on": the word of that scene on which the step begins, "does": one or two sentences}], the first with "on": "". In "first" and "goes", name people by their "called" words. Say only what is seen, because whatever you name gets painted. Change no word of the narrator, and add or drop no scene.
Answer with JSON only: {"book": {"1": "...", "2": "..."}, "mends": [{"n": 2, "fault": "...", "first": "..."}]}. Leave "mends" empty where the story holds."""
ALIKE = ('Beside your "mends" answer, only where it is so, with "alike": [[4, 5, 6]]: three or more scenes in a row that would look alike on the screen, the same place from the same distance with the same people doing much the same. You do not mend these.')      # order 10 of 1 Jan 2027: said with the scenes, his order stays short


# Mend 7 (1 Jan 2027): his own changes were seen by nobody before they were painted. The scenes he changed go once, old beside new and without names, to a reader of another maker than his; what is not called the better one is not taken.
READER, READ_STEP, READ_INR, READ_USUAL = "story_reader", "paint_better", 5.0, (3000, 700)      # the most one film pays for it, and a usual film's tokens (about five scenes; reckoned, not yet measured)
BETTER = """Some scenes of an animated film are written twice, A and B, for the same words of the narrator. Say for each which one to paint: the one whose picture shows the very deed its words tell, with everybody in it who must be there, and that holds together with the scene before it. A version that loses the deed of its words is never the better one.
Answer with JSON only: {"rows": [{"n": 3, "better": "A"}]}, every scene below once."""


def on():
    from whatifs import flowplan as FP
    return bool(S("SCRIPT_SUPERVISOR_ON", bool)) and FP.on()


def order():
    """What he is asked: his book and his mends, and the facts the viewers' rules are checked by (scenerules)."""
    from whatifs import scenerules as SR
    return ORDER + (SR.FACTS if SR.on() else "")


def usual_inr():
    """What it adds to a flowing film at usual: what the last films paid for it, else the reckoned figure at today's price."""
    if not on(): return 0.0
    from whatifs import comicwrite as CW, paintfilm as PF, scenerules as SR
    got = PF._paid_before(STEP)
    read = PF._paid_before(READ_STEP)
    return min(MOST_INR, got if got is not None else round(CW.price(ROLE, (IN_USUAL, OUT_USUAL + (FACTS_USUAL if SR.on() else 0))), 2)) + min(READ_INR, read if read is not None else round(CW.price(READER, READ_USUAL), 2))


def most_inr(): return MOST_INR + READ_INR if on() else 0.0


def answer_room(system, prompt, scenes):
    """The answer's share of the one request: what a book of so many scenes and its mends need, and never more than three quarters of what MOST_INR holds, for the thought takes the rest. 0 = it cannot be asked."""
    from whatifs import models as M
    prov, r = M.chain_for(ROLE)[0]
    total = M.room_within(prov, r, system, prompt, MOST_INR, letters=LETTERS)
    room = min(1200 + (100 if system != ORDER else 50) * scenes, total * 3 // 4)      # the facts of a scene take as much as its line of the book
    return room if total >= M.MOST_ROOM_LEAST and room >= 25 * scenes + 300 else 0


def affords(p, sheets):
    """It never costs a film a painting: the film's stop holds as many sheets with its most asked first."""
    from whatifs import flowplan as FP
    return FP.sheets_room(p, sheets, MOST_INR + READ_INR) >= FP.sheets_room(p, sheets, 0.0)


def prompt_of(made, rows, clock):
    """The people, then every scene in order: number, the words spoken, place, who, wears, first, goes."""
    from whatifs import flowplan as FP
    out, was = [], None
    for s in made["scenes"]:
        row = {"n": s["n"], "words": " ".join(w for w, _t in FP.said(s, rows, clock)), "place": "as before" if s["place"] == was else s["place"], "who": s["who"] + list(s.get("also") or []),
               **({"wears": s["wears"]} if s.get("wears") else {}), "first": s["first"], "goes": [g["does"] for g in s["goes"]], **({"power": s["power"]} if s.get("power") else {})}
        was = s["place"]; out.append(json.dumps(row))
    power = FP.power_seen(made.get("power_look"))
    return (ALIKE + "\n\nPEOPLE\n" + "\n".join(f"{x['name']}: {x['called']}. Wears at first: {x['clothes']}." for x in made["people"])
            + (f"\n{power} A scene marked \"power\" keeps it in its \"first\" and its \"goes\"." if power else "")
            + "\n\"as before\" means the same place words as the scene above.\nSCENES\n" + "\n".join(out))


def _sign(made):
    """What the director told, as one mark: a kept answer mends this telling and no other."""
    return hashlib.sha1(json.dumps(made["scenes"], sort_keys=True).encode("utf-8")).hexdigest()[:16]


def parse(d):
    """His answer as it is kept: {"book": {"n": line}, "mends": [...]}; ValueError = it cannot be read."""
    if not isinstance(d, dict) or not isinstance(d.get("mends"), list): raise ValueError('the answer has no "mends"')
    book = d.get("book")
    if isinstance(book, list): book = {x.get("n"): x.get("line") for x in book if isinstance(x, dict)}
    alike = [sorted({int(n) for n in run if str(n).strip().isdigit()}) for run in (d.get("alike") if isinstance(d.get("alike"), list) else []) if isinstance(run, (list, tuple))]; alike = [r for r in alike if len(r) >= 3 and r[-1] - r[0] == len(r) - 1][:12]
    return {**({"alike": alike} if alike else {}), "book": {str(k).strip(): " ".join(v.split())[:240] for k, v in (book if isinstance(book, dict) else {}).items() if isinstance(v, str) and v.strip()}, "mends": [m for m in d["mends"] if isinstance(m, dict)]}


def mend(scene, change, people, rows, clock):
    """The scene with the fields he gave, read by the director's own reader (flowplan.read); ValueError = refused."""
    from whatifs import flowplan as FP
    if str(change.get("place")).strip().casefold().rstrip(".") in ("as before", "same", "unchanged"): change = {k: v for k, v in change.items() if k != "place"}
    for k, kind in (("who", list), ("wears", dict), ("place", str), ("first", str), ("goes", list)):
        if k in change and not isinstance(change[k], kind): raise ValueError(f'"{k}" is not written the director\'s way')
    also = list(scene.get("also") or [])      # whoever stands beyond the four a clip holds: named in the scene's words only
    x = {"n": scene["n"], "place": scene["place"], "view": scene.get("view", ""), "first": scene["first"], "who": list(scene["who"]), "wears": dict(scene.get("wears") or {}), "goes": [{"on": "", "does": g["does"]} for g in scene["goes"]], **change}
    if "who" in change: x["who"] = [w for w in change["who"] if w not in also]
    part = [{**{k: scene[k] for k in ("n", "lines", "t0", "t1", "secs")}, **({"long": True} if scene.get("long") or len(scene["goes"]) > FP.STEPS_MOST else {})}]
    _people, (new,) = FP.read({"people": [], "scenes": [x]}, part, rows, clock, people, ask_again=True)
    out = copy.deepcopy(scene)
    for k in ("place", "first", "goes"):
        if k in change: out[k] = new[k]
    if "who" in change:
        out["who"] = new["who"]; out.pop("also", None)
        if more := list(dict.fromkeys([*new.get("also", []), *(w for w in change["who"] if w in also)])): out["also"] = more
    if "wears" in change:
        out.pop("wears", None)
        if new.get("wears"): out["wears"] = new["wears"]
        elif change["wears"]: raise ValueError('"wears" names nobody who is in the scene')
    return out


def apply(made, answer, rows, clock, turn=0):
    """(made with his mends and each scene's line of the book, the scenes mended, the scenes whose mend was refused). No scene is added or dropped."""
    from whatifs import flowplan as FP
    scenes = copy.deepcopy(made["scenes"]); at = {s["n"]: k for k, s in enumerate(scenes)}; done, refused = [], []
    for m in answer["mends"]:
        n = str(m.get("n") or "").strip(); change = {k: m[k] for k in FIELDS if k in m}
        if not n.isdigit() or int(n) not in at or not change: continue
        try: scenes[at[int(n)]] = mend(scenes[at[int(n)]], change, made["people"], rows, clock); done.append(int(n))
        except (ValueError, KeyError, TypeError, AttributeError): refused.append(int(n))
    for s in scenes:
        if line := answer["book"].get(str(s["n"])): s["book"] = line
    return {**made, "scenes": FP.dress(FP.sides(scenes, turn), made["people"])}, done, refused


def new_is_a(n): return bool(int(n) % 2)      # the two change places from scene to scene


def better(p, made, got, done, answer, rows, clock, ask, kept, save):
    """Which of his changed scenes are the better ones: asked once for a film, kept on its paper. No money, no answer, or a scene he says nothing of: the director's stays."""
    from whatifs import comicwrite as CW, flowplan as FP, models as M
    if "better" in kept: return [n for n in done if n in kept["better"]]
    if kept.get("read"): return []      # a job was killed in it
    old, new = ({s["n"]: s for s in x["scenes"]} for x in (made, got)); order = [s["n"] for s in made["scenes"]]; out = []
    short = lambda s, keys: {k: ([g["does"] for g in s["goes"]] if k == "goes" else s.get(k) or ({} if k == "wears" else "")) for k in keys}
    for n in done:
        keys = [k for k in FIELDS if short(old[n], (k,)) != short(new[n], (k,))] or ["first"]; keys += [k for k in ("who", "first", "goes") if k not in keys]; i = order.index(n); pair = [short(new[n], keys), short(old[n], keys)]
        if not new_is_a(n): pair.reverse()
        out.append(json.dumps({"n": n, "words": " ".join(w for w, _t in FP.said(old[n], rows, clock)), **({"before": new[order[i - 1]]["first"], "true_before": answer["book"].get(str(order[i - 1]), "")} if i else {}), "A": pair[0], "B": pair[1]}))
    prompt = "SCENES\n" + "\n".join(out); prov, r = M.chain_for(READER)[0]; room = min(6000, M.room_within(prov, r, BETTER, prompt, READ_INR, letters=LETTERS))
    if room < 40 * len(done) + 300: return []
    kept["read"] = True; save()
    try: a = CW._json(ask(READER, prompt, system=BETTER, max_tokens=room, episode=p["id"], step=READ_STEP))
    except GoogleSignInDead: raise
    except Exception as e: log(f"comic film {p['id']}: the script supervisor's changes were compared by nobody ({type(e).__name__}: {scrub(e)[:100]})", "INFO", p["id"]); return []
    said = {str(x.get("n")).strip(): str(x.get("better") or "").strip().upper() for x in (a.get("rows") if isinstance(a, dict) and isinstance(a.get("rows"), list) else []) if isinstance(x, dict)}
    kept["better"] = [n for n in done if said.get(str(n)) in ("A", "B") and (said[str(n)] == "A") == new_is_a(n)]; kept["unjudged"] = [n for n in done if said.get(str(n)) not in ("A", "B")]; save()
    return kept["better"]


def supervise(p, script, wd, made, rows, clock, ask, turn=0):
    """The director's answer (flowplan.direct) read through once and mended. No answer, no money or an unreadable answer: it stands as it came, with one line in the log. Never asked twice for a film:
    that it was asked is written on the paper before the call leaves, and what was answered is kept there for a second job."""
    if not on(): return made
    from whatifs import comicwrite as CW, decided as DEC, flowplan as FP, paintfilm as PF, scenerules as SR
    def say(text, level="WARN"): log(f"comic film {p['id']}: the script supervisor {text}", level, p["id"])
    try:
        painted = script["painted"]; kept = painted.get("supervisor"); told = _sign(made)
        if not kept:
            prompt = prompt_of(made, rows, clock); n = len(made["scenes"]); system = order(); room = answer_room(system, prompt, n)
            if not room or not affords(p, math.ceil(n / 4) + min(FP.CASTS_MOST, math.ceil(len(made["people"]) / 4))):
                say("was not asked: no money for it inside its own sum and the film's stop: the director's scenes stand"); return made
            painted["supervisor"] = kept = {"asked": True, "told": told}; PF._dump(p, script, wd)      # written down before it leaves
            said = CW._json(ask(ROLE, prompt, system=system, max_tokens=room, episode=p["id"], step=STEP)); kept["answer"] = parse(said)
            if system != ORDER: kept["facts"] = SR.read(said)
            PF._dump(p, script, wd)
            DEC.mark(CELL, p["id"])
        if not kept.get("answer") or kept.get("told") != told:
            say("was asked before and left nothing for these scenes: not asked again, the director's scenes stand"); return made
        got, done, refused = apply(made, kept["answer"], rows, clock, turn); done = list(dict.fromkeys(done)); back = []
        if done:
            take = better(p, made, got, done, kept["answer"], rows, clock, ask, kept, lambda: PF._dump(p, script, wd)); back = [n for n in done if n not in take]
            if back:      # the director's scene stands, without the line of the book that was written for the changed one
                got = apply(made, {"book": {k: x for k, x in kept["answer"]["book"].items() if k not in {str(n) for n in back}}, "mends": [m for m in kept["answer"]["mends"] if str(m.get("n") or "").strip() in {str(n) for n in take}]}, rows, clock, turn)[0]; done = take
        say(f"read {len(made['scenes'])} scenes: {len(done)} mended" + (f" (scenes {', '.join(map(str, done))})" if done else "")
            + (f", {len(refused)} refused and left as they were (scenes {', '.join(map(str, refused))})" if refused else "")
            + (f", {len(back)} not called the better one: the director's stay (scenes {', '.join(map(str, back))})" if back else ""), "INFO")
        at = {s["n"]: s.get("t0") for s in made["scenes"]}
        for run in kept["answer"].get("alike") or []:      # order 10 of 1 Jan 2027: a note, nothing is held or mended for it
            if all(n in at for n in run): say(f"finds {len(run)} scenes in a row that look alike: scenes {run[0]} to {run[-1]}" + (f", from second {float(at[run[0]]):.0f} on" if isinstance(at[run[0]], (int, float)) else ""))
        return got
    except GoogleSignInDead: raise
    except Exception as e:      # the film never waits or dies for this reading
        say(f"brought nothing ({type(e).__name__}: {scrub(e)[:120]}): the director's scenes stand"); return made
