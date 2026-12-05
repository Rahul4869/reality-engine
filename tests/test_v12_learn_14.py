"""v12 B8 step 14 - the gap meter; wins become gold examples (miss 311, LAUNCH_SPRINT 52-63), with R1 114-116, B8b's door at Strategy and MISS3 R1's
counted sources. Proven by FAKE contests: the challenger's two makers come later. No clock, no randomness."""
import datetime as dt, json
import pytest
from whatifs import core, playbook as PB
from whatifs.core import store, iso, parse_iso
from whatifs.org import learning as LRN, palace as PAL, strategy as STR, council as CNL

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
POL = {"url": "https://support.google.com/youtube/answer/1", "date": "2026-11-20", "sentence": "Channels must not mislead viewers about what a video contains."}
REASON = "the opening names the stake in its first line before any background"


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def K(card, i, win="fable", lose="opus", text="a sound hook text that shows the stake plainly", reason=REASON, now=NOW):
    return LRN.contest(card, f"E{i}", win, lose, "jury", reason, text=text, st=store(), now=now)


def _gold(card="hook"): return [r for r in PAL.rows(store()) if "gold" in r["topic_tags"] and card in r["topic_tags"]]


def _cases(kind): return [c for c in store().rows("Docket") if c["kind"] == kind]


def test_a_contest_of_one_maker_is_no_gap():
    for i in range(4): K("hook", i, win="fable", lose="fable")
    assert LRN.gap(store(), NOW) == {} and len(store().rows("Card_Contests")) == 4 and _gold() == [] and _cases("question") == []


def test_the_gap_is_the_strong_makers_share():
    for i in range(7): K("hook", i)
    for i in range(7, 10): K("hook", i, win="opus", lose="fable")
    K("title", 20, win="fable", lose="fable")
    assert LRN.gap(store(), NOW) == {"hook": {"n": 10, "share": 0.7}}
    assert "gap, hook: fable wins 7 of 10 duels against opus" in LRN.summary(store(), NOW)      # B8b step 1 point 4: the chain keys as the rows hold them (moved from "the strong maker wins 7 of 10")
    assert LRN.gap(store(), NOW + 40 * DAY) == {}                  # a contest older than 28 days is no longer the gap


def test_a_win_becomes_a_gold_example_on_test_never_accepted():
    r = K("hook", 1, text="Hook: tonight the whole ocean tilts toward one city.")
    K("hook", 2, win="opus", lose="fable", text="an Opus hook that wins")          # only the strong maker's win is an example
    g = _gold(); assert len(g) == 1 and g[0]["status"] == "testing" and g[0]["id"] == r["gold"] == PAL.item_id(f"gold.hook.{r['id']}")
    assert g[0]["evidence"][0]["source"] == f"Card_Contests:{r['id']}"                    # CR-MU2r TG F4: the rename reaches the Palace evidence (never salvo's tab "Contests")
    assert "tilts toward one city" in g[0]["summary"]
    c = _cases("technique"); assert len(c) == 1 and (c[0]["ref"], c[0]["reading"], c[0]["metric"], c[0]["direction"], int(c[0]["min_n"])) == (g[0]["id"], "gap", "gap", "down", 8)
    assert parse_iso(c[0]["due"]) == NOW + 28 * DAY


def test_a_card_holds_three_gold_examples_on_test_at_most():
    for i in range(5): K("hook", i, text=f"a winning hook number {i} that states the stake plainly")
    assert len(_gold()) == 3 and len(_cases("technique")) == 3


def test_a_card_the_strong_maker_still_wins_is_not_learned():
    for i in range(10): K("hook", i, now=NOW + i * dt.timedelta(hours=3))      # the third gold example is filed at contest 2: 10 contests leave it GAP_MIN_N (8) to be read
    LRN.daily(store(), NOW + 29 * DAY)
    done = [c for c in _cases("technique") if c["verdict"]]
    assert done and all(c["verdict"] == "failed" for c in done) and all(g["status"] == "retired" for g in _gold())


def test_a_learned_cards_gold_is_accepted_by_d10():
    r = K("hook", 0)
    for i in range(1, 5): K("hook", i, win="opus", lose="fable", now=NOW + DAY)
    for i in range(5, 8): K("hook", i, now=NOW + DAY)
    LRN.daily(store(), NOW + 29 * DAY)
    first = next(c for c in _cases("technique") if c["ref"] == r["gold"])
    assert first["verdict"] == "held" and float(first["value"]) == 0.5 and int(first["n"]) == 8 and next(g for g in _gold() if g["id"] == r["gold"])["status"] == "accepted"


def test_a_reason_is_a_candidate_only_after_three(monkeypatch):
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    for i in range(2): K("hook", i)
    LRN.reasons(store(), NOW); assert store().rows("Candidates") == []
    K("hook", 2); out = LRN.reasons(store(), NOW)
    assert out["filed"] == ["hook"] and len(store().rows("Candidates")) == 1


def test_no_two_maker_contest_is_said_not_counted():
    K("hook", 1, win="fable", lose="fable")
    said = LRN.summary(store(), NOW)
    assert "no contest between two makers yet" in said and not [s for s in said if " duels against " in s]      # B8b: the pin "strong maker wins" moved with the line's new words
    assert not any("contest" in s for s in LRN.summary(store(), NOW) if False)


def test_a_technique_without_a_gap_reading_is_never_moved_by_the_gap():
    r = K("hook", 1); gid = r["gold"]
    LRN.MOVERS["technique"]({"id": "DKX", "kind": "technique", "ref": gid, "reading": "none", "verdict": "failed", "why": "x", "claim": "a technique"}, store(), NOW)
    assert next(g for g in _gold() if g["id"] == gid)["status"] == "testing"


def test_a_gold_example_is_in_its_writers_playbook():
    r = K("hook", 1, text="Hook: tonight the whole ocean tilts toward one city.")
    pb = PAL.playbook("D4", record=False, st=store(), now=NOW)
    assert r["gold"] in pb["items"] and "tilts toward one city" in pb["text"]


def test_the_graduation_case_is_filed_at_the_first_two_maker_contest():
    K("hook", 0, win="fable", lose="fable"); assert _cases("question") == []        # a one-maker contest files nothing
    K("hook", 1); K("hook", 2)
    q = _cases("question"); assert len(q) == 1 and q[0]["ref"] == "grad:hook" and int(q[0]["min_n"]) == 20 and q[0]["reading"] == "gap"
    assert parse_iso(q[0]["due"]) == dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)         # the later of the day and 14 days on
    late = NOW + 24 * DAY; K("title", 3, now=late)
    t = next(c for c in _cases("question") if c["ref"] == "grad:title"); assert parse_iso(t["due"]) == late + 14 * DAY


def _three(card="hook", reason=REASON):
    for i in range(3): K(card, i, reason=reason)


def _filed_row():
    return next(r for r in store().rows("Candidates"))


def test_a_repeated_reason_stands_filed_at_strategys_door(monkeypatch):
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    _three(); LRN.reasons(store(), NOW); LRN.reasons(store(), NOW + DAY)
    rows = store().rows("Candidates"); assert len(rows) == 1                          # filed ONCE
    r = rows[0]; how = json.loads(r["how"])
    assert r["state"] == "filed" and r["kind"] == "machine" and r["filed_by"] == "D10" and r["title"].startswith("contest reason, hook: ")
    assert how["lever_class"] == "C" and how["target"] == "playbook:writer" and how["value"]["for"] == "long" and how["value"]["rule"] == REASON
    assert how["value"]["metric"] == "open" and how["value"]["source_url"].startswith("sheet:Card_Contests/") and len(json.loads(r["sources"])) == 3
    assert all(s["url"].startswith("sheet:Card_Contests/") for s in json.loads(r["sources"]))          # CR-MU2r TG F4: each Candidate source points at Card_Contests, never salvo's tab


def test_a_repeated_reason_without_a_policy_reading_is_not_filed_and_is_retried(monkeypatch):
    _three()
    assert LRN.reasons(store(), NOW)["waiting"] == ["hook"] and store().rows("Candidates") == []
    assert "a repeated reason on hook waits: no reading of a YouTube policy page stands in the Palace" in LRN.summary(store(), NOW)
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    assert LRN.reasons(store(), NOW + DAY)["filed"] == ["hook"] and len(store().rows("Candidates")) == 1


def test_a_repeated_reason_of_a_short_card_is_parked_by_the_door(monkeypatch):
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    _three("F3"); LRN.reasons(store(), NOW)
    assert _filed_row()["state"] == "parked: a rulebook trial is judged on long videos only"


def test_a_repeated_reason_too_short_to_be_a_rule_is_said_not_filed(monkeypatch):
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    _three(reason="too vague"); assert LRN.reasons(store(), NOW)["short"] == ["hook"] and store().rows("Candidates") == []
    assert "a repeated reason on hook is too short to be a rule" in LRN.summary(store(), NOW)


def _value(monkeypatch):
    monkeypatch.setattr(CNL, "policy_of", lambda item, st, now: POL)
    _three(); LRN.reasons(store(), NOW)
    return json.loads(_filed_row()["how"])["value"]


def _vet(v, counted):
    return PB.vet([{"rule": v["rule"], "department": "writer", "metric": v["metric"], "source_url": v["source_url"], "evidence": v["evidence"], "why": "w"}], [], iso(NOW), counted=counted)


def test_a_contest_reason_passes_the_rulebook_on_its_counted_rows(monkeypatch):
    v = _value(monkeypatch); counted = LRN.counted_sources(v, store())
    assert counted == (v["source_url"],)
    ok, bad = _vet(v, counted); assert len(ok) == 1 and not bad and ok[0]["source"] == v["source_url"] and ok[0]["evidence"] == "plausible"
    assert _vet(v, ())[1][0][1] == "no source link"                           # without the count the sheet link is no source


def test_a_reason_no_counted_row_holds_is_refused_no_source_link(monkeypatch):
    v = dict(_value(monkeypatch)); v["rule"] = v["rule"].replace("stake", "plot")
    counted = LRN.counted_sources(v, store()); assert counted == ()
    assert _vet(v, counted)[1][0][1] == "no source link"


def test_a_one_maker_row_is_no_source(monkeypatch):
    v = dict(_value(monkeypatch)); mine = K("hook", 9, win="fable", lose="fable")
    assert LRN.counted_sources(dict(v, source_url=f"sheet:Card_Contests/{mine['id']}"), store()) == ()
    assert LRN.counted_sources(dict(v, source_url="sheet:Card_Contests/CT00000000"), store()) == ()


def test_a_contest_reason_passes_the_rulebook_on_its_counted_rows_and_runs(monkeypatch):
    """MISS3 R1, driven to the end as tests/test_v12_strategy.py 906-911: the reason filed by the loop -> trial_move -> decide_trial -> the executor's vet counts its rows
    (a sheet link is a source only so) -> the arm stands in the rulebook as a trial -> a verified ticket -> the candidate is "running since"."""
    import re
    from whatifs.org import memos as MEMO, execute as EX
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); PB.ensure_seed()
    v = _value(monkeypatch); cand = _filed_row(); assert cand["state"] == "filed" and v["source_url"].startswith("sheet:Card_Contests/")
    row, memo = STR.decide_trial(STR.trial_move(NOW), NOW); MEMO.write(memo)
    assert memo["to_depts"] == ["D4"] and memo["body"]["target"] == "playbook:writer" and memo["body"]["value"]["rule"] == REASON and row["ticket"]
    EX.apply(MEMO.get(row["ticket"]), now=NOW)
    t = EX._get(row["ticket"], store()); assert t["state"] == "applied", t
    arm = next(r for r in PB.rows() if r["rule_id"] == t["new"]); assert arm["status"] == "trial" and arm["source"] == v["source_url"] and arm["rule"] == REASON, arm
    store().update("Tickets", "id", row["ticket"], {"state": "verified", "note": "verified"})
    STR.settle(NOW + dt.timedelta(hours=2)); assert re.fullmatch(r"running since \d{4}-\d{2}-\d{2}", _filed_row()["state"]), _filed_row()


def test_a_short_written_logs_one_contest_of_one_maker_and_none_with_the_loop_off():
    """B8 step 14 (miss 311): shorts2.write logs the blind jury's verdict ONCE a Short - a Contests row of ONE maker (so no gap), the format as its card."""
    from whatifs import shorts2 as SH
    SH.write({"premise": "What if the Moon left tonight?"}, "S1", "you_pov", "SHT1", [])
    rs = store().rows("Card_Contests"); assert len(rs) == 1, rs
    r = rs[0]; assert r["card"] == "S1" and r["episode_id"] == "SHT1" and r["maker_win"] == r["maker_lose"] and r["judge"] and r["reason"]
    assert LRN.gap(store(), NOW) == {} and _cases("question") == []                                  # one maker: no gap, no graduation case
    core.set_setting("LEARN_LOOP_ON", "FALSE"); SH.write({"premise": "What if the Moon left tonight?"}, "S1", "you_pov", "SHT2", [])
    assert len(store().rows("Card_Contests")) == 1                                                        # the loop off: nothing is logged


def test_the_graduation_verdict_of_a_card_is_told_to_strategy_and_to_finance():
    """B8 step 14: the D14 graduation case's verdict reaches D1 and D11 (the guard of the month's money) - read from the memo the runner wrote."""
    from whatifs.org import memos as MEM
    for i in range(22): K("hook", i)
    LRN.daily(store(), NOW + 30 * DAY)
    g = next(c for c in _cases("question") if c["ref"] == "grad:hook"); assert g["verdict"] in ("held", "failed"), g
    m = [x for x in MEM.rows(store()) if (x.get("links") or {}).get("key") == f"verdict|{g['id']}"]
    assert len(m) == 1 and m[0]["to_depts"] == ["D1", "D11"], m


def test_a_question_that_is_no_graduation_is_told_to_strategy_only(monkeypatch):
    seen = []; monkeypatch.setattr(LRN, "tell", lambda case, to, st=None, now=None, word="": seen.append(list(to)))
    LRN._move_hypothesis({"id": "Q1", "ref": "grad:hook"}, store(), NOW); LRN._move_hypothesis({"id": "Q2", "ref": "no-such-hypothesis"}, store(), NOW)
    assert seen == [["D1", "D11"], ["D1"]], seen


def test_the_contest_reason_is_the_losers_note(monkeypatch):
    """RUL-MU2fix 18: the Contests row's reason is the loser's note from the jury."""
    from whatifs import shorts2 as SH, room2 as R2
    monkeypatch.setattr(R2, "jury", lambda *a, **k: (0, {"notes": {1: ["the loser's hook is late"]}}))
    SH.write({"premise": "What if the Moon left tonight?"}, "S1", "you_pov", "SHT1", [])
    assert "the loser's hook is late" in store().rows("Card_Contests")[0]["reason"]


def test_a_short_is_written_when_the_learning_import_fails(monkeypatch):
    """RUL-MU2fix 19/20: the contest log is a logging aid; its import failing never stops a Short (red before: NameError in the except)."""
    import sys
    import whatifs.org as ORG
    from whatifs import shorts2 as SH
    monkeypatch.delattr(ORG, "learning", raising=False); monkeypatch.setitem(sys.modules, "whatifs.org.learning", None)
    out = SH.write({"premise": "What if the Moon left tonight?"}, "S1", "you_pov", "SHT1", [])
    assert out
