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
READS_TICK = 6                                    # videos read in one tick (two Analytics requests, a third for a Short whose views carry a share, and two Sheet requests each), so no tick grows long; the rest at the next ticks
FOLD_FROM = 28                                    # a closed row keeps its first 28 days one by one; the later days are added up by week
LONG_KINDS = ("casefiles", "compilation", "setfilm")      # tab Specials: these are long videos, every other kind a Short
STEP_TESTED, STEP_PASSED = 900, 1500              # JOB 56: a Short's public views at 48 hours - under 900 it did not get YouTube's full first test, from 1,500 it passed it
STEP_WORDS = {1: "did not get the full first test", 2: "tested, not passed", 3: "passed"}

def _js(v):
    try: return json.loads(v or "{}")
    except (TypeError, ValueError): return {}

def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def _public():
    """(video_key, yt_id, published, kind) of every video that is really public: the long videos by the dashboard's own rule, the Shorts by the learning's own list."""
    from whatifs import brain as BR, dash as DS, handback as HB
    sp = {str(r.get("id")): r for r in store().rows("Specials")}; out = []
    for e in store().rows("Episodes"):
        if e.get("yt_id") and str(e.get("status") or "").upper() in DS.PUBLIC_LONG: out.append((e.get("episode_id"), e["yt_id"], e.get("slot_et"), "long"))
    for key, y, pub, _t, _p in BR._short_ids():
        if HB.is_draft(key) or HB.is_draft(key, "long"): continue      # a private draft: its first days begin when the owner publishes it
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
    day0 = BR.pacific_date(t)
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

def next_door(yt_id, t, now, kind, get=None):
    """K66, the wave board: ONE call: who sent viewers to our film since it went public, by one traffic source - kind "RELATED_VIDEO" gives {the video id of the film beside
    which ours was suggested: views}, "YT_SEARCH" gives {the search words: views}. Our own channel's figures only; None = no answer."""
    from whatifs import brain as BR
    if core.FAKE and get is None:
        from whatifs import fakes
        return fakes.next_door(yt_id, kind)
    from whatifs.publish import gheaders
    if get is None:
        import requests
        get = requests.get
    p = {"ids": "channel==MINE", "startDate": BR.pacific_date(t).isoformat(), "endDate": now.strftime("%Y-%m-%d"), "filters": f"video=={yt_id};insightTrafficSourceType=={kind}",
         "dimensions": "insightTrafficSourceDetail", "metrics": "views", "sort": "-views", "maxResults": 25}
    try: a = get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
    except Exception as e: log(f"lifetime: next door of {yt_id} was not read: {scrub(e)[:120]}", "WARN"); return None
    if not isinstance(a, dict) or a.get("error"): return None
    return {str(r[0]): int(_n(r[1])) for r in a.get("rows") or [] if isinstance(r, list) and len(r) > 1 and str(r[0])}

def _points(yt_id, t, sec, turn, now, tease=0.0):
    """Row 26: ONE call: of 100 who began a Short, how many were there at its seconds 1, 3 and 5, at the story's turn (turn = its second, 0 = none known) and at its end, from YouTube's own watching curve (each point
    against its first, for who sees it twice counts twice): {"1", "3", "5": share, "turn": [second, share], "end": share}. {} = no answer; a point the film does not reach is not there."""
    if core.FAKE: k = 45 + sum(map(ord, str(yt_id))) % 40; return {"1": round(k * 1.1, 1), "3": round(k, 1), "5": round(k * 0.9, 1), **({"turn": [round(turn), round(k * 0.6, 1)]} if turn else {}), "end": round(k * 0.5, 1)}
    import requests
    from whatifs import brain as BR
    from whatifs.publish import gheaders
    if sec <= 3: return {}
    p = {"ids": "channel==MINE", "startDate": BR.pacific_date(t).isoformat(), "endDate": now.strftime("%Y-%m-%d"), "filters": f"video=={yt_id}",
         "metrics": "audienceWatchRatio", "dimensions": "elapsedVideoTimeRatio"}
    c = [(float(a), float(b)) for a, b in requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json().get("rows") or []]
    if not c or c[0][1] <= 0: return {}
    share = lambda s: next((round(100 * b / c[0][1], 1) for a, b in c if a * sec >= s - 1e-6), None)
    got = {str(s): share(s) for s in (1, 3, 5)}; got["end"] = round(100 * c[-1][1] / c[0][1], 1); last = share(turn) if turn else None
    if tease and tease + 1 <= sec: got["tease"] = [round(tease, 2), share(tease), share(tease + 1)]      # JOB 109: who reached the film's teaser, and who was still there a second later (filmteaser.learned_short)
    return {k: v for k, v in dict(got, turn=[round(turn), last] if last is not None else None).items() if v is not None}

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

def step(marks, days, covered, age, kind="short"):
    """JOB 56: {step, views, from, words} of a Short read at 48 hours - 1 under STEP_TESTED, 2 from STEP_TESTED to under STEP_PASSED, 3 at STEP_PASSED or
    more. `marks` = the row's own {"2": [age, views], ...}; `days` = [[day, views, ...]] (a day left out had none); `covered` = days processed; `age` = days
    old. From the day-2 mark; when that mark was lost (the video is 3 days old or a later mark exists, and none was taken) from its daily views of days 0
    and 1, said in its words; empty until the mark is ripe, and never guessed (a lost mark whose first two days are not both read stays empty)."""
    out = {"step": "", "views": "", "from": "", "words": ""}
    if kind not in ("short", "long"): return out      # 26 Dec: the three lines hold for a long film too
    m = (marks or {}).get("2")
    if m and m[1] is not None: v, frm = int(m[1]), "mark"
    elif (age >= 3 or any(int(k) > 2 for k in (marks or {}))) and covered >= 2: v, frm = int(sum(d[1] for d in days or [] if 0 <= int(d[0]) <= 1)), "daily"
    else: return out
    n = 1 if v < STEP_TESTED else 2 if v < STEP_PASSED else 3
    said = f"48 hours: step {n} of 3, {STEP_WORDS[n]} ({v:,} views" + ("; its 48-hour mark was missed, so this is from its daily views of days 0 and 1" if frm == "daily" else "") + ")"
    return {"step": n, "views": v, "from": frm, "words": said}

# ------------------------------------------------------------------ TINY NUMBERS (22 Dec 2026, his item 1073): the ONE question every rule about our own films asks first
def old(published):
    """Was a film of ours public before cell JUDGE_FROM, the first hour of the channel we post on now? An hour nobody can read, or an empty cell: no."""
    t0 = parse_iso(S("JUDGE_FROM")); t = published if isinstance(published, dt.datetime) else parse_iso(published); return bool(t0 and t and t < t0)

def judged(views, published, kind="short", tested=None, passed=None):
    """"old", "untested", "tested" or "passed" - what `views` (public views) of a film public at `published` may be used for. "old": public before cell JUDGE_FROM. "untested": under
    STEP_TESTED - YouTube has not tested it: never good, never bad, never in a usual or an example. "passed": STEP_PASSED or more. The same lines hold for a long film as for a Short
    (26 Dec 2026). `tested`, `passed` = other lines (the niche's own). Cell JUDGED_ON FALSE: every number counts, as before."""
    if not S("JUDGED_ON", bool): return "passed"
    if old(published): return "old"
    v = _n(views)
    return "untested" if v < (STEP_TESTED if tested is None else tested) else "tested" if v < (STEP_PASSED if passed is None else passed) else "passed"

COUNTS = ("tested", "passed")      # what judged() says of a film a rule may lean on

def share_ok(views):
    """May a SHARE of these views (stayed, watched) be read at all? From RETENTION_MIN_VIEWS views on."""
    return not S("JUDGED_ON", bool) or _n(views) >= S("RETENTION_MIN_VIEWS", float)

def keep_from(now=None):
    """The tick, never in a pause: writes cell JUDGE_FROM once - his Resume (RESUMED_AT), or now when it was started by hand in the Sheet. A later Resume moves RESUMED_AT, never this."""
    from whatifs.manage import paused
    if S("JUDGE_FROM") or paused(): return ""
    at = iso(parse_iso(S("RESUMED_AT")) or now or now_utc()); core.set_setting("JUDGE_FROM", at)
    log(f"our own films count from {at}: one that was public before it is never called good or bad"); return at

def counted(r):
    """The public views of one film by its row: the highest public count at a mark, or the sum of the daily views when that is more (the marks are days apart)."""
    return max([_n(m[1]) for m in _js(r.get("marks")).values()] + [sum(_n(d[1]) for d in _js(r.get("days") or "[]"))])

def runs(yt_id, st=None):
    """1 Jan 2027 (the breakout drill): did YouTube push this film of ours on - HIT_VIEWS public views or more by tab Lifetime? YouTube then shows it to everybody, so its click rate falls while it climbs,
    and what works is not changed. False when the tab cannot be read."""
    try: return any(str(r.get("yt_id") or "") == str(yt_id) and counted(r) >= (S("HIT_VIEWS", float) or 20000.0) for r in (st or store()).rows(TAB))
    except Exception as e: log(f"lifetime: whether film {yt_id} runs was not read ({scrub(e)[:100]})", "WARN"); return False

def shorts_at(line, st=None, kinds=("short",)):
    """[(video_key, yt_id)] of our Shorts with at least `line` public views, by what tab Lifetime holds: the highest public count at a mark, or the sum of the daily views when
    that is more (the marks are days apart). One that was public before JUDGE_FROM is left out (judged). [] when the tab cannot be read."""
    try: rows = (st or store()).rows(TAB)
    except Exception as e: log(f"lifetime: the views of our Shorts were not read ({scrub(e)[:100]})", "WARN"); return []
    out = []
    for r in rows:
        if r.get("kind") not in kinds: continue
        n = counted(r)
        if n >= line and judged(n, r.get("published")) != "old": out.append((str(r.get("video_key") or ""), str(r.get("yt_id") or "")))
    return out

def row_step(r, now=None):
    """LEARN: `step` of a row of tab Lifetime as it stands: 1, 2 or 3, "" while its 48 hours are not read."""
    t = parse_iso((r or {}).get("published"))
    return step(_js(r.get("marks")), _js(r.get("days") or "[]"), int(_n(r.get("covered"))), ((now or now_utc()) - t).total_seconds() / 86400)["step"] if t else ""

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
    s = step(marks, table, covered, (now - t).total_seconds() / 86400, row.get("kind"))      # JOB 56: the 48-hour step beside the verdict
    if s["words"]: words = f"{words}. {s['words']}"
    if share_ok(sum(d[1] for d in table)):                                                   # 23 Dec 2026: who watched, beside the verdict - never a share of a handful of views
        from whatifs import hours as HR
        who = HR.who_words(HR.who(y, BR.pacific_date(t).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")))
        if who: words = f"{words}. {who}"
        if row.get("kind") == "short":                                                       # row 26: the second half of the stand-in for "who stayed" (standin); a refused request changes nothing
            try:
                from whatifs import filmteaser as FT, storyshort as ST
                sec = _n(next((r.get("sec") for r in core.safe_rows("Specials") if str(r.get("id")) == str(row.get("video_key"))), 0)); at = _points(y, t, sec, round(sec * ST.turn_of(row.get("video_key")), 1), now, **({"tease": tz} if (tz := FT.start(row.get("video_key"))) else {}))
            except Exception as e: at = {}; log(f"lifetime: where the viewers of {y} were at second 3 was not read: {scrub(e)[:120]}", "WARN")
            try: gone = FT.went(row.get("video_key"), rows) if at else None
            except Exception as e: gone = None; log(f"lifetime: who went on from {y} to its film was not read: {scrub(e)[:120]}", "WARN")
            if at: out["held"] = json.dumps(at if gone is None else dict(at, went=gone))
            if at.get("3") is not None: out["at3"] = at["3"]
    out.update(days=json.dumps(shape(table)), covered=covered, best=max([d[1] for d in table] or [0]), state=state, verdict=words, closed=iso(now) if end else "")
    if src is not None: out["sources"] = json.dumps({k: shape([d for d in v if 0 <= d[0] < LAST]) for k, v in src.items()})
    return out

def standin(r):
    """Row 26 (24 Dec 2026): WHO STAYED, WHEN NOBODY READS STUDIO. YouTube gives its own "stayed to watch" to no program (_sources), so this is a stand-in and is called one wherever it is said:
    {"glance": of 100 views how many played on past the first moment, "at3": of 100 who began how many were there at second 3, "" = not read}. {} while the views carry no share (share_ok)."""
    d = _js(r.get("days") or "[]") or []; v = sum(_n(x[1]) for x in d)
    if r.get("kind") != "short" or not v or not share_ok(v): return {}
    return {"glance": round(100 * min(1, sum(_n(x[2]) for x in d) / v)), "at3": round(_n(r["at3"])) if str(r.get("at3") or "").strip() else ""}

def points_said(r):
    """24 Dec 2026 (help desk 4): the same row for the writer: where of 100 who began it the viewers were, and shares per 1,000 views; "" = nothing read, or too few views for a share."""
    d = _js(r.get("days") or "[]") or []; v = sum(_n(x[1]) for x in d); h = _js(r.get("held"))
    if r.get("kind") != "short" or not v or not share_ok(v) or not h: return ""
    at = [f"{_n(h[k]):.0f}{' were there' if i == 0 else ''} at second {k}" for i, k in enumerate(k for k in ("1", "3", "5") if h.get(k) is not None)]
    at += [f"{_n(h['turn'][1]):.0f} at the turn (about second {_n(h['turn'][0]):.0f})"] if h.get("turn") else []; at += [f"{_n(h['end']):.0f} at the end"] if h.get("end") is not None else []
    return f"of 100 who began it {', '.join(at)}; {1000 * sum(_n(x[4]) for x in d) / v:.1f} shares per 1,000 views"

STAYED_DAYS, STAYED_MOST = 10, 3      # the weekly line: the Shorts of the last week and of the days YouTube is late, the newest first

def stayed_line(now=None):
    """The weekly mail: who stayed on the newest Shorts, by the stand-in. [] while none has the views a share needs."""
    from whatifs import filmteaser as FT
    now = now or now_utc(); name = {str(r.get("id")): " ".join(str(r.get("title") or "a Short").split())[:55] for r in core.safe_rows("Specials")}; got = []
    for r in sorted(store().rows(TAB), key=lambda r: str(r.get("published")), reverse=True):
        t = parse_iso(r.get("published")); s = standin(r) if t and now - dt.timedelta(days=STAYED_DAYS) <= t <= now else {}
        if s: got.append(f"\"{name.get(str(r.get('video_key')), 'a Short')}\" {s['glance']} of 100 watched past the first moment" + (f", {s['at3']} of 100 were still there at second 3" if s["at3"] != "" else ""))
    return ["Who stayed on the newest Shorts, by a stand-in (YouTube shows its own figure only in Studio): " + "; ".join(got[:STAYED_MOST])] + FT.went_line(store().rows(TAB)) if got else []

def _owed(row, age, now):
    """Is this video's daily series due? From two days old (YouTube is 48 to 72 hours late), daily to DAILY_TO, then weekly, and daily again once its last read is due."""
    last = parse_iso(row.get("read_at"))
    return age >= 2 and (last is None or now - last >= dt.timedelta(hours=20 if age < DAILY_TO or age >= LAST + 3 else 24 * 7 - 4))

def tick(now=None):
    """Called by every tick, paused or not (manage.tick). It reads YouTube (videos.list: one unit when a mark is due; Analytics: two requests a video that is
    due, READS_TICK videos at most) and writes tab Lifetime - nothing else: no card, no message, no start, no decision, no money. Returns the rows it wrote."""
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
    for y in owed: change.setdefault(y, {}).update(_read(by[y], _js((change.get(y) or by[y]).get("marks")), vids[y][2], now, list(by.values())))
    for y, c in change.items(): st.update(TAB, "yt_id", y, dict(c, published=iso(vids[y][2])))
    return len(change)

def life(ref):
    """THE one function that returns a video's life (by its YouTube id or its own id), None = not measured yet. days / sources count from day 0, the
    Pacific day it went public; in a closed row a line at day 28 or later is the week that starts there. `sources` keep YouTube's names (learning.SOURCES has the words)."""
    r = next((r for r in store().rows(TAB) if ref and str(ref) in (str(r.get("yt_id")), str(r.get("video_key")))), None)
    if r is None: return None
    t = parse_iso(r.get("published")); s = step(_js(r["marks"]), _js(r["days"] or "[]"), int(_n(r["covered"])), (now_utc() - t).total_seconds() / 86400 if t else 0, r["kind"])
    return {"step": s["step"], "step_from": s["from"], "yt_id": r["yt_id"], "video_key": r["video_key"], "kind": r["kind"], "published": r["published"], "state": r["state"], "verdict": r["verdict"], "closed": bool(r["closed"]),
            "covered": int(_n(r["covered"])), "best": int(_n(r["best"])), "marks": {int(m): {"age_days": a, "views": v} for m, (a, v) in _js(r["marks"]).items()},
            "days": [{"day": i, "views": v, "engaged": e, "watched_pct": round(100 * w / v, 1) if v else 0.0, "shares": sh, "subs": su} for i, v, e, w, sh, su in _js(r["days"] or "[]")],
            "sources": {k: [{"day": i, "views": v, "engaged": e} for i, v, e in x] for k, x in _js(r["sources"]).items()}}
