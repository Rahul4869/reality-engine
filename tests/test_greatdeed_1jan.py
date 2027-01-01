"""1 Jan 2027, order 3 for the long films: the voice makes room for the great deed, the deed lands on the last word, the hero's word is louder than all else. Offline, made-up story and sound."""
import json
import numpy as np, pytest, soundfile as sf
from whatifs import breath as BR, comicfilm as CF, flowplan as FP, paintplan as PP, shortab as AB, stagesound as SO, storysound as SS

R = 48000


def _voiced(secs, a=.12, f=120.0, box=0.0):
    t = np.arange(int(secs * R)) / R; y = sum(np.sin(2 * np.pi * f * k * t) / k * (1 + box * np.exp(-.5 * ((f * k - 800) / 150) ** 2)) for k in range(1, 60)); y *= a / np.sqrt(np.mean(y ** 2)); k = int(.01 * R); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); return y


def _db(x): return 20 * np.log10(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)
def _cut(x, a, b): return x[int(round(a * R)):int(round(b * R))]


def _told(n=80, every=8, gap=.2, end="."):
    """One long take of n lines; every eighth ends with a strike; a breath lies in the first part of each pause."""
    units, lines, t, x = [], [], .1, [np.zeros(int(.1 * R))]
    for i in range(n):
        words = [{"w": w, "s": round(t + .5 * j, 3), "e": round(t + .5 * j + .48, 3)} for j, w in enumerate(("he", "strikes", "it", "down" + end))]; units.append({"line": i, "who": "", "start": t, "end": words[-1]["e"], "words": words, "take": "0.0"})
        for _w in words: x += [_voiced(.48), np.zeros(int(.02 * R))]
        t = round(t + 2.0 + gap, 3); hiss = np.random.default_rng(i).standard_normal(int(gap * R)) * .004; hiss[int(.1 * R):] *= .02; x.append(hiss); lines.append({"say": "he strikes it down" + end, "who": "", **({"strike": True} if i % every == every - 1 else {})})
    return np.concatenate(x), units, lines


# ------------------------------------------------------------------ 1. the voice makes room
def test_ten_strikes_inside_one_take_give_at_least_eight_silences_and_no_word_is_cut():
    x, units, lines = _told(); y, moved, alone = BR.room_for_the_blow(x, units, lines, R); assert len(alone) >= 8
    for _i, a, b in alone: assert b - a >= .78 and _db(_cut(y, a + .25, b - .25)) < _db(x) - 40
    for u, m in zip(units, moved):
        for w, z in zip(u["words"], m["words"]): assert z["e"] - z["s"] == pytest.approx(w["e"] - w["s"], abs=.002) and np.allclose(_cut(x, w["s"] + .01, w["e"] - .01)[:-9], _cut(y, z["s"] + .01, z["e"] - .01)[:-9][:len(_cut(x, w["s"] + .01, w["e"] - .01)[:-9])], atol=2e-2)


def test_words_that_run_on_are_never_torn_apart():
    for k in ({"gap": .03}, {"end": ","}): x, units, lines = _told(**k); y, moved, alone = BR.room_for_the_blow(x, units, lines, R); assert alone == [] and np.array_equal(x, y) and moved == units


def _paper(units, lines): return [dict(l, line=i, place="the yard", seen="") for i, l in enumerate(lines)]


def _answer(part, on="strikes", what="thud"): return {"people": [], "scenes": [{"n": s["n"], "place": "the yard at noon, warm light", "who": [], "view": "from low down", "first": "A wall as high as a house stands in the yard, dust around it.", "goes": [{"on": "", "does": "A great stone swings on its rope toward the wall."}, {"on": on, "does": "The great stone breaks through the wall and the wall falls."}], "hits": [{"on": on, "what": what}]} for s in part]}


def _scenes(units, lines):
    clock = CF.clock_of(units); return [{"n": i + 1, "lines": [i + 1], "t0": u["start"], "t1": units[i + 1]["start"] if i + 1 < len(units) else u["end"] + .8, "secs": round((units[i + 1]["start"] if i + 1 < len(units) else u["end"] + .8) - u["start"], 3)} for i, u in enumerate(units)], clock


def test_every_silence_holds_its_blow_because_the_deed_lands_on_the_last_word():
    x, units, lines = _told(); y, units, alone = BR.room_for_the_blow(x, units, lines, R); part, clock = _scenes(units, lines); clock["alone"] = alone; rows = _paper(units, lines)
    _p, got = FP.read(_answer(part), part, rows, clock); blows = [{"t": h["t"], "name": h["what"], "deep": False, "build": False, "under": 8.0} for s in got for h in s["hits"]]
    windows = SO.alone(clock, blows); assert len(windows) == len(alone) >= 8 and all(any(b.get("great") and a <= b["t"] < z for b in blows) for a, z in windows)
    for s in got:
        strike = lines[s["n"] - 1].get("strike"); last = units[s["n"] - 1]["words"][-1]["e"] - s["t0"]; g = s["goes"][-1]
        if strike: assert g["lands"] == pytest.approx(last, abs=.02) and g["at"] == pytest.approx(last - FP.LANDS_AHEAD_S, abs=.02) and s["hits"][0]["t"] == pytest.approx(s["t0"] + last, abs=.02)
        else: assert "lands" not in g and s["hits"][0]["t"] == pytest.approx(s["t0"] + .5, abs=.02)


def test_the_director_and_the_film_machine_are_told_where_it_lands():
    assert "lands" not in FP.ORDER and len(FP.asked()) <= 4900      # said beside the scene it is for (told, below), not in every order
    x, units, lines = _told(n=4, every=4); y, units, alone = BR.room_for_the_blow(x, units, lines, R); part, clock = _scenes(units, lines); rows = _paper(units, lines)
    assert FP.landing(part[3], rows, clock)["word"] == "down" and FP.landing(part[0], rows, clock) is None and FP.landing(part[3], rows, None) is None
    shot = {"secs": 5.0, "flow": {"goes": [{"at": 0.0, "does": "The stone falls on the wall.", "lands": 3.2}], "who": [], "place": "yard"}}
    assert "at second three" in FP.words(shot) and "comes down" not in FP.words(dict(shot, flow=dict(shot["flow"], goes=[{"at": 0.0, "does": "The stone falls on the wall."}])))


# ------------------------------------------------------------------ 2. the hero's word, and one room
def test_the_heros_word_is_louder_than_all_speech_and_nothing_else_moves():
    x, units, lines = _told(n=6, every=9); y = BR.great_words(x, units, {2}, R); q = units[2]["words"]; rest = [_cut(x, u["words"][0]["s"], u["words"][-1]["e"]) for i, u in enumerate(units) if i != 2]
    assert _db(_cut(y, q[0]["s"], q[-1]["e"])) - np.median([_db(r) for r in rest]) == pytest.approx(BR.GREAT_WORD_DB, abs=.7) and np.abs(y).max() <= .951 and len(y) == len(x)
    assert np.array_equal(_cut(x, 0, q[0]["s"] - .05), _cut(y, 0, q[0]["s"] - .05)) and np.array_equal(_cut(x, q[-1]["e"] + .1, 99), _cut(y, q[-1]["e"] + .1, 99)) and BR.great_words(x, units, set(), R) is x


def test_a_room_answers_the_great_word_but_never_over_the_next_one(tmp_path):
    x, units, lines = _told(n=4, every=4); y, units, _a = BR.room_for_the_blow(x, units, [dict(l, strike=i == 1) for i, l in enumerate(lines)], R); sf.write(str(tmp_path / "v.wav"), y.astype(np.float32), R); SO.LAST["blows"] = []
    assert SO.word_rooms(str(tmp_path / "v.wav"), units, {1, 2}) == 1      # after line 2 the voice goes on: no room there
    b = SO.LAST["blows"][0]; end, nxt = units[1]["words"][-1]["e"], units[2]["words"][0]["s"]; assert b["t"] == pytest.approx(end, abs=.01) and len(b["x"]) / SS._SR <= nxt - end - .04 and _db(b["x"][-480:]) < _db(b["x"][:4800]) - 12 and not b.get("great")


def test_a_take_from_another_room_is_brought_to_the_others():
    units, parts, lines, t = [], [np.zeros(int(.1 * R))], [], .1
    for k, box in enumerate((0, 0, 5.0)):
        units.append({"line": k, "who": "", "start": t, "end": t + 3.0, "words": [{"w": "w.", "s": t, "e": t + 3.0}], "take": f"0.{k}"}); lines.append({"say": "w"}); parts += [_voiced(3.0, box=box), np.zeros(int(.3 * R))]; t = round(t + 3.3, 3)
    x = np.concatenate(parts); y = BR.one_voice(x, units, lines, R); fine = lambda z, u: BR._fine(_cut(z, u["start"] + .1, u["end"] - .1), R)[1]
    apart = lambda z: np.abs(fine(z, units[2]) - fine(z, units[0])).max(); assert apart(x) > 9 and apart(y) < .65 * apart(x)


# ------------------------------------------------------------------ 3. the sound of it
def test_the_build_is_heard_on_a_phone_and_the_deepest_blow_has_the_body():
    z = SO.riser(4 * SS._SR, SS._SR, "x"); assert _db(SO._phone(z, SS._SR)) > _db(z) - 6
    tone = lambda y: np.fft.rfftfreq(len(y), 1 / SS._SR)[np.argmax(np.abs(np.fft.rfft(y)))]; assert tone(z[:SS._SR // 2]) > 280 and 900 < tone(z[-SS._SR // 4:]) < 1500
    blows = [{"t": 5.0, "name": "thud", "deep": True, "under": 0.0}, {"t": 9.0, "name": "gasp", "deep": True, "under": 0.0}]; assert SO.great_blows([], blows) == [] and blows[0]["great"] and blows[0]["under"] == 0.0 and "great" not in blows[1]


def test_a_film_whose_voice_was_made_before_is_mixed_as_before(tmp_path, monkeypatch):
    """A half-made film: its clock names no great word, so the music lies under every line as it did."""
    from whatifs import eyemend as EYE, musicmade as MM, paintfilm as PF, voiceheard as VH
    import types
    sf.write(str(tmp_path / "voice.wav"), np.zeros(480), R); seen = []; none = lambda *a, **k: None
    for m, n in ((MM, "ready"), (SS, "loud"), (AB, "master"), (AB, "under_peak"), (AB, "level"), (VH, "duck_file"), (CF, "_duck_bed"), (SO, "lift")): monkeypatch.setattr(m, n, none)
    monkeypatch.setattr(EYE, "ducks", lambda s, v: {}); monkeypatch.setattr(PF, "is_painted", lambda s: True); monkeypatch.setattr(CF, "missed", lambda *a: []); monkeypatch.setattr(CF, "bed", lambda *a: SO.LAST.update(blows=[]) or [])
    monkeypatch.setattr(AB, "mix", lambda *a, **k: seen.append(k["extra_db"])); monkeypatch.setattr(CF.subprocess, "run", lambda cmd, **k: open(cmd[-1], "w").close()); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None)
    for clock in ({}, {"great_words": [3]}): CF.sound({"id": "CFx"}, {"lines": []}, {"clock": clock, "seconds": 3.0, "units": []}, str(tmp_path))
    assert seen == [0.0, {3: -SO.GREAT_WORD_UP_DB}]
