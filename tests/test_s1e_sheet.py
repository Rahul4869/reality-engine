"""JOB 30 E6 - THE FIGURE'S SHEET FILES ITSELF. Its address is never typed in this repository: while stage 1 is on and SHORT_SHEET_FILE is empty the
pipeline looks, at run time, in the record the sample run left (the run whose ledger holds the item sheet_<look> paid, and that run's kept files),
puts the sheet in his Drive as a PRIVATE file and writes drive:<id> into the cell on his Sheet - the id is never logged. Until it is set his
dashboard says "not yet set" and why. Fake mode, no keys, no network: the record is a stand-in that answers as GitHub does."""
import io, json, os, datetime as dt, html, pathlib, shutil, subprocess
import pytest
from PIL import Image
from whatifs import core, dash as DS, looks as LK, manage as MG

ROOT = pathlib.Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 19, 6, 0, tzinfo=UTC)
NOT_SET = "The figure's sheet: not yet set ({why}). No Short in the new form is made until it is."


def png(colour): b = io.BytesIO(); Image.new("RGB", (64, 96), colour).save(b, "PNG"); return b.getvalue()


def ledger(step, *rows):
    return json.dumps({"run_id": "1", "card_id": "k12-made-up", "step": step, "rows": [{"key": k, "kind": "pic_google", "state": s, "file": f} for k, s, f in rows]}).encode()


class Hub:
    """A sample workflow's record as GitHub serves it: its runs, a run's artifacts, an artifact's files."""
    def __init__(self, runs): self.r, self.calls = runs, []
    def runs(self): self.calls.append("runs"); return [{"id": k, "created_at": v["at"]} for k, v in self.r.items()]
    def artifacts(self, run_id): self.calls.append(("artifacts", run_id)); return [{"id": f"{run_id}:{n}", "name": n, "expired": bool(a.get("expired"))} for n, a in self.r[run_id]["arts"].items()]
    def files(self, aid): rid, n = str(aid).split(":"); self.calls.append(("files", aid)); return self.r[int(rid)]["arts"][n]["files"]


RED, BLUE = png((200, 30, 30)), png((30, 30, 200))


def record(kept=True, sheet=None):
    """The record of 18 Dec as it was READ: the sheets of both looks bought in the card's first step (run 11); the later steps (12, 13) bought none."""
    files = {"bought/sheet_A.png": RED, "bought/sheet_B.png": BLUE if sheet is None else sheet, "bought/P1.png": png((9, 9, 9))}
    return {11: {"at": "2026-12-18T06:40:00Z", "arts": {"sample-ledger-1": {"files": {"ledger/ledger.json": ledger("r1s1", ("sheet_A", "paid", "sheet_A.png"), ("sheet_B", "paid", "sheet_B.png"), ("P1", "paid", "P1.png"))}},
                                                      "sample-bought": {"files": files, "expired": not kept}}},
            12: {"at": "2026-12-18T08:10:00Z", "arts": {"sample-ledger-1": {"files": {"ledger.json": ledger("r1s2", ("V1.clip", "paid", "V1.clip.mp4"))}}, "sample-bought": {"files": {"V1.clip.mp4": b"x"}}}},
            13: {"at": "2026-12-18T10:00:00Z", "arts": {"sample-gate-1": {"files": {"gate.json": b"{}"}}}}}


@pytest.fixture
def said(monkeypatch):
    out = []
    monkeypatch.setattr(LK, "log", lambda m, *a, **k: out.append(str(m)), raising=False)
    monkeypatch.setattr(core, "log", lambda m, *a, **k: out.append(str(m)))
    return out


def _upload(seen, fid="made-up-file-id-0042"):
    def upload(path, name, public=False, parent=None):
        seen.append({"name": name, "public": public, "parent": parent, "bytes": open(path, "rb").read()}); return fid, "https://example.invalid/sheet"
    return upload


def test_stage_1_ships_on_and_no_address_is_typed():
    assert core.DEFAULTS["STAGE1_FORM_D_ON"][0] == "TRUE" and core.DEFAULTS["SHORT_SHEET_FILE"][0] == "" and core.DEFAULTS["SHORT_SHEET_NOTE"][0] == ""
    assert "drive:" not in json.dumps(LK.card())                                           # the card's texts hold no address either


def test_the_sheet_he_saw_is_filed_privately_and_only_his_sheet_holds_its_address(setting, said, tmp_path):
    setting("STAGE1_FORM_D_ON", "TRUE"); assert "SHORT_SHEET_FILE" in LK.ready()
    hub, seen = Hub(record()), []
    assert LK.file_sheet(T0, api=hub, upload=_upload(seen)) == "filed"
    assert core.S("SHORT_SHEET_FILE") == "drive:made-up-file-id-0042" and core.S("SHORT_SHEET_NOTE") == "" and LK.ready() == ""
    assert len(seen) == 1 and seen[0]["public"] is False and seen[0]["bytes"] == BLUE and seen[0]["name"] == "FIGURE SHEET B.png"      # look B's sheet (the cell's look), PRIVATE
    assert said and not [m for m in said if "made-up-file-id-0042" in m or "drive:" in m], said                                          # its address is in no log line
    assert ("files", "12:sample-bought") not in hub.calls                                  # only the run whose ledger holds the sheet is opened
    # the other look: its own sheet
    setting("SHORT_SHEET_FILE", ""); setting("SHORT_LOOK", "A"); del seen[:]
    assert LK.file_sheet(T0, api=Hub(record()), upload=_upload(seen)) == "filed" and seen[0]["bytes"] == RED and seen[0]["name"] == "FIGURE SHEET A.png"
    # filed: nothing is asked again, of GitHub or of Drive
    hub2 = Hub(record()); del seen[:]
    assert LK.file_sheet(T0, api=hub2, upload=_upload(seen)) == "set" and hub2.calls == [] and seen == []


def test_a_filed_sheet_is_the_one_every_figure_picture_carries(setting, tmp_path):
    """End to end through the offline Drive: filed by the pipeline, read back by looks.sheet as the picture it was."""
    setting("STAGE1_FORM_D_ON", "TRUE")
    assert LK.file_sheet(T0, api=Hub(record())) == "filed"
    ref = core.S("SHORT_SHEET_FILE"); assert ref.startswith("drive:") and len(ref) > 6
    wd = str(tmp_path / "w"); os.makedirs(wd)
    with Image.open(LK.sheet(wd)) as a, Image.open(io.BytesIO(BLUE)) as b: assert a.size == b.size and a.convert("RGB").getpixel((5, 5)) == b.convert("RGB").getpixel((5, 5))


@pytest.mark.parametrize("runs, why", [
    (record(kept=False), "the sample run of 18 Dec bought it, and GitHub no longer keeps that run's files"),
    ({}, "no sample run's record holds the sheet"),
    ({13: record()[13], 12: record()[12]}, "no sample run's record holds the sheet"),
    (record(sheet=b"not a picture at all"), "the file the sample run of 18 Dec kept as the sheet is no picture"),
])
def test_not_found_the_note_and_the_dashboard_say_why(setting, said, runs, why):
    setting("STAGE1_FORM_D_ON", "TRUE"); seen = []
    assert LK.file_sheet(T0, api=Hub(runs), upload=_upload(seen)) == why
    assert core.S("SHORT_SHEET_FILE") == "" and seen == [] and core.S("SHORT_SHEET_NOTE") == "2026-12-19T06:00:00Z " + why
    line = NOT_SET.format(why=why); assert DS._sheet_line() == line and DS._videos()["figure"] == line
    assert "SHORT_SHEET_FILE" in LK.ready()                                                # ... and no form-D Short is started


def test_the_look_is_asked_again_only_after_its_hours_and_a_fault_is_told_without_its_text(setting, said):
    setting("STAGE1_FORM_D_ON", "TRUE"); hub = Hub({})
    LK.file_sheet(T0, api=hub); n = len(hub.calls); assert n == 1
    assert LK.file_sheet(T0 + dt.timedelta(hours=LK.SHEET_LOOK_H - 0.1), api=hub) == "waiting" and len(hub.calls) == n      # not every tick
    LK.file_sheet(T0 + dt.timedelta(hours=LK.SHEET_LOOK_H + 0.1), api=hub); assert len(hub.calls) == n + 1
    class Down:
        def runs(self): raise RuntimeError("https://example.com/secret-looking-path answered 503")
    t = T0 + dt.timedelta(hours=3 * LK.SHEET_LOOK_H)
    got = LK.file_sheet(t, api=Down()); assert got == "the sample run's record could not be read (RuntimeError)" and "secret-looking" not in core.S("SHORT_SHEET_NOTE") + " ".join(said)
    # the upload fails: nothing is written to the cell, the note says so, the next look tries again
    def broken(path, name, public=False, parent=None): raise OSError("drive said no")
    t += dt.timedelta(hours=LK.SHEET_LOOK_H + 1)
    assert LK.file_sheet(t, api=Hub(record()), upload=broken) == "the sheet could not be put in your Drive (OSError)" and core.S("SHORT_SHEET_FILE") == ""
    seen = []; t += dt.timedelta(hours=LK.SHEET_LOOK_H + 1)
    assert LK.file_sheet(t, api=Hub(record()), upload=_upload(seen)) == "filed" and core.S("SHORT_SHEET_NOTE") == ""


def test_stage_off_or_an_unreadable_look_asks_nothing(setting):
    hub = Hub(record())
    setting("STAGE1_FORM_D_ON", "FALSE"); assert LK.file_sheet(T0, api=hub) == "off" and hub.calls == [] and DS._sheet_line() == ""
    setting("STAGE1_FORM_D_ON", "TRUE"); setting("SHORT_LOOK", "Z")
    assert LK.file_sheet(T0, api=hub).startswith("SHORT_LOOK is 'Z'") and hub.calls == [] and core.S("SHORT_SHEET_FILE") == ""


def test_offline_there_is_no_record_and_the_line_says_not_yet_set(setting):
    setting("STAGE1_FORM_D_ON", "TRUE")
    assert DS._sheet_line() == NOT_SET.format(why="the pipeline has not looked for it yet")
    assert LK.file_sheet(T0) == "no sample run's record holds the sheet"                   # fake mode: no GitHub call is made at all
    assert DS._sheet_line() == NOT_SET.format(why="no sample run's record holds the sheet")
    setting("SHORT_SHEET_FILE", "drive:made-up"); assert DS._sheet_line() == "" and DS._videos()["figure"] == ""      # set: no line - and its address is not on his page
    snap = json.dumps(DS.build_snapshot()); assert "drive:made-up" not in snap


def test_the_tick_and_setup_look_for_the_sheet_before_the_move_to_form_d():
    src = open(MG.__file__, encoding="utf-8").read()
    assert src.count("LK_.file_sheet()") == 2
    for part in src.split("LK_.file_sheet()")[:2]: pass
    a = [m.start() for m in __import__("re").finditer(r"LK_\.file_sheet\(\)", src)]; b = [m.start() for m in __import__("re").finditer(r"try: stage1_form_d\(st\)", src)]
    assert len(b) == 2 and all(x < y and y - x < 600 for x, y in zip(a, b)), (a, b)      # each look stands right before its one-time move


def test_his_page_draws_the_line_under_the_judges(setting, tmp_path):
    setting("STAGE1_FORM_D_ON", "TRUE"); LK.file_sheet(T0, api=Hub(record(kept=False)))
    snap = json.loads(json.dumps(DS.build_snapshot())); want = snap["videos"]["figure"]
    assert want.startswith("The figure's sheet: not yet set (the sample run of 18 Dec bought it") and DS.unsourced(snap) == []
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:]
    assert html.escape(want).replace("&#x27;", "&#39;") in json.loads(lines[-1])["videos"]
    snap["videos"]["figure"] = ""; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert "figure's sheet" not in json.loads(run.stdout.strip().splitlines()[-1])["videos"]
