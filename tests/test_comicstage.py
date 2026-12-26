"""THE STAGE'S SHELL (26 Dec 2026): whatifs/comicstage.py turns the rows of a paper (whatifs/stagerows.py) into scene papers, has whatifs/stage/draw.mjs draw their frames, makes one file a scene and joins them. No browser here: `run_draw` is
planted and writes small grey pictures. Fake mode, no keys, no network."""
import json, os, subprocess
import pytest
from whatifs import comicstage as CG, stagerows as SR

def clock(n=6, words=4, w=0.5):
    """n lines of so many words, each w seconds."""
    ws, ls = [], []
    for i in range(n):
        ls.append({"first": len(ws), "last": len(ws) + words - 1, "who": "hero" if i % 2 else ""})
        for _ in range(words): ws.append({"w": "word", "t0": round(len(ws) * w, 3), "t1": round((len(ws) + 1) * w, 3)})
    return {"words": ws, "lines": ls}

def row(line, place="kitchen", **more):
    return dict({"line": line, "word": 0, "kind": "scene", "place": place, "light": "night", "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                 "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}], "things": [], "insert": None, "beats": [], "wants": "he must wait", "sound": ""}, **more)

ROWS = [row(0), row(1), row(2, "street"), row(3, "street"), row(4), row(5)]

@pytest.fixture
def drawn(monkeypatch):
    """The drawer planted: every asked frame is a small picture; asked = [(place, from, to)]."""
    from PIL import Image
    asked = []
    def run(paper, out, a, b, **k):
        p = json.load(open(paper, encoding="utf-8")); asked.append((p["place"], a, b)); os.makedirs(out, exist_ok=True)
        for n in range(a, b): Image.new("RGB", (1920, 1080), (40 + n % 90, 60, 90)).save(os.path.join(out, f"f{n:05d}.jpg"))
        json.dump({"0": {"life": 0.01}}, open(os.path.join(out, "notes.json"), "w")); return {"frames": b - a, "missing": 0, "restarts": 0, "black": 0}
    monkeypatch.setattr(CG, "run_draw", run); return asked

def seconds(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

def test_the_scenes_are_the_rows_in_a_row_with_one_place():
    assert CG.scenes(ROWS) == [[0, 1], [2, 3], [4, 5]]

def test_a_scene_paper_holds_its_shots_by_frame_and_who_speaks_when():
    """Frames are counted from the scene's own first frame; the first scene opens the film at frame 0, a shot ends where the next begins, the last at the clock's end."""
    p = CG.paper(ROWS, clock(), 1)
    assert (p["fps"], p["place"], p["frames"]) == (SR.FPS, "street", 100) and [(s["from"], s["to"]) for s in p["shots"]] == [(0, 50), (50, 100)]
    assert p["shots"][0]["camera"] == ROWS[2]["camera"] and p["shots"][1]["row"] == 3 and p["t0"] == 4.0
    assert [(w["who"], w["t0"], w["t1"]) for w in p["said"]][:1] == [("hero", 2.0, 2.5)] and all(w["who"] for w in p["said"])      # seconds inside the scene; the narrator moves no mouth
    json.dumps(p)

def test_the_film_is_as_long_as_the_clock_and_silent(tmp_path, drawn):
    out = str(tmp_path / "silent.mp4"); assert CG.film(ROWS, {}, clock(), out) == out
    assert abs(seconds(out) - 12.0) < 0.05 and drawn == [("kitchen", 0, 100), ("street", 0, 100), ("kitchen", 0, 100)]
    s = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip(); assert s == "video,1920,1080,25/1", s

def test_a_later_run_draws_only_what_is_not_there_or_changed(tmp_path, drawn):
    out = str(tmp_path / "silent.mp4"); CG.film(ROWS, {}, clock(), out); names = sorted(os.listdir(out + ".scenes")); drawn.clear()
    CG.film(ROWS, {}, clock(), out); assert drawn == [] and CG.LAST["kept"] == [0, 1, 2]
    new = [dict(r) for r in ROWS]; new[2] = row(2, "street", light="day"); CG.film(new, {}, clock(), out); assert drawn == [("street", 0, 100)] and CG.LAST["drawn"] == [1]
    now = sorted(os.listdir(out + ".scenes")); assert len([n for n in now if n.endswith(".mp4")]) == 3 and set(now) != set(names)

def test_a_changed_drawer_draws_everything_anew(tmp_path, drawn, monkeypatch):
    out = str(tmp_path / "silent.mp4"); CG.film(ROWS, {}, clock(), out); drawn.clear(); monkeypatch.setattr(CG, "stage_mark", lambda place: "another"); CG.film(ROWS, {}, clock(), out); assert len(drawn) == 3

def test_a_scene_that_stops_half_way_leaves_no_file_and_the_rest_stays(tmp_path, drawn, monkeypatch):
    good = CG.run_draw
    def run(paper, out, a, b, **k):
        if json.load(open(paper, encoding="utf-8"))["place"] == "street": raise CG.NotDrawn("12 frames are missing")
        return good(paper, out, a, b, **k)
    monkeypatch.setattr(CG, "run_draw", run); out = str(tmp_path / "silent.mp4")
    with pytest.raises(CG.NotDrawn, match="scene 1.*12 frames"): CG.film(ROWS, {}, clock(), out)
    left = os.listdir(out + ".scenes"); assert [n[:8] for n in left if n.endswith(".mp4")] == ["scene000"] and not [n for n in left if ".part" in n] and not os.path.exists(out)

def test_a_part_of_the_scenes_can_be_drawn_on_its_own_machine(tmp_path, drawn):
    """share=(k, n): the k-th of n machines draws its scenes only and joins nothing; the scenes are shared out by their length."""
    out = str(tmp_path / "silent.mp4"); assert CG.film(ROWS, {}, clock(), out, share=(0, 2)) == "" and CG.film(ROWS, {}, clock(), out, share=(1, 2)) == ""
    assert len(drawn) == 3 and not os.path.exists(out); drawn.clear(); assert CG.film(ROWS, {}, clock(), out) == out and drawn == []

def test_the_notes_of_the_drawer_are_kept_by_row(tmp_path, drawn):
    out = str(tmp_path / "silent.mp4"); notes = []; CG.film(ROWS, {}, clock(), out, notes=notes); assert CG.LAST["rows"]["2"] == {"life": 0.01}      # "0" in the scene's note = its first shot = row 2
    drawn.clear(); CG.film(ROWS, {}, clock(), out); assert CG.LAST["rows"]["2"] == {"life": 0.01}      # also for scenes that were kept

def test_the_drawer_is_asked_with_node_and_its_last_line_is_read(tmp_path, monkeypatch):
    seen = []
    class R: returncode = 0; stdout = 'GPU x\nbrowser 0 starts again at frame 4: its drawing engine was lost\n{"frames":50,"missing":0,"restarts":1,"black":0,"seconds":9,"why":""}\n'; stderr = ""
    monkeypatch.setattr(CG.subprocess, "run", lambda cmd, **k: seen.append((cmd, k)) or R()); monkeypatch.setattr(CG, "ready", lambda: None)
    got = CG.run_draw("p.json", str(tmp_path / "o"), 0, 50); assert got["restarts"] == 1 and seen[0][0][0] == "node" and seen[0][0][1].replace("\\", "/").endswith("whatifs/stage/draw.mjs") and {"paper=p.json", "from=0", "to=50"} <= set(seen[0][0]) and seen[0][1].get("timeout")
    R.returncode = 1; R.stdout = '{"frames":38,"missing":12,"restarts":13,"black":0,"seconds":9,"why":"too many starts"}\n'
    with pytest.raises(CG.NotDrawn, match="12 frames are missing.*too many starts"): CG.run_draw("p.json", str(tmp_path / "o"), 0, 50)
    R.returncode = 0; R.stdout = '{"frames":50,"missing":0,"restarts":0,"black":3,"seconds":9,"why":""}\n'
    with pytest.raises(CG.NotDrawn, match="3 black"): CG.run_draw("p.json", str(tmp_path / "o"), 0, 50)

def test_a_machine_without_node_or_three_says_so_plainly(monkeypatch):
    monkeypatch.setattr(CG.shutil, "which", lambda n: None)
    with pytest.raises(CG.NotDrawn, match="node"): CG.ready()

def test_what_the_library_lacks_is_said_once(tmp_path, drawn, monkeypatch):
    """The drawer puts a stand-in where a deed or a thing is missing and names it beside its notes: that goes into the film's notes, never lost and never a crash."""
    good = CG.run_draw
    def run(paper, out, a, b, **k): got = good(paper, out, a, b, **k); json.dump({"0": {"life": 0.01}, "lacks": {"deed hug": 1}}, open(os.path.join(out, "notes.json"), "w")); return got
    monkeypatch.setattr(CG, "run_draw", run); out = str(tmp_path / "silent.mp4")
    for _ in range(2): notes = []; CG.film(ROWS[:4], {}, clock(4), out, notes=notes); assert notes == ["the stage lacks deed hug"] and CG.LAST["rows"]["2"] == {"life": 0.01}

def test_the_eyes_alone_fill_the_picture_at_most_once_in_two_minutes():
    """A shot of the eyes cuts chin and hair: a word of its own, rare. The next one within two minutes is drawn as a face; the rows themselves stay as written."""
    eyes = {"view": "front", "on": "hero", "size": "eyes", "move": "still"}; rows = [row(i, camera=dict(eyes)) for i in range(6)]
    size = lambda ck: [s["camera"]["size"] for s in CG.paper(rows, ck, 0)["shots"]]
    assert size(clock()) == ["eyes"] + ["face"] * 5 and rows[1]["camera"]["size"] == "eyes" and size(clock(w=10.0)) == ["eyes", "face", "face", "eyes", "face", "face"]

def test_the_drawer_is_given_the_set_the_scenes_are_cut_by_the_storys_place():
    """Job 87 D: a row's "set" is the room that is drawn and whose change draws the scene anew; two places of the story in one set stay two scenes."""
    rows = [row(0, "the shop", set="hall"), row(1, "the yard", set="hall"), row(2, "kitchen")]
    assert CG.scenes(rows) == [[0], [1], [2]] and [CG.paper(rows, clock(3), k)["place"] for k in range(3)] == ["hall", "hall", "kitchen"]
    assert CG.files(rows, clock(3))[0].split("_")[1] != CG.files([row(0, "the shop", set="office")] + rows[1:], clock(3))[0].split("_")[1]

def test_a_scene_that_lacked_its_place_or_a_spot_is_a_fault_of_the_film_by_scene(tmp_path, drawn, monkeypatch):
    """Job 87 E: the drawer draws a plain stand-in (the kitchen) where it lacks a place or a spot; that film is wrong, so it is kept by scene, goes into the record and the check fails it."""
    from whatifs import comiccheck as CC, comicfilm as CF
    good = CG.run_draw
    def run(paper, out, a, b, **k):
        got = good(paper, out, a, b, **k)
        if json.load(open(paper, encoding="utf-8"))["place"] == "street": json.dump({"0": {"life": 0.01}, "lacks": {"place street": 1, "spot roof": 1, "deed hug": 1}}, open(os.path.join(out, "notes.json"), "w"))
        return got
    monkeypatch.setattr(CG, "run_draw", run); out = str(tmp_path / "silent.mp4")
    for _ in range(2): CG.film(ROWS, {}, clock(), out); assert CG.LAST["lacks"] == {"2": ["place street", "spot roof"]}      # also when the scene was kept
    rec = CF.record({"plan": {}, "id": "SC1", "title": "t"}, {"drawer": "stage", "lines": [], "rows": ROWS}, {"seconds": 12.0, "clock": clock()}, {"sounds": [], "missed": []})
    assert rec["lacks"] == CG.LAST["lacks"]
    got = CC.lack_faults(rec); assert [(f, m) for f, m in got] == [("at 4 s: the stage lacks place street, spot roof: the scene of row 2 is drawn as something else", None)]
    CG.film(ROWS[:2], {}, clock(2), str(tmp_path / "other.mp4")); assert CG.LAST["lacks"] == {}
