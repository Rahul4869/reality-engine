"""TEACHER T6 (22 Dec 2026): the watcher's exam on our own films, the blind test of scripts with and without the recipe, the exam that comes back every month in the
learn job - whatifs/teacherproof.py, on fakes only: no key, no network, no workflow."""
import datetime as dt, json, os, re, subprocess
import pytest, yaml
from whatifs import core, models as M, publish as PUB, shorts2 as SH, teacher as T, teacherproof as P
from whatifs.org import finance as FIN, shortseat as SEAT
from tests.test_teacher_22dec import IDS, SHEET, teach
from tests.test_teacher_wired_22dec import _row

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 12, 27, 6, 0, tzinfo=dt.timezone.utc)
SEEN = T.clean(SHEET)                                   # what a right watcher answers
LINE = "If the moon fell on you, your street would fold."          # ten words, an if and its answer, says you
def ledger(feature): return [r for r in core.store().rows("Feature_Ledger") if r["feature"] == feature]
def ev(row): return json.loads(row["evidence"])


# ------------------------------------------------------------------ PROOF 1: the watcher's exam
@pytest.fixture
def ours(monkeypatch, tmp_path):
    """Nine Shorts of ours with a kept master (the exam takes the eight newest), what is kept of each; the watcher answers from `ans` {(film, pass): sheet}. Rs 3 a watch."""
    st = core.store(); box = {"ans": {}, "asked": [], "inr": 3.0, "die": None, "said": []}
    for i in range(9):
        t = core.iso(NOW - dt.timedelta(days=20 - i)); st.append("Specials", [{"ts": t, "id": f"SHX{i}", "kind": "short", "format": "D", "status": "POSTED", "made": t, "premise": f"secret premise {i} of ours", "title": f"Secret Title {i}",
                                                                              "file": f"drive:master{i}", "script": LINE + "\nSecond line."}])
    st.append("Premise_Bench", [{"bench_id": f"BX{i}", "premise": f"secret premise {i} of ours", "status": "USED", "family": "F01_body"} for i in range(9)])
    real = {k: SEEN[k] for k in ("p1", "p2", "w1", "w2", "w3", "w4", "w5", "c1", "c2", "c3", "c4", "e1", "e2", "e3", "f1")}; box["truth"] = {f"SHX{i}": dict(real) for i in range(9)}
    def film(row, work): f = tmp_path / (row["id"] + ".mp4"); f.write_bytes(row["id"].encode()); return str(f), dict(box["truth"][row["id"]])
    monkeypatch.setattr(P, "_film", film)
    def sheet(system, prompt, path, seconds=60, *, task="", episode=None, fps=None):
        if box["die"] is not None and len(box["asked"]) >= box["die"]: raise KeyboardInterrupt("the machine went away")
        sid = open(path, "rb").read().decode(); n = sum(1 for s, _ in box["asked"] if s == sid); box["asked"].append((sid, task)); core.cost("gemini_flash", "google", 1, box["inr"] / core.S("USD_INR", float), episode, role=task, basis="measured")
        a = box["ans"].get((sid, n), box["ans"].get(sid, SEEN)); return (None if a is None else {k: ("yes" if v is True else "no" if v is False else v) for k, v in a.items()}), box["inr"]
    monkeypatch.setattr(M, "ask_sheet", sheet)
    for m in (P, T): monkeypatch.setattr(m, "log", lambda msg, level="INFO", *a, **k: box["said"].append(str(msg) + "|" + str(k.get("public") or "")))
    return box


def test_a_right_watcher_passes_and_the_line_to_paste_is_said(ours):
    row = P.exam(NOW); e = ev(row); assert row["status"] == "pass" and (row["feature"], row["stage"]) == ("teacher_exam", "teacher") and set(e["trusted"]) == set(IDS)
    assert len(ours["asked"]) == 16 and {s for s, _ in ours["asked"]} == {f"SHX{i}" for i in range(1, 9)} and {t for _, t in ours["asked"]} == {"teacher_exam"}          # eight films, each twice, on the exam's own role
    assert e["alone"] == ["p3", "p4", "p5", "p6", "s1", "k1", "k2", "k3", "k4"] and e["rupees"] == 48.0          # nothing of ours says these: the two watches alone, and the row says which
    said = "\n".join(ours["said"]); assert "TRUSTED = (" in said and not [w for w in ("secret", "Secret", "SHX", "master", "moon") if w in said], said
    assert T.spent() == 0 and T.TRUSTED == ()                                                                      # a Short's own month is not touched and nothing speaks by itself


def _off(**kw): return dict(SEEN, **kw)

def test_planted_wrong_answers_fail_a_question(ours):
    ours["ans"] = {"SHX1": _off(w3=SEEN["w3"] + 2), "SHX2": _off(w3=SEEN["w3"] + 2), "SHX3": _off(c4=SEEN["c4"] + 5), "SHX4": _off(e2=SEEN["e2"] + 1)}
    row = P.exam(NOW); e = ev(row); assert row["status"] == "fail" and "w3" not in e["trusted"] and {"c4", "e2"} <= set(e["trusted"]) and "w3" in e["why"]          # wrong on 2 of 8 fails; on 1 it stays; one second off is right
    assert "TRUSTED = (" not in "\n".join(ours["said"])                                                          # a failed exam hands nobody a line to paste


def test_an_answer_that_changes_between_the_two_watches_is_not_trusted(ours):
    for i in (1, 2): ours["ans"][(f"SHX{i}", 0)] = _off(p4="none", k3=5, c2=SEEN["c2"] + 1)
    e = ev(P.exam(NOW)); assert "p4" not in e["trusted"] and "k3" not in e["trusted"] and "c2" in e["trusted"]          # two films of eight; one step apart is the same answer
    films = [({"w3": 3}, {"w3": 2 if i < 2 else 3}, {"w3": 4 if i < 2 else 3}) for i in range(8)]; assert P.graded(films) == ([], [])          # each within one second of the truth, two seconds apart from each other: right, and still not the same twice
    assert P.graded([({"w3": 3}, {"w3": 2 if i < 1 else 3}, {"w3": 4 if i < 1 else 3}) for i in range(8)]) == (["w3"], [])


def test_eleven_trusted_questions_are_too_few_and_the_three_it_stands_on_must_be_among_them(ours):
    assert P.exam_verdict([q for q in IDS if q not in ("k1", "k2")])[0] == "pass" and P.exam_verdict(["p1", "w3", "c3"] + IDS[3:13])[0] == "pass"
    assert P.exam_verdict((["p1", "w3", "c3"] + [q for q in IDS if q not in ("p1", "w3", "c3")])[:11])[0] == "fail"
    for q in ("p1", "w3", "c3"): assert P.exam_verdict([x for x in IDS if x != q]) == ("fail", f"{q} is not among them")


def test_the_stop_ends_the_exam_and_a_new_start_goes_on_where_it_stopped(ours, setting):
    ours["inr"] = 6.0; row = P.exam(NOW); assert row["status"] == "stopped" and "Rs 80" in ev(row)["why"] and len(ours["asked"]) == 13          # 13 x Rs 6 = 78, and one more is counted at Rs 4
    assert len([r for r in teach() if r["kind"] == "exam"]) == 13 and P.exam(NOW)["status"] == "stopped" and len(ours["asked"]) == 13
    ours["inr"] = 3.0; core.store().replace("Cost_Log", []); core._cost_buf.clear(); assert P.exam(NOW)["status"] == "pass" and len(ours["asked"]) == 16          # only the three that were missing
    assert P.exam(NOW)["status"] == "pass" and len(ours["asked"]) == 16                                           # and a finished exam is never paid again


def test_a_machine_that_goes_away_loses_no_paid_watch(ours):
    ours["die"] = 5
    with pytest.raises(KeyboardInterrupt): P.exam(NOW)
    ours["die"] = None; assert P.exam(NOW)["status"] == "pass" and len(ours["asked"]) == 16


def test_a_film_without_an_answer_leaves_the_exam_unfinished_never_failed(ours):
    ours["ans"][("SHX4", 0)] = None; row = P.exam(NOW); assert row["status"] == "void" and "1 watch" in ev(row)["why"]; assert P.exam(NOW)["status"] == "pass"


def test_too_few_kept_films_is_said_and_costs_nothing(ours):
    core.store().replace("Specials", core.store().rows("Specials")[:5]); row = P.exam(NOW); assert row["status"] == "void" and "5 of our films" in ev(row)["why"] and not ours["asked"]


def test_the_month_s_ai_cap_stops_the_exam(ours, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: True); row = P.exam(NOW); assert row["status"] == "stopped" and "AI cap" in ev(row)["why"] and not ours["asked"]


def test_what_is_kept_of_a_short_is_read_as_the_sheet_asks_it():
    rows = [{"row": "first_picture", "is": "happening, over a half of the height; made again 1 time(s)", "aims": []}, {"row": "first_words", "is": "voice starts 0.1 s, first sentence ends 3.2 s", "aims": []}, {"row": "first_change", "is": "first change 1.4 s; 2 by 3 s", "aims": []},
            {"row": "pictures", "is": "7 shots, 5 different, 4 clips by 9 s", "aims": []}, {"row": "pace", "is": "median 1.6 s, longest 3.1 s, changes per 10 s a third 5 / 5 / 5", "aims": []}, {"row": "last_shot", "is": "last shot 2.2 s", "aims": []}]
    row = {"id": "SHT", "premise": "p of ours", "script": LINE + "\nx", "turns": "stake=life;count=days"}; core.store().append("Premise_Bench", [{"bench_id": "B", "premise": "P of ours", "family": "F01_body"}])
    assert P.truth(row, rows, 48.3) == {"p1": "happening", "p2": "over a half", "w1": 0, "w2": 10, "w3": 3, "w4": "condition_and_answer", "w5": True, "c1": 1, "c2": 3, "c3": 7, "c4": 3, "e1": "loop_to_first", "e2": 2, "e3": 48, "k1": "time_passed", "f1": "F01_body"}
    rows[5]["aims"] = ["the last frame is not the first (they differ by 0.2, at most 0.1)"]; assert "e1" not in P.truth(row, rows, 48.3) and P.truth(row, rows, 100.0)["e3"] == 75 and "e2" not in P.truth(row, rows, 100.0)          # the end of a longer film is not seen
    old = P.truth(dict(row, line_map=json.dumps([[0.2, 2.9, 0, "kling", False, "x"], [3.0, 5.0, 1, "kling", False, "y"]]), script="What is left of you?\nx", turns=""), [], 20.0, [1.5, 4.0, 8.9, 12.0])
    assert old == {"w1": 0, "w3": 3, "w2": 5, "w4": "question", "w5": True, "c1": 2, "c2": 2, "c3": 4, "c4": 8, "e2": 8, "e3": 20, "f1": "F01_body"}          # a Short made before the beat sheet: its line times, and its cuts read by code


def test_a_kept_master_is_fetched_measured_and_made_small(monkeypatch, tmp_path):
    f = os.path.join(PUB._fake_drive(), "mst1"); parts = "".join(f"color=c={c}:s=360x640:d={d}:r=30[v{i}];" for i, (c, d) in enumerate((("white", 2), ("black", 3), ("white", 5))))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=10", "-filter_complex", parts + "[v0][v1][v2]concat=n=3[v]", "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-c:a", "aac", "-f", "mp4", f], check=True)
    path, t = P._film({"id": "SHM", "file": "drive:mst1", "premise": "", "script": LINE}, str(tmp_path)); assert os.path.getsize(path) > 0 and not os.path.samefile(path, f)
    assert (t["c1"], t["c2"], t["c3"], t["c4"], t["e2"], t["e3"]) == (2, 2, 3, 5, 5, 10)


# ------------------------------------------------------------------ PROOF 2: does the recipe help? (its verdict, then the run)
@pytest.mark.parametrize("won,decided,issues,said", [(15, 20, (5, 5), "pass"), (14, 20, (5, 5), "fail"), (12, 16, (5, 5), "pass"), (11, 16, (5, 5), "fail"), (11, 15, (5, 5), "void"), (15, 15, (0, 0), "void"), (18, 20, (5, 8), "pass"), (18, 20, (5, 9), "fail")])
def test_the_recipe_helps_only_on_a_clear_count(won, decided, issues, said): assert P.help_verdict(won, decided, *issues)[0] == said


@pytest.fixture
def bench(monkeypatch, setting):
    """Twenty-two judged premises, two breakouts on file, the exam passed, the credit's lanes open; the writer and the two judges are stand-ins."""
    st = core.store(); box = {"wrote": [], "looks": [], "said": [], "judge": lambda role, a, b, order: "taught" in a, "usd": 0.5, "issues": {}}
    st.append("Premise_Bench", [{"bench_id": f"B{i:02d}", "premise": f"What if private thing {i} vanished tonight?", "status": "READY", "combined": 9 - i / 100, "claude_score": 9, "gemini_score": 9, "added": core.iso(), "src": "original"} for i in range(22)])
    st.append("Small_Watch", [_row("A", "A moon of iron falls", 2, ts=core.iso(), published=core.iso()), _row("B", "Mars is loud", 5, ts=core.iso(), published=core.iso())])
    monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); T._KEPT.clear(); setting("SHORT_FORMAT_FORCE", "A")
    monkeypatch.setattr(FIN, "wide_why", lambda now=None: box.get("shut", "")); monkeypatch.setattr(FIN, "wide_day", lambda now=None: 1e6)
    def write(topic, fmt, hook, ep, hist, **k):
        box["wrote"].append((topic["premise"], fmt, hook, ep, T.text(ep))); core.cost("claude", "anthropic", 1, box["usd"] / 2, ep, role="short_writer", basis="measured")
        return {"title": "t", "beats": [{"line": ("taught " if T.text(ep) else "plain ") + LINE, "picture": "a street"}, {"line": "word " * 12, "picture": "a door"}, {"line": "word " * 40, "picture": "a car"}, {"line": "never shown", "picture": "late"}]}
    monkeypatch.setattr(SH, "write", write); monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist=(): ["x"] * box["issues"].get(sc["beats"][0]["line"].split()[0], 0))
    from whatifs import room2 as R2
    def ask(role, rubric, items, context, ep, **k):
        n = len(box["looks"]); box["looks"].append((role, ep, items, rubric)); M._note_call("gemini" if role == "jury" else "claude", role, "x")
        return ["A", "B"] if box["judge"](role, items[0], items[1], n) else ["B", "A"], {}
    monkeypatch.setattr(R2, "_jury_ask", ask)
    for m in (P, T): monkeypatch.setattr(m, "log", lambda msg, level="INFO", *a, **k: box["said"].append(str(msg) + "|" + str(k.get("public") or "")))
    yield box; T._KEPT.clear()


def test_twenty_premises_are_written_twice_and_judged_blind_by_two_families_in_both_orders(bench):
    row = P.help_run(NOW); e = ev(row); assert row["status"] == "pass" and (e["won"], e["decided"], e["pairs"]) == (20, 20, 20), e
    assert len(bench["wrote"]) == 40 and len({p for p, *_ in bench["wrote"]}) == 20 and all(a[:3] == b[:3] and not a[4] and "RECIPE FROM" in b[4] for a, b in zip(bench["wrote"][::2], bench["wrote"][1::2]))          # the same premise, form and hook, the recipe off and on
    assert all(ep.startswith("CRD-") for *_x, ep, _t in bench["wrote"])                                           # the writer is paid by the credit's own door alone
    assert len(bench["looks"]) == 80 and {(r, ep.startswith("CRD-")) for r, ep, *_ in bench["looks"]} == {("jury", False), ("jury_claude", True)}
    four = bench["looks"][:4]; assert [("taught" in i[0]) for _, _, i, _ in four].count(True) == 2 and four[0][2] == list(reversed(four[1][2]))
    text = four[0][2][0]; assert "a street" in text and "a door" in text and "never shown" not in text and "recipe" not in (text + four[0][3]).lower()          # the first sentence, picture 1, the scenes to second 10
    assert "***" in core.hushed("the job says: What if private thing 0 vanished tonight?") and "vanished" not in core.hushed("the job says: What if private thing 0 vanished tonight?")          # and no other line of the job (the writer's, a model's fall-back) can say a premise
    said = "\n".join(bench["said"]); assert "private thing" not in said and "vanished" not in said and "vidA" not in said, said
    assert "Gemini Pro" in e["judge"] and "Claude Sonnet" in e["judge"] and e["judge_exam"] and core.S("TEACH_ON", bool) is False and not T.on()
    w = [r for r in core.store().rows("Teach") if r["kind"] == "hit"]; assert len(w) == 2                          # the breakouts are watched once for all twenty


def test_three_of_four_looks_decide_a_pair_and_a_judge_of_the_wrong_family_is_no_look(bench, monkeypatch):
    from whatifs import room2 as R2
    bench["judge"] = lambda role, a, b, n: ("taught" in a) if role == "jury" else True          # one judge always says the first: two looks for each, undecided when the other splits
    monkeypatch.setattr(P, "PAIRS", 3); row = P.help_run(NOW); assert [r["status"] for r in ledger("help_pair")] == ["recipe"] * 3 and ev(row)["decided"] == 3 and row["status"] == "void"
    core.store().replace("Feature_Ledger", []); bench["judge"] = lambda role, a, b, n: True; P.help_run(NOW); assert [r["status"] for r in ledger("help_pair")] == ["undecided"] * 3
    core.store().replace("Feature_Ledger", []); real = R2._jury_ask; monkeypatch.setattr(R2, "_jury_ask", lambda role, *a, **k: (real(role, *a, **k), M._note_call("claude", role, "x"))[0])
    bench["judge"] = lambda role, a, b, n: "taught" in a; P.help_run(NOW); assert [r["status"] for r in ledger("help_pair")] == ["undecided"] * 3          # Claude answered for Gemini: two looks of one family are no four


def test_a_recipe_that_breaks_the_form_more_often_does_not_pass(bench):
    bench["issues"] = {"taught": 1}; row = P.help_run(NOW); assert row["status"] == "fail" and ev(row)["issues"] == {"off": 0, "on": 20}


def test_the_stop_of_25_dollars_and_a_shut_credit_end_the_run_and_a_new_start_goes_on(bench):
    bench["usd"] = 6.0; row = P.help_run(NOW); n = len(ledger("help_pair")); assert row["status"] == "stopped" and "USD 25" in ev(row)["why"] and n == 4, ev(row)          # 4 x 6 = 24; a fifth could pass 25
    core.store().replace("Cost_Log", []); core._cost_buf.clear(); FIN.forget(); bench["shut"] = "the pipeline is paused"; row = P.help_run(NOW); assert row["status"] == "stopped" and "the pipeline is paused" in ev(row)["why"] and len(bench["wrote"]) == 8
    bench["shut"] = ""; bench["usd"] = 0.5; assert P.help_run(NOW)["status"] == "pass" and len(bench["wrote"]) == 40 and len({p for p, *_ in bench["wrote"]}) == 20


def test_the_help_run_asks_for_the_exam_first_and_never_starts_without_a_breakout(bench, monkeypatch):
    core.store().replace("Small_Watch", []); row = P.help_run(NOW); assert row["status"] == "stopped" and "no hit on file" in ev(row)["why"] and not bench["wrote"]
    monkeypatch.setattr(T, "TRUSTED", ()); assert "exam" in ev(P.help_run(NOW))["why"] and not bench["wrote"]


def test_the_real_writer_is_given_the_recipe_on_one_side_only(monkeypatch, setting):
    """The run's own call into shorts2.write, the offline writer behind it: what each side's prompt held."""
    from tests.test_qc_mend_15dec import _writer, _a
    core.store().append("Small_Watch", [_row("A", "A moon of iron falls", 2, ts=core.iso(), published=core.iso())]); monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); T._KEPT.clear(); spy = _writer(monkeypatch, _a())
    monkeypatch.setattr(FIN, "wide_why", lambda now=None: ""); setting("LEARN_LOOP_ON", "TRUE")
    with T.till("teacher_help", P.HELP_INR, on=True): res = P._pair({"premise": "What if the Moon left tonight?", "origin": "bench"}, "A", 1, [], NOW)
    ps = spy["prompts"]["short_script"]; k = core.S("SHORTS_VARIANTS", int); assert len(ps) == 2 * k and all("RECIPE FROM" not in p for p in ps[:k]) and all("RECIPE FROM 1 BREAKOUT " in p for p in ps[k:]) and res["taught"] == "1 hit, 1 near, sibling"
    a, b = (next(p for p in side if "Variant 1 of" in p) for side in (ps[:k], ps[k:])); at = b.index("RECIPE FROM"); end = b.index("\n", b.index("\n", at) + 1); cut = b[:at] + b[b.index("Variant 1 of"):]; assert b[at:end] and cut == a          # the recipe is the ONLY difference between the two sides
    from whatifs.org import learning as LRN
    assert not [r for r in core.store().rows(LRN.CONTESTS) if str(r.get("episode_id")).startswith("CRD-")]          # a proof's scripts teach the learning core nothing


def test_both_sides_get_the_first_line_contest_or_neither_and_it_is_no_row_of_the_learning_core(monkeypatch, setting):
    from tests.test_qc_mend_15dec import _writer, _a
    from whatifs.org import learning as LRN
    core.store().append("Small_Watch", [_row("A", "A moon of iron falls", 2, ts=core.iso(), published=core.iso())]); monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); T._KEPT.clear(); spy = _writer(monkeypatch, _a())
    monkeypatch.setattr(FIN, "wide_why", lambda now=None: ""); setting("LEARN_LOOP_ON", "TRUE"); keys = []; monkeypatch.setattr(M, "challenger", lambda card, key, now=None: keys.append(key) or True)
    with T.till("teacher_help", P.HELP_INR, on=True): P._pair({"premise": "What if the Moon left tonight?", "origin": "bench"}, "A", 1, [], NOW)
    assert len(keys) == 2 and len(set(keys)) == 1 and len(spy["prompts"]["challenger_line"]) == 2          # one draw for the pair: never an extra shot at a first line on one side alone
    assert not core.store().rows("Contests") and not core.store().rows(LRN.CONTESTS)


# ------------------------------------------------------------------ the exam that comes back: the learn job, every TEACH_EXAM_DAYS days
@pytest.fixture
def live(ours, setting, monkeypatch):
    setting("TEACH_ON", "TRUE"); monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); core.store().append("Small_Watch", [_row("A", "A moon of iron falls", 2)]); return ours


def test_two_kept_films_are_watched_again_and_under_80_percent_right_nothing_is_taught_until_it_passes(live, setting):
    D = lambda d: NOW + dt.timedelta(days=d)
    assert P.reexam(NOW)["ok"] is True and len(live["asked"]) == 2 and {t for _, t in live["asked"]} == {"teacher"} and P.reexam(D(29)) is None and len(live["asked"]) == 2          # inside the teacher's own month
    live["ans"] = {s: _off(p1="after", p2="under a quarter", w3=9, c1=9, c3=1) for s in ("SHX8", "SHX7")}
    assert P.reexam(D(30))["ok"] is False and T.recipe("What if the Moon left tonight?", "SHR1")["why"] == "watcher failed its exam" and "exam" in str(live["said"])
    red = next(r for r in core.store().rows("Setup_Status") if r["step"] == "teacher_exam"); assert "of" in red["detail"] and red["status"] != _ok()
    assert P.reexam(D(33)) is None; live["ans"] = {}; assert P.reexam(D(37))["ok"] is True and not T.failed_exam()          # a failed one is tried again after a week, not after a month


def _ok(): core.status("probe", True); return next(r["status"] for r in core.store().rows("Setup_Status") if r["step"] == "probe")


def test_an_exam_that_could_not_be_held_is_red_and_never_paid_again_every_day(live):
    D = lambda d: NOW + dt.timedelta(days=d); red = lambda: next(r for r in core.store().rows("Setup_Status") if r["step"] == "teacher_exam")["status"] != _ok()
    live["ans"] = {f"SHX{i}": None for i in range(9)}; assert P.reexam(NOW) is None and not T.failed_exam() and red() and len(live["asked"]) == 2
    assert P.reexam(D(1)) is None and len(live["asked"]) == 2                                                    # two paid watches without an answer: a week's rest, not Rs 8 a day
    live["ans"] = {}; assert P.reexam(D(7))["ok"] is True and not red()


def test_an_exam_with_no_kept_film_costs_nothing_and_is_tried_the_next_day(live):
    was = core.store().rows("Specials"); core.store().replace("Specials", []); assert P.reexam(NOW) is None and not live["asked"]
    core.store().append("Specials", was); assert P.reexam(NOW + dt.timedelta(days=1))["ok"] is True


def test_the_monthly_exam_is_a_line_of_the_one_cost_table_and_never_starts_without_room_for_the_whole_of_it(live):
    from whatifs import costguard as CG
    L = CG.lines("teacher_exam"); assert len(L) == 1 and L[0]["calls"] == {"text:teacher": 2} and CG.total(L) == 8.0
    core.cost("gemini_flash", "google", 1, 243.0 / core.S("USD_INR", float), "SHT-9", role="teacher", basis="measured"); assert P.reexam(NOW) is None and not live["asked"] and P._due(NOW + dt.timedelta(days=1))          # Rs 243 + 8 is over 250: not half an exam


def test_the_repair_bot_never_edits_the_teacher():
    from tools import repair
    assert {"whatifs/teacher.py", "whatifs/teacherproof.py"} <= set(repair.PROTECTED)          # a money stop and the list of what the watcher may be believed on


def test_a_failed_exam_stays_failed_while_a_new_one_cannot_be_held(live):
    core.set_setting("TEACH_EXAM_STATE", json.dumps({"at": core.iso(NOW - dt.timedelta(days=8)), "ok": False, "right": 9, "of": 40})); live["ans"] = {f"SHX{i}": None for i in range(9)}
    assert P.reexam(NOW) is None and T.failed_exam() and P._due(NOW + dt.timedelta(days=6)) is False and P._due(NOW + dt.timedelta(days=7)) is True


def test_the_learn_job_asks_for_it_and_nothing_is_watched_while_the_teacher_is_off_or_paused(live, setting, monkeypatch):
    import inspect
    from whatifs import manage as MG
    assert "teacherproof as TPR; TPR.reexam()" in inspect.getsource(MG.learn)
    setting("TEACH_ON", "FALSE"); assert P.reexam(NOW) is None; setting("TEACH_ON", "TRUE"); setting("PAUSED", "TRUE"); assert P.reexam(NOW) is None and not live["asked"]


# ------------------------------------------------------------------ how the desk starts them
def test_two_modes_of_the_hand_started_workflow_run_the_two_proofs_and_nothing_of_the_judge():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); assert set(wf[True]) == {"workflow_dispatch"}
    mode = wf[True]["workflow_dispatch"]["inputs"]["mode"]; assert mode["options"] == ["door", "design", "stills", "teacher_exam", "teacher_help"] and mode["default"] == "door"
    j, t = wf["jobs"]["calibrate"], wf["jobs"]["teacher"]; assert j["if"] == "${{ !startsWith(inputs.mode, 'teacher') }}" and t["if"] == "${{ startsWith(inputs.mode, 'teacher') }}" and t["concurrency"] == j["concurrency"]
    runs = [s for s in t["steps"] if "teacherproof" in str(s.get("run"))]; assert [(s["if"], s["run"]) for s in runs] == [(f"inputs.mode == '{m}'", f"python -m whatifs.teacherproof {m}") for m in ("teacher_exam", "teacher_help")] and t["timeout-minutes"] == 120
    assert not [k for k in ("FAL_KEY", "META_PAGE_KEY", "GH_MERGE_TOKEN", "WA_TOKEN", "OWNER_EMAIL") if k in t["env"]]
    assert "ANTHROPIC_KEY" not in t["env"] and "env" not in runs[0] and runs[1]["env"] == {"ANTHROPIC_KEY": "${{ secrets.ANTHROPIC_KEY }}"}          # the exam never holds the writer's key


def test_the_command_runs_the_mode_it_is_given(monkeypatch, capsys):
    seen = []; monkeypatch.setattr(P, "exam", lambda now=None: seen.append("exam") or {"status": "pass", "evidence": "{}"}); monkeypatch.setattr(P, "help_run", lambda now=None: seen.append("help") or {"status": "stopped", "evidence": "{}"})
    assert (P._cli(["x", "teacher_exam"]), P._cli(["x", "teacher_help"]), P._cli(["x"]), P._cli(["x", "door"])) == (0, 1, 2, 2) and seen == ["exam", "help"]
