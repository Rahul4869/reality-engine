"""DASH1 B2: a stuck item's wait or a decision's Undo card open more than CARD_OLD_DAYS closes with nothing done and is listed nowhere; his own idea never. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT, dash as DS

def _ago(d): return (core.now_utc() - dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")

def _row(rid, kind, days, buttons):
    core.store().append("Owner_Actions", [{"id": rid, "created": _ago(days), "tier": "week", "kind": kind, "episode_id": "", "text": f"{kind} row {rid}",
                                           "buttons": json.dumps(buttons), "default_action": "", "expires_at": "", "status": "OPEN", "answered_at": "",
                                           "answer": "", "channel": "", "delivered_at": _ago(days), "dedupe_key": f"{kind}|{rid}", "urgent": ""}])

def test_old_clockless_rows_close_with_nothing_done_and_leave_both_screens(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE")
    _row("OLD_STUCK", "org_stuck", 20, [["Keep pushing", "KEEP M1"], ["Drop it", "DROP M1"]])
    _row("OLD_IDEA", "idea", 20, [["Build it", "BUILD"], ["Park", "PARK"]])
    _row("OLD_DEC", "strategy", 20, [["Undo", "STRATEGY UNDO S5"]])
    _row("NEW_STUCK", "org_stuck", 3, [["Keep pushing", "KEEP M2"], ["Drop it", "DROP M2"]])
    ran = []
    monkeypatch.setitem(NT.HANDLERS, "org_stuck", lambda r, c: ran.append(c)); monkeypatch.setitem(NT.HANDLERS, "idea", lambda r, c: ran.append(c))
    snap = DS.build_snapshot(); shown = {c["id"] for c in snap["docket"] + snap["decided"]} | {r["id"] for g in snap["groups"].values() for r in g}
    assert {"NEW_STUCK", "OLD_IDEA"} <= shown and not shown & {"OLD_STUCK", "OLD_DEC"}          # his idea of 20 days stays listed (the ruling of 13 Dec 2026)
    NT.expire_defaults()
    st = {r["id"]: r for r in core.store().rows("Owner_Actions")}
    assert [st[k]["status"] for k in ("OLD_STUCK", "OLD_IDEA", "OLD_DEC", "NEW_STUCK")] == ["LAPSED", "OPEN", "LAPSED", "OPEN"] and ran == []
    assert st["OLD_IDEA"]["answer"] == "" and "stays in force" in st["OLD_DEC"]["answer"]
    line = [r["text"] for r in st.values() if r["kind"] == "lapsed"]
    assert line == ["2 old items open more than 14 days were closed. Nothing was posted, merged or changed."]
    assert NT.answer("OLD_STUCK", "KEEP M1").endswith("closed after 14 days with nothing done.") and ran == []      # a late tap acts on nothing

def test_the_cell_off_keeps_them_standing(setting):
    setting("CARD_OLD_DAYS", "0")
    _row("OLD_STUCK", "org_stuck", 20, [["Keep pushing", "KEEP M1"], ["Drop it", "DROP M1"]])
    NT.expire_defaults()
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == "OLD_STUCK")["status"] == "OPEN"

def test_his_own_idea_of_any_age_stays_with_its_plain_line(setting):
    setting("TWO_SCREENS_ON", "TRUE")
    _row("OLD_IDEA", "idea", 90, [["Build it", "BUILD"], ["Park", "PARK"]])
    NT.expire_defaults()
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == "OLD_IDEA")
    assert row["status"] == "OPEN" and not NT.stale(row)
    listed = [r for g in DS.build_snapshot()["groups"].values() for r in g if r["id"] == "OLD_IDEA"]
    assert listed and "Park: nothing is built" in listed[0]["text"]
