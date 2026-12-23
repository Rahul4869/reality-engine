"""FELTK 5 (23 Dec 2026): his body in the sound of ONE ORDEAL - his heart by code under the whole film, and with the cell FELT_BREATH_ON a real man's breath (part M's bodytrack: two recordings in the public
domain, Rs 0), rising to the worst shot, silent in the held second, never while his face is under water, never made of noise, never bought. No key, no network, no money."""
import os
import numpy as np, pytest, soundfile as sf
from whatifs import core, costguard as CG, eleven as EL, felt as FELT, ordeal as ORD
from tests.test_feltk_plan import _plan, _the_form, _tl      # noqa: F401 (the form's cells)

SR = 48000
def _rms(y, a, b): return float(np.sqrt(np.mean(y[int(a * SR):int(b * SR)] ** 2)) + 1e-12)
def _hi(y): f = np.fft.rfftfreq(len(y), 1 / SR); return np.fft.irfft(np.fft.rfft(y) * (f > 2500), len(y))
def _bed(tmp_path, pl): n = int(pl["seconds"] * SR); b, v = str(tmp_path / "bed.wav"), str(tmp_path / "v.wav"); sf.write(b, np.zeros((n, 2)), SR); sf.write(v, np.zeros(n // 2), SR // 2); return b, v
@pytest.fixture(autouse=True)
def seller(monkeypatch): monkeypatch.setattr(EL, "speak", lambda *a, **k: pytest.fail("a breath was bought"))


def test_with_the_cell_off_his_heart_alone_rises_to_the_worst_and_no_breath_is_made_of_noise(tmp_path):
    sc, pl = _plan(); b, v = _bed(tmp_path, pl); y = sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]; w = pl["shots"][sc["worst"] - 1]; h = FELT.hole(pl)
    assert len(y) == int(pl["seconds"] * SR) and _rms(y, w["start"] + .3, w["end"] - .5) > 1.5 * _rms(y, 0, 1.2) > 1e-4, "his heart"
    z = _hi(y); assert max(_rms(z, t, t + .5) for t in np.arange(3, pl["seconds"] - 1, .5)) < .1 * _rms(y, w["start"], w["end"]), "gasps made of noise"      # FELT_MACHINE 0.3; the ice film: no breath is made from noise
    out = sf.read(FELT.score(b, v, pl, str(tmp_path), _tl(sc), "SHK")[0])[0][:, 0]; assert _rms(out, h[0] + .1, h[1] - .05) < 1e-4 < _rms(out, 4, 8)      # the held second stays silent: felt.breathe's silence before the hit


def test_the_breath_is_a_real_mans_costs_nothing_and_rises_with_the_marks(tmp_path, setting):
    setting("GEMINI_FUNDED_USD", "1000"); lines = CG.lines("short", fmt="D"); assert core.DEFAULTS["FELT_BREATH_ON"][0] == "FALSE"; setting("FELT_BREATH_ON", "TRUE"); assert CG.lines("short", fmt="D") == lines      # no line: nothing is paid
    sc, pl = _plan(1); b, v = _bed(tmp_path, pl); y = _hi(sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]); w = pl["shots"][sc["worst"] - 1]
    assert ORD.wet(pl) == [] and _rms(y, w["start"], w["end"]) > 1.5 * _rms(y, pl["shots"][2]["start"], pl["shots"][3]["end"]) > 1e-4


def test_where_his_face_is_under_water_his_breath_is_held(tmp_path, setting):
    setting("FELT_BREATH_ON", "TRUE"); sc, pl = _plan(); b, _v = _bed(tmp_path, pl); y = sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]; w = pl["shots"][-2]; assert ORD.wet(pl) == [(0.0, pl["shots"][0]["end"]), (w["start"], w["end"])]
    assert _rms(_hi(y), w["start"] + .3, w["end"] - .2) < .05 * _rms(_hi(y), 5, w["start"] - 1.5) and _rms(y, w["start"] + .3, w["end"] - .5) > 1e-3      # the lake: at the end the water stands over his mouth - his heart alone
    shot = lambda seen, a, b: {"start": a, "end": b, "picture": seen, "moves": []}
    assert ORD.wet({"shots": [shot("The man under the ice, his palms against it", 0, 2), shot("The man at the hole, his face above the water", 2, 5), shot("the camera is under water, his face below the surface", 5, 7), shot("frost on his face", 7, 9)]}) == [(0.0, 2.0), (5.0, 7.0)]


def test_the_older_felt_film_sounds_as_before(tmp_path, monkeypatch, setting):
    monkeypatch.setattr(ORD, "body", lambda *a, **k: pytest.fail("another form got the body")); sc, pl = _plan(); pl["felt"].pop("ordeal"); b, v = _bed(tmp_path, pl); FELT.score(b, v, pl, str(tmp_path), _tl(sc), "SHK")
