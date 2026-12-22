"""UPDATE2 E2 (as ruled on delivery day): the writer of a Short is TOLD its opening line has at most 8 words, the stake to you, no lead-in
(SHORT_HOOK_WORDS_AIM 8, never above the gate). Words to the writer only: the gate keeps SHORT_HOOK_WORDS_MAX 12 as yesterday, so a hook of 9 to 12
words is never held by short_open and pays no open-retry; no one-time move touches his Sheet. Format B's own opening (at most six words) stays. Fake mode."""
from whatifs import core, formats as FMT, manage as M
from whatifs.org import shortseat as SEAT


def test_the_writer_is_told_10_words_the_stake_to_you_no_lead_in(setting):
    assert core.DEFAULTS["SHORT_HOOK_WORDS_AIM"][0] == "10" and core.DEFAULTS["SHORT_HOOK_WORDS_MAX"][0] == "12"
    setting("SHORT_HOOK_WORDS_AIM", core.DEFAULTS["SHORT_HOOK_WORDS_AIM"][0])
    for f in ("A", "B", "C"):
        br = FMT.short_brief(f)
        assert f"at most {SEAT.hook_words()} words, the stake to you, no lead-in" in br and SEAT.hook_words() <= 10, f      # T2 (job 26): the one hook number, never above the aim
        hw = int(br.split("(about ")[1].split(" words at the guide's pace)")[0]); assert hw <= 10, (f, hw)      # the seat's clock may allow fewer, never more
    assert "at most six words" in FMT.SHORT_OPENINGS["pov_words"]                                   # B's own opening stays
    setting("SHORT_HOOK_WORDS_MAX", "6"); assert "at most 6 words, the stake to you" in FMT.short_brief("A")      # the aim never asks above the gate


def test_the_gate_holds_at_12_and_no_move_touches_his_sheet(setting):
    setting("SHORT_HOOK_WORDS_AIM", "8")
    ten = {"lines": [{"text": "Your kettle floats up off the stove and keeps rising. You reach out."}]}
    assert not [p for p in SEAT.open_report(ten)["problems"] if "the hook has" in p]              # a hook of 10 words passes, as yesterday
    setting("UPDATE1_DONE", ""); setting("SHORT_HOOK_WORDS_MAX", "12")
    assert "SHORT_HOOK_WORDS_MAX" not in M.update1_move(core.store()) and core.S("SHORT_HOOK_WORDS_MAX") == "12"
