"""v9.1 stage C: character grammar, courtroom composition. (v12 B10: the hero-still reel itself is deleted - issue 136.)"""
import numpy as np
from whatifs import herostill as HS, showfx as SFX

def test_grammar_is_per_character_and_deterministic():
    im = np.zeros((90, 80, 3), np.uint8); im[20:70, 20:60] = 150
    g = HS.apply_grammar(im, "SKEPTIC", 1.0); assert np.array_equal(g, HS.apply_grammar(im, "SKEPTIC", 1.0)) and not np.array_equal(g, im)
    j = HS.apply_grammar(im, "JUDGE", 1.0); assert j[45, 40, 2] > j[45, 40, 0]                # warm amber (more red than blue)
    v = HS.apply_grammar(im, "DIRECTOR", 1.0); assert v[45, 40, 0] > v[45, 40, 2]             # teal-steel (more blue than red)

def test_courtroom_cut_puts_the_speaker_large():
    set_ = np.full((180, 320, 3), 40, np.uint8); por = {k: np.full((60, 45, 3), c, np.uint8) for k, c in (("JUDGE", 200), ("SKEPTIC", 120), ("DIRECTOR", 80))}
    a = HS.courtroom(set_, por, "SKEPTIC", 0.5); b = HS.courtroom(set_, por, "DIRECTOR", 0.5)
    assert (a != set_).any() and not np.array_equal(a, b)

def test_overlay_portrait_uses_grammar_only_when_on(setting):
    us = [{"start": 0.0, "end": 26.0, "speaker": "DIRECTOR", "show": []}, {"start": 30.0, "end": 40.0, "speaker": "SKEPTIC", "show": []}]   # after the cold open
    por = {"SKEPTIC": np.full((80, 60, 3), 160, np.uint8)}
    fr = np.full((360, 640, 3), 60, np.uint8)
    setting("CHAR_GRAMMAR_ON", "FALSE"); a = SFX.ShowOverlay(us, {}, 640, 360, 30, portraits=dict(por)).apply(fr.copy(), 35 * 30)
    setting("CHAR_GRAMMAR_ON", "TRUE"); b = SFX.ShowOverlay(us, {}, 640, 360, 30, portraits=dict(por)).apply(fr.copy(), 35 * 30)
    assert not np.array_equal(a, b)
