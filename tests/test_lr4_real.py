"""A REAL BRAND OR A KNOWN FACE IS WRITTEN DOWN (the last rows, order 4 b, 23 Dec 2026). The look at each picture, paid already, answers one question more: does it show a real brand or a real, known
person? It is a RECORD on the Short's row (column steps): it makes no picture again and holds nothing. The look over all the pictures and its proof keep their words. Offline."""
import json

from whatifs import core, shorts2 as SH, stillsproof as SPF
from tests.test_picture_mend_15dec import FINE, _make, _of


def test_the_name_stands_on_the_row_and_changes_nothing(tmp_path, monkeypatch, setting):
    ev, made, _lines, _ = _make(tmp_path, monkeypatch, setting, "SHREAL1", answer=lambda i, n, mk: dict(FINE, real="Coca-Cola logo" if i == 0 else ""))
    assert SH._STEPS_SEEN["SHREAL1"]["real"] == {"f0": "Coca-Cola logo"} and len(_of(ev, "eye", 0)) == 1 and len(_of(ev, "still", 0)) == 1      # looked at once, made once
    SH._put({"id": "SHREAL1", "kind": "short", "status": "MADE"}); assert json.loads(core.store().rows("Specials")[-1]["steps"])["real"] == {"f0": "Coca-Cola logo"}


def test_an_answer_without_it_is_read_as_before_and_a_new_picture_takes_the_old_name_off(tmp_path, monkeypatch, setting):
    _make(tmp_path, monkeypatch, setting, "SHREAL2", answer=lambda i, n, mk: FINE); assert "real" not in SH._STEPS_SEEN.get("SHREAL2", {})
    (tmp_path / "b").mkdir(); _make(tmp_path / "b", monkeypatch, setting, "SHREAL3", answer=lambda i, n, mk: {"shows": False, "clean": True, "why": "a shop", "real": "Nike"} if (i, n) == (0, 1) else dict(FINE, real=""))
    assert not SH._STEPS_SEEN["SHREAL3"].get("real")


def test_the_question_is_closed_and_the_proven_look_keeps_its_words():
    assert "real brand" in SH.PICTURE_EYE and '"real"' in SH.PICTURE_EYE and "real brand" not in SH.stills_prompt(9) and SPF.version() == "08c469298573"
