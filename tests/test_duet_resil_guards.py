"""JOB 19 item 12: desk 8 - the release step reads YouTube's privacy unguarded (publish.yt_status raises ValueError on an HTML error page); job 6 -
PREPROD_JOB_MAX_HOURS had no upper bound (a Sheet value of 6 outlasts preprod.yml's 330-minute job). Fake mode, nothing outside is called."""
import time
import pytest
from whatifs import core, manage as MG, preprod as PP, models as MD


def test_an_unreadable_youtube_answer_never_stops_the_release_or_the_tick(monkeypatch):
    core.store().append("Episodes", [{"episode_id": "EPREL1", "status": "SCHEDULED", "yt_id": "vidR", "slot_et": core.iso(), "title": "A case"}])
    def page(vid): raise ValueError("Expecting value: line 1 column 1 (char 0)")       # YouTube's HTML error page read as JSON
    monkeypatch.setattr(MG.PUB, "yt_status", page)
    assert MG.release("EPREL1") is None                                                  # no raise: the release waits for the next tick
    e = next(r for r in core.store().rows("Episodes") if r["episode_id"] == "EPREL1")
    assert e["status"] == "SCHEDULED"


@pytest.mark.parametrize("cell,most_h", [("6", 5.0), ("24", 5.0), ("5", 5.0), ("2", 2.0)])
def test_the_preprod_guard_never_outlasts_its_job(monkeypatch, cell, most_h):
    core.set_setting("PREPROD_JOB_MAX_HOURS", cell)
    monkeypatch.setattr("whatifs.publicdoor.may_start", lambda kind: (True, ""))          # C2 (22 Dec): the early writing asks the door first (its own test: tests/test_c2_long_stop.py)
    seen = {}
    monkeypatch.setattr(PP, "due", lambda: "2026-12-12T14:00:00Z")
    from whatifs import preview as PV
    monkeypatch.setattr(PV, "run", lambda mode=None: seen.setdefault("left_s", MD.PREPROD["deadline"] - time.time()) and {"ok": True})
    PP.run()
    assert seen["left_s"] <= most_h * 3600 - 900 + 5 and seen["left_s"] >= most_h * 3600 - 900 - 60, seen
