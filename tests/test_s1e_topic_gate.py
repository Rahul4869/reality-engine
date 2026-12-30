"""JOB 30 E9 (D-TG, the desk's papers DUET/STAGE1/DTG_PAPERS.md): THE TOPIC GATE. One card form for every topic (the title, the first 20
words plain, the family). STEP 0 is code and free: gates only where every real hit line passes, our own stay-away list, and the title
study's counted rules as the no-model score. STEP 1 is a model in a fresh context, twice, on OUR card alone, with a line he rejected beside
it in every call. The gate is PROVEN by a run on 15 same-channel title pairs read by public id at run time - only scores are kept - and
until it is proven the door does not ask it (D5). The line that is voiced is the line that was judged. Fake mode; no key; no network."""
import json, os
import pytest, yaml
from whatifs import core, topicgate as TG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = "You wake up and the ocean is gone. The sea floor is 4 km below your street."
TITLE = "What If the Ocean Left Tonight"
YES, NO = {k: True for k, _ in TG.TESTS}, {k: False for k, _ in TG.TESTS}


def _n(k): return dict(NO, **{key: True for key, _ in TG.TESTS[:k]})          # an answer with k yeses

def _is_rejected(c): return c["first20"] in {TG.first20(r) for r in TG.REJECTED}

def _calib(status="pass", version=None):
    ev = {"version": TG.version() if version is None else version, "marks": {}}
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": TG.CALIB_ID, "stage": TG.STAGE, "feature": TG.CALIBRATED, "status": status,
                                            "evidence": json.dumps(ev), "promise": ""}])

def _model(monkeypatch, score=lambda c: 7, rejected=1):
    """A stand-in for the model: `score(card)` yeses for a card, `rejected` yeses for a line he rejected. Returns the list of calls it got."""
    calls = []
    def ask(cards, run, episode=None):
        calls.append([dict(c) for c in cards])
        return {c["id"]: _n(rejected if _is_rejected(c) else score(c)) for c in cards}
    monkeypatch.setattr(TG, "_ask", ask); monkeypatch.setattr(TG, "_claim", lambda c, episode=None: (True, "a source says so"))
    return calls


# ---- the card ----------------------------------------------------------------------------------------------------------------------------
def test_the_card_is_the_title_the_first_twenty_words_plain_and_the_family():
    c = TG.card("What If the Ocean Left", "You wake up at 6, and the Ocean is GONE! The sea floor is 4 km below you; 21 ships hang in the air.", "awe")
    assert c == {"title": "What If the Ocean Left", "first20": "you wake up at six and the ocean is gone the sea floor is four km below you twenty one", "family": "awe"}
    assert len(c["first20"].split()) == TG.WORDS == 20
    assert TG.spoken("3,000 km in 1.5 s") == ["three", "thousand", "km", "in", "one", "point", "five", "s"]
    same = TG.fingerprint("You wake up at 6, and the ocean is gone.")
    assert same == TG.fingerprint("you wake up at six and the Ocean is gone!!") != TG.fingerprint("You wake up at 7, and the ocean is gone.")
    tail = "You wake up and the ocean is gone and the sea floor is four km below your street and twenty ships hang there"
    assert TG.fingerprint(tail + " like toys.") == TG.fingerprint(tail + " like old boats.")      # a change after the first 20 words is the same judged card


# ---- step 0: code, free ------------------------------------------------------------------------------------------------------------------
def test_step0_gates_only_where_every_real_hit_line_passes():
    s20 = "You " + " ".join(["wake"] * 19) + "."
    assert TG.step0(TITLE, s20)[0] == ""
    assert "21 words" in TG.step0(TITLE, "You " + " ".join(["wake"] * 20) + ".")[0]
    assert "21 words" in TG.step0(TITLE, "You " + " ".join(["wake"] * 17) + " 21 times.")[0]       # numbers count as the words they are spoken as
    assert TG.step0(TITLE, "There's a T. rex in aisle five. Don't run.")[0] == ""                  # an initial's dot does not end the sentence
    assert TG.first_sentence("There's a T. rex in aisle five. Don't run.") == "There's a T. rex in aisle five."
    # the 22 real lines: "you" is in 14, five have none - so no "you" is a SCORE, never a gate; a spoken "What if" first is scored down, not refused
    assert TG.step0(TITLE, "The ocean is gone.")[0] == "" and TG.step0(TITLE, "What if the ocean left tonight.")[0] == ""
    assert TG.line_score("What if the ocean left tonight.") < TG.line_score("The ocean left tonight.") < TG.line_score("Tonight you watch the ocean leave.")
    assert TG.line_score("Tonight you watch the ocean leave.") > TG.line_score("Tonight the ocean that everyone on this street has always known leaves you.")      # "you" inside the first 10 words
    assert TG.step0("", "")[0] == ""                                                               # a topic alone has no line to gate


def test_step0_holds_our_own_stay_away_list_and_english_only():
    assert TG.step0("What If the Ocean Left?", LINE)[0] == ""          # a "?" in a title is no step-0 gate: the title arms still write question titles
    for line, name in (("Your skin melts off your bones.", "body damage"), ("A wave swallows Mumbai tonight.", "named cities"), ("The Titanic sinks under your street.", "real tragedies"),
                       ("I dare you to hold your breath.", "dares"), ("Spider-Man lands on your roof.", "others' characters"), ("Your Roblox house floods.", "Roblox")):
        why = TG.step0(TITLE, line, "a premise")[0]
        assert name in why, (line, why)
    assert "Roblox" in TG.step0("What If Roblox Was Real", LINE)[0] and "Roblox" in TG.step0(TITLE, LINE, "what if roblox was real")[0]      # the title and the premise are read too
    assert "English" in TG.step0(TITLE, "\u0906\u092a \u091c\u093e\u0917\u0924\u0947 \u0939\u0948\u0902 \u0914\u0930 \u0938\u092e\u0941\u0926\u094d\u0930 \u0917\u093e\u092f\u092c \u0939\u0948.")[0]


def test_the_code_score_is_the_title_studys_counted_rules():
    s = TG.title_score
    assert s("What If the Moon Fell Tonight") == pytest.approx(0.23)
    assert s("A Black Hole the Size of a Coin") == pytest.approx(0.24)
    assert s("The Sun Is a Star") == pytest.approx(-0.31)
    assert s("Can You Guess This Planet?") == pytest.approx(-0.13)
    assert s("What If the Moon Fell #shorts") == pytest.approx(0.23 - 0.13)
    assert s("What If the Moon Was the Size of a Coin") == pytest.approx(0.23 + 0.24)
    assert s("Moon Fall") == 0.0
    assert TG.step0("The Sun Is a Star", LINE)[0] == ""          # ten real hit titles are fact statements: a score, never a gate


# ---- the judge ---------------------------------------------------------------------------------------------------------------------------
def test_his_rejected_lines_fail(monkeypatch):
    """R1-R3 fail every version of the judge: offline, in a daily call (a model that passes the rejected line beside the card makes the call
    void - repeated, never a pass), and in the proving run (a judge that passes one of them is not proven)."""
    _calib("pass")
    for k, r in enumerate(TG.REJECTED):
        assert TG.judge(f"a premise {k}", r, "short")[0] == "fail", r           # the offline stand-in
    calls = _model(monkeypatch, rejected=len(TG.TESTS))                        # this model says yes to everything - the rejected line too
    st, why = TG.judge("the ocean leaves", LINE, "short", title=TITLE)
    assert st == "void" and "rejected" in why and len(calls) == TG.TRIES        # repeated, then void; the second run is not bought
    assert all(any(_is_rejected(c) for c in call) for call in calls)           # every call carried a line he rejected
    row = TG.calibrate(fetch=lambda ids: {i: f"What If Stand-in {n}" if n % 2 == 0 else f"Stand-in {n}" for n, i in enumerate(ids)})
    assert row["status"] == "fail" and "rejected" in json.loads(row["evidence"])["why"]
    assert TG.ready()[0] is False


def test_a_card_passes_at_the_mark_in_both_runs_and_above_the_rejected_line(monkeypatch):
    _calib("pass")
    calls = _model(monkeypatch, score=lambda c: TG.PASS_MARK)
    assert TG.judge("p1", LINE, "short", title=TITLE)[0] == "pass" and len(calls) == TG.RUNS == 2
    assert all(len(call) == 2 and {c["id"] for c in call} == {"A", "B"} and set(call[0]) == {"id", "title", "first20", "family"} for call in calls)      # our card and one of ours: nothing else is sent
    _model(monkeypatch, score=lambda c: TG.PASS_MARK - 1)
    assert TG.judge("p2", LINE, "short", title=TITLE)[0] == "fail"
    _model(monkeypatch, score=lambda c: TG.PASS_MARK, rejected=TG.PASS_MARK - 1)
    assert TG.judge("p3", LINE, "short", title=TITLE)[0] == "pass"
    seen = []
    def one_run_only(cards, run, episode=None):
        seen.append(run); return {c["id"]: _n(1 if _is_rejected(c) else (7 if run == 0 else 3)) for c in cards}
    monkeypatch.setattr(TG, "_ask", one_run_only)
    assert TG.judge("p4", LINE, "short", title=TITLE)[0] == "fail" and seen == [0, 1]              # BOTH runs
    monkeypatch.setattr(TG, "_ask", lambda cards, run, episode=None: None)                        # no readable answer
    assert TG.judge("p5", LINE, "short", title=TITLE)[0] == "void"
    _model(monkeypatch); monkeypatch.setattr(TG, "_claim", lambda c, episode=None: (False, "no source says so"))
    st, why = TG.judge("p6", LINE, "short", title=TITLE)
    assert st == "fail" and "claim" in why                                                         # step 2: the claim against its source - a miss fails
    monkeypatch.setattr(TG, "_claim", lambda c, episode=None: (_ for _ in ()).throw(AssertionError("a topic alone has no claim to check")))
    assert TG.judge("p7", "", "short", title=TITLE)[0] == "pass"


ROBLOX = "Your Roblox house floods."


def _words(): return [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == TG.STAGE and r.get("feature") == TG.VERDICT]


def test_before_it_is_proven_it_holds_nothing_passes_nothing_and_only_writes_its_word(monkeypatch):
    """JOB 34 Z7 (the desk, 19 Dec 2026): ADVISORY UNTIL PROVEN. Until a proving run has passed the gate holds nothing and passes nothing: what its
    free step 0 would say is written once as its word (status "advice"), and no row says pass or fail. (Before Z7 this test, then named
    ..._only_step_0_sieves_and_nothing_is_paid, pinned that step 0 alone held a line while the gate was not proven.)"""
    monkeypatch.setattr(TG, "_ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("an unproven judge is never paid")))
    assert TG.ADVICE not in ("pass", "fail", "void")
    assert TG.judge("p", LINE, "short", title=TITLE) == (TG.ADVICE, TG.UNPROVEN) and _words() == []                  # nothing to say: no row, and no pass
    w0 = TG.step0(TITLE, ROBLOX, "p")[0]; st, why = TG.judge("p", ROBLOX, "short", title=TITLE)
    assert w0 == "our stay-away list: Roblox" and st == TG.ADVICE and w0 in why and "not proven" in why, (w0, st, why)   # it would hold it; it holds nothing
    r = _words(); ev = json.loads(r[0]["evidence"])
    assert [x["status"] for x in r] == [TG.ADVICE] and ev["why"] == w0 and ev["step"] == 0 and ev["version"] == TG.version(), r
    assert TG.judge("p", ROBLOX, "short", title=TITLE)[0] == TG.ADVICE and len(_words()) == 1                         # the same card, the same word: written once
    _calib("fail")
    assert TG.judge("p", LINE, "short", title=TITLE) == (TG.ADVICE, TG.UNPROVEN) and not TG.proven()                  # checked and not passed: still advisory
    assert TG.bank("short") == [] and not [x for x in _words() if x.get("status") in ("pass", "fail")]                # nothing passed, nothing failed, nothing banked
    _calib("pass"); _model(monkeypatch)
    assert TG.judge("p", ROBLOX, "short", title=TITLE) == ("fail", w0) and _words()[-1]["status"] == "fail"           # proven: step 0 holds, as it was built


def test_ready_is_a_pass_of_the_current_version():
    assert TG.ready() == (False, "the topic gate is not calibrated yet")
    _calib("pass", version="an older judge"); assert TG.proven() and TG.ready() == (False, "the topic gate changed since its last calibration")
    _calib("pass"); assert TG.ready()[0] is True
    _calib("fail"); assert TG.ready() == (False, "the topic gate's newest calibration did not pass") and TG.proven()


# ---- the proving run ---------------------------------------------------------------------------------------------------------------------
def _world(monkeypatch, above=26, ties=0, code=20, flip=0, void=0):
    """Titles for the 40 pairs and a model: the hit scores above its flop in `above` pairs, equal in `ties`, below in the rest; the code score
    alone puts the hit first in `code` pairs; in `flip` cards the second run disagrees with the first; in `void` cards no answer can be read."""
    T, want = {}, {}
    for n, (h, f) in enumerate(TG.PAIRS):
        T[h] = f"What If Zebra Hit {n}" if n < code else f"Zebra Hit {n}"; T[f] = f"Zebra Flop {n}"
        want[T[h]] = 7 if n < above else 6 if n < above + ties else 3
        want[T[f]] = 4 if n < above else 6 if n < above + ties else 7
    order = [t for p in TG.PAIRS for t in (T[p[0]], T[p[1]])]
    def ask(cards, run, episode=None):
        out = {}
        for c in cards:
            assert set(c) == {"id", "title", "first20", "family"}, c          # the one card form: a title of theirs, no address, no channel, no count
            if _is_rejected(c): out[c["id"]] = _n(1); continue
            k = want[c["title"]]; i = order.index(c["title"])
            if i < void: return None
            if run == 1 and void <= i < void + flip: k = 2 if k >= TG.PASS_MARK else 7
            out[c["id"]] = _n(k)
        return out
    monkeypatch.setattr(TG, "_ask", ask)
    return lambda ids: {i: T[i] for i in ids}


def test_the_proving_run_passes_only_at_every_mark(monkeypatch):
    def run(**kw):
        row = TG.calibrate(fetch=_world(monkeypatch, **kw)); return row["status"], json.loads(row["evidence"])
    st, ev = run(above=26, code=20)
    assert st == "pass" and ev["marks"] == {"pairs": "26 of 40", "code_pairs": "20 of 40", "rejected_fail": "3 of 3", "agree": "83 of 83"} and ev["version"] == TG.version()
    assert ev["proven"] == "titles" and "first sentences" in ev["not_proven"]                    # others' first words are never sent or stored: said so
    assert TG.ready()[0] and TG.proven()
    assert run(above=25, code=20)[0] == "fail"                                                    # 25 of 40
    st, ev = run(above=25, ties=15, code=20)
    assert st == "fail" and ev["marks"]["pairs"] == "25 of 40"                                    # a tie counts against
    st, ev = run(above=30, code=30)
    assert st == "fail" and "code" in ev["why"]                                                   # not in MORE pairs than the code score alone
    assert run(above=40, code=20, flip=8)[0] == "pass"                                            # 75 of 83 agree: 9 in 10
    st, ev = run(above=40, code=20, flip=9)
    assert st == "fail" and ev["marks"]["agree"] == "74 of 83"                                    # under 9 in 10
    st, ev = run(above=40, code=20, void=2)
    assert st == "pass" and ev["marks"]["pairs"] == "39 of 40" and ev["marks"]["agree"] == "81 of 83"      # a card no run could read counts against every mark it is in
    assert run(above=30, code=20, void=10)[0] == "fail"                                           # ... five pairs unread: 25 of 40
    assert TG.ready() == (False, "the topic gate's newest calibration did not pass")              # below any mark it is VOID


def test_the_exam_is_forty_pairs_a_coin_does_not_pass():
    """23 Dec 2026: 15 pairs with 12 and ten held-out pairs with 7 became one exam. A coin passed the ten in 17 tries of 100; it passes this one in 4, and a judge right 7 times in 10 passes it 8 times in 10."""
    from math import comb
    flat = [i for p in TG.PAIRS for i in p]; n, need = len(TG.PAIRS), TG.BAR["pairs"]
    assert (n, need, TG.BAR["agree"], len(set(flat))) == (40, 26, 0.9, 80) and all(len(i) == 11 for i in flat)
    beats = lambda p: sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(need, n + 1))
    assert beats(0.5) < 0.05 and beats(0.7) > 0.8
    old = {"dyicAM9Yhgg", "DnqLAdWjuHk", "yFdXrZv39fs", "9_WNQtFkz3U", "6O3Rk9aqxAo"}             # the pairs the question was fitted on are gone
    assert not old & set(flat)
    from whatifs import topicroad as ROAD
    assert not hasattr(ROAD, "HELD_OUT") and "TOPIC_HELDOUT_MIN" not in core.DEFAULTS and not {v["near"] for v in ROAD.SLATE.values()} & set(flat)


def test_eighty_titles_are_asked_fifty_at_a_time(monkeypatch):
    import requests
    asked = []
    class R:
        def __init__(self, ids): self.ids = ids
        def raise_for_status(self): pass
        def json(self): return {"items": [{"id": i, "snippet": {"title": "t " + i}} for i in self.ids]}
    monkeypatch.setattr(TG, "FAKE", False); monkeypatch.setattr(core, "gheaders", lambda: {}, raising=False)
    monkeypatch.setattr(requests, "get", lambda url, headers=None, params=None, timeout=0: (asked.append(len(params["id"].split(","))), R(params["id"].split(",")))[1])
    assert len(TG.titles([i for p in TG.PAIRS for i in p])) == 80 and asked == [50, 30]           # YouTube answers at most 50 ids a request


def test_only_scores_are_stored(monkeypatch):
    seen = []
    orig = core.log
    monkeypatch.setattr(TG, "log", lambda *a, **k: (seen.append((a, k)), orig(*a, **k))[1])
    row = TG.calibrate(fetch=_world(monkeypatch, above=28, code=20))
    assert row["status"] == "pass"
    st = core.store()
    dump = json.dumps({tab: st.rows(tab) for tab in list(st.d)}) + json.dumps(seen, default=str)
    assert "Zebra" not in dump and "zebra" not in dump.lower()                                    # no title of theirs in any tab or any log line
    ev = json.loads(row["evidence"])
    assert set(ev["pairs"]) == {f"{h}>{f}" for h, f in TG.PAIRS}                                  # public ids, as the papers list them
    assert all(isinstance(x, (int, float)) for v in ev["pairs"].values() for x in v)              # ... and numbers: the two model scores, the two code scores
    assert "title" not in json.dumps(ev).lower().replace("titles", "")
    with pytest.raises(AssertionError): assert "Zebra" not in json.dumps([TG.card("What If Zebra Hit 1", "", "")])      # (the check can see a title when one is kept)


def test_the_exam_has_a_money_stop_of_its_own_and_holds_to_it(monkeypatch):
    """23 Dec 2026: the exam's most is named and recomputed for its 166 calls (EXAM_MOST_INR); JOB 34 Z7 stands: it needs room in the growth allowance (filmjudge.run_bound) and the door's yes."""
    from whatifs import governor as G, filmjudge as FJ
    calls = TG.RUNS * (2 * len(TG.PAIRS) + len(TG.REJECTED)); assert calls == 166 and calls * TG.EST_INR / TG.RUNS == 166.0 < TG.EXAM_MOST_INR == 300.0 < FJ.CALIB_MOST_INR
    fetch = _world(monkeypatch); real_score = TG._score; asked = []; n = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (asked.append((est, kind)), (False, "no room"))[1])
    monkeypatch.setattr(TG, "_score", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no call after the door said no")))
    row = TG.calibrate(fetch=fetch)
    assert row["status"] == "fail" and "money door" in json.loads(row["evidence"])["why"] and asked == [(TG.EXAM_MOST_INR, "extra")]
    monkeypatch.setattr(FJ, "run_bound", lambda: 299.0); asked.clear(); row = TG.calibrate(fetch=fetch)      # the month's room is smaller than the exam's most: it is not begun
    assert row["status"] == "fail" and "money door" in json.loads(row["evidence"])["why"] and asked == []
    monkeypatch.setattr(FJ, "run_bound", lambda: 600.0); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "room")); monkeypatch.setattr(TG, "_score", real_score)
    fetch = _world(monkeypatch); real = TG._ask; price = [1.6]
    monkeypatch.setattr(TG, "_ask", lambda cards, run, episode=None: (n.append(1), real(cards, run, episode))[1]); monkeypatch.setattr(TG, "_spent_inr", lambda: price[0])
    row = TG.calibrate(fetch=fetch); assert row["status"] == "pass" and len(n) == 166 and json.loads(row["evidence"])["rupees"] == pytest.approx(265.6)      # the dearest short answer measured on 23 Dec: it fits
    core.store().replace("Feature_Ledger", []); n.clear(); price[0] = 9.0; row = TG.calibrate(fetch=fetch); ev = json.loads(row["evidence"])      # a judge that thinks long: seen after the first calls, not after Rs 300
    assert row["status"] == "fail" and "Rs 9.00 a call" in ev["why"] and len(n) == TG.PRICE_AFTER and ev["rupees"] == TG.PRICE_AFTER * 9.0 < TG.EXAM_MOST_INR
    n.clear(); price[0] = 90.0; row = TG.calibrate(fetch=fetch); assert row["status"] == "fail" and len(n) * 90.0 <= TG.EXAM_MOST_INR + 90.0 * (TG.AT_ONCE - 1), (len(n), row)


def test_a_call_that_is_asked_again_is_counted_twice_and_each_worker_books_its_own(monkeypatch):
    """The stop reads what each call cost in the thread that made it, a voided first answer too; every cost row carries the exam's name (core.cost_mark is per thread)."""
    from whatifs import filmjudge as FJ, governor as G
    import threading
    monkeypatch.setattr(FJ, "run_bound", lambda: 600.0); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    fetch = _world(monkeypatch); real = TG._ask; who = set(); marks = set(); mine = threading.local()
    def ask(cards, run, episode=None):
        who.add(threading.get_ident()); marks.add(getattr(core.COST_MARK, "name", "")); mine.n = getattr(mine, "n", 0) + 1
        return None if mine.n % 2 else real(cards, run, episode)                                   # every first answer cannot be read: asked once more
    monkeypatch.setattr(TG, "_ask", ask); monkeypatch.setattr(TG, "_spent_inr", lambda: 0.5)
    ev = json.loads(TG.calibrate(fetch=fetch)["evidence"])
    assert ev["rupees"] == pytest.approx(166.0) and len(who) > 1 and threading.get_ident() not in who
    assert marks == {TG.COST_MARK}, marks


def test_an_exam_that_was_paid_is_never_paid_again_for_the_same_judge(monkeypatch):
    """The step of calibrate.yml runs at each proof of the film judge: the second time it answers with the row there is. A run its clock or money ended may be begun again by hand."""
    fetch = _world(monkeypatch); monkeypatch.setattr(TG, "_spent_inr", lambda: 1.0); n = []; real = TG._ask
    monkeypatch.setattr(TG, "_ask", lambda *a, **k: (n.append(1), real(*a, **k))[1])
    clock = TG.CLOCK_STOP_S; monkeypatch.setattr(TG, "CLOCK_STOP_S", -1); row = TG.calibrate(fetch=fetch); assert row["status"] == "fail" and "clock" in json.loads(row["evidence"])["why"] and n == []
    monkeypatch.setattr(TG, "CLOCK_STOP_S", clock); row = TG.calibrate(fetch=fetch); assert row["status"] == "pass" and len(n) == 166
    again = TG.calibrate(fetch=lambda ids: pytest.fail("the titles were read again")); assert len(n) == 166 and again["evidence"] == row["evidence"] and len(TG._rows(TG.CALIBRATED)) == 2
    monkeypatch.setattr(TG, "PASS_MARK", TG.PASS_MARK - 1); TG.calibrate(fetch=fetch); assert len(n) == 332      # another judge is another exam


def test_with_fewer_pairs_to_read_than_the_mark_nothing_is_paid(monkeypatch):
    T = TG.titles([i for p in TG.PAIRS for i in p])                                               # offline stand-ins: no service is asked
    assert len(T) == 80 and all(isinstance(v, str) and v for v in T.values())
    gone = dict(T); [gone.pop(i) for p in TG.PAIRS[:14] for i in p]; gone[TG.PAIRS[15][0]] = "  "  # fourteen pairs gone, and one title empty
    monkeypatch.setattr(TG, "_score", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a run that cannot reach its mark pays nothing")))
    row = TG.calibrate(fetch=lambda ids: gone)
    assert row["status"] == "fail" and json.loads(row["evidence"])["why"] == "only 25 of 40 pairs have both titles to read"
    row = TG.calibrate(fetch=lambda ids: (_ for _ in ()).throw(RuntimeError("quota")))
    assert row["status"] == "fail" and json.loads(row["evidence"])["why"] == "the titles could not be read"


# ---- the bank, the pick ------------------------------------------------------------------------------------------------------------------
def _bench(*prem, status="READY"):
    from whatifs import premise as PRM
    rows = [dict(PRM._bench_row({"premise": p, "headline": "What If " + p.title(), "family": "awe", "ptype": "physical", "combined": 9 - k}, "test"), status=status) for k, p in enumerate(prem)]
    core.store().append("Premise_Bench", rows); return rows

def _verdict(premise, status):
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": TG.pid(premise), "stage": TG.STAGE, "feature": TG.VERDICT, "status": status,
                                            "evidence": json.dumps({"version": TG.version(), "fp": ""}), "promise": ""}])


def test_bank_lists_only_passed_unused_premises(monkeypatch):
    _calib("pass"); monkeypatch.setattr(TG, "_ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the bank reads; it never pays")))
    _bench("the ocean leaves", "the moon falls", "the sky turns", "the wind stops"); _bench("the sun blinks", status="USED")
    _verdict("the ocean leaves", "pass"); _verdict("the moon falls", "fail"); _verdict("the sun blinks", "pass")       # used: passed, but no longer on the bench
    _verdict("the wind stops", "pass"); _verdict("the wind stops", "fail")                                           # its NEWEST row decides
    assert [b["premise"] for b in TG.bank("short")] == ["the ocean leaves"]                                           # "the sky turns" was never judged
    assert TG.pid("the ocean leaves").startswith("P:") and len(TG.pid("the ocean leaves")) == 12 and TG.pid("The Ocean  leaves ") == TG.pid("the ocean leaves")


def test_the_pick_takes_only_what_the_gate_passed_once_it_is_proven(monkeypatch, setting):
    from whatifs import shorts2 as SH
    _bench("your roblox house floods", "the ocean leaves", "the moon falls")
    monkeypatch.setattr(TG, "_ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("an unproven judge is never paid")))
    assert SH.pick_topic()["premise"] == "your roblox house floods"                                # JOB 34 Z7: never proven - the gate holds nothing, the bench's own order picks
    assert [r["status"] for r in _words()] == [TG.ADVICE] and SH.pick_topic()["premise"] == "your roblox house floods" and len(_words()) == 1      # its word, once
    _calib("pass"); calls = _model(monkeypatch, score=lambda c: 3 if "moon" in c["first20"] else 7)
    t = SH.pick_topic()
    assert t["premise"] == "the ocean leaves" and len(calls) == TG.RUNS                            # the stay-away topic fell at step 0 (free); the next was judged, topic only
    assert SH.pick_topic()["premise"] == "the ocean leaves" and len(calls) == TG.RUNS              # a judged premise is never paid twice
    _verdict("the ocean leaves", "fail")                                                           # its first line failed later: never picked again
    assert SH.pick_topic() is None                                                                 # ... and the last one fails too: nothing is made, he is shown nothing
    assert [r["status"] for r in core.store().rows("Feature_Ledger") if r.get("episode_id") == TG.pid("the moon falls")] == ["fail"]


def test_one_pick_pays_for_at_most_three_judgements(monkeypatch):
    from whatifs import shorts2 as SH
    _bench("the ocean leaves", "the moon falls", "the sky turns", "the wind stops", "the sun blinks"); _calib("pass")
    calls = _model(monkeypatch, score=lambda c: 7 if "blinks" in c["first20"] else 2)
    assert SH.pick_topic() is None and len(calls) == TG.PICK_MOST * TG.RUNS == 6                   # three fails paid for: this pick ends
    assert SH.pick_topic()["premise"] == "the sun blinks" and len(calls) == 5 * TG.RUNS           # the next pick goes on where it stopped


# ---- the voiced line is the judged line --------------------------------------------------------------------------------------------------
def _sc(first, rest="It took nine minutes."): return {"title": TITLE, "beats": [{"line": first}, {"line": rest}]}


def test_the_voiced_first_line_is_the_judged_one(monkeypatch, tmp_path):
    from whatifs import shorthook as SHH, shorts2 as SH, voice as V
    _calib("pass"); calls = _model(monkeypatch); monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])
    bought = []; monkeypatch.setattr(V, "narrate", lambda *a, **k: (bought.append(1), (_ for _ in ()).throw(RuntimeError("the voice was asked")))[1])
    topic = {"premise": "the ocean leaves"}
    sc = _sc(LINE)
    SHH.pre_voice(sc, "A", "SHX1", (), "", topic)                                                  # judged right before its voice
    assert len(calls) == TG.RUNS and TG.voice_guard(LINE, "SHX1") is None
    SHH.pre_voice(sc, "A", "SHX1", (), "", topic); SHH.pre_voice(_sc(LINE, "A changed second line."), "A", "SHX1", (), "", topic)
    assert len(calls) == TG.RUNS                                                                   # the same first 20 words: the judged card, not paid again
    new = LINE.replace("ocean", "river")
    with pytest.raises(TG.Mismatch): TG.voice_guard(new, "SHX1")                                   # one of the first 20 words changed after the judge
    with pytest.raises(TG.Mismatch): SH.voice(_sc(new), "SHX1", str(tmp_path))                     # ... so the voice step buys nothing
    assert bought == []
    SHH.pre_voice(_sc(new), "A", "SHX1", (), "", topic)                                            # the rewrite goes back through the judge before a voice is paid
    assert len(calls) == 2 * TG.RUNS and TG.voice_guard(new, "SHX1") is None
    with pytest.raises(TG.Mismatch): TG.voice_guard(LINE, "SHX1")                                  # the older line is no longer the judged one
    with pytest.raises(SHH.FreeHeld) as e: SHH.pre_voice(_sc(TG.REJECTED[2]), "A", "SHX1", (), "", topic)
    assert "topic_gate" in str(e.value)                                                            # a line the judge fails is held before its voice
    with pytest.raises(TG.Mismatch): TG.voice_guard(TG.REJECTED[2], "SHX1")
    with pytest.raises(TG.Mismatch): TG.voice_guard(LINE, "SHX2")                                  # another Short was never judged
    assert SHH.topic_held(_sc(new), "SHX1", topic) == [] and SHH.topic_held(_sc(TG.REJECTED[0]), "SHX1", topic)[0][0] == "topic_gate"
    monkeypatch.setattr(TG, "_ask", lambda *a, **k: None)
    assert SHH.topic_held(_sc("You open the door and the street is gone."), "SHX3", topic)[0][0] == "topic_void"      # no answer: nothing is voiced unjudged


def test_before_it_is_proven_the_voice_step_is_as_it_was(monkeypatch):
    from whatifs import shorthook as SHH
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: []); monkeypatch.setattr(TG, "_ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("never paid")))
    assert TG.voice_guard(LINE, "SHX1") is None and SHH.pre_voice(_sc(LINE), "A", "SHX1", (), "", {"premise": "p"})
    sc = _sc(ROBLOX)                                                                               # JOB 34 Z7: not proven - nothing is held before the voice; its word is written
    assert SHH.topic_held(sc, "SHX1", {"premise": "p"}) == [] and SHH.pre_voice(sc, "A", "SHX1", (), "", {"premise": "p"}) is sc
    r = _words(); assert [x["status"] for x in r] == [TG.ADVICE] and json.loads(r[0]["evidence"])["episode"] == "SHX1", r
    _calib("pass"); _model(monkeypatch)
    with pytest.raises(SHH.FreeHeld) as e: SHH.pre_voice(sc, "A", "SHX1", (), "", {"premise": "p"})      # proven: step 0 holds the same line before its voice
    assert "topic_gate" in str(e.value) and "Roblox" in str(e.value)


# ---- the door, the cost, the workflow, the spacing ---------------------------------------------------------------------------------------
def test_the_door_asks_the_topic_gate_only_once_it_is_proven(monkeypatch):
    from whatifs import publicdoor as PD, notify as NT
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (True, "the film judge is calibrated"))
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long", "compilation", "produce"))          # C2 (22 Dec): the topic gate's part of the question - every kind asked here has its judge (tests/test_c2_long_stop.py: the kinds that have none)
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append((kind, text, k.get("dedupe_key"))))
    assert PD.may_start("short")[0]                                                                # never checked: not asked (D5)
    _calib("fail"); assert PD.may_start("short")[0] and not sent                                   # checked and not proven: still not asked
    _calib("pass"); assert PD.may_start("short")[0] and PD.may_start("long")[0]
    _calib("fail")
    ok, why = PD.may_start("short")
    assert ok is False and why == "the topic gate's newest calibration did not pass" and PD.may_start("long")[0] is False
    assert len(sent) == 2 and sent[0][0] == "judge_void" and "topic" in sent[0][1] and sent[0][2] == PD.VOID_KEY + "|topic"
    _calib("pass", version="an older judge"); assert PD.may_start("short") == (False, "the topic gate changed since its last calibration")
    assert PD.may_start("compilation")[0] and PD.may_start("produce")[0]                           # a kind that voices no new first line is not the topic gate's
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (False, "the film judge is not calibrated yet"))
    assert PD.may_start("short") == (False, "the film judge is not calibrated yet")                # the film judge's answer comes first


def test_its_calls_are_a_line_of_the_one_cost_model_once_it_is_proven(setting):
    from whatifs import costguard as CG
    setting("USD_INR", "99")
    was = CG.lines("short", fmt="D")
    assert "topic_gate" not in [l["key"] for l in was]
    _calib("pass")
    now = CG.lines("short", fmt="D"); mine = [l for l in now if l["key"] == "topic_gate"]
    assert len(mine) == 1 and mine[0]["n"] == 1 and mine[0]["inr"] == TG.EST_INR and [l for l in now if l["key"] != "topic_gate"] == was


def test_the_proving_run_is_a_step_of_the_judges_one_hand_started_workflow():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); steps = wf["jobs"]["calibrate"]["steps"]
    mine = [s for s in steps if str(s.get("run", "")).startswith("python -m whatifs.topicgate calibrate")]
    assert len(mine) == 1 and steps.index(mine[0]) == len(steps) - 2                               # right before the film judge's own step, which stays last
    assert mine[0].get("continue-on-error") is True and mine[0].get("timeout-minutes") == 15       # it can never stop or starve the film judge's run
    assert TG.CLOCK_STOP_S <= 12 * 60 and "40 title pairs" in mine[0]["name"] and set(wf[True]) == {"workflow_dispatch"}
    env = wf["jobs"]["calibrate"]["env"]
    assert "ANTHROPIC_KEY" not in env and TG.JUDGE_ROLE == "board_g"                               # the run's model is on the key the workflow already holds


def test_the_command_line_writes_one_row_and_never_fails_the_job(monkeypatch, capsys):
    import runpy, signal, sys
    monkeypatch.setattr(signal, "signal", lambda s, h: None); monkeypatch.setattr(sys, "argv", ["topicgate", "calibrate"])
    with pytest.raises(SystemExit) as e: runpy.run_module("whatifs.topicgate", run_name="__main__")
    assert e.value.code == 0
    rows = [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == TG.STAGE and r.get("feature") == TG.CALIBRATED]
    assert len(rows) == 1 and rows[0]["episode_id"] == TG.CALIB_ID and rows[0]["status"] in ("pass", "fail")


def test_spacing_is_five_hours():
    """L43 (25 Dec 2026; it was 4: G24b): two owed Shorts are at least 5 hours apart - gap = max(5.0, 24 x days left / owed)."""
    import datetime as dt
    from whatifs import makeup as MU
    assert MU.OWED_GAP_MIN_H == 5
    last_day = dt.datetime(2026, 12, 31, 3, 0, tzinfo=dt.timezone.utc)                             # the month's last India day
    assert MU.owed_gap(last_day, 1) == 5.0 and MU.owed_gap(last_day, 9) >= 5.0
    mid = dt.datetime(2026, 12, 21, 3, 0, tzinfo=dt.timezone.utc)                                  # 11 India days left
    assert MU.owed_gap(mid, 5) == pytest.approx(24.0 * 10 / 5) and MU.owed_gap(mid, 400) >= 5.0
