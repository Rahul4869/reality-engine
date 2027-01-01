"""A FILM OR A SHORT WHOSE PAINTINGS OUR OWN MOVEMENT ALONE MOVES (movers.whole: MOVERS = own, OWN_MOVE_ON): the three places where paintalive asked a film machine ask this file instead. See docs/CURRENT/SYSTEM.md."""
# Nothing here costs more than two cheap looks: one at the paintings (lookfirst.places) and one at the finished film in small pictures (ownmove.glance). Nothing is ordered, refused, asked again or held.
import hashlib, json, os, shutil

from whatifs.core import log, scrub


def _said(script, v, t0, secs):
    """The words spoken over this stretch of the film, on its own clock: [{"w", "t", "e", "who"}]; who = "" for the narrator, whose words move nobody's mouth."""
    out = []
    for u in (v or {}).get("units") or []:
        who = str(u.get("who") or "").strip(); who = "" if who.upper() == "NARRATOR" else who
        out += [{"w": str(w["w"]), "t": round(float(w["s"]) - t0, 2), "e": round(float(w["e"]) - t0, 2), "who": who} for w in u.get("words") or [] if isinstance(w, dict) and t0 - .05 <= float(w.get("s") or 0) < t0 + secs]
    return out


def scene_of(script, v, i, x):
    """What is told in this view, for the reader and for the code that plans its shots."""
    from whatifs import flowplan as FP
    shots = (script.get("painted") or {}).get("shots") or []; shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}; f = shot.get("flow") or {}; secs = float(x.get("secs") or 0); skip = float((x.get("trim") or {}).get("skip") or 0); t0 = float(shot.get("t0") or 0) + skip
    said = _said(script, v, t0, secs)
    if not said:      # no clock of the voice is at hand: the lines without their seconds
        L = script.get("lines") or []; text = " ".join(str(L[n - 1].get("say") or "") for n in shot.get("lines") or [] if isinstance(n, int) and 0 < n <= len(L) and isinstance(L[n - 1], dict))
    else: text = " ".join(w["w"] for w in said)
    hits = [{"t": round(float(h.get("told", h["t"])) - t0, 2), "what": str(h.get("what") or "")} for h in shot.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and 0 <= float(h.get("told", h["t"])) - t0 < secs]
    return {"said": " ".join(text.split())[:400], "words": said, "does": FP.steps(shot, skip, secs) if f.get("goes") else [], "who": [{"name": str(w.get("name")), "looks": str(w.get("called") or "")} for w in f.get("who") or [] if isinstance(w, dict)],
            "hits": hits, "painted": str(f.get("first") or "")[:300]}


def _painting(x, wd, still):
    """The picture a view is moved from: the painting itself, at its whole size, where the view is one painting; else the view made one picture."""
    L = [q for q in x.get("was") or x.get("layers") or [] if isinstance(q, dict)]
    if len([q for q in L if "piece" not in q]) == 1 and L[0].get("pic") and L[0].get("flow") and not any(k in L[0] for k in ("change", "split", "cell", "mask", "green", "magenta")) and os.path.isfile(os.path.join(wd, L[0]["pic"])): return os.path.join(wd, L[0]["pic"])
    return still


def order(p, script, wd, v=None, ask=None, fits=None, up=False, had=None, here=False, start=None, draw=None, sleep=None):
    """Every view of this film (up: of this Short, staged for the phone) that has no clip yet gets one of our own: {"views": {view: clip}, "pics": {}, "asked", "lacks": how many are not home yet}."""
    from whatifs import flowplan as FP, lookfirst as LF, ownmove as OM, paintalive as PA
    painted = {**script["painted"], "plans": PA.bared(script["painted"].get("plans"))}; out = {"pics": dict((had or {}).get("pics") or {}), "views": dict((had or {}).get("views") or {}), "asked": 0, "why": "", "lands": True, "own": True}
    rows = {r[1]: r for r in (PA.wanted_up(painted["plans"]) if up else PA.wanted(painted)) if r[0] == "view" and r[1] not in out["views"]}; jobs, of = [], {}; os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
    for i, _j, x in PA.views(painted["plans"]):      # in the film's order: neighbours are told differently
        n = PA.name_of(x)
        if n not in rows or n in of.values(): continue
        key = "v" + hashlib.sha256(n.encode()).hexdigest()[:10]; still = f"fields/alive_{key}.png"; k = x["at"] if up and isinstance(x.get("at"), int) else i
        try:
            PA.picture(x, wd, os.path.join(wd, still)); first = _painting(x, wd, os.path.join(wd, still))
            jobs.append({"key": key, "first": first, "still": still, "secs": float(x.get("secs") or 0), "tall": bool(up), "scene": scene_of({**script, "painted": {"shots": [script["painted"]["shots"][k]] if k < len(script["painted"].get("shots") or []) else []}}, v, 0, x)}); of[key] = n
        except Exception as e: log(f"a view of {p['id']} could not be made one picture ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    out["asked"] = len(jobs)
    if not jobs: return out
    seen = OM.known(p, jobs); eyes = LF.places(p, [j for j in jobs if j["key"] not in seen], wd, fits, ask, up)
    for j in jobs: j["eye"] = eyes.get(j["key"])
    more = {k: z for k, z in {"start": start, "draw": draw, "sleep": sleep}.items() if z}; got = OM.make(jobs, p, wd, here=here, **more)
    if got and len(got) == len(jobs) and not up and not had and len(jobs) > 12 and not p.get("own_glanced"):      # the one look at the whole film, once: what is broken in it is told plainly
        p["own_glanced"] = True; bad = OM.glance({j["key"]: got[j["key"]][0] for j in jobs if j["key"] in got}, p, wd, ask)
        if bad:
            log(f"{len(bad)} of {len(jobs)} scenes of {p['id']} are told plainly after the look at the whole film", "INFO", p["id"])
            for j in jobs: j["plainly"] = j["key"] in bad
            again = OM.make(jobs, p, wd, here=True, **more); got.update(again)
    for j in jobs:
        f = (got.get(j["key"]) or [""])[0]; secs = PA.read(f, 2, ours=True)[1] if f else 0
        if not f or not secs: continue
        rel = f"fields/alive_{j['key']}.mp4"; shutil.copyfile(f, os.path.join(wd, rel)); marks = (p.get("own_marks") or {}).get(j["key"]) or []; blow = next((m["t"] for m in marks if isinstance(m, dict) and m.get("kind") in ("blow", "fall", "door") and isinstance(m.get("t"), (int, float))), None)
        out["views"][of[j["key"]]] = {"pic": rel, "still": j["still"], "secs": round(float(secs), 3), "head": 0.0, "by": "own", "deed": "unjudged", **({"contact": round(blow, 3)} if blow is not None else {}), **({"marks": marks} if marks else {}), "faces": (p.get("own_faces") or {}).get(j["key"]) or []}
    p.pop("own_marks", None); p.pop("own_faces", None); out["lacks"] = sum(1 for j in jobs if of[j["key"]] not in out["views"]); return out


def _keep(p, wd, known):
    from whatifs import lookfirst as LF, setfilm as SF
    names = list(dict.fromkeys(c[k] for g in ("pics", "views") for c in known[g].values() for k in ("pic", "still") if c.get(k))) + [LF.FILE]
    try: SF._store(p, "alive", wd, [z for z in names if os.path.isfile(os.path.join(wd, z))], {"alive": {k: z for k, z in known.items() if k != "lacks"}})
    except Exception as e: log(f"the clips of {p['id']} could not be kept yet ({type(e).__name__})", "WARN", p["id"])


def _before(p, painted, wd):
    """What the film has: its own list, else what an earlier visit, or the film machine in an older month, brought home."""
    from whatifs import paintalive as PA, setfilm as SF
    known = painted.get("alive") if isinstance(painted.get("alive"), dict) else None
    if known is None:
        try: known = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive")
        except ValueError: known = None
    return known if isinstance(known, dict) and (known.get("views") or known.get("pics")) else None


def step(p, script, v, wd, ask=None, **how):
    """paintalive.step for a film that moves by itself: before its first segment is drawn every view has its clip, and a scene that was painted or told anew gets another. True = the plans were changed. It waits for its own
    machines OM.VISITS visits at most; no film is marked as one that stands still, held or kept private here."""
    from whatifs import comicfilm as CF, ownmove as OM, paintalive as PA, paintfilm as PF, setfilm as SF
    from whatifs.core import iso, now_utc
    import datetime as dt
    painted = script["painted"]
    if p.get("still") and p.get("still_by") == "clips":      # locked in an older month because bought clips lacked
        for k in ("still", "still_by", "still_sign"): p.pop(k, None)
        CF._keep(p)
    for k in ("alive_held", "alive_brake", "alive_killed", "makers_done"): p.pop(k, None)
    known = _before(p, painted, wd); old = painted.get("alive") if isinstance(painted.get("alive"), dict) else None; have = set((known or {}).get("views") or {})
    plans = PA.bared(painted["plans"]); lacks = [n for k, n, *_ in PA.wanted({**painted, "plans": plans}) if k == "view" and n not in have]
    if lacks:
        if old is None: SF._clock(OM.KEEP_MIN)
        PF.fetch_fields(script, wd, p)
        if known: PA._bring(p, wd, known)
        visits = p["own_visits"] = int(p.get("own_visits") or 0) + 1; p["alive_asked"] = True; CF._keep(p)
        known = {**{k: z for k, z in (known or {}).items() if k in ("said", "share")}, **order(p, script, wd, v, ask, lambda inr: CF._fits(p, inr, "pictures"), had=known, here=visits >= OM.VISITS or old is not None, **how)}
        CF._keep(p)
        if known["lacks"] and old is None and visits < OM.VISITS:
            p["after"] = iso(now_utc() + dt.timedelta(minutes=OM.REST_MIN)); CF._keep(p); raise CF.Waits(f"{known['lacks']} of its {known['asked']} scenes are still being drawn by our own machines: the next visit brings them home")
        if known["lacks"]: log(f"comic film {p['id']}: {known['lacks']} scenes have no clip; the camera moves over their paintings", "WARN", p["id"])
        p.pop("own_visits", None); known.pop("said", None); _keep(p, wd, known)
        if old is not None: p["alive_mended"] = True
        elif not known["lacks"]:
            try:
                from whatifs import decided as DEC
                DEC.mark("OWN_MOVE_ON", p["id"])
            except Exception as e: log(f"the mark of our own movement was not kept ({type(e).__name__})", "WARN", p["id"])
        CF._keep(p)
    painted["alive"] = known = known or {"pics": {}, "views": {}, "own": True}
    if painted.get("told_was"):      # a mended scene stays only where it is better than the one it stands for
        from whatifs import oldnew as ON
        ON.settle(p, script, v, wd, known, ask)
    before = json.dumps(painted["plans"], sort_keys=True, default=str); n = PA._place(painted["plans"], known, painted.get("shots") or []); all_ = sum(1 for _ in PA.views(painted["plans"]))
    if known.get("said") is None: known["said"], known["share"] = n, PA.share(painted["plans"], known); log(f"comic film {p['id']}: {n} of its {all_} views move by our own program", "INFO", p["id"])
    elif before == json.dumps(painted["plans"], sort_keys=True, default=str): return False
    PF._dump(p, script, wd); return True


def phone(p, ups, script, wd, keep, fits, v=None, ask=None, **how):
    """paintalive.phone for a Short that moves by itself: every view staged upright and moved by our own program from the film's own paintings and its new upright ones. The answer: how much of it moves; what is not home yet
    the next try finds, and the last try draws it here."""
    from whatifs import paintalive as PA, setfilm as SF
    one = {"id": p["ep"]}; painted = script.get("painted") or {}
    try: had = json.loads((SF._rows(one).get("alive") or {}).get("json") or "{}").get("alive"); had and SF._back(one, wd, "alive")
    except Exception as e: had = None; log(f"the moving pictures of {p['ep']} did not come down ({type(e).__name__})", "WARN", p["ep"])
    try:
        p["alive_asked"] = True; keep()
        known = order(one, {**script, "painted": {**painted, "plans": [[x] for x in ups]}}, wd, v, ask, fits, up=True, had=had, here=int(p.get("tries") or 1) >= 2, **how)
        if known["asked"]: _keep(one, wd, known)
    except Exception as e: log(f"the phone version of {p['ep']} is drawn without clips of its own ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["ep"]); known = had
    ones = {n: c for n, c in ((known or {}).get("views") or {}).items() if all(os.path.isfile(os.path.join(wd, c[k])) for k in ("pic", "still"))}
    n = PA.lay(ups, {"pics": {}, "views": ones}, retime=False); log(f"phone version {p['ep']}: {n} of its {len(ups)} views move by our own program", "INFO", p["ep"]); return n / max(1, len(ups))
