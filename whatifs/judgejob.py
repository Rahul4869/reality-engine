"""PR 0: where the film judge is asked - in the job that made the Short, else in one job with ffmpeg that the tick starts. See docs/CURRENT/SYSTEM.md."""
# The judge measures the finished file with ffmpeg before its first look, and the tick's machine has none: the job that made a Short judges it before it
# ends (cli: special --kind short), and for a film that still waits the tick starts one job of the same workflow that only judges (--kind judge).
# A machine without ffmpeg counts no try and no day.
import datetime as dt, shutil
from whatifs.core import log, now_utc, parse_iso, iso, scrub, set_setting, store, S

KIND = "judge"           # special.yml's kind: judge what waits, make nothing
LEFT_MIN = 15            # minutes the making job must still have: a Short's looks took 3 to 4 (13 looks at 12 to 15 s, from the proving run of 19 Dec), and one that hangs is stopped at 10
STARTS = 8               # the jobs one film gets, 1, 2, 4, 8, 16, 24, 24 hours apart; after them its days count again and the door's own end takes it
TRY_GAP_H = 6            # after a paid try that ended void: one outage of the looks' service never spends all three (as shorts2.RELOOK_GAP_H)
JUST_SENT_MIN = 50       # a job of that workflow started this recently may not stand in GitHub's list yet
PICS = "picture_job"     # the same for a public film whose picture post waits for its slides (carousel.owed)
ASKED = "judge_job"      # the door's ledger (stage public_door): one row a film, {"n": jobs started for it, "at": the last}


def can_look(): return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _asked(fid, what=None):
    from whatifs import publicdoor as DOOR
    rs = DOOR._rows(fid, what or ASKED); ev = DOOR._ev(rs[-1]) if rs else {}
    return int(ev.get("n") or 0), parse_iso(ev.get("at") or "")


def not_looked(fid):
    """The looks' service was away: the job that found it so does not use up the film's last start, so it is asked about once a day until the service is back."""
    from whatifs import publicdoor as DOOR
    n, at = _asked(fid)
    if n >= STARTS: DOOR._keep(fid, ASKED, {"n": STARTS - 1, "at": iso(at) if at else ""})


def open_films():
    """The waiting Shorts a look can still settle: the judge of their form is ready, their stills answer is read, a paid try and a start are left."""
    from whatifs import publicdoor as DOOR, filmjudge as FJ
    form = {str(r.get("id") or ""): str(r.get("format") or "") for r in store().rows("Specials")}
    from whatifs import setjudge as SJ
    return [fid for fid, kind, _p in DOOR.waiting() if (SJ.ready()[0] if kind == SJ.KIND else kind == "short" and DOOR.judge_ready(form.get(fid, ""))[0] and DOOR.stills_answer(fid)[0] != "void")
            and FJ.tries_of(fid) < FJ.LIVE_TRIES and _asked(fid)[0] < STARTS]


def here(trial=""):
    """The job that made a Short, and the judge's own job: every waiting film judged now. Nothing is asked where it could not be finished. trial = the id of
    the trial Short this job made in his pause (cli --rehearse): that ONE film is judged although he is paused, the others wait as before. Never raises."""
    from whatifs import manage as MG, publicdoor as DOOR, shorts2 as SH2
    try:
        left = SH2.time_left_min()
        if can_look() and (left is None or left >= LEFT_MIN): return DOOR.sweep(paused=MG.paused() and not trial, only=trial)
        log("film judge: " + (f"{left:.0f} minutes are left of this job" if can_look() else "no ffmpeg on this machine") + ": the film waits for the next job", "WARN")
    except Exception as x: log(f"film judge: not asked in this job: {scrub(x)[:160]}", "WARN")
    return {"judged": [], "lost": []}


def tick(now=None):
    """The tick's sweep of the door. With no ffmpeg on its machine and a film that waits for its looks the sweep only stamps (as in a pause): no judge is
    asked, no day counts. With none such it runs as before, so a film nobody can judge any more still has its end."""
    from whatifs import manage as MG, publicdoor as DOOR
    return DOOR.sweep(now, paused=MG.paused() or (not can_look() and bool(open_films())))


def start(now=None):
    """The tick, after its other starts: one job with ffmpeg for the films that wait. Never while paused, never beside a live or just started run of that
    workflow (a Short in the making is judged by its own job), each film at its own growing gap. A refused start is not counted. True when started."""
    from whatifs import builds as BLD, filmjudge as FJ, manage as MG, publicdoor as DOOR
    now = now or now_utc()
    if can_look() or MG.paused(): return False
    films, due = open_films(), []
    for fid in films:
        n, last = _asked(fid); gap = max(min(24, 2 ** max(0, n - 1)), TRY_GAP_H if DOOR._rows(fid, FJ.TRIED) else 0)
        if not last or now - last >= dt.timedelta(hours=gap): due.append(fid)
    from whatifs import smallproof as SMP, judgenext as JN
    proof = SMP.due(now)                                                  # row 25: a judge's model was retired - the same job proves the new one first
    nxt = JN.due(now)                                                     # JOB 66 part 2: the next model of a judge is owed its look (a month; a week near a known end)
    from whatifs import carousel as CAR
    pic = str((CAR.owed(now) or {}).get("id") or ""); n, last = _asked(pic, PICS) if pic else (0, None)
    if pic and (n >= STARTS or last and now - last < dt.timedelta(hours=min(24, 2 ** max(0, n - 1)))): pic = ""      # the slides of a picture post: cut in that job too
    if not due and not proof and not nxt and not pic: return False
    for cell in ("SHORTS_LAST_DISPATCH", "CASEFILES_LAST_DISPATCH", "COMPILATION_LAST_DISPATCH", "SET_LAST_DISPATCH"):
        t = parse_iso(S(cell))
        if t and now - t < dt.timedelta(minutes=JUST_SENT_MIN): return False
    runs = (MG._gh("/actions/workflows/special.yml/runs?per_page=20") or {}).get("workflow_runs") or []
    if any(r.get("status") != "completed" for r in runs): return False
    if not BLD.dispatch("special.yml", {"kind": KIND}): return False
    if proof: set_setting("SMALL_PROOF_AT", proof)
    if nxt: JN.started(now)
    if pic: DOOR._keep(pic, PICS, {"n": n + 1, "at": iso(now)})
    for fid in films: DOOR._keep(fid, ASKED, {"n": _asked(fid)[0] + 1, "at": iso(now)})
    return True
