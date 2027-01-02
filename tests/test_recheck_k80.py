"""RECHECK K80: a second reading of whatifs/samestory.py on its real road. Offline, made-up stories only."""
from whatifs import comicwrite as CW, telling as TL
from tests.test_samestory_1jan import TOLD, painted, put, story


def test_a_paper_written_before_the_switch_is_not_told_anew_when_it_is_written_again(tmp_path, monkeypatch, setting):
    """A paper whose words were divided before SAME_STORY_ON (a later job, a mend by the law's new points) keeps its story: no new telling, no new plot paid."""
    from tests.test_comicwrite import IDEA, Writer, steps
    setting("COMIC_DRAWER", "cutout"); setting("SAME_STORY_ON", "FALSE")
    put("F1", story())
    monkeypatch.setattr(TL, "shortest_words", lambda: 0)
    monkeypatch.setattr(TL, "first", lambda idea, lost, purse, ask, book: TOLD)
    new = ("A girl sailed away. " * 12).strip()
    plot = painted(run={"against": "a salt queen", "place": "a ship", "wrong": "bells", "turn": "she sings", "end": "the ice breaks"})
    plots = [painted(), plot]
    w = Writer(spine=lambda p: plots.pop(0), telling={"telling": new})
    divided = []

    def cut(text, spine, purse, ask, book):      # as linecut.paper: what the lines show is kept in the Book ("look")
        divided.append(text); book.get("look", purse, lambda: {"text": text})
        return TL.fit(text, [{"say": "A boy had one night.", "who": "", "place": "river", "seen": "water"}]), []
    monkeypatch.setattr(TL, "paper", cut)
    CW.write(dict(IDEA, tell_kind="DANGER"), "E9", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w) == ["spine"] and divided == [TOLD]
    setting("SAME_STORY_ON", "TRUE")
    got = CW.write(dict(IDEA, tell_kind="DANGER"), "E9", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w) == ["spine"] and divided == [TOLD, TOLD] and got[0]["telling"] == TOLD


def test_a_new_plot_that_could_not_be_read_is_not_asked_again_at_the_next_visit(tmp_path, monkeypatch, setting):
    """The story told anew, its plot unreadable twice: the first pair stands, and a later visit of the same film pays for no plot again."""
    from tests.test_comicwrite import IDEA, Writer, steps
    setting("COMIC_DRAWER", "cutout"); setting("SAME_STORY_ON", "TRUE")
    put("F1", story())
    monkeypatch.setattr(TL, "shortest_words", lambda: 0)
    monkeypatch.setattr(TL, "first", lambda idea, lost, purse, ask, book: TOLD)
    monkeypatch.setattr(TL, "paper", lambda text, spine, purse, ask, book: (TL.fit(text, [{"say": "A boy had one night.", "who": "", "place": "river", "seen": "water"}]), []))
    new = ("A girl sailed away. " * 12).strip()
    plots = [painted()]
    w = Writer(spine=lambda p: plots.pop(0) if plots else {"no": "plot"}, telling={"telling": new})
    got = CW.write(dict(IDEA, tell_kind="DANGER"), "E8", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    first = steps(w).count("spine")
    assert got[0]["telling"] == TOLD and steps(w).count("telling") == 1 and first >= 2
    CW.write(dict(IDEA, tell_kind="DANGER"), "E8", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("spine") == first      # a second visit asks and pays nothing
