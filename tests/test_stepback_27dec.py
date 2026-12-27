"""Who laughs or cries has room to bend: whatifs/stage/shot.js stepBack, and its place in paper.js (27 Dec 2026: the brother's head went into the hero's face)."""
import json, pathlib, shutil, subprocess
import pytest

S = pathlib.Path(__file__).resolve().parent.parent / "whatifs" / "stage"


def js(code):
    if not shutil.which("node"): pytest.skip("node is not installed: the step back is NOT checked")
    r = subprocess.run(["node", "--input-type=module", "-"], input="const M=await import(%s);\n" % json.dumps((S / "shot.js").as_uri()) + code, cwd=str(S), capture_output=True, text=True, timeout=60)
    if "Cannot find package 'three'" in r.stderr: pytest.skip("three.js is not installed: the step back is NOT checked")
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def test_he_steps_back_until_the_other_is_out_of_reach_and_never_into_a_wall_or_a_table():
    got = js("""const a={x:0,z:2}, o={x:1.15,z:2}; const d=(p,q)=>Math.hypot(p.x-q.x,p.z-q.z); const b=M.stepBack(a,[o]);
      console.log(JSON.stringify([d(b,o), Math.abs(b.z-2), M.stepBack({x:-1,z:2},[o]), M.stepBack(a,[o],{inside:[-0.6,4,0,3,0,5]}), M.stepBack(a,[o],{solids:[{min:{x:-0.8,z:1.5},max:{x:-0.4,z:2.5}}]}), M.stepBack(a,[]), M.BOW_M]));""")
    assert abs(got[0] - got[6]) < 1e-6 and got[1] < 1e-9 and got[2:6] == [None] * 4


def test_the_drawer_asks_for_it_before_the_first_frame():
    code = (S / "paper.js").read_text(encoding="utf-8")
    assert code.index("const placed = ") < code.index("stepBack(a, ") < code.index("const marks = ") and "stepBack, BOW" in code.split("const NEAR")[0]
