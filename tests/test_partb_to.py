"""TOOLS JOIN PART B, LIST TO (the Fable desk's brief TOOLS_PARTB_LISTS_BRIEF.md): the builds and GitHub's refusals (TO1, TO2), the month's calendar
of Shorts (TO3), the silence path of the ready-Short card end to end (TO6) and contract.run's "never" path (TO7). Offline: fake mode, a fake GitHub
that answers what each test plants; no key, no network."""
import datetime as dt, json, os
import pytest, requests, yaml
from whatifs import core, builds as BLD, governor as G, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = "Show a small countdown clock in the cold open"
UTC = dt.timezone.utc


class _R:
    def __init__(self, body=None, code=200): self._b, self.status_code, self.text = body if body is not None else {}, code, ""
    def json(self): return self._b

def _rows(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind is None or r.get("kind") == kind]
def _card(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
def _age(aid, days):
    """The card was sent `days` ago (its `created`), as the tick that finds it then sees it."""
    core.store().update("Owner_Actions", "id", aid, {"created": core.iso(core.now_utc() - dt.timedelta(days=days))})


@pytest.fixture
def github(monkeypatch):
    """builds in real mode against a fake GitHub: `ans` maps a word of the URL to (body, status code); posts and patches are kept."""
    ans, sent = {}, []
    def pick(url, method):
        for k, v in ans.items():
            if k in url and (len(v) < 3 or v[2] == method): return _R(v[0], v[1])
        return _R({}, 204 if method == "post" else 200)
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/repo")
    monkeypatch.setattr(requests, "get", lambda url, **k: sent.append(("get", url)) or pick(url, "get"))
    monkeypatch.setattr(requests, "post", lambda url, **k: sent.append(("post", url, k.get("json"))) or pick(url, "post"))
    monkeypatch.setattr(requests, "patch", lambda url, **k: sent.append(("patch", url, k.get("json"))) or pick(url, "patch"))
    monkeypatch.setattr(requests, "put", lambda url, **k: sent.append(("put", url)) or pick(url, "put"))
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.set_setting("NOTIFY_NOW_MAX_PER_DAY", "99")
    return ans, sent


# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #7; Duet job 16 M1): a read GitHub refuses is never an open pull request
def test_to2_a_refused_read_of_a_pull_request_is_never_an_open_one_or_a_fork(github):
    ans, sent = github
    ans["/pulls/7"] = ({"message": "Resource not accessible by integration"}, 403)
    with pytest.raises(RuntimeError, match="GitHub said 403"): BLD.pr_state("7")
    ok, msg = BLD.merge_pr("7")
    assert not ok and "another repository" not in msg and "GitHub said 403" in msg and not [s for s in sent if s[0] == "put"], msg
    assert BLD._plain(msg).startswith("GitHub refused it (403")
    BLD.ensure_registered(); aid = BLD.build_ready("7", "feature")
    assert BLD.sweep() == 0 and _card(aid)["status"] == "OPEN"                                                # could not look: the card stays, nothing is closed on a guess

def test_to2_an_empty_answer_is_could_not_read_never_no_pull_request_or_green(github):
    ans, sent = github
    for body in ({}, [], "", {"message": "ok"}):                                         # a token that may not read can be answered 200 with nothing in it
        ans["/pulls/9"] = (body, 200)
        with pytest.raises(RuntimeError, match="could not read pull request #9"): BLD.pr_state("9")
        ok, msg = BLD.merge_pr("9"); assert not ok and "could not read" in msg and not [s for s in sent if s[0] == "put"], msg
    ans["/pulls/9"] = ({"head": {"sha": "abc", "repo": {"full_name": "owner/repo"}}, "state": "open", "merged": False}, 200)
    for body in ({}, {"total_count": 3}):                                                  # check runs that are not there are never "green" nor "pending"
        ans["check-runs"] = (body, 200)
        with pytest.raises(RuntimeError, match="could not read check-runs"): BLD.commit_state("abc")
        with pytest.raises(RuntimeError, match="could not read check-runs"): BLD.pr_state("9")
    ans["check-runs"] = ({"total_count": 0, "check_runs": []}, 200); assert BLD.commit_state("abc") == "pending"      # a commit with no run yet: pending, as GitHub says

def test_to2_refused_check_runs_are_never_pending_for_ever(github):
    ans, _ = github
    ans["/pulls/8"] = ({"head": {"sha": "abc", "repo": {"full_name": "owner/repo"}}, "state": "open", "merged": False}, 200)
    ans["check-runs"] = ({"message": "Bad credentials"}, 401)
    with pytest.raises(RuntimeError, match="GitHub said 401"): BLD.pr_state("8")


# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #7; Duet job 15 F11): a refused start is told ONCE and leaves by itself
def test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts(github):
    ans, sent = github
    ans["special.yml/dispatches"] = ({"message": "Must have admin rights"}, 403, "post")
    assert BLD.dispatch("special.yml", {"kind": "short"}) is False and BLD.dispatch("special.yml", {"kind": "short"}) is False      # two ticks, two refusals
    al = [r for r in _rows("pipeline_stop") if r["dedupe_key"] == BLD.REFUSED_KEY + "special.yml"]
    assert len(al) == 1 and al[0]["status"] == "OPEN", al                                                     # ONE row, never only a WARN line
    t = al[0]["text"]
    assert "GitHub refused to start the job that makes the Shorts and the specials (it answered 403)" in t and "leaves by itself" in t
    assert BLD.dispatch("fix.yml", {"title": "FIX EP1"}) is True                                             # another workflow accepted: this alarm stays
    assert _card(al[0]["id"])["status"] == "OPEN"
    del ans["special.yml/dispatches"]
    assert BLD.dispatch("special.yml", {"kind": "short"}) is True
    c = _card(al[0]["id"]); assert c["status"] == "ANSWERED" and c["answer"] == "done: GitHub accepted the start", c


# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #4; Duet job 16 M8): "expires after 7 days" is what happens
def test_to2_a_merge_card_unanswered_for_7_days_closes_its_change_and_itself(github, setting):
    ans, sent = github
    ans["/pulls/22"] = ({"head": {"sha": "s22", "repo": {"full_name": "owner/repo"}}, "state": "open", "merged": False}, 200, "get")
    ans["check-runs"] = ({"check_runs": [{"name": "guard_and_rehearsal (1)", "status": "completed", "conclusion": "success"}]}, 200)
    BLD.ensure_registered(); aid = BLD.build_ready("22", "feature")
    assert "expires after 7 days" in _card(aid)["default_action"]
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=24 * 3))                                       # not due yet: nothing happens
    assert _card(aid)["status"] == "OPEN" and not [s for s in sent if s[0] == "patch"]
    _age(aid, 7.01); core.store().update("Owner_Actions", "id", aid, {"expires_at": core.iso(core.now_utc() - dt.timedelta(hours=0.24))})      # sent 7.01 days ago: its 7-day window ended a quarter hour ago
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=1))      # 21E under MEND3 M1: one clock - the tick at now + 7 days + 1 h saw a card of 14.05 days (past CARD_OLD_DAYS), so no default ran
    c = _card(aid)
    assert c["status"] == "DEFAULTED" and c["answer"] == "closed after 7 days with no answer: change #22 is not merged", c
    assert [s for s in sent if s[0] == "patch"] == [("patch", "https://api.github.com/repos/owner/repo/pulls/22", {"state": "closed"})]
    assert not [r for r in _rows("build_ready") if r["status"] == "OPEN"]                                    # nothing of it is left on his list

def test_to2_a_tweak_with_red_checks_is_tried_daily_only_inside_its_7_days(github, setting, monkeypatch):
    setting("AUTO_MERGE_TWEAKS_ON", "TRUE")
    BLD.ensure_registered(); aid = BLD.build_ready("21", "tweak")
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (False, f"#{n} not merged: checks are red"))
    monkeypatch.setattr(BLD, "pr_files", lambda n: [{"filename": "whatifs/x.py"}])
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"merged": False, "state": "open", "checks": "red"})
    _age(aid, 1.0); NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))
    c = _card(aid); assert c["status"] == "OPEN" and c["text"].endswith("Not merged yet: a check failed.") and c["expires_at"], c      # tried again in 24 h
    _age(aid, 7.5); NT.expire_defaults(now=core.parse_iso(_card(aid)["expires_at"]) + dt.timedelta(minutes=1))      # DASH1 L: the tick at its own end (days past it with no tick = a card the pause left)
    c = _card(aid); assert c["status"] == "DEFAULTED" and c["answer"].startswith("closed after 7 days with no answer"), c     # never re-fired for ever


# ------------------------------------------------------------------ TO2, M5 (REVIEW1 line 73; Duet job 16 M5): a held tweak stays ONE card, never "ran by default"
def test_to2_m5_a_tweak_that_may_not_merge_by_itself_stays_one_open_card(github, setting, monkeypatch):
    setting("AUTO_MERGE_TWEAKS_ON", "TRUE")
    BLD.ensure_registered(); aid = BLD.build_ready("63", "tweak")
    monkeypatch.setattr(BLD, "pr_files", lambda n: [{"filename": ".github/workflows/pipeline.yml"}])
    merged = []; monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    _age(aid, 1.0); NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))
    cards = _rows("build_ready"); c = _card(aid)
    assert merged == [] and len(cards) == 1, cards                                                           # no second card for one matter
    assert c["status"] == "OPEN" and c["answer"] == "" and c["default_action"] == "waits; expires after 7 days", c
    assert "never merges by itself - tap Merge when you want it live." in c["text"] and c["expires_at"]
    assert "ran by default" not in json.dumps(NT.group_rows("decided"))


# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #8; ruling of his item 630): the repair route can start, on his pay-per-use key
def test_to2_the_repair_job_names_its_repository_and_rests_on_no_subscription():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8"))
    env = wf["jobs"]["repair"]["env"]
    assert env["GH_REPO"] == "${{ github.repository }}" and env["GH_TOKEN"] == "${{ github.token }}" and wf["permissions"]["actions"] == "write"
    text = open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8").read() + open(os.path.join(ROOT, ".github", "workflows", "claude-build.yml"), encoding="utf-8").read()
    assert "CC_OAUTH_TOKEN" not in text and "claude_code_oauth_token" not in text and "anthropic_api_key: ${{ env.ANTHROPIC_KEY }}" in text


# ------------------------------------------------------------------ TO1 (b): no build waits for ever; (g): a held repair's choice at once
def _last_month(k, now):
    """The build waited LAST month: its entry is of that month and its card (sent then) ran its default on the 1st ("built on the 1st")."""
    pm = (now.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    q = BLD.waiting(); q[0]["month"] = pm; core.set_setting("BUILD_WAITING", json.dumps(q))
    for r in _rows("build_wait"): core.store().update("Owner_Actions", "id", r["id"], {"status": "DEFAULTED", "answer": "built on the 1st", "dedupe_key": f"build_wait|{k}|{pm}"})

def _month_short_by_a_little(setting):
    setting("SHORTS_PER_MONTH", "9"); setting("BUILDS_ON", "TRUE")                                          # the month's videos leave the build only the maintenance part
    setting("BUDGET_FLOOR_INR", "6000"); setting("BUDGET_CEILING_INR", "6000")      # JOINB (TO x M): under M's split 10 Shorts at Rs 6,370 left Rs 200 (the build started); at Rs 6,000 with 11 the room is Rs 119 and a budget under M's ceiling Rs 6,375 holds it - set at the join
    # JOB 30 E4 (a dollar is Rs 117, not 99): the same month is 9 Shorts - the room is Rs 121, a build is Rs 175.50 and a budget of Rs 6,100 holds it (with 11, or 10, no budget up to Rs 6,375 does)

def test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it(github, setting, clock):      # THE ONE PR (13 Dec): the clock held - the room grows as the month runs out (red from 13 Dec ~05 UTC)
    ans, sent = github; _month_short_by_a_little(setting)
    assert not BLD.request_build(SPEC, "tweak") and len(_rows("build_wait")) == 1
    k = BLD._key({"spec": SPEC, "kind": "tweak"}); now = core.now_utc(); _last_month(k, now)
    assert BLD.start_waiting(now) == []                                                                      # the 1st: the door still refuses
    again = [r for r in _rows("build_wait") if r["dedupe_key"] == f"build_wait|{k}|{now:%Y-%m}"]
    assert len(again) == 1, _rows("build_wait")
    c = again[0]; btn = json.loads(c["buttons"]); y = BLD.holds_at(BLD.est_inr(), G.build_room_inr())
    assert y and y <= G.cells_most_inr() and btn == [[f"Set {y:,}", f"BUDGETSET {y} {k}"], ["Drop it", f"DROP {k}"]], btn      # JOINB: M's one ceiling (the cell ELEVEN_BUDGET_OFFER_INR is gone with the money list, h8; pin moved BY DESIGN at the join)
    assert "could not be built on the 1st either" in c["text"] and f"A budget of Rs {y:,} would; Set makes it your budget for this month and every month after, until you change it." in c["text"] and "If you do nothing, it is dropped." in c["text"]
    assert c["default_action"] == "dropped: it is not built" and c["expires_at"]
    said = NT.answer(c["id"], f"BUDGETSET {y} {k}")                                                           # his one tap: the budget, then the build at once
    assert said == f"the month's budget is Rs {y:,}; the build started", said      # UPDATE2 D10: no "Done: done:"
    assert G.cap_inr() - G.breakout_fund_inr() == y and [s for s in sent if s[0] == "post" and "claude-build.yml" in s[1]] and BLD.waiting() == []

def test_to1b_his_silence_on_the_second_months_card_drops_the_build(github, setting, clock):      # THE ONE PR (Duet 21A): the clock held (as to1b)
    _month_short_by_a_little(setting); setting("SHORTS_PER_MONTH", "40")                                     # no budget inside Rs 6,350 holds it
    assert not BLD.request_build(SPEC, "tweak")
    k = BLD._key({"spec": SPEC, "kind": "tweak"}); now = core.now_utc(); _last_month(k, now)
    BLD.start_waiting(now)
    c = next(r for r in _rows("build_wait") if r["dedupe_key"] == f"build_wait|{k}|{now:%Y-%m}")
    assert json.loads(c["buttons"]) == [["Drop it", f"DROP {k}"]] and "No budget up to Rs 6,375 holds it this month." in c["text"]      # JOINB: Rs 6,375, M's one ceiling (was Rs 6,350, the removed cell; pin moved BY DESIGN at the join)
    NT.expire_defaults(now=now + dt.timedelta(hours=BLD.AGAIN_CARD_H + 1))
    c = _card(c["id"]); assert c["status"] == "DEFAULTED" and c["answer"] == "dropped: it is not built" and BLD.waiting() == [], c
    assert BLD.start_waiting(BLD._first_of_next_month(now) + dt.timedelta(days=1)) == []                      # never a third month

def test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once(github, setting, clock):      # THE ONE PR: the clock held (as to1b)
    _month_short_by_a_little(setting)
    assert not BLD.request_build("REPAIR. a traceback", "repair")
    c = _rows("build_wait")[0]; k = BLD._key({"spec": "REPAIR. a traceback", "kind": "repair"}); y = BLD.holds_at(BLD.est_inr(), G.build_room_inr(repair=True), True)
    assert y and json.loads(c["buttons"]) == [[f"Set {y:,}", f"BUDGETSET {y} {k}"], ["Wait for the 1st", f"WAIT1ST {k}"]], c["buttons"]
    assert c["default_action"] == "built on the 1st" and f"A budget of Rs {y:,} would, and it starts at once; Set makes it your budget for this month and every month after, until you change it." in c["text"]

def test_to1_the_budget_said_really_holds_the_build(setting, clock):      # THE ONE PR: the clock held (as to1b)
    """holds_at is read on the safe side: with the budget it names, the door (governor.build_room_inr) holds the build."""
    _month_short_by_a_little(setting); est = BLD.est_inr()
    y = BLD.holds_at(est, G.build_room_inr()); assert y and G.build_room_inr() < est
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): core.set_setting(k, str(y))
    assert G.build_room_inr() >= est and BLD.holds_at(est, G.build_room_inr()) is None                       # held now: nothing more to ask


# ------------------------------------------------------------------ TO3 (REVIEW1 line 57; Duet job 14 F3): a calendar month makes its 12 Shorts
@pytest.fixture
def clock():
    """The ONE clock every module reads (core.now_utc - every `from whatifs.core import now_utc` holds the same function) is moved by the test: its
    code is swapped for one that reads core._to_clock (a name of this test only) and put back after it."""
    t = [dt.datetime(2026, 12, 12, 0, 7, tzinfo=UTC)]
    was = core.now_utc.__code__
    core._to_clock = lambda: t[0]
    core.now_utc.__code__ = (lambda: _to_clock()).__code__      # noqa: F821 - resolved in core's globals, where the fixture put it
    assert core.now_utc() == t[0]
    yield t
    core.now_utc.__code__ = was
    del core._to_clock

def _shipped_cadence(*keys):
    from tests.conftest import OLD_CLIPS, OLD_MOTION, OLD_SIGHTS
    for k in ("SHORTS_PER_WEEK", "SHORTS_TRACK_ON", "SHORTS_START_HOUR_IST", "SHORTS_NEED_MASTERS", "MAKEUP_ON") + keys: core.set_setting(k, core.DEFAULTS[k][0])
    if "SPLIT_ON" in keys:                                                                                       # the month's money as shipped: a Short at today's prices
        for k in list(OLD_CLIPS) + list(OLD_MOTION) + list(OLD_SIGHTS): core.set_setting(k, core.DEFAULTS[k][0])
    core.set_setting("SHORTS_PER_MONTH", "12")                                                                 # his plan (the live Sheet holds 12)

def _walk(clock, start, end, step_min=30):
    """The tick's clock walked from `start` to `end`: whenever a Short is due, one is made 40 minutes later (as special.yml makes it). Returns the times."""
    from whatifs import shorts2 as SH
    out = []; clock[0] = start; n = 0
    while clock[0] < end:
        if SH.due(clock[0]):
            t = clock[0] + dt.timedelta(minutes=40); n += 1; out.append(t)
            core.store().append("Specials", [{"kind": "short", "id": f"SH{t:%Y%m%d%H%M}", "ts": core.iso(t), "made": core.iso(t), "status": "POSTED", "yt_id": f"y{n}"}])
        clock[0] += dt.timedelta(minutes=step_min)
    return out

def _by_month(times):
    import collections
    return collections.Counter(t.strftime("%Y-%m") for t in times)

def test_to3_a_28_day_february_makes_its_12_after_a_january_of_12(clock):
    """Duet's finding (job 14 F3), re-typed: the 3-in-any-7-days rule carried January's last Shorts into February's first days, and February made 11."""
    _shipped_cadence("SPLIT_ON")
    made = _by_month(_walk(clock, dt.datetime(2027, 1, 1, 0, 7, tzinfo=UTC), dt.datetime(2027, 3, 1, tzinfo=UTC)))
    assert made["2027-01"] == 12 and made["2027-02"] == 12, made

def test_to3_every_month_of_a_year_makes_its_12_never_by_a_burst_and_the_push_ends_on_1_feb(clock):
    """THE RULING: a calendar month makes its 12 - never fewer, never by a burst on its last days - proven for a year of months from the push (5 a week
    to 31 Jan, his item 640) through its end on 1 Feb to December 2027. The month's money is not what is proven here (SPLIT_ON off: its own tests)."""
    _shipped_cadence(); core.set_setting("SPLIT_ON", "FALSE")
    core.set_setting("PUSH_ON", "TRUE"); core.set_setting("PUSH_UNTIL", "2027-01-31")
    times = _walk(clock, dt.datetime(2026, 12, 12, 0, 7, tzinfo=UTC), dt.datetime(2028, 1, 1, tzinfo=UTC), step_min=60)
    made = _by_month(times); from whatifs import push as PU; w = PU.week_rate(dt.datetime(2027, 1, 15, tzinfo=UTC))      # P4: January's dated rate (6)
    assert made["2027-01"] == 27 and w == 6, made      # 25 Dec 2026: the code no longer decides 23 or 27 - the rate's sum, ceil(6 x 31 / 7)
    assert all(made[f"2027-{m:02d}"] == 12 for m in range(2, 13)), made                                         # every month after the push: its 12, February first
    after = [t for t in times if t >= dt.datetime(2027, 2, 1, tzinfo=UTC)]
    gaps = [(b - a).total_seconds() / 3600 for a, b in zip(after, after[1:])]
    assert min(gaps) >= 48, min(gaps)                                                                           # never two Shorts closer than the cadence's gap - the turn included
    for t in after:                                                                                             # never a burst: at most 3 of a month in any 7 days, at most 4 across a turn (the 48-hour gap's most)
        inside = [x for x in after if 0 <= (t - x).total_seconds() < 7 * 86400]
        assert len([x for x in inside if x.month == t.month]) <= 3 and len(inside) <= 4, (t, inside)
    for m in range(2, 13):                                                                                       # nor on the last days: the month's 12th is made by its 27th
        last = max(t for t in after if t.month == m and t.year == 2027)
        assert last.day <= 27, (m, last)


# ------------------------------------------------------------------ TO7 (TOOLS_V_RESULT line 121): contract.run's "never" path writes N/A with part=True
def test_to7_a_check_a_format_never_has_is_never_read_as_one_that_could_not_look():
    """contract.run writes a device a format NEVER has (formats.rule 'never') as N/A with part left True (no "part": False on the row). The one reader
    that keeps a video on a row that is not PASS - shorts2._not_checked - skips it by ROLES B1's prefix ("not part of format", contract.RECORD_NOTE);
    the one expression that holds a long video (contract.failed) reads FAIL only. Proven on the rows contract.run really writes."""
    from whatifs import contract as CON, formats as FMT, shorts2 as SH
    devices = [p for fid, stg, p, w in CON.FEATURES if fid in FMT.DEVICES]
    res = CON.run("script", {"d": {"format": "F3"}}, "EP209912120000", write=False, only=devices)
    rows = res["rows"]
    assert rows and all(r["status"] == CON.NA and "part" not in r and r["evidence"] == f"not part of format F3 ({FMT.name('F3')})" for r in rows), rows      # N/A, part=True
    assert res["ok"] and res["failed"] == [] and CON.failed(rows) == []                                        # holds no video
    passed = {"ok": True, "failed": [], "rows": [{"feature": "short_look", "status": CON.PASS, "evidence": "ok"}]}
    assert SH._not_checked([{"ok": True, "failed": [], "rows": rows}, passed]) == ""                           # B1's prefix covers it: never "could not look"
    blind = [dict(rows[0], evidence="the judge did not answer")]                                               # the same row with any other words keeps the Short
    assert SH._not_checked([{"ok": True, "failed": [], "rows": blind}, passed]) == f"not every check ran and passed ({rows[0]['feature']})"


# ------------------------------------------------------------------ TO6: THE SILENCE PATH OF THE READY-SHORT CARD, END TO END - approve never stubbed
@pytest.fixture
def ready(monkeypatch, setting):
    """A real offline Short (shorts2.run: written, voiced, judged, made, both gates run) with the switches as shipped for his eye and Publishing; the
    uploads that really leave for each platform are counted (publish's own fakes). Returns make(sid, first_n) -> (sid, counts, his card)."""
    from whatifs import publish as PUB
    from tests.test_v12_release import _short, _count
    PUB.FAKE_FAULTS.clear()
    for k in ("SHORT_EYE_ON", "SHORT_EYE_WAIT_H", "RELEASE_SHEET_ON", "TWO_SCREENS_ON", "OWNER_VERDICT_ON"): setting(k, core.DEFAULTS[k][0])
    n = _count(monkeypatch)
    def make(sid, first_n="0"):
        r = _short(monkeypatch, setting, sid, review=first_n, now=core.now_utc())      # THE CALENDAR (22 Dec 2026): made at this very moment, never on a fixed day - a Short older than 14 days is not posted by his silence (specials._ready_silence)
        return r["id"], n, [x for x in _rows("special_ready") if x.get("episode_id") == r["id"]]
    yield make
    PUB.FAKE_FAULTS.clear()

def _sp(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def _release_rows(sid): return [(r["feature"], r["status"]) for r in core.store().rows("Feature_Ledger") if r.get("episode_id") == sid and r.get("stage") == "release"]
NONE = {"youtube": 0, "instagram": 0, "facebook": 0}
ONE = {"youtube": 1, "instagram": 1, "facebook": 1}

def test_to6_his_silence_posts_a_checked_short_only_through_the_release_gate(ready):
    from whatifs import release as REL
    sid, n, card = ready("SHTO601")
    assert len(card) == 1 and json.loads(card[0]["buttons"]) == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]], card
    assert "If you do nothing for 24 hours it is posted by your silence" in card[0]["text"]
    assert _sp(sid)["status"] == "AWAITING_APPROVAL" and _sp(sid)["checks"] == "pass" and n == NONE and REL.records(sid) == []      # nothing is out before his 24 hours
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=23)); assert n == NONE
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))                                           # 24 hours pass: the default runs approve, the real one
    row = _sp(sid); c = _card(card[0]["id"])
    assert n == ONE and row["status"] == "POSTED" and row["yt_id"] and row["ig"] and row["fb"], (n, row)
    assert _release_rows(sid) == [("release_sheet", "PASS")]                                                   # the release gate ran and its sheet passed
    assert ("D8", "release_gate", "ok") in [(s["dept"], s["trigger"], s["status"]) for s in core.store().rows("Sessions") if s.get("episode_id") == sid]
    assert c["status"] == "DEFAULTED" and c["answer"] == c["default_action"], c                                # "Decided for you" says what his silence really did
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=3)); REL.settle(); assert n == ONE               # never twice

def test_to6_a_short_whose_record_lost_its_pass_is_not_posted_by_silence(ready):
    sid, n, card = ready("SHTO602")
    core.store().update("Specials", "id", sid, {"checks": ""})                                                 # the release rule is asked at the moment of release
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))
    assert n == NONE and _sp(sid)["status"] == "AWAITING_APPROVAL" and _card(card[0]["id"])["answer"] == f"not posted: {sid} has no check on record"

def test_to6_the_first_three_shorts_wait_72_hours_for_his_eye(ready):
    sid, n, card = ready("SHTO603", first_n="3")
    assert len(card) == 1 and "If you do nothing for 24 hours" in card[0]["text"], card      # JOB 54 item 2: the first ones wait SHORT_EYE_WAIT_H like the rest (was 72 hours)
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=23)); assert n == NONE and _sp(sid)["status"] == "AWAITING_APPROVAL"
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25)); assert n == ONE and _sp(sid)["status"] == "POSTED" and _release_rows(sid) == [("release_sheet", "PASS")]

def test_to6_dont_publish_posts_nothing_anywhere_and_the_month_makes_its_count_without_it(ready, setting):
    from whatifs import release as REL, specials as SP, shorts2 as SH, makeup as MU
    setting("MAKEUP_ON", "TRUE")
    sid, n, card = ready("SHTO604")
    said = NT.answer(card[0]["id"], f"SPECIAL STOP {sid}", who="dash")
    row = _sp(sid); assert row["status"] == "HELD (his word: not published)" and SH._kept(row) and SH._refused(row), (said, row)
    for h in (25, 24 * 3, 24 * 30):                                                                           # every road that could post it, at every later time
        NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=h)); SP.ready_sweep(); REL.settle()
    assert n == NONE and REL.records(sid) == [] and not _sp(sid).get("yt_id"), (n, REL.records(sid))           # posts nothing anywhere
    t = core.parse_iso(row["ts"]); mk = t.strftime("%Y-%m")
    assert SH.made_this_month(t) == 0 and MU.short_lost(mk) == 0                                               # it costs the month no Short, and it is never made again
    due, why = SH.cadence(t + dt.timedelta(hours=SH.HELD_WAIT_H - 1)); assert not due and why.startswith("a Short was held or failed"), why
    assert SH.cadence(t + dt.timedelta(hours=SH.HELD_WAIT_H + 1)) == (True, "")                                # the month's next Short comes a day later, through every door


# ------------------------------------------------------------------ TO4 h1: a refused merge is one ledger row per reason, never one per tick
def test_to4_h1_a_merge_refused_for_the_same_reason_is_one_ledger_row_until_the_reason_changes(monkeypatch, setting):
    from whatifs.org import execute as EXE, memos as MEM
    from tests.test_mend2_11dec import _code_ticket, _NEW_TEST
    said = {"msg": "#41 not merged: GitHub said 405: Base branch was modified"}
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": True)
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (False, said["msg"]))
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"checks": "green", "merged": False, "head": "h1", "state": "open", "merge_sha": "", "cross": False})
    monkeypatch.setattr(BLD, "pr_files", lambda n: [dict(_NEW_TEST)]); monkeypatch.setattr(BLD, "commit_state", lambda sha: "pending")
    monkeypatch.setenv("GH_REPO", "owner/repo")
    t1 = _code_ticket("D12", "Add a sound check for the pause before a punchline"); EXE.apply(MEM.get(t1["id"]))
    BLD.build_ready("41", "feature", "", EXE._get(t1["id"], core.store())["request_id"])
    T = core.now_utc()
    def failed(): return [r["note"] for r in core.store().rows("Lever_Changes") if r["ticket_id"] == t1["id"] and r["action"] == "merge_failed"]
    for h in range(4): EXE.engine_tick(now=T + dt.timedelta(hours=h))
    assert failed() == [said["msg"]], failed()                                           # four passes of the tick, one row
    said["msg"] = "#41 not merged: GitHub said 409: Head branch was modified"
    for h in range(4, 6): EXE.engine_tick(now=T + dt.timedelta(hours=h))
    assert failed() == ["#41 not merged: GitHub said 405: Base branch was modified", said["msg"]], failed()      # a new reason is a new row


# ------------------------------------------------------------------ TO5: the parts rule never ships as a namesake (item 636)
def test_to5_the_parts_rule_ships_off_while_research_the_part_it_would_weigh_is_untraced():
    from whatifs.org import earn as EARN
    if EARN.part("D2")["state"] != "traced":                          # today it could judge only the Librarian (Rs 0) and the takeaways (Rs 0, no switch)
        assert core.DEFAULTS["PARTS_EARN_ON"][0] == "FALSE", core.DEFAULTS["PARTS_EARN_ON"][0]


# ------------------------------------------------------------------ TO4: the Showrunner's stale lines; the unread HUMOUR_SHARE row on his Sheet
def test_to4_the_showrunner_reads_no_second_ending_and_no_second_humour_count_inside_a_format():
    import inspect
    from whatifs import room as R, formats as FMT
    from whatifs.data import STRATEGIES
    defs = {"S6_question_chain": STRATEGIES["story"]["S6_question_chain"], "medium": STRATEGIES["humour"]["medium"]}
    drawn = {"story": "S6_question_chain", "humour": "medium"}
    for f in ("F1", "F2", "F3"):
        with FMT.using(f): got = R.showrunner_defs(drawn, defs)
        assert "Final answer loops to the first" not in got["story"] and "max 3" not in got["humour"] and got["humour"].startswith("Cold-open aside"), (f, got)
    with FMT.using(""): assert R.showrunner_defs(drawn, defs) == {k: defs[v] for k, v in drawn.items()}      # no format: byte for byte as before
    assert "defs=_j(showrunner_defs(draw[\"strategies\"], ctx[\"defs\"]))" in inspect.getsource(R.scout_and_pick)


def test_to4_the_humour_share_row_no_code_reads_is_marked_retired_on_his_sheet_once():
    from whatifs import manage as MG
    st = core.store(); st.append("Settings", [{"key": "HUMOUR_SHARE", "value": "20", "note": "the share of wit"}])
    assert "HUMOUR_SHARE" not in core.DEFAULTS
    assert MG.retired_marks(st) == ["HUMOUR_SHARE"] and MG.retired_marks(st) == []
    row = next(r for r in st.rows("Settings") if r.get("key") == "HUMOUR_SHARE")
    assert row["value"] == "20" and row["note"].startswith("RETIRED: MEND2 M2 ruling 4")       # his value stays as he last saw it


# ------------------------------------------------------------------ TO1 (c, d, g): free money first, the maintenance part last; a repair has no upper stop
def _a_month_with_free_money(setting):
    setting("SHORTS_PER_MONTH", "4"); setting("BUILDS_ON", "TRUE")
    sp = G.split(); free = sp["free_inr"] - max(0, sp["plan"] - sp["fit"]) * sp["short_inr"]
    assert free > 2 * BLD.est_inr(), sp                                                    # the month's videos leave room beside them
    return free

def test_to1c_a_build_is_paid_from_the_free_money_first_and_the_maintenance_part_stays_whole(github, setting):
    free = _a_month_with_free_money(setting); whole = core.S("BUDGET_MAINT_RESERVE_INR", float)
    fit, can = G.split()["fit"], G.can_start_episode()[0]
    assert BLD.request_build("Show a small countdown clock in the cold open", "tweak") and G.builds_spent_inr() == pytest.approx(BLD.est_inr())
    assert G.build_reserve_used_inr() == 0.0                                               # the free money paid it
    sp = G.split(); assert sp["fit"] == fit and G.can_start_episode()[0] == can              # no video of the month lost a rupee it needs
    left = sp["free_inr"] - max(0, sp["plan"] - sp["fit"]) * sp["short_inr"]
    assert left == pytest.approx(free - BLD.est_inr(), abs=1.0)
    assert G.build_room_inr(repair=True) >= whole                                          # the maintenance part waits whole for a repair

def test_to1c_the_maintenance_part_pays_only_what_the_free_money_could_not(setting):
    setting("SHORTS_PER_MONTH", "40")                                                       # no free money: the plan is more than fits
    core.cost(G.BUILD_ITEM, "anthropic", 1, 0.5, "build", role=G.BUILD_ITEM, basis="estimate"); core.flush_costs()
    assert G.build_reserve_used_inr() == pytest.approx(G.builds_spent_inr())               # all of it on the maintenance part, as before

def test_to1dg_two_repairs_in_one_month_both_start(github, setting):
    _a_month_with_free_money(setting)
    assert BLD.request_build("REPAIR. the Shorts job stops: a traceback in shorts2", "repair")
    assert BLD.request_build("REPAIR. the tick stops: a traceback in manage", "repair")
    assert G.builds_spent_inr() == pytest.approx(2 * BLD.est_inr()) and 2 * BLD.est_inr() > core.S("BUILDS_MONTH_INR", float)      # past the Rs 200 stop
    assert _rows("build_wait") == [] and BLD.waiting() == []


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
