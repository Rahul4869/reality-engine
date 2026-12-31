"""31 Dec 2026: a story audit run as it is written (winners against flops of the same channels, 75 channels, 3,155 long films) found one steady difference in titles: what YOU ARE beats what you suddenly get."""
from whatifs import clickrules as CK, comicidea as CI

def _told(s): return "YOU ARE" in s and "suddenly get" in s and ("nobody can picture what the story will be" in s or "the story not to be guessed" in s)


def test_the_idea_writer_and_the_title_mender_know_what_was_measured(monkeypatch):
    assert _told(CI._IDEA_SYSTEM_NEW) and _told(CK.TITLE_ASK)
    monkeypatch.setattr(CI.W, "on", lambda *a, **k: True)
    assert _told(CI._idea_system())
    monkeypatch.setattr(CI.KIND, "one", lambda *a, **k: "one kind")
    assert _told(CI._idea_system())      # the order for painted films keeps the line too


def test_the_orders_stay_short():
    assert len(CK.TITLE_ASK) < 800 and len(CI._IDEA_SYSTEM_NEW) < 5000


def test_the_teller_knows_which_openings_won():
    from whatifs import telling as TL
    assert "calm under something mighty won twice as often" in TL.law() and "a gift just won never did" in TL.law()
