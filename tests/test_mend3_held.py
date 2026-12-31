"""MEND3 M8 (Duet R12): an old held video's notes are marked before its one line is written, so a failed mark never repeats the line; a video kept private is not listed as in progress. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs import core, manage as MG, publish as PUB

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _held(ep, days):
    now = core.now_utc()
    core.store().append("Episodes", [{"episode_id": ep, "yt_id": "v" + ep, "status": "HELD", "title": "An Old Film", "slot_et": _iso(now - dt.timedelta(days=days - 1)),
                                      "updated": _iso(now - dt.timedelta(days=days)), "notes": "held: paused"}])

def _lines(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "lapsed"]

def test_a_failed_mark_never_writes_the_line_tick_after_tick(monkeypatch):
    monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: True)
    _held("E_OLD", 30); st = core.store(); real = st.update
    def update(tab, *a, **k):
        if tab == "Episodes": raise RuntimeError("planted: the Sheet refused")
        return real(tab, *a, **k)
    monkeypatch.setattr(st, "update", update)
    for _tick in range(3): MG.resume_held()
    assert _lines() == []                                                              # never the same line every tick
    monkeypatch.setattr(st, "update", real)
    for _tick in range(2): MG.resume_held()
    assert len(_lines()) == 1                                                          # once marked: named once

def test_a_video_kept_private_is_not_in_progress(monkeypatch):
    monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: True)
    _held("E_OLD", 30); MG.resume_held()
    from whatifs import owner_view as OV
    assert "E_OLD" not in [x["episode"] for x in OV.today()["in_progress"]]
