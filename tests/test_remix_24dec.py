"""24 Dec 2026: a line that lies under a loud hit no longer costs the film. Its sound is mixed again, with what lies under that one line softer there and nothing else touched. Offline only: voices, clips and sounds by code."""
import copy, os, subprocess
import numpy as np
import pytest
import soundfile as sf
from whatifs import core, sellers as SL, shortab as AB, specials as SP, storyrun as STR, storysound as SS, voice as VO
from tests.test_story_run import spoken
from tests.test_story_pics import first

LINES = [("This is the first line of it.", 0.3, 1.9, 0.2), ("The bag is gone.", 3.0, 4.6, 0.2), ("Not mine.", 5.6, 6.2, 0.2), ("And she took the shoes home.", 8.0, 9.8, 0.2)]

@pytest.fixture(autouse=True)
def loud_as_live(setting, monkeypatch):
    """The loudness and the end of a film as they ship (tests/conftest.py rests them for the older tests); its picture small, for the time."""
    monkeypatch.setattr(SP, "SMALL", True)
    for k in ("SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB"): setting(k, core.DEFAULTS[k][0])

def _film(tmp_path, monkeypatch, hit=None, soft=None, name="f"):
    """(the film of STR.film, its lines): LINES spoken over a soft bed, with a loud hit from hit[0] to hit[1]; soft = {line: how loud}. Only the film's bed is stood in; its mix, its loudness, its file and its gate are the road's own."""
    st = copy.deepcopy(first()); v = spoken(st); wd = tmp_path / name; wd.mkdir(); rng = np.random.default_rng(3); n = int(v["seconds"] * VO.SR); x = np.zeros(n)
    for i, (_t, a, e, g) in enumerate(LINES): k = slice(int(a * VO.SR), int(e * VO.SR)); x[k] = rng.standard_normal(k.stop - k.start) * (soft or {}).get(i, g)
    v["wav"] = str(wd / "voice.wav"); VO._write_wav(v["wav"], np.clip(x, -0.95, 0.95).astype(np.float32), VO.SR)
    units = [{"text": t, "start": a, "end": e, "words": [{"w": w, "s": a + j * 0.1, "e": a + j * 0.1 + 0.1} for j, w in enumerate(t.split())]} for t, a, e, _g in LINES]; v["timeline"]["units"] = units; pl = STR.plan(st, v)
    def track(_st, _clock, total, _seed, path, **_k):
        m = int(total * SS._SR); t = np.arange(m) / SS._SR; b = 0.06 * np.sin(2 * np.pi * 220 * t) * (1 + 0.3 * np.sin(2 * np.pi * 0.7 * t)) * SS.under(v["wav"], m)
        if hit: b += hit[2] * np.sin(2 * np.pi * 90 * t) * ((t >= hit[0]) & (t < hit[1]))
        sf.write(path, np.stack([b, b], 1).astype(np.float32), SS._SR, subtype="FLOAT"); return {"path": path, "kind": "story", "score": {"silences": [], "pulses": []}, "left_out": []}
    monkeypatch.setattr(SS, "track", track); clips = []
    for i in range(len(pl["shots"])): clips.append(str(wd / f"c{i}.mp4")); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size=108x192:rate=30:duration=2.6,hue=h={i * 20}", "-pix_fmt", "yuv420p", clips[-1]], check=True, timeout=120)
    monkeypatch.setattr(SL, "buy", lambda *a, **k: pytest.fail("something was bought"))
    paid = len(core.store().rows("Cost_Log")); made = STR.film(st, v, pl, {"clips": clips, "pictures": clips, "by_code": []}, "SHR1", str(wd)); assert len(core.store().rows("Cost_Log")) == paid; return made, units, str(wd / "mix.wav")

def _pcm(p): return sf.read(p, dtype="int16")[0][:, 0]
def _md5(p, what): return subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", what, "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, timeout=120).stdout
def _as_before(monkeypatch): monkeypatch.setattr(SS, "softer", lambda *a: (None, [], ""), raising=False)      # the mix as it was made until today

def test_a_short_line_under_a_loud_hit_is_mixed_again_and_the_film_goes_out(tmp_path, monkeypatch):
    hit = (5.4, 6.8, 0.8); made, units, snd = _film(tmp_path, monkeypatch, hit); bad, said = STR.heard(made, units)
    assert bad == "" and "mixed again" in said and "'Not mine.'" in said and "The bag" not in said, (bad, said)
    v, b = (sf.read(made["stems"][k])[0] for k in ("voice", "bed")); d = [x for x, _t in SS.over(v, SS._SR, b, SS._SR, units)]; assert 3.0 <= d[2] < 3.3 and min(d) >= 3.0
    m = pytest.MonkeyPatch(); _as_before(m); old, _u, was = _film(tmp_path, m, hit, name="was"); bad, _s = STR.heard(old, units); m.undo()
    assert "1 of its 4 lines are drowned: 'Not mine.'" in bad and "mixed again" not in bad
    x, y = _pcm(was).astype(int), _pcm(snd).astype(int); t = np.arange(len(x)) / SS._SR; out = (t < 5.6 - 0.081) | (t > 6.2 + 0.081); assert len(x) == len(y) and np.array_equal(x[out], y[out]) and not np.array_equal(x, y)
    hits = lambda z, a, e: SS.db(z / 32768, SS._SR, a, e); assert hits(y, 6.3, 6.7) == hits(x, 6.3, 6.7)      # the hit rings on as loud as it was after the line ...
    assert -20.1 < 20 * np.log10(np.abs(b[int(5.7 * SS._SR):int(6.1 * SS._SR)]).max() / np.abs(b[int(6.4 * SS._SR):int(6.7 * SS._SR)]).max()) < 0      # ... and is softer in it, not gone
    assert _md5(made["path"], "0:v") == _md5(old["path"], "0:v") and np.abs(np.diff(y / 32768)).max() <= np.abs(np.diff(x / 32768)).max() * 1.05      # the same pictures, and no click at an edge

def test_a_line_too_soft_for_that_still_holds_the_film(tmp_path, monkeypatch):
    made, units, _s = _film(tmp_path, monkeypatch, (5.4, 6.8, 0.8), {2: 0.004}); bad, _said = STR.heard(made, units); assert "1 of its 4 lines are drowned: 'Not mine.', also after its sound was mixed again" in bad

def test_a_line_that_is_missing_from_the_finished_file_still_holds_it(tmp_path, monkeypatch):
    made, units, snd = _film(tmp_path, monkeypatch, (5.4, 6.8, 0.8)); y, r = sf.read(snd); y[int(5.5 * r):int(6.3 * r)] = 0; sf.write(snd, y, r); out = str(tmp_path / "cut.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", made["path"], "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", out], check=True, timeout=120); assert "missing from the finished file: 'Not mine.'" in STR.heard(dict(made, path=out), units)[0]

def test_a_film_whose_lines_are_all_heard_is_the_very_file_it_was(tmp_path, monkeypatch):
    made, units, snd = _film(tmp_path, monkeypatch); bad, said = STR.heard(made, units); assert bad == "" and "mixed again" not in said and not made.get("softer")
    m = pytest.MonkeyPatch(); _as_before(m); old, _u, was = _film(tmp_path, m, name="was"); m.undo()
    assert open(snd, "rb").read() == open(was, "rb").read() and open(made["path"], "rb").read() == open(old["path"], "rb").read() and all(np.array_equal(sf.read(made["stems"][k])[0], sf.read(old["stems"][k])[0]) for k in ("voice", "bed"))

def test_an_edge_never_reaches_into_the_next_line_and_a_mix_that_cannot_be_read_costs_no_film(tmp_path, monkeypatch):
    r = SS._SR; snd = str(tmp_path / "m.wav"); st = AB.stem_paths(snd); t = np.arange(3 * r) / r; sf.write(st["voice"], 0.1 * np.sin(2 * np.pi * 300 * t), r, subtype="FLOAT"); sf.write(st["bed"], 0.4 * np.sin(2 * np.pi * 90 * t) * ((t > 1.0) & (t < 1.5)), r, subtype="FLOAT")
    g, said, _twin = SS.softer(snd, [{"text": "a", "start": 0.2, "end": 0.97}, {"text": "b", "start": 1.0, "end": 1.5}, {"text": "c", "start": 1.52, "end": 2.5}]); assert said == ["b"] and (g[:int(0.97 * r)] == 1).all() and (g[int(1.52 * r) + 1:] == 1).all() and g[int(1.2 * r)] < 0.3
    monkeypatch.setattr(SS, "softer", lambda *a: 1 / 0); made, units, _s = _film(tmp_path, monkeypatch); assert STR.heard(made, units)[0] == ""
