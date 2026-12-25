"""JOB 65 part 3 - ITS OWN FILMS TEACH MORE: code counts for each public Short its length, its clips, how long its first picture holds, its share of
stillness, who speaks first and the hour it went out; over at least eight films it sets them against views and against who stayed, and says in ONE
line what the best third had that the weakest third had not - films under 900 views count too. A difference resting on fewer than three films a side is
not said; under eight films there is no line. A hint: the writer and the director read it, nothing is held by it. Fake mode, no keys."""
import inspect, json
from whatifs import core, lifetime as LIFE, storydirect as SD, storyshort as ST


def _story(n, quick):
    """A public film's story: quick ones are short, with one clip, a first picture that holds 1 s and the narrator first; slow ones the other way."""
    if quick: sh = [{"seconds": 1.0, "hero": True, "figures": ["F1"]}, {"seconds": 2.0, "hero": False, "figures": []}, {"seconds": 2.0, "hero": False, "figures": []}]
    else: sh = [{"seconds": 5.0, "hero": False, "figures": [], "same": 0}, {"seconds": 3.0, "hero": False, "figures": [], "same": 1}] + [{"seconds": 4.0, "hero": True, "figures": ["F1"]} for _ in range(4)]
    who = "NARRATOR" if quick else "F1"
    return {"beats": [{"lines": [{"who": who, "say": "It began."}], "shots": sh}], "figures": [{"id": "F1", "who": "him", "words": "a man"}]}

def _films(n, views, slow_from=None):
    seen = {}
    for i in range(n):
        quick = slow_from is None or i < slow_from
        core.store().append(ST.TAB, [{"kind": "story", "id": f"T{i}", "short_id": f"SH{i}", "title": f"Film {i}", "json": json.dumps(_story(i, quick))}])
        core.store().append(LIFE.TAB, [{"yt_id": f"Y{i}", "video_key": f"SH{i}", "kind": "short", "published": f"2026-12-{10 + i:02d}T{13 if quick else 3}:30:00Z",
                                        "days": json.dumps([[0, views[i], views[i] * (80 if quick else 40) // 100, views[i] * 0.5, 1, 0]])}])
        seen[f"SH{i}"] = (f"Y{i}", views[i], True)
    return seen


def test_under_eight_films_no_line():
    seen = _films(7, [5000, 4000, 3000, 2000, 1000, 500, 200], slow_from=4)
    assert ST.taught(seen) == ""


def test_the_best_third_against_the_weakest_third_in_one_line():
    seen = _films(9, [9000, 8000, 7000, 3000, 2500, 2000, 400, 300, 200], slow_from=6)      # the three weakest are slow, and two of them are under 900 views
    line = ST.taught(seen)
    assert line and "\n" not in line and "never a rule" in line
    assert "under 900 views" in line and "9 films" in line
    assert "best third by views" in line and "ran 5 s" in line and "against 24 s" in line, line      # length
    assert "1 clip" in line and "against 4" in line                                        # clips
    assert "first picture held 1 s against 8 s" in line                                    # how long the first picture holds
    assert "the narrator spoke first" in line                                              # who speaks first: 3 of 3 against 0 of 3
    assert "stillness" in line and "went out in the evening" in line.lower()               # the hour (India time): 13:30 UTC is 19:00
    assert "by who stayed" in line                                                         # set against who stayed too


def test_a_difference_on_fewer_than_three_films_a_side_is_not_said():
    seen = _films(9, [9000, 8000, 7000, 3000, 2500, 2000, 400, 300, 200], slow_from=8)      # only one slow film: who speaks first differs on one film a side
    line = ST.taught(seen)
    assert "spoke first" not in line


def test_the_writer_and_the_director_read_the_same_line_and_nothing_holds_by_it(monkeypatch):
    seen = _films(9, [9000, 8000, 7000, 3000, 2500, 2000, 400, 300, 200], slow_from=6)
    monkeypatch.setattr(ST, "views", lambda: seen)
    assert ST.taught(seen) in ST.came_back()                                               # the writer's section 9 (ask_words) ...
    assert "ST.came_back(" in inspect.getsource(SD._asked)                                 # ... and the director's question read it
    assert "taught" not in inspect.getsource(ST.faults) and "taught" not in inspect.getsource(ST._stops)
