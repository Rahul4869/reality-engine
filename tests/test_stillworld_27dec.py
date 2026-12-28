"""STILL WORLD (27 Dec 2026): a row may stop time for everybody but its own actors. Made-up street rows; the pixel tests draw with the stage's own drawer where a browser is."""
import json, os, pathlib, shutil, subprocess, tempfile
import pytest
from PIL import Image
from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as ST

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "whatifs" / "stage"
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

def line(place, who=""):
    return CW.read_line({"say": "hero waits here for nina and then goes home now", "who": who, "place": place})

def rooms(*places):
    return [{"place": p, "set": p} for p in places]

def mkrow(line_i, place, who=None, **kw):
    spot = SR.spots_of(place)[0]
    r = {"line": line_i, "word": 0, "kind": "scene", "place": place, "light": "day",
         "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"},
         "who": who or [{"person": "hero", "spot": spot, "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
         "things": [], "insert": None, "beats": [], "wants": "he waits", "sound": ""}
    r.update(kw)
    return r

def normed(line_i, place, **kw):
    return ST.norm(mkrow(line_i, place, **kw), [line(place)], rooms(place), {"hero", "nina"})

def test_norm_takes_still_world_and_nothing_else():
    assert normed(0, "street", still_world=True)["still_world"] is True
    assert "still_world" not in normed(0, "street")
    assert "still_world" not in normed(0, "street", still_world=False)
    assert "still_world" not in normed(0, "street", still_world="yes")
    assert "still_world" in SR.OPTIONAL

def test_the_writer_is_told_what_still_world_means():
    s = ST.shots_system({"hero", "nina"})
    assert '"still_world": true = time stands still for everybody and everything but the persons of who that have an action or a walk of their own in this row' in s

def test_the_fault_between_two_still_rows_of_one_scene():
    lines = [line("street"), line("square"), line("street")]
    R = rooms("street", "square")
    people = {"hero", "nina"}
    a = ST.norm(mkrow(0, "street", still_world=True), lines, R, people)
    b = ST.norm(mkrow(1, "square", crowd=[{"n": 3, "deed": "walk_by"}]), lines, R, people)
    c = ST.norm(mkrow(2, "street", still_world=True), lines, R, people)
    got = ST.faults([a, b, c], lines, people, R)
    assert any("the world stands still, but row 1 moves" in f for f in got), got
    b2 = ST.norm(mkrow(1, "square", still_world=True, crowd=[{"n": 3, "deed": "walk_by"}]), lines, R, people)
    assert not any("the world stands still" in f for f in ST.faults([a, b2, c], lines, people, R))
    lines2 = [line("street"), line("kitchen"), line("street")]
    d = ST.norm(mkrow(1, "kitchen", crowd=[]), lines2, [{"place": "kitchen", "set": "kitchen"}] + R, people)
    assert not any("the world stands still" in f for f in ST.faults([a, d, c], lines2, people, [{"place": "kitchen", "set": "kitchen"}] + R))

def clock(lines):
    words, out = [], []
    for who, secs in lines:
        n = max(1, round(secs))
        first = len(words)
        for k in range(n):
            t0 = words[-1]["t1"] if words else 0.0
            words.append({"w": "word", "t0": t0, "t1": round(t0 + secs / n, 3)})
        out.append({"first": first, "last": len(words) - 1, "who": who})
    return {"words": words, "lines": out}

def walkers():
    return [{"person": "hero", "spot": "a", "to_spot": "f", "action": "walk", "target": None, "faces": "you", "face": "calm", "holds": None},
            {"person": "nina", "spot": "e", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}]

def street_rows(still, two_cameras=False):
    ck = clock([("", 2.0), ("", 2.0)] if two_cameras else [("", 4.0)])
    dog = [{"animal": "dog", "action": "walk", "from": "b", "to": "f"}]
    kw = {"still_world": True} if still else {}
    r0 = mkrow(0, "street", who=walkers(), animals=dog, **kw)
    if two_cameras:
        r1 = mkrow(1, "street", who=walkers(), animals=dog, camera={"view": "left", "on": "all", "size": "whole", "move": "still"}, **kw)
        return [r0, r1], ck
    return [r0], ck

def test_paper_holds_one_moment_for_a_run_and_the_still_people():
    rows, ck = street_rows(True, two_cameras=True)
    p = CG.paper(rows, ck, 0)
    a, b = p["shots"]
    assert a["still_world"] is True and b["still_world"] is True
    assert a["still_at"] == b["still_at"] == a["from"]
    assert a["still_free"] == ["nina"] and b["still_free"] == ["nina"]
    rows, ck = street_rows(False, two_cameras=True)
    p = CG.paper(rows, ck, 0)
    assert all("still_at" not in s and "still_free" not in s for s in p["shots"])

def browser():
    exe = os.environ.get("CHROME") or next((p for p in BROWSERS if os.path.exists(p)), None)
    if not shutil.which("node") or not (S / "node_modules" / "three").is_dir() or not exe:
        pytest.skip("no browser: the drawn still world is NOT checked")
    return exe

def draw_frames(tmp, name, rows, ck, frames):
    sheet = CG.paper(rows, ck, 0)
    for s in sheet["shots"]:
        for k in ("push", "cam_move", "protect"):
            s.pop(k, None)
    folder = tmp / name; folder.mkdir(parents=True, exist_ok=True)
    jsfile = folder / "paper.json"; out = folder / "frames"
    jsfile.write_text(json.dumps(sheet), encoding="utf-8")
    cmd = ["node", str(S / "draw.mjs"), f"paper={jsfile}", f"out={out}", "from=0", f"to={sheet['frames']}",
           "procs=1", "limit=900", "w=480", "h=270", "at=" + ",".join(str(f) for f in frames)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=str(ROOT))
    assert r.returncode == 0, (r.stdout + r.stderr)[-1800:]
    return {f: out / f"f{f:05d}.jpg" for f in frames}

def hero_boxes(paths):
    """The hero's box in each picture (from his green cardigan: head above it, legs below, a swinging arm in front) and his shadow's box on the ground."""
    boxes = []
    for path in paths:
        im = Image.open(path).convert("RGB"); px = im.load(); w, h = im.size
        gx, gy = [], []
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                if 60 < g < 190 and g > r + 22 and g > b + 30 and r < 175:
                    gx.append(x); gy.append(y)
        assert gx, f"no hero cardigan found in {path}"
        x0, x1, y0, y1 = min(gx), max(gx), min(gy), max(gy); th = y1 - y0; cx = (x0 + x1) / 2
        feet, top, height = y1 + 1.9 * th, y0 - 1.0 * th, (y1 + 1.9 * th) - (y0 - 1.0 * th)
        boxes.append((cx - 0.32 * height, cx + 0.55 * height, top, feet + 0.15 * height))
        boxes.append((cx - 0.95 * height, cx + 0.55 * height, feet - 0.05 * height, feet + 0.42 * height))
    return boxes

def diffs_outside(a, b):
    """Changed blocks (a quarter size, so the drawer's ink jitter blends away) inside and outside the hero's boxes."""
    ia = Image.open(a).convert("RGB").resize((120, 68)); ib = Image.open(b).convert("RGB").resize((120, 68))
    pa, pb = ia.load(), ib.load()
    boxes = hero_boxes([a, b])
    inside = outside = 0
    for y in range(68):
        for x in range(120):
            d = max(abs(int(pa[x, y][c]) - int(pb[x, y][c])) for c in range(3))
            if d <= 18: continue
            if any(x0 / 4 <= x <= x1 / 4 and y0 / 4 <= y <= y1 / 4 for x0, x1, y0, y1 in boxes): inside += 1
            else: outside += 1
    return inside, outside

@pytest.fixture(scope="module")
def drawn():
    browser()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="stillworld_"))      # the proof's serial runner gives no tmp_path_factory
    still_rows, ck = street_rows(True)
    move_rows, _ = street_rows(False)
    two_rows, ck2 = street_rows(True, two_cameras=True)
    return {"still": draw_frames(tmp, "still", still_rows, ck, [25, 75]),
            "move": draw_frames(tmp, "move", move_rows, ck, [25, 75]),
            "two": draw_frames(tmp, "two", two_rows, ck2, [25, 49, 51, 99])}

def test_two_seconds_apart_only_the_hero_moves(drawn):
    inside, outside = diffs_outside(drawn["still"][25], drawn["still"][75])
    assert inside > 50, inside
    assert outside <= 3, outside

def test_without_still_world_the_crowd_goes_on_as_before(drawn):
    inside, outside = diffs_outside(drawn["move"][25], drawn["move"][75])
    assert outside > 20, outside

def test_two_cameras_hold_the_same_moment(drawn):
    for a, b in ((25, 49), (51, 99)):
        inside, outside = diffs_outside(drawn["two"][a], drawn["two"][b])
        assert outside <= 3, (a, b, outside)
