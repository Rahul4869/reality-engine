"""MEND3 M3 (Duet R8): a tap is his own act - "Take it down" on a decided_post card tapped 10 days into a pause still takes the post down; a tap on a late card whose silence acts still lapses. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def test_take_it_down_tapped_10_days_into_a_pause_takes_the_post_down(monkeypatch, setting):
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE"); down = []
    monkeypatch.setattr(CON, "unpost", lambda ep, verdict=True: down.append(ep) or "taken down: it is private now")
    made = core.now_utc() - dt.timedelta(days=17); aid = NT._new_id()                    # its 168 hours ended 10 days ago, in the pause
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "week", "kind": "decided_post", "episode_id": "E1", "text": "A film was approved by your silence.",
                                           "buttons": json.dumps([["Take it down", "UNPOST E1"]]), "default_action": "", "expires_at": _iso(made + dt.timedelta(hours=168)),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": "decided|E1|x", "urgent": ""}])
    assert NT.answer(aid, "UNPOST E1") == "taken down: it is private now" and down == ["E1"]
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["status"] == "ANSWERED"
