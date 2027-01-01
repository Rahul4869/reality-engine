"""Job 120 seam 1: a plot alike an earlier film only in what no retelling can change (its promise, world, colours and opening, job 119's seven marks) buys no retelling and no mend (K80). Offline, made-up stories only."""
import datetime as dt

import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, samestory as SAME, setplan as SPL
from whatifs import telling as TL

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
ONE = {"title": "What If Your Kettle Sang", "wish": "a kettle that sings at dawn", "opening": "thing", "world": "sea", "palette": "warm",
       "paper": {"want": "to find the lost goat", "last": "the goat comes home at noon", "bill": "his last coin", "choice": {"instead": "he sells the boat"}}}


@pytest.fixture(autouse=True)
def _on(setting):
    setting("SAME_STORY_ON", "TRUE"); setting("COMIC_DRAWER", "cutout")


def _earlier():
    s = SAME.shape(ONE)
    SPL._row(CF.PAPER, "F1", NOW, short_id="made", json=SPL._js({"id": "F1", "title": s["title"], "step": "done", "begun": core.iso(NOW), "shape": s}))


IDEA = {"title": "What If Your Kettle Could Sing", "wish": "a kettle that sings at dawn to the sea", "opening": "thing", "world": "sea", "palette": "warm"}
PLOT = {"want": "to open a bakery", "run": {"against": "a frost giant", "place": "a glass tower", "wrong": "the ovens freeze", "turn": "she trades her name", "end": "the tower melts"}}


def test_a_plot_alike_only_in_what_a_retelling_cannot_change_gets_no_retelling(tmp_path, monkeypatch):
    _earlier()
    me = SAME.shape(dict(IDEA, paper=PLOT))
    assert SAME.too_like(me, SAME.history()[0]) == ["premise", "opening", "world", "colours"]      # job 119: alike from outside
    paid = []
    monkeypatch.setattr(TL, "anew", lambda *a, **k: paid.append(1) or "told again")
    monkeypatch.setattr(CW, "spine_step", lambda *a, **k: PLOT)
    purse = CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("E1", str(tmp_path))
    assert SAME.line(IDEA, PLOT, purse, book) == ""      # the order would keep the promise, the world, the colours and the opening: nothing of the likeness can go
    assert SAME.told_anew(dict(IDEA, told_now="told"), PLOT, "told", purse, None, book) == ("told", PLOT) and paid == []


def test_a_plot_alike_also_in_how_it_runs_is_still_told_anew(tmp_path):
    _earlier()
    same_run = dict(PLOT, want=ONE["paper"]["want"], run=dict(PLOT["run"], end=ONE["paper"]["last"]))
    purse = CW.Purse("E2", spent=lambda ep: 0.0, keep=0, stop=1e9)
    assert "another place, another turn, another end" in SAME.line(IDEA, same_run, purse, CW.Book("E2", str(tmp_path)))
