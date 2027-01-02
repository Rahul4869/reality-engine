"""THE CAMERA'S MENDS (2 January): never behind a wall, a thing or a body; a hidden person is refused; a puff without a place stops nothing; great moves stay rare. The drawing itself is seen on the draw machines."""
import functools
import json
import os
import shutil
import subprocess

import pytest

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
NODE = shutil.which("node")
def needs_node(test):      # every test machine installs both (npm ci in whatifs/stage): a missing one is red by name, never skipped
    @functools.wraps(test)
    def run(*a, **k):
        assert not (not NODE or not os.path.isfile(os.path.join(HERE, "..", "stage", "node_modules", "three", "build", "three.module.js"))), "node or three.js is missing: npm ci in whatifs/stage"
        return test(*a, **k)
    return run

# a hall with a pillar as thick as two men right where the camera of a still shot would stand
ROOM = """const room = (parts) => ({ form: 'place', name: 'hall', kind: 'inside', ground: { size: [10, 10] }, walls: { height: 4 }, parts, spots: { mid: [0, 0, 0, 'stand'], back: [0, -2, 0, 'stand'] } });
const load = async (paper, words) => { const fs = await import('node:fs'); globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')) : n === 'words.json' ? words : paper; return imp('player.js'); };
"""


def js(tmp_path, body):
    f = tmp_path / "t.mjs"
    here = "file:///" + os.path.abspath(HERE).replace("\\", "/").lstrip("/") + "/"
    f.write_text("const K = %s;\nconst imp = n => import(K + n);\n%s\n%s\n" % (json.dumps(here), ROOM, body))
    r = subprocess.run([NODE, "--import", here + "nodeload.mjs", str(f)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@needs_node
def test_the_camera_never_stands_behind_a_pillar(tmp_path):
    out = js(tmp_path, """
const words = [[0.2, 'he'], [0.6, 'waits'], [3.0, 'now']];
const paper = { place: 'hall', cast: { a: { look: {} } }, things: {}, shots: [{ from: '+0', who: { a: { at: 'mid' } }, cam: { move: 'still', on: 'a', size: 'full', side: 'front' } }], grown: { places: { hall: room([{ shape: 'box', at: [0, 0, 1.6], size: [1.4, 3.6, 0.4], paint: 'stone' }]) } } };
const P = await load(paper, words), w = new P.World(() => {}), S = P.SHOTS[0]; w.begin(S);
const { Solids } = await imp('upright.js'), T = await import('three');
const cam = w.shotCam(S), solids = new Solids(w.P.hall.group); let blocked = 0;
for (let t = S.a + 0.05; t < S.b; t += 0.2) { const c = cam(t), head = w.head(w.pose('a', t)); if (!solids.free(head, new T.Vector3(...c.p), 0.35)) blocked++; }
console.log(JSON.stringify({ blocked }));
""")
    assert out["blocked"] == 0


@needs_node
def test_a_person_nobody_can_see_is_refused_with_the_shot(tmp_path):
    paper = {"place": "hall", "cast": {"a": {"look": {}}}, "things": {}, "shots": [{"from": "+0", "who": {"a": {"at": "mid"}}, "cam": {"move": "still", "on": "a", "size": "bust"}}],
             "grown": {"places": {"hall": {"form": "place", "name": "hall", "kind": "inside", "ground": {"size": [10, 10]}, "walls": {"height": 4}, "spots": {"mid": [0, 0, 0, "stand"]},
                                          "parts": [{"shape": "box", "at": [0, 0, 0.55], "size": [1.2, 2.6, 0.1], "paint": "stone"}, {"shape": "box", "at": [0, 0, -0.55], "size": [1.2, 2.6, 0.1], "paint": "stone"},
                                                    {"shape": "box", "at": [0.55, 0, 0], "size": [0.1, 2.6, 1.2], "paint": "stone"}, {"shape": "box", "at": [-0.55, 0, 0], "size": [0.1, 2.6, 1.2], "paint": "stone"},
                                                    {"shape": "box", "at": [0, 2.6, 0], "size": [1.2, 0.1, 1.2], "paint": "stone"}]}}}}
    a, w = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    w.write_text(json.dumps([[0.2, "he"], [0.6, "waits"], [3.0, "now"]]))
    r = subprocess.run([NODE, os.path.join(HERE, "seen.mjs"), str(a), str(w)], capture_output=True, text=True, timeout=600)
    assert "MEND" in r.stdout and "hidden" in r.stdout and "shot 1" in r.stdout, r.stdout + r.stderr[-1500:]


@needs_node
def test_a_puff_without_a_place_stops_nothing(tmp_path):
    out = js(tmp_path, """
const words = [[0.2, 'he'], [0.6, 'hits'], [4.0, 'now']];
const paper = { place: 'hall', cast: { a: { look: {} }, b: { look: {} } }, things: {}, shots: [{ from: '+0', who: { a: { at: 'mid', do: [['punch_kick', '+0.1', 'b']] }, b: { at: 'back' } }, cam: { move: 'still', on: 'a', size: 'full' } }], grown: { places: { hall: room([]) } } };
const P = await load(paper, words), w = new P.World(() => {}), S = P.SHOTS[0]; w.begin(S);
for (let t = 0; t < 3; t += 1 / 30) w.step(t);
console.log(JSON.stringify({ ok: true }));
""")
    assert out["ok"]


@needs_node
def test_great_moves_stay_rare_and_none_twice_in_a_row(tmp_path):
    out = js(tmp_path, """
const C = await imp('cam_more.js'), sh = (a, move) => ({ a, b: a + 3, pl: 'hall', who: { x: {} }, cam: { move, on: 'x' } }), pick = list => C.chooseAll(list.map(([a, m]) => sh(a, m))).map(c => c.move);
console.log(JSON.stringify({ near: pick([[0, 'crash'], [3, 'round'], [12, 'follow'], [15, 'follow']]), twice: pick([[0, 'reveal'], [20, 'reveal'], [40, 'crash']]), many: pick([[0, 'crash'], [12, 'round'], [24, 'reveal'], [36, 'dive'], [65, 'dive']]) }));
""")
    assert out["near"] == ["crash", "settle", "follow", "follow"]      # 3 s after a great one; a walk is followed however often
    assert out["twice"] == ["reveal", "settle", "crash"]                # never the same great move twice in a row
    assert out["many"] == ["crash", "round", "reveal", "settle", "dive"]      # the fourth inside one minute


@needs_node
def test_the_road_room_is_not_black_from_outside(tmp_path):
    out = js(tmp_path, """
const paper = { place: 'road', cast: { a: { look: {} } }, things: {}, shots: [{ from: '+0', who: { a: { at: 'room_mid' } } }] };
const P = await load(paper, [[0.2, 'he'], [1.0, 'waits']]), w = new P.World(() => {}); w.begin(P.SHOTS[0]);
const T = await import('three'), root = w.place('road').group; root.updateMatrixWorld(true);
// from half a metre behind the back wall and beside each side wall, toward the room: the first face drawn (a one-sided face seen from behind is not) must be the wall itself
const { ROOM: r0 } = await imp('places_road.js'), y = r0.y0 + 1.5;
const hit = (p, d) => { const r = new T.Raycaster(new T.Vector3(...p), new T.Vector3(...d).normalize()); const h = r.intersectObject(root, true).filter(x => x.object.visible && !x.object.material.transparent)[0]; return h ? +h.distance.toFixed(2) : 99; };
console.log(JSON.stringify({ back: hit([7.3, y, r0.z1 + 0.6], [0, 0, -1]), left: hit([r0.x0 - 0.5, y, 77.4], [1, 0, 0]), right: hit([r0.x1 + 0.5, y, 77.4], [-1, 0, 0]) }));
""")
    assert out["back"] < 0.55 and out["left"] < 0.45 and out["right"] < 0.45, out


def test_the_move_numbers_stay_clean(tmp_path):
    """The camera part's own check of its twelve moves on made-up people (an empty place and a wall)."""
    if not NODE:
        pytest.skip("node is not here")
    here = "file:///" + os.path.abspath(HERE).replace("\\", "/").lstrip("/") + "/"
    three = "file:///" + os.path.abspath(os.path.join(HERE, "..", "stage", "node_modules", "three", "build", "three.module.js")).replace("\\", "/").lstrip("/")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit3d_cam_moves.mjs"), encoding="utf-8") as f:
        s = f.read().replace("THREE_URL", three).replace("KIT_URL", here)
    p = tmp_path / "m.mjs"
    p.write_text(s, encoding="utf-8")
    r = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and "all green" in r.stdout, r.stdout[-1500:] + r.stderr[-1500:]


@needs_node
def test_a_camera_asked_for_before_the_shot_is_set_up_finds_its_thing(tmp_path):
    """The upright phone picture asks for a shot's camera before that shot is begun (main.js): a thing at a spot of an ordered place must be found."""
    out = js(tmp_path, """
const sign = { form: 'thing', name: 'sign', parts: [{ shape: 'box', at: [0, 0, 0], size: [0.1, 1.4, 0.1], paint: 'wood' }] };
const paper = { place: 'hall', cast: { a: { look: {} } }, things: { s: { is: 'sign', at: 'back' } }, shots: [{ from: '+0', who: { a: { at: 'mid' } }, cam: { on: 's', size: 'full' } }], grown: { places: { hall: room([]) }, things: { sign } } };
const P = await load(paper, [[0.2, 'he'], [1.0, 'waits']]), w = new P.World(() => {}), c = w.shotCam(P.SHOTS[0])(0.2);
console.log(JSON.stringify({ l: c.l }));
""")
    assert abs(out["l"][2] + 2) < 0.4 and 0.4 < out["l"][1] < 1.1, out


@needs_node
def test_following_through_a_door_keeps_him_in_the_picture(tmp_path):
    """A following camera aims ahead of the walker. Stepping aside at the door frame must be done about the walker: done about the aim, it stepped past him and he was gone from the picture."""
    out = js(tmp_path, """
const fs = await import('node:fs'), L = JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')), S2 = L.places.road.spots;
S2.t_out = { at: [5.2, 10.96, 80.35], yaw: 180, fits: ['stand'] }; S2.t_in = { at: [5.3, 10.96, 77.9], yaw: 160, fits: ['stand'] }; S2.t_wait = { at: [6.7, 10.96, 76.5], yaw: -45, fits: ['stand'] };
const paper = { place: 'road', cast: { a: { look: {} }, b: { look: {} } }, things: {}, shots: [{ from: '+0', who: { a: { at: 't_out', do: [['walk', '-0.6', 't_in', 'slow']], look: 'b' }, b: { at: 't_wait' } }, cam: { move: 'follow', on: 'a', carry: 1 } }] };
globalThis.READ = n => n === 'lists.json' ? L : paper; globalThis.WORDS = [[0.0, 'one'], [3.6, 'end']]; globalThis.PAPER = paper;
const P = await imp('player.js'), w = new P.World(() => {}), S = P.SHOTS[0]; w.begin(S);
const T = await import('three'), cam = w.shotCam(S); let lost = 0, n = 0;
for (let t = S.a + 0.05; t < S.b - 0.05; t += 0.2) { const c = cam(t), k = new T.PerspectiveCamera(c.fov, 16 / 9, 0.05, 500); k.position.set(...c.p); k.lookAt(...c.l); k.updateMatrixWorld(true); k.updateProjectionMatrix(); const h = w.head(w.pose('a', t)), q = h.clone().project(k), front = h.clone().sub(k.position).dot(k.getWorldDirection(new T.Vector3())); n++; if (front < 0.1 || Math.abs(q.x) > 1.05 || Math.abs(q.y) > 1.15) lost++; }
console.log(JSON.stringify({ lost, n, moved: S.camMoved || null }));
""")
    assert out["lost"] == 0, out
