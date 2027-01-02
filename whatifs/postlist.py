"""THE POST LIST: one strict list for every post of ours, read before its hour and again 2, 24 and 72 hours after it is public; what the code can make is made, what it cannot is named. See docs/CURRENT/SYSTEM.md."""
# JOB 110 (1 Jan 2027): after 10 January nobody looks at a post. wholefilm finished only the films put up by hand; a Short, a reel or a Facebook film that went out without its captions, its link to the
# long film, its playlist or its first comment stayed so for ever. Here every post has ONE list (LISTS, data), one row on tab Feature_Ledger (stage STAGE) a look, and one line for the dashboard
# (board): "whole", or what is missing and since when. YouTube's parts are finished by wholefilm.finish (description, tags, captions, playlist sent once and read back; title, cover, category and
# audience read and named, never changed). Instagram and Facebook have no call in publish.py that changes a post once it is out: their parts are read and named. The list adds NO hold; it never
# sends while paused, never mails and never messages; numbers are only copied from what lifetime and the day readings already keep. Switch POST_LIST_ON.
from __future__ import annotations
import datetime as dt, json, os

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store
from whatifs.release import DRIFT, FIXED, KEPT, REFUSED, WAITING

STAGE, FEATURE = "post_list", "post_list"
LOOKS_H = (2, 24, 72)          # hours after a post is public: each look once, a late run takes the newest that is due and never three at once
TRIES = 3                      # an empty part is sent at most so often in all, then it is named
AGE_MOST_D, TICK_MOST, LEFT_UNITS = 7, 3, 1200      # the first day it runs the channel's whole past would come due at once (one look may use 600 of YouTube's 10,000 free units a day): only posts of the last days, so many a tick, and never out of what the day's uploads need
NA = "N/A"                     # a part this post does not have (an own story has no long film; nobody speaks, so no captions)
LISTS = (                      # (kind, platform, its parts): the strict list of every kind of post
    ("yt_long", "youtube", ("title", "description", "cover", "captions", "playlist", "kids", "ai", "first_comment")),
    ("yt_short", "youtube", ("title", "description", "cover", "captions", "playlist", "kids", "ai", "film_link", "teaser", "first_comment")),
    ("ig_reel", "instagram", ("caption", "cover", "ai", "film_link")),
    ("fb_reel", "facebook", ("description", "film_link")),
    ("fb_long", "facebook", ("description",)),
)
OUTSIDE = ("YouTube: the end screen, the related video of a Short and pinning the first comment have no call in the API",
           "Instagram and Facebook: publish.py has no call that changes a caption, a cover or a label once a post is out",
           "Facebook: fb_read shows no cover and no AI answer, so neither can be read back")      # not on the list as faults: said once in the report
NAMES = {"youtube": "YouTube", "instagram": "Instagram", "facebook": "Facebook"}


def on(): return S("POST_LIST_ON", bool)


def parts_of(kind): return next(p for k, _pl, p in LISTS if k == kind)


def platform_of(kind): return next(pl for k, pl, _p in LISTS if k == kind)


def whole(rc):
    """(ok, [parts that are not as they should be], waiting): a post is whole only when every part of its list is there; a part the platform did not say is waiting, not missing."""
    left = [k for k, v in rc.items() if (v or [""])[0] not in (KEPT, FIXED, NA)]
    return not left, left, [k for k in left if rc[k][0] == WAITING]


# ------------------------------------------------------------------ which posts
def posts(rows=None):
    """[(key, kind, platform id, row)] of every post of ours that has an address on its platform."""
    rows = rows if rows is not None else store().rows("Specials"); out = []
    for r in rows:
        short = r.get("kind") == "short"
        for kind, col in ((("yt_short", "yt_id"), ("ig_reel", "ig"), ("fb_reel", "fb")) if short else (("yt_long", "yt_id"), ("fb_long", "fb"))):
            pid = str(r.get(col) or "").strip()
            if pid and not pid.startswith(("http", "drive:")) and " " not in pid: out.append((f"{kind}:{pid}", kind, pid, r))
    return out


def film_of(row):
    """The long film's YouTube id a Short leads to ("" = none: a Short of a story of its own has no long film and is never blamed for a missing link)."""
    if row.get("kind") != "short": return ""
    try:
        from whatifs import scenecut as SC
        return SC.long_of(row)
    except Exception: return ""


def _ledger(key=None):
    rows = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE]
    return [r for r in rows if r.get("episode_id") == key] if key else rows


def _ev(r):
    try: return json.loads(r.get("evidence") or "{}")
    except (TypeError, ValueError): return {}


def done_looks(key):
    """The looks of this post already on record ("before", 2, 24, 72)."""
    return [_ev(r).get("look") for r in _ledger(key)]


def due(public_at, done, now):
    """The look that is due now (2, 24 or 72), None = none: only the newest that is due, and only once; a look after a later one is never made."""
    if not public_at: return None
    age = (now - public_at).total_seconds() / 3600; had = [h for h in done if isinstance(h, (int, float))]
    ready = [h for h in LOOKS_H if age >= h and h not in had and h > max(had or [0])]
    return max(ready) if ready else None


def tries_of(key):
    """{part: how often it was sent}, summed over the post's rows."""
    out = {}
    for r in _ledger(key):
        for k, n in (_ev(r).get("sent") or {}).items(): out[k] = out.get(k, 0) + int(n or 0)
    return out


# ------------------------------------------------------------------ what is there, platform by platform
def _want(row, kind):
    """What the code would set on a YouTube post: its description and tags (release.texts), its category and its playlist (the name release and seo give it)."""
    from whatifs import release as REL, seo as SEO, formats as FMT
    try: yt = dict(REL.texts(row).get("youtube") or {}) if kind == "yt_short" else {}
    except Exception: yt = {}
    if kind == "yt_short": name = SEO.playlist(row)[0] if SEO.is_story(row) else (FMT.short_name(str(row.get("format") or "")) or "Shorts")
    else: name = SEO.LONG_LIST[0]
    return {"description": yt.get("description", ""), "tags": yt.get("tags") or [], "category": yt.get("category", ""), "playlist": name}


def _srt(row):
    """Our own caption file of the post, made now as release makes it ("" = none fits)."""
    from whatifs import seo as SEO
    if not str(row.get("script") or "").strip(): return ""
    os.makedirs(WORK, exist_ok=True)
    try: return SEO.captions(row, os.path.join(WORK, f"{row.get('id')}_postlist.srt")) or ""
    except Exception: return ""


def _comment(row):
    """True = the channel's first comment stands under it (ladder's own record by YouTube's comment id), None = it may still come (ladder sends it in its first hours), False = none."""
    from whatifs import ladder as LAD
    try: state = [a for a in json.loads(S("OWN_COMMENT_STATE") or "[]") if isinstance(a, dict)]
    except (TypeError, ValueError): state = []
    mine = [a for a in state if str(a.get("short")) == str(row.get("id"))]
    if any(a.get("cid") for a in mine): return True
    if any(int(a.get("tries") or 0) >= LAD.OWN_TRIES for a in mine): return False
    return None


def youtube(row, vid, kind, send=True, now=None):
    """{part: [state, words]} of one YouTube post: finished by wholefilm.finish where `send`, else only read."""
    from whatifs import publish as PUB, wholefilm as WF
    want = _want(row, kind); srt = _srt(row) if send else ""
    if send: rc = WF.finish(vid, want, srt)
    else:
        got = PUB.yt_read(vid)
        if not got: return {k: [WAITING, "YouTube did not show the post"] for k in parts_of(kind)}
        has = PUB.yt_has(vid, want["playlist"])
        rc = {"title": [KEPT, "never changed here"], "description": [KEPT, "was there"] if str(got.get("description") or "").strip() else [DRIFT, "empty"],
              "cover": {True: [KEPT, "was there"], None: [WAITING, "YouTube did not say whether it is there"]}.get(got.get("cover"), [DRIFT, "none of our own; left as it is"]),
              "kids": [DRIFT, "is set to made for kids; left as it is"] if got.get("kids") else [KEPT, "not made for kids"]}
        for k in ("captions", "playlist"): rc[k] = {True: [KEPT, "was there"], None: [WAITING, "YouTube did not say whether it is there"]}.get(has.get(k), [DRIFT, "not there"])
    if all(v[0] == WAITING for v in rc.values()): return {k: [WAITING, "YouTube did not show the post"] for k in parts_of(kind)}
    if rc.get("description", [""])[1] == "empty; left as it is": rc["description"] = [DRIFT, "empty, and the code has no words for it"]
    if not str(row.get("script") or "").strip(): rc["captions"] = [NA, "nobody speaks in it"]
    got = PUB.yt_read(vid) or {}
    from whatifs import release as REL
    wants = bool(REL.ai_answer(row))      # job 124 (4): the answer we give (a drawn film says no, on purpose) is what the label is held against, never a yes of its own
    rc["ai"] = ([WAITING, "YouTube did not say"] if got.get("ai") is None else [KEPT, "the AI answer is set"] if got.get("ai") is True and wants
                else [KEPT, "we answered no; YouTube shows a label of its own"] if got.get("ai") is True else [KEPT, "we answered no, as wanted"] if not wants else [DRIFT, "YouTube shows no AI answer"])
    if got.get("ai") is False and wants and send:      # the one call that makes it today (release repairs it so once), only where our answer is yes
        rc["ai"] = [FIXED, "set and read back"] if PUB.yt_set_label(vid, True) and (PUB.yt_read(vid) or {}).get("ai") is True else [DRIFT, "set, but YouTube still shows no AI answer"]
    c = _comment(row); rc["first_comment"] = [KEPT, "the channel's first comment stands"] if c else [WAITING, "the channel's comment job may still send it"] if c is None else [DRIFT, "no first comment after its tries"]
    if kind == "yt_short":
        film = film_of(row)
        if not film: rc["film_link"] = [NA, "a story of its own: there is no long film"]
        else: rc["film_link"] = [KEPT, "in its description"] if _named_film(got.get("description"), row, kind) else [KEPT, "in the channel's first comment"] if c else [DRIFT, "the long film is named nowhere under it"]
        if not S("SCENE_TEASER_ON", bool) or not film: rc["teaser"] = [NA, "no teaser is made for it"]
        else: rc["teaser"] = [KEPT, "its file ends on the film's teaser"] if ";tease=" in str(row.get("turns") or "") else [DRIFT, "its file has no teaser; a posted file is never changed"]
    return {k: rc.get(k, [WAITING, "not read"]) for k in parts_of(kind)}


def _named_film(text, row, kind="ig_reel"):
    """Do these words name the long film by the line seo writes in that place (READ3 2): on YouTube "Full film on @handle: <title>", on Facebook film_line's "Full film: <its page>" or
    "The full film is on YouTube: <title>", on Instagram the search line; its address (older texts) everywhere."""
    from whatifs import release as REL, scenecut as SC
    film = film_of(row); t = str(text or "")
    if not film: return False
    if film in t: return True
    title = next((" ".join(str(r.get("title") or "").split()) for r in store().rows("Specials") if str(r.get("yt_id") or "").strip() == film), "")
    if kind.startswith("yt_"): return bool(title) and any(m.group(0).endswith(f": {title}") for m in REL.FULL_LINE.finditer(t))
    if kind.startswith("fb_"): return bool(REL.FB_FILM_LINE.search(t)) or bool(title) and f"The full film is on YouTube: {title}" in t
    return SC.IG_LINE_PREFIX.strip() in t


def _ig_line_ours(row):
    """Does the caption seo writes for this Short carry the Instagram search line (it does on one scene in two)? None = it could not be read."""
    from whatifs import release as REL
    try: return bool(REL.IG_LINE.search(str(((REL.texts(row) or {}).get("instagram") or {}).get("caption") or "")))
    except Exception: return None


def meta(row, pid, kind):
    """{part: [state, words]} of one Instagram or Facebook post: read and named; nothing is sent."""
    from whatifs import publish as PUB
    ig = kind == "ig_reel"; got = PUB.ig_read(pid) if ig else PUB.fb_read(pid); name = NAMES[platform_of(kind)]
    if not got: return {k: [WAITING, f"{name} did not answer"] for k in parts_of(kind)}
    text = got.get("caption") if ig else got.get("description"); rc = {}
    rc["caption" if ig else "description"] = [KEPT, "was there"] if str(text or "").strip() else [DRIFT, "empty; it cannot be set from here"]
    if ig:
        rc["cover"] = [KEPT, "was there"] if got.get("cover") else [DRIFT, "no cover; it cannot be set from here"]
        rc["ai"] = [KEPT, "the AI answer is set"] if got.get("ai") else [DRIFT, "no AI answer; it cannot be set from here"]
    if "film_link" in parts_of(kind):
        rc["film_link"] = ([NA, "a story of its own: there is no long film"] if not film_of(row) else [KEPT, "the long film is named"] if _named_film(text, row, kind)
                           else [NA, "our own caption names no film here (the search line stands on one scene in two)"] if ig and _ig_line_ours(row) is False else [DRIFT, "the long film is named nowhere; it cannot be set from here"])
    return {k: rc[k] for k in parts_of(kind)}


# ------------------------------------------------------------------ the numbers it only copies
def numbers(row, kind, pid, public_at, h):
    """{"shown", "clicked", "stayed"} of a YouTube post from what the code keeps already (tab Reach: impressions and their click share, by day; tab Lifetime: of 100 who began, how many at second 3);
    "" = the platform has no number for it yet. Instagram and Facebook: nothing is kept, so nothing is copied."""
    out = {"shown": "", "clicked": "", "stayed": ""}
    if platform_of(kind) != "youtube" or not public_at: return out
    try:
        from whatifs import daytwo as D2
        imp, ctr = D2._reach_pair(pid, public_at, 0, max(0, int(h // 24)))
        if imp is not None: out["shown"] = round(imp)
        if ctr is not None: out["clicked"] = round(100 * ctr, 1)
    except Exception: pass
    try:
        from whatifs import lifetime as LIFE
        lr = next((r for r in store().rows(LIFE.TAB) if str(r.get("video_key")) == str(row.get("id"))), {})
        if str(lr.get("at3") or "").strip(): out["stayed"] = lr["at3"]
    except Exception: pass
    return out


# ------------------------------------------------------------------ the row and the line
def line(rc, since):
    """The dashboard's one line of a post: "whole", or what is missing and since when."""
    ok, left, waits = whole(rc)
    if ok: return "whole"
    gone = [k for k in left if k not in waits]
    return ("missing " + ", ".join(gone) + f" since {since}" if gone else "") + ("; " if gone and waits else "") + ("waiting for " + ", ".join(waits) if waits else "")


def _write(key, look, rc, sent, nums, since, now):
    ok, left, waits = whole(rc)
    status = "whole" if ok else "waiting" if left == waits else "open"
    ev = {"look": look, "parts": rc, "sent": sent, "numbers": nums, "line": line(rc, since), "since": since}
    store().append("Feature_Ledger", [{"ts": iso(now), "episode_id": key, "stage": STAGE, "feature": FEATURE, "status": status, "evidence": json.dumps(ev)[:4000], "promise": ""}])
    return ev


def board():
    """[(post, its newest line)] for the dashboard, newest first."""
    seen, out = set(), []
    for r in reversed(_ledger()):
        k = r.get("episode_id")
        if k in seen: continue
        seen.add(k); out.append((k, _ev(r).get("line") or r.get("status")))
    return out


SAYS = {"description": "its words", "caption": "its words", "captions": "its caption file", "playlist": "its playlist", "cover": "its own cover", "kids": "the answer about children", "ai": "the AI answer",
        "film_link": "the way to its long film", "teaser": "its film's teaser", "first_comment": "the first comment", "title": "its title"}


def board_line(now=None):
    """The dashboard's one line (dash, under the month's counts): are the posts of the last AGE_MOST_D days whole, and if not, what lacks where. "" = nothing was looked at."""
    if not on(): return ""
    now = now or now_utc(); names = {str(r.get("id")): str(r.get("title") or "") for r in store().rows("Specials")}; of = {k: str(r.get("id")) for k, _kd, _p, r in posts()}; new = {}
    for r in _ledger():
        if (t := parse_iso(r.get("ts"))) and now - t <= dt.timedelta(days=AGE_MOST_D) and _ev(r).get("look") != "before": new[r.get("episode_id")] = r
    if not new: return ""
    unread = [k for k, r in new.items() if _ev(r).get("look") == UNREAD]; new = {k: r for k, r in new.items() if k not in unread}      # job 124 (8): a post without an answer is not read back
    say = ""
    if unread:
        k = unread[-1]; say = (f" {len(unread)} could not be read: {NAMES[platform_of(k.partition(':')[0])]} did not answer for \"{names.get(of.get(k), '')[:60]}\"" + (" and others" if len(unread) > 1 else "") + "; asked again each day.")
    if not new: return f"Posts of the last {AGE_MOST_D} days:" + say
    bad = [(k, [p for p, v in (_ev(r).get("parts") or {}).items() if (v or [""])[0] not in (KEPT, FIXED, NA, WAITING)]) for k, r in new.items()]; bad = [(k, p) for k, p in bad if p]
    if not bad: return f"Posts of the last {AGE_MOST_D} days: {len(new)} read back, each has all its parts." + say
    k, p = bad[-1]; where = NAMES[platform_of(k.partition(":")[0])]
    return f"Posts of the last {AGE_MOST_D} days: {len(new)} read back, {len(bad)} lack something; the newest: \"{names.get(of.get(k), '')[:60]}\" on {where} lacks {', '.join(SAYS.get(x, x) for x in p)}." + say


# ------------------------------------------------------------------ before its hour, and after it is public
def before(row, now=None):
    """When a Short is given its hour (it waits for Publishing): its list read from its own record, and what the code can still make made (its caption file). No hold: a post is never kept back by this."""
    now = now or now_utc(); key = f"yt_short:{row.get('id')}"
    if "before" in done_looks(key): return None
    from whatifs import ladder as LAD
    want = _want(row, "yt_short"); film = film_of(row)
    rc = {"title": [KEPT, "written"] if str(row.get("title") or "").strip() else [DRIFT, "no title"],
          "description": [KEPT, "written"] if want["description"] else [DRIFT, "no words for it"],
          "cover": [KEPT, "kept"] if str(row.get("cover") or "").strip() else [DRIFT, "no cover of its own: YouTube will pick a frame"],
          "captions": [NA, "nobody speaks in it"] if not str(row.get("script") or "").strip() else [FIXED, "its caption file is made"] if _srt(row) else [DRIFT, "no timed lines fit its script"],
          "playlist": [KEPT, f"'{want['playlist']}'"] if want["playlist"] else [DRIFT, "no playlist"],
          "kids": [KEPT, "not made for kids (the upload says so)"], "ai": [KEPT, "the upload carries the AI answer"],
          "film_link": [NA, "a story of its own: there is no long film"] if not film else [KEPT, "its description names the long film"] if _named_film(want["description"], row, "yt_short") else [DRIFT, "its description does not name the long film"]}
    rc["teaser"] = [NA, "no teaser is made for it"] if not S("SCENE_TEASER_ON", bool) or not film else [KEPT, "its file ends on the teaser"] if ";tease=" in str(row.get("turns") or "") else [DRIFT, "its file has no teaser"]
    try: text = LAD.own_text(row, f"https://youtu.be/{film}" if film else "")
    except Exception: text = ""
    rc["first_comment"] = [KEPT, "ready"] if text else [DRIFT, "no words for a first comment"]
    return _write(key, "before", {k: rc[k] for k in parts_of("yt_short")}, {}, {}, iso(now), now)


def look(key, kind, pid, row, public_at, h, now=None, send=True):
    """One look at one public post: read what is there, send what is empty once (at most TRIES in all, never while paused), keep its numbers. Its evidence."""
    from whatifs import publish as PUB
    now = now or now_utc(); had = tries_of(key); more = send and all(had.get(k, 0) < TRIES for k in ("description", "captions", "playlist", "ai"))
    from whatifs import handback as HB
    if more and platform_of(kind) == "youtube" and (PUB.by_person(pid) or HB.hands_off()): more = False      # a film a person posted whole stays as it was posted (publish._hands_off), and QUIET1: every posted one: read and named only
    rc = youtube(row, pid, kind, send=more, now=now) if platform_of(kind) == "youtube" else meta(row, pid, kind)
    sent = {k: 1 for k, v in rc.items() if v[0] == FIXED or (more and v[1] in ("sent; YouTube does not show it yet", "still empty", "YouTube refused it", "set, but YouTube still shows no AI answer"))}
    for k, v in list(rc.items()):
        if v[0] not in (KEPT, FIXED, NA, WAITING) and had.get(k, 0) + sent.get(k, 0) >= TRIES: rc[k] = [v[0], f"{v[1]} (named: {TRIES} tries)"]
    since = next((_ev(r).get("since") for r in _ledger(key) if _ev(r).get("since")), iso(public_at or now))
    if unanswered(rc): return _write(key, UNREAD, rc, sent, {}, since, now)      # job 124 (8): no answer at all is no look: the look stays due, asked again the next day
    return _write(key, h, rc, sent, numbers(row, kind, pid, public_at, h), since, now)


UNREAD = "unread"      # job 124 (8): the look of a ledger row where the platform did not answer


def unanswered(rc):
    """Job 124 (8): did the platform give no answer at all (every part WAITING)?"""
    return bool(rc) and all((v or [""])[0] == WAITING for v in rc.values())


def unread_today(key, now):
    """Job 124 (8): was this post asked within the last day without an answer? Then it is asked again only the next day (for AGE_MOST_D days after it went public, as every look)."""
    rows = _ledger(key); last = rows[-1] if rows else None
    t = parse_iso((last or {}).get("ts"))
    return bool(last and _ev(last).get("look") == UNREAD and t and now - t < dt.timedelta(hours=24))


def _units_left(now):
    """Is there room in YouTube's free day for one more look, beside what the day's uploads need (drift's own count)?"""
    from whatifs import drift as DR
    return not S("YT_QUOTA_ON", bool) or (DR.yt_allowed("main", now) and DR.yt_left("main", now) - S("YT_QUOTA_RESERVE", int) >= LEFT_UNITS)


def tick(now=None):
    """Every tick that is not paused (manage): a Short waiting for its hour gets its list read once; a public post gets its due look. Never raises. Returns how many posts were looked at."""
    if not on(): return 0
    from whatifs.manage import paused
    if paused(): return 0
    now = now or now_utc(); n = seen = 0
    try:
        from whatifs import publish as PUB, release as REL, shown as SHOWN
        rows = store().rows("Specials"); hours = SHOWN.public_hours([r for r in rows if r.get("status") == "POSTED"], now)
        for r in rows:
            if r.get("kind") == "short" and r.get("status") != "POSTED" and REL.records(str(r.get("id"))):
                try:
                    if before(r, now): n += 1
                except Exception as x: log(f"post list: {r.get('id')} was not read before its hour ({scrub(x)[:100]})", "WARN")
        for key, kind, pid, r in posts(rows):
            t = hours.get(str(r.get("id")))
            if not t or t > now: continue
            if now - t > dt.timedelta(days=AGE_MOST_D) or (platform_of(kind) == "youtube" and PUB.old_channel_film(r)): continue
            h = due(t, done_looks(key), now)
            if h is None or unread_today(key, now): continue
            if seen >= TICK_MOST or (platform_of(kind) == "youtube" and not _units_left(now)): continue      # the next tick takes it
            seen += 1
            try: look(key, kind, pid, r, t, h, now); n += 1
            except Exception as x:
                log(f"post list: {key} was not looked at ({type(x).__name__}: {scrub(x)[:100]})", "WARN")
                _write(key, UNREAD, {k: [WAITING, "the look broke: asked again the next day"] for k in parts_of(kind)}, {}, {}, iso(t), now)      # job 115 (6): it takes no place of the next ticks
    except Exception as x: log(f"post list skipped: {scrub(x)[:160]}", "WARN")
    return n
