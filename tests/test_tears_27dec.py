"""EYES THAT CRY (27 Dec 2026): pupils stay there while tears run, the drop is one small drop, a dry face is untouched. Node runs face.js's own sums."""
import json, pathlib, shutil, subprocess
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "whatifs" / "stage"

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (f"const FC = await import({json.dumps((S / 'face.js').as_uri())});"
            f" const MO = await import({json.dumps((S / 'mouth.js').as_uri())});"
            f" const D = {json.dumps(data)}; const out = await (async () => {{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def test_pupils_are_there_at_every_tenth_of_a_cry():
    got = js(r"""
      const F = {ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1};
      const rows = [];
      for (const base of ['happy', 'calm', 'laugh', 'sad', 'cry', 'angry']) {
        for (let i = 1; i <= 10; i++) {
          const u = i / 10, f = FC.cryWith(base, u);
          rows.push({base, u, tear: f.tear, pr: f.pr, smile: f.c,
                     left: FC.pupilShare(f, F, 1), right: FC.pupilShare(f, F, -1),
                     wm: FC.tearDrop(f, F, 1).w, hm: FC.tearDrop(f, F, 1).h, eye: FC.tearDrop(f, F, 1).eye,
                     y0: FC.tearDrop(f, F, 1).y0, y1: FC.tearDrop(f, F, 1).y1});
        }
      }
      return rows;
    """)
    for r in got:
        assert r["pr"] >= 0.8, r
        assert r["left"] >= 0.8 and r["right"] >= 0.8, r
        assert r["wm"] <= 0.35 * r["eye"] and r["hm"] <= 0.35 * r["eye"], r
    by_u = {}
    for r in got:
        if r["base"] == "happy": by_u[r["u"]] = r
    ys = [by_u[round(i / 10, 1)]["y1"] for i in range(1, 11)]
    assert all(b <= a for a, b in zip(ys, ys[1:])), ys
    assert ys[-1] < ys[0]

def test_the_cry_preset_itself_keeps_the_pupils():
    got = js("const f = FC.FACES.cry; return {tear: f.tear, safe: FC.tearSafe(f), left: FC.pupilShare(f, {}, 1), right: FC.pupilShare(f, {}, -1)};")
    assert got["tear"] == 1 and got["safe"]["apL"] >= 0.72 and got["safe"]["apR"] >= 0.72 and got["safe"]["pr"] >= 0.8
    assert got["left"] >= 0.8 and got["right"] >= 0.8

def test_cry_with_the_feeling_glad_keeps_the_smile():
    got = js(r"""
      const happy = FC.FACES.happy, f = FC.cryWith('happy', 0.6);
      const said = {list: [[0, 'E'], [0.5, 'M']], words: [{w: 'no', a: 0, b: 0.5, stress: 1}], end: 0.5};
      const talked = MO.talkFace(f, said, 0.1);
      return {c: f.c, w: f.w, happyC: happy.c, happyW: happy.w, tear: f.tear,
              talkTear: talked.tear, talkLeft: FC.pupilShare(talked, {}, 1), talkRight: FC.pupilShare(talked, {}, -1)};
    """)
    assert got["c"] == got["happyC"] and got["w"] == got["happyW"]
    assert got["tear"] == 0.6 and got["talkTear"] == 0.6
    assert got["talkLeft"] >= 0.8 and got["talkRight"] >= 0.8

def test_a_dry_face_is_not_changed_by_one_number():
    names = ["calm", "happy", "sad", "angry", "surprised", "sly", "laugh", "blink"]
    got = js("return D.names.map(n => { const a = FC.faceOf(n), b = FC.tearSafe(a); return Object.keys(a).every(k => a[k] === b[k]) && Object.keys(b).every(k => a[k] === b[k]); });", names=names)
    assert got == [True] * len(names)

def test_the_drop_is_drawn_from_the_small_drop_and_the_deed_cry_sets_it():
    src = (S / "face.js").read_text(encoding="utf-8")
    assert "tearDrop(f" in src and src.index("tearDrop(f") > src.index("drawFace")
    paper = (S / "paper.js").read_text(encoding="utf-8")
    assert "cryWith" in paper
