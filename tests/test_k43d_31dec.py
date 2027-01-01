"""K43d (31 Dec 2026): the narrator in one breath and one voice, few turns, a great blow heard alone. Offline, made-up sound."""
import numpy as np, pytest, soundfile as sf
from whatifs import breath as BR, shortab as AB, stagesound as SO, storysound as SS, voiceheard as VH

R = 48000


def _voiced(secs, a=0.2, f=120.0, tilt=1.0):
    t = np.arange(int(secs * R)) / R; y = sum(np.sin(2 * np.pi * f * k * t) / k ** tilt for k in range(1, 40)); y *= a / np.sqrt(np.mean(y ** 2))
    k = int(.01 * R); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); return y


def _noise(secs, lo, hi, a, seed=1):
    n = int(secs * R); F = np.fft.rfft(np.random.default_rng(seed).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / R); F[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(F, n); y *= a / np.sqrt(np.mean(y ** 2)); k = int(.02 * R); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); return y


def _lay(parts, secs):
    x = np.random.default_rng(9).standard_normal(int(secs * R)) * 2e-4
    for at, y in parts: i = int(at * R); x[i:i + len(y)] += y
    return x


def _db(x): return 20 * np.log10(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)


def _cut(x, a, b): return x[int(round(a * R)):int(round(b * R))]


# ------------------------------------------------------------------ 1. breaths
def _breathed(say=("one", "two", "three", "four")):
    at = (0.1, 1.1, 2.1, 3.1); words = [(w, a, a + .5) for w, a in zip(say, at)]
    x = _lay([(a, _voiced(.5)) for a in at] + [(.7, _noise(.3, 400, 2800, .03)), (1.7, _noise(.3, 5500, 11000, .03)), (2.7, _noise(.3, 400, 2800, .03, 2))], 3.8)
    return x, words


def test_a_breath_between_two_words_is_down_9_to_12_db_and_speech_is_untouched_to_the_sample():
    x, words = _breathed(); spans = BR.breaths_in(x, R, words); y = BR.lower(x, R, spans)
    assert len(spans) == 2      # the hissed letter at 1.7 s is none
    for a in (.7, 2.7): assert 9 <= _db(_cut(x, a + .08, a + .22)) - _db(_cut(y, a + .08, a + .22)) <= 12
    for _w, s, e in words: assert np.array_equal(_cut(x, s, e), _cut(y, s, e))
    assert np.array_equal(_cut(x, 1.6, 2.1), _cut(y, 1.6, 2.1))
    gain = y / np.where(np.abs(x) > 1e-9, x, 1e-9); at = np.abs(x) > 1e-3
    assert np.abs(np.diff(gain))[at[:-1] & at[1:]].max() < .002      # no click: the edges are soft
    assert _db(_cut(y, .78, .92)) > -50      # never cut out


def test_a_breath_the_words_tell_of_stays():
    x, words = _breathed(("one", "gasps", "three", "four")); spans = BR.breaths_in(x, R, words)
    assert not any(a < 1.0 for a, _b in spans) and not any(1.6 < a < 2.1 for a, _b in spans)


# ------------------------------------------------------------------ 2. one loudness, one nearness
def _takes(levels=(.2, .2, .2), tilts=(1.0, 1.0, 1.0), ends=None, tone=""):
    units, parts, lines, t = [], [], [], .2
    for k, (a, tilt) in enumerate(zip(levels, tilts)):
        amps = a if isinstance(a, tuple) else (a,)
        for j, amp in enumerate(amps):
            end = (ends or {}).get((k, j), "."); words = [{"w": "w", "s": t, "e": t + .5}, {"w": "w" + end, "s": t + .6, "e": t + 1.1}]
            parts += [(w["s"], _voiced(.5, amp, 120, tilt)) for w in words]; units.append({"line": len(lines), "who": "", "start": t, "end": t + 1.1, "words": words, "take": f"0.{k}"}); lines.append({"say": "w w", "tone": tone if (k, j) in (ends or {}) else ""}); t += 1.4
        t += .5
    units.append({"line": len(lines), "who": "Ann", "start": t, "end": t + .5, "words": [{"w": "x.", "s": t, "e": t + .5}], "take": "1.0"}); lines.append({"say": "x", "who": "Ann"}); parts.append((t, _voiced(.5, .05, 220)))
    return _lay(parts, t + 1.0), units, lines


def _spoken(x, units): return np.concatenate([_cut(x, w["s"] + .02, w["e"] - .02) for u in units for w in u["words"]])


def test_every_take_of_the_narrator_is_one_loudness_and_one_tone_and_others_stay():
    x, units, lines = _takes(levels=((.3,) * 3, (.1,) * 3, (.18,) * 3), tilts=(1.0, 1.0, 2.0)); y = BR.one_voice(x, units, lines, R)
    got = [[u for u in units if u["take"] == f"0.{k}"] for k in range(3)]; loud = [_db(_spoken(y, g)) for g in got]
    assert max(loud) - min(loud) <= 1.0
    tones = np.array([BR.tone_of(_spoken(y, g), R) for g in got]); avg = 10 * np.log10((10 ** (tones / 10)).mean(0)); assert np.abs(tones - avg)[:, :2].max() <= 2.0
    w = units[-1]["words"][0]; assert np.allclose(_cut(x, w["s"], w["e"]), _cut(y, w["s"], w["e"]), atol=1e-7)


def test_a_take_too_short_to_be_measured_keeps_its_own_tone():
    x, units, lines = _takes(levels=((.2,) * 3, .2, (.2,) * 3), tilts=(1.0, 3.0, 1.0)); y = BR.one_voice(x, units, lines, R); short = [u for u in units if u["take"] == "0.1"]
    assert np.abs(BR.tone_of(_spoken(y, short), R) - BR.tone_of(_spoken(x, short), R)).max() < .2      # "he says.": the two s are no brightness that needs bending


def test_a_jump_over_3_db_is_evened_and_a_marked_shout_keeps_half_of_it():
    jump = lambda y, u: _db(_spoken(y, [u[1]])) - _db(_spoken(y, [u[0]]))
    x, units, lines = _takes(levels=((.1, .25, .1),), tilts=(1.0,)); y = BR.one_voice(x, units, lines, R)
    assert jump(x, units) > 7.5 and jump(y, units) <= 3.0
    x, units, lines = _takes(levels=((.1, .25, .1),), tilts=(1.0,), ends={(0, 1): "!"}); y = BR.one_voice(x, units, lines, R)
    assert 3.8 <= jump(y, units) <= 5.0


# ------------------------------------------------------------------ 3. fewer new beginnings
def _line(tone, **k): return {"who": "NARRATOR", "say": "He walks along the wall of the garden and counts every single stone in it.", "tone": tone, **k}


def test_a_passage_turns_twice_at_most_never_on_neighbouring_sentences_and_only_where_the_story_turns():
    got = BR.turns([_line("awed"), _line("with dread"), _line("triumphant"), _line("afraid"), _line("delighted"), _line("stunned"), _line("amused")])
    at = [i for i, m in enumerate(got) if m]
    assert len(at) == 2 and at[1] - at[0] >= 2 and got[0] == ""
    assert BR.turns([_line("awed"), _line("wondering"), _line("amused"), _line("delighted")]) == ["", "", "", ""]      # one feeling that grows
    got = BR.turns([_line(""), _line("urgent"), _line(""), _line("with dread"), _line(""), _line("afraid", climax=True), _line(""), _line("triumphant")])
    assert got[7] and sum(map(bool, got)) == 2


# ------------------------------------------------------------------ 4. the blow alone
def _told(takes=("0.0", "0.1", "0.2", "0.3"), gaps=(.24, .24, .7)):
    units, t = [], .2
    for k, take in enumerate(takes):
        units.append({"line": k, "who": "", "start": t, "end": t + 1.0, "words": [{"w": "w.", "s": t, "e": t + 1.0}], "take": take}); t += 1.0 + (gaps[k] if k < len(gaps) else 0)
    return _lay([(u["start"], _voiced(1.0)) for u in units], t + .3), units


def test_after_a_great_deed_the_next_take_waits_and_the_next_pause_gives_it_back():
    x, units = _told(); lines = [{}, {"climax": True}, {}, {}]; y, moved, alone = BR.room_for_the_blow(x, units, lines, R)
    end, nxt = moved[1]["words"][-1]["e"], moved[2]["words"][0]["s"]
    assert 0.5 <= nxt - end <= 1.0 and alone == [[1, round(end, 3), round(nxt, 3)]]
    assert abs(len(y) - len(x)) <= .2 * R and moved[3]["words"][0]["s"] == pytest.approx(units[3]["words"][0]["s"], abs=.2)
    for u, m in zip(units, moved): assert np.allclose(_cut(x, u["start"] + .02, u["end"] - .02)[:int(.9 * R)], _cut(y, m["start"] + .02, m["end"] - .02)[:int(.9 * R)], atol=1e-3)


def test_silence_is_laid_inside_a_take_only_after_a_strike_or_the_climax():
    """1 Jan 2027 (order 3 for the long films): a told film is spoken in long takes, and nearly every deed lay inside one; until then no take was ever opened."""
    x, units = _told(takes=("0.0", "0.1", "0.1", "0.2")); y, moved, alone = BR.room_for_the_blow(x, units, [{}, {"big": True}, {}, {}], R)
    assert alone == [] and np.array_equal(x, y) and moved == units
    y, moved, alone = BR.room_for_the_blow(x, units, [{}, {"climax": True}, {}, {}], R); assert len(alone) == 1 and alone[0][2] - alone[0][1] == pytest.approx(BR.ALONE_S, abs=.02)


def test_the_blow_waits_for_the_word_and_has_the_music_to_itself():
    blows = [{"t": 2.0, "name": "gasp", "deep": False, "build": False, "under": 8.0}, {"t": 2.05, "name": "thud", "deep": False, "build": False, "under": 8.0, "quiet": (0, 3)}]
    got = SO.alone({"alone": [[0, 2.3, 3.1]]}, blows)
    assert got == [(2.3, 3.1)] and blows[1]["t"] == 2.32 and blows[1]["great"] and blows[1]["under"] == 0 and "quiet" not in blows[1] and "alone" not in blows[0]
    g = SO.gone(got, 5 * 1000, 1000); assert g[2300:3050].max() == 0 and g[2000] == 1 and g[3450] == 1
    assert SO.alone({"alone": [[1, 7.0, 7.8]]}, blows) == [] and SO.LAST["alone"] == []      # a silence with no sound ordered stays as it was


def test_nothing_holds_it_down_where_nobody_speaks():
    voice = _lay([(.2, _voiced(1.0)), (2.0, _voiced(1.0))], 3.4); other = _lay([(.4, _noise(1.35, 200, 2000, .2))], 3.4)
    spans = [{"a": .2, "b": 1.2, "text": "", "line": 0}, {"a": 2.0, "b": 3.0, "text": "", "line": 1}]
    g, _ = VH.gain_for(voice, other, R, spans, alone=[(1.2, 2.0)])
    assert np.allclose(g[int(1.2 * R):int(1.9 * R)], 1.0) and g[int(.7 * R)] < .5


@pytest.mark.parametrize("name, long", [("thud", False), ("cloth_rip", True)])
def test_the_blow_stands_at_the_narrators_level_with_a_body_a_phone_gives(tmp_path, name, long):
    voice = _lay([(.2, _voiced(1.5, .12)), (3.6, _voiced(1.0, .12))], 5.0); path = str(tmp_path / "mix.wav")
    sf.write(path, np.stack([voice, voice], 1).astype(np.float32), R); sf.write(AB.stem_paths(path)["voice"], voice.astype(np.float32), R, subtype="FLOAT")
    blows = [{"t": 1.72, "name": name, "deep": False, "pitch": 0, "under": 8.0, "gain": 1.0, "x": None, "build": False}]; SO.alone({"alone": [[0, 1.7, 3.6]]}, blows)
    SO.LAST.update(blows=blows, hush=None); SO.lift(path); y = sf.read(path, dtype="float64")[0].mean(1); added = y - voice
    band = lambda x, lo, hi: _db(np.fft.irfft(np.fft.rfft(x) * ((np.fft.rfftfreq(len(x), 1 / R) >= lo) & (np.fft.rfftfreq(len(x), 1 / R) < hi)), len(x)))
    head, said = _cut(added, blows[0]["t"], blows[0]["t"] + .35), _cut(voice, .3, 1.6)
    assert band(head, 150, 4000) >= band(said, 150, 4000) - .2 and band(head, 150, 1000) >= band(said, 150, 4000) - 6 and np.abs(y).max() <= 0.9
    if long: assert _db(_cut(added, 2.55, 2.85)) > _db(said) - 24      # a long tear
