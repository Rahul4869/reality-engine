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
        if pct >= 70: out.append(f"Spend at {pct:.0f}% of the cap: the controller will use cheaper tiers (fewer stills), never fewer animated scenes [Cost_Log]")
    eps = store().rows("Episodes")
    held = [e.get("episode_id") for e in eps if e.get("status") in ("HOLD_QC", "AWAITING_APPROVAL", "HELD_BY_OWNER")]
    if held: out.append(f"Waiting for you: {', '.join(held[-3:])} [Episodes]")
    from whatifs.notify import INFORM_KINDS
    opn = [r for r in store().rows("Owner_Actions") if str(r.get("status", "")).upper() in ("", "QUEUED", "PENDING", "SENT", "OPEN") and r.get("kind") not in INFORM_KINDS]      # v12 V4
    if S("TWO_SCREENS_ON", bool):                                                     # v12 B-OWNER: the count is "Needs you" - one definition (notify.needs)
        from whatifs import notify as NT; opn = NT.needs()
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
    if not S("DIGEST_WA_ON", bool): return False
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
            WA.send_template(f"Your {kind} brief is ready ({text.splitlines()[0].strip('*')}).", ["Menu", "Numbers", "Pause"], ["MENU|menu", "MENU|numbers", "PAUSE"]); sent = "template"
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

def community_post(now=None):
    """UPDATE2 G11: the weekly message's one block, text only - POST_HEAD and ONE question about the next what-if, built by code (the brief has no
    model call: none is added) from the next planned topic: the premise of the next long video not yet out (its slot ahead), else the bench's best
    ready premise. '' when nothing is planned or a read fails (the message goes as before). Never raises."""
    try:
        now = now or now_utc(); far = dt.datetime.max.replace(tzinfo=dt.timezone.utc)
        eps = [r for r in store().rows("Episodes") if str(r.get("premise") or "").strip() and (parse_iso(r.get("slot_et")) or far) >= now
               and str(r.get("status") or "").upper() not in ("KILLED", "FAILED", "DROPPED", "SKIPPED")]
        prem = str(min(eps, key=lambda r: parse_iso(r.get("slot_et")) or far)["premise"]) if eps else ""
        if not prem.strip():
            from whatifs import premise as PRM
            prem = next((str(b["premise"]) for b in PRM.bench_rows(mark_stale=False) if str(b.get("premise") or "").strip()), "")
        what = " ".join(re.sub(r"^\s*what\s+if\s+", "", prem.strip(), flags=re.I).split()).rstrip(" ?.!")
        if not what: return ""
        if what.split()[0].lower() in _LOWER_FIRST: what = what[:1].lower() + what[1:]
        return POST_HEAD + "\n" + f"What would you do first if {what}?"
    except Exception as e: log(f"the weekly community post was not built: {scrub(e)[:120]}", "WARN"); return ""

def _because(sid):
    """MENDS 8: the ONE thing the pipeline changed by itself because of the week's views, as the rows say it: a second Short on the best one (tab
    Breakout_Queue), else what cold start changes now (coldstart.mode); "nothing" when nothing was - never a change that is not on record."""
    q = [r for r in store().rows("Breakout_Queue") if str(r.get("video_key") or "") == str(sid)]; s = str(q[-1].get("status") or "").upper() if q else ""
    if s == "DONE": return "a second Short on it was made"
    if s in ("ORDERED", "OVERDUE", "APPROVED", "FOLLOWUP 1"): return "a second Short on it is ordered"
    from whatifs import coldstart as CS, formats as FMT
    w = CS.mode(); ow = CS._opening_words() if w == "opening" else ""
    if w == "topic": return "the next topics come from what wins on small what-if channels"
    if w == "pace" and set(FMT.short_shares()) - {"D"}: return "the next Shorts move and speak a little faster"      # form D keeps the pace its judge measures (shortab.views)
    return f"the next Shorts get {ow}" if ow else "nothing"

def week_line(now=None):
    """MENDS 22 Dec 2026 point 8 (RULINGS R5): ONE line of quality a week, in the weekly message (`head`) and on his page (dash._videos): the Shorts
    out in the last 7 days; of those whose 48-hour mark fell in them the best one with its views at that mark (tab Monitor48) beside our usual (the
    median of the earlier Shorts, from BREAKOUT_MIN_HISTORY of them); and the one thing changed because of these views. Rows only read; '' when
    no Short is out or read, or a read fails. Never raises."""
    try:
        import statistics
        from whatifs import ladder as LAD
        now = now or now_utc(); week, two = dt.timedelta(days=7), dt.timedelta(hours=48); pub = LAD.posted_at(); mon = {str(m.get("yt_id")): m for m in store().rows("Monitor48")}; out = []
        for r in store().rows("Specials"):
            if str(r.get("kind") or "").lower() != "short" or not r.get("yt_id") or not str(r.get("status") or "").upper().startswith("POSTED"): continue
            m = mon.get(str(r["yt_id"])) or {}; at = parse_iso(pub.get(r.get("id")) or m.get("published") or r.get("ts"))
            if at and at <= now: out.append((at, float(m["v48"]) if str(m.get("v48") if m.get("v48") is not None else "").strip() else None, r))
        n = sum(1 for at, _v, _r in out if now - at < week); read = [x for x in out if x[1] is not None and dt.timedelta(0) <= now - (x[0] + two) < week]
        if not read: return f"Shorts this week: {n} out; no 48-hour views yet." if n else ""
        _at, v, r = max(read, key=lambda x: (x[1], x[0])); old = [x[1] for x in out if x[1] is not None and now - (x[0] + two) >= week]
        usual = f"our usual: {statistics.median(old):,.0f}" if len(old) >= max(1, S("BREAKOUT_MIN_HISTORY", int)) else "too few Shorts yet for a usual"
        title = " ".join(str(r.get("title") or "untitled").split()); title = title if len(title) <= 45 else title[:44].rsplit(" ", 1)[0] + "..."
        return f'Shorts this week: {n} out. Best: "{title}", {v:,.0f} views at 48 hours ({usual}). Changed because of these views: {_because(r.get("id"))}.'
    except Exception as e: log(f"the week's line of quality was not built: {scrub(e)[:120]}", "WARN"); return ""

def head(kind="daily", now=None):
    """The morning message's head: numbers and facts, at most 8 lines and 700 characters, no greeting and no filler - a line appears only when it
    has something to say. Sunday's is the weekly message, with the week's numbers. UPDATE2 G11: the weekly message carries its community
    post (community_post, two lines) before the desk's line, only in the room its lines leave inside 8 lines and 700 characters - never in the
    place of an alarm, "Needs you" or any line above it (a week without that room has no post)."""
    from whatifs import notify as NT, scoreboard as SB
    now = now or now_utc(); loc = now.astimezone(IST)
    lines = [f"{'Weekly' if kind == 'weekly' else 'Morning'} message, {loc:%a %d %b}"]
    try: sb = SB.line(now)
    except Exception as e: sb = ""; log(f"the morning head's scoreboard line was not built: {scrub(e)[:120]}", "WARN")
    if sb: lines.append(sb)
    if kind == "weekly":
        try:
            from whatifs import owner_view as OV
            wk = next((l[2:] for l in OV.render("numbers", OV.build()).splitlines() if l.startswith("- ")), "")
            if wk: lines.append("This week: " + wk)
        except Exception as e: log(f"the weekly head's numbers were not built: {scrub(e)[:120]}", "WARN")
    for r in [r for r in NT.open_rows() if NT.klass(r.get("kind")) == NT.ALARM and not NT.stale(r)]:      # DASH1 L: one past its lapse is listed nowhere
        lines.append("ALARM open: " + NT.whole(r.get("text") or "", 120))
    need = sorted(NT.needs(), key=lambda r: str(r.get("expires_at") or "9999"))
    first = next((r for r in need if r.get("expires_at") and not NT.overdue(r)), None)      # DASH1 L (4): "the first closes on" names a time still ahead
    lines.append(f"Needs you: {len(need)}" + (f" (the first closes on {NT.his_time(first['expires_at'])}: {first.get('default_action') or 'it waits'})" if first else ""))      # TOOLS PART B W7
    money = sorted([r for r in NT.open_rows() if r.get("kind") in ("topup", "expiry") and not NT.stale(r)], key=lambda r: str(r.get("created") or ""), reverse=True)      # FACE2 F2: the newest first,
    money = [r for i, r in enumerate(money) if r.get("kind") != "topup" or not any(x.get("kind") == "topup" for x in money[:i])]                   # one top-up line: the newest says today's state
    lines += [NT.whole(r.get("text") or "", 120) for r in money][:2]
    try:                                                                              # v12 V4b step 10 (memo 3.10 THE REPORT (c)): the money line, on the day the weekly line is due
        from whatifs.org import strategy as STR, finance as FIN
        ml = FIN.lapse_lines(now) if STR.weekly_day(now, IST) else []
        if ml: lines.append(NT.whole(" ".join(ml), 240))
    except Exception as e: log(f"the morning head's credit line was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # MENDS 8 (R5): the week's one line of quality - after the alarms, "Needs you" and the money, never in their place
        wl = week_line(now)
        if wl: lines.append(wl)
    if kind == "weekly":                                                              # REST W7: his 15-day yardstick - the dashboard's own line (dash._yardstick), word for word
        try:
            from whatifs import dash as DS
            y = DS._yardstick(now)
            if y: lines.append(y)
        except Exception as e: log(f"the weekly head's yardstick line was not built: {scrub(e)[:120]}", "WARN")
    if kind == "weekly":                                                              # UPDATE 1 U11: at most 3 lines of what winning channels do and we cannot yet - after the
        from whatifs import notdone as ND                                             # alarms, "Needs you" and the money lines (never in their place); a line the cut leaves out
        lines += [l for l, _g in ND.week_lines(now)]                                  # stays on the dashboard and waits for the next weekly message (stamped told only once it went)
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

def _send_new(kind="daily", now=None):
    """The morning message: ONE WhatsApp push (`wa.push("morning")`: the head and the eight groups' list, or the one template outside the window) and
    the mail of the WHOLE message. What it showed is stamped only when WhatsApp took the push or the mail went (V4's rule). The weekly message
    replaces the morning message of its day (Sunday): both clocks are stamped."""
    from whatifs import wa as WA, publish as PUB
    now = now or now_utc(); top = head(kind, now); took = ""
    try: took = WA.push("morning", now=now, text=top)
    except Exception as e: log(f"the {kind} message was not pushed: {scrub(e)[:120]}", "WARN")
    mailed = False
    try: text = top + "\n\n" + whole(now)
    except Exception as e: text = top; log(f"the {kind} message's groups were not built - the mail carries the head alone: {scrub(e)[:120]}", "WARN")      # FINISHED BY FABLE (CA2-12b, R1-101): a raise here left the day unstamped and re-sent the billed push at every tick
    try: mailed = bool(PUB.email(f"Reality Engine {kind} brief", "<pre style='font-family:inherit;white-space:pre-wrap'>" + text.replace("<", "&lt;") + "</pre>"))
    except Exception as e: log(f"{kind} message e-mail failed: {scrub(e)[:120]}", "WARN")
    if took or mailed:
        if kind == "weekly":                                                      # UPDATE 1 U11: a not-done line that WENT leaves; one the head's cut left out waits for next week
            try:
                from whatifs import notdone as ND; ND.told([(l, g) for l, g in ND.week_lines(now) if l in top], now)
            except Exception as e: log(f"the not-done lines were not stamped told: {scrub(e)[:120]}", "WARN")
        try:
            from whatifs.org import strategy as STR; STR.briefed(now)
        except Exception as e: log(f"the message's rows were not stamped: {scrub(e)[:120]}", "WARN")
        try:                                                                      # FIX-B9a (CR-B9 item 9): the time it went is kept in its own try - a failed write never skips the stamp above
            from whatifs.org import desk as DK9; DK9.went(now)
        except Exception as e: log(f"the message's time was not kept: {scrub(e)[:120]}", "WARN")
    loc = now.astimezone(IST); set_setting("DIGEST_DAILY_SENT", loc.date().isoformat())
    if kind == "weekly": set_setting("DIGEST_WEEKLY_SENT", f"{loc.isocalendar()[0]}-W{loc.isocalendar()[1]:02d}")
    sent = "whatsapp" if took else ("email" if mailed else "none")
    log(f"{kind} message sent ({sent})"); return {"kind": kind, "via": sent, "chars": len(text), "chart": False}

def needs_tick(now=None):
    """The "Needs you" list: at the first tick at or after NEEDS_HOUR_IST (India time), once a day, only when a decision is open - ONE WhatsApp push
    and its mail. No decision open = no message."""
    from whatifs import wa as WA, notify as NT, publish as PUB
    now = now or now_utc(); loc = now.astimezone(IST)
    if loc.hour < S("NEEDS_HOUR_IST", int) or str(S("NEEDS_SENT") or "")[:10] == loc.date().isoformat(): return False
    rows = NT.needs()
    if not rows: return False
    try: WA.push("needs", now=now)
    except Exception as e: log(f"the needs list was not pushed: {scrub(e)[:120]}", "WARN")
    try: PUB.email(f"Reality Engine: {len(rows)} decision{'s' if len(rows) != 1 else ''} need you", "<ul>" + "".join(f"<li>{str(r.get('text') or '')[:200].replace('<', '&lt;')}"
                   + (f" - if you do nothing: {r['default_action']}" if r.get("default_action") else "") + "</li>" for r in rows) + "</ul>")
    except Exception as e: log(f"the needs list e-mail failed: {scrub(e)[:120]}", "WARN")
    set_setting("NEEDS_SENT", loc.date().isoformat()); return True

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

