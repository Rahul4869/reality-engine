"""Entry point for every GitHub workflow: python -m whatifs.cli <command>. See docs/CURRENT/SYSTEM.md."""
import sys, os, json, traceback
from whatifs.core import FAKE, JOB, log, flush_log
SPECIAL_KINDS = ("cast_intro", "special", "casefiles", "compilation", "short", "judge", "set", "ownshort")      # M0: the kinds `special` makes (main below); any other is refused before an import

def _special_kind(argv):
    """M0: the word after --kind; "special" when there is no --kind, "" when --kind is the last word."""
    if "--kind" not in argv: return "special"
    i = argv.index("--kind") + 1
    return argv[i] if i < len(argv) else ""

def _on_stop(signum, frame):
    """v8.3: GitHub cancels a job with SIGTERM / SIGINT. Write the spend and the log first, so a cancelled or timed-out job never loses its Cost_Log rows."""
    try:
        from whatifs.core import flush_costs
        flush_costs(); flush_log()
        from whatifs import publish as PUB; PUB.round_end()      # K77: what the stopped round had no time to look at comes first in the next (never raises)
    finally:
        os._exit(143)

def _refuse(why):
    """A trial film he asked for that is not begun: said, and the job ends red (silence.leave)."""
    from whatifs import silence as SIL
    print(f"refused: {why} - nothing was made, nothing was paid"); SIL.leave(why)

def research_round():
    """v12 B5: the first part of the daily learning job - R&D's daily run (the free collectors and the research agenda), its weekly deep research when
    due (paid, inside the R&D cap; an owner question makes it P0), then the Review Board whenever a research memo waits. A failure here is recorded
    by the department runner and never stops the learning job."""
    from whatifs.org import runner as ORG, rnd as RND, board as BRD
    from whatifs import smallwatch as SWT, models as MD
    try: SWT.purge()                                                            # III.E.4: other channels' figures go at 21 days - first, paused or not, whatever SMALL_WATCH_ON says
    except Exception as e: log(f"the 21-day purge of other channels' figures failed: {e}", "WARN")
    try: ORG.work("D2", "daily", "", RND.daily)
    except Exception as x: log(f"R&D daily run failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    try:
        if RND.deep_due() and not MD.learn_paused("the weekly research"): ORG.run("D2", "weekly", RND.deep, budget="org", urgency="P0" if RND.p0_waiting() else "P1")
    except ORG.CapReached as x: log(f"R&D weekly research waits: {x}", "WARN")
    except Exception as x: log(f"R&D weekly research failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    from whatifs import observatory as OBS                                      # v12 V5 step 6: after the weekly block, before the Board's
    try: OBS.purge()                                                            # on EVERY research round, whatever OBSERVATORY_ON says (REVIEW CHANGE 7 c)
    except Exception as e: log(f"the Observatory's purge failed: {e}", "WARN")
    try:
        if OBS.due() and not MD.learn_paused("the Observatory's week"): ORG.run("D2", "observe", OBS.run, budget="org")
    except ORG.CapReached as x: log(f"the Observatory waits: {x}", "WARN")
    except Exception as x: log(f"the Observatory's weekly run failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    try:
        if BRD.due() and not MD.learn_paused("the Review Board") and not MD.wait_over("the Review Board"): ORG.run("D3", "assess", BRD.assess, budget="org")
    except ORG.CapReached as x: log(f"Review Board waits: {x}", "WARN")
    except Exception as x: log(f"Review Board session failed: {type(x).__name__}: {str(x)[:160]}", "WARN")

def council_round():
    """v12 B6b: the Council's round in the daily learning job, after the Review Board and before Strategy. When a session is due the memos stranded above
    the Council come back first, then ONE session runs under the department contract (paid thinking inside the Council's cap; an owner question makes it
    P0). Returns at once with the Council off or the channel paused (a decision for a channel that makes nothing could never be verified). A failure is
    recorded by the runner and never stops the job."""
    from whatifs.org import runner as ORG, council as COUNCIL
    from whatifs.manage import paused
    try:
        if not COUNCIL.on() or paused() or not COUNCIL.due(): return False
        from whatifs.models import wait_over
        if wait_over("the Council's session", 8): return False
        COUNCIL.take_up()
        ORG.run("C", "session", COUNCIL.session, budget="org", urgency=COUNCIL.urgency())
        return True
    except ORG.CapReached as x: log(f"the Council waits: {x}", "WARN")
    except Exception as x: log(f"the Council's session failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    return False

def strategy_round():
    """v12 V4: the CEO's round inside the daily learning job, right after Growth & Learning's run: Finance's watch (D11). It returns at once unless the
    CEO is on (STRATEGY_ON), the Execution Engine is on (with the organisation or the engine off a decision could never become a ticket) and the
    channel is not paused (no decision for a channel that makes nothing; the first round after counts what arrived). Each run in its own try: a
    failure is recorded by the department runner and logged, never raised."""
    from whatifs.core import S
    from whatifs.org import runner as ORG, execute as EX, finance as FIN, strategy as STR
    from whatifs.manage import paused
    if not S("STRATEGY_ON", bool) or not EX.on() or paused(): return False
    try: ORG.run("D11", "watch", FIN.watch)
    except Exception as x: log(f"Finance watch failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    try: ORG.run("D1", "review", STR.review, settle=STR.stamp_resent)      # U1 fix 210: "resent" is stamped only after the runner wrote the ticket
    except Exception as x: log(f"Strategy review failed: {type(x).__name__}: {str(x)[:160]}", "WARN")
    try: STR.tell()                                                                         # level-triggered: a decision whose ticket is on tab Memos is told once
    except Exception as x: log(f"Strategy's message was not sent: {type(x).__name__}: {str(x)[:160]}", "WARN")
    return True

def council_catch_up():
    """v12 B6b: the script gate judges council_held, but only the daily learning job runs the Council's round - a dropped cron, or a Council switched
    back on after days, would HOLD a video for a session any job can run. A production job that would meet an overdue session runs it first
    (level-triggered: nothing happens while the learning job keeps its schedule). Never stops the production."""
    try:
        from whatifs.org import council as COUNCIL
        if COUNCIL.overdue():
            log("the Council's session is overdue (the daily learning job missed it): this production job runs it first", "WARN"); council_round()
    except Exception as x: log(f"the Council's catch-up skipped: {type(x).__name__}: {str(x)[:160]}", "WARN")

def strategy_catch_up():
    """v12 V4: the script gate judges strategy_live, but only the daily learning job runs the round - a production job that would meet a stale review
    (or a decision standing as text) runs the round first. Never stops the production."""
    try:
        from whatifs.org import strategy as STR
        if [p for p in STR.live_issues()[0] if not p.startswith(STR.ROUND_CLOSES_NOT)]:      # RUL-U3af 4: an act-or-explain issue is closed by a ticket or a reason, never by the round
            log("Strategy's round is overdue: this production job runs it first", "WARN"); strategy_round()
    except Exception as x: log(f"Strategy catch-up skipped: {type(x).__name__}: {str(x)[:160]}", "WARN")

def learning_catch_up():
    """v12 B8: the script gate judges learning_due, but only the daily learning job runs the learning loop's pass - a production job that finds the
    last pass (LEARN_DAILY_AT) older than 26 h runs it first, before the gate (level-triggered). Never stops the production."""
    try:
        from whatifs.core import S, parse_iso, now_utc
        from whatifs.org import learning as LRN
        last = S("LEARN_DAILY_AT")
        if LRN.on() and (not last or (now_utc() - parse_iso(last)).total_seconds() > 26 * 3600):
            log("the learning loop's daily pass is late: this production job runs it first", "WARN"); LRN.daily()
        elif LRN.on():                                              # PATCH2 E6 (vi): a pass that is not late laid no seed either - the craft cards' seed is laid whatever the deploy order (idempotent, never overwrites)
            from whatifs.org import craftbook as CARDS
            n = CARDS.seed()
            if n: log(f"the craft cards' seed was missing though the daily pass is not late: {n} card(s) laid before the gate", "WARN")
    except Exception as x:
        from whatifs.core import scrub
        log(f"Learning catch-up skipped: {type(x).__name__}: {scrub(str(x))[:160]}", "WARN")
    librarian_round(8)                                              # the week's half: its own try, inside librarian_round

def librarian_round(days=7):
    """v12 B8: the Librarian's weekly run (L), under the runner as D2's weekly run is: in the daily learning job when L's last run is `days` old or
    more, and from a production job's catch-up (8 days) before the gate. Never stops the job."""
    try:
        from whatifs.org import runner as ORG, librarian as LIB
        last, _age = LIB.last_run_days()
        if LIB.on() and (last is None or last >= days): ORG.work("L", "librarian", "", LIB.week, measure=lambda o: dict(o or {}))
    except Exception as x:
        from whatifs.core import scrub
        log(f"the Librarian's week failed: {type(x).__name__}: {scrub(str(x))[:160]}", "WARN")

def parts_round():
    """PART O O5n: every paid part earns its place - the monthly round (whatifs/org/earn.py), by code alone. Never stops the job."""
    try:
        from whatifs.org import earn as EARN
        EARN.month_round()
    except Exception as x:
        from whatifs.core import scrub
        log(f"the paid parts' month was not weighed: {type(x).__name__}: {scrub(str(x))[:160]}", "WARN")

def research_catch_up():
    """v12 B5: the script gate judges research_cadence, but only the daily learning job ran the round - a dropped cron, or an organisation switched
    back on after days, would HOLD a video for work any job can do. A production job that would meet a stale round runs it first (level-triggered:
    nothing happens while the learning job keeps its schedule). Never stops the production."""
    try:
        from whatifs.org import rnd as RND
        if RND.round_overdue():
            log("R&D's round is overdue (the daily learning job missed it): this production job runs it first", "WARN"); research_round()
    except Exception as x: log(f"R&D catch-up skipped: {type(x).__name__}: {str(x)[:160]}", "WARN")

PRIVATE = ("path", "file", "cover", "drive")      # MEND 4: what no print of a result carries - Actions' log is public, and these are the addresses of his private files
WORDS = ("title", "premise", "script", "line_map", "stranger", "draft")      # G2 (22 Dec 2026): nor the words of a film that is not out yet: they are on its row of his Sheet
def _shown(res):
    """A result as this job may print it: no address of his files (PRIVATE), no word of the film (WORDS; core.hushed in what is left)."""
    from whatifs.core import hushed
    return {k: hushed(v) if isinstance(v, str) else v for k, v in (res or {}).items() if k not in PRIVATE + WORDS}

def _stories_in_pause():
    """GAP A row 1 (24 Dec 2026): may preprod start in his pause, for the stories the free credit writes ahead? What cannot be read = no."""
    try: from whatifs.org import finance as FIN; return FIN.ahead_in_pause()
    except Exception as e: log(f"the credit could not be read, the pause holds ({type(e).__name__})", "WARN"); return False

PAID_JOBS = ("produce", "special", "preprod", "fixheld", "bakeoff", "learn", "research", "trends", "brief", "voices", "salvo", "preview", "remix", "floorkit", "sheets")      # JOB 62 part 7: the jobs that may pay

def peak(cmd):
    """JOB 62 part 7: at the end of every paid job, its highest memory - this process and the largest program it ran (ffmpeg) - in MB, in the run log and on the job's page. Never raises."""
    try:
        import resource
        me, kid = (round(resource.getrusage(w).ru_maxrss / 1024) for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
        line = f"highest memory of this {cmd} job: {me} MB in Python, {kid} MB in the largest program it ran"
        from whatifs import core as C      # never on stdout, so never through log(): a job's last printed line is read by its workflow (special --check, the runner's JSON)
        with C._lock: C._logbuf.append({"ts": C.iso(), "job": JOB["name"], "episode_id": JOB["episode"], "level": "INFO", "message": line})
        print(line, file=sys.stderr)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f: f.write(line + "\n")
        return me, kid
    except Exception as x: print(f"the job's highest memory was not read ({type(x).__name__})", file=sys.stderr); return None

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tick"
    JOB["name"] = cmd
    try:
        import signal; signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)
    except Exception: pass
    if cmd == "special" and _special_kind(sys.argv) not in SPECIAL_KINDS:      # M0: an unknown kind is refused before the pause, an import or a key is read
        print(f"refused: unknown kind {_special_kind(sys.argv)!r} - known: {', '.join(SPECIAL_KINDS)}"); sys.exit(2)
    rehearse = "--rehearse" in sys.argv; trial = rehearse and cmd == "special" and _special_kind(sys.argv) == "short"      # THE TRIAL SHORT (his item 1021): made by hand while he is paused, never sent (shorts2.run)
    lone = rehearse and cmd == "special" and _special_kind(sys.argv) == "set"      # the one long film that LONG_ALONE names, by hand while he is paused (setfilm.run)
    lone = lone or rehearse and cmd == "special" and _special_kind(sys.argv) == "ownshort"      # 31 Dec 2026: one own Short by hand while he is paused, as for the set (ownshort.run)
    fig, _, tale = (sys.argv[sys.argv.index("--own") + 1:] or [""])[0].partition(" ") if "--own" in sys.argv else ("0", "", "")      # "450 <id>" = that story of the shelf (storyshort.PICKED); "450" = one it writes now
    try: own = float(fig)      # the trial film the pipeline invents itself, with the figure he said for it (shorts2.run)
    except ValueError: own = -1.0
    import time; os.environ.setdefault("WI_JOB_T0", str(time.time()))      # row 19 (23 Dec 2026): when this job began (topicroad.first_proof asks how much of its hour is left)
    from whatifs import core as _C
    if cmd not in ("setup", "demo", "restore") and not (cmd == "rehearsal" and _C.FAKE):      # the free rehearsal begins on an empty Sheet and sets it up itself
        from whatifs import caretaker as _CTK; _CTK.guard_settings()
    from whatifs import cellmoves as CELLS; CELLS.first_job(cmd)      # the open rows, row 15 (23 Dec 2026): the new settings of a Merge reach his Sheet before the first job works with them, paused or not
    from whatifs import unwatched as UNW; UNW.check_spend(cmd)      # BOARD row 18 (24 Dec 2026): a Sheet restored from a backup never makes the month's spent money look unspent
    try:                                                       # v10.1b: PAUSED also stops the paid side jobs that run on their own schedule
        from whatifs.manage import paused as _paused           # (hand-started ones still run: cast intro, Script Preview, sheets, upload check)
        if rehearse and not ((trial or lone) and _paused()):
            from whatifs import comicfilm as _CF      # 2 Jan 2027 (desk 6): the one comic film the cell names is made beside the running pipeline too: same queue (special.yml, group film), same money stops, and it goes up private
            if not (lone and _special_kind(sys.argv) == "set" and _CF.one_named()):
                _refuse("--rehearse makes one trial Short (special --kind short), the one long film the cell LONG_ALONE names (--kind set) or one own Short (--kind ownshort), and only while the pipeline is paused (a film named as: comic <name>, also while it runs)"); return
        if "--own" in sys.argv:
            from whatifs.governor import STORY_TRIAL_MOST_INR as MOST
            if not (trial and 0 < own <= MOST): _refuse(f"--own goes with --rehearse and needs the rupees the owner said for this film, at most {MOST:.0f}"); return
        from whatifs import storyshort as STY_T
        from whatifs.core import S as _S3
        if trial and STY_T.on() and not _S3("STORY_3D_ON", bool): _refuse("a trial Short is made in 3D pictures, and the cell STORY_3D_ON is FALSE"); return
        if trial:                                              # his rule (item 1081): a scene he feels comes before the next whole paid film - said here, before the maker and the judge's looks after it
            from whatifs.publicdoor import felt_lock; why_t = felt_lock()
            if why_t: _refuse(why_t); return
        if _paused() and not trial and not lone and ((cmd == "preprod" and not _stories_in_pause()) or (cmd == "special" and "--if-due" in sys.argv)
                          or (cmd in ("special", "produce") and "--check" not in sys.argv and "--force" not in sys.argv)):      # PATCH2 O7: no `pilot` - main has no such command (its step was dropped); T18 (job 26, F48): every paid kind and produce wait in a pause unless he runs it by hand with --force
            print("paused - nothing to do"); return
    except Exception:
        if rehearse: raise                                    # the pause could not be read: no trial
    dead = False
    try:
        if cmd == "setup":
            if "--ask" in sys.argv:                                      # v12 B10 step 12 (d): the settings a buyer must give, asked one by one (or --answers <file>); a missing answer is named
                from whatifs import buyer as BUYER; got = BUYER.run(sys.argv[2:]); print(f"SETUP ASK: GREEN ({len(got)} answers set)")
            else:
                from whatifs.manage import setup; setup()
        elif cmd == "demo":                                              # v12 B10 step 12 (c): one long video and one Short, offline, no key, into demo/ (--out <folder>)
            from tools import demo as DEMO
            out = os.path.abspath(DEMO.out_dir(sys.argv[2:]))
            if os.environ.get("WI_DEMO_CHILD"):                          # the child process: core read WI_FAKE when it was imported, so fake mode is set for the child, never here
                DEMO.run(out)
            else:
                import subprocess
                DEMO.prepare(out); env = DEMO.child_env(os.environ, out)
                env["WI_FAKE"] = "1"
                sys.exit(subprocess.call([sys.executable, "-m", "whatifs.cli", "demo", "--out", out], env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        elif cmd == "voices":
            from whatifs import storyshort as STY
            if STY.on(): print("no voice sample is bought: the voice pick belonged to the older long videos (STORY_ON)")
            else: from whatifs.voice_lab import main as vl; vl()
        elif cmd == "tick":
            from whatifs.manage import tick
            from whatifs import core as _core, notify as _NT
            from whatifs import quietday as QD; t0 = _core.now_utc()     # BATTLE A1: nothing due (the last full pass said until when): only what may never wait, one billed minute
            if QD.light():
                from whatifs.manage import light_pass
                tick = lambda: light_pass()
            from whatifs import publish as _PUB; _PUB.round_start()     # one round: one look at YouTube for up to 50 videos, and its own clock
            _NT.DEFER[0] = True                                         # finish-7dec 11: a card the tick writes is published once, when it returns - never once a card
            try: a = tick(); _NT.show()
            finally: _PUB.round_end(); _NT.DEFER[0] = False; log("sheet calls: " + json.dumps(_core.sheet_calls()))      # RULING_B10D D4 (B-SF 2): the tick's own count goes to the Run_Log, where firstrun reads it - on every way out of tick
            print("ACTION", json.dumps(a)); _NT.third_road(); _NT.test_bell()            # C1: an alarm that reached him on no road goes to GitHub, one that is healthy again is marked settled there
            try:                                                        # PR10: how many inputs of his the Worker keeps - the owner_inbox job is skipped only on a counted 0
                from whatifs import dash as _dash; inbox = _dash.kept()
            except Exception: inbox = "?"
            if a["action"] != "quiet": QD.after(a["action"], t0)
            open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a").write(f"action={a['action']}\nslot={a.get('slot','')}\nepisode={a.get('episode','')}\ninbox={inbox}\n")
        elif cmd == "produce":
            from whatifs.episode import produce
            from whatifs import publicdoor as DOOR_
            ok_j, why_j = DOOR_.may_start("long")                       # T12 of job 26: THE question before any paid start, the catch-ups included
            if not ok_j:
                print(json.dumps({"ok": False, "skipped": "judge_void"})); return
            research_catch_up()                                         # v12 B5: never hold a video for a research round this job can run itself
            council_catch_up()                                          # v12 B6b: nor for the Council's session
            strategy_catch_up()                                         # v12 V4: nor for Strategy's round
            learning_catch_up()                                         # v12 B8: nor for the learning loop's daily pass
            slot = sys.argv[2]; res = produce(slot)
            print(json.dumps({k: res.get(k) for k in ("ok", "episode", "yt")}, default=str))      # no title or file names in the public log
        elif cmd == "release1":                                         # the long video's release step (v12 V2c-b2b: one step - no cut-down reels follow)
            from whatifs.manage import release; release(sys.argv[2], cmd)
        elif cmd == "trends":
            from whatifs.manage import trend_scout, m_trends; from whatifs.org import runner as ORG10; from whatifs.models import learn_paused
            if learn_paused(): trend_scout()                             # his pause: its free looks alone - no department run, so no run is judged for what it was not let to ask
            else: ORG10.work("D2", "trends", "", lambda b: trend_scout(), measure=m_trends)
        elif cmd == "learn":
            from whatifs.manage import learn, money_check
            from whatifs.org import runner as ORG, wraps as WR          # v12: the daily learning job is the Growth & Learning department's run
            from whatifs import core as _core
            try: _core.store().hold((), _core.TICK_READ_KEEP_S)         # BATTLE A1: a tab read once is reused for a minute, as in the clock (this run asked Google for the same tabs again every ten seconds, at 50 reads a minute); its own writes still forget their tab
            except Exception as x: log(f"the learning run's reads are not kept: {x}", "WARN")
            research_round(); council_round()                           # v12 B5: R&D and the Review Board run first; v12 B6b: then the Council
            ORG.work("D10", "daily", "", lambda b: learn(), measure=WR.m_learn); strategy_round(); librarian_round(); ORG.daily_check(); money_check()      # v12 V4: then the CEO's round
            parts_round()                                               # PART O O5n: once a month, every paid part weighed by code alone
        elif cmd == "brief":
            from whatifs.manage import monthly_brief; monthly_brief()
        elif cmd == "research":                                          # v12 B10 (issue 44): the hand-started topic brief is an R&D run like every other
            from whatifs import research as RS92
            from whatifs.org import runner as ORG
            ORG.work("D2", "brief", "", lambda b: RS92.main(), measure=RS92.m_brief)
        elif cmd == "cutmap":
            if len(sys.argv) < 3: raise SystemExit("usage: python -m whatifs.cli cutmap <episode folder>")
            from whatifs.cutmap import main as cm; cm(sys.argv[2])
        elif cmd == "floorkit":                                          # v12 V1c (the judged floor): the video the owner rejected becomes the canary's kit, once
            from whatifs.org import floor as FLR
            from whatifs import notify as NT
            from whatifs.core import WORK
            if len(sys.argv) > 2: src, yt = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")      # the tests and an offline run: a local file
            else:                                                      # the workflow "Floor kit": the link and the id are read from its event file - never printed or logged
                ev = json.load(open(os.environ["GITHUB_EVENT_PATH"]))["inputs"]; src = ev.get("link") or ""; yt = ev.get("yt") or ""
            if src:
                os.makedirs(WORK, exist_ok=True)
                sha = FLR.make_kit(FLR.fetch(src, os.path.join(WORK, "kit_src.mp4")), yt=yt)
                NT.send("floor_kit", f"The first-time-viewer check has its reference: the first minute of the video you gave is filed ({sha[:8]}). You can stop sharing the file now.",
                        tier="now", expires_h=72, dedupe_key=f"floorkit|{sha[:8]}")
            if len(sys.argv) <= 2 or (len(sys.argv) > 4 and sys.argv[4] == "pilot"):      # audit F11: the workflow run (and a test that asks for it) measures the judges on the kit
                p = FLR.pilot()
                held = FLR.fail_holds()                                   # code review C18 (2): the hold cell read AFTER the pilot - the notice says what the code will do
                if p.get("measured"):
                    said = f"were measured on the reference alone: they named the real minute over its frozen picture in {round(p['q'] * p['answers'])} of {p['answers']} answers."
                    then = ("From now a video they refuse is held for your tap." if held else "That is not enough to hold a video on their word: a video they refuse comes to you first and is published after your silence.")
                else:                                                     # its cap reached, a family down, too few answers: nothing was measured and nothing changes
                    said = "could not be measured on the reference alone (" + (f"only {p['answers']} answers came back" if p["answers"] else "they could not be asked") + "). Nothing changes."
                    then = ("A video they refuse is still held for your tap." if held else "A video they refuse still comes to you first and is published after your silence.")
                from whatifs.core import S as _S
                paid = f"This month's pilots have cost Rs {FLR.pilot_inr():.0f} of Rs {_S('VIEW_FLOOR_PILOT_CAP_INR', float):.0f}."      # code review C18 (8), RULINGS_U1c 4.3: the rupees, in both wordings
                NT.send("floor_kit", f"The first-time viewers {said} {then} {paid} Nothing is needed from you.", tier="now", expires_h=72, dedupe_key=f"floorpilot|{p['month']}|{p['answers']}|{p['q']}|{held}")
        elif cmd == "look_kit":                                         # v12 DRAWN-b L1b: his reference sheets become the look bar's kit (cell LOOK_REFS), once; no message
            from whatifs.org import look as LOOK
            parts = [a.rsplit("|", 2) for a in sys.argv[2:]]
            if not parts or any(len(x) != 3 for x in parts): raise SystemExit('usage: python -m whatifs.cli look_kit "<path>|<name>|<key,key,...>" ...')
            LOOK.make_kit([(p, n, ks.split(",")) for p, n, ks in parts])
        elif cmd == "lookkit":                                          # finish-7dec 8b: the look kit filed online from his phone (workflow "Floor kit", task lookkit)
            from whatifs.org import look as LOOK
            from whatifs import notify as NT
            if len(sys.argv) > 2: said = " ".join(sys.argv[2:])        # the tests and an offline run
            else: said = json.load(open(os.environ["GITHUB_EVENT_PATH"]))["inputs"].get("link") or ""      # the links are read from the event file - never printed
            line = LOOK.door(said); print(line)
            from whatifs.core import iso as _iso
            NT.send("floor_kit", line + " You can stop sharing the pictures now.", tier="now", expires_h=72, dedupe_key=f"lookkit|{LOOK.filed()}|{_iso()[:13]}")
        elif cmd == "abtest":
            from whatifs.tableread import abtest_main; abtest_main()
        elif cmd == "fixheld":
            from whatifs.episode import fix_held
            import re
            m = re.match(r"^FIX (EP\w+)$", (sys.argv[2] if len(sys.argv) > 2 else "").strip())
            if not m: raise SystemExit("usage: python -m whatifs.cli fixheld 'FIX <episode id>'")
            res = fix_held(m.group(1)); print(json.dumps({k: res.get(k) for k in ("ok", "held", "episode", "yt", "problems")}, default=str))
        elif cmd == "prready":                                            # v8.9: change-ready email with a one-click merge link
            from whatifs.manage import pr_ready; pr_ready()
        elif cmd == "preview":                                            # v8.10: Script Preview (scout + writers' room only, emailed as a DRAFT)
            from whatifs.preview import run as pv; print(json.dumps(pv(), default=str)[:300])
        elif cmd == "sheets":                                             # v9: the one-time character sheets (manual workflow only, lifetime image cap)
            from whatifs.core import S as _S
            from whatifs import storyshort as STY
            if STY.on(): print("refused: the old cast's portraits belong to the older long videos and reels, which rest (STORY_ON)")
            elif str(_S("STYLE_SAMPLES_REQUEST") or "").upper() == "TRUE":      # v10.2: the first run shows the cast in 3 looks; the owner taps one
                from whatifs.sheets import style_samples as ss; print(json.dumps({k: v for k, v in (ss() or {}).items() if k not in PRIVATE}, default=str))
            else:
                from whatifs.sheets import run as sh; print(json.dumps(sh(), default=str))
        elif cmd == "previewdecide":
            from whatifs.preview import decide, closing
            t15 = sys.argv[2] if len(sys.argv) > 2 else ""; out15 = decide(t15); print(out15)
            gh15 = os.environ.get("GITHUB_OUTPUT")                       # finish-7dec 15: the words preview.yml closes his issue with (true for the kind he answered)
            if gh15: open(gh15, "a", encoding="utf-8").write("close=" + closing(t15, out15).replace("\n", " ") + "\n")
        elif cmd == "voicecheck":                                         # v8.10: which Gemini voices this key can use
            from whatifs.tts_gemini import voice_check; print(voice_check())
        elif cmd == "models":
            from whatifs.models import discover_models; print(discover_models())
        elif cmd == "rehearsal":
            from tools.rehearsal import run; run()
        elif cmd == "firstrun":                                          # v12 B10 step 10: the first-run verification is code (issues 18, 92, 117, 212, 214)
            from whatifs import firstrun as FR
            rows = FR.check()
            for r in rows: print(f"{'ok ' if r['ok'] else 'RED'} {r['line']}")
            red = [r for r in rows if not r["ok"]]
            if red: print(f"FIRST RUN: RED - {red[0]['line']}"); sys.exit(1)
            print(f"FIRST RUN: GREEN ({len(rows)} / {len(rows)})")
        elif cmd == "bakeoff":                                           # v10: the one-time model bake-off
            from whatifs import bakeoff as BKO; print(BKO.run(force="--force" in sys.argv))
        elif cmd == "special":                                           # v10: a special reel (--kind cast_intro|special; --if-due = only on SPECIALS_DAYS)
            from whatifs import specials as SP
            kind = _special_kind(sys.argv)
            if "--check" in sys.argv: due = SP.due(); flush_log(); print("yes" if due else "no"); return      # PR10: the 1-core machine's look (special.yml job due): is a reel due today? Makes nothing; the answer is the last line
            if kind == "casefiles":                                      # v11 (K160): the monthly Case Files countdown
                from whatifs import spinoff as SPO
                from whatifs.org import runner as ORG10; out10 = {}
                ORG10.work("D14", "casefiles", "", lambda b: (out10.update(SPO.run(force="--force" in sys.argv) or {}), out10)[1], measure=SP.m_reel); print(json.dumps({k: v for k, v in out10.items() if k != "path"}, default=str)); return
            if kind == "compilation":                                    # v12 F301: the month's compilation (last month's cases + a new commentary); --force passes the switch and the money door
                from whatifs import spinoff as SPO
                out10 = SPO.compile_month(force="--force" in sys.argv) or {}; print(json.dumps({k: v for k, v in out10.items() if k != "path"}, default=str)); flush_log(); return      # FX-D (SILENTFAIL_MG_D 1): the run's Run_Log lines and last cost rows reach the Sheet (the return skips main's own flush)
            if kind == "judge":                                          # PR 0: the films that wait for the judge, on this job's machine (it has ffmpeg); nothing is made
                from whatifs import judgejob as JJ, smallproof as SMP, judgenext as JN, reachhelps as REACH; SMP.run(); JN.run(); print(json.dumps(JJ.here())); REACH.work(); from whatifs import carousel as CAR; CAR.make_owed(); flush_log(); return      # row 25: first the small proof of a judge whose model was retired; JOB 66: then its next model's, never beside a film; then the stories and second openings that are due (this machine has ffmpeg)
            if kind == "ownshort":                                       # 31 Dec 2026: one own Short, by hand (only while its cell stands; --rehearse only while paused)
                from whatifs import ownshort as OWN
                out_o = OWN.run(rehearse=rehearse); print(json.dumps({k: out_o[k] for k in ("ok", "id", "skipped", "why", "waits") if k in out_o})); flush_log(); return
            if kind == "set":                                            # the sets (23 Dec 2026): one job for the long film of a set or for the next plan; a film that is finished is judged where it was made
                from whatifs import judgejob as JJ, setfilm as SF
                out_f = SF.run(**({"by_hand": True} if lone else {})); JJ.here(); print(json.dumps({k: out_f[k] for k in ("ok", "did", "id", "skipped") if k in out_f})); flush_log(); return
            if kind == "short":                                          # v11 (K159): one standalone Short (only when due unless --force)
                from whatifs import shorts2 as SH2, storyshort as STY; STY.PICKED[0] = tale.strip() if trial and own > 0 else ""
                out_s = SH2.run(force=trial or "--force" in sys.argv, skip_wait="--skip-wait" in sys.argv, **({"rehearse": True} if trial else {}), **({"own": own} if trial and own > 0 else {}))
                from whatifs import silence as SIL; none_ = SIL.no_film(out_s, asked=trial or "--force" in sys.argv or "--skip-wait" in sys.argv)      # row 4 (24 Dec 2026): a job that made no film though one was due ends red
                if not trial: SIL.note_stop(out_s)      # FOREVER 1: what stopped it is kept for the card of the silence
                from whatifs import judgejob as JJ; JJ.here(str(out_s.get("id") or "") if trial and out_s.get("made") else "")            # PR 0: judged where it was made - the tick's machine has no ffmpeg to measure it with
                from whatifs import reachhelps as REACH; REACH.work()      # the stories and second openings that are due (never raises)
                if not FAKE:                                             # JOB 4B: the owner's optional taps on a new Short (the rehearsal's Shorts ask him nothing)
                    try: from whatifs import packaging as PK; PK.short_title_ready()      # F3: one of three titles, never waiting
                    except Exception as x: log(f"the Short's title row was not written: {str(x)[:160]}", "WARN")
                    try:                                         # F4, K12 V5: the one voice trial (VOICE_TRIAL_ON, once) - K7 (MEND list): only in a job that really MADE a Short
                        from whatifs import voice_trial as VL
                        if out_s.get("ok") and str(out_s.get("made") or "").strip(): VL.trial(short=out_s)
                    except Exception as x: log(f"the voice trial was not made: {str(x)[:160]}", "WARN")
                    if (out_s or {}).get("ok"):                  # tools V5: the budget card of the new voice and sound, once, after a Short was made with the tools live
                        try: from whatifs import eleven as EL11; EL11.budget_card()
                        except Exception as x: log(f"the budget card was not made: {str(x)[:160]}", "WARN")
                print(json.dumps(_shown(out_s), default=str)); flush_log(); SIL.leave(none_); return      # PR 0: the looks' cost rows and lines reach the Sheet. SHORT_FIXES F4: --skip-wait (kind short only) leaves out the cadence's two time waits
            if "--if-due" in sys.argv and not SP.due(): print("not due")
            else: from whatifs.org import runner as ORG10; res10 = []; ORG10.work("D14", "special", "", lambda b: (res10.append(SP.run(kind=kind)), res10[-1])[1], measure=SP.m_reel); print(_shown(res10[-1]))
        elif cmd == "wa_inbound":                                        # v9.4b: WhatsApp messages / button taps / delivery statuses (encrypted)
            import os as _os
            from whatifs.wa import handle_inbound; from whatifs.dash import drain; drain(); print(handle_inbound(_os.environ.get("WA_PAYLOAD", "{}")))   # CH-1: the kept ones first, oldest first
        elif cmd == "wa_templates":                                      # v10.2 (#10/#11): subscribe the app, create the template; a failure fails the job (red, not green)
            from whatifs.wa import ensure_templates, ensure_subscribed
            sub = ensure_subscribed(); tpl = ensure_templates(); print({"subscribed": sub, "template": tpl})
            if not (sub and tpl) and not FAKE: sys.exit(1)
        elif cmd == "dash_action":                                       # v9.4b: one encrypted dashboard tap (from repository_dispatch)
            import os as _os
            from whatifs.dash import handle_action, drain; drain(); print("ok" if handle_action(_os.environ.get("DASH_PAYLOAD", "{}")) else "not done")   # CH-1: his own payload is kept too - the drain does it in its order, the call finds its ack
        elif cmd == "dash_drain":                                        # CH-4 (OE2-2): the tick's owner_inbox job - his kept inputs, oldest first, and nothing else
            from whatifs.dash import drain; print(drain())
        elif cmd == "dash_snapshot":
            import json as _json
            from whatifs.dash import build_snapshot; print(_json.dumps(build_snapshot())[:2000])
        elif cmd == "build_ready":                                       # v9.4a (WP3): claude-build.yml -> one owner message (Merge / Reject)
            from whatifs.builds import build_ready; print(build_ready(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "", sys.argv[5] if len(sys.argv) > 5 else "", minutes=sys.argv[6] if len(sys.argv) > 6 else "", stopped=sys.argv[7] if len(sys.argv) > 7 else ""))
        elif cmd == "check_road":                                        # M11: claude-build.yml - may the whole suite be asked for on a private repository?
            from whatifs.machine_time import suite_full; print("road=full" if suite_full() else "road=bitten")
        elif cmd == "build_paid":                                        # claude-build.yml, every run whose builder told its cost -> its cost row takes the true price
            from whatifs.builds import build_paid; print(build_paid(*(sys.argv[2:5])))
        elif cmd == "build_used":                                        # v12 V4c step 17: claude-build.yml, a run that opened no pull request -> its minutes on the ticket's ledger
            from whatifs.org.execute import build_used; print(build_used(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "", sys.argv[4] if len(sys.argv) > 4 else ""))
        elif cmd == "salvo":                                             # v12 V4b (step 3a): arm the launch flagship (a pack step; data, no lever)
            from whatifs.org.salvo import arm; print(arm())
        elif cmd == "restore":                                           # 27 Dec 2026: bring back a tab from the newest good weekly backup (dry run unless --write RESTORE; a tab with rows also needs --over-living <tab> <tab>)
            from whatifs import caretaker as CTK
            rargs = sys.argv[2:]; word = ""; over = []
            if "--over-living" in rargs:
                i = rargs.index("--over-living"); over = rargs[i + 1:i + 3]; rargs = rargs[:i] + rargs[i + 3:]
            if "--write" in rargs:
                i = rargs.index("--write"); word = rargs[i + 1] if i + 1 < len(rargs) else ""; rargs = rargs[:i] + rargs[i + 2:]
            from whatifs.core import set_setting, iso
            if word == CTK.RESTORE_WORD: CTK.guard_settings()      # 1 Jan 2027: a Sheet without Settings gets it (and, when all is gone, every page) from the copy FIRST - the lock below was its first row and the copy's Settings was then refused
            if word: set_setting("RESTORE_RUNNING", iso())      # a dry run writes nothing
            try: res = CTK.restore(tab=rargs[0] if rargs else "", word=word, over_living=tuple(over))
            finally:
                if word: set_setting("RESTORE_RUNNING", "")
            for ln in res["lines"]: print(ln)
            if word and word != CTK.RESTORE_WORD: sys.exit(2)
        elif cmd == "preprod":                                           # v9.4a (WP2): the writers' room early, at half price
            from whatifs.preprod import run as _pp
            r = _pp(force="--force" in sys.argv, check_only="--check" in sys.argv); print(r)
        elif cmd == "remix":                                             # 24 Dec 2026: another sound for a made film nobody can see yet, by hand, at no cost (special.yml: rehearse = "sound <its id>")
            ep = sys.argv[2] if len(sys.argv) > 2 else ""
            if not (ep.startswith("SH") and ep.isalnum() and len(ep) <= 26): print("refused: remix needs the id of one made film (SH...)"); return
            from whatifs import storyrun as STR; r_ = STR.remix(ep); flush_log(); print(json.dumps({k: v for k, v in r_.items() if k != "path"}, default=str))
        elif cmd == "handfilm":                                          # 1 Jan 2027: a long film made and put up by hand is entered in the pipeline's memory (floorkit.yml, tasks handfilm and handfilm_undo)
            from whatifs import handfilm as HF; HF.main(sys.argv[2:])
        elif cmd == "freepics":                                          # 25 Dec 2026 (board L58): pictures drawn free outside, taken in as made ahead (special.yml: rehearse = "free place <story>" | "free take <story>")
            what, _, story = (sys.argv[2] if len(sys.argv) > 2 else "").partition(" ")
            if what not in ("place", "take") or not story.replace("-", "").isalnum() or len(story) > 60: print("refused: freepics needs place or take and one story id"); return
            from whatifs.core import S as _S
            if not _S("STORY_3D_ON", bool): print("refused: no story is made in 3D pictures any more (cell STORY_3D_ON)"); return
            from whatifs import freepics as FP; r_ = (FP.place if what == "place" else FP.take)(story); flush_log(); print(json.dumps(r_, default=str))
        elif cmd == "stage":                                             # 26 Dec 2026: a film's scenes drawn on Modal ("cloud"), or "done" after the last scene (stage.yml)
            from whatifs import stagejob as SJ; what = sys.argv[3] if len(sys.argv) > 3 else ""
            if what not in ("done", "cloud"): raise SystemExit("stage needs a film and done or cloud")
            r_ = SJ.done(sys.argv[2]) if what == "done" else SJ.cloud(sys.argv[2]); flush_log(); print(json.dumps(r_, default=str))
        elif cmd == "stagepart":                                         # one machine's scenes of the film in the making (stage.yml, the job that has ffmpeg)
            from whatifs import stagejob as SJ; r_ = SJ.part(sys.argv[2], int(sys.argv[3])); flush_log(); print(json.dumps(r_, default=str))
        elif cmd == "kit3d":                                             # our own 3D kit: "done" after the last machine of the film in the making (kit3d.yml)
            from whatifs import kit3d as KT
            if sys.argv[3:4] != ["done"]: raise SystemExit("kit3d needs a film and done")
            r_ = KT.done(sys.argv[2]); flush_log(); print(json.dumps(r_, default=str))
        elif cmd == "kit3dpart":                                         # one machine's pieces of it (kit3d.yml, the job that has ffmpeg)
            from whatifs import kit3d as KT; r_ = KT.part(sys.argv[2], int(sys.argv[3])); flush_log(); print(json.dumps(r_, default=str)); KT.told(r_)      # none of its pieces drawn = a red job: the Repair Bot hears it
        elif cmd == "ownpart":                                           # one machine's scenes of our own movement (ownmove.yml)
            from whatifs import ownmove as OM; r_ = OM.part(sys.argv[2], int(sys.argv[3])); flush_log(); print(json.dumps(r_, default=str))
        elif cmd == "nativetest":                                        # v9.3.1 (L5): the owner runs YouTube's own Test & Compare; the rescue stands aside
            from whatifs.packaging import native_test; print(native_test(sys.argv[2]))
        elif cmd == "appeal":                                            # 27 Dec 2026: the appeal film from the proofs of up to five films (captions only, kept in Drive, never sent); optional film ids after it
            from whatifs import proof as PRF
            ids = [a for a in sys.argv[2:] if not a.startswith("-")]
            try: out = PRF.appeal(ids or None)
            except ValueError as e: print(f"refused: {e} - nothing was made"); return
            print(json.dumps(_shown(out), default=str))
        elif cmd == "upload_check":                                      # v9.3.1 (L1): the ₹0 upload check (replaces the API audit)
            from whatifs.launch import upload_check; print(upload_check(force="--force" in sys.argv))
        else:
            raise SystemExit(f"unknown command {cmd}")
    except Exception as e:
        log(f"{cmd} crashed: {e}\n{traceback.format_exc()[-2500:]}", "ERROR")
        from whatifs.core import crash_file, hushed, scrub
        try:                                                             # v12 B10 (issues 110, 266): the record leaves the tree, and writing it can never hide the first error
            with open(crash_file(), "w", encoding="utf-8") as f: f.write(hushed(scrub(traceback.format_exc())))
        except Exception as w: log(f"crash record not written: {scrub(w)[:120]}", "WARN")
        try:                                                             # G2 (22 Dec 2026): the Google sign-in ended - the job dies here, before any pre-flight: the alarm that needs no Google, once a day
            from whatifs.core import DISK_FULL, GoogleSignInDead, disk_full
            if isinstance(e, GoogleSignInDead):
                from whatifs import dash as _dash, preflight as _pf
                if cmd == "tick" or _dash._kv() is not None: _pf.signin_dead(e)      # a job without the once-a-day key (preprod.yml, brief.yml) leaves it to the tick
            elif disk_full(e):
                from whatifs import notify as _nt
                _nt.send("slot_skipped", f"A job stopped because {DISK_FULL}. Nothing was posted; the next job starts on a fresh machine.", dedupe_key="special|lost|disk_full")
            else:
                from whatifs import notify as _nt; _nt.sheet_down()          # C1: a Sheet that cannot be read for six hours, for whatever reason, is told through GitHub
        except Exception as w: log(f"the alarm of the dead sign-in was not sent: {scrub(w)[:120]}", "WARN")
        flush_log(); dead = type(e).__name__ == "GoogleSignInDead"; raise
    finally:
        if cmd in PAID_JOBS: peak(cmd)      # JOB 62 part 7
        if not dead: flush_log(); UNW.keep_spend(cmd)      # BOARD row 18: what this job paid is kept on every way out of it: to its end, left early (a Short's own return) or fallen
        if cmd != "tick" and "--check" not in sys.argv:      # BATTLE A1: his tap, a Short, a release, the learning run: the clock's next pass is a full one
            from whatifs import quietday as QD; QD.wake()
    try:
        from whatifs.core import flush_costs; flush_costs()
    except Exception: pass
    flush_log()

if __name__ == "__main__":
    main()

