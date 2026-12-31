"""The open rows, row 17 (23 Dec 2026): once a month the newest weekly backup is read back from Drive, rebuilt into an empty store and counted; a difference = one card. Rs 0. Offline."""
import datetime as dt, inspect, io, json, os, zipfile
import pytest

from whatifs import caretaker as CT, core, manage as MG, publish as PUB

def T(month, day): return dt.datetime(2027, month, day, 9, tzinfo=dt.timezone.utc)
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "backup_bad"]


@pytest.fixture
def drive(setting, monkeypatch, tmp_path):
    """The real roads with a Drive of our own: what is uploaded is what comes back."""
    monkeypatch.setenv("WI_WORK", str(tmp_path / "work")); setting("SHEET_BACKUP_ON", "TRUE"); setting("BACKUP_PROVEN", ""); st = core.store(); st.replace("Backups", []); held = {}
    st.append("Specials", [{"kind": "short", "id": "S1", "title": 'He said "go", twice', "script": "line one\nline two, with a comma"}, {"kind": "short", "id": "S2", "title": "\u20b9 1,000"}])
    def up(path, name, public=False, parent=None): held["f_" + name] = open(path, "rb").read(); return "f_" + name, "url"
    def down(fid, path): open(path, "wb").write(held[fid]); return path
    monkeypatch.setattr(CT, "FAKE", False); monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", down); return held


def test_a_whole_backup_is_rebuilt_counted_and_says_nothing(drive):
    CT.backup(T(2, 7)); got = CT.backup_proof(T(2, 7)); assert got and not cards() and core.S("BACKUP_PROVEN").startswith("2027-02|")
    fid = core.store().rows("Backups")[-1]["file"]; p = os.path.join(os.environ["WI_WORK"], "z.zip"); open(p, "wb").write(drive[fid]); st = core.LocalStore(os.path.join(os.environ["WI_WORK"], "again.json")); CT.rebuild(p, st)
    assert [r["script"] for r in st.rows("Specials") if r["id"] == "S1"] == ["line one\nline two, with a comma"] and [r["title"] for r in st.rows("Specials") if r["id"] == "S2"] == ["\u20b9 1,000"]


def test_the_real_store_is_never_written_by_the_proof(drive):
    CT.backup(T(2, 7)); n = len(core.store().rows("Specials")); CT.backup_proof(T(2, 7)); assert len(core.store().rows("Specials")) == n


@pytest.mark.parametrize("how", ["a row is missing", "a tab is missing", "cut off", "not on Drive"])
def test_a_difference_is_one_card_and_it_leaves_when_the_next_one_is_whole(drive, how):
    CT.backup(T(2, 7)); fid = core.store().rows("Backups")[-1]["file"]
    if how == "cut off": drive[fid] = drive[fid][:len(drive[fid]) // 2]
    elif how == "not on Drive": del drive[fid]
    else:
        z = zipfile.ZipFile(io.BytesIO(drive[fid])); b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as w:
            for n in z.namelist():
                s = z.read(n).decode()
                if n == "Specials.csv":
                    if how == "a tab is missing": continue
                    s = s[:s.rindex("short,S2") if "short,S2" in s else s.rstrip("\r\n").rindex("\n") + 1]
                w.writestr(n, s)
        drive[fid] = b.getvalue()
    CT.backup_proof(T(2, 7)); CT.backup_proof(T(2, 7)); (c,) = cards(); assert "copy" in c["text"] and c["status"] == "OPEN"
    if how.startswith("a "): assert "Specials" in c["text"]
    CT.backup(T(2, 14)); CT.backup_proof(T(2, 14)); assert cards()[0]["status"] == "ANSWERED"


def test_once_a_month_and_only_a_backup_whose_count_is_on_record(drive, monkeypatch):
    n = []; monkeypatch.setattr(CT, "rebuild", lambda p, st: n.append(1) or {}); core.store().append("Backups", [{"ts": "2027-01-31T00:00:00Z", "name": "old.zip", "file": "f_old"}]); assert CT.backup_proof(T(2, 7)) == "" and not n and not cards()


def test_the_weekly_step_asks_it_after_the_backup():
    s = inspect.getsource(MG.learn); assert s.index("CTK.backup()") < s.index("CTK.backup_proof()")
