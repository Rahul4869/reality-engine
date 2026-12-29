"""music29 (29 Dec 2026): music for a year - rotation across films, no repeat within the last five
of a mood, old film keeps its piece, missing/broken file skipped, parts of one film never repeat
when another piece of the mood exists, EPIC breakout lands on the marked big moment, no store
behaves as before, and every catalogued piece has licence fields, sha256, duration, size and format."""
import hashlib
import json
import os

import numpy as np
import pytest
import soundfile as sf

from whatifs import core, score as SC, storysound as SS

SR = SS._SR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSIC_DIR = os.path.join(ROOT, "whatifs", "data", "story", "music")


def _make_shelf(tmp_path, monkeypatch, specs):
    """specs: list of (name, moods, sec, freq, extra_dict)."""
    d = tmp_path / "music"
    d.mkdir(exist_ok=True)
    pieces = []
    for name, moods, sec, freq, extra in specs:
        t = np.arange(int(sec * SR)) / SR
        y = 0.2 * np.sin(2 * np.pi * freq * t)
        path = d / f"{name}.wav"
        sf.write(str(path), y, SR)
        row = {
            "name": name,
            "file": f"{name}.wav",
            "title": name.title(),
            "maker": "Test Maker",
            "from": f"https://example.org/{name}",
            "licence": "CC0 1.0 Universal (public domain): free for any use, no credit asked",
            "moods": list(moods),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        row.update(extra or {})
        pieces.append(row)
    (d / "list.json").write_text(json.dumps({"pieces": pieces}), encoding="utf-8")
    monkeypatch.setattr(SS, "PIECES", str(d))
    SS.pieces.cache_clear()
    return d


def _pitch(x):
    return round(float(np.argmax(np.abs(np.fft.rfft(x[:SR])))))


def _clear_store_music():
    st = core.store()
    if hasattr(st, "d"):
        st.d["Stories"] = [r for r in st.d.get("Stories", []) if r.get("kind") != "music_played"]


def _build_script(specs, line_s=10.0, chapters="each5"):
    lines, rows, words, clock_lines = [], [], [], []
    places = ["kitchen", "garden"]
    for i, s in enumerate(specs):
        say = f"w{i}a w{i}b w{i}c w{i}d"
        lines.append({"say": say, "who": "", "tone": s.get("tone", "")})
        a = i * line_s
        for j, w in enumerate(say.split()):
            words.append({"w": w, "t0": round(a + j * line_s / 4, 3), "t1": round(a + (j + 1) * line_s / 4, 3)})
        clock_lines.append({"first": 4 * i, "last": 4 * i + 3, "who": ""})
        row = {
            "line": i, "word": 0, "kind": "pair", "place": places[i % 2], "crop": "whole", "light": "day",
            "who": [{"person": "hero", "pose": s.get("pose", "stand"), "face": s.get("face", "calm"), "at": [0.4, 0.9], "scale": 1.0}],
            "move": s.get("move", ""), "camera": "still", "thing": None, "words": "", "sound": "", "wants": "",
        }
        rows.append(row)
    script = {"rows": rows, "lines": lines, "plan": {"palette": "warm"}, "paper": {}}
    if chapters == "each5":
        script["chapters"] = [{"name": f"part {k}", "line": i} for k, i in enumerate(range(0, len(specs), 5))]
    elif chapters:
        script["chapters"] = chapters
    return script, {"words": words, "lines": clock_lines}, float(len(specs) * line_s)


# ------------------------------------------------------------------ 1. 30 films in a row & last-5 rotation
def test_thirty_films_in_a_row_no_repeat_within_last_five(tmp_path, monkeypatch):
    _clear_store_music()
    specs = [(f"e{i}", ["EPIC"], 2.0, 200 + 20 * i, {}) for i in range(9)]
    _make_shelf(tmp_path, monkeypatch, specs)
    played = []
    for k in range(30):
        fid = f"FILM_{k:02d}"
        y = SS.piece("EPIC", SR, fid)
        assert y is not None
        c = SS.choice("EPIC", fid)
        played.append(c["name"])
    counts = {f"e{i}": played.count(f"e{i}") for i in range(9)}
    assert min(counts.values()) >= 3 and max(counts.values()) <= 4, counts
    for i in range(len(played)):
        recent = played[max(0, i - 5):i]
        assert played[i] not in recent, (i, played[i], recent)


def test_real_catalogue_thirty_films_every_mood_no_repeat_in_last_five():
    _clear_store_music()
    SS.pieces.cache_clear()
    for mood in ("EPIC", "MYSTERY", "TENDER", "PLAYFUL"):
        pool = [x["name"] for x in SS.pieces() if mood in x["moods"]]
        assert len(pool) >= 3, (mood, len(pool)); span = min(5, len(pool) - 1)
        played = []
        for k in range(30):
            fid = f"REAL_{mood}_{k:02d}"
            y = SS.piece(mood, SR, fid)
            assert y is not None
            played.append(SS.choice(mood, fid)["name"])
        counts = {n: played.count(n) for n in pool}
        assert min(counts.values()) >= 1, (mood, counts)
        assert max(counts.values()) - min(counts.values()) <= 1, (mood, counts)
        for i in range(len(played)):
            recent = played[max(0, i - span):i]
            assert played[i] not in recent, (mood, i, played[i], recent)


# ------------------------------------------------------------------ 2. Old film redrawn keeps its piece
def test_old_film_redrawn_keeps_its_piece(tmp_path, monkeypatch):
    _clear_store_music()
    specs = [(f"m{i}", ["MYSTERY"], 2.0, 220 + 25 * i, {}) for i in range(7)]
    _make_shelf(tmp_path, monkeypatch, specs)
    first_y = SS.piece("MYSTERY", SR, "OLD_01")
    first_name = SS.choice("MYSTERY", "OLD_01")["name"]
    assert first_y is not None
    for k in range(10):
        assert SS.piece("MYSTERY", SR, f"NEW_{k:02d}") is not None
    redrawn_name = SS.choice("MYSTERY", "OLD_01")["name"]
    redrawn_y = SS.piece("MYSTERY", SR, "OLD_01")
    assert redrawn_name == first_name
    assert _pitch(redrawn_y) == _pitch(first_y)


# ------------------------------------------------------------------ 3. Missing or broken file is skipped
def test_missing_or_broken_file_is_skipped(tmp_path, monkeypatch):
    _clear_store_music()
    specs = [
        ("missing_one", ["EPIC"], 2.0, 200, {}),
        ("broken_one", ["EPIC"], 2.0, 250, {}),
        ("good_one", ["EPIC"], 2.0, 300, {}),
    ]
    d = _make_shelf(tmp_path, monkeypatch, specs)
    os.remove(d / "missing_one.wav")
    (d / "broken_one.wav").write_bytes(b"not an audio file at all")
    for k in range(5):
        y = SS.piece("EPIC", SR, f"SKIP_{k}")
        assert y is not None and _pitch(y) == 300


# ------------------------------------------------------------------ 4. No store = behaves as today
def test_no_store_falls_back_to_rng_order(tmp_path, monkeypatch):
    specs = [(f"p{i}", ["PLAYFUL"], 2.0, 220 + 20 * i, {}) for i in range(6)]
    _make_shelf(tmp_path, monkeypatch, specs)
    monkeypatch.setattr(core, "store", lambda: (_ for _ in ()).throw(RuntimeError("no store")))
    got1 = [SS.choice("PLAYFUL", f"NS_{k}")["name"] for k in range(10)]
    got2 = [SS.choice("PLAYFUL", f"NS_{k}")["name"] for k in range(10)]
    assert got1 == got2
    assert len(set(got1)) >= 2


# ------------------------------------------------------------------ 5. Parts of one film: no piece twice unless mood has no other
def test_parts_of_one_film_do_not_repeat_piece_unless_no_other(tmp_path, monkeypatch):
    _clear_store_music()
    specs = [
        ("ep_a", ["EPIC"], 60.0, 200, {}),
        ("ep_b", ["EPIC"], 60.0, 260, {}),
        ("pl_a", ["PLAYFUL"], 60.0, 320, {}),
    ]
    _make_shelf(tmp_path, monkeypatch, specs)
    monkeypatch.setattr(SS, "_choices", lambda mood, name="", story="": [
        x for x in SS.pieces() if mood in x["moods"]
    ])
    lines = [{"move": "run", "pose": "run"}] * 5 + [{"face": "happy"}] * 5 + [{"move": "run", "pose": "run"}] * 5 + [{"face": "happy"}] * 5
    script, clock, total = _build_script(lines)
    _y, laid = SC.wave(script, clock, total, "MULTIPART")
    picked = [x[1].split()[2] for x in laid]
    assert picked[0] == "ep_a"
    assert picked[1] == "pl_a"
    assert picked[2] == "ep_b", picked
    assert picked[3] == "pl_a"


# ------------------------------------------------------------------ 6. EPIC breakout lands on marked big moment
def test_epic_breakout_lands_on_marked_big_moment(tmp_path, monkeypatch):
    _clear_store_music()
    d = tmp_path / "music"
    d.mkdir(exist_ok=True)
    sec = 90.0
    n = int(sec * SR)
    t = np.arange(n) / SR
    breaks_at = 30.0
    env = np.where(t >= breaks_at, 0.8, 0.1)
    y = env * np.sin(2 * np.pi * 220 * t)
    sf.write(str(d / "climb.wav"), y, SR)
    meta = {
        "name": "climb", "file": "climb.wav", "title": "Climb", "maker": "Test",
        "from": "https://example.org/climb",
        "licence": "CC0 1.0 Universal (public domain): free for any use, no credit asked",
        "moods": ["EPIC"], "breaks_at": breaks_at,
        "sha256": hashlib.sha256((d / "climb.wav").read_bytes()).hexdigest(),
    }
    (d / "list.json").write_text(json.dumps({"pieces": [meta]}), encoding="utf-8")
    monkeypatch.setattr(SS, "PIECES", str(d))
    SS.pieces.cache_clear()
    lines = [{"move": "run", "pose": "run"}] * 6 + [{"face": "sad", "move": "hug", "pose": "hug"}] * 6
    script, clock, total = _build_script(lines, chapters=[{"name": "p0", "line": 0}, {"name": "p1", "line": 6}])
    script["moments"] = [{"line": 1, "word": "", "at": 0.0, "build": [], "out_from": 0.0, "out_to": 0.0, "hit_sound": "", "face_from": 0.0, "face_to": 0.0}]
    seen = []
    orig_fetch = SC.fetch_piece
    def spy(piece, mood, n_s, offset, seed):
        seen.append((piece["name"] if piece else None, mood, round(offset, 2)))
        return orig_fetch(piece, mood, n_s, offset, seed)
    monkeypatch.setattr(SC, "fetch_piece", spy)
    SC.wave(script, clock, total, "BREAKTEST")
    assert seen and seen[0][0] == "climb" and seen[0][1] == "EPIC"
    assert abs(seen[0][2] - 10.0) < 0.5, seen
    seen.clear()
    script.pop("moments")
    SC.wave(script, clock, total, "NOMOMENT")
    assert seen and seen[0][0] == "climb" and seen[0][2] == 0.0, seen


# ------------------------------------------------------------------ 7. Catalogue integrity & licence fields never empty
def test_catalogue_licence_fields_and_audio_integrity():
    SS.pieces.cache_clear()
    all_p = SS.pieces()
    by_mood = {m: [x for x in all_p if m in x["moods"]] for m in ("EPIC", "MYSTERY", "TENDER", "PLAYFUL")}
    assert len(all_p) >= 17, len(all_p)
    assert len(by_mood["EPIC"]) >= 5, len(by_mood["EPIC"])
    assert len(by_mood["MYSTERY"]) >= 5, len(by_mood["MYSTERY"])
    assert len(by_mood["TENDER"]) >= 5, len(by_mood["TENDER"])
    assert len(by_mood["PLAYFUL"]) >= 3, len(by_mood["PLAYFUL"])
    total_added_bytes = 0
    orig_five = {"parlor_guitar", "light_dance", "warm_guitar", "morning_mood", "vltava"}
    for x in all_p:
        for field in ("name", "file", "title", "maker", "from", "licence", "moods", "sha256"):
            assert x.get(field), (x.get("name"), field)
        assert "public domain" in x["licence"].lower()
        assert x["from"].startswith("https://")
        assert all(m in ("EPIC", "MYSTERY", "TENDER", "PLAYFUL") for m in x["moods"])
        f = os.path.join(MUSIC_DIR, x["file"])
        assert os.path.exists(f), f
        raw = open(f, "rb").read()
        assert hashlib.sha256(raw).hexdigest() == x["sha256"], x["name"]
        info = sf.info(f)
        assert info.samplerate == SR, (x.get("name"), info.samplerate)
        assert len(raw) <= 900 * 1024, (x.get("name"), len(raw))
        if x["name"] not in orig_five:
            total_added_bytes += len(raw)
            assert 80.0 - 0.1 <= info.duration <= 150.0 + 0.1, (x["name"], info.duration)
            assert x.get("licence_quote") and x.get("read_date"), x["name"]
            if "EPIC" in x["moods"]:
                assert isinstance(x.get("breaks_at"), (int, float)) and 0.0 <= x["breaks_at"] <= info.duration, x["name"]
    assert total_added_bytes <= 20 * 1024 * 1024, total_added_bytes
