"""The plan's turning points, read once a day: five Shorts that were tried and did not pass, ten that were left, five long story films that stayed small, the first of July, and the switches that wait for our fourth and fifth film. See docs/CURRENT/SYSTEM.md."""
# 24 Dec 2026 (row 29; THE FULL PLAN, section 5: T5, T6, T7). Read from tab Lifetime and the scoreboard: no call of its own, no money. The same films turn a thing once: when he or the desk sets it back, only new films turn it
# again. Never in his pause. What costs or saves his money (T7) is one card, and his tap writes it (eleven._budget_answer).
from __future__ import annotations
import datetime as dt, json
from whatifs.core import S, log, now_utc, parse_iso, safe_rows, scrub, set_setting
from whatifs import lifetime as LIFE, storycold as COLD, storyshort as ST

TRIED_N, KIND_N, LONG_DAYS, KIND_UNDER = 5, 5, 14, 1000
HALF_DAY, HALF_SUBS, HALF_VIEWS = dt.date(2027, 7, 1), 500, 100000
ANSWERS_N, WORDS_N = 4, 5      # the build list's row N12: with so many public story Shorts the short answers go on, and with so many the channel's own words

def _said():
    try: v = json.loads(S("STORY_TURNS") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _keep(name, what): set_setting("STORY_TURNS", json.dumps(dict(_said(), **{name: what}), separators=(",", ":")))

def _tell(name, text, key):
    from whatifs import notify as NT
    log(f"a turn of the plan ({name}): {text}"); NT.send("plan_turn", text, tier="week", dedupe_key=f"plan_turn|{name}|{key}"); return name

def _form(now):
    """T5: the last TRIED_N Shorts that were really shown to strangers and none passed: the next ones are told in form B (storyshort.FORM_B, read from data/story/form_b.md; without a text nothing turns).
    While STORY_3D_ON is FALSE no 3D story is begun, so this turn writes nothing: the upright scene Shorts turn by scenecut's own five (learn_rows)."""
    if not S("STORY_3D_ON", bool): return ""
    seen = {sid: n for _w, sid, n in COLD.films()}; rows = {str(r.get("video_key")): r for r in safe_rows(LIFE.TAB)}
    ids = [sid for sid, unshown in COLD._unshown() if not unshown][-TRIED_N:]; best = int(max([max(seen[i], LIFE.counted(rows[i])) for i in ids] or [0]))
    if str(S("STORY_FORM")).strip().upper() == "B" or len(ids) < TRIED_N or best >= LIFE.STEP_PASSED or set(ids) & set(_said().get("form") or []): return ""
    if not getattr(ST, "FORM_B", ""): log("five Shorts were tried and none passed, but the second form of a story has no text in this code: nothing is turned", "WARN"); return ""
    set_setting("STORY_FORM", "B"); _keep("form", ids)
    return _tell("form", f"The last {TRIED_N} Shorts that strangers were shown did not pass, the best had {best:,} views. The next stories are told another way: one thing, one place, one trouble after another, and they open on what has already happened. You need do nothing.", ids[-1])

def _well(now):
    """T5, its end: LEFT_WELL_N in a row that were left. The stories take another well by themselves (storycold.plan); this says so, once a run."""
    r = COLD.run()
    if r["kind"] != "left" or len(r["ids"]) < COLD.LEFT_WELL_N or _said().get("well") == r["ids"][-1]: return ""
    _keep("well", r["ids"][-1])
    return _tell("well", "Ten Shorts in a row were shown to strangers and left. From now on the stories also begin with another wish or fear than those ten, in turn. You need do nothing.", r["ids"][-1])

def _testing():
    """Is the cold start trying a change just now? A kept one stands and is no test."""
    from whatifs import longcold as LC
    w = LC.now(); return bool(w) and not any(t.get("change") == w and t.get("result") == "kept" for t in LC.state().get("tried") or [])

def _kind(now):
    """T6 (25 Dec 2026): the last KIND_N long story films, each LONG_DAYS days old or older, all under KIND_UNDER views: the writer of the next ones gets one line (longlearn.lines): another
    opening, another wish; he is told that. Their number never changes."""
    mine = {str(r.get("id")): r for r in safe_rows("Specials") if r.get("kind") == "setfilm"}
    rs = [(str(r.get("video_key")), int(LIFE.counted(r))) for r in sorted(safe_rows(LIFE.TAB), key=lambda r: str(r.get("published"))) if r.get("kind") == "long" and str(r.get("video_key")) in mine
          and (parse_iso(r.get("published")) or now) <= now - dt.timedelta(days=LONG_DAYS) and LIFE.judged(LIFE.counted(r), r.get("published"), "long") != "old"][-KIND_N:]
    best = max([n for _i, n in rs] or [0])
    if best >= KIND_UNDER and _said().get("long_line"): _keep("long_line", "")
    if len(rs) < KIND_N or best >= KIND_UNDER or {i for i, _n in rs} & set(_said().get("kind") or []) or _testing(): return ""      # JOB K21: one change at a time
    if best < S("STORY_UNSHOWN_UNDER", float): return ""      # all five shown to almost nobody: that says nothing about their openings or wishes
    from whatifs import hitshape as HS
    k = (int(_said().get("long_open", -1)) + 1) % len(HS.OPENS)      # each turn takes the next opening form
    wishes = "; ".join(dict.fromkeys(w for i, _n in rs if (w := " ".join(str(mine[i].get("premise") or "").split())[:80])))
    _keep("kind", [i for i, _n in rs]); _keep("long_open", k)
    _keep("long_line", f"THE TURN: our last {KIND_N} long films stayed small. Open this one another way than they did: with {HS.OPENS[k]}." + (f" Start from another wish than theirs ({wishes})." if wishes else ""))
    return _tell("kind", f"The last {KIND_N} long films had two weeks each and the best got {best:,} views. What changes: the writer of the next long films is told to open them with {HS.OPENS[k]} and to start from another wish than those {KIND_N} had. Their number stays. You need do nothing.", rs[-1][0])

def _half(now):
    """T7: from HALF_DAY on, once: under HALF_SUBS subscribers and no film at HALF_VIEWS = one card. A count of subscribers that was not read is waited for."""
    from whatifs import governor as G, notify as NT, scoreboard as SB
    if now.date() < HALF_DAY or _said().get("half"): return ""
    subs = next((n for n in (SB._num(r.get("subs"), int) for r in reversed(SB._rows()[-14:])) if n is not None), None)
    if subs is None: return ""
    best = int(max([LIFE.counted(r) for r in safe_rows(LIFE.TAB)] or [0]))
    if subs >= HALF_SUBS or best >= HALF_VIEWS: _keep("half", "it lives"); return ""
    full = G.limit_inr(); half = round(full / 2); _keep("half", now.date().isoformat())
    NT.send("half_year", f"We have {subs:,} subscribers of the {HALF_SUBS} that the first income needs, and our best film has {best:,} views. Recommended: halve the spending, from Rs {full:,.0f} to Rs {half:,} a month for AI and services. "
            "Films go on, about half as many. Or choose another subject: write it to the pipeline on WhatsApp and keep the money.",
            [("Halve the spending", f"BUDGETSET {half}"), ("Keep the money as it is", "BUDGETSET KEEP")], tier="now", default="nothing changes: the money and the films stay as they are", expires_h=24 * 14, dedupe_key="half_year|2027")
    return "half"

def films(now):
    """How many story Shorts of ours are public on the channel we post on now: since cell JUDGE_FROM (an earlier channel's are older), 0 while it is empty."""
    t0 = parse_iso(S("JUDGE_FROM")); mine = {str(r.get("id")) for r in safe_rows("Specials") if ST.told(r)}
    return sum(1 for key, _y, pub, kind in LIFE._public() if kind == "short" and str(key) in mine and t0 and (t := parse_iso(pub)) and t0 <= t <= now)

def _switch(name, cell, n, now, text):
    """Row N12: a cell that waits for the n-th film is written TRUE once and never written back; whoever switches it off later is not overruled."""
    if _said().get(name) or films(now) < n: return ""
    was = S(cell, bool)
    if not was: set_setting(cell, "TRUE")
    _keep(name, now.date().isoformat())
    return "" if was else _tell(name, text, n)

def _answers(now):
    """Who sends them: the program in step 3 alone (publish.may_comment); before it they lie ready on the person's page (community.answer_viewers, postpage). With the cell off as before QUIET1."""
    from whatifs import handback as HB, postpage as PP
    does = ("the channel writes back to at most five real viewers on each new Short, in its first two days. You need do nothing." if HB.talks("short") or not HB.hands_off()
            else f"answers to real viewers of our new videos stand ready to copy on your posting page, the newest {PP.ANSWERS_MOST} at a time. Nothing is sent by itself: copy the ones you like.")
    return _switch("answers", "SHORT_ANSWERS_ON", ANSWERS_N, now, f"{ANSWERS_N} of our stories are public. From now on {does}")

def _words(now):
    done = _switch("words", "CHANNEL_WORDS_ON", WORDS_N, now, f"{WORDS_N} of our stories are public. From today the channel's description and search words are our own text. You need do nothing.")
    if done: set_setting("SEO_WEEK_AT", "")      # the weekly look (seo.weekly) has its turn at the next tick, so they are written the same day
    return done

def _scene(now):
    """30 Dec 2026: the first film of the painted look is public = its scene Shorts are switched on, once; whoever switches them off later is not overruled. A film of an older look is never cut (scenecut._run)."""
    if _said().get("scene") or not S("PAINTED_ON", bool): return ""
    from whatifs import scenecut as SC
    if S("SCENE_ON", bool): _keep("scene", now.date().isoformat()); return ""
    recs = {str(r.get("id")): str(r.get("json") or "") for r in ST.rows("comicrec")}
    if not any('"painted"' in recs.get(str(r["id"]), "") for r in SC.films(now)): return ""
    set_setting("SCENE_ON", "TRUE"); _keep("scene", now.date().isoformat())
    return _tell("scene", "Our first long film of the painted look is public. From now on Shorts are made out of its scenes by themselves. You need do nothing.", 1)

def daily(now=None):
    """The daily job (manage.learn), never in his pause. Returns what turned today; one that cannot be read stops none of the others."""
    from whatifs.manage import paused
    now = now or now_utc(); out = []
    if paused() or not ST.on(): return out
    for fn in (_form, _well, _kind, _half, _answers, _words, _scene):
        try: out += [x for x in [fn(now)] if x]
        except Exception as e: log(f"a turning point of the plan was not read ({fn.__name__.strip('_')}): {scrub(e)[:120]}", "WARN")
    return out

def register():
    from whatifs import eleven as EL, notify as NT
    NT.register("half_year", on_answer=EL._budget_answer)
