"""27 Dec 2026: the job logs of the long films are public and the films are not out: no printed line carries their words, nor a short scrap of them in quotes; the Sheet's Run_Log keeps the whole line."""
import json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core
from tests.test_comicfilm import NOW, road, bought_drawings  # noqa: F401

LINE = "The teapot keeps every promise I ever broke"
def private(): core.flush_log(); return " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))

def test_a_short_scrap_in_quotes_is_hidden_and_other_quotes_stand(capsys):
    core.quiet({"lines": [{"say": LINE}]}); core.log("lifted 'every promise' and \"teapot\" of 'gem_pro', it's 'I ever broke'"); out = capsys.readouterr().out
    assert "every promise" not in out and "teapot" not in out and "ever broke" not in out and "'gem_pro'" in out and "it's" in out and "every promise" in private()

def test_a_reply_of_the_writer_that_is_refused_leaves_no_word_in_the_log(capsys):
    def read(d): raise ValueError(f"the chapter '{d['lines'][0]['say']}' tells the end")
    with pytest.raises(CW.Held): CW.ask_read(CW.Purse("S1", spent=lambda ep: 0.0), lambda *a, **k: {"lines": [{"say": LINE}]}, "words", "", "", read)
    out = capsys.readouterr().out; assert "held after one more try" in out and "teapot" not in out and "teapot" in private()

def test_a_kept_step_read_by_a_later_job_is_quiet_too(tmp_path, capsys):
    book = CW.Book("S1", str(tmp_path)); purse = CW.Purse("S1", spent=lambda ep: 0.0); book.get("words", purse, lambda: [LINE]); core._UNRELEASED.clear(); book.get("words", purse, lambda: 1 / 0)
    core.log(f"why: {LINE}"); assert "teapot" not in capsys.readouterr().out

def test_a_film_in_the_making_never_prints_its_title_or_its_lines(road, capsys, monkeypatch):
    real = CF.scenes; monkeypatch.setattr(CF, "scenes", lambda p, *a, **k: core.log(f"about '{p['title']}': the man puts the kettle down number 4") or real(p, *a, **k)); r = CF.run(NOW); assert r["ok"], r
    out = capsys.readouterr().out; assert "about '***'" in out and "puts the kettle down" not in out and "The Kettle That Flew" not in out

def test_what_the_check_saw_is_not_told_in_public(capsys):
    from whatifs import comiccheck as CC
    src = open(CC.__file__, encoding="utf-8").read(); bad = [l for l in src.splitlines() if "log(f\"comic check" in l and ("faults" in l or "why" in l) and "public=" not in l]; assert not bad
