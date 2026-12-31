"""JOB 62 part 4: A CHANGE HE ASKS FOR HIMSELF starts also when the code is private - the offline run again with MACHINE_LIMIT_USD at 53 (the shipped default is 12),
private code and a quiet clock. Tests only: no GitHub, no network, no money."""
import datetime as dt, json
import pytest
import time_machine
from whatifs import builds as BLD, core, machine_time as MT

T20 = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)          # 12 days left of the month: the quiet clock keeps about USD 3.30

def _quiet(setting, used):
    """A fresh count as the tick leaves it, an hour old: `used` USD this month and nothing running, every day as quiet as the one before."""
    days = {(T20 - dt.timedelta(days=d)).date().isoformat(): {"base": 0.25} for d in range(1, 4)}
    setting("MACHINE_TIME_STATE", json.dumps({"m": "2026-12", "day": T20.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0}, "days": days, "live": 0.0,
                                              "avg": {"produce": [], "short": [], "checks": []}, "at": core.iso(T20 - dt.timedelta(hours=1)), "behind": False, "err": "", "last": {}}))

@pytest.fixture
def went(monkeypatch, setting):
    from whatifs import publish as PUB
    monkeypatch.setattr(MT, "_VIS", []); setting("TWO_SCREENS_ON", "TRUE"); setting("REPO_VISIBILITY", "private"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    got = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": got.append((wf, inputs)) or True); return got

def test_the_shipped_limit_is_still_the_included_twelve():
    assert core.DEFAULTS["MACHINE_LIMIT_USD"][0] in ("12", "12.00", "12.0")

def test_with_53_private_code_and_a_quiet_clock_his_own_change_starts(went, setting):
    with time_machine.travel(T20, tick=False):
        setting("MACHINE_LIMIT_USD", "53"); _quiet(setting, 14.0)                          # past the included 12: private code is billed
        assert MT.repo_public() is False and MT.reading()["fresh"] and MT.room("build")[0], MT.room("build")
        assert BLD.request_build("make the title bigger", "tweak") is True and went == [("claude-build.yml", {"spec": "make the title bigger", "kind": "tweak"})]
        assert json.loads(core.S("MACHINE_HELD_BUILDS") or "[]") == []

def test_at_the_default_twelve_the_same_change_waits_and_starts_once_he_raises_it(went, setting):
    with time_machine.travel(T20, tick=False):
        setting("MACHINE_LIMIT_USD", "12"); _quiet(setting, 11.0)
        assert BLD.request_build("make the title bigger", "tweak") is False and went == []
        setting("MACHINE_LIMIT_USD", "53"); MT.each_tick(); assert [w for w, _i in went] == ["claude-build.yml"]
