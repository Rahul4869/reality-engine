"""A FILM OF THE STAGE ON THE FILM'S ROAD (26 Dec 2026): a paper that says "drawer": "stage" buys no picture, is drawn by the drawing machines (stagejob), is mended by drawing the named scene again, and has its cover out of its own film."""
import json, os, subprocess
import pytest
from whatifs import comicfilm as CF, comiccheck as CC, comicstage as CG, setfilm as SF, stagejob as SJ, storyshort as ST
from tests.test_comicfilm import NOW, road, script, made_steps, row, paper      # noqa: F401  (road is a fixture)

def stage_script():
    s = script(); cam = lambda i: {"view": "front", "on": "TOM", "size": ("face", "waist", "whole")[i % 3], "move": "still"}
    s["rows"] = [{"line": i, "word": 0, "kind": "scene", "place": l["place"], "light": "day", "camera": cam(i), "who": [{"person": "TOM", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "scared" if i == 4 else "calm", "holds": None}],
                  "things": [], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""} for i, l in enumerate(s["lines"])]; return dict(s, drawer="stage")

@pytest.fixture
def stage(road, monkeypatch):
    from whatifs import comicwrite as CW
    write = CW.run; monkeypatch.setattr(CW, "run", lambda *a, **k: write(*a, **k) and stage_script()); road.stage = []
    def scenes(p, sc, v, wd, now=None):
        road.stage.append(p["id"]); out = os.path.join(wd, "silent.mp4"); CG.LAST.update(rows={"1": {"life": 0.03, "inside": {"TOM": 1}}, "2": {"texts": {"text": "11", "px": 300}}})
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1920x1080:r=25", "-t", f"{v['seconds']:.3f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out], check=True); return out
    monkeypatch.setattr(SJ, "scenes", scenes); return road

def test_it_is_drawn_by_the_stage_and_buys_no_picture(stage):
    r = CF.run(NOW); assert r["ok"], r; bought = {b for b in stage.bought if not (b.startswith("painted_") and b.endswith(".png"))}; assert bought <= {"painted_a.jpg", "painted_b.jpg"} and len(bought) <= 3      # its scenes buy nothing (the painted skins of its places are bought once, 27 Dec 2026); its two covers are painted (26 Dec 2026), one of them at most a second time, where the stage can draw them
    assert stage.stage == [r["id"]] and "scenes" not in [c[0] for c in stage.calls] and row(r["id"])["yt_id"] == "vidPUB"
    wd = os.path.join(CF.WORK, "b"); os.makedirs(wd); SF._back({"id": r["id"]}, wd, "rec"); rec = json.load(open(os.path.join(wd, "comic.json")))
    assert rec["drawer"] == "stage" and rec["life"] == {"1": 0.03} and rec["inside"] == {"1": {"TOM": 1}} and rec["texts"] == {"2": {"text": "11", "px": 300}}      # what comiccheck asks of a film of the stage

def test_a_film_of_the_old_drawer_is_as_it_was(road, setting):
    setting("COMIC_DRAWER", "cutout")
    r = CF.run(NOW); assert r["ok"] and road.bought and [c[0] for c in road.calls].count("scenes") == 1; wd = os.path.join(CF.WORK, "b"); os.makedirs(wd); SF._back({"id": r["id"]}, wd, "rec"); assert "drawer" not in json.load(open(os.path.join(wd, "comic.json")))

def test_waiting_for_the_machines_costs_the_film_none_of_its_jobs(stage, monkeypatch):
    def wait(*a, **k): raise SF.Waits("its pictures are being drawn: 3 scenes are still to come")
    monkeypatch.setattr(SJ, "scenes", wait); r = CF.run(NOW); assert r["waits"].startswith("its pictures are being drawn") and paper()[0][1]["jobs"] == 0

def test_the_named_scene_is_drawn_again_not_another(stage, monkeypatch):
    """comiccheck names a scene by its FIRST ROW; the roof is scene 2 and begins at row 8."""
    from whatifs import stagewrite as SW
    monkeypatch.setattr(SW, "measure", lambda rows, *a: rows)      # JOB 91: these made-up shots last 3 s each, the measuring on the voice (tests/test_j91_a.py) would cut them
    again = []; monkeypatch.setattr(SJ, "again", lambda p, k: again.append(k)); s = stage_script(); m = CC.mend_of_row(s["rows"], 9); assert m == {"scene": 8}
    stage.verdicts.append(("fail", {"why": "black", "mend": [m]})); r = CF.run(NOW); assert r["ok"] and again == [2] and len(stage.stage) == 2

def test_the_old_drawer_too_draws_the_named_scene_again(road):
    road.verdicts.append(("fail", {"why": "still", "mend": [{"scene": 8}]})); assert CF.run(NOW)["ok"] and road.drawn == [0, 1, 2, 2]

def test_again_forgets_the_kept_scene_so_that_the_machines_make_it_anew(monkeypatch):
    kept = {}; monkeypatch.setattr(SJ.SPL, "_row", lambda kind, id_, now=None, **kw: kept.update({id_: kw})); SJ.again({"id": "SC1"}, 2); assert kept == {"SC1|scene002": {"json": "{}"}}

def test_the_cover_is_a_felt_face_out_of_the_film_with_the_titles_words(stage, tmp_path, monkeypatch):
    from PIL import Image
    wd = str(tmp_path); v = {"clock": {"words": [{"w": "a", "t0": i * 1.0, "t1": i * 1.0 + 1} for i in range(10)], "lines": [{"first": i, "last": i, "who": ""} for i in range(10)]}}; json.dump(v, open(os.path.join(wd, "voice.json"), "w"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1920x1080:r=25", "-t", "10", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", os.path.join(wd, "film.mp4")], check=True)
    assert CF.cover_rows(stage_script()["rows"])[0] == 4      # near, and frightened
    from whatifs import clickrules as CK
    monkeypatch.setattr(CK, "on", lambda: False)      # this is the road of frames of the film (the drawn covers: tests/test_coverreal_27dec.py)
    got = CF.covers({"title": "Your Kettle Flew For 11 Days"}, stage_script(), wd); assert len(got) == CF.COVERS and all(Image.open(f).size == (1280, 720) for f in got) and got[0] != got[1]
