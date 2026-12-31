"""24 Dec 2026: the one mend of a finished film asks Drive for what the film was made of (storypics.brought). The question itself is run here, before a Drive on this disk: test_mendonce_24dec.py puts its answer in its place. No key, no network, no money."""
from whatifs import storypics as SP, storyshort as ST
from tests.test_lostpaid_24dec import _back, eye, pics, stopped      # noqa: F401 - fixtures

# ------------------------------------------------------------------ a MADE film that is refused for one thing (storypics.brought, asked by storyrun.again before its mend)
def test_what_a_made_film_was_paid_as_is_really_found_in_drive_for_its_mend(stopped, tmp_path):
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); SP.spent(st); d = tmp_path / "mend"; d.mkdir()      # its film is made: the row is closed, the archive still lies there
    assert SP.brought(st, str(d)) is True and set(SP.paid(st, [2.0] * len(ST.shots(st)), str(d))[0]) == had
    e = tmp_path / "none"; e.mkdir(); assert SP.brought(dict(st, id="another-story"), str(e)) is False

def test_a_fault_in_the_asking_is_told_by_its_kind_and_never_as_a_drive_that_was_not_asked(stopped, tmp_path, monkeypatch):
    from whatifs import storymask as MASK
    said = []; monkeypatch.setattr(SP, "log", lambda t, *a, **k: said.append(t)); monkeypatch.delattr(MASK, "_in_store")
    d = tmp_path / "d"; d.mkdir(); assert SP.brought(stopped, str(d)) is False
    assert len(said) == 1 and all("AttributeError" in t and "Drive was not asked" not in t for t in said)
