"""His one tap "Set Rs 20,000 a month" (T27 of job 26, his items 795, 826-830): one card, one tap of his on the dashboard writes six cells, and after it no month's cap is above its figure. JOB 34A A1 (the desk, 19 Dec 2026; his item 830: "his ONE tap"): there is no second tap - the Claude credit's floor and month cover are written by this one tap while the credit's lane is open, and no cover is held out of a month's cap. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, functools, json
from whatifs.core import S, log, store, iso, month_entries, now_utc, parse_iso, set_setting, scrub

KIND = "budget_all"
CHOICE = "BUDGETALL 20000"
BUTTON = ("Set Rs 20,000/month", CHOICE)                # 19 characters: whole on WhatsApp's 20
ALL_IN = "13500"                                        # his Rs 20,000 less Rs 6,500 that stay his (item 830; Google AI Ultra was dropped, item 1414)
GH_MOST = {True: "250", False: "2000"}                  # help desk 3 ruling 8.3 (item 892): GitHub's month most follows the ONE visibility read - Rs 250 while the code is public (its standard machines cost nothing). Private: Rs 2,000 (24 Dec 2026, help desk 4: a full month of work was measured at about Rs 980, at worst 1,930; it was 2,790 from an older estimate)
GH_WAS = ("2790",)                                      # what his tap wrote for a private code before: a set of its own hand too, so the cells move on by themselves


def _private_most(now=None):
    """GitHub's most in the running month while the code is private: the whole figure, in the month it turned private (REPO_PRIVATE_FROM) only for the days from then on; the other days cost what a public month does."""
    import calendar
    now = now or _clock(); d = str(S("REPO_PRIVATE_FROM") or "")
    if d[:7] != now.strftime("%Y-%m") or not d[8:10].isdigit(): return int(GH_MOST[False])
    n = calendar.monthrange(now.year, now.month)[1]; return _share(n - int(d[8:10]) + 1, n)

def _share(days, n): a, b = int(GH_MOST[True]), int(GH_MOST[False]); return -(-(a * n + (b - a) * days) // (10 * n)) * 10      # up to the next ten rupees

def cells(public="read", now=None):
    """The five cells the tap writes (DUET/JOB26/TAP_FIGURES.md section 1: constants, never computed from spend). Ruling 8.3: GitHub's most follows
    machine_time.repo_public (read once a run; None = unread counts as private) and the cap cells are Rs 13,500 less it: public 250 / 13,250,
    private 2,000 / 11,500, in the month of the flip only for its private days (_private_most). 26 Dec: with the drawing on Modal (stagejob.where) no minute of GitHub is counted for it: a private month is 250 / 13,250 too."""
    if public == "read":
        from whatifs import machine_time as MT
        public = MT.repo_public()
    from whatifs import governor as G, stagejob as SJ
    gh = GH_MOST[True] if public is True or (G.long_first() and SJ.where(public) == "modal") else str(_private_most(now)); cap = str(int(ALL_IN) - int(gh))
    return (("BUDGET_ALL_IN_INR", ALL_IN), ("GITHUB_MONTH_MOST_INR", gh), ("BUDGET_FLOOR_INR", cap), ("BUDGET_CEILING_INR", cap), ("ELEVEN_MONTH_USD", "20"))
OVERRIDES = {"2026-12": "15203"}                        # the month the tap names stands at its own figure (the other keys of the cell are his and kept). JOB 34A A1: December = Rs 20,000 less GitHub's December most at Rs 117 (USD 41 x 117 = Rs 4,797), no cover held out (it was 13,140)
DROPPED = ("2027-01",)                                  # JOB 34A A1: no January entry - the tap takes the push's own January figure out, so January reads the cells like every later month (it was 8,340)
TOTAL = 20000                                           # his Rs 20,000 a month for everything (his item 830)
OWNER_MOST, NAMED_FROM = 15000, "2027-01"               # a month he names himself in MONTH_CAP_OVERRIDES (from that month on) may hold AI, services and GitHub up to so much; no entry = ALL_IN
def named_most(mk):
    """The most his entry of month `mk` may make the AI-and-services cap: OWNER_MOST (never past TOTAL less a plan he buys) less that month's GitHub most."""
    return min(OWNER_MOST, TOTAL - own_plans(mk)) - _github_most(mk)
def part(mk):
    """The pipeline's real part of month `mk`, GitHub's machines included: ALL_IN, or more in a month he named higher. A month the tap names has the whole TOTAL."""
    if mk in OVERRIDES: return TOTAL - own_plans(mk)
    from whatifs import governor as G
    ov = G.month_override_inr(mk)
    if ov is None or mk < NAMED_FROM: return int(ALL_IN)
    return max(int(ALL_IN), int(round(min(ov, named_most(mk)))) + _github_most(mk))
def mine_line(mk): return f"Rs {int(ALL_IN) if mk in OVERRIDES else part(mk):,} of your Rs {TOTAL:,} are the pipeline's; the rest is yours."      # item 1414: Google AI Ultra is dropped, its Rs 6,500 are his to place, never the pipeline's
def _text(head):
    """The card's words: every part of his Rs 20,000, the month the tap names first, then every month from January (his item 1014)."""
    c = dict(cells()); gh = int(c["GITHUB_MONTH_MOST_INR"]); mk = _clock().strftime("%Y-%m")
    dec = "".join(f" {_month_name(m)}: AI and services Rs {int(v):,}, GitHub's machines at most Rs {TOTAL - int(v):,}." for m, v in OVERRIDES.items() if m >= mk)
    if mk >= NAMED_FROM and part(mk) > int(ALL_IN): dec += f" {_month_name(mk)}, as you named it: AI and services Rs {part(mk) - _github_most(mk):,}."
    return (f"{head}.{dec} {'From January' if dec else 'Every month'}: AI and services Rs {int(c['BUDGET_FLOOR_INR']):,}, GitHub's machines at most Rs {gh:,}. "
            f"{mine_line(mk)}")

def card_text(): return _text(f"Set Rs {TOTAL:,} a month for everything")              # help desk 3 (07:29 UTC 19 Dec): the words follow the cells
def done_text(): return _text(f"Rs {TOTAL:,} a month for everything is set")
CREDIT_FLOOR = "990"                                    # USD 10 (it was 2,970; his item 837: he reported the credit pays; item 811): written by the one tap while the Claude lane is open
CREDIT_LANE_END = "2027-01-10"                          # the USD 200 line's last day: a tap after it leaves the credit's two cells as they are
CREDIT_CELLS = ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR")


def done():
    """His tap's stamp exists."""
    return bool(str(S("BUDGET_ALL_TAP_AT") or "").strip())

def _parse(v):
    out = {}
    for part in month_entries(v):
        k, _, x = part.strip().partition("=")
        if k.strip(): out[k.strip()] = x.strip()
    return out

def _join(d): return ",".join(f"{k}={v}" for k, v in d.items())

def _overrides_after(cur):
    d = _parse(cur)
    for k, v in OVERRIDES.items(): d[k] = v
    for k in DROPPED:
        if not _names_higher(k, d.get(k)): d.pop(k, None)
    return _join(d)

def _names_higher(mk, v):
    """Is his entry a month he named higher than the standing part (never the push's figure)? The tap leaves such an entry alone."""
    try: return mk >= NAMED_FROM and float(v) > int(ALL_IN) - _github_most(mk)
    except (TypeError, ValueError): return False

def waits():
    """T28 of job 26: his Rs 20,000 card is open and not yet tapped."""
    if done(): return False
    return any(r.get("kind") == KIND and r.get("status") in ("OPEN", "QUEUED") for r in store().rows("Owner_Actions"))

# THE MONEY SCREEN (his item 1014, 22 Dec 2026): the ONE place that says his Rs 20,000, part by part. Every screen, card, alarm and weekly line takes its words here.
def _clock(now=None):
    """The month cap's own clock (governor's), so a month's name and its figures are never of two months."""
    from whatifs import governor as G
    return now or G.now_utc()

def _month_name(mk): return dt.date(int(mk[:4]), int(mk[5:7]), 1).strftime("%B")

def own_plans(mk):
    """The plan he buys himself in month `mk`, in rupees (OWN_PLANS_INR "YYYY-MM=INR": an entry stands from its month until a later one)."""
    out = 0
    for k, v in sorted(_parse(S("OWN_PLANS_INR")).items()):
        if k > mk: break
        try: out = max(0, int(round(float(v))))
        except ValueError: log(f"OWN_PLANS_INR: the entry of {k} is not a number - the one before it stands", "WARN")
    return out

def _github_most(mk):
    """The most GitHub's machines may cost in month `mk`: what the month the tap names leaves for them; else the cell - before his tap never less
    than the tap's own figure for the code as it is now (public or private)."""
    if mk in OVERRIDES: return TOTAL - int(OVERRIDES[mk]) - own_plans(mk)
    cell = int(round(max(0.0, S("GITHUB_MONTH_MOST_INR", float))))
    if done(): return cell
    from whatifs import machine_time as MT
    return max(cell, int(dict(cells(MT.repo_public()))["GITHUB_MONTH_MOST_INR"]))

def _read_at(at, now):
    from whatifs import notify as NT
    t = parse_iso(at)
    return f"read {NT.his_time(at)}" + (", more than a day ago" if t is None or (now - t).total_seconds() > 24 * 3600 else "")

def _ai_part(now):
    from whatifs import governor as G
    from whatifs.org import finance as FI
    own, everything, google = G.own_spend_inr(now), G.month_spend(), FI.google_cover(now); claude = everything - own - google
    paid = [f"{who} paid another Rs {x:,.0f}" for who, x in (("the Claude credit", claude), ("Google's credit", google)) if x >= 0.5]
    note = "This is your own money; " + " and ".join(paid) + "." if paid else "All of it your money." if everything >= 0.5 else "Nothing spent yet."
    return {"id": "ai", "label": "AI and services", "spent": int(round(own)), "most": int(round(G.cap_inr())), "note": note + " From the pipeline's own list of costs, with tax."}

def _github_part(now, mk):
    from whatifs import machine_time as MT
    c = MT.month_cost(now); most = _github_most(mk); fx = S("USD_INR", float) or 117.0; spent = None
    if not c["at"]: note = "Not counted yet."
    elif c["real"]:
        spent = int(round((c["usd"] + c["since"]) * fx)); more = c["since"] * fx
        note = f"GitHub's own bill, {_read_at(c['at'], now)}" + (f", with Rs {more:,.0f} more counted since." if more >= 0.5 else ".")
    else:
        inr = c["usd"] * fx; spent = int(round(min(inr, most)))
        note = ("Counted by the pipeline, not GitHub's own bill; " + ("at most this, GitHub stops there; " if inr > most else "") + _read_at(c["at"], now) + ".")
    if MT.repo_public() is True: note += " The code is public, so its standard machines cost nothing now."      # ruling 8.3: the run's ONE visibility read
    return {"id": "github", "label": "GitHub's machines", "spent": spent, "most": most, "note": note}

def _plan_part(mk):
    """A plan he typed himself into OWN_PLANS_INR; None when there is none, in this month or later."""
    x = own_plans(mk); later = next(((k, v) for k, v in sorted(_parse(S("OWN_PLANS_INR")).items()) if k > mk and v.strip("0. ")), None)
    if not x and not later: return None
    note = "A fixed price; you buy it yourself and the pipeline cannot see that bill." if x else f"Rs {float(later[1]):,.0f} a month from {_month_name(later[0])}; you buy it yourself."
    return {"id": "own", "label": "Your own plan", "spent": x, "most": x, "note": note, "show": "" if x else f"from {_month_name(later[0])}"}

def _yours(mk, free):
    """The part of the month's money nothing holds (`free`) that is his and not the pipeline's: all of it above the month's part, less a plan he buys himself (in a month the tap names the pipeline has the whole TOTAL)."""
    y = 0 if mk in OVERRIDES else TOTAL - part(mk) - own_plans(mk)
    return y if 0 < y <= free else 0

def month_parts(now=None):
    """The running month's whole Rs 20,000: {"month", "parts": [{"id", "label", "spent", "most", "note", "show"}], "spent", "most", "total", "over", "read",
    "tile"}. The parts' "most" add up to Rs 20,000 in every month and state: what no part holds is a part of its own ("rest": before his tap it waits
    for the tap); a month above it says by how much ("over"). Pure: it reads cells and rows, never the network. A figure not read is None, never 0."""
    from whatifs import notify as NT
    now = _clock(now); mk = now.strftime("%Y-%m")
    parts = [p for p in (_ai_part(now), _github_part(now, mk), _plan_part(mk)) if p]; most = sum(p["most"] for p in parts)
    yours = _yours(mk, TOTAL - most)
    if TOTAL - most - yours > 0:
        parts.append({"id": "rest", "label": "Not set for anything" if done() else "Waits for your tap", "spent": 0, "most": TOTAL - most - yours,
                      "note": "No part of the pipeline may use it." if done() else f"Not in use until you tap {BUTTON[0]}."})
    if yours: parts.append({"id": "yours", "label": "Yours", "spent": 0, "most": yours, "note": mine_line(mk), "show": "not the pipeline's"})
    for p in parts:                                       # the figure as a screen or a mail shows it
        p["show"] = p.get("show") or (f"Rs {p['most']:,}" if p["id"] == "rest" else f"Rs {p['spent']:,} of Rs {p['most']:,}" if p["spent"] is not None else f"at most Rs {p['most']:,}")
    spent = sum(p["spent"] or 0 for p in parts); unread = [p["label"] for p in parts if p["spent"] is None]
    return {"month": _month_name(mk), "parts": parts, "spent": spent, "most": max(TOTAL, most), "total": TOTAL, "over": max(0, most - TOTAL), "read": f"Read {NT.his_time(now)}.",
            "tile": f"In all Rs {spent:,} of your Rs {TOTAL:,}" + (f"; {unread[0]} not counted yet" if unread else "")}

def _told(fn):
    """A sentence added to a card or an alarm never stops it: when its figures cannot be read it is left out, and the log says so."""
    @functools.wraps(fn)
    def run(*a, **k):
        try: return fn(*a, **k)
        except Exception as e: log(f"the Rs {TOTAL:,} sentence {fn.__name__} was left out: {scrub(e)[:120]}", "WARN"); return ""
    return run

@_told
def month_tile(now=None):
    """The whole month in one short sentence: what is spent in all, of his Rs 20,000."""
    return month_parts(now)["tile"] + "."

@_told
def month_sum(now=None, ai=None):
    """One sentence: the parts of the running month's Rs 20,000 at their most (`ai`: another figure for AI and services - what a budget tap would set)."""
    now = _clock(now); mk = now.strftime("%Y-%m"); by = {p["id"]: p["most"] for p in month_parts(now)["parts"]}
    a = int(round(by["ai"] if ai is None else ai)); own = by.get("own", 0); rest = TOTAL - a - by["github"] - own; yours = _yours(mk, rest); rest -= yours
    return (f"Your Rs {TOTAL:,} for {_month_name(mk)}: AI and services Rs {a:,}, GitHub's machines at most Rs {by['github']:,}"
            + (f", your own plan Rs {own:,}" if own else "")
            + (f", {'not set for anything' if done() else 'kept for your Rs 20,000 tap'} Rs {rest:,}" if rest > 0 else "")
            + (f". That is Rs {-rest:,} above your Rs {TOTAL:,}." if rest < 0 else ".")
            + (f" {mine_line(mk)}" if yours else ""))

@_told
def most_line():
    """What a money line says when the month already holds the most the cells allow: his open card, or whose limit it is."""
    if waits(): return WAIT_LINE
    mk = _clock().strftime("%Y-%m")
    if done() and mk not in OVERRIDES and part(mk) > int(ALL_IN): return f"It is the Rs {part(mk):,} you named for {_month_name(mk)}, GitHub's machines included."
    return f"It is the most your Rs {TOTAL:,} a month leaves for AI and services." if done() else f"It is the most until your Rs {TOTAL:,} a month is set."

def month_lines(now=None):
    """The same as plain lines for a mail or a role: the whole first, then each part with what is spent, its most and its note."""
    p = month_parts(now)
    return ([f"{p['tile']} for {p['month']}. {p['read']}"]
            + [f"{x['label']}: {x['show']}. {x['note']}" for x in p["parts"]]
            + ([f"That is Rs {p['over']:,} above your Rs {TOTAL:,}."] if p["over"] else []))

WAIT_LINE = f"Your Rs {TOTAL:,} a month waits for one tap: {BUTTON[0]} on your dashboard."

def says_it():
    """The cells already hold what the tap would write."""
    if any(str(S(k) or "").strip() != v for k, v in cells()): return False
    ov = _parse(S("MONTH_CAP_OVERRIDES"))
    return all(ov.get(k) == v for k, v in OVERRIDES.items()) and not any(k in ov and not _names_higher(k, ov[k]) for k in DROPPED)

def limit(mk, ov):
    """The month's all-in limit on the cap, or None (no limit). Before his tap: his own override for that month (D-PRE: all-in, the fund inside it).
    After it: a month the tap names stands at its override; any other month at min(his override, cells_most_inr()), or cells_most_inr() - and P1
    (D-P1): min(his override, max(cells_most_inr(), what he tapped on the owed money card)). From NAMED_FROM his entry is a month he names himself: it counts
    above the standing part too, up to named_most(mk) and not one rupee above."""
    if not done(): return ov
    named = mk >= NAMED_FROM and ov is not None
    if named: ov = min(ov, named_most(mk))
    from whatifs import governor as G
    most = G.cells_most_inr()
    if mk in OVERRIDES: return most if ov is None else ov
    from whatifs import makeup as MU                    # P1 (D-P1): the limit yields to an override he tapped above it on the owed money card
    t = MU.tapped(mk); top = most if t is None else max(most, t)
    if mk >= NAMED_FROM: top = min(top, max(0, named_most(mk)))      # with a plan he buys, never past his whole (TOTAL), named or not
    return top if ov is None else ov if named else min(ov, top)


def fresh():
    """MONEY SCREEN: the card that still waits says today's words and figures (it was written once, on the day it was sent). Returns how many changed."""
    if done(): return 0
    st = store(); old = [r for r in st.rows("Owner_Actions") if r.get("kind") == KIND and r.get("status") in ("OPEN", "QUEUED") and str(r.get("text") or "") != card_text()]
    for r in old: st.update("Owner_Actions", "id", r["id"], {"text": card_text()})
    return len(old)

def card(now=None):
    """Once, from the daily learning job: the one card with the one tap. Never sent when the cells already say it; an open card closes by
    itself once they do. Returns the card's id, or ''."""
    from whatifs import notify as NT
    st = store(); now = now or now_utc()
    if says_it():
        for r in st.rows("Owner_Actions"):
            if r.get("kind") == KIND and r.get("status") in ("OPEN", "QUEUED"):
                st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(now), "channel": "self",
                                                           "answer": (NT.SELF_CLOSED + ": the cells already say Rs 20,000 a month")[:120]})
        return ""
    if done():
        follow(now); return ""
    if str(S("BUDGET_ALL_CARD_AT") or "").strip(): return ""
    aid = NT.send("budget_all", card_text(), [BUTTON], tier="now", default="nothing changes: the present caps stay", dedupe_key="budget_all|20000")
    set_setting("BUDGET_ALL_CARD_AT", iso(now))
    return aid


def _answer(row, choice):
    """His tap. Only the exact choice, only by the dashboard's road (dash.route answers with who="dash"); the six cells whole or not at all,
    the stamp last; then the money line is read again. JOB 34A A1: while the Claude credit's lane is open (and not past its last day) the same
    tap sets CREDIT_FLOOR_INR 990 and raises the lane's month cover to this month's covered part plus the credit's usable rest - never past the
    line's amount less the floor; with the lane closed both cells are left as they are."""
    from whatifs import notify as NT
    st = store(); aid = row.get("id")
    cur = next((r for r in st.rows("Owner_Actions") if r.get("id") == aid), row)
    def reopen(why):
        try: st.update("Owner_Actions", "id", aid, {"status": "OPEN", "answered_at": "", "answer": "", "channel": ""})
        except Exception as e: log(f"the Rs 20,000 card {aid} was not opened again: {scrub(e)[:120]}", "WARN")
        return NT.UNDONE + why
    if done(): return f"Rs {TOTAL:,} a month for everything was already set"
    if str(choice).strip() != CHOICE: return reopen("that is not the offered tap")
    if str(cur.get("channel") or "") != "dash": return reopen("this tap works only from your dashboard")
    tap = cells()
    keys = [k for k, _ in tap] + ["MONTH_CAP_OVERRIDES"]
    old = {k: S(k) for k in keys + list(CREDIT_CELLS)}
    want = dict(tap); want["MONTH_CAP_OVERRIDES"] = _overrides_after(old["MONTH_CAP_OVERRIDES"])
    wrote = []
    try:
        for k in keys:
            set_setting(k, want[k]); wrote.append(k)
        if _lane_open():
            from whatifs.org import finance as FI
            set_setting("CREDIT_FLOOR_INR", CREDIT_FLOOR); wrote.append("CREDIT_FLOOR_INR")
            FI.forget(); c = FI.credit(now_utc())
            most = max(0.0, c["amount_inr"] - float(CREDIT_FLOOR))
            cover = min(most, max(float(old["CREDIT_COVER_MONTH_MAX_INR"] or 0), c["covered_month"] + max(0.0, c["left_inr"] - float(CREDIT_FLOOR))))
            want["CREDIT_FLOOR_INR"] = CREDIT_FLOOR; want["CREDIT_COVER_MONTH_MAX_INR"] = str(int(round(cover)))
            set_setting("CREDIT_COVER_MONTH_MAX_INR", want["CREDIT_COVER_MONTH_MAX_INR"]); wrote.append("CREDIT_COVER_MONTH_MAX_INR")
        set_setting("BUDGET_ALL_TAP_AT", iso() + " 20000")
    except Exception as e:
        log(f"his Rs 20,000 tap was not written ({scrub(e)[:120]}) - the old cells go back", "WARN")
        for k in wrote:
            try: set_setting(k, str(old[k]))
            except Exception as x: log(f"DESK: the cell {k} was not put back after a failed Rs 20,000 tap ({scrub(x)[:100]}) - a second tap finishes it", "WARN")
        try:
            from whatifs.org import finance as FI
            FI.forget()
        except Exception as x: log(f"the credit's meter was not read again after a failed Rs 20,000 tap: {scrub(x)[:100]}", "WARN")
        return reopen("nothing changed - tap again")
    said = done_text()
    try: st.update("Owner_Actions", "id", aid, {"text": said})
    except Exception as e: log(f"the Rs 20,000 card's words were not updated: {scrub(e)[:100]}", "WARN")
    try:
        from whatifs import governor as G
        G._YMEMO.clear(); G.yield_tell()
    except Exception as e: log(f"what yields was not read again after his Rs 20,000 tap: {scrub(e)[:100]}", "WARN")
    log("his Rs 20,000 tap: " + json.dumps(want), public="his monthly budget tap is written: " + ", ".join(want))      # log audit of 23 Dec 2026: the public log names the cells, never a figure of his
    return said



def follow(now=None):
    """Ruling 8.3 ("by themselves"): after his tap GitHub's most and the two cap cells follow the run's ONE visibility read - only while the three
    hold one of the two sets the tap writes (a figure typed by hand is never moved; his Rs 13,500 is never moved). Returns the cells written."""
    if not done(): return ()
    want = dict(cells(now=now)); keys = ("GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR")
    cur = {k: str(S(k) or "").strip() for k in keys}
    if all(cur[k] == want[k] for k in keys): return ()
    gh = cur["GITHUB_MONTH_MOST_INR"]; own = {*GH_MOST.values(), *GH_WAS, *(str(_share(d, n)) for n in range(28, 32) for d in range(1, n + 1))}      # every figure code of ours ever wrote there
    if gh not in own or any(cur[k] != str(int(ALL_IN) - int(gh)) for k in keys[1:]):
        log(f"the cells do not hold a set his tap writes ({json.dumps(cur)}) - the visibility read moves nothing", "WARN", public="the cells do not hold a set his tap writes - the visibility read moves nothing"); return ()
    moved = tuple(k for k in keys if cur[k] != want[k])
    for k in moved: set_setting(k, want[k])
    log(f"the code's visibility moved GitHub's most to Rs {want['GITHUB_MONTH_MOST_INR']} and the cap cells to Rs {want['BUDGET_CEILING_INR']} (his Rs 20,000 unchanged)", public="the code's visibility moved " + ", ".join(moved))
    try:
        from whatifs import governor as G
        G._YMEMO.clear()
    except Exception as e: log(f"what yields was not read again after the visibility read: {scrub(e)[:100]}", "WARN")
    return moved


def _lane_open(now=None):
    """The Claude credit's lane is open today and its last day has not passed (JOB 34A A1: only then does the tap write the credit's two cells)."""
    from whatifs.org import finance as FI
    now = now or now_utc()
    if now.strftime("%Y-%m-%d") > CREDIT_LANE_END: return False
    try: return FI.lane(now) is not None
    except Exception as e:
        log(f"the Claude lane was not read for the Rs 20,000 tap: {scrub(e)[:120]}", "WARN"); return False


def register():
    from whatifs import notify as NT
    NT.register(KIND, on_answer=_answer)
