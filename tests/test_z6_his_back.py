"""JOB 34 Z6: HIS OWN WAY BACK. Ruling B1 of job 26 - a film he refused stays refused on every road, a pass included - met two taps the product itself
offers him: his Approve on the row his own Take it down wrote (U1 J 239: "Changed your mind? Approve puts it back on the schedule") and his Bring it
back of a Part 2 his Undo made private (V4b 6c: "not yet" is no judgement of the film). Both write HELD_BY_OWNER, so the door refused his own tap.
The mend: while one of those two taps is at work, his hold on THAT film does not refuse it (publicdoor.his_back); everything else the door asks is
asked as ever, and no other road, film or refusal is let through. No keys, no network."""
import ast, os
import pytest
from whatifs import core, publicdoor as DOOR
from tests.test_m9_public_door import _ep, NOW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _door_on(monkeypatch):
    monkeypatch.setattr(DOOR, "LEGACY", False)          # the door's own rule: no legacy pass


def _passed(ep, status):
    _ep(ep, status=status); DOOR.record_sent(ep, "a" * 64, "V" + ep); DOOR.record(ep, "pass", {}, "a" * 64, "j1")      # a real pass for the right cut


def test_his_own_way_back_lifts_his_own_hold_on_that_one_film_and_nothing_else():
    _passed("EPB1", "HELD_BY_OWNER"); _passed("EPB2", "HELD_BY_OWNER"); _passed("EPB3", "KILLED")
    core.store().append("Specials", [{"id": "SHB4", "kind": "short", "status": "HELD (his word: Don't publish)", "ts": core.iso(NOW)}])
    DOOR.record_sent("SHB4", "b" * 64, "VSHB4"); DOOR.record("SHB4", "pass", {}, "b" * 64, "j1")
    for road in DOOR.ROADS:                                                     # B1 as it stands: refused on every road, a pass included
        ok, why = DOOR.may_go_public("EPB1", road, None, "long", NOW); assert not ok and why.endswith("the owner refused this film"), (road, why)
    with DOOR.his_back("EPB1"):
        assert not DOOR.his_refusal("EPB1") and DOOR.may_go_public("EPB1", "R6", None, "long", NOW) == (True, "pass")      # his hold, taken back by his own tap
        assert DOOR.his_refusal("EPB2") and not DOOR.may_go_public("EPB2", "R6", None, "long", NOW)[0]                     # never another film
        with DOOR.his_back("EPB3"): assert DOOR.his_refusal("EPB3") and not DOOR.may_go_public("EPB3", "R6", None, "long", NOW)[0]      # KILLED stays refused
        with DOOR.his_back("SHB4"): assert DOOR.his_refusal("SHB4") and not DOOR.may_go_public("SHB4", "R1", None, "short", NOW)[0]     # so does a Short held by his word
        assert not DOOR.his_refusal("EPB1")                                     # an inner way back that closed does not close this one
    assert DOOR.his_refusal("EPB1") and not DOOR.may_go_public("EPB1", "R6", None, "long", NOW)[0]      # the tap is over: refused again, as before it


def test_the_way_back_never_passes_a_film_the_judge_did_not_pass_and_closes_on_a_raise():
    _ep("EPB5", status="HELD_BY_OWNER")                                         # no verdict at all
    with DOOR.his_back("EPB5"):
        ok, why = DOOR.may_go_public("EPB5", "R6", None, "long", NOW); assert not ok and why.endswith("no film verdict"), why
    with pytest.raises(RuntimeError):
        with DOOR.his_back("EPB5"): raise RuntimeError("the tap's own road failed")
    assert DOOR.his_refusal("EPB5") and "EPB5" not in DOOR._HIS_BACK


def _callers():
    """(file, function) of every call of his_back in the package."""
    out = set()
    for base, _dirs, files in os.walk(os.path.join(ROOT, "whatifs")):
        for f in files:
            if not f.endswith(".py"): continue
            p = os.path.join(base, f); src = open(p, encoding="utf-8").read()
            if "his_back" not in src: continue
            for fn in ast.walk(ast.parse(src)):
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) or fn.name == "his_back": continue
                for n in ast.walk(fn):
                    if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "his_back":
                        out.add((os.path.relpath(p, ROOT).replace(os.sep, "/"), fn.name))
    return out


def test_only_his_two_taps_open_the_way_back():
    """The way back is opened by his Approve on his own take-down's row (contract._answer) and by his Bring it back (salvo.back) - by no other code."""
    assert _callers() == {("whatifs/contract.py", "_answer"), ("whatifs/org/salvo.py", "back")}, _callers()
    src = open(os.path.join(ROOT, "whatifs", "contract.py"), encoding="utf-8").read()
    i = src.index("his_back("); head = src.rfind("\n    if len(parts) >= 2 and parts[0].upper() ==", 0, i)
    assert 'startswith(f"decided|{parts[1]}|down|")' in src[head:i].split("\n", 2)[1], src[head:i][:300]      # inside the branch of the take-down's own row, and of no other
    back = open(os.path.join(ROOT, "whatifs", "org", "salvo.py"), encoding="utf-8").read()
    b = back[back.index("\ndef back("):]; b = b[:b.index("\ndef ", 1) if "\ndef " in b[1:] else len(b)]
    assert b.index("if r is None or not e.get(\"yt_id\")") < b.index("his_back(")       # only while his Undo stands (appetite.undone)
