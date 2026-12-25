"""JOB 71 (25 Dec 2026): the comic film's writer - its counts, its price and money stop, its writing steps, its shot table and its law. Made-up stories only (a man and a kettle)."""
import copy
import pytest
from whatifs import comicwrite as CW

N = 150                    # lines of 12 words: 1,800 words, 643 s at 2.8 words a second


def good():
    """One good made-up set of lines: every count holds."""
    lines = []
    for i in range(N):
        l = {"say": f"the man sets the kettle down near window number {i} and waits", "who": "", "place": f"place{i // 7}", "new": i % 2 == 0,
             "joke": (i // 4) % 4 + 1 if i % 4 == 1 else 0, "hurt": i % 4 == 3, "fact": i in (20, 110), "source": "a made-up almanac" if i in (20, 110) else "",
             "danger": i in (63, 67), "plant": {4: "kettle", 8: "key"}.get(i, ""), "pay": {100: "kettle", 140: "kettle", 120: "key"}.get(i, ""),
             "ask": i == 61, "answer": i == 147, "face": "calm", "tone": "plain", "name": ["Tom"] if i in (10, 90) else []}
        lines.append(l)
    return lines


def faults(lines, rows=()):
    return CW.counts(lines, CW.estimate(lines), rows=rows)


def test_the_good_set_has_no_fault_and_its_clock_runs_at_the_speed_of_speech():
    lines = good(); clock = CW.estimate(lines)
    assert faults(lines) == []
    assert len(clock["words"]) == 12 * N and len(clock["lines"]) == N and clock["lines"][3] == {"first": 36, "last": 47, "who": ""}
    assert clock["words"][-1]["t1"] == pytest.approx(12 * N / CW.WPS)


def _set(i, **kw):
    def f(ls): ls[i].update(kw)
    return f


def _each(fn):
    def f(ls):
        for i, l in enumerate(ls): fn(i, l)
    return f


def _wordy(ls):
    for l in ls[:20]: l["say"] += " and"


CASES = [
    ("no new line for", _each(lambda i, l: l.update(new=i % 3 == 0))),
    ("no joke, hurt or fact for", _each(lambda i, l: l.update(hurt=False) if 40 < i < 50 else None)),
    ("one place", _each(lambda i, l: l.update(place="place5") if 35 <= i < 50 else None)),
    ("places last", _each(lambda i, l: l.update(place=f"p{i // 4}"))),
    ("names in three minutes", _each(lambda i, l: l.update(name=[f"n{i}"]) if i in (30, 32, 34, 36, 38) else None)),
    ("is never paid", _set(12, plant="lid")),
    ("has no plant before it", _set(130, pay="cup")),
    ("no plant is paid twice", _set(140, pay="")),
    ("is never used", _each(lambda i, l: l.update(joke=1) if l["joke"] == 4 else None)),
    ("of the jokes", _each(lambda i, l: l.update(joke=1) if l["joke"] in (2, 3) and i % 3 else None)),
    ("a joke while somebody can be lost", _set(65, danger=True)),
    ("no fact in the first half", _set(20, fact=False, source="")),
    ("no fact in the second half", _set(110, fact=False, source="")),
    ("a fact without a source", _set(20, source="")),
    ("asks, not one", _set(73, ask=True)),
    ("the ask is no joke", _set(61, joke=0)),
    ("the ask comes at", lambda ls: (ls[61].update(ask=False), ls[17].update(ask=True))),
    ("before the last 120 s", _set(100, answer=True)),
    ("words in one line", _set(30, say="the man sets the kettle down near the window and waits there for one long hour")),
    ("slop", _set(30, say="the man will leverage the kettle near the window and waits")),
    ("unsafe", _set(30, say="dare you to try this at home says the man with the kettle")),
    ("words in all", lambda ls: [l.update(say=" ".join(l["say"].split()[:10])) for l in ls]),
    ("the voice lasts", lambda ls: ls.extend(copy.deepcopy(ls[-50:]))),
]


@pytest.mark.parametrize("says, spoil", CASES, ids=[c[0] for c in CASES])
def test_each_count_fails_its_own_bad_example(says, spoil):
    lines = good(); spoil(lines); got = faults(lines)
    assert any(says in f for f in got), got
    assert all(f.startswith("at ") and " s: " in f for f in got)


def test_a_picture_word_that_may_not_be_shown_is_counted_and_a_harmless_one_is_not():
    rows = [{"line": 5, "word": 0, "words": "a knife on the table"}, {"line": 9, "word": 2, "words": "butter knife"}]
    got = faults(good(), rows)
    assert len([f for f in got if "unsafe" in f]) == 1 and "knife" in got[0]


def test_a_clock_that_does_not_fit_the_lines_is_a_fault():
    lines = good(); clock = CW.estimate(lines[:-1])
    assert any("the clock has" in f for f in CW.counts(lines, clock))
