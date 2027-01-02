"""Job 120 seam 2: two films in the making (K79). The younger one's half-price pictures are out; its rest is over, but the eldest takes every job until it rests again. The hours it waited for its TURN are no
hours it waited for its PICTURES: they never make it buy the rest at the full price (sellers.PIC_WAIT_MOST_H). Fake mode, the film's making stood in."""
import datetime as dt, json

import pytest

from whatifs import comicfilm as CF, core, models as M, sellers as SL, setfilm as SF

NOW = dt.datetime(2026, 12, 2, 9, 0, tzinfo=dt.timezone.utc)
H = dt.timedelta(hours=1)


def idea(k): return {"ts": core.iso(NOW - dt.timedelta(days=9 - k)), "kind": "comicidea", "id": f"idea-{k}", "json": json.dumps({"title": f"Film {k}", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})}


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    setting("COMIC_ON", "TRUE"); setting("COMIC_FILMS_MONTH", "28"); setting("COMIC_WEEK_FIRST", "7"); setting("COMIC_WEEK_THEN", "7"); setting("COMIC_OPEN_MOST", "2"); setting("COMIC_LINE", "0")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); core.store().append("Stories", [idea(k) for k in range(4)])
    how = {}
    def make(p, wd, now, have=None): raise how.get(p["title"], lambda: M.BatchLater("its order is out"))()
    monkeypatch.setattr(CF, "make", make)
    return how


def films(): return {p["title"]: p for p in CF.open_films()}


def test_the_younger_film_counts_only_the_hours_it_waited_for_its_pictures(road):
    how = road
    how["Film 1"] = lambda: SL.PictureLater("its paintings are out at half price")
    CF.run(NOW); assert set(films()) == {"Film 0", "Film 1"} and films()["Film 1"].get("pic_since")      # the eldest's order is out; the younger one's pictures are ordered
    how["Film 0"] = lambda: CF.Waits("the next job goes on with it")      # from here on the eldest takes every job: it never rests
    for h in range(4, 46, 2): CF.run(NOW + h * H); assert CF.current()["title"] == "Film 0"
    del how["Film 0"]; del how["Film 1"]
    CF.run(NOW + 46 * H)      # the eldest's order is out again: the younger one is carried
    waited = float(films()["Film 1"].get("pic_waited_h") or 0)
    assert waited <= CF.ORDER_REST_H + SF.GAP_H, waited      # its rest and one gap between two jobs, not the two days the eldest took
    assert waited < SL.PIC_WAIT_MOST_H
