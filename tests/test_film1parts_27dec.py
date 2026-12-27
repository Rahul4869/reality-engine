"""The added small parts and the hand-made scenes of the first long film: every name is known on every side, every scene has its two parts. See docs/CURRENT/SYSTEM.md."""
import glob, os, re

from whatifs import comicfilm as CF, stagerows as SR

STAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage")
read = lambda name: open(os.path.join(STAGE, name), encoding="utf-8").read()
MORE = re.findall(r"^  (\w+): of\(", read("people_more.js"), re.M)

def test_every_added_part_has_words_and_a_voice():
    assert MORE == ["mayor", "waiter", "barber", "gymman", "oldman", "firechief", "nurse", "referee", "player", "player2", "teacher", "mum"]
    for n in MORE:
        assert n in SR.CAST_TEXT and SR.in_cast(n), n
        assert n in CF.CAST_VOICE, n

def test_the_drawer_loads_the_added_parts():
    assert "import './people_more.js'" in read("paper.js")

def test_every_hand_made_scene_has_both_parts_and_its_source():
    files = [os.path.basename(f) for f in glob.glob(os.path.join(STAGE, "own_*.js"))]
    assert len(files) > 30
    for f in files:
        s = read(f)
        assert SR.OWN.fullmatch(f[4:-3]), f
        assert re.search(r"export (const|function) make|export \{ make", s) and re.search(r"export (const|function) scene|export \{ make, scene \}", s), f
        for src in re.findall(r"from '\./(own_\w+\.js)'", s): assert os.path.exists(os.path.join(STAGE, src)), (f, src)

def test_a_scene_that_goes_on_in_another_starts_at_a_picture_that_exists():
    for f in glob.glob(os.path.join(STAGE, "own_*.js")):
        s = open(f, encoding="utf-8").read(); m = re.search(r"from '\./(own_\w+)\.js'.*row: c\.row \+ (\d+)", s, re.S)
        if m: assert re.search(rf"\br === {m[2]}\b|\br >= {m[2]}\b", read(m[1] + ".js")), (os.path.basename(f), m[2])

def test_nobody_of_a_crowd_stands_before_the_person_the_picture_is_about_and_larger():
    from test_ownscene_27dec import js, S
    out = js("""
      const c = {p: [0, 1.4, 8], look: [0, 1.2, 0], fov: 40}, hero = {x: 0, z: 3, k: 1, y: 0}, at = (x, z) => PC.tooNear(c, {x, z, k: 1, y: 0}, hero, 16/9), none = z => PC.tooNear(c, {x: 0, z, k: 1, y: 0}, null, 16/9);
      const mod = await import(D.place), K = mod.place(), sp = K.spots.desks;
      const shot = {kind: 'scene', light: 'day', from: 0, to: 75, camera: {view: 'front', on: 'hero', size: 'whole', move: 'still'}, who: [{person: 'hero', spot: 'desks', to_spot: null, action: 'talk', target: null, faces: 'you', face: 'calm', holds: null}], things: [], beats: [], crowd: [{n: 20, deed: 'look_at', target: 'hero'}]};
      const THREE = await import(D.three), EX = await PC.stageExtras({fps: 25, place: 'office', shots: [shot], said: []}, K, new THREE.Scene()), people = {hero: {x: sp.x, z: sp.z}};
      const pick = S.picks([{cam: shot.camera, people, things: {}, say: []}], K.views, 16/9)[0], cam = S.camera(shot.camera, K.views, people, {}, 16/9, 0, null, pick);
      EX.frame(shot, 0, 0, cam, {}, () => cam, 16/9); const P = EX.made['crowd-0'][0].people, bad = p => { const q = PC.poseAt(p, 0); return PC.tooNear(cam, {x: q.x, z: q.z, k: p.R.D.k, y: p.y || 0}, {...people.hero, k: 1, y: 0}, 16/9); };
      const left = P.filter(p => !p.hidden).length, wrong = P.filter(p => !p.hidden).filter(bad).length; for (const p of P) p.hidden = false; const all = P.filter(bad).length;
      return {before: at(0.8, 6), behind: at(0.8, 1), beside: at(0.8, 3), out: at(9, 6), far: none(0), close: none(6), n: P.length, left, wrong, all};
    """, place=(S / "place_office.js").as_uri(), three=(S / "node_modules" / "three" / "build" / "three.module.js").as_uri())
    assert (out["before"], out["behind"], out["beside"], out["out"], out["far"], out["close"]) == (True, False, False, False, False, True), out
    assert out["wrong"] == 0 and out["left"] >= 5 and out["all"] >= 1, out      # the ones before them are left out, the crowd is still one
