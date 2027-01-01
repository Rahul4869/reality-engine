"""Job 120 seam 2: two films in the making, the elder has paid nothing yet (its first order is out at half price, billed only when it answers): the younger one's ask still leaves the elder its money."""
from whatifs import comicfilm as CF, core, governor as G, outbook as OB, setplan as SPL


def test_the_elder_that_has_paid_nothing_yet_keeps_its_money_from_the_younger(monkeypatch):
    """Rs 1,000 left; the elder has paid nothing and may cost 700, the younger has paid 200."""
    films = [{"id": "SCELD"}, {"id": "SCYOUNG"}]; paid = {"SCELD": 0.0, "SCYOUNG": 200.0}
    monkeypatch.setattr(G, "road", lambda name: CF); monkeypatch.setattr(CF, "open_films", lambda: films); monkeypatch.setattr(CF, "_had", lambda fid: paid.get(fid, 0.0)); monkeypatch.setattr(CF, "stop", lambda p, *a: 700.0)
    monkeypatch.setattr(CF, "_line", lambda: []); monkeypatch.setattr(G, "S", lambda k, t=str: {"COMIC_ON": True, "SET_ON": False}.get(k, core.S(k, t)))
    monkeypatch.setattr(OB, "others_inr", lambda **k: 0.0); monkeypatch.setattr(OB, "held", lambda ref: ({}, set())); monkeypatch.setattr(G, "begun_shorts", lambda now=None: []); monkeypatch.setattr(G, "production_room_inr", lambda: 1000.0)
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(G, "long_kept", lambda now=None, **k: 2); monkeypatch.setattr(SPL, "alone", lambda: None)
    assert G.film_room_inr("SCYOUNG") == 300.0      # the elder's 700 are kept from the younger, as they are once it has paid a rupee
    assert G.film_room_inr("SCELD") == 1000.0      # the elder asks first
    assert G.film_room_inr() == 1000.0      # both stand among the films long_kept keeps for: not taken twice
