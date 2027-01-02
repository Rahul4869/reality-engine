"""The alarm of silence: the pipeline runs and nothing goes public - one urgent card with the last true reason. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os
from whatifs.core import DISK_FULL, FAULTS, S, crash_file, disk_full, hushed, iso, log, now_utc, parse_iso, safe_rows, scrub, set_setting, store

KEY = "pipeline_stop|silence"                       # an alarm of the kind "Production stopped": his mail, his WhatsApp and the dashboard at once
MEND = "On your dashboard, in the box Type anything, write what this card says and ask for the cause to be found and mended; then tap Build it on the answer."      # the dashboard (C3, 24 Dec 2026): WhatsApp may be the road that is dead; he has no Claude of his own after 10 January 2027; this road is the pipeline's own key
ITSELF = "Nothing for you to do yet: it is tried again by itself."
STOPS = {      # what stopped the job that makes the Shorts (shorts2.run's own word) -> (why, what he can do)
    "upload_check_unread": ("the upload check of YouTube could not run, so no Short is started", "Look at your dashboard: if it asks for a new Google sign-in, do that. Else " + MEND[:1].lower() + MEND[1:]),
    "record": ("the Google Sheet could not be written, so no Short is started", "Check that your Google Sheet opens and is not full. Else " + MEND[:1].lower() + MEND[1:]),
    "time": ("the job that makes a Short runs out of time before it is finished", MEND),
    "no topic": ("there is no what-if topic left that may be used for a Short", "Send one what-if question of your own from your dashboard; new ones are looked for by themselves too."),
    "voice": ("the last Short waits for its voice: the voice could not speak", "Check on your dashboard's Money tab that fal and Google have money left: the voice is bought there.")}
QUIET_STOPS = ("not due", "paused")                 # no stop at all: nothing is written
NO_FILM = "NO FILM: "                               # row 4 (24 Dec 2026): how the record of a job begins that made no film though one was due: no fault of the code, tools/repair.py buys nothing for it and tells him nothing
BUSY = "another job holds"                          # storyrun: the last of the month's money is held by a job that runs
BARE = {"trial_money": "the money set aside for the trial is used by an earlier try", "upload_lock": "YouTube keeps every video of ours private (its upload lock is on)"}      # a stop that gives no reason with its word


def _day(t):
    from whatifs import notify as NT
    return NT.his_time(t).split(",")[0]


def last_public(now=None, long=False, short=False):
    """When a film of ours (long=True: a long story film; short=True: a Short) last went public, or None. A long video by its public status; a Short kept private by the gate counts from the hour the gate
    opened it (tab HD_Wait), never from the upload; else from the day on its ladder row."""
    from whatifs import dash as DS, ladder as LAD, shown as SHOWN
    now = now or now_utc(); hd = {str(r.get("vid")): r for r in safe_rows("HD_Wait")}; at = []
    try: posted = LAD.posted_at()
    except Exception: posted = {}
    def gate(vid, else_):
        r = hd.get(str(vid))
        return else_ if r is None else (r.get("public_at") if str(r.get("state")) in ("PUBLIC", "CAP") else "")
    for e in ([] if long or short else safe_rows("Episodes")):
        if str(e.get("yt_id") or "").strip() and str(e.get("status") or "").upper() in DS.PUBLIC_LONG: at.append(gate(e["yt_id"], e.get("slot_et")))
    for r in safe_rows("Specials"):
        if long and r.get("kind") != "setfilm" or short and r.get("kind") != "short" or r.get("kind") == "making": continue
        if not str(r.get("yt_id") or "").strip() or not str(r.get("status") or "").upper().startswith("POSTED"): continue
        if r.get("kind") == "setfilm":      # 27 Dec 2026: up days before its hour, it is public from its hour on (the learning's own reader)
            try: at.append(iso(t) if (t := SHOWN.public_hour(r, now)) else ""); continue
            except Exception as x: log(f"the hour of a long film was not read, its upload counts: {scrub(x)[:100]}", "WARN")
        at.append(gate(r["yt_id"], posted.get(r.get("id")) or r.get("made") or r.get("ts")))
    seen = [t for t in (parse_iso(str(x or "")) for x in at) if t and t <= now]
    return max(seen) if seen else None


def open_slot(now=None):
    """Does the plan still want a Short out this month? Not with the Shorts switched off, not once the month's public count is reached."""
    from whatifs import publicdoor as DOOR
    return S("SHORTS_TRACK_ON", bool) and not DOOR.month_full("short", "", now)


def _story_films(now):
    """Job 67 part 2 (25 Dec 2026): how many more films the month's MONEY pays, None = not read: the share asked as if the month made one a day (governor.motion_share), else
    the month's split where it says the money is short (its `more`). Never a count of a cell: SHORTS_PER_MONTH, the push and a new month's count are no lid for a story."""
    from whatifs import governor as G, makeup as MU
    try:
        sh = G.motion_share(now, MU._days(now))
        if sh: return int(sh["pays"])
        if S("SPLIT_ON", bool):
            sp = G.split(now)
            if not sp["fits"]: return int(sp["more"])
    except Exception as x: log(f"the films the month's money pays were not read for the alarm of silence: {scrub(x)[:100]}", "WARN")
    return None


def _story_gap_days(now):
    """The days between two public stories as the money spreads them over what is left of the month (finished ones that wait count too), one an India day at most; money not read
    or paying none: one a day (the money door's own card says the rest)."""
    from whatifs import makeup as MU, shorts2 as SH2
    n = _story_films(now)
    if not n: return 1.0
    end = dt.datetime(now.year + now.month // 12, now.month % 12 + 1, 1, tzinfo=dt.timezone.utc); n = min(MU._ist_days_left(now), n + SH2.stock(now))
    return max(1.0, (end - now).total_seconds() / 86400 / (n + 0.5))


def limit_days(now=None):
    """SILENCE_DAYS, or the plan's own distance between two Shorts plus two days (a story: plus one) when the plan is slower than that. A story's distance is the money's
    alone (Job 67 part 2: 79 hours without a film and no card, for a new month's count and a lowered cell had stood in for the money)."""
    from whatifs import shorts2 as SH2, governor as G, storyshort as STY
    now = now or now_utc()
    if STY.on(): return max(S("SILENCE_DAYS", float), _story_gap_days(now) + 1)
    gap = SH2.gap_h() / 24.0
    try:
        sp = G.split(now) if S("SPLIT_ON", bool) else {"fits": True}
        if not sp["fits"]: gap = max(gap, min(14.0, float(sp["days_left"]) / max(1, sp["fit"] - SH2.made_this_month(now))))
    except Exception as x: log(f"the plan's distance was not read: {scrub(x)[:100]}", "WARN")
    return max(S("SILENCE_DAYS", float), gap + (1 if STY.on() else 2))


def note_stop(out, now=None):
    """The job that makes a Short leaves what stopped it in one cell (called by `cli special --kind short`); a Short that was made clears it. Never raises."""
    try:
        out = out or {}; code = str(out.get("skipped") or "")
        if out.get("ok"):
            if S("SILENCE_STOP"): set_setting("SILENCE_STOP", "")
        elif code and code not in QUIET_STOPS: set_setting("SILENCE_STOP", f"{iso(now)}|{code}|{scrub(str(out.get('why') or ''))[:160]}")
    except Exception as x: log(f"what stopped the Short's job was not noted: {scrub(x)[:100]}", "WARN")


def no_film(out, now=None, asked=False):
    """Row 4 (24 Dec 2026): why the job that was to make a Short made none, in plain words; "" = one was made (a judge's no is a verdict), none was due, or it waits its turn. Asked BEFORE note_stop: the tick
    starts the job again every hour while a door is shut, and the same shut door is said once a day; a film that was begun, or asked for by hand (asked), each time."""
    from whatifs import storyshort as STY
    out = out or {}; code = str(out.get("skipped") or ""); why = " ".join(str(out.get("why") or "").split())
    if not out or out.get("ok") or code in (*QUIET_STOPS, "trial_made") or why.startswith((STY.UNJUDGED, BUSY)): return ""
    if code and not asked and not out.get("id") and [str(S("SILENCE_STOP") or "")[:10], *str(S("SILENCE_STOP") or "").split("|")[1:2]] == [iso(now)[:10], code]: return ""
    return hushed(scrub(why.removeprefix("held: ") or STOPS.get(code, ("",))[0] or BARE.get(code) or code or "it gave no reason")).replace("_", " ")[:300]


def leave(why):
    """That reason as the record special.yml looks for: the job ends red with it. A crash's own record stays. Raises nothing but the job's own end: on a full disk the record cannot be written, so the job says it and ends red here."""
    try:
        if not why or not os.environ.get("WI_CRASH_FILE", "").strip() or os.path.exists(crash_file()): return
        with open(crash_file(), "w", encoding="utf-8") as f: f.write(f"{NO_FILM}{why}\n")
    except Exception as x:
        log(f"why no film was made was not left for the job: {scrub(x)[:100]}", "WARN")
        if disk_full(x): print(f"::error title=The Short was not made::{DISK_FULL} ({why})", flush=True); raise SystemExit(1)


def _doors(now, start):
    """The doors that are shut NOW, the first one first, each as (why, what he can do)."""
    from whatifs import launch as LA, publicdoor as DOOR, shorts2 as SH2, looks as LK, topicgate as TG, machine_time as MT, governor as G, notify as NT, premise as PRM, formats as FMT, storyshort as STY, unwatched as UNW
    if S("CHANNEL_SHUT_AT"): yield "YouTube says that our channel is closed", "Open YouTube Studio with the channel's own account and read what YouTube asks there."
    if LA.lock_state() == "on": yield "YouTube keeps every video of ours private (its upload lock is on)", "Open YouTube Studio on your phone and read the messages from YouTube there. The lock is checked again by itself."
    why = UNW.claude_waits(now)
    if why: yield why, "Recharge Claude on the page its card names, then tap 'I have recharged' on your dashboard's Money tab."
    ok, why = DOOR.judge_ready()
    d = "D" in FMT.short_shares()
    if ok and d: ok, why = DOOR.judge_ready("D")
    if not ok and any(str(r.get("dedupe_key") or "").startswith("judge_small|") for r in NT.open_rows()): yield f"{why}, so no film may start or go out", "Open your dashboard and tap Run the full check on its card."
    if not ok: yield f"{why}, so no film may start or go out", "On GitHub, tab Actions, open 'Calibrate the film judge' and tap Run workflow. Or " + MEND[:1].lower() + MEND[1:]
    if not STY.on() and TG.proven() and not TG.ready()[0]: yield f"{TG.ready()[1]}, so no topic is let through", MEND
    from whatifs import handback as HB
    if STY.on() and HB.feed_shut(): yield DOOR.FEED_WHY, "Nothing: it starts again by itself as soon as the feed shows one of the Shorts cut from the long films."
    if DOOR.felt_lock(): yield "no Short is made until you have felt a scene", "Open your Sheet, tab Settings, and look for the row about the felt scene."
    if DOOR.google_short(): yield "the money counted with Google does not cover one more Short, so none is started", "Recharge Google if its page shows too little; then tap 'I have recharged' on your dashboard's Money tab and type the balance that page shows."      # these two shut the tick before the Short's job runs, so that job can note nothing
    if DOOR.youtube_refuses(): yield "YouTube refuses our channel, so no Short is started", "Open YouTube Studio with the channel's own account and do the step it names; the pipeline asks again by itself."
    n = sum(1 for r in safe_rows("Specials") if r.get("kind") == "short" and r.get("status") == "AWAITING_APPROVAL")
    if n: yield f"{'a finished Short waits' if n == 1 else f'{n} finished Shorts wait'} for your Approve", "Open your dashboard and tap Approve (or Reject) on the card."
    b = [r for r in safe_rows("HD_Wait") if str(r.get("kind")) == "short" and (parse_iso(r.get("uploaded")) or start) > start]
    if b and b[-1].get("state") in ("BLOCKED", "LOCKED"): yield "the last finished Short was stopped at the public door by its last check", MEND
    if any(r.get("dedupe_key") == "pipeline_stop|github|special.yml" for r in NT.open_rows()): yield "GitHub refuses to start the job that makes the Shorts", "The GitHub key has most likely ended: make a new key as your dashboard says under keys. Else " + MEND[:1].lower() + MEND[1:]
    if d and not STY.on() and LK.ready(): yield "a setting of the Shorts' look, voice or pictures cannot be read", MEND
    ok, why = MT.room("short", now)
    if not ok: yield f"the month's machine time at GitHub is used up ({why})", "Raise the limit in GitHub's settings, or wait: it starts again by itself on the day named."
    kept = G.long_kept(now) if G.long_first() else 0
    if kept and not G.monthly_cap_reached() and G.film_room_inr(now=now) >= G.short_inr() and not SH2._budget_ok(G.short_inr(), now)[0]: yield f"the rest of this month's money is kept for {kept} long film{'s' if kept != 1 else ''}, which come first", "Nothing: the long films go first, and the next Short starts by itself when the month carries both."
    elif G.monthly_cap_reached() or not SH2._budget_ok(G.short_inr(), now)[0]: yield "this month's money is used up: one more Short does not fit in the plan", "Nothing, if that is right: it starts again by itself on the 1st. More money for this month is your word on your dashboard."
    if STY.on(): return                                 # a story needs no topic of the older road's list
    made, held = SH2._spent_premises()
    if not any(str(r.get("premise") or "").strip().lower() not in made | held for r in PRM.bench_rows(mark_stale=False)): yield STOPS["no topic"]


def reason(now=None, start=None):
    """(why, what he can do): the first door that is shut now, else how the last tries ended, else the last word of the job, else the cadence's own word,
    else said as it is. Plain words only, never a guess dressed as a cause; a door that cannot be read is passed over. Never raises."""
    from whatifs import handback as HB, shorts2 as SH2, specials as SP
    now = now or now_utc(); start = start or now - dt.timedelta(days=30)
    try:
        for w in _doors(now, start): return w[0][:300], w[1][:300]
    except Exception as x: log(f"a door could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    try:
        tries = [r for r in safe_rows("Specials") if r.get("kind") == "short" and (parse_iso(r.get("ts")) or start) > start
                 and not (r.get("status") == SH2.MAKING and (now - parse_iso(r["ts"])).total_seconds() < 3 * 3600)]      # one that is being made right now is no failure
        last = str(tries[-1].get("status") or "") if tries else ""
        if last.startswith("VOICE_WAITING"): return STOPS["voice"]
        if last == SH2.HAND_WAITS: return "a finished film waits for a person to put its file on the channel", "Put it up, public or scheduled: the card of the film has the file and the words." + (f" After {HB.hours():g} hours the pipeline does it itself." if HB.hours() > 0 else "")
        if last.startswith("UPLOAD_WAITING"): return "a finished Short could not be uploaded yet", ITSELF
        if last.startswith("POSTED"): return "a finished Short is uploaded and still waits for its last check before it may be seen", ITSELF
        bad = [r for r in tries if str(r.get("status") or "").startswith(("HELD", "FILE_HELD", "FAILED", SH2.MAKING))]
        if tries and bad and bad[-1] is tries[-1]:
            s = str(bad[-1]["status"]); many = f"{len(bad)} Shorts were tried and none came out" if len(bad) > 1 else "the last Short did not come out"
            if "HELD" in s.split("(")[0]: return f"{many}: {SP.held_words(s)}"[:300].replace("_", " "), "Nothing for you to do yet: the next one is tried by itself. If this card comes a second time, " + MEND[:1].lower() + MEND[1:]
            what = s.split("(", 1)[1].rstrip(")") if "(" in s else "it was cut off"
            return f"{many}: the making broke off ({' '.join(what.replace('_', ' ').split())})"[:300].encode("ascii", "ignore").decode(), MEND
    except Exception as x: log(f"the last Shorts could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    p = str(S("SILENCE_STOP") or "").split("|", 2)
    if len(p) == 3 and (parse_iso(p[0]) or start) > start:
        if p[1] in STOPS: return STOPS[p[1]]
        return f"the job that makes a Short stopped before it began ({' '.join((p[2] or p[1]).replace('_', ' ').split())})"[:300].encode("ascii", "ignore").decode(), MEND
    try:
        due, why = SH2.cadence(now)
        if not due and why: return f"the plan itself waits: {why}"[:300].replace("_", " "), ITSELF
    except Exception as x: log(f"the cadence could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    return "no blocker is on record: every door is open and no try is written down", MEND


def _next(now, start):
    """L4 (24 Dec 2026): the day of the next try, told before the reason; "" while a door is shut (its own words say when it opens) or the day could not be read."""
    from whatifs import shorts2 as SH2
    try:
        if next(_doors(now, start), None): return ""
        day = SH2.next_day(now); return f" (next try: {_day(day)})" if day else f" (no try planned in the next {SH2.NEXT_DAYS} days)"
    except Exception as x: log(f"the day of the next try could not be read for the silence card: {scrub(x)[:120]}", "WARN"); return ""
def text(now, start, resumed):
    why, do = reason(now, start)
    since = ("since you started the pipeline on " if resumed else "since ") + _day(start) + _next(now, start)      # before the reason: his phone cuts a long reason off, and the day with it
    why = why.rstrip(". ").replace(". ", "; ")      # one sentence: his phone shows the first two of a card - the reason, then what he can do
    return f"Nothing has gone public {since}: {why}. {do} The pipeline is running; this card closes by itself when a video goes out."


FILM_STEPS = ("Shorts dispatch", "release settle", "HD gate", "the public door's sweep", "a film put up by hand", "Compilation dispatch", "Case Files dispatch", "the sets' job was not started")      # Job 64 part 5: the tick's steps that start or send out a film (manage.tick's own words); a fault elsewhere stopped no film


def red(said):
    """Row 24 (24 Dec 2026): the silent stop turns the tick's job red, once a message - the record pipeline.yml looks for and the Repair Bot reads. It holds what this tick's steps swallowed
    of those that start or send out a film (FILM_STEPS; Job 64: a seller's price that could not be read stopped none), the Shorts' own step last, for the bot mends the file named last.
    Without such a fault no file is named, and no repair is bought. Never raises."""
    if not os.environ.get("WI_CRASH_FILE", "").strip(): return
    try:
        kept = sorted((f for f in FAULTS if f[0].startswith(FILM_STEPS)), key=lambda f: f[0].startswith("Shorts dispatch"))[-3:]
        with open(crash_file(), "w", encoding="utf-8") as f: f.write("\n".join([f"The pipeline runs and nothing went public for days. {said}"] + [t for _line, t in kept]))
    except Exception as x: log(f"the record of the silent stop was not written: {scrub(x)[:120]}", "WARN")


LONG_QUIET_D, LONG_AGAIN_D = 4, 3      # 26 Dec: the long films' own clock - this many days with no public long film, and the same line not again within so many
LONG_KEY = "longfilm|silence"


def long_reason(now):
    """Why no long film has gone out, in a few plain words, from what is on record."""
    from whatifs import comicfilm as CF, governor as G, storyshort as STY
    try:
        if S("CHANNEL_SHUT_AT"): return "YouTube says that our channel is closed"
        if G.monthly_cap_reached(): return "this month's money is used up"
        open_papers = []
        for r in STY.rows("comicfilm"):
            if not str(r.get("short_id") or "").strip():
                try: p = json.loads(r.get("json") or "{}")
                except ValueError: p = {}
                open_papers.append(p)
        live = [p for p in open_papers if p.get("step") not in CF.AHEAD_STEPS]
        if live:
            p = live[0]
            if (p.get("away") or {}).get("painted") or p.get("pic_since"): return "one is waiting for its painted pictures"
            return f"one is being made and has not got through (step {p.get('step') or 'unknown'}, {p.get('jobs') or 0} jobs so far)"
        if open_papers: return "the next film is written and waits for its turn"
        films = [r for r in safe_rows("Specials") if r.get("kind") == "setfilm" and (t := parse_iso(r.get("ts"))) and now - t <= dt.timedelta(days=14)]
        if films and not str(films[-1].get("status") or "").upper().startswith("POSTED"): return f"the last one made is not public (its state: {str(films[-1].get('status') or 'unknown').replace('_', ' ')[:120]})"
        if not any('"state":"waiting"' in str(r.get("json") or "").replace(" ", "") for r in STY.rows("comicidea")): return "no idea for a long film waits"
    except Exception as x: log(f"why no long film went out could not be read: {scrub(x)[:120]}", "WARN")
    return "no blocker is on record"


def long_tick(now, quiet=False):
    """A clock of its own for the long films (from tick): more than LONG_QUIET_D days with none public = one line with the reason. Nothing while `quiet` (paused, posting rests) or while no long
    film may start (COMIC_ON not TRUE, or the story road off). Counted from when it was first seen running, his Resume or the last public long film."""
    from whatifs import notify as NT, storyshort as STY, turns as TURN
    seen = TURN._said().get("long_clock") or {}
    from whatifs import comicfilm as CF
    if quiet or not S("COMIC_ON", bool) or not STY.on() or CF.newest_held(now):      # one held back on purpose is no fault
        if seen: TURN._keep("long_clock", {}); NT.close_key(LONG_KEY, "no long film is due now")
        return "quiet"
    since = parse_iso(seen.get("since"))
    if since is None: since = now; seen = {"since": iso(now)}; TURN._keep("long_clock", seen)
    mine, out = parse_iso(S("RESUMED_AT")), last_public(now, long=True)
    start = max(t for t in (since, mine if mine and mine <= now else None, out) if t)
    if now - start <= dt.timedelta(days=LONG_QUIET_D):
        if seen.get("told"): NT.close_key(LONG_KEY, "a long film went public" if start == out else "the count began again"); TURN._keep("long_clock", {"since": seen["since"]})
        return "in time"
    told = parse_iso(seen.get("told"))
    if told and told > start and now - told < dt.timedelta(days=LONG_AGAIN_D): return "told"
    said = f"No long film has gone public since {_day(start)}: {long_reason(now)}."
    NT.send("pipeline_stop", said, tier="now", urgent=True, default="it is tried again by itself; the Shorts are not stopped by this", dedupe_key=LONG_KEY)
    TURN._keep("long_clock", dict(seen, told=iso(now))); return "sent"


SHORT_KEY = "short|silence"


def short_reason(now):
    """Why no Short has gone out while long films do, in a few plain words, from what is on record."""
    from whatifs import scenecut as SC
    try:
        rows = [r for r in safe_rows("Specials") if r.get("kind") == "short" and (t := parse_iso(r.get("ts"))) and now - t <= dt.timedelta(days=14)]
        if rows and not str(rows[-1].get("status") or "").upper().startswith("POSTED"): return f"the last one made is not public (its state: {str(rows[-1].get('status') or 'unknown').replace('_', ' ')[:120]})"
        st = [SC._state(str(r["id"])) for r in SC.films(now)[:3]]
        if any(x["now"] for x in st): return "one is being made and has not got through"
        if any(x.get("rest") for x in st): return "a fault in our own program stops it; the repair is asked for by itself"
        if no := next((x["no"] for x in st if x["no"]), ""): return f"none could be cut of our last film ({no[:120]})"
    except Exception as x: log(f"why no Short went out could not be read: {scrub(x)[:120]}", "WARN")
    return "no blocker is on record"


def short_tick(now, quiet=False):
    """30 Dec 2026: a clock of the Shorts alone (from tick), as long_tick is the long films': a long film is public and more than LONG_QUIET_D days went by with no Short = one line with the reason. Nothing while
    `quiet`, while no Short may be cut (SCENE_ON not TRUE), or while no long film has gone public since the last Short: then the long films' own clock speaks."""
    from whatifs import notify as NT, turns as TURN
    seen = TURN._said().get("short_clock") or {}; film, out = last_public(now, long=True), last_public(now, short=True)
    if quiet or not S("SCENE_ON", bool) or not S("SHORTS_TRACK_ON", bool) or not film or out and film <= out:
        if seen: TURN._keep("short_clock", {}); NT.close_key(SHORT_KEY, "a Short went public" if out and film and film <= out else "no Short is due now")
        return "quiet"
    since = parse_iso(seen.get("since"))
    if since is None: since = now; seen = {"since": iso(now)}; TURN._keep("short_clock", seen)
    mine = parse_iso(S("RESUMED_AT")); start = max(t for t in (since, mine if mine and mine <= now else None, out) if t)
    if now - start <= dt.timedelta(days=LONG_QUIET_D):
        if seen.get("told"): NT.close_key(SHORT_KEY, "a Short went public" if start == out else "the count began again"); TURN._keep("short_clock", {"since": seen["since"]})
        return "in time"
    told = parse_iso(seen.get("told"))
    if told and told > start and now - told < dt.timedelta(days=LONG_AGAIN_D): return "told"
    NT.send("pipeline_stop", f"Long films go public, but no Short has since {_day(start)}: {short_reason(now)}.", tier="now", urgent=True, default="it is tried again by itself; the long films are not stopped by this", dedupe_key=SHORT_KEY)
    TURN._keep("short_clock", dict(seen, told=iso(now))); return "sent"


def tick(now=None, paused=False):
    """Called by every tick (manage.tick), paused or not. The clock runs from the newest of: the first running tick with a slot in the plan
    (SILENCE_SINCE), his Resume, the last public film. Over limit_days = one alarm; weekly again while it lasts; closed when a film goes out."""
    from whatifs import notify as NT, storycold as COLD
    now = now or now_utc(); rests = COLD.resting(now)      # row 26: posting rests by its own card
    try:
        from whatifs import comicfilm as CF
        rests = rests or CF.held_for_home()      # a finished film waits for the channel's mark: nothing is wrong
    except Exception as x: log(f"whether a film waits for the channel's mark was not read: {scrub(x)[:120]}", "WARN")
    if S("SILENCE_DAYS", float) <= 0: return "off"
    try: long_tick(now, paused or bool(rests))
    except Exception as x: log(f"the long films' own clock was not read: {scrub(x)[:120]}", "WARN")
    try: short_tick(now, paused or bool(rests))
    except Exception as x: log(f"the Shorts' own clock was not read: {scrub(x)[:120]}", "WARN")
    if paused or rests or not open_slot(now):
        if S("SILENCE_SINCE"): set_setting("SILENCE_SINCE", ""); NT.close_key(KEY, "the pipeline is paused" if paused else "posting rests" if rests else "the plan has no video to send out now")
        return "quiet"
    since = parse_iso(S("SILENCE_SINCE"))
    if since is None: since = now; set_setting("SILENCE_SINCE", iso(now))
    mine, out = parse_iso(S("RESUMED_AT")), last_public(now)
    if mine and mine > now: mine = None
    start = max(t for t in (since, mine, out) if t); resumed = bool(mine) and start != out and (start - mine).total_seconds() < 6 * 3600
    if (now - start).total_seconds() < limit_days(now) * 86400:
        if NT.close_key(KEY, f"a video went public on {_day(out)}" if start == out else "the count began again with your Resume"): set_setting("SILENCE_TOLD_AT", "")
        return "in time"
    said = text(now, start, resumed); told = parse_iso(S("SILENCE_TOLD_AT")); row = next((r for r in NT.open_rows() if r.get("dedupe_key") == KEY), None)
    if row and row.get("text") != said: store().update("Owner_Actions", "id", row["id"], {"text": said[:1500]})      # the card holds the reason of now, without a second message
    if told and told > start and (now - told).total_seconds() < 7 * 86400: return "told"
    NT.send("pipeline_stop", said, tier="now", urgent=True, default="it is tried again by itself; this card comes again in a week while nothing goes out", dedupe_key=KEY)
    set_setting("SILENCE_TOLD_AT", iso(now)); red(said); return "sent"
