"""THE KIT GROWS FROM DATA (2 Jan 2027, orders 2033/2034): places, things, deeds, animals and effects written as plain data are built by the kit's own reader.
No key, no network, no browser. The shapes need node and whatifs/stage's three (npm ci); without them these tests are skipped by name, never passed."""
import json, os, shutil, subprocess, sys

import pytest

from whatifs import kit3d as KT

HERE = KT.HERE
NODE = shutil.which("node")
THREE = os.path.join(HERE, "..", "stage", "node_modules", "three", "build", "three.module.js")
needs_node = pytest.mark.skipif(not NODE or not os.path.exists(THREE), reason="node and whatifs/stage/node_modules/three are not on this machine")


def js(tmp_path, body):
    """Run a few lines against the kit's own files and give back what they print as JSON."""
    f = tmp_path / "t.mjs"
    here = "file:///" + os.path.abspath(HERE).replace("\\", "/").lstrip("/") + "/"
    f.write_text("const K = %s;\nconst imp = n => import(K + n);\n%s\n" % (json.dumps(here), body))
    r = subprocess.run([NODE, "--import", here + "nodeload.mjs", str(f)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def check(tmp_path, piece):
    f = tmp_path / (piece["name"] + ".json")
    f.write_text(json.dumps(piece))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check_piece.py"), str(f)], capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout


DOG = {"form": "thing", "name": "brown_dog", "body": "four_legs", "size": [0.95, 0.72], "moves": {"run": {}, "sit": {}, "bark": {}}}
PAN = {"form": "thing", "name": "frying_pan", "hold": "one_hand", "grip": [0.3, 0.03, 0],
       "parts": [{"shape": "lathe", "at": [0, 0, 0], "profile": [[0.12, 0], [0.16, 0.05]], "wall": 0.006, "paint": "metal"},
                 {"shape": "tube", "at": [0, 0, 0], "path": [[0.15, 0.04, 0], [0.42, 0.05, 0]], "thick": 0.025, "paint": "metal"}],
       "moves": {"throw": {"fly": {"to": [0, 1.2, 3], "arc": 0.6}}, "smash": {"break": {"pieces": 9}}}}


# K7: a fire, smoke, a burst of water, a wave, sparks: each builds, moves and gives numbers, and a fire lights its place
@needs_node
def test_every_effect_builds_moves_and_a_fire_lights(tmp_path):
    out = js(tmp_path, """
const D = await imp('data_parts.js');
const kinds = ['fire', 'smoke', 'water', 'wave', 'splash', 'burst', 'sparks', 'glow', 'lightning', 'rain'];
const r = D.makeThing({ parts: kinds.map((k, i) => ({ shape: 'effect', kind: k, at: [i, 0, 0] })) }, 'fx'), o = r({});
const THREE = await import('three'); o.set(1.5, { go: 1.5 }); o.group.userData.tick(1.5, new THREE.PerspectiveCamera());
console.log(JSON.stringify({ notes: D.NOTES, lamps: o.group.userData.lamps(1.5).length, moves: Object.keys(o.DO) }));
""")
    assert out["notes"] == [] and out["lamps"] >= 1 and out["moves"] == ["go"]


# K4: a whole thing is thrown and lands where it was sent; a break hides the whole and shows its pieces
@needs_node
def test_a_thing_flies_and_breaks(tmp_path):
    out = js(tmp_path, """
const D = await imp('data_parts.js'), o = D.makeThing(%s, 'frying_pan')({});
const m = o.DO.throw({ from: [0, 0], to: [4, 0], y: 0, yaw: 0, state: {} }), path = Array.from({ length: 101 }, (_, i) => m.at(m.len * i / 100).p);
const shown = () => { let n = 0; o.group.traverse(q => { let v = q.visible, p = q.parent; while (v && p) { v = p.visible; p = p.parent; } if (q.isMesh && v) n++; }); return n; };
o.set(0, {}); const whole = shown(); o.set(1, { smash: 1 }); console.log(JSON.stringify({ far: Math.max(...path.map(p => p[0])), high: Math.max(...path.map(p => p[1])), end: path[100], whole, broken: shown() }));
""" % json.dumps(PAN))
    assert abs(out["far"] - 4) < 0.1 and out["high"] > 0.8 and out["end"][1] < 0.02 and out["broken"] > out["whole"]      # it reaches its mark and drops to the floor


# K3: a dog on one skeleton walks to somebody, stops short of him, sits with nothing under the floor
@needs_node
def test_a_dog_runs_to_a_man_and_sits(tmp_path):
    out = js(tmp_path, """
const D = await imp('data_parts.js'), o = D.makeThing(%s, 'brown_dog')({});
const m = o.DO.run({ from: [0, 0], to: [5, 0], y: 0, yaw: 0, state: {} }), end = m.at(m.len);
const s = o.DO.sit({ from: [end.p[0], end.p[2]], y: 0, yaw: 0, state: end.state });
o.set(9, s.at(s.len).state);
console.log(JSON.stringify({ end: end.p, can: Object.keys(o.DO), notes: D.NOTES }));
""" % json.dumps(DOG))
    assert 3.5 < out["end"][0] < 4.8 and {"walk", "run", "sit", "bark"} <= set(out["can"]) and out["notes"] == []
    code, said = check(tmp_path, DOG)
    assert code == 0, said


# K5: a deed of two gives a deed for each, and the hands arrive on the other one
@needs_node
def test_a_deed_of_two_puts_the_hand_on_the_other(tmp_path):
    deed = {"form": "deed", "name": "pat_back", "len": 2, "partner": {"at": [0, 0.65, 180], "keys": [{"t": 0}, {"t": 2}]},
            "keys": [{"t": 0}, {"t": 1, "hand_r": "other.shoulder"}, {"t": 1.6, "hand_r": "other.shoulder"}, {"t": 2, "hand_r": "down"}]}
    out = js(tmp_path, """
const DD = await imp('data_deeds.js'), r = DD.deed(%s, 'pat_back', {});
console.log(JSON.stringify({ names: Object.keys(r.DEEDS), miss: r.DEEDS.pat_back({}, { from: [0, 0], yaw: 0, floor: 0, with: { at: [0, 1], yaw: 0 } }).plan.contacts }));
""" % json.dumps(deed))
    assert out["names"] == ["pat_back", "pat_back_other"] and all(c["miss"] <= 0.05 for c in out["miss"])


# K9 and K10: words stand on a sign, and glass is a pane seen through
@needs_node
def test_a_sign_with_words_and_a_pane_of_glass(tmp_path):
    out = js(tmp_path, """
const D = await imp('data_parts.js'), r = D.build([{ shape: 'label', at: [0, 1, 0], size: [1, 0.3], text: 'OPEN' }, { shape: 'box', at: [2, 0, 0], size: [1, 1, 0.02], paint: 'glass' }]);
console.log(JSON.stringify({ card: r.filter(i => i.card).map(i => i.card.text), glass: r.filter(i => i.glass).length, notes: D.NOTES }));
""")
    assert out == {"card": ["OPEN"], "glass": 1, "notes": []}


# K1: a library piece of plain materials gets our paint, and its packed repeats are not hidden
@needs_node
def test_a_plain_mesh_and_its_packed_repeats_are_painted_and_seen(tmp_path):
    out = js(tmp_path, """
const THREE = await import('three'), A = await imp('adopt.js');
const g = new THREE.Group(), inst = new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial({ color: '#884422' }), 5);
for (let i = 0; i < 5; i++) inst.setMatrixAt(i, new THREE.Matrix4().makeTranslation(i * 2, 0, 0));
g.add(inst, new THREE.Mesh(new THREE.SphereGeometry(), new THREE.MeshStandardMaterial())); A.adopt(g);
let seen = 0, painted = 0; g.traverse(o => { if (o.isMesh && o.visible) { seen += o.geometry.attributes.position.count; if (o.userData.m) painted++; } });
console.log(JSON.stringify({ seen, painted }));
""")
    assert out["painted"] >= 2 and out["seen"] > 5 * 24


# the checker says what is wrong before anything is drawn
@needs_node
def test_the_checker_finds_what_floats(tmp_path):
    bad = {"form": "thing", "name": "odd_chair", "parts": [{"shape": "box", "at": [0, 0, 0], "size": [0.5, 0.05, 0.5], "paint": "wood"}, {"shape": "box", "at": [0, 0.6, 0], "size": [0.5, 0.05, 0.5], "paint": "wood"}]}
    code, said = check(tmp_path, bad)
    assert code == 1 and "does not touch" in said


def test_the_checker_refuses_what_is_not_a_piece(tmp_path):
    code, said = check(tmp_path, {"form": "poem", "name": "x"})
    assert code == 1 and said.startswith("MEND ")


# K2, K11, K6: the paper may name the climate, a size and a lift, floating, the feelings; every deed in the lists is drawn by somebody
def test_the_paper_takes_climate_scale_lift_and_floating(tmp_path):
    words = [{"w": w, "t0": i * 1.0, "t1": i * 1.0 + 0.5} for i, w in enumerate("She rises over the floor and grows".split())]
    lists = json.load(open(os.path.join(HERE, "lists.json"), encoding="utf-8"))
    spot = next(iter(lists["places"]["road"]["spots"]))
    paper = {"place": "road", "climate": {"cold": False}, "cast": {"ann": {}}, "shots": [{"from": "+0", "who": {"ann": {"at": spot, "as": "float", "scale": [1, 2, "grows"], "lift": [0, 1, "rises"], "face": "longing"}}, "cam": {"size": "full"}}]}
    p, w = tmp_path / "paper.json", tmp_path / "words.json"
    p.write_text(json.dumps(paper)); w.write_text(json.dumps([[x["t0"], x["w"]] for x in words]))
    src = open(os.path.join(HERE, "check.py"), encoding="utf-8").read()
    for word in ("'climate'", "'scale'", "'lift'", "'float'"):
        assert word in src
    for face in ("smile", "joy", "longing", "shy", "grief", "tears", "anger", "shame"):
        assert face in lists["faces"], face
    for deed in ("take_hand", "hold_close", "lean_kiss", "embrace", "kiss"):
        assert deed in lists["deeds"], deed


@needs_node
def test_every_listed_deed_has_somebody_who_draws_it(tmp_path):
    out = js(tmp_path, """
const P = await imp('parts.js'), fs = await import('node:fs'), L = JSON.parse(fs.readFileSync(new URL(K + 'lists.json')));
const have = new Set(); for (const f of P.FILES) { const m = await imp(f).catch(e => { console.error(f + ': ' + e.message); return {}; }); for (const k in m.DEEDS || {}) have.add(k); }
console.log(JSON.stringify({ embrace: have.has('embrace'), kiss: have.has('kiss'), kissed: have.has('kissed'), embraced: have.has('embraced') }));
""")
    assert out == {"embrace": True, "kiss": True, "kissed": True, "embraced": True}


# K10: a window may look into another place of the film: its things are seen there
@needs_node
def test_a_window_shows_another_place(tmp_path):
    out = js(tmp_path, """
const D = await imp('data_parts.js'), w = { shape: 'window', at: [0, 0.9, 0], size: [2, 1.4], view: 'place:hall' };
const bare = D.build([w]).filter(i => i.sh).length;
globalThis.GROWN = { places: { hall: { ground: { size: [6, 5] }, walls: { height: 3 }, parts: [{ shape: 'box', at: [0, 0, -1], size: [1, 1, 1], paint: 'wood' }] } } };
D.NOTES.length = 0; const there = D.build([w]).filter(i => i.sh).length; console.log(JSON.stringify({ bare, there, notes: D.NOTES }));
""")
    assert out["notes"] == [] and out["there"] >= 3


# the drawing page reads its paper by itself: the pieces in it must be known then too (a film of grown places had none)
@needs_node
def test_the_player_knows_the_places_its_own_paper_brought(tmp_path):
    out = js(tmp_path, """
const paper = { place: 'hall', cast: {}, things: {}, shots: [{ from: '+0', who: {}, cam: { on: 'mid', size: 'wide' } }], grown: { places: { hall: { form: 'place', name: 'hall', kind: 'inside', ground: { size: [6, 5] }, walls: { height: 3 }, parts: [], spots: { mid: [0, 0, 0, 'stand'] } } } } };
const fs = await import('node:fs');
globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + "lists.json"), 'utf8')) : n === 'words.json' ? [[0.2, 'go'], [2.0, 'now']] : paper;
const P = await imp('player.js'); console.log(JSON.stringify({ have: P.HAVE.places.includes('hall') }));
""")
    assert out["have"] is True


# a mouth opens on the words a person says in the picture and on no other word
@needs_node
def test_a_mouth_moves_on_the_line_and_is_shut_otherwise(tmp_path):
    out = js(tmp_path, """
const words = [[0.2, 'he'], [0.5, 'said'], [1.0, 'open'], [1.4, 'the'], [1.6, 'gate'], [4.0, 'and'], [4.3, 'left']];
const paper = { place: 'hall', cast: { a: { look: { is: 'man' } } }, things: {}, shots: [{ from: '+0', who: { a: { at: 'mid', says: 'open the gate' } }, cam: { on: 'a', size: 'close' } }], grown: { places: { hall: { form: 'place', name: 'hall', kind: 'inside', ground: { size: [6, 5] }, walls: { height: 3 }, parts: [], spots: { mid: [0, 0, 0, 'stand'] } } } } };
const fs = await import('node:fs');
globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')) : n === 'words.json' ? words : paper;
const P = await imp('player.js'), say = P.SAYS.a, open = []; for (let i = 0; i <= 50; i++) { const t = i / 10, m = say(t); open.push([t, m ? m[0] : 0]); }
console.log(JSON.stringify({ open }));
""")
    at = dict((t, o) for t, o in out["open"])
    assert max(at[t] for t in (1.0, 1.1, 1.2, 1.6, 1.7)) > 0.12      # on the line
    assert all(o == 0 for t, o in out["open"] if t < 0.9 or t > 2.3)      # the narrator's own words and the pause


def test_the_checker_takes_a_spoken_line_and_refuses_one_the_story_lacks(tmp_path):
    words = [[0.2, "open"], [0.6, "the"], [0.9, "gate"], [2.0, "now"]]
    paper = {"place": "ice_street", "cast": {"a": {"look": {"is": "man"}}}, "shots": [{"from": "+0", "who": {"a": {"at": "nowhere", "says": "shut the door"}}, "cam": {"on": "a", "size": "close"}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    b.write_text(json.dumps(words))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), str(a), str(b)], capture_output=True, text=True, timeout=120)
    assert '"says" is the line' in r.stdout


# people made from words ("is": "woman") must pass the paper's checker, or every such film goes back to the painted road
def test_the_checker_takes_a_person_made_from_words(tmp_path):
    words = [[0.2, "she"], [0.6, "waits"], [2.0, "now"]]
    paper = {"place": "ice_street", "cast": {"a": {"look": {"is": "woman", "age": 28, "hair": "long red", "coat": "#334455"}}}, "shots": [{"from": "+0", "who": {"a": {"at": "nowhere", "face": "fear"}}, "cam": {"on": "a", "size": "face"}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    b.write_text(json.dumps(words))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), str(a), str(b)], capture_output=True, text=True, timeout=120)
    assert "is not a look" not in r.stdout


# a camera word given as a list of one drew a black picture without a warning
def test_the_checker_refuses_a_camera_list_of_one(tmp_path):
    words = [[0.2, "she"], [0.6, "waits"], [2.0, "now"]]
    paper = {"place": "ice_street", "cast": {"a": {"look": {}}}, "shots": [{"from": "+0", "who": {"a": {"at": "nowhere", "face": "fear"}}, "cam": {"on": "a", "size": ["face"]}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    b.write_text(json.dumps(words))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), str(a), str(b)], capture_output=True, text=True, timeout=120)
    assert '"size" is one name, or two' in r.stdout


# somebody who talks is doing something: the checker must not call the shot idle
def test_a_talking_shot_is_not_idle(tmp_path):
    words = [[0.2, "open"], [0.7, "the"], [1.0, "gate"], [1.6, "now"]]
    paper = {"place": "ice_street", "cast": {"a": {"look": {}}}, "shots": [{"from": "+0", "who": {"a": {"at": "nowhere", "says": True}}, "cam": {"on": "a", "size": "face"}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    b.write_text(json.dumps(words))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), str(a), str(b)], capture_output=True, text=True, timeout=120)
    assert "nobody does anything" not in r.stdout


# an embrace needs them closer than the checker's "same spot": it must let them
def test_two_who_embrace_may_stand_close(tmp_path):
    words = [[0.2, "she"], [0.6, "waits"], [2.0, "now"]]
    paper = {"place": "ice_street", "cast": {"a": {"look": {}}, "b": {"look": {}}}, "shots": [{"from": "+0", "who": {"a": {"at": "nowhere", "do": [["embrace", "+0.2", "b"]]}, "b": {"at": "nowhere"}}, "cam": {"on": "a", "size": "waist"}}]}
    a, w = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper))
    w.write_text(json.dumps(words))
    r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), str(a), str(w)], capture_output=True, text=True, timeout=120)
    assert "same spot" not in r.stdout, r.stdout



def test_a_deed_written_as_one_word_is_one_deed_not_its_letters():
    import json, os, sys
    stage = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
    sys.path.insert(0, stage)
    import soften
    with open(os.path.join(stage, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    for word in ("stand", "run"):
        paper = {"place": "ice_street", "cast": {"me": {"look": {"is": "man"}}}, "shots": [{"n": 1, "who": {"me": {"at": next(iter(L["places"]["ice_street"]["spots"])), "do": word}}}]}
        out, lines = soften.soften(paper, L)
        do = out["shots"][0]["who"]["me"].get("do", [])
        assert len(do) <= 1, (word, do)
        assert not [l for l in lines if '"asked": "%s"' % word[0] in l], lines


def test_the_checker_knows_a_place_the_paper_grew_itself_and_takes_a_shot_numbered_by_a_number(tmp_path):
    import json, os, subprocess, sys
    stage = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
    hall = {"form": "place", "name": "great_room", "kind": "inside", "ground": {"size": [8, 8]}, "walls": {"height": 3}, "parts": [], "spots": {"mid": [0, 0, 0, "stand"]}}
    paper = {"place": "great_room", "cast": {"me": {"look": "man"}}, "grown": {"places": {"great_room": hall}},
             "shots": [{"n": 1, "from": "+0", "who": {"me": {"at": "mid"}}, "cam": {"on": "me", "size": "full"}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper), encoding="utf-8"); b.write_text(json.dumps([[0.2, "one"], [3.0, "end"]]), encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(stage, "check.py"), str(a), str(b)], capture_output=True, text=True, cwd=stage, timeout=200)
    assert "Traceback" not in r.stderr, r.stderr[-800:]
    assert "there is no place" not in r.stdout, r.stdout
