"""JOB 105 items 3 and 5 (1 Jan 2027): a shared machine month keeps a second and third piece for a film strangers watch; a film's little stories are asked again after a failure, with an end. Offline, WI_FAKE=1."""
import datetime as dt, json, os

from whatifs import core, publish as PUB, scenecut as SC
from whatifs import governor as G, paintalive as PA
from tests.test_job88_pieces import LID, NOW, _add_long, _mk
from tests.test_sceneshort_27dec import _rich_film


# ------------------------------------------------------------------ 3. a shared month: the 2nd and 3rd piece only for a film strangers watch
def _shared(monkeypatch, film_views=0, first_views=0):
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(G, "long_first", lambda: True)
    monkeypatch.setattr(PA, "spare_usd", lambda *a, **k: 1000.0)      # the machine money check alone would let it through
    monkeypatch.setattr(SC, "views", lambda ep: film_views if ep == LID else first_views)


def test_in_a_shared_month_a_second_piece_is_not_begun_for_a_film_no_stranger_watches(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=10); _add_long(pub); day3 = pub + dt.timedelta(days=3, minutes=1)
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    _shared(monkeypatch); assert SC.room(day3) == 3
    assert SC.due(day3) == ""      # its pieces would order the machine with dollars that are another film's
    _shared(monkeypatch, film_views=SC.AGAIN_VIEWS); assert SC.due(day3) == LID      # strangers watch the film
    _shared(monkeypatch, first_views=SC.AGAIN_VIEWS); assert SC.due(day3) == LID     # or its first piece
    _shared(monkeypatch); monkeypatch.setattr(PA, "by_machine", lambda: False); assert SC.due(day3) == LID      # a month not shared: on its day, never waiting for views
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}, {"ep": "SH2", "scene": 4, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    _shared(monkeypatch); assert SC.due(pub + dt.timedelta(days=5, minutes=1)) == ""      # the third the same
    SC._keep(LID, {"made": [], "now": None, "no": ""}, NOW); assert SC.due(day3) == LID      # its first piece is never held


def test_the_door_of_a_cold_film_keeps_the_same_guard(setting, monkeypatch):
    from whatifs import longcold as LC
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=10); _add_long(pub); day1 = pub + dt.timedelta(days=1)      # before the second's own day: only the door could begin it
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    monkeypatch.setattr(LC, "scene_for", lambda: LID)
    _shared(monkeypatch); assert SC.due(day1) == ""
    _shared(monkeypatch, film_views=SC.AGAIN_VIEWS); assert SC.due(day1) == LID
