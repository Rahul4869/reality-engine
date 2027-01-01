"""29 Dec 2026: reader-found faults of sound and cover: the power word's level, a missing power sound, a missing hit place and a painted film's cover second."""
import numpy as np, pytest, soundfile as sf

from whatifs import stagesound as SO, storysound as SS, shortab as AB

SR = SS._SR


def _clock(lines):
    words, cl = [], []
    for ln in lines:
        t = float(ln["t"]); first = len(words)
        for k, w in enumerate(str(ln["say"]).split()):
            words.append({"w": w, "t0": round(t + 0.3 * k, 3), "t1": round(t + 0.3 * k + 0.25, 3)})
        cl.append({"first": first, "last": len(words) - 1, "who": ln.get("who") or ""})
    return {"words": words, "lines": cl}


def _script(lines, power=True):
    ls = []
    for ln in lines:
        d = {"say": ln["say"], "who": ln.get("who") or ""}
        for k in ("opening", "strike", "climax", "moment", "deed", "fails", "lame", "refused"):
            if k in ln: d[k] = ln[k]
        ls.append(d)
    return {"power": power, "lines": ls, "rows": [], "moments": [], "plan": {}}


def _order_setup():
    lines = [{"t": 1.0, "who": "hero", "say": "Stop the sea", "strike": True}]
    return _clock(lines), _script(lines)


def _word_window(clock):
    ln = clock["lines"][0]; k0, k1 = ln["first"], ln["last"]
    return clock["words"][k0]["t0"], clock["words"][k1]["t1"]


def _reset_power_mark():
    cache = getattr(SO, "_power_mark_cache", None)
    if cache is not None: cache.clear()


@pytest.fixture(autouse=True)
def _power_mark_cache_clean():
    _reset_power_mark()
    yield
    _reset_power_mark()


def _prep_power_mark(tmp_path):
    """A bed with one power order, apart=True: LAST holds the power mark's deed."""
    clock, script = _order_setup()
    path = str(tmp_path / "mix.wav")
    SO.bed(script, clock, 6.0, "PM1", path, SR, music=lambda n: np.zeros(n), apart=True)
    w0, w1 = _word_window(clock)
    t = round(w1 + 0.02, 3)
    return path, clock, w0, w1, t


def test_power_word_level_is_measured_on_the_voice(tmp_path):
    path, clock, w0, w1, t = _prep_power_mark(tmp_path)
    n = int(6.0 * SR)
    y = np.zeros(n)
    j0, j1 = int(round(w0 * SR)), int(round(w1 * SR))
    y[j0:j1] += 1.0 * np.sin(np.arange(j1 - j0) * 0.3) + 0.4 * np.sin(np.arange(j1 - j0) * 0.071)
    sf.write(path, y.astype(np.float32), SR)
    v = np.zeros(n)
    v[j0:j1] += 0.5 * np.sin(np.arange(j1 - j0) * 0.3)      # the voice alone
    stem = AB.stem_paths(path)["voice"]
    sf.write(stem, v.astype(np.float32), SR)
    SO.lift(path)
    out, _r = sf.read(path, dtype="float64", always_2d=True)
    out = out.mean(1) if out.ndim > 1 else out
    word = float(np.max(np.abs(v[j0:j1])))
    i = int(round(t * SR)); z = SO.power_mark(SR)
    seg = out[i:i + len(z)]
    sound = float(np.max(np.abs(seg))) if len(seg) else 0.0
    db = 20 * np.log10(2 * word / max(sound, 1e-12))      # the voice stands twice as loud in the finished mix as in its stem
    assert 5.9 <= db <= 7.0, db


def test_a_power_sound_with_a_silent_word_is_not_laid(tmp_path):
    path, clock, w0, w1, t = _prep_power_mark(tmp_path)
    n = int(6.0 * SR)
    y = np.zeros(n)
    j0, j1 = int(round(w0 * SR)), int(round(w1 * SR))
    y[j0:j1] += 1.0 * np.sin(np.arange(j1 - j0) * 0.3)      # the mix is loud in the word window
    sf.write(path, y.astype(np.float32), SR)
    v = np.zeros(n)
    v[int(0.1 * SR):int(1.0 * SR)] = 0.5 * np.sin(np.arange(int(0.9 * SR)) * 0.3)   # the voice is silent in the word window
    stem = AB.stem_paths(path)["voice"]
    sf.write(stem, v.astype(np.float32), SR)
    out = SO.lift(path)
    assert not [o for o in out if o[1] == SO.POWER_MARK]


def test_an_empty_power_mark_is_not_cached(monkeypatch):
    _reset_power_mark()
    monkeypatch.setattr(SO, "_power_mark", lambda rate=None: np.zeros(0), raising=False)
    assert len(SO.power_mark(SR)) == 0
    monkeypatch.setattr(SO, "_power_mark", lambda rate=None: np.ones(1000))
    z = SO.power_mark(SR)
    assert len(z) > 0


def test_a_hit_inside_a_power_sound_is_left_out(tmp_path):
    _reset_power_mark()
    path = str(tmp_path / "mix.wav")
    n = int(6.0 * SR)
    y = np.zeros(n)
    sf.write(path, y.astype(np.float32), SR)
    v = np.zeros(n)
    v[int(0.1 * SR):int(1.0 * SR)] = 0.5 * np.sin(np.arange(int(0.9 * SR)) * 0.3)
    stem = AB.stem_paths(path)["voice"]
    sf.write(stem, v.astype(np.float32), SR)
    SO.LAST["blows"] = [
        {"t": 1.0, "name": SO.POWER_MARK, "deep": False, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False, "mark": True, "word": (0.5, 0.9)},
        {"t": 1.1, "name": "slap", "deep": False, "pitch": 0, "under": 0.0, "gain": 1.0, "x": np.full(500, 0.4), "build": False},
    ]
    out = SO.lift(path)
    assert [o[1] for o in out] == [SO.POWER_MARK]


def test_a_power_order_whose_power_sound_is_missing_is_not_laid(tmp_path, monkeypatch):
    from whatifs import storysound as SSX
    clock, script = _order_setup()
    real = SSX._rec
    monkeypatch.setattr(SSX, "_rec", lambda n: None if n in ("ball_leaves", "plop") else real(n))
    _reset_power_mark()
    path = str(tmp_path / "bed.wav")
    laid = SO.bed(script, clock, 6.0, "PM1", path, SR, music=lambda n: np.zeros(n), apart=True)
    assert not [z for z in laid if z[1] == SO.POWER_MARK]
    assert any("power mark missing" in str(n) for n in SO.LAST["notes"])

def test_both_recordings_gone_is_not_cached(monkeypatch):
    _reset_power_mark()
    monkeypatch.setattr(SS, "_rec", lambda n: None)
    assert SO.power_sound(SR) is None and SR not in SO._power_mark_cache

def test_cover_second_of_a_painted_file_is_inside_it(tmp_path):
    import subprocess
    from whatifs import scenecut
    f = str(tmp_path / "s.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=270x480:d=1", "-f", "lavfi", "-i", "testsrc=s=270x480:d=1",
                    "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p", f], check=True, timeout=60)
    t = scenecut.cover_second(f, 2.0, str(tmp_path))
    assert 1.0 <= t < 2.0, t

def _three_pictures(tmp_path):
    """Ten seconds: plain grey, then stripes; its best pictures lie in different places."""
    import subprocess
    f = str(tmp_path / "s.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=270x480:d=10", "-pix_fmt", "yuv420p", f], check=True, timeout=60); return f


def test_a_shorts_cover_and_hook_are_chosen_together_beside_real_shorts_once(tmp_path, monkeypatch, setting):
    from whatifs import besidehit as BH, comicfilm as CF, scenecut as SC
    setting("SHELF_ON", "TRUE"); f = _three_pictures(tmp_path); at = SC.cover_seconds(f, 10.0, str(tmp_path)); asked = []
    assert len(at) == 3 and len(set(at)) == 3 and at[0] < 2 and at[1] < 2 and 2.5 <= at[2] <= 4.0      # never later: a cover gives no end away
    monkeypatch.setattr(SC, "_keep", lambda *a: None); monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(SC, "_film_stop", lambda lid: 450.0)
    monkeypatch.setattr(SC, "cover", lambda still, hook, path: asked.append((still, hook)) or path); monkeypatch.setattr(BH, "short_of", lambda p, clothes, **k: 2)
    p = {"ep": "S1", "hook": "HE LET GO", "hooks": ["SHE SAW IT"]}
    assert SC._clothes("L", {}, p, f, str(tmp_path), None, {"title": "T"}, 10.0) == at[2] and p["hook"] == "HE LET GO" and [h for _s, h in asked] == ["HE LET GO", "SHE SAW IT", "HE LET GO"]
    assert SC._clothes("L", {}, p, f, str(tmp_path), None, {"title": "T"}, 10.0) == at[2] and len(asked) == 3      # asked once
    assert SC.cover_second(f, 10.0, str(tmp_path)) == round(at[2], 3)      # _finish takes the chosen picture, and not a line of it knows the look
    q = {"ep": "S2", "hook": "A", "hooks": ["B"]}; monkeypatch.setattr(BH, "short_of", lambda p, clothes, **k: 1)
    assert SC._clothes("L", {}, q, f, str(tmp_path), None, {"title": "T"}, 10.0) == at[1] and q["hook"] == "B"
    r = {"ep": "S3", "hook": "A"}; monkeypatch.setattr(CF, "_had", lambda fid: 449.5); assert SC._clothes("L", {}, r, f, str(tmp_path), None, {"title": "T"}, 10.0) == at[0] and r["hook"] == "A" and r["unjudged"]      # no money: as before, and it says so


def test_deep_blow_moves_to_the_end_of_the_mark(tmp_path):
    path = str(tmp_path / "mix.wav"); n = int(6.0 * SR)
    sf.write(path, np.zeros(n, np.float32), SR)
    v = np.zeros(n); v[int(0.1 * SR):int(1.0 * SR)] = 0.5 * np.sin(np.arange(int(0.9 * SR)) * 0.3)
    sf.write(AB.stem_paths(path)["voice"], v.astype(np.float32), SR)
    SO.LAST["blows"] = [{"t": 1.1, "name": "slap", "deep": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": np.full(500, 0.4), "build": False},
                        {"t": 1.0, "name": SO.POWER_MARK, "deep": False, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False, "mark": True, "word": (0.5, 0.9)}]
    out = SO.lift(path)
    assert [o[1] for o in out] == [SO.POWER_MARK, "slap"] and out[1][0] >= round(1.0 + len(SO.power_mark(SR)) / SR, 2) - 0.01, out
