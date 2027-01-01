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
