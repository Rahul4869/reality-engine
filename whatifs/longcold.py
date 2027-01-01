"""The cold start of the drawn long films: the first shut door, worked on alone, one change at a time. See docs/CURRENT/SYSTEM.md."""
# JOB K15. Read only from the Sheet (tab Reach showings and clicks, the leaving curve kept by learning.long_curves, tab Lifetime,
# clickrules' second cover): no call of its own, no money, no film more. A film is judged at day 4, 8 or 28 (the figures are two
# to three days late); a missing figure is unknown, never 0, and counts for no run. Only the FIRST shut door acts: two films in a
# row shut at it set one change in force, held for the next two films and set beside the two before; kept if the door opened,
# taken back and the next change tried if not. A change applies only to films begun after it was set: the film being made is
# never touched. ONE row (kind longcold on tab Stories) holds the door, the change in force, since which film, and what was tried.
from __future__ import annotations
import datetime as dt, json, re, statistics
from whatifs.core import DEFAULTS, S, iso, log, now_utc, parse_iso, safe_rows, scrub, set_setting, store
from whatifs import lifetime as LIFE

KIND = "longcold"
READ_AT = {0: 4, 1: 8, 2: 8, 3: 8, 4: 28, 5: 7}      # figures two to three days late: read at day 4, 8 and 28 (a winner is seen at day 7)
STEPS = {0: ("scene_short", "search_title"),      # no other hour: showings a young channel does not have say nothing of the hour
         1: ("other_kind", "other_cover", "other_title_form"),
         2: ("steepest_line", "other_opening", "earlier_change"),
         3: ("middle_lines",), 4: ("sibling_next",)}
PLAIN = {"scene_short": "the next film gets a scene Short of it, with a link to the film",
         "search_title": "the next film's title comes from the words people type",
         "other_hour": "the next film goes up at another hour of the day",
         "other_kind": "the next idea comes from another kind",
         "other_cover": "the next film gets another kind of cover",
         "other_title_form": "the next film gets another form of title",
         "steepest_line": "the next writer gets the line viewers left on, word for word",
         "other_opening": "the next film opens another way",
         "earlier_change": "the next film changes scene earlier",
         "middle_lines": "the lines viewers left on go to the next writer",
         "sibling_next": "the next free place goes to a sibling of the hit: same kind, another person, a higher stake",
         "followup_next": "the winner's follow-up takes the next place, never one on top of the plan"}

def on(): return bool(S("LONG_COLD_ON", bool))

def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def _js(v):
    try: d = json.loads(v or "{}")
    except (TypeError, ValueError): return {}
    return d if isinstance(d, dict) else {}

def _marks():
    return {"showed_under": S("LONG_COLD_SHOWED_UNDER", float), "click_showings": S("LONG_COLD_CLICK_SHOWINGS", float),
            "click_pct": S("LONG_COLD_CLICK_PCT", float), "ret30": S("LONG_COLD_RET30_PCT", float),
            "ret30_views": S("LONG_COLD_RET30_VIEWS", float), "drop": S("LONG_COLD_MIDDLE_DROP_PCT", float),
            "watch": S("LONG_COLD_WATCH_PCT", float), "takeoff_x": S("LONG_COLD_TAKEOFF_X", float),
            "takeoff_v7": S("LONG_COLD_TAKEOFF_VIEWS7", float), "own_min": int(S("LONG_COLD_OWN_MIN", float))}

# ------------------------------------------------------------------ what is read, film by film
def _films(now):
    """[(Specials row, when it went public)] of our drawn long films, oldest first (shown.long_films, the one reader); a film put up before cell JUDGE_FROM counts for no door."""
    try:
        from whatifs import shown as SHOWN
        got = [(r, t) for r, t in SHOWN.long_films(now) if t and not LIFE.old(t)]
    except Exception:
        got = [(r, parse_iso(r.get("ts"))) for r in store().rows("Specials")
               if r.get("kind") == "setfilm" and r.get("status") == "POSTED" and str(r.get("yt_id") or "").strip()]
        got = [(r, t) for r, t in got if t and t <= now and not LIFE.old(t)]
    got = [x for x in got if x[0].get("format") not in ("joined", "alone", "hour")]      # a joined film is our own films again: no film the cold start learns from (longlearn.ends)
    seen, out = set(), []
    for r, t in sorted(got, key=lambda x: x[1]):
        if str(r.get("id")) not in seen: seen.add(str(r.get("id"))); out.append((r, t))
    return out

def _reach(yt, pub):
    """[(day offset, impressions or None, ctr or None)] of tab Reach for one film, by its public day."""
    out = []
    for r in store().rows("Reach"):
        if str(r.get("video_id") or "") != yt: continue
        try: d = dt.date.fromisoformat(str(r.get("date") or "")[:10])
        except ValueError: continue
        imp, ctr = _n(r.get("impressions")), _n(r.get("ctr"))
        if ctr is not None and ctr > 1: ctr = ctr / 100.0
        out.append(((d - pub.date()).days, imp, ctr))
    return sorted(out)

def _swap(fid):
    """(the second cover had its turn, its day offset) from clickrules' row; with the click's rules off there is no second cover to wait for."""
    try:
        from whatifs import clickrules as CK
        if not CK.on(): return True, None
        sw = CK.row(fid).get("swap") or {}
    except Exception: return False, None
    if sw.get("step") not in ("B", "done"): return False, None
    at = parse_iso(sw.get("at")); begun = parse_iso((CK.row(fid) or {}).get("posted"))
    return True, ((at or begun).date() if (at or begun) else None)

def _curve(row, yt):
    """(ret30 in 100, the worst fall in 15 s after the opening in 100, its line, its second, the line of most viewers lost, the opening's own (line, second)) of the leaving curve: kept by learning.long_curves on the film's row, else tab Analytics, else tab Line_Marks. None = not read."""
    from whatifs import longlearn as LL
    c = LL.curve_of(row) or {}
    ret30, drop, line, at = _n(c.get("ret30")), _n(c.get("drop15")), str(c.get("line15") or c.get("line") or ""), _n(c.get("s15"))
    span_line = str(c.get("line") or ""); door = (line, at)
    if "open_s" in c: door = (str(c.get("open_line") or ""), _n(c.get("open_s")))
    elif span_line: line = span_line      # read before 1 January 2027: line15 was the film's first line, whatever its second
    if ret30 is None or drop is None:
        for r in store().rows("Analytics"):
            if str(r.get("yt_id") or "") == yt or str(r.get("episode_id") or "") == str(row.get("id")):
                v = _n(r.get("ret30"))
                if ret30 is None and v is not None: ret30 = v * 100 if v <= 1 else v
                break
    if drop is None:
        best = None
        for r in store().rows("Line_Marks"):
            if str(r.get("yt_id") or "") != yt: continue
            s, e, rate = _n(r.get("start")), _n(r.get("end")), _n(r.get("rate"))
            if None in (s, e, rate) or not 0 < e - s <= 16: continue
            if best is None or rate * (e - s) > best[0]: best = (rate * (e - s), str(r.get("text") or ""), s)
        if best: drop, line, at = round(100 * best[0], 1), best[1], best[2]; door = door if "open_s" in c else (line, at)
    return ret30, drop, line, at, span_line, door

def _metric(row, pub, now):
    """One film's figures, each None when not read (never 0 for missing)."""
    fid, yt = str(row.get("id")), str(row.get("yt_id") or "")
    life = next((r for r in safe_rows(LIFE.TAB) if str(r.get("video_key")) == fid or str(r.get("yt_id")) == yt), {})
    reach = _reach(yt, pub); turned, swap_day = _swap(fid)
    def capped(days, lo=None):
        rows = [(i, c) for off, i, c in reach if 0 <= off < days and i is not None and (lo is None or off >= lo)]
        return rows
    imp4_rows = capped(4); imp4 = sum(i for i, _c in imp4_rows) if imp4_rows else None
    imp8_rows_all = capped(8); imp8 = sum(i for i, _c in imp8_rows_all) if imp8_rows_all else None
    lo = (swap_day - pub.date()).days if swap_day else None
    b_rows = [(i, c) for i, c in capped(8, lo) if c is not None]
    b_imp = sum(i for i, _c in b_rows)
    ctr8 = (sum(i * c for i, c in b_rows) / b_imp) if b_imp > 0 else None
    marks_l = LIFE._js(life.get("marks")); days_l = LIFE._js(life.get("days") or "[]") if life else []
    covered = int(LIFE._n(life.get("covered"))) if life else 0
    views = int(LIFE.counted(life)) if life and (marks_l or covered) else None
    if "7" in marks_l and marks_l["7"][1] is not None: views7 = _n(marks_l["7"][1])
    elif covered >= 7 and isinstance(days_l, list): views7 = float(sum(LIFE._n(d[1]) for d in days_l if isinstance(d, list) and len(d) > 1 and 0 <= int(LIFE._n(d[0]) or -1) <= 6))
    else: views7 = None
    watched = None
    for r in store().rows("Analytics"):
        if str(r.get("yt_id") or "") == yt or str(r.get("episode_id") or "") == fid:
            v = _n(r.get("avg_view_pct"));
            if v is not None: watched = v * 100 if v <= 1 else v
            break
    if watched is None and isinstance(days_l, list) and days_l:
        tot = sum(LIFE._n(d[1]) for d in days_l if isinstance(d, list) and len(d) > 3); got = sum(LIFE._n(d[3]) for d in days_l if isinstance(d, list) and len(d) > 3)
        watched = 100 * got / tot if tot > 0 else None
    ret30, drop15, line, at, span_line, door = _curve(row, yt)
    return {"id": fid, "line": span_line or line, "yt": yt, "pub": pub, "age": (now - pub).total_seconds() / 86400, "impressions4": imp4,
            "impressions8": imp8, "ctr8": ctr8, "cover_turned": turned, "views": views, "views7": views7,
            "ret30": ret30, "drop15": drop15, "line15": line, "s15": at, "open_line": door[0], "open_s": door[1], "watched": watched,
            "stopped": (str(life.get("state") or "") == "stopped") if life else None, "made": str(row.get("ts") or ""),
            "title": " ".join(str(row.get("title") or "").split())}

def _passes(f, door, mk):
    """Does this film pass this door: True, False (shut), or None (not read yet, or too few numbers)."""
    if door == 0:
        if f["age"] < READ_AT[0] or f["impressions4"] is None: return None
        return f["impressions4"] >= mk["showed_under"]
    if door == 1:
        if f["age"] < READ_AT[1] or not f["cover_turned"] or f["impressions8"] is None: return None
        if f["impressions8"] < mk["click_showings"]: return True
        return None if f["ctr8"] is None else f["ctr8"] >= mk["click_pct"] / 100.0
    if door == 2:
        if f["age"] < READ_AT[2] or f["ret30"] is None or f["views"] is None or f["views"] < mk["ret30_views"]: return None
        return f["ret30"] >= mk["ret30"]
    if door == 3:
        if f["age"] < READ_AT[3] or f["drop15"] is None or f["views"] is None or f["views"] < mk["ret30_views"]: return None
        return f["drop15"] < mk["drop"]
    if door == 4:
        if f["age"] < READ_AT[4] or f["watched"] is None or f["stopped"] is None or f["views"] is None or f["views"] < mk["ret30_views"]: return None
        return not (f["watched"] >= mk["watch"] and f["stopped"])
    return None

def marks(mets=None):
    """The desk's marks, moved by our own films once LONG_COLD_OWN_MIN of them have 28 days: then our own lower third for the first 30 seconds and the middle fall."""
    mk = _marks(); own = {"ret30": mk["ret30"], "drop": mk["drop"]}
    if mets:
        for key, field in (("ret30", "ret30"), ("drop", "drop15")):
            vals = sorted(f[field] for f in mets if f["age"] >= 28 and f.get(field) is not None)
            if len(vals) >= mk["own_min"]: own[key] = vals[min(len(vals) - 1, len(vals) // 3)] if key == "ret30" else vals[max(0, len(vals) * 2 // 3)]      # small first-30 is bad, a big fall is bad
    return own

def measured(now=None):
    """Every drawn long film with its figures, its first shut door (0-5, None = none shut, None with unknown figures = not judged) and whether it took off."""
    now = now or now_utc(); mk = _marks(); mets = [_metric(r, t, now) for r, t in _films(now)]
    own = marks(mets); mk.update(own); out, priors = [], []
    for f in mets:
        door = None
        for d in range(5):
            p = _passes(f, d, mk)
            if p is None: door = None; break
            if not p: door = d; break
        else:
            door = 5 if _winner(f, priors, mk) else None
        f = dict(f, door=door, winner=bool(_winner(f, priors, mk)), marks=dict(own))
        if f["views7"] is not None: priors.append(f["views7"])
        out.append(f)
    return out

def _winner(f, priors, mk):
    """Three times our own middle (the median views at day 7 of the films before it), or LONG_COLD_TAKEOFF_VIEWS7 views in 7 days."""
    if f["views7"] is None or LIFE.judged(f["views7"], f["pub"], "long") not in LIFE.COUNTS: return False      # tiny numbers: three times a middle of 0 or 3 views is no take-off
    if f["views7"] >= mk["takeoff_v7"]: return True
    return bool(priors) and f["views7"] >= mk["takeoff_x"] * statistics.median(priors)

# ------------------------------------------------------------------ the one question, replayed over the films in order
PAPER_CHANGES = ("other_kind", "other_title_form", "search_title", "other_opening", "earlier_change", "sibling_next")      # made where the paper is begun, weeks before its film while papers wait ahead

def _had_it(f, active, keys):
    """Was this film made after the change was set? One made before never had it and says nothing of it (JOB K21); a time that is not known counts as before."""
    at = parse_iso(keys.get(f"{active['door']}:{active['word']}:{active['baseline'][-1]['id']}") or "")
    made = parse_iso(f.get("made") or "")
    m = re.match(r"SC(\d{14})", f["id"])      # a drawn film's id is the second its paper was begun
    if m and active["word"] in PAPER_CHANGES: made = dt.datetime.strptime(m.group(1), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
    return not at or not made or made >= at

def _judge(mets, keys=None):
    """(state, events) of the whole run: the first shut door alone, one change held for two films at a time. Pure: writes nothing, sends nothing."""
    tried, standing, standing_step, standing_since = [], {}, {}, {}
    active = run_door = None; run = []; door0_run = []; steepest, middle, winners, events = [], [], [], []
    cur_door, scene_for = None, ""
    for f in mets:
        if f["winner"] and f["id"] not in winners: winners.append(f["id"])
        if f["door"] is None and not _any_judged(f): continue      # no figure read yet: counts for no run and resets none
        if f["door"] == 2: steepest.append({"film": f["id"], "line": f.get("open_line", f["line15"]), "s": f.get("open_s", f["s15"])})
        if f["door"] == 3: middle.append({"film": f["id"], "line": f["line15"] or f.get("line"), "s": f["s15"], "lost": f["drop15"]})
        if f["door"] is not None and f["door"] == run_door: run.append(f)
        elif f["door"] is not None: run_door, run = f["door"], [f]
        else: run_door, run = None, []
        if f["door"] == 0:
            door0_run.append(f)
            if len(door0_run) == 4: events.append(("phone", f["id"], len(door0_run)))
            if len(door0_run) == 6: events.append(("rest", f["id"], len(door0_run)))
            if len(door0_run) >= 10 and len(door0_run) % 5 == 0: events.append(("halve", f["id"], len(door0_run)))
        else: door0_run = []
        if active:
            if _passes(f, active["door"], _marks_with(f)) is not None and _had_it(f, active, keys or {}): active["under"].append(f)      # until its door is read it is neither kept nor taken back
            if len(active["under"]) < 2: continue
            opened = all(_passes(x, active["door"], _marks_with(f)) for x in active["under"])
            tried.append({"door": active["door"], "step": active["step"], "change": active["word"],
                          "films": [x["id"] for x in active["under"]], "result": "kept" if opened else "rolled_back"})
            if opened:
                standing[active["door"]] = active["word"]; standing_step[active["door"]] = active["step"]
                standing_since[active["door"]] = active["baseline"][-1]["id"]; cur_door = active["door"]
            elif active["word"] == "scene_short": scene_for = ""
            active = None
        if run_door is None or run_door == 5 or len(run) < 2: continue
        failed = {t["step"] for t in tried if t["door"] == run_door and t["result"] == "rolled_back"}
        nxt = next((i for i in range(len(STEPS[run_door])) if i not in failed and i > standing_step.get(run_door, -1)), None)
        if nxt is None: continue
        word = STEPS[run_door][nxt]; active = {"door": run_door, "step": nxt, "word": word, "baseline": run[-2:], "under": []}
        cur_door = run_door
        if word == "scene_short": scene_for = run[-1]["id"]
    state = {"door": cur_door, "change": "", "since": "", "applies_after": "", "scene_for": scene_for,
             "tried": tried, "standing": {str(k): v for k, v in standing.items()}, "steepest": steepest[-3:],
             "middle": middle[-3:], "winners": winners, "run": [x["id"] for x in run], "run_door": run_door}
    if active: state.update(change=active["word"], since=active["baseline"][-1]["id"], applies_after=active["baseline"][-1]["id"], door=active["door"])
    elif cur_door is not None and cur_door in standing:
        state.update(change=standing[cur_door], since=standing_since.get(cur_door, ""), applies_after=standing_since.get(cur_door, ""))
    return state, events

def _any_judged(f): return f["impressions4"] is not None and f["age"] >= READ_AT[0]

def _marks_with(f):
    mk = _marks(); mk.update({"ret30": (f.get("marks") or {}).get("ret30", mk["ret30"]), "drop": (f.get("marks") or {}).get("drop", mk["drop"])}); return mk

def state():
    """The stored state (ONE row, kind longcold on tab Stories): {} when nothing was ever read."""
    rows = [r for r in safe_rows("Stories") if str(r.get("kind") or "") == KIND and str(r.get("id") or "") == KIND]
    if not rows: return {}
    return _js(rows[-1].get("json"))

def _save(st, now):
    from whatifs import setplan as SPL
    SPL._row(KIND, KIND, now, title="long cold start", json=json.dumps(st, separators=(",", ":")))

def now(begun=None):
    """The one word the places that choose ask for: the change in force, or "" - and "" for a film begun before the change was set."""
    if not on(): return ""
    st = state()
    if begun is not None:
        at = parse_iso(st.get("activated") or "")
        if at and begun < at: return ""
    return str(st.get("change") or "")

def scene_for():
    """The film a scene Short is made of when the change in force is scene_short (scenecut.due asks)."""
    return str(state().get("scene_for") or "") if now() == "scene_short" else ""

def cover_fix(word=None):
    """The cover built the other way: face close (the standing way) against the whole scene."""
    from whatifs import monday as MON
    return {"zoom": 0.6} if (word if word is not None else now()) == "other_cover" or word is None and MON.other_cover() else {}      # five films under the line: the other cover until they are answered

def title_starts():
    """The other form of title allowed while other_title_form stands."""
    return ("What Happens If You ",) if now() == "other_title_form" else ()

def hour_shift():
    """Hours added to the next film's hour while other_hour stands."""
    return S("LONG_COLD_HOUR_SHIFT", float) if now() == "other_hour" else 0.0

def other_kinds(exclude=()):
    """The kinds of topic that stand (whatifs/topickinds.py) and are not in exclude; [] = none, or the look at kinds is off."""
    try:
        from whatifs import topickinds as TK
        return [k for k in TK._effective(TK.load())[0] if k not in set(exclude)] if TK.on() else []
    except Exception as e:
        log(f"long films' cold start: the kinds were not read ({scrub(e)[:100]})", "WARN"); return []

def pick_idea(waiting, word=None):
    """The waiting idea a new paper takes: first in the queue, a hit's sibling when sibling_next stands, when other_kind stands the first of a standing kind that none of our last three films had."""
    if not waiting: return None
    from whatifs import monday as MON, samestory as SAME
    waiting = SAME.order_ideas(waiting)      # K80: none that would run like a film before it, while another waits
    w = (word if word is not None else now()) or ("other_kind" if MON.turn() else "")      # five films under the line: another kind first
    try:
        from whatifs import worlds as WORLDS
        if WORLDS.on():
            from whatifs import comicidea as CI2
            d = lambda it: it[1] if isinstance(it, (list, tuple)) else it
            kinds = other_kinds([str(x.get("kind") or "") for x in CI2.ideas("taken")[:3]]) if w == "other_kind" else []
            asked = [it for it in waiting if (w == "sibling_next" and d(it).get("hit")) or d(it).get("kind") in kinds]      # JOB K21: the change in force narrows the choice; before, the worlds never heard of it
            if asked: waiting = [it for it in waiting if it in asked or d(it).get("source") == "owner" or d(it).get("first")]
            return WORLDS.take(waiting, CI2.ideas("taken"))      # 27 Dec 2026: many worlds - his own first, then the best whose world is not among the last three taken
    except Exception:
        pass
    ours = [it for it in waiting if isinstance(it, (list, tuple)) and len(it) > 1 and isinstance(it[1], dict)]
    if w == "sibling_next":
        for it in ours:
            if it[1].get("hit"): return it
    if w == "other_kind":
        from whatifs import comicidea as CI
        had = [str(d.get("kind") or "") for d in CI.ideas("taken")[:3]]
        for k in other_kinds(had):
            for it in ours:
                if it[1].get("kind") == k: return it
    return waiting[0]

def writer_lines():
    """The writer's lesson lines of the change in force (longlearn.lines and its waiting-paper lessons carry them). [] = nothing changes."""
    if not on(): return []
    st, w = state(), now()
    if w == "search_title":
        terms = [str(r.get("term") or "").strip() for r in sorted(safe_rows("Search_Terms"), key=lambda r: (str(r.get("ts") or ""), LIFE._n(r.get("views"))), reverse=True)]
        terms = [t for t in dict.fromkeys(terms) if t][:3]
        return ["THE NEXT FILM'S TITLE FROM THE WORDS PEOPLE TYPE in YouTube's search: " + "; ".join(f'"{t}"' for t in terms) + "."] if terms else []
    if w == "steepest_line":
        return [f"VIEWERS LEFT ON THIS LINE, WORD FOR WORD (film {r['film']}): '{r['line']}'. A line of this story that loses them for the same reason is mended before it is written."
                for r in st.get("steepest") or [] if r.get("line")]
    if w == "middle_lines":
        return [f"A DEAD STRETCH (film {r['film']}): {r.get('lost')} of 100 left within 15 seconds at {int(r.get('s') or 0)} s, on the line '{r.get('line', '')}'. That stretch and what was seen there go to this writer and to the whole-film check."
                for r in st.get("middle") or []]
    if w == "earlier_change": return ["THE FIRST SCENE CHANGE comes earlier than the last films' did: change the scene inside the opening's first stretch, then open the promise again at once."]
    if w == "other_opening": return ["Open this film ANOTHER WAY than the last films that lost their viewers in the first 30 seconds did."]
    return []

def week_lines(now=None):
    """The weekly mail's one sentence: the newest film's figures and the change they set. [] while no door was ever shut twice (nothing is said from one film)."""
    if not on(): return []
    now = now or now_utc(); st = state(); mets = measured(now)
    if not mets: return []
    latest = mets[-1]; word = str(st.get("change") or "")
    if latest["winner"] and not word: word = "followup_next"
    if not word and st.get("tried") and latest["door"] in STEPS: word = STEPS[latest["door"]][0]      # every change tried and taken back: the figures still get their sentence
    if not word: return []
    bits = []
    imp = latest["impressions8"] if latest["impressions8"] is not None else latest["impressions4"]
    if imp is not None:
        bits.append(f"Shown to {int(imp):,}")
        if latest["ctr8"]:
            bits.append(f"clicked by 1 in {max(1, round(1 / latest['ctr8']))}")
    elif latest["views"] is not None: bits.append(f"{int(latest['views']):,} views")
    say = (", ".join(bits) + ": " if bits else "The newest long film: ") + PLAIN.get(word, word) + "."
    return [say[0].upper() + say[1:]] if say else []

# ------------------------------------------------------------------ the cards (door 0 only, and the halve card), once each
def _phone_card(st, now):
    from whatifs import notify as NT
    return NT.send("longcold_phone", "Our last long films were shown to almost nobody, so this may be the way we upload, not the films. Put the next film up from your phone, two minutes: that tries another way of sending it. Nothing changes if you do nothing.",
                   [("Put it up by phone", "PHONE UPLOAD")], tier="now", default="nothing changes: films go up as planned",
                   expires_h=24 * 7, dedupe_key="longcold|phone")

def _rest_card(fid, now):
    from whatifs import notify as NT
    days = S("STORY_REST_DAYS", float)
    if days <= 0: return ""
    until = now + dt.timedelta(days=days); day = f"{until:%a} {until.day} {until:%b}"
    set_setting("POSTING_RESTS_UNTIL", iso(until))
    return NT.send("posting_rest", f"YouTube showed our last long films to almost nobody, so posting rests until {day}. Recommended: do nothing, posting goes on by itself on that day; new films are still made and wait. To post earlier, tap Post again now.",
                   [("Post again now", "REST END")], tier="now", default=f"posting goes on by itself on {day}",
                   expires_h=days * 24, dedupe_key=f"longcold|rest|{fid}")

def _halve_card(fid, n, imp, now):
    from whatifs import notify as NT
    try:
        from whatifs import governor as G; full = float(G.limit_inr())
    except Exception: full = S("BUDGET_CEILING_INR", float)
    half = round(full / 2)
    return NT.send("half_year", f"Our last {n} long films were shown to almost nobody (the newest to {int(imp or 0):,} people), and two groups of five films changed nothing. Recommended: halve the spending, from Rs {full:,.0f} to Rs {half:,} a month. The films go on, about half as many. Or keep the money and the plan as they are.",
                   [("Halve the spending", f"BUDGETSET {half}"), ("Keep the money as it is", "BUDGETSET KEEP")], tier="now",
                   default="nothing changes: the money and the films stay as they are", expires_h=24 * 14, dedupe_key=f"longcold|halve|{fid}")

def _by_hand():
    """The by-hand road for long films is joined (cell LONG_BY_HAND)."""
    return "LONG_BY_HAND" in DEFAULTS

def _phone_answer(row, choice):
    """His tap on the phone card: the cell LONG_BY_HAND becomes "private", so the next long film is handed to him to put up, and its numbers say the rest."""
    if str(choice or "").strip().upper() != "PHONE UPLOAD": return "noted"
    set_setting("LONG_BY_HAND", "private")
    log("long films shown to almost nobody: the next film goes up from his phone (LONG_BY_HAND private)")
    return "noted: the next film goes up from your phone"

def register():
    from whatifs import notify as NT
    NT.register("longcold_phone", on_answer=_phone_answer)

# ------------------------------------------------------------------ the daily reading
def read(now=None):
    """The daily learning run (and in a pause too: it only reads the Sheet): judge every drawn long film, keep ONE row, fire each card once, and let a winner's follow-up take the next place. No call, no film, no rupee of its own."""
    if not on(): return {}
    now = now or now_utc()
    try:
        mets = measured(now)
        if not mets and not state(): return {}
        st, events = _judge(mets, state().get("activated_keys"))
    except Exception as e:
        log(f"long films' cold start was not read: {scrub(e)[:140]}", "WARN"); return state()
    old = state(); fired = dict(old.get("fired") or {}); keys = dict(old.get("activated_keys") or {})
    key = f"{st.get('door')}:{st.get('change')}:{st.get('since')}" if st.get("change") else ""
    if key: keys.setdefault(key, iso(now))
    st["activated_keys"] = keys; st["activated"] = keys.get(key, "")
    by_id = {f["id"]: f for f in mets}
    for kind, fid, n in events:
        if kind in fired or kind == "phone" and not _by_hand(): continue      # no card whose tap does nothing: it waits, unmarked, for the by-hand road
        if kind in ("rest", "halve") and not S("LOW_VIEWS_SLOW_ON", bool): continue      # few showings slow nothing
        f = by_id.get(fid) or {}
        try:
            if kind == "phone": _phone_card(st, now)
            elif kind == "rest": _rest_card(fid, now)
            elif kind == "halve": _halve_card(fid, n, f.get("impressions4"), now)
            fired[kind] = iso(now)
        except Exception as e: log(f"long films' cold start: the {kind} card was not sent: {scrub(e)[:120]}", "WARN")
    for fid in st["winners"]:
        if f"hit:{fid}" in fired: continue
        f = by_id.get(fid) or {}
        try:
            from whatifs import longlearn as LL
            LL.hit(fid, f.get("yt"), int(f.get("views") or f.get("views7") or 0), now)
        except Exception as e: log(f"long film {fid}: its follow-up idea was not written: {scrub(e)[:120]}", "WARN")
        fired[f"hit:{fid}"] = iso(now)
    for f in mets:      # 1 Jan 2027: at the first door ONE film is enough, once a film: its finished upright scenes go to Instagram and Facebook where they never went. Its title and cover are changed once by daytwo (under 200 showings in its first two days), so not here
        if f["door"] != 0 or f"scenes:{f['id']}" in fired: continue
        try:
            from whatifs import manage as MG, release as REL
            if MG.paused() or not (sent := REL.scenes_again(f["id"], now)): continue
            fired[f"scenes:{f['id']}"] = iso(now); log(f"long film {f['id']} was hardly shown: {len(sent)} sending(s) of its scenes to Instagram and Facebook are tried again")
        except Exception as e: log(f"long film {f['id']}: its scenes were not sent again: {scrub(e)[:120]}", "WARN")
    st["fired"] = fired
    _save(st, now)
    if st.get("change"): log(f"long films: first shut door {st['door']}, change in force {st['change']} since {st.get('since')}")
    return st
