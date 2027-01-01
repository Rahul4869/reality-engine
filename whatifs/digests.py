"""The daily and weekly WhatsApp briefs, built only from the owner view. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, re
from whatifs.core import S, log, store, iso, now_utc, set_setting, FAKE, scrub, parse_iso

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

def _risks(view):
    out = []
    m = view.get("money") or {}
    if m.get("cap"):
        pct = 100 * float(m.get("month_spend") or 0) / float(m["cap"])
        if pct >= 70: out.append(f"Spend at {pct:.0f}% of the cap [Cost_Log]")
    eps = store().rows("Episodes")
    held = [e.get("episode_id") for e in eps if e.get("status") in ("HOLD_QC", "AWAITING_APPROVAL", "HELD_BY_OWNER")]
    if held: out.append(f"Waiting for you: {', '.join(held[-3:])} [Episodes]")
    from whatifs.notify import INFORM_KINDS
    opn = [r for r in store().rows("Owner_Actions") if str(r.get("status", "")).upper() in ("", "QUEUED", "PENDING", "SENT", "OPEN") and r.get("kind") not in INFORM_KINDS]      # v12 V4
    if S("TWO_SCREENS_ON", bool):                                                     # v12 B-OWNER: the count is "Needs you" - one definition (notify.needs)
        from whatifs import notify as NT; opn = NT.waiting()
    if len(opn) > 2: out.append(f"{len(opn)} open decisions on the dashboard [Owner_Actions]")
    return out or ["No risks flagged [rule-based check of spend, holds and open decisions]"]

def compose(kind="daily", demo=False, now=None):
    from whatifs import owner_view as OV, charts as CH, scoreboard as SB
    now = now or now_utc(); v = OV.build(demo=demo)
    head = ("[DEMO] " if demo else "") + ("Morning brief" if kind == "daily" else "Weekly brief") + f", {now.astimezone(IST):%a %d %b}"
    from whatifs.org import strategy as STR
    def _part(fn, name):                                                       # V4's finish C16: each part of the CEO in its own try
        try: return fn(now)
        except Exception as e: log(f"{kind} brief: {name} was not built: {scrub(e)[:120]}", "WARN"); return f"{name}: not available right now ({scrub(e)[:80]})"
    parts = [f"*{head}*"] + [p for p in (_part(SB.line, "Scoreboard"), _part(STR.brief, "*Decisions*")) if p]      # v12 V4: the scoreboard, then Strategy's part *Decisions* ("" with STRATEGY_ON FALSE)
    parts += [OV.render("today", v), OV.render("numbers", v), OV.render("observations", v), OV.render("strategy", v),
              OV.render("hot_topics", v), OV.render("recommendations", v)]
    if kind == "weekly": parts += [OV.render("experiments", v), OV.render("money", v), learned(demo)]
    parts.append("*Risks*\n" + "\n".join(f"- {r}" for r in (_risks(v) if not demo else ["DEMO: spend at 62% of the cap [Cost_Log]"])))
    chart = CH.numbers_chart(v) or CH.money_chart(v)
    return "\n\n".join(parts), chart

def due(kind, now=None):
    if not S("DIGEST_WA_ON", bool) or kind == "daily" and not S("DAILY_BRIEF_ON", bool): return False      # 1 Jan 2027 (his item 1882): no morning message; Sunday's goes on
    now = (now or now_utc()).astimezone(IST)
    if now.hour < S("DIGEST_DAILY_HOUR_IST", int): return False
    if kind == "daily": return str(S("DIGEST_DAILY_SENT") or "")[:10] != now.date().isoformat()
    wk = f"{now.isocalendar()[0]}-W{now.isocalendar()[1]:02d}"
    return now.strftime("%a") == str(S("DIGEST_WEEKLY_DAY") or "Sun")[:3] and str(S("DIGEST_WEEKLY_SENT") or "") != wk

def send(kind="daily", demo=False, now=None):
    """The brief of the day or the week. v12 B-OWNER: with TWO_SCREENS_ON it is the morning message (`_send_new`); FALSE = the older brief."""
    if S("TWO_SCREENS_ON", bool): return _send_new(kind, now)
    return _send_old(kind, demo, now)

def _send_old(kind="daily", demo=False, now=None):
    """The older brief, word for word (the switch off)."""
    from whatifs import wa as WA, publish as PUB
    now = now or now_utc(); text, chart = compose(kind, demo, now)
    sent = "email"
    if WA.configured() or FAKE:
        if WA.in_window(now) or FAKE:
            took = WA.send_text(text) or FAKE
            if chart: WA.send_image(chart, "Numbers" + (" (DEMO)" if demo else ""))
            WA.send_buttons("Open a section:", [("Menu", "MENU|menu"), ("Numbers", "MENU|numbers"), ("What to post", "MENU|recommendations")]); sent = "whatsapp" if took else "whatsapp_failed"      # V4's finish C15: stamped only when WhatsApp took the text
        else:
            took = WA.send_template(f"Your {kind} brief is ready ({text.splitlines()[0].strip('*')}).", ["Menu", "Numbers", "Pause"], ["MENU|menu", "MENU|numbers", "PAUSE"]); sent = "template" if took else "whatsapp_failed"
    mailed = False
    try: mailed = bool(PUB.email(f"Reality Engine {kind} brief", "<pre style='font-family:inherit;white-space:pre-wrap'>" + text.replace("<", "&lt;") + "</pre>"))
    except Exception as e: log(f"{kind} brief e-mail failed: {scrub(e)[:120]}", "WARN")
    if sent == "whatsapp" or mailed:                                              # v12 V4: what was shown is stamped only when it went
        try:
            from whatifs.org import strategy as STR; STR.briefed(now)
        except Exception as e: log(f"the brief's rows were not stamped: {scrub(e)[:120]}", "WARN")
        try:                                                                      # FIX-B9a (CR-B9 item 9): the time it went is kept in its own try - a failed write never skips the stamp above
            from whatifs.org import desk as DK9; DK9.went(now)
        except Exception as e: log(f"the brief's time was not kept: {scrub(e)[:120]}", "WARN")
    if kind == "daily": set_setting("DIGEST_DAILY_SENT", now.astimezone(IST).date().isoformat())
    else: set_setting("DIGEST_WEEKLY_SENT", f"{now.astimezone(IST).isocalendar()[0]}-W{now.astimezone(IST).isocalendar()[1]:02d}")
    log(f"{kind} brief sent ({sent})"); return {"kind": kind, "via": sent, "chars": len(text), "chart": bool(chart)}

# ------------------------------------------------------------------ v12 B-OWNER (PART 4, item 150): the morning message and the "Needs you" list
POST_HEAD = "This week's community post, ready to paste:"      # UPDATE2 G11
_LOWER_FIRST = ("the", "a", "an", "your", "you", "every", "all", "our", "its", "there", "no", "one")

_OPENING = re.compile(r"^\s*what\s+(?:if|happens\s+(?:if|when)|would\s+happen\s+if)\s+", re.I)

def _plain_case(title, told):
    """A headline's capitals taken off: a word keeps its capital only where the idea's own sentence writes it so in mid-sentence (a name)."""
    words = str(title or "").split()
    if sum(w[:1].isupper() for w in words) * 2 <= len(words): return " ".join(words)
    bare = lambda w: w.strip(".,!?'\":;"); ws = str(told or "").split()
    names = {bare(w) for i, w in enumerate(ws) if i and w[:1].isupper() and not ws[i - 1].endswith((".", "!", "?", ":"))}
    if len(names) * 2 > len(ws): names = set()      # the sentence is a headline itself: it says nothing about names
    return " ".join(w if bare(w) in names or w == "I" or w.startswith(("I'", "I\u2019")) else w.lower() for w in words)

def _next_of_ours(now):
    """The what-if our own road makes next (tab Stories: the film in the making, those written ahead, else the ideas that wait), its opening taken off; "" = none."""
    from whatifs import comicfilm as CF
    waiting = CF.ideas(now)
    papers = CF.open_films() + CF._line() + CF._ready()
    told = {str(r.get("id")): CF._js(r) for r in CF.ST.rows(CF.IDEA)}
    for title, idea in [(p.get("title"), told.get(str(p.get("idea"))) or {}) for p in papers] + [(d.get("title"), d) for _r, d in waiting]:
        title = " ".join(str(title or "").split())
        if _OPENING.match(title) and (idea.get("pitch") or idea.get("wish")): return _plain_case(_OPENING.sub("", title), idea.get("pitch") or idea.get("wish")).rstrip(" ?.!")
    return ""

def community_post(now=None):
    """UPDATE2 G11: the weekly message's one block, text only - POST_HEAD and ONE question about the next what-if, built by code (the brief has no
    model call: none is added) from the next planned topic: the premise of the next long video not yet out (its slot ahead), else the bench's best
    ready premise. '' when nothing is planned or a read fails (the message goes as before). Never raises."""
    try:
        now = now or now_utc(); far = dt.datetime.max.replace(tzinfo=dt.timezone.utc)
        from whatifs import storyshort as STY
        if STY.on():      # the films we make now: never a resting tab
            what = _next_of_ours(now)
            return POST_HEAD + "\n" + f"What would you do first if {what}?" if what else ""
        eps = [r for r in store().rows("Episodes") if str(r.get("premise") or "").strip() and (parse_iso(r.get("slot_et")) or far) >= now
               and str(r.get("status") or "").upper() not in ("KILLED", "FAILED", "DROPPED", "SKIPPED")]
        prem = str(min(eps, key=lambda r: parse_iso(r.get("slot_et")) or far)["premise"]) if eps else ""
        if not prem.strip():
            from whatifs import premise as PRM
            prem = next((str(b["premise"]) for b in PRM.bench_rows(mark_stale=False) if str(b.get("premise") or "").strip()), "")
        what = " ".join(_OPENING.sub("", prem.strip()).split()).rstrip(" ?.!")
        if not what: return ""
        if what.split()[0].lower() in _LOWER_FIRST: what = what[:1].lower() + what[1:]
        return POST_HEAD + "\n" + f"What would you do first if {what}?"
    except Exception as e: log(f"the weekly community post was not built: {scrub(e)[:120]}", "WARN"); return ""

def head(kind="daily", now=None):
    """The morning message's head: numbers and facts, at most 8 lines and 700 characters, no greeting and no filler - a line appears only when it
    has something to say. Sunday's is the weekly message, with the week's numbers. UPDATE2 G11: the weekly message carries its community
    post (community_post, two lines) before the desk's line, only in the room its lines leave inside 8 lines and 700 characters - never in the
    place of an alarm, "Needs you" or any line above it (a week without that room has no post)."""
    from whatifs import notify as NT, scoreboard as SB
    now = now or now_utc(); loc = now.astimezone(IST)
    lines = [f"{'Weekly' if kind == 'weekly' else 'Morning'} message, {loc:%a %d %b}"]
    need = sorted([r for r in NT.waiting() if kind == "weekly" or not NT.said_once(r, now)], key=lambda r: str(r.get("expires_at") or "9999"))      # 24 Dec 2026: what waits for him stands first, by its name, before every figure
    first = next((r for r in need if r.get("expires_at") and not NT.overdue(r)), None)      # DASH1 L (4): "the first closes on" names a time still ahead
    from whatifs import plain as PL
    name = NT.first_card(now, weekly=kind == "weekly") if need else ""; whose = PL.words(min((first or {}).get("rows") or [first], key=lambda r: str(r.get("expires_at") or "9999")))["title"] if first else ""; whose = "the first" if whose == name else f'"{whose}"'      # a date beside another card's name says whose it is
    lines.append(f"Needs you: {len(need)}" + (f" - first: {name}" if need else "") + (f" ({whose} closes on {NT.his_time(first['expires_at'])}: {first.get('default_action') or 'it waits'})" if first else ""))      # TOOLS PART B W7
    for r in [r for r in NT.open_rows() if NT.klass(r.get("kind")) == NT.ALARM and not NT.stale(r) and not NT.hushed(r)]:      # DASH1 L: one past its lapse is listed nowhere
        name, says = NT.headline(r), str(r.get("text") or ""); lines.append("ALARM open: " + NT.subject((name + ": " if NT.stand(r) and says[:8] != name[:8] else "") + says, 120))      # whole words; a name its text begins with is not said twice
    try:                                                                              # 24 Dec 2026: a day on which a film was held is never passed over
        from whatifs import remake as RMK
        if (hl := RMK.morning(now)): lines.append(hl)
    except Exception as e: log(f"the morning head's line about a held film was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # the month in one line: films made and still to come, and what is left
        try:
            from whatifs import governor as G
            if (ml := G.month_line(now)): lines.append(ml)
        except Exception as e: log(f"the weekly line of the month's films was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # K37: what of the week's films was made by a worse way than our best, in plain words
        try:
            from whatifs import worse as WS
            if (wl := WS.week_line(now)): lines.append(wl)
        except Exception as e: log(f"the weekly line of what was not at our best was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # K82: what was covered most often is what the making must do better
        try:
            from whatifs import badsecond as BAD
            if (bl := BAD.week_line(now)): lines.append(bl)
        except Exception as e: log(f"the weekly line of what was covered was not built: {scrub(e)[:120]}", "WARN")
    try: sb = SB.line(now)
    except Exception as e: sb = ""; log(f"the morning head's scoreboard line was not built: {scrub(e)[:120]}", "WARN")
    if sb: lines.append(sb)
    if kind == "weekly":
        try:
            from whatifs import owner_view as OV
            wk = next((l[2:] for l in OV.render("numbers", OV.build()).splitlines() if l.startswith("- ")), "")
            if wk: lines.append("This week: " + wk)
        except Exception as e: log(f"the weekly head's numbers were not built: {scrub(e)[:120]}", "WARN")
    money = sorted([r for r in NT.open_rows() if r.get("kind") in ("topup", "expiry") and not NT.stale(r)], key=lambda r: str(r.get("created") or ""), reverse=True)      # FACE2 F2: the newest first,
    money = [r for i, r in enumerate(money) if r.get("kind") != "topup" or not any(x.get("kind") == "topup" for x in money[:i])]                   # one top-up line: the newest says today's state
    lines += [NT.whole(r.get("text") or "", 120) for r in money][:2]
    try:                                                                              # v12 V4b step 10 (memo 3.10 THE REPORT (c)): the money line, on the day the weekly line is due
        from whatifs.org import strategy as STR, finance as FIN
        ml = FIN.lapse_lines(now) if STR.weekly_day(now, IST) else []
        if ml: lines.append(NT.whole(" ".join(ml), 240))
    except Exception as e: log(f"the morning head's credit line was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly" and NT.cards_on():                                             # CARDS 4: what the pipeline did itself, in ONE line, once a week; the mail holds each line whole
        try:
            did = NT.done_by_itself(now)
            if did: lines.append(NT.subject("Done by itself this week: " + " ".join(did), 240))
        except Exception as e: log(f"the weekly head's line of what was done by itself was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # REST W7: his 15-day yardstick - the dashboard's own line (dash._yardstick), word for word
        try:
            from whatifs import dash as DS
            y = DS._yardstick(now)
            if y: lines.append(y)
        except Exception as e: log(f"the weekly head's yardstick line was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # the long films' first-try line: one plain line in the weekly message
        try:
            from whatifs import firsttry as FT
            if (ft := FT.line(now)): lines.append(ft)
        except Exception as e: log(f"the weekly line of the long films' first tries was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # JOB K17 D: a judge's question that lost its force, one plain line
        from whatifs import badrule as BR
        if (jl := BR.advice_line()): lines.append(jl)
    if kind == "weekly" and loc.day <= 7:                                             # the month's first weekly message: how much of what was ordered was right at once (24 Dec 2026)
        try:
            from whatifs import storytries as TRY
            if (ft := TRY.line(now)): lines.append(ft)
        except Exception as e: log(f"the month's line of the first tries was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # ONEPOST: a Reel no platform has confirmed for a day - one line, nothing to tap
        try:
            from whatifs import release as REL
            ua = REL.unanswered(now)
            if ua: lines.append(ua)
        except Exception as e: log(f"the weekly head's unconfirmed Reels were not read: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # UPDATE 1 U11: at most 3 lines of what winning channels do and we cannot yet - after the
        from whatifs import notdone as ND                                             # alarms, "Needs you" and the money lines (never in their place); a line the cut leaves out
        lines += [l for l, _g in ND.week_lines(now)]                                  # stays on the dashboard and waits for the next weekly message (stamped told only once it went)
    if kind == "weekly":                                                              # 1 Jan 2027: what is stale in our own papers and records holds no film any more; it is said here, last of all
        try:
            from whatifs import contract as CON
            if (pl := CON.paper_line(now)): lines.append(pl)
        except Exception as e: log(f"the weekly head's line on our own papers was not built: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs.org import desk as DK; ans = len(DK.lines(now))
    except Exception as e: ans = 0; log(f"the morning head's answers were not counted: {scrub(e)[:120]}", "WARN")
    try: dl = DK.brief_line(now)
    except Exception as e: dl = ""; log(f"the morning head's desk line was not built: {scrub(e)[:120]}", "WARN")
    tail = dl or (f"Answers to your inputs: {ans}" if ans else "")
    post = community_post(now) if kind == "weekly" else ""                           # UPDATE2 G11: only in the room the lines above leave
    if post and len(lines) + 2 + bool(tail) <= 8 and len("\n".join(lines)) + len(post) + len(tail) + 2 <= 700: tail = post + ("\n" + tail if tail else "")
    k = 8 - len(tail.splitlines()) if tail else 8
    if tail: return NT.whole("\n".join(lines[:k]), 700 - len(tail) - 1) + "\n" + tail      # CODEREVIEW_B9_2 C: the desk's slot is reserved - the cut never takes his answers
    return NT.whole("\n".join(lines[:8]), 700)

def whole(now=None):
    """The eight groups in full - the mail of the morning message (the copy cannot open on a tap)."""
    from whatifs import wa as WA, owner_view as OV
    view = OV.build(); return "\n\n".join(WA.group_text(g, view, now, cut=None) for g, _t in WA.MENU_GROUPS)

def own_lines(now=None):
    """The open rows (23 Dec 2026): what the engine settled alone this week and he only reads - a line of the weekly mail, never a card. [] for nothing."""
    from whatifs import remake as RMK, topicroad as ROAD, makeup as MU, lifetime as LIFE, storycold as COLD, leavelook as LL, clickrules as CKR, longcold as LCOLD, marketeye as ME, samestory as SAME, worse as WS, badrule as BR0, decided as DEC0, comicfilm as CF, wave as WAVE
    out = []
    for name, fn in (("what was not at our best", WS.week_lines), ("our judges", lambda t: [x] if (x := BR0.advice_line()) else []), ("the switches that stand off", DEC0.off_line), ("the films refused twice", RMK.week), ("the things a viewer touches", ROAD.touch_line), ("what lapsed", MU.lapse_line), ("who stayed", LIFE.stayed_line), ("the ask", COLD.ask_said), ("where a stranger would leave", LL.week_line), ("the covers changed", CKR.week_lines), ("the long films' first shut door", LCOLD.week_lines), ("the market's new look", ME.week_line), ("a film that waits for its movement", CF.lost_lines), ("the wave board", WAVE.week_line), ("our films' own stories", SAME.week_lines)):
        try: out += fn(now)
        except Exception as e: log(f"the weekly mail's line of {name} was not built: {scrub(e)[:120]}", "WARN")
    return out

WEEK_LINES, WEEK_CHARS = 8, 640      # the Sunday message: what one WhatsApp template carries whole

def week_text(now=None):
    """THE ONE MESSAGE OF THE WEEK (1 Jan 2027, his item 1882), at most WEEK_LINES lines: what went up, whether people stayed, the road to 1,000 subscribers, what it learned, what comes next, rupees spent and left, what waits
    for him. Every figure comes from the same functions as his dashboard's first screen (whatifs/face.py). A line that could not be read is left out, never guessed."""
    from whatifs import dash as DS, face as FACE, notify as NT
    now = now or now_utc(); loc = now.astimezone(IST); lines = [f"Your week, {loc:%a} {loc.day} {loc:%b}"]
    def add(name, fn):
        try: lines.extend(x for x in [fn()] if x)
        except Exception as e: log(f"the week's line of {name} was not built: {scrub(e)[:120]}", "WARN")
    def went():
        films = NT._week_public(now)
        return "Went up: " + NT.week_line(now) if films else ("N" + NT.week_line(now)[1:]).replace("the film judge is not calibrated yet", "the check that watches every film has not passed its own test yet")
    def road():
        b = {x["id"]: x for x in (DS._goal().get("bars") or [])}; s, h = b.get("subs") or {}, b.get("hours") or {}
        if s.get("v") is None: return ""
        more = s.get("change_7d"); return f"Channel: {s['v']:,} of {s['of']:,} subscribers" + (f" ({more:+,.0f} this week)" if more else "") + (f", {h['v']:,.0f} of {h['of']:,} watch hours." if h.get("v") is not None else ".")
    def rupees(): m = FACE.money(now); return f"{m['month']}: Rs {m['spent']:,} spent, Rs {m['left']:,} left."
    def next_(): r = (FACE.coming(now)["rows"] or [None])[0]; return f"Next: {r['what'].lower()} '{NT.subject(r['title'], 60)}'. {r['say']}".strip() if r else ""
    def waits(): n = len(NT.waiting(now)); first = NT.first_card(now, weekly=True) if n else ""; return f"Waits for you: {n}" + (f" - first: {first}." if first else ".") if n else "Nothing waits for you."
    add("what went up", went); add("who stayed", lambda: " ".join(r["say"] for r in FACE.stay(now)["rows"])); add("the channel", road)
    add("what was learned", lambda: "Learned: " + NT.subject(FACE.learned(now)["rows"][0], 130) if FACE.learned(now)["rows"] else ""); add("what comes next", next_); add("the money", rupees)
    add("what waits", waits); last = lines.pop() if lines[-1].startswith(("Waits for you", "Nothing waits")) else ""
    for head in ("Learned: ", "People watch ", "Next: ", "Went up: "):      # too long for one template: whole lines go, the least pressing first; rupees and what waits for him never
        if len("\n".join(lines + [last])) > WEEK_CHARS: lines = [x for x in lines if not x.startswith(head)]
    return "\n".join(lines[:WEEK_LINES - 1] + ([last] if last else []))

def _stamp(now, top="", week=False):
    """What he was shown is stamped: the decisions, the time it went, and (weekly) the not-done lines that stood in it. Each in its own try."""
    if week:
        try:
            from whatifs import notdone as ND; ND.told([(l, g) for l, g in ND.week_lines(now) if not top or l in top], now)
        except Exception as e: log(f"the not-done lines were not stamped told: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs.org import strategy as STR; STR.briefed(now)
    except Exception as e: log(f"the message's rows were not stamped: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs.org import desk as DK9; DK9.went(now)
    except Exception as e: log(f"the message's time was not kept: {scrub(e)[:120]}", "WARN")

def board_told(now=None):
    """No morning message (DAILY_BRIEF_ON FALSE): the dashboard carries what it carried. Once a day, when the dashboard really took a new reading (dash.publish), at the first one after DIGEST_DAILY_HOUR_IST, everything that
    waited for that message's stamp is stamped, so nothing piles up and no card says that nobody told him. The not-done lines stand on the board from Sunday to Sunday."""
    from whatifs import notify as NT
    if not NT.few_on() or S("DAILY_BRIEF_ON", bool): return False
    now = now or now_utc(); loc = now.astimezone(IST)
    if loc.hour < S("DIGEST_DAILY_HOUR_IST", int) or str(S("DIGEST_DAILY_SENT") or "")[:10] == loc.date().isoformat(): return False
    _stamp(now, week=loc.strftime("%a") == str(S("DIGEST_WEEKLY_DAY") or "Sun")[:3]); set_setting("DIGEST_DAILY_SENT", loc.date().isoformat()); return True

def _send_week(now):
    """The Sunday message: WhatsApp, and by mail only when WhatsApp did not take it."""
    from whatifs import wa as WA, publish as PUB
    top = week_text(now); took = mailed = ""
    try: took = WA.push("morning", now=now, text=top, label=WA.OPEN_LABELS["week"])
    except Exception as e: log(f"the week's message was not pushed: {scrub(e)[:120]}", "WARN")
    if not took:
        try: mailed = PUB.email("Reality Engine: your week", "<p>" + top.replace("<", "&lt;").replace("\n", "<br>") + "</p>")
        except Exception as e: log(f"the week's mail failed: {scrub(e)[:120]}", "WARN")
    loc = now.astimezone(IST); sent = "whatsapp" if took else "email" if mailed else "none"
    if sent == "none": log("the week's message went neither on WhatsApp nor by mail: the next tick tries again", "WARN"); return {"kind": "weekly", "via": sent, "chars": len(top), "chart": False}
    _stamp(now, week=True); set_setting("DIGEST_DAILY_SENT", loc.date().isoformat()); set_setting("DIGEST_WEEKLY_SENT", f"{loc.isocalendar()[0]}-W{loc.isocalendar()[1]:02d}")
    log(f"weekly message sent ({sent})"); return {"kind": "weekly", "via": sent, "chars": len(top), "chart": False}

def _send_new(kind="daily", now=None):
    """The morning message: ONE WhatsApp push (`wa.push("morning")`: the head and the eight groups' list, or the one template outside the window) and
    the mail of the WHOLE message. What it showed is stamped only when WhatsApp took the push or the mail went (V4's rule). The weekly message
    replaces the morning message of its day (Sunday): both clocks are stamped."""
    from whatifs import wa as WA, publish as PUB, notify as NT
    now = now or now_utc()
    if kind == "weekly" and NT.few_on(): return _send_week(now)
    top = head(kind, now); took = ""
    gone = NT.away_text(now)      # job 107 (1): he is away: this message is the day's one, and it opens with the day's three lines
    if gone: top = gone + "\n\n" + top
    try: took = WA.push("morning", now=now, text=top)
    except Exception as e: log(f"the {kind} message was not pushed: {scrub(e)[:120]}", "WARN")
    mailed = False
    did = NT.done_by_itself(now) if kind == "weekly" and NT.cards_on() else []      # CARDS 4
    did += [x for x in own_lines(now) if x not in top] if kind == "weekly" else []      # what the head says already is not said twice
    try: text = top + ("\n\n*Done by itself this week*\n" + "\n".join("- " + x for x in did) if did else "") + "\n\n" + whole(now)
    except Exception as e: text = top; log(f"the {kind} message's groups were not built - the mail carries the head alone: {scrub(e)[:120]}", "WARN")      # FINISHED BY FABLE (CA2-12b, R1-101): a raise here left the day unstamped and re-sent the billed push at every tick
    try: mailed = bool(PUB.email(NT.mail_subject(f"{kind} brief", now), "<pre style='font-family:inherit;white-space:pre-wrap'>" + text.replace("<", "&lt;") + "</pre>"))
    except Exception as e: log(f"{kind} message e-mail failed: {scrub(e)[:120]}", "WARN")
    if took or mailed:
        _stamp(now, top, week=kind == "weekly")      # UPDATE 1 U11: a not-done line that WENT leaves; one the head's cut left out waits for next week
    loc = now.astimezone(IST); set_setting("DIGEST_DAILY_SENT", loc.date().isoformat())
    if kind == "weekly": set_setting("DIGEST_WEEKLY_SENT", f"{loc.isocalendar()[0]}-W{loc.isocalendar()[1]:02d}")
    sent = "whatsapp" if took else ("email" if mailed else "none")
    log(f"{kind} message sent ({sent})"); return {"kind": kind, "via": sent, "chars": len(text), "chart": False}

def _due_again(rows, now, day):
    """CARDS 5: is there a reason to send the list today? A row he was not told of yet, a deadline within the next 24 hours, or an open matter that stops
    his videos or his money last said notify.AGAIN_DAYS days ago. Returns (yes or no, what the cell NEEDS_SAID holds afterwards: "<row>=<day>" a row still open)."""
    from whatifs import notify as NT
    said = {a: b for a, _e, b in (x.partition("=") for x in str(S("NEEDS_SAID") or "").split(",")) if parse_iso(f"{b}T00:00:00Z")}      # what cannot be read counts as not said
    rows = [x for r in rows for x in (r.get("rows") or [r])]; k = lambda r: f"{r.get('id')}:{r['kind']}" if str(r.get("id")).startswith("bal:") else str(r.get("id"))      # a balance that goes from low to empty is new
    def why(r):
        own = parse_iso(r.get("delivered_at")); last = said.get(k(r)) or (own and own.astimezone(IST).date().isoformat())      # 24 Dec 2026: a card that had its own mail or push was told that day
        end = parse_iso(r.get("expires_at")); alarm = NT.klass(r.get("kind")) == NT.ALARM      # an alarm is said by its own push and its own reminders, never a second time by this list
        if NT.few_on() and NT.road(r) == NT.BOARD and r.get("kind") in NT.KINDS: return False      # the law: it stands on the dashboard only
        if not last and not alarm or (end and now <= end <= now + dt.timedelta(hours=24)): return True
        return not NT.few_on() and not alarm and NT.stops(r) and (day - dt.date.fromisoformat(last)).days >= NT.AGAIN_DAYS
    go = any([why(r) for r in rows])
    return go, ",".join(f"{k(r)}={day.isoformat() if go else said[k(r)]}" for r in rows if go or k(r) in said)

def needs_tick(now=None):
    """The "Needs you" list: at the first tick at or after NEEDS_HOUR_IST (India time), once a day, only when a decision is open - ONE WhatsApp push
    and its mail (none beside the digest of the same hour, which holds the list). No decision open = no message. CARDS 5: and only on a day with a reason (`_due_again`), never every day."""
    from whatifs import wa as WA, notify as NT, publish as PUB
    now = now or now_utc(); loc = now.astimezone(IST)
    if loc.hour < S("NEEDS_HOUR_IST", int) or str(S("NEEDS_SENT") or "")[:10] == loc.date().isoformat(): return False
    rows = NT.waiting()
    if not rows or NT.away(now): return False      # job 107 (1): while he is away the morning message names what waits: no second message
    go, said = _due_again(rows, now, loc.date()) if NT.cards_on() else (True, None)
    keep = lambda: said is not None and said != str(S("NEEDS_SAID") or "") and set_setting("NEEDS_SAID", said)
    if not go: keep(); return False
    went = False                                                                       # 23 Dec 2026: a row counts as said only when the message or the mail went out
    try: went = bool(WA.push("needs", now=now))
    except Exception as e: log(f"the needs list was not pushed: {scrub(e)[:120]}", "WARN")
    n = len(rows); rows = [x for r in rows for x in r.get("rows") or [r]]              # CARDS 7: the mail holds each joined decision whole
    dg = NT.digest_at(); recent = bool(dg) and 0 <= (now - dg).total_seconds() < 3600
    def _item(r):
        btns = " ".join(f"<a href='{NT.link(v, r['id'])}'>{l}</a>" for l, v in __import__("json").loads(r.get("buttons") or "[]") if NT.link(v, r["id"]))
        txt = NT.whole(str(r.get("text") or ""), 300).replace("<", "&lt;")
        dflt = f" - if you do nothing: {str(r['default_action']).replace('<', '&lt;')}" if r.get("default_action") else ""
        return f"<li>{txt}{dflt}" + (f" {btns}" if btns else "") + "</li>"
    try: went = went and NT.few_on() or recent or bool(PUB.email(f"Reality Engine: {n} decision{'s' if n != 1 else ''} need you", "<ul>" + "".join(_item(r) for r in rows) + "</ul>")) or went
    except Exception as e: log(f"the needs list e-mail failed: {scrub(e)[:120]}", "WARN")
    if not went: log("the needs list went out neither on WhatsApp nor by e-mail: nothing counts as said, the next tick tries again", "WARN"); return False
    keep(); set_setting("NEEDS_SENT", loc.date().isoformat()); return True

def tick(now=None):
    out = []
    for kind in ("weekly", "daily"):
        try:
            if due(kind, now): out.append(send(kind, now=now))
        except Exception as e: log(f"{kind} brief failed: {scrub(e)[:120]}", "WARN")
    if S("TWO_SCREENS_ON", bool):                                                  # v12 B-OWNER: the evening list
        try:
            if needs_tick(now): out.append({"kind": "needs"})
        except Exception as e: log(f"the needs list failed: {scrub(e)[:120]}", "WARN")
    return out

def learned(demo=False):
    """v11 (K155 report): the week's learning in plain words - proven / promising / disproven techniques with the evidence, and whether the
    forecasts beat simply guessing the channel median (honest: 'too few measured videos' until there are 8)."""
    if demo:
        return ("*What we learned (DEMO DATA)*\n- Proven: verdict-first cold opens (+3.1 pts stayed-to-watch, 7 Shorts, P=0.93)\n"
                "- Promising: object-on-trial titles (P=0.78)\n- Disproven: countdown hooks (P=0.22, retired for 60 days)\n- Forecasts: learning")
    try:
        from whatifs import brain as BR
        v = BR.verdicts()
    except Exception as e:
        return f"*What we learned*\n- not available this week ({str(e)[:80]})"
    def line(r): return f"{r.get('family')}={r.get('level')} ({r.get('format')}, {r.get('n_videos')} videos, P={float(r.get('p_beats_baseline') or 0):.2f}, {float(r.get('effect_pp') or 0):+.1f} pts)"
    out = ["*What we learned* [Technique_Evidence]"]
    for name, key in (("Proven", "proven"), ("Promising", "promising"), ("Disproven (retired 60 days)", "retired")):
        rows = v.get(key) or []
        out.append(f"- {name}: " + ("; ".join(line(r) for r in rows[:3]) if rows else "none yet"))
    out.append(f"- Forecasts: {v.get('learning')}")
    from whatifs.org import learning as LRN; out += ["- " + x for x in LRN.summary()]      # v12 B8 step 6: the docket's verdicts, D13's score, the jury's hit rate
    return "\n".join(out)

