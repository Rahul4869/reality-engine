"""24 Dec 2026, run 51545784320: the first story film after a Merge stopped at once, nothing paid, for the Sheet had no tab "Stories": new cells reached it at the first job, new tabs only at the daily learning job.
Now the first job after a Merge makes what is missing, tabs and columns, before anything reads them. A Google of the test's own; nothing goes out."""
import re
import pytest
from whatifs import cellmoves as CM, core
from tests.test_ow24_cells import merged      # noqa: F401 - fixture: a job of the merged code

class Google(core.SheetStore):
    """A Sheet in memory that answers as Google does: a tab it has not is "Unable to parse range", a header wider than its grid is refused."""
    def __init__(self, tabs): self.id = "X"; self.v = {t: [list(h)] for t, h in tabs.items()}; self.wide = {t: 26 for t in tabs}; self.asked = []
    def _req(self, method, url, **kw):
        self.asked.append(method); q, body = kw.get("params") or {}, kw.get("json") or {}
        if "fields=sheets.properties" in url: return {"sheets": [{"properties": {"title": t, "sheetId": n, "gridProperties": {"columnCount": self.wide[t]}}} for n, t in enumerate(self.v)]}
        if url.endswith(":batchUpdate"):
            for r in body["requests"]:
                if "addSheet" in r: p = r["addSheet"]["properties"]; assert p["title"] not in self.v; self.v[p["title"]] = []; self.wide[p["title"]] = p["gridProperties"]["columnCount"]
                if "appendDimension" in r: self.wide[list(self.v)[r["appendDimension"]["sheetId"]]] += r["appendDimension"]["length"]
            return {}
        if url.endswith("values:batchGet"): return {"valueRanges": [{"values": self._tab(r)[:1]} for r in q["ranges"]]}
        tab = self._tab(url.split("/values/")[1])
        if method == "GET": return {"values": tab[:1] if "!1:1" in url else tab}
        name = re.split(r"!|\?|:", url.split("/values/")[1])[0]; head = body["values"][0]; assert len(head) <= self.wide[name]; self.v[name][:1] = [head]; return {}
    def _tab(self, r):
        t = re.split(r"!|\?|:", r)[0].strip("'")
        if t not in self.v: raise RuntimeError(f"Sheets 400: Unable to parse range: {t}")
        return self.v[t]

def older():
    """His Sheet as it stood that morning: every tab but three, and one tab from before its last column."""
    t = {k: h for k, h in core.TABS.items() if k not in ("Stories", "Free_Motion", "Search_Terms")}; t["Specials"] = core.TABS["Specials"][:26]; t["Sheet1"] = ["his own"]; return t

def test_what_is_missing_is_made_with_its_heading_and_nothing_else_is_touched():
    g = Google(older()); g.v["Specials"].append(["a row"]); before = {t: [list(r) for r in v] for t, v in g.v.items()}
    with pytest.raises(RuntimeError, match="Unable to parse range"): g._tab("Stories")
    assert sorted(g.fit_tabs()) == ["Free_Motion", "Search_Terms", "Specials", "Stories"]
    assert g.v["Stories"] == [core.TABS["Stories"]] and g.v["Specials"] == [core.TABS["Specials"], ["a row"]] and all(g.v[t] == v for t, v in before.items() if t != "Specials")
    n = len(g.asked); assert g.fit_tabs() == [] and len(g.asked) - n == 2 and n < 12      # it may be asked at any start: two readings when nothing is missing, never one for each tab

def test_the_first_job_after_a_merge_makes_them_before_it_writes_a_cell(merged, monkeypatch):
    did = []; monkeypatch.setattr(type(core.store()), "fit_tabs", lambda self: did.append("tabs") or [], raising=False); monkeypatch.setattr(CM, "moves", lambda st: did.append("moves")); monkeypatch.setattr(CM, "new_rows", lambda st: did.append("rows"))
    assert CM.first_job("special") and did == ["tabs", "moves", "rows"] and not CM.first_job("special") and len(did) == 3

def test_tabs_that_could_not_be_made_are_tried_again_by_the_next_job(merged, monkeypatch):
    monkeypatch.setattr(type(core.store()), "fit_tabs", lambda self: (_ for _ in ()).throw(RuntimeError("Sheets busy after retries")), raising=False); did = []; monkeypatch.setattr(CM, "new_rows", lambda st: did.append(1))
    CM.first_job("tick"); assert did == [1]; monkeypatch.setattr(type(core.store()), "fit_tabs", lambda self: did.append("tabs") or [], raising=False); CM.first_job("special"); assert did == [1, "tabs", 1]
