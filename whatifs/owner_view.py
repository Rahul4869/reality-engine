"""The owner view: one evidence-labelled data layer for WhatsApp, the dashboard, the digests and the chat brain. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, statistics
from whatifs.core import S, cost_month, store, iso, now_utc, parse_iso

DEMO_NOTE = "DEMO DATA - a preview of the design, not your channel's numbers"

def _switch_kinds():
    from whatifs.drift import SWITCH_KINDS          # v12 DRIFT (review change 6): the Model_Changes kinds that are switches
    return SWITCH_KINDS

def _f(v, d=None):
    try: return float(v)
    except (TypeError, ValueError): return d

def _date(v):
    t = parse_iso(v) if isinstance(v, str) else v
    return t.strftime("%d %b") if t else ""

def _rows(tab):
    try: return store().rows(tab)
    except Exception: return []

def next_story(now=None):
    """While every Short is a story (STORY_ON): the next one, by its title or in words; "" on the older road, whose slots and topics are then named as before."""
    from whatifs import storyshort as STY
    if not STY.on(): return ""
    st = STY.first(now); return st["title"] if st else "a new story, written when it is its turn"

PLAN_LINE = "The plan: up to {films} long films and {shorts} Shorts a month as the money allows; {first} long films a week, {then} a week after three in a row pass at the first try."

def plan_line():
    """The plan in one line, its four counts read from the cells that hold them."""
    from whatifs import governor as G
    return PLAN_LINE.format(films=G.max_long_videos(), shorts=G.shorts_plan(), first=S("COMIC_WEEK_FIRST", int), then=S("COMIC_WEEK_THEN", int))

def films_line(now=None):
    """Row 74: the long films of this month: how many are public and the best one with its views."""
    from whatifs import dash as D
    now = now or now_utc(); films = [x for x in D._long_films(now) if str(x["at"]).startswith(now.strftime("%Y-%m"))]
    if not films: return "Long films this month: none public yet."
    best = max((x for x in films if x["views"]), key=lambda x: x["views"], default=None)
    return f"Long films this month: {len(films)} public" + (f"; best: '{best['title']}', {best['views']:.0f} views." if best else "; no views counted yet.")

# ------------------------------------------------------------------ sections
def today(now=None):
    from whatifs import manage as MG
    now = now or now_utc()
    eps = _rows("Episodes")
    nxt = None
    story = next_story(now)                                                  # the long videos of the older road rest while the stories are made: no slot of theirs is named
    try: nxt = None if story else (MG.next_slots(1, now) or [None])[0]
    except Exception: pass
    making = [e for e in eps if str(e.get("status", "")).upper() in ("PLANNING", "VOICING", "VISUALS", "UPLOADED", "SCHEDULED", "AWAITING_APPROVAL", "HOLD_QC", "HELD")
              and MG.KEPT_PRIVATE not in str(e.get("notes") or "")]      # MEND3 M8: a video kept private after the pause is not in progress
    out = {"now": iso(now), "paused": MG.paused() if hasattr(MG, "paused") else False, **({"next_story": story} if story else {})}
    if nxt:
        hrs = max(0.0, (nxt - now).total_seconds() / 3600)
        from whatifs import notify as NT                                     # TOOLS PART B W7: his India clock words ("Sat 12 Dec, 9:58 am")
        out["next_slot"] = {"utc": iso(nxt), "ist": NT.his_time(nxt), "in_hours": round(hrs, 1)}
    out["in_progress"] = [{"episode": e.get("episode_id"), "title": e.get("title") or e.get("premise", "")[:60], "status": e.get("status"),
                           "slot": e.get("slot_et"), "src": "Episodes"} for e in making[-3:]]
    out["released_today"] = [{"episode": e.get("episode_id"), "title": e.get("title"), "yt": e.get("yt_id"), "src": "Episodes"}
                             for e in eps if e.get("yt_id") and _date(e.get("slot_et")) == _date(iso(now))]
    try:
        from whatifs import newpainter as NP
        if (npl := NP.dashboard_line()): out["new_painter"] = npl
    except Exception: pass
    return out

def numbers(limit=8):
    """Per-video numbers from the Analytics tab (YouTube Analytics API; 48-72 h delay)."""
    rows = [r for r in _rows("Analytics") if r.get("yt_id")]
    by = {}
    for r in rows: by[r.get("yt_id")] = r                       # newest pull per video
    eps = {e.get("yt_id"): e for tab in ("Specials", "Episodes") for e in _rows(tab) if e.get("yt_id")}      # a Short's title stands on Specials
    vids = []
    for yid, r in list(by.items())[-limit:]:
        e = eps.get(yid, {})
        vids.append({"title": (e.get("title") or r.get("episode_id") or yid)[:60], "yt_id": yid, "views": _f(r.get("views"), 0),
                     "avg_view_pct": _f(r.get("avg_view_pct")), "ret30": _f(r.get("ret30")), "ctr": _f(r.get("ctr")), "subs": _f(r.get("subs"), 0),
                     "shorts_views": _f(r.get("shorts_views"), 0), "pulled": r.get("pulled"), "src": "YouTube Analytics (Analytics tab)"})
    specials = [{"title": s.get("title"), "kind": s.get("kind"), "views_7d": _f(s.get("views_7d")), "yt_id": s.get("yt_id"), "src": "Specials"}
                for s in _rows("Specials") if s.get("yt_id")][-4:]
    pilots = [{"premise": p.get("premise", "")[:60], "views": _f(p.get("views")), "yt_id": p.get("yt_id"), "src": "Pilots"} for p in _rows("Pilots") if p.get("yt_id")][-4:]
    out = {"videos": vids, "specials": specials, "pilots": pilots}
    if not vids:
        out["empty"] = "No video numbers yet: YouTube Analytics shows a video's numbers 48-72 hours after it goes public."
    else:
        tot = sum(v["views"] for v in vids); subs = sum(v["subs"] for v in vids)
        avp = [v["avg_view_pct"] for v in vids if v["avg_view_pct"] is not None]
        out["totals"] = {"views": tot, "subs": subs, "avg_view_pct": round(statistics.mean(avp), 1) if avp else None, "src": "Analytics tab", "date": vids[-1].get("pulled")}
    return out

def hot_topics(n=5):
    """Cited signals from the weekly research (Trend_Brief: YouTube search/charts, Google Trends, Stack Exchange...) and outlier videos."""
    tb = [r for r in _rows("Trend_Brief") if r.get("item")]
    latest = max((r.get("week") for r in tb), default="")
    items = [{"topic": r.get("item")[:80], "why": str(r.get("detail") or "")[:160], "kind": r.get("kind"), "src": r.get("source") or "Trend_Brief",
              "date": latest} for r in tb if r.get("week") == latest][:n]
    outl = sorted(_rows("Demand_Signals"), key=lambda r: -(_f(r.get("views"), 0) or 0))[:3]
    watch = [{"title": str(r.get("title"))[:70], "url": f"https://youtu.be/{r.get('video_id')}", "views": _f(r.get("views")), "channel": r.get("channel"),
              "src": "YouTube Data API (Demand_Signals)", "date": _date(r.get("ts"))} for r in outl if r.get("video_id")]
    out = {"topics": items, "outliers": watch}
    if not items and not watch:
        out["empty"] = "No hot topics yet: the research job writes them every week (Trend_Brief), the outlier scan daily."
    return out

def _tidy():
    return bool(S("DASH_TIDY_ON", bool))

def coming_shorts(n=3):
    """DASH1 D: the Short topics in the order the next Shorts take them - the Shorts' own road (shorts2.short_topic): a topic he sent first, then the
    bench's READY rows that are not too old (premise.bench_rows: PREMISE_BENCH_MAX_AGE_DAYS, the seed's prior), less every premise already made or
    dropped, his weekly picks weighed and the families' lean. Rows are only read: an old row is passed over, never marked or deleted here."""
    from whatifs import premise as PRM, shorts2 as SH, touches as TO
    made, dropped = SH._spent_premises(); spent = made | dropped
    rows = [b for b in PRM.bench_rows(mark_stale=False) if str(b.get("premise") or "").strip() and b["premise"].strip().lower() not in spent]
    own = sorted((b for b in rows if b.get("src") == "owner"), key=lambda b: str(b.get("added") or "")) if TO.readback_on() else []
    return (own + [b for b in SH._lean_order(TO.weigh_picks(rows)) if b not in own])[:n]

def coming_long(n=3):
    """DASH1 D: the premises the next long video's room is offered, in its order (premise.bench_pitches: the pipeline's own READY rows, never a seed, not
    too old, at least PREMISE_MIN_SCORE, the source mix) - rows only read."""
    from whatifs import premise as PRM
    rows = [r for r in PRM._mix_order(PRM.own_rows(PRM.bench_rows(mark_stale=False))) if (_f(r.get("combined"), 0) or 0) >= S("PREMISE_MIN_SCORE", float)]
    return rows[:n]

def recommendations(n=3):
    story = next_story()
    if story: return {"next_cases": [], "shorts": [{"idea": story, "topic": story, "src": "Stories"}], "watch_for_craft": [], "stories": True}
    bench = [b for b in _rows("Premise_Bench") if str(b.get("status")) == "READY"]
    bench.sort(key=lambda b: -(_f(b.get("combined"), 0) or 0))
    if _tidy():                                                              # DASH1 D: what the pipeline will really make next - never an old, made or dropped row
        try: bench = coming_long(n)
        except Exception as e:
            from whatifs.core import log
            log(f"owner view: the coming topics were not read ({type(e).__name__}) - the bench is listed as it stands", "WARN")
    nxt = []
    for b in bench[:n]:
        try: dj = json.loads(b.get("demand_json") or "{}")
        except Exception: dj = {}
        nxt.append({"premise": b.get("headline") or b.get("premise", "")[:80], "score": _f(b.get("combined")), "search_demand": dj.get("search_score"),
                    "src": "Premise_Bench (writers' + Gemini scores" + (", YouTube search demand" if "search_score" in dj else "") + ")"})
    shorts = [{"idea": f"Pilot test: {p.get('hook') or p.get('premise', '')[:60]}", "result_views": _f(p.get("views")), "src": "Pilots"} for p in _rows("Pilots")[-3:]]
    if _tidy():                                                              # DASH1 D: the Shorts coming next, never a past pilot test read as one to make
        try: shorts = [{"idea": f"{t} (next to make)", "topic": t, "src": "Premise_Bench (the Shorts' own order)"} for t in (str(x.get('headline') or x.get('premise') or '')[:80] for x in coming_shorts(2))]
        except Exception as e:
            from whatifs.core import log
            log(f"owner view: the coming Shorts were not read ({type(e).__name__})", "WARN"); shorts = []
    techniques = [{"technique": r.get("title")[:80], "status": r.get("status"), "src": "Outlier_Lab"} for r in _rows("Outlier_Lab")[-3:] if r.get("title")]
    out = {"next_cases": nxt, "shorts": shorts, "watch_for_craft": techniques}
    if not nxt: out["empty"] = "The idea bench is filling: the scout adds scored premises before each slot."
    return out

def _board(n=2):
    """v12 B9 (step 7b, issue 43): the newest `n` Review Board assessments (D3) whose verdict the code re-computes from their own checklist (the research
    check's own test, rnd.py); `what` = the subject of the research memo it assessed. Any failure = a WARN and [] (the view never falls with the Board)."""
    try:
        from whatifs.org import memos as MEM, board as BRD
        ms = MEM.find(live=False); subj = {m["id"]: m["subject"] for m in ms}; out = []
        for m in sorted(ms, key=lambda m: (m["created"], m["id"]), reverse=True):
            if len(out) >= n: break
            if m["type"] == "assessment_memo" and m["from_dept"] == "D3" and not BRD.assessment_issues(m):
                out.append(dict(m, what=subj.get(str(m["body"].get("memo_ref") or "")) or m["subject"]))
        return out
    except Exception as e:
        from whatifs.core import log
        log(f"owner view: the Review Board's verdicts were not read ({type(e).__name__})", "WARN"); return []

def observations(n=6):
    obs = []
    for r in _rows("Data_Rules")[-3:]:
        obs.append({"text": r.get("text"), "kind": "observed", "src": f"Retention Microscope ({r.get('videos')} videos)", "date": _date(r.get("ts"))})
    for r in _rows("Slop_Scores")[-2:]:
        s = _f(r.get("slop"), 0)
        if s >= S("SLOP_WARN", float): obs.append({"text": f"{r.get('episode_id')}: originality score {s:.0f}/100 is above the warning line.", "kind": "observed", "src": "Slop Guard", "date": _date(r.get("ts"))})
    for r in [x for x in _rows("Model_Changes") if str(x.get("kind") or "") in _switch_kinds()][-2:]:      # v12 DRIFT: never a candidate / canary row
        obs.append({"text": f"Model change ({r.get('role')}): {r.get('from')} -> {r.get('to')}: {r.get('why')}", "kind": "observed", "src": "Model Steward", "date": _date(r.get("ts"))})
    for m in _board():                                                       # v12 B9 (step 7b, issue 43): a verdict exactly as the code computed it
        obs.append({"text": f"Review Board: {m['body'].get('verdict')} - {m['what']}", "kind": "observed",
                    "src": "Review Board (the verdict is computed by code from its judges' answers)", "date": _date(m.get("created"))})
    try:                                                                     # UPDATE 1 U11: what winning channels do and we cannot yet (at most 3; they leave once told or done)
        from whatifs import notdone as ND
        for l, g in ND.week_lines(): obs.append({"text": l, "kind": "observed", "src": "the outside watch", "date": _date(g["newest"].isoformat() if g.get("newest") else "")})
    except Exception: pass
    nums = numbers()
    vids = nums.get("videos") or []
    if len(vids) >= 2:
        a, b = vids[-2], vids[-1]
        if a["avg_view_pct"] and b["avg_view_pct"]:
            d = b["avg_view_pct"] - a["avg_view_pct"]
            obs.append({"text": f"Average viewed {b['avg_view_pct']:.0f}% on the latest video vs {a['avg_view_pct']:.0f}% before ({d:+.0f} points).",
                        "kind": "observed", "src": "YouTube Analytics", "date": b.get("pulled")})
            if abs(d) >= 5:
                obs.append({"text": ("The newer structure is holding viewers better; keep its opening pattern." if d > 0 else
                                     "Viewers left earlier on the latest video; the next brief tightens the first 30 seconds."),
                            "kind": "interpretation", "src": "from the two numbers above", "date": b.get("pulled")})
    out = {"items": obs[-n:]}
    if not obs: out["empty"] = "Observations start after the first videos have 48-72 hours of analytics."
    return out

WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")

def _per_week():
    """DASH1 C: the Shorts a week in force, read from its cells - the push's rate while his push runs (push.terms: PUSH_SHORTS_PER_WEEK), else
    SHORTS_PER_WEEK - as a word up to ten ("three"), else digits."""
    from whatifs import push as PU
    w = PU.terms(now_utc(), max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int)))[0]
    return WORDS[w] if 0 <= w < len(WORDS) else str(w)

def strategy():
    from whatifs import governor as G
    t = today(); rec = recommendations(2); mode = "standard"
    try: mode = G.budget_mode()
    except Exception: pass
    from whatifs import storyshort as STY
    lf = G.long_first(); plan = [f"Next Short: {t['next_story']}. One {'Short' if lf else 'film'} a day at most, spread evenly over the month."] if t.get("next_story") else []
    if lf: plan[:0] = [f"This month: long films first, {G.max_long_videos()} at most, then {G.shorts_plan()} Shorts at most.", films_line(), plan_line()]
    if t.get("next_slot"): plan.append(f"Next slot {t['next_slot']['ist']}: a long video about the Short viewers picked ({'long films first' if lf else f'up to {G.shorts_plan()} Shorts a month, each a topic of its own' if STY.on() else (_per_week() if _tidy() else 'three') + ' Shorts a week, each a topic of its own'}).")      # DASH1 C: the cadence in force, never typed
    if rec.get("next_cases"): plan.append(("Next long video's strongest idea: " if _tidy() else "Strongest idea on the bench: ") + rec["next_cases"][0]["premise"])
    if _tidy() and rec.get("shorts") and not rec.get("stories"): plan.append("Next Short's topic: " + str(rec["shorts"][0].get("topic") or ""))      # DASH1 D: what will really be made next
    rules = _rows("Data_Rules")[-2:]
    if rules: plan.append("Briefs follow the latest data rules: " + "; ".join(str(r.get("text"))[:70] for r in rules))
    plan.append(f"Budget mode: {mode} (Rs {G.cap_inr():,.0f} this month for AI and services).")                          # v12 V4: the cap in force, not the ceiling cell
    return {"plan": plan, "why": f"Built from {'the list of stories' if t.get('next_story') else 'the slot calendar, the idea bench'} and the data rules above (rule-based, no AI guess).", "kind": "interpretation"}

def experiments():
    xs = [{"episode": r.get("episode_id"), "hypothesis": r.get("hypothesis"), "variant": r.get("packaging_variant"), "ctr_48h": _f(r.get("ctr_48h")),
           "src": "Experiments"} for r in _rows("Experiments")[-4:]]
    return {"running": xs, **({} if xs else {"empty": "No test is running." if next_story() else "Experiments start with the first long video (title/thumbnail and opening tests)."})}

def money():
    from whatifs import governor as G
    from whatifs.core import plain_money, rupees
    month, seen, spent, by, unread = now_utc().strftime("%Y-%m"), set(), 0.0, {}, 0
    for r in _rows("Cost_Log"):
        if not any(r.values()): continue
        cid = str(r.get("cid") or "").strip()
        if cid:
            if cid in seen: continue
            seen.add(cid)
        rm = cost_month(r.get("ts", ""))
        if not rm: unread += 1; continue
        if rm != month: continue
        v = rupees(plain_money(r["inr"])) if "inr" in r else None
        if v is None: unread += 1; continue
        spent += v; by[r.get("provider") or "other"] = by.get(r.get("provider") or "other", 0) + v
    from whatifs.org import finance as FIN
    cover = FIN.cover()                                                                       # v12 V4: his own money - the Claude credit's cover is not his (0 with STRATEGY_ON FALSE)
    return {"month_spend": None if unread else round(spent - cover), "unread": unread, "cap": int(round(G.cap_inr())), "cover": round(cover),
            "by_provider": {k: round(v) for k, v in sorted(by.items(), key=lambda kv: -kv[1])}, "src": "Cost_Log", "date": _date(iso())}

def build(demo=False):
    if demo: return demo_view()
    sec = {}
    for name, fn in (("today", today), ("numbers", numbers), ("hot_topics", hot_topics), ("recommendations", recommendations),
                     ("observations", observations), ("strategy", strategy), ("experiments", experiments), ("money", money)):
        try: sec[name] = fn()
        except Exception as e: sec[name] = {"empty": f"Not available right now ({type(e).__name__})."}
    sec["generated_at"] = iso(); sec["demo"] = False
    return sec

# ------------------------------------------------------------------ demo (clearly labelled)
def demo_view():
    vids = [("What if light moved at walking speed?", 4120, 46.2, 61.0, 5.8, 31), ("What if the Moon vanished tonight?", 9870, 51.4, 66.0, 7.1, 88),
            ("What if Earth stopped spinning?", 6310, 44.0, 58.0, 6.2, 47), ("What if you fell into Jupiter?", 15200, 53.9, 70.0, 8.4, 140)]
    v = [{"title": t, "views": a, "avg_view_pct": b, "ret30": c, "ctr": d, "subs": e, "yt_id": "DEMO", "pulled": "DEMO", "src": "DEMO"} for t, a, b, c, d, e in vids]
    return {"demo": True, "note": DEMO_NOTE, "generated_at": iso(),
            "today": {"next_slot": {"ist": "Sat 9 Jan, 8:30 pm", "in_hours": 41.5}, "in_progress": [{"episode": "DEMO-5", "title": "What if oxygen doubled?", "status": "WRITING"}], "released_today": []},
            "numbers": {"videos": v, "totals": {"views": sum(x["views"] for x in v), "subs": sum(x["subs"] for x in v), "avg_view_pct": 48.9, "src": "DEMO"}, "specials": [], "pilots": []},
            "hot_topics": {"topics": [{"topic": "Comet sighting this week", "why": "search interest up 4x in 7 days (DEMO)", "src": "Google Trends (DEMO)", "date": "DEMO"},
                                      {"topic": "Mars at opposition (19 Feb 2027)", "why": "sky event: searches peak the week before (DEMO)", "src": "calendar (DEMO)", "date": "DEMO"},
                                      {"topic": "Could you survive on Venus?", "why": "top question this week (DEMO)", "src": "Stack Exchange (DEMO)", "date": "DEMO"}],
                           "outliers": [{"title": "What if the Sun disappeared?", "url": "https://youtu.be/DEMO", "views": 2400000, "src": "DEMO"}]},
            "recommendations": {"next_cases": [{"premise": "What if gravity switched off for 5 seconds?", "score": 8.7, "search_demand": 0.81, "src": "DEMO"},
                                               {"premise": "What if you lived on a neutron star?", "score": 8.2, "search_demand": 0.64, "src": "DEMO"}],
                                "shorts": [{"idea": "What if the Moon were cheese?", "src": "DEMO"}], "watch_for_craft": []},
            "observations": {"items": [{"text": "Average viewed 53.9% on the latest video vs 44.0% before (+10 points).", "kind": "observed", "src": "DEMO", "date": "DEMO"},
                                       {"text": "The newer opening is holding viewers better; keep it.", "kind": "interpretation", "src": "from the line above", "date": "DEMO"}]},
            "strategy": {"plan": ["Next: one long film, then its Shorts.", "Strongest idea: gravity off for 5 seconds.", "Budget mode: standard (cap Rs 5000)."],
                         "why": "DEMO", "kind": "interpretation"},
            "experiments": {"running": [{"episode": "DEMO-4", "hypothesis": "A question title beats a statement title", "variant": "B", "ctr_48h": 8.4, "src": "DEMO"}]},
            "money": {"month_spend": 2140, "cap": 5000, "by_provider": {"fal": 1210, "anthropic": 690, "gemini": 240}, "src": "DEMO"}}

# ------------------------------------------------------------------ v10.3: one message per section (WhatsApp, digests); every number with its source
def _n(x, suf=""):
    if x is None: return "-"
    return (f"{x:,.0f}" if isinstance(x, (int, float)) and abs(x) >= 100 else (f"{x:.1f}" if isinstance(x, float) else str(x))) + suf

def render(name, view):
    """Short, scannable text: headline, up to 3 numbers, 1 observation, 1 recommendation, source/date. Never a made-up number."""
    s = view.get(name) or {}; demo = "[DEMO] " if view.get("demo") else ""
    if s.get("empty"): return f"{demo}*{TITLES.get(name, name)}*\n{s['empty']}"
    if name == "today":
        ns = s.get("next_slot") or {}
        lines = [f"Next Short: {s['next_story']}" if s.get("next_story") else f"Next slot: {ns.get('ist', '-')} (in {_n(ns.get('in_hours'))} h)"] + \
                [f"In progress: {x.get('title')} ({x.get('status')})" for x in (s.get("in_progress") or [])[:2]] + \
                [f"Released today: {x.get('title')}" for x in (s.get("released_today") or [])[:2]]
        src = "Episodes and Stories tabs" if s.get("next_story") else "Episodes tab + slot calendar"
    elif name == "numbers":
        tt = s.get("totals") or {}; vids = s.get("videos") or []
        lines = [f"Views {_n(tt.get('views'))} | subs {_n(tt.get('subs'))} | avg viewed {_n(tt.get('avg_view_pct'), '%')}"] + \
                [f"{v['title'][:38]}: {_n(v['views'])} views, {_n(v.get('avg_view_pct'), '%')} viewed, CTR {_n(v.get('ctr'), '%')}" for v in vids[-3:]]
        src = f"{tt.get('src', 'YouTube Analytics')}, {tt.get('date') or '-'} (48-72 h delay)"
    elif name == "hot_topics":
        lines = [f"{t['topic']}: {t.get('why', '')} [{t.get('src')}]" for t in (s.get("topics") or [])[:3]] + \
                [f"Watch: {o['title']} ({_n(o.get('views'))} views) {o.get('url')}" for o in (s.get("outliers") or [])[:2]]
        src = "weekly research (Trend_Brief) + daily outlier scan"
    elif name == "recommendations":
        lines = [f"Next film: {c['premise']} (score {_n(c.get('score'))}" + (f", search demand {c['search_demand']:.2f}" if c.get("search_demand") is not None else "") + ")"
                 for c in (s.get("next_cases") or [])[:3]] + [f"Short: {x['idea']}" for x in (s.get("shorts") or [])[:2]]
        src = "Stories tab" if s.get("stories") else "Premise_Bench (writers' + Gemini scores, YouTube search) + Pilots"
    elif name == "observations":
        lines = [("Observed: " if o.get("kind") == "observed" else "Interpretation: ") + str(o.get("text")) + f" [{o.get('src')}]" for o in (s.get("items") or [])[-4:]]
        src = "Retention Microscope, Slop Guard, Model Steward, YouTube Analytics"
    elif name == "strategy":
        lines = list(s.get("plan") or [])[:4] + [f"(Interpretation: {s.get('why')})"]
        src = "rule-based from the list of stories and the data rules" if (view.get("today") or {}).get("next_story") else "rule-based from the calendar, the bench and the data rules"
    elif name == "experiments":
        lines = [f"{x.get('episode')}: {x.get('hypothesis') or x.get('variant')} (CTR 48 h {_n(x.get('ctr_48h'), '%')})" for x in (s.get("running") or [])[-3:]]
        src = "Experiments tab"
    elif name == "money" and S("STRATEGY_ON", bool):                                         # v12 V4: his own money; the providers' rows keep their list prices
        cv = float(s.get("cover") or 0)
        lines = ([f"Your money this month: Rs {float(s.get('month_spend') or 0):.0f} of Rs {float(s.get('cap') or 0):.0f}." + (f" Claude credit paid another Rs {cv:.0f}." if cv > 0 else "")]
                 + [f"{k}: Rs {_n(v)} at list price" for k, v in list((s.get("by_provider") or {}).items())[:3]])
        src = f"Cost_Log, {s.get('date')}"
    elif name == "money":
        lines = [f"Spent Rs {_n(s.get('month_spend'))} of Rs {_n(s.get('cap'))} this month"] + [f"{k}: Rs {_n(v)}" for k, v in list((s.get("by_provider") or {}).items())[:3]]
        src = f"Cost_Log, {s.get('date')}"
    else:
        lines, src = [json.dumps(s)[:300]], "-"
    return f"{demo}*{TITLES.get(name, name)}*\n" + "\n".join(f"- {l}" for l in lines if l) + f"\nSource: {src}"

TITLES = {"today": "Today", "numbers": "Numbers", "hot_topics": "Hot topics", "recommendations": "What to post next", "observations": "Observations",
          "strategy": "Strategy", "experiments": "Experiments", "money": "Spend"}

