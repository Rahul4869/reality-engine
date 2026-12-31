"""v12 V4c step 1 (P-E): THE DRAWN LINE FOLLOWS THE ARM - the drawn scenes' one writer's call is in the estimate of a video in the arm at its
bound, absent for a video outside it, and at the share's expected value where no video is named (the month's split, a draft). Each rule both
ways. No keys, no network."""
import datetime as dt
import pytest, time_machine
from whatifs import allin as AI, core, costguard as CG, governor as G, episode as EP, scenes as SCN
from tests.conftest import OLD_CLIPS, OLD_MOTION

DEC = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)


def _drawn(setting, share="25"): setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", share)


def _ids():
    """An id inside and an id outside the arm, found by walking SCN.arm over EP1, EP2, ..."""
    inside = next(f"EP{k}" for k in range(1, 1000) if SCN.arm(f"EP{k}"))
    outside = next(f"EP{k}" for k in range(1, 1000) if not SCN.arm(f"EP{k}"))
    return inside, outside


def _row(L): return next((l for l in L if l["key"] == "drawn_scenes"), None)


def _market(setting, monkeypatch, motion=False):
    """The cells as the code ships them (as tests/test_v12_money.py's market and tests/test_v12_motion.py's ladder) and four long videos left."""
    for k in list(OLD_CLIPS) + (list(OLD_MOTION) if motion else []): setting(k, core.DEFAULTS[k][0])
    setting("MONTH_CAP_OVERRIDES", ""); monkeypatch.setattr(G, "now_utc", lambda: DEC); monkeypatch.setattr(G, "episodes_left_this_month", lambda: 4)
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"), raising=False)      # P1 (governor.long_kept): a month in which long videos may start


def test_the_drawn_line_follows_the_arm(setting, monkeypatch):
    _drawn(setting); setting("TABLE_READ_MODE", "off"); inside, outside = _ids()
    d = {"stills": 50, "living": 8, "kling": 3}
    for kind in ("long", "ladder"):
        monkeypatch.setattr(G, "long_kind", lambda kind=kind: kind)
        on = _row(CG.lines(kind, drawn=True)); assert on and on["inr"] == 38.0 and on["n"] == 1 and on["calls"] == {"text:scene": 1}, on
        assert _row(CG.lines(kind, drawn=False)) is None                                                   # outside the arm: no line at all
        mid = _row(CG.lines(kind)); assert mid["inr"] == 9.5 and mid["n"] == 0.25 and mid["calls"] == {"text:scene": 1}, mid      # no video named: the expected value
        assert EP.est_cost_inr(dict(d, episode_id=inside)) - EP.est_cost_inr(dict(d, episode_id=outside)) == pytest.approx(38, abs=0.01)
        assert G.full_episode_inr(kind=kind, ep=inside) - G.full_episode_inr(kind=kind, ep=outside) == pytest.approx(38, abs=0.01)
    assert EP.est_cost_inr(d) == CG.total(CG.lines("ladder", kling=3, stills=50, living=8, table_read=False))      # a draft has no id: the expected value


def test_the_months_split_holds_the_expected_value(setting, monkeypatch):
    _market(setting, monkeypatch); _drawn(setting, "25"); quarter = G.split(DEC)["need_long_inr"]
    setting("DRAWN_SHARE_PCT", "100"); whole = G.split(DEC)["need_long_inr"]
    assert whole - quarter == pytest.approx(4 * 28.5 * 1.10, abs=1), (whole, quarter)


@pytest.mark.parametrize("day, tap", [("2026-12-16", False), ("2027-01-16", True)])      # THE CALENDAR (22 Dec 2026): Google's Flash costs twice as much from 1 January 2027 (manage.N3_PRICES, "then"): at the seed limit the larger estimate then costs every Short one clip (governor.bridge_of), so MORE money is left with it - from that day the bound is asked at the limit his own tap writes (the smaller of its two)
def test_an_arm_video_plans_with_its_own_bound(setting, monkeypatch, day, tap):
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR") if tap else (): setting(k, dict(AI.cells(False))[k])
    with time_machine.travel(core.parse_iso(day + "T12:00:00Z"), tick=False): _its_own_bound(setting, monkeypatch)


def _its_own_bound(setting, monkeypatch):
    _market(setting, monkeypatch, motion=True); _drawn(setting); inside, outside = _ids(); m = core.S("BUDGET_SAFETY_MARGIN", float)
    a = G.moving_plan("ladder", mine=True, now=DEC, ep=inside); b = G.moving_plan("ladder", mine=True, now=DEC, ep=outside)
    assert a["on"] and b["free_inr"] - a["free_inr"] == pytest.approx(38 * m, abs=1), (a["free_inr"], b["free_inr"])
    setting("DRAWN_EST_BY_ARM_ON", "FALSE"); old = G.moving_plan("ladder", mine=True, now=DEC, ep=outside)
    assert b["living_s"] >= old["living_s"] and b["free_inr"] > old["free_inr"]                           # outside the arm: never fewer living seconds than DRAWN as built


def test_a_share_of_100_is_the_bound(setting):
    _drawn(setting, "100")
    for kind in ("long", "ladder"):
        r = _row(CG.lines(kind)); assert r == _row(CG.lines(kind, drawn=True)) and r["inr"] == 38.0 and r["n"] == 1, r      # the rehearsal's case


def test_the_switch_restores_the_line_everywhere(setting):
    _drawn(setting); inside, outside = _ids(); setting("DRAWN_EST_BY_ARM_ON", "FALSE")
    for kind in ("long", "ladder"):
        for dr in (None, True, False):
            r = _row(CG.lines(kind, drawn=dr)); assert r and r["inr"] == 38.0 and r["n"] == 1, (kind, dr, r)
    assert G.full_episode_inr(kind="long", ep=inside) == G.full_episode_inr(kind="long", ep=outside) == G.full_episode_inr(kind="long")
