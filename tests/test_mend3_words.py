"""MEND3 M4 (Duet R9): overdue_words says what the first check after a Resume will really do, also on a paused tick whose DEFAULTS was still empty. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(kind, days, window_h, default):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": kind, "episode_id": "S1", "text": f"A {kind} card.",
                                           "buttons": json.dumps([["Approve", "SPECIAL APPROVE S1"]]), "default_action": default, "expires_at": _iso(made + dt.timedelta(hours=window_h)),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"{kind}|{aid}", "urgent": ""}])
    return aid

def _words(aid): return NT.overdue_words(next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid))

def test_a_paused_tick_with_no_handlers_loaded_says_the_card_waits_again(monkeypatch, setting):
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): with the one rule a card past its deadline leaves the list (notify.asks_him); this pins the words the older list shows on it
    setting("PAUSED", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")
    aid = _card("special_ready", 3.5, 72, "posted after 72 hours when its checks passed")
    from whatifs import dash as DS
    NT._ensure_handlers(); saved = dict(NT.DEFAULTS); NT.DEFAULTS.clear()             # a paused tick's dash.publish: nothing had registered the handlers
    try: c = next(c for c in DS.build_snapshot()["docket"] if c["id"] == aid)
    finally: NT.DEFAULTS.update(saved)
    assert "posted after 72 hours when its checks passed at the first check" in c["default_label"] and "it waits for you again" in c["default_label"]

def test_a_card_past_card_old_days_says_it_closes_with_nothing_done(setting):
    setting("PAUSED", "TRUE")
    aid = _card("special_ready", 15, 72, "posted after 72 hours when its checks passed")
    assert _words(aid).endswith("it closes with nothing done at the first check after the pause.")

def test_running_a_too_old_card_says_it_closes_and_a_protective_one_runs(setting):
    a = _card("special_ready", 14.5, 24 * 14, "posted after 72 hours when its checks passed")       # a long window: the card is 14.5 days old, its time ended 12 hours ago
    assert _words(a).endswith("it closes with nothing done at the next check.")
    g = _card("risk_gone", 30, 48, "the uploads close")
    assert _words(g).endswith("the uploads close at the next check.")
