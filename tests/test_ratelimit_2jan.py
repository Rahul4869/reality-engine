"""2 January 2027: GitHub refused our account for an hour because too much had been asked. The pipeline asks again with the job's own key and at its next run, and never tells him that a key has run out. No network."""
import pytest
import requests

from whatifs import builds as B, core


class Answer:
    def __init__(s, code, text="", left=None): s.status_code, s.text, s.headers = code, text, {} if left is None else {"x-ratelimit-remaining": left}


LIMIT = Answer(403, "API rate limit exceeded for user ID 1"); SPENT = Answer(429, "", "0"); WRONG = Answer(403, "Resource not accessible by personal access token", "4000"); TAKEN = Answer(204)


@pytest.fixture
def asked(monkeypatch):
    keys, say = [], []
    monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "_his_key", lambda: None); monkeypatch.setenv("GH_MERGE_TOKEN", "his-merge-key"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "the-jobs-own-key"); monkeypatch.setenv("GH_REPO", "a/b")
    def post(url, headers=None, **k): keys.append(headers["Authorization"]); return say.pop(0)
    monkeypatch.setattr(requests, "post", post); return keys, say


def cards(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(B.REFUSED_KEY) and str(r.get("status") or "").upper() in ("OPEN", "")]


def test_what_is_the_limit_and_what_is_a_wrong_key(): assert [B.busy(r) for r in (LIMIT, SPENT, WRONG, Answer(401, "Bad credentials"), TAKEN)] == [True, True, False, False, False]


@pytest.mark.parametrize("no", [LIMIT, SPENT])
def test_the_jobs_own_key_is_asked_at_once(asked, no):
    keys, say = asked; say += [no, TAKEN]; assert B.dispatch("tick.yml", {}) is True and keys == ["Bearer his-merge-key", "Bearer the-jobs-own-key"] and not cards()


def test_once_is_no_alarm_the_second_in_a_row_says_it_passes_and_names_no_key(asked):
    _keys, say = asked; say += [LIMIT] * 4; assert B.dispatch("tick.yml", {}) is False and not cards()
    assert B.dispatch("tick.yml", {}) is False; told = cards(); assert len(told) == 1 and "passes" in told[0]["text"] and "expired" not in told[0]["text"]
    say += [TAKEN]; assert B.dispatch("tick.yml", {}) is True and not cards()      # taken again: the message leaves


def test_a_wrong_key_is_told_at_once_as_before(asked):
    _keys, say = asked; say += [WRONG] * 2; assert B.dispatch("tick.yml", {}) is False; told = cards(); assert len(told) == 1 and "missing a right" in told[0]["text"]
