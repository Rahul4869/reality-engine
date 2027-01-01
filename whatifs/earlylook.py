"""THE EARLY LOOK (cell EARLY_LOOK_ON): before any movement of a flowing film its one viewer sees the whole story, the weak scenes are painted once more and the better painting stays. See docs/CURRENT/SYSTEM.md."""
# JOB K17 (the owner: quality is in the making, not sorted out at the end). The scenes are painted and the voice is recorded; no movement is bought or made yet, so a weak scene costs one painting here
# and a whole film later. One question over numbered contact sheets, at most WEAK_MOST scenes, one repainting each, one comparison. It holds nothing: whatever fails is one log line and the film goes on.
# Asked once a film: every paid call says so on the paper first (comicfilm._sent), so a killed job pays nothing twice.
# 1 Jan 2027: what is wrong in FACT stands at the head of his list, for here it can still be painted: somebody in it who is not its scene's (lookfirst's one look, asked here and kept, so the movement pays it no second
# time; the sheets of the people lie beside it), a scene that borrows its neighbour's painting, a nose. A second painting that is paid and lies idle is compared too, and the places our own cleaning changed are shown beside their source.
from __future__ import annotations
import base64, copy, hashlib, json, os, re, textwrap

from whatifs.core import S, log, scrub

WEAK_MOST = 6
AGAIN_MOST = 12     # with those that are wrong in fact: the two sheets his six take, and one more
ROWS = 6            # pairs a picture of the comparison: more, and each is seen too small
WAITS_MOST = 2      # so often one film waits for its early look; at the next wait it goes on without it
TILE, BAR, ACROSS, DOWN = (384, 216), 36, 5, 6      # thirty scenes a sheet
PAIR = (640, 360)
SYSTEM = "You are the one viewer of a story film that is not moving yet. You see its scenes as paintings, in their order. Answer with JSON only."
ASK = ("The numbered pictures are one film's scenes in order, each with its second; SCENES has the words heard over each. "
       "First, picture 1 alone: what do you ask yourself? If nothing, it is weak. "
       "Name at most six weak scenes, the worst first: not understood at once; it does not show what the words say, or smaller than told; a god, king, monster or wonder does not look like what its name promises; "
       "the same person or place looks like another one; the face that matters is too small to read on a phone; too dark to read on a phone; light or weather jumps untold; you would leave here. Say in one plain sentence what each should show. "
       'Answer: {"asks": "<at picture 1, or empty>", "weak": [{"n": <scene>, "why": "<a few words>", "shows": "<what it should show>"}], "strongest": <scene>}')
FIRST_SHOWS = "the impossible thing itself, in the very second it happens to somebody, so that anybody asks how this can be"      # what the first picture is painted anew for when it made the viewer ask nothing and he did not say what it should show
COMPARE_SYSTEM = "You compare two paintings of one scene of a story film, painted twice. Answer with JSON only."
COMPARE = ("Each row is one scene: picture A on the left, picture B on the right. Under SCENES are the words heard over it and what the picture should show. For each row say which picture "
           'tells those words better at one glance. Answer ONLY with this JSON: {"rows": [{"n": <scene>, "better": "A"}]}')


def on():
    try: return bool(S("EARLY_LOOK_ON", bool))
    except Exception: return False


AGAIN_THINK = 2000      # the room for thought of the second comparison, a quarter of the first's: a few pairs he has seen, and half the money held for it


def inr(system, prompt, pictures, think=None):
    """The most one question with so many pictures can cost: its one road, the whole room out."""
    from whatifs import filmjudge as FJ, models as M
    role = M.VISION_ROLES[0]; pin, pout = M._gem_prices(role, M.model(role))[:2]
    tin = M._gem_in_most(system, prompt, images=[("image/jpeg", "")] * pictures)
    return (tin * float(pin) + (4000 + (think or FJ.THINK_TOK)) * float(pout)) / 1e6 * S("USD_INR", float)


def _ask(p, system, prompt, images, think=None):
    from whatifs import direction as DIR, filmjudge as FJ, models as M
    return M.ask_vision(DIR.head(system), prompt, images, p["id"], roles=M.VISION_ROLES[:1], think=think or FJ.THINK_TOK)


def _pic(wd, painted, field, size):
    import cv2, numpy as np
    pic = str((painted["fields"].get(field) or {}).get("pic") or "")
    im = cv2.imread(os.path.join(wd, pic)) if pic else None
    return cv2.resize(im, size) if im is not None else np.zeros((size[1], size[0], 3), np.uint8)


def _jpeg(im):
    import cv2
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok: raise RuntimeError("a contact sheet could not be written")
    return ("image/jpeg", base64.b64encode(buf.tobytes()).decode())


def sheets(wd, painted):
    """The numbered contact sheets of the scenes, in their order, each with its second."""
    import cv2, numpy as np
    shots = [s for s in painted["shots"] if isinstance(s, dict) and s.get("flow")]; out = []; w, h = TILE; most = ACROSS * DOWN
    for a in range(0, len(shots), most):
        part = shots[a:a + most]; sheet = np.full((-(-len(part) // ACROSS) * (h + BAR), ACROSS * w, 3), 255, np.uint8)
        for k, s in enumerate(part):
            y, x = (k // ACROSS) * (h + BAR), (k % ACROSS) * w
            sheet[y:y + h, x:x + w] = _pic(wd, painted, s["layers"][0]["place"], TILE)
            cv2.putText(sheet, f"{s['n']}   at {float(s['t0']):.0f} s", (x + 8, y + h + 27), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
            cv2.rectangle(sheet, (x, y), (x + w - 1, y + h + BAR - 1), (255, 255, 255), 2)
        out.append(_jpeg(sheet))
    return out


def _words(script, v, shot):
    from whatifs import flowplan as FP, paintfilm as PF
    return " ".join(w for w, _t in FP.said(shot, PF.paper_shots(script, v), PF._clock_of(v)))


def _n(x):
    try: return int(str(x).strip())
    except (TypeError, ValueError): return None


def read(a, scenes):
    """([{"n", "why", "shows"}], strongest or None) of the viewer's answer; None = it cannot be read."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict) or not isinstance(a.get("weak"), list): return None
    weak, seen = [], set()
    for x in a["weak"]:
        n = _n(x.get("n")) if isinstance(x, dict) else None
        if n not in scenes or n in seen: continue
        seen.add(n); weak.append({"n": n, "why": scrub(str(x.get("why") or ""))[:80], "shows": " ".join(scrub(str(x.get("shows") or "")).split())[:220]})
    if "asks" in a and scenes and min(scenes) not in seen and str(a["asks"] or "").strip().lower().strip(" .") in ("", "nothing", "none", "empty", "no"): weak.insert(0, {"n": min(scenes), "why": "alone it makes nobody ask anything", "shows": FIRST_SHOWS})
    strong = _n(a.get("strongest"))
    return weak[:WEAK_MOST], strong if strong in scenes else None


def _repaint(p, script, v, wd, painted, e, by, pre="early_"):
    """The weak scenes on sheets of their own, by the painter's own road: {scene: its new field}. As many sheets as the film's money still holds, the worst scenes first."""
    from whatifs import comicfilm as CF, flowplan as FP, packaging as PKG, paintbuy as PB, paintfilm as PF, sellers as SL, setfilm as SF, storyrun as STR, tellkind as TK
    told = {s["n"]: s for s in painted["flow"]["scenes"]}; scenes = []
    for x in e["weak"]:
        s = told.get(x["n"])
        if s and x.get("fact") == "people" and s.get("who"): s = {**s, "first": f"{s['first']} Seen large and clear in it: {', '.join(s['who'])}."}      # who was missing or a stranger there
        if s and x["n"] in by: scenes.append({**s, "first": f"MOST OF ALL IT SHOWS: {x['shows']} {s['first']}" if x["shows"] and not PKG.ad_risk(x["shows"]) else s["first"]})
    new = FP.scene_sheets(scenes, painted["flow"]["people"], pre=pre, power=painted["flow"].get("power_look"))
    for sh in new if painted.get("hands") else (): sh["hand"] = "fine"      # two painters made this film: the finer one paints anew what an eye found weak
    FP.of_kind(new, script.get("paper"))      # the kind's light and, of a love film, the grown-up check: as the first paintings had them
    have = lambda x: next((f for f in (FP.field(x["n"], pre), FP.field(x["n"], pre) + "_b") if (painted["fields"].get(f) or {}).get("pic")), None)
    todo = [sh for sh in new if not any(x.get("id") == sh["id"] for x in painted["sheets"])]
    one = PB.sheet_inr(new[0] if new else None) + STR.page_look_inr(new[0] if new else None); compare = inr(TK.eyes(COMPARE_SYSTEM, "", script.get("paper")), COMPARE, 2)
    while todo and not CF._fits(p, len(todo) * one + compare, "pictures"): todo.pop()      # before the money laid aside for the viewer's mend: this one is made before any movement
    if not todo and not any(have(x) for x in e["weak"]): log(f"comic film {p['id']}: the early look: no room to paint its weak scenes again: the film goes on", "INFO", p["id"])
    if todo: CF._pays(p, "the early look's paintings", len(todo) * one + compare, "pictures")
    for sh in todo:
        sid = sh["id"]; dest = os.path.join(wd, PB.sheet_name(p["id"], sid))
        if sid in (p.get("painted_lost") or ()) and not os.path.isfile(dest): continue      # paid by a job that was killed and not kept: not bought again
        shown = FP.refs(p["id"], wd, sh, painted["sheets"]); trial = dict(sh, text=FP.order(sh, [c for c, _f in shown]), refs=[("", f) for _c, f in shown])
        CF._sent(p, f"paint-{sid}")
        rec = PB.sheet_ready(p["id"], trial, wd, buy=lambda kind, text, ep, path, refs=(): SL.buy(kind, text, ep, path, refs=refs), pays=lambda need: CF._fits(p, need, "pictures"), paper=p)
        if rec.get("ready"):
            sh["ready"] = True; points = rec.get("points") or []
            for j, f in enumerate(rec.get("fields") or ()):
                if not isinstance(f, dict) or not f.get("ok"): continue
                painted["fields"][str(f["name"])] = {"pic": os.path.relpath(str(f["file"]), wd).replace(os.sep, "/"), "points": points[j] if isinstance(points, list) and j < len(points) and isinstance(points[j], dict) else {},
                                                     "ground": sh.get("ground") or "green", "moment": True, **({"unseen": True} if rec.get("unlooked") else {})}
            for f in sh.get("fields") or ():
                if f.get("face") and f.get("name") in painted["fields"]: painted["fields"][f["name"]].update({k: f[k] for k in ("face", "face2", "eyes") if f.get(k)})
            painted["sheets"].append(sh)
            SF._store(p, f"paint-{sid}", wd, [os.path.relpath(str(f["file"]), wd) for f in rec["fields"] if f.get("file")], {"sheet": sid})
        else: log(f"comic film {p['id']}: the early look: a new painting is not usable ({scrub(str(rec.get('fault')))[:100]}): the first stays", "WARN", p["id"])
        PF._dump(p, script, wd); CF._back_in(p)      # each sheet kept at once: a killed job neither buys nor looks at it again
    return {x["n"]: have(x) for x in e["weak"] if x["n"] in by and have(x)}


def _places(wd, painted, names):
    """([(field, where)], their pictures): the places of these paintings that our own enlarging and cleaning changed most, beside their source; of every painting its worst one first."""
    from whatifs import beside as BS, skins as SK
    said = {str(f.get("name")): f["changed"] for sh in painted["sheets"] if isinstance(sh, dict) for f in sh.get("fields") or [] if isinstance(f, dict) and f.get("changed")}
    todo = sorted(((k, -float(at[2]), name, at) for name in names for k, at in enumerate(said.get(name) or [])), key=lambda q: q[:3]); out, pics = [], []
    for _k, _much, name, at in todo:
        if len(out) >= BS.MOST: break
        path = os.path.join(wd, str((painted["fields"].get(name) or {}).get("pic") or "")); src = BS.source_name(path)
        try:
            if not os.path.isfile(src): SK._fetch(os.path.basename(src), src)
            im = BS.piece(path, src, at, len(out) + 1) if os.path.isfile(src) and os.path.isfile(path) else None
            if im is not None: pics.append(BS.picture(im)); out.append((name, at))
        except Exception as e: log(f"a changed place of {name} could not be shown ({scrub(e)[:80]})", "WARN")
    return out, pics


def _lay_back(p, wd, painted, places, a):
    """A no to a changed place lays the source back there, for good; an answer that says nothing of them leaves them, and the film's record says that nobody has judged them."""
    from whatifs import beside as BS, skins as SK
    if not places: return
    no = BS.said_no(a, len(places)); rec = painted.setdefault("early", {"weak": [], "strongest": None, "taken": []})
    if no is None: rec["unjudged_places"] = int(rec.get("unjudged_places") or 0) + len(places); log(f"comic film {p['id']}: {len(places)} places that our cleaning changed are UNJUDGED", "WARN", p["id"]); return
    for k in sorted(no):
        name, at = places[k - 1]; path = os.path.join(wd, str(painted["fields"][name]["pic"]))
        try:
            if not BS.back(path, BS.source_name(path), at): continue
            SK._keep(os.path.basename(path), path); rec.setdefault("laid_back", []).append(name); log(f"comic film {p['id']}: the painting {name} is the painter's again where our cleaning had spoiled it", "WARN", p["id"])
        except Exception as e: log(f"comic film {p['id']}: the source of {name} could not be laid back ({scrub(e)[:100]})", "WARN", p["id"])


def _spares(painted, new):
    """{scene: its second painting}: paid with a sheet that had a field left over, and shown nowhere as long as the first one exists."""
    from whatifs import flowplan as FP
    return {s["n"]: FP.field(s["n"]) + "_b" for s in painted["shots"] if isinstance(s, dict) and s.get("flow") and s["n"] not in new and s["layers"][0]["place"] == FP.field(s["n"]) and (painted["fields"].get(FP.field(s["n"]) + "_b") or {}).get("pic")}


def _better(p, script, v, wd, painted, e, by, new):
    """The scenes whose new painting is taken. 2 Jan 2027: a viewer may love the left picture and not its painting, so the scenes whose FIRST painting won are shown once more with the sides changed, and it stays only when it wins
    there too: it was called weak before. Never a third question. No readable first answer = the first paintings stay; no second one = the first answer stands."""
    from whatifs import comicfilm as CF
    if "took" not in e:
        said = _side(p, script, v, wd, painted, e, by, new)
        if said is None: return []
        e["took"] = [n for n in new if said.get(n) == "B"]; CF._keep(p)      # kept before the second question: a job killed in it loses nothing
    took = [n for n in e["took"] if n in new]; old = {n: f for n, f in new.items() if n not in took}
    if not old or e.get("compared2"): return took
    try: said = _side(p, script, v, wd, painted, e, by, old, changed=True)
    except (CF.Waits, CF.Held) as x: log(f"comic film {p['id']}: the early look: its paintings are not compared the other way round ({scrub(x)[:100]})", "INFO", p["id"]); said = None; e["compared2"] = True
    return took + [n for n in old if said and said.get(n) == "A"]


def _side(p, script, v, wd, painted, e, by, new, changed=False):
    """One question over the two paintings of each scene, the first on the left (A) and the new one on the right (B), changed = the other way round: {scene: A or B}. None = not asked or not read."""
    import cv2, numpy as np
    from whatifs import beside as BS, comicfilm as CF, models as M, tellkind as TK
    rows, told = [], []; w, h = PAIR; shows = {x["n"]: x["shows"] for x in e["weak"]}
    for n in [*(n for n in shows if n in new), *(n for n in new if n not in shows)]:
        shot = painted["shots"][by[n]]; row = np.full((h + BAR, 2 * w + 20, 3), 255, np.uint8)
        left, right = (shot["layers"][0]["place"], new[n])[::-1 if changed else 1]; row[:h, :w] = _pic(wd, painted, left, PAIR); row[:h, w + 20:] = _pic(wd, painted, right, PAIR)
        cv2.putText(row, f"{n}:  A (left)  |  B (right)", (8, h + 27), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
        rows.append(row); told.append(f"scene {n}: words: {_words(script, v, shot)}" + (f" | it should show: {shows[n]}" if shows.get(n) else ""))
    places, pics = ([], []) if changed else _places(wd, painted, [f for f in new.values() if f.startswith("early_")])      # the changed places are judged once
    prompt = COMPARE + "\nSCENES\n" + "\n".join(told) + (BS.ASK.format(k=len(places)) if places else ""); images = [_jpeg(np.vstack(rows[a:a + ROWS])) for a in range(0, len(rows), ROWS)] + pics
    system = TK.eyes(COMPARE_SYSTEM, prompt, script.get("paper"))
    think = AGAIN_THINK if changed else None; need = inr(system, prompt, len(images), think)
    if not CF._fits(p, need, "pictures"): log(f"comic film {p['id']}: the early look: no room to compare{' the other way round' if changed else ': the first paintings stay'}", "INFO", p["id"]); return None
    CF._pays(p, "the early look's comparison", need, "pictures")
    mark = "compared2" if changed else "compared"; e[mark] = True; CF._sent(p, "eye-early3" if changed else "eye-early2")      # marked only when it goes out: a wait at the money door leaves it for the next visit
    try: a = _ask(p, system, prompt, images, think)
    except M.BatchLater: e.pop(mark); CF._back_in(p); raise
    CF._back_in(p); _lay_back(p, wd, painted, places, a)
    got = a.get("rows") if isinstance(a, dict) else None
    if not isinstance(got, list): log(f"comic film {p['id']}: the early look: the comparison cannot be read: {'the first answer stands' if changed else 'the first paintings stay'}", "WARN", p["id"]); return None
    return {_n(x.get("n")): str(x.get("better") or "").strip().upper() for x in reversed(got) if isinstance(x, dict) and _n(x.get("n")) in new}


def _lay(p, script, v, wd, painted, e, by, new, take):
    """The better painting becomes the scene's, planned again; a plan that cannot be made leaves the first."""
    from whatifs import paintfilm as PF
    paper = PF.paper_shots(script, v); sheets_ = [s for s in painted["sheets"] if isinstance(s, dict) and s.get("ready")]; files = PF._files(painted["fields"], painted["sheets"], wd); times = PF.shot_times(script, v)
    shows = {x["n"]: x["shows"] for x in e["weak"]}
    for n in take:
        k = by[n]; shot = copy.deepcopy(painted["shots"][k]); shot["layers"] = [{"place": new[n]}]; shot["flow"].pop("lent", None); shot["flow"].pop("closer", None)      # its own painting: whole, and no neighbour's
        if shows.get(n): shot["flow"]["first"] = f"MOST OF ALL IT SHOWS: {shows[n]} {shot['flow']['first']}"
        plan = PF._plan_for(PF._row_for_shot(script, paper, k), shot, files, sheets_, float(times[k][1] - times[k][0]), PF._fps(script))
        if plan is None or shot.get("safe"): continue
        painted["shots"][k], painted["plans"][k] = shot, plan
        for s in painted["flow"]["scenes"]:
            if s["n"] == n: s["first"] = shot["flow"]["first"]
    if take: PF._eye_film(script, v, files, sheets_)


SHEETS = ("\nThe last {k} picture(s) are no scenes: they are the film's SHEETS OF ITS PEOPLE. \"who\" is a name only where head, hair, beard, build and clothes are that one's there (clothes may differ where SCENES says what is worn by now); "
          "whoever stands for one of them but looks like another is \"stranger\", and the one who should be there is \"missing\".")


def _people(p, script, wd, painted):
    """({scene: why its painting is not its scene's}, how many paintings nobody could judge), by the one look the movement needs anyway: asked for the very same pictures and words, so that it finds the answers kept."""
    from whatifs import comicfilm as CF, flowplan as FP, lookfirst as LF, paintalive as PA, paintbuy as PB, setfilm as SF, tellkind as TK
    if not LF.on(): return {}, 0
    rows, had = [], set(); os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
    for i, _j, x in PA.views(PA.bared(painted["plans"])):
        shot = painted["shots"][i] if i < len(painted["shots"]) else None
        if not FP.flows(x) or not isinstance(shot, dict) or not shot.get("flow"): continue
        key = "v" + hashlib.sha256(str(PA.name_of(x)).encode()).hexdigest()[:10]; pic = os.path.join(wd, f"fields/alive_{key}.png")      # as paintalive.order names and makes it
        if key in had or not os.path.isfile(os.path.join(wd, str((painted["fields"].get(shot["layers"][0]["place"]) or {}).get("pic") or "?"))): continue
        try: PA.picture(x, wd, pic)
        except Exception as e: log(f"comic film {p['id']}: scene {shot.get('n')} could not be made one picture ({type(e).__name__})", "WARN", p["id"]); continue
        had.add(key); rows.append({"key": key, "pic": pic, "shot": shot, "skip": float((x.get("trim") or {}).get("skip") or 0), "secs": float(x.get("secs") or 0)})
    if not rows: return {}, 0
    folk = list({x["name"]: x for x in [*(painted["flow"].get("people") or []), *(x for r in rows for x in r["shot"]["flow"].get("who") or [])]}.values()); cast = []
    try: cast = PB._images([PB._small(f, wd, PB.SHEET_REF_PX) for _c, f in FP.refs(p["id"], wd, {"beings": [x["name"] for x in folk]}, painted["sheets"])])
    except Exception as e: log(f"comic film {p['id']}: the sheets of its people were not laid beside its scenes ({scrub(e)[:80]})", "WARN", p["id"])
    ask = (lambda system, prompt, pics, ep: PA._ask_one(system, prompt + SHEETS.format(k=len(cast)), [*pics, *cast], ep)) if cast else None; kind = TK.of(script.get("paper"))
    seen = LF.look(p, rows, folk, wd, lambda need: CF._fits(p, 1.05 * need, "pictures"), ask, TK.MOVES[kind][1] if kind in TK.MOVES else "with full weight")
    bad = {r["shot"]["n"]: w for r in rows if r["key"] in seen and (w := LF.wrong(seen[r["key"]], r["shot"]))}
    if seen:
        try: SF._store(p, "looked", wd, [LF.FILE]); p["early_looked"] = True
        except Exception as e: log(f"comic film {p['id']}: what was seen in its paintings was not kept ({scrub(e)[:80]}): the movement looks again", "WARN", p["id"])
    if len(seen) >= LF.DOUBT_LEAST and len(bad) > LF.DOUBT * len(seen): log(f"comic film {p['id']}: {len(bad)} of {len(seen)} paintings were called wrong: so many are not believed", "WARN", p["id"]); return {}, len(rows)
    return bad, len(rows) - len(seen)


def _facts(p, script, wd, painted, by):
    """What is wrong in fact, the worst first: other people than the scene's, no painting of its own, a nose. As the viewer's weak scenes are written, each with its "fact"."""
    try: bad, blind = _people(p, script, wd, painted)
    except Exception as e: log(f"comic film {p['id']}: who stands in its paintings was not looked at ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); bad, blind = {}, len(by)
    out = []      # K83: a head with a nose is a note, not a new painting
    for n, k in by.items():
        shot = painted["shots"][k]
        if n in bad: out.append((0, n, "people", scrub(bad[n])[:80]))
        elif shot["flow"].get("lent"): out.append((1, n, "lent", "it has no painting of its own"))
    return [{"n": n, "why": why, "shows": "", "fact": fact} for _r, n, fact, why in sorted(out)][:AGAIN_MOST], blind


def _viewer(p, script, v, wd, painted, e, by):
    """(weak, strongest) as the one viewer says it, or None: no room, no answer, or asked by a job that was killed."""
    from whatifs import beside as BS, comicfilm as CF, models as M, tellkind as TK
    if e.get("asked"): log(f"comic film {p['id']}: the early look was asked by a job that was killed: not asked again", "WARN", p["id"]); return None
    places, pics = _places(wd, painted, [painted["shots"][k]["layers"][0]["place"] for k in by.values()])
    prompt = ASK + "\nSCENES\n" + "\n".join(f"{n}. (at {float(painted['shots'][k]['t0']):.0f} s) {_words(script, v, painted['shots'][k])}" for n, k in by.items()) + (BS.ASK.format(k=len(places)) if places else "")
    pictures = sheets(wd, painted) + pics; system = TK.eyes(SYSTEM, prompt, script.get("paper")); need = inr(system, prompt, len(pictures))
    if not CF._fits(p, need, "pictures"): CF._left_out(p, "early look"); return None      # said in its one line; the money laid aside for the viewer's mend does not stand before it
    CF._pays(p, "the early look", need, "pictures")
    e["asked"] = True; CF._sent(p, "eye-early")
    try: a = _ask(p, system, prompt, pictures)
    except M.BatchLater: e.pop("asked"); CF._back_in(p); raise      # its order is out and unread: the next visit asks for it again
    CF._back_in(p); _lay_back(p, wd, painted, places, a); got = read(a, by)
    if got is None: log(f"comic film {p['id']}: the early look: no answer that can be read: the film goes on", "WARN", p["id"])
    return got


PETTY_WHY = re.compile(r"\b(?:too dark|too small|(?:light|weather) (?:or weather )?jumps?)\b", re.I)      # K83: said of a painting, no second one is bought for it


def _book(p, painted, by, weak):
    """K83: what the look refused of a painting goes to its painter's count, as a kind and in none of the story's words."""
    from whatifs import firsttry as FT
    for x in weak:
        if x.get("fact") in ("lent", "nose") or x.get("n") not in by: continue
        shot = painted["shots"][by[x["n"]]]; place = shot["layers"][0]["place"]
        sh = next((s for s in painted.get("sheets") or [] if any(isinstance(f, dict) and f.get("name") == place for f in s.get("fields") or ())), None)
        if sh: FT.sheet(p["id"], str(sh.get("id")), [x["why"]], names=[w.get("name") for w in shot["flow"].get("who") or []], kinded_only=True)


def _petty(p, wd, painted, by, weak):
    """The weak scenes that are worth a painting. Of the others a dark one is lifted by code; the rest are a note."""
    out = []
    for x in weak:
        if not PETTY_WHY.search(x["why"]): out.append(x); continue
        if "dark" in x["why"].lower() and x["n"] in by: _lift(p, wd, painted, painted["shots"][by[x["n"]]]["layers"][0]["place"])
        log(f"comic film {p['id']}: the early look on scene {x['n']}: {PETTY_WHY.search(x['why'])[0].lower()}: a note, nothing is painted again", "INFO", p["id"])      # job 120: the log is public: the kind, never the viewer's words
    return out


LIFTED = "lifted"      # K96 5: a word in the painting's own file (a PNG text) once it was made lighter; it goes with the file through the store


def _lift(p, wd, painted, name):
    """A dark painting made lighter on its own file, once however many scenes show it, and kept under its name (the newest of a name is the one fetched)."""
    from whatifs import skins as SK
    pic = os.path.join(wd, str((painted["fields"].get(name) or {}).get("pic") or "?"))
    try:
        from PIL import Image
        from PIL.PngImagePlugin import PngInfo
        with Image.open(pic) as im:
            if im.info.get(LIFTED): return
            out = im.point([round(255 * (i / 255.0) ** 0.75) for i in range(256)] * (len(im.getbands()) if im.mode in ("RGB", "L") else 3) + ([*range(256)] if im.mode == "RGBA" else [])) if im.mode in ("RGB", "RGBA", "L") else None
        if out is None: return
        mark = PngInfo(); mark.add_text(LIFTED, "1"); out.save(pic, pnginfo=mark); SK._keep(os.path.basename(pic), pic)
    except Exception as e: log(f"comic film {p['id']}: a dark painting was not lifted ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])


def _look(p, script, v, wd, painted):
    from whatifs import comicfilm as CF, paintfilm as PF
    e = p.setdefault("early", {}); by = {s["n"]: k for k, s in enumerate(painted["shots"]) if isinstance(s, dict) and s.get("flow")}
    PF.fetch_fields(script, wd, p)
    if "weak" not in e:
        if "facts" not in e: e["facts"], e["blind"] = _facts(p, script, wd, painted, by); CF._keep(p)
        facts = e["facts"]; got = _viewer(p, script, v, wd, painted, e, by)
        if got is None and not facts: return
        _book(p, painted, by, facts + (got[0] if got else []))
        his = {x["n"]: x for x in _petty(p, wd, painted, by, got[0] if got else [])}
        e["weak"] = ([{**f, "shows": (his.get(f["n"]) or {}).get("shows", "")} for f in facts] + [x for n, x in his.items() if n not in {f["n"] for f in facts}])[:AGAIN_MOST]; e["strongest"] = got[1] if got else None; CF._keep(p)
    people = {str(x["n"]): x["why"] for x in e["weak"] if x.get("fact") == "people"}
    painted["early"] = {**{k: x for k, x in (painted.get("early") or {}).items() if k in ("laid_back", "unjudged_places")}, "weak": [x["n"] for x in e["weak"]], "strongest": e["strongest"], "taken": [], **({"people": people} if people else {}), **({"unjudged_people": e["blind"]} if e.get("blind") else {})}
    PF._dump(p, script, wd); spare = _spares(painted, ())
    if not e["weak"] and not spare: return
    new = _repaint(p, script, v, wd, painted, e, by) if e["weak"] else {}
    sure = [x["n"] for x in e["weak"] if x.get("fact") in ("people", "lent") and x["n"] in new and not painted["fields"][new[x["n"]]].get("unseen")]      # the first is wrong in fact and the new one was held beside the people's sheets: nothing to weigh
    _lay(p, script, v, wd, painted, e, by, new, [n for n in sure if painted["shots"][by[n]]["layers"][0]["place"] != new[n]])
    PF._dump(p, script, wd); rest = {**{n: f for n, f in new.items() if n not in sure}, **_spares(painted, new)}
    take = _better(p, script, v, wd, painted, e, by, rest) if rest and ("took" in e or not e.get("compared")) else []
    _lay(p, script, v, wd, painted, e, by, rest, [n for n in take if painted["shots"][by[n]]["layers"][0]["place"] != rest[n]])      # laid by a job killed just after: not laid twice
    painted["early"]["taken"] = [n for n, f in {**rest, **{n: new[n] for n in sure}}.items() if n in [*take, *sure] and painted["shots"][by[n]]["layers"][0]["place"] == f]
    PF._dump(p, script, wd)
    log(f"comic film {p['id']}: the early look: {len(e['weak'])} weak scene(s), {len(people)} of them with other people than their scene, {len(painted['early']['taken'])} painted better, the strongest is scene {e['strongest']}", "INFO", p["id"])


def _looked_back(p, wd):
    """What was seen in the paintings comes down again on another machine, before the movement asks: it is not paid twice."""
    from whatifs import lookfirst as LF, setfilm as SF
    if not p.get("early_looked") or os.path.isfile(os.path.join(wd, LF.FILE)): return
    try: SF._back(p, wd, "looked")
    except Exception as e: log(f"comic film {p['id']}: what was seen in its paintings did not come down ({scrub(e)[:80]}): the movement looks again", "WARN", p["id"])


def step(p, script, v, wd):
    """Once a film, after its scenes are painted and its voice recorded, before any movement is bought or made. Changes script["painted"] in place. A dead sign-in, a waiting batch and an unsettled
    order go up; a wait goes up WAITS_MOST times for one film, then the film goes on without the look and its record says so. Whatever else fails is one log line."""
    painted = (script or {}).get("painted") if isinstance(script, dict) else None
    if p.get("early_done"): _looked_back(p, wd)
    if not on() or p.get("early_done") or not isinstance(painted, dict) or not isinstance(painted.get("flow"), dict) or not painted.get("shots") or not painted.get("plans"): return
    if isinstance(painted.get("alive"), dict) or p.get("alive_asked") or p.get("alive_days"): return      # its movement is asked already, today or on an earlier day (its clips lie at home): too late to paint
    from whatifs import comicfilm as CF, models as M, paintfilm as PF, sellers as SL
    from whatifs.core import GoogleSignInDead
    try: _look(p, script, v, wd, painted)
    except (GoogleSignInDead, M.BatchLater, SL.Unsettled): raise
    except CF.Waits as x:
        n = p["early_waits"] = int(p.get("early_waits") or 0) + 1; CF._keep(p)
        if n <= WAITS_MOST: raise
        painted.setdefault("early", {"weak": [], "strongest": None, "taken": []})["gave_up"] = f"it had to wait {n} times: the film went on without the early look"
        log(f"comic film {p['id']}: the early look had to wait {n} times ({scrub(x)[:140]}): the film goes on without it", "WARN", p["id"])
        try: PF._dump(p, script, wd)
        except Exception as y: log(f"comic film {p['id']}: that was not written down yet ({scrub(y)[:100]})", "WARN", p["id"])
    except Exception as x: log(f"comic film {p['id']}: the early look was not finished ({scrub(x)[:140]}): the film goes on", "WARN", p["id"])
    if str(p.get("out") or "").startswith(("eye-early", "paint-early_")): p.pop("out", None)
    p["early_done"] = True; CF._keep(p)
