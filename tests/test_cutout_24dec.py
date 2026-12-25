"""24 Dec 2026, CUT-OUTS AND EFFECTS: a thing cut out of an earlier picture and laid on another shot, one soft effect a shot, a cut asked for its faults without any model. No key, no network, no money, no weights."""
import glob, json, os
import numpy as np, pytest
from whatifs import core, models as M, publish as PUB, shorts2 as SH, storymask as CUT, storyfx as FX, storylayer as LAY, storylift as LIFT, storypics as SP, storyrun as STR, storyshort as ST, storytake as TK
from whatifs.storyshort import cast, first_list as shipped      # as they ship (tests/conftest.py)
from tests.test_size_24dec import grey, light
from tests.test_story_pics import eye, first, road      # noqa: F401 - fixture
from tests.test_story_write import codes, raw      # noqa: F401
cv2 = pytest.importorskip("cv2")
DATA = os.path.join(os.path.dirname(__file__), "data", "cuts")

# ------------------------------------------------------------------ is a cut clean? Real ones of 23 and 24 December
def asked(name, by): g = cv2.imread(os.path.join(DATA, f"{name}.jpg")); return CUT.check(CUT.measured(g, CUT.whole(cv2.imread(os.path.join(DATA, f"{name}_{by}.png"), 0).astype(np.float32) / 255)))

@pytest.mark.parametrize("name", ["frank", "grubb", "lady", "s05_t", "tom_t"])
def test_the_good_cuts_are_passed(name): assert asked(name, "birefnet") == ""

@pytest.mark.parametrize("name,why", [("frank", "sees through"), ("grubb", "sees through"), ("s05_t", "sees through"), ("s06_t", "holes")])
def test_the_cuts_with_holes_and_fog_are_refused_and_it_is_said_why(name, why): assert why in asked(name, "isnet")

def scene(tmp_path, w=300, h=500):
    """A brown figure on a blue ground, and its true mask: (the picture's path, the mask 0 to 1)."""
    g = np.full((h, w, 3), (200, 120, 60), np.uint8); a = np.zeros((h, w), np.uint8); cv2.ellipse(a, (150, 190), (60, 70), 0, 0, 360, 255, -1); cv2.rectangle(a, (110, 240), (190, 400), 255, -1); a = cv2.GaussianBlur(a, (0, 0), 0.8); m = a[:, :, None] / 255.0; g = np.uint8(g * (1 - m) + np.float32((40, 90, 160)) * m); p = str(tmp_path / "p.png"); cv2.imwrite(p, g); return p, a.astype(np.float32) / 255

BOX = (0.3, 0.24, 0.7, 0.81)
def test_each_fault_has_its_own_reason(tmp_path):
    p, a = scene(tmp_path); g = cv2.imread(p); box = (90, 120, 210, 405); say = lambda m, b=box: CUT.check(CUT.measured(g, m, b)); assert say(a) == ""
    m = a.copy(); m[260:330, 130:170] = 0; assert "holes" in say(m)
    m = a.copy(); m[260:330, 130:170] = 0.6; assert "sees through" in say(m)
    m = a.copy(); m[230:290] = 0; m[330:350] = 0; assert say(m) == "it is in pieces"
    m = a.copy(); m[200:480, 230:290] = 1; assert "beside" in say(m)
    assert "nearly nothing" in say(np.zeros_like(a)) and "something else" in say(a, (0, 0, 300, 500)) and "something else" in say(a, (60, 250, 240, 500))
    assert "fog" in say(cv2.GaussianBlur(a, (0, 0), 3)) or "sees through" in say(cv2.GaussianBlur(a, (0, 0), 3))
    assert "old ground" in say(cv2.GaussianBlur(cv2.dilate(a, np.ones((13, 13))), (0, 0), 0.8))

def test_a_cut_is_trimmed_bare_of_the_old_ground_and_says_where_it_lay(tmp_path, monkeypatch):
    p, a = scene(tmp_path); did = []
    def masked(crop, out): did.append(cv2.imread(crop).shape[:2]); y0 = round((0.24 - 0.1 * 0.57) * 500 - 0.5); x0 = int((0.3 - 0.1 * 0.4) * 300); h, w = did[-1]; cv2.imwrite(out, np.uint8(a[y0:y0 + h, x0:x0 + w] * 255)); return out
    monkeypatch.setattr(CUT, "masked", masked); r = CUT.cut(p, BOX, str(tmp_path / "o.png")); assert r["file"] and r["why"] == "" and r["open"] == [] and len(did) == 1, r
    im = cv2.imread(r["file"], cv2.IMREAD_UNCHANGED); assert im.shape[2] == 4 and im.shape[0] < 300 and im.shape[1] < 140 and r["at"][0] == pytest.approx(0.3, abs=0.03) and r["at"][3] == pytest.approx(0.8, abs=0.03)
    half = (im[:, :, 3] > 60) & (im[:, :, 3] < 200); assert half.any() and im[:, :, 0][half].mean() < 90      # the rim is brown, not half blue

def test_a_thing_that_goes_on_past_its_box_is_cut_once_more_with_more_of_the_picture_and_a_side_that_stays_cut_off_is_told(tmp_path, monkeypatch):
    p, a = scene(tmp_path); did = []
    def masked(crop, out): h, w = cv2.imread(crop).shape[:2]; did.append((h, w)); m = np.zeros((h, w), np.uint8); m[h // 8:, w // 8:7 * w // 8] = 255; cv2.imwrite(out, m); return out      # it fills the crop down to its lower edge, again and again
    monkeypatch.setattr(CUT, "masked", masked); r = CUT.cut(p, (0.3, 0.24, 0.7, 0.55), str(tmp_path / "o.png")); assert len(did) == 2 and did[1][0] > did[0][0] + 50 and r["numbers"]["open"] == ["bottom"], (did, r)

def test_a_cutter_that_cannot_work_stops_nothing(tmp_path, monkeypatch):
    p, _a = scene(tmp_path); monkeypatch.setattr(CUT, "masked", lambda *a: (_ for _ in ()).throw(RuntimeError("no memory"))); r = CUT.cut(p, BOX, str(tmp_path / "o.png")); assert r["file"] == "" and "could not work" in r["why"]

# ------------------------------------------------------------------ the cutter's file
@pytest.fixture
def store(tmp_path, monkeypatch):
    """Our own store as a folder, the pinned address as a function; the right file is the five letters 'right'."""
    import hashlib
    monkeypatch.setattr(core, "WORK", str(tmp_path / "w")); monkeypatch.setattr(PUB, "_fake_drive", lambda: str(tmp_path)); monkeypatch.setitem(CUT.WEIGHTS, "sha256", hashlib.sha256(b"right").hexdigest()); s = type("S", (), {"at": tmp_path / CUT.WEIGHTS["name"], "web": b"right", "asked": 0})()
    def fetched(path): s.asked += 1; open(path, "wb").write(s.web); return path
    monkeypatch.setattr(CUT, "_fetched", fetched); return s

def test_the_file_comes_from_our_own_store_and_is_fetched_only_once_in_its_life(store, tmp_path, monkeypatch):
    p = CUT.weights(); assert open(p, "rb").read() == b"right" and store.asked == 1 and store.at.read_bytes() == b"right"      # not there: fetched, checked, put there
    monkeypatch.setattr(core, "WORK", str(tmp_path / "w2")); assert open(CUT.weights(), "rb").read() == b"right" and store.asked == 1      # another machine: out of the store
    assert CUT.weights() and store.asked == 1

def test_a_file_with_another_sum_is_never_used(store):
    store.at.write_bytes(b"wrong"); assert open(CUT.weights(), "rb").read() == b"right" and store.asked == 1
    os.remove(CUT.weights()); store.at.write_bytes(b"wrong"); store.web = b"other"
    with pytest.raises(RuntimeError, match="no longer the one we know"): CUT.weights()

def test_nothing_is_fetched_in_a_test_and_the_address_is_the_makers_own_release():
    assert core.FAKE and CUT.WEIGHTS["from"].startswith("https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/") and len(CUT.WEIGHTS["sha256"]) == 64
    with pytest.raises(RuntimeError, match="not fetched"): CUT._fetched("x")

# ------------------------------------------------------------------ the two fields on paper
def last(**k):
    """The sample story whose last shot is a new picture with these fields."""
    r = raw(); x = r["beats"][-1]["shots"][-1]; [x.pop(c, None) for c in ("same", "like", "reverse", "take", "near", "flip", "light", "layers")]; x["figures"] = []; x.update(k); return r

@pytest.fixture(autouse=True)
def look(eye, monkeypatch):
    """The look at a cut beside its old place: what it answers, and what it was asked."""
    s = type("S", (), {"says": {"old_place": False, "missing": False, "wrong": ""}, "asked": []})(); real = M.ask_vision
    def ask(system, text, images, **k): return (s.asked.append((text, len(images))), s.says)[1] if "minds every fault" in system else real(system, text, images, **k)
    monkeypatch.setattr(M, "ask_vision", ask); return s

def one(**k): return {"what": "the red kettle", "of": 1, "from": "below", "to": "below", "size": "half", "how": "rises", **k}

def test_the_fields_are_read_and_what_is_wrong_is_said():
    x = ST.shots(ST.read(last(lifted=[one()], effect="white flash")))[-1]; assert x["lifted"] == [one()] and x["effect"] == "white flash"
    x = ST.shots(ST.read(last(lifted=[{"what": "the kettle", "of": "1", "to": "her left hand"}])))[-1]["lifted"][0]; assert x == {"what": "the kettle", "of": 1, "to": "her left hand", "size": "half", "how": "slides"}
    who = raw()["figures"][0]["id"]; assert ST.shots(ST.read(last(lifted=[one(of=who.lower())])))[-1]["lifted"][0]["of"] == who
    n = len(ST.shots(ST.read(raw())))
    for bad, why in ((dict(lifted=[one(of=n)]), "does not come before it"), (dict(lifted=[one(of="NOBODY")]), "no figure"), (dict(lifted=[one(how="explodes")]), "how it moves"), (dict(lifted=[one()] * 3), "lifted"), (dict(effect="disco"), "effect is 'disco'")):
        with pytest.raises(ST.Unread, match=why): ST.read(last(**bad))

def says(r): return " | ".join(LIFT.wrong(ST.read(r)))

def test_a_thing_is_never_seen_twice():
    assert says(last(lifted=[one()])) == "" and "lifted" not in codes(ST.read(last(lifted=[one()])))
    r = last(lifted=[one()], same=1); assert "one would see it twice" in says(r) and "lifted" in codes(ST.read(r))
    assert says(last(lifted=[one()], same=1, near="the open window")) == "" and "twice" in says(last(lifted=[one()], same=1, near="the red kettle"))
    x = one(how="shakes"); del x["from"], x["to"]; assert says(last(lifted=[x], same=1)) == "" and "from where it comes" in says(last(lifted=[x])); x["how"] = "slides"; assert "only shake" in says(last(lifted=[x], same=1))
    f = raw()["figures"][0]["id"]; r = last(lifted=[one(of=f)]); assert says(r) == ""; r["beats"][-1]["shots"][-1]["figures"] = [f]; assert "would see two" in says(r)

def test_slow_needs_a_clip_and_a_film_is_no_puppet_show():
    assert "a picture and no clip" in says(last(effect="slow")) and says(last(effect="slow", same=ST.filmed(ST.read(raw()))[0], take="again")) == ""
    r = raw(); xs = [x for b in r["beats"] for x in b["shots"]][1:]
    for x in xs[:LIFT.FILM_MOST + 1]: x["lifted"] = [one()]
    assert f"at most {LIFT.FILM_MOST}" in says(r)

def test_the_writer_is_told_of_both_and_of_the_rule():
    f = ST.form(); assert '"lifted"' in f and '"effect"' in f and "A LIFTED THING LIES ON ANOTHER PICTURE" in f and all(e in f for e in FX.EFFECTS) and "@@" not in f

def test_the_looks_are_priced_before_the_film():
    x = ST.shots(ST.read(last(lifted=[one(to="the table"), one(of=raw()["figures"][0]["id"])])))[-1]; assert LIFT.looks(x) == 4 and LIFT.looks({}) == 0      # the kettle, the table, and each of the two cuts
    a, b = [{"src": "picture", "type": "still"}], [{"src": "picture", "type": "still", "lifted": 2}]; cost = lambda s: next(r for r in STR.priced(s) if r[0] == "story_looks") if hasattr(STR, "priced") else None; assert cost(a) is None or cost(b)[1] == cost(a)[1] + 2

# ------------------------------------------------------------------ where it stands
def ends(keys, wide, high):
    """The four sides of the thing at every key, as shares of the picture."""
    return [(k["at"][0] - k["w"] / 2, k["at"][1] - k["w"] * high / wide * 9 / 32, k["at"][0] + k["w"] / 2, k["at"][1] + k["w"] * high / wide * 9 / 32) for k in keys]

def test_a_head_that_was_cut_off_below_never_shows_its_cut():
    for how in ("rises", "slides", "sinks", "stands", "shakes"):
        for fro in ("below", "above", "left", "right"):
            for to in ("below", "middle", "left"):
                if to == LIFT.ACROSS.get(fro): continue
                assert all(b >= 1.0 for _l, _t, _r, b in ends(LIFT.way({"what": "his head", "size": "half", "how": how, "from": fro, "to": to}, 900, 1000, ["bottom"], 2.0), 900, 1000)), (how, fro, to)
    for y in ({"from": "below", "to": "above"}, {"from": "left", "to": "left", "how": "spins"}):
        with pytest.raises(LIFT.No, match="cut off"): LIFT.way({"size": "half", "how": "slides", **y}, 900, 1000, ["bottom"], 2.0)
    with pytest.raises(LIFT.No, match="would see the cut"): LIFT.way({"size": "small", "how": "slides", "from": "left", "to": "the sky"}, 900, 1000, ["bottom"], 2.0, None, (0.4, 0.1, 0.6, 0.2))

def test_it_comes_in_from_its_side_stays_or_goes_through():
    y = {"size": "half", "how": "slides", "from": "left", "to": "left"}; e = ends(LIFT.way(y, 900, 900, [], 2.0), 900, 900); assert e[0][2] < 0.12 and 0 <= e[-1][0] < 0.12 and e[-1][2] < 0.75
    e = ends(LIFT.way(dict(y, to="right"), 900, 900, [], 2.0), 900, 900); assert e[0][2] <= 0 and e[-1][0] >= 1
    e = ends(LIFT.way(dict(y, how="stands", to="the table"), 900, 900, [], 2.0, None, (0.4, 0.5, 0.8, 0.7)), 900, 900); assert e[0] == e[-1] and e[0][3] == pytest.approx(0.7, abs=0.01)
    assert max(k["w"] for k in LIFT.way(dict(y, size="large"), 200, 200, [], 2.0)) <= LIFT.BLOWN * 200 / 1080 + 0.001      # a small thing is never blown up

# ------------------------------------------------------------------ in the film
def kettle(path, w=500, h=600): im = np.zeros((h, w, 4), np.uint8); cv2.ellipse(im, (w // 2, h // 2), (w // 2 - 4, h // 2 - 4), 0, 0, 360, (30, 30, 230, 255), -1); cv2.imwrite(path, im); return path

def red(path, at=0.9):
    """The share of strong red in the picture at `at` of the clip."""
    c = cv2.VideoCapture(path); v = []
    while (f := c.read())[0]: v.append(f[1])
    f = v[min(len(v) - 1, round(at * len(v)))].astype(int); return float(((f[:, :, 2] > 180) & (f[:, :, 1] < 90) & (f[:, :, 0] < 90)).mean())

@pytest.fixture
def way(road, monkeypatch):
    """road, with the shots that stand on a stand-in clip made of nothing: only the pictures' own takes are real files."""
    real = TK.taken; monkeypatch.setattr(TK, "taken", lambda x, clip, pic, out, secs, **k: real(x, clip, pic, out, secs, **k) if clip is None else open(out, "wb").write(b"take") and out); return road

def test_a_still_shot_shows_the_lifted_thing_and_the_shots_after_it_stand_on_the_bare_one(way, eye, monkeypatch, tmp_path):
    st = ST.read(last(lifted=[one()], take="picture")); n = len(ST.shots(st)); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); did = []
    monkeypatch.setattr(CUT, "cut", lambda pic, box, out: did.append((os.path.basename(pic), box)) or {"file": kettle(out), "why": "", "open": [], "at": [0.3, 0.3, 0.6, 0.6], "numbers": {}})
    _by, go = way(st); r = go(); assert did[-1] == ("f0.png", [0.3, 0.3, 0.6, 0.6]) and r["uncut"] == {} and r["clips"][n - 1].endswith(f"c{n - 1}_laid.mp4") and os.path.exists(r["clips"][n - 1].replace("_laid", "")) and red(r["clips"][n - 1]) > 0.05 and red(r["clips"][n - 1], 0.0) < 0.03 and red(r["clips"][n - 1].replace("_laid", "")) < 0.012

def test_a_cut_that_is_not_clean_is_never_shown_and_the_film_says_so(way, eye, monkeypatch):
    st = ST.read(last(lifted=[one()], take="picture")); n = len(ST.shots(st)); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); monkeypatch.setattr(CUT, "cut", lambda pic, box, out: {"file": "", "why": "there are holes in it", "open": [], "at": [0, 0, 1, 1], "numbers": {}})
    _by, go = way(st); r = go(); assert list(r["uncut"]) == [n] and "holes" in r["uncut"][n] and TK.length(r["clips"][n - 1]) >= 2.0 and len(r["clips"]) == n and r["stood_in"] == []
    monkeypatch.setattr(SH, "_STEPS_SEEN", {}); SH._note_uncut("SHA", {}); SH._note_uncut("SHB", r["uncut"]); assert list(SH._STEPS_SEEN) == ["SHB"] and "holes" in SH._STEPS_SEEN["SHB"]["uncut"][str(n)]

def test_a_thing_no_look_finds_costs_its_look_and_the_shot_stays_a_picture(way, eye, monkeypatch):
    base = ST.read(last(take="picture")); _by, go = way(base); a = go()["looked"]; st = ST.read(last(lifted=[one()], take="picture")); monkeypatch.setattr(TK, "found", lambda *a, **k: (_ for _ in ()).throw(ValueError("an empty box"))); _by, go = way(st); r = go(); assert r["looked"] == a + 1 and "not found" in r["uncut"][len(ST.shots(st))]

def test_a_thing_one_sees_through_is_never_cut_by_the_words_or_by_the_look(way, eye, monkeypatch, tmp_path):
    for what, words in (("the glass man", ""), ("a rain cloud", ""), ("his head", "A man, his head made of clear glass."), ("the two legs", "In the shallows stand two legs of clear water."), ("the see-through hand", "")): assert LIFT.clear(what, words), what
    for what, words in (("his head with round glasses", "The young man with glasses holds a glass of water."), ("the red kettle", "A kettle beside a glass bowl."), ("the ice cream", ""), ("the light blue bag", ""), ("the sock", "Rain, and a sock in it.")): assert not LIFT.clear(what, words), what
    assert "sees through" in says(last(lifted=[one(what="the glass bowl")]))
    st = ST.read(last(lifted=[one(what="the glass bowl")], take="picture")); n = len(ST.shots(st)); real = TK.found; monkeypatch.setattr(TK, "found", lambda img, what, ep=None, solid=False: pytest.fail("nothing is looked for") if solid else (0.3, 0.3, 0.6, 0.6)); _by, go = way(st); assert "sees through" in go()["uncut"][n]
    monkeypatch.setattr(M, "ask_vision", lambda s, text, images, **k: {"box": [100, 100, 500, 500], **({"see_through": True} if "see_through" in text else {})})
    pic = str(tmp_path / "x.png"); cv2.imwrite(pic, np.zeros((160, 90, 3), np.uint8)); assert real(pic, "the bowl") == (0.1, 0.1, 0.5, 0.5)
    with pytest.raises(TK.SeeThrough): real(pic, "the bowl", solid=True)

def test_a_cut_is_looked_at_once_beside_its_old_place_and_a_yes_brings_the_closer_picture(way, eye, look, monkeypatch):
    st = ST.read(last(lifted=[one(hidden="below")], take="picture")); n = len(ST.shots(st)); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); monkeypatch.setattr(CUT, "cut", lambda pic, box, out: {"file": kettle(out), "why": "", "open": [], "at": [0.3, 0.3, 0.6, 0.6], "numbers": {"share": 0.7}}); _by, go = way(ST.read(last(take="picture"))); base = go()["looked"]
    _by, go = way(st); r = go(); assert r["uncut"] == {} and r["looked"] == base + 2 and len(look.asked) == 1 and look.asked[0][1] == 1 and "the red kettle, cut out of it, alone on a plain ground" in look.asked[0][0] and "ends below" in look.asked[0][0]
    for bad, why in (({"old_place": True, "missing": False, "wrong": "a pink crumb on its left"}, "a pink crumb"), ({"old_place": False}, "could not be looked at"), ({"old_place": False, "missing": True, "wrong": ""}, "a piece of it is missing")):
        look.says = bad; look.asked.clear(); _by, go = way(st); r = go(); assert why in r["uncut"][n] and len(look.asked) == 1 and red(r["clips"][n - 1]) < 0.03 and TK.length(r["clips"][n - 1]) >= 2.0

def test_the_film_keeps_each_box_and_what_was_said_of_its_cut(way, eye, look, monkeypatch, tmp_path):
    import zipfile
    from whatifs import storyproof as PROOF
    monkeypatch.setattr(SP, "_FILM", {}); st = ST.read(last(lifted=[one()], take="picture")); n = len(ST.shots(st)); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); monkeypatch.setattr(CUT, "cut", lambda pic, box, out: {"file": kettle(out), "why": "", "open": [], "at": [0.3, 0.3, 0.6, 0.6], "numbers": {"share": 0.7}}); _by, go = way(st); go()
    t = SP._count("SHST")["cuts"]; assert [(c["shot"], c["what"], c["of"], c["box"], c["check"], c["look"], c["numbers"]) for c in t] == [(n, "the red kettle", 1, [0.3, 0.3, 0.6, 0.6], "clean", "whole and clean", {"share": 0.7})] and os.path.exists(t[0]["picture"])
    PROOF.keep("SHST", str(tmp_path / "wd"), st, {}, {"timeline": {}})
    with zipfile.ZipFile(tmp_path / "wd" / "SHST_proof.zip") as z: d = json.loads(z.read("film.json")); assert d["cuts"][0]["box"] == [0.3, 0.3, 0.6, 0.6] and d["cuts"][0]["look"] == "whole and clean" and d["cuts"][0]["picture"] in z.namelist()
    monkeypatch.setattr(TK, "found", lambda *a, **k: (_ for _ in ()).throw(ValueError("an empty box"))); go(); assert "not found" in SP._count("SHST")["cuts"][-1]["box"]

def test_the_work_folder_may_be_named_from_where_the_job_stands(tmp_path, monkeypatch, look):
    """BROKEN 24 Dec 2026, seen at the first real shots: the live job's work folder is "work", and storylayer reads a short name as one of its own kept pieces: every lifted shot would have shown the closer picture."""
    monkeypatch.chdir(tmp_path); os.makedirs("work"); c = grey(tmp_path / "work" / "c.mp4", 1.5); cv2.imwrite("work/f.png", np.full((960, 540, 3), 128, np.uint8)); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); monkeypatch.setattr(CUT, "cut", lambda p, b, o: {"file": kettle(o), "why": "", "open": [], "at": [0, 0, 1, 1], "numbers": {}})
    LIFT.over({"lifted": [one()]}, "work/c.mp4", ["work/f.png"], {}, 1.0, False, "work/o.mp4"); assert red("work/o.mp4") > 0.05

def test_a_thing_whose_end_is_hidden_there_keeps_that_end_outside_the_picture():
    x = ST.shots(ST.read(last(lifted=[one(hidden="Below")])))[-1]["lifted"][0]; assert x["hidden"] == "below" and '"hidden"' in ST.form() and set(LIFT.SIDE.values()) == set(CUT.SIDES)
    assert "that side must stay outside" in says(last(lifted=[one(hidden="below", how="spins")])) and "that side must stay outside" in says(last(lifted=[one(hidden="below", **{"from": "left", "to": "right"})])) and says(last(lifted=[one(hidden="below")])) == ""
    with pytest.raises(ST.Unread, match="hidden"): ST.read(last(lifted=[one(hidden="behind")]))

def test_a_small_patch_of_a_color_the_thing_has_nowhere_is_cleaned_off_its_edge_and_its_own_parts_stay(tmp_path):
    p, a = scene(tmp_path); g = cv2.imread(p); g[300:309, 191:200] = (150, 60, 240); b = a.copy(); b[300:309, 191:200] = 1; t = CUT.tidied(g, b); assert t[302:307, 194:199].max() < 0.1 and np.abs(t - a)[:, :184].max() < 0.02      # a pink crumb goes
    g = cv2.imread(p); g[300:309, 191:200] = (40, 90, 160); assert np.abs(CUT.tidied(g, b) - b).max() < 0.02      # a finger of its own color stays

def test_the_job_keeps_the_cutters_file_in_githubs_cache_too():
    import yaml
    steps = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(ST.__file__)), ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]["steps"]; c = [s["with"] for s in steps if (s.get("with") or {}).get("path") == "work/cutter"]; assert c == [{"path": "work/cutter", "key": "cutter-" + CUT.WEIGHTS["sha256"][:12]}]
    need = open(os.path.join(os.path.dirname(os.path.dirname(ST.__file__)), "requirements.txt")).read(); assert "onnxruntime>=" in need and "\nonnx>=" in need

def test_over_a_clip_the_thing_moves_and_the_clip_goes_on(tmp_path, monkeypatch):
    c = grey(tmp_path / "c.mp4", 3.0); pic = str(tmp_path / "f.png"); cv2.imwrite(pic, np.full((960, 540, 3), 128, np.uint8)); out = str(tmp_path / "o.mp4"); monkeypatch.setattr(TK, "found", lambda img, what, ep=None, **k: (0.3, 0.3, 0.6, 0.6)); monkeypatch.setattr(CUT, "cut", lambda p, b, o: {"file": kettle(o), "why": "", "open": [], "at": [0, 0, 1, 1], "numbers": {}})
    LIFT.over({"lifted": [one(**{"from": "left", "to": "right"})]}, c, [pic], {}, 2.0, False, out); assert TK.length(out) == pytest.approx(2.1, abs=0.15) and red(out, 0.0) < 0.02 < red(out, 0.5) and light(out, 1.0)[0] > light(out, 0.0)[0] + 25

# ------------------------------------------------------------------ the effects
def test_every_effect_is_drawn_and_keeps_length_and_size(tmp_path):
    c = grey(tmp_path / "c.mp4", 1.0); out = str(tmp_path / "o.mp4")
    for e in ("white flash", "rain", "goes dark"): FX.over(c, e, out, 0.9); assert TK.length(out) == pytest.approx(1.0, abs=0.1), e; v = cv2.VideoCapture(out); assert (v.get(3), v.get(4)) == (270, 480); v.release()
    f = np.random.default_rng(1).integers(60, 160, (480, 270, 3), dtype=np.uint8); f = cv2.GaussianBlur(f, (0, 0), 6)
    for e in set(FX.EFFECTS) - {"slow"}:
        for t in (0.0, 1.0, 2.0): assert FX.frame(f, e, t, 2.0).shape == f.shape, e
    m = lambda e, t: float(FX.frame(f, e, t, 2.0).mean()); g = float(f.mean()); assert m("white flash", 0.0) > 250 and abs(m("white flash", 1.6) - g) < 3 and m("into white", 2.0) > 240 and m("goes dark", 2.0) < 25 and m("dawn", 0.0) < g - 25 < m("dawn", 2.0) and abs(m("dusk", 0.0) - g) < 2

def test_an_effect_is_soft():
    f = cv2.GaussianBlur(np.random.default_rng(1).integers(60, 160, (480, 270, 3), dtype=np.uint8), (0, 0), 6)
    for e in ("warm", "pink", "grey", "flicker", "pulse", "rain", "snow", "sparks"): assert abs(float(FX.frame(f, e, 1.0, 2.0).mean()) - float(f.mean())) < 34, e

def test_the_street_rushes_and_then_stands_dead_still():
    """STOP TIME, 25 Dec 2026: without its sound nobody saw that he stopped the street, for nothing was seen to move first."""
    f = cv2.GaussianBlur(np.random.default_rng(1).integers(0, 255, (480, 270, 3), dtype=np.uint8), (0, 0), 2); at = lambda t: FX.frame(f, "rush then still", t, 2.8).astype(int); side = lambda t: float(np.abs(at(t)[:, :40] - f[:, :40]).mean()); him = lambda t: float(np.abs(at(t)[190:250, 115:155] - f[190:250, 115:155]).mean())
    assert all(side(t) > 8 and him(t) < 1.5 for t in (0.0, 0.3, 0.66)) and float(np.abs(at(0.2)[:, :40] - at(0.3)[:, :40]).mean()) > 1.5      # all round him rushes, he is seen
    assert (at(FX.RUSH_S) == f).all() and (at(2.0) == f).all() and ST.shots(ST.read(json.loads(ST._file("first/stop-time.json"))))[0]["effect"] == "rush then still"

def test_slow_is_the_first_half_in_the_whole_time(tmp_path):
    c = grey(tmp_path / "c.mp4", 4.0); out = str(tmp_path / "o.mp4"); FX.slowed(c, 3.0, out); assert TK.length(out) == pytest.approx(3.1, abs=0.2) and light(out, 1.0)[0] == pytest.approx(light(c, 1.5 / 4)[0], abs=10)

def test_an_effect_that_fails_leaves_the_shot_as_it_was(way, eye, monkeypatch):
    st = ST.read(last(effect="rain", take="picture")); n = len(ST.shots(st)); _by, go = way(st); assert go()["clips"][n - 1].endswith("_laid.mp4"); monkeypatch.setattr(FX, "over", lambda *a: (_ for _ in ()).throw(RuntimeError("no"))); _by, go = way(st); r = go(); assert r["clips"][n - 1].endswith(f"c{n - 1}.mp4") and r["uncut"] == {}

# ------------------------------------------------------------------ the fifteen stories
NOT_BUILT = {("deleted", 4): "the gray plane is seen in no picture before this one", ("float", 13): "she floats in this very picture already: one would see two",
             ("photo-of-tomorrow", 11): "two round shapes in the dark are in no picture", ("stop-time", 15): "his head is free only where his cheeks are blown round", ("the-reply", 4): "one shadow alone trembles", ("three-wishes", 11): "a spark is light and no solid thing",
             ("take-back", 2): "the cake is in this very clip already", ("take-back", 4): "the ball is in this very clip already", ("hundred-feet-tall", 8): "the shoe is drawn in this very picture, and in no other so large",
             ("the-powers", 12): "a small light on a balcony is no solid thing, and no effect knows one place"}

def test_what_the_papers_ask_of_the_code_is_built_or_its_reason_stands_here(monkeypatch):
    monkeypatch.setattr(ST, "cast", cast)
    asks = set()
    for f in glob.glob(os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "*.json")): d = json.load(open(f, encoding="utf-8")); d = d.get("story") or d; asks |= {(os.path.basename(f)[:-5], k) for k, x in enumerate((x for b in d["beats"] for x in b["shots"]), 1) if x.get("by_code")}
    built = {(st["id"], k) for st in shipped() for k, x in enumerate(ST.shots(st), 1) if x.get("lifted") or x.get("effect")}
    assert built and asks - built <= set(NOT_BUILT) and not built & set(NOT_BUILT), (sorted(asks - built), sorted(built & set(NOT_BUILT)))

def test_no_shipped_story_lifts_what_cannot_be_lifted(monkeypatch): monkeypatch.setattr(ST, "cast", cast); assert [(st["id"], w) for st in shipped() for w in LIFT.wrong(st)] == []
