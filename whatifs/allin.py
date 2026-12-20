"""His one tap "Set Rs 20,000 a month" (T27 of job 26, his items 795, 826-830): one card, one tap of his on the dashboard writes six cells, and after it no month's cap is above its figure. JOB 34A A1 (the desk, 19 Dec 2026; his item 830: "his ONE tap"): there is no second tap - the Claude credit's floor and month cover are written by this one tap while the credit's lane is open, and no cover is held out of a month's cap. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json
from whatifs.core import S, log, store, iso, now_utc, set_setting, scrub

KIND = "budget_all"
CHOICE = "BUDGETALL 20000"
BUTTON = ("Set Rs 20,000/month", CHOICE)                # 19 characters: whole on WhatsApp's 20
ALL_IN = "13500"                                        # his Rs 20,000 less Gemini Ultra's Rs 6,500 (item 830)
GH_MOST = {True: "250", False: "2790"}                  # help desk 3 ruling 8.3 (19 Dec 2026; item 892): GitHub's month most follows the ONE visibility read - Rs 250 while the code is public (its standard machines cost nothing), Rs 2,790 while private or unread. JOB 34A A1: 2,790 = the plan's bad case 2,357 x 117 / 99 = 2,786 -> 2,790


def cells(public="read"):
    """The five cells the tap writes (DUET/JOB26/TAP_FIGURES.md section 1: constants, never computed from spend). Ruling 8.3: GitHub's most follows
    machine_time.repo_public (read once a run; None = unread counts as private) and the cap cells are Rs 13,500 less it: public 250 / 13,250,
    private 2,790 / 10,710."""
    if public == "read":
        from whatifs import machine_time as MT
        public = MT.repo_public()
    gh = GH_MOST[public is True]; cap = str(int(ALL_IN) - int(gh))
    return (("BUDGET_ALL_IN_INR", ALL_IN), ("GITHUB_MONTH_MOST_INR", gh), ("BUDGET_FLOOR_INR", cap), ("BUDGET_CEILING_INR", cap), ("ELEVEN_MONTH_USD", "20"))
OVERRIDES = {"2026-12": "15203"}                        # the month the tap names stands at its own figure (the other keys of the cell are his and kept). JOB 34A A1: December = Rs 20,000 less GitHub's December most at Rs 117 (USD 41 x 117 = Rs 4,797), no cover held out (it was 13,140)
DROPPED = ("2027-01",)                                  # JOB 34A A1: no January entry - the tap takes the push's own January figure out, so January reads the cells like every later month (it was 8,340)
def _text(head, has):
    cap = int(dict(cells())["BUDGET_FLOOR_INR"])
    return (f"{head}: the pipeline {has} Rs {cap:,} a month for AI and services (Rs {int(OVERRIDES['2026-12']):,} this December); "
            "GitHub's machines and your Gemini Ultra are counted inside the Rs 20,000.")

def card_text(): return _text("Set Rs 20,000 a month for everything", "gets")              # help desk 3 (07:29 UTC 19 Dec): the words follow the cells
def done_text(): return _text("Rs 20,000 a month for everything is set", "has")
CREDIT_FLOOR = "990"                                    # USD 10 (it was 2,970; his item 837: he reported the credit pays; item 811): written by the one tap while the Claude lane is open
CREDIT_LANE_END = "2027-01-10"                          # the USD 200 line's last day: a tap after it leaves the credit's two cells as they are
CREDIT_CELLS = ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR")


def done():
    """His tap's stamp exists."""
    return bool(str(S("BUDGET_ALL_TAP_AT") or "").strip())

def _parse(v):
    out = {}
    for part in str(v or "").split(","):
        k, _, x = part.strip().partition("=")
        if k.strip(): out[k.strip()] = x.strip()
    return out

def _join(d): return ",".join(f"{k}={v}" for k, v in d.items())

def _overrides_after(cur):
    d = _parse(cur)
    for k, v in OVERRIDES.items(): d[k] = v
    for k in DROPPED: d.pop(k, None)
    return _join(d)

def waits():
    """T28 of job 26: his Rs 20,000 card is open and not yet tapped."""
    if done(): return False
    return any(r.get("kind") == KIND and r.get("status") in ("OPEN", "QUEUED") for r in store().rows("Owner_Actions"))

WAIT_LINE = "Your Rs 20,000 a month (your word of 18 Dec) waits for one tap: Set Rs 20,000/month on your dashboard."

def says_it():
    """The cells already hold what the tap would write."""
    if any(str(S(k) or "").strip() != v for k, v in cells()): return False
    ov = _parse(S("MONTH_CAP_OVERRIDES"))
    return all(ov.get(k) == v for k, v in OVERRIDES.items()) and not any(k in ov for k in DROPPED)

def limit(mk, ov):
    """The month's all-in limit on the cap, or None (no limit). Before his tap: his own override for that month (D-PRE: all-in, the fund inside it).
    After it: a month the tap names stands at its override; any other month at min(his override, cells_most_inr()), or cells_most_inr() - and P1
    (D-P1): min(his override, max(cells_most_inr(), what he tapped on the owed money card))."""
    if not done(): return ov
    from whatifs import governor as G
    most = G.cells_most_inr()
    if mk in OVERRIDES: return most if ov is None else ov
    from whatifs import makeup as MU                    # P1 (D-P1): the limit yields to an override he tapped above it on the owed money card
    t = MU.tapped(mk); top = most if t is None else max(most, t)
    return top if ov is None else min(ov, top)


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
    if done(): return "Rs 20,000 a month for everything was already set"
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
    log("his Rs 20,000 tap: " + json.dumps(want))
    return said



def follow(now=None):
    """Ruling 8.3 ("by themselves"): after his tap GitHub's most and the two cap cells follow the run's ONE visibility read - only while the three
    hold one of the two sets the tap writes (a figure typed by hand is never moved; his Rs 13,500 is never moved). Returns the cells written."""
    if not done(): return ()
    want = dict(cells()); keys = ("GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR")
    cur = {k: str(S(k) or "").strip() for k in keys}
    if all(cur[k] == want[k] for k in keys): return ()
    if not any(all(cur[k] == dict(cells(p))[k] for k in keys) for p in (True, False)):
        log(f"the cells do not hold a set his tap writes ({json.dumps(cur)}) - the visibility read moves nothing", "WARN"); return ()
    moved = tuple(k for k in keys if cur[k] != want[k])
    for k in moved: set_setting(k, want[k])
    log(f"the code's visibility moved GitHub's most to Rs {want['GITHUB_MONTH_MOST_INR']} and the cap cells to Rs {want['BUDGET_CEILING_INR']} (his Rs 20,000 unchanged)")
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
