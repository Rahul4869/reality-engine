"""What a story's Short was made of stays where a later job can fetch it (23 Dec 2026): the sheets of its new people and the whole story lie in the Short's kept archive, and an archive the long film of a set
is still to be drawn from outlives the ladder's window. A Short of no set is cleared as ever. Offline only."""
import copy, datetime as dt, json, os, zipfile
import pytest
from whatifs import core, ladder as LAD, publish as PUB, storyshort as ST

T0 = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
late = lambda n=40: T0 + dt.timedelta(days=n)
drive = lambda name: os.path.join(PUB._fake_drive(), name)
def step(sid): return next(r for r in core.store().rows("Ladder") if r["id"] == sid)
def names(sid):
    with zipfile.ZipFile(drive(sid + "_footage.zip")) as z: return set(z.namelist()), json.loads(z.read("short.json"))

def keep(tmp_path, sid, sc, sheets=()):
    wd = tmp_path / sid; wd.mkdir()
    for n in ("c0.mp4", "f0.png", "cast_YOU-LILY.jpg", *sheets): (wd / n).write_bytes(b"x" + n.encode())
    return LAD.keep(sid, str(wd), sc, {"shots": [{"i": 0, "start": 0, "end": 2}]}, {"units": []})

def public(sid, tmp_path, of=""):
    """A Short that went public at T0 with its archive in Drive; of = the set its story belongs to."""
    fid = keep(tmp_path, sid, {"title": sid, "beats": []}); st = core.store()
    st.append("Specials", [{"ts": core.iso(T0), "id": sid, "kind": "short", "title": sid, "format": "D", "status": "POSTED", "yt_id": "y" + sid, "made": core.iso(T0), "slate": "story:" + sid.lower()}])
    st.append("Stories", [{"ts": core.iso(T0), "kind": "story", "id": sid.lower(), "short_id": sid, "title": sid, "json": json.dumps(dict({"title": sid}, **({"set": of} if of else {})))}])
    LAD.enter({"id": sid, "ts": core.iso(T0), "title": sid, "format": "D", "yt_id": "y" + sid}, footage=fid); core.store().update("Ladder", "id", sid, {"posted": core.iso(T0)}); return fid

def a_set(film=""): core.store().append("Stories", [{"ts": core.iso(T0), "kind": "set", "id": "set-one", "short_id": film, "title": "the long film", "json": "{}"}])


# ------------------------------------------------------------------ what lies in the archive
def test_the_sheets_of_new_people_and_the_whole_story_lie_in_the_archive(tmp_path):
    st = copy.deepcopy(ST.first_list()[0]); fid = keep(tmp_path, "SH1", ST.script(st), ("sheet_LILY.png", "sheet_GRUBB.png")); assert fid == "SH1_footage.zip"
    got, meta = names("SH1"); assert got == {"c0.mp4", "f0.png", "short.json", "sheet_LILY.png", "sheet_GRUBB.png"}
    assert meta["script"]["story"] == st and {"figures", "places", "beats", "never"} <= set(meta["script"]["story"]) and meta["script"]["title"] == st["title"]      # all another film needs to draw the same people and places

def test_an_older_short_is_kept_as_before(tmp_path):
    keep(tmp_path, "SH2", {"title": "t", "promise": {"text": "p"}, "beats": [1], "hook": "x"}); got, meta = names("SH2")
    assert got == {"c0.mp4", "f0.png", "short.json"} and meta == {"id": "SH2", "script": {"title": "t", "promise": {"text": "p"}, "beats": [1]}, "plan": {"shots": [{"i": 0, "start": 0, "end": 2}]}, "timeline": {"units": []}}

def test_the_opening_of_an_older_long_video_takes_no_sheet_out_of_it():
    from whatifs import opening as OPEN
    assert not OPEN.NAMES.match("sheet_LILY.png") and OPEN.NAMES.match("c0.mp4")


# ------------------------------------------------------------------ how long it lies there
def test_a_short_of_no_set_is_cleared_after_the_window_as_ever(tmp_path):
    fid = public("SHA", tmp_path); a_set(); LAD.read(late(29)); assert step("SHA")["footage"] == fid and os.path.exists(drive(fid))
    LAD.read(late()); r = step("SHA"); assert r["state"] == "PASSED" and not r["footage"] and not os.path.exists(drive(fid)) and r["note"].endswith("left the 30-day window without a long video")

def test_a_short_of_a_set_keeps_its_archive_until_the_long_film_is_there(tmp_path):
    fid = public("SHB", tmp_path, "set-one"); a_set()
    for n in (40, 80): LAD.read(late(n)); r = step("SHB"); assert r["state"] == "PASSED" and r["footage"] == fid and os.path.exists(drive(fid)), n      # its topic is passed over as any other's
    core.store().update_where("Stories", {"kind": "set", "id": "set-one"}, {"short_id": "SF2027"}); LAD.read(late(81)); r = step("SHB"); assert not r["footage"] and not os.path.exists(drive(fid))

def test_a_short_of_a_set_that_never_went_public_is_kept_too(tmp_path):
    fid = public("SHC", tmp_path, "set-one"); a_set(); st = core.store(); st.update("Ladder", "id", "SHC", {"state": "MADE", "posted": "", "yt_id": ""}); st.update("Specials", "id", "SHC", {"yt_id": "", "status": "AWAITING_APPROVAL"})
    LAD.read(late()); r = step("SHC"); assert r["state"] == "PASSED" and r["footage"] == fid and os.path.exists(drive(fid))

def test_a_set_nobody_knows_holds_nothing(tmp_path):
    fid = public("SHD", tmp_path, "set-gone"); LAD.read(late()); assert step("SHD")["footage"] == "" and not os.path.exists(drive(fid))

def test_stories_that_cannot_be_read_delete_nothing(tmp_path, monkeypatch):
    fid = public("SHE", tmp_path)
    def boom(sid): raise RuntimeError("the Sheet did not answer")
    real = ST.set_of; monkeypatch.setattr(ST, "set_of", boom); LAD.read(late()); monkeypatch.setattr(ST, "set_of", real)
    assert os.path.exists(drive(fid)) and step("SHE")["footage"] == fid and step("SHE")["state"] != "PASSED"      # asked again at the next reading
    LAD.read(late()); assert step("SHE")["state"] == "PASSED" and not os.path.exists(drive(fid))


# ------------------------------------------------------------------ another job, an empty disk
def test_a_second_job_on_an_empty_disk_draws_the_same_person_from_the_kept_picture(tmp_path, monkeypatch):
    """Job one makes the Short and keeps it; its disk is gone; job two has the archive's number alone and gives its maker the very reference job one gave: same face, same clothes."""
    import shutil
    import numpy as np
    from PIL import Image
    from whatifs import storypics as SP
    from tests.test_story_pics import Maker
    st = next(copy.deepcopy(s) for s in ST.first_list() if any(f["id"] not in {c["id"] for c in ST.cast()} for f in s["figures"])); new = [f["id"] for f in st["figures"] if f["id"] not in {c["id"] for c in ST.cast()}]
    class Seen(Maker):
        def pictures(self, st, want, refs): self.refs = {k: open(p, "rb").read() for k, p in refs.items()}; return super().pictures(st, want, refs)
    monkeypatch.setattr(SP, "look", lambda *a: {"faults": [], "appeal": 7, "draw": ""}); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out); one = tmp_path / "one"; one.mkdir(); m = Seen("stand-in", tmp_path)
    monkeypatch.setattr(SP, "makers", lambda ep, wd: [m]); SP.make(st, [2.0] * len(ST.shots(st)), "SHK", str(one)); fid = LAD.keep("SHK", str(one), ST.script(st), {"shots": [{"i": i} for i in range(len(ST.shots(st)))]}, {}); shutil.rmtree(one)
    two = tmp_path / "two"; two.mkdir(); sheets, story = SP.kept(fid, str(two)); assert set(sheets) == set(new) and story == st and all(p.startswith(str(two)) for p in sheets.values())
    k = next(k for k, x in enumerate(ST.shots(st), 1) if x["figures"] and set(x["figures"]) <= set(new)); page = SP.joined(ST.shots(st)[k - 1]["figures"], sheets, str(two / "page.jpg")); assert open(page, "rb").read() == m.refs[k]
    assert SP.kept("gone_footage.zip", str(two)) == ({}, {}) and SP.kept("", str(two)) == ({}, {})      # an archive that is not there is no reason to stop: its people are drawn anew
