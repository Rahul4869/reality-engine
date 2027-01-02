"""The pipeline compares its plan with the facts once a day, one row a pair on tab Plan_Facts, and on the 1st the mix of long films and Shorts by the minutes watched for a rupee. See docs/CURRENT/SYSTEM.md."""
# 26 Dec 2026. No model and no paid call. Work starts only through the doors that exist (setfilm.start, the ideas round, the writing ahead), and each asks the money again. A stop, a cap and a top are read,
# never written: only the cells of MAY_WRITE are, and a value he typed there stays. Never in his pause. What cannot be read is "not read", never 0.
from __future__ import annotations
import calendar, datetime as dt, json, statistics
from whatifs import core
from whatifs.core import DEFAULTS, S, log, now_utc, parse_iso, scrub, set_setting, store
from whatifs import comicfilm as CF, comicidea as CI, governor as G, lifetime as LIFE, machine_time as MT

TAB = "Plan_Facts"
MAY_WRITE = ("FACTS_OVER", "FACTS_STATE", "MIX_LONG", "MIX_SHORT", "STAGE_ROAD")
NOT_READ = "not read"
OFF = ("", "the long films are off", "nothing")
OVER = 1.15                                  # pair 6: so far above the day's line and no new film is begun until the line is met
MODAL_NEAR = 2.0                             # pair 12: USD under Modal's stop that count as at it
TELL_FILM, TELL_SHORT = 350.0, 60.0          # pairs 1 and 2: a keep above this is told
MIX_DAYS, MIX_EACH, MIX_LEAST, MIX_HIT, MIX_LOOKS = 40, 5, 6, 20000, 3      # pair 15: the films of a month, so many of each kind, never under, a hit, the months it only writes

def _put(cell, value):
    """The one writer of this module."""
    if cell not in MAY_WRITE: raise ValueError(f"{cell} is not this step's to write")
    if str(S(cell) or "") != value: set_setting(cell, value)

def _state():
    try: v = json.loads(S("FACTS_STATE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _note(name, what): _put("FACTS_STATE", json.dumps(dict(_state(), **{name: what}), separators=(",", ":")))

def _mine(cell):
    """Does the cell hold what was written here last (never written: its default)? Another value is his."""
    return str(S(cell) or "").strip() == _state().get(cell, DEFAULTS[cell][0])

def _move(cell, value):
    if not _mine(cell): return False
    _put(cell, value); _note(cell, value); return True

def _say(key, text):
    from whatifs import unwatched as UNW
    UNW._say_once(text, f"facts|{key}", "nothing changes by this message")

def _month_days(now): return calendar.monthrange(now.year, now.month)[1]

def _paid():
    """{id: the rupees of its rows on Cost_Log}; raises while a cost cannot be read."""
    if G.costs_unread(): raise ValueError(G.UNREAD)
    out, unread = {}, set()
    for r in store().rows("Cost_Log"):
        if r.get("basis") == "summary": continue
        key, inr = G._film_of(r), core.rupees(core.plain_money(r.get("inr")))
        if inr is None: unread.add(key)
        else: out[key] = out.get(key, 0.0) + inr
    return {k: v for k, v in out.items() if k not in unread}      # one row that cannot be read: that film's cost is not known

def _comics(): return [r for r in store().rows("Specials") if r.get("kind") == "setfilm" and r.get("format") == "comic"]

# ------------------------------------------------------------------ pair 6 first: pairs 4, 5 and 7 and comicfilm.room go by what it says
def _line(now):
    """The money of the days so far and of two films ahead, never more than the month's: a film is paid days before its evening, and the voice and the directing of the next ones while one still moves (1 Jan 2027)."""
    return min(G.cap_inr(), G.cap_inr() * now.day / _month_days(now) + (2 * G.long_price() if S("COMIC_ON", bool) else 0.0))

def held(now):
    """Is the money used ahead of the days, so that only begun films go on? Asked by comicfilm.room; it ends the moment the line is met.
    Job 95 (3): while the month's cap still has room for one more film at its price, the day line stops no new film - the films' own date rule
    (the month's count and the week's pace in comicfilm.room) decides; the month's cap itself is untouched and still stops the one too many."""
    if not (str(S("FACTS_OVER") or "") == f"{now:%Y-%m}" and G.own_spend_inr(now) > _line(now)): return False
    return G.remaining_inr() < G.long_price()

def _money(now):
    if G.costs_unread(): raise ValueError(G.UNREAD)
    cap, used, line, month = G.cap_inr(), G.own_spend_inr(now), _line(now), f"{now:%Y-%m}"
    over = used > line * OVER or (S("FACTS_OVER") == month and used > line)
    stop = "only begun films go on until the line is met" if G.remaining_inr() < G.long_price() else "the month still has room, so new films go by their date"      # job 95 (3)
    done = (f"over: {stop}" if over else "nothing") if _move("FACTS_OVER", month if over else "") else "FACTS_OVER is his: not touched"
    if now.day in (15, 25): _say(f"money|{now:%Y-%m-%d}", f"Rs {max(0.0, cap - used):,.0f} of this month's Rs {cap:,.0f} are free.")
    return f"Rs {line:.0f} by today (cap Rs {cap:.0f})", f"Rs {used:.0f} used", done

# ------------------------------------------------------------------ pairs 1 to 5
def _price(now, nr, what, cell, stop, rows, n, tell):
    """Pairs 1 and 2 record and tell: governor.keeps_write is the keeps' one writer."""
    paid = _paid(); got = [c for r in sorted(rows, key=lambda r: str(r.get("ts") or ""), reverse=True) if (c := paid.get(str(r.get("id")), 0.0)) > 0][:n]
    kept = G._kept_inr(cell, stop)
    if str(S(cell) or "") and kept > tell: _say(f"price{nr}|{now:%Y-%m}", f"A {what} is now kept at Rs {kept:.0f} (over Rs {tell:.0f}), by what the last ones cost.")
    return f"kept Rs {kept:.0f}, never above Rs {stop:.0f}", "last: Rs " + ", ".join(f"{c:.0f}" for c in got) if got else f"no {what} yet", "kept by governor.keeps_write"

def _film_price(now): return _price(now, 1, "long film", "COMIC_KEEP_INR", CF.cap_inr(), G.of_this_drawer(_comics()), 3, TELL_FILM) if G.long_first() else OFF

def _short_price(now):
    from whatifs import shorts2 as SH
    return _price(now, 2, "redrawn Short", "SHORT_KEEP_INR", G._short_stop(), [r for r in G.redrawn_shorts() if SH._made(r)], 5, TELL_SHORT) if G.long_first() else OFF

def _pace(now):
    if not G.long_first(): return OFF
    most, was = CF.week_most(now), _state().get("pace")
    if was and was != most: _say(f"pace|{now:%Y-%m-%d}", f"The long films' pace is now {most} a week (it was {was}).")
    _note("pace", most)
    return f"{S('COMIC_WEEK_FIRST', int)} a week, {S('COMIC_WEEK_THEN', int)} after three passed at first try", f"{most} a week", "set by comicfilm.week_most"

def _ask_door(now, what):
    from whatifs import setfilm as SF
    return f"asked to start {what}" if SF.start(now) else "no new film job was started (waiting for its normal gap, or nothing is due)"

def _why_not(now):
    """The one reason why no film is asked for, "" = none."""
    p = CF.runnable(now) or (None if CF.may_begin(now) else CF.current())
    if p: return f"a film is in the making or held: {p.get('title')}"
    if held(now): return "the money used is ahead of the days"
    if G.remaining_inr() < G.long_price(): return "the month's money has no room for one more"
    if not (CF.ideas() or CF._line() or CF._ready()): return "no idea and no paper waits"
    return "" if CF.room(now) else "the week's pace or the month's top is full"

def _films(now):
    if not G.long_first(): return OFF
    top, pace = G.comic_month(now), CF.week_most(now); due, have = min(top, pace * now.day // 7), CF.begun(now); done = "nothing"
    if now.day <= 7: have += sum(1 for r, d in CF.papers() if CF._alive(r) and (t := parse_iso(d.get("begun") or r.get("ts"))) and dt.timedelta(0) < now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - t <= dt.timedelta(days=7))      # 30 Dec 2026: films begun in the last week of the month before are this week's films; without them the first days of a month cried "behind"
    dropped = sum(1 for r, d in CF.papers() if str(r.get("short_id") or "").startswith("none") and not d.get("alive_killed") and (t := parse_iso(d.get("begun") or r.get("ts"))) and (t.year, t.month) == (now.year, now.month))
    if due - have > 1:
        done = _why_not(now) or _ask_door(now, "the next film")
        extra = f"; {dropped} started and dropped this month" if dropped else ""
        _say(f"films|{now:%G-W%V}", f"Long films are {due - have} behind: {have} made or in progress of {due} planned this month{extra}. {done}.")
    return f"{due} begun by today ({pace} a week, top {top})", f"{have} made or in the making", done

def _shorts(now):
    if not G.long_first(): return OFF
    from whatifs import scenecut as SC, shorts2 as SH
    top = G.shorts_plan(now); due, have = top * now.day // _month_days(now), SH.made_this_month(now); done = "nothing"
    if due - have > 2:
        done = "the money used is ahead of the days" if held(now) else _ask_door(now, "a scene of a film") if SC.due(now) else "no film has a scene to draw now" if S("SCENE_ON", bool) or S("STORY_3D_ON", bool) else "none can be made: your Sheet's cell SCENE_ON is FALSE"
        if due - have >= 4: _say(f"shorts|{now:%Y-%m}", f"The Shorts are {due - have} behind: {have} of {due} made this month. {done}.")
    return f"{due} made by today (top {top})", f"{have} made", done

# ------------------------------------------------------------------ pairs 7 to 10
def _stock(now):
    if not G.long_first(): return OFF
    need, ideas, papers = 2 * CF.week_most(now), len(CI.ideas("waiting")), len(CF._line() + CF._ready()); done = "nothing"
    if not ideas + papers: _say(f"stock|{now:%Y-%m}", "No idea and no finished paper waits for a long film.")
    if ideas + papers < need:
        if held(now): done = "the money used is ahead of the days"
        else:
            from whatifs import quietday as QD      # the writing ahead runs in its own job (preprod.yml): this one has 60 minutes and another queue
            did = ["ran the ideas round"] if CI.needed() and CI.weekly([], now) else []
            if QD._preprod(now): did.append("started the writing ahead")
            done = " and ".join(did) or "asked: the ideas round did not run and no writing ahead was started"
    return f"{need} waiting (two weeks of the pace)", f"{ideas} ideas and {papers} papers wait", done

def _credit(now):
    from whatifs.org import finance as FIN
    l = next((l for l in FIN.line_state(now) if l["open"]), None)
    if not l: return "used up by its last day", "no free credit is open", "nothing"
    days = (dt.date.fromisoformat(l["until"]) - now.date()).days
    done = "the shelf of long papers is raised (unwatched.shelf_rises)" if S("COMIC_STOCK_WAS") else "nothing: unwatched.shelf_rises raises the shelf in the last days"
    return f"used up by {l['until']}", f"Rs {l['left_inr']:.0f} of Rs {l['amount_inr']:.0f} left, {days} days left", done

def _half_price(now): return "film writing at half price once the credit ended", "", "not built: no door writes a paper a day earlier"

def _minutes(now):
    est, got = MT._pairs("MACHINE_EST_USD")["stage"], MT._state(now)["avg"].get("stage") or []
    plan = f"USD {est:.2f} a film"
    if not got: return plan, "no Stage run read yet", "nothing"
    avg = MT._mean(got)
    if avg > 2 * est: _say(f"stage|{now:%Y-%m}", f"A long film's drawing costs USD {avg:.2f} of GitHub's machines, more than double the USD {est:.2f} planned.")
    return plan, f"USD {avg:.2f} (last {len(got)} Stage runs)", "machine_time keeps the average and the room is asked with it"

# ------------------------------------------------------------------ pairs 11 to 13: where the films are drawn. The cell that moves the drawing is STAGE_ROAD (stagejob.road); STAGE_WHERE would move cap cells (allin.follow)
def _github(now):
    """(has GitHub's month room for the drawings still to come, plan, fact)."""
    if MT.repo_public() is True: return True, "GitHub's month", "the code is public: its machines cost nothing"
    r = MT.reading(now)
    if not r["fresh"]: raise ValueError("GitHub's machine time was not counted lately")
    seen, films = MT.shown(now), G.long_kept(now)
    each = MT._mean(MT._state(now)["avg"].get("stage")) or MT._pairs("MACHINE_EST_USD")["stage"]
    most = min(MT.INCLUDED + S("GITHUB_MONTH_MOST_INR", float) / (S("USD_INR", float) or 117.0), r["limit"]); need = seen["used"] + seen["live"] + films * each
    return need <= most, f"USD {most:.2f} this month", f"USD {need:.2f} with {films} films still to draw"

def _modal():
    """(has Modal's month room, counted, stop) by our own count, tab Free_Motion."""
    from whatifs import freemotion as FM
    used, stop = FM.used_usd(), FM.stop_usd()
    return used < stop - MODAL_NEAR, used, stop

def _road(value, done):
    if str(S("STAGE_ROAD") or "") == value: return "nothing"
    return done if _move("STAGE_ROAD", value) else "STAGE_ROAD is his: not touched"

def _wait(now):
    r = MT.reading(now); day = f" GitHub's room ends about {r['wall'].day} {r['wall']:%B}." if r["wall"] else ""
    _say(f"wait|{now:%Y-%m}", "Neither GitHub's nor Modal's month has room to draw the long films still planned: they wait until the 1st." + day)
    return "films wait for the 1st"

def _github_month(now):
    ok, plan, fact = _github(now)
    if not ok: done = _road("modal", "the next drawings go to Modal") if _modal()[0] else _wait(now)
    elif str(S("STAGE_ROAD") or "") != "auto" and _mine("STAGE_ROAD") and _modal()[0]: done = _road("auto", "both have room again: the drawing is back to auto")
    else: done = "nothing"
    return plan, fact, done

def _modal_month(now):
    ok, used, stop = _modal()
    done = "nothing" if ok else _road("machines", "the drawing goes back to GitHub") if _github(now)[0] else _wait(now)
    try:
        from whatifs import flowplan as FP
        films = G.long_kept(now); need = films * FP.usual_usd() if FP.on() and S("PAINTED_ON", bool) and films else 0.0
        if need > stop - used: _say(f"machine|{now:%Y-%m}", f"The film machine's month has USD {stop - used:.0f} left and {films} films still to move need about USD {need:.0f}: the scenes it does not carry are bought instead, each film inside its own stop.")
    except Exception as e: log(f"the film machine's month could not be looked ahead ({type(e).__name__})", "WARN")
    return f"USD {stop:.0f} a month", f"USD {used:.2f} counted this month", done

def _dead_run(now): return "a dead run is asked again after twice the usual length", "", "not built: no Stage run's length is kept and stagejob.WAIT_H is no cell"

# ------------------------------------------------------------------ pair 14
def _views(now):
    films = {str(r.get("id")): r for r in _comics()}; read = []; newest = ""
    for r in sorted((r for r in store().rows(LIFE.TAB) if str(r.get("video_key")) in films), key=lambda r: str(r.get("published"))):
        newest = str(r.get("video_key")); t = parse_iso(r.get("published")); days = LIFE._js(r.get("days")); ok = isinstance(days, list)      # days that cannot be read are no 0 views
        s = LIFE.step(LIFE._js(r.get("marks")), days if ok else [], int(LIFE._n(r.get("covered"))) if ok else 0, (now - t).total_seconds() / 86400 if t else 0)
        if s["step"] != "": read.append(s["views"])
    last, sec = read[-3:], LIFE._n(films.get(newest, {}).get("sec"))
    if len(last) == 3 and max(last) < LIFE.STEP_TESTED: _say(f"views|{now:%Y-%m}", f"The last three long films each had under {LIFE.STEP_TESTED} views 48 hours after going public.")
    fact = ("views at 48 h: " + ", ".join(f"{v:,}" for v in last) if last else "no film read at 48 h") + (f"; newest {sec:.0f} s" if sec else "; length not read")
    return f"{LIFE.STEP_TESTED} / {LIFE.STEP_PASSED:,} views at 48 h; {CF.SECONDS[0]:.0f}-{CF.SECONDS[1]:.0f} s", fact, "nothing: turns.py acts"

# ------------------------------------------------------------------ pair 15: the mix
def _watched(now):
    """({"long": [(minutes watched in its first 7 days for a rupee, public views)], "short": [...]}, a hit among them) of the films public in the last MIX_DAYS days. One with a figure missing is not counted."""
    mine = {str(r.get("id")): r for r in store().rows("Specials") if r.get("kind") == "short" or (r.get("kind") == "setfilm" and r.get("format") == "comic")}
    paid, got, hit = _paid(), {"long": [], "short": []}, False
    for r in store().rows(LIFE.TAB):
        key = str(r.get("video_key")); m, t = mine.get(key), parse_iso(r.get("published"))
        if not m or not t or not 0 <= (now - t).days <= MIX_DAYS: continue
        views = LIFE.counted(r); hit = hit or views > MIX_HIT
        days, sec, inr = LIFE._js(r.get("days")), LIFE._n(m.get("sec")), paid.get(key, 0.0)
        if (now - t).days < 7 or LIFE._n(r.get("covered")) < 7 or not isinstance(days, list) or sec <= 0 or inr <= 0: continue
        got["short" if m.get("kind") == "short" else "long"].append((sum(LIFE._n(d[3]) for d in days if int(d[0]) < 7) * sec / 60 / inr, views))      # d[3]: views x share watched
    return got, hit

def _median(films): return statistics.median(x for x, _v in films)

def _stronger(got):
    """(the stronger kind, ""), or ("", why none is): at least a third more minutes a rupee, also with any one film taken out."""
    win, lose = sorted(got, key=lambda k: _median(got[k]), reverse=True)
    clear = lambda a, b: _median(a) > 0 and _median(a) * 3 >= _median(b) * 4
    if not clear(got[win], got[lose]): return "", "the difference is under a third"
    one_out = lambda xs: [xs[:i] + xs[i + 1:] for i in range(len(xs))]
    if not all(clear(a, got[lose]) for a in one_out(got[win])) or not all(clear(got[win], b) for b in one_out(got[lose])): return "", "one film makes the difference"
    return win, ""

STAY = "nothing moves: the long films stay, more long films than Shorts are ordered"      # K46: whatever the Shorts earn, nothing is taken from the long films

def _tell(now, line):
    """K46: whenever the mix moves by itself he gets one line."""
    from whatifs import notify as NT
    NT.send("strategy", line, tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"strategy|mix|{now:%Y-%m}")

def _back(was):
    """Last month's cells given back, but never one that would take from the long films -> did any move."""
    lowers = lambda c, v: c == "MIX_LONG" and (not str(S(c) or "").isdigit() and str(v).isdigit() or str(S(c) or "").isdigit() and str(v).isdigit() and int(v) < int(S(c)))
    return [c for c, v in was.items() if str(S(c) or "") != v and not lowers(c, v) and _move(c, v)]

def _step(now, win):
    """Two films a month from the Shorts to the long films -> (what was done, what to give back). Never from the long films."""
    if win != "long": return STAY, None
    lose = "short"; cell = {"long": "MIX_LONG", "short": "MIX_SHORT"}; top = {"long": "COMIC_FILMS_MONTH", "short": "SHORTS_BESIDE_LONG"}
    plan = {"long": min(G.comic_month(now), round(CF.week_most(now) * 30.4 / 7)), "short": G.shorts_plan(now)}
    if plan[lose] - 2 < MIX_LEAST: return f"nothing moves: never under {MIX_LEAST} of the {lose} kind", None
    was = {c: str(S(c) or "") for c in cell.values()}
    if not _move(cell[lose], str(plan[lose] - 2)): return f"nothing moves: {cell[lose]} is his", None
    more = int(was[cell[win]]) + 2 if was[cell[win]].isdigit() else 0      # an empty cell stands at its top already
    gain = f"the {win} kind stands at its top already" if not more else f"{cell[win]} raised again" if _move(cell[win], str(more) if more < S(top[win], int) else "") else f"{cell[win]} is his: not touched"
    return f"two fewer of the {lose} kind a month ({cell[lose]} {plan[lose] - 2}); {gain}", was

def _mix(now):
    if not G.long_first(): return OFF
    got, hit = _watched(now); plan = "more minutes watched for a rupee: at most two films a month"
    if min(len(x) for x in got.values()) < MIX_EACH: return plan, f"{len(got['long'])} long films and {len(got['short'])} Shorts can be read", f"too few films (at least {MIX_EACH} of each): nothing moves"
    fact = "; ".join(f"{name}: {_median(got[k]):.2f} minutes a rupee (median of {len(got[k])}), {sum(v >= LIFE.STEP_PASSED for _x, v in got[k]) / len(got[k]):.0%} passed {LIFE.STEP_PASSED:,} views"
                     for k, name in (("long", "long films"), ("short", "Shorts")))
    win, why = _stronger(got); was = _state().get("mix") or {}; looks = int(was.get("looks") or 0) + 1; last = was.get("last"); new = {"looks": looks}
    if last and last.get("to") == "short":      # an earlier month took from the long films: given back, whatever this month reads
        if _back(last["was"]): done = "what an earlier month took from the long films is given back"; _tell(now, f"The long films get back what an earlier month moved to the Shorts. Nothing to do.")
        else: done = STAY
    elif hit: done = f"nothing moves: a film of the month is a hit (over {MIX_HIT:,} views)"
    elif not win: done = f"nothing moves: {why}"
    elif last and last["to"] != win:
        done = "last month's move is given back" if _back(last["was"]) else STAY if win == "short" else "nothing moves: the cells of last month's move are his"
    elif looks <= MIX_LOOKS: done = f"only written (month {looks} of {MIX_LOOKS}): would move two from Shorts to long films" if win == "long" else STAY
    else:
        done, back = _step(now, win)
        if back is not None: new["last"] = {"to": win, "was": back}
    if done.startswith("two fewer"): _tell(now, "The plan of the month changed by itself: two fewer Shorts a month, because the long films earn more minutes of watching for a rupee. The long films keep their number. Nothing to do.")
    elif done == "last month's move is given back": _tell(now, "The plan of the month changed by itself: last month's change is taken back, and no long film is taken away. Nothing to do.")
    _note("mix", new)
    return plan, fact, done

# ------------------------------------------------------------------ the day
def _decisions(now):
    from whatifs import decided
    return decided.weekly(now)

PAIRS = {6: _money, 1: _film_price, 2: _short_price, 3: _pace, 4: _films, 5: _shorts, 7: _stock, 8: _credit, 9: _half_price, 10: _minutes, 11: _github_month, 12: _modal_month, 13: _dead_run, 14: _views, 15: _mix, 16: _decisions}

def daily(now=None):
    """The daily job (manage.learn), once a day, never in his pause. Each pair stands alone. Returns the rows it wrote."""
    from whatifs.manage import paused
    if paused(): return []
    now = now or now_utc(); day = f"{now:%Y-%m-%d}"; rows = store().rows(TAB)
    if any(str(r.get("day")) == day for r in rows): return []
    got = {}
    for nr, pair in PAIRS.items():
        if nr == 15 and now.day != 1: continue
        if nr == 16 and now.weekday() != 0: continue
        try: got[nr] = pair(now)
        except Exception as e:
            log(f"plan and facts: pair {nr} was not read: {scrub(e)[:120]}", "WARN"); got[nr] = ("", NOT_READ, NOT_READ)
            before = [r for r in rows if str(r.get("pair")) == str(nr)]; n = 0
            while n < len(before) and before[-1 - n].get("done") == NOT_READ: n += 1
            if n >= 2:
                try: _say(f"unread|{nr}|{before[-n].get('day')}", f"Pair {nr} of the daily plan check (tab {TAB}) could not be read three days in a row. The other pairs run.")
                except Exception as x: log(f"plan and facts: the line about pair {nr} was not sent: {scrub(x)[:120]}", "WARN")
    out = [{"day": day, "pair": nr, "plan": p, "fact": f, "done": d} for nr, (p, f, d) in sorted(got.items())]
    store().append(TAB, out)
    return out
