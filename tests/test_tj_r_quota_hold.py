"""TOOLS JOIN PART B, list R (the rework of Duet's 6e575b2, job 15 F6): Google's 429 "You exceeded your current quota" is a MODEL's limit, and the
words a refusal keeps (models._gemini: the first 300 characters of the answer) read the same for a limit of the minute and of the day. So a 429 holds
THAT model for models.QUOTA_HOLD_S (one minute), never the whole of Google for REFUSAL_HOLD_MIN: a burst over one model's minute never sends the
critic's calls to Claude for half an hour, and the next Google model still answers. An empty balance still holds the whole provider (Duet's cases
in tests/test_duet_outage_text.py). models.ask on its real path against a planted network (tests/duet_outage_kit.py); nothing reaches a service."""
import json, time
from whatifs import core, models as M
from tests import duet_outage_kit as K
from tests.test_duet_outage_text import live, OK_CLAUDE, OK_GEM, GEM_QUOTA, ANTH, GEM          # noqa: F401 (live is a fixture)


def _net(monkeypatch):
    """gem_pro over its quota, gem_flash answers, Claude answers."""
    def answer(method, url, kw):
        if ANTH in url: return K.Resp(200, OK_CLAUDE)
        if GEM in url: return GEM_QUOTA if "m-gem_pro" in url else K.Resp(200, OK_GEM)
        raise AssertionError(f"a request to an unplanted address: {url}")
    return K.install(monkeypatch, answer)


def _critic():
    return M.ask("critic", "You are a test.", "Say ok.", want_json=True, max_tokens=200)


def test_a_quota_refusal_holds_that_model_and_the_next_google_model_answers(live, monkeypatch):
    net = _net(monkeypatch); slept = K.waits(monkeypatch)
    for _ in range(5): assert _critic() == {"ok": 1}
    assert net.count("m-gem_pro") == 1, f"the model over its quota was asked {net.count('m-gem_pro')} times in a minute"
    assert net.count("m-gem_flash") == 5 and net.count(ANTH) == 0, (net.count("m-gem_flash"), net.count(ANTH))      # Google's other model, never Claude
    assert sum(slept) == 0, slept


def test_after_the_minute_the_model_is_asked_again(live, monkeypatch):
    net = _net(monkeypatch); K.waits(monkeypatch)
    t = [time.monotonic()]; monkeypatch.setattr(M.time, "monotonic", lambda: t[0])
    assert _critic() == {"ok": 1} and net.count("m-gem_pro") == 1
    t[0] += M.QUOTA_HOLD_S - 1; assert _critic() == {"ok": 1} and net.count("m-gem_pro") == 1
    t[0] += 2; assert _critic() == {"ok": 1} and net.count("m-gem_pro") == 2, "a minute later the model is asked again"


def test_the_switch_off_asks_every_time(live, monkeypatch):
    core.set_setting("REFUSAL_HOLD_MIN", "0")
    net = _net(monkeypatch); K.waits(monkeypatch)
    for _ in range(3): assert _critic() == {"ok": 1}
    assert net.count("m-gem_pro") == 6, net.count("m-gem_pro")          # as before job 19: twice a call
