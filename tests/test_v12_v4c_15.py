"""v12 V4c step 15 - B-TREASURY II (owner's item 157 (3)-(6)): ONE recharge advice a month in the morning message (once more for a breakout, never a third) that says what a top-up
buys and never names auto-reload; it replaces the two Top-up reminder e-mails while RECHARGE_ADVICE_ON; a credit ending inside 14 days with unplanned money is one morning line a
week; the monthly savings hunt opens no ticket on a role that writes what viewers see or hear, and a cheaper judge needs its exam on a Claude chain and an experiment arm.
Fake judges, planted Cost_Log / Gold / Exams rows, a fixed clock passed in (no wall clock, no unseeded randomness), no keys, no network."""
import datetime as dt
import json
import re
import pytest
from whatifs import core, models as M, governor as G, notify as NT
from whatifs.core import iso
from whatifs.org import exam as EX, finance as FIN
from whatifs.org import execute as EXE, memos as MEM, levers as LV

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=UTC)               # a fixed Friday, day 10 of the line below: 20 days left
LINE = [{"usd": 200, "from": "2026-12-01", "until": "2026-12-31"}]      # 200 x 99 = Rs 19,800
PROVIDERS = [{"provider": "fal", "balance_usd": 20.0, "runway_days": 10.0}, {"provider": "anthropic", "balance_usd": 30.0, "runway_days": 20.0}]


def _open(setting, monkeypatch, lines=LINE, now=NOW, extra=None, stub=True):
    """The lanes open (the CEO on, the switch on, one line, his true zero confirmed) and the advice on (the older tests run with it off)."""
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: now)
    for k, v in {"STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE", "CREDIT_TRUE_ZERO_OK": "TRUE", "USD_INR": "99", "CREDIT_FLOOR_INR": "2970",
                 "CLAUDE_CREDIT_LINES": json.dumps(lines), "CLAUDE_CREDIT_USD_MONTH": "200", "CLAUDE_CREDIT_FROM": lines[0]["from"],
                 "CLAUDE_CREDIT_UNTIL": lines[0]["until"], "CREDIT_COVER_MONTH_MAX_INR": "3300", "EXAM_ON": "TRUE", "RECHARGE_ADVICE_ON": "TRUE",
                 "CREDIT_WIDE_CALLS_DAY": "500", **(extra or {})}.items(): setting(k, v)
    if stub: monkeypatch.setattr(FIN, "_providers", lambda: [dict(p) for p in PROVIDERS])
    FIN.forget()


def kind_rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def drow(tab, **kw):
    r = {c: "" for c in core.TABS[tab]}; r.update(kw); return r


def _cost(role, inr, ts=None, basis="measured", item=None):
    core.store().append("Cost_Log", [drow("Cost_Log", ts=ts or iso(NOW), item=item or role, role=role, inr=str(inr), basis=basis)])


def _pairs(n, card="t"):
    core.store().append("Gold", [{"id": f"{card}-ai_phrase-{k}", "card": card, "flaw": "ai_phrase", "good": f"G{k} fine text", "bad": f"G{k} fine text delve",
                                  "source_ref": f"r{k}", "planted_by": "code", "created": "2026-12-01T00:00:00Z", "state": "live"} for k in range(n)])


def _exam_row(card, score, ts, chain="", judge="jury_claude:sonnet:x"):
    core.store().append("Exams", [{"id": f"{card}-{ts}-{chain}", "card": card, "judge": judge, "chain": chain, "pairs": 100, "right_both": 80, "right_one": 1,
                                   "score_pct": score, "score_code_pct": score, "by_flaw": "{}", "by_pair": "{}", "cost_inr": 0, "ts": ts}])


def _card(monkeypatch, ask, judge="jury_claude", card="t", source=None):
    monkeypatch.setattr(EX, "CARDS", {card: {"judge": judge, "source": source or (lambda st: []), "ask": ask, "sig": lambda: "fake-prompt"}})


def _wrong_on(chain_name, calls=None):
    """A fake judge that reads every flaw right, except when it is asked in the role of the chain examined (then it never sees the flaw)."""
    def ask(a, b, ep, role):
        if calls is not None: calls.append(role)
        return "first" if (role == chain_name or "delve" not in a) else "second"
    return ask


def _cheaper(role):
    present = M.route(role)[0]; i = FIN.CLAUDE_LADDER.index(present)
    return present, FIN.CLAUDE_LADDER[i + 1]


def tickets(out): return [m for m in out["memos"] if m["type"] == "ticket"]


def test_one_advice_a_month_in_the_morning_message(setting, monkeypatch):
    _open(setting, monkeypatch)
    monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 1500.0); monkeypatch.setattr(G, "short_inr", lambda *a, **k: 200.0)
    told = FIN.morning(NOW)
    assert len(told) == 1         # the first advice of December is told and the month is marked
    assert core.S("ADVICE_MONTH") == "2026-12" and len(kind_rows("advice")) == 1 and kind_rows("advice")[0]["tier"] == "week"
    assert "Rs " in told[0] and "long videos" in told[0] and "Shorts" in told[0] and told[0].endswith("An aim, not a promise.")
    assert "Suggested top-up: fal Rs 6,000, which is 4 long videos or 30 Shorts at today's estimates" in told[0] and "the credit line ends 2026-12-31" in told[0]          # F8: the provider and the amount; "or", floored
    assert FIN.advice(NOW + dt.timedelta(days=1)) == "" and FIN.morning(NOW + dt.timedelta(days=5)) == []          # the same month: nothing more
    assert len(kind_rows("advice")) == 1
    nxt = NOW + dt.timedelta(days=31); assert FIN.advice(nxt) != "" and len(FIN.morning(nxt)) == 1 and core.S("ADVICE_MONTH") == "2027-01" and len(kind_rows("advice")) == 2
    setting("RECHARGE_ADVICE_ON", "FALSE"); assert FIN.morning(nxt + dt.timedelta(days=40)) == []          # the switch off: no advice is written


def test_once_more_when_a_breakout_needs_fuel_and_never_a_third(setting, monkeypatch):
    _open(setting, monkeypatch)
    assert len(FIN.morning(NOW)) == 1 and FIN.morning(NOW) == []                       # the month's first advice, told once
    assert FIN.advice(NOW) == "" and FIN.advice(NOW, fuel=True) != ""                    # a breakout that needs fuel: once more
    assert len(FIN.morning(NOW, fuel=True)) == 1 and core.S("ADVICE_BREAKOUT_MONTH") == "2026-12" and len(kind_rows("advice")) == 2
    assert FIN.advice(NOW, fuel=True) == "" and FIN.morning(NOW, fuel=True) == [] and len(kind_rows("advice")) == 2          # never a third
    assert FIN.advice(NOW + dt.timedelta(days=31), fuel=True) != ""                      # next month starts again


def test_the_advice_never_names_auto_reload(setting, monkeypatch):
    _open(setting, monkeypatch)
    for text in (FIN.advice(NOW), FIN.advice(NOW, fuel=True)):
        low = text.lower()
        assert text and not any(w in low for w in ("reload", "auto-", "automatic", "automatically", "recharge on its own")) and text.endswith("An aim, not a promise.")
        assert not any(w in low for w in ("guarantee", "will earn", "will pay back", "promise you"))


def test_the_email_reminder_is_retired_with_the_switch_on_and_stands_with_it_off(setting, monkeypatch):
    from whatifs import manage as MG, publish as PUB
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, html, *a, **k: (mails.append((str(subject), str(html))), True)[1])
    monkeypatch.setattr(G, "runway_days", lambda prov: 2.0); monkeypatch.setattr(G, "gemini_left_usd", lambda: 0.5)          # every provider about to run out
    setting("AUTO_RELOAD_ON", "FALSE"); setting("RECHARGE_ADVICE_ON", "TRUE")
    monkeypatch.setattr(MG, "now_utc", lambda: NOW)          # the month of the fixed clock, never the wall clock
    setting("ADVICE_MONTH", ""); MG.money_check(); assert [s for s, h in mails if s == "Top-up reminder"]          # R-A: the switch is on but no advice was told this month: the mail stands
    mails.clear(); setting("ADVICE_MONTH", "2026-12")          # the advice of the month of NOW is told
    MG.money_check(); assert not [s for s, h in mails if s == "Top-up reminder"]          # on: the advice replaces both mails
    setting("AUTO_RELOAD_ON", "TRUE"); MG.money_check(); assert not [s for s, h in mails if s == "Top-up reminder"]          # (also the auto-reload branch's mail)
    setting("RECHARGE_ADVICE_ON", "FALSE"); setting("AUTO_RELOAD_ON", "FALSE"); mails.clear()
    MG.money_check(); assert [s for s, h in mails if s == "Top-up reminder"]          # off: the mail as built
    mails.clear(); setting("RECHARGE_ADVICE_ON", "TRUE"); setting("BUDGET_MAIL_MONTH", "")
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (False, "the month's cap is reached")); assert MG._produce_slot([]) is None
    assert [s for s, h in mails if s == "Monthly budget reached"]          # money about to STOP is still the alarm B-OWNER made
    assert NT.klass("money_stop") == NT.ALARM and NT.klass("advice") == NT.INFORM and NT.klass("credit_expiry") == NT.INFORM
    assert NT.klass("expiry") == NT.CARD and NT.group("expiry") == "needs" and NT.group("credit_expiry") == "money" and NT.group("advice") == "money"          # R1: the caretaker's card kind "expiry" is not re-added as an inform kind


def test_an_expiry_inside_14_days_is_one_morning_line_a_week(setting, monkeypatch):
    _open(setting, monkeypatch)
    assert FIN.expiring(NOW) == []                                                                   # 20 days left: not yet
    thu = dt.datetime(2026, 12, 17, 6, 0, tzinfo=UTC); sat = dt.datetime(2026, 12, 19, 6, 0, tzinfo=UTC); nxt_thu = dt.datetime(2026, 12, 24, 6, 0, tzinfo=UTC)
    e = FIN.expiring(thu); assert len(e) == 1 and e[0]["text"] == "Claude credit of Rs 19,800 ends on 31 Dec 2026: Rs 16,830 of it has no planned use."
    FIN.morning(thu); FIN.morning(sat); assert len(kind_rows("credit_expiry")) == 1                    # the same ISO week: one line
    FIN.morning(nxt_thu); assert len(kind_rows("credit_expiry")) == 2                                 # the next week: one more
    assert FIN.expiring(dt.datetime(2027, 1, 2, 6, 0, tzinfo=UTC)) == []                             # an ended line is no line
    setting("CREDIT_FLOOR_INR", "999999"); FIN.forget(); assert FIN.expiring(thu) == []               # no money left unplanned: no line


def test_the_hunt_opens_no_ticket_on_a_creative_role(setting, monkeypatch):
    _open(setting, monkeypatch); calls = []; _pairs(100); _exam_row("t", 80.0, "2026-12-05T00:00:00Z")
    _card(monkeypatch, _wrong_on("none", calls), judge="writer")                                    # a card whose judge is the creative role "writer" (no production card is)
    monkeypatch.setattr(EX, "run", lambda *a, **k: (calls.append("run"), {"score_code_pct": 80.0})[1])
    _cost("writer", 5000)                                                                           # the largest line of the month, on a role that writes what viewers see
    _cost("jury_claude", 10)
    out = FIN.hunt(NOW, core.store())
    assert out["facts"][0]["role"] == "writer" and tickets(out) == [] and calls == []               # no ticket, no exam call
    assert not any("writer" in m["subject"] and m["type"] == "ticket" for m in out["memos"])


def test_a_cheaper_judge_needs_the_exam_and_an_arm(setting, monkeypatch):
    _open(setting, monkeypatch); present, cand = _cheaper("jury_claude"); calls = []
    _pairs(100); _exam_row("t", 100.0, "2026-12-05T00:00:00Z"); _cost("jury_claude", 900)
    _card(monkeypatch, _wrong_on("none", calls))
    setting("CREDIT_WIDE_ON", "FALSE"); FIN.forget()                                                # the wide lanes closed: it does not run and the line says so
    out = FIN.hunt(NOW, core.store())
    assert tickets(out) == [] and calls == [] and "closed" in out["line"] and not [r for r in EX._exams("t") if r.get("chain")]
    setting("CREDIT_WIDE_ON", "TRUE"); FIN.forget()                                                 # open: the exam of the cheaper chain runs on the 100 pairs (200 calls)
    out = FIN.hunt(NOW, core.store()); t = tickets(out)
    assert len(t) == 1 and len(calls) == 200 and set(calls) == {cand} and "inside the margin" in out["line"]          # equal score: inside the margin
    b = t[0]["body"]; assert t[0]["to_depts"] == ["D12"] and b["lever_class"] == "C" and b["value"] == {"jury_claude": cand} and "holdout" in b["acceptance_test"]
    assert b["decision_ref"] == "HUNT-t-202612" and b["rollback"] and [r["chain"] for r in EX._exams("t") if r.get("chain")] == [cand]
    FIN.hunt(NOW + dt.timedelta(days=2), core.store()); assert len(calls) == 200                    # the month's exam of that chain is read, never run twice
    nxt = NOW + dt.timedelta(days=31); _exam_row("t", 100.0, "2027-01-05T00:00:00Z"); core.store().append("Cost_Log", [drow("Cost_Log", ts=iso(nxt), item="jury_claude", role="jury_claude", inr="900", basis="measured")])
    setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2027-01-01", "until": "2027-01-31"}])); setting("CLAUDE_CREDIT_FROM", "2027-01-01"); setting("CLAUDE_CREDIT_UNTIL", "2027-01-31")
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: nxt)
    FIN.forget(); _card(monkeypatch, _wrong_on(cand, calls)); out = FIN.hunt(nxt, core.store())      # the candidate's chain reads no flaw: score 0 against 100
    assert tickets(out) == [] and "outside the margin" in out["line"]                                 # outside the margin: no ticket
    with pytest.raises(ValueError, match="not a Claude chain"):                                      # a candidate that starts on Gemini: refused by exam.run itself
        n_calls, n_rows = len(calls), len(core.store().rows("Cost_Log")); EX.run("t", nxt, chain="critic")
    assert len(calls) == n_calls and len(core.store().rows("Cost_Log")) == n_rows                    # and no call is counted


HR = dt.timedelta(hours=1)


def _texts(n, tag="S"):
    """Plain source texts of a card: the holdout of a ladder arm is planted from them by code (CR-R5 R1)."""
    return [f"{tag}{k} the river town kept its stone records for {k} years. Nobody in the valley moved the stones again. The mayor wrote it down." for k in range(n)]


def _knows(goods, wrong_role=None, miss=()):
    """A fake judge that tells every pair right (the good side is a source text or a 'fine text' without 'delve'), except in the role wrong_role and on a pair
    whose good side is in miss (then it reads the pair the wrong way round)."""
    def ask(a, b, ep, role):
        ok = "first" if (a in goods or ("fine text" in a and "delve" not in a)) else "second"
        return ("second" if ok == "first" else "first") if (role == wrong_role or a in miss or b in miss) else ok
    return ask


def _ladder_arm(setting, monkeypatch, texts=40, base=100.0, routes=None, expect="applied"):
    """RULING_R5 + CR-R5: the hunt's own ticket for jury_claude (100 pairs, a base exam of the present chain, the chain exam inside the margin, 4 calls of Rs 900
    before the change), written as a memo and handed to the engine one hour later; the card's source holds `texts` texts for the holdout.
    -> (ticket id, present chain, candidate chain, the hour of the change, the source texts)."""
    _open(setting, monkeypatch)
    if routes: setting("MODEL_ROUTES", json.dumps(routes))
    present, cand = _cheaper("jury_claude"); T = NOW + HR; goods = _texts(texts)
    _pairs(100); _exam_row("t", base, "2026-12-05T00:00:00Z", judge=f"jury_claude:{present}:x")
    for d in (1, 2, 3, 4): _cost("jury_claude", 900, ts=iso(NOW - dt.timedelta(days=d)))
    _card(monkeypatch, _knows(goods), source=lambda st: goods)
    w = MEM.write(tickets(FIN.hunt(NOW, core.store()))[0])
    assert EXE.apply(MEM.get(w["id"]), now=T) == expect
    return w["id"], present, cand, T, goods


def _holdout(T):
    return [r for r in core.store().rows("Gold") if r.get("created") == iso(T) and r.get("state") == "live"]


def test_a_ladder_arm_plans_applies_and_writes_a_saving(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store(); saving = lambda: [r for r in st.rows("Decisions") if r.get("rule") == "SAVING"]
    row = EXE._get(tid, st)
    assert row["state"] == "applied" and row["target"] == "MODEL_ROUTES" and row["need"] == "10" and row["undo"] == [{"op": "route_back", "role": "jury_claude"}]
    assert M._json_setting("MODEL_ROUTES") == {"jury_claude": cand} and M.route("jury_claude")[0] == cand and present != cand
    hold = _holdout(T); assert len(hold) == 10 and all(r["planted_by"] == "code" for r in hold)          # CR-R5 R1: the holdout is planted at apply, by code
    for k in range(4): _cost("jury_claude", 300, ts=iso(T + HR * (k + 1)))                    # after the change: 4 calls of Rs 300 against 4 of Rs 900 before it
    st.append("Cost_Log", [drow("Cost_Log", ts=iso(T + 5 * HR), item="exam", role="jury_claude", inr="500", basis="measured", episode_id=f"{FIN.WIDE_PREFIX}-exam-t.0")])
    _cost("immersion", 5000, ts=iso(NOW - dt.timedelta(days=2))); _cost("immersion", 5000, ts=iso(T + 2 * HR))      # CR-R5 F8: another role's calls
    _cost("jury_claude", 9000, ts=iso(T + 3 * HR), basis="summary"); _cost("jury_claude", 9000, ts=iso(NOW - dt.timedelta(days=40)))   # a summary row; a row older than 28 days
    EXE.reconcile(now=T + 2 * HR); assert EXE._get(tid, st)["state"] == "applied" and saving() == []     # no exam under the new route yet: it waits
    EX.run("t", T + 6 * HR)                                                                   # the card's scheduled exam under the new route: 100 seen pairs + 10 holdout pairs
    real = EXE._save; boom = []
    def once(st_, row_, now_, **kw):
        if kw.get("state") == "verified" and not boom: boom.append(1); raise RuntimeError("the tick died after the SAVING row")
        return real(st_, row_, now_, **kw)
    monkeypatch.setattr(EXE, "_save", once)
    EXE.reconcile(now=T + 7 * HR); assert EXE._get(tid, st)["state"] == "applied" and len(saving()) == 1 and boom      # CR-R5 R3: the tick died between the two writes
    assert EXE.reconcile(now=T + 9 * HR)["moved"] == {tid: "applied -> verified"}
    assert len(saving()) == 1 and saving()[0]["state"] == "verified" and saving()[0]["id"] == "SAV-" + tid and saving()[0]["ticket"] == tid    # the guard: still ONE row
    n = json.loads(saving()[0]["numbers"]); assert n["saved_inr"] == 2400.0 and n["calls_before"] == 4 and n["calls_after"] == 4 and n["source"] == "finance"
    assert " on 10 holdout pairs" in EXE._get(tid, st)["proof"] and FIN.savings(T + 9 * HR)["cheaper_model"] == 2400.0          # CR-R5 C1-92: exactly 10 - a seen pair never counts ("110" must fail)


def test_a_ladder_arm_outside_the_margin_is_rolled_back(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    _card(monkeypatch, _knows(goods, wrong_role="jury_claude"), source=lambda st: goods)         # under the new route the judge role reads every pair the wrong way
    EX.run("t", T + 8 * HR)
    assert EXE.reconcile(now=T + 9 * HR)["moved"] == {tid: "applied -> rolled_back"}
    row = EXE._get(tid, st); assert row["state"] == "rolled_back" and "outside the margin" in row["note"] and " on 10 holdout pairs" in row["note"]
    assert "jury_claude" not in M._json_setting("MODEL_ROUTES") and M.route("jury_claude")[0] == present
    assert not [r for r in st.rows("Decisions") if r.get("rule") == "SAVING"]


def test_a_ladder_arm_refuses_what_k2_forbids(setting, monkeypatch):
    _open(setting, monkeypatch); setting("MODEL_ROUTES", json.dumps({"jury_claude": "opus"})); st = core.store()           # opus now: sonnet is one step down, haiku two
    assert _cheaper("jury_claude") == ("opus", "sonnet") and FIN.CLAUDE_LADDER[3] == "haiku"
    _pairs(100); _card(monkeypatch, _wrong_on("none")); _exam_row("t", 100.0, "2026-12-04T00:00:00Z", judge="jury_claude:opus:x"); _exam_row("t", 90.0, "2026-12-05T00:00:00Z")
    _exam_row("t", 100.0, "2026-12-10T00:00:00Z", chain="haiku")                              # a fine exam of the chain two steps down: the ladder rule alone must refuse it
    def refused(frm, value, why):
        with pytest.raises(EXE.Refused, match=why): EXE.route_case(frm, value, st, NOW)
    refused("D11", {"immersion": "sonnet"}, "only a judge role")                              # not a judge: the writer's and the packager's roles never move down
    refused("D11", {"jury_claude": "haiku"}, "from opus, not to haiku")                       # two steps down
    refused("D11", {"jury_claude": "critic"}, "from opus, not to critic")                     # not a Claude chain
    refused("D5", {"jury_claude": "sonnet"}, "not by D5")                                     # only Finance or the Council propose it
    refused("D11", {"jury_claude": "sonnet"}, "no exam of sonnet against opus")               # no chain exam of that chain: no case
    _exam_row("t", 100.0, "2026-10-01T00:00:00Z", chain="sonnet")
    refused("D11", {"jury_claude": "sonnet"}, "no exam of sonnet against opus")               # an exam older than EXAM_EVERY_D days is no case either
    _exam_row("t", 50.0, "2026-12-10T00:00:00Z", chain="sonnet")
    refused("D11", {"jury_claude": "sonnet"}, "outside EXAM_SWAP_MARGIN")                     # 50 against 100
    _exam_row("t", 97.0, "2026-12-11T00:00:00Z", chain="sonnet")                              # the control: the newest exam is exactly on the margin (3 points) - a case
    c = EXE.route_case("C", {"jury_claude": "sonnet"}, st, NOW)
    assert (c["role"], c["chain"], c["present"], c["card"], c["base_pct"]) == ("jury_claude", "sonnet", "opus", "t", 100.0)
    assert "MODEL_ROUTES" not in LV.LEVERS                                                    # a ladder change is never a setting: only an arm with a holdout moves it


def test_a_holdout_never_replants_a_text_the_exam_used(monkeypatch):
    """RUL-M3G / CR-R5 R1 (V4c-B122): a source text already in the card's Gold rows is never planted again - the holdout holds only pairs the exam never saw."""
    texts = [f"What if the Moon stopped turning on day {k}: the tides freeze, the night side cools and the coasts wait for water that never comes." for k in range(3)]
    monkeypatch.setitem(EX.CARDS["premise"], "source", lambda st: list(texts))
    st = core.store(); first = EX.plant_holdout("premise", 2, st, NOW); second = EX.plant_holdout("premise", 5, st, NOW)
    refs = [r["source_ref"] for r in st.rows("Gold") if r.get("card") == "premise" and r.get("good") in texts]
    assert len(refs) == len(set(refs)) == 3 and not set(first) & set(second), (refs, first, second)

def test_a_ladder_arm_without_a_holdout_source_is_refused(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch, texts=12, expect="refused"); st = core.store()
    row = EXE._get(tid, st); assert row["state"] == "refused" and "gave 9 of 10 new code-planted holdout pairs" in row["note"]
    assert "jury_claude" not in M._json_setting("MODEL_ROUTES") and M.route("jury_claude")[0] == present           # the route never moved


def test_a_ladder_arm_waits_for_its_whole_holdout(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    st.update("Gold", "id", _holdout(T)[0]["id"], {"state": "dropped"})                       # one holdout pair is gone: 9 of the 10 are read
    EX.run("t", T + 6 * HR)
    assert EXE.reconcile(now=T + 7 * HR)["moved"] == {} and EXE._get(tid, st)["state"] == "applied"


def test_a_ladder_arm_whose_exam_never_ran_is_rolled_back_and_says_why(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    EXE.reconcile(now=T + 2 * HR); assert EXE._get(tid, st)["state"] == "applied"
    assert EXE.reconcile(now=T + dt.timedelta(days=29))["moved"] == {tid: "applied -> rolled_back"}
    row = EXE._get(tid, st); assert "the holdout was never read" in row["note"] and "jury_claude" not in M._json_setting("MODEL_ROUTES")


def test_a_ladder_arm_with_no_baseline_writes_no_number(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    for d in (1, 2, 3, 4): st.update("Cost_Log", "ts", iso(NOW - dt.timedelta(days=d)), {"ts": iso(NOW - dt.timedelta(days=40))})   # every call before the change is older than 28 days: no baseline
    _cost("jury_claude", 300, ts=iso(T + HR)); EX.run("t", T + 6 * HR)
    assert EXE.reconcile(now=T + 7 * HR)["moved"] == {tid: "applied -> verified"}
    sav = [r for r in st.rows("Decisions") if r.get("rule") == "SAVING"]
    assert len(sav) == 1 and sav[0]["state"] == "unmeasured" and "saved_inr" not in json.loads(sav[0]["numbers"]) and "saving NOT measured" in sav[0]["why"]
    assert "saving not measured" in EXE._get(tid, st)["proof"] and FIN.savings(T + 7 * HR)["cheaper_model"] == 0.0


def test_a_cheaper_chain_that_costs_more_is_rolled_back(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    for k in range(4): _cost("jury_claude", 1000, ts=iso(T + HR * (k + 1)))                   # 4 calls of Rs 1000 against Rs 900 a call before
    EX.run("t", T + 6 * HR)
    assert EXE.reconcile(now=T + 7 * HR)["moved"] == {tid: "applied -> rolled_back"}
    assert "costs more is no saving" in EXE._get(tid, st)["note"] and "jury_claude" not in M._json_setting("MODEL_ROUTES")
    assert not [r for r in st.rows("Decisions") if r.get("rule") == "SAVING"]


def test_a_ladder_arm_inside_the_margin_on_its_holdout_is_verified(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch, base=92.0); st = core.store()
    _card(monkeypatch, _knows(goods, miss={_holdout(T)[0]["good"]}), source=lambda st: goods)   # the judge misses ONE holdout pair: 9 of 10 = 90, inside 92 - 3
    EX.run("t", T + 6 * HR)
    assert EXE.reconcile(now=T + 7 * HR)["moved"] == {tid: "applied -> verified"} and "scored 90 on 10 holdout pairs" in EXE._get(tid, st)["proof"]


def test_a_ladder_arm_keeps_other_roles_and_restores_the_old_override(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch, routes={"jury_claude": "opus", "immersion": "opus"}); st = core.store()
    assert (present, cand) == ("opus", "sonnet") and M._json_setting("MODEL_ROUTES") == {"immersion": "opus", "jury_claude": "sonnet"}
    _card(monkeypatch, _knows(goods, wrong_role="jury_claude"), source=lambda st: goods); EX.run("t", T + 6 * HR)
    assert EXE.reconcile(now=T + 7 * HR)["moved"] == {tid: "applied -> rolled_back"}
    assert M._json_setting("MODEL_ROUTES") == {"immersion": "opus", "jury_claude": "opus"} and M.route("jury_claude")[0] == "opus"


def test_a_ladder_arm_changed_by_hand_is_left_to_his_hand(setting, monkeypatch):
    tid, present, cand, T, goods = _ladder_arm(setting, monkeypatch); st = core.store()
    setting("MODEL_ROUTES", json.dumps({"jury_claude": "opus"}))
    assert EXE.reconcile(now=T + 2 * HR)["moved"] == {tid: "applied -> rolled_back"}
    assert "changed by hand" in EXE._get(tid, st)["note"] and M._json_setting("MODEL_ROUTES") == {"jury_claude": "opus"}
    assert not [r for r in st.rows("Decisions") if r.get("rule") == "SAVING"]


def test_a_card_of_30_pairs_makes_no_call_and_says_so(setting, monkeypatch):
    _open(setting, monkeypatch); calls = []; _pairs(30); _exam_row("t", 100.0, "2026-12-05T00:00:00Z"); _cost("jury_claude", 900)
    _card(monkeypatch, _wrong_on("none", calls)); monkeypatch.setattr(EX, "run", lambda *a, **k: (calls.append("run"), {"score_code_pct": 100.0})[1])
    out = FIN.hunt(NOW, core.store())
    assert tickets(out) == [] and calls == [] and "the t set is too small to compare chains: 30 of 100" in out["line"]


def test_a_direct_overhead_call_on_his_money_is_a_memo(setting, monkeypatch):
    lines = [{"usd": 200, "from": "2026-12-08", "until": "2026-12-31"}]
    _open(setting, monkeypatch, lines=lines)
    _cost("premortem", 40, ts="2026-12-02T01:00:00Z"); _cost("premortem", 60, ts="2026-12-03T01:00:00Z")          # before the line opened: direct, at full price, on his money
    _cost("premortem", 500, ts="2026-12-09T01:00:00Z"); _cost("premortem", 500, ts="2026-12-02T02:00:00Z", basis="measured_batch")          # inside the line / a batch: not direct
    _cost("writer", 700, ts="2026-12-02T01:00:00Z")                                                 # a role that is not an overhead role: no memo
    out = FIN.hunt(NOW, core.store()); m = [x for x in out["memos"] if x["dedupe_key"] == "hunt|direct|premortem|2026-12"]
    assert len(m) == 1 and m[0]["from_dept"] == "D11" and m[0]["to_depts"] == ["D12", "C"] and "2 call(s)" in m[0]["body"]["what_failed"] and "Rs 100" in m[0]["body"]["what_failed"]
    assert not [x for x in out["memos"] if x["dedupe_key"].startswith("hunt|direct|writer")]


def test_a_stable_prefix_read_under_the_floor_is_a_memo(setting, monkeypatch):
    _open(setting, monkeypatch)
    core.store().append("Cost_Log", [drow("Cost_Log", ts=iso(NOW), item="auditor", role="auditor", inr="50", basis="measured", cache_read_tok="100", cache_write_tok="900", in_tok="1000")])
    out = FIN.hunt(NOW, core.store()); assert [x["dedupe_key"] for x in out["memos"] if x["dedupe_key"].startswith("hunt|cache|")] == ["hunt|cache|auditor|2026-12"]
    assert out["facts"][0]["cache_pct"] == 5.0 and FIN.hunt_scan(NOW)[0]["role"] == "auditor"


def test_the_judge_roles_are_the_judges_of_the_cards():
    assert set(FIN.JUDGE_ROLES) == {d["judge"] for d in EX.CARDS.values()} and set(FIN.HUNT_DIRECT_ROLES) == {"premortem", "auditor", "features"}
    assert not set(FIN.JUDGE_ROLES) & {"writer", "packager", "director", "showrunner"}          # K2: a role that writes what viewers see or hear is never in it
    assert all(M.starts_on_claude(FIN.CLAUDE_LADDER[i]) for i in range(len(FIN.CLAUDE_LADDER)))          # the ladder holds only Claude chains (K4)
    assert set(FIN.CLAUDE_LADDER) <= set(M.CHAINS)          # R7: every name of the ladder is a chain models.py holds


class _Brief:
    memos = []
    def take(self): pass


def test_a_dry_provider_is_in_the_advice_and_gets_the_top_up(setting, monkeypatch):
    _open(setting, monkeypatch)
    monkeypatch.setattr(FIN, "_providers", lambda: [{"provider": "fal", "balance_usd": 0.0, "runway_days": 0.0, "burn_usd_day": 2.0},
                                                    {"provider": "anthropic", "balance_usd": 50.0, "runway_days": 40.0, "burn_usd_day": 1.25}])
    text = FIN.advice(NOW)
    assert "fal: Rs 0 left, runway empty now" in text and "Suggested top-up: fal Rs 6,000" in text          # R-B: 2 x 30 x 99 = 5,940 -> 6,000, sized on the measured burn


def test_the_gemini_low_line_is_one_morning_line_a_week(setting, monkeypatch):
    _open(setting, monkeypatch); gem = lambda: [r for r in kind_rows("advice") if str(r.get("text")).startswith("Gemini: about $")]
    monkeypatch.setattr(G, "gemini_left_usd", lambda: 0.5)                                         # under GEMINI_LOW_USD (3)
    FIN.morning(NOW); FIN.morning(NOW + dt.timedelta(days=1))                                       # Fri 11 Dec and Sat 12 Dec: one ISO week
    assert len(gem()) == 1 and gem()[0]["text"].startswith("Gemini: about $0.50")
    FIN.morning(NOW + dt.timedelta(days=7)); assert len(gem()) == 2                                 # the next week: one more
    monkeypatch.setattr(G, "gemini_left_usd", lambda: 50.0); FIN.morning(NOW + dt.timedelta(days=14)); assert len(gem()) == 2          # above the line: none


def test_an_unread_provider_is_named_in_the_advice(setting, monkeypatch):
    _open(setting, monkeypatch, stub=False); real = G._balance
    def bal(prov):
        if prov == "fal": raise RuntimeError("the balance cell is unreadable")
        return real(prov)
    monkeypatch.setattr(G, "_balance", bal)
    text = FIN.advice(NOW)
    assert "fal: the balance could not be read today" in text and "anthropic: Rs" in text          # F4: never a silent gap


def test_the_daily_watch_writes_the_advice_and_the_hunt(setting, monkeypatch):
    from whatifs.org import memos as MEM, registry as REG, runner as RUN, strategy as STR
    _open(setting, monkeypatch, lines=[{"usd": 200, "from": "2026-12-08", "until": "2026-12-31"}], extra={"CREDIT_WIDE_ON": "FALSE"})
    _cost("premortem", 40, ts="2026-12-02T01:00:00Z")                                               # one direct overhead call on his money, before the line opened: one hunt memo, no overrun
    out = FIN.watch(_Brief())
    assert len(kind_rows("advice")) == 1 and core.S("ADVICE_MONTH") == "2026-12" and out.output["hunt"]          # F5: the daily watch writes the advice and runs the hunt
    assert [m["dedupe_key"] for m in out.memos] == ["hunt|direct|premortem|2026-12"]
    assert out.output["overruns"] == 0 and out.measures["overrun_memos"] == 0                       # F11: the hunt's memo is no overrun
    monkeypatch.setattr(REG, "PENDING", {k: v for k, v in REG.PENDING.items() if k != "C"})          # R6: the day B6 wires C, a memo to C is a finding (step 10)
    RUN.run("D11", "watch", FIN.watch, now=NOW)                                                     # the runner's own clock is the fixed one too (its memo evidence is dated the 1st of the month)
    memo = next(m for m in MEM.find(type="problem_memo", from_dept="D11") if m["dedupe_key"] == "hunt|direct|premortem|2026-12")
    assert "C" in memo["to_depts"] and any(f["source"] == "memo" and f["id"] == memo["id"] for f in STR.findings(NOW))
    setting("RECHARGE_ADVICE_ON", "FALSE"); nxt = NOW + dt.timedelta(days=31)
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: nxt)
    out2 = FIN.watch(_Brief())
    assert len(kind_rows("advice")) == 1 and out2.output["hunt"] == ""                              # the switch off in a second month: no new advice row, no hunt


@pytest.mark.parametrize("spent,n", [(100.0, 2), (0.0, 1)])
def test_a_short_breakout_pocket_fires_the_second_advice(setting, monkeypatch, spent, n):
    _open(setting, monkeypatch)
    monkeypatch.setattr(G, "breakout_spend_inr", lambda: spent); monkeypatch.setattr(G, "breakout_fund_left_inr", lambda: 0.0); monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 900.0)
    FIN.morning(NOW); FIN.morning(NOW); FIN.morning(NOW)                                            # the month's first, once more for a short breakout pocket, never a third
    assert len(kind_rows("advice")) == n


@pytest.mark.parametrize("score,n", [(98.0, 1), (96.0, 0)])
def test_a_candidate_inside_the_margin_gets_one_ticket_and_outside_none(setting, monkeypatch, score, n):
    _open(setting, monkeypatch); present, cand = _cheaper("jury_claude"); calls = []
    _pairs(100); _exam_row("t", 100.0, "2026-12-05T00:00:00Z"); _exam_row("t", score, "2026-12-06T00:00:00Z", chain=cand); _cost("jury_claude", 900)
    _card(monkeypatch, _wrong_on("none", calls))
    out = FIN.hunt(NOW, core.store())
    assert len(tickets(out)) == n and calls == []                                                   # EXAM_SWAP_MARGIN is 3: 98 against 100 is inside, 96 outside; the month's exam is read, never run again


def test_no_provider_running_down_suggests_no_top_up(setting, monkeypatch):
    _open(setting, monkeypatch)
    monkeypatch.setattr(FIN, "_providers", lambda: [{"provider": "fal", "balance_usd": 20.0, "runway_days": None}, {"provider": "anthropic", "balance_usd": 30.0, "runway_days": None}])
    assert "No provider is running down: no top-up is suggested." in FIN.advice(NOW)


def test_no_present_exam_is_said_and_the_direct_memos_still_come(setting, monkeypatch):
    _open(setting, monkeypatch, lines=[{"usd": 200, "from": "2026-12-08", "until": "2026-12-31"}]); calls = []
    _pairs(100); _cost("jury_claude", 900); _cost("premortem", 40, ts="2026-12-02T01:00:00Z")          # 100 pairs and no exam of the present chain yet
    _card(monkeypatch, _wrong_on("none", calls))
    out = FIN.hunt(NOW, core.store())
    assert "the present chain has no exam yet" in out["line"] and tickets(out) == [] and calls == []
    assert [x["dedupe_key"] for x in out["memos"] if x["dedupe_key"].startswith("hunt|direct|")] == ["hunt|direct|premortem|2026-12"]


def test_the_expiry_edges_are_14_days_and_0_days(setting, monkeypatch):
    _open(setting, monkeypatch); day = lambda d: dt.datetime(2026, 12, d, 6, 0, tzinfo=UTC)
    assert len(FIN.expiring(day(17))) == 1 and len(FIN.expiring(day(31))) == 1                      # exactly 14 days left and the last day (0 left): one line each
    assert FIN.expiring(day(16)) == []                                                               # 15 days left: not yet


def test_the_money_part_of_the_morning_holds_the_advice(setting, monkeypatch):
    _open(setting, monkeypatch); told = FIN.morning(NOW)
    rows = [r for r in NT.group_rows("money", NOW) if r.get("kind") == "advice"]
    assert len(rows) == 1 and rows[0]["text"] == told[0] and NT.group("advice") == "money"          # R8: the Money part both screens list holds the advice text


def test_a_role_with_no_cache_tokens_gets_no_cache_memo(setting, monkeypatch):
    _open(setting, monkeypatch); _cost("auditor", 50)                                               # no cache read or write: no stable prefix, nothing to measure
    out = FIN.hunt(NOW, core.store())
    assert out["facts"][0]["cache_pct"] is None and not [x for x in out["memos"] if x["dedupe_key"].startswith("hunt|cache|")]


def test_the_auditors_facts_hold_the_hunt_scan(setting, monkeypatch):
    from whatifs.org import audit as AUD
    _open(setting, monkeypatch); _cost("jury_claude", 900); _cost("premortem", 40)
    assert FIN.hunt_scan(NOW) and AUD.facts(NOW)["hunt"] == FIN.hunt_scan(NOW)


def test_the_real_provider_reader_feeds_the_advice(setting, monkeypatch):
    _open(setting, monkeypatch, stub=False, extra={"FAL_FUNDED_USD": "50"})
    for ts in ("2026-12-02T00:00:00Z", "2026-12-06T00:00:00Z"):
        core.store().append("Cost_Log", [drow("Cost_Log", ts=ts, item="img", role="art", provider="fal", inr="990", basis="measured")])
    text = FIN.advice(NOW)
    assert "fal: Rs" in text and re.search(r"anthropic: Rs [\d,]+ left, runway no spend to measure by yet", text)          # F10: G._balance, G.runway_days and the open line, unstubbed


def test_a_missing_score_is_not_compared(setting, monkeypatch):
    _open(setting, monkeypatch); present, cand = _cheaper("jury_claude")
    _pairs(100); _exam_row("t", 100.0, "2026-12-05T00:00:00Z"); _exam_row("t", "", "2026-12-06T00:00:00Z", chain=cand); _cost("jury_claude", 900)
    _card(monkeypatch, _wrong_on("none", []))
    out = FIN.hunt(NOW, core.store())
    assert "not compared: a score is missing" in out["line"] and tickets(out) == []                 # F12: a missing score compares nothing


DAY = dt.timedelta(days=1)
GONE = "cannot be read: the change waits for his OK"


def test_a_finance_ticket_passes_the_council_gate_by_its_hunt_ref_and_no_forged_ref_does(setting, monkeypatch):
    """RUL-MU2r TG F1 (G5, execute._finance_ref): the HUNT ref passes only for the stored D11 ticket whose decision_ref and dedupe_key finance.hunt wrote; a forged
    month, a bare prefix and a ticket not from D11 wait for his OK; a recurrence of the ticket (dedupe_key "...#1") passes."""
    _open(setting, monkeypatch); present, cand = _cheaper("jury_claude"); calls = []
    _pairs(100); _exam_row("t", 100.0, "2026-12-05T00:00:00Z"); _cost("jury_claude", 900); _card(monkeypatch, _wrong_on("none", calls))
    t = tickets(FIN.hunt(NOW, core.store())); assert len(t) == 1
    st = core.store(); m = MEM.write(t[0], st, NOW); row = EXE._row_of(m, NOW); ref = "HUNT-t-202612"
    assert row["decision_ref"] == ref and row["from_dept"] == "D11" and EXE._finance_ref(row, ref, st) is True
    assert EXE._council_gate(row, st) == ""                                                                          # the road: Finance's own stored ticket
    assert GONE in EXE._council_gate(dict(row, decision_ref="HUNT-t-209901"), st)                                      # a forged month: no ticket of Finance holds it
    assert GONE in EXE._council_gate(dict(row, decision_ref="HUNT-forged"), st)                                        # a bare prefix is no pass
    assert GONE in EXE._council_gate(dict(row, decision_ref="VALUE-t-202612"), st)                                     # the other road's prefix on this ticket's key
    assert GONE in EXE._council_gate(dict(row, from_dept="D4"), st)                                                    # not a ticket of D11
    assert GONE in EXE._council_gate(dict(row, id="T-NOBODYS"), st)                                                    # no stored memo of this row
    real_get = MEM.get                                                                                                # RUL-MU2s 10 (RD-MU2s TG F4): the STORED memo's own type and author are read, not only the row's
    for bad in ({"from_dept": "D4"}, {"type": "note"}):
        monkeypatch.setattr(MEM, "get", lambda i, *a, _b=bad, **k: (lambda m0: m0 and dict(m0, **_b))(real_get(i, *a, **k)))
        assert EXE._finance_ref(row, ref, st) is False, bad
    monkeypatch.setattr(MEM, "get", real_get); assert EXE._finance_ref(row, ref, st) is True
    MEM.reject(m["id"], "D12", "closed for the test: the month is over", st, NOW)                                                         # closed: the same month's ticket again is a successor "...#1"
    m2 = MEM.write(t[0], st, NOW); row2 = EXE._row_of(m2, NOW)
    assert m2["id"] != m["id"] and str(m2["dedupe_key"]).endswith("#1") and row2["decision_ref"] == ref
    assert EXE._council_gate(row2, st) == ""                                                                         # the "#" recurrence passes


def test_a_halve_ticket_of_finance_passes_the_council_gate_by_its_value_ref(setting, monkeypatch):
    """RUL-MU2r TG F2 (G5, execute._finance_ref): the VALUE-<cell>-<yyyymm> road, from the ticket finance.halve really writes (decision_ref
    VALUE-<cell>-<yyyymm>, dedupe_key value|<cell>|<yyyymm>); a ticket with another cell's key, or another decision_ref, waits for his OK."""
    _open(setting, monkeypatch); setting("TREASURY_ON", "TRUE"); setting("RESEARCH_PER_WEEK", "4"); _cost("rnd_research", 100, ts=iso(NOW - 5 * DAY))
    h = [x for x in FIN.halve(NOW) if x["body"]["target"] == "RESEARCH_PER_WEEK"]; assert len(h) == 1
    ref = f"VALUE-RESEARCH_PER_WEEK-{NOW:%Y%m}"; assert h[0]["body"]["decision_ref"] == ref and h[0]["dedupe_key"] == f"value|RESEARCH_PER_WEEK|{NOW:%Y%m}"
    st = core.store(); m = MEM.write(h[0], st, NOW); row = EXE._row_of(m, NOW)
    assert EXE._finance_ref(row, ref, st) is True and EXE._council_gate(row, st) == ""                                 # finance.halve's own ticket passes
    assert EXE._finance_ref(row, f"VALUE-RESEARCH_PER_WEEK-{NOW:%Y}11", st) is False and GONE in EXE._council_gate(dict(row, decision_ref=f"VALUE-RESEARCH_PER_WEEK-{NOW:%Y}11"), st)
    other = MEM.write(dict(h[0], dedupe_key=f"value|OTHERCELL|{NOW:%Y%m}"), st, NOW); orow = EXE._row_of(other, NOW)    # the ticket of another cell's key, naming this ticket's ref
    assert EXE._finance_ref(orow, ref, st) is False and GONE in EXE._council_gate(orow, st)                           # its key is not the one the ref builds: the key is checked
    assert EXE._finance_ref(orow, f"VALUE-OTHERCELL-{NOW:%Y%m}", st) is False                                         # its key fits the ref, its decision_ref does not: the ref is checked
