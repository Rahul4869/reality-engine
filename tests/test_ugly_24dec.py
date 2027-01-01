"""AN UGLY FILM BEFORE THE BEAUTIFUL ONE (24 Dec 2026, board S7). The eye and the writers are stand-ins: no key, no network, no money. That a model finds a riddle is NOT shown here: that needs a paid try."""
import copy, os, subprocess
import numpy as np, pytest
from whatifs import core, models as M, storypics as SP, storyrun as STR, storyshort as ST, storyugly as U, storyview as VIEW
from whatifs.storyshort import first_list      # the sixteen that are made; the tests' own list holds the five old ones
from tests.test_story_pics import first
from tools.ugly_film import film
from tests.test_story_run import road      # noqa: F401 - fixture: the real run offline

SIXTEEN = first_list(); SAID = {"moved": "A cake falls.", "cause": "unclear", "wanted": "He wants his mother to laugh.", "changed": "She laughs.", "cost": "The cake."}
def tale(n, id_="new-one"): return dict(copy.deepcopy(next(s for s in SIXTEEN if s["id"] == n)), id=id_)
def dots(im): return np.asarray(im).astype(int)


# ------------------------------------------------------------------ the film of shapes
def test_every_story_becomes_moments_on_the_clock_of_its_lines_and_at_most_three_sheets():
    for st in SIXTEEN:
        shots, heard = U.clock(st); all_ = U.moments(st); assert shots[0][1] == 0 and all(a[2] == pytest.approx(b[1]) for a, b in zip(shots, shots[1:])) and shots[-1][2] == pytest.approx(ST.seconds(st), abs=.2), st["id"]
        assert [k for k, *_ in shots] == list(range(1, len(ST.shots(st)) + 1)) and len(heard) == len(ST.spoken(st)) and [s for s, _w in heard] == sorted(s for s, _w in heard) and {k for k, *_ in all_} == {k for k, *_ in shots} and len(all_) <= U.MOST
        sh = U.sheets(st); assert 1 <= len(sh) <= 3 and all(im.width == U.ROW * U.PX and im.height <= U.ROWS * 320 for im in sh), st["id"]
        ask = U.asked(st); assert all(l["say"] in ask for l in ST.spoken(st)) and st["title"] not in ask and st["power"] not in ask and st["rule"] not in ask      # he hears the lines and never what the maker thinks

def test_a_moment_is_270_by_480_and_what_moves_is_seen_to_move():
    st = tale("take-back"); a, b = U.moment(st, 1, 0), U.moment(st, 1, 1); assert a.size == (270, 480)
    pink = lambda im: np.nonzero((np.abs(dots(im) - U.HUES["pink"]).sum(axis=2) < 12))[0]; assert pink(b).max() > pink(a).max() + 60      # the cake falls
    assert ("", "pink cake", "FALLS", (0, .25)) in U._does(st, ST.shots(st)[0]) and np.abs(dots(U.moment(st, 1, .5)) - dots(U.moment(st, 1, .5))).sum() == 0
    x = ST.shots(st)[0]; x["reverse"] = True; assert (dots(U.moment(st, 1, 0)) == dots(b)).all()      # one that runs backwards begins with its end

def test_a_cause_that_only_the_paper_knows_is_in_no_shape_and_on_no_word():
    st = first(); x = dict(ST.shots(st)[0], figures=["YOU"], start="The young man stands before a lamp.", act="Because he told a lie, the lamp falls."); assert U._does(st, x) == [("", "lamp", "FALLS", (0, .25))]
    assert U._does(st, dict(x, act="He takes it back, so his hand drops and the picture moves closer.")) == [("YOU", "", "HAND FALLS", (0, 0))]      # the camera's way is nobody's deed, and a hand takes nobody with it

def test_two_people_never_wear_one_colour():
    for st in SIXTEEN: h = U._hues(st); assert len(set(h.values())) == len(h) and all(U._name(c) in U.asked(st) for c in h.values()), st["id"]

def test_whoever_wants_to_watch_it_gets_a_film_of_its_length(tmp_path):
    st = tale("take-back"); p = film(st, str(tmp_path / "u.mp4"), fps=4); out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().split(",")
    assert out[:2] == ["270", "480"] and float(out[2]) == pytest.approx(U.clock(st)[0][-1][2], abs=.5)


# ------------------------------------------------------------------ one look, and once back
@pytest.fixture
def eye(monkeypatch, setting):
    setting("STORY_UGLY_ON", "TRUE"); e = type("E", (), {"looks": [], "said": dict(SAID), "lost": [], "anew": 0})()
    def look(system, prompt, images, episode=None, roles=None): e.looks.append((prompt, len(images), roles)); return e.said
    def anew(st, sg, ep): e.anew += 1; e.sg = sg; two = copy.deepcopy(st); ST.shots(two)[3]["start"] += " Told anew."; return two
    monkeypatch.setattr(M, "ask_vision", look); monkeypatch.setattr(VIEW, "missed", lambda st, a, ep: e.lost); monkeypatch.setattr(VIEW, "anew", anew); return e

def test_a_riddle_goes_back_once_and_the_story_is_looked_at_once(eye):
    st = tale("take-back"); eye.lost = ["happened"]; two, note = U.before(st, "SHU1")
    assert len(eye.looks) == 1 and eye.looks[0][1] == len(U.sheets(st)) and eye.looks[0][2] == ("gem_flash",) and eye.anew == 1 and eye.sg["lost"] == ["happened"] and "A cake falls. Why: unclear" in eye.sg["answer"]["about"]
    assert ST.shots(two)[3]["start"].endswith("Told anew.") and "did not show what happened" in note and [l["say"] for l in ST.spoken(two)] == [l["say"] for l in ST.spoken(st)] and "Told anew" not in str(st)
    again, note = U.before(two, "SHU2"); assert again is two and note == "" and len(eye.looks) == 1 and eye.anew == 1

def test_an_understood_story_stays_as_it_is(eye):
    st = tale("take-back"); same, note = U.before(st, "SHU1"); assert note == "" and eye.anew == 0 and {k: v for k, v in same.items() if k != "ugly"} == st

@pytest.mark.parametrize("what", ["off", "ready", "no lines", "no answer", "half an answer", "broken"])
def test_it_holds_nothing_and_looks_at_no_story_that_nobody_would_mend(eye, setting, monkeypatch, what):
    st = tale("take-back"); eye.lost = ["wanted"]
    if what == "off": setting("STORY_UGLY_ON", "FALSE")
    if what == "ready": monkeypatch.setattr(ST, "first_list", lambda: [st])
    if what == "no lines": st.pop("core")
    if what == "no answer": eye.said = None
    if what == "half an answer": eye.said = {"moved": "A cake falls."}
    if what == "broken": monkeypatch.setattr(M, "ask_vision", lambda *a, **k: 1 / 0)
    assert U.before(st, "SHU1") == (st, "") and eye.anew == 0 and len(eye.looks) == (what in ("no answer", "half an answer"))

def test_nobody_with_a_better_picture_leaves_the_story_and_says_so(eye, monkeypatch):
    monkeypatch.setattr(VIEW, "anew", lambda *a: None); eye.lost = ["wanted", "changed"]; st = tale("take-back"); same, note = U.before(st, "SHU1"); assert ST.shots(same) == ST.shots(st) and "what he wanted and what is different at the end" in note and "anew" not in note

def test_the_public_log_never_says_what_the_look_said(eye, monkeypatch):
    told = []; monkeypatch.setattr(U, "log", lambda m, *a, **k: told.append(m)); eye.lost = ["wanted"]; U.before(tale("take-back"), "SHU1"); assert len(told) == 1 and "cake" not in told[0].lower() and "mother" not in told[0].lower()


# ------------------------------------------------------------------ in the run, and its price
def test_the_run_looks_at_it_before_its_first_picture_and_never_once_something_is_paid(road, monkeypatch, setting):
    setting("STORY_UGLY_ON", "TRUE"); order = []; monkeypatch.setattr(U, "before", lambda st, ep: order.append("ugly") or (dict(st, ugly=True), "the ugly film did not show what he wanted"))
    def zero(st, ep, wd): order.append(("picture", st.get("ugly"))); raise SP.Held("stop here")
    monkeypatch.setattr(SP, "frame_zero", zero); STR.run(force=True, publish=False); assert order == ["ugly", ("picture", True)]
    order.clear(); monkeypatch.setattr(SP, "back", lambda st, wd: open(os.path.join(wd, SP.BACK), "w").write("{}")); STR.run(force=True, publish=False); assert order == [("picture", None)]

def test_its_price_stands_in_the_plan_only_while_it_is_on(setting, monkeypatch):
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (STORY_3D_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    assert core.DEFAULTS["STORY_UGLY_ON"][0] == "TRUE"; setting("STORY_UGLY_ON", "FALSE"); assert "ugly_film" not in {x["key"] for x in STR.lines([])}
    setting("STORY_UGLY_ON", "TRUE"); line = next(x for x in STR.lines([]) if x["key"] == "ugly_film"); assert 0 < line["inr"] <= 4
