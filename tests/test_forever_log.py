"""FOREVER 8 (22 Dec 2026, the audit's C7): the log's rows over 90 days leave the Sheet once the week's backup zip that holds them is saved; the money's rows
never do. Fake mode, no key, no network."""
import csv, datetime as dt, io, os, zipfile
import pytest
from whatifs import caretaker as CT, core

NOW = dt.datetime(2027, 6, 6, 9, 0, tzinfo=dt.timezone.utc)


def _row(days, msg, ts=None): return {"ts": ts if ts is not None else core.iso(NOW - dt.timedelta(days=days)), "job": "tick", "episode_id": "", "level": "INFO", "message": msg}

@pytest.fixture
def log(tmp_path, monkeypatch, setting):
    monkeypatch.setenv("WI_WORK", str(tmp_path)); setting("SHEET_BACKUP_ON", "TRUE")
    st = core.store(); st.replace("Run_Log", [_row(200, "oldest"), _row(0, "no date", ts="?"), _row(91, "old"), _row(89, "young"), _row(10, "ten days"), _row(1, "yesterday")])
    st.append("Cost_Log", [{"ts": core.iso(NOW - dt.timedelta(days=200)), "item": "a dear thing", "inr": "5"}]); return st

def _left(): return [r["message"] for r in core.store().rows("Run_Log")]

def test_old_log_rows_leave_the_sheet_after_they_are_in_the_zip(log, tmp_path):
    name = CT.backup(NOW); z = zipfile.ZipFile(os.path.join(str(tmp_path), name))
    kept = [r["message"] for r in csv.DictReader(io.StringIO(z.read("Run_Log.csv").decode()))]
    assert kept == ["oldest", "no date", "old", "young", "ten days", "yesterday"] and _left() == ["young", "ten days", "yesterday"]
    assert any(r["item"] == "a dear thing" for r in log.rows("Cost_Log")), "the money's rows stay"

def test_nothing_leaves_when_the_zip_was_not_saved(log, monkeypatch):
    from whatifs import publish as PUB
    def down(*a, **k): raise RuntimeError("Drive did not answer")
    monkeypatch.setattr(CT, "FAKE", False); monkeypatch.setattr(PUB, "drive_upload", down)
    with pytest.raises(RuntimeError): CT.backup(NOW)
    assert len(_left()) == 6

@pytest.mark.parametrize("cell,left", [("0", 6), ("3", 2), ("100", 5)])
def test_the_cell_says_how_long(log, setting, cell, left):
    setting("RUN_LOG_KEEP_D", cell); CT.backup(NOW); assert len(_left()) == left      # 0 = never; never fewer than 30 days

def test_one_row_always_stays(log):
    log.replace("Run_Log", [_row(200, "a"), _row(199, "b")]); CT.backup(NOW); assert _left() == ["b"]


class Sheet(core.SheetStore):
    def __init__(self, first): super().__init__("x"); self.first = first; self.sent = []
    def _req(self, method, url, **kw):
        self.sent.append((method, url, kw.get("json")))
        if "fields=sheets" in url: return {"sheets": [{"properties": {"sheetId": 7, "title": "Run_Log"}}, {"properties": {"sheetId": 8, "title": "Cost_Log"}}]}
        return {"values": [[self.first]]} if method == "GET" else {}

def test_the_live_sheet_deletes_the_top_rows_in_one_step():
    s = Sheet("T2"); assert s.drop_first("Run_Log", 3, "T2") == 3
    posts = [x for x in s.sent if x[0] != "GET"]; assert len(posts) == 1 and posts[0][1].endswith(":batchUpdate")
    assert posts[0][2] == {"requests": [{"deleteDimension": {"range": {"sheetId": 7, "dimension": "ROWS", "startIndex": 1, "endIndex": 4}}}]}
    assert any("Run_Log!A4:A4" in x[1] for x in s.sent), "the last row to go is looked at first"

def test_the_live_sheet_deletes_nothing_when_its_rows_moved():
    s = Sheet("T9"); assert s.drop_first("Run_Log", 3, "T2") == 0 and all(x[0] == "GET" for x in s.sent)
    s = Sheet("T2"); assert s.drop_first("Run_Log", 0, "T2") == 0 and s.sent == []
