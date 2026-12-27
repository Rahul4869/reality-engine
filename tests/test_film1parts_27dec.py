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
        if m: assert re.search(rf"\b[rR] === {m[2]}\b|c\.row === {m[2]}\b", read(m[1] + ".js")) or any(int(x) <= int(m[2]) for x in re.findall(r"\b[rR] >= (\d+)", read(m[1] + ".js"))) or any(int(x) < int(m[2]) for x in re.findall(r"\b[rR] > (\d+)", read(m[1] + ".js"))), (os.path.basename(f), m[2])

def test_nobody_of_a_crowd_stands_before_the_person_the_picture_is_about_and_larger():
    from tests.test_ownscene_27dec import js, S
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
    assert out["wrong"] == 0 and out["left"] >= 5, out      # the ones before them are left out, the crowd is still one

def test_a_small_plate_in_the_corner_lives_from_the_row_to_the_picture():
    from whatifs import stagewrite as SW
    row = {"line": 0, "word": 0, "kind": "scene", "camera": {"view": "front", "size": "whole", "on": "all"}, "who": [], "own": "leaf", "corner": {"text": "23:59:51", "run": True}}
    r = SR.clean(SW.norm(row, [{"who": "", "say": "One two.", "place": "street"}], [{"place": "street", "set": "street"}], set()))
    assert r["corner"] == {"text": "23:59:51", "run": True}
    assert "corner" not in SR.clean(dict(row, corner={"text": "far too many words for a corner"})) and "corner" not in SR.clean(dict(row, corner="23:59"))

def test_the_clock_in_the_corner_runs_and_words_stand():
    from tests.test_ownscene_27dec import js, S
    out = js("""const I = await import(D.insert); return [I.cornerText({text: '23:59:51', run: true}, 2.2), I.cornerText({text: '23:59:59.5', run: true}, 0.6), I.cornerText({text: '23:40'}, 9), I.cornerText({text: '31 PEOPLE'}, 9), I.cornerText(null, 1)];""", insert=(S / "insert.js").as_uri())
    assert out == ["23:59:53", "00:00:00", "23:40", "31 PEOPLE", ""]

def test_who_sits_is_filmed_where_the_seat_is():
    s = read("paper.js"); at = s.index("const marks = s =>")
    assert "a.seat && !b ? a.seat[0] : a.x" in s[at:at + 400] and "a.seat && !b ? a.seat[2] : a.z" in s[at:at + 400]

def test_a_hand_made_face_that_speaks_keeps_its_pupils():
    # 27 Dec: "Did you write that?" and "No." were drawn with white eyes: the speaking mouth laid an unknown pupil over the face
    from tests.test_ownscene_27dec import js, S
    out = js("""const O = await import(D.own); return [O.spoken({base: 'calm'}, {o: 1, px: 0.2}), O.spoken({base: 'calm'}, {o: 1}), O.spoken({px: -0.4}, {o: 1, px: 0})].map(f => ['px' in f, f.px ?? null]);""", own=(S / "own.js").as_uri())
    assert out == [[True, 0.2], [False, None], [True, -0.4]]
    assert "OWN.spoken(Q.face, talkFace(" in read("paper.js")

def test_nobody_blinks_in_a_world_that_stands_still():
    # 27 Dec: her lids fell in the middle of the frozen countdown though the scene said blink: 0
    from tests.test_ownscene_27dec import js, S
    out = js("""const O = await import(D.own); return [O.lids({blink: 0}, 0.8), O.lids({}, 0.8), O.lids(null, 0.3), O.lids({blink: 1}, 0)];""", own=(S / "own.js").as_uri())
    assert out == [0, 0.8, 0.3, 1] and read("paper.js").count("OWN.lids(") == 2
