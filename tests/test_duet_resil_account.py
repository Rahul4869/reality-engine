"""JOB 19 item 1 (job 15 F5 + F7): A PROVIDER'S MONEY RUNS OUT. The account's refusal is never the model's failure; a model the Steward marked failing
for it, or moved off for it, is tried again by itself once the account answers; the switch ACCOUNT_FAULT_ON FALSE keeps the older reading. The
red cases of job 15 are in tests/test_duet_outage_fal.py and tests/test_duet_outage_text.py. Fake mode, no network."""
import json
import pytest
from whatifs import core, steward as ST, notify as NT, publish as PUB

HERO = "fal-ai/kling-video/o3/standard/image-to-video"
LOWER = "fal-ai/kling-video/v2.6/pro/image-to-video"
STILL = "fal-ai/flux/schnell"
BROKE = "fal submit 403: {\"detail\": \"User is locked. Reason: Exhausted balance. Top up your balance at fal.ai/dashboard/billing.\"}"


@pytest.fixture(autouse=True)
def _bench(setting, monkeypatch):
    setting("MODEL_STEWARD_ON", "TRUE"); setting("FAL_STILL_MODEL", STILL)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)


@pytest.mark.parametrize("err,want", [(BROKE, "money"), ("claude 400: Your credit balance is too low to access the Anthropic API.", "money"),
                                      ("HTTP 402 Payment Required", "money"), ("fal submit 401: Invalid API key", "key"),
                                      ("fal submit 404: Application 'flux' not found", None), ("fal failed: timeout 503", None), ("", None)])
def test_an_account_fault_is_told_from_a_model_fault(err, want):
    assert ST.account_fault(err) == want


def test_the_switch_off_reads_every_failure_as_the_models(setting):
    setting("ACCOUNT_FAULT_ON", "FALSE")
    assert ST.account_fault(BROKE) is None
    for _ in range(core.S("MODEL_FAILS_TO_SWITCH", int)): ST.report_failure("still", STILL, RuntimeError(BROKE))
    assert ST.health()[STILL]["status"] == "failing" and not ST.usable(STILL)


def test_a_model_failure_still_counts_against_the_model():
    for _ in range(core.S("MODEL_FAILS_TO_SWITCH", int)): ST.report_failure("still", STILL, RuntimeError("fal failed: timeout 503"))
    assert ST.health()[STILL]["status"] == "failing" and not ST.usable(STILL)


def test_an_account_refusal_counts_nothing_and_tells_once():
    for _ in range(5): assert ST.report_failure("still", STILL, RuntimeError(BROKE)) is None
    assert not (ST.health().get(STILL) or {}).get("fails") and ST.usable(STILL)
    for _ in range(3): ST.tell_account("fal", RuntimeError(BROKE))
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "recharge"]
    assert len(rows) == 1 and "Recharge fal" in rows[0]["text"] and "https://fal.ai/dashboard/billing" in rows[0]["text"], rows
    assert rows[0]["default_action"].startswith("nothing changes") and rows[0]["expires_at"], rows[0]
    assert not ST.tell_account("fal", RuntimeError("fal submit 401: Invalid API key")), "a refused key is not a recharge"


def test_a_model_marked_failing_by_an_empty_balance_is_tried_again(setting):
    """An older mark (before job 19): the model was counted failing for an empty balance - it is usable again, and the first success clears it."""
    setting("MODEL_HEALTH", json.dumps({STILL: {"status": "failing", "fails": 3, "note": BROKE[:160]}}))
    assert ST.usable(STILL)
    ST.report_success(STILL)
    assert ST.health()[STILL]["status"] == "ok"


def test_a_hero_moved_down_for_an_empty_balance_goes_back_once_the_account_answers(setting):
    """An older switch: the hero went from HERO to LOWER because fal's balance ran out. A fal call that works (the account answers) puts it back."""
    setting("FAL_HERO_MODEL", LOWER); setting("MODEL_HEALTH", json.dumps({HERO: {"status": "failing", "fails": 3, "note": BROKE[:160]}}))
    core.store().append("Model_Changes", [{"ts": core.iso(), "role": "hero", "from": HERO, "to": LOWER, "why": f"{HERO}: {BROKE[:100]}"}])
    ST.report_success(STILL)
    assert core.S("FAL_HERO_MODEL") == HERO and ST.health()[HERO]["status"] == "ok", (core.S("FAL_HERO_MODEL"), ST.health())


def test_a_hero_moved_down_for_a_real_failure_stays(setting):
    setting("FAL_HERO_MODEL", LOWER); setting("MODEL_HEALTH", json.dumps({HERO: {"status": "failing", "fails": 3, "note": "fal failed: timeout 503"},
                                                                           STILL: {"status": "failing", "fails": 3, "note": BROKE[:160]}}))
    core.store().append("Model_Changes", [{"ts": core.iso(), "role": "hero", "from": HERO, "to": LOWER, "why": f"{HERO}: fal failed: timeout 503"}])
    ST.report_success(LOWER)
    assert core.S("FAL_HERO_MODEL") == LOWER and ST.health()[HERO]["status"] == "failing"
