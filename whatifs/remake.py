"""A film a judge refuses is made again, once: cut again from what is paid, or its topic told once more with the reason. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 2 (23 Dec 2026). (a) A code gate on the finished file (its pace, a picture that stands still): shorts2._file_mend asks `cut` and `move_stills` here, every
# paid picture and clip stays. (b) The look over all its pictures together: shorts2._stills_mend draws the named ones again, before a clip is paid. (c) The film judge beside the
# top Shorts: `topic` hands the topic back once, with the judge's own reason. A second no is held and is one line of the weekly mail (`week`). Cell SHORT_REMAKE_ON.
import datetime as dt, json, os, re

from whatifs.core import S, log, now_utc, parse_iso

BACK_DAYS = 14                       # a refused film older than this does not bring its topic back: the bench has moved on
CRASHES = 2                          # jobs that broke off before the topic's second film was made: then it is given up
STEPS_S = [round(0.9 + 0.05 * k, 2) for k in range(35)]      # the lengths of one view that are tried, 0.9 to 2.6 s
HARD = re.compile(r"its length|words a second|fade")         # shorts2.FILM_PACE_SAYS: what no cut mends
SAID = {"median": re.compile(r"its usual shot ([\d.]+) s \(([\d.]+) to ([\d.]+)\)"), "third": re.compile(r"its cuts in each third ([\d., ]+) per 10 s \(at least ([\d.]+)\)"),
        "still": re.compile(r"([\d.]+)% of it stands still \(at most ([\d.]+)\)"), "most": re.compile(r"its (?:longest shot|first cut at|last shot) ([\d.]+) s \(at most ([\d.]+)\)")}


def on(): return S("SHORT_REMAKE_ON", bool)


def note(ep, how):
    """Its one remake, on the Short's row (column steps): how it was made again."""
    from whatifs import shorts2 as SH
    SH._STEPS_SEEN.setdefault(str(ep), {})["remake"] = how


def _steps(r):
    try: d = json.loads(r.get("steps") or "{}")
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}


def factor(words):
    """By how much the usual shot of the film must change, read from the judge's own numbers (under 1 = shorter shots). None: no cut mends it, or two misses pull apart."""
    if HARD.search(str(words)) or "could not be read" in str(words): return None
    ks = []; m = SAID["median"].search(words)
    if m: ks.append((float(m[2]) + float(m[3])) / 2 / float(m[1]))
    m = SAID["third"].search(words)
    if m: ks.append(min(float(x) for x in m[1].split(", ")) / float(m[2]) * 0.95)
    ks += [float(b) / float(a) * 0.95 for a, b in SAID["most"].findall(words)]
    m = SAID["still"].search(words)
    if m: ks.append(max(0.6, float(m[2]) / float(m[1])))      # list 2, row 1: shorter views - the camera's move over a picture runs its whole way in less time, so it moves faster; never cut to flicker
    if not ks or min(ks) < 1 < max(ks) or min(ks) <= 0: return None
    return min(ks) if min(ks) < 1 else max(ks)


def scenes(shots):
    """The plan before its views (shortab.views): one shot a paid picture, `was` = its number on disk."""
    out = []
    for s in shots:
        if s.get("src") == "same": out[-1]["end"] = s["end"]; continue
        out.append(dict({k: v for k, v in s.items() if k not in ("scene_at", "scene_s")}, was=s["i"]))
    return out


def cut(pl, words):
    """The same scenes with other cuts: the views whose usual shot is nearest to the plan's own times `factor`. A list of shots, or None. Pure: nothing is made."""
    from whatifs import shortab as AB
    k = factor(words); old = pl.get("shots") or []
    if not k or not pl.get("scenes") and not any(s.get("src") == "same" for s in old): return None
    base, seen = scenes(old), lambda v: AB.pace_report(dict(pl, shots=v), pl.get("format"))
    try: aim = seen(old)["median_s"] * k
    except KeyError: return None                                                       # a form without a pace of its own
    best = None
    for st in STEPS_S:
        v = AB.views(base, step=st)
        if (len(v) > len(old)) != (k < 1) or len(v) == len(old): continue
        d = abs(seen(v)["median_s"] - aim)
        if best is None or d < best[0]: best = (d, v)
    if best is None: return None
    new = {s["was"]: s["i"] for s in best[1] if s.get("src") != "same"}
    return [dict(s, **({"stands": new[s["stands"]]} if s.get("stands") in new else {})) for s in best[1]]


def move_stills(pl, words):
    """A second that stands still under a picture moved by code: the shots whose camera takes the library's next move (no clip is bought). [] = another fault."""
    from whatifs import shorts2 as SH
    m = SH.FROZEN_AT.search(str(words).strip()); shots = pl.get("shots") or []; out = []
    for t in [float(x) for x in m.group(1).split(", ")] if m else []:
        s = next((x for x in shots if float(x["start"]) <= t < float(x["end"])), None)
        if s is None or s.get("type") != "still": return []
        if s not in out: out.append(s)
    return out


def lay(pl, new, wd, ep):
    """Put a new cut in the plan and on disk: every paid clip and picture takes its scene's new number; a picture moved by code is moved again at its new length. Rs 0."""
    from whatifs import shorts2 as SH
    own = [s for s in new if s.get("src") not in ("same", "loop")]; kept = {}
    for s in own:
        for n in ("c{}.mp4", "f{}.png"):
            p = os.path.join(wd, n.format(s["was"]))
            if os.path.isfile(p): kept[os.path.join(wd, n.format(s["i"]))] = p + ".kept"; os.replace(p, p + ".kept")
    for s in pl["shots"]:
        for n in ("c{}.mp4", "f{}.png"):
            if os.path.isfile(os.path.join(wd, n.format(s["i"]))): os.remove(os.path.join(wd, n.format(s["i"])))      # the old views: made again by code
    for to, frm in kept.items(): os.replace(frm, to)
    for s in new: s.pop("was", None)
    pl["shots"] = new; pl["loop_at"] = new[-1]["start"]
    for s in own:
        if s.get("type") == "still": SH._sight_still(os.path.join(wd, f"f{s['i']}.png"), os.path.join(wd, f"c{s['i']}.mp4"), s, ep)


def turn(pl, still, wd, ep):
    """The next move of the camera library for the pictures of `move_stills`. A first view is moved again here; a later one is made by the maker anyway. Rs 0."""
    from whatifs import shorts2 as SH
    mv = SH.SEAT.STILL_MOVES
    for s in still:
        if s.get("src") == "same": s.pop("insert", None)      # row 20 (23 Dec 2026): a painted view that stood still goes back to the plain one
        s["move"] = mv[(mv.index(s["move"]) + 1) % len(mv)] if s.get("move") in mv else mv[0]
        if s.get("src") != "same": SH._sight_still(os.path.join(wd, f"f{s['i']}.png"), os.path.join(wd, f"c{s['i']}.mp4"), s, ep)


# ------------------------------------------------------------------ (c) the topic comes back once
def _same(r): return " ".join(str(r.get("premise") or "").split()).lower()


def topic(dropped=(), now=None):
    """The topic of the newest film a judge refused that was told only once, with the judge's reason; None for none. Never a launch topic (its own rule: shorts2._slate_topic),
    a winner's follow-up (its order), a film HE stopped, one kept by a check of its file that is not the judge's (its sound, its words), or one older than BACK_DAYS."""
    from whatifs import shorts2 as SH
    if not on(): return None
    now = now or now_utc(); rows = SH._rows()
    for r in reversed(rows):
        t, p = parse_iso(r.get("made")), _same(r)
        if not p or not t or now - t > dt.timedelta(days=BACK_DAYS) or p in dropped or r.get("slate") or r.get("follow_of"): continue
        if not SH._film_no(r) and not (SH._file_no(r) and "film_pace" in str(r.get("status")) and not _steps(r).get("remake")): continue
        rest = [x for x in rows if x is not r and _same(x) == p]
        if any(not SH._failed(x) for x in rest) or sum(1 for x in rest if str(x.get("ts")) > str(r.get("ts"))) >= CRASHES: continue
        log(f"Shorts: the topic of {r['id']} comes back once: its film was refused", "INFO", r["id"])
        return {"premise": str(r["premise"]).strip(), "origin": "bench", "again_of": str(r["id"]), "refused": SH._refusal(r)}
    return None


def told(topic_):
    """Row 4: a topic whose last try was held before its voice (its script broke a hard rule) carries the reason to its next writer."""
    from whatifs import shorts2 as SH
    if not S("SHORT_NEXT_BEST_ON", bool) or topic_.get("refused"): return topic_
    last = next((r for r in reversed(SH._rows()) if _same(r) and _same(r) == _same(topic_)), None)
    why = str(_steps(last).get("why") or "") if last is not None and SH._held(last) else ""
    return dict(topic_, refused=why) if why else topic_


def refused(topic_):
    """The ids of the refused films a returned topic is told instead of: nobody saw them, so the new one is never held for being like them."""
    from whatifs import shorts2 as SH
    return SH._refused_films(topic_.get("slate_id")) | ({topic_["again_of"]} if topic_.get("again_of") else set())


def morning(now=None):
    """The morning's one sentence about the films of the last day that a check held - of their pictures, of the finished file, or the film judge - and how it truly goes on; "" for none.
    Not one: a film that waits for its maker or its voice, a first picture nobody understood (tried again hours later), a film HE stopped, one that broke off."""
    from whatifs import publicdoor as DOOR, shorts2 as SH, storyshort as ST
    from whatifs.manage import paused
    now = now or now_utc(); rows = [r for r in SH._rows() if not str(r.get("id") or "").startswith(DOOR.SAMPLE)]; held = {}
    for r in rows:
        s = str(r.get("status") or "")
        if SH._film_no(r): at = DOOR._rows(r["id"], DOOR.VERDICT)[-1].get("ts")
        elif SH._file_no(r): at = r.get("made")
        elif not SH._made(r) and re.match(r"(?:HELD|FAILED) \(held: ", s) and SH.WAITS not in s and SH.UNSEEN not in s: at = r.get("ts")
        else: continue
        t = parse_iso(at)
        if t and dt.timedelta(0) <= now - t < dt.timedelta(days=1): held[str(r["id"])] = t
    if not held: return ""
    one = len(held) == 1; said = ("One film was" if one else f"{len(held)} films were") + f" held back by {'its' if one else 'their'} checks"
    since = [t for r in rows if SH._made(r) and str(r["id"]) not in held and (t := parse_iso(r.get("made"))) and max(held.values()) < t <= now]
    if since: return said + (", and another was made in its place." if one else ", and a later one was made.")
    if paused(): return said + (". It goes on" if one else ". They go on") + " when you resume."
    if one:
        nxt = (ST.first(now) or {}).get("id") if ST.on() else None; mine = {str(x.get("id")) for x in ST.rows() if str(x.get("short_id")) in held}
        if nxt in mine or not ST.on() and (topic(now=now) or {}).get("again_of") in held: return said + " and is being made again."
    return said + (", and another is made in its place." if one else ", and others are made in their place.")


def week(now=None):
    """The weekly mail's line: the films of the last 7 days that were refused, made again, and refused again. [] for none."""
    from whatifs import shorts2 as SH
    now = now or now_utc(); rows = SH._rows(); out = []
    for r in rows:
        t = parse_iso(r.get("made"))
        if not t or not dt.timedelta(0) <= now - t < dt.timedelta(days=7) or not SH._row_no(r): continue
        if _steps(r).get("remake") or any(x is not r and _same(x) == _same(r) and _same(r) and SH._row_no(x) and str(x.get("ts")) < str(r.get("ts")) for x in rows): out.append(str(r.get("title") or r.get("premise") or r["id"])[:70])
    return [f"{len(out)} film{'s were' if len(out) > 1 else ' was'} refused twice and {'are' if len(out) > 1 else 'is'} kept, not posted: " + "; ".join(out[:3]) + (f" and {len(out) - 3} more" if len(out) > 3 else "")] if out else []
