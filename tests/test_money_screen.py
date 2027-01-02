"""THE MONEY SCREEN (his item 1014, 22 Dec 2026: "pipeline and dashboard figures should also be real and updated"): allin.month_parts / month_lines /
month_sum are the ONE place that says his Rs 20,000 a month, part by part, each with what is spent, the most it may be and the time it was read.
No figure of a real account is in this file; every row is planted. Fake mode, no keys."""
import datetime as dt, json, re, sys
import pytest
from whatifs import core, governor as G, notify as NT, push as PU, allin as AI, machine_time as MT

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

BEFORE = (("PAUSED", "TRUE"), ("BUDGET_FLOOR_INR", "6375"), ("BUDGET_CEILING_INR", "6375"), ("MONTH_CAP_OVERRIDES", "2026-12=7775,2027-01=9260"),
          ("PUSH_ON", "TRUE"), ("PUSH_SAVED", ""), ("PUSH_WROTE", "2026-12=7200,2027-01=9000"), ("MACHINE_LIMIT_USD", "53.00"), ("USD_INR", "117"),
          ("REPO_VISIBILITY", "public"))


@pytest.fixture
def his(monkeypatch):
    from whatifs.org import finance as FIN
    box = {"now": T("2026-12-22 05:00"), "credit": 0.0}; real = core.now_utc
    def clock(): return box["now"]
    def turn(old, new):                                # every loaded module's clock, so no test here hangs on the hour it is run at
        for n, m in list(sys.modules.items()):
            if (n == "whatifs" or n.startswith("whatifs.")) and getattr(m, "now_utc", None) is old: m.now_utc = new
    turn(real, clock)
    monkeypatch.setattr(G, "breakout_fund_inr", lambda: 0.0); monkeypatch.setattr(G, "last_month_revenue", lambda: 0.0)
    for k in ("wide_cover", "google_cover"): monkeypatch.setattr(FIN, k, lambda now=None: 0.0)
    monkeypatch.setattr(FIN, "cover", lambda now=None: box["credit"])
    core.store().replace("Settings", [{"key": k, "value": v, "note": ""} for k, v in BEFORE]); core._settings_cache = None
    core.store().replace("Cost_Log", []); MT._VIS.clear()
    try: yield box
    finally: MT._VIS.clear(); turn(clock, real)

def _spent(box, inr, credit=0.0):
    core.store().append("Cost_Log", [{"ts": box["now"].strftime("%Y-%m-%dT%H:%M:%SZ"), "provider": "fal", "item": "clip", "role": "clip", "inr": inr}]); box["credit"] = credit

def _counted(box, usd, hours=1, days=None):
    at = (box["now"] - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.set_setting("MACHINE_TIME_STATE", json.dumps({"m": box["now"].strftime("%Y-%m"), "day": box["now"].date().isoformat(), "done": {}, "usd": {"base": usd, "prod": 0.0, "test": 0.0},
                                                       "days": days or {}, "live": 0.0, "avg": {}, "at": at, "behind": False, "err": "", "last": {}}))

def _bill(box, usd, at):
    core.set_setting("GITHUB_BILL", json.dumps({"m": box["now"].strftime("%Y-%m"), "usd": usd, "at": at}))

def _tap():
    AI.card(); row = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all" and r.get("status") in ("OPEN", "QUEUED"))
    out = NT.answer(row["id"], json.loads(row["buttons"])[0][1], who="dash"); assert "is set" in out, out
    return out

def _most(p): return {x["id"]: x["most"] for x in p["parts"]}


# ------------------------------------------------------------------ the parts add up to his Rs 20,000, in every month and state
def test_december_after_the_tap_is_15203_and_githubs_4797_and_never_13500(his):
    _tap(); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 15203, "github": 4797} and p["most"] == p["total"] == 20000, p
    said = " ".join(AI.month_lines(his["now"]) + [AI.month_sum(his["now"])])
    assert "15,203" in said and "20,000" in said and "13,500" not in said, said
    assert "Ultra" not in said and "6,500" not in said, said      # item 1414: the plan he dropped is named nowhere


@pytest.mark.parametrize("vis,ai,gh", [("public", 13250, 250), ("private", 11500, 2000), ("", 11500, 2000)])
def test_january_after_the_tap_is_the_cap_githubs_most_and_the_rest_is_his(his, vis, ai, gh):
    core.set_setting("REPO_VISIBILITY", vis); MT._VIS.clear(); _tap(); his["now"] = T("2027-01-05 06:00")
    p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": ai, "github": gh, "yours": 6500} and p["most"] == p["total"] == 20000, p
    s = AI.month_sum(his["now"]); assert s == f"Your Rs 20,000 for January: AI and services Rs {ai:,}, GitHub's machines at most Rs {gh:,}. Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours.", s


def test_before_the_tap_the_part_that_waits_is_named_and_the_sum_is_still_20000(his):
    AI.card(); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 7775, "github": 4797, "rest": 7428} and p["most"] == 20000, p
    assert AI.month_sum(his["now"]).endswith(", kept for your Rs 20,000 tap Rs 7,428.") and p["parts"][-1]["note"] == "Not in use until you tap Set Rs 20,000/month."
    his["now"] = T("2027-01-05 06:00"); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 9260, "github": 250, "rest": 3990, "yours": 6500} and p["most"] == 20000, p
    his["now"] = T("2027-03-05 06:00"); p = AI.month_parts(his["now"])
    assert p["most"] == 20000 and _most(p)["yours"] == 6500, p                                          # every later month too


def test_the_plan_he_stops_leaves_the_sum_by_its_cell(his):
    _tap(); core.set_setting("OWN_PLANS_INR", "2027-01=6500,2027-06=0")
    assert [AI.own_plans(m) for m in ("2026-12", "2027-01", "2027-05", "2027-06", "2028-01")] == [0, 6500, 6500, 0, 0]
    his["now"] = T("2027-06-05 06:00"); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 13250, "github": 250, "yours": 6500} and p["most"] == 20000, p
    assert AI.month_sum(his["now"]).endswith(" Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours.") and "tap" not in p["parts"][-1]["note"]
    core.set_setting("OWN_PLANS_INR", "2027-01=6500,2027-02=abc"); assert AI.own_plans("2027-03") == 6500      # a misspelt entry is not read as Rs 0


def test_a_month_above_his_20000_says_by_how_much(his, monkeypatch):
    _tap(); his["now"] = T("2027-01-05 06:00"); monkeypatch.setattr(G, "cap_inr", lambda: 14000.0); core.set_setting("OWN_PLANS_INR", "2027-01=6500")
    p = AI.month_parts(his["now"]); assert p["over"] == 750 and "rest" not in _most(p)
    assert "Rs 750 above your Rs 20,000" in AI.month_sum(his["now"])


# ------------------------------------------------------------------ what is spent: real, whose money, and when it was read
def test_the_spent_side_says_whose_money_it_was_and_when_it_was_read(his):
    _spent(his, 2653, credit=391); _bill(his, 20.0, "2026-12-22T04:00:00Z"); p = AI.month_parts(his["now"])
    by = {x["id"]: x for x in p["parts"]}
    assert by["ai"]["spent"] == 2262 and by["github"]["spent"] == 2340 and p["spent"] == 2262 + 2340, p
    assert "This is your own money; the Claude credit paid another Rs 391." in by["ai"]["note"], by["ai"]
    assert "GitHub's own bill" in by["github"]["note"] and NT.his_time("2026-12-22T04:00:00Z") in by["github"]["note"] and "more than a day" not in by["github"]["note"]
    assert p["read"] == "Read " + NT.his_time(his["now"]) + "." and p["tile"] == "In all Rs 4,602 of your Rs 20,000", p


def test_a_figure_older_than_a_day_says_so(his):
    _bill(his, 20.0, "2026-12-20T04:00:00Z"); by = {x["id"]: x for x in AI.month_parts(his["now"])["parts"]}
    assert "read " + NT.his_time("2026-12-20T04:00:00Z") + ", more than a day ago" in by["github"]["note"], by["github"]


def test_the_days_counted_after_the_bill_are_added_to_it(his):
    _counted(his, 9.0, days={"2026-12-19": {"base": 3.0}, "2026-12-21": {"base": 0.5}, "2026-12-22": {"base": 0.5, "test": 0.0}})
    _bill(his, 20.0, "2026-12-20T04:00:00Z"); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github")
    assert g["spent"] == 2340 and "since" not in g["note"] and "The code is public" in g["note"], g      # public: GitHub charges nothing, so nothing is added
    core.set_setting("REPO_VISIBILITY", "private"); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github")
    assert g["spent"] == round(21.0 * 117) and "Rs 117 more counted since" in g["note"], g


def test_without_a_bill_the_count_is_marked_counted_and_never_above_githubs_most(his):
    _counted(his, 17.0); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github")
    assert g["spent"] == round(5.0 * 117) and "counted by the pipeline, not GitHub's own bill" in g["note"].replace("Counted by", "counted by"), g      # USD 12 of it are included in his plan
    _counted(his, 112.9); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github")
    assert g["spent"] == g["most"] == 4797 and "at most" in g["note"], g                                 # GitHub stops at his budget: the count cannot be the bill
    _counted(his, 17.0, hours=30); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github"); assert "more than a day ago" in g["note"], g
    core.set_setting("MACHINE_TIME_STATE", ""); g = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "github")
    assert g["spent"] is None and g["note"].startswith("Not counted yet."), g                                      # nothing read is never said as Rs 0
    assert "GitHub's machines not counted yet" in AI.month_parts(his["now"])["tile"]


def test_a_plan_he_types_is_his_own_purchase_and_the_pipeline_says_it_cannot_see_that_bill(his):
    _tap(); core.set_setting("OWN_PLANS_INR", "2027-01=6500"); his["now"] = T("2027-01-05 06:00"); u = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "own")
    assert u["spent"] == u["most"] == 6500 and "you buy it yourself" in u["note"] and "cannot see" in u["note"], u


def test_every_line_is_short_plain_ascii(his):
    _spent(his, 2653, credit=391); _counted(his, 17.0)
    for when in ("2026-12-22 05:00", "2027-01-05 06:00"):
        his["now"] = T(when)
        for s in AI.month_lines(his["now"]) + [AI.month_sum(his["now"])]:
            assert s.isascii() and len(s) <= 240 and not re.search(r"_INR|cap|override|cell", s), s


# ------------------------------------------------------------------ every screen, card, alarm and weekly line takes its words from there
def _acts(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def _page(snap_money, tmp_path, name, monkeypatch, setting):
    from whatifs import dash as DS
    from tests.test_dash_panel import _render, _rows
    setting("TWO_SCREENS_ON", "TRUE"); _rows(monkeypatch); snap = json.loads(json.dumps(DS.build_snapshot())); snap["money"].update(snap_money or {})
    return snap, _render(snap, tmp_path, name)


@pytest.mark.parametrize("when,tap,has,never", [
    ("2026-12-22 05:00", False, ("7,775", "4,797", "7,428", "Waits for your tap", "20,000"), ("13,500", "Your all-in")),
    ("2026-12-22 05:00", True, ("15,203", "4,797", "20,000"), ("13,500", "7,775", "Waits for your tap", "Ultra", "6,500")),
    ("2027-01-05 06:00", True, ("13,250", "250", "13,500", "20,000", "the rest is yours"), ("6,500", "Ultra", "Waits for your tap"))])
def test_the_money_tab_and_the_home_tile_show_every_part_and_the_total(his, monkeypatch, setting, tmp_path, when, tap, has, never):
    his["now"] = T(when)
    if tap: _tap()
    else: AI.card()
    _spent(his, 2262); _counted(his, 17.0); snap, page = _page(None, tmp_path, "ms" + when[:7] + str(tap), monkeypatch, setting)
    tab = page["money"][:page["money"].find("Coming in")]; tab = tab.replace("\u20b9", "Rs ")
    for w in has: assert w in tab, (w, tab[:3000])
    for w in never + ("everything included",): assert w not in tab, (w, tab[:3000])
    tile = AI.month_parts()["tile"]; assert tile in page["home"] and "20,000" in tile, page["home"][-1500:]
    setting("NEEDS_LIST_ON", "TRUE" if str(core.S("NEEDS_LIST_ON")).upper() != "TRUE" else "FALSE")
    assert tile in _page(None, tmp_path, "ms2" + when[:7] + str(tap), monkeypatch, setting)[1]["home"]      # the other Home too


def test_no_screen_text_holds_an_old_sentence_of_the_whole_money():
    import glob, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = re.compile(r"everything included|your Rs 13,500|Rs 13,500[^\"]{0,40}all-in|all-in Rs \{|GitHub's machines = your Rs")
    files = [p for d in ("whatifs/*.py", "whatifs/org/*.py", "whatifs/org/seed/owner.json", "mission_control/*.html", "tools/gen_docs.py", "tools/package.py") for p in glob.glob(os.path.join(root, d))]
    left = [(os.path.basename(p), i) for p in files for i, l in enumerate(open(p, encoding="utf-8"), 1) if bad.search(l)]
    assert len(files) > 100 and not left, left


def test_the_money_alarm_and_the_budget_lines_say_the_whole_20000(his, monkeypatch):
    monkeypatch.setattr(G, "yields", lambda now=None: {"off": ["voice_long"], "bridge": None}); monkeypatch.setattr(G, "limit_inr", lambda *a, **k: 5000.0)
    monkeypatch.setattr(G, "budget_figure", lambda now=None: 6000)
    said = AI.month_sum(his["now"], ai=6000); assert "Your Rs 20,000 for December: AI and services Rs 6,000," in said and len(said) <= 160, said
    assert G.yield_tell(his["now"]) and _acts("budget")[-1]["text"].endswith(said), _acts("budget")
    assert G.cap_reached_tell("a test"); t = _acts("money_stop")[0]["text"]
    assert t.endswith(AI.month_sum(his["now"], ai=G.cells_most_inr())) and "until you change it; Keep Rs 5,000" in t, t


def test_at_the_most_the_line_says_whose_limit_it_is(his, monkeypatch):
    assert AI.most_line() == "It is the most until your Rs 20,000 a month is set."
    AI.card(); assert AI.most_line() == AI.WAIT_LINE
    _tap(); assert AI.most_line() == "It is the most your Rs 20,000 a month leaves for AI and services."
    monkeypatch.setattr(G, "limit_inr", lambda *a, **k: 13250.0)
    assert G.cap_reached_tell("a test"); t = _acts("money_stop")[0]["text"]; assert t.endswith(AI.most_line()) and "13,500" not in t, t


def test_a_sentence_that_cannot_be_read_never_stops_an_alarm(his, monkeypatch):
    monkeypatch.setattr(AI, "month_parts", lambda now=None: 1 / 0); monkeypatch.setattr(G, "limit_inr", lambda *a, **k: 5000.0)
    assert AI.month_sum() == "" and AI.month_tile() == "" and G.cap_reached_tell("a test") and _acts("money_stop")


def test_the_open_card_is_kept_to_todays_words(his):
    AI.card(); row = _acts("budget_all")[0]; core.store().update("Owner_Actions", "id", row["id"], {"text": "the words of the day it was sent"})
    assert AI.fresh() == 1 and _acts("budget_all")[0]["text"] == AI.card_text() and len(_acts("budget_all")) == 1 and AI.fresh() == 0 and AI.card() == ""
    t = AI.card_text(); assert "December: AI and services Rs 15,203, GitHub's machines at most Rs 4,797." in t and "From January: AI and services Rs 13,250, GitHub's machines at most Rs 250. Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours." in t, t
    lines, _cut = NT.phone_lines(t); assert all(len(l) <= NT.PHONE_LINE_CHARS for l in lines) and "13,250" in " ".join(lines), lines
    from whatifs import plain as PL
    w = PL.words(_acts("budget_all")[0]); assert w["cost"] == "Rs 20,000 a month in all. " + t.partition(". ")[2] and "Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours." in w["cost"], w      # the Home list says the parts too
    his["now"] = T("2027-01-02 06:00"); assert "December" not in AI.card_text() and "Every month: AI and services Rs 13,250" in AI.card_text()


def test_the_digest_the_advisor_and_the_spend_mail_say_the_whole(his, monkeypatch, setting):
    from whatifs import caretaker as CT, costguard as CG, settle as SE
    from whatifs.org import finance as FIN
    _spent(his, 7000); box = []; monkeypatch.setattr(NT, "_digest_due", lambda now=None: True)
    CT.advisor(his["now"]); a = _acts("advisor")[0]
    assert a["text"].startswith("This month so far: spend Rs 7,000 of Rs 7,775 for AI and services (") and AI.month_tile(his["now"]) in a["text"], a["text"]
    assert SE.advisor_settled(dict(a, dedupe_key=f"advisor|{his['now']:%G-W%V}")) == ""                   # settle still reads the month's figure in it
    monkeypatch.setattr(CG, "month_spend", lambda: 7100.0); monkeypatch.setattr(FIN, "wide_cover", lambda now=None: 100.0)
    assert CG.spend_monitor() == [70, 90]; m = _acts("budget_pct")[0]["text"]
    assert "Rs 7,000 of Rs 7,775 this month for AI and services" in m and "Your Rs 20,000 for December" in m, m      # the credit's wide lanes are not his money


# ------------------------------------------------------------------ GitHub's own bill, where a token may read it
class _R:
    def __init__(self, code, items=()): self.status_code = code; self._j = {"usageItems": list(items)}
    def json(self): return self._j

def test_githubs_own_bill_is_read_once_a_day_and_a_refusal_leaves_the_count(his, monkeypatch):
    import requests
    calls, logs = [], []; box = {"r": _R(403)}; monkeypatch.setattr(MT, "_VIS", [True])
    monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "log", lambda m, *a: logs.append(str(m)))
    monkeypatch.setenv("GH_REPO", "someowner/repo"); monkeypatch.setenv("GH_MERGE_TOKEN", "planted-not-a-token")
    monkeypatch.setattr(requests, "get", lambda url, **k: calls.append((url, k["params"])) or box["r"])
    MT.read_bill(his["now"]); MT.read_bill(his["now"]); assert len(calls) == 1 and calls[0][1] == {"year": 2026, "month": 12}
    assert calls[0][0].endswith("/settings/billing/usage") and MT.month_cost(his["now"])["real"] is False and "403" in logs[0] and "someowner" not in " ".join(logs)
    his["now"] = T("2026-12-23 05:00"); box["r"] = _R(200, [{"product": "actions", "netAmount": 10.5}, {"product": "Actions", "netAmount": 1.0}, {"product": "copilot", "netAmount": 9}])
    MT.read_bill(his["now"]); c = MT.month_cost(his["now"]); assert len(calls) == 2 and (c["usd"], c["real"], c["at"]) == (11.5, True, "2026-12-23T05:00:00Z"), c
    his["now"] = T("2026-12-24 05:00"); box["r"] = _R(403); MT.read_bill(his["now"]); assert MT.month_cost(his["now"])["at"] == "2026-12-23T05:00:00Z"      # a later refusal keeps what was read, with its own time
    assert MT.month_cost(T("2027-01-02 05:00"))["real"] is False                                          # a bill of last month is never this month's
    monkeypatch.delenv("GH_MERGE_TOKEN"); his["now"] = T("2026-12-25 05:00"); assert MT.read_bill(his["now"]) is None and len(calls) == 3


def test_the_balance_row_follows_the_bill_and_no_gate_does(his):
    from whatifs import dash as DS
    _counted(his, 112.9); gh = next(r for r in DS._balance_rows() if r["id"] == "github"); assert gh["state"] == "EMPTY"
    gate = MT.room("produce", his["now"]); _bill(his, 20.0, "2026-12-22T04:00:00Z")
    gh = next(r for r in DS._balance_rows() if r["id"] == "github")
    assert gh["state"] == "OK" and gh["v"] == 21.0 and "USD 32.00 of 53.00 used" in gh["note"] and "GitHub's own bill, read " in gh["src"], gh
    assert MT.room("produce", his["now"]) == gate and MT.reading(his["now"])["used"] == 112.9              # shown only: the gates read the count as before
    assert "USD 32.00 of 53.00" in DS._owner_money(False)["machine"]["line"]


# ------------------------------------------------------------------ the roles' own rule row, moved once by the daily job
def test_the_roles_rule_row_says_20000_with_the_pipelines_part_and_the_live_row_moves_by_itself(his):
    from whatifs.org import palace as PAL
    PAL.ensure_seed(); row = next(r for r in core.store().rows("Palace_Items") if "owner.budget_all_in" in str(r.get("body_ref")))
    assert "Rs 20,000 a month for everything" in row["title"] and "Rs 13,500 of it" in row["title"] and "Rs 13,500 of it is" in row["summary"] and "No new subscriptions" in row["summary"], row
    core.store().update("Palace_Items", "id", row["id"], {"title": "Money: Rs 5,800 a month for AI and services; Rs 6,500 all-in ceiling", "summary": "Rs 6,500 all-in", "content_hash": "the-old-one"})
    assert PAL.ensure_seed()["updated"] == 1; row = next(r for r in core.store().rows("Palace_Items") if r["id"] == row["id"])
    assert "Rs 20,000" in row["title"] and "6,500 all-in" not in row["summary"] and row["status"] == "accepted", row
    assert PAL.ensure_seed()["updated"] == 0                                                                # once


def test_the_one_time_move_writes_the_plan_and_decembers_bill_once_and_no_money_cell(his, monkeypatch):
    from whatifs import manage as MG
    cells = lambda: {r["key"]: r["value"] for r in core.store().rows("Settings")}
    before = cells(); caps = (G.cap_inr(), G.cells_most_inr(), AI.cells(True), AI.cells(False), dict(AI.OVERRIDES))
    assert MG.money_screen_move(core.store()) == ["OWN_PLANS_INR", "GITHUB_BILL"]; after = cells()
    assert {k for k in after if after[k] != before.get(k)} - {"COST_SEEN_STATE"} == {"OWN_PLANS_INR", "GITHUB_BILL", "MONEY_SCREEN_DONE"} and after["OWN_PLANS_INR"] == ""
    assert (G.cap_inr(), G.cells_most_inr(), AI.cells(True), AI.cells(False), dict(AI.OVERRIDES)) == caps       # no limit moved
    core.set_setting("OWN_PLANS_INR", "2027-01=0"); assert MG.money_screen_move(core.store()) == [] and core.S("OWN_PLANS_INR") == "2027-01=0"      # never twice; his own word stays
    core.set_setting("MONEY_SCREEN_DONE", ""); core.set_setting("GITHUB_BILL", ""); his["now"] = T("2027-01-03 06:00")
    assert MG.money_screen_move(core.store()) == [] and not core.S("GITHUB_BILL")                              # after December its bill is not written
    from whatifs.org import strategy as STR; assert "OWN_PLANS_INR" in STR.OWNER_ONLY
    import inspect
    tick = inspect.getsource(MG.tick); a, b = tick.split("money_screen_fresh()")[0], tick.split("money_screen_fresh()")[1:]      # called in a pause and out of it, each time before the snapshot
    assert len(b) == 2 and "if paused():" in a and all("DS.publish()" in x for x in b) and "DS.publish()" not in a, tick[:200]
    core.set_setting("MONEY_SCREEN_DONE", ""); AI.card(); core.store().update("Owner_Actions", "id", _acts("budget_all")[0]["id"], {"text": "old"})
    MG.money_screen_fresh(); assert core.S("MONEY_SCREEN_DONE") and _acts("budget_all")[0]["text"] == AI.card_text()


# ------------------------------------------------------------------ A (the desk, 22 Dec): last month's figures stay true in a pause, and the carry is read from them once
REAL_FUND = G.breakout_fund_inr
LIMITS = ("BUDGET_ALL_IN_INR", "GITHUB_MONTH_MOST_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR", "MONTH_CAP_OVERRIDES", "ELEVEN_MONTH_USD", "BREAKOUT_FUND_CAP_INR", "RESERVE_CAP_INR",
          "CREDIT_FLOOR_INR", "CREDIT_COVER_MONTH_MAX_INR", "MACHINE_LIMIT_USD")

def _close(): return core.S("LAST_MONTH_CAP_INR"), core.S("LAST_MONTH_SPEND_INR")
def _carry(): return core.S("BREAKOUT_FUND_MONTH"), core.S("QUALITY_FUND_INR", float) + core.S("BREAKOUT_FUND_INR", float)

@pytest.fixture
def paused_dec(his, monkeypatch):
    """His cells: the figures of 17 Dec stand (the last unpaused tick), December's rollover is done, the channel is paused."""
    monkeypatch.setattr(G, "breakout_fund_inr", REAL_FUND)
    for k, v in (("LAST_MONTH_CAP_INR", "7775"), ("LAST_MONTH_SPEND_INR", "816"), ("BREAKOUT_FUND_MONTH", "2026-12"), ("QUALITY_FUND_MONTH", "2026-12"), ("BREAKOUT_FUND_INR", "0.00"),
                 ("QUALITY_FUND_INR", "0.00"), ("TWO_SCREENS_ON", "TRUE"), ("PAUSED", "TRUE")): core.set_setting(k, v)
    return his

def _tick(his, when, paused=True):
    from whatifs import manage as MG
    his["now"] = T(when); core.set_setting("PAUSED", "TRUE" if paused else ""); core._settings_cache = None; core.refresh_spend(); out = MG.tick(); core._settings_cache = None      # each tick is its own process
    assert (out == {"action": "paused"}) is paused, out

def test_a_paused_december_keeps_the_months_real_own_spend(paused_dec):
    _spent(paused_dec, 2653, credit=391); was = {k: core.S(k) for k in LIMITS}
    _tick(paused_dec, "2026-12-31 23:10"); assert _close() == ("7775", "2262") and _carry() == ("2026-12", 0.0)
    assert {k: core.S(k) for k in LIMITS} == was and G.cap_inr() == 7775                                   # two records of the past move, no limit does

@pytest.mark.parametrize("spent,old,true", [(2653, 1000, 1000), (7500, 1000, 275), (9000, 1000, 0)])
def test_a_pause_over_the_new_year_carries_from_decembers_real_figure_once(paused_dec, spent, old, true):
    core.set_setting("BREAKOUT_FUND_ON", "TRUE"); _spent(paused_dec, spent); assert min(1000, 7775 - 816) == old                                          # what the figures of 17 Dec would have carried (BREAKOUT_FUND_CAP_INR is Rs 1,000)
    _tick(paused_dec, "2026-12-31 23:10"); dec = _close(); assert dec == ("7775", str(spent))
    for day in ("2027-01-01 00:10", "2027-01-02 06:00", "2027-01-05 06:00"):
        paused_dec["now"] = T(day); _spent(paused_dec, 40); _tick(paused_dec, day)
        assert _close() == dec and _carry() == ("2026-12", 0.0), (day, _close())                            # January's figures never stand where December's are still to be read
    january = lambda own: _close()[0] == "9260" and own <= int(_close()[1]) <= own + 9                      # (each WhatsApp message of a tick is a Rs 1 row of its own)
    cap = G.cap_inr(); _tick(paused_dec, "2027-01-05 07:00", paused=False)
    assert _carry() == ("2027-01", true) and true <= old and january(120), (_carry(), _close())             # Resume: December read first, then this month's own record
    assert G.cap_inr() == cap == 9260                                                                       # the carry is a pocket inside his January limit: the limit is what it was
    _spent(paused_dec, 100); _tick(paused_dec, "2027-01-05 07:30", paused=False); assert _carry() == ("2027-01", true) and january(220), _close()      # once
    _spent(paused_dec, 100); _tick(paused_dec, "2027-01-06 07:30"); assert january(320) and _carry() == ("2027-01", true), _close()                    # a later pause: January's own record again

def test_unpaused_the_month_is_closed_as_before(paused_dec, monkeypatch):
    ran = []; roll, rec = G.rollover_month, G.record_month_close
    monkeypatch.setattr(G, "rollover_month", lambda *a: (ran.append("roll"), roll(*a))[1]); monkeypatch.setattr(G, "record_month_close", lambda: (ran.append("close"), rec())[1])
    _tick(paused_dec, "2026-12-23 07:00", paused=False); assert ran == ["roll", "close"]
    ran.clear(); _tick(paused_dec, "2027-01-02 07:00"); assert ran == []                                     # a paused January before its rollover: neither runs


# ------------------------------------------------------------------ C (help desk 3, 22 Dec): one rule for a balance's word, and every one that runs low is named
def _google(his, left, per_day, days=20):
    """A Google balance of `left` USD that lasts left / per_day days at its own pace."""
    at = (his["now"] - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"); usd = per_day * days
    core.store().append("Cost_Log", [{"ts": at, "provider": "google", "item": "tts", "role": "voice", "inr": usd * 117}]); core.set_setting("GEMINI_FUNDED_USD", str(left + usd)); core.refresh_spend()

def _bals():
    from whatifs import dash as DS
    return {b["id"]: b for b in DS._balance_rows()}

@pytest.mark.parametrize("left,per_day,word", [(3.55, 11.0, "LOW"), (9.0, 1.0, "LOW"), (15.5, 1.0, "LOW"), (16.0, 1.0, "OK"), (2.0, 0.01, "LOW"), (0.0, 1.0, "EMPTY")])
def test_a_balance_whose_day_is_near_is_never_ok(his, monkeypatch, left, per_day, word):
    from whatifs import dash as DS, manage as MG
    from whatifs.org import finance as FIN
    _google(his, left, per_day); g = _bals()["google"]; assert (g["state"], g["v"]) == (word, left), g
    near = bool(g["until"]) and g["until"] <= (DS._ist_today() + dt.timedelta(days=core.S("REFILL_WARN_DAYS", int))).isoformat(); assert not (near and g["state"] == "OK"), g
    core.set_setting("RECHARGE_ADVICE_ON", "FALSE"); mails = []; monkeypatch.setattr(NT, "mail", lambda kind, subject, html="", **k: mails.append((kind, html)))
    MG.money_check(); assert any(k == "topup" and "Recharge Google" in h for k, h in mails) is (word != "OK"), mails             # the mail: the page's word
    assert ("bal:google" in {n["id"] for n in DS._needs_list(True) or []}) is (word != "OK")                                       # Home's list
    core.set_setting("RECHARGE_ADVICE_ON", "TRUE"); FIN.morning(his["now"]); said = [r["text"] for r in _acts("advice")]
    assert any(t.startswith("Gemini: about $") for t in said) is (word != "OK"), said                                              # WhatsApp's weekly line
    month = next(t for t in said if t.startswith("Recharge advice")); part = month[month.index("gemini:"):].split(";")[0].split(". Cost")[0]
    assert ("runs low" in part) is (word == "LOW") and ("empty now" in part) is (word == "EMPTY"), part                            # WhatsApp's monthly line

def test_githubs_word_follows_its_day_too_and_an_automatic_recharge_has_none(his, monkeypatch):
    from whatifs import dash as DS
    r = {"left": 20.0, "reserve": 5.0}; day = lambda n: DS._ist_today() + dt.timedelta(days=n); core.set_setting("MACHINE_HELD_BUILDS", "[]")
    assert [DS.github_state(dict(r, wall=w)) for w in (None, day(0), day(15), day(16))] == ["OK", "LOW", "LOW", "OK"]
    core.set_setting("FAL_FUNDED_USD", "10"); monkeypatch.setattr(G, "_balance", lambda p: 5.0); monkeypatch.setattr(G, "runway_days", lambda p: 3.0)
    f = _bals()["fal"]; assert f["state"] == "LOW" and f["until"]
    core.set_setting("AUTO_RELOAD_ON", "TRUE"); f = _bals()["fal"]; assert (f["state"], f["until"], f["auto"]) == ("OK", "", True)      # the provider tops it up: no day to name

def _sold_by(seller):
    from whatifs import steward as STW
    return STW.what_stops(seller, names=True)      # K56: made from the live settings, never typed by hand


def test_the_reminder_names_every_low_service_soonest_first_and_a_count_is_called_a_count(his, tmp_path, monkeypatch, setting):
    from whatifs import dash as DS
    core.set_setting("FAL_FUNDED_USD", "10"); core.set_setting("ANTHROPIC_FUNDED_USD", "25"); _google(his, 3.55, 0.5)
    monkeypatch.setattr(G, "_balance", lambda p: {"fal": 5.0, "anthropic": 9.0}[p]); monkeypatch.setattr(G, "runway_days", lambda p: {"fal": 13.0, "anthropic": 200.0}[p])
    b = DS._balances(); assert [(x["id"], x["text"]) for x in b["reminders"]] == [("google", f"Google ({_sold_by('google')}): recharge by 29 Dec"), ("fal", f"fal ({_sold_by('fal')}): recharge by 4 Jan")], b["reminders"]
    assert b["reminder"]["id"] == "google" and all(f"Counted by the pipeline, not {n}'s own figure." == _bals()[i]["note"] for i, n in (("google", "Google"), ("fal", "fal"), ("claude", "Claude")))
    page = _page(None, tmp_path, "low", monkeypatch, setting)[1]["money"]; top = page[page.index("Recharge reminder"):]; top = top[:top.index("</div>")]
    assert top.index(f"Google ({_sold_by('google')}): recharge by 29 Dec") < top.index("<br>", top.index("Google (")) < top.index(f"fal ({_sold_by('fal')}): recharge by 4 Jan"), top
    assert "Claude" not in top and page.count("Counted by the pipeline, not Google&#39;s own figure.") == page.count('id="money-google"') > 0

def test_every_figure_of_the_parts_stays_on_one_line(his, tmp_path, monkeypatch, setting):
    AI.card(); page = _page(None, tmp_path, "line", monkeypatch, setting)[1]["money"]; card = page[page.index('id="allin"'):]; card = card[:card.index("Balances</p>")]
    figures = re.findall(r'<b class="num"[^>]*>', card); assert len(figures) == 4 and all("white-space:nowrap" in f for f in figures), figures
    big = re.findall(r'<div class="big"[^>]*>', page); assert big and all("white-space:nowrap" in f for f in big), big      # seen at 390 px: "Rs 2,29 / 3"


def test_the_recharge_box_also_sets_the_count_straight_and_says_how_googles_rupees_are_typed(his, tmp_path, monkeypatch, setting):
    from whatifs import dash as DS
    from whatifs.org import finance as FIN
    _google(his, 2.2, 0.5); b = _bals(); assert DS.google_rupees() == "Google's rupees divided by 92"
    assert b["google"]["hint"] == "Right without a recharge too: it sets the count straight. In US dollars: Google's rupees divided by 92." and "divided" not in b["fal"]["hint"] and not b["github"]["hint"]
    assert DS.route("FUNDED|google|3.05")[0] and _bals()["google"]["v"] == 3.05                                                                    # set to what he read, never added
    setting("RECHARGE_ADVICE_ON", "TRUE"); FIN.morning(his["now"]); said = next(r["text"] for r in _acts("advice") if str(r["text"]).startswith("Gemini: about $"))
    assert "type the balance its own page shows now, in US dollars (Google's rupees divided by 92)." in said and "_USD" not in said, said          # it told him to ADD the amount to a cell
    snap, page = _page(None, tmp_path, "tax", monkeypatch, setting)
    assert "with tax; USD 3.05 left" in page["money"] and "own list of costs, with tax." in page["money"]
    assert "${b.hint ? `" in open("mission_control/mission_control.html", encoding="utf-8").read()                                                # shown under the box when he opens it
