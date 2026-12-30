"""26 Dec 2026: the long film without Shorts goes before no judge. It must never be public by itself: private, the desk's look, public by hand."""
import datetime as dt
from whatifs import core, publicdoor as DOOR, publish as PUB, setfilm as SF
from tests.test_alonelong_25dec import job, leaf, one, row, NOW      # noqa: F401 - fixtures
from tests.test_set_film import made      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture

def test_the_long_film_without_a_judge_stays_private_until_somebody_opens_it_by_hand(one, monkeypatch):
    from whatifs import hdgate as HG
    asked = []; monkeypatch.setattr(DOOR, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "_judge", lambda: lambda fid, kind, path: asked.append(fid) or ("pass", {}))      # the friendliest judge there could be
    assert job()["ok"]; assert row()["status"] == DOOR.NO_VERDICT; DOOR.sweep(NOW); assert asked == [] and SF.unsent() == []      # made, not sent: nobody takes it
    sent = []; up = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(k["privacy"]) or up(*a, **k)); assert SF.run(NOW)["ok"]; vid = row()["yt_id"]; assert vid and sent == ["private"]
    for h in range(0, 24 * 15, 12):
        t = NOW + dt.timedelta(hours=h); DOOR.sweep(t); DOOR.sweep_private(t); HG.tick(t); SF.run(t) if SF.due(t) else None
    assert asked == [] and sent == ["private"] and PUB.yt_read(vid)["privacy"] == "private" and row()["status"].startswith("PRIVATE") and HG.row(vid) is None
