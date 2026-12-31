"""DASH1 B1: each tap of an idea, a stuck item and a decision says in one plain line what it changes, what it costs and what no tap means. See docs/CURRENT/SYSTEM.md."""
import json
from whatifs import core, notify as NT, dash as DS, wa as WA

def _row(kind, text, buttons, created=None, default=""):
    rid = f"A_TAP_{kind}"
    core.store().append("Owner_Actions", [{"id": rid, "created": created or core.iso(), "tier": "week", "kind": kind, "episode_id": "", "text": text,
                                           "buttons": json.dumps(buttons), "default_action": default, "expires_at": "", "status": "OPEN", "answered_at": "",
                                           "answer": "", "channel": "", "delivered_at": core.iso(), "dedupe_key": f"{kind}|tap", "urgent": ""}])
    return rid

def test_each_tap_says_what_it_changes_costs_and_what_no_tap_means(setting):
    setting("TWO_SCREENS_ON", "TRUE")
    _row("idea", "Build this? A weekly myth-or-fact Short.", [["Build it", "BUILD"], ["Park", "PARK"]])
    _row("org_stuck", "Stuck past its deadline: a thumbnail study. Done when: three are compared.", [["Keep pushing", "KEEP M1"], ["Drop it", "DROP M1"]],
         default="nothing changes; the organisation works around it")
    _row("strategy", "Decided for you: Shorts go out at 6 pm.", [["Undo", "STRATEGY UNDO S5"]], default="it stays")
    snap = DS.build_snapshot()
    why = {c["id"]: c["why"] for c in snap["docket"] + snap["decided"] if c["id"].startswith("A_TAP_")}
    why.update({r["id"]: r["text"] for g in snap["groups"].values() for r in g if r["id"].startswith("A_TAP_") and r["id"] not in why})      # an idea row is listed under his inputs
    rows = {r["kind"]: r for r in core.store().rows("Owner_Actions") if r["id"].startswith("A_TAP_")}
    idea = next(v for k, v in why.items() if "myth-or-fact" in v)
    assert "Build it: the pipeline writes this change (about Rs " in idea and "at most Rs 234" in idea and "Park: nothing is built" in idea
    stuck = next(v for v in why.values() if "thumbnail study" in v)
    assert "Keep pushing: one more window" in stuck and "costs nothing" in stuck and "No tap: nothing happens until you tap." in stuck
    dec = next(v for v in why.values() if "6 pm" in v)
    assert "Undo: this decision" in dec and "for 28 days" in dec and "No tap: it stays." in dec
    assert "Park: nothing is built" in WA.send_card(rows["idea"]["id"])          # the same line on WhatsApp

def test_the_cell_off_keeps_the_cards_as_before(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("DASH_TIDY_ON", "FALSE")
    _row("strategy", "Decided for you: Shorts go out at 6 pm.", [["Undo", "STRATEGY UNDO S5"]], default="it stays")
    assert NT.tap_words(core.store().rows("Owner_Actions")[-1]) == ""
