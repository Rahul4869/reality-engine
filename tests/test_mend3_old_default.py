"""MEND3 M1 (Duet R1): a default handler never runs for a card made more than CARD_OLD_DAYS ago - a card renewed at Resume lapses when its fresh window ends. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(kind, days, window_h, default, buttons, ep):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": kind, "episode_id": ep, "text": f"A {kind} card.",
                                           "buttons": json.dumps([list(b) for b in buttons]), "default_action": default, "expires_at": _iso(made + dt.timedelta(hours=window_h)),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"{kind}|{aid}", "urgent": ""}])
    return aid

def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)

def test_a_13_5_day_special_ready_renewed_at_resume_lapses_when_its_fresh_window_ends(monkeypatch, setting):
    from whatifs import specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); ran = []
    monkeypatch.setattr(SP, "_ready_silence", lambda row: ran.append(row["id"]) or "posted")
    aid = _card("special_ready", 13.5, 72, "posted after 72 hours when its checks passed", (("Approve", "SPECIAL APPROVE S1"),), "S1")
    NT.expire_defaults()                                                               # tick 1 after his Resume: 13.5 days old, renewed
    assert _row(aid)["status"] == "OPEN" and ran == []
    later = core.now_utc() + dt.timedelta(hours=73)                                    # its fresh window ended: the card is 16.5 days old
    NT.expire_defaults(later); SP.ready_sweep()
    assert ran == [] and _row(aid)["status"] == NT.LAPSED                              # nothing posted
    assert [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "lapsed"][0].startswith("1 old item")

def test_a_13_5_day_build_ready_renewed_at_resume_never_merges(monkeypatch):
    NT._ensure_handlers(); ran = []
    monkeypatch.setitem(NT.DEFAULTS, "build_ready", lambda row: ran.append(row["id"]))
    from whatifs import builds as BD
    monkeypatch.setattr(BD, "ensure_registered", lambda: None)
    aid = _card("build_ready", 13.5, 72, "auto-merge 24 h after every check is green", (("Merge now", "MERGE"), ("Reject", "REJECT")), "")
    NT.expire_defaults(); assert _row(aid)["status"] == "OPEN"
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=73))
    assert ran == [] and _row(aid)["status"] == NT.LAPSED                              # no merge

def test_a_young_card_in_a_running_pipeline_still_runs_its_default(monkeypatch):
    NT._ensure_handlers(); ran = []
    monkeypatch.setitem(NT.DEFAULTS, "build_ready", lambda row: ran.append(row["id"]))
    from whatifs import builds as BD
    monkeypatch.setattr(BD, "ensure_registered", lambda: None)
    aid = _card("build_ready", 3.2, 72, "auto-merge 24 h after every check is green", (("Merge now", "MERGE"), ("Reject", "REJECT")), "")
    NT.expire_defaults()
    assert ran == [aid] and _row(aid)["status"] == "DEFAULTED"
