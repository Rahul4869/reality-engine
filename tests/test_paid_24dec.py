"""24 Dec 2026, row 36: a film that was stopped after its pictures were paid starts again from them: only what is missing is made and counted. Stand-in makers only: no key, no network, no money."""
import json, os
import pytest
from whatifs import core, costguard as CG, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import Maker, bad, eye, first, fine, scene      # noqa: F401 - fixture
from tests import test_story_pics as TP, test_story_run as TR
from tests.test_story_run import quick, road, spoken      # noqa: F401 - fixture

pics = TP.road

def _asked(by, what): return [w[0] for m in by for a, want in m.asked if a == what for w in want]
def _stop(pics, eye, tmp_path, st, broken):
    """The first try: the pictures of `broken` keep a third arm, so the film is held; what was whole is kept."""
    for k in broken: eye.says(f'The scene: "{scene(st, k)}"\n', bad("arm", "a third arm"))
    by, go = pics(st)
    with pytest.raises(SP.Held): go()
    SP.save(st, "SHST", str(tmp_path / "wd")); eye.next.clear(); return by

def test_the_next_try_draws_only_what_was_not_whole(pics, eye, tmp_path):
    st = first(); own = ST.pictures(st); broken = own[1:4]; _stop(pics, eye, tmp_path, st, broken); new = tmp_path / "wd2"; new.mkdir()
    SP.back(st, str(new)); by, _go = pics(st); r = SP.make(st, [2.0] * len(ST.shots(st)), "SHS2", str(new)); drawn = set(_asked(by, "pictures"))
    assert set(broken) <= drawn and drawn - set(broken) <= {k for k in own if ST.like(st, k) in broken} and len(r["pictures"]) == len(ST.shots(st)) and all(os.path.isfile(p) for p in r["pictures"] + r["clips"])

def test_a_shot_whose_words_were_changed_is_drawn_anew_and_a_film_that_was_made_leaves_nothing(pics, eye, tmp_path):
    st = first(); own = ST.pictures(st); _stop(pics, eye, tmp_path, st, own[1:4]); k = next(k for k in own[4:] if not ST.like(st, k)); ST.shots(st)[k - 1]["start"] += ", a red balloon on the left"
    new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); got = SP.paid(st, [2.0] * len(ST.shots(st)), str(new))[0]; assert k not in got and set(got) and 1 in got
    SP.spent(st); empty = tmp_path / "wd3"; empty.mkdir(); SP.back(st, str(empty)); assert os.listdir(empty) == [] and SP.paid(st, [2.0] * len(ST.shots(st)), str(empty)) == ({}, {})

def test_a_clip_is_used_again_when_it_is_long_enough_for_the_new_voices(pics, eye, tmp_path):
    st = first(); n = len(ST.shots(st)); by, go = pics(st); go(); wd = str(tmp_path / "wd"); SP.save(st, "SHST", wd); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); clips = SP.paid(st, [2.1] * n, str(new))[1]
    free = [k for k in range(1, n + 1) if not ST.shots(st)[k - 1].get("reverse") and not ST.turned(st, k)]; assert sorted(clips) == free and SP.paid(st, [3.0] * n, str(new))[1] == {}
    by, _go = pics(st); r = SP.make(st, [2.1] * n, "SHS2", str(new)); assert not _asked(by, "pictures") and not set(_asked(by, "clips")) & set(free) and all(os.path.isfile(p) for p in r["clips"])

def test_the_first_picture_of_the_earlier_try_is_shown_again_and_not_bought_again(pics, eye, tmp_path, monkeypatch):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); st = first(); wd = str(tmp_path / "wd"); by, _go = pics(st); SP.frame_zero(st, "SHST", wd); assert _asked(by, "pictures") == [1]
    _stop(pics, eye, tmp_path, st, ST.pictures(st)[1:4]); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); by, _go = pics(st); same, said = SP.frame_zero(st, "SHS2", str(new)); assert _asked(by, "pictures") == [] and same is st and said["status"] == "pass"

def test_a_first_picture_that_no_archive_brought_is_drawn_anew(pics, eye, tmp_path, monkeypatch):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); st = first(); by, _go = pics(st)
    for _k in (1, 2): SP.frame_zero(st, "SHST", str(tmp_path / "wd"))
    assert _asked(by, "pictures") == [1, 1]

def test_what_is_there_is_not_counted_again(setting):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "")      # every picture is bought
    st = first(); pl = STR.plan(st, spoken(st)); key = lambda shots: {x["key"]: x["inr"] for x in CG.lines("short", fmt="D", shots=shots, seconds=48)}; full = key(pl["shots"])
    for s in pl["shots"]: s["had"] = ["picture", "clip"]
    none = key(pl["shots"]); assert none["pictures"] < full["pictures"] / 4 and none["hero_clips"] == 0 < full["hero_clips"] and {k: x for k, x in none.items() if k not in ("pictures", "hero_clips", "story_looks")} == {k: x for k, x in full.items() if k not in ("pictures", "hero_clips", "story_looks")}

def test_the_road_keeps_what_was_paid_and_the_same_story_goes_on_from_it(quick, monkeypatch):
    kept, back, gone = [], [], []; make = SP.make; monkeypatch.setattr(SP, "save", lambda st, ep, wd, **k: kept.append(ST._name(st, ep))); monkeypatch.setattr(SP, "back", lambda st, wd: back.append(ST._name(st, ""))); monkeypatch.setattr(SP, "spent", lambda st: gone.append(ST._name(st, "")))
    name = first()["id"]; monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(SP.Held("shot 3: a third arm"))); assert TR.go()["ok"] is False and kept == [name]
    monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(OSError("the line broke"))); monkeypatch.setattr(ST, "FIRST_TRIES", 9); TR.go(now=TR.NOW + TR.H(24)); assert kept == [name] * 2
    monkeypatch.setattr(SP, "make", make); r = TR.go(now=TR.NOW + TR.H(48)); assert r["ok"] and back == [name] * 3 and gone == [name] and kept == [name] * 2

@pytest.mark.parametrize("how", ["broken", "gone", "no answer", "no list in it"])
@pytest.mark.parametrize("trial", [True, False])
def test_an_archive_that_cannot_be_read_ends_the_run_before_anything_is_paid(quick, monkeypatch, setting, how, trial):
    """What was paid and approved is not bought a second time because Drive has a bad minute: the run is not started, no row, no try. A story with nothing paid starts as ever."""
    from whatifs import publish as PUB
    name = first()["id"]; asked = []; quick.clear(); setting("PAUSED", "TRUE" if trial else "FALSE")
    core.store().append(ST.TAB, [{"ts": core.iso(TR.NOW), "kind": SP.PAID, "id": f"{name}|{SP.PAID}", "short_id": "SHOLD_paid.zip", "note": "kept", "json": "{}"}])
    if how == "broken": open(os.path.join(PUB._fake_drive(), "SHOLD_paid.zip"), "wb").write(b"half an archive")
    if how == "no list in it":
        import zipfile
        with zipfile.ZipFile(os.path.join(PUB._fake_drive(), "SHOLD_paid.zip"), "w") as z: z.writestr("paid_1.png", b"x")
    if how == "no answer": monkeypatch.setattr(PUB, "drive_download", lambda fid, path: (_ for _ in ()).throw(OSError("503")))
    r = TR.go(**({"rehearse": True} if trial else {})); assert r["ok"] is False and r["skipped"] == "paid_unread" and quick == [] and TR._shorts() == [] and not [x for x in ST.rows() if x["id"] == name]
    core.store().update(ST.TAB, "id", f"{name}|{SP.PAID}", {"short_id": ""}); TR.go(**({"rehearse": True} if trial else {})); assert ("story", None) in quick and len(TR._shorts()) == 1
