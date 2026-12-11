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
# ------------------------------------------------------------------ GAP M6: a re-run brings a closed pull request's card back
# ------------------------------------------------------------------ GAP M7: the fake GitHub cannot say "closed": the rehearsal never walks a card closing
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
