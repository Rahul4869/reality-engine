"""WHO SPEAKS IS SEEN SPEAKING (27 Dec 2026): a father said his line with his mouth shut and a listener's mouth stood open. Every line with a speaker: the clock names him, he stands in the shots that carry its words, his face to us;
a voice from outside the picture is said in the row ("outside": true); a listener's mouth shuts 0.4 s after another begins (whatifs/stage/mouth.js listen, laid on by paper.js)."""
import copy, json, os, shutil, subprocess
import pytest
from whatifs import stagerows as SR, stagewrite as ST, wholelook as WL
from tests.test_wholelook_27dec import film


def said(s, c): return [t for t in WL.faults(s, c) if "line " in t and ("speaks" in t or "speaker" in t)]


def test_a_right_film_has_no_such_fault():
    assert said(*film()) == []


def test_a_clock_without_the_speaker_is_named_with_its_line():
    s, c = copy.deepcopy(film()); c["lines"][4]["who"] = ""
    got = said(s, c); assert len(got) == 1 and "line 4 " in got[0] and "clock" in got[0], got
    assert any("line 4 " in t for t in WL.severe(s, c))


def test_a_short_film_is_checked_too():
    s, c = copy.deepcopy(film(4, moments=())); c["lines"][1]["who"] = ""; assert len(said(s, c)) == 1


def test_the_speaker_stands_in_the_shot_that_carries_his_words():
    s, c = copy.deepcopy(film()); r = s["rows"][4]; r["who"] = [p for p in r["who"] if p["person"] != "Nina"]
    got = said(s, c); assert len(got) == 1 and "line 4 " in got[0] and "not in the picture" in got[0], got
    r["outside"] = True; assert said(s, c) == []


@pytest.mark.parametrize("at, n", [(4, 0), (2, 1)])
def test_sixty_per_cent_of_the_words_is_the_line(at, n):
    """The line's six words: he is in the picture for the first four (67 per cent) or the first two (33)."""
    s, c = copy.deepcopy(film()); r = copy.deepcopy(s["rows"][4]); r["word"] = at; r["who"] = r["who"][:1]; s["rows"].insert(5, r)
    assert len(said(s, c)) == n


def test_a_speaker_whose_back_we_see_is_a_fault_and_a_card_is_nobodys_fault():
    s, c = copy.deepcopy(film()); s["rows"][4]["camera"]["over"] = "Nina"
    got = said(s, c); assert len(got) == 1 and "back" in got[0], got
    s, c = copy.deepcopy(film()); s["rows"][4].update(kind="insert", who=[], insert={"what": "note", "text": "TIP"}); assert said(s, c) == []


def test_a_name_the_stage_draws_as_one_of_them_is_that_one():
    s, c = copy.deepcopy(film()); s["lines"][3]["who"] = c["lines"][3]["who"] = "Boss"; s["rows"][3]["who"][1]["person"] = "grubb"; assert said(s, c) == []


def test_outside_is_a_word_of_a_row_and_only_true():
    row = {"place": "street", "set": "street", "who": []}
    assert SR.clean(dict(row, outside=True))["outside"] is True and "outside" not in SR.clean(dict(row, outside="no")) and "outside" not in SR.clean(dict(row, outside=None))
    r = {"kind": "scene", "who": [], "camera": {"view": "front", "on": "all", "size": "waist", "move": "still"}}
    assert ST._unseen(r, "Grubb") and not ST._unseen(dict(r, outside=True), "Grubb")      # no stand-in is put before the shut door


def js(code):
    if not shutil.which("node"): pytest.skip("node is not installed: the mouths are NOT checked")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=os.path.join(os.path.dirname(SR.__file__), "stage"))
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_listeners_mouth_shuts_and_stays_shut():
    src = open(os.path.join(os.path.dirname(SR.__file__), "stage", "paper.js"), encoding="utf-8").read(); assert "listen(Q.face, " in src
    got = js("""import { listen, heardFor } from './mouth.js'; import { FACES } from './face.js';
    const SAID = { doctor: [{ t0: 1, end: 3 }], hero: [{ t0: 5, end: 6 }] }, f = FACES.scared, o = {};
    for (const t of [0.5, 1.3, 1.42, 1.6, 2.5, 3.5, 4.5]) o[t] = listen(f, heardFor(SAID, 'hero', t, 0, 0)).o;
    const face = heardFor(SAID, 'hero', 2.5, 0, 2.2), shot = heardFor(SAID, 'hero', 3.6, 3.4, 0), own = heardFor(SAID, 'doctor', 2, 0, 0), same = listen(f, 0) === f, calm = listen(FACES.calm, 9) === FACES.calm;
    console.log(JSON.stringify({ o, face, shot, own, same, calm, brow: listen(f, 9).biL === f.biL }));""")
    o = got["o"]; assert o["0.5"] == o["1.3"] == 0.56 and 0.2 < o["1.42"] < 0.56 and all(o[k] <= 0.05 for k in ("1.6", "2.5", "3.5", "4.5")), o
    assert abs(got["face"] - 0.3) < 1e-6, "a new face is a gasp of its own, 0.4 s long"
    assert got["shot"] == 0 and got["own"] == 0 and got["same"] and got["calm"] and got["brow"]
