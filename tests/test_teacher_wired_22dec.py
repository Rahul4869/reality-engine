"""TEACHER T4 (22 Dec 2026): the recipe where it enters - the text the Short's writer is REALLY given (a whole fake Short through shorts2.run), both writers of a
first sentence, the Short's row, the beat sheet's record - and that TEACH_ON FALSE leaves every prompt byte for byte. No key, no network."""
import datetime as dt, json
import pytest
from whatifs import core, models as M, beat as BEAT, outlier_lab as OLB, observatory as OBS, shorthook as SHH, shorts2 as SH, teacher as T
from tests.test_qc_mend_15dec import MOON, T0, _a, _ep, _short, _specials
from tests.test_teacher_22dec import IDS, kept, teach


def _row(i, title, age, **kw):
    t = core.iso(T0 - dt.timedelta(days=age))
    return dict({"id": "SW" + i, "ts": t, "ring": "small", "channel": "@otherchannel", "channel_id": "UCother", "video_id": "vid" + i, "title": title, "length_s": 40, "age_d": age, "views": 50000, "usual": 1000,
                 "multiple": 8, "published": t, "purged": "", "mark": "", "sib_id": "sib" + i}, **kw)


@pytest.fixture
def filed(monkeypatch):
    """Two breakouts on the small channels' watch (one names our subject) and one technique card that fits the premise; the watcher's exam passed."""
    core.store().append("Small_Watch", [_row("A", "A moon of iron falls", 2), _row("B", "Mars is loud", 5)])
    core.store().append("Technique_Library", [{"ts": "2026-12-01", "video_id": "v1", "hook_device": "a moon falling toward the lens", "first_3s_visual": "x", "status": "active", "applies_when": "moon, sun | shorts"}])
    core.store().append("Craft_Notebook", [{"added": "2026-12-01", "note": "Open on the thing itself", "priority": "5", "active": "TRUE"}])
    monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); T._KEPT.clear(); yield; T._KEPT.clear()


def _run(monkeypatch, on, **kw):
    core.set_setting("TEACH_ON", on); spy = _short(monkeypatch, _a(), **kw); spy["r"] = SH.run(force=True, now=T0); return spy


# ------------------------------------------------------------------ the text the writer is really given
def test_the_writers_prompt_holds_the_recipe_before_the_company_and_no_technique_line(filed, monkeypatch):
    spy = _run(monkeypatch, "TRUE"); ps = spy["prompts"]["short_script"]; assert len(ps) == core.S("SHORTS_VARIANTS", int)
    for p in ps:
        a = p.index("RECIPE FROM 2 BREAKOUTS WATCHED WHOLE"); assert p.count("RECIPE FROM") == 1 and a < p.index("THE OWNER'S CRAFT NOTEBOOK"), p
        assert "A (near your subject): FRAME ONE: " in p and "B (another subject; form only): PICTURES: " in p and p.index("PREMISE: ") < a < p.index("Variant ")
        assert "TECHNIQUES THAT FIT THIS PREMISE" not in p and "a moon falling toward the lens" not in p
        assert not [w for w in ("vidA", "sibA", "of iron falls", "otherchannel", "UCother") if w in p.split("RECIPE FROM")[1].split("THE OWNER'S")[0]]
    assert spy["paid"] == ["still"] and _specials(_ep())[0]["teach"] == "2 hits, 1 near, sibling"          # the Short went on to its pictures


def test_every_rewrite_of_the_script_is_told_the_recipe_too(filed, monkeypatch):
    core.set_setting("TEACH_ON", "TRUE"); spy = _short(monkeypatch, _a(1), fixes=[_a()]); SH.run(force=True, now=T0)
    assert spy["prompts"]["short_fix"] and all("RECIPE FROM 2 BREAKOUTS" in p for p in spy["prompts"]["short_fix"])


def test_teach_on_false_leaves_every_prompt_byte_for_byte_and_watches_nothing(filed, monkeypatch):
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: pytest.fail("a film was watched")); monkeypatch.setattr(T, "pick", lambda *a, **k: pytest.fail("the teacher ran"))
    off = _run(monkeypatch, "FALSE"); assert teach() == [] and _specials(_ep())[0]["teach"] == "none: off" and not [l for l in off["log"] if "teacher" in l.lower() or "recipe" in l.lower()]
    assert "teacher" not in {r["step"] for r in core.store().rows("Setup_Status")}
    assert all("RECIPE" not in p and "TECHNIQUES THAT FIT THIS PREMISE" in p for p in off["prompts"]["short_script"])
    monkeypatch.undo()


def test_with_the_recipe_taken_out_and_the_technique_line_put_back_the_prompt_is_the_old_one(filed, monkeypatch):
    topic = {"premise": MOON, "origin": "bench"}; seen = []
    def many(jobs, workers=4): seen.append([(j["system"], j["prompt"]) for j in jobs]); return [_a() for _ in jobs]
    monkeypatch.setattr(M, "ask_many", many)
    SH.write(topic, "A", "question", "SHOFF", []); core.set_setting("TEACH_ON", "TRUE"); r = T.recipe(topic, "SHON", T0); SH.write(topic, "A", "question", "SHON", [])
    line = next(l for l in seen[0][0][1].split("\n") if l.startswith("TECHNIQUES THAT FIT"))
    for (s0, p0), (s1, p1) in zip(*seen): assert s0 == s1 and p1.count(r["text"] + "\n") == 1 and p1.replace(r["text"] + "\n", "") == p0.replace(line + "\n", "")


def test_the_two_other_writers_of_a_first_sentence_are_told_the_breakouts_first_sentence(filed, monkeypatch):
    said = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: said.append(system + prompt) or {"line": ""}); monkeypatch.setattr(M, "challenger", lambda *a, **k: True)
    def both(ep): said.clear(); SHH.rewrite(_a(), ep, "A", 5.0); SH._first_line_contest(_a(), "A", [], {"premise": MOON}, ep); return list(said)
    was = both("SHT1"); core.set_setting("TEACH_ON", "TRUE"); T.recipe({"premise": MOON}, "SHT1", T0); now = both("SHT1")
    assert len(was) == len(now) == 2 and all(b == a + T.line_one("SHT1") for a, b in zip(was, now)) and "SENTENCE ONE: over by second 3" in now[0] and "HOW A BREAKOUT NEAR THIS SUBJECT OPENS" in now[1]
    T.recipe({"premise": MOON, "origin": "slate", "slate_id": "L1"}, "SHT2", T0); assert both("SHT2") == was          # a slate's first sentence is fixed


def test_a_slate_short_is_told_pace_count_surprise_and_ending_only(filed, monkeypatch):
    seen = []; monkeypatch.setattr(M, "ask_many", lambda jobs, workers=4: seen.extend(j["prompt"] for j in jobs) or [_a() for _ in jobs]); core.set_setting("TEACH_ON", "TRUE")
    topic = {"premise": MOON, "origin": "slate", "slate_id": "L1"}; T.recipe(topic, "SHSL", T0); SH.write(topic, "A", "question", "SHSL", [])
    r = seen[0].split("RECIPE FROM")[1].split("\nTHE OWNER'S")[0]; assert "PICTURES: " in r and "COUNT: " in r and "FRAME ONE" not in r and "SENTENCE ONE" not in r


def test_no_word_of_the_recipe_enters_a_pictures_order(filed, monkeypatch):
    from whatifs import media as MD
    core.set_setting("TEACH_ON", "TRUE"); _short(monkeypatch, _a()); words = []
    monkeypatch.setattr(MD, "still", lambda *a, **k: (words.append(json.dumps([a, k], default=str)), (_ for _ in ()).throw(RuntimeError("picture paid")))[1]); SH.run(force=True, now=T0)
    assert words and not [w for w in words for t in ("BREAKOUT", "near your subject", "the impossible thing", "never a law") if t in w]


# ------------------------------------------------------------------ never a silent nothing, never a hold
def test_a_teacher_that_breaks_lets_the_short_go_on_and_its_row_says_none(filed, monkeypatch):
    monkeypatch.setattr(T, "pick", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet is away"))); said = []; monkeypatch.setattr(T, "log", lambda m, level="INFO", *a, **k: said.append((str(m), level)))
    spy = _run(monkeypatch, "TRUE"); assert spy["paid"] == ["still"] and _specials(_ep())[0]["teach"] == "none: no answer"
    assert all("RECIPE" not in p and "TECHNIQUES THAT FIT THIS PREMISE" in p for p in spy["prompts"]["short_script"])          # the brief as it was
    warn = [m for m, l in said if l == "WARN" and "none: no answer" in m]; assert len(warn) == 1 and not [w for w in ("vidA", "iron", "Mars", "otherchannel", MOON) if w in str(said)], said


def test_three_shorts_in_a_row_without_a_recipe_turn_the_teacher_red_and_the_next_recipe_green(filed, monkeypatch, setting):
    st = core.store(); setting("TEACH_ON", "TRUE"); red = lambda: next((r["status"] for r in st.rows("Setup_Status") if r["step"] == "teacher"), None)
    st.replace("Small_Watch", [])
    def short(n): rec = {"id": f"SHR{n}", "kind": "short"}; T.for_short({"premise": MOON}, rec["id"], rec, T0); st.append("Specials", [rec]); return rec["teach"]
    assert short(1) == short(2) == "none: no hit on file" and red() is None
    assert short(3) == "none: no hit on file" and red() not in (None, core_ok()); d = next(r for r in st.rows("Setup_Status") if r["step"] == "teacher"); assert "no hit on file" in d["detail"]
    st.append("Small_Watch", [_row("A", "A moon of iron falls", 2)]); assert short(4) == "1 hit, 1 near, sibling" and red() == core_ok()


def core_ok(): core.status("probe", True); return next(r["status"] for r in core.store().rows("Setup_Status") if r["step"] == "probe")


def test_a_short_whose_script_is_kept_asks_the_teacher_nothing(filed, monkeypatch, setting):
    import inspect
    src = inspect.getsource(SH.run); assert "if not wait: TCH.for_short(topic, ep, rec, now)" in src and src.index("TCH.for_short") < src.index('ORG.work("D14", "write"') and src.index("status=MAKING") < src.index("TCH.for_short")          # after its row is on record, before it is written
    assert core.TABS["Specials"][-1] == "teach"


# ------------------------------------------------------------------ the beat sheet: the hit's pair beside ours, a record and never a row that counts
def test_the_beat_record_holds_the_hits_pair_beside_ours_and_the_card_says_what_taught_it(filed, monkeypatch, tmp_path, setting):
    from tests.test_beat_22dec import GOOD_TL, MOVES, YES, _led, _made, _seen, r8, tl_of
    f = tmp_path / "a.mp4"; f.write_bytes(b"film"); pl = r8(); pl["beat"] = {"first_picture": dict(BEAT.judged(YES), tries=1, new=True)}; _seen(monkeypatch, pl); v = {"timeline": tl_of(**GOOD_TL), "beat": {}}
    was = BEAT.record("SHQ0", _made(path=str(f)), v, pl, "D", {"rows": MOVES}); e0 = json.loads(_led("SHQ0")[0]["evidence"]); assert "teacher" not in e0 and BEAT.card("SHQ0") == was
    setting("TEACH_ON", "TRUE"); T.recipe({"premise": MOON}, "SHQ1", T0); said = BEAT.record("SHQ1", _made(path=str(f)), v, pl, "D", {"rows": MOVES}); e = json.loads(_led("SHQ1")[0]["evidence"])
    n = BEAT.numbers(pl, "D"); assert e["teacher"] == {"row": "2 hits, 1 near, sibling", "hit": {"p1": "happening", "p2": "over a half", "c1": 1, "c3": 7}, "ours": {"p1": "happening", "p2": BEAT.judged(YES)["size"], "c1": n["first_s"], "c3": n["begun"]}}
    assert e["rows"] == e0["rows"] and e["line"] == e0["line"] == was and said == was + " Taught by 2 hits, 1 near, sibling." == BEAT.card("SHQ1")          # the sheet's own count is as it was
    core.store().replace("Small_Watch", []); core.store().replace("Teach", []); T.recipe({"premise": MOON}, "SHQ2", T0); BEAT.record("SHQ2", _made(path=str(f)), v, pl, "D", {"rows": MOVES}); assert BEAT.card("SHQ2").endswith("Taught by none: no hit on file.")


# ------------------------------------------------------------------ while the teacher is on, the two older watchers watch nothing (their code, tabs and tests stay)
def test_the_outlier_lab_and_the_observatory_stand_down_while_the_teacher_is_on(monkeypatch, setting):
    setting("OBSERVATORY_ON", "TRUE"); setting("OBS_WATCHLIST", "near:UC" + "a" * 22); late = "the Observatory's weekly run is missing while its cap has room"; assert late in OBS.schedule_issues()
    setting("TEACH_ON", "TRUE"); assert late not in OBS.schedule_issues(); setting("OUTLIER_LAB_ON", "TRUE"); said = []; monkeypatch.setattr(OLB, "log", lambda m, *a, **k: said.append(m))
    monkeypatch.setattr(OLB, "_small", lambda: pytest.fail("the lab looked for a video")); monkeypatch.setattr(OLB, "_search", lambda: pytest.fail("the lab looked for a video"))
    assert OLB.run() == [] and len(said) == 1 and OLB.month_watches() == 0
    from tests.test_v12_v5_6 import Brief
    core.store().append("Obs_Pairs", [{"id": "OBP-old", "collected": "2026-01-01T00:00:00Z", "chan": "UCx", "hit_id": "h", "sib_id": "s", "state": "picked"}])
    monkeypatch.setattr(OBS, "collect", lambda *a, **k: pytest.fail("it collected")); monkeypatch.setattr(OBS, "watch", lambda *a, **k: pytest.fail("it watched")); out = OBS.run(Brief())
    r = core.store().rows("Obs_Pairs")[0]; assert (r["hit_id"], r["chan"]) == ("", "") and r["purged"] and out.output["purged"] == 1 and out.output["watched"] == 0 and not out.memos


# ------------------------------------------------------------------ T5: the money: one line of a Short in the one cost table, and the two older watchers plan nothing
def test_a_short_that_is_taught_carries_its_watches_as_one_line_and_the_older_watchers_plan_nothing(setting):
    from whatifs import costguard as CG, governor as G          # (the same clip seconds in every reading: the month's share of clips is the governor's own sum)
    kinds = ("short", "long", "ladder", "org", "outlier", "observatory"); setting("OBS_LAB_ENDS_ON", "TRUE"); setting("SMALL_WATCH_ON", "TRUE"); setting("OUTLIER_LAB_ON", "TRUE")
    def of(k):
        with G.assume((), None, 10.0): return CG.lines(k, fmt="D") if k == "short" else CG.lines(k)
    off = {k: of(k) for k in kinds}; assert not [l for L in off.values() for l in L if l["key"] == "teacher"] and CG.total(off["outlier"]) > 0 and CG.total(off["observatory"]) > 0
    setting("TEACH_ON", "TRUE"); on = {k: of(k) for k in kinds}
    one = [l for l in on["short"] if l["key"] == "teacher"]; assert len(one) == 1 and (one[0]["n"], one[0]["unit_inr"], one[0]["inr"], one[0]["calls"], one[0]["item"]) == (3, 4.0, 12.0, {"text:teacher": 3}, "gemini_flash")
    assert [l for l in on["short"] if l["key"] != "teacher"] == off["short"] and all(on[k] == off[k] for k in ("long", "ladder", "org")) and CG.total(on["outlier"]) == CG.total(on["observatory"]) == 0
    setting("TEACH_SHORT_INR", "8"); assert [l["n"] for l in of("short") if l["key"] == "teacher"] == [2]          # never more than the Short's own stop lets it watch
    setting("TEACH_SHORT_INR", "3"); assert not [l for l in of("short") if l["key"] == "teacher"]


def test_the_money_view_names_what_the_watches_cost(setting):
    from whatifs import dash as DS
    core.cost("gemini_flash", "google", 900, 40.0 / core.S("USD_INR", float), "SHM1", role="teacher", basis="measured"); core.flush_costs()
    assert {l["label"]: l["inr"] for l in DS._money()["lines"]}.get("Research and ideas") == 40
