"""JOB 90: the long film's writer held to today's plan. Made-up stories only."""
import json, os, re
import pytest
from whatifs import comicwrite as CW, comicfilm as CF, filmlaws as FL, core
from tests import test_comicwrite as T


@pytest.fixture(autouse=True)
def plan(monkeypatch): monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0))


def cell(monkeypatch, **cells):
    had = {k: v[0] for k, v in core.DEFAULTS.items()}
    monkeypatch.setattr(core, "settings", lambda refresh=False: dict(had, **cells))


# A: the length comes from comicfilm.SECONDS
def test_a_the_length_and_the_order_come_from_the_films_seconds(monkeypatch, tmp_path):
    assert CW.order_s() == (540, 600) and CW.all_words() == (1344, 1848)
    lines = T.good() * 2; assert any("not 480 to 660" in f for f in CW.counts(lines, CW.estimate(lines)))
    seen = []
    class W(T.Writer):
        def __call__(self, role, prompt, **kw): seen.append((kw["step"], kw["system"])); return super().__call__(role, prompt, **kw)
    CW.run(T.IDEA, "A1", ask=W(), spent=lambda ep: 0.0, work=str(tmp_path))
    words = next(s for k, s in seen if k == "words")
    assert "540 to 600 seconds" in words and "8 to 11 minutes" in words and "9 to 14" not in words and "1,340 to 1,850 words" in CW.law() and "540 to 840" not in CW.law()


def test_a_a_stage_film_is_told_it_is_jointed_people_who_do_things(monkeypatch):
    assert "drawn comic" in CW._system(CW.SPINE)
    cell(monkeypatch, COMIC_DRAWER="stage"); s = CW._system(CW.SPINE)
    assert "jointed people who DO things" in s and "camera stands still" in s and "drawn comic:" not in s
