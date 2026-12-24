"""Where would you leave: one look at a finished story film after the judge's pass - the second a bored stranger swipes away, and why; a note, never a hold. See docs/CURRENT/SYSTEM.md."""
# JOB 62 part 1 (24 Dec 2026): from 31 December the pipeline runs for years with nobody watching; the films themselves say where they lose people. ONE look a film (models.ask_video, the cheap
# Flash road, the small copy of its master sent inline, no title, no script), asked by the public door right after the judge's pass (publicdoor._leave). Its answer is a note on the Short's
# record (Specials column stranger, moment "leave"), a line of the Sunday reading (digests.own_lines) and ONE line for the next story's writer (storyshort.ask_words): the last LAST_N answers.
# Its price is the line LINE of the film's own bill (storyrun.lines; paid once the film exists: governor.TRIAL_AFTER). It never holds, never raises, never looks twice at one film.
from __future__ import annotations
import datetime as dt, json, os, tempfile
from whatifs.core import FAKE, S, iso, log, now_utc, parse_iso, scrub, store
from whatifs import hitshape as HS

LINE = "leave_look"              # the cost line's key
MOMENT = "leave"                 # its place on the Short's record (column stranger)
LAST_N = 5                       # the answers the next story's writer reads
IN_TOK, OUT_TOK, THINK = 600, 400, 1500      # an ESTIMATE: the question in, the answer and the thinking out (the film's seconds are priced on top: STRANGER_VIDEO_TOK_S)
SYSTEM = ("You are a bored stranger scrolling short videos on a phone, thumb on the screen. You are given ONE video and nothing else: no title, no description, no script. "
          "Watch it with its sound, as it is. Answer ONLY from what you saw and heard. Return JSON only, exactly this form: "
          '{"leave_s": <the ONE second at which you would swipe away; null when you would watch it to the end>, "why": "<why there, one short sentence>", ' + HS.FORM + "}")      # JOB 62 part 2: the four answers a hit gets
ASK = "The video is attached: at which second do you swipe away, and why?"
FAKE_ANSWER = {"leave_s": None, "why": "Offline: nobody looked."}


def on(): return S("LEAVE_LOOK_ON", bool)

def inr(seconds=None):
    """The planned rupees of one look: the film's seconds at the stranger's tokens a second, the question in, the answer and the thinking out, at Flash's cells of the day."""
    from whatifs import models as M, storyrun as RUN
    i, o = M._flash_cells(); sec = float(seconds or RUN.MEAN["seconds"])
    return round(((sec * S("STRANGER_VIDEO_TOK_S", float) + IN_TOK) * i + (OUT_TOK + THINK) * o) / 1e6 * S("USD_INR", float), 2)

def _row(sid): return next((r for r in store().rows("Specials") if str(r.get("id") or "") == str(sid) and r.get("kind") == "short"), None)

def _rec(row):
    try: d = json.loads((row or {}).get("stranger") or "{}")
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}

def _master(row, path):
    from whatifs import release as REL
    return REL.master(row, path)[0]

def _small(p, wd):
    from whatifs import stranger as STRG
    return STRG.small_copy(p, os.path.join(wd, "leave.mp4"))

def _seconds(p):
    from whatifs import filmjudge as FJ          # read, never changed
    return float(FJ._duration(p))

def read(ans, secs=None):
    """The answer in code's words: {"status": "read", "answer": {"leave_s": seconds or None, "why"}} or {"status": "unread", ...}."""
    if not isinstance(ans, dict) or "leave_s" not in ans: return {"status": "unread", "why": "no answer could be read", "answer": None}
    v = ans.get("leave_s")
    if v is None: at = None
    else:
        try: at = round(max(0.0, float(v)), 1)
        except (TypeError, ValueError): return {"status": "unread", "why": "its second could not be read", "answer": None}
        if secs and at > float(secs) + 1: return {"status": "unread", "why": "its second lies past the film's end", "answer": None}
    out = {"leave_s": at, "why": " ".join(str(ans.get("why") or "").split())[:160]}
    if secs and (shape := HS.read(ans, secs)): out["shape"] = shape      # JOB 62 part 2: our film beside the week's hits
    return {"status": "read", "why": "", "answer": out}

def after_pass(sid, path=None, now=None):
    """ONE look at a story film the judge passed: the answer on its record, or None when it was not asked (no story, off, asked before, no money). Never raises, holds nothing."""
    try:
        row = _row(sid)
        from whatifs import storyshort as ST
        if not row or not ST.told(row) or not on() or MOMENT in _rec(row): return None
        from whatifs import governor as G, models as M
        if G.production_room_inr() < inr(): log(f"{sid}: where a stranger would leave was not asked - the month's production money does not hold its look", "WARN", sid); return None
        wd = tempfile.mkdtemp(prefix="leave_"); res = {"status": "unread", "why": "the film could not be looked at", "answer": None}
        try:
            p = _master(row, path); secs = _seconds(p)
            res = read(M.ask_video(SYSTEM, ASK, _small(p, wd), episode=sid, role="gem_flash", fake=FAKE_ANSWER if FAKE else None, max_tokens=OUT_TOK + THINK, think=THINK), secs)
        except Exception as e: res["why"] = f"the film could not be looked at: {scrub(e)[:100]}"
        d = _rec(_row(sid)); d[MOMENT] = dict(res, at=iso(now or now_utc()))
        store().update("Specials", "id", sid, {"stranger": json.dumps(d, separators=(",", ":"), ensure_ascii=True)})
        log(f"{sid}: where a stranger would leave - {res['status']}; a note, it holds nothing", "INFO", sid, public=f"{sid}: where a stranger would leave - {res['status']}")
        return res
    except Exception as e: log(f"{sid}: where a stranger would leave was not asked ({scrub(e)[:120]})", "WARN", sid); return None

def answers():
    """[(when, title, answer)] of every film asked, oldest first."""
    out = []
    for r in store().rows("Specials"):
        x = _rec(r).get(MOMENT)
        if isinstance(x, dict) and x.get("status") == "read" and isinstance(x.get("answer"), dict): out.append((str(x.get("at") or ""), " ".join(str(r.get("title") or r.get("id") or "").split())[:80], x["answer"]))
    return sorted(out, key=lambda t: t[0])

def _said(title, a): return f"'{title}' " + (f"at {a['leave_s']:g} s" if a.get("leave_s") is not None else "watched to the end") + f" ({a.get('why') or 'no reason given'})"

def writer_line():
    """ONE line for the next story's writer: where a stranger left our last LAST_N films. "" = none asked yet: the order is what it was."""
    got = answers()[-LAST_N:]
    return ("WHERE A BORED STRANGER WOULD SWIPE AWAY in our last films (a hint, never a rule): " + "; ".join(_said(t, a) for _w, t, a in got) + ".") if got else ""

def week_line(now=None):
    """The Sunday reading: one line of this week's answers, [] for none."""
    now = now or now_utc(); since = now - dt.timedelta(days=7)
    got = [(t, a) for w, t, a in answers() if (p := parse_iso(w)) and since <= p <= now]
    return [("Where a bored stranger would leave this week's films: " + "; ".join(_said(t, a) for t, a in got) + ".")] if got else []
