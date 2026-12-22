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
    assert _most(p) == {"ai": 15203, "github": 4797, "ultra": 0} and p["most"] == p["total"] == 20000, p
    said = " ".join(AI.month_lines(his["now"]) + [AI.month_sum(his["now"])])
    assert "15,203" in said and "20,000" in said and "13,500" not in said, said
    assert "Google AI Ultra: from January. Rs 6,500 a month from January; you buy it yourself." in said, said      # named in December too


@pytest.mark.parametrize("vis,ai,gh", [("public", 13250, 250), ("private", 10710, 2790), ("", 10710, 2790)])
def test_january_after_the_tap_is_the_cap_githubs_most_and_ultra_6500(his, vis, ai, gh):
    core.set_setting("REPO_VISIBILITY", vis); MT._VIS.clear(); _tap(); his["now"] = T("2027-01-05 06:00")
    p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": ai, "github": gh, "ultra": 6500} and p["most"] == p["total"] == 20000, p
    s = AI.month_sum(his["now"]); assert s == f"Your Rs 20,000 for January: AI and services Rs {ai:,}, GitHub's machines at most Rs {gh:,}, Google AI Ultra Rs 6,500.", s


def test_before_the_tap_the_part_that_waits_is_named_and_the_sum_is_still_20000(his):
    AI.card(); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 7775, "github": 4797, "ultra": 0, "rest": 7428} and p["most"] == 20000, p
    assert AI.month_sum(his["now"]).endswith(", kept for your Rs 20,000 tap Rs 7,428.") and p["parts"][-1]["note"] == "Not in use until you tap Set Rs 20,000/month."
    his["now"] = T("2027-01-05 06:00"); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 9260, "github": 250, "ultra": 6500, "rest": 3990} and p["most"] == 20000, p
    his["now"] = T("2027-03-05 06:00"); p = AI.month_parts(his["now"])
    assert p["most"] == 20000 and _most(p)["ultra"] == 6500, p                                          # every later month too


def test_the_plan_he_stops_leaves_the_sum_by_its_cell(his):
    _tap(); core.set_setting("OWN_PLANS_INR", "2027-01=6500,2027-06=0")
    assert [AI.own_plans(m) for m in ("2026-12", "2027-01", "2027-05", "2027-06", "2028-01")] == [0, 6500, 6500, 0, 0]
    his["now"] = T("2027-06-05 06:00"); p = AI.month_parts(his["now"])
    assert _most(p) == {"ai": 13250, "github": 250, "ultra": 0, "rest": 6500} and p["most"] == 20000, p
    assert AI.month_sum(his["now"]).endswith(", not set for anything Rs 6,500.") and "tap" not in p["parts"][-1]["note"]
    core.set_setting("OWN_PLANS_INR", "2027-01=6500,2027-02=abc"); assert AI.own_plans("2027-03") == 6500      # a misspelt entry is not read as Rs 0


def test_a_month_above_his_20000_says_by_how_much(his, monkeypatch):
    _tap(); his["now"] = T("2027-01-05 06:00"); monkeypatch.setattr(G, "cap_inr", lambda: 14000.0)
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


def test_ultra_is_his_own_purchase_and_the_pipeline_says_it_cannot_see_that_bill(his):
    _tap(); his["now"] = T("2027-01-05 06:00"); u = next(x for x in AI.month_parts(his["now"])["parts"] if x["id"] == "ultra")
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
    ("2026-12-22 05:00", True, ("15,203", "4,797", "20,000", "from January"), ("13,500", "7,775", "Waits for your tap")),
    ("2027-01-05 06:00", True, ("13,250", "250", "6,500", "20,000", "Google AI Ultra"), ("13,500", "Waits for your tap"))])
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
    t = AI.card_text(); assert "December: AI and services Rs 15,203, GitHub's machines at most Rs 4,797." in t and "From January: AI and services Rs 13,250, GitHub's machines at most Rs 250, Google AI Ultra Rs 6,500." in t, t
    lines, _cut = NT.phone_lines(t); assert all(len(l) <= NT.PHONE_LINE_CHARS for l in lines) and "6,500" in " ".join(lines), lines
    from whatifs import plain as PL
    w = PL.words(_acts("budget_all")[0]); assert w["cost"] == "Rs 20,000 a month in all. " + t.partition(". ")[2] and "Google AI Ultra Rs 6,500" in w["cost"], w      # the Home list says the parts too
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
def test_the_roles_rule_row_says_20000_with_ultra_inside_and_the_live_row_moves_by_itself(his):
    from whatifs.org import palace as PAL
    PAL.ensure_seed(); row = next(r for r in core.store().rows("Palace_Items") if "owner.budget_all_in" in str(r.get("body_ref")))
    assert "Rs 20,000 a month for everything" in row["title"] and "Google AI Ultra" in row["title"] and "Rs 6,500 of it" in row["summary"] and "No new subscriptions" in row["summary"], row
    core.store().update("Palace_Items", "id", row["id"], {"title": "Money: Rs 5,800 a month for AI and services; Rs 6,500 all-in ceiling", "summary": "Rs 6,500 all-in", "content_hash": "the-old-one"})
    assert PAL.ensure_seed()["updated"] == 1; row = next(r for r in core.store().rows("Palace_Items") if r["id"] == row["id"])
    assert "Rs 20,000" in row["title"] and "6,500 all-in" not in row["summary"] and row["status"] == "accepted", row
    assert PAL.ensure_seed()["updated"] == 0                                                                # once


def test_the_one_time_move_writes_the_plan_and_decembers_bill_once_and_no_money_cell(his, monkeypatch):
    from whatifs import manage as MG
    cells = lambda: {r["key"]: r["value"] for r in core.store().rows("Settings")}
    before = cells(); caps = (G.cap_inr(), G.cells_most_inr(), AI.cells(True), AI.cells(False), dict(AI.OVERRIDES))
    assert MG.money_screen_move(core.store()) == ["OWN_PLANS_INR", "GITHUB_BILL"]; after = cells()
    assert {k for k in after if after[k] != before.get(k)} == {"OWN_PLANS_INR", "GITHUB_BILL", "MONEY_SCREEN_DONE"} and after["OWN_PLANS_INR"] == "2027-01=6500"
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
