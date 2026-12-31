"""THE STAGE'S ACTORS (26 Dec 2026): how often and how fast they blink (measured on 20 Shorts that broke out: every 0.5 to 2.3 s, four pictures long), the sly look, and that the script may ask for it. Node runs the sums, no browser."""
import json, pathlib, subprocess
from whatifs import stagerows as SR
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"


def js(expr):
    code = f"import * as A from {json.dumps((S / 'actions.js').as_uri())}; import * as F from {json.dumps((S / 'face.js').as_uri())}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def test_a_blink_is_four_pictures_half_shut_shut_half():
    v = js("[0,1,2,3,4,5,6].map(F.closure)"); assert [round(x, 2) for x in v] == [0, 0.5, 1, 1, 0.5, 0, 0] and js("F.BLINK") == 5 / 25


def test_he_blinks_every_half_to_two_and_a_third_seconds_to_the_end_of_a_long_film():
    for seed in (1, 7):
        on = js(f"Array.from({{length: 25 * 700}}, (_, n) => A.blinkAt(n / 25, {seed}))"); starts = [i for i in range(1, len(on)) if on[i] > 0.3 and on[i - 1] <= 0.3]; gaps = [(b - a) / 25 for a, b in zip(starts, starts[1:])]
        assert starts[0] <= 2 * 25 and min(gaps) >= 0.45 and max(gaps) <= 2.4 and starts[-1] > 25 * 696 and len({round(g, 1) for g in gaps}) > 10


def test_the_script_may_ask_for_the_sly_look_and_every_deed_it_may_ask_for_is_there():
    assert "sly_look" in SR.ACTIONS and js(f"{json.dumps(list(SR.ACTIONS))}.filter(n => !A.DEEDS[n])") == []
    p = (S / "paper.js").read_text(encoding="utf-8"); assert "ACT.slyFace(" in p and p.index("f.eye = V(...c.p)") < p.index("f.sim(body(")      # the camera is known before the lagging parts are walked
