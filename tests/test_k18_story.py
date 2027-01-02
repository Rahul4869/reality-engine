"""STORY (job K18): what a viewer would have noticed, one test each. Offline: fake asks, made-up stories only."""
import json
import pytest
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, longlearn, lessons as LS, setplan as SPL, telling as TL, tellkind as TK
from tests.test_telling_29dec import Ask, IDEA, SPINE, TELL, purse


@pytest.fixture(autouse=True)
def _on(monkeypatch, setting):
    for k in ("TELLING_ON", "TELL_KINDS_ON", "PAINTED_ON"): setting(k, "TRUE")
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)      # the made-up tellings are a few lines long


def _book(tmp_path, name): return CW.Book(name, str(tmp_path / name))


def _first(tmp_path, name, idea=IDEA, **say):
    ask = Ask(**say); got = TL.first(idea, [], purse(), ask, _book(tmp_path, name)); return got, ask


def _film(fid, ts, title, **more):
    SPL._row(CI.REC, fid, None, ts=ts, json=json.dumps({"title": title}))
    if more: SPL._row(CF.PAPER, fid, None, ts=ts, json=json.dumps(dict({"id": fid}, **more)))


# 1 -------------------------------------------------------------- the day the telling cannot be read
def test_a_telling_nobody_could_read_is_asked_once_more_with_the_plot_and_the_film_is_not_stitched(tmp_path):
    ask = Ask(telling=[{}, {}, {"telling": TELL}]); book = _book(tmp_path, "A1")
    assert TL.first(IDEA, [], purse(), ask, book) == ""
    assert TL.tell(IDEA, SPINE, purse(), ask, book) == TELL
    assert ask.steps().count("telling") == 3
    assert TL.tell(IDEA, SPINE, purse(), ask, book) == TELL and ask.steps().count("telling") == 3      # kept: paid once


def test_the_second_go_at_a_telling_stops_no_film_for_money(tmp_path):
    ask = Ask(telling=[{}, {}]); book = _book(tmp_path, "A2"); assert TL.first(IDEA, [], purse(), ask, book) == ""
    assert TL.tell(IDEA, SPINE, CW.Purse("E1", spent=lambda ep: 100.0, keep=0, stop=1), ask, book) == ""


# 2 -------------------------------------------------------------- film 60 is not film 59 again
def test_the_teller_hears_how_our_last_films_began_and_is_asked_for_another_one(tmp_path):
    for n in range(12): _film(f"SC{n:02d}", f"2026-11-{n + 1:02d}T00:00:00Z", f"What If You Lived Film {n:02d}", opened=f"I woke up on the roof of day {n:02d}.")
    _film("E1", "2026-12-20T00:00:00Z", "What If This Very Film", opened="Never me.")
    got, ask = _first(tmp_path, "B1"); prompt = ask.log[0]["prompt"]
    assert got == TELL and all((f'It began: "I woke up on the roof of day {n:02d}."' in prompt) == (n > 6) for n in range(12)) and "Never me" not in prompt and "Lived Film 11" in prompt and "Lived Film 02" in prompt
    assert "Film 01" not in prompt and "This Very Film" not in prompt and prompt.index("Film 11") < prompt.index("Film 02")
    assert "unlike every one of them" in prompt


def test_the_memory_of_our_films_stays_short_however_long_their_words(tmp_path):
    for n in range(12): _film(f"SC{n:02d}", f"2026-11-{n + 1:02d}T00:00:00Z", "What If You " + "Waited Very Long " * 5 + f"{n:02d}", opened="And then " * 30)
    block = next(p for p in _first(tmp_path, "B2")[1].log[0]["prompt"].split("\n\n") if p.startswith("OUR LAST FILMS"))
    assert len(block) <= 720 and "11" in block


def test_the_first_sentence_is_read_over_the_shots_it_runs_through():
    lines = [{"say": "The night the sea stood up,", "who": ""}, {"say": "I was selling fish. Nobody ran.", "who": ""}]
    assert TL.opened(lines) == "The night the sea stood up, I was selling fish."


# 3 -------------------------------------------------------------- another hero than last time
def test_the_plot_of_a_told_story_names_its_hero_and_the_next_teller_reads_it_in_words(tmp_path, monkeypatch):
    seen = []

    def ask(role, prompt, system="", **kw):
        seen.append(prompt); raise CW.Away("stop here: only the question is looked at")
    with pytest.raises(CW.Away): CW.spine_step(dict(IDEA, told_now=TELL), purse(), ask, _book(tmp_path, "C1"))
    assert '"hero_kind"' in seen[0] and "THE LAST FOUR HEROES" not in seen[0]      # the story is told: who he is, never another one
    monkeypatch.setattr(CW, "_hero_history", lambda ep="": [{"age": "adult", "sex": "him", "day": "baker", "home": "a harbour town"}])
    _got, told = _first(tmp_path, "C2"); prompt = told.log[0]["prompt"]
    assert "adult him, baker, a harbour town" in prompt and "{'age'" not in prompt


# 4 -------------------------------------------------------------- what our own viewers did
def test_a_full_lesson_book_does_not_crowd_out_what_our_own_films_showed(monkeypatch):
    monkeypatch.setattr(LS, "writer_lines", lambda **kw: [f"book {n}" for n in range(12)])
    monkeypatch.setattr(longlearn, "lines", lambda n=8: [f"our viewers left {k}" for k in range(8)])
    got = CW.learned().splitlines()[1:]
    ours = [x for x in got if x.startswith("our viewers left")]      # joined with K21's second pass: four places stay for what is proven, ours take the rest
    assert len(got) == 12 and ours[:4] == [f"our viewers left {k}" for k in range(4)] and len(ours) == 8 and "book 0" in got


def test_a_thin_lesson_book_leaves_every_line_of_our_films(monkeypatch):
    monkeypatch.setattr(LS, "writer_lines", lambda **kw: ["book 0"])
    monkeypatch.setattr(longlearn, "lines", lambda n=8: [f"our viewers left {k}" for k in range(8)])
    assert len(CW.learned().splitlines()[1:]) == 9


# 5 -------------------------------------------------------------- a love story is not ordered as a fight
def test_what_every_film_is_told_orders_no_power_fight():
    for_all = TL.law() + TK._text().split("## POWER")[0]
    for word in ("POWER LET LOOSE", "MIGHTY", "HERO STAYS COOL", "a god ", "Greatness", "Laughter, then dread"):
        assert word not in for_all, word
    assert "BE the calm one" in TK.blocks()["POWER"] and "HE IS CALM; THE OTHERS SWEAT" in CW.power_law()


# 6 -------------------------------------------------------------- the end
def test_the_end_is_the_greatest_moment_answers_the_first_sentence_and_the_teller_is_in_it():
    law = TL.law()
    assert "opens the next door" not in law and "THE END IS THE GREATEST MOMENT and answers the first sentence" in law and "ONE WHO IS IN IT" in law


# 7 -------------------------------------------------------------- the idea writer knows what we made
def test_the_idea_writer_is_shown_the_films_it_must_be_unlike():
    for n in range(20): _film(f"SC{n:02d}", f"2026-11-{n + 1:02d}T00:00:00Z", f"What If You Kept The Lighthouse Number {n:02d} For Years")
    seen = []

    def ask(role, prompt, system="", **kw):
        seen.append(prompt); return "{}"
    CI.make([{"wish": "to never be afraid"}], ask)
    assert "Lighthouse Number 19" in seen[0]
    block = next(part for part in seen[0].split("\n\n") if "Lighthouse" in part)
    assert len(block) <= 320 and "Number 00" not in block      # the newest, and short: the order grows by a few lines only


# 8 -------------------------------------------------------------- the kind is chosen first
def test_the_kind_is_asked_inside_the_one_answer_and_before_the_story(tmp_path):
    _got, ask = _first(tmp_path, "H1"); order = ask.log[0]["system"].split("STEP: THE STORY TOLD.")[1]
    assert '{"kind": ' in order and order.index('"kind"') < order.index('"telling"') and 'story as one text"} and' not in order
