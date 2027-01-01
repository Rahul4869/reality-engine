"""1 Jan 2027: THE TEST BELL. The alarm at GitHub had never been seen ringing on his phone: workflow Pipeline started by hand with the box "bell" rings once by the real roads, GitHub and WhatsApp, and settles itself."""
import pytest, yaml

from tests.test_b_years_24dec import DAY, H, T0, _at, hub      # noqa: F401 - the planted GitHub
from whatifs import core, dash as D, notify as NT, wa as WA


@pytest.fixture
def bell(hub, setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); said = []
    monkeypatch.setattr(WA, "configured", lambda: True); monkeypatch.setattr(WA, "in_window", lambda now=None: False); monkeypatch.setattr(D, "_kv", lambda: None)
    monkeypatch.setattr(WA, "send_open", lambda label, line, payload, **k: said.append((label, line)) or "M1"); monkeypatch.setenv("TEST_BELL", "true"); hub.said = said; return hub


def _tick():
    NT.third_road(); NT.test_bell()      # the two calls at the end of every tick (cli)


def test_it_rings_once_a_day_on_both_roads_and_the_next_tick_settles_it(bell, monkeypatch):
    with _at(T0): _tick(); _tick()
    i, = bell.issues; assert i["title"].startswith("Test bell: if your phone rang, all is well") or i["title"].startswith("Settled"); assert i["assignees"] == ["someone"] and bell.mails == 1
    assert bell.said == [("Test", "Test bell: if your phone rang, all is well. You need do nothing.")]
    monkeypatch.setenv("TEST_BELL", "")      # the clock's own ticks
    with _at(T0 + H): _tick()
    assert i["title"].startswith("Settled, nothing to do") and bell.mails == 1 and len(bell.said) == 1, "settled without a second mail"
    monkeypatch.setenv("TEST_BELL", "true")
    with _at(T0 + 20 * H): _tick()
    assert bell.mails == 1 and len(bell.said) == 1, "never more than once a day"
    with _at(T0 + DAY + 2 * H): _tick()
    assert len(bell.issues) == 1 and bell.mails == 2 and len(bell.said) == 2 and i["comments"][-1].startswith("This is only a test")


@pytest.mark.parametrize("word", ["", "false", None])
def test_any_other_start_rings_nothing(bell, monkeypatch, word):
    monkeypatch.delenv("TEST_BELL") if word is None else monkeypatch.setenv("TEST_BELL", word)
    with _at(T0): _tick()
    assert bell.issues == [] and bell.said == []


def test_a_test_never_keeps_a_real_alarm_quiet(bell):
    with _at(T0): assert NT.by_github(NT.BELL)
    with _at(T0 + H): assert NT.by_github(NT.SHEET) and NT.by_github(NT.SIGNIN)
    assert len(bell.issues) == 3


def test_one_road_that_fails_does_not_stop_the_other(bell, monkeypatch):
    bell.down = 503
    with _at(T0): assert NT.test_bell() == {"github": False, "whatsapp": True}
    bell.down = 0; monkeypatch.setattr(WA, "push", lambda *a, **k: 1 / 0); core.store().d["WA_Outbox"] = []
    with _at(T0): assert NT.test_bell() == {"github": True, "whatsapp": False}


def test_only_the_tick_started_by_hand_carries_the_bell():
    y = yaml.safe_load(open(".github/workflows/pipeline.yml", encoding="utf-8")); on = y.get("on") or y[True]
    assert on["workflow_dispatch"]["inputs"]["bell"]["default"] is False and [n for n, j in y["jobs"].items() if "TEST_BELL" in (j.get("env") or {})] == ["tick"]
