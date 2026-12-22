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
READS_TICK = 6                                    # videos read in one tick (two Analytics requests and two Sheet requests each), so no tick grows long; the rest at the next ticks
FOLD_FROM = 28                                    # a closed row keeps its first 28 days one by one; the later days are added up by week
LONG_KINDS = ("casefiles", "compilation")         # tab Specials: these two are long videos, every other kind a Short
STEP_TESTED, STEP_PASSED = 900, 1500              # JOB 56: a Short's public views at 48 hours - under 900 it did not get YouTube's full first test, from 1,500 it passed it
NICHE_TAB, NICHE_ENDS, NICHE_MIN = "Niche_Shorts", ("v20", "v14", "v10"), 20      # YEARS (the desk's missing point 2): the niche tracker's rows - a Short's views at day 10, 14 or 20 are where it stopped; under 20 in the pile nothing is learned
_LINES = {}                                       # {day: (tested, passed)}: read once a day in a process
STEP_WORDS = {1: "did not get the full first test", 2: "tested, not passed", 3: "passed"}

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

def lines():
    """(tested, passed): the views at which YouTube's first test leaves a Short standing, and those from which it has passed it. STEP_TESTED and STEP_PASSED, unless the
    niche's own Shorts say otherwise (cell NICHE_LINES_ON): the pile-up of their last counts from day 10 on - the stretch as wide as 900 to 1,500 that holds the most of
    them, NICHE_MIN or more, half as many again as the stretch under it and the one over it. A pile whose foot is under half or over double the typed line is taken for a
    fault of the reading. Without the tracker's tab, without a pile, or with a read that fails: the typed ones."""
    typed = (STEP_TESTED, STEP_PASSED)
    if NICHE_TAB not in core.TABS or not S("NICHE_LINES_ON", bool): return typed
    day = f"{now_utc():%Y-%m-%d}"
    if day in _LINES: return _LINES[day]
    try: ends = sorted(v for v in (next((_n(r.get(k)) for k in NICHE_ENDS if str(r.get(k) or "").strip()), 0.0) for r in store().rows(NICHE_TAB) if r.get("kind") == "short") if v > 0)
    except Exception as e: log(f"lifetime: the niche's own lines were not read, the typed ones stand: {scrub(e)[:100]}", "WARN"); return typed
    w = STEP_PASSED / STEP_TESTED; best = (0, typed)
    def held(a, b): return sum(1 for v in ends if a <= v < b)
    for foot in ends:
        if not STEP_TESTED / 2 <= foot <= STEP_TESTED * 2: continue
        n = held(foot, foot * w)
        if n >= NICHE_MIN and n > best[0] and n >= 1.5 * max(held(foot / w, foot), held(foot * w, foot * w * w)): a = int(foot // 50) * 50; best = (n, (a, round(a * w / 50) * 50))
    _LINES.clear(); _LINES[day] = best[1]; return best[1]

def cell_line(cell, i):
    """H6 (the open rows, row 21, 23 Dec 2026): the views in `cell` (COLD_VIEWS_48H: i = 0, tested; WINNER_FLOOR_VIEWS: i = 1, passed). While it holds the shipped number the line is the niche's own
    (`lines`); a number he typed himself stands."""
    v = S(cell, float); return float(lines()[i]) if v == (STEP_TESTED, STEP_PASSED)[i] else v

def step(marks, days, covered, age, kind="short"):
    """JOB 56: {step, views, from, words} of a Short read at 48 hours - 1 under STEP_TESTED, 2 from STEP_TESTED to under STEP_PASSED, 3 at STEP_PASSED or
    more (YEARS: the two lines as `lines` reads them). `marks` = the row's own {"2": [age, views], ...}; `days` = [[day, views, ...]] (a day left out had none); `covered` = days processed; `age` = days
    old. From the day-2 mark; when that mark was lost (the video is 3 days old or a later mark exists, and none was taken) from its daily views of days 0
    and 1, said in its words; empty until the mark is ripe, and never guessed (a lost mark whose first two days are not both read stays empty)."""
    out = {"step": "", "views": "", "from": "", "words": ""}
    if kind != "short": return out
    m = (marks or {}).get("2")
    if m and m[1] is not None: v, frm = int(m[1]), "mark"
    elif (age >= 3 or any(int(k) > 2 for k in (marks or {}))) and covered >= 2: v, frm = int(sum(d[1] for d in days or [] if 0 <= int(d[0]) <= 1)), "daily"
    else: return out
    tested, passed = lines(); n = 1 if v < tested else 2 if v < passed else 3
    said = f"48 hours: step {n} of 3, {STEP_WORDS[n]} ({v:,} views" + ("; its 48-hour mark was missed, so this is from its daily views of days 0 and 1" if frm == "daily" else "") + ")"
    return {"step": n, "views": v, "from": frm, "words": said}

# ------------------------------------------------------------------ TINY NUMBERS (22 Dec 2026, his item 1073): the ONE question every rule about our own films asks first
def judged(views, published, kind="short", tested=None, passed=None):
    """"old", "untested", "tested" or "passed" - what `views` (public views) of a film public at `published` may be used for. "old": public before cell JUDGE_FROM. "untested": under
    STEP_TESTED (H6: or the niche's own line, `lines`) - YouTube has not tested it: never good, never bad, never in a usual or an example. "passed": STEP_PASSED or more. A long video has no researched line: its shares are
    read from RETENTION_MIN_VIEWS and it has passed at BREAKOUT_MIN_VIEWS. `tested`, `passed` = other lines (the niche's own). Cell JUDGED_ON FALSE: every number counts, as before.
    While JUDGE_FROM is empty (before his first Resume) every film of ours is "old"."""
    if not S("JUDGED_ON", bool): return "passed"
    t0 = parse_iso(S("JUDGE_FROM")); t = published if isinstance(published, dt.datetime) else parse_iso(published)
    if t0 is None or t and t < t0: return "old"
    lo, hi = lines() if kind == "short" else (S("RETENTION_MIN_VIEWS", float), S("BREAKOUT_MIN_VIEWS", float)); v = _n(views)
    return "untested" if v < (lo if tested is None else tested) else "tested" if v < (hi if passed is None else passed) else "passed"

COUNTS = ("tested", "passed")      # what judged() says of a film a rule may lean on

def early(published, kind="short", now=None):
    """Is this Short public for under 48 hours - the age both lines are read at? Then it is too early to say, whatever it counts: "not tested" beside 5,000 views on its first day would be untrue."""
    t = published if isinstance(published, dt.datetime) else parse_iso(published)
    return bool(S("JUDGED_ON", bool) and kind == "short" and t and (now or now_utc()) - t < dt.timedelta(hours=48))

def films(st=None):
    """{yt_id: (kind, public since, the most public views it is known to have)} of our own films, from tabs Monitor48, Analytics and Lifetime: what judged() is asked about ONE film whose
    row holds no views or no day of its own. A film YouTube tested late counts from then on."""
    st = st or store(); out = {}
    def put(y, kind, pub, v):
        k, p, n = out.get(str(y), ("", "", 0.0)); out[str(y)] = (k or kind or "", p or pub or "", max(n, _n(v)))
    for r in st.rows("Monitor48"):
        for c in ("v24", "v48"): put(r.get("yt_id"), r.get("kind"), r.get("published"), r.get(c))
    for r in core.safe_rows(TAB):
        for m in _js(r.get("marks")).values(): put(r.get("yt_id"), r.get("kind"), r.get("published"), m[1] if isinstance(m, list) and len(m) > 1 else 0)
    slots = {str(e.get("yt_id")): e.get("slot_et") for e in st.rows("Episodes") if e.get("yt_id")}
    for r in st.rows("Analytics"): put(r.get("yt_id"), "long" if str(r.get("yt_id")) in slots else "", slots.get(str(r.get("yt_id"))), r.get("views"))
    return out

def counts(yt_id, kind, book, views=0):
    """May a usual, a median or an example lean on this film of ours (`book` = films())? `views` = a newer count of it."""
    k, pub, n = book.get(str(yt_id), ("", "", 0.0))
    return judged(max(n, _n(views)), pub, k or kind) in COUNTS

def tested_words(kind, state, words, days, public, published, now=None):
    """(state, words) of a verdict as he may read it: a Short YouTube has not tested yet is neither growing nor stopped, whatever its best day was (LIFE_PUSH_VIEWS = 100 views in a day)."""
    n = max(_n(public), sum(_n(d[1]) for d in days or []))
    if kind != "short" or judged(n, published, kind) != "untested" or early(published, kind, now): return state, words
    return state, f"Not tested by YouTube yet ({int(n):,} views)"

def share_ok(views):
    """May a SHARE of these views (stayed, watched) be read at all? From RETENTION_MIN_VIEWS views on."""
    return not S("JUDGED_ON", bool) or _n(views) >= S("RETENTION_MIN_VIEWS", float)

def keep_from(now=None):
    """The tick, never in a pause: writes cell JUDGE_FROM once - his Resume (RESUMED_AT), or now when it was started by hand in the Sheet. A later Resume moves RESUMED_AT, never this.
    The digest the script writer reads is made anew with it: the first new Short can be written before the next daily job, and the old text was made of the films he rejected."""
    from whatifs.manage import paused
    if S("JUDGE_FROM") or paused(): return ""
    at = iso(parse_iso(S("RESUMED_AT")) or now or now_utc()); core.set_setting("JUDGE_FROM", at)
    log(f"our own films count from {at}: one that was public before it is never called good or bad")
    try: from whatifs.org import learning as LRN; LRN.results_refresh(now=now)
    except Exception as e: log(f"the writers' digest was not made anew, the next daily job makes it: {scrub(e)[:120]}", "WARN")
    return at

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
    if state in ("growing", "stopped"): state, words = tested_words(row.get("kind"), state, words, table, seen, t, now)
    s = step(marks, table, covered, (now - t).total_seconds() / 86400, row.get("kind"))      # JOB 56: the 48-hour step beside the verdict
    if s["words"]: words = f"{words}. {s['words']}"
    out.update(days=json.dumps(shape(table)), covered=covered, best=max([d[1] for d in table] or [0]), state=state, verdict=words, closed=iso(now) if end else "")
    if src is not None: out["sources"] = json.dumps({k: shape([d for d in v if 0 <= d[0] < LAST]) for k, v in src.items()})
    return out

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
