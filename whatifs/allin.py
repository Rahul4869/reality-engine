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

def says_it():
    """The cells already hold what the tap would write."""
    if any(str(S(k) or "").strip() != v for k, v in CELLS): return False
    ov = _parse(S("MONTH_CAP_OVERRIDES"))
    return all(ov.get(k) == v for k, v in OVERRIDES.items())

def limit(mk, ov):
    """The month's all-in limit on the cap, or None (no limit). Before his tap: his own override for that month (D-PRE: all-in, the fund inside it).
    After it: a month the tap names stands at its override; any other month at min(his override, cells_most_inr()), or cells_most_inr()."""
    if not done(): return ov
    from whatifs import governor as G
    most = G.cells_most_inr()
    if ov is None: return most
    if mk in OVERRIDES: return ov
    return min(ov, most)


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

def register():
    from whatifs import notify as NT
    NT.register(KIND, on_answer=_answer)
