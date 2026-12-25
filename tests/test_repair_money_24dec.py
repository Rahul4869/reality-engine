"""24 Dec 2026: a repair of a fault that stops the films does not wait for the 1st because the small build money is used up: it takes its cost from what the month still has for films, inside the cap,
at most two a month, told in one line. Every other build keeps the money door of TOOLS PART I. No keys, no network."""
import json
import pytest
from whatifs import core, builds as BLD, governor as G
from tests.test_partb_to import clock      # noqa: F401
from tests.test_tools_i_no_plan import posted, _rows, _build_rows, _full_month      # noqa: F401
from tests.test_repair_hears_shorts import _bench, _fail

STOPS = "REPAIR. It stops the films."; STOPPED = STOPS + " The workflow failed with this traceback"
@pytest.fixture
def tight(posted, setting):      # noqa: F811
    """The month's films need every rupee: the build money (Rs 100) does not hold one build, the month itself has far more."""
    _full_month(setting); setting("TWO_SCREENS_ON", "TRUE"); assert G.build_room_inr(repair=True) < BLD.est_inr() < G.production_room_inr(); return posted

def test_with_room_in_the_month_it_runs_at_once_and_he_reads_one_line(tight):
    assert BLD.request_build(STOPPED, "repair") and len(tight) == 1 and not _rows("build_wait") and len(_build_rows()) == 1
    t, = _rows("repair_back"); assert "inside your limit" in t["text"] and "number 1 of at most 2" in t["text"] and json.loads(t["buttons"]) == []
    assert float(tight[0][1]["inputs"]["max_usd"]) <= core.S("BUILD_MAX_USD", float)

def test_every_other_build_still_waits(tight):
    assert not BLD.request_build("REPAIR. The workflow failed with this traceback", "repair") and not BLD.request_build(STOPPED, "feature") and tight == [] and not _rows("repair_back")

def test_at_most_two_a_month(tight):
    assert [bool(BLD.request_build(f"{STOPPED} {i}", "repair")) for i in range(3)] == [True, True, False] and len(tight) == 2 and len(_rows("build_wait")) == 1
    core.set_setting("REPAIRS_FROM_MONTH", "2026-11|2"); assert BLD._month_repairs() == 0             # another month's count is not this month's

def test_without_room_in_the_month_it_waits(tight, monkeypatch):
    monkeypatch.setattr(G, "production_room_inr", lambda now=None: 10.0); assert G.build_reserve_used_inr() == 0.0 and 110.0 < BLD.est_inr()
    assert not BLD.request_build(STOPPED, "repair") and tight == [] and len(_rows("build_wait")) == 1 and not _rows("repair_back") and BLD._month_repairs() == 0

def test_never_above_the_cap(tight, monkeypatch):
    real = G.monthly_cap_reached; monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: True); assert not BLD.request_build(STOPPED, "repair") and tight == []; monkeypatch.setattr(G, "monthly_cap_reached", real)
    cap = G.cap_inr(); left = BLD.est_inr() + 5; core.cost("clips", "fal", 1, (cap - left) / core.S("USD_INR", float), "ep1"); core.flush_costs()      # the month's money is nearly gone
    before = core.month_spend(); assert before <= cap
    for i in range(3): BLD.request_build(f"{STOPPED} {i}", "repair")
    assert before + sum(float(r["inr"]) for r in _build_rows()) <= cap
    for _u, b in tight: assert float(b["inputs"]["max_usd"]) * core.S("USD_INR", float) <= left       # nor may the build itself run past what is left

def test_the_build_itself_may_not_run_past_what_the_month_holds(tight, monkeypatch):
    left = BLD.est_inr() + 1; assert left < core.S("BUILD_MAX_USD", float) * core.S("USD_INR", float)
    monkeypatch.setattr(G, "production_room_inr", lambda now=None: left - core.S("BUDGET_MAINT_RESERVE_INR", float)); assert BLD.request_build(STOPPED, "repair")
    assert 0 < float(tight[0][1]["inputs"]["max_usd"]) * core.S("USD_INR", float) <= left

def test_a_start_github_refused_is_not_counted(tight, monkeypatch):
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False); assert not BLD.request_build(STOPPED, "repair") and BLD._month_repairs() == 0 and not _rows("repair_back")
    monkeypatch.undo()

@pytest.mark.parametrize("job, stops", [("Pipeline", True), ("Special reel", True), ("Trend Scout", False), ("Keep Alive", False), ("", False)])
def test_the_repair_bot_says_which_fault_stops_the_films(monkeypatch, tmp_path, job, stops):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); monkeypatch.setenv("WF_NAME", job); _fail("boom"); assert RP.main() == 0
    assert len(sent) == 1 and sent[0].startswith("REPAIR.") and sent[0].startswith(STOPS) is stops and "The workflow failed with this traceback" in sent[0]
