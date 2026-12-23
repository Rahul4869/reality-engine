"""STAGE 1, row 4 (23 Dec 2026): a line can be heard from FAR (softer, wider) or from somebody UNSEEN (near, a little dull). By code on the spoken line, Rs 0. Fake mode, no keys, no network."""
import numpy as np, pytest
from whatifs import storyshort as ST, storysound as SS, storyvoice as SV, voice as V
from tests.test_story_voice import first, seller      # noqa: F401 - fixture
from tests.test_story_write import raw


def test_a_line_says_from_where_it_is_heard_and_any_other_line_is_as_before():
    r = raw(); r["beats"][0]["lines"][0]["heard"] = "far"; st = ST.read(r); assert st["beats"][0]["lines"][0]["heard"] == "far" and "heard" not in ST.read(raw())["beats"][0]["lines"][0]
    r["beats"][0]["lines"][0]["heard"] = "under water"
    with pytest.raises(ST.Unread, match="under water"): ST.read(r)

def _say(sec=1.0, sr=V.SR):
    t = np.arange(int(sec * sr)) / sr; return (0.3 * np.sin(2 * np.pi * 220 * t) + 0.2 * np.sin(2 * np.pi * 1500 * t) + 0.2 * np.sin(2 * np.pi * 7000 * t)).astype(np.float32)

def _at(x, hz, sr=V.SR): X = np.abs(np.fft.rfft(x)); return float(X[int(round(hz * len(x) / sr))])
rms = lambda x: float(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)))

def test_far_is_softer_and_wider_and_unseen_is_near_and_a_little_dull():
    x = _say(); far, un = SS.heard(x, V.SR, "far"), SS.heard(x, V.SR, "unseen"); n = len(x)
    assert 0.25 < rms(far[:n]) / rms(x) < 0.6 and 0.6 < rms(un[:n]) / rms(x) < 1.0                          # far is 4 to 12 dB softer, the unseen one hardly
    assert len(far) > n + 0.2 * V.SR and rms(far[n:n + V.SR // 10]) > 0.02 * rms(far[:n])                    # wider: the place answers after the last word
    assert _at(far[:n], 7000) / _at(far[:n], 1500) < 0.3 * _at(x, 7000) / _at(x, 1500) and _at(un[:n], 7000) / _at(un[:n], 1500) < 0.7 * _at(x, 7000) / _at(x, 1500)
    assert np.array_equal(SS.heard(x, V.SR, ""), x) and np.array_equal(SS.heard(x, V.SR, "far"), far)        # a line without it is untouched; the same line is the same sound every time

def test_it_is_heard_so_in_the_film_and_moves_no_word_and_no_picture(seller, tmp_path, monkeypatch):
    st = first(1); plain = SV.speak(st, "SHF1", str(tmp_path / "a")); import soundfile as sf
    i, l = next((i, l) for i, l in enumerate(ST.spoken(st)) if i > 1 and i not in plain["left_out"]); l["heard"] = "far"; v = SV.speak(st, "SHF1", str(tmp_path / "b"))
    assert v["clock"] == plain["clock"] and v["timeline"]["units"] == plain["timeline"]["units"] and v["seconds"] == plain["seconds"]
    a, b = (sf.read(p["wav"], dtype="float64") for p in (plain, v)); u = next(u for u in v["timeline"]["units"] if u["text"] == l["say"]); cut = lambda y: y[0][int(u["start"] * y[1]):int(u["end"] * y[1])]
    assert rms(cut(b)) < 0.75 * rms(cut(a))

def test_the_writer_can_ask_for_it(): assert '"heard"' in ST.form() and "far" in ST.form() and "unseen" in ST.form()
