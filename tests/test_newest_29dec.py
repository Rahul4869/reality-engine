"""The newest look (29 Dec 2026): end dates from the sellers' pages, faults that come back, ONE monthly repair build started by the look itself, no card of its own (what he must do already has one), and a page that does not answer retried three days then said once in the monthly mail."""
import datetime as dt, json, importlib, os
import pytest
from whatifs import core, enddates as ED, comebacks as CB, scout as SC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def table_rows():
    return json.loads(str(core.S("END_DATES") or "[]"))

def notes():
    return json.loads(str(core.S("NEWEST_NOTES") or "[]"))

def miss():
    return json.loads(str(core.S("ENDDATE_MISS") or "{}"))

def still_mid():
    return str(core.S("FAL_STILL_MODEL") or "").strip()

def line_of(mid):
    for fn, rel in (("whatifs/models.py", "whatifs/models.py"), ("whatifs/core.py", "whatifs/core.py")):
        for i, ln in enumerate(open(os.path.join(ROOT, rel), encoding="utf-8"), 1):
            if mid in ln: return f"{rel}:{i}"
    return ""

def test_the_end_date_table_lists_python_runner_and_actions():
    r = ED.scan()
    names = {x["name"] for x in r}
    assert "Python 3.11" in names
    assert "ubuntu-latest" in names
    assert "actions/checkout@v6" in names
    for x in r: assert {"name", "where", "end", "source"} <= set(x)
    py = next(x for x in r if x["name"] == "Python 3.11")
    assert py["where"].startswith("actions/setup-python")
    assert py["source"].startswith("https://endoflife")

def test_the_monthly_run_reads_the_endoflife_api():
    def fetch(url):
        assert url == "https://endoflife.date/api/python.json"
        return {"3.11": {"end": "2027-10-04"}}
    r = ED.monthly(fetch=fetch)
    py = next(x for x in r if x["name"] == "Python 3.11")
    assert py["end"] == "2027-10-04"
    assert any(x["end"] == "2027-10-04" for x in table_rows())
    assert miss() == {}

def test_dates_are_really_parsed_and_an_unreadable_one_is_no_date():
    assert ED.parse_date("2027-03-31") == "2027-03-31"
    assert ED.parse_date("31 March 2027") == "2027-03-31"
    assert ED.parse_date("March 31, 2027") == "2027-03-31"
    assert ED.parse_date("31 March") is None
    assert ED.parse_date("") is None
    assert ED.parse_date("someday in spring") is None
    core.set_setting("END_DATES", json.dumps([{"name": "Python 9.9", "where": "w", "end": "someday soon", "source": "s"}]))
    assert ED.due(dt.datetime(2027, 1, 1)) == []

def test_the_tick_walk_starts_one_repair_on_the_first_and_not_again_on_the_second(monkeypatch):
    import whatifs.manage as MG
    from whatifs import builds as BLD
    mid = still_mid(); assert mid and line_of(mid)
    core.set_setting("END_DATES", json.dumps([{"name": mid, "where": "the stills cell", "end": "2027-01-20",
                                                "source": f"https://fal.ai/models/{mid}"}]))
    core.set_setting("MONTHLY_BRIEF_ON", "FALSE")          # the brief is switched off: the monthly jobs still run before its switch
    day = {"d": dt.datetime(2027, 1, 1)}
    monkeypatch.setattr(MG, "now_utc", lambda: day["d"])
    calls = []
    def fake_request(spec, kind="tweak", **kw):
        calls.append((spec, kind)); return True
    monkeypatch.setattr(BLD, "request_build", fake_request)
    MG.monthly_brief()                                     # the tick's own caller, on the 1st
    assert len(calls) == 1 and calls[0][1] == "repair"
    spec = calls[0][0]
    assert mid in spec and "2027-01-20" in spec
    assert f"https://fal.ai/models/{mid}" in spec
    assert line_of(mid) in spec
    assert "exam" in spec.lower() and "two days" in spec.lower()
    assert "no price" in spec.lower() and "no limit" in spec.lower()
    assert str(core.S("NEWEST_STARTED") or "") == f"2027-01|{mid}"       # written before the start, in the store
    hist = json.loads(str(core.S("END_DATE_REPAIRS") or "[]"))
    assert [h["name"] for h in hist] == [mid]
    importlib.reload(ED); importlib.reload(MG)             # a short separate process the next day
    day["d"] = dt.datetime(2027, 1, 2)
    monkeypatch.setattr(MG, "now_utc", lambda: day["d"])
    calls2 = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls2.append(spec) or True)
    MG.monthly_brief()
    assert calls2 == []                                    # one start a month, never twice

def test_two_ending_things_start_only_the_nearer_one(monkeypatch):
    from whatifs import builds as BLD
    near = still_mid(); far = str(core.S("FAL_HERO_MODEL") or "").strip()
    core.set_setting("END_DATES", json.dumps([
        {"name": far, "where": "w", "end": "2027-01-31", "source": "https://example.test/far"},
        {"name": near, "where": "w", "end": "2027-01-11", "source": "https://example.test/near"}]))
    calls = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls.append(spec) or True)
    out = ED.start_monthly(now=dt.datetime(2027, 1, 1))
    assert out and out["name"] == near
    assert len(calls) == 1 and near in calls[0] and far not in calls[0]

def test_a_held_build_sends_nothing_more_and_starts_nothing_twice(monkeypatch):
    from whatifs import builds as BLD
    mid = still_mid()
    core.set_setting("END_DATES", json.dumps([{"name": mid, "where": "w", "end": "2027-01-20", "source": "https://example.test/m"}]))
    def held_request(spec, kind="tweak", **kw):
        BLD.LAST["held"] = True; return False              # the real door held it: its own card tells him
    monkeypatch.setattr(BLD, "request_build", held_request)
    before = len(core.store().rows("Owner_Actions"))
    out = ED.start_monthly(now=dt.datetime(2027, 1, 1))
    assert out and not out["ok"]
    assert len(core.store().rows("Owner_Actions")) == before   # nothing more sent
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: True)
    assert ED.start_monthly(now=dt.datetime(2027, 1, 2)) == ""  # written before the start: never twice in a month

def _seller_fetch(entries):
    def fetch(url, params=None, headers=None):
        cat = (params or {}).get("category")
        return {"models": [e for e in entries if cat in str(e.get("_cat") or "")], "has_more": False}
    return fetch

def test_five_new_models_send_no_card_only_log_and_monthly_mail_lines():
    core.set_setting("TWO_SCREENS_ON", "TRUE")
    entries = [{"endpoint_id": f"fal-ai/mystery-{i}/v1", "_cat": "text-to-image",
                "metadata": {"display_name": f"Mystery {i}", "status": "active"}} for i in range(5)]
    out = SC.offer(fetch=_seller_fetch(entries))
    assert len(out) == 5
    rows = core.store().rows("Owner_Actions")
    assert [r for r in rows if r.get("kind") in ("model_new", "scout_price")] == []
    assert len([n for n in notes() if "Mystery" in str(n.get("text") or "")]) == 5
    ED.monthly_mail(now=dt.datetime(2027, 1, 1))
    mails = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == "newest_mail|2027-01"]
    assert len(mails) == 1 and "Mystery 0" in str(mails[0].get("text") or "") and "Mystery 4" in str(mails[0].get("text") or "")
    ED.monthly_mail(now=dt.datetime(2027, 1, 1))           # said once
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == "newest_mail|2027-01"]) == 1
    assert all(n.get("mailed") for n in notes() if "Mystery" in str(n.get("text") or ""))

def test_the_offer_is_noted_once_across_a_reload():
    mid = "fal-ai/mystery-image/v1"
    f = _seller_fetch([{"endpoint_id": mid, "_cat": "text-to-image", "metadata": {"display_name": "Mystery Image", "status": "active"}}])
    SC.offer(fetch=f)
    importlib.reload(SC)
    SC.offer(fetch=f)
    assert len([n for n in notes() if mid in str(n.get("text") or "")]) == 1

def test_a_price_to_agree_to_has_one_card_and_the_monthly_look_adds_none():
    from whatifs import googleprices as GP, notify as NT
    import whatifs.manage as MG
    mid = still_mid(); e = {"base": 0.07, "now": 0.07, "told": 0.07, "unit": "USD a second"}
    GP._ask("the stills", mid, [0.05], [0.07], None, e, dt.date(2027, 1, 1), True, seller=GP.FAL)          # the card of before
    core.set_setting("PRICES_LISTED", json.dumps({"day": "2026-12-31", "models": {mid: e}}))
    MG.monthly_jobs(now=dt.datetime(2027, 1, 1))
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "scout_price"]
    assert len(cards) == 1
    GP.register()
    assert "next reading" in str(NT.HANDLERS["scout_price"](cards[0], "GOOGLEPRICE YES"))
    assert json.loads(str(core.S("PRICES_LISTED")))["models"][mid]["yes"] == [0.05]      # his tap is written in the store

def test_only_new_models_are_noted_the_newest_ten_in_one_write():
    entries = [{"endpoint_id": f"fal-ai/m{i}", "_cat": "text-to-image", "metadata": {"display_name": f"M{i}", "date": f"2026-12-{i:02d}T00:00:00Z"}} for i in range(1, 29)]
    entries.append({"endpoint_id": "fal-ai/old", "_cat": "text-to-image", "metadata": {"display_name": "Old", "date": "2025-01-01T00:00:00Z"}})
    out = SC.offer(fetch=_seller_fetch(entries), now=dt.datetime(2027, 1, 1))
    assert [m["mid"] for m in out] == [f"fal-ai/m{i}" for i in range(28, 18, -1)]
    assert len(notes()) == 10

def test_a_list_of_the_seller_that_does_not_answer_is_a_miss(monkeypatch):
    def down(*a, **k): raise OSError("no answer")
    monkeypatch.setattr(SC, "fal_catalog", down)
    ED.model_ends(dt.datetime(2027, 1, 1))
    assert miss()["days"] == ["2027-01-01"] and miss()["url"].endswith("/models")

def test_a_page_that_does_not_answer_is_retried_three_days_then_said_once_and_never_shown_green():
    import whatifs.manage as MG
    core.set_setting("TWO_SCREENS_ON", "TRUE")
    def fail(url): raise OSError("the page did not answer")
    MG.monthly_jobs(now=dt.datetime(2027, 1, 1), fetch=fail)
    assert str(core.S("MONTHLY_JOBS") or "")[:7] != "2027-01"      # a red run is never shown green
    assert miss()["days"] == ["2027-01-01"]
    importlib.reload(ED)                                     # the next day's tick, a short separate process
    MG.monthly_jobs(now=dt.datetime(2027, 1, 2), fetch=fail)
    assert str(core.S("MONTHLY_JOBS") or "")[:7] != "2027-01"
    assert miss()["days"] == ["2027-01-01", "2027-01-02"]
    MG.monthly_jobs(now=dt.datetime(2027, 1, 3), fetch=fail)  # the third day: said once in the monthly mail, then the month is done
    assert miss()["days"] == ["2027-01-01", "2027-01-02", "2027-01-03"] and miss()["told"]
    assert str(core.S("MONTHLY_JOBS") or "")[:7] == "2027-01"
    mails = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == "newest_mail|2027-01"]
    assert len(mails) == 1 and "did not answer" in str(mails[0].get("text") or "")
    MG.monthly_jobs(now=dt.datetime(2027, 1, 4), fetch=fail)
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == "newest_mail|2027-01"]) == 1

def _log(day, msg, level="WARN"):
    return {"ts": f"{day}T00:00:00Z", "job": "tick", "episode_id": "", "level": level, "message": msg}

def test_a_fault_on_five_days_that_never_came_three_in_a_row_is_counted():
    base = dt.date(2026, 12, 1)
    days = [base + dt.timedelta(days=4 * i) for i in range(5)]
    core.store().append("Run_Log", [_log(d.isoformat(), "the mystery fault happened near the thing") for d in days])
    now = dt.datetime(2026, 12, 29)
    fs = CB.faults(now)
    assert [f["name"] for f in fs] == ["the mystery fault happened near the thing"]
    have = CB.monthly(now)
    assert any(f["name"] == "the mystery fault happened near the thing" for f in have)
    assert len(json.loads(str(core.S("COMEBACKS") or "[]"))) == 1
    CB.monthly(now)
    assert len(json.loads(str(core.S("COMEBACKS") or "[]"))) == 1
    assert CB.monthly(dt.datetime(2027, 3, 1)) == [] and json.loads(str(core.S("COMEBACKS"))) == []      # a fault that stopped does not start a build again

def test_a_fault_seen_on_four_days_is_not_counted():
    base = dt.date(2026, 12, 1)
    core.store().append("Run_Log", [_log((base + dt.timedelta(days=4 * i)).isoformat(), "the mystery fault happened near the thing") for i in range(4)])
    assert CB.faults(dt.datetime(2026, 12, 29)) == []

def test_a_fault_that_came_three_times_in_a_row_is_not_counted():
    base = dt.date(2026, 12, 1)
    core.store().append("Run_Log", [_log((base + dt.timedelta(days=i)).isoformat(), "the mystery fault happened near the thing") for i in range(5)])
    assert CB.faults(dt.datetime(2026, 12, 29)) == []

def test_with_no_ending_thing_the_worst_come_back_buys_no_build(monkeypatch):      # JOB M3: "else the most frequent fault" is withdrawn
    base = dt.date(2026, 12, 1)
    core.store().append("Run_Log", [_log((base + dt.timedelta(days=4 * i)).isoformat(), "the mystery fault happened near the thing") for i in range(5)])
    calls = _builds(monkeypatch)
    assert ED.start_monthly(now=dt.datetime(2027, 1, 1)) == "" and calls == []
    assert str(core.S("NEWEST_STARTED") or "") == ""

def test_the_monthly_jobs_run_before_the_brief_switch(monkeypatch):
    import whatifs.manage as MG
    import whatifs.enddates as ED2, whatifs.comebacks as CB2
    calls = []
    day = {"d": dt.datetime(2027, 1, 1)}
    monkeypatch.setattr(ED2, "monthly", lambda **k: calls.append("enddates") or [])
    monkeypatch.setattr(CB2, "monthly", lambda **k: calls.append("comebacks") or [])
    monkeypatch.setattr(MG, "now_utc", lambda: day["d"])
    core.set_setting("MONTHLY_BRIEF_ON", "FALSE")
    monkeypatch.setattr(MG, "FAKE", False)          # the real tick also asks the scout for the new models
    monkeypatch.setattr(SC, "offer", lambda **k: calls.append("offer") or [])
    MG.monthly_brief()
    MG.monthly_brief()
    assert calls == ["enddates", "comebacks", "offer"]
    assert str(core.S("MONTHLY_JOBS") or "")[:7] == "2027-01"
    day["d"] = dt.datetime(2027, 2, 1)
    MG.monthly_brief()
    assert calls.count("enddates") == 2 and calls.count("comebacks") == 2

def test_there_is_no_repair_list_file_or_reader_left():
    assert not os.path.exists(os.path.join(ROOT, ".github", "workflows", "newest.yml"))
    assert not os.path.exists(os.path.join(ROOT, "repair_list.json"))
    assert "repair_list.json" not in open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
    assert not hasattr(ED, "REPAIR_LIST") and not hasattr(ED, "red") and not hasattr(ED, "write_list")
    import importlib.util
    spec = importlib.util.spec_from_file_location("repairbot", os.path.join(ROOT, "tools", "repair.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    assert not hasattr(mod, "repair_list")

def test_nothing_here_changes_a_model_a_price_or_a_limit_by_itself():
    keys = [k for k in core.DEFAULTS if k.startswith(("FAL_", "PRICE_", "CLIP_", "BAKEOFF_"))]
    before = {k: core.S(k) for k in keys}
    mid = "fal-ai/mystery-image/v1"
    SC.offer(fetch=_seller_fetch([{"endpoint_id": mid, "_cat": "text-to-image", "metadata": {"display_name": "Mystery Image", "status": "active"}}]))
    ED.start_monthly(now=dt.datetime(2027, 1, 15))
    assert {k: core.S(k) for k in keys} == before

def test_in_his_pause_no_build_is_started_and_the_month_stays_open(monkeypatch):
    import whatifs.manage as MG
    from whatifs import builds as BLD
    mid = still_mid()
    core.set_setting("END_DATES", json.dumps([{"name": mid, "where": "w", "end": "2027-01-20", "source": "https://example.test/m"}]))
    calls = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls.append(spec) or True)
    core.set_setting("PAUSED", "TRUE")
    MG.monthly_jobs(now=dt.datetime(2027, 1, 1))
    assert calls == [] and str(core.S("MONTHLY_JOBS") or "") == "" and str(core.S("NEWEST_STARTED") or "") == ""
    core.set_setting("PAUSED", "FALSE")
    MG.monthly_jobs(now=dt.datetime(2027, 1, 9))
    assert len(calls) == 1

# ------------------------------------------------------------------ JOB M3: a mere warning buys no repair
CRASH = "tick crashed: the channel cell is missing\nTraceback (most recent call last):\n  File \"/r/whatifs/manage.py\", line 9, in tick\nRuntimeError: the channel cell is missing"
NOW = dt.datetime(2027, 1, 15)

def _builds(monkeypatch):
    from whatifs import builds as BLD
    calls = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls.append((spec, kind)) or True)
    return calls

def _said(days, msg=CRASH, level="ERROR"):
    core.store().append("Run_Log", [_log(d, msg, level) for d in days])

def _prs(monkeypatch, *prs):
    from whatifs import builds as BLD
    monkeypatch.setitem(BLD.FAKE_GH, "pulls", {str(i): p for i, p in enumerate(prs, 1)})

def _merged(body, day):
    return {"body": body, "state": "closed", "merged": True, "merged_at": f"{day}T10:00:00Z"}

def _bot(day, sig="sig0123456789", err="Traceback (most recent call last):\nRuntimeError: the channel cell is missing"):
    """The two Run_Log rows tools/repair.py writes for a repair it started."""
    core.store().append("Run_Log", [_log(day, f"repair attempt {sig} whatifs/manage.py", "INFO"), _log(day, f"repair fault {sig}: {err}", "INFO")])
    return sig

THREE = ("2027-01-10", "2027-01-11", "2027-01-12")

def test_warning_lines_alone_buy_nothing_say_so_in_one_line_and_go_into_the_report(monkeypatch, capsys):
    calls = _builds(monkeypatch)
    _said([f"2027-01-{d:02d}" for d in range(3, 13)], "the sellers list was slow", "WARN")
    _said(THREE, "upload abc: the AI label could NOT be set after the insert refused it")      # an ERROR line that stopped no job and held no film
    assert ED.start_monthly(now=NOW) == "" and calls == []
    said = [ln for ln in capsys.readouterr().out.splitlines() if "no repair build" in ln]
    assert len(said) == 1
    lines = [n["text"] for n in notes()]
    assert any("the sellers list was slow" in t and "10 " in t for t in lines)
    assert any("AI label could NOT be set" in t for t in lines)
    ED.start_monthly(now=NOW + dt.timedelta(days=1))
    assert [n["text"] for n in notes()] == lines                     # the month's report is written once

def test_the_same_error_on_three_days_buys_one_build(monkeypatch):
    calls = _builds(monkeypatch); _said(THREE)
    out = ED.start_monthly(now=NOW)
    assert out and len(calls) == 1 and calls[0][1] == "repair"
    spec = calls[0][0]
    assert spec.startswith("REPAIR.") and "the channel cell is missing" in spec and "3 of the last 31 days" in spec
    assert "no price" in spec.lower() and "no limit" in spec.lower() and "sig" in spec
    assert ED.start_monthly(now=NOW + dt.timedelta(days=3)) == "" and len(calls) == 1      # twice in one month = one

def test_fewer_than_three_days_or_old_days_or_different_errors_buy_nothing(monkeypatch):
    calls = _builds(monkeypatch)
    _said(["2027-01-10", "2027-01-10", "2027-01-10", "2027-01-11"])
    _said(["2026-12-13", "2026-12-14", "2026-12-15"], "episode failed: an old thing broke")      # before the last 31 days
    for i, d in enumerate(THREE): _said([d], f"episode failed: the {('red', 'green', 'blue')[i]} thing broke")
    assert ED.start_monthly(now=NOW) == "" and calls == []
    _said(["2026-12-16", "2026-12-17"], "episode failed: an old thing broke")      # now with 16 and 17 Dec: 16 Dec is the oldest of the 31 days, so two days only
    assert ED.start_monthly(now=NOW) == "" and calls == []

def test_each_line_that_stops_a_job_or_holds_a_film_counts(monkeypatch):
    calls = _builds(monkeypatch)
    for msg, level in (("episode failed: the voice file is empty", "ERROR"), ("pre-flight failed: fonts: not found - not starting (nothing spent)", "ERROR"),
                       ("release of SH202701 refused: the master is unreadable", "ERROR"), ("film judge: the run broke: KeyError: form", "ERROR"),
                       ("comic films: the job broke: KeyError: paper", "WARN"), ("scene of L202701: the job broke: OSError: gone", "WARN")):
        core.store().replace("Run_Log", []); core.set_setting("NEWEST_STARTED", ""); core.set_setting("END_DATE_REPAIRS", "[]"); del calls[:]
        _said(THREE, msg, level)
        assert ED.start_monthly(now=NOW) and len(calls) == 1, msg
        assert msg in calls[0][0], msg

def test_three_days_but_repaired_since_buys_nothing(monkeypatch):
    calls = _builds(monkeypatch); _said(THREE); sig = _bot("2027-01-12")
    _prs(monkeypatch, _merged(f"Automatic repair. {sig}", "2027-01-13"))
    assert ED.start_monthly(now=NOW) == "" and calls == []

def test_a_repair_that_did_not_hold_is_bought_again(monkeypatch):
    calls = _builds(monkeypatch); sig = _bot("2027-01-02")
    _prs(monkeypatch, _merged(f"Automatic repair. {sig}", "2027-01-03")); _said(THREE)
    assert ED.start_monthly(now=NOW) and len(calls) == 1

@pytest.mark.parametrize("started, pr, bought", [
    ("2027-01-01", {"state": "open", "merged": False}, 0),            # its pull request waits
    ("2027-01-13", None, 0),                                          # started two days ago, no pull request yet
    ("2027-01-01", None, 1),                                          # nothing ever came of it
    ("2027-01-01", {"state": "closed", "merged": False}, 1)])         # closed without a merge
def test_a_repair_under_way(monkeypatch, started, pr, bought):
    calls = _builds(monkeypatch); _said(THREE); sig = _bot(started)
    _prs(monkeypatch, *([dict(pr, body=f"Repair. {sig}")] if pr else []))
    ED.start_monthly(now=NOW)
    assert len(calls) == bought

def test_a_repair_that_waits_for_the_first_is_under_way(monkeypatch):
    calls = _builds(monkeypatch); _said(THREE)
    core.set_setting("BUILD_WAITING", json.dumps([{"key": "k", "month": "2027-01", "inputs": {"kind": "repair", "spec": "REPAIR. It failed:\nRuntimeError: the channel cell is missing"}}]))
    assert ED.start_monthly(now=NOW) == "" and calls == []

def test_this_looks_own_repair_merged_since_is_not_bought_again(monkeypatch):
    import re
    calls = _builds(monkeypatch); _said(THREE)
    assert ED.start_monthly(now=NOW)
    tag = re.search(r"sig[0-9a-f]{10}", calls[0][0]).group(0)
    _prs(monkeypatch, _merged(f"Repair. {tag}", "2027-01-20"))
    assert ED.start_monthly(now=dt.datetime(2027, 2, 1)) == "" and len(calls) == 1

def test_github_not_answering_about_a_started_repair_buys_nothing_and_is_asked_the_next_day(monkeypatch):
    import whatifs.manage as MG
    from whatifs import builds as BLD
    calls = _builds(monkeypatch); _said(THREE); sig = _bot("2027-01-12")
    monkeypatch.setitem(BLD.FAKE_GH, "pulls", {"1": "refused"})
    MG.monthly_jobs(now=NOW)
    assert calls == [] and str(core.S("MONTHLY_JOBS") or "") == "" and miss()["url"].endswith("/pulls")
    _prs(monkeypatch, _merged(f"Repair. {sig}", "2027-01-13"))
    MG.monthly_jobs(now=NOW + dt.timedelta(days=1))
    assert calls == [] and miss() == {} and str(core.S("MONTHLY_JOBS") or "") == "2027-01"

@pytest.mark.parametrize("days, bought", [(59, 1), (60, 1), (61, 0)])
def test_an_end_date_inside_sixty_days_buys_one_build(monkeypatch, days, bought):
    calls = _builds(monkeypatch)
    end = (NOW.date() + dt.timedelta(days=days)).isoformat()
    core.set_setting("END_DATES", json.dumps([{"name": still_mid(), "where": "w", "end": end, "source": "s"}]))
    ED.start_monthly(now=NOW); ED.start_monthly(now=NOW)
    assert len(calls) == bought

def test_a_model_that_only_the_price_book_names_buys_nothing(monkeypatch):
    calls = _builds(monkeypatch)
    core.set_setting("MODEL_PRICES", json.dumps({"claude-old-1": {"in": 1, "out": 2}}))
    ED.monthly(now=NOW, pages=_pages(claude=_claude(("claude-old-1", "February 1, 2027"))))
    row = next(r for r in table_rows() if r["name"] == "claude-old-1")
    assert row["end"] == "2027-02-01" and ED.due(NOW) == []
    assert ED.start_monthly(now=NOW) == "" and calls == []

def test_in_his_pause_an_error_buys_nothing_and_the_month_stays_open(monkeypatch):
    import whatifs.manage as MG
    calls = _builds(monkeypatch); _said(THREE); core.set_setting("PAUSED", "TRUE")
    MG.monthly_jobs(now=NOW)
    assert calls == [] and str(core.S("MONTHLY_JOBS") or "") == ""
    core.set_setting("PAUSED", "FALSE")
    MG.monthly_jobs(now=NOW + dt.timedelta(days=1))
    assert len(calls) == 1 and str(core.S("MONTHLY_JOBS") or "") == "2027-01"

def test_a_year_change_from_december_to_january(monkeypatch):
    calls = _builds(monkeypatch)
    core.set_setting("NEWEST_STARTED", "2026-12|something of last month")
    _said(["2026-12-29", "2026-12-30", "2026-12-31"])
    assert ED.start_monthly(now=dt.datetime(2027, 1, 1)) and len(calls) == 1
    assert str(core.S("NEWEST_STARTED")).startswith("2027-01|")
    del calls[:]; core.set_setting("NEWEST_STARTED", "")
    core.set_setting("END_DATES", json.dumps([{"name": still_mid(), "where": "w", "end": "2027-01-20", "source": "s"}]))
    assert ED.start_monthly(now=dt.datetime(2026, 12, 1)) and "in 50 days" in calls[0][0]

# ------------------------------------------------------------------ the sellers' pages
def _claude(*rows):
    head = "# Model deprecations\n\n## Model status\n\n| API Model Name | Current State | Deprecated | Tentative Retirement Date |\n|:---|:---|:---|:---|\n"
    return head + "".join(f"| `{m}` | Deprecated | December 1, 2026 | {end} |\n" for m, end in rows)

def _google(*rows):
    return ("<table><tr><th>Model</th><th>Release date</th><th>Shutdown date</th><th>Recommended replacement</th></tr>"
            + "".join(f"<tr><td><code>{m}</code></td><td>May 7, 2026</td><td>{end}</td><td>x</td></tr>" for m, end in rows) + "</table>")

def _fal(mid, when=""):
    return f"<h1>{mid}</h1><p>$0.05 per second</p>" + (f"<div>This endpoint will be deprecated on {when}.</div>" if when else "")

def _pages(claude=None, google=None, meta=None, node=None, sunset=None, fal=None, down=(), seen=None):
    def read(url, headers=None):
        if seen is not None: seen.append(url)
        if any(d in url for d in down): raise OSError("no answer")
        if "platform.claude.com" in url: return claude if claude is not None else _claude(("claude-other", "N/A")), {}
        if "ai.google.dev" in url: return google if google is not None else _google(("gemini-other", "No shutdown date announced")), {}
        if "developers.facebook.com" in url: return meta or "<table><tr><td>v24.0</td><td>October 8, 2025</td><td>February 18, 2028</td></tr></table>", {}
        if "nodejs.json" in url: return node or json.dumps([{"cycle": "22", "eol": "2027-04-30"}]), {}
        if "api.github.com" in url: return "{}", ({"sunset": sunset} if sunset else {})
        if url.startswith("https://fal.ai/models/"):
            mid = url.split("/models/", 1)[1]; return _fal(mid, (fal or {}).get(mid, "")), {}
        if "api.fal.ai" in url: return json.dumps({"models": []}), {}
        raise AssertionError(url)
    return read

def _roles():
    core.store().append("Models", [{"role": "opus", "model": "claude-tale-9-1"}, {"role": "gem_pro", "model": "gemini-tale-pro"}])

def test_every_seller_with_an_end_date_is_read(monkeypatch):
    from whatifs import publish as PUB
    _roles(); monkeypatch.setattr(PUB, "_meta_key", lambda: "set")
    core.set_setting("META_GRAPH_VERSION", "v21.0")
    seen = []
    ED.monthly(now=NOW, pages=_pages(
        claude=_claude(("claude-tale-9-1-20260101", "March 1, 2027")), google=_google(("gemini-tale-pro", "February 20, 2027")),
        meta="<table><tr><td>v21.0</td><td>October 2, 2024</td><td>January 21, 2027</td></tr></table>",
        sunset="Fri, 10 Mar 2028 00:00:00 GMT", fal={still_mid(): "March 5, 2027"}, seen=seen))
    ends = {r["name"]: r["end"] for r in table_rows()}
    assert ends["claude-tale-9-1"] == "2027-03-01" and ends["gemini-tale-pro"] == "2027-02-20" and ends[still_mid()] == "2027-03-05"
    assert ends["Node 22"] == "2027-04-30" and ends["Meta Graph v21.0 (Facebook / Instagram)"] == "2027-01-21"
    assert ends["GitHub REST API 2022-11-28"] == "2028-03-10"
    assert miss() == {}
    assert [x["name"] for x in ED.due(NOW)][0] == "Meta Graph v21.0 (Facebook / Instagram)"
    assert any(u.startswith("https://fal.ai/models/elevenlabs/") for u in seen)      # the voice and the music in use are asked too

def test_a_date_that_three_fal_pages_share_is_a_notice_of_the_whole_site():
    mids = [str(core.S(k)) for k in ("FAL_STILL_MODEL", "FAL_PREMIUM_MODEL", "FAL_CLIP_SOUND_MODEL")]
    ED.monthly(now=NOW, pages=_pages(fal={m: "February 1, 2027" for m in mids}))
    assert ED.due(NOW) == []
    assert any("2027-02-01" in n["text"] and mids[0] in n["text"] for n in notes())      # said in the report, never dropped in silence

def test_a_sellers_page_that_does_not_answer_is_tried_the_next_day_and_never_green(monkeypatch):
    import whatifs.manage as MG
    _roles(); core.set_setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(ED, "_read", _pages(down=("platform.claude.com",), google="<p>a new page</p>"))
    MG.monthly_jobs(now=NOW)
    assert str(core.S("MONTHLY_JOBS") or "") == ""
    urls = set(miss()["urls"])
    assert urls == {ED.CLAUDE_PAGE, ED.DR.ENDS_PAGE}                 # no answer, and a form we do not know
    monkeypatch.setattr(ED, "_read", _pages(down=("platform.claude.com",)))
    MG.monthly_jobs(now=NOW + dt.timedelta(days=1))
    assert set(miss()["urls"]) == {ED.CLAUDE_PAGE} and str(core.S("MONTHLY_JOBS") or "") == ""
    MG.monthly_jobs(now=NOW + dt.timedelta(days=2))
    assert miss()["told"] and str(core.S("MONTHLY_JOBS") or "") == "2027-01"
    mails = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == "newest_mail|2027-01"]
    assert len(mails) == 1 and "model-deprecations" in str(mails[0].get("text") or "")

def test_an_unused_service_is_not_read(monkeypatch):
    seen = []
    ED.monthly(now=NOW, pages=_pages(seen=seen))
    assert not any("facebook" in u or "platform.claude.com" in u for u in seen)      # no Meta key, no WhatsApp, no Claude model: neither is asked
