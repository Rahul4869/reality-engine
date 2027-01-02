"""JOB K17, the quality is made, not sorted out: the early look (A), the finished film's viewer (B), no foolish refusal (C), the check is checked (D). Stand-in makers and judges only."""
import copy, datetime as dt, json, os, re, shutil, subprocess
import pytest
from whatifs import comiccheck as CC, comicfilm as CF, comicwrite as CW, core, flowplan as FP, paintalive as PA, paintfilm as PF
from tests import test_flowplan_30dec as TF
from tests.test_comicwrite import IDEA, Writer, spine, steps


REAL_FILM = PF.film


def EL():
    from whatifs import earlylook
    return earlylook


class Kill(BaseException):
    """A job that is killed: nothing of ours catches it."""


# ------------------------------------------------------------------ A: the early look
MANY = TF.LINES + ["The miller counts his sacks by the door.", "A crow lands on the highest arm of the mill.", "Nora ties the brake rope twice round the post.", "Then the whole hill begins to hum."]


class Eye:
    """The painter's look, the one viewer and the comparison, told apart by their system text."""
    def __init__(self, weak=(), strongest=None, better="B", answer=None):
        self.weak, self.strongest, self.better, self.answer, self.asked = list(weak), strongest, better, answer, []
    def __call__(self, system, prompt, images, episode=None, **k):
        if "not moving yet" in system:
            self.asked.append(("early", prompt, len(images)))
            if self.answer is not None: return self.answer
            return {"weak": [{"n": n, "why": "not understood", "shows": f"the great wheel spinning alone, scene {n}"} for n in self.weak], "strongest": self.strongest}
        if "painted twice" in system:
            self.asked.append(("compare", prompt, len(images)))
            better = self.better if isinstance(self.better, str) else self.better(len(self.of("compare")))
            return {"rows": [{"n": int(n), "better": better} for n in re.findall(r"^scene (\d+)", prompt, re.M)]}
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4}
    def of(self, kind): return [a for a in self.asked if a[0] == kind]


def flowing(tmp_path, monkeypatch, setting, eye, lines=MANY):
    from whatifs import models as M
    p, script, v, wd, bought = TF.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: TF.answer(prompt), lines=lines)
    PF.prepare(p, script, v, wd); script["pictures"] = []
    for f in [f for f in script["painted"]["fields"] if f.endswith(("_b", "_t"))]: del script["painted"]["fields"][f]      # no second painting lies idle: what one is used for is tested in test_beside_1jan
    PF._dump(p, script, wd)
    monkeypatch.setattr(M, "ask_vision", eye); del bought[:]
    return p, script, v, wd, bought


def paintings(script): return {s["n"]: s["layers"][0]["place"] for s in script["painted"]["shots"]}


def test_a_weak_scenes_are_painted_again_before_any_movement_and_the_better_stays(tmp_path, monkeypatch, setting):
    eye = Eye(weak=[3, 1], strongest=5); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script); plans = copy.deepcopy(script["painted"]["plans"])
    EL().step(p, script, v, wd); now = paintings(script)
    assert len(eye.of("early")) == 1 and len(eye.of("early")[0][1].splitlines()) >= len(was) and eye.of("early")[0][2] == 1      # one question, one sheet holds them all
    assert all(w["w"] in eye.of("early")[0][1] for w in v["clock"]["words"][:6])      # the words heard over each
    assert now[1] != was[1] and now[3] != was[3] and {n: x for n, x in now.items() if n not in (1, 3)} == {n: x for n, x in was.items() if n not in (1, 3)}
    assert script["painted"]["plans"][0] != plans[0] and script["painted"]["plans"][4] == plans[4] and FP.flows(script["painted"]["plans"][0])
    assert any("the great wheel spinning alone, scene 3" in b["text"] for b in bought) and len(bought) == 1 and len(eye.of("compare")) == 1
    assert not script["painted"].get("alive") and script["painted"]["early"]["strongest"] == 5
    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: assert paintings(json.load(f)) == now
    EL().step(p, script, v, wd); assert len(eye.of("early")) == 1 and len(bought) == 1      # asked once a film


def test_a_the_first_painting_stays_where_it_is_the_better(tmp_path, monkeypatch, setting):
    eye = Eye(weak=[2], better=lambda ask: "AB"[ask - 1]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script)
    EL().step(p, script, v, wd); assert len(bought) == 1 and paintings(script) == was and len(eye.of("compare")) == 2      # it won on the left and, the sides changed, on the right


@pytest.mark.parametrize("side, asks", [("A", 2), ("B", 1)])
def test_a_a_viewer_who_loves_one_side_keeps_no_weak_painting(tmp_path, monkeypatch, setting, side, asks):
    """2 Jan 2027: the first painting stood on the left every time, so who loves the left kept every weak one."""
    pairs = []; real = EL()._pic; monkeypatch.setattr(EL(), "_pic", lambda wd, painted, field, size: (size == EL().PAIR and pairs.append(field), real(wd, painted, field, size))[1])
    eye = Eye(weak=[2, 4], better=side); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script)
    EL().step(p, script, v, wd); now = paintings(script)
    assert now[2] != was[2] and now[4] != was[4] and len(eye.of("compare")) == asks and len(bought) == 1 and script["painted"]["early"]["taken"] == [2, 4]      # no painting more is bought for it
    assert pairs[:4] == [was[2], now[2], was[4], now[4]] and pairs[4:] == ([now[2], was[2], now[4], was[4]] if asks == 2 else [])


@pytest.mark.parametrize("how", ["killed", "unreadable", "no money"])
def test_a_without_a_second_answer_the_first_one_stands(tmp_path, monkeypatch, setting, how):
    from whatifs import models as M
    eye = Eye(weak=[1, 2]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script); n = []; fits = CF._fits
    def asked(system, prompt, images, episode=None, **k):
        if "painted twice" not in system: return eye(system, prompt, images, episode, **k)
        n.append(1)
        if len(n) == 1:
            if how == "no money": monkeypatch.setattr(CF, "_fits", lambda *a, **k: False)
            return {"rows": [{"n": 1, "better": "B"}, {"n": 2, "better": "A"}]}
        if how == "killed": raise Kill()
        return {"verdict": "nice"}
    monkeypatch.setattr(M, "ask_vision", asked)
    if how == "killed":
        with pytest.raises(Kill): EL().step(p, script, v, wd)
        p.pop("out", None)
        with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
    EL().step(p, script, v, wd); now = paintings(script)
    assert now[1] != was[1] and now[2] == was[2] and len(n) == (1 if how == "no money" else 2) and len(bought) == 1


def test_a_never_more_than_six(tmp_path, monkeypatch, setting):
    eye = Eye(weak=[1, 2, 3, 4, 5, 6, 7, 8]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script); assert len(was) >= 8
    EL().step(p, script, v, wd); now = paintings(script)
    assert [n for n in was if now[n] != was[n]] == [1, 2, 3, 4, 5, 6] and len(bought) == 2


@pytest.mark.parametrize("how", ["no money", "no answer", "unreadable"])
def test_a_no_money_no_answer_or_an_unreadable_one_and_the_film_goes_on(tmp_path, monkeypatch, setting, capsys, how):
    eye = Eye(weak=[1], answer={"no money": None, "no answer": {}, "unreadable": {"verdict": "nice"}}[how]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script)
    if how == "no money": setting("COMIC_FILM_MAX_INR", "1")
    capsys.readouterr(); EL().step(p, script, v, wd); out = capsys.readouterr().out
    assert paintings(script) == was and not bought and not p.get("out") and len(eye.of("early")) == (0 if how == "no money" else 1)
    assert len([l for l in out.splitlines() if "early look" in l]) == 1, out


@pytest.mark.parametrize("where", ["question", "painting"])
def test_a_a_killed_job_pays_nothing_twice(tmp_path, monkeypatch, setting, where):
    from whatifs import sellers as SL
    eye = Eye(weak=[1, 2, 3, 4, 5]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); real = SL.buy
    def dies(*a, **k): raise Kill()
    if where == "question": eye_dies = lambda system, *a, **k: dies() if "not moving yet" in system else eye(system, *a, **k); from whatifs import models as M; monkeypatch.setattr(M, "ask_vision", eye_dies)
    else: monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, *a, **k: dies() if "early_02" in path else real(kind, text, ep, path, *a, **k))
    with pytest.raises(Kill): EL().step(p, script, v, wd)
    from whatifs import models as M
    monkeypatch.setattr(M, "ask_vision", eye); monkeypatch.setattr(SL, "buy", real); first = [b["file"] for b in bought]
    if str(p.get("out") or "").startswith("paint-"): p.setdefault("painted_lost", []).append(p.pop("out")[6:])      # as make() does at the next job's start
    p.pop("out", None)
    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
    EL().step(p, script, v, wd); files = [b["file"] for b in bought]
    assert len(files) == len(set(files)) and len(eye.of("early")) <= 1
    if where == "question": assert not files and not eye.of("early")
    else: assert first == files[:1] and "early_01" in files[0] and len(files) == 1 and paintings(script)[1].startswith("early_")


def test_a_the_cell_false_is_the_old_calls_exactly(tmp_path, monkeypatch, setting):
    eye = Eye(weak=[1]); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = copy.deepcopy((script, p))
    setting("EARLY_LOOK_ON", "FALSE"); EL().step(p, script, v, wd)
    assert eye.asked == [] and bought == [] and (script, p) == was
    assert core.DEFAULTS["EARLY_LOOK_ON"][0] == "TRUE"


def test_a_the_film_asks_it_before_its_first_scene_is_drawn(tmp_path, monkeypatch, setting):
    from whatifs import models as M
    p, script, v, wd, _b = TF.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: TF.answer(prompt), lines=MANY)
    order = []; monkeypatch.setattr(M, "ask_vision", lambda system, *a, **k: order.append("early") if "not moving yet" in system else {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4})
    def drawn(*a, **k): order.append("scenes"); raise Kill()
    monkeypatch.setattr(CF, "scenes", drawn)
    with pytest.raises(Kill): CF.make(p, wd, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), {"script": {}, "voice": {}})
    assert order == ["early", "scenes"]


def test_a_his_strongest_scene_is_among_the_bought_ones():
    shots = [{"n": n, "t0": (n - 1) * 8.0, "lines": [n], "flow": {"goes": []}, "hits": []} for n in range(1, 9)]; want = [("view", f"v{n}", 8.0, (n - 1, 0, {})) for n in range(1, 9)]
    lines = [{"climax": True} if n == 3 else {} for n in range(8)]; was = PA.dearest({"shots": shots}, lines, want)
    assert was.index("v7") >= 3
    got = PA.dearest({"shots": shots, "early": {"strongest": 7}}, lines, want, most=3)
    assert got[2] == "v7" and got[:2] == was[:2] and sorted(got) == sorted(was)
    assert PA.dearest({"shots": shots, "early": {"strongest": 1}}, lines, want, most=3) == was      # already among them: the order stays


def test_a_the_cell_stands_in_the_decided_list_and_the_standards_book():
    from whatifs import cellmoves as CM, decided as D
    e = next(x for x in D.load() if x["id"] == "EARLY_LOOK_ON"); assert e["kind"] == "switch" and e["cell"] == "EARLY_LOOK_ON" and e["function"] == "step" and e["trace"] in D.TRACE_KEYS
    with open(os.path.join(os.path.dirname(__file__), "data", "standards.json"), encoding="ascii") as f: assert json.load(f)["cells"]["EARLY_LOOK_ON"] == [CM.sign("TRUE")]


# ------------------------------------------------------------------ B: the finished film's viewer makes it better
def said(viral, thing_at=None, gone=None, moments=()):
    return {"about": "a mill", "leave": [], "lost": [], "viral": viral, "thing": "" if viral else "the wheel is never seen to turn", "thing_at": thing_at, "send": None, "gone": gone,
            "moments": [{"second": float(t), "kind": "picture", "wrong": "still picture", "instead": "it moves"} for t in moments]}


def finished(tmp_path, monkeypatch, setting, first, second):
    """A flowing film that is drawn and heard, its viewer answering `first`, then `second` of the mended film."""
    from whatifs import eyemend as EYE, governor as G
    p, script, v, wd, _b = flowing(tmp_path, monkeypatch, setting, Eye()); setting("COMIC_FILM_MAX_INR", "100000"); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 1e6)
    monkeypatch.setattr(CF, "price_inr", lambda p: 1e5)
    told = []
    def ask(role, prompt, step="", **k):
        d = TF.answer(prompt); told.append([s["n"] for s in d["scenes"]])
        for s in d["scenes"]: s["goes"] = [{"on": "", "does": f"The wheel breaks loose and spins round wildly, scene {s['n']}."}]
        return d
    monkeypatch.setattr(CW, "_door", ask)
    def put(name, data):
        with open(os.path.join(wd, name), "wb") as f: f.write(data)
    put("film.mp4", b"first"); put("comic.json", json.dumps({"missed": [], "sounds": [], "heard": "first"}).encode())
    CF.SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"of": CF._of(p)})
    monkeypatch.setattr(PF, "film", lambda *a, **k: "")
    def sound(*a, **k):
        put("film.mp4", b"second"); return {"path": os.path.join(wd, "film.mp4"), "missed": [], "sounds": [], "heard": "second"}
    monkeypatch.setattr(CF, "sound", sound); monkeypatch.setattr(CF, "record", lambda p, s, v, made: {"missed": [], "sounds": [], "heard": made["heard"]})
    answers = [first, second]; looked = []
    monkeypatch.setattr(CC, "stranger", lambda path, fid, sec, watch=None, hit="": looked.append(path) or answers.pop(0))
    return EYE, p, script, v, wd, told, looked


def film_of(wd):
    with open(os.path.join(wd, "film.mp4"), "rb") as f: return f.read()


def test_b_his_no_makes_at_most_four_scenes_again_worst_first_and_the_better_stays(tmp_path, monkeypatch, setting):
    at = lambda s, n: (s["painted"]["shots"][n - 1]["t0"] + .2)
    EYE, p, script, v, wd, told, looked = finished(tmp_path, monkeypatch, setting, said(False), said(True))
    first = said(False, thing_at=at(script, 6), moments=[at(script, n) for n in (2, 4, 1, 3)]); second = said(True)
    answers = [first, second]; monkeypatch.setattr(CC, "stranger", lambda *a, **k: looked.append(1) or answers.pop(0))
    EYE.step(p, script, v, wd)
    assert told == [[1, 2, 4, 6]] and film_of(wd) == b"second" and p["eye"]["kept"] == "mended" and len(looked) == 2      # worst first: his NO's second, then his leaving moments; the fifth waits


def test_b_a_no_with_its_second_alone_is_mended_and_a_worse_film_is_put_back(tmp_path, monkeypatch, setting):
    EYE, p, script, v, wd, told, looked = finished(tmp_path, monkeypatch, setting, said(False, thing_at=6, gone=6), said(False, thing_at=6, gone=2))
    EYE.step(p, script, v, wd)
    assert len(told) == 1 and len(told[0]) == 1 and film_of(wd) == b"first" and p["eye"]["kept"] == "first" and p["eye"]["done"]


def test_b_a_second_no_and_the_film_goes_on(tmp_path, monkeypatch, setting):
    EYE, p, script, v, wd, told, looked = finished(tmp_path, monkeypatch, setting, said(False, thing_at=6, gone=9), said(False, thing_at=6, gone=30))
    made = EYE.step(p, script, v, wd); assert made and film_of(wd) == b"second" and p["eye"]["kept"] == "mended"
    assert CF._one_viewer(p, {"rows": script["rows"], "clock": v["clock"]}, made, v) == [] and p["viewer_closed"] and len(told) == 1      # once; his word holds nothing


def test_b_what_the_mend_may_cost_is_laid_aside_before_an_optional_extra(tmp_path, monkeypatch, setting):
    from whatifs import eyemend as EYE
    p = {"id": "SCASIDE", "seconds": 500.0, "rounds": 0}; monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    assert EYE.aside_inr(p) == 0; EYE.lay_aside(p); aside = EYE.aside_inr(p); assert aside > 3
    monkeypatch.setattr(CF, "rest_inr", lambda p, after: 0.0); monkeypatch.setattr(CF, "stop", lambda p, after="": 100.0)
    assert CF._optional(p, "misfit redraw", 100.0 - aside - 1, "check") and not CF._optional(p, "misfit redraw", 100.0 - aside + 1, "check")
    assert CF._optional(p, "viewer's mend", 99.0, "check"), "the mend itself spends what was laid aside"
    assert 0 < EYE.aside_inr(dict(p, eye={"state": "kept"})) < aside, "while the mend is made, its clips may use what was laid aside"
    assert EYE.aside_inr(dict(p, eye={"done": True})) == 0 and CF._optional({"id": "SCOTHER"}, "misfit redraw", 99.0, "check")
    setting("STRANGER_MENDS_ON", "FALSE"); assert EYE.aside_inr(p) == 0


def test_b_the_film_lays_it_aside_before_its_paintings_and_their_extras(tmp_path, monkeypatch, setting):
    p, script, v, wd, _b = TF.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: TF.answer(prompt))
    held = []
    def reached(p_, *a, **k): held.append(p_.get("aside") or 0); raise Kill()
    monkeypatch.setattr(PF, "prepare", reached)
    with pytest.raises(Kill): CF.make(p, wd, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), {"script": {}, "voice": {}})
    assert held and held[0] > 3


# ------------------------------------------------------------------ C: no foolish refusal
def test_c_a_voice_five_per_cent_off_is_a_film_and_far_off_is_still_held(tmp_path, monkeypatch, setting):
    p, script, v, wd, _b = TF.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: TF.answer(prompt))
    open(os.path.join(wd, "voice.wav"), "wb").write(b"w"); monkeypatch.setattr(CF, "speak", lambda *a, **k: copy.deepcopy(v))
    def reached(*a, **k): raise Kill()
    monkeypatch.setattr(PF, "prepare", reached)
    make = lambda: CF.make(p, wd, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), {"script": {}})
    for lo, hi in ((v["seconds"] / 0.96, 900.0), (1.0, v["seconds"] / 1.04)):
        monkeypatch.setattr(CF, "SECONDS", (lo, hi))
        with pytest.raises(Kill): make()
    shutil.copytree(wd, wd + ".kept")      # K30 G5: far off, the telling is mended once (the film stays open); a film that was told anew already gives way
    for lo, hi in ((v["seconds"] / 0.90, 900.0), (1.0, v["seconds"] / 1.10)):
        for q, stop, said in ((copy.deepcopy(p), CF.Waits, "held before any picture; the telling is mended"), (dict(copy.deepcopy(p), retold=1), CF.Held, "held before any picture")):
            shutil.rmtree(wd); shutil.copytree(wd + ".kept", wd); monkeypatch.setattr(CF, "SECONDS", (lo, hi)); monkeypatch.setattr(CF, "LONG_MOST_S", hi)      # a film of these few seconds has its last second here, not at 750 (2 Jan 2027: test_longvoice_2jan)
            with pytest.raises(stop, match=said): CF.make(q, wd, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), {"script": {}})


@pytest.fixture(scope="module")
def clips():
    """The test films of comiccheck, made once: clean, with a designed second of silence, and with a held picture."""
    import pathlib
    from tests.conftest import _TMP
    from tests.test_comiccheck import make
    d = pathlib.Path(_TMP) / "madegood"; d.mkdir(exist_ok=True)
    return {"clean": make(d / "clean.mp4"), "quiet": make(d / "quiet.mp4", af="volume=enable='between(t,20,21.3)':volume=0"),
            "held": make(d / "held.mp4", vf="split[a][b];[a][b]freezeframes=first=201:last=217:replace=200")}


def faults(path, **kw):
    from tests.test_comiccheck import rec
    return [f for f, _m in CC.code_faults(path, rec(**kw))[0]]


def test_c_a_length_five_per_cent_off_is_no_fault(clips, monkeypatch):
    monkeypatch.setattr(CC, "LENGTH_S", (66.0, 90.0)); assert faults(clips["clean"]) == []
    monkeypatch.setattr(CC, "LENGTH_S", (40.0, 62.0)); assert faults(clips["clean"]) == []
    monkeypatch.setattr(CC, "LENGTH_S", (72.0, 90.0)); assert faults(clips["clean"])[0].startswith("at 0 s: length")


def test_c_a_silence_the_paper_ordered_is_no_fault(clips, monkeypatch):
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0))
    assert any(f.startswith("at 20 s: silent") for f in faults(clips["quiet"]))
    assert faults(clips["quiet"], quiet=[[20.0, 21.3]]) == []
    assert any("silent" in f for f in faults(clips["quiet"], quiet=[[40.0, 41.3]])), "a silence nobody ordered stays a fault"
    assert any("silent" in f for f in faults(clips["quiet"], quiet=[[20.0, 20.2]])), "... and so is one far longer than ordered"


def test_c_the_record_says_where_silence_is_ordered():
    lines = [{"say": "one two", "hold": 1.2}, {"say": "SILENCE [she waits, 2 seconds]"}, {"say": "three"}]
    clock = {"words": [{"w": "one", "t0": 0.0, "t1": 0.4}, {"w": "two", "t0": 0.5, "t1": 1.0}, {"w": "", "t0": 2.2, "t1": 4.2}, {"w": "three", "t0": 4.2, "t1": 5.0}],
             "lines": [{"first": 0, "last": 1}, {"first": 2, "last": 2}, {"first": 3, "last": 3}]}
    assert CF.quiet_windows({"lines": lines}, clock) == [[1.0, 2.2], [2.2, 4.2]]
    m = {"line": 2, "word": "three", "at": 0.0, "out_from": -1.5, "out_to": -0.1}
    assert [2.7, 4.1] in CF.quiet_windows({"lines": lines, "paper": {"moments": [m]}}, clock)
    assert CF.quiet_windows({"lines": [{"say": "one two"}]}, clock) == []


def test_c_a_held_breath_is_not_a_frozen_picture_of_a_painted_film(clips, monkeypatch):
    from tests.test_comiccheck import clock
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0))
    assert any("frozen" in f for f in faults(clips["held"], drawer="painted"))
    assert any("frozen" in f for f in faults(clips["held"], drawer="painted", clock=dict(clock(), held=[[19.9, 21.9]])))      # K46b: no picture is held over the limit, breath or not


class Roads:
    def __init__(self, first, again): self.first, self.answers, self.again_asked = first, list(again), []
    def see(self, path, prompt, episode=None): return self.first
    def watch(self, small, prompt, seconds, episode=None, room=None): return {"broken": []}
    def again(self, path, prompt, episode=None):
        import cv2
        self.again_asked.append((prompt, cv2.imread(path).shape[:2] if path.endswith(".jpg") else None)); return self.answers.pop(0)


BROKEN = {"broken": [{"still": 5, "what": "an arm bent the wrong way"}]}


def judged(fid, film, tmp_path, monkeypatch, roads, **kw):
    from whatifs import governor as G
    from tests.test_comiccheck import film_row, rec, store_rec
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0)); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    store_rec(fid, rec(id=fid, **kw), tmp_path); return CC.verdict(film_row(fid, film), str(film), see=roads.see, watch=roads.watch, again=roads.again)


def test_c_a_fault_the_look_only_believes_to_see_holds_nothing(clips, tmp_path, monkeypatch):
    r = Roads(BROKEN, [{"broken": []}]); s, ev = judged("SC9001", clips["clean"], tmp_path, monkeypatch, r)
    assert s == "pass" and ev["faults"] == [] and ev["mend"] == [], ev
    (prompt, size), = r.again_asked; t = CC.still_s(5, 64); assert f"{t:.0f}" in prompt and "an arm bent the wrong way" in prompt and size == (540, 960)      # that very second, larger


def test_c_a_fault_seen_twice_holds_and_an_unreadable_second_look_is_asked_once_more(clips, tmp_path, monkeypatch):
    r = Roads(BROKEN, [{"broken": [{"second": 12, "what": "the arm"}]}]); s, ev = judged("SC9002", clips["clean"], tmp_path, monkeypatch, r)
    assert s == "fail" and len(ev["faults"]) == 1, ev
    r = Roads(BROKEN, ["no", {"verdict": "?"}, "no", "no"]); s, ev = judged("SC9003", clips["clean"], tmp_path, monkeypatch, r)
    assert s == "fail" and len(r.again_asked) == 4, "an arm bent the wrong way and no answer from either reader: the film is held (766, 768)"
    r = Roads(BROKEN, ["no", {"broken": []}]); s, ev = judged("SC9006", clips["clean"], tmp_path, monkeypatch, r)
    assert s == "pass" and len(r.again_asked) == 2, ev      # asked once more, and that look says it is not there


def test_c_a_count_a_little_off_holds_no_film_at_the_door(clips, tmp_path, monkeypatch):
    from tests.test_comiccheck import film_row, rec, store_rec
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0)); r = Roads({"broken": []}, [])
    monkeypatch.setattr(CC, "picture_faults", lambda fr, sec, **k: [(0.0, "14 picture changes in the minute from here, under 17")])
    s, ev = judged("SC9004", clips["clean"], tmp_path, monkeypatch, r, drawer="painted")
    assert s == "pass" and ev["faults"] == [], ev
    mine = rec(id="SC9005", drawer="painted"); s, ev = CC.verdict(mine, str(clips["clean"]), see=r.see, watch=r.watch)
    assert s == "pass" and ev["faults"] == [] and ev["mend"] == [], "1 Jan 2027: a painted film's scenes run about 4.7 s on purpose: no scene is painted anew for the count"
    count = ["at 0 s: 14 picture changes in the minute from here, under 17"]; assert CC.only_advice(count) and not CC.only_advice(count + ["at 3 s: line 2 is not heard"]) and not CC.only_advice([])


def checked(tmp_path, monkeypatch, setting, verdicts, rounds=9):
    """make() from a drawn film to its covers, the check answering `verdicts` in turn; the mends used up (rounds=0: none yet)."""
    p, script, v, wd, _b = TF.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: TF.answer(prompt))
    script["pictures"] = []; PF._dump(p, script, wd); p.update(rounds=rounds, again=CF.AGAINS)
    path = os.path.join(wd, "film.mp4"); open(path, "wb").write(b"film")
    for name, what in (("scenes", None), ("sound", {"path": path, "missed": [], "sounds": []}), ("record", {"missed": [], "sounds": []}), ("_viewer", None), ("_move_mend", None), ("_one_viewer", [])):
        monkeypatch.setattr(CF, name, lambda *a, _w=what, **k: _w)
    from whatifs import eyemend as EYE
    monkeypatch.setattr(EYE, "step", lambda *a: None); monkeypatch.setattr(CF.SF, "_store", lambda *a, **k: None); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_away", lambda *a, **k: None)
    monkeypatch.setattr(CF, "judge", lambda rec, path: verdicts.pop(0))
    def covered(*a, **k): raise Kill()
    monkeypatch.setattr(CF, "covers", covered)
    return lambda: CF.make(p, wd, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), {"script": {}, "voice": {}})


def test_c_the_maker_does_not_give_a_film_up_for_a_count(tmp_path, monkeypatch, setting):
    make = checked(tmp_path, monkeypatch, setting, [("fail", {"why": "x", "faults": ["at 0 s: 14 picture changes in the minute from here, under 17"], "mend": []})])
    with pytest.raises(Kill): make()


def test_c_the_maker_still_holds_a_line_that_is_not_heard(tmp_path, monkeypatch, setting):
    make = checked(tmp_path, monkeypatch, setting, [("fail", {"why": "a line", "faults": ["at 3 s: line 2 is not heard: its words are missing in the finished sound"], "mend": []})])
    with pytest.raises(CF.Held, match="its check said no"): make()


def test_c_a_look_that_cannot_be_read_is_asked_again_and_is_never_the_makers_word(tmp_path, monkeypatch, setting):
    unread = ("void", {"why": "the look at its stills could not be read", "faults": [], "mend": []})
    make = checked(tmp_path, monkeypatch, setting, [unread, unread])
    with pytest.raises(CF.Waits): make()
    with pytest.raises(CF.Waits): make()      # K53b, the owner's law: no film goes public that nobody watched


# ------------------------------------------------------------------ C: the writing
@pytest.fixture
def stands(monkeypatch, setting):
    setting("COMIC_DRAWER", "cutout"); monkeypatch.setattr(CW, "STANDS", True, raising=False)      # the writer's fakes are those of the flat drawings (test_comicwrite)


def written(tmp_path, w, idea=IDEA, ep="K17"): return CW.run(idea, ep, ask=w, spent=lambda ep: 0.0, work=str(tmp_path))


def mute_laws(p): return {"lines": [{"i": 0, "to": [CW.read_line(json.loads(p.split("THE LINES\n", 1)[1].split("\n\n")[0])[0])]}]}


def test_c_a_paper_is_not_thrown_away_for_its_form(tmp_path, stands):
    w = Writer(laws=mute_laws); w.lines[136].pop("loss")
    got = written(tmp_path, w); assert got["lines"] and "shots" in steps(w)


def test_c_an_unsafe_word_still_ends_the_paper(tmp_path, stands):
    w = Writer(laws=mute_laws); w.lines[44]["say"] = "and then he shows her how to make a bomb"
    with pytest.raises(CW.NotReady) as e: written(tmp_path, w)
    assert any("unsafe:" in f for f in e.value.faults)


def test_c_the_films_road_lets_the_makers_word_stand(tmp_path, monkeypatch, setting):
    seen = []
    def run(*a, **k): seen.append(CW.STANDS); raise CW.Held("stop here")
    monkeypatch.setattr(CW, "run", run); monkeypatch.setattr(CF, "_told", lambda *a, **k: None)
    with pytest.raises(CF.Held): CF._write({"id": "SCx", "idea": "CIx", "title": "A Made-Up One", "plan": {}}, str(tmp_path), {})
    assert seen == [True] and CW.STANDS is False


def test_c_which_faults_of_a_paper_are_hard():
    lo, hi = CW.seconds()
    assert CW.hard_of([f"at 0 s: the voice lasts {lo * .96:.0f} s, not {lo:.0f} to {hi:.0f}", "at 0 s: 900 words in all, not 1200 to 1500", "at 9 s: no new line for 40 s", "line 3: add the field."]) == []
    assert len(CW.hard_of([f"at 0 s: the voice lasts {lo * .8:.0f} s, not {lo:.0f} to {hi:.0f}", "at 9 s: unsafe: self harm, x", "line 0: the paper has no lines: write them.", "at 0 s: 3 lines but the clock has 4"])) == 4


def test_c_a_repair_that_cannot_be_read_leaves_the_lines(tmp_path, stands):
    w = Writer(laws=lambda p: "not json"); w.lines[136].pop("loss")
    assert written(tmp_path, w)["lines"]


def test_c_a_pitch_too_long_is_cut_in_code(tmp_path, stands):
    got = []
    class W(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "spine": got.append(prompt)
            return super().__call__(role, prompt, **kw)
    assert written(tmp_path, W(), dict(IDEA, pitch="word " * CW.PITCH_MOST))["lines"] and "word word" in got[0] and len(got[0]) < 4 * CW.PITCH_MOST


def test_c_a_plot_without_its_send_on_field_stands(tmp_path, stands):
    def plain(p):
        d = spine(); d.pop("send_on", None); return d
    got = written(tmp_path, Writer(spine=plain)); assert got["lines"]


def test_c_two_strangers_who_disagree_do_not_throw_the_idea_away(tmp_path, stands):
    w = Writer(strangers=lambda p: {"retell": "a dog", "rule": "the dog can fly at night", "loss": "a bone", "leave": 3, "next": "why"})
    assert written(tmp_path, w)["lines"] and steps(w)[:6] == ["spine", "strangers", "strangers", "mend", "strangers", "strangers"]


def test_c_readers_who_cannot_be_read_change_nothing(tmp_path, stands):
    w = Writer(strangers=lambda p: "?", weak=lambda p: "?", readers=lambda p: "?")
    assert written(tmp_path, w)["lines"]


def test_c_a_listeners_taste_does_not_throw_a_story_away(tmp_path, setting, stands):
    from tests.test_storygate_30dec import YES, listened
    got, steps_ = listened(tmp_path, setting, dict(YES, stay=False, why="I would go"))
    assert got and steps_.count("telling_reader") == 1      # 2 Jan 2027: one hearing


def test_c_a_telling_a_little_over_the_longest_voice_goes_on(tmp_path, setting, monkeypatch):
    from whatifs import telling as TL
    from tests.test_storygate_30dec import YES, cells
    from tests.test_comicwrite import spine as make_spine
    cells(setting); most = CW.seconds()[1] * CW.WPS
    def tell(n, where):
        text = " ".join(["It"] + ["goes"] * (n - 2) + ["on."])
        def ask(role, prompt, step="", **kw): return json.dumps({"telling": text} if step.startswith("telling") and step != "telling_reader" else YES)
        return TL.tell({"title": "t", "wish": "w"}, make_spine(), CW.Purse("T50", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), ask, CW.Book("T50", work=str(tmp_path / where)))
    assert tell(int(most * 1.03), "a")
    with pytest.raises(CW.Held, match="longest voice"): tell(int(most * 1.2), "b")


def test_c_a_round_the_judge_refuses_whole_still_gives_its_best(setting):
    from whatifs import comicidea as CI
    setting("WORLDS_ON", "TRUE")
    no = {"friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "wants": "yes", "sense": "yes", "asks": "yes"}
    got = [{"title": f"T{n}", "wish": "w", "form": "survive"} for n in (1, 2, 3)]
    ask = lambda role, prompt, **k: {"ideas": [dict(no, n=1, friend="no", loses="no", best=9), dict(no, n=2, friend="no", best=5), dict(no, n=3, friend="no", best=8)]}
    assert [i["title"] for i in CI.judge(got, ask)] == ["T3", "T2"]      # K46b: one no is kept and mended; two keep it out
    two = lambda role, prompt, **k: {"ideas": [dict(no, n=n, friend="no", loses="no", best=b) for n, b in ((1, 5), (2, 5), (3, 8))]}
    assert [i["title"] for i in CI.judge(got, two)] == ["T3"]      # refused whole: still its best
    assert CI.judge(got, lambda role, prompt, **k: {"ideas": []}) == []


# ------------------------------------------------------------------ D: the check is checked
def test_d_a_no_is_counted_with_what_it_refused_and_a_question_that_mostly_says_no_only_advises():
    from whatifs import badrule as BR
    for k in range(11): BR.judged("look:stills", k < 7, f"film {k}")
    assert not BR.advice("look:stills"), "eleven answers are not twelve"
    BR.judged("look:stills", False, "film 11"); assert BR.advice("look:stills")
    held = json.loads(core.S("BAD_RULE_BOOK"))["judges"]["look:stills"]; assert len(held) == 12 and held[0] == [1, "film 0"] and held[-1] == [0, ""]
    BR.counted("film", "SC1", {"story_film": "black"}); assert BR.advice("look:stills"), "the stops of the checks do not wipe the judges' book"
    for k in range(6): BR.judged("look:stills", False)
    assert not BR.advice("look:stills"), "half or less gives it its force again"


def test_d_exactly_half_keeps_its_force():
    from whatifs import badrule as BR
    for k in range(12): BR.judged("idea:friend", k % 2 == 0, "x")
    assert not BR.advice("idea:friend") and BR.advice_line() == ""


def test_d_the_judge_of_ideas_loses_the_force_of_a_question(setting):
    from whatifs import badrule as BR, comicidea as CI
    setting("WORLDS_ON", "TRUE")
    yes = {"friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "wants": "yes", "sense": "yes", "asks": "yes"}
    ask = lambda role, prompt, **k: {"ideas": [dict(yes, n=1, best=5), dict(yes, n=2, see="no", best=9)]}
    got = [{"title": f"T{n}", "wish": "w", "form": "survive"} for n in (1, 2)]
    assert [i["title"] for i in CI.judge(got, ask)] == ["T1", "T2"]      # K46b: one no puts it behind, to be mended
    assert json.loads(core.S("BAD_RULE_BOOK"))["judges"]["idea:see"] == [[0, ""], [1, "T2"]]
    for k in range(12): BR.judged("idea:see", True, "x")
    assert [i["title"] for i in CI.judge(got, ask)] == ["T2", "T1"]


def test_d_a_look_that_mostly_says_broken_only_advises(clips, tmp_path, monkeypatch):
    from whatifs import badrule as BR
    for k in range(12): BR.judged("look:stills", True, "x")
    r = Roads(BROKEN, [{"broken": [{"second": 12, "what": "the arm"}]}]); s, ev = judged("SC9006", clips["clean"], tmp_path, monkeypatch, r)
    assert s == "pass" and ev["advice"] and "an arm bent" in ev["advice"][0], ev


def test_d_the_weekly_card_names_it_in_one_plain_line():
    from whatifs import badrule as BR, digests as D
    now = dt.datetime(2026, 12, 27, 6, tzinfo=dt.timezone.utc)
    assert "only advises" not in D.head("weekly", now)
    for k in range(12): BR.judged("look:stills", True, "x")
    lines = [l for l in D.head("weekly", now).splitlines() if "only advises" in l]
    assert len(lines) == 1 and "a picture of the film is broken" in lines[0], lines
    assert "only advises" not in D.head("daily", now)


# ------------------------------------------------------------------ second pass: what the first one left that costs a viewer
def test_e_money_laid_aside_for_the_mend_never_stops_the_early_look(tmp_path, monkeypatch, setting):
    eye = Eye(weak=[1], strongest=5); p, script, v, wd, bought = flowing(tmp_path, monkeypatch, setting, eye); was = paintings(script)
    top = CF._had(p["id"]) + 60.0; p["aside"] = 74.0      # the figures of a usual film: about Rs 53 free once its sheets are painted
    monkeypatch.setattr(CF, "rest_inr", lambda p_, after: 0.0); monkeypatch.setattr(CF, "stop", lambda p_, after="": top)
    EL().step(p, script, v, wd)
    assert len(eye.of("early")) == 1 and len(bought) == 1 and paintings(script)[1].startswith("early_") and paintings(script)[2] == was[2]      # one weak scene alone is repainted too


def mended(tmp_path, monkeypatch, setting, first, second):
    """finished() with the two answers given by second of a scene (at), and the director's prompts kept."""
    EYE, p, script, v, wd, told, looked = finished(tmp_path, monkeypatch, setting, said(False), said(True))
    at = lambda n: script["painted"]["shots"][n - 1]["t0"] + .2
    answers = [first(at), second(at)]; monkeypatch.setattr(CC, "stranger", lambda *a, **k: answers.pop(0))
    prompts = []; ask = CW._door
    monkeypatch.setattr(CW, "_door", lambda role, prompt, **k: prompts.append(prompt) or ask(role, prompt, **k))
    return EYE, p, script, v, wd, told, prompts, at


def test_e_the_mend_is_asked_for_the_one_call_it_makes(tmp_path, monkeypatch, setting):
    from whatifs import paintplan as PP
    EYE, p, script, v, wd, told, prompts, at = mended(tmp_path, monkeypatch, setting, lambda at: said(False, thing_at=at(6)), lambda at: said(True))
    top = PF._ask_most(PP.SHOTS_STEP, script["painted"]["sheets"]) + CF.look_inr(v["seconds"], own=True) + 0.5      # the film's money holds one call and its check
    monkeypatch.setattr(PF, "shot_parts", lambda lines=None: 3); monkeypatch.setattr(CF, "_fits", lambda p_, need, after: (need(p_) if callable(need) else float(need)) <= top)
    EYE.step(p, script, v, wd)
    assert told == [[6]] and not p["eye"].get("unmended")


def old_clips(script):
    """Every scene of the film moves already, by a clip of its own."""
    painted = script["painted"]
    painted["alive"] = {"pics": {}, "views": {PA.name_of(x): {"pic": "fields/alive_old.mp4", "still": "fields/alive_old.png", "secs": 5.0, "head": 0.0} for _i, _j, x in PA.views(painted["plans"])}, "asked": 8, "said": 8, "share": 1.0}
    PA.lay(painted["plans"], painted["alive"])


@pytest.mark.parametrize("road", ["the eye", "the viewer", "the misfit"])
def test_e_a_scene_told_again_is_drawn_with_a_clip_of_its_own(tmp_path, monkeypatch, setting, road):
    from whatifs import freemotion as FM, viewer as VW
    EYE, p, script, v, wd, told, prompts, at = mended(tmp_path, monkeypatch, setting, lambda at: said(False, thing_at=at(6)), lambda at: said(True))
    old_clips(script); PF._dump(p, script, wd)
    def order(p_, s, wd_, take=None, ask=None, room=None, up=False, had=None, film=None):
        new = {PA.name_of(x): {"pic": "fields/alive_new.mp4", "still": "fields/alive_new.png", "secs": 5.0, "head": 0.0} for _i, _j, x in PA.views(s["painted"]["plans"]) if PA.name_of(x) not in had["views"]}
        return {"pics": dict(had["pics"]), "views": {**had["views"], **new}, "great": 0}
    from whatifs import oldnew as ON
    monkeypatch.setattr(ON, "_ask", lambda p_, s, v_, wd_, known, todo, ask: {k: True for k in todo})      # mend 7: the new clips are the better ones here
    monkeypatch.setattr(PA, "order", order); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(FM, "_py", lambda: True)
    tiny = os.path.join(wd, "tiny.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x36:d=0.1", "-pix_fmt", "yuv420p", tiny], check=True)
    pics = []
    def draw(seg, dest, *a): pics.append((seg["plan"]["layers"][0].get("film") or {}).get("pic")); shutil.copyfile(tiny, dest)
    monkeypatch.setattr(PF, "film", REAL_FILM); monkeypatch.setattr(PF, "_draw_with_fallback", draw); monkeypatch.setattr(PF, "upright_count", lambda *a: None)
    if road == "the eye": EYE.step(p, script, v, wd)
    elif road == "the viewer":
        setting("VIEWER_ON", "TRUE"); answers = [{"mend": [{"rows": [5], "why": "dark"}]}, {}, {}]
        monkeypatch.setattr(VW, "rounds", lambda: 1); CF._viewer(p, script, v, wd, measure=lambda *a, **k: answers.pop(0))
    else:
        script["misfits"] = [{"scene": 5, "why": "is calm should be shouting"}]; monkeypatch.setattr(CF, "_redraw_room", lambda *a: True)
        CF._fits_redraw(p, script, {}, v, wd, {})
    assert "fields/alive_new.mp4" in pics and set(pics) <= {"fields/alive_new.mp4", "fields/alive_old.mp4"}, pics
    assert not p.get("alive_mended"), "the check's own mend still gets its one order of new clips"


def test_e_new_clips_are_never_paid_out_of_what_is_laid_aside_for_his_no(tmp_path, monkeypatch, setting):
    p = {"id": "SCCLIPS", "aside": 74.0}; asked = []
    script = {"painted": {"flow": {}, "alive": {"views": {}}, "plans": [{"layers": [{"pic": "a.png"}], "flow_was": "old"}]}}
    monkeypatch.setattr(PA, "step", lambda *a, **k: asked.append(1)); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(CF, "rest_inr", lambda p_, after: 0.0); monkeypatch.setattr(CF, "stop", lambda p_, after="": 80.0)
    PA.told_again(p, script, {}, str(tmp_path)); assert asked == []
    PA.told_again(dict(p, eye={"done": True}), script, {}, str(tmp_path)); assert asked == [1]


def test_e_the_director_hears_his_no_as_he_meant_it_and_the_scene_by_its_number(tmp_path, monkeypatch, setting):
    EYE, p, script, v, wd, told, prompts, at = mended(tmp_path, monkeypatch, setting, lambda at: said(False, thing_at=at(6), gone=at(3), moments=[at(2)]), lambda at: said(True))
    EYE.step(p, script, v, wd)
    assert told == [[2, 3, 6]], "the second he leaves for good is mended too"
    assert "scene 6: he says no: the wheel is never seen to turn." in prompts[0] and "scene 3: he leaves here." in prompts[0] and "scene 2: still picture, show instead: it moves." in prompts[0]
    assert "show instead: the wheel is never" not in prompts[0] and "s the picture" not in prompts[0]
    assert "A viewer has seen the finished film" in prompts[0] and "are not made again" not in prompts[0]      # the order around it is shorter than it was


def test_e_the_film_he_stays_longer_in_wins_over_the_one_he_only_praises(tmp_path, monkeypatch, setting):
    EYE, p, script, v, wd, told, prompts, at = mended(tmp_path, monkeypatch, setting, lambda at: said(False, thing_at=at(6), gone=at(8)), lambda at: said(True, gone=at(2)))
    EYE.step(p, script, v, wd)
    assert film_of(wd) == b"first" and p["eye"]["kept"] == "first"


def test_e_a_look_that_lost_its_force_still_names_what_to_redraw_to_the_maker(clips, tmp_path, monkeypatch):
    from whatifs import badrule as BR, governor as G
    from tests.test_comiccheck import rec
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0)); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    for k in range(12): BR.judged("look:stills", True, "x")
    r = Roads(BROKEN, []); s, ev = CC.verdict(rec(id="SC9101"), str(clips["clean"]), see=r.see, watch=r.watch)
    assert s == "pass" and ev["faults"] == [] and ev["advice_mend"], ev
    s, ev = judged("SC9102", clips["clean"], tmp_path, monkeypatch, Roads(BROKEN, []))
    assert s == "pass" and not ev.get("advice_mend"), "at the door it is a note alone"


@pytest.mark.parametrize("money", [True, False])
def test_e_the_maker_redraws_what_an_advising_look_named_and_never_holds_for_it(tmp_path, monkeypatch, setting, money):
    found = ("pass", {"why": "x", "faults": [], "mend": [], "advice_mend": [{"scene": 1}]})
    make = checked(tmp_path, monkeypatch, setting, [found, found, found], rounds=0); mends = []
    monkeypatch.setattr(CF, "mend", lambda p_, s, ev, wd_: mends.append(ev["mend"]) or 0.0); monkeypatch.setattr(CF, "mend_rounds", lambda p_, sec: 2); monkeypatch.setattr(CF, "_fits", lambda *a: money)
    with pytest.raises(Kill): make()      # it goes on to its covers either way
    assert mends == ([[{"scene": 1}]] * 2 if money else [])


def test_e_one_idea_alone_that_the_judge_refuses_is_not_several(setting):
    from whatifs import comicidea as CI
    setting("WORLDS_ON", "TRUE")
    no = {"n": 1, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "wants": "no", "sense": "yes", "best": 7}
    one = [{"title": "T1", "wish": "w", "form": "survive"}]
    assert [i["title"] for i in CI.judge([dict(i) for i in one], lambda role, prompt, **k: {"ideas": [no]})] == ["T1"]      # K46b: one no is kept and mended
    assert CI.judge(one, lambda role, prompt, **k: {"ideas": [dict(no, sense="no")]}) == []      # two keep it out
