"""T1 (29 Dec 2026), told not stitched: the narrator's passage goes out as one take and keeps its breath; the story is told first, by one call, judged by one reader,
and the paper only divides its words. Offline: the stand-in voice, fake asks, made-up stories only."""
import copy, json, os, re
import numpy as np
import pytest
import soundfile as sf
from whatifs import comicfilm as CF, comicwrite as CW, core, eleven as EL, storyvoice as SV, voice as V

BANNED = ("low", "warm", "close", "soft", "breathy", "whisper", "weary", "sigh")
BASE = "[confident, bright, energetic]"
SWAG = "[youthful, cool swagger, quietly cocky, relishing every reveal]"


@pytest.fixture(autouse=True)
def _on(monkeypatch, setting):
    monkeypatch.setenv("FAL_KEY", "dummy-offline")
    setting("TTS_CACHE_ON", "FALSE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    setting("VOICE_BREATH_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("COMIC_DRAWER", "cutout")
    from whatifs import telling as TL      # the made-up tellings here are a few lines long; the shortest length has its own test (test_q1_29dec)
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)


@pytest.fixture
def requests(monkeypatch):
    """Every voice request the stand-in seller got: its arguments."""
    seen = []; real = EL._fake
    monkeypatch.setattr(EL, "_fake", lambda mid, args: (seen.append(dict(args)) if "/tts/" in mid else None) or real(mid, args))
    return seen


def line(say, who="", **kw):
    return dict({"who": who, "say": say}, **kw)


def speak(lines, tmp_path, name="v"):
    wd = str(tmp_path / name); os.makedirs(wd, exist_ok=True)
    return SV.speak(CF._story(lines, (), {"Tom": "HE"}), f"SCT{name}", wd)


def quiet_between(v, a, b):
    """The longest silence in the film's voice between the last word of unit a and the first of unit b."""
    x, sr = sf.read(v["wav"]); u = v["timeline"]["units"]
    i, j = int((u[a]["words"][-1]["e"] - 0.06) * sr), int((u[b]["words"][0]["s"] + 0.06) * sr)
    w = int(0.01 * sr); loud = [np.sqrt(np.mean(x[k:k + w] ** 2)) > 10 ** (-40 / 20) for k in range(i, j - w + 1, w)]
    best = run = 0
    for on in loud:
        run = 0 if on else run + 1; best = max(best, run)
    return best * 0.01


# ------------------------------------------------------------------ A, the breath
def test_two_narrator_lines_of_one_take_keep_their_own_short_pause_and_a_long_one_becomes_short(tmp_path, requests):
    v = speak([line("The king had one night left,"), line("and the sea was already rising."), line("So he called the boy.")], tmp_path)
    assert len(requests) == 1 and quiet_between(v, 0, 1) == pytest.approx(0.08, abs=0.03), "a pause of the take under 0.25 s stays as it is"
    assert quiet_between(v, 1, 2) == pytest.approx(0.2, abs=0.03), "a longer one becomes 0.2 s"


def test_one_longer_pause_stays_where_the_telling_marks_a_stop(tmp_path, requests):
    v = speak([line("He opened the door."), line("And there she stood..."), line("alive.")], tmp_path)
    assert quiet_between(v, 0, 1) == pytest.approx(0.2, abs=0.03) and quiet_between(v, 1, 2) == pytest.approx(0.42, abs=0.04)


def test_a_figure_between_them_cuts(tmp_path, requests):
    v = speak([line("The boy did not move."), line("Not tonight.", "Tom"), line("But the water was at the door.")], tmp_path)
    assert [r["voice"] for r in requests].count(EL._voice_id("Darian")) == 2 and len(requests) == 3
    for a in (0, 1): assert 0.25 <= quiet_between(v, a, a + 1) <= 0.36, quiet_between(v, a, a + 1)


def test_a_passage_goes_out_whole_in_takes_of_at_most_500_letters(tmp_path, requests, monkeypatch):
    from whatifs import storyshort as ST
    monkeypatch.setattr(ST, "LEN_S", (28.0, 600.0))      # as a long film's words
    lines = [line(f"Then the giant lifted number {i} of the towers and threw it at the boy.") for i in range(16)]
    speak(lines, tmp_path)
    texts = [r["text"] for r in requests]
    assert len(texts) >= 3 and all(t.startswith(BASE + " ") and t.count("[") == 1 for t in texts)
    assert all(len(t) - len(BASE) - 1 <= 500 and t.endswith(".") for t in texts), [len(t) for t in texts]
    assert " ".join(t[len(BASE) + 1:] for t in texts) == " ".join(l["say"] for l in lines)


def test_a_writers_mark_low_warm_close_reaches_the_seller_as_the_base_mark(tmp_path, requests):
    speak([line("The king had one night left.", tone="low, warm, close"), line("So he called the boy.", tone="whispers"), line("Away with you.", "Tom", tone="warm")], tmp_path)
    mine = [r for r in requests if r["voice"] == EL._voice_id("Darian")]
    assert len(mine) == 1 and mine[0]["text"].startswith(BASE + " ") and mine[0]["stability"] == 0.4
    assert not any(w in mine[0]["text"].split("]")[0] for w in BANNED) and mine[0]["text"].count("[") == 1
    requests.clear(); speak([line("Then the sky tore open.", tone="awe, low")], tmp_path, "w")
    assert requests[0]["text"].startswith("[confident, bright, energetic, awed] ")


def test_a_film_that_shows_off_a_power_is_told_with_the_swagger_and_every_other_with_the_base(tmp_path, requests):
    lines = [line("The king had one night left.", tone="awe"), line("Away.", "Tom"), line("So he called the boy.")]
    for n, (power, head) in enumerate(((True, SWAG), ("he stops time with a clap", BASE),      # RULES 28: words about the thing are no field that says he has it
                                       (False, BASE), ("false", BASE), (None, BASE))):
        requests.clear(); wd = str(tmp_path / f"p{n}"); os.makedirs(wd); st = CF._story(lines, (), {"Tom": "HE"})
        SV.speak(st if power is None else dict(st, power=power), f"SCTp{n}", wd)
        mine = [r for r in requests if r["voice"] == EL._voice_id("Darian")]
        assert len(mine) == 2 and mine[0]["text"].startswith(head[:-1] + ", awed] ") and mine[1]["text"].startswith(head + " ") and {r["stability"] for r in mine} == {0.4}, (power, [r["text"] for r in mine])


def test_the_painted_film_decides_it_once_from_the_ideas_own_field(tmp_path):
    from whatifs import breath as BR
    assert BR.nature({"power_film": True, "plan": {}}, {"power": False}) is True      # the idea said it: it holds over what the paper says
    assert BR.nature({"plan": {}}, {"power": True}) is True and BR.nature({"plan": {"form": "power"}}, None) is True      # an idea that said nothing: the paper, else its form
    assert BR.nature({"plan": {"form": "survive"}}, {}) is False
    p = {"plan": {}}; assert BR.nature(p, {"power": True}) is True and BR.nature(p, {"power": False}) is True and p["swagger"] is True      # once a film


def test_captions_sit_on_the_words(tmp_path, requests):
    v = speak([line("The king had one night left."), line("So he called the boy."), line("Not tonight.", "Tom"), line("But the water came.")], tmp_path)
    x, sr = sf.read(v["wav"]); words = [w for u in v["timeline"]["units"] for w in u["words"]]
    assert [w["w"] for w in words] == "The king had one night left. So he called the boy. Not tonight. But the water came.".split()
    for w in words:
        mid = x[int((w["s"] + 0.02) * sr):int((w["e"] - 0.02) * sr)]
        assert np.sqrt(np.mean(mid ** 2)) > 0.01, w
    assert all(a["e"] <= b["s"] + 1e-6 for a, b in zip(words, words[1:]))


def test_a_hold_stays_and_a_piece_never_ends_inside_a_passage(tmp_path, requests, monkeypatch):
    v = speak([line("He lifted the stone.", hold=1.0), line("Nobody breathed.")], tmp_path)
    assert len(requests) == 2, "a hold ends the passage: two takes"
    lines = [line(f"And the boy walked on past house number {i} without looking back.") for i in range(30)]
    lines[9]["hold"] = 1.0; lines[10] = line("Stop.", "Tom")
    monkeypatch.setattr(CF, "VOICE_S", 20.0)
    runs = CF.pieces(lines, breath=True)
    assert [i for r in runs for i in r] == list(range(30)) and all(r[0] == 0 or r[0] in (10, 11) or lines[r[0] - 1]["say"].endswith(".") for r in runs)
    takes = CF.BR.passages(CF.BR.of_lines(lines))
    for t in takes: assert sum(t[0] in r for r in runs) == 1 and all(i in next(r for r in runs if t[0] in r) for i in t), (t, runs)


def test_a_sentence_over_two_shots_is_spoken_without_a_seam(tmp_path, requests):
    v = speak([line("The king had only one night", goes_on=True), line("to save his little son.")], tmp_path)
    assert len(requests) == 1 and quiet_between(v, 0, 1) <= 0.11


def test_the_short_keeps_the_breath_too_and_its_shots_take_their_length_from_the_voice(tmp_path, requests):
    st = {"figures": [], "beats": [{"lines": [{"who": "NARRATOR", "say": "The king had one night left.", "tone": "warm"}], "shots": [{"seconds": 6.0}], "sound": {"silence": 0}},
                                   {"lines": [{"who": "NARRATOR", "say": "So he called the boy.", "tone": "low"}], "shots": [{"seconds": 6.0}], "sound": {"silence": 0}}]}
    wd = str(tmp_path / "s"); os.makedirs(wd)
    v = SV.speak(st, "SHT1", wd)
    assert len(requests) == 1 and quiet_between(v, 0, 1) == pytest.approx(0.2, abs=0.03) and v["seconds"] < 6.0 and len(v["clock"]) == 2
    u = v["timeline"]["units"]; assert u[0]["words"][-1]["e"] <= v["clock"][0]["end"] + 0.05 and v["clock"][1]["start"] <= u[1]["words"][0]["s"] + 0.05


def test_a_short_planned_long_enough_does_not_fall_under_its_least_by_the_breath(tmp_path):
    st = {"figures": [], "least": 28.0, "beats": [{"lines": [{"who": "NARRATOR", "say": "The king had one night left.", "tone": ""}], "shots": [{"seconds": 30.0}], "sound": {"silence": 0}}]}
    wd = str(tmp_path / "m"); os.makedirs(wd)
    v = SV.speak(st, "SHT2", wd)
    assert v["seconds"] == pytest.approx(28.0, abs=0.05) and v["clock"][-1]["end"] == v["seconds"] and v["timeline"]["units"][0]["words"][-1]["e"] < 4.0

# ------------------------------------------------------------------ B, the telling first
TELL = ('A mother had one night left with her boy. The river lord wanted him by dawn, and nobody in the town dared say no to him. So the boy, who could not even swim, walked into the water and told it to stand. '
        'It stood. "Go back," said the lord. "Make me," said the boy, and the whole river turned round and ran up the hill.')
IDEA = {"title": "The Boy Who Told The River", "wish": "a boy the water obeys"}
SPINE = {"rule": "the water obeys the boy when he is not afraid", "people": [{"name": "boy", "want": "to stay with his mother"}, {"name": "lord", "want": "the boy"}],
         "gives_up": {"what": "his voice, for one year"}, "bill": "his voice", "scenes": [{"what": "the lord comes"}] * 3}


class Ask:
    """The writer's asks, answered; `say` overrides a step."""
    def __init__(self, **say): self.log, self.say = [], say
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append({"role": role, "step": step, "system": system, "prompt": prompt})
        v = self.say.get(step)
        if v is not None: return v.pop(0) if isinstance(v, list) else v
        if step == "telling": return {"telling": TELL}
        if step == "telling_reader": return {"stop": "", "why": "", "know": "what the lord does next"}
        return {}
    def steps(self): return [c["step"] for c in self.log]


def purse():
    return CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9)


def told(tmp_path, ask, name="E1"):
    from whatifs import telling as TL
    return TL.tell(IDEA, SPINE, purse(), ask, CW.Book(name, str(tmp_path / name)))


def test_the_telling_is_one_call_with_the_idea_the_two_papers_and_who_listens_and_no_law_book(tmp_path, monkeypatch):
    from whatifs import telling as TL
    ask = Ask(); got = told(tmp_path, ask)
    assert got == TELL and ask.steps() == ["telling", "telling_reader"]
    system, prompt = ask.log[0]["system"], ask.log[0]["prompt"]
    assert TL.law() in system and "WHAT VIEWERS OF THE FILMS THAT WIN GO BACK TO" in system and "a boy the water obeys" in prompt and "to stay with his mother" in prompt and "his voice, for one year" in prompt and "WHO LISTENS" in prompt
    both = system + prompt
    for book in (CW.law(), CW.power_law(), "THE FORM OF A LINE"):
        assert book.strip()[:200] not in both
    assert "scenes" not in prompt and "the lord comes" not in prompt and len(both) - len(TL.PAID) < 4000      # 2 Jan 2027: PAID stands outside the bar, under its own (test_paid_2jan)


def test_the_direction_stands_at_its_head_when_its_file_is_there(tmp_path, monkeypatch):
    from whatifs import telling as TL
    d = tmp_path / "DIRECTION.md"; d.write_text("THE DIRECTION\nOne end.\n")
    monkeypatch.setattr(TL, "DIRECTION", str(d))
    from whatifs import direction as DIR
    monkeypatch.setattr(DIR, "PATH", str(d))      # RULES 28 (joined with V1): the telling's head and the one direction are the one file, so it stands once
    ask = Ask(); told(tmp_path, ask, "E2")
    assert ask.log[0]["system"].startswith("THE DIRECTION\nOne end.") and ask.log[0]["system"].count("THE DIRECTION") == 1 and "THE DIRECTION" not in ask.log[1]["system"]


def test_one_reader_who_knows_nothing_gets_the_telling_alone_and_one_named_place_is_told_anew_once(tmp_path):
    ask = Ask(telling_reader={"stop": "It stood.", "why": "nothing happens", "know": "does he win"}, telling_mend={"old": "It stood.", "new": "It stood like a wall, and the lord stepped back."})
    got = told(tmp_path, ask)
    assert ask.steps() == ["telling", "telling_reader", "telling_mend"] and "like a wall" in got and got == TELL.replace("It stood.", "It stood like a wall, and the lord stepped back.")
    reader = ask.log[1]
    assert reader["prompt"].startswith("ITS TITLE\n") and reader["prompt"].endswith("\n\nTHE STORY\n" + TELL) and "Where did you want to stop?" in reader["system"] and "What do you have to know now?" in reader["system"] and "TELLING" not in reader["system"] and "boy the water obeys" not in reader["system"]      # 1 Jan 2027: he hears it under its title, as the viewer does (tests/test_listener_1jan.py)
    assert "nothing happens" in ask.log[2]["prompt"] and "does he win" in ask.log[2]["prompt"]


def test_a_telling_with_nothing_named_is_not_touched_and_a_short_sentence_is_no_fault(tmp_path):
    short = "He ran. He fell. She died. The end."
    ask = Ask(telling={"telling": short}); assert told(tmp_path, ask) == short and ask.steps() == ["telling", "telling_reader"]


def test_only_a_forbidden_word_or_a_film_too_long_asks_the_telling_anew(tmp_path, monkeypatch):
    ask = Ask(telling={"telling": "Mix bleach, the lord said. " + TELL}, telling_mend={"old": "Mix bleach, the lord said. ", "new": ""})
    assert told(tmp_path, ask, "E3") == TELL and ask.steps() == ["telling", "telling_mend", "telling_reader"] and "bleach" in ask.log[1]["prompt"]
    monkeypatch.setattr(CW, "seconds", lambda: (10.0, 12.0))
    ask = Ask(telling_mend={"old": TELL, "new": "A boy told the river to stand, and it stood."})
    assert told(tmp_path, ask, "E4") == "A boy told the river to stand, and it stood." and ask.steps() == ["telling", "telling", "telling_mend", "telling_reader"] and "TOO LONG" in ask.log[1]["prompt"] and "too long" in ask.log[2]["prompt"]      # RULES 47: told again shorter first; one place only when that brought nothing


# ------------------------------------------------------------------ the paper divides exactly those words
def paper_of(*says, **who):
    return {"lines": [{"say": s, "who": who.get(str(i), ""), "place": "river", "seen": "the water stands"} for i, s in enumerate(says)], "chapters": []}


def test_the_paper_holds_every_word_once_and_none_changed():
    from whatifs import telling as TL
    good = ["A mother had one night left", "with her boy.", "The river lord wanted him by dawn,", "and nobody in the town dared say no to him.",
            "So the boy, who could not even swim, walked into the water and told it to stand.", "It stood.", "Go back,", "said the lord.", "Make me,", "said the boy, and the whole river turned round and ran up the hill."]
    lines = paper_of(*good)["lines"]; assert TL.faults(TELL, lines) == []
    lost = [dict(l) for l in lines]; lost[4] = dict(lost[4], say="So the boy walked into the water and told it to stand.")
    F = TL.faults(TELL, lost); assert F and "who could not even swim" in F[0]
    fixed = TL.fit(TELL, lost)
    assert TL.faults(TELL, fixed) == [] and [l["say"] for l in fixed] == good and fixed[0].get("goes_on") is True and not fixed[1].get("goes_on")


def test_the_words_are_divided_not_written_and_nothing_after_rewrites_them(tmp_path, setting):
    from whatifs import telling as TL
    setting("LINECUT_ON", "FALSE")      # the older way, which stands behind the cut by code (test_linecut_1jan)
    part = lambda p: p.split("THE WORDS OF THIS ACT\n", 1)[1].split("\n\n")[0]
    class Divide(Ask):
        def __call__(self, role, prompt, **kw):
            if kw.get("step") == "words":
                self.log.append({"role": role, "step": "words", "system": kw.get("system"), "prompt": prompt})
                return {"lines": [{"say": s, "who": "", "place": "river", "seen": "the water stands"} for s in re.findall(r"[^.!?]+[.!?]+\"?|[^.!?]+$", part(prompt)) if s.strip()], "chapters": []}
            return super().__call__(role, prompt, **kw)
    ask = Divide(); book = CW.Book("E5", str(tmp_path / "E5"))
    lines, chapters = TL.paper(TELL, SPINE, purse(), ask, book)
    assert ask.steps() == ["words"] * 3 and TL.faults(TELL, lines) == []
    assert all("at its height" in c["system"] and "goes_on" in c["system"] and '"say": "at most 14 words"' not in c["system"] for c in ask.log)


def test_the_writer_with_a_telling_asks_no_step_that_rewrites_words(tmp_path, monkeypatch):
    from tests.test_comicwrite import IDEA as I, Writer
    from whatifs import telling as TL
    monkeypatch.setattr(TL, "tell", lambda idea, spine, purse, ask, book, **k: TELL)
    monkeypatch.setattr(TL, "paper", lambda text, spine, purse, ask, book: (TL.fit(text, [{"say": s, "who": "", "place": "river", "seen": "water"} for s in ("A mother had one night.", "It stood.")]), []))
    w = Writer(); got = CW.write(I, "E6", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    spine, lines = got[0], got[1]
    assert spine["telling"] == TELL and TL.faults(TELL, lines) == []
    assert not {"weak", "readers", "bored", "thumb_check", "laws", "choose", "words", "retell_mend"} & {s for _r, s in w.log}


def test_an_old_paper_without_a_telling_still_films(tmp_path, setting):
    from tests.test_comicwrite import IDEA as I, Writer
    w = Writer(); got = CW.write(I, "E7", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "a"))      # the telling unreadable: the paper is written as before
    assert "telling" not in got[0] and [s for _r, s in w.log].count("words") == 3
    setting("TELLING_ON", "FALSE"); w = Writer(); CW.write(I, "E8", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert not {"telling", "telling_reader"} & {s for _r, s in w.log}
    setting("TELLING_ON", "TRUE"); w2 = Writer(); CW.write(I, "E8", ask=w2, spent=lambda ep: 0.0, work=str(tmp_path / "b"))      # words written before the telling: it goes on as it is
    assert w2.log == []


# ------------------------------------------------------------------ C and the older rules
def test_the_shot_planners_cut_on_the_word_that_names_the_new_thing(setting):
    from whatifs import paintplan as PP, stagewrite as ST
    setting("PAINTED_ON", "TRUE")
    assert "cut on the word that names the new thing" in PP._clock_system([]) and "cut on the word that names the new thing" in ST.shots_system(set(), {})


def test_no_older_rule_asks_for_short_sentences():
    from whatifs import retell as RT, storyshort as SS
    here = lambda n: open(os.path.join(os.path.dirname(CW.__file__), "data", "story", n), encoding="utf-8").read()
    assert "short sentences" not in here("STORY_BRAIN.md") and "14 words" not in here("LONG_LAW.md").split("L11.")[0]
    assert "14 words" not in CW.LINE_FORM and "ten words" not in CW.WORDS_ASK + RT.PLAIN_LAW and "14 words" not in CW.END_ASK and "short sentence" not in RT.SECOND_MEND_ORDER
    assert "short line" not in SS.form()
    lines = [{"say": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen", "who": ""}]
    assert not any("words in one line" in f for f in CW.counts(lines, CW.estimate(lines)))


def test_an_older_paper_is_not_mended_again_for_the_reworded_point():
    marks = CW.law_marks()
    import hashlib
    old = hashlib.sha1("16. No line over 14 words, no machine phrase, no unsafe word in the voice or on a picture.".encode()).hexdigest()[:8]
    new = [x for x in CW.law().splitlines() if x.strip().startswith("16.")][0]
    had = [m for m in marks if m != hashlib.sha1(new.strip().encode()).hexdigest()[:8]] + [old]
    assert new.strip() not in CW.new_points(had)


def test_the_long_film_keeps_the_breath_through_its_pieces_and_a_kept_piece_of_before_stays(tmp_path, requests, monkeypatch):
    from whatifs import setfilm as SF
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_sent", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(CF, "_back_in", lambda *a, **k: None)
    lines = [line("The king had one night left,"), line("and the sea was already rising.", hold=1.0), line("So he called the boy."), line("SILENCE [the water, 1.0]"), line("Not tonight.", "Tom"), line("But the water came."), line("It did not stop.")]
    wd = str(tmp_path / "f"); os.makedirs(wd); p = {"id": "LONG1", "title": "t", "plan": {"form": "power"}}
    v = CF.speak(p, lines, wd, [{"name": "Tom", "voice": "HE"}])
    mine = [r["text"] for r in requests if r["voice"] == EL._voice_id("Darian")]
    assert p["swagger"] is True and len(mine) == 3 and all(t.startswith(SWAG + " ") for t in mine) and mine[2] == f"{SWAG} But the water came. It did not stop."
    u = [x for x in v["units"] if x["words"][0]["w"]]
    gap = lambda a, b: u[b]["words"][0]["s"] - u[a]["words"][-1]["e"]
    assert gap(0, 1) == pytest.approx(0.08, abs=0.02) and gap(1, 2) > 1.2 and gap(4, 5) == pytest.approx(0.2, abs=0.03) and u[4]["take"] == u[5]["take"]
    with open(os.path.join(wd, "voice0.json")) as f: kept = json.load(f)
    assert kept.pop("breath") is True
    with open(os.path.join(wd, "voice0.json"), "w") as f: json.dump(kept, f)
    seen = []; real = CF.pieces
    monkeypatch.setattr(CF, "pieces", lambda ls, breath=None: seen.append(breath) or real(ls, breath))
    requests.clear(); CF.speak(p, lines, wd, [{"name": "Tom", "voice": "HE"}])
    assert seen[0] is False and requests == []


def test_the_painted_teller_is_told_of_the_choice_in_the_middle_where_he_reads(tmp_path):
    """K46b (3): he never reads LONG_LAW.md, so the line stands in his own law (TELLING.md). See docs/CURRENT/SYSTEM.md."""
    ask = Ask(); told(tmp_path, ask)
    assert "choice people would argue about" in next(c["system"] for c in ask.log if c["step"] == "telling")
