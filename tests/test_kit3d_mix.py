"""What the first viewer said no to, as sound: a shot is heard, the place always sounds, a radio voice is one."""
import importlib.util, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    spec = importlib.util.spec_from_file_location("kit3d_sounds_mix", os.path.join(ROOT, "whatifs", "stage3d", "sounds.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _voice(m, seconds=12.0, words=((0.5, 5.0), (8.0, 11.5)), hz=(220,)):
    t = np.arange(int(seconds * m.SR)) / m.SR; on = np.zeros(len(t))
    for a, b in words: on[int(a * m.SR):int(b * m.SR)] = 1
    return (sum(.2 / len(hz) * np.sin(2 * np.pi * f * t) for f in hz) * on).astype(np.float32)


def _db(a, b):
    return 20 * np.log10(np.sqrt(np.mean(a ** 2)) / np.sqrt(np.mean(b ** 2)) + 1e-12)


def _cut(m, x, a, b):
    return x[int(a * m.SR):int(b * m.SR)]


def test_a_body_hit_by_a_shot_has_its_crack_and_the_voice_gives_way_to_it():
    m = _m(); cue = [{"t": 2.0, "deed": "fall_shot", "len": 2.0, "place": "street"}]
    _air, deeds, log, _dumb = m.film(cue, [{"a": 0, "b": 12, "place": "street"}], 12.0)
    assert any(n.startswith("crack") and abs(t - 2.0) < .05 for t, n, _g in log), log
    v = _voice(m); mix, _rep = m.lay(v, np.zeros_like(deeds), deeds, log=log); mono = mix.mean(1)
    tone = lambda x: 2 * abs(np.mean(x * np.exp(-2j * np.pi * 220 * np.arange(len(x)) / m.SR)))
    assert tone(_cut(m, mono, 2.05, 2.2)) < .55 * tone(_cut(m, mono, 3.6, 3.75)), "the voice does not give way"
    shot, word = _cut(m, mono, 2.0, 2.35), _cut(m, v, 3.6, 3.95)
    assert np.abs(shot).max() > 1.8 * np.abs(word).max() and _db(shot, word) > 0, "the crack is not over the voice"


def test_a_shot_another_person_fires_is_not_heard_twice():
    m = _m(); cue = [{"t": 2.0, "deed": "fire", "len": .5, "place": "window"}, {"t": 2.0, "deed": "fall_shot", "len": 2.0, "place": "street"}]
    log = m.film(cue, [{"a": 0, "b": 12, "place": "street"}], 12.0)[2]
    assert sum(n.startswith("crack") for _t, n, _g in log) == 1, log


def test_the_place_sounds_about_twenty_under_the_voice_between_the_words_too():
    m = _m()
    for place in ("street", "window", "scope"):
        air, deeds, log, _d = m.film([], [{"a": 0, "b": 12, "place": place}], 12.0); v = _voice(m)
        mix, _rep = m.lay(v, air, deeds, log=log); bed = (mix - v[:, None]).mean(1); ear = m.heard(bed); loud = m.heard(_cut(m, v, 1, 4.5))
        gap = _db(_cut(m, ear, 5.8, 7.6), loud); under = _db(_cut(m, ear, 1.5, 4.5), loud)
        assert -25 < gap < -17, (place, gap)
        assert under < -16, (place, under)


def test_who_is_heard_by_radio_or_phone_sounds_like_it():
    m = _m()
    for via in ("radio", "phone"):
        _air, deeds, log, _d = m.film([], [{"a": 0, "b": 6, "place": "window", "via": via}, {"a": 6, "b": 12, "place": "window"}], 12.0)
        v = _voice(m, hz=(110, 1000, 7000)); mix, _rep = m.lay(v, np.zeros_like(deeds), deeds, log=log); mono = mix.mean(1)
        tone = lambda x, f: 2 * abs(np.mean(x * np.exp(-2j * np.pi * f * np.arange(len(x)) / m.SR)))
        inside, outside = _cut(m, mono, 2.0, 3.0), _cut(m, mono, 9.0, 10.0)
        assert tone(inside, 110) < .2 * tone(outside, 110) and tone(inside, 7000) < .2 * tone(outside, 7000), via
        assert tone(inside, 1000) > .6 * tone(outside, 1000), via



def test_a_muzzle_flash_is_one_short_flash_without_balls_of_smoke():
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
    with open(os.path.join(here, "player.js"), encoding="utf-8") as f: src = f.read()
    body = src[src.index("\n  flash(p, r, fw)"):].split("\n  // ", 1)[0]
    assert "puff" not in body and "r < 0.10" in body, body
