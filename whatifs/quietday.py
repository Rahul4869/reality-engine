"""The quiet hours of the clock: a pass with nothing due is a light one, and pre-production's hourly look is part of the full one. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt
from whatifs.core import S, FAKE, iso, log, now_utc, parse_iso, scrub, set_setting, store

# BATTLE A1 (22 Dec 2026). MEASURED on GitHub's own job times: the clock starts 29 to 31 times a day (the watchdog, every 50 minutes) and a pass bills 2 minutes - half of
# a quiet day's machine time - although most of them find nothing. The FULL pass has every tab read: it says until when nothing can be due (TICK_QUIET_UNTIL); a pass before
# that hour does only what may never wait - his KILL and what he gave - and bills one. Whatever else runs (a tap of his, a Short, a release) clears the cell: the next
# pass is a full one. What cannot be read is never called quiet.
OVER = ("FAILED", "DROPPED", "KILLED", "SKIPPED")      # a long video's row nothing is asked of any more
NEAR_H = 49.0          # a long video is read every hour from its public hour to the 48th (org/appetite.read), and its slot, its HD gate and its release lie before it
FRESH_H = 6.0          # a Short's first hours, and the hours in which what waits of it (a platform, the sharp picture) is tried at every pass; later at every full pass
LOOK_MIN = 55          # pre-production is asked for at most this often

def on(): return S("TICK_LIGHT_ON", bool)
def _most(): return dt.timedelta(minutes=max(0.0, min(150.0, S("TICK_QUIET_MIN", float))))      # never over 150: the dashboard calls a reading older than 3 hours old

def light(now=None):
    """True = this pass of the clock may be a light one: a full pass said so, and not longer ago than the limit."""
    now = now or now_utc(); u = parse_iso(S("TICK_QUIET_UNTIL"))
    return bool(on() and u and now < u <= now + _most())

def _alive(now):
    """Why every pass must be a full one now, or ""."""
    from whatifs import hdgate as HG, publicdoor as DOOR, release as REL, shorts2 as SH2, reachhelps as REACH
    from whatifs.manage import _makeup_slots, next_slots
    if REACH.waking(): return "a woken Short is to be made public again"
    st = store(); old = lambda t, h: t is None or (now - t).total_seconds() > h * 3600
    eps = st.rows("Episodes"); live = [e for e in eps if e.get("status") not in OVER]
    for e in live:
        t = parse_iso(e.get("slot_et"))
        if e.get("status") in ("PLANNING", "VOICING", "VISUALS", "UPLOADED", "RESUMING"): return "a video is being made"
        if t and abs((now - t).total_seconds()) < NEAR_H * 3600: return "a video is near its hour"
    if DOOR.may_start("long")[0]:
        taken = {str(e.get("slot_et"))[:16] for e in live}
        if any(0 < (s - now).total_seconds() < (S("PRODUCE_AHEAD_HOURS", float) + 3) * 3600 and iso(s)[:16] not in taken for s in next_slots(4) + _makeup_slots(eps)): return "a video's making may start"
    shorts = {r.get("id"): r for r in st.rows("Specials")}
    for r in shorts.values():
        if not old(parse_iso(r.get("made")) or parse_iso(r.get("ts")), FRESH_H): return "a Short is in its first hours"
    try: rs = REL.records()
    except Exception: return "release records could not be read"
    for r in rs:
        made = shorts.get(r.get("id")) or {}
        if r.get("state") in (REL.QUEUED, REL.RETRY, REL.SENDING) and not old(parse_iso(made.get("made")) or parse_iso(r.get("ts")), 24): return "a Short is on its way out"
    if any(r.get("state") == HG.WAITING and not old(parse_iso(r.get("uploaded")), 24) for r in st.rows("HD_Wait")): return "a video waits for its sharp picture"
    if SH2.due(now): return "a Short is due"
    from whatifs import comicfilm as CF, scenecut as SC
    if S("COMIC_ON", bool) and (CF.due(now) or CF.line_due(now)): return "a comic film is due"
    if S("SCENE_ON", bool) and SC.due(now): return "a scene Short is due"
    return ""

def _ends(now, end):
    """The hours between now and `end` at which something with a time is due."""
    from whatifs import breakout as BRK, digests as DGS, notify as NT, shorts2 as SH2
    out = []
    for r in NT.open_rows():                                      # his silence decides at a card's end
        out.append(parse_iso(r.get("expires_at")))
    for _k, _y, pub, kind in BRK._recent_videos(now): out += [parse_iso(pub) + dt.timedelta(hours=h) for h in (24, 48)]      # the two marks a Short is judged at
    last = [parse_iso(r.get("ts")) for r in store().rows("Specials") if r.get("kind") == "short"]; last = [t for t in last if t]
    if last and S("SHORTS_TRACK_ON", bool): out.append(max(last) + dt.timedelta(hours=float(SH2.gap_h())))
    loc = now.astimezone(DGS.IST)
    for k, used in (("SHORTS_START_HOUR_IST", S("SHORTS_TRACK_ON", bool)), ("DIGEST_DAILY_HOUR_IST", S("DIGEST_WA_ON", bool) and (S("DAILY_BRIEF_ON", bool) or str(S("DIGEST_WEEKLY_DAY") or "Sun")[:3] in {f"{loc + dt.timedelta(days=n):%a}" for n in (0, 1)})), ("NEEDS_HOUR_IST", S("TWO_SCREENS_ON", bool))):
        t = loc.replace(hour=max(0, min(23, S(k, int))), minute=0, second=0, microsecond=0)
        if used: out += [t, t + dt.timedelta(days=1)]
    return [t.astimezone(dt.timezone.utc) for t in out if t and now < t < end]

def after(action, started, now=None):
    """The full pass's last act (cli's tick, with the pass's start): pre-production is started when it is due, and the hour until which nothing is due is
    written ("" = the next pass is a full one). Never raises."""
    now = now or now_utc(); until = ""
    try: _preprod(now)
    except Exception as x: log(f"pre-production's look skipped: {type(x).__name__}: {scrub(x)[:120]}", "WARN")
    if not on(): return ""
    try:
        if action in ("idle", "paused"):
            why = _alive(now); end = started + _most()
            until = "" if why else iso(min([end] + _ends(now, end)))
    except Exception as x: log(f"the quiet hours were not worked out ({type(x).__name__}: {scrub(x)[:120]}): the next pass is a full one", "WARN")
    if str(S("TICK_QUIET_UNTIL") or "") != until: set_setting("TICK_QUIET_UNTIL", until)
    return until

def wake():
    """Whatever ran beside the clock may have left something due: the next pass is a full one. Never raises."""
    try:
        if str(S("TICK_QUIET_UNTIL") or "").strip(): set_setting("TICK_QUIET_UNTIL", "")
    except Exception as x: log(f"the quiet hours were not ended: {scrub(x)[:120]}", "WARN")

def _preprod(now):
    """Pre-production's look (it was a job of its own every hour: a paid minute beside a clock that has the tabs read). A yes starts its workflow, once an hour at most;
    that job looks again before it pays anything. In his pause it says yes for the free credit's stories alone (preprod.run, GAP A row 1)."""
    from whatifs import preprod as PP
    last = parse_iso(S("PREPROD_ASKED_AT"))
    if (last and (now - last).total_seconds() < LOOK_MIN * 60) or PP.run(check_only=True) != "yes": return False
    from whatifs import builds as BLD
    if BLD.dispatch("preprod.yml", {}): set_setting("PREPROD_ASKED_AT", iso(now)); return True
    return False
