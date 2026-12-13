"""DASH1 L, the desk's rule of 13 Dec 2026: a thing whose card lapsed is not served again when its card is older than CARD_OLD_DAYS; a younger one (an outage of two or three days) gets the same card with a fresh window, so his silence still runs it. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _short_and_card(made_days_ago, window_h=24):
    now = core.now_utc(); made = now - dt.timedelta(days=made_days_ago)
    core.store().append("Specials", [{"ts": _iso(made), "id": "S1", "kind": "short", "status": "AWAITING_APPROVAL", "checks": "pass", "made": _iso(made), "title": "A test Short"}])
    aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": "special_ready", "episode_id": "S1", "text": "Your new Short is ready.",
                                           "buttons": json.dumps([["Approve", "SPECIAL APPROVE S1"], ["Remake", "SPECIAL REMAKE short"]]),
                                           "default_action": "posted after 24 hours when its checks passed", "expires_at": _iso(made + dt.timedelta(hours=window_h)),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": "special|S1", "urgent": ""}])
    return aid

def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def test_a_november_short_is_not_posted_nor_carded_again_at_ticks_1_2_3(monkeypatch, setting):
    from whatifs import specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); posted = []
    monkeypatch.setattr(SP, "approve", lambda sid, **k: posted.append(sid) or f"posted {sid}")
    aid = _short_and_card(30)
    for _tick in range(3):
        NT.expire_defaults(); SP.ready_sweep()
    assert posted == [] and [(r["id"], r["status"]) for r in _rows("special_ready")] == [(aid, NT.LAPSED)]
    assert next(r for r in core.store().rows("Specials") if r["id"] == "S1")["status"] == "AWAITING_APPROVAL"      # kept: the film stays where it is

def test_a_3_day_old_checked_short_whose_card_lapsed_waits_a_fresh_window_then_silence_runs(monkeypatch, setting):
    from whatifs import specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); ran = []
    monkeypatch.setattr(SP, "_ready_silence", lambda row: ran.append(row["id"]) or "posted")
    aid = _short_and_card(3.5)                                                         # its 24 hours ended 60 hours ago, during an outage
    NT.expire_defaults()
    row = next(r for r in _rows("special_ready") if r["id"] == aid); left = NT.parse_iso(row["expires_at"]) - core.now_utc()
    assert row["status"] == "OPEN" and dt.timedelta(hours=23) < left <= dt.timedelta(hours=24) and ran == [] and aid in {r["id"] for r in NT.needs()}
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=25))
    assert ran == [aid] and next(r for r in _rows("special_ready") if r["id"] == aid)["status"] == "DEFAULTED"      # his silence posts it, as before the outage

def test_the_cell_at_0_lapses_every_late_card_as_l_did(monkeypatch, setting):
    from whatifs import specials as SP
    setting("CARD_OLD_DAYS", "0"); ran = []
    monkeypatch.setattr(SP, "_ready_silence", lambda row: ran.append(row["id"]) or "posted")
    aid = _short_and_card(3.5)
    NT.expire_defaults()
    assert ran == [] and next(r for r in _rows("special_ready") if r["id"] == aid)["status"] == NT.LAPSED

def test_a_30_day_old_late_risk_gone_waits_a_fresh_window_live_then_closes_the_uploads(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    NT._ensure_handlers(); ran = []
    monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    monkeypatch.setitem(NT.DEFAULTS, "risk_gone", lambda row: ran.append(row["id"]))
    now = core.now_utc(); made = now - dt.timedelta(days=30); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": "risk_gone", "episode_id": "", "text": "A video is gone from YouTube: a test film.",
                                           "buttons": json.dumps([["I deleted it", "RISK MINE vid1"], ["Close the uploads now", "RISK CLOSE vid1"]]), "default_action": "the uploads close",
                                           "expires_at": _iso(made + dt.timedelta(hours=48)), "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "",
                                           "dedupe_key": "risk_gone|vid1", "urgent": "1"}])
    NT.expire_defaults()                                                               # tick 1 after his Resume: nothing closes yet
    row = next(r for r in _rows("risk_gone") if r["id"] == aid); left = NT.parse_iso(row["expires_at"]) - core.now_utc()
    assert row["status"] == "OPEN" and dt.timedelta(hours=47) < left <= dt.timedelta(hours=48) and ran == [] and not _rows("lapsed")
    from whatifs import dash as DS
    card = next(c for c in DS.build_snapshot()["alarms"] if c["id"] == aid)
    assert card["buttons"] and "Found " in card["text"] and "If you don't tap: the uploads close " in card["text"]      # live, with its plain line
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=49))
    assert ran == [aid] and next(r for r in _rows("risk_gone") if r["id"] == aid)["status"] == "DEFAULTED"      # its protective default runs, as in normal running
