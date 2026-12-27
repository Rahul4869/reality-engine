"""A paper that carries its own times (its lines have "at"): the words land on their second, the time between them stays for the deed; a paper without them is laid as before."""
import numpy as np
from tests.test_comicfilm import road      # noqa: F401  (a fixture)
from whatifs import comicfilm as CF

L = lambda say, at=None, **k: dict({"say": say, "who": ""}, **({} if at is None else {"at": at}), **k)
GOT = [{"start": 0.05, "end": 1.0}, {"start": 1.2, "end": 2.2}, {"start": 2.4, "end": 3.0}]


def test_words_land_on_their_second_and_silent_lines_too():
    lines = [L("one", 10), L("SILENCE [he looks, 2]", 13), L("two", 17), L("three", 17.5), L("four", 40)]; quiet = {1: 2.0}
    rest, laid = CF.rests(lines, [0, 2, 3], GOT, 10.0, 3.2, quiet); x, moved, put = CF.hold_in(np.ones(320, np.float32), 100, GOT, rest)
    starts = [g["start"] + 10.0 + m for g, m in zip(GOT, moved)]
    assert abs(starts[1] - 17) < 0.02 and laid == {1: 13}
    assert starts[2] > 17.5 and rest[1] == 0      # its words ran longer than their time: the next line follows at once
    assert abs(10.0 + 3.2 + put - 40) < 0.03 and abs(len(x) / 100 - 3.2 - put) < 0.02      # and the next piece begins on its own second again


def test_a_paper_without_times_is_laid_as_before():
    lines = [L("one", hold=0.5), L("SILENCE [rain, 1.5]"), L("SILENCE [a cup, 9]"), L("two"), L("three", hold=1.0)]; quiet = {i: s for i, l in enumerate(lines) if (s := CF.silence(l)) is not None}
    assert quiet == {1: 1.5, 2: 4.0}
    rest, laid = CF.rests(lines, [0, 3, 4], GOT, 2.0, 3.2, quiet)
    assert [round(r, 6) for r in rest] == [6.0, 0.0, 1.0] and laid == {1: 3.5, 2: 5.0}


def test_a_wrong_time_is_no_time_and_a_long_silence_needs_one():
    assert [CF.at_of(x) for x in (L("a"), L("a", "x"), L("a", -1), L("a", float("nan")), L("a", 0), None)] == [None, None, None, None, 0.0, None]
    assert CF.silence(L("SILENCE [the table, 5]", 559)) == 5.0 and CF.silence(L("SILENCE [the table, 5]")) == 4.0


def test_the_whole_road_keeps_the_times(road, monkeypatch, tmp_path):
    import os
    import soundfile as sf
    from whatifs import setfilm as SF
    for m, n in ((CF, "_pays"), (CF, "_keep"), (SF, "_store"), (SF, "_clock")): monkeypatch.setattr(m, n, lambda *a, **k: None)
    lines = [L("Bus now", 0), L("SILENCE [all stops, 0.9 s]", 3), L("What if every rule became law", 5), L("SILENCE [he looks, 5 s]", 9), L("Hands off my cake", 15.5)]
    got = CF.speak({"id": "SC-T", "flags": {}}, lines, str(tmp_path)); W = got["clock"]["words"]
    assert [round(W[x["first"]]["t0"], 1) for x in got["clock"]["lines"]] == [0.0, 3.0, 5.0, 9.0, 15.5]      # the voice of the test speaks 2.5 s a line, one every 3 s
    assert abs(sf.info(os.path.join(str(tmp_path), "voice.wav")).duration - got["seconds"]) < 0.02 and 18 < got["seconds"] < 19
    assert road.calls == [("voice", 3)]      # nothing more is bought
