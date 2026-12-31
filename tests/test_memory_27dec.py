"""Memory for years (27 Dec 2026): the Sheet archive cuts old leading rows of the tabs whose readers look back only so far
(Cache_Stats: this month, org/finance.py savings; Scoreboard: the newest reading and one at least 28 days older,
scoreboard.py sub_pace; Org_Audit: this month, org/registry.py spent; Jury_Log and Brain_Log: written and read by no
production code; Backups: only rows already marked deleted), and a lost or damaged tab can be brought back from the
newest good weekly backup (dry run first, an explicit word to write, a tab with any rows refused unless --over-living
names it twice - never for the sent/spent tabs - and the damaged copy kept first).
Offline, Rs 0."""
import csv, datetime as dt, io, sys, zipfile
import pytest
from whatifs import caretaker as CTK, core, publish as PUB

NOW = dt.datetime(2026, 7, 15, 12, 0, tzinfo=dt.timezone.utc)
OLD = "2026-01-10T00:00:00Z"
NEW = "2026-07-10T00:00:00Z"


def _fresh(tmp_path, monkeypatch):
    work = tmp_path / "work"; work.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("WI_FAKE", "1"); monkeypatch.setenv("WI_WORK", str(work))
    monkeypatch.setattr(core, "FAKE", True); monkeypatch.setattr(PUB, "FAKE", True); monkeypatch.setattr(CTK, "FAKE", True)
    st = core.LocalStore(str(work / "local_sheet.json")); st.ensure_tabs()
    monkeypatch.setattr(core, "_store", st); core._base["v"] = None; core._cost_buf.clear(); core._session.clear()
    held = {}
    def up(path, name, public=False, parent=None): held["f_" + name] = open(path, "rb").read(); return "f_" + name, "url"
    def down(fid, path): open(path, "wb").write(held[fid]); return path
    monkeypatch.setattr(CTK, "FAKE", False); monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", down)
    return st, held


def _zip_rows(held, tab):
    fid = next(k for k in held if k.endswith(f"archive_{tab}_") is False and f"archive_{tab}_" in k)
    with zipfile.ZipFile(io.BytesIO(held[fid])) as z:
        return list(csv.DictReader(io.StringIO(z.read(f"{tab}.csv").decode("utf-8"), newline="")))


def test_cache_stats_old_rows_archived_and_this_months_saving_unchanged(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    from whatifs.org import finance as FIN
    st.append("Cache_Stats", [{"updated": OLD, "episode_id": "E1", "job": "produce", "run_id": f"r{i}", "usd_saved": "100"} for i in range(210)])
    st.append("Cache_Stats", [{"updated": NEW, "episode_id": "E2", "job": "learn", "run_id": f"n{i}", "usd_saved": "2"} for i in range(5)])
    before = FIN.savings(NOW)["cache"]
    CTK.archive_tabs(now=NOW)
    rows = st.rows("Cache_Stats")
    assert len(rows) == 5 and all(r["episode_id"] == "E2" for r in rows)
    assert FIN.savings(NOW)["cache"] == before and before > 0
    assert len(_zip_rows(held, "Cache_Stats")) == 210


def test_scoreboard_old_rows_archived_and_subscriber_pace_unchanged(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    from whatifs import scoreboard as SB
    day = dt.date(2026, 1, 1); rows = []
    while day <= dt.date(2026, 7, 15):
        rows.append({"date": day.isoformat(), "subs": str(1000 + 2 * len(rows)), "hours": "10", "shorts_90": "100"})
        day += dt.timedelta(days=1)
    st.append("Scoreboard", rows)
    before = SB.sub_pace(SB._rows())
    CTK.archive_tabs(now=NOW)
    after_rows = st.rows("Scoreboard")
    assert after_rows[0]["date"] > "2026-04-01" and after_rows[-1]["date"] == "2026-07-15"
    assert SB.sub_pace(SB._rows()) == before and before is not None
    assert len(_zip_rows(held, "Scoreboard")) >= 100


def test_org_audit_old_rows_archived_and_this_months_spend_unchanged(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    from whatifs.org import registry as REG
    st.append("Org_Audit", [{"ts": OLD, "dept": "D2", "budget": "org", "cost_inr": "50", "kind": "run"} for _ in range(210)])
    st.append("Org_Audit", [{"ts": NEW, "dept": "D2", "budget": "org", "cost_inr": "7", "kind": "run"} for _ in range(3)])
    assert REG.spent("D2", st, NOW) == 21.0
    CTK.archive_tabs(now=NOW)
    assert len(st.rows("Org_Audit")) == 3 and REG.spent("D2", st, NOW) == 21.0
    assert len(_zip_rows(held, "Org_Audit")) == 210


def test_jury_and_brain_log_old_rows_archived(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    st.append("Jury_Log", [{"ts": OLD, "episode_id": "E1", "stage": "drafts", "judge": "g", "order": "0", "ranking": "[0, 1]", "n": "2"} for _ in range(110)])
    st.append("Jury_Log", [{"ts": NEW, "episode_id": "E2", "stage": "drafts", "judge": "g", "order": "0", "ranking": "[1, 0]", "n": "2"} for _ in range(4)])
    st.append("Brain_Log", [{"ts": OLD, "event": "status", "technique_id": "t1", "from": "testing", "to": "proven", "evidence": "p"} for _ in range(30)])
    st.append("Brain_Log", [{"ts": NEW, "event": "status", "technique_id": "t2", "from": "testing", "to": "promising", "evidence": "p"} for _ in range(2)])
    CTK.archive_tabs(now=NOW)
    assert [r["episode_id"] for r in st.rows("Jury_Log")] == ["E2"] * 4
    assert [r["technique_id"] for r in st.rows("Brain_Log")] == ["t2"] * 2
    assert len(_zip_rows(held, "Jury_Log")) == 110 and len(_zip_rows(held, "Brain_Log")) == 30


def test_backups_only_deleted_leading_rows_are_cut(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    st.append("Backups", [{"ts": OLD, "name": f"old{i}.zip", "file": "deleted", "counts": "{}"} for i in range(12)])
    st.append("Backups", [{"ts": "2026-06-01T00:00:00Z", "name": "live.zip", "file": "f_live", "counts": "{}"}])
    st.append("Backups", [{"ts": "2026-06-08T00:00:00Z", "name": "late_deleted.zip", "file": "deleted", "counts": "{}"}])
    CTK.archive_tabs(now=NOW)
    rows = st.rows("Backups")
    assert [r["name"] for r in rows] == ["live.zip", "late_deleted.zip"]
    assert len(_zip_rows(held, "Backups")) == 12


def test_a_tab_changed_between_reading_and_cutting_is_not_cut(tmp_path, monkeypatch):
    st, held = _fresh(tmp_path, monkeypatch)
    st.append("Jury_Log", [{"ts": OLD, "episode_id": "E1", "stage": "drafts", "judge": "g", "order": "0", "ranking": f"[{i}]", "n": "1"} for i in range(110)])
    real_down = PUB.drive_download
    def mutate(fid, path):
        out = real_down(fid, path)
        st.d["Jury_Log"][10]["ranking"] = "CHANGED_IN_FLIGHT"; st.save(); return out
    monkeypatch.setattr(PUB, "drive_download", mutate)
    CTK.archive_tabs(now=NOW)
    rows = st.rows("Jury_Log")
    assert len(rows) == 110 and rows[10]["ranking"] == "CHANGED_IN_FLIGHT"


# ------------------------------------------------------------------ restore from the newest good backup

def T(month, day): return dt.datetime(2027, month, day, 9, tzinfo=dt.timezone.utc)


@pytest.fixture
def drive(setting, monkeypatch, tmp_path):
    monkeypatch.setenv("WI_WORK", str(tmp_path / "work")); setting("SHEET_BACKUP_ON", "TRUE"); setting("BACKUP_PROVEN", "")
    st = core.store(); st.replace("Backups", [])
    st.append("Specials", [{"kind": "short", "id": "S1", "title": "First", "script": "line one"}, {"kind": "short", "id": "S2", "title": "Second"}])
    st.append("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "keep it short", "evidence": "test", "applies_to": "writer"}])
    held = {}
    def up(path, name, public=False, parent=None): held["f_" + name] = open(path, "rb").read(); return "f_" + name, "url"
    def down(fid, path): open(path, "wb").write(held[fid]); return path
    monkeypatch.setattr(CTK, "FAKE", False); monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", down)
    CTK.backup(T(2, 7))
    return held


def _norm(tab, rows): return [{c: str(r.get(c, "")) for c in core.TABS[tab]} for r in rows]


def test_restore_dry_run_changes_nothing_and_needs_the_word(drive):
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED", "evidence": "gone", "applies_to": "writer"}])
    n_files = len(drive)
    plan = CTK.restore(tab="Lessons", now=T(2, 8))
    assert plan["mode"] == "dry run" and "Lessons" in " ".join(plan["lines"])
    assert st.rows("Lessons")[0]["lesson"] == "DAMAGED" and len(drive) == n_files
    refused = CTK.restore(tab="Lessons", word="yes please", now=T(2, 8))
    assert refused["mode"] == "refused" and st.rows("Lessons")[0]["lesson"] == "DAMAGED" and len(drive) == n_files
    alive = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=T(2, 8))
    assert alive["tabs"]["Lessons"]["action"] == "refused: this tab is alive (1 rows)" and st.rows("Lessons")[0]["lesson"] == "DAMAGED"
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, over_living=("Lessons", "Lessons"), now=T(2, 8))
    assert done["mode"] == "written" and done["ok"]
    assert [r["lesson"] for r in st.rows("Lessons")] == ["keep it short"]


def test_restore_keeps_the_damaged_tab_in_drive(drive):
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED ROW", "evidence": "only copy", "applies_to": "writer"}])
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, over_living=("Lessons", "Lessons"), now=T(2, 8))
    assert done["kept"] and "f_" + done["kept"] in drive
    with zipfile.ZipFile(io.BytesIO(drive["f_" + done["kept"]])) as z:
        kept = list(csv.DictReader(io.StringIO(z.read("Lessons.csv").decode("utf-8"), newline="")))
    assert [r["lesson"] for r in kept] == ["DAMAGED ROW"]


def test_restore_refuses_a_tab_with_any_rows(drive):
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": f"row {i}", "evidence": "x", "applies_to": "writer"} for i in range(3)])
    before = st.rows("Lessons"); n_files = len(drive)
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=T(2, 8))
    assert not done["ok"] and done["tabs"]["Lessons"]["action"] == "refused: this tab is alive (3 rows)"
    assert st.rows("Lessons") == before and len(drive) == n_files


def test_restore_all_tabs_leaves_the_backups_tab_and_unbacked_tabs_alone(drive):
    st = core.store(); backups_before = st.rows("Backups")
    st.replace("Specials", [{"kind": "short", "id": "S1", "title": "DAMAGED", "script": "x"}])
    st.replace("Lessons", [])
    st.append("WA_Chat", [{"ts": "2027-02-08T00:00:00Z", "msg_id": "m1", "who": "owner", "text": "keep me"}])
    done = CTK.restore(word=CTK.RESTORE_WORD, now=T(2, 8))
    assert done["mode"] == "written" and not done["ok"]      # Specials has rows and is a never tab: it stays damaged, the empty Lessons is restored
    assert [r["title"] for r in st.rows("Specials")] == ["DAMAGED"]
    assert [r["lesson"] for r in st.rows("Lessons")] == ["keep it short"]
    assert st.rows("Backups") == backups_before
    assert [r["text"] for r in st.rows("WA_Chat")] == ["keep me"]


def test_restore_uses_the_newest_good_backup_not_a_corrupt_newest(drive):
    st = core.store()
    fid_new = st.rows("Backups")[-1]["file"]
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED", "evidence": "x", "applies_to": "writer"}])
    CTK.backup(T(2, 14))
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED AGAIN", "evidence": "y", "applies_to": "writer"}])
    fid_newest = st.rows("Backups")[-1]["file"]; drive[fid_newest] = drive[fid_newest][:len(drive[fid_newest]) // 2]
    assert fid_new != fid_newest
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, over_living=("Lessons", "Lessons"), now=T(2, 15))
    assert done["ok"] and [r["lesson"] for r in st.rows("Lessons")] == ["keep it short"]


def test_cli_restore_dry_run_then_the_word(drive, monkeypatch, capsys):
    from whatifs import cli
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED", "evidence": "x", "applies_to": "writer"}])
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "restore", "Lessons"])
    cli.main(); said = capsys.readouterr().out
    assert "dry run" in said.lower() and st.rows("Lessons")[0]["lesson"] == "DAMAGED"
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "restore", "Lessons", "--write", "RESTORE", "--over-living", "Lessons", "Lessons"])
    cli.main(); said = capsys.readouterr().out
    assert "written" in said.lower() and [r["lesson"] for r in st.rows("Lessons")] == ["keep it short"]
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "restore", "Lessons", "--write", "wrong"])
    with pytest.raises(SystemExit):
        cli.main()
