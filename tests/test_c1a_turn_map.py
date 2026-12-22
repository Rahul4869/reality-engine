"""C1a (desk, 22 Dec 2026): the long video's writer plans ONE turn of a PERSON in the middle of the film and names its chapters for scenes. The plan is
asked again once, the script is rewritten once (inside the writers' one mandatory fix), then the best plan goes on and it is said - never a hold."""
import copy, json
import pytest
from whatifs import core, enforce as EN, episode as EP, turnmap as TM

NAMES = ("The bed lifts off", "Breakfast on the ceiling", "The street lets go", "Mira holds the rope", "The rope is cut", "Your front door")


def bible(**marks):
    """Six beats, the person's turn on beat 4, the second on beat 5; `marks` = {beat field: {n: value}} laid over it."""
    beats = [{"n": i + 1, "purpose": f"part {i + 1}", "chapter": NAMES[i], "turn": {4: "big", 5: "second"}.get(i + 1, ""), "who": "Mira" if i == 3 else "", "stake": "her son" if i == 3 else ""}
             for i in range(6)]
    for field, vals in marks.items():
        for n, v in vals.items(): beats[n - 1][field] = v
    return {"beats": beats, "look": "x"}


def script(*words):
    """A narration of one beat per number: that many spoken words each (a tag, a label and a heading are never spoken)."""
    return "\n".join(f"## BEAT {i}\n[DIRECTOR] [calm] " + " ".join(["word"] * n) for i, n in enumerate(words, 1))


def test_where_the_turn_begins_in_the_finished_voice_is_kept_and_said_and_nothing_is_held():
    units = [{"start": 100.0 * i, "beat": i + 1} for i in range(6)]
    core.take_degraded(); assert TM.heard(units, 600.0, bible()) == 0.5 and core.take_degraded() == []
    assert TM.heard(units, 350.0, bible()) == 0.857 and TM.heard(units, 1200.0, bible()) == 0.25      # late, then early: a number comes back, never a stop ...
    said = core.take_degraded(); assert ["86%" in said[0], "25%" in said[1], "35-75%" in said[0], len(said)] == [True, True, True, 2], said      # ... and the episode's notes say it
    for u, b in ((units[:3], bible()), (units, {}), (units, None), ([], bible()), ([{"start": 0.0}], bible())): assert TM.heard(u, 600.0, b) is None
    assert core.take_degraded() == []


def test_a_missing_mark_never_loses_the_place():
    unmarked = {"beats": [{"n": i, "purpose": f"part {i}"} for i in range(1, 7)]}                # a plan or a draft written before this change
    for text, b in ((script(20, 20, 10, 20, 20, 10), unmarked), (script(20, 20, 10), bible()), (script(50, 50), {}), ("", bible()), ("no heading at all", None)):
        assert TM.place(text, b) is None and TM.script_issues(text, b) == [], text[:40]
    assert TM.place(script(20, 20, 10, 20, 20, 10), bible()) == 0.5
    b = TM.settle(copy.deepcopy(unmarked)); assert [x.get("turn") for x in b["beats"]] == ["", "", "", "big", "", ""]        # the middle beat of six
    assert TM.settle({}) == {} and TM.settle({"beats": []}) == {"beats": []} and TM.settle(None) is None


def test_the_plan_says_what_is_wrong_with_its_turn_and_its_chapters():
    assert TM.plan_issues(bible()) == []
    assert any("exactly one" in x.lower() for x in TM.plan_issues(bible(turn={4: ""})))
    assert any("exactly one" in x.lower() for x in TM.plan_issues(bible(turn={2: "big"})))
    assert any("first or the last" in x for x in TM.plan_issues(bible(turn={4: "", 6: "big"})))
    assert any("who" in x for x in TM.plan_issues(bible(who={4: " "})))
    for bad in ("", "Intro", "Why the bed lifts", "The bed lifts off?"):
        assert any("chapter" in x for x in TM.plan_issues(bible(chapter={2: bad}))), bad
    assert TM.plan_issues(bible(chapter={2: "When the street lets go"})) == []                   # a scene may open on when or where
    assert TM.plan_issues(bible(chapter={2: "x" * 60})) == []                                    # a long name is cut by code at a word: no paid re-ask for it


def test_settle_keeps_one_middle_turn_and_no_question_chapter():
    b = TM.settle(bible(turn={1: "big", 3: "big"}, chapter={1: "Intro", 2: "Why does the bed lift?"}, purpose={1: "", 2: "the bed lifts off the floor?"}))
    assert [x["turn"] for x in b["beats"]] == ["", "", "", "big", "second", ""]                  # of the marked middle beats the one nearest the aim stays
    assert [x["chapter"] for x in b["beats"]][:3] == ["Part 1", "the bed lifts off the floor", NAMES[2]] and TM.plan_issues(b) == []
    assert TM.settle(bible(turn={4: "", 6: "big", 2: "second"}))["beats"][3]["turn"] == "big"      # a turn on the last beat moves to the middle ...
    assert [x["turn"] for x in TM.settle(bible(turn={4: "", 6: "big", 2: "second", 5: ""}))["beats"]] == ["", "", "", "big", "", ""]      # ... and a second one before it is no second


def test_the_writer_is_told_the_word_range():
    t = TM.writer_brief(bible(), 1300)
    assert "BEAT 4" in t and "between word 585 and word 780" in t and "Mira" in t and "her son" in t
    assert "BEAT 5" in t and "between word 845 and word 1105" in t
    assert TM.writer_brief({"beats": [{"n": 1}]}, 1300) == "" and TM.writer_brief(None, 1300) == ""


def test_no_chapter_is_a_question_or_intro():
    assert [TM.chapter_name(x) for x in bible()["beats"]][:2] == list(NAMES[:2])
    assert TM.chapter_name({"n": 3, "purpose": "the flood"}) == "the flood" and TM.chapter_name({"n": 3}) == "Part 3"      # a draft written before this change
    assert TM.chapter_name({"chapter": "The long night Mira holds the rope for everyone"}) == "The long night Mira holds the rope for" and TM.chapter_name({"chapter": "x" * 60}) == "x" * 40
    at = [(0.0, NAMES[0]), (90.0, NAMES[1]), (180.0, NAMES[2])]
    assert EP.chapters({}, at, first=NAMES[0]) == [("0:00", NAMES[0]), ("1:30", NAMES[1]), ("3:00", NAMES[2])]


def _asked(monkeypatch, plans):
    """The room with the bible's answers taken from `plans` in turn (the last one again); returns the prompts of the bible's calls and the writers' briefs."""
    from whatifs import manage as MG, models as M, room as ROOM
    from whatifs.sampler import draw as DRAW
    prompts, briefs = [], []; real, many = ROOM.ask, M.ask_many
    def ask(role, system, prompt, **k):
        if role != "bible": return real(role, system, prompt, **k)
        prompts.append(prompt); out = plans[min(len(prompts), len(plans)) - 1]
        if isinstance(out, Exception): raise out
        return dict(real(role, system, prompt, **k), beats=copy.deepcopy(out["beats"]))
    monkeypatch.setattr(ROOM, "ask", ask)
    monkeypatch.setattr(M, "ask_many", lambda reqs, *a, **k: (briefs.extend(str(r["system"]) for r in reqs if r.get("role") == "writer"), many(reqs, *a, **k))[1])
    MG.setup(); return prompts, briefs, ROOM.run_room(DRAW("EPC1A", "collective"), "EPC1A")


def test_the_plan_is_asked_again_once_not_twice(monkeypatch):
    bad = bible(turn={4: ""}, chapter={2: "Why the bed lifts"})
    prompts, briefs, room = _asked(monkeypatch, [bad, bad])
    assert len(prompts) == 2 and "exactly ONE" in prompts[1] and "Why the bed lifts" in prompts[1]      # the second call reads the first plan and what is wrong with it
    assert room["bible"]["beats"][3]["turn"] == "big" and TM.chapter_name(room["bible"]["beats"][1]) == "part 2"        # still wrong: code settles it and the film goes on
    assert briefs and all("BEAT 4 is THE BIG TURN" in b for b in briefs)


def test_a_good_plan_is_asked_once(monkeypatch):
    prompts, briefs, room = _asked(monkeypatch, [bible()]); assert prompts == ["Write the bible."] and room["bible"]["beats"] == bible()["beats"]


def test_a_re_ask_that_fails_or_is_worse_keeps_the_first_plan(monkeypatch):
    prompts, briefs, room = _asked(monkeypatch, [bible(who={4: ""}), RuntimeError("no model answered")])
    assert len(prompts) == 2 and [b["chapter"] for b in room["bible"]["beats"]] == list(NAMES)
    worse = bible(turn={4: ""}, chapter={2: ""}); first = bible(who={4: ""})
    assert TM.plan(first, lambda fix: worse)["beats"][3]["chapter"] == NAMES[3] and TM.plan(first, lambda fix: None) == first and TM.plan(first, lambda fix: bible()) == bible()


def test_the_stand_in_plan_is_a_good_one():
    from whatifs import fakes as FK
    b = json.loads(FK.fake_reply("bible", "x")); assert TM.plan_issues(b) == [] and TM.big(b) == 4


def test_a_turn_in_the_wrong_place_is_rewritten_once_inside_the_one_fix(monkeypatch):
    from whatifs import models as M
    asked = []; late, good = script(30, 30, 30, 4, 3, 3), script(20, 20, 10, 20, 20, 10); answer = [good]
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"script": answer[0]})
    monkeypatch.setattr("whatifs.growth.retention_issues", lambda *a, **k: {"issues": []}); monkeypatch.setattr(EN, "marker_issues", lambda *a, **k: [])
    out, issues = EN.fix_all({"script": late}, "brief", {}, "EPC1A", "long", bible=bible())
    assert len(asked) == 1 and "TURN FIX" in asked[0] and "begins at word 90 of 100 (90%)" in asked[0] and "between word 45 and word 60" in asked[0] and out["script"] == good and len(issues) == 1
    asked.clear(); answer[0] = script(50, 45, 1, 1, 1, 1)                          # the rewrite made it worse, and nothing else was asked of it: the first script goes on
    out, issues = EN.fix_all({"script": late}, "brief", {}, "EPC1A", "long", bible=bible()); assert len(asked) == 1 and out["script"] == late
    asked.clear(); out, issues = EN.fix_all({"script": good}, "brief", {}, "EPC1A", "long", bible=bible()); assert asked == [] and issues == []
    assert EN.fix_all({"script": late}, "brief", {}, "EPC1A", "long") == ({"script": late}, []) and asked == []        # no plan handed in: as before


def test_a_film_whose_turn_stays_late_is_still_voiced_and_its_first_chapter_is_a_scene(monkeypatch):
    """The whole road from the room to the package: a turn at 90% after its one rewrite loses no place; the voice is bought and the chapters are the scenes'."""
    from tests.test_m_t10_free_first import _long
    def late(room):
        lines = [l for l in room["script"]["script"].split("\n") if l.strip() and not l.startswith("##")]
        room["script"] = dict(room["script"], script="\n".join(["## BEAT 1"] + lines[:-1] + ["## BEAT 4"] + lines[-1:])); room["bible"] = dict(room["bible"], beats=bible()["beats"]); return room
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "may_start", lambda *a, **k: (True, ""))                # whether a long video may start at all is another test's
    EP_, ROOM, slot = _long(monkeypatch, late); voiced, got = [], []
    real = EP_.narrate; monkeypatch.setattr(EP_, "narrate", lambda *a, **k: voiced.append(1) or real(*a, **k))
    class Stop(Exception): pass
    def package(room, chs, d, ep, opening=None):
        got.append((d["turn_at"], chs, d["beat_map"])); raise Stop("the test ends at the package")
    monkeypatch.setattr(ROOM, "package", package)
    try: EP_.produce(slot)
    except Stop: pass
    e = core.store().rows("Episodes")[-1]
    assert voiced and got, e
    at, chs, marks = got[0]
    assert at > TM.HARD[1] and at != 1.0 and chs[0] == ("0:00", NAMES[0]) and marks[0][1] == NAMES[0], got


@pytest.mark.parametrize("bad", [False, True])
def test_a_whole_film_with_a_bad_plan_buys_one_plan_call_more_and_nothing_else(monkeypatch, tmp_path, bad):
    """LONG_RULING 4.2, counted on a whole offline production (tests/paid_calls.py): a plan that stays bad costs ONE more plan call and no second rewrite."""
    from tests.paid_calls import C1A_ADDED, count
    from whatifs import fakes as FK, publicdoor as PD
    monkeypatch.setattr(PD, "may_start", lambda *a, **k: (True, ""))                # whether a long video may start at all is another test's
    if bad:
        import sys
        real = FK.fake_reply
        def fake(key, *a, **k):
            t = real(key, *a, **k)
            return t if key != "bible" else json.dumps(dict(json.loads(t), beats=[dict(x, turn="") for x in json.loads(t)["beats"]]))
        for mod in list(sys.modules.values()):
            if getattr(mod, "__name__", "").startswith("whatifs.") and getattr(mod, "fake_reply", None) is real: monkeypatch.setattr(mod, "fake_reply", fake)
    n, r = count(monkeypatch, tmp_path); more = C1A_ADDED["text:bible"] if bad else 0
    print("TURN_MAP_CALLS " + json.dumps(n, sort_keys=True)); assert r.get("ok"), r
    assert (n["text:bible"], n["text:rewrite"], n["voice_job"], sum(v for k, v in n.items() if k.startswith("text:"))) == (1 + more, 2, 1, 33 + more), n      # every text call of the film: 33 with a good plan, 34 with a bad one


def test_a_shorts_one_fix_is_the_same_request_with_the_plan_handed_in(monkeypatch):
    """LONG_RULING 4.3: a Short's road through fix_all is the same bytes - the turn is asked of a long video only."""
    from whatifs import models as M
    asked = []; late = script(30, 30, 30, 4, 3, 3)
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append((role, system, prompt, sorted(k))) or {"script": "x"})
    monkeypatch.setattr("whatifs.growth.retention_issues", lambda *a, **k: {"issues": ["one"]}); monkeypatch.setattr(EN, "marker_issues", lambda *a, **k: [])
    EN.fix_all({"script": late}, "brief", {}, "SHC1A", "short"); EN.fix_all({"script": late}, "brief", {}, "SHC1A", "short", bible=bible())
    assert len(asked) == 2 and asked[0] == asked[1] and "TURN FIX" not in asked[0][2]
