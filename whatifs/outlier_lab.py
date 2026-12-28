"""Outlier Lab: daily, videos doing unusually well in the wider space are analysed and their techniques stored for the writers. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json
from whatifs.core import S, log, store, iso, now_utc, parse_iso, FAKE, scrub

LONG_LOOK_S, LONG_EVERY_D = 660, 7      # 26 Dec 2026: the long films are the product - one long hit a week is watched whole (to so many seconds, low resolution) and asked about its turns, chapters and end

def _search():
    if FAKE: return [{"id": "FAKEvid1", "title": "What if the Sun vanished for 8 minutes"}]
    import requests, datetime as dt
    from whatifs.publish import YT, gheaders
    after = (now_utc() - dt.timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    q = str(S("OUTLIER_LAB_QUERY") or "what if")
    r = requests.get(YT + "search", params={"part": "snippet", "q": q, "type": "video", "order": "viewCount", "publishedAfter": after, "maxResults": 15,
                                            "relevanceLanguage": "en", "safeSearch": "strict"}, headers=gheaders(), timeout=30).json()
    return [{"id": i["id"]["videoId"], "title": i["snippet"]["title"], "channel_id": i["snippet"].get("channelId", "")} for i in r.get("items", []) if i.get("id", {}).get("videoId")]

def _small():
    """UPDATE 1 U4: the small channels' hits of the last 14 days (smallwatch.HIT_VIEWS views or more), most viewed
    first - what the lab watches while the wide daily search stays ended (OBS_LAB_ENDS_ON)."""
    from whatifs import smallwatch as SW
    return [{"id": r["video_id"], "title": r.get("title") or "", "length_s": r.get("length_s") or 0, "channel_id": r.get("channel_id") or ""} for r in SW.recent(14) if r.get("video_id")]

def _long(seen):
    """The one long hit the lab watches whole this week (the most viewed it has not seen), or None when it has had its week's look or there is none. The small channels are read here for it and nothing of the read
    is kept (smallwatch keeps no long hit: technique only)."""
    from whatifs import smallwatch as SW, drift as DR
    now = now_utc(); since = now - dt.timedelta(days=LONG_EVERY_D)
    if any('"long"' in str(r.get("shape")) and (parse_iso(str(r.get("ts"))) or since) > since for r in store().rows("Outlier_Lab")): return None
    try:
        if not SW.entries() or not DR.yt_allowed("main"): return None
        pairs = SW.resolve(SW.entries())[0]; DR.yt_spend("main", 2 * len(pairs), "small_watch"); found = []
        for _ring, key, cid in pairs:
            try: found += [dict(h, channel_id=cid) for h in SW.long_hits(SW._read(cid, now), now)]
            except Exception as e: log(f"Outlier Lab: {key} was not read ({scrub(e)[:100]})", "WARN")
    except Exception as e: log(f"Outlier Lab: no long film was looked for ({scrub(e)[:120]})", "WARN"); return None
    new = [h for h in found if h["video_id"] not in seen and SW.id_mark(h["video_id"]) not in seen]
    hit = max(new, key=lambda h: float(h.get("views") or 0)) if new else None
    return {"id": hit["video_id"], "title": hit.get("title") or "", "views": hit.get("views") or 0, "channel_id": hit.get("channel_id") or "", "length_s": int(hit["length_s"])} if hit else None

def _watch_long(c):
    """The second question, for a long hit alone: the whole film's turns, chapters and end. True when a look was paid for."""
    from whatifs import governor as G, craft as CR
    from whatifs.models import ask_video
    sec = min(c["length_s"], LONG_LOOK_S); ok, why = G.extras_allowed(S("OBS_WATCH_EST_INR", float) * sec / 60.0, "outlier")
    if not ok: log(f"Outlier Lab: the long film waits: {why}"); return False
    url = f"https://www.youtube.com/watch?v={c['id']}"
    with _booked():
        card = ask_video("You are a long-form story analyst. Watch the whole film. Describe the TECHNIQUE, never the content to copy. JSON only: {hook_device, first_frame, turns (at which seconds the story turns, "
                         "and by what kind of turn), chapters (how it is cut into parts and what carries a viewer from one to the next), end (how it ends and what it leaves), sound_moment, why_it_works, how_to_adapt}",
                         "Analyse this whole film: its turns, its chapters and its end.", url, sec, max_tokens=3000, low=True)
    status = "no answer"
    if isinstance(card, dict) and card.get("why_it_works"):
        try:
            res = CR.intake_technique({"video_id": c["id"], "title": "", "source_url": url, "hook_device": card.get("hook_device", ""), "first_3s_visual": card.get("first_frame", ""),
                                       "cut_rhythm": f"turns: {card.get('turns', '')}", "sound_moment": card.get("sound_moment", ""), "payoff_structure": f"chapters: {card.get('chapters', '')}; end: {card.get('end', '')}",
                                       "evidence": card.get("why_it_works", ""), "applies_when": card.get("how_to_adapt", "")}, None)
            status = str((res or {}).get("status") if isinstance(res, dict) else res)[:40]
        except Exception as e: status = f"intake failed: {str(e)[:60]}"
    store().append("Outlier_Lab", [{"ts": iso(), "video_id": c["id"], "title": "", "status": status, "shape": '{"long":1}'}])      # none of their words; no four answers: hitshape's week is the Shorts'
    return True

LINE = "outlier_lab"          # REST M2: the name of the lab's line (costguard.lines("outlier")) and of its watches' Cost_Log role

def month_watches():
    """REST M2: the watches a month may make - OUTLIER_LAB_DAILY a day for 30 days while the lab can run (the cells run() reads), else 0."""
    if not S("OUTLIER_LAB_ON", bool) or (S("OBS_LAB_ENDS_ON", bool) and not S("SMALL_WATCH_ON", bool)): return 0
    return max(0, S("OUTLIER_LAB_DAILY", int)) * 30

class _booked:
    """REST M2: inside this block a watch's Cost_Log row carries the lab's name (LINE) - models.ask_video books the role of the thread's last task,
    so the lab's money went under another task's name or none; the money view ('Research and ideas') and the growth allowance (GROWTH_ITEMS:
    outlier) read the role. The tags are put back after the call, a fault too."""
    def __enter__(self):
        from whatifs import models as MDL
        self.m = MDL; self.was = (getattr(MDL._CUR, "task", None), getattr(MDL._CALL, "task", None)); MDL._CUR.task = MDL._CALL.task = LINE; return self
    def __exit__(self, *exc):
        for o, v in ((self.m._CUR, self.was[0]), (self.m._CALL, self.was[1])): o.__dict__.pop("task", None) if v is None else setattr(o, "task", v)
        return False

def watch_inr():
    """UPDATE 1 U4: the rupees one watch is assumed to cost before it starts - OBS_WATCH_EST_INR a watched minute, OUTLIER_LAB_SECONDS long (was Rs 1.0)."""
    return S("OBS_WATCH_EST_INR", float) * S("OUTLIER_LAB_SECONDS", int) / 60.0

def run():
    small = S("OBS_LAB_ENDS_ON", bool)                                         # v12 V5 step 6: the wide daily search has ended (FALSE = the lab as built)
    if small and not S("SMALL_WATCH_ON", bool): return []                      # UPDATE 1 U4: with it ended the lab watches only the small channels' hits, an extra that yields first
    if not S("OUTLIER_LAB_ON", bool): return []
    from whatifs import governor as G, orchestra as OR
    if not OR.heavy_allowed(what="Outlier Lab"): return []
    from whatifs import smallwatch as SW
    seen = {r.get("video_id") for r in store().rows("Outlier_Lab")}
    try: cands = [c for c in (_small() if small else _search()) if c["id"] not in seen and SW.id_mark(c["id"]) not in seen][:S("OUTLIER_LAB_DAILY", int)]
    except Exception as e: log(f"Outlier Lab search failed: {scrub(e)[:100]}", "WARN"); return []
    from whatifs.models import ask_video, learn_paused
    from whatifs import craft as CR, hitshape as HS
    done = []
    far = _long(seen) if small else None
    if (cands or far) and learn_paused("the Outlier Lab"): return done        # not filed as seen: they are watched after his Resume
    for c in cands:
        ok, why = G.extras_allowed(watch_inr(), "outlier")                    # UPDATE 1 U4: growth allowance, then production first - never money a video needs
        if not ok: log(f"Outlier Lab paused: {why}"); break
        with _booked():                                                       # REST M2: the watch is booked under the lab's own line
            card = ask_video("You are a short-form video craft analyst. Watch only what you are given. Describe the TECHNIQUE, never the content to copy. "
                             "JSON only: {hook_device, first_frame, cut_rhythm, sound_moment, caption_style, why_it_works, how_to_adapt, " + HS.FORM + "}",
                             "Analyse this video's opening.", f"https://www.youtube.com/watch?v={c['id']}", S("OUTLIER_LAB_SECONDS", int))
        status = "no answer"
        if isinstance(card, dict) and card.get("why_it_works"):
            try:
                res = CR.intake_technique({"video_id": c["id"], "title": c["title"], "source_url": f"https://www.youtube.com/watch?v={c['id']}",
                                           "hook_device": card.get("hook_device", ""), "first_3s_visual": card.get("first_frame", ""), "cut_rhythm": card.get("cut_rhythm", ""),
                                           "sound_moment": card.get("sound_moment", ""), "payoff_structure": card.get("caption_style", ""),
                                           "evidence": card.get("why_it_works", ""), "applies_when": card.get("how_to_adapt", "")}, None)
                status = str((res or {}).get("status") if isinstance(res, dict) else res)[:40]
            except Exception as e: status = f"intake failed: {str(e)[:60]}"
        shape = HS.read(card, min(float(c.get("length_s") or S("OUTLIER_LAB_SECONDS", int)), S("OUTLIER_LAB_SECONDS", int)))      # JOB 62 part 2: its four answers alone, never its words
        store().append("Outlier_Lab", [{"ts": iso(), "video_id": c["id"], "title": str(c["title"])[:120], "status": status, "shape": json.dumps(shape, separators=(",", ":")) if shape else ""}])
        done.append(c["id"])
    if far and _watch_long(far): done.append(far["id"])
    try: SW.grow([{"channel_id": c.get("channel_id") or "", "title": c.get("title") or "", "views": int(c.get("views") or 0), "length_s": int(c.get("length_s") or 0)} for c in cands] + ([{"channel_id": far.get("channel_id") or "", "title": far.get("title") or "", "views": int(far.get("views") or 0), "length_s": int(far.get("length_s") or 0)}] if far else []))      # the lab's candidates are finds that exist anyway: once a month their growing channels may join the watch (grow's own stamp and quota door; its failure changes nothing here)
    except Exception as e: log(f"Outlier Lab: the watch's list was not renewed ({scrub(e)[:100]})", "WARN")
    return done
