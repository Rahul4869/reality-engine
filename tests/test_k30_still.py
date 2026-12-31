"""K30, shots that stand still, paid work kept through a kill, the machine's money and the proof's pictures. See docs/CURRENT/SYSTEM.md."""
import copy, json, os
import numpy as np
import pytest
from whatifs import comicfilm as CF, core, freemotion as FM, notify as NT, paintalive as PA, paintfilm as PF, setfilm as SF
from tests.test_paintalive_30dec import _eye, _still, _took


def _ten(tmp_path, secs=None, climax=()):
    f = tmp_path / "fields"; f.mkdir(exist_ok=True); secs = secs or {}; t, plans, shots = 0.0, [], []
    for k in range(10):
        _still(f / f"q{k}.png", 640, 360); n = secs.get(k, 1.5)
        plans.append({"w": 1920, "h": 1080, "fps": 30, "secs": n, "layers": [{"pic": f"fields/q{k}.png", "near": 0, "fields": [], "size": 1.06}], "cam": {"push": [1, 1]}, "sweep": [], "sparks": [], "shut": [[0, 0]], "hits": []})
        shots.append({"lines": [k + 1], "t0": t, "t1": t + n}); t += n
    lines = [dict({"say": f"line {k}"}, **({"climax": True} if k in climax else {})) for k in range(10)]
    return {"lines": lines, "painted": {"plans": plans, "shots": shots, "sheets": [{"id": "s", "fields": [{"name": f"q{k}", "text": "A quay."} for k in range(10)]}], "fields": {f"q{k}": {"pic": f"fields/q{k}.png"} for k in range(10)}}}


@pytest.fixture
def quiet(monkeypatch):
    told = []; monkeypatch.setattr(PF, "_dump", lambda p, s, wd: None); monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0); monkeypatch.setattr(NT, "send", lambda kind, text, **k: told.append((kind, text)))
    return told


def _without(tmp_path, *stems):
    """A machine that brings every clip but those of the named paintings."""
    def take(what, jobs, ep, film=None):
        take.jobs = jobs; keys = {j["key"] for j in jobs if os.path.basename(j["first"])[:-4] not in stems}
        return {k: v for k, v in _took(tmp_path)(what, jobs, ep, film=film).items() if k in keys}
    return take


def test_ninety_of_a_hundred_is_not_enough_while_the_third_shot_stands(tmp_path, quiet):
    s, p = _ten(tmp_path), {"id": "F"}
    with pytest.raises(CF.Waits, match="ask 1 of 3"): PA.step(p, s, {}, str(tmp_path), take=_without(tmp_path, "q2"), ask=_eye())


def test_nothing_may_stand_neither_a_peak_nor_a_short_late_shot(tmp_path, quiet):
    s, p = _ten(tmp_path, {0: 62.0}, climax=(7,)), {"id": "F"}
    with pytest.raises(CF.Waits, match="ask 1 of 3"): PA.step(p, s, {}, str(tmp_path), take=_without(tmp_path, "q7"), ask=_eye())
    s, p = _ten(tmp_path, {0: 62.0}), {"id": "G"}
    with pytest.raises(CF.Waits, match="ask 1 of 3"): PA.step(p, s, {}, str(tmp_path), take=_without(tmp_path, "q7"), ask=_eye())      # K46: the aim is every view


def test_after_the_last_day_a_shot_without_its_clip_is_told_by_its_neighbours(tmp_path, quiet):
    s, p = _ten(tmp_path, {2: 2.5}), {"id": "F", "alive_days": PA.DAYS_MOST, "alive_asks": PA.DAYS_MOST, "other_asked": True}      # K46: the one more ask was made and brought nothing; these clips of 2 s carry 1.4 s more each
    assert PA.step(p, s, {}, str(tmp_path), take=_without(tmp_path, "q2"), ask=_eye()) is True and not p.get("still")
    segs = PF.segments(s); fps = segs[0]["fps"]; third = [g for g in segs if g["shot"] == 2]; moving = lambda g: "film" in g["plan"]["layers"][0]
    assert abs(sum(g["frames"] for g in third) - 2.5 * fps) <= 1 and all(moving(g) for g in segs)      # nothing stands anywhere
    assert sum(g["frames"] for g in segs) == int(round(s["painted"]["shots"][-1]["t1"] * fps)) and len(PF.files(s)) == len(segs)
    assert isinstance(s["painted"]["plans"][2], dict) and "cover" not in PA.bare(s["painted"]["plans"][2])      # a scene told again finds the one plan it knows


def test_what_may_not_stand_is_asked_for_again_first(tmp_path, quiet):
    s = _ten(tmp_path, {0: 62.0, 8: 6.0}); take = _without(tmp_path)
    had = {"pics": {f"fields/q{k}.png": {"pic": f"fields/c{k}.mp4", "secs": 2.0, "head": 0.2} for k in range(10) if k not in (3, 8)}, "views": {}}
    PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=_eye(), room=9.0, had=had)
    assert [os.path.basename(j["first"]) for j in take.jobs] == ["q8.png", "q3.png"]


class Killed(BaseException): pass      # the job ends where it stands: nothing after it runs, and no except takes it


@pytest.fixture
def store_kept(monkeypatch):
    kept = {}; monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.update(note=json.loads(json.dumps(note))["alive"], names=list(names))); monkeypatch.setattr(SF, "_rows", lambda p: {})
    return kept


def test_a_bought_clip_is_kept_before_the_machine_runs_and_not_bought_again(tmp_path, monkeypatch, store_kept):
    from whatifs import sellers as SL
    from tests.test_paintalive_30dec import _clip
    bought = []; monkeypatch.setattr(PA, "great_most", lambda: 2); monkeypatch.setattr(PA, "great_room", lambda *a, **k: True); monkeypatch.setattr(SL, "buy", lambda kind, words, ep, path, **k: (bought.append(path), _clip(path, w=640, h=360)))
    s = _ten(tmp_path)
    def dies(*a, **k): raise Killed
    with pytest.raises(Killed): PA.order({"id": "F"}, s, str(tmp_path), take=dies, ask=_eye(), room=9.0)
    had = store_kept["note"]; assert len(bought) == 2 and all(os.path.relpath(x, tmp_path).replace(os.sep, "/") in store_kept["names"] for x in bought)
    take = _without(tmp_path); got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=_eye(), room=9.0, had=had)
    assert len(bought) == 2 and len(take.jobs) == 8 and len(got["pics"]) == 10 and got["great"] == 2 and "bought" not in got


def test_each_batch_of_the_machine_is_kept_as_it_comes(tmp_path, monkeypatch, store_kept):
    s = _ten(tmp_path); monkeypatch.setattr(PA, "great_most", lambda: 0)
    def take(what, jobs, ep, film=None):
        if any(j.get("seed") for j in jobs): raise Killed      # the job dies in the second batch, the one made once more
        return _took(tmp_path, lambda k: "still" if k in [j["key"] for j in jobs[:3]] else "move")(what, jobs, ep, film=film)
    with pytest.raises(Killed): PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=_eye(), room=9.0)
    had = store_kept["note"]; assert len(had["pics"]) == 7 and all(c["pic"] in store_kept["names"] for c in had["pics"].values())
    again = _without(tmp_path); PA.order({"id": "F"}, s, str(tmp_path), take=again, ask=_eye(), room=9.0, had=had)
    assert len(again.jobs) == 3 and len(store_kept["names"]) == 10


def _month(monkeypatch, stop, mine, ep="F"):
    rows = [{"run": f"{ep} clip 1", "month": FM.month(), "ep": ep, "usd": mine}, {"run": "X clip 1", "month": FM.month(), "ep": "X", "usd": 20.0}]
    monkeypatch.setattr(FM, "_rows", lambda: rows); monkeypatch.setattr(FM, "stop_usd", lambda: stop); monkeypatch.setattr(FM, "credit_left", lambda: FM.stop_usd() - FM.used_usd())


@pytest.mark.parametrize("stop", [25.0, 40.0])      # the month is the tighter stop, then the film's own most
def test_a_films_own_spend_is_taken_off_once(tmp_path, monkeypatch, quiet, stop):
    _month(monkeypatch, stop, 2.0); seen = []
    for k in FM.KEYS: monkeypatch.setenv(k, "x")
    monkeypatch.setattr(FM, "_py", lambda: "python"); monkeypatch.setattr(FM, "_order", lambda what, jobs, ep, no=None, wd=None: ([{}], {}, ["k"])); monkeypatch.setattr(PA, "by_machine", lambda: False); monkeypatch.setattr(PA, "film_usd", lambda: 5.0)
    monkeypatch.setattr(FM, "_takes_run", lambda what, jobs, files, keys, ep, run, room, limit, top=None: seen.append(room) or ({}, "crash", {}))
    PA.order({"id": "F"}, _ten(tmp_path), str(tmp_path), ask=_eye())
    assert seen[0] == pytest.approx(3.0)


def test_the_phone_shorts_share_is_what_it_has_not_used(tmp_path, monkeypatch, quiet):
    _month(monkeypatch, 40.0, 0.5, "S"); seen = []
    monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(PA, "order", lambda p, s, wd, take, ask, room, **k: seen.append(room) or {"pics": {}, "views": {}})
    PA.phone({"ep": "S"}, [], {"painted": {}}, str(tmp_path), lambda: None, lambda inr: True, take=_took(tmp_path))
    assert seen == [pytest.approx(PA.PHONE_USD - 0.5)]


# J: speech no word of the text covers. A tone is a voice, a soft hiss a breath
def _voice(secs, *spans):
    from whatifs import voice as V
    x = np.zeros(int(secs * V.SR), np.float32); rng = np.random.default_rng(1)
    for a, b, kind in spans:
        i, j = int(a * V.SR), int(b * V.SR)
        x[i:j] = .3 * np.sin(2 * np.pi * 180 * np.arange(j - i) / V.SR) if kind == "say" else .006 * rng.standard_normal(j - i)
    return x


SAID = [{"w": "We", "s": .1, "e": .5}, {"w": "ran", "s": .6, "e": 1.0}, {"w": "home.", "s": 4.2, "e": 4.7}]


def _heard(secs=4.8, extra=((1.3, 3.9, "say"),), words=SAID): return _voice(secs, *[(w["s"], w["e"], "say") for w in words], *extra), words


class Be:
    def __init__(self, x, words, anew=None): self.parts, self.words, self.anew, self.asked = {0: x}, {0: words}, anew, 0
    def take(self, i, u): return self.parts[i], self.words[i]
    def again(self, g, units): self.asked += 1; return self.anew and {0: self.anew}


def _unit(mark="[calmly]"):
    from types import SimpleNamespace as N
    return [N(passage=0, mark=mark, text="We ran home.", direction="")]


def _laid(be, units=None):
    from whatifs import storyvoice as SV, voice as V
    _runs, waves, words, cuts = SV._passages(be, units or _unit())
    return len(waves[0]) / V.SR, words[0], waves[0], cuts[0]


def test_speech_nobody_wrote_is_cut_out_and_the_clock_moves_with_it(monkeypatch):
    from whatifs import voice as V
    said = []; from whatifs import storyvoice as SV; monkeypatch.setattr(SV, "log", lambda m, *a, **k: said.append(m))
    secs, words, x, cuts = _laid(Be(*_heard()))
    assert secs < 2.3 and [w for w, _s, _e in words] == ["We", "ran", "home."] and abs(cuts[-1] - secs) < .02
    for _w, s, e in words: assert np.abs(x[int((s + .05) * V.SR):int((e - .05) * V.SR)]).mean() > .1      # every word lies on its own sound
    assert words[2][1] - words[1][2] <= .6 and len([m for m in said if "nobody wrote" in m]) == 1
    secs, words, _x, _c = _laid(Be(*_heard(6.3, ((1.3, 3.9, "say"), (5.0, 6.2, "say")))))      # and after the last word
    assert secs < 2.5


def _loud(x):      # seconds of the wave that sound like the voice (the breath's hiss does not)
    from whatifs import voice as V
    step = V.SR // 100; n = len(x) // step
    return float(np.sum(np.sqrt(np.mean(x[:n * step].reshape(n, step).astype(np.float64) ** 2, 1)) > .05)) / 100


def test_a_breath_and_an_ordered_laugh_stay(monkeypatch):
    words = .4 + .4 + .5
    assert _loud(_laid(Be(*_heard(4.8, ((1.3, 2.4, "say"),))), _unit("[laughs]"))[2]) == pytest.approx(words + 1.1, abs=.1)      # the ordered laugh, with long silence around it
    assert _loud(_laid(Be(*_heard(4.8, ((1.3, 2.4, "say"),))))[2]) == pytest.approx(words, abs=.1)      # the same sound nobody ordered
    breath = _laid(Be(*_heard(4.8, ((1.2, 1.9, "breath"),))))[0]; nothing = _laid(Be(*_heard(4.8, ())))[0]
    assert breath > nothing + .5


def test_before_the_first_word_too_and_a_short_sound_and_a_pause_stay():
    from whatifs import storyvoice as SV, voice as V
    words = [(w, a, b) for w, a, b in (("We", 2.1, 2.5), ("ran", 2.6, 3.0), ("home.", 3.6, 4.1))]
    x = _voice(4.2, (.2, 1.8, "say"), *[(a, b, "say") for _w, a, b in words])
    (a, b, sec), = SV.unworded(x, V.SR, words); assert a < .25 and b >= 1.75 and sec == pytest.approx(1.6, abs=.06)
    assert SV.unworded(_voice(4.2, *[(a, b, "say") for _w, a, b in words]), V.SR, words) == []      # a pause of 0.6 s and a silence before are nobody's speech
    assert SV.unworded(_voice(4.2, (3.1, 3.5, "say"), *[(a, b, "say") for _w, a, b in words]), V.SR, words) == []      # 0.4 s is under the bar


def test_a_real_word_is_never_cut_where_its_times_are_off():
    """The word "ran" sounds 0.4 s past its reported end, "home." begins 0.2 s before its reported start."""
    from whatifs import storyvoice as SV, voice as V
    words = [("We", .1, .5), ("ran", .6, 1.0), ("home.", 4.2, 4.7)]
    x = _voice(4.8, (.1, .5, "say"), (.6, 1.4, "say"), (1.6, 3.7, "say"), (4.0, 4.7, "say"))
    gone = SV.unworded(x, V.SR, words); assert len(gone) == 1 and gone[0][0] >= 1.4 and gone[0][1] <= 4.0
    assert _loud(SV.cut_out(x, V.SR, gone)[0]) == pytest.approx(.4 + .8 + .7, abs=.04)
    run_on = _voice(4.8, (.1, .5, "say"), (.6, 3.9, "say"), (4.2, 4.7, "say"))      # no stillness after the word: what may still be his stays
    (a, b, _sec), = SV.unworded(run_on, V.SR, words); assert 1.0 <= a <= 1.6 and b >= 3.9


def test_a_passage_with_three_such_places_is_spoken_once_anew_and_the_better_stays():
    words = [{"w": w, "s": s, "e": s + .4} for w, s in (("We", .1), ("ran", 1.6), ("all", 3.1), ("home.", 4.6))]
    bad = _heard(5.1, ((.6, 1.4, "say"), (2.1, 2.9, "say"), (3.6, 4.4, "say")), words)
    clean = (_voice(2.0, (.1, .5, "say"), (.6, 1.0, "say"), (1.1, 1.5, "say"), (1.6, 2.0, "say")), [{"w": w["w"], "s": .1 + .5 * k, "e": .5 + .5 * k} for k, w in enumerate(words)])
    be = Be(*bad, anew=clean); assert _laid(be)[0] < 2.1 and be.asked == 1
    two = Be(*_heard(6.3, ((1.3, 3.9, "say"), (5.0, 6.2, "say"))), anew=clean); _laid(two); assert two.asked == 0


def test_a_breath_beside_the_cut_speech_stays_whole():
    from whatifs import storyvoice as SV, voice as V
    words = [("We", .1, .5), ("ran", .6, 1.0), ("home.", 4.2, 4.7)]
    spoken = [(a, b, "say") for _w, a, b in words]
    for breath, junk in (((2.9, 3.4), (1.3, 2.5)), ((1.2, 1.7), (2.1, 3.3))):      # after the doubled speech, and before it
        gone = SV.unworded(_voice(4.8, (*junk, "say"), (*breath, "breath"), *spoken), V.SR, words)
        assert len(gone) == 1 and gone[0][0] <= junk[0] and gone[0][1] >= junk[1] and (gone[0][1] <= breath[0] or gone[0][0] >= breath[1])


def _bad_and_clean(anew=True):
    words = [{"w": w, "s": s, "e": s + .4} for w, s in (("We", .1), ("ran", 1.6), ("all", 3.1), ("home.", 4.6))]
    bad = _heard(5.1, ((.6, 1.4, "say"), (2.1, 2.9, "say"), (3.6, 4.4, "say")), words)
    clean = (_voice(2.0, (.1, .5, "say"), (.6, 1.0, "say"), (1.1, 1.5, "say"), (1.6, 2.0, "say")), [{"w": w["w"], "s": .1 + .5 * k, "e": .5 + .5 * k} for k, w in enumerate(words)])
    return Be(*bad, anew=clean if anew else None)


def test_the_second_take_is_never_paid_twice_after_a_killed_job(monkeypatch):
    killed = _bad_and_clean()
    def dies(g, units): killed.asked += 1; raise KeyboardInterrupt
    killed.again = dies
    with pytest.raises(KeyboardInterrupt): _laid(killed)
    later = _bad_and_clean(); assert _laid(later)[0] < 2.6 and later.asked == 0      # the next job cuts, and asks no second take again
    core.set_setting("VOICE_ANEW", ""); core.set_setting("TTS_RETAKES", "0"); no = _bad_and_clean(); _laid(no); assert no.asked == 0      # no re-take in the film's stop: none is asked


def test_both_are_told_in_one_line(monkeypatch):
    from whatifs import storyvoice as SV
    said = []; monkeypatch.setattr(SV, "log", lambda m, *a, **k: said.append(m))
    _laid(_bad_and_clean())      # the new take is clean: nothing is left to cut, and it is still told
    assert len(said) == 1 and "nobody wrote" in said[0] and "3 places" in said[0] and "once anew" in said[0]


def test_a_take_whose_last_word_the_seller_did_not_time_is_not_cut_and_buys_no_line_by_line(monkeypatch):
    from types import SimpleNamespace as N
    from whatifs import eleven as EL, voice as V
    units = [N(passage=0, mark="", text=t, direction="", speaker="NARRATOR", stress="") for t in ("We ran home now and then in 1912.", "All of it.")]
    asked = []
    def told(*wts): monkeypatch.setattr(EL, "speak", lambda *a, **k: (asked.append(1), (_voice(6.0, (0.0, 6.0, "say")), list(wts), False))[1])
    full = [(w, .3 * k, .3 * k + .2) for k, w in enumerate("We ran home now and then in 1912. All of it.".split())]
    be = EL.ElevenBackend({"NARRATOR": "Brian"}, episode="F|short")
    told(*full); be._take([0, 1], units); assert not be.guessed
    told(*full[:-1]); be._take([0, 1], units); assert be.guessed == {0, 1}      # its end was guessed: nothing is cut on a guess
    asked.clear(); told(full[0]); assert be.again([0, 1], units) is None and len(asked) == 1


def test_a_passage_the_seller_did_not_time_is_left_whole():
    be = Be(*_heard()); be.guessed = {0}
    assert _laid(be)[0] > 4.0


def test_a_piece_already_paid_is_cut_free_at_the_join(tmp_path, monkeypatch):
    import soundfile as sf
    from whatifs import storyvoice as SV, voice as V
    x, words = _heard(); sf.write(tmp_path / "voice0.wav", x, V.SR)
    (tmp_path / "voice0.json").write_text(json.dumps({"seconds": 4.8, "breath": True, "units": [{"line": 0, "start": .1, "end": 4.7, "words": words, "passage": 0}]}))
    monkeypatch.setattr(SV, "speak", lambda *a, **k: (_ for _ in ()).throw(AssertionError("bought again")))
    got = CF.speak({"id": "F", "title": "t", "hero_new": 1}, [{"say": "We ran home.", "who": ""}], str(tmp_path))
    w = got["clock"]["words"]; assert got["seconds"] < 2.6 and .25 <= w[2]["t0"] - w[1]["t1"] <= .65 and sf.info(str(tmp_path / "voice.wav")).duration < 2.7      # a natural pause stays between them


def test_a_shorts_voice_kept_from_before_is_cut_free_too(tmp_path, monkeypatch):
    import soundfile as sf
    from whatifs import storyvoice as SV, storyshort as ST, voice as V
    x, words = _heard(); wav = os.path.join(str(tmp_path), SV.KEPT[0]); sf.write(wav, x, V.SR)
    unit = {"i": 0, "start": .1, "end": 4.7, "words": words, "passage": 0, "beat": 0}
    (tmp_path / SV.KEPT[1]).write_text(json.dumps({"key": "k", "voice": {"timeline": {"duration": 4.8, "units": [unit]}, "seconds": 4.8, "clock": [{"beat": 1, "start": 0.0, "end": 1.2}, {"beat": 1, "start": 1.2, "end": 4.8}], "secs": [1.2, 3.6], "left_out": [], "pace": 1.0}}))
    monkeypatch.setattr(SV, "_units", lambda st: []); monkeypatch.setattr(SV, "_said_of", lambda st, kind: "k"); monkeypatch.setattr(ST, "spoken", lambda st: [{"say": "We ran home.", "tone": ""}])
    got = SV.speak({}, "S", str(tmp_path))
    w = got["timeline"]["units"][0]["words"]; assert got["seconds"] < 2.7 and w[2]["s"] - w[1]["e"] <= .65 and got["clock"][-1]["end"] == got["seconds"] and got["secs"][1] < 1.6
    assert sf.info(got["wav"]).duration == pytest.approx(got["seconds"], abs=.05) and got["own_words"]


def test_the_cut_of_unwritten_speech_takes_no_name_the_voice_already_uses():
    """K30 J once reused TAIL_S and LOUD_DB: every film's tail grew to 0.6 s and loud lines were levelled at 20 dB."""
    from whatifs import storyvoice as SV
    assert (SV.TAIL_S, SV.LOUD_DB) == (0.13, 3.0)
