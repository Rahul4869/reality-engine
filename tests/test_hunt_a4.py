"""Hunt A 4: the day of a film whose upload answer was lost stays taken."""
import datetime as dt
from whatifs import comicfilm as CF, core, manage as MG
from tests.test_comicfilm import NOW


def test_the_next_film_does_not_get_the_day_of_one_whose_answer_was_lost(setting):
    day = lambda at: core.parse_iso(at).astimezone(MG.ET).date()
    first = CF.publish_slot(NOW, but="SC1")      # the first film's upload is sent with this hour; its answer is lost, so its row has no video id
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC1", "kind": CF.KIND, "format": CF.FORMAT, "title": "A", "status": CF.SENDING, "file": "drive:a"}])
    CF._try("SC1", {"n": 0, "after": core.iso(NOW + dt.timedelta(hours=24)), "first": core.iso(NOW), "title": "A", "at": first}, NOW)
    second = CF.publish_slot(NOW, but="SC2")
    assert day(second) != day(first), (first, second)
