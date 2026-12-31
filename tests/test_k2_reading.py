"""JOB K2: the readers read the finished words whole, as viewers (where they would leave, the same beat again, why could that happen, what the film is better without), and the writer mends it. Made-up stories only."""
import json
import pytest
from whatifs import comicwrite as CW, filmlaws as FL, storyshort as SS
from tests.test_comicwrite import IDEA, Writer, good, steps, faults


@pytest.fixture(autouse=True)
def _the_old_drawer(setting): setting("COMIC_DRAWER", "cutout")


def read(ls=None): return [CW.read_line(l) for l in (ls or good())]
def purse(ep="K2"): return CW.Purse(ep, spent=lambda ep: 0.0)
def quiet(W): return [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(len(W))]
def of(W): return {i: k for k, w in enumerate(W) for i in w}
def windows_asked(p): return [w["i"] for w in json.loads(p.split("WINDOWS:\n", 1)[1].split("\n\n")[0])]


class Never:
    """An ask that must not be called."""
    def __call__(self, *a, **k): raise AssertionError("no call was to be made")


# ------------------------------------------------------------------ A: the readers' one question asks for the whole film too, and its form is held
def test_a_the_reader_is_asked_where_he_would_leave_the_same_beat_again_why_and_what_to_cut():
    for w in ('"leave"', '"again"', '"why"', '"cut"', "most likely stop", "same beat", "how that could happen", "better without"): assert w in CW.READER, w
    base = {"windows": [{"i": 0, "bored": True}], "facts": []}
    got = CW.read_reader(dict(base, leave={"line": 60, "why": "a side story"}, again=[{"first": 20, "last": 30}], why=[{"line": 70, "why": "how can it sing"}], cut=[5]))
    assert (got["leave"], got["again"], got["asked"], got["cut"]) == ({"line": 60, "why": "a side story"}, [[20, 30]], {70: "how can it sing"}, [5])
    old = CW.read_reader(base); assert (old["leave"], old["again"], old["asked"], old["cut"]) == (None, [], {}, []), "an answer without the new fields is read as before"
    assert CW.read_reader(dict(base, leave={"line": None, "why": ""}))["leave"] is None
    for bad in (dict(leave="line 60"), dict(again=[{"first": 30, "last": 20}]), dict(again=["20-30"]), dict(why=[{"why": "no line"}]), dict(cut="all"), dict(again={"first": 1})):
        with pytest.raises((ValueError, KeyError, TypeError, AttributeError)): CW.read_reader(dict(base, **bad))


def test_a_a_reply_of_the_wrong_form_is_asked_once_more_and_an_old_kept_answer_still_counts(tmp_path):
    lines = read(); W = CW.windows(lines); ok = {"windows": quiet(W), "facts": []}
    w = Writer(readers=[dict(ok, again="lines 3 to 9"), ok, ok]); CW.readers_step(lines, purse(), w, CW.Book("A1", str(tmp_path / "a")))
    assert steps(w) == ["readers", "readers", "readers"]
    old = {"windows": {str(k): {"laughed": True, "felt": True, "wants": False, "bored": k == 5, "lost": False, "why": ""} for k in range(len(W))}, "wrong": {}, "rule": "", "breaks": {}}
    book = CW.Book("A2", str(tmp_path / "b"))
    with open(f"{book.dir}/readers.json", "w") as f: json.dump({"result": [old, old], "usual": 0, "most": 0}, f)
    _out, bored, wrong = CW.readers_step(lines, purse(), Never(), book, [], {}); assert bored == [5] and wrong == []


# ------------------------------------------------------------------ B: what goes to the one mend after the readers
def test_b_the_mend_gets_the_leaving_place_a_long_again_and_a_why_both_name_or_one_names_at_a_turn(tmp_path):
    lines = read(); W = CW.windows(lines); o = of(W)
    one = {"windows": quiet(W), "facts": [], "leave": {"line": 60, "why": "nobody speaks of the man"}, "again": [{"first": 80, "last": 90}],
           "why": [{"line": 71, "why": "how can it sing at night"}, {"line": 10, "why": "where is the key from"}, {"line": 50, "why": "who is she"}]}
    two = {"windows": quiet(W), "facts": [], "leave": {"line": 140, "why": "the end drags"}, "again": [{"first": 100, "last": 102}], "why": [{"line": 10, "why": "why the key"}]}
    said, found = [], {}; _out, bored, _wrong = CW.readers_step(lines, purse(), Writer(readers=[one, two]), CW.Book("B1", str(tmp_path / "r")), said, found)
    want = ({o[60] - 1, o[60], o[10], o[71]} | set(range(o[80], o[90] + 1))) - {c["window"] for c in found.get("cut") or []}
    assert set(bored) == want and len(bored) <= CW.MEND_MOST, (bored, want)
    assert o[140] not in bored, "a leaving line in the last fifth is not mended"; assert o[50] not in bored, "one reader's why far from a turn is not"
    assert not any("lines 100 to 102" in n for n in said), "an again of 20 s or less is not"
    assert any("would stop" in n and "nobody speaks of the man" in n for n in said) and any("same beat" in n and "lines 80 to 90" in n for n in said)
    assert any("line 10" in n and "both readers" in n for n in said) and any("how can it sing at night" in n for n in said)
    asked = []; w = Writer(bored=lambda p: asked.append(p) or {"windows": [], "facts": []})
    CW.bored_step(lines, bored, [], purse(), w, CW.Book("B2", str(tmp_path / "b")), said); assert sorted(windows_asked(asked[0])) == sorted(bored) and "nobody speaks of the man" in asked[0]


def test_b_at_most_eight_windows_go_to_the_mend_those_both_named_first_and_the_bored_ones_stay(tmp_path):
    lines = read(); W = CW.windows(lines); o = of(W)
    one = {"windows": [dict(x, bored=x["i"] == 3) for x in quiet(W)], "facts": [], "again": [{"first": 10, "last": 60}], "leave": {"line": 70, "why": "too long"}}
    two = dict(one, again=[], leave={"line": 70, "why": "I knew it"})
    _out, bored, _w = CW.readers_step(lines, purse(), Writer(readers=[one, two]), CW.Book("B3", str(tmp_path)), [])
    assert len(bored) == CW.MEND_MOST == 8 and 3 in bored and {o[70] - 1, o[70]} <= set(bored), bored


def test_b_a_reading_that_names_nothing_new_leaves_the_paper_word_for_word(tmp_path):
    a = CW.run(IDEA, "B4", ask=Writer(), spent=lambda ep: 0.0, work=str(tmp_path / "a"))
    empty = lambda p: {"windows": [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(40)], "facts": [], "leave": {"line": None, "why": ""}, "again": [], "why": [], "cut": []}
    w = Writer(readers=empty); b = CW.run(IDEA, "B5", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert a["lines"] == b["lines"] and a["paper"] == b["paper"] and "reading" not in b["paper"] and "bored" not in steps(w)


# ------------------------------------------------------------------ C: a window may be cut instead of written again; code decides
def _plain_window(lines, W):
    """The window of line 110 (lines 108 to 111): no mark of the laws, no plant, no pay, and the film keeps every count without it."""
    k = of(W)[110]; assert W[k] == [108, 109, 110, 111] and not any(lines[i].get(m) for i in W[k] for m in FL.MARKS + ("answer", "plant", "pay"))
    return k


def test_c_a_window_both_would_cut_is_cut_by_code_with_no_call_and_one_reader_alone_cuts_nothing(tmp_path):
    lines = read(); W = CW.windows(lines); k = _plain_window(lines, W); both = {"windows": quiet(W), "facts": [], "cut": [k]}
    found = {}; out, bored, _w = CW.readers_step(lines, purse(), Writer(readers=[both, both]), CW.Book("C1", str(tmp_path / "a")), [], found)
    assert [c["window"] for c in found["cut"]] == [k] and k not in bored
    got = CW.bored_step(out, bored, [], purse(), Never(), CW.Book("C1", str(tmp_path / "b")), [], found)
    assert len(got) == len(lines) - len(W[k]) and [l["say"] for l in got] == [l["say"] for i, l in enumerate(lines) if i not in W[k]]
    found = {}; CW.readers_step(lines, purse(), Writer(readers=[both, {"windows": quiet(W), "facts": []}]), CW.Book("C2", str(tmp_path / "c")), [], found)
    assert not found.get("cut")


def test_c_the_rest_of_an_again_stretch_is_cut_and_its_first_window_is_written_again(tmp_path):
    lines = read(); W = CW.windows(lines); o = of(W); k = _plain_window(lines, W)
    one = {"windows": quiet(W), "facts": [], "again": [{"first": 98, "last": 111}]}; assert o[98] < k
    found = {}; _out, bored, _w = CW.readers_step(lines, purse(), Writer(readers=[one, {"windows": quiet(W), "facts": []}]), CW.Book("C3", str(tmp_path)), [], found)
    assert [c["window"] for c in found["cut"]] == [k] and o[98] in bored and k not in bored and k - 1 in bored, "the window between would leave a gap without a joke: it is written again"


@pytest.mark.parametrize("spoil, why", [
    (lambda ls, W, k, mp: mp.setattr(CW, "seconds", lambda: (CW.times(CW.estimate(ls))[1] - 5, 700)), "the voice would fall to its shortest"),
    (lambda ls, W, k, mp: (ls[W[k][0]].update(plant="lid"), ls[125].update(pay="lid")), "a pay would lose its plant"),
    (lambda ls, W, k, mp: (ls[90].update(plant="lid"), ls[W[k][0]].update(pay="lid")), "a plant would lose its pay"),
    (lambda ls, W, k, mp: ls[W[k][0]].update(sad=True), "a mark of the laws would be lost")])
def test_c_a_window_is_never_cut_when_something_would_be_lost(spoil, why, tmp_path, monkeypatch):
    lines = read(); W = CW.windows(lines); k = _plain_window(lines, W); spoil(lines, W, k, monkeypatch)
    both = {"windows": quiet(W), "facts": [], "cut": [k]}; found = {}
    CW.readers_step(lines, purse(), Writer(readers=[both, both]), CW.Book("C4", str(tmp_path)), [], found)
    assert not found.get("cut"), why


# ------------------------------------------------------------------ D: a side story has a leash
def test_d_a_stretch_over_30_s_without_what_the_hero_wants_or_whom_he_may_lose_is_a_count_fault_with_its_lines():
    lines = good(); assert faults(lines) == []
    for l in lines[41:59]: l.pop("stake", None)
    got = [f for f in faults(lines) if "side story" in f]      # the loss marks of lines 49, 50 and 59 hold it too
    assert len(got) == 2 and "lines 41 to 48" in got[0] and "lines 51 to 58" in got[1] and got[0].startswith("at "), got
    for l in lines[41:59]: l.pop("loss", None)
    got = [f for f in faults(lines) if "side story" in f]; assert len(got) == 1 and "lines 41 to 58" in got[0], got
    assert CW.read_line({"say": "x", "place": "p", "stake": True})["stake"] is True and not CW.read_line({"say": "x", "place": "p", "stake": "false"}).get("stake")
    assert CW.LEASH_S == 30.0 and '"stake"' in CW.LINE_FORM and "30 s" in CW.LINE_FORM


# ------------------------------------------------------------------ E: the count faults left go once to the writer, with their lines and the form
class Counts(Writer):
    """Lines 44 and 46 bring nothing new: a count fault the laws do not see. The repair answers with `mend` of lines 44 and 46."""
    def __init__(self, mend):
        super().__init__(); self.lines[44]["new"] = self.lines[46]["new"] = False; self.mend, self.asked = mend, []
    def __call__(self, role, prompt, **kw):
        if kw["step"] != "laws": return super().__call__(role, prompt, **kw)
        self.log.append((role, "laws")); self.asked.append((kw["system"], prompt)); ls = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
        return {"lines": [{"i": i, "to": [self.mend(ls[i])]} for i in (44, 46)]}


def test_e_count_faults_go_once_to_the_writer_with_their_lines_and_a_better_reply_is_taken(tmp_path):
    w = Counts(lambda l: dict(l, new=True)); got = CW.run(IDEA, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("laws") == 1 and faults(got["lines"]) == []
    system, prompt = w.asked[0]; told = prompt.split("WHAT THEY BREAK\n", 1)[1]
    assert "line 42 (at " in told and "no new line for" in told and CW.LINE_FORM.replace(', "click", "more"', "") in system


def test_e_a_reply_with_no_fewer_faults_is_not_taken_and_the_paper_is_not_ready(tmp_path):
    w = Counts(lambda l: dict(l, new=False, say=l["say"] + " and the whole street hears it now")); w.lines[44]["say"] = "the man waits"
    with pytest.raises(CW.NotReady) as e: CW.write(IDEA, "E2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("laws") == 1 and [l["say"] for l in e.value.lines][44] == "the man waits" and any("no new line for" in f for f in e.value.faults)


# ------------------------------------------------------------------ F: one text for the form of a line, in every prompt that asks for lines
def test_f_one_text_for_the_form_of_a_line_and_its_limits_in_every_prompt_that_asks_for_lines():
    words = CW.WORDS_ASK.format(act=1, scenes="1 to 4", n=600, s0=1, s1=2)
    for p in (words, CW.WEAK_ASK, CW.BORED, CW.LAWS_ASK, CW.POINTS_ASK): assert CW.LINE_FORM in p and "same form" not in p
    for limit in ("plain and clear", f"at most {CW.SEEN_MOST} words", "1-6", "0 to 1.5", '"place"', '"say"'): assert limit in CW.LINE_FORM, limit
    assert all(f'"{m}"' in CW.LINE_FORM for m in FL.MARKS)


# ------------------------------------------------------------------ G: a place is one place, whatever its capitals and its article
def test_g_a_place_is_one_place_whatever_its_capitals_and_article():
    assert CW._place_key("The Kitchen") == CW._place_key("kitchen") == CW._place_key("a kitchen.")
    ls = good()
    for i in range(35, 60): ls[i]["place"] = ("Kitchen", "the kitchen")[i % 2]      # counted on 23 films, 27 Dec 2026: the run now faults over 95 s (was over comicwrite's 35 s)
    assert any("one place (the kitchen) for" in f for f in faults(ls)), faults(ls)
    ls = good()
    for i in range(35, 60): ls[i]["place"] = ("the attic", "Attic")[i % 2]
    assert any("within 95 s" in f for f in FL.faults(FL.named(ls), "long"))      # counted on 23 films, 27 Dec 2026: 95 s (was 90 s)
    assert [l["place"] for l in CW.one_place([{"place": "the Kitchen"}, {"place": "kitchen"}, {"place": "hall"}])] == ["the Kitchen", "the Kitchen", "hall"]


def test_g_the_writer_names_each_place_the_same_way_every_time(tmp_path):
    w = Writer(); w.lines[35]["place"] = "The Place5"; w.lines[36]["place"] = "a PLACE5"
    got = CW.run(IDEA, "G1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert {l["place"] for l in got["lines"][35:42]} == {"place5"} and faults(got["lines"]) == []


# ------------------------------------------------------------------ H: the hidden thing is asked for in the first comment alone (joined with point 33: the film's only ask is its last question)
def test_h_no_line_speaks_of_the_hidden_thing_and_the_first_comment_asks_for_it(monkeypatch):
    from whatifs import comicfilm as CF, comicidea as CI, ladder as LAD
    l7 = next(l for l in SS._file("LONG_LAW.md").splitlines() if l.startswith("L7."))
    for w in ("two thirds", "No line ever says the word or speaks of a hidden thing", "the first comment alone asks for it"): assert w in l7, w
    ls = good(); assert FL.faults(FL.named(ls), "long") == []
    ls[40]["say"] = "leave a comment if you see it"; assert any("subscribe, comment or share" in f for f in FL.faults(FL.named(ls), "long"))      # the line of the hidden thing too
    rec = CF.short_rec({"title": "t", "find_seen": True}, dict.fromkeys(("engine", "palette", "opening", "ending"), "x"), {"lines": good(), "paper": {"find": {"what": "spoon", "first_comment": "Did you see the spoon?"}}})
    assert rec["ask"] == "is it the kettle or the window" and rec["hidden"] == "Did you see the spoon?"
    monkeypatch.setattr(CI, "newest", lambda kind: [({"id": "SC1"}, rec)]); assert LAD._long_question({"id": "SC1", "title": "t"}) == "is it the kettle or the window?\nDid you see the spoon?"


# ------------------------------------------------------------------ I and the whole run: the readers leave at two fifths
LEAVE = 60      # of 150 lines: two fifths


def leaving(p):
    n = len([x for x in p.split("[window ")[1:]])
    return {"windows": [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(n)], "facts": [], "rule": "the kettle sings at a lie",
            "leave": {"line": LEAVE, "why": "for 40 s nobody speaks of the man"}, "again": [], "why": [], "cut": []}


def test_i_a_whole_run_whose_readers_leave_at_two_fifths_mends_there_once_and_keeps_what_they_named(tmp_path):
    asked = []
    def bored(p):
        asked.append(p); return {"windows": json.loads(p.split("WINDOWS:\n", 1)[1].split("\n\n")[0])}
    w = Writer(readers=leaving, bored=bored); got = CW.run(IDEA, "I1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    W = CW.windows(read()); o = of(W)
    assert steps(w) == ["spine", "strangers", "strangers", "words", "words", "words", "weak", "readers", "readers", "bored", "shots", "shots", "shots"], "no paid call more than the mend"
    assert sorted(windows_asked(asked[0])) == [o[LEAVE] - 1, o[LEAVE]] and "for 40 s nobody speaks of the man" in asked[0] and "would stop" in asked[0]
    r = got["paper"]["reading"]
    assert [x["leave"] for x in r["readers"]] == [{"line": LEAVE, "why": "for 40 s nobody speaks of the man"}] * 2 and r["mended"] == [o[LEAVE] - 1, o[LEAVE]] and r["cut"] == []
    assert faults(got["lines"]) == [] and got["lines"] == CW.run(IDEA, "I1", ask=Writer(), spent=lambda ep: 0.0, work=str(tmp_path))["lines"], "kept: the second run pays nothing"


def test_i_a_job_killed_in_the_mend_goes_on_where_it_was_and_pays_nothing_twice(tmp_path):
    def dies(p): raise KeyboardInterrupt
    w = Writer(readers=leaving, bored=dies)
    with pytest.raises(KeyboardInterrupt): CW.run(IDEA, "I2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    w2 = Writer(readers=leaving); got = CW.run(IDEA, "I2", ask=w2, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w2) == ["bored", "shots", "shots", "shots"] and got["paper"]["reading"]["mended"]


def test_i_no_reader_ever_sees_who_wrote_what(tmp_path):
    seen = []
    class Looks(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "readers": seen.append(kw["system"] + prompt)
            return super().__call__(role, prompt, **kw)
    CW.run(IDEA, "I3", ask=Looks(readers=leaving), spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(seen) == 2 and not any(x in p for p in seen for x in ("story_writer", "gem_pro", "story_reader", "written by", "writer"))
