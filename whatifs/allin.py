"""His one tap "Set Rs 20,000 a month" (T27 of job 26, his items 795, 826-830): one card, one tap of his on the dashboard writes six cells, and after it no month's cap is above its figure. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json
from whatifs.core import S, log, store, iso, now_utc, set_setting, scrub

KIND = "budget_all"
CHOICE = "BUDGETALL 20000"
BUTTON = ("Set Rs 20,000/month", CHOICE)                # 19 characters: whole on WhatsApp's 20
CELLS = (("BUDGET_ALL_IN_INR", "13500"), ("GITHUB_MONTH_MOST_INR", "2360"), ("BUDGET_FLOOR_INR", "11140"), ("BUDGET_CEILING_INR", "11140"),
         ("ELEVEN_MONTH_USD", "20"))                    # DUET/JOB26/TAP_FIGURES.md section 1: the target is these constants, never computed or read
OVERRIDES = {"2026-12": "13140", "2027-01": "8340"}     # the months the tap names: each stands at its own figure (the other keys of the cell are his and kept)
CARD_TEXT = ("Set Rs 20,000 a month for everything: the pipeline gets Rs 11,140 a month for AI and services (Rs 13,140 this December and Rs 8,340 "
             "in January until you tap My Claude credit pays); GitHub's machines and your Gemini Ultra are counted inside the Rs 20,000.")
DONE_TEXT = ("Rs 20,000 a month for everything is set: the pipeline has Rs 11,140 a month for AI and services (Rs 13,140 this December and Rs 8,340 "
             "in January until you tap My Claude credit pays); GitHub's machines and your Gemini Ultra are counted inside the Rs 20,000.")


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
    return _join(d)

def waits():
    """T28 of job 26: his Rs 20,000 card is open and not yet tapped."""
    if done(): return False
    return any(r.get("kind") == KIND and r.get("status") in ("OPEN", "QUEUED") for r in store().rows("Owner_Actions"))

WAIT_LINE = "Your Rs 20,000 a month (your word of 18 Dec) waits for one tap: Set Rs 20,000/month on your dashboard."

def says_it():
    """The cells already hold what the tap would write."""
    if any(str(S(k) or "").strip() != v for k, v in CELLS): return False
    ov = _parse(S("MONTH_CAP_OVERRIDES"))
    return all(ov.get(k) == v for k, v in OVERRIDES.items())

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
    if done() or str(S("BUDGET_ALL_CARD_AT") or "").strip(): return ""
    aid = NT.send("budget_all", CARD_TEXT, [BUTTON], tier="now", default="nothing changes: the present caps stay", dedupe_key="budget_all|20000")
    set_setting("BUDGET_ALL_CARD_AT", iso(now))
    return aid


def _answer(row, choice):
    """His tap. Only the exact choice, only by the dashboard's road (dash.route answers with who="dash"); the six cells whole or not at all,
    the stamp last; then the money line is read again."""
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
    keys = [k for k, _ in CELLS] + ["MONTH_CAP_OVERRIDES"]
    old = {k: S(k) for k in keys}
    want = dict(CELLS); want["MONTH_CAP_OVERRIDES"] = _overrides_after(old["MONTH_CAP_OVERRIDES"])
    wrote = []
    try:
        for k in keys:
            set_setting(k, want[k]); wrote.append(k)
        set_setting("BUDGET_ALL_TAP_AT", iso() + " 20000")
    except Exception as e:
        log(f"his Rs 20,000 tap was not written ({scrub(e)[:120]}) - the old cells go back", "WARN")
        for k in wrote:
            try: set_setting(k, str(old[k]))
            except Exception as x: log(f"DESK: the cell {k} was not put back after a failed Rs 20,000 tap ({scrub(x)[:100]}) - a second tap finishes it", "WARN")
        return reopen("nothing changed - tap again")
    try: st.update("Owner_Actions", "id", aid, {"text": DONE_TEXT})
    except Exception as e: log(f"the Rs 20,000 card's words were not updated: {scrub(e)[:100]}", "WARN")
    try:
        from whatifs import governor as G
        G._YMEMO.clear(); G.yield_tell()
    except Exception as e: log(f"what yields was not read again after his Rs 20,000 tap: {scrub(e)[:100]}", "WARN")
    log("his Rs 20,000 tap: " + json.dumps(want))
    return DONE_TEXT



# ------------------------------------------------------------------ T27b of job 26 (DUET/JOB26/TAP_FIGURES.md section 1b; his item 837): the second tap "My Claude credit pays"
CREDIT_KIND = "credit_pays"
CREDIT_CHOICE = "CREDITPAYS"
CREDIT_BUTTON = ("My Claude credit pays", CREDIT_CHOICE)        # the name TAP_FIGURES gives the tap: 21 characters, WhatsApp shows 20 (the dashboard shows it whole)
CREDIT_TEXT = "Tap this only if your Anthropic page shows the USD 200 credit's balance going down."
CREDIT_LANE_END = "2027-01-10"                                  # the USD 200 line's last day: after it the tap is not offered and writes nothing
CREDIT_DEC = ("2026-12", "15940")                               # written only when he taps in December
CREDIT_DROP = "2027-01"                                          # removed: January then reads the cells (11,140)
CREDIT_FLOOR = "990"                                             # USD 10 (it was 2,970): what the floor holds back lapses on 2027-01-10


def credit_offered(now=None):
    """After his Rs 20,000 tap, while the Claude lane is open and not past its last day, and before this tap."""
    from whatifs.org import finance as FI
    now = now or now_utc()
    if not done() or str(S("CREDIT_PAYS_TAP_AT") or "").strip(): return False
    if now.strftime("%Y-%m-%d") > CREDIT_LANE_END: return False
    try: return FI.lane(now) is not None
    except Exception as e:
        log(f"the Claude lane was not read for the credit card: {scrub(e)[:120]}", "WARN"); return False


def credit_card(now=None):
    """Once, from the daily learning job, while credit_offered(); an open card closes by itself once it is no longer offered. Returns the card's id, or ''."""
    from whatifs import notify as NT
    st = store(); now = now or now_utc()
    if not credit_offered(now):
        for r in st.rows("Owner_Actions"):
            if r.get("kind") == CREDIT_KIND and r.get("status") in ("OPEN", "QUEUED"):
                st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(now), "channel": "self",
                                                           "answer": (NT.SELF_CLOSED + ": the Claude credit's lane is closed or the tap is done")[:120]})
        return ""
    if str(S("CREDIT_PAYS_CARD_AT") or "").strip(): return ""
    aid = NT.send("credit_pays", CREDIT_TEXT, [CREDIT_BUTTON], tier="now", default="nothing changes: the credit is not counted beyond today's cover", dedupe_key="credit_pays|200")
    set_setting("CREDIT_PAYS_CARD_AT", iso(now))
    return aid


def _credit_answer(row, choice):
    """His second tap: only the exact choice, only from the dashboard, only while credit_offered(); the overrides, the floor and the cover whole or not
    at all, the stamp last. The cover = this month's covered part plus the credit's usable rest at the new floor - never past the line's amount less it."""
    from whatifs import notify as NT
    from whatifs.org import finance as FI
    st = store(); aid = row.get("id"); now = now_utc()
    cur = next((r for r in st.rows("Owner_Actions") if r.get("id") == aid), row)
    def reopen(why):
        try: st.update("Owner_Actions", "id", aid, {"status": "OPEN", "answered_at": "", "answer": "", "channel": ""})
        except Exception as e: log(f"the credit card {aid} was not opened again: {scrub(e)[:120]}", "WARN")
        return NT.UNDONE + why
    if str(S("CREDIT_PAYS_TAP_AT") or "").strip(): return "My Claude credit pays was already set"
    if str(choice).strip() != CREDIT_CHOICE: return reopen("that is not the offered tap")
    if str(cur.get("channel") or "") != "dash": return reopen("this tap works only from your dashboard")
    if not credit_offered(now): return reopen("the Claude credit's lane is closed, so nothing changed")
    keys = ["MONTH_CAP_OVERRIDES", "CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR"]
    old = {k: S(k) for k in keys}
    ov = _parse(old["MONTH_CAP_OVERRIDES"]); ov.pop(CREDIT_DROP, None)
    if now.strftime("%Y-%m") == CREDIT_DEC[0]: ov[CREDIT_DEC[0]] = CREDIT_DEC[1]
    wrote = []
    try:
        set_setting("MONTH_CAP_OVERRIDES", _join(ov)); wrote.append("MONTH_CAP_OVERRIDES")
        set_setting("CREDIT_FLOOR_INR", CREDIT_FLOOR); wrote.append("CREDIT_FLOOR_INR")
        FI.forget(); c = FI.credit(now)
        most = max(0.0, c["amount_inr"] - float(CREDIT_FLOOR))
        cover = min(most, max(float(old["CREDIT_COVER_MONTH_MAX_INR"] or 0), c["covered_month"] + max(0.0, c["left_inr"] - float(CREDIT_FLOOR))))
        set_setting("CREDIT_COVER_MONTH_MAX_INR", str(int(round(cover)))); wrote.append("CREDIT_COVER_MONTH_MAX_INR")
        set_setting("CREDIT_PAYS_TAP_AT", iso() + " credit")
    except Exception as e:
        log(f"his credit tap was not written ({scrub(e)[:120]}) - the old cells go back", "WARN")
        for k in wrote:
            try: set_setting(k, str(old[k]))
            except Exception as x: log(f"DESK: the cell {k} was not put back after a failed credit tap ({scrub(x)[:100]}) - a second tap finishes it", "WARN")
        return reopen("nothing changed - tap again")
    try:
        from whatifs import governor as G
        G._YMEMO.clear(); G.yield_tell()
    except Exception as e: log(f"what yields was not read again after his credit tap: {scrub(e)[:100]}", "WARN")
    log("his credit tap: " + json.dumps({"overrides": _join(ov), "floor": CREDIT_FLOOR, "cover": str(int(round(cover)))}))
    return "Your Claude credit now pays for the pipeline's Claude calls until 10 Jan"


def register():
    from whatifs import notify as NT
    NT.register(KIND, on_answer=_answer)
    NT.register(CREDIT_KIND, on_answer=_credit_answer)
