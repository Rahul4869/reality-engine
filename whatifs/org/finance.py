"""Finance (D11): the money is his own - the Claude credit's lane and meter, one boost that ends by itself, the daily watch. See docs/CURRENT/SYSTEM.md."""
# v12 V4: the credit is a dated relief with a meter of our own (credit, cover, lane), one boost that ends by itself (boost), and D11's daily run (watch):
# the month's fit, the month's cover kept, an overrun as a memo to Operations. The cap stays a breaker: the lane covers at most CREDIT_COVER_MONTH_MAX_INR a month.
from __future__ import annotations
import calendar, hashlib, json, math, re, time
import datetime as dt
from whatifs.core import S, log, store, iso, now_utc, set_setting, scrub, parse_iso, booked_rate, row_usd, cost_rows

COVER_TTL_S = 600                     # tab Cost_Log is read at most once in this many seconds a process (forget() for tests; the family of open issue 214)
SUMMARY_ITEM = "cost_lines_summary"      # costguard.reconcile's row; models.py writes another summary row (ai_per_video_summary) that holds no cost lines (V4's repair C23)
_cache = {}

def on():
    """Finance is part of the CEO (STRATEGY_ON); FALSE = exactly the code V4 is built on (the credit a view, month_spend in every reader)."""
    return S("STRATEGY_ON", bool)

def forget(): _cache.clear()

def _cost_rows():
    t = time.time(); c = _cache.get("rows")
    if c and t - c[0] < COVER_TTL_S: return c[1]
    rows = cost_rows(store().rows("Cost_Log")); _cache["rows"] = (t, rows); return rows      # READ3 11: a row written twice under one cid is counted once, by core's own rule

def _f(v):
    try: return float(v or 0)
    except (TypeError, ValueError): return 0.0

def _held():
    try: d = json.loads(S("CLAUDE_CREDIT_COVERED") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

# ---------------------------------------------------------------- v12 V4c step 18 (miss B 209): THE CREDIT'S DAYS ARE DAYS
_DAY_RE = re.compile(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})")

def _day(v):
    """A `datetime.date` or None: the start of the text is year-month-day (the month and the day may lack their zero); text that is no day is None, never a guess."""
    m = _DAY_RE.match(str(v if v is not None else ""))
    if not m: return None
    try: return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError: return None

def _rday(r):
    """The ISO day of a cost row's `ts` ('' when it is no day: the row is left out of every window)."""
    d = _day(r.get("ts")); return d.isoformat() if d else ""

def _cells(d, i=None):
    a, b = ("CLAUDE_CREDIT_FROM", "CLAUDE_CREDIT_UNTIL") if i is None else (f"CLAUDE_CREDIT_LINES line {i + 1} from", f"CLAUDE_CREDIT_LINES line {i + 1} until")
    return [(a, d.get("from")), (b, d.get("until"))]

def _data():
    """(raw CLAUDE_CREDIT_LINES text, the list of window dicts it holds or the three V4 cells as one)."""
    raw = str(S("CLAUDE_CREDIT_LINES") or "").strip()
    try: data = json.loads(raw) if raw else [{"usd": S("CLAUDE_CREDIT_USD_MONTH", float), "from": S("CLAUDE_CREDIT_FROM"), "until": S("CLAUDE_CREDIT_UNTIL")}]
    except (TypeError, ValueError): data = []
    return raw, (data if isinstance(data, list) else [])

def _issues_of(cells):
    """The words for ONE window (cells = [(name, value) of its first and last day]): K2 a cell that is no day, its first day after its last, K3 longer than a cycle."""
    out = []
    bad = [k for k, v in cells if str(v or "").strip() and _day(v) is None]
    out += [f"{k} holds '{str(v).strip()[:40]}', which is not a day (YYYY-MM-DD)" for k, v in cells if k in bad]
    frm, until = _day(cells[0][1]), _day(cells[1][1])
    if frm and until:
        if until < frm: out.append(f"the credit's window {frm} to {until} ends before it starts")
        if (until - frm).days > S("CREDIT_WINDOW_MAX_D", int): out.append(f"the credit's window {frm} to {until} is longer than a billing cycle")
    return out

def window_issues(now=None):
    """Words, one for each fault of each window (V4's three cells, or each line of CLAUDE_CREDIT_LINES): a cell that is no day, a first day after the last, a window
    longer than CREDIT_WINDOW_MAX_D days. A window with an issue is NO window: credit() counts no row for it and its lane is closed."""
    raw, data = _data(); out = []
    for i, d in enumerate(data):
        if isinstance(d, dict): out += _issues_of(_cells(d, i if raw else None))
    return out

def _memo_exists(key, st=None):
    """True when a problem memo from D11 with this dedupe_key is in the store, in any state (a recurrence is stored as key#n)."""
    from whatifs.org import memos as MEM
    return any(str(m.get("dedupe_key") or "") == key or str(m.get("dedupe_key") or "").startswith(key + "#") for m in MEM.find(st or store(), live=False, type="problem_memo", from_dept="D11"))

def lines(now=None):
    """v12 V4b step 10 (memo 3.10, LINES AS DATA): the credit's lines sorted by `until`: CLAUDE_CREDIT_LINES (JSON [{usd, from, until}], his cell) or, with it
    empty, V4's three cells as ONE line. Each: {usd, from, until, amount_inr}. A line that does not parse or has no amount or date is dropped."""
    raw, data = _data(); rate = S("USD_INR", float) or 117.0; out = []
    for i, d in enumerate(data):
        try: usd = max(0.0, float(d.get("usd") or 0)); frm = _day(d.get("from")); until = _day(d.get("until")); bad = _issues_of(_cells(d, i if raw else None))
        except (AttributeError, TypeError, ValueError): continue
        if usd > 0 and frm and until and not bad: out.append({"usd": usd, "from": frm.isoformat(), "until": until.isoformat(), "amount_inr": round(usd * rate, 2)})   # step 18: a mistyped window is no window
    return sorted(out, key=lambda l: (l["until"], l["from"]))

def free_until(now=None):
    """The last day (YYYY-MM-DD) to which free credit reaches without a gap: from the line that runs today, or the last one that did, through every line that takes over by the next day; "" = there is no line. A later line behind a gap
    hid the end of this one, and Claude would have stopped with no card sent (row L82, 25 Dec 2026)."""
    L = sorted(lines(now), key=lambda l: l["from"]); today = (now or now_utc()).date().isoformat(); end = max((l["until"] for l in L if l["from"] <= today), default=L[0]["until"] if L else "")
    for l in L:
        if l["from"] <= (_day(end) + dt.timedelta(days=1)).isoformat(): end = max(end, l["until"])
    return end

def _rows_now_inr(rows, at=None, rate=None):
    """The rows' own dollars at today's rupee rate (Job 67 part 7): the one basis line_state, wide_room and wide_run compare and count in."""
    at = at or booked_rate(); rate = rate or S("USD_INR", float) or 117.0
    return sum(row_usd(r, at) for r in rows) * rate

def _spend(now, own=False, booked=False):
    """Each meter row (provider anthropic, not a summary) is charged to the line with the OLDEST expiry that is open on the row's day (our allocation: the
    provider's page does not order two monthly lines). -> (lines, spent_inr per line, spent before this month per line). Job 67 part 7 (25 Dec 2026): spent_inr is
    the rows' own DOLLARS at today's rate, as each line's amount_inr is, so a new rate changes nothing of what is left; booked=True = the rupees as they were booked
    (the month's cover, which comes off the month's own rupees)."""
    L = lines(now); first = now.strftime("%Y-%m-01"); sp = [0.0] * len(L); bf = [0.0] * len(L); at = booked_rate(); rate = S("USD_INR", float) or 117.0
    for r in _cost_rows():
        if r.get("provider") != "anthropic" or r.get("basis") == "summary": continue
        if own and is_wide(r): continue                                              # v12 V4c (step 2, K4): own=True = V4's own rows only (a wide row is the wide cover's)
        day = _rday(r)
        for i, l in enumerate(L):                                                   # sorted by until: the first line open on that day is the oldest expiry
            if l["from"] <= day <= l["until"]:
                v = _f(r.get("inr")) if booked else row_usd(r, at) * rate; sp[i] += v; bf[i] += v if day < first else 0.0; break
    return L, sp, bf

def _credit_of_lines(now):
    """credit()'s sums over the lines OPEN today (the shape V4's readers use): the amount, the spend charged to them, the covered part of this month; `until` = the
    nearest end among them (what lapses first). The day after every `until` nothing is open."""
    L, sp, bf = _spend(now); _, osp, obf = _spend(now, own=True, booked=True); today = now.strftime("%Y-%m-%d"); floor = S("CREDIT_FLOOR_INR", float)
    op = [i for i, l in enumerate(L) if l["from"] <= today <= l["until"]]
    amount = sum(L[i]["amount_inr"] for i in op); spent = sum(sp[i] for i in op); before = sum(bf[i] for i in op); left = amount - spent
    usable = max(0.0, amount - floor); covered = max(0.0, min(sum(osp[i] for i in op), usable) - min(sum(obf[i] for i in op), usable))          # v12 V4c (step 2, K4): wide rows are not covered_month
    until = min((L[i]["until"] for i in op), default=(L[-1]["until"] if L else ""))
    return {"open": bool(on() and op and left >= floor), "amount_inr": round(amount, 2), "spent_inr": round(spent, 2), "left_inr": round(left, 2),
            "covered_month": round(covered, 2), "until": until}

def line_state(now=None):
    """v12 V4b step 10 (THE CURVE, THE REPORT): per line not yet ended {usd, from, until, amount_inr, open, spent_inr, left_inr, target_inr, behind_inr, will_lapse_inr,
    state}. target = amount x elapsed / total x CREDIT_TARGET_PCT / 100; behind_inr = target - spent (negative = ahead); state "behind"/"ahead" only beyond
    CREDIT_CURVE_BAND_PCT of the amount, else "on". will_lapse = max(0, left - CREDIT_FLOOR_INR - day_est x days_left): day_est = the line's own spend / the days
    elapsed since its `from` (0 on its first day) - the meter's measured pace, never a forecast."""
    now = now or now_utc(); L, sp, _ = _spend(now); today = now.date(); floor = S("CREDIT_FLOOR_INR", float); out = []
    at = booked_rate(); rate = S("USD_INR", float) or 117.0
    for l, s in zip(L, sp):
        try: d0, d1 = dt.date.fromisoformat(l["from"]), dt.date.fromisoformat(l["until"])
        except ValueError: continue
        if d1 < today: continue
        total = max(1, (d1 - d0).days); elapsed = min(total, max(0, (today - d0).days)); days_left = max(0, (d1 - today).days)
        amount = l["amount_inr"]; left = amount - s; target = amount * elapsed / total * S("CREDIT_TARGET_PCT", float) / 100.0
        day_est = s / elapsed if elapsed else 0.0; band = amount * S("CREDIT_CURVE_BAND_PCT", float) / 100.0
        wl = {"doctor": 0.0, "gold": 0.0, "exam": 0.0, "explore": 0.0}
        for r in wide_rows(now, l):                                                  # v12 V4c step 5 (THE REPORT): the wide rows by the lane name inside the id
            ln = str(r.get("episode_id") or "").split("-")[1:2]
            if ln and ln[0] in wl: wl[ln[0]] += row_usd(r, at) * rate
        v4 = round(sum(_f(r.get("measured_inr")) / at(r.get("ts")) * rate for r in _cost_rows() if r.get("item") == "v4b_lane_summary" and _in(l, _rday(r))), 2)          # RULINGS_U3m C2
        by_lane = {"base": round(max(0.0, s - sum(wl.values()) - v4), 2), "lanes_v4b": v4, **{k: round(v, 2) for k, v in wl.items()}}
        out.append({**l, "open": d0 <= today <= d1, "spent_inr": round(s, 2), "left_inr": round(left, 2), "target_inr": round(target, 2), "behind_inr": round(target - s, 2),
                    "will_lapse_inr": round(max(0.0, left - floor - day_est * days_left), 2),
                    "state": "behind" if target - s > band else ("ahead" if s - target > band else "on"),
                    "by_lane": by_lane, "bought": _bought(now, l)})
    return out

def lapse_lines(now=None):
    """v12 V4b step 10 (memo 3.10 THE REPORT): one sentence per OPEN line - what WILL lapse at the measured pace, "Claude credit <until>: Rs U used of Rs A; at this pace
    Rs L will lapse on that day."; [] while the lane is off or CREDIT_BURN_ON is FALSE. The weekly line (strategy.weekly), the Money tab's field (dash) and the morning message (digests.head) all read THIS."""
    return [f"Claude credit {ls['until']}: Rs {ls['spent_inr']:.0f} used of Rs {ls['amount_inr']:.0f}; at this pace Rs {ls['will_lapse_inr']:.0f} will lapse on that day."
            for ls in (line_state(now) if on() and S("CREDIT_BURN_ON", bool) else []) if ls["open"]]

_BUSY = [False]

def _bought(now, line):
    """v12 V4c step 5 (THE REPORT): one sentence a lane from its own tab (what each lane bought, or why its own gate shut it). "" when the wide lanes' switch is off or
    when called from inside itself (the tabs it reads reach line_state)."""
    if _BUSY[0] or not S("CREDIT_WIDE_ON", bool): return ""
    _BUSY[0] = True; parts = []; a, b = str(line["from"])[:10], str(line["until"])[:10]
    try:
        from whatifs.org import exam as EX
        from whatifs import doctor as DOC, premise as PRM
        win = S("DOCTOR_WINDOW", int); mine = [r for r in DOC._rows() if a <= str(r.get("ts") or "")[:10] <= b and not DOC._errored(r)]
        w = sum(1 for r in mine[-win:] if DOC._won(r))
        if len(mine) >= win and w < S("DOCTOR_MIN_WINS", int): parts.append(f"the doctor is shut: {w} of {win} won")
        elif not EX.passes(DOC.CARD, now): parts.append("the doctor is shut: the long-script judge has no passing exam")
        elif mine: parts.append(f"the doctor won {w} of {len(mine[-win:])}")
        got = [(c, EX.newest(c)) for c in EX.CARDS]; got = [f"{c.replace('_', ' ')} {float(r.get('score_pct') or 0):.0f}" for c, r in got if r]
        if got: parts.append("judges: " + ", ".join(got))
        if EX.LEFT_OUT: parts.append("; ".join(f"{k}: left out of the exam ({why})" for k, why in EX.LEFT_OUT.items()))          # RULINGS_U3m C3: the true reason, never the memo's example
        if S("EXPLORE_ROUNDS_WEEK", int) > 0:
            why = "" if EX.passes("premise", now) else "the premise judge has no passing exam"
            why = why or PRM.explore_gate(now, store())
            ex = [r for r in store().rows("Premise_Bench") if str(r.get("source") or "").startswith("explore-") and a <= str(r.get("added") or "")[:10] <= b]
            parts.append(f"exploration is shut: {why}" if why else f"{len(ex)} premises entered the bench, {sum(1 for r in ex if str(r.get('status')) == 'USED')} were used")
    except Exception as e:
        log(f"finance: the report's lane words were not read: {scrub(e)[:120]}", "WARN")
        parts.append("the lanes' words could not be read (see the log)")
    finally: _BUSY[0] = False
    return "; ".join(parts)

def _anth_inr(): forget(); return round(sum(_f(r.get("inr")) for r in _cost_rows() if r.get("provider") == "anthropic" and r.get("basis") != "summary"), 2)      # RULINGS_U3m C2

_SWEEP_WIDE = [None]          # the wide round the sweep ran in this watch call (RULINGS_U3ab NR3): watch reports it and runs no second
_SWEPT = set()                      # (until, job) the sweep already ran or failed in this process: a job that raised is not tried again in that line

def sweep(now=None):
    """v12 V4b step 10 (THE SWEEP): in a line's last CREDIT_SWEEP_H hours, while its left stays above CREDIT_FLOOR_INR (not with CREDIT_TRUE_ZERO_OK TRUE), RUN in
    this order (a) premise.refill_bench(force=True) and (b) preprod.run() - WITHOUT force, so it obeys the pair rule and its one waiting draft. Both on their own
    half-price roads. Returns the jobs run ('<until>:<job>'); a job that raised is logged and never tried again in that line."""
    now = now or now_utc(); ran = []
    if not on() or _paused(now): return ran                                          # F2: his pause stops the sweep's spending too
    zero = S("CREDIT_TRUE_ZERO_OK", bool); floor = S("CREDIT_FLOOR_INR", float)
    for ls in line_state(now):
        if not ls["open"]: continue
        end = dt.datetime.fromisoformat(ls["until"] + "T23:59:59+00:00"); hours = (end - now).total_seconds() / 3600.0
        if not 0 <= hours <= S("CREDIT_SWEEP_H", float): continue
        for job in (("refill_bench", "preprod") if S("CREDIT_BURN_ON", bool) else ()):      # CREDIT_BURN_ON FALSE = V4's watch: V4b's two jobs are not run (V4c's wide round below has its own switch)
            tag = (ls["until"], job)
            if tag in _SWEPT: continue
            forget(); cur = next((x for x in line_state(now) if x["until"] == ls["until"]), ls)
            if not zero and cur["left_inr"] <= floor: break
            _SWEPT.add(tag); b0 = _anth_inr()
            try:
                if job == "refill_bench":
                    from whatifs import premise as PRM
                    PRM.refill_bench(force=True)
                else:
                    from whatifs import preprod as PRE
                    PRE.run()
                ran.append(f"{ls['until']}:{job}")
            except Exception as e: log(f"finance: the sweep job {job} of the line ending {ls['until']} raised and is not tried again: {scrub(e)[:120]}", "WARN")
            store().append("Cost_Log", [{"ts": iso(), "episode_id": f"V4B-{ls['until']}-{job}", "item": "v4b_lane_summary", "provider": "summary", "units": 0, "inr": 0, "basis": "summary", "measured_inr": round(max(0.0, _anth_inr() - b0), 2)}])      # RULINGS_U3m C2: what V4b's lane spent - a reading, never a second meter
        wt = (ls["until"], "wide")                                                      # v12 V4c step 5: the wide lanes' round with the day's share lifted (wide_day is the whole room in this window); NOTHING ELSE is added
        if wt not in _SWEPT:
            _SWEPT.add(wt)
            try: _SWEEP_WIDE[0] = daily_wide(now)
            except Exception as e: _SWEEP_WIDE[0] = {"exam": "failed", "explore": ""}; log(f"finance: the wide round of the sweep raised: {scrub(e)[:120]}", "WARN")
    return ran

def credit(now=None):
    """The Claude credit's meter (ours: the balance is not readable). {open, amount_inr, spent_inr, left_inr, covered_month, until}: the Claude rows
    (provider anthropic, not a summary) dated inside [CLAUDE_CREDIT_FROM, CLAUDE_CREDIT_UNTIL]; covered_month = what of them fell in this month
    and inside the usable part (the amount less CREDIT_FLOOR_INR). Open = the CEO on, an amount, both dates set, today inside, and at least the
    floor left. v12 V4b step 10: with CLAUDE_CREDIT_LINES set, the same figures are the sums over the lines open today."""
    now = now or now_utc()
    if str(S("CLAUDE_CREDIT_LINES") or "").strip(): return _credit_of_lines(now)
    amount = max(0.0, S("CLAUDE_CREDIT_USD_MONTH", float)) * (S("USD_INR", float) or 117.0)
    frm, until = _day(S("CLAUDE_CREDIT_FROM")), _day(S("CLAUDE_CREDIT_UNTIL")); bad = window_issues(now)          # v12 V4c step 18: days are dates; a window with an issue is no window
    floor = S("CREDIT_FLOOR_INR", float); today = now.date(); first = today.replace(day=1)
    rows = [r for r in _cost_rows() if r.get("provider") == "anthropic" and r.get("basis") != "summary" and _day(r.get("ts")) is not None and frm <= _day(r.get("ts")) <= until] if (amount > 0 and frm and until and not bad) else []
    at = booked_rate(); spent = sum(row_usd(r, at) for r in rows) * (S("USD_INR", float) or 117.0)      # Job 67 part 7: the rows' own dollars at today's rate, as the amount is
    own = [r for r in rows if not is_wide(r)]                        # v12 V4c (step 2): a wide row (id CRD) is the wide cover's, never V4's - the line counts it (spent, left), covered_month does not
    own_spent = sum(_f(r.get("inr")) for r in own); before = sum(_f(r.get("inr")) for r in own if _day(r.get("ts")) < first)
    left = amount - spent; usable = max(0.0, amount - floor)
    covered = max(0.0, min(own_spent, usable) - min(before, usable))
    is_open = on() and amount > 0 and bool(frm and until) and not bad and frm <= today <= until and left >= floor
    return {"open": bool(is_open), "amount_inr": round(amount, 2), "spent_inr": round(spent, 2), "left_inr": round(left, 2), "covered_month": round(covered, 2), "until": until.isoformat() if until else ""}

def lane(now=None):
    """The credit's figures while its lane is open, else None (no Sheet read with the CEO off)."""
    if not on(): return None
    c = credit(now); return c if c["open"] else None

def cover(now=None):
    """What the Claude credit paid of THIS month's list-price spend: 0.0 with STRATEGY_ON FALSE, else the larger of the figure the month already holds
    (CLAUDE_CREDIT_COVERED: watch writes it and never lowers it) and the meter's covered_month, at most CREDIT_COVER_MONTH_MAX_INR."""
    if not on(): return 0.0
    now = now or now_utc(); held = _f(_held().get(now.strftime("%Y-%m")))
    return min(S("CREDIT_COVER_MONTH_MAX_INR", float), max(held, credit(now)["covered_month"]))

# ------------------------------------------------------------------ ruling 9 (help desk 3, 19 Dec 2026): THE GOOGLE CREDIT LINE
GOOGLE_USD = 10                       # his Google AI Pro plan's Google Cloud credit a month
GOOGLE_INR = 924                      # Google's own rupee figure for that credit, read 26 December 2026
GOOGLE_UNTIL = "2028-03-13"           # the last day Google gives the monthly credit (from 14 March 2028 on it counts 0)
GOOGLE_LINES = ("pictures", "start_frames", "stranger", "stranger_ear", "short_hook_score", "film_judge", "drawn_judge", "drawn_turn", "film_music")      # DUET/FIT_JOB_34A.md section 4 (A3): the plan's lines billed wholly by Google
GOOGLE_CHOICE = "GCREDIT 10"
GOOGLE_BILLING = ("billing", "exceeded your current quota", "prepay", "prepaid", "payment required", "insufficient")      # (b): Google's words for a billing or quota stop

def google_credit_inr(now=None):
    """Ruling 9: the rupees a month his free Google credit pays of the lines billed wholly by Google - (a) the cell GOOGLE_CREDIT_MONTH_INR, 0 until his
    claim tap; (b) 0 at once while a Google billing or quota error holds (GOOGLE_CREDIT_PAUSED: Google pauses the credit when the prepaid is at 0);
    (c) P1 B (22 Dec 2026): 0 until GOOGLE_CREDIT_PROVEN_AT lies in THIS calendar month - a claim alone counted the credit every month for ever, and
    where Google bills his card all the same no error comes: only his word that the billing page shows it (google_proof_card) counts it, a month;
    (d) 0 from 14 March 2028 on (GOOGLE_UNTIL is the last day)."""
    now = now or now_utc()
    if now.strftime("%Y-%m-%d") > GOOGLE_UNTIL: return 0.0
    if str(S("GOOGLE_CREDIT_PAUSED") or "").strip(): return 0.0
    if str(S("GOOGLE_CREDIT_PROVEN_AT") or "").strip()[:7] != now.strftime("%Y-%m"): return 0.0
    return max(0.0, S("GOOGLE_CREDIT_MONTH_INR", float))

def google_cover(now=None):
    """What the Google credit paid of THIS month's spend: the Cost_Log rows Google billed (provider google, not a summary), at most google_credit_inr()."""
    c = google_credit_inr(now)
    if c <= 0: return 0.0
    mk = (now or now_utc()).strftime("%Y-%m")
    return min(c, sum(_f(r.get("inr")) for r in _cost_rows() if r.get("provider") == "google" and r.get("basis") != "summary" and str(r.get("ts") or "").startswith(mk)))

def google_credit_paid_usd(now=None):
    """Group 2b, f (23 Dec 2026): the dollars of Google's bills his Google AI Pro credit paid, not the prepaid balance - each month he said Google's own page shows it (cell GOOGLE_CREDIT_MONTHS
    'YYYY-MM=rupees', written by that Yes), at most that month's rows; this month's through google_cover, so nothing while Google holds the credit back."""
    now = now or now_utc(); mk = now.strftime("%Y-%m"); at = booked_rate()
    def usd(m, inr):                                                                  # Job 67 part 7 (25 Dec 2026): the month's rupees paid, at the rate that month's rows were booked with
        rows = [r for r in _cost_rows() if r.get("provider") == "google" and r.get("basis") != "summary" and str(r.get("ts") or "").startswith(m)]
        booked = sum(_f(r.get("inr")) for r in rows); return min(inr, booked) * sum(row_usd(r, at) for r in rows) / booked if booked > 0 else 0.0
    paid = usd(mk, google_cover(now))
    for part in str(S("GOOGLE_CREDIT_MONTHS") or "").split(","):
        m, _e, inr = part.strip().partition("=")
        if m and m < mk: paid += usd(m, _f(inr))
    return paid

def google_line_inr(L):
    """Rupees of the lines of one video's estimate (costguard.lines) billed wholly by Google: GOOGLE_LINES, a picture line only when every picture
    it buys is a Google maker's (another form's pictures are fal's stills)."""
    from whatifs import samplekinds as SK
    def g(l):
        if l["key"] not in GOOGLE_LINES: return False
        sell = [k[5:] for k in (l.get("calls") or {}) if k.startswith("sell:")]
        return all(SK.KINDS.get(k, {}).get("provider") == "google" for k in sell) and (l["key"] != "pictures" or bool(sell))
    return round(sum(l["inr"] for l in L if g(l)), 2)

GOOGLE_ALSO = ("writing", "psyche_tags", "short_first_look", "topic_gate", "story_judge", "story_looks")      # G2 (22 Dec 2026): lines Google is asked for too: a blind jury's half of the writing (all of it when Claude has no money), the tags (psyche_g), the first picture's looks, the topic gate

def google_part_inr(L):
    """G2 (22 Dec 2026): the most the lines of ONE Short may take from Google's balance, the looks at the finished film included: google_line_inr, GOOGLE_ALSO and
    the voice when it is Google's. A line Google shares is counted whole: a Short then waits a little sooner, and none is begun that Google cannot judge."""
    return round(google_line_inr(L) + sum(l["inr"] for l in L if l["key"] in GOOGLE_ALSO or l.get("item") == "gemini_tts"), 2)

def google_pause(err, now=None):
    """Ruling 9 (b): a Google billing or quota error while his credit is claimed - the line counts 0 at once (GOOGLE_CREDIT_PAUSED) and he is told
    in one plain line, on Google's recharge card (one card: it leaves by itself when a Google call works again, steward.account_ok). True = paused now."""
    t = " " + str(err or "").lower()
    if not (any(w in t for w in GOOGLE_BILLING) or re.search(r"\b402\b", t)): return False
    if google_credit_inr(now) <= 0: return False                      # P1 B: nothing is counted (no claim, no proof this month, or paused already) - nothing to pause
    set_setting("GOOGLE_CREDIT_PAUSED", iso(now))
    try:
        from whatifs import notify as NT
        from whatifs.dash import recharge_urls
        NT.send("recharge", "Google paused your Google AI Pro credit: its prepaid balance is at USD 0, and Google pauses the credit then. Until it is "
                f"above USD 0 the plan counts it as Rs 0. Add at least USD 5: {recharge_urls()['google']}", [("Seen", "SEEN")], tier="now",
                default="nothing changes: every run tries Google again by itself and the credit counts again once a call works", expires_h=72, dedupe_key="recharge|google")
    except Exception as e: log(f"the Google credit's line was not written: {scrub(e)[:120]}", "WARN")
    log(f"ruling 9: Google's credit paused - counted Rs 0 until a Google call works again ({scrub(err)[:120]})", "WARN")
    return True

def google_unpause():
    """A Google call worked: the prepaid is above 0, so the credit counts again. True = the pause was lifted now."""
    if not str(S("GOOGLE_CREDIT_PAUSED") or "").strip(): return False
    set_setting("GOOGLE_CREDIT_PAUSED", ""); log("ruling 9: a Google call works again - Google's credit counts again")
    return True

def google_card(now=None):
    """Ruling 9 (a): from GOOGLE_CREDIT_CARD_FROM, ONCE, from the daily learning job: the hand-served claim step with
    its one tap; none while the credit is set. Returns the card's id, or ''."""
    from whatifs import notify as NT
    now = now or now_utc()
    if S("GOOGLE_CREDIT_MONTH_INR", float) > 0 or str(S("GOOGLE_CREDIT_CARD_AT") or "").strip(): return ""
    if now.strftime("%Y-%m-%d") < str(S("GOOGLE_CREDIT_CARD_FROM") or "9999"): return ""
    aid = NT.send("google_credit", f"Google gives {GOOGLE_USD} dollars a month (about Rs {GOOGLE_INR}) of free Google credit for the pipeline's Google calls since 26 December. "
                  "It is already switched on, and the credit is spent before the prepaid money: the prepaid balance there must stay above 0. "
                  "You claim nothing. Once: tap Google credit added - it counts once Google's bill shows it (you are asked 3 days later).",
                  [("Google credit added", GOOGLE_CHOICE)], tier="week", default="nothing changes: the plan counts no Google credit", dedupe_key="google_credit|10")
    set_setting("GOOGLE_CREDIT_CARD_AT", iso(now))
    return aid

def _google_claimed(row, choice):
    """His claim tap - only the exact choice, only from his dashboard: GOOGLE_CREDIT_MONTH_INR = GOOGLE_INR (Rs 924); the pause, if any, is lifted."""
    from whatifs import notify as NT
    no = _google_refused(row, choice, (GOOGLE_CHOICE,))
    if no: return NT.UNDONE + no
    inr = GOOGLE_INR
    set_setting("GOOGLE_CREDIT_MONTH_INR", str(inr)); set_setting("GOOGLE_CREDIT_PAUSED", "")
    try:
        from whatifs import governor as G
        G._YMEMO.clear(); G.yield_tell()
    except Exception as e: log(f"the money line was not read again after his Google credit tap: {scrub(e)[:100]}", "WARN")
    log(f"his Google credit tap: GOOGLE_CREDIT_MONTH_INR {inr}", public="his Google credit tap: GOOGLE_CREDIT_MONTH_INR is set")
    return f"Noted: Rs {inr:,} a month of Google's own lines (USD {GOOGLE_USD}). It counts once Google's bill shows it - you are asked in {GOOGLE_PROOF_AFTER_D} days."

def _google_refused(row, choice, offered):
    """The two rules of a tap on his Google credit: only an offered choice, only from his dashboard. '' = taken; else the reason, the card open again."""
    st = store(); aid = row.get("id"); cur = next((r for r in st.rows("Owner_Actions") if r.get("id") == aid), row)
    why = "that is not the offered tap" if str(choice).strip() not in offered else "this tap works only from your dashboard" if str(cur.get("channel") or "") != "dash" else ""
    if why:
        try: st.update("Owner_Actions", "id", aid, {"status": "OPEN", "answered_at": "", "answer": "", "channel": ""})
        except Exception as e: log(f"the Google credit card {aid} was not opened again: {scrub(e)[:120]}", "WARN")
    return why

GOOGLE_PROOF_AFTER_D, GOOGLE_PROOF_GAP_D, GOOGLE_PROOF_MOST = 3, 4, 3      # P1 B: asked 3 days after his claim (or the month's start), again 4 days after a No, at most 3 times a month
PROOF_YES, PROOF_NO = "GPROOF YES", "GPROOF NO"

def google_proof_card(now=None):
    """P1 B (P1_MOTION.md, THE PROOF): the one question that makes his Google credit count - does Google's own billing page show it used this month? No
    key of the pipeline reaches that page. Asked once his claim is made, never while it is proven for the month, paused or already open; no answer =
    Rs 0. Returns the card's id, or ''."""
    from whatifs import notify as NT
    from whatifs.core import parse_iso
    import calendar
    now = now or now_utc(); mk = now.strftime("%Y-%m"); inr = S("GOOGLE_CREDIT_MONTH_INR", float)
    if inr <= 0 or str(S("GOOGLE_CREDIT_PAUSED") or "").strip() or google_credit_inr(now) > 0: return ""
    if any(str(r.get("dedupe_key") or "").startswith(f"{MONTH_KEY}|{mk}|") and PROOF_YES in str(r.get("buttons") or "") for r in store().rows("Owner_Actions")): return ""      # row 27: the month's one card asks it
    rows = store().rows("Owner_Actions"); first = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    claimed = [t for t in (parse_iso(r.get("answered_at")) for r in rows if r.get("kind") == "google_credit") if t]
    if now < max([first] + claimed) + dt.timedelta(days=GOOGLE_PROOF_AFTER_D): return ""
    mine = [r for r in rows if r.get("kind") == "google_proof" and str(r.get("dedupe_key") or "").startswith(f"google_proof|{mk}|")]
    asked = [t for t in (parse_iso(r.get("created")) for r in mine) if t]
    if len(mine) >= GOOGLE_PROOF_MOST or any(r.get("status") in ("OPEN", "QUEUED") for r in mine) or (asked and now < max(asked) + dt.timedelta(days=GOOGLE_PROOF_GAP_D)): return ""
    left_h = (calendar.monthrange(now.year, now.month)[1] - now.day + 1) * 24.0
    return NT.send("google_proof", f"Open Google's billing page (AI Studio, your own Google account): does it show your Google AI Pro credit used in {now:%B}? On Yes the plan counts "
                   f"up to Rs {inr:,.0f} of Google's own lines for {now:%B} and the Shorts get more moving clips. Without a Yes it counts Rs 0.",
                   [("Yes", PROOF_YES), ("No or not sure", PROOF_NO)], tier="week", default="the plan counts no Google credit this month", expires_h=min(left_h, 24.0 * GOOGLE_PROOF_GAP_D),
                   dedupe_key=f"google_proof|{mk}|{len(mine) + 1}")

# ------------------------------------------------------------------ row 27 (24 Dec 2026): ONE card on the 1st holds all that needs him; no answer lowers the count, never to 0
MONTH_KEY, MONTH_DAYS, MONTH_AGAIN_H, MONTH_DONE = "month_card", 7, 48, "MONTH DONE"

def _month_needs(now):
    """[(the need in a few words, its whole sentence)]: a balance that is not told, runs low or ends before the month does; whether Google shows his Google AI Pro credit; a key or a sign-in that ends this month."""
    from whatifs import caretaker as CT, dash as DS
    end = (now.replace(day=28) + dt.timedelta(days=4)).replace(day=1).date(); out = []; day = lambda d: f"{d.day} {d:%b}"
    for b in DS._balance_rows():
        if b["id"] == "github" or b.get("auto"): continue
        name, until = b["name"], _day(b.get("until")) if b.get("until") else None
        if b["state"] == "UNTRACKED":
            if b["id"] == "google" or "not told yet" in str(b.get("note") or ""): out.append((f"say what {name}'s page shows", f"{name}: open {b['url']} and type the balance it shows on your dashboard's Money tab, under I have recharged."))
        elif b["state"] in ("LOW", "EMPTY") or until and until < end:
            pace = b["v"] / max(1, (until - now.date()).days) if until and b["v"] else 0; v = b["v"] or 0; free = lane(now) if b["id"] == "claude" else None
            if free: v = max(0.0, v - free["left_inr"] / (S("USD_INR", float) or 117.0)); pace = _burn_usd_day("anthropic")      # row 17a: the free credit ends, what it leaves over pays nothing after it
            add = math.ceil(max(5.0, pace * 30 - v)); ends = _day(free["until"]) if free else None
            out.append((f"recharge {name}", f"{name}: " + ("the count says it is empty" if b["state"] == "EMPTY" else f"USD {b['v']:.0f} left" + (f", but its free credit ends on {day(ends)}" if ends else f", enough to about {day(until)}" if until else "")) + f"; add about USD {add}: {b['url']}"))
    for k in CT.expiring() or []:
        d = _day(k.get("date"))
        if d and now.date() <= d < end: out.append((f"{'look at' if k.get('plain') else 'renew'} {k['name']}", f"{k['name']} ends on {day(d)}: " + (k["renew"] if k.get("plain") else "renew it on its own page before then.")))
    if S("GOOGLE_CREDIT_MONTH_INR", float) > 0 and not str(S("GOOGLE_CREDIT_PAUSED") or "").strip() and google_credit_inr(now) <= 0:
        out.append(("look for your Google AI Pro credit", f"Google's billing page (AI Studio): does it show your Google AI Pro credit used last month? If yes, about Rs {S('GOOGLE_CREDIT_MONTH_INR', float):,.0f} more goes into this month's Shorts."))
    return out

def month_card(now=None):
    """The daily job, in the first days of a month: the one card with everything that needs him, once more two days later when he did not tap, never a third time, none when nothing needs him
    or in his pause. His silence stops nothing: the count is made without the credit he did not confirm (google_credit_inr), and an amount he did not tell holds no Short (publicdoor.google_short)."""
    from whatifs import manage as MG, notify as NT
    now = now or now_utc(); mk = now.strftime("%Y-%m"); mine = [r for r in store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"{MONTH_KEY}|{mk}|")]
    if MG.paused() or len(mine) > 1 or not mine and now.day > MONTH_DAYS or any(r.get("status") == "ANSWERED" and r.get("answer") in (MONTH_DONE, PROOF_YES, PROOF_NO) for r in mine): return ""
    if mine and now < (parse_iso(mine[0].get("created")) or now) + dt.timedelta(hours=MONTH_AGAIN_H): return ""
    needs = _month_needs(now)
    if mine: NT.close_key(mine[0]["dedupe_key"], "asked once more" if needs else "nothing needs you any more")
    if not needs: return ""
    asks = needs[-1][0] == "look for your Google AI Pro credit"; n = len(needs)
    text = (f"{now:%B} needs {n} thing{'s' * (n > 1)} from you: " + ", ".join(w for w, _t in needs) + ". Do nothing and films go on, only fewer, until a balance or a key really ends. "
            + " ".join(f"{i}. {t}" for i, (_w, t) in enumerate(needs, 1)))
    left_h = (calendar.monthrange(now.year, now.month)[1] - now.day + 1) * 24.0
    return NT.send("month_card", text, [("Done, the credit is there", PROOF_YES), ("Done, no credit seen", PROOF_NO)] if asks else [("All done", MONTH_DONE)], tier="now",
                   default="films go on with the money that is sure, only fewer", expires_h=left_h, dedupe_key=f"{MONTH_KEY}|{mk}|{len(mine) + 1}")

def _month_answer(row, choice):
    """His one tap: done, and with it what Google's page showed (the proof's own road)."""
    return _google_proved(row, choice) if str(choice).strip() in (PROOF_YES, PROOF_NO) else "Noted. What is still low is told when it is really near its end."

def _google_proved(row, choice):
    """His answer to google_proof_card: Yes stamps GOOGLE_CREDIT_PROVEN_AT (this month's proof), No or not sure changes nothing."""
    from whatifs import notify as NT
    no = _google_refused(row, choice, (PROOF_YES, PROOF_NO))
    if no: return NT.UNDONE + no
    now = now_utc(); mk = now.strftime("%Y-%m")
    if str(choice).strip() == PROOF_NO: return "Noted: the plan counts no Google credit this month."
    if f"|{mk}|" not in str(row.get("dedupe_key") or ""): return "That question was about another month. Nothing changes: you are asked again this month."
    set_setting("GOOGLE_CREDIT_PROVEN_AT", iso(now))
    set_setting("GOOGLE_CREDIT_MONTHS", ",".join([p for p in str(S("GOOGLE_CREDIT_MONTHS") or "").split(",") if p.strip() and not p.startswith(mk)] + [f"{mk}={S('GOOGLE_CREDIT_MONTH_INR', float):.0f}"]))
    try:
        from whatifs import governor as G
        G._YMEMO.clear(); G.yield_tell()
    except Exception as e: log(f"the money line was not read again after his proof of the Google credit: {scrub(e)[:100]}", "WARN")
    log("his Google credit is proven for " + mk)
    return f"Counted for {now:%B}: up to Rs {S('GOOGLE_CREDIT_MONTH_INR', float):,.0f} of Google's own lines. The next Shorts get more moving clips. You are asked again next month."

def boost(key, now=None):
    """A lever that ends by itself: the cell (THINK_BOOST_VARIANTS) while the credit's lane is open and Claude may be used, else 0 - the READER closes
    the boost on the end date even if no ticket ever does."""
    if not on(): return 0
    from whatifs import governor as G
    try: return max(0, S(key, int)) if (lane(now) and G.claude_allowed()) else 0
    except Exception as e:
        log(f"finance: the boost {key} was not read: {scrub(e)[:120]}", "WARN"); return 0

# ------------------------------------------------------------------ PR11 G0a: a credit line he expects opens only on his tap (cell CLAUDE_CREDIT_PENDING)
ASK_DAYS = (0, 3, 7)
ARRIVE_BUTTONS = [("It has arrived", "ARRIVED"), ("Less than that", "LESS"), ("Not yet", "NOTYET")]

def _pending_raw():
    """(the cell's JSON list, or None when its text is no JSON list). Empty text = []."""
    raw = str(S("CLAUDE_CREDIT_PENDING") or "").strip()
    if not raw: return []
    try: data = json.loads(raw)
    except (TypeError, ValueError): data = None
    return data if isinstance(data, list) else None

def pending(now=None):
    """The lines he expects (cell CLAUDE_CREDIT_PENDING) as [{usd, from, until, asked}]: the same parse and the same drops as lines() - usd above 0, both
    days real days, no issue of the window. Text that is no JSON list = [] and ONE log WARN."""
    data = _pending_raw()
    if data is None: log("finance: CLAUDE_CREDIT_PENDING holds text that is no JSON list - nobody is asked", "WARN"); return []
    out = []
    for i, d in enumerate(data):
        try: usd = max(0.0, float(d.get("usd") or 0)); frm = _day(d.get("from")); until = _day(d.get("until")); bad = _issues_of(_cells(d, i))
        except (AttributeError, TypeError, ValueError): continue
        if usd > 0 and frm and until and not bad: out.append({"usd": usd, "from": frm.isoformat(), "until": until.isoformat(), "asked": str(d.get("asked") or "")})
    return out

def _told(key):
    """True when a row with this dedupe key stands on Owner_Actions in any state: an answered ask is not asked again the same day."""
    return any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions"))

def arrivals(now=None):
    """The tick's one call: on a pending line's day 0, 3 and 7 (ASK_DAYS) he is asked once whether the credit has arrived. Never raises; returns how
    many asks it sent. With the cell empty it returns at once."""
    try:
        if not str(S("CLAUDE_CREDIT_PENDING") or "").strip(): return 0
        from whatifs import notify as NT
        now = now or now_utc(); today = now.date().isoformat(); n = 0
        for p in pending(now):
            if not (p["from"] <= today <= p["until"]) or p["asked"] == "less": continue
            days = (now.date() - dt.date.fromisoformat(p["from"])).days
            if days not in ASK_DAYS: continue
            key = f"credit_line|{p['from']}|{p['until']}|{days}"
            if _told(key): continue
            html = (f"<p>Your Claude API credit of USD {p['usd']:.0f} is due from {p['from']} and counts until {p['until']}.</p>"
                    "<p>Look at platform.claude.com, Settings, Billing. Tap It has arrived only when the page shows it. Until you tap, nothing changes: every "
                    "Claude call counts against your monthly cap as it does now.</p>")
            NT.mail("credit_line", "Has your Claude credit arrived?", html, buttons=ARRIVE_BUTTONS, dedupe_key=key); n += 1
        return n
    except Exception as e:
        log(f"finance: the credit line's ask was not sent: {scrub(e)[:160]}", "WARN"); return 0

def _arrived(row, choice):
    """His tap on the ask. ARRIVED: the line moves into CLAUDE_CREDIT_LINES from TODAY (rows his money paid before the tap are never called covered),
    then leaves the pending cell. LESS: never asked again; nothing opens. NOTYET or anything else: nothing changes."""
    parts = str(row.get("dedupe_key") or "").split("|"); c = str(choice).strip().upper()
    frm, until = (parts[1], parts[2]) if len(parts) >= 3 else ("", "")
    p = next((x for x in pending() if x["from"] == frm and x["until"] == until), None)
    if p is None: return "that line is already settled"
    raw = _pending_raw() or []
    mine = lambda d: isinstance(d, dict) and _day(d.get("from")) and _day(d.get("until")) and _day(d.get("from")).isoformat() == frm and _day(d.get("until")).isoformat() == until
    if c == "ARRIVED":
        today = now_utc().date().isoformat(); new = {"usd": p["usd"], "from": max(p["from"], today), "until": p["until"]}
        old_raw, old = _data()
        if not old_raw:
            old = [{"usd": S("CLAUDE_CREDIT_USD_MONTH", float), "from": S("CLAUDE_CREDIT_FROM"), "until": S("CLAUDE_CREDIT_UNTIL")}] if S("CLAUDE_CREDIT_USD_MONTH", float) > 0 else []
        set_setting("CLAUDE_CREDIT_LINES", json.dumps(old + [new]))
        set_setting("CLAUDE_CREDIT_PENDING", json.dumps([d for d in raw if not mine(d)])); forget()
        return (f"Thank you. USD {p['usd']:.0f} of Claude credit counts from today until {p['until']}: while it lasts, Claude's work is not counted against "
                f"your cap (at most Rs {S('CREDIT_COVER_MONTH_MAX_INR', float):.0f} a month).")
    if c == "LESS":
        set_setting("CLAUDE_CREDIT_PENDING", json.dumps([dict(d, asked="less") if mine(d) else d for d in raw]))
        return "Nothing changes: every Claude call keeps counting against your cap. Tell the desk the amount you see and it is typed once."
    return "Noted. Nothing changes. I will ask again."

def register():
    from whatifs import notify as NT
    NT.register("credit_line", on_answer=_arrived)
    NT.register("google_credit", on_answer=_google_claimed); NT.register("month_card", on_answer=_month_answer)
    NT.register("google_proof", on_answer=_google_proved)

# ------------------------------------------------------------------ PR11 G0b: the plan sees the cover ahead (CREDIT_AHEAD_ON, ships OFF)
AHEAD_KEYS = ("writing", "hook_lab", "challenger_calls")         # the Claude lines of a video's estimate (costguard.lines)

def ahead(now=None, n_long=0, n_short=0):
    """The cover the open credit line will still pay this month: the Claude lines (AHEAD_KEYS) of the n_long long videos and n_short Shorts still to make,
    times the share of the month's remaining days that lie inside the line; at most CREDIT_COVER_MONTH_MAX_INR less cover(now) and at most the line's left
    less CREDIT_FLOOR_INR. 0.0 with CREDIT_AHEAD_ON FALSE, Finance off or no open lane - the gates then count list prices, as before."""
    if not S("CREDIT_AHEAD_ON", bool) or not on(): return 0.0
    now = now or now_utc(); c = lane(now)
    if not c: return 0.0
    from whatifs import costguard as CG, formats as FMT, governor as G
    claude = lambda L: sum(l["inr"] for l in L if l["key"] in AHEAD_KEYS)
    sh = FMT.short_shares(); tot = sum(sh.values()) or 1
    per = (max(0, int(n_long)) * claude(CG.lines(G.long_kind()))
           + max(0, int(n_short)) * sum(claude(CG.lines("short", fmt=f)) * w for f, w in sh.items()) / tot)
    today = now.date(); end = today.replace(day=calendar.monthrange(now.year, now.month)[1]); until = _day(c.get("until"))
    if until is None: return 0.0
    share = max(0, (min(end, until) - today).days + 1) / ((end - today).days + 1)
    room = min(S("CREDIT_COVER_MONTH_MAX_INR", float) - cover(now), c["left_inr"] - S("CREDIT_FLOOR_INR", float))
    return round(max(0.0, min(per * share, room)), 2)

# ------------------------------------------------------------------ D11's daily run
def _summary(row):
    """(kind, {over, unlisted, ...} or None) of a Cost_Log summary row: its role is '<kind>: <JSON>' cut at 900 characters (costguard.reconcile)."""
    kind, sep, js = str(row.get("role") or "").partition(": ")
    try: d = json.loads(js) if sep else None
    except (TypeError, ValueError): d = None
    return kind.strip(), (d if isinstance(d, dict) else None)

def _overrun_memo(row, d, to):
    ep = str(row.get("episode_id") or "?")
    if d is None: what = f"the cost summary of {ep} is cut and cannot be read"
    else: what = "; ".join([str(x) for x in (d.get("over") or [])] + ([f"paid with no line: {', '.join(str(x) for x in d.get('unlisted'))}"] if d.get("unlisted") else []))
    return {"type": "problem_memo", "from_dept": "D11", "to_depts": [to], "subject": f"A video cost more than its estimate: {ep}",
            "body": {"what_failed": what[:400], "where": f"Cost_Log:{ep}", "attempt": 1, "error_class": "cost_overrun"},
            "evidence": [{"source": f"Cost_Log:{ep}", "date": str(row.get("ts") or iso())[:10], "type": "own data"}], "dedupe_key": f"overrun|{ep}",
            "done_when": "the estimate's lines carry it and the next video of that kind has a clean summary"}

def overruns(st=None, now=None):
    """Every summary row newer than FINANCE_SEEN_TS: an overrun (a non-empty `over` or `unlisted`, or a JSON that does not parse) becomes a problem memo
    from D11 to Operations (D12); a later CLEAN summary of the same kind resolves an open one (repair_verified, ref Cost_Log:<episode>).
    Returns (memos to send, how many were resolved, the newest ts read)."""
    from whatifs.org import memos as MEM, registry as REG
    st = st or store(); now = now or now_utc(); seen = str(S("FINANCE_SEEN_TS") or "")
    rows = st.rows("Cost_Log"); new = sorted((r for r in rows if r.get("basis") == "summary" and r.get("item") == SUMMARY_ITEM and str(r.get("ts") or "") > seen), key=lambda r: str(r.get("ts") or ""))
    kind_of = {}
    for r in rows:
        if r.get("basis") == "summary" and r.get("item") == SUMMARY_ITEM: kind_of[str(r.get("episode_id") or "")] = _summary(r)[0]
    to = "D12" if REG.takes("D12", "problem_memo") else "D8"
    out, resolved = [], 0
    for r in new:
        kind, d = _summary(r); ep = str(r.get("episode_id") or "")
        if d is None or d.get("over") or d.get("unlisted"):
            out.append(_overrun_memo(r, d, to)); continue
        for m in MEM.find(st, type="problem_memo", from_dept="D11"):
            k = str(m.get("dedupe_key") or "")
            if not k.startswith("overrun|") or kind_of.get(k.split("|", 1)[1]) != kind or str(m.get("created") or "") > str(r.get("ts") or ""): continue
            try: MEM.resolve(m["id"], "D11", "repair_verified", f"Cost_Log:{ep}", "a later video of the same kind has a clean cost summary", st, now); resolved += 1
            except Exception as e: log(f"finance: the overrun memo {m['id']} was not closed: {scrub(e)[:120]}", "WARN")
    return out, resolved, (str(new[-1].get("ts") or "") if new else seen)

def _say_windows(bad):
    """v12 V4c step 18: each distinct mistyped window is told to the owner once (a line of the morning message, money class INFORM): never a card, never a held video."""
    if not bad: return
    from whatifs import notify as NT
    for w in bad:
        end = "The credit's lane is closed. If this credit really runs longer, raise CREDIT_WINDOW_MAX_D." if "longer than a billing cycle" in w else "The credit's lane is closed until the day is typed as YYYY-MM-DD."
        key = "credit_window|" + hashlib.sha1(w.encode("utf-8")).hexdigest()[:12]
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): continue          # RR-J18 F1: once for each distinct text - a row closed by itself (INFORM_KEEP_H) is never said again
        try: NT.send("credit_window", f"{w}. {end}", dedupe_key=key)
        except Exception as e: log(f"finance: the window's word was not sent: {scrub(e)[:120]}", "WARN")

def watch(brief):
    """D11's run `watch` (cli.strategy_round, in the daily learning job): (a) the month's fit for the plan in force as measures; (b) the month's cover
    written into CLAUDE_CREDIT_COVERED (never lowered); (c) every overrun as a memo to Operations. Every inbound memo is dispositioned."""
    from whatifs.org.runner import Out
    from whatifs import governor as G
    brief.take()                                                                   # the runner's contract: a department run takes its playbook (D11 decides by code)
    now = now_utc(); st = store(); mk = now.strftime("%Y-%m")
    try: pend = json.loads(S("FINANCE_PENDING") or "{}")
    except (TypeError, ValueError): pend = {}
    pend = pend if isinstance(pend, dict) else {}
    if any(not _memo_exists(k, st) for k in pend.get("keys") or []): set_setting("FINANCE_SEEN_TS", str(pend.get("from") or ""))          # v12 V4c step 18 K4: a memo that was not written is read and sent again
    if pend: set_setting("FINANCE_PENDING", "{}")
    before = str(S("FINANCE_SEEN_TS") or "")
    fit = G.month_fit(G.max_long_videos(), S("SHORTS_PER_MONTH", int), now=now)
    c = credit(now); held = _held(); bad = window_issues(now)
    _say_windows(bad)
    if not bad and c["covered_month"] > _f(held.get(mk)):
        held[mk] = c["covered_month"]; set_setting("CLAUDE_CREDIT_COVERED", json.dumps(held, sort_keys=True))
    try:                                                                           # v12 V4c (step 2): the wide cover's held figure - written when the meter is above it, never lowered
        wide = wide_cover(now); wheld = _wide_held()
        if wide > _f(wheld.get(mk)):
            wheld[mk] = wide; set_setting("CREDIT_WIDE_COVERED", json.dumps(wheld, sort_keys=True))
    except Exception as e: log(f"finance: the wide cover was not held: {scrub(e)[:120]}", "WARN")
    memos, resolved, seen = overruns(st, now); keys = [str(m.get("dedupe_key") or "") for m in memos]
    try: memos = list(memos) + halve(now, st)                                        # v12 V4c step 14: value per rupee, one ticket per function that cost and changed nothing
    except Exception as e: log(f"finance: value per rupee skipped: {scrub(e)[:120]}", "WARN")
    if seen: set_setting("FINANCE_SEEN_TS", seen)
    if keys: set_setting("FINANCE_PENDING", json.dumps({"keys": keys, "from": before}))          # v12 V4c step 18 K4: the next watch looks for these memos in the store
    _SWEEP_WIDE[0] = None
    swept = sweep(now)                                                              # v12 V4b step 10: in a line's last CREDIT_SWEEP_H hours (the daily learning job: nobody waits)
    try: wide_round = _SWEEP_WIDE[0] if _SWEEP_WIDE[0] is not None else daily_wide(now); exams = wide_round["exam"]          # RULINGS_U3ab NR3: one wide round a call                    # v12 V4c steps 3 and 5: the gold pairs, the exams and the exploration, through the wide lanes ("closed": no call)
    except Exception as e: wide_round = {}; exams = "failed"; log(f"finance: the wide round failed: {scrub(e)[:120]}", "WARN")
    hunted = {}; n_over = len(memos)
    if S("RECHARGE_ADVICE_ON", bool):                                               # v12 V4c step 15: the advice and the expiry lines for the morning message; the monthly savings hunt
        try: morning(now)
        except Exception as e: log(f"finance: the advice was not written: {scrub(e)[:120]}", "WARN")
        try: hunted = hunt(now, st); memos = list(memos) + hunted["memos"]
        except Exception as e: log(f"finance: the savings hunt was skipped: {scrub(e)[:120]}", "WARN")
    acts = {m["id"]: ("deferred", f"read by Finance: a {m.get('type') or 'memo'} is counted in the month's fit") for m in getattr(brief, "memos", None) or []}
    return Out(output={"fit": fit, "credit": c, "overruns": n_over, "resolved": resolved, "swept": swept, "exams": exams, "explore": wide_round.get("explore", ""), "savings": _safe(savings_line, now), "value": _safe(value_line, now), "hunt": hunted.get("line", "")}, memos=memos, memo_actions=acts,
               measures={"fit_need_inr": fit["need_inr"], "fit_free_inr": fit["free_inr"], "fits": int(fit["fits"]), "credit_open": int(c["open"]),
                         "covered_month_inr": round(c["covered_month"], 0), "overrun_memos": n_over, "overruns_resolved": resolved})


# ---------------------------------------------------------------- v12 V4c step 2: the credit's wide lanes (calls whose episode id starts CRD)
# The doctor, the gold pairs, the exam and the explore rounds spend only what would lapse on a line, only at his confirmed true zero, on Claude only; their
# rows are covered by their own cover (wide_cover) beside V4's breaker and are never his money. Nothing here spends: wide_run is the one way a lane does.
WIDE_PREFIX = "CRD"
LANES = {"doctor": {"key": "DOCTOR_SHARE_PCT", "est": "DOCTOR_EST_INR"}, "gold": {"key": "GOLD_PAIRS_PER_CARD", "est": "GOLD_PAIR_EST_INR"},
         "exam": {"key": None, "est": "EXAM_CALL_EST_INR"}, "explore": {"key": "EXPLORE_ROUNDS_WEEK", "est": "PREMISE_BENCH_EST_INR"},
         "story": {"key": "STORY_AHEAD_N", "est": "STORY_AHEAD_EST_INR"}}      # in value order; story (24 Dec 2026): the Shorts written ahead (storyshort.write_ahead, the hourly job preprod.yml)

def on_credit_inr(ids, now=None):
    """The booked rupees of these films that a free Claude credit paid: their Claude rows of a day on which one of its lines was open."""
    ids = {str(i) for i in ids if i}; L = lines(now) if ids else []
    return sum(_f(r.get("inr")) for r in _cost_rows() if r.get("provider") == "anthropic" and r.get("basis") != "summary" and str(r.get("episode_id") or "").split("|")[0] in ids and any(_in(l, _rday(r)) for l in L)) if L else 0.0

def not_this_month_inr(ids, now=None):
    """The booked rupees of these films that are not this month's money: what an earlier month paid, and the Claude rows of a day on which a line of the free credit was open."""
    ids = {str(i) for i in ids if i}; L = lines(now) if ids else []; first = (now or now_utc()).strftime("%Y-%m-01")
    return sum(_f(r.get("inr")) for r in _cost_rows() if r.get("basis") != "summary" and str(r.get("episode_id") or "").split("|")[0] in ids
               and ("" < _rday(r) < first or r.get("provider") == "anthropic" and any(_in(l, _rday(r)) for l in L))) if ids else 0.0

def is_wide(r): return str(r.get("episode_id") or "").startswith(WIDE_PREFIX)

def wide_id(lane, now, n=0): return f"{WIDE_PREFIX}-{lane}-{now:%Y%m%d}-{n}"

def _lines(now=None):
    """V4b's lines (finance.lines: every line, open or ended) with their meter (finance.line_state), the oldest expiry first."""
    now = now or now_utc(); key = lambda l: (str(l["from"])[:10], str(l["until"])[:10]); st = {key(l): l for l in line_state(now)}
    return sorted((dict(l, spent_inr=_f(st.get(key(l), {}).get("spent_inr")), left_inr=_f(st.get(key(l), {}).get("left_inr"))) for l in lines(now)), key=lambda l: str(l["until"])[:10])

def _day_of(r): return _rday(r)

def _in(line, day):
    a, b, d = _day(line["from"]), _day(line["until"]), _day(day)
    return bool(a and b and d and a <= d <= b)

def _open_lines(now):
    today = now.strftime("%Y-%m-%d"); return [l for l in _lines(now) if _in(l, today)]

def _wide_held():
    try: d = json.loads(S("CREDIT_WIDE_COVERED") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def _failed():
    try: d = json.loads(S("CREDIT_WIDE_FAILED") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def _paused(now=None):
    """Help desk 3 audit F2 (19 Dec 2026): his pause, read as manage.paused reads it (PAUSED, or PAUSED_UNTIL still ahead) - the credit lanes spend nothing while it holds."""
    if S("PAUSED", bool): return True
    pu = parse_iso(S("PAUSED_UNTIL"))
    return bool(pu and pu > (now or now_utc()))

def lane_of(episode): return (str(episode or "").split("-") + ["", ""])[1]      # of an id made by wide_id

def wide_why(now=None, lane=""):
    """"" when the wide lanes are open, else the FIRST failing condition: the CEO off, his pause (F2), the switch off, no credit line open, his true zero not confirmed.
    lane "story" alone is not stopped by his pause (GAP A row 1, 24 Dec 2026, STORY_AHEAD_IN_PAUSE_ON): a credit line always ends, in a pause too; every other condition holds for it."""
    now = now or now_utc()
    if not on(): return "the CEO is off"
    if _paused(now) and not (lane == "story" and S("STORY_AHEAD_IN_PAUSE_ON", bool)): return "the pipeline is paused"
    if not S("CREDIT_WIDE_ON", bool): return "CREDIT_WIDE_ON is FALSE"
    if not _open_lines(now): return "no credit line is open"
    if not S("CREDIT_TRUE_ZERO_OK", bool): return "your true zero is not confirmed (CREDIT_TRUE_ZERO_OK)"
    return ""

def wide_open(now=None, lane=""): return not wide_why(now, lane)

def ahead_in_pause(now=None):
    """May the hourly job write stories ahead though the pipeline is paused: on the credit alone, and never while our channel is shut."""
    return S("STORY_AHEAD_IN_PAUSE_ON", bool) and not S("CHANNEL_SHUT_AT") and wide_open(now, "story")

def boost_wide(key, now=None):
    """The cell's value while the wide lanes are open, else 0 (the reader closes a lane on the line's end, as `boost` does for V4)."""
    if not wide_open(now): return 0
    try: return max(0, S(key, int))
    except Exception as e:
        log(f"finance: the wide boost {key} was not read: {scrub(e)[:120]}", "WARN"); return 0

def wide_rows(now, line=None):
    """The Cost_Log rows of the wide lanes (provider anthropic, not a summary, id starts CRD) dated inside ANY line - open or ended - or inside `line` only:
    a row stays covered after its line ends or the door closes."""
    lns = [line] if line else _lines(now)
    return [r for r in _cost_rows() if r.get("provider") == "anthropic" and r.get("basis") != "summary" and is_wide(r)
            and any(_in(l, _rday(r)) for l in lns)]

def _days(line, now):
    """(whole days elapsed since the line's `from`, whole days left to its `until`)."""
    today = now.date()
    return (today - _day(line["from"])).days, max(0, (_day(line["until"]) - today).days)

FLOOR_FREE_D = 30      # GAP A row 1: on a line that ends within so many days the stories written ahead are not held back by the floor: what is kept back there lapses with it
def wide_room(now=None, lane=""):
    """Rupees the wide lanes may still use on the open line with the OLDEST expiry: what would lapse - the line's left less the floor less the pace of
    the rest (the line's spend without the wide rows, per elapsed day, for the days left); 0.0 unless the lanes are open; never below 0."""
    now = now or now_utc()
    if not wide_open(now, lane): return 0.0
    line = _open_lines(now)[0]; elapsed, days_left = _days(line, now)
    base_day = max(0.0, _f(line["spent_inr"]) - _rows_now_inr(wide_rows(now, line))) / elapsed if elapsed > 0 else 0.0
    room = line["left_inr"] - (0.0 if lane == "story" and days_left <= FLOOR_FREE_D else S("CREDIT_FLOOR_INR", float)) - base_day * days_left
    return round(max(0.0, room), 2)

def wide_day(now=None, lane=""):
    """A day's share of the room: the room over the days left less V4b's sweep window (at least 1) - the whole room inside the sweep window."""
    now = now or now_utc(); room = wide_room(now, lane)
    if room <= 0: return 0.0
    days_left = _days(_open_lines(now)[0], now)[1]
    return round(room / max(1.0, days_left - S("CREDIT_SWEEP_H", float) / 24), 2)

def wide_cover(now=None):
    """What the credit's wide lanes paid of THIS month, never his money: 0.0 unless `on()`, else the LARGER of the month's held figure (CREDIT_WIDE_COVERED,
    written by `watch`, never lowered) and the meter (the wide rows inside a line). NOT a function of CREDIT_TRUE_ZERO_OK: a row the door let be written
    stays covered when he tops up honestly; a row dated outside every line counts against his cap in full; the held figure keeps what the credit did pay
    when he replaces an ended line mid-month."""
    if not on(): return 0.0
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    meter = sum(_f(r.get("inr")) for r in wide_rows(now) if str(r.get("ts") or "")[:7] == mk)
    return max(_f(_wide_held().get(mk)), meter)

def wide_run(lane, est_inr, fn, now=None):
    """The ONE way a lane spends: ("closed", why) | ("failed", words) when it failed today | ("no room", ..) above what is left of the day's share |
    ("quota", ..) at the day's call count (read BEFORE a job starts: one job may pass it by its own calls, no further job starts that day) | else
    fn() inside try -> ("ran", result) or ("failed", words); a failed lane is not tried again the same day (CREDIT_WIDE_FAILED {lane: day})."""
    now = now or now_utc(); forget(); why = wide_why(now, lane); day = now.strftime("%Y-%m-%d")
    if why: return "closed", why
    if _failed().get(lane) == day: return "failed", f"{lane} failed earlier today and is not tried again until tomorrow"
    today = [r for r in wide_rows(now) if _day_of(r) == day]
    left = wide_day(now, lane) - _rows_now_inr(today)
    if est_inr > left: return "no room", f"{lane} needs Rs {est_inr:.0f} and the day's share has Rs {max(0.0, left):.0f} left"
    if len(today) >= S("CREDIT_WIDE_CALLS_DAY", int): return "quota", f"{len(today)} wide calls today - the day's quota is reached"
    try: return "ran", fn()
    except Exception as e:
        f = _failed(); f[lane] = day; set_setting("CREDIT_WIDE_FAILED", json.dumps(f, sort_keys=True))
        log(f"finance: the wide lane {lane} failed and is shut until tomorrow: {scrub(e)[:200]}", "WARN")          # design step 4 item 6: one log line
        return "failed", scrub(e)[:200]

def wide_count(lane, now=None):
    """The month's count of one lane's paid calls at the keys' present values (the cost model's `n`). The gold pairs and the exam read the pairs of
    org/exam.py (V4c step 3): the pairs still to seed, and two calls a live pair a round, rounds as often as EXAM_EVERY_D in the days the line has left."""
    from whatifs import governor as G
    now = now or now_utc()
    if lane == "doctor": return G.episodes_left_this_month(now) * max(0, min(100, S("DOCTOR_SHARE_PCT", int))) / 100.0
    if lane == "explore":
        last = calendar.monthrange(now.year, now.month)[1]; return max(0, S("EXPLORE_ROUNDS_WEEK", int)) * (last - now.day + 1) / 7.0
    if lane == "story":
        from whatifs import storyshort as ST
        return float(max(0, ST._room())) if ST.on() else 0.0
    from whatifs.org import exam as EX
    if lane == "gold": return float(EX.to_seed(now))
    if lane == "exam":
        op = _open_lines(now); left = _days(op[0], now)[1] if op else 0
        return 2.0 * (EX.live_pairs(now) + EX.to_seed(now)) * (1 + left // max(1, S("EXAM_EVERY_D", int)))
    return 0.0

def daily_wide(now=None):
    """v12 V4c step 5 (from `watch`): the exam round (EXAM.daily: the gold pairs and the exams), then the day's exploration rounds - EXPLORE_ROUNDS_WEEK / 7 a day,
    the fraction carried in the dated cell EXPLORE_CARRY so that 2 a week is 2 a week. Every call goes through wide_run: its gates, quota and keys hold."""
    now = now or now_utc()
    if not on(): return {"exam": "off", "explore": "off"}
    from whatifs.org import exam as EX
    out = {"exam": EX.daily(now), "explore": "off"}; rate = max(0, S("EXPLORE_ROUNDS_WEEK", int))
    if rate <= 0: return out
    day = now.strftime("%Y-%m-%d")
    try: c = json.loads(S("EXPLORE_CARRY") or "{}")
    except (TypeError, ValueError): c = {}
    c = c if isinstance(c, dict) else {}
    if c.get("day") == day: out["explore"] = "done today"; return out
    from whatifs import premise as PRM
    total = _f(c.get("carry")) + rate / 7.0; got = []; ran = 0
    for _ in range(int(total + 1e-9)):
        r = PRM.explore_bench(now); got.append(r)
        if "closed" in r: break
        ran += 1
    set_setting("EXPLORE_CARRY", json.dumps({"day": day, "carry": min(total - ran, 2.0)}))
    out["explore"] = got[-1] if got else "carried"
    return out

# ---------------------------------------------------------------- v12 V4c step 14: the savings ledger, value per rupee (item 157 (1), (7); item 151 (3))
# What was saved is measured against FULL PRICE and said monthly; a function that cost money for 28 days and changed nothing is halved (its cadence, by ticket), never a protected one.
# FUNCTIONS: name -> (Cost_Log roles, cadence cell or "", how, floor). A function with no cadence cell is listed and reported, never halved.
FUNCTIONS = {"research": (("rnd_research",), "RESEARCH_PER_WEEK", "count", 1), "the Board": (("board_gemini", "board_claude"), "", "", 0), "the brief": (("brief",), "", "", 0),
             "technique intake": (("technique_intake",), "", "", 0), "the pre-mortem": (("premortem",), "", "", 0), "the auditor": (("auditor",), "AUDIT_EVERY_M", "interval", 2),
             "the feature watch": (("features",), "FEATURES_EVERY_D", "interval", 14), "the exams": ((f"{WIDE_PREFIX}-exam-",), "EXAM_EVERY_D", "interval", 60)}      # RR-2C F6: an exam's calls carry the jury's roles; its Cost_Log rows are known by their lane id (wide_id("exam", ...))
PROTECTED_FUNCTIONS = {"the core's checks and screen": ("core_screen", "core_pin"), "the quality gates": ("gate", "qc"), "the policy watch": ("policy",),
                       "the drift watch": ("drift",), "the alarms": ("alarm",), "his chat": ("owner_chat", "owner_chat_deep", "owner_chat_cheap")}
_RULES = {"research": ("RESEARCH",), "the auditor": ("AUDIT",), "the pre-mortem": ("PREMORTEM",), "the Board": ("BOARD",), "the exams": ("EXAM",)}

def under_estimate(rows=None):
    """Greenlight's sum (moved here from manage.money_check): (rupees the last six videos came in under their AI estimate, how many rows)."""
    sm = [r for r in (rows if rows is not None else store().rows("Cost_Log")) if r.get("item") == "ai_per_video_summary"][-6:]
    return sum(max(0.0, _f(r.get("est_inr")) - _f(r.get("measured_inr"))) for r in sm), len(sm)

def savings(now=None):
    """Rupees of the calendar month by source, each against FULL PRICE: batch, cache, under_estimate, cheaper_model, credit_used. `gate_stopped` is ABSENT (a gate's hold
    before the pictures is not countable from the tabs as built: the line says 'not measured'). A report: nothing is spent by it."""
    now = now or now_utc(); mk = now.strftime("%Y-%m"); st = store(); rows = [r for r in st.rows("Cost_Log") if str(r.get("ts") or "").startswith(mk) and r.get("basis") != "summary"]
    disc = S("PRICE_BATCH_DISCOUNT", float); k = (1.0 / disc - 1.0) if 0 < disc < 1 else 0.0
    batch = sum(_f(r.get("inr")) for r in rows if r.get("basis") == "measured_batch") * k
    cache = sum(_f(r.get("usd_saved")) for r in st.rows("Cache_Stats") if str(r.get("updated") or "").startswith(mk)) * S("USD_INR", float)
    under = under_estimate([r for r in st.rows("Cost_Log") if str(r.get("ts") or "").startswith(mk)])[0]
    cheaper = 0.0
    for r in st.rows("Decisions"):
        if r.get("rule") == "SAVING" and r.get("state") == "verified" and str(r.get("ts") or "").startswith(mk):
            try: cheaper += _f((json.loads(r.get("numbers") or "{}") or {}).get("saved_inr"))
            except (TypeError, ValueError): pass
    return {"batch": round(batch, 2), "cache": round(cache, 2), "under_estimate": round(under, 2), "cheaper_model": round(cheaper, 2),
            "credit_used": round(cover(now) + wide_cover(now), 2)}

def savings_line(now=None):
    sv = savings(now); words = {"batch": "batch prices", "cache": "the prompt cache", "under_estimate": "videos under their estimate", "cheaper_model": "cheaper models", "credit_used": "the credit"}
    return ("Saved against full price this month: Rs " + f"{sum(sv.values()):,.0f} (" + ", ".join(f"{words[k]} Rs {v:,.0f}" for k, v in sv.items()) + "); stopped by a gate before the pictures: not measured.")

def _source_is(r, name, roles):
    try: src = str((json.loads(r.get("numbers") or "{}") or {}).get("source") or "")
    except (TypeError, ValueError): src = ""
    return src in (name,) + tuple(roles) or str(r.get("rule") or "") in _RULES.get(name, ())

def value(now=None):
    """Monthly value per rupee: for each function its 28-day cost (Cost_Log by role) and what it CHANGED (verified changes and kept promises whose source is that
    function). A protected function is passed by; cost above 0 and nothing changed -> verdict 'halved' with the new value of its cadence cell, never past its floor."""
    now = now or now_utc(); since = iso(now - dt.timedelta(days=28)); st = store(); out = {}
    rows = [r for r in st.rows("Cost_Log") if r.get("basis") != "summary" and str(r.get("ts") or "") >= since]
    dec = [r for r in st.rows("Decisions") if r.get("state") in ("kept", "verified") and str(r.get("ts") or "") >= since]
    for name in list(FUNCTIONS) + [n for n in PROTECTED_FUNCTIONS if n not in FUNCTIONS]:
        roles = FUNCTIONS[name][0] if name in FUNCTIONS else PROTECTED_FUNCTIONS[name]
        row = {"cost_inr": round(sum(_f(r.get("inr")) for r in rows if str(r.get("role") or "") in roles or str(r.get("episode_id") or "").startswith(tuple(x for x in roles if x.endswith("-")))), 2), "changes": sum(1 for r in dec if _source_is(r, name, roles)), "verdict": "kept"}
        if name in PROTECTED_FUNCTIONS: out[name] = dict(row, verdict="protected"); continue
        _, cell, how, floor = FUNCTIONS[name]
        if cell and row["cost_inr"] > 0 and row["changes"] == 0:
            cur = int(_f(S(cell)))
            new = max(floor, cur // 2) if how == "count" else min(floor, cur * 2)
            if (new < cur) if how == "count" else (new > cur): row = dict(row, verdict="halved", cell=cell, old=cur, new=new)
        out[name] = row
    return out

def halve(now=None, st=None):
    """ONE ticket memo from D11 per function value() halves (class B on D11's own cadence levers; RESEARCH_PER_WEEK is D2's: class A to D2); none while one is in flight."""
    from whatifs.org import levers as LV, memos as MEM
    now = now or now_utc(); st = st or store(); out = []
    for name, v in value(now).items():
        if v["verdict"] != "halved": continue
        if any(str((m.get("body") or {}).get("target")) == v["cell"] for m in MEM.find(st, type="ticket")): continue
        cls = "A" if v["cell"] == "RESEARCH_PER_WEEK" else "B"
        out.append({"type": "ticket", "from_dept": "D11", "to_depts": [LV.owner_of(v["cell"])], "subject": f"Finance: {name} cost Rs {v['cost_inr']:.0f} in 28 days and changed nothing; {v['cell']} {v['old']} -> {v['new']}"[:200],
                    "body": {"lever_class": cls, "target": v["cell"], "value": v["new"], "acceptance_test": f"the next review finds: {v['cell']} = {v['new']} and {name} still reports its changes"[:400],
                             "rollback": f"{v['cell']} back to {v['old']}", "decision_ref": f"VALUE-{v['cell']}-{now:%Y%m}"},
                    "dedupe_key": f"value|{v['cell']}|{now:%Y%m}", "done_when": f"the engine verified {v['cell']} = {v['new']} or took it back"})
    return out

def value_line(now=None):
    """The month's brief: each function, its cost, its changes, kept / halved / protected."""
    return "; ".join(f"{n}: Rs {v['cost_inr']:.0f}, {v['changes']} change(s), {v['verdict']}" for n, v in value(now).items())


def _safe(fn, now):
    """CR-2C: a reporting line never costs Finance its whole output."""
    try: return fn(now)
    except Exception as e: log(f"finance: {fn.__name__} skipped: {scrub(e)[:120]}", "WARN"); return "not measured"


# ---------------------------------------------------------------- v12 V4c step 15: THE RECHARGE ADVICE, THE EXPIRY LINE, THE SAVINGS HUNT (item 157 (3)-(6))
JUDGE_ROLES = ("jury_claude", "premise_judge")                       # the `judge` roles of exam.CARDS (a test pins the two against exam.CARDS); only these may be hunted for a cheaper chain (K2)
HUNT_DIRECT_ROLES = ("premortem", "auditor", "features")             # the roles that run only in the daily learning job, where nobody waits (R4-34, R4-35: no log is widened)
CLAUDE_LADDER = ("fable", "opus", "sonnet", "haiku")                 # the Claude chains of models.CHAINS from dearest to cheapest: the "next cheaper Claude chain" is the next name

def _burn_usd_day(prov):
    """USD a day the provider has burned since its first Cost_Log row (the same measure governor.runway_days divides by); 0.0 with no row."""
    from whatifs import governor as G
    rows = [r for r in store().rows("Cost_Log") if r.get("provider") == prov]
    if not rows: return 0.0
    first = min(str(r["ts"]) for r in rows)
    try: days = max(1.0, (now_utc() - dt.datetime.strptime(first, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days or 1)
    except ValueError: days = 30.0
    return G.lifetime_spend_usd(prov) / days

def _providers():
    """[{provider, balance_usd, runway_days, word}] of every provider that has a balance or a line (fal, anthropic, gemini). runway_days None = no spend to
    measure by; word = his page's own (dash.balance_word)."""
    from whatifs import governor as G, dash as D, manage as MG
    out = []
    for prov in ("fal", "anthropic"):
        try: bal = G._balance(prov); days = G.runway_days(prov)
        except Exception as e: log(f"finance: the advice could not read {prov}: {scrub(e)[:100]}", "WARN"); out.append({"provider": prov, "balance_usd": 0.0, "runway_days": None, "unread": True}); continue
        if bal is None: out.append({"provider": prov, "balance_usd": None, "runway_days": None, "untold": True}); continue      # REVIEW1 A2: no recharge told - never a balance from a shipped default
        days = None if days >= 999 else float(days)
        out.append({"provider": prov, "balance_usd": round(bal, 2), "runway_days": days, "burn_usd_day": _burn_usd_day(prov), "word": D.balance_word(bal, days)})
    try: left = G.gemini_left_usd()
    except Exception as e: left = None; log(f"finance: the advice could not read gemini: {scrub(e)[:100]}", "WARN")
    if left is not None:
        days = MG._pace_days("google", left)                   # MONEY SCREEN C2: measured like the page's row (it said "no spend to measure by yet")
        out.append({"provider": "gemini", "balance_usd": round(float(left), 2), "runway_days": days, "burn_usd_day": _burn_usd_day("google"), "word": D.google_word(left, days)})
    return out

def advice(now=None, fuel=False):
    """The monthly recharge advice (item 157 (3)): each provider's balance, runway and expiry; the month's cost per 1,000 engaged views; next month's plan; ONE suggested top-up
    and what it buys. "" when this month's advice is told (K1) - once more for a breakout that needs fuel, never a third. It never names auto-reload (item 121) and promises nothing."""
    import re, math
    from whatifs import governor as G
    from whatifs.org import strategy as STR
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    if fuel and str(S("ADVICE_BREAKOUT_MONTH") or "") == mk: fuel = False                   # the second advice of the month is told: never a third
    if str(S("ADVICE_MONTH") or "") == mk and not fuel: return ""
    rate = S("USD_INR", float) or 117.0; lns = line_state(now); near = min((l["until"] for l in lns), default="")
    parts = []; pick = None
    for p in _providers():
        if p.get("unread"): parts.append(f"{p['provider']}: the balance could not be read today"); continue
        if p.get("untold"):
            from whatifs.dash import FUND_WORDS
            parts.append(f"{p['provider']}: not counted yet (after a recharge, tap I have recharged on your dashboard and {FUND_WORDS.format(whose='its')})"); continue
        run = "no spend to measure by yet" if p["runway_days"] is None else ("empty now" if p["runway_days"] <= 0 or p["balance_usd"] <= 0 else f"about {p['runway_days']:.0f} days")
        exp = f", the credit line ends {near}" if p["provider"] == "anthropic" and near else ""
        parts.append(f"{p['provider']}: Rs {p['balance_usd'] * rate:,.0f} left, runway {run}{', runs low' if p.get('word') == 'LOW' else ''}{exp}")
        if p["runway_days"] is not None and (pick is None or p["runway_days"] < pick["runway_days"]): pick = p
    if not parts: return ""
    try: m = re.search(r"cost per 1,000 engaged views (unknown|Rs [\d,\.]+)", STR.company_line(now)); per_k = m.group(1) if m else "unknown"
    except Exception as e: per_k = "unknown"; log(f"finance: the advice's cost per 1,000 views was not read: {scrub(e)[:100]}", "WARN")
    try: plan = "; ".join([STR.plain(k, S(k), v.get("target")) for k, v in STR.targets(now).items() if str(v.get("target")) != str(S(k))][:4]) or "the targets in force are unchanged"      # REVIEW1 A8: in words, only what moves
    except Exception as e: plan = "the targets in force are unchanged"; log(f"finance: the advice's plan was not read: {scrub(e)[:100]}", "WARN")
    text = "Recharge advice for the month - " + "; ".join(parts) + f". Cost per 1,000 engaged views {per_k}. Next month's plan: {plan}. "
    if pick:
        per_month = (pick["balance_usd"] / pick["runway_days"] if pick["runway_days"] > 0 and pick["balance_usd"] > 0 else pick.get("burn_usd_day", 0.0)) * 30 * rate; top = max(500, int(math.ceil(per_month / 500.0)) * 500)
        text += f"Suggested top-up: {pick['provider']} Rs {top:,.0f}, which is {int(top // max(1.0, G.full_episode_inr()))} long videos or {int(top // max(1.0, G.short_inr()))} Shorts at today's estimates. "
    else: text += "No provider is running down: no top-up is suggested. "
    return text + "An aim, not a promise."

def expiring(now=None):
    """[{text, dedupe_key}] of each credit line that ends within EXPIRY_WARN_DAYS with `will_lapse_inr` above 0 - one line a week (the key holds the line and the ISO week).
    The nearest-expiry credit is spent first by V4b's oldest-expiry-first: not typed again."""
    now = now or now_utc(); today = now.date(); iw = now.isocalendar(); warn = S("EXPIRY_WARN_DAYS", int) or 14; out = []
    for l in line_state(now):
        try: end = dt.date.fromisoformat(l["until"])
        except ValueError: continue
        if 0 <= (end - today).days <= warn and l["will_lapse_inr"] > 0:
            out.append({"text": f"Claude credit of Rs {l['amount_inr']:,.0f} ends on {end:%d %b %Y}: Rs {l['will_lapse_inr']:,.0f} of it has no planned use.",
                        "dedupe_key": f"expiry|{l['from']}|{l['until']}|{iw[0]}-W{iw[1]:02d}"})
    return out

def _breakout_short(now=None):
    """The breakout pocket is short this month (item 157 (3), "once more for a breakout"): a breakout order spent this month and the pocket left is under one long video's estimate."""
    from whatifs import governor as G
    try: return G.breakout_spend_inr() > 0 and G.breakout_fund_left_inr() < G.full_episode_inr()
    except Exception as e: log(f"finance: the breakout pocket was not read: {scrub(e)[:100]}", "WARN"); return False

def morning(now=None, fuel=False):
    """Writes the month's advice and the week's expiry lines as INFORM rows of the Money group (the 09:00 message's Money part lists them). -> the texts told."""
    from whatifs import notify as NT
    now = now or now_utc(); mk = now.strftime("%Y-%m"); told = []
    if not S("RECHARGE_ADVICE_ON", bool): return told
    first = str(S("ADVICE_MONTH") or "") != mk; fuel = fuel or _breakout_short(now); text = advice(now, fuel)
    if text:
        NT.send("advice", text, tier="week", dedupe_key=f"advice|{mk}|{1 if first else 2}"); told.append(text)
        set_setting("ADVICE_MONTH" if first else "ADVICE_BREAKOUT_MONTH", mk)
    from whatifs import governor as G, dash as D, manage as MG, steward as STW
    try: g_left = G.gemini_left_usd(); g_days = MG._pace_days("google", g_left)
    except Exception as e: g_left = g_days = None; log(f"finance: the Gemini line could not read the credit: {scrub(e)[:100]}", "WARN")
    if D.google_word(g_left, g_days) in ("LOW", "EMPTY"):              # MONEY SCREEN C2: the page's own word
        why = f"under ${S('GEMINI_LOW_USD', float):.2f}" if g_left < S("GEMINI_LOW_USD", float) else f"enough for about {g_days:.0f} days"
        iw = now.isocalendar(); g = f"Gemini: about ${g_left:.2f} of prepaid credit left ({why}). If it runs out: {STW.what_stops('google')} Top it up, then tap I have recharged on your dashboard and {D.FUND_WORDS.format(whose='its')} ({D.google_rupees()})."
        NT.send("advice", g, tier="week", dedupe_key=f"gemini_low|{iw[0]}-W{iw[1]:02d}"); told.append(g)
    for e in expiring(now):
        NT.send("credit_expiry", e["text"], tier="week", dedupe_key=e["dedupe_key"]); told.append(e["text"])
    return told

def _top_lines(now, st):
    """The five largest cost lines of the month: [((role, item), inr)] - sums of Cost_Log by role (the stage) and item."""
    mk = now.strftime("%Y-%m"); sums = {}
    for r in st.rows("Cost_Log"):
        if r.get("basis") == "summary" or not str(r.get("ts") or "").startswith(mk): continue
        k = (str(r.get("role") or ""), str(r.get("item") or "")); sums[k] = sums.get(k, 0.0) + _f(r.get("inr"))
    return sorted(sums.items(), key=lambda x: (-x[1], x[0]))[:5]

def _cache_share(rows):
    """Percent of a role's input tokens read from the cache; None for a role that sends no cache breakpoint (no stable prefix: nothing to measure)."""
    rd = sum(_f(r.get("cache_read_tok")) for r in rows); wr = sum(_f(r.get("cache_write_tok")) for r in rows); un = sum(_f(r.get("in_tok")) for r in rows)
    return None if rd + wr <= 0 else round(100.0 * rd / (rd + wr + un), 1)

def hunt_scan(now=None, st=None):
    """The hunt's numbers, read only (the auditor's facts hold them): per one of the five largest lines {role, item, inr, direct_n, direct_inr, cache_pct}. `direct` = this
    month's rows of a HUNT_DIRECT_ROLES role that are not "measured_batch" (nor "batch_unread": AF-L3r, a never-ended batch's worst case is paid at the batch discount) and whose day lies inside no credit line: they went direct at full price on his money."""
    now = now or now_utc(); st = st or store(); mk = now.strftime("%Y-%m"); L = lines(now); out = []
    rows = [r for r in st.rows("Cost_Log") if r.get("basis") != "summary" and str(r.get("ts") or "").startswith(mk)]
    for (role, item), inr in _top_lines(now, st):
        mine = [r for r in rows if str(r.get("role") or "") == role]
        direct = [r for r in mine if r.get("basis") not in ("measured_batch", "batch_unread") and not any(_in(l, _day_of(r)) for l in L)] if role in HUNT_DIRECT_ROLES else []
        out.append({"role": role, "item": item, "inr": round(inr, 2), "direct_n": len(direct), "direct_inr": round(sum(_f(r.get("inr")) for r in direct), 2), "cache_pct": _cache_share(mine)})
    return out

def _hunt_memo(what, role, kind, mk, to):
    return {"type": "problem_memo", "from_dept": "D11", "to_depts": [to, "C"], "subject": f"Savings hunt: {what}"[:200],
            "body": {"what_failed": what[:400], "where": f"Cost_Log:{role}", "attempt": 1, "error_class": "cost_overrun"},
            "evidence": [{"source": f"Cost_Log:{role}", "date": f"{mk}-01", "type": "own data"}], "dedupe_key": f"hunt|{kind}|{role}|{mk}",
            "done_when": "the next monthly hunt no longer finds it"}

def hunt(now=None, st=None):
    """The monthly savings hunt on the five largest cost lines, a CLOSED list of questions code answers alone: (a) a direct overhead call on his money -> a problem memo to D12;
    (b) a stable prefix read from the cache under HUNT_CACHE_MIN_PCT -> a problem memo to D12; (c) for a JUDGE role ONLY (K2) a cheaper Claude chain that the card's exam
    (100 live pairs, through wide_run) scores within EXAM_SWAP_MARGIN of the present chain -> ONE class C ticket. QUALITY NEVER PAYS FOR A SAVING. -> {memos, line, facts}."""
    from whatifs.org import memos as MEM, registry as REG, exam as EX
    from whatifs import models as M
    now = now or now_utc(); st = st or store(); mk = now.strftime("%Y-%m"); memos = []; said = []; done = set()
    to = "D12" if REG.takes("D12", "problem_memo") else "D8"; scan = hunt_scan(now, st)
    for f in scan:
        role = f["role"]
        if f["direct_n"] and ("direct", role) not in done:
            done.add(("direct", role)); memos.append(_hunt_memo(f"{role} made {f['direct_n']} call(s) direct at full price on his money, Rs {f['direct_inr']:,.0f} this month, outside every credit line", role, "direct", mk, to))
        if f["cache_pct"] is not None and f["cache_pct"] < S("HUNT_CACHE_MIN_PCT", float) and ("cache", role) not in done:
            done.add(("cache", role)); memos.append(_hunt_memo(f"{role} read {f['cache_pct']:g}% of its input from the cache (under {S('HUNT_CACHE_MIN_PCT', float):g}%)", role, "cache", mk, to))
        if role not in JUDGE_ROLES: continue
        card = next((c for c, d in EX.CARDS.items() if d["judge"] == role), None)
        if card is None or ("judge", card) in done: continue
        done.add(("judge", card)); live = len(EX._live(card, st))
        if live < 100: said.append(f"the {card} set is too small to compare chains: {live} of 100"); continue
        present_chain = M.route(role)[0]; i = CLAUDE_LADDER.index(present_chain) if present_chain in CLAUDE_LADDER else -1
        cand = CLAUDE_LADDER[i + 1] if 0 <= i < len(CLAUDE_LADDER) - 1 else ""
        if not cand: said.append(f"{role}: no cheaper Claude chain than {present_chain}"); continue
        present = next((r for r in reversed(EX._exams(card, st)) if not r.get("chain")), None)
        if present is None: said.append(f"{card}: the present chain has no exam yet"); continue
        res = next((r for r in reversed(EX._exams(card, st)) if r.get("chain") == cand and str(r.get("ts") or "").startswith(mk)), None)      # the month's exam of that chain is read, never run twice
        if res is None:
            kind, res = wide_run("exam", S("EXAM_CALL_EST_INR", float) * 2 * live, lambda c=card, ch=cand: EX.run(c, now, chain=ch), now)
            if kind != "ran": said.append(f"{card}: the chain exam did not run ({kind}: {res})"); continue
        try: ok = float(res.get("score_code_pct")) >= float(present.get("score_code_pct")) - S("EXAM_SWAP_MARGIN", float)
        except (TypeError, ValueError): ok = None
        said.append(f"{card}: {cand} scored {res.get('score_code_pct')} against {present.get('score_code_pct')} on {present_chain}" + (" - inside the margin" if ok else (" - not compared: a score is missing" if ok is None else " - outside the margin")))
        if ok:
            memos.append({"type": "ticket", "from_dept": "D11", "to_depts": ["D12"], "subject": f"Finance: {role} on the {cand} chain scored within {S('EXAM_SWAP_MARGIN', float):g} points of {present_chain}"[:200],
                          "body": {"lever_class": "C", "target": "MODEL_ROUTES", "value": {role: cand}, "acceptance_test": f"an arm with a holdout: {role} on {cand} scores within the margin on the {card} pairs"[:400],
                                   "rollback": f"MODEL_ROUTES without {role}", "decision_ref": f"HUNT-{card}-{mk.replace('-', '')}"},
                          "dedupe_key": f"hunt|judge|{card}|{mk}", "done_when": f"the engine verified {role} on {cand} or took it back"})
    return {"memos": memos, "line": "; ".join(said) or f"the savings hunt read {len(scan)} line(s) and opened {len(memos)} memo(s)", "facts": scan}
