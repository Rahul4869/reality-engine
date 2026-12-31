"""JOB g19 (27 Dec 2026): towering low camera and unattended pipeline fixes."""
import json, math, pathlib, subprocess
import pytest

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
VIEWS = {
    "front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38},
    "left":  {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42},
    "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42},
}
STREET_VIEWS = {
    "front": {"p": [0.0, 1.5, 8.0], "look": [0.0, 1.2, 1.5], "fov": 42},
    "left":  {"p": [-4.5, 1.6, 6.0], "look": [0.5, 1.2, 1.5], "fov": 44},
    "right": {"p": [4.5, 1.6, 6.0], "look": [-0.5, 1.2, 1.5], "fov": 44},
}
ROOM_BOX = [-3.7, 3.7, 0, 2.9, 0, 6.4]


def js(expr, **data):
    code = f"import * as S from {json.dumps((S / 'shot.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def _pitch_deg(c):
    dx = c["look"][0] - c["p"][0]
    dy = c["look"][1] - c["p"][1]
    dz = c["look"][2] - c["p"][2]
    return math.degrees(math.atan2(dy, math.hypot(dx, dz)))


def _dist_to_box(p, b):
    mn, mx = b["min"], b["max"]
    cx = min(max(p[0], mn[0]), mx[0])
    cy = min(max(p[1], mn[1]), mx[1])
    cz = min(max(p[2], mn[2]), mx[2])
    return math.hypot(p[0] - cx, p[1] - cy, p[2] - cz)


def _proj_box(c, b, asp):
    mn, mx = b["min"], b["max"]
    pts = [
        [x, y, z]
        for x in (mn[0], mx[0])
        for y in (mn[1], mx[1])
        for z in (mn[2], mx[2])
    ]
    edges = [
        (0, 1), (2, 3), (4, 5), (6, 7),
        (0, 2), (1, 3), (4, 6), (5, 7),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    fx = c["look"][0] - c["p"][0]
    fy = c["look"][1] - c["p"][1]
    fz = c["look"][2] - c["p"][2]
    fn = math.hypot(fx, fy, fz) or 1.0
    fx, fy, fz = fx / fn, fy / fn, fz / fn
    w = math.hypot(fx, fz) or 1e-9
    rx, rz = -fz / w, fx / w
    ux, uy, uz = -rz * fy, w, rx * fy
    t = math.tan(math.radians(c["fov"]) / 2.0)

    def to_cam(pt):
        dx, dy, dz = pt[0] - c["p"][0], pt[1] - c["p"][1], pt[2] - c["p"][2]
        return (dx * rx + dz * rz, dx * ux + dy * uy + dz * uz, dx * fx + dy * fy + dz * fz)

    xs, ys = [], []
    near = 0.05
    for i, j in edges:
        a, b2 = to_cam(pts[i]), to_cam(pts[j])
        if a[2] < near and b2[2] < near:
            continue
        if a[2] < near:
            k = (near - a[2]) / (b2[2] - a[2])
            a = (a[0] + k * (b2[0] - a[0]), a[1] + k * (b2[1] - a[1]), near)
        elif b2[2] < near:
            k = (near - b2[2]) / (a[2] - b2[2])
            b2 = (b2[0] + k * (a[0] - b2[0]), b2[1] + k * (a[1] - b2[1]), near)
        for q in (a, b2):
            xs.append(0.5 + q[0] / (2.0 * q[2] * t * asp))
            ys.append(0.5 + q[1] / (2.0 * q[2] * t))
    if not xs:
        return None
    return [min(xs), max(xs), min(ys), max(ys)]


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_low_with_bus_danger_towers_over_hero(asp):
    bus = {
        "middle": [2.2, 1.45, 2.3],
        "height": 2.9, "width": 4.4, "depth": 2.4,
        "min": [0.0, 0.0, 1.1], "max": [4.4, 2.9, 3.5],
    }
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'hero', size: 'whole', move: 'still', from: 'low' };
          const people = { hero: { x: -0.75, z: 2.3 } };
          const things = { bus: D.bus };
          const g = S.choose(cam, D.views, people, things, D.asp);
          const c = S.camera(cam, D.views, people, things, D.asp, 0, null, g.pick);
          return { cam, c, hb: S.headBox(c, people.hero, D.asp) };
        })()""",
        views=STREET_VIEWS, asp=asp, bus=bus,
    )
    assert res["cam"].get("from") == "low" and not res["cam"].get("fromNote"), res["cam"]
    c, hb = res["c"], res["hb"]
    assert 0.2 <= c["p"][1] <= 0.4, c
    assert 48 <= c["fov"] <= 60, c
    pitch = _pitch_deg(c)
    assert 10 <= pitch <= 22, (pitch, c)
    d_feet = math.hypot(c["p"][0] - (-0.75), c["p"][1], c["p"][2] - 2.3)
    d_bus = _dist_to_box(c["p"], bus)
    assert 0.8 <= min(d_feet, d_bus) <= 1.6, (d_feet, d_bus, c)
    db = _proj_box(c, bus, asp)
    assert db is not None
    vis_h = min(1.0, db[3]) - max(0.0, db[2])
    assert vis_h >= 0.60, (vis_h, db, c)
    assert hb and hb[0] >= 0.02 and hb[1] <= 0.98 and hb[2] >= 0.0 and hb[3] <= 0.98, hb
    assert db[3] > hb[3], (db, hb)


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_low_alone_boss_towers(asp):
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'boss', size: 'whole', move: 'still', from: 'low' };
          const people = { boss: { x: 0.0, z: 2.0, eye: 1.59 } };
          const g = S.choose(cam, D.views, people, {}, D.asp, {}, [], null, D.box);
          const c = S.camera(cam, D.views, people, {}, D.asp, 0, null, g.pick, D.box);
          return { cam, c, hb: S.headBox(c, people.boss, D.asp), pb: S.personBox(c, people.boss, D.asp) };
        })()""",
        views=VIEWS, asp=asp, box=ROOM_BOX,
    )
    assert res["cam"].get("from") == "low" and not res["cam"].get("fromNote"), res["cam"]
    c, hb, pb = res["c"], res["hb"], res["pb"]
    assert 0.2 <= c["p"][1] <= 0.4, c
    assert 48 <= c["fov"] <= 60, c
    pitch = _pitch_deg(c)
    assert 10 <= pitch <= 22, (pitch, c)
    d_feet = math.hypot(c["p"][0] - 0.0, c["p"][1], c["p"][2] - 2.0)
    assert 0.8 <= d_feet <= 1.6, (d_feet, c)
    assert pb is not None
    vis_h = min(1.0, pb[3]) - max(0.0, pb[2])
    assert vis_h >= 0.60, (vis_h, pb, c)
    assert hb and hb[0] >= 0.02 and hb[1] <= 0.98 and hb[2] >= 0.0 and hb[3] <= 0.98, hb


# --- PART 2: 7 unattended-pipeline cause fixes (each seen RED before edit) ---
from whatifs import comicwrite as CW, stagerows as SR, stagewrite as SW


def test_c1_furnish_skips_missing_stage_things():
    lines = [
        CW.read_line({"say": "Walk out that door now.", "who": "boss", "place": "office"}),
        CW.read_line({"say": "Sit at the kitchen table.", "who": "Nina", "place": "kitchen"}),
    ]
    rooms = [{"place": "office", "set": "office"}, {"place": "kitchen", "set": "kitchen"}]
    r_off = SW.norm({"line": 0, "word": 0, "place": "office", "who": [{"person": "boss", "spot": "aisle"}]}, lines, rooms, {"boss"})
    r_kit = SW.norm({"line": 1, "word": 0, "place": "kitchen", "who": [{"person": "Nina", "spot": "left"}]}, lines, rooms, {"Nina"})
    assert "door" not in [t["what"] for t in r_off["things"]], r_off["things"]
    assert "table" not in [t["what"] for t in r_kit["things"]], r_kit["things"]


def test_c2_fill_drops_from_on_split_row():
    lines = [
        CW.read_line({"say": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen", "who": "hero", "place": "street"}),
    ]
    rooms = [{"place": "street", "set": "street"}]
    row = SW.norm({
        "line": 0, "word": 0, "place": "street",
        "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still", "from": "low"},
        "who": [{"person": "hero", "spot": "e", "action": "scared", "face": "scared"}],
    }, lines, rooms, {"hero"})
    out = SW.fill([row], lines, rooms)
    assert len(out) >= 2
    assert out[0]["camera"].get("from") == "low"
    assert all(r["camera"].get("from") is None for r in out[1:]), [r["camera"] for r in out]


def test_c3_run_settles_after_talk_no_jumps_or_collisions():
    lines = [
        CW.read_line({"say": "If I promise those numbers hold my clock hits zero.", "who": "hero", "place": "office"}),
        CW.read_line({"say": "Nobody reads page nine. Promise me by five now.", "who": "boss", "place": "office"}),
        CW.read_line({"say": "Walk out that door and you owe me the quarter.", "who": "boss", "place": "office"}),
    ]
    rooms = [{"place": "office", "set": "office"}]
    r0 = SW.norm({"line": 0, "word": 0, "place": "office", "camera": {"view": "front", "on": "all", "size": "whole"},
                  "who": [{"person": "hero", "spot": "clock", "to_spot": "front", "action": "walk_rec", "face": "scared"},
                          {"person": "boss", "spot": "desks", "action": "point", "target": "hero", "face": "angry"}]}, lines, rooms, {"hero", "boss"})
    r1 = SW.norm({"line": 1, "word": 0, "place": "office", "camera": {"view": "front", "on": "boss", "size": "whole", "from": "low"},
                  "who": [{"person": "boss", "spot": "desks", "to_spot": "aisle", "action": "walk_rec", "face": "angry"},
                          {"person": "hero", "spot": "front", "action": "listen", "face": "scared"}]}, lines, rooms, {"hero", "boss"})
    r2 = SW.norm({"line": 1, "word": 5, "place": "office", "camera": {"view": "right", "on": "boss", "size": "face"},
                  "who": [{"person": "boss", "spot": "aisle", "action": "talk", "face": "angry"},
                          {"person": "hero", "spot": "front", "action": "listen", "face": "scared"}]}, lines, rooms, {"hero", "boss"})
    r3 = SW.norm({"line": 2, "word": 0, "place": "office", "camera": {"view": "front", "on": "boss", "size": "waist"},
                  "who": [{"person": "boss", "spot": "aisle", "action": "point", "target": "hero", "face": "angry"},
                          {"person": "hero", "spot": "front", "action": "idle", "face": "scared"}]}, lines, rooms, {"hero", "boss"})
    out = SW._talk(SW.settle([r0, r1, r2, r3]), lines)
    faults = SW.hard_faults(out, lines, {"hero", "boss"}, rooms)
    assert not faults, faults


def test_c4_row_faults_rejects_single_person_crop_on_pair_deed():
    lines = [CW.read_line({"say": "Get back here you pawned the key!", "who": "Nina", "place": "street"})]
    rooms = [{"place": "street", "set": "street"}]
    row = SW.norm({
        "line": 0, "word": 0, "place": "street",
        "camera": {"view": "left", "on": "Nina", "size": "waist", "move": "still"},
        "who": [
            {"person": "Nina", "spot": "c", "action": "quarrel", "target": "hero", "face": "angry"},
            {"person": "hero", "spot": "f", "action": "quarrel", "target": "Nina", "face": "scared"},
        ],
    }, lines, rooms, {"Nina", "hero"})
    faults = SW.row_faults(row, lines, {"Nina", "hero"}, rooms)
    assert any("quarrel" in f or "two-person" in f or "both" in f for f in faults), faults


def test_c5_choose_16x9_avoids_other_person_blocking_subject_face():
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'boss', size: 'waist', move: 'still' };
          const people = {
            boss: { x: 0.0, z: 1.0, eye: 1.59 },
            hero: { x: 0.08, z: 2.2, eye: 1.49 },
          };
          // With before.sides preferring the front side, without screens() in 16:9 choose stays blocked
          const before = { sides: { 'boss|0|1|hero|0.08|2.2': false } };
          const g = S.choose(cam, D.views, people, {}, 16 / 9, before);
          const c = S.camera(cam, D.views, people, {}, 16 / 9, 0, null, g.pick);
          return { c, pick: g.pick, bad: g.bad, blocked: S.screens(c, people.hero, [people.boss.x, 1.59, people.boss.z], 16 / 9) };
        })()""",
        views=VIEWS,
    )
    assert not res["blocked"], res


def test_c6_paper_honors_explicit_at_spot_for_room_thing():
    paper_js = (S / "paper.js").read_text(encoding="utf-8")
    # When a row puts a built-in room thing (like bus in street) at an explicit spot (e.g. at: 'e'),
    # paper.js must reposition K.things[what].root to lies(s, what) rather than skipping it.
    assert "K.things?.[x.what]" in paper_js
    assert "x.at && K.spots?.[x.at]" in paper_js or "rec.at && K.spots?.[rec.at]" in paper_js


def test_c7_brief_warns_sound_big_deeds_pairs_and_faces_within_300_chars():
    base_len = 8322      # SHOTS on the joined head before this patch (8176) + the movement law of 27 Dec 2026 ("a movement must tell", 146 chars, joined later)
    assert len(SW.SHOTS) <= base_len + 300, f"brief grew by {len(SW.SHOTS) - base_len} chars (max 300)"
    sys_txt = SW.shots_system(["hero", "Nina", "boss"]).lower()
    assert "80" in sys_txt and "sound" in sys_txt, "brief must mention sound on deed rows"
    assert "two-person" in sys_txt and "all" in sys_txt and "whole" in sys_txt, "brief must state on: all, size: whole for two-person deeds"
    assert "exact" in sys_txt or "only the" in sys_txt or "worried" in sys_txt, "brief must warn against non-list face words"

def test_low_original_hill_bus_scene_towers_without_edge_clip():
    hill_views = {
        "front": {"p": [0.0, 1.7, 10.5], "look": [0.0, 1.4, 0.0], "fov": 46},
        "left":  {"p": [-7.0, 1.7, 8.8], "look": [1.5, 1.1, 1.2], "fov": 48},
        "right": {"p": [7.0, 1.7, 8.8], "look": [-1.5, 1.1, 1.2], "fov": 48},
    }
    bus = {
        "middle": [2.8, 1.4, 1.7],
        "height": 2.8, "width": 5.5, "depth": 2.2,
        "min": [0.05, 0.0, 0.6], "max": [5.55, 2.8, 2.8],
    }
    res = js(
        """(() => {
          const cam = { view: 'left', on: 'hero', size: 'whole', move: 'still', from: 'low' };
          const people = { hero: { x: -2.6, z: 1.6, to: { x: -1.4, z: 3.3 } } };
          const things = { bus: D.bus };
          const g = S.choose(cam, D.views, people, things, 16 / 9);
          const c = S.camera(cam, D.views, people, things, 16 / 9, 0, null, g.pick);
          const mid = { x: (-2.6 - 1.4) / 2, z: (1.6 + 3.3) / 2 };
          return { cam, c, hb0: S.headBox(c, people.hero, 16 / 9), hbm: S.headBox(c, mid, 16 / 9) };
        })()""",
        views=hill_views, bus=bus,
    )
    assert res["cam"].get("from") == "low" and not res["cam"].get("fromNote"), res["cam"]
    c, hb0, hbm = res["c"], res["hb0"], res["hbm"]
    assert 0.2 <= c["p"][1] <= 0.4, c
    assert 48 <= c["fov"] <= 60, c
    pitch = _pitch_deg(c)
    assert 10 <= pitch <= 22, (pitch, c)
    mid_pt = [-2.0, 0.0, 2.45]
    d_feet = min(
        math.hypot(c["p"][0] - (-2.6), c["p"][1], c["p"][2] - 1.6),
        math.hypot(c["p"][0] - mid_pt[0], c["p"][1], c["p"][2] - mid_pt[2]),
    )
    d_bus = _dist_to_box(c["p"], bus)
    assert 0.8 <= min(d_feet, d_bus) <= 1.6, (d_feet, d_bus, c)
    db = _proj_box(c, bus, 16 / 9)
    assert db is not None
    vis_h = min(1.0, db[3]) - max(0.0, db[2])
    vis_w = min(1.0, db[1]) - max(0.0, db[0])
    assert vis_h >= 0.60, (vis_h, db, c)
    assert vis_w >= 0.25, (vis_w, db, c)
    assert hb0 and hb0[0] >= 0.02 and hb0[1] <= 0.98 and hb0[2] >= 0.0 and hb0[3] <= 0.98, hb0
    assert hbm and hbm[0] >= 0.02 and hbm[1] <= 0.98 and hbm[2] >= 0.0 and hbm[3] <= 0.98, hbm
    assert db[3] > max(hb0[3], hbm[3]), (db, hb0, hbm)

def test_c8_thing_blocks_low_and_ordinary_camera_avoids_or_falls_back():
    # Bus parked directly between front camera and hero (like street row #23/#24/#25)
    bus = {
        "middle": [2.2, 1.45, 2.2],
        "height": 2.9, "width": 10.0, "depth": 2.4,
        "min": [-2.8, 0.0, 1.0], "max": [7.2, 2.9, 3.4],
    }
    views = {
        "front": {"p": [-0.4, 1.55, 9.2], "look": [-0.4, 1.6, 0.0], "fov": 42},
        "left":  {"p": [-5.0, 1.6, 8.2], "look": [2.0, 1.4, 1.0], "fov": 44},
        "right": {"p": [5.3, 1.6, 8.6], "look": [-2.2, 1.4, 1.0], "fov": 44},
    }
    res = js(
        """(() => {
          const people = { hero: { x: -3.6, z: 1.3 }, Nina: { x: 0.9, z: 1.3 } };
          const things = { bus: D.bus };
          const camLow = { view: 'front', on: 'hero', size: 'whole', move: 'still', from: 'low' };
          const gLow = S.choose(camLow, D.views, people, things, 16 / 9);
          const cLow = S.camera(camLow, D.views, people, things, 16 / 9, 0, null, gLow.pick);
          const camOrd = { view: 'front', on: 'hero', size: 'waist', move: 'still' };
          const gOrd = S.choose(camOrd, D.views, people, things, 16 / 9);
          const cOrd = S.camera(camOrd, D.views, people, things, 16 / 9, 0, null, gOrd.pick);
          const head = [people.hero.x, 1.493, people.hero.z];
          return {
            camLow, cLow,
            lowBlocked: typeof S.thingBlocks === 'function' ? S.thingBlocks(cLow, head, things) : true,
            cOrd,
            ordBlocked: typeof S.thingBlocks === 'function' ? S.thingBlocks(cOrd, head, things) : true,
          };
        })()""",
        views=views, bus=bus,
    )
    assert not res["lowBlocked"], res
    assert not res["ordBlocked"], res
