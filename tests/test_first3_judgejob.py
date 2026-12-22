"""FIRST3 (desk, 22 Dec 2026), the join with PR 0: a Short that goes to his own look is a film a look can still settle, so the tick starts the judge's job for it."""
import datetime as dt, json
import pytest
from whatifs import core, judgejob as J, publicdoor as PD, stillsproof as SPF

T0 = dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def _world(monkeypatch, setting):
    monkeypatch.setattr(PD, "LEGACY", False)
    PD._put("JUDGE-D", PD.CALIBRATED, "pass", {"form": "D", "version": PD._judge_version()}); PD._put(PD.STILLS_EP, PD.STILLS_PROOF, "fail", {"version": SPF.version()})
    for sid, form in (("SHA", "D"), ("SHB", "A")):
        core.store().append("Specials", [{"ts": core.iso(T0), "id": sid, "kind": "short", "format": form, "status": "AWAITING_APPROVAL", "made": core.iso(T0)}]); PD.record_stills(sid, "pass", {})

def test_the_judges_job_takes_a_short_of_his_own_look(monkeypatch, setting):
    setting("FIRST3_BY_LOOK", "FALSE"); assert J.open_films() == []                      # as before: no proven judge, nothing to settle
    setting("FIRST3_BY_LOOK", "TRUE"); assert J.open_films() == ["SHA"]                    # form D alone
    ran = []; monkeypatch.setattr(J, "can_look", lambda: False); monkeypatch.setattr(PD, "sweep", lambda now=None, paused=False: ran.append(paused) or {})
    J.tick(T0); assert ran == [True]                                                        # the tick's machine has no ffmpeg: it asks nobody and counts no day of the film's wait

def test_the_job_is_started_once_and_not_for_a_fourth_film(monkeypatch, setting):
    from whatifs import builds as BLD, manage as MG
    setting("FIRST3_BY_LOOK", "TRUE"); sent = []; monkeypatch.setattr(J, "can_look", lambda: False); monkeypatch.setattr(MG, "paused", lambda *a, **k: False)
    monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": []}); monkeypatch.setattr(BLD, "dispatch", lambda wf, inp=None, *a, **k: sent.append((wf, inp)) or True)
    assert J.start(T0) is True and sent == [("special.yml", {"kind": J.KIND})] and J.start(T0) is False
    for i in range(3): PD._put(f"SHT{i}", PD.FIRST3_TAP, "good", {})
    assert J.open_films() == []                                                             # three other films carry his tap: nothing is bought for a fourth
    PD._put("SHA", PD.VERDICT, "pass", {PD.UNPROVEN: True, "digest": "d"}); assert J.open_films() == []      # and a judged one is never judged again
