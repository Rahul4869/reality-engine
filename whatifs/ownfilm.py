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


def _wave(wd, v):
    """The film's spoken voice on this machine as (samples, rate); None where there is none, or where it is not loud under its own words: then it is another film's clock, and mouths go by beats."""
    try:
        import numpy as np, soundfile as sf
        x, rate = sf.read(os.path.join(wd, "voice.wav"), dtype="float32"); x = np.abs(x if x.ndim == 1 else x.mean(1)); on = np.zeros(len(x), bool)
        for u in (v or {}).get("units") or []:
            for w in u.get("words") or []: on[int(float(w["s"]) * rate):int(float(w["e"]) * rate)] = True
        return (x, rate) if on.any() and not on.all() and x[on].mean() > 1.5 * x[~on].mean() else None
    except Exception: return None


def _from(speaks, t, secs):
    """The reader's times of who speaks, on the clock of a piece that begins at t."""
    cut = lambda L: [[round(max(0.0, a - t), 3), round(min(secs, b - t), 3)] for a, b in L or [] if b - t > .05 and a - t < secs]
    return {k: c for k, L in speaks.items() if (c := cut(L))} if isinstance(speaks, dict) else [{**q, "at": c} for q in speaks or [] if isinstance(q, dict) and (c := cut(q.get("at")))]


POWERS_MOST = 3      # so many scenes of a film may show light and lines drawn over the painting


def powers(shots):
    """The places of the scenes where the power is seen at its greatest, three at most: the first, the last and the longest between them."""
    great = [i for i, s in enumerate(shots) if isinstance(s, dict) and (s.get("flow") or {}).get("power") == "great"]
    return set(great if len(great) <= POWERS_MOST else [great[0], great[-1], max(great[1:-1], key=lambda i: float(shots[i].get("secs") or 0))])


def scene_of(script, v, i, x, wave=None):
    """What is told in this view, for the reader and for the code that plans its shots."""
    from whatifs import flowplan as FP
    shots = (script.get("painted") or {}).get("shots") or []; shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}; f = shot.get("flow") or {}; secs = float(x.get("secs") or 0); skip = float((x.get("trim") or {}).get("skip") or 0); t0 = float(shot.get("t0") or 0) + skip
    said = _said(script, v, t0, secs)
    if not said:      # no clock of the voice is at hand: the lines without their seconds
        L = script.get("lines") or []; text = " ".join(str(L[n - 1].get("say") or "") for n in shot.get("lines") or [] if isinstance(n, int) and 0 < n <= len(L) and isinstance(L[n - 1], dict))
    else: text = " ".join(w["w"] for w in said)
    hits = [{"t": round(float(h.get("told", h["t"])) - t0, 2), "what": str(h.get("what") or "")} for h in shot.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and 0 <= float(h.get("told", h["t"])) - t0 < secs]
    from whatifs import ownmove as OM
    voice = OM.loud(*wave, t0, secs) if wave and said else ""
    voice = "".join(d if any(w["t"] - .02 <= k / 24 <= w["e"] + .02 for w in said) else "0" for k, d in enumerate(voice))      # a painted mouth is shut between the words, by the voice's own word times
    from whatifs import eyelaws as EL
    place = str(f.get("place") or ""); more = {**({"power": "great"} if i in powers(shots) else {}), **({"outside": True} if place and not EL._INDOOR.search(place) else {}), **({"view": str(f.get("view") or "")} if f.get("view") else {}), **({"n": shot["n"]} if isinstance(shot.get("n"), int) else {})}
    from whatifs import calls as CALL
    return CALL.told({**({"voice": voice} if voice else {}), **more, "said": " ".join(text.split())[:400], "words": said, "does": FP.steps(shot, skip, secs) if f.get("goes") else [], "who": [{"name": str(w.get("name")), "looks": str(w.get("called") or "")} for w in f.get("who") or [] if isinstance(w, dict)],
            "hits": hits, "painted": str(f.get("first") or "")[:300], **({"mid": f["upright"]["mid"]} if isinstance(f.get("upright"), dict) and f["upright"].get("mid") else {})}, v, t0, secs, [(str(w.get("name")), {str(w.get(k) or "").casefold() for k in ("name", "full")}) for w in f.get("who") or [] if isinstance(w, dict)])      # who calls here, and his mouth on his call


def _painting(x, wd, still):
    """The picture a view is moved from: the painting itself, at its whole size, where the view is one painting; else the view made one picture."""
    L = [q for q in x.get("was") or x.get("layers") or [] if isinstance(q, dict)]
    if len([q for q in L if "piece" not in q]) == 1 and L[0].get("pic") and L[0].get("flow") and not any(k in L[0] for k in ("change", "split", "cell", "mask", "green", "magenta")) and os.path.isfile(os.path.join(wd, L[0]["pic"])): return os.path.join(wd, L[0]["pic"])
    return still


# ------------------------------------------------------------------ a WIDE painting on the phone
# One standing cut of a wide painting loses whom it is about (1 Jan 2027: of two who talk one was gone, of a lying man the shoes stayed). So the reader looks at the WHOLE painting, and the scene is told in one to three
# looks, each of the painting's full height and of the phone's shape: whoever acts has the look in which the deed lands, with everybody who fits beside them; whoever is left has a look of their own before it.
LOOK_S, LOOKS_MOST = 1.4, 3          # no look is shorter, and no scene has more
SIDE = 1.15                          # a head with its hair and crown is so many times as wide as its circle


def _cuts(eye, ww, secs, scene=None):
    """[(left edge in parts of the picture's width, seconds)] of the looks at a wide painting whose phone look is `ww` of its width."""
    from whatifs import recipes as RC
    eye = eye if isinstance(eye, dict) else {}; heads = [h for h in eye.get("heads") or [] if isinstance(h, dict)]; does = [d for d in eye.get("does") or [] if isinstance(d, dict)]
    def box(h):
        x, r = h["at"][0], h["r"] * SIDE; a, b = x - r, x + r
        for d in does:      # the hand that acts belongs to whoever acts, where both fit
            if d.get("who") == h.get("who") and d.get("hand") and max(b, d["hand"][0] + d["hand"][2]) - min(a, d["hand"][0] - d["hand"][2]) <= ww * .96: a, b = min(a, d["hand"][0] - d["hand"][2]), max(b, d["hand"][0] + d["hand"][2])
            else: continue
            q = RC.reach(d, [[*o["at"], o["r"]] for o in heads if o is not h] + [o[:3] for o in eye.get("lights") or [] if isinstance(o, (list, tuple)) and len(o) > 2], 16 / 9)      # and what it reaches for, where that fits too
            if q and max(b, q[0] + q[2]) - min(a, q[0] - q[2]) <= ww * .96: a, b = min(a, q[0] - q[2]), max(b, q[0] + q[2])
        return a, b
    def left(a, b, air=0.0):      # both ends inside; of all such places the one that cuts nobody else's head, then the one with air before the face
        mid = (a + b - ww) / 2; free = max(0.0, (ww - (b - a)) / 2); most = max(0.0, 1 - ww); want = mid + max(-free, min(free, air))
        cut = lambda x: sum(1 for h in heads if not (h["at"][0] + h["r"] <= x or h["at"][0] - h["r"] >= x + ww or (h["at"][0] - h["r"] >= x - 1e-6 and h["at"][0] + h["r"] <= x + ww + 1e-6)))
        return min((min(most, max(0.0, mid + free * k / 10)) for k in range(-10, 11)), key=lambda x: (cut(x), abs(x - want)))
    todo = sorted(heads, key=lambda h: -h["r"]); doer = next((h for d in does for h in heads if d.get("who") == h.get("who")), None)
    if doer: todo.remove(doer); todo.insert(0, doer)
    looks = []
    while todo and len(looks) < max(1, min(LOOKS_MOST, int(secs / LOOK_S + 1e-6))):
        h0 = todo.pop(0); a, b = box(h0); air = .8 * (h0["mouth"][0] - h0["at"][0]) if h0.get("mouth") else 0.0      # the mouth stands on the side to which the face looks
        for h in sorted(todo, key=lambda h: abs(h["at"][0] - (a + b) / 2)):
            c, d = box(h)
            if max(b, d) - min(a, c) <= ww * .96: a, b = min(a, c), max(b, d); todo.remove(h)
        looks.append(left(a, b, air))
    if not looks:      # nobody in it: where its light is, else its middle
        lights = sorted((q for q in eye.get("lights") or [] if isinstance(q, (list, tuple)) and len(q) > 2), key=lambda q: -q[2]); x = lights[0][0] if lights else .5; looks = [left(x, x)]
    scene = scene or {}; words = sorted((w for w in scene.get("words") or [] if isinstance(w, dict) and isinstance(w.get("t"), (int, float))), key=lambda w: w["t"]); said = str(eye.get("land") or "").strip().casefold()
    lands = next((w["t"] for w in words if said and str(w.get("w")).strip(" .,!?;:").casefold() == said), next((h["t"] for h in scene.get("hits") or []), secs * .7)); n = len(looks)
    calls = _called(scene, 0.0, secs).get("calls") or []; spans = [c[1:] for c in calls]
    if n == 1: return _calling([(looks[0], secs)], heads, calls, scene, ww, left)
    late = lands >= LOOK_S * (n - 1)
    if late: looks = looks[1:] + looks[:1]      # the deed has the last look; where it lands early it has the first, and the others answer it
    small = [[.35], [.25, .30]][n - 2][::-1 if int(scene.get("n") or 0) % 2 else 1]; shares = small + [1 - sum(small)] if late else [1 - sum(small)] + small      # the look of the deed is the long one
    free = secs - LOOK_S * n; over = [max(0.0, secs * q - LOOK_S) for q in shares]; long = [LOOK_S + free * q / (sum(over) or 1) for q in over] if free > 0 and sum(over) else [secs / n] * n; starts = RC._starts(words); at = [0.0]; kept = looks[:1]
    for k in range(n - 1):      # each cut falls before the word nearest to it that follows a pause
        lo, hi = at[-1] + LOOK_S, secs - LOOK_S * (n - 1 - k)
        if late and k == n - 2 and lo <= lands <= hi: hi = lands      # the deed is seen in its own look
        elif not late and not k and lo <= lands + .3 <= hi: lo = lands + .3
        t = RC._parted(0, 0, min(hi, max(lo, sum(long[:k + 1]))), lo, max(lo, hi), starts, spans)
        if t is not None: at.append(t); kept.append(looks[k + 1])      # None: somebody calls all that time, and one look stands through it
    return _calling(list(zip(kept, (b - a for a, b in zip(at, [*at[1:], secs])))), heads, calls, scene, ww, left)


def _called(scene, t, secs):
    """The calls of a scene on the clock of its piece that begins at t; {} where nobody calls in the scene."""
    return {"calls": [[n, round(max(0.0, a - t), 3), round(min(secs, b - t), 3)] for n, a, b in scene["calls"] if b - t > .04 and a - t < secs - .04]} if (scene or {}).get("calls") else {}


def _calling(parts, heads, calls, scene, ww, left):
    """The looks at a wide painting, the one that stands while somebody calls on HIM, his whole head with room; two alike beside each other are one. The very same looks where nobody calls or nobody knows where he stands."""
    from whatifs import recipes as RC
    sits = []
    for n, a, b in calls:
        h = RC.caller(heads, n, (scene or {}).get("who")) if n else None; t = 0.0
        if h is None: continue
        x, r = h["at"][0], h["r"] * RC.CALL_ROOM
        for i, (at, secs) in enumerate(parts):
            if min(b, t + secs) - max(a, t) > .04 and not at <= x - r + 1e-6 < x + r - 1e-6 <= at + ww: parts[i] = (left(x - r, x + r), secs); sits.append(i)
            t += secs
    if not sits: return parts
    out = parts[:1]
    for at, secs in parts[1:]: out[-1:] = [(out[-1][0], out[-1][1] + secs)] if abs(out[-1][0] - at) < .02 else [out[-1], (at, secs)]
    return out


def _looks(j, eye, wd):
    """A phone scene from a wide painting as its looks: jobs of their own, in order, each with its piece of the painting and what was read in it. A painting that is upright already stays one job."""
    import cv2
    from whatifs import calls as CALL, ownmove as OM
    im = cv2.imread(j["first"]); h, w = im.shape[:2] if im is not None else (16, 9); ww = h * 9 / 16 / w
    if ww >= .99: return [{**j, "eye": eye}]
    out, t, fps = [], 0.0, OM.FPS; cuts = _cuts(eye, ww, j["secs"], j["scene"])
    for n, (x0, secs) in enumerate(cuts):
        secs = j["secs"] - t if n == len(cuts) - 1 else round(secs * fps) / fps; pic = f"fields/look_{j['key']}{'abc'[n]}.png"; a = round(x0 * w); cv2.imwrite(os.path.join(wd, pic), im[:, a:a + round(ww * w)])
        if n == 0: cv2.imwrite(os.path.join(wd, j["still"]), cv2.resize(im[:, a:a + round(ww * w)], (OM.H, OM.W), interpolation=cv2.INTER_CUBIC))      # and where no clip comes home, the standing picture shows somebody too
        inside = lambda x, r=0.0: x0 - r * .5 <= x <= x0 + ww + r * .5; X = lambda x: round((x - x0) / ww, 4); seen = None
        if isinstance(eye, dict):
            seen = {**eye, "heads": [{**q, "at": [X(q["at"][0]), q["at"][1]], "r": round(q["r"] / ww, 4), **({"lips": [X(q["lips"][0]), q["lips"][1], round(q["lips"][2] / ww, 4)]} if q.get("lips") else {}), "mouth": [X(q["mouth"][0]), q["mouth"][1], round(q["mouth"][2] / ww, 4)] if q.get("mouth") else None} for q in eye.get("heads") or [] if inside(q["at"][0])]}
            for k in ("hands", "hangs", "lights", "floats"): seen[k] = [[X(q[0]), q[1], round(q[2] / ww, 4), *q[3:]] for q in eye.get(k) or [] if isinstance(q, (list, tuple)) and len(q) > 2 and inside(q[0])]
            if eye.get("crowd"): q = eye["crowd"]; l, r = max(x0, q[0] - q[2] / 2), min(x0 + ww, q[0] + q[2] / 2); seen.pop("crowd"); seen.update({"crowd": [X((l + r) / 2), q[1], round((r - l) / ww, 4), q[3]]} if r - l > .05 * ww else {})
            if eye.get("great"): q = eye["great"]; seen.update(great={**q, "at": [X(q["at"][0]), q["at"][1], round(min(1.0, q["at"][2] / ww), 4), q["at"][3]]})
            if (eye.get("shows") or {}).get("at"): q = eye["shows"]; seen.update(shows={**q, "at": [X(q["at"][0]), q["at"][1], round(q["at"][2] / ww, 4), *q["at"][3:]] if inside(q["at"][0]) else None})
            if (eye.get("runs") or {}).get("path"): q = eye["runs"]; seen.update(runs={**q, "path": [[X(p[0]), p[1]] for p in q["path"]]})
            if eye.get("leftover"): q = eye["leftover"]; seen.pop("leftover"); seen.update({"leftover": [X(q[0]), q[1], round(q[2] / ww, 4)]} if x0 - q[2] < q[0] < x0 + ww + q[2] else {})
            seen["water"] = []
            for q in eye.get("water") or []:
                l, r = max(x0, q[0] - q[2]), min(x0 + ww, q[0] + q[2])
                if r - l > ww * .08: seen["water"].append([X((l + r) / 2), q[1], round((r - l) / 2 / ww, 4), *q[3:]])
            seen["does"] = [{**d, "hand": [X(d["hand"][0]), d["hand"][1], round(d["hand"][2] / ww, 4)] if d.get("hand") and inside(d["hand"][0]) else None, "joint": [X(d["joint"][0]), d["joint"][1]] if d.get("joint") and d.get("hand") and inside(d["hand"][0]) else None} for d in eye.get("does") or [] if any(d.get("who") == q.get("who") for q in seen["heads"])]
        words = [{**q, "t": round(q["t"] - t, 2), "e": round(q["e"] - t, 2)} for q in j["scene"].get("words") or [] if t - .05 <= q["t"] < t + secs]; hits = [{**q, "t": round(q["t"] - t, 2)} for q in j["scene"].get("hits") or [] if t <= q["t"] < t + secs]
        out.append({**j, "key": j["key"] + "abc"[n], "first": os.path.join(wd, pic), "secs": round(secs, 4), "from": round(t, 4), "cut": True, "eye": {**seen, "speaks": _from(seen.get("speaks"), t, secs), **CALL.piece(seen, j["scene"], lambda q: _from(q, t, secs))} if isinstance(seen, dict) else seen, "scene": {**j["scene"], **({"voice": j["scene"]["voice"][round(t * 24):round((t + secs) * 24) + 2]} if j["scene"].get("voice") else {}), "words": words, "hits": hits, "said": " ".join(q["w"] for q in words) or j["scene"].get("said", ""), **_called(j["scene"], t, secs)}}); t += secs
    return out


POSE_S = 1.0      # no pose is seen shorter


def _poses(j, eye, then, eye2):
    """A scene with a second painting of the same view, its people after the deed: two jobs that meet at the beat of the deed (the word it lands on, else the first blow, else the middle)."""
    words = j["scene"].get("words") or []; said = str((eye or {}).get("land") or "").strip().casefold(); at = next((w["t"] for w in words if said and str(w.get("w")).strip(" .,!?;:").casefold() == said), next((h["t"] for h in j["scene"].get("hits") or []), j["secs"] / 2))
    if j["secs"] < 2 * POSE_S: return [{**j, "eye": eye}]
    from whatifs import calls as CALL, ownmove as OM
    at = round(min(j["secs"] - POSE_S, max(POSE_S, at)) * OM.FPS) / OM.FPS; out = []
    if j["scene"].get("calls"): from whatifs import recipes as RC; at = RC.outside(at, [c[1:] for c in _called(j["scene"], 0.0, j["secs"])["calls"]], POSE_S, j["secs"] - POSE_S) or at      # the body changes before the call or after it
    for n, (t, secs, first, seen) in enumerate(((0.0, at, j["first"], eye), (at, j["secs"] - at, then, eye2))):
        cut = lambda q: {**q, "t": round(q["t"] - t, 3), **({"e": round(q["e"] - t, 3)} if "e" in q else {})}
        scene = {**j["scene"], "words": [cut(q) for q in words if t - .05 <= q["t"] < t + secs - .05], "hits": [cut(q) for q in j["scene"].get("hits") or [] if t <= q["t"] < t + secs], **({"voice": j["scene"]["voice"][round(t * 24):round((t + secs) * 24) + 2]} if j["scene"].get("voice") else {}), **({"lands": .05} if n else {}), **_called(j["scene"], t, secs)}
        out.append({**j, "key": j["key"] + "ab"[n], "first": first, "secs": round(secs, 4), "from": round(t, 4), "cut": True, "eye": {**seen, "speaks": _from(seen.get("speaks"), t, secs), **CALL.piece(seen, j["scene"], lambda q: _from(q, t, secs))} if isinstance(seen, dict) else seen, "scene": scene, **({"after": j["key"] + "a"} if n else {})})
    return out


def _seconds(jobs, of, painted, wd):
    """{scene key: a job of its own} where a scene's second pose was painted on the page (flowplan.THEN) and the scene is moved from its own first painting."""
    from whatifs import flowplan as FP
    out, fields = {}, painted.get("fields") or {}; home = {os.path.normpath(os.path.join(wd, str(f["pic"]))): n for n, f in fields.items() if isinstance(f, dict) and f.get("pic")}
    for j in jobs:
        n = home.get(os.path.normpath(j["first"])); then = fields.get(n + FP.THEN) if n else None; path = os.path.join(wd, str(then["pic"])) if isinstance(then, dict) and then.get("pic") else ""
        if path and os.path.isfile(path) and j["secs"] >= 2 * POSE_S: out[j["key"]] = {**j, "key": j["key"] + "t", "first": path, "scene": {**j["scene"], "after": True}}
    return out


def _paired(jobs, seconds, lot):
    """The paintings in the order they are looked at: a second pose right behind its first, and no question parts them."""
    two = [(j, seconds[j["key"]]) for j in jobs if j["key"] in seconds]; one = [j for j in jobs if j["key"] not in seconds]; out = []
    while two or one:
        room = lot - len(out) % lot
        if two and room >= 2: out += two.pop(0)
        elif one: out.append(one.pop(0))
        else: return out      # nothing is left to fill the gap: these scenes are told from one painting
    return out


def _fits(a, b, falls=False):
    """May the second pose follow the first? The reader says it is the same picture one beat later, and everybody stands about where they stood, as large; where somebody falls, they may land elsewhere (flowplan.falls)."""
    if not (isinstance(a, dict) and isinstance(b, dict) and a.get("ok") and b.get("ok") and b.get("same") is True): return False
    there = {h["who"]: h for h in b.get("heads") or []}
    return bool(a.get("heads")) and all(h["who"] in there and .65 < there[h["who"]]["r"] / h["r"] < 1.5 and abs(there[h["who"]]["at"][0] - h["at"][0]) < (.5 if falls else .22) for h in a["heads"])


def _cleaned(j, wd):
    """A painting in which the reader saw the ghost of a painted-out thing gets that piece from another painting of the same place, where one is clean there; else its place stays in the answer and the camera keeps off it."""
    import cv2, glob
    from whatifs import leftover as LO, ownmove as OM
    spot = (j.get("eye") or {}).get("leftover")
    if not spot: return
    try:
        others = [f for f in sorted(glob.glob(os.path.join(wd, "fields", "*.*"))) if f.lower().endswith((".png", ".jpg")) and not os.path.basename(f).startswith(("alive_", "look_", "clean_"))]; got = LO.clean(j["first"], others, spot)
        if not got: log("the ghost of a painted-out thing stays in one painting: the camera keeps off it", "INFO"); return
        j["first"] = LO.laid(j["first"], got, spot, os.path.join(wd, f"fields/clean_{j['key']}.png"), j["eye"].get("heads") or []); im = cv2.imread(j["first"]); j["eye"] = {k: z for k, z in j["eye"].items() if k != "leftover"}
        if im.shape[1] > im.shape[0] and not j["tall"]: cv2.imwrite(os.path.join(wd, j["still"]), cv2.resize(im, (OM.W, OM.H), interpolation=cv2.INTER_AREA))
    except Exception as e: log(f"a leftover in a painting could not be mended ({type(e).__name__}: {scrub(e)[:60]})", "WARN")


def _later(z, t):
    """A mark or a row of faces of one look on the clock of the whole scene."""
    return {**z, "t": round(z["t"] + t, 3)} if isinstance(z, dict) and isinstance(z.get("t"), (int, float)) else [round(z[0] + t, 3), *z[1:]] if isinstance(z, list) and z and isinstance(z[0], (int, float)) else z


def _joined(parts, got, wd, key):
    """The looks of one scene as one clip, each of its own length to the picture; "" while one of them is not home."""
    import subprocess
    from whatifs import ownmove as OM, truecolour as TC
    files = [(got.get(q["key"]) or [""])[0] for q in parts]
    if not all(files): return ""
    if len(files) == 1: return files[0]
    out = os.path.join(wd, "own", f"joined_{key}.mp4"); cut = "".join(f"[{n}:v]{TC.lead(files[n])},trim=end_frame={round(q['secs'] * OM.FPS)},setpts=PTS-STARTPTS[v{n}];" if n < len(parts) - 1 else f"[{n}:v]{TC.lead(files[n])},setpts=PTS-STARTPTS[v{n}];" for n, q in enumerate(parts))
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *[z for f in files for z in ("-i", f)], "-filter_complex", cut + "".join(f"[v{n}]" for n in range(len(parts))) + f"concat=n={len(parts)}:v=1[v]", "-map", "[v]", "-r", str(OM.FPS), "-c:v", "libx264", "-preset", "medium", "-crf", OM.CRF, "-pix_fmt", "yuv420p", *TC.TAGS, out], capture_output=True, text=True, timeout=600)
    if r.returncode: log(f"the looks of one scene could not be joined ({scrub(r.stderr)[:80]})", "WARN"); return ""
    return out


BARE_MOST = 0.1      # so much of a film may be a mere camera over a still painting; more, and our program is broken: such a film is not finished (the desk, 1 January 2027)
TORN_REST_H, FILES_H, TORN_MOST_H = 6, 6, 24      # after OM.VISITS quick tries it is tried again so often; and so long a film waits for a file of the drawing that nobody gives


TORN = "it could not be made of moving scenes"


def stood_a_day(p, why, now):
    """Has this film waited TORN_MOST_H hours for scenes that our own program does not draw? Drawing costs nothing, so it does not hold the next film up for the days a bought thing gets: it steps aside with all it has and is drawn again once a day."""
    from whatifs.core import parse_iso
    since = parse_iso(p.get("own_torn_since")); return bool(TORN in str(why) and p.get("own_torn") and since and (now - since).total_seconds() >= TORN_MOST_H * 3600)


def _bares(known): return [n for n, c in (known.get("views") or {}).items() if c.get("bare")]


def _torn(known, all_): return len(_bares(known)) + int(known.get("lacks") or 0) > BARE_MOST * max(1, all_)


def _card(p, what, line):
    """One card about this film that rings and closes by itself."""
    from whatifs import notify as NT
    try: NT.send("pipeline_stop", line, tier="now", urgent=True, default="the film is tried again by itself", episode=p["id"], dedupe_key=f"pipeline_stop|{what}|{p['id']}")
    except Exception as x: log(f"the card about a film that waits was not sent: {scrub(x)[:120]}", "WARN", p["id"])


def _closed(p, what, why):
    from whatifs import notify as NT
    try: NT.close_key(f"pipeline_stop|{what}|{p['id']}", why)
    except Exception as x: log(f"a card was not closed: {scrub(x)[:120]}", "WARN", p["id"])


def _still(known, names):
    """Which of these views stand still: the barest telling, or no clip at all."""
    have = (known or {}).get("views") or {}; return [n for n in names if n not in have or have[n].get("bare")]


def _other_views(plans, shots, wd, still):
    """{view name: a picture to draw it from anew}: another view of its own painting, else a painting of the same scene or of a scene before it in the same place."""
    from whatifs import badsecond as BAD, paintalive as PA
    V = list(PA.views(plans)); place = lambda i: str((shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}).get("place") or ""); out = {}
    os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
    for i, _j, x in V:
        n = PA.name_of(x)
        if n not in still or n in out: continue
        near = [y for k, _z, y in reversed(V) if PA.name_of(y) not in still and (k == i or k < i and place(i) and place(k) == place(i))]
        for y in [x, *near]:
            try:
                whole = os.path.join(wd, "fields", f"was_{n}.png"); PA.picture(PA.bare(y), wd, whole)
                out[n] = BAD.another_view(_painting(y, wd, whole), os.path.join(wd, "fields", f"other_{n}.png"), tall=(y.get("h") or 0) > (y.get("w") or 1)); break
            except Exception as e: log(f"no other view of a still scene could be had ({type(e).__name__}: {scrub(e)[:80]})", "WARN")
    return out


def _lesson(p, n):
    from whatifs.core import iso, store
    try: store().append("Lessons", [{"ts": iso(), "lesson": f"{n} scene(s) stood still after they were drawn once more in another view: each is kept short and the film goes out", "evidence": str(p["id"])[:80], "applies_to": "drawer"}])
    except Exception as e: log(f"the lesson of a still scene was not written ({type(e).__name__})", "WARN", p["id"])


def _covered(p, script, wd, v, ask, known, how, without):
    """The way out of a film with still scenes (cell COVER_OVER_ON): those alone are drawn once more, from another view, here and for nothing; what then still stands is kept short (known["brief"], paintalive.lay). Never waits."""
    from whatifs import paintalive as PA
    plans = PA.bared(script["painted"]["plans"]); names = [PA.name_of(x) for _i, _j, x in PA.views(plans)]; still = _still(known, names)
    if not p.get("own_covered"):
        p["own_covered"] = True; had = {**known, "views": {n: c for n, c in known["views"].items() if n not in still}}
        try:
            got = order(p, script, wd, v, ask, lambda _inr: False, had=had, here=True, other=_other_views(plans, script["painted"].get("shots") or [], wd, set(still)), without=without, **how)
            known["views"].update(got["views"]); known["lacks"] = got["lacks"]
        except Exception as e: log(f"the still scenes of {p['id']} were not drawn once more ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    known["brief"] = _still(known, names); _keep(p, wd, known)
    if known["brief"]: _lesson(p, len(known["brief"])); log(f"comic film {p['id']}: {len(known['brief'])} scenes still stand: they are kept short and the film goes on", "WARN", p["id"])


def _whole(p, known, all_, covered=None):
    """Is this film made of moving scenes? One that is not gets its still scenes covered (covered, cell COVER_OVER_ON); with the cell off it is no finished film: it waits, its broken scenes are drawn anew at the next visit, and the dashboard says so for as long as it lasts."""
    from whatifs import comicfilm as CF, ownmove as OM
    from whatifs.core import iso, now_utc, parse_iso
    import datetime as dt
    if not _torn(known, all_):
        if p.pop("own_torn", None): _closed(p, "torn", "its scenes move now"); CF._torn_told(but=p["id"])
        p.pop("own_torn_since", None)
        p.pop("own_again", None); return
    from whatifs import badsecond as BAD
    if covered and BAD.on():
        covered()
        for k in ("own_torn", "own_torn_since", "own_again"): p.pop(k, None)
        _closed(p, "torn", "its still scenes are kept short and the film goes on"); return
    bad = len(_bares(known)) + int(known.get("lacks") or 0); n = p["own_torn"] = int(p.get("own_torn") or 0) + 1; p.setdefault("own_torn_since", iso(now_utc())); again = p.setdefault("own_again", {})
    for x in _bares(known): again[x] = int(again.get(x) or 0) + 1
    p["after"] = iso(now_utc() + (dt.timedelta(minutes=OM.REST_MIN) if n < OM.VISITS else dt.timedelta(hours=TORN_REST_H))); CF._keep(p)
    if now_utc() - (parse_iso(p["own_torn_since"]) or now_utc()) < dt.timedelta(hours=TORN_MOST_H): _card(p, "torn", f"The film '{p.get('title') or p['id']}' could not be made of moving scenes: {bad} of its {all_} scenes came out as still pictures. It is not finished and does not go public. Those scenes are drawn again by themselves. If this card still stands after a day, copy it into a chat with a coding assistant.")
    CF._torn_told()
    raise CF.Waits(f"{TORN}: {bad} of its {all_} came out as still pictures, and they are drawn again")


def _files(p, files=None, keep=None):
    """The files of the drawing this film may be drawn without: none, until one could not be had for FILES_H hours. Until then the film waits and nothing of it is drawn: a dead address may make no flat film, and stop no channel for good."""
    from whatifs import comicfilm as CF, ownmove as OM
    from whatifs.core import iso, now_utc, parse_iso
    import datetime as dt
    keep = keep or CF._keep
    gone, now = (files or OM.missing)(), now_utc()
    if not gone:
        if p.pop("own_files_since", None): _closed(p, "files", "the file is there again")
        return []
    since = parse_iso(p.get("own_files_since"))
    if not since: p["own_files_since"] = iso(now); since = now
    if now - since < dt.timedelta(hours=FILES_H):
        p["after"] = iso(now + dt.timedelta(minutes=OM.REST_MIN)); keep(p); raise CF.Waits(f"{', '.join(gone)} for the drawing of its scenes could not be had: nothing is drawn, the next visit asks again")
    what = " and ".join({"own_depth.onnx": "the depth of its pictures", "own_esr.pth": "the sharpness of its pictures"}.get(n, n) for n in gone); keep(p)
    _card(p, "files", f"The film '{p.get('title') or p['id']}' waited {FILES_H} hours for a file our drawing needs ({', '.join(gone)}) and is now drawn without it: {what} is missing, its scenes still move. The next film asks for the file again."); return gone


def order(p, script, wd, v=None, ask=None, fits=None, up=False, had=None, here=False, start=None, draw=None, sleep=None, films=None, without=(), other=None):
    """Every view of this film (up: of this Short, staged for the phone) that has no clip yet gets one of our own: {"views": {view: clip}, "pics": {}, "asked", "lacks": how many are not home yet}."""
    from whatifs import acting as AC, flowplan as FP, lookfirst as LF, ownmove as OM, paintalive as PA, setfilm as SF
    painted = {**script["painted"], "plans": PA.bared(script["painted"].get("plans"))}; out = {"pics": dict((had or {}).get("pics") or {}), "views": dict((had or {}).get("views") or {}), "asked": 0, "why": "", "lands": True, "own": True}
    rows = {r[1]: r for r in (PA.wanted_up(painted["plans"]) if up else PA.wanted(painted)) if r[0] == "view" and r[1] not in out["views"]}; jobs, of = [], {}; os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
    wide = [q if isinstance(q, dict) else q[0] if isinstance(q, list) and len(q) == 1 else None for q in PA.bared(films or [])] if up else []
    wave = _wave(wd, v)
    for i, _j, x in PA.views(painted["plans"]):      # in the film's order: neighbours are told differently
        n = PA.name_of(x)
        if n not in rows or n in of.values(): continue
        key = "v" + hashlib.sha256(n.encode()).hexdigest()[:10]; still = f"fields/alive_{key}.png"; k = x["at"] if up and isinstance(x.get("at"), int) else i
        try:
            act = None; PA.picture(x, wd, os.path.join(wd, still)); first = _painting(x, wd, os.path.join(wd, still))
            if (other or {}).get(n): first = other[n]; shutil.copyfile(first, os.path.join(wd, still))
            elif act := AC.job(script["painted"]["shots"][k] if k < len(script["painted"].get("shots") or []) else None, x, wd, painted.get("fields")): first = act["first"]      # its people act: the empty place, and no look at it
            elif up and first == os.path.join(wd, still) and k < len(wide): first = _painting(wide[k], wd, first) if wide[k] else first      # staged from the wide film's painting: the whole of it is read, never one standing cut
            jobs.append({**({"act": act["act"]} if act else {}), **({"near": True} if k < len(script["painted"].get("shots") or []) and ((script["painted"]["shots"][k] or {}).get("flow") or {}).get("nearer") else {}), "key": key, "first": first, "still": still, "secs": float(x.get("secs") or 0), "tall": bool(up), "scene": scene_of({**script, "painted": {"shots": [script["painted"]["shots"][k]] if k < len(script["painted"].get("shots") or []) else []}}, v, 0, x, wave), **({"again": p["own_again"][n]} if (p.get("own_again") or {}).get(n) else {})}); of[key] = n
        except Exception as e: log(f"a view of {p['id']} could not be made one picture ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    out["asked"] = len(jobs)
    if not jobs: out["lacks"] = len(rows); return out      # job 115 (2): none could be made a picture: they lack like any other scene without a clip
    _looks_back(p, wd); had_eyes = LF._known(wd)
    seen = OM.known(p, jobs); handed = OM._asked(p).get("of") or {}
    seen |= {j["key"] for j in jobs if j["key"] + "a" in handed}      # a split scene was handed over as its looks or poses: their names are its own with a letter
    look = [j for j in jobs if not j.get("act") and (j["key"] not in seen or "own|" + j["key"] in had_eyes)]      # what is kept is read, never asked again; without it a split scene is not split alike
    then = {} if up else _seconds([j for j in look if j["key"] not in seen or "own|" + j["key"] + "t" in had_eyes], of, painted, wd); eyes = LF.places(p, _paired(look, then, LF.OWN_LOT), wd, fits, ask, up)
    from whatifs import calls as CALL; eyes = CALL.heads(eyes, jobs)      # who calls opens his mouth on his own call, and nobody else
    if LF._known(wd) != had_eyes:
        try: SF._store(p, "looked", wd, [LF.FILE])      # paid: kept before anything is drawn or waited for
        except Exception as e: log(f"what was seen in the paintings of {p['id']} was not kept ({type(e).__name__})", "WARN", p["id"])
    for j in jobs: j["eye"] = eyes.get(j["key"]); _cleaned(j, wd)
    views, looks = jobs, {}; then = {k: q for k, q in then.items() if _fits(eyes.get(k), eyes.get(k + "t"), FP.falls(q["scene"].get("does")))}
    if then: looks = {j["key"]: _poses(j, j["eye"], then[j["key"]]["first"], eyes[j["key"] + "t"]) if j["key"] in then else [j] for j in jobs}; jobs = [q for j in views for q in looks[j["key"]]]; log(f"{len(then)} scenes of {p['id']} have a second pose, and the body changes at the beat of its deed", "INFO", p["id"])
    if up: looks = {j["key"]: [j] if j.get("act") else _looks(j, j["eye"], wd) for j in jobs}; jobs = [q for j in views for q in looks[j["key"]]]
    for j in jobs:
        if j["key"] in (p.get("own_plain") or ()): j["plainly"] = True      # what the look over the film called broken stays plainly told at every visit
    more = {k: z for k, z in {"start": start, "draw": draw, "sleep": sleep, "without": without}.items() if z}; got = OM.make(jobs, p, wd, here=here, **more)
    if got and len(got) == len(jobs) and not up and not had and len(jobs) > 12 and not p.get("own_glanced"):      # the one look at the whole film, once: what is broken in it is told plainly
        p["own_glanced"] = True; bad = OM.glance({j["key"]: got[j["key"]][0] for j in jobs if j["key"] in got}, p, wd, ask)
        for j in jobs:
            if j["key"] in bad and (n := (OM._asked(p).get("of") or {}).get(j["key"])): OM._counted(p, os.path.join(wd, "own"), n[1], j, bad[j["key"]])      # K83: its recipe goes last next film
        if bad:
            log(f"{len(bad)} of {len(jobs)} scenes of {p['id']} are told plainly after the look at the whole film", "INFO", p["id"])
            p["own_plain"] = sorted(bad)
            for j in jobs: j["plainly"] = j["key"] in bad
            again = OM.make(jobs, p, wd, here=True, now=True, **more)      # drawn by this job: its machines take one film at a time, and waiting for them used up the time
            for k in bad:
                if k not in again: got.pop(k, None)      # a clip still broken is not laid as one that was looked at and is good: it lacks, and the next visit draws it
            got.update(again)
    if looks:      # one scene, one clip: its looks are joined, and what was marked in them keeps its second
        for g in ("own_marks", "own_faces"):
            if isinstance(p.get(g), dict): p[g] = {j["key"]: [_later(z, q.get("from") or 0.0) for q in looks[j["key"]] for z in p[g].get(q["key"]) or []] for j in views}
        if isinstance(p.get("own_bare"), dict): p["own_bare"] = {j["key"]: any(p["own_bare"].get(q["key"]) for q in looks[j["key"]]) for j in views}
        got = {j["key"]: [_joined(looks[j["key"]], got, wd, j["key"])] for j in views}; jobs = views
    for j in jobs:
        f = (got.get(j["key"]) or [""])[0]; secs = PA.read(f, 2, ours=True)[1] if f else 0
        if not f or not secs: continue
        rel = f"fields/alive_{j['key']}.mp4"; shutil.copyfile(f, os.path.join(wd, rel)); marks = (p.get("own_marks") or {}).get(j["key"]) or []; blow = next((m["t"] for m in marks if isinstance(m, dict) and m.get("kind") in ("blow", "fall", "door") and isinstance(m.get("t"), (int, float))), None)
        out["views"][of[j["key"]]] = {"pic": rel, "still": j["still"], "secs": round(float(secs), 3), "head": 0.0, "by": "own", "deed": "unjudged", **({"bare": True} if (p.get("own_bare") or {}).get(j["key"]) else {}), **({"contact": round(blow, 3)} if blow is not None else {}), **({"marks": marks} if marks else {}), "faces": (p.get("own_faces") or {}).get(j["key"]) or []}
    p.pop("own_marks", None); p.pop("own_faces", None); p.pop("own_bare", None); out["lacks"] = sum(1 for j in jobs if of[j["key"]] not in out["views"]); return out


FACES = "fields/own_faces.json"      # where the heads stand in each clip: too long for the row of a film (a cell of the Sheet), so they lie beside the clips in its archive


def _faced(known, wd):
    """A list read from the film's row gets its faces back from the archive."""
    try:
        with open(os.path.join(wd, FACES), encoding="utf-8") as f: faces = json.load(f)
    except (OSError, ValueError): return known
    for n, c in ((known or {}).get("views") or {}).items():
        if n in faces and not c.get("faces"): c["faces"] = faces[n]
    return known


def _looks_back(p, wd):
    """What an earlier job saw in the paintings and kept, laid over what this disk already holds."""
    from whatifs import lookfirst as LF, setfilm as SF
    try:
        if "looked" not in SF._rows(p): return
        here = LF._known(wd); SF._back(p, wd, "looked")
        if here:
            with open(os.path.join(wd, LF.FILE), "w", encoding="utf-8", newline="\n") as f: json.dump({**here, **LF._known(wd)}, f)
    except Exception as e: log(f"what was seen in the paintings of {p['id']} did not come down ({type(e).__name__})", "WARN", p["id"])


def _keep(p, wd, known):
    from whatifs import lookfirst as LF, setfilm as SF
    names = list(dict.fromkeys(c[k] for g in ("pics", "views") for c in known[g].values() for k in ("pic", "still") if c.get(k))) + [LF.FILE]
    note = {k: z for k, z in known.items() if k != "lacks"}; faces = {n: c["faces"] for n, c in (known.get("views") or {}).items() if c.get("faces")}
    if faces:
        note["views"] = {n: {k: z for k, z in c.items() if k != "faces"} for n, c in known["views"].items()}; os.makedirs(os.path.join(wd, "fields"), exist_ok=True); names.append(FACES)
        with open(os.path.join(wd, FACES), "w", encoding="utf-8", newline="\n") as f: json.dump(faces, f)
    try: SF._store(p, "alive", wd, [z for z in names if os.path.isfile(os.path.join(wd, z))], {"alive": note})
    except Exception as e: log(f"the clips of {p['id']} could not be kept yet ({type(e).__name__})", "WARN", p["id"])


def _before(p, painted, wd):
    """What the film has: its own list, else what an earlier visit, or the film machine in an older month, brought home."""
    from whatifs import paintalive as PA, setfilm as SF
    known = painted.get("alive") if isinstance(painted.get("alive"), dict) else None
    if known is None:
        try: known = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive")
        except ValueError: known = None
    return known if isinstance(known, dict) and (known.get("views") or known.get("pics")) else None


def step(p, script, v, wd, ask=None, files=None, **how):
    """paintalive.step for a film that moves by itself: before its first segment is drawn every view has its clip, and a scene that was painted or told anew gets another. True = the plans were changed. It waits for its own
    machines OM.VISITS visits at most; no film is marked as one that stands still or kept private for want of a bought clip; one whose scenes do not move waits (_whole)."""
    from whatifs import comicfilm as CF, ownmove as OM, paintalive as PA, paintfilm as PF, setfilm as SF
    from whatifs.core import iso, now_utc
    import datetime as dt
    painted = script["painted"]
    if p.get("still") and p.get("still_by") == "clips":      # locked in an older month because bought clips lacked
        for k in ("still", "still_by", "still_sign"): p.pop(k, None)
        CF._keep(p)
    for k in ("alive_held", "alive_brake", "alive_killed", "makers_done"): p.pop(k, None)
    known = _before(p, painted, wd); old = painted.get("alive") if isinstance(painted.get("alive"), dict) else None; all_ = sum(1 for _ in PA.views(painted["plans"]))
    if known and p.get("own_torn"): known = {**known, "views": {n: c for n, c in known["views"].items() if not c.get("bare")}}      # drawn anew
    have = set((known or {}).get("views") or {})
    plans = PA.bared(painted["plans"]); lacks = [n for k, n, *_ in PA.wanted({**painted, "plans": plans}) if k == "view" and n not in have]
    if lacks:
        if old is None: SF._clock(OM.KEEP_MIN)
        without = _files(p, files) if files or not how.get("draw") else []
        PF.fetch_fields(script, wd, p)
        if known: PA._bring(p, wd, known); _faced(known, wd)
        visits = p["own_visits"] = int(p.get("own_visits") or 0) + 1; p["alive_asked"] = True; CF._keep(p)
        known = {**{k: z for k, z in (known or {}).items() if k in ("said", "share")}, **order(p, script, wd, v, ask, lambda inr: CF._fits(p, inr, "pictures"), had=known, here=visits >= OM.VISITS or old is not None, without=without, **how)}
        CF._keep(p)
        if known["lacks"] and old is None and visits < OM.VISITS:
            p["after"] = iso(now_utc() + dt.timedelta(minutes=OM.REST_MIN)); CF._keep(p); raise CF.Waits(f"{known['lacks']} of its {known['asked']} scenes are still being drawn by our own machines: the next visit brings them home")
        if known["lacks"]: log(f"comic film {p['id']}: {known['lacks']} scenes have no clip; the camera moves over their paintings", "WARN", p["id"])
        if not known["lacks"]: p.pop("own_plain", None)      # a clip still to be drawn keeps its plain telling
        p.pop("own_visits", None); known.pop("said", None); _keep(p, wd, known); _whole(p, known, all_, lambda: _covered(p, script, wd, v, ask, known, how, without))
        if old is not None: p["alive_mended"] = True
        elif not known["lacks"]:
            try:
                from whatifs import decided as DEC
                DEC.mark("OWN_MOVE_ON", p["id"])
            except Exception as e: log(f"the mark of our own movement was not kept ({type(e).__name__})", "WARN", p["id"])
        CF._keep(p)
    if known and old is None and not lacks:      # read from the film's row, nothing to draw: its faces lie in the archive
        try: PA._bring(p, wd, known); _faced(known, wd)
        except Exception as e: log(f"the faces of {p['id']} did not come down ({type(e).__name__}): its loud words are placed without them", "WARN", p["id"])
    painted["alive"] = known = known or {"pics": {}, "views": {}, "own": True}
    if painted.get("told_was"):      # a mended scene stays only where it is better than the one it stands for
        from whatifs import oldnew as ON
        ON.settle(p, script, v, wd, known, ask)
    before = json.dumps(painted["plans"], sort_keys=True, default=str); n = PA._place(painted["plans"], known, painted.get("shots") or [])
    if known.get("said") is None: known["said"], known["share"] = n, PA.share(painted["plans"], known); log(f"comic film {p['id']}: {n} of its {all_} views move by our own program", "INFO", p["id"])
    elif before == json.dumps(painted["plans"], sort_keys=True, default=str): return False
    PF._dump(p, script, wd); return True


def phone(p, ups, script, wd, keep, fits, v=None, ask=None, files=None, **how):
    """paintalive.phone for a Short that moves by itself: every view staged upright and moved by our own program from the film's own paintings and its new upright ones. The answer: how much of it moves; what is not home yet
    the next try finds, and the last try draws it here."""
    from whatifs import paintalive as PA, setfilm as SF
    from whatifs import comicfilm as CF
    one = {"id": p["ep"], **({"own_files_since": p["own_files_since"]} if p.get("own_files_since") else {})}; painted = script.get("painted") or {}
    try: without = _files(one, files, lambda _q: None) if files or not how.get("draw") else []
    except CF.Waits as e: p["own_files_since"] = one["own_files_since"]; p["tries"] = max(0, int(p.get("tries") or 0) - 1); keep(); log(f"phone version {p['ep']}: {e}", "WARN", p["ep"]); return 0.0      # under MOVING_LEAST: the Short waits, and the visit is no try of it
    if not one.get("own_files_since"): p.pop("own_files_since", None)
    try: had = json.loads((SF._rows(one).get("alive") or {}).get("json") or "{}").get("alive"); had and SF._back(one, wd, "alive"); had and _faced(had, wd)
    except Exception as e: had = None; log(f"the moving pictures of {p['ep']} did not come down ({type(e).__name__})", "WARN", p["ep"])
    if had and _torn(had, len(ups)): one["own_again"] = {n: int(p.get("tries") or 1) for n in _bares(had)}; had = {**had, "views": {n: c for n, c in had["views"].items() if not c.get("bare")}}      # drawn anew
    try:
        p["alive_asked"] = True; keep()
        known = order(one, {**script, "painted": {**painted, "plans": [[x] for x in ups]}}, wd, v, ask, fits, up=True, had=had, here=int(p.get("tries") or 1) >= 2, films=painted.get("plans"), without=without, **how)
        if known["asked"]: _keep(one, wd, known)
    except Exception as e: log(f"the phone version of {p['ep']} is drawn without clips of its own ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["ep"]); known = had
    from whatifs import badsecond as BAD
    there = lambda got: {n: c for n, c in ((got or {}).get("views") or {}).items() if all(os.path.isfile(os.path.join(wd, c[k])) for k in ("pic", "still"))}
    ones = there(known); names = [PA.name_of(x) for x in ups]; still = _still({"views": ones}, names)
    drawn = bool(_bares({"views": ones})) or int(p.get("tries") or 1) >= 2      # scenes not home at the first try are no still scenes yet
    cover = BAD.on() and drawn and _torn({"views": ones, "lacks": sum(x not in ones for x in still)}, len(ups))
    if cover and not p.get("own_covered"):      # only the still ones, once more, from another view: drawn here, for nothing
        p["own_covered"] = True; keep()
        try:
            had = {**(known or {}), "views": {n: c for n, c in ones.items() if n not in still}}
            got = order(one, {**script, "painted": {**painted, "plans": [[x] for x in ups]}}, wd, v, ask, fits, up=True, had=had, here=True, other=_other_views([[x] for x in ups], [{}] * len(ups), wd, set(still)), without=without, **how)
            ones.update(there(got)); _keep(one, wd, {**got, "views": {**ones, **got["views"]}})
        except Exception as e: log(f"the still scenes of {p['ep']} were not drawn once more ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["ep"])
        still = _still({"views": ones}, names)
    if cover and still: PA.brief([ups], set(still)); _lesson(one, len(still))
    n = PA.lay(ups, {"pics": {}, "views": ones}, retime=False); log(f"phone version {p['ep']}: {n} of its {len(ups)} views move by our own program", "INFO", p["ep"]); bad = len(_bares({"views": ones})); moved = (n - bad) / max(1, len(ups)); return max(moved, PA.MOVING_LEAST) if cover else moved if not _torn({"views": ones}, len(ups)) else min(moved, PA.MOVING_LEAST - .01)      # a covered Short goes out; else a Short of still pictures waits like a film of them
