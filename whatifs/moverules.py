"""Rules of movement and light laid over a planned scene, called at one place in ownmove.planned(). Nothing is asked and nothing is paid. See docs/CURRENT/SYSTEM.md."""
# Written by a partner and measured on drawn shapes; on 1 January 2027 laid over real paintings and narrowed there. As first written it took 45 living movements
# out of one minute (every body near the painting's edge or a neighbour stood still) and laid a standing shade over pictures. Here each rule acts only where the fault
# can be SEEN on the screen, and it makes a movement smaller, never nothing.
# Not here, because something else holds them already: the painting's edge (wholedraw.inside), a small act beside a head (wholedraw.bend), a glow on a face
# (ownmove.unlit), the ground behind a thing that leaves (greatdeeds.parted) and a thing painted out (leftover.py).
from __future__ import annotations

import math

NEIGHBOUR_PX = 4.0      # so much may a body's movement shift the head of the one beside it, on a picture 1920 wide
LINE_PX = 1.0           # so much may a long straight edge (horizon, pier, wall) bow when water or cloth waves beside it
LINE_LONG = .2          # a straight edge this long (share of the width) is a horizon, a pier, a wall; shorter ones are the ripples and folds themselves
WATER_GLOW = .28        # a glow on water is no lamp, unless the reader saw a light there
LEAD = 2                # a flash begins two pictures before the change it goes with
NEARER = 1.08           # a quiet telling begins with the camera coming nearer by this much at least
FAR_OUT = 1.0
BLOW = .5               # a hit from this strength on is a blow; weaker ones are only the camera's own beat


def _a(plan): return 16 / 9 if plan.get("tall") else 9 / 16


def _pair(r): return (float(r[0]), float(r[1])) if isinstance(r, (list, tuple)) else (float(r), float(r))


def _weight(a, x, y, A):
    """how much of an act falls on the place x, y (both in widths)"""
    rx, ry = _pair(a["r"]); c = a.get("core", .55); q = math.hypot((x - a["at"][0]) / rx, (y - a["at"][1] * A) / ry); e = min(1.0, max(0.0, (q - c) / max(1e-4, 1 - c)))
    return 1 - e * e * (3 - 2 * e)


def _shift(a, x, y, A):
    """how far an act at its strongest moves the place x, y, in widths"""
    w = _weight(a, x, y, A)
    if a["k"] == "pull": return math.hypot(a["d"][0], a["d"][1] * A) * w
    if a["k"] == "turn": p = a.get("pin", a["at"]); return abs(math.radians(a["deg"])) * math.hypot(x - p[0], y - p[1] * A) * w
    return abs(a["s"]) * math.hypot(x - a["at"][0], y - a["at"][1] * A) * w


def _less(a, share):
    b = dict(a)
    if a["k"] == "turn": b["deg"] = round(a["deg"] * share, 3)
    elif a["k"] == "pull": b["d"] = [round(v * share, 5) for v in a["d"]]
    elif a["k"] == "wave": b["amp"] = round(a["amp"] * share, 6)
    else: b["s"] = round(a["s"] * share, 4)
    return b


def spare_neighbours(plan):
    """A whole body takes its own head along, never the head of the one beside it: it reaches less far, and what still pulls there is weaker. A great thing that presses on somebody is meant to, and stays."""
    A = _a(plan); heads = [(h["at"][0], h["at"][1] * A, h["r"]) for h in plan.get("heads") or []]; n = 0
    for s in plan.get("shots") or []:
        z = max([float(c[3]) for c in s.get("cam") or [[0, 0, 0, 1]]]); acts = s.get("acts") or []
        for i, a in enumerate(acts):
            if a.get("k") not in ("pull", "turn", "size") or not a.get("head") or a.get("great"): continue
            own = a["head"]; others = [h for h in heads if math.hypot(h[0] - own[0], h[1] - own[1] * A) > .01]
            px = lambda b: max([_shift(b, x + r * math.cos(t), y + r * math.sin(t), A) for x, y, r in others for t in (k * math.pi / 4 for k in range(8))] + [_shift(b, x, y, A) for x, y, _ in others], default=0) * z * 1920
            if px(a) <= NEIGHBOUR_PX: continue
            n += 1; rx, ry = _pair(a["r"]); hold = max(_weight(a, own[0], own[1] * A, A), .01)
            for f in (.9, .8, .7, .6):      # as long as its own head stays wholly with it
                b = dict(a, r=[round(rx * f, 4), round(ry * f, 4)])
                if _weight(b, own[0], own[1] * A, A) < hold * .98: break
                a = b
                if px(a) <= NEIGHBOUR_PX: break
            if px(a) > NEIGHBOUR_PX: a = _less(a, NEIGHBOUR_PX / px(a))
            acts[i] = a
    plan["neighbours_spared"] = n
    return n


def bound_waves(plan, lines=()):
    """Water and cloth wave, a horizon does not: where a wave would bow a long straight edge, it is flatter there by as much as that needs. lines are in widths, as ownmove.lines gives them."""
    A = _a(plan); n = 0; L = []
    for q in lines or ():
        dx, dy = q[2] - q[0], q[3] - q[1]; long = math.hypot(dx, dy)
        if long >= LINE_LONG: L.append(([(q[0] + dx * i / 12, q[1] + dy * i / 12) for i in range(13)], -dy / long, dx / long))
    for s in plan.get("shots") or []:
        z = max([float(c[3]) for c in s.get("cam") or [[0, 0, 0, 1]]]); acts = s.get("acts") or []
        for i, a in enumerate(acts):
            if a.get("k") != "wave": continue
            across, down = math.sin(a.get("dir", 0)), math.cos(a.get("dir", 0)); px = lambda b: max([abs(across * u + down * v) * b["amp"] * _weight(b, x, y, A) for P, u, v in L for x, y in P], default=0) * z * 1920
            if px(a) <= LINE_PX: continue
            n += 1; rx, ry = _pair(a["r"]); cy = a["at"][1] * A
            level = [sum(y for _, y in P) / len(P) for P, _, v in L if abs(v) > .98 and any(_weight(a, x, y, A) > .02 for x, y in P)]; low = max([y for y in level if y < cy + ry * .35], default=None)
            if low is not None and cy + ry - low > .04:      # a level line across it is the horizon: the sea begins under it, its waves stay as high as they were
                b = dict(a, at=[a["at"][0], round((low + cy + ry) / 2 / A, 4)], r=[rx, round((cy + ry - low) / 2, 4)])
                if px(b) < px(a): a = b; rx, ry = _pair(a["r"])
            for f in (.9, .8, .7, .6) if px(a) > LINE_PX else ():      # narrower, so that the water itself keeps its height of wave
                b = dict(a, r=[round(rx * f, 4), round(ry * f, 4)])
                if px(b) < px(a): a = b
                if px(a) <= LINE_PX: break
            if px(a) > LINE_PX: a = _less(a, LINE_PX / px(a) * .98)
            acts[i] = a
    plan["waves_bounded"] = n
    return n


def cap_glows(plan, water=(), lights=()):
    """A glow on water stays weak, unless the reader saw a light there. Rings, lightning, runs and bursts are never touched."""
    A = _a(plan); n = 0; on = lambda x, y, c: math.hypot((x - c[0]) / max(1e-4, c[2]), (y - c[1]) / max(1e-4, c[3] if len(c) > 3 else c[2] / A)) < 1
    W = [q for q in water or () if isinstance(q, (list, tuple)) and len(q) >= 3]; B = [q for q in lights or () if isinstance(q, (list, tuple)) and len(q) >= 3]
    for s in plan.get("shots") or []:
        for i, e in enumerate(s.get("fx") or []):
            if e.get("k") != "glow" or not e.get("at") or float(e.get("a", .45)) <= WATER_GLOW or e.get("col") == "dark": continue
            x, y = e["at"][:2]
            if any(on(x, y, c) for c in W) and not any(on(x, y, c) for c in B): s["fx"][i] = dict(e, a=WATER_GLOW); n += 1
    plan["glows_capped"] = n
    return n


def place_flashes(plan, fps=24.0):
    """A flash that goes with a change begins two pictures before it, so the eye never sees the change itself."""
    n = 0
    for s in plan.get("shots") or []:
        at = ([float(s["to"]["t"])] if isinstance(s.get("to"), dict) and "t" in s["to"] else []) + [float(h[0]) for h in s.get("hits") or [] if h[1] >= .3]
        for i, e in enumerate(s.get("fx") or []):
            if e.get("k") != "flash": continue
            c = next((c for c in at if -.06 <= e["t"] - c <= .06 or 0 < c - e["t"] < LEAD / fps - 1e-4), None)
            if c is None or abs(e["t"] - max(0.0, c - LEAD / fps)) < 1e-3: continue
            s["fx"][i] = dict(e, t=round(max(0.0, c - LEAD / fps), 4)); n += 1
    plan["flashes_placed"] = n
    return n


def quiet_opening(plan, quiet=None):
    """A quiet telling begins with the camera coming nearer. The same two views are taken the other way round, for both were already looked at (faces, crowns, sharpness); where the camera stood, it begins a little further off."""
    if quiet is None:
        from whatifs import recipes as R
        quiet = (plan.get("recipe") or "") in R.QUIET_RECIPES
    S = plan.get("shots") or []; cam = S[0].get("cam") if S else None
    if not quiet or not cam or len(cam) != 2 or S[0].get("to") or cam[1][3] >= cam[0][3] * (NEARER - .02): return 0
    a, b = list(cam[0]), list(cam[1])
    if a[3] >= b[3] * (NEARER - .02): a[1:5], b[1:5] = b[1:5], a[1:5]
    else:
        far = max(FAR_OUT, min(a[3], b[3]) / NEARER); h = .5 / far; b = [b[0], *(list(cam[0]) if a[3] > b[3] else b)[1:]]
        a = [a[0], round(min(1 - h, max(h, a[1])), 4), round(min(1 - h, max(h, a[2])), 4), round(far, 4), *a[4:]]
    S[0]["cam"] = [a, b]; plan["quiet_opening"] = True
    return 1


def _turned(plan):
    from whatifs import recipes as R
    R._vary(plan["shots"], plan.get("heads") or [], 1 / _a(plan), keep_first=True)


def persist_after_blow(plan):
    """Who was struck does not spring back: the first bend a real blow gives stays until the cut. Light and shade are left alone, a flash never stands."""
    n = 0
    for s in plan.get("shots") or []:
        blows = [float(h[0]) for h in s.get("hits") or [] if h[1] >= BLOW]
        if not blows or (isinstance(s.get("to"), dict) and s["to"].get("pic")): continue
        for i, a in enumerate(s.get("acts") or []):
            w = a.get("w")
            if a.get("k") not in ("pull", "turn") or a.get("great") or not isinstance(w, list) or w[0] != "pop" or not -.1 <= w[1] - blows[0] <= .2: continue
            s["acts"][i] = dict(a, w=["go", w[1], round(w[1] + max(.08, w[2] * .45), 3), "out"]); n += 1
            break
    plan["blows_persisted"] = n
    return n


def apply_all(plan, eye=None, lines=(), fps=24.0):
    """All rules over one planned scene, in place."""
    eye = eye or {}
    spare_neighbours(plan); bound_waves(plan, lines); cap_glows(plan, eye.get("water"), eye.get("lights")); place_flashes(plan, fps); quiet_opening(plan) and _turned(plan); persist_after_blow(plan)
    return plan
