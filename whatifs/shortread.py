"""A STORY SHORT READ WITH THE SOUND OFF: who speaks by colour, numbers as figures, a high free hook, a clear cover, movement at once. See docs/CURRENT/SYSTEM.md."""
# A story Short read with the sound off (1 Jan 2027): whose words these are is seen by their colour, a number is a figure, a shout is large, the hook stands high and free, the cover is a clear strong picture and something
# moves at once. Only what is SHOWN is made here: the voice's own words are never touched.
import re, subprocess
import numpy as np

WHITE, GOLD, SKY, CORAL = "FFFFFF", "FFD23F", "8FE3FF", "FF5F4F"      # the narrator; the hero; the first other speaker; everybody else
CAP_PX, ALONE_PX = 88, 160                        # the letters' height as they are drawn, of 1920: two or three words; a line of one word (NO, SIT, YES, STOP)
_ONES = {w: k for k, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * k for k, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_BIG = {"thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9}
_STOP = re.compile(r"[.!?\u2026]+[\"')\]\u201d\u2019]*$")
_PAUSE = re.compile(r"[,;:\-\u2013\u2014]+[\"')\]\u201d\u2019]*$")
_SMALL = {"them", "they", "him", "her", "his", "she", "you", "your", "yours", "for", "its", "are", "how", "why", "who", "but", "because", "than", "too", "every", "still"}      # they carry no group
_bare = lambda w: re.sub(r"^[^a-z0-9]+|[^a-z0-9%]+$", "", str(w).lower())


def colour(rgb): return "&H%s%s%s&" % (rgb[4:6], rgb[2:4], rgb[0:2])      # as libass writes it


def _year(first, n, m, fig): return (n + m, f"{first}{fig}") if m and len(fig) == 2 else (0, "")
def _number(ws):
    """(how many of the words are one number, its figures) at the head of ws; (0, "") = none, or one under ten."""
    total = part = n = 0; last = 10 ** 12; seen = []; words = [_bare(w["w"]) for w in ws]
    if words[:1] == ["a"] and words[1:2] and words[1] in ("hundred", "thousand"): part = n = 1; last = 10 ** 3
    while n < len(words):
        if n and (_PAUSE.search(str(ws[n - 1]["w"]).strip()) or _STOP.search(str(ws[n - 1]["w"]).strip())): break
        w = words[n]; bits = w.split("-")
        if len(bits) == 2 and bits[0] in _TENS and 0 < _ONES.get(bits[1], 0) < 10: v = _TENS[bits[0]] + _ONES[bits[1]]
        elif w in _TENS or w in _ONES: v = _TENS.get(w, _ONES.get(w))
        elif w == "hundred" and 0 < part < 100 and seen[-1:] != ["hundred"]: part *= 100; n += 1; seen.append("hundred"); last = 100; continue
        elif w in _BIG and part and "thousand" not in seen:
            if w != "thousand": return (n + 1, f"{part:,} {w.upper()}") if not total else (0, "")
            total += part * 1000; part = 0; n += 1; seen.append(w); last = 1000; continue
        elif w == "and" and seen[-1:] and seen[-1] in ("hundred", "thousand") and n + 1 < len(words) and (words[n + 1].split("-")[0] in _TENS or 0 < _ONES.get(words[n + 1], 0)): n += 1; continue
        else: break
        if len(seen) == 1 and 15 <= part <= 20 and 10 <= v < 100: return _year(part, n, *_number(ws[n:]))      # a year: nineteen ninety, twenty twenty-six
        if v >= last or (seen and seen[-1] == "small"): break
        part += v; n += 1; last = 10 if w in _TENS else 1; seen.append("small" if last == 1 else "tens")
    total += part
    return (n, f"{total:,}") if n and total >= 10 else (0, "")


def shown(words):
    """The words as they are read: [{"w", "s", "e", "num", "end", "pause"}]. A number from ten up stands in figures with the word it counts; a dash inside a word parts it; , ; : and dashes end a group and are not written."""
    from whatifs.scenecut import STOP_WORDS
    ws = []
    for w in words or []:
        bits = [b for b in re.split(r"(?<=[\u2014\u2013])|(?<=--)", str(w["w"]).strip()) if b]; n = sum(map(len, bits)) or 1; at = float(w["s"])
        for b in bits:
            e = at + (float(w["e"]) - float(w["s"])) * len(b) / n
            b = re.sub(r"^(\.{2,}|\u2026)+(?=\w)", "", b)
            if re.search(r"[^\W_]|%", b): ws.append({"w": b, "s": at, "e": e})
            elif ws: ws[-1].update(w=str(ws[-1]["w"]) + b)      # a mark that stands alone belongs to the word before it
            at = e
    out, k = [], 0
    while k < len(ws):
        n, fig = _number(ws[k:]); q = ws[k:k + n] if n else ws[k:k + 1]; k += len(q); text = str(q[-1]["w"]).strip(); num = bool(n)
        if not n: num = bool(re.fullmatch(r"\W*[\d][\d,.]*%?\W*", text)) and float(re.sub(r"[^\d]", "", text) or 0) >= 10
        tail = re.search(r"[^\w%]*$", text).group(0) if n else ""; text = fig + tail if n else text
        ends = lambda t: bool(_STOP.search(t) or _PAUSE.search(t))
        done = False
        if num and not ends(text) and k < len(ws):      # what it counts is never parted from it
            nxt = str(ws[k]["w"]).strip(); two = _bare(nxt) == "per" and k + 1 < len(ws) and _bare(ws[k + 1]["w"]) == "cent"
            if two or _bare(nxt) == "percent": k += 2 if two else 1; last = ws[k - 1]; text += "%" + re.search(r"[^\w%]*$", str(last["w"])).group(0).replace(".", ""); q = q + [last]; done = done or bool(_STOP.search(str(last["w"])))
            elif not _number(ws[k:])[0] and _bare(nxt) not in STOP_WORDS | {"is", "it", "i", "you", "he", "she", "they", "we", "not"}: text += " " + nxt; q = q + [ws[k]]; k += 1
        stop, pause = done or bool(_STOP.search(text)), bool(_PAUSE.search(text)); out.append({"w": _PAUSE.sub("", text) if pause else text, "s": q[0]["s"], "e": q[-1]["e"], "num": num, "end": stop, "pause": pause})
    return out


def lit(tokens):
    """Which word of a group carries it, None = none: a number, then NO or YES, then its longest word of meaning."""
    from whatifs.scenecut import STOP_WORDS
    best = max(((3 if t.get("num") else 2 if _bare(t["w"]) in ("no", "yes") else 1 if len(_bare(t["w"])) >= 3 and _bare(t["w"]) not in STOP_WORDS | _SMALL else 0, len(_bare(t["w"])), -k) for k, t in enumerate(tokens)), default=(0, 0, 0))
    return -best[2] if best[0] else None


MINT, LILAC = "7DE8A6", "D0A8FF"      # the third and the fourth other speaker
def voices(said, hero=()):
    """{speaker: colour} of a whole Short: the narrator white, the hero gold, the first other blue, the next red, mint, lilac: one colour each while there are any; two speakers in a row never have the same colour. hero = the names the hero speaks under."""
    from whatifs.breath import _narrator
    out, mine, row = {}, {str(h).strip().lower() for h in ("hero", "you", *hero) if str(h or "").strip()}, [str(u.get("who") or "").strip().lower() for u in said or []]
    for w in row:
        if w in out: continue
        near = {out.get(q) for a, b in zip(row, row[1:]) if a != b and w in (a, b) for q in (a, b) if q != w}
        free = [c for c in (SKY, CORAL, MINT, LILAC) if c not in near]; out[w] = WHITE if _narrator(w) else GOLD if w in mine else next((c for c in free if c not in out.values()), (free or [LILAC])[0])
    return out


LEAST_S, BORROW_S, JOIN_CH = 0.6, 0.25, 24      # no caption stands shorter; so much it may take of its neighbour's time; a joined one has so many letters at most
def _long_enough(gs):
    """No caption flashes by: one under LEAST_S is joined with its neighbour in the same line of speech, or stands on into the pause, or takes a moment of the captions beside it."""
    gs = [dict(g) for g in gs]; ch = lambda *q: sum(len(t["w"]) + 1 for g in q for t in g["tokens"]); secs = lambda g: g["e"] - g["a"]
    while True:
        best = None
        for k, g in enumerate(gs):
            free = (gs[k + 1]["a"] if k + 1 < len(gs) else 1e9) - g["a"]
            if secs(g) >= LEAST_S - .01 or free >= LEAST_S: continue
            for i in (k - 1, k):
                if 0 <= i < len(gs) - 1 and gs[i]["unit"] == gs[i + 1]["unit"] and (n := ch(gs[i], gs[i + 1])) <= JOIN_CH and (best is None or (gs[i]["tokens"][-1]["end"], n) < best[:2]): best = (gs[i]["tokens"][-1]["end"], n, i)      # two sentences are joined last
        if best is None: break
        i = best[2]; a, b = gs[i], gs[i + 1]; ts = a["tokens"] + b["tokens"]; gs[i:i + 2] = [dict(a, e=b["e"], tokens=ts, lit=lit(ts) if a["lit"] is not None or b["lit"] is not None else None, alone=False)]
    for k, g in enumerate(gs):
        nxt = gs[k + 1] if k + 1 < len(gs) else None; g["e"] = max(g["e"], min(g["a"] + LEAST_S, nxt["a"] if nxt else 1e9)); need = LEAST_S - secs(g)
        if need > .01 and k and gs[k - 1]["e"] > g["a"] - .02: d = max(0.0, min(need, BORROW_S, secs(gs[k - 1]) - LEAST_S)); g["a"] -= d; gs[k - 1]["e"] = min(gs[k - 1]["e"], g["a"]); need -= d
        if need > .01 and nxt: d = min(need, BORROW_S); g["e"] += d; nxt["a"] = max(nxt["a"], g["e"]); nxt["e"] = max(nxt["e"], nxt["a"] + .08)
    return gs


def groups(said, fits=None, hero=()):
    """[{"a", "e", "tokens", "rgb", "lit", "alone"}]: two or three words of one breath, in their speaker's colour. One voice alone: white, and the word that carries the group in gold."""
    from whatifs import shortab as AB
    who = voices(said, hero); one = len(who) < 2; out = []
    for n, u in enumerate(said or []):
        ws = shown(u.get("words") or []); gs, cur = [], []
        for w in ws:
            cur.append(w)
            if w["end"] or w["pause"]: gs += AB._sentence_groups(cur, 2, fits); cur = []
        if cur: gs += AB._sentence_groups(cur, 2, fits)
        for j, g in enumerate(gs):
            out.append({"a": g[0]["s"], "e": max(g[0]["s"] + .08, gs[j + 1][0]["s"] if j + 1 < len(gs) else g[-1]["e"] + .12), "tokens": g, "rgb": WHITE if one else who[str(u.get("who") or "").strip().lower()],
                        "lit": lit(g) if one else None, "alone": len(ws) == 1 and " " not in ws[0]["w"], "unit": n})
    for a, b in zip(out, out[1:]):      # one caption at a time (RULES 59)
        if a["a"] < b["a"] < a["e"]: a["e"] = b["a"]
    return _long_enough(out)


def without_hook(gs, hook, until):
    """The groups in which the voice says the hook itself while it stands there: at least half of it, and two of its words, in one run. A single word that both happen to hold is no reason to be silent."""
    words = lambda ts: [b for t in ts for b in map(_bare, str(t["w"]).split()) if b]; H = words(shown([{"w": w, "s": 0, "e": 0} for w in str(hook or "").split()])); said = [(b, k) for k, g in enumerate(gs) if g["a"] < until for b in words(g["tokens"])]; best = (0, 0)
    for i in range(len(said)):
        for j in range(len(H)):
            n = 0
            while i + n < len(said) and j + n < len(H) and said[i + n][0] == H[j + n]: n += 1
            best = max(best, (n, i))
    n, i = best
    if n < max(1 if len(H) == 1 else 2, len(H) / 2): return gs
    run = {k for _b, k in said[i:i + n]}; whole = {k for k in run if all(i <= x < i + n for x, (_b, q) in enumerate(said) if q == k)}; return [g for k, g in enumerate(gs) if k not in whole]


# ------------------------------------------------------------------ no letter on a face's eyes (1 Jan 2027: a Short's last words stood over a god's eyes, where the joke was)
EYE_X, EYE_UP, EYE_DOWN = .95, .7, .4      # brows and eyes of a head, in parts of its half width: so far to each side, over and under its middle
TOP_ROW, LOW_ROW = 173, 1497      # no letter of ours over or under these rows of 1920: the top 9 % and the bottom 22 % belong to the apps
LESS = (1.0, .8, .62)      # only where no row is free of eyes a line is set so much smaller
def eyes(silent, secs):
    """[(second, [x0, y0, x1, y1])]: the brows and eyes of every face of a Short, in its own pixels. From what its drawing wrote down (facewhole.seen); a silent film without it is looked at, by our people's own colour. Never raises: nothing known = no eyes."""
    import json, os
    from whatifs import facewhole as FW, scenecut as SC
    W, H = SC.SIZE; got = []
    try:
        if not silent or not os.path.exists(silent): return []
        if os.path.exists(silent + FW.SEEN):
            with open(silent + FW.SEEN, encoding="utf-8") as f: got = json.load(f)
        else: got = [(k / 2, *q) for k, im in enumerate(_frames(silent, 360, 640, 2, secs, "bgr24")) for q in FW.rounds(im, 175)]
        return [(float(t), [x * W - EYE_X * r * W, y * H - EYE_UP * r * W, x * W + EYE_X * r * W, y * H + EYE_DOWN * r * W]) for t, x, y, r in got]
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"where the eyes of a Short stand is not known ({type(e).__name__}: {scrub(e)[:100]}): its letters keep their rows", "WARN"); return []


def _meets(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def free_foot(E, wide, tall, foot, sky=False):
    """The lower edge at which words of this size meet none of the boxes E: the wanted one, else the nearest to it (sky = the highest), or None."""
    from whatifs import scenecut as SC
    W = SC.SIZE[0]; rows = range(TOP_ROW + int(np.ceil(tall)), LOW_ROW + 1, 12); free = lambda f: not any(_meets([(W - wide) / 2, f - tall, (W + wide) / 2, f], q) for q in E)
    return next((f for f in (*(() if sky else (foot,)), *sorted(rows, key=lambda f: f if sky else abs(f - foot))) if free(f)), None)


def off_eyes(rows, E, wide_of, foot, taken=None, until=0.0):
    """[(lower edge, size)] for the captions of one line of speech [(from, to, text, size)]: all in one row, so that nothing jumps; the wanted row where no eyes are in it, else the nearest free one, else each for itself, else smaller. taken = the hook's own box while it stands (until)."""
    def one(rs, k):
        B = [q for t, q in E if rs[0][0] - .3 <= t <= rs[-1][1] + .3] + ([taken] if taken and rs[0][0] < until else []); s = [int(r[3] * k) for r in rs]
        f = free_foot(B, max(wide_of(r[2], z) for r, z in zip(rs, s)), max(s), foot); return None if f is None else [(f, z) for z in s]
    for k in LESS:
        if (got := one(rows, k)) or all(got := [one([r], k) for r in rows]): return got if isinstance(got[0], tuple) else [q[0] for q in got]
    return [(foot, int(r[3] * LESS[-1])) for r in rows]


def events(said, fits, size_of, base, hero=(), hook="", until=0.0, light=True, place=None):
    """The caption lines of the .ass file. size_of(text, most) = the size at which it holds its one line; place(the captions of one line of speech) = [(the margin under each, 0 = the style's own; its size)] (off_eyes)."""
    from whatifs import shortab as AB
    out, rows, laid = [], [], {}
    for g in without_hook(groups(said, fits, hero), hook, until):
        words = " ".join(AB._clean(t["w"]).upper() for t in g["tokens"]); rows.append((g["unit"], (g["a"], g["e"], words, size_of(words, round(base * ALONE_PX / CAP_PX) if g["alone"] else base))))
    for n in dict.fromkeys(u for u, _r in rows) if place else ():
        mine = [r for u, r in rows if u == n]; laid.update({r[:3]: q for r, q in zip(mine, place(mine))})
    for g in without_hook(groups(said, fits, hero), hook, until):
        ws = [AB._clean(t["w"]).upper() for t in g["tokens"]]; words = " ".join(ws); s = size_of(words, round(base * ALONE_PX / CAP_PX) if g["alone"] else base); rgb = g["rgb"]; low, s = laid.get((g["a"], g["e"], words), (0, s))
        if light and g["lit"] is not None: ws[g["lit"]] = "{\\1c%s}%s{\\1c%s}" % (colour(GOLD), ws[g["lit"]], colour(WHITE))
        tint = "{\\1c%s}" % colour(rgb) if rgb != WHITE else ""      # apart: the machines' Python 3.11 reads no backslash inside an f-string
        out.append(f"Dialogue: 1,{AB._ts(g['a'])},{AB._ts(g['e'])},Cap,,0,0,{low},,{AB._fs(s, base)}{tint}{' '.join(ws)}")
    return out


# ------------------------------------------------------------------ the hook, high and free
HOOK_BOX, HOOK_EDGE = (288, 480), .13      # its rows; its black edge as a share of its letters' height
def _frames(path, w, h, fps, secs, pix="rgb24"):
    n = w * h * 3; r = subprocess.run(["ffmpeg", "-loglevel", "error", "-t", f"{secs:.3f}", "-i", path, "-vf", (f"fps={fps:g}," if fps else "") + f"scale={w}:{h}", *([] if fps else ["-frames:v", "12"]), "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True, timeout=300).stdout
    return np.frombuffer(r[:len(r) // n * n], np.uint8).reshape(-1, h, w, 3)


SKIN_MOST = .2      # of the hook's rows, inside the free width: more of a face's pale warm colour in one piece than this is a face
def face_up_there(silent, until):
    """Does a face stand in the hook's rows while it is there? Our painted people are seen by the pale warm colour of a large round head (a face finder made for photographs misses them), others by that finder. Not readable = no."""
    try:
        import cv2
        f = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"); y0, y1 = HOOK_BOX[0] // 3, HOOK_BOX[1] // 3
        for im in _frames(silent, 360, 640, 2, until, "bgr24"):
            h = cv2.cvtColor(im[y0:y1, 55:305], cv2.COLOR_BGR2HSV); skin = ((h[..., 0] >= 5) & (h[..., 0] <= 24) & (h[..., 1] >= 30) & (h[..., 1] <= 130) & (h[..., 2] >= 190)).astype(np.uint8); n, _l, st, _c = cv2.connectedComponentsWithStats(skin)
            if n > 1 and st[1:, 4].max() / skin.size > SKIN_MOST: return True
            for x, y, a, b in f.detectMultiScale(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(70, 70)):
                if y < y1 and y + b > y0: return True
    except Exception: return False
    return False


def hook(text, path, box=None):
    """The hook in its rows, white, one word gold, no box behind it. (its words, [x0, y0, x1, y1])"""
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR, scenecut as SC
    W, H = SC.SIZE; clean = SC._clean_hook(text, 6); im = Image.new("RGBA", SC.SIZE, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if not clean: im.save(path); return "", [0.0] * 4
    ws = [t["w"] for t in shown([{"w": w, "s": 0, "e": 0} for w in clean.split()])]; T = shown([{"w": w, "s": 0, "e": 0} for w in clean.split()]); gold = lit(T); top, foot = box or HOOK_BOX
    splits = [[ws]] + [[ws[:k], ws[k:]] for k in range(1, len(ws))]; best = None
    for rows in splits:      # one line or two, whichever stands larger
        for size in range(190, 40, -4):
            f = DR.font(size); tall = d.textbbox((0, 0), "H", font=f); tall = tall[3] - tall[1]; edge = max(3, round(tall * HOOK_EDGE)); step = round(tall * 1.28 + 2 * edge)
            if max(d.textlength(" ".join(r), font=f) for r in rows) + 2 * edge <= W - 2 * SC.EDGE and tall + 2 * edge + step * (len(rows) - 1) <= foot - top: break
        if best is None or size > best[0]: best = (size, rows, f, edge, step)
    _s, rows, f, edge, step = best; off = d.textbbox((0, 0), "H", font=f)[1]; k = 0; box = None
    for i, r in enumerate(rows):
        x = (W - d.textlength(" ".join(r), font=f)) / 2; y = top + edge - off + i * step
        for pas in (0, 1):
            at, n = x, k
            for w in r:
                fill = (255, 210, 63, 255) if n == gold else (255, 255, 255, 255)
                if pas: d.text((at, y), w, font=f, fill=fill)
                else: d.text((at, y), w, font=f, fill=(0, 0, 0, 255), stroke_width=edge, stroke_fill=(0, 0, 0, 255))
                at += d.textlength(w + " ", font=f); n += 1
        k += len(r)
    box = im.getbbox(); im.save(path); return clean, [float(v) for v in box]


# ------------------------------------------------------------------ the cover and the first moment
COVER_FPS, COVER_SHARE, COVER_APART_S = 4, .7, 2.0
def cover_seconds(silent, total, most=3):
    """The best seconds for the cover, the best first, COVER_APART_S apart: large clear light and dark, strong colour, few small lines, out of the first COVER_SHARE of the Short (its end is not given away)."""
    import cv2
    F = _frames(silent, 180, 320, COVER_FPS, max(.3, float(total) * COVER_SHARE)); F = F[:max(1, int(float(total) * COVER_SHARE * COVER_FPS))]
    if not len(F): return [0.0]
    rows = []
    for a in F:
        g = a.astype(np.float32).mean(2); hi, lo = a.max(2).astype(np.float32), a.min(2).astype(np.float32); rows.append((cv2.GaussianBlur(g, (0, 0), 9).std(), (hi - lo).mean(), np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()))
    M = np.array(rows, float); sd = M.std(0); Z = np.where(sd > 1e-6, (M - M.mean(0)) / np.where(sd > 1e-6, sd, 1), 0); score = Z[:, 0] + Z[:, 1] - Z[:, 2]; score[M[:, 0] < 2] -= 100; out = []      # an even picture shows nothing
    for k in np.argsort(-score, kind="stable"):
        t = min(float(total) - .05, k / COVER_FPS + .02)
        if all(abs(t - q) >= COVER_APART_S for q in out): out.append(round(float(max(0.0, t)), 3))
        if len(out) == most: break
    return out


STILL_LEAST, PUSH, PUSH_N, PUSH_BACK_S = 1.5, .08, 14, 4.0
def first_push(silent, rate):
    """"" when something moves in the first twelve pictures; else the filter that moves in on them (to 1.08 in fourteen pictures) and lets go again slowly, so that no later picture jumps."""
    F = _frames(silent, 90, 160, 0, 3.0).astype(np.float32)
    if len(F) < 2 or not rate or float(np.mean([np.abs(b - a).mean() for a, b in zip(F, F[1:])])) >= STILL_LEAST: return ""
    back = max(1, round(PUSH_BACK_S * rate)); z = f"(1+{PUSH}*if(lt(on,{PUSH_N}),on/{PUSH_N},max(0,1-(on-{PUSH_N})/{back})))"; m = f"(1-1/{z})/2"
    return (f"perspective=x0='W*{m}':y0='H*{m}':x1='W*(1-{m})':y1='H*{m}':x2='W*{m}':y2='H*(1-{m})':x3='W*(1-{m})':y3='H*(1-{m})':interpolation=cubic:sense=source:eval=frame")
