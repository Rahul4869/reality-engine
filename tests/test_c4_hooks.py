"""THE WORDS OF A SHORT (the desk's writing ruling, 22 Dec 2026, points 3 and 4 of its list): the stronger first line wins over the rota of openings, the
first sentence never tells the ending, three scripts take three openings, and a Short's row says the opening it really had. Advice in the brief or a
choice between lines already written: nothing here holds a Short, and no call or round of the writer is added. Fake mode."""
import json
import pytest
from tests.test_b3_variety import NOW, made, sc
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
        if stage == "short": d["last"] = next((o for o in d["outs"] if "\n".join(FMT.short_lines(o)) == items[w]), d["outs"][0])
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
    return {"title": "What if your roof hummed?", "beats": [{"role": "count", "line": "Your roof hums.", **({"surprise": 1} if i == 3 else {"surprise": 2} if i == second else {})} for i in range(1, n + 1)]}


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


# ------------------------------------------------------------------ point 3: four openings, a script each, and the row says what was said
FOUR = ("if_flip", "if_command", "when", "number")
LINES = {"if_flip": IF, "if_command": "If storms visit, lock your door.", "when": WHEN, "number": OWN}


def test_d_has_four_openings(monkeypatch):
    """"This ..." is out: it rests on two hits of half a million views, and with four kinds the two with If take half the turns. An old row's is still read."""
    assert FMT.short_hooks("D") == FOUR and "this_here" not in FMT.SHORT_OPENINGS and all(FMT.SHORT_OPENINGS[k] for k in FOUR)
    assert FMT.opening_of("This moon lets you fly.") == "this_here" and "HOOK ARCHETYPE (for the first sentence): if_flip - " in FMT.short_brief("D", "this_here")
    hist = []
    for i in range(8):                                                                                    # the offline writer follows: no This, never the kind before
        s = json.loads(FK.fake_reply("short_script", "PREMISE: What if a storm moved in?\nSHORT FORMAT: D\n" + (f"EARLIER SHORTS (format: opener): D: {hist[-1]}\n" if hist else ""))); hist.append(s["beats"][0]["line"])
    kinds = [FMT.opening_of(l) for l in hist]; assert "this_here" not in kinds and all(a != b for a, b in zip(kinds, kinds[1:])), hist


def asked(p): return next((l for l in p.splitlines() if l.startswith("YOUR OPENING")), "")


def test_three_variants_three_openings(desk):
    """Each of the three scripts is asked for its own kind of opening: the drawn one, then the form's others, the one unused longest first - a kind that
    rests may be asked too (the ruling: the jury picks the best opening, not the rota). The system prompt stays one for all, so it is still cached."""
    hist = two_before(); SH.write(STORM, "D", "number", "SV3", hist); jobs = desk["jobs"]
    assert len(jobs) == 3 and len({j["system"] for j in jobs}) == 1 and "HOOK ARCHETYPE (for the first sentence): number - " in jobs[0]["system"]
    said = [asked(j["prompt"]) for j in jobs]
    assert said[0] == "" and f"if_command - {FMT.SHORT_OPENINGS['if_command']}" in said[1] and f"when - {FMT.SHORT_OPENINGS['when']}" in said[2], said      # when: three Shorts ago ... the newest (if_flip) comes last
    assert all(j["prompt"].splitlines()[-1].startswith(f"Variant {k} of 3") for k, j in enumerate(jobs, 1))
    desk["jobs"].clear(); desk["outs"] = [json.loads(FK.fake_reply("short_script", "PREMISE: What if your shadow left?\nSHORT FORMAT: A\n"))] * 3
    SH.write({"premise": "What if your shadow left?", "origin": "bench"}, "A", "you_pov", "SV4", []); assert len(desk["jobs"]) == 3
    assert not [j for j in desk["jobs"] if asked(j["prompt"])]                                             # another form: its prompts as before


def test_no_variant_and_no_lint_for_a_slate_short(desk):
    row = {"id": "L1", "premise": "What if a storm moved in?", "title": "What if a storm moved into your house?", "first_sentence": "This storm moved in. Run now.", "first_picture": "p", "count_from": "", "count_to": ""}
    topic = {"premise": row["premise"], "origin": "slate", "slate_id": "L1", **{k: row[k] for k in SH.SLATE_TEXT}}; desk["notes"] = {"short": ["the middle sags"]}
    out = SH.write(topic, "D", "this_here", "SV3", two_before())
    assert out["beats"][0]["line"] == row["first_sentence"] and not [j for j in desk["jobs"] if asked(j["prompt"])]
    assert FMT.hook_lint(out) and len(desk["rounds"]) >= 1 and not [p for _s, p in desk["rounds"] if asked(p) or "ADVICE" in p]      # the judged words are never talked about


def test_the_openings_that_were_asked_cost_no_round_and_the_winner_keeps_its_own(desk):
    """The kind the code itself asked a script for is never sent back as SAME OPENING AGAIN, even when that script is the only clean one; and the round the
    judges' note pays for carries the WINNER's kind, so the rewrite is not pushed back to the drawn one (the ear and gate rewrites read the same brief)."""
    hist = two_before(); bad = lambda: script("Welcome back, a storm fills your house.")
    desk["outs"] = [bad(), bad(), script(WHEN)]; out = SH.write(STORM, "D", "number", "SV3", hist)
    assert out["beats"][0]["line"] == WHEN and desk["rounds"] == [] and out["_write"]["left"] == 0
    desk["outs"] = [bad(), script(WHEN), bad()]; SH.write(STORM, "D", "number", "SV3", hist)                 # When was not asked of script 2: the repeat is told, as before
    assert "SAME OPENING AGAIN" in desk["rounds"][0][1] and asked(desk["rounds"][0][1]) == ""
    desk["rounds"].clear(); desk["outs"] = [script(LINES[k]) for k in ("number", "if_command", "when")]
    desk.update(pick=lambda items, stage: next(i for i, t in enumerate(items) if t.startswith(WHEN)), notes={"short": ["the middle sags"]})
    n = len(desk["calls"]); SH.write(STORM, "D", "number", "SV3", hist); p = desk["rounds"][0][1]
    assert desk["calls"][n:] == ["short_writer"] * 4 and "when - " in asked(p) and "SAME OPENING" not in p     # three scripts and one round: the calls of before
    assert asked(SH._brief_of("SV3", "D", "number", STORM)[1]) == asked(p)


def test_a_line_that_won_keeps_its_kind_in_the_next_round(desk):
    hist = two_before(); desk.update(line=IF, pick=lambda items, stage: 1 if stage == "short_line" else 0, notes={"short": ["the middle sags"]})
    SH.write(STORM, "D", "number", "SV3", hist); assert "if_flip - " in asked(desk["rounds"][0][1])


# ------------------------------------------------------------------ point 4: two rules, advice only
def test_lint_names_two_sentences_and_no_you():
    """The shapes the ruling gives for his three rejected lines (their own words are on his machine, not here): more than one sentence, nobody spoken to."""
    name = lambda l: [i.split(":", 1)[0] for i in FMT.hook_lint(script(l))]
    assert name("If the sea leaves your beach, wait. It comes back.") == ["SCENE 1 IS MORE THAN ONE SENTENCE"]
    assert name("The storm eats the whole street.") == ["SCENE 1 SPEAKS TO NOBODY"]
    assert name("The storm is here. It eats the street.") == ["SCENE 1 IS MORE THAN ONE SENTENCE", "SCENE 1 SPEAKS TO NOBODY"]
    assert FMT.hook_lint({}) == FMT.hook_lint(None) == FMT.hook_lint(script("")) == []


def test_lint_passes_the_kept_hooks():
    for l in ("For one second Earth stops, and you don't.", "When the Sun goes out, you won't notice.", "If the sky flashes, don't go to your window.", "If gravity quit, you'd float.", *LINES.values()):
        assert FMT.hook_lint(script(l)) == [], l


def test_the_lint_is_advice_and_starts_no_round(desk):
    two = script("If storms visit, your house bends. Run."); assert FMT.hook_lint(two) and names(two, []) == [] and FMT.free_advice(two, "D")
    desk["outs"] = [two] * 3; SH.write(STORM, "D", "number", "SV3", []); assert desk["rounds"] == []
    desk["notes"] = {"short": ["the middle sags"]}; SH.write(STORM, "D", "number", "SV3", [])
    assert len(desk["rounds"]) == 1 and "SCENE 1 IS MORE THAN ONE SENTENCE" in desk["rounds"][0][1].split("ADVICE")[1]


# ------------------------------------------------------------------ fault 1c: the rule optimizer
def test_the_optimizers_gates_never_refuse_a_rule_text_for_advice():
    """learning._opt_duel refuses a whole rule text on ONE name from shorts2.opt_gates, after its paid drafts and before the judge. What is advice for a
    writer's round (NO STAKE, SAME ...) is no gate of a draft; a real fault still is."""
    two_before(); draft = dict(script(WHEN, stake=""), _fmt="D", _premise="What if a storm moved in?")
    assert {"NO STAKE", "SAME OPENING AGAIN"} <= set(names(draft, SH.history())) and SH.opt_gates(draft) == []
    assert SH.opt_gates(dict(script("Welcome back, a storm fills your house.", stake=""), _fmt="D", _premise="p")) == ["THE HOOK"]
    assert SH.opt_gates(dict(draft, beats=draft["beats"][:3])) != []                                        # the wrong shape, as before


# ------------------------------------------------------------------ point 2: the row and the brain learn the opening that was SAID
def test_brain_learns_the_opening_said(monkeypatch, setting, tmp_path):
    """shorts2.run asked for a number; the script that won opens with If, and the ear's rewrite of it with When. The row, the brain's tag and its forecast say
    what the made Short says - else the learning core credits the kind it drew with another kind's views."""
    from whatifs import brain as BR, core, launch as LA, notify as NT, publish as PUB
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    from tests.test_s1d_look import calibrated, _png
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "lock_state", lambda: "off")
    setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); calibrated("D"); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "D")
    monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: dict(STORM)); monkeypatch.setattr(SH, "hook_for", lambda *a, **k: {"level": "number", "holdout": False})
    told, many = [], M.ask_many
    def first(s, line): s = json.loads(json.dumps(s)); s["beats"][0]["line"] = line; return s
    monkeypatch.setattr(M, "ask_many", lambda jobs, **k: [first(o, IF) if j.get("fake_key") == "short_script" else o for j, o in zip(jobs, many(jobs, **k))])
    monkeypatch.setattr(SH, "_ear", lambda sc, v, pl, g, *a: (first(sc, WHEN), v, pl, g))
    monkeypatch.setattr(BR, "tag", lambda ep, fmt, **k: told.append(("tag", k["hook"]))); monkeypatch.setattr(BR, "forecast", lambda ep, fmt, hook=None: told.append(("forecast", hook)))
    r = SH.run(force=True, publish=False, now=NOW, episode_id="SHSAID"); assert r.get("ok"), r
    row = [x for x in core.store().rows("Specials") if x["id"] == "SHSAID"][-1]
    assert row["script"].startswith(WHEN) and row["hook"] == "when" and told == [("tag", "when"), ("forecast", "when")], (row["hook"], told)
