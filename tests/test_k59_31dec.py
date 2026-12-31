"""JOB K59 (31 Dec 2026, order 1738): before a new film is begun, every key it needs is there and answers. No key, no network."""
import datetime as dt

from tests.test_comicfilm import NOW, bought_drawings, paper, road      # road, bought_drawings: fixtures
from whatifs import comicfilm as CF, core, notify as NT, preflight as PRE

DEAD = (False, "key FAL_KEY: MISSING (GitHub Actions secret)")


def _live(monkeypatch, answer):
    asked, mails = [], []
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PRE, "check", lambda need_voice=True: asked.append(need_voice) or answer); monkeypatch.setattr(NT, "mail", lambda *a, **k: mails.append(k["html"]))
    return asked, mails


def test_no_film_is_begun_while_a_key_is_dead_and_he_is_told_once_a_day(road, monkeypatch):
    asked, mails = _live(monkeypatch, DEAD); before = len(paper())
    got = CF._film(NOW, False); assert not got["ok"] and "FAL_KEY" in got["skipped"] and len(paper()) == before and not road.calls, (got, road.calls)
    CF._film(NOW, False); assert len(mails) == 1 and "FAL_KEY" in mails[0] and asked == [False, False]
    assert CF._film_due(NOW) == "" and CF._film_due(NOW + dt.timedelta(days=1)) == "film"      # no machine starts for it again today; tomorrow it is checked anew


def test_a_film_already_begun_goes_on(road, monkeypatch):
    p = CF.begin(NOW); assert p
    asked, _mails = _live(monkeypatch, DEAD); monkeypatch.setattr(CF, "make", lambda *a: (_ for _ in ()).throw(CF.Waits("the next hour goes on from here")))
    got = CF._film(NOW, False); assert got.get("waits") and asked == []


def test_a_film_is_begun_when_all_answers(road, monkeypatch):
    asked, mails = _live(monkeypatch, (True, "")); monkeypatch.setattr(CF, "make", lambda *a: (_ for _ in ()).throw(CF.Waits("the next hour goes on from here")))
    assert CF._film(NOW, False).get("waits") and asked == [False] and mails == [] and CF.current()
