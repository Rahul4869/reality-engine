"""THE TALK LAW: in a talk the two who speak most stand together, face each other and are mostly seen together from one side, and no walk outruns its seconds. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import copy, math

from whatifs import comicwrite as CW
from whatifs import stagerows as SR

APART = ("across the room", "far away", "from the door", "outside", "through the window", "on the phone")
TWO_DEEDS = ("pull_resist", "comfort", "quarrel", "stumble_into")      # the filmed deeds of two people (stagerows.DEED_LINES): their rows are left as they are
ALONE_FACES = ("surprised", "scared", "sad", "angry", "laugh")          # a beat to one of these may keep a face alone
WALK_MPS = 1.7                                                          # the fastest a person walks, metres a second


def _who(r):
    return [p for p in (r.get("who") if isinstance(r, dict) else None) or [] if isinstance(p, dict)]


def _exempt(r):
    """A row the law leaves as it is: an insert, a moment typed by hand, a crowd's row, a two-person deed."""
    if not isinstance(r, dict): return True
    if r.get("kind") == "insert" or r.get("own") or r.get("crowd"): return True
    return any(p.get("action") in TWO_DEEDS for p in _who(r))


def _lines_of(rows, k):
    """The line indices whose words run under row k (stagewrite._lines_of, on the rows as they stand)."""
    r = rows[k]; a = r.get("line") if isinstance(r, dict) else None
    if not isinstance(a, int) or isinstance(a, bool) or a < 0: return range(0)
    n = rows[k + 1] if k + 1 < len(rows) else None
    if not isinstance(n, dict) or not isinstance(n.get("line"), int): return range(a, a + 1)
    return range(a, max(a, n["line"] - (0 if n.get("word") else 1)) + 1)


def _xy(of, spot):
    e = (SR.catalogue().get(str(of)) or {}).get("xy") or {}
    v = e.get(spot)
    return (float(v[0]), float(v[1])) if isinstance(v, (list, tuple)) and len(v) == 2 else None


def _apart(r, lines, under):
    text = " ".join([str(r.get("wants") or "")] + [str(lines[i].get("seen") or "") for i in under if 0 <= i < len(lines)]).lower()
    return any(w in text for w in APART)


def stage(rows, lines):
    """The rows with the talk law laid on them: new rows out, the same rows in and out give the same rows; no row is added, no line or word moves."""
    out = copy.deepcopy(rows)
    if not isinstance(out, list) or not lines: return out
    try:
        from whatifs import stagewrite as ST
        secs = CW.lengths(out, lines, ST._clock(lines))
    except Exception:
        secs = [0.0] * len(out)
    secs += [0.0] * (len(out) - len(secs))
    low = lambda v: str(v or "").strip().lower()
    display = {}
    for r in rows:
        for p in _who(r): display.setdefault(low(p.get("person")), p.get("person"))
    for l in lines:
        if l.get("who"): display.setdefault(low(l["who"]), l["who"])

    def last_before(k, name, key, of=None):
        """The last `key` of a person in the rows before k (their spot at its end in this set, their face): None where he was never there."""
        for r in reversed(rows[:k]):
            if key == "spot" and of is not None and (r.get("set") or r.get("place")) != of: continue
            for p in _who(r):
                if low(p.get("person")) == name:
                    return (p.get("to_spot") or p.get("spot")) if key == "spot" else p.get("face")
        return None

    def speakers(k):
        """The people who say a line under row k, in the order their lines come."""
        return [display.get(low(lines[i].get("who")), lines[i].get("who")) for i in _lines_of(rows, k) if 0 <= i < len(lines) and lines[i].get("who")]

    runs, start = [], 0
    while start < len(out):
        place = out[start].get("place") if isinstance(out[start], dict) else None
        end = start + 1
        while end < len(out) and isinstance(out[end], dict) and out[end].get("place") == place: end += 1
        runs.append(range(start, end)); start = end

    for run in runs:
        idx = list(run)
        first_at, spoken = {}, {}
        for k in idx:
            order_of = []
            for p in _who(rows[k]):
                n = low(p.get("person"))
                if n and n not in order_of: order_of.append(n)
            for n in map(low, speakers(k)):
                if n and n not in order_of: order_of.append(n)
            for n in order_of:
                if n not in first_at or k < first_at[n][0]: first_at[n] = (k, order_of.index(n))
            for n in {low(s) for s in speakers(k)}:
                if n: spoken[n] = spoken.get(n, 0) + 1
        people = [n for n in first_at if n != "dog"]
        if len(people) < 2: continue
        people.sort(key=lambda n: (-spoken.get(n, 0), first_at[n]))
        pair = people[:2]
        later = max(pair, key=lambda n: (next((k for k in idx if n in {low(s) for s in speakers(k)}), idx[-1]), first_at[n]))
        other = pair[0] if pair[1] == later else pair[1]

        def speaker_of(k):
            for s in speakers(k):
                if low(s) in pair: return low(s)
            return None

        speaking = [k for k in idx if speaker_of(k)]
        first_scene = next((k for k in idx if isinstance(rows[k], dict) and rows[k].get("kind") != "insert" and isinstance(rows[k].get("camera"), dict)), None)
        view = rows[first_scene]["camera"].get("view") if first_scene is not None else None

        pos = {}
        for k in idx:              # NO JUMPS, first of all: everybody is where he was, and walks only as far as the seconds of the row carry him
            r = out[k]
            if not _exempt(rows[k]):
                of = r.get("set") or r.get("place"); reach = WALK_MPS * (secs[k] if k < len(secs) else 0.0) + 1e-9
                for p in _who(r):
                    n = low(p.get("person"))
                    if pos.get(n) and p.get("spot") != pos[n] and pos[n] not in {q.get("spot") for q in _who(r) if q is not p}: p["spot"] = pos[n]
                    if p.get("action") not in SR.GOES or not p.get("to_spot"): continue
                    a = _xy(of, p.get("spot")); way = lambda s: math.hypot(_xy(of, s)[0] - a[0], _xy(of, s)[1] - a[1]) if a and _xy(of, s) else None
                    if p["to_spot"] == p.get("spot") or (way(p["to_spot"]) or 0.0) > reach:
                        taken = {q.get("to_spot") or q.get("spot") for q in _who(r) if q is not p} | {p.get("spot")}; can = sorted((way(s), i, s) for i, s in enumerate(SR.spots_of(of)) if s not in taken and way(s) is not None and way(s) <= reach)
                        if can and p["to_spot"] != p.get("spot"): p["to_spot"] = can[0][2]
                        else: p["to_spot"] = None; p["action"] = "talk" if n in map(low, speakers(k)) else "idle"
            here = {low(p["person"]): p.get("to_spot") or p.get("spot") for p in _who(r) if p.get("person")}
            pos = dict({n: s for n, s in pos.items() if s not in here.values()}, **here)      # as stagewrite._jumps tracks who stands where
        rows = rows[:idx[0]] + [copy.deepcopy(out[k]) for k in idx] + rows[idx[-1] + 1:]      # from here on the rows as they are walked
        cap = len(speaking) // 3
        priority = ([speaking[-1]] if speaking else []) + \
            [k for k in speaking if any(0 <= i < len(lines) and (lines[i].get("moment") or lines[i].get("big")) for i in _lines_of(rows, k))]
        for k in speaking:
            sp = speaker_of(k); who = _who(rows[k]); mine = next((p for p in who if low(p.get("person")) == sp), None)
            if mine is None: continue
            face, hit = mine.get("face"), False
            for b in sorted([b for b in rows[k].get("beats") or [] if isinstance(b, dict) and isinstance(b.get("who"), int) and 0 <= b["who"] < len(who) and low(who[b["who"]].get("person")) == sp], key=lambda b: b.get("at") or 0):
                if b.get("face") in ALONE_FACES and b.get("face") != face: hit = True
                if b.get("face"): face = b["face"]
            if hit: priority.append(k)
        alone = set()
        for k in priority:
            if k in alone: continue
            if len(alone) >= cap: break
            if k - 1 in alone or k + 1 in alone: continue
            if any(p.get("action") in SR.GOES for p in _who(rows[k])): continue      # who walks is seen walking
            if SR.hands(rows[k], speaker_of(k)): continue      # whose hand works is seen with it
            alone.add(k)

        gone = lambda r: {low(p.get("person")) for p in _who(r) if p.get("action") in SR.GOES}
        both = next((k for k in idx if set(pair) <= {low(p.get("person")) for p in _who(rows[k])}), None)
        since = idx[0] if both is None or not any(gone(rows[k]) & set(pair) for k in idx if k <= both) else both      # nobody of them comes in: they stand together from the first picture of the place

        def spot_of(k, n):
            """Where a person of this run stands who is not in row k: where he was, else where he will be."""
            of = rows[k].get("set") or rows[k].get("place"); spot = last_before(k, n, "spot", of)
            return spot or next((p.get("spot") for j in idx if j > k and (rows[j].get("set") or rows[j].get("place")) == of for p in _who(rows[j]) if low(p.get("person")) == n), None)

        was, before = None, None      # was = whom the last picture over a shoulder was on; before = who spoke last
        for k in idx:
            r = out[k]
            if _exempt(rows[k]):
                was = None; before = next((low(s) for s in speakers(k)), before); continue
            cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
            if cam and view is not None and not cam.get("keep"): cam["view"] = view
            of = r.get("set") or r.get("place"); under = list(_lines_of(rows, k)); said = " ".join(str(lines[i].get("say") or lines[i].get("text") or "") for i in under if 0 <= i < len(lines))
            sp = speaker_of(k); third = next((low(s) for s in speakers(k) if low(s) not in pair), None) if not sp else None
            shows = cam.get("on") not in (None, "all") and low(cam["on"]) not in display      # the words are said over a picture of a thing: the thing stays in the picture
            names = {low(p.get("person")): p for p in _who(r)}; far = _apart(r, lines, under)
            if k >= since and not far and (later in names or not shows and (other in names or third)):      # both of the pair stand in the row, also when only one is looked at: else he who is alone in it would stand at his old spot
                for n in pair:
                    if n in names or len(r.get("who") or []) >= SR.WHO_MOST: continue
                    spot = spot_of(k, n); taken = {p.get("spot") for p in _who(r)} | {p.get("to_spot") for p in _who(r) if p.get("to_spot")}
                    if spot is None or spot in taken: continue      # his own spot is taken here (or he has none in this set): he is not invented into the row
                    face = last_before(k, n, "face") or "calm"
                    new = {"person": display.get(n, n), "spot": spot, "to_spot": None, "action": "talk" if n == sp else "listen", "target": None, "faces": None, "face": face if face in SR.FACES else "calm", "holds": None}
                    r["who"] = list(r.get("who") or []) + [new]; names[n] = new
            # EYES: whoever speaks looks at the one he speaks to, who looks back; "you" stays where the narrator speaks to the viewer
            to_us = not speakers(k) and any(w in ("you", "your", "yours", "you're", "you've", "you'll", "yourself") for w in said.lower().replace(",", " ").replace(".", " ").split())
            look = {}; p_free = lambda p: not p.get("target") and p.get("faces") in (None, "you")
            for n in names:
                if n in pair: to = third if third else next(m for m in pair if m != n)
                elif n == third: to = before if before in names else pair[0]
                elif p_free(names[n]): to = sp or (before if before in names else pair[0])      # who only stands by watches the talk, never us (27 Dec 2026)
                else: continue
                if to in names and to != n: look[n] = display.get(to, to)
            for n, p in names.items():
                if n in look and (p.get("faces") in ("you", None) or n == sp or n == third) and not (to_us and p.get("faces") == "you" and low(cam.get("on")) == n): p["faces"] = look[n]
            for b in r.get("beats") or []:
                if isinstance(b, dict) and isinstance(b.get("who"), int) and 0 <= b["who"] < len(r.get("who") or []) and b.get("faces") == "you" and not (to_us and low(cam.get("on")) == low(r["who"][b["who"]].get("person"))):
                    n = low(r["who"][b["who"]].get("person"))
                    if n in look: b["faces"] = look[n]
            # THE PICTURE: both of them; over the shoulder of the one who listens; a face alone only where it counts
            walks = bool(gone(r))
            if sp and sp in names and cam and not shows and not walks:
                li = next(m for m in pair if m != sp); cam.pop("over", None)
                if k in alone: was = None; cam.update(on=names[sp].get("person"), size="face")
                elif li not in names or far or speaking.index(k) % 5 == 0 or was == sp: was = None; cam.update(on="all", size="waist") if li in names and not far else cam.update(on=names[sp].get("person"), size="waist")      # the same one speaks on: another picture, both of them
                else: was = sp; cam.update(on=names[sp].get("person"), size="waist", over=names[li].get("person"))
            else: was = None
            before = sp or third or before
            still = lambda n: n in names and names[n].get("action") not in SR.GOES and names[n].get("action") != "sit"
            if still(later) and still(other) and not far: r["near"] = {display.get(later, later): display.get(other, other)}
            else: r.pop("near", None)
    return out
