"""1 Jan 2027: the cell SOUND_NEW_ON. Off = the sound before it, sample by sample: the old functions lie word for word in tests/data/sound_before_1jan.txt and are played beside today's. On = a great blow with a drum's body. Offline, made-up sound."""
import os; os.environ.setdefault("WI_FAKE", "1")
import copy, re
import numpy as np, pytest, soundfile as sf
from whatifs import breath as BR, comicfilm as CF, musicmade as MM, shortab as AB, stagesound as SO, storysound as SS, storyvoice as SV, voice as V

R = SS._SR
MODS = {"stagesound": SO, "breath": BR, "storyvoice": SV, "storysound": SS, "musicmade": MM}


@pytest.fixture
def before():
    """{module: its names, with the old functions in the place of the new ones}"""
    text = open(os.path.join(os.path.dirname(__file__), "data", "sound_before_1jan.txt"), encoding="utf-8").read(); out = {}
    for mod, code in re.findall(r"^#### (\w+)\n(.*?)(?=^#### |\Z)", text, re.M | re.S):
        g = out.setdefault(mod, dict(vars(MODS[mod]))); exec(compile(code, mod, "exec"), g)
    out["storyvoice"].update(LEVEL_DB=1.5, QUIET_DB=4.0, LOUD_DB=3.0); out["storysound"]["ROOMS"] = tuple((rx.replace("wind(?!ow)", "wind"), k) for rx, k in SS.ROOMS); return out


def _voice(secs, f=120.0, a=.12, sr=R):
    t = np.arange(int(secs * sr)) / sr; y = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 40)) * (.15 + np.sin(2 * np.pi * 2 * t) ** 4); return y * a / np.sqrt(np.mean(y ** 2))


def _take(sr=R):
    """Three speakers' lines: two takes of the narrator, the second duller and louder; a strike inside a take; a deep voice beside him."""
    units, lines, x, t = [], [], [np.zeros(int(.1 * sr))], .1
    for i, (who, take, f, a) in enumerate((("", "0", 120, .1), ("", "0", 120, .1), ("giant", "1", 60, .03), ("", "2", 118, .2), ("", "2", 118, .2), ("", "3", 121, .1))):
        y = _voice(3.0, f, a, sr); y = np.convolve(y, np.ones(12) / 12, "same") if take == "2" else y; units.append({"line": i, "who": who, "start": t, "end": t + 3.0, "take": take, "words": [{"w": "it" if k < 5 else "fell.", "s": round(t + .5 * k, 3), "e": round(t + .5 * k + .47, 3)} for k in range(6)]})
        lines.append({"say": "it it it it it fell.", "who": who, **({"strike": True} if i == 0 else {"climax": True} if i == 3 else {})}); x += [y, np.zeros(int(.3 * sr))]; t = round(t + 3.3, 3)
    return np.concatenate(x), units, lines


def _blows(): return [dict({"deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": None, "build": False}, **b) for b in ({"t": 1.5, "name": "thud"}, {"t": 7.0, "name": "metal_clang"}, {"t": 13.1, "name": "door_slam", "deep": True, "under": 0.0}, {"t": 17.0, "name": "splash"})]


def _mixed(g, folder, x, blows, alone=()):
    path = str(folder / "mix.wav"); sf.write(path, np.stack([x, x], 1).astype(np.float32), R, subtype="FLOAT"); sf.write(AB.stem_paths(path)["voice"], x.astype(np.float32), R, subtype="FLOAT")
    b = copy.deepcopy(blows); g["great_blows"]([7.0, 13.1], b); g["LAST"].update(blows=b, hush=None, alone=list(alone)); SO.alone({"alone": [list(a) for a in alone]}, b) if alone else None; got = g["lift"](path); return got, sf.read(path)[0]


# ------------------------------------------------------------------ off: the sound before it
def test_off_every_blow_and_the_whole_lifted_mix_are_the_old_ones(tmp_path, setting, before):
    setting("SOUND_NEW_ON", "FALSE"); old = before["stagesound"]; x, units, _l = _take()
    for name in ("door_slam", "thud", "splash", "metal_clang"):
        for kw in ({}, {"deep": True}, {"great": True}, {"great": True, "deep": True, "struck": True}):
            a, b = np.zeros(4 * R), np.zeros(4 * R); SO.blow(a, 0.0, {"hit_sound": name}, **kw); old["blow"](b, 0.0, {"hit_sound": name}, **kw); assert a.any() and np.array_equal(a, b), (name, kw)
    assert np.array_equal(SO.great_body(R), old["great_body"](R)) and np.array_equal(SO.riser(3 * R, R, "a"), old["riser"](3 * R, R, "a"))
    for alone in ((), ((3, 13.0, 14.4),)):
        a, y = _mixed(vars(SO), tmp_path, x, _blows(), alone); b, z = _mixed(old, tmp_path, x, _blows(), alone); assert a == b and len(a) == 4 and np.array_equal(y, z) and not np.array_equal(y[:, 0], x.astype(np.float32))


def test_off_the_places_and_the_voices_are_the_old_ones(setting, before):
    setting("SOUND_NEW_ON", "FALSE"); rows = [{"kind": "scene", "place": p, "set": "", "light": "day", "line": i} for i, p in enumerate(("the harbour wall", "sea", "forest", "a window"))]; sp = [(0, 90), (90, 180), (180, 270), (270, 330)]; n = 11 * R
    a = SO.rooms(rows, sp, n, np.random.default_rng(1)); assert np.array_equal(a, before["stagesound"]["rooms"](rows, sp, n, np.random.default_rng(1))) and not SO.SILENT_PLACES
    x, units, lines = _take(); assert np.array_equal(BR.one_voice(x, units, lines, R), before["breath"]["one_voice"](x, units, lines, R))
    (y, u, alone), (z, w, other) = BR.room_for_the_blow(x, units, lines, R), before["breath"]["room_for_the_blow"](x, units, lines, R); assert np.array_equal(y, z) and u == w and alone == other
    parts = [_voice(1.0, f, a, V.SR) for f, a in ((120, .1), (60, .03), (120, .2), (118, .05))]; who, tones = ["", "", "", ""], ["", "whispering", "shouting", ""]
    for f, kw in (("lifts", ()), ("speaker_gains", (tones,))): assert getattr(SV, f)(parts, who, *kw) == before["storyvoice"][f](parts, who, *kw)
    assert [SS.room_kind(w) for w in ("by the window", "a windy cliff", "rain")] == [before["storysound"]["room_kind"](w) for w in ("by the window", "a windy cliff", "rain")] and [MM.pieces_n(t) for t in (200, 400, 900)] == [before["musicmade"]["pieces_n"](t) for t in (200, 400, 900)]


def test_off_the_film_asks_for_none_of_the_new_steps(setting):
    """What is not a function of its own is asked at its place: each of these lines stands behind the cell."""
    src = open(CF.__file__, encoding="utf-8").read(); mus = open(MM.__file__, encoding="utf-8").read()
    for want in ("BR.other_voices(wave, units, lines, rate or 48000) if BR.new_sound() else wave", "clock_of(units)) if BR.new_sound() else set()", 'v["clock"] if new else None', "SO.guarded(laid) if new else", "if new and (staged(script)", 'get("great_words") or ()) if new else set()'): assert src.count(want) == 1, want
    for name in ("BR.other_voices(", "BR.great_words(", "SO.guarded(", "SO.phone_check(", "SO.word_rooms("): assert src.count(name) == 1, name
    assert mus.count("even(x, sr) if _new() else x") == 1 and mus.count("_new() and not i, _new() and i == len(pieces) - 1") == 1
    import whatifs.core as C; text = C.DEFAULTS["SOUND_NEW_ON"][1]; assert "heard again on 8 January 2027" in text      # nobody has to remember it


# ------------------------------------------------------------------ on: the drum
def _rough(x, r):
    """How much of what lies over 400 Hz is chopped 30 to 150 times a second."""
    F = np.fft.rfft(x); F[np.fft.rfftfreq(len(x), 1 / r) < 400] = 0; h = np.zeros(len(x), complex); h[:len(F)] = 2 * F; E = np.abs(np.fft.rfft(np.abs(np.fft.ifft(h)))); g = np.fft.rfftfreq(len(x), 1 / r); return np.sqrt(np.sum(E[(g > 30) & (g < 150)] ** 2) / np.sum(E[g < 30] ** 2))


def test_on_the_great_blow_does_not_crackle_and_stands_over_the_narrator_on_a_phone(tmp_path, setting):
    x = np.zeros(6 * R); x[:2 * R], x[int(3.6 * R):] = _voice(2.0), _voice(2.4); top = float(np.quantile(np.abs(x[np.abs(x) > .01]), .999)); said = np.sqrt(np.mean(SO._phone(x, R)[np.abs(x) > .02 * np.abs(x).max()] ** 2)); got = {}
    for on in ("FALSE", "TRUE"):
        setting("SOUND_NEW_ON", on); path = str(tmp_path / (on + ".wav")); sf.write(path, np.stack([x, x], 1).astype(np.float32), R, subtype="FLOAT"); sf.write(AB.stem_paths(path)["voice"], x.astype(np.float32), R, subtype="FLOAT")
        SO.LAST.update(blows=[{"t": 2.2, "name": "door_slam", "deep": False, "great": True, "pitch": 0, "under": SO.GREAT_UNDER_DB, "gain": 1.0, "x": None, "build": False}], hush=None, alone=[]); SO.lift(path); d = sf.read(path)[0].mean(1) - x; w = d[int(2.234 * R):int(2.584 * R)]
        got[on] = 20 * np.log10(np.sqrt(np.mean(SO._phone(d[int(2.2 * R):], R)[int(.034 * R):int(.384 * R)] ** 2)) / said); assert np.abs(d).max() <= top * 1.02
    assert got["TRUE"] >= 1.5 and got["TRUE"] > got["FALSE"], got
    body = SO.great_body(R)[:int(.5 * R)]; n = len(body); noise = np.random.default_rng(3).standard_normal(n); t = np.arange(n) / R; k = np.fft.rfftfreq(n, 1 / R); c = np.fft.irfft(np.fft.rfft(noise) * np.exp(-.5 * (np.log(np.maximum(k, 1) / 700) / .6) ** 2), n) * np.exp(-t / .3); old = np.tanh(1.8 * (2.0 * np.sin(2 * np.pi * np.cumsum(40 + 70 * np.exp(-t / .07)) / R) * np.exp(-t / .38) + 2.5 * c / np.abs(c).max()) / 4)
    assert _rough(body, R) < .7 * _rough(old, R)      # the noise of 1 January, which one of two listeners heard as a loudspeaker breaking


def test_on_a_great_blow_in_a_silence_of_its_own_is_heard_on_a_phone_too(tmp_path, setting):
    setting("SOUND_NEW_ON", "TRUE"); x = np.zeros(6 * R); x[:2 * R], x[3 * R:] = _voice(2.0), _voice(3.0); blows = [{"t": 2.05, "name": "thud", "deep": False, "great": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False, "alone": (2.0, 3.0)}]
    path, voice = str(tmp_path / "m.wav"), str(tmp_path / "v.wav"); sf.write(path, np.stack([x, x], 1).astype(np.float32), R, subtype="FLOAT"); sf.write(voice, x.astype(np.float32), R, subtype="FLOAT"); sf.write(AB.stem_paths(path)["voice"], x.astype(np.float32), R, subtype="FLOAT")
    SO.LAST.update(blows=blows, hush=None, alone=[]); SO.lift(path); got = SO.phone_check(path, voice, blows); assert len(got) == 1 and got[0]["over"] >= 1.5, got
