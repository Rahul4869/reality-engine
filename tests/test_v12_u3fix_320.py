"""U3Q-320 (DEFERRED_TRIAGE 320; LAUNCH_PACK R1-119 (2), CA3-19's named residue): the untold policy check ran only in a pause - a cut between the
weekly check's "untold@" mark and guardian's pause left the finding marked, unpaused and untold for good. The check now runs on EVERY tick (with
TWO_SCREENS_ON): paused, today's card word for word; running, a card that says the channel is not paused and offers "Pause 7 days"."""
import datetime as dt
import pytest
from whatifs import core, notify as NT, manage as MG, caretaker as CT      # noqa: F401 - NT is imported as before (no assert uses it)
from tests.test_v12_owner import _wire, _mailbox, _window


class _Stop(Exception):
    pass


def _ready(monkeypatch, setting, minutes):
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    def stop(*a, **k): raise _Stop()
    monkeypatch.setattr(MG, "resume_held", stop)                                          # the running tick stops right after the check (no production here)
    core.set_setting("GUARDIAN_SEEN", "0123456789|untold@" + core.iso(core.now_utc() - dt.timedelta(minutes=minutes)))


def _pol(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "policy"]


def test_a_running_tick_tells_him_of_a_finding_the_weekly_check_marked_but_never_paused(monkeypatch, setting):
    _ready(monkeypatch, setting, 120)
    assert not MG.paused()
    with pytest.raises(_Stop): MG.tick()
    p = _pol(); assert len(p) == 1 and p[0]["status"] == "OPEN", p
    assert p[0]["text"] == "YouTube changed a rule, and the weekly check could not finish its report. The channel is not paused now: posts go on. Tap Pause 7 days to hold them."
    assert [b[1] for b in __import__("json").loads(p[0]["buttons"])] == ["PAUSE"] and p[0]["default_action"] == "posts go on"
    assert core.S("GUARDIAN_SEEN") == "0123456789"                                         # told: the element went, the sig stays
    with pytest.raises(_Stop): MG.tick()
    assert len(_pol()) == 1                                                                 # told once
    assert not MG.paused()
    assert CT._policy_answer(p[0], "PAUSE").startswith("paused 7 days") and MG.paused()     # his tap holds the channel 7 days
    until = core.parse_iso(core.S("PAUSED_UNTIL")); assert dt.timedelta(days=6, hours=23) < until - core.now_utc() <= dt.timedelta(days=7)


def test_a_fresh_mark_is_left_to_the_weekly_job_and_a_paused_tick_keeps_todays_words(monkeypatch, setting):
    _ready(monkeypatch, setting, 10)
    with pytest.raises(_Stop): MG.tick()
    assert _pol() == [] and "untold@" in core.S("GUARDIAN_SEEN")                           # ten minutes: the job may still be alive
    core.set_setting("GUARDIAN_SEEN", "0123456789|untold@" + core.iso(core.now_utc() - dt.timedelta(minutes=120)))
    core.set_setting("PAUSED_UNTIL", core.iso(core.now_utc() + dt.timedelta(days=7)))
    assert MG.tick() == {"action": "paused"}
    p = _pol(); assert len(p) == 1 and p[0]["text"].startswith("The channel is paused: YouTube changed a rule"), p
    assert [b[1] for b in __import__("json").loads(p[0]["buttons"])] == ["RESUME"] and core.S("GUARDIAN_SEEN") == "0123456789"


def test_with_two_screens_off_the_tick_is_as_before(monkeypatch, setting):
    _ready(monkeypatch, setting, 120); setting("TWO_SCREENS_ON", "FALSE")
    with pytest.raises(_Stop): MG.tick()
    assert _pol() == [] and "untold@" in core.S("GUARDIAN_SEEN")
