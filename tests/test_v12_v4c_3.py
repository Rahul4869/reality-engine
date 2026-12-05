"""v12 V4c step 3: GOLD SETS AND EXAMS - a gold pair is a text that passed and its twin with ONE planted flaw (kept only when the repo's own check catches the twin
and not the good text); an exam is the share of pairs a judge gets right in BOTH orders; a gate reads the code-planted pairs only; every exam call is credit-only.
Fake judges, planted Gold / Exams rows, a fixed clock passed in (no wall clock, no unseeded randomness), no keys, no network."""
import datetime as dt
import json, pathlib
import pytest
from whatifs import core, costguard as CG, models as M
from whatifs.org import exam as EX, finance as FIN

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=UTC)               # day 10 of the line below: 20 days left
LINE = [{"usd": 200, "from": "2026-12-01", "until": "2026-12-31"}]      # 200 x 99 = Rs 19,800
NAMES = ["cedar", "rose", "amber", "willow", "harbour", "quartz", "lantern", "meadow"]


def _text(k):
    return (f"The {NAMES[k]} case began on a quiet morning. The judge rubbed his eyes and sighed. A witness waited by the door. "
            "Nothing about it was ordinary, not even the weather.")


def _open(setting, monkeypatch, lines=LINE, now=NOW):
    """The lanes open: the CEO on, the switch on, one line, his true zero confirmed; the exam on (the older tests run with it off)."""
    from whatifs import governor as G
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: now)
    for k, v in {"STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE", "CREDIT_TRUE_ZERO_OK": "TRUE", "USD_INR": "99", "CREDIT_FLOOR_INR": "2970",
                 "CLAUDE_CREDIT_LINES": json.dumps(lines), "CLAUDE_CREDIT_USD_MONTH": "200", "CLAUDE_CREDIT_FROM": "2026-12-01",
                 "CLAUDE_CREDIT_UNTIL": "2026-12-31", "CREDIT_COVER_MONTH_MAX_INR": "3300", "EXAM_ON": "TRUE"}.items(): setting(k, v)
    FIN.forget()


def _card(monkeypatch, ask, texts=(), card="t", sig="fake-prompt"):
    """One card of our own (a fake judge on a real route): the production cards are tested on their own prompts below."""
    monkeypatch.setattr(EX, "CARDS", {card: {"judge": "jury_claude", "source": lambda st: list(texts), "ask": ask, "sig": lambda: sig}})          # another prompt = another judge = a FULL run, no carried results


def _pair(k, card="t", flaw="ai_phrase", by="code", state="live", bad_mark="delve", created="2026-12-01T00:00:00Z"):
    core.store().append("Gold", [{"id": f"{card}-{flaw}-{k}", "card": card, "flaw": flaw, "good": f"G{k} fine text", "bad": f"G{k} fine text {bad_mark}",
                                  "source_ref": f"r{k}", "planted_by": by, "created": created, "state": state}])


def _exam_row(card, score, ts, code=None):
    core.store().append("Exams", [{"id": f"{card}-{ts}", "card": card, "judge": "jury_claude:sonnet:x", "chain": "", "pairs": 10, "right_both": 8, "right_one": 1,
                                   "score_pct": score, "score_code_pct": score if code is None else code, "by_flaw": "{}", "by_pair": "{}", "cost_inr": 0, "ts": ts}])


def reads_the_flaw(a, b, ep, role): return "first" if "delve" not in a else "second"
def always_first(a, b, ep, role): return "first"
def always_second(a, b, ep, role): return "second"


def test_a_gold_pair_is_true_by_construction(setting, monkeypatch):
    """memo step 3: a planted twin the repo's banned-phrase guard does not catch is dropped and counted; a writer's twin with half its words changed is refused."""
    _open(setting, monkeypatch)
    _card(monkeypatch, reads_the_flaw, [_text(0), _text(1)])
    monkeypatch.setattr(EX, "FLAWS", {"ai_phrase": {"plant": lambda t: t + " Whatever.", "caught": EX._caught_ai}})          # a plant the guard cannot see
    out = EX.seed("t", NOW)
    assert out["made"] == 0 and out["dropped"] == 2 and not EX._live("t")
    monkeypatch.setattr(EX, "FLAWS", {"ai_phrase": {"plant": EX._plant_ai, "caught": EX._caught_ai}})
    assert EX._caught_ai(EX._plant_ai(_text(2))) and not EX._caught_ai(_text(2))
    _card(monkeypatch, reads_the_flaw, [_text(2)]); out = EX.seed("t", NOW)
    assert out["made"] == 1 and out["dropped"] == 0 and len(EX._live("t")) == 1 and EX._live("t")[0]["planted_by"] == "code"
    monkeypatch.setattr(EX, "FLAWS", {"lecture": {"plant": None, "caught": None}})
    monkeypatch.setattr(M, "ask", lambda *a, **k: "Completely different words replace most of what stood in this place before today at all.")
    _card(monkeypatch, reads_the_flaw, [_text(3)]); out = EX.seed("t", NOW)
    assert out["refused"] == 1 and out["made"] == 0 and len(EX._live("t")) == 1 and EX._changed_pct(_text(3), "Whatever.") > 30


def test_the_exam_counts_both_orders(setting, monkeypatch):
    """memo step 3: a judge that always answers "the first" scores 0, one that reads the flaw scores 100, one right in one order only is counted in right_one."""
    _open(setting, monkeypatch)
    for k in range(4): _pair(k)
    _card(monkeypatch, always_first, sig="s1"); r = EX.run("t", NOW)
    assert r["score_pct"] == 0.0 and r["right_both"] == 0 and r["right_one"] == 4 and r["pairs"] == 4
    _card(monkeypatch, always_second, sig="s2"); r = EX.run("t", NOW + dt.timedelta(minutes=1))
    assert r["score_pct"] == 0.0 and r["right_one"] == 4
    _card(monkeypatch, reads_the_flaw, sig="s3"); r = EX.run("t", NOW + dt.timedelta(minutes=2))
    assert r["score_pct"] == 100.0 and r["right_both"] == 4 and r["right_one"] == 0 and r["score_code_pct"] == 100.0 and EX.newest("t")["id"] == r["id"]


def test_the_gate_counts_code_planted_pairs_only(setting, monkeypatch):
    """memo step 3: writer pairs all wrong and code pairs all right: passes; the reverse: not."""
    _open(setting, monkeypatch)
    for k in range(2): _pair(k)
    for k in range(2, 4): _pair(k, flaw="lecture", by="writer", bad_mark="lecture")

    def misses_writer(a, b, ep, role):
        if "lecture" in a + b: return "first" if "lecture" in a else "second"          # prefers the lecture text: wrong
        return reads_the_flaw(a, b, ep, role)

    def misses_code(a, b, ep, role):
        if "lecture" in a + b: return "first" if "lecture" not in a else "second"
        return "first" if "delve" in a else "second"                                    # prefers the delve text: wrong
    _card(monkeypatch, misses_writer, sig="s1"); r = EX.run("t", NOW)
    assert r["score_pct"] == 50.0 and r["score_code_pct"] == 100.0 and EX.passes("t", NOW)
    _card(monkeypatch, misses_code, sig="s2"); r = EX.run("t", NOW + dt.timedelta(minutes=1))
    assert r["score_pct"] == 50.0 and r["score_code_pct"] == 0.0 and not EX.passes("t", NOW + dt.timedelta(minutes=1))


def test_every_exam_call_is_credit_only(setting, monkeypatch):
    """memo step 3: with the wide lanes closed exam.daily makes no call and returns "closed"; open, every counted call's id starts CRD."""
    _open(setting, monkeypatch)
    for k in range(3): _pair(k)
    eps = []

    def judge(a, b, ep, role): eps.append(ep); return reads_the_flaw(a, b, ep, role)
    _card(monkeypatch, judge)
    setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget()
    assert EX.daily(NOW) == "closed" and eps == []
    setting("CREDIT_TRUE_ZERO_OK", "TRUE"); FIN.forget()
    out = EX.daily(NOW)
    assert out["t"]["exam"] == "ran" and len(eps) == 6 and all(e.startswith(FIN.WIDE_PREFIX) for e in eps), (out, eps)
    setting("EXAM_ON", "FALSE"); assert EX.daily(NOW) == "off" and EX.seed("t", NOW)["made"] == 0 and not EX.passes("t", NOW)


def test_the_exam_uses_the_cards_own_prompt(setting, monkeypatch):
    """memo step 3: the prompt sent equals the production builder's output for the same pair (the card calls production's own judge, never a copy)."""
    from whatifs import premise as PR, room2 as R2
    _open(setting, monkeypatch); sent = []

    def spy(role, system, prompt, **k): sent.append((role, str(system), prompt, k.get("episode"))); return {"ranking": ["A", "B"], "scores": []}
    monkeypatch.setattr(M, "ask", spy)
    a, b, ep = _text(0), _text(1), "CRD-exam-20261211-0"
    EX.CARDS["short_script"]["ask"](a, b, ep, "jury_claude"); R2._jury_ask("jury_claude", R2._rubric("drafts"), [a, b], "", ep)
    assert len(sent) == 2 and sent[0] == sent[1] and sent[0][0] == "jury_claude" and sent[0][3] == ep and "[A]\n" + a in sent[0][2] and "[B]\n" + b in sent[0][2]
    sent.clear(); EX.CARDS["premise"]["ask"](a, b, ep, "premise_judge")
    PR._judge("premise_judge", [{"premise": a, "headline": ""}, {"premise": b, "headline": ""}], [], ep, "premise_judge_claude")
    assert len(sent) == 2 and sent[0] == sent[1] and sent[0][0] == "premise_judge" and sent[0][3] == ep and a in sent[0][2] and b in sent[0][2]
    assert set(EX.CARDS) == {"short_script", "premise", "long_script"} and all(M.route(c["judge"])[0] in ("sonnet", "opus") for c in EX.CARDS.values())          # a Claude chain each


def test_a_stale_exam_does_not_pass(setting, monkeypatch):
    """memo step 3: 36 days old -> False; with EXAM_EVERY_D 60 a row 36 days old passes and one 66 days old does not."""
    _open(setting, monkeypatch); _card(monkeypatch, reads_the_flaw)
    _exam_row("t", 100, "2026-11-05T06:00:00Z")                                      # 36 days before NOW
    assert not EX.passes("t", NOW)
    setting("EXAM_EVERY_D", "60"); assert EX.passes("t", NOW)
    core.store().append("Exams", [dict(core.store().rows("Exams")[0], id="old", ts="2026-10-06T06:00:00Z")])          # 66 days
    assert EX.newest("t")["id"] != "old" and EX.passes("t", NOW)
    assert not EX.passes("t", NOW + dt.timedelta(days=30))                           # the newest is then 66 days old
    _exam_row("t", 70, "2026-12-10T06:00:00Z"); assert not EX.passes("t", NOW)       # young but below EXAM_PASS_PCT 80


def test_a_card_at_95_twice_gets_no_more_pairs(setting, monkeypatch):
    """memo step 3: THE CARD'S OWN GATE - two newest exams at or above 95: no pair is seeded and the cost line holds none."""
    _open(setting, monkeypatch); _card(monkeypatch, reads_the_flaw, [_text(0), _text(1)])
    _exam_row("t", 96, "2026-11-20T06:00:00Z"); _exam_row("t", 90, "2026-12-01T06:00:00Z")
    assert EX.to_seed(NOW) == 30 and EX.seed("t", NOW)["made"] == 2
    _exam_row("t", 97, "2026-12-05T06:00:00Z"); _exam_row("t", 95, "2026-12-08T06:00:00Z")
    _card(monkeypatch, reads_the_flaw, [_text(4), _text(5)])
    assert EX._full("t") and EX.to_seed(NOW) == 0 and EX.seed("t", NOW) == {"made": 0, "dropped": 0, "refused": 0}


def test_a_bad_twin_is_never_served_as_a_candidate():
    """[R1-c3] a scan: no module of whatifs/ but org/exam.py (and core.py's list of tabs) names tab Gold - a bad twin cannot reach a production prompt."""
    root = pathlib.Path(core.__file__).parent; hits = []
    for f in root.rglob("*.py"):
        if f.name == "exam.py" and f.parent.name == "org" or f.name == "core.py" and f.parent == root: continue
        t = f.read_text(encoding="utf-8")
        if '"Gold"' in t or "'Gold'" in t: hits.append(str(f.relative_to(root)))
    assert hits == []


def test_an_exam_of_another_chain_is_claude_only(setting, monkeypatch):
    """K4: only a chain that starts on Claude is examined; the judge's role is then that chain."""
    _open(setting, monkeypatch); _pair(0); roles = []

    def judge(a, b, ep, role): roles.append(role); return reads_the_flaw(a, b, ep, role)
    _card(monkeypatch, judge)
    with pytest.raises(ValueError): EX.run("t", NOW, chain="critic")
    assert M.starts_on_claude("opus") and M.starts_on_claude([("c", "sonnet")]) and not M.starts_on_claude("critic") and not M.starts_on_claude("")
    r = EX.run("t", NOW, chain="opus"); assert r["chain"] == "opus" and set(roles) == {"opus"}


def test_the_gold_and_exam_lines_count_the_pairs(setting, monkeypatch):
    """RULINGS_V4c1 R4: the gold line counts the pairs still to seed; the exam line two calls a live pair, rounds = 1 + days left // EXAM_EVERY_D (20 days left)."""
    _open(setting, monkeypatch); _card(monkeypatch, reads_the_flaw); setting("GOLD_PAIRS_PER_CARD", "10")
    for k in range(4): _pair(k)
    n = {l["key"]: l["n"] for l in CG.lines("credit")}
    assert n["gold"] == pytest.approx(6.0) and n["exam"] == pytest.approx(2.0 * (4 + 6) * 1)                  # EXAM_EVERY_D 30: factor 1
    setting("EXAM_EVERY_D", "10"); n = {l["key"]: l["n"] for l in CG.lines("credit")}
    assert n["exam"] == pytest.approx(2.0 * (4 + 6) * 3) and FIN.wide_count("gold", NOW) == 6.0                # 20 days left: factor 3
    setting("EXAM_ON", "FALSE"); assert FIN.wide_count("gold", NOW) == 0.0 and FIN.wide_count("exam", NOW) == 0.0


def test_an_exam_chain_is_a_chain_key(setting, monkeypatch):
    """RULINGS_U3j 6.6: `chain` is a key of models.CHAINS; a list or an unknown key is refused and no Exams row is written."""
    _open(setting, monkeypatch); _pair(0); _card(monkeypatch, reads_the_flaw); before = len(core.store().rows("Exams"))
    with pytest.raises(ValueError, match="a key of models.CHAINS"): EX.run("t", NOW, chain=[("anthropic", "claude-x")])
    with pytest.raises(ValueError, match="a key of models.CHAINS"): EX.run("t", NOW, chain="no_such_key")
    assert len(core.store().rows("Exams")) == before


def test_a_judge_call_error_writes_no_score(setting, monkeypatch):
    """F4: an error that is not LaneClosed is no wrong answer: no Exams row is written and the run raises (wide_run marks the lane failed)."""
    _open(setting, monkeypatch); calls = []
    def ask(a, b, ep, role):
        calls.append(1)
        if len(calls) == 2: raise ValueError("planted")
        return "first"
    _card(monkeypatch, ask); _pair(0); _pair(1)
    with pytest.raises(RuntimeError, match="no Exams row"): EX.run("t", NOW)
    assert core.store().rows("Exams") == []


def test_a_closed_lane_is_no_exam_answer(setting, monkeypatch):
    """F6: LaneClosed from the judge call leaves the run (no row scored 0)."""
    _open(setting, monkeypatch)
    def ask(a, b, ep, role): raise M.LaneClosed("x")
    _card(monkeypatch, ask); _pair(0)
    with pytest.raises(M.LaneClosed): EX.run("t", NOW)
    assert core.store().rows("Exams") == []


def test_a_dropped_flaw_is_not_picked_for_ever(setting, monkeypatch):
    """F5: a flaw whose construction check keeps failing (a dropped pair) is not the minimum for every next text."""
    _open(setting, monkeypatch); _card(monkeypatch, reads_the_flaw, texts=[_text(k) for k in range(4)])
    monkeypatch.setitem(EX.FLAWS["ai_phrase"], "caught", lambda t: False)
    EX.seed("t", NOW)
    assert len({r["flaw"] for r in core.store().rows("Gold") if r["card"] == "t"}) >= 3


def test_each_exam_row_costs_its_own_calls(setting, monkeypatch):
    """F11: two cards examined the same day do not share call ids: each Exams row's cost is its own calls (Rs 1 each, two a pair)."""
    _open(setting, monkeypatch)
    def ask(a, b, ep, role):
        core.store().append("Cost_Log", [{"ts": "2026-12-11T06:00:00Z", "episode_id": ep, "item": "x", "provider": "anthropic", "units": 1, "inr": 1, "basis": "measured", "role": "r"}])
        return "first" if "delve" not in a else "second"
    spec = {"judge": "jury_claude", "source": lambda st: [], "ask": ask, "sig": lambda: "p"}
    monkeypatch.setattr(EX, "CARDS", {"a": dict(spec), "b": dict(spec)})
    for k in range(2): _pair(k, card="a")
    for k in range(3): _pair(k, card="b")
    EX.daily(NOW)
    got = {r["card"]: float(r["cost_inr"]) for r in core.store().rows("Exams")}
    assert got == {"a": 4.0, "b": 6.0}, got


def test_the_zero_age_note_is_true(setting, monkeypatch):
    """F12: EXAM_MAX_AGE_D 0 leaves EXAM_EVERY_D + 5 days: a 34-day-old exam passes; the cell's note no longer says every exam is stale."""
    _open(setting, monkeypatch); _card(monkeypatch, reads_the_flaw, card="t2"); setting("EXAM_MAX_AGE_D", "0")
    _exam_row("t2", 100, "2026-11-07T06:00:00Z")                                      # 34 days before NOW
    assert EX.passes("t2", NOW) and "every exam is stale" not in core.DEFAULTS["EXAM_MAX_AGE_D"][1]
