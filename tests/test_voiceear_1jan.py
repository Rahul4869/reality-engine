"""1 January 2027: the narrator is heard before a picture is paid. Planted faults are named, good passages are left alone, only what is named is spoken once more, the better take stays and nothing here holds a film."""
import json, os
import numpy as np
import pytest, soundfile as sf
from whatifs import comicfilm as CF, eleven as EL, setfilm as SF, storyvoice as SV, voiceear as VE, voiceheard as VH

LINES = [{"say": "The old bridge fell into the river at noon, and every lamp in the harbour went dark.", "who": "", "tone": "stunned"}, {"say": "Stop, all of you.", "who": "Ann", "tone": "urgent"},
         {"say": "My brother never reached the other side. I called his name until the morning.", "who": "", "tone": "dread"}, {"say": "Then the water itself stood up and looked at me.", "who": "", "tone": "awed"}]
PEOPLE = [{"name": "Hero"}, {"name": "Ann", "voice": "SHE"}]


@pytest.fixture
def film(monkeypatch, tmp_path, setting):
    """The film road's voice step with its real story voice and a stand-in seller; the money's books, the Drive and the paper's row are fakes."""
    for c, v in (("VOICE_EAR_ON", "TRUE"), ("VOICE_BREATH_ON", "TRUE"), ("TTS_CACHE_ON", "FALSE"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000")): setting(c, v)
    monkeypatch.setenv("FAL_KEY", "made-up"); EL._GONE.clear(); sent, real = [], EL._fake
    def fake(mid, args):
        if "/tts/" in mid: sent.append((args["text"], args["seed"]))
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake)
    for m, n in ((CF, "_pays"), (CF, "_keep"), (CF, "_sent"), (CF, "_back_in"), (SF, "_store"), (SF, "_clock")): monkeypatch.setattr(m, n, lambda *a, **k: None)
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: p.get("room", True))
    from whatifs import governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    asked = []
    def go(p, hears=None, likes="new"):
        """hears = the ear's answer to the whole voice; likes = which take it would rather hear."""
        def ask(system, prompt, wav, ep, fake, *more):
            asked.append((system, prompt))
            if system == VE.SYSTEM: return hears
            if likes is None: return None
            turned = {k: int(VE.hashlib.sha256(f"{ep}|{n}|{text}".encode()).hexdigest(), 16) % 2 == 0 for k, n, text in go.pairs}
            return {"pairs": [{"n": k, "better": "same" if likes == "same" else "first" if turned[k] == (likes == "new") else "second"} for k in turned]}
        monkeypatch.setattr(VE, "_ask", ask); wd = tmp_path / p["id"]; wd.mkdir(exist_ok=True); return CF.speak(p, LINES, str(wd), PEOPLE)
    was = VE.better
    def better(pairs, *a, **k): go.pairs = [(k_, x[0], x[3]) for k_, x in enumerate(pairs, 1)]; return was(pairs, *a, **k)
    monkeypatch.setattr(VE, "better", better); go.sent, go.asked, go.dir = sent, asked, tmp_path; return go


def paper(fid="EAR1", **k): return {"id": fid, "title": "t", "flags": {}, "step": "voice", **k}
def named(n=3, fault="feeling", words="My brother never reached", should="dread"): return {"passages": [{"n": n, "fault": fault, "words": words, "heard": "he sounds glad", "should": should}], "doubts": []}


# ------------------------------------------------------------------ one film
def test_a_passage_said_with_the_wrong_feeling_is_spoken_once_more_whole_and_the_better_take_stays(film):
    p = paper(); got = film(p, named()); first = film.sent[:3]; (again,) = film.sent[3:]
    assert "brother" in again[0] and "morning" in again[0] and "bridge" not in again[0] and "dread" in again[0] and again[1] != first[0][1]      # one whole passage, in the feeling it lacks, another take
    assert p["voice_ear"]["status"] == "heard" and list(p["voice_ear"]["kept"].values()) == ["new"] and len(film.asked) == 2
    words = [w["w"] for w in got["clock"]["words"]]; assert " ".join(words).split() == " ".join(l["say"] for l in LINES).split()      # every word once, in its order
    T = [(w["t0"], w["t1"]) for w in got["clock"]["words"]]; assert all(a <= b for a, b in T) and all(a[0] <= b[0] for a, b in zip(T, T[1:]))
    x, r = sf.read(str(film.dir / "EAR1" / "voice.wav")); assert abs(len(x) / r - got["seconds"]) < 0.05 and (film.dir / "EAR1" / "voice0.first.wav").exists()      # the first take is kept aside
    n, m = len(film.sent), len(film.asked); film(p, named()); assert (len(film.sent), len(film.asked)) == (n, m)      # the next job pays nothing again


@pytest.mark.parametrize("likes, kept", [("first", "first"), ("same", "first"), (None, "first, unjudged")])
def test_the_first_take_stays_where_the_new_one_is_not_better(film, likes, kept):
    p = paper(); q = paper("EAR2"); a = film(q, {"passages": []}); b = film(p, named(), likes); assert list(p["voice_ear"]["kept"].values()) == [kept]
    assert a["clock"] == b["clock"] and len(film.sent) == 7 and len(film.asked) == 3      # not one sample moved


@pytest.mark.parametrize("uneven", [0, 1])
def test_a_passage_spoken_again_keeps_the_reading_its_film_began_in(film, monkeypatch, setting, uneven):
    from whatifs import storyvoice as SV
    setting("NARRATOR_UNEVEN_ON", "TRUE" if uneven else "FALSE"); told, real = [], SV.speak
    def speak(st, *a, **k): told.append((k.get("anew"), st.get("uneven"), st.get("first"))); setting("NARRATOR_UNEVEN_ON", "FALSE" if uneven else "TRUE"); return real(st, *a, **k)      # the cell is turned while the film is being told
    monkeypatch.setattr(SV, "speak", speak); film(paper(), named()); assert [x for x in told if x[0]] == [(1, bool(uneven), False)] and {x[1] for x in told} == {bool(uneven)}


def test_a_good_voice_is_heard_once_and_left_alone(film):
    p = paper(); film(p, {"passages": [], "doubts": []}); assert p["voice_ear"]["status"] == "heard" and not p["voice_ear"]["named"] and len(film.sent) == 3 and len(film.asked) == 1
    assert "My brother never reached" in film.asked[0][1] and "dread" not in film.asked[0][1] and "what its words call for" not in film.asked[0][1]      # 1 Jan 2027: told what was asked for, the ear let a cheerful death pass; now it says what it hears, and the code compares


def test_a_death_told_with_delight_is_found_by_what_the_ear_feels_without_knowing_what_was_asked(film):
    p = paper(); film(p, {"felt": {"1": "stunned", "2": "urgent", "3": "delighted", "4": "wonder"}, "passages": []}); assert [(x["n"], x["fault"], x["should"]) for x in p["voice_ear"]["named"]] == [(3, "feeling", "dread")] and "dread" in film.sent[3][0] and list(p["voice_ear"]["kept"].values()) == ["new"]


def test_a_long_film_keeps_room_for_a_second_take_and_what_was_not_spent_is_counted(monkeypatch):
    from whatifs import models as M
    most = VE.hearing_inr(1020, 21000); pair = VE.hearing_inr(60, 600, VE.THINK2 + VE.ANSWER2); take = CF.letters_inr([{"say": "word " * 45}]); assert pair < 4 and VE.hearing_inr(600, 12000) + pair + take <= 20      # ten minutes: even at the most it may cost
    monkeypatch.setattr(VE, "FAKE", False); usd = lambda v: monkeypatch.setattr(M, "last_call", lambda: {"usd": v} if v is not None else {}); usd(.15); assert VE._paid(most) < most and VE._paid(most, ask=print) == most; usd(9.0); assert VE._paid(most) == most; usd(None); assert VE._paid(most) == most


def test_only_glad_against_dark_is_a_wrong_feeling():
    T = [{"text": "He fell into the sea.", "asked": [a]} for a in ("troubled", "amused", "awed", "stunned", "sure")] + [{"text": "He fell, and then he laughed.", "asked": ["dread", "amused"]}, {"text": "He fell."}]
    of = lambda *f: [x["n"] for x in VE.read({"felt": {str(k): v for k, v in enumerate(f, 1)}, "passages": []}, T, None)]
    assert of("dread", "delighted", "dread", "delighted", "delighted", "delighted", "delighted") == [] and of("delighted", "troubled") == [1, 2] and of("loud", None) == [] == [x["n"] for x in VE.read({"felt": ["delighted"], "passages": []}, T, None)]


def test_no_answer_is_never_called_good_and_no_room_asks_nobody(film):
    p = paper(); film(p, None); assert p["voice_ear"]["status"] == "unjudged" and len(film.sent) == 3
    q = paper("EAR3", room=False); film(q, named()); assert q["voice_ear"]["status"] == "unjudged" and len(film.asked) == 1


def test_a_film_whose_first_voices_were_paid_before_the_ear_is_left_as_it_is(film, setting):
    setting("VOICE_EAR_ON", "FALSE"); p = paper(); film(p); p.pop("ear_due"); setting("VOICE_EAR_ON", "TRUE"); n = len(film.sent); film(p, named()); assert len(film.sent) == n and not film.asked and "voice_ear" not in p


def test_the_most_a_film_pays_for_its_ear_is_its_cell(film, setting):
    setting("VOICE_EAR_MAX_INR", str(VE.hearing_inr(30, 900) + 0.01)); p = paper(); film(p, named()); assert list(p["voice_ear"]["kept"].values()) == ["no room for a second take"] and len(film.sent) == 3


# ------------------------------------------------------------------ what is believed
T = [{"take": f"0.{k}", "lines": [k], "a": 5.0 * k, "b": 5.0 * k + 4.5, "text": l["say"], "who": l["who"], "asked": [l["tone"]]} for k, l in enumerate(LINES)]

def test_only_what_stands_in_the_films_words_is_believed_and_at_most_three():
    say = lambda *xs: {"passages": [dict(zip(("n", "fault", "words", "should"), x)) for x in xs]}
    assert VE.read(say((3, "feeling", "until the morning", "dread")), T, {})[0]["should"] == "dread"
    assert VE.read(say((1, "flat", "My brother never reached", "glee")), T, {}) == [{"n": 3, "fault": "flat", "words": "my brother never reached", "should": ""}]      # the words say where it is, an unknown feeling is none
    assert VE.read(say((2, "feeling", "the golden crown of kings", "")), T, {}) == [] and VE.read(say((1, "boring", "the old bridge fell", "")), T, {}) == []
    assert len(VE.read(say(*((k + 1, "flat", " ".join(T[k]["text"].split()[:4]), "") for k in range(4))), T, {})) == VE.WORST == 3 and VE.read({"x": 1}, T, {}) is None and VE.read(None, T, {}) is None

def test_a_word_the_free_reader_heard_twice_is_not_lost_and_one_it_missed_is():
    wrong = {"passages": [{"n": 1, "fault": "swallowed", "words": "fell into the river"}]}
    assert VE.read(wrong, T, {}) == [] and VE.read(wrong, T, {1: {"river": 0.2}})[0]["n"] == 1 and VE.read(wrong, T, None)[0]["n"] == 1      # no reader here: the ear is believed
    assert VE.read({"passages": [], "doubts": [{"n": 1, "word": "river", "said": "no"}]}, T, {1: {"river": 0.2}}) == [{"n": 1, "fault": "word", "words": "river", "should": ""}]
    assert VE.read({"passages": [], "doubts": [{"n": 1, "word": "river", "said": "yes"}]}, T, {1: {"river": 0.2}}) == []

def test_the_reader_finds_a_swallowed_and_a_changed_word_and_forgives_what_is_no_fault():
    say = "The old harbourmaster never opened the seventh gate for Maron."
    assert VE.missed(say, "the old harbour master never opened the 7th gate for marin".split()) == {}      # two parts, a number, a name
    assert set(VE.missed(say, "the old harbourmaster opened the seventh gate for maron".split())) == {"never"} and set(VE.missed(say, "the old harbourmaster never closed the seventh gate for maron".split())) == {"opened"}

def test_a_planted_fault_is_in_doubt_only_when_it_is_missed_twice(tmp_path):
    wav = str(tmp_path / "voice.wav"); sf.write(wav, np.zeros(24000 * 20, np.float32), 24000); said = [(5.0 * k + 0.3 * i, 5.0 * k + 0.3 * i + 0.2, w) for k, t in enumerate(T) for i, w in enumerate(t["text"].split())]
    whole = [x for x in said if x[2] not in ("river", "water")]      # the whole voice: two words missed
    def reader(path): return whole if str(path) == wav else [x for x in said if x[2] != "river"]      # alone, the second one is heard
    assert VE.doubts(wav, T, reader) == {1: {"river": 0.0}} or list(VE.doubts(wav, T, reader)) == [1]
    assert [x["n"] for x in VE.alone(VE.doubts(wav, T, reader))] == [1] and VE.doubts(wav, T, lambda p: None) is None


def test_both_takes_lie_before_the_ear_at_one_level_and_without_a_name(tmp_path):
    seen = []; a, b = np.full(24000, 0.01, np.float32), np.full(24000, 0.3, np.float32)
    def ask(system, prompt, wav, ep, fake): seen.append((prompt, sf.read(wav)[0])); return {"pairs": [{"n": 1, "better": "first"}]}
    got = {ep: VE.better([(4, a, b, "The water stood up.", "awed")], 24000, str(tmp_path), ep, ask)[4] for ep in "ABCDEFGH"}; x = seen[0][1]
    assert abs(np.abs(x[:24000]).mean() - np.abs(x[60000:84000]).mean()) < 1e-3 and not any(w in seen[0][0].lower() for w in ("new", "old take", "again")) and set(got.values()) == {True, False}      # the order is nobody's choice


# ------------------------------------------------------------------ 1 Jan 2027: a word cut out of the sound (the paid proof missed it)
def tone(words, rate=16000):
    x = np.zeros(int((words[-1][2] + .3) * rate), np.float32)
    for _w, a, b in words: t = np.arange(int((b - a) * rate)) / rate; x[int(a * rate):int(a * rate) + len(t)] = .2 * np.sin(2 * np.pi * 180 * t)
    return x
AT = [(f"word{k}", .5 * k, .5 * k + .4) for k in range(40)]

def test_a_word_cut_out_of_the_sound_is_measured_and_a_pause_or_a_short_stop_in_a_word_is_none():
    x = tone(AT); T = [{"at": AT[:20]}, {"at": AT[20:]}]; assert VE.gaps(x, 16000, T) == {} == VE.gaps(x * 0, 16000, T)
    y = x.copy(); y[int(AT[25][1] * 16000):int(AT[25][2] * 16000)] = 0; y[int(AT[3][1] * 16000):int((AT[3][1] + .15) * 16000)] = 0; assert VE.gaps(y, 16000, T) == {2: ["word25"]}      # 0.15 s of 0.4 is a way of speaking
    assert VE.gaps(x, 16000, [{"at": [(w, a + .41, b + .09) for w, a, b in AT]}]) == {} == VE.gaps(x, 16000, [{}])      # every word silent = the clock is wrong, not the voice

@pytest.mark.parametrize("likes", ["first", None, "new"])
def test_a_hole_is_spoken_again_though_the_ear_heard_nothing_and_never_stays_for_being_liked(film, monkeypatch, likes):
    monkeypatch.setattr(VE, "gaps", lambda x, r, T: {3: ["brother"]} if len(T) > 1 else {}); p = paper(f"GAP{likes}"); film(p, {"passages": []}, likes)
    assert p["voice_ear"]["named"] == [{"n": 3, "fault": "swallowed", "words": "brother", "should": "", "gap": True}] and "brother" in film.sent[3][0] and len(film.sent) == 4 and next(iter(p["voice_ear"]["kept"].values())).startswith("new")

def test_a_second_take_with_a_hole_of_its_own_does_not_stay(film, monkeypatch):
    monkeypatch.setattr(VE, "gaps", lambda x, r, T: {min(3, len(T)): ["brother"]}); p = paper("GAP4"); film(p, {"passages": []}, "new"); assert list(p["voice_ear"]["kept"].values()) == ["first"]
