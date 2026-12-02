"""v12 F301-b: the judges of the compilation's new words stand before the voice. No keys, no network.
The rule of every plant here: `spinoff._counted` reads the thread's last REAL call (`models.last_call()`); a test plants the reply (`fakes.fake_reply`), wraps the real function,
or plants `models.last_call` itself - it never plants `M.ask` whole."""
import contextlib, json
import pytest
from whatifs import core, spinoff as SPO, contract as CON, costguard as CG, governor as G, models as M, room2 as R2, fakes as FK
from tests import test_v12_f301 as F1

OK_WORDS = {"repeat": [], "facts": [], "floor": [], "looks": 4}

def _cases(n):
    return [{"title": f"Case {i}", "premise": f"What if {i}?"} for i in range(n)], [f"the film says case {i} took a long time and nobody knew why it was so big and so slow today" for i in range(n)]

def _w(tag, k): return " ".join(f"{tag}{chr(97 + j % 26)}" for j in range(k))

def _plan(tag, n=4):
    return {"question": "Why do these cases matter?", "open": _w(tag + "o", 60), "before": [_w(tag + "b", 40)] * n, "after": [_w(tag + "a", 40)] * n, "end": _w(tag + "e", 50)}

# ------------------------------------------------------------------ B1: the two stand-ins (steps 3)
def test_the_recap_is_the_cases_own_words_and_the_frame_names_every_title():
    for n in (4, 5, 6):
        cases, texts = _cases(n); words = SPO.word_plan(n)
        rec, fra = SPO.recap_plan(cases, texts, words), SPO.frame_plan(cases)
        for i in range(n):
            head = texts[i].split()[:words["before"]]
            assert rec["before"][i] and rec["before"][i].split() == head and len(rec["before"][i].split()) <= words["before"], (n, i)
            assert cases[i]["title"] in fra["before"][i] and cases[i]["title"] in fra["after"][i]
        plan = SPO.write_month(cases, texts, words, "CMB1")
        for p in (plan, rec, fra): assert len(SPO.as_text(p).split("\n")) == 2 * n + 3, (n, len(SPO.as_text(p).split("\n")))
        assert not SPO.as_text(plan).startswith(SPO.RECAP_Q) and not SPO.as_text(plan).startswith(SPO.FRAME_Q)
        assert SPO.as_text(rec).startswith(SPO.RECAP_Q) and SPO.as_text(fra).startswith(SPO.FRAME_Q)

# ------------------------------------------------------------------ B2: this month's words against every uploaded compilation (step 4)
def test_words_repeat_names_an_uploaded_compilation_with_the_same_words_and_only_that():
    plan, other = _plan("p"), _plan("q")
    st = core.store()
    base = {"ts": "2026-11-04T10:00:00Z", "id": "CMold", "kind": SPO.COMP_KIND, "script": SPO.as_text(plan), "status": "POSTED"}
    st.append("Specials", [dict(base, yt_id="")])                                                                              # the same text on a row with no yt_id
    st.append("Specials", [dict(base, id="CSold", kind="casefiles", yt_id="yx")])                                                # the same text on a "casefiles" row
    assert SPO.words_repeat(plan) == []
    st.append("Specials", [dict(base, yt_id="ytold")])                                                                            # the same text, uploaded
    why = SPO.words_repeat(plan)
    assert len(why) == 1 and "CMold" in why[0] and "100%" in why[0], why
    assert SPO.words_repeat(other) == []                                                                                          # another text

# ------------------------------------------------------------------ B3: the fact check on the new words (step 5)
def _plant_reply(monkeypatch, reply):
    def fake(key, prompt):
        if isinstance(reply, Exception): raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)
    monkeypatch.setattr(FK, "fake_reply", fake)

@contextlib.contextmanager
def _patched():
    """A patch undone at the end of its block, as `monkeypatch.context()` did: the proof's serial runner (`shim/minitest.py`) gives `monkeypatch`
    no `context` (tests/test_v12_floor.py), so a fresh pytest.MonkeyPatch is undone by hand - never `monkeypatch.undo()`, which would also undo the
    patches of the test's own fixtures."""
    mp = pytest.MonkeyPatch()
    try: yield mp
    finally: mp.undo()

def test_words_facts_refuses_a_claim_judged_wrong_an_unreachable_checker_and_a_cheap_answer():
    cases, texts = _cases(4); plan = _plan("f")
    assert SPO.words_facts(plan, cases, texts, "CMB3") == []                                                                      # the offline reply: one "weak" issue - nothing wrong; M.last_call() is gemini:gem_pro
    call = M.last_call(); assert (call["provider"], call["role"]) == ("gemini", "gem_pro")
    with _patched() as mp:
        _plant_reply(mp, {"checked": 1, "issues": [{"claim": "the sky is green", "severity": "WRONG", "problem": "x"}, {"claim": "fine", "severity": "weak"}, "junk"]})
        assert SPO.words_facts(plan, cases, texts, "CMB3") == ["judged wrong: the sky is green"]
    with _patched() as mp:
        _plant_reply(mp, RuntimeError("the checker is down"))
        r = SPO.words_facts(plan, cases, texts, "CMB3"); assert len(r) == 1 and r[0].startswith("the fact check could not be asked (") and "the checker is down" in r[0]
    for bad in ({"checked": 1, "issues": "none"}, [{"claim": "x", "severity": "wrong"}]):
        with _patched() as mp:
            _plant_reply(mp, bad)
            assert SPO.words_facts(plan, cases, texts, "CMB3") == ["the fact check gave no list of issues"], bad
    with _patched() as mp:
        mp.setattr(M, "last_call", lambda: {"provider": "gemini", "role": "gem_flash"})                                            # a cheap model answered
        r = SPO.words_facts(plan, cases, texts, "CMB3"); assert len(r) == 1 and r[0] == "the fact check was answered by gemini:gem_flash - not counted", r

# ------------------------------------------------------------------ B4: the words floor, offline (step 6)
def test_words_floor_offline_counts_four_looks_each_second_look_reversed_and_the_new_words_first(monkeypatch):
    cases, texts = _cases(4); words = SPO.word_plan(4); plan = SPO.write_month(cases, texts, words, "CMB4")
    seen = []; real = R2._jury_ask
    def spy(role, rubric, items, ctx, ep, **k): seen.append((role, list(items), dict(k))); return real(role, rubric, items, ctx, ep, **k)
    monkeypatch.setattr(R2, "_jury_ask", spy)
    probs, looks = SPO.words_floor(plan, cases, texts, words, "CMB4")
    assert (probs, looks) == ([], 4)
    rows = [r for r in core.store().rows("Jury_Log") if r["stage"] == "compilation"]
    assert len(rows) == 4 and {r["judge"] for r in rows} == {"gemini", "claude"} and all(json.loads(r["ranking"])[0] == 0 and sorted(json.loads(r["ranking"])) == [0, 1, 2] for r in rows)
    assert [int(r["order"]) for r in rows] == [0, 1, 0, 1] and all(r["episode_id"] == "CMB4" and int(r["n"]) == 3 for r in rows)
    assert [s[0] for s in seen] == ["jury", "jury", "jury_claude", "jury_claude"] and all(s[2] == {"fake_key": "words_floor", "strict": True} for s in seen)      # FX-D (SILENTFAIL_MG_D 4): strict - an answer naming no letter is no look
    assert seen[1][1] == seen[0][1][::-1] and seen[3][1] == seen[2][1][::-1] and seen[0][1] == seen[2][1]
    assert sorted(seen[0][1]) == sorted([SPO.as_text(plan), SPO.as_text(SPO.recap_plan(cases, texts, words)), SPO.as_text(SPO.frame_plan(cases))])

# ------------------------------------------------------------------ B5: a judge that ranks by place alone is refused (step 6)
def test_a_position_judge_is_refused_for_three_different_ids(monkeypatch):
    cases, texts = _cases(4); words = SPO.word_plan(4); plan = SPO.write_month(cases, texts, words, "CMB5")
    real = R2._jury_ask
    monkeypatch.setattr(R2, "_jury_ask", lambda *a, **k: real(*a))                                                               # the keyword dropped: the STOCK offline jury ranks the reverse of the order shown
    for ep in ("CMB5a", "CMB5b", "CMB5c"):
        probs, looks = SPO.words_floor(plan, cases, texts, words, ep)
        assert looks == 4 and any("read better than the new words" in p for p in probs), (ep, probs, looks)                       # every look is still a real, counted offline call

# ------------------------------------------------------------------ B6: a look that is not counted is a refusal (step 6)
def test_a_look_that_raised_or_was_answered_by_the_wrong_model_is_not_counted():
    cases, texts = _cases(4); words = SPO.word_plan(4); plan = SPO.write_month(cases, texts, words, "CMB6")
    real = R2._jury_ask; n = []
    def one_raises(*a, **k):
        n.append(1)
        if len(n) == 2: raise RuntimeError("the judge was not reached")
        return real(*a, **k)
    with _patched() as mp:
        mp.setattr(R2, "_jury_ask", one_raises)
        probs, looks = SPO.words_floor(plan, cases, texts, words, "CMB6")
    assert looks == 3 and len(probs) == 1 and "look 1: no answer (" in probs[0] and "the judge was not reached" in probs[0], (probs, looks)
    with _patched() as mp:
        mp.setattr(M, "last_call", lambda: {"provider": "claude", "role": "sonnet"})                                                # Sonnet answered on the Gemini seat
        probs, looks = SPO.words_floor(plan, cases, texts, words, "CMB6")
    assert looks == 2 and len(probs) == 2 and all(p.startswith("gemini look ") and p.endswith("answered by claude:sonnet - not counted") for p in probs), probs
    with _patched() as mp:
        mp.setattr(M, "last_call", lambda: {"provider": "gemini", "role": "gem_flash"})                                             # a cheap model answered on both seats
        probs, looks = SPO.words_floor(plan, cases, texts, words, "CMB6")
    assert looks == 0 and len(probs) == 4 and all("answered by gemini:gem_flash - not counted" in p for p in probs), probs

# ------------------------------------------------------------------ B7, B8, B11: the judges inside compile_month (step 7)
def _plan_spy(monkeypatch):
    box, real = [], SPO.write_month
    monkeypatch.setattr(SPO, "write_month", lambda *a, **k: box.append(real(*a, **k)) or box[-1])
    return box

def _no_voice(monkeypatch):
    monkeypatch.setattr(SPO, "_say", lambda *a, **k: pytest.fail("a voice was bought for words the judges refused"))
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a refused film was uploaded"))

def test_words_the_judges_refuse_buy_no_voice_and_are_kept_in_a_held_row(setting, monkeypatch, tmp_path):
    from tests import paid_calls
    F1._wire(monkeypatch, tmp_path, setting); box = _plan_spy(monkeypatch); _no_voice(monkeypatch)
    monkeypatch.setattr(SPO, "words_floor", lambda *a, **k: (["planted"], 4))
    c = paid_calls.watch(monkeypatch)
    r = SPO.compile_month()
    assert r["ok"] is False and r["why"] == "the judges refused the new words" and r["words"]["floor"] == ["planted"] and r["words"]["repeat"] == [] and r["words"]["facts"] == []
    rows = [x for x in core.store().rows("Specials") if x["kind"] == SPO.COMP_KIND]
    assert len(rows) == 1 and rows[0]["status"] == "HELD" and "planted" in rows[0]["premise"] and rows[0]["script"] == SPO.as_text(box[0]) and rows[0]["yt_id"] == ""
    assert c["voice_job"] == 0 and c["text:punchup"] == 1 and c["text:research"] == 1

def test_a_film_whose_words_were_judged_is_posted_with_its_words_and_four_counted_looks(setting, monkeypatch, tmp_path):
    F1._wire(monkeypatch, tmp_path, setting); box = _plan_spy(monkeypatch)
    r = SPO.compile_month()
    assert r["ok"] and r["status"] == "POSTED", r
    row = [x for x in core.store().rows("Specials") if x["kind"] == SPO.COMP_KIND][-1]
    assert row["status"] == "POSTED" and row["script"] == SPO.as_text(box[0])
    assert len([x for x in core.store().rows("Jury_Log") if x["stage"] == "compilation"]) == 4
    assert [x["feature"] for x in core.store().rows("Feature_Ledger") if x["stage"] == "compilation" and x["status"] == "PASS"] == ["compilation_new", "compilation_shape", "compilation_words"]

def test_the_words_check_fails_without_a_record_or_with_three_looks_and_passes_on_the_good_one(setting):
    setting("COMPILATION_MIN_S", "800")
    ctx = {"parts": F1._parts(), "file_s": 880.0}
    good = CON.run("compilation", dict(ctx, words=OK_WORDS), "EPX", write=False); assert good["ok"] and good["rows"][-1]["feature"] == "compilation_words" and good["rows"][-1]["status"] == "PASS"
    for words, text in ((None, "never judged"), (dict(OK_WORDS, looks=3), "3 of 4 looks counted"), (dict(OK_WORDS, floor=["gemini look 0: the recap read better than the new words"]), "the recap read better"),
                        (dict(OK_WORDS, facts=["judged wrong: x"]), "judged wrong"), (dict(OK_WORDS, repeat=["the words are 90% the same as CMold's"]), "same as CMold")):
        bad = CON.run("compilation", dict(ctx, **({} if words is None else {"words": words})), "EPX", write=False)
        assert not bad["ok"] and [f for f, _ in bad["failed"]] == ["compilation_words"] and text in bad["failed"][0][1], (words, bad["failed"])

def test_a_repeat_stops_the_film_before_the_fact_check_and_before_every_look(setting, monkeypatch, tmp_path):
    from tests import paid_calls
    F1._wire(monkeypatch, tmp_path, setting); _no_voice(monkeypatch)
    monkeypatch.setattr(SPO, "words_repeat", lambda plan: ["the words are 100% the same as CMold's"])
    c = paid_calls.watch(monkeypatch)
    r = SPO.compile_month()
    assert r["ok"] is False and r["words"] == {"repeat": ["the words are 100% the same as CMold's"], "facts": [], "floor": [], "looks": 0}
    row = [x for x in core.store().rows("Specials") if x["kind"] == SPO.COMP_KIND][-1]; assert row["status"] == "HELD" and "CMold" in row["premise"]
    assert c["text:research"] == 0 and c["text:jury"] == 0 and c["text:jury_claude"] == 0 and c["voice_job"] == 0 and c["text:punchup"] == 1

# ------------------------------------------------------------------ B9: the judges are a line of the cost model, counted before any paid call (step 8)
class _Stop(Exception): pass

def test_the_judges_line_matches_the_calls_one_month_makes_and_a_no_from_the_money_door_calls_none(setting, monkeypatch, tmp_path):
    from tests import paid_calls
    F1._wire(monkeypatch, tmp_path, setting)
    n = len(SPO.month_cases()); assert n == 6; words = SPO.word_plan(n); secs = (words["open"] + words["end"] + n * (words["before"] + words["after"])) / core.S("COMPILATION_WPS", float)
    line = CG.lines("compilation", seconds=secs, cases=n)[2]
    assert line["key"] == "compilation_judge" and line["n"] == 1 and line["unit_inr"] == core.S("COMPILATION_JUDGE_EST_INR", float) == 20.0 and line["calls"] == {"text:research": 1, "text:jury": 2, "text:jury_claude": 2}
    assert CG.total(CG.lines("compilation", seconds=secs, cases=n)) == pytest.approx(sum(l["inr"] for l in CG.lines("compilation", seconds=secs, cases=n)))
    asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda e, kind="extra", ref=None: (asked.append(e) or (False, "no")))
    c = paid_calls.watch(monkeypatch)
    assert SPO.compile_month() == {"ok": False, "why": "no"} and dict(c) == {}                                                   # none of the three is called
    monkeypatch.setattr(G, "extras_allowed", lambda e, kind="extra", ref=None: (asked.append(e) or (True, "")))
    def stop(*a, **k): raise _Stop()
    monkeypatch.setattr(SPO, "_say", stop)                                                                                         # the judges ran before the first voice: stop there
    with pytest.raises(_Stop): SPO.compile_month()
    assert {k: v for k, v in c.items() if k in line["calls"]} == line["calls"] and c["text:punchup"] == 1 and c["voice_job"] == 0
    assert asked[1] == pytest.approx(CG.total(CG.lines("compilation", seconds=secs, cases=n)))                                    # the estimate asked of the money door holds the judges' line

# ------------------------------------------------------------------ B10: the shipped default (step 9)
def test_the_switch_ships_true_and_off_makes_nothing_due(setting, monkeypatch):
    for i in range(4): F1._case(i, views=100 * (i + 1))
    setting("UPLOAD_LOCK", "off")                                                                                                  # FX-D (CR_MG_D 2): the upload check proved the uploads open
    assert core.DEFAULTS["COMPILATION_ON"][0] == "TRUE" and core.DEFAULTS["COMPILATION_JUDGE_EST_INR"][0] == "20"
    assert SPO.due(F1.NOW) is True                                                                                                 # shipped Settings, everything else due
    setting("COMPILATION_ON", "FALSE"); assert SPO.due(F1.NOW) is False

# ------------------------------------------------------------------ FX-D: the independent readers' findings of group D (SILENTFAIL_MG_D, TESTGAP_MG_D)
def test_a_judge_answer_that_names_no_letter_is_no_look():
    """SILENTFAIL_MG_D 4: {"ranking": []} or letters in brackets judged nothing - padded into the order shown it would count as 'new words first'."""
    cases, texts = _cases(4); words = SPO.word_plan(4); plan = SPO.write_month(cases, texts, words, "CMB12")
    for bad in ({"ranking": [], "weakest_point": {}}, {"ranking": ["[A]", "Commentary B", "(C)"], "weakest_point": {}}):
        with _patched() as mp:
            _plant_reply(mp, bad)
            probs, looks = SPO.words_floor(plan, cases, texts, words, "CMB12")
        assert looks == 0 and len(probs) == 4 and all("no answer (the judge named no letter)" in p for p in probs), (bad, probs, looks)

def test_a_fact_check_refusal_buys_no_voice_and_asks_no_floor(setting, monkeypatch, tmp_path):
    """TESTGAP_MG_D LOW-5: DESIGN_F301b step 8 - a refused film costs the judges' calls and the writer's, never the voice; the floor is not asked of refused words."""
    F1._wire(monkeypatch, tmp_path, setting); _no_voice(monkeypatch)
    monkeypatch.setattr(SPO, "words_facts", lambda *a, **k: ["judged wrong: planted"])
    monkeypatch.setattr(SPO, "words_floor", lambda *a, **k: pytest.fail("the floor was asked of words the fact check refused"))
    r = SPO.compile_month()
    assert r["ok"] is False and r["why"] == "the judges refused the new words" and r["words"]["facts"] == ["judged wrong: planted"] and r["words"]["looks"] == 0, r
    rows = [x for x in core.store().rows("Specials") if x["kind"] == SPO.COMP_KIND]
    assert len(rows) == 1 and rows[0]["status"] == "HELD" and "judged wrong: planted" in rows[0]["premise"] and rows[0]["yt_id"] == ""

def test_the_fact_check_on_the_new_words_is_a_searched_call(monkeypatch):
    """TESTGAP_MG_D LOW-6: the claims of a PUBLIC film are checked with search, never from the model's memory alone."""
    cases, texts = _cases(4); plan = _plan("s"); seen = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda *a, **k: seen.append(k) or real(*a, **k))
    assert SPO.words_facts(plan, cases, texts, "CMB3s") == [] and len(seen) == 1 and seen[0].get("search") is True and seen[0].get("fake_key") == "factcheck", seen
