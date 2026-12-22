"""Mend 4 of 5 before the Resume (desk, 22 Dec 2026; point 8 of the read of pull request 56): GitHub's log of a run is public while the repository is, and it
showed the Drive ids of his private films. No keys, no network."""
import json, sys
import pytest
from whatifs import cli, core, publish as PUB, release as REL

FID = "1AbCdEfGhIjKlMnOpQrStUvWxYz_-0123"          # the shape of a Drive id; no file of anyone's
COV = "1ZyXwVuTsRqPoNmLkJiHgFeDcBa_-9876"


@pytest.mark.parametrize("said", [f"403 Client Error: Forbidden for url: https://www.googleapis.com/drive/v3/files/{FID}?alt=media",
                                  f"404 for url: https://www.googleapis.com/drive/v3/files/{FID}/permissions", f"unknown body reference 'drive:{FID}'",
                                  f"Drive has no file {FID}", f"Drive: the public link of {FID} was not opened (403)"])
def test_scrub_takes_a_drive_id_out_of_a_message(said):
    out = core.scrub(said); assert FID not in out and "***" in out, out                                # RED
    assert core.scrub(out) == out and out.split("***")[0] == said.split(FID)[0], out                   # what the message says stays


def test_scrub_leaves_everything_else_as_it_was():
    for t in ("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable", "https://drive.google.com/file/d/" + FID + "/view", "drive:palace/D4_canon.md",
              "his Drive: the folder is full", "Short SH202612221200: made", ""): assert core.scrub(t) == t      # his own Watch link (cards, the dashboard) is no log line and keeps working


def test_a_shorts_job_and_a_reels_job_print_no_address_of_his_files(monkeypatch, capsys):
    from whatifs import judgejob as JJ, shorts2 as SH, specials as SP
    from whatifs.org import runner as ORG
    rec = {"id": "SHFM41", "ok": True, "status": "AWAITING_APPROVAL", "file": f"drive:{FID}", "cover": f"drive:{COV}", "path": "/w/SHFM41.mp4"}
    monkeypatch.setattr(SH, "run", lambda **k: dict(rec)); monkeypatch.setattr(JJ, "here", lambda *a: {}); monkeypatch.setattr(SP, "run", lambda **k: dict(rec, id="SPFM42"))
    monkeypatch.setattr(ORG, "work", lambda dept, trigger, ep, act, **k: act({}))
    for argv, sid in ((["cli", "special", "--kind", "short"], "SHFM41"), (["cli", "special", "--kind", "special"], "SPFM42")):
        monkeypatch.setattr(sys, "argv", argv); cli.main(); out = capsys.readouterr().out
        assert sid in out and "AWAITING_APPROVAL" in out, out                                          # the result is still said
        assert FID not in out and COV not in out and ".mp4" not in out, out                            # RED: both ids


def test_the_style_board_job_prints_no_address_of_his_file(monkeypatch, setting, capsys):
    from whatifs import sheets as SHE
    setting("STYLE_SAMPLES_REQUEST", "TRUE"); monkeypatch.setattr(SHE, "style_samples", lambda: {"ok": True, "board": "style_board.jpg", "drive": FID})
    monkeypatch.setattr(sys, "argv", ["cli", "sheets"]); cli.main(); out = capsys.readouterr().out
    assert '"ok": true' in out and FID not in out, out


def test_a_copy_that_could_not_be_cleared_is_named_in_the_private_run_log_only(monkeypatch, capsys):
    """release._clean_up's four lines go to Actions without the id, and whole to his Sheet: the one place where somebody can act on them."""
    import inspect
    src = inspect.getsource(REL); lines = [l for l in src.splitlines() if "it stays on Drive\"" in l or "it may still be shared" in l]
    assert len(lines) == 4 and all("public=PRIVATE_LINE)" in l for l in lines), lines
    core.log(f"release SHFM43: the Drive copy {FID} was not deleted - it stays on Drive", "WARN", "SHFM43", public=REL.PRIVATE_LINE)
    assert FID not in capsys.readouterr().out
    core.flush_log(); assert [r for r in core.store().rows("Run_Log") if FID in str(r.get("message"))]


def test_no_scrubbed_text_is_written_as_a_files_address(monkeypatch, tmp_path):
    """The rows that hold an address are written from the upload's own answer: the id in the Sheet is whole, or he could never watch, post or clear the film."""
    from whatifs import shorts2 as SH, specials as SP
    f = tmp_path / "x.mp4"; f.write_bytes(b"film"); monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: (FID, ""))
    rec = SH._keep_master("SHFM44", str(f), None, core.now_utc()); assert rec["file"] == f"drive:{FID}", rec
    from whatifs import dash as D
    assert D._scrubbed({"links": [f"https://drive.google.com/file/d/{FID}/view"]}) == {"links": [f"https://drive.google.com/file/d/{FID}/view"]}      # the page's own links are not touched
    assert json.loads(json.dumps(D._scrubbed({"why": f"drive:{FID}"}))) == {"why": "drive:***"}
