"""v12 V4c step 6 - the never-forget core is pinned (owner's item 146 (1), (2)): the twelve rules are ONE table tied to live checks or named tests and to
Palace items of priority 3 that never expire, are served first and never count against a playbook's size. Its own switch is CORE_PIN_ON (the older tests run with it off)."""
import datetime as dt, json
import pytest
from whatifs import core, enforce as ENF, governor as G, costguard as CG
from whatifs.org import palace as P

DAY = dt.timedelta(days=1)
IDS = ["ai_label", "not_for_kids", "no_reused_or_repetitive", "no_reupload_no_delete", "c6_no_bait", "slop_guard", "accuracy_and_sources", "his_taste",
       "the_cast", "money_caps", "the_floor", "breakout_test"]

def ev(): return [{"source": "a dated study", "date": "2026-06-01", "type": "measured"}]
def item(title, summary, **k):
    base = {"kind": "technique", "title": title, "summary": summary, "departments": ["D4"], "stages": ["writing"], "evidence": ev()}
    base.update(k); return base

@pytest.fixture(autouse=True)
def _pin_on():
    core.set_setting("CORE_PIN_ON", "TRUE")                          # its own tests switch it on; the older tests run with it off (conftest OLD_V4C)

def test_a_pinned_item_never_expires():
    pin = P.add(item("Pinned technique that never goes stale", "A pinned technique stays true however many days pass without anyone re-checking it again.", priority=3), "council", "accepted")["id"]
    plain = P.add(item("Plain technique that goes stale", "A plain technique is dropped when its review date passes without a re-check by anyone at all."), "council", "accepted")["id"]
    later = core.now_utc() + 5000 * DAY
    out = P.expire(now=later)
    assert set(out) == {"expired", "review_due"} and out["expired"] == [plain] and pin not in out["review_due"]          # the return keeps its two keys
    assert P.get(pin)["status"] == "accepted" and P.get(plain)["status"] == "expired"
    assert pin in P.playbook("D4", record=False, now=later)["items"]                                                      # still served, 5,000 days past its date
    assert P.is_pinned({"priority": 3}) and not P.is_pinned({"priority": 2})
    core.set_setting("CORE_PIN_ON", "FALSE"); assert not P.is_pinned({"priority": 3})

def test_the_pinned_core_is_served_first_and_never_counts():
    core.set_setting("PALACE_PLAYBOOK_TOKENS", "200"); core.set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", "{}")
    for i in range(12): P.add(item(f"Ordinary technique number {i}", f"Ordinary technique {i}: hold the opening question inside three seconds so a viewer stays."), "council", "accepted")
    n0 = len(P.playbook("D4", record=False)["items"]); assert 1 <= n0 < 12
    pins = [P.add(item(f"Pinned core item number {i}", ("Pinned item %d: " % i) + "this rule is never forgotten and always served, whatever the size of the playbook is. " * 4, priority=3), "council", "accepted")["id"] for i in range(5)]
    pb = P.playbook("D4", record=False)
    assert pb["pinned"] == pins or set(pb["pinned"]) == set(pins)
    assert set(pins) <= set(pb["items"]) and set(pb["items"][:5]) == set(pins)                                           # ALL of them, first
    assert pb["text"].index(pins[0]) < min(pb["text"].index(i) for i in pb["items"] if i not in pins)                    # and first in the text
    assert len(pb["items"]) - len(pins) == n0                                                                             # as many other items as without them
    assert P.playbook_issues(pb, P.rows(), core.now_utc()) == [x for x in P.playbook_issues(pb, P.rows(), core.now_utc()) if "core row" in x]   # no size or order issue

def test_a_size_cap_never_displaces_a_pinned_item():
    core.set_setting("PALACE_KIND_CAPS", json.dumps({"technique": 2}))
    pin = P.add(item("Pinned technique at the lowest rank", "A pinned technique that is only on test is still never displaced by the size cap of its kind.", priority=3), "council", "testing")["id"]
    a = P.add(item("Ordinary technique number one", "The first ordinary technique: ask the question before the answer so the viewer waits for it."), "council", "accepted")["id"]
    b = P.add(item("Ordinary technique number two", "The second ordinary technique: show the picture before the word so the viewer sees it first."), "council", "accepted")["id"]
    out = P.enforce_caps()
    assert len(out) == 1 and out[0] in (a, b) and P.get(pin)["status"] == "testing"

def test_every_core_row_has_a_live_check(monkeypatch):
    P.ensure_seed()
    assert ENF.core_issues() == []                                                                                         # empty on the repository
    monkeypatch.setattr(ENF, "CORE", [dict(ENF.CORE[0], checks=["no_such_check"])] + ENF.CORE[1:])
    out = ENF.core_issues()
    assert len(out) == 1 and "no_such_check" in out[0] and "is not a contract check" in out[0]
    assert sum("no_such_check" in x for x in P.health()["problems"]) == 1      # RULINGS_V4c2 R9: a core issue is said once by the daily check, not once per department

def test_the_core_is_the_twelve_rows_of_item_146():
    assert [r["id"] for r in ENF.CORE] == IDS
    assert all(set(r) == {"id", "rule", "checks", "tests", "item", "depts", "measures"} and r["item"] == "core_" + r["id"] for r in ENF.CORE)
    assert all(r["checks"] or r["tests"] for r in ENF.CORE)                                                                # a row with no check names a test
    have = {i["seed_key"]: i for i in P.seed_items()[0]}
    assert all(r["rule"].startswith("The never-forget core") for r in ENF.CORE) and '"it happens to YOU"' in ENF.CORE[7]["rule"] and "instant hit virality" in ENF.CORE[11]["rule"]      # RULINGS_V4c2 R4: item 146 (1) and 02 section B, never a typist's words
    assert ENF.CORE[6]["checks"] == ["research", "exhibits"]      # RULINGS_V4c2 R5: the check that enforces accuracy and sources
    assert all(1 <= len(r["tests"]) <= 3 for r in ENF.CORE)      # RULINGS_V4c2 R6: every row names one to three existing tests (core_issues checks they exist)
    assert P.seed_issues() == [] and all(have[r["item"]]["priority"] == 3 and have[r["item"]]["kind"] == "policy_rule" for r in ENF.CORE)
    core.set_setting("CORE_PIN_ON", "FALSE"); assert not any(k.startswith("core_") for k in {i["seed_key"] for i in P.seed_items()[0]})   # FALSE = the Palace as built

def test_the_palace_line_carries_the_pin():
    for k in ("ORG_PROMPT_INJECT", "ORG_ON", "PALACE_ON"): core.set_setting(k, "TRUE")
    core.set_setting("CORE_PIN_ON", "FALSE"); off = G.palace_prompt_inr()
    core.set_setting("CORE_PIN_ON", "TRUE"); on = G.palace_prompt_inr()
    assert off > 0 and round(on - off, 2) == 7.0 == core.S("CORE_PIN_EST_INR", float)
    line = next((l for l in CG.lines("long") if l["key"] == "palace"), None)
    assert line is not None and line["inr"] == round(on, 2)

def test_a_pinned_block_above_the_bound_is_said_and_still_served():
    core.set_setting("CORE_PIN_TOKENS_MAX", "50")
    pin = P.add(item("Pinned block that is too large", "This pinned rule is long on purpose, so that the block of the pinned core is above its bound. " * 3, priority=3), "council", "accepted")["id"]
    pb = P.playbook("D4", record=False)
    assert pin in pb["items"]                                                                                              # a bound that drops nothing
    assert any("the pinned core served to D4 is" in x and "consolidate it" in x for x in P.playbook_issues(pb, P.rows(), core.now_utc()))
    core.set_setting("CORE_PIN_TOKENS_MAX", "0"); pb = P.playbook("D4", record=False)
    assert pin in pb["items"] and any("consolidate it" in x for x in P.playbook_issues(pb, P.rows(), core.now_utc()))      # RULINGS_V4c2 R11: 0 = every pinned block is said, and still served

def test_system_md_is_one_text_with_the_pin_on_or_off():
    """RULINGS_V4c2 R12: the generated SYSTEM.md does not depend on CORE_PIN_ON - the founding count is the seed folder's, the pinned core has its own line."""
    from tools import gen_docs as GEN
    core.set_setting("CORE_PIN_ON", "FALSE"); off = GEN.render()
    core.set_setting("CORE_PIN_ON", "TRUE"); on = GEN.render()
    assert off == on and f"**Pinned core** ({len(ENF.CORE)} rows of" in on
