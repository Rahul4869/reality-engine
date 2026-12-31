"""JOB g18 (27 Dec 2026): camera.from places (low, high, eyes_of, past) in shot.js, stagerows.py, stagewrite.py, comicstage.py."""
import json, math, pathlib, subprocess
import pytest
from whatifs import comicstage as CST, comicwrite as CW, stagerows as SR, stagewrite as ST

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
HERO, NINA = {"x": -0.1, "z": 1.0}, {"x": 2.4, "z": 2.5}
ROOM_BOX = [-3.7, 3.7, 0, 2.9, 0, 6.4]

# Baseline camera numbers captured on base commit 78f0f4c3 before any change to shot.js
BASELINE = [
    {"tall": 1.34, "p": [0.06272869354796884, 1.42, 3.4951733010688555], "look": [-0.1, 1.27, 1], "fov": 30},
    {"tall": 0.92, "p": [-1.439319859151476, 1.477, 2.699905975076873], "look": [-0.1, 1.457, 1], "fov": 24},
    {"tall": 2.5943009149137426, "p": [0.41511627906976745, 1.3, 5.699999999999999], "look": [1.15, 0.93, 1.75], "fov": 40.57434970358201},
    {"tall": 0.55, "p": [0.4130746403918012, 1.042938703851377, 2.6879799146453838], "look": [0.5, 0.9, 1.5], "fov": 26},
    {"tall": 1.45, "p": [0.07608701913772747, 1.4525000000000001, 3.700000960111821], "look": [-0.1, 1.3725, 1], "fov": 30},
    {"tall": 2.2375133271336702, "p": [-0.2061541896654997, 1.42, 5.699999999999999], "look": [1.15, 1.27, 1.75], "fov": 32.224858049961384},
]


def js(expr, **data):
    code = f"import * as S from {json.dumps((S / 'shot.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def test_baseline_rows_without_from_are_unchanged():
    cases = [
        {"cam": {"view": "front", "on": "hero", "size": "waist", "move": "still"}, "people": {"hero": HERO}, "things": {}, "asp": 16 / 9, "k": 0},
        {"cam": {"view": "left", "on": "hero", "size": "face", "move": "still"}, "people": {"hero": HERO}, "things": {}, "asp": 16 / 9, "k": 0},
        {"cam": {"view": "right", "on": "all", "size": "whole", "move": "push_in"}, "people": {"hero": HERO, "nina": NINA}, "things": {}, "asp": 16 / 9, "k": 0.5},
        {"cam": {"view": "front", "on": "cup", "size": "thing", "move": "still"}, "people": {"hero": HERO}, "things": {"cup": [0.5, 0.9, 1.5]}, "asp": 16 / 9, "k": 0},
        {"cam": {"view": "front", "on": "hero", "size": "waist", "move": "still"}, "people": {"hero": HERO}, "things": {}, "asp": 9 / 16, "k": 0},
        {"cam": {"view": "front", "on": "all", "size": "waist", "move": "round"}, "people": {"hero": HERO, "nina": NINA}, "things": {}, "asp": 16 / 9, "k": 0.4},
    ]
    got = js("D.cases.map(c => S.camera(c.cam, D.views, c.people, c.things, c.asp, c.k))", cases=cases, views=VIEWS)
    assert got == BASELINE


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_low_place_height_upward_look_and_moves(asp):
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'hero', size: 'whole', move: 'push_in', from: 'low' };
          const people = { hero: { x: 0.0, z: 2.3 } };
          const g = S.choose(cam, D.views, people, {}, D.asp);
          const c0 = S.camera(cam, D.views, people, {}, D.asp, 0, null, g.pick);
          const c1 = S.camera(cam, D.views, people, {}, D.asp, 1, null, g.pick);
          return { cam, g, c0, c1, b0: S.headBox(c0, people.hero, D.asp), b1: S.headBox(c1, people.hero, D.asp) };
        })()""",
        views=STREET_VIEWS, asp=asp,
    )
    assert res["cam"].get("from") == "low" and not res["cam"].get("fromNote")
    for c, b in ((res["c0"], res["b0"]), (res["c1"], res["b1"])):
        assert 0.12 <= c["p"][1] <= 0.45, c
        assert c["look"][1] > c["p"][1] + 0.35, c
        assert b and b[0] >= 0.02 and b[1] <= 0.98 and b[2] >= 0.0 and b[3] <= 0.99, b
    # push_in gets nearer from k=0 to k=1
    d0 = math.hypot(res["c0"]["p"][0] - res["c0"]["look"][0], res["c0"]["p"][2] - res["c0"]["look"][2])
    d1 = math.hypot(res["c1"]["p"][0] - res["c1"]["look"][0], res["c1"]["p"][2] - res["c1"]["look"][2])
    assert d1 < d0 or res["c1"]["fov"] < res["c0"]["fov"]


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_high_place_outdoors_and_indoors(asp):
    out = js(
        """(() => {
          const cam = { view: 'front', on: 'hero', size: 'whole', move: 'still', from: 'high' };
          const people = { hero: { x: 0.0, z: 2.3 } };
          const g = S.choose(cam, D.views, people, {}, D.asp);
          const c = S.camera(cam, D.views, people, {}, D.asp, 0, null, g.pick);
          return { cam, c, b: S.headBox(c, people.hero, D.asp) };
        })()""",
        views=STREET_VIEWS, asp=asp,
    )
    assert out["cam"].get("from") == "high" and not out["cam"].get("fromNote")
    assert 2.8 <= out["c"]["p"][1] <= 4.5, out["c"]
    assert out["c"]["p"][1] - out["c"]["look"][1] >= 1.5, out["c"]
    assert out["b"] and out["b"][0] >= 0.02 and out["b"][1] <= 0.98 and out["b"][3] <= 0.98

    ind = js(
        """(() => {
          const cam = { view: 'front', on: 'hero', size: 'whole', move: 'still', from: 'high' };
          const people = { hero: { x: 0.0, z: 2.0 } };
          const g = S.choose(cam, D.views, people, {}, D.asp, {}, [], null, D.box);
          const c = S.camera(cam, D.views, people, {}, D.asp, 0, null, g.pick, D.box);
          return { cam, c, leaves: S.leavesRoom(c, D.box, D.asp), b: S.headBox(c, people.hero, D.asp) };
        })()""",
        views=VIEWS, asp=asp, box=ROOM_BOX,
    )
    assert ind["cam"].get("from") == "high" and not ind["cam"].get("fromNote")
    assert 2.2 <= ind["c"]["p"][1] < ROOM_BOX[3], ind["c"]
    assert not ind["leaves"]
    assert ind["b"] and ind["b"][0] >= 0.02 and ind["b"][1] <= 0.98 and ind["b"][3] <= 0.99


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_eyes_of_place_eye_height_and_target_framed(asp):
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'nina', size: 'face', move: 'still', from: 'eyes_of', whose: 'hero' };
          const people = { hero: { x: 0.0, z: 3.1, look: Math.PI }, nina: { x: 0.0, z: 1.5, look: 0 } };
          const g = S.choose(cam, D.views, people, {}, D.asp);
          const c = S.camera(cam, D.views, people, {}, D.asp, 0, null, g.pick);
          return { cam, c, b: S.headBox(c, people.nina, D.asp) };
        })()""",
        views=VIEWS, asp=asp,
    )
    assert res["cam"].get("from") == "eyes_of" and not res["cam"].get("fromNote")
    assert abs(res["c"]["p"][1] - 1.493) < 0.16, res["c"]
    assert math.hypot(res["c"]["p"][0] - 0.0, res["c"]["p"][2] - 3.1) < 0.35, res["c"]
    assert res["b"] and res["b"][0] >= 0.02 and res["b"][1] <= 0.98 and res["b"][2] >= 0.0 and res["b"][3] <= 0.99


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_past_place_thing_and_person_at_edge(asp):
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'girl', size: 'waist', move: 'still', from: 'past', past: 'cake' };
          const people = { girl: { x: -0.4, z: 1.6, look: 0.6 }, hero: { x: 1.2, z: 2.3, look: -2.5 } };
          const things = { cake: [0.35, 1.35, 2.35] };
          const g = S.choose(cam, D.views, people, things, D.asp);
          const c = S.camera(cam, D.views, people, things, D.asp, 0, null, g.pick);
          return { cam, c, bg: S.headBox(c, people.girl, D.asp), fg: S.pointBox(c, things.cake, D.asp, 0.14) };
        })()""",
        views=STREET_VIEWS, asp=asp,
    )
    assert res["cam"].get("from") == "past" and not res["cam"].get("fromNote")
    fg, bg = res["fg"], res["bg"]
    assert fg and bg
    # foreground cut off at one edge, 20 to 35 per cent of width visible
    left_cut = fg[0] < 0 and 0.18 <= fg[1] <= 0.38
    right_cut = fg[1] > 1 and 0.62 <= fg[0] <= 0.82
    assert left_cut or right_cut, fg
    assert bg[0] >= 0.02 and bg[1] <= 0.98 and bg[2] >= 0.0 and bg[3] <= 0.99, bg


def test_fallback_when_place_fails_reports_fromNote():
    res = js(
        """(() => {
          const cam = { view: 'front', on: 'hero', size: 'waist', move: 'still', from: 'low' };
          const people = { hero: { x: 0.0, z: 2.0 } };
          const blocks = (e) => e.p[1] < 0.6;
          const g = S.choose(cam, D.views, people, {}, 16/9, {}, [], blocks);
          const c = S.camera(cam, D.views, people, {}, 16/9, 0, null, g.pick);
          return { cam, c };
        })()""",
        views=VIEWS,
    )
    assert "from" not in res["cam"]
    assert res["cam"].get("fromNote") and "low" in res["cam"]["fromNote"]
    assert res["c"]["p"][1] > 1.0


def test_stagerows_and_stagewrite_words_and_row_faults():
    assert SR.WORDS.get("from") == ("low", "high", "eyes_of", "past")
    sys_txt = ST.shots_system({"hero", "Nina"})
    for w in ("low", "high", "eyes_of", "past", "whose"):
        assert w in sys_txt

    lines = [CW.read_line({"say": "hero stands in the kitchen and looks", "who": "hero", "place": "kitchen", "face": "calm"})]
    rooms = [{"place": "kitchen", "set": "kitchen"}]
    base = {
        "line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day",
        "camera": {"view": "front", "on": "Nina", "size": "waist", "move": "still", "from": "eyes_of", "whose": "hero"},
        "who": [
            {"person": "hero", "spot": "left", "action": "listen", "face": "calm"},
            {"person": "Nina", "spot": "right", "action": "talk", "face": "angry"},
        ],
        "things": [{"what": "mug", "at": "counter"}],
        "beats": [], "wants": "he wants her to stay", "sound": "",
    }
    r = ST.norm(base, lines, rooms, {"hero", "Nina"})
    assert r["camera"]["from"] == "eyes_of" and r["camera"]["whose"] == "hero"
    assert ST.row_faults(r, lines, {"hero", "Nina"}, rooms) == []

    # invalid from word
    bad1 = ST.norm(dict(base, camera={"view": "front", "on": "Nina", "size": "waist", "move": "still", "from": "ceiling"}), lines, rooms, {"hero", "Nina"})
    assert any("from" in f for f in ST.row_faults(bad1, lines, {"hero", "Nina"}, rooms))

    # eyes_of missing whose
    bad2 = ST.norm(dict(base, camera={"view": "front", "on": "Nina", "size": "waist", "move": "still", "from": "eyes_of"}), lines, rooms, {"hero", "Nina"})
    assert any("whose" in f for f in ST.row_faults(bad2, lines, {"hero", "Nina"}, rooms))

    # past missing past
    bad3 = ST.norm(dict(base, camera={"view": "front", "on": "Nina", "size": "waist", "move": "still", "from": "past"}), lines, rooms, {"hero", "Nina"})
    assert any("past" in f for f in ST.row_faults(bad3, lines, {"hero", "Nina"}, rooms))

    # hands must be seen: eyes_of hides hero whose hands hold/do something
    bad4 = ST.norm(dict(base, who=[
        {"person": "hero", "spot": "left", "action": "hold", "holds": "cup", "face": "calm"},
        {"person": "Nina", "spot": "right", "action": "talk", "face": "angry"},
    ]), lines, rooms, {"hero", "Nina"})
    assert any("hand" in f.lower() for f in ST.row_faults(bad4, lines, {"hero", "Nina"}, rooms))

    # comicstage.paper normalizes camera.past thing alias
    p_row = ST.norm(dict(base, camera={"view": "front", "on": "Nina", "size": "waist", "move": "still", "from": "past", "past": "mug"}), lines, rooms, {"hero", "Nina"})
    assert p_row["camera"]["past"] == "cup"


def test_whole_film_law_and_targeted_row_suggestions():
    lines = [
        CW.read_line({"say": "a bus comes fast down the road", "who": "hero", "place": "street", "face": "scared"}),
        CW.read_line({"say": "he stands alone in the empty evening street", "who": "hero", "place": "street", "face": "sad"}),
        CW.read_line({"say": "she looks straight at him and says no", "who": "Nina", "place": "street", "face": "angry"}),
        CW.read_line({"say": "he watches her reach for the lost cake", "who": "hero", "place": "street", "face": "sly"}),
    ] * 5  # 20 lines
    rooms = [{"place": "street", "set": "street"}]
    rows = []
    for i, l in enumerate(lines):
        who = [{"person": "hero", "spot": "a", "to_spot": None, "action": "scared" if i % 4 == 0 else "idle", "target": None, "faces": "Nina" if i % 4 >= 2 else "you", "face": l["face"], "holds": None}]
        if i % 4 >= 2:
            who.append({"person": "Nina", "spot": "b", "to_spot": None, "action": "talk", "target": None, "faces": "hero", "face": "angry", "holds": None})
        rows.append(ST.norm({
            "line": i, "word": 0, "kind": "scene", "place": "street", "light": "evening" if i % 4 == 1 else "day",
            "camera": {"view": ("front", "left", "right")[i % 3], "on": "hero", "size": "waist", "move": "still"},
            "who": who, "things": [{"what": "cake", "at": "bin"}] if i % 4 == 3 else [],
            "beats": [], "wants": "danger" if i % 4 == 0 else "alone" if i % 4 == 1 else "watched" if i % 4 == 3 else "she tells him no", "sound": "",
        }, lines, rooms, {"hero", "Nina"}))

    # Below 35% inside and below 15% from -> faults name specific candidate rows
    F = ST.from_faults(rows, lines)
    assert F and any("35" in f or "inside" in f for f in F) and any("15" in f or "from" in f for f in F)
    assert any("row " in f for f in F)

    # Never more than two rows with the same from in a row (hard_faults)
    rows3 = [dict(r, camera=dict(r["camera"])) for r in rows]
    for i in (0, 1, 2):
        rows3[i]["camera"]["from"] = "low"
    hf = ST.hard_faults(rows3, lines, {"hero", "Nina"}, rooms)
    assert any("row 2:" in f and "low" in f for f in hf), hf


def _proj(c, pt, asp):
    p, l = c["p"], c["look"]
    f = [b - a for a, b in zip(p, l)]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    r = [-f[2], 0, f[0]]
    rn = math.hypot(r[0], r[2])
    r = [v / rn for v in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    d = [a - b for a, b in zip(pt, p)]
    dot = lambda a, b: sum(i * j for i, j in zip(a, b))
    h = math.tan(math.radians(c["fov"] / 2)) * dot(d, f)
    return dot(d, r) / h / asp, dot(d, u) / h


def test_small_thing_box_gives_exact_same_camera_as_before():
    plain = js(
        "S.camera({ view: 'front', on: 'cup', size: 'thing', move: 'still' }, D.views, { hero: D.hero }, { cup: [0.5, 0.9, 1.5] }, 16/9)",
        views=VIEWS, hero=HERO,
    )
    boxed = js(
        "S.camera({ view: 'front', on: 'cup', size: 'thing', move: 'still' }, D.views, { hero: D.hero }, { cup: { middle: [0.5, 0.9, 1.5], height: 0.25, width: 0.18 } }, 16/9)",
        views=VIEWS, hero=HERO,
    )
    assert boxed == plain


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_large_thing_2m_high_is_whole_in_picture(asp):
    c = js(
        "S.camera({ view: 'front', on: 'ladder', size: 'thing', move: 'still' }, D.views, {}, { ladder: { middle: [0.0, 1.0, 1.5], height: 2.0, width: 0.5 } }, D.asp)",
        views=STREET_VIEWS, asp=asp,
    )
    _, y_bot = _proj(c, [0.0, 0.0, 1.5], asp)
    _, y_top = _proj(c, [0.0, 2.0, 1.5], asp)
    assert -0.95 < y_bot < y_top < 0.95, (c, y_bot, y_top)
    span_y = (y_top - y_bot) / 2.0
    assert 0.50 <= span_y <= 0.85, (c, span_y)


@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_large_thing_4m_wide_is_whole_in_picture(asp):
    c = js(
        "S.camera({ view: 'front', on: 'bus', size: 'thing', move: 'still' }, D.views, {}, { bus: { middle: [0.0, 1.2, 1.5], height: 2.2, width: 4.0 } }, D.asp)",
        views=STREET_VIEWS, asp=asp,
    )
    x_l, _ = _proj(c, [-2.0, 1.2, 1.5], asp)
    x_r, _ = _proj(c, [2.0, 1.2, 1.5], asp)
    _, y_b = _proj(c, [0.0, 0.1, 1.5], asp)
    _, y_t = _proj(c, [0.0, 2.3, 1.5], asp)
    assert -0.95 < x_l < x_r < 0.95, (c, x_l, x_r)
    assert -0.95 < y_b < y_t < 0.95, (c, y_b, y_t)

@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
def test_thing_035m_high_and_4m_wide_is_framed_as_before(asp):
    plain = js(
        "S.camera({ view: 'front', on: 'plank', size: 'thing', move: 'still' }, D.views, {}, { plank: [0.0, 0.2, 1.5] }, D.asp)",
        views=STREET_VIEWS, asp=asp,
    )
    boxed = js(
        "S.camera({ view: 'front', on: 'plank', size: 'thing', move: 'still' }, D.views, {}, { plank: { middle: [0.0, 0.2, 1.5], height: 0.35, width: 4.0 } }, D.asp)",
        views=STREET_VIEWS, asp=asp,
    )
    assert boxed == plain
