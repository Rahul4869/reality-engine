"""Painted people who really ACT (2 Jan 2027). The owner of the channel on the sample of 1 January: "such a slideshow (just changing pictures fast)". A scene's person is no longer one still figure: the director says what
each one does with the body, one painted page holds eight drawings of that person in that action (over the grey guide page of whatifs/actions), and the drawings are played over the painted place, which is painted without
whoever acts. One page per (person in this outfit, action), bought once and used in every scene, in the phone's upright version too.

Nothing here can stop a film: no library, no money, a page the painter cannot do = the scene is the still painting it is today. ACTING_ON FALSE = no word, no order and no picture differs from before."""
import copy, hashlib, json, math, os, re, subprocess

from whatifs.core import S, log, scrub

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "actions")
PAGE_KIND = "pic_google_wide2k"      # the painter of every action page: both trial pages of 2 Jan 2027 followed the guide in 8 of 8 drawings. It takes half-price orders; no second painter stands in, for its drawings would be another person
GOOD_LEAST = 5                       # a page with fewer good drawings is painted once more, then given up
LONGER = (1.6, 1.0, .9)              # a scene in which people act carries so much longer than one still painting: (best, least under it, most over it)
GROUND = .93                         # where the feet stand, in parts of the picture's height
BODY = .80                           # a standing figure's part of its cell (the guide: head at y 60, ground at y 473 of 512)
AT = {"left": .3, "middle": .5, "right": .7}
SIZES = {"small": .38, "whole": .72, "near": .86}      # a whole figure's height in parts of the picture's. Big bodies close to us hold the viewer (the owner, 2 Jan 2027: "the movement was okayish"): under NEAR only where the scene says that the smallness is the story
NEAR = .6
HALF = {False: 1.0, True: .76}       # and a half figure's, wide and upright, cut off by the lower edge
TALL = .86                           # upright a whole figure is so much smaller, or its arms and legs leave the picture
ROUNDS = 2                           # a run or a walk goes round so often in one scene, then something happens to it or it has left the picture
RUN = (3, 2, 2, 3, 3, 2, 2, 3)       # its eight drawings, at 30 pictures a second
BEATS = {"stop_dead": (None, 3), "slip_fall": (None, 7), "throw": (3, 5), "point": (3, 5), "hands_up": (1, 5), "reach_grab": (1, 4), "slap_table": (3, 5), "laugh": (1, 3), "recoil": (1, 4), "turn_look_back": (1, 5), "open_door": (3, 6)}      # which drawing (from 0) winds up and which one is the hit; the slow actions keep the time of their recording
JOLT = {"slip_fall": "fall", "slap_table": "blow", "stop_dead": "", "recoil": "", "throw": ""}      # at these hits the camera jolts for three pictures; the word = the sound the film's own sounds may put there
GUIDE_LINE = 473 / 512               # the ground line of a cell
WIDE_PAGE = (2048, 1152)             # the painter paints 16:9: the guide's 2:1 page lies in its middle, and what comes home is cut back to it


# ------------------------------------------------------------------ the library and the switch
def library():
    """{action: what it is} of whatifs/actions/actions.json, or {}: without it nobody acts."""
    try:
        with open(os.path.join(HERE, "actions.json"), encoding="utf-8") as f: d = json.load(f)
        return {k: v for k, v in d.items() if isinstance(v, dict) and v.get("say") and len(v.get("hold") or []) >= GOOD_LEAST}
    except (OSError, ValueError): return {}


def _pages():
    """The module that knows the guide pages (actpage), or None."""
    try:
        from whatifs import actpage as AP
        return AP
    except ImportError: return None


def on():
    """Do the people of our films act: the cell ACTING_ON, our own movement alone, and the library is here."""
    from whatifs import paintalive as PA
    try: return bool(S("ACTING_ON", bool)) and PA.own_only() and _pages() is not None and bool(library())
    except Exception: return False


def times(action, e):
    """So many pictures each drawing stands, never equal: a rest, a wind-up that is held, the way in two and two, the hit held longest, then past it, settled, and after (at 30 pictures a second). -> ([pictures at 30 a second], the drawing of the hit or None)."""
    hold = [max(1.0, float(h)) * 30 / 24 for h in e["hold"]]; n = len(hold); name = re.sub(r"_(at_us|front)$", "", action)
    if e.get("loop"): return ([float(x) for x in RUN] if name == "run" and n == 8 else hold), None
    beat = BEATS.get(name) or (None, None); wind, hit = (e.get("wind", beat[0]), e.get("hit", beat[1]))      # a guide page may name its own
    if hit is None or not 0 < hit < n: return hold, None
    out = [2.0] * n
    if wind is not None: out[:wind] = [max(2.0, 6.0 / wind)] * wind; out[wind] = 9.0
    for k, v in zip(range(hit, n), (12.0, 4.0, 5.0, 8.0, 8.0, 8.0, 8.0)): out[k] = v
    return out, hit


def longer(t):
    """flowplan.lengths with acting: an action and its sentence need time; the pictures that saves pay for the action pages."""
    _least, best, _most, whole = t; b = round(best + LONGER[0], 2)
    return round(b - 1.6 - LONGER[1] + 1.0, 2), b, round(b + LONGER[2], 2), round(whole + LONGER[0], 2)


# ------------------------------------------------------------------ what the director is told and answers
def say():
    """The director's paragraph: the actions with their meaning and how an act is written."""
    lib = library(); front = lambda k, v: re.search(r"_(at_us|front)$", k) or str(v.get("view")) == "front34"
    def row(half):
        mine = [(k, v) for k, v in lib.items() if (v.get("crop") == "half") == half]; mine.sort(key=lambda q: not front(*q)); return "; ".join(f"{k}{' (to us)' if front(k, v) else ''} = {str(v['say']).rstrip('.')}" for k, v in mine)
    return ("ACTING. Our painted people really move. For every scene with a person add \"acts\": what each one who matters DOES with the body, told from the words of that moment, never for its own sake and never counted. Each: "
            "{\"who\": name, \"does\": one action of the list, \"on\": the spoken word at which it begins, \"until\": the spoken word at which it is over, \"looks\": \"left\" or \"right\", \"at\": \"left\", \"middle\" or \"right\" of the picture, \"size\": \"whole\" or \"near\"}, "
            "or {\"who\": name, \"does\": \"stands\", \"why\": three words}. At a turn of the story also \"turn\": true in that act. Two people may act in one scene, one AFTER the other; one person may do two things in a row, both seen whole or both close. Somebody held, carried or touched by another stands.\n"
            "WHERE: an act is a BEAT OF FORCE or of feeling at a turn of the story, never mere walking: a body winds up, strikes or is struck, and it is over. At EVERY turn one; above all in the first ten seconds.\n"
            "WHAT HOLDS HIM: big bodies close to us. The first choice is an action marked (to us), seen from low down and half from the front; the side only for two who face each other. Put \"on\" at the word of the blow, not before it. \"small\": why, in three words, only where being small in a wide place IS the story. "
            "A run or walk lasts under two seconds: then something happens to it in the same scene (run, then slip_fall), or the scene ends as they leave the picture. An action must be what the words tell: where none fits, they stand.\n"
            f"SEEN WHOLE: {row(False)}.\nSEEN HALF, CLOSE: {row(True)}.\n"
            "Where somebody acts, also add \"empty\": the same picture WITHOUT whoever acts, seen from low down, in one or two sentences: the place, its free floor or ground, its light, and whoever else stays still in it. \"first\" and \"goes\" are written as always.")


def read(x, s, spoken, who, names, second):
    """{"acts": [...], "empty": "..."} of one scene of the director's answer, on the film's clock; {} = nobody acts in it. What is unknown is left out, never asked again. second = flowplan._second."""
    lib = library(); acts = []; last = 0.0
    for a in x.get("acts") or [] if isinstance(x.get("acts"), list) else []:
        if not isinstance(a, dict): continue
        does = re.sub(r"[^a-z]+", "_", str(a.get("does") or "").lower()).strip("_"); name = next((n for n in names.get(str(a.get("who") or "").strip().casefold(), []) if n in who), None)
        if name is None or does not in lib: continue
        if any(q["who"] == name and lib[q["does"]].get("crop") != lib[does].get("crop") for q in acts): continue      # a body seen whole does not turn into a half one in the same picture
        at = second(a.get("on"), spoken, last, s) if a.get("on") else None; at = last if at is None else max(last if any(q["who"] == name for q in acts) else 0.0, at); loop = lib[does].get("loop"); natural = sum(times(does, lib[does])[0]) / 30 * (ROUNDS if loop else 1)
        till = second(a.get("until"), spoken, at + .2, s) if a.get("until") else None; till = min(s["secs"], max(at + .8 * natural, till if till is not None else at + 1.2 * natural)); till = min(till, at + natural) if loop else till
        if at > s["secs"] - .6: continue      # no time is left for it in this scene
        acts.append({"who": name, "does": does, "t0": round(s["t0"] + at, 2), "t1": round(s["t0"] + till, 2), "looks": "left" if str(a.get("looks")).strip().lower() == "left" else "right", "at": str(a.get("at")).strip().lower() if str(a.get("at")).strip().lower() in AT else "",
                     "size": "small" if str(a.get("small") or "").strip() else "near" if str(a.get("size")).strip().lower() == "near" else "whole", **({"turn": True} if a.get("turn") is True else {})}); last = round(min(till, s["secs"]), 2)
    if not acts or all(lib[a["does"]].get("loop") for a in acts) and sum(a["t1"] - a["t0"] for a in acts) < .4 * s["secs"]: return {}      # a run alone is over before its scene is: it stays a painting
    return {"acts": acts[:4], **({"empty": e} if (e := " ".join(str(x.get("empty") or "").split())[:500]) else {})}


def followed(scenes):
    """A scene that goes back to an earlier picture (scenerules: "like") plays that picture's acts on its own seconds; an act of somebody a mend took out of the scene falls away."""
    by = {s["n"]: s for s in scenes}
    for s in scenes:
        src = by.get(s.get("like"))
        if src is not None:
            s.pop("acts", None); s.pop("empty", None)
            if src.get("acts"):
                k = s["secs"] / max(.1, src["secs"]); s["acts"] = [{**a, "t0": round(s["t0"] + (a["t0"] - src["t0"]) * k, 2), "t1": round(s["t0"] + (a["t1"] - src["t0"]) * k, 2)} for a in src["acts"]]
                if src.get("empty"): s["empty"] = src["empty"]
        if s.get("acts"):
            s["acts"] = [a for a in s["acts"] if a["who"] in s["who"] and a["t0"] < s["t1"] - .3]
            if not s["acts"]: s.pop("acts"); s.pop("empty", None)
    return scenes


# ------------------------------------------------------------------ which pages are painted
def _wears(s, person): return str((s.get("worn") or {}).get(person["name"]) or person.get("clothes") or "")


def _key(s, a, people): return a["who"], hashlib.sha1(_wears(s, people[a["who"]]).casefold().encode()).hexdigest()[:6], a["does"]


def freed(scenes_now, secs, second_now=0):
    """So many orders a film of `secs` seconds needs less for its scenes than one in which nobody acts: no more action pages are ordered than these."""
    from whatifs import flowplan as FP, paintpage as PG
    still = math.ceil(secs / FP.still_lengths()[1]); before = still + min(FP.second_poses(secs, acting=False), (still + 1) // 2)
    return max(0, math.ceil(before / PG.per()) - math.ceil((scenes_now + second_now) / PG.per()))


def most(scenes_now, secs, second_now, room):
    """The most action pages of this film: the cell ACT_PAGES_MOST, what its longer scenes save, and what its stop still carries; the smallest of the three."""
    try: cell = max(0, int(float(S("ACT_PAGES_MOST") or 0)))
    except (TypeError, ValueError): cell = 0
    return max(0, min(cell, freed(scenes_now, secs, second_now), int(room)))


SHORT_PAGES = 2      # of an own Short


def for_short(ep, flow, pages, most=SHORT_PAGES):
    """The action pages of an own Short (it has no page of its people: whoever acts is shown to the painter by another picture of the Short's first page, which is painted before), and its pages with the played places empty. -> the action pages."""
    from whatifs import flowplan as FP
    scenes = flow["scenes"]; followed(scenes); first = {f["name"] for f in pages[0]["fields"]}; play = []; pictured = {}
    try: most = min(most, int(float(S("ACT_PAGES_MOST") or 0)))
    except (TypeError, ValueError): most = 0
    for s in scenes:      # who acts here must be seen in a scene that stays painted
        if not s.get("acts") or s["n"] in pictured.values(): continue
        seen = {w: pictured.get(w) or next((q["n"] for q in sorted(scenes, key=lambda q: len(q["who"])) if q is not s and q not in play and not q.get("like") and w in q["who"] and FP.field(q["n"]) in first), None) for w in {a["who"] for a in s["acts"]}}
        if all(seen.values()): pictured.update(seen); play.append(s)
    cast = [{"fields": [{"of": w, "name": FP.field(n)} for w, n in pictured.items()]}]; out = sheets(ep, flow, play, cast, max(0, most))
    emptied(pages, scenes, flow["people"])
    return out


def choose(scenes, people, most):
    """[(key, action, person, scene)] of the pages worth painting, the dearest first, and {scene number: its keys}. A scene is played only when every act in it has its page; a page that serves several scenes comes before one that serves one, the first ten seconds and the turns of the story before the rest."""
    by = {x["name"]: x for x in people if not x.get("creature") and not x.get("child")}; need = {}
    for s in scenes:
        if s.get("acts") and all(a["who"] in by for a in s["acts"]): need[s["n"]] = {_key(s, a, by): (a["does"], by[a["who"]], s) for a in s["acts"]}
    def value(s):      # a turn of the story and the first ten seconds before all else; mere walking last
        acts = s.get("acts") or []; force = any(a.get("turn") for a in acts) or s.get("power") == "great"; walks = all(re.match(r"walk|back_away|crawl", a["does"]) for a in acts)
        return (4.0 if float(s["t0"]) < 10 else 1.5 if float(s["t0"]) < 60 else 1.0) * (3.0 if force else 1.5 if s.get("hits") or s.get("close") else 1.0) * (.2 if walks else 1.0)
    worth = {s["n"]: value(s) for s in scenes}; got, order = set(), []
    while True:
        best = None
        for n, keys in need.items():
            new = set(keys) - got
            if not new or len(got) + len(new) > most: continue
            gain = sum(worth[m] for m, k in need.items() if set(k) - got and not set(k) - got - new) / len(new)
            if best is None or gain > best[0] + 1e-9: best = (gain, n, new)
        if best is None: break
        for k in need[best[1]]:
            if k in best[2]: order.append((k, *need[best[1]][k]))
        got |= best[2]
    return order, {n: list(k) for n, k in need.items() if set(k) <= got}


def sheets(pid, made, own, cast, most):
    """The action pages of this film as sheets to be bought (they stand between the people's pages and the scenes'), and made["scenes"] marked: "plays" = [the page of each act]. cast = the people's sheets: whoever has no picture there does not act."""
    pictured = {f["of"]: f["name"] for c in cast for f in reversed(c.get("fields") or []) if f.get("of") and not str(f.get("name")).endswith("_back")}
    for s in made["scenes"]: s.pop("plays", None)
    order, plays = choose([s for s in own], [x for x in made["people"] if x["name"] in pictured], most); lib = library(); out, ids = [], {}
    for k, (key, does, person, s) in enumerate(order, 1):
        ids[key] = f"act_{k:02d}"; wears = _wears(s, person)
        out.append({"id": ids[key], "kind": "place", "moment": True, "flow": "act", "of": person["name"], "action": does, "layout": "act", "ground": "none", "beings": [person["name"]], "picture": pictured[person["name"]],
                    "person": {k: person.get(k) for k in ("name", "called", "look", "sex")}, "wears": wears, "first_wears": str(person.get("clothes") or ""), "fields": [{"name": ids[key]}]})
    by = {x["name"]: x for x in made["people"]}
    for s in own:
        if s["n"] in plays: s["plays"] = [ids[_key(s, a, by)] for a in s["acts"]]
    asked = sorted({a["does"] for s in own for a in s.get("acts") or []})
    log(f"film {pid}: {sum(1 for s in own if s.get('acts'))} of its {len(own)} scenes were directed with somebody acting, {len(plays)} are played from {len(out)} action pages (at most {most}): {', '.join(asked)[:200]}", "INFO", pid)
    return out


FREE = "The ground or floor of the lower third lies open and free from side to side: somebody who is NOT painted here will move over it."
CLOSE_FREE = "Somebody who is NOT painted here will stand close before us: the {} of the picture holds nobody and nothing that matters."


def emptied(pages, scenes, people):
    """The fields of the scenes that are played: the place without whoever acts. What the field said before is kept in it ("whole"), for the day a page cannot be painted."""
    from whatifs import flowplan as FP
    by = {FP.field(s["n"]): s for s in scenes if s.get("plays")}; called = {x["name"]: x["called"] for x in people}; lib = library()
    for sh in pages:
        if not isinstance(sh, dict) or sh.get("flow") not in ("wide", "tall"): continue
        for f in sh.get("fields") or []:
            s = by.get(f.get("name"))
            if not s or f.get("plays"): continue
            away = list(dict.fromkeys(a["who"] for a in s["acts"])); rest = [w for w in s["who"] if w not in away]; near = any(lib[a["does"]].get("crop") == "half" for a in s["acts"]); spot = s["acts"][0].get("at") or "middle"
            what = s.get("empty") or "The place itself as the words say, with its light, its free floor and its things."; gone = " and ".join(called.get(w, w) for w in away)
            new = {"text": f"{s['place']}. Seen {s['view']}. {what} {CLOSE_FREE.format(spot) if near else FREE}", "deed": what, "count": FP.how_many({**s, "who": rest, "first": what}, people), "in": " ".join(x for x in (f"In it: {', '.join(rest)}." if rest else "", f"Not in it: {gone}.") if x)}
            f["whole"] = {k: f[k] for k in (*new, "worn") if k in f}; f.pop("worn", None); f.update(new); f["plays"] = list(s["plays"])
        if keep := [p for f in sh.get("fields") or [] for p in f.get("plays") or []]: sh["plays"] = list(dict.fromkeys(keep))
    return pages


def settled(sh, lost=()):
    """Is this action page decided: painted, or given up?"""
    return "ready" in sh or str(sh.get("id") or "") in lost


def may_paint(sh, every, lost=()):
    """Before a page of scenes is ordered: False while an action page its scenes play from is still out. Where one was given up, its scenes are painted with their people in them, as in any film."""
    if not sh.get("plays"): return True
    acts = {str(a.get("id")): a for a in every if isinstance(a, dict) and a.get("flow") == "act"}
    if any(k in acts and not settled(acts[k], lost) for k in sh["plays"]): return False
    good = lambda k: bool((acts.get(k) or {}).get("ready")) and k not in lost
    for f in sh.get("fields") or []:
        if f.get("plays") and not all(good(k) for k in f["plays"]): whole(f)
    sh["plays"] = list(dict.fromkeys(k for f in sh.get("fields") or [] for k in f.get("plays") or []))
    if not sh["plays"]: sh.pop("plays")
    return True


def whole(f):
    """A scene's field is ordered with its people again."""
    for k in ("text", "deed", "count", "in"): f.pop(k, None)
    f.update(f.pop("whole", {})); f.pop("plays", None)


def staged(painted):
    """Once everything is painted: each scene whose place was painted empty and whose pages are there gets "stage" = its acts with their pages; flowplan.shots hands it on."""
    fields = painted.get("fields") or {}; empty = {str(f.get("name")): f["plays"] for sh in painted.get("sheets") or [] if isinstance(sh, dict) and sh.get("ready") for f in sh.get("fields") or [] if isinstance(f, dict) and f.get("plays")}
    from whatifs import flowplan as FP
    for s in (painted.get("flow") or {}).get("scenes") or []:
        s.pop("stage", None); keys = empty.get(FP.field(s["n"]))
        if keys and len(keys) == len(s.get("acts") or []) and (fields.get(FP.field(s["n"])) or {}).get("pic") and all((fields.get(k) or {}).get("pic") for k in keys): s["stage"] = [{**a, "page": fields[k]["pic"]} for a, k in zip(s["acts"], keys)]


def told(p, painted):
    """The film's mark for the list of what was decided: somebody acts in it, or its story gave nobody anything to do."""
    if not on(): return
    scenes = painted["flow"]["scenes"]; n = sum(1 for s in scenes if s.get("stage")); lost = [sh for sh in painted.get("sheets") or [] if isinstance(sh, dict) and sh.get("flow") == "act" and not sh.get("ready")]
    log(f"film {p['id']}: in {n} of its {len(scenes)} scenes the people act" + (f"; {len(lost)} action pages were given up, those scenes are paintings" if lost else ""), "INFO", p["id"])
    if n or not any(s.get("acts") for s in scenes):
        try:
            from whatifs import decided as DEC
            DEC.mark("ACTING_ON", p["id"])
        except Exception as e: log(f"the mark of the acting was not kept ({type(e).__name__})", "WARN", p["id"])


def borrowed(stage, src, s):
    """The acts of scene src on the seconds of scene s, which shows src's painting."""
    k = s["secs"] / max(.1, src["secs"])
    return [{**a, "t0": round(s["t0"] + (a["t0"] - src["t0"]) * k, 2), "t1": round(s["t0"] + (a["t1"] - src["t0"]) * k, 2)} for a in stage]


# ------------------------------------------------------------------ the order of a page, and the page that comes home
def order(sheet):
    """The painter's words for one action page. The first attached picture is the guide page, the second the person."""
    a = library().get(sheet["action"]) or {}; x = sheet["person"]; cols, rows = a.get("grid") or [4, 2]; n = cols * rows; word = {8: "eight", 6: "six", 4: "four"}.get(n, str(n)); half = a.get("crop") == "half"
    outfit = sheet["wears"] if sheet["wears"] != sheet["first_wears"] else ""; _t, hit = times(sheet["action"], a); wind = (a.get("wind") if a.get("wind") is not None else (BEATS.get(re.sub(r"_(at_us|front)$", "", sheet["action"])) or (None,))[0]); far = [k + 1 for k in (wind, hit) if k is not None]
    from whatifs import tellkind as TK
    return (f"Paint {word} drawings of ONE person in one movement: {str(a.get('say') or sheet['action']).rstrip('.')}.\n"
            f"The FIRST attached picture is the guide page: {word} bare grey bodies, {cols} in a row, {rows} rows. The SECOND attached picture shows the person: {x.get('called')}. {x.get('look')}.\n"
            f"Put this person in the place of every grey body: the same pose, the same size, the same spot of the page, turned the same way, hands and feet where the grey ones are{', cut off below at the same line' if half else ', the feet on the same line'}. {word.capitalize()} bodies, nobody else.\n"
            + (f"The pose is strong: in drawing {' and '.join(map(str, far))} arms, legs and back go a little further than the grey body. " if far else "") + "The head leads, the hands come last; coat, hair and whatever hangs loose arrive later than the body and still hang back.\n"
            + (f"The clothes are NOT those of the second picture: in all {word} the person wears {outfit}.\n" if outfit else "")
            + f"The person carries and wears exactly this, in all {word}, nothing else: {sheet['wears']}. The grey bodies are bare: no coat tail, scarf, bag or hair comes from them.\n"
            f"HOW THE PERSON IS DRAWN, the same in all {word}: {TK.PERSON} The face shows what the movement feels like.\n"
            "Pure white everywhere behind and between the bodies, also in the empty bands above and below. No ground, no shadow on the ground, no line of the guide, no frame, no grey, no numbers, no lettering.")


def guide_page(action, folder):
    """The guide page as the painter gets it: its 2:1 page in the middle of a white 16:9 one, so that no cell is stretched."""
    from PIL import Image
    src = _pages().guide(action); to = os.path.join(folder, f"guide_{action}.png")
    if not os.path.isfile(to):
        os.makedirs(folder, exist_ok=True)
        with Image.open(src) as im: im = im.convert("RGB"); w, h = WIDE_PAGE; page = Image.new("RGB", (w, h), (255, 255, 255)); g = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS) if im.size[0] != w else im; page.paste(g, (0, (h - g.size[1]) // 2)); page.save(to)
    return to


def refs(sheet, fields, wd, fetch=None):
    """The two pictures that go with the order, or None while the person's own picture is not there."""
    rel = str((fields.get(sheet.get("picture")) or {}).get("pic") or ""); path = os.path.join(wd, rel)
    if not rel: return None
    if not os.path.isfile(path):
        from whatifs import skins as SK
        try: os.makedirs(os.path.dirname(path), exist_ok=True); (fetch or SK._fetch)(os.path.basename(path), path)
        except Exception as e: log(f"the picture of a person who acts did not come down ({scrub(e)[:80]})", "WARN")
    return [("", guide_page(sheet["action"], wd)), ("", path)] if os.path.isfile(path) else None


def page_of(path, to):
    """What the painter sent, cut back to the guide's 2:1 page."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB"); w, h = im.size; want = round(w / 2)
        if h > want: top = (h - want) // 2; im = im.crop((0, top, w, top + want))
        os.makedirs(os.path.dirname(to), exist_ok=True); im.save(to)
    return to


def drawings(page, action):
    """([the cut-out drawings, BGRA, None where one is not usable], [what is wrong with each, "" = nothing]), read through actpage."""
    got = _pages().cells(page, action)
    return [d["rgba"] if d.get("ok") else None for d in got], ["" if d.get("ok") else ", ".join(d.get("wrong") or ["nobody is drawn there"]) for d in got]


def sheet_ready(fid, sheet, wd, buy=None, pays=None, paper=None, skip_pays=False, before_full=None, defer_retry=None, second=False, kept=None, tally=None):
    """paintbuy.sheet_ready for an action page: bought, cut, read by code alone. Small things cost nothing: a bad drawing is left out and its neighbour stands longer. Fewer than GOOD_LEAST good ones = ONE mend, then it is given up. Never raises but for an order that is out."""
    from whatifs import paintbuy as PB, sellers as SL
    ep, sid = PB._ep(fid), PB._sid(sheet); folder = PB._wd(fid, wd); key = PB.order_key(sheet); rec, _save = PB._tally(paper, tally)
    no = lambda fault: {"ready": False, "fault": fault, "sheet_file": None, "fields": [], "points": None, "same": None, "used": [], "inr": 0.0, "layout": "act", "ground_line": None}
    half = buy is None and S("PICTURE_HALF_PRICE_ON", bool); 
    fault, best = "", None; known = half and SL.pic_known(f"{ep}|sheet|{sid}|1"); had = rec is not None and f"{sid}|{key}" in (rec.get("painted_twice") or {})
    twice = second or known or had
    for attempt in ((1,) if twice else (0, 1)):
        trial = {**sheet, "order_key": key, **({"text": PB._again(sheet, fault)} if attempt and fault else {})}; have = had and not known or second      # the mend was painted already: what is kept is read, never ordered a third time
        try: path = PB.buy_sheet(fid, trial, wd, buy=buy, pays=pays, force=bool(attempt) and not have, paper=paper, skip_pays=skip_pays and not (attempt and not twice), before_full=before_full, kept=kept, tally=tally, again_for="too few good drawings")
        except (SL.PictureLater, SL.Unsettled): raise
        if not path: return no(f"the action page {sid} was not bought") if best is None else no(fault)
        try: page = page_of(path, os.path.join(folder, "fields", PB.field_name(ep, sid, sid))); cut, wrong = drawings(page, sheet["action"])
        except Exception as e: log(f"the action page {sid} could not be read ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); cut, wrong = [], ["it could not be read"]; page = path
        good = sum(c is not None for c in cut); fault = "; ".join(f"drawing {k}: {w}" for k, w in enumerate(wrong, 1) if w)[:300]
        log(f"action page {sid} ({sheet['action']}): {good} of {max(len(wrong), 1)} drawings are good" + (f"; {fault[:160]}" if fault else ""), "INFO" if good >= GOOD_LEAST else "WARN", ep)
        if good >= GOOD_LEAST:
            try:
                from whatifs import skins as SK
                SK._keep(os.path.basename(page), page)
            except Exception as e: log(f"the action page {sid} was not kept in the store ({scrub(e)[:80]})", "WARN", ep)
            return {"ready": True, "fault": "", "sheet_file": path, "fields": [{"name": sid, "file": page, "ok": True, "faults": []}], "points": None, "same": None, "used": [os.path.basename(page)], "inr": 0.0, "layout": "act", "ground_line": None, "order": key, "kept": PB.kept_name(ep, sid, key)}
        best = good
        if not attempt and defer_retry is not None: defer_retry.append((sheet, {**sheet, "text": PB._again(sheet, fault), "order_key": key}, 1, fault)); return None      # the mend goes at half price too, with the others
    return no(f"only {best} of its drawings are good after one mend")


# ------------------------------------------------------------------ a played scene, as it is handed to the machines
def job(shot, x, wd, fields=None, fetch=None):
    """What a view of a played scene carries for the drawing: {"first": the empty place, "act": the acts on the clip's own clock}; None = this view plays nobody, or a file of it is not here."""
    f = (shot or {}).get("flow") or {}
    if not f.get("stage"): return None
    from whatifs import skins as SK
    t0 = float(shot.get("t0") or 0) + float((x.get("trim") or {}).get("skip") or 0); secs = float(x.get("secs") or shot.get("secs") or 0)
    place = str(((fields or {}).get(shot["layers"][0]["place"]) or {}).get("pic") or ""); need = [place, *(a["page"] for a in f["stage"])]
    for rel in need:
        path = os.path.join(wd, rel)
        if rel and not os.path.isfile(path):
            try: os.makedirs(os.path.dirname(path), exist_ok=True); (fetch or SK._fetch)(os.path.basename(rel), path)
            except Exception: pass
        if not rel or not os.path.isfile(path): log("a played scene lacks a painting on this machine: it is not played", "WARN"); return None
    acts = [{**{k: a[k] for k in ("who", "does", "looks", "at", "size")}, "page": os.path.join(wd, a["page"]), "t0": round(a["t0"] - t0, 2), "t1": round(a["t1"] - t0, 2)} for a in f["stage"] if a["t0"] - t0 < secs - .3]
    return {"first": os.path.join(wd, place), "act": acts or [{**{k: a[k] for k in ("who", "does", "looks", "at", "size")}, "page": os.path.join(wd, a["page"]), "t0": 0.0, "t1": secs} for a in f["stage"][-1:]]}


def sign(acts):
    """The acts of a job as they go into its mark: a page painted anew is drawn anew."""
    out = []
    for a in acts:
        with open(a["page"], "rb") as f: out.append([{k: v for k, v in a.items() if k != "page"}, hashlib.sha256(f.read()).hexdigest()[:12]])
    return out


# ------------------------------------------------------------------ the playing
def _track(action, e, good, t0, t1, n, fps, until=None):
    """Of one act: (its first frame, [(drawing, body heights moved since it began)] to its end, the frame of its hit or None). A run or walk goes round ROUNDS times and ends where the person's next act begins; every other action ends in its last drawing, which stands."""
    hold, hit = times(action, e); loop = bool(e.get("loop")); travel = [float(v or 0) for v in (e.get("travel") or [0] * len(hold))]; use = lambda k: min((q for q in range(len(hold)) if good[q]), key=lambda q: (abs(q - k), q))
    speed = 1.0 if loop or hit is not None else min(1.4, max(.85, (t1 - t0) * 30 / max(1, sum(hold)))); out, far, at, knock = [], 0.0, 0.0, None
    for r in range(ROUNDS if loop else 1):
        for k, h in enumerate(hold):
            if r or k: far += travel[k]
            if k == hit: knock = len(out)
            at += h * speed * fps / 30; out += [(use(k), far)] * (round(at) - len(out))
    a = max(0, round((until * fps) - len(out)) if loop and until is not None else round(t0 * fps))
    if loop and until is not None and round(until * fps) < len(out): out = out[len(out) - max(1, round(until * fps)):]      # the next act comes early: the run is seen from its middle on
    return a, out, None if knock is None or a + knock >= n else a + knock


def _light(place, x, tall=False):
    """How the light of the place falls on a white drawing: what each colour is multiplied with, from the painting around where the person stands."""
    import numpy as np
    h, w = place.shape[:2]; a, b = max(0, int(x - .25 * w)), min(w, int(x + .25 * w)); m = place[int(.3 * h):int(.95 * h), a:max(b, a + 1)].reshape(-1, 3).mean(0) / 255.0; lum = max(.04, float(m.mean()))
    return np.clip((.66 + .5 * lum) * (m / lum) ** .3, .5, 1.06).astype("float32")


def stage(plan, folder, w, h, fps):
    """Everything about a played scene that is known before its first frame: (the place scaled over the frame, the actors with their drawings and where they are in every frame, the camera in every frame, marks for the sound)."""
    import cv2, numpy as np
    lib = library(); n = max(2, math.ceil(float(plan["secs"]) * fps)); pic = cv2.imread(os.path.join(folder, plan["pic"])); tall = h > w; k = max(w / pic.shape[1], h / pic.shape[0]); place = cv2.resize(pic, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); W0 = place.shape[1]
    acts = sorted(plan["act"], key=lambda a: a["t0"]); names = list(dict.fromkeys(a["who"] for a in acts)); close = any(lib[a["does"]].get("crop") == "half" for a in acts); actors, marks, knocks, plain = [], [], [], plan.get("plainly")
    z0 = 1.34 if close and not tall else 1.12
    for i, who in enumerate(names):
        mine = [a for a in acts if a["who"] == who]; side = mine[0].get("at") or ("middle" if len(names) == 1 else "left" if i == 0 else "right"); spot = W0 / 2 + (AT[side] - .5) * w * (.7 if tall else 1.0) / z0; rows = []
        main = next((a for a in mine if not lib[a["does"]].get("loop")), mine[0]); size = SIZES[main["size"]] * (TALL if tall else 1.0)
        for j, a in enumerate(mine):
            e = lib[a["does"]]; cut, _wrong = drawings(os.path.join(folder, a["page"]), a["does"]); good = [c is not None for c in cut]
            if not any(good): raise ValueError("an action page has no drawing")
            cell = next(c for c in cut if c is not None).shape[0]; half = e.get("crop") == "half"; to = -1 if a["looks"] == "left" else 1; light = _light(place, spot); cut = [None if c is None else _lit(c, light, to < 0) for c in cut]
            begin, track, hit = (0, [(next(q for q in range(len(good)) if good[q]), 0.0)], None) if plain else _track(a["does"], e, good, a["t0"], a["t1"], n, fps, mine[j + 1]["t0"] if j + 1 < len(mine) else None)
            body = size * h / z0; px = HALF[tall] * h / (GUIDE_LINE * cell) * (1 if half else 0) or size * h / (float(e.get("tall") or BODY * 512) * cell / 512)      # a half figure fills the height up to its head, a whole one by its standing height
            at_us = a["does"].endswith("_at_us") and e.get("loop"); grow = [1.0] * len(track) if not at_us else [.55 + .6 * (q / max(1, len(track) - 1)) ** 1.6 for q in range(len(track))]      # whoever runs at us grows
            rows.append({"from": begin, "track": track, "cut": cut, "scale": px, "half": half, "way": to * body * track[-1][1], "body": to * body, "grow": grow, "top": [None if c is None else _top(c) for c in cut], "does": a["does"]})
            if hit is not None and a["does"] in JOLT: knocks.append(hit); marks += [{"t": round(hit / fps, 2), "kind": JOLT[a["does"]]}] if JOLT[a["does"]] else []
        stands = next((k for k, a in enumerate(mine) if not lib[a["does"]].get("loop")), None)      # where this one stands still is the place the director named; a run comes from outside to it, and a run alone leaves the picture
        if stands is None:
            stands = len(rows); last = rows[-1]; out_ = W0 / 2 + math.copysign(w / (2 * z0) + .42 * abs(last["body"]), last["way"] or 1) if last["does"].startswith(("run", "walk")) and not last["does"].endswith("_at_us") and not plain else spot
        else: out_ = spot
        x = out_ - sum(r["way"] for r in rows[:stands])
        for r in rows: r["x0"] = x; x += r["way"]
        seen = []
        for f in range(n):
            r = next((q for q in reversed(rows) if f >= q["from"]), rows[0]); k = min(max(f - r["from"], 0), len(r["track"]) - 1); c, far = r["track"][k]; seen.append((rows.index(r), c, r["x0"] + r["body"] * far, r["grow"][k]))
        actors.append({"rows": rows, "seen": seen, "spots": [spot if stands == len(rows) else q[2] if q[0] >= stands else out_ for q in seen]})      # the camera waits for a run where it ends
    u = np.linspace(0, 1, n); z = z0 * (1 + .04 * u * u * (3 - 2 * u))
    if knocks: q = np.clip((np.arange(n) - (knocks[0] - .45 * fps)) / (.4 * fps), 0, 1); z = z * (1 + .035 * q * q * (3 - 2 * q))      # the camera eases in while the body winds up
    who = [next((i for i in range(len(names)) if any(a["who"] == names[i] and a["t0"] <= f / fps <= a["t1"] for a in acts)), None) for f in range(n)]; now = next((q for q in who if q is not None), 0); cx = []
    for q in who: now = now if q is None else q; x = actors[now]["spots"][len(cx)]; cx.append(x if tall else W0 / 2 + .35 * (x - W0 / 2))
    cx = _smooth(cx, max(1, int((.2 if tall else .6) * fps))); edge = w / (2 * z); cx = np.minimum(W0 - edge, np.maximum(edge, cx)); dy = np.zeros(n)
    for hit in knocks:
        for q, v in enumerate((.011, -.007, .003)):
            if hit + q < n: dy[hit + q] += v * h
    return place, actors, cx, z, dy, marks


def _smooth(v, r):
    import numpy as np
    v = np.asarray(v, float); return np.convolve(np.concatenate([np.full(r, v[0]), v, np.full(r, v[-1])]), np.ones(2 * r + 1) / (2 * r + 1), "valid")


def _top(cut):
    """(the row where a drawing begins, the middle column of its uppermost part): its head, but for a raised hand."""
    import numpy as np
    m = cut[:, :, 3] > 90; rows = np.where(m.sum(1) > .035 * m.shape[1])[0]; t = int(rows[0]) if len(rows) else 0; xs = np.where(m[t:t + max(2, m.shape[0] // 12)].any(0))[0]; return t, float(xs.mean()) if len(xs) else m.shape[1] / 2


def _lit(cut, light, mirror):
    import cv2, numpy as np
    c = cv2.flip(cut, 1) if mirror else cut.copy(); c[:, :, :3] = np.clip(c[:, :, :3].astype("float32") * light, 0, 255).astype("uint8"); return c


def _lay(frame, cut, x, y, sx, sy, shade=False):
    """One drawing laid on the frame, its ground point at (x, y)."""
    import cv2, numpy as np
    H, W = frame.shape[:2]; c = cut.shape[0]; gx, gy = cut.shape[1] / 2, c * GUIDE_LINE
    if shade:      # its own shape, flat on the ground, and a soft dark place where it touches
        M = np.float32([[sx, -.45 * sx, x - sx * gx + .45 * sx * gy], [0, -.16 * sy, y + .16 * sy * gy]])
    else: M = np.float32([[sx, 0, x - sx * gx], [0, sy, y - sy * gy]])
    P = np.array([[0, 0, 1], [cut.shape[1], 0, 1], [0, c, 1], [cut.shape[1], c, 1]], float) @ M.T; a, b = max(0, int(P[:, 0].min()) - 24), min(W, int(P[:, 0].max()) + 24); t, d = max(0, int(P[:, 1].min()) - 24), min(H, int(P[:, 1].max()) + 24)
    if b <= a or d <= t: return
    M[:, 2] -= [a, t]; part = frame[t:d, a:b]
    if shade:
        m = cv2.GaussianBlur(cv2.warpAffine(cut[:, :, 3], M, (b - a, d - t), flags=cv2.INTER_LINEAR), (0, 0), 7).astype("float32") / 255 * .34; part[:] = (part * (1 - m[:, :, None])).astype("uint8"); return
    q = cv2.warpAffine(cut, M, (b - a, d - t), flags=cv2.INTER_CUBIC if sx > 1 else cv2.INTER_AREA); m = q[:, :, 3].astype("float32") / 255; part[:] = cv2.blendLinear(part, q[:, :, :3], 1 - m, m)


def frames(plan, folder, w, h, fps, out=None):
    """Every frame of a played scene, in order (out = the dict that gets its marks)."""
    import cv2, numpy as np
    place, actors, cx, z, dy, marks = stage(plan, folder, w, h, fps); H0 = place.shape[0]; z0 = z[0]
    if out is not None: out["marks"] = marks; out["faces"] = []
    for f in range(len(z)):
        s = z[f]; low = GROUND * H0 - (GROUND - .5) * h / s; cy = min(H0 - h / (2 * s), max(h / (2 * s), low)) + dy[f] / s; M = np.float32([[s, 0, w / 2 - s * cx[f]], [0, s, h / 2 - s * cy]])
        frame = cv2.warpAffine(place, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        for a in actors:
            i, c, x, g = a["seen"][f]; r = a["rows"][i]; k = r["scale"] * s / z0 * g; sx = (x - cx[f]) * s + w / 2; sy = h * 1.02 - dy[f] if r["half"] else (GROUND * H0 - cy) * s + h / 2; breath = 1 + .0035 * math.sin(2 * math.pi * f / fps / 3.4)
            if not r["half"]: _lay(frame, r["cut"][c], sx, sy, k, k, True)
            _lay(frame, r["cut"][c], sx, sy, k, k * breath)
            if out is not None and w > h and not f % max(1, round(fps / 4)):      # where the head stands, so that no letter of ours lies on it
                top, mid = r["top"][c]; r_ = .075 * BODY * 512 * k * (2.1 if r["half"] else 1.0) * r["cut"][c].shape[0] / 512; hx = sx + (mid - r["cut"][c].shape[1] / 2) * k; hy = sy + (top - r["cut"][c].shape[0] * GUIDE_LINE) * k + r_; box = [round(v, 3) for v in ((hx - r_) / w, (hy - r_) / h, (hx + r_) / w, (hy + r_) / h)]
                if box[2] > 0 and box[0] < 1:
                    if not out["faces"] or out["faces"][-1][0] != round(f / fps, 2): out["faces"].append([round(f / fps, 2), []])
                    out["faces"][-1][1].append(box)
        yield frame


def draw(plan, folder, out, w, h, fps):
    """A played scene as a film file: wholemove.draw's place for a plan with "act". -> {"marks": ...}."""
    from whatifs import truecolour as TC
    rep = {}; q = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", *TC.TAGS, out], stdin=subprocess.PIPE)
    try:
        for frame in frames(plan, folder, w, h, fps, rep): q.stdin.write(frame.tobytes())
    finally: q.stdin.close(); code = q.wait()
    if code: raise RuntimeError("the played scene could not be written")
    return {"marks": rep.get("marks") or [], "faces": rep.get("faces") or []}
