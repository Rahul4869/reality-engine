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
    return dict(out, on=len(views) == COLD_N and all(v < line for v in views), views=views, ids=[str(m.get("video_key")) for m in mon])

def cold_hits(now=None):
    """The small channels' hits of the last COLD_HIT_DAYS days (smallwatch.recent), highest multiple first - what a cold-start topic answers."""
    from whatifs import smallwatch as SW
    return SW.recent(COLD_HIT_DAYS, now)

def cold_text(line, hits):
    """His words (three sentences, each whole on his phone): what the near-zero views mean, what changes by itself, the one hand check."""
    n = int(line)
    what = ("So the next Shorts change by themselves: topics from what wins on small what-if channels now, and a new title form and opening each time."
            if hits else "So the next Shorts change by themselves: a new title form and opening each time, and topics from small what-if channels' hits once they come.")
    return (f"Your last {COLD_N} Shorts each got under {n} views in their first 48 hours: YouTube has shown them to almost nobody yet. " + what +
            f" One check by hand: in YouTube Studio, open Content and see if any of them shows a restriction; this ends by itself when a Short passes {n} views.")

def cold_tell(now=None, st=None):
    """The daily learning run: while cold start is on and the channel makes Shorts, he is told ONCE (WhatsApp and the dashboard; an inform row, no
    tap) - at most once in COLD_TELL_DAYS days (COLD_TOLD_AT); when it ends, the row leaves both screens by itself. Returns the row id or ""."""
    from whatifs import notify as NT
    st = st or store(); now = now or now_utc(); c = cold_start(st)
    if not c["on"]:
        if c["line"] > 0: NT.close_key("cold_start|", "a Short passed the line", prefix=True)
        return ""
    from whatifs.manage import paused
    if paused(): return ""
    t = parse_iso(str(S("COLD_TOLD_AT") or ""))
    if t and now - t < dt.timedelta(days=COLD_TELL_DAYS): return ""
    aid = NT.send("cold_start", cold_text(c["line"], cold_hits(now)), tier="now", expires_h=24 * COLD_TELL_DAYS, dedupe_key="cold_start|" + now.strftime("%Y-%m-%d"))
    set_setting("COLD_TOLD_AT", iso(now)); log(f"cold start: the newest {COLD_N} Shorts read {c['views']} public views at 48 hours (line {c['line']:g}) - he was told", "WARN")
    return aid
