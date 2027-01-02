"""OUR OWN 3D KIT AS A FILM'S DRAWER (cell KIT3D_ON, off as it ships): a long film's story becomes a scene paper, the kit in whatifs/stage3d draws it piece by piece over ten machines, and comicfilm joins, sounds and checks it. See docs/CURRENT/SYSTEM.md."""
# THE THIRD DRAWER (2 Jan 2027), beside the stage (script["drawer"] == "stage") and the paintings (script["painted"]). A film of it carries script["kit3d"] = its paper and script["drawer"] == "kit3d", so no fork of the other two
# takes it. THE NET: whatever fails before or while it is drawn gives the film back to the painted road (back), never to a hold. Every piece is named by what it shows: the same name = the same pictures, on every machine.
# The kit's own pages give the pictures of the WHOLE film by their number (the player finds the shot by the time), so a piece is only a run of numbers.
from __future__ import annotations
import copy, datetime as dt, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, set_setting

DRAWER = "kit3d"
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage3d")      # the kit: its parts, its player, the paper's rules (PAPER.md), its names (lists.json), its checker (check.py), its sounds (sounds.py)
PLAYER = "player"                  # stage3d/player.js: plays a paper; a paper with "scene" names a scene typed by hand instead (stage3d/scene_NAME.js)
FPS, SIZE, SMALL, UPRIGHT = 30, (1920, 1080), (1280, 720), (1080, 1920)
PIECE_S = 20.0                     # a piece: whole shots, about so long: a machine that dies loses a few minutes
MACHINES, BROWSERS = 10, 3         # kit3d.yml's machines; browsers on each (measured 2 Jan 2027 at 1920 x 1080, start included: 1.06 s a picture with three, 1.15 with two; 12 GB stay free)
WAIT_H, STARTS, LAST_H = 2.0, 3, 2.75      # a run may take 90 minutes and 10 (kit3d.yml), and its last machine asks again itself: only a run that died whole waits so long; so many starts, then the painted road
EVER = 8                           # a film asks for the machines so often in its whole life, whatever is written anew in between (the paper's "kit_ever", never set back): kit_draws begins again with every round, so mends and retellings could draw without end
WHAT, FLOW = "kscene{:03d}", "kit3d.yml"
ASK_ROLE, ASK_INR, MEND_INR = "story_writer", 90, 30      # who writes the paper; its usual rupees, whole and for the shots the checker or the viewer named
MEND_ROUNDS, MEND_SHOTS, MEND_ASKS = 3, 25, 6      # what code cannot put right goes back to the writer: so many rounds, so many shots an ask, so many asks a film (each inside the film's money stop)
TASTE = re.compile(r"longer than [\d.]+ s|the same picture|nobody does anything for|too hasty|great camera move")      # poorer, never broken: mended by code or the writer, never the price of the film
FULL_MOST = 3                      # places whose names stand whole in the writer's order; every other place one line (the kit grows: the order must not)
JOB_USD = 2.5                      # GitHub's own minutes for one film once the code is private (an estimate: 16,000 pictures at 1.2 s)


def ready():
    """Is the whole kit here: what plays a paper, its rules and its names?"""
    return all(os.path.isfile(os.path.join(HERE, n)) for n in (PLAYER + ".js", "draw.mjs", "PAPER.md", "lists.json"))

def on(): return S("KIT3D_ON", bool) and ready()

def is_kit(script): return isinstance(script, dict) and isinstance(script.get("kit3d"), dict)

def only():
    """Order 2040 ("3D is the one we're concerned with now"), cell KIT_ONLY_ON: a film of the kit never goes back to the painted road, and with the kit off no long film is begun."""
    return S("KIT_ONLY_ON", bool)

def shut(): return only() and not on()

def wanted(p, script):
    """May this film be drawn by the kit: the cell on, the way back not taken, and a film the pipeline writes itself, or a desk paper that says kit3d."""
    if not isinstance(script, dict) or ("kit3d" in script and not is_kit(script)) or not on() or not (only() or _room(p)): return False
    return bool(_desk_paper(p, script)) or not (isinstance(p, dict) and p.get("desk"))

def brought(p, script):
    """A film of the desk's that brings its own 3D paper: it is drawn by the kit or it waits, and is never painted (2 Jan 2027: a trial of the 3D road must not buy paintings)."""
    return isinstance(p, dict) and bool(p.get("desk")) and _desk_paper(p, script) is not None

def usual_inr():
    """What a 3D film pays in the place of its painted pages, its action pages and their director: its paper, and one mend of it. What the last films really paid for the two (the first one counts at once), else the estimates above."""
    from whatifs import kitgrow as KG, paintfilm as PF
    return round((PF._paid_before("kit_paper") or ASK_INR) + (PF._paid_before("kit_paper_mend") or MEND_INR) + KG.usual_inr(), 2)      # with what the kit usually grows for a film

def counts(p=None):
    """Do a film's OWN money stops reckon our 3D kit (its paper in the place of the painted pages, the action pages and their director): the cell on, and the film is the kit's. One given back to the painters, and a film of the desk's that brings no 3D paper, keep the painted price."""
    if not on(): return False
    if not isinstance(p, dict): return True
    return not p.get("kit3d_back") and not (p.get("desk") and not p.get("trial") and _desk_paper(p, {}) is None)

def asks_most_inr():
    """What its paper and the one mend of it may cost at their longest: held until the paper is written, so the words never eat the room the pictures need."""
    from whatifs import comicwrite as CW
    told = "x" * 16000; head = _rules() + _names(); most = lambda h, inr: CW.most(ASK_ROLE, h, told, CW.sized(ASK_ROLE, inr, h, told))
    return round(max(usual_inr(), most(ORDER + head, ASK_INR) + most(MEND + head, MEND_INR)), 2)

def most_inr():
    """The same at its most: the paper and the checker's mend as their asks may cost at their longest, and one mend more for each round of the viewer."""
    from whatifs import comicfilm as CF, comicwrite as CW
    told = "x" * 16000; most = lambda head, inr: CW.most(ASK_ROLE, head, told, CW.sized(ASK_ROLE, inr, head, told)); head = _rules() + _names()
    from whatifs import kitgrow as KG
    return round(max(usual_inr(), most(ORDER + head, ASK_INR) + (MEND_ASKS + CF.ROUNDS) * most(MEND + head, MEND_INR) + KG.most_inr()), 2)

def _ever(p): return int((p or {}).get("kit_ever") or 0) if isinstance(p, dict) else 0

def _room(p):
    """Does a round of STARTS still fit into the film's whole life (EVER)? Asked before a paper is written or shots are written anew: nothing is paid for that could not be drawn."""
    return _ever(p) + STARTS <= EVER

def _desk_paper(p, script):
    """The paper a desk film brings with it, or None."""
    for d in (script, script.get("paper"), (p or {}).get("plan") if isinstance(p, dict) else None):
        if isinstance(d, dict) and isinstance(d.get("kit3d"), dict): return d["kit3d"]
    return None


# ------------------------------------------------------------------ a name the kit does not know never stops a film
_TOLD = set()

def soft(paper):
    """The paper as it is drawn (stage3d/soften.py): unknown names are taken by its fixed table, a missing place, partner or target gets a default; each is logged once."""
    own = os.path.join(HERE, "soften.py")
    if not os.path.isfile(own) or not isinstance(paper, dict): return paper
    spec = importlib.util.spec_from_file_location("kit3d_soften", own); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    with open(os.path.join(HERE, "lists.json"), encoding="utf-8") as f: new, lines = m.soften(paper, json.load(f))
    for x in lines:
        if x not in _TOLD: _TOLD.add(x); log(f"kit3d: {scrub(x)[:240]}", "WARN")
    return new

# ------------------------------------------------------------------ the paper's times
_TAIL = re.compile(r"^(.*?)\s*([+-]\s*\d+(?:\.\d+)?)?$", re.S)
def _plain(w): return re.sub(r"[^a-z0-9]+", "", str(w).lower())

def words_of(v):
    """[[second, word]] of the voice: the player's and the checker's own word list."""
    return [[round(float(w["t0"]), 3), str(w.get("w") or "")] for w in ((v or {}).get("clock") or {}).get("words") or [] if _plain(w.get("w"))]

def _at(text, base, words, after):
    """(second, the word's number) of a time of the paper: "+0.8" / "-0.4" from `base`, or the first words spoken from word `after` on, with "+0.6" behind them. (None, after) = they are not in the text."""
    say, off = _TAIL.match(str(text).strip()).groups(); off = float(off.replace(" ", "")) if off else 0.0
    want = [x for x in (_plain(t) for t in re.split(r"[\s-]+", say)) if x]
    if not want: return base + off, after
    flat = [(x, i) for i in range(after, len(words)) for x in (_plain(t) for t in re.split(r"[\s-]+", words[i][1])) if x]
    for k in range(len(flat) - len(want) + 1):
        if all(flat[k + j][0] == want[j] for j in range(len(want))): return words[flat[k][1]][0] + off, flat[k][1]
    return None, after

def timed(paper, words, end):
    """([{"a", "b", "shot", "do": [[second, who, deed, target, speed]]}], faults): every shot and deed of the paper in the film's own seconds. A shot ends where the next begins, the last one with the film."""
    out, bad, base, i = [], [], 0.0, 0
    for n, s in enumerate(paper.get("shots") or []):
        if not isinstance(s, dict): bad.append(f"shot {n + 1}: it is no shot"); continue
        first = i if not out else i + 1
        t, j = _at(s.get("from", "+0" if not out else ""), base, words, first)
        if t is None or (out and t <= base): bad.append(f"shot {n + 1}: its beginning '{s.get('from')}' is {'not in the text after the shot before' if t is None else 'not after the shot before'}"); continue
        if re.match(r"^\s*[+-]", str(s.get("from", "+0"))): j = next((k for k in range(i, len(words)) if words[k][0] >= t), len(words)) - (1 if out else 0)
        base, i = (0.0 if not out else t), max(j, 0); out.append({"n": n, "a": base, "b": end, "shot": s, "do": [], "i": next((k for k in range(len(words)) if words[k][0] >= base - .05), len(words))})
        if len(out) > 1: out[-2]["b"] = base
    for q in out:
        for who, d in (q["shot"].get("who") or {}).items() if isinstance(q["shot"].get("who"), dict) else ():
            for x in (d or {}).get("do") or [] if isinstance(d, dict) else []:
                x = list(x) if isinstance(x, (list, tuple)) else [x]; t, _ = _at(x[1] if len(x) > 1 and x[1] != "" else "+0", q["a"], words, q["i"])
                if t is None: bad.append(f"shot {q['n'] + 1}: {who}: the words '{x[1]}' of {x[0]} are not in the text"); continue
                q["do"].append([round(t, 3), str(who), str(x[0]), str(x[2]) if len(x) > 2 else "", str(x[3]) if len(x) > 3 else "normal"])
        for th, x in (q["shot"].get("things") or {}).items() if isinstance(q["shot"].get("things"), dict) else ():      # what a thing does by itself
            for x in (x if isinstance(x, list) and x and isinstance(x[0], (list, tuple)) else [x]):
                x = list(x) if isinstance(x, (list, tuple)) else [x]; t, _ = _at(x[1] if len(x) > 1 and x[1] != "" else "+0", q["a"], words, q["i"])
                if t is None: bad.append(f"shot {q['n'] + 1}: {th}: the words '{x[1]}' of {x[0]} are not in the text"); continue
                q["do"].append([round(t, 3), str(th), str(x[0]), str(x[2]) if len(x) > 2 else "", ""])
    if not out: bad.append("it has no shots")
    return out, bad

def _groups(paper): return {str(k): [str(x) for x in v] for k, v in (paper.get("groups") or {}).items() if isinstance(v, (list, tuple))}

OURS = ("tail_to", "find")      # what the pipeline itself writes into a paper: no word of the kit, so its checker is not shown it (until 2 Jan 2027 it refused every mended shot of a film with a living end)

def lists(grown=None):
    """The kit's names (lists.json), and with them the pieces a film grew for itself (kitgrow.merged)."""
    with open(os.path.join(HERE, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    if not grown: return L
    from whatifs import kitgrow as KG
    return KG.merged(L, grown)

def _beside(grown, d):
    """The kit's checker beside the lists it reads: as it lies, or a copy in the folder d beside the lists with the film's own pieces."""
    own = os.path.join(HERE, "check.py")
    if not grown or not os.path.isfile(own): return own
    shutil.copy(own, d); _dump(os.path.join(d, "lists.json"), lists(grown)); return os.path.join(d, "check.py")

def check(paper, words, end):
    """[what is wrong, in plain words]: its own times, the kit's names, and the kit's own checker where it lies (stage3d/check.py PAPER WORDS: every line it prints is a fault, when it ends red). [] = it may be drawn."""
    if paper.get("scene"): return [] if re.fullmatch(r"[a-z0-9_]{1,40}", str(paper["scene"])) and os.path.isfile(os.path.join(HERE, f"scene_{paper['scene']}.js")) else [f"there is no scene {str(paper['scene'])[:40]}"]
    paper = soft(paper); shots, bad = timed(paper, words, end); own = os.path.join(HERE, "check.py")
    grown = paper.get("grown") if isinstance(paper.get("grown"), dict) else None; paper = {k: x for k, x in paper.items() if k not in ("grown", "mended", *OURS)}; L = lists(grown)
    known = lambda k: set(L.get(k) or ()); people = {str(k) for k in paper.get("cast") or {}} | set(_groups(paper))
    for q in shots if not os.path.isfile(own) else ():      # the kit's own checker knows more than this
        if (pl := q["shot"].get("in")) and known("places") and pl not in known("places"): bad.append(f"shot {q['n'] + 1}: there is no place {pl}")
        for who, d in (q["shot"].get("who") or {}).items() if isinstance(q["shot"].get("who"), dict) else ():
            if who not in people: bad.append(f"shot {q['n'] + 1}: {who} is not in the cast")
            if isinstance(d, dict) and d.get("face") and known("faces") and d["face"] not in known("faces"): bad.append(f"shot {q['n'] + 1}: there is no face {d['face']}")
        for _t, who, deed, _to, _s in q["do"]:
            if who in (paper.get("things") or {}): continue      # a thing's own deed: the kit's checker knows them
            if known("deeds") and deed not in known("deeds"): bad.append(f"shot {q['n'] + 1}: {who}: there is no deed {deed}")
    if paper.get("place") and known("places") and paper["place"] not in known("places") and not os.path.isfile(own): bad.append(f"there is no place {paper['place']}")
    if os.path.isfile(own):
        with tempfile.TemporaryDirectory(prefix="kit_") as d:
            a, b = os.path.join(d, "paper.json"), os.path.join(d, "words.json"); _dump(a, paper); _dump(b, words)
            run = _beside(grown, d); r = subprocess.run([sys.executable, run, a, b], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, cwd=os.path.dirname(run))
            if r.returncode: bad += [x for x in [re.sub(r"^MEND\s+", "", x.strip()) for x in ((r.stdout or "") or (r.stderr or "")).splitlines() if x.strip() and not re.match(r"note |KIT[A-Z]+ \{|\d+ to mend", x.strip())][:600] if x not in bad] or ([] if bad else ["its checker said no"])
    return bad

def _dump(path, d):
    with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(d, f)


# ------------------------------------------------------------------ the paper is written
class _Purse:
    """The film's money stop for the kit's asks, which comicwrite's price table does not hold (stagewrite._Small's way): refused before the ask where the film has no room."""
    def __init__(self, p, inr, tok=None):
        from whatifs import paintfilm as PF, kitgrow as KG
        self.p, self.inr, self.tok = PF._purse(p, "pictures"), inr, tok; self.film = p
        self.crd = KG.credit_id(p); self.ep = self.crd or self.p.ep      # a film that waits its turn while the free credit is open: its 3D paper is booked on the credit, not on the film

    def call(self, ask, step, system, prompt, role=None):
        from whatifs import comicwrite as CW
        p = self.p; role = role or ASK_ROLE; mt = self.tok or CW.sized(role, self.inr, system, prompt); need = CW.most(role, system, prompt, mt)
        if self.crd:
            from whatifs import kitgrow as KG
            return KG.wide(need, lambda: ask(role, prompt, system=system, max_tokens=mt, episode=self.crd, step=step))
        had = float(p.spent(p.ep) or 0)
        if had + need + p.keep > p.stop: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {p.keep:.0f} kept is over Rs {p.stop:.0f}")
        p.usual += CW.price(role, (CW._in(system, prompt), mt)); p.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=p.ep, step=step)

ORDER = """STEP: THE 3D PAPER. You are the director. The story is spoken already and no word of it changes. You decide what is SEEN in every second, told by deeds, faces and the
camera. Nobody stands and talks. Every shot shows what its words name: what the voice says somebody does is seen done in it; where no deed\ncan, show what it does to a face, a thing or the place, never another gesture. The paper's send-on line, named above the story, gets the biggest
picture, and the last picture answers the first. A wonder is told in three beats, each a shot of its own: it happens; the empty place where it was (nobody in "who", "cam" "on" one of the place's VIEWS where it was, moving, under 2 s);
then the impossible, large. A rule of the story, or words to be read, stand on a thing in the picture (a sign, a note, a clock, a screen), never as a box of text over it.
THE CAMERA, in the wide film and in its upright Shorts alike: leave "cam" out and the kit chooses. A great move is rare, so that it stays great: at most 3 a minute, 10 s apart. In talk and in dread the camera stands still. By the
moment: a new place or a discovery "dive"; a threat "loom" (on him who threatens); a decision "round"; a blow lands "blow" (on him who is hit); loss "reveal"; somebody is left behind "leave"; something is realised "crash";
a chase or going through a door "follow" ("carry": true); tender, between two "rack" (on two); a new face speaks up "whip" (on two, "at" the name); near things "past"; silence and all else "settle".
WHAT A VIEWER NEEDS, before you write:
1. The first five seconds SHOW the promise happening, several times if it repeats, each time another place and body; then one clean breath.
2. Where things lie is told by ONE flight that arrives at a person, or by something that happens there; never by a row of standing people.
3. Two people in one picture never do the same deed in the same second.
4. What moves into danger shows the danger once, without words, in the first 12 s.
5. A number that is said is seen, and is right. What repeats or runs out has a counter in the picture from the first minute on.
6. Over a cut nobody goes from standing to sitting, or from whole to hurt, without cause. A wound, a stain, a thing in the hand stays until the story changes it.
7. The one who tells never stares at us without a reason.
8. Before second 65 the viewer knows the rule, or the question that makes the next minute different from this one.
9. At least three lights in the first minute.
Only the names of the lists below exist. Answer ONLY with the paper as JSON, all shots from the first word to the last.

"""
MEND = """STEP: THE 3D PAPER, MENDED. Some shots of the paper are not right; each is named with what is wrong. Write those shots again, whole, by the same rules and names. A shot too long is answered with a list of two under its number. Answer ONLY with this JSON:
{"shots": {"the shot's number": {the shot}}, "head": {only the keys of the head that are wrong: "cast", "groups", "things" or "place"}}

"""
def _rules():
    with open(os.path.join(HERE, "PAPER.md"), encoding="utf-8") as f: parts = re.split(r"(?m)^(?=## )", f.read())
    return "".join(x for x in parts if not re.match(r"## [45]\.", x)).rstrip()      # 4 = how the names are listed, 5 = the builders' contract; what stands behind them is the writer's too

def _names(grown=None, chosen=()):
    """The kit's names for the writer: its checker's own short list for every place, else the lists as they lie."""
    L, out = lists(grown), []; places = list(L.get("places") or ())
    full = [x for x in dict.fromkeys([*chosen, *((grown or {}).get("places") or ())]) if x in places][:FULL_MOST] or places[:FULL_MOST]
    with tempfile.TemporaryDirectory(prefix="kit_") as d:
        own = _beside(grown, d)
        for pl in full if os.path.isfile(own) else ():
            r = subprocess.run([sys.executable, own, "--names", str(pl)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, cwd=os.path.dirname(own))
            text = r.stdout.strip() if r.returncode == 0 else ""; i, j = text.find("SPOTS of "), text.find("\nFACES:")
            if text: out.append(f"PLACE {pl}\n{text[i:j] if out and 0 <= i < j else text}")      # the deeds, faces and camera words stand once
    if not out: return json.dumps(L)
    if L.get("looks"): out.append("LOOKS (the only keys of a look): " + ", ".join(L["looks"]))
    if rest := [x for x in places if x not in full]: out.append("OTHER PLACES, with their spots: " + "; ".join(f"{x}: {', '.join(L['places'][x].get('spots') or ())}" for x in rest))
    return "\n\n".join(out)

def _told(script, v):
    """The story with its seconds, one line of the voice a line, and what the writer wants seen there."""
    clock, out = v["clock"], []; W = clock.get("words") or []
    what, line = _hidden(script)
    for i, l in enumerate(script.get("lines") or []):
        c = (clock.get("lines") or [])[i] if i < len(clock.get("lines") or []) else None; t = float(W[int(c["first"])]["t0"]) if c and int(c["first"]) < len(W) else 0.0
        out.append(f"{t:.1f} | {l.get('say')}" + (f" [seen: {str(l['seen'])[:160]}]" if l.get("seen") else "") + (f" [HIDDEN HERE: {what}]" if what and i == line else "") + (f" [on a thing in the picture: {str(l['shown'])[:60]}]" if l.get("shown") else ""))
    if what: out.append("\nTHE HIDDEN THING. The viewers are asked to find it: " + what + ". If one of the lists' things shows it, put that thing into the shot of its line, small, at an edge, never spoken of by the camera, and add to the head of the paper: \"find\": {\"shot\": the shot's number, \"thing\": its name}. If no thing of the lists shows it, leave \"find\" out.")
    m = (script.get("paper") or {}).get("send_on") or {}
    if isinstance(m, dict) and m.get("line"): out.insert(0, f"SEND-ON LINE: \"{str(m['line'])[:120]}\"" + (f" ({str(m['who'])[:160]})" if m.get("who") else ""))
    return "\n".join(out)

def _hidden(script):
    """(what the story hides for its viewers, its line counted from 0), ("", None) where it hides nothing (flowplan.hide's own reading)."""
    from whatifs import packaging as PKG
    x = ((script or {}).get("paper") or {}).get("find"); x = x if isinstance(x, dict) else {}; what = " ".join(str(x.get("figure") or x.get("what") or "").split())[:120].rstrip("."); line = x.get("where_line", x.get("told"))
    return (what, line) if what and isinstance(line, int) and not PKG.ad_risk(what) else ("", None)

def find_at(script, v):
    """The middle of the shot in which the paper's writer put the hidden thing, None = it is in none."""
    f = (script.get("kit3d") or {}).get("find"); f = f if isinstance(f, dict) else {}
    if not isinstance(f.get("at"), (int, float)): return None
    q = next((q for q in timed(script["kit3d"], words_of(v), float(v["seconds"]))[0] if q["a"] <= f["at"] < q["b"]), None); return q and (q["a"] + q["b"]) / 2

def _found(paper, words, end):
    """The shot's number the writer gave its hidden thing becomes a second: shots are written anew and taken out, and their numbers move. Not there, or no thing of that shot = no find."""
    f = paper.get("find"); paper = {k: x for k, x in paper.items() if k != "find"}
    if not isinstance(f, dict) or not isinstance(f.get("shot"), int): return dict(paper, find=f) if isinstance(f, dict) and "at" in f else paper
    q = next((q for q in timed(paper, words, end)[0] if q["n"] == f["shot"] - 1), None)
    return dict(paper, find={"at": round((q["a"] + q["b"]) / 2, 2), "thing": str(f.get("thing") or "")[:40]}) if q and str(f.get("thing") or "") in (paper.get("things") or {}) else paper

def _said(s): return " ".join(re.findall(r"[a-z0-9]+", str(s).lower()))

def _lettering(d):
    """[the words written on a piece of data]: the texts of its label parts, however deep they lie."""
    if isinstance(d, dict): return [str(d.get("text") or "")] if d.get("shape") == "label" else [x for y in d.values() for x in _lettering(y)]
    return [x for y in d for x in _lettering(y)] if isinstance(d, list) else []

def untold(paper, script, v, got=None):
    """[what the telling still lacks, in plain words] (orders 69 and 86): a wonder without its empty place, words of the story that a thing of this film carries and the paper does not show. (A box of text
    over the picture is no key of a paper: the kit's checker refuses it.) Mended once with the rest; never at the price of the film."""
    shots, _ = timed(paper, words_of(v), float(v["seconds"])); W = v["clock"].get("words") or []; L = v["clock"].get("lines") or []; bad = []
    for i, l in enumerate(script.get("lines") or []):
        if i >= len(L) or int(L[i]["first"]) >= len(W): continue
        t = float(W[int(L[i]["first"])]["t0"]); w = _said(l.get("shown") or "")
        if w and shots and w not in _said(" ".join(_lettering(paper.get("grown") or {}))):
            if names := [n for n, d in ((got or {}).get("things") or {}).items() if w in _said(" ".join(_lettering(d)))]:
                n = max([q for q in shots if q["a"] <= t + .5] or shots[:1], key=lambda q: q["a"])["n"] + 1
                bad.append(f"shot {n}: the words \"{str(l['shown'])[:60]}\" must be seen here on the thing {names[0]}: answer with \"things\" beside \"shots\", a name with {{\"is\": \"{names[0]}\", \"at\": a spot}}, and let the camera see it")
        if l.get("felt") != "wonder": continue
        near = [q for q in shots if t - 1 <= q["a"] <= t + 8]
        if near and not any(not q["shot"].get("who") for q in near):
            bad.append(f"shot {near[min(1, len(near) - 1)]['n'] + 1}: the wonder at second {t:.1f} has no empty place: make this shot the place where it was, nobody in \"who\", \"cam\" \"on\" one of the place's VIEWS, moving, under 2 s, and let the impossible follow")
    return bad

def _read_paper(d):
    if not isinstance(d, dict) or not isinstance(d.get("shots"), list) or not d["shots"]: raise ValueError("it is no paper with shots")
    return d

def _mended(paper, d):
    got = d.get("shots") if isinstance(d, dict) else None; head = d.get("head") if isinstance(d, dict) and isinstance(d.get("head"), dict) else {}
    if not isinstance(got, dict): got = {}
    if not got and not head: raise ValueError("it names no shot")
    new = dict(paper, shots=list(paper["shots"]))
    for k, s in sorted(got.items(), key=lambda x: -int(x[0]) if str(x[0]).isdigit() else 0):      # from the end: a shot made two moves no number still to come
        two = s if isinstance(s, list) else [s]
        if not str(k).isdigit() or not 1 <= int(k) <= len(paper["shots"]) or not 1 <= len(two) <= 2 or not all(isinstance(x, dict) for x in two): raise ValueError(f"there is no shot {str(k)[:20]}")
        new["shots"][int(k) - 1:int(k)] = two
    for key in ("cast", "groups", "things"):
        if isinstance(head.get(key), dict): new[key] = {**(new.get(key) or {}), **head[key]}
    if isinstance(head.get("place"), str): new["place"] = head["place"]
    if isinstance(d.get("things"), dict) and d["things"]: new["things"] = {**(paper.get("things") or {}), **d["things"]}      # a thing the telling lacks (its words)
    return new

GREAT = ("dive", "crash", "whip", "round", "loom", "reveal", "leave")      # the kit's great moves, as cam_more.js names them

def tame(paper, words, end, L):
    """[what was changed] in the camera words, put right by code, nobody asked, no stop: a word the kit does not know goes (its default stands), and of the great moves only 3 a minute, 10 s apart."""
    C, great, out = L.get("cam") or {}, [], []; moves = C.get("moves") or {}
    keys = {"move", "on", "size", "side", "high", "tally"} | ({"at", "rise", "carry"} if "dive" in moves else set())
    for q in timed(paper, words, end)[0]:
        s, n = q["shot"], q["n"] + 1
        if "cam" not in s: continue
        if not isinstance(c := s["cam"], dict): del s["cam"]; out.append(f"shot {n}: cam"); continue
        for key in [x for x in c if x not in keys]: del c[key]; out.append(f"shot {n}: {str(key)[:20]}")
        for key, known in (("move", moves), ("size", C.get("sizes")), ("side", C.get("sides")), ("high", C.get("high"))):
            if key in c and known and any(str(x) not in known for x in (c[key] if isinstance(c[key], list) else [c[key]])): out.append(f"shot {n}: {key} {str(c.pop(key))[:20]}")
        move, on = c.get("move"), c.get("on")
        if move in ("travel", "whip", "rack") and not (isinstance(on, list) and len(on) > 1): out.append(f"shot {n}: {c.pop('move')} without two")
        elif move in GREAT:
            if sum(t > q["a"] - 60 for t in great) >= 3 or great and q["a"] - great[-1] < 10: out.append(f"shot {n}: {c.pop('move')}, one great move too many")
            else: great.append(q["a"])
    return out

def _tamed(p, paper, v):
    if not paper.get("scene") and (done := tame(paper, words_of(v), float(v["seconds"]), lists(paper.get("grown")))):
        log(f"comic film {p['id']}: {len(done)} camera words put right: {scrub('; '.join(done[:4]))[:200]}", "INFO", p["id"])
    return paper

def _ask_mend(p, script, v, paper, bad, ask, got=None):
    from whatifs import comicwrite as CW, kitfresh as KF
    ns = sorted({int(m.group(1)) for x in bad if (m := re.match(r"shot (\d+)", x))})
    near = sorted({k for n in ns for k in (n - 1, n, n + 1) if 1 <= k <= len(paper["shots"])})      # none: the faults are the head's
    prompt = "WHAT IS WRONG\n" + "\n".join(bad) + "\n\nTHE HEAD\n" + json.dumps({k: x for k, x in paper.items() if k not in ("shots", "grown", "mended", *OURS)}) + "\n\nTHE SHOTS\n" + "\n".join(f"{k}: {json.dumps(paper['shots'][k - 1])}" for k in near) + "\n\nTHE STORY\n" + _told(script, v)
    new = CW.ask_read(_Purse(p, MEND_INR), ask, "kit_paper_mend", MEND + _rules() + "\n\n" + _names(paper.get("grown"), KF.places_of(paper)), prompt, lambda d: _mended(paper, d), role=ASK_ROLE)
    if new.get("things") != paper.get("things") and got:      # the thing it took in brings its own data with it
        from whatifs import kitgrow as KG
        new.pop("grown", None)
        if mine := KG.used(new, got): new["grown"] = mine
    return _tamed(p, new, v)

def broken(paper, words, end):
    """The faults that a picture cannot be drawn with (TASTE left aside)."""
    return [x for x in check(paper, words, end) if not TASTE.search(x)]

def _code(p, paper, words, end, gentle=False, hard=False):
    """What code can put right, put right, nobody asked (kitmend): the paper is changed in place."""
    from whatifs import kitmend as KM
    if paper.get("scene"): return
    L, done = lists(paper.get("grown")), []
    for n in range(6):
        if not (bad := check(paper, words, end)) or not (got := KM.by_code(paper, words, end, bad, L, hard=hard and n >= 1, gentle=gentle)): break
        done += got
    if done: log(f"comic film {p['id']}: {len(done)} faults of its 3D paper put right by code: {scrub('; '.join(done[:3]))[:200]}", "INFO", p["id"])

def _portions(bad):
    """The faults in portions of MEND_SHOTS shots; those of the head go with the first."""
    by = {}
    for x in bad:
        m = re.match(r"shot (\d+)", x); by.setdefault(int(m[1]) if m else 0, []).append(x)
    keys = sorted(by)
    return [[x for k in keys[i:i + MEND_SHOTS] for x in by[k]] for i in range(0, len(keys), MEND_SHOTS)]

def _settle(p, script, v, paper, ask, grown, keep):
    """Code first (nothing left out), then the writer for what code cannot: all faults in portions, up to MEND_ROUNDS, inside the money stop; then code with a firmer hand. What was paid for is kept at once."""
    from whatifs import comicwrite as CW, models as M
    from whatifs.core import GoogleSignInDead
    words, end = words_of(v), float(v["seconds"]); paper = copy.deepcopy(paper); _code(p, paper, words, end, gentle=True)
    hard, soft = broken(paper, words, end), untold(paper, script, v, grown)
    stop, err = False, None
    for r in range(MEND_ROUNDS):
        bad = check(paper, words, end) + (soft if not r else [])
        if stop or not (hard or (soft and not r)): break
        log(f"comic film {p['id']}: its 3D paper is mended, round {r + 1}: {len(bad)} faults: {scrub('; '.join(bad[:3]))[:200]}", "INFO", p["id"])
        for portion in _portions(bad):
            if int(p.get("kit_mend_asks") or 0) >= MEND_ASKS: stop = True; break
            try:
                p["kit_mend_asks"] = int(p.get("kit_mend_asks") or 0) + 1; new = _ask_mend(p, script, v, copy.deepcopy(paper), portion, ask, grown)
            except Exception as x:
                if isinstance(x, (GoogleSignInDead, M.BatchLater)) or hard and isinstance(x, CW.Away): p["kit_mend_asks"] -= 1; raise      # the writer is away: the paper waits, kept as it is
                log(f"comic film {p['id']}: a mend of its 3D paper failed ({type(x).__name__}: {scrub(x)[:120]}): code puts right what it can", "WARN", p["id"]); stop, err = True, x
                if not str(x).startswith("money:"): p["kit_mend_asks"] -= 1      # a passing error spends none of the film's mends
                break
            _code(p, new, words, end, gentle=True); was, now_ = broken(paper, words, end), broken(new, words, end)
            if (len(now_) <= len(was)) if was else not now_: paper = new; keep(paper)      # a mend for the telling alone never breaks a sound paper
        hard = broken(paper, words, end)
    if check(paper, words, end): _code(p, paper, words, end)
    if err is not None and broken(paper, words, end): raise err      # the writer was not heard: the film waits with its paper, nothing is given away yet
    if broken(paper, words, end): _code(p, paper, words, end, hard=True)
    if left := check(paper, words, end): log(f"comic film {p['id']}: its 3D paper is drawn with {len(left)} faults of taste or less: {scrub('; '.join(left[:3]))[:200]}", "WARN", p["id"])
    return paper

def _where(bad):
    """Which shots the checker named, for the log: it is public, and a fault quotes the story's words."""
    return ", ".join(dict.fromkeys((m.group(0) if (m := re.match(r"shot \d+", str(x))) else "the paper's head") for x in bad))[:200]

def _written(p, script, v, wd, ask=None):
    """The paper by the film's own writer: asked once and kept at once, so a killed job does not pay it twice; what the checker names is mended once. Raises when it still may not be drawn."""
    from whatifs import comicwrite as CW, setfilm as SF
    ask = ask or CW._door; words, end, f = words_of(v), float(v["seconds"]), os.path.join(wd, "kitpaper.json")
    if "kitpaper" in SF._rows(p): SF._back(p, wd, "kitpaper")
    grown = {}
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as h: paper = json.load(h)
    else:
        from whatifs import kitfresh as KF, kitgrow as KG
        grown, more, chosen = KG.grow(p, wd, _told(script, v), ask)      # what the story needs and the kit lacks is made first (Waits while its stills are drawn)
        more = "\n\n".join(x for x in (more, KF.climate_lines(grown), KF.director(p)) if x)      # the climate, a look for everybody, and what the last films taught
        paper = CW.ask_read(_Purse(p, ASK_INR, KF.answer_tokens(end)), ask, "kit_paper", ORDER + _rules() + "\n\nTHE NAMES\n" + _names(grown, chosen), "THE STORY (second | words)\n" + _told(script, v) + f"\n\n{more}", _read_paper, role=ASK_ROLE)
        paper.pop("grown", None)
        if mine := KG.used(paper, grown): paper["grown"] = mine
        _tamed(p, paper, v); KF.dress(p, paper); _dump(f, paper); SF._store(p, "kitpaper", wd, ["kitpaper.json"])
    if not paper.get("mended"):
        def keep(x): _dump(f, x); SF._store(p, "kitpaper", wd, ["kitpaper.json"])
        paper = _settle(p, script, v, paper, ask, grown, keep); paper["mended"] = True; keep(paper)
    if bad := broken(paper, words, end):
        if not only(): raise RuntimeError(f"its paper still has {len(bad)} faults: {_where(bad)}")
        paper = simpler(p, paper, v, "the checker: " + "; ".join(bad[:3])); _dump(f, paper); SF._store(p, "kitpaper", wd, ["kitpaper.json"])      # only those shots, nothing painted
    from whatifs import kitfresh as KF
    KF.keep(p, paper, v)      # what it shows, second by second: for the directors after it
    return _found(paper, words, end)

def take(p, script, v, wd, ask=None):
    """Is this film the kit's? Asked once, after its voice, in the place of the painted plan: its paper brought or written, checked, and laid in the script. With only() nothing leads back to the painted road:
    the film waits, or what fails is drawn simpler. Without it: False = the painted road (said in one log line)."""
    if is_kit(script) and script.get("drawer") == DRAWER: return True      # taken before (a desk's paper lies in its script from the start and is checked here first)
    from whatifs import comicwrite as CW, models as M, setfilm as SF
    from whatifs.core import GoogleSignInDead
    if not wanted(p, script):
        if brought(p, script): raise SF.Waits("a film of the desk's that brings its 3D paper waits, it is never painted: KIT3D_ON is FALSE, a file of the kit is missing or its starts are used up")
        if only() and p.get("kit_only") and "kit3d" not in script: raise SF.Waits("the 3D kit is off or not whole: the film waits for it")
        return False
    try:
        paper = _desk_paper(p, script)
        if paper is None: paper = _written(p, script, v, wd, ask)
        else:
            if bad := broken(paper, words_of(v), float(v["seconds"])): raise RuntimeError(f"the desk's paper has {len(bad)} faults: {_where(bad)}")      # it waits and says so (brought, below): a paper of the desk's is never changed unseen
            _asked_beside(p, script, v, wd, ask)
    except (GoogleSignInDead, M.BatchLater, CW.Away, SF.Waits): raise      # Waits: the stills of its new pieces are being drawn
    except Exception as x:
        if brought(p, script): raise SF.Waits(f"a film of the desk's that brings its 3D paper waits, it is never painted: {scrub(x)[:300]}")
        if isinstance(x, CW.Held) and str(x).startswith("money:"): raise SF.Waits(str(x)) from x      # a money stop waits: the film is not given away for it
        if not only():
            if not re.search(r"paper (still )?has \d+ faults", str(x)):      # a passing error: tried again by a later job, the paper that was paid for is kept
                p["kit_errs"] = int(p.get("kit_errs") or 0) + 1
                if p["kit_errs"] < 3: p["after"] = iso(now_utc() + dt.timedelta(hours=1)); raise SF.Waits(f"3D: {type(x).__name__}: {scrub(x)[:200]}: tried again") from x
            back(p, script, scrub(x)[:300]); return False
        if not isinstance(x, CW.Held): _wait(p, now_utc(), f"its 3D paper could not be made ({type(x).__name__}: {scrub(x)[:160]})")
        paper = simpler(p, plain(script, v), v, f"the writer's paper could not be read ({scrub(x)[:120]})")      # the writer answered and was paid: no second ask, a plain paper by code
    script["drawer_was"] = script.get("drawer"); script["drawer"] = DRAWER; script["kit3d"] = paper; return True

TRIAL_ASK_INR = 92.0                # what the one ask of a trial may cost at its most: with its voice (Rs 28) Rs 120 in all (help desk 6, 2 Jan 2027)
def _asked_beside(p, script, v, wd, ask=None):
    """A trial film of the desk's (its paper says "ask_writer"): the film's writer is asked ONCE for the same seconds, and what the checker finds in both papers goes into the log as numbers. The film is drawn from the desk's paper whatever comes. Once in its life; a stop of its own; never raises."""
    if not script.get("ask_writer") or p.get("kit_asked") or not p.get("trial"): return
    from whatifs import comicwrite as CW, setfilm as SF, stagejob as SJ
    p["kit_asked"] = iso(now_utc()); SJ._keep(p)      # before it goes out: a killed job does not ask twice
    try:
        system, prompt = ORDER + _rules() + "\n\nTHE NAMES\n" + _names(), "THE STORY (second | words)\n" + _told(script, v); top = lambda inr: CW.most(ASK_ROLE, system, prompt, CW.sized(ASK_ROLE, inr, system, prompt))
        inr = ASK_INR - max(0.0, top(ASK_INR) - TRIAL_ASK_INR); most = top(inr)      # a shorter answer is allowed until it fits: two minutes need a quarter of a whole film's
        if most > TRIAL_ASK_INR + .5: raise CW.Held(f"it may cost Rs {most:.0f}, Rs {TRIAL_ASK_INR:.0f} is the most")
        got = _Purse(p, inr).call(ask or CW._door, "kit_paper", system, prompt); _dump(os.path.join(wd, "kitpaper_asked.json"), {"answer": str(got)}); SF._store(p, "kitasked", wd, ["kitpaper_asked.json"])
        paper = CW._unwrapped(_read_paper, CW._json(got)); bad = check(paper, words_of(v), float(v["seconds"])); own = script.get("kit3d") or _desk_paper(p, script)
        log(f"comic film {p['id']}: the writer's own 3D paper: {len(paper['shots'])} shots, {len(bad)} faults; the desk's: {len(own.get('shots') or ())} shots, 0 faults. At most Rs {most:.0f}; what it cost stands in the ledger. At: {_where(bad)}", "INFO", p["id"])
    except Exception as x: log(f"comic film {p['id']}: the writer's own 3D paper could not be compared: {type(x).__name__}: {scrub(x)[:200]}", "WARN", p["id"])

# ------------------------------------------------------------------ never back: simpler shots, longer waits, one letter
BROKEN = re.compile(r"there is no|not a key|not in the text|not after|before or with|not in the cast|nobody and nothing|never said where|has no rifle|as third word|is not a|it is no|no shots")      # what cannot be drawn; the rest is craft
SHOT_KEYS = ("n", "from", "to", "who", "cam", "leap", "things", "light", "in")
LEVELS = ("", "the kit's own camera", "the nearest deed and thing the kit has", "a still picture of the same people and place")

def _empty_on(paper, s, L):
    """A picture with nobody in it must look AT something: the place's first view (the checker knows no bare place)."""
    if s.get("who") or not (views := list(((L.get("places") or {}).get(s.get("in") or paper.get("place")) or {}).get("views") or ())): return
    s["cam"] = {"on": views[0]}

def _simplify(paper, n, level, L):
    """Shot n (from 1) in place, made simpler: 1 no "cam", 2 unknown deeds and faces and things made the nearest the kit has or left out, 3 the same people standing, nothing moving."""
    import difflib
    s = paper["shots"][n - 1] = {k: x for k, x in paper["shots"][n - 1].items() if k in SHOT_KEYS and k != "cam"}; _empty_on(paper, s, L)
    if level < 2: return
    deeds, faces = list(L.get("deeds") or ()), set(L.get("faces") or ()); who = {}
    for name, d in (s.get("who") or {}).items() if isinstance(s.get("who"), dict) else ():
        d = {k: x for k, x in d.items() if k in ("at", "as", "do", "look", "face")} if isinstance(d, dict) else {}
        if d.get("face") and d["face"] not in faces: d.pop("face")
        do = []
        for x in d.get("do") or [] if level < 3 else []:
            x = list(x) if isinstance(x, list) and x else [str(x)]
            if near := ([x[0]] if x[0] in deeds else difflib.get_close_matches(str(x[0]), deeds, 1, 0.6)): do.append([near[0], "+0.3", *x[2:]])
        d.pop("do", None)
        if do: d["do"] = do
        who[name] = d
    if "who" in s: s["who"] = who
    for key in ("light",) if level < 3 else ("light", "things"): s.pop(key, None)
    if isinstance(s.get("things"), dict): s["things"] = {k: x for k, x in s["things"].items() if k in (paper.get("things") or {})}

def _head(paper, L):
    """The head's names the kit lacks: the nearest it has, else left out."""
    import difflib
    places, things, looks = list(L.get("places") or ()), list(L.get("things") or ()), set(L.get("looks") or ())
    if places and paper.get("place") not in places: paper["place"] = (difflib.get_close_matches(str(paper.get("place")), places, 1, 0.4) or places)[0]
    for name, d in list((paper.get("things") or {}).items()):
        if not isinstance(d, dict) or d.get("is") not in things:
            near = difflib.get_close_matches(str((d or {}).get("is") if isinstance(d, dict) else name), things, 1, 0.6)
            if near: paper["things"][name] = {**(d if isinstance(d, dict) else {}), "is": near[0]}
            else: del paper["things"][name]
    for c, d in list((paper.get("cast") or {}).items()):
        if not isinstance(d, dict): paper["cast"][c] = {}
        elif isinstance(d.get("look"), dict) and looks: d["look"] = {k: x for k, x in d["look"].items() if k in looks}

def _bare(paper, L):
    """The last way: the same place, people and cuts; everybody gets a spot where first seen, nothing is done, nothing moves."""
    spots = [n for n, d in ((L.get("places") or {}).get(paper.get("place")) or {}).get("spots", {}).items() if "stand" in (d.get("fits") or "stand")]
    G = _groups(paper); people = list(paper.get("cast") or {}); had, shots = set(), []
    for i, s in enumerate(paper.get("shots") or []):
        s = s if isinstance(s, dict) else {}; who = {}
        for name in [x for k in (s.get("who") or {}) for x in G.get(k, [k]) if x in people] if isinstance(s.get("who"), dict) else []:
            who[name] = {} if name in had or not spots else {"at": spots[len(had) % len(spots)]}; had.add(name)
        shots.append({"from": s.get("from", "+0" if not i else "+3"), "who": who}); _empty_on(paper, shots[-1], L)
    return {**{k: x for k, x in paper.items() if k in ("title", "place", "cast", "grown", "climate")}, "shots": shots}

def plain(script, v):
    """A paper made by code where the writer gave none that can be read: one shot a line of the story, one person in one place."""
    places = list(lists().get("places") or ()); W, L = v["clock"].get("words") or [], v["clock"].get("lines") or []; shots, last = [], -9.0
    for c in L:
        t = float(W[int(c["first"])]["t0"]) if int(c["first"]) < len(W) else last + 4
        if t - last >= 1: shots.append({"from": "+0" if not shots else f"+{t - max(last, 0):.2f}", "who": {"man": {}}, "cam": {"size": ("wide", "waist", "face")[len(shots) % 3]}}); last = t if shots[1:] else 0.0
    return {"place": places[0] if places else "", "cast": {"man": {}}, "shots": shots or [{"from": "+0", "who": {"man": {}}}]}

def simpler(p, paper, v, why):
    """A paper that still fails: only its failing shots are made simpler by code, step by step, until the kit can draw them; no new paper and nobody asked."""
    words, end = words_of(v), float(v["seconds"]); L = lists(paper.get("grown")); lvl = dict(p.get("kit_simple") or {})
    _head(paper, L)
    for i, s in enumerate(paper.get("shots") or []):
        if not isinstance(s, dict): paper["shots"][i] = {"from": "+3", "who": {}}
    tried = {}
    for _n in range(12):      # a shot that still fails goes one step further; new faults a step brings are met in the next turn
        bad = [x for x in check(paper, words, end) if BROKEN.search(x)]      # craft (a long shot, a still one) stops no film and makes no shot poorer
        failing = {int(m[1]): x for x in bad if (m := re.match(r"shot (\d+)", x))}
        if not (turn := [n for n in sorted(failing) if 1 <= n <= len(paper["shots"]) and tried.get(n, 0) < 3]): break
        for n in turn:
            if re.search(r"not in the text after|not after the shot|before or with", failing[n]): paper["shots"][n - 1] = {**paper["shots"][n - 1], "from": "+2.0" if n > 1 else "+0"}
            tried[n] = tried.get(n, 0) + 1; _simplify(paper, n, tried[n], L); lvl[str(n)] = max(tried[n], int(lvl.get(str(n)) or 0))
    if any(BROKEN.search(x) for x in check(paper, words, end)):
        paper = _bare(paper, L); lvl = {str(n + 1): 3 for n in range(len(paper["shots"]))}
        if left := [x for x in check(paper, words, end) if BROKEN.search(x)]: _wait(p, now_utc(), f"its paper cannot be drawn even plain: {'; '.join(left[:3])[:200]}")
    p["kit_simple"] = lvl; _letter(p, len(paper["shots"]), why); return paper

def _letter(p, shots, why):
    """More than one shot in ten had to be made simpler (or, shots = 0, nothing moved for a day): one letter a film, which shots and why. The film goes on."""
    lvl = p.get("kit_simple") or {}
    log(f"comic film {p['id']}: 3D: {why[:200]}; simpler shots: {', '.join(sorted(lvl, key=int)) or 'none'}", "WARN", p["id"])
    if shots and len(lvl) * 10 <= shots: return
    try:
        from whatifs import notify as NT
        which = "; ".join(f"shot {n}: {LEVELS[int(lvl[n])]}" for n in sorted(lvl, key=int)[:20]) + (f"; and {len(lvl) - 20} more" if len(lvl) > 20 else "")
        text = f"The 3D film '{p.get('title') or p.get('id')}': " + (f"{len(lvl)} of {shots} shots were made simpler ({which}). Why: " if shots else "") + f"{scrub(why)[:300]}. It goes on by itself; it is never painted."
        NT.send("model_rerouted", text, tier="now", default="it goes on", expires_h=72, dedupe_key=f"kit_{'simple' if shots else 'still'}|{p['id']}")
    except Exception as x: log(f"kit3d: the letter was not sent ({scrub(x)[:120]})", "WARN")

def _wait(p, now, why):
    """Machines, GitHub or a store away: the film waits 1, 2, 4, then 8 hours and tries again, what is made is kept, the next story takes its turn meanwhile (p["after"]). Always ends in Waits."""
    from whatifs import setfilm as SF, stagejob as SJ
    n = p["kit_wait_n"] = int(p.get("kit_wait_n") or 0) + 1; h = min(2 ** (n - 1), 8); since = p.get("kit_still") or iso(now)
    p.update(after=iso(now + dt.timedelta(hours=h)), kit_still=since, kit_drawing=None); p.pop("kit_ran", None)
    if now - parse_iso(since) >= dt.timedelta(hours=24): _letter(p, 0, f"nothing has moved for 24 hours: {why}")
    SJ._keep(p); raise SF.Waits(f"3D: {why}: tried again in {h} h")

def _probe(script, v, seg, d):
    """A piece that did not draw: which of its shots? Three pictures of each are tried alone. [] = none alone, or all of them (then it is the machine, not the shots)."""
    paper = closed(script["kit3d"], v); words, end = words_of(v), float(v["seconds"]); from whatifs import comicstage as CG
    Q = [q for q in timed(script["kit3d"], words, end)[0] if int(round(q["a"] * FPS)) < seg["to"] and int(round(q["b"] * FPS)) > seg["from"]]; bad = []
    for q in Q if not script["kit3d"].get("scene") else []:
        a, b = max(seg["from"], int(round(q["a"] * FPS))), min(seg["to"], int(round(q["b"] * FPS))); t = tempfile.mkdtemp(prefix="kit_try_", dir=d)
        try:
            for n in dict.fromkeys((a, (a + b) // 2, max(a, b - 1))): run_draw(paper, words, t, n, n + 1, size=_size(), procs=1, limit=600)
        except (CG.NotDrawn, subprocess.SubprocessError): bad.append(q["n"] + 1)
        finally: shutil.rmtree(t, ignore_errors=True)
    return [] if len(Q) > 1 and len(bad) == len(Q) else bad

def back(p, script, why):
    """THE WAY BACK: this film is painted, as ever. Said in one log line and on the film's record."""
    log(f"comic film {p['id']}: the 3D road is left: {why}: it is painted", "WARN", p["id"])
    if script.get("drawer") == DRAWER: script["drawer"] = script.pop("drawer_was", None) or "stage"
    script["kit3d"] = None; script.pop("kit3d_was", None); p["kit3d_back"] = str(why)[:300]; p.pop("kit3d_drawn", None); _tell_back(p, why)

def _lately(now=None, days=None):
    """[the papers of the films the 3D road had in hand], the newest first: drawn by it (kit3d_drawn) or given back (kit3d_back)."""
    from whatifs import comicfilm as CF
    now = now or now_utc(); at = lambda d: str(d.get("begun") or d.get("ts") or ""); P = [dict(d, ts=r.get("ts")) for r, d in CF.papers() if d.get("kit3d_back") or d.get("kit3d_drawn")]
    return sorted((d for d in P if days is None or (t := parse_iso(at(d))) and now - t <= dt.timedelta(days=days)), key=at, reverse=True)

def _tell_back(p, why):
    """A film given back is said to a person: one card a week, and a loud one once two films in a row came back (then it is no accident of one film). Never a stop."""
    try:
        from whatifs import notify as NT, worse as WS
        WS.note(p, "kit_back", str(why)); row = 1
        for d in _lately():
            if d.get("id") == p.get("id"): continue
            if d.get("kit3d_drawn"): break
            row += 1
        week = now_utc().strftime("%G-W%V"); name = p.get("title") or p.get("id")
        text = f"The film '{name}' is painted, not drawn in 3D: {scrub(why)[:200]}. It goes on by itself." + (f" That is {row} films in a row: the 3D drawing itself seems to be broken, and each such film pays for its 3D plan and then for its paintings." if row > 1 else "")
        NT.send("model_rerouted", text, tier="now" if row > 1 else "week", default="it is painted", expires_h=24 * 7, urgent=row > 1, dedupe_key=f"kit_back|{'row' if row > 1 else 'one'}|{week}")
    except Exception as x: log(f"kit3d: nobody was told that a film is painted instead ({scrub(x)[:120]})", "WARN")

def week_line(now=None):
    """[one line for the weekly mail], [] where the 3D road had no film."""
    try: P = _lately(now, 7)
    except Exception: return []
    drawn = sum(bool(d.get("kit3d_drawn")) for d in P); return [f"Films in 3D this week: {drawn} drawn, {len(P) - drawn} painted instead."] if P else []


# ------------------------------------------------------------------ the pieces and their names
def kit_mark():
    """What draws: every file of the kit that makes a picture. A change in it draws anew."""
    h = hashlib.md5()
    for n in sorted(os.listdir(HERE)):
        if n.endswith((".js", ".mjs", ".html")):
            with open(os.path.join(HERE, n), "rb") as f: h.update(n.encode() + b"\0" + f.read().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()[:12]

def _before(shots, k, paper):
    """Where everybody and everything of a piece comes from: for each one seen in it, what the shots since his last given spot said of him."""
    G = _groups(paper); flat = lambda names: {x for n in names for x in G.get(n, [n])}
    seen = set().union(*[flat((q["shot"].get("who") or {}).keys()) for q in shots[k["from"]:k["to"]]]) if k["to"] > k["from"] else set(); out = {}
    for q in reversed(shots[:k["from"]]):
        for who, d in (q["shot"].get("who") or {}).items() if isinstance(q["shot"].get("who"), dict) else ():
            for x in G.get(who, [who]):
                if x in seen and not any(isinstance(z[1], dict) and "at" in z[1] for z in out.get(x, [])): out.setdefault(x, []).append([round(q["a"], 3), d, [y for y in q["do"] if y[1] == who]])
    return {"who": out, "things": [[round(q["a"], 3), q["shot"]["things"]] for q in shots[:k["from"]] if q["shot"].get("things")], "in": next((q["shot"]["in"] for q in reversed(shots[:k["from"]]) if q["shot"].get("in")), "")}

def pieces(script, v, size=SIZE):
    """[{"from", "to", "frames", "name"}]: the film in runs of whole shots of about PIECE_S, in pictures of the film; a scene typed by hand is cut by the seconds alone."""
    from whatifs import paintfilm as PF
    paper, words, end = script["kit3d"], words_of(v), float(PF.whole(script, v)["seconds"]); last = int(round(end * FPS)); mark = kit_mark(); runs = []
    if paper.get("scene"):
        shots = []; step = int(PIECE_S * FPS); runs = [{"from": a, "to": min(a + step, last)} for a in range(0, last, step)]
        if len(runs) > 1 and runs[-1]["to"] - runs[-1]["from"] < step // 3: runs[-2]["to"] = last; del runs[-1]
    else:
        shots, _bad = timed(paper, words, end)
        for n, q in enumerate(shots):
            a, b = int(round(q["a"] * FPS)), last if n == len(shots) - 1 else int(round(q["b"] * FPS))
            if runs and runs[-1]["to"] - runs[-1]["from"] + b - a <= PIECE_S * FPS: runs[-1]["to"] = b; runs[-1]["s"]["to"] = n + 1
            else: runs.append({"from": a, "to": b, "s": {"from": n, "to": n + 1}})
    out = []
    for i, r in enumerate(runs):
        what = {"head": {k: x for k, x in paper.items() if k not in ("shots", *OURS)}, "run": [r["from"], r["to"]], "size": list(size), "fps": FPS, "kit": mark}
        if "s" in r:
            a, b = r["from"] / FPS, r["to"] / FPS
            what.update(shots=[[round(q["a"], 3), round(q["b"], 3), q["shot"], q["do"]] for q in shots[r["s"]["from"]:r["s"]["to"]]], before=_before(shots, r["s"], paper), words=[w for w in words if a - 1 <= w[0] < b + 1])
        out.append({"from": r["from"], "to": r["to"], "frames": r["to"] - r["from"], "name": f"kscene{i:03d}_" + hashlib.md5(json.dumps(what, sort_keys=True).encode()).hexdigest()[:12] + ".mp4"})
    return out

def lives_on(script, v):
    """The mark of a 3D film that lives on after its last word, as a painted one does (paintfilm.END_TAIL_S): its last shot goes on, nobody speaks, the music goes, and the small closing lines stand there. Made once; a film begun before it has none."""
    from whatifs import paintfilm as PF
    end = PF._last_word(v)
    if is_kit(script) and end is not None and "tail_to" not in script["kit3d"]:
        said, card = PF._end_lines(script); card_s, secs = PF._end_secs(said, card); script["kit3d"]["tail_to"] = round(end + max(PF.END_TAIL_S, card_s + sum(secs)), 3)
    return PF.tail_to(script)

def writing(script, v):
    """[(words, box, from, to)] in film seconds: what a painted film writes over its picture (paintfilm._sub_ask): the hero's joke with Subscribe, and in the tail whose idea it was, the one small ask and the film to watch next. Never a stop."""
    from whatifs import comicwrite as CW, paintfilm as PF
    out = []
    try:
        end = float(PF.whole(script, v)["seconds"]); joke = CW.sub_lines((script or {}).get("paper") or {})[0]
        if joke and S("SMALL_WRITING_ON", bool) and S("SUB_JOKE_ON", bool) and (at := PF._joke_at([{"fps": FPS, "from": 0, "to": int(round(end * FPS)), "shot_from": 0, "plan": {}}], script, v)): out.append((joke, PF.SUB_JOKE_BOX, *at))
    except Exception as x: log(f"kit3d: the joke with Subscribe was not written ({scrub(x)[:120]})", "WARN")
    try:
        if PF.tail_to(script):
            said, card = PF._end_lines(script); card_s, secs = PF._end_secs(said, card); t = PF.tail_to(script) - sum(secs)
            if card: out.append((card, PF.IDEA_BOX, max(0.0, t - card_s), t))
            for (words, _mark), s in zip(said, secs): out.append((words, PF.SUB_BOX, t, t + s)); t += s
    except Exception as x: log(f"kit3d: the closing lines were not written ({scrub(x)[:120]})", "WARN")
    return out

def _letters(words, box, size, path):
    """The words as large as the box takes them, light with a dark edge, on a clear picture of the film's size."""
    from PIL import Image, ImageDraw
    from whatifs import media as ME
    w, h = size; x0, y0, x1, y1 = box[0] * w, box[1] * h, box[2] * w, box[3] * h; im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im); px = int(y1 - y0)
    while px > 12:
        f = ME.font(px); edge = max(2, px // 12); q = d.textbbox((0, 0), words, font=f, stroke_width=edge)
        if q[2] - q[0] <= x1 - x0 and q[3] - q[1] <= y1 - y0: break
        px -= 2
    d.text(((x0 + x1 - q[2] - q[0]) / 2, (y0 + y1 - q[3] - q[1]) / 2), words, font=f, fill=(244, 244, 244, 255), stroke_width=edge, stroke_fill=(20, 12, 16, 255)); im.save(path)

def written(path, seg, said):
    """The piece with the writing that falls into it, in a file beside it (the kept piece stays bare); one that fails is a log line and the bare piece."""
    from whatifs import comicstage as CG, stagejob as SJ, truecolour as TC
    a, b = seg["from"] / FPS, seg["to"] / FPS; here = [q for q in said if q[2] < b and q[3] > a]
    if not here: return path
    out = path[:-4] + ".said.mp4"; pics = []
    try:
        for n, (words, box, _a, _b) in enumerate(here): pics.append(f"{out}.{n}.png"); _letters(words, box, SIZE, pics[-1])
        chain, was = [], "0:v"
        for n, q in enumerate(here): chain.append(f"[{was}][{n + 1}:v]overlay=0:0:enable='between(t,{max(0.0, q[2] - a):.3f},{q[3] - a:.3f})'[v{n}]"); was = f"v{n}"
        chain.append(f"[{was}]{TC.SAYS},format=yuv420p[said]")      # ffmpeg takes no -vf beside a filter graph: until 2 Jan 2027 it refused, and no closing line was ever written
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, *(x for f in pics for x in ("-i", f)), "-filter_complex", ";".join(chain), "-map", "[said]", "-an", "-frames:v", str(seg["frames"]), *CG.code_words(FPS, SIZE)[2:], out], check=True, timeout=1800)
        if SJ._shape(out) != (*SIZE, seg["frames"]): raise ValueError("the piece came out with another shape")
        return out
    except Exception as x: log(f"kit3d: {', '.join(q[0] for q in here)[:120]}: not written over the picture ({scrub(x)[:160]})", "WARN"); return path
    finally:
        for f in pics:
            if os.path.exists(f): os.remove(f)

def shares(segs, n=MACHINES):
    """[the pieces of machine 0, ...]: the longest first, each to the machine with the fewest pictures so far; the same on every machine."""
    load, whose = [0] * n, [[] for _ in range(n)]
    for i in sorted(range(len(segs)), key=lambda i: (-segs[i]["frames"], i)): m = load.index(min(load)); load[m] += segs[i]["frames"]; whose[m].append(i)
    return whose

def _missing(p, segs):
    from whatifs import setfilm as SF
    kept = {k: json.loads(r.get("json") or "{}").get("file") for k, r in SF._rows(p).items() if k.startswith("kscene")}
    return [i for i, s in enumerate(segs) if kept.get(WHAT.format(i)) != s["name"]]


# ------------------------------------------------------------------ the drawing
CHROME_KNOWN = ("159.0.8154.112", "6b10f4a9d82f26bff4c2ad4884f3ff955245de7cd8c9ec0745eee485fdd2f4eb")      # the Chrome this kit was proven with (2 Jan 2027), as Google keeps it for tests, and the sha256 of its file
def _chrome_known():
    """That very Chrome on this machine, "" where it cannot be had. Only asked for when the machine's own one did not draw: GitHub renews that one every few weeks, and no person should have to notice."""
    import urllib.request, zipfile
    if not sys.platform.startswith("linux"): return ""
    v, sha = CHROME_KNOWN; d = os.path.join(tempfile.gettempdir(), f"kit_chrome_{v}"); exe = os.path.join(d, "chrome-linux64", "chrome")
    if os.path.isfile(exe): return exe
    f = d + ".zip"
    try:
        urllib.request.urlretrieve(f"https://storage.googleapis.com/chrome-for-testing-public/{v}/linux64/chrome-linux64.zip", f); h = hashlib.sha256()
        with open(f, "rb") as x:
            for part_ in iter(lambda: x.read(1 << 20), b""): h.update(part_)
        if h.hexdigest() != sha: raise ValueError("its file is not the one we know")
        with zipfile.ZipFile(f) as z:
            z.extractall(d)
            for i in z.infolist():
                if (mode := i.external_attr >> 16 & 0o777): os.chmod(os.path.join(d, i.filename), mode)      # zipfile forgets what may be run
        return exe
    except Exception as x: log(f"kit3d: the Chrome we know could not be had ({scrub(x)[:160]})", "WARN"); return ""
    finally:
        if os.path.exists(f): os.remove(f)

WAYS_S = 1200      # a piece that failed within so many seconds is tried in another way at once; one that stood for longer is left to the next start
def drawn(paper, words, out, a, b, size=SIZE, more=()):
    """run_draw, and where it fails the two other ways at once: the slower drawing engine, then the Chrome we know. The first reason is the one that is told."""
    from whatifs import comicstage as CG
    t, first = time.monotonic(), None
    for way in ("", "swift", "known"):
        chrome = _chrome_known() if way == "known" else ""
        if way == "known" and not chrome: break
        try:
            got = run_draw(paper, words, out, a, b, size=size, more=(*more, "gl=swift") if way == "swift" else more, **({"chrome": chrome} if chrome else {}))
            if first: log(f"kit3d: pictures {a} to {b} came only in another way ({'the slower drawing engine' if way == 'swift' else 'the Chrome we know'}); the first way said: {scrub(first)[:300]}", "WARN")
            return got
        except CG.NotDrawn as x:
            first = first or x
            if time.monotonic() - t > WAYS_S: break
            shutil.rmtree(out, ignore_errors=True)
    raise first

def run_draw(paper, words, out, a, b, size=SIZE, procs=BROWSERS, limit=5000, more=(), chrome=""):
    """Pictures a to b of the film into the folder out, by the kit's draw.mjs; its last line says how it went."""
    from whatifs import comicstage as CG
    CG.ready(); os.makedirs(out, exist_ok=True); paper = soft(paper)
    f, w = os.path.join(out, "paper.json"), os.path.join(out, "words.json"); _dump(f, paper); _dump(w, words)
    cmd = ["node", os.path.join(HERE, "draw.mjs"), f"out={out}", f"from={a}", f"to={b}", f"procs={procs}", f"limit={limit}", f"w={size[0]}", f"h={size[1]}", f"scene={'scene_' + paper['scene'] if paper.get('scene') else PLAYER}", f"paper={f}", f"words={w}", *more]
    try: r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit + 120, **({"env": dict(os.environ, CHROME=chrome)} if chrome else {}))
    except subprocess.TimeoutExpired: raise CG.NotDrawn(f"the 3D drawer did not end within {limit + 120} seconds")
    lines = [x for x in (r.stdout or "").splitlines() if x.strip()]
    try: got = json.loads(lines[-1]); missing = int(got["missing"])
    except (IndexError, KeyError, TypeError, ValueError): raise CG.NotDrawn(f"the 3D drawer gave no report: {((r.stderr or '').strip() or (lines[-1] if lines else 'it said nothing'))[-600:]}")
    if missing: raise CG.NotDrawn(f"{missing} pictures are missing: {got.get('why') or 'no reason given'}")
    if dark := _black(out, a, b): raise CG.NotDrawn(f"{dark} black pictures")
    got["again"] = [x[8:200] for x in lines if x.startswith("browser ")][:5]
    got["lost"] = sorted({int(m[1]) for x in lines if (m := LOST.match(x))})      # shots (from 1) the phone planner found no clean place for
    f = os.path.join(out, "faces.json"); got["faces"] = []
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as h: got["faces"] = json.load(h)
    got["shots"] = shots_left(lines)
    for x in got["shots"]: log(f"kit3d: KITSHOT {json.dumps(x)[:300]}", "WARN")
    return got

def shots_left(lines):
    """[{"shot": n, "why": ...}]: the shots the drawer could not draw as written (it held a picture instead), one line each; only they need to be ordered again, more simply."""
    out = {}
    for x in lines:
        if "KITSHOT {" not in x: continue
        try: row = json.loads(x.split("KITSHOT ", 1)[1]); out.setdefault(int(row["shot"]), {"shot": int(row["shot"]), "why": str(row.get("why") or "")[:200]})
        except (ValueError, KeyError, TypeError): continue
    return [out[n] for n in sorted(out)]

def _black(out, a, b):
    """How many of the pictures are black from edge to edge (a browser that lost its card gives such ones): every one is read, small (until 2 Jan 2027 every tenth: black ones between them passed)."""
    from PIL import Image
    def dark(n):
        with Image.open(os.path.join(out, f"f{n:05d}.jpg")) as im: im.draft("L", (240, 135)); return im.convert("L").resize((16, 9)).getextrema()[1] < 6
    return sum(dark(n) for n in range(a, b))

def draw(paper, words, a, b, path, size=SIZE):
    """Pictures a to b as one silent film in the one shape all film pieces have, written beside and then put in its place."""
    from whatifs import comicstage as CG
    d = tempfile.mkdtemp(prefix="kit3d_"); part = path + ".part.mp4"; upright = size[1] > size[0]
    try:
        got = drawn(paper, words, d, a, b, size=size, more=("up=1",) if upright else ())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(a), "-i", os.path.join(d, "f%05d.jpg"), "-frames:v", str(b - a), *CG.code_words(FPS, size), part], check=True, timeout=1800)
        os.replace(part, path)
        return got
    finally:
        shutil.rmtree(d, ignore_errors=True)
        if os.path.exists(part): os.remove(part)

def _size():
    from whatifs import machine_time as MT
    return SMALL if MT.repo_public() is False else SIZE      # once the machines' minutes are counted it is drawn smaller and enlarged, as the stage is

TRIAL = "trial"      # the film's id that stands for the week's test drawing
def trial_papers():
    """[(place, paper, words)]: one grown-up, two shots, two seconds and a half, in every place the kit has, made from the kit's own lists so that it grows with them. No story, no seller, nothing kept."""
    with open(os.path.join(HERE, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    words = [[round(.4 * i, 2), w] for i, w in enumerate("one two three four five six seven".split())]; out = []
    for pl, d in L["places"].items():
        at = next(n for n, x in d["spots"].items() if "stand" in (x.get("fits") or ()))
        out.append((pl, {"place": pl, "cast": {"a": {}}, "shots": [{"from": "+0", "who": {"a": {"at": at, "as": "stand", "look": "camera", "face": "watch"}}, "cam": {"size": ["full", "bust"]}},
                                                                     {"from": "four", "who": {"a": {"do": [["laugh", "+0.1"]]}}, "cam": {"size": "face"}}]}, words))
    return out

def trial_due(now=None):
    """Is the week's test drawing due: the road is on, no film was drawn by it for seven days, and none was tried in them. One that came out red is tried again the next day, so that its repair is asked for in days, not weeks (tools/repair.py _stage_calls)."""
    now = now or now_utc()
    if not on() or any(d.get("kit3d_drawn") for d in _lately(now, 7)): return False
    at, _, how = str(S("KIT3D_TRIAL") or "").partition("|"); t = parse_iso(at)
    return not t or now - t >= (dt.timedelta(days=7) if how == "green" else dt.timedelta(hours=20))

def trial_start(now=None):
    """Asked by every tick: the week's test drawing is started on GitHub's machine when it is due."""
    from whatifs import builds as BLD
    now = now or now_utc()
    if not trial_due(now) or not BLD.dispatch(FLOW, {"film": TRIAL}): return False
    set_setting("KIT3D_TRIAL", iso(now) + "|asked"); return True

def trial(now=None):
    """The week's test drawing: every place of the kit drawn for two seconds and a half, so that a broken drawer is found and its repair asked for before a film needs it. Red = one card a week and a red job."""
    from whatifs import comicstage as CG, notify as NT, stagejob as SJ
    now = now or now_utc(); bad, n = [], int(2.5 * FPS)
    for pl, paper, words in trial_papers():
        with tempfile.TemporaryDirectory(prefix="kit_trial_") as d:
            f = os.path.join(d, "trial.mp4")
            try:
                got = draw(paper, words, 0, n, f, size=_size())
                if SJ._shape(f)[2] != n: raise CG.NotDrawn(f"{SJ._shape(f)[2]} pictures of {n}")
                log(f"kit3d: the week's test drawing, {pl}: {n} pictures, {got.get('a_picture')} s each")
            except Exception as x: bad.append(f"{pl}: {scrub(x)[:600]}")
    set_setting("KIT3D_TRIAL", iso(now) + ("|red" if bad else "|green"))
    if bad:
        try: NT.send("model_rerouted", f"The week's test drawing of our 3D kit failed: {bad[0][:200]} It is tried again tomorrow and its repair is asked for by itself. Until then a film in 3D would be painted instead.", tier="week", default="a film is painted until it is mended", expires_h=24 * 7, dedupe_key=f"kit_trial|{now.strftime('%G-W%V')}")
        except Exception as x: log(f"kit3d: nobody was told of the red test drawing ({scrub(x)[:120]})", "WARN")
    return {"ok": not bad, "made": 0, "failed": bad, "why": "; ".join(bad)}

def told(r):
    """A machine that drew none of its pieces ends red, with the drawer's own words (the script, its line) for the Repair Bot; one that drew some ends green: the film asks again for the rest. Gives r back."""
    if isinstance(r, dict) and r.get("failed") and not r.get("made"):
        from whatifs import comicstage as CG
        raise CG.NotDrawn(f"the 3D drawer (whatifs/stage3d) drew none of {len(r['failed'])} pieces: {str(r.get('why') or '')[:1500]}")
    return r

def part(film, k, now=None):
    """Machine k's share (kit3d.yml): its pieces that are not kept yet, the longest first, each kept at once. One that fails is named and the next is drawn: the film's own job asks again."""
    from whatifs import comicstage as CG, setfilm as SF, stagejob as SJ
    if film == TRIAL: return trial(now) if k == 0 else {"ok": True, "made": 0}
    now = now or now_utc(); p, why = SJ._film(film, now)
    if not p:
        from whatifs import kitgrow as KG
        if q := KG.waiting_draw(film): return KG.stills(q, k, os.path.join(WORK, f"{q['id']}_kit{k}"))      # the stills of a waiting paper's new pieces
        log(f"kit3d: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_kit{k}")
    if p.get("kit_grow_draw"): from whatifs import kitgrow as KG; return KG.stills(p, k, wd)
    _rows, v, script = _load(p, wd)
    if not is_kit(script): return {"ok": False, "why": "it is no film of the 3D kit"}
    from whatifs import paintfilm as PF; v = PF.whole(script, v)      # the last shot goes on to the end of the tail
    segs = pieces(script, v); left = set(_missing(p, segs)); d = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(d, exist_ok=True); made, bad, said = 0, [], []
    for i in shares(segs)[k] if 0 <= k < MACHINES else ():
        if i not in left: continue
        s = segs[i]
        try: got = draw(closed(script["kit3d"], v), words_of(v), s["from"], s["to"], os.path.join(d, s["name"]), size=_size())
        except (CG.NotDrawn, subprocess.SubprocessError, OSError) as x:
            bad.append(i); said.append(scrub(x)[:700]); log(f"kit3d: {p['id']} piece {i}: {scrub(x)[:300]}", "WARN", p["id"])
            if only() and (shots := _probe(script, v, s, d)): SF.SPL._row(SF.MADE, f"{p['id']}|kbad{i:03d}", json=SF.SPL._js({"name": s["name"], "shots": shots, "why": scrub(x)[:200]}))
            continue
        SF._store(p, WHAT.format(i), wd, [os.path.join("silent.mp4.scenes", s["name"])], {"file": s["name"]}); made += 1
        log(f"kit3d: {p['id']} piece {i}: {s['frames']} pictures, {got.get('a_picture')} s each, {got.get('restarts')} restarts {' | '.join(got.get('again') or ())[:300]}", "INFO", p["id"])
    log(f"kit3d: {p['id']} machine {k}: {made} pieces drawn, {len(bad)} failed", "INFO", p["id"]); return {"ok": not bad, "made": made, "failed": bad, **({"why": said[0]} if said else {})}

def closed(paper, v):
    """The paper with its last shot ending with the film, as the player needs it."""
    if paper.get("scene") or not paper.get("shots"): return paper
    paper = soft(paper); shots, _ = timed(paper, words_of(v), float(v["seconds"])); new = dict(paper, shots=list(paper["shots"]))
    if shots: new["shots"][-1] = dict(new["shots"][-1], to=f"+{max(0.1, float(v['seconds']) - shots[-1]['a']):.2f}")
    return new

def _load(p, wd):
    from whatifs import stagejob as SJ
    rows, clock, script = SJ._load(p, wd)
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: v = json.load(f)
    return rows, v, script


# ------------------------------------------------------------------ the film's own job: asked, waited for, joined
def _ask(p, script, wd, left, now):
    """The machines are asked for what is missing; it always ends in Waits."""
    from whatifs import builds as BLD, machine_time as MT, setfilm as SF, stagejob as SJ
    r = MT.reading(now)
    if MT.repo_public() is False and r["fresh"] and r["used"] <= r["limit"] + 0.5 and r["left"] - JOB_USD < r["reserve"]:
        (_wait(p, now, f"USD {r['left']:.2f} of machine time is left this month and the clock needs USD {r['reserve']:.2f}") if only() else _give_up(p, script, wd, f"USD {r['left']:.2f} of machine time is left this month and the clock needs USD {r['reserve']:.2f}"))
    if not BLD.dispatch(FLOW, {"film": p["id"]}):
        if only(): _wait(p, now, "the 3D machines did not start")
        n = p["kit_nostart"] = int(p.get("kit_nostart") or 0) + 1; SJ._keep(p)      # counted: one letter at the sixth time, the end at the twelfth
        if n == 6: _letter(p, 0, "the 3D machines could not be started six times")
        if n >= 12: _give_up(p, script, wd, "the 3D machines could not be started twelve times")
        raise SF.Waits("the 3D machines did not start: the next job asks again")
    p.pop("kit_ran", None); p.pop("kit_nostart", None); p["kit_left"] = len(left)
    p.update(kit_drawing=iso(now), kit_draws=int(p.get("kit_draws") or 0) + 1, kit_ever=_ever(p) + 1); SJ._keep(p); raise SF.Waits(f"its 3D pictures are being drawn: {len(left)} pieces")

def _give_up(p, script, wd, why):
    """The kit did not bring the film: it is painted by its next job, its story, voice and place in the queue untouched."""
    from whatifs import setfilm as SF, stagejob as SJ
    if isinstance(script.get("kit3d_was"), dict): _as_it_was(p, script, wd)
    if brought(p, script): p.update(kit_drawing=None); SJ._keep(p); raise SF.Waits(f"a film of the desk's that brings its 3D paper waits, it is never painted: its 3D pictures did not come ({why})")
    back(p, script, why); script.pop("pictures", None); p.update(kit_drawing=None, kit_draws=0)
    _dump(os.path.join(wd, "script.json"), script); SF._store(p, "script", wd, ["script.json"]); SJ._keep(p); raise SF.Waits(f"its 3D pictures did not come ({why}): it is painted from its next job on")

def _as_it_was(p, script, wd):
    """Only its mended shots could not be drawn (no start or no machine time is left): the film it had is taken back, never painted whole for a mend. The kept film is put down as this round's own: a piece of it may be gone by now, and nothing of it is drawn again."""
    from whatifs import comicfilm as CF, setfilm as SF, stagejob as SJ
    script["kit3d"] = script.pop("kit3d_was"); _dump(os.path.join(wd, "script.json"), script); SF._store(p, "script", wd, ["script.json"])
    if "film" in SF._rows(p) and "film" in (had := SF._back(p, wd, "film")): SF._store(p, "film", wd, ["film.mp4", "comic.json"], dict(had["film"], of=CF._of(p)))
    for key in ("kit_wait_n", "kit_still", "kit_left", "kit_ran"): p.pop(key, None)
    p.update(kit_drawing=None, kit_draws=0, filmed=int(p.get("rounds") or 0)); SJ._keep(p)
    log(f"comic film {p['id']}: its mended 3D shots could not be drawn: it stands as it was before them", "WARN", p["id"]); raise SF.Waits("its mended 3D shots could not be drawn: the next job takes the film as it was")

def scenes(p, script, v, wd, now=None):
    """The film without sound, joined from its pieces, or Waits while the machines draw them; asked again when WAIT_H brought no end; after STARTS the painted road takes it."""
    from whatifs import comicstage as CG, filefix as FIX, setfilm as SF, stagejob as SJ
    now = now or now_utc(); segs = pieces(script, v); left = _missing(p, segs); d = os.path.join(wd, "silent.mp4.scenes"); rnd = f"{int(p.get('rounds') or 0)}.{int(p.get('again') or 0)}.{hashlib.md5(''.join(s['name'] for s in segs).encode()).hexdigest()[:8]}"
    if left and only():      # a shot that a machine could not draw is made simpler, that shot only
        rows, lvl, change = SF._rows(p), p.setdefault("kit_simple", {}), {}
        for i in left:
            x = json.loads((rows.get(f"kbad{i:03d}") or {}).get("json") or "{}")
            if x.get("name") == segs[i]["name"]: change.update({n: x.get("why") for n in x.get("shots") or [] if int(lvl.get(str(n)) or 0) < 3})
        if not change and len(left) <= 2 and int(p.get("kit_wait_n") or 0) >= STARTS and not p.get("kit_bare") and not script["kit3d"].get("scene"):      # no shot was named and one or two pieces never come: their shots are drawn plain, once a film
            p["kit_bare"] = 1
            for n, q in enumerate(timed(script["kit3d"], words_of(v), float(v["seconds"]))[0], 1):
                if any(int(round(q["a"] * FPS)) < segs[i]["to"] and int(round(q["b"] * FPS)) > segs[i]["from"] for i in left): change[n] = "its piece never came"; lvl[str(n)] = 2
        if change:
            L = lists(script["kit3d"].get("grown")); script["kit3d"] = dict(script["kit3d"], shots=list(script["kit3d"]["shots"]))
            for n in change: lvl[str(n)] = int(lvl.get(str(n)) or 0) + 1; _simplify(script["kit3d"], n, lvl[str(n)], L)
            _dump(os.path.join(wd, "script.json"), script); SF._store(p, "script", wd, ["script.json"]); _letter(p, len(script["kit3d"]["shots"]), f"could not be drawn: {next(iter(change.values()))}")
            segs = pieces(script, v); left = _missing(p, segs); p.update(kit_drawing=None); p.pop("kit_ran", None); SJ._keep(p)
    if len(left) < int(p.get("kit_left") or 0): p.pop("kit_wait_n", None); p.pop("kit_still", None)      # something moved
    if left:
        if p.get("kit_round") != rnd: p.update(kit_round=rnd, kit_draws=0, kit_drawing=None)
        out, draws = parse_iso(p.get("kit_drawing")), int(p.get("kit_draws") or 0); last = draws >= STARTS or _ever(p) >= EVER
        if only():
            last = int(p.get("kit_wait_n") or 0) >= STARTS
            if out and not p.get("kit_ran") and now - out < dt.timedelta(hours=WAIT_H): raise SF.Waits(f"its 3D pictures are being drawn: {len(left)} pieces are still to come")
            if out and len(left) >= int(p.get("kit_left") or 0) and not (last and script.get("kit3d_was")): _wait(p, now, f"{len(left)} of {len(segs)} pieces did not come")
        elif out and now - out < dt.timedelta(hours=LAST_H if last else WAIT_H): raise SF.Waits(f"its 3D pictures are being drawn: {len(left)} pieces are still to come")
        if last and isinstance(script.get("kit3d_was"), dict): _as_it_was(p, script, wd)
        if last and not only(): _give_up(p, script, wd, f"{draws} starts of the machines ({_ever(p)} in its whole life) left {len(left)} of {len(segs)} pieces missing")
        _ask(p, script, wd, left, now)
    os.makedirs(d, exist_ok=True)
    for i, s in enumerate(segs):
        if not os.path.isfile(os.path.join(d, s["name"])): SF._back(p, wd, WHAT.format(i))
    p.update(kit_drawing=None)
    for key in ("kit_wait_n", "kit_still", "kit_left", "kit_ran"): p.pop(key, None)
    paths = [os.path.join(d, s["name"]) for s in segs]; out = os.path.join(wd, "silent.mp4"); lst = out + ".list.txt"; said = writing(script, v)
    wrong = []      # all of them are looked at before the machines are asked: one at a time, three wrong pieces used up three starts
    for s, x in zip(segs, paths):
        w, h, n = SJ._shape(x)
        if n != s["frames"] or (w, h) != SIZE: SF.SPL._row(SF.MADE, f"{p['id']}|{s['name'][:9]}", json="{}"); os.remove(x); wrong.append(f"{n} pictures of {s['frames']}, {w} x {h}")
    if wrong: raise SF.Waits(f"{len(wrong)} pieces came home wrong ({wrong[0]}): drawn again")
    paths = [written(x, s, said) for s, x in zip(segs, paths)]
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write(CG.joined_list(paths))
    try: FIX.join(paths, out, lst)
    finally: os.remove(lst)
    p["kit3d_drawn"] = True
    if script.pop("kit3d_was", None): _dump(os.path.join(wd, "script.json"), script); SF._store(p, "script", wd, ["script.json"])      # its mend is drawn: there is no way back to the shots before it
    return out

def done(film, now=None):
    """After the last machine: every piece there = the film's own job is started at once; what is missing is asked for again at once, as long as a start is left."""
    from whatifs import setfilm as SF, stagejob as SJ
    if film == TRIAL: return True
    now = now or now_utc(); p, why = SJ._film(film, now)
    if not p:
        from whatifs import kitgrow as KG
        if KG.waiting_draw(film): return True      # the job that carries it (the line, or the hourly job) looks at them on its next visit
    if not p: log(f"kit3d: {why}"); return False
    if p.get("kit_grow_draw"): return SJ._go_on(p)      # the stills of its new pieces are home (or not): the film's own job looks
    wd = os.path.join(WORK, f"{p['id']}_kitdone"); _rows, v, script = _load(p, wd)
    if not is_kit(script): return False
    segs = pieces(script, v); left = _missing(p, segs)
    if not left: return SJ._go_on(p)
    log(f"kit3d: {p['id']}: {len(left)} of {len(segs)} pieces are missing", "WARN", p["id"])
    if only(): p["kit_ran"] = True; SJ._keep(p); return SJ._go_on(p)      # the film's own job makes what failed simpler, or waits
    if int(p.get("kit_draws") or 0) < STARTS and _ever(p) < EVER:
        try: _ask(p, script, wd, left, now)
        except SF.Waits as x: log(f"kit3d: {p['id']}: {x}", "INFO", p["id"])
        return False
    return SJ._go_on(p)      # the film's own job takes the way back (scenes)


# ------------------------------------------------------------------ its sound, as comicfilm.bed asks a painted film's (hits, huge, strikes, breaths)
def cues(script, v):
    """[[second, deed, who or what, x, z, speed]] of every deed of the paper, a thing's own as "boat.slide": the plain list, without places."""
    if script["kit3d"].get("scene"): return []
    kind = {k: str((d or {}).get("is") or k) for k, d in (script["kit3d"].get("things") or {}).items() if isinstance(d, dict) or d is None}
    return sorted(([t, f"{kind[who]}.{deed}" if who in kind else deed, who, None, None, s or "normal"] for q in timed(script["kit3d"], words_of(v), float(v["seconds"]))[0] for t, who, deed, _to, s in q["do"]), key=lambda c: c[0])

def _walked(script, v):
    """What the kit's own walk of the paper in numbers says (stage3d/walk.mjs, nothing is drawn): every deed with its place, and where the camera stands in each shot: from that come side and distance. Where the walk fails: the plain list."""
    paper, words = closed(script["kit3d"], v), words_of(v)
    try:
        with tempfile.TemporaryDirectory(prefix="kit_") as d:
            f = [os.path.join(d, n) for n in ("paper.json", "words.json", "cues.json")]; _dump(f[0], paper); _dump(f[1], words)
            subprocess.run(["node", os.path.join(HERE, "walk.mjs"), *f], capture_output=True, check=True, timeout=900)
            with open(f[2], encoding="utf-8") as h: got = json.load(h)
            if len(got["cues"]) < (few := len(cues(script, v))): raise ValueError(f"{len(got['cues'])} deeds of {few}")
            return got
    except Exception as x:
        log(f"kit3d: the paper was not walked for its sounds ({type(x).__name__}: {scrub(x)[:80]}): they lie in the middle", "WARN")
        return {"seconds": float(v["seconds"]), "cues": cues(script, v), "shots": [{"a": q["a"], "b": q["b"], "in": str(q["shot"].get("in") or paper.get("place") or "")} for q in timed(paper, words, float(v["seconds"]))[0]]}

def _prog(name):
    """One of the kit's own sound programs (stage3d/sounds.py, sound_paper.py), or None while it is not there."""
    f = os.path.join(HERE, name + ".py")
    if not os.path.isfile(f): return None
    spec = importlib.util.spec_from_file_location("kit3d_" + name, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

_MADE = {}      # the sounds of the film in hand: its mix may be made twice, they only once
def own_sounds(path, script, v, spoken):
    """The kit's own sounds (steps, cloth, steel, the shot) laid over the finished mix at `path`, against the narrator in it and at least 16 dB under each of his words (stage3d/sounds.py). Returns [[second, name]]. A program that fails is one log line, never a film."""
    import numpy as np, soundfile as sf
    from whatifs import voiceheard as VH
    if script["kit3d"].get("scene"): return []
    try:
        m, sp = _prog("sounds"), _prog("sound_paper")
        if m is None or sp is None: return []
        names_ = lists(script["kit3d"].get("grown"))
        y, r = sf.read(path, dtype="float64", always_2d=True); n = len(y); va = VH._voice_array(spoken, r); va = np.pad(va, (0, max(0, n - len(va))))[:n]
        g = VH._voice_gain(VH._mono(y), va, VH.spans_of(v["units"]), r)
        if g <= 0: raise ValueError("the narrator is not found in the mix")
        key = hashlib.sha256(json.dumps([script["kit3d"], words_of(v), n / r], sort_keys=True).encode()).hexdigest()
        if key not in _MADE: c = sp.convert(_walked(script, v), names_); _MADE.clear(); _MADE[key] = (*m.film(c["cues"], c["stretches"], n / r), c["stretches"])
        wind, deeds, names, dumb, stretches = _MADE[key]; N = len(deeds)
        own_air = np.zeros((N, 1), np.float32)      # a place with a room of its own (not the winter streets, whose air the pipeline lays): the kit's is heard
        for s in stretches:
            if S("KIT_SOUNDS_ON", bool) and getattr(m, "PLACES", {}).get(s["place"], {}).get("air"): own_air[int(s["a"] * m.SR):int(s["b"] * m.SR)] = 1
        at = lambda x, have, want: x if have == want else np.interp(np.arange(int(round(len(x) * want / have))) * have / want, np.arange(len(x)), x)
        voice = (at(va * g, r, m.SR)[:N]).astype(np.float32); voice = np.pad(voice, (0, N - len(voice)))
        from whatifs import stagesound as SO
        t_ = np.arange(N) / m.SR
        for x, q_ in SO.LAST.get("quiet_before") or ():      # before a great blow the small sounds are gone too (comicfilm.bed)
            deeds = deeds * np.interp(t_, [x - q_ - .06, x - q_, x - .02, x - .005], [1.0, 0.0, 0.0, 1.0], left=1.0, right=1.0)[:, None].astype(deeds.dtype)
        mix, _rep = m.lay(voice, wind * own_air, deeds)      # the streets' air is laid by the pipeline's own rooms (bed)
        own = np.stack([at((mix[:, k] - voice).astype(np.float64), m.SR, r) for k in (0, 1)], 1)[:n]; own = np.pad(own, ((0, n - len(own)), (0, 0)))
        sf.write(path, np.clip((y if y.shape[1] == 2 else y.repeat(2, 1)) + own, -1, 1).astype(np.float32), r, subtype=sf.info(path).subtype)
        if dumb: log(f"kit3d: no sound for {', '.join(map(str, dumb))[:200]}", "WARN")
        return [[t, name] for t, name, _g in names]
    except Exception as x: log(f"kit3d: its own sounds were not laid ({scrub(x)[:160]})", "WARN"); return []

def hits(script, v=None): return []      # the recordings' blows: none; the kit makes its sounds itself (own_sounds)
def breaths(script, v=None): return []
def huge(script, v=None):
    """[(from, to)] of the shots that show something huge, by the names in them (paintfilm.huge): a small recording is no sound for it."""
    from whatifs import paintfilm as PF
    if script["kit3d"].get("scene"): return []
    kind = {k: str((d or {}).get("is") or k) for k, d in (script["kit3d"].get("things") or {}).items()}
    return [(q["a"], q["b"]) for q in timed(script["kit3d"], words_of(v), float(v["seconds"]))[0] if PF.HUGE.search(" ".join(kind.get(x, x) for k in ("things", "who") for x in q["shot"].get(k) or {}).replace("_", " "))]

STRIKE_DB, STRIKES_A_MINUTE = -8.0, 1.0      # a deed whose own first sound stands so near the voice is a blow (the shot, the man who is hit, the rope that breaks, the steel that goes over); so many of them a minute are great ones
def strikes(script, v=None):
    """The film's seconds at which a great blow falls, by what its deeds sound like (stage3d/sounds.py): the loudest first, never two within stagesound.GREAT_APART_S. They only order the silence before it and the music that breaks out: the blow itself is the
    kit's own (own_sounds) and no recording is laid for it."""
    from whatifs import stagesound as SO
    m = _prog("sounds")
    if m is None or script["kit3d"].get("scene"): return []
    def loud(deed): return max((m.MAKE[r[1]][1] for r in m.SOUNDS.get(m.SAME.get(deed, deed)) or () if r[0] <= .1 and r[2] >= .9 and r[1] in m.MAKE and not any(isinstance(x, dict) and "each" in x for x in r)), default=-99)
    out = []
    for _db, t in sorted((-loud(c[1]), c[0]) for c in cues(script, v) if loud(c[1]) >= STRIKE_DB):
        if all(abs(t - x) >= SO.GREAT_APART_S for x in out): out.append(t)
    return sorted(out[:max(1, round(float(v["seconds"]) / 60 * STRIKES_A_MINUTE))])


# ------------------------------------------------------------------ what the viewer or the check named
def mend(p, script, ev, wd, ask=None):
    """The shots under what was named (scene, row, line or second) are written again by the director with the viewer's words; only their pieces are drawn anew. No room, no answer or a worse paper: the film stands. Returns how many dB further the bed lies."""
    from whatifs import comicwrite as CW, setfilm as SF, stagejob as SJ
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: v = json.load(f)
    paper, rows, clock = script["kit3d"], script.get("rows") or [], v["clock"]; W = clock.get("words") or []; bad, under = [], 0.0
    shots = [] if paper.get("scene") else timed(paper, words_of(v), float(v["seconds"]))[0]
    for m in (ev or {}).get("mend") or []:
        if not isinstance(m, dict): continue
        if m.get("raise") or "raise" in m.values(): p["kit_lift"] = 3.0; continue      # a silence: the bed comes forward under it, no shot is at fault
        if m.get("down_db"): under = max(under, float(m["down_db"])); continue
        if isinstance(m.get("line"), int) and not any(k in m for k in ("second", "t", "row", "scene")): under = max(under, 3.0); continue      # a line nobody hears: the bed lies lower under it, as in every film (comicfilm.mend); no shot is at fault
        t = m.get("second", m.get("t", m.get("at"))); t = float(t) if isinstance(t, (int, float)) and not isinstance(t, bool) else None; i = next((m[k] for k in ("row", "scene", "line") if isinstance(m.get(k), int)), None)
        on = [q for q in shots if t is not None and q["a"] <= t < q["b"]]
        if not on and i is not None:      # only its line is known: every shot that shows a part of it
            li = i if "row" not in m and "scene" not in m else (rows[i].get("line") if i < len(rows) and isinstance(rows[i], dict) else None)
            L = clock.get("lines") or []
            if isinstance(li, int) and 0 <= li < len(L): a, b = float(W[int(L[li]["first"])]["t0"]), float(W[int(L[li]["last"])]["t1"]); on = [q for q in shots if min(b, q["b"]) - max(a, q["a"]) > .25] or [q for q in shots if q["a"] <= a < q["b"]]
        for q in on: bad.append(f"shot {q['n'] + 1}: {str(m.get('why') or m.get('instead') or 'the viewer did not understand it')[:200]}")
    bad = list(dict.fromkeys(bad))[:12]
    if not bad: return under
    if not _room(p): log(f"comic film {p['id']}: its 3D shots stand as they are: the machines were asked {_ever(p)} times for it, {EVER} are the most", "WARN", p["id"]); return under
    had = script.get("kit3d_was")
    try:
        new = _ask_mend(p, script, v, paper, bad, ask or CW._door)
        _code(p, new, words_of(v), float(v["seconds"]))
        if worse := broken(new, words_of(v), float(v["seconds"])): raise RuntimeError(f"the mended paper has faults: {_where(worse)}")
        p["filmed"] = -1; SJ._keep(p)      # said before the new shots are kept: a job killed in between never leaves the film before the mend as the mended one
        script["kit3d_was"], script["kit3d"] = paper, new; _dump(os.path.join(wd, "script.json"), script); SF._store(p, "script", wd, ["script.json"]); log(f"comic film {p['id']}: {len(bad)} 3D shots are written and drawn again", "INFO", p["id"])
    except Exception as x:
        from whatifs import models as M
        from whatifs.core import GoogleSignInDead
        if isinstance(x, (GoogleSignInDead, M.BatchLater, CW.Away)): raise
        if script["kit3d"] is not paper:      # the new shots were not kept: the machines would read the old ones while this job waits for the new
            script.update(kit3d=paper, kit3d_was=had)
            if had is None: script.pop("kit3d_was")
            _dump(os.path.join(wd, "script.json"), script)
        log(f"comic film {p['id']}: its 3D shots stand as they are ({scrub(x)[:200]})", "WARN", p["id"])
    return under


def mark_of(script): return hashlib.md5(json.dumps(script["kit3d"], sort_keys=True).encode()).hexdigest()[:12]

def _without(paper, v, n, back):
    """The paper without shot n: the shot before it (back) or behind it goes on in its place, as it was shot. What the lost shot says of people goes to the shot that sees them next; what things did in it happens all the same. Every moment that was counted from a shot whose beginning moved is written anew. None where there is no shot beside it."""
    Q = timed(paper, words_of(v), float(v["seconds"]))[0]; new = copy.deepcopy(paper["shots"]); k = next((k for k, q in enumerate(Q) if q["n"] == n), None); o = None if k is None else k - 1 if back else k + 1
    if o is None or not 0 <= o < len(Q): return None
    lost, stay = Q[k], Q[o]; start = min(lost["a"], stay["a"]); shot, gone = new[stay["n"]], new[n]; at = lambda t: f"+{max(0.0, t - start):.2f}"
    def moved(xs, ts): return [[x[0], at(t), *x[2:]] if isinstance(x, list) else [x, at(t)] for x, t in zip(xs, ts)]
    after = Q[max(k, o) + 1]["n"] if max(k, o) + 1 < len(Q) else None
    if after is not None: new[after]["from"] = at(Q[max(k, o)]["b"])
    when = lambda q, who: [y[0] for y in q["do"] if y[1] == str(who)]; many = lambda x: x if isinstance(x, list) and x and isinstance(x[0], list) else [x]
    if not back:      # the shot behind begins where the lost one began: its own deeds keep their seconds
        shot["from"] = gone.get("from", "+0")
        for who, d in (shot.get("who") or {}).items():
            if isinstance(d, dict) and d.get("do"): d["do"] = moved(d["do"], when(stay, who))
        for th, x in (shot.get("things") or {}).items(): shot["things"][th] = moved(many(x), when(stay, th))
    for who, d in (gone.get("who") or {}).items():
        keep = {a: b for a, b in d.items() if a != "do"} if isinstance(d, dict) else {}; nxt = next((new[q["n"]]["who"] for q in Q[k + 1:] if who in (new[q["n"]].get("who") or {})), None)
        if nxt is not None and keep: nxt[who] = {**keep, **(nxt[who] or {})}
    for th, x in (gone.get("things") or {}).items():
        own = (shot.get("things") or {}).get(th); shot.setdefault("things", {})[th] = [*(moved(many(own), when(stay, th)) if own and back else many(own) if own else []), *moved(many(x), when(lost, th))]
    return dict(paper, shots=[x for i, x in enumerate(new) if i != n])

def drop(p, script, v, seconds):
    """The shots on screen at these seconds are never shown again (a grave fault no mend took out, eyemend): the shot beside each goes on in its place; nothing is asked or paid. False, and nothing changed, where no such paper may be drawn or the film's starts are used up."""
    paper = script["kit3d"]
    if paper.get("scene") or not _room(p): return False
    words, end = words_of(v), float(v["seconds"]); new = paper
    for n in sorted({q["n"] for q in timed(paper, words, end)[0] for t in seconds if q["a"] <= float(t) < q["b"]}, reverse=True):
        was = new; new = next((x for back_ in (True, False) if (x := _without(was, v, n, back_)) and not [y for y in check(x, words, end) if not re.search(r"lasts [\d.]+ s, longer than", y)]), None)      # the view beside it stands longer than the kit's rule allows: that is the price
        if new is None: return False
    if new is paper: return False
    script["kit3d_was"], script["kit3d"] = paper, new; return True


# ------------------------------------------------------------------ its covers and its Shorts
NEAR = ("eyes", "face", "bust", "waist")
LOST = re.compile(r"^PAGE \d+ upright shot(\d+): .*(?:NO FREE PLACE FOUND|SOMETHING STILL IN FRONT)")
SHORT_PIECE_S = 8.0      # a Short is drawn in runs of so many seconds
STRONG = ("fall_shot", "fire", "fall_standing", "legs_fail", "tip_over", "throw_weight", "grab", "drop_back", "scramble", "climb_out", "call", "run")      # the deeds worth opening with, the strongest first
def strong(script, v, n=2):
    """The n seconds that make the best still: a near shot in which somebody does something, out of the first two thirds (no end is told), far from each other."""
    end = float(v["seconds"])
    if script["kit3d"].get("scene"): return [round(end * (k + 1) / (n + 1), 2) for k in range(n)]
    def size(q): z = (q["shot"].get("cam") or {}).get("size") or ""; return str(z[-1] if isinstance(z, (list, tuple)) and z else z)
    Q = sorted(timed(script["kit3d"], words_of(v), end)[0], key=lambda q: (q["a"] > end * .66, size(q) not in NEAR, -len(q["do"]), q["a"])); out = []
    for q in Q:
        t = round(min(q["b"] - .1, max([x[0] + .4 for x in q["do"]] or [(q["a"] + q["b"]) / 2])), 2)
        if all(abs(t - x) > 15 for x in out): out.append(t)
        if len(out) == n: return out
    return (out + [round(end * (k + 1) / (n + 1), 2) for k in range(n)])[:n]

def face_still(script, wd, out):
    """A still of the finished film in which the one it is about (who stands in the most shots) is seen near and alone in the eye of the camera, for the cover's maker: `out`, or None."""
    film, voice = os.path.join(wd, "film.mp4"), os.path.join(wd, "voice.json")
    if os.path.isfile(out): return out
    if script["kit3d"].get("scene") or not (os.path.isfile(film) and os.path.isfile(voice)): return None
    with open(voice, encoding="utf-8") as f: v = json.load(f)
    G = _groups(script["kit3d"]); Q = timed(script["kit3d"], words_of(v), float(v["seconds"]))[0]; seen = lambda q: {n for k in (q["shot"].get("who") or {}) for n in G.get(k, [k])}
    count = {n: sum(n in seen(q) for q in Q) for n in script["kit3d"].get("cast") or {}}
    if not count: return None
    main = max(count, key=count.get); rank = {"face": 0, "eyes": 1, "bust": 2, "waist": 3}; best = []
    for q in Q:
        c = q["shot"].get("cam") or {}; z = c.get("size") or ""; z = str(z[-1] if isinstance(z, (list, tuple)) and z else z); on = str(c.get("on") or "").split(".")[0]
        if z in rank and main in seen(q) and (on == main or not on and len(seen(q)) == 1): best.append((rank[z], q["a"] - q["b"], round(max(q["a"], q["b"] - .3), 2)))      # at its end the camera has come as near as it comes
    if not best: return None
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(best)[2]:.3f}", "-i", film, "-frames:v", "1", out], check=True, timeout=300); return out if os.path.isfile(out) else None


def _shots(script, v): return [] if script["kit3d"].get("scene") else timed(script["kit3d"], words_of(v), float(v["seconds"]))[0]

def _people_in(paper, shot):
    G = _groups(paper); who = shot.get("who") if isinstance(shot.get("who"), dict) else {}
    return list(dict.fromkeys(x for n in who for x in G.get(n, [n]) if x in (paper.get("cast") or {})))

def seen_people(script, v, c):
    """scenecut._seen_people for a film of the kit: (what is seen in the Short's first two seconds, its people, its deeds), out of the paper's shots and not out of the stand-in rows."""
    a, b = float(c.get("t0") or 0), float(c.get("t1") or v["seconds"]); parts, people, deeds = [], set(), set()
    for q in _shots(script, v):
        if q["b"] <= a or q["a"] >= b: continue
        here = _people_in(script["kit3d"], q["shot"]); people |= {x.lower() for x in here}; deeds |= {x[2].lower() for x in q["do"] if x[1] in here}
        if q["a"] >= a + 2: continue
        for who in here:
            face = str(((q["shot"].get("who") or {}).get(who) or {}).get("face") or "")
            parts.append(" ".join([who] + [x[2].replace("_", " ") for x in q["do"] if x[1] == who and x[0] < a + 2]) + (f", face {face}" if face else ""))
        parts += [str(x) for x in (q["shot"].get("things") or {})]
    return "; ".join(dict.fromkeys(parts)), people, deeds

def faces_seen(script, v, me):
    """filmteaser.hearer for a film of the kit: the seconds at which a shot shows somebody who is not the speaker."""
    return [round(q["a"], 3) for q in _shots(script, v) if any(x.casefold() != me for x in _people_in(script["kit3d"], q["shot"]))]


# the cover: the film's own figures, near, drawn for it; the words laid by code; nothing is painted or bought
def _down(paper, n):
    """who lies at shot n of the paper (a face of somebody lying is no cover: the near eye would be in his body), from the spots' stances and the deeds' ends"""
    with open(os.path.join(HERE, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    G = _groups(paper); now = {}
    for shot in paper["shots"][:n + 1]:
        for name, w in (shot.get("who") or {}).items():
            if not isinstance(w, dict): continue
            fits = (((L["places"].get(shot.get("in") or paper.get("place")) or {}).get("spots") or {}).get(str(w.get("at"))) or {}).get("fits")
            for who in G.get(name, [name]):
                if w.get("as") or fits: now[who] = w.get("as") or fits[0]
                for d in w.get("do") or []:
                    to = (L["deeds"].get(str(d[0] if isinstance(d, list) else d)) or {}).get("to")
                    if to and to != "any": now[who] = to
    return {who for who, stance in now.items() if stance in ("lie", "prone")}

def faces_at(script, v, t):
    """[(who, second, the shot's number)], two at most: whom the camera is on at second t, then the other, out of the shot nearest in time."""
    out = []
    for q in sorted(_shots(script, v), key=lambda q: 0 if q["a"] <= t < q["b"] else min(abs(q["a"] - t), abs(q["b"] - t))):
        on = (q["shot"].get("cam") or {}).get("on"); on = str((on[0] if isinstance(on, (list, tuple)) and on else on) or "").split(".")[0]
        for who in sorted(_people_in(script["kit3d"], q["shot"]), key=lambda x: x != on):
            if who in _down(script["kit3d"], q["n"]): continue
            if len(out) < 2 and who not in [x[0] for x in out]: out.append((who, t if q["a"] <= t < q["b"] else round((q["a"] + q["b"]) / 2, 2), q["n"]))
        if len(out) == 2: break
    return out

def open_eyes(name, t):
    """the second at or just after t at which `name` does not blink (stage3d/player.js mood: a blink of 0.11 s every 2.6 to 3.8 s, by the letters of the name)"""
    h = 3
    for c in name: h = (h * 17 + ord(c)) % 997
    every = 2.6 + (h % 13) / 10; into = (t + h * 0.131) % every
    return t + (0.15 - into) if into < 0.15 else (t + every - into + 0.15 if into > every - 0.05 else t)

def _lit(im):
    """a face standing against the light is lifted until it is read on a phone"""
    from PIL import ImageStat
    w, h = im.size; mid = ImageStat.Stat(im.crop((w * 3 // 8, h // 4, w * 5 // 8, h * 3 // 4)).convert("L")).mean[0]
    return im.point([round(255 * (i / 255) ** 0.72) for i in range(256)] * 3) if mid < 110 else im

def cover(script, v, t, words, path):
    """One 1280 x 720 cover of the moment t: the face the moment is about, large, the other face beside it, the words in the films' own lettering, the lower right corner left alone."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageOps
    from whatifs import hourfilm as HF
    who = faces_at(script, v, t)
    if not who: raise ValueError("nobody is seen in this film's paper")
    d = tempfile.mkdtemp(prefix="kit3d_cover_")
    try:
        paper = closed(script["kit3d"], v); faces = []
        for k, (name, at, n) in enumerate(who):
            seen = dict(paper["shots"][n].get("who") or {}); seen[name] = dict(seen.get(name) or {}, look="camera")      # the same face, turned to the viewer
            new = dict(paper, shots=list(paper["shots"])); new["shots"][n] = dict(new["shots"][n], who=seen, cam={"move": "still", "on": name + ".head", "size": "eyes" if not k else "face", "side": "front_left" if not k else "front"})
            a = min(int(-(-open_eyes(name, at) * FPS // 1)), int(round(float(v["seconds"]) * FPS)) - 1); one = os.path.join(d, str(k))
            run_draw(new, words_of(v), one, a, a + 1, procs=1, limit=900)
            with Image.open(os.path.join(one, f"f{a:05d}.jpg")) as im:
                z = 0.18 if not k else 0.28; w, h = im.size      # nearer still: the head stands in the middle
                faces.append(ImageEnhance.Contrast(ImageEnhance.Color(_lit(im.convert("RGB").crop((int(w * z / 2), int(h * z / 2), int(w * (1 - z / 2)), int(h * (1 - z / 2)))))).enhance(1.25)).enhance(1.08))
    finally: shutil.rmtree(d, ignore_errors=True)
    W, H = 1280, 720
    if len(faces) == 1: sheet = ImageOps.fit(faces[0], (W, H), Image.LANCZOS)
    else:
        big = ImageOps.fit(faces[0], (820, H), Image.LANCZOS, centering=(0.5, 0.45)); small = ImageOps.fit(faces[1], (560, H), Image.LANCZOS, centering=(0.5, 0.45))
        sheet = Image.new("RGB", (W, H)); sheet.paste(small, (0, 0)); mask = Image.new("L", (820, H), 0); ImageDraw.Draw(mask).polygon([(70, 0), (820, 0), (820, H), (0, H)], fill=255)
        sheet.paste(big, (W - 820, 0), mask); ImageDraw.Draw(sheet).line([(W - 820 + 70, 0), (W - 820, H)], fill=(255, 255, 255), width=12)
    if words:
        top = HF.lettered((W, H), str(words).upper(), tall=0.34, wide=0.56, at=(0.31, 0.82), ink=(255, 222, 33), most=0.22); sheet.paste(top, (0, 0), top)
    sheet.save(path, quality=92); return path

def covers(p, script, wd, n=2):
    """The way back behind the loud covers: the film's two strongest moments as covers of its own figures with the title's words; where they cannot be drawn, stills of the finished film."""
    from PIL import Image
    from whatifs import comicfilm as CF
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: v = json.load(f)
    out = []
    for k, t in enumerate(strong(script, v, n)):
        path = os.path.join(wd, f"cover{k + 1}.jpg"); shot = path + ".png"
        try:
            if not S("KIT_COVER_ON", bool): raise ValueError("KIT_COVER_ON is FALSE")
            out.append(cover(script, v, t, CF._title_words(str(p.get("title") or "")), path)); continue
        except Exception as x: log(f"kit3d: {p.get('id')}: its cover was not drawn ({scrub(x)[:160]}): a frame of the film serves", "WARN", p.get("id"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", os.path.join(wd, "film.mp4"), "-frames:v", "1", shot], check=True, timeout=300)
        with Image.open(shot) as im: im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(path, quality=92)
        os.remove(shot); out.append(path)
    return out


# ------------------------------------------------------------------ the Shorts
def _strongest(script, v, a, b):
    """The film's second of the strongest deed seen between a and b, None = none worth opening with."""
    got = []
    for q in _shots(script, v):
        here = _people_in(script["kit3d"], q["shot"])
        for t, who, deed, _to, _s in q["do"]:
            at = max(t, q["a"]) + 0.2
            if deed in STRONG and who in here and a <= at <= b and at < q["b"]: got.append((STRONG.index(deed), at))
    return min(got)[1] if got else None

def _run_of(script, v, cuts, act):
    """The Short's cuts as they are drawn: with act, its strongest deed stands before everything for its first second and the picture then goes on from its beginning (scenecut._act_first's way; the sound is not touched)."""
    from whatifs import acting as AC
    cuts = [tuple(map(float, c)) for c in cuts]; d = AC.FIRST_ACT_S
    if act and S("KIT_ACT_ON", bool) and AC.on() and cuts and cuts[0][2] > d + 0.5:
        a, b, fills = cuts[0]; t = _strongest(script, v, a + d, b - d)
        if t is not None: return [(t, t + d, d), (min(a + d, b - 1 / FPS), b, fills - d)] + cuts[1:]
    return cuts

def _short_piece(script, v, a, b, path):
    """Pictures a to b upright: where the faces are, [[picture of the film, x, y, half width]]. A shot where somebody is lost or hidden is staged again, first searched all round, then from the film's own angle."""
    paper = closed(script["kit3d"], v); lost = []
    for up in (None, {"swing": 180}, {"keep": 1, "thing": False}):
        if up: paper = dict(paper, shots=[dict(s, up=up) if i + 1 in lost else s for i, s in enumerate(paper["shots"])])
        got = draw(paper, words_of(v), a, b, path, size=UPRIGHT); got = got if isinstance(got, dict) else {}; lost = sorted(set(got.get("lost") or ())) if S("KIT_LOST_ON", bool) else []
        if not lost: break
        log(f"kit3d: a Short: no clean place for the phone in shot(s) {lost}: {'staged again' if not up or 'swing' in up else 'posted from the film angle'}", "WARN")
    return got.get("faces") or []

def short(script, v, cuts, out, act=False):
    """The Short's silent film: the same deeds staged anew for the phone (1080 x 1920, the page is told up=1), cut = [(from, to, seconds it fills)] of the film (scenecut.pieces); a cut that fills more holds its last picture.
    Drawn in runs of SHORT_PIECE_S, so that a shot staged again costs its run only. Beside `out`: out + ".faces.json" (facewhole.SEEN)."""
    from whatifs import comicstage as CG, filefix as FIX
    parts = []; faces = []; lst = out + ".list.txt"; done_s = 0.0
    try:
        for a, b, fills in _run_of(script, v, cuts, act):
            a = int(round(a * FPS)); b = max(a + 1, int(round(b * FPS))); want = int(round(fills * FPS)); b = min(b, a + max(1, want)); step = int(SHORT_PIECE_S * FPS)
            for x in range(a, b, step):
                y = min(b, x + step); more = max(0, want - (b - a)) if y == b else 0; one = out + f".{len(parts)}.mp4"; parts.append(one)
                faces += [[round(done_s + (g[0] - x) / FPS, 3), *g[1:]] for g in _short_piece(script, v, x, y, one)]
                if more:
                    held = one + ".held.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", one, *CG.code_words(FPS, UPRIGHT)[:1], f"tpad=stop_mode=clone:stop_duration={more / FPS + 1:.3f}," + CG.code_words(FPS, UPRIGHT)[1], "-frames:v", str(y - x + more), *CG.code_words(FPS, UPRIGHT)[2:], held], check=True, timeout=900); os.replace(held, one)
                done_s += (y - x + more) / FPS
        if len(parts) == 1: os.replace(parts[0], out)
        else:
            with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write(CG.joined_list(parts))
            FIX.join(parts, out, lst)
        if S("KIT_FACES_ON", bool):
            from whatifs import facewhole as FW
            _dump(out + FW.SEEN, faces)
        return out
    finally:
        for x in parts + [lst]:
            if os.path.exists(x): os.remove(x)

def other_camera(script, v, cuts, seconds, out, act=False):
    """The film judge named seconds of a 3D Short whose picture is not clean: the shots seen then are staged another way and the Short is drawn again. False = no shot is seen then."""
    runs = _run_of(script, v, cuts, act); hit = set(); t = 0.0
    for a, b, fills in runs:
        for s in seconds:
            if t <= s < t + fills:
                x = a + min(s - t, b - a - 1 / FPS); hit |= {q["n"] for q in _shots(script, v) if q["a"] <= x < q["b"]}
        t += fills
    if not hit: return False
    paper = script["kit3d"]; shots = [dict(q, up={"swing": 180} if not q.get("up") else {"keep": 1, "thing": False}) if i in hit else q for i, q in enumerate(paper["shots"])]
    short(dict(script, kit3d=dict(paper, shots=shots)), v, cuts, out, act=act); return True
