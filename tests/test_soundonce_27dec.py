"""27 Dec 2026: NO SOUND TWICE, NO SOUND SWALLOWED (whatifs/stagesound.py bed): the opening, the deeds and the moments are planned in one list before mixing; the same sound within 1.2 s is laid once at the seen contact, and a deed's hit inside a deep hush (or within 0.5 s before the blow) is the blow itself. Small papers, no network."""
import hashlib

import numpy as np
import soundfile as sf

from whatifs import stagesound as SG, storysound as SS

SR = SS._SR


def _row(line, sound=""):
    return {"kind": "scene", "line": line, "word": 0, "place": "void", "light": "day", "who": [], "things": [], "camera": {}, "sound": sound}


def _moment(line, word, at, hit, out_from=-0.4, out_to=0.0):
    return {"line": line, "word": word, "at": at, "build": [], "out_from": out_from, "out_to": out_to, "hit_sound": hit, "face_from": 0.2, "face_to": 1.0}


def _run(tmp_path, monkeypatch, words, rows, moments, hand=False, music="zero", total=12.0):
    clock = {"words": [{"w": w, "t0": t, "t1": t + 0.4} for w, t in words], "lines": [{"first": i, "last": i, "who": ""} for i in range(len(words))]}
    script = {"rows": rows, "lines": [{} for _ in words]}
    script["moments" if hand else "paper"] = moments if hand else {"moments": moments}
    names = {str(r.get("sound") or "") for r in rows} | {str(m.get("hit_sound") or "") for m in moments} | {"slap"}
    by_id = {id(SS._rec(n)): n for n in names if n and SS._rec(n) is not None}
    pitched_slap = SS._shift(SS._rec("slap"), -2)      # the greatest blow pitched down (27 Dec stillsound): the same slap, another array
    put = []
    real = SS._put

    def seen(out, t, x, *a, **k):
        if id(x) in by_id:
            put.append((by_id[id(x)], round(float(t), 3)))
        elif pitched_slap is not None and len(x) == len(pitched_slap) and np.array_equal(x, pitched_slap):
            put.append(("slap", round(float(t), 3)))
        return real(out, t, x, *a, **k)

    monkeypatch.setattr(SS, "_put", seen)
    tune = (lambda n: np.full(n, 0.1)) if music == "const" else (lambda n: np.zeros(n))
    path = str(tmp_path / "bed.wav")
    laid = SG.bed(script, clock, total, "T1", path, SR, tune)
    x, _r = sf.read(path)
    return put, laid, x


def _puts(put, name):
    return [t for n, t in put if n == name]


def _rms(x, a, b):
    return 20 * np.log10(np.sqrt(np.mean(x[int(a * SR):int(b * SR)] ** 2)) + 1e-9)


def test_opening_slap_is_laid_once_from_the_one_list(tmp_path, monkeypatch):
    words = [("One", 0.2), ("two", 3.0)]
    put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0, "slap"), _row(1)], [_moment(0, "One", 0.0, "slap", out_from=-0.5)], hand=True, total=5.0)
    assert _puts(put, "slap") == [0.0] and [v for v in laid if v[1] == "slap"] == [[0.0, "slap"]]
    assert SG.LAST["plan"] and {"t": 0.0, "name": "slap", "whence": "opening", "gain": SS.HIT_PEAK} in SG.LAST["plan"]
    assert not [e for e in SG.LAST["plan"] if e["whence"] == "moment" and e["name"] == "slap"]
    assert len(SG.LAST["notes"]) == 1 and "sound once" in SG.LAST["notes"][0] and "slap" in SG.LAST["notes"][0]


def test_a_door_slammed_twice_is_laid_once_at_the_deed(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 9.0)]
    put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "door_slam"), _row(2)], [_moment(1, "two", 1.0, "door")])
    assert _puts(put, "door") == [5.0] and _puts(put, "door_slam") == [] and laid == [[5.0, "door"]]      # mend: the hit keeps its force, laid once at the deed by blow; the deed's own copy is not laid
    assert [e for e in SG.LAST["plan"] if e["name"] == "door"] == [{"t": 5.0, "name": "door", "whence": "moment", "gain": SS.HIT_PEAK * 10 ** (SG.DEEP_BLOW_DB / 20)}]      # the only moment is the deep one: 6 dB over
    assert len(SG.LAST["notes"]) == 1 and "sound once" in SG.LAST["notes"][0]


def test_falling_pots_are_laid_once_at_the_deed(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 9.0)]
    put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "pots_fall"), _row(2)], [_moment(1, "two", 1.0, "plate_break")])
    assert _puts(put, "plate_break") == [5.0] and _puts(put, "pots_fall") == [] and laid == [[5.0, "plate_break"]]
    assert len(SG.LAST["notes"]) == 1 and "sound once" in SG.LAST["notes"][0]


def test_a_small_table_sound_is_laid_once_at_the_deed(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 9.0)]
    put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "table_bang"), _row(2)], [_moment(1, "two", 1.0, "thud")])
    assert _puts(put, "thud") == [5.0] and _puts(put, "table_bang") == [] and laid == [[5.0, "thud"]]
    assert len(SG.LAST["notes"]) == 1 and "sound once" in SG.LAST["notes"][0]


def test_a_slap_inside_the_deep_hush_is_the_blow(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 9.0)]
    put, laid, x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "slap"), _row(2)], [_moment(1, "two", 0.25, "slap", out_from=-1.6, out_to=0.0)], music="const")
    assert _puts(put, "slap") == [5.0] and laid == [[5.0, "slap"]]          # not swallowed in the hush, and no second blow at 5.25 s
    assert _rms(x, 5.0, 5.2) > _rms(x, 4.8, 5.0) + 10                        # the deed stands out of the hush at full level
    assert [e["t"] for e in SG.LAST["plan"] if e["name"] == "slap"] == [5.0]
    assert len(SG.LAST["notes"]) == 1 and "sound once" in SG.LAST["notes"][0] and "hush" in SG.LAST["notes"][0]


def test_a_ringing_phone_stays(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 5.6), ("four", 9.0)]
    _put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "phone_ring_office"), _row(2, "phone_ring_office"), _row(3)], [])
    assert laid == [[5.0, "phone_ring_office"], [5.6, "phone_ring_office"]] and SG.LAST["notes"] == []


def test_four_knocks_stay(tmp_path, monkeypatch):
    words = [("One", 0.5), ("a", 5.0), ("b", 5.4), ("c", 5.8), ("d", 6.2), ("e", 9.0)]
    _put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "door_knock"), _row(2, "door_knock"), _row(3, "door_knock"), _row(4, "door_knock"), _row(5)], [])
    assert [t for t, _n in laid] == [5.0, 5.4, 5.8, 6.2] and SG.LAST["notes"] == []


def test_two_slaps_three_seconds_apart_stay_both(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 8.0)]
    put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1), _row(2)], [_moment(1, "two", 0.0, "slap"), _moment(2, "three", 0.0, "slap")])
    assert _puts(put, "slap") == [5.0, 8.0] and laid == [[5.0, "slap"], [8.0, "slap"]] and SG.LAST["notes"] == []


def rooms_of_before(rows, sp, n, rng, clock=None, at=(), still=None):
    """The places as they were laid until 31 Dec 2026: cut at the shot, no air for a place without a recording (1 Jan 2027 decided otherwise: tests/test_air_1jan.py). With it held still, all else is sample for sample as before."""
    from whatifs.comicfilm import FPS
    out = np.zeros(n)
    for a, b, w in SG._room_runs(rows, sp):
        i, j = int(a / FPS * SS._SR), min(n, int(b / FPS * SS._SR)); x = SS.room(w, j - i, rng) if j - i > 100 else None
        if x is not None: k = min(len(x) // 2, int(0.03 * SS._SR)); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); out[i:j] += x * SG.ROOM_G
    factor = SG._room_factor(rows, sp, n, clock, at, still)
    return out if factor is None else out * factor


def _nocase(tmp_path):
    clock = {"words": [{"w": "one", "t0": 0.5, "t1": 0.9}, {"w": "two", "t0": 1.0, "t1": 1.4}, {"w": "", "t0": 4.0, "t1": 6.0}, {"w": "end", "t0": 8.0, "t1": 8.5}],
             "lines": [{"first": 0, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": ""}, {"first": 3, "last": 3, "who": ""}]}
    rows = [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day"}, {"line": 2, "word": 0, "kind": "scene", "place": "street", "light": "rain", "sound": "door"}]
    moment = {"line": 2, "word": 0, "at": 0.0, "build": [], "out_from": -1.6, "out_to": 0.0, "hit_sound": "slap", "face_from": 0.2, "face_to": 1.4}
    noise = np.random.default_rng(1).standard_normal(12 * SR) * 0.05
    path = str(tmp_path / "nocase.wav")
    laid = SG.bed({"rows": rows, "moments": [moment], "plan": {}}, clock, 10.0, "SF1", path, SR, music=lambda n: noise[:n].copy())
    x, _r = sf.read(path)
    return x, laid


def test_a_film_without_a_case_gives_the_same_samples_as_before(tmp_path, monkeypatch):
    monkeypatch.setattr(SG, "rooms", rooms_of_before)
    x, laid = _nocase(tmp_path)
    assert hashlib.sha256(np.asarray(x).tobytes()).hexdigest() == "fe3f651eb9bc9bcaf22d9f9d234ad0ead43c1e8f87ce08aca4884140967cd06a"      # anew for the greatest blow (27 Dec stillsound): the deep slap is 6 dB over, pitched down, its weight longer
    assert laid == [[0.0, "slap"], [8.0, "door"], [8.0, "slap"]] and SG.LAST["notes"] == []
    assert {"opening", "deed", "moment", "room"} <= {e["whence"] for e in SG.LAST["plan"]}
    assert all(set(e) == {"t", "name", "whence", "gain"} for e in SG.LAST["plan"])

def test_a_moments_hit_keeps_its_force_when_a_deed_is_the_same_sound(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 9.0)]
    for moment_at, deed in ((0.25, "slap"), (-0.9, "slap")):      # a deed before the blow (rescued) and one behind it (inside 1.2 s)
        got = []
        for rows in ([_row(0), _row(1, deed), _row(2)], [_row(0), _row(1), _row(2)]):
            put, _laid, x = _run(tmp_path, monkeypatch, words, rows, [_moment(1, "two", moment_at, "slap")])
            e, = [q for q in SG.LAST["plan"] if q["name"] == "slap"]; at = int(round(e["t"] * SR))      # where _put lays it
            got.append((e["gain"], len(_puts(put, "slap")), x[at:at + int(0.5 * SR)].copy()))
        assert got[0][:2] == got[1][:2] and got[0][1] == 1 and got[0][0] >= SS.HIT_PEAK * 10 ** (SG.DEEP_BLOW_DB / 20) - 1e-9
        assert np.abs(got[0][2] - got[1][2]).max() < 1e-3, moment_at      # the blow and its low weight, sample for sample


def test_a_creak_is_no_slam_and_a_drip_is_no_bang():
    for a, b in (("door_creak", "door_slam"), ("door_lock", "slam"), ("garage_door", "door"), ("table_drip", "table_bang"), ("waterfall", "thud"), ("icecream_fall", "thud")):
        assert not SG._same_sound(a, b), (a, b)
    assert SG._same_sound("door_slam", "bang") and SG._same_sound("table_bang", "thud")


def test_a_creak_and_a_slam_both_stand(tmp_path, monkeypatch):
    words = [("One", 0.5), ("two", 5.0), ("three", 5.8), ("four", 9.0)]
    _put, laid, _x = _run(tmp_path, monkeypatch, words, [_row(0), _row(1, "door_creak"), _row(2, "door_slam"), _row(3)], [])
    assert [n for _t, n in laid] == ["door_creak", "door_slam"] and SG.LAST["notes"] == []
