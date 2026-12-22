"""v12 V5 step 6: the watch-list, the pick, the weekly run, the purge - a hit is judged against its own channel and paired with a sibling;
nothing of the platform's data is kept past the purge."""
import collections, datetime as dt, hashlib, json, re
import pytest
from whatifs import core, fakes, observatory as OBS, aspects as ASP, models as M, outlier_lab as OL
from whatifs.org import rnd as RND, registry as REG, runner as ORG

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
SIX = ",".join(f"lane:UCobs0{k}" for k in range(1, 7))
SHEET = json.loads(fakes.fake_sheet("v=obsS01"))

def V(i, views, days, kind="short"): return {"id": i, "date": NOW - days * D, "views": views, "kind": kind}
def ups(chan, now=NOW): return fakes.obs_uploads(chan, now)[0]
def rows(): return core.store().rows(OBS.TAB)
def org_on(since=NOW - 10 * D):
    for k, v in (("ORG_ON", "TRUE"), ("PALACE_ON", "TRUE"), ("RESEARCH_ON", "TRUE"), ("ORG_SINCE", core.iso(since))): core.set_setting(k, v)
class Brief:
    memos = []
    def take(self): return {}

def _other(s, n=None):
    """The sheet with its first n answers (all when None) changed to another listed answer: a watcher that disagrees, never one that saw nothing."""
    c = OBS.clean(s); out = dict(c)
    for k in list(ASP.QUESTIONS)[:n]:
        q = ASP.QUESTIONS[k]; v = c[k]
        out[k] = next(x for x in q["values"] if x != v) if q["kind"] == "enum" else (not v) if q["kind"] == "yn" else (q["lo"] if v != q["lo"] else q["hi"])
    return out

@pytest.fixture
def obs(monkeypatch):
    core.set_setting("OBSERVATORY_ON", "TRUE"); monkeypatch.setattr(OBS, "now_utc", lambda: NOW); calls = []
    def ask(system, prompt, url, seconds=60):
        calls.append(url); return M.parse_json(fakes.fake_sheet(url)), 0.0
    monkeypatch.setattr(M, "ask_sheet", ask); return calls

def test_a_hit_has_five_times_the_median_of_its_own_channels_settled_uploads():
    assert {h["id"] for h, s, m in OBS.pick(ups("UCobs01"), NOW)} == {"obsH01", "obsH02"}          # 9,000 against about 1,000: no ordinary video
    core.set_setting("OBS_HIT_MULT", "10"); assert OBS.pick(ups("UCobs01"), NOW) == []

def test_the_video_itself_is_left_out_of_its_median():
    vs = [V("v", 2800, 20)] + [V(f"o{i}", x, 21 + i) for i, x in enumerate((100, 100, 100, 500, 600, 1000, 1000, 1000))]
    got = OBS.pick(vs, NOW); assert [(h["id"], m) for h, s, m in got] == [("v", 550)]                # with itself the median were 600: 2,800 < 3,000

def test_a_channel_with_fewer_than_eight_comparable_uploads_has_no_hit():
    assert len(ups("UCobs07")) == 5 and OBS.pick(ups("UCobs07"), NOW) == []
    vs = [V("v", 9000, 20)] + [V(f"o{i}", 1000, 21 + i) for i in range(8)]; assert [h["id"] for h, s, m in OBS.pick(vs, NOW)] == ["v"]

def test_a_video_that_is_not_settled_is_neither_hit_nor_comparable():
    assert OBS.pick(ups("UCobs08"), NOW) == []                                                       # its hit is 3 days old
    assert [OBS.settled(V("s", 1, d), NOW) for d in (9, 10, 120, 121)] == [False, True, True, False]
    assert [OBS.settled(V("l", 1, d, "long"), NOW) for d in (29, 30)] == [False, True]

def test_a_short_is_compared_with_shorts_only():
    vs = [V(f"o{i}", 1000, 21 + i) for i in range(9)] + [V("L", 9000, 20, "long")]; assert OBS.pick(vs, NOW) == []
    vs = [V("H", 9000, 20)] + [V(f"o{i}", 1000, 21 + i) for i in range(8)] + [V(f"l{i}", 50, 40 + i, "long") for i in range(9)]
    assert [(h["id"], m) for h, s, m in OBS.pick(vs, NOW)] == [("H", 1000)]

def test_the_sibling_is_near_the_median_and_nearest_in_date():
    assert {h["id"]: s["id"] for h, s, m in OBS.pick(ups("UCobs01"), NOW)} == {"obsH01": "obsS01", "obsH02": "obsS02"}
    vs = ups("UCobs01") + [V("obsZ", 3000, 25)]                                                     # on the hit's own day, but three times the median
    assert {h["id"]: s["id"] for h, s, m in OBS.pick(vs, NOW)}["obsH01"] == "obsS01"

def test_a_hit_without_a_sibling_is_not_picked():
    vs = [V("v", 9000, 20)] + [V(f"o{i}", x, 21 + i) for i, x in enumerate((100,) * 4 + (3000,) * 4)]  # median 1,550: nobody within half of it
    assert OBS.pick(vs, NOW) == []

def test_the_rings_take_turns():
    c = [("lane", 9, "a"), ("lane", 8, "b"), ("lane", 7, "c"), ("near", 1, "d"), ("far", 2, "e")]
    assert [x[2] for x in OBS._rotate(c, 3)] == ["a", "d", "e"] and [x[2] for x in OBS._rotate(c, 5)] == ["a", "d", "e", "b", "c"]

def test_a_small_channels_hit_is_watched_first_at_the_same_multiple(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs02,lane:UCobs01"); core.set_setting("OBS_PAIRS_PER_WEEK", "1")
    got, left = OBS.collect(core.store(), NOW); assert [(r["chan"], r["small"]) for r in got] == [("UCobs01", "1")] and left == []

def test_the_quota_budget_stops_the_reading_and_names_who_waits(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,near:UCobs02,far:UCobs03"); core.set_setting("OBS_QUOTA_UNITS", "5")
    got, left = OBS.collect(core.store(), NOW); assert left == ["UCobs03"] and {r["chan"] for r in got} == {"UCobs01", "UCobs02"}

def test_the_cap_decides_how_many_pairs_a_week(obs):
    core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_CAP_INR", "150"); core.set_setting("OBS_WATCH_EST_INR", "30")
    assert OBS.room(core.store(), NOW) == 5 and len(OBS.collect(core.store(), NOW)[0]) == 2          # room for 5 watches: 2 pairs, not 4

def test_no_view_count_is_ever_written(obs):
    cols = core.TABS[OBS.TAB]; assert not [c for c in cols if any(w in c for w in ("view", "median", "mult", "subs"))]
    core.set_setting("OBS_WATCHLIST", SIX); out = OBS.run(Brief()); assert out.output["pairs"] == 4 and out.output["watched"] == 4
    counts = {str(v["views"]) for k in range(1, 7) for v in ups(f"UCobs0{k}") if v["views"] > 9}          # FIX-V5a (CR 18): no cell holds any view count of the stand-in
    assert counts and not [(k, v) for r in rows() for k, v in r.items() if k != "inr" and str(v) in counts]
    for r in rows():
        for k, v in r.items():
            if k != "inr" and re.fullmatch(r"\d+(\.\d+)?", str(v)): assert float(v) <= 1000, (k, v)
        for k in ("sheet_hit", "sheet_sib"):
            assert not [x for x in json.loads(r[k]).values() if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 1000]

def test_after_thirty_days_a_row_keeps_only_what_is_ours(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); got, _ = OBS.collect(core.store(), NOW - 22 * D)
    core.store().update(OBS.TAB, "id", got[0]["id"], {"sheet_hit": json.dumps(SHEET), "sheet_sib": json.dumps(SHEET), "state": "watched"})
    assert OBS.purge(core.store(), NOW) == len(got) == 2
    r = next(x for x in rows() if x["id"] == got[0]["id"])
    assert [r[k] for k in ("chan", "hit_id", "sib_id", "hit_date", "sib_date")] == [""] * 5 and r["purged"] == core.iso(NOW)
    assert (r["ring"], r["kind"], r["small"], r["state"], r["chan_h"]) == ("lane", "short", "1", "watched", got[0]["chan_h"]) and json.loads(r["sheet_hit"]) == SHEET
    assert OBS.purge_issues(core.store(), NOW + 30 * D) == [] and OBS.purge(core.store(), NOW) == 0

def test_an_old_row_that_still_holds_an_id_fails_the_cadence_check(obs):
    org_on(); core.set_setting("OBSERVATORY_ON", "FALSE"); core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); OBS.collect(core.store(), NOW - 31 * D)
    p = RND.cadence_issues(now=NOW)[0]; assert len([x for x in p if "still holds a channel id, a video id or a date" in x]) == 2
    OBS.purge(core.store(), NOW); assert not [x for x in RND.cadence_issues(now=NOW)[0] if "still holds" in x]

def test_a_watcher_that_disagrees_with_itself_voids_the_week(obs, monkeypatch):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); calls = []
    def ask(system, prompt, url, seconds=60):
        calls.append(url); s = M.parse_json(fakes.fake_sheet(url))
        return (_other(s) if len(calls) == 3 else s), 0.0                            # the third call is the first video again, every answer changed (FIX-V5a: a sheet of "unclear" is no watch now)
    monkeypatch.setattr(M, "ask_sheet", ask); out = OBS.run(Brief())
    assert len(calls) == 3 and calls[2] == calls[0] and out.output["void"] and out.output["watched"] == 0
    assert [r["state"] for r in rows()] == ["unwatched: the watcher disagreed with itself on the twice-watched video"] * 4 and not any(r["sheet_hit"] for r in rows())

def test_the_first_video_is_watched_twice_and_no_other(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); out = OBS.run(Brief())
    n = collections.Counter(obs); assert len(obs) == 9 and n[obs[0]] == 2 and sorted(n.values()) == [1] * 7 + [2] and obs[2] == obs[0]
    assert out.output["watched"] == 4 and {r["state"] for r in rows()} == {"watched"}

def test_which_side_is_watched_first_is_not_always_the_hit(obs):
    core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_PAIRS_PER_WEEK", "15"); OBS.run(Brief())
    order = obs[:2] + obs[3:]; firsts = order[0::2]; assert len(order) == 24
    assert {u.split("v=")[1][:4] for u in firsts} == {"obsH", "obsS"}

def test_the_runs_rupees_land_in_rnds_measured_spend(obs, monkeypatch):
    T = NOW + 5 * D; monkeypatch.setattr(core, "now_utc", lambda: T); monkeypatch.setattr(ORG, "now_utc", lambda: T)          # FIX-V5a (CR 3): the run's clock planted in the NEXT month - the real clock never decides this test
    org_on(); core.set_setting("OBS_WATCHLIST", "lane:UCobs01")
    def paid(system, prompt, url, seconds=60):
        core.cost("obs_watch", "gemini", 1, 0.05); return dict(SHEET), round(0.05 * core.S("USD_INR", float), 2)
    monkeypatch.setattr(M, "ask_sheet", paid); before = REG.spent("D2", now=T)
    ORG.run("D2", "observe", OBS.run, budget="org")
    assert REG.spent("D2", now=T) > before and REG.spent("D2", now=T) - before == pytest.approx(OBS.spent(now=T), abs=0.01)          # both read on the one clock the run wrote with

def test_the_observatory_off_is_never_due(obs):
    org_on(); core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBSERVATORY_ON", "FALSE"); assert OBS.due(now=NOW) is False
    core.set_setting("OBSERVATORY_ON", "TRUE"); assert OBS.due(now=NOW) is True
    core.store().append("Sessions", [{"id": "S-OBS1", "dept": "D2", "trigger": "observe", "status": "ok", "started": core.iso(NOW - D)}])
    assert OBS.due(now=NOW) is False and OBS.due(now=NOW + 6 * D) is True
    core.set_setting("OBS_WATCHLIST", ""); assert OBS.due(now=NOW + 6 * D) is False

def test_a_missing_weekly_run_with_room_fails_the_cadence_check(obs):
    org_on(); core.set_setting("OBS_WATCHLIST", SIX); weekly = lambda: [x for x in RND.cadence_issues(now=NOW)[0] if "Observatory's weekly run" in x]
    assert weekly() == ["the Observatory's weekly run is missing while its cap has room"]
    core.store().append("Sessions", [{"id": "S-OBS2", "dept": "D2", "trigger": "observe", "status": "ok", "started": core.iso(NOW - 10 * D)}])
    assert weekly() == ["the Observatory's weekly run is 10 days old while its cap has room"]
    core.set_setting("OBS_CAP_INR", "0"); assert weekly() == []
    core.set_setting("OBS_CAP_INR", "150"); core.set_setting("OBSERVATORY_ON", "FALSE"); assert weekly() == []

def test_the_labs_daily_call_has_ended_and_the_switch_brings_it_back(setting):
    setting("ORCHESTRA_RELEASE_GUARD_H", "0"); setting("OBS_LAB_ENDS_ON", "TRUE"); assert OL.run() == []
    setting("OBS_LAB_ENDS_ON", "FALSE"); assert OL.run() == ["FAKEvid1"]

def test_a_watched_pair_is_evidence_for_the_rows_its_traits_sit_on():
    a = next(x for x in ASP.ASPECTS if any(t["aspect"] == x["id"] for t in ASP.TRAITS))
    b = next(x for x in ASP.ASPECTS if not any(t["aspect"] == x["id"] for t in ASP.TRAITS))
    core.store().append(OBS.TAB, [{"id": "OBP-picked", "state": "picked", "collected": core.iso(NOW - D)}])
    assert ASP.evidence_date(a) is None
    core.store().append(OBS.TAB, [{"id": "OBP-seen", "state": "watched", "collected": core.iso(NOW - 2 * D), "sheet_hit": json.dumps(SHEET), "sheet_sib": json.dumps(SHEET)}])          # FIX-V5c (CR2 3 b): a watched pair holds its two sheets
    assert ASP.evidence_date(a) == NOW - 2 * D and ASP.evidence_date(b) is None

def test_the_purge_runs_and_is_judged_with_the_observatory_switched_off(obs):
    from whatifs import cli as CLI
    core.set_setting("OBSERVATORY_ON", "FALSE"); core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); OBS.collect(core.store(), NOW - 22 * D)
    assert all(r["hit_id"] for r in rows()); CLI.research_round()
    assert [r["hit_id"] for r in rows()] == ["", ""] and all(r["purged"] == core.iso(NOW) for r in rows()) and obs == []

def test_a_row_is_purged_at_three_weeks_and_fails_the_check_only_at_thirty_days(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); OBS.collect(core.store(), NOW - 20 * D)
    assert OBS.purge(core.store(), NOW) == 0 and OBS.purge_issues(core.store(), NOW + 9 * D) == []
    assert len(OBS.purge_issues(core.store(), NOW + 10 * D)) == 2 and OBS.purge(core.store(), NOW + D) == 2
    assert OBS.purge_issues(core.store(), NOW + 10 * D) == []


# ------------------------------------------------------------------ FIX-V5a: the code review's findings (N\CODEREVIEW_V5_1.md 4, 7-11, 12, 14, 19)
NO_SECOND = "the watcher gave no answer when the twice-watched video was watched again"

def _plant(monkeypatch, answer):
    calls = []
    def ask(system, prompt, url, seconds=60):
        calls.append(url); return answer(len(calls), M.parse_json(fakes.fake_sheet(url))), 0.0
    monkeypatch.setattr(M, "ask_sheet", ask); return calls

@pytest.mark.parametrize("blank", ["empty", "unclear"])
def test_a_watch_that_answers_nothing_is_no_watch(obs, monkeypatch, blank):          # TEACHER T1: the row names its real cause (it said "no room under the cap or no answer")
    a = next(x for x in ASP.ASPECTS if any(t["aspect"] == x["id"] for t in ASP.TRAITS))
    _plant(monkeypatch, lambda n, s: {} if blank == "empty" else {k: "unclear" for k in s})
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02")
    with pytest.raises(RuntimeError, match="watched none of its 4 pair"): OBS.run(Brief())          # FIX-V5b: moved BY DESIGN (RULINGS_U2i 1 b) - 4 pairs, none watched, not void: not a good run
    assert {r["state"] for r in rows()} == {"unwatched: no answer"} and ASP.evidence_date(a) is None

def test_the_self_check_falls_to_the_first_row_whose_first_watch_answered(obs, monkeypatch):
    calls = _plant(monkeypatch, lambda n, s: {} if n == 1 else s)
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); out = OBS.run(Brief())
    assert len(calls) == 9 and calls[4] == calls[2] and calls[2] != calls[0] and not out.output["void"] and out.output["watched"] == 3

@pytest.mark.parametrize("changed, void", [(4, False), (5, True)])
def test_the_watcher_must_agree_with_itself_on_18_of_22_answers(obs, monkeypatch, changed, void):
    s = M.parse_json(fakes.fake_sheet("v=obsS01")); assert len(ASP.QUESTIONS) == 22 and OBS.agree(OBS.clean(s), OBS.clean(_other(s, changed))) == (22 - changed) / 22
    _plant(monkeypatch, lambda n, s: _other(s, changed) if n == 3 else s)
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); out = OBS.run(Brief())
    assert bool(out.output["void"]) is void and out.output["watched"] == (0 if void else 4)

def test_a_second_watch_with_no_answer_voids_the_week_in_its_own_words(obs, monkeypatch):
    _plant(monkeypatch, lambda n, s: {} if n == 3 else s)
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); out = OBS.run(Brief())
    assert out.output["void"] == NO_SECOND and out.output["watched"] == 0 and [r["state"] for r in rows()] == ["unwatched: " + NO_SECOND] * 4

def test_a_hit_already_paired_is_never_collected_again(obs):
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); st = core.store()
    assert len(OBS.collect(st, NOW)[0]) == 2 and OBS.collect(st, NOW + 7 * D)[0] == [] and len(rows()) == 2
    assert OBS.purge(st, NOW + 22 * D) == 2 and OBS.collect(st, NOW + 23 * D)[0] == [] and len(rows()) == 2

def test_uploads_reads_the_api_shape():
    calls = []
    def yt(path, params):
        calls.append((path, dict(params)))
        if path == "playlistItems": return {"items": [{"contentDetails": {"videoId": v}} for v in "abcd"]}
        if path == "videos": return {"items": [
            {"id": "a", "snippet": {"publishedAt": "2026-10-01T00:00:00Z"}, "statistics": {"viewCount": "12"}, "contentDetails": {"duration": "PT3M"}},
            {"id": "b", "snippet": {"publishedAt": "2026-10-02T00:00:00Z"}, "statistics": {"viewCount": "7"}, "contentDetails": {"duration": "PT3M1S"}},
            {"id": "c", "snippet": {"publishedAt": "2026-10-03T00:00:00Z"}, "statistics": {}, "contentDetails": {"duration": "soon"}},
            {"id": "d", "snippet": {}, "statistics": {"viewCount": "5"}, "contentDetails": {"duration": "PT10S"}}]}
        return {"items": [{"id": "UCabc", "statistics": {"hiddenSubscriberCount": True, "subscriberCount": "0"}}]}
    vs, subs = OBS.uploads("UCabc", yt, None, NOW)
    assert [(v["id"], v["kind"], v["views"]) for v in vs] == [("a", "short", 12), ("b", "long", 7), ("c", "long", 0)] and subs is None
    assert vs[0]["date"] == dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc) and calls[1][1]["id"] == "a,b,c,d"
    assert calls[0] == ("playlistItems", {"part": "contentDetails", "playlistId": "UUabc", "maxResults": 50})
    n = []; OBS._subscribers([f"UC{i}" for i in range(51)], lambda p, q: n.append(len(q["id"].split(","))) or {"items": []})
    assert n == [50, 1] and OBS._subscribers(["UCx"], lambda p, q: {"items": [{"id": "UCx", "statistics": {"subscriberCount": "900"}}]}) == {"UCx": 900}
    assert OBS._mine(lambda p, q: {"items": [{"id": "UCmine1"}]}) == "UCmine1" and OBS._secs("PT1M5S") == 65 and OBS._secs("") is None

def test_the_research_round_runs_the_observatory_once_a_week(obs, monkeypatch):
    from whatifs import cli as CLI
    monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(ORG, "now_utc", lambda: NOW)          # one planted clock: the run's Sessions row is dated NOW
    org_on(); core.set_setting("OBS_WATCHLIST", "lane:UCobs01")
    def ses(): return [r for r in core.store().rows("Sessions") if r.get("dept") == "D2" and r.get("trigger") == "observe"]
    CLI.research_round(); assert [r["status"] for r in ses()] == ["ok"] and obs
    CLI.research_round(); assert len(ses()) == 1

def test_the_margin_never_passes_the_levers_top_and_a_typed_count_never_recounts():
    real = {"a": 10, "n": 10, "p": OBS.p_one_sided(10, 10), "channels": 6, "T": len(ASP.TRAITS), "alpha": 0.05}
    def m(**k): return {"body": {"count": dict(real, **k)}}
    assert OBS.recount_ok(m()) and not OBS.recount_ok(m(channels=5)) and not OBS.recount_ok(m(a=9, n=9, p=OBS.p_one_sided(9, 9), alpha=0.2))
    assert not OBS.recount_ok(m(a=11, n=10, p=0.0))
    c = {"a": 10, "n": 11, "p": OBS.p_one_sided(10, 11), "channels": 6}; assert 0.2 < c["p"] * len(ASP.TRAITS) <= 0.3
    core.set_setting("OBS_ALPHA", "0.3"); assert OBS.is_pattern(c) is False and OBS.recount_ok(m(a=10, n=11, p=c["p"], alpha=0.3)) is False
    c2 = {"a": 11, "n": 12, "p": OBS.p_one_sided(11, 12), "channels": 6}
    assert OBS.ALPHA_MAX == 0.2 and OBS.is_pattern(c2) is True and OBS.recount_ok(m(a=11, n=12, p=c2["p"], alpha=0.2)) is True

def test_a_pattern_whose_memo_fails_the_schema_is_named_not_dropped(obs, monkeypatch):
    from whatifs.org import schemas as SC
    core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_PAIRS_PER_WEEK", "15")
    monkeypatch.setattr(SC, "check_memo", lambda m, now=None: (m, ["planted schema problem"]))
    out = OBS.run(Brief()); want = sorted(t for t, c in OBS.count(core.store(), NOW).items() if OBS.is_pattern(c))
    core.flush_log(); warn = [json.dumps(r, default=str) for r in core.store().rows("Run_Log") if "planted schema problem" in json.dumps(r, default=str)]
    assert want and out.output["patterns"] == [] and sorted(out.output.get("unsent", [])) == want and len(warn) == len(want) and all("WARN" in w for w in warn)

def test_a_channel_whose_read_failed_is_named_as_waiting(obs, monkeypatch):
    real = OBS.uploads
    def up(chan, yt=None, subs=None, now=None):
        if chan == "UCobs02": raise RuntimeError("planted read failure")
        return real(chan, yt, subs, now)
    monkeypatch.setattr(OBS, "uploads", up); core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02")
    got, left = OBS.collect(core.store(), NOW); assert left == ["UCobs02"] and len(got) == 2

def test_an_answer_that_is_no_whole_number_is_unclear():
    q = next(k for k, x in ASP.QUESTIONS.items() if x["kind"] not in ("enum", "yn")); lo, hi = ASP.QUESTIONS[q]["lo"], ASP.QUESTIONS[q]["hi"]
    assert hi - lo >= 1 and OBS.clean({q: lo + 0.7})[q] is None and OBS.clean({q: lo - 1})[q] is None and OBS.clean({q: hi + 1})[q] is None
    assert OBS.clean({q: float(lo)})[q] == lo and OBS.clean({q: hi})[q] == hi

# ------------------------------------------------------------------ FIX-V5b: RULINGS_U2i items 1, 3, 4; RULINGS_U2j item 3; findings 10 and 15
def _clock(monkeypatch, t):
    for m in (OBS, core, ORG): monkeypatch.setattr(m, "now_utc", lambda: t[0])
def _ses(): return [r for r in core.store().rows("Sessions") if r.get("dept") == "D2" and r.get("trigger") == "observe"]
def _pair_row(rid, collected, state="picked"):
    return {"id": rid, "week": "2026-W45", "ring": "lane", "chan": "UCobs01", "chan_h": "ab12cd34", "small": "", "kind": "short", "hit_id": "obsH01",
            "sib_id": "obsS01", "hit_date": core.iso(NOW - 40 * D), "sib_date": core.iso(NOW - 41 * D), "collected": collected, "sheet_hit": "",
            "sheet_sib": "", "state": state, "inr": "", "purged": ""}

def test_an_unwatched_pair_is_watched_in_the_next_run(obs, monkeypatch):
    org_on(); core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_PAIRS_PER_WEEK", "4")
    _plant(monkeypatch, lambda n, s: {})
    with pytest.raises(RuntimeError, match="watched none of its 4 pair"): OBS.run(Brief())
    first = [r["id"] for r in rows()]
    assert len(first) == 4 and all(r["state"] == "unwatched: " + OBS.NO_ANSWER for r in rows()) and OBS.due(now=NOW) is True
    _plant(monkeypatch, lambda n, s: s); out = OBS.run(Brief())
    assert [r["id"] for r in rows()] == first and {r["state"] for r in rows()} == {"watched"}
    assert out.output["carried"] == 4 and out.output["pairs"] == 4 and len({r["hit_id"] for r in rows()}) == len(rows())

def test_a_run_that_watched_nothing_is_not_a_good_run(obs, monkeypatch):
    from whatifs import cli as CLI
    t = [NOW]; _clock(monkeypatch, t); org_on(); core.set_setting("OBS_WATCHLIST", "lane:UCobs01")
    _plant(monkeypatch, lambda n, s: {}); CLI.research_round()
    assert [r["status"] for r in _ses()] == ["failed"] and OBS.due() is True
    assert "the Observatory's weekly run is missing while its cap has room" in OBS.schedule_issues(now=NOW + 10 * D)

def test_a_void_week_is_a_good_run_and_its_pairs_wait_a_week(obs, monkeypatch):
    from whatifs import cli as CLI
    t = [NOW]; _clock(monkeypatch, t); org_on(); core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_PAIRS_PER_WEEK", "4")
    _plant(monkeypatch, lambda n, s: _other(s) if n == 3 else s); CLI.research_round(); first = [r["id"] for r in rows()]
    assert [r["status"] for r in _ses()] == ["ok"] and OBS.due() is False and len(first) == 4
    assert all(r["state"].startswith("unwatched: the watcher disagreed") for r in rows())
    t[0] = NOW + 7 * D; _plant(monkeypatch, lambda n, s: s); CLI.research_round()
    assert [r["status"] for r in _ses()] == ["ok", "ok"] and [r["state"] for r in rows() if r["id"] in first] == ["watched"] * 4
    _plant(monkeypatch, lambda n, s: _other(s) if n == 3 else s); out = OBS.run(Brief()); late = [r for r in rows() if r["id"] not in first]
    assert out.output["void"] and out.output["carried"] == 0 and len(late) == 4 and all(r["state"].startswith("unwatched: the watcher disagreed") for r in late)
    assert [p for p in OBS.schedule_issues(now=NOW + 17 * D) if "voided" in p] == [
        f"4 pair(s) of a week the Observatory's watcher voided, picked before {core.iso(NOW + 8 * D)[:10]}, are still not watched while its cap has room"]
    for r in late: core.store().update(OBS.TAB, "id", r["id"], {"state": "unwatched: " + OBS.NO_ANSWER})
    assert not [p for p in OBS.schedule_issues(now=NOW + 17 * D) if "voided" in p]

def test_a_purged_pair_is_never_carried(obs):
    core.store().append(OBS.TAB, [_pair_row("OBP-old", core.iso(NOW - 22 * D), "unwatched: " + OBS.NO_ANSWER)])
    assert [r["id"] for r in OBS.waiting(now=NOW)] == ["OBP-old"]
    assert OBS.purge(now=NOW) == 1 and OBS.waiting(now=NOW) == []

def test_a_watchlist_nobody_can_read_is_a_problem(obs, monkeypatch):
    NONE = "OBSERVATORY_ON is TRUE and OBS_WATCHLIST names no channel: nothing is watched"
    core.set_setting("OBS_WATCHLIST", ""); assert NONE in OBS.schedule_issues(now=NOW)
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01;near:UCobs02"); p = OBS.schedule_issues(now=NOW)
    assert OBS.channels() == [] and NONE in p and any("cannot read ('lane:UCobs01;near:UCobs02')" in x for x in p), p
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01, moon:UCx"); p = OBS.schedule_issues(now=NOW)
    assert OBS.channels() == [("lane", "UCobs01")] and NONE not in p and any("cannot read ('moon:UCx')" in x for x in p), p
    core.set_setting("OBS_WATCHLIST", "own:mine")
    def yt(*a, **k): raise ConnectionError("planted: the read failed")
    assert OBS._entries(yt) == ([], [], 1)                                             # a failed read is no typing fault
    monkeypatch.setattr(OBS, "_mine", lambda yt=None: "")
    assert not [x for x in OBS.schedule_issues(now=NOW) if "cannot read" in x or "names no channel" in x]

@pytest.mark.parametrize("off", ["ORG_ON", "RESEARCH_ON"])
def test_the_purge_is_judged_with_everything_off(obs, off):
    org_on(); core.set_setting(off, "FALSE")
    words = "organisation switched off" if off == "ORG_ON" else "research switched off (RESEARCH_ON)"
    assert RND.cadence_issues(now=NOW) == ([], {}, words)
    core.store().append(OBS.TAB, [_pair_row("OBP-late", core.iso(NOW - 31 * D))])
    p, s, na = RND.cadence_issues(now=NOW)
    assert na == "" and len(p) == 1 and "OBP-late is 31 days old" in p[0], p

def test_from_the_launch_to_the_pilot_nothing_watches_an_outside_hit(monkeypatch):
    from whatifs import cli as CLI
    assert core.DEFAULTS["OBSERVATORY_ON"][0] == "TRUE" and core.DEFAULTS["OBS_LAB_ENDS_ON"][0] == "TRUE"      # STAGE 1B item 4: ships on (a pin moved BY DESIGN); with its switch FALSE nothing watches, as before
    t = [NOW]; _clock(monkeypatch, t); org_on(); core.set_setting("OBS_WATCHLIST", SIX)
    core.set_setting("OBSERVATORY_ON", "FALSE"); core.set_setting("OBS_LAB_ENDS_ON", "TRUE"); calls = _plant(monkeypatch, lambda n, s: s)
    assert OL.run() == [] and OBS.due() is False and OBS.schedule_issues() == []
    CLI.research_round(); assert _ses() == [] and calls == []

def test_a_watch_with_one_answer_is_a_watch(obs, monkeypatch):
    q = next(k for k, v in ASP.QUESTIONS.items() if v["kind"] == "yn" and any(t["q"] == k for t in ASP.TRAITS))
    def one(url): return {**{k: "unclear" for k in ASP.QUESTIONS}, q: "yes" if "obsH" in url else "no"}
    calls = _plant(monkeypatch, lambda n, s: one(calls[n - 1]))
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); out = OBS.run(Brief())
    assert out.output["watched"] == out.output["pairs"] == 2 and not out.output["void"] and {r["state"] for r in rows()} == {"watched"}
    assert {t for t, c in OBS.count(core.store(), NOW).items() if c["n"]} == {t["id"] for t in ASP.TRAITS if t["q"] == q}

def test_a_row_whose_date_cannot_be_read_is_purged_and_judged(obs):
    core.store().append(OBS.TAB, [_pair_row("OBP-x", "x")])
    assert [p for p in OBS.purge_issues(now=NOW) if "OBP-x" in p] == [
        "Obs_Pairs row OBP-x has no readable date of collection and still holds a channel id, a video id or a date (the platform's limit is 30 days)"]
    assert OBS.purge(now=NOW) == 1 and OBS.purge_issues(now=NOW) == []
    r = next(r for r in rows() if r["id"] == "OBP-x"); assert r["purged"] and not any(r[k] for k in ("chan", "hit_id", "sib_id", "hit_date", "sib_date"))

def test_the_observatory_waits_in_words_when_the_cap_is_reached(obs, monkeypatch):
    from whatifs import cli as CLI
    t = [NOW]; _clock(monkeypatch, t); org_on(); core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); real = ORG.run
    def run(dept, trigger, fn, **k):
        if trigger == "observe": raise ORG.CapReached("planted: R&D's cap is used up")
        return real(dept, trigger, fn, **k)
    monkeypatch.setattr(ORG, "run", run); CLI.research_round(); core.flush_log()
    warn = [json.dumps(r, default=str) for r in core.store().rows("Run_Log") if "the Observatory waits: planted" in json.dumps(r, default=str)]
    assert len(warn) == 1 and "WARN" in warn[0] and _ses() == [] and obs == []


def test_the_oldest_waiting_pairs_are_carried_first_and_only_a_weeks_number(obs):
    """FIX-V5c (CODEREVIEW_V5_2 6 a, f): six waiting pairs and a week of four - the four oldest are watched, two still wait; measure obs_carried."""
    org_on(); core.set_setting("OBS_WATCHLIST", SIX); core.set_setting("OBS_PAIRS_PER_WEEK", "4")
    core.store().append(OBS.TAB, [_pair_row(f"OBP-w{k}", core.iso(NOW - (10 - k) * D), "unwatched: " + OBS.NO_ANSWER) for k in (3, 0, 5, 1, 4, 2)])
    out = OBS.run(Brief()); got = {r["id"]: r["state"] for r in rows()}
    assert out.output["carried"] == 4 and out.measures["obs_carried"] == 4 and out.output["pairs"] == 4, (out.output, out.measures)
    assert sorted(k for k, v in got.items() if v == "watched") == ["OBP-w0", "OBP-w1", "OBP-w2", "OBP-w3"]
    assert [r["id"] for r in OBS.waiting(now=NOW)] == ["OBP-w4", "OBP-w5"]

def test_the_voided_line_waits_its_days_and_names_only_voided_pairs(obs):
    """FIX-V5c (CODEREVIEW_V5_2 6 b): the "voided" line comes only after OBS_EVERY_DAYS + 2 days, and only for a row the watcher voided."""
    org_on(); core.set_setting("OBS_WATCHLIST", SIX)
    core.store().append(OBS.TAB, [_pair_row("OBP-v1", core.iso(NOW), "unwatched: the watcher disagreed with itself on the twice-watched video")])
    assert not [p for p in OBS.schedule_issues(now=NOW + 8 * D) if "voided" in p]
    assert [p for p in OBS.schedule_issues(now=NOW + 10 * D) if "voided" in p]
    core.store().update(OBS.TAB, "id", "OBP-v1", {"state": "picked"})
    assert not [p for p in OBS.schedule_issues(now=NOW + 10 * D) if "voided" in p]

def test_a_watch_with_no_answer_still_spends_its_rupees(obs, monkeypatch):
    """FIX-V5c (CODEREVIEW_V5_2 6 e): a sheet answered all "unclear" is no watch, and its charge is still spent."""
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: ({q: "unclear" for q in ASP.QUESTIONS}, 2.0))
    assert OBS.watch("obsH01", now=NOW) == (None, 2.0)

def test_an_entry_with_no_channel_is_one_the_observatory_cannot_read(obs):
    """FIX-V5c (CODEREVIEW_V5_2 6 g): "lane:" and "lane" name no channel - the cannot-read line names them and nothing is watched."""
    NONE = "OBSERVATORY_ON is TRUE and OBS_WATCHLIST names no channel: nothing is watched"
    for x in ("lane:", "lane"):
        core.set_setting("OBS_WATCHLIST", x); p = OBS.schedule_issues(now=NOW)
        assert OBS.channels() == [] and NONE in p and any(f"cannot read ({x!r})" in y for y in p), (x, p)

def test_a_self_check_with_no_room_left_voids_the_week_naming_the_cap(obs, monkeypatch):
    """FIX-V5c (CODEREVIEW_V5_2 5): the second watch of the self-check finds no room - the void names the cap, not "no answer"."""
    calls = []
    def ask(system, prompt, url, seconds=60):
        calls.append(url); return M.parse_json(fakes.fake_sheet(url)), (2.5 if len(calls) == 1 else 2.0)
    monkeypatch.setattr(M, "ask_sheet", ask); monkeypatch.setattr(OBS, "room", lambda st=None, now=None, used=0.0: max(0, int(4.5 - used)))
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); out = OBS.run(Brief())
    assert out.output["pairs"] == 1 and len(calls) == 2, (out.output, calls)
    assert out.output["void"] == "the cap had no room left to watch the twice-watched video again", out.output

def test_a_watched_pair_is_evidence_only_for_rows_whose_questions_it_answered():
    """FIX-V5c (CODEREVIEW_V5_2 3 b, RULINGS_U2j 3): a pair that answered none of a row's trait questions on both sheets is no evidence for it."""
    a = next(x for x in ASP.ASPECTS if any(t["aspect"] == x["id"] for t in ASP.TRAITS)); C = OBS.clean(SHEET)
    qa = {t["q"] for t in ASP.TRAITS if t["aspect"] == a["id"]}
    other = next(q for q in ASP.QUESTIONS if q not in qa and C[q] is not None); mine = next(q for q in sorted(qa) if C[q] is not None)
    def one(q): return json.dumps({k: (C[k] if k == q else None) for k in ASP.QUESTIONS}, sort_keys=True)
    core.store().append(OBS.TAB, [dict(_pair_row("OBP-one", core.iso(NOW - 2 * D), "watched"), sheet_hit=one(other), sheet_sib=one(other))])
    assert ASP.evidence_date(a) is None
    core.store().append(OBS.TAB, [dict(_pair_row("OBP-half", core.iso(NOW - 1 * D), "watched"), sheet_hit=one(mine), sheet_sib=one(other))])
    assert ASP.evidence_date(a) is None
    core.store().append(OBS.TAB, [dict(_pair_row("OBP-mine", core.iso(NOW - 3 * D), "watched"), sheet_hit=one(mine), sheet_sib=one(mine))])
    assert ASP.evidence_date(a) == NOW - 3 * D


# ------------------------------------------------------------------ FIX-V5d: RULINGS_U2k item 8 (8.A, 8.B, 8.C; 8.0 WAITS ON V4c - TYPED_V5)
def test_a_run_whose_every_channel_read_failed_is_not_a_good_run(obs, monkeypatch):
    """RULINGS_U2k 8.A (DQ-A): no channel could be read, no carried pair and room under the cap - the run raises, its session is "failed" and it is
    due again; one channel read with no outlier and one failed is a good run, and so is every read failed with OBS_CAP_INR 0."""
    from whatifs import cli as CLI
    t = [NOW]; _clock(monkeypatch, t); org_on(); core.set_setting("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02"); quiet = []
    def up(chan, yt=None, subs=None, now=None):
        if chan in quiet: return [], None
        raise RuntimeError("planted read failure")
    monkeypatch.setattr(OBS, "uploads", up)
    with pytest.raises(RuntimeError, match=r"could read none of its 2 channel\(s\)"): OBS.run(Brief())
    CLI.research_round(); assert [r["status"] for r in _ses()] == ["failed"] and OBS.due() is True and rows() == []
    quiet.append("UCobs01"); out = OBS.run(Brief()); assert out.output["pairs"] == 0 and out.output["waiting_channels"] == ["UCobs02"]
    quiet.clear(); core.set_setting("OBS_CAP_INR", "0"); out = OBS.run(Brief())
    assert out.output["pairs"] == 0 and out.output["waiting_channels"] == ["UCobs01", "UCobs02"] and rows() == []

def test_a_pair_that_gives_no_answer_twice_is_not_carried_again(obs, monkeypatch):
    """RULINGS_U2k 8.B (DQ-B): a pair whose hit gives no answer is tried in two runs, then never carried again - its sibling is not paid a third
    time; the next run picks a new pair."""
    t = [NOW]; _clock(monkeypatch, t); core.set_setting("OBS_WATCHLIST", ""); core.set_setting("OBS_PAIRS_PER_WEEK", "2")
    dead = next(f"OBP-d{k}" for k in range(64) if int(hashlib.sha1(f"OBP-d{k}".encode("utf-8")).hexdigest(), 16) % 2)          # its first watch is the hit: no self-check on it
    core.store().append(OBS.TAB, [dict(_pair_row("OBP-live", core.iso(NOW - 3 * D)), hit_id="obsHlive", sib_id="obsSlive"),
                                  dict(_pair_row(dead, core.iso(NOW - 2 * D)), hit_id="obsHdead", sib_id="obsSdead")])
    calls = []
    def ask(system, prompt, url, seconds=60):
        calls.append(url); return ({} if url.endswith("=obsHdead") else M.parse_json(fakes.fake_sheet(url))), 0.0
    monkeypatch.setattr(M, "ask_sheet", ask)
    out = OBS.run(Brief()); got = {r["id"]: r["state"] for r in rows()}
    assert got == {"OBP-live": "watched", dead: "unwatched: " + OBS.NO_ANSWER} and out.output["carried"] == 2, got
    t[0] = NOW + D
    with pytest.raises(RuntimeError, match="watched none of its 1 pair"): OBS.run(Brief())
    assert {r["id"]: r["state"] for r in rows()}[dead] == OBS.TWICE == "unwatched twice: " + OBS.NO_ANSWER and OBS.waiting(now=NOW + D) == []
    t[0] = NOW + 2 * D; core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); out = OBS.run(Brief())
    assert out.output["carried"] == 0 and out.output["pairs"] >= 1 and {r["id"]: r["state"] for r in rows()}[dead] == OBS.TWICE, out.output
    assert calls.count("https://www.youtube.com/watch?v=obsSdead") == 2 and calls.count("https://www.youtube.com/watch?v=obsHdead") == 2, calls

@pytest.mark.parametrize("since", ["1h", ""])
def test_the_purge_is_judged_inside_the_grace(obs, since):
    """RULINGS_U2k 8.C (DQ-C): inside the start-up grace, and with ORG_SINCE empty, a row 31 days old that still holds its ids is named."""
    org_on(); core.set_setting("ORG_SINCE", core.iso(NOW - dt.timedelta(hours=1)) if since else "")
    words = f"the organisation is {1 if since else 0} h old on this Sheet: research is judged from {RND.GRACE_H} h"
    assert RND.cadence_issues(now=NOW) == ([], {}, words)
    core.store().append(OBS.TAB, [_pair_row("OBP-late", core.iso(NOW - 31 * D))])
    p, s, na = RND.cadence_issues(now=NOW)
    assert na == "" and s == {} and len(p) == 1 and "OBP-late is 31 days old" in p[0], (p, na)


def test_two_watches_that_share_no_answered_question_do_not_agree():
    """RULINGS_U3v 1 (CODEREVIEW_V5_2 3 a): a question answered on one watch only is a disagreement; one neither watch answered counts for nothing."""
    qs = list(ASP.QUESTIONS); one = {q: None for q in qs}; two = dict(one); one[qs[0]] = "yes"; two[qs[1]] = "yes"
    assert OBS.agree(one, two) < OBS.AGREE_MIN and OBS.agree(one, dict(one)) == 1.0
    assert OBS.agree({qs[0]: "yes", qs[1]: "no"}, {qs[0]: "yes"}) == 0.5      # RUL-MU2fix 31: "either" gives 0.5, the refused "both" gives 1.0


def test_step_13_waits_on_v4c_and_goes_red_the_day_v4c_lands():
    """RULINGS_U2k 8.0, DESIGN_V5 1340-1342 (WAITING ON V4c), RULINGS_U3v 2: while V4c's step 16 is not on the stack nothing reads its names; the day
    it lands (FEATURES_EST_INR among the settings) this is red until step 13's features line is typed ABOVE the guard of schedule_issues."""
    import inspect
    src = inspect.getsource(OBS.schedule_issues); landed = "FEATURES_EST_INR" in core.DEFAULTS
    assert ("RULINGS_U2k 8.0" in src) == landed, "V4c's step 16 is on the stack: type V5 step 13 with RULINGS_U2k 8.0 (row T-V5-13)" if landed else "8.0 typed ahead of V4c"
