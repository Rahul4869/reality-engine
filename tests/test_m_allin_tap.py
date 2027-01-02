"""T27 of job 26 (his item 795; the figures of DUET/JOB26/TAP_FIGURES.md, the desk, 18 Dec: Rs 20,000 a month for everything, his Gemini Ultra's
Rs 6,500 inside it): ONE card, ONE tap of his writes exactly six cells; a month the tap names stands at its own figure, every other month at the
cells; no mode and no fund lifts a month above it; nothing but his tap writes them. Fake mode, no keys.
JOB 34A A1 (the desk, 19 Dec 2026; his item 830: "his ONE tap"), pins moved by that ruling: December stands at Rs 15,203 (Rs 20,000 less GitHub's
December most at Rs 117 a dollar, USD 41 = Rs 4,797; no cover held out: it was 13,140); there is NO January entry - the tap takes the push's own
January figure out and January reads the cells (it was 8,340); GitHub's most is 2,000 at Rs 117 (it was 2,360), so the cells are 11,500 (11,140).
Help desk 3 ruling 8.3 (19 Dec 2026): GitHub's most follows the ONE read of the code's visibility - these tests' Sheet holds no read, so they pin
the private set (2,000 / 11,500, the careful side); the public set (250 / 13,250) is pinned in tests/test_s1f_visibility.py."""
import ast, datetime as dt, glob, json, os, re
import pytest
from whatifs import core, governor as G, push as PU, notify as NT, manage as MG

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

# his Sheet as the help desk and the desk SAW it on 18 Dec (read-only): these nine rows, no other Settings row
HIS_SHEET_18DEC = (("PAUSED", "TRUE"), ("BUDGET_FLOOR_INR", "6375"), ("BUDGET_CEILING_INR", "6375"), ("MONTH_CAP_OVERRIDES", "2026-12=7775,2027-01=9260"),
                   ("PUSH_ON", "TRUE"), ("PUSH_SAVED", ""), ("PUSH_WROTE", "2026-12=7200,2027-01=9000"),
                   ("CLAUDE_CREDIT_LINES", "24.68 2026-12-05 2026-12-09; 200.0 2026-12-13 2027-01-10"), ("MACHINE_LIMIT_USD", "53.00"))
SIX = {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "2000", "BUDGET_FLOOR_INR": "11500", "BUDGET_CEILING_INR": "11500", "ELEVEN_MONTH_USD": "20"}
NOT_TOUCHED = ("CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR", "PUSH_WINNER_DAYS", "PUSH_MONEY", "PAUSED", "MACHINE_LIMIT_USD", "SHORTS_PER_MONTH",
               "PUSH_SHORTS_PER_WEEK", "PUSH_WROTE", "PUSH_SAVED", "CLAUDE_CREDIT_LINES")


@pytest.fixture
def his(monkeypatch):
    box = {"now": T("2026-12-20 06:00")}
    for mod in (G, PU, NT): monkeypatch.setattr(mod, "now_utc", lambda: box["now"])
    monkeypatch.setattr(G, "breakout_fund_inr", lambda: box.get("fund", 0.0))
    monkeypatch.setattr(G, "last_month_revenue", lambda: box.get("rev", 0.0))
    st = core.store(); st.replace("Settings", [{"key": k, "value": v, "note": ""} for k, v in HIS_SHEET_18DEC]); core._settings_cache = None
    return box

def _cells(): return {r["key"]: r["value"] for r in core.store().rows("Settings")}
def _at(box, s): box["now"] = T(s)

def _card():
    from whatifs import allin as AI
    AI.card(); return next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all" and r.get("status") in ("OPEN", "QUEUED"))

def _tap(row, who="dash", i=0):
    return NT.answer(row["id"], json.loads(row["buttons"])[i][1], who=who)


def test_before_the_tap_the_caps_are_todays(his):
    assert G.cap_inr() == 7775
    _at(his, "2027-01-05 06:00"); assert G.cap_inr() == 9260
    assert G.budget_figure() <= 6375


def test_the_tap_writes_exactly_these_cells(his):
    core.set_setting("MONTH_CAP_OVERRIDES", "2026-12=7775,2027-01=9260,2027-03=5000")      # a month of his own he typed: kept
    row = _card(); before = _cells()
    out = _tap(row)
    after = _cells(); changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    changed -= {"TEXT_MODEL_STATE", "COST_SEEN_STATE"}      # the pipeline's own note (drift.base): which model a role ran on when it was first priced
    assert changed == set(SIX) | {"MONTH_CAP_OVERRIDES", "BUDGET_ALL_TAP_AT"}, changed
    assert all(after[k] == v for k, v in SIX.items())
    ov = dict(p.split("=") for p in after["MONTH_CAP_OVERRIDES"].split(","))
    assert ov == {"2026-12": "15203", "2027-03": "5000"}, ov                                  # JOB 34A A1: December 15,203; January's entry is taken out (it reads the cells); his own month is kept
    assert all(before.get(k) == after.get(k) for k in NOT_TOUCHED)
    assert out == ("Rs 20,000 a month for everything is set. December: AI and services Rs 15,203, GitHub's machines at most Rs 4,797. "
                   "From January: AI and services Rs 11,500, GitHub's machines at most Rs 2,000. Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours."), out      # MONEY SCREEN (his item 1014): every part is named
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["text"] == out                      # the answered card says what was set


def test_the_tap_on_his_sheet_as_it_is_creates_the_missing_rows(his):
    _tap(_card()); c = _cells()
    assert c["BUDGET_ALL_IN_INR"] == "13500" and c["GITHUB_MONTH_MOST_INR"] == "2000" and c["BUDGET_ALL_TAP_AT"].strip()
    assert c["BUDGET_FLOOR_INR"] == c["BUDGET_CEILING_INR"] == "11500"
    assert all(c[k] == v for k, v in HIS_SHEET_18DEC if k != "BUDGET_FLOOR_INR" and k != "BUDGET_CEILING_INR" and k != "MONTH_CAP_OVERRIDES")
    assert "PUSH_MONEY" not in c and "PUSH_SHORTS_PER_WEEK" not in c


def test_december_reads_15203_after_the_tap(his):
    _tap(_card())
    assert G.cells_most_inr() == 11500 and G.cap_inr() == 15203 and G.limit_inr() == 15203      # the month the tap names stands above the cells
    his["fund"] = 1000.0; assert G.cap_inr() == 15203                                            # a fund rides inside it, never on top


def test_january_and_february_read_the_cells_after_the_tap(his):
    """JOB 34A A1: no January entry - before the tap January stood at the push's own Rs 9,260; after it January reads the cells like every later month."""
    _at(his, "2027-01-05 06:00"); assert G.cap_inr() == 9260; _at(his, "2026-12-20 06:00")
    _tap(_card()); assert "2027-01" not in _cells()["MONTH_CAP_OVERRIDES"]
    for when, cap in (("2027-01-05 06:00", 11500), ("2027-02-10 06:00", 11500), ("2027-07-10 06:00", 11500)):
        _at(his, when); assert G.cap_inr() == cap, (when, G.cap_inr())


def test_after_the_tap_no_mode_and_no_fund_lifts_a_month_above_its_figure(his, monkeypatch):
    _tap(_card()); _at(his, "2027-02-10 06:00"); his["fund"] = 1000.0
    assert G.cap_inr() == 11500                                                                   # standard: the fund rides inside, never on top
    his["rev"] = 30000.0; monkeypatch.setattr(G, "budget_mode", lambda: "growth"); assert G.cap_inr() == 11500
    monkeypatch.setattr(G, "budget_mode", lambda: "runway"); assert G.cap_inr() == min(11500, core.S("RUNWAY_CAP_INR", float))


def test_before_the_tap_the_fund_stays_on_top_as_today(his):
    _at(his, "2027-02-10 06:00"); his["fund"] = 1000.0
    assert G.cap_inr() == 6375 + 1000


def test_before_the_tap_a_month_he_set_is_capped_at_his_figure(his):
    """D-PRE (the desk's ruling of 18 Dec): his own override is all-in - a breakout fund rides inside it, before the tap too."""
    his["fund"] = 1000.0
    assert G.cap_inr() == 7775
    _at(his, "2027-01-05 06:00"); assert G.cap_inr() == 9260


def test_the_push_ending_puts_nothing_back(his):
    _tap(_card()); ov = _cells()["MONTH_CAP_OVERRIDES"]
    PU.stop("its date passed", T("2027-02-01 06:00"))
    assert _cells()["MONTH_CAP_OVERRIDES"] == ov and _cells()["PUSH_SAVED"] == ""
    _at(his, "2027-02-10 06:00"); assert G.cap_inr() == 11500


def test_the_tap_twice_changes_nothing_more(his, monkeypatch):
    from whatifs import allin as AI
    row = _card(); _tap(row); after = _cells()
    assert _tap(row).startswith(NT.SETTLED) and _cells() == after                               # the answered card is settled
    wrote = []; monkeypatch.setattr(AI, "set_setting", lambda k, v: wrote.append(k))
    AI._answer(dict(row, channel="dash"), AI.CHOICE); assert wrote == []                         # with the stamp present it writes nothing


def test_a_forged_or_replayed_tap_is_refused(his):
    from whatifs import dash as DA
    row = _card(); before = _cells()
    ok, _w = DA.route("BUDGETALL|20000"); assert not ok and _cells() == before
    assert NT.answer(row["id"], "BUDGETALL 30000", who="dash").startswith(NT.UNDONE) and _cells() == before
    for who in ("sheet", "owner"):
        assert NT.answer(row["id"], "BUDGETALL 20000", who=who).startswith(NT.UNDONE) and _cells() == before, who
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["status"] in ("OPEN", "QUEUED")      # his real tap still works
    assert not _tap(row).startswith(NT.UNDONE) and _cells()["BUDGET_ALL_IN_INR"] == "13500"


def test_a_half_written_tap_leaves_the_old_caps(his, monkeypatch):
    from whatifs import allin as AI
    row = _card(); before = _cells(); n = {"k": 0}; real = core.set_setting
    def flaky(k, v):
        n["k"] += 1
        if n["k"] == 3: raise RuntimeError("the Sheet said no")
        real(k, v)
    monkeypatch.setattr(AI, "set_setting", flaky)
    out = _tap(row)
    assert out.startswith(NT.UNDONE) and "nothing changed" in out, out
    monkeypatch.setattr(AI, "set_setting", real)
    after = _cells(); assert all(after.get(k, before.get(k)) == before.get(k) or (k not in before and str(after[k]) == str(core.DEFAULTS[k][0])) for k in after), after
    assert not str(after.get("BUDGET_ALL_TAP_AT") or "").strip() and G.cap_inr() == 7775
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["status"] == "OPEN"


def test_the_card_is_sent_once_while_paused_and_goes_by_itself(his):
    from whatifs import allin as AI
    assert core.S("PAUSED", bool)
    a = AI.card(); b = AI.card()
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all"]
    assert a and not b and len(rows) == 1 and rows[0]["text"].startswith("Set Rs 20,000 a month for everything"), rows
    assert json.loads(rows[0]["buttons"]) == [["Set Rs 20,000/month", "BUDGETALL 20000"]] and len("Set Rs 20,000/month") <= 20
    assert not rows[0].get("expires_at") and rows[0]["kind"] not in NT.DEFAULTS                  # his silence changes nothing: no clock, no default that acts
    assert rows[0]["dedupe_key"] == "budget_all|20000" and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "card_rule"]
    nums = sorted(set(__import__("re").findall(r"[0-9][0-9,]*[0-9]", rows[0]["text"])))
    assert nums == ["11,500", "13,500", "15,203", "2,000", "20,000", "4,797"] and 15203 + 4797 == 20000 and 11500 + 2000 == 13500, nums      # MONEY SCREEN (his item 1014): every part of the Rs 20,000 and no other number
    assert "My Claude credit pays" not in rows[0]["text"]                                          # JOB 34A A1: one tap - the card names no second one
    for k, v in SIX.items(): core.set_setting(k, v)
    core.set_setting("MONTH_CAP_OVERRIDES", "2026-12=15203,2027-01=9260"); AI.card()               # January's own entry still stands: the cells do not say it yet
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == rows[0]["id"])["status"] in ("OPEN", "QUEUED")
    core.set_setting("MONTH_CAP_OVERRIDES", "2026-12=15203")
    AI.card()
    r = next(r for r in core.store().rows("Owner_Actions") if r["id"] == rows[0]["id"])
    assert r["status"] == "ANSWERED" and str(r["answer"]).startswith(NT.SELF_CLOSED), r


def test_no_card_when_the_cells_already_say_it(his):
    from whatifs import allin as AI
    for k, v in SIX.items(): core.set_setting(k, v)
    core.set_setting("MONTH_CAP_OVERRIDES", "2026-12=15203")
    assert AI.card() == "" and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all"]


def test_the_daily_job_sends_the_card():
    import inspect
    assert "AI.card()" in inspect.getsource(MG.learn)


def test_the_tap_rebuilds_the_money_line(his, monkeypatch):
    told = []; monkeypatch.setattr(G, "yield_tell", lambda *a, **k: told.append(1))
    G._YMEMO["x"] = 1; _tap(_card()); assert told == [1] and "x" not in G._YMEMO


def test_a_session_cannot_write_these_cells():
    from whatifs.org import strategy as STR
    assert {"BUDGET_ALL_IN_INR", "GITHUB_MONTH_MOST_INR", "PUSH_MONEY"} <= set(STR.OWNER_ONLY)
    root = os.path.join(os.path.dirname(__file__), "..", "whatifs"); found = []
    for f in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "set_setting" and n.args:
                a = n.args[0]
                if isinstance(a, ast.Constant) and a.value in ("BUDGET_ALL_IN_INR", "GITHUB_MONTH_MOST_INR"): found.append(os.path.basename(f))
    assert set(found) <= {"allin.py"}, found


def test_the_public_log_says_only_that_it_was_set(his, capsys):
    """Log audit of 23 Dec 2026 (run 51084890567, line 253): his budget and credit cells stood in a public log with their figures. Public: the cells' names. His Sheet: every figure."""
    row = _card(); capsys.readouterr(); _tap(row); out = capsys.readouterr().out; core.flush_log()
    line = [l for l in out.splitlines() if "budget tap" in l]; assert len(line) == 1 and "BUDGET_CEILING_INR" in line[0] and "MONTH_CAP_OVERRIDES" in line[0], out
    figures = set(SIX.values()) | {"15203", "20,000", "6375"}; assert not [f for f in figures if len(f) > 2 and re.search(rf"(?<!\d){f}(?!\d)", out)], out
    kept = " ".join(str(r.get("message")) for r in core.store().rows("Run_Log")); assert all(f in kept for f in SIX.values()) and "15203" in kept
