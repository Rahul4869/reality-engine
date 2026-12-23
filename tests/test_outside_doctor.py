"""OUTSIDE 3 (22 Dec 2026, NO_HANDS row 31): the monthly doctor. On the 2nd of a month the last month's warnings, errors, held films and silent days are read;
code counts what came back, one paid look (at most Rs 25) names at most three faults, each is ONE card with "Build fix"; nothing found = one line on his page.
A free job runs the simulated life (tools/livesim.py) before it, without a key. Fake mode, no key, no network."""
import datetime as dt, json, os, re, subprocess, sys
import pytest, time_machine, yaml
from whatifs import builds as BLD, checkup as CU, core, costguard as CG, dash as D, governor as G, manage as MG, models as M, notify as NT, plain as PL, silence as SIL
from tests import skip_policy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEB2 = dt.datetime(2027, 2, 2, 7, 40, tzinfo=dt.timezone.utc)
D1, H = dt.timedelta(days=1), dt.timedelta(hours=1)
SEND = "the Short's voice could not be sent to 'What if the Moon left?' (try {n}): https://fal.run/x?id={n} said 500"


def _jan(day, hour=9): return dt.datetime(2027, 1, day, hour, tzinfo=dt.timezone.utc)
def _log(t, message, level="WARN", job="special"): core.store().append("Run_Log", [{"ts": core.iso(t), "job": job, "episode_id": "", "level": level, "message": message}])
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "monthly_fault"]
def _yml(f="checkup.yml"): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8"))


def _posted(sid, t):
    core.store().append("Specials", [{"ts": core.iso(t - 6 * H), "id": sid, "kind": "short", "title": "A Short", "yt_id": f"V{sid}", "status": "POSTED", "made": core.iso(t - 6 * H)}])
    core.store().append("Ladder", [{"ts": core.iso(t), "id": sid, "yt_id": f"V{sid}", "posted": core.iso(t), "state": "POSTED"}])


@pytest.fixture
def month(setting):
    """A running channel on 2 February 2027 that posted every third day of January: no silent day, no fault."""
    for k, v in (("PAUSED", "FALSE"), ("RESUMED_AT", "2026-12-26T06:00:00Z")): setting(k, v)
    for i in range(12): _posted(f"SH{i}", _jan(1, 6) + i * 3 * D1 - H)
    with time_machine.travel(FEB2, tick=False): yield


@pytest.fixture
def look(monkeypatch):
    """The paid look, answered by the test: `look.says` is its answer (or an error), `look.asked` the prompts it was given."""
    class Look: asked, says = [], {"faults": []}
    me = Look(); me.asked = []
    def ask(role, system, prompt, **k):
        assert role == CU.ROLE; me.asked.append(prompt)
        if isinstance(me.says, Exception): raise me.says
        return me.says(prompt) if callable(me.says) else me.says
    monkeypatch.setattr(M, "ask", ask); return me


def _gid(prompt, words): return next(re.match(r"(G\d+)", l).group(1) for l in prompt.splitlines() if words in l)


# ---------------------------------------------------------------- what came back is counted by code
def test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about(month):
    for n, d in enumerate((4, 11, 23)): _log(_jan(d), SEND.format(n=n))
    _log(_jan(5), "the Sheet was busy once"); _log(_jan(5, 11), "the Sheet was busy once")            # one day only: it did not come back
    _log(_jan(6), "all is well", level="INFO"); _log(_jan(9), "all is well", level="INFO")            # not a warning
    _log(dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc), "an older month"); _log(FEB2 - H, "an older month")      # not last month
    g, = CU.groups(FEB2); assert (g["kind"], g["n"], g["days"], g["last"][:10], g["jobs"]) == ("WARN", 3, 3, "2027-01-23", ["special"]), g


def test_what_was_over_before_his_last_resume_did_not_come_back(month, setting):
    setting("RESUMED_AT", core.iso(_jan(15)))
    for d in (3, 4, 5): _log(_jan(d), "an old fault of the days before")
    for d in (12, 20): _log(_jan(d), "a fault that lived on")
    assert [g["what"] for g in CU.groups(FEB2)] == ["a fault that lived on"]


def test_nothing_private_leaves_in_the_words_of_a_group(month):
    """An order is an input of a job on a PUBLIC repository: no title, link, address, number or id of a video stands in it."""
    for d in (4, 11): _log(_jan(d), f"upload of \"What if the Moon left?\" (dQw4w9WgXcQ, SH202701040700) for some.body@example.com failed at https://x.example/y{d}: code 4{d}")
    w = CU.groups(FEB2)[0]["what"]
    assert not re.search(r"Moon|dQw4|SH2027|@|http|\d", w) and "upload of" in w and "failed at" in w, w
    for said in ("posted: What if you didn't sleep for a week? now", "the title 'What if you didn't sleep' was cut", "cut: \"What if you didn't sl"): assert not re.search(r"sl|you|week", CU.mask(said)), CU.mask(said)


def test_a_crash_is_known_by_its_last_line_of_code(month):
    trace = "special crashed: list index out of range\nTraceback (most recent call last):\n  File \"/home/runner/work/x/x/whatifs/cli.py\", line 12, in main\n  File \"/home/runner/work/x/x/whatifs/shorts2.py\", line 99, in make\nIndexError: list index out of range"
    for d in (4, 11): _log(_jan(d), trace, level="ERROR")
    g, = CU.groups(FEB2); assert g["kind"] == "ERROR" and g["where"] == "whatifs/shorts2.py, function make" and "Traceback" not in g["what"], g


def test_films_held_by_one_check_and_films_that_broke_are_groups(month):
    for i, s in enumerate(("HELD (short_open, short_kept)", "FILE_HELD (short_open)", "FAILED (voice)", "HELD (his word: no)")):
        core.store().append("Specials", [{"ts": core.iso(_jan(8)), "id": f"SHX{i}", "kind": "short", "status": s, "title": "x"}])
    g, = CU.groups(FEB2); assert (g["kind"], g["n"]) == ("FILM", 2) and "short_open" in g["what"], "two films on one day came back; one film did not, and his own word is no fault"


def test_silent_days_are_counted_from_his_resume_and_never_in_a_pause(setting):
    setting("RESUMED_AT", core.iso(_jan(10)))
    for s, d in (("A", 2), ("B", 12), ("C", 25)): _posted(s, _jan(d))
    g, = CU.groups(FEB2); assert g["kind"] == "SILENCE" and (g["n"], g["days"]) == (2, 13 + 6), g      # 12 -> 25 January and 25 -> 1 February; 2 -> 10 was his pause


def test_the_silence_alarm_and_the_doctor_read_the_same_public_films(month):
    assert SIL.last_public(FEB2) == max(SIL.publics(FEB2)) and len(SIL.publics(FEB2)) == 11


# ---------------------------------------------------------------- the month's look
def test_nothing_came_back_no_call_no_card_one_line_on_his_page(month, look):
    _log(_jan(5), "the Sheet was busy once")
    out = CU.run(); assert out["found"] == 0 and look.asked == [] and core.store().rows("Owner_Actions") == [], "nothing to ask about: the month costs Rs 0"
    line = D.panel(D.build_snapshot())["videos"]["checkup"]
    assert line.startswith("Monthly check on 2 Feb: no fault of January came back"), line
    assert CU.run()["skipped"] == "done"
    html = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read(); assert "esc(v.checkup)" in html


def test_the_look_sees_a_fault_that_is_none_and_no_card_is_sent(month, look):
    for d in (4, 11): _log(_jan(d), "the provider was busy")
    assert CU.run()["found"] == 0 and len(look.asked) == 1 and _cards() == [] and "no fault of January came back" in CU.line()


def test_at_most_three_faults_are_named_each_is_one_card_with_build_fix(month, look):
    for w in ("alpha breaks", "bravo breaks", "charlie breaks", "delta breaks"):
        for d in (4, 11): _log(_jan(d), w)
    names = ("alpha", "bravo", "charlie", "delta")
    look.says = lambda p: {"faults": [{"group": "G99", "what": "a thing nobody saw"}] + [{"group": _gid(p, w), "what": f"The {w} step stops."} for w in names]}
    out = CU.run(); cards = _cards(); assert out["found"] == 3 and len(cards) == 3 and len(look.asked) == 1, out
    for c, w in zip(cards, names):
        assert NT.subject(c["text"]) == f"A fault came back: The {w} step stops.", "his mail's subject says the thing"
        assert f"The {w} step stops." in c["text"] and "2 days" in c["text"] and "11 Jan" in c["text"] and "nobody saw" not in c["text"], c["text"]
        assert [l for l, _v in json.loads(c["buttons"])] == ["Build fix", "Leave it"] and c["default_action"] and c["expires_at"] and c["tier"] == "now" and c["urgent"] == ""
        p = PL.words(c); assert PL.changes(c) and p["title"] and not any("{" in str(v) for v in p.values()), p
    assert CU.line().startswith("Monthly check on 2 Feb: 3 faults of January came back")
    assert CU.run()["skipped"] == "done" and len(_cards()) == 3 and len(look.asked) == 1


def test_build_fix_goes_to_the_repair_bot_with_a_masked_order_and_nothing_is_built_without_it(month, look, monkeypatch):
    for n, d in enumerate((4, 11)): _log(_jan(d), SEND.format(n=n))
    look.says = {"faults": [{"group": "G1", "what": "A finished script gets no voice, so no Short comes out."}]}
    asked = []; monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", *a, **k: asked.append((spec, kind)) or True)
    CU.run(); c, = _cards(); assert asked == [], "a card builds nothing"
    with time_machine.travel(FEB2 + 21 * D1 + H, tick=False): NT.expire_defaults()
    assert asked == [] and _cards()[0]["status"] == "DEFAULTED", "his silence builds nothing"; core.store().update("Owner_Actions", "id", c["id"], {"status": "OPEN"})
    assert NT.answer(c["id"], "BUILDFIX") == "fix build started"
    (spec, kind), = asked; assert kind == "feature" and spec.startswith("MONTHLY CHECK"), "the road of caretaker._policy_answer: it waits for his Merge"
    assert "A finished script gets no voice" in spec and "the Short's voice could not be sent to" in spec and "2 times on 2 days" in spec and "Never loosen" in spec, spec
    assert not re.search(r"Moon|https?://|@", spec), "a public job's input holds no title and no link"


def test_a_build_the_money_holds_is_said_as_it_is(month, look, monkeypatch):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    look.says = {"faults": [{"group": "G1", "what": "Alpha stops."}]}; CU.run()
    monkeypatch.setattr(BLD, "request_build", lambda *a, **k: False); assert NT.answer(_cards()[0]["id"], "BUILDFIX") == BLD.said(False)


def test_a_fault_he_left_is_not_asked_again(month, look):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    for d in (3, 9): _log(dt.datetime(2027, 2, d, 9, tzinfo=dt.timezone.utc), "alpha breaks")
    for i in range(10): _posted(f"SF{i}", dt.datetime(2027, 2, 1, 6, tzinfo=dt.timezone.utc) + i * 3 * D1)
    look.says = {"faults": [{"group": "G1", "what": "Alpha stops."}]}; CU.run(); NT.answer(_cards()[0]["id"], "OK")
    with time_machine.travel(dt.datetime(2027, 3, 2, 8, tzinfo=dt.timezone.utc), tick=False):
        assert CU.run()["found"] == 0 and len(_cards()) == 1 and len(look.asked) == 1


def test_off_or_paused_it_reads_and_pays_nothing(month, look, setting):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    setting("PAUSED", "TRUE"); assert CU.run()["skipped"] == "paused"
    setting("PAUSED", "FALSE"); setting("CHECKUP_ON", "FALSE"); assert CU.run()["skipped"] == "off" and CU.line() == ""
    assert look.asked == [] and _cards() == [] and core.DEFAULTS["CHECKUP_ON"][0] == "TRUE"


# ---------------------------------------------------------------- the money
def test_one_look_is_at_most_rs_25_whichever_model_of_its_chain_answers():
    assert core.DEFAULTS["CHECKUP_MAX_INR"][0] == "25" and 0 < CU.price_inr() <= 25, CU.price_inr()


def test_the_prompt_never_grows_past_what_was_priced(month, look):
    for i in range(80):
        for d in (4, 11): _log(_jan(d), "fault " + "".join(chr(97 + (i // 26 ** k) % 26) for k in range(3)) + " " + "x" * 400)
    CU.run(life={"ran": True, "ok": False, "text": "y" * 90000}); assert len(CU.SYSTEM) + len(look.asked[0]) <= CU.MAX_CHARS and "yyy" in look.asked[0]


def test_the_look_is_a_growth_extra_and_waits_when_that_money_is_used(month, look, setting, monkeypatch):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    want = []; monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: (want.append((inr, kind)), (False, "growth allowance used"))[1])
    out = CU.run(); assert out["skipped"] == "money" and want == [(CU.price_inr(), "extra")] and look.asked == [] and _cards() == []
    assert "not looked at yet" in CU.line() and "January" in CU.line()
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "ok")); assert CU.run()["found"] == 0 and len(look.asked) == 1, "the next day it is tried again"
    core.store().append("Cost_Log", [{"ts": core.iso(FEB2), "item": "llm", "role": CU.ROLE, "inr": "9", "basis": "measured"}])
    assert G.month_spend_of(G._prefixes("GROWTH_ITEMS")) == 9, "it counts inside the month's growth money"


def test_two_looks_of_one_month_stay_under_the_same_ceiling(month, look, monkeypatch):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "ok"))
    core.store().append("Cost_Log", [{"ts": core.iso(FEB2 - H), "item": "llm", "role": CU.ROLE, "inr": "12", "basis": "measured"}])
    assert CU.run()["skipped"] == "money" and look.asked == []


def test_a_look_that_failed_is_tried_again_and_says_nothing_untrue(month, look, monkeypatch):
    for d in (4, 11): _log(_jan(d), "alpha breaks")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "ok"))
    look.says = RuntimeError("all models failed"); assert CU.run()["skipped"] == "failed" and _cards() == [] and "not looked at yet" in CU.line()
    look.says = "no json"; assert CU.run()["skipped"] == "failed" and "not looked at yet" in CU.line()
    look.says = {"faults": [{"group": "G1", "what": "Alpha stops."}]}; assert CU.run()["found"] == 1 and len(_cards()) == 1


def test_the_cost_model_has_its_line(setting):
    l, = [x for x in CG.lines("org") if x["key"] == "checkup"]; assert l["n"] == 1 and l["unit_inr"] == pytest.approx(CU.price_inr(), abs=0.01) and l["calls"] == {f"text:{CU.ROLE}": 1}
    setting("CHECKUP_ON", "FALSE"); assert not [x for x in CG.lines("org") if x["key"] == "checkup"]
    assert CU.ROLE in M.ROUTES and CU.ROLE in CG.OVERHEAD


# ---------------------------------------------------------------- the simulated life: free, without a key
def _tool(tmp_path, body):
    (tmp_path / "tools").mkdir(); (tmp_path / "DUET").mkdir(); (tmp_path / "tools" / "livesim.py").write_text(body, encoding="utf-8"); return str(tmp_path)


def test_the_simulated_life_runs_without_a_key_and_its_report_is_read(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_KEY", "sk-planted-key-of-a-test"); monkeypatch.setenv("SHEET_ID", "planted-sheet-id")
    root = _tool(tmp_path, "import os\nopen(os.path.join('DUET','REPORT_LIVESIM.md'),'w').write('BREAK day 9: two uploads of one film ' + str([k for k in ('ANTHROPIC_KEY','SHEET_ID') if os.environ.get(k)]) + os.environ['WI_FAKE'])\n")
    out = CU.simulate(root); assert out["ran"] and out["ok"] and out["text"] == "BREAK day 9: two uploads of one film []1", out


LIVED = "a: 612 s real; /tmp/livesim_a_x\n{\"pipeline/tick\": 240}\nunknown roads: {\n \"GET some.host/v1\": 2\n}\n"      # what tools/livesim.py prints (branch desk/livesim-22dec at df3b8cc2, run here on 22 Dec); it ends 0 with breaks and without
BREAK = "2027-01-04 03:41 3 job pipeline.yml tick ended red | whatifs/ladder.py:12 read: KeyError: 'views' | 88.log\n"


NEWER = "2027-01-04 03:41 | 3 times, last 2027-01-09 | job | pipeline.yml tick ended red | whatifs/ladder.py:12 read: KeyError: 'views' | 88.log\n"      # the same at 11e31979, an hour later


@pytest.mark.parametrize("said", [BREAK, NEWER, "life a, day 9: a break in words nobody has printed yet\n"])
@pytest.mark.parametrize("roads", ["{\n \"GET some.host/v1\": 2\n}", "{}"])
def test_of_a_life_that_ran_only_its_breaks_are_read_in_whatever_words(tmp_path, said, roads):
    """A break the doctor does not recognise must never read as a clean life: all that follows the tool's own summary is its breaks."""
    out = CU.simulate(_tool(tmp_path, f"print({LIVED.split('{', 2)[0] + 'unknown roads: ' + roads + chr(10) + said!r}, end='')\n")); assert out["ran"] and out["ok"] and out["text"] == said.strip(), out


def test_a_summary_the_doctor_cannot_read_is_handed_on_whole(tmp_path):
    out = CU.simulate(_tool(tmp_path, "print('unknown roads: none today')\nprint('something broke')\n")); assert "something broke" in out["text"], out


def test_a_life_without_a_break_asks_nobody_and_costs_nothing(tmp_path, month, look):
    out = CU.simulate(_tool(tmp_path, f"print({LIVED!r}, end='')\n")); assert out["ran"] and out["ok"] and out["text"] == "", out
    assert CU.run(life=out) == {"found": 0} and look.asked == [] and _cards() == [] and "Its test of simulated weeks ran to the end." in CU.line()


UNANSWERED = ("2027-01-11 00:00 | 22 times, last 2027-02-01 | waits | a question to him of kind push_on stays open for more than 15 days |  | \n"
              "2027-01-17 00:00 | 49 times, last 2027-03-06 | waits | a question to him of kind google_credit stays open for more than 15 days |  | \n")


def test_the_questions_nobody_taps_in_the_simulated_life_are_no_faults(tmp_path):
    """The join of 23 Dec 2026: the life of desk/livesim-22dec has nobody who taps, so every one ends with these lines - each month a paid look and perhaps a false card. All other lines stay."""
    out = CU.simulate(_tool(tmp_path, f"print({LIVED + UNANSWERED!r}, end='')\n")); assert out["ran"] and out["ok"] and out["text"] == "", out
    stuck = "2027-01-09 00:00 | 4 times, last 2027-01-12 | waits | a Short stays 'MAKING' for more than 5 days | SH |  | \n"
    zero = "2027-01-01 00:00 | 3 times, last 2027-03-01 | plan | 2026-12: 0 public of 18 planned (made 0, held 0, failed 3; Rs 854 of Rs 13250 spent) |  | \n"
    (tmp_path / "tools" / "livesim.py").write_text(f"print({LIVED + UNANSWERED + stuck + zero!r}, end='')\n", encoding="utf-8")
    assert CU.simulate(str(tmp_path))["text"] == (stuck + zero).strip()


def test_the_doctor_waits_as_long_as_a_life_really_takes():
    """The join of 23 Dec 2026: 70 days took 2,091 to 2,481 s on a four-core machine; a limit just above that would read a slow machine as a fault. The job's own clock stays beyond it."""
    import inspect
    limit = inspect.signature(CU.simulate).parameters["limit_s"].default; assert 2481 * 1.7 <= limit <= _yml()["jobs"]["life"]["timeout-minutes"] * 60 - 900, limit


def test_a_simulated_life_that_breaks_off_is_told_with_its_last_words(tmp_path):
    root = _tool(tmp_path, "import sys\nprint('day 3 was lived')\nsys.exit('the store could not be laid')\n"); (tmp_path / "DUET" / "REPORT_LIVESIM.md").write_text("an old report", encoding="utf-8")
    os.utime(tmp_path / "DUET" / "REPORT_LIVESIM.md", (1, 1))
    out = CU.simulate(root); assert out["ran"] and not out["ok"] and "could not be laid" in out["text"] and "old report" not in out["text"], out


def test_a_break_of_the_simulated_life_may_be_named_as_a_fault(month, look):
    look.says = {"faults": [{"group": "G1", "what": "In the simulated weeks one film went out twice."}]}
    out = CU.run(life={"ran": True, "ok": True, "text": "BREAK day 9: two uploads of one film (whatifs/release.py:210)"})
    assert out["found"] == 1 and "whatifs/release.py:210" in json.loads(core.S("CHECKUP_STATE"))["orders"][_cards()[0]["dedupe_key"]] and "simulated" in _cards()[0]["text"]


def test_the_tool_that_is_not_there_yet_is_said_and_the_month_is_read_without_it(tmp_path, month, look):
    out = CU.simulate(str(tmp_path)); assert out["ran"] is False and "tools/livesim.py" in out["why"]
    assert CU.run(life=out)["found"] == 0 and look.asked == [] and "simulated" not in CU.line()


def test_the_real_tool_is_run_the_way_the_doctor_calls_it():
    """The seam of branch desk/livesim-22dec: once tools/livesim.py stands beside this file, it must take the doctor's call (no argument, the folder it lies in)
    and explain itself. Until then the test skips with its reason; on GitHub (no skip allowed) it proves the seam says so."""
    if not os.path.exists(os.path.join(ROOT, "tools", "livesim.py")):
        why = CU.simulate(ROOT)["why"]; assert "tools/livesim.py" in why
        if not skip_policy.strict(): pytest.skip("tools/livesim.py is not on this branch yet (branch desk/livesim-22dec): " + why)
        return
    r = subprocess.run([sys.executable, os.path.join("tools", "livesim.py"), "--help"], cwd=ROOT, env=dict(os.environ, WI_FAKE="1"), capture_output=True, text=True, timeout=100)
    assert r.returncode == 0, r.stderr[-1500:]


# ---------------------------------------------------------------- the job
def test_the_job_runs_on_the_2nd_and_tries_again_until_the_6th():
    y = _yml(); on = y[True]; assert [s["cron"] for s in on["schedule"]] == ["37 7 2 * *", "37 7 3-6 * *"] and set(on) == {"schedule", "workflow_dispatch"}
    life, look = y["jobs"]["life"], y["jobs"]["look"]
    assert life["if"] == "github.event.schedule != '37 7 3-6 * *'", "the simulated life is lived once a month"
    assert look["needs"] == "life" and "cancelled()" in look["if"] and look["concurrency"]["group"] == "sheet-heavy"
    runs = "\n".join(str(s.get("run") or "") for s in life["steps"]); assert "whatifs.cli livesim" in runs
    assert "whatifs.cli checkup" in "\n".join(str(s.get("run") or "") for s in look["steps"])


def test_a_doctor_that_crashes_is_heard_by_the_repair_bot():
    assert _yml()["name"] in _yml("repair.yml")[True]["workflow_run"]["workflows"]


def test_the_free_job_holds_no_key():
    life = json.dumps(_yml()["jobs"]["life"]); assert "secrets." not in life and _yml()["jobs"]["life"]["env"]["WI_FAKE"] == "1"
    assert _yml()["jobs"]["life"]["permissions"] == {"contents": "read"} == _yml()["permissions"]


def test_the_two_commands_hand_the_life_over(tmp_path, month, monkeypatch, capsys):
    from whatifs import cli
    out = tmp_path / "out"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setattr(CU, "simulate", lambda *a: {"ran": True, "ok": False, "text": "BREAK day 9\nsecond line"})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "livesim"]); cli.main()
    key, _, val = out.read_text(encoding="utf-8").strip().partition("="); assert key == "life" and "\n" not in val, "one line: a report never writes a second output"
    got = []; monkeypatch.setattr(CU, "run", lambda life=None, now=None: got.append(life) or {"found": 0}); monkeypatch.setenv("CHECKUP_LIFE", val)
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "checkup"]); cli.main(); assert got == [{"ran": True, "ok": False, "text": "BREAK day 9\nsecond line"}]
    monkeypatch.setenv("CHECKUP_LIFE", ""); cli.main(); assert got[1] is None
    assert "Traceback" not in capsys.readouterr().out


def test_offline_the_whole_look_runs_with_the_stand_in_model(month):
    for d in (4, 11): _log(_jan(d), "alpha breaks", level="ERROR")
    assert CU.run()["found"] == 1 and len(_cards()) == 1


def test_the_cost_line_only_reads(monkeypatch):
    """An estimate never writes: a live price look-up may discover models and write the Sheet in the middle of a sum (the month's table came out wrong that way)."""
    from whatifs import costguard as CG, models as M
    core.set_setting("DRIFT_ON", "TRUE"); assert CG.lines("org")      # as shipped: the live look-up asks for the model of today
    def no(*a, **k): raise AssertionError("an estimate asked for a live model or wrote a cell")
    monkeypatch.setattr(M, "model", no); monkeypatch.setattr(core, "set_setting", no)
    row = next(l for l in CG.lines("org") if l["key"] == "checkup")
    assert 0 < row["inr"] <= core.S("CHECKUP_MAX_INR", float), row
