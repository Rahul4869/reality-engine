"""Job 120 seam 4: the seconds that the one look named for a door's no that named none (K83) are bought once a film and must still stand when the cover (K82) waited for our own movement. Offline, WI_FAKE=1."""
import datetime as dt, sys
from whatifs import badsecond as BAD, comicfilm as CF
from tests.test_comicfilm import NOW, road, row      # noqa: F401
from tests.test_cover_over_k82 import broken, drawn, finished, red      # noqa: F401

BARE = "a hand is bent the wrong way (a look)"      # a no that names no second and no mend


def test_the_seconds_bought_for_a_doors_no_survive_a_cover_that_waited(broken, monkeypatch):
    broken.verdicts[:] = []; broken.door += [("fail", {"why": BARE, "faults": [BARE]})] * 12; broken.look[:] = [[13.0]]
    sys.modules["whatifs.comiccheck"].WHERE_Q = "where in it is this?"; real, tries = BAD.cover, []
    def cover(p, script, v, wd, ev, looked=True):
        tries.append([str(f) for f in BAD.faults_of(ev)])
        if len(tries) == 1: raise CF.Waits("a model file of our own movement did not come down: the next job fetches it")
        return real(p, script, v, wd, ev, looked)
    monkeypatch.setattr(BAD, "cover", cover)
    r = CF.run(NOW); assert not r["ok"] and tries and any(f.startswith("at 13 s:") for f in tries[0]), (r, tries)
    asked = len(broken.looked)
    r = CF.run(NOW + dt.timedelta(hours=7)); assert len(tries) >= 2
    assert any(f.startswith("at 13 s:") for f in tries[1]), f"the second try of the cover lost the seconds bought for it: {tries[1]}"
    assert len([w for w, _s in broken.looked[:asked] if w == BARE[:400]]) == 1      # that look was bought once
