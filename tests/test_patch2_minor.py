"""PATCH2 minor findings (NOTES/PATCH2/RULING_MINOR.md): one test for each FIX NOW item, and one for MATRIX L5 (P2-M3). Fake mode only; no keys, no network."""
import datetime as dt
from whatifs import core, governor as G, manage as MG, notify as NT, publish as PUB

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC)
SLOT = dt.datetime(2026, 12, 16, 14, 30, tzinfo=UTC)

def _ep(ep): return next(e for e in core.store().rows("Episodes") if e.get("episode_id") == ep)

def _card(aid): return next(r for r in core.store().rows("Owner_Actions") if r.get("id") == aid)

def _spend(inr, role="writer", item="script"):
    core.store().append("Cost_Log", [{"ts": core.iso(), "role": role, "item": item, "inr": inr, "basis": "logged", "provider": "fal"}])
    core._base["v"] = None                                     # month spend is cached per process

def test_p2m1_a_pause_still_holds_the_other_videos_when_youtube_fails_for_one(monkeypatch):
    """P2-M1 (audit MONEY L9): a raise of `yt_set_privacy` for one SCHEDULED video is a refusal for that video only - `hold_scheduled` goes on,
    holds the next one and returns its count (before: the raise left `hold_scheduled`, the second video stayed on YouTube's schedule)."""
    core.store().append("Episodes", [{"episode_id": ep, "slot_et": core.iso(SLOT), "status": "SCHEDULED", "yt_id": "yt" + ep, "title": "Title " + ep}
                                     for ep in ("EPM1A", "EPM1B")])
    monkeypatch.setattr(MG, "now_utc", lambda: NOW)            # `hold_scheduled` reads its own clock: planted, so the slot is ahead on whatever day the suite runs
    asked = []
    def flaky(vid, privacy):
        asked.append((vid, privacy))
        if vid == "ytEPM1A": raise RuntimeError("network down")
        return True
    monkeypatch.setattr(PUB, "yt_set_privacy", flaky)
    assert MG.hold_scheduled("paused") == 1
    assert asked == [("ytEPM1A", "private"), ("ytEPM1B", "private")], asked
    assert _ep("EPM1A")["status"] == "SCHEDULED" and _ep("EPM1B")["status"] == "HELD"

def test_p2m2_a_breakout_extra_larger_than_its_fund_meets_the_90_percent_guard(monkeypatch):
    """P2-M2 (audit MONEY L7): a breakout extra the fund cannot pay is an extra like every other - at 90% of the cap the guard pauses it and sends
    its one card (before: the guard was an `elif` of the breakout line and was skipped)."""
    sent = []
    monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a[0]) or "id")
    assert G.breakout_fund_left_inr() == 0                     # a fresh month: no fund carried in, so the fund cannot pay it
    cap = G.cap_inr(); _spend(cap * 0.9)
    ok, why = G.extras_allowed(10, kind="breakout")
    assert not ok and "guard" in why and sent == ["budget_guard"], (ok, why, sent)

def test_p2m3_a_default_that_raised_leaves_its_card_open_and_sends_one_alarm(monkeypatch):
    """P2-M3 (audit MATRIX L5): `expire_defaults` marked a card DEFAULTED and then ran its default - a default that raised left only a WARN line,
    and both screens said "ran by default" of a default that never ran. Now its card is open again for the next tick, ONE alarm names the default
    that could not be applied, the default is tried again at the next tick, and once it runs the card is DEFAULTED with its default's words."""
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)    # the alarm's copy (TWO_SCREENS_ON FALSE in the tests: a "now" row is mailed at once)
    fail, ran = [True], []
    def dflt(row):
        ran.append(row["id"])
        if fail[0]: raise RuntimeError("planted: the default's call failed")
    monkeypatch.setitem(NT.DEFAULTS, "p2m3_card", dflt)
    aid = NT.send("p2m3_card", "Pick one", [("A", "PICK A")], tier="week", default="A is used", expires_h=1)
    later = core.now_utc() + dt.timedelta(hours=2)
    alarms = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"pipeline_stop|default|{aid}"]
    assert NT.expire_defaults(later) == 0 and ran == [aid], ran
    c = _card(aid); assert (c["status"], c["answer"], c["answered_at"]) == ("OPEN", "", ""), c
    a = alarms(); assert len(a) == 1 and a[0]["kind"] == "pipeline_stop" and a[0]["status"] == "OPEN" and "stopped with an error" in a[0]["text"] and '"A is used"' in a[0]["text"], a
    assert NT.expire_defaults(later) == 0 and ran == [aid, aid] and len(alarms()) == 1      # tried again at the next tick; still ONE alarm
    fail[0] = False
    assert NT.expire_defaults(later) == 1 and len(ran) == 3 and (_card(aid)["status"], _card(aid)["answer"]) == ("DEFAULTED", "A is used")
