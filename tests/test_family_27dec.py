"""THE FAMILY (27 Dec 2026): five new speaking characters (father, brother, girl, doctor, hero_old)
in the cast, voices, paper.js rendering without lacks, and child proportions / eye lines / hands / camera."""
import json
import os
import re
import subprocess
import pytest

from whatifs import clickrules as CR, comicfilm as CF, stagerows as SR, storysound as SS, storyvoice as SV

FAMILY = ("father", "brother", "girl", "doctor", "hero_old")
STAGE_DIR = os.path.join(os.path.dirname(SR.__file__), "stage")


def _node(code):
    r = subprocess.run(
        ["node", "--input-type=module", "-e", code],
        cwd=STAGE_DIR,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, f"node failed: {r.stderr}\n{r.stdout}"
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_family_in_cast_and_looks():
    """Each of the five is in LOOKS, stagerows.CAST_TEXT, in_cast(), and clickrules.FIGURES; hero stays as it was."""
    people_js = open(os.path.join(STAGE_DIR, "people.js"), encoding="utf-8").read()
    looks = set(re.findall(r"^  (\w+): \{ name:", people_js, re.M)) - {"plain"}
    for name in FAMILY:
        assert name in looks, f"{name} missing from people.js LOOKS"
        assert name in SR.CAST_TEXT and SR.CAST_TEXT[name].strip(), f"{name} missing from CAST_TEXT"
        assert SR.in_cast(name), f"in_cast({name!r}) is False"
        assert name in CR.FIGURES, f"{name} missing from clickrules.FIGURES"
    assert "you" in looks and "hero" in SR.CAST_TEXT


def test_family_voices_and_ages():
    """Each of the five has an existing voice in CAST_VOICE; father/brother/hero_old never share with hero;
    storyvoice.AGE_FILTERS treats girl (CHILD), father (OLDMAN), and hero_old (OLDMAN)."""
    known = {**SS.CAST, **CF.CAST_MORE}
    for name in FAMILY:
        assert name in CF.CAST_VOICE, f"{name} missing from comicfilm.CAST_VOICE"
        v = CF.CAST_VOICE[name]
        assert v in known, f"{name} voice {v!r} is not in storysound.CAST or CAST_MORE"
        assert v in CF.KINDS, f"{name} voice {v!r} is not in comicfilm.KINDS"
    assert CF.CAST_VOICE["father"] != CF.CAST_VOICE["hero"]
    assert CF.CAST_VOICE["brother"] != CF.CAST_VOICE["hero"]
    assert CF.CAST_VOICE["hero_old"] != CF.CAST_VOICE["hero"]
    vs_fh = CF.cast_voices(["hero", "father"], [{"name": "hero"}, {"name": "father"}])
    assert vs_fh["father"] != vs_fh["hero"]
    vs_bh = CF.cast_voices(["hero", "brother"], [{"name": "hero"}, {"name": "brother"}])
    assert vs_bh["brother"] != vs_bh["hero"]
    assert CF.CAST_VOICE["girl"] == "CHILD" and "CHILD" in SV.AGE_FILTERS
    assert CF.CAST_VOICE["father"] == "OLDMAN" and "OLDMAN" in SV.AGE_FILTERS
    assert CF.CAST_VOICE["hero_old"] == "OLDMAN"


def test_girl_proportions_eyes_hands_camera():
    """girl has real child proportions (~0.68 height, larger head-to-body ratio, shorter limbs, smaller hands),
    and her eyes, hands, seats, hugs, and camera framing meet the others."""
    js = """

    globalThis.document = { createElement: () => ({ width: 2, height: 2, getContext: () => new Proxy({}, { get: (t, p) => p in t ? t[p] : () => {} }) }) };

    import * as ACT from './actions.js';
    import * as SHOT from './shot.js';
    import { LOOKS, person } from './people.js';
    const hasAll = ['father', 'brother', 'girl', 'doctor', 'hero_old'].every(n => !!LOOKS[n]);
    if (!hasAll) { console.log(JSON.stringify({ hasAll })); process.exit(0); }
    const hero = person('you'), girl = person('girl');
    const heroP = { x: 0, z: 0, yaw: 0 };
    const girlP = { x: 1.1, z: 0, yaw: -Math.PI / 2 };
    const heroEye = hero.eyeY, girlEye = girl.eyeY;
    const stop = SHOT.stopBeside(
      { x: 0.1, z: 0, k: girl.k },
      { x: 0, z: 0, k: hero.k },
      [1, 0],
      [],
      { x: 1.5, z: 0 }
    );
    const stopAdult = SHOT.stopBeside(
      { x: 0.1, z: 0, k: hero.k },
      { x: 0, z: 0, k: hero.k },
      [1, 0],
      [],
      { x: 1.5, z: 0 }
    );
    // girl sitting on a 0.46 m chair
    const sitFn = ACT.DEEDS.sit({
      fig: girl, from: { x: 0, z: 0, yaw: 0 }, seat: [0, 0.46, 0], target: [0, 0.46, 0], d: 2, seed: 1
    });
    const sitP = sitFn(1.5);
    const sitJ = girl.joints(sitP);
    // hero & girl hugging (comfort)
    const hugH = ACT.DEEDS.comfort({
      fig: hero, role: 'b', from: { x: -0.9, z: 0, yaw: Math.PI / 2 },
      target: [0, girlEye, 0], otherK: girl.k, d: 3.5, seed: 1
    })(2.6);
    const hugG = ACT.DEEDS.comfort({
      fig: girl, role: 'a', from: { x: 0, z: 0, yaw: -Math.PI / 2 },
      target: [-0.9, heroEye, 0], otherK: hero.k, d: 3.5, seed: 2
    })(2.6);
    // eye line pitch between hero and girl at 1.15 m apart
    const hpHeroToGirl = ACT.hpTo([1.15, girlEye, 0], [0, heroEye, 0]);
    const hpGirlToHero = ACT.hpTo([0, heroEye, 0], [1.15, girlEye, 0]);
    // camera framing of girl's head in a face shot
    const views = { front: { p: [0, 1.45, 5.0], look: [0, 1.1, 0], fov: 38 } };
    const people = { girl: { x: 0, z: 0, k: girl.k, eye: girlEye, hair: 0 } };
    const cam = SHOT.camera({ on: 'girl', size: 'face', view: 'front', move: 'still' }, views, people, {}, 16 / 9);
    const hb = SHOT.headBox(cam, people.girl, 16 / 9);
    const pb = SHOT.personBox(cam, people.girl, 16 / 9, 'head');
    console.log(JSON.stringify({
      hasAll,
      girlK: girl.k,
      girlHk: girl.hk,
      heroHk: hero.hk,
      eyeRatio: girlEye / heroEye,
      girlHand: girl.look.hand || 1,
      girlArm: (girl.D.up + girl.D.fore) * girl.k,
      heroArm: (hero.D.up + hero.D.fore) * hero.k,
      girlLeg: (girl.D.thigh + girl.D.shin) * girl.k,
      heroLeg: (hero.D.thigh + hero.D.shin) * hero.k,
      stopMoved: stop.moved,
      stopGap: Math.hypot(stop.x, stop.z),
      stopAdultGap: Math.hypot(stopAdult.x, stopAdult.z),
      sitHipY: sitJ.hip.y * girl.k,
      sitFootLY: sitP.fL.p[1],
      sitFootRY: sitP.fR.p[1],
      hugHeroDrop: hugH.dy,
      hugHeroLean: hugH.lean,
      hugHeroHasHands: !!(hugH.hL && hugH.hR),
      hugGirlHasHands: !!(hugG.hL || hugG.hR),
      hpHeroToGirl,
      hpGirlToHero,
      girlFace: girl.F,
      girlHead: girl.look.head || {},
      headBox: hb,
      personHeadBox: pb,
    }));
    """
    out = _node(js)
    assert out["hasAll"], "not all five family looks exist in people.js"
    assert 0.64 <= out["girlK"] <= 0.72
    assert 0.64 <= out["eyeRatio"] <= 0.74
    assert out["girlHk"] >= 1.18 * out["heroHk"], "girl head must be larger against her body"
    gf, gh = out["girlFace"], out["girlHead"]
    assert gf["er"] >= 1.22 and gf["ey"] < 0.20 and gf["ex"] >= 0.068
    assert gf["nl"] <= 0.50 and gf["nt"] < 0.18 and gf["brow"] <= 0.60 and gf["mscale"] <= 0.82
    assert gh["chin"] <= -0.015 and gh["fore"] >= 0.015 and gh["cheek"] >= 0.12
    assert out["girlHand"] <= 0.85
    assert out["girlArm"] < 0.70 * out["heroArm"]
    assert out["girlLeg"] < 0.70 * out["heroLeg"]
    assert out["stopMoved"] and out["stopGap"] < out["stopAdultGap"]
    assert 0.40 <= out["sitHipY"] <= 0.54
    assert out["sitFootLY"] >= 0.0 and out["sitFootRY"] >= 0.0
    assert out["hugHeroDrop"] < -0.05 and out["hugHeroLean"] > 0.15
    assert out["hugHeroHasHands"] and out["hugGirlHasHands"]
    assert out["hpHeroToGirl"] > 0.15 and out["hpGirlToHero"] < -0.15
    hb = out["headBox"]
    assert hb and 0.02 < hb[0] < hb[1] < 0.98 and 0.02 < hb[2] < hb[3] < 0.98
    pb = out["personHeadBox"]
    assert pb and 0.0 < pb[0] < pb[1] < 1.0 and 0.0 < pb[2] < pb[3] < 1.0


def test_paper_draws_family_without_lacks(tmp_path):
    """paper.js draws all five new characters (talk, hug, sit, walk, stand) without any lack."""
    paper = {
        "fps": 25,
        "frames": 60,
        "t0": 0,
        "place": "park",
        "said": [],
        "shots": [
            {
                "from": 0, "to": 20, "light": "day",
                "camera": {"on": "all", "size": "waist", "view": "front", "move": "still"},
                "who": [
                    {"person": "hero", "spot": "path_a", "action": "talk", "face": "happy", "faces": "girl"},
                    {"person": "girl", "spot": "bench_left", "action": "sit", "face": "happy", "faces": "hero"},
                ],
                "things": [],
            },
            {
                "from": 20, "to": 40, "light": "day",
                "camera": {"on": "all", "size": "whole", "view": "front", "move": "still"},
                "who": [
                    {"person": "father", "spot": "path_a", "action": "comfort", "face": "happy", "target": "hero"},
                    {"person": "hero", "spot": "path_c", "action": "comfort", "face": "happy", "target": "father"},
                ],
                "things": [],
            },
            {
                "from": 40, "to": 60, "light": "day",
                "camera": {"on": "all", "size": "whole", "view": "front", "move": "still"},
                "who": [
                    {"person": "brother", "spot": "path_a", "action": "idle", "face": "calm", "faces": "doctor"},
                    {"person": "doctor", "spot": "path_c", "action": "talk", "face": "calm", "faces": "brother"},
                    {"person": "hero_old", "spot": "path_b", "to_spot": "grass", "action": "walk", "face": "calm"},
                ],
                "things": [],
            },
        ],
    }
    pfile = tmp_path / "paper.json"
    out_dir = tmp_path / "frames"
    pfile.write_text(json.dumps(paper), encoding="utf-8")
    r = subprocess.run(
        [
            "node", "draw.mjs",
            f"paper={pfile}",
            f"out={out_dir}",
            "at=5,25,45",
            "w=320", "h=180",
            "procs=1", "gl=swift", "limit=90",
        ],
        cwd=STAGE_DIR,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == 0, f"draw.mjs failed: {r.stderr}\n{r.stdout}"
    notes = json.loads((out_dir / "notes.json").read_text(encoding="utf-8"))
    lacks = {k: v for k, v in (notes.get("lacks") or {}).items() if k != "font Anton"}
    assert not lacks, f"paper.js reported lacks: {lacks}"
    names = _node("globalThis.document = { createElement: () => ({ width: 2, height: 2, getContext: () => new Proxy({}, { get: (t, p) => p in t ? t[p] : () => {} }) }) }; import { person } from './people.js'; console.log(JSON.stringify(Object.fromEntries(['father','brother','girl','doctor','hero_old'].map(n => [n, person(n).name]))));")
    for n in FAMILY:
        assert names[n] == n, f"person({n!r}) fell back to {names[n]!r}"
    for k in (5, 25, 45):
        f = out_dir / f"f{k:05d}.jpg"
        assert f.exists() and f.stat().st_size > 1000
