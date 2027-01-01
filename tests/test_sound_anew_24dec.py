"""24 Dec 2026: THE SOUND ANEW. A made film that nobody has seen yet gets another sound for nothing: its own clips and its own voices out of its archive, the sound of today's story and library. Offline only."""
import copy, hashlib, json, os, subprocess, sys, zipfile
import numpy as np
import pytest
from whatifs import cli, core, ladder as LAD, publish as PUB, storyrun as STR, storyshort as ST, voice as VO
from tests.test_story_run import spoken
from tests.test_story_pics import first

ID = "SH202612240900"

def _made(tmp_path, voice=True, **rec):
    """A film as the road leaves it: its archive in the offline Drive, its row on Specials and its step on the ladder. (the story, the plan, the voices)"""
    st = first(); v = spoken(st); pl = STR.plan(st, v); wd = tmp_path / "made"; wd.mkdir()
    for s in pl["shots"]: (wd / f"c{s['i']}.mp4").write_bytes(b"clip %d" % s["i"]); (wd / f"f{s['i']}.png").write_bytes(b"pic %d" % s["i"]); s["clip"] = f"c{s['i']}.mp4"
    (wd / "c2_laid.mp4").write_bytes(b"with its sock"); pl["shots"][2]["clip"] = "c2_laid.mp4"
    if voice: VO._write_wav(str(wd / "voice.wav"), (np.sin(np.arange(VO.SR) / 20) * 0.3).astype(np.float32), VO.SR)
    fid = LAD.keep(ID, str(wd), ST.script(st), pl, v["timeline"]); row = {"ts": core.iso(), "id": ID, "kind": "short", "title": st["title"], "format": "D", "status": "HELD (the judge)", "made": core.iso(), "file": "drive:old", "cover": "drive:oldc", "sha": "0" * 64, "slate": "story:" + st["id"], **rec}
    core.store().append("Specials", [row]); LAD.enter(row, footage=fid); return st, pl, v

def _rec(): return next(r for r in core.store().rows("Specials") if r["id"] == ID)

@pytest.fixture
def mixed(monkeypatch):
    """The putting together stood in: what it was given; .bad = what the ear finds broken."""
    did = []
    def film(st, v, pl, got, ep, wd):
        did.append({"st": st, "v": v, "pl": pl, "clips": [open(c, "rb").read() for c in got["clips"]], "voice": open(v["wav"], "rb").read()}); p = os.path.join(wd, ep + ".mp4"); open(p, "wb").write(b"new film"); return {"path": p, "cover": "", "seconds": pl["seconds"], "left_out": []}
    monkeypatch.setattr(STR, "film", film); film.bad = ""; film.did = did
    monkeypatch.setattr(STR, "heard", lambda made, units: (film.bad, "-14.0 LUFS")); return film

def test_the_archive_holds_the_voices_and_the_clip_the_film_shows(tmp_path):
    _made(tmp_path); z = zipfile.ZipFile(os.path.join(PUB._fake_drive(), ID + "_footage.zip")); assert {"voice.wav", "c2.mp4", "c2_laid.mp4"} <= set(z.namelist())

def test_the_same_clips_and_voices_with_the_sound_of_todays_story(tmp_path, mixed, monkeypatch):
    st, pl, v = _made(tmp_path); today = copy.deepcopy(st); today["beats"][0]["sound"]["hits"] = [{"what": "boing", "shot": 1}]; today["beats"][0]["lines"] = []; monkeypatch.setattr(ST, "first_list", lambda: [today])
    was = _rec(); r = STR.remix(ID); d, = mixed.did; assert r["ok"], r
    assert d["clips"][0] == b"clip 0" and d["clips"][2] == b"with its sock" and len(d["clips"]) == len(pl["shots"]) and d["voice"][:4] == b"RIFF"
    assert [(c["beat"], c["start"], c["end"]) for c in d["v"]["clock"]] == [(c["beat"], c["start"], c["end"]) for c in v["clock"]] and d["v"]["timeline"] == v["timeline"] and d["pl"]["seconds"] == pl["seconds"]
    assert d["st"]["beats"][0]["sound"] == today["beats"][0]["sound"] and d["st"]["beats"][0]["lines"] == st["beats"][0]["lines"]      # its sound is today's, its words are the film's
    now = _rec(); assert now["file"] == f"drive:{ID}_sound.mp4" and now["sha"] == hashlib.sha256(b"new film").hexdigest() and {k: now[k] for k in ("status", "title", "cover", "made")} == {k: was[k] for k in ("status", "title", "cover", "made")}

def test_a_story_told_in_another_number_of_beats_today_keeps_the_films_own_sound(tmp_path, mixed, monkeypatch):
    st, _pl, _v = _made(tmp_path); today = copy.deepcopy(st); today["beats"] = today["beats"][:-1]; monkeypatch.setattr(ST, "first_list", lambda: [today]); STR.remix(ID); assert mixed.did[0]["st"]["beats"] == st["beats"]

@pytest.mark.parametrize("rec,why", [({"yt_id": "abc"}, "public"), ({"ig": "123"}, "public"), ({"made": ""}, "no such film")])
def test_a_film_people_can_see_and_one_that_is_not_there_are_refused(tmp_path, mixed, rec, why):
    _made(tmp_path, **rec); was = _rec(); r = STR.remix(ID); assert not r["ok"] and why in r["why"] and not mixed.did and _rec() == was

def test_a_film_whose_voices_were_not_kept_is_refused_and_nothing_is_bought(tmp_path, mixed):
    _made(tmp_path, voice=False); r = STR.remix(ID); assert not r["ok"] and "voices" in r["why"] and not mixed.did

def test_a_mix_that_drowns_a_line_never_takes_the_films_place(tmp_path, mixed):
    _made(tmp_path); was = _rec(); mixed.bad = "1 of its 9 lines are drowned: 'Hey'"; r = STR.remix(ID); assert not r["ok"] and "drowned" in r["why"] and _rec() == was

def test_no_model_and_no_seller_is_asked(tmp_path, mixed, monkeypatch):
    _made(tmp_path); n = len(core.store().rows("Cost_Log"))
    from whatifs import models as M, sellers as SL
    for m, f in ((M, "ask"), (M, "ask_vision"), (SL, "buy")): monkeypatch.setattr(m, f, lambda *a, **k: pytest.fail("it was asked"))
    assert STR.remix(ID)["ok"] and len(core.store().rows("Cost_Log")) == n

def test_by_hand_in_one_command_paused_or_not(tmp_path, mixed, monkeypatch, capsys, setting):
    _made(tmp_path); setting("PAUSED", "TRUE"); monkeypatch.setattr(sys, "argv", ["cli", "remix", ID]); cli.main(); assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["ok"] and len(mixed.did) == 1
    monkeypatch.setattr(sys, "argv", ["cli", "remix", "SH1; rm"]); cli.main(); assert "refused" in capsys.readouterr().out and len(mixed.did) == 1

def test_the_hand_start_passes_the_films_name_to_it():
    import yaml
    step = next(s for s in yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]["steps"] if str(s.get("name")).startswith("Do the job of this kind"))
    assert 'python -m whatifs.cli remix "${SPECIAL_REHEARSE#sound }"' in step["run"]

def test_a_real_film_put_together_twice_has_the_same_picture_and_another_sound(tmp_path, monkeypatch):
    from whatifs import storycam as CAM
    monkeypatch.setattr(CAM, "causes", lambda *a, **k: {})
    st = first(); v = spoken(st); pl = STR.plan(st, v); wd = tmp_path / "made"; wd.mkdir(); n = len(pl["shots"])
    x = np.concatenate([(np.sin(np.arange(int(VO.SR * 0.8)) / 20) * 0.3).astype(np.float32), np.zeros(int(VO.SR * (v["seconds"] - 0.8)), np.float32)]); v["wav"] = str(wd / "voice.wav"); VO._write_wav(v["wav"], x, VO.SR)
    clips = []
    for i in range(n): clips.append(str(wd / f"c{i}.mp4")); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size=216x384:rate=30:duration=2.6,hue=h={i * 20}", "-pix_fmt", "yuv420p", clips[-1]], check=True, timeout=120)
    a = STR.film(st, v, pl, {"clips": clips, "pictures": clips, "by_code": []}, ID, str(wd)); fid = LAD.keep(ID, str(wd), ST.script(st), pl, v["timeline"])
    row = {"ts": core.iso(), "id": ID, "kind": "short", "title": st["title"], "format": "D", "status": "HELD", "made": core.iso(), "file": "drive:old", "slate": "story:" + st["id"]}; core.store().append("Specials", [row]); LAD.enter(row, footage=fid)
    quiet = copy.deepcopy(st)
    # (its camera is taken out of the comparison above: a jolt answers a hit, so a film without hits has none)
    for b in quiet["beats"]: b["sound"]["hits"] = []
    monkeypatch.setattr(ST, "first_list", lambda: [quiet]); r = STR.remix(ID, str(tmp_path / "again")); assert r["ok"], r
    md5 = lambda p, what: subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", what, "-f", "md5", "-"], capture_output=True, text=True, timeout=120).stdout
    assert md5(a["path"], "0:v") == md5(r["path"], "0:v") and md5(a["path"], "0:a") != md5(r["path"], "0:a")
