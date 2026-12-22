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

def cold_start(st=None):
    """{"on", "line", "views", "ids"}: on = each of the newest COLD_N Shorts the pipeline made (Specials, kind short) that have a 48-hour reading
    (Monitor48 v48) had fewer public views than COLD_VIEWS_48H. A Short at or past the line among them ends it by itself. Off with the cell at 0."""
    line = S("COLD_VIEWS_48H", float); out = {"on": False, "line": line, "views": [], "ids": []}
    if line <= 0: return out
    st = st or store()
    own = {str(r.get("id") or "") for r in st.rows("Specials") if r.get("kind") == "short"} - {""}
    mon = sorted((m for m in st.rows("Monitor48") if m.get("kind") == "short" and m.get("v48") not in (None, "") and str(m.get("video_key") or "") in own),
                 key=lambda m: (str(m.get("published") or ""), str(m.get("video_key") or "")))[-COLD_N:]
    try: views = [float(m["v48"]) for m in mon]
    except (TypeError, ValueError): return out
    return dict(out, on=len(views) == COLD_N and all(v < line for v in views), views=views, ids=[str(m.get("video_key")) for m in mon],
                yts=[(str(m.get("yt_id") or ""), str(m.get("published") or "")[:10]) for m in mon])

def cold_why(c):
    """13 Dec ruling (the cold start reads WHY first): YouTube Analytics' engaged share and average percentage viewed of the newest Shorts (`c`) -
    engaged under WINNER_ENGAGED_MIN = "opening" (they swipe away at once); engaged fine but most under their format's U8 bar (breakout.apv_min) =
    "pace" (they leave before the end); both fine, or not readable yet = "topic" (the topic or the reach)."""
    from whatifs import publish as PUB, breakout as BK, ladder as LAD
    got = []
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
    while cold start is on - a Short past the line ends the reading for every reader at once, not at the next daily run."""
    w = str(S("COLD_WHY") or "").strip().lower()
    return w if w in WHYS and cold_start()["on"] else ""

def _opening_words():
    """REST W6 (Duet R12): what the OPENING reading really changes in the formats in use (formats.short_shares) - a new kind of opening where the
    format has more than one (formats.short_hooks: C has one), a new title form where its title can change (A and C, both SHORT_TITLE_ARMS; B's
    series title never changes); "" when neither can."""
    from whatifs import formats as FMT
    used = list(FMT.short_shares()) or list(FMT.SHORTS)
    arms = {a.strip() for a in str(S("SHORT_TITLE_ARMS") or "").split("|")} & set(FMT.TITLE_FORMS)
    op = [f for f in used if len(FMT.short_hooks(f)) > 1]; ti = [f for f in used if f in FMT.TITLE_STATEMENT and len(arms) > 1]
    if len(op) == len(used) and len(ti) == len(used): return "a new kind of opening and title form each time"
    if len(op) == len(used): return "a new kind of opening each time" + (", and a new title form where the format allows" if ti else "")
    if len(ti) == len(used): return "a new title form each time" + (", and a new kind of opening where the format allows" if op else "")
    parts = [w for w, fs in (("a new kind of opening", op), ("a new title form", ti)) if fs]
    return " and ".join(parts) + " where the format allows" if parts else ""

def cold_hits(now=None):
    """The small channels' hits of the last COLD_HIT_DAYS days (smallwatch.recent), highest multiple first - what a cold-start topic answers."""
    from whatifs import smallwatch as SW
    return SW.recent(COLD_HIT_DAYS, now)

def cold_text(line, hits, why="topic", read=True):
    """His words (three sentences, each whole on his phone): what the near-zero views mean, WHICH of the three it found and what changes by itself,
    the one hand check."""
    n = int(line)
    ow = _opening_words()                                                                     # REST W6: true for each format in use
    what = {"opening": (f"Most viewers swipe away at once, so the next Shorts change by themselves: {ow}." if ow else
                        "Most viewers swipe away at once; the formats in use open one way and keep one title form, so nothing there changes by itself."),
            "pace": "Viewers stay at the start but leave before the end, so the next Shorts change by themselves: a new picture every 1.5 seconds and tighter words."}.get(why)
    if not what:
        lead = "Viewers who see them stay, so the topic or reach is what fails" if read else "How long viewers stay is not readable yet, so the topic is changed first"
        what = lead + (": the next Shorts take their topics from what wins on small what-if channels now." if hits else ": the next Shorts take topics from small what-if channels' hits as they come.")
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
    why, got = cold_why(c)
    if S("COLD_WHY") != why: set_setting("COLD_WHY", why); log(f"cold start reads {why}: {got or 'retention not readable yet'}", "WARN")
    from whatifs.manage import paused
    if paused(): return ""
    t = parse_iso(str(S("COLD_TOLD_AT") or ""))
    if t and now - t < dt.timedelta(days=COLD_TELL_DAYS): return ""
    aid = NT.send("cold_start", cold_text(c["line"], cold_hits(now), why, got is not None), tier="now", expires_h=24 * COLD_TELL_DAYS, dedupe_key="cold_start|" + now.strftime("%Y-%m-%d"))
    set_setting("COLD_TOLD_AT", iso(now)); log(f"cold start: the newest {COLD_N} Shorts read {c['views']} public views at 48 hours (line {c['line']:g}) - he was told", "WARN")
    return aid

# LEARN A (22 Dec 2026): cold start changes the opening, the pace or the topic after 3 Shorts; nothing looked at the FORM. A channel YouTube tests reaches 900 views
# at 48 hours about every second time, so none of 10 is no bad luck. Read again at every Short, on each form's own newest FORM_FAIL_N; the code decides, never he.
def form_rows(form, st=None):
    """The public Shorts of this form whose 48-hour step is read (lifetime.step), oldest first: [{"id", "tested", "stay"}] - tested = step 2 or 3, stay =
    brain.stay_share or None. A Short public before his last Resume never counts (RESUMED_AT)."""
    from whatifs import lifetime as LIFE, brain as BR
    st = st or store(); fresh = parse_iso(S("RESUMED_AT")); now = now_utc(); out = []
    own = {str(r.get("id") or "") for r in st.rows("Specials") if r.get("kind") == "short" and r.get("format") == form} - {""}
    ana = {str(r.get("yt_id") or ""): r for r in st.rows("Analytics")}
    for r in sorted(st.rows(LIFE.TAB), key=lambda r: str(r.get("published") or "")):
        t = parse_iso(r.get("published"))
        if str(r.get("video_key") or "") not in own or not t or fresh and t <= fresh: continue
        s = LIFE.step(LIFE._js(r.get("marks")), LIFE._js(r.get("days") or "[]"), int(LIFE._n(r.get("covered"))), (now - t).total_seconds() / 86400)["step"]
        if s: out.append({"id": str(r["video_key"]), "tested": s >= 2, "stay": BR.stay_share(ana.get(str(r.get("yt_id") or "")))})
    return out

def form_fail(form, st=None):
    """{"on", "n", "ids"}: on = none of the form's FORM_FAIL_N newest read Shorts was tested by YouTube (900 views at 48 hours: lifetime.STEP_TESTED). 0 = off."""
    n = S("FORM_FAIL_N", int); rs = form_rows(form, st)[-n:] if n > 0 else []
    return {"on": n > 0 and len(rs) == n and not any(r["tested"] for r in rs), "n": n, "ids": [r["id"] for r in rs]}

def second_form(form):
    """The form of FORM_ALT when it can really take a Short's place: another form that is switched on and whose film judge is proven - asked of the door
    (publicdoor.judge_ready) and of shorts2's own guard where the code has it; "" else, so a form nobody proved never stops the Shorts."""
    from whatifs import formats as FMT, publicdoor as DOOR, shorts2 as SH
    alt = str(S("FORM_ALT") or "").strip().upper(); guard = getattr(SH, "_judged_form", None)
    if alt == form or (FMT.SHORTS.get(alt) or {}).get("status") != "on" or not DOOR.judge_ready(alt)[0]: return ""
    return alt if guard is None or guard(alt) == alt else ""

def form_turn(form, st=None):
    """The form of the next Short of the cadence (shorts2.run; never a slate row's, a winner's follow-up's or a forced form's): `form`, until it fails (form_fail) and
    a second form is proven. Then every second Short is the second form's, until FORM_FAIL_N of each are read; from then on the form with more tested Shorts among its
    newest FORM_FAIL_N gets four of five, the other the fifth - a tie: the higher mean stay share, then `form`. A Short that was held had its turn too."""
    n = S("FORM_FAIL_N", int); alt = second_form(form) if n > 0 else ""
    if not alt: return form
    st = st or store(); fresh = parse_iso(S("RESUMED_AT"))
    past = [r.get("format") for r in reversed(st.rows("Specials")) if r.get("kind") == "short" and r.get("format") in (form, alt) and not str(r.get("slate") or "").strip()
            and not str(r.get("id") or "").startswith(("BRK", "PSH")) and not (fresh and (parse_iso(r.get("ts")) or fresh) <= fresh)]
    if alt not in past and not form_fail(form, st)["on"]: return form
    a, b = form_rows(form, st)[-n:], form_rows(alt, st)[-n:]
    if len(a) < n or len(b) < n: return alt if past[:1] != [alt] else form
    hits = [sum(r["tested"] for r in x) for x in (a, b)]; stays = [[r["stay"] for r in x if r["stay"] is not None] for x in (a, b)]
    better = hits[1] > hits[0] or hits[1] == hits[0] and all(stays) and sum(stays[1]) / len(stays[1]) > sum(stays[0]) / len(stays[0])
    best, other = (alt, form) if better else (form, alt)
    return other if len(past) >= 4 and other not in past[:4] else best

def form_text(n, form, alt=""):
    """His ONE line per FORM_FAIL_N Shorts: what the number says and what the code does about it."""
    from whatifs import lifetime as LIFE
    return (f"Your last {n} Shorts were not tested by YouTube: each had under {LIFE.STEP_TESTED} views after 48 hours, so form {form} is under its mark. " +
            (f"From now every second Short is made in form {alt}, and after {n} of each the better form gets four of every five. " if alt else
             f"No second form is proven yet, so nothing is switched and no Short is held: form {form} goes on. ") + "Nothing to do.")

def form_tell(now=None, st=None):
    """The daily learning run: ONE inform line to him per FORM_FAIL_N Shorts of the running form (the one with the largest share) that were not tested, keyed by the
    newest of them; FORM_TOLD keeps that Short's id, so the next line needs as many read Shorts after it. Paused: it waits. Returns the row id or ""."""
    from whatifs import notify as NT, formats as FMT
    from whatifs.manage import paused
    sh = FMT.short_shares(); st = st or store()
    if not sh or paused(): return ""
    form = max(sh, key=sh.get); f = form_fail(form, st)
    if not f["on"]: return ""
    ids = [r["id"] for r in form_rows(form, st)]; told = str(S("FORM_TOLD") or "")
    if told in ids and len(ids) - 1 - ids.index(told) < f["n"]: return ""
    aid = NT.send("cold_start", form_text(f["n"], form, second_form(form)), tier="now", expires_h=24 * COLD_TELL_DAYS, dedupe_key="form_fail|" + ids[-1])
    set_setting("FORM_TOLD", ids[-1]); log(f"the form of the Shorts: none of form {form}'s newest {f['n']} was tested by YouTube - he was told", "WARN")
    return aid
