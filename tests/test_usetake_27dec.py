"""27 Dec 2026: the desk hears a line twice and says which take the film uses ("use_take" in its paper): that piece of sound goes in, every time after it moves with it, nothing is bought, and a take that is missing or broken leaves the first."""
import json, os
import numpy as np
import pytest
import soundfile as sf
from whatifs import comicfilm as CF, comicshots as CS, core, setfilm as SF
from tests.test_comicfilm import NOW, road, row  # noqa: F401
from tests.test_deskparts_27dec import lay, spoken, voices  # noqa: F401
from tests.test_deskvoices_27dec import desk, paper  # noqa: F401

R = 8000

def said(i, a, words, one=0.3, who=""): return {"line": i, "who": who, "start": a, "end": round(a + one * len(words), 3), "words": [{"w": w, "s": round(a + one * k, 3), "e": round(a + one * (k + 1), 3)} for k, w in enumerate(words)]}
def tone(units, secs, hz, loud):
    x = np.zeros(int(round(secs * R)), np.float32)
    for u in units:
        if any(w["w"] for w in u["words"]): a, b = round(u["start"] * R), round(u["end"] * R); x[a:b] = loud * np.sin(2 * np.pi * hz * np.arange(b - a) / R)
    return x

def world(one=0.5):
    """Three lines and a silent one: line 1 was spoken twice, its second take has words of `one` seconds."""
    us = [said(0, 0.0, ["a", "kettle"]), said(1, 1.0, ["it", "flew"]), {"line": 2, "who": "", "start": 2.0, "end": 3.0, "words": [{"w": "", "s": 2.0, "e": 3.0}]}, said(3, 3.0, ["so", "high"])]
    tk = [said(0, 0.2, ["it", "flew"], one)]; secs = round(0.2 + 2 * one + 0.4, 3)
    return {"seconds": 4.0, "units": us, "clock": CF.clock_of(us)}, tone(us, 4.0, 200, 0.2), {"lines": [1], "seconds": secs, "units": tk}, tone(tk, secs, 900, 0.05)

def hz(x): s = np.abs(np.fft.rfft(x)); return round(float(np.argmax(s)) * R / len(x))

@pytest.mark.parametrize("one,moved", [(0.5, 0.35), (0.2, 0.0), (0.3, 0.0)])      # the 0.4 s before the silent line can give 0.05, a shorter take is filled up
def test_the_take_goes_in_and_only_what_the_pause_cannot_take_moves_the_rest(one, moved):
    v, x, t, tx = world(one); was = json.dumps(v); got, y, miss = CF.take_in(v, x, R, t, tx, R, {1: 2}); U = got["units"]; near = lambda a, b: abs(a - b) < 0.002
    assert not miss and json.dumps(v) == was and near(got["seconds"], 4.0 + moved) and near(len(y) / R, got["seconds"])
    assert U[0] == v["units"][0] and U[1]["start"] == 1.0 and near(U[1]["end"], 1.0 + 2 * one) and [near(w["s"], 1.0 + k * one) for k, w in enumerate(U[1]["words"])] == [True, True]
    assert near(U[2]["start"], 2.0 + moved) and near(U[3]["start"], 3.0 + moved) and near(U[3]["words"][1]["e"], 3.6 + moved) and got["clock"] == CF.clock_of(U)
    cut = lambda u: y[round((u["start"] + 0.02) * R):round((u["end"] - 0.02) * R)]; assert abs(hz(cut(U[1])) - 900) < 12 and abs(hz(cut(U[0])) - 200) < 12 and abs(hz(cut(U[3])) - 200) < 12
    assert abs(float(np.sqrt(np.mean(cut(U[1]) ** 2)) / np.sqrt(np.mean(cut(U[0]) ** 2))) - 1) < 0.05, "as loud as the take it stands for: the two were levelled apart"
    assert not np.abs(y[round((U[1]["end"] + 0.2) * R):round((U[3]["start"] - 0.02) * R)]).any()

def test_a_shot_that_starts_on_a_later_word_moves_too():
    v, x, t, tx = world(0.7); rows = [{"line": 0, "word": 0}, {"line": 1, "word": 1}, {"line": 3, "word": 1}]; got, _y, _m = CF.take_in(v, x, R, t, tx, R, {1: 2})
    a, b = CS.spans(rows, v["clock"], 25), CS.spans(rows, got["clock"], 25); assert b[1][0] - a[1][0] == 10 and b[2][0] - a[2][0] in (18, 19)      # 0.8 s longer, 0.05 of it from the pause

def test_a_scene_drawn_to_its_seconds_keeps_them():
    """A line in a staged scene (the goodbye in the mirror) with a second of room after it: whichever take is used, all that follows stays on its second."""
    for one in (0.2, 0.55):
        us = [said(0, 1.0, ["I'll", "miss"]), said(1, 3.0, ["the", "forks"])]; tk = [said(0, 0.2, ["I'll", "miss"], one)]; n = round(0.2 + 2 * one + 0.4, 3); v = {"seconds": 4.0, "units": us, "clock": CF.clock_of(us)}
        got, y, miss = CF.take_in(v, tone(us, 4.0, 200, 0.2), R, {"lines": [0], "seconds": n, "units": tk}, tone(tk, n, 900, 0.05), R, {0: 2}); U = got["units"]
        assert not miss and U[1] == us[1] and abs(got["seconds"] - 4.0) < 0.002 and abs(len(y) / R - 4.0) < 0.002 and abs(U[0]["end"] - 1.0 - 2 * one) < 0.002
        a, b = round(3.02 * R), round(3.58 * R); assert abs(hz(y[a:b]) - 200) < 12 and not np.abs(y[round((U[0]["end"] + 0.2) * R):round(2.98 * R)]).any(), "the next voice sounds where it did"

@pytest.mark.parametrize("fault", ["rate", "words", "short", "still", "none", "lines"])
def test_a_missing_or_broken_take_leaves_the_first(fault):
    v, x, t, tx = world(); rate = R
    if fault == "rate": rate = 44100
    if fault == "words": t["units"][0]["words"].pop()
    if fault == "short": tx = tx[:R // 2]
    if fault == "still": tx = tx * 0
    if fault == "none": t["lines"] = [3]
    if fault == "lines": t["lines"] = [1, 3]
    got, y, miss = CF.take_in(v, x, R, t, tx, rate, {1: 2}); assert list(miss) == [1] and got == v and np.array_equal(x, y)

def test_the_first_take_named_is_the_first_take():
    v, x, t, tx = world(); got, y, miss = CF.take_in(v, x, R, t, tx, R, {1: 1}); assert not miss and got == v and np.array_equal(x, y)

# ------------------------------------------------------------------ on the road
def second(p, more):
    """The kept second take, `more` seconds longer: its last word is held."""
    wd = os.path.join(core.WORK, "second"); os.makedirs(wd, exist_ok=True); SF._back(p, wd, "takes"); at = lambda n: os.path.join(wd, n); t = json.load(open(at("takes.json"))); x, r = sf.read(at("takes.wav"), dtype="float32")
    u = t["units"][0]; e = u["end"]; u["end"] = u["words"][-1]["e"] = round(e + more, 3); t["seconds"] += more; k = round(e * r); n = round(more * r)
    y = np.concatenate([x[:k], 0.1 * np.sin(np.arange(n) / 9).astype(np.float32), x[k:]]); y[round(u["start"] * r):k] += 0.1 * np.sin(np.arange(k - round(u["start"] * r)) / 9).astype(np.float32)
    sf.write(at("takes.wav"), y, r); json.dump(t, open(at("takes.json"), "w")); SF._store(p, "takes", wd, ["takes.wav", "takes.json"])

def voice(p):
    wd = os.path.join(core.WORK, "heard"); os.makedirs(wd, exist_ok=True); SF._back(p, wd, "voice"); return json.load(open(os.path.join(wd, "voice.json"))), sf.info(os.path.join(wd, "voice.wav")).duration

def test_the_film_uses_the_take_the_desk_named_and_buys_no_voice(spoken):
    p = paper(); was, _s = voice(p); second(p, 0.8); n = voices(spoken); lay(use_take={"3": 2}); r = SF.run(NOW, by_hand=True); assert r["ok"] and voices(spoken) == n, r
    now, secs = voice(p); d = now["seconds"] - was["seconds"]; assert 0.0 <= d < 1.1 and abs(secs - now["seconds"]) < 0.01 and now["clock"]["lines"] == was["clock"]["lines"]
    assert abs(now["units"][4]["start"] - was["units"][4]["start"] - d) < 0.005 and now["units"][2] == was["units"][2] and abs(float(row(r["id"])["sec"]) - now["seconds"]) < 0.2

def test_a_take_that_is_not_there_leaves_the_first_and_says_so(spoken, monkeypatch, capsys):
    p = paper(); was, _s = voice(p); core.store().update("Stories", "id", f"{p['id']}|takes", {"kind": "gone"}); wd = os.path.join(CF.WORK, p["id"]); [os.remove(os.path.join(wd, f)) for f in ("takes.wav", "takes.json")]
    lay(use_take={"3": 2}); r = SF.run(NOW, by_hand=True); out = capsys.readouterr().out; now = voice(p)[0]; assert r["ok"] and (now["units"], now["seconds"]) == (was["units"], was["seconds"]) and "line 3 keeps its first take" in out

@pytest.mark.parametrize("bad", [{"4": 2}, {"99": 2}, {"3": 3}, {"three": 2}, [3]])
def test_a_number_that_names_no_line_spoken_twice_is_named_and_nothing_starts(spoken, bad):
    n = len(spoken.calls); lay(use_take=bad); r = SF.run(NOW, by_hand=True); assert not r.get("ok") and "use_take" in r["why"] and len(spoken.calls) == n and not spoken.stage
    lay(use_take={"3": 2}); assert SF.run(NOW, by_hand=True)["ok"]
