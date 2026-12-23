"""The open rows, row 14 (23 Dec 2026): a dollar is counted at the day's bank rate with the card's fee and tax on it, never under the last bill's own rate; a day on which nobody answers counts 3% more. Rs 0. Offline."""
import datetime as dt, inspect
import pytest

from whatifs import core, dollar as D, manage as MG

def T(day): return dt.datetime(2027, 1, day, 5, tzinfo=dt.timezone.utc)
ECB = "<Cube time='2027-01-04'><Cube currency='USD' rate='1.0690'/><Cube currency='INR' rate='{}'/></Cube>"
class R:
    def __init__(self, text="", js=None): self.text, self._j, self.status_code = text, js, 200
    def json(self): return self._j
def usd(): return core.S("USD_INR", float)


@pytest.fixture(autouse=True)
def fresh(setting, monkeypatch):
    setting("DOLLAR_DAILY_ON", "TRUE"); setting("USD_INR", "117"); setting("DOLLAR_READ", ""); setting("DOLLAR_LEAST_INR", "113.3"); monkeypatch.setattr(D, "FAKE", False)


def feed(monkeypatch, *answers):
    a = list(answers)
    def get(url, **k):
        x = a.pop(0) if a else None
        if x is None: raise OSError("no answer")
        return x
    monkeypatch.setattr(D.requests, "get", get)


def test_the_days_bank_rate_moves_the_dollar_both_ways(monkeypatch):
    feed(monkeypatch, R(ECB.format(1.0690 * 95.0)), R(ECB.format(1.0690 * 91.0)))
    D.daily(T(4)); assert usd() == pytest.approx(95.0 * 117 / 92.2, abs=0.06)
    D.daily(T(5)); assert usd() == pytest.approx(91.0 * 117 / 92.2, abs=0.06)


def test_never_under_the_last_bills_own_rate(monkeypatch):
    feed(monkeypatch, R(ECB.format(1.0690 * 85.0))); D.daily(T(4)); assert usd() == 113.3


def test_the_second_source_answers_when_the_first_does_not(monkeypatch):
    feed(monkeypatch, R("<html>moved</html>"), R(js={"rates": {"INR": 95.0}})); D.daily(T(4)); assert usd() == pytest.approx(120.6, abs=0.06)


def test_no_answer_is_the_last_value_plus_3_percent_once_not_every_day(monkeypatch):
    feed(monkeypatch, R(ECB.format(1.0690 * 95.0))); D.daily(T(4)); good = usd()
    for d in (5, 6, 7): D.daily(T(d))
    assert usd() == pytest.approx(good * 1.03, abs=0.06)
    feed(monkeypatch, R(ECB.format(1.0690 * 95.0))); D.daily(T(8)); assert usd() == good


def test_a_figure_that_cannot_be_true_is_no_answer(monkeypatch):
    feed(monkeypatch, R(ECB.format(1.0690 * 9.5)), R(js={"rates": {"INR": 950}})); D.daily(T(4)); assert usd() == pytest.approx(117 * 1.03, abs=0.06)


def test_a_higher_figure_he_typed_stays_and_a_lower_one_does_not(monkeypatch, setting):
    setting("USD_INR", "130"); feed(monkeypatch, R(ECB.format(1.0690 * 92.2)), R(ECB.format(1.0690 * 92.2))); D.daily(T(4)); assert usd() == 130
    setting("USD_INR", "99"); D.daily(T(5)); assert usd() == 117


def test_once_a_day_off_means_off_and_the_daily_job_asks_it(monkeypatch, setting):
    n = []; monkeypatch.setattr(D.requests, "get", lambda url, **k: n.append(url) or R(ECB.format(1.0690 * 95.0))); D.daily(T(4)); D.daily(T(4)); assert len(n) == 1
    setting("DOLLAR_DAILY_ON", "FALSE"); D.daily(T(5)); assert len(n) == 1
    assert "DOL.daily()" in inspect.getsource(MG.learn)
