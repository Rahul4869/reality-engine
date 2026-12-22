"""BATTLE B (22 Dec 2026, the brief's version 2): the free Claude credit makes what is shown until 31 January. The door (credit only, its own stops, one run at a time), the
picker's exam, topics, openings, scripts and follow-ups - each whole on fakes - and the live run that takes them by itself."""
import datetime as dt, json, os, re, sys
import pytest
from whatifs import core, fakes as FK, formats as FMT, governor as G, models as M, premise as PRM, shorts2 as SH, win as WIN, winparts as WP
from whatifs.org import finance as FIN

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
LINE = [{"usd": 196, "from": "2026-12-12", "until": "2027-01-10"}]

@pytest.fixture
def credit(setting, monkeypatch):
    """The credit's line open as it stands today, the stop set by the desk, no run open before or after."""
    at = {"now": NOW}
    for mod in (core, FIN, G, WIN, WP): monkeypatch.setattr(mod, "now_utc", lambda: at["now"])
    for k, v in {"STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE", "CREDIT_TRUE_ZERO_OK": "TRUE", "USD_INR": "117", "CLAUDE_CREDIT_LINES": json.dumps(LINE), "CLAUDE_CREDIT_USD_MONTH": "196",
                 "CLAUDE_CREDIT_FROM": "2026-12-12", "CLAUDE_CREDIT_UNTIL": "2027-01-10", "WIN_USD_MOST": "165", "WIN_RUN_USD_MOST": "20"}.items(): setting(k, v)
    FIN.forget(); WIN._RUN.clear(); WP._CARDS.clear(); monkeypatch.setattr(core, "COST_TAPS", core.COST_TAPS); at["set"] = setting
    yield at
    WIN.close_run()

def _paid(ep, usd, provider="anthropic"):
    core.store().append("Cost_Log", [{"ts": "2026-12-22T08:00:00Z", "episode_id": ep, "item": "claude_writer", "provider": provider, "units": 1, "inr": usd * 117.0, "basis": "list", "role": "writer"}])
    FIN.forget(); core._base["v"] = None          # another run's bill, read anew

def _ask(ep, **k): return M.ask("win_duel", "s", 'A: title "x"\nB: title "y"\n', episode=ep, fake_key="win_duel", **k)

# ================================================================== 0. THE DOOR
def test_off_by_default_and_every_reason_keeps_it_shut(credit):
    assert core.DEFAULTS["WIN_USD_MOST"][0] == "0" and core.DEFAULTS["WIN_RUN_USD_MOST"][0] == "0" and core.DEFAULTS["WIN_GOOGLE_INR_MOST"][0] == "0"
    assert WIN.why_shut() == ""
    for k, v, word in (("WIN_USD_MOST", "0", "switched off"), ("CREDIT_WIDE_ON", "FALSE", "CREDIT_WIDE_ON"), ("CREDIT_TRUE_ZERO_OK", "FALSE", "true zero"), ("STRATEGY_ON", "FALSE", "CEO"), ("PAUSED", "TRUE", "paused")):
        was = core.S(k); credit["set"](k, v)
        assert word in WIN.why_shut(), k
        with pytest.raises(WIN.Shut): WIN.open_run("exam", 5)
        credit["set"](k, was)
    credit["set"]("PAUSED", "TRUE"); assert WIN.why_shut(pause_ok=True) == ""                      # the desk's own word, given with the start by hand
    assert "paused" in FIN.wide_why(), "no other lane of the credit passes his pause"

def test_refused_on_a_closed_line_and_when_it_ends_within_a_day(credit):
    for day, word in ((dt.datetime(2027, 1, 11, 6, tzinfo=dt.timezone.utc), "no credit line"), (dt.datetime(2027, 1, 10, 6, tzinfo=dt.timezone.utc), "within a day"), (dt.datetime(2027, 1, 8, 6, tzinfo=dt.timezone.utc), "")):
        credit["now"] = day; assert (word in WIN.why_shut()) if word else WIN.why_shut() == "", day
    credit["now"] = NOW; _paid("SH1", 180)                                                         # the credit is one purse: what other work took of it is gone
    assert "used up" in WIN.why_shut()

def test_a_run_never_opens_without_a_figure_and_never_above_any_stop(credit):
    credit["set"]("WIN_RUN_USD_MOST", "0")
    with pytest.raises(WIN.Shut, match="no stop"): WIN.open_run("exam")
    assert WIN.open_run("exam", 900)["most"] == 25.0; WIN.close_run()                              # the part's own most, whatever is typed
    _paid(WIN.prefix() + "20261222-exam-a", 21); assert WIN.open_run("exam", 25)["most"] == 4.0; WIN.close_run()      # over ALL runs of the part
    _paid(WIN.prefix() + "20261222-exam-b", 4)
    with pytest.raises(WIN.Shut, match="this part"): WIN.open_run("exam", 25)
    credit["set"]("WIN_USD_MOST", "26"); assert WIN.open_run("topics", 30)["most"] == 1.0; WIN.close_run()            # what all runs together leave
    _paid(WIN.prefix() + "20261222-topics-b", 1)
    with pytest.raises(WIN.Shut, match="all runs together"): WIN.open_run("topics", 30)
    credit["set"]("WIN_USD_MOST", "100000"); _paid(WIN.prefix() + "20261222-topics-c", 138)
    assert WIN.open_run("openings", 45)["most"] == 1.0; WIN.close_run()                            # 164 of the 165 that no cell can lift
    _paid("CRD-exam-20261222-1", 6); assert WIN.open_run("openings", 45)["most"] < 0.7              # and the credit's own floor stays under all of it

def test_a_second_start_is_refused_while_a_run_lives_and_never_after(credit, monkeypatch):
    WIN.open_run("exam", 5); mine = dict(WIN._RUN)
    WIN._RUN.clear()                                                                               # another machine: its own memory, the same Sheet
    with pytest.raises(WIN.Shut, match="second start"): WIN.open_run("topics", 5)
    credit["now"] = NOW + dt.timedelta(minutes=WIN.LEASE_MIN + 1); WIN.open_run("topics", 5)        # the first was cut off and has said nothing since
    WIN.close_run(); assert core.S("WIN_LEASE") == ""; WIN._RUN.update(mine)

def test_the_stop_ends_a_run_before_it_is_passed(credit, monkeypatch):
    WIN.open_run("exam", 1.0); ep = WIN.eid("x"); n = 0
    monkeypatch.setattr(M, "simulate_claude", lambda *a, **k: core.cost("claude", "anthropic", 1, 0.05, ep, basis="list"))
    with pytest.raises(M.LaneClosed, match="this run's stop"):
        while True: _ask(ep); n += 1
    assert 5 <= n <= 20 and WIN._RUN["spent"] <= 1.0, (n, WIN._RUN["spent"])                        # room was kept for the calls under way
    with pytest.raises(M.LaneClosed): _ask(ep)                                                      # and it stays shut

def test_no_call_of_this_work_outside_a_run_and_no_other_model_family(credit):
    with pytest.raises(M.LaneClosed, match="no run is open"): _ask(WIN.eid("x"))
    WIN.open_run("exam", 5); ep = WIN.eid("x")
    assert all(p == "c" for role in ("win_duel", "win_topics", "short_writer", "jury", "jury_flash") for p, _ in M.chain_for(role, ep))
    WIN.close_run(); credit["set"]("WIN_GOOGLE_INR_MOST", "50"); WIN.open_run("exam", 5)
    assert any(p == "g" for p, _ in M.chain_for("jury_flash", ep)); core.cost("jury", "google", 1, 51 / 117, ep, basis="list")
    assert all(p == "c" for p, _ in M.chain_for("jury_flash", ep))                                  # Google's own stop

def test_never_his_cash_and_shown_on_the_credits_line(credit):
    own = G.own_spend_inr(); cap = G.cap_inr(); _paid(WIN.prefix() + "20261223-scripts-S1", 60)
    assert G.own_spend_inr() == pytest.approx(own) and G.cap_inr() == cap                           # Rs 7,020 of credit: not a rupee of his month, and no cap raised
    st = FIN.line_state(); assert "win" in json.dumps(st) and any("60" in str(x) or "7020" in str(x) for x in (json.dumps(st),)), st

def test_the_providers_limit_ends_the_run_cleanly_with_no_card(credit, monkeypatch, capsys):
    monkeypatch.setattr(M, "FAKE", False); calls = []
    def claude(*a, **k): calls.append(1); raise RuntimeError('HTTP 400: {"error":{"message":"You have reached your specified API usage limits. You will regain access on 2027-01-01."}}')
    monkeypatch.setattr(M, "_claude", claude); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setitem(WP.RUNS, "exam", lambda h: M.ask("win_duel", "s", "p", episode=WIN.eid("x")))
    n = len(core.store().rows("Owner_Actions")); assert WIN.run("exam", 5) == 0
    out = capsys.readouterr().out; assert "spend limit is reached" in out and len(calls) == 1 and len(core.store().rows("Owner_Actions")) == n, out
    assert WIN.open_run("exam", 5)                                                                  # the next start goes on

def test_a_run_sends_him_nothing_and_prints_no_private_word(credit, monkeypatch, capsys):
    from whatifs import notify as NT
    def part(h):
        core.log("What if your secret premise leaked?"); NT.send("pipeline_stop", "What if your secret premise leaked?", tier="now", urgent=True); NT.mail("alarm", "secret premise", "secret premise"); return ["done"]
    monkeypatch.setitem(WP.RUNS, "exam", part); n = len(core.store().rows("Owner_Actions")); WIN.run("exam", 5)
    out = capsys.readouterr(); assert "secret premise" not in out.out + out.err and len(core.store().rows("Owner_Actions")) == n
    core.log("heard again"); assert "heard again" in capsys.readouterr().out                         # only while a run is open

def test_the_workflow_gives_the_run_no_key_that_buys_or_sends():
    import yaml
    d = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".github", "workflows", "research.yml"), encoding="utf-8")); j = d["jobs"]["win"]
    keys = set(j["env"]) | {k for s in j["steps"] for k in s.get("env") or {}}
    assert not [k for k in keys if re.search(r"FAL|ELEVEN|META|PEXELS|WA_|OWNER|GH_|CF_|YT", k)], keys
    assert "kind" in j["if"] and d["jobs"]["run"]["if"] == "inputs.kind == '' || inputs.kind == 'research'" and "${{" not in "".join(s.get("run", "") for s in j["steps"])

# ================================================================== 1. THE PICKER'S EXAM
@pytest.fixture
def known():
    was = FK.WIN_KNOWS[0]
    def put(x): FK.WIN_KNOWS[0] = x
    yield put
    FK.WIN_KNOWS[0] = was

def test_the_pairs_are_what_the_brief_asks(credit):
    WIN.open_run("exam", 25); ps = WP.build_pairs()
    assert len(ps) == 300 and len({p["ch"] for p in ps}) >= 40 and all(p["hv"] >= 5 * p["ov"] for p in ps)
    assert len({v for p in ps for v in (p["h"], p["o"])}) == 600, "every video stands in one pair only"
    ch = [{p["ch"] for p in ps if p["half"] == h} for h in (0, 1)]; n = [sum(1 for p in ps if p["half"] == h) for h in (0, 1)]
    assert not ch[0] & ch[1] and abs(n[0] - n[1]) <= WP.EACH, (n, "a channel stands on one half only")
    kept = json.dumps(core.store().rows("Win_Rows")); assert "What if" not in kept and "lake" not in kept and "ytimg" not in kept      # ids and public counts, no title, no address
    assert WP.build_pairs() == ps                                                                  # the next run meets the same pairs

def test_a_channel_with_too_little_is_left_out_and_too_few_pairs_ask_nothing(credit, monkeypatch):
    now = NOW; v = lambda i, views, d: {"id": i, "views": views, "date": now - dt.timedelta(days=d)}
    base = [v(f"n{i}", 1000 + i, 30 + i) for i in range(8)]
    assert WP.pairs_of(base[:5]) == [] and WP.pairs_of(base) == [] and WP.pairs_of(base + [v("h", 4990, 30)]) == []           # four times is no hit, nor is a hit of 4,990 views
    assert [(h["id"], o["id"]) for h, o in WP.pairs_of(base + [v("h", 90000, 33)])] == [("h", "n3")] and WP.pairs_of(base + [v("h", 90000, 300)]) == []      # the nearest in age, never one of another year
    monkeypatch.setattr(WP, "_channels", lambda: [f"UCwin{i:03d}" for i in range(39)]); WIN.open_run("exam", 25)
    with pytest.raises(WIN.Shut, match="nothing was asked"): WP.build_pairs()
    assert not WIN.rows("pair")

def test_the_exam_runs_whole_and_measures_the_other_half_once(credit, known, monkeypatch, capsys):
    known(0.6); asked = []; real = FK._fake_win
    FK._fake_win = lambda k, p: (asked.append((k, p)), real(k, p))[1]
    try: assert WIN.run("exam", 25) == 0
    finally: FK._fake_win = real
    v = WP.verdict(); out = capsys.readouterr().out
    assert v["pairs"] == 300 and v["channels"] >= 40 and set(v["tried"]) == set(WP.QUESTIONS) and v["thumb"]["n"] == v["words"]["n"] == 150 and v["may"] == {"thumb": True, "words": True}, v
    assert WP.chooser() == v["q"] and "MAY CHOOSE" in out and "What if your bed" not in out and "win0" not in out
    duels = [p for k, p in asked if k == "win_duel"]; assert len(duels) == 4 * 150 * 2 + 150 * 2 * 2 and not re.search(r"view\w* ?: ?\d|90[0-9]{3}|\b90\d\d\b", " ".join(duels)), "the judge never sees a count"
    monkeypatch.setattr(FK, "_fake_win", lambda k, p: pytest.fail("the other half is asked once and never again")); WIN.run("exam", 25)
    assert "measured only once" in capsys.readouterr().out and WP.verdict() == v

def test_a_judge_that_knows_nothing_may_not_choose(credit, known, capsys):
    known(0.0); WIN.run("exam", 25); v = WP.verdict()
    assert v["may"] == {"thumb": False, "words": False} and WP.chooser() == "" and "may NOT choose: it only refuses" in capsys.readouterr().out, v

def test_the_bar_is_sixty_of_a_hundred_and_clear_of_chance():
    a = lambda both, split, wrong: {str(i): x for i, x in enumerate([2] * both + [1] * split + [0] * wrong)}
    assert WP.passed(WP.score(a(90, 20, 40))) and not WP.passed(WP.score(a(84, 6, 60)))               # 58 of 100: refused, whatever chance says
    assert WP.score(a(70, 50, 30))["right"] == round(95 / 150, 4) and not WP.passed(WP.score(a(20, 5, 5)))      # 75 of 100 of thirty pairs is no exam of 150
    sure = {"n": 150, "p": 0.0}; assert not WP.passed(dict(sure, right=0.5999)) and WP.passed(dict(sure, right=0.60)) and not WP.passed({"n": 150, "right": 0.7, "p": 0.02})      # each half of the bar alone
    s = WP.score(a(75, 0, 75)); assert s["right"] == 0.5 and 0.4 < s["p"] < 0.6

def test_half_of_the_exams_money_stays_for_its_one_measurement(credit, known, capsys):
    known(0.9); _paid(WIN.prefix() + "20261222-exam-a", 13); assert WIN.run("exam", 25) == 0      # past half of the part: the first question alone is tried, and it is measured
    v = WP.verdict(); assert list(v["tried"]) == ["views"] and v["thumb"]["n"] == 150 and v["words"]["n"] == 150, v

def test_a_cut_exam_goes_on_where_it_stopped(credit, known, monkeypatch, capsys):
    known(0.6); n = [0]; real = FK._fake_win
    def reply(k, p):
        n[0] += 1
        if n[0] == 200: WIN._RUN["stop"] = "this run's stop of USD 1.00 is reached"
        return real(k, p)
    monkeypatch.setattr(FK, "_fake_win", reply); assert WIN.run("exam", 25) == 0 and WP.verdict() == {}
    assert "goes on from it" in capsys.readouterr().out; first = n[0]; assert WIN.run("exam", 25) == 0 and WP.verdict()["pairs"] == 300
    whole = 4 * 300 + 300 + 600; assert whole <= n[0] <= whole + 2 * WIN.WORKERS + 2, (first, n[0], "an answer that was kept is not paid for twice")

def test_the_address_of_the_picture_goes_to_claude_and_its_bytes_only_when_that_is_refused(credit, monkeypatch):
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_BY_BYTES", [False]); monkeypatch.setattr(M.time, "sleep", lambda s: None); seen = []
    def claude(r, system, prompt, mt, *a, **k):
        seen.append([b["source"]["type"] for b in k["content"] if b["type"] == "image"])
        if seen[-1][0] == "url": raise RuntimeError("HTTP 400: Unable to download the image url (robots.txt)")
        return '{"pick": "A"}'
    class R:
        content = b"jpg"
        def raise_for_status(self): pass
    monkeypatch.setattr(M, "_claude", claude); monkeypatch.setattr(M.requests, "get", lambda u, **k: R()); WIN.open_run("exam", 5)
    assert M.ask_pictures("win_duel", "s", "p", [("A", "https://i.ytimg.com/vi/a/hqdefault.jpg"), ("B", "https://i.ytimg.com/vi/b/hqdefault.jpg")], episode=WIN.eid("x")) == {"pick": "A"}
    assert seen == [["url", "url"], ["base64", "base64"]]

def test_the_titles_of_others_are_never_kept_and_the_ids_leave_with_the_purge(credit):
    from whatifs import smallwatch as SW
    WIN.open_run("exam", 25); WP.build_pairs(); WIN.put("shown", "win000v00", "", {"s": "a man"}); WIN.put("script", "S-1", "READY", {"script": {}}, premise="mine")
    assert SW._win_row({"part": "pair"})["body"] == "{}" and SW._win_row({"part": "shown"})["id"] == "" and SW._win_row({"part": "script"}) == {}
    assert any(t[0] == "Win_Rows" for t in SW.PURGE)

# ================================================================== 2. TOPICS
def _exam_says(may, q="views"): WIN.put("exam", q, "DONE", {"q": q, "tried": {}, "thumb": {"right": .7, "p": 0, "n": 150, "both": 0, "split": 0, "wrong": 0}, "words": {"right": .7 if may else .5, "p": 0, "n": 150, "both": 0, "split": 0, "wrong": 0}, "may": {"thumb": True, "words": may}})

def _bench60(): return [b for b in PRM.bench_rows(mark_stale=False) if WIN.rank(b)]

def test_the_topics_run_whole_and_the_bench_holds_sixty_in_the_order_of_the_duels(credit, capsys):
    _exam_says(True); core.store().append("Premise_Bench", [dict(PRM._bench_row({"premise": "What if an old idea waited?", "headline": "An old idea", "family": "", "ptype": "", "combined": 9.9}, "judge"))])
    assert WIN.run("topics", 30) == 0; out = capsys.readouterr().out; n = WIN.body(WIN.rows("topics", "DONE")[0])
    assert n["candidates"] >= 300 and n["bench"] == 60 and n["by"] == "views", (n, out)
    rows = PRM.bench_rows(mark_stale=False); assert [WIN.rank(b) for b in rows[:61]] == list(range(1, 61)) + [None] and rows[60]["premise"].startswith("What if an old idea"), "the strongest first, the rest behind them"
    assert all("support.google.com" in WIN.prep(b)["facts"] and "made-up-study" not in WIN.prep(b)["facts"] for b in rows[:60]), "only a source the search itself returned"
    ps = [b["premise"] for b in rows]; assert len({p.lower() for p in ps}) == len(ps) and not re.search(r"What if your \w+ \w+ beside", out)
    assert WIN.run("topics", 30) == 0 and "already" in capsys.readouterr().out and len(_bench60()) == 60

def test_without_the_exams_leave_the_duels_choose_nothing(credit, monkeypatch, capsys):
    _exam_says(False); monkeypatch.setattr(WP, "duel", lambda *a, **k: pytest.fail("no duel may be asked")); WIN.run("topics", 30)
    b = _bench60(); sc = [float(x["combined"]) for x in b]; assert len(b) == 60 and sc == sorted(sc, reverse=True) and "did not allow" in capsys.readouterr().out      # the blind premise judge's order; a named fault still refuses
    assert WIN.body(WIN.rows("topic_faults")[0])

def test_an_undated_topic_keeps_180_days_a_dated_one_45(credit):
    row = lambda i, d, prep: dict(PRM._bench_row({"premise": f"What if number {i} came?", "headline": "h", "family": "", "ptype": "", "combined": 8}, "x"), added=core.iso(NOW - dt.timedelta(days=d)), prep=json.dumps(prep) if prep else "")
    core.store().append("Premise_Bench", [row(1, 100, {"rank": 2, "undated": True}), row(2, 100, {"rank": 1, "undated": False}), row(3, 100, None), row(4, 182, {"rank": 3, "undated": True}), row(5, 44, None)])
    assert [b["premise"][15:16] for b in PRM.bench_rows(mark_stale=False)] == ["1", "5"]

def test_a_cut_topics_run_goes_on_and_pays_no_batch_twice(credit, monkeypatch, capsys):
    _exam_says(True); n = {"win_topics": 0, "win_facts": 0}; real = FK._fake_win; cut = [150]
    def reply(k, p):
        n[k] = n.get(k, 0) + 1; cut[0] -= 1
        if cut[0] == 0: WIN._RUN["stop"] = "this run's stop of USD 1.00 is reached"
        return real(k, p)
    monkeypatch.setattr(FK, "_fake_win", reply); WIN.run("topics", 30); assert not _bench60() and "goes on from it" in capsys.readouterr().out
    a = dict(n); WIN.run("topics", 30); assert len(_bench60()) == 60 and n["win_topics"] == a["win_topics"] and n["win_facts"] <= WP.SOURCED + WIN.WORKERS, (a, n)

# ================================================================== 3. OPENINGS
def _topics(n, facts="A house weighs about 50 tonnes (https://support.google.com/x)"):
    from whatifs.fakes import _WIN_THINGS as T
    core.store().append("Premise_Bench", [dict(PRM._bench_row({"premise": f"What if your {T[i]} ate the {T[(i + 12) % 40]}?", "headline": f"Your {T[i]} ate", "family": "F08_rules", "ptype": "collective", "combined": 9}, "win"), prep=json.dumps({"rank": i + 1, "undated": True, "facts": facts})) for i in range(n)])

def test_the_openings_run_whole_each_topic_one_and_every_weak_one_is_refused_by_name(credit, known, capsys):
    known(0.6); WIN.run("exam", 25); assert WP.chooser(); _topics(34); assert WIN.run("openings", 45) == 0; rows = WIN.rows("opening"); out = capsys.readouterr().out
    assert len(rows) == WIN.SHORTS_TO_GO == 32 and all(r["state"] == "READY" for r in rows) and [int(r["rank"]) for r in rows] == list(range(1, 33)), out
    for r in rows:
        d = WIN.body(r); assert not WP.opening_faults(d, r["premise"]) and len(d["pictures"]) == 5 and d["beat"][1] == WP.HITS_BESIDE and d["by"] and d["facts"]
        assert d["refused"] >= 1 and all(isinstance(x, str) and x for x in d["why"].values()), "a greeting among the twenty is refused, by its name"
    assert "beside real hits" in out and not any(WIN.body(r)["first_sentence"] in out for r in rows)
    WIN.run("openings", 45); assert "32 openings are made" in capsys.readouterr().out and len(WIN.rows("opening")) == 32

def test_an_opening_is_refused_for_what_code_can_name():
    ok = json.loads(FK._fake_win_openings("PREMISE: What if your mirror ate the sofa?"))["openings"][0]; p = "What if your mirror ate the sofa?"
    assert WP.opening_faults(ok, p) == []
    for change, word in (({"pictures": ok["pictures"][:4]}, "five pictures"), ({"pictures": [ok["pictures"][0]] * 5}, "same"), ({"first_sentence": "Good morning, this is a Short about your house."}, ""), ({"title": "Your house"}, "What if"), ({"first_picture": "x" * 900}, "room")):
        f = WP.opening_faults(dict(ok, **change), p); assert f and word in " ".join(f), (change, f)

def test_when_every_opening_is_refused_the_topic_goes_on_without_one(credit, monkeypatch, capsys):
    _exam_says(True); _topics(1); monkeypatch.setattr(WP, "opening_faults", lambda o, p: ["dull"]); WIN.run("openings", 45)
    assert WIN.rows("opening")[0]["state"] == "NONE" and "1 topics where every one was refused" in capsys.readouterr().out
    t = {"premise": _bench60()[0]["premise"], "origin": "bench"}; got = WIN.dress(t, "D"); assert "prep" not in got and got["facts"], "the live writer opens it himself, with the facts"

# ================================================================== 4. SCRIPTS AND FOLLOW-UPS
def _ready(n=2):
    """n topics on the bench with their openings and scripts, made by the runs themselves."""
    _exam_says(True); _topics(n); WIN.run("openings", 45); WIN.run("scripts", 45, half=1)

def test_the_scripts_run_whole_eight_written_a_blind_jury_one_fix_and_two_follow_ups(credit, monkeypatch, capsys):
    from whatifs import room2 as R2
    asked = []; real = FK.fake_reply; judges = []; jr = R2.jury
    monkeypatch.setattr(FK, "fake_reply", lambda k, p: (asked.append(k), real(k, p))[1])
    monkeypatch.setattr(R2, "jury", lambda *a, **k: (judges.append(len(WIN.judges(R2.JURY, a[3]))), jr(*a, **k))[1])
    _ready(2); out = capsys.readouterr().out; sc = WIN.rows("script"); fo = WIN.rows("follow")
    assert len(sc) == 2 and len(fo) == 4 and all(r["state"] == "READY" for r in sc + fo), out
    assert asked.count("short_script") == 2 * 8 + 4 * 3 and asked.count("short_fix") <= 6 and set(judges) == {1}, "eight and three written, at most one fix each, one judge while Google's stop is 0"
    for r in sc: assert not SH.valid(WIN.body(r)["script"], "D") and WIN.body(r)["script"]["title"] == WIN.body(next(o for o in WIN.rows("opening") if o["premise"] == r["premise"]))["title"]
    par = {WIN._low(r["premise"]) for r in sc}; assert all(WIN._low(WIN.body(f)["parent"]) in par and WIN._low(f["premise"]) not in par for f in fo) and len({f["premise"] for f in fo}) == 4
    rep = WIN.body(WIN.rows("script_report")[-1]); assert rep["written"] == 28 and "at the first try" in out and "second model family" in out and not any(WIN.body(r)["script"]["beats"][2]["line"] in out for r in sc)
    n = asked.count("short_script"); WIN.run("scripts", 45, half=1); assert asked.count("short_script") == n and "is made" in capsys.readouterr().out
    assert not [r for r in core.store().rows("Specials")] and not core.store().rows("Contests"), "nothing of it is a Short, or a contest the learning core would read"

def test_the_two_halves_share_the_shorts(credit, monkeypatch):
    _topics(32); seen = []; monkeypatch.setattr(WP, "_write_one", lambda t, tag, h: (seen.append(tag), {"title": "t", "beats": [{"line": f"line {tag}", "picture": "p"}]})[1])
    WIN.run("scripts", 45, half=1); a = [int(x[1:]) for x in seen if x[0] == "S"]; seen.clear(); WIN.run("scripts", 45, half="2"); b = [int(x[1:]) for x in seen if x[0] == "S"]
    assert a == list(range(1, 17)) and b == list(range(17, 33))

def test_the_report_of_the_first_try():
    r = WP.first_try([[], ["THE HOOK"], ["THE HOOK", "PLAIN WORDS"], []]); assert r["written"] == 4 and r["clean"] == 2 and r["by_check"] == {"THE HOOK": 50.0, "PLAIN WORDS": 75.0} and r["ten"][0] == ("THE HOOK", 2)
    assert WP.first_try([])["written"] == 0 and "50 of 100" in WP._tried(r)
