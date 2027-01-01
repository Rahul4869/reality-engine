"""WHO MOVES A PAINTED SCENE (cell MOVERS): when the film machine refuses, is empty or is shut, the next maker on the list takes the scene in the same visit, inside the film's own money. See docs/CURRENT/SYSTEM.md."""
# The list is the cell's: "modal" = the month's film machine (freemotion.takes, asked by paintalive.order itself), "own" = our own movement (whatifs/ownmove.py, where it stands), and names of bought clip kinds
# (samplekinds.KINDS). "own" gets what it has a tested movement for before anybody is asked, so that the machine's money goes to the scenes in which a body acts; every other scene goes to the machine first, then to the
# bought makers in their order. Where the first of them is cheaper than the machine's paid dollars (paintalive.paid_last), the machine has only the month's free credit before them and its paid part after them. MOVERS = own, as it ships since 2 Jan 2027: whole() is true, nothing here is ever asked and ownfilm.py makes every clip (the owner: bought movement is discarded for every film). The rest stands for a trial.
import math, os, re

from whatifs.core import S, log, scrub

MODAL, OWN = "modal", "own"
OWN_LEFT = 40                 # the scenes of a film that stay for a bought maker where our own movement stands: those in which a body acts (at most 60 of 100 are the quieter ones)
LOST_MOST = 4                 # so many answers of one maker that may be billed and brought nothing are borne in one order (a strict filter refuses single scenes); one more ends that maker for this visit
TIME_LEAST_MIN = 25           # what the film's job must still have before three more scenes are ordered: they are looked at, kept and drawn into the film after that
FIRST_S = 60.0                # a film's first minute: what stands still there is missed first
_said = set()


def _own():
    """whatifs/ownmove.py: can(job) = the name of the tested movement that carries this scene's deed, or nothing; make(jobs, p, wd) = {scene key: [clip file]}. None where it does not stand."""
    try: from whatifs import ownmove
    except ImportError: return None
    return ownmove if ownmove.on() else None      # its own switch (OWN_MOVE_ON) is shut: it does not stand, and nothing of it is counted or asked


def _cell():
    from whatifs import samplekinds as SK
    try: said = str(S("MOVERS") or MODAL)
    except Exception: said = MODAL
    out = []
    for w in dict.fromkeys(x.strip().lower() for x in said.split(",") if x.strip()):
        k = SK.KINDS.get(w) or {}
        if w in (MODAL, OWN) or (k.get("ext") == "mp4" and k.get("start")): out.append(w)
        elif w not in _said: _said.add(w); log(f"MOVERS names {scrub(w)[:40]!r}, which is no maker of moving scenes: it is passed over", "WARN")
    return out


def named():
    """The bought makers the cell names, gone or not."""
    return [w for w in _cell() if w not in (MODAL, OWN)]


def whole():
    """Does our own movement alone move every film and every Short (MOVERS = own, OWN_MOVE_ON = TRUE)? Then nothing bought is asked, reserved, waited for or looked at clip by clip, and no film stands still for want of one (ownfilm)."""
    return _cell() == [OWN] and _own() is not None


def _gone():
    """The models remembered as ended (cell CLIP_GONE): two kinds of one model end together."""
    from whatifs import filmmodels as FMD, samplekinds as SK
    return {str(SK.KINDS[k]["model"]) for k in FMD.clip_gone() if k in SK.KINDS}


def list_():
    """The makers a film may ask, in the cell's order, without one that is gone. Nobody left = the film machine, as before."""
    from whatifs import samplekinds as SK
    cell = _cell()
    if cell == [OWN]: return [OWN] if _own() is not None else [MODAL]      # named alone and switched off: the film machine, as before
    gone = _gone(); return [w for w in cell if w in (MODAL, OWN) or SK.KINDS[w]["model"] not in gone] or [MODAL]


def braked(p, name):
    """Did this bought maker's own first lot fail in this film, by orders written as they are written now?"""
    from whatifs import lookfirst as LF
    b = (p.get("alive_brakes") or {}).get(name); return isinstance(b, dict) and b.get("by") == LF.sign()


def paid(p=None):
    """The bought makers that stand behind the film machine (p = for this film: none whose own brake has fallen in it)."""
    return [w for w in list_() if w not in (MODAL, OWN) and not (p and braked(p, w))]


def able(p):
    """Those of them that can be asked now: its key is here and its seller's door is open."""
    from whatifs import samplekinds as SK, sellers as SL
    try: return [n for n in paid(p) if SK._key(SK.KINDS[n]["provider"]) and SL.door(n)[0]]
    except Exception as e: log(f"whether another maker can be asked was not read ({type(e).__name__}): none is", "WARN"); return []


def missed(painted, lines, jobs, keep):
    """These scenes in the order in which a viewer would miss them: the first minute as it runs, then the scenes in which two people are close, then the greatest deeds (paintalive.dearest), then the rest."""
    from whatifs import paintalive as PA
    rows = [keep[j["key"]] for j in jobs]; shots = painted.get("shots") or []; first = {r[1] for r in rows if r[0] == "view" and r[3][0] < len(shots) and float((shots[r[3][0]] or {}).get("t0") or 0) < FIRST_S}
    at = {n: k for k, n in enumerate(PA.dearest(painted, lines, rows))}; start = lambda r: float((shots[r[3][0]] or {}).get("t0") or 0)
    return sorted(jobs, key=lambda j: (0, start(keep[j["key"]])) if keep[j["key"]][1] in first else (1, at.get(keep[j["key"]][1], len(at))))


def maker_of(path, own=""):
    """Who made this clip, for its record: our own movement, or the bought maker its file is named after (moved_: of MOVERS; great_: of GREAT_MOVERS); "" = the film machine or Google, as before."""
    m = re.fullmatch(r"(?:moved|great)_(clip_[a-z0-9_]+?)_[pvo][0-9a-f]{10}_[0-9]+[.]mp4", os.path.basename(str(path))); return own or (m[1] if m else "")


def mover(c, p=None):
    """K68: who made a clip that is kept, read where the film's papers hold it: "own" or the bought maker's name (the clip's "by"), "bought" = Google's (its scene stands among what this film p handed to the seller),
    "machine" = the film machine; "unknown" = no paper is here to say which of these two. A scene sold, refused and then made by the machine counts as bought."""
    c = c if isinstance(c, dict) else {}
    if c.get("by"): return str(c["by"])
    if c.get("soft"): return "machine"      # never Google's (paintalive.order)
    if not c or not isinstance(p, dict): return "unknown"
    key = os.path.basename(str(c.get("pic") or ""))[len("alive_"):-len(".mp4")]
    return "bought" if key in (p.get("great_sold") or {}) and key not in (p.get("great_lost") or ()) else "machine"


def own_stands(): return OWN in list_() and _own() is not None


def machine_needed():
    """Is the film machine's key worth a word to him? Never where our own movement moves the films, or the cell does not name the machine (1 January 2027)."""
    return MODAL in list_() and not own_stands()


def shape(name, up):
    """The kind in which this maker is bought for a wide scene (up: for an upright one); None = it makes none of that shape."""
    from whatifs import samplekinds as SK
    if name not in SK.KINDS: return None
    if name in ("clip_omni_720_3s", "clip_h3max_768_3s"): return name if up else None      # asked for upright by their bodies
    k = name.replace("_wide_", "_tall_") if up else name.replace("_tall_", "_wide_")
    return k if k in SK.KINDS else None


GREAT_SIDE, FITS = {"clip_mischief1_wide_5s": 720, "clip_longcat_wide_5s": 720, "clip_longcat_tall_5s": 720, "clip_mischief2_wide_5s": 768, "clip_mischief2_tall_5s": 768}, 1.12      # the short side of each next maker's picture (a maker that is not here makes a smaller one: never for a great scene); and a great scene is played no slower than Google's are (paintalive.sold: 5.6 seconds of a clip of five)


def great_named():
    """The maker the cell GREAT_MOVERS names, gone or not; "" = Google, or a name that makes no great scene."""
    try: name = str(S("GREAT_MOVERS") or "google").strip().lower()
    except Exception: return ""
    if name in ("", "google") or name in GREAT_SIDE: return name if name in GREAT_SIDE else ""
    if name not in _said: _said.add(name); log(f"GREAT_MOVERS names {scrub(name)[:40]!r}, which makes no great scene (unknown, or smaller than 720 on its short side): Google makes them", "WARN")
    return ""


def great_kind(secs, up=False):
    """The kind in which the maker named in the cell GREAT_MOVERS is bought for a great scene of so many seconds, wide or upright; None = Google makes it, as before."""
    from whatifs import samplekinds as SK, sellers as SL
    name = great_named(); kind = shape(name, up) if name else None
    return kind if kind in GREAT_SIDE and SK.KINDS[kind]["model"] not in _gone() and float(secs) <= FITS * SL.SECONDS[kind] + 1e-9 else None


def told(j):
    """The words the film machine is given for this scene, letter for letter (paintalive.order): the next maker gets the very same."""
    from whatifs import lookfirst as LF
    return LF.flat(j["words"]) if LF.on() and not j.get("seen") else j["words"]


def long_enough(name, secs, up):
    """Is this bought maker's clip long enough for so many seconds of a wide (up: an upright) scene, played as slowly as a scene may be?"""
    from whatifs import paintalive as PA, sellers as SL
    kind = shape(name, up); return bool(kind) and SL.SECONDS[kind] >= PA.SLOWEST * float(secs)


def takes(name, j):
    """May this maker have this scene? For our own movement any doubt is a no: a throw, a fall, two bodies that touch or a crowd never go to it."""
    try:
        if name == MODAL: return not j.get("beyond")
        if name == OWN: return name in list_() and _own() is not None and bool(_own().can(j))
        from whatifs import packaging as PKG, paintalive as PA, samplekinds as SK, sellers as SL
        kind = shape(name, j["h"] > j["w"]); t = told(j)
        return bool(kind) and os.path.isfile(j["first"]) and SL.SECONDS[kind] >= PA.SLOWEST * float(j.get("for") or j["secs"]) and t.isascii() and 0 < len(t) <= SK.text_most(kind) and not PKG.ad_risk(t)
    except Exception as e: log(f"whether {name} may move a scene was not known ({type(e).__name__}): it does not", "INFO"); return False


def make(name, jobs, p, wd, fits, sales=None, note=None, kept=None):
    """{scene key: [its clip]} of what this maker brought for these scenes, in their order. Never raises. p pays; fits = may so many rupees more be spent under the film's stop; sales, note, kept = the film's
    record of what was handed to a seller, written before the seller is asked (paintalive.great). Whatever breaks on the way, a clip that came home is given back: it is paid."""
    mine, home, old = [], lambda j: os.path.join(wd, "fields", j["file"]), set()
    try:
        jobs = [j for j in jobs if takes(name, j)]
        if name == MODAL or not jobs: return {}
        if name == OWN: got = _own().make(jobs, p, wd) or {}; return {j["key"]: list(got[j["key"]]) for j in jobs if got.get(j["key"])}
        from whatifs import paintalive as PA, shorts2 as SH
        mine = [{**j, "kind": shape(name, j["h"] > j["w"]), "buy": told(j), "file": f"moved_{name}_{j['key']}_{len((sales or {}).get(j['key']) or ())}.mp4"} for j in jobs]; old = {j["file"] for j in mine if os.path.isfile(home(j))}
        time_ = lambda: SH.time_left_min() is None or SH.time_left_min() >= TIME_LEAST_MIN
        return {k: [f] for k, f in PA.great(p, mine, wd, fits, kept, sales, note, most=PA.FILM_MOST, bear=LOST_MOST, go=time_).items()}
    except Exception as e: log(f"{name} moved no scene of {p.get('id')} ({type(e).__name__}: {scrub(e)[:100]})", "WARN", p.get("id")); return {j["key"]: [home(j)] for j in mine if j["file"] not in old and os.path.isfile(home(j))}


def inr(name):
    """One scene of this bought maker at today's price, in rupees."""
    from whatifs import paintalive as PA
    return PA.great_inr(name)


def scene_inr():
    """What a scene costs that the film machine's dollars do not reach: the first bought maker's price; None = none stands behind it, and Google's is bought as before."""
    names = paid(); return inr(names[0]) if names else None


def stands_now():
    """Can the maker at whose price the month is planned (scene_inr) be asked at this hour? Only then are the films' machine dollars given to their Shorts: a plan bears a door that is shut for an hour, what is given away does not come back."""
    names = paid(); return bool(names) and names[0] in able(None)


def scenes_least():
    """So many scenes a bought maker has to carry alone, or the film would end as stills: those that let a film go public, and where our own movement stands, those it cannot make."""
    from whatifs import comicfilm as CF, flowplan as FP, paintalive as PA
    return OWN_LEFT if own_stands() else math.ceil(PA.MOVING_LEAST * CF.ORDER_S[1] / FP.BEST_S)


def carries():
    """May a new film begin although the film machine is shut: can one of the bought makers be asked now, and do its scenes fit under a film's own stop beside everything else? What a film costs without its bought openings
    (bare_film_inr) leaves their money in that room already: the stand-in makes the openings too."""
    from whatifs import paintalive as PA
    try:
        names = able(None)
        return bool(names) and inr(names[0]) * scenes_least() <= PA.film_stop() - PA.bare_film_inr() + 1e-9
    except Exception as e: log(f"whether another maker carries a film was not read ({type(e).__name__}): none is begun on it", "WARN"); return False
