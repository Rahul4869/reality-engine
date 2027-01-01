"""THE STORY ROAD, a film's cover: one picture, cut from the film or bought for it, that is understood as small as a phone shows it. A story with the field "cover" gets one picture from it and its words set by code (board L107, set_words); else no word is printed by code. See docs/CURRENT/SYSTEM.md."""
# A story's `thumb` (a paper of the desk's: data/story/first; the writer hands in shot and words) names the shot whose picture is used and the word that stands in it, and in the paper also:
#   thing    the one thing that is huge on it
#   crop     {"x", "y", "w"}: the middle of that thing's place and its width, in parts of the picture; "box": [left, top, right, bottom] says the same (a look's answer)
#   picture  an order of its own in words, with figures, place, camera, part, bubble: one picture more, bought when the film has passed its check (finish)
# A word is part of the picture's own order and painted on a thing in it. A page shows the middle 3:4 (Instagram) or 2:3 (YouTube) of a cover: the named place always lies inside the smaller one.
from __future__ import annotations
import json, os, re

from whatifs.core import S, log, scrub
from whatifs import storyshort as ST

KEY = 99                        # the number a cover's own picture has at the makers: no shot has it
EDGE = 260 / 1920               # so much of an upright picture no page is sure to show at the top, and as much at the bottom (L165, 26 Dec 2026)
SHOWN = (1 - 2 * EDGE) * 16 / 9 # the height of what is left, in widths
SMALL = (113, 146)              # what is left of a cover on the page of a phone
CLOSEST = 0.4                   # a cover is never cut nearer than this part of a picture's width: it would be soft
TIME_MIN = 10.0                 # no picture is bought for a cover when the job has less time left
WORDS = 3                       # the most words that stand on a cover
WHOLE = {"x": 0.5, "y": 0.5, "w": 1.0}
FRAME = "Everything that counts stands in the middle of the picture, nothing of it near the upper or the lower edge."
ASK = """
Picture {n} is the COVER of this film as small as a phone shows it among eleven others: one looks at it for half a second. Put one more field into the same JSON, answered from picture {n} alone, only the box from picture 1: "cover": {{"sees": "the one impossible thing one sees on it, in one breath, or empty when one sees none", "clear": "yes or no: is that seen at once, so small", "huge": "yes or no: {thing} fills about half of it or more", "whole": "yes or no: nothing one needs of {thing} is cut off at an edge", "word": "{letters}", "box": [<left>, <top>, <right>, <bottom> of {thing} in PICTURE 1, each from 0 to 1], "draw": "what to draw instead, in positive words, one short sentence, or empty"}}"""


# ------------------------------------------------------------------ what a story asks for
def _paper(st):
    """The thumb of a story with every field its paper gives it: the story as it is read keeps the shot and the words alone. "start" = the shot's picture as the paper has it."""
    t = dict(st.get("thumb") or {})
    if not t or "thing" in t: return t
    try: raw = json.loads(ST._file(os.path.join("first", f"{st.get('id')}.json")))
    except (OSError, ValueError): return t
    own = raw.get("thumb") or {}
    if not own.get("shot") or own["shot"] != t["shot"] and not st.get("directed") or str(own.get("words") or "") != t["words"]: return t
    shots = [dict(x, figures=x.get("figures") or b.get("figures") or []) for b in raw["beats"] for x in b["shots"]]; k = own["shot"]      # its number in the paper: a directed film counts its shots anew
    while shots[k - 1].get("same"): k = shots[k - 1]["same"]
    return dict(own, words=t["words"], start=shots[k - 1])

COVER_FRAME = ("The place is a real one everybody knows, clear to see behind them. The upper quarter is calm background with room for large letters. Nothing that counts stands in the lowest fifth or at the right edge. The one thing is huge.")
TOP, ACROSS, LOW = 0.10, 0.78, 0.80      # the letters begin here (an upright cover: below EDGE), are no wider than this, and end above the lowest fifth (parts of the picture)
CAP_110 = 9                              # the least height of a capital, in dots, when the cover is 110 dots wide
WHITE, YELLOW = (255, 255, 255), (255, 225, 0)

def said_words(words):
    """How many words stand in it: a sign alone, as = , is none."""
    return sum(any(c.isalnum() for c in w) for w in str(words or "").split())

def _step(st):
    """The cover of a story that says it in one sentence (field "cover": draw, words, figures; cell STORY_COVER_ON), or None."""
    c = st.get("cover")
    if not (isinstance(c, dict) and str(c.get("draw") or "").strip() and S("STORY_COVER_ON", bool)): return None
    from whatifs import storyrun as STR
    paper = _paper(st); ids = {f["id"] for f in st["figures"]}; words = " ".join(str(c.get("words") or "").split())
    if not 0 < said_words(words) <= WORDS: words = str((st.get("thumb") or {}).get("words") or "")
    k = ST.base(st, paper["shot"]) if paper else STR.cover_of(st)[0]
    own = {"start": " ".join(str(c["draw"]).split()), "camera": "from the front, near", "figures": [f for f in c.get("figures") or [] if f in ids][:3], "place": "the one the first sentence names"}
    return {"shot": k, "word": "", "words": words, "thing": "the one impossible thing", "area": WHOLE, "own": own, "frame": {"box": paper["box"]} if paper.get("box") else paper.get("crop") or WHOLE}

def wanted(st):
    """What the cover is, or None when the story names none: {"shot", "word", "thing", "area", "own": its own picture order as a shot, or None}. A film that opens another way than its paper, or whose picture was told anew, has not got the
    paper's picture: the cover is then a picture of its own, in the paper's words."""
    if new := _step(st): return new
    t = _paper(st)
    if not t: return None
    k = ST.base(st, t["shot"]); x = ST.shots(st)[k - 1]; ids = {f["id"] for f in st["figures"]}; was = t.get("start"); own = None
    if t.get("picture"): own = {"start": t["picture"], "camera": t.get("camera") or "from the front, near", "figures": t.get("figures") or [], "place": t.get("place") or next(p["words"] for p in st["places"] if p["id"] == x["place"]), **{c: t[c] for c in ("part", "bubble", "crowd", "wears") if t.get(c)}}
    elif was and was["start"] != x["start"]: own = _of(st, was)
    if own: own["figures"] = [f for f in own["figures"] if f in ids]
    text = str(t.get("words") or "") if len(str(t.get("words") or "").split()) <= WORDS else ""
    return {"shot": k, "word": text if text and text.lower() in (own or x)["start"].lower() else "", "thing": t.get("thing") or "what it is about", "area": WHOLE if own else {"box": t["box"]} if t.get("box") else t.get("crop") or WHOLE, "own": own}

def _of(st, x):
    """A shot of the film as an order of the cover's own."""
    return {"start": x["start"], "camera": x["camera"], "figures": list(x.get("figures") or []), "place": next((p["words"] for p in st["places"] if p["id"] == x.get("place")), st["places"][0]["words"]), **{c: x[c] for c in ("part", "bubble", "crowd", "wears") if x.get(c)}}

def word(st, k):
    """The word that stands written in the picture of shot k because the cover is cut from it, else ""."""
    t = wanted(st); return t["word"] if t and not t["own"] and t["shot"] == k else ""

def area(st):
    """The place in its shot's picture the cover shows, None = the whole picture."""
    t = wanted(st); return t["area"] if t and not t["own"] and t["area"] != WHOLE else None

def pictures(st):
    """How many pictures may be bought for the cover at the most: its own one and one new try, or the new try of a cut that is not good enough."""
    t = wanted(st); return 0 if not t else 2 if t["own"] else 1


# ------------------------------------------------------------------ the cut
def _box(a, size):
    """The named place in dots, inside the picture."""
    w, h = size
    if a.get("box"): x0, y0, x1, y1 = (float(v) for v in a["box"])
    else: dx, dy = a["w"] / 2, SHOWN / 2 * a["w"] * w / h; x0, y0, x1, y1 = a["x"] - dx, a["y"] - dy, a["x"] + dx, a["y"] + dy
    return max(0.0, x0) * w, max(0.0, y0) * h, min(1.0, x1) * w, min(1.0, y1) * h

def window(size, a):
    """(left, top, width, height) of the upright 9:16 piece whose shown middle (EDGE) holds the named place, as small as that allows. Where the place touches the picture's upper or lower edge the piece reaches past it (cut fills that strip, which the
    page never shows). A place that is higher than any piece: the whole picture."""
    w, h = size; x0, y0, x1, y1 = _box(a, size); wide = min(w, h * 9 / 16, max(x1 - x0, (y1 - y0) / SHOWN)); high = wide * 16 / 9
    keep = lambda v, lo, hi: max(lo, min(hi, v)); left = keep((x0 + x1 - wide) / 2, 0, w - wide); top = keep((y0 + y1 - high) / 2, 0, h - high); lo, hi = y1 - high * (1 - EDGE), y0 - high * EDGE
    return left, keep(top, lo, hi) if lo <= hi + 1e-6 else top, wide, high

def cut(im, a):
    """The cover's piece of a picture."""
    import math
    import numpy as np
    from PIL import Image
    left, top, wide, high = window(im.size, a); im = im.convert("RGB"); up, down = max(0, math.ceil(-top)), max(0, math.ceil(top + high - im.height))
    if up or down: im = Image.fromarray(np.pad(np.asarray(im), ((up, down), (0, 0), (0, 0)), "reflect"))
    return im.crop((round(left), round(top + up), round(left + wide), round(top + up + high)))

def cropped(path, a, wd):
    """That piece as a file; the picture's own file when all of it is used."""
    from PIL import Image
    if not a or a == WHOLE: return path
    out = os.path.join(wd, "cover_cut.png")
    with Image.open(path) as im: cut(im, a).save(out)
    return out

def small(im, a):
    """The cover as the page shows it, no sharper than there, enlarged so that it can be looked at."""
    p = cut(im, a); m = round(p.height * EDGE); return p.crop((0, m, p.width, p.height - m)).resize(SMALL).resize((3 * SMALL[0], 3 * SMALL[1]))


# ------------------------------------------------------------------ the letters, set by code
def _lines(words):
    """The words on one row, and on two rows cut at each gap."""
    w = words.split(); return [[words]] + [[" ".join(w[:i]), " ".join(w[i:])] for i in range(1, len(w))]

def set_words(path, words):
    """The words at the top of the cover's file, as large as they go: white, the last row yellow, a black edge. -> what is wrong ([] = they are set and pass: three words at the most, capitals that read when the cover is 110 dots wide,
    the lowest fifth and the right edge left free); with a fault the file is not touched."""
    from PIL import Image, ImageDraw
    from whatifs.media import font
    words = " ".join(str(words or "").split()).upper()
    if not 0 < said_words(words) <= WORDS: return [f"the words are not one to {WORDS}"]
    im = Image.open(path).convert("RGB"); W, H = im.size; d = ImageDraw.Draw(im); probe = font(200)
    def fits(rows):
        wide = max(d.textlength(r, font=probe) for r in rows); size = int(200 * min(ACROSS * W / (wide + 36), (0.30 if H > W else 0.55) * H / (len(rows) * 210), 0.32 * min(W, H) / 200)); return size, rows
    size, rows = max(fits(r) for r in _lines(words)); f = font(max(8, size)); box = f.getbbox("H"); cap = box[3] - box[1]; edge = max(2, size * 9 // 100); step = cap + 2 * edge + size // 8
    y = int((TOP if W >= H else EDGE) * H) + (0 if W >= H else edge + 4); wide = max(d.textlength(r, font=f) for r in rows) + 2 * edge; low = y + step * len(rows)
    bad = ([f"the letters are too small to read at 110 dots ({cap * 110 / W:.0f})"] if cap * 110 / W < CAP_110 else []) + (["the letters reach into the lowest fifth"] if low > LOW * H else []) + (["the letters reach the right edge"] if (W + wide) / 2 > 0.9 * W else [])
    if H > W and not bad:
        from whatifs import clickrules as CK
        lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
        for _ in range(3):
            ys = [d.textbbox(((W - d.textlength(r, font=f)) / 2, y - box[1] + i * step), r, font=f, stroke_width=edge) for i, r in enumerate(rows)]
            tbox = [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys) + edge, max(b[3] for b in ys) + edge]
            mf = CK.upright_faults((W, H), [("the words", tbox)])
            if not mf: break
            if tbox[1] < lo: y += int(lo - tbox[1]) + 1
            elif tbox[3] > hi: y -= int(tbox[3] - hi) + 1
        else: bad.extend(why for _, why in mf)
    if bad: return bad
    for i, row in enumerate(rows):
        x = (W - d.textlength(row, font=f)) / 2; at = y - box[1] + i * step
        d.text((x + edge, at + edge), row, font=f, fill=(0, 0, 0), stroke_width=edge, stroke_fill=(0, 0, 0))
        d.text((x, at), row, font=f, fill=YELLOW if i == len(rows) - 1 else WHITE, stroke_width=edge, stroke_fill=(0, 0, 0))
    im.save(path, "JPEG", quality=92); return []


# ------------------------------------------------------------------ the one look (storypics.look asks it in its own call)
def asked(st, k, im, n):
    """(the question about the cover, the small cover, which is picture n) when the cover is cut from the picture of shot k as it is drawn, else None."""
    t = wanted(st)
    if not t or t["own"] or t["shot"] != k or ST.laid(st, k) or ST.staged(st, k): return None
    letters = f"the letters on it, one by one as they are drawn, a wrong or a missing one too; {t['word']} should stand there" if t["word"] else "the large letters on it, as they are drawn; empty when there are none"
    return ASK.format(n=n, thing=t["thing"].replace('"', "'"), letters=letters), small(im, t["area"])

def answer(r):
    """What the look said of the cover, or None when it said nothing."""
    if not isinstance(r, dict) or not {"clear", "huge", "whole"} <= set(r): return None
    yes = lambda k: str(r.get(k) or "").strip().lower().startswith("yes") or r.get(k) is True; line = lambda k, most: " ".join(str(r.get(k) or "").split())[:most]
    try: box = [min(1.0, max(0.0, float(v))) for v in r["box"]]; box = box if len(box) == 4 and box[2] - box[0] > 0.05 and box[3] - box[1] > 0.05 else None
    except (KeyError, TypeError, ValueError): box = None
    return {**{k: yes(k) for k in ("clear", "huge", "whole")}, "sees": line("sees", 200), "word": line("word", 60), "box": box, "draw": line("draw", 160)}

def _spelled(t, said):
    """Does the word stand there as it is spelled?"""
    plain = lambda x: " ".join(re.findall(r"[A-Z0-9']+", str(x).upper())); return not t["word"] or f" {plain(t['word'])} " in f" {plain(said['cover']['word'])} "

PETTY = ("its one thing is not large", "its one thing is cut off")


def _wrong(t, said):
    """What is wrong with a cover that was looked at, [] = it is good."""
    from whatifs import storypics as PICS
    c = said["cover"]; asks = (("clear", "not understood so small"), ("huge", "its one thing is not large"), ("whole", "its one thing is cut off"))
    if "words" in t: asks = asks[:1]      # a scene with two faces is not one huge thing
    return [f"{a}: {b}" for a, b in said["faults"] if a in PICS.HARD or a == "text"] + ([] if _spelled(t, said) else [f"the word is not {t['word']}"]) + [w for k, w in asks if not c[k]]

def _nearer(t, said):
    """The place the look saw the one thing at, when a new cut of the same picture can mend what is wrong with it; else None."""
    from whatifs import storypics as PICS
    c = said["cover"]
    if "words" in t or not c["box"] or PICS.hard(said) or any(a == "text" for a, _b in said["faults"]) or (c["whole"] and c["huge"]) or not (_spelled(t, said) or not c["whole"]): return None
    x0, y0, x1, y1 = c["box"]; m = 0.03; mid = (x0 + x1) / 2; half = max((x1 - x0) / 2 + m, CLOSEST / 2); a = {"box": [max(0.0, mid - half), max(0.0, y0 - m), min(1.0, mid + half), min(1.0, y1 + m)]}
    size = (900, 1600); return a if max(abs(p - q) for p, q in zip(window(size, a), window(size, t["area"]))) > 45 else None


# ------------------------------------------------------------------ the cover of a film that passed its check
class _No(RuntimeError): pass

def _alone(st, t, own=None, a=None):
    """The story as one shot, the cover's picture: every word, sheet and look of the film's pictures serves it as it is."""
    x = own or _of(st, ST.shots(st)[t["shot"] - 1]); place = [p for p in st["places"] if p["id"] != "COVER"] + [{"id": "COVER", "words": x["place"]}]
    shot = {"seconds": 2.0, "end": "", "act": "", "hero": True, **x, "place": "COVER"}
    if own: shot["start"] = f"{str(x['start']).strip()} {COVER_FRAME if 'words' in t else FRAME}"
    return dict({k: v for k, v in st.items() if k != "cover"}, places=place, beats=[dict(st["beats"][0], shots=[shot], lines=[])], thumb={"shot": 1, "words": t["word"], "thing": t["thing"], **({"box": a["box"]} if a and a.get("box") else {"crop": a or WHOLE})})

def _may(ep):
    """The film's own ceiling, the month, his pause and the job's time, asked before each picture of a cover. Raises _No."""
    from whatifs import sellers as SL, shorts2 as SH, storypics as PICS, storyrun as STR
    from whatifs.manage import paused
    left = SH.time_left_min()
    if left is not None and left < TIME_MIN: raise _No(f"the job has {left:.0f} minutes left")
    if ep not in SH._TRIAL and paused(): raise _No("the engine was paused")
    need = SL.usd("pic_google") * S("USD_INR", float); ok, why = STR.rest(ep, need + STR.look_inr())
    if not ok: raise _No(f"the money says no ({str(why)[:80]})")
    c = PICS._count(ep); c.update(most=c["spent"] + need, asked=True); c["tried"].discard(("picture", KEY))

def _draw(one, ep, wd, said=None):
    """(the picture, the page of its people): one try of the film's own picture maker. ("", None) = it gave none. Raises _No when there is no room for it."""
    from whatifs import samplekinds as SK, storypics as PICS, storyready as READY
    _may(ep); by = PICS.makers(ep, wd); hint = dict(said, draw=said["cover"]["draw"] or said["draw"]) if said else None
    try:
        page = PICS._pages(one, ep, wd, [], [1]).get(1)      # its people have their sheets from the film: none is drawn, or paid, for a cover
        for m in by:
            got = m.pictures(one, [(KEY, PICS._again(READY.with_(PICS.picture_words(one, 1, short=m.name != "machine"), one, 1, SK.text_most("pic_google"), PICS._count(ep).get("old", False)), hint), 1)], {KEY: page} if page else {}).get(KEY)
            if got: m.booked("image"); return got[0], page
        return "", None
    finally:
        for m in by: m.close()

def _look(path, one, page, ep):
    """What the one look says of a cover's picture; None = nobody answered: it is not passed."""
    from whatifs import storypics as PICS
    try: said = PICS.look(path, one, 1, page, ep)
    except PICS.Held: return None
    return said if said.get("cover") else None

def finish(st, ep, wd, now):
    """THE COVER of a film that passed its check: (its file, what is written down of it, None for a story that names none). A cut of a film's picture was looked at when that picture was; an order of its own is drawn now and looked at
    once. One that is not good gets ONE new try - a nearer or wider cut where that mends it, else a new picture - and then the film's first picture is the cover, with no word in it. now = the cover made without any of this."""
    from whatifs import shorts2 as SH, storypics as PICS
    t = wanted(st)
    if not t: return now, None
    film = lambda k: os.path.join(wd, f"f{k - 1}.png"); said = page = None; pic, a, why, bought = "", t["area"], [], 0
    def note(status): log(f"Short {ep}: its cover: {status}{' (' + '; '.join(why)[:200] + ')' if why else ''}; {bought} pictures bought for it", "INFO" if status == "good" else "WARN", ep, public=f"Short {ep}: its cover: {status}; {bought} pictures bought for it"); return {"status": status, "why": "; ".join(why)[:300], "answer": said and said["cover"], "bought": bought}
    def done(p, where, status):
        out = SH.cover(cropped(p, where, wd), "", os.path.join(wd, "cover.jpg"))
        if "words" in t: why.extend(set_words(out, t["words"]))
        return out, note(status)
    try:
        if t["own"]:
            pic, page = _draw(_alone(st, t, t["own"]), ep, wd); bought += bool(pic); said = _look(pic, _alone(st, t, t["own"]), page, ep) if pic else None
        else:
            pic, had = film(t["shot"]), PICS._count(ep)["picture"].get(t["shot"], ("", {}))[1]; said = had if had.get("cover") and not ST.laid(st, t["shot"]) else _look(pic, _alone(st, t, a=a), None, ep)
            if said is None: why.append("nobody looked at it: the cut stands as the paper has it"); return done(pic, a, "not looked at")
        bad = _wrong(t, said) if said else ["nobody looked at it" if pic else "no maker gave a picture"]
        if bad and said and all(x in PETTY for x in bad):      # K83: a thing that is only not large, or cut off: a nearer or wider cut by code, and no second look and no new picture
            why.append(", ".join(bad)); return done(pic, _nearer(t, said) or a, "kept with a note")
        if bad and said:
            from whatifs import firsttry as FT
            FT.refused("cover", bad[0], ep)
        if not bad: return done(pic, a, "good")
        why.append("first try: " + ", ".join(bad)); near = _nearer(t, said) if said else None
        if near: a, said = near, _look(pic, _alone(st, t, t["own"], near), page, ep)
        elif pic and said is None: raise _No("no second picture is bought while nobody looks")
        else: own = _alone(st, t, t["own"] or _of(st, ST.shots(st)[t["shot"] - 1])); a = WHOLE; pic, page = _draw(own, ep, wd, said); bought += bool(pic); said = _look(pic, own, page, ep) if pic else None
        bad = _wrong(t, said) if said else ["nobody looked at it" if pic else "no maker gave a picture"]
        if bad and said:
            from whatifs import firsttry as FT
            FT.refused("cover", bad[0], ep, "fallback")
        if not bad: return done(pic, a, "good")
        why.append("second try: " + ", ".join(bad))
    except _No as e: why.append(str(e))
    except Exception as e: why.append(f"it broke off ({type(e).__name__}: {scrub(e)[:120]})")
    if "words" in t: return done(film(t["shot"]), t["frame"], "the film's frame with the words")
    k = next((k for k in [1, *ST.pictures(st)] if not t["word"] or t["word"].lower() not in ST.shots(st)[k - 1]["start"].lower()), 1)
    return done(film(k), None, "the film's first picture")
