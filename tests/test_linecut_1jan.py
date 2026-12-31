"""1 Jan 2027: a told film is cut into its lines by our own code, and the writer is asked once for the whole film what each line shows (whatifs/linecut.py). Offline: made-up stories, fake answers."""
import json, re
import pytest
from whatifs import comicwrite as CW, core, linecut as LC, telling as TL

TOLD = ('The kettle sang at eleven, and it sang whenever somebody lied. I was the smallest cup on the shelf, so I heard it all.\n\n'
        'The baker came in with snow on his hat and flour on both of his sleeves and he sat down at the long table by the window. "Only one beer," he said. The kettle sang.\n\n'
        'His wife put down her spoon. "How many, Peter Van Houten?" "Four."\n\nNothing. Quiet. The kettle stood there... and it did not sing.\n\n'
        'He had paid two hundred and forty crowns for that kettle, 3 years ago, at a fair in Saint Mary. And when he looked up again she was laughing.\n\n'
        'She took the kettle off the fire, carried it out into the yard, and threw it over the wall. That was the end of it. Or so we thought.')
SPINE = {"want": "a quiet evening", "rule": "the kettle sings at a lie", "people": [{"name": "Baker"}, {"name": "Wife"}], "scenes": [{"what": "the kettle sings"}]}


def purse(): return CW.Purse("LC1", spent=lambda ep: 0.0)
def bare(t): return "".join(re.sub('["\u201c\u201d]', "", t).split())
def at(lines, words): return next(i for i, l in enumerate(lines, 1) if l["say"].startswith(words))


def answer(lines, **more):
    """A whole answer to these numbered lines."""
    d = {"pictures": [{"n": i, "seen": f"picture {i}: somebody does something", **({"place": "kitchen", "face": "sly", "felt": "wonder"} if i == 1 else {})} for i in range(1, len(lines) + 1, 2)],
         "who": {str(i): "Baker" for i, l in enumerate(lines, 1) if l["quote"]}, "lands": [], "chapters": [{"name": "Tea for One", "line": 1}]}
    d.update(more); return d


class Ask:
    """The writer: "look" is answered from the numbered lines, "words" the older way."""
    def __init__(self, look=None): self.look, self.log = look, []
    def __call__(self, role, prompt, system="", max_tokens=0, step="", **kw):
        self.log.append({"step": step, "system": system, "prompt": prompt, "role": role})
        if step == "look": return self.look if self.look is not None else answer(LC.cut(TOLD))
        said = prompt.split("THE WORDS OF THIS ACT\n", 1)[1].split("\n\n")[0]
        return {"lines": [{"say": s.strip(), "who": "", "place": "kitchen", "seen": "the kettle"} for s in re.findall(r"[^.!?]+[.!?]+\"?|[^.!?]+$", said) if s.strip()], "chapters": []}
    def steps(self): return [c["step"] for c in self.log]


@pytest.fixture(autouse=True)
def _on(setting):
    for k, v in (("LINECUT_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("COMIC_DRAWER", "stage")): setting(k, v)


# ------------------------------------------------------------------ the cut
def test_every_letter_of_the_telling_stands_in_the_lines_once_and_in_order():
    for text in (TOLD, TOLD.replace("\n\n", " "), TOLD.replace('"', "\u201c", 1).replace('"', "\u201d", 1), "One word.", "He said \"no\". And \"yes\"."):
        lines = LC.cut(text); assert "".join(l["say"].replace(" ", "") for l in lines) == bare(text) and LC.faults(text, lines) == [], text[:30]


def test_a_line_never_ends_inside_a_name_or_a_number_nor_on_a_word_that_leans_on_the_next():
    says = [l["say"] for l in LC.cut(TOLD)]; ends = [(a.split()[-1], b.split()[0]) for a, b in zip(says, says[1:])]
    assert any("two hundred and forty crowns" in s for s in says) and any("3 years ago" in s for s in says) and any("Saint Mary." in s for s in says) and any("Peter Van Houten?" in s for s in says)
    assert not any(a.lower() in ("the", "a", "his", "her", "at", "in", "on", "of", "and", "with", "both") for a, _b in ends)
    assert all(len(s.split()) <= LC.MOST_W + 4 for s in says)


def test_a_figures_words_stand_on_lines_of_their_own_and_a_lone_hard_word_stays_alone():
    lines = LC.cut(TOLD); q = [(l["say"], l["quote"]) for l in lines if l["quote"]]
    assert q == [("Only one beer,", 1), ("How many, Peter Van Houten?", 2), ("Four.", 3)]
    says = [l["say"] for l in lines]; assert "he said." in says and "The kettle sang." in says and "Nothing." in says and "Quiet." in says and "The kettle stood there..." in says
    assert LC.cut("He looked at the wall and at the empty yard. Gone. The kettle would never sing for him again.")[1]["say"] == "Gone."
    assert next(l for l in lines if l["say"] == "Only one beer,")["goes_on"] is True and "goes_on" not in next(l for l in lines if l["say"] == "Four.")


def test_the_cut_ends_a_line_where_an_act_ends():
    text = "He ran. He fell. She sat. She rose."; assert [l["say"] for l in LC.cut(text)] == ["He ran.", "He fell.", "She sat.", "She rose."]
    said = "She counted every spoon on the table and nobody laughed."; assert len(LC.cut(said)) < len(LC.cut(said, {4})) and LC.cut(said, {4})[0]["say"] == "She counted every spoon"


@pytest.mark.parametrize("said, never", [("The whole street came out to see what the kettle was used to say about men.", "used / to"), ("He would sell the kettle that very morning for a whole pound to anybody who wants it.", "anybody / who"),
                                         ("It had taken six men and a ladder to get it down again.", "men / and"), ("He put his coat around my sister and me before the kettle sang again.", "sister / and")])
def test_no_line_ends_where_the_voice_would_stumble(said, never):
    seven = [l["say"] for l in LC.cut("And he did what a man does who's been putting out a second cup for seven years.")]; assert seven == ["And he did what a man does", "who's been putting out a second cup for seven years."], "a line nobody can say in one breath sends the whole film the older way"
    got = " / ".join(l["say"] for l in LC.cut(said)); assert never not in got and got.replace(" / ", " ") == said


# ------------------------------------------------------------------ the one call
def test_the_whole_film_is_asked_once_with_numbers_and_no_word_is_sent_back(tmp_path):
    ask = Ask(); book = CW.Book("LC1", str(tmp_path / "LC1")); lines, chapters = TL.paper(TOLD, SPINE, purse(), ask, book)
    assert ask.steps() == ["look"] and "".join(l["say"].replace(" ", "") for l in lines) == bare(TOLD) and TL.faults(TOLD, lines) == []
    c = ask.log[0]; first = LC.cut(TOLD)[0]["say"]
    assert f"1 {first}\n" in c["prompt"] and '" Four.' in c["prompt"] and "Send no word of it back" in c["system"] and '"say"' not in LC.LOOK and "THE FORM OF A LINE:" not in c["system"]
    assert all(l["seen"] and l["place"] == "kitchen" and l["face"] == "sly" and l["felt"] == "wonder" for l in lines) and chapters == [{"name": "Tea for One", "line": 0}]
    assert all(book.has(f"told_act{a}") for a in (1, 2, 3))
    kept = [json.load(open(book.file(f"told_act{a}", ".json"), encoding="utf-8"))["result"]["lines"] for a in (1, 2, 3)]; assert sum(kept, []) == lines
    for words, mine in zip(TL.acts(TOLD), kept): assert bare(words) == "".join(l["say"].replace(" ", "") for l in mine), "an act's file holds that act's words: the older way can go on from it"
    again = Ask(); assert TL.paper(TOLD, SPINE, purse(), again, CW.Book("LC1", str(tmp_path / "LC1"))) == (lines, chapters) and again.log == [], "a second run pays nothing"


def test_who_speaks_how_and_every_mark_lands_on_its_line():
    L = LC.cut(TOLD); beer, four, sang = at(L, "Only one"), at(L, "Four."), at(L, "The kettle sang.")
    d = answer(L, tone={str(beer): "teases", str(sang): "delighted"}, hold={str(sang): 0.5}, danger=[[sang, sang + 1]], sad=[four], joke={str(beer): 2, str(four): 99}, plant={"1": "kettle"}, shown={"2": "11"}, climax=four, ask=[beer], opening={"impossible": 1, "proof": 2},
               loss=[{"n": beer, "what": "his wife's trust", "size": 6, "way": "up"}], moments=[{"n": sang, "word": "", "at": 0.2, "hit_sound": "gong"}], find={"n": 3, "what": "hat", "first_comment": "Who sees it?"}, facts={"4": "a book"})
    d["who"][str(four)] = "hero"; out = LC.read_look(L)(d)["lines"]; g = lambda n: out[n - 1]
    assert (g(beer)["who"], g(beer)["tone"], g(beer)["joke"], g(beer)["ask"], g(beer)["loss"]["size"]) == ("Baker", "teases", 2, True, 6) and g(four)["who"] == "hero" and g(four)["joke"] == 0 and g(four)["climax"] is True and g(four)["sad"] is True
    assert g(sang)["who"] == "" and g(sang)["hold"] == 0.5 and g(sang)["danger"] and g(sang + 1)["danger"] and not g(four)["danger"] and g(sang)["moment"]["hit_sound"] == "gong" and g(sang)["stake"] is True
    assert g(1)["plant"] == "kettle" and g(1)["opening"] == "impossible" and g(2)["shown"] == "11" and g(3)["find"]["what"] == "hat" and g(4)["fact"] and g(4)["source"] == "a book"


def L_seen(d, n): return [p for p in d["pictures"] if p["n"] <= n][-1:]


def test_a_deed_that_lands_inside_a_line_is_cut_free_and_the_silence_stands_before_it():
    L = LC.cut(TOLD); n = at(L, "And when he looked up"); d = answer(L, lands=[{"n": n, "from": "she was", "hold": 0.7}, {"n": at(L, "Four."), "hold": 0.9}], tone={str(n): "stunned"}, climax=n)
    got = LC.read_look(L)(d); out = got["lines"]; k = next(i for i, l in enumerate(out) if l["say"] == "she was laughing.")
    assert out[k]["strike"] is True and out[k]["climax"] is True and out[k - 1]["say"] == "And when he looked up again" and out[k - 1]["hold"] == 0.7 and out[k - 1]["goes_on"] is True and out[k - 1]["tone"] == "stunned" and not out[k]["tone"] and not out[k - 1]["strike"]
    was = next(l["seen"] for l in L_seen(d, n - 1)); assert out[k - 1]["seen"] == was != out[k]["seen"], "nobody sees the deed before its own silence: what stands before it keeps the picture before"
    f = next(i for i, l in enumerate(out) if l["say"] == "Four."); assert out[f]["strike"] and out[f - 1]["hold"] == 0.9
    assert "".join(l["say"].replace(" ", "") for l in out) == bare(TOLD) and len(out) == len(L) + 1
    late = LC.read_look(L)(answer(L, lands=[{"n": n, "from": "she was"}], chapters=[{"name": "Over the Wall", "line": at(L, "She took")}])); assert late["lines"][late["chapters"][0]["line"]]["say"].startswith("She took"), "a chapter still begins at its own line"


@pytest.mark.parametrize("spoil, why", [
    (lambda d, L: d.update(pictures=d["pictures"][:1]), "no picture of their own"),
    (lambda d, L: d["who"].pop(str(at(L, "Four."))), "say who"),
    (lambda d, L: d.update(pictures=[]), "no picture is given")])
def test_what_a_film_would_miss_is_asked_once_more(spoil, why):
    L = LC.cut(TOLD); d = answer(L); spoil(d, L)
    with pytest.raises(ValueError, match=why): LC.read_look(L)(d)


# ------------------------------------------------------------------ the older way behind it
def test_an_answer_that_cannot_be_read_twice_takes_the_older_way_and_is_not_paid_a_third_time(tmp_path):
    ask = Ask(look={"pictures": []}); book = CW.Book("LC2", str(tmp_path / "LC2")); lines, _ch = TL.paper(TOLD, SPINE, purse(), ask, book)
    assert ask.steps() == ["look", "look", "words", "words", "words"] and TL.faults(TOLD, lines) == [] and book.has("look_no")
    again = Ask(look={"pictures": []}); TL.paper(TOLD, SPINE, purse(), again, CW.Book("LC2", str(tmp_path / "LC2"))); assert again.log == []


def test_the_switch_off_a_film_half_divided_and_a_cut_that_does_not_stand_go_the_older_way(tmp_path, setting, monkeypatch):
    book = CW.Book("LC3", str(tmp_path / "LC3")); old = Ask(); act = TL.acts(TOLD)[0]
    book.get("told_act1", purse(), lambda: {"lines": [dict(CW.LINE, say=act.replace('"', ""), place="kitchen", seen="x")], "chapters": []})
    TL.paper(TOLD, SPINE, purse(), old, book); assert old.steps() == ["words", "words"]
    monkeypatch.setattr(LC, "cut", lambda text, stops=(): [{"say": "Only this.", "quote": 0}]); lost = Ask(); TL.paper(TOLD, SPINE, purse(), lost, CW.Book("LC4", str(tmp_path / "LC4"))); assert lost.steps() == ["words"] * 3
    monkeypatch.undo(); setting("LINECUT_ON", "FALSE"); off = Ask(); TL.paper(TOLD, SPINE, purse(), off, CW.Book("LC5", str(tmp_path / "LC5"))); assert off.steps() == ["words"] * 3


def test_a_stop_for_money_is_a_stop_and_not_a_reason_for_the_dearer_way(tmp_path):
    ask = Ask()
    with pytest.raises(CW.Held, match="^money:"): TL.paper(TOLD, SPINE, CW.Purse("LC6", spent=lambda ep: 1e6), ask, CW.Book("LC6", str(tmp_path / "LC6")))
    assert ask.log == []


# ------------------------------------------------------------------ what it costs, and that the desk can see it runs
def test_the_plan_counts_one_call_and_not_three(setting):
    assert CW.usual("words") == pytest.approx(CW.MORE_INR["look"]) and CW.ROLE["look"] == ("story_writer",)
    setting("LINECUT_ON", "FALSE"); assert CW.usual("words") == pytest.approx(CW.STEP_INR["words"])
    setting("LINECUT_ON", "TRUE"); setting("TELLING_ON", "FALSE"); assert CW.usual("words") == pytest.approx(CW.STEP_INR["words"]), "a film that is not told is written act by act as before"


def test_the_switch_ships_off_and_nothing_puts_it_on_by_itself(tmp_path, monkeypatch):
    from whatifs import decided as DEC
    assert core.DEFAULTS["LINECUT_ON"][0] == "FALSE" and "LINECUT_ON" not in {e["id"] for e in DEC.load()}, "the weekly check sets a listed switch back to TRUE: its row comes with the desk's yes, after a real film"
    seen = []; monkeypatch.setattr(DEC, "mark", lambda i, film="", value=True, now=None: seen.append((i, film)))
    TL.paper(TOLD, SPINE, purse(), Ask(), CW.Book("LC7", str(tmp_path / "LC7"))); assert ("LINECUT_ON", "LC1") in seen
