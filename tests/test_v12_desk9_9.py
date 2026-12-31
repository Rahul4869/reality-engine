"""v12 B9 step 9 (DESIGN_B9 3.L.5): the rehearsal walks a late input of his by the cap's road; B9's knowledge is seeded. No clock: NOW is fixed."""
import datetime as dt, json, os, re
import pytest
from whatifs import core
from whatifs.org import desk as DESK

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 11, 27, 9, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def _clock_on(setting):
    setting("STRATEGY_ON", "TRUE"); setting("DESK_CLOCK_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")      # the desk as shipped: `late` is called by `_tick_two` only

def _late(): return [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "desk_late"]

def test_the_rehearsal_walks_a_late_input():
    from tools import rehearsal as RH
    line = RH.desk_late(NOW)
    told = _late(); assert len(told) == 1 and "this month's money" in told[0]["text"], told
    assert line.startswith("desk: input ") and line.endswith("check owner_memos_honoured PASS"), line

def test_the_rehearsal_names_the_cell_that_is_off(setting):
    """CODEREVIEW_B9_2 A: with the clock off by TWO_SCREENS_ON the rehearsal's line is not blank - it names the cell, as contract.py's N/A reason does."""
    from tools import rehearsal as RH
    setting("TWO_SCREENS_ON", "FALSE")
    line = RH.desk_late(NOW)
    assert line and "TWO_SCREENS_ON" in line and "DESK_CLOCK_ON" not in line and _late() == [], line

def test_the_rehearsal_leaves_the_cap_as_it_was(setting, monkeypatch):
    from tools import rehearsal as RH
    setting("DESK_MONTHLY_CAP_INR", "40"); RH.desk_late(NOW); assert core.S("DESK_MONTHLY_CAP_INR") == "40"
    monkeypatch.setattr(DESK, "tick", lambda now=None: [])                     # a walk that fails half way still puts the cap back
    with pytest.raises(AssertionError): RH.desk_late(NOW)
    assert core.S("DESK_MONTHLY_CAP_INR") == "40"

def test_the_rehearsal_calls_it():
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    assert src.count("def desk_late(") == 1 and src.count("desk_late(") == 2 and "        print(desk_late())" in src     # one call, outside its own def, in run()

def test_b9s_knowledge_is_seeded():
    data = json.load(open(os.path.join(ROOT, "whatifs", "org", "seed", "build.json"), encoding="utf-8"))
    items = next(v for v in data.values() if isinstance(v, list)); b9 = {i["key"]: i for i in items if i.get("batch") == "B9"}
    assert set(b9) == {"b9.src_1", "b9.src_2", "b9.src_3", "b9.src_4", "b9.src_5", "b9.takeaway"}, sorted(b9)
    for k, i in b9.items():
        assert i["evidence"] and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]) for e in i["evidence"]) and i["applied_in"], k
        for a in i["applied_in"]:
            path, _, name = a.partition(":"); assert os.path.exists(os.path.join(ROOT, *path.split("/"))) or path.startswith("handoff_v12/"), a
            if name: assert f"def {name}(" in open(os.path.join(ROOT, *path.split("/")), encoding="utf-8").read(), a
    assert b9["b9.takeaway"]["kind"] == "takeaway" and len(items) == len({i["key"] for i in items})
