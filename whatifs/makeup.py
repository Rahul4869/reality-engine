"""The buffer (ROLES B3, his item 636): a Short or a long video that failed or was held does not lose the month its place - it is made up in the same month at the next free slot while the month's money holds it; what the month's end leaves is carried into the next month's first week only when that month's free money holds it, and he gets ONE line with the count. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import calendar, datetime as dt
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

def _made_first_week(mk):
    from whatifs import shorts2 as SH
    return sum(1 for r in _cadence_rows(mk) if SH._made(r) and not _lost_made(r) and str(r.get("ts") or "")[8:10] <= "07")      # LOST SHORT 15 Dec: nor in the first week's count

def short_terms(now, per_w, per_m, made_month):
    """(Shorts a week, Shorts this month, the longest gap in hours or None) the cadence runs on. In the first seven days of a month the carried
    Shorts ride on top of both counts; after them only those really made then still count (the rest is not carried further). A place lost this
    month (a Short held or crashed) is made up while the cadence at its own pace cannot reach the month's count in the days left: one more a week
    for each such place, the gap shortened, never under HELD_WAIT_H (one paid writing a day). Never above SHORTS_WEEKLY_CAP a week. The money doors
    (the split, the long slots' reserve) still ask for every Short. MAKEUP_ON FALSE: the counts as given (old bytes)."""
    if not on(): return per_w, per_m, None
    from whatifs import shorts2 as SH
    turn(now); mk = _mk(now); c, _l = carried(mk); top = max(per_w, S("SHORTS_WEEKLY_CAP", int))
    per_m = _carry_m(mk, now, per_w, per_m)                   # T4 (job 26): the month's count with its carry - the same helper as month_count
    if c and now.day <= 7: per_w = min(top, per_w + c)
    left = days_left(now); room = int(per_w * left / 7)
    owed = min(short_lost(mk), max(0, per_m - made_month - room))
    if owed <= 0: return per_w, per_m, None
    return min(top, per_w + owed), per_m, max(float(SH.HELD_WAIT_H), 24.0 * left / max(1, per_m - made_month))

def short_left_over(mk):
    """What month mk lost and did not make up: its lost places, no more than its count (month_count) was short."""
    return min(short_lost(mk), max(0, month_count(mk) - short_made(mk)))

def _carry_m(mk, now, per_w, per_m):
    """T4 (job 26): the month's count with the Shorts carried into its first week: all of them in its first seven days, after them only those really made then."""
    c, _l = carried(mk)
    if not c: return per_m
    return per_m + c if now.day <= 7 else per_m + min(c, max(0, _made_first_week(mk) - per_w))

def month_count(mk, now=None):
    """T4 (job 26): THE count of Shorts of month mk - SHORTS_PER_MONTH, the push's count while it runs (push.terms) and the first week's carry. The
    cadence (short_terms), what the month left over (short_left_over) and the release rule's door for a kept Short read it. A past month: its last day."""
    from whatifs import push as PU
    now = now or now_utc()
    if _mk(now) != mk: y, m = int(mk[:4]), int(mk[5:7]); now = dt.datetime(y, m, calendar.monthrange(y, m)[1], 12, tzinfo=dt.timezone.utc)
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

def long_lost(mk, eps=None, now=None):
    """Slots of month mk whose long video failed (never uploaded), was held, or was held and dropped, whose time has passed, and for which no video
    went up: a place each. A held video is never made again - it keeps its own row and his tap; the make-up is a new video for a new slot."""
    now = now or now_utc(); eps = store().rows("Episodes") if eps is None else eps
    return sum(1 for s, es in _by_slot(eps, mk).items() if _lost(s, es, now))

def _held_lost(mk, eps, now):
    """Of the lost slots, those that governor.long_videos_this_month still counts (held at the gate: not failed, not dropped)."""
    return sum(1 for s, es in _by_slot(eps, mk).items() if _lost(s, es, now) and any(str(x.get("status") or "").upper() == "HOLD_QC" for x in es))

def _made_up_first_week(mk, eps):
    """Long videos of month mk on a make-up day of its first week (not a publishing day) that went on."""
    pd = _publish_days(); n = 0
    for s, es in _by_slot(eps, mk).items():
        t = parse_iso(s)
        if t and t.astimezone(ET).day <= 7 and t.astimezone(ET).weekday() not in pd and any(str(x.get("status") or "").upper() not in MADE_LONG_BAD + ("HOLD_QC",) for x in es): n += 1
    return n

def long_room(now=None, eps=None):
    """How many long videos above the month's maximum this month may hold: its held places (governor counts them; their make-up is another video)
    and its carry (in the first week; after it only what was really made then). 0 with MAKEUP_ON FALSE (old bytes)."""
    if not on(): return 0
    now = now or now_utc(); eps = store().rows("Episodes") if eps is None else eps; mk = _mk(now); _c, l = carried(mk)
    return _held_lost(mk, eps, now) + (l if now.astimezone(ET).day <= 7 else min(l, _made_up_first_week(mk, eps)))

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
    try: _tell_refused(mk, eps, now)
    except Exception as e: log(f"make-up: the refused film's line was not sent: {scrub(e)[:100]}", "WARN")
    first = now.astimezone(ET).day <= 7; mu1 = min(l, _made_up_first_week(mk, eps))
    have = G.long_videos_this_month(now) - _held_lost(mk, eps, now) - mu1
    taken = {str(e.get("slot_et") or "") for e in eps}; pd = _publish_days(); month = now.astimezone(ET).month
    regular = 0; day = now.astimezone(ET).date()
    while day.month == month:
        t = _slot_time(day)
        if day.weekday() in pd and t > now and _key(t) not in taken: regular += 1
        day += dt.timedelta(days=1)
    own = min(long_lost(mk, eps, now), max(0, min(G.max_long_videos(), G.slots(now)) - have - regular))
    owed = own + (max(0, l - mu1) if first else 0)
    if owed <= 0: return []
    try: fit = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int), extra_inr=G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float), now=now)
    except Exception as e: log(f"make-up: the month's money could not be read ({scrub(e)[:100]}) - no make-up slot", "WARN"); return []
    if not fit["fits"]: log(f"make-up: a long video is owed, but the month's money does not hold it (Rs {fit['free_inr']:.0f} free)", "WARN"); return []
    day = (now + dt.timedelta(hours=LEAD_H)).astimezone(ET).date()
    while day.month == month and (own or day.day <= 7):
        t = _slot_time(day)
        if day.weekday() not in pd and t >= now + dt.timedelta(hours=LEAD_H) and _key(t) not in taken: return [t]
        day += dt.timedelta(days=1)
    return []

def long_left_over(mk, eps=None, now=None):
    """What month mk lost and did not make up: its lost places, no more than its count was short of its maximum."""
    from whatifs import governor as G
    eps = store().rows("Episodes") if eps is None else eps
    went = sum(1 for es in _by_slot(eps, mk).values() if any(str(x.get("status") or "").upper() not in MADE_LONG_BAD + ("HOLD_QC",) for x in es))
    return min(long_lost(mk, eps, now or now_utc()), max(0, G.max_long_videos() - went))

# ------------------------------------------------------------------ the month's turn
def turn(now=None):
    """At the first look of a month: what the month before lost and did not make up is carried into this month's first week - only as much as
    this month's free money holds (governor.month_fit, the long video first) - and he gets ONE line with the count. Once a month (MAKEUP_CARRY).
    Returns (Shorts, long videos) carried; None when off."""
    if not on(): return None
    now = now or now_utc(); mk = _mk(now)
    if str(S("MAKEUP_CARRY") or "").startswith(mk + ":"): return carried(mk)
    from whatifs import governor as G
    pm = _prev(mk); sh, lg = short_left_over(pm), long_left_over(pm, now=now); took = (0, 0)
    for s_, l_ in ((sh, lg), (0, lg), (sh, 0)):
        if not (s_ or l_): continue
        try: fit = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int) + s_, extra_inr=l_ * G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float), now=now)
        except Exception as e: log(f"make-up: the month's money could not be read ({scrub(e)[:100]}) - nothing carried", "WARN"); break
        if fit["fits"]: took = (s_, l_); break
    set_setting("MAKEUP_CARRY", f"{mk}:{took[0]}:{took[1]}")
    if sh or lg: log(f"make-up: {pm} left {sh} Short(s) and {lg} long video(s) not made up; carried into {mk}'s first week: {took[0]} and {took[1]}")
    if any(took):
        try:
            from whatifs import notify as NT
            what = " and ".join(x for x in (f"{took[0]} Short{'s' if took[0] != 1 else ''}" if took[0] else "", f"{took[1]} long video{'s' if took[1] != 1 else ''}" if took[1] else "") if x)
            many = sum(took) > 1
            NT.send("carry", f"Last month lost {what} to a failed or held making. This month's money holds {'them' if many else 'it'}, so {'they are' if many else 'it is'} "
                    "made in this month's first week, beside this month's own. Nothing to do.", tier="week", dedupe_key=f"carry|{mk}")
        except Exception as e: log(f"make-up: the carry line was not sent: {scrub(e)[:100]}", "WARN")
    return took
