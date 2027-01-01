"""FLOW (whatifs/flowplan.py): one painting with everybody in it becomes one unbroken scene, in the film and in its Short."""
import copy, json, os, re
import numpy as np, pytest
from whatifs import comicwrite as CW, core, flowplan as FP, paintalive as PA, paintbuy as PB, paintfilm as PF, paintplan as PP

LINES = ["Nora keeps the only windmill on the long hill.", "Every evening she climbs the stairs. Then she turns the great wheel.", "But one evening the wheel turns by itself.",
         "Her small helper Tim pulls the lever with both hands.", "The wind swings over the farm and lifts a barn out of the grass.",
         "Nora grabs the rail. The whole tower leans after the wind, further and further, until the stairs hang over the fields, and still the wheel pulls.",
         "Tim laughs.", "He lets go of the lever.", "The barn falls back and a wall of dust runs up the road.", "The tower swings upright again.",
         "Now the wheel shines wherever Tim points.", "And tonight he points at the clouds."]
PEOPLE = [{"name": "Nora", "called": "the tall woman in the red coat", "look": "about thirty, tall, long black hair", "clothes": "a long closed red felt coat, grey trousers, black boots", "child": False},
          {"name": "Tim", "called": "the small boy in the green jumper", "look": "eight years old, short brown hair", "clothes": "a green jumper, blue shorts", "child": True}]


def paper(lines=LINES, place=lambda i: "wheel room" if i % 5 else "hill"):
    return [{"n": i + 1, "line": i, "who": "nora" if i % 2 else "tim", "place": place(i), "say": t, "seen": f"what is told in line {i + 1}", "secs": 3.0} for i, t in enumerate(lines)]


def clock_of(lines=LINES, wps=2.2, gap=.5):
    words, at, spans = [], 0.0, []
    for t in lines:
        f = len(words)
        for w in t.split(): words.append({"w": w, "t0": round(at, 3), "t1": round(at + 1 / wps, 3)}); at += 1 / wps
        spans.append({"first": f, "last": len(words) - 1, "who": ""}); at += gap
    return {"words": words, "lines": spans}


def times_of(clock):
    T, end = CW.times(clock); a = [0.0] + [t for t, _ in T[1:]]; return [(x, y) for x, y in zip(a, a[1:] + [end])]


def answer(prompt, bad=()):
    """A director who reads his scenes and answers every one of them."""
    from whatifs import paintplan as PP
    rows = [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]
    return {"people": PEOPLE, "scenes": [{"n": r["n"], "place": "the wheel room high over a windy valley, evening, iron stairs near, the farms far below", "who": ["Nora", "Tim"], "view": "whole bodies, from the left side",
        "first": f"Nora stands wide at the great wheel with both arms drawn back, Tim hangs on the lever beside her. Scene {r['n']}.",
        "goes": [{"on": "", "does": f"The tall woman in the red coat throws her whole weight against the wheel, scene {r['n']}."}, {"on": r["words"].split()[-2], "does": "The small boy pulls the lever down and the floor tips under them."}],
        "hits": [{"on": r["words"].split()[-1], "what": PP.hit_names()[0]}, {"on": "nowhere", "what": "no such sound"}]} for r in rows if r["n"] not in bad]}


class Purse:
    ep = "FLOWT"; keep = 0.0; all_usual = 0.0; stop = 1e9; usual = 0.0; top = 0.0
    def spent(self, ep): return 0.0


# ------------------------------------------------------------------ the scenes
def test_scenes_are_three_to_five_seconds_and_end_with_a_line_or_a_sentence():
    clock = clock_of(); T = times_of(clock); S_ = FP.cut(paper(), T, clock); ends = {round(b, 3) for _a, b in T}
    assert S_[0]["t0"] == 0 and abs(S_[-1]["t1"] - T[-1][1]) < .01 and all(abs(a["t1"] - b["t0"]) < 1e-6 for a, b in zip(S_, S_[1:]))
    assert all(2 <= s["secs"] <= FP.WHOLE_S for s in S_) and sum(s["secs"] > FP.MOST_S for s in S_) <= 2 and 3.0 <= sum(s["secs"] for s in S_) / len(S_) <= 4.6 and not any(s.get("long") for s in S_), [s["secs"] for s in S_]
    stops = {round(clock["words"][k + 1]["t0"], 3) for k, w in enumerate(clock["words"][:-1]) if w["w"][-1] in ".,!?" or clock["words"][k + 1]["w"] in FP.JOINS}; assert sum(min(abs(s["t1"] - x) for x in ends | stops) > .01 for s in S_) <= .4 * len(S_) and all(min(abs(s["t1"] - x) for x in ends | {round(w["t0"], 3) for w in clock["words"]}) < .01 for s in S_)      # only a line without a stop that is longer than six seconds is parted between two words
    assert sorted({n for s in S_ for n in s["lines"]}) == list(range(1, len(LINES) + 1))


def test_only_the_bought_opening_is_cut_long():
    clock = clock_of(); T = times_of(clock); S_ = FP.cut(paper(), T, clock, long=2); long = [s for s in S_ if s.get("long")]
    assert 1 <= len(long) <= 2 and all(FP.LONG_LEAST - 1 <= s["secs"] <= FP.LONG_MOST + 1e-6 for s in long) and S_[0] is long[0] and all(s["secs"] <= FP.WHOLE_S for s in S_ if not s.get("long")), [s["secs"] for s in S_]
    assert max(s["t0"] for s in long) < FP.OPEN_S and sum(bool(s.get("long")) for s in FP.cut(paper(), T, clock, long=3)) in (2, 3)


def test_a_line_too_long_for_one_clip_is_split_at_its_sentence():
    line = "The whole tower leans after the wind now. And the barns roll down to meet it."
    clock = clock_of([line], gap=0); T = times_of(clock); assert T[0][1] > FP.MOST_S
    S_ = FP.cut(paper([line]), T, clock); start = clock["words"][8]["t0"]
    assert len(S_) == 2 and abs(S_[0]["t1"] - start) < .01 and all(s["secs"] <= FP.MOST_S for s in S_) and [s["lines"] for s in S_] == [[1], [1]]
    made = {"people": [], "scenes": [{**s, "place": "a", "who": [], "view": "v", "first": "f", "goes": [], "hits": []} for s in S_]}
    names = [f["name"] for sh in FP.scene_sheets(made["scenes"], []) for f in sh["fields"]]
    assert FP.field(1) in names and FP.field(2) in names      # the second half begins from a painting of its own


def test_a_silence_or_a_line_without_a_sentence_never_makes_a_scene_the_machine_cannot():
    S_ = FP.cut(paper(["", "one two three"]), [(0, 19.0), (19.0, 21.0)], {"words": [], "lines": []})
    assert max(s["secs"] for s in S_) <= FP.MOST_S + 1e-6 and S_[-1]["t1"] == 21.0
    assert FP.cut([], [], None) == []


# ------------------------------------------------------------------ the director
def test_every_deed_falls_on_the_word_that_names_it():
    clock = clock_of(); rows = paper(); part = FP.cut(rows, times_of(clock), clock)[:2]; s = part[0]; spoken = FP.said(s, rows, clock); word, at = spoken[-2]
    d = {"people": PEOPLE, "scenes": [{"n": q["n"], "place": "hill", "who": ["tim", "a stranger nobody described"], "view": "", "first": "Tim leans far back with the lever in both hands.", "goes": [{"on": "", "does": "The small boy throws his weight back."}, {"on": word if q is s else "never", "does": "The lever breaks and he rolls over the floor."}],
                                       "hits": [{"on": word, "what": PP.hit_names()[0]}, {"on": word, "what": "not one of ours"}]} for q in part]}
    people, got = FP.read(d, part, rows, clock)
    assert got[0]["goes"][0]["at"] == 0 and abs(got[0]["goes"][1]["at"] - (at - s["t0"])) < .02 and got[0]["who"] == ["Tim"]
    assert [h["what"] for h in got[0]["hits"]] == [PP.hit_names()[0]] and abs(got[0]["hits"][0]["t"] - at) < .02
    assert 0 < got[1]["goes"][1]["at"] < part[1]["secs"]      # a word nobody speaks: its share of the scene


def test_a_scene_without_a_deed_is_asked_once_more_and_then_refused():
    clock = clock_of(); rows = paper(); asked = []
    def ask(role, prompt, **k): asked.append(prompt); return answer(prompt.split("\nAGAIN")[0] if len(asked) > 1 else prompt, bad=(2,) if len(asked) == 1 else ())
    made = FP.direct(rows, times_of(clock), clock, Purse(), ask); assert len(asked) == 2 and "scenes 2 have no place" in asked[1] and len(made["scenes"]) >= 8
    with pytest.raises(CW.Held): FP.direct(rows, times_of(clock), clock, Purse(), lambda role, prompt, **k: {"scenes": []})


def test_a_child_is_closed_and_long_and_everybody_is_dressed_in_every_order():
    people = FP.people_of(PEOPLE); tim = people[1]
    assert "shorts" not in tim["clothes"] and tim["child"] and FP.CLOSED in tim["clothes"] and FP.CLOSED not in people[0]["clothes"]
    assert FP.people_of([{"name": "Bo", "called": "the little girl with the kite", "look": "", "clothes": "a green dress"}])[0]["clothes"].endswith(FP.CLOSED)
    assert FP._long("an open short-sleeved shirt, a red skirt") == "an long-sleeved shirt, a red long skirt over thick leggings" and "swim" not in FP._long("blue swimming trunks")
    assert people[0]["called"] == "the round-headed tall woman in the red coat" and FP.people_of([{"name": "Rex", "called": "the shaggy grey dog", "clothes": "a collar"}])[0]["called"] == "the shaggy grey dog"
    shot = {"n": 1, "secs": 4.6, "flow": {"goes": [{"at": 0.0, "does": "The tall woman in the red coat pulls the wheel round, her hair, coat and boots flying."}, {"at": 2.6, "does": "The small boy in the green jumper falls off the lever."}], "who": people}}
    w = FP.words(shot)
    assert "closed clothes" in w and "For the first three seconds: The tall woman pulls" in w.replace(" in the red coat", "") and "For the last two seconds: The small boy" in w and w.endswith(FP.KEEPS) and "round-headed" not in w and w.isascii() and len(w) < 4000      # 31 Dec 2026: where somebody has hair the picture says what is worn (tests/test_kept_words_31dec.py)
    bald = [{**x, "look": "tall, no hair", "clothes": re.sub(r"\b(?:hat|cap|hood\w*)\b", "scarf", x["clothes"])} for x in people]; b = FP.words({**shot, "flow": {**shot["flow"], "who": bald}})
    assert all(x["clothes"].split(",")[0] in b for x in bald) and "same clothes from the first to the last frame" in b and "For the first three seconds: The round-headed tall woman in the red coat pulls" in b and "For the last two seconds: The round-headed small boy" in b and "ONE unbroken five-second scene" in b and b.endswith(FP.FIXED)
    assert "hair" not in b.casefold() and "coat and boots flying" in b and not any(x in b for x in ("same head", "everybody stays"))
    assert FP.hairless("Hair and coat fly.", bald) == "coat fly." or "hair" not in FP.hairless("Hair and coat fly.", bald).casefold()
    sheet = FP.scene_sheets([{"n": 1, "place": "hill", "view": "v", "who": ["Tim"], "first": "Tim leans back."}], people)[0]
    assert FP.CLOSED in PP.order(sheet) and "the round-headed small boy" in PP.order(sheet) and "red felt coat" not in PP.order(sheet) and FP.LOOK in PP.order(sheet)


def test_harmful_words_leave_the_order_and_the_rest_stands():
    from whatifs import packaging as PKG
    bad = next(x for x in ("Blood and gore spray everywhere.", "The gore is everywhere.", "His severed head falls.") if PKG.ad_risk(x))
    w = FP.words({"secs": 5, "flow": {"goes": [{"at": 0, "does": "The tall woman runs. " + bad}], "who": []}}); assert "The tall woman runs." in w and not PKG.ad_risk(w)


def test_two_scenes_in_a_row_in_one_place_are_seen_differently():
    s = FP.sides([{"place": "Hill", "view": "whole, left"}, {"place": "hill", "view": "Whole, left"}, {"place": "farm", "view": ""}]); assert s[0]["view"].casefold() != s[1]["view"].casefold() and s[2]["view"]


def test_every_scene_has_a_field_and_the_people_have_a_sheet_of_their_own():
    """K30 L: ruled, our style picture flow.jpg goes first with every flowing sheet (none went before)."""
    scenes = [{"n": n, "place": "hill", "view": "v", "who": ["Tim"], "first": "He leans back."} for n in range(1, 7)]; people = FP.people_of(PEOPLE); sheets = FP.cast_sheets(people) + FP.scene_sheets(scenes, people)
    assert [s["flow"] for s in sheets] == ["cast", "wide", "wide"] and all(len(s["fields"]) == 4 and PB._is_moment(s) and PB.style_picture(s).endswith("flow.jpg") for s in sheets)
    names = [f["name"] for s in sheets for f in s["fields"]]; assert len(set(names)) == 12 and all(FP.field(n) in names for n in range(1, 7))
    text = FP.order(sheets[1], [sheets[0]]); assert "top left Nora, top right Tim" in text and "two above and two below" in text and text.endswith(FP.NONE) and len(text) < 8000
    assert "four equal tall fields" in FP.order(FP.scene_sheets(scenes[:3], people, "up_", True)[0])


def test_a_film_with_a_power_and_no_look_of_it_is_asked_once_more():
    clock = clock_of(); rows = paper(); asked = []; look = {"what": "a broad ribbon of dust that leaves her open hand and wraps whoever it hits", "colour": "bright violet"}
    def ask(role, prompt, system="", **k):
        asked.append((prompt, system)); d = answer(prompt); d["scenes"][1]["power"] = "great"; d["scenes"][2]["power"] = "fails"
        return d if len(asked) == 1 else {**d, "power_look": look}
    made = FP.direct(rows, times_of(clock), clock, Purse(), ask, power=True); assert len(asked) == 2 and "power_look" in asked[1][0] and "THE POWER IS SEEN" in asked[0][1] and made["power_look"] == look
    sheets = FP.scene_sheets(made["scenes"], made["people"], power=made["power_look"]); text = "\n".join(FP.order(s) for s in sheets); assert look["what"] in text and "bright violet" in text and "huge, filling the picture" in text and "seen to fail" in text
    fields = {FP.field(s["n"]): {"pic": f"{s['n']}.png"} for s in made["scenes"]}; got = FP.shots(made, fields); assert "bright violet" in FP.words(got[1]) and "bright violet" not in FP.words(got[0]) and PA.CLEAR not in FP.words(got[1])
    asked.clear(); FP.direct(rows, times_of(clock), clock, Purse(), lambda role, prompt, system="", **k: asked.append(system) or answer(prompt)); assert "THE POWER" not in asked[0]      # a film without one hears nothing of it
    with pytest.raises(CW.Held): FP.direct(rows, times_of(clock), clock, Purse(), lambda role, prompt, **k: answer(prompt), power=True)


def test_a_great_moment_begins_its_own_scene_and_every_order_says_no_text():
    line = ["She waits at the door for a while.", "She claps and the whole tower jumps.", "Then all is still over the farm."]; clock = clock_of(line, gap=.2); rows = paper(line, place=lambda i: "x"); T = times_of(clock)
    assert [s["lines"] for s in FP.cut(rows, T, clock)] != []; rows[1]["climax"] = True; assert any(s["lines"][0] == 2 for s in FP.cut(rows, T, clock))
    assert "stands IN the deed" in FP.asked() and "with the sound off" in FP.asked() and "No text" in FP.order(FP.cast_sheets(FP.people_of(PEOPLE))[0]) and "no text" in FP.words({"secs": 5, "flow": {"goes": [], "who": []}})


def test_a_long_order_still_has_all_four_pictures():
    people = FP.people_of([{"name": f"P{k}", "called": f"the figure number {k}", "look": "tall and thin " * 20, "clothes": "a long closed coat of many colours " * 8} for k in range(8)])
    scenes = [{"n": n, "place": "hill", "view": "v", "who": [f"P{k}" for k in range(4 * (n % 2), 4 * (n % 2) + 4)], "first": f"Picture {n}: " + "they lean far back with all their weight. " * 21} for n in (1, 2, 3, 4)]
    text = FP.order(FP.scene_sheets(scenes, people)[0]); assert all(f"Picture {n}:" in text for n in (1, 2, 3, 4)) and text.endswith(FP.NONE) and len(text) < 9400


# ------------------------------------------------------------------ into the painted road
def film(tmp_path, monkeypatch, setting, ask, lines=LINES, looks=None):
    """A whole painted film's prepare() with a faked director, painter and eye."""
    import datetime as dt
    from PIL import Image
    from whatifs import comicfilm as CF, models as M, publish as PUB, sellers as SL
    for n in os.listdir(PUB._fake_drive()):
        if n.startswith("paint"): os.remove(os.path.join(PUB._fake_drive(), n))
    for k, x in {"PAINTED_ON": "TRUE", "STAGE_OUT_FPS": "30", "PICTURE_HALF_PRICE_ON": "FALSE", "MASTERS_ON": "FALSE", "LOUD_COVER_ON": "FALSE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE", "LEARNING_ON": "FALSE"}.items(): setting(k, x)
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); monkeypatch.setattr(CF, "SECONDS", (10.0, 90.0)); clock = clock_of(lines); said = [{"who": "nora", "say": t, "seen": t, "place": "wheel room", "size": "whole"} for t in lines]
    rows = [{"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day", "who": [{"person": "nora", "pose": "stand", "face": "calm", "at": [.4, .9], "scale": 1.0}], "camera": {"size": "whole", "on": "all", "move": "still"}, "beats": []} for i in range(len(lines))]
    script = {"drawer": "stage", "paper": {"people": [{"name": "Nora"}, {"name": "Tim"}]}, "plan": {"title": "The Mill", "wish": "a wind", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}, "lines": said, "rows": rows, "chapters": [{"name": "part", "line": 0}]}
    wd = str(tmp_path / "film"); os.makedirs(wd, exist_ok=True); json.dump(script, open(os.path.join(wd, "script.json"), "w"))
    v = {"seconds": clock["words"][-1]["t1"], "clock": clock, "units": []}; json.dump(v, open(os.path.join(wd, "voice.json"), "w"))
    p = {"id": "FLOWFILM", "idea": "i", "title": "The Mill", "next": "", "step": "voice", "jobs": 1, "rounds": 0, "plan": dict(script["plan"]), "law": CW.law_marks(), "own_mend": True}; CF._keep(p, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc)); bought = []
    def buy(kind, text, ep, path, refs=(), **k):
        bought.append({"file": os.path.basename(path), "text": text, "refs": [os.path.basename(str(r)) for r in refs], "kind": kind, "ep": ep}); a = np.random.default_rng(len(bought)).integers(40, 215, (27, 48, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save(path); return path
    def see(system, prompt, images, **k): return (looks or (lambda pr: {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4}))(prompt)
    monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", see); return p, script, v, wd, bought


def test_a_film_flows_from_its_voice_to_its_plans(tmp_path, monkeypatch, setting):
    """K30 L: ruled, flow.jpg is the first attached picture of every flowing sheet, so the people's sheet is the second."""
    asked = []
    def ask(role, prompt, step="", **k): asked.append(step); return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); got = PF.prepare(p, script, v, wd); painted = got["painted"]; n = len(painted["flow"]["scenes"])
    assert asked == ["paint_shots"] and len(painted["shots"]) == len(painted["plans"]) == n and [b["file"] for b in bought][0] == "paint_flowfilm_flow_cast_1.png"
    assert all(b["refs"] == ["flow.jpg", "paint_flowfilm_flow_cast_1.png"] and "The second attached picture shows people of this film" in b["text"] for b in bought[1:]) and bought[0]["refs"] == ["flow.jpg"]
    for shot, plan in zip(painted["shots"], painted["plans"]):
        assert not shot.get("cuts") and [list(l) for l in shot["layers"]] == [["place"]] and len(plan["layers"]) == 1 and FP.flows(plan) and 2 <= shot["secs"] <= FP.LONG_MOST + .01 and plan["cam"] == {"push": [1, 1]}
    want = PA.wanted(painted); assert [w[0] for w in want] == ["view"] * n and all(s <= FP.MOST_S + PA.BREATH_S and s >= PA.LEAST_S for _k, _n, s, _x in want)
    assert len(PF.segments(got, v)) == n and not painted.get("safe") and PF.prepare(p, got, v, wd) and len(bought) == len(painted["sheets"])      # a second visit buys and asks nothing


def test_an_answer_that_cannot_be_read_twice_waits_with_a_warning_and_never_takes_the_old_road(tmp_path, monkeypatch, setting, capsys):      # K31: until then the old road, for good
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(step)
        if step == "paint_sheets": raise CW.Held("the old road is asked")
        return {"scenes": "none"}
    setting("COMIC_FILM_MAX_INR", "1500"); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); from whatifs import comicfilm as CF      # the stop a painted film really has: the old Rs 450 no longer hold the strong director beside what the film keeps
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    out = capsys.readouterr().out; assert asked == ["paint_shots"] * 4 and "its flowing scenes wait" in out and "WARN" in out and not bought and "flow" not in script["painted"] and "flow_no" not in script["painted"]      # K38: the strong director twice, then the second reader twice
    asked.clear()
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert asked == ["paint_shots", "paint_shots"]      # after its rest it is asked again, and still no old road


def test_off_is_the_road_of_before(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", system="", **k): asked.append((step, "FLOWING" in system)); raise CW.Held("enough")
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); setting("PAINT_FLOW_ON", "FALSE"); from whatifs import comicfilm as CF
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert asked[0] == ("paint_sheets", False) and not any(f for _s, f in asked) and "flow" not in script["painted"] and "flow_no" not in script["painted"]
    setting("PAINT_FLOW_ON", "TRUE"); setting("PAINT_ALIVE_ON", "FALSE"); assert not FP.on()      # a scene that could not move is no scene


def test_a_scene_whose_painting_was_not_made_borrows_the_nearest_of_its_place():
    flow = {"people": FP.people_of(PEOPLE), "scenes": [{"n": n, "lines": [n], "t0": n * 5.0, "t1": n * 5.0 + 5, "secs": 5.0, "place": "hill" if n != 2 else "farm", "view": "v", "who": ["Tim"], "first": "f", "goes": [{"at": 0, "does": f"He runs {n}."}], "hits": []} for n in (1, 2, 3)]}
    got = FP.shots(flow, {FP.field(1): {"pic": "a.png"}, FP.field(2) + "_b": {"pic": "b.png"}}); assert [s["layers"][0]["place"] for s in got] == [FP.field(1), FP.field(2) + "_b", FP.field(1)] and got[2]["flow"]["lent"] == 1 and "lent" not in got[1]["flow"]
    a, b = (FP.marked({"layers": [{"pic": "a.png"}]}, s) for s in (got[0], got[2])); assert PA.name_of(a) != PA.name_of(b)      # one painting, two scenes, two clips
    assert FP.shots(flow, {}) == []


def test_the_clip_is_ordered_by_the_scene_and_looked_at_in_eight_pictures(tmp_path, monkeypatch, setting):
    import cv2
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); jobs, seen = [], []
    def take(what, js, ep, film=None):
        out = {}
        for j in js:
            jobs.append(j); path = os.path.join(wd, j["key"] + "_home.mp4"); wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (832, 480)); im = cv2.resize(cv2.imread(j["first"]), (832, 480))
            for k in range(int(j["secs"] * 24)): wr.write(np.roll(im, 3 * (k - 40), axis=1) if k > 40 else im)      # it stands still for a second and a half first
            wr.release(); out[j["key"]] = [path]
        return out
    def look(system, prompt, images, ep):
        seen.append((prompt, images)); return {"rows": [{"row": k + 1, "ok": True} for k in range(60)]}
    monkeypatch.setattr(PA, "_large", lambda path: True); known = PA.order(p, script, wd, take, look, room=9.0); n = len(script["painted"]["shots"])
    assert len(jobs) == n and all("ONE unbroken" in j["words"] and "red felt coat" in j["words"] and "flow" not in j for j in jobs) and [f"scene {k + 1}." in j["words"] for k, j in enumerate(jobs)] == [True] * n
    big = [len(q.split("THE DEEDS\n")[1].splitlines()) if "THE DEEDS" in q else 0 for q, _im in seen]; assert len(seen) == 2 and seen[0][0].startswith(PA.ASK_BOTH) and "eight pictures" in PA.ASK_FLOW and "come open or off" in PA.ASK_FLOW and sum(big) == 2      # nobody is asked how it moves; the first scene and the one great one are seen in large
    assert [len(x[1]) for x in seen] == [-(-b // 2) + -(-(m - b) // 4) for b, m in zip(big, (PA.FIRST_LOT, n - PA.FIRST_LOT))]      # two large clips a sheet, four small ones; the first twelve are judged alone (1 Jan 2027)
    assert len(known["views"]) == n and all(c["head"] <= PA.BREATH_S and 1.4 < c["moves"] < 1.9 for c in known["views"].values()); assert PA.lay(script["painted"]["plans"], known) == n and PA.share(script["painted"]["plans"], known) == 1


def test_a_scene_the_viewer_named_is_told_again_and_its_painting_stays(tmp_path, monkeypatch, setting):
    def ask(role, prompt, step="", **k):
        d = answer(prompt)
        if "A viewer has seen" in prompt:
            for s in d["scenes"]: s["goes"][0]["does"] = "The tall woman leaps over the rail with a rope in her hand."
        return d
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); painted = script["painted"]; n = len(bought); names = [PA.name_of(x) for x in painted["plans"]]; pics = [x["layers"][0]["pic"] for x in painted["plans"]]
    painted["alive"] = {"views": {n_: {"pic": f"{k}.mp4", "still": f"{k}.png", "secs": 6.0, "head": 0} for k, n_ in enumerate(names)}, "pics": {}, "share": 1.0}; PA.lay(painted["plans"], painted["alive"])
    line = painted["shots"][1]["lines"][0] - 1; changed = PF.replan(p, script, [line], ["nobody does anything here"], v, wd, ask)
    after = [PA.name_of(x) for x in painted["plans"]]; assert line in changed and len(bought) == n and pics == [x["layers"][0]["pic"] for x in PA.bared(painted["plans"])] and sum(a != b for a, b in zip(names, after)) in (1, 2)
    assert PA.share(painted["plans"], painted["alive"]) < 1 and PA.lay(painted["plans"], painted["alive"]) == len(names) and painted["plans"][1]["layers"][0]["film"]["pic"] == "1.mp4"      # the old clip until the new one is made, and the new one is asked for
    painted["plans"] = PA.bared(painted["plans"])
    assert "leaps over the rail" in painted["shots"][1]["flow"]["goes"][0]["does"]
    assert PF.replan(p, script, [line], ["again"], v, wd, lambda *a, **k: {"no": 1}) == []      # an answer that cannot be read leaves the scene as it is


# ------------------------------------------------------------------ the Short
def test_the_short_is_painted_anew_upright_with_the_same_people(tmp_path, monkeypatch, setting):
    """K30 L: ruled, flow.jpg goes first with the upright sheet too."""
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]; n = len(bought)
    mk = lambda at, secs, skip: {"w": 1080, "h": 1920, "fps": 30, "secs": secs, "at": at, "trim": {"skip": skip, "whole": S_[at]["secs"]}, "layers": [{"pic": "wide.png"}]}
    ups = [mk(1, S_[1]["secs"] - 2.5, 2.5), mk(2, S_[2]["secs"], 0.0)]; kept, sp = [], {"ep": "SHFLOW"}
    got, lost = FP.short("FLOWFILM", script, sp, ups, wd, ["shot 1: Tim is outside", "shot 2: Nora is outside"], lambda: kept.append(1), lambda inr: True)
    new = bought[n:]; assert len(new) == 1 and "four equal tall fields" in new[0]["text"] and new[0]["refs"] == ["flow.jpg", "paint_flowfilm_flow_cast_1.png"] and new[0]["ep"] == "FLOWFILM" and lost == [] and kept
    assert all(x["h"] == 1920 and len(x["layers"]) == 1 and FP.flows(x) and os.path.isfile(os.path.join(wd, x["layers"][0]["pic"])) for x in got) and got[0]["trim"]["skip"] == 2.5
    assert "wide.png" not in json.dumps(got) and "as this begins" in new[0]["text"]
    FP.short("FLOWFILM", script, sp, [mk(1, 3.0, 2.5), mk(2, 3.0, 0.0)], wd, [], lambda: 0, lambda inr: True); assert len(bought) == n + 1      # another try of the same Short pays for no painting twice
    same, still = FP.short("FLOWFILM", script, {"ep": "SHPOOR"}, [mk(1, 3.0, 0.0)], wd, ["shot 1: Tim is outside"], lambda: 0, lambda inr: False); assert same[0]["layers"][0]["pic"] == "wide.png" and still      # no room under the film's stop: the wide film's painting, as before
    boom, _l = FP.short("FLOWFILM", script, {"ep": "SHBOOM"}, [mk(1, 3.0, 0.0)], wd, [], lambda: 0, lambda inr: 1 / 0); assert boom[0]["layers"][0]["pic"] == "wide.png"      # nothing raises into the Short


def test_a_part_of_a_scene_is_ordered_from_where_it_begins():
    shot = {"n": 1, "secs": 7.0, "flow": {"goes": [{"at": 0.0, "does": "One runs."}, {"at": 3.0, "does": "Two jumps."}, {"at": 5.5, "does": "Three falls."}], "who": []}}
    assert [g["does"] for g in FP.steps(shot, 3.2, 3.8)] == ["Two jumps.", "Three falls."] and [g["at"] for g in FP.steps(shot, 3.2, 3.8)] == [0.0, 2.3] and FP.steps(shot, 6.9, 1.0)[0]["at"] == 0


def test_the_ear_hears_the_deeds_of_a_scene():
    from whatifs import masters as MA
    v = MA._views_heard({"layers": [{"place": "a"}], "secs": 5, "flow": {"goes": [{"at": 2.0, "does": "The tower falls."}]}}, 10.0); assert v[0]["moves"] == "at 12.00 The tower falls."


# ------------------------------------------------------------------ the greatest scenes from the maker of the approved clip
def _bought(tmp_path, monkeypatch, setting, room, most="4", fail=()):
    """A finished flowing film, its orders and what was bought for it: room = the rupees its own stop has left."""
    import cv2
    from whatifs import comicfilm as CF, governor as G, samplekinds as SK, sellers as SL
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); setting("PAINT_GREAT_CLIPS", most); buys, jobs, purse = [], [], {"left": 1e4}
    monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(CF, "_fits", lambda p_, need, after: need <= purse["left"] + 1e-9); PF.prepare(p, script, v, wd); script["lines"][7]["climax"] = True; purse["left"] = room      # cut while the purse is full
    monkeypatch.setattr(SL, "booked_inr", lambda: None); monkeypatch.setattr(PA, "_large", lambda path: True); monkeypatch.setattr(PA, "GREAT_ATONCE", 1)
    def clip(path, secs, size=(832, 480)):
        wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, size); im = np.random.default_rng(3).integers(0, 255, (size[1] // 16, size[0] // 16, 3), np.uint8); im = cv2.resize(im, size)
        for k in range(int(secs * 24)): wr.write(np.roll(im, 3 * k, axis=1))
        wr.release(); return path
    def buy(kind, text, ep, path, start=None, **k):
        buys.append({"kind": kind, "text": text, "ep": ep, "first": os.path.basename(start)})
        if len(buys) - 1 in fail: raise RuntimeError("declined")
        purse["left"] -= PA.great_inr(kind); os.makedirs(os.path.dirname(path), exist_ok=True); return clip(path, int(kind[-2]))
    monkeypatch.setattr(SL, "buy", buy)
    def take(what, js, ep, film=None): jobs.extend(js); return {j["key"]: [clip(os.path.join(wd, j["key"] + "_home.mp4"), j["secs"], (j["w"], j["h"]))] for j in js}
    look = lambda system, prompt, images, ep: {"rows": [{"row": k + 1, "ok": True} for k in range(60)]}
    p["purse"] = purse; return p, script, wd, buys, jobs, take, look


def test_the_opening_the_close_and_the_dearest_scenes_are_bought_and_the_rest_is_the_machines(tmp_path, monkeypatch, setting):
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4); painted = script["painted"]; shots = painted["shots"]; n = len(shots); start = [s["n"] for s in shots if s["t0"] < FP.OPEN_S]
    assert 2 <= len(start) <= 5 and any(s["secs"] > FP.WHOLE_S for s in shots[:3]) and all(s["secs"] <= FP.WHOLE_S for s in shots if s["n"] not in start)      # the purse was full when it was cut: its opening is long
    known = PA.order(p, script, wd, take, look, room=9.0); assert len(buys) == 3 and known["great"] == 3 and len(jobs) == n - 3 and len(known["views"]) == n      # the fourth is kept for its Short
    hit = next(k for k, s in enumerate(shots) if 8 in s["lines"]); mine = [0, 1, hit]      # the opening, and one always for the climax (1 Jan 2027)
    assert [b["kind"][-2:] for b in buys] == ["5s" if shots[k]["secs"] <= 5.6 else "8s" for k in mine] and [f"scene {k + 1}." in b["text"] for k, b in zip(mine, buys)] == [True] * 3 and all("For the last" not in b["text"] and "red felt coat" in b["text"] and b["text"].isascii() for b in buys)
    assert all(not {"kind", "buy", "great", "said", "flow", "for"} & set(j) for j in jobs) and PA.lay(painted["plans"], known) == n and painted["plans"][0]["secs"] == shots[0]["secs"]      # as long as the scene, whatever was sold
    shots[-1]["flow"]["close"] = True; name = lambda k: PA.name_of(PA.bare(painted["plans"][k])); want = PA.wanted({**painted, "plans": PA.bared(painted["plans"])}); dear = PA.dearest(painted, script["lines"], want); hit = next(k for k, s in enumerate(shots) if 8 in s["lines"])
    assert dear[:len(start)] == [name(k) for k in range(len(start))] and dear[len(start)] == name(n - 1) and dear[len(start) + 1] == name(hit)      # the opening, then two people close together, then the climax


def test_what_the_machine_fails_at_comes_back_in_one_new_try_then_is_bought_then_cut(tmp_path, monkeypatch, setting, capsys):
    p, script, wd, buys, jobs, take, _look = _bought(tmp_path, monkeypatch, setting, 1e4); n = len(script["painted"]["shots"]); setting("PAINT_GREAT_CLIPS", "1"); asks = []; no = lambda k, good: {"row": k + 1, "ok": False, "good": good, "why": "somebody is gone"}
    def twice(what, js, ep, film=None): asks.append([(j["key"], j["tries"]) for j in js]); one = take(what, js, ep, film); return {k: f * j["tries"] for (k, f), j in zip(one.items(), js)}
    looks = []
    def look(system, prompt, images, ep):
        looks.append(1); return {"rows": [no(k, 6) if len(looks) == 1 and k in (4, 6) or len(looks) == 3 and k in (0, 1, 2, 3) else {"row": k + 1, "ok": True} for k in range(60)]}
    known = PA.order(p, script, wd, twice, look, room=9.0); assert [len(a) for a in asks] == [n - known["great"], 2] and all(t == 1 for _k, t in asks[-1]) and len(buys) - known["great"] == 2 == known["great_more"] and len(known["views"]) == n      # two failed twice: bought beside the film's own
    p["purse"]["left"] = 0; buys.clear(); asks.clear(); looks.clear(); known = PA.order(p, script, wd, twice, look, room=9.0); assert not buys and len(known["views"]) == n and "2 refused scenes of FLOWFILM are shown for the seconds in which they are right" in capsys.readouterr().out      # no purse: its good seconds, played slower
    for x in ("gone without having walked", "hair grows", "melt into one", "turns into something else"): assert x in PA.ASK_FLOW


def test_the_films_stop_rules_the_bought_scenes_and_the_painter_sheets(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF, samplekinds as SK
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1.5 * PA.great_inr("clip_omni_wide_8s") + FP.short_inr()); known = PA.order(p, script, wd, take, look, room=9.0); assert len(buys) == 1 and len(jobs) == len(script["painted"]["shots"]) - 1
    assert 65 < PA.great_inr("clip_omni_wide_8s") < 75 and 41 < PA.great_inr("clip_omni_tall_5s") < 46 and SK.KINDS["clip_omni_wide_8s"]["bound"] >= 8 * 5792 * 12e-6 + 1120 * 1.5e-6 and SK.KINDS["clip_omni_wide_5s"]["bound"] >= 5 * 5792 * 12e-6 + 1120 * 1.5e-6
    p["purse"]["left"] = 5; buys.clear(); assert PA.order(p, script, wd, take, look, room=9.0)["great"] == 0 and not buys      # the Short's paintings come before a bought scene
    buys.clear(); jobs.clear(); again = PA.order(p, script, wd, take, look, room=9.0, had={"great": 3}); assert not buys and again["great"] == 3      # so many a film, on whatever day
    assert FP.sheets_room(p, 20) == 0; p["purse"]["left"] = 1e4; assert FP.sheets_room(p, 20) == 20 and FP.long_most(p) == 2
    S_ = [{"n": k, "place": "hill" if k % 4 else f"farm {k}", "t0": 4.0 * k} for k in range(40)]; own = [s["n"] for s in FP.painted_ones(S_, 28)]; assert len(own) == 28 and set(range(4)) <= set(own) and {4 * k for k in range(10)} <= set(own) and all(b - a <= 2 for a, b in zip(own, own[1:]))      # who goes without: every other one that stays in its place


def test_a_film_whose_stop_carries_too_few_paintings_waits_before_anybody_is_asked(tmp_path, monkeypatch, setting, capsys):      # K31: until then the old road
    asked = []
    def ask(role, prompt, step="", **k): asked.append(step); raise CW.Held("the old road is asked")
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); from whatifs import comicfilm as CF
    monkeypatch.setattr(FP, "sheets_room", lambda p_, want, first=0: 1)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert asked == [] and "money: its stop carries 1 painter sheets" in capsys.readouterr().out and not bought and "flow_no" not in script["painted"]


def test_a_declined_scene_is_made_by_the_machine(tmp_path, monkeypatch, setting):
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4, fail=(0,)); known = PA.order(p, script, wd, take, look, room=9.0); assert len(buys) == 3 and known["great"] == 2 and len(jobs) == len(script["painted"]["shots"]) - 2 and len(known["views"]) == len(script["painted"]["shots"])


def test_the_shorts_first_scene_is_bought_once_and_booked_on_its_film(tmp_path, monkeypatch, setting):
    from whatifs import setfilm as SF
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_back", lambda *a, **k: None); pt = script["painted"]
    ups = [{**copy.deepcopy(pt["plans"][k]), "w": 1080, "h": 1920, "at": k} for k in (4, 5, 6)]; sp = {"ep": "SH1"}; go = lambda: PA.phone(sp, copy.deepcopy(ups), script, wd, lambda: None, lambda inr: True, take, look, film="FLOWFILM")
    assert go() == 1.0 and [(b["kind"], b["ep"]) for b in buys] == [(PA.sold(pt["shots"][4]["secs"], True), "FLOWFILM")] and "scene 5." in buys[0]["text"] and len(jobs) == 2
    sp.pop("alive_asked"); go(); assert len(buys) == 1; pt["alive"] = {"great": 4}; PA.phone({"ep": "SH2"}, copy.deepcopy(ups), script, wd, lambda: None, lambda inr: True, take, look, film="FLOWFILM"); assert len(buys) == 1      # never twice, and never a fifth


def test_a_take_of_a_few_words_goes_out_with_three_plain_words(setting):
    from whatifs import breath as BR
    assert BR.brief("[bored, dry, not impressed at all]") == "[bored dry]" and BR.brief("") == "" and BR.few(["He says no."]) and not BR.few(["He says no.", "Then he goes home."])
    for tones in ([""], ["dread"], ["sure"]):
        for power in (None, True, "LOVE"): m = BR.mark(tones, power, True); assert len(m.strip("[]").split()) <= 3 and "," not in m and "-" not in m
    assert BR.mark(["dread"], None, True).startswith("[dread ") and "," in BR.mark([""], None)      # a long take keeps the approved mark


# ------------------------------------------------------------------ the finishing look
def _dark(kind=0):
    """Two pictures of one dark scene: deep blue ground, a grey face, a black bar."""
    a = np.zeros((90, 160, 3), np.uint8); a[:] = (90, 60, 40); a[20:60, 40:100] = (150, 160, 170); a[:, :12] = 2; return np.roll(a, 7 * kind, axis=0)


def test_a_dark_scene_is_lifted_in_one_light_and_ink_stays_black():
    from whatifs import finish as FIN
    text, g = FIN.cube([_dark(k) for k in range(8)]); again, _g = FIN.cube([_dark(k) for k in range(8)]); assert text == again and FIN.MOST <= g < 1 and text.startswith("LUT_3D_SIZE 33")
    rng = np.random.default_rng(1); night = np.clip(rng.normal(.36, .16, (4000, 3)), 0, 1).astype(np.float32); g = FIN.gamma(np.clip(night @ FIN._luma(), 1e-4, 1)); out = FIN.look(night, g); assert .44 <= float((out @ FIN._luma()).mean()) <= .60
    assert float(FIN.look(np.array([[.01, .01, .01]], np.float32), FIN.MOST).max()) < .03 and FIN.gamma(np.full(10, .7, np.float32)) == 1.0      # ink stays, a bright scene keeps its light


def test_a_drawn_scene_goes_through_the_finish_once_and_a_fault_costs_only_the_look(tmp_path, setting, monkeypatch, capsys):
    import cv2
    from whatifs import finish as FIN, paintshot as PS
    cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(_dark(), (640, 360))); plan = PS.film([PS.place("a.png")], secs=1.0, camera={"push": [1, 1]}, w=640, h=360, fps=30); seg = {"plan": plan, "from": 0, "shot_from": 0, "frames": 12, "fps": 30, "shot": 0}; out = {}
    def mean(path):
        cap = cv2.VideoCapture(path); ok, f = cap.read(); cap.release(); assert ok; return f.astype(float).mean() / 255
    for on in ("FALSE", "TRUE"): setting("PAINT_FINISH_ON", on); d = str(tmp_path / f"{on}.mp4"); PF._draw_segment(seg, d, str(tmp_path)); out[on] = (mean(d), PF.segment_name(seg, 0), FIN.finished(d))
    assert out["TRUE"][0] > out["FALSE"][0] + .05 and out["TRUE"][1] != out["FALSE"][1] and out["TRUE"][2] and not out["FALSE"][2] and not [f for f in os.listdir(tmp_path) if f.endswith(".cube")]
    twice = {"layers": [{"pic": "a.png", "film": {"pic": "TRUE.mp4"}}]}; assert FIN.scene(twice, lambda n: _dark(), 12, str(tmp_path), str(tmp_path / "x.cube")) == "" and "no second pass" in capsys.readouterr().out
    monkeypatch.setattr(FIN, "graph", lambda *a: "nosuchfilter"); d = str(tmp_path / "bad.mp4"); PF._draw_segment(seg, d, str(tmp_path)); assert abs(mean(d) - out["FALSE"][0]) < .01 and "without its finish" in capsys.readouterr().out


def test_the_short_gets_the_same_finish_scene_by_scene(tmp_path, setting):
    import cv2
    from whatifs import paintcut as PC, paintshot as PS
    cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(_dark(), (360, 640))); plan = {**PS.film([PS.place("a.png")], secs=.4, camera={"push": [1, 1]}, w=360, h=640, fps=30), "at": 0}; got = {}
    for on in ("FALSE", "TRUE"):
        setting("PAINT_FINISH_ON", on); d = PC.draw([copy.deepcopy(plan), copy.deepcopy(plan)], str(tmp_path), str(tmp_path / on), str(tmp_path / f"{on}.mp4")); cap = cv2.VideoCapture(d); v = []
        while True:
            ok, f = cap.read()
            if not ok: break
            v.append(f.astype(float).mean() / 255)
        got[on] = v
    assert len(got["TRUE"]) == len(got["FALSE"]) == 24 and min(got["TRUE"]) > max(got["FALSE"]) + .05 and max(got["TRUE"]) - min(got["TRUE"]) < .02      # one light, no flicker


def test_the_machine_away_from_home_finishes_too(tmp_path, monkeypatch):
    from whatifs import cloud_paint as CP, finish as FIN, paintshot as PS, comicstage as CG
    import base64, cv2
    cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(_dark(), (640, 360))); plan = PS.film([PS.place("a.png")], secs=1.0, camera={"push": [1, 1]}, w=640, h=360, fps=30); b = base64.b64encode(open(tmp_path / "a.png", "rb").read()).decode()
    job = {"i": 0, "plan": plan, "seg": {"from": 0, "shot_from": 0, "fps": 30, "frames": 6}, "frames": 6, "fps": 30, "code": CG.code_words(30), "pics": {"a.png": b}, "mouth": [], "allow": 5.0, "until": 9e9, "finish": FIN.WORK_S}
    monkeypatch.setattr(CP.CM, "watch", lambda *a, **k: None); r = CP.paint_segment(job)      # its own watch ends the whole process, which here is the tests' own
    assert not r["fault"], r["fault"]
    open(tmp_path / "m.mp4", "wb").write(r["mp4"]); assert FIN.finished(str(tmp_path / "m.mp4")) and "finish" in CP.PAINT_MODULES and CP.order_s([job]) > CP.order_s([{**job, "finish": 0}])


# ------------------------------------------------------------------ 30 Dec 2026, evening: the month's machine, the keep, the half price
def test_the_machines_own_limit_stops_the_month(setting, monkeypatch):
    from whatifs import freemotion as FM, governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 99999.0); monkeypatch.setattr(FM, "used_usd", lambda *a, **k: 5.0)
    setting("FREE_MOTION_PAID_ON", "TRUE"); setting("FREE_MOTION_USD_MONTH", "28"); setting("FREE_MOTION_LIMIT_USD", "42.5"); assert FM.stop_usd() == 41.0
    setting("FREE_MOTION_PAID_ON", "FALSE"); assert FM.stop_usd() == 28.0


def test_a_short_machine_month_is_shared_evenly(tmp_path, monkeypatch, setting):
    from whatifs import freemotion as FM, governor as G, paintalive as PA
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4)
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(G, "long_kept", lambda *a, **k: 10); monkeypatch.setattr(PA, "extra_great", lambda n: 0)
    monkeypatch.setattr(PA, "month_usd_left", lambda: (100.0, 100.0)); assert PA.share_usd(10) == PA.film_usd()      # it carries all ten: none is cut
    monkeypatch.setattr(PA, "month_usd_left", lambda: (6.0, 6.0)); monkeypatch.setattr(FM, "credit_left", lambda: 100.0); assert PA.share_usd(10) == pytest.approx(0.6)      # K38d: a whole tenth, for a Short moves by its film's scenes and takes no part of it
    known = PA.order(p, script, wd, take, look)      # K23's share and spill: the first film already keeps to its tenth, and what that does not carry is bought
    assert len(buys) > 3 and p["beside_inr"] > 0 and known["great"] == 3


def test_until_three_films_ended_the_usual_price_is_kept(setting, monkeypatch):
    from whatifs import costguard as CG, governor as G
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(CG, "paid_steps", lambda *a, **k: [{"key": "voices", "inr": 5000.0, "usual_inr": 70.0}])
    setting("COMIC_FILM_MAX_INR", "4000"); setting("PAINTED_ON", "TRUE"); setting("COMIC_KEEP_INR", ""); setting("PAINT_FLOW_ON", "TRUE"); usual = FP.usual_inr(); assert 300 < usual < 4000 and G.long_price() == usual
    setting("COMIC_KEEP_INR", "900"); assert G.long_price() == min(900.0, usual) or G.long_price() == 900.0
    setting("COMIC_KEEP_INR", ""); setting("PAINT_FLOW_ON", "FALSE"); assert G.long_price() == 4000.0


def test_only_the_first_film_pays_the_full_picture_price(setting, monkeypatch):
    from whatifs import core, sellers as SL
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); setting("PAINTED_ON", "TRUE"); monkeypatch.setattr(SL, "FIRST_FULL", True); rows = []
    monkeypatch.setattr(SL, "store", lambda: type("T", (), {"rows": staticmethod(lambda tab: rows)})()); p = {"id": "two"}; assert not SL.picture_later_on(p)
    rows.append({"kind": "setfilm", "format": "comic", "id": "one", "status": "FAILED"}); assert not SL.picture_later_on(p)
    rows.append({"kind": "setfilm", "format": "comic", "id": "one", "status": "PUBLIC"}); assert SL.picture_later_on(p)


def test_scenes_are_long_enough_and_never_too_long():
    c = clock_of(LINES * 4, 2.6, .4); s = [x["secs"] for x in FP.cut(paper(LINES * 4), times_of(c), c)]
    assert all(FP.LEAST_S - .01 <= x <= FP.MOST_S + .01 for x in s) and sum(s) / len(s) > 4.0
    W = c["words"]; before = {round(W[k + 1]["t0"], 3): w["w"].casefold() for k, w in enumerate(W[:-1])}; ends = [before.get(round(x["t1"], 3), "") for x in FP.cut(paper(LINES * 4), times_of(c), c)[:-1]]; assert sum(w in FP.GLUED for w in ends) <= 1, ends      # never "the | great wheel"
