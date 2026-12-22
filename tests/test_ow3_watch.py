"""Row 3 of the open rows (23 Dec 2026): the stranger's 1 to 10 for "would watch it again" has no proof, so it is stored and shown and holds no paid Short until an exam
proves it (cell SHORT_WATCH_HOLDS, FALSE). Its other questions hold as before. Offline."""
from whatifs import core, stranger as ST

PREM, TITLE = "What if a wall fell on you?", "A Wall Falls On You"


def _ans(**k): return dict(ST.fake_answer(PREM, TITLE), about="A wall falls on a man.", **k)


def test_a_low_score_is_shown_and_holds_nothing():
    st, why, line = ST.verdict(_ans(watch=2), PREM, TITLE)
    assert st == "pass" and why == "" and "would watch again 2/10" in line and "missed" not in line, (st, why, line)
    assert '"watch":2' in ST.record("", "eye", {"status": st, "why": why, "line": line, "answer": _ans(watch=2)}).replace(" ", "")      # stored on the Short's row


def test_the_other_questions_hold_as_before():
    for bad, said in ((dict(understood_at_s=9), "understood the topic only at"), (dict(mismatch=[1, 2, 3, 4, 5]), "do not show what the voice says"), (dict(voice={"clear": "no"}), "the voice is not clear"), (dict(defects=[1]), "deformed")):
        st, why, _l = ST.verdict(dict(_ans(watch=2), **bad), PREM, TITLE); assert st == "fail" and said in why and "/10" not in why, (st, why)


def test_the_cell_brings_the_floor_back_and_ships_off(setting):
    assert core.DEFAULTS["SHORT_WATCH_HOLDS"][0] == "FALSE"
    setting("SHORT_WATCH_HOLDS", "TRUE"); st, why, _l = ST.verdict(_ans(watch=2), PREM, TITLE); assert st == "fail" and "watch again only 2/10 (at least 6)" in why, (st, why)


def test_a_long_video_and_the_ear_before_any_picture_are_not_touched():
    assert "keep watching only 2/10" in ST.verdict(_ans(watch=2), PREM, TITLE, "long")[1] and "keep listening only 2/10" in ST.verdict(_ans(watch=2), PREM, TITLE, "ear")[1]
