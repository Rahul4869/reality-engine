"""THE FELT FORM (23 Dec 2026, FELT_BRIEF): a Short that is ONE thing done to ONE body and grows worse - the body ladder before any sentence, the shots counted by code.
The trial Short was fourteen facts read over fourteen posed pictures; our own order had asked for that. Point 1: what the writer answers is counted here on the answer itself."""
import copy
import pytest
from whatifs import contract as CON, core, felt as FELT, formats as FMT, models as M, room2 as R2, shorthook as SHH, shorts2 as SH
from whatifs.org import shortseat as SEAT


def _script():
    """A felt script that keeps every count: seven rungs, 28 shots, one of them without a word, right before the worst rung."""
    parts = ["feet", "knees", "thighs", "waist", "chest", "mouth", "lungs"]
    rungs = [{"n": i + 1, "force": f"the corn takes his {p}", "part": p, "seen": f"corn packed around his {p}", "fight": "he pulls and it packs tighter" if i in (1, 3, 5) else "", "worse": f"because rung {i} let the corn close in" if i else "",
              "light": "bright noon light from the hatch" if i < 3 else "one shaft of light in grey dust", "gear": "dusty", "from": i * 10, "to": i * 10 + 9, "fx": "none", "sound": "dry corn pouring"} for i, p in enumerate(parts)]
    views = ["own-eyes-down", "extreme-close", "own-hands", "medium"]
    says = ["If you fall into corn,", "it swallows you standing up.", "Both your feet are gone", "before you can turn around.", "You pull one knee,", "and the other sinks deeper.", "The corn fills every gap", "your leg leaves behind it.",
            "Your thighs are locked now.", "Ten men could not", "pull you out of here.", "The ladder is right there.", "One arm too far away from you.", "You throw all your weight at it,", "and the corn answers with", "a hand's width of you.",
            "Now it reaches your ribs.", "Breathe out, and it moves in.", "Breathe in, and nothing moves.", "", "The corn is at your mouth.", "You shut your lips tight,", "and the dust finds your nose.", "Your chest cannot open again.", "Your eyes go dark first, and",
            "then one hand feels cold air.", "They cut the steel wall open,", "and the corn lets go of you."]
    rung_of = [1] * 4 + [2] * 4 + [3] * 4 + [4] * 4 + [5] * 4 + [6] * 4 + [7] * 4
    shots = [{"rung": r, "cam": f"{r}{'ab'[i % 2]}", "view": views[i % 4], "seen": f"my legs in corn, dry corn pressing hard on both my {parts[r - 1]}" if i % 4 in (0, 2) else f"the man's {parts[r - 1]} pressed by corn, jaw tight, eyes wide",
              "move": "corn pours in around him", "say": s} for i, (r, s) in enumerate(zip(rung_of, says))]
    return {"title": "What if you fell into a corn silo?", "promise": "Corn swallows you standing up", "event": {"force": "the weight of the corn", "want": "the ladder", "trap": "every pull packs it tighter", "line": "at the chest he cannot breathe"},
            "place": "inside a tall corn silo", "gear": "orange T-shirt with one broad white band, navy knee-length shorts, white sneakers", "gauge": {"name": "CORN", "unit": "cm"}, "worst": 6, "rungs": rungs, "shots": shots,
            "facts": [{"said": "Ten men could not pull you out of here.", "basis": "the pull on a man buried to the waist is several times his weight"}]}


@pytest.fixture(autouse=True)
def _pace(setting): setting("SHORT_WPS", "3.0")      # the guide's pace as it ships (the older tests' lump keeps the one of before)


def _misses(**k):
    sc = copy.deepcopy(_script()); [f(sc) for f in k.get("do", ())]; return " | ".join(FELT.misses(sc))


# ------------------------------------------------------------------ 1. the counts on the answer
def test_a_script_that_keeps_every_count_has_no_miss(setting):
    assert FELT.misses(_script()) == []


def _views(sc, old, new):
    for s in sc["shots"]:
        if s["view"] in old: s["view"] = new


@pytest.mark.parametrize("name, do, word", [
    ("five rungs", lambda sc: (sc.update(rungs=sc["rungs"][:5], worst=4), [s.update(rung=min(5, s["rung"])) for s in sc["shots"]]), "5 rungs"),
    ("a rung without its cause", lambda sc: sc["rungs"][3].update(worse=""), "rung 4 does not say why"),
    ("danger comes late", lambda sc: [s.update(seen="a wide green field under the sun", move="grass bends") for s in sc["shots"][:2]], "shot 1 or 2"),
    ("too few own eyes", lambda sc: _views(sc, ("own-eyes-down", "own-hands"), "medium"), "own-eyes"),
    ("too few extreme closes", lambda sc: _views(sc, ("extreme-close",), "medium"), "extreme-close"),
    ("three shots without a body", lambda sc: [sc["shots"][i].update(seen="grain pouring from a steel spout") for i in (5, 9, 13)], "without a body"),
    ("a simile", lambda sc: sc["shots"][5].update(say="it grips like a fist."), "like a"),
    ("other clothes", lambda sc: sc["shots"][9].update(seen="the man in a grey raincoat, corn at his thighs"), "raincoat"),
    ("too few words", lambda sc: [s.update(say=" ".join(s["say"].split()[:2])) for s in sc["shots"]], "words"),
    ("no held breath before the worst", lambda sc: sc["shots"][19].update(say="and it takes"), "without words"),
    ("the worst comes too early", lambda sc: sc.update(worst=3), "60 to 75%"),
    ("no release", lambda sc: (sc.update(worst=7), sc["shots"][19].update(say="hold on"), sc["shots"][23].update(say="")), "release"),
    ("nine words in a shot", lambda sc: sc["shots"][6].update(say="The corn fills every single gap that you leave"), "9 words"),
    ("21 shots", lambda sc: sc.update(shots=sc["shots"][:21]), "21 shots"),
    ("a posed man", lambda sc: sc["shots"][3].update(seen="the man standing calmly in corn"), "calm"),
    ("a gauge that turns back", lambda sc: sc["rungs"][2].update({"from": 5, "to": 3}), "gauge"),
    ("a view nobody knows", lambda sc: sc["shots"][3].update(view="drone"), "drone"),
    ("the film jumps back a rung", lambda sc: sc["shots"][12].update(rung=1, cam="1a"), "goes back"),
    ("an effect nobody knows", lambda sc: sc["rungs"][2].update(fx="lens flare"), "lens flare"),
])
def test_each_count_is_named_when_it_is_missed(setting, name, do, word):
    said = _misses(do=[do]); assert word in said, f"{name}: {said or 'nothing missed'}"


# ------------------------------------------------------------------ 2. the road: the order, the script as the road reads it, one rewrite, held
@pytest.fixture
def felt_on(setting): setting("FELT_FORM_ON", "TRUE")


def test_the_felt_form_ships_off_and_is_form_d_only(setting):
    assert core.DEFAULTS["FELT_FORM_ON"][0] == "FALSE" and not FELT.on("D")
    setting("FELT_FORM_ON", "TRUE"); assert FELT.on("D") and not FELT.on("A") and not FELT.on("")


def test_the_writer_is_ordered_an_event_and_none_of_the_five_list_rules(felt_on):
    b = FMT.short_brief("D"); assert b == FELT.brief() and b.isascii()
    for w in ("ONE accident happening to one man", "BODY LADDER", "THE SWAP TEST", "6 to 8 RUNGS", "extreme-close", "own-eyes-down", "RECIPE", '"worst"', '"gauge"'): assert w in b, w
    for w in ("told along a COUNT", "One picture a SCENE", "one scene for each step", "at least one scene in four", "ONE sentence of 8 to 12 words", "the camera holds still", "The numbers live in the labels"): assert w not in b, w
    assert "{" not in b.split("JSON only:")[0], "a number of the order was not filled in"
    assert FMT.short_tokens("D") >= 7000      # the answer is 28 shots long, not 16 lines


def test_the_openers_of_the_last_shorts_reach_the_order(felt_on):
    assert "'if you fall'" in FMT.short_brief("D", avoid=["if you fall"]) and FMT.short_brief("D", avoid=["if you fall"]).startswith(FELT.brief()[:4000])


def test_the_road_reads_a_felt_script_as_its_rungs_in_the_order_they_are_said(felt_on):
    sc = FELT.carry(_script()); b = sc["beats"]
    assert len(b) == 7 and [x["role"] for x in b] == ["condition"] + ["count"] * 5 + ["ending"] and " ".join(FMT.short_lines(sc)) == FELT.text(sc)
    assert FMT.short_kept_report(sc, "D")["problems"] == [] and SH.valid(sc, "D") == [] and FELT.carry(sc)["beats"] == b      # carried twice = once
    assert SH.valid({"title": "What if?", "beats": b}, "D") and SH.valid(FELT.carry(dict(_script(), shots=[])), "D") and SH.valid("no", "D")      # a list of lines, an empty film, no object


def test_the_seat_names_the_misses_and_not_the_lists_own_rules(felt_on):
    sc = FELT.carry(_script()); assert SEAT.script_issues(sc, "D") == [], SEAT.script_issues(sc, "D")
    sc = _script(); sc["shots"][5]["say"] = "it grips you like a fist."; r = SEAT.script_issues(FELT.carry(sc), "D")
    assert len(r) == 1 and r[0].startswith("THE FILM: ") and "like a" in r[0], r


def _written(monkeypatch, answers):
    """shorts2.write with the model's answers scripted: every request it sends, and what came of them."""
    asked = []; left = list(answers)
    def many(calls): asked.extend(calls); return [copy.deepcopy(left.pop(0)) for _ in calls]
    def one(role, system, prompt, **k): asked.append(dict(role=role, system=system, prompt=prompt, **k)); return copy.deepcopy(left.pop(0))
    monkeypatch.setattr(M, "ask_many", many); monkeypatch.setattr(M, "ask", one); monkeypatch.setattr(R2, "jury", lambda items, *a, **k: (asked.append({"jury": items, "rubric": a[0]}), (0, {}))[1])
    return SH.write({"premise": "What if you fell into a corn silo?"}, "D", "", "SHFELTW", []), asked


def test_a_miss_is_sent_back_once_named_and_then_the_short_is_held(monkeypatch, setting, felt_on):
    setting("SHORTS_VARIANTS", "1"); bad = _script(); bad["shots"][5]["say"] = "it grips you like a fist."
    sc, asked = _written(monkeypatch, [bad, bad, bad, bad]); w = [a for a in asked if a.get("role") == "short_writer"]
    assert [a["fake_key"] for a in w] == ["short_script", "short_fix"] and "no 'like a'" in w[1]["prompt"] and '"rungs"' in w[1]["prompt"], [a["fake_key"] for a in w]
    assert all(a["system"].startswith(FELT.brief()[:4000]) for a in w)
    st, why = CON.p_short_story({"short": {"script": sc, "format": "D"}}); assert st == CON.FAIL and "like a" in why
    sc, asked = _written(monkeypatch, [bad, _script()]); assert FELT.misses(sc) == [] and sc["beats"]
    st, why = CON.p_short_story({"short": {"script": sc, "format": "D"}}); assert st == CON.PASS and "worst" in why, why


def test_the_jury_sees_the_pictures_beside_the_words(monkeypatch, setting, felt_on):
    setting("SHORTS_VARIANTS", "2"); _sc, asked = _written(monkeypatch, [_script(), _script()]); j = next(a for a in asked if "jury" in a)
    assert "my legs in corn" in j["jury"][0] and "If you fall into corn," in j["jury"][0] and "body" in j["rubric"]


def test_the_held_road_is_not_walked_again_by_a_mend(monkeypatch, setting, felt_on):
    """One rewrite, then held: neither the free mend nor the gate's mend writes a felt script a third time."""
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("a further rewrite was asked for"))
    bad = _script(); bad["shots"][5]["say"] = "it grips you like a fist."; sc = FELT.carry(bad); held = [("short_story", "x")]
    assert SH._free_mend(sc, held, "SHFELTM", "D", "", [], {"premise": "x"}, False, []) == (sc, held)
    g = {"ok": False, "failed": held}; assert SH._gate_mend(sc, {}, {}, g, "SHFELTM", "D", "", [], "", {"premise": "x"}, False)[3] is g
    assert SHH.before_spend(sc, "D", "SHFELTM", [], {}) is sc      # its first line is no text apart from its picture: never scored, never rewritten alone


@pytest.mark.parametrize("name, do, word", [
    ("a camera longer than its clip", lambda sc: [s.update(cam="2a") for s in sc["shots"] if s["rung"] == 2], "2a"),
    ("a sentence that runs into the next rung", lambda sc: sc["shots"][7].update(say="your leg leaves behind"), "rung 2 ends inside a sentence")])
def test_what_one_clip_and_one_rung_can_carry_is_counted(name, do, word): assert word in _misses(do=[do]), _misses(do=[do])
