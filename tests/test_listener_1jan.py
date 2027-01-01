"""1 Jan 2027, THE LISTENER HEARS THE STORY UNDER ITS TITLE and every answer of his is used; the room left is counted; his score goes on the paper. Offline, made-up stories only."""
import json, pytest
from whatifs import badrule as BR, comicfilm as CF, comicwrite as CW, core, telling as TL, tellkind as TK

TITLE = "What If Your Kettle Sang At Every Lie?"
IDEA = {"title": TITLE, "wish": "to know who lies", "tell_kind": "WISH"}
STORY = " ".join(f"He walks on and she sees the kettle at {k}." for k in range(158))      # ten words a sentence
FINE = {"stop": "", "why": "", "know": "", "clear": True, "stay": True, "me": "", "kids": "", "promise": 1, "turn": 14}


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE"); monkeypatch.setattr(TL, "shortest_words", lambda: 1400); monkeypatch.setattr(TL, "least_words", lambda: 1200); monkeypatch.setattr(TL, "too_long_words", lambda: 1650)


def parts(): return TL._stretches(STORY)
def rows(**odd): return [dict({"n": k, "got": "a deed", "want": "the next", "new": True}, **odd.get(f"s{k}", {})) for k in range(1, len(parts()) + 1)]
def sung(n, k): return " ".join(f"The kettle sang for {n} and nobody dared lie." for _ in range(k))


class Ask:
    """reads: what each listener answers; anew: {stretch: words} of every mend, or a callable(prompt)."""
    def __init__(self, *reads, anew=None, place=None): self.log, self.reads, self.anew, self.place = [], list(reads), anew, place or {}
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append({"step": step, "system": system, "prompt": prompt})
        if step == "telling": return {"telling": STORY}
        if step == "telling_reader": return dict(FINE, **{"stretches": rows(), **self.reads.pop(0)})
        if step == "openings": return {"openings": ["The kettle sang before he had even opened his mouth. " + "He looked at it and it looked back at him. " * 2] * 4}
        if step == "openings_pick": return {"stay": next(l.split(".")[0] for l in prompt.splitlines() if "even opened his mouth" in l), "why": "it sings"}
        if step == "telling_mend": return dict({"old": "", "new": "", **self.place}, **({"stretches": [{"n": n, "new": t} for n, t in self.anew.items()]} if self.anew else {}))
        return {}
    def steps(self): return [c["step"] for c in self.log]
    def of(self, step, k=0): return [c for c in self.log if c["step"] == step][k]


def told(tmp_path, ask, name="L1", idea=IDEA):
    book = CW.Book(name, str(tmp_path / name)); return TL.tell(idea, {}, CW.Purse(name, lambda ep: 0.0, 0, 1e9), ask, book), book


# ------------------------------------------------------------------ what he hears and is asked
def test_the_listener_hears_the_title_above_the_story_and_is_asked_the_three_new_questions(tmp_path):
    ask = Ask({}); got, _b = told(tmp_path, ask); said = ask.of("telling_reader")
    assert said["prompt"].startswith(f"ITS TITLE\n{TITLE}\n\nTHE STORY\n[1] ") and got == STORY and ask.steps() == ["telling", "telling_reader"]
    for k in ('"me": null when it was you to the end, else {"place": "the ONE place where it stopped being YOU and became somebody else\'s story, copied exactly"', '"promise"', '"turn"', "or where somebody under 18 is in danger or in love", "nothing of this story but its title"): assert k in said["system"], k
    assert TL.mark() == "ab6f1772", "the law of telling is not changed by a letter: no waiting story is told and paid again"


def test_the_openings_run_before_the_listener_and_he_hears_the_one_that_stands(tmp_path, setting):
    """The openings are heard in both orders since 1 Jan 2027 (telling._both), here and below."""
    setting("OPENINGS_ON", "TRUE"); ask = Ask({}); got, _b = told(tmp_path, ask)
    assert ask.steps() == ["telling", "openings", "openings_pick", "openings_pick", "telling_reader"] and got.startswith("The kettle sang before") and "[1] The kettle sang before" in ask.of("telling_reader")["prompt"]


def test_a_story_whose_listener_has_heard_it_already_keeps_the_order_it_was_begun_in(tmp_path, setting):
    setting("OPENINGS_ON", "TRUE"); book = CW.Book("OLD", str(tmp_path / "OLD")); p = CW.Purse("OLD", lambda ep: 0.0, 0, 1e9)
    book.get("telling", p, lambda: STORY); book.get("telling_read", p, lambda: {"stop": "", "why": "", "know": "", "clear": True, "stay": True}); ask = Ask(); got, _b = told(tmp_path, ask, "OLD")
    assert ask.steps() == ["openings", "openings_pick", "openings_pick"] and got.startswith("The kettle sang before") and told(tmp_path, Ask(), "OLD")[0] == got


# ------------------------------------------------------------------ every answer is used
def test_a_stretch_after_which_he_wants_nothing_is_told_anew_but_never_the_last_one(tmp_path):
    n = len(parts()); ask = Ask({"stretches": rows(s4={"want": ""}, **{f"s{n}": {"want": ""}})}, {}, anew={4: sung("tea", 9)}); got, _b = told(tmp_path, ask); said = ask.of("telling_mend")["prompt"]
    assert ask.steps() == ["telling", "telling_reader", "telling_mend", "telling_reader"] and "STRETCH 4 left the listener wanting nothing next (he got: a deed)" in said and f"STRETCH {n}" not in said
    assert parts()[3] not in got and "sang for tea" in got and parts()[4] in got


def test_a_title_that_comes_true_late_tells_the_first_stretch_anew(tmp_path):
    for name, v, where in (("P3", 3, "only in stretch 3"), ("P0", None, "nowhere")):
        ask = Ask({"promise": v}, {}, anew={1: sung("tea", 9)}); got, _b = told(tmp_path, ask, name); said = ask.of("telling_mend")["prompt"]
        assert "STRETCH 1. At its end the title had not come true yet" in said and where in said and got.startswith("The kettle sang for tea") and parts()[1] in got
    ask = Ask({"promise": 1}); told(tmp_path, ask, "P1"); assert "telling_mend" not in ask.steps()


def test_where_it_stopped_being_him_is_told_anew_and_never_stops_a_film(tmp_path, monkeypatch):
    place = "He walks on and she sees the kettle at 90."; new = "You pick it up and it burns you."; monkeypatch.setattr(BR, "advice", lambda *_a: False)
    ask = Ask({"me": place}, {"me": place}, place={"old": place, "new": new}); got, _b = told(tmp_path, ask); said = ask.of("telling_mend")["prompt"]
    assert f"Here it stopped being the listener's own story: {place} Tell it so that he does it, wants it or loses it himself." in said and new in got and place not in got
    assert ask.steps() == ["telling", "telling_reader", "telling_mend", "telling_reader", "telling_mend"], "one mend, one second listener, his place once more, then it is told"


def test_no_great_turn_or_one_in_the_first_third_gives_one_of_the_last_stretches_a_turn(tmp_path):
    n = len(parts()); last, before = str(n - 1), str(n - 2)
    for name, v in (("T0", None), ("T2", 2)):
        ask = Ask({"turn": v}, {}, anew={int(before): sung("tea", 9), int(last): sung("two", 9)}); got, _b = told(tmp_path, ask, name); said = ask.of("telling_mend")["prompt"]
        assert "NO GREAT TURN" in said and f"STRETCH {last}: " in said and "STRETCH 2: " not in said and "sang for tea" in got and "sang for two" not in got, "one stretch alone gets it, also when he told two"
    ask = Ask({"turn": n - 1}); told(tmp_path, ask, "T9"); assert "telling_mend" not in ask.steps()


def test_what_the_second_listener_names_is_mended_once_heard_once_more_and_nobody_mends_after_that(tmp_path):
    first, second = rows(s2={"new": False}), rows(s7={"new": False}); mends = iter(({2: sung("tea", 9)}, {7: sung("milk", 9)}))
    ask = Ask({"stretches": first}, {"stretches": second}, {"stretches": rows(s9={"new": False})}); real = Ask.__call__
    def go(role, prompt, step="", **kw):
        if step == "telling_mend": ask.anew = next(mends)
        return real(ask, role, prompt, step=step, **kw)
    got, book = told(tmp_path, go); assert ask.steps() == ["telling", "telling_reader", "telling_mend", "telling_reader", "telling_mend", "telling_reader"]      # mend 1: the last mend is heard too; what he names then costs nothing more
    assert "sang for tea" in got and "sang for milk" in got and parts()[2] in got, "the mend made first stands where the second one touches nothing"
    again = Ask(); assert told(tmp_path, again)[0] == got and again.log == [], "a later job pays nothing and tells the same words"


def test_the_last_mend_is_an_extra_no_stop_for_money_holds_the_film(tmp_path):
    ask = Ask({"stretches": rows(s2={"new": False})}, {"stretches": rows(s7={"new": False})}, anew={2: sung("tea", 9)}); real = Ask.__call__
    def go(role, prompt, step="", **kw):
        if step == "telling_mend" and ask.steps().count("telling_mend"): raise CW.Held("money: the stop of this film")
        return real(ask, role, prompt, step=step, **kw)
    got, _b = told(tmp_path, go); assert "sang for tea" in got and parts()[6] in got


# ------------------------------------------------------------------ JOB 100 (a): the room left
def test_the_mend_is_told_how_much_room_is_left_and_never_a_negative_number():
    for n, said in ((1600, "at most 50 words longer than it was"), (1650, "no longer than it was"), (1690, "at least 40 words shorter than it was")):
        got = TL._room("word " * n); assert said in got and f"The story has {n} words, the film holds at most 1650" in got and "-" not in got


def test_mends_that_fit_stay_when_all_of_them_together_would_be_too_long(monkeypatch):
    n = len(STORY.split()); monkeypatch.setattr(TL, "too_long_words", lambda: n + 25); ps = parts(); longer = {str(k): ps[k - 1] + " And then the kettle sang so loud that the whole street came." for k in (2, 5, 8)}
    got = TL._anew(STORY, {"stretches": longer}, {"2", "5", "8"}); assert len(got.split()) == n + 24 and longer["2"] in got and longer["5"] in got and longer["8"] not in got and ps[7] in got


def test_the_teller_hears_the_middle_of_its_own_length_as_his_aim(tmp_path):      # 2 Jan 2027: each story has a length of its own (telling.aim), no longer the same middle for all
    ask = Ask({}); told(tmp_path, ask); said = ask.of("telling")["system"]; assert sum(f"it runs {a} to {b} words" in said and f"Aim at about {(a + b) // 2} words." in said for a, b in TL.aims()) == 1


# ------------------------------------------------------------------ our last films: the same words, the same ending
def test_words_and_endings_of_our_last_films_are_named_to_a_mend_that_runs_anyway(tmp_path, monkeypatch):
    old = "Nobody in that town ever drank tea alone after that night. And the kettle never sang again."; monkeypatch.setattr(TL, "_past", lambda ep: [old])
    assert TL._again("He said nobody in that town ever drank tea with him. She laughed. And his kettle never sang again.", [old]) == [("the same words stand in one of our last films", "He said nobody in that town ever drank tea with him."), ("it ends as one of our last films ended", "And his kettle never sang again.")]
    assert TL._again("She laughed.", []) == [] and TL._again("She laughed at him.", [old]) == []
    ask = Ask({"stretches": rows(s4={"new": False})}, {}, anew={4: sung("tea", 9)}); told(tmp_path, ask); assert "HOW OUR LAST FILMS ENDED" in ask.of("telling_mend")["prompt"] and "- And the kettle never sang again." in ask.of("telling_mend")["prompt"]
    quiet = Ask({}); told(tmp_path, quiet, "Q"); assert quiet.steps() == ["telling", "telling_reader"], "it buys no call of its own"


def test_the_last_stories_are_read_from_their_ideas_else_from_the_films_record(monkeypatch):
    from whatifs import setplan as SPL; now = core.parse_iso("2027-01-01T00:00:00Z")
    SPL._row(CF.IDEA, "CI-1", now, json=json.dumps({"title": "A", "told": "He lied. It sang."})); SPL._row(CF.PAPER, "SC1", now, json=json.dumps({"id": "SC1", "idea": "CI-1", "opened": "He lied."})); SPL._row(CF.PAPER, "SC2", now, json=json.dumps({"id": "SC2", "idea": "CI-2", "opened": "She sang."})); SPL._row(CF.PAPER, "SC3", now, json=json.dumps({"id": "SC3", "idea": "CI-1"}))
    monkeypatch.setattr(CF, "paper_of", lambda fid: {"paper": {"telling": "She sang. It lied."}} if fid == "SC2" else None)
    assert TL._past("SC3") == ["She sang. It lied.", "He lied. It sang."]


# ------------------------------------------------------------------ the score on the paper
def test_the_score_is_a_whole_number_of_ten_and_missing_when_nobody_listened():
    ok = {"clear": True, "stay": True, "stretches": {}, "promise": 1}; assert TL.score(ok) == 10
    for change, n in (({"stay": False}, 7), ({"clear": False}, 7), ({"stretches": {"2": "x"}}, 9), ({"promise": 3}, 9), ({"promise": None}, 9), ({"stay": False, "clear": False, "promise": None, "stretches": {str(k): "x" for k in range(9)}}, 0)): assert TL.score(dict(ok, **change)) == n and type(TL.score(dict(ok, **change))) is int, change
    for none in ("", None, {}, {"stop": "", "why": ""}): assert TL.score(none) is None


def test_the_paper_carries_the_score_of_the_telling_that_was_kept(tmp_path):
    bad = {"stay": False, "stretches": rows(s2={"new": False})}
    _t, book = told(tmp_path, Ask(bad, {}, anew={2: sung("tea", 9)})); assert TL.listened(book) == 10      # the new one was kept
    got, book = told(tmp_path, Ask({"stretches": rows(s2={"new": False})}, bad, anew={2: sung("tea", 9)}), "L2"); assert got == STORY and TL.listened(book) == 9      # the first one was kept
    empty = CW.Book("L3", str(tmp_path / "L3")); assert TL.listened(empty) is None
