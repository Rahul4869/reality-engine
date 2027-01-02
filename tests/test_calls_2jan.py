"""WHO CALLS IN A STORY CALLS IN WORDS (2 Jan 2027): a short call in the caller's own voice in the narrator's gap, and his painted mouth on it. Offline, made-up stories only; nothing is bought."""
import json, os, subprocess, types

import numpy as np, pytest, soundfile as sf
from tests import test_comicfilm as T
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401  the offline road of a comic film
from whatifs import calls as CALL, comicfilm as CF, comicwrite as CW, flowplan as FP, ownfilm as OF, paintfilm as PF, scenecut as SC, setfilm as SF, storyvoice as SV, telling as TL

R = 24000
PEOPLE = [{"name": "Mara", "sex": "she", "looks": "a grown woman in a red coat"}, {"name": "Odd", "sex": "he", "looks": "a tall ferryman"}, {"name": "Brisk", "sex": "he", "looks": "a grey dog"}, {"name": "The Crowd", "sex": ""}]
PAPER = {"want": "the ferry", "people": PEOPLE}
say = lambda *ls: [dict({"who": "", "place": "pier"}, **(l if isinstance(l, dict) else {"say": l})) for l in ls]


def tone(secs, hz=300, amp=.4): t = np.arange(int(secs * R)) / R; return amp * np.sin(2 * np.pi * hz * t)
def one(t0=2.0, secs=1.0, who="Odd", **k): return {"line": 0, "who": who, "say": "Over here!", "a": 0.0, "t0": t0, "t1": t0 + secs, "words": [["Over", t0, t0 + .4], ["here!", t0 + .45, t0 + secs]], "open": "7" * int(secs * 24 + 1), **k}
def voice_of(words, secs, calls=()):
    W = [{"w": w, "t0": a, "t1": b} for w, a, b in words]
    return {"seconds": secs, "units": [{"line": i, "who": "", "start": w["t0"], "end": w["t1"], "words": [{"w": w["w"], "s": w["t0"], "e": w["t1"]}]} for i, w in enumerate(W)],
            "clock": {"words": W, "lines": [{"first": i, "last": i, "who": ""} for i in range(len(W))], **({"calls": list(calls)} if calls else {})}}


def kept_call(wd, secs=1.0):
    os.makedirs(wd, exist_ok=True); sf.write(os.path.join(wd, "voice_calls.wav"), tone(secs, 500, .8), R)
    with open(os.path.join(wd, "voice_calls.json"), "w") as f: json.dump({"calls": [{"line": 0, "who": "Odd", "say": "Over here!", "a": 0.0, "secs": secs, "words": [["Over", 0.0, .4], ["here!", .45, secs]]}]}, f)


# ------------------------------------------------------------------ which call
HEARD = {"say": "Odd stood at the rail and called for a rope.", "call": {"who": "odd", "say": "over here"}}


def test_a_call_is_taken_from_the_line_s_own_field_and_few_are_taken():
    q = say(HEARD, "Nobody answered him.", {"say": "Mara heard it and cried out from the boat.", "call": {"who": "Mara", "say": "I am coming"}})
    assert CALL.find(q, PAPER) == [{"line": 0, "who": "Odd", "say": "over here!"}, {"line": 2, "who": "Mara", "say": "I am coming!"}]
    assert len(CALL.find(q * 3, PAPER)) == 3
    assert [CALL.words(x) for x in ("Help!", "Hold on to the rope now", "...", "Wait! Wait for me, Odd!", "Hold on, Mara, or we are lost")] == ["Help! Help!", "", "", "Wait! Wait for me!", "Hold on, Mara!"]


@pytest.mark.parametrize("lines", [
    ['Odd shouted across the water, "Over here!"'], ['"Over here!" Odd shouted.'],      # a paper written before the field: the narrator says the words himself
    [dict(HEARD, say='He shouts, "Over here!"')], ["He shouts: over here!", HEARD], [HEARD, "Over here, he called, over here."], [dict(HEARD, say="He cried for help.", call={"who": "Odd", "say": "help"})]])
def test_nobody_hears_the_same_words_twice(lines): assert CALL.find(say(*lines), PAPER) == []


@pytest.mark.parametrize("call", [{"who": "nobody we know", "say": "come back"}, "come back", {"who": "Odd"}, {"who": "Brisk", "say": "over here"}, {"who": "The Crowd", "say": "jump now"}])
def test_no_caller_no_call(call): assert CALL.find(say({"say": "Somebody calls.", "call": call}), PAPER) == [] == CALL.find(say({"say": "Odd calls.", "who": "Odd", "call": HEARD["call"]}), PAPER)


def test_the_one_who_tells_and_one_who_says_it_himself_get_no_second_voice():
    me = dict(PAPER, people=[dict(PEOPLE[1], i=True), PEOPLE[0]]); assert CALL.find(say(dict(HEARD, say="I stood at the rail and called, and I ran.")), me, "") == []
    assert CALL.find(say(HEARD, {"say": "Here, over here!", "who": "Odd"}), PAPER) == []


def test_the_small_field_goes_out_with_the_order_that_divides_the_story_and_a_broken_one_stops_nothing():
    assert CALL.ASK in TL.DIVIDE and len(CALL.ASK) < 240 and TL.DIVIDE % 1
    l = CW.read_line({"say": "He calls.", "place": "pier", "call": {"who": " Odd ", "say": "over here"}}); assert l["call"] == {"who": "Odd", "say": "over here!"}
    assert CALL.read({"who": "Odd", "words": "over here"}) == l["call"]
    for bad in ("x", {}, {"who": "Odd"}, {"who": "", "say": "a b"}, [1], None): assert "call" not in CW.read_line({"say": "He calls.", "place": "pier", "call": bad})


# ------------------------------------------------------------------ the voice
def spoken(wd, n=1):
    os.makedirs(wd, exist_ok=True); x = np.concatenate([np.concatenate([np.zeros(R // 10), tone(.8)]) for _k in range(n)]); sf.write(os.path.join(wd, "v.wav"), x, R)
    return {"wav": os.path.join(wd, "v.wav"), "seconds": len(x) / R, "timeline": {"units": [{"words": [{"w": "OVER", "s": .1 + .9 * k, "e": .5 + .9 * k}, {"w": "HERE!", "s": .55 + .9 * k, "e": .9 + .9 * k}]} for k in range(n)]}}


@pytest.fixture
def ask(monkeypatch, tmp_path):
    monkeypatch.setattr(CF, "_keep", lambda p, *a: None); monkeypatch.setattr(CF, "_fits", lambda p, n, after: 0 < n < 20); monkeypatch.setattr(SF, "_store", lambda *a: None); calls = [{"line": 0, "who": "Odd", "say": "Over here!"}]; folk = {"odd": {"name": "Odd", "sex": "he", "child": False}}
    def go(p, voice=None, pays=lambda *a: None, sub="w"):
        wd = str(tmp_path / sub); os.makedirs(wd, exist_ok=True); asked = []; CALL.speak(p, calls, folk, wd, lambda ls, to: asked.append(ls) or (voice or spoken)(os.path.join(wd, to)), pays); return asked, CALL.kept(wd)
    return go


def test_the_call_is_asked_once_shouted_by_the_caller_and_kept(ask):
    p = {"id": "E1", "calls_due": 1}; asked, (got, x, r) = ask(p); assert [(l["say"], l["who"], l["tone"]) for l in asked[0]] == [("OVER HERE!", "Odd", CALL.TONE)] and SV.TOLD[CALL.TONE] == "[shouting]" and p["calls_asked"] == 1
    assert [w for w, *_t in got[0]["words"]] == ["Over", "here!"] and got[0]["secs"] == pytest.approx(.8, abs=.06) and len(x) / r == pytest.approx(got[0]["secs"], abs=.01)
    assert ask(p)[0] == [] and ask({"id": "E2"}, sub="old")[0] == []      # kept; and a film voiced before this was live buys nothing


@pytest.mark.parametrize("how", ["refused", "no room", "month full", "killed before"])
def test_the_free_voice_calls_where_the_paid_one_does_not_and_without_it_the_film_goes_on(ask, monkeypatch, capsys, how):
    from whatifs import voice as V
    class Kokoro:
        packs = {}
        def __init__(self, blend): pass
        def synth(self, text, speed, speaker="NARRATOR"): return tone(1.0).astype(np.float32), [{"w": "Over", "s": 0.0, "e": .5}, {"w": "here!", "s": .5, "e": 1.0}]
    def no(*a): raise CF.Waits("money: the month is full")
    if how == "no room": monkeypatch.setattr(CF, "_fits", lambda *a: False)
    kw = {"voice": lambda wd: 1 / 0} if how == "refused" else {"pays": no} if how == "month full" else {}; p = lambda: {"id": "E1", "calls_due": 1, **({"calls_asked": 1} if how == "killed before" else {})}
    monkeypatch.setattr(V, "KokoroBackend", Kokoro); asked, (got, x, _r) = ask(p(), **kw); assert len(got) == 1 and np.abs(x).max() > .5 and len(asked) == (how == "refused")
    def none(blend): raise ImportError("kokoro")
    monkeypatch.setattr(V, "KokoroBackend", none); q = p(); assert ask(q, sub="b", **kw)[1] == ([], None, 0) and q["calls_done"] and "nobody calls in it" in capsys.readouterr().out


def test_its_price_stands_in_the_film_s_by_name():
    from whatifs import costguard as CG
    row = lambda most: next(x for x in CG.paid_steps("long", most=most) if x["key"] == "voice_calls"); assert 0 < row(False)["inr"] < row(True)["inr"] < 5


# ------------------------------------------------------------------ the gap
def film_voice(gap):
    x = np.concatenate([tone(1.0), np.zeros(int(gap * R)), tone(1.0)]).astype(np.float32); units = [{"line": i, "who": "", "start": a, "end": a + 1.0, "words": [{"w": w, "s": a, "e": a + 1.0}]} for i, (a, w) in enumerate(((0.0, "shouted."), (1.0 + gap, "Nobody")))]; return x, units


@pytest.mark.parametrize("gap", [.2, 2.5])
def test_the_gap_holds_the_whole_call_and_no_word_is_touched(tmp_path, gap):
    kept_call(str(tmp_path)); calls, x, r = CALL.kept(str(tmp_path)); wave, units = film_voice(gap); new, U, alone, still, (c,) = CALL.lay(wave, units, calls, x, r, [{}, {}], R, [[1, 1.0 + gap, 2.0 + gap]], [])
    assert c["t0"] == pytest.approx(1.05) and c["t1"] + .3 <= U[1]["words"][0]["s"] and len(new) >= len(wave) and (len(new) == len(wave)) == (gap == 2.5) and alone[0][1] == pytest.approx(U[1]["start"])
    s = lambda w, a: w[int((a + .02) * R):int((a + .9) * R)]; assert np.allclose(s(new, 0), s(wave, 0)) and np.allclose(s(new, U[1]["start"]), s(wave, 1.0 + gap), atol=.15) and np.abs(new[int(1.01 * R):int(c["t1"] * R)]).max() < .2
    assert set(c["open"]) != {"0"} and len(c["open"]) >= 23


def test_a_pause_inside_one_breath_is_not_torn_open(tmp_path):
    kept_call(str(tmp_path)); calls, x, r = CALL.kept(str(tmp_path)); wave, units = film_voice(.02)
    for u in units: u["take"] = "0.1"
    assert CALL.lay(wave, units, calls, x, r, [{}, {}], R)[4] == []


@pytest.mark.parametrize("most,there", [(9.0, True), (3.9, True), (3.3, False)])
def test_a_call_never_takes_a_voice_over_its_length(tmp_path, most, there):
    kept_call(str(tmp_path)); calls, x, r = CALL.kept(str(tmp_path)); wave, units = film_voice(.2); new, U, _a, _s, got = CALL.lay(wave, units, calls, x, r, [{}, {}], R, most=most)
    assert bool(got) == there and len(new) / R <= max(most, 2.2 + .01) and (there or len(new) == len(wave)) and (not there or got[0]["more"] == pytest.approx(len(new) / R - 2.2, abs=.01))
    two = [{"line": 0, "who": "Odd", "say": "Over here!"}] * 2; assert [len(CALL.room(two, 30.0, 30.0 + n)) for n in (.5, 2.0, 9.0)] == [0, 1, 2]


def test_every_voice_s_own_limit_is_asked_and_no_later_gate_lies_under_it():
    from whatifs import comiccheck as CC, filmteaser as TZ, formats as FMT, ownshort as OS, publish as PUB
    assert CF._call_most({"step": "own"}) == OS.SECONDS[1] and CF._call_most({}) == CF.length_of({})[1] == CF._call_most({"step": "voice"})
    assert OS.SECONDS[1] + TZ.LEAST_S <= TZ.TOTAL_MOST < min(FMT.PLATFORM_MAX_S, PUB.META_FILE["facebook"]["reel_sec"][1], PUB.META_FILE["instagram"]["sec"][1])      # the voice, then the way to our newest film
    assert CF.length_of({})[1] < CF.LONG_MOST_S and CF.length_of({})[1] <= CC.LENGTH_S[1] * (1 + CF.LENGTH_OFF)


def test_a_planned_reel_is_not_refused_for_the_seconds_a_call_added():
    v = voice_of([("a", 0.0, 1.0), ("b", 45.0, 46.5)], 47.0, [one(1.05, more=1.9)]); script = {"lines": say("a b c.", "And that was all.", "The end.")}; m = {"first": 0, "last": 1, **{k: "x" for k in SC.MARK_KEYS}, "end_kind": sorted(SC.MARK_ENDS)[0]}; long_ = lambda voice: [w for w in SC.mark_faults(script, voice, m) if "it lasts" in w]
    assert long_(voice_of([("a", 0.0, 1.0), ("b", 45.0, 46.5)], 47.0)) and not long_(v)


# ------------------------------------------------------------------ the sound
def test_wind_and_music_step_back_and_the_call_sounds_in_the_gap_alone(tmp_path):
    wd = str(tmp_path); kept_call(wd); v = voice_of([("shouted.", 0.0, 1.0), ("Nobody", 4.0, 5.0)], 5.0, [one(1.05)]); at = lambda n: os.path.join(wd, n); vo = np.concatenate([tone(1.0), np.zeros(3 * R), tone(1.0)]); bed = .05 * np.ones(5 * R)
    sf.write(at("bed.wav"), bed, R, subtype="FLOAT"); CALL.step_back(at("bed.wav"), v); y, _r = sf.read(at("bed.wav")); assert 20 * np.log10(y[int(1.5 * R)] / y[int(3.5 * R)]) == pytest.approx(-5, abs=.1) and y[int(.5 * R)] == pytest.approx(.05, abs=1e-4)
    sf.write(at("voice.wav"), vo, R, subtype="FLOAT"); rms = lambda x, a, b: float(np.sqrt(np.mean(x[int(a * R):int(b * R)] ** 2))); got = []
    for more in (0.0, 3.0): sf.write(at("mix.wav"), vo, R, subtype="FLOAT"); assert CALL.into(at("mix.wav"), v, wd, at("voice.wav"), more) == 1; got.append(sf.read(at("mix.wav"))[0])
    assert rms(got[0], 1.1, 2.0) > .3 * rms(vo, 0, 1) and rms(got[1], 1.1, 2.0) > 1.3 * rms(got[0], 1.1, 2.0) and .0005 < rms(got[0], 2.15, 2.4) < .6 * rms(got[0], 1.1, 2.0) and rms(got[0], 3.0, 3.9) < 1e-4      # the place answers, then it is still
    assert np.allclose(got[0][4 * R:], vo[4 * R:], atol=1e-4) and np.allclose(got[0][:R], vo[:R], atol=1e-4)
    os.remove(at("voice_calls.wav")); sf.write(at("mix.wav"), vo, R, subtype="FLOAT"); assert CALL.into(at("mix.wav"), v, wd, at("voice.wav")) == 0


def test_its_words_are_looked_for_once_and_without_a_listener_nothing_is_said(tmp_path):
    f = str(tmp_path / "film.wav"); sf.write(f, tone(5.0), R); v = voice_of([("shouted.", 0.0, 1.0)], 5.0, [one(1.05)]); heard = []
    def hears(words): return lambda path: heard.append(path) or words
    def after(words): ear = CALL.Ear(hears(words)); ear(f); return CALL.unheard(f, v, ear)
    assert after([(1.1, 1.4, "Over"), (1.5, 2.0, "here")]) == [] and len(heard) == 1
    assert len(after([(0.1, .9, "shouted")])) == 1 and len(heard) == 3 and after(None) == [] and CALL.unheard(f, v, None) == []


@pytest.mark.parametrize("heard", [True, False])
def test_a_call_nobody_hears_is_mixed_once_more_louder_and_the_film_goes_on(tmp_path, monkeypatch, capsys, heard):
    wd = str(tmp_path); kept_call(wd); sf.write(os.path.join(wd, "voice.wav"), np.concatenate([tone(1.0), np.zeros(3 * R), tone(1.0)]), R); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30", "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(wd, "silent.mp4")], check=True)
    monkeypatch.setattr(CF, "music", lambda mood, n, name: .02 * np.sin(np.arange(n) / 20)); v = voice_of([("shouted", 0.0, 1.0), ("Nobody", 4.0, 5.0)], 5.0, [one(1.05)]); asked, more, was = [], [], CALL.into
    monkeypatch.setattr(CALL, "into", lambda path, v_, wd_, voice, up=0.0, p=None: more.append(up) or was(path, v_, wd_, voice, up, p))
    def reader(path): asked.append(path); return [(.1, .9, "shouted"), (4.1, 4.9, "nobody"), *([(1.1, 1.5, "over"), (1.6, 2.0, "here")] if heard else [])] if str(path).endswith(".mp4") else []
    got = CF.sound({"id": "CALLS"}, {"rows": [], "lines": [], "plan": {"palette": ""}}, v, wd, reader=reader)
    assert more == ([0.0] if heard else [0.0, 3.0]) and len(asked) == (1 if heard else 3) and got["missed"] == [] and os.path.exists(got["path"]) and not os.path.exists(got["path"] + ".first.mp4") and ("not heard in words" in capsys.readouterr().out) != heard


# ------------------------------------------------------------------ his mouth
def mouths(v, wd, shot, t, a=0.0, b=5.0):
    f = {"_mouth": True, "_base_d": [0, 1.0], "d": [0, 1.0]}; PF._apply_mouth([types.SimpleNamespace(F=[{"f": f}])], PF._voice_data(wd, v), t, CALL.over(v, a, b, shot)); return f["d"][1]


HIS, HERS = ({"flow": {"who": [{"name": n}]}} for n in ("Odd", "Mara"))


def test_the_caller_s_painted_mouth_opens_on_his_call_over_a_silent_voice(tmp_path):
    wd = str(tmp_path); sf.write(os.path.join(wd, "voice.wav"), np.zeros(5 * R), R); v = voice_of([], 5.0, [one()])
    assert all(mouths(v, wd, HIS, t) > .5 for t in (2.05, 2.5, 2.95)) and all(mouths(v, wd, HIS, t) <= .2 for t in (1.0, 1.95, 3.05, 4.0))
    assert mouths(v, wd, HERS, 2.5) <= .2 and PF.mouth_at(PF._voice_data(wd, v), 2.5) <= .2      # by the narrator's voice alone it stayed shut: what the cold viewer saw


def test_it_does_not_move_on_the_narrator_and_his_own_lines_still_do(tmp_path):
    wd = str(tmp_path); sf.write(os.path.join(wd, "voice.wav"), tone(5.0), R); v = voice_of([("shouted.", 0.0, 1.9), ("Nobody", 3.5, 4.5)], 5.0, [one()])
    assert mouths(v, wd, HIS, 1.0) <= .2 and mouths(v, wd, HERS, 1.0) > .5 and mouths(v, wd, HERS, 2.5) <= .2      # she is no caller: as ever, and still while he calls
    v["clock"]["lines"][1]["who"] = "Odd"; assert mouths(v, wd, HIS, 4.0) > .5 and mouths(v, wd, HIS, 1.0) <= .2


def test_on_our_own_movement_his_head_alone_speaks_and_only_his_call():
    shot = {"t0": 0.0, "flow": {"who": [{"name": "Odd"}, {"name": "Mara"}]}}; script = {"painted": {"shots": [shot]}}; v = voice_of([("shouted.", 0.0, 1.9), ("Nobody", 3.5, 4.5)], 5.0, [one()]); wave = (np.concatenate([tone(1.9), np.zeros(int(1.6 * R)), tone(1.5)]).astype(np.float32), R)
    sc = OF.scene_of(script, v, 0, {"secs": 5.0}, wave); assert [w["w"] for w in sc["words"] if w["who"] == "Odd"] == ["Over", "here!"] and sc["calls"] == [["Odd", 2.0, 3.0]] and set(sc["voice"][49:71]) == {"7"} and set(sc["voice"][75:82]) == {"0"}
    eye = {"heads": [{"who": "Odd", "speaks": [[0.0, 1.9]]}, {"who": "Mara", "speaks": [[1.0, 4.4]]}], "speaks": {}}; got = CALL.heads({"k": eye, "kt": eye, "z": eye}, [{"key": "k", "scene": sc}])
    assert [h["speaks"] for h in got["k"]["heads"]] == [[[2.0, 3.0]], [[1.0, 1.95], [3.05, 4.4]]] == [h["speaks"] for h in got["kt"]["heads"]] and got["z"] is eye and got["k"]["speaks"]["odd"] == [[2.0, 3.0]]
    assert CALL.piece(got["k"], sc, lambda q: OF._from(q, 1.5, 3.5))["heads"][0]["speaks"] == [[.5, 1.5]]
    alone = OF.scene_of({"painted": {"shots": [{"t0": 2.0, "flow": shot["flow"]}]}}, v, 0, {"secs": 1.0}, wave); assert "7" in alone["voice"]      # a view that holds nothing but the call


def test_a_segment_knows_whose_picture_it_is_and_a_film_without_a_call_keeps_its_names():
    shots = [{"start": 0.0, "secs": 2.0, "t0": 0.0, "lines": [1], **HIS}, {"start": 2.0, "secs": 3.0, "t0": 2.0, "lines": [2], **HERS}]; script = {"lines": say("a b.", "c d."), "painted": {"shots": shots, "plans": [{"w": 64, "h": 36, "fps": 30, "secs": 2.0, "layers": []}, {"w": 64, "h": 36, "fps": 30, "secs": 3.0, "layers": []}]}}
    plain = PF.segments(script, voice_of([("a", 0.0, 1.0), ("c", 2.0, 3.0)], 5.0)); with_ = PF.segments(script, voice_of([("a", 0.0, 1.0), ("c", 2.0, 3.0)], 5.0, [one(1.0, .8)]))
    assert with_[0]["calls"][0]["mine"] and not any("calls" in g for g in [*plain, *with_[1:]]) and PF.segment_name(plain[0], 0) != PF.segment_name(with_[0], 0) and PF.segment_name(plain[-1], 1) == PF.segment_name(with_[-1], 1)


# ------------------------------------------------------------------ the scene order and the Shorts
def test_the_scene_order_says_who_calls_only_there():
    c = one(); assert CALL.ordered({"t0": 1.0, "t1": 4.0}, {"clock": {"calls": [c]}})["calls"].startswith("Odd calls aloud: Over here!") and CALL.ordered({"t0": 4.0, "t1": 6.0}, {"clock": {"calls": [c]}}) == {} == CALL.ordered({"t0": 1.0, "t1": 4.0}, {"clock": {}})


def test_a_short_carries_the_call_whole_and_one_cut_elsewhere_is_unchanged():
    v = voice_of([("shouted.", 0.0, 1.9), ("Nobody", 3.5, 4.5)], 5.0, [one()]); assert CALL.last(v, 1.9, 2.3, 3.5) == pytest.approx(3.25) and CALL.last(v, 4.5, 4.9, 5.0) == 4.9 and CALL.last({"clock": {}}, 1.9, 2.3, 3.5) == 2.3
    said = [{"line": 0, "who": "", "text": "shouted.", "start": 0.0, "end": .9, "words": []}]; got = CALL.captions(said, v, [(1.0, 3.3, 2.3)], .2); assert got[1]["text"] == "Over here!" and got[1]["start"] == pytest.approx(.8) and CALL.captions(said, v, [(3.4, 5.0, 1.6)]) is said


def test_the_short_s_mouth_follows_the_call_in_its_own_piece(monkeypatch):
    from whatifs import paintalive as PA, paintcut as PC
    v = voice_of([("shouted.", 0.0, 1.9), ("Nobody", 3.5, 4.5)], 5.0, [one()]); script = {"lines": say("He shouted.", "Nobody came."), "rows": [], "painted": {"shots": [{"t0": 0.0, "secs": 5.0, "lines": [1, 2], **HIS}], "plans": [{"secs": 5.0}]}}
    monkeypatch.setattr(PF, "shot_times", lambda s, vo: [(0.0, 5.0)]); monkeypatch.setattr(PC, "upright", lambda *a, **k: [{"secs": 5.0, "layers": []}]); monkeypatch.setattr(PA, "upright", lambda plans, s: plans)
    (P,) = SC.painted_cut(script, v, {"t0": 1.0, "t1": 3.4}); assert P["trim"]["calls"][0]["mine"]; (Q,) = SC.painted_cut(script, v, {"t0": 3.5, "t1": 5.0}); assert "calls" not in Q["trim"]


# ------------------------------------------------------------------ the whole road
def with_call(monkeypatch, on=True):
    old = T.script
    def made(): s = old(); s["paper"] = dict(PAPER, people=[{"name": "TOM", "sex": "he"}, *PEOPLE[:2]]); s["lines"][3].update({"call": {"who": "Odd", "say": "over here"}} if on else {}); return s
    monkeypatch.setattr(T, "script", made)


def files(fid): wd = os.path.join(CF.WORK, fid); return wd, sf.read(os.path.join(wd, "voice.wav"))[0], json.load(open(os.path.join(wd, "voice.json"), encoding="utf-8"))


def test_the_film_holds_the_call_in_its_clock_and_nowhere_in_the_narrator_s_words(road, monkeypatch):
    with_call(monkeypatch, False); a = CF.run(NOW); assert a["ok"], a; _wd, x, v = files(a["id"]); assert "calls" not in v["clock"] and "voice_calls" not in SF._rows({"id": a["id"]})
    with_call(monkeypatch); told = []; was = SV.speak; monkeypatch.setattr(SV, "speak", lambda st, ep, wd: told.append((st, wd)) or was(st, ep, wd)); b = CF.run(NOW + CF.dt.timedelta(days=9)); assert b["ok"], b; wd, y, w = files(b["id"])
    (st, _f), = [q for q in told if q[1].endswith("voice_calls")]; assert st["as_is"] and [f["id"] for f in st["figures"]] == ["Odd"] and st["figures"][0]["voice"] not in {f["voice"] for s, _w in told for f in s["figures"] if f["id"] != "Odd"}
    (c,) = w["clock"]["calls"]; words = lambda q: [z["w"] for z in q["clock"]["words"]]; assert c["who"] == "Odd" and c["say"] == "over here!" and words(w) == words(v) and w["seconds"] >= v["seconds"] and len(y) >= len(x)
    L = w["clock"]["lines"]; W = w["clock"]["words"]; assert W[L[3]["last"]]["t1"] <= c["t0"] and c["t1"] < W[L[4]["first"]]["t0"] and "voice_calls" in SF._rows({"id": b["id"]}) and not SF.THROWN.fullmatch("voice_calls")
    assert not np.abs(y[int((c["t0"] + .01) * T.RATE):int(c["t1"] * T.RATE)]).max() > .05


def test_a_film_or_an_own_short_without_room_orders_no_call_and_keeps_its_length(road, monkeypatch):
    with_call(monkeypatch); monkeypatch.setattr(CF, "_call_most", lambda p: 30.5); told = []; was = SV.speak; monkeypatch.setattr(SV, "speak", lambda st, ep, wd: told.append(wd) or was(st, ep, wd)); a = CF.run(NOW); assert a["ok"], a; _wd, _x, v = files(a["id"])
    assert "calls" not in v["clock"] and v["seconds"] <= 30.5 and not [w for w in told if w.endswith("voice_calls")]


def test_a_voice_that_loses_its_silences_keeps_the_call_s_gap(tmp_path, monkeypatch):
    v = voice_of([("a", 1.5, 2.0), ("b", 4.0, 5.0), ("c", 8.0, 9.0)], 9.0, [one(2.05)]); sf.write(str(tmp_path / "voice.wav"), np.zeros(9 * R), R); got = CF._quicker({"id": "E"}, v, str(tmp_path), 3.0); c = got["clock"]["calls"][0]; W = got["clock"]["words"]
    assert got["seconds"] < 9.0 and c["t0"] - W[0]["t1"] == pytest.approx(.05, abs=.002) and W[1]["t0"] - W[0]["t1"] == pytest.approx(2.0, abs=.002) and c["words"][0][1] == pytest.approx(c["t0"], abs=.002)


# ------------------------------------------------------------------ our own short stories
STORY = {"title": "The Rope", "people": [{"name": "Odd", "called": "a tall ferryman", "sex": "he"}], "lines": [{"who": "narrator", "say": "The rope obeys.", "seen": "a rope", "place": "pier", "hit": "obeys"}, {"who": "narrator", "say": "Odd calls for it.", "seen": "Odd at the rail", "place": "pier", "call": {"who": "Odd", "say": "over here"}}, {"who": "Odd", "say": "Too late.", "call": "x"}]}


def test_our_own_stories_are_asked_for_their_one_call_and_hand_it_on():
    from whatifs import ownshort as OWN
    assert OWN.WRITE.endswith(CALL.ASK_OWN) and OWN.WRITE_SIX.endswith(CALL.ASK_OWN) and CALL.ASK_OWN not in OWN.LAW and len(CALL.ASK_OWN) < 200
    titles = sorted((str(OWN.shelf_story(f[:-5]).get("title") or "") for f in os.listdir(OWN.SHELF) if f.endswith(".json")), key=len)[-OWN.SIX:]; topics = sum(len(f"0. TOPIC: {t}\nTHE FINISHED STORY OF TOPIC 0: \n") + 700 for t in titles)
    assert len(OWN.WRITE_SIX) + topics + 385 + 627 <= OWN.WRITE_MOST[0]      # with three lessons and the films' titles at their longest (ownshort.fill): the order the six can bring loses no letter
    a, b, c = OWN.lines_of(STORY); assert "call" not in a and "call" not in c and b["call"] == {"who": "Odd", "say": "over here!"}
    assert CALL.find([a, b, c], STORY) == [{"line": 1, "who": "Odd", "say": "over here!"}]


def test_an_own_short_shows_its_caller_and_writes_his_words(monkeypatch):
    from whatifs import ownshort as OWN
    v = voice_of([(w, n * .5, n * .5 + .4) for n, w in enumerate(["The", "rope", "obeys."])], 8.0, [one(2.0, line=0)]); got = OWN.said_of(v); assert [u["text"] for u in got][-1] == "Over here!" and got[-1]["who"] == "Odd"
    asked = []; monkeypatch.setattr(OWN, "cut", lambda *a: [{"n": n + 1, "lines": [1], "t0": n * 2.0, "t1": n * 2.0 + 2, "secs": 2.0} for n in range(OWN.SCENES[0])]); monkeypatch.setattr(OWN, "_times", lambda c: []); monkeypatch.setattr(FP, "read", lambda *a, **k: ([], [])); monkeypatch.setattr(FP, "sides", lambda g, t: g)
    def asks(ep, ask, step, role, system, prompt, most): asked.append(prompt); return {}
    monkeypatch.setattr(OWN, "_asked", asks); script = {"rows": [{"n": 1, "line": 0, "seen": "a rope"}], "lines": OWN.lines_of(STORY), "paper": STORY}; OWN.scenes_of("E", script, v, "")
    rows = [json.loads(x) for x in asked[0].splitlines() if x.startswith('{"n"')]; assert [("calls" in r) for r in rows] == [n == 1 for n in range(len(rows))] and "Over here!" in rows[1]["calls"]
    OWN.scenes_of("E", script, {**v, "clock": {k: x for k, x in v["clock"].items() if k != "calls"}}, ""); assert "calls" not in asked[1]


def test_a_whole_own_short_holds_its_call_in_sound_captions_and_movement(tmp_path, monkeypatch, setting):
    from tests.test_k92 import visit, world
    from whatifs import fakes as FK, ownshort as OWN
    was = FK._fake_own_stories
    def calls_out(prompt):
        d = json.loads(was(prompt))
        for s in d["stories"]: s["lines"][2]["call"] = {"who": "Lead", "say": "over here"}
        return json.dumps(d)
    monkeypatch.setattr(FK, "_fake_own_stories", calls_out); desk = world(tmp_path, monkeypatch, setting); desk.home = True; told = []; spoke = SV.speak; monkeypatch.setattr(SV, "speak", lambda st, ep, wd, **k: told.append((st, wd)) or spoke(st, ep, wd, **k))
    out = visit(); assert out.get("path"), out; (st, _w), = [q for q in told if q[1].endswith("voice_calls")]; assert [f["id"] for f in st["figures"]] == ["Lead"]
    wd = os.path.dirname(out["path"]); text = open(os.path.join(wd, "captions.ass"), encoding="utf-8").read().lower(); assert "over" in text and "here!" in text
    got = [c for j in desk.jobs for c in j["scene"].get("calls") or []]; assert got and all(c[0] == "Lead" for c in got)


# ------------------------------------------------------------------ the cuts fall on the spoken word (AG9): the call and the words behind it are where the cuts read them
def _story(seed):
    """A made-up voice, a call laid into it, the film's clock and its scenes (flowplan.cut by paintfilm.line_times' seconds)."""
    import random
    rnd = random.Random(seed); W = "the ferry left early and Odd stood at the rail with a lamp while rain fell on the pier".split(); units, lines, at = [], [], 0.0
    for i in range(rnd.randint(4, 8)):
        n = rnd.randint(4, 14); ws = []
        for k in range(n): d = rnd.uniform(.18, .45); ws.append({"w": rnd.choice(W) + ("." if k == n - 1 else ""), "s": round(at, 3), "e": round(at + d, 3)}); at += d + rnd.choice([.02, .05, .12])
        units.append({"line": i, "who": "", "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws, "take": f"{i}.0"}); lines.append({"say": " ".join(w["w"] for w in ws), "who": "", "place": "pier"}); at += rnd.uniform(.05, .5)
    secs = rnd.uniform(.7, 1.6); c = {"line": rnd.randrange(len(units)), "who": "Odd", "say": "Over here!", "a": 0.0, "secs": secs, "words": [["Over", 0.0, secs * .4], ["here!", secs * .45, secs]]}
    _w, got, _a, _s, (q,) = CALL.lay(np.zeros(int(at * 2000)), units, [c], tone(secs)[::12], 2000, lines, 2000); words, spans = [], []
    for u in got: spans.append({"first": len(words), "last": len(words) + len(u["words"]) - 1, "who": ""}); words += [{"w": w["w"], "t0": w["s"], "t1": w["e"]} for w in u["words"]]
    clock = {"words": words, "lines": spans, "calls": [q]}; end = max(words[-1]["t1"], q["t1"] + CALL.AFTER_S); T = PF.line_times({"lines": lines}, {"clock": clock, "seconds": end})
    return lines, units, {"clock": clock, "units": got, "seconds": end}, q, FP.cut([{"line": i, **l} for i, l in enumerate(lines)], T, clock), c["line"]


def test_no_painting_is_cut_inside_a_call_and_every_later_word_moved_with_the_cuts(monkeypatch):
    from whatifs import paintalive as PA, recipes as RC
    monkeypatch.setattr(PA, "own_only", lambda *a: True); torn = starts = 0; most = 60
    for seed in range(most):
        lines, was, v, q, scenes, at = _story(seed); W = v["clock"]["words"]; old = [w for u in was for w in u["words"]]; n = v["clock"]["lines"][at]["last"] + 1
        assert all(w["t0"] == o["s"] for w, o in zip(W[:n], old)) and all(w["t0"] - o["s"] == pytest.approx(q["more"], abs=.002) for w, o in zip(W[n:], old[n:])) and not any(w["t0"] < q["t1"] and w["t1"] > q["t0"] for w in W)
        assert not any(q["t0"] - .02 < s["t0"] < q["t1"] for s in scenes) and {s["t0"] for s in scenes[1:]} <= {w["t0"] for w in W}      # a new painting comes before the call or on the narrator's next word
        s = next(s for s in scenes if s["t0"] <= q["t0"] < s["t1"]); shot = {"t0": s["t0"], "lines": s["lines"], "flow": {"who": [{"name": "Odd"}]}}; sc = OF.scene_of({"lines": lines, "painted": {"shots": [shot]}}, v, 0, {"secs": s["secs"]})
        eye = CALL.heads({"k": {"heads": [{"who": "Odd", "at": [.5, .4], "r": .07, "mouth": None, "speaks": []}], "speaks": {}}}, [{"key": "k", "scene": sc}])["k"]; a, b = sc["calls"][0][1:]
        cuts = [h["at"] for h in RC.plan({**sc, "scene": f"s{seed}", "secs": s["secs"], "pic": "a.png"}, eye)["shots"][1:]]; torn += any(a + .05 < t < b - .02 for t in cuts); starts += any(abs(t - a) <= .1 for t in cuts)
    assert torn <= most * .05 and starts > most * .3, (torn, starts)      # a shot inside a painting changes as the call begins, hardly ever in the middle of it
