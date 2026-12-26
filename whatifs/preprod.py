"""Pre-production: the writers' room for a future slot runs early through the Message Batches API and saves an approved draft. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import time
from whatifs.core import S, log, store, now_utc, parse_iso, JOB, flush_log

def _slot_taken(slot):
    for e in store().rows("Episodes"):
        t = parse_iso(e.get("slot_et"))
        if t and abs((t - slot).total_seconds()) < 3600: return True
    return False

def due(now=None):
    """The slot pre-production should write for now, or None. One waiting draft at a time; never inside the production window."""
    if not S("PREPROD_ON", bool): return None
    from whatifs.org import salvo as SAL                     # v12 V4b (step 3a): pre-production stands aside while the launch flagship is due (its pair is written inside production, at full price)
    if SAL.flagship_due(): return None
    if any(r.get("status") == "APPROVED" for r in store().rows("Script_Previews")): return None
    from whatifs.manage import next_slots
    now = now or now_utc(); lead, lo = S("PREPROD_LEAD_HOURS", float), S("PREPROD_MIN_LEAD_HOURS", float)
    for slot in next_slots(3, now):
        h = (slot - now).total_seconds() / 3600
        if lo <= h <= lead and not _slot_taken(slot): return slot
    return None

PREPROD_MAX_H = 5.0      # JOB 19 (12, job 6): preprod.yml's job stops at 330 minutes - the guard (15 minutes before these hours), the close and the save fit inside 5 h; a larger Sheet value is held to it

def _write(long_due, CA):
    """One round of writing ahead: the long films' papers while one is due, else the stories. The long papers go under their own job name, so half price holds once no free credit pays (costguard.BATCH_JOBS)."""
    from whatifs import costguard as CG, storyshort as ST
    if not long_due(): return ST.write_ahead()
    was = JOB["name"]; JOB["name"] = CG.AHEAD_JOB
    try: return CA.fill(now_utc())
    finally: JOB["name"] = was

def run(force=False, check_only=False):
    """python -m whatifs.cli preprod [--check] [--force]: the next long video's draft, else papers written ahead on the free credit - long films first (comicahead.fill), then stories (storyshort.write_ahead). --check prints yes/no and spends nothing."""
    from whatifs import governor as G, manage as MG, storyshort as ST, unwatched as UNW
    if JOB["name"] == "learn": log("pre-production: left to its own hourly job, which has the hours for it"); return {"ok": True, "due": False}      # 25 Dec 2026 (the 70-day life): the credit's sweep (finance.sweep) wrote stories for up to three hours in the nightly job's 60 minutes; it was cut, and a paid call stood in no book
    CA = G.road("comicahead")      # ruling 23 (26 Dec): the free credit fills the shelf of long papers first
    long_due = lambda: CA is not None and getattr(CA, "due", lambda now=None: True)(now_utc())
    ahead = lambda: long_due() or (G.opus_allowed() or bool(UNW.standin())) and ST.ahead_due()      # row 17a (24 Dec 2026): no money for the story's writer = nothing is due (it asks no smaller model, and the job ended red every hour)
    if MG.paused():                                          # GAP A row 1 (24 Dec 2026): in his pause the free credit's stories alone, forced or not; never a long video's draft
        from whatifs.org import finance as FIN
        go = FIN.ahead_in_pause() and ahead(); return ("yes" if go else "no") if check_only else {"ok": True, "due": False, **({"ahead": _write(long_due, CA)} if go else {})}
    got = _draft(force, check_only)
    if check_only: return "yes" if got == "yes" or ahead() or UNW.pictures_due() else "no"
    if got.get("due") is False and not ahead() and UNW.pictures_due(): return dict(got, pictures=UNW.pictures_ahead())      # A16: the hour's third choice, and only in a month's last days
    return dict(got, ahead=_write(long_due, CA)) if got.get("due") is False and ahead() else got      # one of the two an hour: the long video's draft may use the whole job

def _draft(force, check_only):
    """The next long video's script, when it is due."""
    slot = due()
    if slot or force:                                        # C2 (desk, 22 Dec): the writers' room is a long video's first cost - T12's question before any paid start
        from whatifs import publicdoor as DOOR
        if not DOOR.may_start("long")[0]: slot, force = None, False
    if check_only: return "yes" if (slot or force) else "no"
    if not slot and not force:
        log("pre-production: nothing due"); return {"ok": True, "due": False}
    from whatifs import models as M, preview as PV
    M.PREPROD["on"] = True
    M.PREPROD["deadline"] = time.time() + min(PREPROD_MAX_H, max(0.5, S("PREPROD_JOB_MAX_HOURS", float))) * 3600 - 900      # JOB 19 (12, job 6): never past the job's own limit
    try:
        return PV.run(mode="preprod")
    except Exception as e:
        log(f"pre-production failed ({str(e)[:200]}); production will write this episode itself", "WARN"); flush_log()
        return {"ok": False, "why": str(e)[:300]}
    finally:
        M.PREPROD["on"] = False; M.PREPROD["deadline"] = 0.0
