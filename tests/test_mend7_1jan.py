"""MEND 7 (1 Jan 2027), who checks whom: a wrong sound never buys a picture, a mended scene stays only where it is better than the one it stands for, a fault of the painting is painted again. Stand-in makers and judges only."""
import base64, copy, json, os
import numpy as np, pytest
from whatifs import comiccheck as CC, comicfilm as CF, comicwrite as CW, comicidea as CI, earlylook as EL, eyemend as EYE, paintalive as PA, paintfilm as PF, supervisor as SUP
try: from whatifs import oldnew as ON
except ImportError: ON = None      # before the mend: the tests below are red for what they ask
from tests import test_k52_31dec as TK, test_madegood_30dec as TM

GOOD, WEAK = (40, 200, 40), (200, 40, 40)      # a clip that is told well is green, a weak one blue: the stand-in viewer sees pictures, never names


# ------------------------------------------------------------------ each finding to its own mend
def test_the_two_looks_say_where_a_fault_lies_and_a_look_that_does_not_is_sorted_by_its_words():
    for q in (CC.STILLS_Q, CC.WATCH_Q): assert '"in"' in q and "painting" in q and "picture" in q
    assert "sound" in CC.WATCH_Q.split('In "in" say')[1]
    for given, text, want in (("sound", "the bell", "sound"), ("Painting", "the king", "painting"), ("", "the blow is heard too late", "sound"), ("", "his face smiles", "picture"), ("nonsense", "the voice breaks off", "sound")): assert CC.mark_of(given, text) == want
    assert CC.mark_of("sound", "a shout", still=True) == "picture"      # a page of stills has no sound
    for text, want in (("the narrator's voice breaks off", "voice breaks off"), ("is a splash too early should be on the landing", "sound at the wrong moment"), ("is happy music should be danger", "wrong mood"), ("is a bark should be thunder", "wrong sound"), ("is the blow has no sound should be a thud", "silent blow")): assert CC.sound_word(text) == want, text


def looked(monkeypatch, watch, stills=None):
    from whatifs import governor as G, setjudge as SJ
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0); monkeypatch.setattr(CC, "page", lambda *a, **k: "page.jpg"); monkeypatch.setattr(SJ, "copy_of", lambda *a, **k: "small.mp4")
    rec = {"rows": [{"kind": "pair", "place": "a"}], "clock": {"words": [{"w": "x", "t0": 0.0, "t1": 1.0}], "lines": [{"first": 0, "last": 0, "who": "hero"}]}, "lines": [{"say": "The god is calm.", "who": "hero"}]}
    return CC.looks("film.mp4", rec, "SCM7", 64.0, see=lambda *a, **k: stills or {"broken": [], "misfit": []}, watch=lambda *a, **k: watch)


def test_a_voice_that_breaks_off_holds_no_film_and_goes_to_the_sound_mend(monkeypatch):
    got = looked(monkeypatch, {"broken": [{"second": 30, "what": "the voice breaks off in the middle of the sentence", "in": "sound"}, {"second": 9, "what": "a second head", "in": "painting"}], "misfit": [{"second": 20, "is": "a dog barks", "should": "thunder", "in": "sound"}, {"second": 5, "is": "he smiles", "should": "he is afraid", "in": "picture"}]})
    assert len(got) == 1 and "a second head" in got[0][0] and got[0][1]["of"] == "painting"
    assert [(m.get("of"), m["at"]) for m in got.misfits] == [("sound", 30.0), ("sound", 20.0), (None, 5.0)]
    script = {}; assert EYE.hear(script, [m for m in got.misfits if m.get("of") == "sound"]) and [(x["t"], x["wrong"]) for x in script["eye_sound"]] == [(30.0, "voice breaks off"), (20.0, "wrong sound")]
    assert not EYE.hear(script, got.misfits[:1]) and len(script["eye_sound"]) == 2      # named by two looks: mended once
    v = {"units": [{"line": 4, "start": 28.0, "end": 33.0}]}; assert EYE.ducks(script, v) == {4: 4.0}
    assert EYE.effects(script, [{"t": 20.2, "name": "dog", "gain": 1.0}])[0]["name"] == "thunder"
    assert EYE.effects({"eye_sound": [{"t": 20.0, "wrong": "wrong sound", "instead": "nothing we own"}]}, [{"t": 20.2, "name": "dog", "gain": 1.0}]) == []


def test_the_jump_in_the_voice_is_smoothed_in_a_copy_and_nothing_else_moves(tmp_path):
    import soundfile as sf
    rate = 24000; t = np.arange(rate * 6) / rate; x = (0.2 * np.sin(2 * np.pi * 150 * t)).astype(np.float32); x[rate * 3:] += 0.45; sf.write(tmp_path / "voice.wav", x, rate, subtype="FLOAT"); was = (tmp_path / "voice.wav").read_bytes()
    assert EYE.voice_file({}, str(tmp_path)) == os.path.join(str(tmp_path), "voice.wav")
    out = EYE.voice_file({"eye_sound": [{"t": 3.1, "wrong": "voice breaks off", "instead": ""}]}, str(tmp_path)); y, _r = sf.read(out, dtype="float32")
    assert out.endswith("voice_smooth.wav") and len(y) == len(x) and np.abs(np.diff(y)).max() < 0.05 < np.abs(np.diff(x)).max() and np.array_equal(y[:rate * 3], x[:rate * 3]) and np.allclose(y[rate * 3 + 200:], x[rate * 3 + 200:], atol=1e-6)
    assert (tmp_path / "voice.wav").read_bytes() == was
    assert EYE.voice_file({"eye_sound": [{"t": 1.0, "wrong": "voice breaks off", "instead": ""}]}, str(tmp_path)).endswith("voice.wav")      # no jump there: the voice as it is


def test_a_wrong_sound_on_a_right_scene_leaves_its_picture_untouched(tmp_path, monkeypatch, setting):
    _E, p, script, v, wd, told, _l = TM.finished(tmp_path, monkeypatch, setting, TM.said(True), TM.said(True)); monkeypatch.setattr(CF, "_redraw_room", lambda p_, sec, painted: asked.append(painted) or True); asked, drawn = [], []
    monkeypatch.setattr(PF, "film", lambda *a, **k: drawn.append(1)); monkeypatch.setattr(PA, "told_again", lambda *a, **k: drawn.append(2)); open(os.path.join(wd, "silent.mp4"), "wb").close()
    was = copy.deepcopy(script["painted"]); script["misfits"] = [{"scene": 5, "at": 20.0, "of": "sound", "why": "is a dog barks should be thunder"}]
    rec, made = CF._fits_redraw(p, script, {}, v, wd, {})
    assert made and told == [] and drawn == [] and script["painted"] == was and asked == [False] and not p["viewer_rounds"]
    assert script["eye_sound"] == [{"t": 20.0, "wrong": "wrong sound", "instead": "thunder"}]


def test_a_line_not_heard_is_mixed_softer_and_buys_no_picture(tmp_path, monkeypatch, setting):
    _E, p, script, v, wd, told, _l = TM.finished(tmp_path, monkeypatch, setting, TM.said(True), TM.said(True))
    assert CF.mend(p, script, {"mend": [{"line": 3}]}, wd) == 3.0 and told == []


# ------------------------------------------------------------------ the old scene beside the new
def clip(path, colour, secs=3.0):
    import cv2
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (256, 144)); im = np.full((144, 256, 3), colour, np.uint8)
    for k in range(int(secs * 24)):
        f = im.copy(); f[40:100, 2 * k % 200:2 * k % 200 + 40] = 255; w.write(f)
    w.release()


class Two:
    """A viewer who sees the two films of every scene and keeps the green one."""
    def __init__(self, answer=None): self.asked, self.answer = [], answer
    def __call__(self, system, prompt, images, episode=None):
        import cv2, re
        self.asked.append(prompt)
        if self.answer is not None: return self.answer
        sheet = np.vstack([cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), 1) for _m, b in images]); rows = []
        pairs = re.findall(r"^scene (\d+): film A is row (\d+), film B is row (\d+)", prompt, re.M); high = len(sheet) // (2 * len(pairs))
        for n, a, b in pairs:
            green = lambda r: float(sheet[(int(r) - 1) * high + 5:(int(r) - 1) * high + 30, 70:300, 1].mean())
            rows.append({"n": int(n), "better": "A" if green(a) > green(b) else "B"})
        return {"rows": rows}


def retold(tmp_path, monkeypatch, setting, new, old, scenes=(2, 3), why="nobody does anything"):
    """A flowing film whose scenes move, some of them told again, the new clips at home."""
    _E, p, script, v, wd, told, _l = TM.finished(tmp_path, monkeypatch, setting, TM.said(True), TM.said(True)); painted = script["painted"]; names = [PA.name_of(x) for x in painted["plans"]]
    os.makedirs(os.path.join(wd, "fields"), exist_ok=True); clip(os.path.join(wd, "fields", "old.mp4"), old); clip(os.path.join(wd, "fields", "new.mp4"), new)
    for n in ("old", "new"): open(os.path.join(wd, "fields", n + ".png"), "wb").close()
    monkeypatch.setattr(PA, "_bring", lambda *a, **k: None)
    painted["alive"] = {"pics": {}, "views": {n: {"pic": "fields/old.mp4", "still": "fields/old.png", "secs": 5.0, "head": 0} for n in names}, "share": 1.0, "said": 8}; PA.lay(painted["plans"], painted["alive"]); first = copy.deepcopy(painted["shots"])
    lines = sorted({i for n in scenes for i in PF._shot_line_idxs(painted["shots"][n - 1], n - 1, len(script["lines"]))}); PF.replan(p, script, lines, [f"scene {n}: {why}." for n in scenes], v, wd, only={n - 1 for n in scenes})
    assert sorted(painted["told_was"]) == [str(n - 1) for n in scenes] and all(painted["shots"][n - 1] != first[n - 1] for n in scenes)
    for n in scenes: painted["alive"]["views"][PA.name_of(painted["plans"][n - 1])] = {"pic": "fields/new.mp4", "still": "fields/new.png", "secs": 5.0, "head": 0}
    return p, script, v, wd, first, names


def shown(script): PA.lay(script["painted"]["plans"], script["painted"]["alive"]); return [x["layers"][0]["film"]["pic"].split("/")[1] for x in script["painted"]["plans"]]


def test_a_worse_new_clip_loses_to_the_old_one_with_the_places_swapped(tmp_path, monkeypatch, setting):
    p, script, v, wd, first, names = retold(tmp_path, monkeypatch, setting, WEAK, GOOD); eye = Two(); ON.settle(p, script, v, wd, script["painted"]["alive"], eye); painted = script["painted"]
    assert len(eye.asked) == 1 and "scene 2: film A is row 1" in eye.asked[0] and "nobody does anything" in eye.asked[0] and not any(w in eye.asked[0].lower() for w in ("old ", "the new", "mended"))      # one question, no names
    assert painted["told"]["back"] == [1, 2] and painted["shots"] == first and [PA.name_of(x) for x in painted["plans"]] == names and set(shown(script)) == {"old.mp4"} and "told_was" not in painted
    assert [s["goes"] for s in painted["flow"]["scenes"]] == [s["flow"]["goes"] for s in first] and not p.get("out")


def test_a_better_new_clip_stays_on_either_side(tmp_path, monkeypatch, setting):
    p, script, v, wd, first, _n = retold(tmp_path, monkeypatch, setting, GOOD, WEAK); ON.settle(p, script, v, wd, script["painted"]["alive"], Two())
    assert script["painted"]["told"]["new"] == [1, 2] and ON.judged(script) and [k for k, n in enumerate(shown(script)) if n == "new.mp4"] == [1, 2]


@pytest.mark.parametrize("answer", [{}, {"rows": [{"n": 2, "better": "both"}]}, "junk"])
def test_no_answer_never_counts_as_good_the_first_stays_and_the_paper_says_unjudged(tmp_path, monkeypatch, setting, answer):
    p, script, v, wd, first, _n = retold(tmp_path, monkeypatch, setting, GOOD, WEAK); ON.settle(p, script, v, wd, script["painted"]["alive"], Two(answer))
    assert script["painted"]["told"]["unjudged"] == [1, 2] and script["painted"]["shots"] == first and not ON.judged(script)


def test_a_grave_fault_is_never_taken_back_unseen(tmp_path, monkeypatch, setting):
    p, script, v, wd, first, _n = retold(tmp_path, monkeypatch, setting, GOOD, WEAK, why="extra head or arm"); ON.settle(p, script, v, wd, script["painted"]["alive"], Two({}))
    assert script["painted"]["shots"] != first and script["painted"]["told"]["unjudged"] == [1, 2]


def test_a_scene_whose_new_clip_did_not_come_keeps_its_first_deeds_and_sounds_and_a_dropped_one_stays_dropped(tmp_path, monkeypatch, setting):
    p, script, v, wd, first, _n = retold(tmp_path, monkeypatch, setting, GOOD, WEAK); painted = script["painted"]; painted["plans"][1]["grave"] = True
    for k in (1, 2): painted["alive"]["views"].pop(PA.name_of(painted["plans"][k]))
    eye = Two(); ON.settle(p, script, v, wd, painted["alive"], eye); assert eye.asked == [] and painted["shots"] == first and painted["plans"][1]["grave"] and not ON.stood(script, 1)


def test_a_mended_film_that_nobody_compared_is_not_kept(tmp_path, monkeypatch, setting):
    E, p, script, v, wd, told, _l = TM.finished(tmp_path, monkeypatch, setting, None, None)
    answers = [TM.said(False, moments=[1.0]), None]; monkeypatch.setattr(CC, "stranger", lambda *a, **k: answers.pop(0))
    E.step(p, script, v, wd)
    assert told and p["eye"]["kept"] == "first" and p["eye"]["unjudged"] and TM.film_of(wd) == b"first"


# ------------------------------------------------------------------ a fault of the painting
def test_a_fault_of_the_painting_is_painted_again_once_and_the_deeds_stay(tmp_path, monkeypatch, setting):
    _E, p, script, v, wd, told, _l = TM.finished(tmp_path, monkeypatch, setting, TM.said(True), TM.said(True)); painted = script["painted"]; was = TM.paintings(script); first = copy.deepcopy(painted["shots"]); from whatifs import sellers as SL
    bought = []; real = SL.buy; monkeypatch.setattr(SL, "buy", lambda kind, text, *a, **k: bought.append(text) or real(kind, text, *a, **k))
    TM.old_clips(script); at = first[1]["lines"][0] - 1; here = [n for n, s in enumerate(first, 1) if at + 1 in s["lines"]]
    CF.mend(p, script, {"mend": [{"scene": at, "row": at, "of": "painting", "why": "is another man should be the tall woman in the red coat"}]}, wd); now = TM.paintings(script)
    assert [n for n in was if now[n] != was[n]] == here and all(now[n].startswith("mend_") for n in here) and len(bought) == 1 and "MOST OF ALL IT SHOWS: the tall woman in the red coat" in bought[0]
    assert told == [] and [s["flow"]["goes"] for s in painted["shots"]] == [s["flow"]["goes"] for s in first]      # the director is not asked: his deed was right
    assert all(painted["plans"][n - 1]["flow_was"] and str(n - 1) in painted["told_was"] for n in here)
    far = first[7]["lines"][0] - 1; CF.mend(p, script, {"mend": [{"scene": far, "row": far, "of": "painting", "why": "is a torn face should be a whole face"}]}, wd)
    assert len(bought) == 1 and told and 8 in told[0]      # one sheet a film: the next one is told anew, as before


# ------------------------------------------------------------------ the supervisor's changes are seen by another maker's reader
def test_a_change_that_drops_the_deed_is_put_back_and_the_good_ones_stay(tmp_path, monkeypatch, setting, capsys):
    lost = {"n": 2, "fault": "the strap", "first": "The broad man and the small girl look at each other in the quiet square.", "goes": [{"on": "", "does": "The broad man smiles at the small girl and nods his head."}]}
    desk = TK.Desk({"book": TK.BOOK, "mends": [lost, *TK.MENDS], "seen": [1, 8]}); desk.keeps = lambda text: "nods his head" not in text
    p, got, S_, bought = TK.made(tmp_path, monkeypatch, setting, desk)
    assert desk.steps.count(SUP.READ_STEP) == 1 and desk.steps.index(SUP.READ_STEP) < desk.steps.index("picture")      # before any sheet is ordered
    assert S_[2]["first"] == TK.DIRECTED[1]["first"] and "book" not in S_[2] and "hangs from his hand" in S_[3]["first"] and S_[3]["book"] == TK.BOOK["3"] and "1 not called the better one" in capsys.readouterr().out
    assert got["painted"]["supervisor"]["better"] == [3, 4, 5, 6, 8] and "nods his head" not in "\n".join(bought)
    q = desk.reads[0]; assert q["role"] == SUP.READER and CI.BOUNDS[SUP.READ_STEP]["most_inr"] == SUP.READ_INR == 5.0 and not any(w in q["prompt"].lower() for w in ("mended", "changed", "supervisor"))


@pytest.mark.parametrize("answer", [RuntimeError("no money"), {"rows": []}, "junk"])
def test_where_nobody_compares_them_the_directors_scenes_stand(tmp_path, monkeypatch, setting, answer):
    desk = TK.Desk(); desk.read = answer; p, got, S_, _b = TK.made(tmp_path, monkeypatch, setting, desk)
    assert [S_[n]["first"] for n in range(1, 9)] == [x["first"] for x in TK.DIRECTED] and "book" not in S_[3] and S_[1]["book"] == TK.BOOK["1"]


# ------------------------------------------------------------------ mend 5, VOICE-V4: a word for a bad voice
def test_a_bad_voice_has_its_words_and_its_places_and_is_noted_but_never_mended():
    rows = [{"second": k, "wrong": "still picture"} for k in range(1, 7)] + [{"second": 9, "wrong": "voice without the feeling", "instead": "afraid"}, {"second": 11, "wrong": "wrong word"}, {"second": 12, "wrong": "too loud"}]
    got = CC.read_moments(rows, 60.0); assert [m["kind"] for m in got] == ["picture"] * 4 + ["sound"] * 2 and {"voice without the feeling", "wrong word"} <= {m["wrong"] for m in got}
    assert "voice without the feeling" in CC.STRANGER_Q and CC.sound_word("is the voice is flat should be afraid") == "voice without the feeling" and CC.sound_word("is the narrator says the wrong word should be king") == "wrong word"
    assert [m["kind"] for m in EYE._faults({"moments": got}, False)] == ["picture"] * 4
    p, script = {"id": "SCM7"}, {}; assert not EYE.hear(script, [{"at": 9.0, "of": "sound", "why": "is the voice is flat should be afraid"}]) and script == {}
    assert len(EYE.voice_note(p, got)) == 2 and EYE.voice_note(p, got) == [] and [(x["t"], x["wrong"]) for x in p["voice_said"]] == [(9.0, "voice without the feeling"), (11.0, "wrong word")]
    from whatifs import core, masters as MA
    assert any("afraid" in r["lesson"] for r in core.store().rows("Lessons") if r.get("evidence") == "SCM7") and any("afraid" in x for x in MA.learned("sound"))
