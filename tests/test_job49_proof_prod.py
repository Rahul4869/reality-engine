"""JOB 49 (desk, 21 Dec): THE STILLS PROOF COUNTS AS PRODUCTION'S OWN COST WHILE NOTHING CAN PUBLISH WITHOUT IT. publicdoor.judge_ready needs a passing stills
proof row, so while it is missing no Short goes public: the money door must not protect production by blocking production's own precondition. extras_allowed
kind="precondition" = the checks of "extra" (the 90% guard, the growth allowance) EXCEPT _production_kept, and only while judge_ready() is False; once the judge
is ready it is "extra" again. Offline (WI_FAKE=1)."""
import datetime as dt
import pytest, time_machine
from whatifs import core, governor as G, publicdoor as PD

def _on(day): return time_machine.travel(core.parse_iso(day + "T12:00:00Z"), tick=False)

@pytest.fixture(autouse=True)
def _mid_month():
    """THE CALENDAR (22 Dec 2026): these money tests have a day of their own, the middle of a month. On the real clock they turned red on every month's last
    LONG_RELEASE_DAYS days, when the long video's kept money is let go (governor.long_kept) and production is no longer short."""
    with _on("2026-12-16"): yield


def _short(setting):
    """Production is short: the room after a Rs 50 spend cannot keep the month's slots (the v9.4a pin's own figures)."""
    setting("GROWTH_ALLOWANCE_INR", "700"); setting("BUDGET_CEILING_INR", "1000"); setting("BUDGET_FLOOR_INR", "1000")


def _judge(monkeypatch, ready):
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (ready, "ready" if ready else "the stills look is not proven yet"))


def test_judge_not_ready_and_production_short_the_precondition_is_allowed_and_the_extra_is_not(monkeypatch, setting):
    _short(setting); _judge(monkeypatch, False)
    ok, why = G.extras_allowed(50, kind="precondition"); assert ok is True and "precondition" in why, why
    ok, why = G.extras_allowed(50, kind="extra"); assert ok is False and "protect production" in why, why


@pytest.mark.parametrize("day,kept", [("2026-12-26", True), ("2026-12-27", False), ("2026-12-31", False), ("2027-02-23", True), ("2027-02-24", False)])
def test_in_a_months_last_five_days_the_long_videos_money_no_longer_stops_an_extra(monkeypatch, setting, day, kept):
    """P1's rule at the money door: while no long video may start, one long video's money is kept up to the sixth day before a month's end; then it is there for the rest."""
    _short(setting); _judge(monkeypatch, True); assert core.DEFAULTS["LONG_RELEASE_DAYS"][0] == "5" and PD.JUDGED_KINDS == ("short", PD.SETFILM)      # Job 61: the story road's long films have their judge; "long" stays out
    with _on(day): assert G.long_kept() == int(kept) and G.extras_allowed(50, kind="extra")[0] is not kept, day


def test_the_real_judge_with_no_calibration_row_is_not_ready_so_the_precondition_passes(monkeypatch, setting):
    monkeypatch.setattr(PD, "LEGACY", False); _short(setting)
    assert PD.judge_ready()[0] is False
    assert G.extras_allowed(50, kind="precondition")[0] is True and G.extras_allowed(50, kind="extra")[0] is False


def test_judge_ready_and_production_short_the_precondition_is_refused_as_an_extra(monkeypatch, setting):
    _short(setting); _judge(monkeypatch, True)
    assert G.extras_allowed(50, kind="precondition") == G.extras_allowed(50, kind="extra")
    ok, why = G.extras_allowed(50, kind="precondition"); assert ok is False and "protect production" in why, why


@pytest.mark.parametrize("ready", [False, True])
def test_the_growth_allowance_used_refuses_both(monkeypatch, setting, ready):
    _judge(monkeypatch, ready); setting("GROWTH_ALLOWANCE_INR", "40")
    for kind in ("precondition", "extra"):
        ok, why = G.extras_allowed(50, kind=kind); assert ok is False and "allowance" in why, (kind, why)


@pytest.mark.parametrize("ready", [False, True])
def test_the_90_percent_guard_refuses_both(monkeypatch, setting, ready):
    _judge(monkeypatch, ready); monkeypatch.setattr(G, "_guard_alert", lambda: None)
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 0.95 * G.cap_inr())
    for kind in ("precondition", "extra"):
        ok, why = G.extras_allowed(50, kind=kind); assert ok is False and "of the cap" in why, (kind, why)


def test_with_room_both_are_allowed_and_the_extra_is_unchanged(monkeypatch, setting):
    for ready in (False, True):
        _judge(monkeypatch, ready)
        assert G.extras_allowed(50, kind="extra") == (True, "ok")
        assert G.extras_allowed(50, kind="precondition")[0] is True


def test_a_judge_that_cannot_be_read_makes_the_precondition_an_extra(monkeypatch, setting):
    _short(setting); monkeypatch.setattr(PD, "judge_ready", lambda form=None: (_ for _ in ()).throw(RuntimeError("store down")))
    assert G.extras_allowed(50, kind="precondition") == G.extras_allowed(50, kind="extra") and G.extras_allowed(50, kind="precondition")[0] is False


def test_the_stills_proof_asks_the_money_door_as_a_precondition(monkeypatch, tmp_path):
    from whatifs import stillsproof as SPF, filmjudge as FJ
    asked = []
    monkeypatch.setattr(FJ, "bases", lambda folder=None: [(n, "x") for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)])
    monkeypatch.setattr(FJ, "run_bound", lambda: 600.0)
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append((est, kind)) or (False, "no"))
    row = SPF.calibrate(work=str(tmp_path / "w"), look=lambda src, ep: None)
    assert asked == [(core.S("STILLS_PROOF_MOST_INR", float), "precondition")] and row["status"] == "fail", (asked, row)
