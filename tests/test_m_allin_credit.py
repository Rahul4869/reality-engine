"""T27b of job 26 (DUET/JOB26/TAP_FIGURES.md section 1b; his item 837 of 18 Dec: the credit is paying): the second tap "My Claude credit pays",
offered only after his Rs 20,000 tap and only while the Claude lane is open (to 2027-01-10). It writes December 15,940 (only when tapped in December),
removes January's 8,340 (January then reads 11,140), raises the lane's month cover to the credit's usable rest and sets CREDIT_FLOOR_INR 990.
Fake mode, no keys."""
import ast, datetime as dt, glob, json, os
import pytest
from whatifs import core, governor as G, push as PU, notify as NT
from whatifs.org import finance as FI
from tests.test_m_allin_tap import T, his, _cells, _at, _card, _tap      # noqa: F401  (his Sheet of 18 Dec)

LINES_JSON = json.dumps([{"usd": 24.68, "from": "2026-12-05", "until": "2026-12-09"}, {"usd": 200.0, "from": "2026-12-13", "until": "2027-01-10"}])
# his CLAUDE_CREDIT_LINES cell holds JSON (finance._data reads only JSON): the two lines the desk read on his Sheet, 18 Dec (PLAN_MENDS_18DEC.md (4b))

FOUR = ("MONTH_CAP_OVERRIDES", "CREDIT_COVER_MONTH_MAX_INR", "CREDIT_FLOOR_INR", "CREDIT_PAYS_TAP_AT")


@pytest.fixture
def cred(his, monkeypatch):
    from whatifs import allin as AI
    monkeypatch.setattr(AI, "now_utc", lambda: his["now"])                                    # the tap reads the month of its own clock
    core.set_setting("CLAUDE_CREDIT_LINES", LINES_JSON); return his

def _first_tap(): _tap(_card())

def _credit_card():
    from whatifs import allin as AI
    AI.credit_card(); return next((r for r in core.store().rows("Owner_Actions") if r.get("kind") == "credit_pays" and r.get("status") in ("OPEN", "QUEUED")), None)


def test_the_card_waits_for_the_first_tap_and_says_when_to_tap(cred):
    assert _credit_card() is None                                                         # before his Rs 20,000 tap: not offered
    _first_tap(); row = _credit_card()
    assert row and row["text"] == "Tap this only if your Anthropic page shows the USD 200 credit's balance going down."
    assert json.loads(row["buttons"]) == [["My Claude credit pays", "CREDITPAYS"]] and not row.get("expires_at") and row["kind"] not in NT.DEFAULTS
    from whatifs import allin as AI
    assert AI.credit_card() == "" and len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "credit_pays"]) == 1      # once


def test_after_the_tap_december_reads_15940_and_january_11140(cred):
    _first_tap(); assert G.cap_inr() == 13140
    row = _credit_card(); before = _cells(); out = _tap(row); after = _cells()
    assert not out.startswith(NT.UNDONE), out
    assert {k for k in set(before) | set(after) if before.get(k) != after.get(k)} == set(FOUR)
    ov = dict(p.split("=") for p in after["MONTH_CAP_OVERRIDES"].split(","))
    assert ov == {"2026-12": "15940"} and after["CREDIT_FLOOR_INR"] == "990"
    assert G.cap_inr() == 15940
    _at(cred, "2027-01-05 06:00"); assert G.cap_inr() == 11140
    _at(cred, "2027-02-10 06:00"); assert G.cap_inr() == 11140


def test_the_cover_is_the_credits_usable_rest_and_never_past_the_line_less_the_floor(cred):
    _first_tap()
    core.store().append("Cost_Log", [{"ts": "2026-12-15T06:00:00Z", "provider": "anthropic", "item": "llm", "inr": "500", "usd": "5.05", "episode_id": "EPX", "basis": ""}])
    _tap(_credit_card()); c = FI.credit()
    cover = float(_cells()["CREDIT_COVER_MONTH_MAX_INR"])
    assert cover == pytest.approx(c["covered_month"] + c["left_inr"] - 990, abs=1)               # 500 covered this month + (19,800 - 500) - 990
    assert cover <= c["amount_inr"] - 990
    assert FI.cover() <= c["amount_inr"] - 990


def test_tapped_in_january_it_leaves_december_alone(cred):
    _first_tap(); row = _credit_card(); _at(cred, "2027-01-04 06:00")
    _tap(row); ov = dict(p.split("=") for p in _cells()["MONTH_CAP_OVERRIDES"].split(","))
    assert ov == {"2026-12": "13140"} and G.cap_inr() == 11140


def test_after_the_lane_ends_it_is_not_offered_and_writes_nothing(cred):
    _first_tap(); row = _credit_card(); _at(cred, "2027-01-11 06:00")
    from whatifs import allin as AI
    before = _cells()
    out = _tap(row)
    assert out.startswith(NT.UNDONE) and _cells() == before, out
    st = core.store()
    for r in st.rows("Owner_Actions"):
        if r.get("kind") == "credit_pays": st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answer": "x"})
    core.set_setting("CREDIT_PAYS_CARD_AT", "")
    assert AI.credit_card() == ""                                                          # not offered after the line's end


def test_the_tap_twice_changes_nothing_more(cred, monkeypatch):
    from whatifs import allin as AI
    _first_tap(); row = _credit_card(); _tap(row); after = _cells()
    assert _tap(row).startswith(NT.SETTLED) and _cells() == after
    wrote = []; monkeypatch.setattr(AI, "set_setting", lambda k, v: wrote.append(k))
    AI._credit_answer(dict(row, channel="dash"), "CREDITPAYS"); assert wrote == []


def test_a_forged_tap_is_refused(cred):
    _first_tap(); row = _credit_card(); before = _cells()
    for who in ("sheet", "owner"):
        assert NT.answer(row["id"], "CREDITPAYS", who=who).startswith(NT.UNDONE) and _cells() == before, who
    assert NT.answer(row["id"], "CREDITPAYS 2", who="dash").startswith(NT.UNDONE) and _cells() == before


def test_a_half_written_tap_leaves_the_old_cells(cred, monkeypatch):
    from whatifs import allin as AI
    _first_tap(); row = _credit_card(); before = _cells(); n = {"k": 0}; real = core.set_setting
    def flaky(k, v):
        n["k"] += 1
        if n["k"] == 2: raise RuntimeError("the Sheet said no")
        real(k, v)
    monkeypatch.setattr(AI, "set_setting", flaky)
    out = _tap(row); monkeypatch.setattr(AI, "set_setting", real)
    assert out.startswith(NT.UNDONE) and "nothing changed" in out
    after = _cells(); assert all(after.get(k) == before.get(k) or (k not in before and str(after[k]) == str(core.DEFAULTS[k][0])) for k in after), after
    assert G.cap_inr() == 13140


def test_without_the_tap_nothing_of_this_moves(cred):
    _first_tap(); before = _cells()
    for when in ("2026-12-25 06:00", "2027-01-09 06:00"):
        _at(cred, when); _credit_card()
    assert all(_cells().get(k) == before.get(k) for k in FOUR if k != "CREDIT_PAYS_TAP_AT") and not str(_cells().get("CREDIT_PAYS_TAP_AT") or "")


def test_a_job_cannot_write_these_cells():
    root = os.path.join(os.path.dirname(__file__), "..", "whatifs"); found = []
    for f in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "set_setting" and n.args:
                a = n.args[0]
                if isinstance(a, ast.Constant) and a.value in ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR"): found.append(os.path.basename(f))
    assert set(found) <= {"allin.py"}, found
    from whatifs.org import strategy as STR
    assert {"CREDIT_COVER_MONTH_MAX_INR", "CREDIT_FLOOR_INR"} <= set(STR.OWNER_ONLY)


def test_the_daily_job_offers_it():
    import inspect
    from whatifs import manage as MG
    assert "AI.credit_card()" in inspect.getsource(MG.learn)
