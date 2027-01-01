"""HOW MANY PICTURES STAND ON ONE PAINTED PAGE: six in place of four, tried once inside a film, and the wrong ones mended together on one page a film. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. Each picture is as large as before. The pictures that came out wrong are painted once more together on ONE mending page a film, where until now a whole page was painted again for one of them. The first film
# tries it by itself: its first page after the first minute holds six; is it right, the film and all later ones go on with six, else with four.
from __future__ import annotations
import datetime as dt
import math

from whatifs.core import S, iso, log, now_utc, parse_iso

SIZES = {4: "grid", 6: "page6", 9: "page9"}      # pictures on a page: its layout (paintbuy.LAYOUTS)
SAYS = {"grid": "one picture of four equal fields, two above and two below", "page6": "one picture of six equal fields, three above and three below", "page9": "one picture of nine equal fields, three rows of three"}
SPOTS = {"page6": ("top left", "top middle", "top right", "bottom left", "bottom middle", "bottom right"),
         "page9": ("top left", "top middle", "top right", "middle left", "in the very middle", "middle right", "bottom left", "bottom middle", "bottom right")}
FINE_PAGES = 2            # so many pages at the film's start are painted at the finer level: the first minute decides
TRIAL_BAD_MOST = 1        # so many of the trial page's pictures may be wrong (gone), as many as on a page of four as a rule; none may miss for a whole page
BAD_MOST = 1 / 3          # a film whose large pages have more wrong pictures than this takes the later ones back to four
WRONG = lambda s: sum(1 for m in s.get("mend") or () if m.get("lost"))      # a picture that only lacks a part of its deed says nothing of the size of a page (2 Jan 2027: pages of four miss as many): it is mended, and not counted here
SAID = "PAINT_PAGE_SAID"
NO_DAYS = 7               # so long a no stands; then the next film tries one larger page again, and nobody has to empty the cell


def want():
    """How many pictures a page is asked to hold (cell PAINT_PAGE): 4, 6 or 9. More than four only by the painter whose page can be made wider; the other one's stays at four."""
    from whatifs import paintbuy as PB
    try: n = int(S("PAINT_PAGE", int))
    except Exception: return 4
    return n if n in SIZES and PB._seller_kind() == PB.FINE_KIND else 4


def said(n):
    """What the trial said of a page of n: True, False, or None = not tried yet, or its no is older than NO_DAYS."""
    w = str(S("PAINT_PAGE_SAID", str) or "").split()
    if len(w) < 2 or w[0] != str(n): return None
    if w[1] == "yes": return True
    t = parse_iso(w[3]) if len(w) > 3 else None; return None if t and now_utc() - t > dt.timedelta(days=NO_DAYS) else False


def per():
    """So many pictures a page is reckoned with: four until the larger page has passed its trial."""
    n = want(); return n if n == 4 or said(n) else 4


def mends(sheet):
    """Do this page's wrong pictures go to the film's mending page, in place of a second painting of the whole page? The scenes' wide pages, no other."""
    return isinstance(sheet, dict) and sheet.get("flow") == "wide" and str(sheet.get("id") or "").startswith("flow_") and bool(S("PAINT_MEND_PAGE", bool))


def mixed():
    """Do two painters make a film: the finer one the pages that decide, the cell's painter all others (cell PAINT_FINE_PAGES)?"""
    from whatifs import paintbuy as PB
    return bool(S("PAINT_FINE_PAGES", bool)) and PB._seller_kind() != PB.FINE_KIND


def hands(p, script, great=()):
    """Once a film, before a page of it is asked for: who paints which page is written on the page itself, so that its price, its order and its second painting ask the same painter, whatever the cell says later.
    great = the ids of the pages that hold its great scenes: the last of them is its highest moment."""
    painted = script["painted"]
    if "hands" in painted or not mixed(): return False
    sheets = painted.get("sheets") or []; wide = [s for s in sheets if s.get("flow") == "wide" and str(s.get("id") or "").startswith("flow_")]
    if not wide: return False
    mine = {str(s.get("id")) for s in wide[:FINE_PAGES]} | {str(i) for i in list(great)[-1:]}
    for s in sheets:
        if "ready" not in s and (s.get("flow") == "cast" or str(s.get("id")) in mine): s["hand"] = "fine"
    painted["hands"] = sorted(str(s["id"]) for s in sheets if s.get("hand"))
    log(f"comic film {p['id']}: the finer painter makes {len(painted['hands'])} of its {len(sheets)} pages: {', '.join(painted['hands'])}", "INFO", p["id"]); return True


def more_inr(half=1.0):
    """What the finer painter's scene pages cost beside as many of the other's: kept free before the pages are counted that a film's money carries."""
    from whatifs import paintbuy as PB
    if not mixed(): return 0.0
    one = lambda s: PB.sheet_inr(s) * PB.part(s, half); return sum(one({"layout": "grid", "hand": "fine", **({"level": level()} if k < FINE_PAGES else {})}) - one({"layout": "grid"}) for k in range(FINE_PAGES + 1))


def sizes(n, each):
    """How n scenes lie on pages of `each`: a last page of four or fewer is a page of four."""
    out = [each] * (n // each); rest = n % each
    return out + ([next(k for k in sorted(SIZES) if k >= rest)] if rest else [])


def inr(n, half=1.0, usual=False):
    """The usual rupees of n scenes' pages with one look each (usual = for the month's plan alone: a page at what the seller's own bills say, falbill.share): the first two at the finer level, and the one mending page (without it: one page in five again)."""
    from whatifs import paintbuy as PB, storyrun as STR
    fine = {"hand": "fine"} if mixed() else {}; look = float(STR.look_usual() if usual else STR.look_inr()); one = lambda s: PB.sheet_inr(s) * PB.part(s, half, usual) + look; page = lambda k, x=False, f=False: one({"layout": SIZES[k], **({"level": level()} if x else {}), **(fine if f else {})}); P = sizes(n, per())
    all_ = sum(page(k, i < FINE_PAGES, i <= FINE_PAGES) for i, k in enumerate(P)); return all_ + page(per(), f=True) if S("PAINT_MEND_PAGE", bool) else 1.2 * all_


def level():
    x = str(S("PAINT_LEVEL_FIRST", str) or "").strip().casefold(); return x if x == "xhigh" else "high"


def _laid(scenes, people, power, some, after=0, first=True, **marks):
    """The pages of these scenes, their numbers going on after `after`; first = they begin the film."""
    from whatifs import flowplan as FP
    out = [dict(s, **marks) for s in FP.scene_sheets(scenes, people, power=power, pages=some, after=after)] if scenes else []
    if first and level() == "xhigh":
        for s in out[:FINE_PAGES]: s["level"] = "xhigh"
    return out


def lay(scenes, people, power=None):
    """A film's pages. While the larger page is untried: its first minute on pages of four, then ONE larger page, the trial; what stands behind it waits for its answer (settle)."""
    from whatifs import flowplan as FP
    n = want(); yes = said(n)
    if n == 4 or yes is not None: return _laid(scenes, people, power, sizes(len(scenes), per()))
    k = 4 * math.ceil(sum(1 for s in scenes if float(s.get("t0") or 0) < 60.0) / 4); head, trial, rest = scenes[:k], scenes[k:k + n], scenes[k + n:]
    if len(trial) < n: return _laid(scenes, people, power, sizes(len(scenes), 4))      # too short a film to try it in
    a = _laid(head, people, power, sizes(len(head), 4)); b = _laid(trial, people, power, [n], len(a), not a, trial=n)
    return a + b + _laid(rest, people, power, sizes(len(rest), n), len(a) + 1, False, waits=True)


def _scenes_of(painted, sheets):
    """The scenes these pages hold, in the film's order; a second choice names none of its own."""
    from whatifs import flowplan as FP
    names = {str(f.get("name")) for s in sheets for f in s.get("fields") or ()}
    return [s for s in painted["flow"].get("scenes") or [] if FP.field(s["n"]) in names]


def _again_in_four(p, script, sheets):
    """These pages are laid anew, four pictures on each, where they stood; what is hidden in one of their pictures stays hidden there."""
    from whatifs import flowplan as FP
    painted = script["painted"]; every = painted["sheets"]; scenes = _scenes_of(painted, sheets); hidden = {f["name"]: f["hidden"] for s in sheets for f in s.get("fields") or () if f.get("hidden")}
    last = max([int(x) for s in every if (x := str(s.get("id") or "")[5:]).isdigit() and str(s["id"]).startswith("flow_")], default=0)
    new = _laid(scenes, painted["flow"]["people"], painted["flow"].get("power_look"), sizes(len(scenes), 4), last, any(s.get("level") for s in sheets))
    for s in new:
        for f in s["fields"]:
            if f["name"] in hidden: f["hidden"] = hidden[f["name"]]
    FP.of_kind(new, script.get("paper")); at = every.index(sheets[0]); gone = {id(s) for s in sheets}
    painted["sheets"] = [s for s in every[:at] if id(s) not in gone] + new + [s for s in every[at:] if id(s) not in gone]; return new


def begin(p, script):
    """A film's painting begins: its pages, laid when it was directed (weeks ahead, perhaps), are laid once more by what the trial has said since. Once a film, before a page of it is asked for. True = they changed."""
    from whatifs import flowplan as FP, scenerules as SR
    painted = script["painted"]
    if painted.get("page_laid"): return False
    painted["page_laid"] = True; every = painted.get("sheets") or []; wide = [s for s in every if s.get("flow") == "wide" and str(s.get("id") or "").startswith("flow_")]
    if not wide or p.get("painted_lost") or any("ready" in s for s in wide): return False
    new = lay(_scenes_of(painted, wide), painted["flow"]["people"], painted["flow"].get("power_look")); face = lambda ss: [(s.get("layout"), s.get("trial"), bool(s.get("waits"))) for s in ss]
    if face(new) == face(wide): return False
    hidden = {f["name"]: f["hidden"] for s in wide for f in s.get("fields") or () if f.get("hidden")}
    for s in new:
        for f in s["fields"]:
            if f["name"] in hidden: f["hidden"] = hidden[f["name"]]
    SR.apart(new, painted["flow"]); FP.of_kind(new, script.get("paper")); at = every.index(wide[0]); gone = {id(s) for s in wide}
    painted["sheets"] = [s for s in every[:at] if id(s) not in gone] + new + [s for s in every[at:] if id(s) not in gone]
    log(f"comic film {p['id']}: its {len(wide)} painted pages are laid anew as {len(new)}: the larger page has its answer since it was directed", "INFO", p["id"]); return True


def settle(p, script):
    """After the pages of a visit were bought. The trial page is home: its answer is written down for good (cell PAINT_PAGE_SAID) and what waited for it is free, as it lies or laid anew in fours. A larger page
    its painter did not deliver is laid anew in fours, which the other painter can make too. True = pages stand in the list that nobody has asked for yet."""
    from whatifs.core import set_setting
    painted = script["painted"]; sheets = painted["sheets"]; t = next((s for s in sheets if s.get("trial") and not s.get("judged")), None); fresh = False
    missed = lambda s: s.get("ready") is False and "was not bought" in str(s.get("fault"))
    if t and ("ready" in t or str(t.get("id")) in (p.get("painted_lost") or ())):
        n, bad = int(t["trial"]), WRONG(t); t["judged"] = True; rest = [s for s in sheets if s.get("waits")]
        known = "ready" in t and not missed(t) and not t.get("unlooked"); right = known and bool(t.get("ready")) and bad <= TRIAL_BAD_MOST
        if known and (right or not said(n)):      # nobody saw it, or it never came: no answer, and the next film tries; one page's no does not take back another film's yes (a whole bad film does: mend)
            set_setting(SAID, f"{n} {'yes' if right else 'no'} {p['id']} {iso(now_utc())}")
            log(f"comic film {p['id']}: the first page of {n} pictures was looked at: " + (f"right, {bad} wrong, {len(t.get('mend') or ())} of them for the mending page: the film goes on with {n}" if right else f"not right ({bad} wrong pictures{'' if t['ready'] else ', the page cannot be used'}): this film and the next ones stay with four"), "INFO" if right else "WARN", p["id"])
        for s in rest: s.pop("waits", None)
        if rest and not right: _again_in_four(p, script, rest)
        fresh = bool(rest)
    down = [s for s in painted["sheets"] if s.get("layout") in SPOTS and missed(s)]
    if down:
        log(f"comic film {p['id']}: {len(down)} large pages were not delivered: their pictures are ordered four on a page", "WARN", p["id"]); _again_in_four(p, script, down); fresh = True
    return fresh


def mend(p, script, great=()):
    """Every page of the scenes is home or lost: what came out wrong is painted once more, together, on one page, each with what was wrong said beside it. What opens the film first, then its great scenes (great =
    their pages' ids), then a picture that is gone before one that only lacks its deed. True = that page stands in the list."""
    from whatifs import flowplan as FP, scenerules as SR
    from whatifs.core import set_setting
    painted = script["painted"]; sheets = painted["sheets"]
    if "mended" in painted or not S("PAINT_MEND_PAGE", bool) or any(s.get("waits") for s in sheets): return False
    big = [s for s in sheets if s.get("layout") in SPOTS and s.get("ready") and not s.get("mends")]; n = sum(len(s.get("fields") or ()) + WRONG(s) for s in big); bad = sum(map(WRONG, big))
    if n >= 12 and bad > BAD_MOST * n and said(want()):
        set_setting(SAID, f"{want()} no {p['id']} {iso(now_utc())}"); log(f"comic film {p['id']}: {bad} of the {n} pictures on its large pages were wrong: the next films stay with four", "WARN", p["id"])
    by = {FP.field(s["n"]): s for s in painted["flow"].get("scenes") or []}; rows = {}; seen = set()      # seen = what an eye found wrong; the rest were only cut off by their fields
    for s in sheets:
        for m in s.get("mend") or ():
            name = str(m.get("name"))
            if name.endswith(FP.THEN): continue      # a second pose that came out wrong is left out, its scene stays as it is
            name = name if name in by else name[:-2]      # a second choice is the scene's own picture
            if name in by and not m.get("cut"): seen.add(name)
            if name in by and (m.get("lost") or name not in rows): rows[name] = {**m, "name": name, "great": s.get("id") in great}
    have = {str(f.get("name")) for s in sheets if s.get("ready") for f in s.get("fields") or ()}
    for m in rows.values(): m["lost"] = m["name"] not in have and m["name"] + "_b" not in have
    rows = {n: m for n, m in rows.items() if n in seen or m["lost"]}      # K96 2: a cut picture whose scene has its other view takes that one
    if rows and not set(rows) & seen:      # no page is ordered for cut pictures alone (they begin from the nearest painting, flowplan.shots); only the film's first picture is bought by itself
        first = next(iter(by)); rows = {first: rows[first]} if first in rows else {}
    painted["mended"] = len(rows)
    if not rows: return False
    opens = lambda m: float(by[m["name"]].get("t0") or 0) < 60.0
    pick = sorted(rows.values(), key=lambda m: (not opens(m), not m["great"], not m["lost"], by[m["name"]]["n"]))[:per()]; why = {m["name"]: m for m in pick}
    page, = FP.scene_sheets(sorted((by[m["name"]] for m in pick), key=lambda s: s["n"]), painted["flow"]["people"], pre="mend_", power=painted["flow"].get("power_look"), pages=sizes(len(pick), per()), field_pre="flow_")
    if any(opens(m) for m in pick) and level() == "xhigh": page["level"] = "xhigh"
    hidden = {f["name"]: f["hidden"] for s in sheets for f in s.get("fields") or () if f.get("hidden")}
    for f in page["fields"]:
        m = why.get(f["name"]) or why.get(f["name"][:-2]) or {}
        f["again"] = f" In the last painting this was wrong and must be right now: {str(m.get('why') or 'it did not show what it says')[:200].rstrip('. ')}."
        if not m.get("lost"): f["stands"] = True      # its first picture can be used: only a better one takes its place
        if f["name"] in hidden: f["hidden"] = hidden[f["name"]]
    if painted.get("hands") and any(opens(m) or m["great"] for m in pick): page["hand"] = "fine"      # what decides is mended by who painted it
    page["mends"] = True; SR.apart([page], painted["flow"]); FP.of_kind([page], script.get("paper")); sheets.append(page)
    log(f"comic film {p['id']}: {len(rows)} of its pictures came out wrong: {len(pick)} are painted once more on one page", "INFO", p["id"]); return True
