"""The cold start of the story Shorts: what the Shorts feed did with each of them, what the next story changes by it, and the one line he gets. See docs/CURRENT/SYSTEM.md."""
# 23 Dec 2026. For a story in the place of coldstart.py's count of Shorts in a row; every other form keeps coldstart.py. Read from tab Lifetime, where the feed's views stand already: no call of its own, and as
# lifetime.tick reads each film again every day, a film moves on by itself. LEFT_N in a row that were tried and left: the next stories open with another kind of first moment and follow another shape, the wells
# stay. LEFT_FORM_N: they are also told another way, once he was told so (the look stays: one steady base). LEFT_WELL_N: they come from another well as well (row 29, the plan's T5). PASSED_N that passed and were not pushed on: the making stays, the subject comes from another well.
from __future__ import annotations
import json
import datetime as dt
from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, set_setting, store
from whatifs import lifetime as LIFE, storyshort as ST

LEFT_N, LEFT_FORM_N, LEFT_WELL_N, PASSED_N = 3, 6, 10, 3
NEW_TITLE_H, TITLE_MOST = 48, 60      # new_title: the hours a film is left alone; the letters of a title (the Shorts' own rule: packaging.short_titles)
OPENS = ("it has already happened", "something that should not be there", "the power seen at work", "somebody says a thing that stops the thumb", "the one question")      # the writer's own five (storyshort.FORM), the least usual first
FORMS = {"told by the one it happens to": "TOLD BY THE ONE IT HAPPENS TO. There is no NARRATOR: he tells it himself while it happens, in his own voice, as \"I\", the way one tells it to one's best friend. The others speak for themselves.",
         "told only by what the people say to each other": "TOLD ONLY BY WHAT THE PEOPLE SAY TO EACH OTHER. There is no NARRATOR and nobody explains anything: we understand it from what they say, from what they do not say, and from the pictures."}
NONE = {"left": 0, "opens": "", "form": "", "well": "", "but": (), "wells": (), "say": ""}

def feed(r):
    """What the Shorts feed did with one film, from its row of tab Lifetime: "never", "left", "between", "passed", "breakout", or "" (not read yet, or YouTube has not said). YouTube counts views by source for each
    PACIFIC day, days late, and leaves out a source under a count it does not publish: no SHORTS row is no zero. Only a film whose public count, too, is under STORY_NEVER_UNDER was shown to nobody.
    Fewer feed views than STORY_UNSHOWN_UNDER are a handful of people: nobody LEFT it, and it teaches nothing."""
    if LIFE._n(r.get("covered")) < 2 or not str(r.get("sources") or "").strip(): return ""
    n = sum(LIFE._n(d[1]) for d in LIFE._js(r["sources"]).get("SHORTS") or [])
    if n > 1: return "never" if n < S("STORY_UNSHOWN_UNDER", float) else "left" if n < LIFE.STEP_TESTED else "between" if n < LIFE.STEP_PASSED else "passed" if n < ST.PUSHED else "breakout"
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

REST_N, REST_KEY = 3, "posting_rest"
FRESH = ("Recommended: a fresh channel, about 20 minutes of yours. 1. Open youtube.com/channel_switcher and create a channel. 2. On GitHub, tab Actions, open 'Google Sign-in (one time)', type the word channel in the box, "
         "follow its link from the mail that run sends you by e-mail (GitHub hides the client's name in its log, so no link there works) and pick the new channel. 3. Paste the address of the last page into the same box and run it again. 4. Save the key you get by mail on GitHub as the secret G_REFRESH_YT. 5. On your Sheet, tab Settings, empty the cell YT_CHANNEL_MARK and write the new channel's id (youtube.com/account_advanced shows it) into the cell YT_CHANNEL_OURS. "
         "6. On GitHub run Setup, then tap Post again now here. ")

def resting(now=None):
    """Row 26 (T1): the day posting goes on, while it rests, else None. Asked where a Short is sent (release._release) and by the silent stop's alarm; the makers never ask it."""
    t = parse_iso(S("POSTING_RESTS_UNTIL")); return t if t and S("LOW_VIEWS_SLOW_ON", bool) and (now or now_utc()) < t else None

def _unshown():
    """[(the Short's id, did the feed show it to fewer than STORY_UNSHOWN_UNDER?)] of our story Shorts whose first two days are read, in publishing order. One with views and no word from YouTube on where
    they came from is left out: it counts for no run and resets none, as in run(). So is one sent before the last rest ended: what the rest answered is not held against the films after it."""
    line = S("STORY_UNSHOWN_UNDER", float); rows = {str(r.get("video_key")): r for r in safe_rows(LIFE.TAB)}; since = parse_iso(_told().get("rested")); out = []
    for _what, sid, n in films():
        if since and (parse_iso(rows[sid].get("published")) or since) < since: continue
        r = rows[sid]; src = LIFE._js(r.get("sources")); late = any(int(k) >= 2 for k in LIFE._js(r.get("marks")))
        if LIFE._n(r.get("covered")) < 2 or not str(r.get("sources") or "").strip(): continue
        if src.get("SHORTS"): out.append((sid, sum(LIFE._n(d[1]) for d in src["SHORTS"]) < line))
        elif late and LIFE.counted(r) < line: out.append((sid, True))
    return out

def rest(now=None):
    """The tick, never in a pause. T1 of the plan: REST_N story Shorts in a row that the feed showed to almost nobody say nothing of the films, but something of the channel: posting rests STORY_REST_DAYS days with ONE
    card, the films are made and wait, and it goes on by itself. Each film is counted for one rest only; the second time a fresh channel is what is recommended. Returns the card's id, else ""."""
    from whatifs import notify as NT
    from whatifs.manage import paused
    now = now or now_utc(); days = S("STORY_REST_DAYS", float)
    if S("POSTING_RESTS_UNTIL") and not resting(now): set_setting("POSTING_RESTS_UNTIL", ""); NT.close_key(REST_KEY, "posting goes on", prefix=True)
    if paused() or days <= 0 or not S("LOW_VIEWS_SLOW_ON", bool) or resting(now): return ""
    told = _told(); last = _unshown()[-REST_N:]; ids = [sid for sid, _u in last]; before = told.get("rest") or []
    if len(last) < REST_N or not all(u for _s, u in last) or set(ids) & set(before): return ""
    until = now + dt.timedelta(days=days); day = f"{until:%a} {until.day} {until:%b}"
    text = (f"YouTube showed our last {REST_N} Shorts to almost nobody{' again' if before else ''}, so no Short goes out until {day}. "
            + (FRESH + f"New Shorts are still made and wait; if you do nothing, posting goes on here by itself on {day}." if before else "Recommended: do nothing, posting goes on by itself on that day; new Shorts are still made and wait. If the next ones fare the same, a fresh channel is the better way and you get its steps. To post earlier, tap Post again now."))
    set_setting("POSTING_RESTS_UNTIL", iso(until)); told["rest"] = (before + ids)[-60:]; told["rested"] = iso(until); told["never"] = list(dict.fromkeys((told.get("never") or []) + ids))[-200:]
    set_setting("STORY_COLD_TOLD", json.dumps(told, separators=(",", ":"))); NT.close_key("story_cold|never|", "posting rests", prefix=True)
    log(f"{REST_N} Shorts in a row were shown to almost nobody ({', '.join(ids)}): posting rests until {iso(until)}", "WARN")
    return NT.send("posting_rest", text, [("Post again now", "REST END")], tier="now", default=f"posting goes on by itself on {day}", expires_h=days * 24, dedupe_key=f"{REST_KEY}|{ids[-1]}")

def end_rest(row, choice):
    """His tap on that card."""
    if str(choice).strip().upper() != "REST END": return "nothing changed"
    set_setting("STORY_COLD_TOLD", json.dumps(dict(_told(), rested=iso()), separators=(",", ":")))
    set_setting("POSTING_RESTS_UNTIL", ""); return "posting goes on again: the Shorts that wait go out one after the other"

def after_rest():
    """Does posting rest, or has no story of ours gone public since the last rest ended?"""
    from whatifs import ladder as LAD
    end = parse_iso(_told().get("rested"))
    if not end: return False
    ours = {str(r.get("id")) for r in safe_rows("Specials") if ST.told(r)}; return not any((parse_iso(at) or end) > end for sid, at in LAD.posted_at().items() if str(sid) in ours)

def second_title(sid, title):
    """The other title of a told story that still has its first one, "" = none."""
    st = dict(_stories()).get(str(sid)); return _other_title(st, title) if st and title == str(st.get("title") or "") else ""


def after_rest_title(row):
    """The row of a finished story about to be sent: the first one after a rest goes out under the story's other title, when it has one (_other_title). Written on its row first, so that a second try sends the same."""
    st = dict(_stories()).get(str(row.get("id"))) if after_rest() else None; was = str(row.get("title") or "")
    new = _other_title(st, was) if st and was == str(st.get("title") or "") else ""
    if not new: return row
    store().update("Specials", "id", row["id"], {"title": new}); log(f"Short {row['id']}: the first after the rest, so it goes out as '{new}', not as '{was}'", "INFO", row["id"]); return dict(row, title=new)

ASKS = {2: "TRUE", 3: "FALSE", 4: "TRUE", 5: "FALSE"}      # the desk, 24 Dec 2026, a small trial: which of the new channel's films ask their viewer to subscribe (column `ask` of the film's row; "" = not in the trial)
ASK_WORDS = 6      # two seconds of the narrator
ASK_DAYS, ASK_TELLS = 7, 10000      # ... read from each film's seventh day on; under so many views a side its few subscribers are chance
ASK_SAY = (f"ONE ASK, in this film only: give in the field ask_line one line of the NARRATOR of at most {ASK_WORDS} words that asks the viewer to subscribe and is a joke of THIS story: it could stand in no other film. "
           "Name the beat at whose end he says it: one in which all goes well for the one we follow, never in the first eight seconds, more than two pictures away from the turning point and from any deadline, never the last line that is spoken. Write it nowhere else.")
ASK_FREE, ASK_FROM_S = 2, 8      # so many pictures before and after the turn no ask is heard, and none before this second: "New rule: you subscribe" on the stroke of midnight killed the one tense moment of a film (two strangers, 25 Dec 2026)

def ask_fits(st, k):
    """May beat k of the story end with an ask: never before second ASK_FROM_S, never last, and more than ASK_FREE pictures away from every turn (a beat's held breath, and the first picture of the beat that answers the story's question)."""
    at, ends, turns = 0, [], []
    for i, b in enumerate(st["beats"], 1):
        if i == int((st.get("one_question") or {}).get("answered") or 0): turns.append(at + 1)
        if b["sound"].get("silence"): turns.append(at + int(b["sound"]["silence"]))
        at += len(b["shots"]); ends.append(at)
    return 0 < k <= len(ends) and sum(ST.beat_s(b) for b in st["beats"][:k]) >= ASK_FROM_S and any(b["lines"] for b in st["beats"][k:]) and all(abs(t - ends[k - 1]) > ASK_FREE for t in turns)

def ask(slate=""):
    """Does the story `slate` ask its viewer to subscribe: "TRUE", "FALSE", or "" when it is not in the trial? Its number = the stories made before it that go out or went out; one that failed leaves its number to the
    next one, and a story made again keeps what it was."""
    from whatifs import shorts2 as SH
    rows = [r for r in safe_rows("Specials") if ST.told(r)]; was = [str(r.get("ask")).upper() for r in rows if slate and r.get("slate") == slate and str(r.get("ask")).upper() in ("TRUE", "FALSE")]
    if was: return was[-1]
    return ASKS.get(1 + len({r["slate"] for r in rows if r["slate"] != slate and SH._made(r) and (not SH._kept(r) or r.get("status") == SH.TRIAL_KEPT)}), "")

def asked(st, slate):
    """(what stands on the film's row, the story as it is told): with "TRUE" the story's own ask_line is spoken at the end of its beat, where it fits (ask_fits). A story without a line that fits is told as it is and is not in the trial."""
    a = ask(slate); line = st.get("ask_line") or {}; k = int(line.get("beat") or 0); beats = st["beats"]
    if a != "TRUE" or any(l["say"] == line.get("say") for l in ST.spoken(st)): return a, st
    if not line.get("say") or not ask_fits(st, k): log("the trial of one short ask: this film was to carry one, and its story has no line that fits; it is told without", "WARN"); return "", st
    b = beats[k - 1]; new = {"who": ST.NARRATOR, "tone": ST._pick(line.get("tone"), ST.TONES, "", ST.TONES[0]), "say": line["say"], "spare": True, **({"shot": len(b["shots"])} if len(b["shots"]) > 1 else {})}      # spare: left out before a film would be too long
    return a, dict(st, beats=[*beats[:k - 1], dict(b, lines=[*b["lines"], new]), *beats[k:]])

def ask_said(now=None):
    """A line of the weekly mail: the new subscribers per 1,000 views of the films that ask, beside those of the trial that do not. [] until both have a film that is ASK_DAYS old."""
    from whatifs import ladder as LAD
    now = now or now_utc(); at = LAD.posted_at(); read = {str(a.get("yt_id")): a for a in safe_rows("Analytics") if a.get("yt_id")}; got = {"TRUE": [], "FALSE": []}
    for r in safe_rows("Specials"):
        a, t, k = read.get(str(r.get("yt_id") or "")), parse_iso(at.get(r.get("id"))), str(r.get("ask")).upper()
        if ST.told(r) and k in got and a and t and now - t >= dt.timedelta(days=ASK_DAYS) and LIFE._n(a.get("views")) > 0: got[k].append((LIFE._n(a.get("subs")), LIFE._n(a["views"])))
    if not all(got.values()): return []
    n = {k: sum(v for _s, v in x) for k, x in got.items()}; said = lambda k: f"{1000 * sum(s for s, _v in got[k]) / n[k]:.1f} (films: {len(got[k])}, views: {n[k]:,.0f})"
    return [f"One short ask to subscribe, tried on two films: new subscribers per 1,000 views with it {said('TRUE')}, without it {said('FALSE')}." + (" Too few views yet to tell." if min(n.values()) < ASK_TELLS else "")]

def register():
    from whatifs import notify as NT
    NT.register("posting_rest", on_answer=end_rest)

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
        if n >= LEFT_WELL_N and not (order or {}).get("after"):
            wells = tuple(dict.fromkeys(st["well"] for st in ours)); well = _turn([w for w in ST.WELLS if w not in wells] or list(ST.WELLS), [st["well"] for _s, st in told])
            say += f"\nAND THE STORY COMES from the well {well}, not from {', '.join(wells)}."
        else: wells, well = (), ""
        return dict(NONE, left=n, opens=opens, form=form, well=well, wells=wells, but=tuple(st["shape"] for st in ours if st.get("shape")), say=say)
    if r["kind"] == "passed" and n >= PASSED_N and not (order or {}).get("after"):      # a hit's follow-up keeps the hit's own feeling
        wells = tuple(dict.fromkeys(st["well"] for st in ours)); well = _turn([w for w in ST.WELLS if w not in wells] or list(ST.WELLS), [st["well"] for _s, st in told])
        return dict(NONE, well=well, wells=wells, say=f"THIS TIME take the story from the well {well}. The last {n} films ({', '.join(wells)}) passed their first test and none was carried further: write it as well as those were written, about something else that people secretly wish or dread.")
    if after_rest():
        opens = _turn(OPENS, [st.get("opens_as") for _s, st in told])
        return dict(NONE, opens=opens, say=f"THE LAST {REST_N} FILMS WERE SHOWN TO ALMOST NOBODY. So this time beat 1 and all five openings are of this ONE kind: {opens}, in five different ways.")
    return NONE

def missed(st, p):
    """What the draft left out of the plan, as faults for its one rewrite; they hold nothing."""
    return ([("shape", "name in the field shape the id of the ONE shape it follows, and tell it on that shape")] if p["left"] and not st["shape"] and ST._stock()[0] else []) \
        + ([("well", f"it comes from the well {st['well']} again: take it from the well {p['well']}")] if st["well"] in p["wells"] else [])

def mark(st, p):
    """The story with what the plan changed on it: the next stories turn on by it, and its row says it."""
    if not p["opens"]: return st
    return dict(st, opens_as=p["opens"], told_as=p["form"], followed=f"{st['followed']}; after {str(p['left']) + ' films that were left' if p['left'] else 'a rest'} it opens another way ({p['opens']})" + (f" and is {p['form']}" if p["form"] else ""))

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
        NT.send("cold_start", f"YouTube has shown {'this Short' if len(new) == 1 else f'these {len(new)} Shorts'} to almost nobody yet: " + ", ".join(f"\"{name.get(sid, 'a Short')}\" ({v} views)" for sid, v in new[:2]) + rest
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

def _other_title(st, now_there):
    """Another title of the story's own: its other_title, else one of its openings, else its own question; it names the topic, fits, and is not the one that stands there. "" = there is none."""
    from whatifs.packaging import natural_issues
    for x in [st.get("other_title")] + [o.get("say") for o in st.get("openings") or []] + [st.get("own_question")]:
        t = " ".join(str(x or "").split()).rstrip(".")
        if t and len(t) <= TITLE_MOST and ST.says(st.get("topic_words") or [], t) and len(ST.own(t) & ST.own(now_there)) < 0.6 * max(1, len(ST.own(t) | ST.own(now_there))) and not natural_issues(t): return t
    return ""

def _salvaged_titles(text):
    """{id: entry} of the new-titles cell: the JSON as it stands, or - cut in the middle of an entry, unreadable - every whole top-level entry that
    stands complete in the text, the oldest dropped first until the rest fits a cell. A cut entry is never half-kept and the newest are never dropped."""
    text = str(text or "")
    try:
        v = json.loads(text or "{}")
        if isinstance(v, dict): return v
    except ValueError: pass
    out, dec, i, depth, instr, esc, n = {}, json.JSONDecoder(), 0, 0, False, False, len(text)
    while i < n:
        c = text[i]
        if instr:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': instr = False
            i += 1; continue
        if c == '"':
            if depth != 1: instr = True; i += 1; continue
            try: k, j = dec.raw_decode(text, i)
            except ValueError: i += 1; continue
            if not isinstance(k, str): i = j; continue
            j2 = j
            while j2 < n and text[j2] in " \t\r\n": j2 += 1
            if j2 >= n or text[j2] != ":": i = j; continue
            try: v, j3 = dec.raw_decode(text, j2 + 1)
            except ValueError: i = j; continue
            out[k] = v; i = j3; continue
        if c in "{[": depth += 1
        elif c in "}]": depth -= 1
        i += 1
    while out and len(json.dumps(out, separators=(",", ":"))) > 49000: out.pop(next(iter(out)))
    if out: log(f"the new titles: their list was cut, {len(out)} whole entries kept (the oldest dropped first)")
    return out


def new_title(now=None):
    """The tick, ships OFF, never in a pause: ONE story Short that nobody was shown (feed: "never"), NEW_TITLE_H hours or more after it went public, gets one other title, once in its life, from the lines the story
    already has: no paid call. Its public count is asked again just before: a film with views is never touched. What stood there, what was sent and what stands now are written down, the first two BEFORE it is sent."""
    from whatifs import handback as HB
    if not S("STORY_NEW_TITLE_ON", bool) or HB.hands_off(): return ""      # QUIET1: its one chance is not used up either
    from whatifs import publish as PUB
    from whatifs.manage import paused
    from whatifs import ypp as YPP
    if paused() or YPP.in_review(now): return ""
    now = now or now_utc(); lone = never(); told = dict(_stories())
    done = _salvaged_titles(S("STORY_NEW_TITLES") or "{}")
    for r in safe_rows(LIFE.TAB):
        sid, vid, t = str(r.get("video_key")), str(r.get("yt_id")), parse_iso(r.get("published")); st = told.get(sid)
        if sid not in lone or sid in done or not st or not t or now - t < dt.timedelta(hours=NEW_TITLE_H): continue
        row = next((x for x in safe_rows("Specials") if str(x.get("id")) == sid), {}); was = str(row.get("title") or st.get("title") or ""); new = _other_title(st, was)
        if not new: continue
        n = PUB.yt_views(vid)
        if n is None or n >= S("STORY_NEVER_UNDER", float): continue
        for old in list(done)[:-60]: done[old] = 1      # an old one keeps only its name: a cell holds 49,000 characters, and a list cut there cannot be read again
        def keep(**k):
            done.setdefault(sid, {}).update(k)
            while len(json.dumps(done, separators=(",", ":"))) > 49000: done.pop(next(iter(done)))      # the oldest go first, whole entries only: the newest entry just written stands
            set_setting("STORY_NEW_TITLES", json.dumps(done, separators=(",", ":")))
        keep(at=iso(now), was=was, sent=new, stands=""); PUB.yt_set_title(vid, new); there = str(PUB.yt_read(vid).get("title") or ""); keep(stands=there)
        if there == new: store().update("Specials", "id", sid, {"title": new})
        log(f"Short {sid}: nobody was shown it ({n} views): " + (f"its title is now '{new}', it was '{was}'" if there == new else "YouTube did not take another title; it is not tried again"), "INFO" if there == new else "WARN", sid)
        return new if there == new else ""
    return ""
