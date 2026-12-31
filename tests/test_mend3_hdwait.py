"""MEND3 M7 (Duet R12): a Short WAITING on the HD gate since before a long pause is kept private at the first ticks after a Resume, marked once; a young one is finished as before. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs import core, hdgate as HG

def _wait(vid, days, fmt="%Y-%m-%dT%H:%M:%SZ"):
    up = core.now_utc() - dt.timedelta(days=days)
    core.store().append(HG.TAB, [{"vid": vid, "kind": "short", "uploaded": up.strftime(fmt), "cap_min": 30, "ai": "TRUE", "state": HG.WAITING,
                                  "public_at": "", "hd": "", "minutes": "", "note": ""}])

def test_a_30_day_old_waiting_short_is_kept_private_and_marked_once_a_young_one_is_finished(monkeypatch):
    seen = []; monkeypatch.setattr(HG, "finish", lambda vid, wait_s=0, now=None: seen.append(vid) or (HG.PUBLIC, 1, ""))
    writes = []; real = HG._set; monkeypatch.setattr(HG, "_set", lambda vid, **kw: writes.append(vid) or real(vid, **kw))
    _wait("vOld", 30); _wait("vZ", 30, "%Y-%m-%dT%H:%M:%S.000Z"); _wait("vNew", 0.01)
    for _tick in range(3): HG.tick()
    assert seen == ["vNew", "vNew", "vNew"] and sorted(writes) == ["vOld", "vZ"]          # the old ones: never finished, marked once each
    old = HG.row("vOld")
    assert old["state"] == HG.WAITING and old["note"] == HG.OLD_NOTE                       # kept: its row stands, nothing deleted

def test_the_cell_at_0_finishes_every_age_as_before(monkeypatch, setting):
    setting("CARD_OLD_DAYS", "0"); seen = []
    monkeypatch.setattr(HG, "finish", lambda vid, wait_s=0, now=None: seen.append(vid) or (HG.PUBLIC, 1, ""))
    _wait("vOld", 30); HG.tick()
    assert seen == ["vOld"]
