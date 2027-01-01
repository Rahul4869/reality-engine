"""Job 120 seam 4: the void row that the cover road writes ("its bad seconds are covered": no further look) is read by the door's sweep as a film that waits for its judge. Offline, WI_FAKE=1."""
import datetime as dt
from whatifs import badsecond as BAD, comicfilm as CF, publicdoor as DOOR
from tests.test_comicfilm import NOW, road, row      # noqa: F401
from tests.test_cover_over_k82 import HAND, broken, drawn      # noqa: F401


def test_a_covered_film_the_pipeline_held_is_never_judged_again_nor_sent(broken, monkeypatch):
    broken.verdicts[:] = []; broken.door += [("fail", {"why": HAND, "faults": [HAND]})] * 12; real = BAD.file_faults
    monkeypatch.setattr(BAD, "file_faults", lambda path, rec, seconds, made=False: [(40.0, "at 40 s: black: the picture is black")] if made else real(path, rec, seconds))
    r = CF.run(NOW); assert not r["ok"] and broken.up == []
    fid = r["id"]; broken.door[:] = []; asked = len([c for c in broken.calls if c[0] == "door"])      # the door's judge would now say yes to the covered file
    later = NOW + dt.timedelta(hours=3); DOOR.sweep(later)
    assert len([c for c in broken.calls if c[0] == "door"]) == asked, "the door's sweep bought a look at a film the cover road held for good"
    assert DOOR.verdict(fid)[0] != "pass" and CF.unsent(later) is None and broken.up == []
