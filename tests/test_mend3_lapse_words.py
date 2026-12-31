"""MEND3 M5 (Duet R5): the alarm of a failed default whose card then lapsed says so (never "you answered the message"); the one summary line says "from before the pause" only while the pause stands. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(hours_late, days_old=3.5):
    made = core.now_utc() - dt.timedelta(days=days_old); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": "build_wait", "episode_id": "", "text": "A build_wait card.",
                                           "buttons": json.dumps([["Merge now", "MERGE"]]), "default_action": "it goes in", "expires_at": _iso(core.now_utc() - dt.timedelta(hours=hours_late)),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"build_wait|{aid}", "urgent": ""}])
    return aid

def _rows(): return core.store().rows("Owner_Actions")

def test_the_alarm_of_a_failed_default_says_its_card_closed_with_nothing_done(monkeypatch):
    NT._ensure_handlers()
    monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    def boom(row): raise RuntimeError("planted")
    monkeypatch.setitem(NT.DEFAULTS, "build_wait", boom)
    aid = _card(2, days_old=13.8)
    NT.expire_defaults()                                                               # the default raises: the card opens again, one alarm
    assert [r for r in _rows() if r.get("dedupe_key") == f"pipeline_stop|default|{aid}"][0]["status"] == "OPEN"
    NT.expire_defaults(core.now_utc() + dt.timedelta(days=1))                          # a day later the card is past CARD_OLD_DAYS: it lapses
    a = [r for r in _rows() if r.get("dedupe_key") == f"pipeline_stop|default|{aid}"][0]
    assert a["status"] == "ANSWERED" and "nothing done" in a["answer"] and "you answered" not in a["answer"]

def test_the_line_says_the_pause_only_while_it_stands(monkeypatch, setting):
    NT._ensure_handlers(); monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    monkeypatch.setitem(NT.DEFAULTS, "build_wait", lambda row: None)
    a1 = _card(24 * 5); NT.lapse([r for r in _rows() if r["id"] == a1])
    e = core.parse_iso(next(r for r in _rows() if r["id"] == a1)["expires_at"]).astimezone(NT.IST)    # REST W5 (a pin moved by design): the day his answer was due
    assert [r["text"] for r in _rows() if r.get("kind") == "lapsed"] == [f"1 old item due on {e.day} {e:%b} was closed. Nothing was posted, merged or changed."]
    setting("PAUSED", "TRUE")
    a2 = _card(24 * 6); NT.lapse([r for r in _rows() if r["id"] == a2], now=core.now_utc() + dt.timedelta(seconds=2))
    assert "1 old item from before the pause was closed. Nothing was posted, merged or changed." in [r["text"] for r in _rows() if r.get("kind") == "lapsed"]

def test_a_card_lapsed_by_its_age_alone_is_told_so(monkeypatch):
    NT._ensure_handlers(); monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    monkeypatch.setitem(NT.DEFAULTS, "build_wait", lambda row: None)
    aid = _card(2, days_old=15)                                                        # its time ended 2 hours ago in a running pipeline; made 15 days ago (M1)
    NT.expire_defaults()
    row = next(r for r in _rows() if r["id"] == aid)
    assert row["status"] == NT.LAPSED and row["answer"] == "closed after 14 days with nothing done"
    assert [r["text"] for r in _rows() if r.get("kind") == "lapsed"] == ["1 old item open more than 14 days was closed. Nothing was posted, merged or changed."]
