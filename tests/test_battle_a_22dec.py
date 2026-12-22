"""BATTLE A (22 Dec 2026): the code private at no cost - a quiet day of machine time at USD 0.15 or less, a repair's Checks in its cheapest honest form, a wait that costs
more than it saves is not waited, GitHub's room beside the free 12, the order of what is held at 10 of the 12, and nothing of ours that needs public code."""
import datetime as dt, json, os, re
import pytest
from whatifs import core
from tests.test_pr11_growth import _LiveSheet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ 1a. the learning run's first step: the Sheet's tabs in 3 reads, not two for every tab
class _Counted(_LiveSheet):
    """The Sheet in memory that also answers values:batchGet as Google does: one valueRange a range, no 'values' on an empty one."""
    def __init__(self, ladder, width=32, short=0, empty=()):
        super().__init__(ladder, width); self.gets = []; self.short = short; self.empty = set(empty)
    def _req(self, method, url, **kw):
        if method == "GET": self.gets.append(url)
        if url.endswith("/values:batchGet"):
            tabs = [r.split("!")[0].strip("'") for r in kw["params"]["ranges"]]
            vr = [({} if t in self.empty or not self.v[t] else {"values": [list(self.v[t][0])]}) for t in tabs]
            return {"valueRanges": vr[self.short:]}
        return super()._req(method, url, **kw)

def test_the_tabs_are_checked_in_three_reads(monkeypatch):
    # measured on 21 Dec: two reads for each of 122 tabs at Google's 50 a minute = 5 minutes of a paid machine every day, waiting
    sh = _Counted(core.TABS["Ladder"]); sh.ensure_tabs()
    assert len(sh.gets) <= 3 and sh.puts == [], (len(sh.gets), sh.puts)

def test_a_missing_column_is_still_added_once_and_the_tab_grows_first():
    old = core.TABS["Ladder"][:-1]; sh = _Counted(old, width=len(old)); sh.ensure_tabs()
    assert sh.v["Ladder"][0] == core.TABS["Ladder"] and sh.puts == [("Ladder", 1)] and sh.w["Ladder"] >= len(core.TABS["Ladder"])
    n = len(sh.gets); sh.ensure_tabs(); assert sh.puts == [("Ladder", 1)] and len(sh.gets) - n <= 3

def test_a_batch_that_came_back_short_is_never_read_as_empty_tabs():
    # one answer too few: every tab would be read as its neighbour. The tabs are then asked one by one, as before, and no header is written over
    sh = _Counted(core.TABS["Ladder"], short=1); before = {t: [list(r) for r in v] for t, v in sh.v.items()}; sh.ensure_tabs()
    assert sh.v == before and sh.puts == [] and len(sh.gets) > len(core.TABS)

def test_a_tab_the_batch_calls_empty_is_asked_once_more_before_its_header_is_written():
    sh = _Counted(core.TABS["Ladder"], empty={"Ladder"}); sh.ensure_tabs()
    assert sh.puts == [], "row 1 was there: a batch that lost it must not have it written again"
    sh.v["Ladder"] = []; sh.ensure_tabs(); assert sh.v["Ladder"][0] == core.TABS["Ladder"] and sh.puts == [("Ladder", 1)]
