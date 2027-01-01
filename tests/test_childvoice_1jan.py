"""1 Jan 2027: A CHILD SOUNDS LIKE A CHILD. The seller has no child's voice; a person of nine spoke with a grown one. Measured here on tones with a throat of their own, through the film's own road (comicfilm.speak)."""
import json, os
import numpy as np
import pytest
import soundfile as sf
from whatifs import comiccheck as CC, comicfilm as CF, core, setfilm as SF, storyvoice as SV, voice as V, worse as WS

SR = V.SR


def spoken(hz, sec, sr=SR):
    """A voiced tone: a pulse train of hz through two formants, with soft ends."""
    n = int(sec * sr); t = np.arange(n) / sr; x = np.zeros(n)
    for k in range(1, int(7000 / hz)):
        f = k * hz; x += (1 / k) * (1 / (1 + ((f - 700) / 250) ** 2) + 0.6 / (1 + ((f - 1900) / 300) ** 2) + 0.05) * np.sin(2 * np.pi * f * t)
    e = np.minimum(1, np.minimum(t, t[::-1]) / 0.02); x = x * e; return (0.3 * x / np.abs(x).max()).astype(np.float32)


@pytest.fixture
def sold(monkeypatch, tmp_path, setting):
    """The seller's stand-in: each speaker at his own pitch (HZ), 0.6 s a word; the film's road without money or store. Returns (HZ, what was bought)."""
    from whatifs import eleven as EL
    setting("VOICE_CHILD_OWN", "")      # these tests are of the voice made younger: no child's voice of the seller's own
    hz, bought = {}, []
    class Stub:
        engine, seed = "eleven", 0      # the seller's seed: storyvoice.speak moves it on for a take made anew (1 Jan 2027)
        def __init__(self, voices, episode=None, take=False, model=None):
            self.spk = dict(voices); self.parts, self.align, self.notes, self.stats, self.figures, self.whole = {}, {}, [], {}, set(), False
        def prime(self, units):
            for i, u in enumerate(units):
                bought.append((u.speaker, self.spk.get(u.speaker))); n = len(u.text.split())
                self.parts[i] = np.concatenate([np.zeros(int(0.05 * SR), np.float32), spoken(hz.get(u.speaker, 120.0), 0.6 * n), np.zeros(int(0.12 * SR), np.float32)])
        def take(self, i, u): return self.parts[i].copy(), [{"w": w, "s": 0.05 + k * 0.6, "e": 0.05 + (k + 1) * 0.6} for k, w in enumerate(u.text.split())]
    monkeypatch.setattr(EL, "ElevenBackend", Stub); monkeypatch.setattr(EL, "wanted", lambda short=False: True); monkeypatch.setattr(SF, "_clock", lambda m: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    for n in ("_pays", "_sent", "_back_in"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    return hz, bought


def film(tmp_path, lines, people, paper=None, p=None):
    p = p if p is not None else {"id": "SC_KID", "title": "T", "flags": {}}; wd = str(tmp_path / "wd"); os.makedirs(wd, exist_ok=True)
    v = CF.speak(p, lines, wd, people, paper=paper); x, r = sf.read(os.path.join(wd, "voice.wav"), dtype="float32")
    return p, [(u["who"], SV.voice_hz(x[int(u["start"] * r):int(u["end"] * r)], r)[0] if hasattr(SV, "voice_hz") else _hz(x[int(u["start"] * r):int(u["end"] * r)], r)) for u in v["units"]]


def _hz(x, r):      # a second way to read a pitch, so that the code is not judged by itself
    x = np.asarray(x, float); m = len(x) // 2; w = x[m - 2048:m + 2048] * np.hanning(4096); a = np.fft.irfft(np.abs(np.fft.rfft(w, 8192)) ** 2); lo, hi = r // 600, r // 75; return r / (lo + int(np.argmax(a[lo:hi])))


SAID = [{"who": "", "say": "Nobody told her anything at all", "tone": ""}, {"who": "Pip", "say": "I want to see the sea today", "tone": "calm"}]


@pytest.mark.parametrize("girl", [{"look": "a 9-year-old with two plaits", "voice": "SHE", "sex": "she"}, {"child": True, "voice": "SHE", "sex": "she"}, {"age": 9, "voice": "WOMAN", "sex": "she"}, {"child": True, "voice": "HE", "sex": "he"}, {"voice": "CHILD"}])
def test_a_paper_with_a_child_of_nine_never_speaks_with_an_untouched_grown_voice(sold, tmp_path, girl):
    hz, _b = sold; hz.update(Pip=200.0, NARRATOR=120.0)
    _p, got = film(tmp_path, SAID, [dict({"name": "Mum", "voice": "WOMAN", "sex": "she"}), dict(girl, name="Pip")])
    assert 240 <= got[1][1] <= 312, got      # a child's height
    assert abs(got[0][1] - 120) < 4, got      # the narrator is left as he is


def test_a_grown_woman_keeps_her_own_voice(sold, tmp_path):
    hz, _b = sold; hz["Pip"] = 200.0
    p, got = film(tmp_path, SAID, [{"name": "Pip", "voice": "SHE", "sex": "she", "look": "a tall woman, 31 years old"}])
    assert abs(got[1][1] - 200) < 5 and not p.get("lift"), got


def test_a_voice_that_is_high_already_is_pushed_no_further_and_a_low_one_reaches_the_band():
    assert SV.lift_of(9, 200.0) == (1.13, 1.3)      # the pair chosen by ear, for nine years
    t, p = SV.lift_of(9, 290.0); assert 290 * p <= 311 and t > 1.1      # only the throat
    assert SV.lift_of(9, 400.0)[1] == 1.0
    t, p = SV.lift_of(9, 170.0); assert p > 1.4 and 170 * p >= 239
    assert SV.lift_of(9, 90.0)[1] == SV.CHILD_PITCH_MOST      # never a toy


def test_a_smaller_child_gets_more_of_it_and_a_bigger_one_less_step_by_step():
    got = [SV.lift_of(y, 205.0) for y in (5, 7, 9, 11, 13, 15, 17)]; assert got == sorted(got, reverse=True) and len(set(got)) == 7, got
    assert got[0] == pytest.approx((1.1625, 1.375), abs=0.002) and got[4] == pytest.approx((1.078, 1.18), abs=0.002) and SV.lift_of(3, 205.0) == got[0]
    assert 130 * SV.lift_of(15, 130.0)[1] < 165 and 180 * SV.lift_of(15, 169.0)[1] < 205 and 169 * SV.lift_of(13, 169.0)[1] < 192 and 240 * SV.lift_of(13, 240.0)[1] < 261      # a teen stays a teen
    age = lambda q, **k: SV.ages_of(CF._story([{"who": k.get("who", "Kay"), "say": "No"}], [dict(q, name="Kay")], paper=k.get("paper")))
    assert age({"age": "15"}) == {"Kay": 15} and age({"look": "a 5-year-old"}) == {"Kay": 5} and age({"child": True}) == {"Kay": 9} and age({"child": True, "age": 6}) == {"Kay": 6} and age({"age": 40}) == {}
    assert age({}, who="hero", paper={"hero_kind": {"age": "teen", "sex": "him"}}) == {"hero": 15}


def test_the_two_measures_are_cells(setting):
    setting("VOICE_CHILD_THROAT", "1.3"); setting("VOICE_CHILD_PITCH", "1.5"); assert SV.lift_of(9, 180.0) == (1.3, 1.45)
    setting("VOICE_CHILD_PITCH", "9"); assert SV.lift_of(9, 0)[1] == SV.CHILD_PITCH_MOST
    setting("STORY_AGES_ON", "FALSE"); x = spoken(200, 1.0); assert SV.age_track(x, SR, [{"speaker": "Pip", "start": 0, "end": 1.0}], {}, lifts={"Pip": [1.2, 1.4]}) is x


def _second_formant(v, hz):
    """Where the throat's second formant lies, read from the heights of the voice's own harmonics: a plain middle of a band follows the harmonics that fall into it, not the throat (even a tone played 13 % faster moved it by 6 %)."""
    v = v[SR // 4:-SR // 4]; n = len(v); s = np.abs(np.fft.rfft(v * np.hanning(n))); k = np.arange(1, int(5000 / hz))
    high = np.array([s[int((j - .3) * hz * n / SR):int((j + .3) * hz * n / SR)].max() for j in k]) * k; g = np.arange(1300, 3200, 5.0); e = np.exp(np.interp(g, k * hz, np.log(high))); m = e > e.max() * .5; return float((g[m] * e[m]).sum() / e[m].sum())


def test_the_throat_is_shorter_too_not_the_pitch_alone():
    """Over three voices: the throat's formant goes up by more than 8 %, and by more than it does where the pitch alone is raised as far."""
    hers, pitch = [], []
    for hz in (140, 170, 200):
        x = spoken(hz, 1.5); was = _second_formant(x, hz); y = SV._filter_piece(x, SR, SV.younger(1.13, 1.3, SR), align=True); assert abs(_hz(y, SR) - 1.3 * hz) < 6, hz
        hers.append(_second_formant(y, 1.3 * hz) / was); pitch.append(_second_formant(SV._filter_piece(x, SR, SV.younger(1.0, 1.3, SR), align=True), 1.3 * hz) / was)
    assert np.mean(hers) > 1.08 and np.mean(hers) > np.mean(pitch) + .03, (hers, pitch)


def test_no_word_moves_by_more_than_ten_milliseconds_and_the_length_stays():
    x = np.zeros(int(2.4 * SR), np.float32); at = (0.3, 1.0, 1.7)
    for a in at: b = spoken(200, 0.4); x[int(a * SR):int(a * SR) + len(b)] = b
    rows = [{"speaker": "Pip", "start": 0.3, "end": 2.1, "words": [{"w": "x", "s": a, "e": a + 0.4} for a in at]}]; y = SV.age_track(x, SR, rows, {}, lifts={"Pip": [1.13, 1.3]}, ages={"Pip": 9})
    assert len(y) == len(x) and not np.array_equal(x, y)
    def middle(v, a): s = np.abs(v[int((a - 0.15) * SR):int((a + 0.55) * SR)]) ** 2; return float((np.arange(len(s)) * s).sum() / s.sum() / SR)      # where the word's weight lies
    for a in at: assert abs(middle(x, a) - middle(y, a)) <= 0.010, a


def test_one_pair_for_the_whole_film_though_a_later_piece_is_shouted(sold, tmp_path, monkeypatch):
    hz, _b = sold; hz["Pip"] = 200.0; monkeypatch.setattr(CF, "pieces", lambda lines, *a: [[0], [1]])
    said = [{"who": "Pip", "say": "I want to see the sea today", "tone": "calm"}, {"who": "Pip", "say": "Come back here right now please", "tone": "quick"}]; was = SV.speak
    def speak(st, ep, wd):
        v = was(st, ep, wd); hz["Pip"] = 300.0; return v      # the second piece is cried out, far higher
    monkeypatch.setattr(SV, "speak", speak); p, got = film(tmp_path, said, [{"name": "Pip", "child": True}])
    (t, h), = p["lift"].values(); assert abs(got[0][1] / 200 - h) < 0.03 and abs(got[1][1] / 300 - h) < 0.03, (p["lift"], got)
    assert CF._story(said, [{"name": "Pip", "child": True}], lift=p["lift"])["lift"] == p["lift"]      # a second take of a line gets it too


def test_a_shouted_line_alone_is_measured_by_its_sellers_voice():
    x = spoken(330, 1.5); rows = [{"speaker": "Pip", "start": 0, "end": 1.5, "direction": "quick"}]
    assert SV.lifts_of(x, SR, rows, {"Pip": 9}, sold={"Pip": "Jade"})["Pip"][1] == 1.3 and SV.lifts_of(x, SR, rows, {"Pip": 9}, sold={"Pip": "Nobody"})["Pip"][1] == 1.0


def test_without_the_filter_a_child_is_still_no_grown_voice(monkeypatch):
    monkeypatch.setattr(SV, "has_rubberband", lambda: False); monkeypatch.setattr(SV, "_NO_RB_LOGGED", False); x = spoken(200, 1.5)
    y = SV.age_track(x, SR, [{"speaker": "Pip", "start": 0, "end": 1.5}], {}, lifts={"Pip": [1.13, 1.3]}); assert len(y) == len(x) and 232 < _hz(y, SR) < 252


def test_two_children_get_two_voices_and_both_are_made_younger():
    people = [{"name": "Mum", "voice": "WOMAN", "sex": "she"}, {"name": "Pip", "child": True, "sex": "she"}, {"name": "Tom", "child": True, "sex": "he", "voice": "HE"}]; who = ["Mum", "Pip", "Tom"]
    got = CF.cast_voices(who, people); assert got["Pip"] == "CHILD" and got["Tom"] not in ("CHILD", "WOMAN") and CF.KINDS[got["Tom"]] == "she", got
    assert SV.ages_of(CF._story([{"who": w, "say": "No"} for w in who], people)) == {"Pip": 9, "Tom": 9}


@pytest.mark.parametrize("q,age", [({"look": "nine years old, a red coat"}, "child"), ({"look": "a 15-year-old"}, "teen"), ({"look": "aged 68"}, "grown"), ({"age": 12}, "child"), ({"age": "30"}, "grown"), ({"look": "a child's drawing on his shirt"}, ""), ({}, "")])
def test_an_age_is_read_from_years_never_from_a_word(q, age): assert CF.said_age(q) == age


def test_the_look_at_the_finished_film_asks_for_the_voices_and_its_answer_holds_nothing(tmp_path):
    from whatifs import voicefit as VFT
    low = CC.WATCH_Q.lower(); assert "child who sounds grown" in low and "two voices" in low and "broken" in low
    said = {"broken": [], "misfit": [], "voices": [{"second": 12, "who": "the small girl", "is": "like a grown woman", "should": "like a girl"}, {"second": 999, "is": "odd"}, {"who": "nobody"}]}
    assert CC.read_look(said, "second", 60) == [] and VFT.read(said, 60) == ["at 12 s the small girl sounds like a grown woman, should sound like a girl"]
    VFT.note("SC9", said, 60); p = {"id": "SC9"}; WS.take(p); assert "small girl" in p["worse_notes"]["voice_fit"][0] and "SC9" not in VFT.HEARD
    assert any("voice:" in r["lesson"] for r in core.store().rows("Lessons"))
    VFT.note("SC9", {"broken": []}, 60); p = {"id": "SC9"}; WS.take(p); assert p["worse_notes"] == {"unjudged": ["whether each voice fits its person"]}      # no answer is no yes
    VFT.note("SC9", dict(said, voices=[]), 60); p = {"id": "SC9"}; WS.take(p); assert "worse_notes" not in p and {"voice_fit"} <= set(WS.SAY)


def test_nobody_is_taken_for_a_child_whose_age_stands_nowhere():
    people = [{"name": "Mum", "voice": "SHE", "sex": "she"}, {"name": "Pip", "voice": "WOMAN", "sex": "she", "look": "small, a red coat, her daughter's bag"}]
    assert SV.ages_of(CF._story([{"who": w, "say": "No"} for w in ("Mum", "Pip", "Zed")], people)) == {}


def test_a_calm_line_outside_the_band_is_lifted_once_more_and_a_cried_one_is_left_as_acted():
    def line(hz, tone="calm", pair=(1.13, 1.3)):
        x, notes = spoken(hz, 1.5), []; row = {"speaker": "Pip", "start": 0, "end": 1.5, "direction": tone}
        return SV.voice_hz(SV.age_track(x, SR, [row], {}, lifts={"Pip": list(pair)}, ages={"Pip": 9}, notes=notes), SR)[0], notes
    hz, notes = line(285); assert 318 <= hz <= 336 and not notes, hz      # 370 after the first lift
    hz, notes = line(165); assert 226 <= hz <= 236 and not notes, hz      # 215 after the first
    hz, notes = line(285, "surprised"); assert hz > 358 and not notes, hz
    hz, notes = line(420); assert hz > 400 and "420" in notes[0] or "41" in notes[0] or "42" in notes[0], (hz, notes)      # no pitch is taken down under the take's own: kept and noted
    hz, notes = line(200); assert 255 < hz < 265 and not notes, hz


# ---- who tells the story: a woman's story is told by a woman's voice, from its first piece to its last
def idea(teller=None, **more):
    core.store().append("Stories", [{"id": "CI-T", "kind": CF.IDEA, "title": "T", "json": json.dumps(dict({"title": "T", "told": "a story"}, **({"teller": teller} if teller is not None else {}), **more))}])


@pytest.mark.parametrize("teller,voice", [("she", "Florence"), ({"sex": "she", "age": 29}, "Elara"), ({"sex": "she", "age": 71}, "Alicia"), ("he", "Darian"), ({"sex": "he", "age": 57}, "Sawyer"), ({"voice": "Alicia"}, "Alicia"), (None, "Darian"), ("nobody knows", "Darian")])
def test_the_ideas_own_word_says_who_tells_the_film(sold, tmp_path, teller, voice):
    _hz_, bought = sold; idea(teller); p = {"id": "SC_T", "title": "T", "flags": {}, "idea": "CI-T"}
    film(tmp_path, [{"who": "", "say": "It was a day like any other day", "tone": ""}, {"who": "Ann", "say": "Close the door", "tone": ""}], [{"name": "Ann", "voice": "WOMAN", "sex": "she"}], p=p)
    said = dict(bought); assert said["NARRATOR"] == voice and p["narrator"] == voice and said["Ann"] != voice, bought      # nobody in the film sounds like its teller


def test_without_the_ideas_word_the_papers_i_says_it_and_nobody_else():
    she = {"people": [{"name": "Ann", "sex": "she", "i": True}, {"name": "Bo", "sex": "he"}]}; assert CF.narrator({}, she) == "Florence"
    assert CF.narrator({}, {"people": [dict(q, i=True) for q in she["people"]]}) == "Darian" and CF.narrator({}, {"people": [{"name": "Ann", "sex": "she"}]}) == "Darian"      # two, or nobody marked: the narrator as always
    idea("he"); assert CF.narrator({"idea": "CI-T"}, she) == "Darian"      # the idea's word goes first


def test_the_teller_stays_through_the_film_and_a_film_half_spoken_keeps_its_own(sold, tmp_path, monkeypatch):
    from whatifs import eleven as EL
    _h, bought = sold; idea("she"); monkeypatch.setattr(CF, "pieces", lambda lines, *a: [[i] for i in range(len(lines))]); p = {"id": "SC_T", "title": "T", "flags": {}, "idea": "CI-T"}
    said = [{"who": "", "say": "It was a day like any other", "tone": ""}, {"who": "", "say": "Then the bell rang twice", "tone": ""}]; film(tmp_path, said, [], p=p); assert {v for _w, v in bought} == {"Florence"}
    assert EL.short_voice() == "Darian"      # the next film is told as always
    os.remove(tmp_path / "wd" / "voice1.json"); bought.clear(); p.pop("narrator"); film(tmp_path, said, [], p=p); assert {v for _w, v in bought} == {"Darian"}      # its first piece stands from before this rule: no change of voice in its middle


def test_a_refused_teller_who_is_a_woman_is_replaced_by_a_woman():
    from whatifs import eleven as EL
    with EL.told_by("Florence"): assert EL.stand_in(["Florence"], short=True) == "Alicia" and EL.stand_in(["Florence", "Alicia"], short=True) == "Elara" and EL.stand_in(["Wyatt"], short="figure") != "Florence"
    assert EL.stand_in(["Darian"], short=True) == "Sawyer"


def test_who_tells_it_is_never_told_to_a_writer():
    idea("she"); d = CF.told_of({"idea": "CI-T"}); assert d.get("told") == "a story" and "teller" not in json.dumps(d)


# ---- a child's shout, two voices that are mixed up, and a child's short lines
def _db(x): return 20 * float(np.log10(np.sqrt(np.mean(np.asarray(x, float) ** 2)) + 1e-12))


def test_a_childs_shout_lies_at_most_four_db_over_its_own_speech_and_cuts_less():
    def said(loud, tone="shouting", age=9):
        x = np.concatenate([spoken(200, 1.5), np.zeros(int(0.5 * SR), np.float32), loud * spoken(230, 1.5)]); rows = [{"speaker": "Pip", "start": 0, "end": 1.5, "direction": "calm"}, {"speaker": "Pip", "start": 2.0, "end": 3.5, "direction": tone}]
        y = SV.age_track(x, SR, rows, {}, lifts={"Pip": [1.13, 1.3]}, ages={"Pip": age}); cut = lambda v: (v[int(0.3 * SR):int(1.2 * SR)], v[int(2.3 * SR):int(3.2 * SR)]); a, b = cut(y); return _db(b) - _db(a), b
    over, shout = said(3.0); assert 3.0 <= over <= 4.5, over      # it was 9.5 dB over
    over, _s = said(1.3); assert 1.6 <= over <= 3.0, over      # what lies under the lid is not touched
    assert said(3.0, age=15)[0] > 8      # a teen shouts as acted
    def edge(v): s = np.abs(np.fft.rfft(v)) ** 2; f = np.fft.rfftfreq(len(v), 1 / SR); return 10 * np.log10(s[(f > 3000) & (f < 5000)].sum() / s[(f > 200) & (f < 2000)].sum())
    assert -4.0 < edge(shout) - edge(said(3.0, "calm")[1]) < -1.0


def test_a_piece_in_which_a_child_only_shouts_has_its_lid_too():
    x = np.concatenate([spoken(230, 1.0), 3.0 * spoken(230, 1.0)[: int(0.5 * SR)], spoken(230, 1.0)]); x[int(1.5 * SR) - 400:int(1.5 * SR)] *= np.linspace(1, 0, 400)
    y = SV.age_track(x, SR, [{"speaker": "Pip", "start": 0, "end": 2.5, "direction": "shouting"}], {}, lifts={"Pip": [1.13, 1.3]}, ages={"Pip": 9}); peak = lambda v: _db(v[int(1.1 * SR):int(1.4 * SR)]) - _db(v[int(0.2 * SR):int(0.8 * SR)])
    assert peak(x) > 9 and peak(y) < peak(x) - 2, (peak(x), peak(y))


@pytest.mark.parametrize("people,who", [([{"name": "Bo", "voice": "HE", "sex": "he"}, {"name": "Gus", "voice": "BIGMAN", "sex": "he"}], ["Bo", "Gus"]), ([{"name": "Gus", "voice": "BIGMAN", "sex": "he"}, {"name": "Bo", "voice": "HE", "sex": "he"}], ["Gus", "Bo"]), ([{"name": "A", "voice": v, "sex": "he"} | {"name": n} for n, v in zip("ABCD", ("MAN", "BIGMAN", "MAN2", "HE"))], list("ABCD"))])
def test_two_voices_that_are_mixed_up_never_answer_each_other(people, who):
    from whatifs import storysound as SS
    got = CF.cast_voices(who, people); names = [{**SS.CAST, **CF.CAST_MORE}[v] for v in got.values()]
    assert not {"Sawyer", "Lawrence"} <= set(names) and len(set(names)) == len(who) and all(CF.KINDS[v] == "he" for v in got.values()), names


def test_the_storyteller_keeps_a_childs_lines_short_and_hears_of_it_only_then():
    from whatifs import comicwrite as CW
    assert "eight words" in CW.child_speaks({}, {"people": [{"name": "Pip", "age": 9}]}) and "eight words" in CW.child_speaks({"told": "A boy finds a door."}, {}) and "eight words" in CW.child_speaks({}, {"people": [{"name": "Pip", "child": True}]})
    assert CW.child_speaks({"told": "A man of thirty finds a door."}, {"people": [{"name": "Bo", "age": 30}]}) == ""


# ---------------------------------------------------------------- a girl's own voice out of the seller's library, and what happens on the day it is gone
GIRL = [{"name": "Mum", "voice": "WOMAN", "sex": "she"}, {"name": "Pip", "age": 9, "voice": "SHE", "sex": "she"}]


@pytest.fixture
def seller(monkeypatch, tmp_path, setting):
    """The film's road down to the seller's door: (every voice asked, {voice id: what the seller answers instead of speaking}, the cards to him)."""
    from whatifs import eleven as EL
    monkeypatch.setenv("FAL_KEY", "dummy-offline"); [setting(k, "20000") for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR")]; setting("VOICE_CHILD_OWN", "Gigi"); setting("TTS_CACHE_ON", "FALSE"); asked, says, cards = [], {}, []; real = EL._fake
    def fake(mid, args):
        if "/tts/" not in mid: return real(mid, args)
        asked.append(args["voice"])
        if args["voice"] in says: raise RuntimeError(says[args["voice"]])
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake); monkeypatch.setattr(EL, "voice_card", lambda *a, **k: cards.append(a)); monkeypatch.setattr(EL.time, "sleep", lambda s: None) if hasattr(EL, "time") else None
    monkeypatch.setattr(SF, "_clock", lambda m: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    for n in ("_pays", "_sent", "_back_in"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(CF, "pieces", lambda lines, *a: [[i] for i in range(len(lines))]); EL._GONE.clear()
    return asked, says, cards


def girls_film(tmp_path, p=None, people=GIRL):
    p = p if p is not None else {"id": "SC_KID", "title": "T", "flags": {}}; wd = str(tmp_path / "wd"); os.makedirs(wd, exist_ok=True)
    CF.speak(p, [dict(SAID[1]), dict(SAID[0]), dict(SAID[1], say="You told me we would go there")], wd, people); return p


def test_a_girl_speaks_with_her_own_voice_and_it_is_not_bent(seller, tmp_path):
    from whatifs import eleven as EL
    asked, _s, _c = seller; p = girls_film(tmp_path); assert asked == [EL.KIDS["Gigi"][0], EL._voice_id("Darian"), EL.KIDS["Gigi"][0]] and not p.get("lift") and p["kid"] == {"PIP": "Gigi"}


@pytest.mark.parametrize("why", ["fal failed 404: voice not found", "fal failed 422: {\"detail\": [{\"loc\": [\"body\", \"voice\"], \"msg\": \"unknown\"}]}", "fal failed 400: voice_id does not exist", "fal failed 403: no access", "500 server error"])
def test_the_day_her_voice_is_gone_the_bent_one_speaks_without_a_stop_or_a_card(seller, tmp_path, why):
    from whatifs import eleven as EL, filmmodels as FMD
    asked, says, cards = seller; says[EL.KIDS["Gigi"][0]] = why; jade = EL._voice_id("Jade"); p = girls_film(tmp_path)
    assert [v for v in asked if v not in (EL.KIDS["Gigi"][0], EL._voice_id("Darian"))] == [jade, jade] and not cards      # each line bought once
    assert asked[asked.index(jade) + 1:].count(EL.KIDS["Gigi"][0]) == 0 and p["kid"] == {"PIP": "Jade"} and p["lift"]["Pip"][1] > 1      # it is asked no more in this film, and the grown voice is made younger
    assert not core.S("SHORT_VOICE_OUT") and not p.get("voice_gone") and not FMD._voices_out() and "Gigi" in json.dumps(p)      # no wait, no word against the model; the film's record names it


def test_a_girl_who_lost_her_voice_keeps_the_second_to_the_films_end(seller, tmp_path):
    from whatifs import eleven as EL
    asked, _s, _c = seller; p = girls_film(tmp_path, {"id": "SC_KID", "title": "T", "flags": {}, "kid": {"PIP": "Jade"}}); assert EL.KIDS["Gigi"][0] not in asked and p["lift"]["Pip"][1] > 1


def test_when_the_seller_answers_nobody_the_film_waits_as_always(seller, tmp_path):
    from whatifs import eleven as EL
    _a, says, _c = seller; says.update({EL.KIDS["Gigi"][0]: "500 server error", EL._voice_id("Jade"): "500 server error"}); p = {"id": "SC_KID", "title": "T", "flags": {}}
    with pytest.raises(CF.Waits): girls_film(tmp_path, p)
    assert not p.get("kid")      # the next job asks for her own voice again


@pytest.mark.parametrize("who", [dict(GIRL[1], sex="he"), dict(GIRL[1], age=15), dict(GIRL[1], age=30), {k: v for k, v in GIRL[1].items() if k != "sex"}])
def test_only_a_girl_under_13_gets_it(seller, tmp_path, who):
    from whatifs import eleven as EL
    asked, _s, _c = seller; girls_film(tmp_path, people=[GIRL[0], who]); assert EL.KIDS["Gigi"][0] not in asked


def test_an_empty_cell_is_the_grown_voice_made_younger(seller, tmp_path, setting):
    from whatifs import eleven as EL
    setting("VOICE_CHILD_OWN", ""); asked, _s, _c = seller; p = girls_film(tmp_path); assert EL.KIDS["Gigi"][0] not in asked and p["lift"]["Pip"][1] > 1


def test_every_childs_voice_has_a_lasting_one_behind_it():
    from whatifs import eleven as EL
    for name in EL.KIDS:      # one child's voice may stand behind another (Gigi behind Lola); every line of them ends in a lasting one
        seen = [name]
        while seen[-1] in EL.KIDS: assert seen[-1] not in EL.LASTING and len(seen) <= len(EL.KIDS); seen.append(EL.KIDS[seen[-1]][1])
        assert seen[-1] in EL.LASTING, seen
    assert EL.KIDS and core.DEFAULTS["VOICE_CHILD_OWN"][0] in ("", *EL.KIDS)


def test_a_shouted_line_finds_its_sellers_voice_though_the_speakers_come_in_capitals():
    x = spoken(430.0, .9); got = SV.lifts_of(x, SR, [{"speaker": "Pip", "start": 0, "end": .9, "direction": "shout"}], {"Pip": 9}, [{"direction": "shout"}], None, {"PIP": "Jade"}); assert got["Pip"] == list(SV.lift_of(9, SV.VOICE_HZ["Jade"]))


# ---------------------------------------------------------------- the winner of the hearing of 1 Jan 2027 is the one in use; Gigi, then the bent voice, stand behind her
LOLA, GIGI = "mHX7OoPk2G45VMAuinIt", "n7Wi4g1bhpw4Bs8HK5ph"


def test_a_girl_of_nine_is_asked_from_the_seller_with_lolas_id(seller, tmp_path, setting):
    asked, _s, cards = seller; setting("VOICE_CHILD_OWN", core.DEFAULTS["VOICE_CHILD_OWN"][0]); p = girls_film(tmp_path)
    assert [v for v in asked if v in (LOLA, GIGI)] == [LOLA, LOLA] and p["kid"] == {"PIP": "Lola"} and not p.get("lift") and not cards


@pytest.mark.parametrize("gone", [(LOLA,), (LOLA, GIGI)])
def test_behind_lola_stands_gigi_and_behind_her_the_bent_voice_never_silence(seller, tmp_path, setting, gone):
    from whatifs import eleven as EL
    asked, says, cards = seller; setting("VOICE_CHILD_OWN", core.DEFAULTS["VOICE_CHILD_OWN"][0]); says.update({v: "fal failed 404: voice not found" for v in gone}); p = girls_film(tmp_path); jade = EL._voice_id("Jade")
    assert asked.count(LOLA) == 1 and asked.count(GIGI) == (1 if GIGI in gone else 2) and asked.count(jade) == (2 if GIGI in gone else 0) and not cards      # who is gone is asked once in a film
    assert p["kid"] == {"PIP": "Jade" if GIGI in gone else "Gigi"} and bool(p.get("lift")) == (GIGI in gone)      # only the grown voice is bent


def test_in_one_job_a_line_goes_straight_to_the_last_one_who_speaks(seller):
    from whatifs import eleven as EL
    EL._gone(["Lola"], "Gigi"); EL._gone(["Gigi"], "Jade"); assert EL.spoken("Lola") == "Jade" and EL.spoken("Darian") == "Darian"
