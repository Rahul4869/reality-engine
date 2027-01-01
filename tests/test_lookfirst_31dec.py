"""THE LOOK BEFORE THE MOVEMENT (whatifs/lookfirst.py, cell LOOK_FIRST_ON): a scene's order is written from what is really in its finished painting. No key, no network, no machine; everybody here is invented."""
import json, os, re

import cv2, numpy as np, pytest

from whatifs import comicfilm as CF, core, decided as DEC, flowplan as FP, paintalive as PA, setfilm as SF

PEOPLE = [{"name": "Nora", "called": "the round-headed tall woman in the red coat", "look": "about thirty, tall, long black hair", "clothes": "a long closed red felt coat, grey trousers, black boots"},
          {"name": "Tim", "called": "the round-headed small boy in the green jumper", "look": "eight years old, short brown hair", "clothes": "a green jumper, blue shorts", "child": True},
          {"name": "Ada", "called": "the round-headed old woman in the grey shawl", "look": "seventy, white hair", "clothes": "a grey shawl over a brown dress"}]
NORA = {"who": "Nora", "looks": "tall woman with long black hair, in a closed long red coat", "at": "on the left, standing at the great wheel with both arms drawn back", "near": True}
TIM = {"who": "Tim", "looks": "small boy with short brown hair, in a green jumper", "at": "on the right, holding the lever", "near": True}
DEED = "throws the whole weight against the wheel and turns it"


def row(n, people=(NORA, TIM), **more):
    return {"n": n, "light": "a wheel room high over a valley in evening light", "people": [dict(x) for x in people], "crowd": "", "missing": [], "acts": 1, "deed": DEED, **more}


def shot(n, **flow):
    return {"n": n, "lines": [n], "t0": 5.0 * n, "t1": 5.0 * n + 4.5, "secs": 4.5, "layers": [{"place": f"s{n}"}], "hits": [],
            "flow": {"place": "the wheel room", "view": "", "who": PEOPLE[:2], "first": "Nora stands at the great wheel, Tim hangs on the lever beside her.",
                     "goes": [{"at": 0.0, "does": "Nora throws her whole weight against the wheel."}, {"at": 2.4, "does": "Tim pulls the lever down and everybody falls."}], **flow}}


class Desk:
    """The machine and the eyes: lots = what the machine was asked for each time, asked = the scenes of each question about finished paintings, judge = who looks at the clips."""
    def __init__(self, wd, see=lambda rows: [row(r["n"]) for r in rows], judge=None): self.wd, self.see, self.judge, self.asked, self.pictures, self.lots = wd, see, judge, [], [], []
    jobs = property(lambda self: [j for lot in self.lots for j in lot])
    def take(self, what, jobs, ep, film=None):
        self.lots.append(jobs); out = {}
        for j in jobs:
            out[j["key"]] = [os.path.join(self.wd, j["key"] + "_home.mp4")]
            with open(out[j["key"]][0], "wb") as f: f.write(b"clip")
        return out
    def ask(self, system, prompt, images, ep):
        if "\nSCENES\n" not in prompt: return self.judge(prompt) if self.judge else {"rows": [{"row": k + 1, "ok": True} for k in range(60)]}
        rows = [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]; self.asked.append(rows); self.pictures.append(len(images))
        got = self.see(rows); return {"rows": got} if isinstance(got, list) else got


@pytest.fixture
def flowing(tmp_path, monkeypatch, setting):
    """A painted flowing film of eight scenes, its paintings made, nothing of it moved yet: make(shots) -> (paper, script, folder)."""
    for k, x in {"PAINTED_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE", "LOOK_FIRST_ON": "TRUE", "PAINT_GREAT_CLIPS": "0"}.items(): setting(k, x)
    monkeypatch.setattr(PA, "_large", lambda path: True); monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.append(sorted(names))); kept = []
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: needs.append(need) or need <= purse[0]); purse, needs = [1e6], []; monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(PA, "read", lambda path, pics=PA.PICS: ("", 4.5, .1, [np.zeros((144, 256, 3), np.uint8)] * pics))      # how a clip is judged is tested in test_paintalive_30dec
    os.makedirs(tmp_path / "fields")
    def make(shots=None):
        shots = shots or [shot(n) for n in range(1, 9)]; plans = []
        for s in shots:
            cv2.imwrite(str(tmp_path / "fields" / f"s{s['n']}.png"), np.full((90, 160, 3), 20 * s["n"], np.uint8))
            plans.append(FP.marked({"w": 1920, "h": 1080, "fps": 30, "secs": s["secs"], "layers": [{"pic": f"fields/s{s['n']}.png", "near": 0, "fields": [], "size": 1.0}], "cam": {"push": [1, 1]}, "shut": [[0, 0]]}, s))
        return {"id": "LOOKT", "flags": {}}, {"paper": {}, "lines": [{"say": f"line {s['n']}"} for s in shots], "painted": {"flow": {"people": PEOPLE, "scenes": []}, "shots": shots, "plans": plans, "fields": {}, "sheets": []}}, str(tmp_path)
    make.purse, make.needs, make.kept = purse, needs, kept; return make


# ------------------------------------------------------------------ the fault: red before this change
def test_the_machine_is_told_who_is_really_in_the_finished_painting(flowing):
    p, script, wd = flowing(); desk = Desk(wd); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert len(desk.asked) == 1 and [r["n"] for r in desk.asked[0]] == list(range(1, 9)) and desk.pictures == [2]      # one question for all of them, six paintings a sheet, before the machine
    assert len(desk.jobs) == 8 == len(known["views"]) and "wrong" not in known
    for j in desk.jobs:
        t = j["words"]
        assert "A tall woman with long black hair, in a closed long red coat, is on the left" in t and "A small boy with short brown hair, in a green jumper, is on the right, holding the lever, and stands still there" in t
        assert t.count("The tall woman " + DEED) == 1 and "pulls the lever" not in t      # one deed, of one
        assert not re.search(r"\b(?:second|\w*body|no|not|never|nobody|then|they|Nora|Tim)\b", t, re.I), t
        assert 5 <= len(re.findall(r"[.!?](?:\s|$)", t)) <= 8 and t.isascii() and not {"seen", "flow", "buy"} & set(j)


def test_a_scene_that_was_never_told_has_the_people_its_paper_names():
    rows = [{"seen": "Nora at the wheel", "place": "mill"}, {"seen": "Nora lets go, Tim catches the lever and Ada holds the door", "place": "mill"}]
    near = {"n": 1, "lines": [1], "place": "mill", "view": "", "who": ["Nora"], "first": "Nora stands.", "goes": [{"at": 0.0, "does": "She turns."}], "hits": []}; lost = [{"n": 2, "lines": [2], "t0": 4.0, "t1": 8.0, "secs": 4.0}]
    got, still = FP.filled([near], lost, rows, PEOPLE, []); assert not still and got[1]["who"] == ["Nora", "Tim", "Ada"]      # until 31 Dec 2026 only the neighbour's
    assert FP.filled([near], lost, [rows[0], {"seen": "the wheel turns", "place": "mill"}], PEOPLE, [])[0][1]["who"] == ["Nora"]


# ------------------------------------------------------------------ a painting that is not its scene's
def test_a_painting_with_the_wrong_people_is_named_and_neither_moved_nor_bought(flowing, capsys, setting):
    p, script, wd = flowing(); setting("PAINT_GREAT_CLIPS", "4")
    def see(rows): return [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] == 1 else row(r["n"], (NORA, TIM, dict(TIM, who="stranger", looks="thin man with a black beard, in a white shirt"))) if r["n"] == 5 else row(r["n"]) for r in rows]
    desk = Desk(wd, see); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0); out = capsys.readouterr().out
    assert len(desk.jobs) == 6 == len(known["views"]) and sorted(known["wrong"].values()) == ["somebody who is not in the story stands in it: thin man with a black beard, in a white shirt", "the small boy in the green jumper is missing"]
    assert "the painting of scene 1 of LOOKT is wrong and is not moved" in out and "the painting of scene 5 of LOOKT" in out and known["why"] == "2 paintings show other people than their scenes"
    names = {PA.name_of(x) for k, x in enumerate(script["painted"]["plans"]) if k in (0, 4)}; assert set(known["wrong"]) == names
    # nobody paints them anew any more: where no neighbour tells them they are moved after all, at the next visit, by what is seen in them
    kept = json.loads(json.dumps(known))
    with pytest.raises(CF.Waits, match="at the next visit"): PA._enough(p, script["painted"], known, script["lines"], lambda k: {})
    assert not CF.stays_private(p) and p["wrong_moved"] and "alive_held" not in p; known = kept
    at_first = PA.name_of(script["painted"]["plans"][0]); one = {**known, "wrong": {k: w for k, w in known["wrong"].items() if k != at_first}, "views": {**known["views"], at_first: dict(next(iter(known["views"].values())))}}
    q = {"id": "LOOKT"}; PA._enough(q, script["painted"], one, script["lines"], lambda k: {}); assert one["cut"] and "after" not in q and not q.get("still")      # one of eight: its two neighbours tell it, the film goes on
    assert PA._other_view(p, script, wd, desk.take, desk.ask, known) == {} and len(desk.jobs) == 6
    with pytest.raises(CF.Waits): PA._enough({"id": "LOOKT"}, script["painted"], {**known, "wrong": {}}, script["lines"])      # what the machine failed at is asked for again tomorrow, as before


def test_the_order_says_once_that_our_peoples_eyes_stay_solid_black():
    # 1 Jan 2027: at the small size the model gave a man whose eyes are hidden in his painting white eyeballs
    from whatifs import lookfirst as LF
    say = "the same face with solid black oval eyes that stay solid black"; seen = lambda *folk: LF.parse({"rows": [row(1, folk)]}, [{"key": "a"}], PEOPLE)["a"]
    for why, little in (("", False), ("his clothes changed", False), ("his clothes changed", True)): t = LF.words(seen(NORA, TIM), shot(1), why, little); assert t.count(say) == 1 == t.count(" eyes that stay") and "white" not in t and "eyeball" not in t
    assert "hair and closed clothes" in LF.words(seen(NORA), shot(1)) and "hair and clothes," in LF.words(seen(dict(NORA, looks="tall woman with black hair, in an open green jacket")), shot(1))      # what stands open in the painting is not ordered closed
    assert "eyes" not in LF.words(seen(dict(who="told", looks="large grey dog, with a long tail", at="on the left", near=True)), shot(1))      # an animal keeps its own


def test_who_comes_later_is_not_missed_and_a_borrowed_painting_is_never_wrong():
    from whatifs import lookfirst as LF
    seen = LF.parse({"rows": [row(1, (NORA,), missing=["Tim"])]}, [{"key": "a"}], PEOPLE)["a"]; W = lambda **f: LF.wrong(seen, shot(1, **f))
    assert "missing" in W() and W(lent=3) == "" and W(first="Nora stands alone at the wheel.") == ""
    assert LF.wrong(dict(seen, missing=[]), shot(1)) == ""      # the looker did not find him and did not say so: no proof
    two = LF.parse({"rows": [row(1, (NORA, TIM, NORA))]}, [{"key": "a"}], PEOPLE)["a"]; assert "twice" in LF.wrong(two, shot(1)) and LF.wrong(two, shot(1, first="Nora and her copies stand there, Tim beside them.")) == ""
    ada = LF.parse({"rows": [row(1, (NORA, TIM, dict(NORA, who="Ada", looks="old woman in a grey shawl")))]}, [{"key": "a"}], PEOPLE)["a"]
    assert "not in this scene" in LF.wrong(ada, shot(1)) and LF.wrong(ada, shot(1, first="Nora stands there, Tim hangs on the lever, Ada watches.")) == "" and LF.wrong(ada, shot(1, also=["Ada"])) == ""


def test_so_many_wrong_paintings_are_not_believed(flowing, capsys):
    p, script, wd = flowing(); desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) for r in rows]); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert len(desk.jobs) == 8 and "wrong" not in known and "8 of 8 paintings of LOOKT were called wrong" in capsys.readouterr().out and all("small boy" not in j["words"] for j in desk.jobs)
    # at a later visit little stands but what was called wrong before: that is no proof against the look
    from whatifs import lookfirst as LF
    seen = LF.parse({"rows": [row(n, (NORA,), missing=["Tim"]) for n in range(1, 7)]}, [{"key": n} for n in range(1, 7)], PEOPLE); rows = [{"key": n, "shot": shot(n)} for n in range(1, 7)]
    assert LF.judged(p, rows, seen) == {} and len(LF.judged(p, rows, seen, (1, 2, 3))) == 6


# ------------------------------------------------------------------ a look that fails stops nothing
@pytest.mark.parametrize("see", [lambda rows: None, lambda rows: {"rows": "?"}, lambda rows: 1 / 0, lambda rows: [{"n": r["n"], "people": [{"who": "Nora"}]} for r in rows]])
def test_a_look_that_fails_leaves_the_order_as_it_was_written(flowing, see, capsys):
    p, script, wd = flowing(); desk = Desk(wd, see); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0); assert len(desk.jobs) == 8 == len(known["views"]) and len(desk.asked) == 1 and "their orders stand as they were written" in capsys.readouterr().out
    t = desk.jobs[0]["words"]; assert "Nora" not in t and "The tall woman throws her whole weight against the wheel." in t and "framing stays the same" in t
    assert not re.search(r"At second|For the (?:first|last)|At once:|\beverybody\b|Nobody|No cut|no text", t, re.I), t      # and the phrases the model's maker warns of are out of it


def test_half_an_answer_serves_the_scenes_it_tells(flowing):
    p, script, wd = flowing(); desk = Desk(wd, lambda rows: [row(1), row(2, acts=7), row(3, deed=""), row(99)]); PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert [t["words"].startswith("A hand-drawn comic painting") for t in desk.jobs] == [True] + [False] * 7


def test_the_films_stop_is_asked_first_and_without_room_nobody_looks(flowing, capsys):
    from whatifs import lookfirst as LF
    p, script, wd = flowing(); flowing.purse[0] = LF.most_inr(8) + PA.looks_inr(1, True) - .01; desk = Desk(wd); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert not desk.asked and len(known["views"]) == 8 and "has no room under the film's stop" in capsys.readouterr().out
    flowing.purse[0] += .02; desk = Desk(wd); PA.order(p, script, wd, desk.take, desk.ask, room=9.0); assert len(desk.asked) == 1 and max(flowing.needs) >= LF.most_inr(8) + PA.looks_inr(1, True) - 1e-6      # and the look at the clips keeps its own room


def test_switched_off_the_order_is_word_for_word_the_old_one(flowing, setting):
    p, script, wd = flowing(); setting("LOOK_FIRST_ON", "FALSE"); desk = Desk(wd); PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert not desk.asked and [j["words"] for j in desk.jobs] == [FP.words(s, 0.0, 4.5, kind="") for s in script["painted"]["shots"]] and "Nobody else comes in. No cut, no text." in desk.jobs[0]["words"]


def test_a_painting_is_looked_at_once_and_again_only_when_it_is_told_anew(flowing):
    p, script, wd = flowing(); desk = Desk(wd, judge=lambda prompt: {"rows": [{"row": k + 1, "ok": k > 0, "good": 1, "why": "the coat changes its colour"} for k in range(60)]})
    known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0); assert len(known["views"]) == 7 and "fields/looked.json" in flowing.kept[-1]
    first, second = desk.lots[0][0]["words"], desk.lots[1][0]["words"]; assert len(desk.lots[1]) == 1 and second != first and "The coat stays on, closed" in second and "throws the whole weight against the wheel." in second      # the second try: its first movement alone, and what failed said as it is seen
    PA.order(p, script, wd, desk.take, desk.ask, room=9.0, had=known); assert len(desk.asked) == 1      # nothing is paid for twice
    s = script["painted"]["shots"][0]; s["flow"]["goes"] = [{"at": 0.0, "does": "Nora lets the wheel go."}]; script["painted"]["plans"][0] = FP.marked(script["painted"]["plans"][0], s)
    PA.order(p, script, wd, desk.take, desk.ask, room=9.0, had=known); assert [r["plan"] for r in desk.asked[1]] == [["Nora lets the wheel go."]]


# ------------------------------------------------------------------ the order
def test_one_acts_the_others_stand_and_a_crowd_is_far():
    from whatifs import lookfirst as LF
    guard = {"who": "told", "looks": "bull-necked guard with a shaved head, in a grey uniform", "at": "behind the table", "near": True}; far = {"who": "stranger", "looks": "young woman in a yellow dress", "at": "on the stairs", "near": False}
    say = lambda people, why="", **m: LF.words(LF.parse({"rows": [row(1, people, **m)]}, [{"key": "a"}], PEOPLE)["a"], shot(1, **m.get("flow", {})), why)
    t = say((TIM, guard, dict(NORA), dict(NORA, who="Ada", looks="old woman in a grey shawl", at="at the door"), far), acts=3, crowd="villagers on the hill", deed="Nora pulls Tim away from the wheel, then she never lets go; everybody runs")
    assert t.index("A tall woman") < t.index("A small boy") and "The tall woman pulls the small boy away from the wheel." in t and "runs" not in t and "lets go" not in t      # who acts is told first; one deed, and a name that slipped in is said by its look
    assert t.count("stands still there") == 2 and "man with a shaved head, in a grey uniform" in t and "bull" not in t and "guard" not in t and "small and far off, on the stairs" in t and "villagers on the hill, small and far behind: all of them stand still." in t
    assert "hair or bald head" in t and "in clear air" in t and len(re.findall(r"\.(?:\s|$)", t)) <= 8
    assert "clear air" not in say((NORA,), light="a harbour in heavy rain") and "All that is drawn keeps the same face with solid black oval eyes that stay solid black, hair and closed clothes" in say((NORA,))
    t = say((TIM, dict(NORA)), acts=0, deed="the iron door bends outward and its hinges tear open"); assert t.count("stands still there") == 2 and " The iron door bends outward and its hinges tear open. " in t and "The tall woman" not in t      # a thing acts: everybody stands
    look = {"what": "a ring of light", "colour": "mint green"}; assert "The mint green light painted there flares up with it." in say((NORA,), flow={"power": "great", "power_look": look}) and "mint" not in say((NORA,), flow={"power": "small", "power_look": look})
    assert LF.parse({"rows": [row(1, (dict(NORA, looks="Nora in a coat"),))]}, [{"key": "a"}], PEOPLE) == {}      # an answer that cannot be told without a name is none


def test_a_short_moves_its_paintings_by_what_is_seen_in_them(flowing):
    p, script, wd = flowing(); desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] < 3 else row(r["n"]) for r in rows]); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0, up=True, film=("LONGT", 0, lambda inr: True))
    assert len(desk.jobs) == 8 == len(known["views"]) and len(desk.asked) == 1 and ["small boy" in j["words"] for j in desk.jobs].count(False) == 2      # one wrong of six cost a whole Short (1 Jan 2027)
    desk = Desk(wd); PA.order(p, script, wd, desk.take, desk.ask, room=9.0, up=True); assert not desk.asked and len(desk.jobs) == 8      # no film's stop to ask: nobody looks, and it moves as before


# ------------------------------------------------------------------ the money and the books
def test_a_films_looks_cost_a_few_rupees_a_question(monkeypatch, setting):
    from whatifs import lookfirst as LF
    assert LF.most_inr(0) == 0 and LF.most_inr(LF.LOT) < LF.most_inr(LF.LOT + 1) and LF.most_inr(119) < 10 * 12.5      # the most, held a question at a time (twelve scenes each since what is worn and held is read off too), at the price of 1 January 2027 too (twice today's)
    a = {"key": "a", "pic": "x", "shot": shot(1), "skip": 0.0, "secs": 4.5}; assert len(LF.question([a] * LF.LOT, PEOPLE)) + len(LF.SYSTEM) <= len(LF.SYSTEM) + len(LF.ASK) + 2500 + 700 * LF.LOT


def test_the_switch_stands_in_the_decided_list_and_leaves_its_mark(flowing, monkeypatch):
    from whatifs import lookfirst as LF
    e = next(x for x in DEC.load() if x["id"] == LF.CELL); assert e["cell"] == "LOOK_FIRST_ON" and e["trace"] == "looked_first" and e["file"] == "whatifs/lookfirst.py" and callable(getattr(LF, e["function"])) and core.DEFAULTS[LF.CELL][0] == "TRUE"
    marks = []; monkeypatch.setattr(DEC, "mark", lambda i, film="", **k: marks.append((i, film))); p, script, wd = flowing(); desk = Desk(wd); PA.order(p, script, wd, desk.take, desk.ask, room=9.0); assert marks == [(LF.CELL, "LOOKT")]
