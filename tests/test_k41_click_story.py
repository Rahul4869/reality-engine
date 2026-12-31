"""JOB K41, the click and the story: one test for each craft thought, that it stands in the order really sent to its maker. Offline, made-up stories only."""
import pytest
from whatifs import comicidea as CI, comicwrite as CW, core, loudcover as LC, models as M, telling as TL
from tests.test_telling_29dec import Ask, IDEA, purse


@pytest.fixture(autouse=True)
def _on(setting): setting("TELL_KINDS_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE")


def _asks(tmp_path, name, read):
    """The asks of one story told from its bare idea, the listener answering `read`."""
    story = " ".join(["He walks on and she laughs at him."] * (TL.shortest_words() // 7 + 3))
    mend = {"old": "He walks on and she laughs at him.", "new": "He stops and she is gone."}
    ask = Ask(telling={"telling": story}, telling_reader=read, telling_mend=mend)
    assert TL.tell(IDEA, {}, purse(), ask, CW.Book(name, str(tmp_path / name)))
    return ask.log


def _teller(tmp_path, name): return _asks(tmp_path, name, {"stop": "", "why": "", "know": "", "clear": True, "stay": True})[0]["system"]


def test_the_first_thing_that_comes_to_mind_is_turned_by_idea_writer_and_teller(tmp_path):
    for order in (CI._idea_system(), _teller(tmp_path, "T1")):
        assert "The first version that comes to mind he has seen: turn one thing in it." in order
        assert order.count("gives him something") == 0      # the older half sentence said the same thing a second time


def test_the_listener_learns_early_what_is_coming_and_by_when(tmp_path):
    for order in (CI._idea_system(), _teller(tmp_path, "E1")): assert "a wait whose end he can see, he sits through" in order


def test_the_next_want_opens_before_this_one_is_settled_for_the_teller_and_for_whoever_mends_it(tmp_path):
    assert "until the end a next worry or want opens before this one settles" in _teller(tmp_path, "G1")
    log = _asks(tmp_path, "G2", {"stop": "He walks on and she laughs at him.", "why": "nothing new", "know": "", "clear": True, "stay": True,
                                 "stretches": [{"n": 1, "got": "", "want": "", "new": False}]})
    mend = next(c["system"] for c in log if c["step"] == "telling_mend")
    assert "better than a listener would guess" in mend and "unless it is the last, a new worry or want is open" in mend


def test_the_teller_is_told_how_a_machine_talks_and_why_the_listener_leaves(tmp_path):
    order = _teller(tmp_path, "H1")
    for said in ("He hears it once, from a person", "it was not this, it was that", "no wise line to close a moment", "a machine talking, and he leaves"): assert said in order, said


def test_the_first_sentence_is_heard_before_the_thumb_moves(tmp_path):
    assert "short enough to be heard before his thumb moves" in _teller(tmp_path, "F1")


def test_nothing_before_the_end_sounds_like_an_end(tmp_path):
    assert "nothing sooner that sounds like one: at that sound he leaves" in _teller(tmp_path, "N1")
    assert "nothing sooner that sounds like one" in CW.plot_law() and "nothing sooner that sounds like one" in CW.plot_law(own=True)


def test_the_cover_writer_keeps_everything_but_the_face_the_thing_and_the_word_quiet(monkeypatch):
    seen = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **kw: seen.append(prompt) or {"ideas": []})
    LC.ideas({"id": "K41-C", "title": IDEA["title"]}, {"title": IDEA["title"], "paper": {"tell_kind": "POWER"}, "lines": [{"say": "The river stood.", "seen": "a river stands up"}]}, None)
    assert "a thumb reads faces, the one impossible thing and the words" in seen[0]
