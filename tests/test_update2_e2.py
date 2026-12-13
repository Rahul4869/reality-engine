"""UPDATE2 E2: the opening line of a Short has at most 8 words. SHORT_HOOK_WORDS_MAX ships 8 (was 12; shortseat reads it); the writer is told "at most 8
words, the stake to you, no lead-in"; format B's own opening (at most six words) stays. A Sheet still at the old 12 moves once (manage.UPDATE1_FLIPS,
the UPDATE 1 move's own done cell); a value he or the learner set stays. Fake mode."""
from whatifs import core, formats as FMT, manage as M


def test_the_cell_ships_8_and_the_writer_is_told_so(setting):
    assert core.DEFAULTS["SHORT_HOOK_WORDS_MAX"][0] == "8"
    setting("SHORT_HOOK_WORDS_MAX", core.DEFAULTS["SHORT_HOOK_WORDS_MAX"][0])
    for f in ("A", "B", "C"):
        br = FMT.short_brief(f)
        assert "at most 8 words, the stake to you, no lead-in" in br, f
        hw = int(br.split("(about ")[1].split(" words at the guide's pace)")[0]); assert hw <= 8, (f, hw)      # the seat's clock may allow fewer, never more
    assert "at most six words" in FMT.SHORT_OPENINGS["pov_words"]                                   # B's own opening stays


def test_a_sheet_still_at_12_moves_once_and_his_own_value_stays(setting):
    setting("UPDATE1_DONE", ""); setting("SHORT_HOOK_WORDS_MAX", "12")
    assert "SHORT_HOOK_WORDS_MAX" in M.update1_move(core.store()) and core.S("SHORT_HOOK_WORDS_MAX") == "8"
    setting("UPDATE1_DONE", ""); setting("SHORT_HOOK_WORDS_MAX", "10")
    assert "SHORT_HOOK_WORDS_MAX" not in M.update1_move(core.store()) and core.S("SHORT_HOOK_WORDS_MAX") == "10" and "SHORT_HOOK_WORDS_MAX=10" in core.S("UPDATE1_DONE")
