"""Strategy (D1): the loop - a rule book as data, at most one decision a day, each a ticket told to him with an Undo. See docs/CURRENT/SYSTEM.md."""
# v12 V4: every decision a ticket the Execution Engine executes and verifies, told to the owner with an Undo link that never dies, settled against the
# gate's own arithmetic, frozen when he takes a hand. What stays his is a list (OWNER_ONLY) a test holds.
from __future__ import annotations
import calendar, datetime as dt, hashlib, json, math, os, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, scrub, DEFAULTS

TAB = "Decisions"
IN_FORCE = ("decided", "applied")                         # a decision whose ticket the engine has not finished yet
TAKEN_BACK = ("rolled_back", "refused", "no_effect", "void")
DECIDED_MAX_H = 26                                        # a row "decided" this long whose ticket is not on tab Memos: its memo is sent again at each review until it is written ("resent"); void when that written ticket is no longer on tab Memos, or at once when it cannot be written (U1b 210)
OWNER_ONLY = ("BUDGET_CEILING_INR", "BUDGET_FLOOR_INR", "MONTH_CAP_OVERRIDES", "BUDGET_MODE", "PAUSED", "PUBLISH_DAYS",
              "CREDIT_COVER_MONTH_MAX_INR", "CREDIT_FLOOR_INR", "CLAUDE_CREDIT_USD_MONTH", "CLAUDE_CREDIT_FROM", "CLAUDE_CREDIT_UNTIL", "CLAUDE_CREDIT_LINES", "CREDIT_TRUE_ZERO_OK", "CREDIT_WINDOW_MAX_D",     # item 53: the cap and deleting stay his
              "DRIFT_BASELINE",     # V4c step 8: only he resets the launch baseline (he clears the cell)
              "ORG_BUILDS_ON",     # RR-36: the organisation's builds stay off until you switch them on (ORG_BUILDS_ON); their caps exist now
              "TWO_SCREENS_ON", "WA_ON", "QUIET_HOURS_IST", "NOTIFY_NOW_MAX_PER_DAY", "DIGEST_DAILY_HOUR_IST", "NEEDS_HOUR_IST", "WA_MONTHLY_CAP_INR",
              "DASH_ON",
              "BUDGET_ALL_IN_INR", "GITHUB_MONTH_MOST_INR", "OWN_PLANS_INR", "PUSH_MONEY", "GOOGLE_CREDIT_MONTH_INR",      # ruling 9: his claim tap alone sets the Google credit      # T27 of job 26: his Rs 20,000 tap writes the first two; no department, lever or council moves them
              "SHORT_LOOK", "SHORT_CLIP_KIND", "SHORT_VOICE_D")      # STAGE 1 D10: form D's look, clip kind and voice are picked by his eye and ear on the samples - no department and no rule turns one
              # v12 B-OWNER (item 180): no department turns the cells around an alarm - each is no lever or one whose every move needs his tap

def on():
    """Strategy is part of the CEO (STRATEGY_ON); FALSE = exactly the code V4 is built on (the Monday re-planner card, no review)."""
    return S("STRATEGY_ON", bool)

def _js(v, d):
    if isinstance(v, (dict, list)): return v
    try: x = json.loads(v) if str(v or "").strip() else d
    except (TypeError, ValueError): x = d
    return x if isinstance(x, type(d)) else d

def _rows(st=None): return (st or store()).rows(TAB)

def _save(st, row, **ch):
    row.update(ch); st.update(TAB, "id", row["id"], {k: (json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v) for k, v in ch.items()}); return row

def _cell(key): return str(S(key) if S(key) is not None else "").strip()

# ------------------------------------------------------------------ the vocabulary a prediction may name (one vocabulary for B8)
def _board(field):
    def read(now=None):
        from whatifs import scoreboard as SB
        rows = SB._rows(); return SB._num(rows[-1].get(field), float) if rows else None
    return read

def _first_days(now=None):
    """The median first-days measure of the Ladder's measured Shorts posted in the last 28 days (None without one)."""
    now = now or now_utc(); xs = [v for _a, t, v in short_items() if now - t <= dt.timedelta(days=28)]
    return float(statistics.median(xs)) if xs else None

def _hours_per_video(now=None):
    """The median `h` (ripe views x ripe seconds / 3600) of the long videos ripe in the last 56 days (None without one)."""
    now = now or now_utc(); xs = [v for _a, t, v, at in long_items() if at and now - at <= dt.timedelta(days=56)]
    return float(statistics.median(xs)) if xs else None

METRICS = {"shorts_engaged_90d": _board("shorts_90"), "long_hours_12m": _board("hours"), "shorts_engaged_first_days": _first_days,
           "long_hours_per_video_28d": _hours_per_video}
METRIC_WORDS = {"shorts_engaged_90d": "the Shorts views that count in 90 days", "long_hours_12m": "the long watch hours of 12 months",
                "shorts_engaged_first_days": "the views a Short holds in its first days", "long_hours_per_video_28d": "the watch hours a long video earns in its first 28 days"}
BOARD_WORDS = {"shorts": "the Shorts views that count", "hours": "the long watch hours", "subs": "subscribers"}

# ------------------------------------------------------------------ the rules (a rule is a row; a later batch adds a row)
LEAD_STEP_D = 30            # YEARS K2: the kind that leads takes at most one step in so many days (2 Shorts, or 1 long video)
SHORTS_LEAST, LONG_LEAST = 8, 1      # and never takes the other kind under these

def _shorts_top(now):
    """YEARS K2: the most Shorts a month a rule may plan - the cell SHORTS_MONTH_TOP; 16, as before it, while his push runs (its month's count is the push's own)."""
    from whatifs import push as PU
    return min(16, S("SHORTS_MONTH_TOP", int)) if PU.on(now) else S("SHORTS_MONTH_TOP", int)

def _lead(now):
    """YEARS K2: (the kind that leads, "short" | "long" | "", the day's reason, may it take its step now?) from the day's reading (years.lead_keep)."""
    from whatifs import years as YR
    r = YR.lead_read(now); lim = now - dt.timedelta(days=LEAD_STEP_D)
    return r.get("kind") or "", str(r.get("why") or ""), not any(_js(x.get("numbers"), {}).get("lead") and x["state"] not in TAKEN_BACK and (parse_iso(x.get("ts")) or now) > lim for x in _rows())

def _room_for_two(L, m, now):
    """YEARS K2: would a WHOLE month of m + 2 Shorts beside L long videos be paid without taking a moving clip from any of them (governor.month_whole)?"""
    from whatifs import governor as G
    a, b = G.month_whole(L, m, now), G.month_whole(L, m + 2, now)
    return b["fits"] and (b["clips"] is None or b["clips"] >= a["clips"])

def _slots_target(now):
    """RULE SLOTS (issue 2): the most long videos the calendar and the money hold - the largest n with 4 <= n <= min(8, the month's slots) whose month
    fits with the Shorts cell as it stands, else 4. YEARS K2: while Shorts lead and stand under their top for want of money, one long video is given back at
    a step (never under 1, never while their door is shut: then their money is the Shorts' already) and none is added."""
    from whatifs import governor as G
    kind, lw, free = _lead(now)
    if kind == "short" and not G._long_shut():
        L, m = int(float(_cell("STANDARD_MAX_LONG_PER_MONTH") or 4)), S("SHORTS_PER_MONTH", int)
        if m + 2 <= _shorts_top(now):
            give = free and L - 1 >= LONG_LEAST and not _room_for_two(L, m, now); t = L - 1 if give else L
            return {"STANDARD_MAX_LONG_PER_MONTH": {"target": t, "why": f"{lw}, and the money does not pay two more of them beside {L} long videos", "numbers": {"shorts": m, **({"lead": "short"} if give else {})}, "evidence": "ok", "count": ""}}
    sh = S("SHORTS_PER_MONTH", int); top = min(8, G.slots(now)); fits = {}
    for n in range(4, top + 1): fits[n] = G.month_fit(n, sh, now=now)
    ok = [n for n, f in fits.items() if f["fits"]]; t = max(ok) if ok else 4
    why = (f"this month has {G.slots(now)} publishing days and the money holds {t} long videos beside {sh} Shorts"
           + (f" (Rs {fits[t]['free_inr']:.0f} free)" if t in fits else ""))
    return {"STANDARD_MAX_LONG_PER_MONTH": {"target": t, "why": why, "numbers": {"slots": G.slots(now), "shorts": sh, "free_inr": {str(n): f["free_inr"] for n, f in fits.items()}},
                                            "evidence": "ok", "count": ""}}

def short_items(st=None):
    """[(arm, posted, measure)]: a Ladder row with evidence "measured" whose `first` holds the engaged views of its first LADDER_READ_DAYS processed
    days - never `engaged`, the total to date that grows with every weekly reading - in publishing order."""
    out = []
    for r in (st or store()).rows("Ladder"):
        if r.get("evidence") != "measured" or not r.get("format"): continue
        f = _js(r.get("first"), {}); t = parse_iso(r.get("posted"))
        if "engaged" not in f or t is None: continue
        try: out.append((str(r["format"]), t, float(f["engaged"])))
        except (TypeError, ValueError): continue
    return sorted(out, key=lambda x: x[1])

def short_arm_items(st=None):
    """ROLES R4 (item 636): the Short arms' items as the SHORT_ARMS rule judges them - short_items, each measure times its subscriber lift to the power
    SUBS_EVIDENCE_WEIGHT: lift = (its first-days subscribers + 1) / (its first-days views + 1 / pooled) / pooled, pooled = subscribers per view of every
    item whose subscribers are read. Only once SHORT_ARM_MIN such items exist and pooled > 0; an item without a reading keeps its measure; 0 = short_items
    byte for byte. The scoreboard's first-days metric keeps short_items."""
    w = min(1.0, max(0.0, S("SUBS_EVIDENCE_WEIGHT", float)))
    if w <= 0: return short_items(st)
    rows = []
    for r in (st or store()).rows("Ladder"):                          # short_items' own reading of the Ladder, with each row's first-days subscribers and views
        if r.get("evidence") != "measured" or not r.get("format"): continue
        f = _js(r.get("first"), {}); t = parse_iso(r.get("posted"))
        if "engaged" not in f or t is None: continue
        try: v = float(f["engaged"])
        except (TypeError, ValueError): continue
        try: sn = (float(f["subs"]), float(f["views"]))
        except (TypeError, ValueError, KeyError): sn = None
        rows.append((str(r["format"]), t, v, sn if sn and sn[1] > 0 else None))
    rows.sort(key=lambda x: x[1])
    read = [x[3] for x in rows if x[3]]; s_all = sum(s for s, _n in read); n_all = sum(n for _s, n in read)
    if len(read) < S("SHORT_ARM_MIN", int) or s_all <= 0 or n_all <= 0: return [x[:3] for x in rows]
    pooled = s_all / n_all
    return [(a, t, v * (((sn[0] + 1.0) / (sn[1] + 1.0 / pooled) / pooled) ** w) if sn else v) for a, t, v, sn in rows]

def long_items(st=None):
    """[(arm, slot, h, ripe_at)]: a LIVE long video of the new code (its draw_json carries a format) with a RIPE reading; h = ripe_views x ripe_sec / 3600."""
    st = st or store(); an = {a.get("episode_id"): a for a in st.rows("Analytics") if a.get("ripe_at")}; out = []
    for e in st.rows("Episodes"):
        if e.get("status") != "LIVE" or e.get("episode_id") not in an: continue
        fmt = _js(e.get("draw_json"), {}).get("format"); t = parse_iso(e.get("slot_et")); a = an[e["episode_id"]]
        if not fmt or t is None: continue
        try: out.append((str(fmt), t, float(a["ripe_views"]) * float(a["ripe_sec"]) / 3600.0, parse_iso(a.get("ripe_at"))))
        except (TypeError, ValueError, KeyError): continue
    return sorted(out, key=lambda x: x[1])

def q1(xs): return statistics.quantiles(xs, n=4, method="inclusive")[0]

def _judged(rows, rule, key):
    return sorted([r for r in rows if r.get("rule") == rule and r["key"] == key and r["state"] == "judged"], key=lambda r: int(_js(r.get("numbers"), {}).get("point") or 0))

SHORT_FLOOR_IN_TEN = 1      # PART B C (the desk, 12 Dec): a Short format that is on never falls under ONE slot in ten by the lever's judgement - so it can come back
SHORT_TWO_X_NEED = 66       # THIRD PR T8 (WS7, the research's row 11): the Shorts a format needs before a 2x difference in median views can be told apart
                            # (8 cannot tell hit rates apart: 199-435 a format); a larger gap is told sooner - need(r) = 66 x (ln 2 / ln r)^2, so 8 Shorts
                            # move the mix only on a gap of about 7.3x, 16 on about 4.1x; under 2x own results never move it (the mix stays on the outside count)

def gap_need(ratio, need2=SHORT_TWO_X_NEED):
    """WS7: how many of its own Shorts a format needs before a gap of `ratio` (the others' median / its median) is believed; None under 2x (never)."""
    if not ratio or ratio < 2.0: return None
    return int(math.ceil(need2 * (math.log(2.0) / math.log(ratio)) ** 2 - 1e-9))

def judge_arms(rule, prefix, items, p1, p2, omin, noun, now=None, st=None, floor_in_ten=0):
    """JUDGEMENT POINTS (research 7): an arm X is judged ONCE at each point p - its FIRST p items (by publishing time) against every item of the OTHER
    arms published up to X's p-th. BELOW = median(X) < Q1(others). At p1: below -> half the share it held, down to a multiple of 5; at p2: below -> 0
    (never for the last arm above 0), not below -> the share it held before p1. PART B C: floor_in_ten (SHORT_ARMS: SHORT_FLOOR_IN_TEN) - an arm that is on
    (its cell above 0) is never judged under that many slots in ten of the arms' shares together. Writes the rows (state judged); returns how many.
    THIRD PR T8 (WS7 and C-c): rule SHORT_ARMS judges on a 2x difference in MEDIAN views - BELOW = the others' median is at least twice X's AND X has
    the Shorts that gap needs (gap_need); its points go on past p2 to half of SHORT_TWO_X_NEED and to SHORT_TWO_X_NEED, each judged as p2 (a later
    reading exists: a format halved on 8 Shorts is judged again, and a gap under 2x never moves the mix)."""
    st = st or store(); now = now or now_utc(); rows = _rows(st); n = 0
    tot = sum(max(0, int(float(_cell(k) or 0))) for k in DEFAULTS if k.startswith(prefix)); fl = int(math.ceil(tot * floor_in_ten / 10.0)) if floor_in_ten else 0
    arms = sorted({a for a, *_r in items} | {k[len(prefix):] for k in DEFAULTS if k.startswith(prefix)})
    gap = rule == "SHORT_ARMS"                                                     # WS7: the Short formats' own loop
    points = sorted({p1, p2, max(p2, SHORT_TWO_X_NEED // 2), max(p2, SHORT_TWO_X_NEED)}) if gap else (p1, p2)
    for arm in arms:
        key = prefix + arm; mine = [x for x in items if x[0] == arm]; done = {int(_js(r.get("numbers"), {}).get("point") or 0) for r in _judged(rows, rule, key)}
        for p in points:
            if len(mine) < p or p in done: continue
            first = [x[2] for x in mine[:p]]; tp = mine[p - 1][1]; others = [x[2] for x in items if x[0] != arm and x[1] <= tp]
            if len(others) < omin: continue
            med, q = float(statistics.median(first)), float(q1(others)); below = med < q; cell = int(float(_cell(key) or 0))
            mo = float(statistics.median(others)); ratio = (mo / med if med > 0 else (math.inf if mo > 0 else 0.0)); need = gap_need(ratio) if gap else None
            if gap: below = need is not None and p >= need                         # WS7: a 2x gap in medians, and the Shorts that gap needs
            if p == p1: held = cell; target = (cell // 2) // 5 * 5 if below else cell
            else:
                held = int(_js((_judged(rows, rule, key) or [{}])[0].get("numbers"), {}).get("held") or cell)
                last = all(int(float(_cell(k) or 0)) == 0 for k in DEFAULTS if k.startswith(prefix) and k != key)
                target = (cell if last else 0) if below else held
            if fl and cell > 0 and below: target = max(int(target), min(cell, fl))      # PART B C: never under one slot in ten while the format is on
            if gap and not math.isfinite(ratio):                                   # UPDATE2 D10 (20D finding 5): its median 0 - plain words, never "infx" or "needs 0"
                verdict = (f"{'below' if below else 'not below'}: no views yet on format {arm} - the median of its first {p} {noun} is 0 against the others' median "
                           f"({mo:g}, {len(others)} {noun})")
            elif gap:                                                              # WS7: the words say the gap and the Shorts it needs
                gw = "a gap under 2x never moves the mix" if need is None else f"a {ratio:.1f}x gap needs {need} of its own {noun}"
                verdict = (f"below: the median of its first {p} {noun} ({med:g}) is {ratio:.1f}x under the others' median ({mo:g}, {len(others)} {noun}) - {gw}" if below
                           else f"not below: the median of its first {p} {noun} ({med:g}) against the others' median ({mo:g}, {len(others)} {noun}) - {gw}")
            else:
                verdict = (f"below: the median of its first {p} {noun} ({med:g}) is under the others' first quartile ({q:g}, {len(others)} {noun})" if below
                           else f"not below: the median of its first {p} {noun} ({med:g}) against the others' first quartile ({q:g}, {len(others)} {noun})")
            if p != p1 and below and target: verdict += " - the last arm above 0 keeps its share"
            gn = {"others_median": mo, "ratio": round(ratio, 2) if math.isfinite(ratio) else None, "need": need} if gap else {}
            row = {"id": _did(rule, key, str(p), str(target), now), "ts": iso(now), "rule": rule, "key": key, "old": str(cell), "new": str(p), "why": verdict, "ticket": "",
                   "numbers": json.dumps({"point": p, "median": med, "q1": q, "n_others": len(others), "verdict": "below" if below else "not below", "target": target, "held": held, **gn}),
                   "effect_before": "", "effect_after": "", "prediction": "", "state": "judged", "told": "", "frozen_until": "", "observed": "", "scored": "", "briefed": ""}
            st.append(TAB, [row]); rows.append(row); n += 1
    return n

def arm_targets(rule, prefix, items, p1, omin, noun, now=None, st=None):
    """{key: target entry}: the newest judgement's target (unless the decision toward it was undone: then the cell); thin evidence -> the cell, counted."""
    rows = _rows(st); out = {}
    arms = sorted({k[len(prefix):] for k in DEFAULTS if k.startswith(prefix)})
    for arm in arms:
        key = prefix + arm; cell = _cell(key); js = _judged(rows, rule, key); mine = [x for x in items if x[0] == arm]
        if js:
            nb = _js(js[-1].get("numbers"), {}); t = str(nb.get("target"))
            undone = any(r["key"] == key and r["state"] == "undone" and r["ts"] >= js[-1]["ts"] for r in rows)
            out[key] = {"target": cell if undone else t, "why": js[-1]["why"], "numbers": nb, "evidence": "ok", "count": ""}
        else:
            others = [x for x in items if x[0] != arm]
            out[key] = {"target": cell, "why": f"{arm}: {len(mine)} of {p1} {noun} measured", "numbers": {"n": len(mine)}, "evidence": "thin",
                        "count": f"{arm} {len(mine)} of {p1} {noun}" if len(mine) < p1 or len(others) < omin else f"{arm} {len(mine)} of {p1} {noun}"}
    return out

def _short_arms_target(now):
    """YEARS section 8: a Short format whose film judge is not proven (publicdoor.judge_ready) keeps the share it has - a share given to it makes no Short at all."""
    from whatifs import publicdoor as PD
    out = arm_targets("SHORT_ARMS", "SHORT_SHARE_", short_arm_items(), S("SHORT_ARM_MIN", int), S("SHORT_ARM_MIN", int), "Shorts", now)
    for key in out:
        if not PD.judge_ready(key[len("SHORT_SHARE_"):])[0]: out[key] = {"target": _cell(key), "why": f"format {key[len('SHORT_SHARE_'):]} has no proven judge: its share stays", "numbers": {}, "evidence": "ok", "count": ""}
    return out

def _arms_target(now):
    return arm_targets("ARMS", "FORMAT_SHARE_", long_items(), S("ARM_MIN_VIDEOS", int), S("ARM_OTHERS_MIN", int), "long videos", now)

def judge(now=None, st=None):
    """The review's judging pass (both arm rules, the risk line once a week)."""
    n = judge_arms("SHORT_ARMS", "SHORT_SHARE_", short_arm_items(st), S("SHORT_ARM_MIN", int), S("SHORT_ARM_RETIRE", int), S("SHORT_ARM_MIN", int), "Shorts", now, st,
                   floor_in_ten=SHORT_FLOOR_IN_TEN)
    n += judge_arms("ARMS", "FORMAT_SHARE_", [x[:3] for x in long_items(st)], S("ARM_MIN_VIDEOS", int), S("ARM_RETIRE_VIDEOS", int), S("ARM_OTHERS_MIN", int), "long videos", now, st)
    risk_row(now, st); return n

# ------------------------------------------------------------------ THE RISK LINE (rule SPLIT reads it)
LONG_SPECIALS = ("compilation", "casefiles")      # FX-D (CR_MG_D 5): the Specials kinds that are long videos (the month's compilation, the Case Files countdown) - never a short upload

def uploads(now=None, days=28, st=None):
    """(long, short) uploads in the last `days`: long = Episodes LIVE with a slot in the window; short = every Specials row with a yt_id made in it, but a long one (LONG_SPECIALS)."""
    st = st or store(); now = now or now_utc(); lo = now - dt.timedelta(days=days)
    lg = sum(1 for e in st.rows("Episodes") if e.get("status") == "LIVE" and parse_iso(e.get("slot_et")) and lo <= parse_iso(e["slot_et"]) <= now)
    sh = sum(1 for r in st.rows("Specials") if r.get("yt_id") and r.get("kind") not in LONG_SPECIALS and parse_iso(r.get("made") or r.get("ts")) and lo <= parse_iso(r.get("made") or r.get("ts")) <= now)
    return lg, sh

def risk_line(now=None, st=None):
    """("ok" | "worse" | "unknown", words): the v48 of the long videos of the last RISK_WINDOW_DAYS against the window before, beside the uploads."""
    st = st or store(); now = now or now_utc(); w = dt.timedelta(days=S("RISK_WINDOW_DAYS", int))
    pub = [(parse_iso(r.get("published")), float(r["v48"])) for r in st.rows("Monitor48") if r.get("kind") == "long" and str(r.get("v48") or "").strip() and parse_iso(r.get("published"))]
    cur = [v for t, v in pub if now - w <= t <= now]; prev = [v for t, v in pub if now - 2 * w <= t < now - w]
    n_min = S("RISK_MIN_LONG", int); u1, u2 = uploads(now, w.days, st), uploads(now - w, w.days, st)
    if len(cur) < n_min or len(prev) < n_min:
        return "unknown", f"not enough long videos yet ({len(cur)} and {len(prev)}; {n_min} are needed in each half)"
    mc, mp = statistics.median(cur), statistics.median(prev)
    words = (f"long videos at 48 hours: a median of {mc:.0f} views over {len(cur)} against {mp:.0f} over {len(prev)} in the four weeks before, "
             f"beside {u1[1]} against {u2[1]} short uploads")
    if mp < S("RISK_MIN_VIEWS", float): return "unknown", words + " (too few views to judge)"
    return ("worse" if mc < (1 - S("RISK_DROP_PCT", float) / 100.0) * mp else "ok"), words

def risk_row(now=None, st=None):
    """Read weekly and stored as a row 'judged' of rule RISK."""
    st = st or store(); now = now or now_utc()
    last = [r for r in _rows(st) if r.get("rule") == "RISK"]
    if last and now - (parse_iso(sorted(last, key=lambda r: r["ts"])[-1]["ts"]) or now) < dt.timedelta(days=7): return None
    v, words = risk_line(now, st)
    row = {"id": _did("RISK", "risk_line", v, words[:40], now), "ts": iso(now), "rule": "RISK", "key": "risk_line", "old": "", "new": v, "why": words, "ticket": "",
           "numbers": json.dumps({"verdict": v}), "effect_before": "", "effect_after": "", "prediction": "", "state": "judged", "told": "", "frozen_until": "",
           "observed": "", "scored": "", "briefed": ""}
    st.append(TAB, [row]); return row

def _split_target(now):
    """RULE SPLIT: RAISE the month by one step (to _shorts_top) while the risk line is not 'worse' AND the raised plan still pays the motion the lever asks
    (MOTION FIRST: a Short is priced with the clips it has now); LOWER by one step (not under 8) only after STRATEGY_WINDOW_END on two 'worse' readings 28 days
    apart whose windows began after the last SPLIT decision was applied. The week follows the month; the cell that binds moves first. YEARS K2: it is raised
    only when a whole month of the new count costs no Short a clip (_room_for_two); and two steps back more: (1) long videos lead and one of theirs waits for money:
    2 Shorts are given back (_lead) and none is added; (2) above the old 16 a whole month leaves each Short under push.JAN_MORE_CLIPS clips after its opening's
    (the desk's own line for a higher count): 2 are given back."""
    from whatifs import governor as G
    rows = _rows(); m, w = int(float(_cell("SHORTS_PER_MONTH") or 12)), int(float(_cell("SHORTS_PER_WEEK") or 3))
    days = calendar.monthrange(now.year, now.month)[1]; L = G.max_long_videos(); risk = sorted([r for r in rows if r.get("rule") == "RISK"], key=lambda r: r["ts"])
    tgt, why = m, f"the month stays at {m} Shorts"
    last_risk = risk[-1]["new"] if risk else "unknown"
    mf = G.moving_floor(); f2 = G.month_fit(L, m + 2, now=now); motion = f2["long_left"] * S("BUDGET_SAFETY_MARGIN", float) * mf["inr_s"] * (mf["living_target_s"] - mf["living_s"])
    kind, lw, free = _lead(now); lead = ""; here = G.month_whole(L, m, now)
    def costs(b): return not b["fits"] or (b["clips"] is not None and b["clips"] < here["clips"])
    waits = kind == "long" and not G._long_shut() and (not here["fits"] or (L < min(8, G.slots(now)) and costs(G.month_whole(L + 1, m, now))))
    from whatifs import push as PU
    clips = here["clips"] if m > 16 and not PU.on(now) else None; need = max(1, S("SHORT_OPEN_FLOOR", int)) + PU.JAN_MORE_CLIPS
    if waits:
        if free and m - 2 >= SHORTS_LEAST: tgt, why, lead = m - 2, f"{lw}, and a long video waits for the month's money", "long"
        else: why = f"the month stays at {m} Shorts: {lw}, and a long video waits for the month's money"
    elif clips is not None and clips < need:
        tgt, why = m - 2, f"at {m} the month's money gives each Short {clips} moving clips, and {need} are wanted"
    elif m + 2 <= _shorts_top(now) and last_risk != "worse" and f2["fits"] and f2["free_inr"] >= motion and _room_for_two(L, m, now):
        tgt, why = m + 2, (f"the money pays {m + 2} Shorts after the long videos' moving seconds in full (Rs {f2['free_inr']:.0f} free, Rs {motion:.0f} for motion first)"
                           + ("; at four a week the Shorts come on four days running, then three quiet days" if min(7, max(2, math.ceil((m + 2) / 4))) == 4 else ""))
    elif now.strftime("%Y-%m-%d") > str(S("STRATEGY_WINDOW_END") or "") and m - 2 >= 8:
        applied = [r for r in rows if r.get("rule") == "SPLIT" and r["state"] in ("applied", "verified")]
        since = max((parse_iso(r["ts"]) for r in applied), default=None)
        worse = [r for r in risk if r["new"] == "worse" and (since is None or parse_iso(r["ts"]) - dt.timedelta(days=S("RISK_WINDOW_DAYS", int)) >= since)]
        if len(worse) >= 2 and parse_iso(worse[-1]["ts"]) - parse_iso(worse[0]["ts"]) >= dt.timedelta(days=28):
            tgt, why = m - 2, f"two 'worse' readings 28 days apart: {worse[-1]['why']}"
    wt = min(7, max(2, math.ceil(tgt / 4)))                                # YEARS K2: it was 4; 7 = one a day (the cadence spaces them a day apart)
    wait = "SHORTS_PER_WEEK" if (w * days // 7 < tgt and wt != w) else ""      # the cell that binds moves first: the month WAITS for the week (V4's finish C12)
    nums = {"risk": last_risk, "free_inr": f2["free_inr"], "motion_inr": round(motion, 0), **({"lead": lead} if lead else {})}
    return {"SHORTS_PER_MONTH": {"target": str(tgt), "why": why, "numbers": nums, "evidence": "ok", "count": "", "wait": wait},
            "SHORTS_PER_WEEK": {"target": str(wt), "why": why, "numbers": nums, "evidence": "ok", "count": ""}}

CHALLENGER_KEYS = ("CHALLENGER_SHARE_HOOK", "CHALLENGER_SHARE_TITLE", "CHALLENGER_SHARE_SHORT")      # v12 V4b step 10: rule CREDIT's three shares, after the boost, in the order BEHIND raises them

def _boost_gate(st=None):
    """v12 V4b step 10 (THE VALUE GATE): (n, wins) of the newest 12 BOOSTED Shorts (the write run's own measures in tab Takeaways, D14, `asked` above
    SHORTS_VARIANTS): n of them, and in how many the jury chose one of the boost's extra scripts (`won` >= SHORTS_VARIANTS)."""
    if not S("CREDIT_BURN_ON", bool): return 0, 0                      # CREDIT_BURN_ON FALSE = V4's rule: no value gate (fewer than 12 rows is no evidence)
    st = st or store(); base = S("SHORTS_VARIANTS", int); rows = []
    for x in st.rows("Takeaways"):
        if x.get("dept") != "D14" or x.get("trigger") != "write": continue
        m = _js(x.get("measures"), {})
        try: asked, won = int(m.get("asked")), int(m.get("won"))
        except (TypeError, ValueError): continue
        if asked > base: rows.append((str(x.get("ts") or ""), won))
    rows = sorted(rows)[-12:]
    return len(rows), sum(1 for _, w in rows if w >= base)

def _challenger_month_inr(shares):
    """The month's estimate of the challenger's calls at `shares` ({key: percent}): a hook and a title on each long video, a first line and its jury on each Short.
    Estimates from 3.0's prices (CHALLENGER_EST_INR, SHORT_LINE_JURY_EST_INR), not a bill."""
    from whatifs import governor as G
    est = S("CHALLENGER_EST_INR", float)
    return (G.max_long_videos() * est * (shares["CHALLENGER_SHARE_HOOK"] + shares["CHALLENGER_SHARE_TITLE"])
            + S("SHORTS_PER_MONTH", int) * (est + S("SHORT_LINE_JURY_EST_INR", float)) * shares["CHALLENGER_SHARE_SHORT"]) / 100.0

def _credit_unread(keys, e):
    """RUL-MU2r1 G14 (money fails closed): any raise while the credit's curve is read -> each of `keys` goes to 0, with the why; none keeps its cell."""
    why = f"the credit line could not be read ({type(e).__name__}: {scrub(e)[:60]})"           # the cause stays in the why: a code bug never looks like a credit outage (CR-MU2r SF F2)
    log(f"strategy CREDIT: {why}", "WARN")
    return {k: {"target": "0", "why": why, "numbers": {}, "evidence": "ok", "count": ""} for k in keys}

def _challenger_targets(now):
    """The three challenger shares by the curve (`_challenger_targets_read`); FIN.cover, the month's estimate or a card's dryness raising shuts all three (RUL-MU2r1 G14)."""
    try:
        if not S("CREDIT_BURN_ON", bool):                              # FALSE = V4's rule CREDIT alone: no curve, every share stays at its cell (FX-A, CR_MG_A F3: a cell that is no number is caught by the same inner catch as with TRUE - the three shares shut, the boost and the wide keys keep their own targets)
            return {k: {"target": str(max(0, int(float(_cell(k) or 0)))), "why": "the burn-down is off (CREDIT_BURN_ON): the share stays", "numbers": {}, "evidence": "ok", "count": ""} for k in CHALLENGER_KEYS}
        return _challenger_targets_read(now)
    except Exception as e: return _credit_unread(CHALLENGER_KEYS, e)

def _challenger_targets_read(now):
    """v12 V4b step 10 (THE CURVE): BEHIND the curve -> the FIRST share below its range's top has the top as its target; AHEAD -> the LAST share above 0 has one
    step less; ON -> every share stays. A share rises only while `FIN.cover` plus the challenger's month estimate stays under CREDIT_COVER_MONTH_MAX_INR (never
    his money) and its card is not dry (3.8's gate: models.challenger_dry above 0). One move a review: one key differs from its cell."""
    from whatifs import models as M
    from whatifs.org import finance as FIN, levers as LV
    cells = {k: max(0, int(float(_cell(k) or 0))) for k in CHALLENGER_KEYS}
    line = next((l for l in FIN.line_state(now) if l["open"]), None)      # a raise here or below is caught by `_challenger_targets`: CR-MU2fixc 2, a credit line that cannot be read is no curve to follow
    state = line["state"] if line else "on"; cover = FIN.cover(now); nums = {"state": state, "cover_inr": cover, "behind_inr": line["behind_inr"] if line else 0}
    out = {k: {"target": str(cells[k]), "why": f"the credit's curve is {state}: the share stays", "numbers": dict(nums), "evidence": "ok", "count": ""} for k in CHALLENGER_KEYS}
    if state == "behind":
        k = next((k for k in CHALLENGER_KEYS if cells[k] < LV.LEVERS[k]["hi"]), None)
        if k is not None:
            top = LV.LEVERS[k]["hi"]; month = _challenger_month_inr(dict(cells, **{k: top})); nums = dict(nums, month_inr=round(month, 0))
            if cover + month > S("CREDIT_COVER_MONTH_MAX_INR", float): out[k].update(why=f"a step up waits: the credit's cover Rs {cover:.0f} plus Rs {month:.0f} would pass his cap on it", numbers=nums)
            elif M.challenger_dry(k[len("CHALLENGER_SHARE_"):].lower(), now) <= 0: out[k].update(why="a step up waits: this card has won no contest in its newest runs", numbers=nums)
            else: out[k].update(target=str(top), why=f"the credit is Rs {line['behind_inr']:.0f} behind its curve: this share goes to {top}%", numbers=nums)
    elif state == "ahead":
        k = next((k for k in reversed(CHALLENGER_KEYS) if cells[k] > 0), None)
        if k is not None: out[k].update(target=str(max(0, cells[k] - LV.LEVERS[k]["step"])), why=f"the credit is Rs {-line['behind_inr']:.0f} ahead of its curve: one step less")
    return out

def _boost_target(now, c, cell):
    """RULE CREDIT, the boost's key: open -> 4 while UNTIL is CREDIT_TAPER_DAYS or more away (on the LAST line only: V4b step 10), else 0 (the last week walks 4, 2, 0); a step UP only when
    its cost for the rest of the month fits as extra money AND the cover already realised is at least that cost."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    left_days = (dt.date.fromisoformat(c["until"]) - now.date()).days; last = not S("CREDIT_BURN_ON", bool) or not any(l["until"] > c["until"] for l in FIN.lines(now))
    if last and left_days < S("CREDIT_TAPER_DAYS", int): return {"THINK_BOOST_VARIANTS": {"target": "0", "why": f"the credit ends in {left_days} days: the boost steps down", "numbers": {"days": left_days}, "evidence": "ok", "count": ""}}
    n, wins = _boost_gate()
    if n >= 12 and wins <= 1: return {"THINK_BOOST_VARIANTS": {"target": "0", "why": f"the jury chose one of the extra scripts {wins} time(s) in the newest {n} boosted Shorts: the boost stops for this line", "numbers": {"boosted": n, "won": wins}, "evidence": "ok", "count": ""}}      # v12 V4b step 10 (THE VALUE GATE)
    fit = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int), now=now); cost = fit["short_left"] * 2 * S("SHORT_VARIANT_EST_INR", float)
    up = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int), extra_inr=cost, now=now)["fits"] and FIN.cover(now) >= cost
    t = 4 if up or cell >= 4 else cell
    return {"THINK_BOOST_VARIANTS": {"target": str(t), "why": (f"the credit paid Rs {FIN.cover(now):.0f} this month; two more scripts a Short cost Rs {cost:.0f} for the rest of it" if up
                                                            else f"a step up waits: the credit has paid Rs {FIN.cover(now):.0f} of the Rs {cost:.0f} it would cost"),
                                     "numbers": {"cost_inr": cost, "cover_inr": FIN.cover(now)}, "evidence": "ok", "count": ""}}

WIDE_KEYS = ("DOCTOR_SHARE_PCT", "GOLD_PAIRS_PER_CARD", "EXPLORE_ROUNDS_WEEK")      # v12 V4c step 5: the wide lanes' keys, in value order

def _wide_gate(k, now):
    """"" when the key's OWN gate is open, else why: the doctor's (value and exam), the gold cards' (a card still short of its pairs) and exploration's (the premise judge's exam and the second gate)."""
    from whatifs.org import exam as EX
    if k == "DOCTOR_SHARE_PCT":
        from whatifs import doctor as DOC
        return "" if DOC.open_gate(now) else "the doctor's gate is shut"
    if k == "GOLD_PAIRS_PER_CARD": return "" if any(not EX._full(c) for c in EX.CARDS) else "every card is at 95 twice"
    from whatifs import premise as PRM
    return "" if EX.passes("premise", now) and not PRM.explore_gate(now, store()) else "exploration's gate is shut"

def _credit_target(now):
    """RULE CREDIT (V4's boost, V4b step 10's three challenger shares, V4c step 5's wide keys): lane closed -> every key 0; open -> the boost's rule, the curve's rule for the shares,
    and for the wide keys: BEHIND the curve -> the first key below its range's top whose own gate is open has ONE step more; AHEAD -> the last one above 0 has one step less
    (GOLD_PAIRS_PER_CARD never falls: pairs made are kept)."""
    from whatifs.org import finance as FIN, levers as LV
    cell = int(float(_cell("THINK_BOOST_VARIANTS") or 0)); c = FIN.lane(now); _now = lambda k: int(float(_cell(k) or 0))
    try: why = FIN.wide_why(now)
    except Exception as e: why = "the wide lanes could not be read"; log(f"strategy CREDIT: {why}: {scrub(e)[:120]}", "WARN")      # RUL-MU2fix 9: one wide error never drops the boost and the three challenger shares
    wide_shut = {k: {"target": "0", "why": f"the wide lanes are closed: {why or 'the Claude credit lane is closed'}", "numbers": {}, "evidence": "ok", "count": ""} for k in WIDE_KEYS}
    if not c: return {**{k: {"target": "0", "why": "the Claude credit's lane is closed", "numbers": {}, "evidence": "ok", "count": ""} for k in ("THINK_BOOST_VARIANTS",) + CHALLENGER_KEYS}, **wide_shut}
    try: out = {**_boost_target(now, c, cell), **_challenger_targets(now)}
    except Exception as e: return _credit_unread(("THINK_BOOST_VARIANTS",) + CHALLENGER_KEYS + WIDE_KEYS, e)      # RUL-MU2r1 G14 (C1): the boost's cost read (FIN.cover) raising shuts the boost, the shares and the wide keys; ONE call = ONE log line (SF F3)
    if why: return {**out, **wide_shut}
    cur = {k: {"target": str(_now(k)), "why": "the wide lanes pace with the curve: on it", "numbers": {}, "evidence": "ok", "count": ""} for k in WIDE_KEYS}
    try: ls = next((x for x in FIN.line_state(now) if x["open"]), None); state = ls["state"] if ls else "on"
    except Exception as e: return {**out, **_credit_unread(WIDE_KEYS, e)}          # RUL-MU2s 7 (RD-MU2s SF F3): the cause in the why and in its log line - never "the Claude credit lane is closed" while the lane is open (line 306)
    if state == "behind":
        for k in WIDE_KEYS:
            if _now(k) < LV.LEVERS[k]["hi"] and not _wide_gate_safe(k, now):
                cur[k] = {**cur[k], "target": str(min(LV.LEVERS[k]["hi"], _now(k) + LV.LEVERS[k]["step"])), "why": f"the line is behind its curve and {k}'s own gate is open: one step more"}; break
    elif state == "ahead":
        down = [k for k in reversed(WIDE_KEYS) if k != "GOLD_PAIRS_PER_CARD" and _now(k) > 0]
        if down: cur[down[0]] = {**cur[down[0]], "target": str(max(0, _now(down[0]) - LV.LEVERS[down[0]]["step"])), "why": "the line is ahead of its curve: one step less"}
    return {**out, **cur}

def _wide_gate_safe(k, now):
    """RUL-MU2fix 9: a wide key's gate that cannot be read is SHUT (fails closed on money)."""
    try: return _wide_gate(k, now)
    except Exception as e: log(f"strategy CREDIT: {k}'s gate could not be read: {scrub(e)[:120]}", "WARN"); return "its gate could not be read"


RULES = (
    {"id": "CREDIT", "keys": ("THINK_BOOST_VARIANTS",) + CHALLENGER_KEYS + WIDE_KEYS, "target": _credit_target, "metric": "shorts_engaged_first_days", "board": "shorts", "direction": "up", "horizon": 8},
    {"id": "SHORT_ARMS", "keys": ("SHORT_SHARE_S1", "SHORT_SHARE_S2", "SHORT_SHARE_S3", "SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C", "SHORT_SHARE_D"), "target": _short_arms_target, "metric": "shorts_engaged_first_days", "board": "shorts", "direction": "up", "horizon": 8},
    {"id": "SLOTS", "keys": ("STANDARD_MAX_LONG_PER_MONTH",), "target": _slots_target, "metric": "long_hours_per_video_28d", "board": "hours", "direction": "up", "horizon": 4},
    {"id": "SPLIT", "keys": ("SHORTS_PER_MONTH", "SHORTS_PER_WEEK"), "target": _split_target, "metric": "shorts_engaged_90d", "board": "shorts", "direction": "up", "horizon": 12},
    {"id": "ARMS", "keys": ("FORMAT_SHARE_F1", "FORMAT_SHARE_F2", "FORMAT_SHARE_F3"), "target": _arms_target, "metric": "long_hours_per_video_28d", "board": "hours", "direction": "up", "horizon": 8},
    {"id": "TRIAL", "keys": (), "target": lambda now: {}, "metric": "shorts_engaged_first_days", "board": "shorts", "direction": "up", "horizon": 8},      # the arm book (trial_move)
)
PORTFOLIO = tuple(k for r in RULES for k in r["keys"])
WORDS = {"STANDARD_MAX_LONG_PER_MONTH": "{new} long videos a month instead of {old}", "SHORTS_PER_MONTH": "{new} Shorts a month instead of {old}",
         "SHORTS_PER_WEEK": "{new} Shorts a week instead of {old}", "THINK_BOOST_VARIANTS": "{new} more scripts for every Short instead of {old}",
         "CHALLENGER_SHARE_HOOK": "the challenger's hook lines on {new}% of the long videos instead of {old}%", "CHALLENGER_SHARE_TITLE": "the challenger's title set on {new}% of the long videos instead of {old}%",
         "CHALLENGER_SHARE_SHORT": "the challenger's first line on {new}% of the Shorts instead of {old}%",
         **{f"SHORT_SHARE_S{i}": "Short format S%d: %s%% of the Shorts instead of %s%%" % (i, "{new}", "{old}") for i in (1, 2, 3)},
         "SHORT_SHARE_A": "Short format A: {new}% of the Shorts instead of {old}%", "SHORT_SHARE_B": "Short format B: {new}% of the Shorts instead of {old}%",
         "SHORT_SHARE_C": "Short format C (the whole story): {new}% of the Shorts instead of {old}%",
         "SHORT_SHARE_D": "Short format D (the counted what-if): {new}% of the Shorts instead of {old}%",
         **{f"FORMAT_SHARE_F{i}": "format F%d: %s%% of the long videos instead of %s%%" % (i, "{new}", "{old}") for i in (1, 2, 3)}}

def rule_of(key): return next((r for r in RULES if key in r["keys"]), None)

def plain(key, old, new):
    if str(key).startswith("playbook:") and key not in WORDS:                 # REVIEW1 A8: a playbook rule in words, never "playbook:<role> from empty to ..."
        role = str(key).split(":", 1)[1].replace("_", " ")
        return f"a new rule for the {role}: {str(new).rstrip('.')}" if not old else f"the {role}'s rule now reads: {str(new).rstrip('.')} (it read: {str(old).rstrip('.')})"      # TOOLS PART B W8: never ".." before the card's own stop
    return WORDS.get(key, "{key} from {old} to {new}").format(key=key, old=old or "empty", new=new or "empty")

def targets(now=None):
    """{key: {target, why, numbers, evidence, count, rule}} of every rule, in the rules' order. A rule that cannot be read today is left out (logged)."""
    now = now or now_utc(); out = {}
    for r in RULES:
        try:
            for k, v in (r["target"](now) or {}).items(): out[k] = dict(v, rule=r["id"])
        except Exception as e: log(f"strategy: rule {r['id']} could not be read: {scrub(e)[:140]}", "WARN")
    return out

def unread(st=None, now=None):
    """v12 B8 (issue 233): the ids of the rules (targets) and the watches (risk.run) that are there and cannot be read today - the same calls inside
    the same `try`, no state kept between runs."""
    from whatifs.org import risk as RK
    st = st or store(); now = now or now_utc(); out = []
    for r in RULES:
        try: r["target"](now)
        except Exception: out.append(r["id"])
    for w in RK.WATCH:
        try: w["measure"](now, st)
        except Exception: out.append(w["id"])
    return out

# ------------------------------------------------------------------ what the running code will do with a value (the readers' own arithmetic)
def _vector(sh, key, value, prefix):
    sh = dict(sh); f = key[len(prefix):]
    try: v = max(0, int(float(value)))
    except (TypeError, ValueError): v = 0
    if v: sh[f] = v
    else: sh.pop(f, None)
    tot = sum(sh.values()) or 1
    return {k: int(10 * s / tot + 0.5) for k, s in sorted(sh.items())}

def effect(key, value, now=None):
    """What the running code will do with `value` in cell `key`. A cell is AT its target when effect(cell) == effect(target)."""
    from whatifs import governor as G, formats as FMT
    now = now or now_utc()
    if key == "STANDARD_MAX_LONG_PER_MONTH":
        n = int(float(value)) if G.budget_mode() == "standard" else G.max_long_videos()
        return min(n, G.long_videos_this_month(now) + G.slots(now, left=True))       # after the month's last slot nothing can change
    if key in ("SHORTS_PER_MONTH", "SHORTS_PER_WEEK"):
        partner = "SHORTS_PER_WEEK" if key == "SHORTS_PER_MONTH" else "SHORTS_PER_MONTH"; t = targets(now)
        pv = _cell(partner)
        if partner in t and str(t[partner]["target"]) != pv: pv = t[partner]["target"]      # the partner at ITS target whenever it is off it - gate, effect_after and settle alike (V4's finish C12)
        m, w = (int(float(value)), int(float(pv))) if key == "SHORTS_PER_MONTH" else (int(float(pv)), int(float(value)))
        days = calendar.monthrange(now.year, now.month)[1]; L = G.max_long_videos()
        k = max([j for j in range(0, m + 1) if G.month_fit(L, j, now=now)["fits"]] or [0])
        return min(m, w * days // 7, k)
    if key.startswith("FORMAT_SHARE_"):
        if str(S("FORMAT_FORCE") or "").strip() or os.environ.get("WI_FORMAT") or not FMT.on(): return {k[len("FORMAT_SHARE_"):]: _cell(k) for k in sorted(DEFAULTS) if k.startswith("FORMAT_SHARE_")}
        return _vector(FMT.shares(), key, value, "FORMAT_SHARE_")
    if key.startswith("SHORT_SHARE_"):
        if str(S("SHORT_FORMAT_FORCE") or "").strip() or os.environ.get("WI_SHORT_FORMAT"): return {k[len("SHORT_SHARE_"):]: _cell(k) for k in sorted(DEFAULTS) if k.startswith("SHORT_SHARE_")}
        return _vector(FMT.short_shares(), key, value, "SHORT_SHARE_")
    if key in CHALLENGER_KEYS:                    # v12 V4b step 10: the share x the taper while the lane is open (and the card may act), else 0
        from whatifs.org import finance as FIN
        from whatifs import models as M
        try: v = max(0, min(100, int(float(value))))
        except (TypeError, ValueError): v = 0
        return int(v * M.challenger_taper(now) + 0.5) if (S("CHALLENGER_ON", bool) and FIN.credit(now)["open"] and G.claude_allowed()) else 0
    if key == "THINK_BOOST_VARIANTS":
        from whatifs.org import finance as FIN
        try: v = int(float(value))
        except (TypeError, ValueError): v = 0
        return S("SHORTS_VARIANTS", int) + (v if (FIN.credit(now)["open"] and G.claude_allowed()) else 0)
    if key in WIDE_KEYS:                                                               # v12 V4c step 5: the value while the wide lanes are open, else "0"
        from whatifs.org import finance as FIN
        return str(value).strip() if FIN.wide_open(now) else "0"
    return str(value).strip().upper() if str(value).strip().upper() in ("TRUE", "FALSE") else str(value).strip()

def at_target(key, target, now=None): return effect(key, _cell(key), now) == effect(key, target, now)

def _plan_need(key, value, now):
    """month_fit for the plan with `value` in `key` (only the cells that move the month's money)."""
    from whatifs import governor as G
    L, sh = G.max_long_videos(), S("SHORTS_PER_MONTH", int)
    if key == "STANDARD_MAX_LONG_PER_MONTH": L = effect(key, value, now)
    elif key in ("SHORTS_PER_MONTH", "SHORTS_PER_WEEK"): sh = effect(key, value, now)
    else: return None
    return G.month_fit(L, sh, now=now)

# ------------------------------------------------------------------ the next move and its three gates
def _frozen(rows, key, now):
    return any(r["key"] == key and parse_iso(r.get("frozen_until")) and parse_iso(r["frozen_until"]) > now for r in rows)

def _retry_wait(rows, key, now):
    lim = now - dt.timedelta(days=S("STRATEGY_RETRY_DAYS", float))
    return any(r["key"] == key and r["state"] in ("refused", "rolled_back") and (parse_iso(r.get("ts")) or now) > lim for r in rows)

def _moves_this_week(rows, now):
    t = now - dt.timedelta(days=7)
    return sum(1 for r in rows if r.get("rule") not in ("HAND", "WATCH", "UNDO", "PROMISE", "SAVING") and r["state"] not in ("hand", "watch", "judged")
               and parse_iso(r.get("ts")) and parse_iso(r["ts"]) > t)

def _moved_today(rows, now):
    """A decision was already taken on this UTC day: the limit is one a DAY, whichever job runs the round (V4b step 0c)."""
    return any(r.get("rule") not in ("HAND", "WATCH", "UNDO", "PROMISE", "SAVING") and r["state"] not in ("hand", "watch", "judged")
               and parse_iso(r.get("ts")) and parse_iso(r["ts"]).date() == now.astimezone(dt.timezone.utc).date() for r in rows)

def _step(key, old, target):
    from whatifs.org import levers as LV
    sp = LV.LEVERS.get(key) or {}
    if sp.get("kind") not in ("int", "float"): return str(target)
    try: a, b = float(old), float(target)
    except (TypeError, ValueError): return str(target)
    d = max(-sp["step"], min(sp["step"], b - a)); v = a + d
    return str(int(round(v))) if sp["kind"] == "int" else f"{v:g}"

def next_move(now=None, st=None):
    """(candidate or None, refusals). The first key of PORTFOLIO that is not frozen, has no decision in force, waits no retry and is not at its target,
    moved one step toward the target - through RANGE, EFFECT and FIT. A refused candidate is kept as "not taken: ..." and the NEXT key is tried."""
    from whatifs.org import levers as LV
    now = now or now_utc(); rows = _rows(st); t = targets(now); refused = []
    if _moves_this_week(rows, now) >= S("STRATEGY_MOVES_PER_WEEK", int):
        return None, [f"not taken: {S('STRATEGY_MOVES_PER_WEEK', int)} decisions in seven days already"]
    if S("STRATEGY_ONE_A_DAY", bool) and _moved_today(rows, now): return None, ["not taken: one decision was taken today already"]
    for key in PORTFOLIO:
        if key not in t or _frozen(rows, key, now) or _retry_wait(rows, key, now): continue
        if any(r["key"] == key and r["state"] in IN_FORCE for r in rows): continue
        tg = t[key]; old = _cell(key)
        if tg.get("wait") and tg["wait"] in t and not at_target(tg["wait"], t[tg["wait"]]["target"], now): continue      # memo 3.5: the binding cell moves first
        if at_target(key, tg["target"], now): continue
        new = _step(key, old, tg["target"]); dept = LV.owner_of(key)
        why = LV.check(dept, key, new)["why"]
        if why: refused.append(f"not taken: {key} {old} -> {new}: {why}"); continue                                         # RANGE
        e0, e1 = effect(key, old, now), effect(key, new, now)
        if e0 == e1: refused.append(f"not taken: {key} {old} -> {new} changes nothing the code does ({e0})"); continue      # EFFECT
        n0, n1 = _plan_need(key, old, now), _plan_need(key, new, now)
        if n0 is not None and n1["need_inr"] > n0["need_inr"] and not n1["fits"]:                                            # FIT
            refused.append(f"not taken: {key} {old} -> {new}: the month would need Rs {n1['need_inr']:.0f} and has Rs {n1['room_inr']:.0f} for production"); continue
        r = rule_of(key)
        return {"rule": r["id"], "key": key, "old": old, "new": new, "why": tg["why"], "numbers": tg.get("numbers") or {}, "effect_before": e0, "effect_after": e1,
                "metric": r["metric"], "board": r["board"], "direction": r["direction"], "horizon": r.get("horizon", 4)}, refused
    return None, refused

def counting(now=None):
    """Every `count` of a rule whose evidence is thin (e.g. "S1 5 of 8 Shorts")."""
    return [v["count"] for v in targets(now).values() if v.get("evidence") == "thin" and v.get("count")]

# ------------------------------------------------------------------ a decision is a ticket
def _did(rule, key, old, new, now): return "DEC-" + hashlib.sha1(f"{rule}|{key}|{old}|{new}|{now.astimezone(dt.timezone.utc):%Y-%m-%d}".encode("utf-8")).hexdigest()[:10]

def _ticket(key, value, old, did, dedupe, now, words=None, urgency=None):
    from whatifs.org import levers as LV
    m = {"type": "ticket", "from_dept": "D1", "to_depts": [LV.owner_of(key)], "subject": f"Strategy: {words or plain(key, old, value)}"[:200],
         "body": {"lever_class": "B", "target": key, "value": value, "acceptance_test": ("the next review finds: " + f"{key} = {value} does what the decision said")[:400],
                  "rollback": f"{key} back to {old}", "decision_ref": did},
         "dedupe_key": dedupe, "done_when": f"the engine verified {key} = {value} or took it back"}
    if urgency: m["urgency"] = urgency
    return m

def decide(c, now=None, st=None):
    """(1) the ticket memo, (2) the row (state decided, its ticket id named before the runner writes), (3) the memo for Out.memos. No message here."""
    from whatifs.org import memos as MEM
    st = st or store(); now = now or now_utc(); did = _did(c["rule"], c["key"], c["old"], c["new"], now)
    memo = _ticket(c["key"], c["new"], c["old"], did, f"strategy|{did}", now)
    memo["body"]["acceptance_test"] = f"the next review finds: {c['key']} = {c['new']} makes the running code do {json.dumps(c['effect_after'])} (it did {json.dumps(c['effect_before'])})"[:400]
    base = METRICS[c["metric"]](now)
    row = {"id": did, "ts": iso(now), "rule": c["rule"], "key": c["key"], "old": c["old"], "new": c["new"], "why": str(c["why"])[:500], "numbers": json.dumps(c["numbers"], sort_keys=True),
           "effect_before": json.dumps(c["effect_before"]), "effect_after": json.dumps(c["effect_after"]), "ticket": MEM.id_for(memo, st, now), "state": "decided",
           "prediction": json.dumps({"metric": c["metric"], "board": c["board"], "direction": c["direction"], "horizon_videos": c["horizon"], "baseline": base, "read_on": ""}),
           "told": "", "frozen_until": "", "observed": "", "scored": "", "briefed": ""}
    st.append(TAB, [row]); return row, memo

# ------------------------------------------------------------------ telling him (level-triggered)
def text_of(r, st=None):
    if r.get("rule") == "TRIAL":                                              # v12 V5 step 8: a trial an Observatory pattern opened says itself in one line
        from whatifs import observatory as OBS
        cid = _js(r.get("numbers"), {}).get("candidate")
        cand = next((c for c in (st or store()).rows(CAND) if c.get("id") == cid), None) if cid else None          # FIX-V5b (CR 16): the caller's own Sheet
        if (cand or {}).get("filed_by") == "observatory": return OBS.seen_line(cand, r)
    p = _js(r.get("prediction"), {}); up = "up" if p.get("direction") == "up" else "down"
    return (f"Strategy decided: {plain(r['key'], r['old'], r['new'])}. Why: {r['why']}. It should move "      # REVIEW1 A8: no cell name, no "old -> new" code line
            f"{BOARD_WORDS.get(p.get('board'), p.get('board'))}: {METRIC_WORDS.get(p.get('metric'), p.get('metric'))} {up}. Nothing to do - tap Undo to take it back.")

def tell(now=None, st=None):
    """Every row "decided" with an empty `told` whose ticket is on tab Memos gets its action (no expiry: the Undo link never dies). A crashed run tells
    late, never falsely. Returns how many were told."""
    from whatifs import notify as NT
    from whatifs.org import memos as MEM
    if not on(): return 0
    st = st or store(); n = 0
    for r in _rows(st):
        if r.get("rule") == "SAVING" or r["state"] not in IN_FORCE + ("verified",) or r.get("told") or not r.get("ticket") or not MEM.get(r["ticket"], st): continue      # V4's finish C17: told late, never lost; a SAVING row is Finance's ledger, no move of Strategy (FIX2-U2REH C)
        aid = NT.send("strategy", text_of(r, st), [("Undo", f"STRATEGY UNDO {r['id']}")], tier="week", default="it stays", dedupe_key=f"strategy|{r['id']}")
        MEM.note_owner_told(r["ticket"], aid, st, now); _save(st, r, told=str(aid)); n += 1
    return n

def _action(r, st):
    return next((a for a in st.rows("Owner_Actions") if a.get("id") == r.get("told")), None)

def brief(now=None, st=None):
    """The part "*Decisions*" of the daily brief: (a) every row not yet briefed (a hand row is said in the weekly line), (b) the weekly line when it is
    due, (c) on a day with no row ONE line: no change and what is counted, or the first refusal. "" with STRATEGY_ON FALSE."""
    from whatifs import notify as NT
    if not on(): return ""
    st = st or store(); now = now or now_utc(); lines = []
    for r in _rows(st):
        if r.get("briefed") or r["state"] == "hand" or (parse_iso(r.get("ts")) or now) > now: continue
        if r["state"] == "watch":
            from whatifs.org import risk as RISK
            lines.append(f"Risk: {r['why']}" + (" " + RISK.dept_words(r) if r["key"] == "dept_line" else ""))      # V4c step 9: the five numbers, only on the day the weakest changes
        elif r["state"] == "judged": lines.append(f"{r['rule']} judged {r['key']} at {r['new']}: {r['why']}")
        elif r["state"] in TAKEN_BACK:
            ex = _js(r.get("numbers"), {}).get("engine_note") or r["state"].replace("_", " ")
            lines.append(f"Taken back: {plain(r['key'], r['old'], r['new'])} ({r['key']} stays {r['old']}). Why: {ex}.")
        elif r["state"] == "undone":
            nm = _js(r.get("numbers"), {})
            if nm.get("undo_stuck"): lines.append(f"Your Undo could not be applied: the engine refused it {nm.get('undo_sent')} times ({nm.get('undo_note')}). {r['key']} stays {_cell(r['key'])}. If you still want it back, set {r['key']} to {r['old']} on the Settings tab.")
            elif nm.get("undo_again"): lines.append(f"Your Undo ({r['key']} back to {r['old']}) was sent again: the first try was refused ({nm.get('undo_note')}). Nothing to do.")
            else: continue
        else:
            if not r.get("told"): continue      # V4's finish C17: a decision reaches the brief with its Undo link
            a = _action(r, st); lnk = NT.link(f"STRATEGY UNDO {r['id']}", a["id"]) if a else ""
            lines.append(text_of(r, st) + (f" Undo: {lnk}" if lnk else ""))
    from whatifs.org import desk as DESK
    lines += DESK.lines(now, st)                                                       # the owner's desk: his inputs answered (3.9)
    from whatifs import aspects as ASP
    lines += ASP.release_lines(now, st)                                                # v12 V5 step 3: every film's line names its weakest aspect against our last ten
    wk = weekly(now, st)
    if wk: lines.append(wk)
    if not lines:
        today = _js(S("STRATEGY_TODAY"), {})
        at_ = parse_iso(today.get("at")); age_h = (now - at_).total_seconds() / 3600 if at_ and not _not_judged(now) else None      # U1 fix 206 (open issue 234): check strategy_live's STALE_H rule, said in the brief; U1b finding 9: only where that check judges the age (its gate, shared)
        if age_h is not None and age_h > S("STRATEGY_STALE_H", float):
            from whatifs.manage import paused
            last = f"Not taken: {today['refused'][0]}" if today.get("refused") else "no change"
            if paused(): lines.append(f"Strategy does not review while the channel is paused: its last word is {int(age_h)} hours old - {last}.")      # U1b finding 9: his own pause (cli.strategy_round's reading) is the cause
            else: lines.append(f"Strategy has not reviewed for {int(age_h)} hours: its last word is old - {last}.")      # U1 J 206: his words, never a cell's name
        elif today.get("refused"): lines.append(f"Not taken today: {today['refused'][0]}.")
        else: lines.append("Strategy today: no change." + (f" Counting: {', '.join(today.get('counting') or counting(now))}." if (today.get("counting") or counting(now)) else ""))
    from whatifs.org import salvo as SAL                                               # v12 V4b (step 3a): every day while the launch flagship is not armed and no long video is out
    un = SAL.unarmed_line(st)
    if un: lines.append(un)
    if S("RING_FENCE_ON", bool):                                                       # v12 V4b step 9 (memo 3.9, BOTH LINES DAILY): the videos' money and the organisation's own, every day
        from whatifs import costguard as CG
        lines.append(CG.lines_daily(now))
    return "*Decisions*\n" + "\n".join(f"- {l}" for l in lines)

def _weekly_due(now):
    at = parse_iso(S("STRATEGY_WEEKLY_AT")); return at is None or now - at >= dt.timedelta(days=7)

def weekly_day(now, tz):
    """v12 V4b step 10 (memo 3.10 THE REPORT (c)): True on the day Strategy's weekly line is DUE or already went out in the brief - the day, in `tz` (the morning message's
    own clock), whose morning message carries the credit's money line."""
    at = parse_iso(S("STRATEGY_WEEKLY_AT"))
    return _weekly_due(now) or at.astimezone(tz).date() == now.astimezone(tz).date()

def weekly(now=None, st=None):
    """THE WEEKLY LINE (every 7 days): the plan, the money, the mix, the risk words, the credit, what Strategy did and what is his."""
    from whatifs import governor as G, formats as FMT
    from whatifs.org import finance as FIN
    st = st or store(); now = now or now_utc()
    if not _weekly_due(now): return ""
    L, sh = effect("STANDARD_MAX_LONG_PER_MONTH", _cell("STANDARD_MAX_LONG_PER_MONTH"), now), S("SHORTS_PER_MONTH", int)
    sp = G.split(now); mf = G.month_fit(L, sh, now=now)
    money = f"it fits, Rs {mf['free_inr']:.0f} free (it buys moving seconds)" if mf["fits"] else (f"the money pays {sp['fit']} Shorts, not {sh}" if sp["fit"] < sh else f"Rs {-mf['free_inr']:.0f} short of it: the reserve and shorter Short clips bridge it until his budget tap")      # hook (the tools join part B, the desk's ruling: the count is never reduced)
    fm = " / ".join(f"{k} {v}" for k, v in sorted(FMT.shares().items())); sm = " / ".join(f"{k} {v}" for k, v in sorted(FMT.short_shares().items()))
    out = [f"Strategy, week of {now:%d %b}: the plan is {L} long videos and {sh} Shorts this month - {money}. Formats {fm}; Short formats {sm}."]
    cnt = counting(now)
    if cnt: out.append("Counting: " + ", ".join(cnt) + ".")
    rw = risk_words(now)
    if rw: out.append(rw)
    _lapse = iter(FIN.lapse_lines(now))                                                  # v12 V4b step 10 (memo 3.10 THE REPORT): the sentence of each OPEN line is finance.lapse_lines (one writer)
    for ls in (FIN.line_state(now) if FIN.on() else []):
        if ls["open"]: out += [w for w in [next(_lapse, "")] if w]
        if ls["open"]:                                                                  # v12 V4c step 5 (THE REPORT): each lane's share, what it bought, and the one reason the wide lanes are closed
            bl = ls.get("by_lane") or {}
            out.append("Lanes of that line: base Rs {base:.0f}, V4b lanes Rs {lanes_v4b:.0f}, doctor Rs {doctor:.0f}, gold Rs {gold:.0f}, exam Rs {exam:.0f}, explore Rs {explore:.0f}.".format(**{k: bl.get(k, 0.0) for k in ("base", "lanes_v4b", "doctor", "gold", "exam", "explore")}))
            if ls.get("bought"): out.append(f"It bought: {ls['bought']}.")
            if FIN.wide_why(now): out.append(f"The wide lanes are closed ({FIN.wide_why(now)}): about Rs {ls['will_lapse_inr']:.0f} of this line will lapse.")
    out.append("Spin-offs: switched off; they come back only rebuilt.")
    try:                                                                                 # v12 F314: the language lane's honest line, once a Short has been read by country
        from whatifs import hours as HRL
        if st.rows("LanguageWatch"): out += [w for w in [HRL.language_line(st)] if w]
    except Exception as x: log(f"language line skipped: {scrub(x)}", "WARN")
    cw = candidate_words(st)
    if cw: out.append(cw)
    rows = _rows(st); wk = [r for r in rows if r.get("rule") not in ("HAND", "WATCH", "RISK", "PROMISE", "SAVING") and r["state"] not in ("hand", "watch", "judged") and (parse_iso(r.get("ts")) or now) > now - dt.timedelta(days=7)]
    if wk:
        v = sum(1 for r in wk if r.get("observed")); x = sum(1 for r in wk if r["state"] in TAKEN_BACK + ("undone",)); w = len(wk) - v - x
        out.append(f"{len(wk)} decision(s) this week: {v} took effect, {w} not seen yet, {x} taken back.")
    else: out.append("No change this week: every setting is at its target.")
    hand = [r for r in rows if r["state"] == "hand" and (parse_iso(r.get("ts")) or now) > now - dt.timedelta(days=7)]
    if hand: out.append("Outside Strategy: " + ", ".join(f"{r['key']} = {r['new']}" for r in hand) + f" - counted as your own values and left alone for {S('STRATEGY_UNDO_FREEZE_DAYS', int)} days.")
    return " ".join(out)

def risk_words(now=None):
    """The risk words of the weekly line: the newest risk line (3.5), then the watch book's (memo 3.6, once it exists)."""
    rs = sorted([r for r in _rows() if r.get("rule") == "RISK"], key=lambda r: r["ts"]); out = f"Risk line: {rs[-1]['why']}." if rs else ""
    from whatifs.org import risk as RISK
    w = RISK.words(now); return (out + " " + w).strip() if w else out

def briefed(now=None, st=None):
    """Stamp `briefed` on every row the brief that just WENT carried (rows not later than the brief's own `now`), and the weekly line's clock."""
    if not on(): return 0
    st = st or store(); now = now or now_utc(); n = 0
    for r in _rows(st):
        if r.get("briefed") or r["state"] == "hand" or (parse_iso(r.get("ts")) or now) > now: continue
        if r["state"] in IN_FORCE + ("verified",) and not r.get("told"): continue      # not shown yet: not stamped
        _save(st, r, briefed=iso(now)); n += 1
    if _weekly_due(now): set_setting("STRATEGY_WEEKLY_AT", iso(now))
    set_setting("STRATEGY_BRIEFED_AT", iso(now))                                      # v12 V5 (RULINGS_U2b 1): the clock of the films' lines on the older path
    from whatifs.org import desk as DESK
    return n + DESK.briefed(now, st)

# ------------------------------------------------------------------ settling what the engine did
def _ticket_in_flight(key, st):
    from whatifs.org import memos as MEM
    return any(str((m.get("body") or {}).get("target")) == key for m in MEM.find(st, type="ticket"))

def _back(st, r, state, note, now):
    nums = dict(_js(r.get("numbers"), {}), engine_note=str(note)[:300])
    _save(st, r, state=state, numbers=nums, briefed=""); _follow(r, st, state, note)
    tries = [x for x in _rows(st) if x["key"] == r["key"] and x["state"] in ("refused", "rolled_back")]
    if state in ("refused", "rolled_back") and len(tries) >= 2:
        from whatifs.org import memos as MEM
        try:
            MEM.write({"type": "problem_memo", "from_dept": "D1", "to_depts": ["D12"], "subject": f"Strategy cannot move {r['key']}: two tries were taken back",
                       "body": {"what_failed": f"{r['key']}: {len(tries)} moves refused or rolled back by the engine ({str(note)[:200]})", "where": f"Decisions:{r['id']}", "attempt": 1,
                                "error_class": "strategy_stuck"},
                       "evidence": [{"source": f"Decisions:{r['id']}", "date": iso(now)[:10], "type": "own data"}], "dedupe_key": f"strategy_stuck|{r['key']}",
                       "done_when": f"a move of {r['key']} is verified"}, st, now)
        except Exception as e: log(f"strategy: the stuck memo was not written: {scrub(e)[:120]}", "WARN")
        _save(st, r, frozen_until=iso(now + dt.timedelta(days=S("STRATEGY_UNDO_FREEZE_DAYS", float))))

def _undo_memo(st, r, sent, note, now):
    """V4b step 0d: an Undo the engine refused STRATEGY_UNDO_SENDS_MAX times rests with this problem memo to the Engineering Wing (`_back`'s stuck
    memo, in the undo's words); settle closes it when the cell reads the value of his Undo."""
    from whatifs.org import memos as MEM
    try:
        MEM.write({"type": "problem_memo", "from_dept": "D1", "to_depts": ["D12"], "subject": f"Strategy cannot undo {r['key']}: {sent} undo tickets were refused",
                   "body": {"what_failed": f"{r['key']}: the owner's Undo of {r['id']} was refused {sent} times ({str(note)[:200]})", "where": f"Decisions:{r['id']}", "attempt": 1,
                            "error_class": "strategy_stuck"},
                   "evidence": [{"source": f"Decisions:{r['id']}", "date": iso(now)[:10], "type": "own data"}], "dedupe_key": f"strategy_stuck|undo|{r['id']}",
                   "done_when": f"{r['key']} reads {r['old']}"}, st, now)
    except Exception as e: log(f"strategy: the stuck memo was not written: {scrub(e)[:120]}", "WARN")

def settle(now=None, st=None):
    """Every row decided or applied takes the engine's word; an applied change whose effect differs from the decision's is taken back by a new ticket;
    a decision whose ticket is not on tab Memos is sent again at each review until it is written (stamp_resent stamps "resent" once it is), void when
    its ticket, written once more, is no longer on tab Memos, and void at once when its ticket cannot be written (U1b 210); the undo stack sends its
    next ticket (written here: an undo is his).
    Returns the tickets for the review's Out.memos (a re-sent decision, a take-back of a change without effect)."""
    from whatifs.org import execute as EX, memos as MEM
    st = st or store(); now = now or now_utc(); out = []
    for r in _rows(st):
        if r["state"] not in IN_FORCE: continue
        es = EX.state_of(r["ticket"], st)
        if es is None:
            age = now - (parse_iso(r.get("ts")) or now)
            if r["state"] == "decided" and age > dt.timedelta(hours=DECIDED_MAX_H) and not MEM.get(r["ticket"], st):
                nums = _js(r.get("numbers"), {})
                if not nums.get("resent"):
                    out.append(_ticket(r["key"], r["new"], r["old"], r["id"], f"strategy|{r['id']}", now))      # U1 fix 210 (open issue 239): "resent" is stamped by stamp_resent, AFTER the runner wrote it
                    try: tid = MEM.id_for(out[-1], st, now)                                  # U1b 210 (b): the writer's own check before it leaves settle - a ticket that can never be written costs no review its memos
                    except MEM.MemoError as e:
                        out.pop(); _back(st, r, "void", f"its ticket cannot be written ({(e.problems or [str(e)])[0]}): nothing changed", now); continue
                    if tid != r["ticket"]: _save(st, r, ticket=tid)                         # the row names the ticket it sends (as decide does), so stamp_resent can find it
                else: _back(st, r, "void", "its ticket is not on tab Memos after it was sent once more: nothing changed", now)      # U1b 210 (c): written once more, then gone
            continue
        state, note = es
        if state == "verified":
            _save(st, r, state="verified", numbers=dict(_js(r.get("numbers"), {}), engine_note=note[:300])); _follow(r, st, "verified")
            for m in MEM.find(st, type="problem_memo", from_dept="D1"):
                if m.get("dedupe_key") == f"strategy_stuck|{r['key']}":
                    try: MEM.resolve(m["id"], "D1", "repair_verified", f"Decisions:{r['id']}", "a move on that key was verified", st, now)
                    except Exception as e: log(f"strategy: the stuck memo was not closed: {scrub(e)[:120]}", "WARN")
        elif state == "refused" and EX.SLOTS_FULL in str(note): _back(st, r, "void", note, now)      # RUL-GJ2 J11-1: refused for room only - judged nothing, not a try of the key
        elif state in ("refused", "failed", "rolled_back"): _back(st, r, "rolled_back" if state == "rolled_back" else "refused", note, now)
        elif state == "applied":
            if r["state"] != "applied": _save(st, r, state="applied")
            if r.get("rule") != "TRIAL" and json.dumps(effect(r["key"], _cell(r["key"]), now)) != str(r.get("effect_after") or ""):      # a rulebook trial is no cell: the rulebook judges it
                _back(st, r, "no_effect", f"the running code would not do what was decided ({r['key']} = {_cell(r['key'])})", now)
                out.append(_ticket(r["key"], r["old"], r["new"], r["id"], f"strategy|noeffect|{r['id']}", now))
    for key in {r["key"] for r in _rows(st) if r["state"] == "undone"}:                          # the undo stack: one ticket at a time, newest first
        for r in sorted([x for x in _rows(st) if x["key"] == key and x["state"] == "undone"], key=lambda x: x["ts"], reverse=True):
            nums = _js(r.get("numbers"), {})
            if nums.get("undo_done"): continue
            if _cell(key) == str(r["old"]):
                _save(st, r, numbers=dict(nums, undo_done=iso(now)))
                if nums.get("undo_stuck"):                                          # V4b step 0d: the stuck memo closes with its proof
                    for sm in MEM.find(st, type="problem_memo", from_dept="D1"):
                        if sm.get("dedupe_key") == f"strategy_stuck|undo|{r['id']}":
                            try: MEM.resolve(sm["id"], "D1", "repair_verified", f"Decisions:{r['id']}", "the cell reads the value of his Undo", st, now)
                            except Exception as e: log(f"strategy: the undo's stuck memo was not closed: {scrub(e)[:120]}", "WARN")
                continue
            if _ticket_in_flight(key, st): break
            sent = int(nums.get("undo_sent", 0)); mx = S("STRATEGY_UNDO_SENDS_MAX", int)
            note = ((EX.state_of(nums["undo_ticket"], st) or ("", ""))[1] if nums.get("undo_ticket") else "") or "no reason was recorded"
            if mx and sent >= mx:                                                   # V4b step 0d: a refused undo is not sent for ever
                if not nums.get("undo_stuck"):
                    _save(st, r, numbers=dict(nums, undo_stuck=iso(now), undo_note=str(note)[:200]), briefed=""); _undo_memo(st, r, sent, note, now)
                break
            m = _ticket(key, r["old"], r["new"], r["id"], f"strategy|undo|{r['id']}|{sent}", now)
            try:
                t = MEM.write(m, st, now); again = {"undo_again": iso(now), "undo_note": str(note)[:200]} if (mx and sent >= 1) else {}
                _save(st, r, numbers=dict(nums, undo_sent=sent + 1, undo_ticket=t["id"], **again), **({"briefed": ""} if again else {}))
            except Exception as e: log(f"strategy: an undo ticket was not written: {scrub(e)[:120]}", "WARN")
            break
    return out

def hands(now=None, st=None):
    """A portfolio cell that is neither its default, nor the `new` of the newest row in force for that key, nor the value of a hand row: his own value -
    recorded once as a row 'hand', frozen STRATEGY_UNDO_FREEZE_DAYS."""
    st = st or store(); now = now or now_utc(); rows = _rows(st); out = []
    for key in PORTFOLIO:
        v = _cell(key)
        if v == str(DEFAULTS.get(key, ("",))[0]).strip(): continue
        live = [r for r in rows if r["key"] == key and r["rule"] != "HAND" and (r["state"] in IN_FORCE + ("verified", "no_effect")
                or (r["state"] == "undone" and not _js(r.get("numbers"), {}).get("undo_done")))]            # a change of ours still on its way in or out is no hand
        nw = sorted(live, key=lambda r: r["ts"])[-1] if live else None
        if nw and (str(nw["new"]) == v or (nw["state"] == "no_effect" and str(nw["old"]) == v)): continue      # V4's finish C7: a take-back of ours is no hand
        if any(r["key"] == key and r["state"] == "hand" and str(r["new"]) == v for r in rows): continue
        out.append(hand(key, v, now, st))
    return out

def hand(key, value, now=None, st=None):
    """His own value of a portfolio key (a cell set by hand, or the dashboard's tap): one row 'hand', the key frozen for STRATEGY_UNDO_FREEZE_DAYS."""
    st = st or store(); now = now or now_utc()
    prev = [r for r in _rows(st) if r["key"] == key]; old = str(prev[-1]["new"]) if prev else str(DEFAULTS.get(key, ("",))[0])
    row = {"id": _did("HAND", key, old, value, now), "ts": iso(now), "rule": "HAND", "key": key, "old": old, "new": str(value), "why": "your own value",
           "numbers": "{}", "effect_before": "", "effect_after": "", "prediction": "", "ticket": "", "state": "hand", "told": "",
           "frozen_until": iso(now + dt.timedelta(days=S("STRATEGY_UNDO_FREEZE_DAYS", float))), "observed": "", "scored": "", "briefed": ""}
    if any(r["id"] == row["id"] for r in prev): return row
    st.append(TAB, [row]); return row

# ------------------------------------------------------------------ D1's run `review`
def _disposition(m):
    t = m.get("type")
    if t == "owner_memo": return ("deferred", "answered on the owner's desk: it closes with its answer")
    if t in ("performance_memo", "decision_memo"): return ("deferred", "read by Strategy: counted in this review's numbers")
    if t == "problem_memo": return ("deferred", f"read by Strategy: {(m.get('body') or {}).get('error_class') or 'the problem'} is repaired by its own department; counted in the week's line")
    return ("deferred", f"read by Strategy: a {t} is not Strategy's to close")

def stamp_resent(output, brief=None, st=None, now=None):
    """U1 fix 210 (open issue 239), U1b 210 (a): the review's settle step - the runner calls it after its EMIT step (runner.run: EMIT, then settle), also
    when EMIT dropped every memo of the run as invalid. So a decision whose ticket settle() sent once more is stamped "resent" only when that ticket IS
    on tab Memos now (`MEM.get`, settle's own test); otherwise nothing is stamped and one WARN names it: it is sent again at the next review, never void
    for a ticket that was not written. A decision stamped "resent" whose ticket is no longer on tab Memos at a later settle is void. No memo to close."""
    from whatifs.org import memos as MEM
    st = st or store(); now = now or now_utc()
    for did in (output or {}).get("resent") or []:
        r = next((x for x in _rows(st) if x["id"] == did), None)
        if r is None: log(f"strategy: decision {did}: re-sent, but no such row on tab {TAB}: nothing stamped", "WARN"); continue      # RUL-SWEEP-U1: an unknown id is never dropped without a trace
        nums = _js(r.get("numbers"), {})
        if MEM.get(r["ticket"], st) is None:
            if not nums.get("resent"): log(f"strategy: decision {did}: its re-sent ticket was not written in this review: it is sent again at the next", "WARN")
            continue
        if not nums.get("resent"): _save(st, r, numbers=dict(nums, resent=iso(now)))
    return []

def review(brief):
    """D1's run `review` (cli.strategy_round, in the daily learning job): settle, hands, the watch book and the intake (later steps), then at most ONE
    decision; every inbound memo dispositioned. Returns an Out: the decision's ticket goes out through the runner."""
    from whatifs.org.runner import Out
    brief.take()                                                                   # the runner's contract: a department run takes its playbook (D1 decides by rule)
    st = store(); now = now_utc()
    try: risks, risk_memos = book(now, st)                                   # the watch book first, alone: a fault elsewhere never keeps the uploads open (V4's finish C14)
    except Exception as e: log(f"strategy: the watch book failed: {scrub(e)[:160]}", "WARN"); risks, risk_memos = 0, []
    resend = settle(now, st)
    hs = hands(now, st)
    judge(now, st); observe(now, st)
    cands = intake(now, st)
    c, refused = next_move(now, st); memos = list(resend) + list(risk_memos); decided = 0
    if c: _row, memo = decide(c, now, st); memos.append(memo); decided = 1
    elif not (S("STRATEGY_ONE_A_DAY", bool) and _moved_today(_rows(st), now)) and _moves_this_week(_rows(st), now) < S("STRATEGY_MOVES_PER_WEEK", int):
        tc = trial_move(now, st)
        if tc:
            _row, memo = decide_trial(tc, now, st)
            if memo: memos.append(memo); decided = 1
    cnt = counting(now)
    set_setting("STRATEGY_TODAY", json.dumps({"at": iso(now), "refused": refused[:3], "counting": cnt}))
    acts = {m["id"]: _disposition(m) for m in getattr(brief, "memos", None) or []}
    return Out(output={"decided": c, "refused": refused, "hands": len(hs), "resent": [m["body"]["decision_ref"] for m in resend]}, memos=memos, memo_actions=acts,
               measures={"decisions": decided, "refused": len(refused), "counting": len(cnt), "risks": risks, "candidates": len(cands), "hands": len(hs)})

def book(now=None, st=None):
    """The watch book's pass (memo 3.6): (rows written, memos for Out.memos)."""
    from whatifs.org import risk as RISK
    return RISK.run(now, st)

# ------------------------------------------------------------------ THE ARM BOOK (tab Candidates; rule TRIAL)
CAND = "Candidates"
TRIAL_ROLES = {"showrunner": "D4", "writer": "D4", "packager": "D4", "director": "D4"}         # a rulebook role names no department: the creative lead executes it

POLICY_HOSTS = ("support.google.com", "www.youtube.com", "blog.youtube")       # audit V4 F11: YouTube's own pages - a reading of any other page is no policy reading

POLICY_PAGES = ("https://support.google.com/youtube/", "https://www.youtube.com/howyoutubeworks/", "https://blog.youtube/")      # YouTube's own pages ABOUT its rules - never a watch page, a channel or a search (RULINGS_U2d 1's three, kept here so the door and the Council read ONE list)

def policy_read(p):
    """A candidate's policy reading (item 65, item 146): {url, date, sentence} - WHICH page of YouTube's own was read, WHEN, and the sentence relied on - or None."""
    import datetime as _dt, re as _re
    if not isinstance(p, dict): return None
    url, day, sent = (str(p.get(k) or "").strip() for k in ("url", "date", "sentence"))
    m = _re.match(r"https://([^/?#]+)", url)
    if not url.startswith(POLICY_PAGES): return None
    try: _dt.date.fromisoformat(day)
    except Exception: return None
    if not m or m.group(1).lower() not in POLICY_HOSTS or len(day) != 10 or not (20 <= len(sent) <= 400): return None
    return {"url": url[:300], "date": day, "sentence": sent}

def file(c, now=None, st=None):
    """The ONE writer of tab Candidates. Refused without a dated source or without the policy read first; parked when nothing can execute it; a hand
    candidate waits for his desk. The same id twice is a no-op. Returns the row."""
    from whatifs.org import levers as LV
    st = st or store(); now = now or now_utc(); kind = str(c.get("kind") or "").strip(); title = str(c.get("title") or "").strip()[:120]
    cid = "CAN-" + hashlib.sha1(f"{kind}|{title}".encode("utf-8")).hexdigest()[:10]
    old = next((r for r in st.rows(CAND) if r.get("id") == cid), None)
    if old: return old
    src = [x for x in (c.get("sources") or []) if isinstance(x, dict) and str(x.get("url") or "").strip() and str(x.get("date") or "").strip()]
    how = c.get("how") if isinstance(c.get("how"), dict) else {}
    pol = policy_read(c.get("policy"))
    if kind not in ("machine", "hand", "subject", "name"): state = "refused: unknown kind"
    elif not src: state = "refused: no dated source"
    elif pol is None: state = "refused: no policy reading"
    elif kind == "hand": state = "for his desk (B9)"
    elif kind != "machine" or how.get("lever_class") not in ("B", "C") or not how.get("target"): state = "parked: nothing in the pipeline can execute it yet"
    elif how["lever_class"] == "C" and (isinstance(how.get("value"), dict) and how["value"].get("for") == "short"): state = "parked: a rulebook trial is judged on long videos only"
    elif how["lever_class"] == "C" and str(how["target"]).split(":", 1)[-1] not in TRIAL_ROLES: state = f"parked: {how['target']} is no rulebook role"
    elif how["lever_class"] == "B" and not LV.owner_of(str(how["target"])): state = f"parked: {how['target']} is not a lever"
    else: state = "filed"
    # code review C18 (5): the policy reading is never cut - a cut dump is no JSON; policy_read bounds its parts (an address <= 300, a sentence <= 400 characters)
    row = {"id": cid, "ts": iso(now), "kind": kind, "title": title, "how": json.dumps(how, sort_keys=True)[:2000], "sources": json.dumps(src)[:1000],
           "policy": json.dumps(pol, ensure_ascii=False) if pol else str(c.get("policy") or "")[:200], "filed_by": str(c.get("filed_by") or "")[:40], "state": state, "ticket": "", "note": ""}
    st.append(CAND, [row]); return row

def _filed(now=None, st=None):
    """The candidates to file today: what the Observatory's patterns became on a "test" verdict of the Board (V5 step 8; nothing while it is off),
    and after them, in fake mode with ARM_STAND_IN_ON, the stand-in list."""
    from whatifs.core import FAKE
    from whatifs import observatory as OBS
    out = OBS.tested(st, now=now) if OBS.on() else []                         # FIX-V5b (CR 16): read on the Sheet that file() writes to
    if FAKE and S("ARM_STAND_IN_ON", bool):
        from whatifs import fakes as FK
        out += FK.features()
    return out

def intake(now=None, st=None):
    st = st or store(); return [file(c, now, st) for c in _filed(now, st)]

def trial_move(now=None, st=None):
    """RULE TRIAL - ONE TRIAL AT A TIME: with no candidate in trial and none opened in the last TRIAL_GAP_DAYS, the oldest filed machine candidate."""
    st = st or store(); now = now or now_utc(); cs = st.rows(CAND)
    if any(r.get("state") == "trial" for r in cs): return None
    lim = now - dt.timedelta(days=S("TRIAL_GAP_DAYS", float))
    if any(r.get("rule") == "TRIAL" and (parse_iso(r.get("ts")) or now) > lim for r in _rows(st)): return None
    full = _slots_full()      # RUL-GJ2 J11-1: a rulebook arm waits in the queue while every trial slot is in use - never sent to be refused for room
    return next((r for r in sorted(cs, key=lambda r: str(r.get("ts") or "")) if r.get("state") == "filed" and r.get("kind") == "machine"
                 and not (full and str(_js(r.get("how"), {}).get("target") or "").startswith("playbook:"))), None)

def _slots_full():
    """RUL-GJ2 J11-1: every rulebook trial slot is in use - the executor's own count (playbook rows of status trial against PB.MAX_TRIALS)."""
    from whatifs import playbook as PB
    return sum(1 for r in PB.rows() if r.get("status") == "trial") >= PB.MAX_TRIALS

def decide_trial(cand, now=None, st=None):
    """The candidate becomes a decision: class C - a ticket from D1 to D4 (the rulebook's role names no department); class B - its lever, through the
    three gates. Returns (row, memo) or (None, None) with the candidate parked or refused in words."""
    from whatifs.org import levers as LV, memos as MEM
    st = st or store(); now = now or now_utc(); how = _js(cand.get("how"), {}); metric = how.get("metric") if how.get("metric") in METRICS else "shorts_engaged_first_days"
    did = _did("TRIAL", cand["id"], "", str(how.get("target")), now)
    if how.get("lever_class") == "B":
        key, old, new = str(how["target"]), _cell(str(how["target"])), str(how.get("value"))
        why = LV.check(LV.owner_of(key), key, new)["why"]
        if not why and effect(key, old, now) == effect(key, new, now): why = f"{key} {old} -> {new} changes nothing the code does"
        n0, n1 = _plan_need(key, old, now), _plan_need(key, new, now)
        if not why and n0 is not None and n1["need_inr"] > n0["need_inr"] and not n1["fits"]: why = f"the month would need Rs {n1['need_inr']:.0f} and has Rs {n1['room_inr']:.0f}"
        if why: st.update(CAND, "id", cand["id"], {"state": f"not taken: {why}"[:200]}); return None, None
        memo = _ticket(key, new, old, did, f"strategy|{did}", now, words=f"trial of a candidate: {cand['title']}")
    else:
        key, old, new = str(how["target"]), "", str((how.get("value") or {}).get("rule") or "")[:240]
        memo = {"type": "ticket", "from_dept": "D1", "to_depts": [TRIAL_ROLES[key.split(":", 1)[1]]], "subject": f"Strategy: try a candidate in the rulebook: {cand['title']}"[:200],
                "body": {"lever_class": "C", "target": key, "value": how.get("value"), "acceptance_test": f"the rulebook trial runs on the next long videos and is judged on its own metric ({(how.get('value') or {}).get('metric')})"[:400],
                         "rollback": "retire the rule from the rulebook", "decision_ref": did},
                "dedupe_key": f"strategy|{did}", "done_when": "the engine verified the trial or retired it"}
    row = {"id": did, "ts": iso(now), "rule": "TRIAL", "key": key, "old": old, "new": new, "why": f"a candidate from the arm book: {cand['title']}", "numbers": json.dumps({"candidate": cand["id"]}),
           "effect_before": json.dumps(old), "effect_after": json.dumps(new), "ticket": MEM.id_for(memo, st, now), "state": "decided", "told": "", "frozen_until": "",
           "prediction": json.dumps({"metric": metric, "board": "shorts" if metric.startswith("shorts") else "hours", "direction": "up", "horizon_videos": 8, "baseline": METRICS[metric](now), "read_on": ""}),
           "observed": "", "scored": "", "briefed": ""}
    st.append(TAB, [row]); st.update(CAND, "id", cand["id"], {"state": "trial", "ticket": row["ticket"]}); return row, memo

def _follow(r, st, state, note=""):
    """A TRIAL row's candidate follows its ticket: dropped (refused, failed, rolled back), filed again (refused for room only - RUL-GJ2) or running since its date (verified)."""
    if r.get("rule") != "TRIAL": return
    cid = _js(r.get("numbers"), {}).get("candidate")
    if not cid: return
    from whatifs.org import execute as EX
    if state == "void" and EX.SLOTS_FULL in str(note): st.update(CAND, "id", cid, {"state": "filed", "ticket": ""}); return      # RUL-GJ2 J11-1: back in the queue, the same row (a type is filed once)
    st.update(CAND, "id", cid, {"state": (f"running since {iso()[:10]}" if state == "verified" else f"dropped: {note}")[:200]})

def candidate_words(st=None):
    cs = (st or store()).rows(CAND); parked = sum(1 for r in cs if str(r.get("state") or "").startswith("parked")); desk = sum(1 for r in cs if r.get("state") == "for his desk (B9)")
    return f"{parked} candidate(s) parked, {desk} for your desk." if (parked or desk) else ""

# ------------------------------------------------------------------ what production DID (a later review fills `observed`; never the gate's arithmetic)
def observe(now=None, st=None):
    """SLOTS: the long videos with a slot in the decision's month (once that month is over); SPLIT: the Shorts made in it; a share: the formats of the next
    ten made after the decision; CREDIT: `asked` of the next Short's write run. The weekly line counts "took effect" from this column."""
    from whatifs import shorts2 as SH
    st = st or store(); now = now or now_utc(); n = 0
    eps = st.rows("Episodes"); sps = st.rows("Specials")
    for r in _rows(st):
        if r.get("observed") or r["state"] not in ("applied", "verified") or r.get("rule") in ("HAND", "RISK"): continue
        t = parse_iso(r.get("ts")) or now; mk = t.strftime("%Y-%m"); over = (now.year, now.month) != (t.year, t.month); obs = None
        if r["rule"] == "SLOTS" and over:
            obs = {"long_videos": sum(1 for e in eps if str(e.get("slot_et") or "").startswith(mk) and str(e.get("status") or "").upper() not in ("KILLED", "FAILED", "SKIPPED"))}
        elif r["rule"] == "SPLIT" and over:
            obs = {"shorts_made": SH.made_this_month(t)}
        elif r["key"].startswith("FORMAT_SHARE_"):
            after = [_js(e.get("draw_json"), {}).get("format") for e in sorted(eps, key=lambda e: str(e.get("created") or e.get("slot_et") or "")) if str(e.get("slot_et") or "") > r["ts"]]
            after = [f for f in after if f][:10]
            if len(after) == 10: obs = {f: after.count(f) for f in sorted(set(after))}
        elif r["key"].startswith("SHORT_SHARE_"):
            after = [x.get("format") for x in sorted(sps, key=lambda x: str(x.get("ts") or "")) if str(x.get("ts") or "") > r["ts"] and x.get("format")][:10]
            if len(after) == 10: obs = {f: after.count(f) for f in sorted(set(after))}
        elif r["rule"] == "CREDIT":
            ss = sorted((x for x in st.rows("Takeaways") if x.get("dept") == "D14" and x.get("trigger") == "write" and str(x.get("ts") or "") > r["ts"]
                         and "asked" in _js(x.get("measures"), {})), key=lambda x: str(x.get("ts") or ""))
            if ss: obs = {"asked": _js(ss[0].get("measures"), {}).get("asked")}                    # V4's finish C4 (P9): the write run's own measures (tab Takeaways), never the stored lines
        if obs is not None: _save(st, r, observed=obs); n += 1
    return n

# ------------------------------------------------------------------ UNDO (the whole stack)
def undo(did, now=None, st=None):
    """His tap on a decision's Undo: every later decision still in force on that key, newest first, then itself - all undone at once, frozen 28 days; the
    first ticket goes now, the rest one at a time (settle). The answer is built from what the engine returned."""
    from whatifs.org import execute as EX, memos as MEM, schemas as SC
    st = st or store(); now = now or now_utc(); rows = _rows(st); me = next((r for r in rows if r["id"] == did), None)
    if me is None: return f"no decision {did}"
    if me["state"] == "undone": return f"{did} was already taken back"
    stack = sorted([r for r in rows if r["key"] == me["key"] and r["state"] in IN_FORCE + ("verified",) and r["ts"] >= me["ts"] and r["rule"] != "HAND"], key=lambda r: r["ts"], reverse=True)
    if me not in stack: stack.append(me)
    fz = iso(now + dt.timedelta(days=S("STRATEGY_UNDO_FREEZE_DAYS", float))); answers = []
    first = stack[0]; es = EX.state_of(first["ticket"], st) if first.get("ticket") else None
    for r in stack: _save(st, r, state="undone", frozen_until=fz, briefed=r.get("briefed") or iso(now))
    try:
        if es is None or es[0] in EX.WAITING:
            t0 = MEM.get(first["ticket"], st) if first.get("ticket") else None
            if t0 is not None and t0["status"] in SC.LIVE: MEM.reject(first["ticket"], "owner", "undone by the owner from the strategy message", st, now)
            ans = "undone: it had not been changed yet"; _save(st, first, numbers=dict(_js(first.get("numbers"), {}), undo_done=iso(now)))
        elif es[0] in EX.FLYING:
            MEM.reject(first["ticket"], "owner", "undone by the owner from the strategy message", st, now); EX.reconcile(st, now)
            ans = f"undone: {first['key']} is back at {first['old']}" if _cell(first["key"]) == str(first["old"]) else f"undone: {first['key']} goes back to {first['old']} between videos"
        else:
            m = _ticket(first["key"], first["old"], first["new"], first["id"], f"strategy|undo|{first['id']}|0", now, urgency="P1")
            t = MEM.write(m, st, now); _save(st, first, numbers=dict(_js(first.get("numbers"), {}), undo_sent=1, undo_ticket=t["id"])); EX.engine_tick(st, now)
            e2 = EX.state_of(t["id"], st)
            if e2 and e2[0] in ("refused", "failed"): ans = f"the engine refused: {e2[1]}"
            elif _cell(first["key"]) == str(first["old"]): ans = f"undone: {first['key']} is back at {first['old']}"
            else: ans = f"undone: {first['key']} goes back to {first['old']} between videos"
    except Exception as e:
        log(f"strategy: undo of {did} did not finish: {scrub(e)[:160]}", "WARN"); ans = f"undone: {first['key']} goes back to {first['old']} after the next daily review (the change did not finish now)"
    answers.append(ans)
    later = [r["id"] for r in stack if r["id"] != did]
    if later: answers.append("taken back with it: " + ", ".join(later))
    return "; ".join(answers)

def _answer(row, choice):
    parts = str(choice or "").split()
    if len(parts) >= 3 and parts[0].upper() == "STRATEGY" and parts[1].upper() == "UNDO": return undo(parts[2])
    return "recorded"

def register():
    from whatifs import notify as NT
    NT.register("strategy", on_answer=_answer)

# ------------------------------------------------------------------ V4c step 10: ACT OR EXPLAIN, THE SCORECARD, THE COMPANY LINE (item 151 (6), (7))
# A finding is a thing the organisation was told or found; it is closed by an ACTION (a ticket or decision that cites it) or a REASON written down
# (at least REASON_MIN characters). Source -> the days of its cycle (None = the memo's own SLA in schemas.py). Closed data: a test pins the keys.
FINDING_SOURCES = {"watch": 7, "auditor": 7, "memo": None, "desk": 7, "exam": 30, "screen": 30}
FINDING_MEMO_TYPES = ("problem_memo", "research_memo", "assessment_memo")      # memos addressed to C
REASON_MIN = 20
CLOSE_WORDS = ("LATER", "NO")                                                   # a decision memo of C that opens with one of these is a written reason (step 11), any other verb is an action
VERDICTS = ("TEST FIRST", "LATER", "DO", "NO")                                  # C's words on a decision memo (step 11); one parser for step 10 and step 11
DO_NOT = ("DO NOT", "DON'T", "DON\u2019T", "DONT", "DO NOTHING")               # RUL-V4c2K R3: C's "do not" is C's NO, never DO
NO_ACTION = ("refused", "failed", "dry")                                      # RUL-V4c2K R4: a ticket refused or failed changed nothing: it is no action on its finding (item 151 (6)); K8b-5 reader 9: a dry run (organisation builds off) wrote it down and started nothing
ROUND_CLOSES_NOT = ("act or explain:", "a change without a cost line:")        # live issues the CEO's round cannot close: cli.strategy_catch_up ignores them (RUL-U3af 4)

def verdict(body):
    """C's word on a decision memo body: the verdict its `decision` opens with, '' for none (RUL-U3af 1 (c): step 10's closure and step 11's gate share it)."""
    d = str((body or {}).get("decision") or "").strip().upper()
    if any(d == n or any(d.startswith(n + c) for c in " :,.-") for n in DO_NOT): return "NO"      # RUL-V4c2K R3: read before VERDICTS ("DO NOT" begins with "DO ")
    return next((v for v in VERDICTS if d == v or any(d.startswith(v + c) for c in " :,.-")), "")
ENDING = "The aim is recorded; nothing here is a promise."                      # item 117: the company line promises nothing

def _born(v, now): return parse_iso(v) or now

def _names(fid, text):
    """True when `text` names the id `fid` whole: DESK-7 is not named by DESK-71, W1 not by W12 (CODEREVIEW_V4c2b_1 CR5)."""
    import re
    return re.search(r"(?<![\w-])" + re.escape(fid) + r"(?![\w-])", text) is not None

def _closure(fid, st):
    """(action, reason) of one finding: the id of a ticket or decision that cites it; the why of a LATER / NO decision memo of C that cites it (RUL-U3af 1: the one channel)."""
    from whatifs.org import memos as MEM
    action, reason = "", ""
    for t in st.rows("Tickets"):
        if str(t.get("decision_ref") or "") == fid and str(t.get("id") or "") and str(t.get("state") or "") not in NO_ACTION: action = str(t["id"]); break
    rows = st.rows(TAB)
    if not action:
        for r in rows:
            if r.get("rule") != "WATCH" and r.get("id") and _names(fid, str(r.get("numbers") or "") + " " + str(r.get("why") or "")): action = str(r["id"]); break
    for m in MEM.find(st, live=False, type="decision_memo"):
        b = m.get("body") or {}
        if fid not in [str(x) for x in (b.get("memos_cited") or [])]: continue
        if verdict(b) in CLOSE_WORDS: reason = max([reason, str(b.get("why") or "").strip()], key=len)
        elif not action: action = str(m["id"])
    return action, reason

def _candidates(now, st):
    """(source, key, id, born, due, own action) of every open finding the sources hold."""
    from whatifs.org import memos as MEM, schemas as SC, registry as REG
    out = []; days = FINDING_SOURCES
    for r in st.rows(TAB):                                                         # the watch book's rows in state watch (V4's four, drift, dept_line, the register's)
        if r.get("rule") == "WATCH" and r.get("state") == "watch" and r.get("id"):
            b = _born(r.get("ts"), now); out.append(("watch", str(r.get("key") or ""), str(r["id"]), b, b + dt.timedelta(days=days["watch"]), str(r.get("ticket") or "")))
    for m in MEM.rows(st):                                                         # problem, research and assessment memos addressed to C: their own SLA
        if m["type"] in FINDING_MEMO_TYPES and "C" in (m.get("to_depts") or []) and m["status"] in SC.LIVE and "C" not in REG.PENDING:      # RUL-U3af 7: counted once B6 wires C
            b = _born(m.get("created"), now); sla = SC.TYPES.get(m["type"], {}).get("resolve_h") or 168
            out.append(("memo", m["type"], m["id"], b, parse_iso(m.get("sla_due")) or b + dt.timedelta(hours=sla), ""))
    for r in st.rows("Owner_Desk"):                                                # his inputs the desk answered TAKEN
        if r.get("verdict") == "TAKEN" and str(r.get("n") or ""):
            b = _born(r.get("ts"), now); out.append(("desk", "desk", f"DESK-{r['n']}", b, b + dt.timedelta(days=days["desk"]), str(r.get("ticket") or r.get("memo") or "")))
    newest = {}
    for r in sorted(st.rows("Exams"), key=lambda r: str(r.get("ts"))): newest[str(r.get("card"))] = r
    for card, r in newest.items():                                                 # a card whose newest exam failed
        try: failed = float(r.get("score_code_pct") or 0) < S("EXAM_PASS_PCT", float)
        except (TypeError, ValueError): failed = False
        if failed and r.get("id"): b = _born(r.get("ts"), now); out.append(("exam", card, str(r["id"]), b, b + dt.timedelta(days=days["exam"]), ""))
    for r in st.rows("Core_Screens"):                                              # a refused screen
        if r.get("verdict") == "refused" and str(r.get("hash") or ""):
            b = _born(r.get("ts"), now); out.append(("screen", str(r.get("item") or ""), f"SCREEN-{r['hash']}", b, b + dt.timedelta(days=days["screen"]), ""))
    for r in st.rows(TAB):                                                         # the auditor's findings (step 13): rule AUDIT, state watch, 7 days
        if r.get("rule") == "AUDIT" and r.get("state") == "watch" and r.get("id"):
            b = _born(r.get("ts"), now); out.append(("auditor", str(r.get("key") or ""), str(r["id"]), b, b + dt.timedelta(days=days["auditor"]), ""))
    return out

def findings(now=None, st=None):
    """Rows {id, source, born, due, action, reason} of every open finding; a watch row the watch itself cleared is closed."""
    st = st or store(); now = now or now_utc(); out = []
    judged = [r for r in st.rows(TAB) if r.get("rule") == "WATCH" and r.get("state") == "judged" and "cleared" in str(r.get("why") or "")]
    for src, key, fid, born, due, own in _candidates(now, st):
        cleared = {r["key"] for r in judged if str(r.get("ts") or "") >= iso(born)}
        if src == "watch" and key in cleared: continue
        action, reason = _closure(fid, st)
        out.append({"id": fid, "source": src, "born": iso(born), "due": iso(due), "action": own or action, "reason": reason})
    return out

def changes(now=None, st=None):
    """One row a verified or flying change of the month: {what, dept, est_inr, measured_inr, budget, number, before, after, size}. est_inr is the case's cost (step 11), None
    without one; measured_inr is the Cost_Log rows of the ticket (0 for a lever)."""
    from whatifs.org import execute as EX, memos as MEM, registry as REG
    st = st or store(); now = now or now_utc(); ym = iso(now)[:7]; out = []; spent = {}
    for r in st.rows("Cost_Log"):
        try: spent[str(r.get("episode_id"))] = spent.get(str(r.get("episode_id")), 0.0) + float(r.get("measured_inr") or r.get("inr") or 0)
        except (TypeError, ValueError): pass
    for t in EX._rows(st):
        if t["state"] not in ("verified",) + EX.FLYING or (t.get("updated") or t.get("created") or "")[:7] != ym: continue
        m = MEM.get(t["id"], st); case = ((m or {}).get("body") or {}).get("case"); est = None
        if isinstance(case, dict) and case.get("cost_inr") not in (None, ""):
            try: est = float(case["cost_inr"])
            except (TypeError, ValueError): est = None
        cap = (REG.DEPTS.get(t["dept"]) or {}).get("cap_inr")
        out.append({"what": f"{t['target']}: {t['old']} -> {t['new']}", "dept": t["dept"], "est_inr": est, "measured_inr": round(spent.get(t["id"], 0.0), 2),
                    "budget": f"{t['dept']} cap Rs {cap}" if cap else f"{t['dept']} (no thinking cap)", "number": t["id"], "before": t["old"], "after": t["new"],
                    "size": str(EX.size_of(t, st)) if hasattr(EX, "size_of") else ""})
    return out

def promise(dept, now=None, st=None):
    """V4c step 11 (item 158 (3)): kept / (kept + missed) x 100 over the department's newest 10 READ promises (rule PROMISE, state kept or missed, newest by the date it was
    read); None under 4 of them."""
    st = st or store(); now = now or now_utc(); read = []
    for r in st.rows(TAB):
        if r.get("rule") != "PROMISE" or r.get("state") not in ("kept", "missed") or _js(r.get("numbers"), {}).get("dept") != dept: continue
        read.append((str(r.get("scored") or r.get("ts") or ""), r["state"]))
    read = sorted(read, reverse=True)[:10]
    return None if len(read) < 4 else round(100.0 * sum(1 for _, s in read if s == "kept") / len(read), 1)

def scorecard(now=None, st=None):
    """The month's scorecard (the month's brief, the Plan tab): findings, acted, explained, late; changes kept, undone; promise accuracy; the auditor's findings."""
    from whatifs.org import execute as EX, registry as REG
    st = st or store(); now = now or now_utc(); ym = iso(now)[:7]
    fs = [f for f in findings(now, st) if f["born"][:7] == ym]
    acted = [f for f in fs if f["action"]]; explained = [f for f in fs if not f["action"] and len(str(f["reason"] or "").strip()) >= REASON_MIN]
    late = [f for f in fs if f["due"] < iso(now) and not f["action"] and len(str(f["reason"] or "").strip()) < REASON_MIN]
    ts = [t for t in EX._rows(st) if (t.get("updated") or t.get("created") or "")[:7] == ym]
    return {"month": ym, "findings": len(fs), "acted": len(acted), "explained": len(explained), "late": len(late),
            "changes_kept": sum(1 for t in ts if t["state"] == "verified"), "changes_undone": sum(1 for t in ts if t["state"] == "rolled_back"),
            "promise_accuracy": {d: promise(d, now, st) for d in REG.DEPTS}, "auditor": _auditor_line(now, st)}      # step 13: the auditor's findings and its grade

def _auditor_line(now, st):
    try:
        from whatifs.org import audit as AUD
        return AUD.line(now, st)
    except Exception as e: log(f"strategy: the auditor's line was not read: {scrub(e)[:100]}", "WARN"); return "not yet read"

def company_line(now=None):
    """The monthly review's company line: spend, revenue, profit, cost per 1,000 engaged views, revenue per video, the road to the Partner Programme.
    A figure that is not known is the word 'unknown', never 0."""
    from whatifs import governor as G, scoreboard as SB
    now = now or now_utc(); st = store(); spend = G.own_spend_inr(now)
    last = (now.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    mine = [r for r in st.rows("Revenue_Log") if G.month_key(r.get("month", "")) == last and str(r.get("inr_received") or "").strip()]
    revenue = sum(G.money_num(r.get("inr_received")) for r in mine) if mine else None
    rev = "unknown" if revenue is None else f"Rs {revenue:,.0f}"
    profit = "unknown (revenue is last month's, his spend is this month's so far: no closed month holds both)"      # RUL-U3af 3: one window or unknown
    engaged = STR_METRIC("shorts_engaged_90d", now)
    per_k = "unknown" if not engaged else f"Rs {spend / engaged * 1000:,.2f}"
    lg, sh = uploads(now, 28, st)
    per_v = "unknown" if revenue is None or lg + sh == 0 else f"Rs {revenue / (lg + sh):,.0f}"
    bar = SB.bars(now); rows = SB._rows(); lastrow = rows[-1] if rows else {}
    def fig(v, bar_v): return f"{'unknown' if v is None else format(v, ',.0f')} of {float(bar_v):,.0f}"
    road = (f"Road to the Partner Programme: subscribers {fig(SB._num(lastrow.get('subs'), int), bar.get('subs') or 0)}; then watch hours "
            f"{fig(SB._num(lastrow.get('hours'), float), bar.get('hours') or 0)} or Shorts views that count {fig(SB._num(lastrow.get('shorts_90'), float), bar.get('shorts') or 0)}.")
    return (f"His spend this month Rs {spend:,.0f}; last month's revenue {rev}; profit {profit}; cost per 1,000 engaged views {per_k} (this month's spend over the last 90 days' engaged Shorts views); revenue per video {per_v} (last month's revenue over the last 28 days' uploads). {road} {ENDING}")

def STR_METRIC(name, now):
    """A strategy metric read, None when it cannot be read."""
    try: return METRICS[name](now)
    except Exception as e:
        log(f"strategy: metric {name} not read: {scrub(e)[:100]}", "WARN"); return None

# ------------------------------------------------------------------ check strategy_live (the script gate)
def _not_judged(now=None):
    """U1b finding 9: check strategy_live's not-judged conditions, ONE reading for the check and for the brief's old-word line - the check's N/A answer
    ([], {}, the reason in words), or None when the review's age is judged. Strategy off, the organisation off, the Execution Engine off, the
    organisation younger than STRATEGY_STALE_H."""
    from whatifs.org import runner as ORG
    if not on(): return [], {}, "Strategy is switched off (STRATEGY_ON)"
    if not ORG.on(): return [], {}, "organisation switched off"
    from whatifs.org import execute as EX
    if not EX.on(): return [], {}, "the Execution Engine is switched off (EXEC_ON): Strategy cannot decide, so it does not review"
    now = now or now_utc(); since = parse_iso(S("ORG_SINCE"))
    if not since or now - since < dt.timedelta(hours=S("STRATEGY_STALE_H", float)):
        return [], {}, f"Strategy has not reviewed yet: the organisation started {round((now - since).total_seconds() / 3600) if since else 0} h ago"
    return None

def live_issues(st=None, now=None):
    """(problems, stats, na) for check strategy_live."""
    from whatifs.org import execute as EX, memos as MEM
    now = now or now_utc(); na = _not_judged(now)
    if na: return na
    st = st or store(); lim = dt.timedelta(hours=S("STRATEGY_STALE_H", float))
    p = []; last = max((t for t in (parse_iso(r.get("started")) for r in st.rows("Sessions") if r.get("dept") == "D1" and r.get("trigger") == "review" and r.get("status") == "ok") if t), default=None)
    if last is None or now - last > lim: p.append(f"Strategy's review is {'missing' if last is None else f'{round((now - last).total_seconds() / 3600)} h old'} (limit {S('STRATEGY_STALE_H', int)} h)")
    rows = _rows(st)
    for r in rows:
        if r["state"] == "decided" and now - (parse_iso(r.get("ts")) or now) > dt.timedelta(hours=DECIDED_MAX_H) and not MEM.get(r["ticket"], st):
            p.append(f"decision {r['id']} ({r['key']} {r['old']} -> {r['new']}) has stood {DECIDED_MAX_H}+ h with no ticket: only text")
    if S("ACT_OR_EXPLAIN_ON", bool):                                            # V4c step 10 (item 151 (6)): a finding past its cycle ends in an action or a written reason
        late = [f for f in findings(now, st) if f["due"] < iso(now) and not f["action"] and len(str(f["reason"] or "").strip()) < 20]
        if late: p.append(f"act or explain: {len(late)} finding(s) past their cycle with neither an action nor a reason of 20 characters: " + ", ".join(f["id"] for f in late[:5]))
        if hasattr(EX, "size_of"):                                              # once step 11 sizes a change: a MEDIUM one carries its cost line
            nocost = [c["number"] for c in changes(now, st) if c["size"] == "MEDIUM" and c["est_inr"] is None]
            if nocost: p.append(f"a change without a cost line: {len(nocost)} medium change(s) of the month have no estimated cost: " + ", ".join(nocost[:5]))
    u = unread(st, now) if S("STRATEGY_UNREAD_FAILS", bool) else []
    if u and S("STRATEGY_UNREAD_FAILS", bool): p.append(f"{len(u)} rule(s) or watch(es) cannot be read: " + ", ".join(u[:3]))
    stats = {"h": round((now - last).total_seconds() / 3600) if last else None, "n": sum(1 for r in rows if r.get("ticket")),
             **{k: sum(1 for r in rows if r["state"] == k) for k in ("verified", "rolled_back", "undone", "void")}}
    return p, stats, ""
