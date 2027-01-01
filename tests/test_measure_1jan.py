"""1 Jan 2027, mend 1 of WHO CHECKS WHOM: the listener judges a told story beside our best one, under its title; every minute has to pull; what is told anew is heard whole again, both ways, without names; a story that came ready takes the same road once. Offline, made-up stories only."""
import json
import pytest
from whatifs import comicwrite as CW, core, telling as TL, tellexample as EX
from tests import test_listener_1jan as L

BEST = "She rang the bell once and the whole harbour held its breath. " * 40
parts, sung, rows = L.parts, L.sung, L.rows


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE"); monkeypatch.setattr(TL, "shortest_words", lambda: 1400); monkeypatch.setattr(TL, "least_words", lambda: 1200); monkeypatch.setattr(TL, "too_long_words", lambda: 1650)
    monkeypatch.setattr(EX, "pick", lambda *a: "CI-best"); monkeypatch.setattr(EX, "_told_rows", lambda: {"CI-best": ("MYSTERY", "What If A Bell Could Wait?", {}, BEST)})


class Ask(L.Ask):
    """As the listener's tests ask; takes = {the call's number: {place: old or new}} of a listener who hears two ways."""
    def __init__(self, *reads, takes=None, **kw): super().__init__(*reads, **kw); self.takes = takes or {}
    def __call__(self, role, prompt, system="", step="", **kw):
        got = super().__call__(role, prompt, system=system, step=step, **kw); n = self.steps().count("telling_reader") - 1
        if step == "telling_reader" and n in self.takes:
            import re
            got["ways"] = []
            for k, a, b in re.findall(r"\{PLACE (\d+)\. A: (.*?) B: (.*?)\}", prompt, re.S):
                is_new = "A" if "The kettle sang for" in a else "B"; got["ways"].append({"place": int(k), "take": is_new if self.takes[n] == "new" else ("B" if is_new == "A" else "A") if self.takes[n] == "old" else self.takes[n]})
        return got


def told(tmp_path, ask, name="M1", idea=L.IDEA): return L.told(tmp_path, ask, name, idea)
def listeners(ask): return [c for c in ask.log if c["step"] == "telling_reader"]


# ------------------------------------------------------------------ the measure, every minute
def test_he_hears_our_best_story_as_the_measure(tmp_path):
    ask = Ask({}); got, _b = told(tmp_path, ask); assert got == L.STORY and ask.steps() == ["telling", "telling_reader"]; he = listeners(ask)[0]
    assert he["prompt"].startswith(TL.MEASURE) and BEST in he["prompt"] and he["prompt"].index(BEST) < he["prompt"].index("ITS TITLE")
    for k in ('"weak"', '"opens"', '"told_early"', '"pull": 0 to 10'): assert k in he["system"], k


@pytest.mark.parametrize("answer, said", [
    ({"weak": {"place": "He walks on and she sees the kettle at 90.", "why": "there somebody loses something", "costs": "I no longer fear for him"}}, "Beside the best story we have told, this is the weakest place (there somebody loses something). Make it as strong: He walks on and she sees the kettle at 90. What it took from him: I no longer fear for him."),
    ({"opens": {"place": "He walks on and she sees the kettle at 0.", "costs": "I waited for the other story"}}, "These first sentences promise another story than the one that follows; begin the one that is told: He walks on and she sees the kettle at 0."),
    ({"told_early": {"place": "He walks on and she sees the kettle at 30.", "costs": "I knew he would win"}}, "Keep back what gives it away: He walks on and she sees the kettle at 30.")])
def test_every_planted_fault_he_names_reaches_the_one_mend(tmp_path, answer, said):
    ask = Ask(answer, {}, anew={4: sung("tea", 9)}); told(tmp_path, ask); assert said in ask.of("telling_mend")["prompt"]


def test_nothing_to_change_is_a_full_answer(tmp_path):
    strong = [dict(x, pull=8) for x in rows()]
    for name, none in (("N1", {"weak": None, "opens": None, "told_early": None, "me": None}), ("N2", {"weak": {}, "opens": "", "told_early": "", "me": ""})):
        ask = Ask(dict(none, stretches=strong)); got, book = told(tmp_path, ask, name); assert got == L.STORY and ask.steps() == ["telling", "telling_reader"] and TL.listened(book) == 10 and TL.unjudged(book) is None
    he = listeners(ask)[0]["system"]; assert '"Nothing to change" is a full answer' in he and he.index("full answer") < he.index('"weak": null when') and '"felt"' not in he


def test_a_sentence_counts_only_when_he_says_what_it_took_from_him(tmp_path):
    at = parts()[8].split(". ")[0] + "."; half = [dict(x, pull=5 if x["n"] == 9 else 8) for x in rows()]
    for n, key in enumerate(("me", "weak", "opens", "told_early")):
        for cost in ("", "boring"): ask = Ask({key: {"place": at, "why": "w", "costs": cost}, "stretches": half}); got, _b = told(tmp_path, ask, f"C{n}{cost}"); assert got == L.STORY and ask.steps() == ["telling", "telling_reader"], (key, cost)
        ask = Ask({key: {"place": at, "why": "w", "costs": "I no longer fear for him"}, "stretches": half}, {}, place={"old": at, "new": "The kettle sang for him alone."}); told(tmp_path, ask, f"D{n}"); assert "What it took from him: I no longer fear for him." in ask.of("telling_mend")["prompt"], key


def test_a_dull_half_minute_deep_in_the_film_is_told_anew_and_so_is_a_whole_minute_that_only_half_holds(tmp_path):
    n = len(parts()); dull = [dict(x, pull=3 if x["n"] == 12 else 9) for x in rows()]; ask = Ask({"stretches": dull}, {}, anew={12: sung("tea", 9)}); got, _b = told(tmp_path, ask)
    said = ask.of("telling_mend")["prompt"]; assert "STRETCH 12: the wish to hear the next was only 3 of 10" in said and parts()[11] in said and "sang for tea" in got
    assert set(TL._read_stretches([dict(x, pull=5 if x["n"] in (8, 9) else 7) for x in rows()])) == {"9"} and TL._read_stretches([dict(x, pull=5 if x["n"] == 8 else 7) for x in rows()]) == {}
    assert TL._read_stretches([dict(x, pull=1 if x["n"] == n else 7) for x in rows()]) == {}, "after the last one nobody has to want the next"
    assert TL._read_stretches([dict(x, pull="?") for x in rows()]) == {} == TL._read_stretches(rows()), "an older answer reads as before"


def test_remarks_on_a_strong_story_count_only_where_it_holds_him_half(tmp_path):
    at = lambda k: parts()[k - 1].split(". ")[0] + "."; strong = [dict(x, pull=8) for x in rows(s6={"new": False})]; weak = {"place": at(9), "why": "a little", "costs": "I no longer fear for him"}; me = {"place": at(9), "costs": "I only watched somebody else"}
    ask = Ask({"stop": at(9), "why": "slow", "me": me, "told_early": {"place": at(7), "costs": "I knew he would win"}, "weak": weak, "promise": 4, "stretches": strong}); got, book = told(tmp_path, ask); assert got == L.STORY and "telling_mend" not in ask.steps(), "asked for a weakest place everybody names one"
    half = [dict(x, pull=5 if x["n"] == 9 else 8) for x in rows()]
    for name, answer, said in (("W1", {"weak": weak, "stretches": half}, "this is the weakest place"), ("W2", {"stop": at(9), "why": "slow", "stretches": half}, "wanted to stop at"), ("W3", {"stop": at(5), "why": "slow", "stay": False, "stretches": strong}, "wanted to stop at"), ("W4", {"me": me, "stretches": half}, "stopped being the listener's own story")):
        ask = Ask(answer, {}, place={"old": at(9), "new": "The kettle sang for him alone."}); told(tmp_path, ask, name); prompt = ask.of("telling_mend")["prompt"]; assert said in prompt and "STRETCH 6" not in prompt, name


SOUND = ((8, 8, 8, 7, 8, 8, 8, 9, 8, 9, 10, 9, 9, 9, 10, 9, 8, 7, 6), (8, 8, 7, 6, 8, 8, 8, 9, 8, 9, 9, 9, 9, 10, 10, 9, 7, 6, 6), (8, 8, 8, 6, 8, 8, 8, 9, 7, 9, 9, 9, 9, 9, 10, 9, 7, 7, 6))      # what the real listener gave two sound stories, half minute by half minute (paid proof of 1 Jan 2027)


def heard(pulls, **said): return {"stop": "", "why": "", "stay": True, "clear": True, "promise": 11, "turn": 15, "stretches": {}, "me": "", "kids": "", "told_early": "", "opens": "", "pulls": {str(k): v for k, v in enumerate(pulls, 1)}, **said}


def half_minutes(): return [f"Kettle {k} sang for the baker." + " Then it was quiet." * 20 for k in range(1, 20)]


def test_what_he_names_in_the_first_half_minute_counts_up_to_seven_and_later_up_to_five():
    halves = half_minutes(); text = "\n\n".join(halves); assert TL._stretches(text) == halves; at = lambda k: f"Kettle {k} sang for the baker."; cost = "I kept waiting for the other story"
    first = lambda v, k=1: [v if n == k else 8 for n in range(1, 20)]; said = lambda read: TL._named(read, text)[0]
    lines = said(heard(first(6), opens=at(1), costs={"opens": cost})); assert any("promise another story" in l and cost in l for l in lines), "the first seconds decide the click and the stay: he named it and held it at 6, and our code threw it away"
    for key in ("me", "told_early", "opens"):
        for v, k, counts in ((7, 1, True), (8, 1, False), (5, 2, True), (6, 2, False), (6, 9, False)): assert bool(said(heard(first(v, k), **{key: at(k), "costs": {key: cost}}))) is counts, (key, v, k)
    assert said(heard(first(7), stop=at(1), why="another film cut in")) and not said(heard(first(7, 2), stop=at(2), why="slow"))
    both = heard(first(6), opens=at(1), costs={"opens": cost}, stop="Then it was quiet.", why="another film cut in"); one = TL._one_passage(both, halves); assert one["opens"] == at(1) and not one["stop"], "where the strange beginning sent him away at once, the beginning is mended, not the sentence he tripped over"


def test_the_sound_stories_of_the_proof_are_still_left_alone():
    halves = half_minutes()
    for pulls in SOUND: assert TL._named(heard(pulls), "\n\n".join(halves))[:2] == ([], {}), pulls
    named = {k: f"Kettle {n} sang for the baker." for k, n in (("me", 1), ("told_early", 18), ("opens", 1))}      # ... also if he had remarked on them
    for pulls in SOUND: assert TL._named(heard(pulls, **named, costs={k: "I no longer fear for him" for k in named}), "\n\n".join(halves))[:2] == ([], {}), pulls


# ------------------------------------------------------------------ both ways, without names
def test_both_ways_stand_in_the_whole_story_and_every_word_of_each_can_be_had_back():
    ps = parts(); new = " ".join(sung("tea", 7) if k == 3 else p for k, p in enumerate(ps)); shown, n = TL._two_ways(L.STORY, new)
    assert n == 1 and "{PLACE 1. A: " in shown and ps[3] in shown and sung("tea", 7) in shown and ps[2].split(". ")[1] in shown and not any(w in shown.lower() for w in ("new way", "old", "anew"))
    a, b = TL._way_letters(ps[3], sung("tea", 7)); assert {a, b} == {"A", "B"}
    assert TL._taken_ways(L.STORY, new, {"1": a}) == (L.STORY, 1, 0) and TL._taken_ways(L.STORY, new, {"1": b}) == (new, 0, 0)
    assert TL._taken_ways(L.STORY, new, {"1": "SAME"})[0] == new and TL._taken_ways(L.STORY, new, {"1": "SAME"}, tie_old=True)[0] == L.STORY and TL._taken_ways(L.STORY, new, {})[2] == 1
    assert TL._two_ways(L.STORY, L.STORY) == ("", 0)


def test_neither_letter_is_always_the_new_one(): assert {TL._way_letters(f"old {k}", f"new {k}") for k in range(20)} == {"AB", "BA"}


@pytest.mark.parametrize("takes", ["new", "old"])
def test_the_second_listener_hears_both_ways_and_the_better_one_stays(tmp_path, takes):
    ask = Ask({"stretches": rows(s4={"new": False})}, {}, anew={4: sung("tea", 9)}, takes={1: takes}); got, _b = told(tmp_path, ask, "T" + takes); second = listeners(ask)[1]
    assert "{PLACE 1. A: " in second["prompt"] and '"ways"' in second["system"] and "the story goes two ways" in second["system"]
    assert ("sang for tea" in got) == (takes == "new") and (got == L.STORY) == (takes == "old") and ask.steps()[-1] == "telling_reader"


def test_a_place_he_wanted_to_stop_at_is_heard_again_after_its_mend(tmp_path):
    place = "He walks on and she sees the kettle at 90."; ask = Ask({"stop": place, "why": "dull"}, {}, place={"old": place, "new": "The kettle sang for him alone."}, takes={1: "new"}); got, _b = told(tmp_path, ask)
    assert ask.steps() == ["telling", "telling_reader", "telling_mend", "telling_reader"] and "sang for him alone" in got


def test_the_last_mend_is_heard_too_and_nobody_mends_after_it(tmp_path):
    mends = iter(({2: sung("tea", 9)}, {7: sung("milk", 9)})); ask = Ask({"stretches": rows(s2={"new": False})}, {"stretches": rows(s7={"new": False})}, {"stretches": rows(s9={"new": False})}, takes={1: "new", 2: "old"}); real = Ask.__call__
    def go(role, prompt, step="", **kw):
        if step == "telling_mend": ask.anew = next(mends)
        return real(ask, role, prompt, step=step, **kw)
    got, book = told(tmp_path, go); assert ask.steps()[1:] == ["telling_reader", "telling_mend", "telling_reader", "telling_mend", "telling_reader"] and "sang for tea" in got and "sang for milk" not in got
    again = Ask(); assert told(tmp_path, again)[0] == got and again.log == [] and TL.listened(book) == 9, "a later job pays nothing; the score is the last listener's"


def test_his_numbers_follow_the_story_he_took():
    ps = parts(); longer = " ".join([sung("tea", 30)] + ps[1:]); k = len(TL._stretches(longer)); got = TL._same_place({"stretches": {str(k): "x"}, "turn": k, "promise": 1}, longer, L.STORY); assert got["turn"] == len(ps) and got["promise"] == 1 and list(got["stretches"]) == [str(len(ps))]


def test_no_answer_is_written_down_and_never_read_as_good(tmp_path):
    ask = Ask({}); real = Ask.__call__
    got, book = told(tmp_path, lambda role, prompt, step="", **kw: "nothing" if step == "telling_reader" else real(ask, role, prompt, step=step, **kw)); assert got == L.STORY and TL.listened(book) is None and TL.unjudged(book) == "the told story: no listener answered"


# ------------------------------------------------------------------ a story that came ready
def ready(tmp_path, ask, name="R1"):
    book = CW.Book(name, str(tmp_path / name)); return TL.first(dict(L.IDEA, told=L.STORY), [], CW.Purse(name, lambda ep: 0.0, 0, 1e9), ask, book), book


def test_a_ready_story_takes_the_road_once_and_keeps_its_own_opening(tmp_path, setting):
    setting("OPENINGS_ON", "TRUE"); ask = Ask({"stretches": rows(s4={"new": False})}, {"stretches": rows(s7={"new": False})}, anew={4: sung("tea", 9)}, takes={1: "new"}); got, book = ready(tmp_path, ask)
    assert ask.steps() == ["telling_reader", "telling_mend", "telling_reader"] and "sang for tea" in got and got.startswith(parts()[0]) and ready(tmp_path, Ask())[0] == got
    for name, takes in (("R2", {1: "old"}), ("R3", {1: "same"}), ("R5", {})): assert ready(tmp_path, Ask({"stretches": rows(s4={"new": False})}, {}, anew={4: sung("tea", 9)}, takes=takes), name)[0] == L.STORY, "no difference, or he does not say: its own words stay"
    fine = Ask({}); assert ready(tmp_path, fine, "R4")[0] == L.STORY and fine.steps() == ["telling_reader"]


def test_of_a_ready_story_one_passage_at_most_is_told_anew_and_only_where_he_named_it(tmp_path):
    three = {"stretches": [dict(x, pull={4: 3, 7: 1, 12: 4}.get(x["n"], 8)) for x in rows()], "promise": 3, "turn": None}; anew = {k: sung(w, 9) for k, w in ((4, "tea"), (7, "milk"), (12, "bread"))}
    ask = Ask(three, {}, anew=anew, place={"old": parts()[1].split(". ")[0] + ".", "new": "The kettle sang for gold."}, takes={1: "new"}); got, _b = ready(tmp_path, ask, "Q1"); said = ask.of("telling_mend")["prompt"]
    assert "sang for milk" in got and not any(f"sang for {w}" in got for w in ("tea", "bread", "gold")) and "STRETCH 7" in said and "STRETCH 4" not in said and [p for p in parts() if p not in got] == [parts()[6]], "the half minute that held him least, nothing else"
    far = Ask({"stop": "He walks on and she sees the kettle at 90.", "why": "slow", "stay": False}, place={"old": "He walks on and she sees the kettle at 0.", "new": "The kettle sang for gold."}); assert ready(tmp_path, far, "Q2")[0] == L.STORY, "the writer changed another place than the one he named"
    none = Ask({"stay": False, "clear": False}); assert ready(tmp_path, none, "Q3")[0] == L.STORY and none.steps() == ["telling_reader"], "no place named, not a letter changed"


def test_a_story_that_only_waited_for_its_day_is_heard_and_one_already_spoken_is_never_touched(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, setfilm as SF, storyshort as ST
    for n, more in (("CI-d", {"not_before": "2026-12-20T00:00:00Z"}), ("CI-e", {})): core.store().append(ST.TAB, [{"ts": core.iso(), "kind": CF.IDEA, "id": n, "title": "T", "json": json.dumps({"title": "T", "told": L.STORY, "tell_kind": "MYSTERY", **more})}])
    monkeypatch.setattr(SF, "_rows", lambda p: {"voice0": {}} if p["id"] == "SPOKEN" else {"write": {}})
    for fid, iid, heard in (("WAITED", "CI-d", True), ("FRESH", "CI-e", True), ("SPOKEN", "CI-e", False)):
        ask = Ask({}); given = CF.told_of({"id": fid, "idea": iid}); got = TL.first(dict(L.IDEA, **given), [], CW.Purse(fid, lambda ep: 0.0, 0, 1e9), ask, CW.Book(fid, str(tmp_path / fid)))
        assert got == L.STORY and ask.steps() == (["telling_reader"] if heard else []) and ("as_is" in given) is not heard, fid


def test_nothing_holds_a_ready_story(tmp_path):
    no = {"clear": False, "stay": False}; assert ready(tmp_path, Ask(no, no, anew={4: sung("tea", 9)}), "H1")[0]
    def broke(role, prompt, step="", **kw): raise CW.Held("money: the stop of this film")
    got, book = ready(tmp_path, broke, "H2"); assert got == L.STORY and TL.unjudged(book)


def test_a_job_killed_before_his_answer_asks_him_at_the_next_one(tmp_path):
    def dies(*_a, **_k): raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt): ready(tmp_path, dies, "K1")
    ask = Ask({}); assert ready(tmp_path, ask, "K1")[0] == L.STORY and ask.steps() == ["telling_reader"]


def test_a_ready_story_that_was_begun_before_is_not_heard_again(tmp_path):
    book = CW.Book("B1", str(tmp_path / "B1")); p = CW.Purse("B1", lambda ep: 0.0, 0, 1e9); book.get("telling", p, lambda: L.STORY); ask = Ask(); assert TL.first(dict(L.IDEA, told=L.STORY), [], p, ask, book) == L.STORY and ask.log == []


# ------------------------------------------------------------------ the openings: the rules before, the measure beside
def test_the_writer_of_the_openings_hears_the_rules_and_the_lawful_ones_stand_first(tmp_path, setting):
    setting("OPENINGS_ON", "TRUE"); ask = Ask({}); told(tmp_path, ask); order, pick = ask.of("openings")["prompt"], ask.of("openings_pick")["prompt"]
    assert "THE FIRST PASSAGE BREAKS THIS, yours never do:\n- no 'you' inside 5 s" in order
    assert "how our best told story begins (never one of the choices)\nShe rang the bell once" in pick and "WHAT FOLLOWS EACH OF THEM\n" in pick and pick.index("WHAT FOLLOWS") < pick.index("THE BEGINNINGS")
    assert ask.steps() == ["telling", "openings", "openings_pick", "openings_pick", "telling_reader"]      # heard in both orders (1 Jan 2027, telling._both)
    rest = " ".join(parts()[1:]); assert TL._first_rules("You lift the kettle and it sings at you.", rest) == [] and TL._first_rules("He lifts the kettle and it sings.", rest)


def test_a_list_of_openings_already_written_keeps_its_order(tmp_path, setting):
    setting("OPENINGS_ON", "TRUE"); book = CW.Book("O9", str(tmp_path / "O9")); p = CW.Purse("O9", lambda ep: 0.0, 0, 1e9); book.get("telling", p, lambda: L.STORY); book.get("openings", p, lambda: []); told(tmp_path, Ask({}), "O9"); assert book.get("openings_law", p, None) is False


# ------------------------------------------------------------------ the small proof with the real model (not started by anybody here)
def _proof(monkeypatch, tmp_path, blind=False):
    from tools import listener_proof as P
    other = "A sailor sold the moon to a baker. " * 60; monkeypatch.setattr(EX, "_told_rows", lambda: {"CI-a": ("WISH", L.TITLE, dict(L.IDEA), L.STORY), "CI-b": ("LOVE", "What If B", {}, other), "CI-c": ("MYSTERY", "What If C", {}, BEST)}); asked = []
    def ask(role, prompt, system="", step="", **k):
        asked.append(step); story = prompt.split("THE STORY\n")[1]; rows_ = [dict(x, pull=8) for x in rows()]; got = dict(L.FINE, stretches=rows_)
        if blind: return got
        if "the street is long" in story.lower(): got.update(stretches=[{"n": n, "got": "a walk", "want": "", "pull": 1 if "curtains" in p or "bench" in p else 8, "new": True} for n, p in enumerate(story.split("\n"), 1)])
        elif P.EARLY in TL._unmarked(story): n = next(n for n, p in enumerate(story.split("\n"), 1) if "I can tell you" in p); got.update(told_early={"place": P.EARLY, "costs": "I need not wonder any more"}, stretches=[dict(x, pull=3 if x["n"] == n else 8) for x in rows_])
        elif "sold the moon" in story: got.update(opens={"place": "A sailor sold the moon to a baker.", "costs": "I waited for the moon"}, stretches=[dict(x, pull=4 if x["n"] == 1 else 8) for x in rows_])
        return got
    return P, ask, asked


def test_the_proof_finds_what_was_planted_and_fails_a_listener_who_hears_nothing(tmp_path, monkeypatch, capsys):
    P, ask, asked = _proof(monkeypatch, tmp_path); assert P.run("CI-a", "CI-b", True, ask, lambda ep: 0.0) == (6, 0) and asked == ["telling_reader"] * 6
    said = capsys.readouterr().out; assert "dull minute: yes" in said and "untouched 3 of 3, planted 3 of 3: HOLDS" in said and "He walks on" not in said and "sold the moon" not in said, "the log is public"
    P, ask, _asked = _proof(monkeypatch, tmp_path, blind=True); assert P.run("CI-a", "CI-b", True, ask, lambda ep: 0.0) == (3, 3) and "planted 0 of 3: DOES NOT HOLD" in capsys.readouterr().out
    assert P.run("CI-a", "CI-b", True, lambda *a, **k: "nothing", lambda ep: 0.0) == (0, 6) and "NO VERDICT" in capsys.readouterr().out
    late = dict(TL._read_reader(dict(L.FINE, promise=4, stretches=[dict(x, pull=5) for x in rows()]))); assert P.judge(late, L.STORY, {1})[0] is False, "a late title is no strange opening found"
    monkeypatch.setattr(EX, "measure", lambda iid: ""); asked.clear(); assert P.run("CI-a", "CI-b", True, ask, lambda ep: 0.0) is None and asked == []


def test_without_go_the_proof_asks_nobody(tmp_path, monkeypatch, capsys):
    P, ask, asked = _proof(monkeypatch, tmp_path); assert P.run("CI-a", "CI-b", ask=ask) is None and asked == [] and "about Rs" in capsys.readouterr().out
