"""Every public video measured for its whole life: its public views at widening ages to day 90, its numbers and its traffic sources day by day, and one plain verdict - reading only, so it runs while the pipeline is paused too. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, statistics
from whatifs import core
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

TAB = "Lifetime"                                  # ONE row a video, never a row a reading: it grows by the videos made, not by the ticks. Its own tab: a later row on
                                                  # Snapshots would feed learning.early, a later cell on Monitor48 the winner's clock (breakout.monitor) - neither is touched here
MARKS = (1, 2, 3, 7, 14, 30, 60, 90)              # days old: YouTube's public count is kept at each (days 1 and 2 too: breakout.monitor does not run in a pause)
LAST = MARKS[-1]
DAILY_TO = 14                                     # to this age a video's daily numbers are read once a day, then once a week, once more after day LAST, then never. Every read
                                                  # brings the whole series since it went public, so a read that was missed or refused loses nothing
READS_TICK = 6                                    # videos read in one tick (two Analytics requests and two Sheet requests each, two Analytics requests more at an AUDIENCE_AT mark), so no tick grows long; the rest at the next ticks
AUDIENCE_AT = (4, 10)                             # days old: a Short's countries and its retention curve are asked for once at each, over its life so far (YouTube is 48 to 72 hours late: day 4 shows about its first two days, day 10 its first week)
FOLD_FROM = 28                                    # a closed row keeps its first 28 days one by one; the later days are added up by week
LONG_KINDS = ("casefiles", "compilation")         # tab Specials: these two are long videos, every other kind a Short

def _js(v):
    try: return json.loads(v or "{}")
    except (TypeError, ValueError): return {}

def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def _public():
    """(video_key, yt_id, published, kind) of every video that is really public: the long videos by the dashboard's own rule, the Shorts by the learning's own list."""
    from whatifs import brain as BR, dash as DS
    sp = {str(r.get("id")): r for r in store().rows("Specials")}; out = []
    for e in store().rows("Episodes"):
        if e.get("yt_id") and str(e.get("status") or "").upper() in DS.PUBLIC_LONG: out.append((e.get("episode_id"), e["yt_id"], e.get("slot_et"), "long"))
    for key, y, pub, _t, _p in BR._short_ids():
        s = sp.get(str(key)) or {}
        if s and not str(s.get("status") or "").upper().startswith("POSTED"): continue      # held or private: nobody could see it, so it was never refused a push
        out.append((key, y, pub, "long" if s.get("kind") in LONG_KINDS else "short"))
    return out

def _sources(yt_id, t, now):
    """ONE call: where the video's views came from on each processed day, {YouTube's own source name: [[day, views, engaged views]]}; None = no answer.
    The names in words: learning.SOURCES (SHORTS = the Shorts feed, YT_SEARCH = search, SUBSCRIBER = home and subscriptions, RELATED_VIDEO = suggested,
    EXT_URL = outside YouTube). YouTube leaves out a source under a view count it does not publish: the sources can add up to less than the day.
    NOT HERE because YouTube's API does not give it (Analytics v2 metrics page and revision history, read 22 Dec 2026): how often a Short was SHOWN IN THE
    FEED, and Studio's "viewed against swiped away". engagedViews / views is another number (who played on past the first frame) and never stands for it."""
    from whatifs import brain as BR
    day0 = (t - dt.timedelta(hours=BR.PACIFIC_H)).date()
    if core.FAKE:
        d = [[x["i"], int(x["views"]), int(x["engaged"])] for x in BR._short_days(yt_id, t, now) or []]
        return {"SHORTS": [[i, v * 4 // 5, e * 4 // 5] for i, v, e in d], "YT_SEARCH": [[i, v // 5, e // 5] for i, v, e in d]}
    import requests
    from whatifs.publish import gheaders
    p = {"ids": "channel==MINE", "startDate": day0.isoformat(), "endDate": now.strftime("%Y-%m-%d"), "filters": f"video=={yt_id}", "dimensions": "day,insightTrafficSourceType",
         "sort": "day", "metrics": "views,engagedViews"}
    a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
    if a.get("error"): return None
    out = {}
    for day, src, views, engaged in a.get("rows") or []: out.setdefault(str(src), []).append([(dt.date.fromisoformat(str(day)[:10]) - day0).days, int(views), int(engaged)])
    return out

def _report(yt_id, t, now, dimension, metrics):
    """ONE call: [[a value of `dimension`, its numbers ...]] over the video's whole life so far; [] = YouTube shows nothing (it leaves out what is under a view
    count it does not publish, so a small Short can have no country and no curve, and its countries can add up to less than its views). Raises when it is refused."""
    from whatifs import brain as BR
    if core.FAKE: return [["US", 60, 40, 80.0], ["IN", 20, 9, 45.0]] if dimension == "country" else [[i / 100, 1.2 - i / 200] for i in range(1, 101)]
    import requests
    from whatifs.publish import gheaders
    p = {"ids": "channel==MINE", "startDate": (t - dt.timedelta(hours=BR.PACIFIC_H)).strftime("%Y-%m-%d"), "endDate": now.strftime("%Y-%m-%d"), "filters": f"video=={yt_id}", "dimensions": dimension, "metrics": metrics}
    a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
    if a.get("error"): raise RuntimeError(str((a["error"] or {}).get("message") or a["error"])[:120])
    return a.get("rows") or []

def _audience(row, age, t, now):
    """The changes to a Short's two cells at the newest AUDIENCE_AT mark it reached since its last read: {"country": ..., "curve": ...}, each {mark: [age in days, rows]}.
    One request each, never a second for the same mark: the read that asks moves read_at past it, whatever YouTube answered. No answer = no change."""
    m = max((m for m in AUDIENCE_AT if age >= m), default=0); last = parse_iso(row.get("read_at")); out = {}
    if row.get("kind") != "short" or not m or (last is not None and last >= t + dt.timedelta(days=m)): return out
    for cell, dimension, metrics in (("country", "country", "views,engagedViews,averageViewPercentage"), ("curve", "elapsedVideoTimeRatio", "audienceWatchRatio")):
        try:
            got = _report(row["yt_id"], t, now, dimension, metrics)
            rows = [[str(c), int(_n(v)), int(_n(e)), round(_n(w), 1)] for c, v, e, w in got] if cell == "country" else [[round(_n(x), 2), round(_n(y), 3)] for x, y in got]
            if rows: out[cell] = json.dumps({**_js(row.get(cell)), str(m): [round(age, 2), rows]})
        except Exception as e: log(f"lifetime: the {cell} of {row['yt_id']} was not read: {scrub(e)[:120]}", "WARN")
    return out

def push_line(kind, rows, yt_id):
    """The views in one day that count as a push from YouTube: LIFE_PUSH_VIEWS, or LIFE_PUSH_SHARE of the usual best day of the channel's other videos of
    this kind when that is more and at least LIFE_MIN_VIDEOS of them have their first LIFE_JUDGE_DAYS days read."""
    peers = [_n(r.get("best")) for r in rows if r.get("kind") == kind and r.get("yt_id") != yt_id and _n(r.get("covered")) >= S("LIFE_JUDGE_DAYS", int)]
    if len(peers) < S("LIFE_MIN_VIDEOS", int): return S("LIFE_PUSH_VIEWS", float)
    return max(S("LIFE_PUSH_VIEWS", float), S("LIFE_PUSH_SHARE", float) * statistics.median(peers))

def verdict(days, covered, line, public=None):
    """(state, plain words) of one video. `days` = [[day, views, ...]] as YouTube counted them (day 0 = the day it went public; a day left out had none),
    `covered` = how many days are processed, `public` = its newest public count. Views from the first frame, not engaged views: a push is being SHOWN."""
    need = S("LIFE_JUDGE_DAYS", int); best = max([d[1] for d in days] or [0])
    if best >= line:
        first = min(d[0] for d in days if d[1] >= line) + 1; quiet = max(d[0] for d in days if d[1] >= S("LIFE_STOP_SHARE", float) * best) + 2      # the first of the days after its last lively one
        if covered - quiet + 1 >= S("LIFE_STOP_DAYS", int): return "stopped", f"Pushed on day {first}, then stopped on day {quiet} (best day {best:,} views)"
        return "growing", f"Still growing: pushed on day {first} (best day {best:,} views)"
    if covered < need: return "early", f"Too early to say: {covered} of its first {need} days are read"
    if not days and (public is None or public >= line): return "early", "Too early to say: YouTube gives no daily numbers for it yet"
    return "none", f"Never got a first push in its first {covered} days " + (f"(best day {best:,} views)" if days else f"({public:,} views in all)")

def _fold(rows):
    """[[day, number, ...]] with the days from FOLD_FROM on added up by week (each week under its first day)."""
    out = {}
    for i, *v in rows:
        k = i if i < FOLD_FROM else i - (i - FOLD_FROM) % 7
        out[k] = [round(a + b, 1) for a, b in zip(out[k], v)] if k in out else v
    return [[k, *v] for k, v in sorted(out.items())]

def _read(row, marks, t, now, rows):
    """The changes to one video's row after its two Analytics requests: the whole series again, and the verdict on it. A refused request changes no number."""
    from whatifs import brain as BR
    y = row["yt_id"]; age = (now - t).days; out = {"read_at": iso(now)}; days = src = None
    try: days = BR._short_days(y, t, now); src = None if days is None else _sources(y, t, now)
    except Exception as e: log(f"lifetime: {y} was not read: {scrub(e)[:120]}", "WARN")
    if days is None: return dict(out, closed=iso(now)) if age > LAST + 30 else out      # a video YouTube no longer answers for is let go a month after its last mark
    end = age >= LAST + BR.LATENCY_DAYS; shape = _fold if end else list
    table = [[int(d["i"]), int(_n(d["views"])), int(_n(d["engaged"])), round(_n(d["views"]) * _n(d["avp"]) / 100, 1), int(_n(d["shares"])), int(_n(d["subs"]))] for d in days if 0 <= int(d["i"]) < LAST]
    covered = max(0, min(LAST, max([d[0] + 1 for d in table] + [age - BR.LATENCY_DAYS]))); table = [d for d in table if any(d[1:])]
    seen = marks[max(marks, key=int)][1] if marks else None
    state, words = verdict(table, covered, push_line(row.get("kind"), rows, y), seen)
    out.update(days=json.dumps(shape(table)), covered=covered, best=max([d[1] for d in table] or [0]), state=state, verdict=words, closed=iso(now) if end else "")
    if src is not None: out["sources"] = json.dumps({k: shape([d for d in v if 0 <= d[0] < LAST]) for k, v in src.items()})
    return out

def _owed(row, age, now):
    """Is this video's daily series due? From two days old (YouTube is 48 to 72 hours late), daily to DAILY_TO, then weekly, and daily again once its last read is due."""
    last = parse_iso(row.get("read_at"))
    return age >= 2 and (last is None or now - last >= dt.timedelta(hours=20 if age < DAILY_TO or age >= LAST + 3 else 24 * 7 - 4))

def tick(now=None):
    """Called by every tick, paused or not (manage.tick). It reads YouTube (videos.list: one unit when a mark is due; Analytics: two requests a video that is
    due, two more for a Short at an AUDIENCE_AT mark, READS_TICK videos at most) and writes tab Lifetime - nothing else: no card, no message, no start, no decision, no money. Returns the rows it wrote."""
    if not S("LIFE_ON", bool): return 0
    now = now or now_utc(); st = store(); rows = st.rows(TAB)      # a Sheet that has no such tab yet: this raises and the tick goes on; the daily learning job's first act (ensure_tabs) makes it
    by = {str(r.get("yt_id")): r for r in rows}; vids = {}
    for key, y, pub, kind in _public():
        t = parse_iso(pub)
        if t and t <= now and not (by.get(str(y)) or {}).get("closed"): vids[str(y)] = (key, kind, t)
    new = [{"yt_id": y, "video_key": key, "kind": kind, "published": iso(t), "state": "early", "verdict": "Too early to say"} for y, (key, kind, t) in vids.items() if y not in by]
    if new: st.append(TAB, new); by.update({r["yt_id"]: r for r in new})
    age = {y: (now - t).total_seconds() / 86400 for y, (_k, _d, t) in vids.items()}; change = {}
    due = {y: m for y, a in age.items() for m in [max((m for m in MARKS if a >= m), default=0)] if m and str(m) not in _js(by[y].get("marks"))}      # only the newest mark: one that was missed is never made up
    if due:
        from whatifs import breakout as BRK
        for y, n in BRK._views(list(due)).items(): change[y] = {"marks": json.dumps({**_js(by[y].get("marks")), str(due[y]): [round(age[y], 2), int(n)]})}      # a count YouTube did not give: no mark, asked again
    owed = sorted((y for y in vids if _owed(by[y], age[y], now)), key=lambda y: str(by[y].get("read_at") or ""))[:READS_TICK]
    for y in owed: change.setdefault(y, {}).update({**_audience(by[y], age[y], vids[y][2], now), **_read(by[y], _js((change.get(y) or by[y]).get("marks")), vids[y][2], now, list(by.values()))})
    for y, c in change.items(): st.update(TAB, "yt_id", y, dict(c, published=iso(vids[y][2])))
    return len(change)

def life(ref):
    """THE one function that returns a video's life (by its YouTube id or its own id), None = not measured yet. days / sources count from day 0, the
    Pacific day it went public; in a closed row a line at day 28 or later is the week that starts there. `sources` keep YouTube's names (learning.SOURCES has the words).
    `countries` (YouTube's two-letter codes) and `curve` (points: [share of the video, watched ratio]; over 1 = watched again) are a Short's, at the AUDIENCE_AT marks."""
    r = next((r for r in store().rows(TAB) if ref and str(ref) in (str(r.get("yt_id")), str(r.get("video_key")))), None)
    if r is None: return None
    return {"yt_id": r["yt_id"], "video_key": r["video_key"], "kind": r["kind"], "published": r["published"], "state": r["state"], "verdict": r["verdict"], "closed": bool(r["closed"]),
            "covered": int(_n(r["covered"])), "best": int(_n(r["best"])), "marks": {int(m): {"age_days": a, "views": v} for m, (a, v) in _js(r["marks"]).items()},
            "days": [{"day": i, "views": v, "engaged": e, "watched_pct": round(100 * w / v, 1) if v else 0.0, "shares": sh, "subs": su} for i, v, e, w, sh, su in _js(r["days"] or "[]")],
            "sources": {k: [{"day": i, "views": v, "engaged": e} for i, v, e in x] for k, x in _js(r["sources"]).items()},
            "countries": {int(m): {"age_days": a, "rows": [{"country": c, "views": v, "engaged": e, "watched_pct": w} for c, v, e, w in x]} for m, (a, x) in _js(r.get("country")).items()},
            "curve": {int(m): {"age_days": a, "points": x} for m, (a, x) in _js(r.get("curve")).items()}}
