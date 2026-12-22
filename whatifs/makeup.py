"""The buffer (ROLES B3, his item 636): a Short or a long video that failed or was held does not lose the month its place - it is made up in the same month at the next free slot while the month's money holds it; of what the month's end leaves the next month takes over only what its own money pays beside its own count, the rest is written off, and he gets ONE line with the count (MENDS 22 Dec 2: his month's number while the push runs is never lifted by it). See docs/CURRENT/SYSTEM.md."""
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
    try: k = _takes(1, now, mk)
    except Exception as e: k = 0; log(f"make-up: the month's money could not be read ({scrub(e)[:100]})", "WARN")
    if not k: log(f"make-up: Short {r.get('id')} of {made_mk} was given up in {mk}; its place is written off ({mk} keeps its own number, or its money pays no more)", episode=r.get("id")); return False      # MENDS 22 Dec 2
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
    if not on(): return per_w, per_m, None
    turn(now); mk = _mk(now)
    per_m = _carry_m(mk, now, per_w, per_m)                   # T4 (job 26): the month's count with its carry - the same helper as month_count
    need = max(0, per_m - made_month); left = days_left(now)
    room = own_pace(now, per_w, apart, made) if made is not None and apart else int(per_w * left / 7)
    if need <= room: return per_w, per_m, None
    return max(per_w, 7 * OWED_DAY_MAX), per_m, owed_gap(now, need)

OWED_DAY_MAX = 3                 # G24 (the desk, 18 Dec): at most 3 Shorts an India day while the month owes
OWED_GAP_MIN_H = 4               # G24b (the desk, 18 Dec): each at least 4 hours after the last (it was 7; no evidence was found for a longer gap)
OWED_KIND = "owed_money"         # D-P1: the ONE card with ONE figure when the month's money cannot hold the Shorts owed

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

def owed_figure(n):
    """D-P1: the ONE figure - n Shorts at what one Short costs as the month's plan counts it (governor.short_inr), in whole rupees."""
    from whatifs import governor as G
    return int(round(max(0, n) * G.short_inr()))

def long_figure(n):
    """P2 (job 26): n long videos at what the month's money check counts for one (governor.full_episode_inr x BUDGET_SAFETY_MARGIN), in whole rupees."""
    from whatifs import governor as G
    return int(round(max(0, n) * G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)))

def owed_card(n, now=None, longs=0):
    """D-P1: ONE card a month, ONE figure, ONE button: the Shorts (P2: or long videos) owed that the month's money cannot hold wait for his word (nothing
    is dropped). Returns the card's id, or '' (nothing owed, or the line could not be sent)."""
    now = now or now_utc(); mk = _mk(now); n, longs = max(0, n), max(0, longs)
    if n <= 0 and longs <= 0: return ""
    fig = owed_figure(n) + long_figure(longs)
    if not longs: text = f"{n} Short{'s' if n != 1 else ''} owed this month cost Rs {fig:,} more than this month's money holds; they are made when you say so."
    else:
        what = " and ".join(x for x in (f"{n} Short{'s' if n != 1 else ''}" if n else "", f"{longs} long video{'s' if longs != 1 else ''}") if x)
        one = n + longs == 1
        text = f"{what} owed this month {'costs' if one else 'cost'} Rs {fig:,} more than this month's money holds; {'it is' if one else 'they are'} made when you say so."
    try:
        from whatifs import notify as NT
        return NT.send("owed_money", text, [(f"Add Rs {fig:,}", f"OWEDMONEY {mk} {fig}")], tier="now", default="they wait: nothing is dropped", expires_h=24 * _ist_days_left(now), dedupe_key=f"{OWED_KIND}|{mk}")      # P1 follow-up (job 26): the kind is written as a word, so the register can see it (tests/test_v12_owner.py); its clock is the month it is for (_answer takes the tap only in its month)
    except Exception as e:
        log(f"make-up: the owed money card was not sent: {scrub(e)[:100]}", "WARN"); return ""

def tapped(mk):
    """D-P1: the month's cap he set by his tap on the owed money card (cell OWED_MONEY_TAPS 'YYYY-MM=rupees,...'), or None."""
    for part in str(S("OWED_MONEY_TAPS") or "").split(","):
        k, _, v = part.strip().partition("=")
        if k.strip() == mk:
            try: return float(v)
            except ValueError: return None
    return None

def _answer(row, choice):
    """His tap on the owed money card: only the exact choice, only from his dashboard, only in its month; it writes that month's MONTH_CAP_OVERRIDES =
    the month's cap + the figure (and OWED_MONEY_TAPS, which the all-in limit yields to). Twice: nothing more."""
    from whatifs import notify as NT, governor as G
    st = store(); aid = row.get("id")
    cur = next((r for r in st.rows("Owner_Actions") if r.get("id") == aid), row)
    def reopen(why):
        try: st.update("Owner_Actions", "id", aid, {"status": "OPEN", "answered_at": "", "answer": "", "channel": ""})
        except Exception as e: log(f"the owed money card {aid} was not opened again: {scrub(e)[:120]}", "WARN")
        return NT.UNDONE + why
    mk = str(cur.get("dedupe_key") or "").partition("|")[2]
    want = next((b[1] for b in _buttons(cur)), "")
    if tapped(mk) is not None: return "this month's money was already raised for the Shorts owed"
    if not want or str(choice).strip() != want: return reopen("that is not the offered tap")
    if str(cur.get("channel") or "") != "dash": return reopen("this tap works only from your dashboard")
    if _mk(now_utc()) != mk: return reopen("this card's month is over")
    fig = float(want.split()[-1]); new = G.cap_inr() + fig
    ov = [p for p in str(S("MONTH_CAP_OVERRIDES") or "").split(",") if p.strip() and p.strip().partition("=")[0].strip() != mk]
    taps = [p for p in str(S("OWED_MONEY_TAPS") or "").split(",") if p.strip()]
    old = (S("MONTH_CAP_OVERRIDES"), S("OWED_MONEY_TAPS"))
    try:
        set_setting("OWED_MONEY_TAPS", ",".join(taps + [f"{mk}={new:.0f}"]))
        set_setting("MONTH_CAP_OVERRIDES", ",".join(ov + [f"{mk}={new:.0f}"]))
    except Exception as e:
        log(f"his owed money tap was not written ({scrub(e)[:120]}) - the old cells go back", "WARN")
        for k, v in zip(("MONTH_CAP_OVERRIDES", "OWED_MONEY_TAPS"), old):
            try: set_setting(k, str(v or ""))
            except Exception as x: log(f"DESK: the cell {k} was not put back after a failed owed money tap ({scrub(x)[:100]})", "WARN")
        return reopen("nothing changed - tap again")
    log(f"his owed money tap: {mk} cap Rs {new:.0f}")
    return f"Done: this month's money is Rs {new:,.0f}, and what is owed is made."

def _buttons(r):
    import json
    try: return [b for b in json.loads(r.get("buttons") or "[]") if len(b) == 2]
    except Exception: return []

def register():
    from whatifs import notify as NT
    NT.register(OWED_KIND, on_answer=_answer)

def short_left_over(mk):
    """P1 (job 26): what month mk owed and did not make - its count (month_count, with its own carry) less what was made, whatever the reason. A month
    in which the cadence never ran (not one Short of it, made or not) owes nothing: there was no channel to owe to (before the Shorts began)."""
    if not _cadence_rows(mk) and not carried(mk)[0]: return 0
    return max(0, month_count(mk) - short_made(mk))

def _carry_m(mk, now, per_w, per_m):
    """T4 (job 26): the month's count with the Shorts carried into it, the whole month, until they are made. MENDS 22 Dec 2: while his push runs the
    month's number is his (December 18, January 23 or 27) - an old debt never lifts it, whatever the cell holds."""
    from whatifs import push as PU
    c, _l = carried(mk)
    return per_m if PU.on(now) else per_m + c

def _takes(n, now, mk, longs=0):
    """MENDS 22 Dec 2: how many of n Shorts an earlier month did not make month mk takes over - the most its own money pays beside its own count (and
    `longs` long videos taken over) at the month's own prices (governor.month_fit); none while his push runs (his number stands). Raises when the money
    cannot be read."""
    from whatifs import governor as G, push as PU
    if n <= 0 or PU.on(now): return 0
    own = month_count(mk, now); extra = longs * G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    return next((k for k in range(n, 0, -1) if G.month_fit(G.max_long_videos(), own + k, extra_inr=extra, now=now)["fits"]), 0)

def month_count(mk, now=None):
    """T4 (job 26): THE count of Shorts of month mk - SHORTS_PER_MONTH, the push's count while it runs (push.terms) and its carry (P1: until made). The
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
    if mk <= str(S("LONG_SHUT_MONTH") or "").strip(): return 0      # MENDS 22 Dec 1: in a month in which no long video could start (governor.long_shut_note wrote it) no day was missed - its door opening later owes nothing back
    y, m = int(mk[:4]), int(mk[5:7]); day = dt.date(y, m, 1); start = _owed_from(mk)
    if start and start > day: day = start
    held = {t.astimezone(ET).date() for t in (parse_iso(s) for s in _by_slot(eps, mk)) if t}
    late = dt.timedelta(minutes=max(0, S("PUBLISH_JITTER_MIN", int)) + MISSED_AFTER_MIN); pd = _publish_days(); n = 0
    while day.month == m and _slot_time(day) + late <= now:
        if day.weekday() in pd and day not in held: n += 1
        day += dt.timedelta(days=1)
    return n

def _target(mk, eps, cap):
    """P2 (job 26): how many long videos month mk is to have - cap, or, when LONG_OWED_FROM names a day for it, its publishing days from that day on and
    the days before it that hold a row (a lost row is owed whatever its day), no more than cap: the days before his start with no row are not owed."""
    start = _owed_from(mk)
    if not start: return cap
    y, m = int(mk[:4]), int(mk[5:7]); day, pd, n = max(dt.date(y, m, 1), start), _publish_days(), 0
    while day.month == m:
        n += day.weekday() in pd; day += dt.timedelta(days=1)
    before = len({t.astimezone(ET).date() for t in (parse_iso(s) for s in _by_slot(eps, mk)) if t and t.astimezone(ET).date() < start})
    return min(cap, n + before)

def long_lost(mk, eps=None, now=None):
    """Slots of month mk whose long video failed (never uploaded), was held, or was held and dropped, whose time has passed, and for which no video
    went up: a place each. A held video is never made again - it keeps its own row and his tap; the make-up is a new video for a new slot."""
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
    now = now or now_utc(); turn(now)
    if G._long_shut(): return []      # MENDS 22 Dec 1: no long video can start - no slot, no card for its money, no line that one more is made
    eps = store().rows("Episodes") if eps is None else eps; mk = _mk(now); _c, l = carried(mk)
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
        log(f"make-up: {owed} long video(s) owed, but the month's money does not hold them (Rs {fit['free_inr']:.0f} free) - they wait for his word on one figure", "WARN")
        owed_card(0, now, longs=owed); return []      # P2 (job 26): the same ONE figure card as the Shorts; nothing is dropped
    day = (now + dt.timedelta(hours=LEAD_H)).astimezone(ET).date()
    while day.month == month:
        t = _slot_time(day)
        if day.weekday() not in pd and t >= now + dt.timedelta(hours=LEAD_H) and _key(t) not in taken: return [t]
        day += dt.timedelta(days=1)
    return []

def long_left_over(mk, eps=None, now=None):
    """What month mk lost and did not make up: its lost places (P2: and its days missed) and its carry not made, no more than its count (with that carry) was short of its maximum."""
    from whatifs import governor as G
    if G._long_shut(): return 0      # MENDS 22 Dec 1 (WALK B2): while no long video can start none is owed and none is carried - the line "they are made this month" would be false
    eps = store().rows("Episodes") if eps is None else eps; l = carried(mk)[1]
    went = sum(1 for es in _by_slot(eps, mk).values() if any(str(x.get("status") or "").upper() not in MADE_LONG_BAD + ("HOLD_QC",) for x in es))
    return min(long_lost(mk, eps, now or now_utc()) + l, max(0, _target(mk, eps, G.max_long_videos()) + l - went))      # P2 (job 26): a carry not made is carried again

# ------------------------------------------------------------------ the month's turn
def turn(now=None):
    """At the first look of a month: of the Shorts the month before owed and did not make this month takes over what its own money pays beside its own
    count (_takes; none while his push runs) - the rest is written off, once: no debt travels on from month to month and no card asks money for it
    (MENDS 22 Dec 2; it was carried until made). A long video is carried as before: only as much as the money holds. He gets ONE line. Once a month
    (MAKEUP_CARRY); when the money cannot be read nothing is written and the next look asks again. Returns (Shorts, long videos) carried; None when off."""
    if not on(): return None
    now = now or now_utc(); mk = _mk(now)
    if str(S("MAKEUP_CARRY") or "").startswith(mk + ":"): return carried(mk)
    from whatifs import governor as G, push as PU
    pm = _prev(mk); sh, lg = short_left_over(pm), long_left_over(pm, now=now)
    try:
        took_l = lg if lg and G.month_fit(G.max_long_videos(), month_count(mk, now), extra_inr=lg * G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float), now=now)["fits"] else 0
        took = (_takes(sh, now, mk, took_l), took_l)
    except Exception as e: log(f"make-up: the month's money could not be read ({scrub(e)[:100]}) - nothing is carried or written off yet; the next look asks again", "WARN"); return 0, 0
    set_setting("MAKEUP_CARRY", f"{mk}:{took[0]}:{took[1]}")
    if sh or lg: log(f"make-up: {pm} left {sh} Short(s) ({short_lost(pm)} of its places lost to a held or failed making) and {lg} long video(s) not made; carried into {mk}: {took[0]} and {took[1]}")
    if not sh and not took_l: return took
    n_of = lambda s_, l_: " and ".join(x for x in (f"{s_} Short{'s' if s_ != 1 else ''}" if s_ else "", f"{l_} long video{'s' if l_ != 1 else ''}" if l_ else "") if x)
    off = sh - took[0]; was, here = calendar.month_name[int(pm[5:7])], calendar.month_name[now.month]
    if not off:
        many = sum(took) > 1
        text = (f"Last month made {n_of(sh, took_l)} fewer than its count. This month's money holds {'them' if many else 'it'}, so {'they are' if many else 'it is'} "
                "made this month, beside this month's own. Nothing to do.")
    else:
        they = "they are" if sh != 1 else "it is"
        if took[0]: rest = f"{here}'s money pays {took[0]} of them beside its own; the other {off} {'are' if off != 1 else 'is'} written off: nothing more is owed."
        elif PU.on(now): rest = f"{here} keeps its own number, so {they} written off: nothing is owed."
        else: rest = f"{here}'s money pays {'none of them' if sh != 1 else 'no more'} beside its own, so {they} written off: nothing is owed."
        text = f"{was} made {n_of(sh, 0)} fewer than its count. {rest}" + (f" {n_of(0, took_l)} not made then {'is' if took_l == 1 else 'are'} made this month." if took_l else "") + " Nothing to do."
    try:
        from whatifs import notify as NT
        NT.send("carry", text, tier="week", dedupe_key=f"carry|{mk}")
    except Exception as e: log(f"make-up: the carry line was not sent: {scrub(e)[:100]}", "WARN")
    return took
