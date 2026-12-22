"""The film judge's named top Shorts: which are still public on YouTube (one free look a week), and the spares that take a gone one's place. See docs/CURRENT/SYSTEM.md."""
# Desk, 22 Dec 2026 (STALE_AFTER_JANUARY A1). A film goes public only after the judge set it beside filmjudge.PUBLISH_TOPS top Shorts of other channels. Their owners can
# delete them; every look beside a gone one is void, so each film would be paid for and never posted. The set (data/judge_set.json) is part of the judge's proof and never
# changes here: a gone film is skipped, the next of the set and then data/judge_spares.json stand in. Kept: ids and the day one was first seen gone - no title, no count.
import datetime as dt, json, os
from whatifs.core import FAKE, S, gheaders, iso, log, now_utc, parse_iso, scrub, set_setting

SPARES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "judge_spares.json")
# The cell JUDGE_TOPS_STATE: {"at": the last look that was read, "tried": the last one asked, "gone": {id: the day it was first seen gone}}
LOOK_DAYS = 7                  # one look a week ...
AGAIN_H = 12                   # ... and one that failed is asked again after this long, never at every tick


def on(): return S("JUDGE_TOPS_ON", bool)


def spares():
    """The spare tops in their order (data/judge_spares.json); [] when the file cannot be read (the set's own tops then stand alone, as before)."""
    try: return list(json.load(open(SPARES_PATH, encoding="utf-8"))["spares"])
    except Exception as e: log(f"film judge: the spare tops could not be read: {type(e).__name__}", "WARN"); return []


def _state():
    try: s = json.loads(S("JUDGE_TOPS_STATE") or "{}")
    except (TypeError, ValueError): s = {}
    return s if isinstance(s, dict) else {}


def gone():
    """The ids the last look that was read found not public (a film that cannot be seen by everybody cannot be seen by the judge); none while the cell is FALSE."""
    return set(_state().get("gone") or {}) if on() else set()


def _watched():
    """Every film of the set (tops, changed design, pairs) and every spare: {id: channel}."""
    from whatifs import filmjudge as FJ
    js = FJ.load_set(); out = {}
    for t in js["tops"] + js.get("design_tops", []) + spares(): out.setdefault(t["id"], t.get("channel") or "")
    for p in js["pairs"]: out.setdefault(p["hit"], p.get("channel") or ""); out.setdefault(p["flop"], p.get("channel") or "")
    return out


def _public(ids):
    """{id: is it public} from ONE free videos.list (part status: one unit of the day's 10,000, the pipeline's own sign-in); None when it was not read - and when
    the answer knows none of them: that is a fault of the answer, not of every film at once."""
    if FAKE: return {i: True for i in ids}
    try:
        import requests
        r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status", "id": ",".join(ids), "maxResults": 50}, headers=gheaders(), timeout=30); r.raise_for_status()
        got = {str(it.get("id")): (it.get("status") or {}).get("privacyStatus") for it in (r.json() or {}).get("items") or []}
        return {i: got.get(i) == "public" for i in ids} if got else None
    except Exception as e: log(f"film judge: YouTube did not say which tops are still public ({scrub(e)[:120]}): nothing changes", "WARN"); return None


def look(now=None):
    """One free look at every film the judge names, now. True when it was read: the cell then holds what is gone, and he is told ONCE of each film that fell out."""
    now = now or now_utc(); s = _state(); films = _watched(); was = dict(s.get("gone") or {}); got = _public(list(films)[:50])
    if got is None: set_setting("JUDGE_TOPS_STATE", json.dumps(dict(s, tried=iso(now)), sort_keys=True)); return False
    now_gone = {i: was.get(i) or iso(now)[:10] for i, public in got.items() if not public}
    set_setting("JUDGE_TOPS_STATE", json.dumps({"at": iso(now), "tried": iso(now), "gone": now_gone}, sort_keys=True))
    _tell([i for i in now_gone if i not in was], films, iso(now)[:10]); return True


def weekly(now=None):
    """From manage.tick, before it starts anything: a look when the last one read is LOOK_DAYS old. None = not due."""
    now = now or now_utc()
    if not on(): return None
    s = _state(); at, tried = parse_iso(s.get("at") or ""), parse_iso(s.get("tried") or "")
    if (at and now - at < dt.timedelta(days=LOOK_DAYS)) or (tried and now - tried < dt.timedelta(hours=AGAIN_H)): return None
    return look(now)


def _tell(new, films, day):
    """His one line for the tops and spares that fell out at this look (the pairs only prove the judge: the log's line)."""
    from whatifs import filmjudge as FJ, notify as NT
    if not new: return
    log(f"film judge: no longer public on YouTube: {', '.join(new)}", "WARN")
    named = {t["id"] for t in FJ.load_set()["tops"] + spares()}; out = [i for i in new if i in named]; left = len(usable())
    if not out: return
    try:
        NT.send("advisor", f"{len(out)} of the top Shorts that the film judge compares ours with {'is' if len(out) == 1 else 'are'} no longer public on YouTube ({', '.join(films[i] or i for i in out)}). "
                + (f"The next on the list takes its place: {left} are left, {FJ.PUBLISH_TOPS} are needed. Nothing for you to do." if left >= FJ.PUBLISH_TOPS else f"{left} are left and {FJ.PUBLISH_TOPS} are needed."),
                dedupe_key=f"judgetop|{day}|{'|'.join(sorted(out))}"[:200])
    except Exception as e: log(f"film judge: the line about a top that is gone was not sent: {scrub(e)[:120]}", "WARN")


def usable():
    """The tops a film may be set beside, best first: the set's own in their order, then the spares, without those that are gone (cell FALSE: the set as typed)."""
    from whatifs import filmjudge as FJ
    tops = list(FJ.load_set()["tops"])
    if not on(): return tops
    out, no = [], gone()
    for t in tops + spares():
        if t["id"] not in no and t["id"] not in {x["id"] for x in out}: out.append(t)
    return out


def instead(vid, used, now=None):
    """A pair look beside `vid` gave no answer. Is it gone - asked free, now? Then the next usable top that is not in `used`. None = it is still public, the read failed
    or none is left: the look is void, as before."""
    if not on() or (vid not in gone() and not (look(now) and vid in gone())): return None
    return next((t["id"] for t in usable() if t["id"] not in used), None)


def for_proof(js, now=None):
    """(the set without its gone films, their ids) for the judge's own proof (filmjudge.calibrate), after a free look now (one that failed: what was known). A pair
    goes whole. The set's file and the proof's bar do not move: the run holds what is left to its own minimum."""
    if not on(): return js, []
    look(now); no = gone(); mine = {t["id"] for t in js["tops"] + js.get("design_tops", [])} | {p[k] for p in js["pairs"] for k in ("hit", "flop")}
    if not no & mine: return js, []
    keep = lambda ts: [t for t in ts if t["id"] not in no]
    return dict(js, tops=keep(js["tops"]), design_tops=keep(js.get("design_tops", [])), pairs=[p for p in js["pairs"] if not {p["hit"], p["flop"]} & no]), sorted(no & mine)
