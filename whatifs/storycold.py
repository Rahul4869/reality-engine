"""The cold start of the story Shorts: what the Shorts feed did with each of them, what the next story changes by it, and the one line he gets. See docs/CURRENT/SYSTEM.md."""
# 23 Dec 2026. For a story in the place of coldstart.py's count of Shorts in a row; every other form keeps coldstart.py. Read from tab Lifetime, where the feed's views stand already: no call of its own, and as
# lifetime.tick reads each film again every day, a film moves on by itself. LEFT_N in a row that were tried and left: the next stories open with another kind of first moment and follow another shape, the wells
# stay. LEFT_FORM_N: they are also told another way, once he was told so (the look stays: one steady base). PASSED_N that passed and were not pushed on: the making stays, the subject comes from another well.
from __future__ import annotations
import json
from whatifs.core import S, log, now_utc, safe_rows, set_setting
from whatifs import lifetime as LIFE, storyshort as ST

LEFT_N, LEFT_FORM_N, PASSED_N = 3, 6, 3
OPENS = ("it has already happened", "something that should not be there", "the power seen at work", "somebody says a thing that stops the thumb", "the one question")      # the writer's own five (storyshort.FORM), the least usual first
FORMS = {"told by the one it happens to": "TOLD BY THE ONE IT HAPPENS TO. There is no NARRATOR: he tells it himself while it happens, in his own voice, as \"I\", the way one tells it to one's best friend. The others speak for themselves.",
         "told only by what the people say to each other": "TOLD ONLY BY WHAT THE PEOPLE SAY TO EACH OTHER. There is no NARRATOR and nobody explains anything: we understand it from what they say, from what they do not say, and from the pictures."}
NONE = {"left": 0, "opens": "", "form": "", "well": "", "but": (), "wells": (), "say": ""}

def feed(r):
    """What the Shorts feed did with one film, from its row of tab Lifetime: "never", "left", "between", "passed", "breakout", or "" (not read yet, or YouTube has not said). YouTube counts views by source for each
    PACIFIC day, days late, and leaves out a source under a count it does not publish: no SHORTS row is no zero. Only a film whose public count, too, is under STORY_NEVER_UNDER was shown to nobody."""
    if LIFE._n(r.get("covered")) < 2 or not str(r.get("sources") or "").strip(): return ""
    n = sum(LIFE._n(d[1]) for d in LIFE._js(r["sources"]).get("SHORTS") or [])
    if n > 1: return "left" if n < LIFE.STEP_TESTED else "between" if n < LIFE.STEP_PASSED else "passed" if n < ST.PUSHED else "breakout"
    late = [LIFE._n(m[1]) for k, m in LIFE._js(r.get("marks")).items() if int(k) >= 2]      # his public count, taken when it was two days old or older
    return "never" if late and max(late + [sum(LIFE._n(d[1]) for d in LIFE._js(r.get("days") or "[]"))]) < S("STORY_NEVER_UNDER", float) else ""

def films():
    """[(what the feed did, the Short's id, its public count)] of our story Shorts, in the order they went public; those of before JUDGE_FROM are left out."""
    mine = {str(r.get("id")) for r in safe_rows("Specials") if ST.told(r)}; out = []
    for r in sorted((r for r in safe_rows(LIFE.TAB) if str(r.get("video_key")) in mine), key=lambda r: str(r.get("published"))):
        n = max([LIFE._n(m[1]) for m in LIFE._js(r.get("marks")).values()] or [0])
        if LIFE.judged(n, r.get("published")) != "old": out.append((feed(r), str(r["video_key"]), int(n)))
    return out

def run():
    """{"kind": "left", "passed", "breakout" or "", "ids": the films in a row of that kind, newest first}. A film between the two lines (900 to 1,499), one that was never tried and one YouTube has not spoken
    about count for no run and reset none."""
    seen = [f for f in films() if f[0] in ("left", "passed", "breakout")]; kind = seen[-1][0] if seen else ""; ids = []
    for what, sid, _n in reversed(seen):
        if what != kind: break
        ids.append(sid)
    return {"kind": kind, "ids": ids}

def never(): return {sid for what, sid, _n in films() if what == "never"}

def _stories():
    out = []
    for r in ST.rows():
        try: st = json.loads(r.get("json") or "{}"); ST.spoken(st), st["beats"][0]["shots"][0]["start"]
        except (ValueError, KeyError, TypeError, AttributeError, IndexError): st = {}      # one broken cell stops no other story
        out.append((str(r.get("short_id")), dict(st, well=r.get("well"))))
    return out

def _turn(some, used):
    """The one of `some` that was used longest ago, one that never was first. ALL written stories count, not only those with numbers: many are made before the first number comes."""
    return min(some, key=lambda x: max((i for i, u in enumerate(used) if u == x), default=-1))

def plan(order=None):
    """What the next story does otherwise, NONE = nothing: {"left": films in a row that were left, "opens": the kind of its first moment, "form": how it is told, "well": the well it comes from, "but": shapes
    it does not follow, "wells": wells it does not come from, "say": all of it in the writer's words}."""
    r = run(); n = len(r["ids"]); told = _stories(); ours = [st for i in r["ids"] for sid, st in told if sid == i]
    if r["kind"] == "left" and n >= LEFT_N:
        opens = _turn(OPENS, [st.get("opens_as") for _s, st in told]); form = _turn(list(FORMS), [st.get("told_as") for _s, st in told]) if n >= LEFT_FORM_N and _told().get("form") else ""
        first = [f"- \"{next((l['say'] for l in ST.spoken(st)), '')[:120]}\" | {st['beats'][0]['shots'][0]['start'][:160]}" for st in ours[:3] if st.get("beats")]
        say = (f"THE LAST {n} FILMS WERE SHOWN TO STRANGERS, AND THEY LEFT. They began like this:\n" + "\n".join(first) + f"\nSo this time beat 1 and all five openings are of this ONE kind: {opens}, in five different ways, and none of them begins like those."
               + (" Follow one of the SHAPES THAT BROKE OUT above and name its id in the field shape." if ST._stock()[0] else "") + (f"\nWHAT ELSE IS DIFFERENT: {FORMS[form]}" if form else ""))
        return dict(NONE, left=n, opens=opens, form=form, but=tuple(st["shape"] for st in ours if st.get("shape")), say=say)
    if r["kind"] == "passed" and n >= PASSED_N and not (order or {}).get("after"):      # a hit's follow-up keeps the hit's own feeling
        wells = tuple(dict.fromkeys(st["well"] for st in ours)); well = _turn([w for w in ST.WELLS if w not in wells] or list(ST.WELLS), [st["well"] for _s, st in told])
        return dict(NONE, well=well, wells=wells, say=f"THIS TIME take the story from the well {well}. The last {n} films ({', '.join(wells)}) passed their first test and none was carried further: write it as well as those were written, about something else that people secretly wish or dread.")
    return NONE

def missed(st, p):
    """What the draft left out of the plan, as faults for its one rewrite; they hold nothing."""
    return ([("shape", "name in the field shape the id of the ONE shape it follows, and tell it on that shape")] if p["left"] and not st["shape"] and ST._stock()[0] else []) \
        + ([("well", f"it comes from the well {st['well']} again: take it from the well {p['well']}")] if st["well"] in p["wells"] else [])

def mark(st, p):
    """The story with what the plan changed on it: the next stories turn on by it, and its row says it."""
    if not p["left"]: return st
    return dict(st, opens_as=p["opens"], told_as=p["form"], followed=f"{st['followed']}; after {p['left']} films that were left it opens another way ({p['opens']})" + (f" and is {p['form']}" if p["form"] else ""))

def _told():
    try: v = json.loads(S("STORY_COLD_TOLD") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def tell(now=None):
    """The tick, after lifetime's reading, never in a pause: one line for the films nobody was shown (each film once), and one BEFORE the stories are told another way. Returns how many lines went out."""
    from whatifs import notify as NT
    from whatifs.manage import paused
    if paused(): return 0
    told = _told(); was = json.dumps(told); n = 0; name = {str(r.get("id")): " ".join(str(r.get("title") or "a Short").split()).rstrip("?.!")[:55] for r in safe_rows("Specials")}
    new = [(sid, v) for what, sid, v in films() if what == "never" and sid not in (told.get("never") or [])]
    if new:
        rest = f" and {len(new) - 2} more" if len(new) > 2 else ""
        NT.send("cold_start", f"YouTube has shown {'this Short' if len(new) == 1 else f'these {len(new)} Shorts'} to nobody yet: " + ", ".join(f"\"{name.get(sid, 'a Short')}\" ({v} views)" for sid, v in new[:2]) + rest
                + ". That says nothing about the film, so nothing is changed.", tier="now", expires_h=24 * 7, dedupe_key=f"story_cold|never|{new[0][0]}")
        told["never"] = ((told.get("never") or []) + [sid for sid, _v in new])[-200:]; n += 1
    r = run(); six = r["kind"] == "left" and len(r["ids"]) >= LEFT_FORM_N
    if six and not told.get("form"):
        NT.send("cold_start", f"{len(r['ids'])} story Shorts in a row were shown by YouTube and left by the viewers. From the next one on they are also told another way, in turn: " + ", then ".join(FORMS) + ". The look of the pictures stays.",
                tier="now", expires_h=24 * 7, dedupe_key=f"story_cold|form|{r['ids'][-1]}")
        told["form"] = 1; n += 1
    elif told.get("form") and not six: NT.close_key("story_cold|form|", "a story Short passed", prefix=True); told["form"] = 0
    if json.dumps(told) != was: set_setting("STORY_COLD_TOLD", json.dumps(told, separators=(",", ":"))); log(f"the stories' cold start: {n} line(s) to him, {len(r['ids'])} in a row {r['kind'] or 'unread'}")
    return n
