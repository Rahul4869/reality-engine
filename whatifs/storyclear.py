"""THE STORY ROAD, nothing a shot hangs on lies under the app's own text: where the thing of each shot is, the least lift that brings it out, and what still lies there. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026, board L110): over a Short the app writes its channel, its title and its buttons. The captions stood clear of that, the thing of the joke did not: in our own film the ORANGE sock lay under it for seconds.
# Three places know of it: the order of each picture says where its thing stands (storyready), the camera keeps it clear when it goes nearer (storycam.aimed), and what still lies there is lifted here: the picture goes up, and its floor is made
# longer out of its own lowest strip. That strip lies under the app's text itself. Nothing is bought but the looks that find the things; no film is ever held for it.
from __future__ import annotations
import math
from whatifs.core import log, scrub

UNDER = ((0.0, 1530 / 1920, 1.0, 1.0), (960 / 1080, 0.5, 1.0, 1530 / 1920), (0.0, 0.0, 1.0, 180 / 1920))      # left, top, right, bottom of what the app covers of an upright film: channel and title, the buttons, its own top line
FREE = (60 / 1080, 180 / 1920, 960 / 1080, 1530 / 1920)                                                        # where the thing of a shot stands
WIDE = ((0.0, 1 - 60 / 1080, 1.0, 1.0),)                                                                       # a wide film: the bar at its lower edge alone
PART, LONG = 1 / 3, 1 / 3          # a thing lies under it when more than this part of it does; a shot is named when that is so for more than this part of it
LIFT, STRIP, TOP = 0.18, 0.08, 0.02      # so far a picture goes up at most; the strip its floor is made longer from; so much room stays over a head
AT_ONCE, SHORT_S, SAME = 24, 1.2, 3.0    # so many pictures in one look; a shorter shot is looked at once; and one whose pictures differ by less (of 255)
ACROSS, DOWN, SMALL, BAND = 3, 2, (360, 640), 28      # small pictures on one sheet, each under a white band with its number: a sheet costs what one picture costs, and three pictures of every shot sent alone would have taken a new picture out of each story
SHEET_TOK, SHOT_TOK, SAY_TOK = 1120, 200, (1000, 85)      # tokens of a sheet at the most, of the words that tell of one shot, and of the answer: its thinking, and each shot of it. An ESTIMATE
MARK = "Where does the thing of each shot lie?"
ASK = MARK + """ You see {n} small pictures out of a finished animated film, each under its number, three beside each other and three below, on one sheet or more:
{shows}
THE THING of a shot is what its deed is done with or done to, the one thing a viewer has to see to understand the shot or to laugh at it. Where it is named, it is that one. Name it in the scene's own words, at most five.
Answer ONLY with this JSON, every shot once: {{"shots": [{{"shot": 4, "thing": "the orange sock", "boxes": [[top, left, bottom, right]]}}]}}: one box for each picture of that shot, in their order, whole numbers from 0 to 1000 of the height or width of the WHOLE SHEET it lies on, tight around all of the thing that is seen; [] for a picture in which it is not seen."""


def zones(wide=None):
    from whatifs import storylayer as LAY
    return WIDE if (LAY.W > LAY.H if wide is None else wide) else UNDER

def free(wide=None): return FREE if zones(wide) is UNDER else (0.0, 0.0, 1.0, WIDE[0][1])

def word(x): return str(x.get("thing") or x.get("near") or x.get("part") or "").strip()      # the story's own word for the thing of a shot, "" = the look reads it out of the scene

def _on(a, b): return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))

def hidden(box, wide=None):
    """The part of a thing that is not seen on a phone: under the app's text, or outside the picture."""
    return 1.0 - (_on(box, (0, 0, 1, 1)) - sum(_on(box, z) for z in zones(wide))) / max(1e-9, (box[2] - box[0]) * (box[3] - box[1]))

def at(marks, t):
    """The thing's place at second t of the shot, between the places where it was found; None = it is not in the picture then."""
    if not marks: return None
    a = max((m for m in marks if m[0] <= t), key=lambda m: m[0], default=marks[0]); b = min((m for m in marks if m[0] > t), key=lambda m: m[0], default=a)
    if a[1] is None or b[1] is None or b[0] <= a[0]: return min((a, b), key=lambda m: abs(m[0] - t))[1]
    u = (t - a[0]) / (b[0] - a[0]) if t > a[0] else 0.0; return [p + (q - p) * u for p, q in zip(a[1], b[1])]

def shown(box, view, up=0.0):
    """Where a place of the bare picture lies under this view ({"at", "zoom"}), and lifted."""
    z = max(1.0, view["zoom"]); x, y = (min(max(c, 0.5 / z), 1 - 0.5 / z) for c in view["at"]); return [(box[0] - x) * z + 0.5, (box[1] - y) * z + 0.5 - up, (box[2] - x) * z + 0.5, (box[3] - y) * z + 0.5 - up]

def _hid(marks, secs, keys=(), up=0.0):
    from whatifs import storylayer as LAY
    keys = keys or [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}]; ts = [0.05 + 0.1 * i for i in range(max(1, int(secs * 10)))]; return [hidden(shown(b, LAY._now(keys, t), up)) if (b := at(marks, t)) else 0.0 for t in ts]

def under(marks, secs, keys=(), up=0.0):
    """The part of a shot in which its thing lies under the app's text."""
    h = _hid(marks, secs, keys, up); return sum(v > PART for v in h) / len(h)

def room(box, z, up=0.0):
    """((from, to) across, (from, to) down): where the middle of a view so near may lie, so that all of the thing stands clear; (0, 1) where it is too large for that."""
    f = free(); return tuple((box[j + 2] - (f[j + 2] + d - 0.5) / z, box[j] - (f[j] + d - 0.5) / z) if (box[j + 2] - box[j]) * z <= f[j + 2] - f[j] else (0.0, 1.0) for j, d in ((0, 0.0), (1, up)))

def steered(keys, marks, up=0.0):
    """A camera's way with the thing of the shot kept clear at each of its keys, by moving: only a key under which it would lie there is changed."""
    out = []
    for q in keys:
        b = at(marks, q["t"])
        if b and q["zoom"] > 1 and hidden(shown(b, q, up)) > PART: q = {**q, "at": [round(min(max(c, lo), hi), 4) for c, (lo, hi) in zip(q["at"], room(b, q["zoom"], up))]}
        out.append(q)
    return out

def lift(marks, secs, keys=(), heads=()):
    """How far the picture goes up, as a share of its height: 0 unless the thing lies under the app's text for more than LONG of the shot; else the least that shows as much of it as any does. heads = whoever stands whole in it keeps his head."""
    if under(marks, secs, keys) <= LONG: return 0.0
    most = min([LIFT] + [h[1] - TOP for h in heads]); can = [round(0.01 * i, 2) for i in range(int(max(0.0, most) * 100 + 1e-6) + 1)]; mean = {u: sum(h := _hid(marks, secs, keys, u)) / len(h) for u in can}; best = min(mean.values())
    return next(u for u in can if mean[u] <= best + 0.02) if mean[0.0] - best > 0.05 else 0.0

def lifted(f, up):
    """One picture moved up by this share of its height; the floor under it is its own lowest strip, made longer - first as it was, then slower and slower - and softer to the edge, for a strip made longer alone is a row of streaks."""
    if not up: return f
    import cv2, numpy as np
    h, w = f.shape[:2]; d, s = up * h, STRIP * h; y = np.arange(h, dtype=np.float32); u = np.clip((y - (h - d - s)) / (s + d), 0, 1); src = np.where(u > 0, h - s + s * (1 - (1 - u) ** (1 + d / s)), y + d).clip(0, h - 1).astype(np.float32)
    out = cv2.remap(f, np.repeat(np.arange(w, dtype=np.float32)[None], h, 0), np.repeat(src[:, None], w, 1), cv2.INTER_LINEAR); a = int(h - d - s); low = out[a:]
    soft = cv2.resize(cv2.GaussianBlur(cv2.resize(low, (w // 8, max(2, len(low) // 8)), interpolation=cv2.INTER_AREA), (0, 0), w / 216), (w, len(low)), interpolation=cv2.INTER_CUBIC); k = np.clip((u[a:] - 0.25) / 0.5, 0, 1)[:, None, None]
    out[a:] = np.uint8(low * (1 - k) + soft * k + 0.5); return out


# ------------------------------------------------------------------ where the things are
def _looked(clip, secs, slow):
    """[(second of the shot, picture)]: three of a shot, one of a short one and of a picture that stands."""
    import numpy as np
    from whatifs import storyplace as WORDS
    n = secs / slow; ts = [n / 2] if secs < SHORT_S else [n / 6, n / 2, n * 5 / 6]; ims = [WORDS._frames(clip, t, t, 1)[0] for t in ts]
    if len(ims) == 3 and max(np.abs(ims[1].astype(int) - q).mean() for q in (ims[0], ims[2])) < SAME: ts, ims = ts[1:2], ims[1:2]
    return [(round(t * slow, 3), im) for t, im in zip(ts, ims)]

def _cell(i):
    """(left, top, width, height) of the i-th picture of a look on its sheet, as shares of that sheet."""
    w, h = SMALL; tall = DOWN * (h + BAND); return i % ACROSS / ACROSS, (i // ACROSS % DOWN * (h + BAND) + BAND) / tall, 1 / ACROSS, h / tall

def _sheets(ims):
    """The pictures of one look on their sheets."""
    import cv2, numpy as np
    w, h = SMALL; out = []
    for i, im in enumerate(ims):
        if i % (ACROSS * DOWN) == 0: out.append(np.full((DOWN * (h + BAND), ACROSS * w, 3), 255, np.uint8))
        x, y = i % ACROSS * w, i // ACROSS % DOWN * (h + BAND); out[-1][y + BAND:y + BAND + h, x:x + w] = cv2.resize(im, SMALL); cv2.putText(out[-1], str(i + 1), (x + w // 2 - 12, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    return out

def _mine(i, b):
    """[left, top, right, bottom] in the i-th picture itself, of a box told on its sheet as [top, left, bottom, right]; None = it is not seen there. A box that lies in another picture is no answer."""
    if not b: return None
    x, y, w, h = _cell(i); top, left, low, right = (float(v) / 1000 for v in b); assert x <= (left + right) / 2 <= x + w and y <= (top + low) / 2 <= y + h, "the box lies in another picture"
    got = [min(1.0, max(0.0, v)) for v in ((left - x) / w, (top - y) / h, (right - x) / w, (low - y) / h)]; return [round(v, 4) for v in got] if got[2] - got[0] >= 0.01 and got[3] - got[1] >= 0.01 else None

def _price(shots, pics):
    """Rupees of one look for so many shots and small pictures, at Flash's price of the day."""
    from whatifs import models as MDL
    from whatifs.core import S
    i, o = MDL._flash_cells(); return ((math.ceil(pics / (ACROSS * DOWN)) * SHEET_TOK + shots * SHOT_TOK + 400) * i + (SAY_TOK[0] + shots * SAY_TOK[1]) * o) / 1e6 * S("USD_INR", float)

def _left(pl, ep):
    """What the looks at this film's pictures and clips have left of their own money (storyrun.lines plans a third more of them than it needs, for second tries). The things are found with that or not at all: a look on top would have taken a
    clip out of every story, for the ceiling of a film leaves Rs 0.18 (measured 25 Dec 2026)."""
    from whatifs import storypics as PICS, storyrun as RUN
    from whatifs.core import flush_costs, store
    flush_costs(); plan = next(x["inr"] for x in RUN.lines([], shots=[{**s, "had": ()} for s in pl["shots"]]) if x["key"] == "story_looks")
    return plan - sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("episode_id") == ep and str(r.get("role") or "").startswith(PICS.MARK + ":"))

def where(st, pl, clips, wd, ep=None):
    """Writes into the plan of each shot what its thing is and where it lies in its bare clip ("thing": {"of", "what", "at": [[second, [left, top, right, bottom] or None]]}). The same clip is not looked at again. Never a reason to stop a film."""
    from PIL import Image
    from whatifs import storypics as PICS, storyshort as ST
    from whatifs.core import cost_mark
    from whatifs.models import ask_vision
    todo, xs, blind, poor = [], ST.shots(st), [], []
    for k, (s, c) in enumerate(zip(pl["shots"], clips), 1):
        try:
            secs = float(s["end"]) - float(s["start"]); of = [PICS._print(c), round(secs, 2)]
            if (s.get("thing") or {}).get("of") == of: continue
            s.pop("thing", None); got = _looked(c, secs, float(s.get("slow") or 1.0))
            if not todo or sum(len(g) for _k, _o, g in todo[-1]) + len(got) > AT_ONCE: todo.append([])
            todo[-1].append((k, of, got))
        except Exception: blind.append(k)
    try: left = _left(pl, ep) if todo else 0.0
    except Exception as e: left = 0.0; log(f"Short {ep}: what its looks have cost so far was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)
    for some in todo:
        left -= _price(len(some), sum(len(g) for _k, _o, g in some))
        if left < 0: poor += [k for k, _o, _g in some]; continue
        ims, shows, first = [], [], {}
        for k, _of, got in some:
            x = xs[k - 1]; own = word(x); n = first[k] = len(ims); scene = " ".join(f"{x['start']} -> {x['act']}".split()).replace('"', "'"); ims += [im for _t, im in got]
            shows.append(f"Picture{'s' if len(got) > 1 else ''} {n + 1}{f' to {n + len(got)}' if len(got) > 1 else ''}: shot {k}{', its beginning, its middle and its end' if len(got) > 1 else ''}. {f'Its thing: {own}. ' if own else ''}The scene: {scene}")
        try:
            with cost_mark(PICS.MARK): r = ask_vision("You find things in pictures. Answer with JSON only.", ASK.format(n=len(ims), shows="\n".join(shows)), [PICS._b64(Image.fromarray(q[:, :, ::-1]), ACROSS * SMALL[0]) for q in _sheets(ims)], episode=ep)
            said = {int(a["shot"]): a for a in r["shots"]}
        except Exception: said = {}
        for k, of, got in some:
            try:
                bs = said[k]["boxes"]; assert len(bs) == len(got); marks = [[t, _mine(first[k] + j, q)] for j, ((t, _im), q) in enumerate(zip(got, bs))]
                pl["shots"][k - 1]["thing"] = {"of": of, "what": " ".join(str(said[k].get("thing") or word(xs[k - 1])).split())[:60], "at": marks}
            except Exception: blind.append(k)
    if poor: log(f"Short {ep}: NOT CHECKED: whether the app's own text lies over the thing of the shots {', '.join(map(str, poor))}: the money of this film's looks is used up", "WARN", ep)
    if blind: log(f"Short {ep}: NOT CHECKED: whether the app's own text lies over the thing of the shots {', '.join(map(str, sorted(blind)))}: nobody said where it is", "WARN", ep)

def _on_and_on(a, b, n):
    """Does shot b go on where shot a stopped, in the same picture? Then both are lifted alike: else the floor would jump at the cut."""
    import numpy as np
    from whatifs import storyplace as WORDS
    try: p, q = WORDS._frames(a, n - 0.1, n - 0.1, 1)[0], WORDS._frames(b, 0.0, 0.0, 1)[0]; return float(np.abs(p.astype(int) - q).mean()) < 4 * SAME
    except Exception: return False

def lifts(st, pl, clips, ways, heads):
    """{shot: how far its picture goes up}. ways = {shot: the camera's keys its paper gives it}, heads = a function of the shot: who stands whole in it; asked only where something lies under the app's text."""
    rows = pl["shots"]; secs = [float(s["end"]) - float(s["start"]) for s in rows]; marks = [(s.get("thing") or {}).get("at") or [] for s in rows]; up = {}
    for k in range(1, len(rows) + 1):
        if marks[k - 1] and under(marks[k - 1], secs[k - 1], ways.get(k) or ()) > LONG and (u := lift(marks[k - 1], secs[k - 1], ways.get(k) or (), heads(k))): up[k] = u
    for a, b in [(k, k + 1) for k in range(1, len(rows))] + [(k + 1, k) for k in range(len(rows) - 1, 0, -1)]:
        u, i = up.get(a, 0.0), min(a, b)
        if u <= up.get(b, 0.0) or not _on_and_on(clips[i - 1], clips[i], secs[i - 1] / float(rows[i - 1].get("slow") or 1.0)): continue
        m, n, w = marks[b - 1], secs[b - 1], ways.get(b) or (); most = min([u] + [h[1] - TOP for h in heads(b)])
        up[b] = next((v for i in range(int(u * 100 + 0.5), 0, -1) if (v := i / 100) <= most + 1e-6 and (not m or under(m, n, w, v) <= max(LONG, under(m, n, w)))), up.get(b, 0.0))      # so far as its own thing and its own people bear it
    for k, s in enumerate(rows, 1):
        if s.get("thing"): s["thing"]["up"] = up.get(k, 0.0)      # known now: the same film put together again asks nobody
    return up

def lies(pl, ep=None):
    """[{"shot", "thing", "was", "now"}] over the film as it is put together: each shot whose thing lay, or still lies, under the app's text for more than LONG of it, in per cent of the shot. It is told and holds nothing."""
    out = []
    for k, s in enumerate(pl["shots"], 1):
        t, cam = s.get("thing") or {}, s.get("cam") or {}; secs = float(s["end"]) - float(s["start"])
        if not t.get("at"): continue
        was, now = under(t["at"], secs), under(t["at"], secs, cam.get("keys") or (), cam.get("up") or 0.0)
        if max(was, now) > LONG: out.append({"shot": k, "thing": t["what"], "was": round(100 * was), "now": round(100 * now), "up": cam.get("up") or 0.0})
    for q in out: log(f"Short {ep}: the thing of shot {q['shot']} ({q['thing']}) lay under the app's own text for {q['was']} per cent of it, now for {q['now']}" + (f": the picture went up by {100 * q['up']:g} per cent" if q["up"] else ""), "WARN" if q["now"] > 100 * LONG else "INFO", ep)
    return out

def told(pl, covered):
    """One line of it for the film's own row."""
    name = lambda q: "{thing} in shot {shot}".format(**q); still = ["%s (%d per cent of it)" % (name(q), q["now"]) for q in covered or () if q["now"] > 100 * LONG]; up = [name(q) for q in covered or () if q["now"] <= 100 * LONG]
    blind = [str(k) for k, s in enumerate(pl.get("shots") or (), 1) if not s.get("thing")]
    return "; ".join(["under the app's own text: " + (", ".join(still) or "nothing a shot is about"), *(["brought out of it: " + ", ".join(up)] if up else []), *(["NOT CHECKED: the shots " + ", ".join(blind)] if blind else [])])
