"""List 2, row 7 (23 Dec 2026, ruling 2): whatifs/feeling.py is a DEAD-FILM FLOOR and is named so - its set and bars stand before any look, its exam stops at Rs 150 through the money
door, it holds nothing until it passed, and no score says 'felt' or 'engaging' to him. Offline."""
import ast, glob, os, re

import pytest

from whatifs import core, feeling as JF, governor as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YES, NO = [True, True], [False, False]


def _all(): return {k: list(NO) for k in (JF.TRIAL, JF.TRIAL_10, "SH1", "SH2", "SH3")}, {k: list(YES) for k in JF.MUST_PASS}


def test_it_is_named_a_dead_film_floor(capsys):
    src = open(JF.__file__, encoding="utf-8").read(); assert ast.get_docstring(ast.parse(src)).startswith("The dead-film floor") and "judge of feeling" not in src.lower()
    JF.main([]); assert capsys.readouterr().out.startswith("dead-film floor ")


def test_the_set_stands_before_any_look():
    assert len(JF.MUST_PASS) == 12 and JF.SCENE in JF.MUST_PASS and {"9AXOjHwur_w", "XlN1Ms4T6NU"} == set(JF.NEVER_INSIDE) <= set(JF.MUST_PASS)
    import json; must = json.load(open(os.path.join(ROOT, "whatifs", "data", "still_set.json"), encoding="utf-8"))["must"][:4]; assert set(must) <= set(JF.MUST_PASS)      # the four labelled AI hits


def test_nine_of_ten_must_pass_every_film_of_ours_must_fail_and_the_pair_must_split():
    o, t = _all(); assert JF.exam_of(o, t) == (True, "")
    assert JF.exam_of(o, dict(t, **{"9_WNQtFkz3U": [True, False]}))[0]                                        # 11 of 12
    assert not JF.exam_of(o, dict(t, **{"9_WNQtFkz3U": NO, "XlN1Ms4T6NU": NO}))[0]                            # 10 of 12
    assert "pair" in JF.exam_of(o, dict(t, **{JF.SCENE: NO}))[1] and "pair" in JF.exam_of(dict(o, **{JF.TRIAL_10: YES}), t)[1]
    assert "SH2" in JF.exam_of(dict(o, SH2=[False, None]), t)[1] and not JF.exam_of({k: v for k, v in o.items() if k != "SH3"}, t)[0]


def _folder(tmp_path, monkeypatch, says=None):
    for k in (JF.TRIAL, "SH1", "SH2", "SH3", *JF.MUST_PASS): (tmp_path / f"{k}.mp4").write_bytes(b"x")
    asked = []; good = {"seconds": [[s, 1, 1, 2 + 3 * s // 12, 1] for s in range(12)], "story": "He sinks."}; dead = {"seconds": [[s, 0, 0, 0, 1] for s in range(12)], "story": "Clouds."}
    monkeypatch.setattr(JF, "seconds_of", lambda p, most=None: 12); monkeypatch.setattr(JF, "pictures", lambda p, n, width=288: [("image/jpeg", os.path.basename(p))])
    monkeypatch.setattr(JF, "_look", lambda pics, n: asked.append(pics[0][1]) or (good if (says or (lambda f: f.split(".")[0] in JF.MUST_PASS))(pics[0][1]) else dead, 4.0))
    return asked


def test_the_exam_asks_the_money_door_and_stops_at_rs_150(tmp_path, monkeypatch):
    asked = _folder(tmp_path, monkeypatch); door = []
    monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: door.append(inr) or (False, "no room")); ok, why = JF.exam(str(tmp_path)); assert door == [150.0] and not ok and not asked and "no room" in why
    monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: (True, "")); assert JF.exam(str(tmp_path)) == (True, "") and len(asked) == 2 * (5 + 12)      # the trial Short is looked at twice over: whole and its first ten seconds
    row = core.store().rows("Feature_Ledger")[-1]; assert (row["stage"], row["feature"], row["status"]) == ("dead_film_floor", "exam", "pass") and JF.version() in row["evidence"]
    assert not JF.proven()                                                                                    # a pass is typed in by the change that brings it; until then it holds nothing
    asked.clear(); monkeypatch.setattr(JF, "_look", lambda pics, n: asked.append(1) or (None, 40.0)); ok, why = JF.exam(str(tmp_path)); assert not ok and len(asked) <= 3 and core.store().rows("Feature_Ledger")[-1]["status"] == "fail"


def test_a_pair_that_does_not_split_ends_the_exam_at_once(tmp_path, monkeypatch):
    asked = _folder(tmp_path, monkeypatch, says=lambda f: True); monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: (True, "")); ok, why = JF.exam(str(tmp_path)); assert not ok and "pair" in why and len(asked) == 4


def test_a_missing_film_is_no_exam_and_costs_nothing(tmp_path, monkeypatch):
    asked = _folder(tmp_path, monkeypatch); os.remove(tmp_path / "XlN1Ms4T6NU.mp4"); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: pytest.fail("asked for money")); ok, why = JF.exam(str(tmp_path)); assert not ok and "XlN1Ms4T6NU" in why and not asked


def test_no_score_says_felt_or_engaging_and_nothing_live_reads_the_floor():
    bad = re.compile(r"\b(felt|engaging)\b[^.]{0,20}(\bscore|\d)|(\bscores?|\brated|\bjudged|\bfloor)\b[^.]{0,30}\b(felt|engaging)\b", re.I)
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True) + glob.glob(os.path.join(ROOT, "tools", "*.py")):
        src = open(f, encoding="utf-8").read(); tree = ast.parse(src)
        assert not [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and bad.search(n.value)], f
        if os.path.basename(f) != "feeling.py": assert not re.search(r"^[^#\n]*(\bimport\b[^#\n]*\bfeeling\b|from whatifs\.feeling|-m whatifs\.feeling)", src, re.M), f
