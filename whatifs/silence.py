"""The alarm of silence: the pipeline runs and nothing goes public - one urgent card with the last true reason. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, scrub, set_setting, store

KEY = "pipeline_stop|silence"                       # an alarm of the kind "Production stopped": his mail, his WhatsApp and the dashboard at once
CLAUDE = "Open Claude, paste this message and ask it to find out why and to mend it."
ITSELF = "Nothing for you to do yet: it is tried again by itself."
STOPS = {      # what stopped the job that makes the Shorts (shorts2.run's own word) -> (why, what he can do)
    "upload_check_unread": ("the upload check of YouTube could not run, so no Short is started", "Look at your panel: if it asks for a new Google sign-in, do that. Else " + CLAUDE[:1].lower() + CLAUDE[1:]),
    "record": ("the Google Sheet could not be written, so no Short is started", "Check that your Google Sheet opens and is not full. Else " + CLAUDE[:1].lower() + CLAUDE[1:]),
    "time": ("the job that makes a Short runs out of time before it is finished", CLAUDE),
    "no topic": ("there is no what-if topic left that may be used for a Short", "Send one what-if question of your own from your panel; new ones are looked for by themselves too."),
    "fal_money": ("the money or the key at fal, where the voice, the pictures and the clips are bought, is used up", "Open fal's page of your balance from your panel and top it up; it goes on by itself. If money is there, " + CLAUDE[:1].lower() + CLAUDE[1:]),
    "voice_gone": ("the voice of your Shorts is no longer sold where it is bought, and no other voice is taken", CLAUDE),
    "busy": ("the seller of the pictures or clips is busy and refuses every order; the Short keeps its script and is tried again", ITSELF),
    "voice": ("the last Short waits for its voice: the voice could not speak", "Look at your panel: is the balance at fal used up? Then top it up. Else " + CLAUDE[:1].lower() + CLAUDE[1:])}
QUIET_STOPS = ("not due", "paused")                 # no stop at all: nothing is written


def _day(t):
    from whatifs import notify as NT
    return NT.his_time(t).split(",")[0]


def publics(now=None):
    """When each film of ours went public (OUTSIDE 3: the monthly check reads them all). A long video by its public status; a Short kept private by the gate
    counts from the hour the gate opened it (tab HD_Wait), never from the upload; else from the day on its ladder row."""
    from whatifs import dash as DS, ladder as LAD
    now = now or now_utc(); hd = {str(r.get("vid")): r for r in safe_rows("HD_Wait")}; at = []
    try: posted = LAD.posted_at()
    except Exception: posted = {}
    def gate(vid, else_):
        r = hd.get(str(vid))
        return else_ if r is None else (r.get("public_at") if str(r.get("state")) in ("PUBLIC", "CAP") else "")
    for e in safe_rows("Episodes"):
        if str(e.get("yt_id") or "").strip() and str(e.get("status") or "").upper() in DS.PUBLIC_LONG: at.append(gate(e["yt_id"], e.get("slot_et")))
    for r in safe_rows("Specials"):
        if str(r.get("yt_id") or "").strip() and str(r.get("status") or "").upper().startswith("POSTED"): at.append(gate(r["yt_id"], posted.get(r.get("id")) or r.get("made") or r.get("ts")))
    return [t for t in (parse_iso(str(x or "")) for x in at) if t and t <= now]


def last_public(now=None):
    """When a film of ours last went public, or None."""
    return max(publics(now), default=None)


def open_slot(now=None):
    """Does the plan still want a Short out this month? Not with the Shorts switched off, not once the month's public count is reached."""
    from whatifs import publicdoor as DOOR
    return S("SHORTS_TRACK_ON", bool) and not DOOR.month_full("short", "", now)


def limit_days(now=None):
    """SILENCE_DAYS, or the plan's own distance between two Shorts plus two days when the plan is slower than that."""
    from whatifs import shorts2 as SH2, governor as G
    gap = SH2.gap_h() / 24.0
    try:
        sp = G.split(now) if S("SPLIT_ON", bool) else {"fits": True}
        if not sp["fits"]: gap = max(gap, min(14.0, float(sp["days_left"]) / max(1, sp["fit"] - SH2.made_this_month(now))))
    except Exception as x: log(f"the plan's distance was not read: {scrub(x)[:100]}", "WARN")
    return max(S("SILENCE_DAYS", float), gap + 2)


def note_stop(out, now=None):
    """The job that makes a Short leaves what stopped it in one cell (called by `cli special --kind short`); a Short that was made clears it. Never raises."""
    try:
        out = out or {}; code = str(out.get("skipped") or "")
        if out.get("ok"):
            if S("SILENCE_STOP"): set_setting("SILENCE_STOP", "")
        elif code and code not in QUIET_STOPS: set_setting("SILENCE_STOP", f"{iso(now)}|{code}|{scrub(str(out.get('why') or ''))[:160]}")
    except Exception as x: log(f"what stopped the Short's job was not noted: {scrub(x)[:100]}", "WARN")


def _doors(now, start):
    """The doors that are shut NOW, the first one first, each as (why, what he can do)."""
    from whatifs import launch as LA, publicdoor as DOOR, shorts2 as SH2, looks as LK, machine_time as MT, governor as G, notify as NT, premise as PRM, formats as FMT, makers as MK, steward as STW
    if DOOR.felt_lock(): yield "no Short is started until a joined ten-second scene has made you feel it", "Once a scene did, open your Sheet, tab Settings, and set the cell SCENE_FELT_OK to TRUE."      # the join with group 2 (his item 1081)
    if LA.lock_state() == "on": yield "YouTube keeps every video of ours private (its upload lock is on)", "Open YouTube Studio on your phone and read the messages from YouTube there. The lock is checked again by itself."
    ok, why = DOOR.judge_ready()
    d = "D" in FMT.short_shares()
    if ok and d: ok, why = DOOR.judge_ready("D")
    if not ok: yield f"{why}, so no film may start or go out", "On GitHub, tab Actions, open 'Calibrate the film judge' and tap Run workflow. Or open Claude and paste this message."
    ok, why = DOOR.tops_ready()                        # the join of 23 Dec 2026: the other doors of publicdoor.may_start - they shut the tick before the Short's job runs, so that job can note nothing (the topic gate is none of them: it stops nothing)
    if not ok: yield f"{why}, so no film may start", CLAUDE
    if DOOR.google_short(): yield "the money counted with Google does not cover one more Short, so none is started", "Recharge Google if its page shows too little; then tap 'I have recharged' on your dashboard's Money tab and type the balance that page shows."
    if DOOR.youtube_refuses(): yield "YouTube refuses our channel, so no Short is started", "Open YouTube Studio with the channel's own account and do the step it names; the pipeline asks again by itself."
    n = sum(1 for r in safe_rows("Specials") if r.get("kind") == "short" and r.get("status") == "AWAITING_APPROVAL")
    if n: yield f"{'a finished Short waits' if n == 1 else f'{n} finished Shorts wait'} for your Approve", "Open your panel and tap Approve (or Reject) on the card."
    b = [r for r in safe_rows("HD_Wait") if str(r.get("kind")) == "short" and (parse_iso(r.get("uploaded")) or start) > start]
    if b and b[-1].get("state") in ("BLOCKED", "LOCKED"): yield "the last finished Short was stopped at the public door by its last check", CLAUDE
    if any(r.get("dedupe_key") == "pipeline_stop|github|special.yml" for r in NT.open_rows()): yield "GitHub refuses to start the job that makes the Shorts", "The GitHub key has most likely ended: make a new key as your panel says under keys. Else " + CLAUDE[:1].lower() + CLAUDE[1:]
    if d and STW.fal_stopped():
        yield STW.fal_stopped(), ("Top it up on fal's page (your panel has the link), then tap 'I have recharged' there and type what fal's page shows." if "our count" in STW.fal_stopped() else STOPS["fal_money"][1])
    if d and MK.none_left(): yield f"{MK.none_left()}, so no Short can be made", "Open Claude, paste this message and ask it to add a new maker."
    if d and LK.ready(): yield "a setting of the Shorts' look, voice or pictures cannot be read", CLAUDE
    ok, why = MT.room("short", now)
    if not ok: yield f"the month's machine time at GitHub is used up ({why})", "Raise the limit in GitHub's settings, or wait: it starts again by itself on the day named."
    if G.monthly_cap_reached() or not SH2._budget_ok(G.short_inr(), now)[0]: yield "this month's money is used up: one more Short does not fit in the plan", "Nothing, if that is right: it starts again by itself on the 1st. More money for this month is your word on the panel."
    made, held = SH2._spent_premises()
    if not any(str(r.get("premise") or "").strip().lower() not in made | held for r in PRM.bench_rows(mark_stale=False)): yield STOPS["no topic"]


def reason(now=None, start=None):
    """(why, what he can do): the first door that is shut now, else how the last tries ended, else the last word of the job, else the cadence's own word,
    else said as it is. Plain words only, never a guess dressed as a cause; a door that cannot be read is passed over. Never raises."""
    from whatifs import shorts2 as SH2, specials as SP
    now = now or now_utc(); start = start or now - dt.timedelta(days=30)
    try:
        for w in _doors(now, start): return w[0][:300], w[1][:300]
    except Exception as x: log(f"a door could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    try:
        tries = [r for r in safe_rows("Specials") if r.get("kind") == "short" and (parse_iso(r.get("ts")) or start) > start
                 and not (r.get("status") == SH2.MAKING and (now - parse_iso(r["ts"])).total_seconds() < 3 * 3600)]      # one that is being made right now is no failure
        last = str(tries[-1].get("status") or "") if tries else ""
        if last.startswith("VOICE_WAITING"): return STOPS["busy" if SH2.BUSY_WHAT in last else "voice"]
        if last.startswith("UPLOAD_WAITING"): return "a finished Short could not be uploaded yet", ITSELF
        if last.startswith("POSTED"): return "a finished Short is uploaded and still waits for its last check before it may be seen", ITSELF
        bad = [r for r in tries if str(r.get("status") or "").startswith(("HELD", "FILE_HELD", "FAILED", SH2.MAKING))]
        if tries and bad and bad[-1] is tries[-1]:
            s = str(bad[-1]["status"]); many = f"{len(bad)} Shorts were tried and none came out" if len(bad) > 1 else "the last Short did not come out"
            if "HELD" in s.split("(")[0]: return f"{many}: {SP.held_words(s)}"[:300].replace("_", " "), "Nothing for you to do yet: the next one is tried by itself. If this card comes a second time, " + CLAUDE[:1].lower() + CLAUDE[1:]
            what = s.split("(", 1)[1].rstrip(")") if "(" in s else "it was cut off"
            return f"{many}: the making broke off ({' '.join(what.replace('_', ' ').split())})"[:300].encode("ascii", "ignore").decode(), CLAUDE
    except Exception as x: log(f"the last Shorts could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    p = str(S("SILENCE_STOP") or "").split("|", 2)
    if len(p) == 3 and (parse_iso(p[0]) or start) > start:
        if p[1] in STOPS: return STOPS[p[1]]
        return f"the job that makes a Short stopped before it began ({' '.join((p[2] or p[1]).replace('_', ' ').split())})"[:300].encode("ascii", "ignore").decode(), CLAUDE
    try:
        due, why = SH2.cadence(now)
        if not due and why: return f"the plan itself waits: {why}"[:300].replace("_", " "), ITSELF
    except Exception as x: log(f"the cadence could not be read for the silence card: {scrub(x)[:120]}", "WARN")
    return "no single cause was found: every door is open and no try is on record", CLAUDE


def text(now, start, resumed):
    why, do = reason(now, start)
    since = ("since you started the pipeline on " if resumed else "since ") + _day(start)
    why = why.rstrip(". ").replace(". ", "; ")      # one sentence: his phone shows the first two of a card - the reason, then what he can do
    return f"Nothing has gone public {since}: {why}. {do} The pipeline is running; this card closes by itself when a video goes out."


def tick(now=None, paused=False):
    """Called by every tick (manage.tick), paused or not. The clock runs from the newest of: the first running tick with a slot in the plan
    (SILENCE_SINCE), his Resume, the last public film. Over limit_days = one alarm; weekly again while it lasts; closed when a film goes out."""
    from whatifs import notify as NT
    now = now or now_utc()
    if S("SILENCE_DAYS", float) <= 0: return "off"
    if paused or not open_slot(now):
        if S("SILENCE_SINCE"): set_setting("SILENCE_SINCE", ""); NT.close_key(KEY, "the pipeline is paused" if paused else "the plan has no video to send out now")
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
    set_setting("SILENCE_TOLD_AT", iso(now)); return "sent"
