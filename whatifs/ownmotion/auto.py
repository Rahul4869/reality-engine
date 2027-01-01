"""auto.py: layers of cut.py + the answer of ask.py + the scene's seconds -> a moving scene, alone. See docs/CURRENT/SYSTEM.md."""
# auto.py /layers/
# auto.py FOLDER NAME OUT.mp4 | OUT.jpg t ...
# Rules of the animator kept here: first the eyes, then the head, then the body; a small move against the deed before it, a fast middle, a little too far, rest; the others answer a moment later; nobody is ever quite still; the first picture is the painting itself.
import sys, os, json, time, subprocess as sp; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, math; from puppet import *; import puppet, fx, find
A_ = np.float64; VC = A_((VW / 2, VH / 2)); GW, GH = (428, 241) if VW > VH else (241, 428); FPS = 24; AMT = [1.]      # AMT: the self-check lessens the movement when a picture is not as beautiful as the painting
FULL, NEAR, FACE, LONG = 2.0, 1.6, 2.0, 2.5      # the crop law: the whole painting for two seconds; then up to 1.6 times; up to 2.0 only for a face or a hand and 2.5 seconds at most
# what a feeling does to a face, in shares of the head's half width: brow inside, outside, both (up +), lid, size of the eyes, corners of the mouth, a shut mouth opens, width and height of the mouth
SEEN = dict(path=.45, face=.05, arm=.20, go=.20, turn=.08, small=.03)      # in radii of the head (Person.acted): a hand or the head goes this far, or the face changes this much; or two small acts at once. Set anew from the judge's answers
HEADUP = dict(rise=-1., raise_hand=-1., lean_back=-1., laugh=-1., sink=1., lower_hand=1., sob=1., lean_in=.6, draw_close=.8, plead=-.6, hold=.7, swing=-.8)      # the same meaning with the head alone, for a body that cannot do the deed: up (-) or down (+)
MO = dict(angry=dict(bi=-.085, bo=.03, by=-.015, lid=.22, mc=-.05, mw=.95, mh=1.25), afraid=dict(bi=.09, bo=-.01, by=.05, big=1.12, mc=-.05, mo=.13, mw=.9, mh=1.25), amazed=dict(bi=.03, bo=.04, by=.10, big=1.15, mo=.17, mw=.84, mh=1.35), sad=dict(bi=.10, bo=-.05, by=.01, lid=.25, mc=-.08, mw=.9, mh=.85), happy=dict(by=.06, bo=.01, lid=.10, mc=.11, mw=1.2, mh=1.15), strain=dict(bi=-.09, by=-.03, lid=.34, mc=-.06, mw=1.15, mh=1.05), calm=dict(by=.05, mc=.04, big=1.04))
MZ = dict(bi=0., bo=0., by=0., lid=0., big=1., mc=0., mo=0., mw=1., mh=1.); WIDE = ("swing",)
def ease(t, at, dur, wind=.16, over=.07):
    """0 -> 1: against it, through it, too far, home"""
    a = at - wind * 1.6; return keys(t, [(a, 0.), (at, -.09 if dur < .8 else -.05), (at + dur * .72, 1 + over, "s"), (at + dur, 1 - over * .25), (at + dur * 1.22, 1.)])
def noise(t, f, seed): R = rnd(seed).random(64) * 2 - 1; x = t * f; i = int(math.floor(x)); u = sm(x - i); return mix(R[i % 64], R[(i + 1) % 64], u)
class Bare(Face):      # the face was already emptied by cut.py
    def wipe(s, im): return im
class Person:
    def __init__(s, n, i, p, act, T, seed, tgt, actor, plan):
        s.p, s.i, s.act, s.T, s.tgt, s.actor, s.plan = p, i, act, T, None if tgt is None else A_(tgt), actor, plan; h = p["head"]; s.r = r = p["size"]; s.c = A_(((h[0] + h[2]) / 2, (h[1] + h[3]) / 2)); s.half = A_(((h[2] - h[0]) / 2, (h[3] - h[1]) / 2)); b = p["box"]; R = rnd(seed * 31 + i * 7 + 1); s.ph = R.random(8) * TAU; neck, hip = A_(p["neck"]), A_(p["hip"])
        s.sunk = p["low"] in ("water", "edge") and b[3] - max(hip[1], neck[1] + .8 * r) < 1.2 * r      # no leg is seen: the whole of him goes, water or the picture's edge hides where he ends
        hip[1] = max(hip[1], neck[1] + .8 * r); low = A_((hip[0], max(b[3], hip[1] + 30))); J = dict(hip=hip, neck=neck, head=s.c, low=low); wide = float(np.clip((b[2] - b[0]) / 2, .8 * r, 2.2 * r)); B = [("body", "hip", "neck", wide, 1), ("legs", "hip", "low", wide, 1), ("head", "neck", "head", r, 1)]; s.arms = []
        s.grip = None; s.carry = p["low"] in ("edge", "sits") and any(not a.get("free") and a.get("holds") and not find.FIXED.search(str(a["holds"])) for a in p["arms"])
        if s.carry: B = [b for b in B if b[0] != "legs"]; B[0] = ("body", "hip", "neck", 9999., 1)      # what both hands carry goes with the body as one piece
        if actor and act == "swing" and isinstance(plan.get("arm"), int) and plan["arm"] < len(p["arms"]): s.grip = A_(p["arms"][plan["arm"]]["hand"]); J["grip"] = s.grip; B = [("body", "neck", "hip", wide, 1), ("legs", "hip", "low", wide, 1), ("head", "neck", "head", r, 1), ("hang", "grip", "neck", .5 * r, 1)]
        if np.hypot(*(s.c - neck)) < .25 * r: J["neck"] = neck = s.c + (0, .8 * s.half[1])
        for k, a in enumerate(p["arms"]):
            sh, el, wr, ha = [A_(a[q]) for q in ("shoulder", "elbow", "wrist", "hand")]; fast = p["low"] in ("kneels", "lies", "hangs") or bool(find.FIXED.search(str(a.get("holds") or ""))); mine = actor and (act.endswith("_hand") or act == "plead") and plan.get("arm") == k
            if not a["ok"] or not (a.get("free") or fast or mine) or (s.grip is not None and k == plan["arm"]): continue
            z = "AB"[k]; J.update({"sh" + z: sh, "el" + z: el, "wr" + z: wr, "ha" + z: ha}); q = float(np.clip(.26 * r, 9, 60)); B += [("sh" + z, "neck", "sh" + z, .5 * r, 0), ("arm%s1" % z, "sh" + z, "el" + z, q * 1.2, 0), ("arm%s2" % z, "el" + z, "wr" + z, q, 0), ("hand" + z, "wr" + z, "ha" + z, q * 1.2, 1)]; s.arms.append(dict(z=z, fast=fast and not mine, mine=mine, L=np.hypot(*(wr - el)), free=bool(a.get("free"))))
        s.f = Fig(n, "", J, B, cell=float(np.clip(r / 9, 4, 9)), soft=float(np.clip(r / 7, 6, 16)), tex=pic(f"{n}_p{i}_t.jpg"), mask=cv2.imread(f"{puppet.SRC}{n}_p{i}.png", 0).astype(np.float32) / 255, ball=(s.c[0], s.c[1], s.half[0] * .96, s.half[1] * .96)); s.f.T = s.f.T; V = s.f.V; d = (V - s.c) / s.half; q = np.hypot(*d.T); s.bulge = np.clip(1 - q ** 2, 0, 1) ** .8; s.hair = np.clip(q - .55, 0, .6) * np.clip(-d[:, 1] + .35, 0, 1) * (q < 1.35); w = [x[0] for x in B].index("head"); s.hw = s.f.W[:, w]
        bd = s.f.W[:, 0]; ax = neck - hip; s.trunk = bd * sm(np.clip(((V - hip) @ ax) / max(1., ax @ ax), 0, 1)); u = np.clip((V[:, 1] - neck[1]) / max(1., hip[1] - neck[1]), 0, 1); s.chest = bd * np.sin(u ** .7 * math.pi) * np.clip((V[:, 0] - mix(neck[0], hip[0], u)) / wide, -1.2, 1.2); s.feat = []
        for k, f in enumerate(p.get("feat") or []):
            im = cv2.imread(f"{puppet.SRC}{n}_p{i}_f{k}.png", -1).astype(np.float32); a = im[..., 3:] / 255; im[..., :3] *= a; bx = A_(f["box"]) / A_((KX, KY, KX, KY)); s.feat.append(dict(f, tex=Tex(im.astype(np.uint8)), c=A_(((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)), w=(bx[2] - bx[0]) / 2, h=(bx[3] - bx[1]) / 2))
        s.acc = next((a["z"] for a in s.arms if a["free"] and not a["fast"] and not a["mine"]), None) if actor and not act.endswith("_hand") and s.grip is None else None
        s.lag = 0. if actor else .28 + .17 * (i % 3); s.b1, s.b2 = plan["at"] + s.lag, plan["b2"] + s.lag; t, s.blinks = s.b1 + R.uniform(1.1, 1.6), [s.b1 - .06]      # an eye shuts when a feeling turns
        while t < T + 1:
            if abs(t - s.b2) > .7: s.blinks.append(t)
            t += R.uniform(1.5, 3.2)
        s.blinks.append(s.b2 - .06); s.blinks.sort(); im = pic(f"{n}_p{i}_t.jpg") if s.feat else None
        for f in s.feat:      # how far a brow may rise before it lies on hair or hat, and sink before it lies on the eye
            if f["kind"] != "brow": continue
            m = cv2.imread(f"{puppet.SRC}{n}_p{i}_f{s.feat.index(f)}.png", -1)[..., 3] > 90; ys, xs = np.where(m); f["rise"] = .015 * r; sk = np.float32(p["skin"])
            for q in range(1, 9):
                d_ = q * .02 * r; Y = ys + f["y0"] - int(d_ * KY); ok = Y > 0; z = im[np.clip(Y, 0, TEXH - 1), xs + f["x0"]].astype(np.float32); z = np.linalg.norm(z - sk, axis=1) < .30 * np.linalg.norm(sk)
                if not ok.all() or z.mean() < .94: break
                f["rise"] = d_
            e = min((q for q in s.feat if q["kind"] == "eye"), key=lambda q: abs(q["c"][0] - f["c"][0]), default=None); f["fall"] = max(.02 * r, (e["c"][1] - e["h"]) - (f["c"][1] + f["h"]) + .12 * e["h"]) if e else .03 * r
        s.d = .5; s.open = bool(p.get("open")); s.bear = [1., 1.]; s.headup = 0.      # the share of the deed that the body and the hand bear (fit)
    # ---- what the body does at the moment t
    def sig(s, t):
        """all signals of the moment: v the deed, look (x, y) of head and eyes, lean, rise, tremble"""
        on = float(sm(t / .35)); o = dict(on=on, v=0., ex=0., ey=0., hx=0., hy=0., lean=0., up=0., side=0., tr=0., hand=0., say=0., near=0.); at, dur = s.plan["at"], s.plan["dur"]; r = s.r; k = s.act if s.actor else "see"; quiet = .55 if s.p.get("quiet") else 1.; lag = s.lag; o["v2"] = ease(t, s.b2, .36); o["acc"] = 0.; q = t - at
        if s.tgt is not None:
            g = s.tgt - s.c; L = max(np.hypot(*g), 1e-6); g = g / max(L, 2.2 * r); ve = float(sm((t - at - lag + .12) / .10)); vh = ease(t, at + lag + .04, max(.34, min(dur, .8) if k == "look" else .4))
            amp = 1. if k == "look" else .75 if k in ("see", "lower_hand", "raise_hand", "plead", "draw_close") else .45; o["ex"], o["ey"] = g[0] * ve, g[1] * ve; o["hx"], o["hy"] = g[0] * vh * amp * quiet, g[1] * vh * amp * quiet
        v = ease(t, at, dur) if s.actor else 0.; o["v"] = v
        if k == "lean_in": g = np.clip((s.tgt - s.c) / (1.2 * r), -1, 1) if s.tgt is not None else A_((.5, .3)); o["lean"] = 11. * g[0] * v; o["up"] = -.18 * max(0, g[1]) * v; o["near"] = .03 * v
        elif k == "lean_back": g = np.sign(s.tgt[0] - s.c[0]) if s.tgt is not None and abs(s.tgt[0] - s.c[0]) > 4 else -np.sign(s.c[0] - s.f.J["hip"][0] or 1); o["lean"] = 10. * g * v; o["up"] = .07 * v; o["tr"] = .35 * v
        elif k == "rise": o["up"] = float(np.clip((s.c[1] - s.tgt[1]) / r if s.tgt is not None else .5, .32, .55)) * v; o["tr"] = .8 * float(sm((t - at + .2) / .3)); o["hy"] = -.5 * v
        elif k == "sink": o["up"] = -.34 * v; o["hy"] = .8 * v
        elif k == "hold": o["lean"] = 2.6 * v * (1 if s.c[0] < s.f.J["hip"][0] else -1); o["tr"] = .9 * float(sm((t - at + .2) / .25)); o["up"] = -.05 * v
        elif k == "talk": o["say"] = float(sm((t - .15) / .15) * sm((s.T - .1 - t) / .2)); o["lean"] = 3.4 * noise(t, 1.1, 5 + s.i) * on + 2. * v; o["hy"] += .40 * noise(t, 2.2, 9 + s.i)
        elif k in ("laugh", "sob"):      # the shoulders go up and down with every breath of it, the head goes with them
            on_ = float(sm((t - at) / .25) * (1 - .45 * sm((t - at - 1.5) / .5) * (1 - sm((t - s.b2) / .2)))); b = abs(math.sin(TAU * (1.9 if k == "laugh" else 1.35) * q)) ** 1.3 if q > 0 else 0.; o["up"] = on_ * ((.20 * b) if k == "laugh" else .14 * b - .14); o["hy"] += on_ * (-.55 + .5 * b if k == "laugh" else .75 - .3 * b); o["lean"] = on_ * (4. * math.sin(TAU * .8 * q) + 2. * b); o["say"] = on_ * (k == "laugh"); o["beat"] = b * on_
        elif k == "nod": o["hy"] += .9 * v * math.exp(-.5 * max(0, q)) * math.sin(TAU * 1.5 * max(0, q)) + .7 * spring(t, s.b2, 1.6, 3.); o["lean"] = 1.5 * v
        elif k == "shake_head": o["hx"] += (1.1 * v * math.exp(-.45 * max(0, q)) * math.sin(TAU * 1.35 * max(0, q)) + .8 * spring(t, s.b2, 1.5, 2.6)); o["lean"] = -1.5 * v
        elif k == "chew": o["hy"] += .12 * on * math.sin(TAU * 1.7 * t); o["say"] = .6 * on
        elif k == "plead": o["hand"] = v; o["lean"] = 7. * v * np.sign((s.tgt - s.c)[0] if s.tgt is not None else 1); o["hy"] -= .2 * v
        elif k == "swing": o["sw"] = 9. * s.plan["dir"] * (1 - math.cos(TAU * max(0, t - at + .3) / 2.9)) / 2 * float(sm((t - at + .3) / .5)) * 1.25; o["sl"] = 7. * s.plan["dir"] * math.sin(TAU * max(0, t - at + .3) / 2.9 - .5) * float(sm((t - at + .2) / .6))
        elif k == "draw_close": o["lean"] = 4. * v * np.sign((s.tgt - s.c)[0] if s.tgt is not None else 1); o["up"] = -.26 * v; o["hy"] += .8 * v
        elif k.endswith("_hand"): o["hand"] = v; o["lean"] = 1.6 * v * np.sign((s.tgt - s.c)[0] if s.tgt is not None else 1)
        if s.actor: b = spring(t, s.b2, 1.6, 3.); o["hy"] += .55 * b; o["lean"] += (2.0 * b + 1.6 * o["v2"]) * (1 if s.c[0] > s.f.J["hip"][0] else -1); o["hand"] -= .22 * b * (o["hand"] > 0); o["acc"] = .62 * v + .38 * o["v2"] - .30 * float(sm((t - at - 1.1) / .5)) * (1 - float(sm((t - s.b2) / .15))) + .2 * b; o["side"] = .06 * v - .10 * o["v2"]      # the deed has an echo: nobody does one thing and freezes
        elif s.p.get("touches") and s.plan["act"] == "draw_close" and s.tgt is not None: w = ease(t, at + .12, s.plan["dur"]); g = np.clip((s.tgt - s.c) / (2 * r), -1, 1); o["side"] = .30 * np.sign(g[0]) * min(1., 2.5 * abs(g[0])) * w; o["up"] = .10 * w; o["lean"] = 5. * np.sign(g[0]) * w
        else: w = ease(t, s.b1, .5); o["lean"] += 1.6 * w * np.sign(s.c[0] - s.f.J["hip"][0] or 1) * (-1 if s.p.get("becomes", s.p.get("feels")) in ("afraid", "amazed") else 1); o["up"] += .035 * w * quiet
        a = on * (1 - .5 * min(1, abs(v) * (abs(v) < .98))); o["up"] += a * .018 * math.sin(TAU * t / 2.5) * 1.6; o["breath"] = on * math.sin(TAU * t / 2.5); o["lean"] += a * .55 * noise(t, .55, 20 + s.i); o["hx"] += a * .10 * noise(t, .8, 40 + s.i); o["hy"] += a * .09 * noise(t, .7, 60 + s.i) + .05 * o["breath"]; o["tilt"] = a * 1.5 * noise(t, .6, 80 + s.i) + 3.5 * o["hx"] * (1 if s.p.get("seen") != "side" else .6); o["tr"] *= quiet; z = AMT[0] * s.bear[0]
        if s.carry: o["lean"] *= .15; o["side"] = 0.; o["up"] *= .8
        for k_ in ("lean", "up", "side", "hx", "hy", "tilt", "acc"): o[k_] *= z
        if s.headup: o["hy"] += AMT[0] * s.headup * (.95 * v + .25 * o["v2"]); o["tr"] = max(o["tr"], .25 * v)
        o["ex"] += a * .18 * noise(t, .9, 100 + s.i) * (1 if int(t * 1.7 + s.i) % 2 else .2); return o
    def pose(s, t):
        f, r, o = s.f, s.r, s.sig(t); P = f.rest(); hold = {a["z"]: P["wr" + a["z"]].copy() for a in s.arms if a["fast"]}; q = o["tr"] * r * .012; sh = A_((noise(t, 11, 7 + s.i), noise(t, 11, 17 + s.i))) * q; up = [k for k, v in f.par.items() if v == "hip" and k != "low"]
        if s.grip is not None: rot(f, P, "grip", o["sw"] * AMT[0] * s.bear[0]); rot(f, P, "hip", o["sl"] * AMT[0] * s.bear[0], only=["low"]); rot(f, P, "neck", .5 * o["sl"] * AMT[0] * s.bear[0], only=["head"])
        if o["side"] and s.grip is None: shift(f, P, "hip", o["side"] * r, 0, keep=[] if s.sunk else ["low"])
        if s.grip is None: rot(f, P, "hip", o["lean"], only=up); shift(f, P, "hip" if s.carry or s.sunk else "neck", sh[0], -o["up"] * r + sh[1]); rot(f, P, "neck", o["tilt"] - .45 * o["lean"] + o["hy"] * 2.5 * np.sign(s.c[0] - P["neck"][0] or 1) * (s.p.get("seen") == "side") + 2.4 * q / max(r * .012, 1e-6) * .2 * noise(t, 13, 27 + s.i), only=["head"]); P["head"] = P["head"] + (.05 * r * o["hx"], .05 * r * o["hy"])
        for a in s.arms:      # a hand that holds or leans stays: the body rises only as far as the arm is long
            if a["fast"]: z = a["z"]; v = P["sh" + z] - hold[z]; L = np.hypot(*v); m = 1.03 * max(np.hypot(*(f.J["sh" + z] - f.J["wr" + z])), .985 * (np.hypot(*(f.J["sh" + z] - f.J["el" + z])) + a["L"])); d = v / max(L, 1e-6) * min(0., m - L); shift(f, P, "neck", *d)
        for a in s.arms:
            z = a["z"]
            if a["fast"]: ik(f, P, "sh" + z, "el" + z, "wr" + z, hold[z], ("ha" + z,), 1.10)
            elif a["mine"] and s.tgt is not None:
                g = s.tgt - f.J["ha" + z]; L = np.hypot(*g); u_ = g / max(L, 1e-6); g = g * min(1., .9 * a["L"] / max(L, 1e-6)) * s.bear[1]; at, du = s.plan["at"], min(s.plan["dur"], .34); back = float(np.clip(1.25 * r - np.hypot(*g), 0, .85 * a["L"])) * AMT[0] * s.bear[1] * max(float(sm((t - at + .40) / .30)) * (1 - ease(t, at, du)), .8 * float(sm((t - s.b2 + .42) / .32)) * (1 - ease(t, s.b2, du))); w = o["hand"] if not s.plan.get("pump") else o["hand"] * (.55 + .45 * math.cos(TAU * 1.5 * (t - s.plan["at"] - s.plan["dur"]))) if t > s.plan["at"] + s.plan["dur"] else o["hand"]; side = A_((-g[1], g[0])) * .18 * math.sin(math.pi * float(np.clip(w, 0, 1))); w0 = P["wr" + z] + g * w + side - u_ * back; ik(f, P, "sh" + z, "el" + z, "wr" + z, w0, (), 1.08); d = P["wr" + z] - P["el" + z]; d0 = f.J["wr" + z] - f.J["el" + z]; th = math.atan2(d[1], d[0]) - math.atan2(d0[1], d0[0]) - 6 * math.sin(math.pi * float(np.clip(w, 0, 1))) * .02; h = f.J["ha" + z] - f.J["wr" + z]; P["ha" + z] = P["wr" + z] + (math.cos(th) * h[0] - math.sin(th) * h[1], math.sin(th) * h[0] + math.cos(th) * h[1])
            else:
                m = o["on"] * (1.4 * noise(t, .7, 200 + s.i * 3 + ord(z)) + 1.1 * o["breath"]) + 5. * o.get("beat", 0.) - .6 * o.get("sl", 0.); rot(f, P, "sh" + z, m - .4 * o["lean"]); rot(f, P, "el" + z, .9 * m)
                if z == s.acc and abs(o["acc"]) > .01:      # the one limb that says it too: the hand comes up on the word, falls a little, comes again
                    n_, w_ = P["neck"], P["wr" + z]; g = (s.tgt - w_) if s.tgt is not None else A_((np.sign(w_[0] - n_[0]) * 1., -1.)); g = g / max(np.hypot(*g), 1e-6); g = g * .42 + A_((np.sign(w_[0] - n_[0]) * .10, -.62)); ik(f, P, "sh" + z, "el" + z, "wr" + z, w_ + g * a["L"] * .62 * o["acc"], ("ha" + z,), 1.06); rot(f, P, "wr" + z, -14 * o["acc"] * np.sign(w_[0] - n_[0]))
        return P, o
    def verts(s, t, P, o):
        r = s.r; h0 = s.pose(max(0, t - 1 / 8))[0]["head"]; lag = np.clip((h0 - P["head"]) * .8, -.16 * r, .16 * r) + A_((1.1 * math.sin(TAU * .9 * t + s.ph[0]) - 1.1 * math.sin(s.ph[0]), 0)) * .012 * r * o["on"]; g = .17 * r * A_((np.clip(o["hx"], -1.2, 1.2), .8 * np.clip(o["hy"], -1.2, 1.2))); wide = .014 * r * o["breath"]
        d0, d1 = s.f.J["neck"] - s.f.J["hip"], P["neck"] - P["hip"]; rest = d1 - d0 @ A_(((c_ := (d0 @ d1) / max(1e-6, np.hypot(*d0) * np.hypot(*d1)), s_ := (d0[0] * d1[1] - d0[1] * d1[0]) / max(1e-6, np.hypot(*d0) * np.hypot(*d1))), (-s_, c_)))      # the trunk gives way from the hip to the neck; what lies above the neck goes with it whole
        def more(V, Q): return Q + s.trunk[:, None] * rest + s.bulge[:, None] * s.hw[:, None] * g + (s.hair * s.hw)[:, None] * lag + np.stack([s.chest * wide, 0 * s.chest], 1)
        Q = s.f.verts(P, None, more); V = s.f.V; b = s.p["box"]; w = np.ones(len(V)); D = Q - V      # where the picture cuts a figure off, it stays: behind that edge nothing is painted
        if b[0] < 8: w *= np.where(D[:, 0] > 0, sm(V[:, 0] / 110.), 1)
        if b[2] > VW - 8: w *= np.where(D[:, 0] < 0, sm((VW - V[:, 0]) / 110.), 1)
        if b[3] > VH - 8: w *= np.where(D[:, 1] < 0, sm((VH - V[:, 1]) / 50.), 1)
        elif s.p["low"] == "water": w *= sm((b[3] - 4 - V[:, 1]) / (.30 * (b[3] - b[1])))      # the waterline round a body does not rise, sink or tilt
        if b[1] < 8: w *= np.where(D[:, 1] > 0, sm(V[:, 1] / 60.), 1)
        return V + (Q - V) * w[:, None], g
    def stretch(s, t):
        """share of the figure's triangles that are pulled or pressed beyond what a painted sleeve bears"""
        f = s.f; P, o = s.pose(t); V, _ = s.verts(t, P, o); T_ = f.T
        if not hasattr(s, "_M"): U = f.V[T_]; s._M = np.linalg.inv(np.stack([U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]], -1))
        U = V[T_]; G = np.stack([U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]], -1) @ s._M; w = np.linalg.svd(G, compute_uv=False); return float(((w[:, 0] > 1.7) | (w[:, 1] < .45)).mean() + 10 * (np.linalg.det(G) < .03).mean())      # a piece that is folded over shows as a torn edge: ten times as bad
    def far(s): return max(s.stretch(i / 12.) for i in range(0, int(s.T * 12), 2))
    def fit(s):
        """the largest deed this body bears without a fold: first the body, then the hand. A body that can go nowhere says it with the head, and the face says it stronger"""
        for k in (0, 1) if any(a["mine"] for a in s.arms) else (0,):
            if k == 0: s.bear[1] = 0. if any(a["mine"] for a in s.arms) else 1.
            for a in (1., .85, .7, .55, .4, .28, .18):
                s.bear[k] = a
                if s.far() < .05: break
            else: return False
        if s.actor and s.act in HEADUP:
            q = s.acted(s.T)
            if max(q["go"], q["arm"]) < SEEN["path"]:
                for h in (1., .7, .45, 0.):
                    s.headup = h * HEADUP[s.act]
                    if s.far() < .05: break
        return True
    def draw(s, st, t, td, n):
        P, o = s.pose(td); V, g = s.verts(td, P, o)
        if s.actor and s.act.endswith("_hand") and td > 1 / 12:
            Q, _ = s.pose(td - 1 / 12); z = next(a["z"] for a in s.arms if a["mine"])
            if np.hypot(*(P["wr" + z] - Q["wr" + z])) > 16: VS = [s.verts(td - 1 / 12 + k / 96, *s.pose(td - 1 / 12 + k / 96))[0] for k in range(8)]; st.streak(s.f, VS, s.d, 1.)
        st.layer(s.f, V, s.d, 1., boil=(n % 3, .20 * o["on"], 26.)); s.face(st, td, P, o, g)
    # ---- the face: the painted eyes, brows and mouth themselves, moved; a shut mouth opens as the painting draws open ones
    def mood(s, t, o):
        """from the painted feeling to the next one, on the word; stronger again on the second beat"""
        a, b = s.p.get("feels"), s.p.get("becomes") or s.p.get("feels"); a, b = a if a in MO else "calm", b if b in MO else "calm"; v = ease(t, s.b1, .26, .10, .18); w = (.68 * v + .34 * o["v2"]) * (1.25 if s.headup else 1.) * (1 if s.actor else .8) + .05 * o["breath"] + .18 * o["tr"] * noise(t, 6, 300 + s.i) * o["on"]; M = {}
        for q, z in MZ.items(): A, B = MO[a].get(q, z), MO[b].get(q, z); M[q] = z + ((B - z) - (.55 * (A - z) if a != b else 0)) * w
        return M
    def parts(s, t, o, g):
        """every painted part of the face at t: (part, how far from its painted place, width, height, angle, shut, bend, how far open)"""
        e = s.mood(t, o); r = s.r; ev = A_((.11 * np.clip(o["ex"], -1, 1), .07 * np.clip(o["ey"], -1, 1))) * r; L = blink(t, s.blinks, 0.); mid = np.mean([f["c"] for f in s.feat if f["kind"] == "eye"] or [s.c], 0); ne = sum(f["kind"] == "eye" for f in s.feat)
        for f in sorted(s.feat, key=lambda f: ("mouth", "eye", "brow").index(f["kind"])):
            d = (f["c"] - s.c) / s.half; b = max(0., 1 - float(d @ d)) ** .8; off = b * g * 1.25; sx = sy = 1.; ang = bend = gap = 0.; line = False
            if f["kind"] == "eye":
                off = off + ev; cl = max(L, 0.)
                if cl >= .9: line = True
                elif cl > .3: sy = .42; sx = 1.12
                else: sy = e["big"] * (1 - .75 * max(0., e["lid"])); sx = e["big"] ** .5
                off = off + (0, f["h"] * (1 - sy) * .55)
            elif f["kind"] == "brow":
                inn = np.sign(mid[0] - f["c"][0]) if ne > 1 else (1. if s.p.get("seen") == "side" and s.c[0] < mid[0] else -1.); up = float(np.clip(r * (e["by"] + (e["bi"] + e["bo"]) / 2), -f["fall"], f["rise"])); tip = float(np.clip((e["bi"] - e["bo"]) * r, -2 * (f["fall"] + up) - .02 * r, 2 * (f["rise"] - up) + .02 * r)); off = off + ev * .35 + (0, -up + (L > .3) * .02 * r); ang = math.degrees(math.atan2(-tip * inn, max(f["w"] * 1.6, 1.)))
            else:
                off = off + ev * .3; sx, sy, bend = e["mw"], e["mh"], e["mc"] * r; say = o["say"]; q = o["beat"] if "beat" in o else abs(noise(t, 6.5, 400 + s.i)) ** .7
                if s.open:
                    if say > .05: sy = mix(sy, (.42 + .8 * q) * max(1., sy), say); sx = mix(sx, (1.08 - .2 * q) * sx, say)
                    else: sy *= 1 + .07 * o["on"] * noise(t, 2.4, 500 + s.i)
                else: sy = 1.; gap = r * max(e["mo"], .24 * q * say)
            yield f, off, sx, sy, ang, line, bend, gap
    def face(s, st, t, P, o, g):
        if not s.feat: return
        A, tt = s.f.headmat(P)
        for f, off, sx, sy, ang, line, bend, gap in s.parts(t, o, g):
            if gap > .035 * s.r: s.hole(st, f, A, tt, off, gap, sx)
            else: s.stamp(st, f, A, tt, off, sx, sy, ang, line, bend)
    def acted(s, T):
        """how far this person acts, in radii of the head, measured on the person's own body: the camera, blinks, the eyes' wandering, breath and a sway of the whole figure do not count. face = the brow or mouth that goes farthest from its
        painted form, arm = the wrist against its own trunk, head = the crown against the trunk, turn = how far the face goes round on the ball of the head, body = the head against the place on which the person stands"""
        b = dict(face=0., arm=0., head=0., turn=0., body=0., go=0.); F0 = None
        for i in range(int(T * 12) + 1):
            t = i / 12; P, o = s.pose(t); F = [(f["w"], f["h"], off, sx, sy, ang, bend, gap) for f, off, sx, sy, ang, line, bend, gap in (s.parts(t, {**o, "ex": 0., "ey": 0.}, A_((0., 0.))) if s.feat else ()) if f["kind"] != "eye"]
            up = P["neck"] - P["hip"]; w = math.atan2(up[1], up[0]); R = A_(((math.cos(w), math.sin(w)), (-math.sin(w), math.cos(w)))); q = dict(arm=[R @ (P["wr" + z["z"]] - P["neck"]) for z in s.arms if "wr" + z["z"] in P], head=[R @ (P["head"] - P["neck"])], turn=[np.broadcast_to(np.float64(s.verts(t, P, o)[1]), (2,))], body=[P["head"] - P["low"]], go=[P["head"].copy()])
            if F0 is None: F0, q0 = F, q; continue
            b["face"] = max([b["face"], *(float(np.hypot(*(x[2] - y[2])) + abs(x[3] - y[3]) * x[0] / 2 + abs(x[4] - y[4]) * x[1] / 2 + abs(math.sin(math.radians(x[5] - y[5]))) * x[0] / 2 + abs(x[6] - y[6]) + abs(x[7] - y[7])) / s.r for x, y in zip(F, F0))])
            for k in q: b[k] = max([b[k], *(float(np.hypot(*(x - y))) / s.r for x, y in zip(q[k], q0[k]))])
        return {k: round(v, 3) for k, v in b.items()}
    def hole(s, st, f, A, tt, off, gap, sx):
        """a shut mouth that opens: ink outline, dark inside, tongue"""
        c = f["c"] + off + (0, .30 * gap); w = float(np.clip(f["w"] * .8, .10 * s.r, .30 * s.r)) * sx; h = gap / 2; a = np.linspace(0, TAU, 41); q = np.stack([w * np.cos(a), h * np.sin(a) * np.where(np.sin(a) < 0, .8, 1.15)], 1); z = A_(st.to((c + q) @ A.T + tt, s.d)); tg = A_(st.to((c + A_((0, h * .95)) + np.stack([w * .62 * np.cos(a), h * .62 * np.sin(a)], 1)) @ A.T + tt, s.d)); th = .030 * s.r * st.k * st.cam.z; x0, y0 = np.maximum(0, np.floor(z.min(0) - th - 2)).astype(int); x1, y1 = np.ceil(z.max(0) + th + 3).astype(int); x1, y1 = min(st.W, x1), min(st.H, y1)
        if x1 <= x0 or y1 <= y0: return
        F = lambda P_, grow=0: (lambda m: (cv2.fillPoly(m, [((P_ - (x0, y0)) * 32).round().astype(np.int32)], 255, cv2.LINE_AA, 4), cv2.polylines(m, [((P_ - (x0, y0)) * 32).round().astype(np.int32)], True, 255, max(1, int(round(grow * 2))), cv2.LINE_AA, 4) if grow else 0, cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255)[-1])(np.zeros(((y1 - y0) * 2, (x1 - x0) * 2), np.uint8)); o, i = F(z, th), F(z); im = st.im[y0:y1, x0:x1]; k = np.float32(s.p["skin"]).mean() / 190.; im *= 1 - o; im += o * np.float32(f["ink"]); i = np.clip(i * 1.6 - .6, 0, 1); im *= 1 - i; im += i * np.float32((52, 34, 118)) * k; u = F(tg) * i; im *= 1 - u; im += u * np.float32((96, 84, 222)) * k
    def stamp(s, st, f, A, tt, off, sx, sy, ang, line, bend=0.):
        c = f["c"]
        if line:
            x = np.linspace(-1, 1, 11); w = float(f["w"]) * 1.12; q = np.stack([x * w, .30 * w * (1 - x * x) + f["h"] * .12], 1) + c + off; p = st.to(q @ A.T + tt, s.d); m = np.zeros((st.H, st.W), np.uint8); th = max(1., min(.022 * s.r, .30 * min(f["w"], f["h"])) * st.k * st.cam.z * 2); x0, y0 = np.floor(p.min(0) - th - 2).astype(int); x1, y1 = np.ceil(p.max(0) + th + 3).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(st.W, x1), min(st.H, y1)
            if x1 <= x0 or y1 <= y0: return
            m = np.zeros(((y1 - y0) * 2, (x1 - x0) * 2), np.uint8); cv2.polylines(m, [((p - (x0, y0)) * 32).round().astype(np.int32)], False, 255, int(round(th * 2)), cv2.LINE_AA, 4); a = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255; im = st.im[y0:y1, x0:x1]; im *= 1 - a; im += a * np.float32(f["ink"]); return
        th = math.radians(ang); R = A_(((math.cos(th), -math.sin(th)), (math.sin(th), math.cos(th)))) @ np.diag((sx, sy)); h, w = f["tex"].L[0].shape[:2]; u0 = A_((f["x0"] / KX, f["y0"] / KY)); g = lambda q: st.to((((u0 + A_(q) / (KX, KY)) - c) @ R.T + c + off) @ A.T + tt, s.d); C = g([(0, 0), (w, 0), (0, h), (w, h)]); M = np.stack([(C[1] - C[0]) / w, (C[2] - C[0]) / h], 1); bx = A_(f["box"]) - (f["x0"], f["y0"], f["x0"], f["y0"]); e_ = 9 + abs(bend) * KY; K = g([(bx[0] - 9, bx[1] - e_), (bx[2] + 9, bx[1] - e_), (bx[0] - 9, bx[3] + e_), (bx[2] + 9, bx[3] + e_)]); x0, y0 = np.maximum(0, np.floor(K.min(0)).astype(int) - 1); x1, y1 = np.ceil(K.max(0)).astype(int) + 2; x1, y1 = min(st.W, x1), min(st.H, y1)
        if x1 <= x0 or y1 <= y0: return
        I = np.linalg.inv(M); X, Y = np.meshgrid(np.arange(x0, x1) + .5 - C[0][0], np.arange(y0, y1) + .5 - C[0][1]); mx = (I[0, 0] * X + I[0, 1] * Y - .5).astype(np.float32); my = (I[1, 0] * X + I[1, 1] * Y - .5).astype(np.float32)
        if bend: my += (bend * KY * (np.minimum(((mx - (bx[0] + bx[2]) / 2) / max(1, (bx[2] - bx[0]) / 2)) ** 2, 1.6) - .4)).astype(np.float32)
        q = f["tex"].at(mx, my, math.sqrt(abs(np.linalg.det(M))), cv2.BORDER_CONSTANT).astype(np.float32); a = q[..., 3:] / 255; im = st.im[y0:y1, x0:x1]; im *= 1 - a; im += q[..., :3]
# ------------------------------------------------------------------ the world: water, light, what hangs and flies, the crowd
class World:
    def __init__(s, n, e, words, T, seed):
        s.e, s.T, s.seed = e, T, seed; s.tex, s.tex0 = Tex(pic(n + "_back.jpg")), Tex(pic(n + "_x.jpg")); s.tex.wet = np.ones((VH // 2, VW // 2), np.float32); d = cv2.imread(f"{puppet.SRC}{n}_depth.png", 0); s.depth = cv2.GaussianBlur(d.astype(np.float32) / 255, (0, 0), 14); s.raw = d.astype(np.float32) / 255; s.X, s.Y = np.meshgrid((np.arange(GW) + .5) * VW / GW, (np.arange(GH) + .5) * VH / GH); s.water = None; i = cv2.resize(pic(n + "_x.jpg"), (GW, GH), interpolation=cv2.INTER_AREA).astype(np.float32); s.small = i
        if find.num(e.get("water"), 4):
            b = e["water"]; w = cv2.resize(puppet.wet(Tex(pic(n + "_back.jpg"))), (GW, GH)); m = s.box(b, 14, top=8); s.water = m * w; s.y0 = b[1]
        s.swings = []
        for k, q in enumerate(e.get("swings") or []):
            b = q["box"]; top = A_(q["top"]); J = dict(a=top, b=A_(((b[0] + b[2]) / 2, b[3]))); s.swings.append(Fig(n, "", J, [("hang", "a", "b", 40, 1)], cell=14., tex=pic(n + "_x.jpg"), mask=cv2.imread(f"{puppet.SRC}{n}_s{k}.png", 0).astype(np.float32) / 255))
        s.glide = None
        if e["deed"].get("kind") == "glide" and os.path.exists(f"{puppet.SRC}{n}_g.png"):
            th = e["deed"]["thing"]; b = th["box"]; c = A_(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); m = cv2.imread(f"{puppet.SRC}{n}_g.png", 0); f = Fig(n, "", dict(a=c, b=c + (0, (b[3] - b[1]) / 2)), [("one", "a", "b", 9999., 1)], cell=14., tex=pic(n + "_x.jpg"), mask=m.astype(np.float32) / 255); z = s.raw[cv2.resize(m, s.raw.shape[::-1], interpolation=cv2.INTER_AREA) > 128]
            q = s.small[(s.X > b[0] - 20) & (s.X < b[2] + 20) & (s.Y > b[3]) & (s.Y < b[3] + 40)]; dust = np.percentile(q, 85, axis=0) if len(q) > 9 else A_((235, 235, 235)); s.glide = dict(fig=f, c=c, to=A_(e["deed"]["to"]), size=float(th.get("size") or 1), on=str(th.get("on") or "ground"), rolls=bool(th.get("rolls")), w=b[2] - b[0], h=b[3] - b[1], d=float(np.clip(.25 + .5 * np.median(z), .2, .8)) if len(z) else .4, dust=np.clip(dust * .5 + 125, 0, 255), rests=bool(re_(r"\b(stops?|stands? still|halts?|comes? to rest|settles?)\b", words)))
        s.fly = [(A_(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)), max(b[2] - b[0], b[3] - b[1]) * .62 + 4, j) for j, b in enumerate([b for b in e.get("flying") or [] if find.num(b, 4) and max(b[2] - b[0], b[3] - b[1]) < 130][:12])]; g = e.get("glow"); s.glow = g if find.num(g, 4) else None
        if s.glow: q = s.small[(s.X > g[0]) & (s.X < g[2]) & (s.Y > g[1]) & (s.Y < g[3])]; z = q.max(1) - q.min(1) + .5 * q.max(1); s.gcol = np.median(q[z > np.percentile(z, 85)], 0) if len(q) > 20 else A_((255, 230, 180)); s.gcol = s.gcol / max(s.gcol.max(), 1) * 255
        s.lamps = [l for l in e.get("lamps") or [] if find.num(l, 3)][:8]; s.crowd = e.get("crowd") if find.num(e.get("crowd"), 4) else None; s.rain = bool(re_(r"\b(rain|downpour|storm of rain)", words)) and not re_(r"no rain|without rain|clear air", words); s.snow = bool(re_(r"\bsnow(?:ing|flakes?| falls?)\b", words)); s.R = rnd(seed + 5).random((60, 5))
    def box(s, b, soft, top=None): a = lambda v: np.clip(v, 0, 1); t = top or soft; return (sm(a((s.X - b[0]) / soft + (b[0] < 8))) * sm(a((b[2] - s.X) / soft + (b[2] > VW - 8))) * sm(a((s.Y - b[1]) / t + (b[1] < 8))) * sm(a((b[3] - s.Y) / soft + (b[3] > VH - 8)))).astype(np.float32)
    def field(s, t):
        """where each place of the background looks for its colour (units)"""
        on = float(sm(t / .5)); dx, dy = np.zeros_like(s.X), np.zeros_like(s.X); X, Y = s.X, s.Y
        if s.water is not None:
            z = np.clip((Y - s.y0) / 260., .12, 1.); L = 20 + 70 * z; q = s.water * on; dx += q * (3.4 * z * np.sin(Y / (L * .32) + 2.6 * t) + 1.8 * z * np.sin(X / L + Y / (L * .5) - 2.1 * t)); dy += q * (2.0 * z * np.sin(X / (L * 1.3) + 2.2 * t) + 1.3 * z * np.sin(X / (L * .6) - 3.1 * t + Y / L))
        if s.crowd:
            b = s.crowd; m = s.box(b, 24) * np.clip((b[3] - Y) / max(1, b[3] - b[1]) * 1.4, 0, 1) * on; h = max(4., (b[3] - b[1]) * .016); k = np.floor(X / 34.); ph = np.sin(k * 12.9898) * 43758.5453; ph = (ph - np.floor(ph)) * TAU; ph = cv2.GaussianBlur(ph, (0, 0), 4.); dy += m * h * 1.15 * np.sin(TAU * 1.35 * t + ph); dx += m * h * .6 * np.sin(TAU * .7 * t + ph * 1.7)
        for c, w, j in s.fly:
            a, b, c_, d_, e_ = s.R[j]; g = np.exp(-(((X - c[0]) ** 2 + (Y - c[1]) ** 2) / (w * 1.25) ** 2) ** 2); v = A_((8 * (a - .5), 9 * (.4 + b))) * (t / s.T) + A_((math.sin(t * 2.2 + c_ * 9) - math.sin(c_ * 9), math.sin(t * 2.9 + d_ * 9) - math.sin(d_ * 9))) * 1.6; th = .10 * (e_ - .3) * t; dx -= g * (v[0] - th * (Y - c[1])); dy -= g * (v[1] + th * (X - c[0]))
        return np.float32(dx), np.float32(dy)
    def still(s, st, moved):
        """where the painting still lies as it was: 1 where nobody has moved, 0 where somebody is more than a line's width away from his painted place. moved: [(painted places, places now, depth)]; what the camera's depth moves counts too"""
        num, den = np.zeros((GH, GW), np.float32), np.zeros((GH, GW), np.float32)
        for a, b, d in moved: g = cv2.remap(s.depth, np.float32(np.clip(a[:, 0], 0, VW - 1) * s.depth.shape[1] / VW)[None], np.float32(np.clip(a[:, 1], 0, VH - 1) * s.depth.shape[0] / VH)[None], 1)[0]; far = np.hypot(*(st.to(b, d) - st.to(a, g)).T) / (st.k * st.cam.z); i = (np.clip(a[:, 1] * GH / VH, 0, GH - 1).astype(int), np.clip(a[:, 0] * GW / VW, 0, GW - 1).astype(int)); np.add.at(num, i, far.astype(np.float32)); np.add.at(den, i, 1.)
        d = cv2.GaussianBlur(num, (0, 0), 4) / np.maximum(cv2.GaussianBlur(den, (0, 0), 4), 1e-6); return np.exp(-(d / 1.3) ** 2)
    def back(s, st, t, moved=()):
        dx, dy = s.field(t)
        def warp(mx, my): u, v = mx * (GW / VW) - .5, my * (GH / VH) - .5; return mx + cv2.remap(dx, u, v, 1, borderMode=cv2.BORDER_REPLICATE), my + cv2.remap(dy, u, v, 1, borderMode=cv2.BORDER_REPLICATE)
        hang = []
        for j, f in enumerate(s.swings): P = f.rest(); rot(f, P, "a", float(sm(t / .4)) * 3.4 * math.sin(TAU * t / 1.9 + j)); hang.append((f, f.verts(P)))
        if s.glide: q = s.glide["fig"].V; moved = [*moved, (q, q + (99. if t > .15 else 0.), s.glide["d"])]
        st.back(s.tex, s.depth, warp, whole=(s.tex0, s.still(st, [*moved, *((f.V, V, .25) for f, V in hang)])))
        for f, V in hang: st.layer(f, V, .25)
        if s.glide: s.glides(st, t)
    def glides(s, st, t):
        """one solid thing goes its way: it sets off softly, keeps its pace (or comes to rest when the words say so), rocks on water, trembles on the ground, and throws up a little of what it goes over"""
        g = s.glide; x = float(np.clip((t - .12) / max(.5, s.T - .12), 0, 1)); q = .25
        if g["rests"]: x = min(1., x / .8); u = x * x * (3 - 2 * x) * .35 + (1 - (1 - x) ** 2) * .65
        else: u = (x * x / (2 * q) if x < q else x - q / 2) / (1 - q / 2)
        k = g["size"] ** u; go = g["to"] - g["c"]; v = float(np.hypot(*go)) / s.T * (1. if x < 1 else 0.) * float(sm(t / .5)); c = g["c"] + go * u; a = 0.; soft = float(sm(t / .5))
        if g["on"] in ("water", "air"): c = c + A_((0, 2.6 * math.sin(2.3 * t) * soft)); a = 1.3 * math.sin(1.7 * t) * soft
        else: c = c + A_((0, -.8 * abs(math.sin(23 * t)) * min(1., v / 60.)))
        if g["rolls"]: a = math.degrees(float(np.hypot(*go)) * u / max(8., g["h"] / 2)) * (1 if go[0] >= 0 else -1)
        f = g["fig"]; r = math.radians(a); R = A_(((math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r)))) * k; low = c + (0, g["h"] / 2 * k); W, H = VW // 4, VH // 4; z = st.k * st.cam.z
        if g["on"] != "air":      # its shadow goes with it
            p = st.to(low, g["d"]); X, Y = np.meshgrid((np.arange(W) + .5) * st.W / W, (np.arange(H) + .5) * st.H / H); m = np.float32(.42 * np.exp(-(((X - p[0]) / (.50 * g["w"] * k * z)) ** 2 + ((Y - p[1]) / (max(5., .085 * g["w"] * k) * z)) ** 2) ** 1.5)); st.im *= 1 - cv2.resize(m, (st.W, st.H), interpolation=cv2.INTER_LINEAR)[..., None]
        st.layer(f, (f.V - g["c"]) @ R.T + c, g["d"])
        if g["on"] != "air" and v > 25:
            m = fx.new(st); back = low - A_((np.sign(go[0]) * .46 * g["w"] * k, 0)) * (abs(go[0]) > .3 * abs(go[1]))
            for a_, b_, c_, d_, e_ in s.R[:34]:
                w = (t * 1.7 + a_) % 1.; p = st.to(back + A_(((b_ - .5) * 26 - np.sign(go[0]) * (26 + 60 * c_) * w, -(16 + 46 * d_) * min(1.6, v / 90.) * w * (1.25 - w) * 2)) * k, g["d"]); cv2.circle(m, (int(p[0] * 16), int(p[1] * 16)), int((1.2 + 2.6 * e_) * (1 - .5 * w) * k * z * 16), int(215 * (1 - w) * soft * min(1., v / 70.)), -1, cv2.LINE_AA, 4)
            fx.put(st, m, tuple(float(q_) for q_ in g["dust"]), .9)
    def light(s, st, t):
        """lamps that breathe, a glow that beats with rings going out from it"""
        on = float(sm(t / .4)); W, H = VW // 4, VH // 4; X, Y = np.meshgrid((np.arange(W) + .5) * st.W / W, (np.arange(H) + .5) * st.H / H); M = np.ones((H, W), np.float32); k = st.k * st.cam.z
        for j, (x, y, r) in enumerate(s.lamps): p = st.to(A_((x, y)), .3); R = (max(r, 10) * 4.2) * k; M += np.float32(on * (.13 * noise(t, 7, 600 + j) + .08 * noise(t, 2.3, 700 + j)) * np.exp(-((X - p[0]) ** 2 + (Y - p[1]) ** 2) / R ** 2))
        C = np.dstack([M] * 3)
        if s.glow:
            b = s.glow; c = st.to(A_(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)), .3); rx, ry = (b[2] - b[0]) / 2 * k, (b[3] - b[1]) / 2 * k; d = np.hypot((X - c[0]) / rx, (Y - c[1]) / ry); beat = math.sin(TAU * t / 1.15); z = np.exp(-(d / 1.25) ** 2); C += (on * .20 * beat * z)[..., None] * np.float32(s.gcol / 255); u = (t / 1.15) % 1; ring = np.exp(-((d - .15 - 1.15 * u) / .07) ** 2) * (1 - u) * on * .42; st.im += cv2.resize(np.float32(ring), (st.W, st.H), interpolation=cv2.INTER_LINEAR)[..., None] * np.float32(s.gcol)
        if s.lamps or s.glow: st.im *= cv2.resize(C, (st.W, st.H), interpolation=cv2.INTER_LINEAR)
    def air(s, st, t):
        on = float(sm(t / .5))
        if s.rain: fx.rain(st, t, .7)
        m = fx.new(st); k = st.k * st.cam.z
        for a, b, c, d, e in s.R[:46 if s.snow else 26]:      # dust in the light, or snow
            v = 60 if s.snow else -7; y = (b * VH + v * (.5 + d) * t) % (VH + 20) - 10; x = (a * VW + 14 * math.sin(t * (.5 + c) + e * 9) + (18 if s.snow else 5) * t) % VW; p = st.to(A_((x, y)), .5 + .5 * c); cv2.circle(m, (int(p[0] * 16), int(p[1] * 16)), int((1.8 + 3 * c if s.snow else .7 + .9 * c) * k * 16), int((230 if s.snow else 120) * (.5 + .5 * math.sin(t * 1.9 + e * 9))), -1, cv2.LINE_AA, 4)
        if s.snow or s.lamps: fx.put(st, m, (255, 250, 245) if s.snow else (150, 214, 255), (.9 if s.snow else .5) * on, add=not s.snow)
def re_(p, t): import re; return re.search(p, t, re.I)
# ------------------------------------------------------------------ the scene
class Scene:
    def __init__(s, D, n):
        j = json.load(open(f"{D}/{n}.json", encoding="utf-8")); L = json.load(open(f"{D}/layers/{n}.json", encoding="utf-8")); s.why, s.act, e = L["why"], L["act"], L.get("eye"); s.n = n; s.words = j["words"]
        if not s.act: return
        s.T = T = float(j["seconds"]); seed = int(j.get("seed", 1)); d = e["deed"]; said = find.deed_words(j["words"]); slow = bool(re_(r"\b(slow|slowly|gently|a little|softly|heav)", said)) or s.act in ("rise", "sink"); at = .55 if T > 2.5 else .35; at = float(np.clip(j.get("beat", at), .3, max(.3, T - 1.4))); s.plan = dict(at=at, act=s.act, b2=at + 1.6, dir=1., dur=min(1.6, .36 * T) if slow else .46, arm=d.get("arm"), pump=bool(re_(r"\bpump|wave|shake|brandish", said))); who = d.get("who") or 0; to = d.get("to") if find.num(d.get("to"), 2) and any(d["to"]) else None
        s.aim = dict(d["thing"], to=d["to"]) if s.act == "aim" else None; s.ring = None
        s.world = World(n, e, j["words"], T, seed); s.P = []
        for i, p in enumerate(e["people"]):
            a = i == who and s.act not in find.FREE; s.plan["dir"] = float(np.sign((to[0] if to else 0) - (p["head"][0] + p["head"][2]) / 2) or 1) if a else s.plan["dir"]; h = e["people"][who]["head"] if e["people"] else None; tg = to if a else ([(h[0] + h[2]) / 2, (h[1] + h[3]) / 2] if s.act not in find.FREE else to if s.act == "glide" else None); q = Person(n, i, p, s.act, T, seed, tg, a, s.plan); m = s.f_depth(p, s.world.raw, n, i); q.d = m; s.P.append(q)
        s.P.sort(key=lambda q: -q.p["near"]); ds = .2
        for q in s.P: q.d = ds = max(ds + .03, min(.85, q.d))
        # the crop law: the whole painting first and long enough for the deed, then near to the face (and the hand) for the second beat
        A = next((q for q in s.P if q.actor), None) or max((q for q in s.P if q.feat), key=lambda q: q.r, default=None); s.cut = None; s.a0 = Cam(push=.0); s.a1 = Cam(VW / 2, VH / 2, 1.02, 0, 0, 0, .10)
        if s.world.glide: q = s.world.glide["to"]; s.a1 = Cam(mix(VW / 2, q[0], .22), mix(VH / 2, q[1], .22), 1.14, 0, 0, 0, .14)
        if A is None: return
        h = A.p["head"]; r = A.r; bx = [h[0] - .35 * r, h[1] - .25 * r, h[2] + .35 * r, h[3] + .7 * r]; J = A.f.J      # with hair, hat and collar: who it is stays in the picture
        for z in [a["z"] for a in A.arms if a["mine"] or a["z"] == A.acc]: q = J["ha" + z]; bx = [min(bx[0], q[0] - .4 * r), min(bx[1], q[1] - .9 * r), max(bx[2], q[0] + .4 * r), max(bx[3], q[1] + .4 * r)]
        c = A_(((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)); z = float(min(VW / (1.25 * (bx[2] - bx[0])), VH / (1.25 * (bx[3] - bx[1])))); s.a1 = Cam(mix(VW / 2, c[0], .10), mix(VH / 2, c[1], .10), 1.03, 0, 0, 0, .10)
        zm = FACE if A.feat and s.act == "still" else NEAR; best = None      # a near view cuts nobody through the face: every head is whole in it or quite outside
        for zz in np.arange(min(z, zm), 1.17, -.06):
            hw, hh = VW / 2 / zz, VH / 2 / zz
            for dx in np.linspace(-.5, .5, 9):
                for dy in np.linspace(-.5, .5, 9):
                    x, y = float(np.clip(c[0] + dx * hw, hw, VW - hw)), float(np.clip(c[1] + dy * hh, hh, VH - hh))
                    if bx[0] < x - hw - 2 and bx[0] > 2 or bx[2] > x + hw + 2 and bx[2] < VW - 2 or bx[1] < y - hh - 2 and bx[1] > 2 or bx[3] > y + hh + 2 and bx[3] < VH - 2: continue
                    bad = 0
                    for q in s.P:
                        if q is A: continue
                        f, g = [max(0, min(b[2], x + hw) - max(b[0], x - hw)) * max(0, min(b[3], y + hh) - max(b[1], y - hh)) / max(1, (b[2] - b[0]) * (b[3] - b[1])) for b in (q.p["head"], q.p["box"])]; bad += .04 < f < .96 or f <= .04 and g > .12      # and nobody stands there without a head
                    for b in e.get("alone") or []:
                        if find.num(b, 4): f = max(0, min(b[2], x + hw) - max(b[0], x - hw)) * max(0, min(b[3], y + hh) - max(b[1], y - hh)) / max(1, (b[2] - b[0]) * (b[3] - b[1])); bad += .05 < f < .95
                    if not bad: k_ = zz - .9 * math.hypot(dx, dy); best = max(best, (k_, zz, x, y)) if best else (k_, zz, x, y)
        if best: _, z, *c = best; c = A_(c)
        if T >= FULL + 1.2 and best and A.act not in ("swing", "aim"):
            cut = float(np.clip(max(FULL, at + s.plan["dur"] + .75), FULL, T - 1.2)); s.cut = round(cut * FPS) / FPS; z = min(z, FACE if T - s.cut <= LONG else NEAR); s.b0, s.b1 = Cam(c[0], c[1], z / 1.05, 0, 0, 0, .08), Cam(c[0], c[1] - 3, z, 0, 0, 0, .12); s.plan["b2"] = s.cut + min(.55, .3 * (T - s.cut)); near = [q for q in s.P if abs(q.c[0] - c[0]) < VW / 2 / z and abs(q.c[1] - c[1]) < VH / 2 / z]
        else: s.plan["b2"] = min(at + s.plan["dur"] + 1.0, T - .9)
        for q in s.P: d_ = s.plan["b2"] + q.lag - q.b2; q.blinks = sorted([b for b in q.blinks if abs(b - q.b2 - d_) > .5 and abs(b - q.b2 + .06) > 1e-6] + [q.b2 + d_ - .06]); q.b2 += d_
    def f_depth(s, p, d, n, i):
        m = cv2.resize(cv2.imread(f"{puppet.SRC}{n}_p{i}.png", 0), (d.shape[1], d.shape[0]), interpolation=cv2.INTER_AREA) > 128; return float(np.clip(.25 + .5 * np.median(d[m]), .25, .8)) if m.any() else .5
    def glass(s):
        """the round edge of the glass, found by the jump of the light round the told circle: (middle, radius)"""
        b = s.aim["box"]; c = A_(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); r = (b[2] - b[0] + b[3] - b[1]) / 4; g = cv2.GaussianBlur(cv2.resize(pic(s.n + "_x.jpg"), (VW, VH), interpolation=cv2.INTER_AREA), (0, 0), 1).astype(np.float32).mean(2); a = np.linspace(0, TAU, 120, endpoint=False); F_ = []
        for dr in range(-9, 8):
            for dx in range(-6, 7, 2):
                for dy in range(-6, 7, 2):
                    v = [cv2.remap(g, np.float32(c[0] + dx + (r + dr + q) * np.cos(a))[None], np.float32(c[1] + dy + (r + dr + q) * np.sin(a))[None], 1, borderMode=cv2.BORDER_REPLICATE)[0] for q in (-2, 2)]; z = float(np.minimum(np.abs(v[0] - v[1]), 60).mean()) - .15 * (abs(dr) + abs(dx) + abs(dy)); F_.append((z, r + dr, c + (dx, dy)))
        _, r, c = max(F_, key=lambda q: q[0])
        h = f"{puppet.SRC}{s.n}_h.png"; s.hairs = cv2.imread(h, -1) if os.path.exists(h) else None; return c, r
    def aimed(s, st, t, td, n):
        """the view in the round glass slides to its aim and comes nearer: what stood at the edge never leaves a gap, the glass itself and all round it stay where they are"""
        if s.ring is None: s.ring = s.glass()
        c, R = s.ring; st.begin(Cam(VW / 2, VH / 2, 1.)); s.layers(st, t, td, n); out = st.im; R_ = R + .5; v = A_(s.aim["to"]) - c; L = max(1., float(np.hypot(*v))); z1 = min(NEAR, R_ / max(1., R_ - L)) * 1.02; off1 = -v / L * min(z1 * L, (z1 - 1) * R_); at = s.plan["at"]; d = max(.9, min(2.2, .45 * s.T)); u = float(keys(t, [(at - .22, 0.), (at, -.02), (at + d * .8, 1.02, "s"), (at + d, 1.)])); u = max(0., u); z = 1 + (z1 - 1) * u; on = float(sm((t - at - d) / .6)); off = off1 * u
        off = off * min(1., (z - 1) * R_ / max(1e-6, float(np.hypot(*off)))) if u > 0 else off * 0; off = off + on * A_((math.sin(t * 1.5), .7 * math.sin(t * 2.3 + 1))) * .010 * R * min(1., max(0., (z - 1) * 4))      # the hand that aims breathes
        p = (VC + z * c - c - off) / z; st.begin(Cam(p[0], p[1], z)); s.layers(st, t, td, n); k = st.k; Y, X = np.mgrid[0:st.H, 0:st.W].astype(np.float32); m = np.clip((R_ * k - np.hypot(X + .5 - c[0] * k, Y + .5 - c[1] * k)) / (2.5 * k) + .5, 0, 1)[..., None]
        s.seen = m[..., 0]
        if s.hairs is not None: h = cv2.resize(s.hairs, (st.W, st.H), interpolation=cv2.INTER_AREA).astype(np.float32); a = h[..., 3:] / 255; st.im = st.im * (1 - a) + h[..., :3] * a
        st.im = st.im * m + out * (1 - m); return st.out(*OUT)
    def apart(s):
        """nobody's eye or mouth goes behind the head of one who stands nearer, and two faces do not slide into one another: what the painting shows of a face stays seen. Both go less far until it does"""
        def hid(w, q, t):
            P, _ = w.pose(t); Q, _ = q.pose(t); A, tt = w.f.headmat(P); c = Q["head"]; X = A_([f["c"] + (k * f["w"], l * f["h"]) for f in w.feat if f["kind"] != "brow" for k, l in ((0, 0), (1, 0), (-1, 0), (0, 1))]); return np.hypot(*(((X @ A.T + tt) - c) / (1.04 * q.half)).T) < 1
        for i, w in enumerate(s.P):
            for q in s.P[i + 1:] if any(f["kind"] != "brow" for f in w.feat) else ():
                was = hid(w, q, 0.); T_ = [k / 12 for k in range(0, int(s.T * 12), 2)]
                for k in range(16):
                    if not any((hid(w, q, t) & ~was).any() for t in T_): break
                    v = (w, q)[k % 2]; v.bear[0] *= .8
    def layers(s, st, t, td, n):
        s.world.back(st, t, [(q.f.V, q.verts(td, *q.pose(td))[0], q.d) for q in s.P])
        for q in s.P: q.draw(st, t, td, n)
        s.world.light(st, t); s.world.air(st, t)
    def frame(s, st, t):
        n = int(t * 12 + 1e-6); td = n / 12.
        if s.aim: return s.aimed(st, t, td, n)
        if s.cut and t >= s.cut - 1e-6: u = (t - s.cut) / (s.T - s.cut); c = lens(s.b0, s.b1, u)
        else: u = t / (s.cut or s.T); c = lens(s.a0, s.a1, float(sm(u)))
        st.begin(c); s.layers(st, t, td, n); return st.out(*OUT)
OUT = [int(v) for v in os.environ.get("OUT", f"{VW}x{VH}").split("x")]
def main():
    D, n, out = sys.argv[1:4]; t0 = time.time(); s = Scene(D, n); rp = f"{os.path.splitext(out)[0]}.report.json"; rep = dict(name=n, movement=s.act, refused=s.why)
    if not s.act: json.dump(rep, open(rp, "w"), indent=1); print(n, "REFUSED:", s.why); return
    st = Stage(*[int(v) for v in os.environ.get("SIZE", "1920x1080" if VW > VH else "1080x1920").split("x")]); rep["seconds"] = s.T; rep["cut"] = s.cut; rep["lands"] = round(s.plan["at"] + .72 * s.plan["dur"], 2) if find.blow(s.act, s.words) else None      # where a sound belongs
    fits = all([q.fit() for q in s.P]); s.apart()
    if out.endswith(".jpg"):
        F = [cv2.resize(s.frame(st, float(t)), (VW // 2, VH // 2), interpolation=cv2.INTER_AREA) for t in sys.argv[4:]]
        while len(F) % 3: F.append(F[0] * 0)
        cv2.imwrite(out, np.vstack([np.hstack(F[i:i + 3]) for i in range(0, len(F), 3)]), [1, 90]); return
    import beauty
    whole = Tex(pic(n + "_x.jpg")); N = round(s.T * FPS)
    def look(k):
        """every fifth picture beside the same piece of the painting, and how far the drawing of a body is stretched"""
        B = []
        for i in range(0, N, k):
            im = s.frame(st, i / FPS); ref = cv2.resize(beauty.piece(st, whole), OUT, interpolation=cv2.INTER_AREA)
            if s.aim: m = cv2.resize(s.seen, OUT, interpolation=cv2.INTER_AREA)[..., None] > .5; im = np.where(m, im, ref)      # only what is seen in the glass went
            r = beauty.ratio(im, ref); B.append(dict(t=round(i / FPS, 2), **{q: round(v, 3) for q, v in r.items()}))
        return B
    def dull():
        """acting in name only: a phone would show nobody do anything (SEEN), however large the deed is that the body bears (Person.fit). A thing that glides and the view in a glass are their own deed"""
        rep["acted"] = A = [dict(who=q.p.get("who"), does=q.actor, **q.acted(s.T)) for q in s.P]
        if not s.P or s.act in ("glide", "aim"): return ""
        d = next((q for q in A if q["does"]), A[0]) if s.act != "still" else max(A, key=lambda q: q["face"]); w = next((q for q in s.P if q.actor), s.P[0]); rep["bears"] = [dict(who=q.p.get("who"), body=q.bear[0], hand=q.bear[1], head_says_it=bool(q.headup)) for q in s.P]
        if s.act == "draw_close": T_ = s.plan["at"] + s.plan["dur"] + .3; d["near"] = round(max([0., *(float(np.hypot(*(q.c - w.c)) - np.hypot(*(q.pose(T_)[0]["head"] - w.pose(T_)[0]["head"]))) / w.r for q in s.P if q is not w and q.p.get("touches"))]), 3)
        if max(d["arm"], d["go"]) >= SEEN["path"] or d["face"] >= SEEN["face"] or sum((d["arm"] >= SEEN["arm"], d["go"] >= SEEN["go"], d["turn"] >= SEEN["turn"], d["face"] >= SEEN["small"])) >= 2: return ""
        return f"nobody would act so that a phone shows it ({s.act}: hand {d['arm']}, head {d['go']}, turn {d['turn']}, face {d['face']} radii of the head)"
    for a in (1., .8, .6, .45):
        AMT[0] = a; far = max(q.far() for q in s.P) if s.P else 0.; low = []
        if not fits or far >= .05: rep.setdefault("tries", []).append(dict(amount=a, stretch=round(far, 3))); continue
        B = look(10); low = [b for b in B if min(b["detail"], b["light"], b["colour"]) < .90]; rep.setdefault("tries", []).append(dict(amount=a, low=len(low), of=len(B), stretch=round(far, 3)))
        if len(low) <= .04 * len(B) and far < .05: break
    else: rep["movement"], rep["refused"] = "", "the moved picture does not stay as beautiful as the painting" if low else "a body would be pulled out of its shape"; json.dump(rep, open(rp, "w"), indent=1); print(json.dumps(rep)); return
    if why := dull(): rep["movement"], rep["refused"] = "", why; json.dump(rep, open(rp, "w"), indent=1); print(json.dumps(rep)); return
    p = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT[0]}x{OUT[1]}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=sp.PIPE); last, still, worst = None, 0, 0
    for i in range(N):
        im = s.frame(st, i / FPS); p.stdin.write(im.tobytes()); q = cv2.resize(im, (VW // 8, VH // 8), interpolation=cv2.INTER_AREA).astype(np.int16)
        if i == 0: o = cv2.resize(pic(n + "_x.jpg"), (VW // 2, VH // 2), interpolation=cv2.INTER_AREA); z = cv2.GaussianBlur(np.abs(cv2.resize(im, (VW // 2, VH // 2), interpolation=cv2.INTER_AREA).astype(np.float32) - o).max(2), (0, 0), 2); rep["first_picture_off"] = [round(float(z.mean()), 2), round(float(z.max()), 1)]
        still = still + 1 if last is not None and np.abs(q - last).mean() < .05 else 0; worst = max(worst, still); last = q
    p.stdin.close(); p.wait(); rep.update(frames=N, longest_still=worst, draw_s=round(time.time() - t0, 1)); json.dump(rep, open(rp, "w"), indent=1); print(json.dumps(rep))
if __name__ == "__main__": main()
