"""DASH1 H: a long video held by the pause more than CARD_OLD_DAYS ago stays held and private at his Resume, named to him once; a younger hold is re-scheduled as before. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs import core, manage as MG, publish as PUB

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _held(ep, vid, title, days):
    now = core.now_utc()
    core.store().append("Episodes", [{"episode_id": ep, "yt_id": vid, "status": "HELD", "title": title, "slot_et": _iso(now - dt.timedelta(days=days - 1)),
                                      "updated": _iso(now - dt.timedelta(days=days)), "notes": "held: paused"}])

def _ep(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)

def test_a_30_day_hold_stays_private_at_ticks_1_2_3_named_once_a_3_day_hold_is_scheduled(monkeypatch):
    sched = []; monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: sched.append(vid) or True)
    _held("E_OLD", "vOld", "An Old Film", 30); _held("E_NEW", "vNew", "A New Film", 3)
    for _tick in range(3): MG.resume_held()
    assert sched == ["vNew"] and _ep("E_NEW")["status"] == "SCHEDULED"                     # a short pause never loses an approved video
    assert _ep("E_OLD")["status"] == "HELD" and _ep("E_OLD")["yt_id"] == "vOld"             # kept, private, nothing deleted
    lines = [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "lapsed"]
    assert lines == ["1 video approved before the pause stays private: An Old Film. Nothing was posted."]

def test_the_cell_at_0_schedules_every_held_video_as_before(monkeypatch, setting):
    setting("CARD_OLD_DAYS", "0"); sched = []; monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: sched.append(vid) or True)
    _held("E_OLD", "vOld", "An Old Film", 30)
    MG.resume_held()
    assert sched == ["vOld"] and _ep("E_OLD")["status"] == "SCHEDULED"
