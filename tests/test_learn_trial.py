"""LEARN D (22 Dec 2026): ONE rule at a time on trial in the Shorts. They alternate with and without it; after ten of each the share of viewers who stayed
decides - ten points better is kept, anything less is dropped as "not shown at our size". It ships on with an empty list: nothing changes until a trial is
queued. The long videos' rules are no longer told to a Short's writer, and a Short's never to a long video's. No keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, brain as BR, playbook as PB, shorts2 as SH
from whatifs.org import strategy as STR

NOW = dt.datetime(2027, 2, 20, 6, 0, tzinfo=dt.timezone.utc)
START = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
RULE = "Say the first number out loud before the picture shows it."
_n = [0]

@pytest.fixture(autouse=True)
def _world(setting, monkeypatch):
    _n[0] = 0
    from whatifs import data
    monkeypatch.setattr(data, "SHORT_TRIALS", [])                       # list 2, row 9: the list now ships with the desk's two bets (tests/test_ow14_arms.py); these tests bring their own rules
    for k, v in {"SHORT_TRIAL_ON": "TRUE", "SHORT_PLAYBOOK_RULES": "2", "PLAYBOOK_ON": "TRUE", "SHORT_BRIEF_LINES": "0"}.items(): setting(k, v)

def rule(text=RULE, status="trial", since=START - DAY, short=True, **kw):
    """One row of the rulebook; returns its id."""
    r = dict({"department": "writer", "rule": text, "metric": "shorts", "source": "https://example.org/count", "evidence": "plausible", "status": status, "added": core.iso(START),
              "plays_on": 0, "sum_on": 0, "plays_off": 0, "sum_off": 0, "since": core.iso(since)}, **kw)
    r = PB.for_short(r) if short else dict(r, rule_id=PB.rule_id(text)); core.store().append("Playbook", [r]); return r["rule_id"]

def row(rid): return next(r for r in PB.rows() if r["rule_id"] == rid)

def short(trial="", stay=None, views=1000, at=None, **kw):
    """One Short that was made; `stay` = the share of its viewers who stayed over its first processed days."""
    _n[0] += 1; t = core.iso(at or START + _n[0] * DAY); sid = f"SH{_n[0]:03d}"
    core.store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "format": "D", "title": "t", "status": "POSTED", "yt_id": "y" + sid, "made": t, "trial": trial}, **kw)])
    if stay is not None: core.store().append("Analytics", [{"episode_id": sid, "yt_id": "y" + sid, "pulled": t, "engaged_views": round(stay * views), "days": 3, "first_json": json.dumps({"days": 3, "engaged": round(stay * views), "views": views})}])
    return sid

def played(rid, on, off, stay_on, stay_off, **kw):
    for k in range(max(on, off)):
        if k < on: short(f"{rid}:on", stay_on, **kw)
        if k < off: short(f"{rid}:off", stay_off, **kw)

def prompt(trial=""): return SH._rules_and_brief({"premise": "What if it rained up?", "trial": trial})


# ------------------------------------------------------------------ 1. the arms
def test_twenty_shorts_alternate_and_only_the_on_prompt_holds_the_rule():
    rid = rule(); arms = []
    for _ in range(20): arms.append(PB.short_arm(core.store().rows("Specials"))); short(arms[-1])
    assert arms == [f"{rid}:on", f"{rid}:off"] * 10
    assert RULE in prompt(f"{rid}:on") and RULE not in prompt(f"{rid}:off") and RULE not in prompt()

def test_with_nothing_queued_nothing_changes():
    from whatifs.data import SHORT_TRIALS
    assert SHORT_TRIALS == []                                                           # as it ships: the desk queues the first one
    PB.ensure_seed(); PB.short_daily(NOW)
    assert PB.short_arm([]) == "" and prompt() == "" and not [r for r in PB.rows() if r.get("for") == "short" or r["status"] == "trial"]

def test_switched_off_no_short_carries_an_arm_and_nothing_is_judged(setting):
    rid = rule(); played(rid, 10, 10, 0.9, 0.1)
    for cell, v in (("SHORT_TRIAL_ON", "FALSE"), ("PLAYBOOK_ON", "FALSE"), ("SHORT_PLAYBOOK_RULES", "0")):      # with no kept rule allowed in a Short a verdict would be of no use
        old = core.S(cell); setting(cell, v); PB.short_daily(NOW)
        assert PB.short_arm([]) == "" and row(rid)["status"] == "trial" and int(row(rid)["plays_on"]) == 0, cell
        setting(cell, str(old).upper())


# ------------------------------------------------------------------ 2. the reading
def test_each_short_is_credited_once_by_the_share_who_stayed():
    rid = rule(); a = short(f"{rid}:on", 0.58); short(f"{rid}:off", 0.44); short("", 0.9)
    for _ in range(3): PB.short_daily(NOW)
    r = row(rid); assert (int(r["plays_on"]), float(r["sum_on"]), int(r["plays_off"]), float(r["sum_off"])) == (1, 0.58, 1, 0.44)
    assert next(s for s in core.store().rows("Specials") if s["id"] == a)["trial"] == f"{rid}:on:read"

def test_a_short_under_thirty_views_or_not_read_yet_is_not_credited():
    rid = rule(); short(f"{rid}:on", 1.0, views=29); short(f"{rid}:off"); short(f"{rid}:on", 0.5, views=30); PB.short_daily(NOW)
    assert (int(row(rid)["plays_on"]), int(row(rid)["plays_off"])) == (1, 0)

def test_a_short_of_an_earlier_trial_of_the_same_rule_is_not_counted_again():
    rid = rule(since=NOW - DAY); short(f"{rid}:on", 0.9, at=NOW - 60 * DAY); PB.short_daily(NOW); assert int(row(rid)["plays_on"]) == 0

def test_the_daily_brain_step_reads_and_judges(monkeypatch):
    rid = rule(); played(rid, 10, 10, 0.58, 0.44); monkeypatch.setattr(BR, "ingest_shorts", lambda now=None: 0)
    BR.daily(NOW); assert row(rid)["status"] == "active"


# ------------------------------------------------------------------ 3. the verdict
def test_nine_and_nine_is_no_verdict():
    rid = rule(); played(rid, 9, 9, 0.9, 0.1); PB.short_daily(NOW); assert row(rid)["status"] == "trial"
    played(rid, 3, 0, 0.9, 0); PB.short_daily(NOW); assert row(rid)["status"] == "trial"                    # both sides, not twenty in all

def test_fourteen_points_better_is_kept_and_reaches_every_short():
    rid = rule(); played(rid, 10, 10, 0.58, 0.44); PB.short_daily(NOW); r = row(rid)
    assert r["status"] == "active" and float(r["gap"]) == pytest.approx(0.14) and r["since"] == core.iso(NOW) and RULE in prompt() and PB.short_arm([]) == ""

@pytest.mark.parametrize("on,off", [(0.50, 0.44), (0.535, 0.44), (0.30, 0.60)])
def test_less_than_ten_points_is_dropped_and_said_as_not_shown(on, off):
    rid = rule(); played(rid, 10, 10, on, off); PB.short_daily(NOW); r = row(rid)
    assert r["status"] == "retired" and "not shown at our size" in r["note"] and "does not work" not in r["note"] and RULE not in prompt()

def test_the_verdict_notes_how_many_of_each_side_youtube_tested():
    rid = rule(); played(rid, 10, 10, 0.6, 0.4)
    for k, s in enumerate(core.store().rows("Specials")):
        core.store().append("Lifetime", [{"yt_id": s["yt_id"], "video_key": s["id"], "kind": "short", "published": s["ts"], "marks": json.dumps({"2": [2.0, 950 if k in (0, 2, 5) else 100]}), "days": "[]", "covered": 3}])
    PB.short_daily(NOW); assert "2 of 10" in row(rid)["note"] and "1 of 10" in row(rid)["note"]

def test_a_trial_without_its_shorts_closes_after_ninety_days_not_forty_two(setting):
    from whatifs.org import learning as LRN
    setting("LEARN_LOOP_ON", "TRUE"); rid = rule(since=NOW); LRN.file_arms(core.store(), NOW)
    case = next(c for c in core.store().rows(LRN.TAB) if c["ref"] == rid); assert case["due"] == core.iso(NOW + 90 * DAY) and int(case["min_n"]) == 10
    PB.short_daily(NOW + 89 * DAY); assert row(rid)["status"] == "trial"
    PB.short_daily(NOW + 90 * DAY); assert row(rid)["status"] == "retired" and "unanswered" in row(rid)["note"]


# ------------------------------------------------------------------ 4. who takes the one slot
def test_one_at_a_time_the_oldest_queued_first_and_the_long_videos_slots_are_apart():
    for k in range(3): rule(f"A long video's trial rule number {k}, here for its slot.", short=False)
    a, b = rule("Start with the sound of the thing.", "queued"), rule("End the last line on the first one's word.", "queued")
    PB.short_daily(NOW); assert (row(a)["status"], row(b)["status"]) == ("trial", "queued") and row(a)["since"] == core.iso(NOW)
    PB.judge(); assert row(b)["status"] == "queued"                                     # the long videos' judge never starts, counts or closes a Short's
    played(a, 10, 10, 0.4, 0.4, at=NOW + DAY); PB.short_daily(NOW + 30 * DAY); assert (row(a)["status"], row(b)["status"]) == ("retired", "trial")

def test_the_desks_list_is_queued_once_and_a_dropped_rule_does_not_come_back(monkeypatch):
    from whatifs import data
    monkeypatch.setattr(data, "SHORT_TRIALS", [{"department": "writer", "metric": "shorts", "rule": RULE, "source_url": "desk:the count of 22 Dec", "why": "the niche study"},
                                               {"department": "writer", "metric": "shorts", "rule": "Buy views in the first hour of every Short.", "source_url": "desk:x"},
                                               {"department": "writer", "metric": "shorts", "rule": "Put the promise of the chapter on the thumbnail.", "source_url": "desk:x"}])
    PB.short_daily(NOW); (r,) = PB.rows(); assert r["rule"] == RULE and r["status"] == "trial" and r["for"] == "short"      # the rulebook's own door refused the other two
    core.store().update("Playbook", "rule_id", r["rule_id"], {"status": "retired"}); PB.short_daily(NOW); assert [x["status"] for x in PB.rows()] == ["retired"]

def test_with_nothing_queued_the_oldest_kept_rule_must_win_again():
    a = rule("Start with the sound of the thing.", "active", NOW - 70 * DAY, gap=0.2, plays_on=10, sum_on=6, plays_off=10, sum_off=4)
    b = rule("End the last line on the first one's word.", "active", NOW - 61 * DAY, gap=0.12)
    PB.short_daily(NOW); r = row(a); assert r["status"] == "trial" and row(b)["status"] == "active" and (int(r["plays_on"]), float(r["sum_off"])) == (0, 0)

def test_a_kept_rule_is_left_alone_for_sixty_days_and_while_another_waits():
    a = rule("Start with the sound of the thing.", "active", NOW - 59 * DAY, gap=0.2); PB.short_daily(NOW); assert row(a)["status"] == "active"
    PB.short_daily(NOW + DAY); assert row(a)["status"] == "trial"
    b, c = rule("End the last line on the first one's word.", "active", NOW - 90 * DAY, gap=0.2), rule("Name the place in the first five words.", "queued")
    core.store().update("Playbook", "rule_id", a, {"status": "retired"}); PB.short_daily(NOW); assert (row(b)["status"], row(c)["status"]) == ("active", "trial")


# ------------------------------------------------------------------ 5. what a prompt holds
def test_the_two_kept_rules_with_the_largest_gap_reach_a_short_and_no_long_videos_rule_does():
    PB.ensure_seed(); assert prompt() == ""                                             # the seed rules were never judged on a Short
    rule("Start with the sound of the thing.", "active", gap=0.11); rule("End the last line on the first one's word.", "active", gap=0.3); rule("Name the place in the first five words.", "active", gap=0.2)
    t = prompt(); assert "first one's word" in t and "Name the place" in t and "sound of the thing" not in t

def test_a_shorts_rule_never_reaches_a_long_video():
    rid = rule(); rule("Start with the sound of the thing.", "active", gap=0.2)
    assert PB.for_episode("EP1") == {} and PB.text_for("writer", {rid: "on"}) == "" and PB.credit({rid: "on"}, {"shorts": 0.5}) == 1


# ------------------------------------------------------------------ 6. the Short's own run
class Started(BaseException): pass

@pytest.fixture
def run(setting, monkeypatch):
    from whatifs import launch as LA, premise as PRM
    from tests.test_s1d_look import calibrated
    monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(SH, "launch_slate", lambda path=None: []); monkeypatch.setattr(PRM, "now_utc", lambda: NOW)
    for f in ("S1", "S2", "S3", "A", "B", "C", "D"): setting("SHORT_SHARE_" + f, "100" if f == "A" else "0")
    calibrated("A"); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); told = []
    core.store().append("Premise_Bench", [{"bench_id": f"B{k}", "premise": f"What if a tornado crossed your road {k}?", "status": "READY", "combined": 9, "added": core.iso(NOW)} for k in range(6)])
    def write(topic, *a, **k): told.append(topic); raise Started()
    monkeypatch.setattr(SH, "write", write)
    def go(k=0, **kw):
        with pytest.raises(Started): SH.run(force=True, publish=False, now=NOW + k * dt.timedelta(minutes=1), **kw)
        return core.store().rows("Specials")[-1].get("trial") or "", told[-1].get("trial") or ""
    return go

def test_the_run_writes_the_arm_on_the_shorts_row_and_hands_it_to_its_writer(run):
    assert run() == ("", "")
    rid = rule(); assert run(1) == (f"{rid}:on", f"{rid}:on")
    assert run(2) == (f"{rid}:on", f"{rid}:on")                                         # the one before was never made: its turn is not used up
    short(f"{rid}:on"); assert run(3) == (f"{rid}:off", f"{rid}:off")

def test_the_same_short_keeps_its_arm_on_a_retry(run):
    rid = rule(); short(f"{rid}:on"); assert run(0, episode_id="SHSAME")[0] == f"{rid}:off"
    short(f"{rid}:off"); assert run(1, episode_id="SHSAME")[0] == f"{rid}:off"

def test_a_slate_row_a_follow_up_and_a_second_forms_short_carry_no_arm(run, monkeypatch):
    rid = rule()
    monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "SH001", "premise": "What if it rained up?", "format": "A"})
    from whatifs import governor as G, ladder as LAD
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(LAD, "order_tried", lambda *a, **k: None); assert run() == ("", "")
    monkeypatch.setattr(SH, "order_due", lambda now=None: {})
    real = SH.pick_topic; monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: {"premise": "What if rain fell up?", "origin": "slate", "slate_id": "L1", "first_sentence": "If rain fell up, run."}); assert run(1) == ("", "")
    monkeypatch.setattr(SH, "pick_topic", real); assert run(3)[0] == f"{rid}:on"      # list 2, row 9 (23 Dec 2026): LEARN A's second form is not on this branch, so its case waits for that branch's join


# ------------------------------------------------------------------ 7. the organisation's road to the slot
SRC = [{"url": "https://www.youtube.com/watch?v=abc", "date": "2027-02-01"}]
POL = {"url": "https://support.google.com/youtube/answer/9314415", "date": "2027-02-01", "sentence": "The opening of the video should deliver what the title promised."}
def pattern(title="A pattern", by="observatory", **kw):
    return {"kind": "machine", "title": title, "sources": SRC, "policy": POL, "filed_by": by, "how": dict({"lever_class": "C", "target": "playbook:writer", "metric": "shorts_engaged_first_days",
            "value": {"rule": RULE, "metric": "shorts", "for": "short", "source_url": SRC[0]["url"], "evidence": "plausible"}}, **kw)}

def test_a_counted_pattern_for_shorts_is_filed_and_a_judges_reason_or_the_switch_off_is_not(setting):
    assert STR.file(pattern(), NOW)["state"] == "filed"
    assert STR.file(pattern("A reason", by="D10"), NOW)["state"].startswith("parked:")
    setting("SHORT_TRIAL_ON", "FALSE"); assert STR.file(pattern("Another"), NOW)["state"] == "parked: a rulebook trial is judged on long videos only"

def test_its_ticket_takes_the_shorts_slot_apart_from_the_long_ones_and_the_next_shorts_verify_it(setting):
    from whatifs.org import execute as EXE, memos as MEM
    setting("STRATEGY_ON", "TRUE")
    for k in range(3): rule(f"A long video's trial rule number {k}, here for its slot.", short=False)
    STR.file(pattern(), NOW); cand = STR.trial_move(NOW); assert cand                   # every long slot is full: the Shorts' is free
    r, memo = STR.decide_trial(cand, NOW); assert "the next Shorts" in memo["body"]["acceptance_test"]
    t = MEM.write(memo, None, NOW); EXE.apply(MEM.get(t["id"]), now=NOW)
    (arm,) = [x for x in PB.rows() if x.get("for") == "short"]; rid = arm["rule_id"]; assert arm["status"] == "trial" and arm["since"] == core.iso(NOW)
    assert EXE.reconcile(now=NOW + 2 * DAY)["moved"] == {}
    short(f"{rid}:on", at=NOW + DAY); short(f"{rid}:off", at=NOW + 2 * DAY)
    assert EXE.reconcile(now=NOW + 3 * DAY)["moved"] == {t["id"]: "applied -> verified"}
    STR.file(pattern("Two", value={"rule": "End the last line on the first one's word.", "metric": "shorts", "for": "short", "source_url": SRC[0]["url"]}), NOW)
    core.store().update("Candidates", "id", cand["id"], {"state": "running since 2027-02-20"}); assert STR.trial_move(NOW + 60 * DAY) is None      # one Short trial at a time

def test_the_new_columns_stand_at_the_end():
    assert core.TABS["Playbook"][-3:] == ["for", "gap", "since"] and core.TABS["Specials"][-1] == "trial"
