"""1 Jan 2027: the card for his ended GitHub key. It says what really waits, goes by one road, waits for the morning, and leaves when the new key works."""
import json, types

import pytest, yaml

from tests.test_asks_22dec import on, sent      # noqa: F401 - the two fixtures
from tests.test_jobk22_second import NOW
from whatifs import builds as BLD, core, notify as NT, plain as PL


@pytest.fixture
def ended(on, monkeypatch):
    import requests
    on("MESSAGES_FEW_ON", "TRUE"); w = types.SimpleNamespace(code=401, keys=[])
    def post(url, headers=None, **k): w.keys.append((url.rsplit("/", 2)[1], headers["Authorization"].split()[-1])); return types.SimpleNamespace(status_code=204, text="")
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setattr(BLD, "_EXPIRED", [False]); monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "get", lambda *a, **k: types.SimpleNamespace(status_code=w.code, text=""))
    for k, v in (("GH_MERGE_TOKEN", "his"), ("GH_ACTIONS_TOKEN", "own"), ("GH_REPO", "o/r")): monkeypatch.setenv(k, v)
    return w


def _card():
    r, = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == BLD.HIS_KEY]; return r


def test_it_waits_for_the_morning_and_goes_by_one_road(ended, sent, monkeypatch):
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: True)
    assert BLD.his_key_expired(); r = _card()
    assert r["status"] == "QUEUED" and str(r["urgent"]) != "TRUE" and NT.klass(r["kind"]) != NT.ALARM and NT.road(r) == NT.ONE
    assert not sent["mails"] and not sent["texts"] and not sent["lists"], "nobody is woken at night"
    assert BLD.his_key_expired() and _card()["id"] == r["id"], "said once"
    w = PL.words(r); assert w["title"] == "Your GitHub key no longer works" and "Done" not in w["tap"] and "date" not in w["leave"]
    ended.code = 200; assert not BLD.his_key_expired() and _card()["status"] not in ("OPEN", "QUEUED"), "it leaves when the new key works"


def test_what_it_says_is_what_happens(ended, monkeypatch, setting):
    """A Short and a finished film are started with the run's own key; a new long film is not, as its job may only read and could not start the drawing machines. Whoever gives that job the right must change the words too."""
    from whatifs import baitclip as BC, comicfilm as CF, setfilm as SF
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(BC, "due", lambda now: False)
    assert BLD.dispatch("special.yml", {"kind": "short"}) and ended.keys.pop() == ("special.yml", "own")
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: "film"); assert not SF.start(NOW) and not ended.keys
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: "send"); assert SF.start(NOW) and ended.keys == [("special.yml", "own")]
    said = _card()["text"]; assert "no new long film is begun" in said and "Shorts and finished films go on" in said and "GH_MERGE_TOKEN" in said
    y = yaml.safe_load(open(".github/workflows/special.yml", encoding="utf-8")); rights = {**y["permissions"], **(y["jobs"]["special"].get("permissions") or {})}
    assert rights.get("actions") != "write", "the job can start the drawing machines now: say so on the card and take the hold out of setfilm.start"
