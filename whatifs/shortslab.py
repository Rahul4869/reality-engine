"""Shorts Lab: the weekly list of winning Shorts for the owner to link to the full episode. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import statistics
from whatifs.core import S, log, store, now_utc, parse_iso, FAKE, scrub

def _shorts(days=7, now=None):
    """[(yt_id, posted_at, episode_id)] for reels (Episodes reel1..4) and hero/special Shorts posted in the last `days` days."""
    now = now or now_utc(); out = []
    for e in store().rows("Episodes"):
        t = parse_iso(e.get("slot_et"))
        if not t or (now - t).days > days or t > now: continue
        for k in ("reel1_yt", "reel2_yt", "reel3_yt", "reel4_yt"):
            v = str(e.get(k) or "")
            if v and not v.startswith("FAKE"): out.append((v, t, e.get("episode_id")))
    for r in store().rows("Specials"):
        if r.get("kind") == "setfilm": continue      # a long film is no Short
        t = parse_iso(r.get("ts")); v = str(r.get("yt_id") or "")
        if v and t and (now - t).days <= days and not v.startswith("FAKE"): out.append((v, t, r.get("id")))
    return out

def views_many(ids):
    """{id: public views} in one call per 50 ids (1 quota unit each call). {} in fake mode or on error."""
    if FAKE or not ids: return {}
    import requests
    from whatifs.publish import YT, gheaders
    out = {}
    for i in range(0, len(ids), 50):
        try:
            r = requests.get(YT + "videos", params={"part": "statistics", "id": ",".join(ids[i:i + 50])}, headers=gheaders(), timeout=30).json()
            for it in r.get("items", []): out[it["id"]] = int(it.get("statistics", {}).get("viewCount") or 0)
        except Exception as e: log(f"Shorts views not read: {scrub(e)[:80]}", "WARN")
    return out

def _names():
    """{Short id or yt id: its title} from tab Specials (the card names a Short by its title, never its id)."""
    out = {}
    for r in store().rows("Specials"):
        t = str(r.get("title") or "").strip()
        if t:
            for k in (r.get("id"), r.get("yt_id")):
                if k: out[str(k)] = t
    return out

def pairs(now=None):
    """Duet job 40 (G6): every public Short of the last 7 days with the long video to set as its Related video, oldest first: [{yt_id, key, name,
    url, how}]. `how`: "made from it" (the long video the Ladder row says was built from it, or the episode a reel was cut from), else "related"
    (growth.related_episode, when it found a scored video), else "newest" (the newest public long video); url "" when no long video is public."""
    from whatifs import growth as GR
    now = now or now_utc(); st = store(); eps = st.rows("Episodes"); an = st.rows("Analytics")
    built = {}
    for r in st.rows("Ladder"):
        if r.get("episode_id"):
            for k in (r.get("id"), r.get("yt_id")):
                if k: built[str(k)] = r["episode_id"]
    reels = {str(e.get(k)): e.get("episode_id") for e in eps for k in ("reel1_yt", "reel2_yt", "reel3_yt", "reel4_yt") if e.get(k)}
    scored = {a.get("episode_id") for a in an if _pos(a.get("score"))}
    names = _names(); out = []; longs = _longs(now)
    for yt, t, key in sorted(_shorts(7, now), key=lambda s: s[1]):
        ep = built.get(str(key)) or built.get(yt) or reels.get(yt)
        live = GR.related_episode([e for e in eps if ep and e.get("episode_id") == ep])       # the same "public" rule as growth: live, with an id, not killed
        how = "made from it"; own, newest = longs.get(str(key), ("", ""))
        if own: live = {"url": own}
        elif not live and newest: live = {"url": newest}; how = "newest"
        elif not live:
            live = GR.related_episode(eps, an); how = "related" if live and live["episode_id"] in scored else "newest"
        out.append({"yt_id": yt, "key": key, "name": names.get(str(key)) or names.get(yt) or f"Short of {key}", "url": (live or {}).get("url", ""), "how": how})
    return out

def _longs(now=None):
    """{Short id: (its own long film's link, the newest public long film's link)} for every story or scene Short, "" = none; a Short of another kind is not in it."""
    from whatifs import shown as SHOWN
    films = SHOWN.long_films(now)
    if not films: return {}
    url = {str(r.get("id")): f"https://youtu.be/{r['yt_id']}" for r, _t in films}; newest = f"https://youtu.be/{films[0][0]['yt_id']}"
    out = {}
    for r in store().rows("Specials"):
        film = SHOWN.scene_mark(r)[0]
        if r.get("kind") == "short" and (film or str(r.get("slate") or "").startswith("story:")): out[str(r.get("id"))] = (url.get(film, ""), newest)
    return out

def _pos(v):
    try: return float(v) > 0
    except (TypeError, ValueError): return False

def link_pack(now=None, views=None):
    """Create the weekly link card. LINK_PACK_ALL TRUE (Duet job 40): every public Short of the week with its long video; FALSE: the winners above
    the week's median views, at most SHORTS_LINK_MAX. Returns the list of Short ids listed."""
    if S("LINK_PACK_ALL", bool): return _link_all(now or now_utc())
    now = now or now_utc(); shorts = [s for s in _shorts(7, now) if (now - s[1]).total_seconds() >= 24 * 3600]
    if not shorts: return []
    v = views if views is not None else views_many([s[0] for s in shorts])
    vals = [v[s[0]] for s in shorts if s[0] in v]
    if len(vals) < 2: return []
    med = statistics.median(vals)
    winners = sorted([s for s in shorts if v.get(s[0], 0) > med], key=lambda s: -v.get(s[0], 0))[:S("SHORTS_LINK_MAX", int)]
    if not winners: return []
    from whatifs import notify as NT
    longs = _longs(now)
    links = "<br>".join(f"<a href='https://studio.youtube.com/video/{s[0]}/edit'>Short of {s[2]}</a> ({v[s[0]]} views) -> Related video = {longs.get(str(s[2]), ('',))[0] or 'the full episode'}" for s in winners)
    NT.send("linkpack", f"This week's winning Shorts: link each to its full episode (Studio, about 3 taps each):<br>{links}", [("Done", "LINKED")],
            tier="week", default="Shorts keep the description link and the comment", expires_h=24 * 6, dedupe_key=f"linkpack|{now:%G-W%V}")
    return [s[0] for s in winners]

def _link_all(now):
    """The card that names, for every public Short of the week, the long video to set as its Related video (one tap list; YouTube Help 14075157:
    Studio only, the API cannot set it). No card when no long video is public yet."""
    import html
    rows = [p for p in pairs(now) if p["url"]]
    if not rows: return []
    from whatifs import notify as NT
    word = {"made from it": "made from it", "related": "best related", "newest": "newest"}
    links = "<br>".join(f"<a href='https://studio.youtube.com/video/{p['yt_id']}/edit'>{html.escape(p['name'])}</a> -> Related video: "
                        f"<a href='{p['url']}'>{p['url']}</a> ({word[p['how']]})" for p in rows)
    NT.send("linkpack", f"This week's Shorts: set each one's Related video in Studio (open the Short, Related video, paste the link):<br>{links}", [("Done", "LINKED")],
            tier="week", default="Shorts keep the description link and the comment", expires_h=24 * 6, dedupe_key=f"linkpack|{now:%G-W%V}")
    return [p["yt_id"] for p in rows]

def weekly_count(now=None):
    return len(_shorts(7, now))

def allowed_today(now=None):
    """The 14-a-week ceiling (decision 6): False when the last 7 days already hold SHORTS_WEEKLY_CAP Shorts."""
    return weekly_count(now) < S("SHORTS_WEEKLY_CAP", int)
