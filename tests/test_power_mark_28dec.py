"""28 Dec 2026: a power film gets its own sound at the instant the hero's order works (whatifs/stagesound.py)."""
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


def _script(lines, power=True, rows=()):
    ls = []
    for ln in lines:
        d = {"say": ln["say"], "who": ln.get("who") or ""}
        for k in ("opening", "strike", "climax", "moment", "deed", "fails", "lame", "refused"):
            if k in ln: d[k] = ln[k]
        ls.append(d)
    return {"power": power, "lines": ls, "rows": list(rows), "moments": [], "plan": {}}


def _bed(tmp_path, monkeypatch, script, clock, total=70.0, name="bed.wav", **k):
    noise = np.zeros(int(total * SR))
    path = str(tmp_path / name)
    laid = SO.bed(script, clock, total, "PM1", path, SR, music=lambda n: noise[:n].copy(), **k)
    x, r = sf.read(path); return x, laid, path


def _four_orders():
    lines = [
        {"t": 0.5, "who": "", "say": "Stop the sea now", "strike": True},
        {"t": 1.5, "who": "nina", "say": "Seas obey me", "strike": True},
        {"t": 2.0, "who": "hero", "say": "Stop the sea", "opening": True},
        {"t": 12.0, "who": "hero", "say": "Lower the tide", "strike": True},
        {"t": 35.0, "who": "hero", "say": "Let it calm", "moment": True},
        {"t": 55.0, "who": "hero", "say": "Let all still", "climax": True},
    ]
    return lines, _script(lines)


def test_a_power_film_marks_the_first_order_and_the_climax_only(tmp_path, monkeypatch):
    lines, script = _four_orders(); clock = _clock(lines)
    _x, laid, _p = _bed(tmp_path, monkeypatch, script, clock)
    got = [t for t, n in laid if n == "power_mark"]
    want = [round(clock["words"][clock["lines"][2]["last"]]["t1"] + 0.02, 2),
            round(clock["words"][clock["lines"][5]["last"]]["t1"] + 0.02, 2)]
    assert got == pytest.approx(want, abs=0.011)
    assert round(clock["words"][clock["lines"][0]["last"]]["t1"] + 0.02, 2) not in got      # narrator
    assert round(clock["words"][clock["lines"][1]["last"]]["t1"] + 0.02, 2) not in got      # foe
    assert round(clock["words"][clock["lines"][3]["last"]]["t1"] + 0.02, 2) not in got      # too close to first


def test_a_film_that_is_no_power_film_gets_none(tmp_path, monkeypatch):
    lines, script = _four_orders(); clock = _clock(lines)
    _x, laid, _p = _bed(tmp_path, monkeypatch, {**script, "power": False}, clock)
    assert not [t for t, n in laid if n == "power_mark"]


def test_the_switch_off_leaves_the_bed_byte_for_byte_what_it_was(tmp_path, monkeypatch, setting):
    lines, script = _four_orders(); clock = _clock(lines)
    setting("POWER_MARK_ON", "FALSE"); _x0, l0, p0 = _bed(tmp_path, monkeypatch, script, clock, name="off0.wav"); b0 = open(p0, "rb").read()
    setting("POWER_MARK_ON", "TRUE"); _x1, l1, _p1 = _bed(tmp_path, monkeypatch, script, clock, name="on.wav")
    setting("POWER_MARK_ON", "FALSE"); _x2, l2, p2 = _bed(tmp_path, monkeypatch, script, clock, name="off1.wav"); b2 = open(p2, "rb").read()
    assert b0 == b2 and not [n for _t, n in l0 if n == "power_mark"] and [n for _t, n in l1 if n == "power_mark"]


def test_its_first_sample_stands_after_the_last_word_of_the_order(tmp_path, monkeypatch):
    lines = [{"t": 1.0, "who": "hero", "say": "Stop the sea", "strike": True}]
    clock = _clock(lines); script = _script(lines)
    x, laid, _p = _bed(tmp_path, monkeypatch, script, clock, total=6.0)
    at = round(clock["words"][clock["lines"][0]["last"]]["t1"] + 0.02, 2)
    assert [t for t, n in laid if n == "power_mark"] == [pytest.approx(at, abs=0.011)]
    nz = np.flatnonzero(np.abs(x) > 1e-5)
    assert len(nz) and abs(float(nz[0]) / SR - at) <= 0.03


def test_its_peak_is_6_db_under_the_shouted_word_and_the_mark_is_418_ms(tmp_path, monkeypatch):
    mark = SO.power_mark(SR)
    assert 0.40 <= len(mark) / SR <= 0.44 and abs(float(np.argmax(np.abs(mark))) / SR - 0.101) <= 0.02
    lines = [{"t": 1.0, "who": "hero", "say": "Stop the sea", "climax": True}]
    clock = _clock(lines); script = _script(lines)
    path = str(tmp_path / "mix.wav")
    SO.bed(script, clock, 6.0, "PM1", path, SR, music=lambda n: np.zeros(n), apart=True)
    t0, t1 = clock["words"][clock["lines"][0]["first"]]["t0"], clock["words"][clock["lines"][0]["last"]]["t1"]
    y = np.zeros(int(6.0 * SR)); k0, k1 = int(t0 * SR), int(t1 * SR); y[k0:k1] = 0.8 * np.sin(np.arange(k1 - k0) * 0.2)
    sf.write(path, y.astype(np.float32), SR); sf.write(AB.stem_paths(path)["voice"], y.astype(np.float32), SR)
    SO.lift(path)
    z = sf.read(path, dtype="float64")[0]; z = z.mean(1) if z.ndim > 1 else z
    at = round(clock["words"][clock["lines"][0]["last"]]["t1"] + 0.02, 2)
    i = int(round(at * SR)); seg = z[i:i + len(mark) + SR // 20]; word = float(np.max(np.abs(y[k0:k1])))
    assert 20 * np.log10((float(np.max(np.abs(seg))) + 1e-12) / word) == pytest.approx(-6.0, abs=1.0)


def test_two_orders_five_seconds_apart_get_one(tmp_path, monkeypatch):
    lines = [{"t": 1.0, "who": "hero", "say": "Stop the sea", "strike": True},
             {"t": 5.0, "who": "hero", "say": "Still the sea", "strike": True}]
    clock = _clock(lines); script = _script(lines)
    _x, laid, _p = _bed(tmp_path, monkeypatch, script, clock, total=12.0)
    assert len([t for t, n in laid if n == "power_mark"]) == 1


@pytest.mark.parametrize("mark,heard", [("strike", True), ("moment", False)])
def test_the_foes_next_line_rules_out_only_an_order_marked_opening_or_moment(tmp_path, monkeypatch, mark, heard):
    lines = [{"t": 2.0, "who": "hero", "say": "Stop the sea", mark: True}, {"t": 5.0, "who": "nina", "say": "What are you"}]
    _x, laid, _p = _bed(tmp_path, monkeypatch, _script(lines), _clock(lines), total=12.0)
    assert bool([t for t, n in laid if n == "power_mark"]) is heard
