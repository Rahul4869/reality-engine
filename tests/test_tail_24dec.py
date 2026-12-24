"""24 Dec 2026: a sound whose picture is gone does not lie over the next spoken line. Measured in the shoe film: the boots dragged in one shot (2.1 s of recording) went on for 0.7 s into "Then you look at Maya's." and lay 2 dB OVER the narrator."""
import json, os
import numpy as np, soundfile as sf
from whatifs import storyshort as ST, storysound as SS, storyvoice as SV

SHOES = os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "shoes.json")

def _film(tmp_path, sr=24000):
    st = ST.read(json.load(open(SHOES, encoding="utf-8"))); rows = [(k, l["who"], 0.32 * len(l["say"].split()) + 0.25, l.get("shot", 1)) for k, b in enumerate(st["beats"], 1) for l in b["lines"]]
    starts, clock, total = SV.lay(st, rows); v = np.zeros(int(total * sr) + sr); rng = np.random.default_rng(3)
    for k, r in enumerate(rows): i, j = int(starts[k] * sr), int((starts[k] + r[2]) * sr); v[i:j] = rng.standard_normal(j - i) * 0.12
    sf.write(str(tmp_path / "v.wav"), v.astype(np.float32), sr); return st, starts, clock, total

def _bed(tmp_path, st, clock, total, name, voice): SS.track(st, clock, total, "SHOES", str(tmp_path / name), voice=voice); b, r = sf.read(str(tmp_path / name)); return b.mean(1), r

def test_a_sound_of_the_last_picture_steps_back_when_somebody_speaks(tmp_path):
    st, starts, clock, total = _film(tmp_path); b, r = _bed(tmp_path, st, clock, total, "b.wav", str(tmp_path / "v.wav"))
    a = float(starts[next(k for k, l in enumerate(ST.spoken(st)) if l["say"].startswith("Then you look"))])
    over = 20 * np.log10(0.12 / np.sqrt(np.mean(b[int(a * r):int((a + 0.6) * r)] ** 2))); assert over > 8.0, over      # 12 with the rule, 4 without it

def test_where_nobody_speaks_the_sound_rings_out_as_it_is(tmp_path, monkeypatch):
    st, _starts, clock, total = _film(tmp_path); one, _r = _bed(tmp_path, st, clock, total, "1.wav", None); monkeypatch.setattr(SS, "TAIL_LEFT", 1.0, raising=False); two, _r = _bed(tmp_path, st, clock, total, "2.wav", None)
    assert np.allclose(one, two, atol=1e-6)
