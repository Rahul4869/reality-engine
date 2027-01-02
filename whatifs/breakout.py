"""Breakout Protocol checks and tools: promise-paid, the aliveness (still-photo) detector, the Breakout Score and the 48-hour breakout monitor. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, statistics, subprocess
import numpy as np
from whatifs.core import S, log, store, iso, now_utc, parse_iso, FAKE, scrub

# ------------------------------------------------------------------ 1. the promise is paid early
def promise_start(shots, units):
    for i, s in enumerate(shots or []):
        if s.get("promise") and i < len(units or []):
            return float(units[i].get("start", 0) or 0)
    return None

# ------------------------------------------------------------------ 2. the still detector
def _frames(path, fps=2, width=320, both=False):
    """Grey frames at `fps` (H x W uint8 arrays) via ffmpeg. both = (they, the same as the older coding BT.601 weighs the colours): a red or blue edge that BT.709 hardly shows in its grey is an edge there."""
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                        capture_output=True, text=True, timeout=60)
    w0, h0 = [int(x) for x in pr.stdout.strip().split(",")[:2]]
    h = int(round(h0 * width / w0 / 2) * 2)
    from whatifs import truecolour as TC
    if both and not TC.old(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={width}:{h},format=yuv444p", "-f", "rawvideo", "-"], capture_output=True, timeout=1800).stdout
        n = len(raw) // (width * h * 3); y, u, v = (np.frombuffer(raw[:n * width * h * 3], np.uint8).reshape(n, 3, h, width)[:, k] for k in range(3))
        return y.copy(), np.clip(np.rint(y + 0.0993 * (u.astype(np.float32) - 128.0) + 0.1917 * (v.astype(np.float32) - 128.0)), 0, 255).astype(np.uint8)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={width}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, timeout=1800).stdout
    n = len(raw) // (width * h); got = np.frombuffer(raw[:n * width * h], np.uint8).reshape(n, h, width)
    return (got, got) if both else got

def aliveness(path, fps=2, width=None):
    """{'alive_share', 'dead_stretches': [(start_s, end_s)], 'windows'} - residual motion after removing each frame pair's camera move."""
    import cv2
    fr, old = _frames(path, fps, width or S("ALIVE_DETECT_WIDTH", int), both=True)      # the encoders say BT.709 since job 117
    if len(fr) < 2: return {"alive_share": 1.0, "dead_stretches": [], "windows": 0}
    delta, share_min = S("ALIVE_PIXEL_DELTA", float), S("ALIVE_PIXEL_SHARE", float); alive = []
    for a, b, c in zip(fr[:-1], fr[1:], old[1:]):
        pa = cv2.goodFeaturesToTrack(a, 200, 0.01, 6)
        edge = cv2.dilate(cv2.Canny(b, 60, 160) | cv2.Canny(c, 60, 160), np.ones((5, 5), np.uint8)) > 0       # v11: interpolation noise of a camera move lives on sharp edges
        res = float(((cv2.absdiff(a, b) > delta) & ~edge)[8:-8, 8:-8].mean())
        if pa is not None and len(pa) >= 8:
            pb, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pa, None)
            good = st.reshape(-1) == 1
            if good.sum() >= 8:
                m, _ = cv2.estimateAffinePartial2D(pa[good], pb[good])
                if m is not None:
                    warped = cv2.warpAffine(a, m, (a.shape[1], a.shape[0]), borderMode=cv2.BORDER_REFLECT)
                    res = float(((cv2.absdiff(warped, b) > delta) & ~edge)[8:-8, 8:-8].mean())   # real change, off the edges
        alive.append(res > share_min)
    dead, start = [], None
    for k, ok in enumerate(alive + [True]):
        if not ok and start is None: start = k
        if ok and start is not None: dead.append((start / fps, k / fps)); start = None
    return {"alive_share": round(sum(alive) / len(alive), 3), "dead_stretches": [(round(a, 1), round(b, 1)) for a, b in dead], "windows": len(alive)}

# ------------------------------------------------------------------ 3. the Breakout Score
WEIGHTS = {"idea": 20, "packaging": 25, "hook": 15, "retention": 15, "story": 10, "visual": 8, "share": 4, "sound": 3}

def _clip(x, lo=0.0, hi=1.0):
    try: return max(lo, min(hi, float(x)))
    except (TypeError, ValueError): return None

def components(d, ledger, room=None, critique=None):
    """0..1 per component from evidence already recorded; None = no evidence (the weight is re-spread, and 'missing' is reported)."""
    status = {r.get("feature"): r.get("status") for r in ledger or []}
    def ok(f): return 1.0 if status.get(f) == "PASS" else (0.0 if status.get(f) == "FAIL" else None)
    crit = critique or d.get("critique") or {}                 # the 6-point self-review the final check measured
    spine = (room or {}).get("spine") or {}
    c = {}
    idea = d.get("premise_score") or spine.get("score") or spine.get("bench_score")
    c["idea"] = _clip(float(idea) / 10) if idea else None
    pk = [x for x in (ok("thumbnails"), ok("titles")) if x is not None]
    c["packaging"] = sum(pk) / len(pk) if pk else None
    hk = d.get("hook_score") or (d.get("hook") or {}).get("score")
    c["hook"] = _clip(float(hk) / 10) if hk else (_clip(crit.get("hook", 0) / 10) if crit.get("hook") else None)
    rc = d.get("retention_check") or {}
    c["retention"] = (1.0 if not rc.get("issues") else max(0.0, 1 - 0.2 * len(rc.get("issues") or []))) if rc else None
    oc = (d.get("owners_cut") or {}).get("mean")
    c["story"] = (_clip(crit.get("humour", 0) / 10 * 0.5 + crit.get("clarity", 0) / 10 * 0.5) if crit.get("humour") is not None and crit.get("clarity") is not None
                  else (_clip(float(oc) / 10) if oc else None))
    al = d.get("aliveness") or {}
    c["visual"] = _clip(al.get("alive_share")) if al else ok("real_motion")
    c["share"] = 1.0 if d.get("emotion_beat") else None
    c["sound"] = ok("music_bed")
    return c

def score(d, ledger, room=None, critique=None):
    c = components(d, ledger, room, critique)
    have = {k: v for k, v in c.items() if v is not None}
    if not have: return {"score": None, "components": c, "missing": list(c)}
    wsum = sum(WEIGHTS[k] for k in have)
    s = sum(WEIGHTS[k] * have[k] for k in have) / wsum * 100
    weakest = min(have, key=lambda k: have[k])
    return {"score": round(s, 1), "components": {k: (None if v is None else round(v, 2)) for k, v in c.items()},
            "missing": [k for k, v in c.items() if v is None], "weakest": weakest,
            "grade": "breakout-grade" if s >= S("BREAKOUT_AMPLIFY_AT", float) else ("ok" if s >= S("BREAKOUT_BAR", float) else "below the bar")}

def record(ep, fmt, res):
    try:
        store().append("Breakout_Scores", [{"ts": iso(), "episode_id": ep, "format": fmt, "score": res.get("score"), "grade": res.get("grade", ""),
                                            "weakest": res.get("weakest", ""), "components": json.dumps(res.get("components") or {}), "missing": ",".join(res.get("missing") or [])}])
    except Exception as e: log(f"breakout score not recorded: {scrub(e)}", "WARN", ep)

# ------------------------------------------------------------------ 4. the 48-hour breakout monitor
def _views(yt_ids):
    """Public view counts now (YouTube Data API videos.list, 1 unit per 50 ids)."""
    if FAKE:
        import random
        return {y: random.Random(y).randint(20, 3000) for y in yt_ids}
    import requests
    from whatifs.publish import gheaders
    out = {}
    for k in range(0, len(yt_ids), 50):
        r = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "statistics", "id": ",".join(yt_ids[k:k + 50])}, timeout=30)
        if r.status_code >= 300: log(f"breakout: YouTube refused the views ({r.status_code}) - no snapshot for these videos", "WARN"); continue      # RUL-MU2fix 12
        for it in (r.json().get("items") or []): out[it["id"]] = int(it.get("statistics", {}).get("viewCount", 0) or 0)
    return out

def _recent_videos(now):
    """(key, yt_id, published, kind) for long videos and Shorts published in the last BREAKOUT_WINDOW_H + 26 hours."""
    out = []
    from whatifs.brain import _short_ids
    from whatifs import longlearn as LL
    longs = LL.long_ids()      # 26 Dec: a long film is a row of tab Specials too, and is read as a long video
    for e in store().rows("Episodes"):
        if e.get("yt_id") and e.get("slot_et"): out.append((e["episode_id"], e["yt_id"], e["slot_et"], "long"))
    for key, y, pub, _, _ in _short_ids(): out.append((key, y, pub, "long" if str(key) in longs else "short"))
    win = (S("BREAKOUT_WINDOW_H", float) + 26) * 3600
    return [x for x in out if parse_iso(x[2]) and 0 <= (now - parse_iso(x[2])).total_seconds() <= win]

def short_winner(v, hist):
    """(is it a winner, the base it was measured against): a Short's public views at one mark against the median of the channel's EARLIER Shorts at
    the SAME mark (SHORTS_BREAKOUT_X times it); with fewer than BREAKOUT_MIN_HISTORY earlier Shorts the line is SHORTS_WINNER_MIN_VIEWS. UPDATE 1 U8:
    a relative winner also needs WINNER_FLOOR_VIEWS public views - 30 views against a usual of 10 never orders a paid follow-up (nor earns a series' day)."""
    base = statistics.median(hist) if len(hist) >= S("BREAKOUT_MIN_HISTORY", int) else None
    if base: return v >= S("SHORTS_BREAKOUT_X", float) * base and v >= S("WINNER_FLOOR_VIEWS", float), base
    return v >= max(S("SHORTS_WINNER_MIN_VIEWS", float), S("WINNER_FLOOR_VIEWS", float)), None      # UPDATE 1 U8 (revised): the floor holds with no history too

def apv_min(fmt):
    """UPDATE 1 U8 (revised): the average percentage viewed a winner of this format needs - WINNER_APV_MIN (A, B), WINNER_APV_MIN_C for C (longer)."""
    return S("WINNER_APV_MIN_C", float) if str(fmt or "") == "C" else S("WINNER_APV_MIN", float)

def retention_gate(yt_id, published, fmt):
    """UPDATE 1 U8 (revised, 13 Dec - a follow-up spends his money, so views alone never order one): (passes, plain words). Readable from YouTube
    Analytics: the engaged share at least WINNER_ENGAGED_MIN and the average percentage viewed at least apv_min(fmt). JOB 38 (G2): not readable yet
    -> (None, "waiting for Analytics ...") - no winner and no paid follow-up before its numbers exist (`monitor` reads it again). Both cells at 0:
    no gate, no words."""
    emin, amin = S("WINNER_ENGAGED_MIN", float), apv_min(fmt)
    if emin <= 0 and amin <= 0: return True, ""
    from whatifs import publish as PUB
    eng, apv = PUB.yt_retention(yt_id, str(published or "")[:10])
    if eng is None or apv is None: return None, "waiting for Analytics: YouTube has not read its retention yet (it runs 48 to 72 hours late); read again on the next run"
    if emin > 0 and eng < emin: return False, f"not followed: only {eng * 100:.0f}% of its viewers chose to keep watching (a follow-up needs {emin * 100:.0f}%)"
    if amin > 0 and apv < amin: return False, f"not followed: viewers watched {apv:.0f}% of it on average (a follow-up needs {amin:.0f}%)"
    return True, f"engaged {eng * 100:.0f}%, watched {apv:.0f}% on average"

ANALYTICS_WAIT_H = 72          # JOB 38 (G2): a Short over the views line waits for YouTube Analytics this long after it went up, then is not followed

def analytics_verdict(yt_id, published, fmt, hist, age_h, mark_h):
    """JOB 38 (G2): ("order" | "wait" | "no", plain words) for a Short whose public views already cleared the winner line. Public viewCount counts
    replays and loops, so a paid follow-up needs YouTube Analytics: the retention gate (APV at least apv_min(fmt), WINNER_APV_MIN = 70 for A and B)
    AND its engagedViews (loops and replays left out) over the same winner line. Not read yet: "wait" up to ANALYTICS_WAIT_H after it went up."""
    ok, why = retention_gate(yt_id, published, fmt)
    if ok is False: return "no", why
    if ok and not why: return "order", ""                                          # both cells at 0: no gate (the owner switched it off)
    if ok:
        from whatifs import publish as PUB
        eng = PUB.yt_engaged(yt_id, str(published or "")[:10])
        if eng is None: ok, why = None, "waiting for Analytics: its engaged views are not read yet; read again on the next run"
        elif not short_winner(float(eng), hist)[0]:
            return "no", f"not followed: {int(eng)} engaged views at the {mark_h}-hour mark (loops and replays left out) - under the winner line"
        else: return "order", why
    if age_h > ANALYTICS_WAIT_H: return "no", f"not followed: YouTube Analytics had not read it {ANALYTICS_WAIT_H} hours after it went up"
    return "wait", why

SIX_H, SIX_LAST_H, SIX_NEAR_MIN = 6.0, 12.0, 90      # row L43 (25 Dec 2026): the hour that tells, the last hour it is asked for, and how near to it a reading of an earlier film must lie (minutes)

def _six_usual(own):
    """The median hour-6 views of our Shorts (`own` = the ladder's ids; tab Snapshots, each film's reading nearest to hour 6), None under BREAKOUT_MIN_HISTORY of them. A film of the old channel is not in it."""
    from whatifs import lifetime as LIFE
    near = {}
    for r in store().rows("Snapshots"):
        try: off, v = abs(int(r.get("age_min")) - SIX_H * 60), float(r.get("views"))
        except (TypeError, ValueError): continue
        if off <= SIX_NEAR_MIN and r.get("video_key") in own and not LIFE.old(r.get("ts")): near[r["video_key"]] = min(near.get(r["video_key"], (off, v)), (off, v))
    return statistics.median(v for _o, v in near.values()) if len(near) >= S("BREAKOUT_MIN_HISTORY", int) else None

def hits(vids, views, now):
    """C5 (the desk's ruling, 22 Dec 2026): a standalone Short at HIT_VIEWS public views - and SHORTS_BREAKOUT_X times the median 48-hour count of the
    channel's other Shorts, once BREAKOUT_MIN_HISTORY of them have one - has its follow-up ordered at THIS tick: no mark is waited for and no Analytics
    asked (it runs 48 to 72 hours late, and the engaged and watched bars refused every Short of ours). One order a Short: a row it already has on
    Breakout_Queue - his Stop too - stands. `views` = this tick's counts; an unread one says nothing. Returns the ids ordered.
    HOUR 6 ACTS (row L43, 25 Dec 2026): so is one at HIT_VIEWS_6H by hour 6 - and at SHORTS_BREAKOUT_X times our own usual at that hour; a tick that comes later, to SIX_LAST_H, asks for the same pace."""
    line = S("HIT_VIEWS", float)
    if line <= 0: return []
    from whatifs import ladder as LAD
    st = store(); own = {r.get("id") for r in LAD.rows()}; had = {q.get("video_key") for q in st.rows(LAD.QUEUE)}; out = []
    marks = [m for m in st.rows("Monitor48") if m.get("kind") == "short" and m.get("v48") not in (None, "") and m.get("video_key") in own]
    for key, y, pub, kind in vids:
        if kind != "short" or key not in own or key in had or y not in views: continue
        hist = [float(m["v48"]) for m in marks if m.get("yt_id") != y]
        base = statistics.median(hist) if len(hist) >= S("BREAKOUT_MIN_HISTORY", int) else None
        age = (now - parse_iso(pub)).total_seconds() / 3600; own_line = None      # None = the ladder's own words
        if float(views[y]) < max(line, S("SHORTS_BREAKOUT_X", float) * (base or 0.0)):
            six = S("HIT_VIEWS_6H", float)
            if six <= 0 or age > SIX_LAST_H: continue
            base = _six_usual(own - {key}); pace = max(1.0, age / SIX_H); own_line = round(six * pace); base = base and base * pace
            if float(views[y]) < max(own_line, round(S("SHORTS_BREAKOUT_X", float) * (base or 0.0))): continue
        if LAD.order_followup(key, y, float(views[y]), base, max(1, int(age)), now, line=own_line): out.append(key)
    return out

LATE_DAYS = 30                 # row 21 (24 Dec 2026): a Short may take off weeks after it went up; to this age it is followed like one that did at once

def late_hits(now):
    """hits() for our Shorts that are older than the monitor's window, to LATE_DAYS, by the counts tab Lifetime holds (no call): the seven days run from the order. Returns the ids ordered."""
    from whatifs import lifetime as LIFE
    line = S("HIT_VIEWS", float); far = {y for _k, y in LIFE.shorts_at(line)} if line > 0 else set(); vids, views = [], {}
    for r in store().rows(LIFE.TAB) if far else []:
        t = parse_iso(r.get("published")); y = str(r.get("yt_id") or "")
        if y in far and t and S("BREAKOUT_WINDOW_H", float) + 26 < (now - t).total_seconds() / 3600 <= LATE_DAYS * 24: vids.append((str(r.get("video_key") or ""), y, r["published"], "short")); views[y] = LIFE.counted(r)
    return hits(vids, views, now)

REELS_LEAST, REELS_DAYS, REELS_X = 3, 60, 5      # 1 Jan 2027: our own middle speaks from so many Reels with a count at 48 hours, of the last so many days; a hit stands so many times over it
REEL_NAMES = {"instagram": "Instagram", "facebook": "Facebook"}
HAND = "reelhand"      # tab Stories, one row: what was read of the account's Reels that a person posted

def _plays(r):
    try: d = json.loads(r.get("plays") or "{}")
    except (TypeError, ValueError): return {}
    return d if isinstance(d, dict) else {}

STAY_SHARE = 0.8      # 2 Jan 2027 (our pick): a Reel stays with people once its average watch is this share of its length, among SEND_HOT_REACH people reached

def reel_hit(n, others, sig=None, sec=None):
    """THE ONE JUDGEMENT of a Reel: (why it is a hit, the middle it stands over or None, the line), ("", None, 0) = none. n = its plays, None = not known. HIT_VIEWS plays; or REEL_HIT_FLOOR plays and REELS_X times the middle of `others`
    (our other Reels' counts at 48 hours on the same platform, REELS_LEAST at least); or it is SENT ON: SEND_HOT_REACH people reached, SEND_HOT_MIN shares and reposts, and SEND_HOT_SHARE of the people reached. A figure that is not there is no verdict."""
    line, floor = S("HIT_VIEWS", float), S("REEL_HIT_FLOOR", float); sig = sig or {}
    if n is not None and 0 < line <= n: return "plays", None, line
    if n is not None and floor > 0 and len(others) >= REELS_LEAST and n >= max(floor, REELS_X * (mid := statistics.median(others))): return "own", mid or None, floor
    if S("SEND_HOT_ON", bool) and sig.get("reach") is not None and (sig.get("shares") is not None or sig.get("reposts") is not None):
        reach, sent = float(sig["reach"]), float(sig.get("shares") or 0) + float(sig.get("reposts") or 0)
        if reach >= max(1.0, S("SEND_HOT_REACH", float)) and sent >= S("SEND_HOT_MIN", float) and sent >= S("SEND_HOT_SHARE", float) * reach: return "sent", None, line
    watch, sec = _num(sig.get("ig_reels_avg_watch_time")), _num(sec)
    if watch is not None and sec and sig.get("reach") is not None and float(sig["reach"]) >= max(1.0, S("SEND_HOT_REACH", float)) and watch / 1000.0 >= STAY_SHARE * sec: return "stays", None, line
    return "", None, 0

def _steers(key, n, platform, now):
    """A winner among our Reels cut from a long film puts one idea of that film's kind first among the ideas that wait (longlearn.hit: once a film). Never raises."""
    from whatifs import longlearn as LL, scenecut as SC
    if not S("REEL_STEERS_ON", bool): return
    try:
        row = SC._special(key); lid = SC.scene_of(row)
        if lid: LL.hit(lid, str((SC._special(lid) or {}).get("yt_id") or ""), float(n or 0), now, reel=REEL_NAMES[platform])
    except Exception as e: log(f"the Reel {key} did not steer the next long film: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")

def _has_place(key, now):
    """May this Reel's Short have a follow-up INSIDE the month? Only a scene Short: its follow-up is its film's next scene and takes one of the month's places (scenecut.follow_due), never one on top; not in a full month nor past the month's money."""
    from whatifs import governor as G, scenecut as SC
    lid = SC.scene_of(SC._special(key))
    if not lid or SC._month_made(now) >= S("SCENE_SHORTS_MONTH", int) or not SC.carried(lid, now): return False
    return not G.costs_unread() and G.own_spend_inr() < G.cap_inr()

def _about(key):
    """What a Reel's count at 48 hours is kept beside: its first words and the kind of its film."""
    from whatifs import ladder as LAD, scenecut as SC
    lid = SC.scene_of(SC._special(key)); m = next((m for m in (SC._state(lid)["made"] if lid else []) if m.get("ep") == key), {}); row = LAD.row(key) or {}
    return {k: v for k, v in {"hook": " ".join(str(row.get("hook") or row.get("title") or "").split())[:120], "film": str((m.get("about") or {}).get("kind") or "")[:60]}.items() if v}

def _mark(was, n, age, now):
    """What is kept of one count: the first after hour 24 and after hour 48, the newest and when."""
    mark = {} if age < 24 else {"24": n} if age < 48 and "24" not in was else {"48": n} if 48 <= age <= S("BREAKOUT_WINDOW_H", float) + 26 and "48" not in was else {}
    return {k: v for k, v in was.items() if k != "why"} | mark | {"now": n, "at": iso(now)}

def _middles(rs, now):
    """{platform: {a Reel's id: its count at 48 hours}} of the last REELS_DAYS days, those a person posted among them."""
    out = {p: {} for p in REEL_NAMES}
    for r in rs:
        t, v = parse_iso(r.get("ts")), _plays(r).get("48")
        if r.get("platform") in out and v is not None and t and 0 <= (now - t).days <= REELS_DAYS: out[r["platform"]][str(r.get("id"))] = float(v)
    for i, d in _by_hand().items():
        t = parse_iso(d.get("ts"))
        if d.get("48") is not None and t and 0 <= (now - t).days <= REELS_DAYS: out["instagram"][i] = float(d["48"])
    return out

def _by_hand():
    row = next((r for r in store().rows("Stories") if r.get("kind") == HAND), None)
    try: return dict(json.loads((row or {}).get("json") or "{}").get("reels") or {})
    except (TypeError, ValueError): return {}

def hand_reels(now, rs=None):
    """1 Jan 2027: the account's newest ten Reels, once a day, so that one a person posted counts: its plays stand in our middle, and one that is a hit (reel_hit) becomes a wish the next ideas are made of, told in one mail line. It orders nothing."""
    from whatifs import comicidea as CI, publish as PUB, reachhelps as RH, release as REL, setplan as SPL
    if not PUB.meta_ready(): return []
    st = store(); rs = st.rows("Release_Sheet") if rs is None else rs; row = next((r for r in st.rows("Stories") if r.get("kind") == HAND), None)
    if row and str(row.get("ts") or "")[:10] == iso(now)[:10]: return []
    ours = {str(r.get("native_id")) for r in rs} | {str(r.get("ig")) for r in st.rows("Specials") if r.get("ig")}; got = PUB.ig_newest(10)
    if got is None: return []
    words = lambda v: " ".join(str(v or "").split())
    helps = [r for r in RH._read() if r.get("feature") == "second|instagram" and r.get("status") in ("sending", "out")]      # our own second versions stand on the helps' tab alone
    ours |= {str(RH._ev(r).get("id")) for r in helps if r.get("status") == "out"}; again = {str(r.get("episode_id")) for r in helps}
    twice = {words(REL._js(r.get("sent"), {}).get("caption")) for r in rs if r.get("platform") == "instagram" and str(r.get("id")) in again} - {""}      # one closed late carries its container's id: its words tell it
    kept, told = _by_hand(), []
    for x in got:
        t = parse_iso(x.get("ts"))
        if not t or x["id"] in ours or words(x.get("caption")) in twice or not 0 <= (now - t).days <= REELS_DAYS: continue
        sig, _why = PUB.ig_signals(x["id"]); d = kept.get(x["id"]) or {"ts": iso(t)}; n = sig.get("views")
        if n is not None: d = _mark(d, int(n), (now - t).total_seconds() / 3600, now)
        kept[x["id"]] = d; others = [v for i, v in _middles(rs, now)["instagram"].items() if i != x["id"]]
        if d.get("told") or not reel_hit(n, others, sig)[0]: continue
        d["told"] = iso(now); told.append(x["id"]); wish = CI.wish_from_caption(x.get("caption")); CI.file_wishes([{"wish": wish, "own_reel": True}] if wish else [], now)
        if (now - t).days > 7: continue      # an older one does not take off now: it counts and gives its wish, without a message
        try:
            from whatifs import notify as NT
            NT.send("breakout", f"A Reel that was posted by hand is taking off on Instagram{f': {int(n):,} plays' if n is not None else ''}. " + ("Its wish now stands among those the next long films are made of. " if wish else "Its text names no wish we could use, so it only counts in our figures. ") + "Nothing to do; nothing is ordered and no money is added.",
                    tier="now", default="nothing changes", expires_h=72, dedupe_key=f"reelhand|{x['id']}")
        except Exception as e: log(f"a Reel posted by hand took off and was not told: {scrub(str(e))[:100]}", "WARN")
    keep = dict(sorted(kept.items(), key=lambda k: str(k[1].get("ts")), reverse=True)[:40]); SPL._row(HAND, "instagram", now, ts=iso(now), json=json.dumps({"reels": keep}, separators=(",", ":")))
    return told

def reels_line():
    """ONE line for who makes the ideas and the first seconds: our Reel that did best and the one that did worst at 48 hours against the middle of its own platform, each with its first words and the kind of its film. "" under REELS_LEAST Reels."""
    try:
        if not S("BEST_WORST_ON", bool): return ""
        now = now_utc(); rs = store().rows("Release_Sheet"); mids = _middles(rs, now); got = []
        for r in rs:
            p, d = r.get("platform"), _plays(r); vals = list((mids.get(p) or {}).values()); v = (mids.get(p) or {}).get(str(r.get("id")))
            if v is None or len(vals) < REELS_LEAST or not d.get("hook"): continue
            got.append((v / max(1.0, statistics.median(vals)), f"began '{d['hook']}'" + (f", from a film of the kind {d['film']}" if d.get("film") else "") + f" ({int(v):,} plays on {REEL_NAMES[p]})"))
        if len(got) < REELS_LEAST: return ""
        got.sort(key=lambda x: (-x[0], x[1])); best, worst = got[0], got[-1]
        return f"OF OUR SHORTS strangers played this one most: it {best[1]}; and this one least: it {worst[1]}." if best[0] > worst[0] else ""
    except Exception as e: log(f"our best and worst Reels were not read: {scrub(str(e))[:100]}", "WARN"); return ""

# ------------------------------------------------------------------ opening kinds (AG7)
OPEN_KINDS = {"act": "openings where somebody acts", "line": "openings where somebody says something", "wonder": "openings with the impossible picture first",
              "danger": "openings where something is about to happen to somebody", "question": "openings where the narrator asks", "telling": "openings where the narrator explains first"}
OPEN_MIN_H, OPEN_MIN_VIEWS, OPEN_MIN_N, OPEN_DIFF, _OPEN_ERR_DAY = 48, 200, 4, 8, {}
_RX_OPEN = (
    ("danger", re.compile(r"(?i)\b(about to|collapses?|plunges?|cracks? open|lunges?|snaps? shut|explodes?|drowning|trapped|ambush|too late|watch out|look out|run!|threatens?|closes? in|falling toward)\b")),
    ("wonder", re.compile(r"(?i)\b(floats?|floating|levitat\w*|hovers?|hovering|frozen in (?:mid-?air|time)|mid-?air|gravity|turns? to (?:glass|gold|dust|stone|ice|shadow)|shrinks?|shrinking|upside[- ]down|in reverse|vanish(?:es|ed|ing)?|disappears? into thin air|impossible|two moons|sky (?:cracks?|splits?|opens?)|time (?:stops?|freezes?))\b")),
    ("act", re.compile(r"(?i)\b(runs?|ran|jumps?|jumped|leaps?|leapt|grabs?|grabbed|pulls?|pulled|pushes?|pushed|opens?|opened|slams?|slammed|throws?|threw|catches?|caught|drops?|dropped|breaks?|broke|climbs?|climbed|chases?|chased|dives?|dived|lifts?|lifted|strikes?|struck|kicks?|kicked|cuts?|cut|reaches?|reached|steps?|stepped|bolts?|sprints?|hides?|hid|swings?|swung|shoves?|shoved|rips?|ripped|locks?|locked|unlocks?|unlocked)\b")),
    ("telling", re.compile(r"(?i)\b(because|that'?s why|that is why|the reason|this means|which means|in other words|to explain|you see,|here'?s (?:how|why)|here is (?:how|why)|most people think|the truth is|there is a rule|it all started when|basically,|simply put|scientifically|imagine a world where)\b")),
)
_OPEN_RX = dict(_RX_OPEN)

def _warn_once(key, msg, now=None):
    day = iso(now or now_utc())[:10]
    if _OPEN_ERR_DAY.get(key) != day: _OPEN_ERR_DAY[key] = day; log(msg, "WARN")

def open_kind(scene, sentence):
    """Plain-code label from OPEN_KINDS from first scene and first sentence; '' when unsure."""
    who, text = (str(sentence.get("who") or sentence.get("speaker") or ""), str(sentence.get("say") or sentence.get("line") or sentence.get("text") or "")) if isinstance(sentence, dict) else ("", str(sentence or ""))
    text = re.split(r"(?<=[.!?])\s+", text.strip(), 1)[0].strip(); who = who.strip().lower()
    if isinstance(scene, dict):
        s_who = str(scene.get("who") if isinstance(scene.get("who"), str) else scene.get("speaker") or "").strip().lower()
        pic = " ".join(str(scene.get(k) or "") for k in ("seen", "start", "act", "picture", "visual", "action") if scene.get(k))
        d_f = bool(scene.get("danger") or scene.get("hurt") or scene.get("felt") == "suspense" or str(scene.get("tone") or "").lower() in ("panic", "urgent", "scream", "frantic", "tense"))
        w_f = bool(scene.get("power") or scene.get("strike"))
        a_f = bool(scene.get("deed") or scene.get("first_deed") or isinstance(scene.get("beats"), list) and any(isinstance(b, dict) and b.get("act") for b in scene["beats"]))
    else: s_who, pic, d_f, w_f, a_f = "", str(scene or "").strip(), False, False, False
    narr = who in ("", "narrator", "n", "voice") and s_who in ("", "narrator", "n", "voice")
    if d_f or _OPEN_RX["danger"].search(pic) or _OPEN_RX["danger"].search(text): return "danger"
    if (who and who not in ("narrator", "n", "voice")) or (s_who and s_who not in ("narrator", "n", "voice")) or text[:1] in ('"', "\u201c"): return "line"
    if narr and text.endswith("?"): return "question"
    if w_f or _OPEN_RX["wonder"].search(pic): return "wonder"
    if a_f or _OPEN_RX["act"].search(pic): return "act"
    return "telling" if narr and _OPEN_RX["telling"].search(text) else ""

def turns_with_open_kind(turns, kind):
    t = str(turns or "")
    return ";".join([*(p for p in t.split(";") if p and not p.startswith("open_kind=")), f"open_kind={kind}"]) if kind in OPEN_KINDS else t

def open_kind_of(row):
    k = dict(p.split("=", 1) for p in str((row or {}).get("turns") or "").split(";") if "=" in p).get("open_kind", "").strip()
    return k if k in OPEN_KINDS else ""

def _num(v):
    try: return float(v) if v is not None else None
    except (TypeError, ValueError): return None

def opening_stats(now=None):
    """Per-kind median skip rate and watch share from pieces >= OPEN_MIN_H old with >= OPEN_MIN_VIEWS views."""
    now = now or now_utc(); st = store(); sp = {str(r.get("id")): r for r in st.rows("Specials")}
    skips, watches, all_s, all_w, total = {}, {}, [], [], 0
    for r in st.rows("Release_Sheet"):
        row = sp.get(str(r.get("id") or ""))
        if r.get("platform") != "instagram" or not row or not (k := open_kind_of(row)): continue
        t, d = parse_iso(r.get("ts") or row.get("made") or row.get("ts")), _plays(r)
        v = _num(d.get("now") if d.get("now") is not None else d.get("48"))
        if not t or (now - t).total_seconds() < OPEN_MIN_H * 3600 or v is None or v < OPEN_MIN_VIEWS: continue
        sig = d.get("sig") if isinstance(d.get("sig"), dict) else {}; sr = _num(sig.get("reels_skip_rate"))
        sec, aw = _num(row.get("sec")) or 0.0, _num(sig.get("ig_reels_avg_watch_time"))
        wm = min(100.0, max(0.0, aw / 1000.0 / sec * 100.0)) if aw is not None and sec > 0 else None
        if sr is None and wm is None: continue
        total += 1
        if sr is not None: skips.setdefault(k, []).append(sr); all_s.append(sr)
        if wm is not None: watches.setdefault(k, []).append(wm); all_w.append(wm)
    if all_s and statistics.median(all_s) <= 1.0: all_s = [x * 100 for x in all_s]; skips = {k: [x * 100 for x in v] for k, v in skips.items()}      # told as a share of one: Meta does not write the scale of this number
    as_, aw_ = (statistics.median(all_s) if all_s else None), (statistics.median(all_w) if all_w else None)
    kinds, speaking = {}, []
    for k in sorted(set(skips) | set(watches)):
        sk, wk = skips.get(k, []), watches.get(k, [])
        ms, mw = (statistics.median(sk) if len(sk) >= OPEN_MIN_N else None), (statistics.median(wk) if len(wk) >= OPEN_MIN_N else None)
        kinds[k] = {"n": max(len(sk), len(wk)), "skip": ms, "watch": mw}
        if (ms is not None and as_ is not None and abs(ms - as_) >= OPEN_DIFF) or (mw is not None and aw_ is not None and abs(mw - aw_) >= OPEN_DIFF): speaking.append(k)
    speaking.sort(key=lambda k: (kinds[k]["skip"] if kinds[k]["skip"] is not None else 999, k))
    return {"total": total, "all_skip": as_, "all_watch": aw_, "kinds": kinds, "speaking": speaking}

def opening_line(now=None):
    """ONE plain line for writers; '' under threshold or on error (logged at most once a day)."""
    try:
        s = opening_stats(now)
        if not s["speaking"]: return ""
        fmt = lambda k, i: f"{OPEN_KINDS[k]} " + (f"were skipped by {round(i['skip'])} in 100 (watched {round(i['watch'])} in 100)" if i["skip"] is not None and i["watch"] is not None else f"were skipped by {round(i['skip'])} in 100" if i["skip"] is not None else f"were watched {round(i['watch'])} in 100")
        return f"Our last {s['total']} reels: " + ", ".join(fmt(k, s["kinds"][k]) for k in s["speaking"]) + "; other kinds stay welcome."
    except Exception as e:
        _warn_once("opening_line", f"opening kinds were not read: {type(e).__name__}: {scrub(e)[:120]}", now); return ""

def reels(now):
    """Row 49 (24 Dec 2026), 1 Jan 2027 Facebook too: the plays of our Reels, kept on their row of tab Release_Sheet (the first count after hour 24 and after hour 48, and the newest; for Instagram also "sig": reach, shares, reposts, saved,
    skip rate). One that reel_hit calls a hit starts its Short's follow-up, one a Short whatever the platform: at HIT_VIEWS as a hit on YouTube does (`hits`), at the two lower lines only inside the month (_has_place); none in a pause.
    A Reel is asked at every tick of its first three days, then once a day to LATE_DAYS; one that is refused, once a day. Returns the ids ordered."""
    from whatifs import ladder as LAD, manage as MG, publish as PUB
    st = store(); out = []; own = {str(r.get("id")): str(r.get("yt_id") or "") for r in LAD.rows()}; had = {q.get("video_key") for q in st.rows(LAD.QUEUE)}; told = set(); rs = st.rows("Release_Sheet"); mids = _middles(rs, now); held = None
    for r in [r for r in rs if r.get("platform") in REEL_NAMES and r.get("native_id") and parse_iso(r.get("ts"))]:
        key = str(r.get("id") or ""); p = r["platform"]; age = (now - parse_iso(r["ts"])).total_seconds() / 3600; was = _plays(r); sig = {}
        if not 0 <= age <= LATE_DAYS * 24 or ((age > S("BREAKOUT_WINDOW_H", float) + 26 or was.get("why")) and str(was.get("at") or "")[:10] == iso(now)[:10]): continue
        if p == "instagram": sig, why = PUB.ig_signals(r["native_id"]); n = sig.get("views")
        else: n, why = PUB.fb_plays(r["native_id"])
        if n is None and not sig:
            if why != PUB.NOT_YET:
                st.update_where("Release_Sheet", {"id": key, "platform": p}, {"plays": json.dumps(was | {"at": iso(now), "why": why})})
                if p not in told: told.add(p); _warn_once(f"reels:{p}", f"the plays on {REEL_NAMES[p]} are not known: {why}", now)
            continue
        d = _mark(was, int(n), age, now) if n is not None else was | {"at": iso(now)}
        if len(sig) > 1: d["sig"] = {k: v for k, v in sig.items() if k != "views"}
        if "48" in d and "48" not in was:
            mids[p][key] = float(d["48"])
            try: d.update(_about(key))
            except Exception as e: log(f"what Reel {key} began with was not read: {scrub(str(e))[:100]}", "WARN")
        st.update_where("Release_Sheet", {"id": key, "platform": p}, {"plays": json.dumps(d)})
        if key not in own or key in had: continue
        sec = next((x.get("sec") for x in st.rows("Specials") if str(x.get("id")) == key), None)
        how, mid, line = reel_hit(n, [v for k, v in mids[p].items() if k != key], sig, sec)
        if how and held is None: held = MG.paused()
        if how and not held: _steers(key, n if n is not None else sig.get("reach"), p, now)      # 2 Jan 2027: it also steers what the next long film is about, place in the month or none
        if not how or held or how != "plays" and not _has_place(key, now): continue
        said = (f"{int(sig['reach']):,} people reached and {int(sig.get('shares') or 0) + int(sig.get('reposts') or 0)} of them sent it on" if how == "sent"
                else f"{int(sig['reach']):,} people reached and they watched {int(100 * float(sig['ig_reels_avg_watch_time']) / 1000.0 / float(sec))} in 100 of it" if how == "stays" else "")
        if LAD.order_followup(key, own[key], float(n or 0), mid, max(1, int(age)), now, line=line, where=f" on {REEL_NAMES[p]}", said=said): out.append(key); had.add(key)
    try: hand_reels(now)
    except Exception as e: log(f"the Reels posted by hand were not read: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try: from whatifs import release as REL65; REL65.fb_film_numbers(now)      # K65: the views and watch time of our page videos, kept on their release row, never in YouTube's learning numbers
    except Exception as e: log(f"the Facebook film numbers were not read: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try: from whatifs import scenecut as SC; SC.ig_line_watch(now)      # 28 Dec 2026: the Instagram search line's verdict, read here once a week at most, where Instagram's plays are read anyway
    except Exception as e: log(f"the Instagram search line was not judged: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    return out

def monitor(now=None):
    """Called by the tick. Records the public views at the 24-hour and the 48-hour mark (real-time: YouTube's own numbers are 48 to 72 hours late).
    A LONG video at BREAKOUT_MULT times the usual 48-hour views gets ONE card with follow-ups to approve. A standalone SHORT that is a winner at
    either mark (`short_winner`) gets its follow-up ordered by code, with a clock (`ladder.order_followup`); one at HIT_VIEWS gets it at any tick,
    one at HIT_VIEWS_6H by its hour 6 (`hits`). Returns the breakouts found at the marks."""
    if not S("BREAKOUT_MONITOR_ON", bool): return []
    now = now or now_utc(); st = store()
    rows = {r.get("yt_id"): r for r in st.rows("Monitor48")}
    try: late_hits(now)
    except Exception as e: log(f"the older films were not looked at for a late hit: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try: reels(now)
    except Exception as e: log(f"the plays on Instagram were not read: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try:
        from whatifs import ladder as LDR; LDR.hits_over(now)
    except Exception as e: log(f"the cards of hits that are over were not looked at: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    vids = _recent_videos(now); views = _views([v[1] for v in vids]) if vids else {}
    try: from whatifs import longlearn as LL; LL.pushed(vids, views, now)      # a long film at 20,000 views or far above our own, at any age
    except Exception as e: log(f"the long films were not looked at for a hit: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try: from whatifs import follow7 as F7; F7.tick(vids, views, now)        # a long film that runs is followed for seven days, right after its push
    except Exception as e: log(f"the running films were not followed: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    try: from whatifs import unwatched as UNW; UNW.hit_cards([(k, y) for k, y, _p, kind in vids if kind == "short" and views.get(y, 0) >= S("HIT_VIEWS", float) > 0])      # GAP_B 15 (24 Dec 2026)
    except Exception as e: log(f"the card that links a hit to a second film was not sent: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    if not vids: return []
    try: hits(vids, views, now)                                # C5: before the marks - a hit never waits for its 24th hour
    except Exception as e: log(f"the line of a hit was not read: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    snaps = [{"ts": iso(now), "yt_id": y, "video_key": key, "kind": kind, "age_min": int(round((now - parse_iso(pub)).total_seconds() / 60)), "views": views.get(y, 0)}
             for key, y, pub, kind in vids if y in views and (now - parse_iso(pub)).total_seconds() < S("BREAKOUT_WINDOW_H", float) * 3600]      # RUL-MU2fix 12: a video with no reading gets no 0-view snapshot
    if snaps: st.append("Snapshots", snaps)                    # v12 B8 step 9 (miss 310): the TRUE age in minutes makes either clock honest (GitHub's tick ran ~3.5 times a day)
    try:
        from whatifs.org import learning as LRN9
        LRN9.early(st, now)                                       # the ONE early look: a memo, never a verdict and never a card (the 24 h / 48 h card stays below)
    except Exception as e: log(f"the early look failed: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
    found = []
    for key, y, pub, kind in vids:
        age_h = (now - parse_iso(pub)).total_seconds() / 3600
        col = "v24" if age_h < S("BREAKOUT_WINDOW_H", float) else "v48"
        row = rows.get(y) or {"yt_id": y, "video_key": key, "kind": kind, "published": pub}
        again = kind == "short" and row.get("wait") == col and row.get(col) not in (None, "")      # JOB 38 (G2): a Short waiting for Analytics is read again
        if row.get(col) not in (None, "") and not again: continue
        if age_h < 24: continue
        if not again:
            if y not in views: continue                           # THE ONE PR R3 (Duet 21E): a read that did not return this id writes NOTHING - the cell
                                                                  # stays empty and is read at the next tick (a refused read was written as 0 views and drove cold start)
            row[col] = views[y]; row["updated"] = iso(now)
            if y in rows: st.update("Monitor48", "yt_id", y, row)
            else: st.append("Monitor48", [row]); rows[y] = row
        if kind == "short":                                       # v12 V2c-b: the fast clock of the ladder - judged at BOTH marks, against the same mark
            from whatifs import ladder as LAD
            if not LAD.row(key): continue                             # only a standalone Short has a topic to follow up (never a cut-down reel)
            own = {x.get("id") for x in LAD.rows()}                    # ... and it is compared with its own kind only: cut-down reels, pilots and cast reels are other products
            hist = [float(r[col]) for r in st.rows("Monitor48") if r.get("kind") == "short" and r.get(col) not in (None, "") and r.get("yt_id") != y and r.get("video_key") in own]
            hit, base = short_winner(float(row[col]), hist)
            lr = LAD.row(key) or {}; why = ""
            if not hit and base and float(row[col]) >= S("SHORTS_BREAKOUT_X", float) * base:      # UPDATE 1 U8 (revised): a near winner held back by the floor says so
                why = f"not followed: {int(float(row[col]))} views at the {24 if col == 'v24' else 48}-hour mark, under the {S('WINNER_FLOOR_VIEWS', float):,.0f} a follow-up needs"
            wait = ""
            if hit and not any(q.get("video_key") == key for q in st.rows(LAD.QUEUE)):      # C5: one that has its order is never asked for, nor called "not followed"
                verdict, why = analytics_verdict(y, pub, lr.get("format"), hist, age_h, 24 if col == "v24" else 48)
                hit, wait = verdict == "order", (col if verdict == "wait" else "")
            if str(row.get("wait") or "") != wait:
                row["wait"] = wait; st.update("Monitor48", "yt_id", y, {"wait": wait})
            if hit:
                found.append({"key": key, "yt_id": y, "views": float(row[col]), "base": base, "kind": kind, "mark": 24 if col == "v24" else 48})
                LAD.order_followup(key, y, float(row[col]), base, 24 if col == "v24" else 48, now)
            if why and why not in str((LAD.row(key) or {}).get("note") or ""): LAD._set(key, note=LAD._note(LAD.row(key) or {}, why))      # his dashboard reads the ladder row
            continue
        from whatifs import lifetime as LIFE, longlearn as LL
        film = kind == "long" and str(key) in LL.films()
        if col != "v48" and not film: continue      # a long story film is judged at both marks: a film that is shown is answered the first day
        hist = [float(r[col]) for r in st.rows("Monitor48") if r.get("kind") == kind and r.get(col) not in (None, "") and r.get("yt_id") != y]
        base = statistics.median(hist) if len(hist) >= S("BREAKOUT_MIN_HISTORY", int) else None
        v = float(row[col])
        hit = (v >= S("BREAKOUT_MULT", float) * base) if base else (v >= S("BREAKOUT_MIN_VIEWS", float))
        if film and v < LIFE.STEP_TESTED: hit = False      # under YouTube's first test nothing is called good
        if hit:
            found.append({"key": key, "yt_id": y, "views": v, "base": base, "kind": kind})
            if film:      # a long story film: its one idea, no paid follow-up and no card that asks for one
                try: LL.hit(key, y, v, now)
                except Exception as e: log(f"the hit of a long film was not kept: {type(e).__name__}: {scrub(str(e))[:160]}", "WARN")
                continue
            from whatifs import ladder as LAD
            from whatifs.org import appetite as APP
            if kind == "long" and APP.on() and APP.plan_of(y, key): APP.fire(key, y, v, base, 48, "the 48-hour rule")      # v12 V4b step 6b (memo 3.6): the 48-hour fire is appetite's - its acts (6c) instead of the order-or-card
            elif kind == "long" and S("STRATEGY_ON", bool) and LAD.order_row(key) and not LAD.row(key):      # v12 V4: ONE rule for a breakout - a long video about a Short gets what a Short gets
                LAD.order_followup(key, y, v, base, 48, now, kind="long video", line=S("BREAKOUT_MIN_VIEWS", float))      # keyed by the EPISODE's id, never the Short's
            elif kind == "long" and S("SALVO_ON", bool):                                                  # v12 V4b step 6c (memo 3.6, act e; item 150): with the switch on EVERY long video gets the order, the override's too - `_breakout_card` is never sent
                LAD.order_followup(key, y, v, base, 48, now, kind="long video", line=S("BREAKOUT_MIN_VIEWS", float))
            else: _breakout_card(key, y, v, base, kind)                                                  # an override's long video has no Ladder row: the old card stays
    return found

def _breakout_card(key, y, v, base, kind):
    from whatifs import notify as NT
    rel = f"{v / base:.1f}x the usual {int(base)}" if base else f"{int(v)} views in 48 h (no history yet)"
    from whatifs import ladder as LAD
    sequel = "the best of them can earn the sequel as a long video" if LAD.on() else "a sequel premise for the next long slot"
    NT.send("breakout", f"BREAKOUT: your {kind} {NT.title_of(key) if NT.title_of(key) != 'a video' else NT.title_of(y)} is at {rel}. Strike while it's hot: 2 follow-up Shorts on its topic; {sequel} "
            f"(paid {'from the breakout fund' if S('BREAKOUT_FUND_ON', bool) else 'from the money of this month'}). https://youtu.be/{y}",
            [("Approve follow-ups", f"BREAKOUT GO {key}"), ("Not this one", f"BREAKOUT NO {key}")],
            tier="now", urgent=True, default="not approved", expires_h=36, dedupe_key=f"breakout|{y}")

def _answer(row, choice):
    p = str(choice).split()
    if len(p) >= 3 and p[0].upper() == "BREAKOUT" and p[1].upper() == "GO":
        st = store(); key = p[2]
        st.append("Breakout_Queue", [{"ts": iso(), "video_key": key, "status": "APPROVED", "plan": "2 follow-up Shorts + sequel premise", "left": 2}])
        src = next((e for e in st.rows("Episodes") if e.get("episode_id") == key), None) or next((s for s in st.rows("Specials") if s.get("id") == key), {}) or {}
        base = src.get("premise") or src.get("title") or key
        from whatifs import ladder as LAD
        if LAD.on(): return "approved: 2 follow-up Shorts are queued (breakout fund first); the best of them can earn the sequel as a long video"      # v12 V2c-b: every topic starts as a Short
        try:                                                   # the sequel premise goes to the top of the bench for the next long slot
            st.append("Premise_Bench", [{"bench_id": f"BRK{key}", "premise": f"Sequel to a breakout: {base} - the follow-up question viewers asked",
                                         "status": "READY", "combined": 99, "source": "breakout"}])
        except Exception as e: log(f"sequel premise not added: {scrub(e)}", "WARN")
        return "approved: 2 follow-up Shorts are queued (breakout fund first) and a sequel premise is first on the bench"
    if len(p) >= 3 and p[1].upper() == "NO":
        st = store()
        if any(q.get("video_key") == p[2] and q.get("status") in ("ORDERED", "OVERDUE") for q in st.rows("Breakout_Queue")):          # v12 V2c-b: "Stop it" on a follow-up ordered by code
            st.update("Breakout_Queue", "video_key", p[2], {"status": "DECLINED"}); return "stopped: no follow-up is made"
        st.append("Breakout_Queue", [{"ts": iso(), "video_key": p[2], "status": "DECLINED", "plan": ""}]); return "noted: no follow-ups"
    return "recorded"

def register():
    from whatifs import notify as NT
    NT.register("breakout", on_answer=_answer)
