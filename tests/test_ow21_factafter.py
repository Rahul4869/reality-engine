"""The open rows, row 12 (23 Dec 2026): when the fact check of a LATER film finds a claim false that a public film of ours made, he gets one card: take it down, or leave it. No new paid call. Offline."""
import json
import pytest

from whatifs import core, factafter as FA, notify as NT, publish as PUB, room as RM, topicgate as TPG

FALSE_, RIGHT = "A penny dropped from the Empire State Building can kill a person at 200 miles an hour.", "a penny falls at about 25 miles an hour and does not kill"
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "fact_wrong"]


@pytest.fixture
def films(setting):
    setting("FACT_AFTER_ON", "TRUE")
    core.store().append("Specials", [
        {"kind": "short", "id": "SHA", "yt_id": "yA", "title": "What if you dropped a penny?", "status": "POSTED", "script": "You drop a penny from the Empire State Building.\nThat penny can kill a person at 200 miles an hour."},
        {"kind": "short", "id": "SHB", "yt_id": "yB", "title": "What if the Moon came closer?", "status": "POSTED", "script": "The Moon pulls the sea 200 miles inland.\nYour street is under water."},
        {"kind": "short", "id": "SHC", "yt_id": "", "title": "Never out", "status": "HELD (short_open)", "script": "That penny can kill a person at 200 miles an hour."}])


def test_a_claim_of_a_public_film_found_false_is_one_card(films):
    for _ in range(2): FA.found(FALSE_, RIGHT, "SHNEW")
    (c,) = cards(); assert "What if you dropped a penny?" in c["text"] and "25 miles an hour" in c["text"] and [b[1].split()[1] for b in json.loads(c["buttons"])] == ["DOWN", "LEAVE"]


def test_another_claim_a_number_that_differs_and_the_film_itself_are_left_alone(films):
    FA.found("The Sun is a big ball of gas.", "x", "SHNEW"); FA.found("That penny can kill a person at 90 miles an hour.", "x", "SHNEW"); FA.found(FALSE_, RIGHT, "SHA"); assert not cards()


def test_his_tap_takes_it_down_and_nothing_is_deleted(films, monkeypatch):
    did = []; monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: did.append((v, p)) or True); FA.found(FALSE_, RIGHT, "SHNEW"); (c,) = cards()
    assert "private" in FA._answer(c, "FACT DOWN yA") and did == [("yA", "private")]
    from whatifs.org import risk as RISK
    monkeypatch.setattr(RISK, "_video_states", lambda ids: {"yA": {"upload": "processed", "privacy": "private"}}); core.store().append("Monitor48", [{"yt_id": "yA", "v24": "9"}]); RISK.run(only=("platform_flag",))
    assert not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "film_changed"]           # his own act is not told to him as YouTube's
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: False); assert FA._answer(c, "FACT DOWN yA").startswith(NT.UNDONE); assert "stays" in FA._answer(c, "FACT LEAVE yA")


def test_both_fact_checks_that_run_today_hand_over_what_they_found(films, monkeypatch):
    got = []; monkeypatch.setattr(FA, "found", lambda claim, right, ep: got.append((claim, right, ep)))
    monkeypatch.setattr(RM, "ask", lambda role, *a, **k: {"issues": [{"claim": FALSE_, "severity": "wrong", "correction": RIGHT}, {"claim": "weak one", "severity": "weak"}]} if role == "research" else {})
    core.set_setting("FACT_CHECK_ON", "TRUE"); RM.fact_check({"premise": "p"}, {"script": "## BEAT 1\nx"}, "EPNEW"); assert got[:1] == [(FALSE_, RIGHT, "EPNEW")] and not any("weak" in g[0] for g in got)
    got.clear(); from whatifs import models as M
    monkeypatch.setattr(TPG, "FAKE", False); monkeypatch.setattr(M, "ask", lambda *a, **k: {"right": "no", "source": "s", "why": RIGHT}); TPG._claim({"title": "Penny drop", "first20": FALSE_}, "SHNEW"); assert got and FALSE_ in got[0][0] and got[0][1] == RIGHT


def test_a_fault_never_stops_the_film_in_the_making_and_the_cell_off_says_nothing(films, setting, monkeypatch):
    monkeypatch.setattr(NT, "send", lambda *a, **k: 1 / 0); assert FA.found(FALSE_, RIGHT, "SHNEW") == 0; monkeypatch.undo(); setting("FACT_AFTER_ON", "FALSE"); assert FA.found(FALSE_, RIGHT, "SHNEW") == 0 and not cards()
