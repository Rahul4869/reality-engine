"""What goes wrong when only its owner looks for years: a restored Sheet that forgot the month's spending, a count that left the seller's own, a credit line that ends, a hit that leads nowhere. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json
from whatifs import core
from whatifs.core import S, iso, log, now_utc, parse_iso, scrub, set_setting, store

# ------------------------------------------------------------------ BOARD row 18: the month's spending outlives a Sheet that was brought back from a backup
MARK = "spend:mark"             # the key outside the Sheet (the dashboard's own store): this month's paid rows, each under its own id
OLD_H = 48                      # a job of ours ends several times a day, in a pause too: a Sheet whose own note is older than this is an old copy
SAME_INR = 1.0                  # less than a rupee apart is rounding
KEPT = ("ts", "episode_id", "item", "provider", "inr", "usd")      # Job 67 part 7 (25 Dec 2026): + usd, the row's own dollars, at the end; a copy kept without them is still read (zip stops at its inr)
LIGHT = ("setup", "demo", "rehearsal", "prready", "build_ready", "build_used", "wa_inbound", "wa_templates", "dash_action", "dash_drain", "dash_snapshot")      # they start no film: the next job looks

def _paid(mk):
    """{a cost row's own id: its KEPT values} of one month; a row without an id goes by its hour, item and seller. Its dollars are "" where the row kept none (it is counted as core.row_usd says)."""
    out = {}
    for r in store().rows("Cost_Log"):
        if not str(r.get("ts") or "").startswith(mk): continue
        inr = core.rupees(core.plain_money(r.get("inr"))) or 0.0
        raw = str(r.get("usd") if r.get("usd") is not None else "").strip()
        usd = core.rupees(core.plain_money(raw)) if raw else None
        usd = round(usd, 6) if usd is not None else ""
        key = str(r.get("cid") or "|".join(str(r.get(k) or "") for k in ("ts", "item", "provider"))); was = out.get(key)
        if was:
            prev = was[5] if len(was) > 5 else ""
            usd = round(usd + prev, 6) if usd != "" and prev != "" else (prev if usd == "" else usd)
        out[key] = [str(r.get(k) or "") for k in KEPT[:4]] + [round(inr + (was[4] if was else 0), 2), usd]
    return out

def _mark(kv):
    try: m = json.loads(kv.get(MARK) or "{}"); return m if isinstance(m, dict) and m.get("month") and isinstance(m.get("rows"), dict) else {}
    except Exception as e: log(f"the cost rows kept outside the Sheet were not read: {scrub(e)[:120]}", "WARN"); return {}

def _say_once(text, key, default):
    from whatifs import notify as NT
    if not any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions")): NT.send("advice", text, tier="now", default=default, dedupe_key=key)

def keep_spend(cmd, now=None):
    """The end of a job: this month's paid rows are kept outside the Sheet; a row that stood there stays, at the larger of its two figures. The Sheet's own note of the hour (SPEND_MARK_AT) tells an old copy
    of it later. Never raises."""
    try:
        from whatifs import dash as D
        kv = D._kv(); now = now or now_utc(); mk = now.strftime("%Y-%m")
        if kv is None or cmd in LIGHT: return False
        had = _mark(kv); was = had["rows"] if had.get("month") == mk else {}; rows = dict(was)
        for k, v in _paid(mk).items():
            cur = rows.get(k)
            if cur is None or v[4] > cur[4]: rows[k] = v
            elif v[4] == cur[4] and len(v) > 5 and (len(cur) <= 5 or (cur[5] == "" and v[5] != "")): rows[k] = v
        if (rows != was or had.get("month") != mk) and kv.put(MARK, json.dumps({"month": mk, "rows": rows})) >= 300: log("the month's cost rows were not kept outside the Sheet: a restored Sheet could not be corrected by them", "WARN")
        at = parse_iso(S("SPEND_MARK_AT"))
        if not at or now - at > dt.timedelta(hours=1): set_setting("SPEND_MARK_AT", iso(now))
        return True
    except Exception as e: log(f"the month's cost rows were not kept outside the Sheet: {scrub(e)[:120]}", "WARN"); return False

def take_settled(cid, inr, usd=""):
    """A row the pipeline itself settled (a half-price order read at its true price, below the figure it was booked at): the copy kept outside the
    Sheet takes the new figure in the same step, so check_spend never reads the pipeline's own settling as a cost a person made smaller. A cost a
    person makes smaller afterwards stands below this copy again and is still told. False = no copy stood there. Never raises."""
    try:
        from whatifs import dash as D
        kv = D._kv()
        if kv is None or not cid: return False
        m = _mark(kv); rows = m.get("rows") if m else None
        if not isinstance(rows, dict) or cid not in rows: return False
        kept = list(rows[cid])
        if len(kept) < 5: return False
        while len(kept) < 6: kept.append("")
        kept[4] = round(float(inr), 2)
        if usd != "": kept[5] = round(float(usd), 6)
        rows[cid] = kept
        return kv.put(MARK, json.dumps({"month": m["month"], "rows": rows})) < 300
    except Exception: return False

def _mend_unread(rows, now):
    """A cost cell of this month that cannot be read (26 Dec 2026): where the count kept outside the Sheet knows it, its figure is written back; else nothing is bought (governor.costs_unread) and he is told once, till it can be read."""
    from whatifs import notify as NT
    from whatifs.governor import month_key
    mk = now.strftime("%Y-%m"); bad = []
    for n, r in enumerate(store().rows("Cost_Log"), 2):      # n = its row in the Sheet (row 1 holds the names)
        if not any(str(v or "").strip() for v in r.values()): continue
        day, no_sum = month_key(r.get("ts", "")), core.rupees(core.plain_money(r.get("inr"))) is None
        if core.cost_note(r): _say_once(f"In your Sheet, tab Cost_Log, row {n} is no cost of the pipeline: it has no seller, no order number and no sum. It counts as nothing and holds nothing back. A note is safer in a tab of its own.", f"cost_note|{n}", "it counts as nothing")
        elif no_sum and (day or core.seen_month(r, mk)) == mk: bad.append(r)      # Job 125 (4): a row that cannot be dated counts in the month it was first seen alone
        elif not day and core.seen_month(r, mk) == mk: _say_once(f"In your Sheet, tab Cost_Log, row {n}, the date cannot be read. Its Rs {core.rupees(core.plain_money(r.get('inr'))):,.0f} count as spent this month until a date stands there, for example {now:%Y-%m-%d}.", f"cost_day|{n}", "it counts as spent this month")
    known = {str(r["cid"]): {"inr": rows[str(r["cid"])][4]} for r in bad if r.get("cid") and str(r["cid"]) in rows}
    if known: store().update_many("Cost_Log", "cid", known); core.refresh_spend(); log(f"{len(known)} cost cell(s) that could not be read have their figure again", "WARN")
    left = [r for r in bad if str(r.get("cid") or "") not in known]
    if not left: NT.close_key("cost_unread|", "every cost of the month can be read", prefix=True); return
    _say_once(f"In your Sheet, tab Cost_Log, {len(left)} cost(s) of this month cannot be read as a number (the first is of {str(left[0].get('ts'))[:16]}, column inr). Nothing is bought until a number stands there: type what it cost, or 0 if you do not know.",
              f"cost_unread|{mk}|{left[0].get('ts')}", "nothing is bought until it can be read")

def check_spend(cmd, now=None):
    """The start of a job, before anything is paid: a paid row of this month that is GONE (the Sheet came back from a backup) is written again under its own id, so no door counts it as unspent. A row that stands
    there with a SMALLER figure was changed by hand: it stays as it is, he is told once, and the month's stop goes by the larger one (SPEND_LOWERED, governor.remaining_inr). An old Sheet and nothing kept outside
    it: the work goes on by the Sheet's own count, said once. Never raises."""
    try:
        from whatifs import dash as D
        kv = D._kv(); now = now or now_utc(); mk = now.strftime("%Y-%m")
        if cmd in LIGHT: return
        if kv is None: _mend_unread({}, now); return
        m = _mark(kv); at = parse_iso(S("SPEND_MARK_AT"))
        if not m and at and now - at > dt.timedelta(hours=OLD_H):
            _say_once("Your Google Sheet is an older copy, and no other count of this month's spending is there to compare it with. The pipeline goes on by the Sheet's own count: a cost paid after that copy was made is not in it.",
                      f"spend_unknown|{mk}", "the work goes on")
        rows = m["rows"] if m.get("month") == mk else {}; _mend_unread(rows, now); have = _paid(mk) if rows else {}
        gone = {k: v for k, v in rows.items() if k not in have and v[4] > 0}
        if gone:
            store().append("Cost_Log", [dict(zip(KEPT, v), units=0, basis="restored", cid=k) for k, v in gone.items()]); core.refresh_spend()
            log(f"the Sheet had lost {len(gone)} cost row(s) of this month (a restored backup): Rs {sum(v[4] for v in gone.values()):,.0f} is counted again", "WARN", public="the Sheet had lost cost rows of this month: they are counted again")
        less = sum(v[4] - have[k][4] for k, v in rows.items() if k in have and v[4] - have[k][4] > SAME_INR); cell = f"{mk}|{less:.2f}" if less else ""
        if str(S("SPEND_LOWERED") or "") != cell: set_setting("SPEND_LOWERED", cell)
        if less: _say_once(f"In your Google Sheet (Cost_Log), readable costs for this month were made smaller by Rs {less:,.0f}. Any deleted or unreadable rows are restored automatically; lowered readable numbers are left as you typed them, and the monthly limit still uses the larger amount that was actually paid.",
                           f"spend_lowered|{now:%G-W%V}", "the monthly limit uses the larger amount")
    except Exception as e: log(f"the month's cost rows were not compared with the ones kept outside the Sheet: {scrub(e)[:160]}", "WARN")


# ------------------------------------------------------------------ BOARD row 17b: what we count beside what the seller says
GAP, GAP_USD = 0.10, 1.0        # told from more than a tenth apart, and never for less than a dollar

def balances(now=None):
    """Once a day: the counted balance is SET to the seller's own, where the seller tells it to a program: fal (scout.fal_balance), a recharge of his included - he types nothing. Claude and Google tell it on their pages alone
    (their own papers, read 25 Dec 2026: no address gives the prepaid sum): there one tap on the card takes the number (dash.funded). Money that went and stands in no book, more than GAP of it, is told once a month at most."""
    from whatifs import dash as D, governor as G, notify as NT, scout as SC
    now = now or now_utc(); day = now.strftime("%Y-%m-%d")
    ours = G._balance("fal")
    if not core.env("FAL_KEY") or S("BALANCE_READ_AT").split("|")[0] == day and G._left_ok("fal") and not G.purse_holds(now): return ""      # an empty balance, or one that holds films back, is asked again at every tick: one old or wrong 0 never shuts the door for a day (a recharge he records empties the cell: dash.funded)
    set_setting("BALANCE_READ_AT", day); theirs = SC.fal_balance()
    if theirs is None: return ""
    set_setting("FAL_FUNDED_USD", f"{max(0.01, core.lifetime_spend_usd('fal') + max(0.0, theirs)):.2f}")      # as dash.funded writes it: what was spent so far and what is left
    set_setting("FAL_SEEN_AT", iso(now))
    if theirs > (ours or 0.0) + GAP_USD: D._close_topups("fal", alone=True)                                    # he recharged there: the reminder leaves without a tap
    set_setting("BALANCE_READ_AT", f"{day}|fal"); key = f"balance_gap|fal|{day[:7]}"
    if ours is None or ours - theirs <= max(GAP_USD, GAP * abs(theirs)): NT.close_key("balance_gap|fal|", "the count and the seller's own balance agree again", prefix=True); return ""
    log(f"fal says USD {theirs:.2f} is left, the count says USD {ours:.2f}", "WARN", public="a counted balance is more than a tenth away from the seller's own")
    if any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions")): return ""
    return NT.send("advice", f"fal's own account says USD {theirs:,.2f} is left; the pipeline had counted USD {max(0.0, ours):,.2f}: something cost more than it wrote down. It goes on with fal's figure from now. Nothing for you to do.",
                   tier="week", default="the pipeline goes on with fal's own figure", expires_h=NT.INFORM_KEEP_H, dedupe_key=key)


# ------------------------------------------------------------------ GAP_C C11: the end of a free Claude credit, by its own date
LAST_DAYS = 2                   # the end's day and the two before it: the shelf takes its higher number then
CARD_DAYS = 10                  # so long before the end he is asked for what the next month needs
CLAUDE_KEY = "claude_end"       # its own key: the seller still answers while the credit lasts, and that would close "recharge|anthropic"
BOUGHT_USD = 5.0                # from here on he has bought: the card leaves, the balance's own rows say when it runs low
EMPTY_USD = 0.4                 # governor._left_ok's line

def _end(l): return dt.date.fromisoformat(l["until"])

def bought_usd():
    """What is left of the Claude credit HE bought: the count without the free line; 0 where no recharge is told."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    lane = FIN.lane(); b = G._balance("anthropic") if G.fund_told("ANTHROPIC_FUNDED_USD") else None
    return 0.0 if b is None else b - (lane["left_inr"] / (S("USD_INR", float) or 117.0) if lane else 0.0)

def shelf_rises(now=None):
    """In a free line's last days the shelf of long papers written ahead (COMIC_STOCK_CREDIT) takes COMIC_STOCK_LAST by itself, so what would lapse is written; after the end it gets its own number back. 0 = he wants none: it stays."""
    from whatifs.org import finance as FIN
    today = (now or now_utc()).date(); last = any(0 <= (_end(l) - today).days <= LAST_DAYS and l["open"] for l in FIN.line_state(now)); n, most, was = S("COMIC_STOCK_CREDIT", int), S("COMIC_STOCK_LAST", int), str(S("COMIC_STOCK_WAS") or "")
    if last and not was and 0 < n < most: set_setting("COMIC_STOCK_WAS", str(n)); set_setting("COMIC_STOCK_CREDIT", str(most)); log(f"the free Claude credit ends in days: {most} long papers may be written ahead, not {n}")
    elif was and not last:
        if n == most: set_setting("COMIC_STOCK_CREDIT", was)
        set_setting("COMIC_STOCK_WAS", "")

def month_films():
    """How many films a whole month's money pays, one a day at most and never above the month's top (governor.shorts_plan): what the month has for production, less its reserve and the long films of sets, by the price of one story. (25 Dec 2026: the cell SHORTS_PER_MONTH said 12 where the money carried
    18, and the card asked for too little.) On the old road the cell counts."""
    from whatifs import costguard as CG, governor as G, storyrun as STR, storyshort as STY
    if not STY.on(): return max(1, S("SHORTS_PER_MONTH", int))
    long = G.max_long_videos() * G.long_price() if G.long_first() else min(S("SET_FILMS_MONTH", int), G.max_long_videos()) * S("SET_COST_MAX_INR", float) if S("SET_ON", bool) else 0.0
    one = G.redrawn_inr() if G.short_redrawn() else CG.total(CG.paid_steps("short"))
    return max(1, min(31, G.shorts_plan(), int((G.month_room_inr() - S("MONTH_RESERVE_INR", float) - long) / max(1.0, one))))

def long_planned():
    """The long films the card reckons: the month's top, less where its money pays fewer; 0 while the long films are not made."""
    from whatifs import governor as G
    if not G.long_first(): return 0
    return max(0, min(G.max_long_videos(), int((G.month_room_inr() - S("MONTH_RESERVE_INR", float)) // max(1.0, G.long_price()))))

def paper_claude_inr():
    """What Claude writes of one long film, in rupees: the writer's usual rupees of the steps Claude answers (comicwrite.STEP_INR), at the full price: more than enough once half price holds.
    0 where this version has no film road."""
    from whatifs import governor as G
    CW = G.road("comicwrite")
    if CW is None: return 0.0
    try:                                            # the one list (costguard.paid_steps): its writing lines that Claude answers, at the full price
        from whatifs import costguard as CG
        return float(sum(x["usual_inr"] for x in CG.paid_steps("long") if x["key"].startswith("writing_") and x.get("claude")))
    except Exception:
        return float(sum(CW.inr(CW.usual(k)) for k in CW.STEP_INR if CW.answers(CW.ROLE[k][0])[0] == "c"))

def month_need_usd():
    """What a month asks of Claude: the long films planned times their writing, each planned Short's own Claude lines of the one cost model (a redrawn scene has none), and one repair. In whole five dollars."""
    from whatifs import costguard as CG, models as MDL, storyrun as STR
    mine = lambda l: any(MDL.CHAINS.get(MDL.route(k[5:])[0], [("",)])[0][0] == "c" for k in l["calls"] if k.startswith("text:"))
    from whatifs import governor as G
    one = 0.0 if G.short_redrawn() else sum(l["inr"] for l in CG.lines("short", fmt=STR.FORM) if mine(l))
    n = long_planned(); inr = (n * paper_claude_inr() if n else 0.0) + month_films() * one + CG.total(CG.lines("build"))
    return int(5 * -(-inr / (S("USD_INR", float) or 117.0) // 5))

def _claude_due(now=None):
    """Is the money for Claude to be asked for now: {end, left (days), later}, else the reason why not."""
    from whatifs.org import finance as FIN
    now = now or now_utc(); L = FIN.lines(now)
    if not L: return ""
    end = dt.date.fromisoformat(FIN.free_until(now)); left = (end - now.date()).days
    if left > CARD_DAYS: return "free Claude credit runs again"
    if S("AUTO_RELOAD_ON", bool) or bought_usd() >= BOUGHT_USD: return "Claude credit is bought"
    return {"end": end, "left": left, "later": min((dt.date.fromisoformat(l["from"]) for l in L if l["from"] > end.isoformat()), default=None)}

PURSE_KEY = "recharge|purse|"      # then the month | the sellers it names, "+" between them

def purse_names(rows):
    """The sellers these rows ask for on the one card of a short month."""
    return {s for r in rows if str(r.get("dedupe_key") or "").startswith(PURSE_KEY) for s in str(r["dedupe_key"]).rsplit("|", 1)[-1].split("+")}

def purse_asks(now=None):
    """The sellers the one card of a short month asks for: open, or put away by him within the last week."""
    from whatifs import notify as NT
    now = now or now_utc(); late = lambda r: not (at := parse_iso(r.get("created"))) or now - at >= dt.timedelta(days=NT.REMIND_DAYS)
    return purse_names(r for r in store().rows("Owner_Actions") if not str(r.get("answer") or "").startswith("done:") and (r.get("status") in ("OPEN", "QUEUED") or not late(r)))

def purse_card(now=None):
    """ONE card for all sellers with ONE sum for the month, while fal's purse holds long films back (governor.films_now): what the month's plan still needs at fal, and Claude's part where that is due too. It leaves by itself once the whole plan is back."""
    from whatifs import dash as D, governor as G, notify as NT
    from whatifs.manage import paused
    now = now or now_utc(); left = G.purse_left(now)
    if left is None and not S("AUTO_RELOAD_ON", bool): return ""      # nobody could read it: nothing is asked, nothing is closed
    if not G.purse_holds(now): NT.close_key(PURSE_KEY, "the money carries the whole plan again", prefix=True); return ""
    if paused(): return ""
    due = _claude_due(now); sellers = ["fal"] + (["claude"] if isinstance(due, dict) else [])
    if set(sellers) <= purse_asks(now): return ""
    fx = S("USD_INR", float) or 117.0; most, n = G.long_kept(now), G.films_now(now); one, over = G.fal_film_usd(); need = most * one + over - G._begun_fal(most) - left
    fal = int(5 * -(-need // 5)); fal = fal if fal * fx <= G.remaining_inr() else int(-(-need // 1)); claude = month_need_usd() if len(sellers) > 1 else 0; url = D.recharge_urls()
    NT.close_key(PURSE_KEY, "a newer card asks for all of it", prefix=True); NT.close_key(f"recharge|{CLAUDE_KEY}|", "one card asks for all of it", prefix=True)
    parts = f"fal USD {fal} ({url['fal']})" + (f" and Claude USD {claude} ({url['claude']})" if claude else "")
    return NT.send("recharge", f"Recharge USD {fal + claude} (about Rs {(fal + claude) * fx:,.0f}) for this month: {parts}. It is a part of the month's money and not on top. What is left at fal, USD {max(0.0, left):.2f}, carries {n} of the {most} long films still planned; a film already begun is finished first. "
                   "fal's balance is read by itself, there is nothing to type." + (" For Claude, type the paid balance its page shows on your dashboard, tab Money, after you recharged." if claude else ""),
                   [("Seen", "SEEN")], tier="now", default="fewer long films are made; all of them come back by themselves after a recharge", expires_h=24 * 7, dedupe_key=f"{PURSE_KEY}{now:%Y-%m}|{'+'.join(sellers)}")

def claude_card(now=None):
    """ONE card from CARD_DAYS days before the free credit ends or has a gap (finance.free_until), until he bought credit or a line runs again: how much a month needs, and why. It asks for no more money: it is a part of the month's own."""
    from whatifs import dash as D, notify as NT
    now = now or now_utc(); due = _claude_due(now)
    if not isinstance(due, dict):
        if due: NT.close_key(f"recharge|{CLAUDE_KEY}|", due, prefix=True)
        return ""
    if "claude" in purse_asks(now): return ""      # the one card of a short month asks for it already
    end, left, later = due["end"], due["left"], due["later"]; need = month_need_usd(); day = f"{end.day} {end:%B}"; n = long_planned(); s = lambda k: "" if k == 1 else "s"; parts = (f"the writing of {n} long film{s(n)}, {month_films()} Short{s(month_films())}" if n else f"{month_films()} film{s(month_films())}")
    return NT.send("recharge", f"Recharge Claude: USD {need} (about Rs {need * (S('USD_INR', float) or 117.0):,.0f}) for a month. The free credit {'ends on' if left >= 0 else 'ended on'} {day}; then Claude, who writes your stories and repairs the pipeline, works only on "
                   f"credit you bought, and of that USD {max(0.0, bought_usd()):.0f} is left. {f'The next free credit starts on {later.day} {later:%B}. ' if later else ''}The sum is {parts} and one repair, a part of the month's money and not on top. Page: {D.recharge_urls()['claude']} . Then on your dashboard, tab Money, tap I have recharged and "
                   "type the paid balance the page shows, without the free credit.", [("Seen", "SEEN")], tier="now", default="Google's model writes the stories until Claude can; nothing is repaired by itself" if S("STORY_STANDIN") else "the films whose story is written go on; then no film is started until Claude can write", expires_h=24 * 30, dedupe_key=f"recharge|{CLAUDE_KEY}|{end}")

def claude_empty(now=None):
    """Claude's free line is over and no credit is bought: nothing that asks Claude can start."""
    from whatifs.org import finance as FIN
    return not (S("AUTO_RELOAD_ON", bool) or FIN.lane(now) or not FIN.lines(now) or bought_usd() > EMPTY_USD)

def standin(now=None, begun=False):
    """The models that write a story in Claude's place (cell STORY_STANDIN), [] = nobody: Claude has no money, by our count or by its own word in this job, and fewer than storyshort.STOCK_LEAST stories lie ready. begun = the story is this writer's already: it is written to its end by the same one."""
    from whatifs import governor as G, models as MDL, storyshort as STY
    m = str(S("STORY_STANDIN") or "").strip()
    if m not in ("gem_pro", "gem_flash") or not STY.on() or G.production_room_inr() <= 150: return []
    return [("g", m)] if begun or ((claude_empty(now) or MDL._held("c")) and STY.ready_n(now) < STY.STOCK_LEAST) else []

STOOD = {}      # film id (or the idea round's) -> the steps Google answered in Claude's place, in this job

def stood(episode, step):
    """31 Dec 2026 (F2): models.ask says that a step meant for Claude was answered by Google. Noted while Claude has no money."""
    from whatifs import models as MDL
    if not episode or not (claude_empty() or MDL._held("c")): return
    if step not in STOOD.setdefault(str(episode), []): STOOD[str(episode)].append(step); log(f"the stand-in did the step {step}: Claude has no money", "INFO", str(episode))

def name_steps(p):
    """The film's record p names every step the stand-in did, the steps of earlier jobs kept."""
    if got := [s for s in STOOD.get(str(p.get("id")), []) if s not in (p.get("standin") or [])]: p["standin"] = list(p.get("standin") or []) + got
    return p

def claude_waits(now=None):
    """The reason why no Short may start, or "": the free line is over, no credit is bought and no written story lies ready, so the film would stop at its writer. A story that lies ready is filmed: the others' work has a stand-in."""
    from whatifs import storyshort as STY
    from whatifs.org import finance as FIN
    if not STY.on() or not claude_empty(now) or STY.ready_n(now) > 0 or standin(now): return ""
    claude_card(now); return "Claude's credit is used up and no written story lies ready"

def _paused_balances(now=None):
    """In a pause the tick stops before its own look at fal's balance: it is read here, it only reads."""
    from whatifs.manage import paused
    if paused(): balances(now)

def credit_end(now=None):
    """The tick, in a pause too (JOB 65 part 6: studio_week sends nothing in a pause)."""
    for f in (shelf_rises, _paused_balances, purse_card, claude_card, studio_week):
        try: f(now)
        except Exception as e: log(f"the end of the free Claude credit: {f.__name__} did not run: {scrub(e)[:160]}", "WARN")


# ------------------------------------------------------------------ GAP_B 15: a hit leads its viewers to a second film
HIT_KEY = "linkpack|hit|"

def _second_film(key, yt):
    """(name, address) of the film a hit's viewers are sent to: its own follow-up, else the best long film, else our Short with the most views - public ones of this channel's time only; None while there is none."""
    from whatifs import growth as GR, lifetime as LIFE, shortslab as SLAB
    st = store(); names = SLAB._names(); ours = [r for r in st.rows(LIFE.TAB) if r.get("kind") == "short" and r.get("yt_id") and str(r["yt_id"]) != yt and LIFE.judged(0, r.get("published")) != "old"]
    after = {str(r.get("yt_id")) for r in st.rows("Specials") if key and str(r.get("follow_of") or "") == key and r.get("yt_id")}
    pick = next((r for r in ours if str(r["yt_id"]) in after), None)
    long = None if pick else GR.related_episode([e for e in st.rows("Episodes") if LIFE.judged(0, e.get("slot_et"), "long") != "old"], st.rows("Analytics"))
    if long: return long["title"], long["url"]
    pick = pick or max(ours, key=LIFE.counted, default=None)
    return (names.get(str(pick["yt_id"])) or names.get(str(pick.get("video_key"))) or "our other Short", f"https://youtu.be/{pick['yt_id']}") if pick else None

def hit_cards(live=()):
    """One card a hit, once for ever: a Short at HIT_VIEWS public views (tab Lifetime's counts, and `live` = [(video_key, yt_id)] of this tick's), with its own page in Studio and the film to set as its Related video - no
    program can set it. While no other film is public there is nothing to link: it is asked again at the next tick."""
    from whatifs import lifetime as LIFE, notify as NT, shortslab as SLAB
    line = S("HIT_VIEWS", float); had = {str(r.get("dedupe_key") or "") for r in store().rows("Owner_Actions")}; out = []
    for key, yt in dict.fromkeys([*live, *(LIFE.shorts_at(line) if line > 0 else [])]):
        if not yt or HIT_KEY + yt in had: continue
        two = _second_film(key, yt); had.add(HIT_KEY + yt)
        if not two: continue
        name = SLAB._names().get(yt) or SLAB._names().get(key) or "your Short"
        NT.send(HIT_KIND, f"'{name}' is a hit. One minute sends its viewers on to a second film. 1. Open https://studio.youtube.com/video/{yt}/edit . 2. Tap Related video and choose '{two[0]}' ({two[1]}). 3. Tap Save, then tap Done here.",
                [("Done", "LINKED")], tier="now", default="the hit goes on without a second film under it", expires_h=24 * 7, dedupe_key=HIT_KEY + yt); out.append(yt)
    return out

HIT_KIND = "hit_lead"           # JOB 65 part 5: the hit's own card (it was a "linkpack" row beside the weekly list); its key stays HIT_KEY, so a film that had one never gets another


# ------------------------------------------------------------------ JOB 65 part 6: once a week, a look into Studio
STUDIO_KIND = "studio_week"
STUDIO_TEXT = "Open https://studio.youtube.com and look at the bell and at Content, Restrictions: any warning, claim or message? Nothing there? Tap All clear. Something there? Tap it below. A claim is disputed within 5 days."
STUDIO_MONTH = ("Two minutes, once a month, on your phone. Open the YouTube Studio app.\n1. Tap your picture at the top right, then Account status: is everything green? Yellow or red is a strike, a warning or a stop of your earnings.\n"
                "2. Go back, tap Content and look down the list: does a film say Restrictions or Claims? That is a copyright claim; it can take the film's money.\n"
                "3. In your mail look for a letter from YouTube you have not read.\nNothing there? Tap All clear. Something there? Tap it below. A claim is disputed within 5 days.")      # 1 Jan 2027: the month's first look, with every tap named (YouTube Help 17014654 and 6013276, read that day)
STUDIO_BUTTONS = (("All clear", "DONE"), ("A claim on a film", "STUDIO CLAIM"), ("The programme said no", "STUDIO REFUSED"),
                  ("A warning about earnings", "STUDIO INCOME"), ("A strike", "STUDIO STRIKE"))      # 27 Dec 2026: All clear keeps the old Done verb, so a card sent before still answers the same way
STUDIO_DAYS = 9             # the day question offers today and the eight days before it: a message seen at this week's look is no older
STUDIO_ASK_H = 24           # hours a follow-up question stays open, and the day within which All clear takes a tap back

def studio_buttons():
    """The weekly card's taps: All clear, and one tap for each thing only he can see in Studio (27 Dec 2026). Cell LASTDAY_ON FALSE: the dated cards
    those taps start are off, so the card keeps its one Done tap as before."""
    return list(STUDIO_BUTTONS) if S("LASTDAY_ON", bool) else [("Done", "DONE")]

def _last_films(now=None, n=10):
    """(vid, title) of our last n public films, newest first: the channel's own films since JUDGE_FROM (shown.films), each title from our rows."""
    from whatifs import shown as SHOWN
    now = now or now_utc(); st = store()
    titles = {str(r.get("id")): str(r.get("title") or "") for r in st.rows("Specials")} | {str(r.get("episode_id")): str(r.get("title") or "") for r in st.rows("Episodes")}
    out, seen, films = [(y, titles.get(k) or k) for k, y, _t, _kind in SHOWN.films(now)], set(), []
    for vid, title in reversed(out):
        if vid not in seen: seen.add(vid); films.append((vid, title))
    return films[:n]

def _today(now):
    """His today (India): the day a message in Studio is dated by, and the default day of the day question."""
    from whatifs import notify as NT
    return (now or now_utc()).astimezone(NT.IST).date()

def _cut_words(text, n):
    """text in whole words only, at most n characters: never half a word."""
    out = ""
    for w in str(text or "").split():
        if out and len(out) + 1 + len(w) > n: break
        out = f"{out} {w}".strip()
    return out

def _ask(parent, slug, text, buttons, now):
    """The one follow-up question of a weekly tap (27 Dec 2026): its own card, answered on every road, open a day. No answer: it leaves by itself
    and nothing is recorded, exactly as the weekly card lapses."""
    from whatifs import notify as NT
    return NT.send(STUDIO_KIND, text, buttons, tier="now", default="nothing is recorded", expires_h=STUDIO_ASK_H,
                   dedupe_key=f"studio_look|{parent}|{slug}")

def _film_question(parent, now):
    films = _last_films(now)
    if not films: return "No public film is on record, so nothing was recorded."
    lines = "".join(f"\n{i}. Film {i}: {_cut_words(t, 40)}" for i, (_v, t) in enumerate(films, 1))
    _ask(parent, "film", "Which film has the claim? Tap the film." + lines + " Leave this card and nothing is recorded; it leaves by itself in a day.",
         [(f"Film {i}", f"STUDIO FILM {vid}") for i, (vid, _t) in enumerate(films, 1)], now)
    return "One short question: which film has the claim?"

def _day_question(parent, word, now):
    """word = REFUSED, INCOME or STRIKE: the day the message arrived, today first (the default day), then the eight days before it."""
    from whatifs import lastday as LD
    today = _today(now)
    buttons = [((f"Today {today - dt.timedelta(days=k):%d %b}" if k == 0 else f"{today - dt.timedelta(days=k):%d %b}"),
                f"STUDIO DAY {word} {(today - dt.timedelta(days=k)).isoformat()}") for k in range(STUDIO_DAYS)] + [("All clear", "DONE")]
    _ask(parent, word.lower(), f"Which day did the message arrive? Today is {LD.day_words(today)}. Tap the day. "
         "Leave this card and nothing is recorded; it leaves by itself in a day.", buttons, now)
    return "One short question: which day did the message arrive?"

def _recorded(parent, result, what):
    """The taking-back card after a function has sent its dated card: All clear within a day takes that card back (see _undo)."""
    from whatifs import notify as NT
    if not result: return "Nothing was recorded."
    NT.send(STUDIO_KIND, f"Recorded: {what}. If that tap was wrong, tap All clear within a day and it is taken back.",
            [("All clear", f"STUDIO UNDO {result}")], tier="now", default="it stays recorded", expires_h=STUDIO_ASK_H,
            dedupe_key=f"studio_look|{parent}|undo|{result}")
    return f"Recorded: {what}."

def _undo(result, now):
    """All clear within a day of the tap: the dated card the function sent is closed and its one repeat (lastday's record) is removed, so nothing of
    it stands. What no tap of ours can take back: the appeal film a refusal or an earnings warning already started making, and YouTube's own week
    without uploads after a strike - neither is stopped here; the card and its repeat are."""
    from whatifs import lastday as LD, notify as NT
    row = next((r for r in store().rows("Owner_Actions") if r.get("id") == result), None)
    if not row: return "That card is gone: nothing stood recorded for it."
    born = parse_iso(row.get("created"))
    if born and now - born > dt.timedelta(hours=STUDIO_ASK_H): return "A day has passed: it stays recorded."
    key = str(row.get("dedupe_key") or ""); NT.close_key(key, "taken back: you tapped All clear"); NT.close_key(key + "|again", "taken back: you tapped All clear")
    m = LD._matters(); gone = [k for k, x in m.items() if x.get("dedupe") == key]
    for k in gone: m.pop(k)
    if gone: LD._save(m)
    return "Taken back: it is no longer recorded."

def _studio_answer(row, choice, now=None):
    """His tap on the weekly card (studio_week, or the duties' older look with the same taps) or on its one follow-up question: All clear records
    nothing; a claim asks which film, the other three ask which day, and the answer calls the function that sends the dated card, once (a second tap
    on an answered card is settled by notify.answer and never reaches here)."""
    words = str(choice or "").strip().split(); words = [w.upper() for w in words[:2]] + words[2:]      # a film's id and a card's id keep their letters: only the verbs are compared in capitals
    if words == ["DONE"]: return "All clear: nothing is recorded."
    if len(words) < 2 or words[0] != "STUDIO": return "recorded"
    now = now or now_utc(); parent = str(row.get("id") or "")
    if words[1] == "CLAIM": return _film_question(parent, now)
    if words[1] in ("REFUSED", "INCOME", "STRIKE"): return _day_question(parent, words[1], now)
    if words[1] == "FILM" and len(words) == 3:
        from whatifs import shown as SHOWN
        vid = words[2]; st = store()
        title = next((str(r.get("title") or "") for tab in ("Specials", "Episodes") for r in st.rows(tab) if str(r.get("yt_id") or "") == vid), "") or vid
        return _recorded(parent, SHOWN.claim(vid, _today(now), title, now=now), f'a claim on "{_cut_words(title, 60)}"')
    if words[1] == "DAY" and len(words) == 4 and words[2].upper() in ("REFUSED", "INCOME", "STRIKE"):
        words[2] = words[2].upper()
        from whatifs import lastday as LD, ypp as YPP
        from whatifs.org import risk as RISK
        try: when = dt.date.fromisoformat(words[3])
        except ValueError: return "recorded"
        day = LD.day_words(when)
        if words[2] == "REFUSED": return _recorded(parent, YPP.refused(when, now=now), f"the programme said no on {day}")
        if words[2] == "INCOME": return _recorded(parent, YPP.income_stop(when, now=now), f"a warning about earnings on {day}")
        return _recorded(parent, RISK.strike(when, now=now), f"a strike on {day}")
    if words[1] == "UNDO" and len(words) == 3: return _undo(words[2], now)
    return "recorded"

def register():
    from whatifs import notify as NT
    NT.register(STUDIO_KIND, on_answer=_studio_answer)

def studio_week(now=None):
    """ONE card a week, on the weekday of the first one: open Studio and look for a warning, a claim or a message (no program can read them). All clear closes it; one
    not answered closes itself when the next one comes - never two at once; none while the pipeline is paused, none before a film is public, and a missed weekday is
    not made up. The month's first look names every tap in the phone app (STUDIO_MONTH, cell STUDIO_LOOK_MONTH): it IS that week's card, never a second one. Its key is duties' own (STUDIO_KEY): the older weekly card of the duties sees this one and stays silent. Returns 1 when one was sent."""
    from whatifs import manage as MG, notify as NT, silence as SIL
    from whatifs.org import duties as DUT
    now = now or now_utc()
    if MG.paused() or SIL.last_public(now) is None: return 0
    mine = [r for r in store().rows("Owner_Actions") if r.get("dedupe_key") == DUT.STUDIO_KEY]
    first = next((parse_iso(r.get("created")) for r in mine if r.get("kind") == STUDIO_KIND and parse_iso(r.get("created"))), None)
    last = max((parse_iso(r.get("created")) for r in mine if parse_iso(r.get("created"))), default=None)
    if last and (last.date() == now.date() or now - last < dt.timedelta(days=6)): return 0
    if first and now.weekday() != first.weekday(): return 0
    NT.close_key(DUT.STUDIO_KEY, "the next week's look took its place")
    month = f"{_today(now):%Y-%m}"; first_of = S("STUDIO_LOOK_MONTH") != month
    NT.send(STUDIO_KIND, STUDIO_MONTH if first_of else STUDIO_TEXT, studio_buttons(), tier="week", default="it closes itself when next week's look comes", expires_h=7 * 24, dedupe_key=DUT.STUDIO_KEY)
    if first_of: set_setting("STUDIO_LOOK_MONTH", month)
    return 1


# ------------------------------------------------------------------ A16: Google's monthly credit, used in full (it was Google AI Ultra's USD 40; that plan was dropped, item 1414)
ULTRA_LAST_D = 4                # the days of a month in which what is left of the credit is known well enough

def _ultra_left(now):
    """Rupees of this month's Google credit that none of its films still needs. A film's part is the plan's, or the larger one that this month's films really took."""
    from whatifs import governor as G, shorts2 as SH
    from whatifs.org import finance as FIN
    have = FIN.google_credit_inr(now); used = FIN.google_cover(now)
    if have <= used: return 0.0
    short, long_ = G.google_parts(); made = SH.made_this_month(now); kept = G.long_kept(now)
    from whatifs import paintalive as PA      # the scenes the machine's month does not carry are bought from Google
    bought = PA.bought_inr(kept * (PA.FILM_USD + PA.SHORT_USD) - PA.month_usd_left()[1]) if G.long_first() and PA.by_machine() else 0.0
    return have - used - G._shorts_owed(now, made) * max(short, used / made if made else 0.0) - kept * long_ - bought

def _to_draw(now):
    """The first story that lies ready, was never begun and has no paid pictures - not the very next one: its own film may be in the making this hour."""
    from whatifs import storyshort as ST
    nxt = ST.first(now); had_ = {str(r.get("id")) for r in ST.rows("paid")}; laid = {x["id"] for x in ST.shelf(now)}; told = ST.past()
    return next((st for st, had in ST._films(now) if nxt and st["id"] != nxt["id"] and not had and f"{st['id']}|paid" not in had_ and not (st["id"] in laid and ST._late(st, told))), None)

def pictures_due(now=None):
    """Has the month's Google credit room for the pictures of one more story? Only in its last ULTRA_LAST_D days, only while the credit counts (finance.google_credit_inr: his claim, his Yes of this month, no pause) and the month's
    door is open, only for a story that lies ready: nothing is made to use it up. A try that brought nothing shuts it until tomorrow. Pays nothing."""
    import calendar
    from whatifs import sellers as SL, storypics as PICS, storyshort as ST
    now = now or now_utc()
    if not S("ULTRA_AHEAD_ON", bool) or calendar.monthrange(now.year, now.month)[1] - now.day >= ULTRA_LAST_D or str(S("ULTRA_AHEAD_SHUT") or "") == f"{now:%Y-%m-%d}" or not ST.on() or not S("STORY_3D_ON", bool): return False      # pictures for a 3D story only while that road is on
    room = _ultra_left(now)
    if room <= 0 or not SL.door("pic_google")[0]: return False
    st = _to_draw(now); return st is not None and room >= PICS.ahead_inr(st)

def pictures_ahead(now=None):
    """One story's pictures out of that room (storypics.ahead); the next look, an hour later, asks again with what they really cost. Never raises."""
    import os
    from whatifs import storypics as PICS
    now = now or now_utc()
    if not pictures_due(now): return 0
    st = _to_draw(now); ep = f"AHEAD{now:%Y%m%d%H%M}"; n = 0
    try: n = PICS.ahead(st, ep, os.path.join(core.WORK, ep))
    except Exception as e: log(f"the pictures of a story ahead were not all made ({scrub(e)[:160]}): its film makes them", "WARN")
    if not n: set_setting("ULTRA_AHEAD_SHUT", f"{now:%Y-%m-%d}")
    log(f"{n} pictures of a story that waits were made from what was left of the month's Google credit"); return n
