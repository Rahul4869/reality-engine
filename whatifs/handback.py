"""The way back to uploading by program: while the cell POST_BY_HAND_ON is TRUE a person puts each film up; this finds out by itself, from YouTube's views from the Shorts feed, when the pipeline may upload them again. See docs/CURRENT/SYSTEM.md."""
# Job 67 part 5 (25 Dec 2026). Google gives a small channel's Shorts that a program uploads no first tries in the Shorts feed until the channel has earned trust (its issue tracker, 573208191), so a person puts them up.
# This reads YouTube's own report by source (lifetime._sources: SHORTS, by Pacific day, as tab Lifetime keeps it). No call of its own, no money; its state is the one cell POST_BY_HAND_STATE.
# The rule: (a) once TEN films a person put up have views from the Shorts feed, ONE film goes up by the program: the next one whose turn it is (never a hit's next film, never two at a time), with no card for a person;
# a late upload by the pipeline itself (publicdoor.record_hand, own) that went public after those ten is that one, and none is spent. (b) WAIT_H hours after it went public, its feed views of its first two days against the
# middle one of the last FIVE films a person put up, over their first two days: a third or more = every film goes up by the program from then on; less = by hand, and asked again after AGAIN_DAYS days; one line each.
# (c) fewer than five to compare, no answer from YouTube, or less than 48 hours of figures: it waits and asks again the next day - no answer is never a yes and never a no. (d) once the program uploads for good, the middle
# of its next five films under a third of the five a person put up before it: back to hand, once, one line, and by hand from then on.
# YouTube gives no program how often a film was put in front of people in the feed (lifetime._sources, its note): every figure here is VIEWS from the Shorts feed.
from __future__ import annotations
import datetime as dt, json, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

CELL = "POST_BY_HAND_STATE"
TEN, FIVE = 10, 5          # films a person put up with views from the Shorts feed before the one trial; films on each side of a comparison
FIRST_DAYS = 2             # the first two Pacific days of a film (day 0 = the Pacific day it went public, as tab Lifetime counts them)
WAIT_H = 72                # the trial is judged so many hours after it went public
AGAIN_DAYS = 30            # after a no, the question is asked again after so many days
SHARE = 3                  # a third: the trial's views times SHARE against the middle of the five

def state():
    """The cell POST_BY_HAND_STATE as a dict: mode "hand" (default), "trial" or "program"; film = the trial film's id; trials = every film that went up as a trial; open = when the trial was opened; after = the hour after
    which a late upload of the pipeline counts as the trial; next = when a no is asked again; program_from / back_at = from which film's making on the program uploads, and from which on a person again; base = the middle
    of the five a person put up, at the yes; checked = when (d) was decided."""
    try: v = json.loads(S("POST_BY_HAND_STATE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _keep(st): set_setting(CELL, json.dumps(st, separators=(",", ":"), sort_keys=True))

def asked():
    """May a person be asked to put up what an upload by code could not (release.by_phone)? The cell alone, whoever uploads now."""
    return S("POST_BY_HAND_ON", bool)

def by_hand(row=None, take=False, now=None):
    """THE one question the readers of POST_BY_HAND_ON ask: does this film (its row of tab Specials) go up by a person? `row` None = the channel as it stands now. Cell POST_BY_HAND_ON FALSE = no film, as before. A trial
    film never; a film made while the program uploads for good never. `take` = the ONE place a finished film's road is chosen (storyrun): while a trial is open and none is taken yet, this film is taken - unless it is a
    hit's next film."""
    if not S("POST_BY_HAND_ON", bool): return False
    st = state(); mode = st.get("mode") or "hand"
    if row is None: return mode != "program"
    fid = str(row.get("id") or "")
    if fid and fid in (st.get("trials") or []): return False
    if take and mode == "trial" and not st.get("film") and fid:
        from whatifs import shorts2 as SH
        if not SH.tells(row):
            st.update(film=fid, trials=(st.get("trials") or []) + [fid]); _keep(st)
            log(f"Short {fid}: the one film the pipeline puts up itself, to see whether YouTube's Shorts feed takes such a film as it takes one a person put up; no card asks anybody for it", "INFO", fid); return False
    t = parse_iso(row.get("made")) or now or now_utc(); p = parse_iso(st.get("program_from")); b = parse_iso(st.get("back_at"))
    return not (p and t >= p and not (b and t >= b))

# ------------------------------------------------------------------ the figures, read from tab Lifetime only
def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def _rows():
    """Our own Shorts of the present channel on tab Lifetime, oldest public first."""
    from whatifs import lifetime as LIFE
    rs = [r for r in store().rows(LIFE.TAB) if r.get("kind") == "short" and parse_iso(r.get("published")) and not LIFE.old(r.get("published"))]
    return sorted(rs, key=lambda r: parse_iso(r["published"]))

def _ledger():
    from whatifs import publish as PUB
    return {str(x.get("yt_id") or "") for x in store().rows(PUB.LEDGER)}

def _by_person(r, ledger):
    """Did a person put this film up? Its private file was found on the channel (publicdoor.hand_in), or the video is on no line of the upload ledger: nothing of ours uploaded it (shorts2.posted_by_hand reads it so)."""
    from whatifs import publicdoor as DOOR
    return bool(DOOR.hand_in(r.get("video_key"))) or str(r.get("yt_id") or "") not in ledger

def _own(r):
    """The pipeline's own late upload of a film nobody put up in time (publicdoor.record_hand, own)."""
    from whatifs import publicdoor as DOOR
    k = r.get("video_key"); return bool(DOOR.hand_vid(k)) and not DOOR.hand_in(k)

def _feed(r, days=None):
    """Its views from the Shorts feed (YouTube's source SHORTS), on its first `days` Pacific days or on all."""
    from whatifs import lifetime as LIFE
    return int(sum(_n(d[1]) for d in LIFE._js(r.get("sources")).get("SHORTS") or [] if days is None or 0 <= int(_n(d[0])) < days))

def _read(r):
    """Are its first two days read by source? YouTube answered (its sources stand on the row) and two whole days are processed. No answer or less than 48 hours of figures = no."""
    return bool(r) and bool(str(r.get("sources") or "").strip()) and _n(r.get("covered")) >= FIRST_DAYS

def _tell(word, text, now):
    from whatifs import notify as NT
    log(f"uploads by program: {text}"); NT.send("plan_turn", text, tier="week", dedupe_key=f"plan_turn|handback|{word}|{iso(now)[:10]}")

def _dead(fid):
    """A trial film that will never go public (the film judge said no, or it is held): the next film whose turn it is is taken instead - still one at a time."""
    from whatifs import publicdoor as DOOR
    r = next((x for x in store().rows("Specials") if str(x.get("id")) == fid), None) or {}
    return DOOR.verdict(fid)[0] == "fail" or str(r.get("status") or "").startswith(("HELD", "FILE_HELD"))

# ------------------------------------------------------------------ once a day (manage.learn)
def daily(now=None):
    """Once a day, never in a pause, only while the cell POST_BY_HAND_ON is TRUE: (a) opens the trial, (b) and (c) judge it, (d) the way back. Reads tab Lifetime, the upload ledger and the film records; writes only its
    cell and one line at a turn. Returns what it did: "" nothing, "trial" a trial is open and waits for its film or its days, "wait" (c), "yes", "no", "kept" or "back"."""
    from whatifs.manage import paused
    if not S("POST_BY_HAND_ON", bool) or paused(): return ""
    now = now or now_utc(); st = state(); mode = st.get("mode") or "hand"; rows = _rows(); ledger = _ledger(); hand = [r for r in rows if _by_person(r, ledger)]
    if mode == "hand":
        if st.get("back_at") or (parse_iso(st.get("next")) and now < parse_iso(st["next"])): return ""
        fed = [r for r in hand if _feed(r) > 0]
        if len(fed) < TEN: return ""
        st.update(mode="trial", open=iso(now), film="", after=fed[TEN - 1]["published"] if not st.get("decided") else iso(now)); _keep(st); mode = "trial"
        log(f"uploads by program: {len(fed)} films a person put up have views from the Shorts feed; the next film whose turn it is goes up by the pipeline itself, once")
    if mode == "trial": return _judge(st, rows, hand, now)
    if mode == "program" and not st.get("checked"): return _check(st, rows, ledger, now)
    return ""

def _judge(st, rows, hand, now):
    """(b) and (c)."""
    fid = str(st.get("film") or "")
    if fid and _dead(fid): log(f"Short {fid}: the trial film will not go public; the next film whose turn it is is the trial", "INFO", fid); st["film"] = fid = ""; _keep(st)
    if not fid:
        after = parse_iso(st.get("after")); own = next((r for r in rows if _own(r) and after and parse_iso(r["published"]) > after), None)
        if not own: return "trial"
        fid = str(own["video_key"]); st.update(film=fid, trials=sorted(set(st.get("trials") or []) | {fid})); _keep(st)
        log(f"Short {fid}: the pipeline had put it up itself, as nobody did in time, after those ten: it is the trial, no other film is spent", "INFO", fid)
    r = next((x for x in rows if str(x.get("video_key")) == fid), None); t = parse_iso((r or {}).get("published"))
    if not t or now - t < dt.timedelta(hours=WAIT_H): return "trial"
    five = [x for x in hand if parse_iso(x["published"]) < t and _read(x)][-FIVE:]
    if not _read(r) or len(five) < FIVE:
        log(f"uploads by program: the trial film {fid} is not judged yet ({'its first two days are not read by source' if not _read(r) else f'only {len(five)} films a person put up have their first two days read'}); asked again tomorrow", "INFO", fid)
        return "wait"
    base = statistics.median(_feed(x, FIRST_DAYS) for x in five); v = _feed(r, FIRST_DAYS)
    seen = f"The film the pipeline put up itself had {v:,} views from the Shorts feed in its first two days; the last {FIVE} films a person put up had {base:,.0f} in the middle"
    if SHARE * v >= base:
        st.update(mode="program", program_from=iso(now), base=base, film="", decided=iso(now)); _keep(st)
        _tell("yes", f"{seen}, and a third of that was enough. From now on every film goes up by the pipeline itself; nobody needs to put a film up.", now); return "yes"
    st.update(mode="hand", next=iso(now + dt.timedelta(days=AGAIN_DAYS)), film="", decided=iso(now)); _keep(st)
    _tell("no", f"{seen}, and it needed a third of that. So the films still go up by a person, as before; in {AGAIN_DAYS} days the pipeline tries one film again.", now); return "no"

def _check(st, rows, ledger, now):
    """(d): once, the middle of the program's next five films against the middle of the five a person put up before it."""
    p = parse_iso(st.get("program_from")); trials = set(st.get("trials") or [])
    got = [r for r in rows if p and parse_iso(r["published"]) >= p and str(r.get("video_key")) not in trials and not _by_person(r, ledger) and _read(r)][:FIVE]
    if len(got) < FIVE: return ""
    m = statistics.median(_feed(r, FIRST_DAYS) for r in got); base = _n(st.get("base"))
    if SHARE * m < base:
        st.update(mode="hand", back_at=iso(now), checked=iso(now)); _keep(st)
        _tell("back", f"The first {FIVE} films the pipeline put up itself had {m:,.0f} views from the Shorts feed in their first two days in the middle, under a third of the {base:,.0f} of the films a person put up before. "
              "So the films go up by a person again, from the next one on: each film's card says what to do.", now); return "back"
    st["checked"] = iso(now); _keep(st); log(f"uploads by program: the first {FIVE} films the pipeline put up itself had {m:,.0f} views from the Shorts feed in their first two days in the middle; it goes on so"); return "kept"
