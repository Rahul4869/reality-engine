"""act.py: the actor. One figure found by eye.py + a list of acts in plain words with their moments -> the drawing for any moment.
Acts (each {who, do, at, ...}): breathe (always), look (dx,dy or at a figure), lean, step (to: units or a figure), pose (to: the next painting of the scene), talk (line), chew, laugh, sob, duck, brace (a blow), tremble, nod, shake_head, gesture, arm_up, sit_down, mood (angry, calm, bored, afraid, amazed, sad, happy, smug, strain).
Giant hands: come_down, hang, stop, lift, set_down, clench. Every deed has its lean before, its fast middle, its overshoot and its rest; what hangs loose follows by itself."""
import math, numpy as np
from puppet import *
A_ = np.float64
MOOD = dict(  # brow inner / outer / both, lid, eye size, mouth curve, mouth open, mouth width
    calm=dict(), angry=dict(bi=-.10, by=-.02, mc=-.07, lid=.08), bored=dict(lid=.36, bo=.03, mc=-.04), afraid=dict(bi=.13, by=.05, big=1.14, mo=.12, mw=.9, mc=-.05), amazed=dict(by=.13, big=1.16, mo=.20, mw=.62), sad=dict(bi=.13, bo=-.05, lid=.14, mc=-.09), happy=dict(by=.06, bo=-.02, mc=.17, mw=1.2, mo=.14), smug=dict(lid=.24, mc=.12, bo=.05, mt=-7), strain=dict(bi=-.11, by=-.04, lid=.22, mc=-.10, mw=1.15))
KEYS = ("bi", "bo", "by", "lid", "big", "mc", "mo", "mw", "mt")
BASE = dict(bi=0, bo=0, by=0, lid=0, big=1., mc=None, mo=0, mw=1., mt=0)
def deed(t, at, dur=.42, wind=.22, over=.12, back=.30):
    """0 -> 1 like an animator: a pull back before, a fast middle, too far, back"""
    a = at - wind; return keys(t, [(a - .14, 0.), (a + .02, -.13 * min(1, wind / .2)), (at, -.15 * min(1, wind / .2)), (at + dur * .55, 1 + over, "in"), (at + dur * .55 + back * .5, 1 - over * .3), (at + dur * .55 + back, 1.)])
def room(f, c):
    """how far a braid may swing: one that hangs beside a shoulder or an arm swings less, so that it never cuts through it"""
    R = f.__dict__.setdefault("_room", {})
    if c not in R:
        J = sorted(j for j in f.J if j[0] == c and j[1:].isdigit()); L = sum(np.hypot(*(f.J[b] - f.J[a])) for a, b in zip(J, J[1:])); D = [float(segd(np.float64(f.J[J[-1]][0]), np.float64(f.J[J[-1]][1]), f.J[b[1]], f.J[b[2]])) for b in f.B if b[0].startswith(("arm", "body"))]; R[c] = float(np.clip((min(D) - 14) / max(L, 1) * .9, .2, 1)) if D else 1.
    return R[c]
class Actor:
    """figs: the figure in each painting of the scene (same joints); acts: its own acts, times in film seconds; mouth: function(line, t)->(open, wide)"""
    def __init__(s, figs, acts, others=None, mouth=None, seed=0, sit=False, scale=None):
        s.F, s.acts, s.oth, s.mouth, s.sit = figs, sorted(acts, key=lambda a: a["at"]), others or {}, mouth, sit; r = rnd(seed + 11); s.ph = r.random(8) * TAU; f = figs[0]; s.size = scale or abs(f.J["head"][1] - f.J["hip"][1]); s.u = s.size / 150.
        b = 0.; s.blinks = []
        while b < 90: b += r.uniform(1.3, 3.6); s.blinks.append(b)
        s.hangs = {}; s.has = lambda *k: all(x in f.J for x in k)
    def poses(s): return [a for a in s.acts if a["do"] == "pose"]
    def where(s, w):
        if isinstance(w, (int, float)): return A_((w, 0))
        if isinstance(w, (list, tuple)): return A_(w)
        return A_(s.oth[w]) if w in s.oth else A_((0, 0))
    def mix_at(s, t):
        """which two paintings and how far between them"""
        k, u = 0, 0.
        for a in s.poses():
            v = deed(t, a["at"], a.get("dur", .40), a.get("wind", .24))
            if v >= .999 and t > a["at"] + .8: k, u = a.get("to", k + 1), 0.
            elif abs(v) > 1e-3: u = v; break
        return k, u
    def body(s, t):
        """joints for the moment t; -> (figure, joints, painting number)"""
        k, u = s.mix_at(t); A = s.F[k]; B = s.F[min(k + 1, len(s.F) - 1)]
        if abs(u) > 1e-3 and B is not A: f = A if u < .5 else B; P = between(f, None, A.rest(), B.rest(), u)
        else: f = A; P = f.rest()
        z = s.u; dx = dy = ln = hd = aA = aB = eA = eB = tr = 0.; fx_ = {}; feet = [k_ for k_ in ("aL", "aR") if k_ in P and s.has("hL", "kL")]; stp = {}; p = s.ph
        for a in s.acts:
            d, at, am = a["do"], a["at"], a.get("much", 1.); e = a.get("until", 1e9)
            if t < at - .5 or t > e + 1.: continue
            on = sm((t - at) / .25) * (1 - sm((t - e) / .3)); q = t - at
            if d == "lean": ln += deed(t, at, .5) * a.get("deg", 9) * am * (1 - sm((t - e) / .4))
            elif d == "look": v = s.where(a.get("to", 0)); w = v - P["head"] if a.get("to") in s.oth else v; hd += deed(t, at, .3, .10, .06) * float(np.clip(w[0] / 60., -1, 1) * 3 + np.clip(w[1] / 60., -1, 1) * 4 * np.sign(w[0] or 1)) * am * (1 - sm((t - e) / .3))
            elif d == "step":
                to = s.where(a.get("to", 60)); X = float(to[0] - P["hip"][0] - a.get("short", 0)) if a.get("to") in s.oth else float(to[0]); v = deed(t, at, .52, .28, .08, .36); dx += X * v; dy += z * (18 * np.exp(-((t - at + .06) / .11) ** 2) - 12 * np.exp(-((t - at - .13) / .07) ** 2) + 20 * np.exp(-((t - at - .32) / .09) ** 2)); ln += np.sign(X) * (-14 * np.exp(-((t - at + .05) / .11) ** 2) + 9 * np.exp(-((t - at - .13) / .08) ** 2) - 6 * np.exp(-((t - at - .34) / .09) ** 2)); lead = max(feet, key=lambda k_: P[k_][0] * np.sign(X)) if feet else None
                for k_ in feet: o = 0. if k_ == lead else .14; w = sm((q - o) / .27); stp[k_] = stp.get(k_, A_((0, 0))) + (X * w, -(48 if k_ == lead else 15) * z * math.sin(math.pi * np.clip((q - o) / .27, 0, 1)))
            elif d == "duck": v = settle(t, at, 1.6, 5) * (1 - sm((t - e) / .4)); dy += 12 * z * v * am; ln += 6 * v * am * a.get("side", 1); hd += 8 * v * am * a.get("side", 1)
            elif d == "brace": v = math.exp(-2.4 * q) * (1 - .45 * math.cos(TAU * 2.6 * q)) if q >= 0 else 0; dy += 20 * z * am * v; tr += am * math.exp(-2.6 * q) * (q >= 0); hd += 4 * am * v
            elif d == "tremble": tr += .7 * am * on
            elif d == "nod": hd += 8 * am * on * math.sin(TAU * 1.9 * q) * math.exp(-1.2 * max(q, 0))
            elif d == "shake_head": fx_["yaw"] = fx_.get("yaw", 0) + 16 * am * on * math.sin(TAU * 1.7 * q)
            elif d == "laugh": v = abs(math.sin(TAU * 2.2 * q)) * on * am; dy -= 4 * z * v; hd += 5 * v; ln += 2.5 * on * math.sin(TAU * 1.1 * q)
            elif d == "sob": v = on * am * (.5 + .5 * math.sin(TAU * 2.8 * q)); dy += 5 * z * v; hd += 4 * on
            elif d == "gesture": v = deed(t, at, .4) * (1 - sm((t - e) / .4)); aB += -18 * am * v; eB += -26 * am * v + 8 * on * math.sin(TAU * 2.2 * q)
            elif d == "arm_up": v = deed(t, at, .45); aB += a.get("deg", -60) * v
            elif d == "talk": o, w = s.mouth(a["line"], t); hd += 2.2 * o - .6; aA += 3 * o; aB -= 4 * o
        br = math.sin(t * 3.3 + p[0]); shift(f, P, "hip", dx, dy + .9 * z * br * (0 if s.sit else 1), keep=[k_ for k_ in ("kL", "aL", "tL", "kR", "aR", "tR") if feet]); up = [k_ for k_, q_ in f.par.items() if q_ == "hip" and k_ not in ("hL", "hR", "lap")]
        rot(f, P, "hip", ln + .9 * math.sin(t * 1.5 + p[1]), only=up); shift(f, P, "neck", 0, .9 * z * br); rot(f, P, "neck", hd - .5 * ln + 1.3 * math.sin(t * 2.1 + p[2]) + tr * math.sin(t * 61), only=[k_ for k_, q_ in f.par.items() if q_ in ("neck", "head") and k_ not in ("shA", "shB", "sh")])
        for sh, el, a_, e_, i in (("shA", "elA", aA, eA, 3), ("shB", "elB", aB, eB, 4), ("sh", "el", aB, eB, 5)):
            if sh in P: rot(f, P, sh, a_ - .5 * ln + 2.2 * math.sin(t * 2.6 + p[i])); rot(f, P, el, e_ + 2.6 * math.sin(t * 2.6 + p[i] - .7))
        for sd in "LR":
            if "a" + sd in P and "h" + sd in P: o = P["a" + sd].copy() + stp.get("a" + sd, 0); ik(f, P, "h" + sd, "k" + sd, "a" + sd, o, ("t" + sd,), 1.12)
        if s.sit and "kn" in P: rot(f, P, "kn", 6 * math.sin(t * 3.3 + p[6]))
        return f, P, k, u, dict(fx_, tr=tr)
    def loose(s, f, t, t0, t1, wind):
        """angles for everything that hangs"""
        k = id(f)
        if k not in s.hangs: s.hangs[k] = Follow(lambda q: s.body(q)[1]["neck"], t0, t1, 1.5, 2.4, .0024 / max(.5, s.u) ** .5, lambda q: .10 * math.sin(q * 5))
        F_ = s.hangs[k]; return {i: F_.cloth(t, .07 + .28 * wind) for i in range(len(f.flap))}
    def chains(s, f, P, t, wind, t0, t1):
        k = id(f); F_ = s.hangs.get(k)
        for j in [x for x in f.J if x[:-1] in ("b", "c", "d") and x[-1].isdigit()]: i = int(j[-1]); rot(f, P, j, room(f, j[0]) * (math.degrees(F_.at(t - .07 * i)) * .5 * (1 + .3 * i) + (6 + 16 * wind) * math.sin(TAU * 1.4 * t - 1.2 * i + ord(j[0]))))
    def face(s, t, more=None):
        """what the face does: the mood of the moment, eyes that dart, blinks, the mouth on its own words"""
        e = dict(BASE); k0 = None; moods = [a for a in s.acts if a["do"] == "mood"]
        for a in moods:
            v = sm((t - a["at"]) / .16); m = dict(BASE, **MOOD[a["is"]])
            for k in KEYS: x, y = e[k], m[k]; e[k] = mix(x if x is not None else 0, y if y is not None else 0, v) if (x is not None or y is not None) else None
        lx = ly = yaw = pit = 0.
        for a in s.acts:
            if a["do"] == "look" and t >= a["at"] - .1: q = s.where(a.get("to", 0)); w = q - s.F[0].J["head"] if a.get("to") in s.oth else q; v = sm((t - a["at"]) / .12) * (1 - sm((t - a.get("until", 1e9)) / .15)); lx, ly = mix(lx, float(np.clip(w[0] / 90., -1, 1)) * .06, v), mix(ly, float(np.clip(w[1] / 90., -1, 1)) * .09, v); yaw, pit = mix(yaw, float(np.clip(w[0] / 90., -1, 1)) * 13, v), mix(pit, float(np.clip(w[1] / 90., -1, 1)) * 12, v)
        i = int(t / 1.13 + s.ph[7]); r = rnd(i + int(s.ph[7] * 100)); lx += .018 * r.normal(); ly += .010 * r.normal(); e.update(look=(lx, ly), yaw=yaw, pitch=pit); e["lid"] = blink(t, s.blinks, e["lid"])
        for a in s.acts:
            q = t - a["at"]
            if a["do"] == "talk": 
                o, w = s.mouth(a["line"], t)
                if o > 0: e["mo"], e["mw"] = max(.05, .26 * o * a.get("loud", 1.)), .95 * w; e["by"] += .03 * o
            elif a["do"] == "chew" and 0 <= q and t < a.get("until", 1e9): e["chew"] = .5 + .5 * math.sin(q * TAU * 2.9); e["mx"] = .03 * math.sin(q * TAU * 1.45)
            elif a["do"] == "brace" and 0 <= q < .18: e["lid"] = 1.
            elif a["do"] == "laugh" and 0 <= q and t < a.get("until", 1e9): e["mo"] = .22 + .10 * abs(math.sin(TAU * 2.2 * q)); e["mw"] = 1.3; e["mc"] = .2
        if e["mc"] is None: e.pop("mc")
        if more: e.update(more)
        return e
    def draw(s, st, t, td, d=.7, light=1., wind=.2, n=0, span=(0, 99), sway=1.):
        f, P, k, u, x = s.body(td); lo = s.loose(f, td, span[0], span[1], wind); s.chains(f, P, td, wind, *span); f0, P0, k0, u0, _ = s.body(td - 1 / 12); v = max(np.hypot(*(P[j] - P0[j])) for j in ("neck", "head", *[j for j in ("wrA", "wrB", "wr") if j in P])) / s.u
        if v > 34 and td - 1 / 12 > span[0]:
            VS = []
            for i in range(9): g, Q, *_ = s.body(mix(td - 1 / 12, td, i / 9)); VS += [f.verts(Q, lo)] if g is f else []
            if VS: st.streak(f, VS, d, light)
        e = s.face(td); e["yaw"] += x.get("yaw", 0); st.layer(f, f.verts(P, lo), d, light, boil=(n % 3, .22, 26.))
        if f.face: st.face(f, P, e, d, light)
        return f, P
