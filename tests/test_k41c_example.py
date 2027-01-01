"""JOB K41c: the teller is shown one finished telling of ours as the measure, and takes nothing of what it tells. Offline, made-up tellings only."""
import os

import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, setplan as SPL, telling as TL
from tests.test_comicfilm import NOW, road      # noqa: F401  the offline road of a comic film
from tests.test_telling_29dec import IDEA

HEADING = "HOW WELL IT CAN BE DONE"
KETTLE = ("I told my kettle to wait, and for nine long years it waited for Brenna without making one sound. "
          "My mother grew grey beside it and asked me every evening why the water never boiled when she wanted her tea. "
          "Tonight Brenna is ill and wants one cup, and I have forgotten the word that made it stop.")
STAIRS = ("She counted every stair down to the harbour, and each stair she counted was gone when she looked back. "
          "The old men laughed at her until the whole quay stood in the air with nothing under it. "
          "She stopped at one, because her son sat on it and would not move.")
LAMPS = ("We lit one lamp for every lie, and by winter the town was so bright that nobody could sleep. "
         "The baker was the first to tell the truth, only so that he could close his eyes. "
         "My own lamp is still burning, and you are the one person who knows why.")
NEW = ("I shut my eyes and the whole town forgot my face. "
       "My sister walked past me at the door and asked a stranger for help. "
       "By night I had to choose which of them I would make remember.")
FILM = dict(IDEA, tell_kind="POWER")


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE")
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)


def row(iid, told, kind="LOVE", title="What If Your Kettle Waited For You", note=""):
    d = {"title": title, "told": told, **({"tell_kind": kind} if kind else {})}
    SPL._row(CF.IDEA, iid, NOW, json=SPL._js(d), note=note)


def film(fid, idea="", example="", share=None, views=900):
    SPL._row(CF.PAPER, fid, NOW, json=SPL._js({"id": fid, "idea": idea, **({"example": example} if example else {})}))
    if share is not None: core.store().append("Analytics", [{"episode_id": fid, "avg_view_pct": share, "views": views}])


class Ask:
    def __init__(self, story=NEW, mend=None): self.log, self.story, self.mend = [], story, mend or {}
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append({"step": step, "system": system, "prompt": prompt})
        if step == "telling": return {"telling": self.story}
        if step == "telling_reader": return {"stop": "", "why": "", "know": "", "clear": True, "stay": True}
        if step == "telling_mend": return self.mend
        return {}
    def steps(self): return [c["step"] for c in self.log]
    def of(self, step): return next(c for c in self.log if c["step"] == step)


def told(tmp_path, ask, name="E1", idea=FILM):
    book = CW.Book(name, str(tmp_path / name)); got = TL.tell(idea, {}, CW.Purse(name, lambda ep: 0.0, 0, 1e9), ask, book)
    return got, book


def seen(ask): return [t for t in (KETTLE, STAIRS, LAMPS) if t in ask.of("telling")["prompt"]]


# ------------------------------------------------------------------ 1. the example
def test_the_teller_gets_one_finished_telling_whole_after_everything_else_and_nobody_else_does(tmp_path):
    row("CI-A", KETTLE); ask = Ask(); told(tmp_path, ask)
    said = ask.of("telling")["prompt"]
    assert HEADING in said and said.endswith(KETTLE) and said.index(HEADING) > said.index("WHO LISTENS")
    assert KETTLE not in ask.of("telling")["system"] and all(HEADING not in c["system"] + c["prompt"] for c in ask.log if c["step"] != "telling")


def test_nothing_on_the_tab_sends_nothing_and_breaks_nothing(tmp_path):
    SPL._row(CF.IDEA, "CI-N", NOW, json=SPL._js({"title": "An Idea Without A Telling"})); ask = Ask(); got, _ = told(tmp_path, ask)
    assert got == NEW and HEADING not in ask.of("telling")["prompt"] and "telling_mend" not in ask.steps()


def test_a_telling_told_again_for_its_length_does_not_carry_the_example(tmp_path, monkeypatch):
    row("CI-A", KETTLE); monkeypatch.setattr(TL, "shortest_words", lambda: 10 ** 6); ask = Ask(); told(tmp_path, ask)
    calls = [c["prompt"] for c in ask.log if c["step"] == "telling"]
    assert len(calls) > 1 and KETTLE in calls[0] and all(KETTLE not in c for c in calls[1:])


# ------------------------------------------------------------------ 2. which one
@pytest.mark.parametrize("title", ["One", "Two", "Three", "Four", "Five"])
def test_never_one_of_the_same_kind_as_the_film(tmp_path, title):
    row("CI-S", KETTLE, "POWER"); row("CI-U", LAMPS, ""); row("CI-O", STAIRS, "", note="kind wish")
    ask = Ask(); told(tmp_path, ask, title, dict(FILM, title=title))
    assert seen(ask) == [STAIRS]


def test_never_the_one_shown_to_the_last_two_films(tmp_path):
    row("CI-A", KETTLE); row("CI-B", STAIRS); row("CI-C", LAMPS)
    film("SC-0", example="CI-C"); film("SC-1", example="CI-A"); film("SC-2", example="CI-B")
    ask = Ask(); told(tmp_path, ask)
    assert seen(ask) == [LAMPS]


def test_the_film_whose_viewers_stayed_best_goes_first_when_our_numbers_are_on_record(tmp_path):
    row("CI-A", KETTLE); row("CI-B", STAIRS); row("CI-C", LAMPS)
    film("SC-A", "CI-A", share=31); film("SC-B", "CI-B", share=47); film("SC-C", "CI-C", share=90, views=20)      # twenty views say nothing yet
    for title in ("One", "Two", "Three", "Four"):
        ask = Ask(); told(tmp_path, ask, title, dict(FILM, title=title)); assert seen(ask) == [STAIRS], title


def test_without_numbers_each_film_meets_another_one_and_the_same_film_the_same(tmp_path):
    row("CI-A", KETTLE); row("CI-B", STAIRS); row("CI-C", LAMPS); got = {}
    for n, title in enumerate(("One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight")):
        ask = Ask(); told(tmp_path, ask, f"a{n}", dict(FILM, title=title)); again = Ask(); told(tmp_path, again, f"b{n}", dict(FILM, title=title))
        assert seen(ask) == seen(again) and len(seen(ask)) == 1; got[title] = seen(ask)[0]
    assert len(set(got.values())) > 1


def test_the_id_shown_is_kept_on_the_films_paper(road, monkeypatch, setting):      # noqa: F811
    setting("PAINTED_ON", "FALSE"); row("CI-A", KETTLE); ask = Ask()      # the road's own money holds an unpainted film's writing

    class Killed(BaseException): pass

    def writing(plan, ep, ask_=None, spent=None, keep=0, stop=0, work=None, **k):
        TL.tell(dict(plan, tell_kind="POWER"), {}, CW.Purse(ep, spent, keep, 1e9), ask, CW.Book(ep, work)); raise Killed
    monkeypatch.setattr(CW, "run", writing)
    with pytest.raises(Killed): CF.run(NOW)
    assert KETTLE in ask.of("telling")["prompt"] and CF.current().get("example") == "CI-A"


def test_a_telling_already_kept_is_given_no_example_afterwards(tmp_path):
    ask = Ask(); _, book = told(tmp_path, ask); os.remove(book.file("example", ".json"))      # as a book written before this looks
    row("CI-A", KETTLE); again = Ask(); told(tmp_path, again)
    assert again.steps() == [] and not book.has("example")


# ------------------------------------------------------------------ 3. the guard
def test_eight_words_in_a_row_of_the_example_are_told_anew_once_with_the_place_named(tmp_path):
    row("CI-A", KETTLE, title="Nothing"); run = "My mother grew grey beside it and asked me"
    ask = Ask(f"{NEW} {run} why.", {"old": f"{run} why.", "new": "My aunt sat there and wondered."}); got, _ = told(tmp_path, ask)
    assert ask.steps().count("telling_mend") == 1 and run in ask.of("telling_mend")["prompt"].split("THE STORY")[0]
    assert got == f"{NEW} My aunt sat there and wondered."


def test_seven_words_in_a_row_are_no_copy(tmp_path):
    row("CI-A", KETTLE, title="Nothing"); ask = Ask(f"{NEW} He left and asked me every evening why the sun was late."); got, _ = told(tmp_path, ask)
    assert "telling_mend" not in ask.steps() and got == ask.story


def test_the_heros_name_is_caught_and_changed_wherever_it_stands(tmp_path):
    row("CI-A", KETTLE, title="Nothing")
    ask = Ask(f"{NEW} I called Brenna. Then Brenna looked at me.", {"old": "Brenna", "new": "Odile"}); got, _ = told(tmp_path, ask)
    assert ask.steps().count("telling_mend") == 1 and "Brenna" in ask.of("telling_mend")["prompt"].split("THE STORY")[0]
    assert "Brenna" not in got and got.count("Odile") == 2


def test_the_thing_of_its_title_is_caught_but_not_when_the_film_is_about_it_itself(tmp_path):
    row("CI-A", KETTLE); story = f"{NEW} Even the kettle forgot me."
    ask = Ask(story, {"old": "Even the kettle forgot me.", "new": "Even the dog forgot me."}); got, _ = told(tmp_path, ask)
    assert "kettle" in ask.of("telling_mend")["prompt"].split("THE STORY")[0] and got == f"{NEW} Even the dog forgot me."
    own = Ask(story); told(tmp_path, own, "E2", dict(FILM, wish="a kettle that knows me"))
    assert "telling_mend" not in own.steps()


def test_after_the_one_new_telling_it_stands_and_holds_nothing(tmp_path):
    row("CI-A", KETTLE); ask = Ask(f"{NEW} Even the kettle forgot me.", {"old": "words that stand nowhere", "new": "x"}); got, _ = told(tmp_path, ask)
    assert got == ask.story and ask.steps().count("telling_mend") == 1


def test_no_money_for_the_new_telling_of_a_copy_stops_no_film(tmp_path):
    row("CI-A", KETTLE); ask = Ask(f"{NEW} Even the kettle forgot me.")

    class Poor(CW.Purse):
        def call(self, asked, step, system, prompt, role=None):
            if step == "telling_mend": raise CW.Held("money: no room for this call")
            return super().call(asked, step, system, prompt, role)
    got = TL.tell(FILM, {}, Poor("E1", lambda ep: 0.0, 0, 1e9), ask, CW.Book("E1", str(tmp_path / "E1")))
    assert got == ask.story


# ------------------------------------------------------------------ 5. a telling that came with its idea
def test_a_telling_that_came_with_its_idea_is_shown_no_example_and_stands_word_for_word(tmp_path):
    row("CI-A", KETTLE)
    for fid, as_is, asked in (("G1", True, []), ("G3", False, ["telling_reader"])):      # since 1 Jan 2027 a given telling takes the listener's road once, unless it came "as it is" (telling.first)
        ask = Ask(); book = CW.Book(fid, str(tmp_path / fid))
        got = TL.first(dict(FILM, told=STAIRS, as_is=as_is), [], CW.Purse(fid, lambda ep: 0.0, 0, 1e9), ask, book)
        assert got == STAIRS and ask.steps() == asked and not book.has("example"), fid


def test_a_refused_given_telling_is_never_shown_to_itself(tmp_path):
    row("CI-A", KETTLE); ask = Ask(); told(tmp_path, ask, "G2", dict(FILM, told=KETTLE))
    assert HEADING not in ask.of("telling")["prompt"]
