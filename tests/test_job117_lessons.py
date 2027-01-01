"""Job 117: eight lessons of a hand-made film, each with a test that is red without it. Offline; every word, name and number here is made up."""
import os

import pytest

from whatifs import shortab as AB


# ------------------------------------------------------------------ lesson 4: the finished sound gets up to seven tries, and the best stays
def test_level_tries_up_to_seven_times_and_keeps_the_best(tmp_path, setting, monkeypatch):
    for k, v in (("SHORT_LUFS", "-14"), ("SHORT_TRUE_PEAK_DB", "-1")): setting(k, v)
    f = tmp_path / "film.mp4"; f.write_bytes(b"first")
    runs = []
    def fake_run(cmd, **kw):
        out = cmd[-1]; runs.append(out); open(out, "wb").write(f"try{len(runs)}".encode())
    reads = iter([(-20.0, -3.0)] + [(-17.0, -3.0)] * 5 + [(-14.2, -1.5)])      # the file, then five tries too quiet, the sixth right
    monkeypatch.setattr(AB.subprocess, "run", fake_run); monkeypatch.setattr(AB, "loudness", lambda p: next(reads))
    assert AB.level(str(f)) == -14.2
    assert len(runs) == 6 and f.read_bytes() == b"try6"
    assert not [p for p in os.listdir(tmp_path) if "_level" in p]


# ------------------------------------------------------------------ lesson 5: a caption group never ends on a small word when a better break lies one word away
def _words(text): return [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(text.split())]


def test_a_short_caption_group_never_ends_on_a_small_word():
    gs = AB._sentence_groups(_words("he ran to the old mill."), 2)
    assert not [g for g in gs[:-1] if AB._small_end(g)], [[x["w"] for x in g] for g in gs]
    assert [" ".join(x["w"] for x in g) for g in AB._sentence_groups(_words("big dogs bark loud."), 2)] == ["big dogs", "bark loud."]      # nothing small: as before


def test_the_long_films_captions_never_end_a_chunk_on_a_small_word():
    from whatifs import render as RN
    cs = RN.srt_chunks(_words("the cook dropped her pot in the soup on a floor and then she laughed"), 7)
    assert not [c for c in cs[:-1] if AB._small_end(c)], [[x["w"] for x in c] for c in cs]
    assert sum(len(c) for c in cs) == 15 and max(len(c) for c in cs) <= 8


# ------------------------------------------------------------------ lessons 1 and 2: a dull blow never lies on a word's beginning; before a great blow everything else is quiet
import numpy as np      # noqa: E402

from whatifs import stagesound as SO      # noqa: E402


def test_a_dull_blow_moves_off_the_beginning_of_a_word_and_a_bright_click_stays():
    starts = [1.0, 1.5]
    assert SO.off_word(1.05, "thud", starts) == pytest.approx(1.12)      # inside the word's first 0.12 s: to the first free place
    assert SO.off_word(1.05, "finger_snap", starts) == 1.05      # a bright click stays
    assert SO.off_word(1.3, "thud", starts) == 1.3      # not on a word's beginning
    assert SO.off_word(1.45, "boom", [1.44, 1.56, 1.68]) == 1.45      # no free place within 0.2 s: it stays


def _files(tmp_path, r=48000, secs=3.0, word_at=1.0):
    import soundfile as sf
    n = int(secs * r); t = np.arange(n) / r
    voice = np.where((t >= word_at) & (t < word_at + 0.4), 0.3 * np.sin(2 * np.pi * 220 * t), 0.0)
    mix = tmp_path / "mix.wav"; sf.write(str(mix), np.stack([voice, voice], 1).astype(np.float32), r); sf.write(str(tmp_path / "mix_voice.wav"), voice.astype(np.float32), r)
    return str(mix)


def test_the_lifted_mix_lays_a_dull_blow_after_the_words_beginning(tmp_path, monkeypatch):
    from whatifs import storysound as SS
    monkeypatch.setattr(SS, "stroke", lambda name, x, pitch=0: 0.0)
    mix = _files(tmp_path); x = np.zeros(int(0.2 * SS._SR)); x[0] = 1.0
    SO.LAST.update(blows=[{"t": 1.0, "name": "thud", "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": x, "build": False}], hush=None)
    out = SO.lift(mix)
    assert out and out[0][0] >= 1.0 + SO.DULL_ON_WORD_S - 0.03, out
