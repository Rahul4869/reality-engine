"""JOB 26 T15 (plan of 18 Dec, F54): a blank or unreadable SAFETY cell reads its shipped default (each gate stays on), said in the Run_Log once a
day; FALSE typed by him still turns the gate off. Fake mode, no keys."""
from whatifs import core


def test_a_blank_safety_cell_reads_its_default(setting):
    for k in ("CONTRACT_ON", "HOLD_ON_QC_FAIL", "QC_VISION_REQUIRED"):
        want = str(core.DEFAULTS[k][0]).strip().upper() == "TRUE"; assert want, k
        setting(k, ""); assert core.S(k, bool) is True, k                          # blank: the default, never off
        setting(k, "maybe"); assert core.S(k, bool) is True, k                     # unreadable: the default
        setting(k, "FALSE"); assert core.S(k, bool) is False, k                    # his FALSE still turns it off
    assert all(k in core.SAFETY_CELLS for k in ("CONTRACT_ON", "HOLD_ON_QC_FAIL", "QC_VISION_REQUIRED"))
    assert all(str(core.DEFAULTS[k][0]).strip().upper() == "TRUE" for k in core.SAFETY_CELLS)


def test_a_cell_outside_the_safety_list_reads_as_before(setting):
    setting("COMPILATION_ON", ""); assert core.S("COMPILATION_ON", bool) is False   # a cell whose TRUE spends: blank stays off
