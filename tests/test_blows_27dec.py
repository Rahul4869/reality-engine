"""27 Dec 2026: the ending of our first long film, mixed: its greatest slap peaked 15 dB UNDER a speaking voice, because every sound lay in the bed and the bed is set under the voice; and the slap that stops the world was not laid at all, being the fourth slap in two minutes. What is DONE in a film is laid over the finished mix against the voice; only rooms, weather and music stay in the bed; a big moment's blow is never left out."""
import functools
import inspect

import numpy as np
import soundfile as sf

from tests.test_stillsound_27dec import SR, _moment, _row, _run
from whatifs import comicfilm as CF, scenecut as CUT, score as SC, shortab as AB, stagerows as SR_, stagesound as SG, storysound as SS

P = lambda x, a, b: 20 * np.log10(np.max(np.abs(x[int(a * SR):int(b * SR)])) + 1e-9)


def _mixed(tmp_path, monkeypatch, moments, rows, times, total=30.0, music="const"):
    """(laid, the mix before lift, after it, the voice's peak): a voice speaks from 1 to 9 s, about four words a second."""
    was_bed = SG.bed; monkeypatch.setattr(SG, "bed", functools.partial(was_bed, apart=True)); laid, bed, _p = _run(tmp_path, monkeypatch, rows, times, moments, total=total, music=music); monkeypatch.setattr(SG, "bed", was_bed)
    b, v, o = (str(tmp_path / f) for f in ("bed.wav", "voice.wav", "mix.wav")); t = np.arange(int(total * SR)) / SR
    sf.write(b, bed, SR); sf.write(v, 0.5 * np.sin(2 * np.pi * 180 * t) * np.sin(2 * np.pi * 2 * t) ** 24 * ((t > 1) & (t < 9)), SR); AB.mix(b, v, o, under_db=17.0)
    was = sf.read(o)[0][:, 0]; SG.lift(o); x = sf.read(o)[0][:, 0]; return laid, was, x, P(x, 2, 2.9) if not any(2 <= t0 < 3 for t0 in times) else P(was, 2, 8)


def test_the_greatest_blow_is_as_loud_as_a_voice_and_the_others_4_db_less(tmp_path, monkeypatch):
    rows = [_row(0), _row(1), _row(2), _row(3)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [_moment(1, "slap"), _moment(2, "slap")], rows, [1.0, 14.0, 24.0, 28.0])
    assert abs(P(x, 24, 24.4) - voice) < 1.5 and abs(P(x, 14, 14.4) - voice + 4) < 1.5, (voice, P(x, 14, 14.4), P(x, 24, 24.4))
    assert abs(P(x, 18, 20) - P(was, 18, 20)) < 0.1, "what is no deed stays where it was"


def test_every_deed_is_heard_8_db_under_a_voice_and_14_while_somebody_speaks(tmp_path, monkeypatch):
    rows = [_row(0), _row(1, "door"), _row(2, "door"), _row(3)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [], rows, [1.0, 5.0, 14.0, 24.0], music="zero")
    d = x - was; assert abs(P(d, 14, 17) - voice + 8) < 1 and abs(P(d, 5, 8) - voice + 14) < 1, (voice, P(d, 5, 8), P(d, 14, 17))
    assert P(was, 14, 17) < -80, "it is no longer in the bed"


def test_a_deed_falls_back_when_a_voice_begins_over_it(tmp_path, monkeypatch):
    rows = [_row(0), _row(1)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [], [_row(0, "steps_wood"), _row(1)], [0.0, 9.5], music="zero"); d = x - was
    assert P(d, 1.2, 4) < voice - 13, (voice, P(d, 0, 0.9), P(d, 1.2, 4))


def test_in_a_stopped_world_what_he_does_is_5_db_under_a_voice(tmp_path, monkeypatch):
    rows = [_row(0), _row(1, "steps_wood", still=True), _row(2, "truck_by"), _row(3)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [_moment(2, "slap")], rows, [1.0, 12.0, 18.0, 26.0], music="zero"); d = x - was
    assert abs(P(d, 12, 16) - voice + 5) < 1 and -9 < P(d, 18.6, 22) - voice < -7, (voice, P(d, 12, 16), P(d, 18.6, 22))


def test_rooms_weather_and_music_stay_in_the_bed(tmp_path, monkeypatch):
    rows = [_row(0), _row(1, "street"), _row(2)]; laid, was, x, _v = _mixed(tmp_path, monkeypatch, [], rows, [1.0, 12.0, 26.0])
    assert [12.0, "street"] in laid and np.array_equal(was, x) and P(was, 12, 14) > -60


def test_a_blow_over_a_word_gives_way_alone_and_nothing_else_gets_quieter(tmp_path, monkeypatch):
    rows = [_row(0), _row(1), _row(2)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [_moment(1, "slap")], rows, [1.0, 5.0, 24.0])
    assert np.max(np.abs(x)) <= SG.LIFT_TOP + 0.01 and np.allclose(x[:int(4.5 * SR)], was[:int(4.5 * SR)], atol=1e-4) and np.allclose(x[int(9 * SR):], was[int(9 * SR):], atol=1e-4)
    assert P(x - was, 5, 5.4) > voice - 12, "it is still heard"


def test_a_moments_blow_is_never_left_out_and_every_sound_left_out_is_named_with_its_second(tmp_path, monkeypatch):
    times = [0.5] + [4.0 + 9 * i for i in range(7)]; rows = [_row(0)] + [_row(i, "slap" if i < 5 else "") for i in range(1, 8)]
    laid, _x, _p = _run(tmp_path, monkeypatch, rows, times, [_moment(6, "slap"), _moment(7, "slap")], total=70.0)
    assert [t for t, n in laid if n == "slap"] == times[1:5] + times[6:8], laid      # a blow that is seen is heard, varied from the third time on
    laid, _x, _p = _run(tmp_path, monkeypatch, [_row(0)] + [_row(i, "paper") for i in range(1, 8)], times, total=70.0)
    gone = [t for t in times[1:] if [t, "paper"] not in laid]
    assert len(gone) > 1 and all(any(f"same sound: paper at {t:g}s" in n for n in SG.LAST["notes"]) for t in gone), SG.LAST["notes"]


def test_the_hush_before_the_greatest_blow_stays_empty_and_what_grows_before_it_is_heard(tmp_path, monkeypatch):
    m = dict(_moment(3, "slap", out_from=-1.0), build=[{"from": -4.0, "to": -1.0, "sound": "heart_race", "cut": True}])
    rows = [_row(0), _row(1, still=True), _row(2, "paper", still=True), _row(3)]; laid, was, x, voice = _mixed(tmp_path, monkeypatch, [m], rows, [1.0, 12.0, 19.5, 20.0])
    assert np.max(np.abs((x - was)[int(19.05 * SR):int(19.99 * SR)])) < 1e-3 and any("paper at 19.5s" in n for n in SG.LAST["notes"]), "nothing is laid into the hush, and it is told"
    assert -9.5 < P(x, 16.5, 18.9) - voice < -6, "the heart is heard"


def test_the_gaps_hold_in_the_finished_sound_where_the_voice_was_pressed(tmp_path, monkeypatch):
    lift = SG.lift; monkeypatch.setattr(SG, "lift", lambda p: (SS.loud(p), lift(p), AB.master(p, []))[1])      # as comicfilm.sound does it: what is laid before loud() comes out nearer to the voice than ordered (measured: 5 dB became 1.7)
    rows = [_row(0), _row(1, "door"), _row(2), _row(3)]; _l, _was, x, voice = _mixed(tmp_path, monkeypatch, [_moment(2, "slap")], rows, [1.0, 14.0, 24.0, 28.0], music="zero")
    assert abs(P(x, 14, 17) - voice + 8) < 1.5 and abs(P(x, 24, 24.4) - voice) < 1.5, (voice, P(x, 14, 17), P(x, 24, 24.4))


def test_a_film_is_lifted_after_it_is_made_as_loud_as_every_film_and_its_shorts_take_that_sound():
    s = inspect.getsource(CF.sound); assert s.index("AB.mix(") < s.index("SS.loud(") < s.index("SO.lift(") < s.index("AB.master(") and "apart=True" in inspect.getsource(CF.bed)
    assert 'cut_sound(os.path.join(src, "film.mp4")' in inspect.getsource(CUT)      # an upright Short is cut out of the finished film's sound, never mixed again


# ------------------------------------------------------------------ what the ear asked for in the chosen version (27 Dec 2026)
def test_a_row_may_say_how_much_louder_its_sound_or_softer_its_room_is(tmp_path, monkeypatch):
    rows = [_row(0), dict(_row(1, "paper"), sound_db=4), dict(_row(2, "breath_in_4"), sound_db=-6), _row(3)]; _l, was, x, voice = _mixed(tmp_path, monkeypatch, [], rows, [1.0, 12.0, 18.0, 26.0], music="zero"); d = x - was
    assert abs(P(d, 12, 14) - voice + 4) < 1 and abs(P(d, 18, 20) - voice + 14) < 1
    room = lambda db: _run(tmp_path, monkeypatch, [_row(0, place="street"), dict(_row(1, place="street"), **({"room_db": db} if db else {})), _row(2, place="street")], [0.0, 10.0, 19.5], total=20.0)[1]
    a, b = room(0), room(-9); assert abs(P(a, 1, 9) - P(b, 1, 9)) < 0.01 and abs(P(a, 10.5, 19) - P(b, 10.5, 19) - 9) < 0.1


def test_only_a_sane_number_stays_in_the_row():
    r = SR_.clean(dict(_row(0, "paper"), sound_db=4, room_db=-9)); assert (r["sound_db"], r["room_db"]) == (4, -9)
    for bad in ("4", True, None, 40, float("nan")): assert "sound_db" not in SR_.clean(dict(_row(0, "paper"), sound_db=bad)), bad


def test_the_world_is_silent_from_the_blow_that_stops_it_not_from_the_row_after(tmp_path, monkeypatch):
    rows = [_row(0, place="street"), _row(1, place="street"), _row(2, place="street", still=True), _row(3, place="street")]; go = lambda ms: _run(tmp_path, monkeypatch, rows, [0.0, 8.0, 9.6, 15.0], ms, total=20.0)[1]
    bed = go([_moment(1, "")]); plain = go([]); assert P(plain, 8.5, 9.4) - P(bed, 8.5, 9.4) > 25, "a road swelled for 1.6 s after the slap"
    assert P(bed, 2, 7) > -45


def test_a_recording_ends_with_its_sound_not_with_the_hiss_of_its_room():
    x = np.abs(SS._rec("breath_in_3")); assert len(x) / SR < 1.0, "0.8 s of hiss after the gasp, heard as a bus that already runs"
    x = np.asarray(SS._rec("boots_drag")); f = np.abs(np.fft.rfft(x)) ** 2; w = np.fft.rfftfreq(len(x), 1 / SR); assert f[w < 100].sum() / f.sum() < 0.5, "boots that scrape, no rumble"


def test_the_music_too_is_silent_from_the_blow_that_stops_the_world():
    a, b = (inspect.getsource(m) for m in (SG._still_runs, SC._plan if hasattr(SC, "_plan") else SC.plan)); assert "stops_at(" in a and "stops_at(" in b
    assert SG.stops_at(9.6, [3.0, 8.0]) == 8.0 and SG.stops_at(9.6, [3.0]) == 9.6 and SG.stops_at(9.6, [9.6, 12.0]) == 9.6
