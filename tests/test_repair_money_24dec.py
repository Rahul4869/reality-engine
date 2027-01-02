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

@pytest.mark.parametrize("job, stops", [("Pipeline", True), ("Films", True), ("Trend Scout", False), ("Keep Alive", False), ("", False)])
def test_the_repair_bot_says_which_fault_stops_the_films(monkeypatch, tmp_path, job, stops):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); monkeypatch.setenv("WF_NAME", job); _fail("boom"); assert RP.main() == 0
    assert len(sent) == 1 and sent[0].startswith("REPAIR.") and sent[0].startswith(STOPS) is stops and "The workflow failed with this traceback" in sent[0]

# ------------------------------------------------------------------ 2 Jan 2027: an open free credit pays a repair first; a drill takes no place; a builder that never began is no try
PLAIN = "REPAIR. The workflow failed with this traceback"
def _line(monkeypatch, left, cover=0.0):
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "lane", lambda now=None: None if left is None else {"open": True, "left_inr": core.S("CREDIT_FLOOR_INR", float) + left}); monkeypatch.setattr(FIN, "cover", lambda now=None: cover)

def test_an_open_free_credit_pays_every_repair_and_none_of_the_months_two(tight, monkeypatch):
    _line(monkeypatch, 5000.0); assert BLD.request_build(PLAIN, "repair") and BLD.request_build(STOPPED, "repair") and len(tight) == 2 and BLD._month_repairs() == 0 and not _rows("build_wait") and not _rows("repair_back")
    assert BLD.repair_shut(False)[0] == "" or "money" not in BLD.repair_shut(False)[0]
    assert not BLD.request_build(PLAIN, "feature")      # an order that is no repair keeps its door

@pytest.mark.parametrize("left, cover", [(None, 0.0), (0.0, 0.0), (5.0, 0.0)])
def test_a_closed_or_an_empty_credit_changes_nothing(tight, monkeypatch, left, cover):
    _line(monkeypatch, left, cover); assert not BLD.request_build(PLAIN, "repair") and tight == [] and len(_rows("build_wait")) == 1

def test_past_what_the_credit_may_cover_this_month_it_gives_no_room(monkeypatch):
    most = core.S("CREDIT_COVER_MONTH_MAX_INR", float); monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False)
    _line(monkeypatch, 5000.0, most); assert BLD._credit_room({"kind": "repair"}) == 0
    _line(monkeypatch, 5000.0, most - 100); assert BLD._credit_room({"kind": "repair"}) == 100 and BLD._credit_room({"kind": "feature"}) == 0

def test_a_build_on_the_credit_may_not_run_past_what_the_credit_holds(tight, monkeypatch):
    left = BLD.est_inr() + 1; _line(monkeypatch, left); assert BLD.request_build(PLAIN, "repair") and 0 < float(tight[0][1]["inputs"]["max_usd"]) * core.S("USD_INR", float) <= left

def test_a_drill_takes_no_place_of_the_months_two(tight, monkeypatch):
    _line(monkeypatch, None); assert BLD.request_build(STOPPED + "\nFile most likely at fault: tools/drill.py. Fix the root cause", "repair") and len(tight) == 1 and BLD._month_repairs() == 0 and not _rows("repair_back")
    assert BLD.request_build(STOPPED, "repair") and BLD._month_repairs() == 1

@pytest.mark.parametrize("usd, again", [("0", True), ("0.4", False), (None, False)])
def test_a_builder_that_never_said_a_word_is_no_try_of_the_week(monkeypatch, tmp_path, usd, again):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); bill = "ab" * 8
    def build(spec, kind="tweak", **k): sent.append(spec); BLD.LAST["bill"] = bill; core.cost(G.BUILD_ITEM, "anthropic", 1, 1.5, "build", role=G.BUILD_ITEM, basis="estimate", cid=bill); core.flush_costs(); return True
    monkeypatch.setattr(BLD, "request_build", build); _fail("boom"); assert RP.main() == 0 and len(sent) == 1
    if usd is not None: assert "settled" in BLD.build_paid(bill, usd)
    _fail("boom"); assert RP.main() == 0 and len(sent) == (2 if again else 1)
