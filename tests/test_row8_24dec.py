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
    assert 'music=lambda mood, n: SS.piece(mood, n, ep, st.get("id") or "")' in inspect.getsource(storyrun)

def test_every_piece_in_the_box_may_be_used_and_lasts_a_film():
    import hashlib
    SS.pieces.cache_clear()
    for x in SS.pieces():
        f = os.path.join(SS.PIECES, x["file"]); assert x["licence"] and x["maker"] and x["from"] and hashlib.sha256(open(f, "rb").read()).hexdigest() == x["sha256"] and sf.info(f).duration >= 60 and sf.info(f).samplerate == SR, x["name"]

# ------------------------------------------------------------------ 24 Dec 2026: the recordings themselves
def test_a_recording_begins_at_its_beginning_when_it_comes_in_and_goes_on_over_the_beats(tmp_path, monkeypatch):
    """It ran from the film's first second, silent, so a film heard it from the middle of a phrase."""
    from whatifs import storyshort as ST
    n = 60 * SR; rise = np.linspace(0.05, 0.9, n) * np.sin(2 * np.pi * 300 * np.arange(n) / SR)
    st = ST.read(json.loads(ST._file(os.path.join("first", "shoes.json")))); ck = SS.plain_clock(st); total = ck[-1]["end"]; hush = SS._rms; SS.track(st, ck, total, "SHR", str(tmp_path / "b.wav"), music=lambda mood, m: rise[:m])
    monkeypatch.setattr(SS, "_rms", lambda y, r: np.zeros(len(y)) if len(y) == int(total * SR) else hush(y, r)); quiet = SS.track(st, ck, total, "SHR", str(tmp_path / "a.wav"), music=lambda mood, m: rise[:m])
    diff = sf.read(str(tmp_path / "b.wav"))[0][:, 0] - sf.read(str(tmp_path / "a.wav"))[0][:, 0]; on = [(a, b) for a, b, _m, how in quiet["score"]["music"] if how == "bed"]; t0 = on[0][0]; assert t0 > 5
    lev = lambda t: float(np.sqrt((diff[int(t * SR):int((t + 0.5) * SR)] ** 2).mean())); want = lambda t: float(np.interp(t, [0, 60], [0.05, 0.9])); ends = max(b for a, b in on if a - t0 < 60) - 1.0
    assert lev(t0 + 0.1) < 0.5 * lev(ends) and ends - t0 > 1.5 and lev(ends) / lev(t0 + 0.1) == pytest.approx(want(ends - t0) / want(0.35), rel=0.35)

def test_a_story_may_name_its_own_piece(shelf):
    shelf(("one", ["PLAYFUL"], 2, 300), ("two", ["PLAYFUL"], 2, 400)); p = os.path.join(SS.PIECES, "list.json"); d = json.load(open(p)); d["pieces"][1]["stories"] = ["shoes"]; json.dump(d, open(p, "w")); SS.pieces.cache_clear()
    assert {pitch(SS.piece("PLAYFUL", SR, f"SH-{k}", "shoes")) for k in range(12)} == {400} and SS.choice("PLAYFUL", "SH-1", "shoes")["name"] == "two"

def test_the_box_holds_what_was_heard_and_picked():      # RULES, order line (last_sound, its M2): the calm "Morning Mood" is TENDER, no longer EPIC; RULES 39: three to five pieces a mood, so no one name is a mood's
    SS.pieces.cache_clear(); assert SS.choice("PLAYFUL", "SHX", "shoes")["name"] == "parlor_guitar" and all(m in SS.choice(m, "SHX")["moods"] for m in ("TENDER", "MYSTERY", "EPIC")) and [x["moods"] for x in SS.pieces() if x["name"] == "morning_mood"] == [["TENDER"]] and all("public domain" in x["licence"] for x in SS.pieces())
