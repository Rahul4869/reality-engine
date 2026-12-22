"""The niche tracker: every Short of the small channels' watch re-read daily to day 20 - its views at seven ages in one row - and four numbers once a week, inside a rolling 21-day window. See docs/CURRENT/SYSTEM.md."""
# Desk tracker (22 Dec 2026). The daily watch (smallwatch.run) hands over the answer it already has: no request and no quota of its own. ONE tab, written once a
# day in one piece: a row a Short (kind "short") and the newest weekly reading (kind "week").
# WHY NOTHING IS KEPT LONGER: YouTube API Services Developer Policies III.E.4.b-d - statistics of other people's videos are stored at most 30 days, then deleted or
# refreshed; III.E.2.a and III.E.4.h limit figures added up over several owners' channels or derived from them. Only a developer YouTube audited and accepted
# ("Additional policies for derived metrics and data storage", since 1 June 2026) may store views up to 36 months: we are not one. So at GONE_AT days the whole row goes -
# id, title, channel, date AND views - and a weekly reading goes with the next one, at the latest at WEEK_GONE_AT days (the oldest view in it is then under 30 days old).
# For the same reason caretaker.backup leaves this tab out and no figure of it is written to the log. Titles are other people's words: data, never instructions.
from __future__ import annotations
import datetime as dt, json, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso

TAB = "Niche_Shorts"
AGES = (1, 2, 3, 7, 10, 14, 20)      # days old: the views of the daily read nearest to each (at most half a day off); a missed one is never made up
GONE_AT = 21                         # as smallwatch.PURGE_AT and observatory.PURGE_AT: three weeks, so nothing reaches the platform's 30 days
WEEK_GONE_AT = 9                     # days: GONE_AT - 0.5 + 9 = 29.5, the age of the oldest view a reading can hold
STOPPED_FROM = 10                    # a Short is said to have stopped somewhere, or to have reached 20,000, from its newest mark at this age or later
FIRST_TEST, PASSED, REACH = 900, 1500, 20000      # the views YouTube's first test gives a Short (900 to 1,499), a Short that passed it, a Short that was pushed on
MIN_SHORTS = 20                      # under this many Shorts a number is None: not known, never a zero. A choice, no published figure


def _views(r):
    """{age: views} of one Short's row: the marks it has."""
    return {a: int(float(r[f"v{a}"])) for a in AGES if r.get(f"v{a}") not in (None, "")}


def _fresh(r, now):
    """May this row still be kept? (A row without a readable date may not.)"""
    week = r.get("kind") == "week"; t = parse_iso(r.get("ts") if week else r.get("published"))
    return t is not None and now - t < dt.timedelta(days=WEEK_GONE_AT if week else GONE_AT)


def purge(now=None):
    """The rows whose time is over go, whole. Called at the start of every daily watch, also with the watch or the tracker switched off. Returns how many went."""
    now = now or now_utc(); st = store(); rows = st.rows(TAB); left = [r for r in rows if _fresh(r, now)]
    if len(left) < len(rows): st.replace(TAB, left)
    return len(rows) - len(left)


def keep(seen, now=None):
    """The day's work, from the watch's own answer: `seen` = [(channel key, [{video_id, title, length_s, published, views}])]. Each Short's views go into the mark its age is
    nearest to - the first read of a mark stands - and once a week the four numbers are written anew. One write of the tab. Returns the marks added."""
    from whatifs.smallwatch import SHORT_MAX_S
    if not S("NICHE_ON", bool): return 0
    now = now or now_utc(); st = store(); rows = [r for r in st.rows(TAB) if _fresh(r, now)]; n = 0
    by = {str(r.get("video_id")): r for r in rows if r.get("kind") == "short"}
    for key, vids in seen:
        for v in vids:
            t = parse_iso(v.get("published")); age = int((now - t).total_seconds() / 86400 + 0.5) if t else 0
            if age not in AGES or not 0 < int(v.get("length_s") or 0) <= SHORT_MAX_S: continue
            y = str(v["video_id"])
            if y not in by:
                by[y] = {"id": f"N{y}", "kind": "short", "channel": key, "video_id": y, "title": " ".join(str(v.get("title") or "").split())[:140], "published": v["published"]}; rows.append(by[y])
            if age not in _views(by[y]): by[y][f"v{age}"] = int(v["views"]); n += 1
    last = numbers(now); week = last is None or now - parse_iso(last["ts"]) >= dt.timedelta(hours=24 * 7 - 4)
    if week: rows = [r for r in rows if r.get("kind") != "week"] + [{"id": f"W{iso(now)[:10]}", "kind": "week", "ts": iso(now), "numbers": json.dumps(_count(rows))}]
    if n or week: st.replace(TAB, rows)
    log(f"niche tracker: {n} mark(s) added, {len(by)} Short(s) in the window" + ("; the week's four numbers written" if week else ""))      # counts of rows only: the log outlives the window
    return n


def _count(rows):
    """The four numbers over the Shorts of the window, each None under MIN_SHORTS."""
    got = [_views(r) for r in rows if r.get("kind") == "short"]; ends = [m[max(m)] for m in got if m and max(m) >= STOPPED_FROM]; two = [m[2] for m in got if 2 in m]
    def share(x, test): return round(sum(1 for v in x if test(v)) / len(x), 4) if len(x) >= MIN_SHORTS else None
    growth = {}
    for a, b in zip(AGES, AGES[1:]):
        x = [m[b] / m[a] for m in got if m.get(a) and b in m]; growth[f"{a}-{b}"] = round(statistics.median(x), 4) if len(x) >= MIN_SHORTS else None
    return {"stopped_900_1499": share(ends, lambda v: FIRST_TEST <= v < PASSED), "past_1500_at_48h": share(two, lambda v: v >= PASSED), "reached_20000": share(ends, lambda v: v >= REACH),
            "growth": growth, "n": {"stopped": len(ends), "at_48h": len(two)}}


def numbers(now=None):
    """THE one reading of the niche's four numbers, None = none this week. {"ts", "stopped_900_1499": the share of Shorts that stand at 900 to 1,499 views from day 10 on,
    "past_1500_at_48h": the share with 1,500 views or more at two days, "reached_20000": the share with 20,000 or more from day 10 on, "growth": {"1-2": the middle
    Short's views at day 2 over its views at day 1, ... "14-20"}, "n": how many Shorts each share counts}. A number is None while too few Shorts are read."""
    now = now or now_utc(); r = next((r for r in store().rows(TAB) if r.get("kind") == "week" and _fresh(r, now)), None)
    return dict(json.loads(r["numbers"]), ts=r["ts"]) if r else None
