"""JOB 16 (the settled sweep), HIS OWN CASE: "when i closed the merge jobs from claude code, it appeared on dashboard and ... it was never auto
cleared from dashboard or whatsapp". Every pull request whose checks pass gets a Merge card (manage.pr_ready, from checks.yml's ready_mail job;
builds.build_ready, from claude-build.yml). The card is meant to live exactly as long as its pull request is open (builds.sweep, every tick).
These tests show where that breaks. GitHub is never called: its answers are stand-ins (builds.pr_state, or a stub of `requests`)."""
import datetime as dt, os, yaml
import pytest
from whatifs import core, notify as NT, dash as DS
from tests.test_duet_settled_faces import live, row, faces, counts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Resp:
    def __init__(self, code, body): self.status_code, self._b, self.text = code, body, str(body)
    def json(self): return self._b


def _open_merge_rows(n):
    return [r for r in NT.open_rows() if r.get("kind") == "build_ready" and f"#{n}" in str(r.get("text") or "")]


# ------------------------------------------------------------------ GAP M1: a refused GitHub read is taken for "still open" - the card stays for ever, silently
def test_gap_m1_a_github_read_the_token_may_not_make_is_never_taken_for_an_open_pull_request(monkeypatch, setting):
    """builds.pr_state (whatifs/builds.py:56-65, the read at :61) reads GET /pulls/<n> and never looks at the status code: a 403 "Resource not accessible by
    integration" (the tick's token has no pull-requests permission, GAP M2), a 401 (GH_MERGE_TOKEN expired) or a 404 comes back as
    {"merged": False, "state": ""} - exactly what an OPEN pull request looks like to builds.sweep (builds.py:122-134). The card then stays on every
    face for ever and nothing is logged. MUST CHANGE: builds.py:61 (a reply >= 300 is "not read": raise, so the sweep's own 'GitHub not read'
    branch logs it), and builds.py:130-133 must tell him once when the cards cannot be checked."""
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    aid = BD.build_ready("51", "feature")
    import requests
    monkeypatch.setattr(BD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/reality-engine")
    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp(403, {"message": "Resource not accessible by integration"}))
    try: s = BD.pr_state("51")
    except Exception: s = None
    assert s is None or s.get("unread"), f"a 403 from GitHub was read as a pull request: {s}"


def test_gap_m2_the_tick_that_sweeps_merge_cards_holds_a_token_that_may_read_pull_requests():
    """pipeline.yml's tick job (the job that runs builds.sweep every 30 minutes, manage.py:352 and :406) gives its token only
    `contents: read` and `actions: write` (.github/workflows/pipeline.yml:13-15). builds._h (builds.py:9-10) uses GH_MERGE_TOKEN when the owner
    set that optional secret, else this token - which GitHub refuses on GET /pulls/<n>. MUST CHANGE: pipeline.yml:13-15 (add `pull-requests: read`
    to the tick job) - then the sweep reads GitHub whether or not GH_MERGE_TOKEN exists or has expired."""
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8"))
    perms = (wf.get("jobs", {}).get("tick", {}) or {}).get("permissions", {}) or {}
    assert str(perms.get("pull-requests") or "") in ("read", "write"), f"the tick's token may not read pull requests: {perms}"


# ------------------------------------------------------------------ GAP M3 / M4: a Merge or Reject tap on a pull request GitHub already closed or merged
def test_gap_m3_merge_on_a_pull_request_already_closed_on_github_answers_already_closed_and_merges_nothing(monkeypatch, setting):
    """An old Merge button (dashboard MERGE|<n>, WhatsApp, the e-mail's link) on a pull request he already closed on GitHub: builds.merge_pr
    (builds.py:67-77) reads `merged` and `checks` but never `state`. Fake mode then answers "merged #52 (fake)"; real mode asks GitHub to merge a
    closed pull request and answers "#52 is not merged: GitHub refused it ... - the card stays open" although no card is open. MUST CHANGE:
    builds.py:67-70 (state "closed" -> "already closed on GitHub, nothing merged") and builds.tap (builds.py:112-120: the plain "already done")."""
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    BD.build_ready("52", "feature")
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": False, "state": "closed", "checks": "green", "cross": False})
    assert BD.sweep() == 1 and not _open_merge_rows(52)
    ok, note = DS.route("MERGE|52")
    assert "closed" in note.lower() and "merged #52" not in note and "card stays open" not in note, note
    assert not _open_merge_rows(52)


def test_gap_m3b_the_same_tap_in_real_mode_says_the_card_stays_open_when_no_card_is_open(monkeypatch, setting):
    from whatifs import builds as BD
    import requests
    live(monkeypatch, setting); BD.ensure_registered()
    BD.build_ready("53", "feature")
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": False, "state": "closed", "checks": "green", "cross": False})
    assert BD.sweep() == 1
    monkeypatch.setattr(BD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/reality-engine")
    monkeypatch.setattr(requests, "put", lambda *a, **k: _Resp(405, {"message": "Pull Request is not mergeable"}))
    ok, note = DS.route("MERGE|53")
    assert "card stays open" not in note and "closed" in note.lower(), note


def test_gap_m4_reject_on_a_pull_request_already_merged_on_github_answers_already_merged(monkeypatch, setting):
    """Reject on a merged pull request: builds.close_pr (builds.py:79-83) is called without reading the state; fake mode answers "closed #54"
    (a merged change is never closed), real mode gets GitHub's 422. MUST CHANGE: builds.tap (builds.py:112-120) reads pr_state first."""
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    BD.build_ready("54", "feature")
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": True, "state": "closed", "checks": "green", "cross": False})
    assert BD.sweep() == 1
    ok, note = DS.route("REJECT|54")
    assert "already merged" in note.lower() and "closed #54" not in note, note


# ------------------------------------------------------------------ GAP M5: a held tweak leaves TWO rows for one pull request, one saying it merged
def test_gap_m5_a_tweak_that_may_not_merge_by_itself_is_one_card_and_never_reads_ran_by_default_auto_merge(monkeypatch, setting):
    """builds._on_default (builds.py:160-181): a tweak whose diff touches a guarded file is not merged; a SECOND card (key build|<n>|held) is
    sent and the first is left DEFAULTED with the answer "auto-merge after 24 h green" - so "Decided for you" says "ran by default: auto-merge
    after 24 h green" for a change that was NOT merged, beside a "Needs you" card for the same pull request. MUST CHANGE: builds.py:167-172
    (write the outcome on the card - NT.outcome - or keep the one card open with the reason, as _keep_open does for a refused merge)."""
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    aid = BD.build_ready("55", "tweak")
    monkeypatch.setattr(BD, "pr_files", lambda n: [{"filename": ".github/workflows/pipeline.yml"}])
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))
    open_ = [r["id"] for r in _open_merge_rows(55)]
    said = [d for d in DS._decided_two() if "#55" in str(d.get("title")) or "#55" in str(d.get("why"))]
    assert not [d for d in said if "auto-merge" in str(d.get("default_label"))], f"the dashboard says it merged by itself: {said}"
    assert len(open_) + len(said) == 1, f"one pull request stands as {len(open_)} open card(s) and {len(said)} 'decided' row(s): {open_}, {said}"


# ------------------------------------------------------------------ GAP M6: a re-run brings a closed pull request's card back
def test_gap_m6_a_rerun_of_the_checks_on_a_closed_pull_request_never_brings_its_card_back(monkeypatch, setting):
    """manage.pr_ready (manage.py:624-637, checks.yml's ready_mail job) sends a Merge card for whatever PR_NUMBER it is given, without reading the
    pull request: a re-run of an old Checks run, after he closed the pull request and the sweep closed its card, sends a NEW open card (send only
    dedupes against OPEN rows, notify.py:182-183). builds.build_ready (builds.py:183-196, claude-build.yml) does the same. MUST CHANGE:
    manage.py:633-636 and builds.py:192-196 read builds.pr_state first and send nothing for a merged or closed pull request."""
    from whatifs import builds as BD, manage as MG
    live(monkeypatch, setting); BD.ensure_registered()
    monkeypatch.setenv("GH_REPO", "owner/reality-engine"); monkeypatch.setenv("PR_NUMBER", "56")
    monkeypatch.setenv("PR_TITLE", "A change from Claude Code"); monkeypatch.setenv("PR_URL", "https://github.com/owner/reality-engine/pull/56")
    MG.pr_ready()
    assert len(_open_merge_rows(56)) == 1
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": False, "state": "closed", "checks": "green", "cross": False})
    assert BD.sweep() == 1 and not _open_merge_rows(56)
    MG.pr_ready()                                                                            # the Checks run of #56 re-run from the Actions page
    assert not _open_merge_rows(56), f"the closed pull request #56 is back on his list: {_open_merge_rows(56)}"
    assert counts()["needs"] == 0, counts()


# ------------------------------------------------------------------ GAP M7: the fake GitHub cannot say "closed": the rehearsal never walks a card closing
def test_gap_m7_the_offline_github_remembers_a_close_and_a_merge(monkeypatch, setting):
    """In fake mode builds.pr_state (builds.py:59) answers "open, green" for EVERY pull request, whatever close_pr or merge_pr were told: no
    offline run (the rehearsal, tools/sweep.py) can ever show a Merge card leaving by the sweep - the very road his complaint is about. MUST CHANGE:
    builds.py:59, :73 and :80 - a stand-in that remembers what was merged or closed (as publish.FAKE_FAULTS does for the platforms)."""
    from whatifs import builds as BD
    live(monkeypatch, setting)
    assert BD.close_pr("57") is True
    assert str(BD.pr_state("57").get("state")) == "closed", BD.pr_state("57")
    ok, _m = BD.merge_pr("58")
    assert ok and BD.pr_state("58").get("merged") is True, BD.pr_state("58")


# ------------------------------------------------------------------ GAP M8: the card says "it closes after 7 days"; it never does
def test_gap_m8_a_merge_card_never_promises_a_close_it_does_not_make(monkeypatch, setting):
    """manage.pr_ready (manage.py:636) and builds.build_ready (builds.py:194) write "it waits; it closes after 7 days" / "waits; expires after
    7 days" on the card; at its expiry builds._on_default (builds.py:177-181) keeps it open with NO clock while the pull request is open (K12).
    Eight days on, WhatsApp's list and the dashboard still say "If you do nothing: it waits; it closes after 7 days". MUST CHANGE: the default's
    words at manage.py:636 and builds.py:194 (e.g. "it waits while the pull request is open"), or builds.py:181 rewrites them when it drops the clock."""
    from whatifs import builds as BD, manage as MG
    live(monkeypatch, setting); BD.ensure_registered()
    monkeypatch.setenv("GH_REPO", "owner/reality-engine"); monkeypatch.setenv("PR_NUMBER", "59")
    MG.pr_ready()
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=8))
    r = _open_merge_rows(59)
    assert r, "the card of an open pull request is gone"
    assert "7 days" not in str(r[0].get("default_action")), f"open after 8 days, still saying: {r[0].get('default_action')!r}"
