"""Help desk 3 audit F2 (19 Dec 2026): his pause stops the credit lanes too. While PAUSED (or PAUSED_UNTIL ahead) the wide lanes are closed
(org/finance.wide_why says why, every CRD call meets M.LaneClosed) and the line's last-hours sweep spends nothing. Planted cells, a fixed clock,
no keys, no network."""
import datetime as dt, json, re
import pytest
from whatifs import core, governor as G, models as M
from whatifs.org import finance as FIN

NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=dt.timezone.utc)
CRD = "CRD-doctor-20261211-0"


def _open(setting, monkeypatch):
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    for k, v in {"STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE", "CREDIT_TRUE_ZERO_OK": "TRUE", "USD_INR": "99", "CREDIT_FLOOR_INR": "2970",
                 "CLAUDE_CREDIT_LINES": json.dumps([{"usd": 200, "from": "2026-12-01", "until": "2026-12-31"}]), "PAUSED": "FALSE", "PAUSED_UNTIL": ""}.items():
        setting(k, v)
    FIN.forget()


@pytest.mark.parametrize("key,val", [("PAUSED", "TRUE"), ("PAUSED_UNTIL", "2026-12-12T00:00:00Z")])
def test_his_pause_closes_the_wide_lanes(setting, monkeypatch, key, val):
    _open(setting, monkeypatch)
    assert FIN.wide_why() == "" and M.ask("writer", "s", "p", want_json=False, episode=CRD) is not None
    setting(key, val); FIN.forget()
    assert FIN.wide_why() == "the pipeline is paused" and not FIN.wide_open()
    with pytest.raises(M.LaneClosed, match=re.escape("the pipeline is paused")): M.ask("writer", "s", "p", want_json=False, episode=CRD)
    setting("PAUSED_UNTIL", "2026-12-10T00:00:00Z"); setting("PAUSED", "FALSE"); FIN.forget()
    assert FIN.wide_why() == ""                                                                    # a pause that has ended closes nothing


def test_his_pause_stops_the_sweep(setting, monkeypatch):
    _open(setting, monkeypatch); seen = []
    monkeypatch.setattr(FIN, "line_state", lambda now=None: seen.append(1) or [])
    assert FIN.sweep(NOW) == [] and seen == [1]                                                    # not paused: the lines are read
    setting("PAUSED", "TRUE"); FIN.forget()
    assert FIN.sweep(NOW) == [] and seen == [1]                                                    # paused: nothing read, nothing run
