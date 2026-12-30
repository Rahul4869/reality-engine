"""A HIT THAT LANDS (27 Dec 2026), after the first stills: the star stood half behind the struck man's arm; a blow
from two metres got its star all the same; two heads could cut into each other. The star is drawn over everybody
with its middle on the fist; who hits stands an arm's length from the struck one, or no star and no camera punch
comes; and at that length the noses stay 0.55 m apart. Sums in node, the last one in drawn frames."""
import json
from tests.test_effects_27dec import PRE, js, _clock, _draw_paper

def _row(place, a, b, size):
    man = lambda n, spot, act, other: {"person": n, "spot": spot, "to_spot": None, "action": act, "target": other if act == "hit" else None,
                                       "faces": other, "face": "calm", "holds": None}
    return {"line": 0, "word": 0, "kind": "scene", "place": place, "light": "day", "camera": {"view": "front", "on": "all", "size": size, "move": "still"},
            "who": [man("hero", a, "hit", "father"), man("father", b, "listen", "hero")], "things": [], "insert": None, "beats": [], "wants": "", "sound": ""}

def test_the_star_stands_over_everybody_with_its_middle_where_the_fist_is():
    got = js(PRE + """
const pool = FX.makePool(), evs = FX.planShot(base({who: [P('hit', {target: [0, 0.9, 0.6], on: 'father'})]}));
FX.update(pool, evs.map(e => ({...e, at: [0.1, 0.95, 0.55]})), evs[0].t0 + 0.05, {p: [0, 1.4, 5], look: [0, 1.1, 0], fov: 38}, 16 / 9, [], {});
console.log(JSON.stringify({by: evs[0].by, on: evs[0].on, depth: pool.impact.map(o => o.material.depthTest), over: pool.impact.every(o => o.renderOrder > 8), at: pool.impact[0].position.toArray(), seen: pool.impact[0].visible}));
""")
    assert got["by"] == "hero" and got["on"] == "father" and got["seen"], got
    assert got["depth"] == [False] * 6 and got["over"], got
    assert max(abs(x - y) for x, y in zip(got["at"], [0.1, 0.95, 0.55])) < 1e-6, got

def test_who_hits_from_far_is_brought_to_arms_length_or_nothing_shows():
    got = js(PRE + """
const S = await import('./shot.js');
const spot = {a: {x: -1, z: 0}, b: {x: 1, z: 0}, s: {x: -1, z: 0, seat: [0, 0.46, 0]}};
const man = (person, sp, action, target) => ({person, spot: sp, action, target});
const run = (first) => { const shots = [{who: [man('hero', first, 'talk'), man('father', 'b', 'listen')]}, {who: [man('hero', first, 'hit', 'father'), man('father', 'b', 'listen')]}];
  S.hitStand(shots, (s, p) => ({...spot[p.spot], ...s.nearAt?.[p.person]}), {});
  return shots.map(s => ({at: s.nearAt?.hero || null, no: s.noHit || null})); };
console.log(JSON.stringify({stands: run('a'), sits: run('s'), gap: S.HIT_GAP, none: FX.planShot(base({who: [P('hit', {target: [1, 0.9, 0], on: 'father', reach: false})]}))}));
""")
    before, hit = got["stands"]
    assert hit["no"] is None and abs((1 - hit["at"]["x"]) - got["gap"]) < 1e-6, got
    assert before["at"] == hit["at"], got                                # no jump at the cut before the blow
    assert got["sits"][1]["at"] is None and got["sits"][1]["no"] == ["hero"], got
    assert got["none"] == [], got

def test_at_arms_length_the_fist_lands_and_the_noses_stay_apart(tmp_path):
    from whatifs import comicstage as CG
    for k, (place, a, b, size) in enumerate((("livingroom", "talk_l", "talk_r", "waist"), ("kitchen", "left", "right", "whole"))):
        p = CG.paper([_row(place, a, b, size)], _clock(), 0)
        out = _draw_paper(p, tmp_path, f"hm{k}", [9])
        hit = json.loads((out / "notes.json").read_text(encoding="utf-8"))["0"]["hit"]
        assert hit["fist"] <= 0.45, (place, hit)
        assert hit["nose"] >= 0.55, (place, hit)
