"""PAINTED SKINS (27 Dec 2026): a place of our stage may carry a painted front, a painted distance and a painted ground; our figures act before them. A file that is missing leaves the place as it was. See docs/CURRENT/SYSTEM.md."""
import pathlib
import json, pathlib, re, shutil, subprocess
import pytest

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
src = lambda n: (S / n).read_text(encoding="utf-8")
def node(code):
    if not shutil.which("node"): pytest.skip("no node here")
    r = subprocess.run(["node", "--input-type=module", "-e", "import * as P from './skinplan.js'; console.log(JSON.stringify((() => {" + code + "})()))"], cwd=S, capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-600:]; return json.loads(r.stdout)

def test_a_front_is_as_long_as_asked_and_its_copies_meet_without_a_seam():
    q = node("return P.panels({ w: 22, h: 11.5, n: 3 });"); q.sort(key=lambda p: p["x"][0]); assert len(q) == 3 and q[0]["x"][0] == -33 and q[-1]["x"][1] == 33
    for a, b in zip(q, q[1:]): assert a["x"][1] == b["x"][0] and a["u"][1] == b["u"][0], "the same edge of the picture on both sides: a mirror, no seam"

def test_a_door_that_opens_gets_its_hole_and_the_picture_round_it_stays_in_place():
    q = node("return P.panels({ w: 22, h: 11, n: 1, hole: [-2, -1, 2.2] });"); area = sum((p["x"][1] - p["x"][0]) * (p["y"][1] - p["y"][0]) for p in q if not p.get("plug")); assert abs(area - (22 * 11 - 2.2)) < 1e-6
    for p in q:
        for i in (0, 1): assert abs(p["u"][i] - (p["x"][i] / 22 + .5)) < 1e-9 and abs(p["v"][i] - p["y"][i] / 11) < 1e-9
    plug, = [p for p in q if p.get("plug")]; assert plug["x"] == [-2, -1] and plug["y"] == [0, 2.2]

def test_a_room_gets_its_painting_on_three_walls_as_high_as_the_room():
    q = node("return P.room([-5, 5, 0, 3, 0, 8.6]).front.map(f => { const w = f.h * 16 / 9; return { ...f, p: P.panels({ w, h: f.h, n: P.count(w, f.clip[1]), clip: f.clip }) }; });"); assert len(q) == 3
    for f in q:
        p = sorted(f["p"], key=lambda p: p["x"][0]); assert p[0]["x"][0] == f["clip"][0] and p[-1]["x"][1] == f["clip"][1] and all(a["x"][1] == b["x"][0] for a, b in zip(p, p[1:])) and {tuple(a["y"]) for a in p} == {(0, 3)}
    assert q[0]["at"][2] > .1 and q[1]["at"][0] == -4.94 and q[2]["at"][0] == 4.94


def test_an_open_place_has_its_view_all_round_with_the_horizon_at_the_eye():
    q = node("const r = P.ring({ r: 22, n: 4, eye: 1.6, sky: 0.3 }, 16 / 9); return { ...r, back: r.u(0.5), ends: [r.u(0), r.u(1)] };")
    assert abs(q["w"] - 2 * 3.14159265 * 22 / 4) < .01 and abs(q["y"] + .3 * q["h"] - 1.6) < 1e-6      # the horizon of the picture stands where the lens stands
    assert q["back"] % 1 == .5 and (q["ends"][1] - q["ends"][0]) % 2 == 0                              # its middle lies behind the scene; the ends meet


def test_a_scene_with_a_world_of_its_own_shows_its_painting_for_what_it_replaces():
    q = node("""const L = { wall: { file: 'x', for: 'yard', hide: ['sky', 'yard'], at: [1, 2, 3] } }, r = s => ({ things: { yard: { show: s, at: [0, 0, 0] }, sky: { at: [0, 9, 0] } } });
      return { on: P.hung(r(true), L, ['wall']), off: P.hung(r(false), L, ['wall']), none: P.hung(r(true), L, []) };""")
    assert q["on"]["things"]["pic_wall"] == {"show": True, "at": [1, 2, 3], "turn": [0, 0, 0]} and q["on"]["things"]["yard"]["show"] is False and q["on"]["things"]["sky"]["show"] is False
    assert q["off"]["things"]["pic_wall"]["show"] is False and "show" not in q["off"]["things"]["sky"]        # the row that shows no yard keeps its sky
    assert "pic_wall" not in q["none"]["things"] and q["none"]["things"]["yard"]["show"] is True              # no file: the scene as it was


def test_only_the_files_of_the_lights_the_scene_has_are_asked_for():
    assert node("return P.wanted('street', ['night', 'midnight', 'rain'], n => n === 'midnight' ? 'night' : n === 'rain' ? 'day' : n);") == [f"painted_street_{s}_{p}.png" for s in ("night", "day") for p in ("front", "far", "floor")]
    assert node("return P.wanted('Airport Hall', ['night'], n => n);")[0] == "painted_airport_hall_night_front.png"

def test_the_street_carries_a_front_on_both_sides_and_keeps_what_people_touch():
    t = src("place_street.js"); assert "K.skin = {" in t; k = t[t.index("K.skin = {"):]; k = k[:k.index("};")]
    assert k.count("yaw: Math.PI") >= 1 and "yaw: 0" in k, "our cameras look both ways"
    hide = re.search(r"hide: \[([^\]]*)\]", k).group(1); assert "houses" in hide and "glow" in hide and not re.search(r"\bB\b|dw|post", hide)

def test_the_page_dresses_the_place_before_its_first_frame():
    t = src("paper.js"); assert "SKIN.dress(" in t and t.index("SKIN.dress(") < t.index("EX = await stageExtras")

def test_a_scene_leaves_its_own_houses_out_before_a_painted_street_and_the_opening_becomes_the_old_one():
    t = src("own_open.js"); assert "c.painted ? { show: false }" in t and "painted: !!K.painted" in src("paper.js")
    t = src("own_rush.js"); assert "if (t >= SPIN) return act(c, th, id);" in t


def test_no_skin_no_change():
    t = src("skins.js"); assert re.search(r"if \(!K\.skin \|\| !Object\.keys\(got\)\.length\) return", t)


def test_a_follow_on_scene_keeps_the_painting_of_the_scene_it_goes_on_from():
    D = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"; has = {f.stem for f in D.glob("own_*.js") if "export const pictures" in f.read_text(encoding="utf-8")}; n = 0
    for f in D.glob("own_*.js"):
        s = f.read_text(encoding="utf-8"); m = re.search(r"import \{ make,.* scene as from \} from '\./(own_\w+)\.js'", s)
        if m and m[1] in has: n += 1; assert "export { make, pictures }" in s, f.name
    assert n >= 10


def test_after_the_slap_only_he_moves_and_he_never_stands():
    """read in the source only: what hangs in the air is taken from one still moment, and he alone gets a pose of his own"""
    r, v, w = src("own_rush.js"), src("own_shove.js"), src("own_wake.js")
    assert "const t = c.t, still = STOP.scene({ ...c, t: 3.9, dur: 10 })" in r and "'china', 'terrier', 'fetch', 'page'" in r
    assert "export const throwTo" in r and "RUSH.free(" in v and "LEAP" in v          # one way of giving weight, used by both
    assert "blanket()" in w and "SLAM" in w and "POP" in w


def test_the_pictures_may_lie_inside_the_stage_folder():
    t = (pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage" / "draw.mjs").read_text(encoding="utf-8")
    assert "process.env.STAGE_PAINTED || path.join(base, 'painted')" in t
