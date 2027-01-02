"""1 Jan 2027, order 8: music that opens and ends, places with air. Offline, made sounds, nothing bought."""
import os
import numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, musicmade as MM, stagesound as SO, storysound as SS
from tests.test_k38_music import FID, RATE, film, tune      # noqa: F401 (the fixture)

db = lambda x: 20 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12)
SR = 8000


# ------------------------------------------------------------------ 1. nothing paid is thrown away
def test_one_failed_piece_of_three_leaves_two_playing_and_its_neighbour_covers_it(film, setting):      # noqa: F811
    setting("FIRST_GO_ON", "TRUE")      # as it ships: what came back is told to the next try
    film.lyria.make = lambda k: tune(30.0, seed=k) if k in (2, 3) else tune(118.0, seed=k)      # the second piece is bad both times
    got = film.ready(); assert len(got) == 2 and [x["k"] for x in got] == [0, 2] and len(film.lyria) == 4 and FID in MM.LAID and not film.p["music"].get("off")
    a, b = (film.p["music"]["slots"][1][x] for x in ("a", "b")); y = MM.LAID[FID]; assert min(db(y[int(t * SS._SR):int((t + 4) * SS._SR)]) for t in np.arange(a, b - 5, 4)) > -60      # no hole where it failed
    assert "LAST TIME THIS CAME BACK, get it right at once: The piece plays for its whole ordered length" in film.lyria[2]["words"] and "CAME BACK" not in film.lyria[1]["words"]
    MM.LAID.clear(); assert len(film.ready()) == 2 and len(film.lyria) == 4 and FID in MM.LAID      # the next mix buys nothing


def test_no_time_left_waits_for_the_next_job_and_is_no_failure(film, monkeypatch):      # noqa: F811
    from whatifs import shorts2 as SH
    left = [30, 5]; monkeypatch.setattr(SH, "time_left_min", lambda: left.pop(0) if len(left) > 1 else left[0])
    with pytest.raises(CF.Waits): film.ready()
    assert len(film.p["music"]["pieces"]) == 1 and not film.p["music"].get("off")
    left[:] = [99]; assert len(film.ready()) == 3 and len(film.lyria) == 3      # the first piece was kept
    p = {"id": "K38LATE", "seconds": 200.0, "step": "sound", "title": "t", "plan": {}, "next": ""}; left[:] = [5]
    for _ in range(MM.WAITS_MOST):
        with pytest.raises(CF.Waits): film.ready(p)
    assert film.ready(p) is None      # ... and never for ever: the library then


def test_a_half_made_film_whose_music_was_switched_off_gets_its_good_pieces_back(film):      # noqa: F811
    film.ready(); kept = film.p["music"]; kept["pieces"] = [{k: v for k, v in x.items() if k != "k"} for x in kept["pieces"][:2]]; kept.pop("slots", None); kept.update(off=True, asked={"0": 1, "1": 1, "2": 2}, heard={"2": "a voice in it"}); MM.LAID.clear()
    assert len(film.ready()) == 2 and FID in MM.LAID and len(film.lyria) == 3


# ------------------------------------------------------------------ 2. it opens, and it ends
def _piece(path, secs, rise, head=1000.0, tail=500.0):
    t = np.arange(int(secs * SR)) / SR; f = np.where(t < 5, head, np.where(t > secs - 8, tail, 250.0)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.where((t < rise) & (t > 5), .05, .2) * np.clip((secs - t) / 5, 0, 1); sf.write(str(path), x.astype(np.float32), SR); return str(path)
def _share(y, f): p = np.abs(np.fft.rfft(y)) ** 2; q = np.fft.rfftfreq(len(y), 1 / SR); return p[abs(q - f) < 15].sum() / (p.sum() + 1e-20)


def test_the_first_seconds_of_the_music_are_heard_and_the_last_piece_ends_with_the_film(tmp_path):
    a = _piece(tmp_path / "a.wav", 80, 50); b = _piece(tmp_path / "b.wav", 100, 40); y = MM.lay([{"path": a, "a": 0.0, "b": 60.0, "at": 30.0}, {"path": b, "a": 60.0, "b": 120.0, "at": 90.0}], 120.0, SR)
    assert _share(y[:int(4.5 * SR)], 1000) > .9 and _share(y[-SR:], 500) > .9 and _share(y[-5 * SR:-4 * SR], 500) > .9
    lv = lambda s, e: db(y[int(s * SR):int(e * SR)]); assert lv(30.2, 33) > lv(26, 29.5) + 8 and lv(90.2, 93) > lv(86, 89.5) + 8 and lv(119.5, 120) < lv(114.5, 115) - 6 and len(y) == 120 * SR      # both great moments still meet the film's, and it comes to rest


def test_pieces_come_out_equally_clear():
    t = np.arange(20 * SR) / SR; low, high = np.sin(2 * np.pi * 100 * t), np.sin(2 * np.pi * 1200 * t); clear = .8 * low + .6 * high; dull = .99 * low + .16 * high; share = lambda x: MM._rms(high * np.mean(x * high) * 2) / MM._rms(x); far = lambda f: 20 * np.log10(share(f(clear)) / share(f(dull)))
    assert far(lambda x: x) > 10 and far(lambda x: MM.even(x, SR)) < 7 and np.array_equal(MM.even(high.astype(np.float32), SR), high.astype(np.float32))


# ------------------------------------------------------------------ 3. it comes forward only where nobody speaks and no blow is waited for
def test_the_music_comes_forward_in_the_gaps_and_never_before_a_blow(tmp_path):
    words = [{"w": "a", "t0": 3.0, "t1": 6.0}, {"w": "b", "t0": 6.3, "t1": 9.0}, {"w": "c", "t0": 12.0, "t1": 14.0}, {"w": "d", "t0": 18.0, "t1": 20.0}]; g = lambda blows=(), **k: 20 * np.log10(CF._gap_gain({"words": words, **k}, blows, 26 * SR, SR)); x = g()
    at = lambda y, s: y[int(s * SR)]; assert at(x, 1) == pytest.approx(4, abs=.1) and at(x, 10.5) == pytest.approx(4, abs=.1) and at(x, 25) == pytest.approx(4, abs=.1) and max(abs(at(x, s)) for s in (3.1, 5, 6.15, 7, 13, 19)) < .05
    y = g([{"t": 17.0, "great": True}, {"t": 10.5, "great": False}]); assert at(y, 16) < .05 and at(y, 16.9) < .05 and at(y, 10.5) == pytest.approx(4, abs=.1) and at(g(alone=[[2, 14.0, 14.8]]), 14.5) < .05
    n = np.random.default_rng(1).standard_normal(26 * SR) * .05; v = np.zeros(26 * SR)
    for w in words: v[int(w["t0"] * SR):int(w["t1"] * SR)] = .2 * np.sin(np.arange(int((w["t1"] - w["t0"]) * SR)) * .9)
    sf.write(str(tmp_path / "b.wav"), n, SR, subtype="FLOAT"); sf.write(str(tmp_path / "v.wav"), v, SR, subtype="FLOAT"); CF._duck_bed(str(tmp_path / "b.wav"), str(tmp_path / "v.wav"), {"words": words}); z = sf.read(str(tmp_path / "b.wav"))[0]; assert 5 < db(z[10 * SR:11 * SR]) - db(z[4 * SR:5 * SR]) <= 7.3


# ------------------------------------------------------------------ 6. places with air
def _rows(*places): return [{"kind": "scene", "place": p, "set": "square", "light": "day"} for p in places], [(90 * i, 90 * (i + 1)) for i in range(len(places))]


def test_a_place_by_the_window_sounds_and_only_nowhere_is_silent():
    rows, sp = _rows("by the window", "the castle gate", "the seashore", "the void"); y = SO.rooms(rows, sp, 12 * SS._SR, np.random.default_rng(1)); lv = [db(y[int((3 * i + .5) * SS._SR):int((3 * i + 2.4) * SS._SR)]) for i in range(4)]
    assert -90 < lv[0] < lv[1] < lv[2] and lv[3] < -200 and SO.SILENT_PLACES == {"the void"}; SO.SILENT_PLACES.clear()
    assert SO._recorded("the seashore")[0] == "sea" and SO._recorded("the great hall of glass", "square")[0] == "wind_leaves"      # never the traffic of the square its set was taken from
    assert SO._recorded("a farmhouse kitchen") == ("a farmhouse kitchen", 0.0, False)


def test_a_room_is_heard_just_before_it_is_seen():
    rows, sp = _rows("the void", "the beach"); y = SO.rooms(rows, sp, 6 * SS._SR, np.random.default_rng(1)); a = lambda s, e: db(y[int(s * SS._SR):int(e * SS._SR)]); assert a(0, 2.59) < -200 and a(2.75, 3.0) > a(3.5, 5.5) - 9; SO.SILENT_PLACES.clear()
