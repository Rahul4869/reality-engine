"""Tests for atomic cut_top tab archival (year_two_b, base 8065bfa8)."""
from __future__ import annotations
import csv, datetime as dt, io, os, zipfile
import pytest
from whatifs import caretaker as CTK, core, publish as PUB
from whatifs.org import audit as AUD


def _fresh_store(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("WI_FAKE", "1")
    monkeypatch.setenv("WI_WORK", str(work))
    monkeypatch.setattr(core, "FAKE", True)
    monkeypatch.setattr(PUB, "FAKE", True)
    monkeypatch.setattr(CTK, "FAKE", True)
    st = core.LocalStore(str(work / "local_sheet.json"))
    st.ensure_tabs()
    monkeypatch.setattr(core, "_store", st)
    core._base["v"] = None
    core._cost_buf.clear()
    core._session.clear()
    return st


def _fake_sheet_store(tab, header, data_rows, fail_batch=False):
    """Minimal SheetStore backed by an in-memory 2D grid capturing API calls."""
    st = core.SheetStore("SHEET123")
    grid = [list(header)] + [list(r) for r in data_rows]
    calls = []

    def fake_req(method, url, **kw):
        calls.append((method, url, kw.get("json")))
        if method == "GET" and "fields=sheets.properties" in url:
            return {"sheets": [{"properties": {"sheetId": 77, "title": tab}}]}
        if method == "GET" and f"/values/{tab}" in url:
            return {"values": [list(r) for r in grid]}
        if method == "POST" and url.endswith(":batchUpdate"):
            if fail_batch:
                raise RuntimeError("Sheets 503: transient failure")
            body = kw.get("json") or {}
            # Apply atomically on a copy first
            nxt = [list(r) for r in grid]
            for req in body.get("requests", []):
                if "updateCells" in req:
                    u = req["updateCells"]
                    r0 = u["range"]["startRowIndex"]
                    c0 = u["range"]["startColumnIndex"]
                    for i, row_data in enumerate(u["rows"]):
                        vals = [cell["userEnteredValue"]["stringValue"] for cell in row_data["values"]]
                        while len(nxt) <= r0 + i:
                            nxt.append([])
                        row = nxt[r0 + i]
                        if len(row) < c0 + len(vals):
                            row.extend([""] * (c0 + len(vals) - len(row)))
                        for j, v in enumerate(vals):
                            row[c0 + j] = v
                elif "deleteDimension" in req:
                    d = req["deleteDimension"]["range"]
                    assert d["dimension"] == "ROWS"
                    del nxt[d["startIndex"]:d["endIndex"]]
            grid[:] = nxt
            return {}
        raise AssertionError(f"Unexpected Sheets API call: {method} {url}")

    st._req = fake_req
    return st, grid, calls


def test_sheet_store_cut_top_atomic_and_raises(tmp_path, monkeypatch):
    st_local = _fresh_store(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        st_local.cut_top("Run_Log", 1, [{"ts": "a"}, {"ts": "b"}])

    hdr = list(core.TABS["Run_Log"])
    rows = [[f"2026-01-01T00:00:{i:02d}Z", "tick", "", "INFO", f"m{i}"] for i in range(6)]
    st, grid, calls = _fake_sheet_store("Run_Log", hdr, rows)
    with pytest.raises(ValueError):
        st.cut_top("Run_Log", 1, [{"ts": "x"}, {"ts": "y"}])

    summary = [{"ts": "2026-01-01T00:00:00Z", "job": "arch", "episode_id": "", "level": "INFO", "message": "sum"}]
    st.cut_top("Run_Log", 4, summary)

    batch_calls = [(m, u, b) for m, u, b in calls if m == "POST" and u.endswith(":batchUpdate")]
    assert len(batch_calls) == 1
    assert not any(":clear" in u or m == "PUT" for m, u, _ in calls)
    reqs = batch_calls[0][2]["requests"]
    assert len(reqs) == 2
    assert "updateCells" in reqs[0] and "deleteDimension" in reqs[1]
    u = reqs[0]["updateCells"]
    assert u["range"] == {"sheetId": 77, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": len(hdr)}
    assert u["fields"] == "userEnteredValue"
    assert [c["userEnteredValue"]["stringValue"] for c in u["rows"][0]["values"]] == ["2026-01-01T00:00:00Z", "arch", "", "INFO", "sum"]
    assert reqs[1]["deleteDimension"]["range"] == {"sheetId": 77, "dimension": "ROWS", "startIndex": 2, "endIndex": 5}
    # Header + 1 summary + 2 untouched trailing rows
    assert len(grid) == 4
    assert grid[2][4] == "m4" and grid[3][4] == "m5"

    # When batchUpdate raises, the tab stays completely whole
    st_fail, grid_fail, _ = _fake_sheet_store("Run_Log", hdr, rows, fail_batch=True)
    snap = [list(r) for r in grid_fail]
    with pytest.raises(RuntimeError):
        st_fail.cut_top("Run_Log", 4, summary)
    assert grid_fail == snap


def test_archive_failed_upload_and_readback_mismatch_cut_nothing(tmp_path, monkeypatch):
    st = _fresh_store(tmp_path, monkeypatch)
    now = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    old_rows = [{"ts": "2026-01-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"r{i}"} for i in range(520)]
    new_rows = [{"ts": "2026-07-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"n{i}"} for i in range(5)]
    st.append("Run_Log", old_rows + new_rows)

    # 1. Failed upload
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("upload boom")))
    CTK.archive_tabs(now=now)
    assert len(st.rows("Run_Log")) == 525

    # 2. Read-back checksum mismatch
    real_upload = PUB.drive_upload
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False, parent=None: ("fid_bad_sha", "u"))
    def bad_sha_download(fid, path):
        open(path, "wb").write(b"corrupted-bytes")
        return path
    monkeypatch.setattr(PUB, "drive_download", bad_sha_download)
    CTK.archive_tabs(now=now)
    assert len(st.rows("Run_Log")) == 525

    # 3. Read-back count mismatch (valid zip, wrong row count)
    def bad_count_download(fid, path):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            s = io.StringIO()
            w = csv.DictWriter(s, fieldnames=list(core.TABS["Run_Log"]))
            w.writeheader()
            w.writerow(old_rows[0])
            z.writestr("Run_Log.csv", s.getvalue())
        open(path, "wb").write(buf.getvalue())
        return path
    monkeypatch.setattr(PUB, "drive_download", bad_count_download)
    CTK.archive_tabs(now=now)
    assert len(st.rows("Run_Log")) == 525
    monkeypatch.setattr(PUB, "drive_upload", real_upload)


def test_archive_row_changed_between_archive_and_cut_warns_and_cuts_nothing(tmp_path, monkeypatch):
    st = _fresh_store(tmp_path, monkeypatch)
    now = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    old_rows = [{"ts": "2026-01-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"r{i}"} for i in range(520)]
    new_rows = [{"ts": "2026-07-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"n{i}"} for i in range(5)]
    st.append("Run_Log", old_rows + new_rows)

    real_dl = PUB.drive_download
    warns = []
    orig_log = CTK.log
    def cap_log(msg, level="INFO", *a, **kw):
        if level == "WARN":
            warns.append(msg)
        return orig_log(msg, level, *a, **kw)
    monkeypatch.setattr(CTK, "log", cap_log)

    def mutate_during_dl(fid, path):
        out = real_dl(fid, path)
        st.d["Run_Log"][10]["message"] = "CHANGED_IN_FLIGHT"
        st.save()
        return out
    monkeypatch.setattr(PUB, "drive_download", mutate_during_dl)

    CTK.archive_tabs(now=now)
    assert len([r for r in st.rows("Run_Log") if r["message"].startswith(("r", "n", "CHANGED"))]) == 525
    assert any(r["message"] == "CHANGED_IN_FLIGHT" for r in st.rows("Run_Log"))
    assert len(warns) == 1


def test_archive_append_between_archive_and_cut_survives(tmp_path, monkeypatch):
    st = _fresh_store(tmp_path, monkeypatch)
    now = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    old_rows = [
        {"ts": f"2026-01-{(i % 28) + 1:02d}T10:00:00Z", "episode_id": f"E{i}", "item": "voice",
         "provider": "elevenlabs", "units": 1, "inr": "10.00", "usd": "0.085470", "cid": f"c_{i}"}
        for i in range(220)
    ]
    new_rows = [
        {"ts": "2026-07-10T10:00:00Z", "episode_id": "E_NEW", "item": "voice",
         "provider": "elevenlabs", "units": 1, "inr": "25.00", "usd": "0.213675", "cid": "c_new"}
    ]
    st.append("Cost_Log", old_rows + new_rows)

    real_dl = PUB.drive_download
    appended = [False]
    def append_during_dl(fid, path):
        out = real_dl(fid, path)
        if not appended[0]:
            appended[0] = True
            st.append("Cost_Log", [{
                "ts": "2026-07-15T12:00:01Z", "episode_id": "E_LIVE", "item": "script",
                "provider": "anthropic", "units": 1, "inr": "42.50", "usd": "0.363248", "cid": "live_append_1",
            }])
        return out
    monkeypatch.setattr(PUB, "drive_download", append_during_dl)

    CTK.archive_tabs(now=now)
    after = st.rows("Cost_Log")
    cids = [r["cid"] for r in after]
    assert "live_append_1" in cids
    assert "c_new" in cids
    # 1 summary row for (2026-01, elevenlabs, voice) + c_new + live_append_1
    assert len(after) == 3
    # Archive must NOT write into Backups tab
    assert st.rows("Backups") == []


def test_archive_leading_block_and_thresholds(tmp_path, monkeypatch):
    st = _fresh_store(tmp_path, monkeypatch)
    now = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)

    # Below threshold: 499 Run_Log, 199 Orders_Out, 199 Cost_Log -> nothing uploaded or cut
    st.append("Run_Log", [{"ts": "2026-01-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"r{i}"} for i in range(499)])
    st.append("Orders_Out", [{"cid": f"o{i}", "ts": "2026-01-10T00:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs", "inr": "10", "number": "", "state": "back", "job": "j"} for i in range(199)])
    st.append("Cost_Log", [{"ts": "2026-01-10T00:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs", "units": 1, "inr": "10.00", "usd": "0.085470", "cid": f"k{i}"} for i in range(199)])
    uploads = []
    real_up = PUB.drive_upload
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **kw: (uploads.append(a[1]), real_up(*a, **kw))[1])
    CTK.archive_tabs(now=now)
    assert uploads == []
    assert len(st.rows("Run_Log")) == 499
    assert len(st.rows("Orders_Out")) == 199
    assert len(st.rows("Cost_Log")) == 199

    # Leading block stops at first open Orders_Out row; old rows after it stay
    st.d["Orders_Out"] = []
    st.append("Orders_Out",
        [{"cid": f"old_{i}", "ts": "2026-01-10T00:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs", "inr": "10", "number": "", "state": "back", "job": "j"} for i in range(205)]
        + [{"cid": "open_blocker", "ts": "2026-01-11T00:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs", "inr": "10", "number": "", "state": "out", "job": "j"}]
        + [{"cid": f"after_{i}", "ts": "2026-01-12T00:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs", "inr": "10", "number": "", "state": "back", "job": "j"} for i in range(50)]
    )
    # Leading block stops at first unreadable Run_Log ts; old rows after it stay
    st.d["Run_Log"] = []
    st.append("Run_Log",
        [{"ts": "2026-01-10T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"lead_{i}"} for i in range(505)]
        + [{"ts": "not-a-date", "job": "tick", "episode_id": "", "level": "INFO", "message": "bad_ts"}]
        + [{"ts": "2026-01-12T00:00:00Z", "job": "tick", "episode_id": "", "level": "INFO", "message": f"tail_{i}"} for i in range(50)]
    )
    CTK.archive_tabs(now=now)
    oo = st.rows("Orders_Out")
    assert len(oo) == 51 and oo[0]["cid"] == "open_blocker" and oo[-1]["cid"] == "after_49"
    rl = [r for r in st.rows("Run_Log") if r["message"] == "bad_ts" or r["message"].startswith(("lead_", "tail_"))]
    assert len(rl) == 51 and rl[0]["message"] == "bad_ts" and rl[-1]["message"] == "tail_49"


def test_archive_batch_update_raises_keeps_tab_whole(tmp_path, monkeypatch):
    _fresh_store(tmp_path, monkeypatch)
    now = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    hdr = list(core.TABS["Run_Log"])
    data = (
        [["2026-01-10T00:00:00Z", "tick", "", "INFO", f"r{i}"] for i in range(520)]
        + [["2026-07-10T00:00:00Z", "tick", "", "INFO", f"n{i}"] for i in range(5)]
    )
    st_sheet, grid, _ = _fake_sheet_store("Run_Log", hdr, data, fail_batch=True)
    # Also serve empty Cost_Log / Orders_Out for archive_tabs loop
    orig_req = st_sheet._req
    def multi_req(method, url, **kw):
        if method == "GET" and ("/values/Cost_Log" in url or "/values/Orders_Out" in url):
            t = "Cost_Log" if "Cost_Log" in url else "Orders_Out"
            return {"values": [list(core.TABS[t])]}
        return orig_req(method, url, **kw)
    st_sheet._req = multi_req
    monkeypatch.setattr(core, "_store", st_sheet)
    monkeypatch.setattr(CTK, "log", lambda *a, **kw: None)

    snap = [list(r) for r in grid]
    CTK.archive_tabs(now=now)
    assert grid == snap


def test_cost_log_money_exactness_and_second_yearly_cut(tmp_path, monkeypatch):
    st = _fresh_store(tmp_path, monkeypatch)
    now1 = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(core, "now_utc", lambda: now1)

    rows = []
    # Duplicate cid pair (same cid twice; only first counts)
    rows.append({"ts": "2026-01-02T08:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs",
                 "units": 1, "inr": "12.34", "usd": "0.105470", "cid": "dup_cid_1"})
    rows.append({"ts": "2026-01-03T08:00:00Z", "episode_id": "E1", "item": "voice", "provider": "elevenlabs",
                 "units": 1, "inr": "12.34", "usd": "0.105470", "cid": "dup_cid_1"})
    # Row that will be restated in place before Cut 1
    rows.append({"ts": "2026-01-04T09:30:00Z", "episode_id": "E2", "item": "script", "provider": "anthropic",
                 "units": 1, "inr": "100.00", "usd": "0.854701", "cid": "restate_cid_1"})
    # Row with empty usd (booked_rate fallback)
    rows.append({"ts": "2026-01-05T10:00:00Z", "episode_id": "E3", "item": "image", "provider": "fal",
                 "units": 1, "inr": "58.50", "usd": "", "cid": "no_usd_1"})
    # 216 more old rows across 2026-01..2026-03
    provs = [("anthropic", "script"), ("elevenlabs", "voice"), ("fal", "image")]
    for i in range(216):
        p, it = provs[i % 3]
        mo = (i % 3) + 1
        day = (i % 27) + 1
        inr = f"{(i % 7) + 1.13:.2f}"
        usd = f"{float(inr) / 117.0:.6f}"
        rows.append({"ts": f"2026-{mo:02d}-{day:02d}T12:00:00Z", "episode_id": f"E{i}", "item": it,
                     "provider": p, "units": 1, "inr": inr, "usd": usd, "cid": f"y1_{i}"})
    # Unreadable sum row: MUST end the leading block!
    rows.append({"ts": "2026-03-28T12:00:00Z", "episode_id": "E_BAD", "item": "script", "provider": "anthropic",
                 "units": 1, "inr": "not-a-number", "usd": "", "cid": "bad_sum_1"})
    # 230 rows from 2026-05..2026-06 (kept in Cut 1, archived in Cut 2 a year later)
    for i in range(230):
        p, it = provs[i % 3]
        mo = 5 if i < 115 else 6
        day = (i % 27) + 1
        inr = f"{(i % 5) + 2.27:.2f}"
        usd = f"{float(inr) / 117.0:.6f}"
        rows.append({"ts": f"2026-{mo:02d}-{day:02d}T14:00:00Z", "episode_id": f"M{i}", "item": it,
                     "provider": p, "units": 1, "inr": inr, "usd": usd, "cid": f"y2_{i}"})
    # Current month (2026-07) rows
    for i in range(5):
        rows.append({"ts": f"2026-07-0{i + 1}T10:00:00Z", "episode_id": f"C{i}", "item": "script",
                     "provider": "anthropic", "units": 1, "inr": "33.33", "usd": "0.284872", "cid": f"cur_{i}"})
    st.append("Cost_Log", rows)

    # Restate one old row in place before Cut 1
    assert core.cost_restate("restate_cid_1", 0.50, basis="restated")

    def snap(now):
        core.refresh_spend()
        b = core._spend_base()
        first = {}
        for r in st.rows("Cost_Log"):
            p = r.get("provider", "")
            ts = str(r.get("ts") or "")
            if p and ts:
                first[p] = min(first[p], ts) if p in first else ts
        aud = AUD.facts(now, st)["Cost_Log"]
        return (
            {k: round(v, 2) for k, v in b["life"].items()},
            dict(b["usd"]),
            {k: round(v, 2) for k, v in b["month"].items()},
            first,
            aud,
        )

    life0, usd0, mon0, first0, aud0 = snap(now1)

    # CUT 1
    CTK.archive_tabs(now=now1)
    # Unreadable row must still be present right after the archive summary rows
    after1 = st.rows("Cost_Log")
    assert any(r["cid"] == "bad_sum_1" for r in after1)
    assert any(r.get("basis") == "archive" for r in after1)
    assert len(after1) < len(rows)

    life1, usd1, mon1, first1, aud1 = snap(now1)
    assert life1 == life0
    assert mon1 == mon0
    assert first1 == first0
    assert aud1 == aud0
    for p in set(usd0) | set(usd1):
        assert abs(usd1.get(p, 0.0) - usd0.get(p, 0.0)) < 1e-6

    # Fix the unreadable row so Cut 2 can advance over existing summary rows + 2026-05..07
    st.update("Cost_Log", "cid", "bad_sum_1", {"inr": "0.00", "usd": "0"})
    now2 = dt.datetime(2027, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(core, "now_utc", lambda: now2)
    st.append("Cost_Log", [{
        "ts": "2027-07-10T10:00:00Z", "episode_id": "N2027", "item": "script",
        "provider": "anthropic", "units": 1, "inr": "99.99", "usd": "0.854615", "cid": "cur_2027",
    }])

    life2_pre, usd2_pre, mon2_pre, first2_pre, aud2_pre = snap(now2)
    count_pre2 = len(st.rows("Cost_Log"))

    # CUT 2: second yearly cut over existing archive summary rows
    CTK.archive_tabs(now=now2)
    after2 = st.rows("Cost_Log")
    assert len(after2) < count_pre2
    assert any(r["cid"] == "cur_2027" for r in after2)

    life2, usd2, mon2, first2, aud2 = snap(now2)
    assert life2 == life2_pre
    assert mon2 == mon2_pre
    assert first2 == first2_pre
    assert aud2 == aud2_pre
    for p in set(usd2_pre) | set(usd2):
        assert abs(usd2.get(p, 0.0) - usd2_pre.get(p, 0.0)) < 1e-6


def test_the_cut_is_never_asked_for_twice(monkeypatch):
    """A 503 may hide a cut that was done: asked again it would take newer rows. Every other write is still repeated."""
    st = core.SheetStore("SHEET123"); asked = []
    class R:
        status_code, text = 503, "busy"
    monkeypatch.setattr(core.requests, "request", lambda m, u, **kw: asked.append((m, u)) or R()); monkeypatch.setattr(core.time, "sleep", lambda s: None)
    monkeypatch.setattr(core, "gheaders", lambda: {}); monkeypatch.setattr(core, "gmain_headers", lambda: {})
    with pytest.raises(RuntimeError, match="not asked twice"): st._req("POST", st.API + st.id + ":batchUpdate", once=True, json={})
    assert len(asked) == 1
    with pytest.raises(RuntimeError): st._req("POST", st.API + st.id + ":batchUpdate", json={})
    assert len(asked) == 6
