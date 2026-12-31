"""JOB K45 5: the judge of ideas is checked on known hits and flops, once for each model and wording; under the line the stronger model judges. Offline, pretend model."""
import datetime as dt, json, re

import pytest

from whatifs import comicidea as CI, core, ideaproof as IP, models as M, topicgate as TG
from whatifs.org import finance as FIN

NOW = dt.datetime(2026, 12, 31, 9, 0, tzinfo=dt.timezone.utc)
D = lambda n: dt.timedelta(days=n)
IDS = [i for p in TG.PAIRS for i in p]
TITLES = {i: f"{'Hit' if k % 2 == 0 else 'Flop'} number {k}" for k, i in enumerate(IDS)}


class Judge:
    """A pretend model: it reads the numbered cards it is shown and knows nothing but their words."""
    def __init__(self, rank, refuses=True, silent=False): self.rank, self.refuses, self.silent, self.calls = rank, refuses, silent, []
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append((role, prompt, system))
        if self.silent: return "no idea"
        out = []
        for n, text in re.findall(r"^(\d+)\. (.+)$", prompt.split("THE IDEAS:")[1], re.M):
            said = "no" if text in TG.REJECTED and self.refuses else "yes"
            out.append(dict({"n": int(n), "best": self.rank(text)}, **{q: said for q in ("friend", "loses", "see", "stakes", "rule", "catch", "wants", "sense", "asks")}))
        return json.dumps({"ideas": out})


good = lambda: Judge(lambda t: 9 if t.startswith("Hit") else 3)
blind_guess = lambda: Judge(lambda t: 5)      # every card alike: no hit is above its flop


@pytest.fixture(autouse=True)
def _on(monkeypatch, setting):
    setting("IDEA_JUDGE_CHECK_ON", "TRUE")
    monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 900.0)
    monkeypatch.setattr(FIN, "google_cover", lambda now=None: 0.0)


def prove(judge, now=NOW): return IP.prove(now, judge, lambda ids: dict(TITLES))


def told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "advisor"]


def test_a_judge_that_puts_hits_above_flops_stays_and_is_not_asked_again():
    j = good(); got = prove(j)
    assert got["right"] == 40 and got["pairs"] == 40 and got["share"] == 1.0 and not got["under"] and got["refused_let_through"] == 0
    assert IP.judge_role() == CI.JUDGE_ROLE and told() == []
    asked = len(j.calls)
    assert 1 <= asked <= 8 and all(role == CI.JUDGE_ROLE and CI._judge_system() in system for role, _p, system in j.calls)
    assert not any(i in p for _r, p, _s in j.calls for i in IDS) and prove(j, NOW + D(3)) is None and len(j.calls) == asked


def test_under_the_topic_gates_line_he_is_told_once_and_the_stronger_model_judges():
    got = prove(blind_guess())
    assert got["right"] == 0 and got["under"] and IP.judge_role() == IP.STRONG_ROLE != CI.JUDGE_ROLE
    assert prove(blind_guess(), NOW + D(1)) is None
    c, = told()
    assert "0 of 40" in c["text"] and "stronger model" in c["text"]
    seen = []
    CI.judge([{"title": "What If You Could Stop The Kettle", "wish": "to be heard"}], lambda role, prompt, **kw: seen.append(role) or json.dumps({"ideas": []}))
    assert seen[0] == IP.STRONG_ROLE


def test_a_line_he_refused_let_through_is_under_the_line_too():
    got = prove(Judge(lambda t: 9 if t.startswith("Hit") else 3, refuses=False))
    assert got["right"] == 40 and got["refused_let_through"] == 3 and got["under"]


def test_a_new_model_or_a_new_wording_is_checked_again(monkeypatch):
    prove(blind_guess()); v = IP.version()
    monkeypatch.setattr(M, "model", lambda role: "another-pretend-pro")
    assert IP.version() != v and IP.judge_role() == CI.JUDGE_ROLE and prove(good(), NOW + D(1))["under"] is False
    monkeypatch.setattr(CI, "_JUDGE_SYSTEM_OLD", CI._JUDGE_SYSTEM_OLD + " New words.")
    monkeypatch.setattr(CI, "_JUDGE_SYSTEM_NEW", CI._JUDGE_SYSTEM_NEW + " New words.")
    j = good()
    assert prove(j, NOW + D(2))["right"] == 40 and j.calls


def test_it_waits_for_the_free_credit_and_never_stops_the_program(monkeypatch):
    monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 0.0)
    j = good()
    assert prove(j) is None and j.calls == [] and IP.judge_role() == CI.JUDGE_ROLE
    monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 900.0)
    mute = Judge(lambda t: 5, silent=True)
    for day in range(1, 8): assert prove(mute, NOW + D(day)) is None and prove(mute, NOW + D(day)) is None
    assert len(mute.calls) == IP.TRIES and IP.judge_role() == CI.JUDGE_ROLE and told() == []      # one call a try (the first batch cannot be read), TRIES days

    def broken(ids): raise RuntimeError("no network")
    monkeypatch.setattr(M, "model", lambda role: "a-third-pretend-pro")
    assert IP.prove(NOW + D(9), good(), broken) is None


def test_switched_off_it_asks_nothing(setting):
    setting("IDEA_JUDGE_CHECK_ON", "FALSE")
    j = good()
    assert prove(j) is None and j.calls == [] and IP.judge_role() == CI.JUDGE_ROLE


def test_the_daily_look_at_ideas_runs_it(monkeypatch):
    seen = []
    monkeypatch.setattr(IP, "prove", lambda now=None, ask=None, fetch=None: seen.append(now))
    monkeypatch.setattr(CI, "ideas_on", lambda: True); monkeypatch.setattr(CI, "needed", lambda: 0)
    CI.weekly([], NOW, lambda *a, **k: "{}")
    assert seen == [NOW]
