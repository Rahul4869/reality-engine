"""Job 100 (c), 1 Jan 2027: a program error is no lesson. Only a reader's own no is told to the next maker; old rows and program errors stay in the tab and teach nobody.
Offline, WI_FAKE=1, invented words only."""
import pytest
from whatifs import comicwrite as CW, core, firsttry as FT


class Ask:
    def __init__(self, *say): self.say = list(say)
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw): return self.say.pop(0) if self.say else {"ok": 1}


@pytest.fixture(autouse=True)
def _on(setting): setting("FIRST_GO_ON", "TRUE")


def purse(): return CW.Purse("F1", spent=lambda ep: 0.0, keep=0, stop=1e9)


def own_no(d):
    if "ok" not in d: raise ValueError("the hero gives up too early, at the bridge")
    return d


def program(d):
    if "ok" not in d: return d["beats"][d["n"]]          # a bug of the reader's code: list indices must be integers or slices, not str
    return d


def test_a_program_error_is_told_to_nobody():
    CW.ask_read(purse(), Ask({"beats": [1], "n": "x"}, {"ok": 1}), "spine", "s", "P", program)
    assert FT.taught("spine") == "" and not any("list indices" in str(r.get("lesson")) for r in core.store().rows("Lessons"))
    with pytest.raises(CW.Held): CW.ask_read(purse(), Ask({"beats": [1], "n": "x"}, {"beats": [1], "n": "x"}), "spine", "s", "P", program)
    assert FT.taught("spine") == ""


def test_a_json_error_and_a_failed_ask_teach_nobody():
    CW.ask_read(purse(), Ask("this is not json at all", {"ok": 1}), "spine", "s", "P", own_no)
    assert FT.taught("spine") == ""
    assert not CW._reader_said(CW._Failed("every model failed")) and not CW._reader_said(ValueError("model did not return valid JSON (length 9; content not logged)"))


def test_a_readers_own_no_still_teaches():
    CW.ask_read(purse(), Ask({"bad": 1}, {"ok": 1}), "spine", "s", "P", own_no)
    assert "gives up too early" in FT.taught("spine")


def test_old_rows_and_program_error_rows_stay_in_the_tab_and_teach_nobody():
    core.store().append("Lessons", [{"ts": "2026-12-30T10:00:00Z", "lesson": "the old fault of the spine", "evidence": f"{FT.TRY}:second:F0", "applies_to": "maker:spine"},
                                    {"ts": "2026-12-31T10:00:00Z", "lesson": "list indices must be integers or slices, not str", "evidence": f"{FT.TRY}:second:F0", "applies_to": "maker:spine"}])
    assert FT.taught("spine") == "" and len([r for r in core.store().rows("Lessons") if r.get("applies_to") == "maker:spine"]) == 2
    core.store().append("Lessons", [{"ts": "2026-12-31T11:00:00Z", "lesson": "the hero wants two things", "evidence": f"{FT.TRY}:second:F0", "applies_to": "maker:spine"}])
    assert FT.taught("spine").endswith("the hero wants two things")
