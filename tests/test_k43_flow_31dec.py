"""K43 (31 Dec 2026): a cut lies in the movement, the picture takes its breath with the sound, a sound hits with its first stroke, lively music comes in strong and keeps its body, a crowd is not one body. Offline."""
import json, os
import cv2, numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, flowplan as FP, paintalive as PA, paintfilm as PF, paintlive as PL, score as SC, shortab as AB, stagesound as SO, storysound as SS

SR = SS._SR


# ------------------------------------------------------------------ the director's order
def test_the_director_is_told_that_the_cut_carries_the_movement_in_no_more_words_than_before():
    said = next(l for l in FP.asked().splitlines() if "Scenes join" in l); said = said[said.index("Scenes join"):said.index(" No lettering")]
    assert "mid-movement, same way and speed till something seen turns it" in said and "A seen hand, door or fall opens new places." in said and "each on his own side" in said
    assert len(said.split()) <= 26 and len(said) <= 141 and len(FP.ORDER) <= 4900


def test_the_director_is_told_that_many_never_move_as_one():
    goes = next(l for l in FP.asked().splitlines() if l.startswith('"goes":'))
    assert "many never move as one: one sees it first, it runs through the rest; eyes lead, head follows, hands last." in goes


# ------------------------------------------------------------------ the clip's two ends
def _clip(path, settles, secs=4.83):
    wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (832, 480)); x = 100.0
    for k in range(int(round(secs * 24))):
        x += 0 if k < 2 else 7 if k / 24 < settles else 0
        f = np.full((480, 832, 3), 40, np.uint8); cv2.circle(f, (int(x), 240), 90, (60, 200, 250), -1); wr.write(f)
    wr.release(); return path


def test_a_settled_tail_is_found_and_a_clip_that_moves_to_its_end_has_none(tmp_path):
    a, b = _clip(str(tmp_path / "a.mp4"), 4.3), _clip(str(tmp_path / "b.mp4"), 9.0)
    why, secs, head, _pics = PA.read(a, PA.FLOW_PICS)
    assert not why and head <= PA.BREATH_S and 4.2 <= PA.SETTLES[a] <= 4.5 < secs - PA.TAIL_LEAST_S + 0.1
    assert not PA.read(b, PA.FLOW_PICS)[0] and b not in PA.SETTLES


def test_the_view_plays_what_moves_a_little_slower_and_a_deed_stays_on_its_word():
    clip = {"secs": 4.875, "head": 0.375}
    assert PA._in_movement(4.4, clip) == 1.0
    assert PA._in_movement(4.4, {**clip, "end": 4.375}) == pytest.approx(4.0 / 4.4, abs=1e-3)      # the cut at the view's end now falls where the clip still moves
    assert PA._in_movement(4.4, {**clip, "end": 2.0}) == PA.TAIL_SLOWEST >= 0.85      # never slower: what is then left is for paintalive._retime


def test_a_creeping_start_is_passed_over():
    step = [0.0] * 3 + [0.6] * 8 + [6.0] * 40
    assert PA.pace(step, 2, 24)[0] >= 9      # the creep from frame 3 on is not the movement


# ------------------------------------------------------------------ the first hard stroke
def _soft_then_hard():
    x = np.zeros(int(.6 * SR)); x[:int(.2 * SR)] = .1 * np.sin(np.arange(int(.2 * SR)) / 9); n = int(.1 * SR); x[int(.2 * SR):int(.2 * SR) + n] = np.linspace(.7, 0, n)
    x[int(.45 * SR):int(.5 * SR)] = 1.0      # the loudest place comes late
    return x


def test_the_stroke_is_the_first_hard_one_and_not_the_loudest_place():
    assert SS.first_stroke(_soft_then_hard()) == pytest.approx(0.2, abs=0.01)
    swell = np.linspace(0, 1, SR) * np.sin(np.arange(SR) / 7)
    assert SS.first_stroke(swell) == 0.0      # a sound that swells has no stroke


def test_a_hit_is_heard_one_frame_after_its_picture_and_nothing_before_it(tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "_rec", lambda n: _soft_then_hard())
    voice = np.zeros(4 * SR); voice[:SR] = .25 * np.sin(np.arange(SR) / 40); sf.write(str(tmp_path / "v.wav"), voice.astype(np.float32), SR)
    mix = str(tmp_path / "m.wav"); AB.mix(str(tmp_path / "v.wav"), str(tmp_path / "v.wav"), mix, under_db=200.0); was = sf.read(mix)[0][:, 0]
    SO.LAST.update(blows=[{"t": 2.0, "name": "a tick of our own", "deep": False, "pitch": 0, "under": 4.0, "gain": 1.0, "x": None, "build": False}], hush=None)
    SO.lift(mix); z = np.abs(sf.read(mix)[0][:, 0] - was)
    heard = np.flatnonzero(z >= .5 * z[int(2.0 * SR):int(2.1 * SR)].max())[0] / SR
    assert heard == pytest.approx(2.0 + 1 / 30, abs=0.006) and not z[:int(2.0 * SR) - 1].any()


def test_every_recording_keeps_its_stroke_and_it_is_what_is_measured():
    kept = {n: x for n, x in SS.library().items() if not x.get("place")}
    assert kept and all(isinstance(x.get("stroke"), float) for x in kept.values())
    assert [n for n, x in kept.items() if abs(x["stroke"] - SS.first_stroke(SS._rec(n))) > 0.002] == []


def test_the_same_recording_is_never_heard_twice_in_a_row_for_the_same_thing():
    blows = [{"t": t, "name": "a tick of our own", "pitch": 0, "x": None} for t in (5.0, 1.0, 3.0)]
    turns = SO._turns(blows)
    assert [turns.get(id(e), (e["name"], 0))[1] for e in sorted(blows, key=lambda e: e["t"])] == [0, -2.0, 0]


def test_what_builds_has_its_top_on_its_moment(monkeypatch):
    x = np.linspace(0, 1, 4 * SR) * np.random.default_rng(2).standard_normal(4 * SR)
    monkeypatch.setattr(SS, "_rec", lambda n: x)
    out = np.zeros(10 * SR); SO.build(out, 6.0, {"build": [{"from": -1.0, "to": 0.0, "sound": "a riser of our own", "cut": True}]})
    rms = lambda a, b: float(np.sqrt(np.mean(out[int(a * SR):int(b * SR)] ** 2)))
    assert rms(5.8, 5.99) > 0.8 * SO.BUILD_PEAK * 0.6 and not out[int(6.0 * SR) + 1:].any()      # the recording's last second, not its quiet first one


# ------------------------------------------------------------------ the music
def test_lively_music_comes_in_at_its_strong_entry_and_a_quiet_scene_keeps_the_run_up(monkeypatch):
    piece = {"name": "one of our own", "enter_at": 1.4, "moods": ["EPIC", "TENDER"]}
    monkeypatch.setattr(SS, "_choices", lambda mood, name, story="": [piece])
    at = lambda mood, **k: SC._pick_piece(mood, "f", None, {}, **k)[2]
    assert at("EPIC") == at("PLAYFUL") == 1.4 and at("TENDER") == at("MYSTERY") == 0.0 and at("EPIC", calm=True) == 0.0


def test_the_pieces_with_a_quiet_run_up_carry_their_entry():
    SS.pieces.cache_clear()      # another test's own shelf may still lie in it
    got = {p["name"]: p["enter_at"] for p in SS.pieces() if p.get("enter_at")}
    assert got and all(0 < at <= 30 and set(next(p for p in SS.pieces() if p["name"] == n)["moods"]) & set(SC.LIVELY) for n, at in got.items())


def test_under_the_voice_the_music_gives_way_where_the_voice_lives_and_keeps_its_body(tmp_path):
    t = np.arange(6 * SR) / SR; low, mid = .2 * np.sin(2 * np.pi * 70 * t), .2 * np.sin(2 * np.pi * 1000 * t)
    voice = np.where((t > 2) & (t < 5), .3 * np.sin(2 * np.pi * 220 * t), 0.0)
    sf.write(str(tmp_path / "b.wav"), (low + mid).astype(np.float32), SR); sf.write(str(tmp_path / "v.wav"), voice.astype(np.float32), SR)
    CF._duck_bed(str(tmp_path / "b.wav"), str(tmp_path / "v.wav")); y = sf.read(str(tmp_path / "b.wav"))[0]
    def db(a, b, hz): s = y[int(a * SR):int(b * SR)]; return 20 * np.log10(abs(np.dot(s, np.exp(-2j * np.pi * hz * np.arange(len(s)) / SR))) * 2 / len(s) / .2)
    assert db(3, 4, 1000) == pytest.approx(-CF.TALK_DUCK_DB, abs=0.2) and db(3, 4, 70) == pytest.approx(-CF.TALK_DUCK_DB / 3, abs=0.2) and db(0.5, 1.5, 1000) == pytest.approx(0, abs=0.2) and db(0.5, 1.5, 70) == pytest.approx(0, abs=0.2)
