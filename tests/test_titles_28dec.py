"""A title says no at most once and never stands among sermons (28 Dec 2026)."""
from whatifs import clickrules as CK


def test_two_negatives_are_refused():
    assert "it says no twice: say it without a negative" in CK.title_faults("What If Not Even a GOD Could Say NO to You?")


def test_a_sermons_word_is_refused():
    assert "it stands among sermons: say it with another word" in CK.title_faults("What If Even GODS Had to OBEY You?")


def test_a_plain_command_passes():
    assert CK.title_faults("What If You Could Command a GOD With One Word?") == []


def test_the_order_to_write_it_again_asks_for_a_childs_first_reading():
    assert "A twelve-year-old understands it at the first reading." in CK.TITLE_ASK
