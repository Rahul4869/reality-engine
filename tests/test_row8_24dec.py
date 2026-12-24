"""Build list row 8 (24 Dec 2026): a mood's music comes from a real piece when we have one that lasts the film; the script's cuts, turns and holes work on it as on the music made by code."""
import json, os
import numpy as np
import pytest
import soundfile as sf
from whatifs import storyrun, storysound as SS

SR = SS._SR

@pytest.fixture
def shelf(tmp_path, monkeypatch):
    def put(*pieces):
        d = tmp_path / "music"; d.mkdir(exist_ok=True)
        for name, _moods, sec, hz in pieces: sf.write(str(d / f"{name}.wav"), 0.5 * np.sin(2 * np.pi * hz * np.arange(int(sec * SR)) / SR), SR)
        (d / "list.json").write_text(json.dumps({"pieces": [{"name": n, "file": f"{n}.wav", "moods": m} for n, m, _s, _h in pieces]}), encoding="utf-8"); monkeypatch.setattr(SS, "PIECES", str(d)); SS.pieces.cache_clear()
    yield put
    SS.pieces.cache_clear()

def pitch(x): return round(float(np.argmax(np.abs(np.fft.rfft(x[:SR])))))

def test_a_piece_of_the_mood_that_lasts_the_film_is_played(shelf):
    shelf(("glad", ["PLAYFUL"], 3, 300), ("deep", ["MYSTERY", "EPIC"], 3, 200)); assert pitch(SS.piece("PLAYFUL", 2 * SR, "a")) == 300 and pitch(SS.piece("EPIC", 2 * SR, "a")) == 200 and SS.piece("TENDER", 2 * SR, "a") is None

def test_one_that_ends_before_the_film_is_not_played(shelf):
    shelf(("short", ["PLAYFUL"], 1, 300)); assert SS.piece("PLAYFUL", 2 * SR, "a") is None

def test_two_films_do_not_always_have_the_same_piece(shelf):
    shelf(("one", ["PLAYFUL"], 2, 300), ("two", ["PLAYFUL"], 2, 400)); got = [pitch(SS.piece("PLAYFUL", SR, f"SH-{k}")) for k in range(12)]; assert set(got) == {300, 400} and got == [pitch(SS.piece("PLAYFUL", SR, f"SH-{k}")) for k in range(12)]

def test_a_list_that_is_missing_or_a_file_that_cannot_be_read_leaves_the_music_made_by_code(shelf, tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "PIECES", str(tmp_path / "none")); SS.pieces.cache_clear(); assert SS.piece("PLAYFUL", SR, "a") is None
    shelf(("gone", ["PLAYFUL"], 2, 300)); os.remove(tmp_path / "music" / "gone.wav"); assert SS.piece("PLAYFUL", SR, "a") is None

def test_the_film_hands_its_own_name_and_the_pieces_to_its_sound():
    import inspect
    assert "music=lambda mood, n: SS.piece(mood, n, ep)" in inspect.getsource(storyrun)

def test_every_piece_in_the_box_may_be_used_and_lasts_a_film():
    import hashlib
    SS.pieces.cache_clear()
    for x in SS.pieces():
        f = os.path.join(SS.PIECES, x["file"]); assert x["licence"] and x["maker"] and x["from"] and hashlib.sha256(open(f, "rb").read()).hexdigest() == x["sha256"] and sf.info(f).duration >= 60 and sf.info(f).samplerate == SR, x["name"]
