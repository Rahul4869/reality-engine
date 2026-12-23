"""FELTK 5 (23 Dec 2026): his body in the sound of ONE ORDEAL - his heart by code under the whole film (part M's bodytrack), his breath from ONE take of the voice seller a film (cell FELT_BREATH_ON), rising to the
worst shot, silent in the held second, never while his face is under water, never made of noise. A refused or failed take costs the film nothing but its breath. No key, no network, no money."""
import os
import numpy as np, pytest, soundfile as sf
from whatifs import bodytrack as BT, core, costguard as CG, eleven as EL, felt as FELT, ordeal as ORD
from tests import paid_calls as PC
from tests.test_feltk_plan import _plan, _the_form, _tl      # noqa: F401 (the form's cells)

SR = 48000
def _rms(y, a, b): return float(np.sqrt(np.mean(y[int(a * SR):int(b * SR)] ** 2)) + 1e-12)
def _hi(y): f = np.fft.rfftfreq(len(y), 1 / SR); return np.fft.irfft(np.fft.rfft(y) * (f > 2500), len(y))
def _bed(tmp_path, pl): n = int(pl["seconds"] * SR); b, v = str(tmp_path / "bed.wav"), str(tmp_path / "v.wav"); sf.write(b, np.zeros((n, 2)), SR); sf.write(v, np.zeros(n // 2), SR // 2); return b, v
def _air(a, b, sr=24000):
    x = np.zeros(8 * sr); r = np.random.default_rng(1)
    for i in range(5): n = int(.5 * sr); y = r.standard_normal(n); f = np.fft.rfftfreq(n, 1 / sr); x[int((.3 + 1.5 * i) * sr):][:n] = .15 * (i + 1) * np.fft.irfft(np.fft.rfft(y) * (f > 3000), n) * np.hanning(n)
    return x.astype(np.float32)
@pytest.fixture
def seller(monkeypatch):
    asked = []; monkeypatch.setattr(EL, "speak", lambda text, voice, mid, seed, **k: (asked.append((text, voice, mid, k.get("episode"), EL._forced())), (_air(0, 0), [], False))[1]); return asked


def test_without_a_bought_breath_his_heart_alone_rises_to_the_worst_and_no_breath_is_made_of_noise(tmp_path, seller):
    sc, pl = _plan(); b, v = _bed(tmp_path, pl); y = sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]; w = pl["shots"][sc["worst"] - 1]; h = FELT.hole(pl)
    assert seller == [] and len(y) == int(pl["seconds"] * SR) and _rms(y, w["start"] + .3, w["end"] - .5) > 1.5 * _rms(y, 0, 1.2) > 1e-4, "his heart"
    z = _hi(y); assert max(_rms(z, t, t + .5) for t in np.arange(3, pl["seconds"] - 1, .5)) < .1 * _rms(y, w["start"], w["end"]), "gasps made of noise"      # FELT_MACHINE 0.3; the ice film: no breath is made from noise
    out = sf.read(FELT.score(b, v, pl, str(tmp_path), _tl(sc), "SHK")[0])[0][:, 0]; assert _rms(out, h[0] + .1, h[1] - .05) < 1e-4 < _rms(out, 4, 8)      # the held second stays silent: felt.breathe's silence before the hit


def test_the_breath_is_bought_once_a_film_with_the_shorts_own_voice_and_rises_with_the_marks(tmp_path, seller, setting):
    setting("FELT_BREATH_ON", "TRUE"); sc, pl = _plan(1); b, v = _bed(tmp_path, pl); tl = _tl(sc); y = _hi(sf.read(ORD.body(b, pl, tl, str(tmp_path), "SHK"))[0][:, 0]); ORD.body(b, pl, tl, str(tmp_path), "SHK")
    assert len(seller) == 1 and seller[0][1] == "Darian" and seller[0][3] == "SHK" and seller[0][4][:2] == ("eleven", "v4") and set(__import__("re").findall(r"\[[^\]]*\]", seller[0][0])) <= set(EL.TAGS_USED), seller
    w = pl["shots"][sc["worst"] - 1]; assert ORD.wet(pl) == [] and _rms(y, w["start"], w["end"]) > 1.8 * _rms(y, pl["shots"][2]["start"], pl["shots"][3]["end"]) > 1e-4


def test_where_his_face_is_under_water_his_breath_is_held(tmp_path, seller, setting):
    setting("FELT_BREATH_ON", "TRUE"); sc, pl = _plan(); b, _v = _bed(tmp_path, pl); y = sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]; w = pl["shots"][-2]; assert ORD.wet(pl) == [(0.0, pl["shots"][0]["end"]), (w["start"], w["end"])]
    assert _rms(_hi(y), w["start"] + .3, w["end"] - .2) < .05 * _rms(_hi(y), 5, w["start"] - 1.5) and _rms(y, w["start"] + .3, w["end"] - .5) > 1e-3      # the lake: at the end the water stands over his mouth - his heart alone
    shot = lambda seen, a, b: {"start": a, "end": b, "picture": seen, "moves": []}
    assert ORD.wet({"shots": [shot("The man under the ice, his palms against it", 0, 2), shot("The man at the hole, his face above the water", 2, 5), shot("the camera is under water, his face below the surface", 5, 7), shot("frost on his face", 7, 9)]}) == [(0.0, 2.0), (5.0, 7.0)]


@pytest.mark.parametrize("fault", ["no money", "seller", "silence", "google"])
def test_a_take_that_does_not_come_leaves_his_heart_and_says_so(tmp_path, monkeypatch, setting, fault):
    setting("FELT_BREATH_ON", "TRUE"); said = []; monkeypatch.setattr(ORD, "log", lambda m, *a: said.append(m)); asked = []
    def speak(*a, **k):
        asked.append(1)
        if fault == "no money": raise EL.ElevenRefused("the month's voice money is spent")
        if fault == "seller": raise EL.ElevenFailed("fal failed")
        return np.zeros(24000, np.float32), [], False
    monkeypatch.setattr(EL, "speak", speak)
    if fault == "google": setting("SHORT_VOICE_D", "voice_google|Charon")
    sc, pl = _plan(); b, v = _bed(tmp_path, pl); y = sf.read(ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"))[0][:, 0]
    assert len(asked) == (0 if fault == "google" else 1) and _rms(y, 4, 8) > 1e-4 and said and "his heart alone" in said[-1], said


def test_the_breath_has_its_line_in_the_cost_model_and_only_with_its_cell(setting, monkeypatch, tmp_path):
    setting("GEMINI_FUNDED_USD", "1000"); keys = lambda f="D": {l["key"]: l for l in CG.lines("short", fmt=f)}
    assert core.DEFAULTS["FELT_BREATH_ON"][0] == "FALSE" and "felt_breath" not in keys(); setting("FELT_BREATH_ON", "TRUE"); l = keys()["felt_breath"]; assert l["n"] == 1 and 0 < l["inr"] < 3 and l["item"] == "eleven_tts" and "felt_breath" not in keys("A")
    c = PC.watch(monkeypatch); sc, pl = _plan(); b, v = _bed(tmp_path, pl); ORD.body(b, pl, _tl(sc), str(tmp_path), "SHK"); assert c == l["calls"], (dict(c), l["calls"])      # the offline seller answers
    rows = [r for r in core.store().rows("Cost_Log") if r["item"] == "eleven_tts" and r["episode_id"] == "SHK"] if not core.flush_costs() else []; assert len(rows) == 1 and float(rows[0]["units"]) == len(ORD.BREATH)
    setting("FELT_FORM_ON", "FALSE"); assert "felt_breath" not in keys()


def test_the_older_felt_film_sounds_as_before(tmp_path, seller, monkeypatch, setting):
    monkeypatch.setattr(ORD, "body", lambda *a, **k: pytest.fail("another form got the body")); sc, pl = _plan(); pl["felt"].pop("ordeal"); b, v = _bed(tmp_path, pl); FELT.score(b, v, pl, str(tmp_path), _tl(sc), "SHK")
