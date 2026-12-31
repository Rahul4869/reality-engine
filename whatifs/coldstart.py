"""Cold start: the newest Shorts all under the line at 48 hours - topics, title form and opening change by themselves; he is told once a week. See docs/CURRENT/SYSTEM.md."""
# UPDATE 1 U5 (13 Dec 2026). Kept out of org/risk.py: that file's every NT.send is run by tests/test_v12_c18_f9.py's census.
from __future__ import annotations
import datetime as dt
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

# The owner's words: if views stay at "the normal 10-12 views ... then nothing is gonna happen". pace_slip above watches a FALL from Shorts that held 50;
# nothing watched Shorts that never started. Level-triggered, read where it is used (shorts2.pick_topic, hook_for, title_form; the daily learning run tells him).
COLD_N = 3                  # the newest Shorts read at their 48-hour mark that decide it
COLD_TELL_DAYS = 7          # he is told at most once in this many days
COLD_HIT_DAYS = 14          # the small channels' hits a cold-start topic may answer
WHYS = ("opening", "pace", "topic")      # 13 Dec ruling: what fails, read before anything changes (COLD_WHY)
PACE_VIEW_S = 1.5           # PACE: a new view at most this often (U17's SHORT_VIEW_S when lower)
PACE_WPS_ADD = 0.2          # PACE: this many words a second more (U12's SHORT_WPS), never past PACE_WPS_MAX
PACE_WPS_MAX = 3.1         # JOB 56: top Shorts speak 2.7 to 3.15 words a second (was 3.2)
# List 2, row 3 (23 Dec 2026, ruling 5): THE ORDER BY COUNT - every channel has hits and flops in one look, so the look changes last. Lines of this row: those four, `state`,
# `count_text`, `_read_why`, "run" in cold_start, the first line of mode() and the first block of cold_tell(). COLD_OPENING_AT 0 = the order of before (cold_why's reading).
UNSHOWN_N, UNSHOWN_VIEWS = 5, 100      # the newest five all under this: YouTube has not shown them yet, so nothing they say is about the films
ONCE = ("unshown", "look")             # told once while they last, never every week

def cold_start(st=None):
    """{"on", "line", "views", "ids"}: on = each of the newest COLD_N Shorts the pipeline made (Specials, kind short) that have a 48-hour reading
    (Monitor48 v48) had fewer public views than COLD_VIEWS_48H. A Short at or past the line among them ends it by itself. Off with the cell at 0."""
    line = S("COLD_VIEWS_48H", float); out = {"on": False, "line": line, "views": [], "ids": []}
    if line <= 0: return out
    from whatifs import storyshort as ST
    st = st or store()
    own = {str(r.get("id") or "") for r in st.rows("Specials") if r.get("kind") == "short" and not ST.told(r)} - {""}      # a story has its own cold start (storycold.py)
    mon = sorted((m for m in st.rows("Monitor48") if m.get("kind") == "short" and m.get("v48") not in (None, "") and str(m.get("video_key") or "") in own),
                 key=lambda m: (str(m.get("published") or ""), str(m.get("video_key") or "")))
    from whatifs import lifetime as LIFE
    seen = [m for m in mon if LIFE.judged(m["v48"], m.get("published")) != "old"]; mon = seen[-COLD_N:]      # TINY NUMBERS: the films of before his first Resume start nothing
    try: views = [float(m["v48"]) for m in mon]; run = [float(m["v48"]) for m in seen]
    except (TypeError, ValueError): return out
    over = [i for i, v in enumerate(run) if v >= line]; run = run[over[-1] + 1:] if over else run      # the Shorts in a row under the line, newest last
    return dict(out, run=len(run), unshown=len(run) >= UNSHOWN_N and all(v < UNSHOWN_VIEWS for v in run[-UNSHOWN_N:]), on=len(views) == COLD_N and all(v < line for v in views), views=views, ids=[str(m.get("video_key")) for m in mon],
                yts=[(str(m.get("yt_id") or ""), str(m.get("published") or "")[:10]) for m in mon])

def cold_why(c):
    """13 Dec ruling (the cold start reads WHY first): YouTube Analytics' engaged share and average percentage viewed of the newest Shorts (`c`) -
    engaged under WINNER_ENGAGED_MIN = "opening" (they swipe away at once); engaged fine but most under their format's U8 bar (breakout.apv_min) =
    "pace" (they leave before the end); both fine, or not readable yet = "topic" (the topic or the reach). TINY NUMBERS: under RETENTION_MIN_VIEWS views
    in all of them together no reason is claimed (lifetime.share_ok)."""
    from whatifs import publish as PUB, breakout as BK, ladder as LAD, lifetime as LIFE
    got = []
    if not LIFE.share_ok(sum(c.get("views") or [])): return "topic", None
    for key, (yt, pub) in zip(c.get("ids") or [], c.get("yts") or []):
        eng, apv = PUB.yt_retention(yt, pub) if yt else (None, None)
        if eng is not None and apv is not None: got.append((eng, apv, BK.apv_min((LAD.row(key) or {}).get("format"))))
    if not got: return "topic", None
    emin = S("WINNER_ENGAGED_MIN", float)
    if emin > 0 and sum(g[0] for g in got) / len(got) < emin: return "opening", got
    if sum(1 for g in got if g[2] > 0 and g[1] < g[2]) * 2 > len(got): return "pace", got
    return "topic", got

def mode():
    """What cold start changes now: "" (off), "opening", "pace" or "topic" - the daily learning run's reading (COLD_WHY). REST W6 (Duet R12): only
    while cold start is on - a Short past the line ends the reading for every reader at once, not at the next daily run. H1 (22 Dec 2026): a reading that
    no form in use can change by (`works`) changes the TOPIC, the one thing left that can."""
    if not _read_why(): return {"unshown": "", "look": "opening"}.get(state(), state())
    w = str(S("COLD_WHY") or "").strip().lower()
    return (w if works(w) else "topic") if w in WHYS and cold_start()["on"] else ""

def _read_why():
    """True = the order of before this row: cold_why's reading of how long viewers stay decides."""
    return S("COLD_OPENING_AT", int) <= 0

def state(c=None):
    """Where the run of Shorts under the line stands: "" (off), "unshown" (the newest five hardly shown: nothing changes), "topic" (from 3), "opening" (from COLD_OPENING_AT; "topic" when no
    form in use can open another way: `works`), "look" (from COLD_LOOK_AT: the look stays, for no second look has a proof; the opening goes on changing)."""
    c = c or cold_start()
    if not c["on"]: return ""
    if c["unshown"]: return "unshown"
    if not works("opening") or c["run"] < S("COLD_OPENING_AT", int): return "topic"
    return "look" if 0 < S("COLD_LOOK_AT", int) <= c["run"] else "opening"

def bad_run():
    """List 2, row 9 (ruling 5): has the run of Shorts under the line reached COLD_OPENING_AT (and YouTube did show them)? Then the bet on trial is told to every Short (shorts2._trial_arm)."""
    c = cold_start(); return bool(c["on"]) and not c["unshown"] and 0 < S("COLD_OPENING_AT", int) <= c["run"]

def count_text(st, run, line, hits):
    """His three sentences for `state`: what the views are, what changes by itself, how it ends or the one hand check."""
    head = f"Your last {run} Shorts each got under {UNSHOWN_VIEWS if st == 'unshown' else int(line)} views in their first 48 hours"
    if st == "unshown": return head + ": YouTube has hardly shown them, so nothing is changed. One check by hand: in YouTube Studio, open Content and see if any of them shows a restriction. This ends by itself when YouTube shows them."
    what = {"topic": "The next Shorts take their topics from " + ("what wins on small what-if channels now." if hits else "small what-if channels' hits as they come."),
            "opening": f"New topics did not help, so the next Shorts change how they begin: {_opening_words()}.",
            "look": "The openings go on changing; the look of the pictures stays, because no other look has been proven better."}[st]
    return head + ". " + what + f" This ends by itself when a Short passes {int(line)} views."

def works(why):
    """H1 (22 Dec 2026, paper 6): can this reading change anything in a form that is made now (formats.short_shares)? "opening": a form whose openings do not turn by themselves
    already (no "vary") and that has another kind or another title form. "pace": a form without a pace of its own (shortab.paced: the cold start is no part of one)."""
    from whatifs import formats as FMT
    if why == "opening": return bool(_opening_words())
    return why != "pace" or any(not (FMT.SHORTS.get(f) or {}).get("pace") for f in FMT.short_shares() or FMT.SHORTS)

def _opening_words():
    """REST W6 (Duet R12): what the OPENING reading really changes in the formats in use (formats.short_shares) - a new kind of opening where the
    format has more than one (formats.short_hooks: C has one), a new title form where its title can change (A and C, both SHORT_TITLE_ARMS; B's
    series title never changes); "" when neither can. H1: a form that opens another way every time anyway ("vary") changes nothing by it."""
    from whatifs import formats as FMT
    used = list(FMT.short_shares()) or list(FMT.SHORTS)
    arms = {a.strip() for a in str(S("SHORT_TITLE_ARMS") or "").split("|")} & set(FMT.TITLE_FORMS)
    op = [f for f in used if len(FMT.short_hooks(f)) > 1 and not (FMT.SHORTS.get(f) or {}).get("vary")]; ti = [f for f in used if f in FMT.TITLE_STATEMENT and len(arms) > 1]
    if len(op) == len(used) and len(ti) == len(used): return "a new kind of opening and title form each time"
    if len(op) == len(used): return "a new kind of opening each time" + (", and a new title form where the format allows" if ti else "")
    if len(ti) == len(used): return "a new title form each time" + (", and a new kind of opening where the format allows" if op else "")
    parts = [w for w, fs in (("a new kind of opening", op), ("a new title form", ti)) if fs]
    return " and ".join(parts) + " where the format allows" if parts else ""

def cold_hits(now=None):
    """The small channels' hits of the last COLD_HIT_DAYS days (smallwatch.recent), most viewed first - what a cold-start topic answers."""
    from whatifs import smallwatch as SW
    return SW.recent(COLD_HIT_DAYS, now)

def cold_text(line, hits, why="topic", read=True):
    """His words (three sentences, each whole on his phone): what the near-zero views mean, WHICH of the three it found and what changes by itself,
    the one hand check."""
    n = int(line)
    ow = _opening_words()                                                                     # REST W6: true for each format in use
    if why in WHYS[:2] and not works(why):                                                    # H1: nothing of this reading can change in the form in use, so the topic does - and that is what he reads
        return cold_text_of(n, ("Most viewers swipe away at once, and each Short already opens as differently as it can" if why == "opening" else
                                "Most viewers leave before the end, and the pace is already that of the top Shorts") + ": the next topics come from "
                            + ("what wins on small what-if channels now." if hits else "small what-if channels' hits as they come."))
    what = {"opening": f"Most viewers swipe away at once, so the next Shorts change by themselves: {ow}.",
            "pace": "Viewers stay at the start but leave before the end, so the next Shorts change by themselves: a new picture every 1.5 seconds and tighter words."}.get(why)
    if not what:
        lead = "Viewers who see them stay, so the topic or reach is what fails" if read else "How long viewers stay is not readable yet, so the topic is changed first"
        what = lead + (": the next Shorts take their topics from what wins on small what-if channels now." if hits else ": the next Shorts take topics from small what-if channels' hits as they come.")
    return cold_text_of(n, what)

def cold_text_of(n, what):
    return (f"Your last {COLD_N} Shorts each got under {n} views in their first 48 hours: YouTube has shown them to almost nobody yet. " + what +
            f" One check by hand: in YouTube Studio, open Content and see if any of them shows a restriction; this ends by itself when a Short passes {n} views.")

def cold_tell(now=None, st=None):
    """The daily learning run: while cold start is on and the channel makes Shorts, he is told ONCE (WhatsApp and the dashboard; an inform row, no
    tap) - at most once in COLD_TELL_DAYS days (COLD_TOLD_AT); when it ends, the row leaves both screens by itself. Returns the row id or ""."""
    from whatifs import notify as NT
    st = st or store(); now = now or now_utc(); c = cold_start(st)
    if not c["on"]:
        if c["line"] > 0: NT.close_key("cold_start|", "a Short passed the line", prefix=True)
        if S("COLD_WHY"): set_setting("COLD_WHY", "")
        return ""
    if not _read_why():
        why, was = state(c), S("COLD_WHY")
        from whatifs.manage import paused
        t = parse_iso(str(S("COLD_TOLD_AT") or ""))
        if paused() or (was == why if why in ONCE else t and now - t < dt.timedelta(days=COLD_TELL_DAYS)): return ""
        aid = NT.send("cold_start", count_text(why, UNSHOWN_N if why == "unshown" else c["run"], c["line"], cold_hits(now)), tier="now", expires_h=24 * COLD_TELL_DAYS, dedupe_key="cold_start|" + now.strftime("%Y-%m-%d"))
        set_setting("COLD_WHY", why); set_setting("COLD_TOLD_AT", iso(now)); log(f"cold start: {c['run']} Shorts in a row under {c['line']:g} views at 48 hours - {why}, he was told", "WARN")
        return aid
    why, got = cold_why(c)
    if S("COLD_WHY") != why: set_setting("COLD_WHY", why); log(f"cold start reads {why}: {got or 'retention not readable yet'}", "WARN")
    from whatifs.manage import paused
    if paused(): return ""
    t = parse_iso(str(S("COLD_TOLD_AT") or ""))
    if t and now - t < dt.timedelta(days=COLD_TELL_DAYS): return ""
    aid = NT.send("cold_start", cold_text(c["line"], cold_hits(now), why, got is not None), tier="now", expires_h=24 * COLD_TELL_DAYS, dedupe_key="cold_start|" + now.strftime("%Y-%m-%d"))
    set_setting("COLD_TOLD_AT", iso(now)); log(f"cold start: the newest {COLD_N} Shorts read {c['views']} public views at 48 hours (line {c['line']:g}) - he was told", "WARN")
    return aid
