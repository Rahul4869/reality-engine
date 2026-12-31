"""MEND3 M2 (Duet R4): a late risk_gone is never lapsed, renewed or hidden - at the first tick after a Resume its default closes the uploads and both screens say so, with the tap that opens them. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _gone(days):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": "risk_gone", "episode_id": "", "text": "A video is gone from YouTube: a test film.",
                                           "buttons": json.dumps([["I deleted it", "RISK MINE vid1"], ["Close the uploads now", "RISK CLOSE vid1"]]), "default_action": "the uploads close",
                                           "expires_at": _iso(made + dt.timedelta(hours=48)), "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "",
                                           "dedupe_key": "risk_gone|vid1", "urgent": "1"}])
    return aid

def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def test_while_paused_it_stays_on_both_screens_and_says_it_runs_at_the_first_check(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE")
    aid = _gone(30)
    assert not NT.stale(_rows("risk_gone")[0]) and not NT.renewable(_rows("risk_gone")[0])
    from whatifs import dash as DS
    card = next(c for c in DS.build_snapshot()["alarms"] if c["id"] == aid)
    assert "the uploads close at the first check after the pause" in card["text"]

def test_a_30_day_late_risk_gone_closes_the_uploads_at_tick_1_and_is_not_an_old_item(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("UPLOAD_LOCK", "off")
    aid = _gone(30)
    NT.expire_defaults()                                                               # tick 1 after his Resume
    assert next(r for r in _rows("risk_gone") if r["id"] == aid)["status"] == "DEFAULTED" and core.S("UPLOAD_LOCK") == "on"
    assert not _rows("lapsed")                                                         # never counted in "old items closed"
    lock = [r for r in _rows("risk_lock") if r["status"] in ("OPEN", "QUEUED")]
    assert len(lock) == 1 and lock[0]["text"].startswith("Uploads are closed") and "one tap opens uploads sooner" in lock[0]["text"].lower() and lock[0]["tier"] == "now"
    from whatifs import dash as DS
    card = next(c for c in DS.build_snapshot()["alarms"] if c["id"] == lock[0]["id"])
    assert "Open the uploads" in card["buttons"]                                       # his undo, on the dashboard; the alarm is pushed to WhatsApp (tier now)

def test_a_tap_on_a_late_risk_gone_runs_as_before(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("UPLOAD_LOCK", "off")
    aid = _gone(30)
    assert NT.answer(aid, "RISK CLOSE vid1") == "the uploads are closed" and core.S("UPLOAD_LOCK") == "on"
