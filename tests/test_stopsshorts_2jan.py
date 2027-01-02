"""STOPS_3D rows of the Shorts (2 Jan 2027): what code can set right is set right, and no Short or film is given up for it."""
import datetime as dt, json, shutil, subprocess
from pathlib import Path
import pytest
from whatifs import core, comicfilm as CF, comicstage as CG, loudcover as LC, scenecut as SC, voiceheard as VH
from tests.test_scenecut_26dec import LID, NOW, _kept, _long, film, road      # noqa: F401

STAGE = Path(__file__).resolve().parents[1] / "whatifs" / "stage"

def _row(ep): return next(r for r in core.store().rows("Specials") if r.get("id") == ep)

def test_row_6_a_word_count_alone_holds_no_short(road, tmp_path, monkeypatch):
    from whatifs import storyrun as STR
    _long(); _kept(tmp_path, *film()); seen = []; real = STR.gate
    monkeypatch.setattr(STR, "gate", lambda ep, kind, rows: seen.extend(rows) or real(ep, kind, rows))
    monkeypatch.setattr(VH, "check_file", lambda *a, **k: {"fail": True, "bad_lines": [9, 10], "line": "90 of 100 words"}); monkeypatch.setattr(CF, "missed", lambda *a, **k: [])
    SC.run(LID, NOW); assert [r[1] for r in seen if r[0] == "story_sound"] == [""], seen

def test_row_9_two_pieces_that_failed_take_no_later_short_from_the_film(road, tmp_path):
    _long(); _kept(tmp_path, *film()); n = max(2, SC.room(NOW))
    SC._keep(LID, {"made": [{"ep": f"x{k}", "scene": 90 + k, "failed": "3 tries did not finish it"} for k in range(n)], "now": None, "no": ""}, NOW)
    assert SC.due(NOW) == LID

def test_row_10_a_drawing_our_machine_could_not_make_is_no_try(road, tmp_path, monkeypatch):
    def nothing(*a, **k): raise CG.NotDrawn("3 black pictures")
    _long(); _kept(tmp_path, *film()); monkeypatch.setattr(SC, "draw", nothing)
    assert not SC.run(LID, NOW)["ok"]; st = SC._state(LID)
    assert st["now"]["tries"] == 0 and st.get("rest") and st["no"] == "" and SC.due(NOW + dt.timedelta(days=1, hours=1)) == LID

def test_row_11_a_film_with_no_question_and_answer_still_gets_its_best_run(road, tmp_path):
    script, voice = film(ask=None)
    assert SC.candidates(script, voice) == [] and SC.candidates(script, voice, loose=True)
    _long(); _kept(tmp_path, script, voice); got = SC.run(LID, NOW); assert got["ok"], got
    assert SC.SHORT_S[0] <= float(_row(got["id"])["sec"]) <= SC.SHORT_S[1] + 8

def test_row_21_fingers_and_the_hero_unseen_are_notes_after_their_second_try():
    assert {"fingers", "seen"} <= set(LC.NOTED)

def test_row_21_a_judge_silent_about_realistic_names_no_fault(tmp_path):
    src = Path(LC.__file__).read_text(encoding="utf-8")
    assert 'strip().lower() in ("yes", "y", "true"): c["faults"].append(("realistic"' in src

def test_the_words_the_writer_is_checked_on_are_in_what_it_is_asked():
    assert "Each lasts 25 to 45 seconds" in SC.MARKS_SYS and "does not trail off" in SC.MARKS_SYS
    assert "never begins with Then, So, And, But or Wait" in SC.HOOKWORDS_SYS and "at least two words" in SC.HOOKWORDS_SYS
    assert "never a photograph, never rounded or cute" in LC.OURS_KIT and "3D" in LC.OURS_KIT

def test_a_phone_shot_with_no_free_place_goes_back_until_everybody_is_in_it(tmp_path):
    three = STAGE / "node_modules" / "three" / "build" / "three.module.js"
    if not shutil.which("node") or not three.is_file(): pytest.skip("node and three.js are on the drawing machines")
    src = Path(SC.__file__).parent / "stage3d" / "upright.js"
    (tmp_path / "up.mjs").write_text(src.read_text(encoding="utf-8").replace("from 'three'", f"from '{three.as_uri()}'"), encoding="utf-8")
    (tmp_path / "t.mjs").write_text(f"""
import * as THREE from '{three.as_uri()}'; import {{ plan, ASPECT }} from './up.mjs';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const man = x => ({{ o: {{ visible: true }}, J: {{ pH: V(x, 1.65, 0), pC: V(x, 1.3, 0), hip: V(x, 0.95, 0), headUp: V(0, 1, 0), headFw: V(0, 0, 1) }} }});
const w = {{ begin() {{}}, step() {{}}, f: {{ ann: man(-1.4), ben: man(1.4) }} }};
const S = {{ a: 0, b: 2, who: ['ann', 'ben'], up: {{}}, cam: () => ({{ p: [0, 1.6, 7], l: [0, 1.2, 0], fov: 32 }}) }};
const P = plan(w, S, {{ free: () => false }}), c = P.cam(1), p = V(...c.p), f = V(...c.l).sub(p).normalize(), r = f.clone().cross(V(0, 1, 0)).normalize(), u = r.clone().cross(f), th = Math.tan(c.fov * Math.PI / 360);
const at = [-1.4, 1.4].map(x => {{ const d = V(x, 1.89, 0).sub(p), z = d.dot(f); return [d.dot(r) / (z * th * ASPECT), d.dot(u) / (z * th)]; }});
console.log(JSON.stringify({{ lost: P.lost, at }}));
""", encoding="utf-8")
    r = subprocess.run(["node", "t.mjs"], cwd=tmp_path, capture_output=True, text=True, timeout=120); assert r.returncode == 0, r.stderr[-800:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["lost"] and all(abs(x) <= 0.9 and abs(y) <= 0.9 for x, y in got["at"]), got
