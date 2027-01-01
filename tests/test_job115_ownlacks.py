"""Job 115 (hostile reading of update 3), finding: ownfilm.order returns without "lacks" when not one view could be made a picture, and ownfilm.step then reads known["lacks"]: a KeyError, not the
film's own road for scenes without a clip (the camera over the painting, or the wait of _whole). RED until mended. No key, no network; everybody is invented."""
import pytest

from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_ownfilm_2jan import READS, film      # noqa: F401 - a fixture
from whatifs import comicfilm as CF, ownfilm as OF, paintalive as PA


def test_a_film_whose_views_cannot_be_made_pictures_takes_its_own_road_and_never_breaks(film, monkeypatch):      # noqa: F811
    p, s, wd, desk = film(4); desk.reader = READS
    def broken(x, wd, out): raise OSError("the painting is not there")
    monkeypatch.setattr(PA, "picture", broken)
    try: OF.step(p, s, None, wd, **desk.how)
    except CF.Waits: pass      # its own road: it waits, and says why
    except KeyError as e: pytest.fail(f"the film's step broke on a missing key {e}: no road of its own was taken")
