"""JOB K41b: laws that never arrived now do, the technique cards of the teller, and several openings of which a listener picks one. Offline, made-up stories only."""
import json, re
import pytest
from whatifs import comicidea as CI, comicwrite as CW, core, telling as TL, wordcheck as WC
from tests.test_telling_29dec import IDEA, purse


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "OPENINGS_ON"): setting(k, "TRUE")
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)


FIRST = ("I am the boy who told the whole river to stand quite still. It stood up like a wall while my mother held the bread. "
         "The lord of the water saw it and he did not like that. ")
REST = " ".join(["Then he came for me with all his boats and I let him come."] * 6)
STORY = FIRST + REST
FOUR = ["The river stood up in front of my mother and waited for me to speak. Behind it sat the lord of the water, who wanted me by dawn. I was nine and I could not swim.",
        "Zed stop, I said, and the river did it. My mother dropped the bread. Across the wall of water the lord was already counting his boats and looking at our house.",
        "My mother says the river never listens to anybody. It listened to me at supper, all of it at once, and the lord of the water heard every word from his chair.",
        "You have never seen a river hold its breath. I have, because I asked it to. Then the man who owns it opened one eye and asked my mother who the child was."]


class Ask:
    """The writer's asks. pick = what the listener stays at: a word of the opening, or a reply as it is, or a function of the beginnings in the order he hears them."""
    def __init__(self, pick="Zed", openings=FOUR, story=STORY): self.log, self.pick, self.openings, self.story = [], pick, openings, story
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append({"role": role, "step": step, "system": system, "prompt": prompt, "max_tokens": max_tokens})
        if step == "telling": return {"telling": self.story}
        if step == "telling_reader": return {"stop": "", "why": "", "know": "", "clear": True, "stay": True}
        if step == "openings": return {"openings": self.openings}
        if step == "openings_pick":
            if callable(self.pick): return self.pick([t for _n, t in re.findall(r"^(\d)\. (.*)$", prompt, re.M)])
            if not isinstance(self.pick, str): return self.pick
            rows = dict(re.findall(r"^(\d)\. (.*)$", prompt, re.M))
            return {"stay": int(next(n for n, t in rows.items() if self.pick in t)), "why": "the river does it at once"}
        return {}
    def steps(self): return [c["step"] for c in self.log]
    def of(self, step): return next(c for c in self.log if c["step"] == step)


def told(tmp_path, ask, name="O1", idea=IDEA, spent=None, stop=1e9):
    p = ask.purse = CW.Purse(name, spent=spent or (lambda ep: 0.0), keep=0, stop=stop)
    return TL.tell(idea, {}, p, ask, CW.Book(name, str(tmp_path / name)))


def _all(text): return " ".join(text.split())


# ------------------------------------------------------------------ 2. several openings, the best one stays
def test_four_other_openings_are_told_and_the_one_the_listener_stays_at_opens_the_film(tmp_path):
    ask = Ask(); got = told(tmp_path, ask)
    assert ask.steps() == ["telling", "openings", "openings_pick", "openings_pick", "telling_reader"]      # the openings weighed in both orders; 1 Jan 2027: the listener hears the opening that stands
    assert _all(got) == _all(FOUR[1] + " " + REST)      # the chosen way in, then the same second passage, word for word
    writer = ask.of("openings")
    assert FIRST.strip() in writer["prompt"] and "Then he came for me" in writer["prompt"] and IDEA["title"] in writer["prompt"]
    assert "title" in writer["system"] and "first picture" in writer["system"]


def test_the_listener_reads_the_title_what_follows_and_the_five_openings(tmp_path):
    ask = Ask(); told(tmp_path, ask)
    said = ask.of("openings_pick")["prompt"]
    assert IDEA["title"] in said and all(o in said for o in FOUR) and FIRST.strip() in said
    follows = TL._cut_passage(REST)[0]; assert said.count(follows) == 1 and said.index(follows) < said.index("THE BEGINNINGS") and not any(x in said.split("THE BEGINNINGS")[1] for x in TL._sentences(REST))      # 1 Jan 2027: he chooses the one that fits, so he hears what comes after it, once and apart; what he protected stays: nobody tells him which is the old one
    assert len(re.findall(r"^\d\. ", said, re.M)) == 5 and "THE DIRECTION" not in ask.of("openings_pick")["system"]


@pytest.mark.parametrize("answer", [{}, {"stay": 9, "why": "x"}, {"stay": "the second", "why": "x"}])
def test_no_readable_answer_leaves_the_opening_and_nobody_is_asked_twice(tmp_path, answer):
    ask = Ask(pick=answer); got = told(tmp_path, ask)
    assert _all(got) == _all(STORY) and ask.steps().count("openings_pick") == 1 and ask.steps().count("openings") == 1


def heard(ask): return [re.findall(r"^\d\. (.*)$", c["prompt"], re.M) for c in ask.log if c["step"] == "openings_pick"]


@pytest.mark.parametrize("place", [0, -1, 2])
def test_a_listener_who_loves_a_place_in_the_list_chooses_nothing(tmp_path, place):
    """2 Jan 2027: always the first, always the last, always the middle, whatever stands there."""
    def loves(row): n = list(range(1, len(row) + 1)); return {"stay": n[place], "order": [n[place]] + [x for x in (n if place == 0 else n[::-1]) if x != n[place]], "why": "x"}
    ask = Ask(pick=loves); got = told(tmp_path, ask); one, two = heard(ask)
    assert two == one[::-1] and _all(one[2]) == FIRST.strip() and _all(got) == _all(STORY), "the story opens as its writer told it"


def test_two_hearings_that_differ_are_added_up_and_a_third_is_never_asked(tmp_path):
    taste = {"Zed": [1, 3], "My mother says": [3, 1], "You have never": [2, 2], "The river stood": [4, 5], "I am the boy": [5, 4]}; turn = []
    def says(row):
        turn.append(1); rank = sorted(range(len(row)), key=lambda k: next(v for w, v in taste.items() if row[k].startswith(w))[len(turn) - 1]); return {"stay": rank[0] + 1, "order": [k + 1 for k in rank], "why": "x"}
    ask = Ask(pick=says); got = told(tmp_path, ask); assert len(heard(ask)) == 2 and _all(got) == _all(FOUR[3] + " " + REST)      # three of them are equal: the one of these that keeps the rules of the first seconds, here a "you" at once (1 Jan 2027, openings_law)
    taste["You have never"] = [2, 1.5]; taste["My mother says"] = [4, 1.2]; taste["The river stood"] = [3, 5]; taste["Zed"] = [1, 5.5]; turn.clear()
    ask = Ask(pick=says); got = told(tmp_path, ask, "O5"); assert _all(got) == _all(FOUR[3] + " " + REST)      # second both times: better than one first and one last place
    turn.clear(); none = lambda row: dict(says(row), order=[]); assert _all(told(tmp_path, Ask(pick=none), "O6")) == _all(STORY)      # they differ and name no places: as it was told


def test_the_second_hearing_stays_under_the_same_eight_rupees_and_without_it_nothing_changes(tmp_path):
    rs = {"n": 100.0}
    class Dear(Ask):
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
            rs["n"] += 7.5 if step == "openings" else 0; return super().__call__(role, prompt, system, max_tokens, episode, step, **kw)
    ask = Dear(); got = told(tmp_path, ask, "O7", spent=lambda ep: rs["n"]); assert len(heard(ask)) == 1 and _all(got) == _all(STORY)
    again = Ask(); assert _all(told(tmp_path, again, "O7")) == _all(STORY) and again.steps() == []      # decided once: the paper that follows it never changes under it


def test_a_film_whose_beginning_was_picked_before_keeps_it(tmp_path):
    first = told(tmp_path, Ask(), "O8"); d = tmp_path / "O8"; old = Ask()
    (d / "openings_first.json").rename(d / "openings_first.was"); (d / "openings_second.json").rename(d / "openings_second.was"); (d / "openings_law.json").rename(d / "openings_law.was")      # nor did it know the rules of the first seconds
    import hashlib; five = sorted([FIRST.strip()] + FOUR, key=lambda o: hashlib.sha1(f"{IDEA['title']}|{o}".encode()).hexdigest())
    (d / "openings_pick.json").write_text(json.dumps({"result": {"stay": five.index(FOUR[3]) + 1, "why": "x"}, "usual": 0, "most": 0})); (d / "told_act1.json").write_text("{}")
    assert _all(told(tmp_path, old, "O8")) == _all(FOUR[3] + " " + REST) and old.steps() == [] and _all(first) != _all(STORY)


def test_the_paid_answers_are_kept_and_a_second_run_asks_nothing(tmp_path):
    ask = Ask(); first = told(tmp_path, ask); again = Ask()
    assert "openings_pick" in ask.steps() and told(tmp_path, again) == first and _all(first) != _all(STORY) and again.steps() == []


def test_an_opening_that_does_not_fit_is_never_taken(tmp_path, monkeypatch):
    long = "Zed " + "and on and on he went with it until everybody slept " * 8
    ask = Ask(openings=[long] + FOUR[1:2] + ["", FOUR[0]]); got = told(tmp_path, ask)
    assert "openings" in ask.steps() and _all(got).endswith(_all(REST)) and "and on and on" not in got


def test_the_two_calls_cost_at_most_eight_rupees_and_else_are_not_made(tmp_path, monkeypatch):
    ask = Ask(); told(tmp_path, ask)
    most = 0.0
    for step in ("openings", "openings_pick"):
        c = ask.of(step); most += CW.price(CW.ROLE[step][0], (CW._in(c["system"], c["prompt"]), c["max_tokens"] + CW.ROOMS[step]))
    assert 0 < most <= 8.0 == CW.OPENINGS_MOST_INR
    monkeypatch.setattr(CW, "OPENINGS_MOST_INR", 0.5); dear = Ask()
    assert _all(told(tmp_path, dear, "O2")) == _all(STORY) and "openings" not in dear.steps()


def test_the_films_own_stop_leaves_them_out_and_holds_nothing(tmp_path):
    gone = {"rs": 0.0}

    class Spent(Ask):
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
            if step == "telling_reader": gone["rs"] = 10 ** 6
            return super().__call__(role, prompt, system, max_tokens, episode, step, **kw)
    CW.Book("O3", str(tmp_path / "O3")).get("openings_early", CW.Purse("O3", lambda ep: 0.0, 0, 1e9), lambda: False)      # a story begun before 1 Jan 2027: its listener comes first
    ask = Spent(); got = told(tmp_path, ask, "O3", spent=lambda ep: gone["rs"], stop=1000)
    assert _all(got) == _all(STORY) and "openings" not in ask.steps() and any("openings" in x for x in ask.purse.left)


def test_switched_off_the_story_is_told_as_before(tmp_path, setting):
    setting("OPENINGS_ON", "FALSE"); ask = Ask(); got = told(tmp_path, ask)
    assert _all(got) == _all(STORY) and ask.steps() == ["telling", "telling_reader"]
    assert core.DEFAULTS["OPENINGS_ON"][0] == "TRUE"


GIVEN = ("I am the girl who asked the kettle in our kitchen to wait, and it waited there without one sound for nine long years. "
         "My mother grew grey beside it and asked me every single evening why the water never boiled for her when she wanted tea. "
         "Tonight she is ill and wants one cup, and I have forgotten the word that I once said to make it stop.")


def test_a_telling_that_came_with_its_idea_stands_word_for_word_and_gets_no_other_openings(tmp_path):
    ask = Ask(); p = CW.Purse("G1", spent=lambda ep: 0.0, keep=0, stop=1e9)
    got = TL.first(dict(IDEA, told=GIVEN), [], p, ask, CW.Book("G1", str(tmp_path / "G1")))
    assert got == GIVEN and ask.steps() == ["telling_reader"]      # 1 Jan 2027 (telling.listen, given): a listener hears it too; he names no place here, so no letter is changed


# ------------------------------------------------------------------ 1. the laws that never arrived
def test_the_teller_now_hears_the_laws_only_the_older_writers_heard(tmp_path):
    ask = Ask(); told(tmp_path, ask); order = ask.of("telling")["system"]
    for said in ("what they are to him", "In the middle he must choose", "when he could have had it all", "asks him that choice", "asks nobody to follow, like or comment", "heard early"):
        assert said in order, said


def test_whoever_mends_a_place_knows_what_to_reach_for_and_how_not_to_sound(tmp_path):
    for said in ("what already runs that could get in his way", "no machine's turns"): assert said in TL.MEND, said


def test_the_idea_writer_keeps_the_power_in_you():
    assert "A power is in YOU, never in a thing." in CI._idea_system()


# ------------------------------------------------------------------ 3. technique cards
def _cards(tmp_path, title, name, kind="LOVE"):
    ask = Ask(); told(tmp_path, ask, name, dict(IDEA, title=title, tell_kind=kind))
    return [l for l in ask.of("telling")["prompt"].splitlines() if l.startswith("CARD ")]


def test_every_film_is_offered_two_cards_and_not_every_film_the_same(tmp_path):
    seen = set()
    for n in range(8):
        got = _cards(tmp_path, f"What If The Lamp Number {n} Spoke", f"C{n}")
        assert len(got) == 2 and len(set(got)) == 2; seen.update(got)
    assert len(seen) >= 5
    assert _cards(tmp_path, "What If The Lamp Number 0 Spoke", "C0b") == _cards(tmp_path, "What If The Lamp Number 0 Spoke", "C0c")


def test_the_three_techniques_stand_on_cards_and_a_card_keeps_to_its_kinds():
    text = TL.card_text()
    for said in ("HE KNOWS WHAT THEY DO NOT", "THE NEW BY THE KNOWN", "HIS DOUBT"): assert said in text, said
    assert not any("A SKILL GOES WRONG" in c for n in range(40) for c in TL.cards_for({"title": f"t{n}", "tell_kind": "POWER"}))
    assert any("A SKILL GOES WRONG" in c for n in range(40) for c in TL.cards_for({"title": f"t{n}", "tell_kind": "RISE"}))
