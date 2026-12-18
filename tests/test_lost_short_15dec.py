"""LOST SHORT 15 Dec: the Short of 15 Dec was MADE and kept back by the gate of its finished file (status 'FILE_HELD (...)'); nothing ever posts such
a Short, yet the month's make-up counted it as made (makeup.short_made, the first week's count) and not as lost (makeup.short_lost counted only the
unmade) - while shorts2.cadence already treats a kept Short as not made (K3). His month fell one Short short. Now a FILE_HELD Short is a LOST place
of the cadence (shorts2._file_held); a Short kept by the release rule ('HELD (', specials.kept_status) stays as before: his own tap can still post it."""
import pytest

from tests.test_roles_b3 import DEC_MADE, NOW, T, iso, plan, shorts      # noqa: F401 - plan is the make-up's fixture
from whatifs import core, makeup as MU, shorts2 as SH, specials as SP


def _row(status, made, day=6):
    core.store().append("Specials", [{"ts": iso(T(f"2026-12-{day:02d} 12:00")), "id": f"SHL{day}", "kind": "short", "status": status,
                                      "made": iso(T(f"2026-12-{day:02d} 12:20")) if made else ""}])


def test_a_a_short_kept_back_by_the_gate_of_its_file_is_a_lost_place_and_not_made(plan):
    """BROKEN (15 Dec): short_lost 0 and short_made 1 for the Short his month never got."""
    _row("FILE_HELD (short_scenes, short_stranger)", made=True)
    assert MU.short_lost("2026-12") == 1 and MU.short_made("2026-12") == 0      # P1 (job 26): the first week's own count is gone - the carry stays until made
    assert SH._file_held(core.store().rows("Specials")[-1]) and SH._kept(core.store().rows("Specials")[-1])


def test_b_a_short_the_short_gate_held_is_lost_as_before(plan):
    _row("HELD (short_story)", made=False)
    assert MU.short_lost("2026-12") == 1 and MU.short_made("2026-12") == 0 and not SH._file_held(core.store().rows("Specials")[-1])


def test_c_a_short_kept_by_the_release_rule_is_unchanged_not_lost_and_made(plan):
    st = SP.kept_status("not every gate ran (short_look)"); assert st.startswith("HELD (")
    _row(st, made=True)
    r = core.store().rows("Specials")[-1]
    assert SH._kept(r) and not SH._file_held(r) and MU.short_lost("2026-12") == 0 and MU.short_made("2026-12") == 0      # P1 (job 26): no first week's count any more; T5 (job 26, F68): not made in the make-up count either, as in the cadence (K3)


@pytest.mark.parametrize("status,made", [("FILE_HELD (short_scenes, short_stranger)", True), ("HELD at the short gate", False)])
def test_d_the_make_up_gives_the_month_the_place_back_for_a_file_held_short_as_for_a_gate_held_one(plan, status, made):
    """The same month (8 made by 25 Dec, 7 days left, 3 a week reach 11 of 12) with one more Short either kept back by its file's gate or held at the
    short gate: the make-up terms are the same both ways - one more Short a week, the gap shortened."""
    shorts(*DEC_MADE); _row(status, made)
    mm = SH.made_this_month(NOW); assert mm == 8
    w, m, gap = MU.short_terms(NOW, 3, 12, mm)
    assert (w, m) == (max(3, 7 * MU.OWED_DAY_MAX), 12) and gap == pytest.approx(MU.owed_gap(NOW, 4)), (w, m, gap)      # P1 (job 26): owed above the pace
    assert SH.cadence(NOW) == (True, "")
