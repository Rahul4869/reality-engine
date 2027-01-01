"""THE OLD SCENE BESIDE THE NEW: a scene that was told or painted again is compared with the one it stands for, without names, in one question for all of them; the worse goes back. See docs/CURRENT/SYSTEM.md."""
# Mend 7 (1 Jan 2027): a mended scene was kept whatever it was like. Where nobody could compare, the first version stays and the film's paper says "unjudged"; only a scene with a grave fault waits for the film's own second look.
from __future__ import annotations
import copy, os

from whatifs.core import log, scrub

MOST, SHEET = 8, 4      # so many scenes in one question, so many of them on one picture
PRE = "mend_"      # the paintings a mend orders (earlylook._repaint)
SHEETS_MOST = 1      # so many sheets a film buys for the faults of its paintings: four scenes
SYSTEM = "You compare two films of one scene of a story, made twice. Answer with JSON only."
ASK = ("Each scene below was filmed twice, film A and film B. The numbered rows show the pictures of each in their order of time. Under SCENES are the words heard over the scene, what a viewer said was wrong in one of the two, and the rows. "
       "For each scene say which film to keep: the one that tells those words better to somebody who sees it once, moves better and has nothing broken in it. "
       'Answer ONLY with this JSON: {"rows": [{"n": <scene>, "better": "A"}]}')


def _flow(painted): return isinstance(painted, dict) and isinstance(painted.get("flow"), dict)


def remember(painted, why):
    """Before a mend: the scenes it may change ({shot: what was said of it}), whole as they stand now."""
    from whatifs import paintalive as PA
    shots, plans = painted.get("shots") or [], painted.get("plans") or []; was = painted.setdefault("told_was", {})
    for k, text in why.items():
        if 0 <= k < min(len(shots), len(plans)) and isinstance(plans[k], dict) and isinstance(shots[k], dict) and str(k) not in was:      # mended twice before its clip came: the one that is seen is the first
            n = shots[k].get("n"); scene = next((s for s in painted["flow"].get("scenes") or [] if s.get("n") == n), None)
            was[str(k)] = {"shot": copy.deepcopy(shots[k]), "plan": PA.bare(plans[k]), "scene": copy.deepcopy(scene), "why": scrub(" ".join(str(text or "").split()))[:160]}


def unchanged(painted):
    """After the mend: what it left as it was is not compared."""
    from whatifs import paintalive as PA
    was = painted.get("told_was") or {}
    for k in [k for k, x in was.items() if PA.name_of(x["plan"]) == PA.name_of(painted["plans"][int(k)])]: was.pop(k)
    if not was: painted.pop("told_was", None)


def _back(painted, k, x):
    """The first version of this scene stands again: its deeds, its sounds, its painting, its clip."""
    now = painted["plans"][k]; plan = copy.deepcopy(x["plan"])
    if isinstance(now, dict) and now.get("grave"): plan["grave"] = now["grave"]      # never shown again (paintalive.drop) stays so
    painted["shots"][k], painted["plans"][k] = copy.deepcopy(x["shot"]), plan; S_ = painted["flow"].get("scenes") or []
    for i, s in enumerate(S_):
        if x.get("scene") and s.get("n") == x["scene"].get("n"): S_[i] = copy.deepcopy(x["scene"])


def _sheets(rows):
    """[[pictures of one film, eight at most]] as numbered rows, both films of a scene on one picture: the images for the question."""
    import base64, cv2, numpy as np
    from whatifs import paintalive as PA
    w, h = PA.THUMB; out = []; deep = max(1, max(len(x) for x in rows) // PA.PICS)
    for a in range(0, len(rows), 2 * SHEET):
        part = rows[a:a + 2 * SHEET]; sheet = np.full((len(part) * deep * h, PA.PICS * w + 60, 3), 255, np.uint8)
        for k, pics in enumerate(part):
            for z in range(min(deep, len(pics) // PA.PICS)): sheet[(k * deep + z) * h:(k * deep + z + 1) * h, 60:] = np.hstack([cv2.resize(x, (w, h)) for x in pics[z * PA.PICS:(z + 1) * PA.PICS]])
            cv2.putText(sheet, str(a + k + 1), (6, k * deep * h + 84), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if not ok: raise RuntimeError("the two films could not be laid side by side")
        out.append(("image/jpeg", base64.b64encode(buf.tobytes()).decode()))
    return out


def inr(n):
    """The most one comparison of so many scenes can cost."""
    from whatifs import viewer as VW
    n = min(MOST, max(1, n)); return VW.look_inr(-(-n // SHEET), len(SYSTEM) + len(ASK) + 400 * n)


def new_is_a(n): return bool(int(n) % 2)      # the two change places from scene to scene, so that no side is ever "the new one"


def _ask(p, script, v, wd, known, todo, ask):
    """{shot: is the new one better}; a shot nobody answered for is not in it."""
    from whatifs import comicfilm as CF, earlylook as EL, paintalive as PA, tellkind as TK
    painted = script["painted"]; views = known.get("views") or {}; rows, told, asked = [], [], {}
    for k in todo[:MOST]:
        x = painted["told_was"][str(k)]; n = int(painted["shots"][k]["n"]); seen = lambda c: PA.read(os.path.join(wd, c["pic"]), ours=c.get("by") == "own")[3]; new, old = seen(views[PA.name_of(painted["plans"][k])]), seen(views[PA.name_of(x["plan"])])
        if not new or not old: continue
        rows += [new, old] if new_is_a(n) else [old, new]; asked[n] = k
        told.append(f"scene {n}: film A is row {len(rows) - 1}, film B is row {len(rows)} | words: {EL._words(script, v, x['shot'])[:200]}" + (f" | said of one of them: {x['why']}" if x.get("why") else ""))
    if not asked: return {}
    prompt = ASK + "\nSCENES\n" + "\n".join(told); system = TK.eyes(SYSTEM, prompt, script.get("paper"))
    if not CF._fits(p, inr(len(asked)), "pictures"): log(f"comic film {p['id']}: no room to compare its mended scenes with the first ones", "WARN", p["id"]); return {}
    CF._pays(p, "the old scenes beside the new", inr(len(asked)), "pictures"); CF._sent(p, "eye-oldnew")
    try: a = (ask or PA._ask_one)(system, prompt, _sheets(rows), p["id"])
    finally: CF._back_in(p)
    if isinstance(a, list) and len(a) == 1: a = a[0]
    got = {}
    for x in (a.get("rows") if isinstance(a, dict) and isinstance(a.get("rows"), list) else []):
        n, side = EL._n(x.get("n")) if isinstance(x, dict) else None, str(x.get("better") or "").strip().upper() if isinstance(x, dict) else ""
        if n in asked and side in ("A", "B"): got[asked[n]] = (side == "A") == new_is_a(n)
    return got


def settle(p, script, v, wd, known, ask=None):
    """Every mended scene whose new clip is home beside the one it stands for; the worse is put back. A scene whose new clip did not come is as it was, its sounds with it. Kept in painted["told"]."""
    from whatifs import comiccheck as CC, comicfilm as CF, paintalive as PA
    painted = (script or {}).get("painted")
    if not _flow(painted) or not painted.get("told_was"): return
    was, views = painted["told_was"], known.get("views") or {}; note = painted["told"] = {"new": [], "back": [], "unjudged": [], "no_clip": []}; todo = []
    for k in sorted(int(x) for x in was):
        new, old = PA.name_of(painted["plans"][k]), PA.name_of(was[str(k)]["plan"])
        if new not in views: note["no_clip"].append(k); _back(painted, k, was[str(k)])
        elif old not in views or painted["plans"][k].get("grave"): note["new"].append(k)      # the first never moved, or is not shown any more: nothing to compare
        else: todo.append(k)
    got = {}
    if todo:
        try: PA._bring(p, wd, known); got = _ask(p, script, v, wd, known, todo, ask)
        except CF.Waits as x: log(f"comic film {p['id']}: its mended scenes were not compared ({scrub(x)[:120]})", "WARN", p["id"])
        except Exception as x: log(f"comic film {p['id']}: its mended scenes were not compared ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p["id"])
    for k in todo:
        if k in got: note["new" if got[k] else "back"].append(k)
        else: note["unjudged"].append(k)
        if got.get(k) is False or k not in got and not any(w in was[str(k)]["why"] for w in CC.GRAVE_WRONG): _back(painted, k, was[str(k)])      # a grave fault is never taken back unseen: the film's second look or its third day decides
    painted.pop("told_was", None)
    log(f"comic film {p['id']}: {len(note['new'])} mended scene(s) stay, {len(note['back'])} went back to the first, {len(note['unjudged'])} unjudged, {len(note['no_clip'])} got no clip", "INFO" if not note["unjudged"] else "WARN", p["id"])


def judged(script):
    """Were the mended scenes of the last round all compared?"""
    note = ((script or {}).get("painted") or {}).get("told") if isinstance((script or {}).get("painted"), dict) else None
    return bool(note and (note["new"] or note["back"]) and not note["unjudged"] and not (script or {}).get("painted", {}).get("told_was"))


def stood(script, k):
    """Did this scene go back to its first version because the new one was worse, or because nobody compared them? (Not: because no clip came.)"""
    note = ((script or {}).get("painted") or {}).get("told") or {}
    return k in (note.get("back") or ()) or k in (note.get("unjudged") or ())


# ------------------------------------------------------------------ a fault of the painting: painted again, then moved
def repaint(p, script, v, wd, want):
    """{shot: what it should show}: these scenes get a new painting by the painter's own road, one sheet a film, and their deeds stay. Returns the shots that have one; any other is told anew over its painting, as before."""
    from whatifs import earlylook as EL, sellers as SL
    from whatifs.core import GoogleSignInDead
    painted = script["painted"]; shots = painted["shots"]; want = dict(list(want.items())[:4])
    if not want or not _flow(painted) or int(p.get("mend_sheets") or 0) >= SHEETS_MOST: return []
    by = {shots[k]["n"]: k for k in want if shots[k].get("flow")}; e = {"weak": [{"n": n, "why": "", "shows": scrub(" ".join(str(want[k] or "").split()))[:220]} for n, k in by.items()]}
    from whatifs import paintalive as PA
    try:
        p["mend_sheets"] = int(p.get("mend_sheets") or 0) + 1
        new = EL._repaint(p, script, v, wd, painted, e, by, pre=PRE); new = {n: f for n, f in new.items() if shots[by[n]]["layers"][0]["place"] != f}
        old = {n: PA.name_of(painted["plans"][by[n]]) for n in new}; EL._lay(p, script, v, wd, painted, e, by, new, list(new)); done = []
        for n in new:
            k = by[n]
            if painted["shots"][k]["layers"][0]["place"] != new[n]: continue
            if old[n] in ((painted.get("alive") or {}).get("views") or {}): painted["plans"][k]["flow_was"] = old[n]      # the old clip plays until the new one is home
            done.append(k)
        if done: log(f"comic film {p['id']}: {len(done)} scene(s) whose painting was at fault are painted again", "INFO", p["id"])
        return done
    except (GoogleSignInDead, SL.Unsettled): raise
    except Exception as x:
        log(f"comic film {p['id']}: its faulty paintings were not made again ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p["id"])
        if str(p.get("out") or "").startswith("paint-" + PRE): p.pop("out", None)
        return []
