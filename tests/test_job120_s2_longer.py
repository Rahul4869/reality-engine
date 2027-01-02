"""Job 120 seam 5: a paper being written on the version before had its telling told longer (paid, kept in its book as "telling_long", once more as "telling_long2") and its words divided from that longer one.
The new code tells longer only under the fewest words a film takes (K83); the book is still the book: the telling its words were divided from is taken again, never the short first one. Offline, invented words."""
import pytest

from whatifs import comicwrite as CW, telling as TL


def words(n, thing): return " ".join(f"The {thing} rose over the roofs." for _ in range(n // 5 + 1)).split()[:n]


class Ask:
    def __init__(self): self.log = []
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append(step)
        if step == "telling_reader": return {"stop": "", "why": "", "know": "what the kettle does next"}
        return {}


@pytest.fixture(autouse=True)
def _on(setting): setting("TELLING_ON", "TRUE")


def purse(): return CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9)


@pytest.mark.parametrize("second", [False, True])
def test_a_book_begun_on_the_version_before_keeps_the_longer_telling_it_paid_for(tmp_path, second):
    first = " ".join(words(TL.least_words() + 10 if second else (TL.least_words() + TL.shortest_words()) // 2, "kettle"))      # long enough for a film now, too short for the version before: it was told longer
    longer = " ".join(words(int(CW.seconds()[0] * CW.WPS) - 20 if second else TL.shortest_words() + 40, "lantern")); longest = " ".join(words(TL.shortest_words() + 120, "ladder"))      # under the full length after one go: the version before told it longer once more
    book = CW.Book("E1", str(tmp_path / "E1"))
    for key, text in (("telling", first), ("telling_long", longer), *((("telling_long2", longest),) if second else ()), ("told_act1", {"lines": []})): book.get(key, purse(), lambda t=text: t)
    ask = Ask(); got = TL.tell({"title": "The Kettle That Flew", "wish": "a kettle that flies"}, {"rule": "it flies when nobody looks"}, purse(), ask, book)
    assert "telling" not in ask.log and "telling_long" not in ask.log      # nothing is told again
    assert ("ladder" if second else "lantern") in got and "kettle rose" not in got      # the telling its words were divided from, as the version before went on with it
