"""FOREVER 4 (22 Dec 2026, the audit's A5): when GitHub refuses a start with the pipeline's own key (401 or 403: it ended, or lost a right) the tick's own
token asks once more before the start is given up, and he is told ONCE that the key has ended. Fake GitHub, no key, no network."""
import requests, pytest
from whatifs import builds as BLD, caretaker as CTK, core, notify as NT


class _R:
    def __init__(self, code, headers=None): self.status_code, self.text, self.headers = code, "", headers or {}

@pytest.fixture
def github(monkeypatch):
    """codes: what GitHub answers to each key; asked: the keys in the order they asked."""
    codes, asked = {"own-key": 401, "tick-token": 204}, []
    def post(url, headers=None, **k):
        t = headers["Authorization"].split()[-1]; asked.append(t); c = codes[t]; return _R(*c) if isinstance(c, tuple) else _R(c)
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setattr(requests, "post", post); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    for k, v in (("GH_REPO", "owner/repo"), ("GH_MERGE_TOKEN", "own-key"), ("GH_ACTIONS_TOKEN", "tick-token"), ("GH_TOKEN", "")): monkeypatch.setenv(k, v)
    return codes, asked

def _rows(word): return [r for r in core.store().rows("Owner_Actions") if word in str(r.get("dedupe_key") or "")]
def _go(): return BLD.dispatch("special.yml", {"kind": "short"})


@pytest.mark.parametrize("code", [401, 403])
def test_the_ticks_own_token_starts_the_short_and_he_is_told_once(github, code):
    codes, asked = github; codes["own-key"] = code
    assert _go() is True and asked == ["own-key", "tick-token"], asked
    t, = _rows("GH_MERGE_TOKEN"); assert "ended" in t["text"] and "Your Shorts go on" in t["text"] and "GitHub -> Settings" in t["text"], t["text"]
    from whatifs import notify as NT
    assert "GitHub -> Settings" in NT.phone(t), NT.phone(t)      # what he can do stands in the lines his phone shows
    assert (core.parse_iso(t["expires_at"]) - core.parse_iso(t["created"])).days >= 29, "it stays a month, not the three days of a card sent without a limit"
    assert not _rows("pipeline_stop|github"), "the job started: no alarm"
    core.store().update("Owner_Actions", "id", t["id"], {"status": "EXPIRED"})
    for _ in range(5): assert _go() is True
    assert len(_rows("GH_MERGE_TOKEN")) == 1, "once, also after the card left"


def test_a_new_key_closes_the_card_and_the_next_end_is_told_again(github):
    codes, asked = github; _go(); codes["own-key"] = 204; del asked[:]
    assert _go() is True and asked == ["own-key"]
    t, = _rows("GH_MERGE_TOKEN"); assert t["status"] != "OPEN" and core.S("GH_KEY_ENDED_AT") == ""
    codes["own-key"] = 401; _go(); assert len(_rows("GH_MERGE_TOKEN")) == 2


def test_both_refused_is_the_old_alarm_and_no_second_message(github):
    codes, asked = github; codes["tick-token"] = 403
    assert _go() is False and asked == ["own-key", "tick-token"] and len(_rows("pipeline_stop|github")) == 1 and not _rows("GH_MERGE_TOKEN")


@pytest.mark.parametrize("code", [404, 422, 500])
def test_another_refusal_is_not_the_keys_fault(github, code):
    codes, asked = github; codes["own-key"] = code
    assert _go() is False and asked == ["own-key"] and not _rows("GH_MERGE_TOKEN")


def test_a_rate_limit_is_asked_again_but_is_no_ended_key(github):
    codes, asked = github; codes["own-key"] = (403, {"x-ratelimit-remaining": "0"})
    assert _go() is True and len(asked) == 2 and not _rows("GH_MERGE_TOKEN")


def test_one_token_only_asks_once(github, monkeypatch):
    monkeypatch.setenv("GH_ACTIONS_TOKEN", ""); codes, asked = github
    assert _go() is False and asked == ["own-key"]
    monkeypatch.setenv("GH_ACTIONS_TOKEN", "own-key"); del asked[:]; assert _go() is False and asked == ["own-key"]


def test_the_switch_off_is_as_before(github, setting):
    setting("GH_SECOND_KEY_ON", "FALSE"); codes, asked = github; assert _go() is False and asked == ["own-key"] and len(_rows("pipeline_stop|github")) == 1


def test_his_done_is_heard_and_no_key_is_written_anywhere(github):
    _go(); t, = _rows("GH_MERGE_TOKEN"); CTK.calendar_seed() if hasattr(CTK, "calendar_seed") else None
    assert NT.answer(t["id"], "RENEWED") is not None
    assert "own-key" not in str(core.store().rows("Owner_Actions")) and "tick-token" not in str(core.store().rows("Owner_Actions"))
