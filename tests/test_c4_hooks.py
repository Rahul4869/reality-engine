"""THE WORDS OF A SHORT (the desk's writing ruling, 22 Dec 2026, points 3 and 4 of its list): the stronger first line wins over the rota of openings, the
first sentence never tells the ending, three scripts take three openings, and a Short's row says the opening it really had. Advice in the brief or a
choice between lines already written: nothing here holds a Short, and no call or round of the writer is added. Fake mode."""
import json
import pytest
from tests.test_b3_variety import made, sc
from whatifs import fakes as FK, formats as FMT, models as M, room2 as R2, shorthook as SHH, shorts2 as SH
from whatifs.org import shortseat as SEAT

STORM = {"premise": "What if a storm moved in?", "origin": "bench"}
OWN, IF, WHEN = "One storm now fills your house.", "If storms visit, your house bends.", "When storms visit, your house bends."


@pytest.fixture(autouse=True)
def _no_slate(monkeypatch, tmp_path):
    (tmp_path / "slate.json").write_text("[]", encoding="utf-8"); monkeypatch.setattr(SH, "SLATE_PATH", str(tmp_path / "slate.json"))


def script(line=OWN, stake="home"):
    """The offline writer's form-D script (clean in the viewer's seat) with this first line and stake."""
    s = json.loads(FK.fake_reply("short_script", "PREMISE: What if a storm moved in?\nSHORT FORMAT: D\n")); s["beats"][0].update(line=line, stake=stake); return s


def two_before():
    """The last two Shorts, newest first: one opened with If, the one before it with When - both kinds rest."""
    a = made("SV1", sc("When x, y.", "life", ("1 minute", "9 minutes"), "One quiet road.")); return [made("SV2", sc("If x, y.", "body", ("1 step", "9 steps"), "One quiet roof."), n=1), a]


def names(s, hist): return [i.split(":", 1)[0] for i in SEAT.script_issues(s, "D", hist)]


@pytest.fixture
def desk(monkeypatch):
    """shorts2.write with every model call counted: `outs` = the three scripts that come back, `pick(items, stage)` = the blind jury, `line` = the
    challenger's first line (None = not drawn). d["rounds"] = the prompts of the writer's fix rounds."""
    d = {"outs": [script()] * 3, "pick": lambda items, stage: 0, "line": None, "rounds": [], "jury": [], "jobs": [], "calls": [], "notes": {}}
    def ask_many(jobs, **k): d["jobs"] += jobs; d["calls"] += [j["role"] for j in jobs]; return [json.loads(json.dumps(o)) for o in d["outs"][:len(jobs)]]
    def ask(role, system, prompt, **k):
        d["calls"].append(role)
        if role == "short_writer": d["rounds"].append((system, prompt)); return json.loads(json.dumps(d.get("fix") or d["last"]))
        return {"line": d["line"]}
    def jury(items, rubric, ctx, ep, stage, **k):
        d["jury"].append((stage, list(items))); w = d["pick"](items, stage)
        if stage == "short": d["last"] = next(o for o in d["outs"] if "\n".join(FMT.short_lines(o)) == items[w])
        return w, {"notes": {w: list(d["notes"].get(stage, []))}}
    monkeypatch.setattr(M, "ask_many", ask_many); monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(R2, "jury", jury)
    monkeypatch.setattr(M, "challenger", lambda card, key, now=None: d["line"] is not None)
    return d


# ------------------------------------------------------------------ fault 1b: the stronger first line wins over the rota
def test_a_better_first_line_is_never_refused_for_its_kind(setting, monkeypatch, desk):
    hist = two_before(); own = script(); assert names(own, hist) == [] and names(script(IF), hist) == ["SAME OPENING AGAIN"]
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); setting("SHORT_HOOK_TRIES", "1")
    monkeypatch.setattr(SHH, "score", lambda s, ep: {OWN: 5.0}.get(SHH._first(s), 6.5)); new = [IF]
    monkeypatch.setattr(SHH, "rewrite", lambda s, ep, fmt, was: new[0])
    assert SHH._first(SHH.before_spend(own, "D", "SV3", hist, {})) == IF                                  # the hook lab's rewrite, scored higher
    desk.update(line=IF, pick=lambda items, stage: 1)
    assert SH._first_line_contest(own, "D", hist, STORM, "SV3")["beats"][0]["line"] == IF                 # the challenger's line, the jury's pick
    new[0] = desk["line"] = "Welcome back, a storm fills your house."                                     # a line with a fault of its own is refused as before
    assert "THE HOOK" in names(script(new[0]), hist)
    assert SHH._first(SHH.before_spend(own, "D", "SV3", hist, {})) == OWN and SH._first_line_contest(own, "D", hist, STORM, "SV3")["beats"][0]["line"] == OWN


def test_the_three_together_is_the_rotas_word_too(desk):
    """Opening + stake + count of an earlier Short: a line that only changes the KIND can bring the three together - never a reason to refuse it."""
    hist = [made(f"SV{i}", sc(l, k, c, f"The end number {w} is near."), n=i) for i, (l, k, c, w) in enumerate((("If x, y.", "home", ("Day 1", "Day 2"), "one"), ("Your x is y.", "life", ("1 step",), "two"), ("When x, y.", "body", ("1 minute",), "three")))][::-1]
    assert names(script(), hist) == [] and names(script(IF), hist) == ["SAME THREE AGAIN"]
    desk.update(line=IF, pick=lambda items, stage: 1); assert SH._first_line_contest(script(), "D", hist, STORM, "SV9")["beats"][0]["line"] == IF


def test_the_line_that_won_is_not_sent_back_for_its_kind(desk):
    """The value followed: a line the contest chose is not handed to the writer's rounds as SAME OPENING AGAIN (that would undo it, and pay for it)."""
    hist = two_before(); desk.update(line=IF, pick=lambda items, stage: 1 if stage == "short_line" else 0)
    out = SH.write(STORM, "D", "number", "SV3", hist)
    assert out["beats"][0]["line"] == IF and desk["rounds"] == [], [p[-400:] for _s, p in desk["rounds"]]


def test_a_script_whose_only_fault_is_its_kind_reaches_the_jury(desk):
    hist = two_before(); desk["outs"] = [script(), script(WHEN), script("One storm hangs in your house.")]
    desk["pick"] = lambda items, stage: next((i for i, t in enumerate(items) if t.startswith(WHEN)), 0)
    out = SH.write(STORM, "D", "number", "SV3", hist)
    assert len(desk["jury"][0][1]) == 3 and out["beats"][0]["line"] == WHEN and desk["rounds"] == []
    desk["outs"][1] = script("Welcome back, a storm fills your house."); desk["jury"].clear(); SH.write(STORM, "D", "number", "SV3", hist)
    assert len(desk["jury"][0][1]) == 2                                                                  # a script with a fault of its own stays out while clean ones stand


# ------------------------------------------------------------------ section 6: the ending is told by the last scene alone
ENDS_EARLY = ("how it ends for you", "The first sentence says this ending", "the end scene 1's sentence names")


def test_first_sentence_never_tells_the_ending():
    """Red until 22 Dec: the brief ordered the first sentence to say "how it ends for you" - told in second 2, a viewer has no reason to stay."""
    b = FMT.short_brief("D", "when", [], outcome="survives")
    slate = FMT.short_brief("D", "when", [], outcome="survives", fixed={k: "x" for k in SH.SLATE_TEXT})
    for t in (b, slate):
        assert not [w for w in ENDS_EARLY if w in t]
        assert "says the condition AND its answer" in t and "the one true thing about it that nobody would guess" in t and "never how it ends" in t
    assert "you survive it. Only the ending scene tells this; the first sentence never does." in b             # the outcome the code picked, and where it is told
    assert "only the ending scene tells how it ends" in slate                                              # the slate's own first sentence stays; the end is still the last scene's
    ask = next(i for i in FMT.variety_issues(script("Would your house bend?"), "D", []) if i.startswith("THE FIRST SENTENCE IS A QUESTION"))
    assert not [w for w in ENDS_EARLY if w in ask] and "statement" in ask and "nobody would guess" in ask      # nor does the fix round ask it back


def at(n, second):
    """A form-D script of `n` scenes whose second surprise is scene `second` (counted from 1)."""
    return {"title": "What if your roof hummed?", "beats": [{"role": "count", "line": "It hums.", **({"surprise": 1} if i == 3 else {"surprise": 2} if i == second else {})} for i in range(1, n + 1)]}


def test_surprise_2_in_the_last_quarter():
    """The brief says it, and code reads it: scene 10 of 12 begins the last quarter, scene 16 of 20. Advice in words, for form D alone."""
    d = FMT.SHORT_BRIEF["D"]; assert 'mark the first with "surprise": 1 and the later one with "surprise": 2' in d and "the second one in the last quarter of the scenes" in d
    for n, ok, early in ((12, 10, 9), (13, 11, 10), (16, 13, 12), (20, 16, 15)):
        assert FMT.free_advice(at(n, ok), "D") == [], (n, ok)
        said = FMT.free_advice(at(n, early), "D"); assert len(said) == 1 and said[0].startswith("THE SECOND SURPRISE COMES EARLY") and f"scene {early} of {n}" in said[0]
    assert FMT.free_advice(at(12, 0), "D") == [] and FMT.free_advice(at(12, 6), "A") == [] and FMT.free_advice({}, "D") == [] and FMT.free_advice(None, "D") == []      # none marked, another form, no script


def surprised(second):
    """The offline writer's script with its second surprise on the scene `second` from the end."""
    s = script(); n = len(s["beats"])
    for i, b in enumerate(s["beats"]): b.pop("surprise", None); b.update({4: {"surprise": 1}, n - second: {"surprise": 2}}.get(i, {}))
    return s


def test_the_advice_is_never_a_gate_and_never_a_round(desk):
    """An early second surprise is no measured problem: the seat does not name it, so it holds nothing, costs no line its place and starts no round. It rides
    on the round that a measured problem or the judges' note is paying for anyway."""
    s = surprised(6); assert FMT.free_advice(s, "D") and names(s, []) == []
    desk["outs"] = [s] * 3; out = SH.write(STORM, "D", "number", "SV3", [])
    assert desk["rounds"] == [] and out["_write"]["left"] == 0 and desk["calls"].count("short_writer") == 3
    desk["notes"] = {"short": ["the middle sags"]}; SH.write(STORM, "D", "number", "SV3", [])
    assert len(desk["rounds"]) == 1; p = desk["rounds"][0][1]                                             # the judges' note pays for ONE round, as before
    assert p.index("the middle sags") < p.index("THE SECOND SURPRISE COMES EARLY") < p.index("\nThe Short:\n") and "ADVICE" in p
    desk["rounds"].clear(); desk["outs"] = [surprised(2)] * 3; SH.write(STORM, "D", "number", "SV3", [])
    assert len(desk["rounds"]) == 1 and "ADVICE" not in desk["rounds"][0][1]                              # nothing to advise: the round's words as before
