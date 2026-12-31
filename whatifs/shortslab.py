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
        if r.get("kind") in ("setfilm", "making"): continue      # a long film is no Short, nor is the making-of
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

STUDIO_DAYS = 21
STUDIO_MAX = 5

def _ascii(text):
    return " ".join(str(text or "").encode("ascii", "ignore").decode("ascii").split())

def _life_map(st):
    try:
        return {str(r.get("yt_id")): r for r in st.rows("Lifetime") if r.get("yt_id")}
    except Exception:
        return {}

def _short_rank(yt, posted_at, life_by_yt, views, now):
    """(tier, score, ts): rising Shorts first (tier 3), long end screens (tier 2), other Shorts (tier 1), community post (tier 0)."""
    import json
    from whatifs import lifetime as LIFE
    r = life_by_yt.get(yt) or {}
    v = int(views.get(yt) or 0)
    try:
        lv = int(LIFE.counted(r)) if r else 0
    except Exception:
        lv = 0
    best_v = max(v, lv)
    rising = str(r.get("state") or "") == "growing"
    recent = best_v
    if not rising and r.get("days"):
        try:
            ds = sorted(json.loads(r.get("days") or "[]"), key=lambda d: d[0])
            if len(ds) >= 2:
                prev = sum(float(d[1]) for d in ds[:-1]) / max(1, len(ds) - 1)
                last = float(ds[-1][1])
                if last >= 50 and last > 1.5 * prev:
                    rising = True
                recent = int(last)
        except Exception:
            pass
    age_d = (now - posted_at).total_seconds() / 86400 if posted_at else STUDIO_DAYS
    if not rising and best_v >= 500 and age_d <= 7:
        rising = True
    ts = posted_at.timestamp() if posted_at else 0.0
    return (3 if rising else 1, recent if rising else best_v, ts)

def _url_titles(st, now):
    """{youtu.be URL: title} for public Episodes and Specials long films."""
    from whatifs import shown as SHOWN
    out = {}
    for e in st.rows("Episodes"):
        if e.get("yt_id"):
            out[f"https://youtu.be/{e['yt_id']}"] = _ascii(e.get("title") or e.get("episode_id") or "the long video")
    for r, _t in SHOWN.long_films(now):
        out[f"https://youtu.be/{r['yt_id']}"] = _ascii(r.get("title") or r.get("id") or "the long film")
    return out

def _done_sets(st, week_key):
    """(done_ids, hit_ids, community_done): items already answered or already given a hit card (never two cards about the same thing)."""
    import re
    done_ids, hit_ids, comm_done = set(), set(), False
    vid_rx = re.compile(r"studio\.youtube\.com/video/([\w-]+)/edit")
    for r in st.rows("Owner_Actions"):
        key = str(r.get("dedupe_key") or "")
        status = str(r.get("status") or "").upper()
        ans = str(r.get("answer") or "").upper()
        ch = str(r.get("channel") or "").lower()
        answered = status == "ANSWERED" and ch not in ("self", "clock") and (ans in ("LINKED", "DONE", "OK", "") or ans.startswith("NATIVETEST "))
        if key.startswith("linkpack|hit|"):
            hit_ids.add(key[len("linkpack|hit|"):])
        elif key.startswith("end_screen|") and answered:
            done_ids.add(key[len("end_screen|"):])
        elif key.startswith("linkpack|film|") and answered:
            done_ids.add(key[len("linkpack|film|"):])
        elif r.get("kind") == "linkpack" and key.startswith("linkpack|20") and answered:
            txt = str(r.get("text") or "")
            for vid in vid_rx.findall(txt):
                done_ids.add(vid)
            if key == week_key and "community tab" in txt.lower():
                comm_done = True
    return done_ids, hit_ids, comm_done

def pairs(now=None, days=7):
    """Duet job 40 (G6): every public Short of the last `days` days with the long video to set as its Related video, oldest first: [{yt_id, key, name,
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
    for yt, t, key in sorted(_shorts(days, now), key=lambda s: s[1]):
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
    """Create the weekly Studio card. LINK_PACK_ALL TRUE: one short weekly list of Studio-only tasks (Short Related video, long film end screen,
    Community tab post), at most 5 lines, rising Shorts first, items done or older than 21 days dropped. FALSE: the older winners-only rule."""
    if S("LINK_PACK_ALL", bool): return _link_all(now or now_utc(), views=views)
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
    links = "<br>".join(f"<a href='https://studio.youtube.com/video/{s[0]}/edit'>Short of {s[2]}</a> ({v[s[0]]} views) -> Related video = {longs.get(str(s[2]), ('',))[0] or 'the long film'}" for s in winners)
    NT.send("linkpack", f"This week's winning Shorts: link each to its long film (Studio, about 3 taps each):<br>{links}", [("Done", "LINKED")],
            tier="week", default="Shorts keep the description link and the comment", expires_h=24 * 6, dedupe_key=f"linkpack|{now:%G-W%V}")
    return [s[0] for s in winners]

def _link_all(now, views=None):
    """ONE short weekly list of things only YouTube Studio can do: Related video on Shorts, end screens on long films, and the Community tab post.
    At most 5 lines, most viewers first (rising Shorts before old ones), each line one link and one plain sentence; done or older than 21 days leaves by itself."""
    from whatifs import digests as DG, notify as NT, shown as SHOWN
    st = store(); week_key = f"linkpack|{now:%G-W%V}"
    done_ids, hit_ids, comm_done = _done_sets(st, week_key)
    life_by_yt = _life_map(st); posted = {s[0]: s[1] for s in _shorts(STUDIO_DAYS, now)}
    vmap = views if views is not None else {}
    titles = _url_titles(st, now)
    items = []; seen = set()

    # 1. Related video on Shorts (public in last 21 days, not done, not already given a hit_lead card)
    for p in pairs(now, days=STUDIO_DAYS):
        yt = str(p["yt_id"])
        if not p["url"] or not yt or yt in done_ids or yt in hit_ids or f"related|{yt}" in seen:
            continue
        t = posted.get(yt)
        if t and (now - t).total_seconds() > STUDIO_DAYS * 86400:
            continue
        seen.add(f"related|{yt}")
        target = _ascii(titles.get(p["url"]) or "the long film")
        name = _ascii(p["name"] or yt)
        rank = _short_rank(yt, t, life_by_yt, vmap, now)
        items.append((rank, yt, f"https://studio.youtube.com/video/{yt}/edit - Set Related video on '{name}' to '{target}'."))

    # 2. End screen of public long films: only when its own card of the day it went public (end_screen|id, hdgate.film_cards) ended without Done, and the film is under 21 days old
    ended = {str(r.get("dedupe_key") or "")[len("end_screen|"):] for r in st.rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("end_screen|") and str(r.get("status") or "").upper() not in ("OPEN", "QUEUED")}
    for r, t in SHOWN.long_films(now):
        fid, yt = str(r.get("id") or ""), str(r.get("yt_id") or "")
        if not yt or (now - t).total_seconds() > STUDIO_DAYS * 86400 or fid not in ended or fid in done_ids or yt in done_ids or f"endscreen|{fid}" in seen:
            continue
        seen.add(f"endscreen|{fid}")
        name = _ascii(r.get("title") or fid)
        items.append(((2, 0, t.timestamp()), yt, f"https://studio.youtube.com/video/{yt}/edit - Add an end screen on '{name}' to another long film and Subscribe."))

    # 3. Community tab post (from digests.community_post)
    if not comm_done:
        try:
            raw_post = DG.community_post(now)
        except Exception:
            raw_post = ""
        q = _ascii(raw_post.replace(DG.POST_HEAD, "", 1)) if raw_post else ""
        if q:
            items.append(((0, 0, now.timestamp()), "community", f'https://studio.youtube.com - Post in your Community tab: "{q}"'))

    if not items:
        return []
    items.sort(key=lambda x: x[0], reverse=True)
    chosen = items[:STUDIO_MAX]
    # Close any older open weekly Studio card so never two weekly cards sit open at once
    for row in list(st.rows("Owner_Actions")):
        k = str(row.get("dedupe_key") or "")
        if row.get("kind") == "linkpack" and k.startswith("linkpack|20") and k != week_key and str(row.get("status") or "").upper() in ("OPEN", "QUEUED"):
            NT.close_key(k, "a new weekly Studio list took its place")
    body = "This week in YouTube Studio (only Studio can do these; tap Done when finished):\n" + "\n".join(line for _, _, line in chosen)
    NT.send("linkpack", body, [("Done", "LINKED")], tier="week",
            default="items older than 21 days leave by themselves", expires_h=24 * 6, dedupe_key=week_key)
    return [ident for _, ident, _ in chosen]

def weekly_count(now=None):
    return len(_shorts(7, now))

def allowed_today(now=None):
    """The 14-a-week ceiling (decision 6): False when the last 7 days already hold SHORTS_WEEKLY_CAP Shorts."""
    return weekly_count(now) < S("SHORTS_WEEKLY_CAP", int)
