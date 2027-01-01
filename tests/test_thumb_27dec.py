"""27 Dec 2026: NO DEAD SECOND. The long film's two readers also name, line by line, where the thumb moves
("thumb") and what hits ("blast"); code finds dead stretches, weak thumb lines and the same note three
times, and the mend takes those windows after the dull ones. After the mend one reader checks old against
new blind. A story Short's judge names thumb lines for the rewrite that exists. Fake answers, no net."""
import json
import re
import pytest
from whatifs import direction as DIR
from whatifs import comicwrite as CW, core
from tests.test_comicwrite import good


@pytest.fixture(autouse=True)
def _drawer(setting):
    setting("COMIC_DRAWER", "cutout")


def on(setting):
    setting("NO_DEAD_SECOND_ON", "TRUE")


def simple(n=60):
    """n lines of 7 words: 2.5 s a line at comicwrite.WPS, 8 lines a 20 s window."""
    return [CW.read_line({"say": " ".join(["word"] * 7), "place": "place"}) for _ in range(n)]


def seen(lines):
    W = CW.windows(lines)
    return W, {i: k for k, w in enumerate(W) for i in w}


def quiet(W, dull=()):
    return [{"i": k, "laughed": True, "felt": True, "bored": k in dull, "wants": k not in dull, "lost": False, "why": ""} for k in range(len(W))]


def reader(W, thumb=(), blast=(), dull=()):
    return {"windows": quiet(W, dull), "facts": [],
            "thumb": [{"line": i, "why": w} for i, w in thumb],
            "blast": [{"line": i, "what": w} for i, w in blast]}


class Ask:
    """Faked writer calls: readers in turn, a bored mend from the prompt's windows, a thumb check that reads A and B."""

    def __init__(self, readers=(), bored=None, check=None, spent_after_bored=None):
        self.log, self.readers, self.bored, self.check, self.spent_after_bored = [], list(readers), bored, check, spent_after_bored

    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.log.append((role, step, kw.get("system") or "", prompt))
        if step == "readers": return self.readers.pop(0)
        if step == "bored":
            out = self.bored(prompt) if callable(self.bored) else self.bored
            if self.spent_after_bored is not None: self.spent_after_bored[0] = 9999.0
            return out
        if step == "thumb_check":
            assert role == CW.ROLE["readers"][1], "the check is the second reader's call"
            return self.check(prompt) if callable(self.check) else self.check
        raise AssertionError(f"unexpected step {step}")

    def step(self, step): return [x for x in self.log if x[1] == step]


def purse(ep="TH1", spent=lambda ep: 0.0): return CW.Purse(ep, spent=spent)


def mend_same(prompt):
    return {"windows": json.loads(prompt.split("WINDOWS:\n", 1)[1].split("\n\n")[0]), "facts": []}


def mend_new_word(prompt):
    """The mend: the same windows back, the first line of each with NEWWORD in it."""
    wins = json.loads(prompt.split("WINDOWS:\n", 1)[1].split("\n\n")[0])
    for w in wins: w["lines"][0] = dict(w["lines"][0], say="NEWWORD " + w["lines"][0]["say"])
    return {"windows": wins, "facts": []}


def check_holds(prompt, want_old):
    """Parse the A/B prompt: holds is the letter of the old version (no NEWWORD), or of the new one, per window."""
    pairs, blocks = [], re.split(r"(?m)^WINDOW (\d+)$", prompt)[1:]
    for k, block in zip(blocks[::2], blocks[1::2]):
        a = block.split("\nA\n", 1)[1].split("\nB\n", 1)[0]; b = block.split("\nB\n", 1)[1].split("\nAFTER\n", 1)[0]
        new_letter = "A" if "NEWWORD" in a else "B"; old_letter = "B" if new_letter == "A" else "A"
        pairs.append({"i": int(k), "holds": old_letter if want_old else new_letter})
    return {"pairs": pairs}


# ------------------------------------------------------------------ 1. the readers answer thumb and blast
def test_the_readers_are_asked_thumb_and_blast_in_both_orders():
    for text in (CW.READER, CW.READER_POWER):
        assert '"thumb"' in text and '"blast"' in text and "at most six words" in text
        for w in ("danger", "laugh", "shock", "win", "want", "touch", "riddle", "awe"): assert w in text, w


def test_a_readers_answer_with_thumb_and_blast_is_read_and_an_old_one_as_before():
    base = {"windows": [{"i": 0, "bored": True}], "facts": []}
    got = CW.read_reader({**base, "thumb": [{"line": 57, "why": "this drags and drags and drags on and on and on"}],
                          "blast": [{"line": 3, "what": "Danger"}, {"line": 4, "what": "surprise"}]})
    assert got["thumb"] == {57: "this drags and drags and drags"} and got["blast"] == {3: "danger"}   # why cut to six words; a word outside the list is no blast
    assert got["thumb_given"] is True and got["blast_given"] is True
    old = CW.read_reader(base)
    assert old["thumb"] == {} and old["blast"] == {} and old["thumb_given"] is False and old["blast_given"] is False, "an answer without them reads as today"
    for bad in ({"thumb": "line 57"}, {"blast": {"line": 3}}):
        with pytest.raises(ValueError): CW.read_reader({**base, **bad})


def test_both_orders_reach_the_readers_with_the_new_fields(tmp_path, setting):
    on(setting)
    lines = [CW.read_line(x) for x in good()]; W = CW.windows(lines)
    both = reader(W, blast=[(i, "awe") for i in range(0, len(lines), 2)])
    for spine, want in ((None, CW.READER), ({"power": True}, CW.READER_POWER)):
        ask = Ask(readers=[both, both]); CW.readers_step(lines, purse("THP"), ask, CW.Book("THP" + str(spine), str(tmp_path / str(spine))), [], {}, spine)
        assert ask.step("readers") and all(c[2] == DIR.head(want) and '"thumb"' in c[2] for c in ask.step("readers"))      # RULES 15 (V1): the one direction heads every ask


# ------------------------------------------------------------------ 2a. dead stretches, by code from the clock
def test_a_dead_stretch_over_blast_gap_after_30s_goes_to_the_mend_with_its_seconds(tmp_path, setting):
    on(setting); lines = simple(80); W, of = seen(lines)
    blast = [(i, "awe" if (i // 2) % 2 else "win") for i in range(0, 80, 2) if i not in (40, 42)]   # after line 38 nothing hits until line 44
    ask = Ask(readers=[reader(W, blast=blast), reader(W, blast=blast)]); notes, found = [], {}
    _out, bored, _wrong = CW.readers_step(lines, purse("THA"), ask, CW.Book("THA", str(tmp_path / "a")), notes, found)
    assert {of[39], of[40]} <= set(bored), bored
    assert any(re.match(r"lines 39 to 43, 12\.5 s without anything that hits: ", n) for n in notes), notes
    assert found["thumb"]["dead_before_s"] == pytest.approx(12.5) and found["thumb"]["dead"][0]["first"] == 39


def test_in_the_first_30_seconds_five_seconds_without_a_blast_is_already_dead(tmp_path, setting):
    on(setting); lines = simple(60); W, of = seen(lines)
    blast = [(i, "awe" if (i // 2) % 2 else "win") for i in range(0, 60, 2) if i not in (2, 22)]   # 7.5 s gaps: lines 1-3 (from 2.5 s) and lines 21-23 (from 52.5 s)
    ask = Ask(readers=[reader(W, blast=blast), reader(W, blast=blast)]); notes, found = [], {}
    _out, bored, _w = CW.readers_step(lines, purse("THF"), ask, CW.Book("THF", str(tmp_path / "f")), notes, found)
    assert of[2] in bored and of[22] not in bored, bored   # the same 7.5 s after second 30 is no dead stretch
    assert any("lines 1 to 3, 7.5 s without anything that hits" in n for n in notes), notes
    assert not any("lines 21 to 23" in n for n in notes), notes


# ------------------------------------------------------------------ 2b. thumbs
def test_a_thumb_before_the_last_tenth_is_weak_and_a_late_one_is_not(tmp_path, setting):
    on(setting); lines = simple(100); W, of = seen(lines)   # 250 s: the last tenth starts at line 90
    blast = [(i, "win") for i in range(0, 100, 2)]
    one = reader(W, thumb=[(57, "quiet stretch drags on"), (80, "he explains it again"), (95, "the end drags")], blast=blast)
    two = reader(W, thumb=[(80, "said twice already"), (95, "still dragging here")], blast=blast)
    notes = []
    _out, bored, _w = CW.readers_step(lines, purse("THB"), Ask(readers=[one, two]), CW.Book("THB", str(tmp_path / "b")), notes, {})
    assert of[57] in bored and of[80] in bored and of[95] not in bored, bored
    assert any(n == "line 57: a thumb moved: quiet stretch drags on" for n in notes), notes
    assert any("line 80: a thumb moved:" in n and "he explains it again" in n and "said twice already" in n for n in notes), notes


# ------------------------------------------------------------------ 2c. the same note three times
def test_three_blasts_of_the_same_what_in_a_row_both_readers_and_the_third_is_weak(tmp_path, setting):
    on(setting); lines = simple(100); W, of = seen(lines)
    blast = []
    for j, i in enumerate(range(0, 100, 2)):
        blast.append((i, "danger" if i in (20, 22, 24) else ("awe" if j % 2 else "win")))
    notes = []
    _out, bored, _w = CW.readers_step(lines, purse("THC"), Ask(readers=[reader(W, blast=blast), reader(W, blast=blast)]),
                                      CW.Book("THC", str(tmp_path / "c")), notes, {})
    assert of[24] in bored and of[20] not in bored and of[22] not in bored, bored
    assert any("line 24:" in n and "same note" in n and "danger" in n for n in notes), notes


# ------------------------------------------------------------------ 2/order. dull, dead, thumbs both, thumbs one, same note; at most BORED_MOST
def _order_case(W):
    blast = []
    for j, i in enumerate(range(0, 100, 2)):
        if i in (40, 42, 44, 46): continue                       # dead: lines 39-47
        blast.append((i, "danger" if i in (88, 90, 92) else ("awe" if j % 2 else "win")))
    one = reader(W, thumb=[(60, "both thumbs here"), (72, "one thumb only here")], blast=blast, dull=(2,))
    two = reader(W, thumb=[(60, "both thumbs here")], blast=blast, dull=(2,))
    return one, two


def test_the_mend_takes_windows_in_order_and_at_most_bored_most(tmp_path, setting):
    on(setting); setting("BORED_MOST", "3"); lines = simple(100); W, of = seen(lines)
    one, two = _order_case(W)
    _o, bored, _w = CW.readers_step(lines, purse("THO"), Ask(readers=[one, two]), CW.Book("THO", str(tmp_path / "o")), [], {})
    assert set(bored) == {2, of[39], of[40]}, bored   # dull first, then the dead stretch: no room left for the thumbs
    setting("BORED_MOST", "8"); notes = []
    _o, bored, _w = CW.readers_step(lines, purse("THO8"), Ask(readers=[one, two]), CW.Book("THO8", str(tmp_path / "o8")), notes, {})
    assert {2, of[39], of[40], of[60], of[72], of[92]} <= set(bored) and len(bored) <= 8, bored
    joined = "\n".join(notes)
    assert joined.index("without anything that hits") < joined.index("line 60: a thumb moved") < joined.index("line 72: a thumb moved") < joined.index("line 92:"), notes


# ------------------------------------------------------------------ 3. the mend's order
def test_the_mends_order_says_never_fill_a_stretch():
    for s in ("A stretch is never filled: cut what is not needed, or let the thing already hunting him arrive now.",
              "What hits must grow out of this story and cost or give somebody something; a louder word, a new danger from nowhere or a joke stuck on is worse than silence.",
              "Silence that is waited for with fear is a hit, too."):
        assert s in CW.BORED, s


# ------------------------------------------------------------------ 4/5. old against new, and the money
def _thumb_case(tmp_path, setting, ep):
    on(setting); lines = [CW.read_line(x) for x in good()]; W, of = seen(lines)
    blast = [(i, "awe" if (i // 2) % 2 else "win") for i in range(0, len(lines), 2)]
    both = reader(W, thumb=[(57, "quiet stretch drags on")], blast=blast)
    found = {}; out, bored, _w = CW.readers_step(lines, purse(ep), Ask(readers=[both, both]), CW.Book(ep, str(tmp_path / ep)), [], found)
    return out, of[57], found


def test_where_the_old_holds_better_the_old_lines_come_back(tmp_path, setting):
    out, k, found = _thumb_case(tmp_path, setting, "THT")
    ask = Ask(bored=mend_new_word, check=lambda p: check_holds(p, True))
    got = CW.bored_step(out, [k], [], purse("THT"), ask, CW.Book("THT", str(tmp_path / "t")), [], found)
    assert [l["say"] for l in got] == [l["say"] for l in out], "the old lines are back word for word"
    assert not any("NEWWORD" in l["say"] for l in got)
    assert found["thumb"]["restored"] == 1 and found["thumb"]["dead_after_s"] is not None
    assert any("thumb check" in r["message"] and "old lines are back" in r["message"] and "1" in r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log"))
    _role, _step, _system, prompt = ask.step("thumb_check")[0]
    w = CW.windows(out); assert out[w[k - 1][0]]["say"] in prompt and out[w[k + 1][-1]]["say"] in prompt, "one window before and after go with it"


@pytest.mark.parametrize("letter", ["A", "B"])
def test_a_reader_who_loves_one_letter_brings_no_old_line_back(tmp_path, setting, letter):
    """2 Jan 2027: the order-lover answers the same letter whatever stands under it. Asked again with the letters changed he contradicts himself, and the mend stands."""
    out, k, found = _thumb_case(tmp_path, setting, "THO" + letter)
    ask = Ask(bored=mend_new_word, check=lambda p: {"pairs": [{"i": int(n), "holds": letter} for n in re.findall(r"(?m)^WINDOW (\d+)$", p)]})
    got = CW.bored_step(out, [k], [], purse("THO" + letter), ask, CW.Book("THO" + letter, str(tmp_path / letter)), [], found)
    asked = [x[3] for x in ask.step("thumb_check")]
    assert any("NEWWORD" in l["say"] for l in got) and found["thumb"]["restored"] == 0
    first_old = ("NEWWORD" in asked[0].split("\nA\n", 1)[1].split("\nB\n", 1)[0]) == (letter == "B")
    assert len(asked) == (2 if first_old else 1), "a second ask only where the old won the first; never a third"


def test_the_second_ask_shows_only_what_the_old_won_with_the_letters_changed_and_a_later_job_asks_nothing(tmp_path, setting):
    out, k, found = _thumb_case(tmp_path, setting, "THB"); other = 0 if k else 1
    def check(p):      # the old holds in window k alone
        return {"pairs": [x if x["i"] == k else dict(x, holds="same") for x in check_holds(p, True)["pairs"]]}
    ask = Ask(bored=mend_new_word, check=check); book = CW.Book("THB", str(tmp_path / "b")); go = lambda: CW.bored_step(out, sorted({k, other}), [], purse("THB"), ask, book, [], found)
    got = go(); one, two = [x[3] for x in ask.step("thumb_check")]
    wins = lambda p: [int(n) for n in re.findall(r"(?m)^WINDOW (\d+)$", p)]; part = lambda p: p.split(f"WINDOW {k}\n", 1)[1].split("\nA\n", 1)[1].split("\nB\n", 1)[0]
    assert wins(one) == sorted({k, other}) and wins(two) == [k] and ("NEWWORD" in part(one)) != ("NEWWORD" in part(two))
    assert found["thumb"]["restored"] == 1 and sum("NEWWORD" in l["say"] for l in got) == 1
    assert [l["say"] for l in go()] == [l["say"] for l in got] and len(ask.step("thumb_check")) == 2, "both answers are kept: a later job pays and decides nothing anew"


def test_where_the_new_holds_better_the_new_lines_stand(tmp_path, setting):
    out, k, found = _thumb_case(tmp_path, setting, "THN")
    ask = Ask(bored=mend_new_word, check=lambda p: check_holds(p, False))
    got = CW.bored_step(out, [k], [], purse("THN"), ask, CW.Book("THN", str(tmp_path / "n")), [], found)
    assert any("NEWWORD" in l["say"] for l in got) and found["thumb"]["restored"] == 0


def test_no_room_for_the_check_and_the_new_lines_stand(tmp_path, setting):
    out, k, found = _thumb_case(tmp_path, setting, "THR")
    spent = [0.0]; ask = Ask(bored=mend_new_word, check=lambda p: check_holds(p, True), spent_after_bored=spent)
    got = CW.bored_step(out, [k], [], CW.Purse("THR", spent=lambda ep: spent[0]), ask, CW.Book("THR", str(tmp_path / "r")), [], found)
    assert any("NEWWORD" in l["say"] for l in got) and ask.step("thumb_check") == [], "no room: the ask is left out, never paid for"
    assert found["thumb"]["restored"] == 0


def test_bored_is_no_longer_left_out_but_the_check_may_be(setting):
    on(setting)
    class NoAsk:
        def __call__(self, *a, **k): raise AssertionError("no call over the stop")
    p = CW.Purse("THM", spent=lambda ep: 400.0)
    with pytest.raises(CW.Held): p.call(NoAsk(), "bored", "s", "p")   # kept like the other steps: held, not left out
    assert p.call(NoAsk(), "thumb_check", "s", "p") is None and "bored" not in CW.LEFT_OUT and "thumb_check" in CW.LEFT_OUT


def test_the_price_lines_say_what_a_film_costs_more(setting):
    from whatifs import costguard as CG
    setting("NO_DEAD_SECOND_ON", "FALSE"); off = {x["key"]: x for x in CG.paid_steps("long")}
    on(setting); both = {x["key"]: x for x in CG.paid_steps("long")}
    assert "writing_thumb_check" not in off and "writing_bored" in off and "writing_bored" in both
    assert both["writing_thumb_check"]["usual_inr"] == pytest.approx(CW.inr(CW.STEP_INR["thumb_check"]))
    assert sum(x["usual_inr"] for x in both.values()) - sum(x["usual_inr"] for x in off.values()) == pytest.approx(CW.inr(CW.STEP_INR["thumb_check"]))
    assert CW.STEP_INR["thumb_check"] == 4 and CW.STEP_INR["readers"] == 12   # Rs 4 for the check, Rs 2 more for the readers' longer answers: Rs 6 a film at the cell's rate, in CW.inr


# ------------------------------------------------------------------ 7. the record, before and after
def test_the_record_keeps_before_and_after_and_one_lesson_line(tmp_path, setting):
    on(setting); lines = simple(60); W, of = seen(lines)
    blast = [(i, "awe") for i in range(0, 60, 2) if i not in (40, 42)]
    found = {}; out, bored, _w = CW.readers_step(lines, purse("THL"), Ask(readers=[reader(W, blast=blast)] * 2),
                                                 CW.Book("THL", str(tmp_path / "l")), [], found)
    ask = Ask(bored=mend_same, check=lambda p: {"pairs": [{"i": int(i), "holds": "same"} for i in re.findall(r"(?m)^WINDOW (\d+)$", p)]})
    CW.bored_step(out, bored, [], purse("THL"), ask, CW.Book("THL", str(tmp_path / "l")), [], found)
    rec = found["thumb"]
    assert rec["dead_before_s"] == pytest.approx(12.5) and rec["dead_after_s"] == pytest.approx(12.5), rec
    assert rec["thumbs_before"] == rec["thumbs_after"] == 0
    assert rec["blasts_per_min_before"] == pytest.approx(28 / 2.5) and rec["blasts_per_min_after"] == pytest.approx(28 / 2.5)
    assert "the middle of the last film stood still for 12.5 seconds" in rec["lesson"], rec


# ------------------------------------------------------------------ 6. Shorts
def _story():
    from whatifs import storyshort as ST
    from tests.test_story_write import raw
    return ST, ST.read(raw())


def test_a_story_shorts_judge_names_thumb_lines_and_the_last_line_is_exempt(monkeypatch, setting):
    on(setting)
    from whatifs import models as M
    ST, st = _story(); total = len(ST.spoken(st)); seen = []
    def ask(role, system, prompt, **k):
        seen.append((role, system, prompt))
        return {"leave": [], "thumb": [{"line": 2, "why": "slow walk home drags"}, {"line": total, "why": "ending drags on"},
                                       {"line": 0, "why": "no line zero"}, {"line": 999, "why": "no such line"}], "opening": 0}
    monkeypatch.setattr(M, "ask", ask)
    notes = ST.judge(st, "SHT")[0]
    assert ("thumb", "line 2: a thumb moved: slow walk home drags") in notes, notes
    assert not any("ending drags on" in say or "no line zero" in say or "no such line" in say for _c, say in notes), notes
    assert len(seen) == 1 and '"thumb"' in seen[0][1] and re.search(r"(?:^|(?<=\s))1 [A-Z]+ \[", seen[0][2]), seen[0][1][:200]
    assert '"thumb"' in ST.side("pace")   # the split judge's pace side names them too, in the same call


def test_a_story_shorts_thumb_note_reaches_the_rewrite_that_exists(monkeypatch, setting):
    on(setting)
    from tests.test_story_write import raw
    ST, st = _story()
    from whatifs import models as M
    total = len(ST.spoken(st)); log, say = [], {"story_writer": [raw(), raw()], "jury": [{"thumb": [{"line": 2, "why": "slow walk home drags"}, {"line": total, "why": "ending drags on"}]}]}
    def ask(role, system, prompt, **k):
        log.append((role, system, prompt)); a = say[role]; x = a.pop(0) if len(a) > 1 else a[0]; return x
    monkeypatch.setattr(M, "ask", ask)
    setting("STORY_SECOND_READER_ON", "FALSE"); setting("STORY_JUDGE_SPLIT_ON", "FALSE")
    ST.write("SHT2")
    assert [r for r, _s, _p in log] == ["story_writer", "jury", "story_writer"], "no new call and no new round: the one rewrite there is"
    assert "line 2: a thumb moved: slow walk home drags" in log[2][2] and "ending drags on" not in log[2][2]


# ------------------------------------------------------------------ FALSE = as today, word for word
def test_false_is_as_today_in_the_orders_the_windows_and_the_money(tmp_path, setting):
    setting("NO_DEAD_SECOND_ON", "FALSE"); setting("COMIC_DRAWER", "cutout")
    lines = simple(60); W, of = seen(lines)
    blast = [(i, "awe") for i in range(0, 60, 2) if i not in (40, 42)]
    both = reader(W, thumb=[(10, "slow here")], blast=blast)
    ask = Ask(readers=[both, both]); notes, found = [], {}
    _out, bored, _w = CW.readers_step(lines, purse("THX"), ask, CW.Book("THX", str(tmp_path / "x")), notes, found)
    assert bored == [] and not any("thumb moved" in n or "without anything that hits" in n for n in notes), notes
    assert all(c[2] == DIR.head(CW.READER_OFF) and '"thumb"' not in CW.READER_OFF and '"blast"' not in CW.READER_OFF for c in ask.step("readers"))      # RULES 15 (V1)
    bored_ask = Ask(bored=mend_same)
    CW.bored_step(lines, [0], [], purse("THX"), bored_ask, CW.Book("THXY", str(tmp_path / "y")), [], {})
    assert "never filled" not in bored_ask.step("bored")[0][2]
    assert CW.Purse("THX", spent=lambda ep: 400.0).call(lambda *a, **k: {}, "bored", "s", "p") is None, "step 8 left out for money, as today"
    assert "thumb" not in found
