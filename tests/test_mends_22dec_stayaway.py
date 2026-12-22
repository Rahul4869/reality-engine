"""MENDS 22 Dec 2026, point 5 (recheck 4; ruling K1.4): THE STAY-AWAY WORDS HOLD AT ONCE. A bench topic with one of our own stay-away words (body damage,
a named city, a real tragedy, a dare, another's character, Roblox) is refused at the pick, before the first paid step, whether the topic gate is proven
or not; never an empty bench: when every row is refused the best one goes and one line says so. The launch slate's rows all pass the same words."""
import json, os
import pytest
from whatifs import core, topicgate as TG, shorts2 as SH, models as M

GOOD, CITY, TITANIC = "What if the ocean left for one day?", "What if London sank into the sea?", "What if you woke up on the Titanic?"


@pytest.fixture
def bench(monkeypatch, setting):
    setting("SHORT_FORMAT_FORCE", "D"); monkeypatch.setattr(SH, "launch_slate", lambda: [])
    def no(*a, **k): raise AssertionError("a model was asked: the stay-away words are free")
    for f in ("ask", "ask_vision", "_gemini", "_claude"): monkeypatch.setattr(M, f, no)
    said = []; monkeypatch.setattr(TG, "log", lambda m, *a, **k: said.append(str(m)))
    def fill(*premises):
        core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "premise": p, "headline": p, "status": "READY", "combined": 9 - i} for i, p in enumerate(premises)]); return said
    return fill


def test_a_stay_away_topic_is_refused_at_the_pick_before_the_gate_is_proven(bench):
    bench(CITY, TITANIC, GOOD); assert not TG.proven()
    assert SH.pick_topic(fmt="D")["premise"] == GOOD                                # the two better placed rows hold a stay-away word
    rows = [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == TG.STAGE and r.get("status") == "fail"]
    assert {json.loads(r["evidence"])["why"] for r in rows} == {"our stay-away list: named cities", "our stay-away list: real tragedies"}
    SH.pick_topic(fmt="D"); assert len([r for r in core.store().rows("Feature_Ledger") if r.get("status") == "fail"]) == 2


def test_never_an_empty_bench_the_best_row_goes_and_one_line_says_so(bench):
    said = bench(CITY, TITANIC)
    assert SH.pick_topic(fmt="D")["premise"] == CITY
    assert len([x for x in said if "every topic on the bench" in x]) == 1, said


def test_the_other_free_rules_still_only_advise(bench):
    """Only the stay-away words hold before the proof: the gate's other words (too long, not English) and its model half wait for it, as JOB 34 Z7 ruled."""
    bench("\u041c\u043e\u0441\u043a\u0432\u0430: what if the river froze?", GOOD)
    assert SH.pick_topic(fmt="D")["premise"].endswith("what if the river froze?")
    assert TG.judge(GOOD, "one " * 30)[0] == TG.ADVICE


def test_every_row_of_the_shipped_launch_slate_passes():
    rows = json.load(open(os.path.join(os.path.dirname(TG.__file__), "data", "launch_slate.json"), encoding="utf-8"))
    rows = rows if isinstance(rows, list) else rows["rows"]
    assert len(rows) == 5
    for r in rows:
        assert TG.step0(r["title"], r["first_sentence"], r["premise"])[0] == "", r["id"]
        assert SH.slate_issues(r) == [], (r["id"], SH.slate_issues(r))
        assert TG.judge(r["premise"], "", "short", title=r["title"])[0] == TG.ADVICE
