"""The buffer (ROLES B3, his item 636): a Short or a long video that failed or was held does not lose the month its place - it is made up in the same month at the next free slot while the month's money holds it; what the month's end leaves is carried into the next month until it is made (P1 of job 26: owed Shorts the money cannot hold wait for his word on ONE figure), and he gets ONE line with the count. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import calendar, datetime as dt, math
from zoneinfo import ZoneInfo
from whatifs.core import S, log, store, now_utc, parse_iso, set_setting, scrub

ET = ZoneInfo("America/New_York")
NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LOST_LONG = ("FAILED", "HOLD_QC", "KILLED", "SKIPPED", "DROPPED", "HELD_BY_OWNER")      # T23 (job 26): + his refusal; a long video's slot is lost when its video failed, was held (or held and dropped), was skipped below the bar or dropped (JOB 24 B: both left the month a video short), its time passed and no video of that slot went up
MADE_LONG_BAD = ("KILLED", "FAILED", "SKIPPED", "DROPPED")   # T5 (job 26): a dropped film did not go out; governor.long_videos_this_month leaves these out
LEAD_H = 12                                       # a make-up slot is at least this many hours away: the making has its retries before it

def on(): return S("MAKEUP_ON", bool)

def _mk(t): return t.strftime("%Y-%m")

def _prev(mk):
    y, m = int(mk[:4]), int(mk[5:7]); return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"

def _days(now): return calendar.monthrange(now.year, now.month)[1]

def no_count():
    """While every Short is a story no count of films ends a month (board row 5, his items 1115 and 1146): the month's money, one film an India day and the hours between two do. SHORTS_PER_MONTH, PUSH_MONTH_SHORTS and January's
    23 or 27 are then what the pace aims at when the money was not read (story_gap), never a lid - and a month without a count owes and carries nothing."""
    from whatifs import storyshort as STY
    return STY.on()

def days_left(now): return calendar.monthrange(now.year, now.month)[1] - now.day + 1

def carried(mk=None, now=None):
    """(Shorts, long videos) carried INTO month mk by its turn (cell MAKEUP_CARRY 'YYYY-MM:shorts:long'); (0, 0) for any other month."""
    mk = mk or _mk(now or now_utc()); parts = str(S("MAKEUP_CARRY") or "").split(":")
    if len(parts) != 3 or parts[0] != mk: return 0, 0
    try: return max(0, int(parts[1])), max(0, int(parts[2]))
    except ValueError: return 0, 0

# ------------------------------------------------------------------ Shorts
def _cadence_rows(mk):
    from whatifs import shorts2 as SH
    return [r for r in SH._rows() if not SH._followup(r) and str(r.get("ts") or "").startswith(mk)]

def _lost_made(r):
    """JOB 26 D6: a Short MADE and never posted by any road - kept back by its file gate, by his Remake, or after its hand-over failed too long."""
    from whatifs import shorts2 as SH, specials as SP
    return SH._file_held(r) or (SH._made(r) and str(r.get("status") or "") in (SP.REMADE, SH.HANDOVER_OLD))

def short_lost(mk):
    """Shorts of the cadence of month mk that were NOT made (held at the short gate, or their job crashed) and, LOST SHORT 15 Dec, those MADE and kept
    back by the gate of their finished file (FILE_HELD, shorts2._file_held): such a Short is never posted, so its place is made up (the money doors of
    the make-up decide as for any other lost place): a place each. Any other Short that was made (kept by the release rule, which his own tap can
    still post, or not posted on a platform) is made - never made again (no video is paid twice). A winner's follow-up is outside the cadence."""
    from whatifs import shorts2 as SH
    return sum(1 for r in _cadence_rows(mk) if SH._unmade(r) or _lost_made(r))      # LOST SHORT 15 Dec: a Short kept back after it was made is a lost place

def short_made(mk):
    from whatifs import shorts2 as SH
    return sum(1 for r in _cadence_rows(mk) if SH._made(r) and not _lost_made(r) and not SH._kept(r))      # T5 (job 26): a kept Short is not made, as in the cadence; LOST SHORT 15 Dec: a FILE_HELD Short is lost, not made

def lost_late(r, now=None):
    """R-c (job 26): a Short MADE in an earlier month and given up now - its failed hand-over given up (shorts2.HANDOVER_OLD) or his Remake
    (specials.REMADE) - was counted as made when its month turned, so that month's place was never carried. It is carried into this month, once
    (MAKEUP_CARRY + 1). r = its row as it stood BEFORE the give-up was written; the caller runs this month's turn first. Given up in its own month:
    nothing here (that month owes it, P1). MAKEUP_ON FALSE or the turn not run: nothing (old bytes). Returns True when one was carried."""
    if not on(): return False
    from whatifs import shorts2 as SH
    now = now or now_utc(); mk = _mk(now); made_mk = str(r.get("ts") or "")[:7]
    if not made_mk or made_mk >= mk or SH._followup(r) or not SH._made(r) or _lost_made(r) or SH._kept(r): return False
    if not str(S("MAKEUP_CARRY") or "").startswith(mk + ":"): return False
    c, l = carried(mk); set_setting("MAKEUP_CARRY", f"{mk}:{c + 1}:{l}")
    log(f"make-up: Short {r.get('id')} of {made_mk} was given up in {mk}; its place is carried into {mk} ({c + 1} Shorts carried)", episode=r.get("id"))
    return True

def own_pace(now, per_w, apart, made):
    """P1 (job 26): how many more Shorts the cadence makes at its own pace before the month ends - counted the cadence's own way (at most per_w of this
    month's Shorts in any 7 days, `apart` hours from the last), so a month on its pace is never read as behind (an owed Short rides above the week's rate)."""
    mk = _mk(now); y, m = now.year, now.month
    end = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=dt.timezone.utc)
    times = sorted(t for t in made if t.strftime("%Y-%m") == mk); last = max(made) if made else None; t, n = now, 0
    while n < 400:
        t0 = t
        if last is not None: t = max(t, last + dt.timedelta(hours=apart))
        recent = sorted(x for x in times if 0 <= (t - x).total_seconds() < 7 * 86400)
        if len(recent) >= per_w: t = max(t, recent[-per_w] + dt.timedelta(days=7))
        if t != t0: continue
        if t >= end: break
        times.append(t); last = t; n += 1
    return n

def short_terms(now, per_w, per_m, made_month, made=None, apart=None):
    """(Shorts a week, Shorts this month, the longest gap in hours or None) the cadence runs on. P1 of job 26 (the desk's rulings of 18 Dec, G24): the
    month owes its count (with what was carried into it) less what was made, whatever the reason a place was not made (a pause, a held try, a lost
    file). While the cadence at its own pace (own_pace, when the cadence gives its Shorts and gap) cannot reach that count in the days left, the Shorts owed ride above the week's rate (the week and its cap
    are the cadence's own) at as many a day as the days left need - never more than OWED_DAY_MAX an India day (shorts2.cadence), each at least
    OWED_GAP_MIN_H hours after the last. HELD_WAIT_H after a held try and every money door still ask. MAKEUP_ON FALSE: the counts as given (old bytes)."""
    if on(): turn(now)
    from whatifs import governor as G
    if G.long_first(): return per_w, G.shorts_plan(now), None      # long films first: the month has a count (0 allowed); nothing is owed
    if no_count(): return per_w, _days(now), None             # one a day: the most any month has
    if not on(): return per_w, per_m, None
    mk = _mk(now)
    per_m = _carry_m(mk, now, per_w, per_m)                   # T4 (job 26): the month's count with its carry - the same helper as month_count
    need = max(0, per_m - made_month); left = days_left(now)
    room = own_pace(now, per_w, apart, made) if made is not None and apart else int(per_w * left / 7)
    if need <= room: return per_w, per_m, None
    return max(per_w, 7 * OWED_DAY_MAX), per_m, owed_gap(now, need)

OWED_DAY_MAX = 3                 # G24 (the desk, 18 Dec): at most 3 Shorts an India day while the month owes
OWED_GAP_MIN_H = 5               # row L43 (25 Dec 2026): each at least 5 hours after the last, made and public (it was 4; a film within 2 to 3 hours of the last had 37% fewer views, five hours apart none were lost: NOTES A5, reported)
def day_most(now):
    """The most Shorts of an India day: OWED_DAY_MAX - but while every Short is a story ONE (the desk, 24 Dec 2026); a hit's follow-up is not counted, it may be the second film of that day, never a third (shorts2.cadence, shorts2.extra_due, release._same_day)."""
    return 1 if no_count() else OWED_DAY_MAX

def _paid_for(now):
    """How many more films the month's money pays, asked as if the month made one a day (governor.motion_share: the live reading holds the count of the plan's own cell); not read: what is left of the pace's aim."""
    from whatifs import governor as G, push as PU, shorts2 as SH
    try: sh = G.motion_share(now, _days(now))
    except Exception as e: log(f"the films the month's money pays were not read ({scrub(e)[:100]}): the pace goes by its aim", "WARN"); sh = None
    if sh: return sh["pays"]
    return max(0, PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int)))[1] - SH.made_this_month(now))

def story_gap(now, left, made, ready=0):
    """The hours from the last story to the next: the films still to come, evenly over what is left of the month since that last one - as many as wait finished (`ready`) and the month's money still pays, `left` at most. When
    neither is one the pace adds no wait of its own: the money door refuses."""
    end = dt.datetime(now.year + now.month // 12, now.month % 12 + 1, 1, tzinfo=dt.timezone.utc); last = max((t for t in made if t.strftime("%Y-%m") == _mk(now)), default=now)
    left = min(left, ready + _paid_for(now) or left); return max(float(OWED_GAP_MIN_H), (end - last).total_seconds() / 3600 / (max(1, left) + 0.5))

def due_from(last, apart):
    """From when the next story is due, `apart` hours after the `last` one: from the first minute of the India day on which they are over, never under OWED_GAP_MIN_H after it. The clock really passes three to five times a day: a wait
    to the hour was over an hour after a pass, the next two came in the night, and the day had no film (24 Dec 2026: 5, 8 and 5 films in three simulated lives of 14 days)."""
    from whatifs.notify import IST
    return max(last + dt.timedelta(hours=OWED_GAP_MIN_H), (last + dt.timedelta(hours=apart)).astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0))

OWED_KIND = "owed_money"         # the card of before the open rows, row 9 (23 Dec 2026): it asked him for more money; close_old takes an open one away

def _ist_days_left(now):
    from whatifs.notify import IST
    d = now.astimezone(IST)
    if d.month != now.month: return 1
    return calendar.monthrange(d.year, d.month)[1] - d.day + 1

def owed_gap(now, need):
    """P1 (G24): the hours between two owed Shorts - as many a day as `need` in the India days left asks (at most OWED_DAY_MAX), spread over the hours
    a Short may start (from SHORTS_START_HOUR_IST to midnight); one a day or fewer: spread over the days after today (on the month's last India day,
    OWED_GAP_MIN_H)."""
    days = max(1, _ist_days_left(now)); per_day = min(OWED_DAY_MAX, math.ceil(need / days))
    window = max(1.0, 24.0 - S("SHORTS_START_HOUR_IST", float))
    if per_day <= 1: return max(float(OWED_GAP_MIN_H), 24.0 * (days - 1) / max(1, need))
    return max(float(OWED_GAP_MIN_H), window / per_day)

def tapped(mk):
    """D-P1: the month's cap he set by a tap on the owed money card of before (none is sent any more; cell OWED_MONEY_TAPS 'YYYY-MM=rupees,...'), or None."""
    for part in str(S("OWED_MONEY_TAPS") or "").split(","):
        k, _, v = part.strip().partition("=")
        if k.strip() == mk:
            try: return float(v)
            except ValueError: return None
    return None

def close_old():
    """The open rows, row 9 (his items 814, 830): no card asks him for more money; one of before that is still open leaves by itself. The daily job."""
    from whatifs import notify as NT
    NT.close_key(f"{OWED_KIND}|", "no card asks you for money any more", prefix=True)

def short_left_over(mk):
    """P1 (job 26): what month mk owed and did not make - its count (month_count, with its own carry) less what was made, whatever the reason. A month
    in which the cadence never ran (not one Short of it, made or not) owes nothing: there was no channel to owe to (before the Shorts began)."""
    if no_count() or not _cadence_rows(mk) and not carried(mk)[0]: return 0
    return max(0, month_count(mk) - short_made(mk))

def _carry_m(mk, now, per_w, per_m):
    """T4 (job 26): the month's count with the Shorts carried into it - P1: the whole month, until they are made (what the month does not make is
    carried again by the next turn)."""
    c, _l = carried(mk)
    return per_m + c

def month_count(mk, now=None):
    """T4 (job 26): THE count of Shorts of month mk - SHORTS_PER_MONTH, the push's count while it runs (push.terms) and its carry (P1: until made). The
    cadence (short_terms), what the month left over (short_left_over) and the release rule's door for a kept Short read it. A past month: its last day.
    While every Short is a story: its days (no_count); long films first: governor.shorts_plan."""
    from whatifs import governor as G, push as PU
    now = now or now_utc()
    if _mk(now) != mk: y, m = int(mk[:4]), int(mk[5:7]); now = dt.datetime(y, m, calendar.monthrange(y, m)[1], 12, tzinfo=dt.timezone.utc)
    if G.long_first(): return G.shorts_plan(now)
    if no_count(): return calendar.monthrange(int(mk[:4]), int(mk[5:7]))[1]
    per_w, per_m, _g = PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int)))
    return _carry_m(mk, now, per_w, per_m) if on() else per_m

# ------------------------------------------------------------------ long videos
def _publish_days():
    from whatifs import governor as G
    return {NAMES.index(d.strip()[:3]) for d in str(G.publish_days() or "").split(",") if d.strip()[:3] in NAMES}

def _by_slot(eps, mk):
    out = {}
    for e in eps:
        s = str(e.get("slot_et") or "")
        if s.startswith(mk): out.setdefault(s, []).append(e)
    return out

def _lost(s, es, now):
    t = parse_iso(s)
    gone = lambda x: (not x.get("yt_id") or str(x.get("status") or "").upper() in ("DROPPED",) + REFUSED or "lost_after_upload" in str(x.get("notes") or "")      # T5 (job 26): a film dropped after its upload is lost
                      or (str(x.get("status") or "").upper() == "SKIPPED" and NO_VERDICT_NOTE in str(x.get("notes") or "")))      # T12 (job 26): uploaded private, never judged in the judged days
    return bool(t and t <= now and all(gone(x) for x in es) and all(str(x.get("status") or "").upper() in LOST_LONG for x in es))

NO_VERDICT_NOTE = "no film verdict after the judged days"      # T12 (job 26): publicdoor._lose writes it on a long video that waited too long; its place is lost
REFUSED = ("HELD_BY_OWNER", "KILLED")      # T23 (job 26, DF): a film he refused after its upload stays private and refused; its place is lost

def _tell_refused(mk, eps, now):
    """T23 (job 26): ONE line to him for each refused film whose place the month now owes - never a second, open or closed."""
    keys = {str(r.get("dedupe_key") or "") for r in store().rows("Owner_Actions")}
    for s_, es in _by_slot(eps, mk).items():
        if not _lost(s_, es, now): continue
        for e in es:
            k = f"refused|{e.get('episode_id')}"
            if e.get("yt_id") and str(e.get("status") or "").upper() in REFUSED and k not in keys:
                from whatifs import notify as NT
                NT.send("slot_skipped", f"{e.get('title') or e.get('episode_id')} stays refused; one more long video is made this month if the money holds.", episode=e.get("episode_id"), dedupe_key=k); keys.add(k)

def _before_start(mk):
    """P2 (job 26): True for a month before the first month LONG_OWED_FROM names (none named: never)."""
    import json
    try: d = json.loads(str(S("LONG_OWED_FROM") or "").strip() or "{}")
    except ValueError: d = {}
    named = sorted(k for k in d if isinstance(k, str) and len(k) == 7) if isinstance(d, dict) else []
    return bool(named) and mk < named[0]

def _owed_from(mk):
    """P2 (job 26): LONG_OWED_FROM's day for month mk, or None (the month's 1st)."""
    import json
    try: d = json.loads(str(S("LONG_OWED_FROM") or "").strip() or "{}")
    except ValueError: d = {}
    v = d.get(mk) if isinstance(d, dict) else None
    try: return dt.date.fromisoformat(str(v)) if v else None
    except ValueError: return None

MISSED_AFTER_MIN = 60      # P2 (job 26): a publishing day's slot counts as passed this long after the publish hour and its widest jitter (a trial hour moves it by one hour)

def long_missed(mk, eps=None, now=None):
    """P2 (job 26): the publishing days of month mk, from max(its 1st, LONG_OWED_FROM[mk]) to now, whose slot passed with no row of that day at all - a
    day that passed in a pause, or that machine time held (the hold writes no row): a place each. A day with a row is long_lost's. 0 when off."""
    if not on(): return 0
    now = now or now_utc(); eps = store().rows("Episodes") if eps is None else eps
    if _before_start(mk): return 0      # a month before the first one LONG_OWED_FROM names owes none: the channel had not begun
    y, m = int(mk[:4]), int(mk[5:7]); day = dt.date(y, m, 1); start = _owed_from(mk)
    if start and start > day: day = start
    held = {t.astimezone(ET).date() for t in (parse_iso(s) for s in _by_slot(eps, mk)) if t}
    late = dt.timedelta(minutes=max(0, S("PUBLISH_JITTER_MIN", int)) + MISSED_AFTER_MIN); pd = _publish_days(); n = 0
    while day.month == m and _slot_time(day) + late <= now:
        if day.weekday() in pd and day not in held: n += 1
        day += dt.timedelta(days=1)
    return n

def _target(mk, eps, cap):
    """P2 (job 26): how many long videos month mk is to have (0 while stories run: the counts are tops, not promises) - cap, or, when LONG_OWED_FROM names a day for it, its publishing days from that day on and
    the days before it that hold a row (a lost row is owed whatever its day), no more than cap: the days before his start with no row are not owed."""
    if no_count(): return 0
    start = _owed_from(mk)
    if not start: return cap
    y, m = int(mk[:4]), int(mk[5:7]); day, pd, n = max(dt.date(y, m, 1), start), _publish_days(), 0
    while day.month == m:
        n += day.weekday() in pd; day += dt.timedelta(days=1)
    before = len({t.astimezone(ET).date() for t in (parse_iso(s) for s in _by_slot(eps, mk)) if t and t.astimezone(ET).date() < start})
    return min(cap, n + before)

def long_lost(mk, eps=None, now=None):
    """Slots of month mk whose long video failed (never uploaded), was held, or was held and dropped, whose time has passed, and for which no video
    went up: a place each. A held video is never made again - it keeps its own row and his tap; the make-up is a new video for a new slot. While stories run: none."""
    if no_count(): return 0
    now = now or now_utc(); eps = store().rows("Episodes") if eps is None else eps
    return sum(1 for s, es in _by_slot(eps, mk).items() if _lost(s, es, now)) + long_missed(mk, eps, now)      # P2 (job 26): + the days that passed with no row

def _held_lost(mk, eps, now):
    """Of the lost slots, those that governor.long_videos_this_month still counts (held at the gate: not failed, not dropped)."""
    return sum(1 for s, es in _by_slot(eps, mk).items() if _lost(s, es, now) and any(str(x.get("status") or "").upper() == "HOLD_QC" for x in es))

def _made_up(mk, eps):
    """Long videos of month mk on a make-up day (not a publishing day) that went on - P2 (job 26): the whole month, not its first week only."""
    pd = _publish_days(); n = 0
    for s, es in _by_slot(eps, mk).items():
        t = parse_iso(s)
        if t and t.astimezone(ET).weekday() not in pd and any(str(x.get("status") or "").upper() not in MADE_LONG_BAD + ("HOLD_QC",) for x in es): n += 1
    return n

def long_room(now=None, eps=None):
    """How many long videos above the month's maximum this month may hold: its held places (governor counts them; their make-up is another video)
    and its carry (P2 of job 26: until it is made - made or still to make, it is above the maximum). 0 with MAKEUP_ON FALSE (old bytes)."""
    if not on(): return 0
    now = now or now_utc(); eps = store().rows("Episodes") if eps is None else eps; mk = _mk(now); _c, l = carried(mk)
    return _held_lost(mk, eps, now) + l

def _slot_time(day):
    try: hh, mm = [int(x) for x in (str(S("PUBLISH_HOUR_ET")).strip() + ":0").split(":")[:2]]
    except Exception: hh, mm = 10, 0
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=ET).astimezone(dt.timezone.utc)

def _key(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def long_slots(eps=None, now=None):
    """[the make-up slot] when this month still owes a long video: a place lost this month that its regular slots left cannot carry, or one carried
    into its first week (made in that week, or never). The slot is the first day that is not a publishing day, LEAD_H hours away or more, inside this
    month (inside its first week for a carried one), at the publish hour, whose slot no episode holds - and only while the month's money holds it
    beside every regular slot left and the month's Shorts (governor.month_fit). [] otherwise; [] when off."""
    if not on(): return []
    from whatifs import governor as G
    now = now or now_utc(); turn(now); eps = store().rows("Episodes") if eps is None else eps; mk = _mk(now); _c, l = carried(mk)
    if no_count(): return []      # no long video is owed while stories run
    try: _tell_refused(mk, eps, now)
    except Exception as e: log(f"make-up: the refused film's line was not sent: {scrub(e)[:100]}", "WARN")
    mu1 = min(l, _made_up(mk, eps))
    have = G.long_videos_this_month(now) - _held_lost(mk, eps, now) - mu1
    taken = {str(e.get("slot_et") or "") for e in eps}; pd = _publish_days(); month = now.astimezone(ET).month
    regular = 0; day = now.astimezone(ET).date()
    while day.month == month:
        t = _slot_time(day)
        if day.weekday() in pd and t > now and _key(t) not in taken: regular += 1
        day += dt.timedelta(days=1)
    own = min(long_lost(mk, eps, now), max(0, _target(mk, eps, min(G.max_long_videos(), G.slots(now))) - have - regular))
    owed = own + max(0, l - mu1)      # P2 (job 26): a carried long video is owed until it is made
    if owed <= 0: return []
    try: fit = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int), extra_inr=G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float), now=now)
    except Exception as e: log(f"make-up: the month's money could not be read ({scrub(e)[:100]}) - no make-up slot", "WARN"); return []
    if not fit["fits"]:
        log(f"make-up: {owed} long video(s) owed, but the month's money does not hold them (Rs {fit['free_inr']:.0f} free) - they wait until it does", "WARN"); return []      # the open rows, row 9: nobody is asked for money
    day = (now + dt.timedelta(hours=LEAD_H)).astimezone(ET).date()
    while day.month == month:
        t = _slot_time(day)
        if day.weekday() not in pd and t >= now + dt.timedelta(hours=LEAD_H) and _key(t) not in taken: return [t]
        day += dt.timedelta(days=1)
    return []

def long_left_over(mk, eps=None, now=None):
    """What month mk lost and did not make up: its lost places (P2: and its days missed) and its carry not made, no more than its count (with that carry) was short of its maximum."""
    from whatifs import governor as G
    if no_count(): return 0
    eps = store().rows("Episodes") if eps is None else eps; l = carried(mk)[1]
    went = sum(1 for es in _by_slot(eps, mk).values() if any(str(x.get("status") or "").upper() not in MADE_LONG_BAD + ("HOLD_QC",) for x in es))
    return min(long_lost(mk, eps, now or now_utc()) + l, max(0, _target(mk, eps, G.max_long_videos()) + l - went))      # P2 (job 26): a carry not made is carried again

# ------------------------------------------------------------------ the month's turn
def turn(now=None):
    """At the first look of a month: what the month before owed and did not make is carried into this month. P1 (job 26): every Short it owed is
    carried and stays owed until it is made; when this month's free money (governor.month_fit) cannot hold them, they wait until it does, through this
    month; then they lapse (the open rows, row 9: nobody is asked for money). A long video is carried as before: only as much as the money holds. He gets ONE line. Once a month
    (MAKEUP_CARRY). Returns (Shorts, long videos) carried; None when off."""
    if not on(): return None
    now = now or now_utc(); mk = _mk(now)
    if str(S("MAKEUP_CARRY") or "").startswith(mk + ":"): return carried(mk)
    from whatifs import governor as G
    pm = _prev(mk); sh, lg = (0, 0) if pm < str(S("MAKEUP_FROM") or "") else (short_left_over(pm), long_left_over(pm, now=now)); took_l = 0      # MAKEUP_FROM: 2027-01 as it ships, so December's are not laid on January; empty = every month's are carried
    gone = min(sh, max(0, carried(pm)[0] - short_made(pm))); sh -= gone; holds = not sh      # the open rows, row 9: what was already carried once and not made lapses (the oldest are made first); one weekly line says it
    def fits(s_, l_):
        return G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int) + s_, extra_inr=l_ * G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float), now=now)["fits"]
    try:
        if sh and lg and fits(sh, lg): took_l, holds = lg, True
        else:
            if lg and fits(0, lg): took_l = lg
            if sh and fits(sh, 0 if not took_l else took_l): holds = True
    except Exception as e: log(f"make-up: the month's money could not be read ({scrub(e)[:100]}) - the long video not carried; the Shorts are carried", "WARN")
    took = (sh, took_l)
    set_setting("MAKEUP_CARRY", f"{mk}:{took[0]}:{took[1]}")
    if gone: set_setting("MAKEUP_LAPSED", f"{mk}:{gone}"); log(f"make-up: {gone} Short(s) carried into {pm} lapse: the month's money did not reach them")
    if sh or lg: log(f"make-up: {pm} left {sh} Short(s) ({short_lost(pm)} of its places lost to a held or failed making) and {lg} long video(s) not made; carried into {mk}: {took[0]} and {took[1]}")
    moving = bool(sh) and G.motion_on()      # P1 (the moving opening): the month's money is shared over its own Shorts first - the carried ones come after them, and no card asks for money
    if moving:
        try:
            from whatifs import notify as NT
            NT.send("carry", f"Last month made {sh} Short{'s' if sh != 1 else ''} fewer than its count. {'They come' if sh != 1 else 'It comes'} after this month's own, from the money left then; "
                    "what it does not pay is carried on. Nothing to do.", tier="week", dedupe_key=f"carry|{mk}|shorts")
        except Exception as e: log(f"make-up: the carry line was not sent: {scrub(e)[:100]}", "WARN")
    told = (sh if holds and not moving else 0, took_l)
    if any(told):
        try:
            from whatifs import notify as NT
            what = " and ".join(x for x in (f"{told[0]} Short{'s' if told[0] != 1 else ''}" if told[0] else "", f"{told[1]} long video{'s' if told[1] != 1 else ''}" if told[1] else "") if x)
            many = sum(told) > 1
            NT.send("carry", f"Last month made {what} fewer than its count. This month's money holds {'them' if many else 'it'}, so {'they are' if many else 'it is'} "
                    "made this month, beside this month's own. Nothing to do.", tier="week", dedupe_key=f"carry|{mk}")
        except Exception as e: log(f"make-up: the carry line was not sent: {scrub(e)[:100]}", "WARN")
    return took

def lapse_line(now=None):
    """The weekly mail's one line in a month's first week: the Shorts carried into the month before that its money did not reach, no longer made. [] for nothing."""
    now = now or now_utc(); k, _, v = str(S("MAKEUP_LAPSED") or "").partition(":")
    if k != _mk(now) or now.day > 7 or not v.isdigit(): return []
    n = int(v); of = calendar.month_name[int(_prev(_prev(k))[5:7])]
    return [f"{n} Short{'s' if n != 1 else ''} owed from {of} {'are' if n != 1 else 'is'} no longer made: the month's money did not reach {'them' if n != 1 else 'it'}. The money stays as you set it."]
