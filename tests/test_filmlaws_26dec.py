"""THE TEN LAWS OF A FILM'S PAPER (whatifs/filmlaws.py): each law breaks its own made-up paper and no other law; the writer is told each; the long film's writing gives one repair try. Made-up stories only."""
import copy, json
import pytest
from whatifs import comicwrite as CW, filmlaws as FL, storyshort as SS
from tests.test_comicwrite import IDEA, Writer, good, steps


@pytest.fixture(autouse=True)
def _the_flat_drawer(setting): setting("COMIC_DRAWER", "cutout")      # the made-up papers have people of the flat drawings


def short():
    """A good made-up short: a man whose shadow walks off with the dog."""
    both = ["man", "dog"]
    l = lambda say, **kw: dict({"say": say, "who": "", "place": "porch", "in_picture": both}, **kw)
    return [l("what if your shadow left you", to_hero="dog", opening="impossible"), l("it takes the dog", opening="proof", price="walks home alone"), l("who walks home now", opening="question"),
            l("find the red spoon", find="a red spoon"),
            l("the dog barks once", hold=1.25, moment={"word": "", "at": 0, "build": [{"from": -1, "to": 0, "sound": "beep", "cut": "near"}], "out_from": 0, "out_to": 1.2, "hit_sound": "dog_bark", "face_from": "calm", "face_to": "surprised"}),
            l("then the man runs after it", climax=True), l("subscribe for the next walk"), l("his shadow only wanted a walk", answer=True, story_end=True)]


GOOD = {"long": good, "short": short}


def broken(kind, lines):
    """The names of the laws this paper breaks."""
    f = FL._Film(FL.named(lines), kind); return [law.__name__ for law in FL.LAWS if law(f)]


@pytest.mark.parametrize("kind", FL.KINDS)
def test_the_good_paper_keeps_every_law(kind):
    assert FL.faults(FL.named(GOOD[kind]()), kind) == []


def on(i, **kw):
    def f(ls): ls[i].update(kw)
    return f


def drop(i, k):
    def f(ls): ls[i].pop(k)
    return f


def span(a, b, **kw):
    def f(ls):
        for l in ls[a:b]: l.update(kw)
    return f


def moment(i, **kw):
    def f(ls): ls[i]["moment"] = dict(ls[i]["moment"], **kw)
    return f


def both(*fs):
    def f(ls):
        for g in fs: g(ls)
    return f


def after_the_answer(ls):
    ls[-1].pop("story_end"); ls.append(dict(ls[-1], say="and then he sits on the cold step until the street lamps go out", answer=False, story_end=True))


CASES = [      # law, kind, spoil, words of the sentence
    ("_second_by_2", "long", drop(0, "to_hero"), "by second 2"),
    ("_second_by_2", "short", on(0, to_hero="hero"), "by second 2"),
    ("_second_by_2", "short", span(3, 5, in_picture=[]), "a second picture with no living being"),
    ("_second_by_2", "short", on(3, in_picture=[]), "cut it to 1 s"),
    ("_second_by_2", "long", on(1, in_picture=[]), "cut it to 2 s"),
    ("_three_steps", "long", on(0, say="now if the man sets the kettle down near window 0 and waits"), 'no line says "What if'),
    ("_three_steps", "short", on(0, say="the man asks himself and then asks you what if your shadow left you"), "it must start by second 2.5"),
    ("_three_steps", "short", both(drop(1, "opening"), on(5, opening="proof", price="walks home alone")), "starts after second 5"),
    ("_three_steps", "long", drop(2, "opening"), 'the opening\'s "question"'),
    ("_end", "short", after_the_answer, "at most 2.5 s after"),
    ("_end", "long", both(on(148, answer=False), on(100, answer=True)), "in the last 10 s"),
    ("_end", "short", on(7, answer=False), "no line answers"),
    ("_place", "long", span(35, 60, place="attic"), "within 95 s"),      # counted on 23 films, 27 Dec 2026: 95 s, was 90 s
    ("_sad_beat", "long", span(30, 35, sad=True), "within 15 s"),
    ("_moments", "long", drop(30, "moment"), "4 big moments, not 5 to 7"),
    ("_moments", "short", drop(4, "moment"), "0 big moments, not 1 to 3"),
    ("_moments", "long", moment(70, hit_sound="gong"), "give it another"),
    ("_moments", "long", moment(70, out_to=None), "empty fields"),      # counted on 23 films, 27 Dec 2026: a hush of the wrong length is shortened by code, never refused; an empty field still faults
    ("_moments", "long", on(70, hold=0.5), "is spoken inside"),
    ("_moments", "long", moment(70, word="kettle"), "is spoken inside"),
    ("_moments", "long", moment(70, word="giraffe"), "which the line does not say"),
    ("_hidden_thing", "long", on(60, find="a blue cup"), "2 hidden things"),
    ("_hidden_thing", "long", drop(40, "find"), "0 hidden things"),
    ("_hidden_thing", "long", both(drop(40, "find"), on(110, find="a red spoon")), "lies too late"),
    ("_one_ask", "long", on(60, say="please share this with the man who waits"), "asks the viewer to subscribe"),
    ("_one_ask", "short", on(6, say="then he waits"), "0 lines ask"),
    ("_one_ask", "long", both(drop(149, "shown"), on(60, shown="subscribe")), "asks the viewer to subscribe"),
    ("_numbers", "long", both(on(50, power="kettle"), on(51, power="lid"), on(52, power="spout")), "cut it to 6"),
]


def move_first_loss(ls): ls[4]["loss"] = ls[0].pop("loss")
def hide_two_worries(ls):
    ls[10]["loss"].update(what="his tea", size=1); ls[20]["loss"].update(what="his tea", size=1)
def drop_two_outs(ls): ls[49].pop("loss"); ls[59].pop("loss")
def huge_first_third(ls):
    for i in (0, 9, 10, 19, 20, 29, 30, 39, 40, 49): ls[i]["loss"]["size"] = 8
def early_biggest(ls): ls[20]["loss"]["size"] = 10
def falling_climb(ls): ls[130]["loss"]["size"] = 8
def no_decides(ls): ls[20].pop("decides")
def late_decides(ls): ls[20].pop("decides"); ls[90]["decides"] = True
def long_tail(ls):
    for _ in range(12):      # counted on 23 films, 27 Dec 2026: the tail fault is now over 100 s (was 60 s), so the spoil runs longer; the line copied is one with no mark of its own
        ls.insert(137, dict(ls[140], paid_from=""))

T_CASES = [
    ("the first loss starts at", move_first_loss),
    ("without a new worry", hide_two_worries),
    ("without an \"out\"", drop_two_outs),
    ("mean loss size", huge_first_third),
    ("biggest size 10", early_biggest),
    ("size of the last danger falls", falling_climb),
    ("decides", no_decides),
    ("decides", late_decides),
    ("after the last out", long_tail),
]


@pytest.mark.parametrize("words, spoil", T_CASES, ids=[f"T{n}-{c[0].split()[0]}" for n, c in enumerate(T_CASES, 1)])
def test_tension_each_fault_breaks_only_its_count(words, spoil):
    ls = GOOD["long"](); spoil(ls)
    got = FL.faults(FL.named(ls), "long")
    assert broken("long", ls) == ["_tension"] and len(got) == 1 and words in got[0], got
    assert got[0].startswith("line ") and ": " in got[0] and got[0].isascii()


def test_no_loss_at_all_gets_one_fault():
    ls = GOOD["long"]()
    for l in ls: l.pop("loss", None)
    got = FL.faults(FL.named(ls), "long")
    assert len(got) == 1 and "no line says what can be lost" in got[0], got


@pytest.mark.parametrize("bad", ["not an object", {"what": "his tea", "size": 0, "way": "up"}, {"what": "his tea", "size": 5, "way": "later"}, {"what": " ", "size": 5, "way": "up"}])
def test_a_malformed_loss_names_its_line_and_is_left_out_of_the_counts(bad):
    ls = GOOD["long"](); ls[149]["loss"] = bad
    got = FL.faults(FL.named(ls), "long")
    assert len(got) == 1 and got[0].startswith("line 149 (at ") and "loss" in got[0], got


def test_a_short_is_untouched_by_tension():
    ls = short(); ls[0]["loss"] = {"what": "", "size": 99, "way": "bad"}
    assert FL.faults(FL.named(ls), "short") == []


@pytest.mark.parametrize("law, kind, spoil, words", CASES, ids=[f"{c[0][1:]}-{c[1]}-{n}" for n, c in enumerate(CASES)])
def test_each_law_breaks_its_own_paper_and_no_other(law, kind, spoil, words):
    ls = GOOD[kind](); spoil(ls)
    got = FL.faults(FL.named(ls), kind)
    assert broken(kind, ls) == [law] and any(words in s for s in got), got
    assert all(s.startswith("line ") and ": " in s and s.isascii() for s in got), got


def test_what_is_not_a_fault():
    ls = good(); span(50, 53, power="kettle")(ls); ls[52]["power"] = "lid"; assert FL.faults(FL.named(ls), "long") == []      # two powers
    ls = short(); ls[-1]["sad"] = True; assert FL.faults(FL.named(ls), "short") == []      # a short: sad after the climax
    ls = good(); ls[30].update(say="the man would like a fork and does not share it"); assert FL.faults(FL.named(ls), "long") == []      # no ask
    ls = short(); ls[3].update(in_picture=[], say="one note"); assert FL.faults(FL.named(ls), "short") == []      # one insert under 1 s


def test_a_paper_of_wrong_shapes_is_named_and_never_crashes():
    p = {"lines": [{"say": "what if", "in_picture": "man", "power": {"a": 1}, "hold": "x", "moment": "yes", "find": ["x"]}], "opening": "no", "answer": "3", "story_end": 99, "moments": [None, {"line": True}], "find": "spoon"}
    for kind in FL.KINDS: assert FL.faults(p, kind) and FL.faults(FL.named(p["lines"]), kind) and FL.faults({}, kind)
    with pytest.raises(ValueError): FL.faults(p, "comic")


# ------------------------------------------------------------------ the writer is told
def numbered(text): return {l.split(".")[0]: l for l in text.splitlines() if l.startswith("L") and l[1:2].isdigit()}


def test_the_long_writers_instructions_hold_each_law():
    law = SS._file("LONG_LAW.md"); t = numbered(law); assert list(t) == [f"L{n}" for n in range(1, len(FL.LAWS) + 2)]      # one law more than checks: law 14 (what a line calls "it" is seen) is a sentence only
    for n, words in {1: (f"by second {FL.SECOND_BY_S:g}", f"first {FL.ALIVE_S:g} s", f"at most {FL.INSERT_MOST_S['long']:g} s", "to_hero", "in_picture"),
                     2: tuple(f"by second {x:g}" for x in (*FL.STEP_BY_S, FL.WHAT_IF_BY_S)) + ("opening", "What if"), 3: (f"last {FL.ANSWER_LAST_S:g} s", '"answer"', '"story_end"'),
                     4: (f"over {FL.PLACE_MOST_S:g} s",), 5: (f"at most {FL.SAD_MOST_S:g} s", '"sad"', '"climax"'),
                     6: (f"{FL.MOMENTS['long'][0]} to {FL.MOMENTS['long'][1]} big moments", f"{FL.OUT_S[0]:g} to {FL.OUT_S[1]:g} s", '"moment"', "out_from", "out_to", "hit_sound", "face_from", "face_to", "build"),
                     7: ("one hidden thing", '"find"', "two thirds", "the first comment alone"), 8: ("subscribe, comment or share", "after the story's end", "point 33"),
                     9: (f"more than {FL.POWERS_MOST}", f"within {FL.POWERS_S:g} s", f"at most {FL.POWERS_WORDS} spoken words", '"power"'),
                     10: ("TENSION", '"loss"', '"decides"', "60 s", "90 s", "80 to 96", "100 s", "75 to 150", "at least 4 loss marks")}.items():      # counted on 23 films, 27 Dec 2026: 80 to 96 and within 100 s (was 85 to 96 and 60 s)
        for w in words: assert w in t[f"L{n}"], (n, w)
    assert len(t["L10"]) <= 900 and "THE FILM'S TEN LAWS" in law
    arc = law.split("THE ARC AND THE ENDS", 1)[1]; assert "32. TENSION." in arc
    now = numbered(CW.law())
    for step in (CW.SPINE, CW.MEND, CW.WORDS_ASK, CW.WEAK_ASK, CW.BORED, CW.LAWS_ASK): assert all(l in CW._system(step) for l in now.values())


def test_the_short_writers_text_holds_each_law():
    t = numbered(FL.SHORT_TEXT); assert list(t) == [f"L{n}" for n in range(1, len(FL.LAWS) + 2)]
    for n, w in ((1, "at most 1 s"), (2, "What if"), (3, "at most 2.5 s"), (4, "95 s"), (5, "15 s"), (6, "1 to 3 big moments"), (7, "hidden thing"), (8, "subscribe"), (9, "at most 6 spoken words"), (10, "Of long films only: what can be lost")): assert w in t[f"L{n}"], n      # counted on 23 films, 27 Dec 2026: 95 s (was 90 s)
    assert '"price"' in t["L2"] and "six words" in t["L2"] and "by second 5" in t["L2"]


# ------------------------------------------------------------------ the live path: comicwrite.write
class Faulty(Writer):
    """The first paper breaks law 1 (nobody does anything to the hero); the mend of the laws answers with line 0 as `mend` makes it."""
    def __init__(self, mend):
        super().__init__(); self.lines[0].pop("to_hero"); self.mend, self.asked = mend, []
    def __call__(self, role, prompt, **kw):
        if kw["step"] != "laws": return super().__call__(role, prompt, **kw)
        self.log.append((role, "laws")); self.asked.append(prompt)
        line = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]
        return {"lines": [{"i": line.pop("i"), "to": self.mend(line)}]}


def run(w, tmp_path): return CW.write(IDEA, "F1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))


def test_a_faulty_paper_gets_one_mend_with_the_sentences_and_goes_on(tmp_path):
    w = Faulty(lambda l: [dict(l, to_hero="Tom")]); _spine, lines, _ch, _book, _purse = run(w, tmp_path)
    assert steps(w).count("laws") == 1 and steps(w)[-1] == "laws" and FL.faults(dict(FL.named(lines), moments=_spine["moments"], find=_spine["find"]), "long") == []
    assert "line 0: nobody does or says anything to the hero by second 2" in w.asked[0].split("WHAT THEY BREAK\n", 1)[1]


def test_a_paper_still_faulty_after_the_mends_makes_no_film_and_no_row_is_paid(tmp_path):
    w = Faulty(lambda l: [l])
    with pytest.raises(CW.Held, match="not ready"): CW.run(IDEA, "F2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("laws") == 2 and "shots" not in steps(w)


def test_a_good_paper_is_not_mended_and_faults_is_asked(tmp_path, monkeypatch):
    seen = []; real = FL.faults
    monkeypatch.setattr(FL, "faults", lambda p, kind: seen.append(kind) or real(p, kind))
    w = Writer(); run(w, tmp_path); assert seen == ["long", "long"] and "laws" not in steps(w)


def test_a_line_the_mend_splits_keeps_the_chapters_on_their_lines(tmp_path):
    lines = [CW.read_line(x) for x in good()]; chapters = [{"name": "a", "line": 0}, {"name": "b", "line": 3}]
    w = Writer(laws={"lines": [{"i": 1, "to": [lines[1], lines[1]]}, {"i": 2, "to": []}]})
    out, ch = CW.laws_step(lines, chapters, ["line 1: x"], CW.Purse("F3", spent=lambda ep: 0.0), w, CW.Book("F3", str(tmp_path)))
    assert len(out) == len(lines) and [c["line"] for c in ch] == [0, 3] and out[3]["say"] == lines[3]["say"]


def test_the_laws_and_the_stages_drawing_files_never_go_live_by_a_repair():
    import glob, os
    from tools import repair as RP
    js = [f"whatifs/stage/{os.path.basename(f)}" for f in glob.glob(os.path.join(RP.ROOT, "whatifs", "stage", "*.js"))]
    assert len(js) >= 30 and [f for f in js + ["whatifs/filmlaws.py"] if not RP.guards(f)] == []      # guards() holds the whole folder: a drawing file of next year needs no line in the list
