"""Scheduler and upkeep: tick, release, packaging rescue, hold/resume, trend scout, learning loop, guardian, setup, self-test and the one-time setting moves. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, json, random, re, datetime as dt, statistics
import requests
from zoneinfo import ZoneInfo
import hashlib
import html as _html          # AF-L7c (RULING_AUDIT_2 H3, M9): the model's words in a card or mail are escaped (a bare `html` is a local name in one function below)
from whatifs.core import S, fit_json, store, log, iso, parse_iso, now_utc, set_setting, status, flush_log, JOB, FAKE, env, DEFAULTS, TABS, pause_state, pause_until, month_spend, gheaders, WORK, scrub, TICK_READ_KEEP_S, FAULTS
from whatifs import prompts as P
from whatifs.models import ask, discover_models
from whatifs import publish as PUB
from whatifs import machine_time as MT          # PR10 R5 (M3): outside every try - an import that fails is a fault, never an open gate
from whatifs import notify as NT          # v12 B-OWNER: every mail to him goes through notify.mail (one road: e-mail is the copy, both screens carry it)
from whatifs import governor as G
from whatifs import growth as GR
from whatifs import playbook as PB
from whatifs.checkpoint import attempts as _attempts
from whatifs import checkpoint as _CK

ET = ZoneInfo("America/New_York")
DAYS = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}

_IN_PAUSED = False
def paused():
    global _IN_PAUSED
    held, bad = pause_state(S, now_utc)
    if bad and not _IN_PAUSED:
        _IN_PAUSED = True
        try: NT.send("paused_bad", f"Settings cell {bad[0]} cannot be read ({bad[1][:40]}), so the pipeline stays paused. Please type {'TRUE or FALSE' if bad[0] == 'PAUSED' else 'a date like 2027-01-31, or leave it empty'}.", tier="now", default="the pipeline stays paused", dedupe_key=f"paused_bad|{bad[0]}|{bad[1][:40]}")
        finally: _IN_PAUSED = False
    return held

def _jitter(day):
    """PK2 (F7): the one jitter line, shared by next_slots and _hour_rows - the same value as before."""
    j = S("PUBLISH_JITTER_MIN", int); return random.Random(str(day)).randint(-j, j)

def _learned_hour():
    """PK2: the int in PUBLISH_HOUR_LEARNED when it parses and lies inside GR.HOUR_WINDOW_ET, else None (his PUBLISH_HOUR_ET is then used)."""
    try: h = int(str(S("PUBLISH_HOUR_LEARNED") or "").strip())
    except Exception: return None
    return h if GR.HOUR_WINDOW_ET[0] <= h <= GR.HOUR_WINDOW_ET[1] else None

def _hour_rows(mm):
    """PK2: Monitor48 rows of kind "long" with a number in v24 and a parsable `published`: the hour each was PLANNED at (the jitter taken out, F7), when it
    went out and its first-24-hour count - what growth.best_hour and growth.trial_hour read."""
    out = []
    for r in store().rows("Monitor48"):
        if str(r.get("kind") or "").strip().lower() != "long": continue
        v, pub = GR._num(r.get("v24")), parse_iso(r.get("published"))
        if v is None or pub is None: continue
        et = pub.astimezone(ET); planned = et - dt.timedelta(minutes=_jitter(et.date()) + mm) + dt.timedelta(minutes=30)
        out.append({"hour": planned.hour, "at": pub, "v24": v})
    return out

def _seen_rows(mm):
    """_hour_rows once the films are shown: while the middle one has under STORY_UNSHOWN_UNDER views the hours differ by chance alone, so none is tried and none learned."""
    rows = _hour_rows(mm)
    return rows if rows and GR._median([r["v24"] for r in rows]) >= S("STORY_UNSHOWN_UNDER", float) else []

def _learn_hour(now=None):
    """PK2 (weekly, the Sunday block of learn): the long-video hour moves one hour at most, at most once in 7 days, only on the channel's own first-24-hour
    counts (growth.best_hour). Writes PUBLISH_HOUR_LEARNED and PUBLISH_HOUR_MOVED_AT - never his PUBLISH_HOUR_ET. Returns the hour in use."""
    now = now or now_utc()
    try: hh, mm = [int(x) for x in (S("PUBLISH_HOUR_ET").strip() + ":0").split(":")[:2]]
    except Exception: hh, mm = 10, 0
    lh = _learned_hour(); cur = hh if lh is None else lh; moved = parse_iso(S("PUBLISH_HOUR_MOVED_AT"))
    if moved is None or (now - moved).total_seconds() >= 7 * 86400:
        new = GR.best_hour(_seen_rows(mm), cur)
        if new != cur:
            set_setting("PUBLISH_HOUR_LEARNED", str(new)); set_setting("PUBLISH_HOUR_MOVED_AT", iso(now))
            log(f"publish hour learned: {cur}:00 -> {new}:00 US Eastern (the channel's own first-24-hour counts)"); return new
    return cur

def next_slots(n=3, after=None, days=None):
    after = after or now_utc()
    try: hh, mm = [int(x) for x in (S("PUBLISH_HOUR_ET").strip() + ":0").split(":")[:2]]   # '10:00' or '10:00:00' (Sheets time)
    except Exception: hh, mm = 10, 0
    lh = _learned_hour(); hh = hh if lh is None else lh      # PK2: the hour the channel's own data chose (empty/bad cell = his PUBLISH_HOUR_ET)
    try: rows = _seen_rows(mm)                                # PK2: read once; a failed read = no trial
    except Exception: rows = []
    from whatifs.governor import publish_days                       # v9.4a: Runway mode publishes on RUNWAY_PUBLISH_DAYS
    days = days or [DAYS[d.strip()[:3]] for d in publish_days().split(",") if d.strip()[:3] in DAYS]      # days given = the drawn story films: any day (comicfilm.publish_slot)
    out, d0 = [], after.astimezone(ET).date()
    for k in range(0, max(21, n)):      # three weeks, or as many days as hours are asked: a month of films one a day queues further ahead
        day = d0 + dt.timedelta(days=k)
        if day.weekday() not in days: continue
        jit = _jitter(day)
        t = dt.datetime(day.year, day.month, day.day, GR.trial_hour(day, rows, hh), mm, tzinfo=ET) + dt.timedelta(minutes=jit)      # PK2: about one long video in three tries a neighbouring hour
        t = t.replace(minute=(t.minute // 5) * 5, second=0)
        if t.astimezone(dt.timezone.utc) > after: out.append(t.astimezone(dt.timezone.utc))
        if len(out) >= n: break
    return out

def _note(e, add):
    n = str(e.get("notes") or "")
    return (n + " | " + add).strip(" |")[:400] if add not in n else n

def _kill_sent(e):
    """His KILL at YouTube: is the film private now? If not he is told here, whichever step asked. On a posted film it is tried once: the cell then says "KILL tried <hour>" and only YouTube's answer is read from there on; KILL typed anew is a new one.
    A film that is not public yet is asked again at every run, as ever."""
    vid, ep_ = e["yt_id"], e["episode_id"]; name = e.get("title") or ep_
    if "TRIED" in str(e.get("kill")).upper():
        try: return PUB.hidden(vid)
        except Exception as x: log(f"{ep_}: YouTube could not be asked whether his KILL is done ({scrub(x)[:120]})", "WARN", ep_); return False
    try: ok, shut, again = PUB.take_down(vid, "KILL")
    except Exception as x: ok, shut, again = False, "", True; log(f"{ep_}: his KILL could not make it private ({scrub(x)[:120]})", "WARN", ep_)
    if ok is not False: return True      # False = YouTube refused, or (shut) our own door left it alone
    if not again:
        try: store().update("Episodes", "episode_id", ep_, {"kill": f"KILL tried {iso()}"})
        except Exception as x: log(f"{ep_}: that his KILL was tried was not written down ({scrub(x)[:120]})", "WARN", ep_)
    NT.send("uploads_private", f"{name}: your KILL changed nothing. {shut}" if shut else f"{name}: your KILL did NOT work - YouTube did not accept the change, so the video is still scheduled or public. "
            f"Set it to Private in YouTube Studio: https://studio.youtube.com/video/{vid}/edit ({'the KILL is tried again at the next run' if again else 'it was tried once; type KILL anew for one more try'})", episode=ep_,
            dedupe_key=f"uploads_private|kill|{ep_}")
    return False

def kill_check():
    """Owner typed KILL: the video goes private and is never released. Runs even while paused. v12 B-OWNER (PART F, CF-7 (b)): KILLED only when YouTube
    agreed - a refusal raises the alarm and his KILL stays for the next run; a video YouTube kept on its schedule (CF-1b's open hold) is reached whatever its status."""
    if not S("KILL_CHECK", bool): return
    st = store(); kept = {str(r.get("dedupe_key"))[len("unscheduled|"):] for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("unscheduled|")}
    for e in st.rows("Episodes"):
        if (e.get("status") in ("SCHEDULED", "HELD", "UPLOADED") or e.get("episode_id") in kept) and str(e.get("kill", "")).upper().startswith("KILL") and e.get("yt_id"):
            ep_ = e["episode_id"]
            if not _kill_sent(e): continue
            st.update("Episodes", "episode_id", ep_, {"status": "KILLED", "updated": iso()})
            log(f"{e['episode_id']} killed by owner before release")
            for r in NT.open_rows():
                if r.get("dedupe_key") in (f"unscheduled|{ep_}", f"uploads_private|kill|{ep_}"): st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "done: made private by his KILL"})
        elif e.get("status") == "HOLD_QC" and str(e.get("kill", "")).upper().startswith("KILL"):      # v8.2: a held video is dropped by typing KILL (nothing was uploaded)
            st.update("Episodes", "episode_id", e["episode_id"], {"status": "KILLED", "updated": iso()}); log(f"{e['episode_id']} (held) dropped by owner")
            _CK.clear(e["episode_id"])          # v8.3: its saved pictures and clips no longer sit in Drive for ever

def his_date(vid, ours):
    """M9c: he dated it himself - YouTube holds another hour than the one the program wrote."""
    seen, mine = parse_iso((PUB.yt_status_full(vid) or {}).get("publishAt")), parse_iso(ours)
    return bool(seen and mine and abs((seen - mine).total_seconds()) > 60)

def pause_refused(title, vid, at, ref):
    """M9c: YouTube did not take a film off its date in a pause - ONE card a film, with what to tap (never "goes public <hour>": the pause rewrites that)."""
    NT.send("uploads_private", f"'{title}': the pause could NOT take its date off YouTube. Its date still stands: {NT.his_time(iso(at))}. Open YouTube Studio, tap this video, tap Visibility, choose Private, "
            f"tap Save: https://studio.youtube.com/video/{vid}/edit", episode=ref, dedupe_key=f"uploads_private|pause|{ref}")

def light_pass():
    """A quiet pass of the clock does only what may never wait: a woken Short, his KILL, and in a pause the films that still carry a date."""
    from whatifs import reachhelps as REACH; REACH.restore()
    kill_check()
    if paused(): hold_scheduled("paused")
    return {"action": "quiet"}

def hold_scheduled(reason="paused"):
    """While paused, videos already on YouTube's schedule are switched to private so they do NOT publish on their own.
    v12 B-OWNER (PART J, CJ-1 = OF-6): a video waiting for his approval that YouTube kept on its schedule (CF-1b's open `unscheduled|<ep>` hold) is asked
    too - taken private it stays AWAITING_APPROVAL (never HELD: the pause's end re-schedules HELD, and he never approved it) and the hold closes; refused
    (False or a raise), nothing is touched and the alarm says so with the Studio link - the next paused tick asks again."""
    st = store(); n = 0; until = pause_until()
    if until and until <= now_utc(): until = None
    kept = {str(r.get("dedupe_key"))[len("unscheduled|"):] for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("unscheduled|")}
    for e in st.rows("Episodes"):
        t = parse_iso(e.get("slot_et"))
        if until and t and t > until: continue      # M9c: the pause ends before its hour
        if e.get("status") == "SCHEDULED" and e.get("yt_id") and t and t > now_utc():
            try:
                if his_date(e["yt_id"], e["slot_et"]): continue
                held_now = PUB.yt_set_privacy(e["yt_id"], "private")      # P2-M1 (audit MONEY L9): a raise is a refusal for THIS video only - the other videos are still asked and the paused tick goes on
            except Exception as x: held_now = False; log(f"{e['episode_id']}: the pause could not take it private ({scrub(x)[:120]}) - asked again at the next paused run", "WARN", e["episode_id"])
            if not held_now: pause_refused(e.get("title") or e["episode_id"], e["yt_id"], t, e["episode_id"])
            if held_now:
                NT.close_key(f"uploads_private|pause|{e['episode_id']}", "the pause took its date")
                st.update("Episodes", "episode_id", e["episode_id"], {"status": "HELD", "notes": _note(e, f"held: {reason}"), "updated": iso()}); n += 1
                log(f"{e['episode_id']} held ({reason}) - it will be re-scheduled when the pause ends")
        elif e.get("status") == "AWAITING_APPROVAL" and e.get("episode_id") in kept and e.get("yt_id") and t and t > now_utc():      # CJ-1: YouTube kept it on its schedule
            ep_ = e["episode_id"]
            try: off = PUB.yt_set_privacy(e["yt_id"], "private") is not False      # CJ-1: the answer is read - False or a raise = YouTube refused
            except Exception as x: off = False; log(f"{ep_}: the pause could not take it off YouTube's schedule ({scrub(x)[:120]})", "WARN", ep_)
            if not off:
                NT.send("uploads_private", f"{e.get('title') or ep_}: the pause did NOT take it off YouTube's schedule - YouTube did not accept the change, so it goes "
                        f"public on its slot although you have not approved it. Set it to Private in YouTube Studio: https://studio.youtube.com/video/{e['yt_id']}/edit "
                        f"(the pause asks YouTube again at its next run)", episode=ep_, dedupe_key=f"uploads_private|pause|{ep_}")
                continue
            st.update("Episodes", "episode_id", ep_, {"notes": _note(e, f"made private: {reason}"), "updated": iso()}); n += 1      # the status stays AWAITING_APPROVAL (R1-153)
            log(f"{ep_} made private ({reason}) - it still waits for his approval, so the pause's end does not schedule it")
            for r in NT.open_rows():
                if r.get("dedupe_key") in (f"unscheduled|{ep_}", f"uploads_private|pause|{ep_}"): st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": f"done: made private by the pause ({reason})"})
    try:
        from whatifs import comicfilm as CF; n += CF.hold_dated(until)      # M9c: the long films of tab Specials carry a date too
    except Exception as x: log(f"the pause did not reach the long films ({scrub(x)[:120]}) - asked again at the next paused run", "WARN")
    return n

KEPT_PRIVATE = "kept private after the pause (DASH1)"      # DASH1 H: the note that marks a held video kept private, so it is named to him once

def _held_young(held, st):
    """DASH1 H (the desk's ruling, 13 Dec 2026): of the HELD videos, those whose hold is younger than CARD_OLD_DAYS days - re-scheduled as before (a short
    pause never loses an approved video). An older hold (its time = the earlier of its row's `updated` and its slot) is NOT re-scheduled by itself: it
    stays HELD and private (kept, nothing deleted) and ONE line names it, once ("1 video approved before the pause stays private: <title>. Nothing
    was posted."). CARD_OLD_DAYS 0 = every held video re-scheduled, as before."""
    d = S("CARD_OLD_DAYS", float)
    if d <= 0: return held
    now = now_utc(); young, old = [], []
    for e in held:
        ts = [t for t in (parse_iso(e.get("updated")), parse_iso(e.get("slot_et"))) if t]
        (old if ts and now - min(ts) > dt.timedelta(days=d) else young).append(e)
    new = []
    for e in [e for e in old if KEPT_PRIVATE not in str(e.get("notes") or "")]:      # MEND3 M8 (Duet R12): the notes are marked FIRST - a mark that failed is
        try: st.update("Episodes", "episode_id", e["episode_id"], {"notes": _note(e, KEPT_PRIVATE)}); new.append(e)      # never a line repeated every tick
        except Exception as x: log(f"{e.get('episode_id')}: its kept-private mark was not written: {scrub(x)[:120]}", "WARN")
    if new:
        names = "; ".join(str(e.get("title") or e.get("episode_id") or "a video")[:80] for e in new)
        txt = f"{len(new)} video{'s' if len(new) != 1 else ''} approved before the pause {'stay' if len(new) != 1 else 'stays'} private: {names}. Nothing was posted."
        try:
            st.append("Owner_Actions", [{"id": NT._new_id(), "created": iso(), "tier": "week", "kind": "lapsed", "episode_id": "", "text": txt, "buttons": "[]",
                                         "default_action": "", "expires_at": "", "status": "ANSWERED", "answered_at": iso(), "answer": f"{NT.SELF_CLOSED}: nothing was needed",
                                         "channel": "self", "delivered_at": "", "dedupe_key": "held_old|" + ",".join(str(e.get("episode_id")) for e in new), "urgent": ""}])
            log(f"{len(new)} video(s) held more than {d:g} days stay private at the pause's end: " + ", ".join(str(e.get("episode_id")) for e in new))
        except Exception as x: log(f"the line about videos kept private after the pause was not written: {scrub(x)[:120]}", "WARN")
    return young

def resume_held():
    """Pause is over: put held videos back on the schedule (their own slot if still ahead, else the next free slot)."""
    st = store(); eps = st.rows("Episodes")
    held = [e for e in eps if e.get("status") == "HELD" and e.get("yt_id")]
    if not held: return
    held = _held_young(held, st)                                   # DASH1 H: a hold older than CARD_OLD_DAYS stays held and private, named to him once
    taken = {e.get("slot_et") for e in eps if e.get("status") in ("SCHEDULED", "LIVE1", "LIVE")}
    for e in sorted(held, key=lambda x: x.get("slot_et", "")):
        t = parse_iso(e.get("slot_et")); new = e.get("slot_et")
        if not t or t < now_utc() + dt.timedelta(minutes=45) or new in taken:
            new = next((s.strftime("%Y-%m-%dT%H:%M:%SZ") for s in next_slots(12, now_utc() + dt.timedelta(minutes=45))
                        if s.strftime("%Y-%m-%dT%H:%M:%SZ") not in taken), None)
        if not new: continue
        from whatifs import publicdoor as DOOR
        ok, why = DOOR.may_go_public(e["episode_id"], "R7", None, "long", vid=e["yt_id"])      # T11 of job 26 (R7): a held film is never re-scheduled without the judge's pass
        if not ok: log(f"{e['episode_id']} stays held and private: {why}", "WARN"); continue
        try:
            PUB.yt_schedule(e["yt_id"], new); taken.add(new)
            st.update("Episodes", "episode_id", e["episode_id"], {"status": "SCHEDULED", "slot_et": new, "public_at": "", "notes": _note(e, f"re-scheduled {new}"), "updated": iso()})      # v12 B-OWNER (R17 (3 c)): a time set here empties public_at - the HD gate judges from the new slot
            log(f"{e['episode_id']} re-scheduled for {new}")
            _retime(e["episode_id"], e.get("slot_et"), new)
        except Exception as x: log(f"re-schedule of {e['episode_id']} failed: {x}", "WARN")

RETIMED_KINDS = ("decided_post", "scheduled")      # FACE2 F12: the rows that name a film's time to him

def _retime(ep, old, new):
    """FACE2 F12: a film the end of a pause put on a new slot - its open rows that name the old time (as he reads it, India time, or as written)
    name the new one. Never raises."""
    if not old or old == new: return 0
    try:
        from whatifs.contract import _ist
        n = 0
        for r in NT.open_rows():
            if r.get("episode_id") != ep or r.get("kind") not in RETIMED_KINDS: continue
            t = str(r.get("text") or ""); u = t.replace(_ist(old), _ist(new)).replace(str(old), str(new))
            if u != t: store().update("Owner_Actions", "id", r["id"], {"text": u[:1500]}); n += 1
        return n
    except Exception as x: log(f"the rows of {ep} still name its old time: {scrub(x)[:120]}", "WARN", ep); return 0

def _give_up_stuck(eps):
    """A release that keeps failing must never block new videos. After RELEASE_GIVEUP_HOURS it is closed with a note."""
    st = store(); g = dt.timedelta(hours=S("RELEASE_GIVEUP_HOURS", float))
    for e in eps:
        t = parse_iso(e.get("slot_et"))
        if not t: continue
        if e.get("status") == "SCHEDULED" and now_utc() > t + g:
            try: pub = PUB.yt_status(e["yt_id"]) == "public"
            except Exception: pub = False
            if pub:
                st.update("Episodes", "episode_id", e["episode_id"], {"status": "LIVE", "notes": _note(e, "release step skipped: it kept failing"), "updated": iso()})
                log(f"{e['episode_id']}: the release step was given up after {g}", "WARN")
                NT.close_key(f"uploads_private|{e['episode_id']}", "the video is public now")      # FACE2 F5: its "not public yet" alarm leaves with its cause
            else:
                st.update("Episodes", "episode_id", e["episode_id"], {"status": "STUCK_PRIVATE", "notes": _note(e, "video never became public"), "updated": iso()})
                try:
                    from whatifs import launch as LA; LA.lock_detected(e["yt_id"], ["a scheduled video never became public"])      # v9.3.1 (L3): hold new spend
                except Exception as x: log(f"lock detector skipped: {scrub(x)}", "WARN")
                NT.mail("uploads_private", "A video is stuck on Private", dedupe_key=f"uploads_private|{e['episode_id']}", html=f"<p>Episode {e['episode_id']} (<a href='https://studio.youtube.com/video/{e['yt_id']}/edit'>open in Studio</a>) "
                          "did not become public at its slot. The lock detector has paused new videos so nothing is wasted; a separate urgent email explains the next step. "
                          "You can publish this one yourself in the YouTube Studio app (set it to Public).</p>")      # FINISHED BY FABLE (CA3-17, R1-109): each video stuck on Private is its own incident
            e["status"] = "closed"
        elif e.get("status") == "LIVE1":          # v12 V2c-b2b: a row an older version left between its two reel releases - there is no second release any more
            st.update("Episodes", "episode_id", e["episode_id"], {"status": "LIVE", "notes": _note(e, "closed to LIVE: a long video makes no cut-down reels any more"), "updated": iso()})
            log(f"{e['episode_id']}: closed to LIVE (an older version had left it half released)")

AUDIT_WORDS = {"approved": "approved - uploads can go public",
               "sent": "SENT - waiting for Google (days to weeks). Videos stay private until it is approved. It flips to approved by itself when a video goes public",
               "not_sent": "not needed unless the upload check finds a lock (YouTube lifted the private lock on 2 Nov 2026; see Setup_Status upload_check)"}
def audit_state():
    a = str(S("API_AUDIT_STATUS")).strip().lower().replace(" ", "_")
    return a if a in AUDIT_WORDS else "not_sent"
def audit_seen_public():
    """v8.4: a video of this project has just been confirmed public, so the YouTube API audit must have passed. Records it (Settings + Setup_Status) once."""
    try:
        if audit_state() == "approved": return
        set_setting("API_AUDIT_STATUS", "approved"); status("youtube_api_audit", True, AUDIT_WORDS["approved"])
        log("YouTube API audit: a video is public, so the audit is approved")
    except Exception as x: log(f"audit status update skipped: {scrub(x)}", "WARN")
_AUDIT_TEST = [False]        # tests switch this on; in fake mode the gate is otherwise off so the offline rehearsal can make many videos
def audit_gate(eps):
    """(ok, why). Videos uploaded by a project the YouTube API audit has not approved are locked to Private for good (YouTube allows no appeal; they would have to be
    uploaded again by hand). So before approval only AUDIT_PRE_APPROVAL_EPISODES videos (default 1: the one you film for the audit form) are produced; the rest wait,
    and no money is spent on videos that could never be seen."""
    if FAKE and not _AUDIT_TEST[0]: return True, ""
    from whatifs import launch as LA                                   # v9.3.1 (L9): the upload check replaces the audit (YouTube lifted the lock on 2 Nov 2026)
    if LA.lock_state() == "on": return False, "YouTube is keeping uploads private (UPLOAD_LOCK = on); new videos wait so nothing is spent on videos nobody can see"
    if LA.uploads_open(): return True, ""
    try: lim = S("AUDIT_PRE_APPROVAL_EPISODES", int)
    except Exception: lim = 1
    n = sum(1 for e in eps if e.get("yt_id"))
    return (n < lim), f"{n} video(s) uploaded and the YouTube API audit is not approved yet (limit {lim}); new videos wait so no money is spent on videos that would stay private"
def audit_nudge(eps):
    """The audit form is the one setup step that is easy to forget and that nothing else forces. Once a video has been uploaded (so there is something to film for the form)
    and the audit is not approved, one email a week says exactly what to do. Never blocks anything."""
    st_ = audit_state()
    from whatifs import launch as LA
    from whatifs import storyshort as STY
    if LA.lock_state() != "on" or STY.on(): return                   # v9.3.1: the audit form is only needed if the upload check found a lock; K56: our films are public, the lock's own mail and card say what to do
    if st_ == "approved" or not any(e.get("yt_id") for e in eps): return
    last = parse_iso(S("AUDIT_NUDGE_AT"))
    if last and now_utc() - last < dt.timedelta(days=6): return
    if st_ == "not_sent":
        NT.mail("api_audit", "Reminder: send the YouTube API audit form", dedupe_key="api_audit", html="<p>Your first video is uploaded but stays <b>private</b>, and new videos are paused, until Google approves this project (the YouTube API audit).</p>"
                  "<p>The form is not sent yet. Your setup papers have it step by step, with every answer written out (the audit step, Part B); it takes about 20 minutes. "
                  "After sending it, write \"sent\" in your Sheet's Settings tab on the line API_AUDIT_STATUS.</p>"
                  "<p>Done closes this reminder; while the form is not sent it comes again after 6 days.</p>")      # JOINB J8 (W-b): his one button said
    else:
        NT.mail("api_audit_wait", "Waiting for the YouTube API audit", html="<p>The audit form was sent. New videos are paused until Google approves it, so no money is spent on videos that would stay private.</p>"
                  "<p>When Google's approval email arrives, write \"approved\" in your Sheet's Settings tab on the line API_AUDIT_STATUS; production restarts by itself within 30 minutes. "
                  "If three weeks pass with no reply, check the inbox and spam of the account that sent the form and answer anything Google asked.</p>")
    set_setting("AUDIT_NUDGE_AT", iso())

def recover_stuck(eps):
    """v8.3: a video that stayed private (usually the API audit was still pending) is checked again about twice a day for 30 days. If it has become public it is
    closed as LIVE so learning counts it; its release step is skipped (its moment passed)."""
    st = store()
    for e in eps:
        if e.get("status") != "STUCK_PRIVATE" or not e.get("yt_id"): continue
        t = parse_iso(e.get("slot_et")); last = parse_iso(e.get("updated"))
        if not t or now_utc() - t > dt.timedelta(days=30): continue
        if last and now_utc() - last < dt.timedelta(hours=12): continue
        try: pub = PUB.yt_status(e["yt_id"]) == "public"
        except Exception: pub = False
        st.update("Episodes", "episode_id", e["episode_id"], dict({"updated": iso()}, **({"status": "LIVE", "notes": ((e.get("notes") or "") + " became public late; release step skipped").strip()} if pub else {})))
        if pub:
            log(f"{e['episode_id']} is public now (it had been stuck on private)"); audit_seen_public()
            NT.close_key(f"uploads_private|{e['episode_id']}", "the video is public now")      # FACE2 F5: the "stuck on Private" alarm leaves with its cause

def clean_dead_checkpoints(eps):
    """v8.3: the saved bundle of an episode that failed for good (its slot has passed) is deleted from Drive."""
    for e in eps:
        t = parse_iso(e.get("slot_et"))
        if e.get("status") == "FAILED" and t and now_utc() > t + dt.timedelta(hours=6) and _CK.has(e) and e is not _EP_adoptable(eps):      # LONG L2 (B2): never the one the next try adopts
            _CK.clear(e["episode_id"])

def _EP_adoptable(eps):
    """LONG L2 (B2): the failed row whose checkpoint the next try can still adopt (episode._adoptable), None when it cannot be read."""
    try:
        from whatifs.episode import _adoptable
        return _adoptable(eps)
    except Exception as x: log(f"the adoptable failed try could not be read ({scrub(x)[:100]})", "WARN"); return None

def _EP_adopted(eps):
    """LONG L2 (B2): the failed row the next try adopts (episode.adopted: never while the launch pair is due), None otherwise."""
    try:
        from whatifs.episode import adopted
        return adopted(eps)
    except Exception as x: log(f"the adopted failed try could not be read ({scrub(x)[:100]})", "WARN"); return None

def _gh(path):
    """PR11 G6: one read of this repository on GitHub with the tick's token (builds._h()); an answer of 300 or more raises. Fake mode reads nothing."""
    if FAKE: return []
    from whatifs import builds as BLD
    r = BLD.either(lambda h: requests.get("https://api.github.com/repos/" + env("GH_REPO") + path, headers=h, timeout=30))
    if r.status_code >= 300: raise RuntimeError(f"GitHub answered {r.status_code} to {path.split('?')[0]}")
    return r.json()

JOB_WAITS = ("queued", "waiting", "pending")

def _pipeline_busy():
    """Desk rulings S2 / S2b: True when a FIX start now could push out a Pipeline job that is waiting (fix.yml and the produce job share the concurrency
    group `produce`, cancel-in-progress false: a new pending run replaces the older pending one). A Pipeline run of the last page that is queued, waiting
    or pending is busy; so is one in progress (other than this tick's own run, GITHUB_RUN_ID) with a job queued, waiting or pending - a job held by its
    group sits inside a run that reads in_progress. This tick's own run is never read: its later jobs wait on the tick itself. A failed read raises."""
    own = env("GITHUB_RUN_ID")
    for r in (_gh("/actions/workflows/pipeline.yml/runs?per_page=20") or {}).get("workflow_runs") or []:
        if r.get("status") in JOB_WAITS: return True
        if r.get("status") == "in_progress" and str(r.get("id")) != own:
            if any(j.get("status") in JOB_WAITS for j in (_gh(f"/actions/runs/{r.get('id')}/jobs?per_page=50") or {}).get("jobs") or []): return True
    return False

def _fix_lost_gone():
    """REVIEW1 A10 (Duet job 16 C4): every tick - an open "A fix request did not run to its end" card (key fix_lost|<issue>) whose video is on record
    and no longer HOLD_QC is closed: the hold ended by another road (a new request, KILL, his Approve). Its video is the card's own (a card written
    before this mend: the "FIX EP..." its words name); a video not on record is never closed by a guess. Never raises. Returns how many closed."""
    n = 0
    try:
        now_is = {str(e.get("episode_id") or ""): str(e.get("status") or "") for e in store().rows("Episodes")}
        for r in NT.open_rows():
            if not str(r.get("dedupe_key") or "").startswith("fix_lost|"): continue
            ep = str(r.get("episode_id") or "") or next(iter(re.findall(r"\bFIX (EP\w+)", str(r.get("text") or ""))), "")
            if not now_is.get(ep) or now_is[ep] == "HOLD_QC": continue
            n += NT.close_key(r["dedupe_key"], "the video is no longer held")
    except Exception as e: log(f"the lost fix-request cards were not checked: {scrub(e)[:120]}", "WARN")
    return n

def fix_sweep(now=None):
    """PR11 G6: start again a FIX request of his whose run was replaced while it waited. Only while a video is HOLD_QC (no call otherwise);
    one request a tick; never raises past its caller's try. An open issue "FIX EP..." of his, older than 20 minutes, with no Fix run queued or running,
    is a click GitHub replaced (fix.yml closes its issue in its own last step); it is started again at most FIX_RETRY_MAX times, 50 minutes apart,
    then he is told once. REVIEW1 A10: that card names its video and leaves by itself once the video is no longer held (`_fix_lost_gone`)."""
    _fix_lost_gone()
    if (not FAKE and not env("GH_REPO")) or not S("FIX_RETRY_ON", bool): return 0
    held = {str(e.get("episode_id") or "") for e in store().rows("Episodes") if e.get("status") == "HOLD_QC"}
    if not held: return 0
    now = now or now_utc(); owner = env("GH_REPO").split("/")[0]; kept = []
    for i in _gh(f"/issues?state=open&creator={owner}&per_page=20") or []:
        if not isinstance(i, dict) or "pull_request" in i: continue
        t = parse_iso(i.get("created_at"))
        m = re.match(r"^FIX (EP\w+)$", str(i.get("title") or "").strip())
        if m and m.group(1) in held and t and (now - t).total_seconds() > 20 * 60: kept.append((t, i))      # desk ruling S1: only a request for a video that IS held
    if not kept: return 0
    runs = (_gh("/actions/workflows/fix.yml/runs?per_page=10") or {}).get("workflow_runs") or []
    if any(r.get("status") in ("queued", "in_progress", "waiting", "pending", "requested") for r in runs): return 0      # a run is alive: its issue is not lost
    try: state = json.loads(S("FIX_RETRY_STATE") or "{}")
    except ValueError: state = {}
    state = state if isinstance(state, dict) else {}; most = S("FIX_RETRY_MAX", int)
    for _t, i in sorted(kept, key=lambda x: x[0]):                    # the oldest first; one start a tick
        num, title = str(i.get("number")), str(i.get("title") or "").strip()
        n, last = (list(state.get(num) or []) + [0, ""])[:2]
        if int(n) >= most:
            key = f"fix_lost|{num}"
            if not any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")):      # told once, answered or not
                NT.mail("contract_hold", "A fix request did not run to its end", f"<p>Your fix request {_html.escape(title)} was started again {most} times and did not "
                        "run to its end. The video stays held. To try again, open a new request with the same title "
                        "from the link in the held video's message.</p>", episode=title[4:].strip(), dedupe_key=key)      # REVIEW1 A10: the card names its video
            continue
        t_last = parse_iso(last)
        if t_last and (now - t_last).total_seconds() < 50 * 60: continue
        try: busy = _pipeline_busy()
        except Exception as x: log(f"fix request {title} not started this tick: the Pipeline runs could not be read ({scrub(x)})", "WARN"); return 0
        if busy: return 0                                              # desk ruling S2: a start now would replace a long video's PENDING run (one concurrency group `produce`)
        from whatifs import builds as BLD
        if not BLD.dispatch("fix.yml", {"title": title, "issue": num}): return 0
        state[num] = [int(n) + 1, iso(now)]; set_setting("FIX_RETRY_STATE", json.dumps(state)); return 1
    return 0

DASH_TABS = ("Lessons", "Playbook", "Dash_Acks", "Analytics", "Scoreboard", "Data_Rules", "Cache_Stats", "Decisions", "Run_Log", "Expiry_Calendar", "Risks", "Features",
             "Trend_Brief", "Demand_Signals", "Slop_Scores", "Model_Changes", "Experiments", "Palace_Items", "Exams", "Core_Screens", "Breakout_Scores", "Premise_Bench", "Outlier_Lab",
             "LanguageWatch", "Candidates", "Technique_Library",
             "Decided_Traces", "Small_Watch", "Wave_Watch")      # 1 Jan 2027: the page's lines of what was learned (face.learned: decided.off_line, wave.week_line). THE ONE PR (13 Dec): + Technique_Library, read by the owner view's not-done lines (U11). THIRD PR T13: the dashboard snapshot's tabs (dash.publish, every tick on the live road) came alone, one Sheet
#                                                         request each; the tick's one batch reads them with TICK_TABS (tick() below). LanguageWatch and Candidates: the
#                                                         weekly line in the snapshot's plan (strategy.brief -> weekly) while it is due. Premise_Bench and Palace_Items are
#                                                         also read in every tick by seedbook.judge once the seeds are in (Duet's F5) and by touches.follow (F6)
WORD_TABS = ("Palace_Playbooks",)      # THIRD PR (Duet's F6): touches.follow reads it in every tick while a word of his waits to be used once

def _exam_tab():
    """THIRD PR T13: the snapshot's 24th tab, the exam's own, read in the same batch - named only by org/exam.py (the bad-twin scan, test_v12_v4c_3)."""
    from whatifs.org import exam as EX
    return (EX.TAB,)

TICK_TABS = ("Settings", "Episodes", "Owner_Actions", "Owner_Input", "Owner_Desk", "Owner_Verdicts", "WA_Outbox", "Specials", "Appetite", "Appetite_Plans",
             "Breakout_Queue", "Monitor48", "Lifetime", "Ladder", "Release_Sheet", "HD_Wait", "Revenue_Log", "Cost_Log", "Memos", "Tickets", "Org_Audit", "Duties",
             "Sessions", "Pilots", "Video_Features", "Character_Sheets", "Localizations",
             "Packaging_Tests", "Sound_Library", "Feature_Ledger", "Stories", "Orders_Out", "Carousels")      # 24 Dec 2026: Stories, asked in every tick by the story road, and Orders_Out (orders a seller may still bill); JOB 26 T12 follow-up: Feature_Ledger, read by the door's judge_ready and sweep in every tick; JOB 2B N1: the 27 tabs every idle tick reads (tests/test_job2b_tick.py); JOIN4 J2: Packaging_Tests, read alone by PK.ab_ready (a461974) in every tick;
#                                                         JOINB (the desk's word, 12 Dec): Sound_Library, read alone in every tick by governor's yield memo key (0bdf990 h7)

def clocks():
    """Every tick, in a pause too: the outside clock is looked at, and it holds the letter it calls him with when nothing here runs (caretaker.clock_check)."""
    try:
        from whatifs import caretaker as CT; CT.clock_check()
    except Exception as x: log(f"the outside clock was not looked at: {scrub(x)}", "WARN")

def look_at_shown():
    """Row B8 (24 Dec 2026): a film that YouTube shows to nobody is found two hours after it went public, paused or not. Not in a round whose time is up
    (publish.late): its own cells keep it due."""
    try:
        from whatifs import shown as SHOWN, publish as PUB_
        if not PUB_.late(): SHOWN.look(); SHOWN.copies()
    except Exception as x: log(f"our newest films were not looked at: {scrub(x)[:160]}", "WARN")

def tick():
    """Every 30 min. Decides whether a release is due AND (independently) whether to produce the next episode."""
    JOB["name"] = "tick"; FAULTS.clear()
    try: store().hold(TICK_TABS + DASH_TABS + WORD_TABS + _exam_tab(), TICK_READ_KEEP_S)             # JOB 2B N1 (LIVE_AUDIT A2/A3): the tabs it reads in ONE request, kept for its first minute - a failed batch only means the reads as before
    except Exception as x: log(f"the tick's one batch read skipped: {scrub(x)}", "WARN")
    from whatifs import reachhelps as REACH; REACH.restore()      # first of all, paused or not: a Short the wake set private is public again (never raises)
    kill_check()
    try:                                                               # T11 of job 26 (R10): YouTube's own clock never posts a film the judge did not pass (paused or not)
        from whatifs import publicdoor as DOOR, judgejob as JJ; DOOR.sweep_private(); JJ.tick()      # T12: the waiting films judged, their judged hours counted (not while paused; PR 0: nor on a machine without ffmpeg)
    except Exception as x: log(f"the public door's sweep did not run: {scrub(x)[:160]}", "WARN")
    try: monthly_jobs()          # the monthly newest look: once a month on the tick (and daily retries while a sellers' page does not answer)
    except Exception as x: log(f"the monthly newest look skipped: {scrub(x)[:160]}", "WARN")
    try:                                                               # READ_69 (24 Dec 2026): the trial film the desk posted by hand, paused or not
        from whatifs import shorts2 as SH2; SH2.posted_by_hand(); SH2.hand_cards()      # row B22: the card of a film a person posts
    except Exception as x: log(f"the trial film's address was not read: {scrub(x)[:160]}", "WARN")
    try:                                                               # JOB K16: the long films a person puts up (cell LONG_BY_HAND), paused or not
        from whatifs import comicfilm as CF; CF.by_hand_tick()
    except Exception as x: log(f"the long films a person puts up were not looked for: {scrub(x)[:160]}", "WARN")
    try:                                                               # 27 Dec 2026: a card with a last day is repeated once when a third of its time is left, paused or not, Rs 0
        from whatifs import lastday as LD28; LD28.tick()
    except Exception as x: log(f"the last-day cards were not repeated: {scrub(x)[:160]}", "WARN")
    try:                                                               # 27 Dec 2026: auto-reopen for gone (7/14 d) and rejected (14 d) locks
        from whatifs.org import risk as RK27
        RK27.lock_step()
    except Exception as x: log(f"upload lock check skipped: {scrub(x)[:160]}", "WARN")
    try:                                                               # 27 Dec 2026: lost-tab auto-restore
        from whatifs import caretaker as CTK27
        CTK27.auto_restore(quick=True)
    except Exception as x: log(f"lost tab check skipped: {scrub(x)[:160]}", "WARN")
    if S("TWO_SCREENS_ON", bool):
        try:                                                           # FINISHED BY FABLE (CA3-19, R1-113): the weekly check marked a policy finding and was cut before it told him -
            cell = S("GUARDIAN_SEEN").split("|"); late = [x for x in cell if x.startswith("untold@") and (now_utc() - (parse_iso(x[7:]) or now_utc())).total_seconds() > 45 * 60]
            if late and paused():                                      # 45 minutes: past the weekly job's 30-minute timeout nothing alive tells him. U3Q-320 (R1-119 (2)): EVERY tick
                NT.send("policy", "The channel is paused: YouTube changed a rule, and the weekly check could not finish its report. Nothing is posted until the pause ends or you tap Resume now.",
                        [("Resume now", "RESUME")], tier="now", urgent=True, default="stays paused until the date in Settings", expires_h=24 * 7, dedupe_key="policy|" + late[-1][7:17])
            elif late:                                                 # U3Q-320: cut between the mark and guardian's pause - marked, unpaused: told as it stands, his tap pauses
                NT.send("policy", "YouTube changed a rule, and the weekly check could not finish its report. The channel is not paused now: posts go on. Tap Pause 7 days to hold them.",
                        [("Pause 7 days", "PAUSE")], tier="now", urgent=True, default="posts go on", expires_h=24 * 7, dedupe_key="policy|" + late[-1][7:17])
            if late: set_setting("GUARDIAN_SEEN", "|".join(x for x in cell if not x.startswith("untold@")))
        except Exception as x: log(f"the policy pause's telling skipped: {scrub(x)}", "WARN")
    try:
        from whatifs import wa as WA
        WA.resume_waiting()
    except Exception as x: log(f"WhatsApp recovery skipped ({type(x).__name__})", "WARN")
    if paused():
        try:
            from whatifs import caretaker as CT
            CT.expiry_check(meta_only=True)
        except Exception as x: log(f"Meta renewal check skipped ({type(x).__name__})", "WARN")
        n = hold_scheduled("paused")
        try:                                                           # FOREVER 1 (22 Dec 2026): a pause ends the count of quiet days and closes its card
            from whatifs import silence as SIL; SIL.tick(paused=True)
        except Exception as x: log(f"the silence alarm skipped: {scrub(x)}", "WARN")
        clocks()
        try: NT.flush_paused()                                         # job 91 (1): a balance, a key or a credit that ends and a stopped pipeline still reach him, after the quiet hours
        except Exception as x: log(f"the warnings of the pause were not delivered: {scrub(x)}", "WARN")
        if S("TWO_SCREENS_ON", bool):                                  # v12 B-OWNER (R17 (11 d)): while paused he still hears - his desk, the morning message
            try: NT.pause_words()                                      # ... never an hour at which something goes public (24 Dec 2026)
            except Exception as x: log(f"the hours on the open cards were not taken out: {scrub(x)}", "WARN")
            try:                                                       # and the "Needs you" list, an alarm WhatsApp did not take, the dashboard; no default runs
                from whatifs.org import desk as DESK; DESK.run()      # (nothing is decided in a pause: the cards' defaults run at the first tick after it)
            except Exception as x: log(f"owner's desk skipped: {scrub(x)}", "WARN")
            try:
                from whatifs import digests as DGS; DGS.tick()
            except Exception as x: log(f"WhatsApp briefs skipped: {scrub(x)}", "WARN")
            try: NT.alarm_retry()
            except Exception as x: log(f"alarm retry skipped: {scrub(x)}", "WARN")
            try: NT.mail_instead()                                     # 1 Jan 2027: what WhatsApp took and could not deliver follows by mail in a pause too
            except Exception as x: log(f"the mail in WhatsApp's place skipped: {scrub(x)}", "WARN")
            try:                                                       # PR10: the month's machine time is counted in a pause too (the clock still runs)
                from whatifs import machine_time as MT; MT.each_tick()
            except Exception as x: log(f"machine time skipped: {scrub(x)}", "WARN")
            try:                                                       # PR11 G0a: a credit line he expects is asked about on its days (cell CLAUDE_CREDIT_PENDING); G6: a lost FIX click
                from whatifs.org import finance as FINA; FINA.arrivals(); fix_sweep()
            except Exception as x: log(f"pr11 tick steps skipped: {scrub(x)}", "WARN")
            from whatifs import unwatched as UNWP; UNWP.credit_end()      # C11 (24 Dec 2026): the free Claude credit's end is in the code; never raises
            try:                                                       # K12 (MEND list): a Merge card whose pull request GitHub merged or closed is closed before the docket is drawn
                from whatifs import builds as BDS; BDS.sweep()
            except Exception as x: log(f"merge card sweep skipped: {scrub(x)}", "WARN")
            try:                                                    # the open rows, row 16 (23 Dec 2026): a merged repair that broke main is taken back (OFF: cell REPAIR_TAKE_BACK)
                from whatifs import takeback as TKB; TKB.look()
            except Exception as x: log(f"the last repair was not looked at: {scrub(x)}", "WARN")
            try:                                                       # T28 of job 26: a card whose matter is settled closes in a pause too (its kind's own test; no default runs)
                from whatifs import settle as SETTLE; SETTLE.run()
            except Exception as x: log(f"settled cards skipped: {scrub(x)}", "WARN")
            try:                                                       # T28 of job 26: the duties' clocks in a pause too: a duty whose cells changed closes by code
                from whatifs.org import duties as DUT28; DUT28.sweep()
            except Exception as x: log(f"duties sweep skipped: {scrub(x)}", "WARN")
            try:                                                       # MONEY SCREEN A (the desk, 22 Dec): last month's figures stay true in a pause. Only while this month's rollover is done: a paused
                from whatifs import governor as GVR                    # January writes nothing over December's close, so the first unpaused tick's rollover_month still reads December (it runs once, then, not here)
                if str(S("BREAKOUT_FUND_MONTH") or "") == now_utc().strftime("%Y-%m"): GVR.record_month_close()
            except Exception as x: log(f"month records skipped: {scrub(x)}", "WARN")
            money_screen_fresh()
            try:
                from whatifs import dash as DS; DS.publish()
            except Exception as x: log(f"dashboard snapshot skipped: {scrub(x)}", "WARN")
        look_at_shown()
        try:                                                           # desk M1 (22 Dec 2026): every video measured for its whole life - only reads YouTube, so in a pause too; last, so his messages never wait for it
            from whatifs import lifetime as LIFE; LIFE.tick()
        except Exception as x: log(f"lifetime reading skipped: {scrub(x)}", "WARN")
        log(f"paused - nothing to do ({n} scheduled video(s) held)"); return {"action": "paused"}
    try:                                                        # v12 V4b step 6a (memo 1003): the launch pair FIRST in every tick, before resume_held - a held pair video with an open plan is never handed a time when a pause ends
        from whatifs.org import salvo as SAL_
        SAL_.pair(now_utc())
    except Exception as x: log(f"the launch pair's step skipped: {scrub(x)}", "WARN")
    resume_held()
    try:                                                        # M9c: the long films the pause took off their date get their next free days
        from whatifs import comicfilm as CFR; CFR.resume_dated()
    except Exception as x: log(f"the long films of the pause were not dated again: {scrub(x)[:120]}", "WARN")
    try:                                                        # job 91 (2): the first painted film that nobody opened takes its day after PAINT_FIRST_WAIT_H hours
        from whatifs import comicfilm as CFW; CFW.first_wait()
    except Exception as x: log(f"the first painted film was not looked at: {scrub(x)[:120]}", "WARN")
    try:                                                        # job 102: who watches our films (age and sex) and which wish a long film touched
        from whatifs import whowatches as WHOW; WHOW.read()
    except Exception as x: log(f"who watches was not read: {scrub(x)[:120]}", "WARN")
    try:                                                        # job 91 (6): a film sent private that a person opened on YouTube counts as posted
        from whatifs import comicfilm as CFS; CFS.seen_public()
    except Exception as x: log(f"the private films were not looked at on YouTube: {scrub(x)[:120]}", "WARN")
    try:                                                        # v12 V4b step 6 (memo 3.6, THE READING): every hour, before any model call - a long video's
        from whatifs.org import appetite as APP                 # views, likes, comments and asking authors in its hours 1 to 48 (a failed read writes nothing)
        APP.read(now_utc())
    except Exception as x: log(f"appetite reading skipped: {scrub(x)}", "WARN")
    try:                                                        # v12 V4b step 6c (memo 3.6, R23 (12)): the pending acts of every fired plan, tried again BEFORE hdgate.tick
        from whatifs.org import appetite as APP_; APP_.retry(now_utc())
    except Exception as x: log(f"appetite acts not tried again: {scrub(x)}", "WARN")
    try:                                                        # v9: packaging rotation windows (title + thumbnail through the API)
        from whatifs import packaging as PK
        PK.rotate_tick()
    except Exception as x: log(f"packaging rotation skipped: {scrub(x)}", "WARN")
    try:                                                        # JOB 4 (c): YouTube's own A/B test kept ready for him - optional, never waits
        from whatifs import packaging as PK
        PK.ab_ready()
    except Exception as x: log(f"the A/B test row was not written: {scrub(x)}", "WARN")
    try:                                                        # JOB 4B F3: an optional title pick for a new Short - never waits
        from whatifs import packaging as PK
        PK.short_title_ready()
    except Exception as x: log(f"the Short's title row was not written: {scrub(x)}", "WARN")
    try:                                                        # v9.4a (WP4): queued owner messages, silence = default, the digest (NT: the module's own import - a local one here hides it from the paused branch)
        NT.tick()
        try:                                                    # v12 V1c (D13): one verdict ask a release - his tap is the label the judged floor is scored against
            from whatifs.org import verdicts as VERS; VERS.sync()
        except Exception as x: log(f"owner verdicts skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 B10 (step 11): the duties' clocks - one sweep a tick
            from whatifs.org import duties as DUT10; DUT10.sweep()
        except Exception as x:
            log(f"duties sweep skipped: {scrub(x)}", "WARN")
            try: from whatifs import notify as NT10; NT10.send("watch_blind", "The dated-duties step could not run this time; it is tried again at the next run. Your dated duties are not told until it runs.", tier="week", dedupe_key=f"watch_blind|duties|{now_utc().date()}")      # RULING_B10D B10: he is told once a day, never only a WARN; FACE2 T3: the error is the WARN line above, never his card
            except Exception as y: log(f"duties blind card skipped: {scrub(y)}", "WARN")
        try:                                                    # v12 V4 (the owner's desk, until B9): his typed ideas are answered by the next brief
            from whatifs.org import desk as DESK; DESK.run()
        except Exception as x: log(f"owner's desk skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 V1c (D13): a film the judged floor could not judge whose card expired - a default that failed is tried again
            from whatifs.org import floor as FLR; FLR.eye_sweep()
        except Exception as x: log(f"floor eye sweep skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 B-OWNER (PART 7): a reviewed video whose card defaulted - his silence is asked again (a reason that is gone lets it out)
            from whatifs import contract as CONR; CONR.hold_sweep(); CONR.review_sweep()
        except Exception as x: log(f"review sweep skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 B-OWNER (G8-1): a passed special or Short whose card defaulted while uploads were closed or the engine paused - asked again
            from whatifs import specials as SPCR; SPCR.ready_sweep()
        except Exception as x: log(f"ready sweep skipped: {scrub(x)}", "WARN")
        try:                                                    # K12 (MEND list): every open Merge card asks GitHub once - merged or closed there closes it (unread: it stays)
            from whatifs import builds as BDS; BDS.sweep()
        except Exception as x: log(f"merge card sweep skipped: {scrub(x)}", "WARN")
        try:                                                    # the open rows, row 16 (23 Dec 2026): a merged repair that broke main is taken back (OFF: cell REPAIR_TAKE_BACK)
            from whatifs import takeback as TKB; TKB.look()
        except Exception as x: log(f"the last repair was not looked at: {scrub(x)}", "WARN")
        try:                                                    # JOINB J2 (the desk's ruling): a bench refill owed while paused runs here, once, before the first pick
            owed = str(S("PREMISE_REFILL_OWED") or "").strip().upper()
            if owed in ("TRUE", "FORCE"):
                from whatifs import premise as PR_; set_setting("PREMISE_REFILL_OWED", "")      # cleared first: a refill is tried once, never at every tick
                PR_.refill_bench(force=owed == "FORCE" and not PR_.bench_rows())      # setup's forced fill only while the bench is still empty
        except Exception as x: log(f"owed bench refill skipped: {scrub(x)}", "WARN")
        try:                                                    # the week's look at the niche a pause held (trend_scout): its own job, once - the cell is cleared there, and tried again at the next tick only when GitHub refused
            if str(S("TRENDS_OWED") or "").strip().upper() == "TRUE":
                from whatifs import builds as BLD
                if BLD.dispatch("trends.yml", {}): set_setting("TRENDS_OWED", "")
        except Exception as x: log(f"owed look at the niche skipped: {scrub(x)}", "WARN")
        try:                                                    # 2 Jan 2027: our own 3D kit draws two seconds once a week when no film did, so that a broken drawer is found before a film needs it
            from whatifs import kit3d as KT_; KT_.trial_start()
        except Exception as x: log(f"the 3D kit's test drawing was not started: {scrub(x)}", "WARN")
        try:                                                    # JOINB J2 (S-2): the seed's one-time judging, paid only outside a pause - at the first tick after his Resume / Start,
            from whatifs import seedbook as SEED_               # BEFORE this tick starts a Short (its pick); judged once, nothing waits after it (a read of the bench, no model call)
            if S("SEED_ON", bool) and str(S("SEED_DONE") or "").strip(): SEED_.judge()
        except Exception as x: log(f"seed judging skipped: {scrub(x)}", "WARN")
        try:                                                    # TODAY'S PRICE (24 Dec 2026): the seller's own list once a day, before the next film is counted
            from whatifs import scout as SCTP; SCTP.prices()
        except Exception as x: log(f"today's prices were not read: {scrub(x)}", "WARN")
        try:                                                    # BOARD row Q12 (25 Dec 2026): Google's price page once a week, for every model of Google's in use
            from whatifs import googleprices as GPR; GPR.read()
        except Exception as x: log(f"Google's prices were not read: {scrub(x)}", "WARN")
        try:                                                    # 29 Dec 2026: Anthropic's public page and our voice seller's page, weekly under the same laws
            from whatifs import sellerprices as SPR; SPR.read()
        except Exception as x: log(f"the seller prices were not read: {scrub(x)}", "WARN")
        try:                                                    # 29 Dec 2026: on day 3 the month before's book beside the seller's own meter
            from whatifs import realbill as RBL; RBL.run()
        except Exception as x: log(f"the real bill was not checked: {scrub(x)}", "WARN")
        try:                                                    # BOARD row 17b (24 Dec 2026): the counted balance beside the seller's own, once a day
            from whatifs import unwatched as UNWB; UNWB.balances()
        except Exception as x: log(f"the seller's own balance was not compared: {scrub(x)}", "WARN")
        try:                                                    # 1 Jan 2027: an answered order of fal's takes the sum on fal's own bill
            from whatifs import falbill as FB; FB.settle()
        except Exception as x: log(f"fal's own bill was not read: {scrub(x)}", "WARN")
        try:                                                    # v11 (K159): start a standalone Short when one is due (one dispatch per 50 min at most)
            from whatifs import shorts2 as SH2
            last = parse_iso(S("SHORTS_LAST_DISPATCH"))
            if SH2.due() and (not last or (now_utc() - last).total_seconds() > 3000):
                from whatifs import machine_time as MT, publicdoor as DOOR
                ok_s, why_s = DOOR.tick_start("short")
                if not ok_s: raise _NotStarted(why_s)      # T12 of job 26: no Short is dispatched (G2: the true reason - the judge, the topic gate, Google's balance or YouTube)
                try: ok_m, why_m = MT.room("short")             # PR10: a Short starts only when the month's machine time carries it
                except Exception: ok_m, why_m = True, ""        # a room check that fails never holds anything
                if not ok_m: MT.held("short", why_m)
                else:
                    from whatifs import builds as BLD
                    if BLD.dispatch("special.yml", {"kind": "short"}): set_setting("SHORTS_LAST_DISPATCH", iso())
        except Exception as x: log(f"Shorts dispatch skipped: {scrub(x)}", "WARN")
        try:                                                    # v11 (K160): the monthly Case Files countdown (once enough episodes are archived)
            from whatifs import spinoff as SPO, contract as CON_CF
            mk = now_utc().strftime("%Y-%m")
            made = any(r.get("kind") == "casefiles" and str(r.get("ts", "")).startswith(mk) for r in store().rows("Specials"))
            if (S("CASEFILES_ON", bool) and not made and now_utc().day >= S("CASEFILES_DAY", int) and len(SPO.eligible()) >= S("CASEFILES_CASES", int)
                    and str(S("CASEFILES_LAST_DISPATCH") or "")[:7] != mk and not CON_CF._channel_lock()):      # FX-D2 (RVD_D 3): the channel's two locks, as the compilation's due()
                from whatifs import builds as BLD, publicdoor as DOOR
                ok_c, why_c = DOOR.may_start("casefiles")
                if not ok_c: raise _NotStarted(why_c)      # T12 of job 26; K32: the door's own reason
                if BLD.dispatch("special.yml", {"kind": "casefiles"}): set_setting("CASEFILES_LAST_DISPATCH", iso())
        except Exception as x: log(f"Case Files dispatch skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 F301: the month's compilation (last month's cases + a new commentary), once a month from the second month on; COMPILATION_ON ships TRUE since F301-b (the judges of the new words)
            from whatifs import spinoff as SPO
            if SPO.due():
                from whatifs import builds as BLD, publicdoor as DOOR
                ok_m2, why_m2 = DOOR.may_start("compilation")
                if not ok_m2: raise _NotStarted(why_m2)      # T12 of job 26; K32: the door's own reason
                if BLD.dispatch("special.yml", {"kind": "compilation"}): set_setting("COMPILATION_LAST_DISPATCH", iso())
        except Exception as x: log(f"Compilation dispatch skipped: {scrub(x)}", "WARN")
        try:                                                    # PR 0: a Short that still waits for the film judge gets one job with ffmpeg (this machine has none)
            from whatifs import judgejob as JJ; JJ.start()
        except Exception as x: log(f"the judge's job was not started: {scrub(x)}", "WARN")
        try:                                                    # the sets (23 Dec 2026, cell SET_ON): one job for a set's next plan, script or long film
            from whatifs import setfilm as SF, ownshort as OWN; SF.start() or OWN.start()      # K97: an own Short only where no film's job was started
        except Exception as x: log(f"the sets' job was not started: {scrub(x)}", "WARN")
        try:                                                    # the bait clip of a finished long film, once, at an ET slot
            from whatifs import baitclip as BC28; BC28.tick()
        except Exception as x: log(f"the bait clip tick was skipped: {scrub(x)}", "WARN")
        try:                                                    # 29 Dec 2026: dare answers 7 days on and viewer what-if comments
            from whatifs import names as NM29; NM29.tick()
        except Exception as x: log(f"the names tick was skipped: {scrub(x)}", "WARN")
        try:                                                    # v11 (K158): the 48-hour breakout monitor (1 API unit per 50 videos)
            from whatifs import breakout as BRKM; BRKM.monitor()
        except Exception as x: log(f"breakout monitor skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 V2c-b: a winner's follow-up that is past its clock becomes a memo for the Shorts Studio
            from whatifs import ladder as LADW; LADW.watch()
        except Exception as x: log(f"follow-up watch skipped: {scrub(x)}", "WARN")
        try:                                                    # v12 V2c-b2: Publishing finishes what waits - a Short made while uploads were closed, a platform that failed, a thumbnail that waited for processing
            from whatifs import release as RELW; RELW.settle()
        except Exception as x: log(f"release settle skipped: {scrub(x)}", "WARN")
        try: from whatifs import outbook as OBW; OBW.settle()             # an order whose machine died while it waited gets its place in the books (24 Dec 2026)
        except Exception as x: log(f"the orders that are out were not settled: {scrub(x)}", "WARN")
        try: from whatifs import release as RELW; RELW.way_up_tell()      # ... and what YouTube has not taken for a day is told, once (24 Dec 2026)
        except Exception as x: log(f"the finished films that wait were not told: {scrub(x)}", "WARN")
        try:                                                    # v12 B-OWNER (PART 9, R18 (2)): the HD gate - a Short it took private goes public when YouTube shows it in HD or at its cap; a long video's time moves while it waits for HD; his window
            from whatifs import hdgate as HGT; HGT.tick()
        except Exception as x: log(f"HD gate skipped: {scrub(x)}", "WARN")
        try:                                                    # v11 (K164/K165): Monday money re-plan, weekly tool scout, month restore
            from whatifs import replan as RPL, scout as SCT; RPL.month_restore(); RPL.weekly(); SCT.weekly()
        except Exception as x: log(f"re-plan / tool scout skipped: {scrub(x)}", "WARN")
        try: from whatifs import monday as MONW; MONW.weekly()               # 1 Jan 2027: the next four films, chosen once a week out of what lies ready
        except Exception as x: log(f"Monday's choice skipped: {scrub(x)}", "WARN")
        try:                                                    # v11: month rollover (breakout fund) + month close records
            from whatifs import governor as GVR; GVR.rollover_month(); GVR.record_month_close(); GVR.split_tell()      # v12 V2d: once a month, when fewer Shorts fit the money than planned
        except Exception as x: log(f"month records skipped: {scrub(x)}", "WARN")
        try:                                                    # v10.3 (K153): the daily / weekly WhatsApp briefs with a chart
            from whatifs import digests as DGS; DGS.tick()
        except Exception as x: log(f"WhatsApp briefs skipped: {scrub(x)}", "WARN")
    except Exception as x: log(f"owner messages skipped: {scrub(x)}", "WARN")
    look_at_shown()                                             # looking comes after publishing: Publishing's own pass and the HD gate stand above
    REACH.tick()                                                # the helps for reach, after Publishing's own pass: hashtags, stories, second openings, one wake (never raises)
    try:                                                        # v12: the organisation's SLA watchdog (overdue memos climb the ladder) and the check for runs that never reported
        from whatifs.org import memos as MEMO, runner as ORGR, execute as EXE
        if ORGR.on(): MEMO.watchdog(); ORGR.audit(); EXE.engine_tick()          # the Execution Engine's pass: start, verify or roll back every change made by ticket
    except Exception as x: log(f"organisation watchdog skipped: {scrub(x)}", "WARN")
    try:                                                        # v10 (K140): key/plan expiry reminders (14 and 3 days before), once a day
        from whatifs import caretaker as CT
        if now_utc().hour >= 8 and S("EXPIRY_CHECK_DAY") != now_utc().strftime("%Y-%m-%d"):      # v12 B-OWNER (R22 (12)): at the FIRST tick at or after 08:00 UTC, once a UTC day
            CT.ensure_expiry_seed(); CT.expiry_check()
            from whatifs import steward as STWD; STWD.apply_planned()               # v10.1 (K150): announced model switches whose date has come
            set_setting("EXPIRY_CHECK_DAY", now_utc().strftime("%Y-%m-%d"))
    except Exception as x: log(f"expiry check skipped: {scrub(x)}", "WARN")
    clocks()
    try:                                                        # v10 (K136): the heads-up card 3 days before an occasion special (once)
        from whatifs import occasions as OC
        if now_utc().hour >= 9 and S("OCCASION_DAY") != now_utc().strftime("%Y-%m-%d"):         # v12 B-OWNER (R22 (12)): at the FIRST tick at or after 09:00 UTC, once a UTC day
            OC.heads_up(); set_setting("OCCASION_DAY", now_utc().strftime("%Y-%m-%d"))
    except Exception as x: log(f"occasion heads-up skipped: {scrub(x)}", "WARN")
    try:                                                        # v10 G4: one video's localizations per tick (never near a release)
        from whatifs import hours as HR, orchestra as OR
        if OR.heavy_allowed(what="localizations"): HR.tick()
    except Exception as x: log(f"localizations skipped: {scrub(x)}", "WARN")
    try:                                                        # 23 Dec 2026: a Short that became a hit gets its languages (nothing is translated before the first one)
        from whatifs import hours as HRH, orchestra as ORH
        if ORH.heavy_allowed(what="localizations"): HRH.hit_tick()
    except Exception as x: log(f"the hit's languages skipped: {scrub(x)}", "WARN")
    try:                                                        # 23 Dec 2026 (his item 1200): a film he put up by hand gets what is still empty on it, once (never while paused)
        from whatifs import wholefilm as WFH; WFH.hand()
    except Exception as x: log(f"a film put up by hand was not finished: {scrub(x)}", "WARN")
    try:                                                        # JOB 110 (1 Jan 2027): every post's one strict list, before its hour and at 2, 24 and 72 hours (never while paused)
        from whatifs import postlist as PLI; PLI.tick()
    except Exception as x: log(f"the post list was not read: {scrub(x)}", "WARN")
    try:                                                        # v12 F314: the language lane's reading - each Short's watch time by country, seven days on (once a UTC day, five Shorts at most)
        from whatifs import hours as HRW
        HRW.watch_tick()
    except Exception as x: log(f"language reading skipped: {scrub(x)}", "WARN")
    try:                                                        # PR10: the month's GitHub machine time - counted, its warnings, a held change of his started when room is back
        from whatifs import machine_time as MT; MT.each_tick()
    except Exception as x: log(f"machine time skipped: {scrub(x)}", "WARN")
    try:                                                        # PR11 G0a: a credit line he expects is asked about on its days (cell CLAUDE_CREDIT_PENDING); G6: a lost FIX click
        from whatifs.org import finance as FINA; FINA.arrivals(); fix_sweep()
    except Exception as x: log(f"pr11 tick steps skipped: {scrub(x)}", "WARN")
    from whatifs import unwatched as UNWE; UNWE.credit_end()      # C11 (24 Dec 2026): the free Claude credit's end is in the code; never raises
    try:                                                        # UPDATE 1 U18: the channel's own first comment under each new Short (never while paused)
        if S("SHORT_OWN_COMMENT_ON", bool): from whatifs import ladder as LADO; LADO.own_comment()
    except Exception as x: log(f"own comment skipped: {scrub(x)}", "WARN")
    try:                                                        # 27 Dec 2026: a new public film rewrites the marked link line of the films before it (never while paused)
        if S("NEXT_FILM_ON", bool): from whatifs import seo as SEON; SEON.link_next()
    except Exception as x: log(f"next film lines skipped: {scrub(x)}", "WARN")
    try:                                                        # 30 Dec 2026: a long film's thumbnail or captions that YouTube refused are asked again (never while paused)
        from whatifs import comicfilm as CFO; CFO.owed_tick()
    except Exception as x: log(f"what a long film is still owed was not looked at: {scrub(x)}", "WARN")
    try:                                                        # desk ruling S5: its own try - a fault of arrivals() or fix_sweep() never skips it
        if S("FIRST_COMMENT_ON", bool): from whatifs import ladder as LADC; LADC.first_comment()      # PR11 G5 (ships OFF; never while paused)
    except Exception as x: log(f"first comment skipped: {scrub(x)}", "WARN")
    try:                                                        # 23 Dec 2026 (ships OFF; never while paused)
        if S("SHORT_ANSWERS_ON", bool): from whatifs import community as COMA; COMA.answer_viewers()
    except Exception as x: log(f"answers to viewers skipped: {scrub(x)}", "WARN")
    try:                                                        # desk M1 (22 Dec 2026): every video measured for its whole life - only reads YouTube, in a pause too (above)
        from whatifs import lifetime as LIFE; LIFE.tick()
    except Exception as x: log(f"lifetime reading skipped: {scrub(x)}", "WARN")
    try:                                                        # 24 Dec 2026: a money cell that holds no sum is told him, in a pause too
        from whatifs import governor as GMC; GMC.tell_unreadable()
    except Exception as x: log(f"the money cells were not looked at: {scrub(x)}", "WARN")
    try:                                                        # 23 Dec 2026: the stories' cold start, right after the numbers it reads: what he is told of it (a story reads the rest itself)
        from whatifs import storycold as COLDS; COLDS.rest(); COLDS.tell(); COLDS.new_title()      # row 26: rest first (one card, not two); the last ships OFF
    except Exception as x: log(f"the stories' cold start was not told: {scrub(x)}", "WARN")
    try:                                                        # 23 Dec 2026: the channel page shows a new visitor our strongest film
        from whatifs import seo as SEOF; SEOF.channel_film()
    except Exception as x: log(f"the channel page was not looked at: {scrub(x)}", "WARN")
    try:                                                        # TINY NUMBERS: from when our own films count - written once, at the first tick after his first Resume
        from whatifs import lifetime as LIFE; LIFE.keep_from(now_utc())
    except Exception as x: log(f"the day our films count from was not written: {scrub(x)}", "WARN")
    try:                                                        # FOREVER 1 and row 24: running and nothing public for SILENCE_DAYS days = one urgent card with the reason, and a red job with what the steps above swallowed (so it stands after them)
        from whatifs import silence as SIL; SIL.tick()
    except Exception as x: log(f"the silence alarm skipped: {scrub(x)}", "WARN")
    # K74: Facebook comes after every YouTube step of the tick: a post there that fails or hangs can neither stop one nor make one run again
    try:                                                    # K65: the whole long film once on our Facebook page (22 hours after it went public), behind the public door; nothing in a pause
        from whatifs import release as REL65; REL65.fb_film(now_utc())
    except Exception as x: log(f"the Facebook film tick was skipped: {scrub(x)}", "WARN")
    try:                                                    # K74: its caption file, once Facebook has taken the film
        from whatifs import release as REL74; REL74.fb_film_captions(now_utc())
    except Exception as x: log(f"the Facebook film captions were skipped: {scrub(x)}", "WARN")
    money_screen_fresh()
    try:                                                        # v9.4b: the dashboard snapshot (no-op until Cloudflare is set up)
        from whatifs import dash as DS
        DS.publish()
    except Exception as x: log(f"dashboard snapshot skipped: {scrub(x)}", "WARN")
    from whatifs import storyshort as STY_V
    if not STY_V.on() and not S("VOICE") and not _designed_voices_ok():           # the older long videos only; v10.2 (#9): with the four designed voices passing Voice_Check, no narrator pick is needed
        t = parse_iso(S("VOICE_SAMPLES_AT"))
        if not t: return {"action": "waiting_for_voice_samples"}
        if now_utc() - t > dt.timedelta(hours=S("VOICE_WAIT_HOURS", float)):
            set_setting("VOICE", "A"); log("no voice picked in time - using A")
        else:
            return {"action": "waiting_for_voice_pick"}
    eps = store().rows("Episodes")
    _give_up_stuck(eps)
    try: recover_stuck(eps); clean_dead_checkpoints(eps)
    except Exception as x: log(f"housekeeping skipped: {scrub(x)}", "WARN")
    try: audit_nudge(eps)
    except Exception as x: log(f"audit reminder skipped: {scrub(x)}", "WARN")
    due = []
    for e in eps:
        if e.get("status") == "SCHEDULED":
            t = parse_iso(e.get("slot_et"))
            if t and now_utc() >= t + dt.timedelta(minutes=S("REEL1_DELAY_MIN", int)): due.append(("release1", e["episode_id"]))
    prod = _produce_slot(eps)
    if due:
        a = {"action": due[0][0], "episode": due[0][1]}
        if prod and prod != "busy": a["slot"] = prod          # a release never blocks production (both jobs run)
        return a
    if prod == "busy": return {"action": "busy"}
    if prod: return {"action": "produce", "slot": prod}
    return {"action": "idle"}

def _makeup_slots(eps):
    """ROLES B3 (item 636): the make-up slot of a long video this month lost (makeup.long_slots: on a day that is not a publishing day, while the
    month's money holds it); [] when off or on a failed read."""
    try:
        from whatifs import makeup as MU
        return MU.long_slots(eps)
    except Exception as e: log(f"make-up: no make-up slot ({scrub(e)[:100]})", "WARN"); return []

SLOT_MAKE_H = 6.0          # JOB 19 (2): a production job runs at most 340 minutes (pipeline.yml): a try started this close to its slot cannot be counted on to finish before it

class _NotStarted(Exception):
    """T12 of job 26: a dispatch the film judge's readiness stopped - logged by the dispatch's own except, nothing started."""


HELD_SETTLE_H = 6.0        # items 766, 768: a held long video is closed by itself this many hours after its slot (a clean stop's own rule, LONG L5)

def _settle_held(eps):
    """Items 766, 768 (his taps are optional; the pipeline settles its own matters): a long video held by its own checks (HOLD_QC), or one the film
    judge FAILED (held off YouTube's clock), whose slot passed HELD_SETTLE_H ago is closed as not passed - DROPPED: never uploaded or made public,
    nothing paid, its files kept; its place is a lost one of its month (makeup._lost), made again when the month's own doors allow it. Told once.
    A film with no verdict is left to the judge's sweep, a film of the launch pair to the pair's own clock."""
    from whatifs import publicdoor as DOOR
    pair = {str(S(c) or "").strip() for c in ("SALVO_FLAGSHIP", "SALVO_PART2")} - {""}
    for e in eps:
        ep = str(e.get("episode_id") or ""); t = parse_iso(e.get("slot_et")); s = e.get("status")
        if s not in ("HOLD_QC", DOOR.NO_VERDICT) or not ep or ep in pair or not t or now_utc() <= t + dt.timedelta(hours=HELD_SETTLE_H): continue
        if s == DOOR.NO_VERDICT and DOOR.verdict(ep)[0] != "fail": continue
        why = "its own checks" if s == "HOLD_QC" else "the film judge"
        store().update("Episodes", "episode_id", ep, {"status": "DROPPED", "notes": f"{e.get('notes') or ''} | closed by itself: {why} did not pass it; not posted".strip(" |"), "updated": iso()}); e["status"] = "DROPPED"
        log(f"{ep}: closed by itself - {why} did not pass it before its slot; not posted, its place is owed", "WARN", ep)
        try: NT.send("slot_skipped", f"{e.get('title') or ep} is not posted: {why} did not pass it. Its place is made again as soon as the month allows it. Nothing to do.",
                     episode=ep, dedupe_key=f"held_settled|{ep}")
        except Exception as x: log(f"the line about {ep} was not sent: {scrub(x)[:100]}", "WARN", ep)

def _produce_slot(eps):
    busy = [e for e in eps if e.get("status") in ("PLANNING", "VOICING", "VISUALS", "UPLOADED")]
    stale = [e for e in busy if (now_utc() - (parse_iso(e.get("updated")) or now_utc())).total_seconds() > 6 * 3600]
    for e in stale:
        lost_ = ""
        if e.get("yt_id"):
            kept_ = False
            try: PUB.yt_set_privacy(e["yt_id"], "private"); kept_ = True    # a half-finished upload must never publish on its own
            except Exception as x: log(f"could not make {e['yt_id']} private: {x}", "WARN")
            lost_ = " | lost_after_upload"                      # T5b (job 26, F56): a film that died after its upload is a lost place of its month (makeup._lost)
            NT.send("slot_skipped", f"{e.get('title') or e['episode_id']} stopped after its upload; {'it is kept private' if kept_ else 'it could not be made private'}; "
                    "its slot is made again this month if the money holds.", episode=e["episode_id"], dedupe_key=f"lost_after_upload|{e['episode_id']}")
        mv_ = " | moved=1" if "moved=1" in str(e.get("notes") or "") else ""      # LONG L2 (B2): a try cut by the clock keeps its count and its mark (never a free extra try)
        store().update("Episodes", "episode_id", e["episode_id"], {"status": "FAILED", "notes": _CK.set_attempts("timed out" + mv_ + lost_, _attempts(e)), "updated": iso()})
    for e in eps:                                               # LONG L5 (G2): a clean stop not resumed before its slot passed (6 h) takes the failed try's road
        t_ = parse_iso(e.get("slot_et"))                        # (adopted by the next slot, or the launch pair's own) - never RESUMING for ever
        if e.get("status") == "RESUMING" and t_ and now_utc() > t_ + dt.timedelta(hours=6):
            store().update("Episodes", "episode_id", e["episode_id"], {"status": "FAILED", "updated": iso()}); e["status"] = "FAILED"
    _settle_held(eps)
    if [e for e in busy if e not in stale]: return "busy"
    held = [e for e in eps if e.get("status") == "HOLD_QC"]
    if held and S("HOLD_BLOCK_AFTER", int) != 1:             # items 766, 768: his silence never stops the next video; only a 1 he sets himself does
        log(f"{len(held)} video(s) held by their own checks - the next slot goes ahead", "WARN")
        held = []
    if held:       # his strict rule (HOLD_BLOCK_AFTER 1): no new paid work until he clicks the fix link or drops it, or its slot passes. One reminder per day.
        last = parse_iso(S("HOLD_MAIL_AT"))
        if not last or now_utc() - last > dt.timedelta(days=1):
            from whatifs.episode import _fix_link
            NT.mail("contract_hold", "Reminder: a video is waiting for your fix click", screens=False, html="".join(f"<p>{e['episode_id']}: <a href='{_fix_link(e['episode_id'])}'>click to fix</a> (or tap Drop it on its card). New videos are paused until then.</p>" for e in held))
            set_setting("HOLD_MAIL_AT", iso())
        log(f"{len(held)} video(s) held by final QC - not starting a new episode", "WARN"); return None
    ok_a, why_a = audit_gate(eps)
    if not ok_a: log(f"upload gate: {why_a}", "WARN"); return None
    from whatifs import publicdoor as DOOR
    if not DOOR.may_start("long")[0]: return None             # T12 of job 26: no long video starts while the film judge cannot pass a film
    ok, why = G.can_start_episode()          # v8.1: the cap is checked BEFORE an episode row exists, so a full month never creates failed rows or half-paid videos
    if not ok:
        log(f"budget gate: not starting a new episode - {why}", "WARN")
        mk = now_utc().strftime("%Y-%m"); kind = G.start_reason(why)      # JOINB J8 (the desk's ruling): the money alarm for money only
        if kind == "money" and S("BUDGET_MAIL_MONTH") != mk:
            G.cap_reached_tell(why)      # hook (the tools join part B, W5): the alarm carries the budget card's one tap, never a trip to the Sheet
        elif kind == "other":                                                # his count met ('count') sends nothing: it is logged above
            NT.mail("pipeline_stop", "New videos not started", dedupe_key=f"pipeline_stop|start|{mk}|{hashlib.sha1(re.sub('[0-9,.]+', '#', str(why)).encode()).hexdigest()[:8]}",
                    html=f"<p>New videos are not started: {_html.escape(str(why)[:300], quote=False)}.</p><p>Videos already made still publish; new videos start again by themselves once this clears.</p>")
        return None
    try: ok_m, why_m = MT.room("produce")                       # PR10: a long video starts only when the month's machine time carries it and keeps the clock's share
    except Exception as x: ok_m, why_m = None, f"machine time could not be counted ({scrub(x)[:100]})"      # T5c (job 26, F64): a check that cannot count is no open gate
    if ok_m is False: log(f"machine time: not starting a new episode - {why_m}", "WARN"); MT.held("produce", why_m); return None
    taken = {e.get("slot_et") for e in eps if e.get("status") in ("SCHEDULED", "LIVE1", "LIVE", "HELD", "HOLD_QC", "SKIPPED", DOOR.NO_VERDICT)}      # v8.10: a skipped slot stays skipped
    taken |= {e.get("slot_et") for e in eps if e.get("status") == "FAILED" and e.get("yt_id")}      # AF-L2 (audit ruling 1b step 5): a FAILED row WITH a yt_id was uploaded - its slot is never made and paid twice
    from whatifs.org import salvo as SAL                        # v12 V4b (step 3a): the launch flagship carries its own margin against a slow clock (SALVO_AHEAD_H)
    if SAL.on():                                                # v12 V4b (step 4, R15 review 2b): a video that awaits its review, his hold or its privacy fix owns its slot (episode._TAKEN's waiting statuses)
        taken |= {e.get("slot_et") for e in eps if e.get("status") in ("AWAITING_APPROVAL", "HELD_BY_OWNER", "STUCK_PRIVATE")}
        pair = {str(S(c) or "").strip() for c in ("SALVO_FLAGSHIP", "SALVO_PART2")}      # R23 (1): an uploaded film of the pair is never made and paid twice; R24: after his KILL its slot is offered again
        taken |= {e.get("slot_et") for e in eps if e.get("episode_id") and e.get("episode_id") in pair and e.get("yt_id") and e.get("status") != "KILLED"}
    for slot in sorted(next_slots(4) + _makeup_slots(eps)):      # ROLES B3 (item 636): a long video lost this month (or carried into its first week) has its make-up slot
        s = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
        if s in taken: continue
        hours = (slot - now_utc()).total_seconds() / 3600
        tries = sum((_CK.counted(e) if hours >= SLOT_MAKE_H else _attempts(e)) for e in eps if e.get("slot_et") == s and e.get("status") == "FAILED")      # v8.2: a resumed attempt reuses its row, so attempts are counted, not rows; JOB 19 (2): a try an outside service failed is not counted while the slot can still be made
        if (hours <= S("PRODUCE_AHEAD_HOURS", float) or (SAL.flagship_due() and hours <= S("SALVO_AHEAD_H", float)) or SAL.owed(eps)) and tries < 2:      # v12 V4b (step 4): Part 2 starts in the first free tick after the flagship's upload
            from whatifs import ladder as LAD                   # v12 V2c-b: every topic starts as a Short - no promoted Short and no override = no long video (and no money)
            if not any(LAD.used_by(e.get("episode_id")) for e in eps if e.get("slot_et") == s and e.get("status") in ("FAILED", "RESUMING")) and not _EP_adopted(eps):      # a retry keeps the topic its first attempt took (LONG L2: and so does an adopted try)
                ok_l, why_l, _lrow = LAD.gate(salvo=True)          # v12 V4b (step 3a): the tick answers the gate's salvo branch
                if not ok_l:
                    log(f"ladder gate: no long video is started for {s} - {why_l}", "WARN"); LAD.refuse(s, why_l); return None
            if ok_m is None:                                    # T5c (job 26): the slot due now is not started; its SKIPPED row makes it a lost place (makeup.long_lost)
                log(f"{why_m} - the long video of {s} is not started", "WARN")
                store().append("Episodes", [{"episode_id": "EP" + now_utc().strftime("%Y%m%d%H%M"), "slot_et": s, "status": "SKIPPED", "notes": "machine time could not be counted", "updated": iso()}])
                return None
            return s
        if tries >= 2: continue
        break
    return None

def release(ep_id, which="release1"):
    """The long video's release step, once it is public: the channel comment on it (YouTube's API cannot pin a comment; pin it in Studio if you like),
    the carousel of a trial, status LIVE. v12 V2c-b2b: nothing else goes out with it - a long video makes no cut-down reels (the channel's short
    videos are the standalone Shorts, sent by whatifs/release.py)."""
    JOB["name"] = "release"; JOB["episode"] = ep_id
    st = store(); e = next(x for x in st.rows("Episodes") if x["episode_id"] == ep_id)
    if e.get("status") != "SCHEDULED": log(f"{which} skipped: status is {e.get('status')} (already done or closed)"); return
    if S("KILL_CHECK", bool) and str(e.get("kill", "")).upper().startswith("KILL"):
        if not _kill_sent(e): return      # never said as done when nothing was sent: he is told to do it in Studio
        st.update("Episodes", "episode_id", ep_id, {"status": "KILLED", "updated": iso()}); log("killed by owner"); return
    try: seen = PUB.yt_status(e["yt_id"])
    except Exception as x:                                       # JOB 19 (12, desk 8): YouTube's answer unreadable (an HTML error page) - the release waits, the tick goes on
        log(f"{which}: YouTube's answer about the video could not be read ({type(x).__name__}) - waiting", "WARN"); return
    if seen != "public":
        t = parse_iso(e.get("slot_et")); pa = parse_iso(e.get("public_at"))
        if t and pa and pa > t: t = pa                           # v12 B-OWNER (PART 9): counted from max(slot, public_at) - the HD gate's own wait is never an alarm
        if t and now_utc() > t + dt.timedelta(hours=S("PRIVATE_ALERT_HOURS", float)) and "private alert sent" not in str(e.get("notes", "")):
            NT.mail("uploads_private", "Video not public yet", dedupe_key=f"uploads_private|{ep_id}", html=f"<p>{repr(str(e.get('title'))) if e.get('title') else 'Your long video'} should be public by now but YouTube still shows it as private. "
                      "For the first videos this usually means the Google Cloud project still needs the YouTube API audit (the audit step of your setup papers). "
                      f"The release step waits; after {S('RELEASE_GIVEUP_HOURS')} hours it stops waiting so new videos are never blocked.</p>")      # FINISHED BY FABLE (CA3-17, R1-109): each video stuck on Private is its own incident
            st.update("Episodes", "episode_id", ep_id, {"notes": _note(e, "private alert sent")})
        log("long video not public yet - waiting", "WARN"); return
    audit_seen_public()
    PUB.seen_public(e["yt_id"], now_utc())                       # v12 V4b step 2: code sees the long video public - its render and script are on the ledger as public
    if (S("HD_GATE_ON", bool) or S("TWO_SCREENS_ON", bool)) and not e.get("hd_gate"):          # v12 B-OWNER (PART 9): the gate's receipt - "public N min after upload; HD yes" or "...; HD NO (the cap)"
        try:
            from whatifs import hdgate as HGR; st.update("Episodes", "episode_id", ep_id, {"hd_gate": HGR.long_line(e, PUB.yt_read(e["yt_id"]) or {}, now_utc())})
        except Exception as x: log(f"HD gate line skipped: {scrub(x)}", "WARN")
    rel = _fetch_release(ep_id, e.get("assets"))
    PUB.yt_comment(e["yt_id"], rel.get("pinned", ""))
    try:                                                    # v10.1 (K149): the Instagram 'Case Files' carousel goes out with the episode
        from whatifs import carousel as CAR; CAR.post(ep_id)
    except Exception as x: log(f"carousel post skipped: {scrub(x)}", "WARN")
    long_url = f"https://youtu.be/{e['yt_id']}"
    st.update("Episodes", "episode_id", ep_id, {"status": "LIVE", "updated": iso()})
    NT.close_key(f"uploads_private|{ep_id}", "the video is public now")      # FACE2 F5: the success point closes its own alarm ("Video not public yet")
    if not S("LAUNCH_DONE", bool):
        NT.mail("live", "We're live", f"<p>Your first video is live: <a href='{long_url}'>{long_url}</a></p><p>Nothing to do. The channel now runs on its own.</p>")
        set_setting("LAUNCH_DONE", "TRUE")
    flush_log()

def _fetch_release(ep_id, assets=None):
    d = os.path.join(WORK, ep_id); os.makedirs(d, exist_ok=True); path = os.path.join(d, "release.json")
    if not os.path.exists(path):
        ids = assets if isinstance(assets, dict) else json.loads(assets or "{}")
        for name, fid in ids.items():
            if name.startswith("_"): continue          # archive entries, not release files
            PUB.drive_download(fid, os.path.join(d, name))
    return json.load(open(path))

# ---------------- v8.9: change-ready email + one-click merge (for Claude Code and the Repair Bot) ----------------
def pr_ready():
    """Runs in the Checks workflow after Plan Guard, every unit test and the rehearsal passed on a pull request. Emails the owner a review link and a
    one-click merge link (a pre-filled 'MERGE #n' issue: pressing Submit runs the Merge workflow, owner-only). Never raises."""
    JOB["name"] = "prready"
    if not S("PR_MAIL_ON", bool): log("change-ready email switched off (PR_MAIL_ON)"); return None
    from urllib.parse import quote
    repo, n, title, url = env("GH_REPO"), env("PR_NUMBER"), env("PR_TITLE")[:120], env("PR_URL")
    if not (repo and n.isdigit()): log("not a pull request run - no email"); return None
    merge = f"https://github.com/{repo}/issues/new?title={quote('MERGE #' + n)}&body={quote('Press Submit new issue. The robot merges the change only if every check is still green.')}"
    html = (f"<p><b>A code change passed every check</b> (Plan Guard, all unit tests, the full offline rehearsal):<br>#{n} {title}</p>"
            f"<p><a href='{merge}'>Merge it: click, then press the green <b>Submit new issue</b></a></p><p><a href='{url}'>Review it on GitHub first</a> "
            "(the green Merge button there works too).</p><p>After the merge the next half-hourly run uses the new pipeline by itself. To drop the change, close the pull request.</p>"
            "<p>Merge merges it if every check is still green; Reject closes the pull request and the change is dropped.</p>")      # JOINB J8 (W-b): both buttons said
    try: NT.mail("build_ready", f"Change ready to merge: #{n}", html, buttons=[("Merge", f"MERGE #{n}"), ("Reject", f"REJECT #{n}")], default="it waits; it closes after 7 days", expires_h=168, dedupe_key=f"build|{n}"); return merge
    except Exception as x: log(f"change-ready email failed: {scrub(x)}", "WARN"); return None

# ---------------- trend scout (weekly) ----------------
def m_trends(rep):
    """v12 B10 (RULINGS_U3c 6) - what D2's run 'trends' reports about its own output, in RULINGS_U3b 2's form: of the four parts its caller reads
    (lines 484-488), how many came back as a list (an empty list is an answer) and how many did not. Never the count of trends: that is the world's."""
    rep = rep if isinstance(rep, dict) else {}; got = sum(1 for k in ("exploding", "rules_for_room", "rising_angles", "platform_changes") if isinstance(rep.get(k), list))
    return {"parts_missing": 4 - got, "parts_read_pct": round(25.0 * got, 1)}

def trend_scout():
    JOB["name"] = "trends"
    api = []
    try:   # weekly model refresh (K11: model names discovered live, never typed)
        m = discover_models(); set_setting("MODELS_REFRESHED_AT", iso()); log(f"models refreshed: {m}")
    except Exception as e: log(f"weekly model refresh failed: {e}", "WARN")
    from whatifs import drift as DR                              # v12 DRIFT S10 step 29: the drift book's weekly looks, OUTSIDE the Sunday test and after the model refresh (a Monday it misses is looked at by money_check's catch-up, RULINGS_U3n 2)
    try: DR.run("weekly")
    except Exception as e: log(f"drift run skipped: {scrub(e)[:120]}", "WARN"); DR.blind_all("weekly", e)
    from whatifs.models import learn_paused                      # his pause (22 Dec 2026: Rs 30.74 were paid here on 21 December, paused): the free looks above ran, nothing below is paid
    owed = str(S("TRENDS_OWED") or "").strip().upper() == "TRUE"
    if learn_paused("the week's look at the niche"):
        if not owed: set_setting("TRENDS_OWED", "TRUE")          # the first tick after his Resume starts this job once: the writers read its week for 13 days at most
        flush_log(); return {}
    if owed: set_setting("TRENDS_OWED", "")
    found, chart, outl, gtr, finds = [], [], [], [], []                      # UPDATE 1 U1: each source in its own list, so each gets its share of what the model sees; finds = the searched films' channels, for the watch's monthly renewal below
    if not FAKE:
        try:
            after = (now_utc() - dt.timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
            from whatifs import drift as DR
            for q in [x.strip() for x in str(S("SCOUT_QUERIES") or "").split("|") if x.strip()]:      # UPDATE 1 U3: the niche's own words, a cell
                if not DR.yt_allowed("search"): break      # v12 DRIFT S7 step 22: a research read is skipped, never an upload
                DR.yt_spend("search", None, "search")      # v12 DRIFT S7 step 21: counted one line before the request (the request text is not touched)
                r = requests.get("https://www.googleapis.com/youtube/v3/search", headers=gheaders(), params={"part": "snippet", "q": q, "type": "video",
                                 "order": "viewCount", "publishedAfter": after, "maxResults": 10, "relevanceLanguage": "en", "regionCode": "US", "videoDuration": "medium"}, timeout=30).json()      # 26 Dec 2026: long films (4 to 20 minutes)
                DR.yt_seen(r, "search")
                ids = ",".join(i["id"]["videoId"] for i in r.get("items", []))
                if ids:
                    v = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "snippet,statistics,contentDetails", "id": ids}, timeout=30).json()
                    for x in v.get("items", []):
                        found.append({"title": x["snippet"]["title"], "channel": x["snippet"]["channelTitle"], "views": x["statistics"].get("viewCount"),
                                      "len": x["contentDetails"]["duration"]})
                        finds.append({"channel_id": x["snippet"].get("channelId", ""), "title": x["snippet"]["title"], "views": int(x["statistics"].get("viewCount") or 0), "length_s": x["contentDetails"]["duration"]})
            from whatifs import storyshort as STY      # while every Short is a story the science chart teaches nothing: not read, not paid for (25 Dec 2026); the policy watch below stays
            ch = {} if STY.on() else requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "snippet,statistics", "chart": "mostPopular",
                              "regionCode": "US", "videoCategoryId": "28", "maxResults": 15}, timeout=30).json()
            for x in ch.get("items", []): chart.append({"chart": "US science top", "title": x["snippet"]["title"], "channel": x["snippet"]["channelTitle"], "views": x["statistics"].get("viewCount")})
            outl = _outliers()
        except Exception as e: log(f"youtube trend pull failed: {e}", "WARN")
        try:
            rss = requests.get("https://trends.google.com/trending/rss?geo=US", timeout=30).text
            gtr = [{"google_trends_us": re.findall(r"<title>([^<]+)</title>", rss)[1:20]}]
        except Exception as e: log(f"google trends failed: {e}", "WARN")
    small = []
    try:                                                         # UPDATE 1 U2 (c): this week's hits of the small channels (the daily watch's tab; no request here)
        if S("SMALL_WATCH_ON", bool):
            from whatifs import smallwatch as SW; small = SW.scout_items()
    except Exception as e: log(f"the small channels' hits were not read for the scout: {scrub(e)[:120]}", "WARN")
    try:                                                         # once a month the growing channels behind the finds that exist anyway join the daily watch (quota only, inside grow's own month stamp; its failure changes nothing here)
        from whatifs import smallwatch as SW
        SW.grow([dict(f, length_s=SW.dur_s(f["length_s"])) for f in finds] + [{"channel_id": str(o.get("channel_id") or ""), "title": str(o.get("title") or ""), "views": int(o.get("views") or 0), "length_s": SW.dur_s(o.get("len") or "")} for o in outl])
    except Exception as e: log(f"the small channels' list was not renewed: {scrub(e)[:120]}", "WARN")
    api = _scout_items([outl, small, chart, gtr, found])          # UPDATE 1 U1: the measured outliers first, then each source in turn - none falls past the cut
    rep = ask("research", P.fill(P.TRENDS, channels=", ".join(dict.fromkeys(str(o["channel"]) for o in outl if o.get("channel"))) or S("TREND_CHANNELS"), api=json.dumps(api)), "Research now. Return the JSON only.",      # their names where the read gave them: an id says nothing to a search
              search=True, fake_key="research", temperature=0.3)
    wk = now_utc().strftime("%G-W%V"); rows = []
    from whatifs import notdone as ND                            # UPDATE 1 U11: every technique filed carries its mark (by code): done by us / can do now / needs
    def _pat(x): p = x.get("patterns", {}); return list(p.values()) if isinstance(p, dict) else [p]
    for x in rep.get("exploding", [])[:12]: rows.append({"week": wk, "kind": "exploding", "item": x.get("title", ""), "detail": fit_json(x.get("patterns", {}), 900, tuple((x.get("patterns", {}) or {}).keys()) if isinstance(x.get("patterns", {}), dict) else ()), "source": x.get("channel", ""), "mark": ND.row_mark(_pat(x))})
    for x in rep.get("rules_for_room", [])[:8]: rows.append({"week": wk, "kind": "rule", "item": x, "detail": "", "source": "trend scout", "mark": ND.label(*ND.mark(x))})
    for x in rep.get("rising_angles", [])[:6]: rows.append({"week": wk, "kind": "angle", "item": x, "detail": "", "source": "trend scout", "mark": ND.CAN})
    crit = []
    for x in rep.get("platform_changes", [])[:8]:
        rows.append({"week": wk, "kind": "platform", "item": x.get("change", ""), "detail": x.get("severity", ""), "source": x.get("source", "")})
        if x.get("severity") == "critical" and _official(x.get("source", "")) and re.search(r"\b(ai|synthetic|inauthentic|mass[- ]produced|repetitive)\b", x.get("change", "").lower()) and "monet" in x.get("change", "").lower():
            crit.append(x)
    store().append("Trend_Brief", rows)
    try:                                                       # v8.10: technique observations from top niche videos (titles, descriptions, top comments)
        from whatifs import craft as CR
        CR.research_techniques()
    except Exception as x: log(f"technique research skipped: {scrub(x)}", "WARN")
    PB.ensure_seed(); PB.research()                          # v8.7: the proactive, evidence-graded playbook research (never raises, inside the cap)
    if crit:
        seen = [x for x in S("GUARDIAN_SEEN").split("|") if x and not x.startswith("untold@")]      # FINISHED BY FABLE (CA3-19, R1-113): the element is no sig
        def sig(x): return hashlib.md5(re.sub(r"[^a-z]", "", (x.get("change", "") + x.get("platform", "")).lower())[:160].encode()).hexdigest()[:10]
        new = [x for x in crit if sig(x) not in seen]
        if new:
            seen = (seen + [sig(x) for x in new])[-40:]
            set_setting("GUARDIAN_SEEN", "|".join(seen + ["untold@" + iso()]))                 # FINISHED BY FABLE (CA3-19, R1-113): marked, not yet told - past 45 minutes a paused tick tells him
            try: (guardian if S("GUARDIAN_AUTO_PAUSE", bool) else _ask_pause)(new); set_setting("GUARDIAN_SEEN", "|".join(seen))      # told: the element goes. AF-L7c (RULING_AUDIT_2 H3): by default he is ASKED - the model's word (a web page can plant it) never pauses by itself
            except Exception as x: log(f"the policy alarm did not go - the finding stays untold, a paused tick tells him: {scrub(x)[:120]}", "ERROR")
        else: log("policy items already acted on before - no new pause")
    flush_log(); return rep

SCOUT_ITEMS = 40             # the most items the weekly scout's model sees (as before: api[:40])

def _scout_items(groups, n=SCOUT_ITEMS):
    """UPDATE 1 U1: what the weekly scout's model sees - each source its share of the `n` items: one of each source in turn (the first of each, then the
    second of each ...), so the 8 channels' outliers, the small channels' hits, the US science chart and Google Trends are never cut off behind the
    40 search results (before: api[:40] with the searches first). A source with fewer items leaves its room to the others."""
    lists = [list(g) for g in groups if g]; out = []; i = 0
    while len(out) < n and any(i < len(g) for g in lists):
        for g in lists:
            if i < len(g) and len(out) < n: out.append(g[i])
        i += 1
    return out

def _official(src):
    """v8.3: the channel is paused only for a policy change reported by an official YouTube / Google page (a search headline alone could be planted by anyone).
    v8.7: the same strict test as the Playbook (playbook.is_official): any creator's youtube.com/watch link no longer counts as official."""
    if not S("GUARDIAN_NEEDS_OFFICIAL", bool): return True
    from whatifs.playbook import is_official
    return is_official(src)

def _outliers():
    """The three most viewed of each watched channel's newest 15 uploads, with their own counts: an order inside one channel, no ratio (23 Dec 2026)."""
    out, missing = [], []
    for h in [x.strip() for x in S("TREND_CHANNELS").split(",") if x.strip()][:10]:
        try:
            c = requests.get("https://www.googleapis.com/youtube/v3/channels", headers=gheaders(), params={"part": "contentDetails", ("id" if h.startswith("UC") else "forHandle"): h}, timeout=30).json()
            up = c["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
            pl = requests.get("https://www.googleapis.com/youtube/v3/playlistItems", headers=gheaders(), params={"part": "contentDetails", "playlistId": up, "maxResults": 15}, timeout=30).json()
            ids = ",".join(i["contentDetails"]["videoId"] for i in pl.get("items", []))
            v = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "snippet,statistics,contentDetails", "id": ids}, timeout=30).json().get("items", [])
            for x in sorted(v, key=lambda x: -int(x["statistics"].get("viewCount", 0)))[:3]:
                out.append({"channel": x["snippet"].get("channelTitle") or h, "channel_id": x["snippet"].get("channelId", ""), "title": x["snippet"]["title"], "views": int(x["statistics"].get("viewCount", 0)), "len": x["contentDetails"]["duration"]})
        except Exception as e: log(f"outlier scan {h} failed: {e}", "WARN"); missing.append(h)
    status("trend_channels", not missing, ("not found: " + ", ".join(missing)) if missing else "all watched channels found")
    return out

def _ask_pause(items):
    """AF-L7c (RULING_AUDIT_2 H3): GUARDIAN_AUTO_PAUSE FALSE (the default) - a reported AI-monetisation rule change is the research model's word (a planted
    page or title can make it cite a real official page), so nothing is paused: ONE alarm, shaped as the tick's card for a running channel, asks him; his
    "Pause 7 days" tap is caretaker._policy_answer's PAUSE (7 days, scheduled videos held). A raise here leaves the "untold@" mark: a tick tells him."""
    said = "; ".join(f"{_html.escape(str(i.get('change', ''))[:160], quote=False)} ({_html.escape(str(i.get('source', ''))[:160], quote=False)})" for i in items)
    return NT.send("policy", f"A possible YouTube rule change on AI content was reported: {said}. It is not confirmed. The channel is not paused: posts go on. "
                   "Tap Pause 7 days to hold them.", [("Pause 7 days", "PAUSE")], tier="now", urgent=True, default="posts go on", expires_h=24 * 7,
                   dedupe_key="policy|" + now_utc().strftime("%Y-%m-%d"))

def guardian(items):
    """Option B: pause only on a serious AI-monetisation rule change; auto-resume after 7 days.
    v12 B-OWNER (R22 (9)): caretaker's card goes FIRST and the mail follows as its COPY - one incident that keeps his "Resume now"; when the card could
    not be sent, the mail's own row IS the alarm and still carries "Resume now"."""
    until = (now_utc() + dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    set_setting("PAUSED_UNTIL", until)
    held = hold_scheduled("policy watch")
    log(f"guardian pause until {until}", "WARN")
    aid = ""
    try:                                                         # v10 (K140): Policy Rescue: one urgent card with the impact and the choices
        from whatifs import caretaker as CT; aid = CT.policy_rescue(items)
    except Exception as x: log(f"policy rescue card skipped: {scrub(x)}", "WARN")
    NT.mail("policy", "Paused for 7 days (policy watch)", screens=not aid, buttons=[("Resume now", "RESUME")], default="stays paused until the date in Settings",
            expires_h=24 * 7, dedupe_key="policy|" + now_utc().strftime("%Y-%m-%d"), html="<p>A possible change to AI-content monetisation rules was found:</p><ul>" +
              "".join(f"<li>{_html.escape(str(i.get('change')), quote=False)} ({_html.escape(str(i.get('source')), quote=False)})</li>" for i in items) +      # AF-L7c (M9): the model's words are text, never markup
              f"</ul><p>{held} already-scheduled video(s) were switched to private so they do not go out. "
              f"Publishing resumes by itself on {until[:10]} and held videos are re-scheduled. To resume now, tap 'Resume now' on this message in your dashboard or WhatsApp.</p>")

# ---------------- learning loop (daily) ----------------
def learn():
    JOB["name"] = "learn"; FAULTS.clear(); st = store()
    from whatifs import caretaker as _CTK; _CTK.guard_settings(st)
    try: st.ensure_tabs()                                       # v8.6: new tabs/columns appear by themselves (no manual Setup run needed)
    except Exception as x: log(f"could not refresh Sheet tabs: {scrub(x)}", "WARN")
    try: from whatifs import caretaker as CTK27; CTK27.auto_restore(st=st)      # the daily look at every page (the tick looks only at what it reads anyway)
    except Exception as x: log(f"lost tab check skipped: {scrub(x)[:160]}", "WARN")
    try: from whatifs import caretaker as CTK27; CTK27.copy_outside()           # P25: the newest weekly backup lies outside Google too
    except Exception as x: log(f"the copy outside Google skipped: {scrub(x)[:120]}", "WARN")
    _top_up(st)                                                 # v8.7: new strategies (rhythm, sound) and the playbook seed reach older Sheets by themselves
    try: v810_upgrade(st)
    except Exception as x: log(f"v8.10 top-up skipped: {scrub(x)}", "WARN")
    try: v931_upgrade(st)                                        # v9.3.1
    except Exception as x: log(f"v9.3.1 default flips skipped: {scrub(x)}", "WARN")
    try: v94a_upgrade(st)                                        # v9.4a: the ₹4,700 cap
    except Exception as x: log(f"v9.4a cap move skipped: {scrub(x)}", "WARN")
    try: v10_upgrade(st)                                         # v10: ₹5,000 (specials)
    except Exception as x: log(f"v10 cap move skipped: {scrub(x)}", "WARN")
    try: v101_upgrade(st)                                        # v10.1: verified models, still size, Shorts cap
    except Exception as x: log(f"v10.1 flips skipped: {scrub(x)}", "WARN")
    try: v102_upgrade(st)                                        # v10.2: Kling 3.0, 4 animated scenes
    except Exception as x: log(f"v10.2 flips skipped: {scrub(x)}", "WARN")
    try: v11_upgrade(st)                                         # v11: the owner's November allowance
    except Exception as x: log(f"v11 flips skipped: {scrub(x)}", "WARN")
    try: v12_upgrade(st)                                         # v12: the owner's cadence (4 long videos a month, weekly)
    except Exception as x: log(f"v12 flips skipped: {scrub(x)}", "WARN")
    try: v12b6a_upgrade(st)                                      # v12 B6a: the writers' playbook cap (the owner's limits fit again)
    except Exception as x: log(f"v12 B6a flips skipped: {scrub(x)}", "WARN")
    try: v12b6b_upgrade(st)                                      # v12 B6b: the Council's playbook cap (its limits fit)
    except Exception as x: log(f"v12 B6b flips skipped: {scrub(x)}", "WARN")
    try: v12v1_upgrade(st)                                       # v12 V1: the viewer's seat defaults (9:00 at most, the promise first)
    except Exception as x: log(f"v12 V1 flips skipped: {scrub(x)}", "WARN")
    try: v12v2c_upgrade(st)                                      # v12 V2c: a Short shows no character, so it no longer waits for the character masters
    except Exception as x: log(f"v12 V2c flips skipped: {scrub(x)}", "WARN")
    try: beat_upgrade(st)                                        # THE BEAT SHEET: a Short's first sentence may end at 3.6 s and has about ten words, once
    except Exception as x: log(f"the first sentence's move skipped: {scrub(x)}", "WARN")
    try: voice_upgrade(st)                                       # LASTING VOICES: the cells that name an ElevenLabs voice ending on 31 December 2026, once
    except Exception as x: log(f"the voices' move skipped: {scrub(x)}", "WARN")
    try: clipprice_upgrade(st)                                   # T24a of job 26: the hero clip row and the PRICE cells at fal's true price, once
    except Exception as x: log(f"clip price move skipped: {scrub(x)}", "WARN")
    try: ladderprice_upgrade(st)                                 # JOB 30 E5: the living HeyGen rung of his ladder at fal's true price (0.10 -> 0.175), once
    except Exception as x: log(f"the ladder price's move skipped: {scrub(x)}", "WARN")
    try: waprice_upgrade(st)                                     # WhatsApp's two prices at Meta's true rate (1.0 -> 0.14), once
    except Exception as x: log(f"the WhatsApp prices' move skipped: {scrub(x)}", "WARN")
    try: usdinr_upgrade(st)                                      # JOB 30 E4: a dollar at the rupees his card really pays (99 -> 117), once
    except Exception as x: log(f"the dollar rate's move skipped: {scrub(x)}", "WARN")
    try:                                                         # the open rows, row 14 (23 Dec 2026): what a dollar costs him today, from the bank's free file
        from whatifs import dollar as DOL; DOL.daily()
    except Exception as x: log(f"the day's dollar was not read: {scrub(x)}", "WARN")
    try: stillscap_upgrade(st)                                   # JOB 51: the stills proof's bound at its worst case at high detail (100 -> 70), once
    except Exception as x: log(f"the stills proof bound's move skipped: {scrub(x)}", "WARN")
    try: stillscap51_upgrade(st)                                 # JOB 52: then its bound with our plants looked at by Flash alone (70 -> 51), once
    except Exception as x: log(f"the stills proof bound's second move skipped: {scrub(x)}", "WARN")
    try: job56_upgrade(st)                                       # JOB 56: the 48-hour lines at YouTube's first test (100 -> 900, 1000 -> 1500), once
    except Exception as x: log(f"the 48-hour lines' move skipped: {scrub(x)}", "WARN")
    try: makeupfrom_upgrade(st)                                  # 23 Dec 2026: what December did not make is not laid on January ("" -> 2027-01), once
    except Exception as x: log(f"the make-up month's move skipped: {scrub(x)}", "WARN")
    try: rndtopics_upgrade(st)                                   # 23 Dec 2026: R&D's fifth standing topic where the cell holds the four of before, once
    except Exception as x: log(f"the standing topics' move skipped: {scrub(x)}", "WARN")
    try: localize_upgrade(st)                                    # 23 Dec 2026: Spanish, Portuguese and German first where the cell holds the old ranking, once
    except Exception as x: log(f"the languages' move skipped: {scrub(x)}", "WARN")
    try: noultra_upgrade(st)                                     # 25 Dec 2026 (item 1414): no plan of Rs 6,500 and no claim card of Google's credit on his Sheet, once
    except Exception as x: log(f"the dropped plan's move skipped: {scrub(x)}", "WARN")
    try: creditcard_upgrade(st)                                  # 26 Dec 2026: the claim card of Google's free credit has its day again where update 3 wrote "never", once
    except Exception as x: log(f"the credit card's date move skipped: {scrub(x)}", "WARN")
    try: v12drawn_upgrade(st)                                    # v12 DRAWN (P19): the talking cast off until DRAWN-b
    except Exception as x: log(f"v12 DRAWN flips skipped: {scrub(x)}", "WARN")
    try: v12drawnb_upgrade(st)                                   # v12 DRAWN-b (F-2): the talking cast on again - only his own lock, at its own shape
    except Exception as x: log(f"v12 DRAWN-b flips skipped: {scrub(x)}", "WARN")
    try: drift_upgrade(st)                                       # v12 DRIFT (review 7 (c)): the drift calls count as growth extras
    except Exception as x: log(f"v12 DRIFT flips skipped: {scrub(x)}", "WARN")
    try: m8_watch_upgrade(st)                                    # LIVE_AUDIT M8: four YouTube Help pages join the weekly page watch (after the drift move)
    except Exception as x: log(f"LIVE_AUDIT M8 move skipped: {scrub(x)}", "WARN")
    try: standards_move(st)                                      # the switch-on (29 Dec 2026): today's standard values over older ones, before the moves that ask STORY_ON
    except Exception as x: log(f"the standard values' move skipped: {scrub(x)}", "WARN")
    try: j3_short_formats(st)                                    # JOB 3: the Shorts are made in the formats of scenes from now on (once)
    except Exception as x: log(f"JOB 3 switch skipped: {scrub(x)}", "WARN")
    try: mix_c_move(st)                                          # THIRD PR T4: the decided mix A 42 / B 25 / C 33 reaches a Sheet whose JOB 3 move ran before C (once)
    except Exception as x: log(f"JOB 3 mix move skipped: {scrub(x)}", "WARN")
    try:
        from whatifs import looks as LK_; LK_.file_sheet()       # JOB 30 E6: the figure's sheet files itself from the sample run's record (while it is not set)
    except Exception as x: log(f"the look for the figure's sheet skipped: {type(x).__name__}", "WARN")
    try: stage1_form_d(st)                                       # STAGE 1 D1: the Shorts are made in form D from now on (once)
    except Exception as x: log(f"STAGE 1 form D move skipped: {scrub(x)}", "WARN")
    try: observatory_off_move(st)                                # 23 Dec 2026: the Observatory, which counts over several owners' channels, off on his Sheet (once)
    except Exception as x: log(f"the Observatory's off move skipped: {scrub(x)}", "WARN")
    try: update1_move(st)                                        # UPDATE 1: the small-channel watch's switch and list on his Sheet; the lab's search off the old words (once)
    except Exception as x: log(f"UPDATE 1 move skipped: {scrub(x)}", "WARN")
    try: niche_move(st)                                          # 26 Dec 2026: the weekly look's channels and search words to the long story niche, the old shelf to 0 (once)
    except Exception as x: log(f"the niche's move skipped: {scrub(x)}", "WARN")
    try: fundoff_move(st)                                        # 26 Dec 2026: the pocket held back for a hit's follow-ups closes, the month's money is the long films' (once)
    except Exception as x: log(f"the pocket's off move skipped: {scrub(x)}", "WARN")
    try:                                                         # UPDATE 1 U2: the small channels' watch - daily, paused or not, Rs 0 (about 2 YouTube quota units a channel)
        from whatifs import smallwatch as SWT; SWT.run()
    except Exception as x: log(f"the small channels' watch skipped: {scrub(x)}", "WARN")
    try:                                                         # K74: may our Page key post? Asked of Meta once a day here, the one daily job that holds the app's key; the tick only reads the answer
        from whatifs import release as REL74; REL74.fb_right_look()
    except Exception as x: log(f"the right to post on Facebook was not asked: {type(x).__name__}", "INFO")
    try:                                                         # K66: the wave board - daily, never in a pause; five searches, at most one small call, at most one idea a week
        from whatifs import wave as WAVE; WAVE.run()
    except Exception as x: log(f"the wave board skipped: {scrub(x)}", "WARN")
    try:                                                         # UPDATE 1 U5: cold start told once (at most once in 7 days); its row leaves when a Short passes the line
        from whatifs import coldstart as COLD; COLD.cold_tell()
    except Exception as x: log(f"cold start was not told: {scrub(x)}", "WARN")
    try:                                                         # the open rows, row 9 (23 Dec 2026): a card of before that asked him for more money leaves by itself
        from whatifs import makeup as MU; MU.close_old()
    except Exception as x: log(f"the old money card was not closed: {scrub(x)}", "WARN")
    try:                                                         # the open rows, row 11 (23 Dec 2026): YouTube's own record of our public films and of the channel - daily, paused or not, Rs 0
        from whatifs.org import risk as RISK; RISK.daily_look()
    except Exception as x: log(f"the look at our own films skipped: {scrub(x)}", "WARN")
    try:                                                         # the open rows, row 13 (23 Dec 2026): the Sheet's size once a month, and once a year the one mail about what only he can look at
        from whatifs import caretaker as CTK; CTK.sheet_room(); CTK.yearly_look()
    except Exception as x: log(f"the ends nobody sees were not looked at: {scrub(x)}", "WARN")
    try: n3_price_rows(st)                                       # JOB 2B N3: the two live Gemini ids get their price rows from Google's page
    except Exception as x: log(f"JOB 2B N3 move skipped: {scrub(x)}", "WARN")
    try: roles_b2_upgrade(st)                                    # ROLES B2 (item 636): the pre-mortem and the auditor step aside on his Sheet (once)
    except Exception as x: log(f"ROLES B2 move skipped: {scrub(x)}", "WARN")
    try:                                                         # ROLES B5 (item 639): the push's one card, its end on its date, his panel line
        from whatifs import push as PU; PU.daily()
    except Exception as x: log(f"push: its daily step skipped: {scrub(x)}", "WARN")
    try:                                                         # T27 of job 26: his one Rs 20,000 tap, sent once (in a pause too)
        from whatifs import allin as AI; AI.card()
    except Exception as x: log(f"the Rs 20,000 card was not sent: {scrub(x)}", "WARN")
    try:                                                         # ruling 9 (a): his Google credit's claim card, once, from January
        from whatifs.org import finance as FIN9; FIN9.google_card(); FIN9.month_card(); FIN9.google_proof_card()      # P1 B: ... and whether Google's own bill shows it, a month
    except Exception as x: log(f"the Google credit card was not sent: {scrub(x)}", "WARN")
    try:                                                         # row 29 (24 Dec 2026): the plan's turning points T5, T6 and T7, from the numbers the ticks have read
        from whatifs import turns as TURN; TURN.daily()
    except Exception as x: log(f"the plan's turning points were not read: {scrub(x)}", "WARN")
    try:                                                         # the drawn long films' cold start (JOB K15): the first shut door alone; it reads the Sheet only and works in a pause too
        from whatifs import longcold as LCOLD9; LCOLD9.read()
    except Exception as x: log(f"the long films' cold start was not read: {scrub(x)}", "WARN")
    try:
        from whatifs import daytwo as DT2
        if not paused(): DT2.read()
    except Exception as x: log(f"the day-two check was not read: {scrub(x)}", "WARN")
    try:                                                         # 1 Jan 2027: the wake list, never in a pause
        from whatifs import daytwo as DT3
        if not paused(): DT3.wake()
    except Exception as x: log(f"the wake list was not read: {scrub(x)}", "WARN")
    try:                                                         # 26 Dec 2026: the plan against the facts, one row a day a pair (tab Plan_Facts), never in a pause, Rs 0 of its own
        from whatifs import facts as FCT; FCT.daily()
    except Exception as x: log(f"the plan was not compared with the facts: {scrub(x)}", "WARN")
    try:
        from whatifs import lessons as LS; LS.teach_market()
    except Exception as x: log(f"lesson book: weekly market pair skipped: {scrub(x)[:120]}", "WARN")
    try:                                                         # Job 67 part 5: may the pipeline upload the films itself again (cell POST_BY_HAND_STATE), from YouTube's views by source
        from whatifs import handback as HB; HB.daily()
    except Exception as x: log(f"the way back to uploading by program was not read: {scrub(x)}", "WARN")
    try:                                                         # JOB K16: the same question for the long films (cell LONG_BY_HAND_STATE)
        from whatifs import handback as HB; HB.long_daily()
    except Exception as x: log(f"the way back to uploading the long films by program was not read: {scrub(x)}", "WARN")
    try: opt_upgrade(st)                                         # RUL-GJ J12-7: the optimizer's calls count as growth extras (after the drift flip: it moves the drift default)
    except Exception as x: log(f"v12 B8 14b flips skipped: {scrub(x)}", "WARN")
    try: replay_upgrade(st)                                      # FX-E2 (RVD_E LOW-3): the card replay's calls count as growth extras (after the optimizer flip: it moves the optimizer default)
    except Exception as x: log(f"v12 F309 replay flip skipped: {scrub(x)}", "WARN")
    try: v12v2cb_upgrade(st)                                     # v12 V2c-b: the Shorts cadence is set in weeks now (3 a week, 12 a month); the old cells are marked
    except Exception as x: log(f"v12 V2c-b move skipped: {scrub(x)}", "WARN")
    try: v12v2cb2_upgrade(st)                                    # v12 V2c-b2: 'made' is a field of a Short's record now; the Shorts an older job made get it once
    except Exception as x: log(f"v12 V2c-b2 move skipped: {scrub(x)}", "WARN")
    try: v12v2cb2b_upgrade(st)                                   # v12 V2c-b2b: no cut-down reels; the pilot Shorts and the special reels are paused; the dead cells are marked
    except Exception as x: log(f"v12 V2c-b2b move skipped: {scrub(x)}", "WARN")
    try: v12v2d_upgrade(st)                                      # v12 V2d: the hero clip model picked by value; the writing allowance without the cut-downs' call; the flat voice allowance retired
    except Exception as x: log(f"v12 V2d move skipped: {scrub(x)}", "WARN")
    try: v12v2db_upgrade(st)                                     # v12 V2d-b: the living model leaves the one licensed for research only
    except Exception as x: log(f"v12 V2d-b move skipped: {scrub(x)}", "WARN")
    try: retired_marks(st)                                       # TOOLS PART B TO4: a cell no code reads any more is marked RETIRED on his Sheet (HUMOUR_SHARE)
    except Exception as x: log(f"the retired cells were not marked: {scrub(x)}", "WARN")
    try: v12v2b_upgrade(st)                                      # v12 V2b: F3 joins the mix (the shares 60 / 20 / 20, his own values stay)
    except Exception as x: log(f"v12 V2b move skipped: {scrub(x)}", "WARN")
    try: v12v4_upgrade(st)                                      # v12 V4: the two spin-offs paused, the Max credit's old end date cleared (his own values stay)
    except Exception as x: log(f"v12 V4 one-time move skipped: {scrub(x)}", "WARN")
    try:
        from whatifs import craft as CRF; CRF.seed_techniques()       # v9.3.2: the owner's pre-judged technique cards, filed once
    except Exception as x: log(f"technique seeding skipped: {scrub(x)}", "WARN")
    try:
        from whatifs import sheets as SH; SH.auto_lock()            # v9.3.1 (L6): unanswered sheets lock by default
    except Exception as x: log(f"sheet default lock skipped: {scrub(x)}", "WARN")
    # v12 B5: the stale research brief is renewed by R&D's daily run (whatifs/org/rnd.py daily), which runs just before this job's learning part
    try:                                                        # v9: the jury outside the video (comment, tally, teacup finders, queue, Season, Experiments)
        from whatifs import community as CM
        for e9 in st.rows("Episodes"):
            t9 = parse_iso(e9.get("slot_et"))
            if not e9.get("yt_id") or not t9 or now_utc() < t9 or now_utc() - t9 > dt.timedelta(days=28): continue
            try: plan9 = json.loads(e9.get("draw_json") or "{}").get("show_plan") or {}
            except Exception: plan9 = {}
            if not plan9: continue
            CM.post_jury_comment(e9, plan9)
            tl9 = CM.process_comments(e9, plan9)
            try: CM.reply_ready(e9)                             # JOB 4 (c): a ready reply for the first comments - his optional one tap
            except Exception as x9: log(f"ready replies not offered: {scrub(x9)}", "WARN", e9.get("episode_id"))
            if tl9 is not None:
                try: cups9 = json.loads(e9.get("teacup_json") or "[]")
                except Exception: cups9 = []
                fn9 = CM.teacup_finders(CM.fetch_comments(e9["yt_id"]), cups9) if cups9 else []
                st.update_where("Season", {"episode_id": e9["episode_id"]}, {"jury_tally": json.dumps(tl9), "teacup_finders": ", ".join(fn9)})
            an9 = next((a for a in st.rows("Analytics") if a.get("episode_id") == e9["episode_id"]), None)
            if an9: CM.experiment_results(e9["episode_id"], e9["yt_id"], t9, an9)
        from whatifs import insights as INS                     # v9.1: viewers' 'what if' suggestions -> bench candidates; AI drafts (flagged, capped)
        INS.mine_comments(); INS.ai_drafts()
        CM.weekly_digest()
    except Exception as x: log(f"community step skipped: {scrub(x)}", "WARN")
    try:                                                        # v9: made-for-kids re-check during a video's first 7 days
        from whatifs import costguard as CG
        for e9 in st.rows("Episodes"):
            t9 = parse_iso(e9.get("slot_et"))
            if e9.get("yt_id") and t9 and now_utc() - t9 < dt.timedelta(days=7) and " True" not in str(e9.get("kids_check")):
                k9 = CG.kids_check(e9["yt_id"], e9["episode_id"])
                if k9 is not None: st.update("Episodes", "episode_id", e9["episode_id"], {"kids_check": f"{iso()} {k9}"})
        CG.kids_shorts()
    except Exception as x: log(f"made-for-kids re-check skipped: {scrub(x)}", "WARN")
    try:                                                        # v9: the character bible reaches older Sheets by itself (idempotent)
        from whatifs import show as SHOW
        SHOW.seed_characters(st)
    except Exception as x: log(f"character bible top-up skipped: {scrub(x)}", "WARN")
    try: from whatifs.org import runner as ORG10; ORG10.work("D5", "rescue", "", lambda b: pkg_rescue(), measure=m_rescue)      # v12 B10 (issue 13): the rescue is Packaging's run
    except Exception as x: log(f"packaging check skipped: {scrub(x)}", "WARN")
    try:                                                        # v10 (K141/K142): daily pilot measurements and the Outlier Lab (never near a release)
        from whatifs import brain as BRN; BRN.daily()           # v11 (K155): Shorts outcomes, both technique libraries, forecast scoring
        from whatifs import reach as RCH; RCH.daily()           # v11 (K162): impressions + CTR (Reporting API)
        from whatifs import pilots as PLT
        PLT.measure()                                          # v12 B5: the Outlier Lab and the search-demand scores run in R&D's daily run (whatifs/org/rnd.py)
    except Exception as x: log(f"pilots / Outlier Lab skipped: {scrub(x)}", "WARN")
    try:                                                        # 26 Dec 2026 (clickrules): by those numbers a long film's second cover is put on by itself
        from whatifs import clickrules as CKR
        if not paused(): CKR.after_posting()
    except Exception as x: log(f"the covers were not judged: {scrub(x)}", "WARN")
    try:                                                        # v12 V4 (the scoreboard, D10): one row a day of the Partner Program's own numbers
        from whatifs import scoreboard as SB; SB.keep(); SB.apply_now()
    except Exception as x: log(f"scoreboard reading skipped: {scrub(x)}", "WARN")
    try:                                                        # 22 Dec 2026: is his WhatsApp account in rupees? One free read a day, in a pause too (Meta: from 1 January 2027 others may not be delivered)
        from whatifs import wa as WA1; WA1.currency_watch()
    except Exception as x: log(f"the WhatsApp account's currency was not looked at: {scrub(x)}", "WARN")
    try:                                                        # 27 Dec 2026: daily so a claim is noticed within a day, before its 5-day dispute deadline
        from whatifs import ypp as YPPW; YPPW.claim_watch()
    except Exception as x: log(f"claim watch skipped: {scrub(x)[:120]}", "WARN")
    try:                                                        # v12: Knowledge Palace upkeep, then mirrors of the learning core (just updated above) and the show records
        from whatifs.org import palace as PAL; PAL.daily(st)
    except Exception as x: log(f"palace upkeep skipped: {scrub(x)}", "WARN")
    try:                                                        # v12 V4c step 12 (item 151 (4); CR-D12 R7): the monthly pre-mortem, in the daily learning job where nobody waits (half price by batch_due)
        from whatifs.org import risk as RK; RK.premortem(None, st)
    except Exception as x: log(f"pre-mortem skipped: {scrub(x)}", "WARN")
    try:                                                        # v12 V4c step 13 (item 151 (5)): the monthly independent audit (department A), in the daily learning job where nobody waits
        from whatifs.org import runner as ORG, audit as AUD; ORG.run("A", "audit", AUD.work, budget="org"); AUD.to_repair()      # 1 Jan 2027: a finding that names code goes to the Repair Bot by its own doors, never to a Council that rests
    except Exception as x: log(f"audit skipped: {scrub(x)}", "WARN")
    try:                                                        # v9.4a: weekly platform change-log watch + Visual Lab ideas (Rs 0), never near a release
        from whatifs import orchestra as OR                         # v12 DRIFT S9: facts_watch.run is the probe of book row W1 (drift.run("weekly"), any day heavy_allowed says yes)
        if OR.heavy_allowed(what="weekly watch") and now_utc().strftime("%a") in ("Sun",):
            # Job 67 part 8: each Sunday step stands alone - one that fails (no Claude money, a page that is down) writes one log line and the next is still done (the backup too)
            def alone(what, fn):
                try: fn()
                except Exception as x: log(f"{what} skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import visual_lab as VL; VL.register(); VL.suggest()
            except Exception as x: log(f"Visual Lab ideas skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import specials as SPX; SPX.record_views()       # v10: specials' 7-day engaged views feed the format weights
            except Exception as x: log(f"specials' views not read: {scrub(x)[:120]}", "WARN")
            try: from whatifs import shortslab as SL; SL.link_pack()            # v10 (G2): the weekly winners-only link card
            except Exception as x: log(f"link card skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import occasions as OCC; OCC.refresh_lunar_dates()  # v10 (K136): early December, next year's festival dates
            except Exception as x: log(f"festival dates not looked for: {scrub(x)[:120]}", "WARN")
            try: from whatifs import microscope as MSC; MSC.learn()                # v10 (K138): data rules from retention
            except Exception as x: log(f"retention rules not learned: {scrub(x)[:120]}", "WARN")
            try: from whatifs import caretaker as CTK; CTK.backup()               # v10 (K140): weekly Sheet backup
            except Exception as x: log(f"Sheet backup skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import caretaker as CTK; CTK.backup_proof()                                        # the newest backup read back once a month
            except Exception as x: log(f"backup proof skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import caretaker as CTK; CTK.archive_tabs()
            except Exception as x: log(f"tab archive skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import caretaker as CTK; CTK.advisor()                                           # the Advisor card
            except Exception as x: log(f"advisor card skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import viewers as VWR; VWR.collect()               # v10.1 (K147): viewer questions
            except Exception as x: log(f"viewer questions not collected: {scrub(x)[:120]}", "WARN")
            try: from whatifs import ypp as YPPW; YPPW.check()                   # v10.1 (K148): the 500-tier watch
            except Exception as x: log(f"500-tier watch skipped: {scrub(x)[:120]}", "WARN")
            try: from whatifs import steward as STWD; STWD.watch()               # v10.1 (K150): retirements and newer models (free)
            except Exception as x: log(f"model watch skipped: {scrub(x)[:120]}", "WARN")
            if not paused(): alone("model test", lambda: STWD.test_candidates())  # the automatic test costs money: never while PAUSED
            try: from whatifs import steward as STWD; STWD.scout_card(now_utc())                                      # MS1: the week's ONE scout card - free, so also while PAUSED (its own try)
            except Exception as x: log(f"scout card skipped: {scrub(x)[:120]}", "WARN")
            try: _learn_hour(now_utc())                                                  # PK2: the weekly hour writer (one hour, once in 7 days)
            except Exception as x: log(f"publish hour not learned: {scrub(x)[:120]}", "WARN")
    except Exception as x: log(f"weekly watch skipped: {scrub(x)}", "WARN")
    eps = [e for e in st.rows("Episodes") if e.get("status") in ("LIVE1", "LIVE") and e.get("yt_id")]
    old = st.rows("Analytics"); done = {a["episode_id"] for a in old}
    hist = [a for a in old if str(a.get("data_note") or "ok") == "ok" and GR._num(a.get("views")) is not None]
    rows = []
    for e in eps:
        t = parse_iso(e.get("slot_et"))
        if not t or e["episode_id"] in done or now_utc() - t < dt.timedelta(hours=72): continue
        dd = json.loads(e.get("draw_json") or "{}") if not isinstance(e.get("draw_json"), dict) else e["draw_json"]
        dur = dd.get("duration_sec") or dd.get("runtime_sec")
        m = _analytics(e["yt_id"], t, dur) if dur else _analytics(e["yt_id"], t)
        if not m or m.get("pending"):                           # v8.6: YouTube Analytics lags; missing data is retried, never invented
            if now_utc() - t > dt.timedelta(days=S("ANALYTICS_GIVEUP_DAYS", int)):
                rows.append({"episode_id": e["episode_id"], "yt_id": e["yt_id"], "pulled": iso(), "score": "", "diagnosis": "insufficient data",
                             "data_note": f"no data after {S('ANALYTICS_GIVEUP_DAYS', int)} days"})
            continue
        try: m.update(_shorts_stats(e, t))
        except Exception as x: log(f"Shorts stats skipped for {e['episode_id']}: {scrub(x)}", "WARN")
        if m.get("ctr_kind") != "real" and GR._num(m.get("views")) is not None:
            prev = [GR._num(a.get("views")) for a in (hist + rows)[-10:] if GR._num(a.get("views")) is not None]
            base = (sorted(prev)[len(prev) // 2] if prev else 0) or max(1.0, float(m["views"]))
            m["ctr"] = round(min(0.15, 0.05 * float(m["views"]) / base), 4); m["ctr_kind"] = "proxy: 72h views vs channel median"
        if m.get("ctr_kind") == "real" and GR._num(m.get("ctr")) and GR._num(m.get("avg_view_sec")):
            m["wtpi"] = round(float(m["ctr"]) * float(m["avg_view_sec"]), 3)      # v8.7: watch seconds per impression = what YouTube's own A/B test judges by
        sc = GR.dim_scores(m, hist + rows); score = GR.composite(sc)
        diag, les = GR.diagnose(dict(m, title=e.get("title"), episode_id=e["episode_id"]), hist + rows)
        m.update({"episode_id": e["episode_id"], "yt_id": e["yt_id"], "pulled": iso(), "score": "" if score is None else score,
                  "diagnosis": diag, "data_note": m.get("data_note") or "ok"}); rows.append(m)
        d = json.loads(e.get("draw_json") or "{}")
        swapped = str(_pkg(e).get("action", "")).startswith("swapped")
        if les: st.append("Lessons", [{"ts": iso(), "lesson": les, "evidence": f"{e['episode_id']} vs channel medians", "applies_to": GR.DIAG_ROUTE[diag]}])
        dl = GR.dip_lesson(m.get("curve"), d.get("beat_map"), d.get("duration_sec") or d.get("runtime_sec"), e.get("title") or e["episode_id"])      # v8.7: WHERE viewers left
        if dl: st.append("Lessons", [{"ts": iso(), "lesson": dl, "evidence": f"{e['episode_id']} retention curve", "applies_to": "holding"}])
        try:                                                     # v12 B8 step 11 (miss 311): the watching curve tied to script lines, once a video
            from whatifs.org import learning as LRN11
            LRN11.teach(e, m.get("curve"), d, st)
        except Exception as x: log(f"line marks skipped: {scrub(x)}", "WARN")
        try:                                                     # v9.1: the whole curve mapped to beats and shot types (report only)
            from whatifs import insights as INS
            try: sh91 = json.loads(e.get("shots_json") or "[]")
            except Exception: sh91 = []
            INS.file_retention(e["episode_id"], m.get("curve"), d.get("beat_map"), sh91, d.get("duration_sec") or d.get("runtime_sec"), m.get("views"), e.get("title") or "")
        except Exception as x: log(f"retention map skipped: {scrub(x)}", "WARN")
        try: PB.credit(d.get("playbook") or {}, sc, st)       # v8.7: trial rules are credited on their own metric (missing data is never credited)
        except Exception as x: log(f"playbook credit skipped: {scrub(x)}", "WARN")
        if m.get("from_shorts") is not None:
            st.append("Lessons", [{"ts": iso(), "lesson": shorts_lesson(e["episode_id"], m, d), "evidence": "YouTube Analytics (traffic source SHORTS)", "applies_to": "showrunner"}])
        _credit_strategies(st, strategy_credits(d, sc, swapped))      # v8.9.1: each (dimension, name) credited once per video, matched on BOTH columns
    if rows: st.append("Analytics", rows)
    try: ripe(st)                                               # v12 V4 (rule ARMS): the RIPE reading of a long video, once, ARM_RIPE_DAYS + 3 days after its slot
    except Exception as x: log(f"ripe readings skipped: {scrub(x)}", "WARN")
    try:                                                        # ROLES R1 (item 636): what our last videos did - the digest the creative runs read, after the day's readings above
        from whatifs.org import learning as LRNR; LRNR.results_refresh(st)
    except Exception as x: log(f"results digest skipped: {scrub(x)}", "WARN")
    try: _reaction_learning([r for r in rows if r.get("data_note") == "ok"])
    except Exception as x: log(f"reaction learning skipped: {scrub(x)}", "WARN")
    _evolve()
    try: PB.judge(st)
    except Exception as x: log(f"playbook judging skipped: {scrub(x)}", "WARN")
    try:                                                        # v8.10: premise scores meet real CTR / retention; the premise bank is renewed monthly
        from whatifs import premise as PR
        n = PR.attach_results()
        if n: log(f"premise scores: {n} chosen premise(s) now carry their CTR / retention")
        PR.regenerate_bank()
    except Exception as x: log(f"premise learning skipped: {scrub(x)}", "WARN")
    try:                                                        # v8.11: keep the Premise_Bench stocked (only when it is low and the month can pay for it)
        from whatifs import premise as PR
        PR.refill_bench()
    except Exception as x: log(f"premise bench refill skipped: {scrub(x)}", "WARN")
    try:                                                        # SEED (12 Dec): the 30 measured-pattern topics are added once (SEED_DONE), then judged by the bench's two blind judges
        from whatifs import seedbook as SEED; SEED.daily()
    except Exception as x: log(f"seed step skipped: {scrub(x)}", "WARN")
    try:                                                         # list 2, row 4 (23 Dec 2026): the topic judge that was never proven is proven once, when the film judge is ready - after the bench work, on a day with room
        from whatifs import topicroad as ROAD; ROAD.first_proof()
    except Exception as x: log(f"the topic judge's first proof skipped: {scrub(x)}", "WARN")
    from whatifs import badrule as BR1; BR1.steps_failed(FAULTS)      # 1 Jan 2027: a step that fails three days in a row turns this job red (learn.yml), with its case for the Repair Bot
    flush_log()

def v810_upgrade(st):
    """v8.10 (setup + daily learning): seed the Cast tab once, and refresh Settings notes that still describe the old ₹3,500 cap (values are never touched)."""
    from whatifs import cast as CAST
    CAST.ensure_seed(st)
    for r in st.rows("Settings"):
        k = r.get("key")
        if k in DEFAULTS and "3,500" in str(r.get("note") or "") and str(r.get("note")) != DEFAULTS[k][1]:
            try: st.update("Settings", "key", k, {"note": DEFAULTS[k][1]})
            except Exception: pass

V931_FLIPS = (("THUMB_APPROVAL_FIRST_N", "8", "9999"), ("PKG_ROTATE_ON", "TRUE", "FALSE"), ("PKG_RESCUE_HOURS", "36", "72"))      # decision 5 (2026-11-07)

def v94a_upgrade(st):
    """v9.4a (K124): ONE time, the cap cells move to the owner's ₹4,700 when they hold ₹4,500 or less (an owner value above that is never touched)."""
    if not S("V94A_FLIPS_ON", bool) or str(S("V94A_FLIPS_DONE") or "").strip(): return []
    from whatifs.governor import money_num
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = []
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"):
        if k in have and 0 < money_num(have[k]) <= 4500: set_setting(k, "4700"); done.append(k)
    set_setting("V94A_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"v9.4a: budget cap moved to Rs 4,700 ({', '.join(done)})")
    return done

def v931_upgrade(st):
    """v9.3.1: same owner-respecting one-time pattern as v93_upgrade (a cell changes only while it still holds the old default)."""
    if not S("V931_FLIPS_ON", bool) or str(S("V931_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip().upper() for r in st.rows("Settings")}
    done = []
    for k, old, new in V931_FLIPS:
        if k in have and have[k] == old.upper(): set_setting(k, new); done.append(k)
    set_setting("V931_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"v9.3.1 default flips applied once: {', '.join(done)}")
    return done

V101_FLIPS = (("FAL_HERO_MODEL", "fal-ai/kling-video/v2.1/standard/image-to-video", "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"),
              ("PRICE_KLING_USD", "0.25", "0.35"), ("STILL_W", "1632", "1872"), ("STILL_H", "918", "1056"),
              ("SHORTS_WEEKLY_CAP", "14", "10"))      # v12 B10: the HERO_STILL_SHORTS_ON pair went with the hero-still reel

def v101_upgrade(st):
    """v10.1: ONE time, cells still at the old default move to the verified 8 Nov 2026 values (owner-set values never touched)."""
    if not S("V101_FLIPS_ON", bool) or str(S("V101_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = []
    for k, old, new in V101_FLIPS:
        if k in have and have[k].upper() == old.upper(): set_setting(k, new); done.append(k)
    set_setting("V101_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"v10.1: settings moved to verified values ({', '.join(done)})")
    return done

V11_KEEP_FLIP = ("DRIVE_ARCHIVE_KEEP", "2", "12")
V111_FLIPS = (("REHOOK_MAX_GAP_SEC", "90", "75"),)          # v11.1: research - re-hook at most every 75 s (now a hard contract check)

# Owner decision 10 Nov 2026: the launch cadence is 4 long videos a month, one a week (Shorts and spin-offs carry the volume).
V12_FLIPS = (("STANDARD_MAX_LONG_PER_MONTH", "8", "4"), ("PUBLISH_DAYS", "Tue,Sat", "Sat"), ("VIDEOS_PER_MONTH_EST", "9", "4"))

def v12_upgrade(st):
    """ONE time: cells still at the old defaults move to the owner's cadence (4 long videos a month, weekly). A value the owner typed is never touched."""
    if str(S("V12_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = []
    for k, old, new in V12_FLIPS:
        if have.get(k) == old: set_setting(k, new); done.append(k)
    set_setting("V12_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12: launch cadence set (4 long videos a month, one a week): " + ", ".join(done))
    return done

# v12 B6a: the Palace now reaches the writers' MODEL prompts; at 1,800 tokens the writers' playbook left 4 of the owner's limits out (his inspiration,
# "cheap long videos break out too", the hard gates). Moved once, only where the cell is still empty (a value the owner typed is never touched).
V12B6A_FLIPS = (("PALACE_PLAYBOOK_TOKENS_BY_DEPT", "", '{"D4": 2400}'),)

def v12b6a_upgrade(st):
    """ONE time: the writers' playbook cap moves to 2,400 tokens where PALACE_PLAYBOOK_TOKENS_BY_DEPT is still empty. Never runs twice."""
    if str(S("V12B6A_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in V12B6A_FLIPS if k in have and have[k] == old]
    for k, old, new in V12B6A_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("V12B6A_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 B6a: the writers' playbook cap moved to 2,400 tokens (the owner's limits fit again)")
    return done

V12B6B_COUNCIL_CAP = 3000

def v12b6b_upgrade(st):
    """ONE time: the Council's playbook cap moves to 3,000 tokens where the cell names no cap for C (a cap he or a ticket typed for any department is kept).
    Never runs twice."""
    if str(S("V12B6B_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    try: caps = json.loads(have.get("PALACE_PLAYBOOK_TOKENS_BY_DEPT") or V12B6A_FLIPS[0][2])      # code review 1 (FIX-B6b-b, finding 15): an empty cell is B6a's writers' cap, never "no caps" (D4's 2,400 kept)
    except ValueError: caps = None
    if not isinstance(caps, dict):
        set_setting("V12B6B_FLIPS_DONE", iso() + " left: not JSON"); return []
    done = []
    if "C" not in caps: caps["C"] = V12B6B_COUNCIL_CAP; set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", json.dumps(caps)); done.append("C")
    set_setting("V12B6B_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 B6b: the Council's playbook cap moved to 3,000 tokens")
    return done

# v12 V1 (the viewer's seat): two defaults changed - a long video is at most 9:00 and the promise is the first picture. Moved once, only where the
# cell still holds the old default (a value the owner typed is never touched).
# v12 V2c (the Short as a product): a Short shows no character any more (one guide voice, the viewer's own eyes), so it must not wait for the
# character masters. Moved once, only where the cell still holds the old default (a value the owner typed is never touched).
V12V2C_FLIPS = (("SHORTS_NEED_MASTERS", "TRUE", "FALSE"),)

def v12v2c_upgrade(st):
    """ONE time: SHORTS_NEED_MASTERS TRUE -> FALSE where the cell still holds the old default. Never runs twice."""
    if str(S("V12V2C_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in V12V2C_FLIPS if have.get(k) == old]
    for k, old, new in V12V2C_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("V12V2C_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2c: a Short no longer waits for the character masters (it shows no character): " + ", ".join(done))
    return done

# THE BEAT SHEET (22 Dec 2026, the desk): the first sentence of a Short says the condition AND its answer - about ten words, over by second 3.6 (none of the six top Shorts
# watched ended it by 3). Moved once, only where the cell still holds the old default (a value the owner typed is never touched).
BEAT_FLIPS = (("SHORT_HOOK_BY_S", "3", "3.6"), ("SHORT_HOOK_WORDS_AIM", "8", "10"))

def beat_upgrade(st):
    """ONE time: a Short's first sentence may end at 3.6 s of the voice (3 before) and its writer is told about ten words (8 before), where the cell still holds the old default."""
    if str(S("BEAT_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in BEAT_FLIPS if have.get(k) in (old, old + ".0")]
    for k, old, new in BEAT_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("BEAT_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("THE BEAT SHEET: the first sentence of a Short may now end at 3.6 s of the voice (was 3) and its writer is told about ten words (was 8), as the top Shorts of the niche speak it: " + ", ".join(done))
    return done

# LASTING VOICES (22 Dec 2026): ElevenLabs ends its Default voices on 31 December 2026 (eleven.LASTING). (cell, its old default); the new value is the cell's own default.
VOICE_FLIPS = (("SHORT_VOICE_D", "voice_el_v4|George"), ("ELEVEN_VOICE_A", "Brian"), ("ELEVEN_VOICE_B", "Chris"), ("ELEVEN_VOICE_DIRECTOR", "George|Alice"), ("ELEVEN_VOICE_SKEPTIC", "Liam|Jessica"))

def voice_upgrade(st):
    """ONE time: each cell that still holds an old default - a voice that ends - moves to the lasting voice its default names now. A voice he typed is never touched."""
    if str(S("VOICE_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old in VOICE_FLIPS if have.get(k) == old]
    for k in done: set_setting(k, DEFAULTS[k][0])
    set_setting("VOICE_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("LASTING VOICES: ElevenLabs ends its old voices on 31 December 2026; these cells now name the lasting ones: " + ", ".join(f"{k} {DEFAULTS[k][0]}" for k in done))
    return done

CLIPPRICE_ID = "heygen/heygen-video/image-to-video"
CLIPPRICE_OLD = {"480p": 0.02, "768p": 0.02, "1080p": 0.06, "2k": 0.06}
CLIPPRICE_NEW = {"480p": 0.02, "768p": 0.035, "1080p": 0.075, "2k": 0.075}      # fal's page, read by the desk on 17 Dec 2026

def clipprice_upgrade(st):
    """T24a of job 26 (F76), ONE time: the hero clip row's usd_s in his CLIP_MODELS cell and the two PRICE cells move to fal's true price, only where they
    still hold the old figures (every other field and row kept). A row with other figures is left and told to the desk's log. Never runs twice."""
    if str(S("CLIPPRICE_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")) for r in st.rows("Settings")}
    done = []
    if "CLIP_MODELS" in have:
        try: rows = json.loads(have["CLIP_MODELS"])
        except Exception: rows = None
        hey = [r for r in rows if isinstance(r, dict) and r.get("id") == CLIPPRICE_ID] if isinstance(rows, list) else []
        if hey and hey[0].get("usd_s") == CLIPPRICE_OLD:
            hey[0]["usd_s"] = dict(CLIPPRICE_NEW); set_setting("CLIP_MODELS", json.dumps(rows)); done.append("CLIP_MODELS")
        elif hey: log(f"T24a: the {CLIPPRICE_ID} row of CLIP_MODELS holds other figures than the old ones ({json.dumps(hey[0].get('usd_s'))}): left as it is - read its page", "WARN")
    for k in ("PRICE_KLING_USD", "PRICE_LIVING_USD"):
        if have.get(k, "").strip() == "0.10": set_setting(k, "0.175"); done.append(k)
    set_setting("CLIPPRICE_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("T24a: the hero clip price moved to fal's true price: " + ", ".join(done))
    return done

LADDER_LIVING_OLD, LADDER_LIVING_NEW = 0.10, 0.175      # the living HeyGen rung of MODEL_LADDERS: 5 s at the old 768p figure, and at fal's true price (T24a: 5 x 0.035)

def ladderprice_upgrade(st):
    """JOB 30 E5, ONE time (the way T24a's clipprice_upgrade moves a cell): the living rung of the clip model CLIPPRICE_ID in his live MODEL_LADDERS
    cell moves from 0.10 to 0.175 - the Steward writes a rung's price into PRICE_LIVING_USD when it switches to it (steward.switch), so an old rung
    would count a living clip under fal's price again. Only where the rung still holds 0.10; every other rung and role kept. A rung with another
    figure UNDER the true price is left and named in ONE WARN line. Stamped; never runs twice."""
    if str(S("LADDERPRICE_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")) for r in st.rows("Settings")}
    done = []
    if "MODEL_LADDERS" in have:
        try: lad = json.loads(have["MODEL_LADDERS"])
        except Exception: lad = None
        rungs = [e for e in (lad.get("living") or []) if isinstance(e, dict) and e.get("id") == CLIPPRICE_ID] if isinstance(lad, dict) else []
        for e in rungs:
            try: v = float(e.get("usd"))
            except (TypeError, ValueError): v = None
            if v == LADDER_LIVING_OLD: e["usd"] = LADDER_LIVING_NEW; done.append("MODEL_LADDERS")
            elif v is None or v < LADDER_LIVING_NEW: log(f"JOB 30 E5: the living rung {CLIPPRICE_ID} of MODEL_LADDERS holds {e.get('usd')!r}, not the old {LADDER_LIVING_OLD:g} and under the true {LADDER_LIVING_NEW:g}: left as it is - read its page", "WARN")
        if done: set_setting("MODEL_LADDERS", json.dumps(lad))
    set_setting("LADDERPRICE_FLIPS_DONE", iso() + " " + (",".join(done[:1]) or "none"))
    if done: log(f"JOB 30 E5: the living rung of {CLIPPRICE_ID} is priced at fal's true price (USD {LADDER_LIVING_NEW:g} a 5 s clip, was {LADDER_LIVING_OLD:g})")
    return done[:1]

JOB56_FLIPS = (("COLD_VIEWS_48H", "100", "900"), ("WINNER_FLOOR_VIEWS", "1000", "1500"))      # (cell, old default, new default)

def job56_upgrade(st):
    """JOB 56 (22 Dec 2026), ONE time, the way v12v2c_upgrade moves a default: his live COLD_VIEWS_48H 100 -> 900 (under it a Short did not get YouTube's full
    first test) and WINNER_FLOOR_VIEWS 1000 -> 1500 (no paid follow-up on a Short that did not pass it), each only where the cell still holds the old default.
    A figure he typed is left as it is. Stamped (JOB56_FLIPS_DONE); never runs twice."""
    if str(S("JOB56_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in JOB56_FLIPS if have.get(k) == old]
    for k, old, new in JOB56_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("JOB56_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("JOB 56: the 48-hour lines moved to YouTube's first test: " + ", ".join(done))
    return done

def rndtopics_upgrade(st):
    """23 Dec 2026 (his item 1187), ONE time (as usdinr_upgrade moves a cell): his live RND_STANDING_TOPICS gains its fifth topic, what other creators find, only where the cell
    still holds exactly the four of before. A cell changed by hand is left. Stamped (RNDTOPICS_FLIPS_DONE); never runs twice."""
    if str(S("RNDTOPICS_FLIPS_DONE") or "").strip(): return []
    from whatifs.core import DEFAULTS
    new = DEFAULTS["RND_STANDING_TOPICS"][0]; have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = ["RND_STANDING_TOPICS"] if have.get("RND_STANDING_TOPICS") == new.rsplit(" | ", 1)[0] else []
    if done: set_setting("RND_STANDING_TOPICS", new)
    set_setting("RNDTOPICS_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("R&D asks a fifth question a month: what new ways other creators report, with their figures")
    return done

LOCALIZE_LANGS_OLD = ("es,pt,hi,de,fr,id", "hi,es,pt,de,fr,id")      # core.DEFAULTS["LOCALIZE_LANGS"] from 8 Nov and from 2 Dec 2026: the second never reached a Sheet that had its row

def localize_upgrade(st):
    """23 Dec 2026 (help desk 4), ONE time (as rndtopics_upgrade moves a cell): his live LOCALIZE_LANGS ranks Spanish, Portuguese and German first, only where the cell still holds
    exactly one of the old defaults. A list changed by hand is left. Stamped (LOCALIZE_FLIPS_DONE); never runs twice."""
    if str(S("LOCALIZE_FLIPS_DONE") or "").strip(): return []
    from whatifs.core import DEFAULTS
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; done = ["LOCALIZE_LANGS"] if have.get("LOCALIZE_LANGS") in LOCALIZE_LANGS_OLD else []
    if done: set_setting("LOCALIZE_LANGS", DEFAULTS["LOCALIZE_LANGS"][0])
    set_setting("LOCALIZE_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("titles are translated into Spanish, Portuguese and German first")
    return done

def noultra_upgrade(st):
    """25 Dec 2026 (he dropped Google AI Ultra, item 1414), ONE time (as localize_upgrade moves a cell): an entry in his live OWN_PLANS_INR becomes "2027-01=0".
    No money limit is touched. Stamped (NOULTRA_FLIPS_DONE); never runs twice."""
    if str(S("NOULTRA_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; done = []; was = have.get("OWN_PLANS_INR")
    if was and was != "2027-01=0":
        set_setting("OWN_PLANS_INR", "2027-01=0"); done.append("OWN_PLANS_INR")
        log(f"Google AI Ultra is dropped: OWN_PLANS_INR was {was}", public="the plan Google AI Ultra is dropped: OWN_PLANS_INR is set")
    set_setting("NOULTRA_FLIPS_DONE", iso() + " wrote " + (",".join(done) or "none"))
    return done

def creditcard_upgrade(st):
    """26 Dec 2026, ONE time: update 3 had written "never" (9999-01-01) into GOOGLE_CREDIT_CARD_FROM; the monthly credit is free without a plan, so the cell gets the default's day. Any other date stays.
    Stamped (CREDITCARD_FLIPS_DONE); never runs twice."""
    if str(S("CREDITCARD_FLIPS_DONE") or "").strip(): return []
    from whatifs.core import DEFAULTS
    done = ["GOOGLE_CREDIT_CARD_FROM"] if {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}.get("GOOGLE_CREDIT_CARD_FROM") == "9999-01-01" else []
    if done: set_setting("GOOGLE_CREDIT_CARD_FROM", DEFAULTS["GOOGLE_CREDIT_CARD_FROM"][0]); log("the claim card of Google's free credit may be sent: its date was 9999-01-01")
    set_setting("CREDITCARD_FLIPS_DONE", iso() + " wrote " + (",".join(done) or "none"))
    return done

MAKEUP_FROM_NEW = "2027-01"      # core.DEFAULTS["MAKEUP_FROM"]

def makeupfrom_upgrade(st):
    """23 Dec 2026 (the desk's ruling on his item 867), ONE time (as usdinr_upgrade moves a cell): his live MAKEUP_FROM moves from empty to 2027-01, only where the cell still
    holds the old default; and where the first look of January was taken under the old rule, what it carried in from December is put to 0 and the line that promised it
    is closed. A month typed there is left, with its carry. Stamped (MAKEUPFROM_FLIPS_DONE); never runs twice."""
    if str(S("MAKEUPFROM_FLIPS_DONE") or "").strip(): return []
    done = ["MAKEUP_FROM"] if {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}.get("MAKEUP_FROM") == "" else []
    if done: set_setting("MAKEUP_FROM", MAKEUP_FROM_NEW)
    from whatifs import makeup as MU, notify as NT
    was = MU.carried(MAKEUP_FROM_NEW)
    if any(was) and str(S("MAKEUP_FROM") or "").strip() == MAKEUP_FROM_NEW:
        set_setting("MAKEUP_CARRY", f"{MAKEUP_FROM_NEW}:0:0"); NT.close_key(f"carry|{MAKEUP_FROM_NEW}", "January makes its own count", prefix=True)
        log(f"make-up: January makes its own count; the {was[0]} Short(s) and {was[1]} long video(s) carried in from December are not laid on it")
    set_setting("MAKEUPFROM_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"make-up: MAKEUP_FROM moved from empty to {MAKEUP_FROM_NEW}: what December did not make is not laid on January")
    return done

USDINR_OLD = 99.0            # the figure a Sheet seeded before 18 Dec 2026 holds
USDINR_NEW = "117"           # core.DEFAULTS["USD_INR"]: Rs 99 times 1.18, India's GST on a foreign online service (the desk, 18 Dec 2026)

def usdinr_upgrade(st):
    """JOB 30 E4, ONE time (the way T24a's clipprice_upgrade moves a cell): his live USD_INR cell moves from 99 to 117 - the rupees his card really
    pays for a dollar - only where it still holds 99. Any other figure (one he typed) is left as it is and named in ONE WARN line. Stamped; never
    runs twice. A Sheet without the cell, or already at 117, is stamped without a word."""
    if str(S("USDINR_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")) for r in st.rows("Settings")}
    done = []
    if "USD_INR" in have:
        raw = have["USD_INR"].strip()
        try: v = float(raw)
        except ValueError: v = None
        if v == USDINR_OLD: set_setting("USD_INR", USDINR_NEW); done.append("USD_INR")
        elif v != float(USDINR_NEW): log(f"JOB 30 E4: the cell USD_INR holds {raw[:20]!r}, neither the old 99 nor the new {USDINR_NEW}: left as it is - a dollar is counted at that figure until it is changed", "WARN")
    set_setting("USDINR_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"JOB 30 E4: a dollar is counted at Rs {USDINR_NEW} from now on (was 99): what his card really pays, India's GST included")
    return done

WAPRICE_CELLS = ("PRICE_WA_UTILITY_INR", "PRICE_WA_SERVICE_INR")
WAPRICE_OLD, WAPRICE_NEW = 1.0, "0.14"      # the made-up rupee of the first build; core.DEFAULTS: Meta's Rs 0.115 with India's 18% GST

def waprice_upgrade(st):
    """22 Dec 2026, ONE time (as usdinr_upgrade moves a cell): his live WhatsApp prices move from the made-up 1.0 to Meta's true rate, only where a cell still holds 1
    as a number. Any other figure (one he typed) is left as it is and named in ONE WARN line. Stamped; never runs twice. A cell that is not there, or already at
    0.14, is passed without a word."""
    if str(S("WAPRICE_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; done, his = [], []
    for k in WAPRICE_CELLS:
        if k not in have: continue
        try: v = float(have[k])
        except ValueError: v = None
        if v == WAPRICE_OLD: set_setting(k, WAPRICE_NEW); done.append(k)
        elif v != float(WAPRICE_NEW): his.append(f"{k} {have[k][:20]!r}")
    set_setting("WAPRICE_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if his: log(f"WhatsApp's price: {', '.join(his)} is neither the old 1.0 nor Meta's {WAPRICE_NEW}: left as it is, his messages are counted at that figure", "WARN")
    if done: log(f"WhatsApp's price: a message is counted at Rs {WAPRICE_NEW} from now on (was 1.0): Meta's rate for India with GST ({', '.join(done)})")
    return done

STILLSCAP_OLD = 100.0         # JOB 45's STILLS_PROOF_MOST_INR (their films read at LOW)
STILLSCAP_NEW = "70"          # core.DEFAULTS["STILLS_PROOF_MOST_INR"]: JOB 51's worst case at HIGH detail, the scored films left out (Rs 69.76, rounded up)

def stillscap_upgrade(st):
    """JOB 51 (his ruling, 21 Dec), ONE time (as usdinr_upgrade moves a cell): his live STILLS_PROOF_MOST_INR moves from 100 to 70 - the stills proof's worst case
    at HIGH detail - only where it still holds 100. Any other figure (one he typed) is left as it is and named in ONE WARN line. Stamped; never runs twice. A Sheet
    without the cell, or already at 70, is stamped without a word. Called by setup, the daily upgrade AND stillsproof.calibrate itself, before it reads its bound."""
    if str(S("STILLSCAP_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")) for r in st.rows("Settings")}
    done = []
    if "STILLS_PROOF_MOST_INR" in have:
        raw = have["STILLS_PROOF_MOST_INR"].strip()
        try: v = float(raw)
        except ValueError: v = None
        if v == STILLSCAP_OLD: set_setting("STILLS_PROOF_MOST_INR", STILLSCAP_NEW); done.append("STILLS_PROOF_MOST_INR")
        elif v != float(STILLSCAP_NEW): log(f"JOB 51: the cell STILLS_PROOF_MOST_INR holds {raw[:20]!r}, neither the old 100 nor the new {STILLSCAP_NEW}: left as it is - the stills proof is bound at that figure until it is changed", "WARN")
    set_setting("STILLSCAP_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"JOB 51: the stills proof is bound at Rs {STILLSCAP_NEW} from now on (was 100): its worst case at high detail")
    return done

STILLSCAP51_OLD = 70.0        # JOB 51's STILLS_PROOF_MOST_INR (a plant look could fall back to Pro: Rs 30 the worst one more look)
STILLSCAP51_NEW = "51"        # core.DEFAULTS["STILLS_PROOF_MOST_INR"]: JOB 52's worst case, our plants looked at by Flash alone (Rs 50.67, rounded up)

def stillscap51_upgrade(st):
    """JOB 52 (his ruling, 21 Dec), ONE time, after stillscap_upgrade: his live STILLS_PROOF_MOST_INR moves from 70 to 51 - the stills proof's worst case once our
    plants are looked at by Flash alone (stillsproof.PLANT_ROLES) - only where it still holds 70. Any other figure (one he typed) is left as it is and named in ONE
    WARN line. Stamped (STILLSCAP51_DONE); never runs twice. Called by setup, the daily upgrade AND stillsproof.calibrate itself, before it reads its bound."""
    if str(S("STILLSCAP51_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")) for r in st.rows("Settings")}
    done = []
    if "STILLS_PROOF_MOST_INR" in have:
        raw = have["STILLS_PROOF_MOST_INR"].strip()
        try: v = float(raw)
        except ValueError: v = None
        if v == STILLSCAP51_OLD: set_setting("STILLS_PROOF_MOST_INR", STILLSCAP51_NEW); done.append("STILLS_PROOF_MOST_INR")
        elif v != float(STILLSCAP51_NEW): log(f"JOB 52: the cell STILLS_PROOF_MOST_INR holds {raw[:20]!r}, neither the old 70 nor the new {STILLSCAP51_NEW}: left as it is - the stills proof is bound at that figure until it is changed", "WARN")
    set_setting("STILLSCAP51_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"JOB 52: the stills proof is bound at Rs {STILLSCAP51_NEW} from now on (was 70): its worst case with our plants looked at by Flash alone")
    return done

# v12 DRIFT (review 7 (c)): the drift calls (Cost_Log roles drift_*) count as growth extras, so governor.extras_allowed sees them. Moved once, only where
# the cell still holds the old default (a value the owner typed is never touched).
DRIFT_FLIPS = (("GROWTH_ITEMS", "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement",
                "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift"),
               ("FACTS_WATCH_URLS", "https://developers.google.com/youtube/v3/revision_history,https://developers.google.com/youtube/analytics/revision_history,https://support.google.com/youtube/answer/72851,https://docs.claude.com/en/release-notes/api,https://ai.google.dev/gemini-api/docs/changelog,https://developers.cloudflare.com/workers/platform/limits/",
                "https://developers.google.com/youtube/v3/revision_history,https://developers.google.com/youtube/analytics/revision_history,https://support.google.com/youtube/answer/72851,https://docs.claude.com/en/release-notes/api,https://ai.google.dev/gemini-api/docs/changelog,https://developers.cloudflare.com/workers/platform/limits/,https://platform.claude.com/docs/en/about-claude/model-deprecations,https://ai.google.dev/gemini-api/docs/deprecations,https://developers.facebook.com/documentation/development/graph-api/changelog,https://fal.ai/docs/changelog"))      # S9 (rule 6): four pages join the watch - a written cell that still holds the old default gets them

# LIVE_AUDIT M8 (list 4, E): the YouTube Help pages of the monetisation policies join the weekly page watch (channel monetisation policies,
# 14328491, 12504220 and the Partner Programme's bar). Moved once, after the drift move, only where the cell still holds the default it left.
M8_PAGES = tuple(f"https://support.google.com/youtube/answer/{n}" for n in (1311392, 14328491, 12504220, 12843009))

def m8_watch_upgrade(st):
    """ONE time (LIVE_AUDIT M8): FACTS_WATCH_URLS gains M8_PAGES where the cell still holds the default the drift move left (a list he typed is
    never touched). Never runs twice."""
    if str(S("LIVE_AUDIT_M8_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = ["FACTS_WATCH_URLS"] if have.get("FACTS_WATCH_URLS") == DRIFT_FLIPS[1][2] else []
    if done: set_setting("FACTS_WATCH_URLS", DRIFT_FLIPS[1][2] + "," + ",".join(M8_PAGES))
    set_setting("LIVE_AUDIT_M8_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("LIVE_AUDIT M8: the weekly page watch now reads the four YouTube Help pages of the monetisation policies")
    return done

J3_TOLD = "From today your Shorts come in three shapes: 'If this happened to you', 'Your first day' and 'The whole story'. Nothing to do."      # REVIEW1 A6: what he is told of the move (PART B C: three shapes)
J3_MIX = {"A": 42, "B": 25, "C": 33}      # PART B C, THE DECIDED MIX (the desk, 12 Dec 2026, from the count of 1,168 small-channel Shorts): of every 12 Shorts A 5, B 3, C 4 (of 22: 9 / 6 / 7)

def standards_move(st):
    """ONE time for each new standard (its done cell STANDARDS_DONE keeps which): a cell of cellmoves.OLD_STANDARDS that still holds exactly an older
    standard value of ours gets today's. Any other value stays, and so does an old one typed back after the move. Returns the cells written."""
    from whatifs import cellmoves as CM
    try: done = json.loads(str(S("STANDARDS_DONE") or "{}"))
    except ValueError: done = {}
    done = done if isinstance(done, dict) else {}
    todo = {k: CM.sign(DEFAULTS[k][0]) for k in CM.OLD_STANDARDS if done.get(k) != CM.sign(DEFAULTS[k][0])}
    if not todo: return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    wrote = [k for k in todo if k in have and any(CM.same(have[k], old) for old in CM.OLD_STANDARDS[k])]
    for k in wrote: set_setting(k, DEFAULTS[k][0])
    set_setting("STANDARDS_DONE", json.dumps(dict(done, **todo), separators=(",", ":")))
    if wrote: log("today's standard values written over older ones on the Sheet: " + ", ".join(wrote))
    return wrote

def j3_short_formats(st):
    """ONE time (JOB 3, NOTES/STEP1_WHAT_WINS/DECISION.md; the desk's call under item 605): from here on the Shorts are made in the formats of scenes -
    SHORT_SHARE_A, _B and _C to the decided mix J3_MIX (PART B C: 42 / 25 / 33, which formats.short_pick's fair count turns into 5 / 3 / 4 of every 12
    Shorts; whole stories only as the month's money carries them, rule h10), SHORT_SHARE_S1/S2/S3 to 0 (S1, S2 and S3 stay in the code behind their
    cells). Never runs twice: a share moved after it (by the strategy or by hand) stays. The shares it found are kept in its DONE cell."""
    if str(S("JOB3_SHORTS_DONE") or "").strip(): return []
    from whatifs import storyshort as STY
    if STY.on(): set_setting("JOB3_SHORTS_DONE", iso() + " none: every Short is a story"); return []      # B13 (25 Dec 2026): a new or restored Sheet never goes back to the older forms, nor tells him so
    was = ",".join(f"{k[len('SHORT_SHARE_'):]}={S(k)}" for k in ("SHORT_SHARE_S1", "SHORT_SHARE_S2", "SHORT_SHARE_S3"))
    set_setting("SHORT_SHARE_S1", "0"); set_setting("SHORT_SHARE_S2", "0"); set_setting("SHORT_SHARE_S3", "0"); set_setting("SHORT_SHARE_D", "0")      # D ships 100 since 25 Dec 2026; on the older road it waits for its sheet (stage1_form_d)
    for k, v in J3_MIX.items(): set_setting("SHORT_SHARE_" + k, str(v))
    set_setting("JOB3_SHORTS_DONE", iso() + " was " + was)
    log("JOB 3: the Shorts are made in formats A, B and C (" + " / ".join(f"{k} {v}" for k, v in J3_MIX.items()) + ") from now on (" + was + " before)")
    try:      # REVIEW1 A6: one Decided row (the two screens; TWO_SCREENS_ON FALSE = the log line only, as before); it leaves by itself after INFORM_KEEP_H
        if S("TWO_SCREENS_ON", bool): NT.send("strategy", J3_TOLD, tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key="strategy|job3_short_formats")
    except Exception as e: log(f"JOB 3: the Decided row was not written: {scrub(e)[:120]}", "WARN")
    return ["SHORT_SHARE_" + k for k in J3_MIX]

J3_LEFT = {"A": 50, "B": 50, "C": 0, "S1": 0, "S2": 0, "S3": 0}      # THIRD PR T4: the shares the JOB 3 move left before format C existed (his live Sheet)

def mix_c_move(st):
    """ONE time (THIRD PR T4, C-f), with its own done cell MIX_C_DONE: the decided mix J3_MIX reaches a Sheet whose JOB 3 move already ran before
    format C existed (his live Sheet: JOB3_SHORTS_DONE set, the shares A 50 / B 50) - written only while the shares stand exactly as that move left
    them (J3_LEFT); a share he or the learner moved since is never overwritten (the done cell keeps what it found). On a Sheet whose JOB 3 move ran
    with the mix (j3_short_formats), nothing to write. Waits while the JOB 3 move has not run. Never runs twice. Returns the cells written."""
    if str(S("MIX_C_DONE") or "").strip() or not str(S("JOB3_SHORTS_DONE") or "").strip(): return []
    now = {k: S("SHORT_SHARE_" + k, int) for k in J3_LEFT}; found = ",".join(f"{k}={v}" for k, v in now.items())
    if now == dict(J3_LEFT, **J3_MIX):
        set_setting("MIX_C_DONE", iso() + " the mix was already there"); return []
    if now != J3_LEFT:
        set_setting("MIX_C_DONE", iso() + " kept " + found); log(f"JOB 3 mix: the Shorts' shares were moved after the JOB 3 move ({found}) - kept, not overwritten"); return []
    for k, v in J3_MIX.items(): set_setting("SHORT_SHARE_" + k, str(v))
    set_setting("MIX_C_DONE", iso() + " was " + found)
    log("JOB 3 mix: the Shorts are made in formats A, B and C (" + " / ".join(f"{k} {v}" for k, v in J3_MIX.items()) + ") from now on (A 50 / B 50 before)")
    try:      # as the JOB 3 move: one Decided row on the two screens, leaving by itself after INFORM_KEEP_H
        if S("TWO_SCREENS_ON", bool): NT.send("strategy", J3_TOLD, tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key="strategy|mix_c_move")
    except Exception as e: log(f"JOB 3 mix: the Decided row was not written: {scrub(e)[:120]}", "WARN")
    return ["SHORT_SHARE_" + k for k in J3_MIX]

STAGE1_SHARES = {"S1": 0, "S2": 0, "S3": 0, "A": 0, "B": 0, "C": 0, "D": 100}      # STAGE 1 D1: from the first tick of stage 1 every Short is form D

def stage1_form_d(st):
    """ONE time (STAGE 1 D1, DUET/STAGE1/PLAN.md; its own done cell STAGE1_D_DONE): form D takes every Short - SHORT_SHARE_D 100, every other share 0 (their
    formats stay in the code behind their cells). Waits while its switch STAGE1_FORM_D_ON is FALSE, and while form D cannot be made with the cells as
    they are (looks.ready: the figure's sheet not filed, a pick's cell unreadable) - the forms that can be made keep being made, and the log says why.
    The shares it found are kept in the done cell. Never runs twice: a share moved after it (by the strategy or by hand) stays. Returns the cells written."""
    if not S("STAGE1_FORM_D_ON", bool) or str(S("STAGE1_D_DONE") or "").strip(): return []
    from whatifs import looks as LK, storyshort as STY
    why = "" if STY.on() else LK.ready()                         # B13 (25 Dec 2026): a story is a form-D Short and needs no sheet of the older figure
    if why:
        if str(S("STAGE1_D_WAIT") or "").strip() != why:         # JOB 30 E10: a reason is SAID once (its cell), not at every setup and every tick; another reason is said again
            set_setting("STAGE1_D_WAIT", why); log(f"STAGE 1: the move to form D waits - form D cannot be made yet ({why}); the Shorts keep their forms", "WARN")
        return []
    was = ",".join(f"{k}={S('SHORT_SHARE_' + k)}" for k in STAGE1_SHARES)
    for k, v in STAGE1_SHARES.items(): set_setting("SHORT_SHARE_" + k, str(v))
    set_setting("STAGE1_D_DONE", iso() + " was " + was)
    if str(S("STAGE1_D_WAIT") or "").strip(): set_setting("STAGE1_D_WAIT", "")
    log("STAGE 1: the Shorts are made in form D from now on (" + was + " before)")
    return ["SHORT_SHARE_" + k for k in STAGE1_SHARES]

UPDATE1_CELLS = ("SMALL_WATCH_ON", "SMALL_WATCH_LIST")      # UPDATE 1 U2: the watch's switch and list, put on his Sheet as rows of their own
UPDATE1_FLIPS = (("OUTLIER_LAB_QUERY", ("what if",)), ("SHORT_BED_UNDER_DB", ("14", "14.0")), ("SHORT_VOICE_BY_S", ("1.0", "1")))      # UPDATE 1 U3, U13, U16: moved only while left at the old default


def observatory_off_move(st):
    """ONE time (23 Dec 2026, its own done cell OBS_OFF_DONE): OBSERVATORY_ON FALSE on his Sheet, where the move of STAGE 1B had set it TRUE. The Observatory
    counts traits over the films of many owners' channels, which YouTube's Developer Policies do not allow (III.E.2, III.E.4.h). Its watch list, its pairs and
    their 21-day purge stay. Never runs twice: a cell changed after it stays. Returns the cells written."""
    if str(S("OBS_OFF_DONE") or "").strip(): return []
    was = next((str(r.get("value", "")).strip().upper() for r in st.rows("Settings") if r.get("key") == "OBSERVATORY_ON"), ""); done = []
    if was == "TRUE": set_setting("OBSERVATORY_ON", "FALSE"); done.append("OBSERVATORY_ON"); log("the Observatory is off: it counted over several owners' channels, which YouTube's Developer Policies do not allow")
    set_setting("OBS_OFF_DONE", iso() + " was " + (was or "no row"))
    return done

def update1_move(st):
    """ONE time (UPDATE 1, its own done cell UPDATE1_DONE), in the manner of mix_c_move: the small-channel watch's switch and list reach his Sheet as
    rows of their own, at their shipped values (a key his Sheet lacks is read at its default; written so he sees them and can add a channel) - a row he
    already has is never overwritten; and OUTLIER_LAB_QUERY (the niche's words), SHORT_BED_UNDER_DB (14 -> 17) and SHORT_VOICE_BY_S (1.0 -> 0.4) move
    only while they still hold the old default (a value he typed stays). The done cell keeps what it found. Never runs twice. Returns the cells written."""
    if str(S("UPDATE1_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; done = []
    for k in UPDATE1_CELLS:
        if k not in have: set_setting(k, DEFAULTS[k][0]); done.append(k)
    for k, olds in UPDATE1_FLIPS:
        if have.get(k) in olds: set_setting(k, DEFAULTS[k][0]); done.append(k)
    kept = [f"{k}={have[k]}" for k in UPDATE1_CELLS + tuple(k for k, _o in UPDATE1_FLIPS) if k in have and k not in done]
    set_setting("UPDATE1_DONE", iso() + " wrote " + (",".join(done) or "none") + ("; kept " + ",".join(kept) if kept else ""))
    if done: log("UPDATE 1: " + ", ".join(done) + " written on the Sheet (the small channels' watch: its switch and its list; the lab's search; the Shorts' bed and first word)")
    return done

NICHE_FLIPS = (      # 26 Dec 2026: the cells that still hold a value of the closed plan, moved once and only while they hold what shipped
    ("TREND_CHANNELS", ("@MolliKroni3D,@theinsidehow,@sixequalsthree,@MedExplained3,@zackdfilms,@blipstory,@stickadoxy,@IF_Thinkable,@CuriousWhatWouldHappen,@KekLolFilms",
                        "@WhatIfScienceShow,@kurzgesagt,@veritasium,@Vsauce,@RealLifeLore,@TheInfographicsShow,@zackdfilms,@MrBeast")),
    ("RESEARCH_YT_QUERIES", ("what if|what would happen if|science explained",)),
    ("SCOUT_QUERIES", ("what if you|what if your|what if earth|what if the|if you ever|what to do if|how to survive", "what if you|what if your|what if earth|what if the")),
    ("STORY_AHEAD_N", ("30", "45")))

def fundoff_move(st):
    """ONE time (26 Dec 2026, its own done cell FUND_OFF_DONE): the pocket held back for a hit's follow-ups closes (BREAKOUT_FUND_ON TRUE -> FALSE), so the month's money is the long films'. No limit is touched; any
    other value stays. Returns the cells written."""
    if str(S("FUND_OFF_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = ["BREAKOUT_FUND_ON"] if have.get("BREAKOUT_FUND_ON", "").upper() == "TRUE" else []
    if done: set_setting("BREAKOUT_FUND_ON", "FALSE"); log("long films first: the pocket held back for a hit's follow-ups is closed (BREAKOUT_FUND_ON)")
    set_setting("FUND_OFF_DONE", iso() + " wrote " + (",".join(done) or "none"))
    return done

def niche_move(st):
    """ONE time (26 Dec 2026, its own done cell NICHE_MOVE_DONE): the weekly look and the searches reach the long what-if story niche, and the shelf of the old 3D Short stories goes to 0. A value somebody typed
    stays; no money cell. Returns the cells written."""
    if str(S("NICHE_MOVE_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, olds in NICHE_FLIPS if have.get(k) in olds]
    for k in done: set_setting(k, DEFAULTS[k][0])
    set_setting("NICHE_MOVE_DONE", iso() + " wrote " + (",".join(done) or "none"))
    if done: log("the long story niche: " + ", ".join(done) + " written on the Sheet")
    return done

DEC_BILL = {"m": "2026-12", "usd": 26.93, "at": "2026-12-22T05:34:11Z"}      # what GitHub's own bill charged for Actions in December, read by the build on that minute (the jobs' tokens may not read it); USD 0.00 a day since the code is public

def money_screen_fresh():
    """MONEY SCREEN (his item 1014): each tick, paused or not, before the dashboard's snapshot - the one-time move, then his open Rs 20,000 card is kept to
    today's words and figures. Never raises."""
    try:
        money_screen_move(store())
        from whatifs import allin as AI; AI.fresh()
    except Exception as x: log(f"MONEY SCREEN step skipped: {scrub(x)}", "WARN")

def money_screen_move(st):
    """ONE time (MONEY SCREEN, his item 1014; its own done cell MONEY_SCREEN_DONE), paused or not: OWN_PLANS_INR reaches his Sheet as a row of its own,
    so he can change or end the plan he buys himself, and December's own GitHub bill replaces the count (which priced the public code's free minutes in
    full). A row he already has is never overwritten; no money cell is touched. The roles' rule row "Money: Rs 20,000 a month" moves by itself in the
    daily job (palace.ensure_seed). Returns the cells written."""
    if str(S("MONEY_SCREEN_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; done = []
    if "OWN_PLANS_INR" not in have: set_setting("OWN_PLANS_INR", DEFAULTS["OWN_PLANS_INR"][0]); done.append("OWN_PLANS_INR")
    if now_utc().strftime("%Y-%m") == DEC_BILL["m"] and not have.get("GITHUB_BILL"): set_setting("GITHUB_BILL", json.dumps(DEC_BILL)); done.append("GITHUB_BILL")
    set_setting("MONEY_SCREEN_DONE", iso() + " wrote " + (",".join(done) or "none"))
    return done

UPDATE1_FLIPS = UPDATE1_FLIPS + (("ELEVEN_MONTH_USD", ("6", "6.0")),)      # THE ONE PR V1 (13 Dec): the month's ElevenLabs stop 6 -> 10 on a Sheet still at 6 (a re-take counted on every narration: USD 7.36 to 9.36 a month)

# JOB 2B N3 (LIVE_AUDIT M9 item 11, rows C9/F3): the two live Gemini ids with no MODEL_PRICES row, read on Google's own pricing page on 10 Dec 2026
# (ai.google.dev/gemini-api/docs/pricing, served at aistudio.google.com/docs/pricing; Standard, paid tier, USD a million tokens; "read" = the cache
# price as a share of the input price). The Flash's page gives two dated prices: to 31 Dec 2026 and from 1 Jan 2027 ("then", drift._mrows).
N3_PAGE = "https://aistudio.google.com/docs/pricing"
N3_PRICES = {"gem" + "ini-3.8-flash": {"in": 0.75, "out": 3.75, "read": 0.1, "then": {"from": "2027-01-01", "in": 1.5, "out": 7.5, "read": 0.1}},
             "gem" + "ini-3.1-pro-preview": {"in": 2.0, "out": 12.0, "read": 0.1}}      # prompts up to 200k tokens (above: 4.00 / 18.00)

def n3_price_rows(st):
    """ONE time (JOB 2B N3): MODEL_PRICES gains the rows of N3_PRICES that it does not hold (a row he typed or the drift verified is never touched).
    Returns the ids written. Never runs twice."""
    if str(S("LIVE_AUDIT_N3_DONE") or "").strip(): return []
    try: rows = json.loads(S("MODEL_PRICES") or "{}")
    except ValueError: rows = None
    if not isinstance(rows, dict): log("JOB 2B N3: the cell MODEL_PRICES is not readable - the two price rows were not written", "WARN"); return []
    done = sorted(k for k in N3_PRICES if k not in rows)
    if done:
        for k in done: rows[k] = {**N3_PRICES[k], "url": N3_PAGE, "at": "2026-12-10"}
        set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
    set_setting("LIVE_AUDIT_N3_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"JOB 2B N3: price rows written from Google's pricing page: {', '.join(done)}")
    return done

def drift_upgrade(st):
    """ONE time: GROWTH_ITEMS gains drift where the cell still holds the old default. Never runs twice."""
    if str(S("DRIFT_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in DRIFT_FLIPS if have.get(k) == old]
    for k, old, new in DRIFT_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("DRIFT_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 DRIFT: the drift calls now count as growth extras: " + ", ".join(done))
    return done

# RUL-GJ J12-7 (as DRIFT did): the optimizer's calls (Cost_Log role optimizer) count as growth extras, so governor.extras_allowed sees the money they spent. Moved once, only where
# the cell still holds the drift default (a value the owner typed is never touched).
OPT_FLIPS = (("GROWTH_ITEMS", "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift",
              "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift,optimizer,card_replay"),)      # FX-E: a store that never ran this flip goes straight to today's default

# FX-E2 (RVD_E LOW-3): the craft cards' replay (Cost_Log role card_replay:<judge>) counts as growth extras too. A store that ALREADY ran the optimizer flip holds the drift,optimizer
# default and has OPT_FLIPS_DONE stamped, so the replay's move has its OWN stamp (REPLAY_FLIPS_DONE), the same body, and never touches a value he typed.
REPLAY_FLIPS = (("GROWTH_ITEMS", "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift,optimizer",
                 "shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift,optimizer,card_replay"),)

def replay_upgrade(st):
    """ONE time: GROWTH_ITEMS gains card_replay where the cell still holds the drift,optimizer default. Never runs twice."""
    if str(S("REPLAY_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in REPLAY_FLIPS if have.get(k) == old]
    for k, old, new in REPLAY_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("REPLAY_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 F309: the card replay's calls now count as growth extras: " + ", ".join(done))
    return done

def opt_upgrade(st):
    """ONE time: GROWTH_ITEMS gains optimizer where the cell still holds the drift default. Never runs twice."""
    if str(S("OPT_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in OPT_FLIPS if have.get(k) == old]
    for k, old, new in OPT_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("OPT_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 B8 14b: the optimizer's calls now count as growth extras: " + ", ".join(done))
    return done

# ROLES B2 (his item 636): runs nobody acts on step aside - the monthly pre-mortem and the monthly independent audit. Moved once, only where the cell
# still holds the old default TRUE (a value he typed is never touched); a cell missing from his Sheet reads the new default FALSE.
ROLES_B2_FLIPS = (("PREMORTEM_ON", "TRUE", "FALSE"), ("AUDITOR_ON", "TRUE", "FALSE"))

def roles_b2_upgrade(st):
    """ONE time: PREMORTEM_ON and AUDITOR_ON TRUE -> FALSE where the cell still holds the old default. Never runs twice. Returns the cells moved."""
    if str(S("ROLES_B2_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in ROLES_B2_FLIPS if have.get(k) == old]
    for k, old, new in ROLES_B2_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("ROLES_B2_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("ROLES B2: runs nobody acts on step aside: " + ", ".join(done))
    return done

# v12 DRAWN (P19, RR-43): the talking cast stays OFF until DRAWN-b's step B1 shows its 3:4 art at its own shape (today it is stretched to
# 16:9). Moved once, only where the cell still holds the old default (a value the owner typed is never touched).
V12DRAWN_FLIPS = (("LIVING_CHARACTERS_ON", "TRUE", "FALSE"),)

def v12drawn_upgrade(st):
    """ONE time: LIVING_CHARACTERS_ON TRUE -> FALSE where the cell still holds the old default (P19: no widened face before DRAWN-b). Never runs twice."""
    if str(S("V12DRAWN_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in V12DRAWN_FLIPS if have.get(k) == old]
    for k, old, new in V12DRAWN_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("V12DRAWN_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 DRAWN: the talking cast is off until its art can be shown at its own shape (P19): " + ", ".join(done))
    return done

# v12 DRAWN-b (F-2, open issues 247 and 255): the talking cast is ON again by default - step B1 shows only art he locked himself (LIVING_HIS_LOCK_ONLY),
# whole at its own shape (living.frame_of). DRAWN's own move is undone once, only where DRAWN's move wrote the FALSE (a FALSE he typed is never touched).
V12DRAWNB_FLIPS = (("LIVING_CHARACTERS_ON", "FALSE", "TRUE"),)

def v12drawnb_upgrade(st):
    """ONE time: LIVING_CHARACTERS_ON FALSE -> TRUE where DRAWN's own move wrote the FALSE (its key stands in V12DRAWN_FLIPS_DONE). Never runs twice."""
    if str(S("V12DRAWNB_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}; drawn = str(S("V12DRAWN_FLIPS_DONE") or "")
    done = [k for k, old, new in V12DRAWNB_FLIPS if have.get(k) == old and k in drawn]
    for k, old, new in V12DRAWNB_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("V12DRAWNB_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 DRAWN-b: the talking cast is on again - only art he locked himself, at its own shape (F-2): " + ", ".join(done))
    return done

# v12 V2c-b (the ladder): the Shorts cadence is set in weeks - 3 Shorts a week, 12 a month (SHORTS_PER_WEEK, SHORTS_PER_MONTH). The three cells
# that carried the plan by the day are read by no code any more: on a live Sheet their rows are marked once, so nobody types into a dead cell, and a
# re-planner proposal that still names one is dropped.
V12V2CB_RETIRED = (("SHORTS_PER_DAY", "SHORTS_PER_WEEK and SHORTS_PER_MONTH"), ("SHORTS_KLING_EVERY", "nothing: every second of a Short is animated"),
                   ("REPLAN_MAX_SHORTS_PER_DAY", "REPLAN_MAX_SHORTS_PER_WEEK"))

def v12v2cb_upgrade(st):
    """ONE time: the rows of the three retired cadence cells are marked RETIRED in their notes (the value is left as the owner last saw it) and the
    re-planner's pending proposals and remembered originals lose every entry that names one. Never runs twice."""
    if str(S("V12V2CB_FLIPS_DONE") or "").strip(): return []
    names = {k for k, _ in V12V2CB_RETIRED}; done = []
    have = {r.get("key"): r for r in st.rows("Settings")}
    for k, by in V12V2CB_RETIRED:
        if k in have and not str(have[k].get("note") or "").startswith("RETIRED"):
            st.update("Settings", "key", k, {"note": f"RETIRED (v12 V2c-b): no code reads this cell any more; replaced by {by}"}); done.append(k)
    try:
        pend = [p for p in json.loads(S("REPLAN_PENDING") or "[]") if p.get("key") not in names]; orig = {k: v for k, v in json.loads(S("REPLAN_ORIGINALS") or "{}").items() if k not in names}
        if json.dumps(pend) != json.dumps(json.loads(S("REPLAN_PENDING") or "[]")): set_setting("REPLAN_PENDING", json.dumps(pend)); done.append("REPLAN_PENDING")
        if json.dumps(orig) != json.dumps(json.loads(S("REPLAN_ORIGINALS") or "{}")): set_setting("REPLAN_ORIGINALS", json.dumps(orig)); done.append("REPLAN_ORIGINALS")
    except Exception as x: log(f"v12 V2c-b: the re-planner's state was not cleaned ({scrub(x)[:80]})", "WARN")
    set_setting("V12V2CB_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2c-b: the Shorts cadence is set in weeks now (3 a week, 12 a month); marked on the Sheet: " + ", ".join(done))
    return done

def v12v2cb2_upgrade(st):
    """ONE time: every standalone Short an older job left on tab Specials gets the field `made` (the time on its row) - unless its status says the
    short gate refused it or its job crashed. It is the LAST time a status text decides what was made (the old rule, word for word: a row that begins
    with HELD is a refusal unless it is the upload path's own 'HELD (uploads ...'); from now on `shorts2._made` reads the field. Never runs twice.
    Returns the ids it marked."""
    if str(S("V12V2CB2_MOVE_DONE") or "").strip(): return []
    done = []
    for r in st.rows("Specials"):
        s = str(r.get("status") or "")
        if r.get("kind") != "short" or "made" not in r or str(r.get("made") or "").strip(): continue
        if s.startswith("FAILED") or (s.startswith("HELD") and not s.startswith("HELD (uploads")): continue
        if st.update("Specials", "id", r.get("id"), {"made": r.get("ts") or iso()}): done.append(r.get("id"))
    set_setting("V12V2CB2_MOVE_DONE", iso() + " " + (f"{len(done)} Short(s)" if done else "none"))
    if done: log(f"v12 V2c-b2: {len(done)} standalone Short(s) made before this version carry the field 'made' now")
    return done

V12V2CB2B_RETIRED = ("REELS_PER_VIDEO", "REEL_STYLE", "REEL1_SHORTS_ON", "REEL2_DELAY_MIN", "REEL3_DELAY_MIN", "REEL4_DELAY_MIN", "KINETIC_CAPTIONS_ON", "TRIAL_SHORTS_SAFE_ON")
V12V2CB2B_PAUSED = (("SPECIALS_ON", "the redesign of 11 Nov 2026 pauses what is not the core until a long video of the new code reaches 1,000 views; their Rs 300 is production money meanwhile"),)

def v12v2cb2b_upgrade(st):
    """ONE time on a live Sheet: (1) the rows of the cells that only the cut-down reels read are marked RETIRED in their notes (the value is left as
    the owner last saw it); (2) the special reels are PAUSED (v12 B10 deleted the pilot Shorts) - their switch SPECIALS_ON is set to FALSE where it still holds the old default
    TRUE, with the reason in its note. He can switch it back on; a cell he had already set to FALSE is left alone. Never runs twice. Returns what
    it changed."""
    if str(S("V12V2CB2B_MOVE_DONE") or "").strip(): return []
    have = {r.get("key"): r for r in st.rows("Settings")}; done = []
    for k in V12V2CB2B_RETIRED:
        if k in have and not str(have[k].get("note") or "").startswith("RETIRED"):
            st.update("Settings", "key", k, {"note": "RETIRED (v12 V2c-b2b): no code reads this cell any more - a long video makes no cut-down reels; the channel's short videos are the standalone Shorts"}); done.append(k)
    for k, why in V12V2CB2B_PAUSED:
        if k in have and str(have[k].get("value", "")).strip().upper() == "TRUE":
            st.update("Settings", "key", k, {"value": "FALSE", "note": f"PAUSED by the v12 V2c-b2b move (it was TRUE): {why}. TRUE switches it back on - through the old upload, nothing read back"}); done.append(k)
    set_setting("V12V2CB2B_MOVE_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2c-b2b: a long video makes no cut-down reels any more; the special reels are paused; marked on the Sheet: " + ", ".join(done))
    return done

RETIRED_UNREAD = (("HUMOUR_SHARE", "MEND2 M2 ruling 4 (11 Dec): no code reads this cell any more - the writer is given the format's ONE humour number (formats.block); the value is left as you last saw it"),
                  *((k, "23 Dec 2026: no code reads this cell any more - a film of others is judged by its own public count, never set against its channel (YouTube Developer Policies III.E.4.h)") for k in ("IDEA_MIN_MULTIPLE", "OUTLIER_MIN_MULTIPLE")),
                  *((k, "24 Dec 2026: no code reads this cell any more - a hit goes on while its follow-ups pull and the money carries them") for k in ("FOLLOW_ON_DAYS", "FOLLOW_ON_X", "PUSH_WINNER_SHORTS_MONTH")),
                  ("SHORTS_ONE_BOARD_ON", "1 Jan 2027: no code reads this cell any more - a further Short's pictures do not stand when the first is dressed, so each Short asks its own question"))

def retired_marks(st):
    """TOOLS PART B TO4 (MEND2_RESULT line 38): a cell no code reads any more is marked RETIRED in its note on a live Sheet - its value is left as he
    last saw it - so no row on his Sheet looks alive when nothing reads it. Runs at every set-up; a row is marked once (its note says so). Returns
    the keys it marked."""
    have = {r.get("key"): r for r in st.rows("Settings")}; done = []
    for k, why in RETIRED_UNREAD:
        if k in have and k not in DEFAULTS and not str(have[k].get("note") or "").startswith("RETIRED"):
            st.update("Settings", "key", k, {"note": "RETIRED: " + why}); done.append(k)
    if done: log("cells no code reads any more are marked RETIRED on the Sheet: " + ", ".join(done))
    return done

V12V2D_FLIPS = (("LLM_EST_INR", "176", "170"),)          # the cut-downs' planning call is gone: the writing allowance loses it
V12V2D_RETIRED = ("TTS_EST_INR",)                        # the voice is estimated by the second at the price of the day

def v12v2db_upgrade(st):
    """ONE time on a live Sheet (v12 V2d-b, the ladder's rules): the model that brings stills to life leaves the one licensed for RESEARCH ONLY (fal's own
    page and listing, read 13 Nov 2026) - picked NOW by the rule of the clip market and switched by the Model Steward, who tells the owner with
    'Discuss' (the older ladder of living models is not read while the motion ladder is on: the Steward's replacement comes from the market). A model
    the owner chose himself (any other value) is left alone. Never runs twice."""
    if str(S("V12V2DB_MOVE_DONE") or "").strip(): return []
    done = []
    try:
        from whatifs import clips as CL, steward as STW
        cur = str(S("FAL_LIVING_MODEL") or "").strip()
        if cur == V12V2DB_OLD_LIVING and CL.ladder():
            p = CL.choice(role="living")
            if p: STW.switch("living", {"id": p["row"]["id"], "usd": CL.usd(p["row"], CL.SCENE_S)}, "the model in use is licensed for research only; picked by value: " + p["why"], tier="week"); done.append("FAL_LIVING_MODEL")
    except Exception as x: log(f"v12 V2d-b: the living model was not moved now ({scrub(x)[:120]}); a living clip is bought from the hero's row meanwhile", "WARN")
    set_setting("V12V2DB_MOVE_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2d-b: stills are brought to life by a model of the clip market that is licensed for commercial use; changed on the Sheet: " + ", ".join(done))
    return done

V12V2B_FLIPS = [("FORMAT_SHARE_F1", "70", "60"), ("FORMAT_SHARE_F2", "30", "20"), ("FORMAT_SHARE_F3", "0", "20")]      # v12 V2b: what the one-time move may change on a live Sheet

def v12v2b_upgrade(st):
    """ONE time on a live Sheet (v12 V2b, inside the format): F3 'The walk' is a format now and joins the mix as an arm - the shares move to 60 / 20 / 20
    (the redesign's 10.7; levers of D1). A cell is moved only while it still holds the OLD default: a share the owner set himself stays. Never runs twice."""
    if str(S("V12V2B_MOVE_DONE") or "").strip(): return []
    done = []
    for k, old, new in V12V2B_FLIPS:
        if str(S(k) or "").strip() == old: set_setting(k, new); done.append(k)
    set_setting("V12V2B_MOVE_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2b: the format shares are 60 / 20 / 20 now - F3 'The walk' joins the mix as an arm")
    return done

V12V4_FLIPS = [("DEEP_TRIAL_ON", "TRUE", "FALSE"), ("CASEFILES_ON", "TRUE", "FALSE"), ("CLAUDE_CREDIT_UNTIL", "2026-12-10", "")]

def v12v4_upgrade(st):
    """ONE time on a live Sheet (v12 V4): the two spin-offs are PAUSED, not built (they come back only rebuilt), and the Max credit's old end date is
    cleared (the credit is now a window he types: CLAUDE_CREDIT_FROM / UNTIL). A cell is moved only while it still holds the OLD value. Never runs twice."""
    if str(S("V12V4_MOVE_DONE") or "").strip(): return []
    done = []
    for k, old, new in V12V4_FLIPS:
        if str(S(k) or "").strip() == old: set_setting(k, new); done.append(k)
    set_setting("V12V4_MOVE_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V4: " + ", ".join(done) + " moved (the spin-offs paused; the credit is a window now)")
    return done

V12V2DB_OLD_LIVING = "fal-ai/ltx-video/image-to-video"          # licensed for research only on its provider's own page and listing (read 13 Nov 2026)
V12V2DB_FLIPS = (("FAL_LIVING_MODEL", V12V2DB_OLD_LIVING, "the clip market's pick"), ("PRICE_LIVING_USD", "0.02", "five seconds of the pick"))      # what the one-time move may change on a live Sheet (the Steward writes both)

def v12v2d_upgrade(st):
    """ONE time on a live Sheet (v12 V2d, the money and the model): (1) the hero clip model is picked by value NOW - the rule of the clip market on
    the table CLIP_MODELS, switched by the Model Steward, who writes tab Model_Changes and tells the owner with 'Discuss' - instead of waiting for
    the weekly tool scout; (2) the writing allowance loses the planning call the cut-downs took with them, where it still holds the old default;
    (3) the flat voice allowance is marked RETIRED in its note. Never runs twice. Returns what it changed."""
    if str(S("V12V2D_MOVE_DONE") or "").strip(): return []
    have = {r.get("key"): r for r in st.rows("Settings")}; done = []
    for k, old, new in V12V2D_FLIPS:
        if str((have.get(k) or {}).get("value", "")).strip() == old: set_setting(k, new); done.append(k)
    for k in V12V2D_RETIRED:
        if k in have and not str(have[k].get("note") or "").startswith("RETIRED"):
            st.update("Settings", "key", k, {"note": "RETIRED (v12 V2d): no code reads this cell any more - the voice is estimated by the second at the price of the day (TTS_RETAKES)"}); done.append(k)
    try:
        from whatifs import clips as CL, steward as STW
        if CL.on():
            p = CL.choice(); cur = str(S("FAL_HERO_MODEL") or "")
            if p and p["row"]["id"] != cur:
                STW.switch("hero", {"id": p["row"]["id"], "usd": CL.usd(p["row"], CL.SCENE_S)}, "picked by value: " + p["why"], tier="week"); done.append("FAL_HERO_MODEL")
    except Exception as x: log(f"v12 V2d: the hero clip model was not picked now ({scrub(x)[:120]}); the weekly tool scout picks it", "WARN")
    set_setting("V12V2D_MOVE_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V2d: the hero clip model is picked by value and bought by the second; the estimates are one table of lines; changed on the Sheet: " + ", ".join(done))
    return done

V12V1_FLIPS = (("RUNTIME_MAX_SEC", "600", "540"), ("PROMISE_BY_SEC", "30", "5"))

def v12v1_upgrade(st):
    """ONE time: RUNTIME_MAX_SEC 600 -> 540 and PROMISE_BY_SEC 30 -> 5 where the cells still hold the old defaults. Never runs twice."""
    if str(S("V12V1_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = [k for k, old, new in V12V1_FLIPS if have.get(k) == old]
    for k, old, new in V12V1_FLIPS:
        if k in done: set_setting(k, new)
    set_setting("V12V1_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log("v12 V1: the viewer's seat defaults set (a long video at most 9:00, the promise as the first picture): " + ", ".join(done))
    return done

V102_FLIPS = (("FAL_HERO_MODEL", "fal-ai/kling-video/v2.5-turbo/pro/image-to-video", "fal-ai/kling-video/o3/standard/image-to-video"),
              ("PRICE_KLING_USD", "0.35", "0.42"), ("KLING_CLIPS", "3", "4"), ("SPECIAL_REEL_CAP_INR", "150", "180"),
              ("KLING_MIN_CLIPS", "3", "4"), ("WA_GRAPH_VERSION", "v21.0", "v27.0"))

def _designed_voices_ok():
    """True when TTS is Gemini and every core character's designed voice is listed and synthesised OK in Voice_Check."""
    try:
        if str(S("TTS_ENGINE") or "").lower() != "gemini": return False
        from whatifs import show as SHOW
        chars = {r.get("id"): str(r.get("gvoice") or "").strip() for r in store().rows("Characters")}
        need = [chars.get(c["id"]) for c in SHOW.CHARACTERS if c["id"] in ("VALE", "GRIMM", "ROSA", "ARCHIVIST")]
        if not need or not all(need): return False
        vc = store().rows("Voice_Check")
        ok = {}
        for r in vc:                                             # Voice_Check: voice, source, listed, synth_ok (the latest row per voice wins)
            ok[str(r.get("voice") or "").strip()] = str(r.get("synth_ok")).strip().upper() in ("TRUE", "YES", "1", "ON")
        return all(ok.get(v) for v in need)
    except Exception: return False

def v11_upgrade(st, now=None):
    """v11: ONE time. Writes the owner's November allowance (2026-11=5226) when the month is still November 2026 and the cell is empty."""
    if str(S("V11_FLIPS_DONE") or "").strip(): return []
    now = now or now_utc(); done = []
    if now.strftime("%Y-%m") == "2026-11" and not str(S("MONTH_CAP_OVERRIDES") or "").strip():
        set_setting("MONTH_CAP_OVERRIDES", "2026-11=5226"); done.append("MONTH_CAP_OVERRIDES")
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    k, old, new = V11_KEEP_FLIP
    if have.get(k) == old: set_setting(k, new); done.append(k)          # Case Files needs past masters (owner's Drive has room)
    for k, old, new in V111_FLIPS:
        if have.get(k) == old: set_setting(k, new); done.append(k)
    bad, good = "fal-ai/kling-video/v3/standard/image-to-video", "fal-ai/kling-video/o3/standard/image-to-video"
    if have.get("FAL_HERO_MODEL") == bad: set_setting("FAL_HERO_MODEL", good); done.append("FAL_HERO_MODEL")   # v11 fix: v10.2 named an endpoint fal does not list
    lad = have.get("MODEL_LADDERS") or ""
    if bad in lad: set_setting("MODEL_LADDERS", lad.replace(bad, good)); done.append("MODEL_LADDERS")
    set_setting("V11_FLIPS_DONE", iso(now) + " " + (",".join(done) or "none"))
    if done: log("v11: November allowance set (Rs 1,226 spent + Rs 4,000 for the rest of the month)")
    return done

def v102_upgrade(st):
    """v10.2: ONE time; cells still at the v10.1 defaults move to the option-C animation stack (owner-set values never touched)."""
    if not S("V102_FLIPS_ON", bool) or str(S("V102_FLIPS_DONE") or "").strip(): return []
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = []
    for k, old, new in V102_FLIPS:
        if k in have and have[k] == old: set_setting(k, new); done.append(k)
    lad = have.get("MODEL_LADDERS", "")
    if lad and "kling-video/o3/standard" not in lad:
        try:
            L = json.loads(lad); L["hero"] = [{"id": "fal-ai/kling-video/o3/standard/image-to-video", "usd": 0.42}] + [e for e in L.get("hero", []) if "v3/standard" not in e.get("id", "")]
            set_setting("MODEL_LADDERS", json.dumps(L)); done.append("MODEL_LADDERS")
        except Exception: pass
    set_setting("V102_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"v10.2: animation stack settings moved ({', '.join(done)})")
    return done

def v10_upgrade(st):
    """v10 (K134): ONE time, the cap cells move to ₹5,000 (owner approved +₹300 for special reels) when they hold ₹4,700 or less."""
    if not S("V10_FLIPS_ON", bool) or str(S("V10_FLIPS_DONE") or "").strip(): return []
    from whatifs.governor import money_num
    have = {r.get("key"): str(r.get("value", "")).strip() for r in st.rows("Settings")}
    done = []
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"):
        if k in have and 0 < money_num(have[k]) <= 4700: set_setting(k, "5000"); done.append(k)
    set_setting("V10_FLIPS_DONE", iso() + " " + (",".join(done) or "none"))
    if done: log(f"v10: budget cap moved to Rs 5,000 ({', '.join(done)})")
    return done

def shorts_lesson(ep_id, m, d):
    """What a long video's traffic from the Shorts feed leaves on tab Lessons. A video of today makes no cut-down reels: what came from the feed came from
    the standalone Shorts. A video an older version made carried cut-down reels: its line still names their style and what they gained."""
    old = f" (an older version cut {d['reel_style']} reels from it: they gained {m.get('shorts_subs', '?')} subscribers)" if d.get("reel_style") else ""
    return f"{ep_id}: {m['from_shorts']} long-video views came from the Shorts feed{old}"

def strategy_credits(d, sc, swapped=False):
    """{(dimension, name): score} for one analysed video. v8.9.1: built first and de-duplicated, so a strategy is credited at most once per video
    (a reel format listed twice, or named both in the draw and in reel_formats, used to be counted twice)."""
    out = {}
    for dim, name in (d.get("strategies") or {}).items():
        if not name or (swapped and dim in ("title", "thumb")): continue      # v8.5: the measured result belongs to the runner-up package
        v = GR.score_for(dim, sc)                                            # v8.6: each dimension is judged on the metric it can move
        if v is not None: out[(dim, name)] = v                               # missing data never counts as a play
    if sc.get("shorts") is not None:                                         # v8.6: every reel format used is credited with the Shorts result
        for name in dict.fromkeys(d.get("reel_formats") or []):
            if name: out.setdefault(("reel", name), sc["shorts"])
    return out

def _credit_strategies(st, credits):
    """Apply the credits with FRESH values (re-read once) and an update matched on dimension AND name (v8.9.1: matching on the name alone could
    update another dimension's row that shares the name)."""
    if not credits: return 0
    cur = {(r.get("dimension"), r.get("name")): r for r in st.rows("Strategies")}; n = 0
    for (dim, name), v in credits.items():
        r = cur.get((dim, name))
        if not r: continue
        st.update_where("Strategies", {"dimension": dim, "name": name}, {"plays": int(float(r.get("plays") or 0)) + 1,
                        "score_sum": round(float(r.get("score_sum") or 0) + v, 4), "score_n": int(float(r.get("score_n") or 0)) + 1}); n += 1
    return n

def _top_up(st):
    """v8.7: an older Sheet gets the strategies and playbook rules introduced by newer versions (no manual Setup run needed)."""
    try:
        from whatifs.data import strategy_rows
        have = {r["name"] for r in st.rows("Strategies")}; new = [r for r in strategy_rows() if r["name"] not in have]
        if have and new: st.append("Strategies", new); log(f"{len(new)} new strategy option(s) added to the Strategies tab")
    except Exception as x: log(f"strategy top-up skipped: {scrub(x)}", "WARN")
    try:                                                         # 22 Dec 2026: the owner's own lock on paid Shorts needs its row, or he has no cell to set; what stands there is never touched
        keys = {r.get("key") for r in st.rows("Settings")}
        if keys and "SCENE_FELT_OK" not in keys: st.append("Settings", [{"key": "SCENE_FELT_OK", "value": DEFAULTS["SCENE_FELT_OK"][0], "note": DEFAULTS["SCENE_FELT_OK"][1]}])
    except Exception as x: log(f"the row SCENE_FELT_OK was not added: {scrub(x)}", "WARN")
    PB.ensure_seed(st)

_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

def _shorts_stats(e, t):
    """v8.6: views and subscribers gained by this video's own Shorts (reel1..reel4), summed. Only real Short ids are read; nothing is invented."""
    ids = [str(e.get(f"reel{k}_yt") or "").strip() for k in range(1, 5)]
    if FAKE:
        r = random.Random(e.get("yt_id")); return {"shorts_views": r.randint(500, 20000), "shorts_subs": r.randint(0, 40)}
    ids = [i for i in ids if _YT_ID.match(i)]
    if not ids: return {}
    v = s_ = 0; got = False
    for vid in ids:
        p = {"ids": "channel==MINE", "startDate": t.strftime("%Y-%m-%d"), "endDate": now_utc().strftime("%Y-%m-%d"), "filters": f"video=={vid}", "metrics": "views,subscribersGained"}
        a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
        if a.get("rows"): v += float(a["rows"][0][0]); s_ += float(a["rows"][0][1]); got = True
    return {"shorts_views": int(v), "shorts_subs": int(s_)} if got else {}

def _fetch_some(ep_id, assets, names):
    """v8.5: download only the named release files (not the reels) from the private Drive. Returns {name: local path} for those that exist."""
    d = os.path.join(WORK, ep_id); os.makedirs(d, exist_ok=True); out = {}
    try: ids = assets if isinstance(assets, dict) else json.loads(assets or "{}")
    except Exception: ids = {}
    for n in names:
        p = os.path.join(d, n)
        if not os.path.exists(p) and ids.get(n):
            try: PUB.drive_download(ids[n], p)
            except Exception as x: log(f"could not fetch {n}: {scrub(x)}", "WARN")
        if os.path.exists(p): out[n] = p
    return out

def _pkg(e):
    try: return json.loads(e.get("pkg_check") or "{}") if not isinstance(e.get("pkg_check"), dict) else e["pkg_check"]
    except Exception: return {}

def m_rescue(done):
    """v12 B10 (RULINGS_U3c 6) - what D5's run 'rescue' reports about its own output, in RULINGS_U3b 2's form: of the checks this run recorded and
    the videos still owed one after it (live, at or past PKG_RESCUE_HOURS, no pkg_check yet: a view count it could not read), the share done, and
    how many still wait. Never the number checked: that follows the publishing calendar, not the rescue's work. Switched off, nothing is owed."""
    if not S("PKG_RESCUE_ON", bool): return {"left_unchecked": 0, "checked_pct": 100.0}
    ans, now, hrs, left = (len(done) if isinstance(done, (list, tuple)) else 0), now_utc(), S("PKG_RESCUE_HOURS", float), 0
    for e in store().rows("Episodes"):
        t = parse_iso(e.get("slot_et")) if e.get("status") in ("LIVE1", "LIVE") and e.get("yt_id") and not str(e.get("pkg_check") or "").strip() else None
        if t and (now - t).total_seconds() / 3600 >= hrs: left += 1
    return {"left_unchecked": left, "checked_pct": round(100.0 * ans / (ans + left), 1) if ans + left else 100.0}

def pkg_rescue(now=None):
    """v8.5 packaging rescue (daily, from the learning job). Once per video, at about PKG_RESCUE_HOURS old, its view PACE (views per hour since the slot) is compared
    with the median pace of earlier videos measured the same way. Clearly behind (below PKG_RESCUE_RATIO) = the title and thumbnail are swapped ONCE to the
    Packager's runner-up (2nd title + the B thumbnail made with the video). No history, a missing runner-up or an unreadable count = no swap, never a guess.
    Results go to the Episodes 'pkg_check' cell and, for a swap, to Lessons (private), so the Packager learns which promise failed."""
    if not S("PKG_RESCUE_ON", bool): return []
    from whatifs import ypp as YPPR, handback as HB
    st = store(); eps = st.rows("Episodes"); now = now or now_utc(); done = []
    if eps and "pkg_check" not in eps[0]: log("packaging rescue waits: the Sheet does not have the v8.5 columns yet (the daily learning job adds them by itself)", "WARN"); return []
    hrs = S("PKG_RESCUE_HOURS", float); doors = S("ANTI_MYTH_ON", bool)
    if doors: hrs = max(hrs, 24 * S("VERDICT_EDIT_DAYS_LONG", float))     # v12 V4b step 2: the clock moves WHOLE - read once between day 7 and day 9, never before
    def _src(c): return c.get("src") or "views"
    allhist = [(float(c["pace"]), _src(c), c.get("age_h")) for c in (_pkg(e) for e in eps) if c.get("pace") is not None]
    for e in eps:
        if e.get("status") not in ("LIVE1", "LIVE") or not e.get("yt_id") or str(e.get("pkg_check") or "").strip(): continue
        t = parse_iso(e.get("slot_et"))
        if not t: continue
        age = (now - t).total_seconds() / 3600
        if age < hrs: continue
        if age > hrs + 48:                                         # too old to compare fairly (e.g. published before v8.5): recorded, never swapped
            st.update("Episodes", "episode_id", e["episode_id"], {"pkg_check": {"action": "not checked: too old for a fair comparison"}}); continue
        v, src = _rescue_views(e["yt_id"], t)                       # v9.3.1 (L5): engaged views first (public views count autoplay since 2026-08-24)
        if v is None: continue                                     # try again tomorrow (still inside the window)
        hist = [p for p, s, a in allhist if s == src and (not doors or (a not in (None, "") and abs(float(a) - age) <= 48))]      # like with like; V4b: and read at the same age (+-48 h)
        pace = v / max(1.0, age); rec = {"views": v, "src": src, "age_h": round(age, 1), "pace": round(pace, 3), "at": iso()}
        need = max(1, S("PKG_RESCUE_MIN_HISTORY", int))
        if len(hist) < need: rec["action"] = f"kept: only {len(hist)} earlier videos measured (needs {need})"
        else:
            med = statistics.median(hist); ratio = pace / med if med > 0 else 1.0
            rec.update(median_pace=round(med, 3), ratio=round(ratio, 2))
            recent = hist[-3:]
            if ratio >= S("PKG_RESCUE_RATIO", float): rec["action"] = "kept: on pace"
            elif S("PKG_DIP_GUARD_ON", bool) and len(recent) == 3 and all(p < S("PKG_RESCUE_RATIO", float) * med for p in recent):
                rec["action"] = "kept: channel-wide dip (the last 3 videos were all behind too), not a packaging problem"
            elif paused() or YPPR.in_review(now) or HB.hands_off(): continue         # (1 Jan 2027: nor while YouTube may be reading the channel) 24 Dec 2026: nothing on YouTube is changed in a pause, and the one check is not used up: asked again tomorrow, inside its window
            else: rec["action"] = _swap(st, e, rec)
        allhist.append((pace, src, rec["age_h"]))
        st.update("Episodes", "episode_id", e["episode_id"], {"pkg_check": rec, "updated": iso()}); done.append((e["episode_id"], rec["action"]))
        log(f"packaging check {e['episode_id']}: {rec['action']} (pace {rec.get('ratio', '-')}x the median)", public=f"packaging check {e['episode_id']}: {rec['action'].split(':')[0]}")
    try: done += _judge_swaps(st, now)
    except Exception as x: log(f"swap evaluation skipped: {scrub(x)}", "WARN")
    return done

def _rescue_views(vid, since, want=None):
    """v9.3.1 (L5): (count, source). Engaged views from Analytics when PKG_RESCUE_ENGAGED_ON and available, else the public count.
    want = force one source (a swap is judged with the same source it was measured with)."""
    if want != "views" and S("PKG_RESCUE_ENGAGED_ON", bool):
        ev = PUB.yt_engaged_views(vid, (since or now_utc()).strftime("%Y-%m-%d"))
        if ev is not None: return ev, "engaged"
        if want == "engaged": return None, "engaged"
    return PUB.yt_views(vid), "views"

def _judge_swaps(st, now):
    """v8.6: a swap is judged once, at least a day later: views per hour SINCE the swap vs the pace before it. Views normally slow down with age, so a higher
    pace after the swap is a real sign it helped ('helped'); anything else is recorded as 'unclear' (never called a failure, because age alone lowers the pace)."""
    out = []
    for e in st.rows("Episodes"):
        rec = _pkg(e)
        if not str(rec.get("action", "")).startswith("swapped") or "after" in rec or not e.get("yt_id"): continue
        t = parse_iso(rec.get("at"))
        if not t or now - t < dt.timedelta(hours=24): continue
        v, _s = _rescue_views(e["yt_id"], parse_iso(e.get("slot_et")) or t, rec.get("src") or "views")
        if v is None: continue
        hrs = (now - t).total_seconds() / 3600; after = max(0.0, (v - float(rec.get("views") or 0)) / max(1.0, hrs))
        rec["after"] = {"views": v, "pace": round(after, 3), "hours": round(hrs, 1), "verdict": "helped" if after > float(rec.get("pace") or 0) else "unclear"}
        if S("ANTI_MYTH_ON", bool) and rec["after"]["verdict"] == "unclear" and rec.get("var") == "title" and "second" not in rec:      # v12 V4b step 2: THE SECOND MOVE, once
            from whatifs import packaging as PK, ypp as YPPR, handback as HB
            if paused() or YPPR.in_review(now) or HB.hands_off(): continue           # ... nor a picture: judged after the pause
            ok, _why = PK.may_edit(e, now); thumb_b = _runner_up(e)[1] if ok else None
            if thumb_b and PUB.yt_thumbnail(e["yt_id"], thumb_b): rec["second"] = {"var": "thumbnail", "at": iso(now)}
            else: log(f"{e['episode_id']}: the new title's effect is unclear and the second move (its runner-up thumbnail) is not made: "      # JOINB J8 (D-e): one plain line, never a silent skip
                      + (str(_why) if not ok else "no runner-up thumbnail was made" if not thumb_b else "YouTube refused the thumbnail (see Run_Log)"))
        st.update("Episodes", "episode_id", e["episode_id"], {"pkg_check": rec, "updated": iso()}); out.append((e["episode_id"], "judged: " + rec["after"]["verdict"]))
        if rec["after"]["verdict"] == "helped":
            st.append("Lessons", [{"ts": iso(), "lesson": f"packaging: the runner-up package lifted '{e.get('title', '')}' from {rec.get('pace')} to {after:.2f} views/hour; "
                                   "the first package had undersold it", "evidence": "pkg_check before/after", "applies_to": "packaging"}])
    return out

def _runner_up(e):
    """The Packager's runner-up of a release: (title_b, path of the B thumbnail or None) - the one fetch _swap and the second move share."""
    got = _fetch_some(e["episode_id"], e.get("assets"), ["release.json", "thumb_b.jpg"])
    try: rel = json.load(open(got["release.json"])) if "release.json" in got else {}
    except Exception: rel = {}
    return str(rel.get("title_b") or "").strip(), (got.get("thumb_b.jpg") if rel.get("thumb_b") else None)

def _swap(st, e, rec):
    from whatifs import packaging as PK
    ok, why = PK.may_edit(e)                                       # v12 V4b step 2: nothing is edited inside a test or before its clock
    if not ok: return f"kept: behind pace but not edited - {why}"
    title_b, thumb_b = _runner_up(e)
    if not title_b and not thumb_b: return "kept: behind pace but no runner-up package was made"
    changed = []
    if S("ANTI_MYTH_ON", bool):                                    # v12 V4b step 2: ONE variable a move - the title when a runner-up title exists, else the thumbnail
        if title_b:
            if PUB.yt_set_title(e["yt_id"], title_b): changed.append("title")
        elif PUB.yt_thumbnail(e["yt_id"], thumb_b): changed.append("thumbnail")
        if changed: rec.update(var=changed[0], pred="pace up")
    else:
        if title_b and PUB.yt_set_title(e["yt_id"], title_b): changed.append("title")
        if thumb_b and PUB.yt_thumbnail(e["yt_id"], thumb_b): changed.append("thumbnail")
    if not changed: return "kept: behind pace but the swap was refused by YouTube (see Run_Log)"
    old = e.get("title", "")
    upd = {"notes": _note(e, "packaging swapped to the runner-up (" + " + ".join(changed) + ")")}
    if "title" in changed: upd["title"] = title_b
    st.update("Episodes", "episode_id", e["episode_id"], upd)
    st.append("Lessons", [{"ts": iso(), "lesson": f"packaging: '{old}' ran at {rec.get('ratio')}x the usual pace at {rec['age_h']} h; swapped to "
                           + (f"'{title_b}'" if "title" in changed else "the same title") + (" + the B thumbnail" if "thumbnail" in changed else ""),
                           "evidence": f"{rec['views']} views at {rec['age_h']} h, median pace {rec.get('median_pace')}", "applies_to": "title"}])
    return "swapped " + " + ".join(changed)

def _reaction_learning(rows):
    """v8.3: for each analysed video, compare how many viewers stayed just before vs just after each reaction moment, per kind, and write it to Lessons."""
    from whatifs import reactions as RX
    st = store(); rmap = st.rows("Reaction_Map")
    for m in rows:
        curve = m.get("curve") or []
        ev = [r for r in rmap if r.get("episode_id") == m["episode_id"]]
        if not ev or len(curve) < 20: continue
        try: total = float(ev[0].get("total_sec") or 0)
        except Exception: total = 0.0
        for les in RX.reaction_lessons(curve, [{"t": float(r["t"]), "kind": r["kind"]} for r in ev], total, label=f"{m['episode_id']}: "):
            st.append("Lessons", [{"ts": iso(), "lesson": les, "evidence": f"{len(ev)} reactions", "applies_to": "reactions"}])

def ripe(st=None, now=None):
    """v12 V4: every LIVE long video whose slot is ARM_RIPE_DAYS + 3 days old and whose Analytics row has no `ripe_at` is read ONCE to its slot day +
    ARM_RIPE_DAYS; a pending or failed answer is tried again the next day; a video with no Analytics row gets none. Returns the episodes read."""
    st = st or store(); now = now or now_utc(); d = S("ARM_RIPE_DAYS", int); an = {a.get("episode_id"): a for a in st.rows("Analytics")}; out = []
    for e in st.rows("Episodes"):
        t = parse_iso(e.get("slot_et")); a = an.get(e.get("episode_id"))
        if e.get("status") != "LIVE" or not e.get("yt_id") or not t or a is None or a.get("ripe_at") or now - t < dt.timedelta(days=d + 3): continue
        m = _analytics(e["yt_id"], t, end=t + dt.timedelta(days=d))
        if not m or m.get("pending"): continue
        st.update("Analytics", "episode_id", e["episode_id"], {"ripe_views": m["views"], "ripe_sec": m["avg_view_sec"], "ripe_at": iso(now)}); out.append(e["episode_id"])
    return out

def _analytics(vid, t, dur=None, end=None):
    if FAKE:
        r = random.Random(vid); vv = r.randint(200, 9000)
        a = {"views": vv, "engaged_views": int(vv * r.uniform(0.45, 0.8)), "avg_view_pct": r.uniform(25, 55), "avg_view_sec": r.uniform(120, 330), "ret30": r.uniform(0.5, 0.8),
                                        "ctr": 0.0, "ctr_kind": "proxy", "likes": 10, "shares": 2, "subs": 3, "from_shorts": r.randint(0, 150)}
        a["sources"] = {"SHORTS": a["from_shorts"], "SUBSCRIBER": vv - a["from_shorts"]}; return a      # v12 B8 step 12: every source (fake: the Shorts feed and the rest; no new draw)
    try:
        p = {"ids": "channel==MINE", "startDate": t.strftime("%Y-%m-%d"), "endDate": (end or now_utc()).strftime("%Y-%m-%d"), "filters": f"video=={vid}",      # v12 V4: `end` = the ripe reading's last day
             "metrics": "views,averageViewPercentage,averageViewDuration,likes,shares,subscribersGained,engagedViews"}      # v11: engaged views = the 'stayed' signal
        a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
        if a.get("error"): log(f"analytics error for {vid}: {str(a['error'])[:200]}", "WARN"); return None
        if not a.get("rows"): return {"pending": True}               # v8.6: no rows yet (Analytics lags); never recorded as 0 views
        row = a["rows"][0]
        rp = dict(p, metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio")
        ret = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=rp, timeout=30).json().get("rows", [])
        cut = min(0.5, 30.0 / float(dur)) if dur and float(dur) > 60 else 0.05      # v8.7: exactly 30 s when the video's length is known (YouTube's Intro moment)
        ret30 = next((r[1] for r in ret if r[0] >= cut), None)    # v8.6: no curve = unknown (was a made-up 0.6)
        from_shorts = sources = None
        try:                                                     # v8.5: how many long-video views arrived from our Shorts (traffic source SHORTS)
            tp = dict(p, metrics="views", dimensions="insightTrafficSourceType")
            tr = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=tp, timeout=30).json()
            if "rows" in tr: from_shorts = int(sum(float(r[1]) for r in tr["rows"] if str(r[0]).upper() == "SHORTS")); sources = {str(r[0]).upper(): int(float(r[1])) for r in tr["rows"]}      # v12 B8 step 12: every source kept, not only the Shorts feed
        except Exception: pass
        ctr, kind, imp = 0.0, "proxy", None
        try:          # v8.7: impressions too, so the CTR unit can be checked (percentage vs ratio) instead of assumed
            cp = dict(p, metrics="videoThumbnailImpressions,videoThumbnailImpressionsClickRate"); cr = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=cp, timeout=30).json()
            r0 = cr["rows"][0]; imp = float(r0[0]) if len(r0) > 1 else None
            c = GR.ctr_ratio(r0[-1], imp, row[0])
            if c is not None: ctr = c; kind = "real"
        except Exception: pass
        rel30 = rel_avg = None
        try:          # v8.7: retention compared with ALL YouTube videos of similar length (0.5 = typical): a benchmark from the very first video
            rr = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=dict(p, metrics="relativeRetentionPerformance", dimensions="elapsedVideoTimeRatio"), timeout=30).json().get("rows", [])
            if rr:
                rel30 = next((float(r[1]) for r in rr if float(r[0]) >= cut), None); rel_avg = round(sum(float(r[1]) for r in rr) / len(rr), 4)
        except Exception: pass
        return {"ctr_kind": kind, "views": row[0], "avg_view_pct": row[1], "avg_view_sec": row[2], "likes": row[3], "shares": row[4], "subs": row[5],
                "engaged_views": row[6] if len(row) > 6 else None, "ret30": None if ret30 is None else float(ret30), "ctr": ctr if kind == "real" else None, "from_shorts": from_shorts, "sources": sources,
                "impressions": imp, "rel30": rel30, "rel_avg": rel_avg,
                "curve": [(float(r[0]), float(r[1])) for r in ret if len(r) > 1]}
    except Exception as e: log(f"analytics failed for {vid}: {e}", "WARN"); return None

def _evolve():
    """Cut a clearly weak strategy (>=5 plays, mean < pool mean - 0.08) and invent a replacement (the number of active strategies never drops).
    v8.6: first judge earlier replacements (rolled back once if worse), log every change in Strategy_Log, never re-retire a strategy restored in the last 30 days."""
    try:
        for new_name, old_name in GR.rollbacks(): log(f"strategy rollback: {new_name} -> {old_name}")
    except Exception as x: log(f"strategy rollback check skipped: {scrub(x)}", "WARN")
    from whatifs.models import learn_paused
    if learn_paused("the replacing of weak strategies"): return               # a cut and its replacement are one step: no strategy leaves with nothing in its place
    st = store(); rows = st.rows("Strategies")
    rules = [r["item"] for r in st.rows("Trend_Brief") if r["kind"] == "rule"][-8:]
    for dim in {r["dimension"] for r in rows}:
        act = [r for r in rows if r["dimension"] == dim and r["status"] == "ACTIVE"]
        scored = [r for r in act if float(r.get("score_n") or 0) >= 5]
        if len(scored) < 3: continue
        means = {r["name"]: float(r["score_sum"]) / float(r["score_n"]) for r in scored}
        pool = statistics.mean(means.values()); worst = min(means, key=means.get)
        if means[worst] < pool - 0.08 and not GR.recently_restored(worst):
            st.update_where("Strategies", {"dimension": dim, "name": worst}, {"status": "RETIRED"})
            best = sorted(means, key=means.get, reverse=True)[:2]
            try:
                new = ask("strategy", P.fill(P.STRATEGY_NEW, dim=dim, best=json.dumps({b: next(r["definition"] for r in act if r["name"] == b) for b in best}),
                          rules=json.dumps(rules), names=[r["name"] for r in rows if r["dimension"] == dim]), "Invent now.", fake_key="strategy")
                nm = re.sub(r"[^A-Za-z0-9_]+", "_", str(new.get("name") or "")).strip("_")[:40]
                if nm and nm in {r["name"] for r in rows}: nm = (nm[:30] + "_" + dim)[:40]      # v8.9.1: names stay unique across ALL dimensions
                if nm and new.get("definition") and nm not in {r["name"] for r in rows}:
                    new["name"] = nm
                    st.append("Strategies", [{"dimension": dim, "name": new["name"][:40], "definition": new["definition"][:400], "status": "ACTIVE",
                                              "plays": 0, "score_sum": 0, "score_n": 0, "created": iso(), "source": "learned"}])
                    st.append("Lessons", [{"ts": iso(), "lesson": f"{dim}: retired {worst}, added {new['name']}", "evidence": json.dumps(means), "applies_to": dim}])
                    GR.log_change(dim, "retired", worst, "", round(means[worst], 4), f"mean {means[worst]:.3f} < pool {pool:.3f} - 0.08")
                    GR.log_change(dim, "invented", new["name"][:40], worst, round(means[worst], 4), "judged after STRATEGY_EVAL_PLAYS plays")
                else:          # v8.9.1 (fix): an empty or clashing invention used to leave the weak strategy retired with no replacement (the pool shrank, K19)
                    st.update_where("Strategies", {"dimension": dim, "name": worst}, {"status": "ACTIVE"}); log(f"no usable new {dim} strategy - kept {worst}", "WARN")
            except Exception as e:
                st.update_where("Strategies", {"dimension": dim, "name": worst}, {"status": "ACTIVE"}); log(f"evolve failed, kept {worst}: {e}", "WARN")

# ---------------- money ----------------
MADE_STATUSES = ("UPLOADED", "SCHEDULED", "LIVE", "LIVE1")      # PK1: an episode really made (READ: episode.py 981/1037, manage.py 127/139/198/443/712)

def failure_watch():
    """One email if 3 episodes in a row failed (repair bot may be capped). Never more than once per 3 days."""
    eps = store().rows("Episodes")[-3:]
    if eps and str(eps[-1].get("status") or "") in MADE_STATUSES:            # PK1 (F5): only a made episode proves production works
        try:
            if NT.cleared("pipeline_stop|fails", "an episode was made after the failed tries", since=parse_iso(eps[-1].get("updated"))) > 0: set_setting("FAIL_MAIL_AT", "")   # PK1 (F1)
        except Exception as x: log(f"the failed-tries alarm was not closed: {scrub(x)[:120]}", "WARN")
    if len(eps) == 3 and all(e.get("status") == "FAILED" for e in eps):
        last = parse_iso(S("FAIL_MAIL_AT")) if "FAIL_MAIL_AT" in settings_keys() else None
        if not last or now_utc() - last > dt.timedelta(days=3):
            from html import escape
            from whatifs.org import repairs as RP                       # v12 B7b (issue 15): who told him first owns the road - the alarm, or the card he holds already
            try: send, why, mids = RP.alarm(eps)
            except Exception as x: log(f"repair loop: the alarm's class could not be read ({type(x).__name__}: {scrub(x)[:120]}) - the alarm goes as before", "WARN"); send, why, mids = True, [], []
            if not send: return
            log("the 3 failed tries: " + " | ".join(why or [f"{e.get('episode_id')}: {str(e.get('notes') or '')[:200]}" for e in eps]), "WARN")      # FACE2 T6: the reasons and raw notes are the log's (and the repair memos')
            sent = NT.mail("pipeline_stop", "Needs a look (3 failed tries)", dedupe_key="pipeline_stop|fails", html="<p>The last 3 tries to make a video failed:</p><ul>" +
                      "".join(f"<li>{escape(_failed_words(e))}</li>" for e in eps) +
                      "</ul><p>Publishing tries again every hour by itself. Your dashboard's Health card shows the latest events in plain words.</p>")
            if sent is not False:                                       # CR-B7b_1 4: the memos leave the card road only on a mail that went (PUB.email answers False without raising)
                try: RP.told(mids)
                except Exception as x: log(f"repair loop: the alarm's memos were not marked ({type(x).__name__}: {scrub(x)[:120]}) - their cards go as before", "WARN")
                set_setting("FAIL_MAIL_AT", iso())                      # READERS_B7bc_sf 2: the 3-day gap starts only on a mail that went - a False answer is tried again at the next watch

def _failed_words(e):
    """FACE2 T6: a failed try as he reads it - its title and when it stopped (India time), never its raw notes. JOB 19 (8): and, when an OUTSIDE
    service stopped it, the cause in plain words ("fal's balance ran out", steward.outside_cause; switch FAIL_CAUSE_ON)."""
    from whatifs.contract import _ist
    t = str(e.get("title") or "").strip(); at = e.get("updated") or e.get("slot_et")
    why = None
    if S("FAIL_CAUSE_ON", bool):
        try:
            from whatifs.steward import outside_cause
            why = outside_cause(re.sub(r"\s*\|?\s*(attempts|outside)=\d+", "", str(e.get("notes") or "")))
        except Exception: why = None
    return f"{t or 'A video'}: stopped before it was finished" + (f" ({_ist(at)})" if parse_iso(at) else "") + (f": {why}." if why else ".")

def settings_keys():
    return {r["key"] for r in store().rows("Settings")}

def _pace_days(provider, left_usd):
    """Dashboard redesign: about how many days `left_usd` lasts at the provider's measured pace (its Cost_Log rows since the first one, as
    governor.runway_days counts fal and Anthropic); None when nothing was spent yet."""
    rows = [r for r in store().rows("Cost_Log") if r.get("provider") == provider]
    if not rows or left_usd is None: return None
    try: days = max(1.0, (now_utc() - dt.datetime.strptime(min(str(r["ts"]) for r in rows), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days or 1)
    except Exception: days = 30.0
    per_day = G.lifetime_spend_usd(provider) / days
    return None if per_day <= 0 else max(0.0, left_usd) / per_day

def _fund_words(whose):
    from whatifs.dash import FUND_WORDS
    return FUND_WORDS.format(whose=whose)

def _recharge_html(due, notes, tail=""):
    """Dashboard redesign (the desk's P1b order): the top-up mail's words. The headline says the fact and the date ("fal runs out in about 9 days -
    recharge by 15 Dec"); one line and ONE BUTTON per service, the most urgent first (fewest days left; a pace not measured yet comes last);
    `notes` = the other lines of the mail (the Greenlight saving), kept as they are."""
    due = sorted(due, key=lambda d: (d[0] is None, d[0] or 0.0))
    today = now_utc() + dt.timedelta(hours=5, minutes=30)
    by = lambda d: (today + dt.timedelta(days=d)).strftime("%d %b").lstrip("0")
    head = ""
    if due:
        d0, n0 = due[0][0], due[0][1]
        head = f"{n0} runs out in about {d0:.0f} days - recharge by {by(d0)}" if d0 is not None else f"{n0} credit is low - recharge soon"
        head += "".join(f"; {n} by {by(d)}" if d is not None else f"; {n} low" for d, n, *_x in due[1:])
    rows = "".join(f"<li><b>{n}</b> ({w}): {words}</li>" for _d, n, w, _u, words in due) + "".join(notes)
    buttons = " ".join(f"<a data-b='1' href='{u}'>Recharge {n}</a>" for _d, n, _w, u, _x in due)
    return ((f"<p data-head='1'>{head}</p>" if head else "") + (f"<ul>{rows}</ul>" if rows else "") + (f"<p data-buttons='1'>{buttons}</p>" if buttons else "")
            + ("<p>After you recharge, tap \"I have recharged\" on your dashboard's Money tab and " + _fund_words("its") + ".</p>" if due else "") + tail)      # REVIEW1 A2: the one wording

def money_check():
    JOB["name"] = "money"; msgs = []; due = []; advised = S("RECHARGE_ADVICE_ON", bool) and str(S("ADVICE_MONTH") or "") == now_utc().strftime("%Y-%m")      # v12 V4c step 15 (CR-H15 R-A): the reminder stops only once this month's advice was told
    try: G.fetch_youtube_revenue()      # 27 Dec 2026: once a month from the 3rd, last month's YouTube income estimate into Revenue_Log (never twice, never over a row he typed)
    except Exception as x: log(f"YouTube income estimate skipped: {scrub(x)[:120]}", "WARN")
    from whatifs.dash import RECHARGE, recharge_urls             # dashboard redesign: each service's name and recharge page from the ONE table (the cell RECHARGE_URLS may replace a page)
    urls = recharge_urls()
    failure_watch()
    from whatifs import drift as DR                              # v12 DRIFT S10 step 29: the drift book's daily looks (the store first); a run that fails is "blind", never "ok"
    from whatifs import publish as PUB; PUB.channel_check()      # 24 Dec 2026: the channel's own key and whose channel it opens, once a day (never raises)
    try: DR.run("daily")
    except Exception as e: log(f"drift run skipped: {scrub(e)[:120]}", "WARN"); DR.blind_all("daily", e)
    try:                                                         # v12 RULINGS_U3n 2: the weekly book's catch-up - a Monday the trends job missed or waited on is looked at the first day its look is 8 days old; never twice, never with the book off
        if DR.weekly_overdue(): DR.run("weekly")
    except Exception as e: log(f"drift weekly catch-up skipped: {scrub(e)[:120]}", "WARN")
    try:                                                         # v9: 70 % / 90 % spend warnings and the weekly estimate-vs-measured email
        from whatifs import costguard as CG
        CG.spend_monitor(); CG.weekly_deviation_mail()
    except Exception as x: log(f"cost monitor skipped: {scrub(x)}", "WARN")
    from whatifs.dash import _balance_rows                       # MONEY SCREEN C2: the mail speaks of a service exactly when his page's row says LOW or EMPTY (dash.balance_word)
    try: word = {b["id"]: b["state"] for b in _balance_rows()}
    except Exception as x: word = {}; log(f"the balances could not be read for the top-up reminder: {scrub(x)[:120]}", "WARN")
    low = lambda k: word.get(k) in ("LOW", "EMPTY")
    try:                                                         # v8.10: prepaid Gemini credit (TTS + writing + checks) and the monthly headroom view
        left = G.gemini_left_usd()
        if low("google"):
            from whatifs import steward as STW
            due.append((_pace_days("google", left), RECHARGE["google"][0], STW.what_stops("google", names=True), urls["google"], f"about <b data-n='Google credit'>${left:.2f}</b> of prepaid credit left. "
                        + STW.what_stops("google")))
        prop = G.kling4_proposal(); mk = now_utc().strftime("%Y-%m")
        if prop and S("KLING4_MAIL_MONTH") != mk:
            h = G.headroom(); set_setting("KLING4_MAIL_MONTH", mk)
            NT.mail("headroom", "Budget headroom: room for a 4th Kling clip", f"<p>Spent Rs {h['spent_inr']:,.0f} of Rs {h['cap_inr']:,.0f} this month for AI and services; a full video costs about Rs {h['per_video_inr']:.0f} "
                      f"(TTS and thinking included).</p><p>{prop}</p>")
    except Exception as x: log(f"headroom / Gemini credit check skipped: {scrub(x)}", "WARN")
    if S("GREENLIGHT_TIERS_ON", bool):                           # v9: report only - measured savings vs the estimate over the last videos
        try:
            from whatifs.org import finance as FIN
            sav, n_sm = FIN.under_estimate()                       # v12 V4c step 14: the sum lives in finance.savings
            if sav > 0: msgs.append(f"<li><b>Greenlight</b>: the last {n_sm} videos came in Rs {sav:.0f} under their AI estimate; that measured saving could fund an upgraded tier (nothing changes by itself).</li>")
        except Exception as x: log(f"greenlight report skipped: {scrub(x)}", "WARN")
    if S("AUTO_RELOAD_ON", bool):
        if (msgs or due) and not advised: NT.mail("topup", "Top-up reminder", _recharge_html(due, msgs), dedupe_key="topup|" + NT._india_day())
        return
    for prov, k in (("fal", "fal"), ("anthropic", "claude")):
        from whatifs import steward as STW, unwatched as UNWP
        name, what, url = RECHARGE[k][0], STW.what_stops(k, names=True), urls[k]; days = 0.0 if word.get(k) == "EMPTY" else G.runway_days(prov)
        if low(k) and k not in UNWP.purse_asks():                 # 1 Jan 2027: the one card of a short month asks for it already
            due.append((days, name, what, url, f"about <b data-n='{name} credit'>{days:.0f} days</b> of credit left."))
    from whatifs import steward as STW
    if (msgs or due) and not advised: NT.mail("topup", "Top-up reminder", dedupe_key="topup|" + NT._india_day(), html=_recharge_html(due, msgs, f"<p>If you do nothing: videos already scheduled still publish. fal: {STW.what_stops('fal')} Claude: {STW.what_stops('claude')} If you switch on automatic recharge on a provider's own page, also switch on \"Automatic recharge\" in your dashboard's Money tab: these reminders then stop.</p>"))

def monthly_jobs(now=None, fetch=None):
    """Once a month, on the tick (monthly_brief asks it first, before the brief's switch): the sellers' pages' end dates into the one table, the counted
    faults, ONE repair build started by the look itself (whatifs/enddates.py:start_monthly), no card of its own, and the month's lines
    in the monthly mail. A page that does not answer is tried again on the next days' ticks (at most three days, then said once in the monthly mail) and
    the month is NOT stamped done meanwhile: a red run is never shown green."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    from whatifs import enddates, comebacks
    if pause_state(clock=lambda: now)[0]: return      # his pause: no repair is bought (as tools/repair.py); the month stays open, so it runs by itself after his Resume
    stamped = str(S("MONTHLY_JOBS") or "")[:7] == mk
    if stamped and not enddates.retry_due(now): return
    v = enddates.miss()
    if v.get("days") and not v.get("told") and len(v["days"]) < enddates.TRY_DAYS and v["days"][-1] >= now.strftime("%Y-%m-%d"): return      # tried today: the next day's tick
    try:
        enddates.monthly(now=now, fetch=fetch)          # the sellers' pages: the table is rewritten, a miss records its day
        comebacks.monthly(now=now)                      # once a month: the counted faults of the Run_Log's WARN and ERROR lines
        enddates.start_monthly(now=now)                 # at most one repair build a month, started here
        if not FAKE:
            try:
                from whatifs import scout as _SC; _SC.offer(now=now)   # new models nobody knows: a log line and a monthly-mail line, never a card
            except Exception as e: log(f"the new-model lines were not noted ({scrub(e)[:120]})", "WARN")
        if enddates.miss_pending() and len(enddates.miss()["days"]) < enddates.TRY_DAYS:
            return                                      # not stamped green: tomorrow's tick tries the page again
        if enddates.miss_pending(): enddates.after_miss(now)      # three days tried: said once in the monthly mail
        else: enddates.monthly_mail(now=now)            # the month's lines (new models, pages) in one mail
    except Exception as e: log(f"end dates and counted faults skipped ({scrub(e)[:120]})", "WARN"); return
    set_setting("MONTHLY_JOBS", mk)


def monthly_brief():
    JOB["name"] = "brief"; st = store()
    monthly_jobs()      # the monthly jobs run before the brief's switch: they run even when the brief steps aside
    if not S("MONTHLY_BRIEF_ON", bool): log("monthly brief: steps aside (MONTHLY_BRIEF_ON FALSE) - no model call, no e-mail"); return      # ROLES B2 (item 636): nobody reads it
    from whatifs.models import learn_paused
    if learn_paused("the monthly brief"): flush_log(); return
    _all_rev = st.rows("Revenue_Log"); rev = [dict(r, month=G.month_key(r.get("month")) or r.get("month"), inr_received=G.money_num(r.get("inr_received"))) for r in _all_rev[-3:] if not (G._estimate_row(r) and any(not G._estimate_row(x) and G.month_key(x.get("month")) == G.month_key(r.get("month")) for x in _all_rev))]      # a month he typed counts its typed rows alone: its estimate is left out here too
    data = {"analytics": st.rows("Analytics")[-15:], "spend_month": G.own_spend_inr(), "cap": G.cap_inr(),      # v12 V4: his own money
            "revenue": rev,
            "lessons": [r for r in st.rows("Lessons") if not str(r.get("applies_to") or "").startswith("maker:")][-10:], "trends": [r["item"] for r in st.rows("Trend_Brief")[-15:]]}
    try:                                                        # v9: the experiments and the season feed the brief (recommendations only)
        data["experiments"] = st.rows("Experiments")[-8:]; data["season"] = st.rows("Season")[-8:]
        from whatifs import insights as INS                     # v9.1: role ROI and the retention map (report only)
        data["role_roi"] = INS.roi_summary(); data["retention_map"] = [r for r in st.rows("Retention_Map") if r.get("confidence") in ("high", "medium")][-30:]
    except Exception: pass
    from whatifs.models import ask_batch
    from whatifs.models import BatchOpen, EnvelopeFull
    try: txt = ask_batch("brief", P.fill(P.BRIEF, data=json.dumps(data, default=str)[:20000]) + ("\nEnd with ONE priority fix for next month (the single change most "
              "likely to raise click-through or retention, with the evidence), then a short list of other ideas. Recommend only: budget and visuals are never changed automatically."),
              "Write it.", want_json=False, fake_key="brief")
    except (EnvelopeFull, BatchOpen) as e: log(f"monthly brief skipped: {scrub(e)}", "WARN"); return
    try:
        from whatifs import lessons as LS
        ml = LS.monthly_lines()
        if ml: txt = str(txt) + "\n\n" + "\n".join(ml)
    except Exception as e: log(f"monthly brief: lesson book lines skipped: {scrub(e)[:100]}", "WARN")
    try:
        from whatifs import topickinds as TK
        kinds = TK.sentence()      # JOB K14: one sentence, written by code
        if kinds: txt = str(txt) + "\n\n" + kinds
    except Exception as e: log(f"monthly brief: the kinds of topic were skipped: {scrub(e)[:100]}", "WARN")
    NT.mail("monthly_brief", "Monthly brief", "<pre style='font-family:sans-serif;white-space:pre-wrap'>" + txt + "</pre>",
            dedupe_key=NT.said_key("monthly_brief", NT._india_day(), hashlib.sha1(str(txt).encode("utf-8")).hexdigest()[:12]))      # FINISHED BY FABLE (CA3-11; B4 (ii)): a second brief of one India day is its own row, the newest; the same brief twice is one

# ---------------- setup ----------------
def setup():
    JOB["name"] = "setup"; st = store()
    st.ensure_tabs()
    for tab, col in (("Revenue_Log", 0), ("Revenue_Log", 2), ("Settings", 1)):
        try: st.plain_text(tab, col)      # typed '2027-03' / '10:00' stay text, not dates
        except Exception as e: log(f"plain-text format for {tab} skipped: {scrub(e)}", "WARN")
    have = {r["key"] for r in st.rows("Settings")}
    st.append("Settings", [{"key": k, "value": v[0], "note": v[1]} for k, v in DEFAULTS.items() if k not in have])
    if env("OWNER_EMAIL") and not S("OPERATOR_EMAIL"): set_setting("OPERATOR_EMAIL", env("OWNER_EMAIL"))
    from whatifs.data import premise_rows, BANNED, strategy_rows
    if not st.rows("Premises"): st.append("Premises", premise_rows())
    if not st.rows("Banned"): st.append("Banned", [{"phrase": p, "reason": r} for p, r in BANNED])
    have_s = {r["name"] for r in st.rows("Strategies")}       # v8.2: also adds strategies introduced by newer versions (banter styles, reel formats) to an older Sheet
    new_s = [r for r in strategy_rows() if r["name"] not in have_s]
    if new_s: st.append("Strategies", new_s)
    PB.ensure_seed(st)                                         # v8.7: the research-graded playbook starts with its seed rules
    try:                                                       # v12 B10 (step 11): the duties true for every owner (a price that changes on a day, a re-read every 90 days)
        from whatifs.org import duties as DUT10; DUT10.seed(st)
    except Exception as x: log(f"duties seed skipped: {scrub(x)}", "WARN")
    from whatifs import show as SHOW
    SHOW.seed_characters(st)                                   # v9: the character bible (idempotent)
    try:                                                       # v9.2: an empty bench is filled here once (normal calls), so the first preview does not wait
        from whatifs import premise as PR
        if S("SETUP_FILLS_BENCH", bool) and S("PREMISE_BENCH_ON", bool) and not PR.bench_rows(): PR.refill_bench(force=True)
    except Exception as x: log(f"first bench fill skipped: {scrub(x)}", "WARN")
    try:                                                       # SEED (12 Dec): after the first bench fill, as in the daily learning job (once, by SEED_DONE)
        from whatifs import seedbook as SEED; SEED.daily()
    except Exception as x: log(f"seed step skipped: {scrub(x)}", "WARN")
    v810_upgrade(st)                                           # v8.10: Cast placeholders (owner overwrites), settings notes with the ₹4,000 cap
    try: v931_upgrade(st)                                      # v9.3.1
    except Exception as x: log(f"v9.3.1 default flips skipped: {scrub(x)}", "WARN")
    try: v94a_upgrade(st)                                      # v9.4a: the ₹4,700 cap
    except Exception as x: log(f"v9.4a cap move skipped: {scrub(x)}", "WARN")
    try: v10_upgrade(st)                                       # v10: ₹5,000 (specials)
    except Exception as x: log(f"v10 cap move skipped: {scrub(x)}", "WARN")
    try: v101_upgrade(st)                                      # v10.1: verified models, still size, Shorts cap
    except Exception as x: log(f"v10.1 flips skipped: {scrub(x)}", "WARN")
    try: v102_upgrade(st)                                      # v10.2: Kling 3.0, 4 animated scenes
    except Exception as x: log(f"v10.2 flips skipped: {scrub(x)}", "WARN")
    try: v11_upgrade(st)                                       # v11: the owner's November allowance
    except Exception as x: log(f"v11 flips skipped: {scrub(x)}", "WARN")
    try: v12_upgrade(st)                                         # v12: the owner's cadence (4 long videos a month, weekly)
    except Exception as x: log(f"v12 flips skipped: {scrub(x)}", "WARN")
    try: v12b6a_upgrade(st)                                      # v12 B6a: the writers' playbook cap (the owner's limits fit again)
    except Exception as x: log(f"v12 B6a flips skipped: {scrub(x)}", "WARN")
    try: v12b6b_upgrade(st)                                      # v12 B6b: the Council's playbook cap (its limits fit)
    except Exception as x: log(f"v12 B6b flips skipped: {scrub(x)}", "WARN")
    try: v12v1_upgrade(st)                                       # v12 V1: the viewer's seat defaults (9:00 at most, the promise first)
    except Exception as x: log(f"v12 V1 flips skipped: {scrub(x)}", "WARN")
    try: v12v2c_upgrade(st)                                      # v12 V2c: a Short shows no character, so it no longer waits for the character masters
    except Exception as x: log(f"v12 V2c flips skipped: {scrub(x)}", "WARN")
    try: beat_upgrade(st)                                        # THE BEAT SHEET: a Short's first sentence may end at 3.6 s and has about ten words, once
    except Exception as x: log(f"the first sentence's move skipped: {scrub(x)}", "WARN")
    try: voice_upgrade(st)                                       # LASTING VOICES: the cells that name an ElevenLabs voice ending on 31 December 2026, once
    except Exception as x: log(f"the voices' move skipped: {scrub(x)}", "WARN")
    try: clipprice_upgrade(st)                                   # T24a of job 26: the hero clip row and the PRICE cells at fal's true price, once
    except Exception as x: log(f"clip price move skipped: {scrub(x)}", "WARN")
    try: ladderprice_upgrade(st)                                 # JOB 30 E5: the living HeyGen rung of his ladder at fal's true price (0.10 -> 0.175), once
    except Exception as x: log(f"the ladder price's move skipped: {scrub(x)}", "WARN")
    try: waprice_upgrade(st)                                     # WhatsApp's two prices at Meta's true rate (1.0 -> 0.14), once
    except Exception as x: log(f"the WhatsApp prices' move skipped: {scrub(x)}", "WARN")
    try: usdinr_upgrade(st)                                      # JOB 30 E4: a dollar at the rupees his card really pays (99 -> 117), once
    except Exception as x: log(f"the dollar rate's move skipped: {scrub(x)}", "WARN")
    try: stillscap_upgrade(st)                                   # JOB 51: the stills proof's bound at its worst case at high detail (100 -> 70), once
    except Exception as x: log(f"the stills proof bound's move skipped: {scrub(x)}", "WARN")
    try: stillscap51_upgrade(st)                                 # JOB 52: then its bound with our plants looked at by Flash alone (70 -> 51), once
    except Exception as x: log(f"the stills proof bound's second move skipped: {scrub(x)}", "WARN")
    try: job56_upgrade(st)                                       # JOB 56: the 48-hour lines at YouTube's first test (100 -> 900, 1000 -> 1500), once
    except Exception as x: log(f"the 48-hour lines' move skipped: {scrub(x)}", "WARN")
    try: makeupfrom_upgrade(st)                                  # 23 Dec 2026: what December did not make is not laid on January ("" -> 2027-01), once
    except Exception as x: log(f"the make-up month's move skipped: {scrub(x)}", "WARN")
    try: rndtopics_upgrade(st)                                   # 23 Dec 2026: R&D's fifth standing topic where the cell holds the four of before, once
    except Exception as x: log(f"the standing topics' move skipped: {scrub(x)}", "WARN")
    try: localize_upgrade(st)                                    # 23 Dec 2026: Spanish, Portuguese and German first where the cell holds the old ranking, once
    except Exception as x: log(f"the languages' move skipped: {scrub(x)}", "WARN")
    try: noultra_upgrade(st)                                     # 25 Dec 2026 (item 1414): no plan of Rs 6,500 and no claim card of Google's credit on his Sheet, once
    except Exception as x: log(f"the dropped plan's move skipped: {scrub(x)}", "WARN")
    try: creditcard_upgrade(st)                                  # 26 Dec 2026: the claim card of Google's free credit has its day again where update 3 wrote "never", once
    except Exception as x: log(f"the credit card's date move skipped: {scrub(x)}", "WARN")
    try: v12drawn_upgrade(st)                                    # v12 DRAWN (P19): the talking cast off until DRAWN-b
    except Exception as x: log(f"v12 DRAWN flips skipped: {scrub(x)}", "WARN")
    try: v12drawnb_upgrade(st)                                   # v12 DRAWN-b (F-2): the talking cast on again - only his own lock, at its own shape
    except Exception as x: log(f"v12 DRAWN-b flips skipped: {scrub(x)}", "WARN")
    try: drift_upgrade(st)                                       # v12 DRIFT (review 7 (c)): the drift calls count as growth extras
    except Exception as x: log(f"v12 DRIFT flips skipped: {scrub(x)}", "WARN")
    try: m8_watch_upgrade(st)                                    # LIVE_AUDIT M8: four YouTube Help pages join the weekly page watch (after the drift move)
    except Exception as x: log(f"LIVE_AUDIT M8 move skipped: {scrub(x)}", "WARN")
    try: standards_move(st)                                      # the switch-on (29 Dec 2026): today's standard values over older ones, before the moves that ask STORY_ON
    except Exception as x: log(f"the standard values' move skipped: {scrub(x)}", "WARN")
    try: j3_short_formats(st)                                    # JOB 3: the Shorts are made in the formats of scenes from now on (once)
    except Exception as x: log(f"JOB 3 switch skipped: {scrub(x)}", "WARN")
    try: mix_c_move(st)                                          # THIRD PR T4: the decided mix A 42 / B 25 / C 33 reaches a Sheet whose JOB 3 move ran before C (once)
    except Exception as x: log(f"JOB 3 mix move skipped: {scrub(x)}", "WARN")
    try:
        from whatifs import looks as LK_; LK_.file_sheet()       # JOB 30 E6: the figure's sheet files itself from the sample run's record (while it is not set)
    except Exception as x: log(f"the look for the figure's sheet skipped: {type(x).__name__}", "WARN")
    try: stage1_form_d(st)                                       # STAGE 1 D1: the Shorts are made in form D from now on (once)
    except Exception as x: log(f"STAGE 1 form D move skipped: {scrub(x)}", "WARN")
    try: observatory_off_move(st)                                # 23 Dec 2026: the Observatory, which counts over several owners' channels, off on his Sheet (once)
    except Exception as x: log(f"the Observatory's off move skipped: {scrub(x)}", "WARN")
    try: niche_move(st)                                          # 26 Dec 2026: the long story niche's channels and search words, the old shelf to 0 (once)
    except Exception as x: log(f"the niche's move skipped: {scrub(x)}", "WARN")
    try: fundoff_move(st)                                        # 26 Dec 2026: the pocket held back for a hit's follow-ups closes, the month's money is the long films' (once)
    except Exception as x: log(f"the pocket's off move skipped: {scrub(x)}", "WARN")
    try: n3_price_rows(st)                                       # JOB 2B N3: the two live Gemini ids get their price rows from Google's page
    except Exception as x: log(f"JOB 2B N3 move skipped: {scrub(x)}", "WARN")
    try: roles_b2_upgrade(st)                                    # ROLES B2 (item 636): the pre-mortem and the auditor step aside on his Sheet (once)
    except Exception as x: log(f"ROLES B2 move skipped: {scrub(x)}", "WARN")
    try: opt_upgrade(st)                                         # RUL-GJ J12-7: the optimizer's calls count as growth extras (after the drift flip: it moves the drift default)
    except Exception as x: log(f"v12 B8 14b flips skipped: {scrub(x)}", "WARN")
    try: replay_upgrade(st)                                      # FX-E2 (RVD_E LOW-3): the card replay's calls count as growth extras (after the optimizer flip: it moves the optimizer default)
    except Exception as x: log(f"v12 F309 replay flip skipped: {scrub(x)}", "WARN")
    try: v12v2cb_upgrade(st)                                     # v12 V2c-b: the Shorts cadence is set in weeks now (3 a week, 12 a month); the old cells are marked
    except Exception as x: log(f"v12 V2c-b move skipped: {scrub(x)}", "WARN")
    try: v12v2cb2_upgrade(st)                                    # v12 V2c-b2: 'made' is a field of a Short's record now; the Shorts an older job made get it once
    except Exception as x: log(f"v12 V2c-b2 move skipped: {scrub(x)}", "WARN")
    try: v12v2cb2b_upgrade(st)                                   # v12 V2c-b2b: no cut-down reels; the pilot Shorts and the special reels are paused; the dead cells are marked
    except Exception as x: log(f"v12 V2c-b2b move skipped: {scrub(x)}", "WARN")
    try: v12v2d_upgrade(st)                                      # v12 V2d: the hero clip model picked by value; the writing allowance without the cut-downs' call; the flat voice allowance retired
    except Exception as x: log(f"v12 V2d move skipped: {scrub(x)}", "WARN")
    try: v12v2db_upgrade(st)                                     # v12 V2d-b: the living model leaves the one licensed for research only
    except Exception as x: log(f"v12 V2d-b move skipped: {scrub(x)}", "WARN")
    try: retired_marks(st)                                       # TOOLS PART B TO4: a cell no code reads any more is marked RETIRED on his Sheet (HUMOUR_SHARE)
    except Exception as x: log(f"the retired cells were not marked: {scrub(x)}", "WARN")
    try: v12v2b_upgrade(st)                                      # v12 V2b: F3 joins the mix (the shares 60 / 20 / 20, his own values stay)
    except Exception as x: log(f"v12 V2b move skipped: {scrub(x)}", "WARN")
    try: v12v4_upgrade(st)                                      # v12 V4: the two spin-offs paused, the Max credit's old end date cleared (his own values stay)
    except Exception as x: log(f"v12 V4 one-time move skipped: {scrub(x)}", "WARN")
    try:                                                         # v12: the founding knowledge is in the Palace from the first run
        from whatifs.org import palace as PAL, runner as ORGR; PAL.maintain(st); ORGR.install(st)
    except Exception as x: log(f"palace seed skipped: {scrub(x)}", "WARN")
    status("sheet_ready", True, f"{len(TABS)} tabs")
    try:                                                         # 23 Dec 2026: films go only to the channel this Setup ran with
        why = PUB.mark_channel()
        if why and env("G_REFRESH_YT"): PUB.tell_channel(why)    # 24 Dec 2026: he reads at once which channel the new key opens
    except Exception as x: log(f"the YouTube channel was not marked: {scrub(x)}", "WARN")
    from whatifs import launch as LA                                      # v9.3.1: the audit is only needed when the upload check found a lock
    status("youtube_api_audit", audit_state() == "approved" or LA.lock_state() != "on", AUDIT_WORDS[audit_state()] if LA.lock_state() == "on" else "not needed: YouTube lifted the private lock on 2 Nov 2026 (the upload check confirms it on this project)")      # v8.4: the audit form has its own Setup_Status row, so it cannot be forgotten
    if not FAKE:
        from whatifs.models import selftest
        selftest()
        try:
            ch = PUB.yt_channel(); status("youtube_connected", bool(ch.get("id")), ch.get("snippet", {}).get("title", ""))
            lv = ch.get("status", {}).get("longUploadsStatus", "")
            status("youtube_phone_verified", lv in ("allowed", "eligible"), lv or "unknown - verify at youtube.com/verify")
        except Exception as e: status("youtube_connected", False, str(e)[:300])
        try:
            from whatifs.models import AH; r = requests.get("https://api.anthropic.com/v1/models", headers=AH(), timeout=20)      # v12 DRIFT S6 step 17: the header is typed in ONE place
            status("anthropic_key", r.status_code == 200, r.status_code)
        except Exception as e: status("anthropic_key", False, str(e))
        try:
            from whatifs.media import still
            p, u = still("a small blue marble on black velvet", "fal_test.jpg", "setup", seed="t", w=256, h=256)
            status("fal_works", os.path.exists(p), "test image made")
        except Exception as e: status("fal_works", False, str(e)[:300])
        if S("META_ON", bool): _meta_ids()
        status("pexels_key", bool(env("PEXELS_KEY")), "optional")
        if str(S("TTS_ENGINE")).strip().lower() == "gemini":   # v8.10: which cast voices this key can really use (about Rs 0.1)
            try:
                from whatifs.tts_gemini import voice_check, tts_model
                okn, tot, probs = voice_check(); status("gemini_tts_voices", okn == tot and tot > 0, f"model {tts_model()}: {okn}/{tot} cast voices work" + (f"; {'; '.join(probs[:3])}" if probs else ""))
            except Exception as e: status("gemini_tts_voices", False, str(e)[:300])
    flush_log()

def _meta_ids():
    try:
        k = env("META_PAGE_KEY"); GV = PUB.gv()
        me = requests.get(GV + "me", headers={"Authorization": "Bearer " + k}, params={"fields": "id,name,instagram_business_account"}, timeout=30).json()
        if "id" in me: set_setting("FB_PAGE_ID", me["id"])
        ig = (me.get("instagram_business_account") or {}).get("id")
        if ig: set_setting("IG_USER_ID", ig)
        status("meta_connected", bool(me.get("id") and ig), json.dumps({"page": me.get("name"), "ig": ig, "graph": PUB.graph_version()}))
        try:   # v7.3: posts from an app in Development mode are seen only by the app's own team
            app = requests.get(GV + "app", headers={"Authorization": "Bearer " + k}, timeout=30).json()
            live = requests.get(GV + str(app.get("id", "")), headers={"Authorization": "Bearer " + k}, params={"fields": "name,app_mode"}, timeout=30).json() if app.get("id") else {}
            mode = str(live.get("app_mode") or "").lower()
            if mode: status("meta_app_live", mode == "live", mode + (" - switch the app to Live" if mode != "live" else ""))
            else: status("meta_app_live", True, "informational: a Page token cannot read App Mode; check once in developers.facebook.com that the app is Published/Live")
        except Exception as e: status("meta_app_live", True, "informational: App Mode not readable with a Page token (" + str(e)[:120] + "); check the Meta dashboard once")
    except Exception as e: status("meta_connected", False, str(e)[:300])

