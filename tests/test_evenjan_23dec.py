"""The desk's ruling of 23 Dec 2026 on his item 867 ("Make it 23"): January makes its own Shorts (27 by the rate since 25 Dec 2026), spread over the month; what December did not make is not laid on top (cell
MAKEUP_FROM ships as 2027-01). A Sheet seeded with the old empty cell is moved once, and a first look of January taken under the old rule carries nothing any more."""
import datetime as dt
import pytest, time_machine
from tests.test_g2b_hit_23dec import gaps
from tests.test_hitjoin_22dec import JAN, T, planned, rows, world      # noqa: F401  (world: the fixture)
from whatifs import cellmoves as CM, core, makeup as MU, manage as MG, push as PU, shorts2 as SH

JAN4, FEB2 = T("2027-01-04 06:00"), T("2027-02-02 06:00")
CELLS = ("PUSH_WEEK_SHORTS", "PUSH_MONTH_SHORTS", "MAKEUP_FROM", "MAKEUP_ON", "MAKEUP_CARRY", "MAKEUPFROM_FLIPS_DONE", "SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "PUSH_SHORTS_PER_WEEK")

def cell(k): return next((str(r.get("value", "")) for r in rows("Settings") if r.get("key") == k), None)
def forget(k): core.store().replace("Settings", [r for r in rows("Settings") if r.get("key") != k]); core.settings(refresh=True)
def shorts(mk, days): core.store().append("Specials", [{"ts": f"{mk}-{d:02d}T10:00:00Z", "id": f"SH{mk[-2:]}{d}", "kind": "short", "format": "D", "status": "POSTED", "made": f"{mk}-{d:02d}T10:20:00Z"} for d in days])
def notices(): return [r for r in rows("Owner_Actions") if r.get("kind") == "carry"]

@pytest.fixture
def ships(setting):
    """The cells as they ship, his push on."""
    for k in CELLS: setting(k, core.DEFAULTS[k][0])
    setting("PUSH_ON", "TRUE"); return setting

@pytest.fixture
def seeded(ships):
    """His Sheet as the version before seeds it: the cell stands there, empty."""
    ships("MAKEUP_FROM", ""); return ships


# ------------------------------------------------------------------ a. the default
def test_what_december_did_not_make_is_not_laid_on_january(ships):
    shorts("2026-12", (7, 10))
    with time_machine.travel(JAN4):
        assert MU.short_left_over("2026-12") > 0 and MU.turn(JAN4) == (0, 0) and MU.month_count("2027-01") == 27 and notices() == []

def test_what_january_does_not_make_is_carried_into_february_as_before(ships):
    shorts("2027-01", range(1, 21))
    with time_machine.travel(FEB2): left = MU.short_left_over("2027-01"); assert left > 0 and MU.turn(FEB2)[0] == left


# ------------------------------------------------------------------ b. his Sheet is moved once
def test_an_empty_cell_of_the_old_default_moves_once(seeded):
    assert MG.makeupfrom_upgrade(core.store()) == ["MAKEUP_FROM"] and cell("MAKEUP_FROM") == core.S("MAKEUP_FROM") == "2027-01" and cell("MAKEUPFROM_FLIPS_DONE")
    core.set_setting("MAKEUP_FROM", ""); assert MG.makeupfrom_upgrade(core.store()) == [] and cell("MAKEUP_FROM") == ""      # emptied after the move: that is somebody's word, and it stays

def test_a_month_typed_in_the_cell_stays(ships):
    ships("MAKEUP_FROM", "2026-11"); ships("MAKEUP_CARRY", "2027-01:16:0")
    with time_machine.travel(JAN4): assert MG.makeupfrom_upgrade(core.store()) == [] and cell("MAKEUP_FROM") == "2026-11" and MU.carried("2027-01") == (16, 0)

def test_the_first_job_after_the_merge_moves_it(seeded, monkeypatch):
    for k, v in (("GITHUB_SHA", "c" * 40), ("GITHUB_REF", "refs/heads/main"), ("GITHUB_RUN_ID", "7")): monkeypatch.setenv(k, v)
    seeded("CELLS_EVERY_JOB_ON", "TRUE"); seeded("CELLS_AT", ""); assert CM.first_job("tick") and cell("MAKEUP_FROM") == "2027-01"


# ------------------------------------------------------------------ c. a first look of January taken under the old rule
@pytest.mark.parametrize("row", [True, False])
def test_the_first_look_of_january_under_the_old_rule_carries_nothing_any_more(seeded, row):
    shorts("2026-12", (7, 10))
    with time_machine.travel(JAN4):
        took = MU.turn(JAN4); assert took[0] > 0 and MU.month_count("2027-01") == 27 + took[0] and [r["status"] in ("OPEN", "QUEUED") for r in notices()] == [True]
        if not row: forget("MAKEUP_FROM")                                                # the Sheet of the version before that: no such cell at all
        MG.makeupfrom_upgrade(core.store())
        assert cell("MAKEUP_CARRY") == "2027-01:0:0" and MU.turn(JAN4) == (0, 0) and MU.month_count("2027-01") == 27      # the turn is not taken a second time
        assert [r["status"] for r in notices()] == ["ANSWERED"]                            # the line that promised them leaves his screen
        core.set_setting("MAKEUP_CARRY", "2027-01:1:0"); MG.makeupfrom_upgrade(core.store()); assert MU.carried("2027-01") == (1, 0)      # once: a Short given up later is still made up

def test_what_january_left_to_february_is_not_touched(seeded):
    seeded("MAKEUP_CARRY", "2027-02:3:1")
    with time_machine.travel(FEB2): assert MG.makeupfrom_upgrade(core.store()) == ["MAKEUP_FROM"] and MU.carried("2027-02") == (3, 1)


# ------------------------------------------------------------------ d. January walked hour by hour at his monthly cells after his tap (Rs 13,250), two Shorts made in December
def his_money():
    for k, v in (("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("MONTH_CAP_OVERRIDES", "")): core.set_setting(k, v)

def days(): return sorted(core.parse_iso(r["ts"]) for r in rows() if str(r["ts"]).startswith("2027-01") and SH._made(r))

def test_january_walked_makes_26_of_its_27_spread_to_the_26th(world):
    """25 Dec 2026: the code no longer decides 23 or 27 - January counts 27 by its rate, and on the older road Rs 13,250 pays 26 of them."""
    shorts("2026-12", (7, 10)); world.now = JAN; PU.start(JAN); his_money(); world.walk(JAN, 31); d = days()
    assert planned("2027-01") == len(d) == 26 and d[-1].day >= 25 and gaps("2027-01") <= 6 and len({t.date() for t in d}) == 26, [t.strftime("%d %H:%M") for t in d]

def test_january_begun_under_the_old_rule_ends_at_26_without_ten_silent_days(world, setting):
    setting("MAKEUP_FROM", ""); setting("MAKEUPFROM_FLIPS_DONE", ""); shorts("2026-12", (7, 10)); world.now = JAN; PU.start(JAN); his_money()
    world.walk(JAN, 2); assert MU.carried("2027-01")[0] > 0; MG.makeupfrom_upgrade(core.store()); world.walk(JAN + dt.timedelta(days=2), 29); d = days()
    assert planned("2027-01") == len(d) == 26 and gaps("2027-01") <= 7, [t.strftime("%d %H:%M") for t in d]


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
