"""RULES 73: where the picture itself strikes, the sound is as large as what is hit: a ship that stopped in mid-air sounded like a dropped pan."""
import os; os.environ.setdefault("WI_FAKE", "1")
import numpy as np
from whatifs import paintfilm as PF, stagesound as SO, storysound as SS


def _entry(t, name="metal_clang", **kw): return dict({"t": t, "name": name, "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": None, "build": False}, **kw)


def test_the_strikes_of_the_picture_are_read_from_the_shots_views():
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 3.0, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": 1.0}]},
                               {"t0": 3.0, "secs": 4.0, "layers": [{"place": "a"}], "cuts": [{"secs": 1.5, "layers": [{"place": "a"}]}, {"secs": 2.5, "layers": [{"place": "b"}, {"piece": "hit", "at": [.5, .5], "t0": .5}, {"piece": "bolts", "t0": .1}]}]}],
                     "plans": [{"secs": 3.0, "layers": []}, {"secs": 4.0, "layers": []}]}, "lines": []}
    assert PF.strikes(s, {"seconds": 7.0}) == [1.0, 5.0] and PF.strikes({}) == []


def test_the_nearest_sound_takes_the_strike_and_great_blows_stay_rare():
    blows = [_entry(1.1), _entry(2.0, "drip"), _entry(3.0, "thud"), _entry(12.3, "table_bang"), _entry(12.0, "panting_man"), _entry(20.0, deep=True, under=0.0)]
    assert SO.great_blows([1.0, 3.0, 12.0, 20.1, 30.0], blows) == [1.1, 12.3, 20.0, 30.0]      # the one two seconds after another is not great
    assert blows[0]["great"] and blows[0]["under"] == SO.GREAT_UNDER_DB and "great" not in blows[2] and blows[5]["under"] == 0.0      # the greatest blow of a long film stays the greatest
    assert blows[5]["great"] is True      # 1 Jan 2027: the deepest blow has the same body, which a phone can sound; its place under the voice stays its own
    assert "great" not in blows[4] and blows[-1]["name"] == "thud" and blows[-1]["great"] and blows[-1]["t"] == 30.0      # a strike nobody gave a sound


def test_a_strike_in_a_silence_goes_before_its_neighbours_and_a_struck_camera_strikes():
    blows = [_entry(10.0), _entry(12.0)]; assert SO.great_blows([10.0, 12.0], blows, [(11.9, 13.0)]) == [12.0] and "great" not in blows[0]
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 3.0, "camera": "punch", "layers": [{"place": "a"}], "hits": [{"t": 1.2, "what": "thud"}, {"t": 2.0, "what": "drip"}]}], "plans": [{"secs": 3.0, "layers": []}]}, "lines": []}
    assert PF.strikes(s, {"seconds": 3.0}) == [1.2]


def test_a_great_blow_is_lower_and_longer_and_the_music_steps_back_before_it():
    r = SS._SR; a, b = np.zeros(4 * r), np.zeros(4 * r); SO.blow(a, 0.0, {"hit_sound": "metal_clang"}); SO.blow(b, 0.0, {"hit_sound": "metal_clang"}, great=True)
    def low(x): f = np.abs(np.fft.rfft(x)) ** 2; k = np.fft.rfftfreq(len(x), 1 / r); return f[(k > 25) & (k < 140)].sum()
    assert a.any() and low(b) > 8 * low(a) and np.abs(b[int(1.2 * r):]).sum() > 1.5 * np.abs(a[int(1.2 * r):]).sum()
    g = SO.before([2.0], 4 * r, r); assert g[r] == 1.0 and g[int(1.9 * r)] < .25 and g[int(2.3 * r)] < .25 and g[int(3.1 * r)] == 1.0


def test_the_blow_lands_in_the_silence_its_line_leaves():
    """RULES 74: the narrator talked over every deed, and under a word no blow is ever large."""
    from whatifs import paintplan as PP
    times = [(0.0, 2.0), (2.7, 4.0), (4.1, 6.0)]
    s = [{"n": 1, "t0": 0.0, "t1": 2.7, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": .8, "t1": 1.2}], "hits": [{"t": .8, "what": "thud"}, {"t": 2.4, "what": "drip"}]},
         {"n": 2, "t0": 2.7, "t1": 6.0, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": .5}], "hits": [{"t": 3.2, "what": "thud"}]}]
    PP.into_silence(s, times)
    assert s[0]["layers"][1]["t0"] == 2.03 and s[0]["layers"][1]["t1"] == 2.43 and s[0]["hits"] == [{"t": 2.03, "what": "thud"}, {"t": 2.4, "what": "drip"}]
    assert s[1]["layers"][1]["t0"] == .5 and s[1]["hits"][0]["t"] == 3.2      # no silence there: it stays
    s = [{"n": 1, "t0": 0.0, "t1": 2.7, "layers": [{"place": "a"}], "cuts": [{"secs": 1.0, "layers": [{"piece": "hit", "t0": .2}]}, {"secs": 1.7, "layers": [{"piece": "hit", "t0": .1}]}], "hits": [{"t": 1.1, "what": "thud"}]}]
    PP.into_silence(s, times); assert s[0]["cuts"][0]["layers"][0]["t0"] == .2 and s[0]["cuts"][1]["layers"][0]["t0"] == 1.03 and s[0]["hits"][0]["t"] == 2.03


def test_a_huge_thing_creaks_deep_and_groans_after_the_blow():
    """A listener's words (30 Dec 2026): what is huge squeaked like a chair, and stopped without a groan."""
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 2.0, "lines": [1], "layers": [{"place": "deck"}]}, {"t0": 2.0, "secs": 2.0, "lines": [2], "layers": [{"alive": "cook_calm"}]}], "plans": [{"secs": 2.0, "layers": []}, {"secs": 2.0, "layers": []}]},
         "lines": [{"say": "It stops.", "seen": "The giant looks down."}, {"say": "He laughs.", "seen": "A cook laughs."}]}
    spans = PF.huge(s, {"seconds": 4.0}); assert len(spans) == 1 and spans[0][0] == 0.0
    blows = [_entry(.5, "chair_creak"), _entry(.9, "gulp"), _entry(2.5, "chair_creak")]; SO.sized(blows, spans)
    assert [b["pitch"] for b in blows] == [SO.SIZED, 0, 0]
    a, b = np.zeros(4 * 48000), np.zeros(4 * 48000); SO.blow(a, 0.0, {"hit_sound": "metal_clang"}, great=True); SO.blow(b, 0.0, {"hit_sound": "thud"}, great=True)
    late = slice(int(2.2 * 48000), int(3.2 * 48000)); assert np.sqrt(np.mean(a[late] ** 2)) > 1.5 * np.sqrt(np.mean(b[late] ** 2))


# 1 Jan 2027: a phone's speaker gives nothing under about 350 Hz: the greatest moments of film one came out of it 5 to 12 dB under the voice
R_ = SS._SR
def _over(x, f0=400):
    x = np.asarray(x, float) / np.abs(x).max(); F = np.fft.rfft(x); F[np.fft.rfftfreq(len(x), 1 / R_) < f0] = 0; y = np.fft.irfft(F, len(x))[:int(.35 * R_)]; return 20 * np.log10(np.sqrt(np.mean(y ** 2)))


def test_a_great_blow_has_its_body_where_a_phone_can_sound():
    z = np.zeros(4 * R_); SO.blow(z, 0.0, {"hit_sound": "door_slam"}, great=True, struck=True); assert -18 <= _over(SO.dense(z, .03, R_, 0.0, 8.0, .3)[0]) <= -13      # as it is laid in a film; it was -21 as noise, and thin noise (-14) came last with two listeners (1 Jan 2027)


def _speech(secs=6.0, a=.12):
    t = np.arange(int(secs * R_)) / R_; y = sum(np.sin(2 * np.pi * 120 * k * t) / k for k in range(1, 40)); y *= a / np.sqrt(np.mean(y ** 2)); y[int(2.0 * R_):int(3.6 * R_)] = 0; return y


def _lifted(tmp_path, voice, **kw):
    import soundfile as sf
    from whatifs import shortab as AB
    path = str(tmp_path / "mix.wav"); sf.write(path, np.stack([voice, voice], 1).astype(np.float32), R_); sf.write(AB.stem_paths(path)["voice"], voice.astype(np.float32), R_, subtype="FLOAT")
    SO.LAST.update(blows=[_entry(2.2, **kw)], hush=None, alone=[]); SO.lift(path); return path, sf.read(path, dtype="float64")[0].mean(1)


def _level(x, a, b): return 20 * np.log10(np.sqrt(np.mean(SO._phone(x[int(a * R_):int(b * R_)], R_) ** 2)) + 1e-9)


def _told(): return _speech() * np.sin(2 * np.pi * 2 * np.arange(6 * R_) / R_) ** 4      # syllables: a voice's peaks stand 13 dB and more over its mean, and a voice has pauses


def test_a_great_or_the_deepest_blow_stands_over_the_narrator_on_a_phone(tmp_path):
    """1 Jan 2027, by the desk's decision: by its dense body; its peak stays as loud as a voice (test_blows_27dec), it was up to 5 dB over it for one night."""
    v = _told(); said = _level(v, .2, 1.8); top = float(np.quantile(np.abs(v[np.abs(v) > .01]), .999))
    for kw in ({"name": "thud", "great": True, "under": SO.GREAT_UNDER_DB}, {"name": "thud", "deep": True, "under": 0.0}):
        _p, y = _lifted(tmp_path, v, **kw); d = y - v; assert _level(d, 2.234, 2.584) >= said + SO.PHONE_OVER_DB - .5, kw
        assert -kw["under"] - 1.5 < 20 * np.log10(np.abs(d[int(2.1 * R_):int(3 * R_)]).max() / top) < .2, kw      # its drum may use the room up to a voice's own peaks, never more (the cell SOUND_NEW_ON, 1 Jan 2027)
    _p, y = _lifted(tmp_path, v, name="thud"); assert _level(y - v, 2.234, 2.584) < said      # an everyday blow stays an everyday blow


def test_the_finished_sound_is_measured_as_a_phone_gives_it(tmp_path):
    import soundfile as sf
    v = _speech(); path = str(tmp_path / "f.wav"); voice = str(tmp_path / "v.wav"); sf.write(voice, v.astype(np.float32), R_); t = np.arange(int(.5 * R_)) / R_
    def lay(x, at=2.234): y = v.copy(); i = int(at * R_); y[i:i + len(x)] += x; sf.write(path, y.astype(np.float32), R_); return SO.phone_check(path, voice, [_entry(at - SO.PICTURE_LAG_S, "thud", great=True)])
    low = .8 * np.sin(2 * np.pi * 60 * t); full = .5 * np.random.default_rng(1).standard_normal(len(t)).clip(-1.5, 1.5)
    got = lay(low); assert len(got) == 1 and got[0]["short"] > 6 and abs(got[0]["t"] - 2.2) < .01      # a thump at 60 Hz: silence on a phone
    assert lay(full)[0]["short"] == 0 and lay(low, 1.0) == []      # under a word the word wins: nothing is asked there
    assert SO.phone_check(path, voice, []) == [] and SO.phone_check(str(tmp_path / "none.wav"), voice, [_entry(1, great=True)]) == []


def test_a_blow_found_too_soft_is_made_denser_as_far_as_it_goes_and_never_louder(tmp_path):
    r = R_; z = np.zeros(4 * r); SO.blow(z, 0.0, {"hit_sound": "thud"}, great=True, struck=True); own = lambda more: SO.dense(z, .03, r, 0.0, more, .3); l = lambda q: _level(q, 0, .35)
    (a, _), (b, _), (c, most) = own(0.0), own(4.0), own(40.0); assert l(a) < l(b) < l(c) and most and all(np.abs(q).max() <= .3001 for q in (a, b, c)), (l(a), l(b), l(c))
    assert np.abs(c[2 * r:]).max() < .5 * np.abs(c[:r]).max()      # pressed as far as it goes it still rings out


def _mixed(tmp_path, monkeypatch, shorts, fails=(False, False)):
    """comicfilm.sound with its parts stubbed: the finished file holds the number of its mix; what the phone check and the listener find is given."""
    import types, soundfile as sf
    from whatifs import comicfilm as CF, eyemend as EYE, filefix as FIX, musicmade as MM, paintfilm as PF2, shortab as AB, voiceheard as VH
    sf.write(str(tmp_path / "voice.wav"), np.zeros(480), 48000); made, asked = [], []; none = lambda *a, **k: None
    for m, n in ((FIX, "finish"), (MM, "ready"), (AB, "mix"), (SS, "loud"), (AB, "master"), (AB, "under_peak"), (AB, "level"), (VH, "duck_file"), (CF, "_duck_bed")): monkeypatch.setattr(m, n, none)
    monkeypatch.setattr(EYE, "ducks", none); monkeypatch.setattr(PF2, "is_painted", lambda s: True); monkeypatch.setattr(CF, "missed", lambda *a: [])
    def bed(*a): SO.LAST["blows"] = [_entry(2.0, "thud", great=True)]; return []
    monkeypatch.setattr(CF, "bed", bed); monkeypatch.setattr(SO, "lift", lambda p: asked.append(SO.LAST["blows"][0].get("more")))
    def run(cmd, **k): made.append(1); open(cmd[-1], "w").write(str(len(made))); return types.SimpleNamespace(returncode=0)
    monkeypatch.setattr(CF.subprocess, "run", run)
    monkeypatch.setattr(SO, "phone_check", lambda *a: [{"t": 2.0, "name": "thud", "over": 0, "short": shorts[len(made) - 1]}])
    monkeypatch.setattr(VH, "check_file", lambda *a, **k: {"fail": fails[len(made) - 1], "bad_lines": [0] if fails[len(made) - 1] else [], "line": f"mix {len(made)}"})
    got = CF.sound({"id": "CFx"}, {"lines": []}, {"clock": {}, "seconds": 3.0, "units": []}, str(tmp_path)); return got, open(got["path"]).read(), asked, sorted(x.name for x in tmp_path.iterdir() if x.suffix in (".mp4", ".wav"))


def test_a_soft_blow_gets_one_new_mix_and_the_better_one_stays(tmp_path, monkeypatch):
    got, kept, asked, left = _mixed(tmp_path, monkeypatch, [4.0, 0]); assert kept == "2" and asked == [None, 4.0] and got["heard"] == "mix 2" and left == ["film.mp4", "voice.wav"]


def test_a_new_mix_that_helps_nothing_or_loses_a_word_is_not_taken_and_no_film_is_held(tmp_path, monkeypatch):
    for i, (shorts, fails) in enumerate((([4.0, 4.0], (False, False)), ([4.0, 0], (False, True)))):
        d = tmp_path / str(i); d.mkdir(); got, kept, asked, left = _mixed(d, monkeypatch, shorts, fails); assert kept == "1" and got["missed"] == [] and got["heard"] == "mix 1" and left == ["film.mp4", "voice.wav"]


def test_a_film_whose_blows_are_right_is_mixed_once(tmp_path, monkeypatch):
    _g, kept, asked, _l = _mixed(tmp_path, monkeypatch, [0]); assert kept == "1" and asked == [None]


def test_a_thud_the_picture_asked_for_is_named_to_the_guard_of_the_words(tmp_path, monkeypatch):
    from whatifs import voiceheard as VH
    got = []; import whatifs.comicfilm as CF
    SO.LAST["blows"] = [_entry(1.0), _entry(9.0, "thud", great=True)]; laid = [[0.0, "music:one"], [1.0, "metal_clang"], [4.0, "wind"]]; assert SO.guarded(laid) == [1.0, 4.0, 9.0]
    voice = _speech(); t = np.arange(len(voice)) / R_; music = .02 * np.sin(2 * np.pi * 500 * t); thud = np.zeros(len(t)); i = int(4.5 * R_); thud[i:i + 4800] = .5 * np.sin(2 * np.pi * 400 * t[:4800]); spans = [{"a": 0.0, "b": 2.0, "text": "", "line": 0}, {"a": 3.6, "b": 6.0, "text": "", "line": 1}]
    kept = {k: VH.gain_for(voice, music + thud, R_, spans, 0.0, hits, local=True)[0][int(5.6 * R_)] for k, hits in (("named", SO.guarded([[4.5, "thud"]])), ("unnamed", [1.0]))}
    assert kept["named"] > kept["unnamed"] + .05, kept      # the line's music stays when the guard knows the thud
    _mixed(tmp_path, monkeypatch, [0, 0]); monkeypatch.setattr(VH, "duck_file", lambda *a, **k: got.append(k["hits"])); monkeypatch.setattr(CF, "_duck_bed", lambda *a: None)
    CF.sound({"id": "CFx"}, {"lines": []}, {"clock": {}, "seconds": 3.0, "units": []}, str(tmp_path)); assert got == [[2.0]]
