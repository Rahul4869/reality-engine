"""Shown to nobody, found the same day: two hours after a film went public one ordered list is asked of YouTube's own answer, and the first films of a new channel wait for each other. See docs/CURRENT/SYSTEM.md."""
# Row B8 (24 Dec 2026). storycold.py hears it from YouTube Analytics, three films and two to three days late; here the live answer of videos.list is asked, for all films that are due in ONE call (one unit of the
# day's 10,000). What the pipeline may mend it mends, a cause that needs him is one card, a film that is merely not shown yet is none. Not here because no free call says it: a copyright claim that blocks nothing.
from __future__ import annotations
import datetime as dt, json
from whatifs import core, lifetime as LIFE
from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, scrub, set_setting, store

AFTER_H, AGAIN_H, STUCK_H, LAST_D = 2, 5, 12, 7      # hours after which a film is looked at first, and again while it is not shown or has a fault; hours YouTube may take to process it; days after which nobody asks any more
UNITS_DAY = 9                                       # the most units a day (UTC) for all of it; a film opened by the pipeline costs its own 50 beside them, once in its life
FIRST_N, SHOWN_N, WAIT_H = 3, 20, 48                 # may_follow: the first films of a channel, the public views from which a film was shown (STORY_NEVER_UNDER's line), the hours the next one waits at most
STUDIO = "https://studio.youtube.com/video/{}/edit"
SAYS_YES = "it says yes to YouTube's question about AI, which is meant for films that look real, and this one is drawn. Open {}, Altered content, and choose No."
PARTS = ("snippet,status,contentDetails,statistics,fileDetails", "snippet,status,contentDetails,statistics")      # the last part of the first is for a film's owner alone

def on(): return S("SHOWN_LOOK_ON", bool) and bool(parse_iso(S("JUDGE_FROM")))      # JUDGE_FROM empty: nobody knows yet which films are this channel's

def films(now):
    """[(our id, YouTube's id, when it went public, "short" or "long")] of what is public on this channel (since cell JUDGE_FROM), oldest first; a film put up by hand stands there as soon as its row has its address."""
    out = [(str(k), str(y), parse_iso(p), kind) for k, y, p, kind in LIFE._public()]
    return sorted((f for f in out if f[2] and f[2] <= now and not LIFE.old(f[2])), key=lambda f: f[2])

def scene_mark(row):
    """THE ONE READER of a scene Short's mark (a Short cut from a scene of a long film): (the id of its long film, which scene), ("", "") for every other row. The mark stands in the row's `turns`
    cell, where a row already says what it is: "story_scene_of=<id of the long film>;story_scene=<which scene>"."""
    got = dict(p.split("=", 1) for p in str((row or {}).get("turns") or "").split(";") if "=" in p)
    return got.get("story_scene_of", "").strip(), got.get("story_scene", "").strip()

def story_film(row):
    """Row 44, THE ONE MARK of our story films for the guards against posting a story twice: a story Short (slate story:) or a scene Short (scene_mark). A long film is none: it and its scene Shorts are no copies."""
    from whatifs import storyshort as STY
    return bool(STY.told(row) or scene_mark(row)[0])

def public_hours(rows, now=None):
    """Publication times by film id, from one read of each publication tab."""
    from whatifs import comicfilm as CF, hdgate as HG, publish as PUB
    if not rows: return {}
    now, st = now or now_utc(), store()
    waits, uploads = {}, {}
    for w in st.rows(HG.TAB):
        waits.setdefault(str(w.get("vid")), w)
    for u in st.rows(PUB.LEDGER):
        uploads.setdefault(str(u.get("yt_id")), u.get("public_at") or u.get("ts"))
    hours = CF.hours()
    out = {}
    for r in rows:
        fid, vid = str(r.get("id")), str(r.get("yt_id"))
        if r.get("status") == CF.PAUSE_HELD: continue      # M9c: held by a pause = not public
        w = waits.get(vid) or {}
        at = parse_iso(hours.get(fid))
        if w and w.get("state") not in (HG.PUBLIC, HG.CAP) or at and at > now: continue
        out[fid] = parse_iso(w.get("public_at")) or at or parse_iso(uploads.get(vid)) or parse_iso(r.get("ts"))
    return out


def public_hour(r, now=None):
    """The HD gate's own note, the slot, the first public sighting, or the row's hour. None when still waiting."""
    return public_hours([r], now).get(str(r.get("id")))


def long_films(now=None):
    """[(row of tab Specials, when it went public)] of every public long film (kind "setfilm"), newest first: POSTED with its address; one the HD gate still holds private is not public."""
    now = now or now_utc()
    rows = [r for r in store().rows("Specials") if r.get("kind") == "setfilm" and r.get("status") == "POSTED" and str(r.get("yt_id") or "").strip()]
    hours = public_hours(rows, now)
    return sorted(((r, t) for r in rows if (t := hours.get(str(r.get("id")))) and t <= now), key=lambda x: x[1], reverse=True)


def _told():
    try: v = json.loads(S("SHOWN_LOOKED") or "{}")
    except ValueError: v = {}
    v = v if isinstance(v, dict) else {}; return dict({"day": "", "units": 0, "at": ""}, **dict(v, films=v.get("films") or {}))

def _keep(v): set_setting("SHOWN_LOOKED", json.dumps(dict(v, films=dict(sorted(v["films"].items(), key=lambda x: x[1].get("at", ""))[-40:])), separators=(",", ":")))

# ------------------------------------------------------------------ what YouTube says
def _offline(v):
    from whatifs import publish as PUB
    got = PUB.yt_read(v); more = PUB._fault("youtube", "video", {}).get(v) or {}
    return {"id": v, "snippet": {"title": got["title"]}, "status": {"privacyStatus": got["privacy"], "uploadStatus": "processed" if got["processed"] else "uploaded"}, "statistics": {"viewCount": str((PUB.yt_stats([v]).get(v) or {}).get("views") or 0)}, **more} if got else None

def _ask(ids):
    """{YouTube's id: its videos.list item} in one call for at most 50 films, None = no answer. One film that is not this key's own makes YouTube refuse the owner's part (403): asked again without it."""
    from whatifs import publish as PUB
    if core.FAKE: return {v: x for v in ids for x in [_offline(v)] if x}
    try:
        for part in PARTS:
            r = PUB.requests.get(PUB.YT + "videos", params={"part": part, "id": ",".join(ids), "maxResults": 50}, headers=PUB.gheaders(), timeout=30)
            if r.status_code != 403: break
        if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
        return {str(i["id"]): i for i in (r.json() or {}).get("items") or []}
    except Exception as e: log(f"shown: YouTube was not asked about our newest films ({scrub(e)[:120]}): asked again", "WARN"); return None

def _held(vid):
    """Did the gate refuse to open it (made for kids)? Its card is out already, and nobody can see it."""
    from whatifs import hdgate as HG
    return (HG.row(vid) or {}).get("state") == HG.BLOCKED

def _was_public(vid):
    """JOB K33 c: did this channel already have it public (the HD gate's row, the upload ledger)? Then somebody closed it since, and it stays closed."""
    from whatifs import hdgate as HG, publish as PUB
    return (HG.row(vid) or {}).get("state") in (HG.PUBLIC, HG.CAP) or any(str(r.get("yt_id")) == vid and r.get("public_at") for r in safe_rows(PUB.LEDGER))

# ------------------------------------------------------------------ the ordered list: each point returns (word, card kind, card key, what he reads); a word alone = nothing of his
def _public(f, x, now):
    """1. Public? A film nobody ever saw is opened by the one door (hdgate.go_public: the film judge's pass for this cut, nothing of his against it), never in a pause. One that had viewers was closed by somebody: it stays."""
    from whatifs import hdgate as HG
    from whatifs.manage import paused
    st = x.get("status") or {}; pv = st.get("privacyStatus"); vid = f[1]
    if pv == "public": return None
    from whatifs import reachhelps as REACH
    if REACH.waking(vid): return ("later",)      # private for a few minutes by the wake, which brings it back itself
    if (parse_iso(st.get("publishAt")) or now) > now or HG.row(vid) and HG.row(vid).get("state") == HG.WAITING: return ("timed",)      # its own hour is still to come, or the HD gate has it in hand
    if _held(vid): return ("held",)
    if _views(x) > 0 or _was_public(vid): return "closed", "film_changed", f"film_changed|{vid}|private", f"it was public and is {pv} now. Look at it in Studio: {STUDIO.format(vid)}"
    if paused(): return ("later",)
    ok, note = HG.go_public(vid, now)
    if ok: log(f"shown: {f[0]} stood {pv} on YouTube {(now - f[2]).total_seconds() / 3600:.0f} h after it was sent: it is public now", "WARN", f[0]); return ("opened",)
    if note in ("not read", "not set") or note.endswith("the lock"): return ("later",)      # the lock has an alarm of its own
    log(f"shown: {f[0]} is {pv} and is not opened: {note}", "WARN", f[0])
    return "closed", "film_changed", f"film_changed|{vid}|notpublic", f"it is not public ({pv}), so nobody can be shown it, and the pipeline may not open it by itself. If it is meant to be out: open {STUDIO.format(vid)}, Visibility, Public."

def _processed(f, x, now):
    """2. Processed?"""
    s = (x.get("status") or {}).get("uploadStatus"); vid = f[1]
    if s == "failed": return "failed", "film_changed", f"film_changed|{vid}|processing", f"YouTube could not process it ({(x.get('status') or {}).get('failureReason') or 'no reason given'}), so nobody can be shown it. You can delete it in Studio: {STUDIO.format(vid)}"
    if s != "uploaded": return None
    if now - f[2] < dt.timedelta(hours=STUCK_H): return ("processing",)
    return "processing", "film_changed", f"film_changed|{vid}|processing", f"YouTube is still processing it after {(now - f[2]).total_seconds() / 3600:.0f} hours, so nobody can be shown it. Look at it in Studio: {STUDIO.format(vid)}. This card leaves by itself once YouTube is done."

def _limited(f, x, now):
    """3. Restricted: for adults only, closed in countries, made for kids?"""
    st, cd = x.get("status") or {}, x.get("contentDetails") or {}; vid = f[1]; reg = cd.get("regionRestriction") or {}; n = len(reg.get("blocked") or reg.get("allowed") or []); many = f"{n} countr{'y' if n == 1 else 'ies'}"
    how = ("YouTube shows it only to signed-in adults now, so almost nobody is offered it" if (cd.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted" else
           f"YouTube blocks it in {many} now" if reg.get("blocked") else f"YouTube shows it only in {many} now" if "allowed" in reg else "")
    if how: return "limited", "film_changed", f"film_changed|{vid}|limited", f"{how}. Why, and the button to appeal: {STUDIO.format(vid)}"
    if st.get("madeForKids") or st.get("selfDeclaredMadeForKids"): return "kids", "kids_flag", f"kids|{vid}", f"YouTube holds it for made for kids, so it is shown to far fewer people and takes no comments. Open {STUDIO.format(vid)}, Audience, and choose No, it's not made for kids."
    return None

def _short(f, x, now):
    """4. A Short: upright (or square), three minutes at most?"""
    from whatifs import formats as FMT, publish as PUB
    if f[3] != "short": return None
    sec = PUB.iso_seconds((x.get("contentDetails") or {}).get("duration")) or 0; v = ((x.get("fileDetails") or {}).get("videoStreams") or [{}])[0]; w, h = int(v.get("widthPixels") or 0), int(v.get("heightPixels") or 0)
    why = f"YouTube reads it as {sec:.0f} seconds, over the {FMT.PLATFORM_MAX_S:.0f} a Short may run" if sec > FMT.PLATFORM_MAX_S else f"its file is not upright ({w} wide, {h} high)" if w > h else ""
    return ("no short", "short_shape", f"short_shape|{f[1]}", f"it does not show as a Short: {why}. It stays up as it is: {STUDIO.format(f[1])}") if why else None

def _answers(f, x, known):
    """4b. Row L52: is the AI question answered as the film is, and can people comment? A public film is read here, never written to: it may be one a person put up whole."""
    from whatifs import publish as PUB, release as REL
    vid = f[1]
    if (x.get("status") or {}).get("containsSyntheticMedia") is True and REL.drawn_id(f[0]):
        return "answer", "film_changed", f"film_changed|{vid}|answer", SAYS_YES.format(STUDIO.format(vid))
    if "commentCount" in (x.get("statistics") or {}): return None      # YouTube leaves the number out when they are off: only then is it asked
    known["cost"] += 1
    if PUB.yt_comments_off(vid): return "comments", "film_changed", f"film_changed|{vid}|comments", f"its comments are off, so nobody can answer it. Open {STUDIO.format(vid)}, Comments, and choose On."
    return None

def _twice(f, x, known, got):
    """5. The same file or title public before on this channel? The file by the upload ledger; the title once in a film's life by the channel's own list (two units): a copy put up by hand stands in no record of ours.
    A title that another recorded film of ours has is no card: storycold.new_title gives this one another after two days."""
    from whatifs import publish as PUB
    vid = f[1]; led = safe_rows(PUB.LEDGER); sha = next((r.get("file_sha") for r in led if str(r.get("yt_id")) == vid), ""); other = known["twin"]
    if other and ((got.get(other) or {}).get("status") or {}).get("privacyStatus") != "public": return None      # one of the two is gone: asked in the same call as the film itself
    if sha and not other: other = next((str(r["yt_id"]) for r in led if r.get("file_sha") == sha and str(r.get("yt_id")) != vid and r.get("public_at") and not LIFE.old(r["public_at"])), "")
    if not other and not known["title"]:
        known.update(title=1, cost=2)
        try: other = PUB.unheld((x.get("snippet") or {}).get("title"), parse_iso(S("JUDGE_FROM")))[0]
        except Exception as e: log(f"shown: the channel's own list was not read for {f[0]} ({scrub(e)[:100]})", "WARN")
    if not other or other == vid: return None
    known["twin"] = other; return "twice", "film_changed", f"film_changed|{vid}|twice", f"the same film stands on the channel twice, and YouTube shows a copy to almost nobody: https://youtu.be/{other} and https://youtu.be/{vid}. Open them and delete the one with fewer views in Studio."

def _views(x): return int(LIFE._n((x.get("statistics") or {}).get("viewCount")))

def _gone(f, x, now):
    """Before the list: a film YouTube refused or does not know any more is the watch book's (org/risk.py: its card, its lock), told now and not at tomorrow's daily look; what it cannot say of a channel's only film is said here."""
    s = ((x or {}).get("status") or {}).get("uploadStatus"); vid = f[1]
    if x and s not in ("rejected", "deleted"): return None
    from whatifs.org import risk as RISK
    RISK.run(now, only=("platform_flag",))
    if any(str(r.get("dedupe_key")) in (f"risk_gone|{vid}", f"risk_lock|{vid}") for r in safe_rows("Owner_Actions")): return ("gone",)
    return "gone", "film_changed", f"film_changed|{vid}|gone", f"it is gone from YouTube. If you did not delete it yourself, look in Studio and in the channel's mail for the reason: {STUDIO.format(vid)}"

def _first_no(f, x, now, known, got):
    for point in (_gone, _public, _processed, _limited, _short):
        said = point(f, x, now)
        if said: return said
    said = _answers(f, x, known)
    if said: return said
    if _views(x) >= SHOWN_N: return ("shown",)
    return _twice(f, x, known, got) or ("waits",)      # 6. nothing is wrong with it: YouTube has not shown it yet, which says nothing of the film and is no card

def claim(vid, when, title="", now=None):
    """27 Dec 2026: a copyright claim found on a film (Studio shows it; no free call reads it): one card of kind film_changed with the dispute's last day worked out."""
    from whatifs import lastday as LD
    return LD.send_claim(vid, when, title=title, now=now)

def _card(f, x, kind, key, text, now):
    """One card a cause and film for ever, whoever told it first. What the watch book would find too is written down as known there."""
    from whatifs import notify as NT
    if any(r.get("dedupe_key") == key for r in safe_rows("Owner_Actions")): return
    name = " ".join(str(((x or {}).get("snippet") or {}).get("title") or next((r.get("title") for r in safe_rows("Specials") if str(r.get("id")) == f[0]), "") or f[0]).split())[:80]
    said = f"\"{name}\": {text}"
    if kind == "kids_flag": NT.send("kids_flag", said, tier="now", default="nothing changes: the other films go on", expires_h=24 * 7, dedupe_key=key)
    else: NT.send("film_changed", said, [("Seen", "SEEN")], tier="now", default="nothing changes: the other films go on", expires_h=24 * 7, dedupe_key=key)
    what = key.rsplit("|", 1)[1]
    if what in ("private", "limited"):
        from whatifs.org import risk as RISK
        store().append("Decisions", [RISK._row({"id": "platform_flag"}, {"point": f[1], "kind": what, "numbers": {"vid": f[1]}}, "watch", f"{name}: {text}", now)])

def look(now=None):
    """The tick, paused or not: every film public for AFTER_H hours, once; again every AGAIN_H hours while it is not shown or has a fault, LAST_D days long. Returns how many films were looked at."""
    if not on(): return 0
    from whatifs import notify as NT
    now = now or now_utc(); told = _told(); seen = told["films"]
    due = [f for f in films(now) if dt.timedelta(hours=AFTER_H) <= now - f[2] <= dt.timedelta(days=LAST_D) and (seen.get(f[1]) or {}).get("say") != "shown"][-50:]
    if told["day"] != iso(now)[:10]: told.update(day=iso(now)[:10], units=0)
    wait = 1 if any(f[1] not in seen for f in due) else AGAIN_H; last = parse_iso(told["at"])
    if not due or told["units"] >= UNITS_DAY or last and now - last < dt.timedelta(hours=wait): return 0
    told.update(at=iso(now), units=told["units"] + 1); _keep(told); got = _ask(list(dict.fromkeys([f[1] for f in due] + [t for f in due for t in [(seen.get(f[1]) or {}).get("twin")] if t]))[:50])      # counted before it is asked: a job that dies here does not ask at every tick
    if got is None: return 0
    for f in due:
        was = seen.get(f[1]) or {}; known = {"title": was.get("title", 0), "twin": was.get("twin", ""), "cost": 0}; x = got.get(f[1])
        try: say, *card = _first_no(f, x, now, known, got)
        except Exception as e: log(f"shown: {f[0]} was not looked at to the end ({type(e).__name__}: {scrub(e)[:120]})", "WARN", f[0]); continue
        if was.get("card") and (not card or card[1] != was["card"]): NT.close_key(was["card"], "it is mended")
        if card: _card(f, x, *card, now)
        told["units"] += known["cost"]; seen[f[1]] = {"at": iso(now), "say": say, "views": _views(x or {}), "title": known["title"], "twin": known["twin"], "card": card[1] if card else ""}
        if say != was.get("say"): log(f"shown: {f[0]}, public for {(now - f[2]).total_seconds() / 3600:.0f} h: {say}, {_views(x or {})} views", "INFO", f[0])
    _keep(told); return len(due)

COPIES_H = 6      # hours between two looks for a second copy (two units each)
def copies(now=None):
    """NO FILM TWICE (24 Dec 2026): YouTube holds copies back. A video on the channel that no record knows and that bears the title of a film of ours that is up already, or two of them while it is on its way, is ONE card a video;
    nothing here opens or deletes one, and its card leaves once it is gone. Returns how many stand there. Asked by the tick, paused or not."""
    from whatifs import handback as HB
    if not S("SHOWN_LOOK_ON", bool) or not HB.by_hand(): return 0
    from whatifs import notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH, storyshort as STY
    now = now or now_utc(); told = _told(); last = parse_iso(told.get("copies"))
    if last and now - last < dt.timedelta(hours=COPIES_H): return 0
    told["copies"] = iso(now); _keep(told)
    try: new = PUB.unheld_new(parse_iso(S("JUDGE_FROM")))
    except Exception as e: log(f"shown: the channel's own list was not read for second copies ({scrub(e)[:100]})", "WARN"); return 0
    found = {}; recs = [r for r in safe_rows(REL.TAB) if r.get("platform") == "youtube"]
    for r in safe_rows("Specials") if new else ():
        if not r.get("made") or not story_film(r) or r.get("status") == SH.HAND_WAITS: continue
        mine = [x for x in recs if str(x.get("id")) == str(r["id"])]; one = DOOR.hand_vid(r["id"]); names = {PUB.plain(SH._hand_title(r))} | {PUB.plain((REL._js(x.get("sent"), {}).get("snippet") or {}).get("title") or "") for x in mine}
        ids = [(v, t) for v, t, _at in new if v != one and PUB.plain(t) and PUB.plain(t) in names]
        if ids and (one or r.get("yt_id") or any(x.get("native_id") for x in mine) or len(ids) > 1): found.update({v: (r["id"], t) for v, t in ids})
    for v, (sid, t) in found.items():
        _card((sid, v), {"snippet": {"title": t}}, "film_changed", f"film_changed|{v}|copy", f"another copy of this film lies on the channel, and YouTube shows a film that is there twice to fewer people. The pipeline neither opens nor deletes it. Delete it in Studio: {STUDIO.format(v)}", now)
    for c in safe_rows("Owner_Actions"):
        k = str(c.get("dedupe_key") or "")
        if k.endswith("|copy") and c.get("status") in ("OPEN", "QUEUED") and k.split("|")[1] not in found: NT.close_key(k, "the copy is gone")
    return len(found)

# ------------------------------------------------------------------ the first films of a new channel
def may_follow(now=None):
    """(may the next film go out, why not). Asked by release._release for a story of which nothing is out yet: after each of the first FIRST_N films of this channel the next one waits until YouTube showed the one before to
    SHOWN_N people, or WAIT_H hours are over. No call of its own: the count of look(), or a higher one that stands on another tab. What cannot be read holds nothing."""
    try:
        if not on() or not S("STORY_ON", bool) or not S("LOW_VIEWS_SLOW_ON", bool): return True, ""
        now = now or now_utc(); out = [f for f in films(now) if f[3] == "short" and not _held(f[1])]      # row 68: a long film with few views holds no reel back
        if not out or len(out) > FIRST_N or now - out[-1][2] >= dt.timedelta(hours=WAIT_H): return True, ""
        vid = out[-1][1]; n = int(max([LIFE._n((_told()["films"].get(vid) or {}).get("views"))] + [LIFE._n(r.get(k)) for r in safe_rows("Monitor48") if str(r.get("yt_id")) == vid for k in ("v24", "v48")]
                                      + [LIFE.counted(r) for r in safe_rows(LIFE.TAB) if str(r.get("yt_id")) == vid]))
        return (True, "") if n >= SHOWN_N else (False, f"the film before it has {n} views so far: the first films of a new channel wait for each other, {WAIT_H} hours at most")
    except Exception as e: log(f"shown: whether the film before was shown was not read ({scrub(e)[:120]}): nothing is held up", "WARN"); return True, ""
