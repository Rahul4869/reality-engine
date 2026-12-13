"""v12 B9 step 6 - A LINE OF HIS THAT WAS NOT TAKEN IS SAID (DESIGN_B9 3.L.2; MISS B 195, issue 218): a line `take` could not use is told to him once
per line with the reason, the reason travels with the plan to the check makers_line, and a notice that failed at take is written at the gate.
No clock, no randomness."""
import json
import pytest
from whatifs import core, maker as MK, notify as NT, contract as CON
from whatifs.org import verdicts as VER

BAD = "Subscribe for more."
CLEAN = "[DIRECTOR] And that is the day."
D = {"ladder": "SHP"}
NO_LINE = "he gave no line for this topic: none is spoken, none is written"

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting, monkeypatch):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")
    setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)

def T(s): return core.parse_iso(s)
def _vrow(ref): return next((r for r in core.store().rows("Owner_Verdicts") if r.get("ref") == ref), None)
def _told(): return [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "maker_line"]
def _setup(ref="SHP", topic="kettles", line=BAD, seen="2026-11-20T10:00:00Z"):
    st = core.store()
    st.append("Ladder", [{"id": ref, "topic": topic, "title": "Kettle Short", "state": "PROMOTED"}])
    st.append("Owner_Verdicts", [{"ref": ref, "kind": "short", "title": "Kettle Short", "topic": topic, "maker_line": line, "line_seen": seen, "line_used": "", "told": ""}])
def _ctx(no, told=""):
    return {"units": [], "description": "", "maker": None, "maker_used": "", "maker_states": [], "ep": "EPT1", "maker_no": no, "maker_told": told}
def _was_told(why): return (CON.PASS, f"his line was not usable ({why}); he was told"[:380])

def test_an_unusable_edited_line_is_told_once_with_the_reason():
    _setup(); ok, why = MK.usable(BAD)
    assert not ok and MK.take(D, "EPT1", CLEAN) is None
    t = _told(); assert len(t) == 1 and why in t[0]["text"] and "on the row of 'Kettle Short'" in t[0]["text"] and "SHP" not in t[0]["text"], t      # JOINB: W6 (0673218) - the card names the row by its video's title, never its id
    assert t[0]["text"].startswith("Your line for 'Kettle Short' was not used in this video: ") and t[0]["tier"] == "week", t
    assert f"unused|{MK._sha(BAD)}" in VER._js_list(_vrow("SHP")["told"])

def test_the_same_line_is_not_told_twice():
    _setup(); MK.take(D, "EPT1", CLEAN); MK.take(D, "EPT2", CLEAN)
    assert len(_told()) == 1

def test_a_line_refused_at_typing_is_not_told_again(setting):
    setting("OWNER_VERDICT_SINCE", "2026-11-01T00:00:00Z")
    _setup(line="Subscribe  for more.", seen="")                    # two spaces: the REAL sync judges it as typed, the REAL take as a single-spaced line
    VER.sync(now=T("2026-11-27T12:00:00Z"))
    t = _told(); assert len(t) == 1 and "is not used" in t[0]["text"] and f"refused|{MK._sha(BAD)}" in VER._js_list(_vrow("SHP")["told"]), t
    assert MK.take(D, "EPT1", CLEAN) is None and len(_told()) == 1

def test_an_edited_line_is_told_again():
    _setup(); MK.take(D, "EPT1", CLEAN)
    new = "Please subscribe now."; assert not MK.usable(new)[0]
    core.store().update("Owner_Verdicts", "ref", "SHP", {"maker_line": new, "line_seen": "2026-11-21T10:00:00Z"})
    MK.take(D, "EPT2", CLEAN); assert len(_told()) == 2 and f"unused|{MK._sha(new)}" in VER._js_list(_vrow("SHP")["told"])

def test_the_check_says_not_usable_never_no_line():
    _setup(); MK.take(D, "EPT1", CLEAN); no = MK.refusal(D)
    assert no == {"ref": "SHP", "why": MK.usable(BAD)[1], "sha": MK._sha(BAD)}
    assert CON.p_makers_line(_ctx(no, _vrow("SHP")["told"])) == _was_told(no["why"])

def test_a_refusal_he_was_not_told_fails():
    _setup(); no = MK.refusal(D)
    assert CON.p_makers_line(_ctx(no, "")) == (CON.FAIL, "a line of his could not be used and he was not told")

def test_no_line_is_still_no_line():
    core.store().append("Ladder", [{"id": "SHP", "topic": "kettles", "title": "Kettle Short", "state": "PROMOTED"}])
    assert MK.refusal(D) is None and MK.take(D, "EPT1", CLEAN) is None and _told() == []
    assert CON.p_makers_line(_ctx(None)) == (CON.PASS, NO_LINE)

def test_the_plan_and_the_gate_carry_the_refusal():
    src = open("whatifs/episode.py", encoding="utf-8").read()
    lines = ('    mk_no = MAKER.refusal(d) if MAKER.on() and not mk else None', '    S0["maker_no"] = mk_no\n', '    no_ = S_.get("maker_no") if not mk_ else None\n',
             '    if no_: MAKER.retell(no_)', '    cctx["maker_no"] = no_; cctx["maker_told"] = str((VER_._row(no_["ref"]) or {}).get("told") or "") if no_ else ""\n')
    for l in lines: assert src.count(l) == 1, l
    at = [src.index(l) for l in lines]
    assert src.index("mk = MAKER.take(d, ep, clean)") < at[0] < at[1] < src.index('cctx["maker_used"]') < at[2] < at[3] < at[4]

def test_off_nothing_is_told_and_the_words_are_todays(setting):
    setting("DESK_CLOCK_ON", "FALSE"); _setup()
    assert MK.take(D, "EPT1", CLEAN) is None and _told() == [] and MK.refusal(D) is None and MK.retell({"ref": "SHP", "why": "x", "sha": MK._sha(BAD)}) is None
    assert _told() == [] and CON.p_makers_line(_ctx(MK.refusal(D))) == (CON.PASS, NO_LINE)

def test_with_the_strategy_off_he_is_still_told(setting):
    setting("STRATEGY_ON", "FALSE"); _setup()
    MK.take(D, "EPT1", CLEAN); no = MK.refusal(D)
    assert len(_told()) == 1 and CON.p_makers_line(_ctx(no, _vrow("SHP")["told"])) == _was_told(no["why"])

def test_with_two_screens_off_he_is_still_told(setting):
    """RULINGS_U3r B (iii) (CODEREVIEW_B9_2 B iii): `_unused`, `refusal` and `retell` read the CELL DESK_CLOCK_ON alone, never DESK.clock_on() (DESIGN_B9
    689-690, REVIEW change 5): the two-screens desk's clock (FIX-B9a) promises hours and weighs rows; the maker's notice does neither, so a line of his
    that was not used is told with TWO_SCREENS_ON off too (MISS B 195)."""
    setting("TWO_SCREENS_ON", "FALSE"); _setup()
    MK.take(D, "EPT1", CLEAN); no = MK.refusal(D)
    assert no and no["sha"] == MK._sha(BAD) and len(_told()) == 1 and CON.p_makers_line(_ctx(no, _vrow("SHP")["told"])) == _was_told(no["why"])

def test_a_notice_that_failed_at_take_is_written_at_the_gate(monkeypatch, setting):
    _setup(); real = VER.note
    def boom(*a, **k): raise RuntimeError("the Sheet did not answer")
    monkeypatch.setattr(VER, "note", boom)
    assert MK.take(D, "EPT1", CLEAN) is None and _told() == [] and "unused|" not in str(_vrow("SHP")["told"] or "")
    monkeypatch.setattr(VER, "note", real)
    no = MK.refusal(D); MK.retell(no)
    assert len(_told()) == 1 and f"unused|{no['sha']}" in VER._js_list(_vrow("SHP")["told"])
    assert CON.p_makers_line(_ctx(no, _vrow("SHP")["told"])) == _was_told(no["why"])
    MK.retell(no); assert len(_told()) == 1                                                   # the same key: never twice
    setting("OWNER_VERDICT_SINCE", "2026-11-01T00:00:00Z")
    _setup(ref="SHQ", topic="spoons", line="Subscribe  now  please.", seen="")             # a line refused at typing (the REAL sync)
    VER.sync(now=T("2026-11-27T12:00:00Z")); n = len(_told()); assert n == 2
    no2 = MK.refusal({"ladder": "SHQ"}); assert no2 and MK.retell(no2) is None and len(_told()) == n
