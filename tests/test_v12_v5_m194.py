"""v12 V5 step 10 (miss 194, open issue 217): the similarity guard says when it could not look - an unreadable tab of earlier fingerprints raises instead of
answering 0, the draw carries no similarity, and check `originality` holds the film at the script gate. No keys, no network, no clock."""
import pytest
from whatifs import core, contract as CT, similarity as SIM, notify as NT, room as ROOM
from whatifs.sampler import draw as DRAW

TEXT = " ".join(f"line {i} the pillows rose over the city at noon and nobody could explain the number {i * 7}" for i in range(40))
OTHER = " ".join(f"Nana Rosa pours tea while the ocean drains away step {i} quietly" for i in range(40))

@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(NT, "send", lambda *a, **k: "x")          # a near copy writes to the owner by design; none of it goes anywhere here

def _unreadable(monkeypatch):
    """The tab of earlier fingerprints cannot be read (the Sheet is down); every other tab reads as before."""
    real = core.store().rows
    def rows(tab):
        if tab == "Script_Fingerprints": raise RuntimeError("Sheets 503: down")
        return real(tab)
    monkeypatch.setattr(core.store(), "rows", rows)

def test_an_unread_tab_raises_instead_of_answering_zero(monkeypatch):
    assert core.S("SIMILARITY_STRICT_ON", bool) is True          # the cell is TRUE as shipped
    _unreadable(monkeypatch)
    with pytest.raises(RuntimeError, match="Sheets 503"): SIM.check(TEXT, "E1")
    assert "Raises when the tab of earlier fingerprints cannot be read" in SIM.check.__doc__

def test_a_draw_without_a_similarity_is_held_at_the_script_gate(monkeypatch):
    _unreadable(monkeypatch)
    d = DRAW("EPM194", "collective"); ROOM.run_room(d, "EPM194")          # the real road: room.py catches the error, logs it and leaves the key unset
    assert "script_similarity" not in d
    assert CT.p_similarity({"d": d}) == (CT.FAIL, "the similarity guard did not run")          # the film is held at the script gate by check originality

def test_a_read_tab_compares_as_before():
    assert SIM.check(TEXT, "E1") == (0.0, "")                       # the first film: the tab is read, empty, and the film passes
    s, who = SIM.check(TEXT + " one new line at the end", "E2")
    assert who == "E1" and s > 0.5                                    # a near copy of an earlier script is found, as before
    assert SIM.check(OTHER, "E3")[0] < 0.2
    assert [r["episode_id"] for r in core.store().rows("Script_Fingerprints")] == ["E1", "E2", "E3"]      # the signature is stored as before

def test_the_switch_off_answers_zero_as_built(monkeypatch, setting):
    assert core.DEFAULTS["SIMILARITY_STRICT_ON"][0] == "TRUE"       # the cell exists, TRUE as shipped
    setting("SIMILARITY_STRICT_ON", "FALSE"); _unreadable(monkeypatch)
    assert SIM.check(TEXT, "E1") == (0.0, "")                       # FALSE = the unread tab answers 0 as built
    d = DRAW("EPM194B", "collective"); ROOM.run_room(d, "EPM194B")
    assert d["script_similarity"] == 0.0 and CT.p_similarity({"d": d})[0] == CT.PASS

def test_the_real_store_raises_on_a_failed_read_and_answers_empty_for_a_tab_read_empty(monkeypatch):
    """REVIEW CHANGE 5: the step rests on `store().rows` RAISING when the Sheet cannot be read; an empty tab that WAS read is [] (the first film passes)."""
    class Resp:
        def __init__(self, code, body): self.status_code = code; self.text = body
        def json(self): return {}
    monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core, "_store", core.SheetStore("sheet-id"))
    monkeypatch.setattr(core.requests, "request", lambda *a, **k: Resp(403, "forbidden"))
    with pytest.raises(RuntimeError, match="Sheets 403"): core.store().rows("Script_Fingerprints")
    with pytest.raises(RuntimeError, match="Sheets 403"): SIM.check(TEXT, "E1")          # the guard raises with the REAL store too
    monkeypatch.setattr(core.requests, "request", lambda *a, **k: Resp(200, ""))
    assert core.store().rows("Script_Fingerprints") == []
    assert SIM.check(TEXT, "E1") == (0.0, "")                       # read and empty: passes


def _write_fails(monkeypatch, method):
    """The tab of earlier fingerprints READS fine; writing the film's own fingerprint (`append`, or `update` for a re-scripted episode) raises (the Sheet is busy)."""
    st = core.store(); real = getattr(st, method)
    def write(tab, *a, **k):
        if tab == "Script_Fingerprints": raise RuntimeError("Sheets busy after retries")
        return real(tab, *a, **k)
    monkeypatch.setattr(st, method, write)

def test_a_near_copy_that_was_found_is_never_answered_as_zero_when_the_write_after_it_fails(monkeypatch, setting):
    """FX-B (readers' finding MG-B-CR 1, SILENTFAIL 1, TESTGAP 1; GAP_U3 row 194 closed whole): step 10 moved only the READ out of the `try`; the fingerprint write and the
    owner card after a near copy was found were still inside it, so a failing write threw away the likeness the loop had just computed and the copy passed originality."""
    near = TEXT + " one new line at the end"
    assert SIM.check(TEXT, "E1") == (0.0, "")
    _write_fails(monkeypatch, "append")
    s, who = SIM.check(near, "E2")                                    # the read worked, E2 is 90 % like E1, then the append of E2's own row fails
    assert who == "E1" and s > 0.5, (s, who)                         # the near copy stands: strict mode never answers 0 after it HAS looked
    monkeypatch.undo(); monkeypatch.setattr(NT, "send", lambda *a, **k: "x")
    assert SIM.check(near, "E2")[1] == "E1"                          # (the row of E2 is stored now, so the next case is a RE-script of E2)
    _write_fails(monkeypatch, "update")
    s, who = SIM.check(near + " and another", "E2")                  # a re-scripted episode replaces its row: the `update` fails
    assert who == "E1" and s > 0.5, (s, who)

def test_a_near_copy_found_stands_when_the_owner_card_fails(monkeypatch):
    assert SIM.check(TEXT, "E1") == (0.0, "")
    def boom(*a, **k): raise RuntimeError("Sheets 503: Owner_Actions")
    monkeypatch.setattr(NT, "send", boom)                              # the card of a near copy is written through the same Sheet
    s, who = SIM.check(TEXT + " one new line at the end", "E2")
    assert who == "E1" and s > 0.5, (s, who)

def test_a_draw_whose_script_is_a_near_copy_is_held_when_the_fingerprint_write_fails(monkeypatch):
    first = DRAW("EPM194C", "collective"); ROOM.run_room(first, "EPM194C")                 # the first film's script is fingerprinted
    assert first["script_similarity"] == 0.0
    _write_fails(monkeypatch, "append")
    d = DRAW("EPM194D", "collective"); ROOM.run_room(d, "EPM194D")                         # the same fake script again, and the write of its own row fails
    assert d.get("script_similarity", 0) > core.S("SCRIPT_SIMILARITY_MAX", float), d.get("script_similarity")
    assert CT.p_similarity({"d": d})[0] == CT.FAIL                                         # held at the script gate by check originality, as a read tab with the write working would

def test_with_the_switch_off_a_failing_write_still_answers_zero_as_built(monkeypatch, setting):
    setting("SIMILARITY_STRICT_ON", "FALSE")
    assert SIM.check(TEXT, "E1") == (0.0, "")
    _write_fails(monkeypatch, "append")
    assert SIM.check(TEXT + " one new line at the end", "E2") == (0.0, "")                 # FALSE = as built
