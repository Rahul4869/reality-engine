"""Search demand for bench premises from the YouTube search API (no scraping): did one film on this idea get there. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, datetime as dt
from whatifs.core import S, fit_json, log, store, iso, now_utc, FAKE, scrub

def _views_for(query):
    if FAKE: return [int(10 ** (3 + (len(query) % 4))) for _ in range(5)]
    import requests
    from whatifs.publish import YT, gheaders
    after = (now_utc() - dt.timedelta(days=S("DEMAND_LOOKBACK_DAYS", int))).strftime("%Y-%m-%dT%H:%M:%SZ")
    from whatifs import drift as DR
    if not DR.yt_allowed("search"): raise RuntimeError("YouTube quota kept for the day's upload (YT_QUOTA_RESERVE)")      # v12 DRIFT S7 step 22: as a missing key - the caller logs it and stops
    DR.yt_spend("search", None, "search")      # v12 DRIFT S7 step 21: counted one line before the request (the request text is not touched)
    r = requests.get(YT + "search", params={"part": "snippet", "q": query, "type": "video", "order": "viewCount", "publishedAfter": after,
                                            "maxResults": 10, "relevanceLanguage": "en", "safeSearch": "strict"}, headers=gheaders(), timeout=30).json()
    DR.yt_seen(r, "search")
    if r.get("error"): raise RuntimeError("YouTube did not answer the search")      # a refusal is no search that found nothing: a title would pass as free
    ids = [i["id"]["videoId"] for i in r.get("items", []) if i.get("id", {}).get("videoId")]
    if not ids: return []
    v = requests.get(YT + "videos", params={"part": "statistics", "id": ",".join(ids)}, headers=gheaders(), timeout=30).json()
    if v.get("error"): raise RuntimeError("YouTube did not say how often the films found were seen")
    return [int(x.get("statistics", {}).get("viewCount") or 0) for x in v.get("items", [])]

REACHED = 1_000_000      # a typed line, the topic road's own (topicroad.BIG)

def score_views(views):
    """1.0 when ONE film of others on this idea has REACHED views or more, else 0.0: each film's own count against a typed line. (Before 23 Dec 2026: the
    middle of the top five, a figure over several owners' channels: YouTube Developer Policies III.E.2, III.E.4.h.)"""
    return 1.0 if max(views or [0]) >= REACHED else 0.0

def run():
    if not S("DEMAND_SCORE_ON", bool): return 0
    st = store(); n = 0
    for r in st.rows("Premise_Bench"):
        if n >= S("DEMAND_DAILY", int): break
        if str(r.get("status")) != "READY": continue
        try: dj = json.loads(r.get("demand_json") or "{}")
        except Exception: dj = {}
        if "search_score" in dj or "search_at" in dj: continue      # searched already (the 21-day purge takes the score, not the date)
        q = str(r.get("headline") or r.get("premise") or "")[:90]
        try: views = _views_for(q)
        except Exception as e: log(f"demand check failed: {scrub(e)[:100]}", "WARN"); break
        sc = score_views(views); dj.update({"search_score": sc, "search_q": q, "search_at": iso()})
        try: comb = float(r.get("combined") or 0)
        except ValueError: comb = 0.0
        st.update("Premise_Bench", "bench_id", r["bench_id"], {"demand_json": fit_json(dj, 1500, ("search_score", "search_at", "search_q", "comment_id", "video_id", "views", "backed", "source_video_id")), "combined": round(comb + S("DEMAND_WEIGHT", float) * sc, 2)})
        n += 1
    if n: log(f"search demand scored for {n} bench premise(s)")
    return n
