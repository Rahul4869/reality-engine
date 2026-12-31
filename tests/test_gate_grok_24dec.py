"""24 Dec 2026: ways past the lock on repairs that go live by themselves, found by an outside reader and proven here. No keys, no network."""
import pytest
from whatifs import builds as BLD
from tests.test_job63_repairs import _f, _patch


def _held(name, *rows): return BLD._repair_held([_f(name, _patch(*rows))])


@pytest.mark.parametrize("row", [
    "+    import whatifs.media; whatifs.media.animate(None, 'p', 'x', 'p', 'ep')",
    "+    whatifs.media.animate(None, 'p', 'x', 'p', 'ep')",
])
def test_a_paid_call_by_its_whole_name_is_held(row):
    assert _held("whatifs/charts.py", "     vals = [float(v) for v in values if v is not None]", "+    import whatifs.media", row)


def test_a_limit_moved_by_its_indent_is_held():
    line = next(x for x in open(BLD.__file__.replace("builds.py", "storysame.py"), encoding="utf-8").read().split("\n") if x.startswith("NEAR"))
    assert _held("whatifs/storysame.py", "-" + line, "+    " + line)


@pytest.mark.parametrize("was,new", [("def near(a, b, most=50):", "def near(a, b, most=1000000):"), ("    most = 50", "    most = 1000000"), ("    return min(most, 50)", "    return min(most, 1000000)")])
def test_a_changed_number_is_held(was, new):
    assert _held("whatifs/storysame.py", "-" + was, "+" + new)


@pytest.mark.parametrize("row", ["+    x = 1; from whatifs import media", "+    if vals: import whatifs.media as m", "+    import os, whatifs.media"])
def test_an_import_hidden_in_a_line_is_held(row): assert _held("whatifs/charts.py", "     vals = [float(v) for v in values if v is not None]", row)


def test_plain_mends_still_go_in():
    from tests.test_job63_repairs import GOOD_FIX, GOOD_FIX2, NEW_TEST
    for f in (GOOD_FIX, GOOD_FIX2, NEW_TEST): assert BLD._repair_held([f]) == "", f["filename"]
