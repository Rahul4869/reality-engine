"""JOB 30 E10 (a gap of STAGE 1 D1 that the whole suite found): while form D cannot be made yet, the one-time move to form D WAITS - and it says why
ONCE for a reason, not on every Setup and every run. A Setup run twice adds nothing to the run log but the lines the desk ruled it may say each time
(tests/test_v91_matrix.py, the JOINB J2 ruling); the reason itself stays on his dashboard (dash._sheet_line). Proven both ways."""
from whatifs import core, manage as MG

WAITS = "the move to form D waits"


def _said():
    core.flush_log()                                                                                     # log() keeps its rows until a flush: the run log is read as a run leaves it
    return [r for r in core.store().rows("Run_Log") if WAITS in str(r.get("message") or "")]


def test_the_waiting_line_is_said_once_for_a_reason_and_again_for_a_new_one(setting):
    from whatifs import looks as LK
    st = core.store(); setting("STAGE1_FORM_D_ON", "TRUE")
    assert "SHORT_SHEET_FILE" in LK.ready()                                                              # as shipped: no sheet is filed
    for _ in range(3): assert MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE")                 # it waits each time, as before
    assert len(_said()) == 1 and _said()[0]["level"] == "WARN" and "SHORT_SHEET_FILE" in _said()[0]["message"]      # said ONCE - and said: never silent
    setting("SHORT_SHEET_FILE", "sheet.png"); setting("SHORT_CLIP_KIND", "clip_of_no_table")             # another reason now: it is said, once
    for _ in range(2): assert MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE")
    assert len(_said()) == 2 and "SHORT_CLIP_KIND" in _said()[1]["message"]
    setting("SHORT_SHEET_FILE", ""); setting("SHORT_CLIP_KIND", core.DEFAULTS["SHORT_CLIP_KIND"][0])     # the first reason again, after another: said again (the newest line is the one that holds)
    assert MG.stage1_form_d(st) == [] and len(_said()) == 3 and "SHORT_SHEET_FILE" in _said()[2]["message"]
    assert MG.stage1_form_d(st) == [] and len(_said()) == 3


def test_the_move_itself_is_as_before_once_the_cells_are_right(setting):
    from whatifs import formats as FMT
    st = core.store(); setting("STAGE1_FORM_D_ON", "TRUE")
    assert MG.stage1_form_d(st) == [] and len(_said()) == 1
    setting("SHORT_SHEET_FILE", "sheet.png")
    assert core.S("STAGE1_D_WAIT").strip()                                                               # the reason it said is kept while it waits
    assert MG.stage1_form_d(st) and FMT.short_shares() == {"D": 100} and core.S("STAGE1_D_DONE").strip() and len(_said()) == 1
    assert not core.S("STAGE1_D_WAIT").strip()                                                           # moved: nothing is waited for any more
