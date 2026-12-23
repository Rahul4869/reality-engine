"""Channel Brain, the learning core: video features, engaged-view outcomes, Technique_Evidence (Beta-binomial), Thompson sampling with a holdout, forecasts and the weekly 'what we learned'. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
import numpy as np
from whatifs.core import S, log, store, iso, now_utc, parse_iso

HOOK_ARCHETYPES = {
    "verdict_first":  "state the verdict or the absurd consequence in the first second, then show why",
    "impossible_number": "open on one impossible-sounding number, then prove it",
    "object_on_trial": "put an everyday object on trial ('The Moon is charged with...')",
    "countdown":      "a ticking clock: 'In 8 minutes, the sky goes dark'",
    "you_pov":        "drop the viewer into the situation in second person, in the first frame",
}
FAMILIES = ("hook", "title", "topic", "length", "lead", "origin", "psyche")      # v12 B8 step 9 point 3 (RUL-B8 3): the lead drive of V4b's psyche tags (Video_Features.drives), read by _obs
TOPICS = {"space": r"moon|sun|planet|star|galax|black hole|mars|jupiter|orbit|asteroid|comet|space",
          "earth": r"ocean|earth|volcano|weather|ice|climate|tide|earthquake|forest",
          "body":  r"body|brain|sleep|blood|heart|eat|human|skin|bone|dna",
          "physics": r"gravity|light|speed|time|atom|energy|magnet|sound|heat|cold",
          "life":  r"animal|insect|bacteria|dinosaur|plant|bird|fish|cat|dog",
          "everyday": r"phone|internet|money|city|car|coffee|chair|pillow|food"}

def _rows(tab):
    try: return store().rows(tab)
    except Exception: return []

def _f(v, d=0.0):
    try: return float(v)
    except (TypeError, ValueError): return d

# ------------------------------------------------------------------ features
def title_pattern(title):
    t = str(title or "").strip()
    if t.endswith("?"): return "question"
    if re.search(r"\d", t): return "number"
    if re.search(r"(?i)\b(guilty|verdict|trial|court|charged)\b", t): return "verdict"
    return "statement"

def topic_cluster(text):
    low = str(text or "").lower()
    for k, rx in TOPICS.items():
        if re.search(rx, low): return k
    return "other"

def length_band(sec, fmt):
    s = _f(sec)
    if fmt == "short": return "short_20_35" if s <= 35 else ("short_36_50" if s <= 50 else "short_51_60")
    return "long_lt9" if s < 540 else ("long_9_11" if s <= 660 else "long_gt11")

def tag(video_key, fmt, title="", premise="", hook="", sec=0, lead="", origin="ai", arm=None, holdout=False, yt_id="", drives=None):
    """Record one video's features (once per video_key). fmt = 'short' | 'long'."""
    st = store()
    if any(r.get("video_key") == video_key for r in st.rows("Video_Features")): return False
    st.append("Video_Features", [{"ts": iso(), "video_key": video_key, "yt_id": yt_id, "format": fmt, "hook": hook or "unknown", "title": title_pattern(title),
                                  "topic": topic_cluster(premise or title), "length": length_band(sec, fmt), "lead": (lead or "ensemble").upper(),
                                  "origin": origin, "arm": json.dumps(arm or {}), "holdout": "TRUE" if holdout else "", "title_text": str(title)[:120],
                                  "drives": json.dumps(drives, ensure_ascii=False) if isinstance(drives, dict) and drives else ""}])      # v12 V4b step 7: the psyche tags
    return True

def link_yt(video_key, yt_id):
    st = store()
    if any(r.get("video_key") == video_key for r in st.rows("Video_Features")): st.update("Video_Features", "video_key", video_key, {"yt_id": yt_id})

# ------------------------------------------------------------------ outcomes (YouTube Analytics only)
def outcomes():
    """{yt_id: {'views', 'engaged', 'avp', 'subs'}} from the newest Analytics pull per video (rows with engaged views only); subs = subscribers gained, None
    when the pull has no reading (ROLES R4)."""
    out = {}
    for r in _rows("Analytics"):
        y = r.get("yt_id")
        if not y or r.get("engaged_views") in (None, ""): continue
        out[y] = {"views": _f(r.get("views")), "engaged": _f(r.get("engaged_views")), "avp": _f(r.get("avg_view_pct"), None), "subs": _f(r.get("subs"), None)}
    return out

def _obs(fmt):
    """Joined rows: features + outcomes, for one format."""
    oc = outcomes(); rows = []
    for f in _rows("Video_Features"):
        if f.get("format") != fmt or f.get("yt_id") not in oc: continue
        o = oc[f["yt_id"]]
        if o["views"] <= 0: continue
        try: dv = json.loads(f.get("drives") or "{}")
        except (TypeError, ValueError): dv = {}
        rows.append(dict(f, psyche=(dv.get("lead") if isinstance(dv, dict) and isinstance(dv.get("lead"), str) else ""), **o))      # RUL-B8 3: family "psyche" = the video's lead drive
    return rows

# ------------------------------------------------------------------ the library (Beta-binomial, pooled, against the channel baseline)
def _p_beats(a1, b1, a0, b0, n=4000, seed=7):
    rng = np.random.default_rng(seed)
    return float(np.mean(rng.beta(a1, b1, n) > rng.beta(a0, b0, n)))

def _untaught(st, fmt, rows, now):
    """TINY NUMBERS: a level no film of ours says anything about any more (its films are of before his first Resume, or YouTube never tested them) loses what was concluded from them -
    status "untested", which rests, praises and forbids nothing (the Palace's mirror of it retires with it)."""
    from whatifs import changes as CH
    if not S("JUDGED_ON", bool): return
    seen = {f"{fmt}:{fam}:{r.get(fam) or 'unknown'}" for r in rows for fam in FAMILIES}; k = S("BRAIN_PRIOR_STRENGTH", float) * 0.5
    gone = [t for t in st.rows("Technique_Evidence") if t.get("format") == fmt and str(t.get("technique_id") or "") not in seen and t.get("status") != "untested" and t.get("source_type") in ("own_data", "", None)]
    if not gone or fmt == "short" and not CH.may_start("the openings", now, st)[0]: return      # SAFECHANGE: the openings' weights hold still while a change is on trial
    for t in gone:
        tid = str(t.get("technique_id") or "")
        st.update("Technique_Evidence", "technique_id", tid, {"alpha": round(1 + k, 2), "beta": round(1 + k, 2), "trials": 0, "successes": 0, "n_videos": 0, "p_beats_baseline": 0.5, "effect_pp": 0,
                                                              "status": "untested", "last_validated": "", "expires_at": "", "updated": iso(now)})
        st.append("Brain_Log", [{"ts": iso(now), "event": "status", "technique_id": tid, "from": t.get("status"), "to": "untested", "evidence": "no film of ours that YouTube tested uses it"}])

def update_library(now=None, fmt="short"):
    """Recompute every feature level's evidence; promote / demote / retire by the rules. Returns {technique_id: status}."""
    from whatifs import lifetime as LIFE
    now = now or now_utc(); st = store(); book = LIFE.films(st); rows = [r for r in _obs(fmt) if LIFE.counts(r.get("yt_id"), fmt, book, r["views"])]      # TINY NUMBERS: a Short YouTube never tested says nothing about its opening
    _untaught(st, fmt, rows, now)
    if not rows: return {}
    from whatifs import changes as CH                          # SAFECHANGE: one change at a time - the openings' weights hold still while a change is on trial; all is counted again from the rows at their turn
    if fmt == "short" and not CH.may_start("the openings", now, st)[0]: return {}
    S_ = sum(min(r["engaged"], r["views"]) for r in rows); N_ = sum(r["views"] for r in rows)
    k = S("BRAIN_PRIOR_STRENGTH", float)
    base_rate = S_ / N_ if N_ else 0.5
    a0, b0 = 1 + S_, 1 + (N_ - S_)
    lib = {r.get("technique_id"): r for r in st.rows("Technique_Evidence")}
    result = {}
    for fam in FAMILIES:
        levels = {}
        for r in rows: levels.setdefault(str(r.get(fam) or "unknown"), []).append(r)
        for lvl, rs in levels.items():
            if lvl in ("unknown", ""): continue
            tid = f"{fmt}:{fam}:{lvl}"
            s = sum(min(r["engaged"], r["views"]) for r in rs); n = sum(r["views"] for r in rs)
            a1, b1 = 1 + k * base_rate + s, 1 + k * (1 - base_rate) + (n - s)       # empirical-Bayes prior centred on the channel rate
            p = _p_beats(a1, b1, a0, b0)
            eff = (a1 / (a1 + b1)) - base_rate
            old = lib.get(tid, {})
            status = old.get("status") or "testing"
            if status == "untested": status = "testing"
            if p >= S("BRAIN_PROVEN_P", float) and len(rs) >= S("BRAIN_MIN_VIDEOS", int) and n >= S("BRAIN_MIN_TRIALS", int): status = "proven"
            elif p >= S("BRAIN_PROMISING_P", float): status = "promising" if status != "proven" else "proven"
            elif p <= S("BRAIN_RETIRE_P", float) and len(rs) >= S("BRAIN_MIN_VIDEOS", int): status = "retired"
            elif status == "proven" and p < S("BRAIN_DEMOTE_P", float): status = "testing"
            if status == "proven" and fmt == "short" and S("JUDGED_ON", bool) and s < S("WINNER_ENGAGED_MIN", float) * n: status = "promising"      # TINY NUMBERS: ahead of our own average, under the outside line (60 % stayed)
            last_ok = old.get("last_validated") if status not in ("proven", "promising") else iso(now)
            exp = old.get("expires_at") or ""
            if status in ("proven", "promising"): exp = (now + dt.timedelta(days=S("BRAIN_RULE_DAYS", int))).strftime("%Y-%m-%dT%H:%M:%SZ")
            elif exp and parse_iso(exp) and parse_iso(exp) < now and old.get("status") in ("proven", "promising"): status = "retired"
            row = {"technique_id": tid, "format": fmt, "family": fam, "level": lvl, "alpha": round(a1, 2), "beta": round(b1, 2), "trials": int(n),
                   "successes": int(s), "n_videos": len(rs), "p_beats_baseline": round(p, 3), "effect_pp": round(100 * eff, 2), "baseline_rate": round(base_rate, 4),
                   "status": status, "last_validated": last_ok or "", "expires_at": exp, "updated": iso(now),
                   "mechanism": HOOK_ARCHETYPES.get(lvl, old.get("mechanism", "")) if fam == "hook" else old.get("mechanism", ""),
                   "kill_condition": f"P(beats baseline) <= {S('BRAIN_RETIRE_P', float)} over >= {S('BRAIN_MIN_VIDEOS', int)} videos, or no re-confirmation in {S('BRAIN_RULE_DAYS', int)} days",
                   "source_type": old.get("source_type") or "own_data"}
            if tid in lib: st.update("Technique_Evidence", "technique_id", tid, row)
            else: st.append("Technique_Evidence", [row])
            if old.get("status") and old.get("status") != status:
                st.append("Brain_Log", [{"ts": iso(now), "event": "status", "technique_id": tid, "from": old.get("status"), "to": status, "evidence": f"P={p:.2f}, {len(rs)} videos, {int(n)} views, effect {100 * eff:+.1f} pp"}])
            result[tid] = status
    return result

# ------------------------------------------------------------------ choices: Thompson sampling with a holdout
def _subs_lift(family, fmt, levels, seed=None):
    """ROLES R4 (item 636): {level: a draw of its subscribers per view / the channel's rate} for each level with at least BRAIN_MIN_VIDEOS videos whose
    subscribers YouTube has read (Beta posterior, prior BRAIN_PRIOR_STRENGTH views centred on the channel's rate); {} while the channel has fewer such
    videos or no subscriber yet. Its own random stream: the engaged-view draws are never moved by it."""
    mn = S("BRAIN_MIN_VIDEOS", int); rows = [r for r in _obs(fmt) if r.get("subs") is not None]
    if len(rows) < mn: return {}
    s_all = sum(min(r["subs"], r["views"]) for r in rows); n_all = sum(r["views"] for r in rows)
    if s_all <= 0 or n_all <= 0: return {}
    base = s_all / n_all; k = S("BRAIN_PRIOR_STRENGTH", float); rng = np.random.default_rng(None if seed is None else int(seed) + 7919); out = {}
    for lvl in levels:
        rs = [r for r in rows if str(r.get(family) or "") == lvl]
        if len(rs) < mn: continue
        s = sum(min(r["subs"], r["views"]) for r in rs); n = sum(r["views"] for r in rs)
        out[lvl] = float(rng.beta(1 + k * base + s, 1 + k * (1 - base) + (n - s))) / base
    return out

def choose(family="hook", fmt="short", options=None, seed=None, subs_w=0.0):
    """Pick a level for the next video. Returns {'level', 'holdout', 'p_draws'}. Retired levels are never picked; BRAIN_HOLDOUT keep the default.
    ROLES R4 (item 636): with subs_w > 0 subscribers per view are a second evidence line - each level's engaged draw times its subscriber lift to the
    power subs_w (only levels with the minimum sample get a lift; 0 = today's choice byte for byte)."""
    rng = np.random.default_rng(seed)
    options = list(options or (HOOK_ARCHETYPES if family == "hook" else []))
    if not options: return {"level": None, "holdout": False}
    default = S("BRAIN_DEFAULT_HOOK") if family == "hook" else options[0]
    if rng.random() < S("BRAIN_HOLDOUT", float): return {"level": default, "holdout": True, "p_draws": {}}
    lib = {r.get("technique_id"): r for r in _rows("Technique_Evidence")}
    draws = {}
    for o in options:
        r = lib.get(f"{fmt}:{family}:{o}")
        if r and r.get("status") == "retired": continue
        a, b = (_f(r.get("alpha"), 1), _f(r.get("beta"), 1)) if r else (1.0 + S("BRAIN_PRIOR_STRENGTH", float) * 0.5, 1.0 + S("BRAIN_PRIOR_STRENGTH", float) * 0.5)
        draws[o] = float(rng.beta(a, b))
    if not draws: return {"level": default, "holdout": False, "p_draws": {}}
    best = max(draws, key=draws.get)
    out = {"level": best, "holdout": False, "p_draws": {k: round(v, 3) for k, v in draws.items()}}
    w = min(1.0, max(0.0, _f(subs_w)))
    lift = _subs_lift(family, fmt, list(draws), seed) if w > 0 else {}
    if not lift: return out
    score = {o: draws[o] * lift.get(o, 1.0) ** w for o in draws}
    return dict(out, level=max(score, key=score.get), subs_lift={k: round(v, 3) for k, v in lift.items()}, subs_w=w)

# ------------------------------------------------------------------ forecasts and their calibration
def forecast(video_key, fmt, hook=None, now=None):
    """80% interval for the engaged rate of the next video (pooled posterior of its hook level, else the channel). Logged in Forecasts."""
    lib = {r.get("technique_id"): r for r in _rows("Technique_Evidence")}
    r = lib.get(f"{fmt}:hook:{hook}") if hook else None
    rows = _obs(fmt)
    if r: a, b = _f(r.get("alpha"), 1), _f(r.get("beta"), 1); basis = f"{fmt}:hook:{hook}"
    elif rows:
        s = sum(min(x["engaged"], x["views"]) for x in rows); n = sum(x["views"] for x in rows)
        a, b = 1 + s / max(1, len(rows)), 1 + (n - s) / max(1, len(rows)); basis = "channel pooled"     # per-video scale: honest width
    else: a, b = 2.0, 2.0; basis = "no data yet (wide prior)"
    q = np.random.default_rng(11).beta(a, b, 6000)
    lo, mid, hi = (float(np.quantile(q, x)) for x in (0.1, 0.5, 0.9))
    naive = None
    if rows:
        rates = sorted(min(x["engaged"], x["views"]) / x["views"] for x in rows); naive = rates[len(rates) // 2]
    store().append("Forecasts", [{"ts": iso(now or now_utc()), "video_key": video_key, "format": fmt, "metric": "engaged_rate", "lo": round(lo, 4),
                                  "mid": round(mid, 4), "hi": round(hi, 4), "naive": "" if naive is None else round(naive, 4), "basis": basis,
                                  "actual": "", "scored": ""}])
    return {"lo": lo, "mid": mid, "hi": hi, "naive": naive, "basis": basis}

def score_forecasts():
    """Fill actuals; return {'n', 'coverage', 'mae', 'mae_naive', 'beats_naive'} over scored forecasts."""
    st = store(); feats = {r.get("video_key"): r.get("yt_id") for r in _rows("Video_Features")}; oc = outcomes()
    for f in st.rows("Forecasts"):
        if f.get("scored"): continue
        y = feats.get(f.get("video_key"))
        if y in oc and oc[y]["views"] >= S("BRAIN_SCORE_MIN_VIEWS", int):
            act = min(oc[y]["engaged"], oc[y]["views"]) / oc[y]["views"]
            st.update("Forecasts", "video_key", f["video_key"], {"actual": round(act, 4), "scored": iso()})
    sc = [f for f in st.rows("Forecasts") if f.get("scored")]
    if not sc: return {"n": 0}
    cov = np.mean([_f(f["lo"]) <= _f(f["actual"]) <= _f(f["hi"]) for f in sc])
    mae = np.mean([abs(_f(f["mid"]) - _f(f["actual"])) for f in sc])
    nv = [abs(_f(f["naive"]) - _f(f["actual"])) for f in sc if f.get("naive") not in ("", None)]
    mae_n = float(np.mean(nv)) if nv else None
    return {"n": len(sc), "coverage": round(float(cov), 3), "mae": round(float(mae), 4), "mae_naive": None if mae_n is None else round(mae_n, 4),
            "beats_naive": (mae_n is not None and mae < mae_n)}

# ------------------------------------------------------------------ the honest verdicts (for the weekly report and the dashboard)
def verdicts():
    lib = _rows("Technique_Evidence")
    def pick(st_): return sorted([r for r in lib if r.get("status") == st_], key=lambda r: -_f(r.get("p_beats_baseline")))
    hold = [r for r in _rows("Video_Features") if r.get("holdout") == "TRUE"]
    return {"proven": pick("proven"), "promising": pick("promising"), "retired": pick("retired"), "testing": pick("testing"),
            "forecasts": score_forecasts(), "holdout_videos": len(hold),
            "learning": ("NOT LEARNING YET: forecasts do not beat the channel median" if (score_forecasts().get("n", 0) >= 8 and not score_forecasts().get("beats_naive"))
                         else "too few measured videos to judge" if score_forecasts().get("n", 0) < 8 else "learning: forecasts beat the median")}

# ------------------------------------------------------------------ Shorts outcomes (every Short, not only long videos)
def _short_ids():
    """(video_key, yt_id, published_iso, title, premise) for every Short the channel posted: reels cut from episodes, specials, pilots."""
    out = []
    for e in _rows("Episodes"):
        for k in range(1, 5):
            y = e.get(f"reel{k}_yt")
            if y: out.append((f"{e.get('episode_id')}#r{k}", y, e.get("slot_et"), e.get("title", ""), e.get("premise", "")))
    try:
        from whatifs import ladder as LAD; went = LAD.posted_at()      # v12 V2c-b: a Short the owner approved first went public later than it was made
    except Exception: went = {}
    for s in _rows("Specials"):
        if s.get("yt_id"): out.append((s.get("id"), s.get("yt_id"), went.get(s.get("id")) or s.get("ts"), s.get("title", ""), s.get("format", "")))
    for p in _rows("Pilots"):
        if p.get("yt_id"): out.append((p.get("id"), p.get("yt_id"), p.get("ts"), p.get("hook", ""), p.get("premise", "")))
    return out

SHORT_METRICS = "views,engagedViews,averageViewPercentage,shares,subscribersGained"      # what a Short's day is read by; the watch book asks YouTube for the same names every week (toolwatch.probe_yt_numbers)
LATENCY_DAYS = 3        # YouTube Analytics is 48 to 72 hours late (its Data Model page, Sep 2026): a day that ended this long ago is processed, even when it shows no row
PACIFIC_H = 8           # the API's days are Pacific days: a Short's first day starts up to this many hours before its UTC date

def first_days(days, n):
    """The Short's numbers over its first `n` PROCESSED days (the same stretch of life for every Short): {'days','views','engaged','watched','shares','subs'}.
    `days` = [{'i': day index from the day it went public, 'views', 'engaged', 'avp', 'shares', 'subs'}]; watched = the share watched, weighted by views."""
    rows = [d for d in days or [] if 0 <= int(d.get("i", 0)) < n]; v = sum(_f(d.get("views")) for d in rows)
    return {"days": n, "views": int(v), "engaged": int(sum(_f(d.get("engaged")) for d in rows)),
            "watched": round(sum(_f(d.get("avp")) * _f(d.get("views")) for d in rows) / v, 1) if v > 0 else 0.0,
            "shares": int(sum(_f(d.get("shares")) for d in rows)), "subs": int(sum(_f(d.get("subs")) for d in rows))}

def _short_days(yt_id, t, now):
    """ONE call: the Short's numbers per processed day since it went public, oldest first ([] = nothing processed yet, None = no answer)."""
    from whatifs.core import FAKE
    day0 = (t - dt.timedelta(hours=PACIFIC_H)).date()
    if FAKE:
        import random
        r = random.Random(yt_id); v = r.randint(40, 4000); eng = int(v * r.uniform(0.35, 0.85)); avp = r.uniform(55, 110)
        sh = int(eng * r.uniform(0.0, 0.02)); sb = int(eng * r.uniform(0.0, 0.01))
        done = max(0, min(28, int((now - t).total_seconds() // 86400) - (LATENCY_DAYS - 1)))          # the offline YouTube is as late as the real one
        w = [0.5, 0.25, 0.12] + [0.13 / 25] * 25
        return [{"i": i, "views": v * w[i], "engaged": eng * w[i], "avp": avp, "shares": sh * w[i], "subs": sb * w[i]} for i in range(done)]
    import requests
    from whatifs.publish import gheaders
    p = {"ids": "channel==MINE", "startDate": day0.strftime("%Y-%m-%d"), "endDate": now.strftime("%Y-%m-%d"), "filters": f"video=={yt_id}", "dimensions": "day", "sort": "day",
         "metrics": SHORT_METRICS}
    a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
    if a.get("error"): return None
    out = []
    for r in a.get("rows") or []:
        try: i = (dt.date.fromisoformat(str(r[0])[:10]) - day0).days
        except ValueError: continue
        out.append({"i": i, "views": r[1], "engaged": r[2], "avp": r[3], "shares": r[4], "subs": r[5]})
    return out

def _short_metrics(yt_id, t, now=None):
    """A Short's numbers as YouTube has PROCESSED them: the totals to date, how many days of its life the reading covers ('days') and the numbers of
    its first LADDER_READ_DAYS days ('first' - what the promote rule compares). None = no answer or nothing processed yet."""
    now = now or now_utc(); days = _short_days(yt_id, t, now)
    if not days: return None
    v = sum(_f(d["views"]) for d in days); need = max(1, S("LADDER_READ_DAYS", int))
    covered = max(max(int(d["i"]) for d in days) + 1, int((now - t).total_seconds() // 86400) - LATENCY_DAYS)
    return {"views": int(v), "engaged_views": int(sum(_f(d["engaged"]) for d in days)),
            "avg_view_pct": round(sum(_f(d["avp"]) * _f(d["views"]) for d in days) / v, 2) if v > 0 else 0.0,
            "shares": int(sum(_f(d["shares"]) for d in days)), "subs": int(sum(_f(d["subs"]) for d in days)), "days": covered,
            "first_json": json.dumps(first_days(days, need) if covered >= need else {})}

STAY_MIN_VIEWS = 30     # LEARN: a stay share under this many views is not read (one Short at 30 views is known to 9 points either way)

def stay_share(row):
    """LEARN: the share of viewers who stayed (engaged views / views) in a Short's first LADDER_READ_DAYS processed days, from its Analytics row
    (first_json); None before that reading is complete and under STAY_MIN_VIEWS views. YouTube's API does not give "viewed against swiped away"."""
    try: f = json.loads((row or {}).get("first_json") or "{}")
    except (TypeError, ValueError): return None
    v = _f(f.get("views")) if isinstance(f, dict) else 0.0
    return min(1.0, _f(f.get("engaged")) / v) if v >= STAY_MIN_VIEWS else None

STAY_LINE_N = 20        # H8: under this many read Shorts nothing is said about staying and pushing

def stay_line():
    """H8 (the open rows, row 21, 23 Dec 2026): does staying bring a push? One line of "What we learned" from STAY_LINE_N Shorts on: how closely the share who stayed (stay_share) and the public views
    at the third day (tab Lifetime, mark 3) go together by RANK (Spearman: equal numbers share a rank). Shorts YouTube barely showed count too, they are the answer "no push"; films of before
    his first Resume do not. Under 1.96 / sqrt(n - 1) it can be chance and is called so. Said only: nothing reads it, nothing changes by it."""
    from whatifs import lifetime as LIFE
    ana = {str(r.get("yt_id")): r for r in _rows("Analytics")}; xs = []
    for r in _rows(LIFE.TAB):
        m, s = (json.loads(r.get("marks") or "{}") or {}).get("3"), stay_share(ana.get(str(r.get("yt_id") or "-")))
        if r.get("kind") == "short" and m and m[1] not in (None, "") and s is not None and LIFE.judged(m[1], r.get("published")) != "old": xs.append((s, _f(m[1])))
    if len(xs) < STAY_LINE_N: return []
    def ranks(v): v = np.array(v); return np.array([(v < x).sum() + ((v == x).sum() + 1) / 2 for x in v])
    a, b = (ranks(v) - (len(xs) + 1) / 2 for v in zip(*xs)); d = float(np.sqrt((a * a).sum() * (b * b).sum())); link = float((a * b).sum()) / d if d else 0.0
    least = 1.96 / (len(xs) - 1) ** 0.5
    said = "Yes, clearly" if link >= least else "The other way round" if link <= -least else "Not that we can see"
    return [f"Do viewers who stay bring more views? {said}: over {len(xs)} Shorts the link is {link:.2f} (1 = always, 0 = none; under {least:.2f} it can be chance). Said only, nothing changes by it."]

def reading_complete(row):
    """Does this Analytics row of a Short cover its first LADDER_READ_DAYS processed days? (A row written before readings were counted by day has no
    'days': it is taken as complete and refreshed weekly, as before.)"""
    d = (row or {}).get("days")
    return d in (None, "") or _f(d) >= max(1, S("LADDER_READ_DAYS", int))

def ingest_shorts(now=None):
    """Read each Short's processed numbers from BRAIN_SHORT_AGE_H on: every day until the reading covers its first LADDER_READ_DAYS days (YouTube is
    48 to 72 hours late), then weekly to day 28; tag Shorts that have no features yet."""
    now = now or now_utc(); st = store(); n = 0
    have = {r.get("yt_id"): r for r in st.rows("Analytics")}
    tagged = {r.get("video_key") for r in st.rows("Video_Features")}
    sp = {r.get("id"): r for r in st.rows("Specials") if r.get("kind") == "short"}
    for key, y, pub, title, prem in _short_ids():
        t = parse_iso(pub)
        if not t or (now - t).total_seconds() < S("BRAIN_SHORT_AGE_H", float) * 3600: continue
        if key not in tagged:
            s_ = sp.get(key) or {}                                         # JOB 26 D12 (T21b): a made Short is tagged by its own format and hook, never ENSEMBLE / unknown
            tag(key, "short", title=title, premise=s_.get("premise") or prem, hook=s_.get("hook", ""), lead=s_.get("format", ""), yt_id=y, origin="ai"); tagged.add(key)
        else: link_yt(key, y)
        old = have.get(y)
        if old and old.get("engaged_views") not in (None, ""):
            wait = dt.timedelta(days=7) if reading_complete(old) else dt.timedelta(hours=20)
            if (parse_iso(old.get("pulled")) or now) > now - wait: continue
        if old and (now - t).days > 28: continue
        try: m = _short_metrics(y, t, now)
        except Exception as e: log(f"Short analytics failed for {y}: {str(e)[:100]}", "WARN"); m = None
        if not m: continue
        row = {"episode_id": key, "yt_id": y, "pulled": iso(now), **m, "data_note": "ok (short)" if reading_complete(m) else f"partial: {m['days']} processed day(s)"}
        if old: st.update("Analytics", "yt_id", y, row)
        else: st.append("Analytics", [row])
        n += 1
    return n

def daily(now=None):
    """The learning job's brain step: ingest, update both libraries, score forecasts. Never raises."""
    if not S("BRAIN_ON", bool): return {}
    out = {}
    from whatifs.org import learning as LRN          # v12 B8: the learning loop's daily pass is the last named step
    for name, fn in (("shorts_ingested", lambda: ingest_shorts(now)), ("short_lib", lambda: update_library(now, "short")),
                     ("long_lib", lambda: update_library(now, "long")), ("forecasts", score_forecasts), ("learning", lambda: LRN.daily(now=now))):
        try: out[name] = fn()
        except Exception as e: log(f"brain step {name} failed: {str(e)[:120]}", "WARN"); out[name] = None
    return out
