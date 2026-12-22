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

TIRED_N = 20                # YEARS part 5: the newest Shorts of the running story order, set against as many before them

def form_tired(tested):
    """{"on", "now", "before", "n", "p"} of one order's Shorts, oldest first (True = YouTube tested it: 900 public views at 48 hours, lifetime.step). on = of the newest TIRED_N
    so many fewer were tested than of the TIRED_N before that chance alone gives it at most FORM_TIRED_P of the time (the exact one-sided count test: the tested ones dealt
    out at random over both halves). 10 of 20 -> 4 of 20 is a fall, 10 of 20 -> 7 of 20 is not. Under two full halves nothing is said; a FORM_TIRED_P of 0 is off."""
    from math import comb
    n = TIRED_N; rs = list(tested)[-2 * n:]; now, before = sum(rs[-n:]), sum(rs[:-n]); k = now + before
    p = sum(comb(n, i) * comb(n, k - i) for i in range(max(0, k - n), now + 1)) / comb(2 * n, k) if len(rs) == 2 * n else 1.0
    return {"on": now < before and p <= S("FORM_TIRED_P", float), "now": now, "before": before, "n": n, "p": round(p, 4)}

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
