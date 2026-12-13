"""MEND3 M9 (Duet R7, words only): the idea card's Build line says a small change goes in by itself when AUTO_MERGE_TWEAKS_ON is TRUE; the failed-default alarm never says "you can still answer it". See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _idea():
    NT.send("idea", "Build this? A test idea.", [("Build it", "BUILD"), ("Park", "PARK")], tier="week", dedupe_key="idea|t1|" + json.dumps({"spec": "x", "kind": "tweak"}))
    return core.store().rows("Owner_Actions")[-1]

def test_the_build_line_says_a_small_change_goes_in_by_itself(setting):
    setting("DASH_TIDY_ON", "TRUE"); setting("AUTO_MERGE_TWEAKS_ON", "TRUE")
    w = NT.tap_words(_idea())
    assert "a small change goes in by itself 24 hours after its checks pass unless you tap Reject; a larger one waits for your Merge." in w and "before it goes in" not in w

def test_with_the_cell_off_every_build_waits_for_merge(setting):
    setting("DASH_TIDY_ON", "TRUE"); setting("AUTO_MERGE_TWEAKS_ON", "FALSE")
    assert "with Merge and Reject before it goes in." in NT.tap_words(_idea())

def test_the_failed_default_alarm_never_promises_a_tap(monkeypatch):
    NT._ensure_handlers(); monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    def boom(row): raise RuntimeError("planted")
    monkeypatch.setitem(NT.DEFAULTS, "build_wait", boom)
    made = core.now_utc() - dt.timedelta(hours=30)
    core.store().append("Owner_Actions", [{"id": "C1", "created": made.strftime("%Y-%m-%dT%H:%M:%SZ"), "tier": "now", "kind": "build_wait", "episode_id": "", "text": "A card.",
                                           "buttons": json.dumps([["Merge now", "MERGE"]]), "default_action": "it goes in", "expires_at": (made + dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": "build_wait|C1", "urgent": ""}])
    NT.expire_defaults()
    a = next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "pipeline_stop|default|C1")
    assert "you can still answer it" not in a["text"] and "tried again at the next run" in a["text"]
