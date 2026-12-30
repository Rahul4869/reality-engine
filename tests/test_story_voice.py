"""THE STORY ROAD, piece 3 (23 Dec 2026): several voices, their tones, and the clock made from the spoken words. The seller is eleven's own offline stand-in: no key, no network, no money."""
import copy, json, re, subprocess
import numpy as np, pytest
from whatifs import core, eleven as EL, shortab as AB, storyshort as ST, storysound as SS, storyvoice as SV, voice as V
from whatifs.storyshort import first_list as shipped


def first(i=0): return copy.deepcopy(ST.first_list()[i])
def spoken_for(st, wps=2.75): return [(k, l["who"], len(l["say"].split()) / wps) for k, b in enumerate(st["beats"], 1) for l in b["lines"]]

@pytest.fixture
def seller(monkeypatch, setting):
    monkeypatch.setenv("FAL_KEY", "made-up"); EL._GONE.clear(); asked = []; real = EL._call
    def call(mid, args, usd=0.0): asked.append(args); return real(mid, args)
    monkeypatch.setattr(EL, "_call", call); return asked


# ------------------------------------------------------------------ who speaks, and how
def test_the_narrator_is_the_shorts_own_voice_and_every_figure_has_one_of_its_own(setting):
    for st in ST.first_list():
        v = SV.voices(st); assert v["NARRATOR"] == EL.short_voice() == "Darian"
        for f in st["figures"]:
            if f["voice"]: assert v[f["id"]] == SS.CAST[f["voice"]] and v[f["id"]] in EL.LASTING and v[f["id"]] not in EL.SHORT_PICKS
    setting("SHORT_VOICE_D", "voice_el_v4|Sawyer"); assert SV.voices(first())["NARRATOR"] == "Sawyer"

def test_each_line_goes_out_in_its_tone_and_the_tag_is_never_a_word_of_the_film(seller, tmp_path):
    st = first(1); v = SV.speak(st, "SHV1", str(tmp_path)); lines = ST.spoken(st); text = " ".join(a["text"] for a in seller)
    for l in lines: assert (SV.MARKS.get(l["tone"], "") + " " + l["say"]).strip() in text, l
    assert [u["text"] for u in v["timeline"]["units"]] == [l["say"] for i, l in enumerate(lines) if i not in v["left_out"]] and not any("[" in w["w"] for u in v["timeline"]["units"] for w in u["words"])
    assert {a["voice"] for a in seller} == {EL._voice_id(x) for x in SV.voices(st).values() if x in (EL.short_voice(), *(SV.voices(st)[l["who"]] for l in lines))}

def test_all_that_one_speaker_says_goes_out_in_one_request(seller, tmp_path, setting):
    """One breath through the whole film: a voice asked again after every other speaker begins again each time. The price is the same, it is paid by the letter."""
    st = first(); lines = ST.spoken(st); who = list(dict.fromkeys(l["who"] for l in lines)); runs = sum(a["who"] != b["who"] for a, b in zip(lines, lines[1:])) + 1; assert runs > len(who) > 1
    v = SV.speak(st, "SHV8", str(tmp_path)); assert len(seller) == len(who) == v["timeline"]["tts_stats"]["requests"]
    for w in who:
        mine = [l["say"] for l in lines if l["who"] == w]; text = next(a["text"] for a in seller if mine[0] in a["text"]); at = [text.index(x) for x in mine]; assert at == sorted(at), w
    assert [u["text"] for u in v["timeline"]["units"]] == [l["say"] for i, l in enumerate(lines) if i not in v["left_out"]]      # each line back in its own place
    seller.clear(); setting("ELEVEN_CHUNK_CHARS", "500"); SV.speak(st, "SHV9", str(tmp_path)); assert max(len(a["text"]) for a in seller) <= 500 and len(seller) >= len(who)      # a request keeps its most letters

def test_a_long_narration_goes_out_as_before():
    us = [V.Unit("One.", speaker="NARRATOR"), V.Unit("Two.", speaker="MIRA"), V.Unit("Three.", speaker="NARRATOR")]; assert EL.chunks(us, 4500) == [[0], [1], [2]]

def test_every_tone_has_its_mark_and_each_mark_is_one_word():
    assert set(ST.TONES) - set(SV.MARKS) == {"close"} and set(SV.MARKS) <= set(ST.TONES) and all(re.fullmatch(r"\[[a-z]+\]", m) for t, m in SV.MARKS.items() if t != "friend") and SV.MARKS["friend"] == "[incredulous, like telling a friend]"      # the one of several words: heard by ear as the funny one, and eleven.word_list leaves all of a tag out
    assert EL.tags(V.Unit("Run.", direction="whispering")) == ["[whispers]"]                                     # any other Short's line: as before

def test_a_refused_figure_is_spoken_by_the_voice_closest_to_it_and_never_by_the_narrator(seller, tmp_path, monkeypatch):
    st = first(); she = SS.CAST["SHE"]; real = EL._call
    def call(mid, args, usd=0.0):
        if args["voice"] == EL._voice_id(she): raise RuntimeError("fal result 422: voice not found")
        return real(mid, args)
    from tests.test_lasting_voices_22dec import refused
    refused(she)      # ONE VOICE (24 Dec 2026, BY DESIGN): only after 12 hours of refusing (tests/test_steady2_24dec.py)
    monkeypatch.setattr(EL, "_call", call); v = SV.speak(st, "SHV2", str(tmp_path)); assert v["timeline"]["eleven_voices"]["SHE"] == EL.CLOSEST[she] and v["timeline"]["eleven_voices"]["NARRATOR"] == "Darian"
    card = [r for r in core.store().rows("Owner_Actions") if "voice_refused|figure" in str(r.get("dedupe_key"))]; assert len(card) == 1 and "a figure in your story Shorts" in json.dumps(card[0]) and "long videos" not in json.dumps(card[0])
    assert EL.stand_in(["Darian"], True) == "Sawyer" and EL.stand_in([she], "figure") == EL.CLOSEST[she] and EL.stand_in([she, EL.CLOSEST[she]], "figure") == ""

def test_a_voice_that_cannot_speak_keeps_the_story_for_later(seller, tmp_path, monkeypatch):
    monkeypatch.setattr(EL, "wanted", lambda **k: False)
    with pytest.raises(V.NewVoiceOnce): SV.speak(first(), "SHV3", str(tmp_path))
    assert seller == []; monkeypatch.undo(); monkeypatch.setenv("FAL_KEY", "made-up"); monkeypatch.setattr(EL, "_call", lambda *a: (_ for _ in ()).throw(RuntimeError("fal result 500")))
    with pytest.raises(V.NewVoiceOnce): SV.speak(first(), "SHV3", str(tmp_path))

def test_a_figure_whose_voice_comes_back_softer_is_heard_as_loud_as_the_narrator(seller, tmp_path, monkeypatch):
    import soundfile as sf
    st = first(); prime = EL.ElevenBackend.prime
    def softer(self, units, *a, **k):
        out = prime(self, units, *a, **k)
        for i, u in enumerate(units):
            if u.speaker != "NARRATOR": self.parts[i] = np.asarray(self.parts[i]) * 0.35      # 9 dB softer; the house lifts a take by 12 at most (voiceq.take_gain)
        return out
    monkeypatch.setattr(EL.ElevenBackend, "prime", softer); v = SV.speak(st, "SHV8", str(tmp_path)); x, r = sf.read(v["wav"], dtype="float64"); x = x.mean(1) if x.ndim > 1 else x
    loud = lambda mine: 10 * np.log10(np.mean(np.concatenate([x[int(u["start"] * r):int(u["end"] * r)] for u in v["timeline"]["units"] if (u["speaker"] == "NARRATOR") is mine]) ** 2))
    assert abs(loud(True) - loud(False)) < 1.5

def test_what_was_spoken_once_is_not_bought_again(seller, tmp_path):
    st = first(1); a = SV.speak(st, "SHV4", str(tmp_path)); n = len(seller); b = SV.speak(st, "SHV4", str(tmp_path)); assert n and len(seller) == n and a["clock"] == b["clock"]


# ------------------------------------------------------------------ the clock
def test_the_clock_has_no_hole_lies_on_frames_and_holds_every_word_in_its_beat():
    for st in ST.first_list():
        lines = spoken_for(st); at, clock, total = SV.lay(st, lines); assert len(clock) == len(ST.shots(st)) and clock[0]["start"] == 0.0 and clock[-1]["end"] == total and [c["beat"] for c in clock] == sorted(c["beat"] for c in clock)
        assert all(a["end"] == b["start"] for a, b in zip(clock, clock[1:])) and all(abs(c["end"] * 30 - round(c["end"] * 30)) < 1e-6 and c["end"] > c["start"] for c in clock)
        for i, (k, _w, d) in enumerate(lines):
            own = [c for c in clock if c["beat"] == k]; assert own[0]["start"] <= at[i] and at[i] + d <= own[-1]["end"] + 1e-6, (st["id"], i)
        assert all(at[i + 1] >= at[i] + lines[i][2] + SV.SAME_S - 1e-6 for i in range(len(lines) - 1)) and at[0] == SV.FIRST_S

def test_nobody_speaks_in_a_silence_and_the_words_are_shared_out_around_it():
    seen = 0
    for st in ST.first_list():
        lines = spoken_for(st); at, clock, total = SV.lay(st, lines); quiet = SS.score(st, clock, total)["silences"]; seen += len(quiet)
        for a, b in quiet: assert not any(at[i] < b - 1e-6 and at[i] + d > a + 1e-6 for i, (_k, _w, d) in enumerate(lines)), st["id"]
    assert seen >= 5
    st = first(); b = st["beats"][1]; b["shots"] = [dict(b["shots"][0], seconds=2.0), dict(b["shots"][0], seconds=2.0)]; b["sound"]["silence"] = 2; st["beats"] = [st["beats"][0], b]; st["beats"][0]["lines"] = []; one = SV.lay(st, [(2, "NARRATOR", 1.0)])
    late = SV.lay(st, [(2, "NARRATOR", 1.9)]); start = one[1][-1]["start"]; assert one[0][0] + 1.0 <= start - SS.SILENCE_S and late[0][0] > late[1][-1]["start"]      # one short line before the silence, a long one after it
    two = SV.lay(st, [(2, "NARRATOR", 1.9), (2, "SHE", 0.8)]); assert two[0][0] + 1.9 <= two[1][-1]["start"] - SS.SILENCE_S < two[0][1]                                    # the shot waits for the words before it

def test_a_line_begins_on_its_shot_and_words_that_need_longer_get_the_time():
    st = first(); b = st["beats"][0]; b["shots"] = [dict(b["shots"][0], seconds=2.0), dict(b["shots"][0], seconds=3.0)]; b["sound"]["silence"] = 0; st["beats"] = [b]
    at, clock, total = SV.lay(st, [(1, "NARRATOR", 1.0), (1, "SHE", 1.0)]); assert total == 5.0 and at == {0: SV.FIRST_S, 1: 2.0 + SV.FIRST_S}
    at, clock, total = SV.lay(st, [(1, "NARRATOR", 4.0), (1, "SHE", 3.0)]); assert at[1] == pytest.approx(4.0 + SV.FIRST_S + SV.OTHER_S) and total >= at[1] + 3.0
    a, b = (c["end"] - c["start"] for c in clock); assert a == pytest.approx(4.0 + SV.FIRST_S, abs=0.05) and 3.0 <= b < 3.7      # each shot is as long as its own words need: the second keeps its line (25 Dec, L24)
    at, clock, total = SV.lay(st, [(1, "NARRATOR", 1.0), (1, "SHE", 4.0)]); assert at[1] == pytest.approx(2.0 + SV.FIRST_S) and total < 6.3      # a line longer than its own shot stays on it, and that shot alone grows, by no more than its words need

def test_a_film_that_runs_long_gives_up_wordless_time_and_then_its_spare_line(seller, tmp_path, monkeypatch):
    st = next(x for x in ST.first_list() if any(l.get("spare") for b in x["beats"] for l in b["lines"])); full = SV.speak(st, "SHV5", str(tmp_path)); spare = [i for i, l in enumerate(ST.spoken(st)) if l.get("spare")]
    n = full["seconds"] if not full["left_out"] else 0; assert full["seconds"] <= ST.LEN_S[1] + 0.05
    monkeypatch.setattr(ST, "LEN_S", (45, full["seconds"] - 4)); cut = SV.speak(st, "SHV5", str(tmp_path)); assert cut["left_out"] == spare and len(cut["timeline"]["units"]) == len(ST.spoken(st)) - len(spare) and cut["seconds"] <= full["seconds"] - 4 and (not n or cut["seconds"] < n)
    monkeypatch.setattr(ST, "LEN_S", (45, 500)); whole = SV.speak(st, "SHV5", str(tmp_path)); assert whole["left_out"] == []
    monkeypatch.setattr(ST, "LEN_S", (45, whole["seconds"] - 0.4)); near = SV.speak(st, "SHV5", str(tmp_path)); assert near["left_out"] == [] and near["seconds"] <= whole["seconds"] - 0.4      # a little too long: only pauses go

def test_a_story_is_never_a_minute_long_it_is_spoken_a_little_faster_and_then_held(seller, tmp_path, monkeypatch):
    assert ST.LEN_S == (28.0, 59.5); st = first(); full = SV.speak(st, "SHV7", str(tmp_path)); assert full["seconds"] <= 59.5 and full["pace"] == 1.0
    a, b = full["timeline"]["units"][:2]; assert a["text"].startswith("Ow") and full["clock"][2]["start"] <= a["start"] <= 1.3 and b["start"] < 2.4      # he hits the pole, then she cries, then the question
    said = sum(u["end"] - u["start"] for u in full["timeline"]["units"]); least = min(SV.lay(st, [(u["beat"] + 1, u["speaker"], u["end"] - u["start"], l.get("shot", 1)) for u, l in zip(full["timeline"]["units"], ST.spoken(st))], (), SV.PRESS[-1][0])[2] for _ in (0,))
    monkeypatch.setattr(ST, "LEN_S", (45, round(least - 1.0, 2))); v = SV.speak(st, "SHV7", str(tmp_path)); us = v["timeline"]["units"]
    assert 1.0 < v["pace"] <= SV.PACE_MOST == 1.1 and v["seconds"] <= least - 1.0 and sum(u["end"] - u["start"] for u in us) == pytest.approx(said / v["pace"], rel=0.02) and all(w["e"] <= u["end"] + 1e-3 for u in us for w in u["words"])
    at = lambda film: [w["s"] - u["start"] for u in film["timeline"]["units"] for w in u["words"]]; assert at(v) == pytest.approx([x / v["pace"] for x in at(full)], abs=0.03) and max(at(full)) > 1.5      # the captions follow the faster words
    monkeypatch.setattr(ST, "LEN_S", (45, 20))
    with pytest.raises(ST.Held, match="20 s is the most"): SV.speak(st, "SHV7", str(tmp_path))

def test_a_line_that_belongs_to_a_later_shot_waits_for_it():
    st = first(); b = st["beats"][0]; b["shots"] = [dict(b["shots"][0], seconds=s) for s in (0.4, 0.7, 2.7)]; b["sound"]["silence"] = 0; st["beats"] = [b]
    at, clock, total = SV.lay(st, [(1, "SHE", 0.5, 3), (1, "NARRATOR", 3.0, 3)]); assert [round(c["end"] - c["start"], 1) for c in clock][:2] == [0.4, 0.7] and at[0] == pytest.approx(1.1 + SV.FIRST_S, abs=0.02) and at[1] >= at[0] + 0.5 and total >= at[1] + 3.0
    at, _c, _t = SV.lay(st, [(1, "SHE", 0.5, 1), (1, "NARRATOR", 1.0, 3)]); assert at[0] == SV.FIRST_S and at[1] >= 1.1


# ------------------------------------------------------------------ what comes out
def test_a_line_may_begin_before_its_shot_and_never_over_the_words_before_it():
    """24 Dec 2026, the shoe film: "They point at... Tom." holds a pause before the name, and the name belongs on the first half second of its shot."""
    st = next(s for s in shipped() if s["id"] == "shoes"); ls = [dict(l, beat=k) for k, b in enumerate(st["beats"], 1) for l in b["lines"]]; i = next(n for n, l in enumerate(ls) if l["say"] == "They point at... Tom."); assert ls[i]["early"] == 0.8
    row = lambda i, l, d, e: (l["beat"], l["who"], d, l.get("shot", 1), e); secs = {l["say"]: 1.0 for l in ls}; secs.update({"Then you look at Maya's.": 1.3, "They point at... Tom.": 1.86, "Everybody loves Tom.": 1.4})
    lay = lambda **e: SV.lay(st, [row(n, l, e.get("d", {}).get(l["say"], secs[l["say"]]), e.get("early", l.get("early", 0))) for n, l in enumerate(ls)]); on, clock, _t = lay(); shot = [c for c in clock if c["beat"] == ls[i]["beat"]][0]
    assert shot["start"] - on[i] == pytest.approx(0.8, abs=0.03) and 0.5 <= on[i] + 1.38 - shot["start"] <= 0.85 and on[i + 1] >= on[i] + 1.86 + SV.SAME_S - 0.01      # his name on the shoes, and the next words clear of it
    assert shot["end"] - shot["start"] == pytest.approx(3.2, abs=0.05)      # the shot keeps its planned length
    on, clock, _t = lay(d={"Then you look at Maya's.": 2.0}); assert on[i] >= on[i - 1] + 2.0 + SV.SAME_S - 0.01      # longer words before it: it waits for them
    b = copy.deepcopy(st); b["beats"][ls[i]["beat"] - 1]["sound"]["silence"] = 1; on, clock, _t = SV.lay(b, [row(n, l, 1.0, l.get("early", 0)) for n, l in enumerate(ls)]); assert on[i] >= [c for c in clock if c["beat"] == ls[i]["beat"]][0]["start"]      # nobody speaks in a silence

def test_no_line_lies_far_under_the_narrators_others():
    """Board L27: a whisper that nobody hears on a phone. One 9 dB under comes out 4 under, one 2 dB under is untouched; 5 dB is the most, and a pause does not count as quiet."""
    sr = V.SR; hum = lambda db: np.concatenate([np.sin(np.arange(sr) * 0.05) * 10 ** (db / 20), np.zeros(sr // 2)]).astype(np.float32); n = "NARRATOR"
    up = SV.lifts([hum(-20), hum(-29), hum(-20), hum(-22), hum(-35), hum(-20)], [n] * 6); assert up == pytest.approx([0, 5, 0, 0, 5, 0], abs=0.1)
    long = np.concatenate([hum(-20), np.zeros(sr * 2, np.float32)]); assert SV.lifts([hum(-20), long, hum(-20)], [n] * 3) == pytest.approx([0, 0, 0], abs=0.1)
    assert SV.lifts([hum(-20), hum(-20), hum(-27)], [n, n, "MAYA"]) == pytest.approx([0, 0, 3], abs=0.1) and SV.lifts([hum(-27)], ["MAYA"]) == [0.0] and SV.lifts([hum(-20), np.zeros(sr, np.float32)], [n, n]) == [0.0, 0.0]

def test_a_whispered_line_is_lifted_in_the_film_itself(seller, tmp_path, monkeypatch):
    st = first(); real = EL.ElevenBackend.take; mine = [i for i, l in enumerate(ST.spoken(st)) if l["who"] == "NARRATOR"]; k = mine[1]; loud = {}
    def take(self, i, u): a, w = real(self, i, u); return (a * 10 ** (-9 / 20) if i == k and loud.get("low") else a), w
    monkeypatch.setattr(EL.ElevenBackend, "take", take); seen = []; was = SV.lifts; monkeypatch.setattr(SV, "lifts", lambda *a: seen.append(was(*a)) or seen[-1])
    SV.speak(st, "SHV20", str(tmp_path / "a")); loud["low"] = True; SV.speak(st, "SHV20", str(tmp_path / "b")); assert seen[1][k] > seen[0][k] + 2 and max(seen[1]) <= 5.0

def test_the_file_the_words_and_the_clock_are_one_time(seller, tmp_path):
    st = first(3); v = SV.speak(st, "SHV6", str(tmp_path)); d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v["wav"]], capture_output=True, text=True).stdout)
    assert abs(d - v["seconds"]) < 0.05 and v["clock"][-1]["end"] == pytest.approx(v["seconds"], abs=0.001) and len(v["secs"]) == len(ST.shots(st)) and abs(AB.loudness(v["wav"])[0] + 16) < 1.5
    us = v["timeline"]["units"]; assert us[0]["words"][0]["s"] < 0.25 and all(u["start"] - 1e-3 <= w["s"] <= w["e"] <= u["end"] + 1e-3 for u in us for w in u["words"]) and all(len(u["words"]) == len(u["text"].split()) for u in us)
    assert {u["beat"] for u in us} <= set(range(len(st["beats"]))) and all(v["clock"][0]["start"] <= u["start"] for u in us)
