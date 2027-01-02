"""OUR OWN MOVEMENT (cells OWN_MOVE_ON and MOVERS): every finished painting becomes two to four quick living shots by our own program, for no money, on GitHub's machines. See docs/CURRENT/SYSTEM.md."""
# The owner, 1 January 2027: bought movement is discarded for every film. A bought clip was ordered, looked at, refused and ordered again; here nothing is ordered. THE WAY OF A SCENE:
# 1. lookfirst.places asks the one look at the paintings where heads, mouths, hands and hanging things are and which telling fits (recipes.ORDER). No answer, or one nobody can read: recipes.plain.
# 2. recipes.plan makes the shots out of it by code. The same scene gives the same plan: no clock, no chance.
# 3. ownmove.yml draws them, MACHINES machines side by side (wholemove.draw); each scene is kept in Drive the moment it is done, so a machine that dies loses only what is in its hands.
# 4. check() is the only judge of a clip: code, on the machine that drew it. Its no is a plainer telling of the same painting, drawn there and then; it is never an order and never a refusal.
# 5. One look at the whole film in small pictures (glance); what it names is told plainly, once.
# A film waits for its own set for VISITS visits at most; what is not home then is drawn by the film's job itself. So no film stands still, is held or stays private for want of a bought clip.
# 6. But one in which more than one scene in ten has only the barest telling (a camera over a still painting: our program broke) is not finished: it waits, those scenes are drawn anew, and the dashboard says so (ownfilm._whole).
from __future__ import annotations
import hashlib, json, math, os, re, shutil, subprocess, sys, time

from whatifs.core import S, WORK, log, scrub

MACHINES = 6                       # ownmove.yml's machines: film one's 80 machine minutes are a quarter of an hour on them
AT_ONCE, ONE_MOST_S = 4, 1500      # so many scenes one machine draws side by side, each in a process of its own; and where a drawing is hanging
KEEP_MIN, POLL_S = 25, 30          # what the film's job must still have after the wait: the film itself is drawn then
VISITS, REST_MIN = 3, 20           # so many visits a film waits for its set, and the minutes between two of them
HERE_MOST = 8                      # so few scenes are drawn by the film's own job when the machines did not bring them; on the last visit all of them
W, H, FPS = 1920, 1080, 24
MORE_S = 0.08                      # a clip is two pictures longer than its scene: the cut never shows a held picture
STAND_MOST_S, JUMP, BLACK = 3.0, 40.0, 9.0      # check(): nothing stands longer; one picture to the next changes by less, in mean grey levels, where no cut, blow or flash is planned; and darker than this for long is no picture
BODY_MOST_S, MOVED = 4.0, 9.0       # so long nobody may stand in a scene that has somebody, the camera's own way taken out of the pictures first (a drift over a held pose is a still being zoomed); and from so many grey levels on a hundredth of the picture counts as moved
NOBODY = "nobody in it moves"
CRF = "17"
STOOD = 7.0                        # one pixel in a hundred must change by so many grey levels within STAND_MOST_S, or nothing moves there (the coder's own noise is about three)
FILE = "own_ask"                   # the record of what was handed to the machines, and its archive


def _cell(name, low, high, other):
    try: return max(low, min(high, int(float(S(name)))))
    except (TypeError, ValueError, KeyError): return other


def on():
    try: return bool(S("OWN_MOVE_ON", bool))
    except Exception: return False


def wait_most(): return _cell("OWN_MOVE_WAIT_MIN", 0, 50, 40)


def can(j):
    """"whole" for every scene with a painting, while the switch is on: our own movement refuses nothing."""
    return "whole" if on() and j.get("first") else ""


def share(jobs): return sum(bool(can(j)) for j in jobs) / len(jobs) if jobs else 0.0


# ------------------------------------------------------------------ a scene as it is handed over
def _pic(path, folder):
    """The painting as the machines read it, once however many scenes show it: {folder}/p_....jpg."""
    import cv2
    with open(path, "rb") as f: n = "p_" + hashlib.sha256(f.read()).hexdigest()[:12] + ".jpg"
    to = os.path.join(folder, n)
    if not os.path.isfile(to):
        im = cv2.imread(path)
        if im is None: raise ValueError("no painting")
        cv2.imwrite(to, im, [cv2.IMWRITE_JPEG_QUALITY, 96, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    return n


def sign(j):
    """The painting, its seconds and its telling as one mark: painted or told anew, it is drawn anew; else what lies at home stays, whatever our program has become since."""
    with open(j["first"], "rb") as f: h = hashlib.sha256(f.read())
    h.update(json.dumps([round(float(j["secs"]), 3), bool(j.get("tall")), {k: v for k, v in (j.get("scene") or {}).items() if k not in ("n", "view")} or j.get("scene"), bool(j.get("plainly")), *([j["again"]] if j.get("again") else []), *([_acts(j)] if j.get("act") else []), *(["near"] if j.get("near") else [])], sort_keys=True, default=str).encode()); return h.hexdigest()[:14]


def _acts(j):
    from whatifs import acting as AC
    return AC.sign(j["act"])


def nearer(plan):
    """A scene in which something did not fit together is told near: the whole time at the one person's head and shoulders, where neither the place nor the sides are seen (facts.near_in)."""
    h = max(plan.get("heads") or [], key=lambda q: q.get("r") or 0, default=None)
    for s in plan.get("shots") or []:
        for c in s["cam"]:
            c[3] = max(float(c[3]), min(2.6, max(1.8, .17 / max(.03, float(h["r"]))) if h else 1.8)); e = .5 / c[3]
            if h: c[1], c[2] = h["at"][0], h["at"][1] + .8 * h["r"]
            c[1], c[2] = min(1 - e, max(e, c[1])), min(1 - e, max(e, c[2]))


def found_heads(path):
    """Our people's heads found by code in a painting ({"who", "at", "r"}), for a look that names none: no view cuts them either."""
    import cv2
    from whatifs import facewhole as FW
    try: im = cv2.imread(path); return [{"who": f"head {i}", "at": [q[0], q[1]], "r": q[2]} for i, q in enumerate(FW.rounds(im), 1)] if im is not None else []
    except Exception as e: log(f"no heads were looked for in a painting ({type(e).__name__})", "WARN"); return []


def loud(wave, rate, t0, secs):
    """The loudness of the voice over this stretch as a digit for each 24th of a second, 0 = silent, 9 = as loud as it gets: mouths open by it (recipes, clock "said")."""
    import numpy as np
    x = np.abs(np.asarray(wave, np.float32)); x = x if x.ndim == 1 else x.mean(1); n = max(1, rate // 24); x = x[:len(x) // n * n].reshape(-1, n).mean(1)
    if not len(x) or not x.max() > 1e-4: return ""
    top = float(np.percentile(x[x > .05 * x.max()], 92)); a = int(round(t0 * 24)); return "".join(str(int(min(9, max(0, 9 * (v / top) ** .8)))) for v in x[max(0, a):a + int(secs * 24) + 2])


POSE_Z = 1.7      # a body that changes its pose is seen whole
HARD_S = .3       # so long after the cut to a second pose nothing shakes


def _same_view(a, b):
    """The second painting of a view comes at the beat of the deed: the picture before it is seen from the very same place, so that only the people change and not the camera."""
    from whatifs import recipes as R
    asp = H / W if b.get("tall") else W / H; near = lambda c: [c[0], c[1], c[2], min(c[3], POSE_Z), *c[4:]]; b["shots"][0]["cam"] = [R._clamp_cam_key(near(c), asp, POSE_Z) for c in b["shots"][0]["cam"]]; k = b["shots"][0]["cam"][0]; prev = a["shots"][-2]["cam"][-1] if len(a["shots"]) > 1 else None; ok = lambda c: not any(R._cut_heads_count(c, [*(p.get("heads") or [])], asp) for p in (a, b)) and (prev is None or R._differs(prev, c)) and R.caller_in(a, -1, c) and R.caller_in(b, 0, c)
    spots = [(k[1], k[2]), *((h["at"][0], min(.95, h["at"][1] + .1)) for h in sorted(b.get("heads") or [], key=lambda h: -h["r"])), (.5, .5)]
    k = next((c for m in (1.0, .9, .8, .7, .6, 1.15) for x, y in spots for dx in (0, -.05, .05, -.1, .1) for c in [R._clamp_cam_key([0, x + dx, y, max(1.0, k[3] * m), 0, "lin"], asp, POSE_Z)] if ok(c)), None)
    if k is None: return False
    n = a["secs"] - a["shots"][-1]["at"]; z = k[3] * math.exp(-.1 * n)
    c = next((c for q in (z, k[3] / 1.05, k[3]) for c in [R._clamp_cam_key([0.0, k[1], k[2], max(1.0, q), 0.0, "io"], asp, POSE_Z)] if ok(c)), [0.0, *k[1:5], "io"]); a["shots"][-1]["cam"] = [c, [1.0, *k[1:5], "lin"]]; b["shots"][0]["cam"][0] = [0.0, *k[1:5], "io"]; b["shots"][0]["whip"] = 0
    s = b["shots"][0]; s["hits"], s["rumble"], s["fx"] = [h for h in s["hits"] if h[0] > HARD_S], [q for q in s.get("rumble") or [] if q[0] > HARD_S], [f for f in s.get("fx") or [] if f.get("k") != "ring"]      # 2 Jan 2027: a straight cut, no shake and no ring: the new pose itself is the blow
    return True


def _scene_key(j): return j["key"][:-1] if j.get("cut") else j["key"]      # the looks and poses of one scene are one scene


def planned(jobs, folder, fid=""):
    """{scene key: its plan} for these scenes in film order; each holds the painting's file in `folder`. A scene whose telling breaks gets the plain one; only a painting nobody can open gets none."""
    from whatifs import firsttry as FT, recipes as R
    out, last, ways, row, great = {}, [], [], [], None
    for j in jobs:
        try:
            if j.get("act"):      # 2 Jan 2027: its people act (acting.draw): the empty place and the pages of their drawings
                out[j["key"]] = {"pic": _pic(j["first"], folder), "act": [{**a, "page": _pic(a["page"], folder)} for a in j["act"]], "secs": round(float(j["secs"]) + MORE_S, 3), "tall": bool(j.get("tall")), "scene": j["key"], "recipe": "act", "shots": [], "heads": found_heads(j["first"]), **({"near": True} if j.get("near") else {}), **({"plainly": True} if j.get("plainly") else {})}; continue
            pic = _pic(j["first"], folder); sc = {**(j.get("scene") or {}), "scene": j["key"], "pic": pic, "secs": round(float(j["secs"]) + MORE_S, 3), "tall": bool(j.get("tall")), **({"after_great": True} if great not in (None, _scene_key(j)) else {})}; wide = _wide(os.path.join(folder, pic)); sc.update(pic_w=SHARPER * wide, image=os.path.join(folder, pic), dull=FT.dull(FT.scene_kind(sc), fid))
            if not (j.get("eye") or {}).get("heads") and not sc.get("heads"): sc["heads"] = found_heads(sc["image"])
            try: plan = R.plan(sc, None if j.get("plainly") else j.get("eye"), last, ways, row)
            except Exception as e: log(f"a scene's telling could not be planned ({type(e).__name__}: {scrub(e)[:80]}): it gets the plain one", "WARN"); plan = R.plan(sc, None, last, ways, row)
            if j.get("near"): nearer(plan)
            plan.update(pic=pic, pic2=plan.get("pic2") or None, secs=sc["secs"], tall=sc["tall"], scene=j["key"], **({"cut": True} if j.get("cut") else {})); unlit(plan, (j.get("eye") or {}).get("lights")); (j.get("eye") or {}).get("leftover") and kept_off(plan, j["eye"]["leftover"]); mended(plan, wide); _L = lines(os.path.join(folder, pic)); steady(plan, _L); from whatifs import moverules as MR; MR.apply_all(plan, j.get("eye"), _L); R.calls_seen(plan)      # the mends above move the camera too
            if j.get("after") in out: plan["same_view"] = _same_view(out[j["after"]], plan)
            row = [*row, *(R.shot_look(s, plan.get("heads") or [], H / W if plan["tall"] else W / H, sc.get("view")) for s in plan["shots"])][-4:]; ways = [R.cam_direction(s["cam"]) for s in plan["shots"]][-2:]; last = (last + [plan.get("recipe") or ""])[-2:]
            great = _scene_key(j) if sc.get("power") == "great" else None if great != _scene_key(j) else great      # right after the greatest moment one picture stands
            out[j["key"]] = plan
        except Exception as e: log(f"a painting could not be handed to our own movement ({type(e).__name__}: {scrub(e)[:80]})", "WARN")
    return out


# What film one's own desk saw most in its 57 scenes, tried on its 279 shots before it may change anything (1 Jan 2027). Nothing here stops a scene: a shot is mended or stays.
BODY = ("turn", "nod", "pull", "size", "flat", "bend", "draw")      # acts of a body or a thing; "wave" is hair, cloth and water, and rain, light and the camera are none: they hide that nobody acts
COARSE, NEAR_S = 3.2, 2.5          # so many pixels of the screen for one of the painting at most (nine in ten of film one's shots stand under it; its paintings are 1672 wide); only a face may come nearer, and for so long
SHARPER = 2                        # the sharpener makes a painting so many times as wide before the camera comes near
BIG, HUGE = .28, .45               # a head of this half height (parts of the picture's) stands nearly still: it turns by BIG_DEG at most, a huge one by HUGE_DEG, and no hand pulls inside it
BIG_DEG, HUGE_DEG = 6.0, 4.0


def _wide(path):
    import cv2
    im = cv2.imread(path); return im.shape[1] if im is not None else 2752


def unlit(plan, lights=None):
    """No glow of ours lies on somebody's face like a lamp under the skin, unless the reader saw a light there (shining eyes, a crown)."""
    for s in plan.get("shots") or []:
        if s.get("fx"): s["fx"] = [e for e in s["fx"] if e.get("k") != "glow" or not e.get("at") or not any(math.hypot(e["at"][0] - q["at"][0], (e["at"][1] - q["at"][1]) * (16 / 9 if plan.get("tall") else 9 / 16)) < q["r"] for q in plan.get("heads") or []) or any(isinstance(z, (list, tuple)) and len(z) > 2 and abs(z[0] - e["at"][0]) + abs(z[1] - e["at"][1]) < .02 for z in lights or [])]


def kept_off(plan, spot):
    """The camera keeps off a place where a thing was badly painted out (leftover.py) and no clean piece was found: each shot goes aside or nearer by as little as will do, its people stay whole. What cannot be kept off stays as it is."""
    from whatifs import recipes as R
    asp = H / W if plan.get("tall") else W / H; heads = plan.get("heads") or []; x, y, r = spot; left = 0
    seen = lambda k: abs(x - k[1]) < .5 / k[3] + r and abs(y - k[2]) < .5 / k[3] + r * asp; state = lambda k: [R._head_state(k[1], k[2], k[3], h, asp)[0] for h in heads]
    for s in plan.get("shots") or []:
        cam = s["cam"]
        if not any(seen(k) for k in cam): continue
        was = [state(k) for k in cam]; best = None
        for need in (lambda a, b: all(q == "whole" for q, p in zip(b, a) if p == "whole"), lambda a, b: "whole" in b or "whole" not in a):      # everybody, else at least somebody
            for m in (1.0, 1.12, 1.25, 1.45, 1.7, 2.0, 2.4):
                for dx in (0, .03, -.03, .06, -.06, .1, -.1, .15, -.15, .22, -.22, .3, -.3, .4, -.4):
                    for dy in (0, .04, -.04, .09, -.09, .16, -.16, .25, -.25):
                        cost = abs(dx) + abs(dy) + .5 * (m - 1)
                        if best and cost >= best[0]: continue
                        c = [[k[0], min(1 - .5 / z, max(.5 / z, k[1] + dx)), min(1 - .5 / z, max(.5 / z, k[2] + dy)), z, *k[4:]] for k in cam for z in [min(2.9, k[3] * m) if m > 1 else k[3]]]
                        if any(seen(k) for k in c) or any(R._cut_heads_count(k, heads, asp) for k in c) or not all(need(a, state(k)) for a, k in zip(was, c)): continue
                        best = (cost, c)
            if best: break
        if best: s["cam"] = [[k[0], *(round(v, 4) for v in k[1:4]), *k[4:]] for k in best[1]]
        else: left += 1
    plan["leftover"] = left


BOW, LINE_S, STILLEST = 7.0, .07, .4    # a straight edge (wall, beam, chimney, crate) bends by so many pixels of a 1920 wide screen at most; an edge is as long as this part of the picture's width; no act keeps less than this share


def lines(path):
    """The long straight edges of a painting: [[x0, y0, x1, y1]], all in parts of its WIDTH."""
    import cv2, numpy as np
    im = cv2.imread(path, 0)
    if im is None: return []
    k = 960 / im.shape[1]; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); got = cv2.HoughLinesP(cv2.Canny(cv2.GaussianBlur(im, (0, 0), 1), 60, 160), 1, np.pi / 360, 60, minLineLength=int(LINE_S * 960), maxLineGap=5)
    return [[float(v) / 960 for v in q] for q in (got.reshape(-1, 4) if got is not None else [])][:200]


def steady(plan, L):
    """A wall beside a moving body stays straight: where an act's soft rim runs over a long straight edge in view, the act reaches less far and, if it must, is smaller. How many acts were held is in plan["steadied"]."""
    asp = H / W if plan.get("tall") else W / H; S_ = plan.get("shots") or []; held = 0; heads = plan.get("heads") or []
    L = [[(q[0] + (q[2] - q[0]) * i / 8, q[1] + (q[3] - q[1]) * i / 8) for i in range(9)] for q in L]; L = [q for q in L if not any(math.hypot(q[4][0] - h["at"][0], q[4][1] - h["at"][1] / asp) < h["r"] * 1.1 for h in heads)]
    def edge(a):      # a thing the painting's own edge cuts is never bent or pulled
        if a.get("head") or a.get("k") not in ("turn", "pull", "size") or not a.get("at") or not a.get("r"): return False
        rx, ry = a["r"] if isinstance(a["r"], (list, tuple)) else (a["r"], a["r"]); c = a.get("core", .55); x, y = a["at"][0], a["at"][1] / asp
        return x - rx * c < 0 or x + rx * c > 1 or y - ry * c < 0 or y + ry * c > 1 / asp
    for s in S_:
        if s.get("acts"): s["acts"] = [a for a in s["acts"] if not edge(a)]
        z = max(float(c[3]) for c in s["cam"]); x, y = (s["cam"][0][1] + s["cam"][-1][1]) / 2, (s["cam"][0][2] + s["cam"][-1][2]) / 2 / asp; near = [q for q in L if abs(q[4][0] - x) < .6 / z and abs(q[4][1] - y) < .6 / z / asp]
        for a in s.get("acts") or []:
            if a.get("k") not in ("turn", "pull", "size") or not a.get("at") or not near: continue
            def bow():      # the most any edge leaves its own straight line, on the screen
                r = a["r"]; rx, ry = r if isinstance(r, (list, tuple)) else (r, r); ax, ay, c = a["at"][0], a["at"][1] / asp, a.get("core", .55); px, py = a.get("pin", a["at"])[0], a.get("pin", a["at"])[1] / asp; worst = 0.0
                for q in near:
                    D = []
                    for u, v in q:
                        e = min(1.0, max(0.0, (math.hypot((u - ax) / rx, (v - ay) / ry) - c) / (1 - c))); w = 1 - e * e * (3 - 2 * e)
                        if a["k"] == "turn": t = math.radians(a["deg"]); D.append((-t * (v - py) * w, t * (u - px) * w))
                        elif a["k"] == "pull": D.append((a["d"][0] * w, a["d"][1] / asp * w))
                        else: D.append((a["s"] * (u - ax) * w, a["s"] * (v - ay) * w))
                    gx, gy = q[8][0] - q[0][0], q[8][1] - q[0][1]; g = math.hypot(gx, gy) or 1.0; O = [(d[0] * -gy + d[1] * gx) / g for d in D]; worst = max([worst] + [abs(O[i] - (O[0] + (O[8] - O[0]) * i / 8)) for i in range(9)])
                return worst * z * 1920
            b = bow()
            if b <= BOW: continue
            held += 1
            if a.get("head"):      # its own head stays whole in the stiff middle; the soft rim round it is narrower
                r = a["r"]; rx, ry = r if isinstance(r, (list, tuple)) else (r, r); hx, hy, hr = a["head"]; far = max(math.hypot((hx + hr * math.cos(t) - a["at"][0]) / rx, ((hy / asp + hr * math.sin(t)) - a["at"][1] / asp) / ry) for t in (k * math.pi / 12 for k in range(24))); f = min(1.0, max(.5, far / .76))
                if f < 1: a["r"] = [round(rx * f, 4), round(ry * f, 4)]; a["core"] = round(max(a.get("core", .55), min(.76, far / f)), 3); b = bow()
            share = max(STILLEST, min(1.0, BOW / b)) if b > BOW else 1.0
            if a["k"] == "turn": a["deg"] = round(a["deg"] * share, 2)
            elif a["k"] == "pull": a["d"] = [round(v * share, 5) for v in a["d"]]
            else: a["s"] = round(a["s"] * share, 4)
    plan["steadied"] = held


def mended(plan, wide):
    """The plan with each shot's commonest faults mended (numbers above); how many shots were touched is in plan["mended"]."""
    S_ = plan.get("shots") or []; tall = plan.get("tall"); w, asp = (H, H / W) if tall else (W, W / H); touched = 0
    for i, s in enumerate(S_):
        try:
            was = json.dumps(s, sort_keys=True); cam = s.get("cam") or []; end = float(S_[i + 1]["at"]) if i + 1 < len(S_) else float(plan["secs"]); secs = end - float(s.get("at") or 0)
            if not cam: continue
            x, y, z = (float(v) for v in cam[-1][1:4]); z = max(float(c[3]) for c in cam); inside = [q for q in plan.get("heads") or [] if abs(q["at"][0] - x) < .5 / z and abs(q["at"][1] - y) < .5 / z]; face = max(inside, key=lambda q: q["r"], default=None); half = face["r"] * z * asp if face else 0
            most = wide * COARSE / w
            if z > most and (not tall or plan.get("cut")) and not (half > .16 and secs <= NEAR_S): s["cam"] = [[*c[:3], min(float(c[3]), max(1.0, most)), *c[4:]] for c in cam]; half *= max(1.0, most) / z
            if face and half > BIG:
                cap = HUGE_DEG if half > HUGE else BIG_DEG; fx, fy, r = *face["at"], face["r"]; keep = []
                for a in s.get("acts") or []:
                    at = a.get("at") or a.get("head") or [9, 9]; on = math.hypot(at[0] - fx, (at[1] - fy) * .5625) < r
                    if on and a.get("k") == "pull" and not a.get("head"): continue      # a whole body that takes its head along is no hand in a face
                    keep.append({**a, "deg": math.copysign(min(abs(float(a["deg"])), cap), float(a["deg"]))} if on and a.get("deg") is not None else a)
                s["acts"] = keep
            touched += json.dumps(s, sort_keys=True) != was
        except Exception as e: log(f"a shot stays as it was told ({type(e).__name__}: {scrub(e)[:60]})", "WARN")
    plan["mended"] = touched; return plan


def faces(plan, step=.25):
    """[[second, [[x0, y0, x1, y1], ...]]]: where the heads stand in the finished clip, parts of its picture, so that no letter of ours ever lies on one (wordplace). An upright picture's are found by eye of the code alone."""
    from whatifs import paintmove as PM
    out, S_ = [], plan.get("shots") or []
    if plan.get("tall"): return out
    for i, s in enumerate(S_):
        try:
            t0 = float(s.get("at") or 0); secs = max(.1, (float(S_[i + 1]["at"]) if i + 1 < len(S_) else float(plan["secs"])) - t0); n = max(2, math.ceil(secs / step) + 1)
            for k in range(n):
                u = k / (n - 1); v = PM.view({"cam": s["cam"], "par": 0}, u, 0.0, 0, W / H); B = []
                for q in plan.get("heads") or []:
                    x, y, r = (q["at"][0] - v["cx"]) * v["z"] + .5, (q["at"][1] * H / W - v["cy"]) * v["z"] * W / H + .5, q["r"] * v["z"] * 1.15
                    b = [x - r, y - r * W / H, x + r, y + r * W / H]
                    if b[2] > 0 and b[0] < 1 and b[3] > 0 and b[1] < 1: B.append([round(c, 3) for c in b])
                out.append([round(t0 + u * secs, 3), B])
        except Exception: continue
    return out


# ------------------------------------------------------------------ the film's side
def _asked(p):
    from whatifs import setfilm as SF
    try: return json.loads((SF._rows(p).get(FILE) or {}).get("json") or "{}")
    except ValueError: return {}


def known(p, jobs):
    """The scenes among these that were handed over at an earlier visit and are still the same: nobody is asked about them again."""
    of = _asked(p).get("of") or {}; return {j["key"] for j in jobs if (of.get(j["key"]) or [""])[0] == sign(j)}


def make(jobs, p, wd, ask=None, start=None, sleep=time.sleep, clock=time.time, here=False, draw=None, without=(), now=False):
    """{scene key: [its clip]} for these scenes, in film order: [{"key", "first": its painting, "secs", "tall", "scene", "eye"}]. What is handed over and not home in time is found by the next visit; here = the rest is
    drawn by this very job, so that nothing is left out; now = this job draws at once, no machine is started or waited for. Never raises for a scene."""
    from whatifs import builds as BLD, setfilm as SF, shorts2 as SH
    if not on() or not jobs: return {}
    d = os.path.join(wd, "own"); os.makedirs(d, exist_ok=True); note = _asked(p); of = dict(note.get("of") or {}); signs = {}
    for j in jobs:
        try: signs[j["key"]] = sign(j)
        except OSError as e: log(f"a painting of {p['id']} is not there ({type(e).__name__})", "WARN", p["id"])
    new = [j for j in jobs if j["key"] in signs and (of.get(j["key"]) or [""])[0] != signs[j["key"]]]; plans = planned([j for j in jobs if j["key"] in signs], d, p["id"]) if new else {}
    for j in new:
        if j["key"] not in plans: continue
        n = "own_" + hashlib.sha256((signs[j["key"]] + json.dumps(plans[j["key"]], sort_keys=True)).encode()).hexdigest()[:14]; of[j["key"]] = [signs[j["key"]], n]
        with open(os.path.join(d, n + ".json"), "w", encoding="utf-8", newline="\n") as f: json.dump(plans[j["key"]], f)
    names = {j["key"]: of[j["key"]][1] for j in jobs if (of.get(j["key"]) or [""])[0] == signs.get(j["key"], "-")}; rows = SF._rows(p); todo = sorted({n for n in names.values() if n not in rows})
    if todo and any(not os.path.isfile(os.path.join(d, n + ".json")) for n in todo): SF._back(p, wd, FILE)      # handed over by an earlier visit: its plans and paintings come down
    if todo:
        told = [json.load(open(os.path.join(d, n + ".json"), encoding="utf-8")) for n in todo if os.path.isfile(os.path.join(d, n + ".json"))]; pics = {q["pic"] for q in told} | {a["page"] for q in told for a in q.get("act") or []}
        try:
            SF._store(p, FILE, wd, [f"own/{n}" for n in [*(x + ".json" for x in todo), *sorted(pics)]], {"names": todo, "of": of, **({"without": list(without)} if without else {})})
            if not now and not (start or (lambda: BLD.dispatch("ownmove.yml", {"film": p["id"]})))(): raise RuntimeError("its machines did not start")
        except Exception as e: log(f"the machines of our own movement did not take {len(todo)} scenes of {p['id']} ({scrub(e)[:100]})", "WARN", p["id"]); here = here or len(todo) <= HERE_MOST; todo = [] if here else todo
    t0, open_ = clock(), {n for n in names.values() if n not in rows}; wait = bool(todo) and not now
    while open_ and wait:
        rows = SF._rows(p); open_ -= set(rows); left = SH.time_left_min()
        if not open_ or clock() - t0 > wait_most() * 60 or (left is not None and left < KEEP_MIN): break
        sleep(POLL_S)
    if open_ and (now or here or len(open_) <= HERE_MOST): _here(p, wd, sorted(open_), draw, without); rows = SF._rows(p)
    out = {}
    for key, n in names.items():
        try:
            got = json.loads((rows.get(n) or {}).get("json") or "{}"); f = os.path.join(d, n + ".mp4")
            if got.get("file") and not os.path.isfile(f): SF._back(p, wd, n)
            if got.get("plain"): _counted(p, d, n, next(j for j in jobs if j["key"] == key), got["plain"])
            if os.path.isfile(f) and os.path.getsize(f) > 0: out[key] = [f]; p.setdefault("own_marks", {})[key] = got.get("marks") or []; p.setdefault("own_faces", {})[key] = got.get("faces") or []; p.setdefault("own_bare", {})[key] = bool(got.get("bare"))
        except Exception as e: log(f"a moved scene of {p['id']} did not come home ({type(e).__name__})", "WARN", p["id"])
    log(f"our own movement of {p['id']}: {len(out)} of {len(jobs)} scenes are home", "INFO" if len(out) == len(jobs) else "WARN", p["id"]); return out


def _counted(p, d, name, job, why):
    """K83: what a look said of a moved scene goes to the book with the recipe its plan used."""
    from whatifs import firsttry as FT
    try:
        with open(os.path.join(d, name + ".json"), encoding="utf-8") as f: recipe = json.load(f).get("recipe")
    except (OSError, ValueError): return
    FT.moved(p["id"], job["key"], recipe, FT.scene_kind(job.get("scene")), why)


def _here(p, wd, names, draw=None, without=()):
    """The film's own job draws what the machines did not bring."""
    from whatifs import shorts2 as SH
    d = os.path.join(wd, "own"); log(f"{len(names)} scenes of {p['id']} are drawn by its own job", "INFO", p["id"])
    if draw is None and (gone := set(missing()) - set(without)): log(f"nothing is drawn without {', '.join(sorted(gone))}: {len(names)} scenes of {p['id']} wait", "WARN", p["id"]); return
    for at in range(0, len(names), AT_ONCE):
        left = SH.time_left_min()
        if left is not None and left < KEEP_MIN: log(f"no time is left to draw {len(names) - at} scenes of {p['id']} here", "WARN", p["id"]); return
        _kept(p, wd, (draw or drawn)(d, names[at:at + AT_ONCE]))


def _kept(p, wd, got):
    from whatifs import setfilm as SF
    made = 0
    for n, rep in got:
        if not os.path.isfile(os.path.join(wd, "own", n + ".mp4")): continue
        strip = [f"own/{n}.jpg"] if os.path.isfile(os.path.join(wd, "own", n + ".jpg")) else []
        SF._store(p, n, wd, [f"own/{n}.mp4", *strip], {"file": n + ".mp4", "s": rep.get("draw_s"), "marks": rep.get("marks") or [], **({"faces": rep["faces"]} if rep.get("faces") else {}), **({"plain": rep["plain"][:80]} if rep.get("plain") else {}), **({"bare": True} if rep.get("bare") else {}), **({"without": rep["without"]} if rep.get("without") else {})}); made += 1
    return made


# ------------------------------------------------------------------ a machine's side
def shares(names, k):
    """Machine k's scenes: every one in turn, the same on every start."""
    return sorted(names)[k::MACHINES]


def _short(ep):
    """A Short whose scenes were handed over (its own record holds them), while the engine runs; None for anything else."""
    from whatifs import manage as MG, setfilm as SF
    return {"id": ep} if re.fullmatch(r"[A-Za-z0-9_-]{3,40}", str(ep or "")) and not MG.paused() and FILE in SF._rows({"id": ep}) else None


def part(film, k, draw=None, now=None):
    """Machine k's share, then what the others have not begun, each scene kept as it is done; what is kept is not drawn again. (ownmove.yml)"""
    from whatifs import setfilm as SF, stagejob as SJ
    from whatifs.core import now_utc
    p, why = SJ._film(film, now or now_utc())
    if not p: p = _short(film)
    if not p: log(f"own movement: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_own{k}"); os.makedirs(wd, exist_ok=True); ask = SF._back(p, wd, FILE).get(FILE) or {}; names = ask.get("names") or []; made = 0; d = os.path.join(wd, "own"); mine = shares(names, k)
    if [n for n in mine if n not in SF._rows(p)] and draw is None and (gone := set(missing()) - set(ask.get("without") or [])):      # a scene without depth or sharpness is no scene of ours: the film waits (ownfilm._files)
        log(f"own movement: {', '.join(sorted(gone))} could not be had: machine {k} draws nothing of {p['id']}", "WARN", p["id"]); return {"ok": False, "made": 0, "failed": len(mine)}
    for at in range(0, len(mine), AT_ONCE):
        have = SF._rows(p); lot = [n for n in mine[at:at + AT_ONCE] if n not in have]
        try: made += _kept(p, wd, (draw or drawn)(d, lot)) if lot else 0
        except Exception as e: log(f"own movement: a lot of {p['id']} was not finished ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p["id"])
    have = SF._rows(p); bad = len([n for n in mine if n not in have]); log(f"own movement: {p['id']} machine {k}: {made} scenes drawn, {bad} failed", "INFO", p["id"]); return {"ok": not bad, "made": made, "failed": bad}


def drawn(d, names, env=None):
    """These scenes side by side, each in a process of its own, so that one that hangs or breaks takes no other with it: (name, its report) as each is done. One that breaks is drawn once more in the barest way, here."""
    e = {**os.environ, "OMP_NUM_THREADS": "1", "OWN_WEIGHTS": _home(), **(env or {})}; t0 = time.time()
    on_ = {n: subprocess.Popen([sys.executable, "-m", "whatifs.ownmove", d, n], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) for n in names}
    for n, q in on_.items():
        try: err = q.communicate(timeout=max(1.0, ONE_MOST_S - (time.time() - t0)))[1]
        except subprocess.TimeoutExpired: q.kill(); err = (q.communicate()[1] or "") + "\nit hung"
        f = os.path.join(d, n + ".report.json")
        if q.returncode != 0 or not os.path.isfile(f):
            log(f"own movement: a drawing broke ({scrub((err or '?').strip().splitlines()[-1:])[:120]}): the barest telling stands in", "WARN")
            try: yield n, one(d, n, barest=True)
            except Exception as x: log(f"own movement: a scene could not be drawn at all ({type(x).__name__})", "WARN")
            continue
        with open(f, encoding="utf-8") as h: yield n, json.load(h)


def one(d, n, barest=False, draw=None):
    """One scene whole: drawn, checked by code, told plainly where that says no, made small, with eight small pictures of it beside (glance)."""
    from whatifs import recipes as R
    t0 = time.time(); plan = json.load(open(os.path.join(d, n + ".json"), encoding="utf-8")); w, h = (H, W) if plan.get("tall") else (W, H); raw = os.path.join(d, n + ".raw.mp4"); rep, why = {}, "the barest telling"
    acts = bool(plan.get("act"))
    if acts and not barest: from whatifs import acting as AC; draw = AC.draw
    if draw is None and not barest: from whatifs import wholemove as WM; draw = WM.draw
    for go in ((lambda: plan), (lambda: {**plan, "plainly": True})) if acts and not barest else ((lambda: plan), (lambda: {**R.plan({"scene": plan["scene"], "pic": plan["pic"], "secs": plan["secs"], "tall": plan["tall"], "heads": plan.get("heads") or [], "image": os.path.join(d, plan["pic"]), "pic_w": SHARPER * _wide(os.path.join(d, plan["pic"])), **({"calls": plan["calls"]} if plan.get("calls") else {})}, None, []), "pic": plan["pic"], "secs": plan["secs"], "tall": plan["tall"]})) if not barest else ():
        try: now = go(); got = draw(now, d, raw, w, h, FPS) or {}; no = check(raw, now, got)
        except Exception as e: no = f"{type(e).__name__}: {str(e)[:80]}"; got = {}
        if not no: rep = {**got, **({"plain": why} if now is not plan else {})}; why = ""; break
        why = no; print(f"{n}: {no}", file=sys.stderr, flush=True)
        if no == NOBODY: shutil.copyfile(raw, raw + ".kept.mp4"); rep = {**got, "plain": no}      # it may be shown, only better is better: the barest telling moves nobody at all
    if why and os.path.isfile(raw + ".kept.mp4"): os.replace(raw + ".kept.mp4", raw); why = ""
    if why: _bare(os.path.join(d, plan["pic"]), float(plan["secs"]), raw, w, h, plan.get("heads")); rep = {"plain": why, "marks": [], "bare": True}
    from whatifs import truecolour as TC
    out = os.path.join(d, n + ".mp4"); r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", CRF, "-pix_fmt", "yuv420p", *TC.TAGS, out], capture_output=True, text=True, timeout=900)
    if r.returncode or not os.path.isfile(out): shutil.copyfile(raw, out)
    strip(out, os.path.join(d, n + ".jpg"), plan); [os.remove(x) for x in (raw, raw + ".kept.mp4") if os.path.exists(x)]
    rep = {"marks": rep.get("marks") or [], "faces": rep.get("faces") or faces(plan), "left_out": rep.get("left_out") or [], "smaller": rep.get("smaller") or [], "plain": rep.get("plain") or "", "bare": bool(rep.get("bare")), "without": rep.get("without") or [], "draw_s": round(time.time() - t0, 1)}
    with open(os.path.join(d, n + ".report.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(rep, f)
    return rep


def _bare(pic, secs, out, w, h, heads=()):
    """The telling that cannot fail: the whole painting, then nearer to its biggest face (its upper middle where nobody is known), the camera always on its way."""
    import cv2, numpy as np
    from whatifs import truecolour as TC
    im = cv2.imread(pic); b, a = im.shape[:2]; n = max(2, math.ceil(secs * FPS)); cut = n // 2 if secs >= 1.6 else n; wide = min(a, b * w / h); heads = heads or found_heads(pic); big = max(heads or (), key=lambda q: q["r"], default=None); near = min(1.62, max(1.02, .8 * wide / max(1.0, 2.2 * big["r"] * a), .0)) if big else 1.62
    q = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", *TC.TAGS, out], stdin=subprocess.PIPE)
    def box(z, u, close):
        cw, ch = wide / z, wide / z * h / w
        if big and close: return min(a - cw, max(0.0, big["at"][0] * a - cw * (.5 + .03 * (u - .5)))), min(b - ch, max(0.0, big["at"][1] * b - ch * .45)), cw, ch
        return (a - cw) * (.5 + .05 * (u - .5)), (b - ch) * .42, cw, ch

    def cuts(z, u, close):      # a head is neither whole in this view nor out of it
        x, y, cw, ch = box(z, u, close)
        for q in heads or ():
            (hx, hy), r = q["at"], q["r"]; x0, x1, y0, y1 = max(0.0, (hx - r) * a), min(a, (hx + r) * a), max(0.0, hy * b - r * a), min(b, hy * b + r * a)
            if not (x1 <= x or x0 >= x + cw or y1 <= y or y0 >= y + ch) and not (x0 >= x - 1 and x1 <= x + cw + 1 and y0 >= y - 1 and y1 <= y + ch + 1): return True
        return False
    if cut < n and (cuts(near, 0, True) or cuts(.9 * near, 1, True)): cut = n      # no nearer view through a face
    go = 0.0 if cuts(1.16, 1, False) or cuts(1.16, 0, False) else .14
    for i in range(n):
        u = i / max(1, cut - 1) if i < cut else (i - cut) / max(1, n - cut - 1); z = 1.02 + go * u if i < cut else near - .1 * near * u; x, y, cw, ch = box(z, u, i >= cut)
        M = np.float32([[w / cw, 0, -x * w / cw], [0, h / ch, -y * h / ch]]); q.stdin.write(cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes())
    q.stdin.close()
    if q.wait(): raise RuntimeError("the barest telling could not be written")


# ------------------------------------------------------------------ the only judge of a clip: code
def _little(path):
    """(its pictures small and grey, pictures a second)"""
    import cv2
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: break
        out.append(cv2.cvtColor(cv2.resize(f, (160, 90) if f.shape[1] > f.shape[0] else (90, 160), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype("float32"))
    return out, c.get(cv2.CAP_PROP_FPS) or FPS


def _loud(plan, rate):
    """The pictures at which a sudden change is meant: a cut, a blow, a flash, lightning, a second painting."""
    at = set()
    for s in plan.get("shots") or []:
        t = float(s.get("at") or 0); T = [t] + [t + float(h[0]) for h in s.get("hits") or [] if h] + ([t + float(s["to"]["t"])] if isinstance(s.get("to"), dict) and s["to"].get("t") is not None else [])
        for f in s.get("fx") or []:
            if isinstance(f, dict) and f.get("k") in ("flash", "bolt", "dark", "lines", "ring", "glow", "burst"): T += [t + float(x) for k in ("t", "t0", "t1") for x in (f[k] if isinstance(f.get(k), list) else [f.get(k)]) if isinstance(x, (int, float)) and 0 <= x < 60]
        at |= {round(x * rate) + k for x in T for k in (-2, -1, 0, 1, 2, 3)}
    return at


def _beside(a, b):
    """How much of the picture b differs from a once the camera's way between them is taken out: the grey level one pixel in a hundred exceeds. None = no way was found that lays one on the other (a cut, another painting: something new)."""
    import cv2, numpy as np
    x, y = (cv2.GaussianBlur(p, (5, 5), 0) for p in (a, b)); M = np.eye(2, 3, dtype=np.float32)
    try: _cc, M = cv2.findTransformECC(x, y, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4), None, 5)
    except cv2.error: return None
    h, w = a.shape; to = lambda p: cv2.warpAffine(p, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); there = cv2.erode(to(np.ones((h, w), np.float32)), np.ones((7, 7))) > .99
    return float(np.percentile(np.abs(to(y) - x)[there], 99)) if there.mean() > .3 else None


def body_still(P, rate):
    """The longest time, in seconds, that nobody moves in these pictures, looked for in steps of a second: the camera's way is taken out, a cut or a new view counts as news."""
    n, step = round(BODY_MOST_S * rate), max(1, round(rate)); most = 0.0
    for k in range(0, len(P) - step, step):
        far = next((j for j in range(k + step, len(P), step) if (d := _beside(P[k], P[j])) is None or d >= MOVED), len(P)); most = max(most, (far - k) / rate)
        if most * rate >= 2 * n: break
    return most


def check(path, plan, rep=None):
    """"" or why this clip may not be shown: not there or too short, black, a jump nobody planned, or nothing that moves for longer than STAND_MOST_S. Folds and faces at the edge are kept out before the drawing (wholemove.safe)."""
    import numpy as np
    P, rate = _little(path) if os.path.isfile(path) else ([], FPS)
    if len(P) < max(2, (float(plan["secs"]) - .25) * rate): return "it is too short" if P else "nothing was drawn"
    if max(0, *_runs([p.mean() < BLACK and p.std() < BLACK for p in P])) > .35 * rate: return "it is black"
    step = [float(np.abs(b - a).mean()) for a, b in zip(P, P[1:])]; loud = _loud(plan, rate)
    if not plan.get("act") and any(x > JUMP and k + 1 not in loud and x > 1.6 * max(float(np.median(z)) if z else 0.0 for z in (step[max(0, k - 3):k], step[k + 1:k + 4])) for k, x in enumerate(step)): return "it jumps"      # a jump stands alone among its neighbours; a quick way of the camera does not. Drawings that stand two and three pictures each are jumps by nature: a played scene is not asked
    n = round(STAND_MOST_S * rate); stood = lambda k: max(float(np.percentile(np.abs(P[k + i] - P[k]), 99)) for i in (n // 3, 2 * n // 3, n)) < STOOD
    if any(stood(k) for k in range(0, len(P) - n, max(1, n // 4))): return "it stands still"
    return NOBODY if plan.get("heads") and body_still(P, rate) > BODY_MOST_S + 1.0 else ""      # a step of a second may hide the movement inside it


def _runs(row):
    n, out = 0, [0]
    for x in row: n = n + 1 if x else 0; out.append(n)
    return out


def strip(path, to, plan, n=8, w=200):
    """Eight small pictures of a clip in one row, spread over it with every shot seen."""
    import cv2, numpy as np
    c = cv2.VideoCapture(path); all_ = int(c.get(cv2.CAP_PROP_FRAME_COUNT) or 0); want = sorted({min(all_ - 1, max(0, round((k + .5) * all_ / n))) for k in range(n)}); out, i = [], 0
    while len(out) < len(want):
        ok, f = c.read()
        if not ok: break
        if i in want: out.append(cv2.resize(f, (w, round(w * f.shape[0] / f.shape[1])), interpolation=cv2.INTER_AREA))
        i += 1
    if out: cv2.imwrite(to, np.hstack(out), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return bool(out)


# ------------------------------------------------------------------ one look at the whole film
GLANCE_MOST, ROWS = 8, 14      # so many scenes the look may name: a film is not made anew for a taste; and scenes on a sheet
GLANCE_SYSTEM = "You look over a finished animated film in small pictures. Answer with JSON only."
GLANCE = ("Each numbered row is one scene of a painted film in eight pictures, in their order; the cuts between them, the near views and the light are meant. Name ONLY scenes a viewer would see as broken: a face or a body bent out of shape, torn or "
          "doubled, a picture that is black or a smear, or one where nobody can tell what is shown. At most {most}, the worst first; none is a good answer.\nAnswer: {{\"broken\": [{{\"row\": 1, \"why\": \"a few words\"}}]}}")


def glance(clips, p, wd, ask=None):
    """{scene key: what is broken in it}: one question about the whole film, clips = {scene key: its clip} in film order. No answer = nothing is broken: this look never stops a film."""
    import base64, cv2, numpy as np
    from whatifs import paintalive as PA
    rows = []
    for key, f in clips.items():
        im = cv2.imread(f[:-4] + ".jpg") if os.path.isfile(f[:-4] + ".jpg") else None
        if im is not None: rows.append((key, im))
    if not rows: return {}
    pics = []; wide = max(im.shape[1] for _k, im in rows)
    for a in range(0, len(rows), ROWS):
        lot = []
        for k, (_key, im) in enumerate(rows[a:a + ROWS]):
            q = np.full((im.shape[0] + 4, wide, 3), 255, np.uint8); q[:im.shape[0], :im.shape[1]] = im; [cv2.putText(q, str(a + k + 1), (6, 28), cv2.FONT_HERSHEY_SIMPLEX, .9, (c, c, c), b, cv2.LINE_AA) for c, b in ((0, 6), (255, 2))]; lot.append(q)
        pics.append(("image/jpeg", base64.b64encode(cv2.imencode(".jpg", np.vstack(lot), [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()).decode()))
    try:
        got = (ask or PA._ask_one)(GLANCE_SYSTEM, GLANCE.format(most=GLANCE_MOST), pics, p["id"]); out = {}
        for x in (got.get("broken") if isinstance(got, dict) else None) or []:
            if isinstance(x, dict) and str(x.get("row", "")).isdigit() and 0 < int(x["row"]) <= len(rows) and len(out) < GLANCE_MOST: out[rows[int(x["row"]) - 1][0]] = scrub(str(x.get("why") or ""))[:80]
        return out
    except Exception as e: log(f"the whole film of {p['id']} was not looked over ({type(e).__name__}: {scrub(e)[:80]}): it goes on", "WARN", p["id"]); return {}


# ------------------------------------------------------------------ the two files the drawing needs: our own store first, each checked
WEIGHTS = [{"name": "own_esr.pth", "as": "realesr-animevideov3.pth", "from": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth", "sha256": "b8a8376811077954d82ca3fcf476f1ac3da3e8a68a4f4d71363008000a18b75d"},      # the drawing sharpener (Real-ESRGAN, BSD-3)
           {"name": "own_depth.onnx", "as": "depth_anything_v2_small.onnx", "from": "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx", "sha256": "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"}]      # how near each place of a painting is (Depth Anything V2 small, Apache-2.0), one fixed state of its page
TRIES, TRY_REST_S = 3, 10


def _home(): return os.path.join(os.path.abspath(WORK), "own_weights")


def _right(path, w):
    if not os.path.isfile(path): return False
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest() == w["sha256"]


def _fetched(w, path):
    import requests
    with requests.get(w["from"], stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)


def weights(fetch=None, sleep=time.sleep):
    """The folder with the drawing's files: what lies here, else from our own store, else once from its maker's page and then into the store. A file with another sum is never used; one that cannot be had is done without."""
    from whatifs import publish as PUB, storymask as SM
    home = _home(); os.makedirs(home, exist_ok=True)
    for w in WEIGHTS:
        p = os.path.join(home, w["as"]); new = p + ".new"
        if _right(p, w): continue
        try: ids = SM._in_store(w["name"])
        except Exception as e: ids = None; log(f"the store was not asked for {w['name']} ({scrub(e)[:80]})", "WARN")
        for i in ids or []:
            try: PUB.drive_download(i, new)
            except Exception as e: log(f"{w['name']} did not come out of the store ({scrub(e)[:80]})", "WARN"); continue
            if _right(new, w): os.replace(new, p); break
            log(f"{w['name']} in the store has another sum: it is not used", "WARN")
        if _right(p, w): continue
        for k in range(TRIES):
            try:
                (fetch or _fetched)(w, new)
                if not _right(new, w): raise RuntimeError("another sum at its maker's page")
                os.replace(new, p); break
            except Exception as e:
                log(f"{w['name']} could not be had, try {k + 1} of {TRIES} ({scrub(e)[:80]})" + (": the drawing does without" if k == TRIES - 1 else ""), "WARN")
                if k < TRIES - 1: sleep(TRY_REST_S)
        try:
            if _right(p, w) and ids is not None and not ids: PUB.drive_upload(p, w["name"])
        except Exception as e: log(f"{w['name']} was not kept in the store ({scrub(e)[:80]})", "WARN")
    return home



def missing():
    """The names of the drawing's files that cannot be had now, neither from our own store nor from their maker's page."""
    from whatifs import core
    if core.FAKE: return []
    try: home = weights()
    except Exception as e: log(f"the files of the drawing did not come ({type(e).__name__}: {scrub(e)[:80]})", "WARN"); home = _home()
    return [w["name"] for w in WEIGHTS if not _right(os.path.join(home, w["as"]), w)]


if __name__ == "__main__": one(sys.argv[1], sys.argv[2])
