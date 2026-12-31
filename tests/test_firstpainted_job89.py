"""Job 89 part 4 (play 'refused'): while the first painted film's upload is refused, the second painted film is not taken for the first one, so it does not stay private for ever; the first one still goes up private. Offline, WI_FAKE=1."""
import datetime as dt

from tests.test_k25_first_private import NOW, _film, roads  # noqa: F401 - that file's roads, for these tests too
from whatifs import comicfilm as CF, core


def test_the_second_painted_film_is_not_the_first_while_the_first_waits_for_its_upload(roads):
    first = _film("SC0"); core.store().update("Specials", "id", "SC0", {"ts": core.iso(NOW - dt.timedelta(hours=8))})      # made first; YouTube refused its upload, so it has no id yet
    CF.send(_film("SC1"), False, NOW)
    assert [r[0] for r in roads] == ["public road"], roads
    assert not CF.meant_private("SC1")
    CF.send(dict(first, ts=core.iso(NOW - dt.timedelta(hours=8))), False, NOW)
    assert roads[-1] == ("upload", "private", None), "the first one still goes up private for a person to open"
