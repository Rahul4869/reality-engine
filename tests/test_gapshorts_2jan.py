"""The Shorts and covers of a 3D film (2 Jan 2027, gaps S2-S5, S7, S8/L4/1513). Nothing is drawn: a stand-in drawer writes down what it was asked; the story is invented."""
import copy, json, os, types
import pytest
from PIL import Image
from tests.test_kit3d_2jan import V, PAPER, _script, kit, world      # noqa: F401
from whatifs import kit3d as KT, loudcover as LC, scenecut as SC, scenemend as SM, filmteaser as FT, setfilm as SF


def _paper():
    q = copy.deepcopy(PAPER); q["shots"][3]["who"]["ann"]["do"] = [["fall_standing", "-0.4"]]; q["shots"][2]["who"]["ben"]["face"] = "shock"; return q

@pytest.fixture
def drawn(monkeypatch):
    """The drawer as a list: each call (first picture, last, the paper's shots); lost[i] = what call i reports as lost."""
    box = types.SimpleNamespace(calls=[], lost={}, faces=[[0, .5, .3, .1]], fail=set())
    def draw(paper, words, a, b, path, size=KT.SIZE):
        i = len(box.calls); box.calls.append((a, b, copy.deepcopy(paper["shots"]), size))
        if i in box.fail: raise RuntimeError("the machine died")
        with open(path, "wb") as f: f.write(b"film")
        return {"lost": box.lost.get(i, []), "faces": [[a + x[0], *x[1:]] for x in box.faces]}
    monkeypatch.setattr(KT, "draw", draw)
    from whatifs import filefix as FIX
    from whatifs import comicstage as CG
    monkeypatch.setattr(CG, "joined_list", lambda parts: "x")
    monkeypatch.setattr(FIX, "join", lambda parts, out, lst: open(out, "wb").write(b"joined"))
    return box

CUTS = [(0.0, 20.0, 20.0), (28.0, 35.0, 7.0)]

def test_s2_where_the_faces_stand_lies_beside_the_short(drawn, tmp_path):
    out = str(tmp_path / "silent.mp4"); KT.short(_script(_paper()), V, CUTS, out)
    got = json.load(open(out + ".faces.json")); assert got and got[0] == [0.0, .5, .3, .1] and max(g[0] for g in got) > 19

def test_s3_a_lost_person_is_staged_again_and_never_passed_on(drawn, tmp_path):
    drawn.lost = {0: [2], 1: [2]}; KT.short(_script(_paper()), V, [(7.0, 15.0, 8.0)], str(tmp_path / "s.mp4"))
    assert [c[2][1].get("up") for c in drawn.calls] == [None, {"swing": 180}, {"keep": 1, "thing": False}]

def test_s3_the_drawers_no_is_read(monkeypatch, tmp_path):
    from whatifs import comicstage as CG
    said = 'PAGE 0 upright shot4: one; ann, 10 degrees round, 0 higher, NO FREE PLACE FOUND, old angle kept\nPAGE 1 upright shot6: thing; a thing, SOMETHING STILL IN FRONT\n{"missing": 0}\n'
    monkeypatch.setattr(CG, "ready", lambda: None); monkeypatch.setattr(KT.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=said, stderr="")); monkeypatch.setattr(KT, "_black", lambda *a: 0)
    assert KT.run_draw(PAPER, [], str(tmp_path), 0, 1)["lost"] == [4, 6]

def test_s5_it_opens_with_its_strongest_act_and_then_goes_from_its_beginning(drawn, tmp_path, setting):
    from whatifs import acting as AC
    KT.short(_script(_paper()), V, [(7.0, 27.0, 20.0)], str(tmp_path / "s.mp4"), act=True); d = int(round(AC.FIRST_ACT_S * KT.FPS))
    a, b = drawn.calls[0][:2]; assert 21.0 * KT.FPS <= a <= 23 * KT.FPS and b - a == d and drawn.calls[1][0] == 7 * KT.FPS + d

def test_s4_the_first_words_are_chosen_from_what_the_3d_paper_shows():
    s = dict(_script(_paper()), drawer="kit3d"); s["rows"][0]["who"] = [{"person": "dragon", "action": "roar"}]; s["lines"][0]["seen"] = "a dragon roars"
    seen, persons, actions = SC._seen_people(s, V, {"t0": 0.0, "t1": 20.0, "i": 0, "j": 2, "w": 0, "s": 0})
    assert "dragon" not in seen and "ann" in seen and persons == {"ann", "ben"} and "run" in actions

def test_s4_the_face_that_hears_is_one_the_paper_shows():
    s = dict(_script(_paper()), drawer="kit3d", rows=[]); v = dict(V, clock=dict(V["clock"]))
    assert FT.hearer(s, v, "ann", 3.0, 200.0) == 15.5

def test_s7_a_bad_second_of_a_3d_short_is_staged_another_way(monkeypatch, drawn, tmp_path):
    monkeypatch.setattr(SC, "pieces", lambda voice, p: [(7.0, 15.0, 8.0)]); out = str(tmp_path / "silent.mp4")
    script = _script(_paper()); before = copy.deepcopy(script)
    assert SM.other_view("SC1", script, V, {"ep": "SH1", "pre": True}, "", str(tmp_path), [2.0], out) is True and script == before      # the long film's stored paper is not touched
    assert drawn.calls[-1][2][1].get("up") == {"swing": 180} and os.path.isfile(out)

def test_covers_of_a_3d_film_come_out_of_its_own_picture_and_no_painter_is_paid(monkeypatch, world, tmp_path):
    wd = world.wd("cov"); os.makedirs(wd, exist_ok=True); json.dump(V, open(os.path.join(wd, "voice.json"), "w"))
    made = []
    def cover(script, v, t, words, path):
        made.append((t, words)); Image.new("RGB", (1280, 720), (200, 90 + 20 * len(made), 40)).save(path); return path
    monkeypatch.setattr(KT, "cover", cover, raising=False); monkeypatch.setattr(LC, "_buy_one", lambda *a, **k: pytest.fail("a painted picture was bought"))
    monkeypatch.setattr(LC, "_vision", lambda some, *a, **k: [c["faults"].extend([("lit", "no coloured light"), ("realistic", "looks like a photograph")]) for c in some] and True)
    ideas = [{"word": "RUN", "from_line": 3, "moment": "a", "thing_giant": "x"}, {"word": "WHO?", "from_line": 2, "moment": "b", "thing_giant": "y"}]
    world.p["loud_ideas"] = ideas
    got = LC.make(world.p, dict(_script(_paper()), drawer="kit3d"), wd, None)
    assert [m[1] for m in made] == ["RUN", "WHO?"] and 21 <= made[0][0] < 24.5 and len(LC.pick(got, wd, "SC1")) == 2

def test_the_way_back_has_letters_and_faces_too(monkeypatch, tmp_path):
    json.dump(V, open(tmp_path / "voice.json", "w")); made = []
    def cover(script, v, t, words, path): made.append(words); Image.new("RGB", (1280, 720)).save(path); return path
    monkeypatch.setattr(KT, "cover", cover, raising=False)
    assert len(KT.covers({"id": "SC1", "title": "What if a door opened under the ice"}, _script(_paper()), str(tmp_path))) == 2 and all(made)

def test_each_piece_has_its_own_switch(setting, monkeypatch, drawn, tmp_path):
    setting("KIT_VIEW_ON", "FALSE"); setting("KIT_SEEN_ON", "FALSE"); setting("KIT_FACES_ON", "FALSE"); setting("KIT_LOST_ON", "FALSE")
    s = dict(_script(_paper()), drawer="kit3d"); s["lines"][0]["seen"] = "a dragon roars"
    assert SM.other_view("SC1", s, V, {"ep": "SH1"}, "", str(tmp_path), [2.0], str(tmp_path / "a.mp4")) is False
    assert "dragon" in SC._seen_people(s, V, {"t0": 0.0, "t1": 20.0, "i": 0, "j": 2, "w": 0, "s": 0})[0]
    drawn.lost = {0: [1]}; out = str(tmp_path / "s.mp4"); KT.short(s, V, [(0.0, 7.0, 7.0)], out); assert len(drawn.calls) == 1 and not os.path.exists(out + ".faces.json")

def test_nobody_lying_is_put_on_a_cover():
    paper = {"place": "road", "cast": {"ann": {}, "ben": {}}, "shots": [{"from": "+0", "who": {"ann": {"at": "yard", "as": "lie"}, "ben": {"at": "yard_back", "as": "stand"}}, "cam": {"on": "ann"}}]}
    assert KT._down(paper, 0) == {"ann"} and [x[0] for x in KT.faces_at({"kit3d": paper}, V, 0.5)] == ["ben"]
