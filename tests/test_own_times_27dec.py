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


def test_a_scene_made_by_hand_keeps_its_own_seconds_wherever_it_stands():
    lines = [L("one", opens=True), L("SILENCE [he runs, 2]", **{"in": 3}), L("two", **{"in": 6}), L("three")]; quiet = {1: 2.0}
    for start in (10.0, 50.0):
        zero = {}; rest, laid = CF.rests(lines, [0, 2, 3], GOT, start, 3.2, quiet, zero); _x, moved, _p = CF.hold_in(np.ones(320, np.float32), 100, GOT, rest); at = [g["start"] + start + m for g, m in zip(GOT, moved)]
        assert abs(at[0] - start - 0.05) < 0.02 and abs(laid[1] - at[0] - 3) < 0.02 and abs(at[1] - at[0] - 6) < 0.02
        assert rest[1] == 0 and zero["t"] == at[0]      # the line after the scene waits for nothing


def test_a_scene_goes_on_in_the_next_piece_and_may_open_with_a_silence():
    rest, _laid = CF.rests([L("one"), L("two", **{"in": 9})], [0], GOT[:1], 20.0, 1.2, {}, {"t": 15.0}); assert abs(20.0 + 1.2 + rest[0] - 24) < 1e-6
    zero = {}; _r, laid = CF.rests([L("one"), L("SILENCE [a door, 5]", opens=True), L("two", **{"in": 7})], [0], GOT[:1], 0.0, 1.2, {1: 5.0}, zero); assert zero["t"] == laid[1] == 1.0
    assert CF.silence(L("SILENCE [a door, 5]", opens=True)) == 5.0 and CF.silence(L("SILENCE [a door, 5]")) == 4.0
    assert CF.rests([L("one"), L("two", **{"in": 9})], [0], GOT[:1], 20.0, 1.2, {})[0] == [0.0]      # no scene was opened: its second means nothing


def test_a_short_line_is_answered_at_once():
    from whatifs import storyvoice as SV
    lines = [L("No.", who="hero"), L("Yes, you did.", who="Mina"), L("Oh.", who="hero")]; st = CF._story(lines); say = (0.35, 0.8, 0.3)
    at, _clock, _t = SV.lay(st, [(k, l["who"], d) for k, (l, d) in enumerate(zip(lines, say), 1)])
    assert all(0.2 <= at[i + 1] - at[i] - say[i] <= 0.35 for i in (0, 1)), at
