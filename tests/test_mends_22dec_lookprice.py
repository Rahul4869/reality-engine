"""MENDS 22 Dec, point 3 (RECHECK_BATCH2 1.15): NO MONEY SET ASIDE FOR A LOOK THAT CANNOT BE BOUGHT. The look bar compares a film with the owner's
reference sheets (cell LOOK_REFS); with none filed its session stops before the paid call (org/look.run: NO_KIT), so its Rs 13 is in no estimate until
a kit is filed. Offline a stand-in kit is looked at, so there the line stays. Fake mode, no keys."""
import json
import pytest
from whatifs import core, costguard as CG
from whatifs.org import look as LOOK

KIT = json.dumps([{"name": "a sheet", "file": "drive-file", "sha": "0" * 64, "keys": ["light"]}])


@pytest.fixture
def online(monkeypatch):
    """The look bar as his pipeline runs it: on, and no stand-in kit."""
    for k in ("LOOK_BAR_ON", "VIEWER_SEAT_ON"): core.set_setting(k, "TRUE")
    monkeypatch.setattr(LOOK, "FAKE", False)

def _look(kind, **k): return [l["inr"] for l in CG.lines(kind, **k) if l["key"] == "look"]


@pytest.mark.parametrize("kind,k", [("short", {"fmt": "D"}), ("short", {"fmt": "S1"}), ("long", {}), ("ladder", {})])
def test_the_look_is_priced_only_while_a_kit_is_filed(online, kind, k):
    from whatifs import governor as G
    def total():
        with G.assume((), None): return CG.total(CG.lines(kind, **k))      # at the cell's own clip seconds: the month's share turns freed rupees into clips
    est = core.S("LOOK_EST_INR", float); core.set_setting("LOOK_REFS", ""); without = total()
    assert _look(kind, **k) == []
    core.set_setting("LOOK_REFS", "[]"); assert _look(kind, **k) == []                      # an empty list holds no sheet
    core.set_setting("LOOK_REFS", KIT); assert _look(kind, **k) == [est]                    # the day he files one it is priced again, by itself
    assert total() == pytest.approx(without + est, abs=0.02)


def test_with_no_kit_the_session_really_buys_nothing(online, monkeypatch, tmp_path):
    """What the price rests on: the run stops at the missing kit, before its one paid call."""
    from whatifs import models as M
    core.set_setting("LOOK_REFS", ""); monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("the look was paid with no kit filed"))
    assert LOOK.kit(str(tmp_path)) == ([], LOOK.NO_KIT) and LOOK.can_look() is False


def test_offline_the_stand_in_kit_is_looked_at_and_priced(monkeypatch):
    for k in ("LOOK_BAR_ON", "VIEWER_SEAT_ON"): core.set_setting(k, "TRUE")
    core.set_setting("LOOK_REFS", ""); assert _look("short", fmt="D") == [core.S("LOOK_EST_INR", float)]
    core.set_setting("LOOK_BAR_ON", "FALSE"); assert _look("short", fmt="D") == [] and LOOK.can_look() is False


def test_the_documented_command_writes_the_page_the_suite_expects_with_or_without_the_offline_switch(tmp_path):
    """CLAUDE.md and the builds' workflow run `python tools/gen_docs.py` bare; the suite compares under WI_FAKE. The look's line made the two differ."""
    import os, subprocess, sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); page = os.path.join(root, "docs", "CURRENT", "SYSTEM.md")
    with open(page, "rb") as f: was = f.read()
    env = {k: v for k, v in os.environ.items() if k != "WI_FAKE"}; env["WI_WORK"] = str(tmp_path)
    try:
        r = subprocess.run([sys.executable, "tools/gen_docs.py"], cwd=root, env=env, capture_output=True, text=True, timeout=300); assert r.returncode == 0, r.stderr[-400:]
        with open(page, "rb") as f: assert f.read() == was
    finally:
        with open(page, "wb") as f: f.write(was)
