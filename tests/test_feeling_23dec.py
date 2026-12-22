"""FELT_BRIEF point 6 (23 Dec 2026): the judge of feeling - its bars, its exam and its sums. No look is bought here and none anywhere: nothing on the live path knows the module."""
import glob, os, re
import pytest
from whatifs import core, feeling as JF, felt as FELT, fakes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _film(n=50, body=lambda s: True, force=lambda s: True, danger=lambda s: 2 + 3 * s // 50, gear=lambda s: True):
    return [{"s": s, "body": body(s), "force": force(s), "danger": danger(s), "gear": gear(s)} for s in range(n)]

def _fails(film, named=None): return sorted(k for k, v in JF.verdict(film, named)["bars"].items() if v["ok"] is False)


def test_a_film_that_grows_worse_on_a_body_passes_every_bar():
    v = JF.verdict(_film(), (6, 7)); assert v["passed"] and _fails(_film(), (6, 7)) == [] and set(v["bars"]) == {"early", "force", "run", "empty", "rising", "peak", "gear", "retold"}, v


@pytest.mark.parametrize("bar,film,named", [
    ("early", _film(danger=lambda s: 0 if s < 2 else 2 + 3 * s // 50), (7, 7)),                 # calm in the first two seconds
    ("early", _film(body=lambda s: s >= 2), (7, 7)),                                            # a danger nobody is in
    ("force", _film(force=lambda s: s % 2 == 0), (7, 7)),                                       # the force is seen in half of the seconds
    ("run", _film(body=lambda s: not 20 <= s < 25), (7, 7)),                                    # five seconds without him
    ("empty", _film(body=lambda s: s % 10 not in (3, 5, 7)), (7, 7)),                           # three seconds in ten without him
    ("rising", _film(danger=lambda s: 5 if s in (1, 45, 46, 47) else 4 if s < 25 else 2), (7, 7)),      # worse before the middle than after it
    ("peak", _film(danger=lambda s: 5 if 25 <= s < 29 else 2 + s // 25), (7, 7)),               # its worst seconds stand in the middle
    ("gear", _film(gear=lambda s: s != 30), (7, 7)),                                            # one second in other clothes
    ("retold", _film(), (4, 7))])                                                               # a stranger tells four of seven rungs
def test_each_bar_fails_a_film_on_its_own_fault_and_only_that(bar, film, named):
    assert _fails(film, named) == [bar], JF.verdict(film, named)


def test_a_film_without_a_script_of_ours_is_not_marked_on_the_retelling_and_a_hole_is_no_pass():
    v = JF.verdict(_film()); assert v["bars"]["retold"]["ok"] is None and v["passed"]                           # a top Short: its script is not known
    for bad in ([], None, _film()[:9] + _film()[11:], [dict(x, danger=None) for x in _film()], [{"s": 0}]):
        v = JF.verdict(bad, (7, 7)); assert v["unread"] and not v["passed"], v


def test_the_film_he_rejected_fails_five_of_six_as_the_rulings_eye_saw_it():
    """FELT_RULING 5, by eye: calm 0-3.4 s; no body in 36%, one run of 8.8 s; other gear; the peak missing; the retelling 'a man hangs, looks at weather, laughs'."""
    gone = set(range(8, 17)) | set(range(43, 47)) | {24, 25, 30, 31, 32, 33, 34}
    f = _film(55, body=lambda s: s not in gone, force=lambda s: s in (15, 16, 17, 18), danger=lambda s: 0 if s < 4 else 1, gear=lambda s: s not in (23, 24, 46, 47))
    assert {"early", "force", "run", "empty", "gear", "retold"} <= set(_fails(f, (2, 14)))


def test_the_eye_gets_two_frames_a_second_and_never_a_word_of_the_script():
    sysm, q = JF.look_words(50); assert JF.FPS == 2 and "100 pictures" in q and "50 lines" in q and all(w in q for w in ("body", "force", "danger", "gear"))
    said = " ".join(FELT.text(d) for d in core_films()); assert not [s for s in re.split(r"(?<=[.!?])\s+", said) if len(s.split()) > 3 and s in sysm + q]
    assert "script" not in (sysm + q).lower() and "sound" in sysm                                  # it is told that it hears nothing
    r = JF.retold_words("A man sinks in corn.", ["the corn closes over his knees", "his ribs cannot rise"]); assert "1. the corn closes over his knees" in r and "A man sinks in corn." in r

def core_films():
    import json
    return json.load(open(os.path.join(ROOT, "whatifs", "data", "felt_offline.json"), encoding="utf-8"))


def test_an_answer_is_read_strictly():
    good = {"seconds": [[s, 1, 1, 3, 1] for s in range(50)], "story": "A man sinks."}
    assert JF.read(good, 50)[0] == [{"s": s, "body": True, "force": True, "danger": 3, "gear": True} for s in range(50)] and JF.read(good, 50)[1] == "A man sinks."
    for bad in (None, {}, {"seconds": good["seconds"][:-2], "story": "x"}, {"seconds": [[s, 1, 1, 9, 1] for s in range(50)], "story": "x"}, {"seconds": [["a", 1, 1, 1, 1]] * 50, "story": "x"}, {"seconds": good["seconds"]}):
        assert JF.read(bad, 50) == (None, ""), bad
    assert JF.named({"named": [1, 3, 3, 9, "x"]}, 7) == (2, 7) and JF.named(None, 7) is None


def test_the_exam_is_named_before_any_look_and_passes_only_whole():
    assert len(JF.MUST_PASS) >= 5 and all(re.fullmatch(r"[\w-]{11}", i) and t for i, t in JF.MUST_PASS.items()) and "9_WNQtFkz3U" in JF.MUST_PASS
    tops = {i: [True, True] for i in JF.MUST_PASS}; ours = {f"SH{n}": [False, False] for n in range(3)}; ours[JF.TRIAL] = [False, False]
    assert JF.exam_of(ours, tops) == (True, "")
    assert "the trial Short" in JF.exam_of({k: v for k, v in ours.items() if k != JF.TRIAL}, tops)[1]
    assert "SH1" in JF.exam_of(dict(ours, SH1=[False, True]), tops)[1] and "9_WNQtFkz3U" in JF.exam_of(ours, dict(tops, **{"9_WNQtFkz3U": [True, None]}))[1]
    assert not JF.exam_of(ours, {k: v for k, v in list(tops.items())[1:]})[0] and not JF.exam_of({JF.TRIAL: [False, False]}, tops)[0]


def test_until_it_has_passed_it_holds_nothing_and_is_quoted_nowhere(monkeypatch):
    assert JF.PASSED == "" and not JF.proven(); v = JF.version(); assert re.fullmatch(r"[0-9a-f]{12}", v)
    monkeypatch.setattr(JF, "PASSED", v); assert JF.proven()
    monkeypatch.setitem(JF.BARS, "force", 0.5); assert JF.version() != v and not JF.proven()                 # a bar that is moved is another judge: unproven again
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True) + glob.glob(os.path.join(ROOT, "tools", "*.py")) + glob.glob(os.path.join(ROOT, ".github", "**", "*.yml"), recursive=True):
        if os.path.basename(f) != "feeling.py": assert not re.search(r"^[^#\n]*(\bimport\b[^#\n]*\bfeeling\b|from whatifs\.feeling|whatifs/feeling|-m whatifs\.feeling)", open(f, encoding="utf-8").read(), re.M), f


def test_the_bars_are_the_rulings_own_numbers():
    assert JF.BARS == {"early_s": 2.0, "force": 0.60, "run_s": 4, "empty": 0.25, "peak_from": 0.60, "gear_breaks": 0, "retold": 0.70, "danger_least": 2}


def test_the_exam_is_summed_from_saved_answers_by_code_and_buys_nothing(tmp_path, capsys, monkeypatch):
    import json
    from whatifs import models as M
    for n in ("ask", "ask_many", "ask_vision"): monkeypatch.setattr(M, n, lambda *a, **k: pytest.fail("the exam's sums asked a model"))
    ans = lambda f: {"seconds": [[r["s"], int(r["body"]), int(r["force"]), r["danger"], int(r["gear"])] for r in f], "story": "A man sinks."}
    good, dead = ans(_film()), ans(_film(force=lambda s: False)); top = {"n": 50, "looks": [good, good]}; ours = {"n": 50, "looks": [dead, dead], "named": [{"named": [1]}] * 2, "of": 7}
    films = dict({k: top for k in JF.MUST_PASS}, **{k: ours for k in (JF.TRIAL, "SH1", "SH2", "SH3")}); f = tmp_path / "looks.json"
    f.write_text(json.dumps(films)); assert JF.main([str(f)]) == 0 and f"PASSED at {JF.version()}" in capsys.readouterr().out
    f.write_text(json.dumps(dict(films, SH2=dict(ours, looks=[dead, good], named=[{"named": [1]}, {"named": [1, 2, 3, 4, 5, 6]}])))); assert JF.main([str(f)]) == 1 and "SH2 did not fail in every look" in capsys.readouterr().out
    assert JF.main([]) == 0; o = capsys.readouterr().out; assert JF.version() in o and "not proven" in o and "Quicksand" in o
