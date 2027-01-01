"""Job 115 (hostile reading of update 3), finding: on the road of our own movement a further Short takes what is over although the month still wants one more long film. RED until mended. No key, no network."""
import datetime as dt

from whatifs import comicfilm as CF, governor as G, paintalive as PA, scenecut as SC

NOW = dt.datetime(2027, 1, 10, 12, 0, tzinfo=dt.timezone.utc)


def _road(monkeypatch, n, wanted, over):
    """The own road; the money carries n films, the month's plan wants `wanted`, `over` rupees stand once those n have theirs."""
    monkeypatch.setattr(G, "long_first", lambda: True)
    monkeypatch.setattr(SC, "free_most", lambda: 1)
    monkeypatch.setattr(PA, "planned", lambda: True)
    monkeypatch.setattr(PA, "own_only", lambda: True)
    monkeypatch.setattr(PA, "by_machine", lambda: False)
    monkeypatch.setattr(G, "costs_unread", lambda: False)
    monkeypatch.setattr(G, "short_held", lambda now=None: False)
    monkeypatch.setattr(SC, "_after_firsts", lambda now: (n, n, True, 0.0, over))
    monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: n if pace else wanted)
    monkeypatch.setattr(G, "_pace_left", lambda now, days: 30)
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0)
    monkeypatch.setattr(SC, "_film_stop", lambda lid: 1500.0)


def test_a_further_short_waits_while_the_month_still_wants_a_film(monkeypatch):
    # money carries 1 film, the plan wants 3: the Rs 900 over are the next film's, as carried's own rule says ("what is left over waits for a further film first")
    _road(monkeypatch, n=1, wanted=3, over=900.0)
    assert SC.carried("FILM1", NOW) is False


def test_once_no_further_film_can_be_paid_the_short_may_come(monkeypatch):
    # n = 0 films are carried at all: what is over becomes Shorts (this one is green today and must stay green)
    _road(monkeypatch, n=0, wanted=3, over=900.0)
    assert SC.carried("FILM1", NOW) is True
