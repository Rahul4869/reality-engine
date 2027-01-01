"""27 Dec 2026: THE SOUND OF A DRAWN FILM: a stopped world (still_world rows hear only what the moving person does), time coming back at a hit, the greatest blow, never the same noise, and birds under a voice or a close picture. Made-up rows, levels in dB measured on the finished array and onset times on it. Small papers, no network."""
import hashlib

import numpy as np
import soundfile as sf

from whatifs import stagesound as SG, storysound as SS

SR = SS._SR


def _clock(times, groups=None):
    words = [{"w": f"w{i}", "t0": float(t), "t1": float(t) + 0.4} for i, t in enumerate(times)]
    if groups is None:
        groups = [[i] for i in range(len(times))]
    return {"words": words, "lines": [{"first": g[0], "last": g[-1], "who": ""} for g in groups]}


def _row(line, sound="", place="void", still=False, size=None):
    r = {"kind": "scene", "line": line, "word": 0, "place": place, "light": "day", "who": [], "things": [], "camera": {"size": size} if size else {}, "sound": sound}
    if still:
        r["still_world"] = True
    return r


def _moment(line, hit, out_from=-0.4, out_to=0.0):
    return {"line": line, "word": 0, "at": 0.0, "build": [], "out_from": out_from, "out_to": out_to, "hit_sound": hit, "face_from": 0.2, "face_to": 1.0}


def _run(tmp_path, monkeypatch, rows, times, moments=(), total=None, music="zero", fid="T1", groups=None, hand=False, script_rows=None):
    clock = _clock(times, groups)
    script = {"rows": script_rows if script_rows is not None else rows, "lines": [{} for _ in times]}
    script["moments" if hand else "paper"] = moments if hand else {"moments": list(moments)}
    puts = []
    real = SS._put

    def seen(out, t, x, *a, **k):
        puts.append((round(float(t), 3), float(a[0]) if a else 1.0, x))
        return real(out, t, x, *a, **k)

    monkeypatch.setattr(SS, "_put", seen)
    tune = (lambda n: np.full(n, 0.1)) if music == "const" else (lambda n: np.zeros(n))
    if callable(music):
        tune = music
    total = float(total if total is not None else max(times) + 3.0)
    path = str(tmp_path / f"bed{len(puts)}_{fid}.wav")
    laid = SG.bed(script, clock, total, fid, path, SR, tune)
    x, _r = sf.read(path)
    return laid, np.asarray(x), puts


def _db(x, a, b):
    y = x[int(a * SR):int(b * SR)]
    return 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-12) if len(y) else -240.0


def _onset(x, start, thresh=0.04):
    w = int(0.01 * SR)
    for i in range(int(start * SR), len(x) - 2 * w, w):
        if np.sqrt(np.mean(x[i:i + w] ** 2)) > thresh and np.sqrt(np.mean(x[i + w:i + 2 * w] ** 2)) > thresh:
            return i / SR
    return None


def _at(puts, t):
    return [a for tt, _g, a in puts if abs(tt - t) < 0.05]


def _strip_still(rows):
    return [dict(r, still_world=False) if r.get("still_world") else dict(r) for r in rows]


# ------------------------------------------------------------------ step 0: the two mends on the colleague patch
def test_step0_same_sound_families_are_narrower(tmp_path, monkeypatch):
    for a, b in [("door_creak", "door_slam"), ("door_handle", "door_slam"), ("door_lock", "door_slam"), ("garage_door", "door_slam"), ("oven_door", "door_slam"), ("bus_door", "door_slam"), ("table_drip", "table_bang"), ("waterfall", "thud"), ("icecream_fall", "thud")]:
        assert not SG._same_sound(a, b) and not SG._same_sound(b, a), (a, b)
    for a, b in [("door_slam", "door"), ("table_bang", "thud"), ("pots_fall", "plate_break"), ("slap", "smack"), ("door_knock", "knock"), ("thud", "thud_soft")]:
        assert SG._same_sound(a, b), (a, b)


def test_step0_a_moments_hit_keeps_its_force_at_the_deed(tmp_path, monkeypatch):
    times = [0.5, 5.0, 9.0, 20.0]
    rows = [_row(0), _row(1, "door_slam"), _row(2), _row(3)]
    moments = [_moment(1, "door"), _moment(3, "gong")]          # the gong moment is the deep one; the door one is a breath
    laid, _x, puts = _run(tmp_path, monkeypatch, rows, times, moments, total=24.0)
    door, slam = SS._rec("door"), SS._rec("door_slam")
    at_door = [t for t, _g, a in puts if np.array_equal(a, door)]
    at_slam = [t for t, _g, a in puts if np.array_equal(a, slam)]
    weight = [t for t, _g, a in puts if np.array_equal(a, SS._rec(SG.WEIGHT)) and abs(t - 5.01) < 0.01]
    assert at_door == [5.0] and at_slam == [] and weight == [5.01]                     # once, at the deed, by blow: HIT_PEAK plus its weight, the deed's own copy not laid
    assert [v for v in laid if v[0] == 5.0] == [[5.0, "door"]]
    assert {"t": 5.0, "name": "door", "whence": "moment", "gain": SS.HIT_PEAK} in SG.LAST["plan"]


def test_step0_a_touch_hit_at_its_deed_is_the_touch_level(tmp_path, monkeypatch):
    times = [0.5, 5.0, 20.0]
    rows = [_row(0), _row(1, "cup"), _row(2)]
    moments = [_moment(1, "cup"), _moment(2, "gong")]
    _laid, _x, puts = _run(tmp_path, monkeypatch, rows, times, moments, total=24.0)
    got = [(t, g) for t, g, a in puts if np.array_equal(a, SS._rec("cup"))]
    assert got == [(5.0, SS.HIT_PEAK * 10 ** (-SG.TOUCH_DB / 20))]                      # one laying, at the touch level, no weight


# ------------------------------------------------------------------ step 1: the stopped world
def test_step1_every_recording_is_hand_or_world_and_a_new_one_is_world():
    lib = SS.library()
    for n in lib:
        assert SG.classify_sound(n) in ("hand", "world"), n
    for n in ("steps_wood", "shoes_scuff", "paper", "pencil", "marker", "breath_in", "sniff", "gulp", "bite", "grunt", "grunt_effort", "slap", "door_knock", "plate_break", "cup_down", "keys_jingle", "latch", "thud_soft"):
        assert SG.classify_sound(n) == "hand", n
    for n in ("street", "rain", "car_pass", "car_horn", "bus_brakes", "tyres", "birds_take_off", "dog_bark", "crowd_scream", "bell_school", "hall_clock", "phone_ring_office", "explosion_far", "thunder_far"):
        assert SG.classify_sound(n) == "world", n
    assert SG.classify_sound("a_new_recording_never_seen") == "world"
    assert set(lib) <= SG.HAND | SG.WORLD


def test_step1_the_room_falls_34_db_in_50_ms_and_stays_there_through_hush_and_place_change(tmp_path, monkeypatch):
    times = [0.5, 4.0, 8.0, 12.0, 20.0, 23.5]
    rows = [_row(0, place="street"), _row(1, place="street", still=True), _row(3, place="kitchen", still=True), _row(4, place="kitchen")]
    _la, still_x, _p = _run(tmp_path, monkeypatch, rows, times, total=24.0)
    _lb, plain_x, _p = _run(tmp_path, monkeypatch, _strip_still(rows), times, total=24.0)
    for a, b in [(4.3, 6.0), (14.0, 17.0)]:
        assert abs((_db(still_x, a, b) - _db(plain_x, a, b)) + 34.0) < 3.0, (a, b)      # nearly nothing, a faint air, not silence
        assert _db(still_x, a, b) > _db(plain_x, a, b) - 40.0
    assert _db(still_x, 4.0, 4.05) > _db(plain_x, 4.0, 4.05) - 40.0                     # still falling inside the first 50 ms
    moments = [_moment(2, "paper", out_from=-1.6)]
    _lc, hush_x, _p = _run(tmp_path, monkeypatch, rows, times, moments, total=24.0)
    assert abs((_db(hush_x, 7.0, 7.8) - _db(plain_x, 7.0, 7.8)) + 34.0) < 4.0           # the hush does not bring the room back


def test_step1_only_what_the_moving_person_does_is_laid_in_a_stopped_world(tmp_path, monkeypatch, capsys):
    times = [0.5, 4.0, 6.0, 8.0, 10.0, 20.0, 23.5]
    rows = [_row(0, place="street"), _row(1, place="street", still=True), _row(2, "steps_wood", "street", True), _row(3, "car_pass", "street", True), _row(4, "paper", "street", True), _row(5, place="street")]
    laid, _x, _p = _run(tmp_path, monkeypatch, rows, times, total=24.0)
    names = [n for _t, n in laid]
    assert "steps_wood" in names and "paper" in names and "car_pass" not in names
    assert SG.LAST["left_out"] == [[8.0, "car_pass"]]
    still_notes = [n for n in SG.LAST["notes"] if "still world" in n]
    assert len(still_notes) == 1 and "car_pass" in still_notes[0]
    out = capsys.readouterr().out
    assert out.count("still world") == 1 and "car_pass" in out                          # said once in the log


def test_step1_no_music_first_8s_last_12s_and_6_db_under_between(tmp_path, monkeypatch):
    times = [0.5, 4.0, 36.0, 39.0]
    rows = [_row(0), _row(1, still=True), _row(2, still=True), _row(3)]
    _laid, x, _p = _run(tmp_path, monkeypatch, rows, times, total=40.0, music="const")
    assert abs(_db(x, 2.0, 3.5) + 20.0) < 0.1
    assert _db(x, 6.0, 7.5) < -100.0                                                    # first 8 s of the run (from 4 s): no music
    assert abs(_db(x, 16.0, 20.0) + 26.0) < 1.0                                         # then 6 dB under its usual level
    assert _db(x, 30.0, 34.0) < -100.0                                                  # last 12 s of the run: no music


# ------------------------------------------------------------------ step 2: time comes back
def test_step2_at_the_hit_the_world_starts_at_once_and_the_next_rows_sound_is_pulled_forward(tmp_path, monkeypatch):
    times = [0.5, 4.0, 12.0, 23.0, 24.0, 30.0]
    rows = [_row(0, place="street"), _row(1, place="street", still=True), _row(2, place="street", still=True), _row(4, "bus", "street"), _row(5, place="street")]
    moments = [_moment(3, "snap", out_from=-0.8)]
    _laid, x, _p = _run(tmp_path, monkeypatch, rows, times, moments, total=32.0)
    on = _onset(x, 23.04)
    assert on is not None and 23.05 <= on <= 23.12, on                                   # hit first, then the world between 0.05 and 0.12 s after it, at once
    plain_rows = _strip_still(rows)
    _lb, plain_x, _p = _run(tmp_path, monkeypatch, plain_rows, times, total=32.0)
    moments2 = moments
    _lc, room_x, _p = _run(tmp_path, monkeypatch, [dict(r, sound="") for r in rows], times, moments2, total=32.0)
    _ld, room_plain, _p = _run(tmp_path, monkeypatch, [dict(r, sound="") for r in plain_rows], times, total=32.0)
    assert abs(_db(room_x, 23.5, 23.95) - _db(room_plain, 23.5, 23.95)) < 4.0           # the room is back at full level before the still rows end at 24 s


def test_step2_no_music_for_4_seconds_from_the_hit_and_a_return_without_a_hit(tmp_path, monkeypatch):
    times = [0.5, 4.0, 12.0, 23.0, 24.0, 30.0]
    rows = [_row(0), _row(1, still=True), _row(2, still=True), _row(4), _row(5)]
    moments = [_moment(3, "snap", out_from=-0.8)]
    _laid, x, _p = _run(tmp_path, monkeypatch, rows, times, moments, total=32.0, music="const")
    assert _db(x, 25.0, 26.5) < -100.0                                                  # no music for 4 s from the hit, past the run's end at 24 s
    assert abs(_db(x, 28.5, 30.0) + 20.0) < 0.1
    rows2 = [_row(0, place="street"), _row(1, place="street", still=True), _row(4, "bus", "street"), _row(5, place="street")]
    _l2, y, _p2 = _run(tmp_path, monkeypatch, rows2, times, total=32.0)
    on = _onset(y, 24.0)
    assert on is not None and 24.05 <= on <= 24.12, on                                  # no hit: the world starts just after the first row without the key


# ------------------------------------------------------------------ step 3: the greatest blow
def test_step3_the_deep_blow_is_6_db_over_the_others_longer_weight_and_pitched_down_never_clipping(tmp_path, monkeypatch):
    times = [0.5, 5.0, 15.0, 24.5]
    rows = [_row(0), _row(1), _row(2), _row(3)]
    moments = [_moment(1, "slap"), _moment(2, "slap")]
    assert SG.deep_index(moments, [{}, {}, {}, {}]) == 1
    _laid, x, puts = _run(tmp_path, monkeypatch, rows, times, moments, total=26.0)
    assert abs((_db(x, 15.0, 15.2) - _db(x, 5.0, 5.2)) - 6.0) < 1.5
    slap = SS._rec("slap")
    mains = [(t, a) for t, _g, a in puts if t in (5.0, 15.0) and len(a) > 1000]
    deep_main = [a for t, a in mains if t == 15.0][0]
    assert abs(len(deep_main) / len(slap) - 2 ** (2 / 12)) < 0.02                       # 2 semitones lower: longer by that factor
    weights = [(t, a) for t, _g, a in puts if t in (5.01, 15.01)]
    assert len(weights[0][1]) == len(SS._rec(SG.WEIGHT)) and len(weights[1][1]) == len(SS._rec(SG.WEIGHT)) + int(0.1 * SR)
    _l2, y, _p2 = _run(tmp_path, monkeypatch, rows, times, moments, total=26.0, music="const")
    assert np.max(np.abs(y)) <= 1.0                                                     # the finished file does not clip


def test_step3_blow_itself_can_be_the_greatest(monkeypatch):
    tick = np.zeros(int(0.2 * SR)); tick[0] = 1.0
    seen = []
    monkeypatch.setattr(SS, "_rec", lambda n: seen.append(n) or tick.copy())
    out = np.zeros(10 * SR); SG.blow(out, 8.0, _moment(0, "slap"))
    deep = np.zeros(10 * SR); SG.blow(deep, 8.0, _moment(0, "slap"), deep=True)
    k = int(8 * SR)
    assert deep[k] == out[k] * 10 ** (6 / 20)
    assert seen.count(SG.WEIGHT) == 2


# ------------------------------------------------------------------ step 4: never the same noise
def test_step4_a_third_time_is_pitched_and_a_fourth_in_120s_is_not_laid(tmp_path, monkeypatch):
    times = [0.5, 2.0, 12.0, 22.0, 32.0, 140.0, 149.0]
    rows = [_row(0), _row(1, "door"), _row(2, "door"), _row(3, "door"), _row(4, "door"), _row(5, "door"), _row(6)]
    laid, _x, puts = _run(tmp_path, monkeypatch, rows, times, total=152.0)
    assert [t for t, n in laid if n == "door"] == [2.0, 12.0, 22.0, 140.0]
    door = SS._rec("door")
    got = [_at(puts, t)[0] for t in (2.0, 12.0, 22.0, 140.0)]
    assert np.array_equal(got[0], door) and np.array_equal(got[1], door) and np.array_equal(got[3], door)
    assert abs(len(got[2]) / len(door) - 2 ** (2 / 12)) < 0.02                         # third time: 2 semitones lower


def test_step4_a_figures_deep_breath_is_breath_in_and_its_sisters_in_turn(tmp_path, monkeypatch):
    times = [0.5, 2.0, 12.0, 22.0, 32.0]
    rows = [_row(0), _row(1, "breath_in_deep"), _row(2, "breath_in_deep"), _row(3, "breath_in_deep"), _row(4, "breath_in_deep")]
    laid, _x, puts = _run(tmp_path, monkeypatch, rows, times, total=40.0)
    assert [n for _t, n in laid if n.startswith("breath")] == ["breath_in", "breath_in", "breath_in_2"]
    got = [_at(puts, t)[0] for t in (2.0, 12.0, 22.0)]
    assert np.array_equal(got[0], SS._rec("breath_in")) and np.array_equal(got[1], SS._rec("breath_in")) and np.array_equal(got[2], SS._rec("breath_in_2"))
    assert SS.recording("breath_in_deep", "somefilm") in ("breath_in", "breath_in_2", "breath_in_3", "breath_in_4")


def test_step4_steps_are_excepted(tmp_path, monkeypatch):
    times = [0.5, 2.0, 6.0, 10.0, 14.0]
    rows = [_row(0), _row(1, "steps_wood"), _row(2, "steps_wood"), _row(3, "steps_wood"), _row(4, "steps_wood")]
    laid, _x, puts = _run(tmp_path, monkeypatch, rows, times, total=20.0)
    assert [t for t, n in laid if n == "steps_wood"] == [2.0, 6.0, 10.0, 14.0]
    assert all(np.array_equal(_at(puts, t)[0], SS._rec("steps_wood")) for t in (2.0, 6.0, 10.0, 14.0))


# ------------------------------------------------------------------ step 5: birds
def test_step5_bird_rooms_lie_10_db_lower_under_a_close_picture_or_a_voice(tmp_path, monkeypatch):
    times = [0.5, 10.0, 19.5]

    def film(size, clock_times, groups=None):
        rows = [_row(0, place="park", size="room"), _row(1, place="park", size=size), _row(2, place="park", size="room")]
        return _run(tmp_path, monkeypatch, rows, clock_times, total=22.0, groups=groups)[1]

    far = film("room", times)
    close = film("face", times)
    assert abs((_db(close, 13.0, 16.0) - _db(far, 13.0, 16.0)) + 10.0) < 1.5            # close picture, no voice there
    voiced = film("room", [0.5, 4.0, 6.5, 10.0, 19.5], groups=[[0], [1, 2], [3], [4]])
    assert abs((_db(voiced, 4.5, 6.5) - _db(far, 4.5, 6.5)) + 10.0) < 1.5               # a voice there, far picture


def test_the_writer_is_told_the_stopped_world_rule_in_one_sentence():
    from whatifs import stagewrite as ST
    assert "while the world stands still only what the moving person does makes a sound" in ST.shots_system({"hero"})


# ------------------------------------------------------------------ the proof: no still world, no repeated sound, no deep blow, no birds
def test_a_film_without_still_world_or_a_repeated_sound_is_sample_for_sample_as_before(tmp_path, monkeypatch):
    from tests.test_soundonce_27dec import rooms_of_before
    monkeypatch.setattr(SG, "rooms", rooms_of_before)
    clock = {"words": [{"w": "one", "t0": 0.5, "t1": 0.9}, {"w": "two", "t0": 1.0, "t1": 1.4}, {"w": "", "t0": 4.0, "t1": 6.0}, {"w": "end", "t0": 8.0, "t1": 8.5}],
             "lines": [{"first": 0, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": ""}, {"first": 3, "last": 3, "who": ""}]}
    rows = [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day"}, {"line": 2, "word": 0, "kind": "scene", "place": "street", "light": "rain", "sound": "door"}]
    noise = np.random.default_rng(1).standard_normal(12 * SR) * 0.05
    path = str(tmp_path / "proof.wav")
    laid = SG.bed({"rows": rows, "plan": {}}, clock, 10.0, "SF1", path, SR, music=lambda n: noise[:n].copy())
    x, _r = sf.read(path)
    assert hashlib.sha256(np.asarray(x).tobytes()).hexdigest() == "c9bfd76b4fbfe056798b1f17cadd946d51a811cf9448b7c31b8f1a24481266c5"
    assert laid == [[8.0, "door"]] and SG.LAST["notes"] == [] and SG.LAST["left_out"] == []


def test_both_heart_sounds_are_the_persons_own_and_sound_in_a_stopped_world(tmp_path, monkeypatch):
    assert SG.classify_sound("heart_calm") == SG.classify_sound("heart_race") == "hand"
    times = [0.5, 4.0, 8.0, 12.0]
    rows = [_row(0, place="street"), _row(1, "heart_calm", "street", True), _row(2, "heart_race", "street", True), _row(3, place="street")]
    laid, _x, _p = _run(tmp_path, monkeypatch, rows, times, total=15.0)
    names = [n for _t, n in laid]
    assert "heart_calm" in names and "heart_race" in names and SG.LAST["left_out"] == []
