"""26 Dec 2026: THE SOUND OF A STAGE FILM (whatifs/stagesound.py): rooms, music, what each shot does, and the big moments: the sound around grows, all of it drops before the blow, the blow stands alone. Made-up rows, no network."""
import numpy as np, pytest, soundfile as sf
from whatifs import stagesound as SO, storysound as SS

SR = SS._SR
CLOCK = {"words": [{"w": "one", "t0": 0.5, "t1": 0.9}, {"w": "two", "t0": 1.0, "t1": 1.4}, {"w": "", "t0": 4.0, "t1": 6.0}, {"w": "end", "t0": 8.0, "t1": 8.5}],
         "lines": [{"first": 0, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": ""}, {"first": 3, "last": 3, "who": ""}]}
M = {"line": 2, "word": 0, "at": 0.0, "build": [], "out_from": -1.6, "out_to": 0.0, "hit_sound": "slap", "face_from": 0.2, "face_to": 1.4}
rms = lambda x, a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * SR):int(b * SR)] ** 2)) + 1e-9)


def test_a_moment_lands_on_its_word_at_the_end_of_its_line_or_at_the_start_of_a_silence():
    at = lambda **k: SO.lands({**M, **k}, CLOCK)
    assert at(line=0, word=1) == 1.0 and at(line=0, word=1, at=0.25) == 1.25
    assert at(line=0, word="") == at(line=0, word=None) == 1.4      # no word: from the end of the line
    assert at(line=1, word="") == 4.0                               # a line that is itself a silence: from its start
    assert SO.lands({**M, "line": 9}, CLOCK) is None and SO.lands({**M, "word": 7}, CLOCK) is None


def test_everything_around_drops_24_db_in_a_third_of_a_second_and_is_back_within_50_ms():
    g = SO.hush([(8.0, M)], 10 * SR); db = lambda t: 20 * np.log10(g[int(t * SR)])
    assert db(6.39) == 0 and db(6.4 + SO.FALL_S) == pytest.approx(-24, abs=0.1) and db(7.99) == pytest.approx(-24, abs=0.1) and db(8.0 + SO.BACK_S + 0.001) == 0
    assert 20 <= SO.HUSH_DB <= 28 and SO.BACK_S <= 0.05 and SO.FALL_S <= 0.34


def test_the_blow_stands_alone_and_its_weight_comes_ten_ms_later(monkeypatch):
    tick = np.zeros(int(0.2 * SR)); tick[0] = 1.0; seen = []
    monkeypatch.setattr(SS, "_rec", lambda n: seen.append(n) or tick.copy())
    out = np.zeros(10 * SR); SO.blow(out, 8.0, M); k = np.flatnonzero(out)
    assert list(k) == [8 * SR, 8 * SR + SR // 100] and seen == ["slap", SO.WEIGHT] and out[k[0]] > out[k[1]] > 0
    soft = np.zeros(10 * SR); SO.blow(soft, 8.0, {**M, "hit_sound": "paper"}); assert len(np.flatnonzero(soft)) == 1 and soft.max() == pytest.approx(out[k[0]] * 10 ** (-4 / 20))      # a touch: softer, no weight


def test_a_build_grows_out_of_the_scenes_own_sound_and_is_cut_dead():
    out = np.zeros(10 * SR); SO.build(out, 8.0, {**M, "build": [{"from": -4.6, "to": -1.6, "sound": "tyres", "cut": True}, {"from": 5, "to": 4, "sound": "tyres"}, {"from": -3, "to": -2, "sound": "no such sound"}]})
    assert rms(out, 3.5, 3.9) > rms(out, 5.6, 6.2) - 200 and not out[:int(3.39 * SR)].any() and rms(out, 5.8, 6.3) > rms(out, 3.5, 4.0) + 8 and not out[int(6.41 * SR):].any()


def _bed(tmp_path, monkeypatch, moments=(), rows=None, **k):
    noise = np.random.default_rng(1).standard_normal(12 * SR) * 0.05
    rows = rows or [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day"}, {"line": 2, "word": 0, "kind": "scene", "place": "street", "light": "rain", "sound": "door"}]
    script = {"rows": rows, "moments": list(moments), "plan": {}}; path = str(tmp_path / "bed.wav"); laid = SO.bed(script, CLOCK, 10.0, "SF1", path, SR, music=lambda n: noise[:n].copy(), **k)
    x, r = sf.read(path); assert r == SR and len(x) == 10 * SR; return x, laid


def test_the_bed_has_its_rooms_its_music_and_the_opening_slap(tmp_path, monkeypatch):
    asked = []; real = SS.room; monkeypatch.setattr(SS, "room", lambda w, n, rng: asked.append(w) or real(w, n, rng))
    x, laid = _bed(tmp_path, monkeypatch); assert asked == ["kitchen", "rain"]                 # a wet street sounds of rain
    assert [0.0, "slap"] not in laid and [8.0, "door"] in laid and np.abs(x).max() < 1.5      # counted on 23 films, 27 Dec 2026: no made-up slap on the first frame; the shot's own sound stands


def test_a_moment_is_heard_in_the_whole_bed(tmp_path, monkeypatch):
    plain, _ = _bed(tmp_path, monkeypatch); x, laid = _bed(tmp_path, monkeypatch, [M]); assert [8.0, "slap"] in laid
    assert rms(x, 6.9, 7.9) < rms(plain, 6.9, 7.9) - 12 and rms(x, 4.5, 6.3) == pytest.approx(rms(plain, 4.5, 6.3), abs=0.5) and rms(x, 8.0, 8.2) > rms(x, 6.9, 7.9) + 20      # counted on 23 films, 27 Dec 2026: the room stays 6 dB up under the deep hush, so the whole bed falls less than the old 24 dB


def test_a_moment_nobody_can_place_changes_nothing_and_every_place_has_a_room(tmp_path, monkeypatch):
    plain, _ = _bed(tmp_path, monkeypatch); x, laid = _bed(tmp_path, monkeypatch, [{**M, "line": 40, "hit_sound": "gong"}, {"line": "x"}]); assert np.allclose(x, plain)
    import glob, os
    places = {os.path.basename(p)[6:-3] for p in glob.glob(os.path.join(os.path.dirname(SO.__file__), "stage", "place_*.js"))}; assert places and places <= set(SO.ROOM)
    assert all(SS._rec(SS.place(w)) is not None for w in [*SO.ROOM.values(), "rain", "night_street"])


def test_plain_mixing_leaves_a_moment_out(tmp_path, monkeypatch):
    """The film is mixed twice (plain, with its moments) and heard blind: the number of a moment that lost stays plain."""
    plain, _ = _bed(tmp_path, monkeypatch); x, _ = _bed(tmp_path, monkeypatch, [M], plain=(0,)); assert np.allclose(x, plain)


def test_the_film_maker_lays_this_bed_under_a_stage_film_and_the_old_one_under_a_flat_one(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF
    seen = []; monkeypatch.setattr(SO, "bed", lambda script, clock, total, fid, path, rate, music, plain=(), apart=False: apart and seen.append((fid, rate, len(music(480)))) or [[4.0, "door"]])
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 0.5}], "lines": [{"first": 0, "last": 0, "who": "NARRATOR"}]}
    monkeypatch.setattr(CF, "staged", lambda s: s["st"]); monkeypatch.setattr(CF, "music", lambda mood, n, name: [0.0] * n)
    assert CF.bed({"st": True, "rows": [], "plan": {}}, clock, 2.0, "SC1", str(tmp_path / "a.wav"), 48000) == [[4.0, "door"]] and seen == [("SC1", 48000, 480)]
    from whatifs import comicshots as CS
    monkeypatch.setattr(CS, "spans", lambda *a: []); assert CF.bed({"st": False, "rows": [], "plan": {}}, clock, 2.0, "SC1", str(tmp_path / "b.wav"), 48000) == [] and len(seen) == 1 and (tmp_path / "b.wav").exists()


# ------------------------------------------------------------------ the held picture of a big moment (26 Dec 2026, the director's order)
def test_the_face_of_a_moment_is_held_until_somebody_in_the_picture_speaks():
    c = {"words": [{"w": "Go", "t0": 1.0, "t1": 1.3}, {"w": "so", "t0": 1.9, "t1": 2.1}, {"w": "What", "t0": 3.0, "t1": 3.2}], "lines": [{"first": 0, "last": 0, "who": "hero"}, {"first": 1, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": "nina"}]}
    m = {**M, "line": 0, "word": "", "face_from": 0.2, "face_to": 1.4}
    assert SO.held({"moments": [m]}, c) == [[1.5, 2.7]]                                       # the narrator moves no mouth
    assert SO.held({"moments": [{**m, "face_to": 2.4}]}, c) == [[1.5, 3.0]]                 # nina's mouth must move
    assert SO.held({"moments": [{**m, "face_from": 1.8, "face_to": 1.9}, {**m, "line": 9}, {**m, "face_from": None}]}, c) == [] == SO.held({}, c)      # too short, no such line, no face named


def test_the_drawer_gets_the_held_frames_of_the_shot_they_begin_in_and_the_check_takes_them_for_no_fault():
    from whatifs import comicstage as CG, comiccheck as CC
    rows = [{"kind": "scene", "set": "kitchen", "line": 0, "who": [], "camera": {"size": "face"}}, {"kind": "scene", "set": "kitchen", "line": 1, "who": [], "camera": {"size": "whole"}}]
    c = {"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 4.0, "t1": 5.0}], "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}]}
    was = CG.paper(rows, c, 0); assert all("held" not in s for s in was["shots"])
    s = CG.paper(rows, dict(c, held=[[1.0, 2.2]]), 0)["shots"]; at = next(x for x in s if "held" in x); assert at["held"] == [[25, min(55, at["to"])]] and at["from"] <= 25 < at["to"]
    assert CC.unheld([(0.96, 1.3), (6.0, 1.0)], dict(c, held=[[1.0, 2.2]])) == [(0.96, pytest.approx(0.1)), (6.0, 1.0)] and CC.unheld([(1.0, 1.0)], c) == [(1.0, 1.0)]


def test_a_moment_the_writer_put_in_its_paper_lands_on_the_word_it_names():
    c = {"words": [{"w": "The", "t0": 1.0, "t1": 1.2}, {"w": "bell,", "t0": 1.3, "t1": 1.6}, {"w": "rings", "t0": 1.7, "t1": 2.0}], "lines": [{"first": 0, "last": 2, "who": ""}]}
    m = {**M, "line": 0, "at": 0.1}
    assert SO.lands({**m, "word": "Bell"}, c) == 1.4 == SO.lands({**m, "word": 1}, c) == SO.lands({**m, "word": "1"}, c)
    assert SO.lands({**m, "word": "gong"}, c) == 2.1 == SO.lands({**m, "word": ""}, c)            # spelled otherwise: the line's end
    script = {"paper": {"moments": [{**m, "word": "Bell", "face_from": 0.2, "face_to": 1.4}]}}
    assert SO.moments(script) and SO.held(script, c) == [[1.6, 2.8]] and SO.moments({"paper": {}}) == SO.moments({}) == []
