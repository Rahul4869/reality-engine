"""THE SEED (12 Dec 2026): 30 measured-pattern Short topics on the premise bench, once, as priors through every gate (whatifs/seedbook.py)."""
import copy, datetime as dt, json
import pytest
from whatifs import core, seedbook as SEED, premise as PR, shorts2 as SH, models as MDL, fakes as FK
from whatifs.core import store

UTC = dt.timezone.utc


@pytest.fixture(autouse=True)
def _on(setting):
    setting("SEED_ON", "TRUE")
    from whatifs.data import BANNED
    store().append("Banned", [{"phrase": p, "reason": r} for p, r in BANNED])          # as Setup lays it on every Sheet (manage.setup)


def _bench():
    return {r["bench_id"]: r for r in store().rows("Premise_Bench")}


def _seeds(status=None):
    return [r for r in store().rows("Premise_Bench") if r.get("src") == "seed" and (status is None or r.get("status") == status)]


def _own(n, combined="8.9"):
    store().append("Premise_Bench", [{"bench_id": f"OWN{i}", "added": core.iso(), "status": "READY", "premise": f"What if the {w} of your town went missing",
                                      "headline": "What if your town lost this?", "family": "F06_nature", "ptype": "collective", "combined": combined, "src": "original"}
                                     for i, w in enumerate(["rivers", "bridges", "clocks", "roofs", "hills", "trees", "lamps", "roads", "walls", "doors", "bells", "wells"][:n])])


# ------------------------------------------------------------------ S1: loaded once, rows only added, never changed
def test_the_seed_loads_once_and_a_second_run_adds_nothing():
    """Loaded ONCE (cell SEED_DONE): every topic that passes the gates is added as a WAITING row (src seed, bench_id SD<rank>); a second run adds nothing.
    Topic 6 ('Earth stops spinning') meets the bench's own Banned phrase and is refused, named in the done-cell."""
    res = SEED.load()
    assert len(res["added"]) == 29 and len(res["refused"]) == 1 and res["refused"][0].startswith("SD06 a banned phrase ('earth stop"), res
    rows = _seeds(); assert len(rows) == 29 and all(r["status"] == SEED.WAIT for r in rows) and "SD06" not in _bench()
    assert all(r["bench_id"] == f"SD{int(r['note'].split()[2]):02d}" and r["source"].startswith("seed-") for r in rows)
    done = core.S("SEED_DONE"); assert "added 29, refused 1" in done and "SD06" in done, done
    assert SEED.load() is None and len(_seeds()) == 29                                                     # twice = once


def test_a_load_cut_off_half_way_finishes_on_the_next_run_without_a_second_row(monkeypatch):
    """A Sheet error in the middle: the done-cell is written only after the rows went in, so the next run loads again - and a seed already on the
    bench is skipped by its bench_id, so no row is doubled. The daily step never raises."""
    real = store().append
    def boom(tab, rows):
        if tab == "Premise_Bench": raise RuntimeError("Sheets API 503")
        return real(tab, rows)
    monkeypatch.setattr(store(), "append", boom)
    assert SEED.daily().get("load") is None and core.S("SEED_DONE") == "" and _seeds() == []                     # failed: nothing written, nothing marked done
    monkeypatch.setattr(store(), "append", real)
    first = [t for t in SEED.topics() if t["rank"] <= 10 and t["rank"] != 6]
    real("Premise_Bench", [SEED._row(t, core.now_utc()) for t in first])                                  # ... or the first ten went in before it failed
    res = SEED.load()
    ids = [r["bench_id"] for r in _seeds()]
    assert len(res["added"]) == 20 and len(ids) == len(set(ids)) == 29 and core.S("SEED_DONE"), (res, ids)


def test_rows_of_his_sheet_are_never_changed():
    """Rows are ADDED, never changed or overwritten: his bench rows (ready, used, a viewer's question waiting as CANDIDATE) are the same after the load
    and the judging, and the viewer's question is still a viewer's question (the seed never waits as CANDIDATE, which the refill takes as a comment)."""
    _own(2)
    store().append("Premise_Bench", [{"bench_id": "U1", "status": "USED", "premise": "What if snow were hot", "src": "original", "episode_id": "EP1"},
                                     {"bench_id": "C1", "status": "CANDIDATE", "premise": "What if cats could read", "src": "comment", "headline": "What if cats could read?"}])
    before = copy.deepcopy(_bench())
    SEED.daily()
    after = _bench()
    assert all(after[k] == v for k, v in before.items()), [k for k, v in before.items() if after[k] != v]
    assert len(_seeds("READY")) == 29 and after["C1"]["status"] == "CANDIDATE"


def test_a_seed_too_like_a_past_topic_is_refused():
    """The bench's likeness rule (premise.similar) against every topic the channel has - long videos, Shorts, the bench: a seed too like one is refused."""
    store().append("Episodes", [{"episode_id": "EP7", "premise": "A teaspoon of neutron star lands on your kitchen table tonight", "title": ""}])
    store().append("Specials", [{"id": "SH3", "kind": "short", "premise": "Your first day on Venus, hour by hour"}])
    res = SEED.load()
    why = {x.split()[0]: x for x in res["refused"]}
    assert set(why) == {"SD02", "SD06", "SD17"} and "too like a past topic" in why["SD02"] and "too like a past topic" in why["SD17"], res["refused"]
    assert not any(r["bench_id"] in ("SD02", "SD17") for r in _seeds())


def test_nothing_ranked_31_to_40_can_load():
    """Only the review's Top 30: a rank above 30, a risk mark, a rank given twice or no format is refused by topics() whatever the file says."""
    shipped = SEED._doc()["topics"]
    assert sorted(t["rank"] for t in shipped) == list(range(1, 31)) and not any(t.get("risk") for t in shipped)
    bad = {"topics": [dict(shipped[0], rank=r) for r in range(31, 41)] + [dict(shipped[1], risk="RISK"), dict(shipped[2], rank=0), dict(shipped[3], format="")]}
    assert SEED.topics(bad) == [] and SEED.load(doc=bad) == {"added": [], "refused": []} and _seeds() == []
    mix = {"topics": shipped[:2] + [dict(shipped[5], rank=31)]}
    assert [t["rank"] for t in SEED.topics(mix)] == [1, 2]


# ------------------------------------------------------------------ the bench's own judges, the money door, the cost line
def test_the_seeds_are_judged_by_the_benchs_two_blind_judges_under_their_own_cost_name(monkeypatch):
    """The bench's two blind judges (premise.score) judge the waiting seeds in ONE pass; every ask runs under the Cost_Log role 'seed_judge:<role>'
    and the episode 'SEED', so the month's read-out shows that one-time cost on its own line. Below the bar -> JUDGED, never READY."""
    SEED.load(); seen = []
    real = PR.score
    def spy(cands, recent, episode=None, **kw):
        seen.append((len(cands), episode, MDL._cost_role("premise_judge"), MDL._cost_role("flash")))
        out = real(cands, recent, episode, **kw)
        for c in cands:
            if c["premise"].startswith("A black hole"): c["combined"] = 6.0          # one below the bar
        return out
    monkeypatch.setattr(PR, "score", spy)
    res = SEED.judge()
    assert seen == [(29, "SEED", "seed_judge:premise_judge", "seed_judge:flash")], seen
    assert MDL._cost_role("premise_judge") == "premise_judge"                                               # the label ends with the block
    assert len(res["ready"]) == 28 and res["judged"] == ["SD10"] and _bench()["SD10"]["status"] == "JUDGED", res
    assert all(r["combined"] and r["claude_score"] and r["gemini_score"] for r in _seeds("READY"))
    assert {r["source"] for r in store().rows("Premise_Scores") if r["episode_id"] == "SEED"} == {"seed"}
    assert SEED.judge() is None and len(seen) == 1                                                          # judged once: nothing waits, nothing is asked again


def test_a_closed_money_door_leaves_the_seeds_waiting_and_holds_nothing_else(monkeypatch):
    """The judging waits behind the bench refill's own money door: when the month's room does not cover the next video plus the refill, the seeds wait
    (WAITING, never a candidate of the Shorts) and nothing else is held - the Shorts still pick from the pipeline's own bench. The door opens: judged."""
    from whatifs import governor as G
    _own(3); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0)
    asked = []; monkeypatch.setattr(PR, "score", lambda *a, **k: asked.append(1))
    res = SEED.daily()
    assert res["judge"] == {"waiting": 29, "door": "closed"} and asked == [] and len(_seeds(SEED.WAIT)) == 29 and core.S("SEED_DONE")
    assert SH.pick_topic(None, None, "A")["bench_id"].startswith("OWN")
    monkeypatch.undo()
    assert len(SEED.daily()["judge"]["ready"]) == 29 and _seeds(SEED.WAIT) == []


def test_a_judge_that_did_not_answer_keeps_the_seed_waiting_then_lets_it_go(monkeypatch):
    """Both judges or none: a seed only one judge answered waits for the next run, at most TRIES runs; then it leaves the waiting list as JUDGED."""
    SEED.load()
    def one(cands, recent, episode=None, **kw):
        for c in cands: c.update(combined=9.0, judges="claude", claude=9.0, gemini="")
    monkeypatch.setattr(PR, "score", one)
    for n in range(1, SEED.TRIES):
        assert len(SEED.judge()["waiting"]) == 29 and all(f"judge tries {n}" in r["note"] for r in _seeds(SEED.WAIT))
    assert len(SEED.judge()["judged"]) == 29 and _seeds("READY") == [] and _seeds(SEED.WAIT) == []


# ------------------------------------------------------------------ desk condition 1: the seed never stalls the bench's own refill
def test_with_30_seeds_ready_the_refill_still_judges_its_usual_number_of_own_premises():
    """No feature bites another: seed rows never count toward the refill's fill target (nor the explore round's), so with every seed READY the next
    refill makes and judges exactly what it makes on a bench with no seed - the pipeline's own premises keep arriving and competing from day one."""
    n0 = PR.refill_bench(); judged0 = len([r for r in store().rows("Premise_Scores") if r["source"] == "bench"])
    assert n0 > 0 and judged0 >= n0
    store().replace("Premise_Bench", []); store().replace("Premise_Scores", [])
    store().append("Premise_Bench", [dict(SEED._row(t, core.now_utc()), status="READY", combined="8.4") for t in SEED.topics()])
    assert len(PR.bench_rows()) == 30 and PR.own_rows(PR.bench_rows()) == []
    n1 = PR.refill_bench(); judged1 = len([r for r in store().rows("Premise_Scores") if r["source"] == "bench"])
    assert (n1, judged1) == (n0, judged0), ((n0, judged0), (n1, judged1))
    assert len(_seeds("READY")) == 30                                                                      # and no seed was displaced


def test_the_long_videos_room_never_draws_a_seed():
    """A seed is a Short's topic: the long video's scout (premise.bench_pitches) reads the pipeline's own READY rows only."""
    _own(2)
    store().append("Premise_Bench", [dict(SEED._row(t, core.now_utc()), status="READY", combined="9.9") for t in SEED.topics()[:3]])
    got = PR.bench_pitches([], [], [], lambda f: True)
    assert [p["bench_id"] for p in got] == ["OWN0", "OWN1"], got


# ------------------------------------------------------------------ the prior: rank, occasion, our own results overrule
def test_a_seed_competes_with_its_rank_as_a_prior_until_our_own_shorts_have_results(setting):
    """The bench's order adds SEED_PRIOR_MAX x (31 - rank) / 30 to a READY seed's judged score; after BREAKOUT_MIN_HISTORY of our own Shorts have a
    48-hour reading the prior is 0 and the judges' scores alone order the bench."""
    setting("OCCASION_AHEAD_DAYS", "0")
    _own(1, combined="8.9")
    store().append("Premise_Bench", [dict(SEED._row(t, core.now_utc()), status="READY", combined=c) for t, c in zip(SEED.topics()[:3], ("8.0", "8.6", "8.2"))])
    pr = SEED.priors(PR.bench_rows())
    assert pr == {"SD01": 1.0, "SD02": pytest.approx(0.9667, abs=1e-4), "SD03": pytest.approx(0.9333, abs=1e-4)}, pr
    assert [r["bench_id"] for r in PR.bench_rows()] == ["SD02", "SD03", "SD01", "OWN0"]                     # 9.57, 9.13, 9.0, 8.9
    store().append("Ladder", [{"id": k, "premise": "x", "state": "READ"} for k in ("SH1", "SH2", "SH3")])
    store().append("Monitor48", [{"yt_id": f"y{k}", "video_key": k, "kind": "short", "v24": "1000", "v48": v} for k, v in (("SH1", "1200"), ("SH2", "900"), ("SH3", ""))])      # G3: results = Shorts YouTube has tested (900 views and more)
    assert SEED.priors(PR.bench_rows()) != {}                                                              # two readings: not yet
    store().update("Monitor48", "yt_id", "ySH3", {"v48": "899"}); assert SEED.priors(PR.bench_rows()) != {}      # an untested one is no result
    store().update("Monitor48", "yt_id", "ySH3", {"v48": "3000"})
    assert SEED.own_results() and SEED.priors(PR.bench_rows()) == {}
    assert [r["bench_id"] for r in PR.bench_rows()] == ["OWN0", "SD02", "SD03", "SD01"]                     # our own results overrule
    setting("SEED_PRIOR_MAX", "0"); store().replace("Monitor48", []); assert SEED.priors(PR.bench_rows()) == {}


def test_an_occasion_times_a_seed_only_where_the_calendar_confirms_it(setting):
    """A seed's occasion is UNCHECKED: it times the topic (the largest prior) only when the pipeline's own calendar (occasions.OCCASIONS) knows it and
    it falls in the next OCCASION_AHEAD_DAYS days; one the calendar does not know times nothing; once it has passed the seed keeps its rank's place."""
    setting("OCCASION_AHEAD_DAYS", "10")
    by = {t["rank"]: t for t in SEED.topics()}
    d15, d23, d10 = (dt.datetime(2026, 12, d, 12, tzinfo=UTC) for d in (15, 23, 10))
    assert SEED.timed(by[1], d15)[0] == dt.date(2026, 12, 21) and by[1]["occasion"]["key"] == "solstice_dec"
    assert SEED.timed(by[3], d10) is None and by[3]["occasion"]["key"] == "geminids"                        # the meteor shower is not in our calendar
    assert SEED.timed(by[1], d23) is None and SEED.timed(by[2], d15) is None
    rows = [dict(SEED._row(t, d15), status="READY") for t in (by[1], by[7])]
    assert SEED.priors(rows, d15) == {"SD01": pytest.approx(31 / 30, abs=1e-3), "SD07": pytest.approx(24 / 30, abs=1e-3)}
    assert SEED.priors(rows, d23) == {"SD01": 1.0, "SD07": pytest.approx(31 / 30, abs=1e-3)}       # the solstice passed: its place by rank stays; New Year is 9 days ahead
    assert SEED.priors(rows, dt.datetime(2027, 1, 2, tzinfo=UTC)) == {"SD01": 1.0, "SD07": pytest.approx(24 / 30, abs=1e-3)}


# ------------------------------------------------------------------ the Shorts' pick: our winner first; used = used; Day 1 starts a series
def test_our_winners_follow_up_outranks_a_seed():
    """Our own winner's follow-up still comes first: an open order of the ladder is the next Short's topic whatever the seed's prior."""
    SEED.daily()
    now = core.now_utc()
    store().append("Specials", [{"ts": core.iso(now - dt.timedelta(days=2)), "id": "SHW1", "kind": "short", "status": "POSTED", "format": "A", "made": core.iso(now - dt.timedelta(days=2)),
                                 "premise": "What if the Moon fell into the sea", "file": "drive:fw1"}])
    store().append("Breakout_Queue", [{"ts": core.iso(now), "video_key": "SHW1", "status": "ORDERED", "plan": ""}])
    q = SH.order_due(now); t = SH.pick_topic(q, now, "A")
    assert t["origin"] == "breakout" and t["follow_of"] == "SHW1", t                                         # C5 (22 Dec, BY DESIGN): the order still comes first; its new subject is
    row = next(b for b in store().rows("Premise_Bench") if b["premise"] == t["premise"])                    # a judged row of the bench - a seed the judges scored may be it
    assert t["new_subject"] and t["bench_id"] == row["bench_id"] and float(row["combined"]) > 0, (t, row)
    assert SH.pick_topic(None, now, "A")["bench_id"] == "SD01"                                              # no order: the rank-1 seed leads the bench


def test_a_used_seed_is_marked_used_and_a_day_one_seed_starts_a_series_whose_day_two_follows_the_existing_rule(monkeypatch):
    """A B seed fits B by its family and starts a series on Day 1 (with the seed's hints for the writers); made, it is USED and never comes back;
    the next B Short is its Day 2 by the existing rule (shorts2._series), with no seed hints."""
    SEED.daily()
    t = SH.pick_topic(None, None, "B")
    assert t["bench_id"] == "SD04" and t["premise"] == "Your first day on Mars" and "series" not in t, t
    seen = []
    def many(jobs, workers=4):
        seen.extend(j["prompt"] for j in jobs); return [json.loads(FK.fake_reply("short_script", j["prompt"])) for j in jobs]
    monkeypatch.setattr(MDL, "ask_many", many)
    SH.write(t, "B", "you_pov", "SHM1", SH.history())
    assert "SEED HINTS" in seen[0] and "Day one on Mars. Your oxygen bar starts at 100." in seen[0] and "never fixed text" in seen[0], seen[0][:400]
    assert PR.bench_mark_used("SHM1", t["premise"]) and _bench()["SD04"]["status"] == "USED"
    store().append("Specials", [{"ts": core.iso(), "id": "SHM1", "kind": "short", "format": "B", "status": "POSTED", "made": core.iso(), "premise": t["premise"],
                                 "hook": "you_pov", "yt_id": "yM1", "script": "Day one on Mars.\nTomorrow, the dust storm arrives."}])
    assert "series" not in SH.pick_topic(None, None, "B")      # THIRD PR T5 (C-d): no 48-hour reading yet - Day 2 not earned (both sides: tests/test_company_short.py::test_t5_a_next_day_...)
    store().append("Monitor48", [{"yt_id": "yM1", "video_key": "SHM1", "kind": "short", "v24": "", "v48": str(core.S("SHORTS_WINNER_MIN_VIEWS", float))}])      # THIRD PR T5 (pin moved BY DESIGN): Day 1 at the winner line at 48 hours - Day 2 earned
    t2 = SH.pick_topic(None, None, "B")
    assert (t2["premise"], t2["series"]) == ("Your first day on Mars", 2), t2
    assert SEED.hints(t2) == "" and SH.pick_topic(None, None, "A")["bench_id"] == "SD01"
    seen.clear(); SH.write(t2, "B", "you_pov", "SHM2", SH.history()); assert "SEED HINTS" not in seen[0]


def test_hints_are_ideas_for_a_seed_only_and_an_occasion_only_when_confirmed(setting):
    """The hints: the seed's two first-line ideas, its first-second picture and the counted habits it carries - never for a non-seed topic, a
    winner's follow-up or a viewer's question; the occasion only when the calendar confirms it ahead (never in the title)."""
    setting("OCCASION_AHEAD_DAYS", "10")
    h = SEED.hints({"origin": "bench", "bench_id": "SD01", "premise": "x"}, dt.datetime(2026, 12, 15, tzinfo=UTC))
    assert "ideas only, never fixed text" in h and "the first second could show: your own street at noon" in h and "the viewer is the subject" in h, h
    assert "solstice" in h.lower() and "on Mon 21 Dec" in h, h
    assert "Geminid" not in SEED.hints({"origin": "bench", "bench_id": "SD03"}, dt.datetime(2026, 12, 10, tzinfo=UTC))
    assert "solstice" not in SEED.hints({"origin": "bench", "bench_id": "SD01"}, dt.datetime(2026, 12, 23, tzinfo=UTC)).lower()
    assert SEED.hints({"origin": "bench", "bench_id": "OWN1"}) == SEED.hints({"origin": "breakout", "bench_id": "SD01"}) == SEED.hints({"origin": "viewer", "bench_id": "SD01"}) == ""
    setting("SEED_ON", "FALSE"); assert SEED.hints({"origin": "bench", "bench_id": "SD01"}) == ""


# ------------------------------------------------------------------ S2: the title habits; S3: the length question
def test_the_title_habits_are_founding_knowledge_the_title_and_packaging_writers_read(setting):
    """Thirteen counted habits (part 3 rules 1, 2, 3, 5, 9, 11, 13; part 4 never-dos 1, 2, 4, 5, 6, 7) are Palace founding items for the Shorts Studio
    (D14 write: the Short's title is written there) and Packaging (D5 package), priority 1 (context: our own knowledge comes first and goes last), each
    with its count and the seed's line; they are served in both playbooks and push nothing out."""
    from whatifs.org import palace as P
    setting("CORE_PIN_ON", core.DEFAULTS["CORE_PIN_ON"][0])                                               # the playbook as shipped (the older tests run without the pinned core)
    items, bad = P.seed_items(); assert bad == [] and P.seed_issues() == []
    hab = [i for i in items if i.get("seed_file") == "title_habits.json"]
    assert len(hab) == 13 and all(i["priority"] == 1 and set(i["departments"]) == {"D14", "D5"} for i in hab)
    line = "seed: 19 breakout Shorts of 2 channels, Oct-Dec 2026; our own results overrule."
    assert all(line in i["summary"] and " of 19)" in i["summary"] for i in hab)
    assert sorted(int(i["summary"].split("(")[1].split(" of")[0]) for i in hab) == sorted([19, 19, 11, 10, 6, 19, 18, 0, 0, 0, 0, 0, 0])
    st = store(); P.ensure_seed(st=st); rs = P.rows(st)
    for dept, stage in (("D14", "writing"), ("D5", "packaging")):
        pb = P.playbook(dept, stage, rs=rs, record=False, st=st)
        assert sum(line in x for x in pb["text"].splitlines()) == 13 and pb["left_out"] == 0 and pb["tokens"] <= pb["cap"], (dept, pb["tokens"], pb["cap"], pb["left_out"])


def test_the_length_question_is_one_open_gap_for_strategy_and_the_shorts_studio(setting):
    """ONE open question on the research agenda (a gap of rnd.gaps, so refresh keeps it while the seed is on and asks it again monthly): all 19 winners
    ran 2:05-2:58, none of 61 under 95 s broke out. Nothing of a format, a length or a share is changed."""
    from whatifs.org import rnd as RND
    now = core.now_utc()
    g = [x for x in RND.gaps(store(), now) if x["source"] == "seed"]
    assert len(g) == 1 and g[0]["ref"] == "length" and g[0]["target_depts"] == ["D1", "D14"] and "2:05-2:58" in g[0]["question"] and "95 s" in g[0]["question"], g
    assert g[0]["question"] == SEED.LENGTH_Q and len(SEED.LENGTH_Q) <= 300
    RND.refresh(store(), now)
    rows = [r for r in store().rows("Research_Agenda") if r.get("source") == "seed"]
    assert len(rows) == 1 and rows[0]["status"] == "open"
    assert (core.DEFAULTS["SHORT_SHARE_A"][0], core.DEFAULTS["SHORT_SHARE_B"][0], core.DEFAULTS["SHORT_SERIES_DAYS_MAX"][0]) == ("0", "0", "3")
    setting("SEED_ON", "FALSE"); assert not [x for x in RND.gaps(store(), now) if x["source"] == "seed"]


def test_the_seed_switch_and_its_cells():
    """SEED_ON (TRUE as shipped), SEED_PRIOR_MAX 1.0, SEED_DONE written by code; FALSE = no load, no judging, no prior, no hint, no question."""
    assert (core.DEFAULTS["SEED_ON"][0], core.DEFAULTS["SEED_PRIOR_MAX"][0], core.DEFAULTS["SEED_DONE"][0]) == ("TRUE", "1.0", "")
    core.set_setting("SEED_ON", "FALSE")
    assert SEED.load() is None and SEED.judge() is None and SEED.questions() == [] and _seeds() == []
    with open(SEED.DATA, "rb") as f: raw = f.read()
    assert b"\r" not in raw and all(b < 128 for b in raw)
