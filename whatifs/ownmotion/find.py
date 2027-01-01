"""find.py: is this scene one for us, and where exactly are the painted eyes, brows and mouths? The answer of ask.py is never believed: numbers are checked against each other, features against the ink of the painting. Any doubt is a no, with its reason. See docs/CURRENT/SYSTEM.md."""
import re, math, numpy as np, cv2
ACTS = ("look", "lean_in", "lean_back", "rise", "sink", "raise_hand", "lower_hand", "hold", "talk", "still", "laugh", "sob", "nod", "shake_head", "plead", "chew", "draw_close", "swing", "glide", "aim"); FREE = ("still", "glide", "aim"); TOUCH = ("draw_close", "swing")
# whole words only, in the forms of a verb: a stem alone takes "huge" for a hug and "fallen" for a fall (1 Jan 2027: 13 good scenes of one paper were lost to it)
NEVER = re.compile(r"\b(?:(?:throw|hurl|toss|sprint|walk|wade|strid|stride|march|climb|jump|leap|fall|collapse|collaps|tumbl|tumble|embrac|embrace|drag|wrestl|wrestle|punch|strik|strike|kick|catch|snatch|whirl|stagger|stumbl|stumble|crawl|swim|danc|dance|charge|charg|plung|plunge)(?:s|es|ing)?|runs?|running|drops?|dropping|hugs?|hugging|carry|carries|carrying|hits?|hitting|grabs?|grabbing|swimming|spins?|spinning|hands over|handing over|turn(?:s|ing)? (?:round|around|away)|sit(?:s|ting)? down|stand(?:s|ing)? up|push(?:es|ing)? (?:him|her|them|the (?:man|woman|boy|girl))|pull(?:s|ing)? (?:him|her|them|both|the (?:man|woman|boy|girl|child)))\b", re.I)
PLAIN = re.compile(r"\b(?:like|as if|as though) (?:a|an|the|it|on|in|he|she|they)\b[^,.;]*|\b(?:mouths?|jaws?|lips) (?:falls?|drops?) open\b|\bjaws? drops?\b|\b(?:grins?|smiles?|faces?|voices?|shoulders|eyelids?) (?:falls?|drops?)\b|\bfalls? (?:silent|quiet|asleep)\b|\blets? (?:his|her|its|their|both|the) (?:\w+ )?(?:heads?|arms?|hands?|eyes) (?:fall|drop)\b|\b(?:throws?|throwing|kicks?|kicking) up\b|\b(?:breath|smoke|steam|mist|fog|sparks?|dust) (?:\w+ )?(?:climbs?|runs?|drops?|falls?|rolls?)\b|\b(?:snow|rain|light|leaves) (?:\w+ )?falls?\b", re.I)
def plain(t):
    """the words without their pictures of speech: a mouth that falls open and a voice that drops are faces, not falls"""
    return PLAIN.sub(" ", t)
FIXED = re.compile(r"rail|edge|rope|door|wall|ground|plank|floor|deck|bar|ladder|pole|post|mast|table|handle|wheel|rock|gunwale|boat", re.I)
def num(v, n): return isinstance(v, (list, tuple)) and len(v) == n and all(isinstance(q, (int, float)) and math.isfinite(q) for q in v)
def deed_words(words):
    """the one sentence of the order that says what happens (the others say who stands where and how it is drawn)"""
    S = [q.strip() for q in re.split(r"(?<=[.!?])\s+", words)]; S = [q for q in S if not re.search(r"^A hand-drawn|stands? still|stand still|^Each one|^All that is drawn|camera stands", q) and not re.match(r"^(An?|Many|People|The .{0,40} is (?:on|in|at))\b.* (?:is|are) (?:on|in|at|behind|beside)\b", q)]; return " ".join(S) or words
def blow(act, words):
    """does this deed land with a knock that is heard? Only a hand or body that goes down, and only when the words say so: a look, a nod, a hug, a soft sinking has no second for a thud"""
    return act in ("lower_hand", "sink") and bool(re.search(r"\b(slam|slap|thump|thud|bang|knock|pound|hammer|stamp|smack|crash)(?:s|es|ing)?\b", deed_words(words), re.I))
def check(e, words, view=(1280, 720)):
    """view: the painting in units, 1280 x 720 or 720 x 1280 for an upright one -> (name of the movement, "") or ("", why not)"""
    (VW, VH), P = view, e.get("people") or []; d = e.get("deed") or {}; k = d.get("kind")
    if k not in ACTS: return "", "no tested movement carries the deed: " + str(d.get("why") or k)[:160]
    said = deed_words(words); m = NEVER.search(plain(said))
    if m and k not in FREE and not (k == "draw_close" and re.match(r"hug|embrac|pull", m.group(0), re.I)): return "", f'the order asks for a body that goes or handles somebody ("{m.group(0)}")'
    if not P and k not in FREE: return "", "nobody who could act was found"
    if len(P) > 5: return "", "more than five people near"
    for i, p in enumerate(P):
        b, h = p.get("box"), p.get("head")
        if not (num(b, 4) and num(h, 4) and num(p.get("neck"), 2) and num(p.get("hip"), 2)): return "", f"person {i}: numbers are missing"
        b[:] = [max(0, b[0]), max(0, b[1]), min(VW, b[2]), min(VH, b[3])]; h[:] = [max(b[0] - 6, h[0]), max(b[1] - 6, h[1]), min(b[2] + 6, h[2]), min(b[3] + 6, h[3])]; hw, hh = h[2] - h[0], h[3] - h[1]
        if hw < 12 or hh < 12 or b[2] - b[0] < 20 or b[3] - b[1] < 40: return "", f"person {i}: a box without room"
        r = (hw + hh) / 4; c = ((h[0] + h[2]) / 2, (h[1] + h[3]) / 2); p["size"] = r; ins = lambda q, g: num(q, 4) and q[2] > q[0] and q[3] > q[1] and math.hypot((q[0] + q[2]) / 2 - c[0], (q[1] + q[3]) / 2 - c[1]) < g * r * 1.25
        p["eyes"] = [q for q in p.get("eyes") or [] if ins(q, 1.)][:2]; p["brows"] = [q for q in p.get("brows") or [] if ins(q, 1.1)][:2]; p["mouth"] = p.get("mouth") if ins(p.get("mouth"), 1.1) else None
        if p.get("seen") != "back" and hh > 60 and not p["eyes"]: return "", f"person {i}: a face without eyes"
        if math.hypot(p["neck"][0] - c[0], p["neck"][1] - c[1]) > 2.2 * r: return "", f"person {i}: the neck is not at the head"
        A = []
        for a in p.get("arms") or []:
            if not all(num(a.get(q), 2) for q in ("shoulder", "elbow", "wrist", "hand")): continue
            s, l, w, q = [np.float64(a[v]) for v in ("shoulder", "elbow", "wrist", "hand")]; L1, L2 = np.hypot(*(l - s)), np.hypot(*(w - l)); a["ok"] = bool(.25 * r < L1 < 3.6 * r and .2 * r < L2 < 3.6 * r and np.hypot(*(q - w)) < 1.6 * r and all(b[0] - 15 < v[0] < b[2] + 15 and b[1] - 15 < v[1] < b[3] + 15 for v in (s, l, w, q))); A.append(a)
        p["arms"] = A[:2]
    w = d.get("who") or 0
    if k not in FREE and not (isinstance(w, int) and 0 <= w < len(P)): return "", "nobody is named for the deed"
    if k == "glide":
        t = d.get("thing") or {}; b, to = t.get("box"), d.get("to")
        if not (num(b, 4) and num(to, 2) and 24 < b[2] - b[0] < .5 * VW and 18 < b[3] - b[1] < .6 * VH): return "", "the thing that should glide is not measured, or too small or too large"
        c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); g = t["size"] = min(1.5, max(.6, float(t.get("size") or 1))); go = (to[0] - c[0], to[1] - c[1]); far = math.hypot(*go)
        if far < 20 and abs(g - 1) < .06: return "", "the thing that should glide stays where it is"
        if b[0] < 4 and go[0] > 0 or b[1] < 4 and go[1] > 0 or b[2] > VW - 4 and go[0] < 0 or b[3] > VH - 4 and go[1] < 0: return "", "a part of the thing that should glide lies outside the picture"
        u = (min(b[0], to[0] - (b[2] - b[0]) / 2 * g), min(b[1], to[1] - (b[3] - b[1]) / 2 * g), max(b[2], to[0] + (b[2] - b[0]) / 2 * g), max(b[3], to[1] + (b[3] - b[1]) / 2 * g))
        for p in [p["box"] for p in P] + [q for q in e.get("alone") or [] if num(q, 4)]:
            if min(u[2], p[2]) - max(u[0], p[0]) > 4 and min(u[3], p[3]) - max(u[1], p[1]) > 4: return "", "somebody stands in the way of the thing that should glide"
    elif k == "aim":
        t = d.get("thing") or {}; b, to = t.get("box"), d.get("to")
        if not (num(b, 4) and num(to, 2) and b[2] - b[0] > 200 and .84 < (b[2] - b[0]) / max(1, b[3] - b[1]) < 1.19): return "", "the round glass is not measured, or not seen whole"
        r = (b[2] - b[0] + b[3] - b[1]) / 4; c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); far = math.hypot(to[0] - c[0], to[1] - c[1])
        if min(b) < -4 or b[2] > VW + 4 or b[3] > VH + 4: return "", "a part of the round glass lies outside the picture"
        if not .06 * r < far < .55 * r: return "", "what the glass should find is already in its middle, or too near to its edge"
        for i, p in enumerate(P):
            q = p["box"]; n = sum(math.hypot(x - c[0], y - c[1]) < r for x in (q[0], q[2]) for y in (q[1], q[3]))
            if 0 < n < 4 and math.hypot((q[0] + q[2]) / 2 - c[0], (q[1] + q[3]) / 2 - c[1]) > .8 * r: return "", f"person {i} stands before the edge of the glass"
    elif k != "still":
        p = P[w]
        if p.get("touches") and k not in TOUCH: return "", "the one who acts touches another body: " + ", ".join(map(str, p["touches"]))[:80]
        if p.get("low") == "hangs" and k != "swing": return "", "the one who acts hangs in the air"
        if k == "swing" and not (isinstance(d.get("arm"), int) and d["arm"] < len(p["arms"]) and p["arms"][d["arm"]]["ok"]): return "", "the arm it hangs by is not seen well enough"
        if k.endswith("_hand") or k == "plead":
            a = p["arms"][d["arm"]] if isinstance(d.get("arm"), int) and d["arm"] < len(p["arms"]) else None
            if not a or not a["ok"]: return "", "the arm that should move is not seen well enough"
            if not a.get("free"): return "", "the hand that should move holds something"
    c = e.get("crowd")
    if num(c, 4) and (c[3] - c[1]) * (c[2] - c[0]) > .50 * VW * VH: return "", "a crowd fills too much of the picture to stand still"
    for i, p in enumerate(P):      # two bodies that hold each other are one thing to us only while nobody of them acts
        if p.get("touches") and k != "still" and (i != w or k in FREE): p["quiet"] = True
    return k, ""
# ------------------------------------------------------------------ the painted features by their ink
def split(m, x, w, lo, top_=None):
    """an eye that hangs on its brow: where the ink stands much higher than the stroke is thick, there is the eye. -> (eye, brow) or None. x, w: where the eye was told, lo: its least height, top_: where it was told to begin"""
    ys, xs = np.where(m > 0); x0, x1 = xs.min(), xs.max() + 1; col = m[:, x0:x1] > 0; ln = col.sum(0).astype(float); top = np.where(ln > 0, col.argmax(0), 0).astype(float); T = np.percentile(ln[ln > 0], 25); tall = ln > max(1.55 * T, T + .4 * lo); run = []
    for i, v in enumerate(tall):
        if v and (not run or i - run[-1][1] > 2): run.append([i, i])
        elif v: run[-1][1] = i
    run = [a for a in run if .35 * w < a[1] - a[0] + 1 < 2.2 * w]
    if not run: return None
    a, b = min(run, key=lambda v: abs((v[0] + v[1]) / 2 + x0 - x) - .3 * (v[1] - v[0]))
    if abs((a + b) / 2 + x0 - x) > 1.5 * w or b - a + 1 > .8 * (x1 - x0): return None
    X = np.arange(len(ln)); ok = (ln > 0) & ((X < a - 1) | (X > b + 1)); near = ok & (X > a - 3 * w) & (X < b + 3 * w); ok = near if near.sum() > 5 else ok; fit = np.polyfit(X[ok], top[ok] + ln[ok], 1) if ok.sum() > 5 else [0, np.median(top) + T]      # the lower edge of the brow, carried on over the eye
    Y = np.arange(m.shape[0])[:, None]; em = np.zeros_like(m); em[:, x0:x1] = col & (Y > np.polyval(fit, X)) & (X >= a - 1) & (X <= b + 1); bm = m & (1 - em); tall_ = np.where(em.any(1))[0]
    if top_ is not None and (abs(fit[0]) > .9 or not len(tall_) or np.ptp(tall_) < .8 * lo / .6): em = np.uint8((m > 0) & (Y >= top_) & (np.arange(m.shape[1])[None] > x - 2.2 * w) & (np.arange(m.shape[1])[None] < x + 2.2 * w)); bm = m & (1 - em)      # too little of the brow is seen beside the eye to know its edge: where the eye was told to begin
    return (em, bm) if em.sum() > .2 * m.sum() * .5 and np.ptp(np.where(em.any(1))[0]) > .45 * lo else None
def _grow(b, g, K, W, H):
    w, h = b[2] - b[0], b[3] - b[1]; m = g * max(w, h); return [int(max(0, (b[0] - m) * K)), int(max(0, (b[1] - m) * K)), int(min(W, (b[2] + m) * K)), int(min(H, (b[3] + m) * K))]
def _pick(m, core):
    """the pieces of ink that lie in the told place"""
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); o = np.zeros_like(m, np.uint8)
    for i in range(1, n):
        q = lb == i; s = (q & core).sum()
        if s > .45 * st[i, 4] or s > .30 * core.sum(): o |= q.astype(np.uint8)
    return o
EDGE = .075      # so much skin, in radii of the head, must lie between an eye and the outline of the face
def alive(feats):
    """can one face in this scene change? feats: what features() gave for each person. Two eyes of somebody, or an eye and a mouth seen from the side"""
    return any([f["kind"] for f in F].count("eye") + any(f["kind"] == "mouth" for f in F) > 1 and any(f["kind"] == "eye" for f in F) for F in feats)
def features(im, p, K, inside=False):
    """im: the painting, K of its dots for one unit. -> [{kind, i, box (dots), m (0..255), ink}] ; the list is empty when the face stays as it is painted"""
    H, W = im.shape[:2]; h = p["head"]; r = p["size"]; O = []; g = cv2.GaussianBlur(im, (0, 0), max(.6, .5 * K)).astype(np.float32); hx = [int(max(0, v * K)) for v in h]; hd = g[hx[1]:hx[3], hx[0]:hx[2]]
    if p.get("seen") == "back" or not p["eyes"] or r * K < 16: return O
    ex = np.mean([[(q[0] + q[2]) / 2, (q[1] + q[3]) / 2] for q in p["eyes"]], 0); R = int(.42 * r * K); cy, cx = int(ex[1] * K), int(ex[0] * K); z = g[max(0, cy - R):cy + R, max(0, cx - R):cx + R].reshape(-1, 3); lum = z.mean(1); z = z[lum >= np.percentile(lum, 45)]
    if not len(z): return O
    skin = np.median(z, 0); sl = float(skin.mean()); p["skin"] = skin.tolist()
    if sl < 60: return O
    taken = np.zeros((H, W), np.uint8); m0 = int(.15 * r * K); X0, Y0, X1, Y1 = max(0, hx[0] - m0), max(0, hx[1] - m0), min(W, hx[2] + m0), min(H, hx[3] + m0); c = g[Y0:Y1, X0:X1]; q = c.mean(2); ink = q < .50 * sl; yy, xx = np.mgrid[Y0:Y1, X0:X1]; n, lb, st, ce = cv2.connectedComponentsWithStats(ink.astype(np.uint8)); rk = r * K
    def told(b): return (b[0] + b[2]) / 2 * K - X0, (b[1] + b[3]) / 2 * K - Y0, max((b[2] - b[0]) * K, .06 * rk), max((b[3] - b[1]) * K, .06 * rk)
    sk = np.linalg.norm(c - skin, axis=2) < .22 * np.linalg.norm(skin); ell = np.ones((3, 3), np.uint8)
    if inside:      # second try: a brow that runs into hair or outline is cut off where the skin ends
        z = np.uint8(sk); nz, lz, sz, _ = cv2.connectedComponentsWithStats(z); z = np.uint8(lz == 1 + int(sz[1:, 4].argmax())) if nz > 1 else z; d = lambda v: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(v)) + 1,) * 2); ink = ink & (cv2.morphologyEx(cv2.copyMakeBorder(z, 40, 40, 40, 40, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, d(.17 * rk))[40:-40, 40:-40] > 0); ink = np.uint8(ink); ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, d(.018 * rk)) > 0; n, lb, st, ce = cv2.connectedComponentsWithStats(np.uint8(ink))
    def inface(m): ring = (cv2.dilate(m, ell, iterations=max(2, int(2.6 * K))) > 0) & (cv2.dilate(m, ell, iterations=max(1, int(1.2 * K))) == 0) & ~ink; return ring.sum() > 8 and sk[ring].mean() > .55
    def cost(i, b, kind):      # a whole piece of ink as this eye or brow: how far, how much too big, how wrong in shape
        x, y, w, h = told(b); bw, bh, ar = st[i, 2], st[i, 3], st[i, 4]; d = math.hypot(ce[i][0] - x, ce[i][1] - y) / rk; z = abs(math.log(max(ar, 1) / (.72 * w * h if kind == "eye" else .5 * w * h)))
        if ar < .0012 * rk * rk or bw > 1.15 * rk or bh > .85 * rk or d > .42: return 9.
        return d * 2.2 + .30 * z + (.6 if kind == "eye" and bw > 1.6 * bh else 0) + (.5 if kind == "brow" and bh > 1.3 * bw else 0)
    def keep(kind, i, m, part):
        near = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=max(1, int(1.2 * K))) & (part if part is not None else 1); al = np.clip((.86 * sl - q) / (.44 * sl), 0, 1) * near * (taken[Y0:Y1, X0:X1] == 0); taken[Y0:Y1, X0:X1] |= near; ys, xs = np.where(m > 0); O.append(dict(kind=kind, i=i, x0=X0, y0=Y0, a=(al * 255).astype(np.uint8), box=[X0 + xs.min(), Y0 + ys.min(), X0 + xs.max() + 1, Y0 + ys.max() + 1], ink=np.median(c[m > 0], 0).tolist()))
    used = set()
    for kind, L in (("eye", p["eyes"]), ("brow", p["brows"])):
        for i, b in enumerate(L):
            v, j = min([(cost(j, b, kind), j) for j in range(1, n) if j not in used] or [(9., 0)])
            x, y, w, h = told(b); m = (lb == j).astype(np.uint8)
            if v < (1.25 if kind == "eye" else 1.0) and inface(m):
                used.add(j); z = split(m, x, w, h, y - h / 2) if kind == "eye" and m.sum() < .75 * st[j, 2] * st[j, 3] else None
                if z:
                    keep("eye", i, z[0], 1 - z[1]); 
                    if cv2.countNonZero(z[1]) > .12 * w * h: keep("brow", i, z[1], None)
                else: keep(kind, i, m, None)
                continue
            if kind == "brow" and any(o["kind"] == "brow" and o["i"] == i for o in O): continue
            e = .10 * max(w, h) + 1.2 * K; part = ((xx - X0 > x - w / 2 - e) & (xx - X0 < x + w / 2 + e) & (yy - Y0 > y - h / 2 - e) & (yy - Y0 < y + h / 2 + e)).astype(np.uint8)
            if kind == "eye":      # it has grown together with its brow: what lies under the brow's box is the eye
                for z in p["brows"]:
                    if z[0] - 4 < (b[0] + b[2]) / 2 < z[2] + 4 and z[3] > b[1]: part &= (yy > min(z[3], b[1] + .35 * (b[3] - b[1])) * K).astype(np.uint8)
            m = (ink & (part > 0) & (taken[Y0:Y1, X0:X1] == 0)).astype(np.uint8); n2, l2, s2, _ = cv2.connectedComponentsWithStats(m)
            if n2 < 2: continue
            m = (l2 == 1 + int(s2[1:, 4].argmax())).astype(np.uint8); rim = m & (1 - cv2.erode(m, np.ones((3, 3), np.uint8))); cut = rim & (1 - cv2.erode(part, np.ones((3, 3), np.uint8))) & cv2.dilate((ink & (part == 0)).astype(np.uint8), np.ones((5, 5), np.uint8))
            if not inface(m) or m.sum() < .25 * w * h or cut.sum() > (.34 if kind == "eye" else .16) * max(1, rim.sum()): continue      # grown into hair, hat or outline: it stays as it is painted
            keep(kind, i, m, part)
    b = p["mouth"]
    if b:
        x0, y0, x1, y1 = _grow(b, .30, K, W, H); c = g[y0:y1, x0:x1]; yy, xx = np.mgrid[y0:y1, x0:x1]; bw, bh = (b[2] - b[0]) * K, (b[3] - b[1]) * K; e = .10 * max(bw, bh) + 1.5 * K; core = (xx > b[0] * K - e) & (xx < b[2] * K + e) & (yy > b[1] * K - e) & (yy < b[3] * K + e); ring = ~core; ground = np.median(c[ring], 0) if ring.sum() > 20 else skin; d = np.linalg.norm(c - ground, axis=2); th = max(30., .20 * np.linalg.norm(skin)); dark = ground.mean() < .45 * sl   # dark: a mouth in a beard
        m = _pick((d > th) & (taken[y0:y1, x0:x1] == 0), core) & core.astype(np.uint8)
        ys, xs = np.where(m > 0)
        if .15 * bw * bh < m.sum() < .86 * core.sum() and (np.ptp(ys) < .4 * np.ptp(xs) or m.sum() < .92 * (np.ptp(ys) + 1) * (np.ptp(xs) + 1)):      # a full square is a piece of the picture, not a mouth; a flat line may be one
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); m = cv2.drawContours(m.copy(), cs, -1, 1, -1); near = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=max(1, int(1.1 * K))); in_ = cv2.erode(m, np.ones((3, 3), np.uint8)); al = np.maximum(np.clip(d / th * 1.1 - .25, 0, 1) * near, in_); ys, xs = np.where(m > 0); O.append(dict(kind="mouth", i=0, x0=x0, y0=y0, a=(al * 255).astype(np.uint8), box=[x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1], ink=[14., 11., 12.], beard=bool(dark)))
    E = [o for o in O if o["kind"] == "eye"]; n = len(E)
    if n == 2:      # two eyes of one face are about equally high: what one has more on top is its brow
        E.sort(key=lambda o: o["box"][3] - o["box"][1]); h0, h1 = [o["box"][3] - o["box"][1] for o in E]
        if h1 > 1.3 * h0 and not any(q["kind"] == "brow" and q["i"] == E[1]["i"] for q in O):
            o = E[1]; y = int(o["box"][3] - 1.08 * h0) - o["y0"]; z = o["a"].copy(); z[y:] = 0; o["a"] = o["a"].copy(); o["a"][:y] = 0; ys, xs = np.where(o["a"] > 128)
            if len(ys): o["box"] = [o["x0"] + xs.min(), o["y0"] + ys.min(), o["x0"] + xs.max() + 1, o["y0"] + ys.max() + 1]
            ys, xs = np.where(z > 128)
            if len(ys) > 20: O.append(dict(o, kind="brow", a=z, box=[o["x0"] + xs.min(), o["y0"] + ys.min(), o["x0"] + xs.max() + 1, o["y0"] + ys.max() + 1]))
    if n < len(p["eyes"]) and not inside: return features(im, p, K, True)
    got = np.zeros((H, W), np.uint8)
    for o in O: v = got[o["y0"]:o["y0"] + o["a"].shape[0], o["x0"]:o["x0"] + o["a"].shape[1]]; np.maximum(v, o["a"], out=v)
    for b in p["eyes"]:      # every eye whole or none: a piece of it that nobody took would stay behind when the eye moves
        u = (slice(int(b[1] * K), max(int(b[1] * K) + 1, int(b[3] * K))), slice(int(b[0] * K), max(int(b[0] * K) + 1, int(b[2] * K)))); z = g[u].mean(2) < .50 * sl
        if (z & (got[u] < 100)).sum() > .10 * max(1, z.sum()): n = -1
    for o in O:      # and each of about the size it was told: an eye that took its brow, or a mouth taken for an eye, makes a broken face
        if o["kind"] == "mouth" or o["i"] >= len(p[o["kind"] + "s"]): continue
        b = p[o["kind"] + "s"][o["i"]]; t, v = max(b[2] - b[0], b[3] - b[1]) * K, o["box"]; w, h = v[2] - v[0], v[3] - v[1]
        if max(w, h) > 1.75 * t + .05 * r * K or max(w, h) < .5 * t or o["kind"] == "eye" and w > 1.5 * h and b[2] - b[0] < b[3] - b[1] or math.hypot((v[0] + v[2] - (b[0] + b[2]) * K) / 2, (v[1] + v[3] - (b[1] + b[3]) * K) / 2) > .9 * t + .05 * r * K: n = -1
    E = sorted((o for o in O if o["kind"] == "eye"), key=lambda o: o["box"][0])
    for o, s in zip(E, (-1, 1)) if len(E) == 2 else ():      # the far eye of a turned head lies at the outline: moved, it would slide off the face
        v = o["box"]; row = (np.linalg.norm(g[int(v[1] + .3 * (v[3] - v[1])):int(v[1] + .7 * (v[3] - v[1])) + 1] - skin, axis=2) < .25 * np.linalg.norm(skin)).mean(0) > .5; x, k = (v[2] + 4 if s > 0 else v[0] - 5), 0
        while 0 < x + s * k < W and row[x + s * k] and k < rk: k += 1
        if k + 4 < EDGE * rk: n = -1
    if sum(o["kind"] == "brow" for o in O) == 1 and len(p["brows"]) == 2 and len(p["eyes"]) == 2: O = [o for o in O if o["kind"] != "brow"]      # one brow alone never moves: the other one would stay behind
    return O if n == len(p["eyes"]) else [o for o in O if o["kind"] == "mouth"]
