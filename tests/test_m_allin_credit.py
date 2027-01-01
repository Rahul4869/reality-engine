"""JOB 34A A1 (the desk, 19 Dec 2026; his item 830: "his ONE tap"): there is NO second tap. T27b's tap "My Claude credit pays" is gone - not
offered, not typed - and its own tests went with it by that ruling. What it wrote for the Claude credit is written by his ONE tap "Set Rs 20,000
a month" while the Claude lane is open (to 2027-01-10): CREDIT_FLOOR_INR 990 (his item 837: he reported the credit pays; item 811) and the
lane's month cover raised to the credit's usable rest, never past the line's amount less the floor. No cover is held out of a month's cap:
December stands at Rs 15,203 and January reads the cells. With the lane closed the tap leaves both cells as they are. Fake mode, no keys."""
import ast, glob, inspect, json, os
import pytest
from whatifs import core, governor as G, notify as NT, manage as MG, plain as PL, allin as AI
from whatifs.org import finance as FI
from tests.test_m_allin_tap import T, his, _cells, _at, _card, _tap, SIX      # noqa: F401  (his Sheet of 18 Dec)

LINES_JSON = json.dumps([{"usd": 24.68, "from": "2026-12-05", "until": "2026-12-09"}, {"usd": 200.0, "from": "2026-12-13", "until": "2027-01-10"}])
# his CLAUDE_CREDIT_LINES cell holds JSON (finance._data reads only JSON): the two lines the desk read on his Sheet, 18 Dec (PLAN_MENDS_18DEC.md (4b))

CREDIT = ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR")


@pytest.fixture
def cred(his, monkeypatch):
    for mod in (AI, FI, core): monkeypatch.setattr(mod, "now_utc", lambda: his["now"])         # the tap, the lane's own reader and the month's count on ONE planted clock (without FI and core: red from 1 Jan by the date alone)
    core.set_setting("CLAUDE_CREDIT_LINES", LINES_JSON); return his


def test_there_is_no_second_tap(cred):
    assert "credit_pays" not in NT.NAMES and "credit_pays" not in NT.WAITS and "credit_pays" not in NT.KINDS and "credit_pays" not in PL.TABLE
    assert not [n for n in vars(AI) if n.lower().startswith("credit_") and callable(getattr(AI, n))], "no card and no answer of a second tap"
    assert "credit_card" not in inspect.getsource(MG.learn) and not [k for k in core.DEFAULTS if k.startswith("CREDIT_PAYS")]
    _tap(_card())
    for when in ("2026-12-21 06:00", "2026-12-25 06:00", "2027-01-09 06:00"):
        _at(cred, when); AI.card()
    kinds = {r.get("kind") for r in core.store().rows("Owner_Actions")}
    assert "credit_pays" not in kinds and len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all"]) == 1, kinds
    assert "My Claude credit pays" not in AI.card_text() + AI.done_text()      # MOVED BY RULING 8.3: the words follow the cells


def test_the_one_tap_sets_the_floor_and_the_cover_while_the_lane_is_open(cred):
    row = _card(); before = _cells(); out = _tap(row); after = _cells()
    assert not out.startswith(NT.UNDONE), out
    assert {k for k in (set(before) | set(after)) - {"TEXT_MODEL_STATE", "COST_SEEN_STATE"} if before.get(k) != after.get(k)} == set(SIX) | {"MONTH_CAP_OVERRIDES", "BUDGET_ALL_TAP_AT"} | set(CREDIT)
    assert after["CREDIT_FLOOR_INR"] == "990" and after["MONTH_CAP_OVERRIDES"] == "2026-12=15203"
    assert G.cap_inr() == 15203                                                                   # no cover held out of December's cap
    _at(cred, "2027-01-05 06:00"); assert G.cap_inr() == 11500                                    # January reads the cells
    _at(cred, "2027-02-10 06:00"); assert G.cap_inr() == 11500


def test_the_cover_is_the_credits_usable_rest_and_never_past_the_line_less_the_floor(cred):
    core.store().append("Cost_Log", [{"ts": "2026-12-15T06:00:00Z", "provider": "anthropic", "item": "llm", "inr": "500", "usd": "5.05", "episode_id": "EPX", "basis": ""}])
    FI.forget(); _tap(_card()); c = FI.credit()
    cover = float(_cells()["CREDIT_COVER_MONTH_MAX_INR"])
    assert cover == pytest.approx(c["covered_month"] + c["left_inr"] - 990, abs=1)               # 500 covered this month + (the line's rest) - 990
    assert cover <= c["amount_inr"] - 990
    assert FI.cover() <= c["amount_inr"] - 990


def test_after_the_lanes_last_day_the_tap_leaves_the_credits_cells(cred):
    row = _card(); _at(cred, "2027-01-11 06:00"); before = _cells()
    out = _tap(row); after = _cells()
    assert not out.startswith(NT.UNDONE) and all(after.get(k) == before.get(k) for k in CREDIT), (out, {k: after.get(k) for k in CREDIT})
    assert all(after[k] == v for k, v in SIX.items()) and G.cap_inr() == 11500                    # the money cells are written all the same


def test_with_no_lane_the_tap_leaves_the_credits_cells(his):
    before = _cells(); _tap(_card()); after = _cells()                                            # his Sheet's cell as the tap file plants it: no line can be read, so no lane
    assert all(after.get(k) == before.get(k) for k in CREDIT) and G.cap_inr() == 15203


def test_the_tap_twice_changes_nothing_more(cred, monkeypatch):
    row = _card(); _tap(row); after = _cells()
    assert _tap(row).startswith(NT.SETTLED) and _cells() == after
    wrote = []; monkeypatch.setattr(AI, "set_setting", lambda k, v: wrote.append(k))
    AI._answer(dict(row, channel="dash"), AI.CHOICE); assert wrote == []


def test_a_half_written_tap_puts_the_floor_and_the_cover_back(cred, monkeypatch):
    row = _card(); before = _cells(); n = {"k": 0}; real = core.set_setting
    def flaky(k, v):
        n["k"] += 1
        if k == "CREDIT_COVER_MONTH_MAX_INR" and n["k"] == 8: raise RuntimeError("the Sheet said no")
        real(k, v)
    monkeypatch.setattr(AI, "set_setting", flaky)
    out = _tap(row); monkeypatch.setattr(AI, "set_setting", real)
    assert out.startswith(NT.UNDONE) and "nothing changed" in out and n["k"] >= 8, (out, n)
    after = _cells(); assert all(after.get(k) == before.get(k) or (k not in before and str(after[k]) == str(core.DEFAULTS[k][0])) for k in after), after
    assert core.S("CREDIT_FLOOR_INR") == core.DEFAULTS["CREDIT_FLOOR_INR"][0] and not str(after.get("BUDGET_ALL_TAP_AT") or "").strip() and G.cap_inr() == 7775
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["status"] == "OPEN"


def test_without_the_tap_nothing_of_this_moves(cred):
    before = _cells()
    for when in ("2026-12-25 06:00", "2027-01-09 06:00"):
        _at(cred, when); AI.card()
    after = _cells()
    assert all(after.get(k) == before.get(k) for k in CREDIT + tuple(SIX) + ("MONTH_CAP_OVERRIDES",)) and not str(after.get("BUDGET_ALL_TAP_AT") or "")


def test_a_job_cannot_write_these_cells():
    root = os.path.join(os.path.dirname(__file__), "..", "whatifs"); found = []
    for f in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "set_setting" and n.args:
                a = n.args[0]
                if isinstance(a, ast.Constant) and a.value in ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR"): found.append(os.path.basename(f))
    assert set(found) == {"allin.py"}, found
    from whatifs.org import strategy as STR
    assert {"CREDIT_COVER_MONTH_MAX_INR", "CREDIT_FLOOR_INR"} <= set(STR.OWNER_ONLY)
