"""The open rows, row 11 (23 Dec 2026): once a day, paused or not, YouTube's own record of our public films and of the channel is read free. A change = one card with the film and one plain
sentence; a closed channel stops every paid step and rings the alarm that needs no Google. Offline."""
import datetime as dt, inspect
import pytest

from whatifs import core, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB
from whatifs.org import risk as RISK

NOW = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)
def cards(kind="film_changed"): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


@pytest.fixture
def films(monkeypatch, setting):
    setting("PAUSED", "FALSE"); setting("CHANNEL_SHUT_AT", ""); setting("UPLOAD_LOCK", "off"); w = {"said": "", "oob": []}
    core.store().append("Specials", [{"kind": "short", "id": f"SHF{i}", "yt_id": f"y{i}", "title": f"Film {i}", "status": "POSTED", "ts": core.iso(NOW), "made": core.iso(NOW)} for i in range(1, 6)])
    core.store().append("Monitor48", [{"kind": "short", "yt_id": f"y{i}", "video_key": f"SHF{i}", "v24": "120"} for i in range(1, 5)])      # y5 was never seen public
    w["st"] = {f"y{i}": {"upload": "processed", "rating": "", "blocked": [], "privacy": "public"} for i in range(1, 6)}
    monkeypatch.setattr(RISK, "_video_states", lambda ids: dict(w["st"])); monkeypatch.setattr(PUB, "yt_account", lambda unknown="": w["said"] if w["said"] != "?" else unknown)
    monkeypatch.setattr(NT, "out_of_band", lambda kind, text, kv=None: w["oob"].append((kind, text))); return w


def test_a_quiet_day_says_nothing(films):
    RISK.daily_look(NOW); assert not core.store().rows("Owner_Actions") and not MG.paused()


def test_each_change_is_one_card_with_the_film_and_one_plain_sentence(films):
    films["st"]["y1"]["privacy"] = "private"; films["st"]["y2"]["rating"] = "ytAgeRestricted"; films["st"]["y3"]["blocked"] = ["DE", "FR"]; films["st"]["y5"]["privacy"] = "private"
    for _ in range(2): RISK.daily_look(NOW)
    t = sorted(r["text"] for r in cards()); assert len(t) == 3, t
    assert "Film 1" in t[0] and "private" in t[0] and "Film 2" in t[1] and "adults" in t[1] and "Film 3" in t[2] and "2 countries" in t[2] and not any("Film 5" in x for x in t)
    films["st"].pop("y4"); RISK.daily_look(NOW); assert len(cards("risk_gone")) == 1                      # gone keeps the card it had


def test_a_closed_channel_stops_every_paid_start_and_rings_without_google(films, setting):
    films["said"] = "403 authenticatedUserAccountSuspended"; RISK.daily_look(NOW); assert MG.paused() and core.S("CHANNEL_SHUT_AT") and films["oob"][0][0] == "channel_shut"
    for kind in ("short", "long"): assert DOOR.may_start(kind, NOW)[0] is False
    RISK.daily_look(NOW + dt.timedelta(days=1)); assert len(films["oob"]) == 1; RISK.daily_look(NOW + dt.timedelta(days=3)); assert len(films["oob"]) == 2      # the first day, then every third
    films["said"] = "?"; RISK.daily_look(NOW + dt.timedelta(days=4)); assert MG.paused()                   # nobody answered: still shut
    films["said"] = ""; RISK.daily_look(NOW + dt.timedelta(days=5)); assert not MG.paused() and core.S("CHANNEL_SHUT_AT") == ""


def test_a_refused_sign_in_or_a_used_up_quota_is_no_closed_channel(films):
    for s in ("401 authError", "?"): films["said"] = s; RISK.daily_look(NOW); assert not MG.paused() and not films["oob"]


def test_the_daily_job_looks_paused_or_not_and_every_film_is_read(monkeypatch):
    s = inspect.getsource(MG.learn); assert "RISK.daily_look()" in s
    got = []
    class R:
        status_code = 200
        def __init__(self, ids): self.ids = ids
        def json(self): return {"items": [{"id": i, "status": {"privacyStatus": "public"}} for i in self.ids]}
    import requests
    monkeypatch.setattr(RISK, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", lambda url, params, **k: got.append(params["id"].split(",")) or R(got[-1]))
    assert len(RISK._video_states([f"v{i}" for i in range(120)])) == 120 and [len(g) for g in got] == [50, 50, 20]
