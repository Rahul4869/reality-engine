"""JOB 77 part 1: the door for pictures drawn free outside (whatifs/freepics.py). Stand-in Drive, stand-in eyes and makers only: no key, no network, no money."""
import copy, json, os, zipfile
import pytest
from PIL import Image
from whatifs import core, publish as PUB, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import Maker, _pic, bad, eye, scene      # noqa: F401 - fixture
from tests import test_story_pics as TP

pics = TP.road


def first(i=0): return copy.deepcopy(ST.first_list()[i])
def _asked(by, what): return [w[0] for m in by for a, want in m.asked if a == what for w in want]


@pytest.fixture(autouse=True)
def no_free_left():
    """No test sees the free archive another one placed in the stand-in Drive, nor the folder its take left on the job's disk."""
    import glob, shutil
    def clear():
        d = PUB._fake_drive()
        for n in os.listdir(d):
            if n.startswith("free_"): os.remove(os.path.join(d, n))
        for x in glob.glob(os.path.join(core.WORK, "FREE*")): shutil.rmtree(x, ignore_errors=True)
    clear(); yield; clear()


@pytest.fixture
def no_maker(monkeypatch):
    """The door never orders a picture: a maker that is asked at all fails the test."""
    def never(*a, **k): raise AssertionError("a maker was asked")
    monkeypatch.setattr(SP, "makers", never); monkeypatch.setattr(SP, "StandIn", never)


@pytest.fixture
def old_price(monkeypatch):
    """A look at the price counted before 1 Jan 2027 (storyrun.LOOK_TOK): at the one measured since, Rs 4.16, the Rs 60 of one story end at its 14th picture (the stop has its own test); these tests are of the taking itself."""
    monkeypatch.setattr(STR, "look_inr", lambda: 1.4)


def _drive_file(name): return os.path.join(PUB._fake_drive(), name)

def _lay(st, tmp_path, shots=None, first_=True, sheets=True, size=(90, 160), extra=(), seed=0):
    """A person's new version of the free archive: paid_<shot>.png (9:16), sheet_<ID>.png of every new figure, first.png; laid over the placed file."""
    from whatifs import freepics as FP
    box = tmp_path / f"drawn{seed}"; box.mkdir(exist_ok=True); z = str(tmp_path / "upload.zip"); n = seed
    with zipfile.ZipFile(z, "w") as f:
        for k in (ST.pictures(st) if shots is None else shots):
            n += 1; f.write(_pic(box / f"p{k}.png", n, size), f"paid_{k}.png")
        if first_: n += 1; f.write(_pic(box / "first.png", n, size), "first.png")
        if sheets:
            for fig in st["figures"]: n += 1; f.write(_pic(box / f"s{fig['id']}.png", n, (90, 160)), f"sheet_{fig['id']}.png")
        for name, data in extra: f.writestr(name, data)
    with open(z, "rb") as a, open(_drive_file(FP.name(st["id"])), "wb") as b: b.write(a.read())      # a NEW VERSION of the same file: its name and id stay


def test_place_makes_one_empty_archive_and_a_second_place_makes_nothing(monkeypatch, no_maker):
    from whatifs import freepics as FP
    st = first(); up = []; real = PUB.drive_upload; monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: (up.append(a[1]), real(*a, **k))[1])
    r = FP.place(st["id"]); assert r["made"] is True and up == [FP.name(st["id"])] == [f"free_{st['id']}.zip"]
    with zipfile.ZipFile(_drive_file(FP.name(st["id"]))) as f: assert f.namelist() == []
    assert FP.place(st["id"])["made"] is False and up == [FP.name(st["id"])]
    assert FP.place("no-such-story")["made"] is False and len(up) == 1


def test_take_keeps_the_whole_pictures_and_neither_ahead_nor_the_film_asks_for_them(pics, eye, tmp_path, no_maker, old_price, monkeypatch):
    from whatifs import freepics as FP
    st = first(); FP.place(st["id"]); _lay(st, tmp_path)
    r = FP.take(st["id"]); assert sorted(r["kept"]) == sorted(ST.pictures(st)) and r["left"] == {} and r["looks"] == len(ST.pictures(st))
    row = next(x for x in ST.rows(SP.PAID) if x["id"] == f"{st['id']}|{SP.PAID}"); assert row["short_id"]      # the row of kind paid stands as after a stopped film
    by, _go = pics(st); monkeypatch.setattr(SP, "StandIn", lambda ep, wd: by[-1])
    aw = str(tmp_path / "ahead"); assert SP.ahead(st, "SHFREEA", aw) == 0 and _asked(by, "pictures") == []
    assert sorted(SP.paid(st, [2.0] * len(ST.shots(st)), aw)[0]) == sorted(ST.pictures(st))                              # ahead found every one of them made before it
    by, _go = pics(st); wd = str(tmp_path / "film"); os.makedirs(wd); SP.back(st, wd); res = SP.make(st, [2.0] * len(ST.shots(st)), "SHFREEF", wd)
    assert _asked(by, "pictures") == [] and len(res["pictures"]) == len(ST.shots(st)) and set(_asked(by, "clips"))      # it pays for clips only
    w = SP._waits(st, wd); assert w and w[0].endswith("first.png")                                                       # frame_zero finds picture 1 waiting: it draws none


def test_a_faulty_or_crooked_picture_is_left_out_with_its_fault_and_the_film_asks_for_it(pics, eye, tmp_path, no_maker, old_price, monkeypatch):
    from whatifs import freepics as FP
    st = first(); own = ST.pictures(st); k = own[3]; eye.says(f'The scene: "{scene(st, k)}"\n', bad("arm", "a third arm"))
    FP.place(st["id"]); _lay(st, tmp_path, shots=[x for x in own if x != own[4]], extra=[(f"paid_{own[4]}.png", b"not a picture at all")])
    r = FP.take(st["id"]); assert k not in r["kept"] and "arm" in r["left"][f"paid_{k}.png"] and "whole" in r["left"][f"paid_{own[4]}.png"]
    assert sorted(r["kept"]) == sorted(set(own) - {k, own[4]})
    eye.next.clear()
    by, _go = pics(st); wd = str(tmp_path / "film"); os.makedirs(wd); SP.back(st, wd); SP.make(st, [2.0] * len(ST.shots(st)), "SHFREEG", wd)
    assert set(_asked(by, "pictures")) == {k, own[4]}


def test_a_picture_on_its_side_is_left_out_unlooked(eye, tmp_path, no_maker):
    from whatifs import freepics as FP
    st = first(); own = ST.pictures(st); FP.place(st["id"]); _lay(st, tmp_path, shots=[own[2]], first_=False, size=(160, 90))
    r = FP.take(st["id"]); assert r["kept"] == [] and r["looks"] == 0 and "upright" in r["left"][f"paid_{own[2]}.png"] and eye.asked == []


def test_an_empty_or_foreign_file_changes_nothing(eye, tmp_path, no_maker):
    from whatifs import freepics as FP
    st = first(); FP.place(st["id"])
    assert FP.take(st["id"])["kept"] == [] and ST.rows(SP.PAID) == [] and eye.asked == []                                  # nobody has uploaded: the empty archive
    with open(_drive_file(FP.name(st["id"])), "wb") as f: f.write(b"\x89PNG not a zip")
    assert FP.take(st["id"])["kept"] == [] and ST.rows(SP.PAID) == [] and eye.asked == []                                  # a foreign file in its place
    with zipfile.ZipFile(_drive_file(FP.name(st["id"])), "w") as f: f.writestr("notes.txt", "hello"); f.writestr("../paid_3.png", "x")
    r = FP.take(st["id"]); assert r["kept"] == [] and ST.rows(SP.PAID) == [] and eye.asked == [] and not os.path.exists(os.path.join(core.WORK, "paid_3.png"))
    assert FP.take("no-such-story")["kept"] == []


def test_the_stop_of_rs_60_holds_before_each_look_and_what_is_not_looked_at_is_not_kept(eye, tmp_path, no_maker, monkeypatch):
    from whatifs import freepics as FP
    from whatifs import models as M
    monkeypatch.setattr(STR, "look_inr", lambda: 25.0); st = first(); FP.place(st["id"]); _lay(st, tmp_path); look = M.ask_vision
    def paid_look(system, prompt, images, episode=None, roles=None):      # as the real look books itself (models._gemini): one Cost_Log row a call, under the look's mark
        core.cost("gemini_flash", "google", 1, 25.0 / core.S("USD_INR", float), episode); return look(system, prompt, images, episode=episode)
    monkeypatch.setattr(M, "ask_vision", paid_look)
    r = FP.take(st["id"]); assert r["looks"] == 2 and len(r["kept"]) == 2 and r["inr"] <= 60 and len(eye.asked) == 2
    assert all("Rs 60" in why for n, why in r["left"].items() if not n.startswith("sheet_")) and len(r["left"]) > len(st["figures"]), r["left"]
    r2 = FP.take(st["id"]); assert r2["looks"] == 0 and len(eye.asked) == 2                                                 # the stop is the story's, over all its takes


def test_a_second_take_pays_nothing_and_overwrites_nothing(eye, tmp_path, no_maker, old_price):
    from whatifs import freepics as FP
    st = first(); FP.place(st["id"]); _lay(st, tmp_path); r = FP.take(st["id"]); n = len(eye.asked); assert r["kept"]
    arch = next(x for x in ST.rows(SP.PAID))["short_id"]
    with zipfile.ZipFile(_drive_file(arch)) as f: was = {x: f.read(x) for x in f.namelist() if x.startswith(SP.PAID + "_")}
    _lay(st, tmp_path, seed=50)      # other drawings of the same shots
    r2 = FP.take(st["id"]); assert r2["looks"] == 0 and r2["kept"] == [] and len(eye.asked) == n
    assert all("kept already" in why for why in r2["left"].values())
    with zipfile.ZipFile(_drive_file(next(x for x in ST.rows(SP.PAID))["short_id"])) as f: assert {x: f.read(x) for x in f.namelist() if x.startswith(SP.PAID + "_")} == was


def test_a_look_that_gives_no_answer_keeps_what_was_whole_before_it(eye, tmp_path, no_maker, monkeypatch):
    from whatifs import freepics as FP, models as M
    st = first(); own = ST.pictures(st); FP.place(st["id"]); _lay(st, tmp_path); n = []; look = M.ask_vision
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: (n.append(1), look(*a, **k) if len(n) <= 2 else None)[1])
    r = FP.take(st["id"]); assert len(r["kept"]) == 2 and r["stopped"]
    assert len(json.loads(open(os.path.join(core.WORK, FP.episode(st["id"]), SP.PAID + ".json")).read())["pictures"]) >= 1 and ST.rows(SP.PAID)


def test_the_door_is_run_as_a_module_with_place_or_take():
    import subprocess, sys
    r = subprocess.run([sys.executable, "-m", "whatifs.freepics", "look", "x"], capture_output=True, text=True, timeout=120, env=dict(os.environ, WI_FAKE="1"))
    assert r.returncode != 0 and "place <story> | take <story>" in (r.stdout + r.stderr)
