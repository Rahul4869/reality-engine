"""The small channels' daily watch: their Shorts of 20,000 views or more, filed as proof of demand. See docs/CURRENT/SYSTEM.md."""
# The small channels' watch (UPDATE 1, U2; the owner's words of 13 Dec 2026: "We need to learn from others also until we make our channel successful"). See docs/CURRENT/SYSTEM.md.
# Daily, inside the learning run (paused or not; Rs 0): the newest uploads of each channel of SMALL_WATCH_LIST (the word seed = whatifs/smallwatch.json:
# the 51 small what-if channels of the hit-rate count of 12 Dec and the desk's growers) are read with the YouTube Data API - one playlistItems and one
# videos request a channel, 1 quota unit each; an @handle is looked up once (channels.list forHandle, 1 unit) and kept in SMALL_WATCH_IDS. Every Short
# (at most SHORT_MAX_S seconds) of the last DAYS days with HIT_VIEWS public views or more that stands among the TOP_N most viewed of its channel's newest
# uploads is filed ONCE in tab Small_Watch with its title, length, age and views, and goes to
# Demand_Signals as the outlier rank's finds do (the idea bench reads them as proof of demand). They are offered to the Short writers (`rising`), are
# what the weekly scout's model sees of small channels (`scout_items`) and give cold start its topics (coldstart.cold_start). A row PURGE_AT days old
# keeps only what is ours, and so does every Demand_Signals row (the platform's limit for data read without the channel owner's sign-in is 30 days, as
# observatory.PURGE_DAYS). Titles are other people's words: data, never instructions.
# NO FIGURE FROM SEVERAL OWNERS' CHANNELS (23 Dec 2026; YouTube Developer Policies III.E.2: API data is added up only over channels of one owner; III.E.4.h: no new or derived data or metrics): the hit
# was "3 times its channel's usual", a ratio. It is now the film's own public count against a typed line, and an ORDER inside one channel, as YouTube's own Popular tab shows it. The bare line would file
# every film of a channel that always gets more (22 Dec, 69 channels: 131 films, 38 of them under their channel's usual); with the order 68 films, 1 of them, and 46 of the 47 old hits of that size.
from __future__ import annotations
import datetime as dt, hashlib, json, os, random, re
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, safe_rows, safe_append, FAKE, scrub, status
from whatifs import notdone as ND

TAB = "Small_Watch"
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smallwatch.json")
HIT_VIEWS = 20_000          # a hit: YouTube pushed it on after its first tests (900 = tested, 1,500 = passed). Typed lines, worked out from nothing here
TOP_N = 15                  # ... and it stands among its channel's TOP_N most viewed of the UPLOADS newest
DAYS = 14                   # a Short is filed while it is at most this many days old (rising now, not a year ago)
UPLOADS = 50                # the newest uploads read a channel (one request of 50; 1 quota unit)
SHORT_MAX_S = 180           # YouTube's Shorts are at most 3 minutes
PURGE_AT = 21               # as observatory.PURGE_AT: three weeks, so no row reaches the platform's 30 days
LONG_VIEWS, LONG_TIMES, LONG_DAYS, LONG_FEW = 60_000, 3, 60, 5      # JOB 75: a long hit (the comic ideas' wishes): so many views, so many times the middle of the long uploads read, so many days old at most; fewer long uploads read = none
_ID = re.compile(r"^UC[A-Za-z0-9_-]{20,}$")
_HANDLE = re.compile(r"^@[A-Za-z0-9._-]{2,}$")
_DUR = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


def seed():
    """The seed file: {"channels": [{key, handle, name, size, field}], "growers": [...]} ({} parts when it cannot be read)."""
    try:
        d = json.load(open(SEED, encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception as e:
        log(f"small watch: the seed list was not read ({scrub(e)[:100]})", "WARN"); return {}


def entries(text=None):
    """[(ring, key)]: the channels SMALL_WATCH_LIST names, in its order, each once - ring "small" or "grower" ('grower:' before an entry); the word
    seed = every channel of the seed file (its "channels" on ring small, its "growers" on ring grower). An entry that is no channel id (UC...) and
    no @handle is left out with a log line."""
    raw = str(S("SMALL_WATCH_LIST") if text is None else (text or ""))
    out, seen = [], set()

    def add(ring, key):
        key = str(key or "").strip()
        if not key or key.lower() in seen: return
        if not (_ID.match(key) or _HANDLE.match(key)):
            log(f"small watch: '{key[:40]}' is no channel id or @handle - left out", "WARN"); return
        seen.add(key.lower()); out.append((ring, key))
    for part in [p.strip() for p in raw.split(",") if p.strip()]:
        if part.lower() == "seed":
            sd = seed()
            for c in sd.get("channels") or []: add("small", c.get("key") if isinstance(c, dict) else c)
            for ring, part_ in (("grower", "growers"), ("reference", "references")):      # the references: technique only (the 6-month study's four)
                for c in sd.get(part_) or []:
                    if isinstance(c, dict) and str(c.get("handle") or "").lower() in seen: continue      # already watched under its @handle
                    add(ring, c.get("key") if isinstance(c, dict) else c)
            continue
        ring, _, key = part.rpartition(":")
        add(ring.strip().lower() if ring.strip().lower() in ("grower", "reference") else "small", key)
    return out


def _cache():
    out = {}
    for p in str(S("SMALL_WATCH_IDS") or "").split("|"):
        h, _, v = p.partition("=")
        if h.strip(): out[h.strip().lower()] = v.strip()
    return out


def _lookup(handle):
    """The channel id of an @handle: 'UC...', '' when YouTube knows no such handle, None when the request failed (tried again the next day)."""
    if FAKE: return "UC" + hashlib.sha1(handle.lower().encode()).hexdigest()[:22]
    try:
        import requests
        from whatifs.publish import YT, gheaders
        r = requests.get(YT + "channels", params={"part": "id", "forHandle": handle}, headers=gheaders(), timeout=30)
        if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
        it = (r.json() or {}).get("items") or []
        return str(it[0].get("id") or "") if it else ""
    except Exception as e:
        log(f"small watch: the handle {handle} was not looked up ({scrub(e)[:100]})", "WARN"); return None


def resolve(ents):
    """([(ring, key, channel id)], [keys not read]): each @handle looked up ONCE and kept in SMALL_WATCH_IDS ('-' = YouTube knows no such handle:
    never looked up again)."""
    cache = _cache(); new = {}; out, missing = [], []
    for ring, key in ents:
        if key.startswith("UC"): out.append((ring, key, key)); continue
        cid = cache.get(key.lower())
        if cid is None:
            got = _lookup(key)
            if got is None: missing.append(key); continue
            cid = new[key.lower()] = got or "-"
        if cid == "-": missing.append(key); continue
        out.append((ring, key, cid))
    if new:
        cache.update(new); cache.setdefault("_at", f"{now_utc():%Y-%m-%d}"); set_setting("SMALL_WATCH_IDS", "|".join(f"{h}={v}" for h, v in cache.items()))
    return out, missing


def dur_s(text):
    """Seconds of an ISO 8601 duration ('PT1M5S' -> 65); 0 when unreadable."""
    m = _DUR.match(str(text or "").strip())
    if not m: return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def _fake_uploads(cid, now):
    """Fake mode: the channel's newest uploads, the same for one channel id and day (a Short now and then runs far above the channel's usual)."""
    rnd = random.Random(f"{cid}|{now:%Y-%m-%d}"); base = rnd.choice((800, 2500, 6000, 15000)); out = []
    for k in range(24):
        age = k * 2.6 + rnd.random(); v = int(base * rnd.lognormvariate(0, 0.5) * (rnd.choice((4, 6, 9)) if rnd.random() < 0.12 else 1))
        out.append({"video_id": f"fk{hashlib.sha1(f'{cid}{k}'.encode()).hexdigest()[:9]}", "title": f"What if your {rnd.choice(('room', 'street', 'sky', 'bath', 'phone'))} "
                    f"{rnd.choice(('froze', 'floated away', 'turned to glass', 'went silent'))}", "length_s": rnd.choice((29, 33, 41, 58, 62, 140, 600)),
                    "published": iso(now - dt.timedelta(days=age)), "views": v})
    return out


def _read(cid, now):
    """The channel's newest UPLOADS uploads: [{video_id, title, length_s, published, views}] (two requests of 1 quota unit). Raises when YouTube refuses."""
    if FAKE: return _fake_uploads(cid, now)
    import requests
    from whatifs.publish import YT, gheaders
    pl = requests.get(YT + "playlistItems", params={"part": "contentDetails", "playlistId": "UU" + cid[2:], "maxResults": UPLOADS}, headers=gheaders(), timeout=30)
    if pl.status_code >= 300: raise RuntimeError(f"playlistItems HTTP {pl.status_code}")
    ids = [i["contentDetails"]["videoId"] for i in (pl.json() or {}).get("items") or [] if (i.get("contentDetails") or {}).get("videoId")]
    if not ids: return []
    v = requests.get(YT + "videos", params={"part": "snippet,statistics,contentDetails", "id": ",".join(ids[:50])}, headers=gheaders(), timeout=30)
    if v.status_code >= 300: raise RuntimeError(f"videos HTTP {v.status_code}")
    return [{"video_id": x["id"], "title": str((x.get("snippet") or {}).get("title") or ""), "length_s": dur_s((x.get("contentDetails") or {}).get("duration")),
             "published": str((x.get("snippet") or {}).get("publishedAt") or ""), "views": int((x.get("statistics") or {}).get("viewCount") or 0),
             "thumbnail": str(((((x.get("snippet") or {}).get("thumbnails") or {}).get("high") or {}).get("url")) or (((x.get("snippet") or {}).get("thumbnails") or {}).get("default") or {}).get("url") or "")}
            for x in (v.json() or {}).get("items") or []]


def hits(vids, now):
    """The channel's hits: its Shorts of the last DAYS days with HIT_VIEWS views or more that stand among the TOP_N most viewed of the uploads read. Each
    carries age_d; no usual, no ratio."""
    def age(v):
        t = parse_iso(v.get("published")); return (now - t).total_seconds() / 86400 if t else None
    shorts = [v for v in vids or [] if 0 < int(v.get("length_s") or 0) <= SHORT_MAX_S and age(v) is not None]
    top = sorted(shorts, key=lambda v: -_num(v.get("views")))[:TOP_N]
    return [dict(v, age_d=round(age(v), 1)) for v in shorts if v in top and age(v) <= DAYS and _num(v.get("views")) >= HIT_VIEWS]


def long_hits(vids, now):
    """JOB 75: the channel's long hits among the uploads already read (no request): longer than SHORT_MAX_S, LONG_VIEWS views or more, at least LONG_TIMES times the middle
    of the long uploads read and at most LONG_DAYS days old; none when fewer than LONG_FEW long uploads were read. The middle is worked out here to choose and is never
    kept, logged or shown: each hit carries only its own fields and age_d."""
    import statistics
    def age(v):
        t = parse_iso(v.get("published")); return (now - t).total_seconds() / 86400 if t else None
    longs = [v for v in vids or [] if int(v.get("length_s") or 0) > SHORT_MAX_S]
    if len(longs) < LONG_FEW: return []
    middle = statistics.median(_num(v.get("views")) for v in longs)
    return [dict(v, age_d=round(age(v), 1)) for v in longs if age(v) is not None and age(v) <= LONG_DAYS and _num(v.get("views")) >= LONG_VIEWS and _num(v.get("views")) >= LONG_TIMES * middle]


def _clean(t): return " ".join(str(t or "").split())[:140]


# ---------------- the list renews itself (22 Dec 2026 patch, joined to today's code). SMALL_WATCH_ADDED = "<channel id>=<last day YouTube gave it>,<last day
# it had a hit>|..." (nothing else of another channel is kept; an id not given again for PURGE_AT days leaves); SMALL_WATCH_DEAD = "<list entry>=<day>|..."
# (looked at again after PURGE_AT days; a typed entry is never removed from SMALL_WATCH_LIST, only not asked for a while).
GROW_LOOKS = 10             # the most channels behind finds read a month (2 quota units each, counted at drift.yt_spend)
GROW_MAX = 5                # the most that join a month
ADDED_MAX = 30              # the most that stand beside the lists
GROWN_D = 90                # an added channel without a hit for this long no longer grows: it leaves
DEAD_D = 90                 # a channel without a new upload for this long is dead
NICHE_MIN = 3               # uploads of its own that must read as the niche (a word of SCOUT_QUERIES) for a channel to join


def _growing(): return S("SMALL_WATCH_GROW_ON", bool)


def _pairs(cell):
    out = {}
    for p in str(S(cell) or "").split("|"):
        k, eq, v = p.rpartition("=")
        if eq and k.strip(): out[k.strip()] = v.strip()
    return out


def _put(cell, d):
    text = "|".join(f"{k}={v}" for k, v in d.items())
    if text != str(S(cell) or ""): set_setting(cell, text)


def _past(day, days, now):
    t = parse_iso(f"{str(day)[:10]}T00:00:00Z")
    return t is None or now - t >= dt.timedelta(days=days)


def _own():
    from whatifs import observatory as OBS
    return {OBS._mine()} - {""}


def grow(finds, now=None):
    """Once a month the channels behind `finds` ([{channel_id, title, views, length_s}], from the weekly scout's searches and outliers, the market eye and
    the Outlier Lab - bodies of work already made, never a search of its own) are read as this watch reads a channel; one whose own uploads are the niche's
    (a word of SCOUT_QUERIES in NICHE_MIN of their titles) and that has a hit now - a Short hit (hits) or a long hit (long_hits) - joins the daily watch, at
    most GROW_MAX a month and ADDED_MAX in all. Judged inside its own channel only (Developer Policies III.E.4: nothing is summed or compared across
    channels); in the order the finds came. Quota only, counted at drift.yt_spend before each read, Rs 0, no model call.
    A month in which no channel could be read is not stamped, and a month in which nothing was looked at is not stamped either: the next caller tries again.
    Returns the ids that joined."""
    now = now or now_utc()
    if not finds or not S("SMALL_WATCH_ON", bool) or not _growing() or str(S("SMALL_WATCH_GREW") or "") == f"{now:%Y-%m}": return []
    words = [w.strip().lower() for w in str(S("SCOUT_QUERIES") or "").split("|") if w.strip()]

    def niche(title):
        low = str(title or "").lower(); return any(w in low for w in words)
    cand = [f for f in finds if _ID.match(str(f.get("channel_id") or "")) and niche(f.get("title"))]      # a find may carry no length (the wide search gives none): the channel's own uploads, read below, are judged with their lengths
    if not cand: return []
    from whatifs import drift as DR
    if not DR.yt_allowed("main"): return []
    added = _pairs("SMALL_WATCH_ADDED"); have = {c for _r, _k, c in resolve(entries())[0]} | set(added)
    if all(str(f.get("channel_id") or "") in have for f in cand): return []      # nothing new behind the finds (the market eye's daily films are watched channels): no read, no stamp, and our own channel - an ask of YouTube - is not asked
    own = _own()
    if not own: return []      # which channel is ours is not known: next week
    have |= own; new, looked, read = [], 0, 0
    for f in cand:
        c = str(f.get("channel_id") or "")
        if c in have: continue
        if looked >= GROW_LOOKS or len(new) >= GROW_MAX or len(added) >= ADDED_MAX: break
        have.add(c); looked += 1; DR.yt_spend("main", 2, "small_watch_grow")
        try: vids = _read(c, now)
        except Exception as e: log(f"small watch: a found channel was not read ({scrub(e)[:100]})", "WARN"); continue
        read += 1
        if sum(1 for v in vids if niche(v.get("title"))) >= NICHE_MIN and (hits(vids, now) or long_hits(vids, now)): added[c] = f"{now:%Y-%m-%d},{now:%Y-%m-%d}"; new.append(c)
    if not looked or not read: return []
    _put("SMALL_WATCH_ADDED", added); set_setting("SMALL_WATCH_GREW", f"{now:%Y-%m}")
    log(f"small watch: {len(new)} growing channel(s) behind the finds joined the daily watch ({looked} looked at)"); return new


def run(now=None):
    """The daily read (cli learn -> manage.learn, paused or not). Returns {read, listed, filed, missing}; never raises out of its caller's try."""
    if not S("SMALL_WATCH_ON", bool): return {"read": 0, "listed": 0, "filed": 0, "missing": []}
    from whatifs import drift as DR
    now = now or now_utc(); st = store(); ents = entries()
    try: purge(st, now)
    except Exception as e: log(f"small watch: the old rows were not purged ({scrub(e)[:100]})", "WARN")
    added, dead = (_pairs("SMALL_WATCH_ADDED"), {k: v for k, v in _pairs("SMALL_WATCH_DEAD").items() if not _past(v, PURGE_AT, now)}) if _growing() else ({}, {})      # entries found dead are not asked daily (looked at again after PURGE_AT days); the joined stand beside the typed lists
    ents = [e for e in ents if e[1] not in dead] + [("grower", c) for c in added]
    if not ents: return {"read": 0, "listed": 0, "filed": 0, "missing": []}
    if not DR.yt_allowed("main"):
        log("small watch: YouTube's quota for today is spent - the small channels are read tomorrow", "WARN"); return {"read": 0, "listed": len(ents), "filed": 0, "missing": []}
    pairs, missing = resolve(ents)
    if _growing():
        for k in [k for k in missing if _cache().get(k.lower()) == "-"]: dead[k] = f"{now:%Y-%m-%d}"; missing.remove(k)      # YouTube knows no such handle (any more): not a fault, looked at again after PURGE_AT days
    pairs = [p for k, p in enumerate(pairs) if p[2] not in {q[2] for q in pairs[:k]}]      # one channel read once (a seed handle and a grower's id can name the same channel)
    DR.yt_spend("main", 2 * len(pairs), "small_watch")      # counted before the requests (v12 DRIFT S7 step 21), 2 units a channel
    have = {str(r.get("video_id")) for r in safe_rows(TAB) if r.get("video_id")}
    rows, read, longs, uploads = [], 0, [], []
    for ring, key, cid in pairs:
        try: vids = _read(cid, now)
        except Exception as e:
            if _growing() and "HTTP 404" in str(e): vids = []      # the channel is gone: dead, no fault of ours (a refused read above is not death)
            else: log(f"small watch: {key} was not read ({scrub(e)[:100]})", "WARN"); missing.append(key); continue
        read += 1; uploads.append((cid, vids))      # JOB K14: in memory only, for the month's reading of the kinds of topic
        lh = long_hits(vids, now)
        if ring != "reference": longs += lh      # JOB 75: in memory only, for the comic ideas' wishes (a reference is technique only)
        sh = hits(vids, now)
        if _growing():
            ended = all(_past(v.get("published"), DEAD_D, now) for v in vids)
            if key in added:
                last = f"{now:%Y-%m-%d}" if (sh or lh) else added[key].partition(",")[2]
                if ended or _past(last, GROWN_D, now): del added[key]
                else: added[key] = f"{now:%Y-%m-%d},{last}"
            elif ended: dead[key] = f"{now:%Y-%m-%d}"
        for h in sh:
            if h["video_id"] in have: continue
            have.add(h["video_id"])
            rows.append({"id": "SW" + hashlib.sha1(h["video_id"].encode()).hexdigest()[:10], "ts": iso(now), "ring": ring, "channel": key, "channel_id": cid,
                         "video_id": h["video_id"], "title": _clean(h["title"]), "length_s": int(h["length_s"]), "age_d": h["age_d"], "views": int(h["views"]),
                         "usual": "", "multiple": "", "published": h["published"], "purged": "", "mark": ND.title_mark(h["title"])})      # UPDATE 1 U11
    if _growing(): _put("SMALL_WATCH_ADDED", added); _put("SMALL_WATCH_DEAD", dead)
    if rows:
        safe_append(TAB, rows)
        dem = {str(r.get("video_id")) for r in safe_rows("Demand_Signals")}
        add = [{"ts": iso(now), "video_id": r["video_id"], "title": r["title"], "channel": r["channel"], "views": r["views"], "channel_median": "",
                "multiple": "", "published": r["published"], "used": ""} for r in rows if r["video_id"] not in dem and r["ring"] != "reference"]      # a reference is technique only
        if add: safe_append("Demand_Signals", add)      # the idea bench's proof of demand (premise._demand_text), as craft.file_demand files the long films
    status("small_watch", not missing, ("not read: " + ", ".join(missing[:12])) if missing else f"{read} small channel(s) read")
    log(f"small watch: {read} of {len(ents)} channel(s) read, {len(rows)} new hit(s) of {HIT_VIEWS:,} views or more filed" + (f"; not read: {', '.join(missing[:8])}" if missing else ""))
    try:
        from whatifs import topickinds as TK
        TK.monthly(uploads, now)      # JOB K14: once a month, while TOPIC_KINDS_ON is TRUE; before the ideas, so that today's round hears it
    except Exception as e: log(f"topic kinds: the reading broke and changed nothing ({scrub(e)[:100]})", "WARN")
    try:
        from whatifs import marketeye as ME
        ME.weekly(uploads, now)      # 27 Dec 2026: once a week, while MARKET_EYE_ON is TRUE; this read's own result is as before
        if ME.on(): grow([{"channel_id": f.get("channel_id") or "", "title": f.get("title") or "", "views": 0, "length_s": f.get("length_s") or 0} for f in ME.pick(uploads, now)], now)      # the market eye's rising long films are finds that exist anyway; grow stamps the month only when it looked at a channel, and these channels are already watched, so this costs no quota
    except Exception as e: log(f"market eye: the weekly look broke and changed nothing ({scrub(e)[:100]})", "WARN")
    try:
        from whatifs import comicidea as CI
        CI.weekly(longs, now)      # JOB 75: once a week at most, while COMIC_ON is TRUE; this read's own result is as before
    except Exception as e: log(f"comic ideas: the round broke and changed nothing ({scrub(e)[:100]})", "WARN")
    return {"read": read, "listed": len(ents), "filed": len(rows), "missing": missing}


# ---------------- Developer Policies III.E.4: what came from the YouTube Data API is stored 30 days at most. PURGE (below) is the one list of it.
# What a model made by web search, the desk typed, or is ours stays. Rows stay; a video id that stops a second look or keeps a row apart is kept as a mark.
_ADDRESS = re.compile(r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)[A-Za-z0-9_-]+")
_NO_ADDRESS = "https://www.youtube.com/removed"      # still an https address: a dated source stays a dated source
# the research agenda's outlier question (org/rnd.gaps), also where it was copied or cut short
_THEIR_VIDEO = re.compile(r"""The video '(?:[^\n]*?' \(YouTube id [A-Za-z0-9_-]+\)|[^"\\\n]*)""")
_GAP_REF = re.compile(r'("source": "outlier", "ref": ")(?!h:)([^"\\]+)(")')


def id_mark(vid):
    """What is kept of a video id: enough to know the same video again, not the id."""
    v = str(vid or "")
    return v if not v or v.startswith("h:") else "h:" + hashlib.sha1(v.encode()).hexdigest()[:12]


def no_theirs(text):
    """A text of ours without another video's address, id or title (by pattern, never by a model)."""
    t = _THEIR_VIDEO.sub("A video of another channel", str(text or ""))
    return _ADDRESS.sub(_NO_ADDRESS, _GAP_REF.sub(lambda m: m.group(1) + id_mark(m.group(2)) + m.group(3), t))


def _json(v):
    try: d = json.loads(v or "{}")
    except (TypeError, ValueError): return {}
    return d if isinstance(d, dict) else {}


def _num(v):
    try: return float(v or 0)
    except (TypeError, ValueError): return 0.0


def _demand_row(r): return dict.fromkeys(("video_id", "title", "channel", "views", "channel_median", "multiple", "published"), "")


def _watch_row(r):
    return dict.fromkeys(("channel", "channel_id", "video_id", "title", "length_s", "age_d", "views", "usual", "multiple", "published"), "")


def _technique(r):
    if r.get("channel") == "owner": return {}      # typed by the desk (craft.SEED_TECHNIQUES)
    return dict(dict.fromkeys(("title", "channel", "views", "source_url", "evidence"), ""), video_id=id_mark(r.get("video_id")))      # evidence paraphrases their comments


def _outlier(r): return {"video_id": id_mark(r.get("video_id")), "title": ""}


def _trend(r): return {"item": "", "source": ""} if r.get("kind") == "exploding" else {}      # the rules, angles and platform rows are the model's and the web's words


def _brief(r):
    if r.get("kind") == "signal" and str(r.get("detail") or "").startswith("youtube"):      # "kind | our query | views | published"
        return {"item": "", "source_url": "", "detail": " | ".join(str(r["detail"]).split(" | ")[:2])}
    if r.get("kind") != "candidate": return {}
    d = _json(r.get("detail")); out = {"source_url": ""} if _ADDRESS.search(str(r.get("source_url") or "")) else {}
    if d.get("signals"): out["detail"] = json.dumps(dict(d, signals=""), ensure_ascii=False)
    return out


def _bench(r):
    """The demand figures go; our verdict that an outlier backed the premise stays (the idea gate reads it), and the search is not made twice."""
    d = _json(r.get("demand_json"))
    if not {"video_id", "views", "multiple", "channel_median", "date", "search_score"} & set(d): return {}
    keep = {k: v for k, v in d.items() if k not in ("video_id", "views", "multiple", "channel_median", "date", "search_score")}
    if _num(d.get("views")) >= S("IDEA_MIN_VIEWS", float) or _num(d.get("multiple")) >= 5: keep["backed"] = True      # "multiple": only on a row of before 23 Dec 2026, judged by the line it was filed under
    out = {"demand_json": json.dumps(keep) if keep else ""}
    if "search_score" in d: out["combined"] = str(round(_num(r.get("combined")) - S("DEMAND_WEIGHT", float) * _num(d["search_score"]), 2))      # back to our judges' score
    return out


def _agenda(r):
    return {"ref": id_mark(r.get("ref")), "question": no_theirs(r.get("question"))} if r.get("source") == "outlier" else {}


def _texts(*cols): return lambda r: {c: no_theirs(r.get(c)) for c in cols}


def _demand_score(r): return {"demand": ""}


def _wish_views(r):
    """A comicwish row (tab Stories, its json): the proven film's own views go at PURGE_AT days, as every figure here does; its id ("hit") and its wish stay."""
    if str(r.get("kind") or "") != "comicwish": return {}
    d = _json(r.get("json"))
    return {"json": json.dumps({k: v for k, v in d.items() if k != "views"})} if "views" in d else {}


PURGE = (("Demand_Signals", "ts", _demand_row), (TAB, "ts", _watch_row), ("Technique_Library", "ts", _technique), ("Outlier_Lab", "ts", _outlier),
         ("Trend_Brief", "week", _trend), ("Research_Brief", "observed_at", _brief), ("Premise_Bench", "added", _bench), ("Research_Agenda", "ts", _agenda),
         ("Candidates", "ts", _texts("how", "sources")), ("Memos", "created", _texts("subject", "body", "evidence")), ("Playbook", "added", _texts("source")),
         ("Owner_Briefs", "ts", _demand_score), ("Stories", "ts", _wish_views))


def cut(tab, row):
    """{column: new value} of what PURGE takes from this row, whatever its age; {} when it holds none of it."""
    rule = next((f for t, _d, f in PURGE if t == tab), None)
    return {k: v for k, v in (rule(row) if rule else {}).items() if str(row.get(k) or "") != v}


def _old(ts, now):
    t = parse_iso(str(ts or ""))
    w = re.match(r"^(\d{4})-W(\d{2})$", str(ts or ""))      # Trend_Brief has only its week: its Monday
    if w: t = dt.datetime.fromisocalendar(int(w[1]), int(w[2]), 1).replace(tzinfo=dt.timezone.utc)
    return t is None or now - t >= dt.timedelta(days=PURGE_AT)      # a date that cannot be read: its age cannot be shown under the limit


def purge(st=None, now=None):
    """A row PURGE_AT days old loses what PURGE names (a Small_Watch row stamped `purged` whatever its age), and so does the handle-to-id cell. A tab
    that cannot be done is logged and the others are still done. Returns the Small_Watch rows purged."""
    st = st or store(); now = now or now_utc(); n = 0
    for tab, date, _rule in PURGE:
        try:
            for r in st.rows(tab):
                ch = cut(tab, r)
                if not ch or not (r.get("purged") or _old(r.get(date), now)): continue
                if tab == TAB: ch["purged"] = iso(now)
                if st.update_where(tab, dict(r), ch) and tab == TAB: n += 1
        except Exception as e: log(f"the 21-day purge of {tab} failed: {scrub(e)[:100]}", "WARN")
    at = _cache().get("_at", "")      # the channel ids of the handles came from the API: looked up again (1 quota unit each) instead of kept
    if S("SMALL_WATCH_IDS") and _old(f"{at}T00:00:00Z", now): set_setting("SMALL_WATCH_IDS", "")
    if _growing(): _put("SMALL_WATCH_ADDED", {k: v for k, v in _pairs("SMALL_WATCH_ADDED").items() if not _past(v, PURGE_AT, now)})      # an added id YouTube did not give again for three weeks leaves (only the id and its two dates were ever kept)
    brief = _json(S("WA_BRIEF"))      # an owner brief left open: its demand score came from YouTube views
    if "demand" in brief and _old(brief.get("started"), now):
        set_setting("WA_BRIEF", json.dumps({k: v for k, v in brief.items() if k not in ("demand", "demand_for")}))
    return n


def recent(days=7, now=None, refs=False):
    """The hits filed in the last `days` days (by the Short's own age), most viewed first; purged rows never, nor a row of before 23 Dec 2026 under
    HIT_VIEWS; the references' (technique only) only with `refs` (the weekly scout)."""
    now = now or now_utc(); out = []
    for r in safe_rows(TAB):
        t = parse_iso(str(r.get("published") or ""))
        if r.get("purged") or not r.get("video_id") or not t or (now - t).total_seconds() > days * 86400 or (r.get("ring") == "reference" and not refs) or _num(r.get("views")) < HIT_VIEWS: continue
        out.append(r)
    return sorted(out, key=lambda r: -_num(r.get("views")))


def rising(now=None, n=2):
    """UPDATE 1 U2 (b): this week's hits of the small channels as the Short writers are offered them - "'<title>' (<views> views,
    <length> s)", at most `n`; never a title that names a tragedy or reads as an instruction to a model."""
    from whatifs.occasions import TRAGEDY
    from whatifs.org import palace as PAL
    out = []
    for r in recent(7, now):
        t = _clean(r.get("title"))[:90]
        if not t or TRAGEDY.search(t) or PAL.INJECT.search(t) or any(t in o for o in out): continue
        out.append(f"'{t}' ({_num(r.get('views')):,.0f} views, {int(float(r.get('length_s') or 0))} s)")
        if len(out) >= n: break
    return out


def scout_items(now=None, n=15):
    """UPDATE 1 U2 (c): what the weekly scout's model sees of the small channels - this week's hits, as the scout's other items."""
    return [{"small_channel_hit": True, "ring": r.get("ring"), "channel": r.get("channel"), "title": _clean(r.get("title")), "views": r.get("views"),
             "len_s": r.get("length_s"), "age_days": r.get("age_d")} for r in recent(7, now, refs=True)[:n]]
